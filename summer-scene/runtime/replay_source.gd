extends RefCounted

var size := Vector2i.ZERO
var frames: Array[Dictionary] = []
var error := ""
var terrain: Array = []
var water_stroke := {}
const WATER_STROKE_TICKS := 4
var elevation: Array = []
var landscape: Array = []
var layers: Dictionary = {}
var uses: Dictionary = {}
var last_power: Dictionary = {}
var next_tick := 0
# Only measured samples advance the visual history. Seeking reads a stored mask.
const WILT_QI := 4
const ASH_TICKS := 10
var zero_since := PackedInt32Array()
var last_ground_states := PackedByteArray()
var stone_deposits := {}
var ground_stress: Image

func _sample_ground(qi: Array, tick: int) -> void:
	var states := PackedByteArray()
	states.resize(qi.size())
	for i in qi.size():
		var value := int(qi[i])
		if value > 0:
			zero_since[i] = -1
		elif zero_since[i] < 0:
			zero_since[i] = tick
		# 0 = healthy, 1..4 = increasing wilt, 5 = persistent ash.
		states[i] = 5 if value == 0 and tick-zero_since[i] >= ASH_TICKS else clampi(WILT_QI-value,0,WILT_QI)
	if ground_stress != null and states == last_ground_states:
		return
	last_ground_states = states
	ground_stress = preload("res://runtime/ground_data.gd").dual_image(states,size)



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
	water_stroke = {}
	stone_deposits = {}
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
	elevation = header.get("elevation", [])
	if not elevation.is_empty() and elevation.size() != cells:
		return _fail("Lớp cao độ sai kích thước")
	landscape = header.get("landscape", [])
	if not landscape.is_empty() and landscape.size() != cells:
		return _fail("Lớp cảnh quan sai kích thước")
	zero_since.resize(cells)
	zero_since.fill(-1)
	ground_stress = null
	layers = {}
	var initial_qi: Array = header.get("initial_qi", [])
	if initial_qi.size() == cells:
		layers.qi = initial_qi
		_sample_ground(initial_qi, 0)
	return true


func append_tick(tick: Variant) -> bool:
	var cells := size.x * size.y
	if tick is not Dictionary or tick.get("type") != "tick":
		return _fail("Tick không hợp lệ tại dòng %d" % (next_tick + 2))
	var number := int(tick.get("t", -1))
	if number != next_tick:
		return _fail("Replay phải có tick liên tiếp từ 0 (dòng %d)" % (next_tick + 2))
	var changes: Array = tick.get("terrain_changes", [])
	var action: Variant = tick.get("action")
	var brush: Dictionary = tick.get("terrain_brush",{})
	var before := terrain
	var prior_heights := elevation
	if not water_stroke.is_empty() and water_stroke.has("brush"):
		water_stroke = {}
	if not water_stroke.is_empty() and number >= int(water_stroke.tick) + WATER_STROKE_TICKS:
		water_stroke = {}
	if not changes.is_empty():
		var prior := terrain
		terrain = terrain.duplicate()
		var wet := {}
		for change in changes:
			var cell := Vector2i(int(change.x), int(change.y))
			var tile := int(change.to)
			if not Rect2i(Vector2i.ZERO, size).has_point(cell) or tile < 0 or tile > 3:
				return _fail("Thay đổi địa hình không hợp lệ tại dòng %d" % (next_tick + 2))
			terrain[cell.y * size.x + cell.x] = tile
			if change.has("height") and not elevation.is_empty():
				if is_same(prior_heights,elevation):
					elevation = elevation.duplicate()
				elevation[cell.y*size.x+cell.x] = int(change.height)
			if tile == 1 and int(prior[cell.y*size.x+cell.x]) != 1:
				wet[cell] = true
		if brush.is_empty() and not wet.is_empty() and action is Dictionary and action.get("type") == "change_terrain" and action.get("target") == "water":
			var area := Rect2i(wet.keys()[0],Vector2i.ONE)
			for cell: Vector2i in wet:
				area = area.merge(Rect2i(cell,Vector2i.ONE))
			var path := PackedFloat32Array()
			var path_image := Image.create(area.size.x,1,false,Image.FORMAT_RF)
			for x in area.size.x:
				var ideal := .5-.16*sin(TAU*(x+.5)/area.size.x)
				var best := INF
				var height := ideal
				for y in area.size.y:
					var v := (y+.5)/area.size.y
					if wet.has(area.position+Vector2i(x,y)) and absf(v-ideal)<best:
						height = v
						best = absf(v-ideal)
				path.append(height)
				path_image.set_pixel(x,0,Color(height,0,0))
			for cell: Vector2i in wet:
				var q := (Vector2(cell)+Vector2(.5,.5)-Vector2(area.position))/Vector2(area.size)
				wet[cell] = .13+.57*q.x+.25*absf(q.y-path[cell.x-area.position.x])
			var flooded_trees := []
			var tree_front := {}
			var debris_front := {}
			if not frames.is_empty():
				var removed := {}
				for event in tick.get("events",[]):
					if event.type == "tree_fall":
						removed[int(event.id)] = true
				for entity in frames.back().entities:
					var cell := Vector2i(entity.x,entity.y)
					if entity.kind == "tree" and removed.has(int(entity.id)) and wet.has(cell):
						flooded_trees.append(entity)
						tree_front[int(entity.id)] = wet[cell]
				var existing := {}
				for item in frames.back().remains:
					existing[int(item.id)] = true
				for item in tick.get("remains",[]):
					var cell := Vector2i(item.x,item.y)
					if wet.has(cell) and not existing.has(int(item.id)):
						debris_front[int(item.id)] = wet[cell]
			water_stroke = {"tick":number,"area":area,"path":path,"path_image":path_image,"trees":flooded_trees,"tree_front":tree_front,"debris_front":debris_front,
				"prior_mask":preload("res://runtime/ground_data.gd").dual_image(PackedByteArray(prior),size)}
	if not brush.is_empty():
		var points := PackedVector2Array()
		for xy in brush.points:
			points.append(Vector2(xy[0],xy[1]))
		var prior_mask := preload("res://runtime/ground_data.gd").terrain_mask(before,size)
		var tree_front := {}
		var debris_front := {}
		var trees := []
		if not frames.is_empty() and brush.target == "water":
			var removed := {}
			for event in tick.get("events",[]):
				if event.type == "tree_fall":
					removed[int(event.id)] = true
			var wet := {}
			for change in changes:
				if change.cause == "heaven" and int(change.to) == 1:
					wet[Vector2i(change.x,change.y)] = true
			for entity in frames.back().entities:
				var cell := Vector2i(entity.x,entity.y)
				if removed.has(int(entity.id)) and wet.has(cell):
					trees.append(entity)
					tree_front[int(entity.id)] = _brush_contact(Vector2(cell)+Vector2(.5,.5),points,brush)
			var existing := {}
			for item in frames.back().remains:
				existing[int(item.id)] = true
			for item in tick.get("remains",[]):
				var cell := Vector2i(item.x,item.y)
				if wet.has(cell) and not existing.has(int(item.id)):
					debris_front[int(item.id)] = _brush_contact(Vector2(cell)+Vector2(.5,.5),points,brush)
		water_stroke = {"brush":brush,"points":points,"tick":number,"prior_mask":prior_mask,
			"trees":trees,"tree_front":tree_front,"debris_front":debris_front,"prior_heights":prior_heights}
	if tick.has("layers"):
		layers = layers.duplicate()
		for key in tick.layers:
			var values: Variant = tick.layers[key]
			if values is not Array or values.size() != cells:
				return _fail("Lớp %s sai kích thước tại dòng %d" % [key, next_tick + 2])
			layers[key] = values
			if key == "qi":
				_sample_ground(values, number)
	var action_type: String = action.get("type", "none") if action is Dictionary else "none"
	if action_type != "none":
		uses = uses.duplicate()
		uses[action_type] = int(uses.get(action_type, 0)) + 1
		for cast in tick.get("casts",[]).slice(1):
			var extra: String = cast.action.type
			uses[extra] = int(uses.get(extra,0)) + 1
		var events: Array = tick.get("events", [])
		last_power = {"type": action_type, "at": number, "effect": events[0] if not events.is_empty() else {}}
	var actors: Dictionary = {}
	var cultivators := {}
	var flying: Dictionary = {}
	var lifted := {}
	var grounded := {}
	if tick.has("stone_deposits"):
		stone_deposits = {}
		for deposit in tick.stone_deposits:
			stone_deposits[Vector2i(deposit[0],deposit[1])] = int(deposit[2])
	var copied_deposits := false
	for event in tick.get("events",[]):
		if not tick.has("stone_deposits") and event.type == "resource_harvest" and event.get("from_mine",false):
			if not copied_deposits:
				stone_deposits = stone_deposits.duplicate()
				copied_deposits = true
			var stone_cell := Vector2i(event.x,event.y)
			stone_deposits[stone_cell] = int(event.remaining)
		if event.type == "formation_step" and event.get("maneuver","") in ["flank","retreat","recover"]:
			grounded[int(event.id)] = true
		if event.type == "entity_moved":
			lifted[int(event.entity_id)] = true
	var steps := {}
	var previous: Dictionary = frames.back().actors if not frames.is_empty() else {}
	for entity in tick.get("entities", []):
		if entity.kind not in ["mortal", "cultivator", "herbivore", "predator"]:
			continue
		var id := int(entity.id)
		if entity.kind == "cultivator":
			cultivators[id] = true
		var cell := Vector2i(entity.x, entity.y)
		var last: Vector3i = previous.get(id, Vector3i(cell.x, cell.y, 0))
		var facing := last.z
		var step := cell - Vector2i(last.x,last.y)
		if step != Vector2i.ZERO and maxi(absi(step.x),absi(step.y)) == 1 and not lifted.has(id):
			steps[id] = step
		if entity.kind == "cultivator" and steps.has(id) and not grounded.has(id):
			flying[id] = true
		if cell.x != last.x:
			facing = 2 if cell.x > last.x else 1
		elif cell.y != last.y:
			facing = 0 if cell.y > last.y else 3
		actors[id] = Vector3i(cell.x, cell.y, facing)
	# Store visual tails on the decoded frame so live play and arbitrary seeks agree.
	var sprouts := {}
	var seed_flights := {}
	var new_seeds := {}
	if not frames.is_empty():
		for id in frames.back().get("seed_flights",{}):
			var flight: Dictionary = frames.back().seed_flights[id]
			if number == int(flight.tick)+1:
				seed_flights[id] = flight
		var previous_births: Dictionary = frames.back().get("tree_births",{})
		for id in previous_births:
			if number - int(previous_births[id]) < 40:
				sprouts[id] = previous_births[id]
	for event in tick.get("events",[]):
		if event.type in ["birth","qi_born"] and event.get("kind") == "tree":
			sprouts[int(event.id)] = number
			if event.type == "birth" and event.has("parent_id"):
				new_seeds[int(event.id)] = int(event.parent_id)
	if not new_seeds.is_empty():
		var roots := {}
		for tree in tick.get("entities",[]):
			if tree.kind == "tree":
				roots[int(tree.id)] = Vector2(tree.x,tree.y)
		for child in new_seeds:
			var parent: int = new_seeds[child]
			if roots.has(child) and roots.has(parent):
				seed_flights[child] = {"tick":number,"parent":parent,"source":roots[parent],"dest":roots[child]}
	var falling: Array = []
	if not frames.is_empty():
		var prev: Dictionary = frames.back()
		for tree in prev.get("falling_trees", []):
			if number - int(tree.fell_at) < 2:
				falling.append(tree)
		var deaths := {}
		for event in tick.get("events", []):
			if event.type == "death":
				deaths[int(event.id)] = true
		if not deaths.is_empty():
			for tree in prev.entities:
				if tree.kind == "tree" and deaths.has(int(tree.id)) and not water_stroke.get("tree_front",{}).has(int(tree.id)):
					var ghost: Dictionary = tree.duplicate()
					ghost.fell_at = number
					falling.append(ghost)
	frames.append({"weather":tick.get("weather",{}),"seed_flights":seed_flights,"tree_births":sprouts,"falling_trees":falling,"has_relief":not elevation.is_empty(), "terminal_reason": tick.get("terminal_reason",""), "ground_stress": ground_stress, "actors": actors, "steps": steps, "tick": number, "terrain": terrain, "layers": layers,
		"roads":tick.get("roads",[]),"stone_deposits":stone_deposits,"has_resources":tick.has("resource_piles"),"resource_piles":tick.get("resource_piles",[]), "entities": tick.get("entities", []), "remains": tick.get("remains", []),
		"village_story": tick.get("village_story", []), "events": tick.get("events", []), "casts": tick.get("casts", []), "flying": flying, "cultivators": cultivators,
		"action": action if action is Dictionary else {}, "uses": uses, "last_power": last_power, "water_stroke":water_stroke,"elevation":elevation,"player_result":tick.get("player_result",{}),
		"total_energy": tick.get("total_energy", null)})
	next_tick += 1
	return true


func _fail(message: String) -> bool:
	frames.clear()
	error = message
	return false

# First instant at which the circular tip touches the cell centre, within this tick.
func _brush_contact(cell: Vector2, points: PackedVector2Array, brush: Dictionary) -> float:
	var travelled := 0.
	var total := 0.
	var first := INF
	for i in range(1,points.size()):
		var a := points[i-1]
		var b := points[i]
		var length := a.distance_to(b)
		var axis := a.direction_to(b)
		var along := (cell-a).dot(axis)
		var side := absf((cell-a).cross(axis))
		if cell.distance_to(a+axis*clampf(along,0.,length)) <= float(brush.radius):
			first = minf(first,travelled+maxf(0.,along-sqrt(maxf(0.,float(brush.radius)**2-side**2))))
		total += length
		travelled += length
	return clampf((first/maxf(1.,total)-float(brush.first))/(float(brush.last)-float(brush.first)),0.,.94)
