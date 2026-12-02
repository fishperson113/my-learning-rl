extends RefCounted

signal tick_changed(index: int, play_events: bool)

var index := 0
var last_index := 0
var playing := false
var ticks_per_second := 2.0
var speed := 1.0
var phase := 0.0
var _pending := 0.0


func start(count: int, autoplay: bool) -> void:
	last_index = maxi(0, count - 1)
	index = 0
	phase = 0.0
	_pending = 0.0
	playing = autoplay and last_index > 0
	tick_changed.emit(index, autoplay)


func seek(target: int) -> void:
	index = clampi(target, 0, last_index)
	phase = 1.0
	_pending = 1.0
	tick_changed.emit(index, false)


func toggle() -> void:
	if playing:
		playing = false
	elif index >= last_index:
		start(last_index + 1, true)
	else:
		if is_equal_approx(phase, 1.0):
			_pending = maxf(_pending, 1.0)
		playing = true


func advance(delta: float, streaming := false, available := -1) -> void:
	if not playing or delta <= 0.0:
		return
	_pending += delta * ticks_per_second * speed
	var advances := 0
	var frontier := last_index if available < 0 else mini(last_index, available)
	while _pending >= 1.0 and index < frontier and advances < 16:
		_pending -= 1.0
		index += 1
		advances += 1
		tick_changed.emit(index, true)
	if (streaming or frontier < last_index) and index >= frontier:
		_pending = minf(_pending, 1.0)
		phase = _pending
		return
	if index >= last_index:
		# Give the final tick a full display interval before stopping.
		if _pending >= 1.0:
			playing = false
			_pending = 0.0
			phase = 1.0
			return
	phase = minf(_pending, 1.0)
