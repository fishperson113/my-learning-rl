extends Node2D

const ASSETS = "res://assets/"
const ART = ASSETS + "art/"
const SIZE = 64
const ORIGIN = Vector2(132, 98)
const DIRECTIONS = ["east", "south", "west", "north"]
const TARGETS = [Vector2(171, 98), Vector2(132, 124), Vector2(93, 98), Vector2(132, 71)]
const REALM_LABELS = ["Luyện Khí", "Trúc Cơ", "Kim Đan"]

var kit: Dictionary
var world_art: Dictionary
var ui_theme: Theme
var title_font: Font
var icon_sheet: Texture2D
var skill_names: Array
var realm_index := 1
var direction := 0
var selected := -1
var clock := 0.0
var running := false
var playback_paused := false
var timeline: HSlider
var skill_buttons: Array[Button] = []
var actor: Sprite2D
var effect: Sprite2D
var actor_frame: AtlasTexture
var fx_frame: AtlasTexture
var name_label: Label
var status_label: Label
var action_bar: ProgressBar
var realm_label: Label


func _ready() -> void:
	get_window().content_scale_size = Vector2i(384, 256)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	kit = _json("frontend_manifest.json")
	world_art = _json("art/manifest.json")
	skill_names = kit.combat.skills.keys()
	icon_sheet = _png("ui/" + kit.ui.iconAtlas)
	_build_theme()
	_make_actor()
	_make_hud()
	_render_clip()


func _process(delta: float) -> void:
	if running and not playback_paused:
		clock += delta
		_render_clip()


func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode >= KEY_1 and event.keycode <= KEY_8:
			_play_skill(event.keycode - KEY_1)
		elif event.keycode == KEY_D:
			_turn()
		elif event.keycode == KEY_SPACE:
			_toggle_pause()


func _draw() -> void:
	draw_rect(Rect2(0, 0, 384, 256), Color("#16201e"))
	draw_rect(Rect2(13, 43, 239, 108), Color("#2c3d34"))
	draw_rect(Rect2(13, 43, 239, 108), Color("#796347"), false)
	for y in range(49, 150, 12):
		draw_line(Vector2(15, y), Vector2(250, y), Color("#34473b"))
	for x in range(24, 252, 12):
		draw_line(Vector2(x, 44), Vector2(x, 149), Color("#34473b"))
	draw_circle(TARGETS[direction], 6, Color("#be9d64"), false, 1)
	draw_circle(TARGETS[direction], 2, Color("#be9d64"))


func _make_actor() -> void:
	actor_frame = AtlasTexture.new()
	actor_frame.atlas = _png("art/" + world_art.characters.cultivator_robe_01.file)
	actor_frame.region = Rect2(0, 0, SIZE, SIZE)
	actor_frame.filter_clip = true
	actor = _sprite(actor_frame, ORIGIN)
	actor.material = ShaderMaterial.new()
	actor.material.shader = preload("res://assets/shaders/sprite_fx.gdshader")
	actor.material.set_shader_parameter("outline_strength", 1.0)
	fx_frame = AtlasTexture.new()
	fx_frame.atlas = _png(kit.combat.file)
	fx_frame.region = Rect2(0, 0, SIZE, SIZE)
	fx_frame.filter_clip = true
	effect = _sprite(fx_frame, TARGETS[direction])
	effect.hide()


func _make_hud() -> void:
	var hud := Control.new()
	hud.theme = ui_theme
	hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(hud)
	_label(hud, "Thiên Đạo", Vector2(14, 7), 16, true)
	_label(hud, "Bộ thử chiến đấu", Vector2(15, 26), 9)
	_button(hud, "Đổi hướng", "pin", Rect2(172, 10, 80, 24), _turn)
	var inspector := _panel(hud, Rect2(259, 10, 113, 141), "panel")
	_label(inspector, "Tu sĩ", Vector2(10, 9), 13, true)
	realm_label = _label(inspector, REALM_LABELS[realm_index], Vector2(10, 28), 9)
	_meter(inspector, "Sinh lực", "health", kit.ui.colors.health, 0.82, 47)
	_meter(inspector, "Linh khí", "mana", kit.ui.colors.mana, 0.62, 73)
	_button(inspector, "Đổi cảnh giới", "step", Rect2(8, 109, 97, 24), _change_realm)

	var tray := _panel(hud, Rect2(12, 157, 360, 89), "panel")
	name_label = _label(tray, "Chọn một kỹ năng", Vector2(9, 7), 11, true)
	status_label = _label(tray, "Phím 1–8 hoặc bấm vào ô", Vector2(9, 67), 9)
	action_bar = _progress(tray, Rect2(242, 12, 104, 7), kit.ui.colors.mana)
	var play_button := _button(tray, "", "pause", Rect2(223, 63, 23, 22), _toggle_pause)
	play_button.tooltip_text = "Dừng hoặc phát tiếp"
	timeline = HSlider.new()
	timeline.position = Vector2(253, 66)
	timeline.size = Vector2(93, 16)
	timeline.max_value = 5
	timeline.step = 1
	timeline.add_theme_stylebox_override("slider", _style("track"))
	timeline.add_theme_icon_override("grabber", _icon("pin"))
	timeline.add_theme_icon_override("grabber_highlight", _icon("pin"))
	timeline.tooltip_text = "Tua khung hình kỹ năng"
	timeline.value_changed.connect(_seek)
	tray.add_child(timeline)
	for index in range(skill_names.size()):
		var entry: Dictionary = kit.combat.skills[skill_names[index]]
		var button := _button(tray, str(index + 1), entry.icon, Rect2(8 + index * 43, 27, 40, 33),
			_play_skill.bind(index))
		button.tooltip_text = entry.label
		button.toggle_mode = true
		skill_buttons.append(button)


func _build_theme() -> void:
	ui_theme = Theme.new()
	ui_theme.default_font = _font(kit.ui.fonts.regular)
	ui_theme.default_font_size = 10
	title_font = _font(kit.ui.fonts.semibold)
	for state in ["normal", "hover", "pressed", "focus", "disabled"]:
		ui_theme.set_stylebox(state, "Button", _style(state))
	ui_theme.set_stylebox("panel", "TooltipPanel", _style("tooltip"))
	for control in ["Label", "Button", "TooltipLabel"]:
		ui_theme.set_color("font_color", control, Color(kit.ui.colors.text))
	ui_theme.set_color("font_hover_color", "Button", Color("#fff6d5"))
	ui_theme.set_color("font_disabled_color", "Button", Color("#aba391"))


func _play_skill(index: int) -> void:
	selected = index
	for i in range(skill_buttons.size()):
		skill_buttons[i].set_pressed_no_signal(i == index)
	clock = 0.0
	running = true
	playback_paused = false
	var entry: Dictionary = kit.combat.skills[skill_names[selected]]
	name_label.text = entry.label
	status_label.text = "Đang thi triển"
	_render_clip()


func _turn() -> void:
	direction = (direction + 1) % DIRECTIONS.size()
	queue_redraw()
	_render_clip()


func _change_realm() -> void:
	realm_index = (realm_index + 1) % REALM_LABELS.size()
	realm_label.text = REALM_LABELS[realm_index]
	_render_clip()


func _toggle_pause() -> void:
	if selected >= 0:
		if running:
			playback_paused = not playback_paused
		else:
			_play_skill(selected)


func _seek(frame: float) -> void:
	if selected >= 0:
		clock = frame / float(kit.combat.skills[skill_names[selected]].fps)
		running = true
		playback_paused = true
		_render_clip()


func _render_clip() -> void:
	var spec: Dictionary = world_art.characters.cultivator_robe_01
	var clip_name := "idle"
	var age_frame := 0
	var pose := 0
	actor.position = ORIGIN
	if running:
		var skill: Dictionary = kit.combat.skills[skill_names[selected]]
		age_frame = int(clock * float(skill.fps))
		var count: int = skill.effectFrames.size()
		running = age_frame < count
		action_bar.value = minf(clock * float(skill.fps) / count, 1.0)
		if running:
			clip_name = skill.actorClip if spec.clips.has(skill.actorClip) else skill.fallbackClip
			pose = int(skill.actorPoses[age_frame])
			timeline.set_value_no_signal(age_frame)
			var touch := int(skill.contactFrame)
			status_label.text = "Chuẩn bị" if age_frame < touch else ("Chạm" if age_frame == touch else "Hồi thế")
			_set_region(fx_frame, int(skill.effectFrames[age_frame]), int(kit.combat.columns))
			_place_effect(skill.anchor, age_frame, count)
			if skill.anchor == "path":
				actor.position = effect.position
			effect.show()
		else:
			effect.hide()
			status_label.text = "Hoàn tất · có thể thử lại"
	var frames: Array = spec.clips[clip_name].directions[DIRECTIONS[direction]]
	_set_region(actor_frame, int(frames[mini(pose, frames.size() - 1)]), int(spec.columns))
	var atlas_size := actor_frame.atlas.get_size()
	var region := actor_frame.region
	actor.material.set_shader_parameter("frame_uv",
		Vector4(region.position.x / atlas_size.x, region.position.y / atlas_size.y,
			region.end.x / atlas_size.x, region.end.y / atlas_size.y))
	var colors: Array = world_art.realmColors.values()
	actor.material.set_shader_parameter("outline_color", Color(colors[realm_index]))


func _place_effect(anchor: String, frame: int, count: int) -> void:
	var target: Vector2 = TARGETS[direction]
	var ratio := float(frame) / (count - 1)
	effect.position = target
	effect.flip_h = direction == 2
	match anchor:
		"self", "area":
			effect.position = actor.position
		"path", "projectile":
			effect.position = actor.position.lerp(target, ratio)


func _meter(parent: Control, text: String, icon_name: String, color: String, value: float, y: int) -> void:
	var icon := TextureRect.new()
	icon.texture = _icon(icon_name)
	icon.position = Vector2(7, y)
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(icon)
	_label(parent, text, Vector2(25, y), 9)
	_progress(parent, Rect2(25, y + 14, 73, 6), color).value = value


func _progress(parent: Control, box: Rect2, color: String) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.max_value = 1.0
	bar.step = 0.0
	bar.show_percentage = false
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var track := _style("track")
	track.set_texture_margin(SIDE_TOP, 2)
	track.set_texture_margin(SIDE_BOTTOM, 2)
	track.set_content_margin(SIDE_TOP, 1)
	track.set_content_margin(SIDE_BOTTOM, 1)
	bar.add_theme_stylebox_override("background", track)
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color(color)
	bar.add_theme_stylebox_override("fill", fill)
	parent.add_child(bar)
	bar.position = box.position
	bar.size = box.size
	return bar


func _panel(parent: Control, box: Rect2, style_name: String) -> Panel:
	var panel := Panel.new()
	panel.position = box.position
	panel.size = box.size
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_theme_stylebox_override("panel", _style(style_name))
	parent.add_child(panel)
	return panel


func _label(parent: Control, text: String, at: Vector2, size: int, heading := false) -> Label:
	var label := Label.new()
	label.position = at
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	if heading:
		label.add_theme_font_override("font", title_font)
	parent.add_child(label)
	return label


func _button(parent: Control, text: String, icon_name: String, box: Rect2, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.icon = _icon(icon_name)
	button.add_theme_font_size_override("font_size", 9)
	button.add_theme_constant_override("h_separation", 2)
	button.add_theme_constant_override("icon_max_width", 16)
	button.pressed.connect(action)
	parent.add_child(button)
	button.position = box.position
	button.size = box.size
	return button


func _style(key: String) -> StyleBoxTexture:
	var skin := StyleBoxTexture.new()
	var data: Dictionary = kit.ui.slices[key]
	skin.texture = _png("ui/" + data.file)
	for side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		skin.set_texture_margin(side, float(data.margin))
		skin.set_content_margin(side, 3.0)
	return skin


func _icon(key: String) -> AtlasTexture:
	var region := AtlasTexture.new()
	region.atlas = icon_sheet
	var index := int(kit.ui.icons[key])
	region.region = Rect2(index % 8 * 16, floori(index / 8.0) * 16, 16, 16)
	region.filter_clip = true
	return region


func _sprite(texture: Texture2D, at: Vector2) -> Sprite2D:
	var sprite := Sprite2D.new()
	sprite.centered = false
	sprite.offset = Vector2(-32, -52)
	sprite.texture = texture
	sprite.position = at
	add_child(sprite)
	return sprite


func _set_region(texture: AtlasTexture, index: int, columns: int) -> void:
	texture.region = Rect2(index % columns * SIZE, floori(float(index) / columns) * SIZE, SIZE, SIZE)


func _json(relative_path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(ASSETS + relative_path))


func _png(relative_path: String) -> Texture2D:
	var path := ASSETS + relative_path
	if ResourceLoader.exists(path):
		return load(path)
	return ImageTexture.create_from_image(Image.load_from_file(path))


func _font(relative_path: String) -> Font:
	var path := ASSETS + "ui/" + relative_path
	if ResourceLoader.exists(path):
		return load(path)
	var font := FontFile.new()
	font.load_dynamic_font(path)
	return font
