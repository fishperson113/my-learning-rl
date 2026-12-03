extends MultiMeshInstance2D

const DIRECTIONS = ["south", "west", "east", "north"]
var actor_slots: Dictionary
var clips: Dictionary
var palette: ShaderMaterial
var buildings: Array = []
var residents: Array = []
var markers: Array = []
var realm_signs: Array = []
var domains: Array = []


func configure(atlas: Texture2D, sequences: Dictionary) -> void:
	texture = atlas
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	clips = sequences
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_2D
	multimesh.use_custom_data = true
	multimesh.mesh = QuadMesh.new()
	palette = ShaderMaterial.new()
	palette.shader = preload("res://assets/shaders/entity_batch.gdshader")
	palette.set_shader_parameter("atlas_tiles", Vector2(atlas.get_size()) / 64.0)
	material = palette
	z_index = -1


static func bake(snapshot: Dictionary, previous: Dictionary, grid: Vector2i,
		files: Dictionary, sizes: Dictionary, art: Dictionary, sequences: Dictionary) -> Dictionary:
	var ground: Dictionary
	if previous.has("ground_art") and previous.terrain == snapshot.terrain:
		ground = previous.ground_art
	else:
		ground = preload("res://runtime/ground_data.gd").bake(snapshot.terrain, grid)
	return {"graphics":prepare(snapshot,previous,files,sizes,art,sequences), "ground_art":ground}


# Data-only routine: live states can be prepared on the decoder thread.
static func prepare(snapshot: Dictionary, previous_frame: Dictionary, files: Dictionary,
		sizes: Dictionary, art: Dictionary, sequences: Dictionary) -> Dictionary:
	var ordered: Array = snapshot.entities.duplicate()
	ordered.sort_custom(func(a,b): return a.y < b.y if a.y != b.y else a.id < b.id)
	var doors := {}
	var scenery: Array = []
	var ground_actors: Array = []
	var airborne: Array = []
	var flying: Dictionary = snapshot.get("flying", {})
	var previously_flying: Dictionary = previous_frame.get("flying", {})
	var population := {}
	var positions := {}
	for entity in ordered:
		population[entity.kind] = int(population.get(entity.kind,0)) + 1
		positions[int(entity.id)] = Vector2(entity.x, entity.y)
		if art.propVariants.has(entity.kind):
			scenery.append(entity)
		elif flying.has(int(entity.id)):
			airborne.append(entity)
		else:
			ground_actors.append(entity)
		if entity.kind in ["sect","village"] and entity.get("state") != "construction":
			doors[Vector2i(entity.x,entity.y)] = true
	var previous: Dictionary = {}
	var practicing := {}
	var was_practicing := {}
	if previous_frame.has("graphics"):
		previous = previous_frame.graphics.positions
		was_practicing = previous_frame.graphics.practicing
	else:
		for entity in previous_frame.get("entities",[]):
			previous[int(entity.id)] = Vector2(entity.x,entity.y)
			if entity.kind == "cultivator" and entity.get("state") in ["cultivate","stabilize","ward"]:
				was_practicing[int(entity.id)] = true
	var strikes := {}
	var wounds := {}
	for event in snapshot.get("events", []):
		if event.type == "attack" and event.has("attacker_id"):
			strikes[int(event.attacker_id)] = true
			if int(event.get("damage", 0)) > 0 and event.has("target_id"):
				wounds[int(event.target_id)] = true
	var actors: Dictionary = snapshot.actors
	var houses: Array = []
	var indoor: Array = []
	var flags: Array = []
	var signs: Array = []
	var holds: Array = []
	var buffer := PackedFloat32Array()
	# Keep capacity in slabs so normal birth/death does not recreate a GPU buffer each update.
	var remains: Array = snapshot.get("remains", [])
	var capacity := ceili((ordered.size() + remains.size() + 2 * int(population.get("tree", 0)))/256.) * 256
	buffer.resize(12 * capacity)
	var slots := {}
	var count := 0
	# Ground-level material is drawn first, underneath the animals feeding on it.
	for item in remains:
		var source: String = item.source
		var clip: String = "remains_%s_%s" % [source, item.stage]
		if item.get("kind") == "meat" and int(item.get("food", 0)) > 0:
			clip += "_food"
		if not sequences.has(clip):
			continue
		var base := count * 12
		var id := int(item.id)
		buffer[base] = 1.
		buffer[base+3] = float(item.x) + .5 + (id % 3 - 1) * .12
		buffer[base+5] = 1.
		buffer[base+7] = float(item.y) + .65 + (int(id / 3.) % 3 - 1) * .08
		buffer[base+8] = sequences[clip][0]
		buffer[base+9] = 1. # One still frame
		buffer[base+10] = 4. # Zero movement, visible outdoors
		buffer[base+11] = float(sizes[source]) / 8.
		count += 1
	# Preserve foot-Y ordering within each pass while sharing one atlas and draw call.
	scenery.append_array(ground_actors)
	scenery.append_array(airborne)
	for entity in scenery:
		var kind: String = entity.kind
		if not files.has(kind) or entity.get("state") == "construction":
			continue
		var id := int(entity.id)
		var at := Vector2(entity.x, entity.y)
		var start: Vector2 = previous.get(id, at)
		var delta := at - start
		if absf(delta.x) + absf(delta.y) > 1.:
			start = at
			delta = Vector2.ZERO
		var from_door := false
		var to_door := false
		var size_on_grid: float = sizes[kind]
		var offset := Vector2(.5,.62)
		var key: String = files[kind]
		var crown_count := 0
		var animation_phase := id % 97
		var once := false
		if art.propVariants.has(kind):
			var variants: Array = art.propVariants[kind]
			key = variants[int(hash(id)) % variants.size()]
			if kind == "tree":
				size_on_grid *= .90 + float(hash(id+127)%21)*.01
				if key == "tree_blossom" and id % 4 != 0:
					key = variants[1]
				var leaf_state: String = entity.get("state", "")
				if leaf_state == "dormant" or (leaf_state == "browsed" and entity.get("food", 1) == 0):
					key += "_dormant"
				elif leaf_state == "browsed" or (snapshot.get("layers", {}).has("forage") and entity.get("food", 5) < 5):
					key += "_browsed"
				offset += Vector2(sin(id * 1.7), cos(id * 2.1)) * .17
				animation_phase = int((at.x * .13 + at.y * .07) * 8)
				# One root may have several visible crowns. Clearings keep a smaller silhouette.
				var grove := sin(at.x*.54 + sin(at.y*.47)) + cos(at.y*.64 - at.x*.22)
				if grove > -.12:
					crown_count = 2 if grove > .68 else 1
				size_on_grid *= lerpf(.72, 1.09, smoothstep(-1.2,.7,grove))
			else:
				houses.append({"cell":Vector2i(at),"center":at+offset,"size":size_on_grid})
		else:
			if kind in ["cultivator","mortal"] and entity.get("tribe") != "yao" and not flying.has(id):
				from_door = doors.has(Vector2i(start)) and not previously_flying.has(id)
				to_door = doors.has(Vector2i(at))
				if from_door or to_door:
					indoor.append([Vector2i(start),Vector2i(at),from_door,to_door])
			offset += Vector2(id % 3 - 1, int(id / 3.) % 3 - 1) * Vector2(.16,.10)
			var looks: Array = art.get("actorVariants",{}).get(kind,[])
			if not looks.is_empty():
				key = looks[hash(id) % looks.size()]
			var direction: String = DIRECTIONS[actors[id].z]
			var state: String = entity.get("state","idle")
			if state in ["stabilize","ward"]:
				state = "cultivate"
			var clip: String = art.stateClips.get(state,"idle")
			if kind == "cultivator" and state == "cultivate":
				practicing[id] = true
				if not was_practicing.has(id) and sequences.has(key + "_settle_" + direction):
					clip = "settle"
					once = true
			elif state in ["drain", "demonic_drain", "raid"]:
				clip = "attack"
				once = true
			if not sequences.has(key + "_" + clip + "_" + direction):
				clip = "idle"
			if delta != Vector2.ZERO and clip == "idle":
				clip = "walk"
			if kind == "cultivator":
				var flew: bool = previously_flying.has(id)
				var flies: bool = flying.has(id)
				var stage := ""
				if flies:
					stage = "glide" if flew else "rise"
				elif flew and delta == Vector2.ZERO and not from_door and state in ["idle","move","cultivate","work"]:
					stage = "land_seated" if state == "cultivate" else "land"
				if not stage.is_empty():
					var flight := ("sword_" if (id+floori(id/4.))%2 else "float_") + stage
					if sequences.has(key+"_"+flight+"_"+direction):
						clip = flight
						once = stage != "glide"
			key += "_" + direction if clip == "idle" and state == "idle" and delta == Vector2.ZERO else "_" + clip + "_" + direction
		if entity.get("tribe") == "yao":
			key = "yao_lynx" if id%2 else "yao_stag"
			if entity.get("state") in ["cultivate","stabilize","ward"]:
				key += "_seated"
			if actors[id].z == 1:
				key += "_west"
			from_door = false
			to_door = false
			if entity.has("domain"):
				holds.append(entity.domain)
		if from_door and to_door and start == at:
			continue
		if kind == "cultivator":
			var rank: int = ["qi_refining","foundation","golden_core"].find(entity.get("realm",""))
			if rank >= 0:
				signs.append([start+offset,delta,rank,entity.get("stabilization_left",0),
					entity.get("stabilization_total",0),entity.get("storm_gathering",false),from_door,to_door,
					entity.get("cloud_qi",0),entity.get("cloud_total",0),entity.get("energy",0),id])
		var faction: String = entity.get("faction","")
		if faction in ["righteous", "demonic"] and kind in ["sect","cultivator"]:
			flags.append([start+offset,delta, size_on_grid, int(faction=="demonic"), from_door,to_door,kind=="sect"])
		var clip_data: Array = sequences[key]
		# Side crowns share the root's leaf state and precede the trunk in the same batch.
		for crown in crown_count:
			var flank := 1. if (id % 2 == crown) else -1.
			var slot := count * 12
			buffer[slot] = 1.
			buffer[slot+3] = at.x + offset.x + flank * (.71 if crown == 0 else .55)
			buffer[slot+5] = 1.
			buffer[slot+7] = at.y + offset.y - (.22 if crown == 0 else .36)
			buffer[slot+8] = clip_data[0]
			buffer[slot+9] = int(clip_data[2])*32 + int(clip_data[1])
			buffer[slot+10] = 4.
			buffer[slot+11] = animation_phase + size_on_grid*(.63 if crown == 0 else .47)/8.
			count += 1
		if actors.has(id):
			slots[id] = [count,int(clip_data[0])]
		var visibility := int(from_door) + 2 * int(to_door) + 4 * int(entity.get("state") == "damaged")
		if kind == "predator" and strikes.has(id):
			visibility += 8
		elif kind == "herbivore" and wounds.has(id):
			visibility += 16
		var base := count * 12
		buffer[base] = 1.
		buffer[base+3] = start.x + offset.x
		buffer[base+5] = 1.
		buffer[base+7] = start.y + offset.y
		buffer[base+8] = clip_data[0]
		buffer[base+9] = (31 if once else int(clip_data[2])) * 32 + int(clip_data[1])
		buffer[base+10] = int(delta.x+1) + 3*int(delta.y+1) + 9*visibility
		buffer[base+11] = animation_phase + size_on_grid/8.
		count += 1
	return {"slots":slots,"buffer":buffer,"count":count,"houses":houses,"indoor":indoor,"flags":flags,"realm_signs":signs,"domains":holds,
		"population":population,"positions":positions,"entrances":doors,"practicing":practicing}


func install(data: Dictionary) -> void:
	actor_slots = data.slots
	buildings = data.houses
	residents = data.indoor
	markers = data.flags
	realm_signs = data.get("realm_signs",[])
	domains = data.get("domains",[])
	var buffer: PackedFloat32Array = data.buffer
	var capacity := floori(buffer.size()/12.)
	if multimesh.instance_count != capacity:
		multimesh.visible_instance_count = -1
		multimesh.instance_count = capacity
	multimesh.visible_instance_count = data.count
	if capacity:
		multimesh.buffer = buffer


func place(origin: Vector2, cell: float, area: Rect2) -> void:
	position = origin
	scale = Vector2.ONE * cell
	palette.set_shader_parameter("clip_box",Vector4(area.position.x,area.position.y,area.end.x,area.end.y))


func animate(fraction: float, seconds: float) -> void:
	palette.set_shader_parameter("phase",fraction)
	palette.set_shader_parameter("seconds",seconds)
