extends MultiMeshInstance2D

const DIRECTIONS = ["south", "west", "east", "north"]
var actor_slots: Dictionary
var previous_actor_slots: Dictionary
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
	multimesh.use_colors = true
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


# Foot positions are visual only. Use the same assignment for seeking and live ticks.
static func crowd_offsets(frame: Dictionary) -> Dictionary:
	var groups := {}
	var doors := {}
	var flyers: Dictionary = frame.get("flying", {})
	for e in frame.get("entities", []):
		if e.kind in ["sect", "village"] and e.get("state") != "construction":
			doors[Vector2i(e.x,e.y)] = true
	for e in frame.get("entities", []):
		if e.kind not in ["herbivore","predator","mortal","cultivator"]:
			continue
		var cell := Vector2i(e.x,e.y)
		var id := int(e.id)
		if doors.has(cell) and e.kind in ["mortal","cultivator"] and e.get("tribe") != "yao" and not flyers.has(id):
			continue
		if not groups.has(cell):
			groups[cell] = []
		groups[cell].append(id)
	var offsets := {}
	for cell: Vector2i in groups:
		var members: Array = groups[cell]
		if members.size() < 2:
			continue
		members.sort()
		var n := members.size()
		var angle := float(posmod(cell.x * 7 + cell.y * 11, 5) - 2) * .14
		for i in n:
			# Fill the perimeter first; an extra central place keeps a larger herd legible.
			var perimeter := n if n < 5 else n - 1
			var theta := angle + TAU * i / perimeter
			var foot := Vector2(.49*cos(theta), .43*sin(theta)) if i < perimeter else Vector2.ZERO
			offsets[members[i]] = foot.snapped(Vector2.ONE/16.)
	# Draw walkers half a step behind their cell. Two consecutive perpendicular
	# steps now meet along a diagonal, with the same foot position on both frames.
	for cell: Vector2i in groups:
		for id in groups[cell]:
			var step: Vector2i = frame.get("steps", {}).get(id, Vector2i.ZERO)
			if step != Vector2i.ZERO:
				var foot: Vector2 = offsets.get(id, Vector2.ZERO)
				offsets[id] = (foot - Vector2(step) * .5).clamp(-Vector2.ONE*.5,Vector2.ONE*.5)
	return offsets


static func tree_offset(id: int, relief: bool) -> Vector2:
	if relief:
		return Vector2(.5 if id % 2 else -.5,0.)
	return Vector2(sin(id*1.7),cos(id*2.1))*.17


static func _leaf_suffix(tree: Dictionary, frame: Dictionary) -> String:
	var state: String = tree.get("state","")
	var leaves := float(tree.get("leaf_fraction",1.))
	if leaves < .08:
		return "_dormant"
	if state in ["withered","dormant","scorched"] or (state == "browsed" and tree.get("food",1) == 0):
		return "_dormant"
	if state == "wilting":
		return "_wilting"
	var winter_bamboo: bool = tree.get("tree_variant",-1) == 3 and frame.get("weather",{}).get("season","") == "winter"
	if winter_bamboo or leaves < .58 or state == "browsed" or (frame.get("layers",{}).has("forage") and tree.get("food",5) < 5):
		return "_browsed"
	return ""


# Data-only routine: live states can be prepared on the decoder thread.
static func prepare(snapshot: Dictionary, previous_frame: Dictionary, files: Dictionary,
		sizes: Dictionary, art: Dictionary, sequences: Dictionary) -> Dictionary:
	var previous_leaves := {}
	for tree in previous_frame.get("entities",[]):
		if tree.kind == "tree":
			previous_leaves[int(tree.id)] = _leaf_suffix(tree,previous_frame)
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
	var offsets := crowd_offsets(snapshot)
	var stroke: Dictionary = snapshot.get("water_stroke",{})
	var flooded: Array = stroke.get("trees",[])
	var falling: Array = snapshot.get("falling_trees",[])
	if not flooded.is_empty() or not falling.is_empty():
		scenery.append_array(falling)
		scenery.append_array(flooded)
		scenery.sort_custom(func(a,b): return a.y < b.y if a.y != b.y else a.id < b.id)
	var old_offsets: Dictionary = previous_frame.graphics.crowd_offsets if previous_frame.has("graphics") and previous_frame.graphics.has("crowd_offsets") else crowd_offsets(previous_frame)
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
	# Projectiles touch at the end of their travel tick. Carry the flinch into
	# the following interpolation interval, including after a random-access seek.
	var flinches := {}
	var slips := {}
	var incoming_blades := {}
	for frame in [previous_frame,snapshot]:
		var current: bool = is_same(frame,snapshot)
		var bolts := {}
		var next_blades := {}
		for event in frame.get("events",[]):
			var caster := int(event.get("id",-1))
			match event.type:
				"blade_windup":
					next_blades[caster] = Vector2(event.x,event.y)
				"bullet_travel":
					bolts[caster] = Vector2(event.x,event.y)
				"volley_impact","blade_impact":
					var contact := Vector2(event.x,event.y)
					var sources := bolts if event.type == "volley_impact" else incoming_blades
					var source: Vector2 = sources.get(caster,previous.get(caster,contact))
					var axis := source.direction_to(contact)
					if axis == Vector2.ZERO:
						axis = Vector2.RIGHT if caster%2 else Vector2.LEFT
					if event.get("hit",false) and int(event.get("damage",0)) > 0:
						var victim := int(event.get("victim_id",event.target_id))
						var moved: bool = frame.get("steps",{}).has(victim)
						var deferred: bool = event.type == "volley_impact" or moved
						if current != deferred:
							flinches[victim] = axis
					elif current and not event.has("blocked_by"):
						var target := int(event.target_id)
						if previous.get(target) == contact and positions.has(target) and positions[target] != contact:
							var movement: Vector2 = positions[target]-contact
							var flank := axis.orthogonal()
							var dot := flank.dot(movement)
							slips[target] = flank if dot > 0. or (dot == 0. and target%2) else -flank
		incoming_blades = next_blades
	var strikes := {}
	var wounds := {}
	var combat_actions := {}
	var ready_poses := {}
	var footwork := {}
	var backing := {}
	var jobs := {}
	var road_turns := {}
	for event in snapshot.get("events", []):
		var worker := int(event.get("builder_id", event.get("id", -1)))
		if event.type == "road_walk" and event.cells.size() == 2:
			road_turns[worker] = Vector2(event.cells[0][0],event.cells[0][1])
		if event.type == "formation_step":
			footwork[worker] = true
			if event.get("maneuver","") in ["retreat","recover"]:
				backing[worker] = Vector2(event.threat_x,event.threat_y)
			if event.get("dodge",false) and not slips.has(worker):
				var escape := Vector2(event.x-event.from_x,event.y-event.from_y)
				if escape != Vector2.ZERO:
					slips[worker] = escape.normalized()
		if event.type in ["blade_windup","qi_volley"]:
			var dx := int(event.aim_x) - int(event.x)
			var dy := int(event.aim_y) - int(event.y)
			var v := ("north" if dy < 0 else "south") if absi(dy)*2 >= maxi(1,absi(dx)) else ""
			var h := ("west" if dx < 0 else "east") if absi(dx)*2 >= maxi(1,absi(dy)) else ""
			combat_actions[worker] = ["sword_cut" if event.type == "blade_windup" else "palm_cast",v+h if v+h != "" else "south"]
		if int(event.get("amount", 0)) > 0:
			match event.type:
				"resource_harvest":
					if event.has("tree_id"):
						jobs[worker] = "chop"
					elif event.get("from_mine", false):
						jobs[worker] = "mine"
					elif event.get("item") == "food":
						jobs[worker] = "gather"
					else:
						jobs[worker] = "lift_" + str(event.get("item"))
				"warehouse_transfer": jobs[worker] = "lift_" + str(event.item)
				"resource_delivery": jobs[worker] = "unload_" + str(event.item)
				"eat_field": jobs[worker] = "field_meal"
				"harvest_food": jobs[worker] = "gather"
				"granary_meal": jobs[worker] = "meal"
				"forage_meal": jobs[worker] = "field_meal"
				"deposit_food": jobs[worker] = "unload_food"
		if event.has("builder_id") and event.type in ["village_found","sect_found","village_rebuild","sect_rebuild"]:
			jobs[worker] = "hammer"
		if event.type == "attack" and event.has("attacker_id"):
			var hunter := int(event.attacker_id)
			var prey := int(event.get("target_id",-1))
			var axis := Vector2.ZERO
			if event.has("attacker_x"):
				axis = Vector2(event.attacker_x,event.attacker_y).direction_to(Vector2(event.target_x,event.target_y))
			elif previous.has(hunter) and previous.has(prey):
				axis = previous[hunter].direction_to(previous[prey])
				if axis == Vector2.ZERO and positions.has(prey):
					axis = previous[hunter].direction_to(positions[prey])
			strikes[hunter] = axis
			if int(event.get("damage", 0)) > 0:
				wounds[prey] = axis
			if int(event.get("counter_damage", 0)) > 0:
				wounds[hunter] = -axis
	var actors: Dictionary = snapshot.actors
	var houses: Array = []
	var indoor: Array = []
	var flags: Array = []
	var signs: Array = []
	var holds: Array = []
	var buffer := PackedFloat32Array()
	# Keep capacity in slabs so normal birth/death does not recreate a GPU buffer each update.
	var remains: Array = snapshot.get("remains", [])
	var tossed := {}
	for event in snapshot.get("events",[]):
		if event.type == "storm_toss":
			tossed[int(event.id)] = Vector2(event.from_x,event.from_y)
	var fall_age_by_cell := {}
	for tree in falling:
		fall_age_by_cell[Vector2i(tree.x,tree.y)] = snapshot.tick-tree.fell_at
	var capacity := ceili((ordered.size() + 3*(flooded.size()+falling.size()) + remains.size() + 2 * int(population.get("tree", 0)))/256.) * 256
	buffer.resize(16 * capacity)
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
		var base := count * 16
		var id := int(item.id)
		if not stroke.is_empty() and stroke.debris_front.has(id):
			buffer[base+8] = stroke.debris_front[id]
			buffer[base+9] = 1.
			buffer[base+11] = .25
		elif source == "tree" and fall_age_by_cell.get(Vector2i(item.x,item.y),-1) == int(item.get("age",-2)):
			buffer[base+9] = float(item.age)
			buffer[base+11] = .12
		buffer[base] = 1.
		buffer[base+3] = float(item.x) + .5 + (id % 3 - 1) * .12
		buffer[base+5] = 1.
		buffer[base+7] = float(item.y) + .65 + (int(id / 3.) % 3 - 1) * .08
		buffer[base+12] = sequences[clip][0]
		buffer[base+13] = 1. # One still frame
		buffer[base+14] = 4. # Zero movement, visible outdoors
		if tossed.has(id):
			var displacement := Vector2(item.x,item.y)-Vector2(tossed[id])
			buffer[base+3] -= displacement.x
			buffer[base+7] -= displacement.y
			buffer[base+14] = int(displacement.x+1)+3*int(displacement.y+1)
			buffer[base+11] = .50
		buffer[base+15] = float(sizes[source]) / 8.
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
		if maxf(absf(delta.x), absf(delta.y)) > 1. and not road_turns.has(id):
			start = at
			delta = Vector2.ZERO
		var from_door := false
		var to_door := false
		var step: Vector2i = snapshot.get("steps", {}).get(id, Vector2i.ZERO)
		var old_step: Vector2i = previous_frame.get("steps", {}).get(id, Vector2i.ZERO)
		var heading := step
		if step != Vector2i.ZERO and old_step != Vector2i.ZERO and step.x * old_step.x + step.y * old_step.y == 0 and step.length_squared() == 1 and old_step.length_squared() == 1:
			heading += old_step
		var diagonal := ""
		if heading.x != 0 and heading.y != 0:
			diagonal = ("north" if heading.y < 0 else "south") + ("west" if heading.x < 0 else "east")
		var size_on_grid: float = sizes[kind]
		var offset := Vector2(.5,.62)
		var shift := Vector2.ZERO
		var key: String = files[kind]
		var prior_canopy: Array = []
		var shedding := false
		var fall_row := -1
		var crown_count := 0
		var animation_phase := id % 97
		var once := false
		var labor_pose := 0
		var labor_axis := Vector2.ZERO
		if art.propVariants.has(kind):
			var variants: Array = art.propVariants[kind]
			key = variants[int(hash(id)) % variants.size()]
			if kind == "tree":
				size_on_grid *= .90 + float(hash(id+127)%21)*.01
				if entity.has("tree_variant"):
					key = variants[int(entity.tree_variant)]
				if key == "tree_blossom" and id % 4 != 0:
					key = variants[1]
				var variant_index := variants.find(key)
				var variant := key
				var suffix := _leaf_suffix(entity,snapshot)
				key += suffix
				if previous_leaves.has(id) and previous_leaves[id] != suffix:
					prior_canopy = sequences[variant + str(previous_leaves[id])]
					shedding = suffix == "_dormant" or (suffix == "_wilting" and previous_leaves[id] != "_dormant")
				if entity.has("fell_at"):
					var stage := 3 if key.ends_with("_dormant") else (2 if key.ends_with("_wilting") else (1 if key.ends_with("_browsed") else 0))
					fall_row = variant_index*4 + stage
				offset += tree_offset(id,snapshot.get("has_relief",false))
				animation_phase = int((at.x * .13 + at.y * .07) * 8)
				# One root may have several visible crowns. Clearings keep a smaller silhouette.
				var grove := sin(at.x*.54 + sin(at.y*.47)) + cos(at.y*.64 - at.x*.22)
				if grove > -.12:
					crown_count = 2 if grove > .68 else 1
				size_on_grid *= lerpf(.94, 1.17, smoothstep(-1.2,.7,grove))
			else:
				houses.append({"cell":Vector2i(at),"center":at+offset,"size":size_on_grid})
		else:
			if kind in ["cultivator","mortal"] and entity.get("tribe") != "yao" and not flying.has(id):
				from_door = doors.has(Vector2i(start)) and not previously_flying.has(id)
				to_door = doors.has(Vector2i(at))
				if from_door or to_door:
					indoor.append([Vector2i(start),Vector2i(at),from_door,to_door])
			var end_offset: Vector2 = offsets.get(id, Vector2.ZERO)
			var prior_offset: Vector2 = old_offsets.get(id, Vector2.ZERO) if previous.has(id) and previous[id] == start else end_offset
			offset += prior_offset
			shift = end_offset - prior_offset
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
			if kind == "mortal":
				var job: String = jobs.get(id, "")
				if job.is_empty() and entity.has("cargo_item"):
					job = ("hold_" if delta == Vector2.ZERO else "carry_") + str(entity.cargo_item)
				var facing := "west" if direction == "west" else "east"
				if not job.is_empty() and sequences.has(key + "_" + job + "_" + facing):
					clip = job
					if job in ["chop","mine"] or job.begins_with("unload_"):
						labor_pose = 6 if job in ["chop","mine"] else 7
						labor_axis = Vector2.LEFT if facing == "west" else Vector2.RIGHT
					if job in ["hold_wood","unload_wood"] and old_step != Vector2i.ZERO and step == Vector2i.ZERO:
						labor_pose = 12 if job == "unload_wood" else 10
						labor_axis = Vector2(old_step).normalized()
					direction = facing
					once = not job.begins_with("carry_")
			if not diagonal.is_empty() and sequences.has(key + "_" + clip + "_" + diagonal):
				direction = diagonal
			if backing.has(id):
				var face: Vector2 = backing[id]-at
				direction = ("west" if face.x < 0 else "east") if absf(face.x)>absf(face.y) else ("north" if face.y<0 else "south")
				clip = "walk" if delta != Vector2.ZERO else "idle"
				once = false
			if combat_actions.has(id):
				var action: Array = combat_actions[id]
				if sequences.has(key + "_" + action[0] + "_" + action[1]):
					ready_poses[id] = action
					clip = action[0]
					direction = action[1]
					once = true
			elif not backing.has(id) and state == "guard" and previous_frame.get("graphics",{}).get("ready_poses",{}).has(id):
				var held: Array = previous_frame.graphics.ready_poses[id]
				ready_poses[id] = held
				clip = held[0] + "_ready"
				direction = held[1]
				once = false
			key += "_" + direction if clip == "idle" and state == "idle" and delta == Vector2.ZERO else "_" + clip + "_" + direction
		if entity.get("tribe") == "yao":
			key = "yao_lynx" if id%2 else "yao_stag"
			if entity.get("state") in ["cultivate","stabilize","ward"]:
				key += "_seated"
			if not diagonal.is_empty() and sequences.has(key+"_"+diagonal):
				key += "_"+diagonal
			elif actors[id].z == 1:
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
				signs.append([start+offset,delta+shift,rank,entity.get("stabilization_left",0),
					entity.get("stabilization_total",0),entity.get("storm_gathering",false),from_door,to_door,
					entity.get("cloud_qi",0),entity.get("cloud_total",0),entity.get("energy",0),id])
		var faction: String = entity.get("faction","")
		if faction in ["righteous", "demonic"] and kind in ["sect","cultivator"]:
			flags.append([start+offset,delta+shift, size_on_grid, int(faction=="demonic"), from_door,to_door,kind=="sect"])
		var clip_data: Array = sequences[key]
		# Side crowns share the root's leaf state and precede the trunk in the same batch.
		var first_slot := count
		for crown in crown_count:
			var flank := 1. if (id % 2 == crown) else -1.
			var slot := count * 16
			buffer[slot] = 1.
			buffer[slot+3] = at.x + offset.x + flank * (.85 if crown == 0 else .64)
			buffer[slot+5] = 1.
			buffer[slot+7] = at.y + offset.y - (.22 if crown == 0 else .36)
			buffer[slot+12] = clip_data[0]
			buffer[slot+13] = int(clip_data[2])*32 + int(clip_data[1])
			buffer[slot+14] = 4. + 9.*8.*(14. if key.begins_with("tree_bamboo") else 13.)
			buffer[slot+15] = animation_phase + size_on_grid*(.63 if crown == 0 else .47)/8.
			count += 1
		if actors.has(id):
			slots[id] = [count,int(clip_data[0]),start+offset,delta+shift,int(clip_data[1]),31 if once else int(clip_data[2])]
		var visibility := int(from_door) + 2 * int(to_door) + 4 * int(entity.get("state") == "damaged")
		var reaction_axis := Vector2.ZERO
		if kind == "tree" and snapshot.get("has_relief",false):
			visibility += 72 if key.begins_with("tree_bamboo") else 64
		elif kind == "tree":
			visibility += 112 if key.begins_with("tree_bamboo") else 104
		elif kind == "cultivator" and flinches.has(id):
			visibility += 32
			reaction_axis = flinches[id]
		elif kind == "cultivator" and slips.has(id):
			visibility += 40
			reaction_axis = slips[id]
		elif kind == "predator" and strikes.has(id):
			visibility += 8
			reaction_axis = strikes[id]
		elif wounds.has(id):
			visibility += 16
			reaction_axis = wounds[id]
		elif kind in ["herbivore","predator"] and step != Vector2i.ZERO and old_step != Vector2i.ZERO and step != old_step:
			visibility += 88
			reaction_axis = Vector2(old_step-step).normalized()
		elif labor_pose:
			visibility += labor_pose * 8
			reaction_axis = labor_axis
		elif footwork.has(id):
			visibility += 24
		var base := count * 16
		buffer[base] = 1.
		buffer[base+3] = start.x + offset.x
		buffer[base+5] = 1.
		buffer[base+7] = start.y + offset.y
		buffer[base+12] = clip_data[0]
		buffer[base+13] = (31 if once else int(clip_data[2])) * 32 + int(clip_data[1])
		# RGB is an independent per-instance channel. Keep travel out of the pose bits.
		if shift != Vector2.ZERO:
			buffer[base+8] = .5 + shift.x * .5
			buffer[base+9] = .5 + shift.y * .5
			buffer[base+11] = 1.
		if reaction_axis == Vector2.ZERO and (strikes.has(id) or wounds.has(id)):
			buffer[base+10] = 1.
		elif reaction_axis != Vector2.ZERO:
			buffer[base+10] = float(posmod(roundi(reaction_axis.angle()/(PI/4.)),8))/8.
		buffer[base+14] = int(delta.x+1) + 3*int(delta.y+1) + 9*visibility
		if road_turns.has(id):
			var first: Vector2 = road_turns[id] - start
			var last: Vector2 = at - road_turns[id]
			# Keep both legs representable on half-precision instance buffers.
			buffer[base+14] = int(first.x+1)+3*int(first.y+1)+9*visibility
			buffer[base+8] = .5 + shift.x*.5
			buffer[base+9] = .5 + shift.y*.5
			buffer[base+11] = .58 + .035*(int(last.x+1)+3*int(last.y+1))
		buffer[base+15] = animation_phase + size_on_grid/8.
		count += 1
		if fall_row >= 0:
			for slot in range(first_slot,count):
				buffer[16*slot+8] = fall_row/32.0
				buffer[16*slot+9] = float(snapshot.tick-entity.fell_at)
				buffer[16*slot+11] = .42
		elif not stroke.is_empty() and stroke.tree_front.has(id):
			for slot in range(first_slot,count):
				buffer[16*slot+8] = stroke.tree_front[id]
				buffer[16*slot+11] = .25
		elif not prior_canopy.is_empty():
			var address := int(prior_canopy[0])
			for slot in range(first_slot,count):
				buffer[16*slot+8] = (address % 256)/255.0
				buffer[16*slot+9] = (address >> 8)/255.0
				buffer[16*slot+10] = int(prior_canopy[1])/255.0
				buffer[16*slot+11] = .065 if shedding else .05
		if kind == "tree" and snapshot.get("tree_births",{}).has(id):
			var age := int(snapshot.tick)-int(snapshot.tree_births[id])
			for slot in range(first_slot,count):
				# Preserve the atlas address and age independently of drought or flood.
				var rate := (80 if slot < count-1 else 32) + age
				if slot == count-1 and snapshot.get("seed_flights",{}).has(id):
					rate = 72 + age
				buffer[16*slot+13] = rate*32 + int(clip_data[1])
	return {"ready_poses":ready_poses,"slots":slots,"prior_positions":previous,"prior_offsets":old_offsets,"buffer":buffer,"count":count,"houses":houses,"indoor":indoor,"flags":flags,"realm_signs":signs,"domains":holds,
		"population":population,"positions":positions,"entrances":doors,"practicing":practicing,"crowd_offsets":offsets}


func install(data: Dictionary) -> void:
	previous_actor_slots = actor_slots
	actor_slots = data.slots
	buildings = data.houses
	residents = data.indoor
	markers = data.flags
	realm_signs = data.get("realm_signs",[])
	domains = data.get("domains",[])
	var buffer: PackedFloat32Array = data.buffer
	var capacity := floori(buffer.size()/16.)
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
