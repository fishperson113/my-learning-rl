extends Node2D

const EVENT_POWERS = {"tribulation_strike": "tribulation", "village_support": "support_village",
	"heaven_create": "create_species", "entity_guided": "guide_entity",
	"blueprint_update": "modify_blueprint"}
const REGION_POWERS = ["smooth_qi", "change_terrain"]
const ASSET_ROOT = "res://assets/art/"

var assets: Dictionary
var textures: Dictionary
var active: Array[Dictionary] = []
var time := 0.0
var to_pixel: Callable
var map_view := Rect2()
var hud_cover := Rect2()
var size_on_map := 32.0


func configure(data: Dictionary) -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	assets = data
	for bank in ["powers", "ecologyVfx", "civicVfx"]:
		var path: String = ASSET_ROOT + assets[bank].file
		if ResourceLoader.exists(path):
			textures[bank] = load(path)
		else:
			textures[bank] = ImageTexture.create_from_image(Image.load_from_file(path))


func clear() -> void:
	active.clear()
	queue_redraw()


func enter_tick(snapshot: Dictionary, previous: Dictionary, tick_time: float) -> void:
	var positions: Dictionary = snapshot.get("graphics", {}).get("positions", {})
	var previous_positions: Dictionary = previous.get("graphics", {}).get("positions", {})
	for event in snapshot.events:
		var key: String = event.type
		var bank := "powers" if EVENT_POWERS.has(key) else "ecologyVfx"
		if assets.civicVfx.effects.has(key):
			bank = "civicVfx"
		var effect: String = EVENT_POWERS.get(key, key)
		if not assets[bank].effects.has(effect):
			continue
		var point := Vector2.INF
		if event.has("x") and event.has("y"):
			point = Vector2(event.x, event.y)
		elif event.get("target") is Array and event.target.size() >= 2:
			point = Vector2(event.target[0], event.target[1])
		else:
			var id := int(event.get("target_id", event.get("id", -1)))
			point = positions.get(id, previous_positions.get(id, Vector2.INF))
			if point == Vector2.INF and id >= 0:
				for frame in [snapshot, previous]:
					if frame.has("graphics"):
						continue
					for entity in frame.get("entities", []):
						if int(entity.id) == id:
							point = Vector2(entity.x, entity.y)
							break
					if point != Vector2.INF:
						break
		if point != Vector2.INF:
			var destination := point
			if key == "demonic_drain" and event.has("source_x") and event.has("source_y"):
				destination = Vector2(event.source_x, event.source_y)
			_spawn(bank, effect, point, tick_time, destination)
	var action: Dictionary = snapshot.action
	var region: Variant = action.get("region")
	if action.get("type") in REGION_POWERS and region is Array and region.size() == 4:
		var center := Vector2(region[0], region[1]) + (Vector2(region[2], region[3]) - Vector2.ONE) * 0.5
		_spawn("powers", action.type, center, tick_time)


func present(seconds: float) -> void:
	time = seconds
	for i in range(active.size() - 1, -1, -1):
		var item: Dictionary = active[i]
		if time - float(item.start) >= float(item.frames.size()) / float(item.fps):
			active.remove_at(i)
	queue_redraw()


func _spawn(bank: String, effect: String, point: Vector2, tick_time: float, destination := Vector2.INF) -> void:
	var entry: Dictionary = assets[bank].effects[effect]
	active.append({"bank": bank, "point": point, "start": tick_time,
		"destination": point if destination == Vector2.INF else destination,
		"frames": entry.frames, "fps": entry.fps})


func _draw() -> void:
	for item in active:
		var index := int(maxf(0.0, time - float(item.start)) * float(item.fps))
		if index >= item.frames.size():
			continue
		var columns := int(assets[item.bank].columns)
		var frame := int(item.frames[index])
		var region := Rect2(frame % columns * 64, floori(float(frame) / columns) * 64, 64, 64)
		var progress := clampf((time - float(item.start)) * float(item.fps) / maxf(1, item.frames.size() - 1), 0, 1)
		var origin: Vector2 = item.point
		var point: Vector2 = to_pixel.call(origin.lerp(item.destination, progress))
		var box := Rect2((point - Vector2(0.5, 0.8125) * size_on_map).round(), Vector2.ONE * size_on_map)
		var clipped := box.intersection(map_view)
		if clipped.has_area() and not clipped.intersects(hud_cover):
			var ratio := 64.0 / size_on_map
			region = Rect2(region.position + (clipped.position - box.position) * ratio, clipped.size * ratio)
			draw_texture_rect_region(textures[item.bank], clipped, region)
