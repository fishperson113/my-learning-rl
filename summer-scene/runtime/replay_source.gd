extends RefCounted

var size := Vector2i.ZERO
var frames: Array[Dictionary] = []
var error := ""
var terrain: Array = []
var landscape: Array = []
var layers: Dictionary = {}
var uses: Dictionary = {}
var last_power: Dictionary = {}
var next_tick := 0


func open(path: String) -> bool:
	size = Vector2i.ZERO
	frames.clear()
	error = ""
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return _fail("Không mở được replay: " + path)
	if not read_header(JSON.parse_string(file.get_line())):
		return false
	while not file.eof_reached():
		var line := file.get_line()
		if not line.strip_edges().is_empty() and not append_tick(JSON.parse_string(line)):
			return false
	if frames.is_empty():
		return _fail("Replay không có tick")
	return true


func read_header(header: Variant) -> bool:
	next_tick = 0
	uses = {}
	last_power = {}
	frames.clear()
	if header is not Dictionary or header.get("type") != "header" or header.get("schema_version") != "1.1":
		return _fail("Replay cần header JSONL schema 1.1")
	var grid: Dictionary = header.get("grid", {})
	size = Vector2i(int(grid.get("w", 0)), int(grid.get("h", 0)))
	var cells := size.x * size.y
	terrain = header.get("terrain", [])
	if size.x <= 0 or size.y <= 0 or terrain.size() != cells:
		return _fail("Kích thước bản đồ replay không hợp lệ")
	landscape = header.get("landscape", [])
	if not landscape.is_empty() and landscape.size() != cells:
		return _fail("Lớp cảnh quan sai kích thước")
	layers = {}
	var initial_qi: Array = header.get("initial_qi", [])
	if initial_qi.size() == cells:
		layers.qi = initial_qi
	return true


func append_tick(tick: Variant) -> bool:
	var cells := size.x * size.y
	if tick is not Dictionary or tick.get("type") != "tick":
		return _fail("Tick không hợp lệ tại dòng %d" % (next_tick + 2))
	var number := int(tick.get("t", -1))
	if number != next_tick:
		return _fail("Replay phải có tick liên tiếp từ 0 (dòng %d)" % (next_tick + 2))
	var changes: Array = tick.get("terrain_changes", [])
	if not changes.is_empty():
		terrain = terrain.duplicate()
		for change in changes:
			var cell := Vector2i(int(change.x), int(change.y))
			var tile := int(change.to)
			if not Rect2i(Vector2i.ZERO, size).has_point(cell) or tile < 0 or tile > 3:
				return _fail("Thay đổi địa hình không hợp lệ tại dòng %d" % (next_tick + 2))
			terrain[cell.y * size.x + cell.x] = tile
	if tick.has("layers"):
		layers = layers.duplicate()
		for key in tick.layers:
			var values: Variant = tick.layers[key]
			if values is not Array or values.size() != cells:
				return _fail("Lớp %s sai kích thước tại dòng %d" % [key, next_tick + 2])
			layers[key] = values
	var action: Variant = tick.get("action")
	var action_type: String = action.get("type", "none") if action is Dictionary else "none"
	if action_type != "none":
		uses = uses.duplicate()
		uses[action_type] = int(uses.get(action_type, 0)) + 1
		var events: Array = tick.get("events", [])
		last_power = {"type": action_type, "at": number, "effect": events[0] if not events.is_empty() else {}}
	var actors: Dictionary = {}
	var previous: Dictionary = frames.back().actors if not frames.is_empty() else {}
	for entity in tick.get("entities", []):
		if entity.kind not in ["mortal", "cultivator", "herbivore", "predator"]:
			continue
		var id := int(entity.id)
		var cell := Vector2i(entity.x, entity.y)
		var last: Vector3i = previous.get(id, Vector3i(cell.x, cell.y, 0))
		var facing := last.z
		if cell.x != last.x:
			facing = 2 if cell.x > last.x else 1
		elif cell.y != last.y:
			facing = 0 if cell.y > last.y else 3
		actors[id] = Vector3i(cell.x, cell.y, facing)
	frames.append({"actors": actors, "tick": number, "terrain": terrain, "layers": layers,
		"entities": tick.get("entities", []), "remains": tick.get("remains", []),
		"events": tick.get("events", []),
		"action": action if action is Dictionary else {}, "uses": uses, "last_power": last_power,
		"total_energy": tick.get("total_energy", null)})
	next_tick += 1
	return true


func _fail(message: String) -> bool:
	frames.clear()
	error = message
	return false
