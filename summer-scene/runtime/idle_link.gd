extends RefCounted

# The viewer asks for one core tick at a time. No previous run is read from disk.
var server := TCPServer.new()
var peer: StreamPeerTCP
var pid := -1
var buffer := PackedByteArray()
var pending := false
var finished := false
var error := ""
var started_ms := 0
var worker := Thread.new()
var decoder = preload("res://runtime/replay_source.gd").new()
var art: Dictionary
var clips: Dictionary

const Batch = preload("res://runtime/entity_batch.gd")
const View = preload("res://overlay_preview.gd")


func _decode(bytes: PackedByteArray) -> Dictionary:
	var record: Variant = JSON.parse_string(bytes.get_string_from_utf8())
	if decoder.size == Vector2i.ZERO:
		if not decoder.read_header(record):
			return {"error":decoder.error}
		return {"header":record}
	var previous: Dictionary = decoder.frames.back() if not decoder.frames.is_empty() else {}
	if not decoder.append_tick(record):
		return {"error":decoder.error}
	var snapshot: Dictionary = decoder.frames.back()
	snapshot.merge(Batch.bake(snapshot,previous,decoder.size,View.ENTITY_TEXTURES,View.SPRITE_SCALE,art,clips))
	decoder.frames = [snapshot] as Array[Dictionary]
	return {"snapshot":snapshot}


func start(seed_value: int, steward: bool = true) -> void:
	art = JSON.parse_string(FileAccess.get_file_as_string("res://assets/art/manifest.json"))
	clips = JSON.parse_string(FileAccess.get_file_as_string("res://assets/art/world_entity_atlas.json"))
	if server.listen(0, "127.0.0.1") != OK:
		error = "Không mở được kết nối tới core."
		return
	var root := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	var python := root.path_join(".venv/Scripts/python.exe" if OS.get_name() == "Windows" else ".venv/bin/python")
	var arguments := PackedStringArray([root.path_join("scripts/run_idle_world.py"), "--seed", str(seed_value),
		"--port", str(server.get_local_port())])
	if not OS.get_cmdline_user_args().has("--classic-villages") or OS.get_cmdline_user_args().has("--settlement-resources"):
		arguments.append("--settlement-resources")
	if steward:
		arguments.append("--steward")
	pid = OS.create_process(python, arguments)
	started_ms = Time.get_ticks_msec()
	if pid < 0:
		error = "Không khởi động được Python trong .venv của dự án."


func set_auto(enabled: bool) -> bool:
	var command := "A" if enabled else "M"
	return peer != null and not finished and peer.put_data(command.to_ascii_buffer()) == OK


func submit_order(order: Dictionary) -> bool:
	return peer != null and not finished and peer.put_data(("!"+JSON.stringify(order)+"\n").to_utf8_buffer()) == OK


func request_tick() -> void:
	if peer and not pending and not finished:
		if peer.put_data("+".to_ascii_buffer()) == OK:
			pending = true
		else:
			error = "Mất kết nối với core."


func poll() -> Variant:
	if finished:
		return null
	if worker.is_started():
		if worker.is_alive():
			return null
		var result: Dictionary = worker.wait_to_finish()
		if result.has("error"):
			error = result.error
			return null
		if result.has("snapshot") and not result.snapshot.terminal_reason.is_empty():
			finished = true
		return result
	if not peer:
		if server.is_connection_available():
			peer = server.take_connection()
			server.stop()
		elif not OS.is_process_running(pid) or Time.get_ticks_msec() - started_ms > 30000:
			error = "Core chưa khởi động được. Kiểm tra môi trường Python của dự án."
		return null
	peer.poll()
	if peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		error = "Core đã ngắt kết nối."
		return null
	var count := peer.get_available_bytes()
	if count > 0:
		var packet := peer.get_data(count)
		if packet[0] != OK:
			error = "Không đọc được trạng thái thế giới."
			return null
		var offset := buffer.size()
		buffer.append_array(packet[1])
		var end := buffer.find(10,offset)
		if end >= 0:
			var line := buffer.slice(0, end)
			buffer = buffer.slice(end + 1)
			pending = false
			if worker.start(_decode.bind(line)) != OK:
				error = "Không khởi động được bộ đọc thế giới."
	return null


func stop() -> void:
	if worker.is_started():
		worker.wait_to_finish()
	server.stop()
	if peer:
		peer.disconnect_from_host()
	if pid > 0 and OS.is_process_running(pid):
		OS.kill(pid)
	pid = -1
