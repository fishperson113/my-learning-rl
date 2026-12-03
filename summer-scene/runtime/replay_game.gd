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
var effects: Effects
var current_tick := -1
var paused := false
var speed_index := 2


func _ready() -> void:
	get_window().content_scale_size = Vector2i(960, 640)
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--replay="):
			replay_path = argument.trim_prefix("--replay=")
		elif argument.begins_with("--seed="):
			world_seed = int(argument.trim_prefix("--seed="))
	status_label = Label.new()
	status_label.position = Vector2(18, 24)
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
	board.landscape = source.landscape
	board.world_seed = world_seed if live else -1
	board.steward_active = live != null and not OS.get_cmdline_user_args().has("--idle")
	add_child(board)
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
	clock.tick_changed.connect(_show_tick)
	clock.start(source.frames.size(), true)
	if live:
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
	var available_index := clock.last_index
	if not live:
		available_index = _prepare_replay_ahead()
	if live and clock.playing:
		# With a thin buffer, stretch the current transition to the producer cadence.
		var headroom := clock.last_index - clock.index
		var target := 1.0
		if headroom < 3 and producer_period > 0.0:
			target = minf(1.0,1.0/(clock.ticks_per_second*clock.speed*producer_period))
		pace = lerpf(pace,target,1.0-exp(-4.0*delta))
	clock.advance(delta*pace, live != null, available_index)
	paused = not clock.playing
	var seconds := (clock.index + clock.phase) / clock.ticks_per_second
	board.set_playback(clock.phase, seconds, clock.playing, clock.speed)
	effects.size_on_map = board.cell_size * 1.55
	effects.hud_cover = board.hud_cover()
	effects.present(seconds)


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


func _seek(index: int) -> void:
	clock.playing = false
	step_at_frontier = live != null and index > clock.last_index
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
	board.present(snapshot, previous, index)
	if play_events:
		if index == 0:
			effects.clear()
		effects.enter_tick(snapshot, previous, index / clock.ticks_per_second)
	else:
		effects.clear()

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
