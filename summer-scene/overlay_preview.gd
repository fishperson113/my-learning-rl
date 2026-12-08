extends Node2D

const WeatherDisplay = preload("res://runtime/weather_display.gd")
const ROOT = "res://assets/"
const MAP_ORIGIN = Vector2(13, 40)
const CELL = 15
const VIEW := Rect2(0, 0, 960, 484)
const SPRITE_SCALE = {"mortal": 1.80, "cultivator": 1.90, "herbivore": 1.78, "predator": 1.85,
	"tree": 3.30, "village": 4.40, "sect": 5.30}
const POPULATION = {"mortal": "Người phàm", "cultivator": "Tu sĩ", "herbivore": "Thú ăn cỏ",
	"predator": "Thú săn mồi", "village": "Làng", "sect": "Tông môn"}
const POWER_LABELS = {"change_weather":"Biến đổi thời tiết","call_rain": "Cầu mưa", "smooth_qi": "San linh khí", "tribulation": "Thiên kiếp",
	"create_species": "Kiến tạo", "support_village": "Hỗ trợ làng", "move_entity": "Di chuyển thực thể", "change_terrain": "Đổi địa hình",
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

var view_rect := VIEW
var filming := false
var directing := false
var focus_cell := Vector2.INF
var film_note: Label
var shot_title := ""
var next_cut := -1
var shot_scale := 36.0
var shot_score := 0
var last_subject := {}
var director_button: Button

var ground: ColorRect
var stress_texture: ImageTexture
var previous_stress_texture: ImageTexture
var ground_material: ShaderMaterial
var ground_cells: Array = []
var water_stroke := {}
var stroke_phase := -1.
var stroke_hand: Node2D
var stroke_sheet: Texture2D
var outcrops := PackedInt32Array()
var ridges: Array = []
var ridge_textures: Array[Texture2D] = []
var elevation: Array = []
var landscape: Array = []
var batch: MultiMeshInstance2D
var terrain_details: Node2D
var faction_marks: Texture2D
var body_aura: Texture2D
var realm_sheet: Texture2D
var trial_weather: Texture2D
var world_seed := -1
var steward_active := false
var managed := false
var sky: ColorRect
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
var show_plots := false
var selected_store := -1
var store_records: Array = []
var carrier_records: Array = []
var goods_sheet: Texture2D
var layers_open := false
var speed := 1.0
var speed_label: Label
var play_button: Button
var layer_controls: Array[Control] = []
var dragging := false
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
var layers_button: Button
var stats_button: Button
var grid := Vector2i.ZERO
var buttons: Dictionary
var textures: Dictionary
var actor_frames: Dictionary
var art: Dictionary
var heading_font: Font
var body_font: Font
var hud_ink: Node2D
var hud: Control
var icon_atlas: Texture2D


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	kit = _data("frontend_manifest.json")
	if not managed:
		get_window().content_scale_size = Vector2i(384, 256)
		sample = _data("art/overlay_sample.json")
		grid = Vector2i(int(sample.grid.w), int(sample.grid.h))
	modes = kit.overlays.modes.keys()
	overlay_alpha = kit.overlays.opacity
	cell_size = minf(180.0 / grid.x, 180.0 / grid.y)
	if managed:
		_build_ground()
		sky = preload("res://runtime/weather_overlay.gd").new()
		add_child(sky)
		fit_cell = floorf(minf(view_rect.size.x / grid.x, view_rect.size.y / grid.y))
		fit_cell = maxf(1.0, fit_cell)
		_layout_map()
	body_font = _font(kit.ui.fonts.regular)
	if managed:
		film_note = Label.new()
		film_note.position = Vector2(24, 485)
		film_note.z_index = 110
		film_note.add_theme_font_override("font", body_font)
		film_note.add_theme_font_size_override("font_size", 18)
		film_note.add_theme_constant_override("outline_size", 6)
		film_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(film_note)
	heading_font = _font(kit.ui.fonts.semibold)
	icon_atlas = _texture("ui/" + kit.ui.iconAtlas)
	art = _data("art/manifest.json")
	for file in TERRAIN:
		textures[file] = _texture("art/" + file + ".png")
	if managed:
		textures.seasonal_crops = _texture("art/seasonal_crops.png")
		textures.yao_sites = _texture("art/yao-sites.png")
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
		batch.palette.set_shader_parameter("seedlings", _texture("art/tree_seedling.png"))
		batch.palette.set_shader_parameter("tree_fall", _texture("art/tree_fall.png"))
		batch.palette.set_shader_parameter("relief_art", _texture("art/relief_landmarks.png"))
		add_child(batch)
		stroke_hand = Node2D.new()
		add_child(stroke_hand)
		stroke_sheet = _texture("art/"+str(art.powers.casts.handFile))
		stroke_hand.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		stroke_hand.draw.connect(_draw_water_stroke)
		if FileAccess.file_exists(ROOT+"art/faction_marks.png"):
			faction_marks = _texture("art/faction_marks.png")
		goods_sheet = _texture("art/settlement_goods.png")
		body_aura = _texture("art/realm_aura.png")
		realm_sheet = _texture("art/realm_signs.png")
		trial_weather = _texture("art/trial_weather.png")
		_layout_map()
	_build_controls()
	_select("world")


func present(snapshot: Dictionary, previous: Dictionary, index: int) -> void:
	var stroke: Dictionary = snapshot.get("water_stroke",{})
	if not is_same(stroke,water_stroke):
		water_stroke = stroke
		stroke_phase = -1.
		ground_material.set_shader_parameter("stroke_phase",stroke_phase)
		if not stroke.is_empty():
			ground_material.set_shader_parameter("pre_flood",ImageTexture.create_from_image(stroke.prior_mask))
			if stroke.has("brush"):
				var points: PackedVector2Array = stroke.points
				ground_material.set_shader_parameter("tip_a",points[0])
				ground_material.set_shader_parameter("tip_b",points[1])
				ground_material.set_shader_parameter("tip_c",points[-1])
				ground_material.set_shader_parameter("tip_radius",float(stroke.brush.radius))
				ground_material.set_shader_parameter("tip_range",Vector2(stroke.brush.first,stroke.brush.last))
				if not stroke.prior_heights.is_empty():
					var img := Image.create_from_data(grid.x,grid.y,false,Image.FORMAT_R8,PackedByteArray(stroke.prior_heights))
					ground_material.set_shader_parameter("prior_relief",ImageTexture.create_from_image(img))
			else:
				var area: Rect2i = stroke.area
				ground_material.set_shader_parameter("stroke_path",ImageTexture.create_from_image(stroke.path_image))
				ground_material.set_shader_parameter("stroke_area",Vector4(area.position.x,area.position.y,area.size.x,area.size.y))
		ground_material.set_shader_parameter("paint_tip",stroke.has("brush"))
		stroke_hand.queue_redraw()
	var heights: Array = snapshot.get("elevation",elevation)
	if not heights.is_empty() and not is_same(elevation,heights):
		elevation = heights
		var img := Image.create_from_data(grid.x,grid.y,false,Image.FORMAT_R8,PackedByteArray(heights))
		ground_material.set_shader_parameter("relief",ImageTexture.create_from_image(img))
	var stress: Image = snapshot.get("ground_stress")
	var blend_stress: bool = stress != null and current_frame.get("ground_stress") != stress and not current_frame.is_empty() and int(snapshot.tick) == int(current_frame.tick) + 1
	if stress != null and stress != current_frame.get("ground_stress"):
		var reusable := previous_stress_texture
		previous_stress_texture = stress_texture
		if reusable == null:
			stress_texture = ImageTexture.create_from_image(stress)
		else:
			stress_texture = reusable
			stress_texture.update(stress)
		ground_material.set_shader_parameter("ground_stress", stress_texture)
	ground_material.set_shader_parameter("prior_stress", previous_stress_texture if blend_stress else stress_texture)
	ground_material.set_shader_parameter("has_ground_stress", stress != null)
	var changed_ground := not is_same(snapshot.terrain,ground_cells)
	if changed_ground:
		var baked: Dictionary = snapshot.get("ground_art",{})
		if baked.is_empty():
			baked = preload("res://runtime/ground_data.gd").bake(snapshot.terrain,grid)
		ground_material.set_shader_parameter("habitats", ImageTexture.create_from_image(baked.mask))
		ground_material.set_shader_parameter("river_channels", ImageTexture.create_from_image(baked.river_channels))
		ridges = baked.ridges
		outcrops = baked.outcrops
		ground_cells = snapshot.terrain
	var data: Dictionary = snapshot.get("graphics",{})
	if data.is_empty():
		data = batch.prepare(snapshot, previous, ENTITY_TEXTURES, SPRITE_SCALE, art, batch.clips)
	batch.install(data)
	store_records = []
	carrier_records = []
	if snapshot.get("has_resources",false):
		for e in snapshot.entities:
			if e.has("field"):
				store_records.append(e)
			elif e.has("cargo_item"):
				var raw := Vector2(e.x,e.y)
				var prev: Vector2 = data.prior_positions.get(int(e.id),raw)
				var dest: Vector2 = raw + data.crowd_offsets.get(int(e.id),Vector2.ZERO)
				prev = dest if prev.distance_to(raw) > 1. or not data.prior_positions.has(int(e.id)) else prev + data.prior_offsets.get(int(e.id),Vector2.ZERO)
				carrier_records.append([e,prev,dest])
	var layer := _layer_key(snapshot)
	var layer_changed := mode != "world" and not is_same(current_frame.get("layers",{}).get(layer),
		snapshot.layers.get(layer))
	if buttons.has("ecology"):
		var ecology_entry: Dictionary = kit.overlays.forage if snapshot.layers.has("forage") else kit.overlays.modes.ecology
		buttons.ecology.tooltip_text = ecology_entry.unit + " · F4"
	if current_frame.is_empty() and managed and (not filming or directing):
		for entity in snapshot.entities:
			if entity.kind == "village" or entity.kind == "mortal":
				zoom = maxf(1., 36. / fit_cell)
				var center := Vector2(entity.x + 0.5,entity.y + 0.5)
				view_offset = (Vector2(grid)*0.5-center)*fit_cell*zoom
				_layout_map()
				break
	current_frame = snapshot
	sky.present(self,playback_phase)
	_update_water_stroke(playback_phase)
	frame_index = index
	population = data.population
	if changed_ground or layer_changed or snapshot.get("has_resources",false):
		terrain_details.queue_redraw()
	timeline.set_value_no_signal(index)
	queue_redraw()


func set_playback(fraction: float, seconds: float, active: bool, multiplier: float) -> void:
	if fraction == playback_phase and seconds == playback_seconds and playing == active and speed == multiplier:
		return
	playback_phase = fraction
	sky.present(self,fraction)
	_update_water_stroke(fraction)
	playback_seconds = seconds
	ground_material.set_shader_parameter("world_seconds",seconds)
	ground_material.set_shader_parameter("stress_phase",smoothstep(0.,.85,fraction))
	if playing != active:
		playing = active
		play_button.icon = _icon("pause" if playing else "play")
	if speed != multiplier:
		speed = multiplier
		speed_label.text = "%s×" % String.num(speed, 2).trim_suffix(".00")
	queue_redraw()


func _update_water_stroke(fraction: float) -> void:
	if water_stroke.is_empty():
		return
	var age := float(int(current_frame.tick)-int(water_stroke.tick))+fraction
	stroke_phase = fraction if water_stroke.has("brush") else smoothstep(0.,1.,age/preload("res://runtime/replay_source.gd").WATER_STROKE_TICKS)
	ground_material.set_shader_parameter("stroke_phase",stroke_phase)
	batch.palette.set_shader_parameter("stroke_phase",stroke_phase)
	stroke_hand.queue_redraw()


func _draw_water_stroke() -> void:
	if water_stroke.is_empty() or stroke_phase < 0.:
		return
	var contact: Vector2
	var lift: float
	var alpha: float
	if water_stroke.has("brush"):
		var b: Dictionary = water_stroke.brush
		var t := lerpf(b.first,b.last,stroke_phase)
		var path: PackedVector2Array = water_stroke.points
		var leg := path[0].distance_to(path[1])
		var travel := (leg+path[1].distance_to(path[-1]))*t
		var point := path[0].move_toward(path[1],travel) if travel <= leg else path[1].move_toward(path[-1],travel-leg)
		contact = map_origin+point*cell_size
		lift = 0.
		alpha = 1.-smoothstep(.96,1.,t)
	else:
		if stroke_phase >= .94:
			return
		var area := Rect2(water_stroke.area)
		var u := clampf((stroke_phase-.13)/.57,0.,1.)
		var path: PackedFloat32Array = water_stroke.path
		var along := clampf(u*path.size()-.5,0.,path.size()-1.)
		var v := lerpf(path[floori(along)],path[ceili(along)],fmod(along,1.))
		contact = map_origin+(area.position+area.size*Vector2(u,v))*cell_size
		lift = 1.-smoothstep(0.,.13,stroke_phase)+smoothstep(.70,.94,stroke_phase)
		alpha = smoothstep(0.,.07,stroke_phase)*(1.-smoothstep(.76,.94,stroke_phase))
	var side := clampf(cell_size*3.3,48.,88.)
	var tip := contact+Vector2(.26,-.42)*side*lift
	var box := Rect2(tip-Vector2(8.,44.)*side/64.,Vector2.ONE*side)
	var clipped := box.intersection(view_rect)
	if not clipped.has_area():
		return
	var pose := roundi(5.*(1.-lift))
	var src := Rect2(Vector2(pose*64,0)+(clipped.position-box.position)*64./side,clipped.size*64./side)
	stroke_hand.draw_texture_rect_region(stroke_sheet,clipped,src,Color(1,1,1,alpha))


func cell_position(cell: Vector2) -> Vector2:
	return map_origin + (cell + Vector2(0.5, 0.62)) * cell_size


func hud_cover() -> Rect2:
	if filming:
		return Rect2()
	if debug_open:
		return Rect2(594, 76, 338, 225 + current_frame.get("uses", {}).size() * 20)
	if layers_open:
		return Rect2(696, 70, 246, 289)
	return Rect2()


func _process(delta: float) -> void:
	if directing and focus_cell.is_finite():
		var response := 6.0 if shot_title == "Thiên Đạo ở hai miền" else 2.8
		var weight := 1.0 - exp(-response * minf(delta, 0.1))
		zoom = lerpf(zoom, maxf(1.0, shot_scale / fit_cell), weight)
		var offset := (Vector2(grid) * 0.5 - focus_cell - Vector2(0.5, 0.5)) * fit_cell * zoom
		view_offset = view_offset.lerp(offset, weight)
		_layout_map()
	if managed:
		return
	var mouse := get_local_mouse_position() - map_origin
	var cell := Vector2i(floori(mouse.x / cell_size), floori(mouse.y / cell_size))
	if not Rect2i(Vector2i.ZERO, grid).has_point(cell):
		cell = Vector2i(-1, -1)
	if cell != inspected:
		inspected = cell
		queue_redraw()


func _input(event: InputEvent) -> void:
	if managed and not filming and _touch_help(event):
		get_viewport().set_input_as_handled()
		return
	if managed and event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_H:
			set_filming(not filming)
			get_viewport().set_input_as_handled()
		elif event.keycode == KEY_C:
			set_directing(not directing)
			get_viewport().set_input_as_handled()
		elif event.keycode == KEY_SPACE:
			playback_requested.emit()
			get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if managed and event is InputEventMouse:
		event = make_input_local(event)
	if managed and event is InputEventMouseButton:
		if event.pressed and event.button_index == MOUSE_BUTTON_LEFT and show_plots and view_rect.has_point(event.position):
			selected_store = -1
			var tile := Vector2i(((event.position-map_origin)/cell_size).floor())
			for e in current_frame.get("entities",[]):
				if e.has("field") and Vector2i(e.x,e.y)==tile:
					selected_store = int(e.id)
					break
			queue_redraw()
		if event.button_index == MOUSE_BUTTON_RIGHT:
			dragging = event.pressed and view_rect.has_point(event.position)
			if dragging:
				set_directing(false)
			return
		if event.pressed and (event.button_index == MOUSE_BUTTON_WHEEL_UP or event.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			if view_rect.has_point(event.position):
				set_directing(false)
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
			stats_button.set_pressed_no_signal(false)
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
		set_directing(false)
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
	ground_material.set_shader_parameter("seasonal_flora", _texture("art/seasonal_flora.png"))
	ground_material.set_shader_parameter("ground_flora", _texture("art/ground_flora.png"))
	ground_material.set_shader_parameter("shore_lotus", _texture("art/shore_lotus.png"))
	ground_material.set_shader_parameter("meadow", _texture("art/meadow_ground.png"))
	ground_material.set_shader_parameter("micro_relief", _texture("art/meadow_normal.png"))
	ground_material.set_shader_parameter("water_webs", _texture("art/water_webs.png"))
	ground_material.set_shader_parameter("dual_edges", _texture("art/ground_dual_edges.png"))
	ground_material.set_shader_parameter("depleted", _texture("art/depleted_ground.png"))
	ground_material.set_shader_parameter("map_size", Vector2(grid))
	var soil := PackedByteArray()
	soil.resize(grid.x*grid.y)
	soil.fill(128)
	for i in landscape.size():
		soil[i] = 128 + clampi(int(landscape[i]),-100,100)
	var dual_soil := preload("res://runtime/ground_data.gd").dual_image(soil,grid)
	ground_material.set_shader_parameter("landscape", ImageTexture.create_from_image(dual_soil))
	if not elevation.is_empty():
		var heights := Image.create_from_data(grid.x,grid.y,false,Image.FORMAT_R8,PackedByteArray(elevation))
		ground_material.set_shader_parameter("relief_art", _texture("art/relief_landmarks.png"))
		ground_material.set_shader_parameter("relief", ImageTexture.create_from_image(heights))
		ground_material.set_shader_parameter("has_relief", true)
	ground.material = ground_material
	add_child(ground)


func _layout_map() -> void:
	cell_size = fit_cell * zoom
	var map_size := Vector2(grid) * cell_size
	var max_offset := ((map_size - view_rect.size) * 0.5).max(Vector2.ZERO)
	view_offset = view_offset.clamp(-max_offset, max_offset)
	map_origin = ((view_rect.get_center() - map_size * 0.5 + view_offset) * (2. / 3.)).round() * 1.5
	if sky:
		sky.present(self,playback_phase)
	var visible_ground := view_rect.intersection(Rect2(map_origin, map_size))
	ground.position = visible_ground.position
	ground.size = visible_ground.size
	ground_material.set_shader_parameter("view_origin", (ground.position - map_origin) / cell_size)
	ground_material.set_shader_parameter("view_extent", ground.size / cell_size)
	if batch:
		batch.place(map_origin,cell_size,visible_ground)
		terrain_details.queue_redraw()
		stroke_hand.queue_redraw()
	queue_redraw()


func _zoom_at(anchor: Vector2, factor: float) -> void:
	if not view_rect.has_point(anchor):
		return
	var next := clampf(zoom * factor, 1.0, maxf(3.0, 72.0 / fit_cell))
	var ratio := next / zoom
	view_offset = anchor - view_rect.get_center() - (anchor - view_rect.get_center() - view_offset) * ratio
	zoom = next
	_layout_map()


func _select(key: String) -> void:
	if terrain_details:
		terrain_details.queue_redraw()
	mode = key if mode != key else "world"
	if sky:
		sky.present(self,playback_phase)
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
	theme.default_font_size = 20 if managed else 9
	if managed:
		hud.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		theme.set_constant("h_separation", "Button", 7)
	theme.set_color("font_color", "Button", Color(kit.ui.colors.text))
	theme.set_color("font_hover_color", "Button", Color("#fff6d5"))
	for state in ["normal", "hover", "pressed", "focus", "disabled"]:
		theme.set_stylebox(state, "Button", _style(state))
	theme.set_stylebox("panel", "TooltipPanel", _style("tooltip"))
	hud.theme = theme
	add_child(hud)
	if managed:
		hud_ink = Node2D.new()
		hud.add_child(hud_ink)
		hud_ink.draw.connect(_draw_replay_hud)
		hold_timer = Timer.new()
		hold_timer.one_shot = true
		hold_timer.wait_time = .5
		add_child(hold_timer)
		hold_timer.timeout.connect(_show_touch_help)
		touch_tip = Label.new()
		touch_tip.mouse_filter = Control.MOUSE_FILTER_IGNORE
		touch_tip.z_index = 40
		touch_tip.add_theme_stylebox_override("normal",_style("normal"))
		hud.add_child(touch_tip)
		touch_tip.hide()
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
	var plots := _button("Đất và kho", "overlay", Rect2(706, 324, 224, 30), func():
		show_plots = not show_plots
		terrain_details.queue_redraw()
		queue_redraw())
	plots.toggle_mode = true
	plots.tooltip_text = "Chọn công trình để xem lượng gỗ, đá, lương và các chuyến hàng."
	layer_controls.append(plots)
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
	director_button = _hud_button("camera","Đạo diễn · máy quay tự tìm sự kiện (C)",Rect2(794,8,46,46),func(): set_directing(not directing))
	director_button.toggle_mode = true
	layers_button = _hud_button("overlay","Lớp bản đồ · chọn dữ liệu hiển thị",Rect2(847,8,46,46),_toggle_layers)
	layers_button.toggle_mode = true
	stats_button = _hud_button("stats","Thống kê · xem tình trạng hệ sinh thái",Rect2(900,8,46,46),_toggle_debug)
	stats_button.toggle_mode = true
	var previous := _button("‹", "", Rect2(18, 494, 34, 32), _step.bind(-1))
	previous.add_to_group("hud_symbol")
	previous.tooltip_text = "Lùi một bước"
	play_button = _button("", "play", Rect2(57, 494, 38, 32), func(): playback_requested.emit())
	play_button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	play_button.vertical_icon_alignment = VERTICAL_ALIGNMENT_CENTER
	play_button.add_to_group("hud_symbol")
	play_button.tooltip_text = "Phát hoặc tạm dừng · Space"
	var next := _button("›", "", Rect2(100, 494, 34, 32), _step.bind(1))
	next.add_to_group("hud_symbol")
	next.tooltip_text = "Tiến một bước"
	var slower := _button("−", "", Rect2(795, 494, 34, 32), func(): speed_requested.emit(-1))
	slower.add_to_group("hud_symbol")
	slower.tooltip_text = "Giảm tốc · ↓"
	var faster := _button("+", "", Rect2(908, 494, 34, 32), func(): speed_requested.emit(1))
	faster.add_to_group("hud_symbol")
	faster.tooltip_text = "Tăng tốc · ↑"
	speed_label = Label.new()
	speed_label.text = "1×"
	speed_label.position = Vector2(833, 494)
	speed_label.size = Vector2(71, 32)
	speed_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	speed_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	speed_label.add_theme_font_override("font", heading_font)
	hud.add_child(speed_label)
	timeline = HSlider.new()
	timeline.position = Vector2(152, 501)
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
	var plots := _button("Đất và kho", "overlay", Rect2(706, 324, 224, 30), func():
		show_plots = not show_plots
		terrain_details.queue_redraw()
		queue_redraw())
	plots.toggle_mode = true
	plots.tooltip_text = "Chọn công trình để xem lượng gỗ, đá, lương và các chuyến hàng."
	layer_controls.append(plots)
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
	layers_button.set_pressed_no_signal(layers_open)
	stats_button.set_pressed_no_signal(debug_open)
	for control in layer_controls:
		control.visible = layers_open
	queue_redraw()


func _toggle_debug() -> void:
	debug_open = not debug_open
	if debug_open and layers_open:
		_toggle_layers()
	stats_button.set_pressed_no_signal(debug_open)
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
	var clip_box := map_box.intersection(view_rect) if managed else map_box
	if managed:
		draw_rect(view_rect.grow(1), Color("#78674c"), false)
	else:
		draw_rect(map_box.grow(1), Color("#ad8757"))
		_caption("Lớp bản đồ", Vector2(13, 23), 15, true)
		_caption("Tick %d" % int(frame.tick), Vector2(70, 34), 8)
	if managed:
		batch.visible = show_entities
		batch.animate(playback_phase,playback_seconds)
		if show_entities:
			_draw_marks_and_doors(clip_box)
			_draw_loads(clip_box)
			_draw_seeds(frame,clip_box)
	else:
		_draw_tiles(frame, clip_box, values, entry, self)
		if show_entities:
			_draw_sample_entities(frame.entities, clip_box)
	var active := inspected if pinned.x < 0 else pinned
	var readout := ""
	if active.x >= 0 and not filming:
		var box := Rect2(map_origin + Vector2(active) * cell_size, Vector2.ONE * cell_size)
		if box.intersects(clip_box):
			draw_rect(box.intersection(clip_box), Color("#fff6d5"), false, 1)
		var index := active.y * grid.x + active.x
		readout = "Ô %d,%d" % [active.x, active.y]
		if index < values.size():
			readout += " · %d %s" % [int(values[index]), entry.unit]
			if mode == "flow" and int(values[index]) > 0:
				readout = "%d,%d · +%d %s" % [active.x, active.y, int(values[index]), entry.unit]
	if managed:
		if filming:
			return
		hud_ink.queue_redraw()
	else:
		_caption(readout if not readout.is_empty() else "Rê lên ô để đọc giá trị", Vector2(13, 240), 9)
		_draw_legend(entry, not values.is_empty())


func _draw_roads(bounds: Rect2) -> void:
	var roads := {}
	for row in current_frame.get("roads",[]):
		roads[Vector2i(row[0],row[1])] = int(row[2])
	# Paint the shoulders as one connected layer before filling the road bed.
	for cell: Vector2i in roads:
		var foot := cell_position(Vector2(cell))
		if not bounds.grow(cell_size).has_point(foot):
			continue
		var rim := cell_size*(.83 if roads[cell]==2 else .58)
		var edge := Color("#484638") if roads[cell]==2 else Color("#7f6843")
		terrain_details.draw_circle(foot,rim*.5,edge)
		for axis in [Vector2i.UP,Vector2i.DOWN,Vector2i.LEFT,Vector2i.RIGHT]:
			if roads.has(cell+axis):
				terrain_details.draw_line(foot,foot+Vector2(axis)*cell_size*.51,edge,rim)
	for cell: Vector2i in roads:
		var center := cell_position(Vector2(cell))
		if not bounds.grow(cell_size).has_point(center):
			continue
		var paved: bool = roads[cell] == 2
		var ink := Color("#777365") if paved else Color("#b49a6c")
		var width := maxf(2.,cell_size*(.73 if paved else .48))
		terrain_details.draw_circle(center,width*.5,ink)
		for offset in [Vector2i.UP,Vector2i.DOWN,Vector2i.LEFT,Vector2i.RIGHT]:
			if roads.has(cell+offset):
				terrain_details.draw_line(center,center+Vector2(offset)*cell_size*.51,ink,width)
		if paved:
			var horizontal := roads.has(cell+Vector2i.LEFT) or roads.has(cell+Vector2i.RIGHT)
			var tangent := Vector2.RIGHT if horizontal else Vector2.DOWN
			var normal := tangent.orthogonal()
			for lane in 2:
				# Break the joints between courses; cut small corners into each slab.
				var cuts := [-.48,-.13,.22,.48] if (cell.x+cell.y+lane)%2 else [-.48,-.28,.10,.48]
				for i in 3:
					var u := (float(cuts[i])+float(cuts[i+1]))*.5
					var edge := Vector2i(tangent*signf(u))
					if absf(u)>.26 and not roads.has(cell+edge):
						continue
					var stone := center + (tangent*u+normal*(lane-.5)*.29)*cell_size
					var a := tangent*(float(cuts[i+1])-float(cuts[i])-.032)*cell_size*.5
					var b := normal*(.125+.007*((i+cell.y)%3))*cell_size
					var face: Color = [Color("#c6baa1"),Color("#b0aaa0"),Color("#cfbea0"),Color("#bbb39e")][posmod(cell.x*3+cell.y+i+lane*2,4)]
					terrain_details.draw_colored_polygon(PackedVector2Array([stone-a*.8-b,stone+a*.83-b,stone+a-b*.5,
						stone+a*.93+b*.76,stone+a*.64+b,stone-a*.9+b*.9,stone-a+b*.47,stone-a-b*.58]),face)


func _draw_managed_terrain() -> void:
	if current_frame.is_empty():
		return
	var bounds := view_rect.intersection(Rect2(map_origin,Vector2(grid)*cell_size))
	var layer := _layer_key(current_frame)
	var values: Array = current_frame.layers.get(layer,[])
	var entry: Dictionary = kit.overlays.forage if layer == "forage" else kit.overlays.modes[mode]
	_draw_tiles(current_frame,bounds,values,entry,terrain_details)
	_draw_ridges(bounds,not values.is_empty())
	_draw_roads(bounds)
	for stone_cell: Vector2i in current_frame.get("stone_deposits",{}):
		var stone_center := cell_position(Vector2(stone_cell))
		if bounds.has_point(stone_center):
			_goods(terrain_details,8,stone_center,cell_size*(.72 if current_frame.stone_deposits[stone_cell] else .34),bounds)
	for e in store_records:
		var center := cell_position(Vector2(e.x,e.y))
		for lot in e.get("houses",[]):
			var location := cell_position(Vector2(lot[0],lot[1]))
			var extent := Vector2.ONE * cell_size * 1.65
			var box := Rect2(location-extent*Vector2(.5,.64),extent)
			var shown := box.intersection(bounds)
			if shown.has_area():
				var roof = preload("res://assets/art/village_cottage.png") if (int(lot[0])+int(lot[1])) % 2 else preload("res://assets/art/village_house.png")
				terrain_details.draw_texture_rect_region(roof,shown,Rect2((shown.position-box.position)*64./extent,shown.size*64./extent))
		var field_pos := cell_position(Vector2(e.field[0],e.field[1]))
		_goods(terrain_details,7,field_pos,cell_size*1.15,bounds)
		var weather: Dictionary = current_frame.get("weather",{})
		if e.kind == "village" and weather.has("season") and (e.has("crop_stage") or e.get("state") != "construction") and mode=="world":
			var stage := ["spring","summer","autumn","winter"].find(weather.season)
			if weather.snowpack >= 5 or weather.temperature <= 0. or weather.get("soil_temperature",10.) <= 2.:
				stage = 3
			elif e.get("harvest_available",1)==0 or weather.temperature>=34.:
				stage = 4
			stage = int(e.get("crop_stage",stage))
			var plot_box := Rect2(field_pos-Vector2.ONE*cell_size*.77,Vector2.ONE*cell_size*1.54)
			var shown := plot_box.intersection(bounds)
			if shown.has_area():
				var src := Rect2(Vector2(stage*24,0)+(shown.position-plot_box.position)*24./plot_box.size,shown.size*24./plot_box.size)
				terrain_details.draw_texture_rect_region(textures.seasonal_crops,shown,src)
		if e.get("state") == "construction":
			_goods(terrain_details,3,center,cell_size*1.44,bounds)
		var ornament: int = ["well","fence","lantern"].find(e.get("decoration",""))
		if ornament >= 0:
			_goods(terrain_details,4+ornament,field_pos+Vector2(.25,-.2)*cell_size,.6*cell_size,bounds)
		if show_plots:
			for cell in [Vector2(e.x,e.y),Vector2(e.field[0],e.field[1])]:
				var plot := Rect2(map_origin+Vector2(cell)*cell_size,Vector2.ONE*cell_size)
				if bounds.encloses(plot):
					terrain_details.draw_rect(plot,Color(.96,.76,.35,.65),false,1.)
	for pile in current_frame.get("resource_piles",[]):
		var index := 0
		for item in ["wood","stone","food"]:
			if pile["items"].get(item,0)>0:
				_goods(terrain_details,index,cell_position(Vector2(pile.x,pile.y))+Vector2(index*.12,0)*cell_size,cell_size*.6,bounds)
			index += 1
	for site in batch.domains:
		var point := cell_position(Vector2(site.x,site.y))
		var side := cell_size*1.65
		var box := Rect2(point-Vector2(.5,.78)*side,Vector2.ONE*side)
		var visible_box := box.intersection(bounds)
		if visible_box.has_area():
			var tile := 0 if site.site == "mountain_cave" else 1
			var uv := Rect2(Vector2(tile*48,0)+(visible_box.position-box.position)*48./side,visible_box.size*48./side)
			terrain_details.draw_texture_rect_region(textures.yao_sites,visible_box,uv)


func _goods(canvas: Node2D, index: int, center: Vector2, side: float, bounds: Rect2) -> void:
	var rect := Rect2((center-Vector2.ONE*side*.5).round(),Vector2.ONE*side)
	if goods_sheet and bounds.encloses(rect):
		canvas.draw_texture_rect_region(goods_sheet,rect,Rect2(index*16,0,16,16))


func _draw_seeds(frame: Dictionary, bounds: Rect2) -> void:
	var flights: Dictionary = frame.get("seed_flights",{})
	for child in flights:
		var flight: Dictionary = flights[child]
		var age := float(frame.tick-flight.tick)+playback_phase
		if age >= 1.76:
			continue
		var relief: bool = frame.get("has_relief",false)
		var source := cell_position(flight.source + batch.tree_offset(flight.parent,relief))
		var dest := cell_position(flight.dest + batch.tree_offset(child,relief))
		var side := signf(dest.x-source.x)
		if side == 0.:
			side = 1. if int(child)%2 else -1.
		source += Vector2(.23*side,-.92)*cell_size
		var u := clampf(age/1.46,0.,1.)
		var lift := sin(PI*u)
		var at := source.lerp(dest,smoothstep(0.,1.,u))
		at += Vector2(side*.19*sin(TAU*u),-.45*lift)*cell_size
		var unit := clampf(cell_size*.06,1.4,3.1)
		if not bounds.grow(-4.*unit).has_point(at):
			continue
		var opacity := (1.-smoothstep(1.46,1.76,age))*smoothstep(0.,.12,age)
		var axis := Vector2(side*cos(u*TAU),-.65).normalized()
		draw_line(at+axis*unit,at+axis*3.*unit,Color(.93,.81,.52,opacity),unit)
		draw_circle(at,unit*1.35,Color(.26,.19,.10,opacity))
		draw_circle(at-Vector2(.25,.32)*unit,unit*.83,Color(.87,.66,.29,opacity))


func _draw_loads(bounds: Rect2) -> void:
	var selection: Dictionary = {}
	var shipments := 0
	for e in store_records:
		if int(e.id) == selected_store and e.has("field"):
			selection = e
	for carrier in carrier_records:
		var e: Dictionary = carrier[0]
		if e.has("cargo_item") and e.kind != "mortal":
			var index: int = ["wood","stone","food"].find(e.cargo_item)
			if index >= 0:
				var prior: Vector2 = carrier[1]
				var at := cell_position(prior.lerp(carrier[2],playback_phase))
				_goods(self,index,at+Vector2(.2,-.25)*cell_size,cell_size*.52,bounds)
	if show_plots and not filming and not selection.is_empty():
		for carrier in carrier_records:
			if carrier[0].get("destination",[]) == [selection.x,selection.y]:
				shipments += 1
		var detail := ""
		if selection.has("missing") and not selection.missing.is_empty():
			for material in ["wood", "stone"]:
				if selection.missing.has(material):
					detail = "Thiếu %d %s · đang chở %d" % [int(selection.missing[material]), "gỗ" if material == "wood" else "đá", int(selection.get("incoming",{}).get(material,0))]
					break
		elif selection.has("harvest_available"):
			detail = "Có thể thu %d/bận · đang chở %d lương" % [int(selection.harvest_available),int(selection.get("incoming",{}).get("food",0))]
		if not detail.is_empty():
			_caption(detail,Vector2(24,91),14,true)
		_caption("Kho · Gỗ %d   Đá %d   Lương %d   ·   %d chuyến tới" % [selection.wood,selection.stone,selection.food,shipments], Vector2(24,73),14,true)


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
	for sign_data in batch.realm_signs:
		if (sign_data[6] and playback_phase <= .30) or (sign_data[7] and playback_phase >= .70):
			continue
		var anchor: Vector2 = map_origin + (sign_data[0]+sign_data[1]*playback_phase)*cell_size
		var rank := int(sign_data[2])
		var aura_size := cell_size*(1.04+.12*rank)
		var body_box := Rect2((anchor-Vector2(0,cell_size*.32)-Vector2.ONE*aura_size*.5).round(),Vector2.ONE*aura_size)
		if body_aura and clip_box.encloses(body_box):
			var phase := posmod(floori(playback_seconds*6.)+int(sign_data[11]),8)
			draw_texture_rect_region(body_aura,body_box,Rect2(phase*48,rank*48,48,48))
		var side := clampf(cell_size*.44, 6., 26.)
		var icon := Rect2(anchor+Vector2(cell_size*.22,-cell_size*.91),Vector2.ONE*side)
		if clip_box.encloses(icon):
			draw_texture_rect_region(realm_sheet,icon,Rect2(0,64*rank,64,64))
		var left := int(sign_data[3])
		var total := int(sign_data[4])
		if int(sign_data[9]) > 0:
			var strength := clampf(sqrt(float(sign_data[8]))/10.,0.,1.5)
			_draw_trial_cloud(anchor,clip_box,sign_data,2.55+strength,1.)
			var body_center := anchor-Vector2(0,cell_size*.27)
			var radius := cell_size*(.32+.18*minf(1.,float(sign_data[10])/maxf(1.,float(sign_data[9]))))
			if clip_box.encloses(Rect2(body_center-Vector2.ONE*radius,Vector2.ONE*radius*2.)):
				draw_arc(body_center,radius,0,TAU,20,Color(.67,.92,1.,.55+.28*sin(playback_seconds*9.)),2.)
		if left > 0 and total > 0:
			var age := total-left+playback_phase
			if age < 1.:
				var aura := Rect2(anchor-Vector2(.5,.60)*cell_size*2.5,Vector2.ONE*cell_size*2.5)
				if clip_box.encloses(aura):
					draw_texture_rect_region(realm_sheet,aura,Rect2(floori(age*8)*64,(4+rank)*64,64,64))
			if sign_data[5]:
				var progress := clampf(age/total,0.,1.)
				_draw_trial_cloud(anchor,clip_box,sign_data,lerpf(1.35,3.1,smoothstep(0.,1.,progress)),smoothstep(0.,.42,progress))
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


func _draw_trial_cloud(anchor: Vector2, bounds: Rect2, data: Array, breadth: float, opacity: float) -> void:
	var id := int(data[11])
	var variant := (id+int(data[2]))%4
	preload("res://runtime/trial_cloud.gd").paint(self,trial_weather,anchor,bounds,cell_size,id,
		variant,playback_seconds,breadth,opacity)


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


func _draw_replay_hud() -> void:
	var frame := current_frame
	if frame.is_empty():
		return
	var layer := _layer_key(frame)
	var entry: Dictionary = kit.overlays.forage if layer == "forage" else kit.overlays.modes[mode]
	var available := not (frame.layers.get(layer, []) as Array).is_empty()
	if directing and not shot_title.is_empty():
		var w := body_font.get_string_size(shot_title, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
		hud_ink.draw_rect(Rect2(26, 86, w + 20, 26), Color("#16201edf"))
		_caption(shot_title, Vector2(36, 104), 14)
	var power: Dictionary = frame.get("last_power", {})
	if debug_open and not power.is_empty() and frame.tick - power.at < 12:
		var message: String = POWER_LABELS.get(power.type, power.type)
		if power.effect.has("food_added"):
			message += " · +%d lương" % int(power.effect.food_added)
		elif power.effect.has("qi_gain_at_depleted_trees"):
			message += " · %+d khí ở cây" % int(power.effect.qi_gain_at_depleted_trees)
		var width := heading_font.get_string_size(message, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
		hud_ink.draw_rect(Rect2(252, 62, width + 20, 28), Color("#16201edb"))
		_caption(message, Vector2(262, 81), 14, true)
	if layers_open:
		hud_ink.draw_rect(Rect2(696, 70, 246, 289), Color("#192521f2"))
		hud_ink.draw_rect(Rect2(696, 70, 246, 289), Color("#78674c"), false)
		_caption("Độ đậm", Vector2(711, 311), 14)
	if mode != "world":
		var legend_y := 302 if layers_open else 84
		var legend := Rect2(24, legend_y, 202, 48 + entry.get("labels", []).size() * 19)
		hud_ink.draw_rect(legend, Color("#16201ee8"))
		_caption(entry.label, legend.position + Vector2(12, 24), 16, true)
		if not available:
			_caption("Chưa có dữ liệu", legend.position + Vector2(12, 45), 13)
		else:
			for i in range(entry.labels.size()):
				var row := legend.position + Vector2(12, 38 + i * 19)
				var swatch := Color(entry.colors[i])
				hud_ink.draw_rect(Rect2(row, Vector2(11, 11)), swatch if swatch.a else Color("#57594b"), swatch.a > 0)
				_caption(entry.labels[i], row + Vector2(19, 11), 13)
	if debug_open:
		_draw_debug(frame)


func _draw_debug(frame: Dictionary) -> void:
	var uses: Dictionary = frame.get("uses", {})
	var box := hud_cover()
	hud_ink.draw_rect(box, Color("#16201ef2"))
	hud_ink.draw_rect(box, Color("#816f53"), false)
	_caption("Thống kê", Vector2(611, 109), 21, true)
	if world_seed >= 0:
		_caption("Seed %d" % world_seed, Vector2(774, 109), 16)
	hud_ink.draw_line(Vector2(611, 124), Vector2(915, 124), Color("#5a604d"))
	var y := 148
	var climate: Dictionary = frame.get("weather",{})
	if climate.has("season"):
		var seasons := {"spring":"Xuân","summer":"Hạ","autumn":"Thu","winter":"Đông"}
		_caption("%s · %s · %.1f °C" % [seasons[climate.season],WeatherDisplay.caption(climate.weather),climate.temperature],Vector2(611,129),14)
	var col := 0
	for kind in POPULATION:
		_caption(POPULATION[kind], Vector2(611 + col*158, y), 17)
		_caption(str(population.get(kind, 0)), Vector2(724 + col*158, y), 18, true)
		col = 1-col
		if col == 0:
			y += 27
	hud_ink.draw_line(Vector2(611, y - 7), Vector2(915, y - 7), Color("#5a604d"))
	var total: Variant = frame.get("total_energy")
	_caption("Tổng linh khí", Vector2(611, y + 15), 18)
	_caption(str(int(total)) if total != null else "—", Vector2(824, y + 15), 18, true)
	var interventions := 0
	for count in uses.values():
		interventions += int(count)
	_caption("Lần can thiệp", Vector2(611, y + 39), 18)
	_caption(str(interventions), Vector2(882, y + 39), 18, true)
	for key in uses:
		y += 20
		_caption(POWER_LABELS.get(key, key), Vector2(621, y + 39), 16)
		_caption(str(uses[key]), Vector2(882, y + 39), 16, true)
	_caption("B · Ẩn thống kê", Vector2(611, y + 62), 16)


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
	var canvas: CanvasItem = hud_ink if managed else self
	canvas.draw_string(heading_font if title else body_font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size,
		Color(kit.ui.colors.text))


const EXTRA_SYMBOLS := ["auto","camera","stats","water","grass","mountain","vein","standard","manual","tree","herbivore","predator","mortal","cultivator"]
var touch_button: Button
var touch_index := -1
var touch_held := false
var touch_origin := Vector2.ZERO
var touch_tip: Label
var hold_timer: Timer

func _hud_button(symbol: String, description: String, rect: Rect2, action: Callable) -> Button:
	var button := _button("", "", rect, action)
	var glyph := AtlasTexture.new()
	glyph.atlas = _texture("ui/hud_symbols.png")
	var index := int(kit.ui.icons.get(symbol,28 + EXTRA_SYMBOLS.find(symbol)))
	glyph.region = Rect2(index*24,0,24,24)
	var weather_slot := WeatherDisplay.icon_slot(symbol)
	if weather_slot >= 0:
		glyph.atlas = _texture("ui/weather_symbols.png")
		glyph.region = Rect2(weather_slot*24,0,24,24)
	button.icon = glyph
	button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	button.vertical_icon_alignment = VERTICAL_ALIGNMENT_CENTER
	button.expand_icon = true
	button.add_theme_constant_override("icon_max_width",32)
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.tooltip_text = description
	button.accessibility_name = description
	button.add_to_group("hud_symbol")
	return button

func _touch_help(event: InputEvent) -> bool:
	if event is InputEventScreenDrag and event.index == touch_index:
		if event.position.distance_to(touch_origin)>10:
			hold_timer.stop()
			touch_button = null
			touch_tip.hide()
		return true
	if not event is InputEventScreenTouch:
		return false
	if event.pressed and touch_index == -1:
		for button in get_tree().get_nodes_in_group("hud_symbol"):
			if button.is_visible_in_tree() and button.get_rect().has_point(button.get_parent().make_input_local(event).position):
				touch_index = event.index
				touch_origin = event.position
				touch_button = button
				touch_held = false
				hold_timer.start()
				return true
	elif not event.pressed and event.index == touch_index:
		hold_timer.stop()
		var button := touch_button
		touch_button = null
		touch_index = -1
		touch_tip.hide()
		if is_instance_valid(button) and button.is_visible_in_tree() and not event.canceled and not touch_held:
			if button.toggle_mode:
				button.set_pressed_no_signal(not button.button_pressed)
			button.pressed.emit()
		return true
	return false

func _show_touch_help() -> void:
	if not is_instance_valid(touch_button) or not touch_button.is_visible_in_tree():
		return
	touch_held = true
	touch_tip.text = touch_button.tooltip_text
	touch_tip.reset_size()
	var anchor := hud.get_global_transform().affine_inverse()*touch_button.global_position
	touch_tip.position = Vector2(clampf(anchor.x-touch_tip.size.x/2+23,6,954-touch_tip.size.x),anchor.y+54 if anchor.y<100 else anchor.y-touch_tip.size.y-7)
	touch_tip.show()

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


func _style(key: String) -> StyleBox:
	if managed and key in ["normal","hover","pressed","focus","disabled","track"]:
		var panel := StyleBoxFlat.new()
		panel.bg_color = Color({"normal":"#2c3c35","hover":"#405849","pressed":"#4a604a","focus":"#2c3c35","disabled":"#27322c","track":"#536258"}[key])
		panel.set_corner_radius_all(4)
		if key == "pressed" or key == "focus":
			panel.border_color = Color("#c7d6a2")
			panel.set_border_width_all(1)
			panel.draw_center = key != "focus"
		if key == "track":
			panel.content_margin_top = 2
			panel.content_margin_bottom = 2
		return panel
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

func set_filming(enabled: bool) -> void:
	filming = enabled
	hud.visible = not filming
	if film_note:
		film_note.visible = enabled
	view_rect = Rect2(0, 0, 960, 540) if filming else VIEW

	_layout_map()


func set_directing(enabled: bool) -> void:
	directing = enabled
	director_button.set_pressed_no_signal(enabled)
	last_subject.clear()
	next_cut = -1
	focus_cell = Vector2.INF
	if enabled and not current_frame.is_empty():
		direct_frame(current_frame, {})
	queue_redraw()


const SUBJECTS := {"breakthrough": [9,"Đột phá cảnh giới"], "trial_bolt": [8,"Sét giáng trong kỳ độ kiếp"],
	"cargo_dropped": [6,"Phu vận bỏ hàng tránh giao tranh"], "canopy_scorched": [5,"Sét sém tán cây"],
	"follow_howl": [3,"Sói lạc đàn đáp tiếng hú"],
	"sect_found": [6,"Tông môn lập phái"], "village_found": [4,"Lập làng"],
	"tribulation_strike": [5, "Giáng thiên kiếp"], "village_burn": [5, "Làng bị tập kích"],
	"sect_raid": [5, "Giao tranh tông môn"], "demonic_drain": [4, "Ma tu đoạt linh khí"],
	"village_rebuild": [3, "Dân làng tái thiết"], "sect_rebuild": [3, "Tông môn tái thiết"],
	"smooth_qi": [4, "San linh khí"], "change_terrain": [4, "Địa hình biến đổi"],
	"awaken": [3, "Một người thức tỉnh"], "village_support": [3, "Thiên Đạo trợ làng"], "heaven_create": [3, "Thiên Đạo kiến tạo"]}

func direct_frame(frame: Dictionary, previous: Dictionary, lead := 0) -> void:
	if not directing:
		return
	var best := 0
	var winner := ""
	for event in frame.events:
		var subject: Array = SUBJECTS.get(event.type, [])
		if event.type == "resource_harvest" and event.get("from_pile",false) and int(event.amount) > 0:
			subject = [4,"Dân thu hồi vật tư trên đường"]
		if event.type == "blade_windup":
			subject = [4,"Kiếm tu vào thế"]
		if event.type == "formation_step" and event.get("maneuver","") == "retreat":
			subject = [8,"Kiếm tu ép đối thủ lùi bước"]
		if event.type == "breakthrough_trial":
			subject = [10, "Vượt kiếp đột phá" if event.survived else "Ngã xuống khi độ kiếp"]
		if event.type == "attack":
			var now: Dictionary = frame.get("cultivators", {})
			var old: Dictionary = previous.get("cultivators", {})
			var a := int(event.attacker_id)
			var b := int(event.target_id)
			if (now.has(a) or old.has(a)) and (now.has(b) or old.has(b)):
				subject = [8,"Hai tu sĩ giao đấu"]
		if event.type == "death" and event.get("cause") == "hunted":
			subject = [2, "Một cuộc săn"]
		if subject.is_empty():
			continue
		if lead > 0 and int(subject[0]) < 8:
			continue
		var score := int(subject[0])
		if int(frame.tick) - int(last_subject.get(event.type,-100)) < 28:
			score -= 4
		if score <= best or (int(frame.tick) < next_cut and score < shot_score + 4):
			continue
		var point := Vector2.INF
		var region: Variant = event.get("region")
		if region is Array and region.size() == 4:
			point = Vector2(region[0], region[1]) + (Vector2(region[2], region[3]) - Vector2.ONE) * 0.5
		elif event.has("x") and event.has("y"):
			point = Vector2(event.x, event.y)
		else:
			var id_value := int(event.get("target_id", event.get("id", -1)))
			var actor: Variant = frame.actors.get(id_value, previous.get("actors", {}).get(id_value))
			if actor != null:
				point = Vector2(actor.x, actor.y)
		if event.type == "blade_windup":
			point = point.lerp(Vector2(event.aim_x,event.aim_y),.5)
		if event.type == "formation_step" and event.has("threat_x"):
			point = point.lerp(Vector2(event.threat_x,event.threat_y),.5)
		if point.is_finite():
			best = score
			winner = event.type
			focus_cell = point
			shot_title = subject[1]
	if lead == 0:
		for note in frame.get("village_story", []):
			var returning: bool = note.stage == "return"
			var priority := 8 if returning else 6
			if priority <= best or (int(frame.tick) < next_cut and shot_score >= priority):
				continue
			var label := ""
			if returning:
				label = "kho %d → %d · dân giao %d" % [int(note.before),int(note.food),int(note.delivered)] if note.present else "làng đã bỏ"
			else:
				match str(note.reason):
					"supply": label = "Thiên Đạo chuyển lương"
					"departure": label = "người %d rời vùng" % int(note.actor)
					"arrival": label = "đón người %d" % int(note.actor)
					"soil": label = "kho thấp · ruộng chưa thu được"
					"shipment": label = "%d lương đang trên đường" % int(note.incoming)
			best = priority
			winner = "village_story"
			focus_cell = Vector2(note.x,note.y)
			shot_title = "Làng %d · %s" % [int(note.site),label]
	if best > 0:
		if film_note:
			film_note.text = shot_title if filming and winner == "village_story" else ""
		last_subject[winner] = int(frame.tick)
		shot_score = best
		shot_scale = 48.0 if winner in ["blade_windup","formation_step","attack","death","awaken","breakthrough","trial_bolt","breakthrough_trial"] else 36.0
		if filming:
			print("SHOT ",int(frame.tick)-lead," ",shot_title)
		next_cut = int(frame.tick) + 10
	elif not focus_cell.is_finite():
		focus_cell = Vector2(grid) * 0.5
		shot_title = "Toàn cảnh thung lũng"
		for entity in frame.entities:
			if entity.kind == "village":
				focus_cell = Vector2(entity.x, entity.y)
				shot_title = "Quanh làng"
				break
		next_cut = int(frame.tick) + 6

func frame_parallel_casts(a: Vector2, b: Vector2, tick: int) -> void:
	if a.distance_to(b) < 14 or tick - int(last_subject.get("parallel",-100)) < 32 or (tick < next_cut and shot_score >= 6):
		return
	last_subject["parallel"] = tick
	var span := (a-b).abs() + Vector2(8,8)
	focus_cell = (a+b)*0.5
	shot_scale = minf(34., minf(view_rect.size.x/span.x, view_rect.size.y/span.y))
	if film_note:
		film_note.text = ""
	shot_title = "Thiên Đạo ở hai miền"
	shot_score = 5
	next_cut = tick + 8
	if filming:
		print("SHOT ",tick," ",shot_title)
