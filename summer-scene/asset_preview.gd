extends Node2D

const FX = preload("res://assets/shaders/sprite_fx.gdshader")
const QI_FIELD = preload("res://assets/shaders/qi_field.gdshader")
const QI_OVERLAY = preload("res://assets/shaders/qi_overlay.gdshader")
const WATER = preload("res://assets/shaders/water_flow.gdshader")
const BOLT = preload("res://assets/shaders/tribulation.gdshader")
const WIND = preload("res://assets/shaders/foliage_wind.gdshader")
const ART = "res://assets/art/"
const FONT_SIZE = 8
const GRID_ORIGIN = Vector2(22, 136)
const CELL = 8
const VFX_ORDER = [
	"tribulation", "create_species", "smooth_qi", "change_terrain",
	"modify_blueprint", "support_village", "guide_entity",
]
const VFX_LABELS = ["Thiên kiếp", "Kiến tạo", "San linh khí", "Đổi địa hình",
	"Đổi bản thể", "Hỗ trợ làng", "Chỉ Dẫn"]
const ACTOR_KEYS = ["mortal_farmer_01", "cultivator_robe_01", "herbivore_deer_01", "predator_wolf_01"]
const DIRECTIONS = ["east", "south", "west", "north"]
const ANIMAL_CLIPS = ["walk", "flee", "eat", "attack", "death", "idle"]
const PROP_PLACEMENTS = [
	["village_house", Vector2(49, 108), 0.88],
	["sect_gate", Vector2(113, 98), 0.88],
	["tree_clump", Vector2(175, 106), 0.88],
	["qi_outcrop", Vector2(356, 100), 0.82],
]

var manifest: Dictionary
var sample: Dictionary
var elapsed := 0.0
var frame_index := -1
var overlay_enabled := true
var selected_power := 0
var effect_started := 0.0
var effect_key_pressed := false
var paused := false
var field_texture: ImageTexture
var overlay: ColorRect
var qi_material: ShaderMaterial
var bolt: ColorRect
var water_material: ShaderMaterial
var wind_material: ShaderMaterial
var ecology_texture: Texture2D
var powers_texture: Texture2D
var ecology_mode := false
var ecology_index := -1
var event_samples: Array = []
var replay_event_index := -1
var direction_index := 0
var animal_clip_index := 0
var actor_clip_started := 0.0
var fx_sprite: Sprite2D
var actors: Array[Sprite2D] = []
var actor_atlas: Array[AtlasTexture] = []
var vfx_atlas: AtlasTexture


func _ready() -> void:
	get_window().content_scale_size = Vector2i(384, 256)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	manifest = JSON.parse_string(FileAccess.get_file_as_string(ART + "manifest.json"))
	sample = JSON.parse_string(FileAccess.get_file_as_string(ART + "qi_sample.json"))
	var event_data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ART + "event_sample.json"))
	event_samples = event_data.samples

	var water := _sprite(load(ART + "tile_water.png"), Vector2(340, 66), 0.35)
	water_material = _material(WATER)
	water.material = water_material
	for entry in PROP_PLACEMENTS:
		var prop := _sprite(load(ART + manifest.props[entry[0]].file), entry[1], entry[2])
		if entry[0] == "tree_clump":
			wind_material = _material(WIND)
			prop.material = wind_material
	var aura := _rect_node(Rect2(334, 70, 34, 30), QI_FIELD)
	qi_material = aura.material
	qi_material.set_shader_parameter("strength", 0.38)

	var shadow_path: String = ART + manifest.groundShadow.file
	var shadow_texture: Texture2D
	if ResourceLoader.exists(shadow_path):
		shadow_texture = load(shadow_path)
	else:
		shadow_texture = ImageTexture.create_from_image(Image.load_from_file(shadow_path))
	for key in ACTOR_KEYS:
		var actor_index := actors.size()
		var point: Vector2 = [Vector2(158, 207), Vector2(198, 207), Vector2(228, 104), Vector2(277, 108)][actor_index]
		var atlas := AtlasTexture.new()
		atlas.atlas = load(ART + manifest.characters[key].file)
		atlas.region = Rect2(0, 0, 64, 64)
		actor_atlas.append(atlas)
		_sprite(shadow_texture, point, 1.0)
		var actor := _sprite(atlas, point, 1.0)
		var actor_material := _material(FX)
		if actor_index == 1:
			actor_material.set_shader_parameter("outline_strength", 1.0)
			actor_material.set_shader_parameter("outline_color", Color("#3b82f6"))
		actor.material = actor_material
		actors.append(actor)

	vfx_atlas = AtlasTexture.new()
	powers_texture = load(ART + manifest.powers.file)
	ecology_texture = load(ART + manifest.ecologyVfx.file)
	vfx_atlas.atlas = powers_texture
	vfx_atlas.region = Rect2(0, 0, 64, 64)
	fx_sprite = _sprite(vfx_atlas, Vector2(276, 222), 1.0)
	bolt = _rect_node(Rect2(275, 151, 55, 74), BOLT)

	var grid := Vector2i(int(sample.grid.w), int(sample.grid.h))
	var image := Image.create_empty(grid.x, grid.y, false, Image.FORMAT_RGB8)
	field_texture = ImageTexture.create_from_image(image)
	overlay = _rect_node(Rect2(GRID_ORIGIN, Vector2(grid * CELL)), QI_OVERLAY)
	overlay.material.set_shader_parameter("field_map", field_texture)
	overlay.material.set_shader_parameter("grid_size", Vector2(grid))
	var scale_qi := float(sample.scale)
	overlay.material.set_shader_parameter("bands", Vector4(150, 160, 172, 260) / scale_qi)
	_update_field()


func _process(delta: float) -> void:
	if not paused:
		elapsed += delta
	_update_field()
	qi_material.set_shader_parameter("tick_phase", elapsed * 8)
	water_material.set_shader_parameter("tick_phase", elapsed * 8)
	wind_material.set_shader_parameter("tick_phase", elapsed * 2.2)
	for i in range(actors.size()):
		var key: String = ACTOR_KEYS[i]
		var clip_key: String = ANIMAL_CLIPS[animal_clip_index] if i >= 2 else "walk"
		var actor_direction: String = DIRECTIONS[direction_index] if i >= 2 else "south"
		var clip: Dictionary = manifest.characters[key].clips[clip_key]
		var indexes: Array = clip.directions[actor_direction]
		var frame := int((elapsed - actor_clip_started) * float(clip.fps))
		frame = frame % indexes.size() if clip.loop else mini(frame, indexes.size() - 1)
		_set_frame(actor_atlas[i], int(indexes[frame]), int(manifest.characters[key].columns))
		var region := actor_atlas[i].region
		var texture_size := actor_atlas[i].atlas.get_size()
		actors[i].material.set_shader_parameter("frame_uv", Vector4(
			region.position.x / texture_size.x, region.position.y / texture_size.y,
			region.end.x / texture_size.x, region.end.y / texture_size.y))
	var bank: Dictionary = manifest.ecologyVfx if ecology_mode else manifest.powers
	var effect_key: String = bank.effects.keys()[ecology_index] if ecology_mode else VFX_ORDER[selected_power]
	var effect: Dictionary = bank.effects[effect_key]
	var effect_age := elapsed - effect_started
	if not effect_key_pressed:
		effect_age = fmod(effect_age, 2.0)
	var effect_frame := int(effect_age * float(effect.fps))
	fx_sprite.visible = effect_frame < effect.frames.size()
	if fx_sprite.visible:
		_set_frame(vfx_atlas, int(effect.frames[effect_frame]), int(bank.columns))
	bolt.visible = not ecology_mode and selected_power == 0 and fx_sprite.visible
	bolt.material.set_shader_parameter("progress", minf(1.0, effect_age / 0.6))
	queue_redraw()


func _update_field() -> void:
	var next: int = int(elapsed * 2.0) % sample.frames.size()
	if next == frame_index:
		return
	frame_index = next
	var grid := Vector2i(int(sample.grid.w), int(sample.grid.h))
	var image := Image.create_empty(grid.x, grid.y, false, Image.FORMAT_RGB8)
	var values: Array = sample.frames[frame_index].qi
	for y in range(grid.y):
		for x in range(grid.x):
			var normalized := clampf(float(values[y * grid.x + x]) / float(sample.scale), 0, 1)
			image.set_pixel(x, y, Color(normalized, normalized, normalized))
	field_texture.update(image)


func _unhandled_key_input(event: InputEvent) -> void:
	if event is not InputEventKey or not event.pressed or event.echo:
		return
	if event.keycode >= KEY_1 and event.keycode <= KEY_7:
		selected_power = event.keycode - KEY_1
		replay_event_index = -1
		ecology_mode = false
		vfx_atlas.atlas = powers_texture
		effect_started = elapsed
		effect_key_pressed = true
	elif event.keycode == KEY_E:
		replay_event_index = -1
		ecology_mode = true
		ecology_index = (ecology_index + 1) % manifest.ecologyVfx.effects.size()
		vfx_atlas.atlas = ecology_texture
		effect_started = elapsed
		effect_key_pressed = true
	elif event.keycode == KEY_R and not event_samples.is_empty():
		replay_event_index = (replay_event_index + 1) % event_samples.size()
		var event_type: String = event_samples[replay_event_index].event.type
		ecology_index = manifest.ecologyVfx.effects.keys().find(event_type)
		ecology_mode = true
		vfx_atlas.atlas = ecology_texture
		effect_started = elapsed
		effect_key_pressed = true
	elif event.keycode == KEY_A:
		animal_clip_index = (animal_clip_index + 1) % ANIMAL_CLIPS.size()
		actor_clip_started = elapsed
	elif event.keycode == KEY_D:
		direction_index = (direction_index + 1) % DIRECTIONS.size()
		actor_clip_started = elapsed
	elif event.keycode == KEY_Q:
		overlay_enabled = not overlay_enabled
		overlay.visible = overlay_enabled
	elif event.keycode == KEY_SPACE:
		paused = not paused


func _draw() -> void:
	draw_rect(Rect2(0, 0, 384, 256), Color("#172526"))
	draw_rect(Rect2(13, 39, 358, 79), Color("#2b3a38"))
	draw_rect(Rect2(13, 124, 358, 119), Color("#213030"))
	_caption(Vector2(16, 19), "Thiên Đạo · Bộ asset v2", 14, "#efe0bb")
	_caption(Vector2(16, 32), "Làng Việt · Pixel art · LPC / ImageGen", 9, "#8bb7aa")
	var frame: Dictionary = sample.frames[maxi(frame_index, 0)]
	var local_mouse := (get_local_mouse_position() - GRID_ORIGIN) / CELL
	var hint := "Linh khí · tick %s" % int(frame.tick)
	if Rect2(Vector2.ZERO, Vector2(sample.grid.w, sample.grid.h)).has_point(local_mouse):
		var index := floori(local_mouse.y) * int(sample.grid.w) + floori(local_mouse.x)
		hint += " · %d" % int(frame.qi[index])
	_caption(Vector2(22, 244), hint, FONT_SIZE, "#bfd9c9")
	for index in range(5):
		var band := Color("#1f3b4f").lerp(Color("#3ddeba"), index * 0.25)
		draw_rect(Rect2(22 + index * 19, 127, 18, 5), band)
	_caption(Vector2(130, 227), "Người phàm", FONT_SIZE, "#d5c69f")
	_caption(Vector2(186, 227), "Tu sĩ", FONT_SIZE, "#aacfd6")
	var effect_title: String = manifest.ecologyVfx.effects.keys()[ecology_index] if ecology_mode else VFX_LABELS[selected_power]
	_caption(Vector2(234, 141), effect_title, 10, "#efe0bb")
	if replay_event_index >= 0:
		var item: Dictionary = event_samples[replay_event_index]
		var cell: Array = item.cell
		_caption(Vector2(234, 154), "Replay · tick %d · ô %d,%d" % [item.tick, cell[0], cell[1]],
			FONT_SIZE, "#bfd9c9")
	_caption(Vector2(235, 242), "1–7 quyền năng · Q linh khí", FONT_SIZE, "#bfd9c9")
	_caption(Vector2(130, 114), "A động tác · D hướng · E hiệu ứng · R replay", FONT_SIZE, "#bfd9c9")
	if frame_index < 0:
		return
	var terrain: Array = sample.frames[frame_index].terrain
	for y in range(int(sample.grid.h)):
		for x in range(int(sample.grid.w)):
			var color: String = ["#718557", "#3c7970", "#676f73", "#52b6a6"][int(terrain[y * int(sample.grid.w) + x])]
			draw_rect(Rect2(GRID_ORIGIN + Vector2(x, y) * CELL, Vector2(CELL, CELL)), Color(color))


func _caption(point: Vector2, value: String, size: int, color: String) -> void:
	draw_string(ThemeDB.fallback_font, point, value, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(color))


func _sprite(texture: Texture2D, point: Vector2, zoom: float) -> Sprite2D:
	var sprite := Sprite2D.new()
	sprite.texture = texture
	sprite.centered = false
	sprite.offset = Vector2(-32, -52)
	sprite.position = point
	sprite.scale = Vector2.ONE * zoom
	add_child(sprite)
	return sprite


func _material(shader: Shader) -> ShaderMaterial:
	var shader_material := ShaderMaterial.new()
	shader_material.shader = shader
	return shader_material


func _rect_node(rect: Rect2, shader: Shader) -> ColorRect:
	var node := ColorRect.new()
	node.position = rect.position
	node.size = rect.size
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	node.material = _material(shader)
	add_child(node)
	return node


func _set_frame(atlas: AtlasTexture, frame: int, columns: int) -> void:
	atlas.region = Rect2((frame % columns) * 64, floori(float(frame) / columns) * 64, 64, 64)
