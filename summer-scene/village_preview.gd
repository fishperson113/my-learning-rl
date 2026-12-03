extends Node2D

const WIDTH = 384
const HEIGHT = 256
const BANK = Color("#b3a777")
const TREES = [
	Vector2i(13, 45), Vector2i(38, 38), Vector2i(54, 55), Vector2i(25, 70),
	Vector2i(70, 25), Vector2i(97, 45), Vector2i(133, 20), Vector2i(153, 44),
	Vector2i(346, 56), Vector2i(368, 70), Vector2i(324, 79), Vector2i(371, 92),
	Vector2i(336, 102), Vector2i(317, 113), Vector2i(357, 123), Vector2i(378, 130),
	Vector2i(140, 100), Vector2i(20, 127), Vector2i(238, 144), Vector2i(22, 239),
	Vector2i(56, 241), Vector2i(161, 243), Vector2i(211, 240), Vector2i(344, 195),
	Vector2i(370, 191), Vector2i(357, 223), Vector2i(304, 246), Vector2i(371, 250),
]

var elapsed := 0.0
var paused := false
var show_qi := true


func _ready() -> void:
	get_window().content_scale_size = Vector2i(WIDTH, HEIGHT)


func _process(delta: float) -> void:
	if not paused:
		elapsed += delta
	queue_redraw()


func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_SPACE:
				paused = not paused
			KEY_Q:
				show_qi = not show_qi


func _draw() -> void:
	_draw_ground()
	_draw_river()
	_draw_ridge()
	_draw_village()
	for point in TREES:
		_draw_tree(point)
	_draw_actors()
	_draw_smoke(Vector2i(46, 88), 0)
	_draw_smoke(Vector2i(209, 90), 6)
	if show_qi:
		_draw_qi()


func _rect(x: int, y: int, w: int, h: int, color: String) -> void:
	draw_rect(Rect2(x, y, w, h), Color(color))


func _shape(points: Array, color: String) -> void:
	draw_colored_polygon(PackedVector2Array(points), Color(color))


func _draw_ground() -> void:
	_rect(0, 0, WIDTH, HEIGHT, "#72894f")
	for y in range(0, HEIGHT, 8):
		for x in range(0, WIDTH, 8):
			var hash_value := (x * 43 + y * 61 + x * y * 7) % 127
			if hash_value % 4 == 0:
				_rect(x + 2, y + 1, 3, 1, "#91a15b")
			elif hash_value % 5 == 0:
				_rect(x + 3, y + 4, 1, 2, "#587345")
	_shape([Vector2(39, 157), Vector2(66, 120), Vector2(139, 100), Vector2(195, 91),
		Vector2(249, 81), Vector2(266, 76), Vector2(270, 82), Vector2(205, 103),
		Vector2(153, 112), Vector2(98, 137), Vector2(100, 174), Vector2(88, 181),
		Vector2(85, 143), Vector2(59, 156)], "#bba072")
	_shape([Vector2(84, 152), Vector2(226, 138), Vector2(243, 129), Vector2(248, 134),
		Vector2(227, 146), Vector2(87, 163)], "#c5a779")


func _draw_river() -> void:
	var shore := [Vector2(0, 199), Vector2(43, 183), Vector2(98, 178), Vector2(150, 185),
		Vector2(191, 170), Vector2(247, 154), Vector2(293, 155), Vector2(340, 166),
		Vector2(384, 150), Vector2(384, 181), Vector2(343, 200), Vector2(294, 186),
		Vector2(251, 183), Vector2(202, 197), Vector2(152, 216), Vector2(97, 213),
		Vector2(44, 222), Vector2(0, 234)]
	draw_colored_polygon(PackedVector2Array(shore), BANK)
	for index in range(shore.size()):
		shore[index].y += 4 if index < 9 else -4
	_shape(shore, "#337c73")
	for index in range(30):
		var x := (index * 41 + int(elapsed * 6)) % WIDTH
		var y := int(_river_center(x)) + (index * 7 % 16) - 8
		_rect(x, y, 3 + index % 6, 1, "#56a197" if index % 3 else "#84b4a2")
	_rect(90, 176, 18, 37, "#4c4532")
	for y in range(177, 213, 3):
		_rect(91, y, 16, 2, "#bc8b58")
	_rect(91, 176, 1, 36, "#d6a46b")
	_rect(106, 176, 1, 36, "#d6a46b")


func _river_center(x: int) -> float:
	var centers := PackedVector2Array([
		Vector2(0, 216), Vector2(43, 203), Vector2(98, 195), Vector2(150, 200),
		Vector2(191, 185), Vector2(247, 169), Vector2(293, 171), Vector2(340, 182), Vector2(384, 165),
	])
	for index in range(1, centers.size()):
		if x <= centers[index].x:
			var left := centers[index - 1]
			var right := centers[index]
			return lerpf(left.y, right.y, inverse_lerp(left.x, right.x, x))
	return centers[-1].y


func _draw_ridge() -> void:
	_shape([Vector2(162, 0), Vector2(384, 0), Vector2(384, 44), Vector2(341, 47),
		Vector2(321, 59), Vector2(211, 66), Vector2(188, 54), Vector2(158, 47)], "#4e6269")
	for index in range(16):
		var x := 166 + index * 14
		var y := 11 + (index * 17 % 22)
		_shape([Vector2(x - 7, y), Vector2(x + 6, y - 11), Vector2(x + 15, y - 6),
			Vector2(x + 22, y + 12), Vector2(x + 17, y + 30), Vector2(x + 2, y + 24)], "#6f8080")
		_shape([Vector2(x - 7, y), Vector2(x + 6, y - 11), Vector2(x + 9, y - 5),
			Vector2(x + 2, y + 24)], "#8c9690")
	_rect(246, 52, 65, 23, "#69726a")
	for y in range(65, 79, 3):
		_rect(267, y, 16, 2, "#a6a792")
	_draw_house(249, 62)
	_draw_house(305, 61)
	_draw_house(278, 57, true)
	_rect(246, 72, 19, 2, "#b7b5a0")
	_rect(286, 72, 23, 2, "#b7b5a0")
	for x in [248, 258, 288, 298, 308]:
		_rect(x, 69, 2, 5, "#858f83")


func _draw_village() -> void:
	_draw_house(55, 115)
	_draw_house(101, 101)
	_draw_house(172, 140)
	_draw_house(219, 117)
	for field in [Rect2i(24, 147, 48, 27), Rect2i(116, 147, 40, 29), Rect2i(181, 149, 40, 21)]:
		draw_rect(Rect2(field), Color("#765f3e"))
		for y in range(field.position.y + 4, field.end.y - 1, 6):
			_rect(field.position.x + 1, y + 1, field.size.x - 2, 1, "#a28350")
			for x in range(field.position.x + 3, field.end.x - 2, 5):
				_rect(x, y - 1, 3, 2, "#587c3d")
				_rect(x + 1, y - 2, 1, 1, "#a6b95c")


func _draw_house(x: int, y: int, temple: bool = false) -> void:
	var half := 20 if temple else 14
	_rect(x - half, y - 13, half * 2, 14, "#8e7955")
	_rect(x - half + 4, y - 12, half * 2 - 8, 11, "#dbc18d")
	_rect(x - 3, y - 9, 6, 9, "#494238")
	_rect(x - half + 4, y - 8, 4, 3, "#765c44")
	_rect(x + half - 8, y - 8, 4, 3, "#765c44")
	var edge := 5 if temple else 2
	_shape([Vector2(x - half - edge, y - 12), Vector2(x - half + 5, y - 27),
		Vector2(x + half - 5, y - 27), Vector2(x + half + edge, y - 12)], "#633d32")
	_shape([Vector2(x - half, y - 14), Vector2(x - half + 6, y - 25),
		Vector2(x + half - 6, y - 25), Vector2(x + half, y - 14)], "#b36946")
	for row in range(3):
		var width := half * 2 - 12 + row * 4
		_rect(x - (width >> 1), y - 24 + row * 4, width, 1, "#d59460")
	if temple:
		_shape([Vector2(x - 14, y - 22), Vector2(x - 7, y - 34), Vector2(x + 7, y - 34),
			Vector2(x + 14, y - 22)], "#854d39")
		_rect(x - 12, y - 24, 24, 1, "#cb8958")
		_rect(x - 15, y - 28, 30, 2, "#d59c60")
		_rect(x - 9, y - 35, 18, 1, "#d59c60")


func _draw_tree(point: Vector2i) -> void:
	var x := point.x
	var y := point.y
	_rect(x - 7, y - 1, 14, 3, "#61784b")
	_rect(x - 2, y - 13, 4, 13, "#695643")
	_shape([Vector2(x - 14, y - 10), Vector2(x - 14, y - 19), Vector2(x - 8, y - 21),
		Vector2(x - 8, y - 26), Vector2(x + 7, y - 26), Vector2(x + 7, y - 22),
		Vector2(x + 14, y - 22), Vector2(x + 14, y - 11), Vector2(x + 7, y - 7),
		Vector2(x - 6, y - 7)], "#365c40")
	_rect(x - 10, y - 20, 16, 7, "#648749")
	_rect(x - 5, y - 24, 10, 5, "#81a157")
	_rect(x + 2, y - 18, 9, 5, "#527747")


func _draw_actors() -> void:
	_draw_person(Vector2i(70 + int(sin(elapsed * 1.1) * 9), 143), "#af754a")
	_draw_person(Vector2i(126 + int(sin(elapsed * 0.8 + 1.0) * 11), 145), "#b9a178")
	_draw_person(Vector2i(199 + int(sin(elapsed * 1.2 + 4.0) * 7), 147), "#806451")
	_draw_person(Vector2i(281 + int(sin(elapsed * 0.85) * 7), 72), "#78c7cd")
	_draw_animal(Vector2i(279 + int(sin(elapsed * 0.7) * 13), 118), "#bc9057", true)
	_draw_animal(Vector2i(294 + int(sin(elapsed * 0.7 + 1.1) * 12), 135), "#bc9057", true)
	_draw_animal(Vector2i(339 + int(sin(elapsed * 0.9) * 7), 140), "#85918a", false)


func _draw_person(point: Vector2i, cloth: String) -> void:
	var stride := int(elapsed * 8.0) % 2
	_rect(point.x - 4, point.y, 9, 1, "#4a6241")
	_rect(point.x - 3, point.y - 7, 7, 7, "#403b32")
	_rect(point.x - 2, point.y - 6, 5, 5, cloth)
	_rect(point.x - 2, point.y - 11, 5, 4, "#d3aa7d")
	_rect(point.x - 3, point.y - 12, 7, 2, "#453e37")
	_rect(point.x - 2 + stride, point.y - 1, 1, 2, "#403b32")
	_rect(point.x + 2 - stride, point.y - 1, 1, 2, "#403b32")


func _draw_animal(point: Vector2i, fur: String, antlers: bool) -> void:
	_rect(point.x - 5, point.y - 4, 8, 3, fur)
	_rect(point.x + 2, point.y - 6, 3, 3, fur)
	_rect(point.x - 4, point.y - 1, 1, 2, "#48463a")
	_rect(point.x + 2, point.y - 1, 1, 2, "#48463a")
	if antlers:
		_rect(point.x + 4, point.y - 9, 1, 3, "#e7c287")


func _draw_qi() -> void:
	var vein := PackedVector2Array([Vector2(217, 40), Vector2(225, 31), Vector2(225, 26),
		Vector2(235, 21), Vector2(240, 13)])
	draw_polyline(vein, Color("#287e77"), 5)
	draw_polyline(vein, Color("#2dd4bf"), 2)
	for index in range(9):
		var drift := int(elapsed * 9.0 + index * 7) % 35
		_rect(216 + (index * 11 % 29), 45 - drift, 1, 2, "#9bf5d5" if index % 2 else "#50d9bf")


func _draw_smoke(origin: Vector2i, phase: int) -> void:
	for index in range(3):
		var rise := (int(elapsed * 5.0) + phase + index * 5) % 16
		var drift := rise >> 2
		draw_rect(Rect2(origin.x + drift, origin.y - rise, 2 + drift, 2),
			Color(0.91, 0.87, 0.71, (16 - rise) / 36.0))
