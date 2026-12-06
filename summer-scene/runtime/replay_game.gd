extends Node2D

const Source = preload("res://runtime/replay_source.gd")
const Clock = preload("res://runtime/replay_clock.gd")
const MapView = preload("res://overlay_preview.gd")
const Effects = preload("res://runtime/replay_effects.gd")

@export var replay_path := ""
var live: RefCounted
var world_seed := -1
var status_label: Label
var first_tick := 0
var step_at_frontier := false
var replay_worker := Thread.new()
var preparing_index := -1
var cached_indices: Array[int] = []
var last_arrival_us := 0
var producer_period := 0.0
var pace := 1.0
const HISTORY := 48

const SPEEDS = [0.25, 0.5, 1.0, 2.0, 4.0]

var source := Source.new()
var clock := Clock.new()
var board: MapView
const PowerCue = preload("res://runtime/power_cue.gd")
var power_cue := PowerCue.new()
var prior_casts: Array[PowerCue] = []
var effects: Effects
var current_tick := -1
var colour_pass := ColorRect.new()
var player_tools
var paused := false
var speed_index := 2


func _ready() -> void:
	get_window().content_scale_size = Vector2i(640, 360)
	get_window().content_scale_stretch = Window.CONTENT_SCALE_STRETCH_INTEGER
	get_viewport().canvas_transform = Transform2D.IDENTITY.scaled(Vector2.ONE * (2. / 3.))
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--replay="):
			replay_path = argument.trim_prefix("--replay=")
		elif argument.begins_with("--seed="):
			world_seed = int(argument.trim_prefix("--seed="))
	status_label = Label.new()
	status_label.position = Vector2(18, 24)
	var background := StyleBoxFlat.new()
	background.bg_color = Color("#16251ff2")
	for side in [SIDE_LEFT, SIDE_RIGHT]:
		background.set_content_margin(side,12)
	for side in [SIDE_TOP, SIDE_BOTTOM]:
		background.set_content_margin(side,6)
	status_label.add_theme_stylebox_override("normal", background)
	add_child(status_label)
	if replay_path.is_empty():
		if world_seed < 0:
			world_seed = randi() & 0x7fffffff
		status_label.text = "Đang gieo thế giới · Seed %d" % world_seed
		live = preload("res://runtime/idle_link.gd").new()
		live.start(world_seed, not OS.get_cmdline_user_args().has("--idle"))
	elif source.open(replay_path):
		_start_board()
	else:
		_fail(source.error)


func _fail(message: String) -> void:
	status_label.show()
	status_label.text = message
	if live:
		live.stop()
	set_process(false)


func _start_board() -> void:
	status_label.hide()
	board = MapView.new()
	board.name = "Map"
	board.managed = true
	board.grid = source.size
	board.elevation = source.elevation
	board.landscape = source.landscape
	board.world_seed = world_seed if live else -1
	board.steward_active = live != null and not OS.get_cmdline_user_args().has("--idle")
	add_child(board)
	if live:
		player_tools = preload("res://runtime/player_tools.gd").new()
		board.add_child(player_tools)
		player_tools.order_requested.connect(_player_order)
		player_tools.mode_requested.connect(_player_mode)
	board.timeline.max_value = source.frames.size() - 1
	board.step_requested.connect(func(offset): _seek(clock.index + offset))
	board.seek_requested.connect(_seek)
	board.playback_requested.connect(_toggle)
	board.speed_requested.connect(_change_speed)
	effects = Effects.new()
	effects.name = "Effects"
	effects.configure(board.art)
	effects.to_pixel = board.cell_position
	effects.map_view = MapView.VIEW
	add_child(effects)
	power_cue.board = board
	add_child(power_cue)
	# Composite the world, including translucent qi and combat, before HUD ink.
	colour_pass.size = Vector2(960,540)
	colour_pass.z_index = 50
	colour_pass.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pigments := ShaderMaterial.new()
	pigments.shader = preload("res://assets/shaders/valley_palette.gdshader")
	pigments.set_shader_parameter("palette",board._texture("art/valley_palette.png"))
	pigments.set_shader_parameter("linear_canvas",get_viewport().use_hdr_2d)
	colour_pass.material = pigments
	add_child(colour_pass)
	board.hud.z_index = 100
	if OS.get_cmdline_user_args().has("--film"):
		board.set_filming(true)
		board.set_directing(not OS.get_cmdline_user_args().has("--fixed-shot"))
	if OS.get_cmdline_user_args().has("--film-fast"):
		clock.ticks_per_second = 4.0
	clock.tick_changed.connect(_show_tick)
	clock.start(source.frames.size(), true)
	if live:
		clock.playing = true


func _player_mode(auto: bool) -> void:
	if live.set_auto(auto):
		board.steward_active = auto
		player_tools.set_auto(auto)
		clock.seek(clock.last_index)


func _player_order(order: Dictionary) -> void:
	if live.finished or not live.submit_order(order):
		player_tools.feedback({"ok":false})
		return
	# A live intervention belongs to the present, including when inspecting history.
	clock.seek(clock.last_index)
	clock.playing = true


func _process(delta: float) -> void:
	if live:
		if not live.error.is_empty():
			_fail(live.error)
			return
		var record: Variant = live.poll()
		if record != null:
			if source.size == Vector2i.ZERO:
				if not source.read_header(record.header):
					_fail(source.error)
					return
			else:
				var now := Time.get_ticks_usec()
				if last_arrival_us > 0 and clock.playing and clock.last_index - clock.index < 3:
					var interval := clampf((now-last_arrival_us)/1000000.,0.02,8.0)
					producer_period = interval if producer_period == 0 else lerpf(producer_period, interval, .25)
				last_arrival_us = now
				source.frames.append(record.snapshot)
				if player_tools and not record.snapshot.player_result.is_empty():
					player_tools.feedback(record.snapshot.player_result)
				source.next_tick += 1
				if source.frames.size() > HISTORY:
					source.frames.pop_front()
					first_tick += 1
				if board == null:
					_start_board()
				clock.last_index = source.next_tick - 1
				board.timeline.min_value = first_tick
				board.timeline.max_value = clock.last_index
				if step_at_frontier:
					step_at_frontier = false
					clock.seek(clock.last_index)
		if source.size != Vector2i.ZERO and (not board or (clock.playing and clock.last_index - clock.index < 5)):
			live.request_tick()
		if not board:
			return
	colour_pass.visible = board.mode == "world"
	var available_index := clock.last_index
	if not live and not OS.has_feature("movie"):
		available_index = _prepare_replay_ahead()
	if live and clock.playing:
		# With a thin buffer, stretch the current transition to the producer cadence.
		var headroom := clock.last_index - clock.index
		var target := 1.0
		if headroom < 3 and producer_period > 0.0:
			target = minf(1.0,1.0/(clock.ticks_per_second*clock.speed*producer_period))
		pace = lerpf(pace,target,1.0-exp(-4.0*delta))
	clock.advance(delta*pace, live != null and not live.finished, available_index)
	paused = not clock.playing
	var seconds := (clock.index + clock.phase) / clock.ticks_per_second
	board.set_playback(clock.phase, seconds, clock.playing, clock.speed)
	effects.map_view = board.view_rect
	effects.size_on_map = board.cell_size * 1.55
	effects.hud_cover = board.hud_cover()
	effects.show_contact_labels = board.debug_open
	effects.show_gathering = board.show_entities
	effects.present(seconds)
	for cast in prior_casts.duplicate():
		if seconds >= cast.start + cast.DURATION:
			prior_casts.erase(cast)
			cast.queue_free()
		else:
			cast.present(seconds)
	power_cue.present(seconds)
	_update_carried_slots()


func _update_carried_slots() -> void:
	var hidden_slots := Vector4i(-1,-1,-1,-1)
	var count := 0
	for cast in prior_casts + [power_cue]:
		if cast.visible and cast.key == "move_entity" and cast.elapsed < cast.CREATURE_HANDOFF and board.show_entities:
			var slot: Array = board.batch.actor_slots.get(cast.carried_id, [])
			if not slot.is_empty() and count < 4:
				hidden_slots[count] = int(slot[0])
				count += 1
	board.batch.palette.set_shader_parameter("carried_slots",hidden_slots)


# Decode ahead of the playhead; seeks can always present immediately.
func _prepare_replay_ahead() -> int:
	if replay_worker.is_started() and not replay_worker.is_alive():
		var data: Dictionary = replay_worker.wait_to_finish()
		source.frames[preparing_index].merge(data, true)
		cached_indices.append(preparing_index)
		if cached_indices.size() > 4:
			var old: int = cached_indices.pop_front()
			source.frames[old].erase("graphics")
			source.frames[old].erase("ground_art")
	var ahead := clock.index + 1
	if ahead >= source.frames.size():
		return clock.last_index
	if source.frames[ahead].has("graphics"):
		return ahead
	if not replay_worker.is_started():
		preparing_index = ahead
		replay_worker.start(preload("res://runtime/entity_batch.gd").bake.bind(
			source.frames[ahead],source.frames[clock.index],source.size,MapView.ENTITY_TEXTURES,
			MapView.SPRITE_SCALE,board.art,board.batch.clips))
	return clock.index


func _unhandled_key_input(event: InputEvent) -> void:
	if not board or event is not InputEventKey or not event.pressed or event.echo:
		return
	if event.keycode not in [KEY_BRACKETLEFT, KEY_BRACKETRIGHT]:
		return
	var direction := 1 if event.keycode == KEY_BRACKETRIGHT else -1
	var candidate := clock.index + direction
	while candidate >= first_tick and candidate <= clock.last_index:
		var snapshot: Dictionary = source.frames[candidate - first_tick]
		for item in snapshot.events:
			if power_cue.EVENT.values().has(item.type) or MapView.SUBJECTS.has(item.type) or (item.type == "death" and item.get("cause") == "hunted"):
				_seek(candidate)
				board.set_directing(true)
				var prev: Dictionary = source.frames[candidate - first_tick - 1] if candidate > first_tick else {}
				board.next_cut = -1
				board.direct_frame(snapshot, prev)
				power_cue.cue(snapshot, candidate / clock.ticks_per_second, 1./clock.ticks_per_second)
				get_viewport().set_input_as_handled()
				return
		candidate += direction


func _seek(index: int) -> void:
	clock.playing = false
	step_at_frontier = live != null and not live.finished and index > clock.last_index
	if step_at_frontier:
		live.request_tick()
	else:
		clock.seek(clampi(index, first_tick, clock.last_index))


func _change_speed(direction: int) -> void:
	speed_index = clampi(speed_index + direction, 0, SPEEDS.size() - 1)
	clock.speed = SPEEDS[speed_index]


func _show_tick(index: int, play_events: bool) -> void:
	var snapshot: Dictionary = source.frames[index - first_tick]
	var previous: Dictionary = source.frames[index - first_tick - 1] if index > first_tick else {}
	current_tick = int(snapshot.tick)
	if snapshot.get("terminal_reason", "") == "qi_locked_in_cultivators":
		status_label.text = "Thiên Đạo thất bại · Toàn bộ linh khí nằm trong tu sĩ"
		status_label.z_index = 10
		status_label.show()
	else:
		status_label.hide()
	board.present(snapshot, previous, index)
	if not play_events or index == 0:
		board.focus_cell = Vector2.INF
		board.next_cut = -1
		board.last_subject.clear()
		for cast in prior_casts:
			cast.queue_free()
		prior_casts.clear()
	board.direct_frame(snapshot, previous)
	if not live and play_events and index + 2 < source.frames.size():
		board.direct_frame(source.frames[index+2], source.frames[index+1], 2)
	if not play_events or index == 0:
		power_cue.key = ""
	if snapshot.get("terminal_reason","").is_empty():
		var seconds := index / clock.ticks_per_second
		var casts: Array = snapshot.get("casts", [])
		if casts.is_empty():
			_present_cast(snapshot, seconds, play_events)
		else:
			for cast in casts:
				var view := snapshot.duplicate()
				view.action = cast.action
				view.events = cast.events.duplicate()
				if cast == casts.back():
					for event in snapshot.events:
						if event.type == "qi_transport":
							view.events.append(event)
				_present_cast(view, seconds, true)
	else:
		power_cue.key = ""
		power_cue.field_currents.clear()
	if play_events:
		if index == 0:
			effects.clear()
		effects.enter_tick(snapshot, previous, index / clock.ticks_per_second, 1. / clock.ticks_per_second)
	else:
		effects.clear()

func _present_cast(snapshot: Dictionary, seconds: float, play_events: bool) -> void:
	if play_events and power_cue.EVENT.has(snapshot.action.get("type","none")) and not power_cue.key.is_empty() and seconds < power_cue.start + power_cue.DURATION:
		power_cue.field_currents.clear()
		prior_casts.append(power_cue)
		power_cue = PowerCue.new()
		power_cue.board = board
		add_child(power_cue)
	power_cue.cue(snapshot, seconds, 1./clock.ticks_per_second)
	if board.directing and not prior_casts.is_empty() and is_equal_approx(seconds,power_cue.start):
		var earlier := prior_casts.back() as PowerCue
		if seconds - earlier.start < 1.85:
			board.frame_parallel_casts(earlier.spot, power_cue.spot, int(snapshot.tick))

func _toggle() -> void:
	if live:
		last_arrival_us = 0
		clock.playing = not clock.playing
	else:
		clock.toggle()


func _exit_tree() -> void:
	if replay_worker.is_started():
		replay_worker.wait_to_finish()
	if live:
		live.stop()
