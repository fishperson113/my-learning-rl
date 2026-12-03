extends Node2D

const ROOT = "res://assets/"
const MAP_ORIGIN = Vector2(13, 40)
const CELL = 15
const VIEW := Rect2(18, 70, 924, 506)
const SPRITE_SCALE = {"mortal": 1.10, "cultivator": 1.18, "herbivore": 1.10, "predator": 1.16,
	"tree": 1.78, "village": 2.32, "sect": 2.70}
const POPULATION = {"mortal": "Người phàm", "cultivator": "Tu sĩ", "herbivore": "Thú ăn cỏ",
	"predator": "Thú săn mồi", "village": "Làng", "sect": "Tông môn"}
const POWER_LABELS = {"smooth_qi": "San linh khí", "tribulation": "Thiên kiếp",
	"create_species": "Kiến tạo", "support_village": "Hỗ trợ làng", "change_terrain": "Đổi địa hình",
	"modify_blueprint": "Đổi bản thể", "guide_entity": "Chỉ dẫn"}
const TERRAIN = ["tile_grass", "tile_water", "tile_mountain", "qi_outcrop"]
const ENTITY_TEXTURES = {
	"mortal": "mortal_farmer_01", "cultivator": "cultivator_robe_01",
	"tree": "tree_clump", "herbivore": "herbivore_deer_01", "predator": "predator_wolf_01",
	"village": "village_house", "sect": "sect_gate",
}

signal step_requested(offset: int)
signal playback_requested
signal seek_requested(index: int)
signal speed_requested(direction: int)

var ground: ColorRect
var ground_material: ShaderMaterial
var ground_cells: Array = []
var outcrops := PackedInt32Array()
var ridges: Array = []
var ridge_textures: Array[Texture2D] = []
var landscape: Array = []
var batch: MultiMeshInstance2D
var terrain_details: Node2D
var faction_marks: Texture2D
var world_seed := -1
var steward_active := false
var managed := false
var current_frame: Dictionary = {}
var playback_phase := 1.0
var playback_seconds := 0.0
var playing := false
var cell_size := float(CELL)
var fit_cell := float(CELL)
var map_origin := MAP_ORIGIN
var zoom := 1.0
var view_offset := Vector2.ZERO
var debug_open := false
var layers_open := false
var speed := 1.0
var speed_label: Label
var play_button: Button
var layer_controls: Array[Control] = []
var dragging := false
var entrances: Dictionary
var building_hits: Array = []
var occupants: Dictionary
var population: Dictionary
var timeline: HSlider
var kit: Dictionary
var sample: Dictionary
var modes: Array
var mode := "world"
var last_overlay := "qi"
var overlay_alpha := 0.56
var show_entities := true
var frame_index := 0
var inspected := Vector2i(-1, -1)
var pinned := Vector2i(-1, -1)
var grid := Vector2i.ZERO
var buttons: Dictionary
var textures: Dictionary
var actor_frames: Dictionary
var art: Dictionary
var heading_font: Font
var body_font: Font
var hud: Control
var icon_atlas: Texture2D


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	kit = _data("frontend_manifest.json")
	if not managed:
		sample = _data("art/overlay_sample.json")
		grid = Vector2i(int(sample.grid.w), int(sample.grid.h))
	modes = kit.overlays.modes.keys()
	overlay_alpha = kit.overlays.opacity
	cell_size = minf(180.0 / grid.x, 180.0 / grid.y)
	if managed:
		_build_ground()
		fit_cell = floorf(minf(VIEW.size.x / grid.x, VIEW.size.y / grid.y))
		fit_cell = maxf(1.0, fit_cell)
		_layout_map()
	body_font = _font(kit.ui.fonts.regular)
	heading_font = _font(kit.ui.fonts.semibold)
	icon_atlas = _texture("ui/" + kit.ui.iconAtlas)
	art = _data("art/manifest.json")
	for file in TERRAIN:
		textures[file] = _texture("art/" + file + ".png")
	if managed:
		textures.ambient_motion = _texture("art/" + art.ambientMotion.file)
		for ridge_name in art.get("ridgeVariants",["mountain_ridge.png"]):
			ridge_textures.append(_texture("art/" + ridge_name))
		for variants in art.propVariants.values():
			for file in variants:
				textures[file] = _texture("art/" + file + ".png")
	for kind in ENTITY_TEXTURES:
		var file: String = ENTITY_TEXTURES[kind]
		if not textures.has(file):
			textures[file] = _texture("art/" + file + ".png")
		if art.characters.has(file):
			var actor: Dictionary = art.characters[file]
			var frame: int = int(actor.clips.idle.directions.south[0])
			actor_frames[file] = Rect2(frame % int(actor.columns) * 64,
				floori(float(frame) / float(actor.columns)) * 64, 64, 64)
	if managed:
		terrain_details = Node2D.new()
		terrain_details.z_index = -1
		add_child(terrain_details)
		terrain_details.draw.connect(_draw_managed_terrain)
		batch = preload("res://runtime/entity_batch.gd").new()
		batch.configure(_texture("art/world_entity_atlas.png"), _data("art/world_entity_atlas.json"))
		add_child(batch)
		if FileAccess.file_exists(ROOT+"art/faction_marks.png"):
			faction_marks = _texture("art/faction_marks.png")
		_layout_map()
	_build_controls()
	_select("world")


func present(snapshot: Dictionary, previous: Dictionary, index: int) -> void:
	var changed_ground := not is_same(snapshot.terrain,ground_cells)
	if changed_ground:
		var baked: Dictionary = snapshot.get("ground_art",{})
		if baked.is_empty():
			baked = preload("res://runtime/ground_data.gd").bake(snapshot.terrain,grid)
		ground_material.set_shader_parameter("habitats", ImageTexture.create_from_image(baked.mask))
		ridges = baked.ridges
		outcrops = baked.outcrops
		ground_cells = snapshot.terrain
	var data: Dictionary = snapshot.get("graphics",{})
	if data.is_empty():
		data = batch.prepare(snapshot, previous, ENTITY_TEXTURES, SPRITE_SCALE, art, batch.clips)
	batch.install(data)
	var layer := _layer_key(snapshot)
	var layer_changed := mode != "world" and not is_same(current_frame.get("layers",{}).get(layer),
		snapshot.layers.get(layer))
	if buttons.has("ecology"):
		var ecology_entry: Dictionary = kit.overlays.forage if snapshot.layers.has("forage") else kit.overlays.modes.ecology
		buttons.ecology.tooltip_text = ecology_entry.unit + " · F4"
	current_frame = snapshot
	frame_index = index
	population = data.population
	entrances = data.entrances
	if changed_ground or layer_changed:
		terrain_details.queue_redraw()
	timeline.set_value_no_signal(index)
	queue_redraw()


func set_playback(fraction: float, seconds: float, active: bool, multiplier: float) -> void:
	if fraction == playback_phase and seconds == playback_seconds and playing == active and speed == multiplier:
		return
	playback_phase = fraction
	playback_seconds = seconds
	ground_material.set_shader_parameter("world_seconds",seconds)
	if playing != active:
		playing = active
		play_button.icon = _icon("pause" if playing else "play")
	if speed != multiplier:
		speed = multiplier
		speed_label.text = "%s×" % str(speed)
	queue_redraw()


func cell_position(cell: Vector2) -> Vector2:
	return map_origin + (cell + Vector2(0.5, 0.62)) * cell_size


func hud_cover() -> Rect2:
	if debug_open:
		return Rect2(686, 81, 244, 291 + current_frame.get("uses", {}).size() * 19)
	if layers_open:
		return Rect2(696, 70, 246, 254)
	return Rect2()


func _process(_delta: float) -> void:
	var mouse_pos := get_local_mouse_position()
	var mouse := mouse_pos - map_origin
	var cell := Vector2i(floori(mouse.x / cell_size), floori(mouse.y / cell_size))
	if not Rect2i(Vector2i.ZERO, grid).has_point(cell) or (managed and not VIEW.has_point(mouse_pos)):
		cell = Vector2i(-1, -1)
	if managed and mode == "world" and show_entities and VIEW.has_point(mouse_pos):
		for j in range(building_hits.size() - 1, -1, -1):
			var hit: Dictionary = building_hits[j]
			if hit.box.has_point(mouse_pos):
				cell = hit.cell
				break
	if cell != inspected:
		inspected = cell
		queue_redraw()


func _input(event: InputEvent) -> void:
	if managed and event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_SPACE:
			playback_requested.emit()
			get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if managed and event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_RIGHT:
			dragging = event.pressed and VIEW.has_point(event.position)
			return
		if event.pressed and (event.button_index == MOUSE_BUTTON_WHEEL_UP or event.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			_zoom_at(event.position, 1.18 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / 1.18)
			return
	if managed and event is InputEventMouseMotion and dragging:
		if not (event.button_mask & MOUSE_BUTTON_MASK_RIGHT):
			dragging = false
		else:
			view_offset += event.relative
			_layout_map()
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if inspected.x >= 0:
			pinned = Vector2i(-1, -1) if pinned == inspected else inspected
			queue_redraw()
	if event is not InputEventKey or not event.pressed or event.echo:
		return
	if event.keycode >= KEY_F1 and event.keycode < KEY_F1 + modes.size():
		_select(modes[event.keycode - KEY_F1])
	elif event.keycode == KEY_Q:
		_select(last_overlay if mode == "world" else "world")
	elif event.keycode == KEY_ESCAPE:
		pinned = Vector2i(-1, -1)
		_select("world")
		if managed:
			debug_open = false
			if layers_open:
				_toggle_layers()
	elif event.keycode == KEY_RIGHT:
		_step(1)
	elif event.keycode == KEY_LEFT:
		_step(-1)
	elif managed and event.keycode == KEY_UP:
		speed_requested.emit(1)
	elif managed and event.keycode == KEY_DOWN:
		speed_requested.emit(-1)
	elif managed and event.keycode == KEY_B:
		_toggle_debug()
		get_viewport().set_input_as_handled()
	elif managed and event.keycode == KEY_L:
		_toggle_layers()
	elif managed and event.keycode == KEY_HOME:
		zoom = 1.0
		view_offset = Vector2.ZERO
		_layout_map()


func _build_ground() -> void:
	var backdrop := ColorRect.new()
	backdrop.color = Color("#16201e")
	backdrop.size = Vector2(960, 640)
	backdrop.z_index = -2
	backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(backdrop)
	ground = ColorRect.new()
	ground.z_index = -1
	ground.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ground_material = ShaderMaterial.new()
	ground_material.shader = preload("res://assets/shaders/meadow_terrain.gdshader")
	ground_material.set_shader_parameter("meadow", _texture("art/meadow_ground.png"))
	ground_material.set_shader_parameter("map_size", Vector2(grid))
	var soil := Image.create_empty(grid.x, grid.y, false, Image.FORMAT_RGB8)
	for i in range(landscape.size()):
		var value := float(landscape[i]) / 100.0
		soil.set_pixel(i % grid.x, floori(float(i) / grid.x), Color(maxf(value, 0), maxf(-value, 0), 0))
	ground_material.set_shader_parameter("landscape", ImageTexture.create_from_image(soil))
	ground.material = ground_material
	add_child(ground)


func _layout_map() -> void:
	cell_size = fit_cell * zoom
	var map_size := Vector2(grid) * cell_size
	var max_offset := ((map_size - VIEW.size) * 0.5).max(Vector2.ZERO)
	view_offset = view_offset.clamp(-max_offset, max_offset)
	map_origin = (VIEW.get_center() - map_size * 0.5 + view_offset).round()
	var visible_ground := VIEW.intersection(Rect2(map_origin, map_size))
	ground.position = visible_ground.position
	ground.size = visible_ground.size
	ground_material.set_shader_parameter("view_origin", (ground.position - map_origin) / cell_size)
	ground_material.set_shader_parameter("view_extent", ground.size / cell_size)
	if batch:
		batch.place(map_origin,cell_size,visible_ground)
		terrain_details.queue_redraw()
	queue_redraw()


func _zoom_at(anchor: Vector2, factor: float) -> void:
	if not VIEW.has_point(anchor):
		return
	var next := clampf(zoom * factor, 1.0, maxf(3.0, 72.0 / fit_cell))
	var ratio := next / zoom
	view_offset = anchor - VIEW.get_center() - (anchor - VIEW.get_center() - view_offset) * ratio
	zoom = next
	_layout_map()


func _select(key: String) -> void:
	if terrain_details:
		terrain_details.queue_redraw()
	mode = key if mode != key else "world"
	if mode != "world":
		last_overlay = mode
	for item in buttons:
		buttons[item].set_pressed_no_signal(item == mode)
	queue_redraw()


func _step(offset: int) -> void:
	if managed:
		step_requested.emit(offset)
		return
	frame_index = posmod(frame_index + offset, sample.frames.size())
	queue_redraw()


func _build_controls() -> void:
	hud = Control.new()
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var theme := Theme.new()
	theme.default_font = body_font
	theme.default_font_size = 15 if managed else 9
	theme.set_color("font_color", "Button", Color(kit.ui.colors.text))
	theme.set_color("font_hover_color", "Button", Color("#fff6d5"))
	for state in ["normal", "hover", "pressed", "focus", "disabled"]:
		theme.set_stylebox(state, "Button", _style(state))
	theme.set_stylebox("panel", "TooltipPanel", _style("tooltip"))
	hud.theme = theme
	add_child(hud)
	if managed:
		_build_replay_hud()
		return
	var emblem := TextureRect.new()
	emblem.texture = textures.qi_outcrop
	emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	emblem.position = Vector2(209, 14)
	emblem.size = Vector2(18, 18)
	emblem.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mask := ShaderMaterial.new()
	mask.shader = load(ROOT + "shaders/ui_alpha_mask.gdshader")
	mask.set_shader_parameter("mask_texture", _texture("ui/" + kit.ui.masks.mask_disc.file))
	emblem.material = mask
	hud.add_child(emblem)
	for i in range(modes.size()):
		var key: String = modes[i]
		var entry: Dictionary = kit.overlays.modes[key]
		var button := _button(entry.label, entry.icon, Rect2(239, 16 + i * 22, 115, 21), _select.bind(key))
		button.toggle_mode = true
		button.tooltip_text = entry.get("unit", "Cảnh bình thường") + " · " + entry.key
		buttons[key] = button
	var entities := _button("Thực thể", "population", Rect2(239, 228, 115, 22), _toggle_entities)
	entities.toggle_mode = true
	entities.set_pressed_no_signal(show_entities)
	_button("‹", "", Rect2(146, 12, 21, 21), _step.bind(-1))
	_button("›", "", Rect2(174, 12, 21, 21), _step.bind(1))
	var opacity := HSlider.new()
	opacity.position = Vector2(274, 205)
	opacity.size = Vector2(78, 15)
	opacity.min_value = 0.20
	opacity.max_value = 0.75
	opacity.step = 0.01
	opacity.value = overlay_alpha
	opacity.add_theme_stylebox_override("slider", _style("track"))
	opacity.add_theme_icon_override("grabber", _icon("pin"))
	opacity.add_theme_icon_override("grabber_highlight", _icon("pin"))
	opacity.tooltip_text = "Độ đậm lớp phủ"
	opacity.value_changed.connect(_set_opacity)
	hud.add_child(opacity)


func _build_replay_hud() -> void:
	_button("Lớp bản đồ", "overlay", Rect2(684, 18, 114, 34), _toggle_layers)
	_button("Thống kê", "population", Rect2(806, 18, 136, 34), _toggle_debug)
	var previous := _button("‹", "", Rect2(18, 594, 34, 32), _step.bind(-1))
	previous.tooltip_text = "Lùi một bước"
	play_button = _button("", "play", Rect2(57, 594, 38, 32), func(): playback_requested.emit())
	play_button.tooltip_text = "Phát hoặc tạm dừng · Space"
	var next := _button("›", "", Rect2(100, 594, 34, 32), _step.bind(1))
	next.tooltip_text = "Tiến một bước"
	var slower := _button("−", "", Rect2(795, 594, 34, 32), func(): speed_requested.emit(-1))
	slower.tooltip_text = "Giảm tốc · ↓"
	var faster := _button("+", "", Rect2(908, 594, 34, 32), func(): speed_requested.emit(1))
	faster.tooltip_text = "Tăng tốc · ↑"
	speed_label = Label.new()
	speed_label.text = "1×"
	speed_label.position = Vector2(833, 594)
	speed_label.size = Vector2(71, 32)
	speed_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	speed_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	speed_label.add_theme_font_override("font", heading_font)
	hud.add_child(speed_label)
	timeline = HSlider.new()
	timeline.position = Vector2(152, 601)
	timeline.size = Vector2(620, 22)
	timeline.step = 1
	timeline.add_theme_stylebox_override("slider", _style("track"))
	timeline.add_theme_icon_override("grabber", _icon("pin"))
	timeline.add_theme_icon_override("grabber_highlight", _icon("pin"))
	timeline.value_changed.connect(func(value): seek_requested.emit(int(value)))
	hud.add_child(timeline)
	for i in range(modes.size()):
		var key: String = modes[i]
		var entry: Dictionary = kit.overlays.modes[key]
		var button := _button(entry.label, entry.icon, Rect2(706, 78 + i * 35, 224, 32), _select.bind(key))
		button.toggle_mode = true
		button.tooltip_text = entry.get("unit", "Cảnh bình thường") + " · " + entry.key
		buttons[key] = button
		layer_controls.append(button)
	var entities := _button("Thực thể", "population", Rect2(706, 257, 224, 30), _toggle_entities)
	entities.toggle_mode = true
	entities.set_pressed_no_signal(show_entities)
	layer_controls.append(entities)
	var opacity := HSlider.new()
	opacity.position = Vector2(807, 298)
	opacity.size = Vector2(119, 18)
	opacity.min_value = 0.20
	opacity.max_value = 0.75
	opacity.step = 0.01
	opacity.value = overlay_alpha
	opacity.add_theme_stylebox_override("slider", _style("track"))
	opacity.add_theme_icon_override("grabber", _icon("pin"))
	opacity.add_theme_icon_override("grabber_highlight", _icon("pin"))
	opacity.tooltip_text = "Độ đậm lớp phủ"
	opacity.value_changed.connect(_set_opacity)
	hud.add_child(opacity)
	layer_controls.append(opacity)
	for control in layer_controls:
		control.hide()


func _toggle_layers() -> void:
	layers_open = not layers_open
	if layers_open:
		debug_open = false
	for control in layer_controls:
		control.visible = layers_open
	queue_redraw()


func _toggle_debug() -> void:
	debug_open = not debug_open
	if debug_open and layers_open:
		_toggle_layers()
	queue_redraw()


func _toggle_entities() -> void:
	show_entities = not show_entities
	queue_redraw()


func _set_opacity(value: float) -> void:
	if terrain_details:
		terrain_details.queue_redraw()
	overlay_alpha = value
	queue_redraw()


func _layer_key(frame: Dictionary) -> String:
	return "forage" if mode == "ecology" and frame.layers.has("forage") else mode


func _draw() -> void:
	if not managed:
		draw_rect(Rect2(0, 0, 384, 256), Color("#16201e"))
	if grid == Vector2i.ZERO:
		return
	var frame: Dictionary = current_frame if managed else sample.frames[frame_index]
	if frame.is_empty():
		return
	var layer := _layer_key(frame)
	var entry: Dictionary = kit.overlays.forage if layer == "forage" else kit.overlays.modes[mode]
	var values: Array = frame.layers.get(layer, [])
	var map_box := Rect2(map_origin, Vector2(grid) * cell_size)
	var clip_box := map_box.intersection(VIEW) if managed else map_box
	if managed:
		draw_rect(VIEW.grow(1), Color("#78674c"), false)
	else:
		draw_rect(map_box.grow(1), Color("#ad8757"))
		_caption("Lớp bản đồ", Vector2(13, 23), 15, true)
		_caption("Tick %d" % int(frame.tick), Vector2(70, 34), 8)
	if managed:
		batch.visible = show_entities
		batch.animate(playback_phase,playback_seconds)
		if show_entities:
			_draw_marks_and_doors(clip_box)
	else:
		_draw_tiles(frame, clip_box, values, entry, self)
		if show_entities:
			_draw_sample_entities(frame.entities, clip_box)
	var active := inspected if pinned.x < 0 else pinned
	if managed and mode == "world" and pinned.x < 0 and not (show_entities and entrances.has(active)):
		active = Vector2i(-1, -1)
	var readout := ""
	if active.x >= 0:
		var box := Rect2(map_origin + Vector2(active) * cell_size, Vector2.ONE * cell_size)
		if box.intersects(clip_box):
			draw_rect(box.intersection(clip_box), Color("#fff6d5"), false, 1)
		var index := active.y * grid.x + active.x
		readout = "Ô %d,%d" % [active.x, active.y]
		if index < values.size():
			readout += " · %d %s" % [int(values[index]), entry.unit]
			if mode == "flow" and int(values[index]) > 0:
				readout = "%d,%d · +%d %s" % [active.x, active.y, int(values[index]), entry.unit]
		if managed and show_entities and entrances.has(active):
			readout += " · Trong nhà: %d" % int(occupants.get(active, 0))
	if managed:
		_draw_replay_hud(frame, entry, not values.is_empty(), readout)
	else:
		_caption(readout if not readout.is_empty() else "Rê lên ô để đọc giá trị", Vector2(13, 240), 9)
		_draw_legend(entry, not values.is_empty())


func _draw_managed_terrain() -> void:
	if current_frame.is_empty():
		return
	var bounds := VIEW.intersection(Rect2(map_origin,Vector2(grid)*cell_size))
	var layer := _layer_key(current_frame)
	var values: Array = current_frame.layers.get(layer,[])
	var entry: Dictionary = kit.overlays.forage if layer == "forage" else kit.overlays.modes[mode]
	_draw_tiles(current_frame,bounds,values,entry,terrain_details)
	_draw_ridges(bounds,not values.is_empty())


func _draw_tiles(frame: Dictionary, clip_box: Rect2, values: Array, entry: Dictionary, canvas: Node2D) -> void:
	var sparse := managed and values.is_empty()
	for slot in range(outcrops.size() if sparse else frame.terrain.size()):
		var i := outcrops[slot] if sparse else slot
		var map_cell := Vector2i(i % grid.x, floori(float(i) / grid.x))
		var rect := Rect2(map_origin + Vector2(map_cell) * cell_size, Vector2.ONE * cell_size)
		if not rect.intersects(clip_box):
			continue
		var terrain_id: int = int(frame.terrain[i])
		if not managed or terrain_id == 3:
			if terrain_id == 3 and not managed:
				_draw_clipped_texture(textures.tile_mountain, rect, clip_box, Color.WHITE, canvas)
			var tint := Color("#c3c6b1") if not values.is_empty() else Color.WHITE
			_draw_clipped_texture(textures[TERRAIN[terrain_id]], rect, clip_box, tint, canvas)
		if i < values.size():
			_draw_value(rect, clip_box, int(values[i]), entry, canvas)


func _draw_value(box: Rect2, clip_box: Rect2, value: int, entry: Dictionary, canvas: Node2D) -> void:
	var band := 0
	for threshold in entry.thresholds:
		if value >= int(threshold):
			band += 1
	var color := Color(entry.colors[band])
	if color.a == 0:
		return
	color.a = overlay_alpha
	var clipped := box.grow(-1).intersection(clip_box)
	if clipped.has_area():
		canvas.draw_rect(clipped, color)
	if mode == "flow" and clip_box.grow(-3).has_point(box.get_center()):
		var center := box.get_center().floor()
		var symbol := Color("#ffe1bf") if value < 0 else Color("#d4f8e8")
		canvas.draw_line(center + Vector2(-2, 0), center + Vector2(2, 0), symbol)
		if value > 0:
			canvas.draw_line(center + Vector2(0, -2), center + Vector2(0, 2), symbol)


func _draw_clipped_texture(texture: Texture2D, box: Rect2, clip_box: Rect2, tint: Color, canvas: Node2D) -> void:
	var clipped := box.intersection(clip_box)
	if not clipped.has_area():
		return
	var ratio := texture.get_size() / box.size
	var region := Rect2((clipped.position - box.position) * ratio, clipped.size * ratio)
	canvas.draw_texture_rect_region(texture, clipped, region, tint)


func _draw_ridges(clip_box: Rect2, muted: bool) -> void:
	for ridge: Rect2 in ridges:
		var base := cell_position(ridge.position)
		var extent := ridge.size * cell_size
		var box := Rect2((base - extent * Vector2(0.5, 0.80)).round(), extent)
		var variant := int(hash(Vector2i(ridge.position.round()))) % ridge_textures.size()
		_draw_clipped_texture(ridge_textures[variant], box, clip_box,
			Color(0.81, 0.85, 0.87, 0.63) if muted else Color.WHITE, terrain_details)


func _draw_marks_and_doors(clip_box: Rect2) -> void:
	building_hits.clear()
	occupants.clear()
	for b in batch.buildings:
		var side: float = b.size * cell_size
		var center: Vector2 = map_origin + b.center * cell_size
		var facade := Rect2(center - Vector2(.35,.52)*side,Vector2(.70,.55)*side)
		building_hits.append({"cell":b.cell,"box":facade.intersection(clip_box)})
	for r in batch.residents:
		if r[0] == r[1] or (r[2] and playback_phase <= .30):
			occupants[r[0]] = int(occupants.get(r[0],0)) + 1
		elif r[3] and playback_phase >= .70:
			occupants[r[1]] = int(occupants.get(r[1],0)) + 1
	if faction_marks:
		for m in batch.markers:
			if (m[4] and playback_phase <= .30) or (m[5] and playback_phase >= .70):
				continue
			var anchor: Vector2 = map_origin + (m[0] + m[1]*playback_phase)*cell_size
			var side := maxf(4., cell_size*(.60 if m[6] else .35))
			var point := anchor - Vector2(side*.5,cell_size*float(m[2])*.73+side)
			var rect := Rect2(point,Vector2.ONE*side)
			if clip_box.encloses(rect):
				draw_texture_rect_region(faction_marks,rect,Rect2(16*int(m[3]),0,16,16))


func _draw_sample_entities(entities: Array, map_box: Rect2) -> void:
	var ordered := entities.duplicate()
	ordered.sort_custom(func(a, b): return a.y < b.y if a.y != b.y else a.id < b.id)
	for entity in ordered:
		if not ENTITY_TEXTURES.has(entity.kind):
			continue
		var file: String = ENTITY_TEXTURES[entity.kind]
		var center := cell_position(Vector2(entity.x,entity.y)).round()
		var side := 28.0 * cell_size / CELL
		var box := Rect2((center-Vector2(.5,.8125)*side).round(),Vector2.ONE*side)
		var visible_box := box.intersection(map_box)
		if visible_box.has_area():
			var source: Rect2 = actor_frames.get(file,Rect2(0,0,64,64))
			var ratio := source.size / box.size
			draw_texture_rect_region(textures[file],visible_box,Rect2(source.position+
				(visible_box.position-box.position)*ratio,visible_box.size*ratio))


func _draw_replay_hud(frame: Dictionary, entry: Dictionary, available: bool, readout: String) -> void:
	_caption("Thiên Đạo", Vector2(18, 43), 28, true)
	_caption("%d × %d ô" % [grid.x, grid.y], Vector2(182, 41), 15)
	if world_seed >= 0:
		var mode_name := "Thiên Đạo chủ động" if steward_active else "Tự vận hành"
		_caption("Seed %d · %s" % [world_seed, mode_name], Vector2(292, 41), 14)
	var power: Dictionary = frame.get("last_power", {})
	if not power.is_empty() and frame.tick - power.at < 12:
		var message: String = POWER_LABELS.get(power.type, power.type)
		if power.effect.has("food_added"):
			message += " · +%d lương" % int(power.effect.food_added)
		elif power.effect.has("qi_gain_at_depleted_trees"):
			message += " · %+d khí ở cây" % int(power.effect.qi_gain_at_depleted_trees)
		var width := heading_font.get_string_size(message, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
		draw_rect(Rect2(252, 62, width + 20, 28), Color("#16201edb"))
		_caption(message, Vector2(262, 81), 14, true)
	if not readout.is_empty():
		draw_rect(Rect2(26, 540, 332, 28), Color("#16201edb"))
		_caption(readout, Vector2(36, 559), 14)
	if layers_open:
		draw_rect(Rect2(696, 70, 246, 254), Color("#192521f2"))
		draw_rect(Rect2(696, 70, 246, 254), Color("#78674c"), false)
		_caption("Độ đậm", Vector2(711, 311), 14)
	if mode != "world":
		var legend_y := 302 if layers_open else 84
		var legend := Rect2(24, legend_y, 202, 48 + entry.get("labels", []).size() * 19)
		draw_rect(legend, Color("#16201ee8"))
		_caption(entry.label, legend.position + Vector2(12, 24), 16, true)
		if not available:
			_caption("Chưa có dữ liệu", legend.position + Vector2(12, 45), 13)
		else:
			for i in range(entry.labels.size()):
				var row := legend.position + Vector2(12, 38 + i * 19)
				var swatch := Color(entry.colors[i])
				draw_rect(Rect2(row, Vector2(11, 11)), swatch if swatch.a else Color("#57594b"), swatch.a > 0)
				_caption(entry.labels[i], row + Vector2(19, 11), 13)
	if debug_open:
		_draw_debug(frame)


func _draw_debug(frame: Dictionary) -> void:
	var uses: Dictionary = frame.get("uses", {})
	var box := hud_cover()
	draw_rect(box, Color("#16201ef2"))
	draw_rect(box, Color("#816f53"), false)
	_caption("Thống kê · Tick %d" % int(frame.tick), Vector2(701, 111), 17, true)
	draw_line(Vector2(701, 124), Vector2(915, 124), Color("#5a604d"))
	var y := 148
	for kind in POPULATION:
		_caption(POPULATION[kind], Vector2(701, y), 14)
		_caption(str(population.get(kind, 0)), Vector2(882, y), 14, true)
		y += 22
	draw_line(Vector2(701, y - 7), Vector2(915, y - 7), Color("#5a604d"))
	var total: Variant = frame.get("total_energy")
	_caption("Tổng linh khí", Vector2(701, y + 15), 14)
	_caption(str(int(total)) if total != null else "—", Vector2(852, y + 15), 14, true)
	var interventions := 0
	for count in uses.values():
		interventions += int(count)
	_caption("Lần can thiệp", Vector2(701, y + 39), 14)
	_caption(str(interventions), Vector2(882, y + 39), 14, true)
	for key in uses:
		y += 19
		_caption(POWER_LABELS.get(key, key), Vector2(715, y + 39), 12)
		_caption(str(uses[key]), Vector2(882, y + 39), 12, true)
	_caption("B · Ẩn thống kê", Vector2(701, y + 67), 12)


func _draw_legend(entry: Dictionary, available: bool) -> void:
	draw_rect(Rect2(234, 129, 126, 72), Color("#222d29"))
	if not available:
		_caption("Cảnh bình thường" if mode == "world" else "Chưa có dữ liệu", Vector2(242, 149), 9)
	else:
		for i in range(entry.labels.size()):
			var y := 135 + i * 12
			var color := Color(entry.colors[i])
			draw_rect(Rect2(242, y, 8, 8), color if color.a > 0 else Color("#57594b"), color.a > 0)
			_caption(entry.labels[i], Vector2(256, y + 8), 8)
	_caption("Độ đậm", Vector2(242, 215), 8)
	_caption("Q lớp phủ · Space phát/dừng" if managed else "Q · Tắt lớp phủ", Vector2(13, 252), 8)


func _caption(text: String, pos: Vector2, size: int, title := false) -> void:
	draw_string(heading_font if title else body_font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size,
		Color(kit.ui.colors.text))


func _button(label: String, icon: String, box: Rect2, pressed: Callable) -> Button:
	var button := Button.new()
	button.text = label
	if not icon.is_empty():
		button.icon = _icon(icon)
	button.pressed.connect(pressed)
	hud.add_child(button)
	button.position = box.position
	button.size = box.size
	return button


func _style(key: String) -> StyleBoxTexture:
	var style := StyleBoxTexture.new()
	var data: Dictionary = kit.ui.slices[key]
	style.texture = _texture("ui/" + data.file)
	for side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		style.set_texture_margin(side, float(data.margin))
		style.set_content_margin(side, 2)
	return style


func _icon(key: String) -> AtlasTexture:
	var icon := AtlasTexture.new()
	icon.atlas = icon_atlas
	var index := int(kit.ui.icons[key])
	var columns := int(kit.ui.columns)
	icon.region = Rect2(index % columns * 16, floori(float(index) / columns) * 16, 16, 16)
	return icon


func _data(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(ROOT + path))


func _texture(relative: String) -> Texture2D:
	var path := ROOT + relative
	if ResourceLoader.exists(path):
		return load(path)
	return ImageTexture.create_from_image(Image.load_from_file(path))


func _font(relative: String) -> Font:
	var path := ROOT + "ui/" + relative
	if ResourceLoader.exists(path):
		return load(path)
	var font := FontFile.new()
	font.load_dynamic_font(path)
	return font
