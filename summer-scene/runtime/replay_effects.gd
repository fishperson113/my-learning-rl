extends Node2D

const EVENT_POWERS = {"tribulation_strike": "tribulation", "trial_bolt": "tribulation", "trial_counter": "guide_entity", "breakthrough_trial": "tribulation", "village_support": "support_village",
	"heaven_create": "create_species", "entity_guided": "guide_entity",
	"blueprint_update": "modify_blueprint"}
const REGION_POWERS = ["change_terrain"]
const ASSET_ROOT = "res://assets/art/"

const HEAVEN_WINDUP := 0.84

var pose_clips: Dictionary
var entity_sheet: Texture2D
var aura_sheet: Texture2D
var weather_sheet: Texture2D
var goods_sheet: Texture2D
var assets: Dictionary
var textures: Dictionary
var active: Array[Dictionary] = []
var gathers: Array = []
var leaf_bites: Array = []
var gather_start := 0.0
var show_contact_labels := false
var show_gathering := true
var time := 0.0
var to_pixel: Callable
var map_view := Rect2()
var hud_cover := Rect2()
var size_on_map := 32.0


func configure(data: Dictionary, clips: Dictionary = {}) -> void:
	pose_clips = clips
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	assets = data
	entity_sheet = load(ASSET_ROOT + "world_entity_atlas.png")
	goods_sheet = load(ASSET_ROOT + "settlement_goods.png")
	var aura_path := ASSET_ROOT+"realm_aura.png"
	aura_sheet = load(aura_path) if ResourceLoader.exists(aura_path) else ImageTexture.create_from_image(Image.load_from_file(aura_path))
	var path_weather := ASSET_ROOT+"trial_weather.png"
	weather_sheet = load(path_weather) if ResourceLoader.exists(path_weather) else ImageTexture.create_from_image(Image.load_from_file(path_weather))
	for bank in ["powers", "ecologyVfx", "civicVfx"]:
		var path: String = ASSET_ROOT + assets[bank].file
		if ResourceLoader.exists(path):
			textures[bank] = load(path)
		else:
			textures[bank] = ImageTexture.create_from_image(Image.load_from_file(path))


func clear() -> void:
	active.clear()
	leaf_bites.clear()
	gathers.clear()
	queue_redraw()


func enter_tick(snapshot: Dictionary, previous: Dictionary, tick_time: float, tick_duration: float = .5) -> void:
	leaf_bites.clear()
	gathers.clear()
	gather_start = tick_time
	var positions: Dictionary = snapshot.get("graphics", {}).get("positions", {})
	var previous_positions: Dictionary = previous.get("graphics", {}).get("positions", {})
	# File replays can arrive without the live decoder's cached positions.
	if not snapshot.has("graphics"):
		for actor in snapshot.get("entities",[]):
			positions[int(actor.id)] = Vector2(actor.x,actor.y)
	if not previous.has("graphics"):
		for actor in previous.get("entities",[]):
			previous_positions[int(actor.id)] = Vector2(actor.x,actor.y)
	# Several workers can unload the same commodity onto the same tile in a tick.
	var work_cues := {}
	var releases := {}
	var already_alarmed := {}
	var approaches := {}
	for prior in previous.get("events",[]):
		if prior.type == "battle_alarm":
			already_alarmed[int(prior.id)] = true
		if prior.type == "blade_windup":
			approaches[[int(prior.id), "blade_impact"]] = Vector2(prior.x,prior.y)
		if prior.type == "qi_volley":
			releases[int(prior.id)] = Vector2(prior.x,prior.y)
	for event in snapshot.events:
		var key: String = event.type
		if key == "resource_harvest" and event.get("from_pile",false) and int(event.amount) > 0:
			key = "cargo_recovered"
		if key in ["cargo_dropped","cargo_recovered","canopy_scorched","follow_howl"]:
			var point := Vector2(event.x,event.y)
			var source := Vector2(event.get("sound_x",event.x),event.get("sound_y",event.y))
			var delay := HEAVEN_WINDUP if key == "canopy_scorched" and snapshot.action.get("type") == "tribulation" else 0.
			active.append({"reaction":key,"point":point,"source":source,"start":tick_time+delay,
				"frames":[0],"fps":1./maxf(.48,tick_duration),"amount":event.get("lost_food",event.get("amount",1)),
				"item":event.get("item","")})
			continue
		if key == "battle_alarm" and already_alarmed.has(int(event.id)):
			continue
		if key == "qi_volley" and event.get("ballistic",false):
			key = "palm_release"
		if key in ["palm_release","qi_volley","bullet_travel","blade_windup","blade_impact","volley_impact","battle_alarm"]:
			var origin := Vector2(event.x, event.y)
			var dest := Vector2(event.get("aim_x",event.x), event.get("aim_y",event.y))
			if key == "bullet_travel":
				approaches[[int(event.id), "volley_impact"]] = origin
			if key in ["volley_impact","blade_impact"]:
				var source: Vector2 = approaches.get([int(event.id),key],previous_positions.get(int(event.id),origin))
				var axis := source.direction_to(origin)
				if axis == Vector2.ZERO:
					axis = Vector2.RIGHT if int(event.id)%2 else Vector2.LEFT
				var damage := int(event.get("damage",0))
				var hit := bool(event.get("hit",false)) and damage > 0
				var target_id := int(event.target_id)
				var evaded: bool = (not hit and not event.has("blocked_by") and previous_positions.get(target_id) == origin
					and positions.has(target_id) and positions[target_id] != origin)
				var arrival := 1. if key == "volley_impact" else .02
				if hit and key == "blade_impact":
					var victim: int = int(event.get("victim_id",event.target_id))
					if previous_positions.get(victim,origin) != origin:
						arrival = 1.
				active.append({"duel":key,"point":origin,"destination":origin,"axis":axis,
					"start":tick_time+arrival*tick_duration,"hit":hit,"damage":damage,
					"evaded":evaded,"frames":[0],"fps":1./(tick_duration*(1.12 if hit else .80))})
				continue
			if key == "bullet_travel" and releases.get(int(event.id)) == origin:
				origin += origin.direction_to(dest)*.78
			if key == "battle_alarm":
				origin = Vector2(event.from_x,event.from_y)
			active.append({"duel":key,"point":origin,"destination":dest,"start":tick_time,
				"amount":event.get("amount",0),"hit":event.get("hit",false),
				"dark":event.get("faction","") == "demonic","frames":[0],
				"fps":1./((1.72 if key=="qi_volley" else 1.)*tick_duration)})
			continue
		var cue := ""
		match key:
			"resource_harvest":
				if event.has("tree_id"):
					cue = "fell_timber"
				elif event.get("from_mine", false):
					cue = "quarry_stone"
			"resource_delivery":
				if event.get("item") in ["wood", "stone", "food"]:
					cue = "deliver_" + str(event.item)
			"eat_field":
				cue = "eat_field"
			"village_found", "sect_found":
				if event.has("builder_id"):
					cue = "finish_foundation"
		if not cue.is_empty() and event.has("x") and event.has("y"):
			var amount := int(event.get("amount", event.get("wood", 0) + event.get("stone", 0)))
			if amount > 0:
				var address := Vector3i(event.x, event.y, int(assets.civicVfx.effects[cue].frames[0]))
				if not work_cues.has(address):
					work_cues[address] = {"cue": cue, "amount": 0}
				work_cues[address].amount += amount
			if cue != "finish_foundation":
				continue
		if key == "breakthrough_trial" and event.has("waves_faced"):
			continue # The final bolt already has its own strike visual.
		if key == "attack":
			for strike in event.get("qi_strikes",[]):
				var rank := ["qi_refining","foundation","golden_core"].find(strike.realm)
				active.append({"aura_row":3+rank if rank >= 0 else 6,"start":tick_time,
					"point":Vector2(strike.x,strike.y),"amount":strike.amount,"fps":18,"frames":range(8)})
			if event.has("counter_damage"):
				var source := Vector2(event.attacker_x,event.attacker_y)
				var target := Vector2(event.target_x,event.target_y)
				var axis := source.direction_to(target)
				if axis == Vector2.ZERO:
					axis = Vector2.RIGHT if int(event.attacker_id)%2 else Vector2.LEFT
				_contact_loss(target,axis,int(event.damage),tick_time,tick_duration)
				_contact_loss(source,-axis,int(event.counter_damage),tick_time,tick_duration)
				continue
		if key == "leaf_bite":
			leaf_bites.append(event)
			continue
		if key in ["qi_gather","trial_draw"] and event.has("sources"):
			gathers.append(event)
			continue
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
			if key in ["awaken", "breakthrough"]:
				active.back()["realm_flare"] = key
				active.back()["turn"] = 1 if int(event.get("id", 0)) % 2 == 0 else -1
			if key == "trial_bolt":
				active.back()["wave"] = int(event.wave)
				active.back()["blocked"] = bool(event.blocked)
				active.back()["caster"] = int(event.id)
				active.back()["charge"] = int(event.bolt)
				if not event.blocked or int(event.wave) == int(event.waves):
					for actor in previous.get("entities",[]):
						if int(actor.id) == int(event.id):
							var rank := 2 if actor.get("realm") == "golden_core" else 1
							active.back()["cloud_variant"] = (int(event.id)+rank)%4
							active.back()["cloud_qi"] = int(actor.get("cloud_qi",event.bolt))
							break
			elif key == "tribulation_strike":
				var strike := active.back() as Dictionary
				var id := int(event.target_id)
				var rank := 1
				for actor in previous.get("entities",[]):
					if int(actor.id) == id:
						rank = 2 if actor.get("realm") == "golden_core" else 1
						break
				var slot: Array = previous.get("graphics",{}).get("slots",{}).get(id,[])
				if not slot.is_empty():
					strike["last_pose"] = int(slot[1])
				elif not pose_clips.is_empty():
					var variants: Array = assets.actorVariants.cultivator
					var pose_key := str(variants[hash(id) % variants.size()]) + "_idle_south"
					for entity in previous.entities:
						if int(entity.id) == id and entity.get("tribe","") == "yao":
							pose_key = "yao_lynx" if id%2 else "yao_stag"
							break
					if pose_clips.has(pose_key):
						strike["last_pose"] = int(pose_clips[pose_key][0])
				strike.merge({"wave":1,"blocked":false,"caster":id,"charge":int(event.get("charge",40)),
					"cloud_qi":int(event.get("charge",40)),"cloud_variant":(id+rank)%4,
					"windup":HEAVEN_WINDUP})
			elif key == "trial_counter":
				active.back()["counter"] = true
	for address: Vector3i in work_cues:
		var work: Dictionary = work_cues[address]
		var contact := .55 if work.cue in ["fell_timber", "quarry_stone", "eat_field"] else 0.
		_spawn("civicVfx", work.cue, Vector2(address.x, address.y), tick_time + contact * tick_duration)
		if work.cue in ["fell_timber","quarry_stone"]:
			active.back()["chips"] = work.cue
		active.back()["work_scale"] = clampf(.82 + .09 * sqrt(float(work.amount)), .92, 1.25)
	var action: Dictionary = snapshot.action
	var region: Variant = action.get("region")
	if action.get("type") in REGION_POWERS and not snapshot.get("water_stroke",{}).has("brush") and action.get("target") != "water" and region is Array and region.size() == 4:
		var center := Vector2(region[0], region[1]) + (Vector2(region[2], region[3]) - Vector2.ONE) * 0.5
		_spawn("powers", action.type, center, tick_time)


func present(seconds: float) -> void:
	time = seconds
	for i in range(active.size() - 1, -1, -1):
		var item: Dictionary = active[i]
		var lifetime := float(item.frames.size()) / float(item.fps)
		if item.has("wave"):
			lifetime = float(item.get("windup",0.))+.48+float(int(item.caster)%3)*.035
			if not item.blocked:
				lifetime += 1.8
		if time - float(item.start) >= lifetime:
			active.remove_at(i)
	queue_redraw()


func _spawn(bank: String, effect: String, point: Vector2, tick_time: float, destination := Vector2.INF) -> void:
	var entry: Dictionary = assets[bank].effects[effect]
	active.append({"bank": bank, "point": point, "start": tick_time,
		"destination": point if destination == Vector2.INF else destination,
		"frames": entry.frames, "fps": entry.fps})


func _draw() -> void:
	if show_gathering:
		_draw_gathering()
		_draw_leaf_bites()
	for item in active:
		if item.has("duel"):
			_draw_skirmish(item)
			continue
		if item.has("wave"):
			_draw_trial_bolt(item,to_pixel.call(item.point))
			continue
		if time < float(item.start):
			continue
		if item.has("reaction"):
			_draw_world_reaction(item)
			continue
		var index := int(maxf(0.0, time - float(item.start)) * float(item.fps))
		if index >= item.frames.size():
			continue
		if item.has("aura_row"):
			var extent := size_on_map*(1.05+minf(.95,sqrt(float(item.amount))*.20))
			var center: Vector2 = to_pixel.call(item.point)
			var pulse := Rect2((center-Vector2(0,size_on_map*.32)-Vector2.ONE*extent*.5).round(),Vector2.ONE*extent)
			if map_view.encloses(pulse) and not hud_cover.intersects(pulse):
				draw_texture_rect_region(aura_sheet,pulse,Rect2(index*48,int(item.aura_row)*48,48,48))
			continue
		var columns := int(assets[item.bank].columns)
		var frame := int(item.frames[index])
		var region := Rect2(frame % columns * 64, floori(float(frame) / columns) * 64, 64, 64)
		var progress := clampf((time - float(item.start)) * float(item.fps) / maxf(1, item.frames.size() - 1), 0, 1)
		var origin: Vector2 = item.point
		var point: Vector2 = to_pixel.call(origin.lerp(item.destination, progress))
		if item.has("realm_flare") and show_gathering:
			_draw_realm_flare(point, progress, item.realm_flare == "breakthrough", item.turn)
		if item.has("counter"):
			var u := clampf((time-float(item.start))/.32,0.,1.)
			var tip := point-Vector2(0,lerpf(.28,1.62,u))*size_on_map
			if u < 1. and map_view.encloses(Rect2(tip-Vector2(3,3),Vector2(6,size_on_map*.23+6))) and not hud_cover.has_point(tip):
				draw_line(tip,tip+Vector2(0,size_on_map*.23),Color(.5,.94,.88),2.)
				draw_circle(tip,2.5,Color("#fff2b4"))
			continue
		if item.has("work_scale") and not show_gathering:
			continue
		var extent := size_on_map * float(item.get("work_scale", 1.0))
		# Stage atlas effects around their ground contact. Keep projectile travel and hit timing intact.
		var crest := sin(PI * smoothstep(0., .65, progress))
		extent *= .88 + .12 * smoothstep(0., .22, progress) + .16 * crest
		point.y -= size_on_map * .085 * crest
		if item.has("chips"):
			var wood: bool = item.chips == "fell_timber"
			var impact := point - Vector2(0.,extent*.22)
			for j in 4:
				var flight := clampf((progress-.16-j*.025)*(1.55+j*.12),0.,1.)
				var side := -1. if j%2 == 0 else 1.
				var chip := impact + extent*Vector2(side*flight*(.20+.08*j),.32*flight-(.25+.04*j)*sin(PI*flight))
				var tail := chip+Vector2(side*(3. if wood else 1.),-1.)
				if flight > 0. and flight < 1. and map_view.grow(-4.).has_point(chip) and not hud_cover.grow(4.).has_point(chip):
					draw_line(chip.round(),tail.round(),Color("#e7bd74") if wood else Color("#c8c9bd"),2.)
		var box := Rect2((point - Vector2(0.5, 0.8125) * extent).round(), Vector2.ONE * extent)
		var clipped := box.intersection(map_view)
		if clipped.has_area() and not clipped.intersects(hud_cover):
			var ratio := 64.0 / extent
			region = Rect2(region.position + (clipped.position - box.position) * ratio, clipped.size * ratio)
			draw_texture_rect_region(textures[item.bank], clipped, region)


func _draw_world_reaction(item: Dictionary) -> void:
	var u := clampf((time-float(item.start))*float(item.fps),0.,1.)
	var p: Vector2 = to_pixel.call(item.source)
	var cell := size_on_map / 1.55
	if not map_view.encloses(Rect2(p-Vector2.ONE*cell,Vector2.ONE*cell*2.)) or hud_cover.has_point(p):
		return
	match item.reaction:
		"cargo_dropped","cargo_recovered":
			var index := ["wood","stone","food"].find(item.item)
			if index >= 0:
				if item.reaction == "cargo_recovered":
					u = 1.-u
				var side := cell*.64
				var center := p+Vector2(-.28*(1.-u),-.5*(1.-u)-.30*absf(sin(PI*u*1.8))*(1.-u))*cell
				draw_texture_rect_region(goods_sheet,Rect2((center-Vector2.ONE*side*.5).round(),Vector2.ONE*side),Rect2(index*16,0,16,16))
		"canopy_scorched":
			for i in mini(9,int(item.amount)):
				var angle := i*2.4
				var offset := Vector2(cos(angle)*(.08+.55*u),-.68+.17*sin(angle)-.22*sin(PI*u)+.74*u*u)*cell
				var tint := Color("#efae56").lerp(Color("#594737"),u)
				tint.a = 1.-u*.65
				draw_rect(Rect2((p+offset).round(),Vector2(3,2)),tint)
		"follow_howl":
			var target: Vector2 = to_pixel.call(item.point)
			var bearing := p.direction_to(target).angle()
			for i in 2:
				var t := fmod(u+i*.5,1.)
				draw_arc(p+Vector2.UP*cell*.4,cell*(.16+t*.65),bearing-.7,bearing+.7,7,Color(.88,.92,.78,1.-t),2.)


func _draw_skirmish(item: Dictionary) -> void:
	if time < float(item.start):
		return
	var u := clampf((time - float(item.start)) * float(item.fps),0.,1.)
	var a: Vector2 = to_pixel.call(item.point)
	var b: Vector2 = to_pixel.call(item.destination)
	var rise := Vector2.UP * size_on_map * (.23 if item.duel == "battle_alarm" else .40)
	var point := a.lerp(b, u) + rise
	if not map_view.grow(-5.).has_point(point) or hud_cover.has_point(point):
		return
	if item.duel == "battle_alarm":
		point += Vector2.UP * size_on_map * .54
		var h := clampf(size_on_map*.18,6.,14.)
		draw_line(point-Vector2(0,h), point, Color("#403229"),5.)
		draw_line(point-Vector2(0,h), point, Color("#ffe59c"),2.5)
		draw_circle(point+Vector2(0,4),2.,Color("#ffe59c"))
	elif item.duel in ["palm_release", "bullet_travel"]:
		var dir := a.direction_to(b)
		if dir == Vector2.ZERO:
			return
		var normal := dir.orthogonal()
		var cell := size_on_map / 1.55
		var core := Color("#fff3ca")
		var ink := Color("#512951") if item.dark else Color("#185362")
		var color := Color("#f091bc") if item.dark else Color("#7af0cf")
		var tip := a.lerp(b,u)+rise
		var length := cell*.85
		if item.duel == "palm_release":
			var palm := a + rise + dir*cell*.39
			if u < .38:
				var charge := u/.38
				for side in [-1.,1.]:
					var arc := PackedVector2Array()
					for i in 7:
						var t := float(i)/6.
						var angle := (t*.9+charge*.6)*PI + (PI if side < 0 else 0.)
						var radial := dir*cos(angle) + normal*sin(angle)*.65
						arc.append((palm+radial*cell*(.08+.29*(1.-charge))*(1.-.31*t)).round())
					draw_polyline(arc,color,1.5)
				draw_circle(palm,1.+3.*charge,core)
				return
			var release := (u-.38)/.62
			tip = palm.lerp(a+rise+dir*cell*.78,release)
			length = cell*(.15+.50*release)
			if release < .48:
				var flash := 1.-release/.48
				var span := cell*.34*flash
				draw_colored_polygon(PackedVector2Array([palm-dir*4.,palm+normal*span,
					palm+dir*6.,palm-normal*span]),core)
		# Brush-shaped head, tapered wake and two strands curling off its edges.
		var back := tip-dir*length
		draw_colored_polygon(PackedVector2Array([tip+dir*3.,tip-dir*5.+normal*3.8,
			back+normal*1.2,back-dir*3.,tip-dir*8.-normal*3.]),ink)
		draw_colored_polygon(PackedVector2Array([tip+dir*2.,tip-dir*5.+normal*2.8,
			back,tip-dir*6.-normal*2.]),color)
		draw_line(tip-dir*length*.55,tip,core,2.)
		for side in [-1.,1.]:
			var strand := PackedVector2Array()
			for i in 7:
				var t := float(i)/6.
				strand.append((tip-dir*length*(.22+t*.94)+normal*side*(2.+4.*sin(t*PI))*(1.-t*.52)).round())
			draw_polyline(strand,Color(color,.72),1.)
	elif item.duel == "blade_windup":
		var dir := a.direction_to(b)
		if u > .27 and u < .81 and dir != Vector2.ZERO:
			var t := (u-.27)/.54
			var sweep := 1.-pow(1.-t,2.)
			var cell := size_on_map/1.55
			var pivot := a+rise+dir*cell*.17
			var outer := PackedVector2Array()
			var inner := PackedVector2Array()
			var flip := -1. if dir.x < 0. else 1.
			var span := sin(PI*t)*1.95
			for i in 12:
				var f := float(i)/11.
				var ray := dir.rotated(flip*(-1.72+sweep*2.86-f*span))
				var radius := cell*(.74+.22*sin(PI*f))
				outer.append(pivot+ray*radius)
				inner.append(pivot+ray*(radius-cell*.18*sin(PI*f)))
			inner.reverse()
			var ribbon := outer.duplicate()
			ribbon.append_array(inner)
			draw_colored_polygon(ribbon,Color("#e0a77b",.88))
			draw_polyline(outer,Color("#fff2c6",1.-t*.44),2.)
			if t < .65:
				var heel := a-dir*cell*.28
				for i in 3:
					var fleck := heel-dir*(2.+t*cell*(.34+.1*i))+dir.orthogonal()*(i-1)*3.
					draw_line(fleck,fleck-dir*3.,Color("#c8ae83",.72-t),1.5)
	elif item.duel == "qi_volley":
		var c := Color("#e089ce") if item.dark else Color("#89ded2")
		var tip := a.lerp(b,smoothstep(.12,.93,u)) + rise
		var tail := a.lerp(b,smoothstep(.12,.93,maxf(0.,u-.22))) + rise
		draw_line(tail,tip,c,4.)
		draw_line(tail.lerp(tip,.42),tip,Color("#fff1c8"),2.)
		draw_circle(tip,2.4,c)
	elif item.duel in ["volley_impact","blade_impact","contact"]:
		_draw_contact(item, point, u)


func _contact_loss(point: Vector2, axis: Vector2, loss: int, start: float, duration: float) -> void:
	if loss > 0:
		active.append({"duel":"contact","point":point,"destination":point,"axis":axis,
			"start":start,"hit":true,"damage":loss,"frames":[0],"fps":1./duration})


func _draw_contact(item: Dictionary, at: Vector2, u: float) -> void:
	var cell := size_on_map/1.55
	var axis: Vector2 = item.axis
	var normal := axis.orthogonal()
	var blade: bool = item.duel == "blade_impact"
	var fade := 1.-smoothstep(.42,1.,u)
	var expand := 1.-pow(1.-u,3.)
	if not item.hit:
		# A missed edge cuts two hollow air curls. A spent bolt unravels along its path.
		var drift := at+axis*cell*(.06+.38*expand)
		for side in [-1.,1.]:
			var wisp := PackedVector2Array()
			for i in 8:
				var t := float(i)/7.
				var length := (.57 if blade else .74)*cell
				var bend := (.19 if blade else .09)*sin(PI*t)
				wisp.append((drift-axis*length*(1.-t)*(1.-u*.48)
					+normal*side*cell*(.04+bend+.12*expand*t)).round())
			draw_polyline(wisp,Color("#455859",fade*.82),2.5)
			draw_polyline(wisp,Color("#c9e0d8",fade*.94),1.)
		if show_contact_labels and item.evaded:
			var away := drift+axis*cell*.20+Vector2(0,-cell*(.30+.15*expand))
			_contact_label("HỤT",away,cell*.34,Color("#d3e4de",fade*.86))
		return

	# A compact ivory core bursts across the blow, followed by slowing copper shards.
	var power := clampf(sqrt(float(item.damage)/6.),.7,1.5)
	if u < .38:
		var radius := cell*power*(.12+.30*sin(PI*u/.38))
		var star := PackedVector2Array()
		for i in 8:
			var ray := axis.rotated(i*PI/4.)
			star.append(at+ray*radius*(1. if i%2==0 else .26))
		draw_colored_polygon(star,Color("#fff2ce"))
	for i in 3:
		var ray := axis.rotated(-1.45+i*1.32 + (.38 if blade else 0.))
		var grit := (.47+.16*(i%3))*cell*power
		var tip := at+ray*(2.+grit*expand)+Vector2.DOWN*cell*.13*u*u
		var root := tip-ray*cell*(.10+.12*(1.-u))*power
		var wing := ray.orthogonal()*cell*.060*(1.-u*.70)
		draw_colored_polygon(PackedVector2Array([tip,root+wing,root-ray*2.,root-wing]),
			Color("#b65c47",fade))
		draw_line(root,tip,Color("#ffdc92",fade),1.5)
	# Four short arcs leave the damaged side of the body, then drop and fade.
	for i in 4:
		var t := clampf((u-i*.021)/.87,0.,1.)
		if t <= 0. or t >= 1.:
			continue
		var ray := axis.rotated(-.62+.37*i)
		var off := ray*cell*power*(.29+.10*i)*(1.-pow(1.-t,2.))
		var pos := (at+off+Vector2.DOWN*cell*(.52*t*t-.17*t)).round()
		var width := maxf(2.,roundf(cell*.10))
		var trail := ray*width*(1.-t)*1.6
		var alpha := 1.-smoothstep(.60,1.,t)
		draw_line(pos-trail,pos,Color("#662737",alpha),width+1.)
		draw_rect(Rect2(pos,Vector2.ONE*width),Color("#c15154",alpha))
	if not show_contact_labels:
		return
	# Keep the value above the silhouette and let it rise as the particles fade.
	var lift := at+Vector2(cell*.35*signf(axis.x),-cell*(.63+.38*expand))
	_contact_label(str(int(item.damage)),lift,cell*.52,Color("#fff0bd",fade))


func _contact_label(label: String, anchor: Vector2, height: float, tint: Color) -> void:
	var font := ThemeDB.fallback_font
	var fs := clampi(roundi(height),8,18)
	var width := font.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x
	var pos := (anchor-Vector2(width*.5,0)).round()
	var bounds := Rect2(pos-Vector2(2,fs),Vector2(width+4,fs+4))
	if not map_view.encloses(bounds) or hud_cover.intersects(bounds):
		return
	draw_string_outline(font,pos,label,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,3,Color("#39312c",tint.a))
	draw_string(font,pos,label,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,tint)


func _draw_realm_flare(foot: Vector2, u: float, breakthrough: bool, turn: int) -> void:
	var span := size_on_map * (.76 if breakthrough else .54)
	var bounds := Rect2(foot - Vector2(.76, 1.16) * span, Vector2(1.52, 1.32) * span)
	if not map_view.encloses(bounds) or hud_cover.intersects(bounds):
		return
	var rise := 1. - pow(1. - u, 2.)
	var brightness := sin(PI * u)
	var edge := Color("#ead197") if breakthrough else Color("#7ccbb7")
	edge.a = brightness
	# Two broken brushstrokes spiral up from the feet, leaving the face clear.
	for side in [-1, 1]:
		var points := PackedVector2Array()
		for j in 9:
			var along := j / 8.
			var phase := u * 3.8 + along * 1.65 + (PI if side < 0 else 0.)
			var radius := span * (.21 + .32 * sin(PI * u)) * (1. - .32 * along)
			var tip := Vector2(cos(phase) * radius * turn,
				sin(phase) * radius * .23 - span * rise * (.18 + .70 * along))
			points.append((foot + tip).round())
		draw_polyline(points, edge, maxf(1., span * .055))
		var glint := Color("#fff0ba")
		glint.a = brightness
		draw_rect(Rect2(points[-1], Vector2.ONE * maxf(1., roundf(span * .085))), glint)


func _draw_trial_bolt(item: Dictionary, point: Vector2) -> void:
	var id := int(item.caster)
	var wave := int(item.wave)
	var age := time-float(item.start)-float(id%3)*.035
	var windup := float(item.get("windup",0.))
	var cell := size_on_map/1.55
	# The core resolves the kill immediately. Keep its last pose visible until
	# the filmed lightning makes contact, then reveal the remains underneath.
	if item.has("last_pose") and age < windup+.055:
		var tile := int(item.last_pose)
		var cols := entity_sheet.get_width()/64
		var pose := Rect2((tile%cols)*64,(tile/cols)*64,64,64)
		var side := cell*1.90
		var body := Rect2(point-Vector2(.5,.8125)*side,Vector2.ONE*side)
		if map_view.encloses(body) and not hud_cover.intersects(body):
			draw_texture_rect_region(entity_sheet,body,pose)
	var strength := clampf(sqrt(float(item.charge))*.14,.25,1.5)
	var variant := (id*3+wave*(1 if id%2 else 5))%6
	if item.has("cloud_variant"):
		var growth := smoothstep(0.,windup,age) if windup > 0. else 1.
		var breadth := lerpf(1.35,2.55+minf(1.5,sqrt(float(item.cloud_qi))/10.),growth)
		preload("res://runtime/trial_cloud.gd").paint(self,weather_sheet,point,map_view,cell,id,
			int(item.cloud_variant),time,breadth,growth,smoothstep(.07,.47,age-windup),hud_cover)
	age -= windup
	if not item.blocked and age > .24:
		var ember := clampf((age-.24)/2.04,0.,1.)
		var base := point + Vector2.DOWN*cell*.05
		if map_view.encloses(Rect2(base-Vector2.ONE*cell,Vector2.ONE*cell*2.)) and not hud_cover.has_point(base):
			var fade := (1.-smoothstep(.48,1.,ember))*smoothstep(0.,.08,ember)
			for j in 5:
				var foot := base + Vector2(cos(float(j)*2.4)*.20,sin(float(j)*2.4)*.07)*cell
				var height := cell*(.16+.14*absf(sin(floor(age*14.)*.71+j*1.8)))*fade
				var tip := foot + Vector2(sin(age*7.+j)*cell*.055,-height)
				draw_line(foot.round(),tip.round(),Color(.97,.32,.08,fade),maxf(2.,cell*.072))
				draw_line(foot.round(),foot.lerp(tip,.52).round(),Color(1.,.82,.31,fade),maxf(1.,cell*.038))
	if age < 0. or age >= .48:
		return
	var span := Vector2(cell*(1.2+strength),cell*2.52)
	var contact := point-Vector2(0,cell*.32)
	var box := Rect2(contact-span*Vector2(.5,57./64.),span)
	var clipped := box.intersection(map_view)
	if clipped.has_area() and not clipped.intersects(hud_cover):
		var frame := mini(7,int(age/.055))
		var ratio := Vector2(96,64)/span
		var source := Rect2(Vector2(frame*96,(4+variant)*64)+(clipped.position-box.position)*ratio,clipped.size*ratio)
		draw_texture_rect_region(weather_sheet,clipped,source)
	var pulse := clampf((age-.10)/.33,0.,1.)
	var radius := cell*(.13+(.40+.18*strength)*pulse)
	if pulse > 0. and map_view.encloses(Rect2(contact-Vector2.ONE*radius,Vector2.ONE*2.*radius)) and not hud_cover.has_point(contact):
		var tint := Color(.70,.93,1.,1.-pulse) if item.blocked else Color(1.,.60,.35,1.-pulse)
		draw_arc(contact,radius,0.,TAU,24,tint,2.)
		for j in 4+wave:
			# Two bunches and one isolated ray, fixed over the entire pulse.
			var n := 4 + wave
			var angle := 4.6 if j == n-1 else (2.45 if j%2 else 0.) + floori(j/2.)*.19
			var direction := Vector2.from_angle(angle + fmod(id*2.39996 + wave*.83, TAU))
			draw_line(contact+direction*radius,contact+direction*(radius+cell*.13*(1.-pulse)),tint,2.)


func _draw_leaf_bites() -> void:
	var phase := clampf((time-gather_start)/.5,0.,1.)
	for bite in leaf_bites:
		var origin: Vector2 = to_pixel.call(Vector2(bite.x,bite.y))
		for j in mini(3,int(bite.amount)):
			var u := clampf((phase-j*.09)*1.2,0.,1.)
			var leaf := origin + size_on_map*Vector2(.16+j*.065 + sin(u*PI)*.08,-.41+.36*u*u)
			var rect := Rect2(leaf.round(),Vector2(4.,2.))
			if map_view.encloses(rect) and not rect.intersects(hud_cover):
				draw_rect(rect,Color(.84,.85,.39,sin(PI*u)))


func _draw_gathering() -> void:
	var phase := clampf((time - gather_start) / .5, 0., 1.)
	for event in gathers:
		_draw_streams(event,phase,false)
		if event.type == "trial_draw":
			_draw_streams(event,phase,true)


func _draw_streams(event: Dictionary, phase: float, to_cloud: bool) -> void:
		var target: Vector2 = to_pixel.call(Vector2(event.x, event.y))
		target.y -= size_on_map * (1.6 if to_cloud else .13)
		if not map_view.has_point(target) or hud_cover.has_point(target):
			return
		for src in event.sources:
			var amount := int(src[3 if to_cloud else 2])
			if amount <= 0:
				continue
			var donor: Vector2 = to_pixel.call(Vector2(src[0], src[1]))
			var drift := (target - donor).orthogonal() * .18
			var strength := clampf(float(amount) / 6., .16, 1.)
			var head := smoothstep(0., 1., phase)
			var tail := maxf(0., head - .55)
			var points := PackedVector2Array()
			for j in 6:
				var u := lerpf(tail, head, j / 5.)
				points.append(donor.lerp(target,u) + drift*sin(PI*u))
			var alpha := sin(PI * phase) * (.38 + .55 * strength)
			var area := Rect2(donor,Vector2.ZERO).expand(target).expand(donor.lerp(target,.5)+drift).grow(3.)
			if alpha > .015 and map_view.encloses(area) and not area.intersects(hud_cover):
				var width := clampf(size_on_map*.035,1.,3.) * (1.+strength)
				draw_polyline(points, Color(.32,.75,.70,alpha*.38), width*2.)
				draw_polyline(points, Color(.80,.65,.99,alpha) if to_cloud else Color(.72,.98,.89,alpha), width)
				draw_circle(points[-1], width, Color(.94,1.,.86,alpha))
