extends Control

const EVENT := {"change_weather":"weather_changed","move_entity":"entity_moved", "support_village":"village_support", "tribulation":"tribulation_strike",
	"modify_blueprint":"blueprint_update", "create_species":"heaven_create",
	"guide_entity":"entity_guided", "smooth_qi":"smooth_qi", "change_terrain":"change_terrain"}
const SPECIES := {"mortal":"người phàm", "cultivator":"tu sĩ", "tree":"cây", "predator":"thú săn mồi", "herbivore":"thú ăn cỏ"}
const DURATION := 3.6
const CREATURE_HANDOFF := 3.22

const MapView = preload("res://overlay_preview.gd")
var board: MapView
var paint := Node2D.new()
var mist := Node2D.new()
var mist_material := ShaderMaterial.new()
var mist_pixel: Texture2D
var currents: Array = []
var field_currents: Array = []
var field_start := 0.0
var field_duration := 0.5
var field_phase := 0.0
var donors: Array = []
var receivers: Array = []
var snap_sheet: Texture2D
var cast_sheet: Texture2D
var pinch_sheet: Texture2D
var lift_from := Vector2.ZERO
var carried_id := -1
var carried_kind := ""
var carried_tile := -1
var pickup_slot: Array = []
var delivering_food := false
var hand_sheet: Texture2D
var food_meat: Texture2D
var casts: Dictionary
var key := ""
var detail := ""
var spot := Vector2.ZERO
var extent := Vector2.ZERO
var start := 0.0
var elapsed := 0.0
var ink := Color.WHITE

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true
	casts = board.art.powers.casts
	snap_sheet = board._texture("art/weather_snap.png")
	cast_sheet = board._texture("art/" + str(casts.file))
	pinch_sheet = board._texture("art/" + str(casts.pinchFile))
	hand_sheet = board._texture("art/" + str(casts.handFile))
	food_meat = board._texture("art/food_meat.png")
	mist_material.shader = preload("res://assets/shaders/heaven_qi_veil.gdshader")
	mist_material.set_shader_parameter("flow_sheet", board._texture("art/steward-motion-12f.png"))
	mist.material = mist_material
	var pixel := Image.create(1,1,false,Image.FORMAT_RGBA8)
	pixel.fill(Color.WHITE)
	mist_pixel = ImageTexture.create_from_image(pixel)
	add_child(mist)
	mist.draw.connect(_draw_currents)
	add_child(paint)
	paint.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	paint.draw.connect(_paint)

func cue(frame: Dictionary, seconds: float, tick_duration := 0.5) -> void:
	field_currents.clear()
	field_start = seconds
	field_duration = tick_duration
	var patches := {}
	for event in frame.events:
		if event.type != "qi_transport":
			continue
		for segment in event.routes:
			var a := Vector2(segment.source[0],segment.source[1])
			var b := Vector2(segment.dest[0],segment.dest[1])
			var group := Vector4i(floori(a.x/2),floori(a.y/2),int(b.x-a.x),int(b.y-a.y))
			var mass := int(segment.mass)
			var lane: Dictionary = patches.get(group,{"source":Vector2.ZERO,"basin":Vector2.ZERO,"mass":0})
			lane.source += a*mass
			lane.basin += b*mass
			lane.mass += mass
			patches[group] = lane
			for tap in segment.taps:
				field_currents.append({"source":b,"basin":Vector2(tap.target[0],tap.target[1]),
					"via":b,"kind":tap.kind,"mass":tap.amount})
	for lane in patches.values():
		lane.source /= float(lane.mass)
		lane.basin /= float(lane.mass)
		field_currents.append(lane)
	var action: Dictionary = frame.action
	var power := str(action.get("type", "none"))
	if power == "change_terrain" and not frame.get("water_stroke",{}).is_empty():
		key = ""
		return
	if not EVENT.has(power):
		return
	var hit: Dictionary = {}
	for e in frame.events:
		if e.type == EVENT[power]:
			hit = e
			break
	var region: Variant = action.get("region")
	extent = Vector2.ZERO
	if hit.has("x") and hit.has("y"):
		spot = Vector2(hit.x, hit.y)
	elif hit.get("target") is Array and hit.target.size() == 2:
		spot = Vector2(hit.target[0], hit.target[1])
	elif region is Array and region.size() == 4:
		extent = Vector2(region[2], region[3])
		spot = Vector2(region[0], region[1]) + (extent - Vector2.ONE) * .5
	else:
		return
	key = power
	delivering_food = false
	start = seconds
	ink = Color("#e6c388") if key in ["move_entity","change_weather"] else Color(board.art.powers.effects[key].color)
	var kind := str(action.get("kind", ""))
	match key:
		"move_entity":
			lift_from = Vector2(hit.origin[0],hit.origin[1])
			carried_id = int(hit.entity_id)
			carried_kind = str(hit.kind)
			var slots: Array = board.batch.actor_slots.get(carried_id,[])
			carried_tile = int(slots[1]) if not slots.is_empty() else -1
			pickup_slot = []
			if carried_kind in ["herbivore","predator"] and int(frame.tick) > 0:
				var prior: Array = board.batch.previous_actor_slots.get(carried_id,[])
				if prior.size() >= 6 and (Vector2(prior[2])+Vector2(prior[3])).distance_to(lift_from+Vector2(.5,.62)) < .85:
					pickup_slot = prior
			if carried_tile < 0:
				var variants: Array = board.art.actorVariants.get(carried_kind,[])
				var file: String = board.ENTITY_TEXTURES[carried_kind] if variants.is_empty() else variants[hash(carried_id)%variants.size()]
				carried_tile = int(board.batch.clips[file+"_south"][0])
			detail = "Nhấc %s đến ô (%d, %d)" % [SPECIES.get(carried_kind,carried_kind), int(spot.x), int(spot.y)]
		"support_village":
			var biggest := 0
			for src in hit.get("sources", []):
				if int(src[2]) > biggest:
					biggest = int(src[2])
					lift_from = Vector2(src[0], src[1])
			delivering_food = biggest > 0
			detail = "Tiếp tế cho dân làng"
			if hit.has("food_added"):
				detail = "Kho làng nhận thêm %d lương thực" % int(hit.food_added)
		"smooth_qi":
			donors = _flow_sites(hit.get("qi_changes",[]),region,-1)
			receivers = _flow_sites(hit.get("qi_changes",[]),region,1)
			if hit.has("qi_routes"):
				_routed_currents(hit.qi_routes,region)
			else:
				_build_currents()
			detail = "Phân phối lại linh khí trong vùng"
			if hit.has("qi_gain_at_depleted_trees"):
				detail = "Cây cạn khí trong vùng nhận thêm %d linh khí" % int(hit.qi_gain_at_depleted_trees)
		"tribulation":
			detail = "Thiên lôi giáng xuống mục tiêu"
			for e in frame.events:
				if e.type == "tribulation_result" and not e.survived:
					detail = "Thiên lôi đã hạ mục tiêu"
		"guide_entity": detail = "Chỉ đường đến ô được đánh dấu"
		"change_terrain": detail = "Chuyển đất cỏ thành " + ("mặt nước" if action.get("target") == "water" else "núi đá")
		"create_species": detail = "Kiến tạo %d %s" % [hit.get("ids", []).size(), SPECIES.get(kind,kind)] if hit.has("ids") else "Gieo sinh linh vào vùng được chọn"
		"modify_blueprint": detail = "Đổi đặc tính loài %s" % SPECIES.get(kind,kind)

func present(seconds: float) -> void:
	position = board.view_rect.position
	size = board.view_rect.size
	elapsed = seconds - start
	field_phase = clampf((seconds-field_start)/field_duration,0.,1.)
	paint.visible = not key.is_empty() and elapsed >= 0 and elapsed < DURATION
	visible = (paint.visible or not field_currents.is_empty()) and (board.filming or (not board.debug_open and not board.layers_open))
	if visible:
		mist.visible = not field_currents.is_empty() or (paint.visible and key == "smooth_qi")
		if mist.visible:
			mist_material.set_shader_parameter("cast_seconds",elapsed)
			mist.queue_redraw()
		paint.queue_redraw()

func _paint() -> void:
	if key.is_empty():
		return
	if key == "change_weather":
		if elapsed < 1.2:
			var frame := mini(5,int(elapsed*6.))
			var alpha := smoothstep(0.,.13,elapsed)*(1.-smoothstep(.85,1.2,elapsed))
			var center := Vector2(size.x*.5,size.y*.27+8.*(1.-alpha))
			paint.modulate.a = 1.
			paint.draw_texture_rect_region(snap_sheet,Rect2(center-Vector2(36,36),Vector2(72,72)),Rect2(frame*32,0,32,32),Color(1,1,1,alpha))
		return
	var p := board.cell_position(spot) - position
	var scale_px := board.cell_size
	var t := elapsed
	var fade := clampf((DURATION - t) / .40, 0, 1)
	paint.modulate.a = fade
	var bright := ink.lightened(.35)
	if extent != Vector2.ZERO and key != "smooth_qi":
		var bounds := Rect2(p - extent * scale_px * .5, extent * scale_px)
		paint.draw_rect(bounds, Color(ink, .10))
		for corner in [Vector2(-1,-1), Vector2(1,-1), Vector2(-1,1), Vector2(1,1)]:
			var at: Vector2 = p + corner * bounds.size * .5
			paint.draw_line(at, at - Vector2(corner.x*14,0), bright, 2)
			paint.draw_line(at, at - Vector2(0,corner.y*14), bright, 2)
	if key == "smooth_qi":
		_draw_smoothing(t,scale_px,p)
	elif delivering_food:
		_draw_food_delivery(t, scale_px)
	elif key == "move_entity":
		_draw_lift(t, scale_px, bright)
	else:
		# The hand leads the eye to the target; the spell remains after it withdraws.
		var arrival := smoothstep(0., .48, t)
		var release := smoothstep(1.35, 2.05, t)
		var cast_size := clampf(scale_px * 3.1, 44., 80.)
		var sigil := Rect2(p - Vector2(.5,.78)*cast_size, Vector2.ONE*cast_size)
		var frame := int(maxf(t-.32,0.) * float(casts.fps)) % int(casts.columns)
		var tile := int(casts.frameSize)
		var source := Rect2(frame*tile, int(casts.rows[key])*tile, tile, tile)
		if key != "tribulation":
			paint.draw_texture_rect_region(cast_sheet, sigil, source, Color(1,1,1,smoothstep(.25,.6,t)))
		if t < 2.05:
			var fingertip := p + Vector2(4,-10) + Vector2(38,-48)*(1.-arrival+release)
			var hand_size := clampf(scale_px*3.6, 62., 88.)
			var pose := roundi(arrival * (1.-release) * 5.)
			var hand_box := Rect2(fingertip - Vector2(8,44)*hand_size/64., Vector2.ONE*hand_size)
			var alpha := smoothstep(0.,.16,t)*(1.-release)
			paint.draw_texture_rect_region(hand_sheet, hand_box, Rect2(pose*64,0,64,64),Color(1,1,1,alpha))
			var pulse := sin(PI*clampf((t-.38)/.65,0.,1.))
			if pulse > .01:
				paint.draw_arc(fingertip,3.+12.*pulse,0,TAU,24,Color(bright,pulse),2)


# Each patch is represented by a real changed cell near its qi-weighted centre.
func _flow_sites(changes: Array, region: Array, polarity: int) -> Array:
	var groups := {}
	for change in changes:
		var amount := int(change[2])*polarity
		if amount <= 0:
			continue
		var cell := Vector2(change[0],change[1])
		var patch := Vector2i(floori((cell.x-region[0])*3./region[2]),floori((cell.y-region[1])*2./region[3]))
		if not groups.has(patch):
			groups[patch] = {"sum":Vector2.ZERO,"amount":0,"cells":[]}
		var group: Dictionary = groups[patch]
		group.sum += cell*amount
		group.amount += amount
		group.cells.append(cell)
	var sites := []
	for group in groups.values():
		var center: Vector2 = group.sum/float(group.amount)
		var closest: Vector2 = group.cells[0]
		for cell: Vector2 in group.cells:
			if cell.distance_squared_to(center) < closest.distance_squared_to(center):
				closest = cell
		sites.append({"cell":closest,"amount":group.amount})
	sites.sort_custom(func(a,b): return a.amount > b.amount)
	return sites


func _routed_currents(routes: Array, region: Array) -> void:
	currents.clear()
	var patches := {}
	for route in routes:
		var a := Vector2(route.source[0],route.source[1])
		var b := Vector2(route.dest[0],route.dest[1])
		var src := Vector2i(floori((a.x-region[0])*3/region[2]),floori((a.y-region[1])*2/region[3]))
		var dst := Vector2i(floori((b.x-region[0])*3/region[2]),floori((b.y-region[1])*2/region[3]))
		var group := Vector4i(src.x,src.y,dst.x,dst.y)
		if route.landed > 0:
			var lane: Dictionary = patches.get(group,{"source":Vector2.ZERO,"basin":Vector2.ZERO,"mass":0})
			lane.source += a*float(route.landed)
			lane.basin += b*float(route.landed)
			lane.mass += int(route.landed)
			patches[group] = lane
		for tap in route.taps:
			currents.append({"source":a,"via":Vector2(tap.at[0],tap.at[1]),
				"basin":Vector2(tap.target[0],tap.target[1]),"kind":tap.kind,"mass":tap.amount})
	for lane in patches.values():
		lane.source /= float(lane.mass)
		lane.basin /= float(lane.mass)
		currents.push_front(lane)


# Match fractions of measured losses and gains; each patch's mass is used only once.
func _build_currents() -> void:
	currents.clear()
	var supply := 0.
	var demand := 0.
	for site in donors:
		supply += site.amount
	for site in receivers:
		demand += site.amount
	if supply <= 0. or demand <= 0.:
		return
	var i := 0
	var j := 0
	var a := float(donors[0].amount)/supply
	var b := float(receivers[0].amount)/demand
	while i < donors.size() and j < receivers.size():
		var fraction := minf(a,b)
		currents.append({"source":donors[i].cell,"basin":receivers[j].cell,"mass":fraction*minf(supply,demand)})
		a -= fraction
		b -= fraction
		if a < .0000001:
			i += 1
			if i < donors.size():
				a = float(donors[i].amount)/supply
		if b < .0000001:
			j += 1
			if j < receivers.size():
				b = float(receivers[j].amount)/demand


func _draw_currents() -> void:
	var cell := board.cell_size
	var live := not field_currents.is_empty()
	var lanes := field_currents if live else currents
	for i in lanes.size():
		var lane: Dictionary = lanes[i]
		var amount := float(lane.mass)
		var strength := amount/(amount+32.)
		var fullness := sqrt(strength)
		var end_time := 1.9+1.55*fullness
		var t := elapsed - fmod(i*.13,.34)
		if live:
			t = field_phase*end_time
		if not live and (t <= 0. or t >= end_time):
			continue
		var a: Vector2 = board.cell_position(lane.source)-position
		var b: Vector2 = board.cell_position(lane.basin)-position
		var delta := b-a
		var along := delta.normalized()
		var normal := along.orthogonal()
		var u := field_phase if live else smoothstep(.12,1.82,t)
		var drift := smoothstep(1.3,end_time,t)
		var center := a.lerp(b,u) + normal*cell*(sin(PI*u)*sin(i*2.3)*.53 + drift*sin(i+.8)*.38)
		if not live:
			center += along*cell*.38*drift
		if lane.has("via"):
			var bend: Vector2 = board.cell_position(lane.via)-position
			if lane.kind == "storm":
				b -= Vector2(0,cell*1.35)
			center = a.lerp(bend,minf(1.,u/.6)) if u < .6 else bend.lerp(b,(u-.6)/.4)
			delta = bend-a if u < .6 else b-bend
		var span := Vector2(cell*(.7+1.85*fullness+drift)+delta.length()*.68*sin(PI*u),
			cell*(.45+fullness*1.20+drift*1.35))
		# Keep the front visible as it enters the receiving cell.
		var opacity := smoothstep(0.,.13,u)*(1.-smoothstep(.80,1.,u))*fullness*.88
		if live:
			# Consecutive tile crossings form one flow. Keep a visible envelope at their seam.
			opacity = (.64+.27*sin(PI*u))*fullness
		span.y *= .72+.48*smoothstep(.60,.98,u)
		mist.draw_set_transform(center,delta.angle(),Vector2.ONE)
		mist.draw_texture_rect(mist_pixel,Rect2(-span*.5,span),false,
			Color(fmod(i*.217+.13,1.),drift,1.,opacity))
	mist.draw_set_transform(Vector2.ZERO,0.,Vector2.ONE)


func _draw_smoothing(t: float, cell: float, fallback: Vector2) -> void:
	var hand := fallback
	if not donors.is_empty() and not receivers.is_empty():
		var source: Vector2 = board.cell_position(donors[0].cell)-position
		var basin: Vector2 = board.cell_position(receivers[0].cell)-position
		hand = source.lerp(basin,smoothstep(.30,1.48,t))
	var release := smoothstep(1.36,1.85,t)
	if t < 1.85:
		var size_px := clampf(cell*2.1,36.,66.)
		var reach := smoothstep(0.,.32,t)
		var tip := hand+Vector2(6,-8)+Vector2(18,-28)*(1.-reach+release)
		paint.draw_texture_rect_region(hand_sheet,Rect2(tip-Vector2(8,44)*size_px/64.,Vector2.ONE*size_px),
			Rect2(roundi(5.*reach*(1.-release))*64,0,64,64),Color(1,1,1,reach*(1.-release)))


# Replay coordinates are the donor and store from village_support. Animate only the transfer.
func _draw_food_delivery(t: float, cell: float) -> void:
	var donor := board.cell_position(lift_from) - position
	var store := board.cell_position(spot) - position
	var transit := smoothstep(.93, 2.06, t)
	var ground := donor.lerp(store, transit)
	var unit := clampf(cell / 24., .8, 2.4)
	var lift := smoothstep(.52, .93, t)
	var drop := clampf((t - 2.32) / .36, 0., 1.)
	var bounce := sin(PI * smoothstep(2.68, 2.92, t))
	var height := cell * (1.16 * lift * (1. - drop * drop) + .18 * sin(PI * transit) + .13 * bounce)
	var base := (ground - Vector2(0., height)).round()
	var size_factor := 1. - .48 * smoothstep(2.97, 3.32, t)
	var cargo_alpha := 1. - smoothstep(3.02, 3.38, t)
	var cargo_unit := unit * size_factor
	# The moving shadow connects the suspended basket to the ground directly below.
	paint.draw_set_transform(ground.round(), 0., Vector2(1., .32))
	paint.draw_circle(Vector2.ZERO, unit * (8. - 2. * lift * (1. - drop)), Color(.13,.10,.08,.44*cargo_alpha))
	paint.draw_set_transform(Vector2.ZERO)
	# Slats mark the receiving spot while the load is overhead. Flash only on contact.
	var dock := smoothstep(1.58, 2.14, t) * (1. - smoothstep(3.07, 3.50, t))
	for j in 3:
		var plank := store + Vector2(-9., -1. + j * 2.) * unit
		paint.draw_rect(Rect2(plank.round(), Vector2(18., 1.6) * unit), Color(.84,.64,.39,.83*dock))
	if cargo_alpha > 0.:
		paint.draw_set_transform(base, 0., Vector2.ONE * cargo_unit)
		var rim := PackedVector2Array([Vector2(-9,-6),Vector2(9,-6),Vector2(6,1),Vector2(-6,1)])
		paint.draw_colored_polygon(rim,Color(.29,.18,.12,cargo_alpha))
		paint.draw_rect(Rect2(-8,-5,16,2),Color(.95,.69,.36,cargo_alpha))
		paint.draw_rect(Rect2(-5,-2,10,2),Color(.74,.45,.22,cargo_alpha))
		paint.draw_texture_rect(food_meat,Rect2(-8,-16,16,13),false,Color(1,1,1,cargo_alpha))
		for side in [-1., 1.]:
			paint.draw_line(Vector2(side*8.,-6.),Vector2(0.,-16.),Color(.95,.81,.54,cargo_alpha),1.5)
		paint.draw_set_transform(Vector2.ZERO)
	var grip := smoothstep(.32,.52,t) * (1. - smoothstep(2.22,2.36,t))
	var retreat := smoothstep(2.33,2.92,t)
	# Fingers detach at the top of the drop. The basket finishes falling on its own.
	var finger := ground - Vector2(0., cell*(1.16*lift+.18*sin(PI*transit)) + 16.*unit)
	finger += Vector2(.52,-.82)*cell*(1.-smoothstep(.05,.37,t)+retreat)
	var side_px := clampf(cell*2.8,52.,92.)
	var alpha := smoothstep(0.,.17,t)*(1.-retreat)
	paint.draw_texture_rect_region(pinch_sheet,Rect2((finger-Vector2(30,46)*side_px/64.).round(),Vector2.ONE*side_px),
		Rect2(roundi(grip*7.)*64,0,64,64),Color(1,1,1,alpha))
	if t >= 2.68 and t < 3.06:
		var wave := smoothstep(2.68,3.06,t)
		paint.draw_set_transform(store.round(),0.,Vector2(1.,.42))
		paint.draw_arc(Vector2.ZERO, unit*(5.+11.*wave),0.,TAU,20,Color(.98,.78,.42,.9*(1.-wave)),2.)
		paint.draw_set_transform(Vector2.ZERO)


func _draw_lift(t: float, cell: float, bright: Color) -> void:
	var origin := board.cell_position(lift_from) - position
	if not pickup_slot.is_empty():
		origin = board.map_origin + (pickup_slot[2]+pickup_slot[3])*cell - position
	var target := board.cell_position(spot) - position
	var travel := smoothstep(.87, 1.93, t)
	var ground := origin.lerp(target, travel)
	var lift := smoothstep(.48,.87,t)
	var drop := clampf((t-2.18)/.34,0.,1.)
	var altitude := cell*(1.12*lift + .20*sin(PI*travel))
	var foot := ground - Vector2.DOWN*altitude*(1.-drop*drop)
	var impact := sin(PI*smoothstep(2.52,2.73,t))
	var load_pose := sin(PI*smoothstep(.25,.50,t))
	var shape := 1. - .10*load_pose - .16*impact + .065*sin(PI*smoothstep(.48,.87,t))
	var grip := smoothstep(.23,.48,t)*(1.-smoothstep(2.06,2.21,t))
	var side: float = board.SPRITE_SCALE[carried_kind]*cell
	var slot: Array = board.batch.actor_slots.get(carried_id,[])
	# Land on the ordered tile. Catch up to the batched actor only once the feet are planted.
	if t >= 2.73 and slot.size() >= 4:
		var anchor: Vector2 = board.map_origin + (slot[2]+slot[3]*board.playback_phase)*cell - position
		foot = target.lerp(anchor,smoothstep(2.73,CREATURE_HANDOFF,t))
	if t < CREATURE_HANDOFF and carried_tile >= 0 and board.show_entities and board.current_frame.actors.has(carried_id):
		var atlas: Texture2D = board.batch.texture
		var cols := atlas.get_width()/64
		var tile := int(slot[1]) if t >= 2.73 and not slot.is_empty() else carried_tile
		if carried_kind in ["herbivore","predator"]:
			if t >= 2.73 and slot.size() >= 6:
				tile = _animal_tile(slot,start+t,board.playback_phase)
			elif not pickup_slot.is_empty():
				# Finish the incoming stride, then hold it while the animal is suspended.
				tile = _animal_tile(pickup_slot,start+minf(t,.26),1.)
		var src := Rect2(tile%cols*64, floori(float(tile)/cols)*64,64,64)
		paint.draw_set_transform((ground if t<2.73 else foot).round(),0.,Vector2(1.,.36))
		paint.draw_circle(Vector2.ZERO,clampf(cell*.22,3.,10.)*(1.-.32*lift*(1.-drop)),Color("#322f387d"))
		paint.draw_set_transform(Vector2.ZERO)
		var body := Vector2(side/shape,side*shape)
		paint.draw_texture_rect_region(atlas,Rect2((foot-Vector2(.5,.8125)*body).round(),body),src)
	if t < 2.86:
		var hand := clampf(cell*2.6,50.,88.)
		var withdraw := smoothstep(2.2,2.86,t)
		# Atlas foot pivot is row 52 of 64. The deer's back is at row 39 and the wolf's at 42.
		var grip_height := .30
		if carried_kind == "herbivore":
			grip_height = 13./64.
		elif carried_kind == "predator":
			grip_height = 10./64.
		var fingertip := ground - Vector2(0.,altitude+grip_height*side*shape)
		fingertip += Vector2(.34,-.70)*cell*(1.-smoothstep(0.,.25,t)+withdraw)
		paint.draw_texture_rect_region(pinch_sheet,Rect2((fingertip-Vector2(32,46)*hand/64.).round(),Vector2.ONE*hand),
			Rect2(roundi(6.*grip)*64,0,64,64),Color(1,1,1,1.-withdraw))
	if t >= 2.52 and t < 2.88:
		var ring := smoothstep(2.52,2.88,t)
		paint.draw_set_transform(target.round(),0.,Vector2(1.,.40))
		paint.draw_arc(Vector2.ZERO,cell*(.16+.38*ring),0,TAU,20,Color(bright,.8*(1.-ring)),2.)
		paint.draw_set_transform(Vector2.ZERO)


# Match the batch shader's clock and per-animal phase when returning to the running herd.
func _animal_tile(slot: Array, seconds: float, phase: float) -> int:
	var count := maxi(1,int(slot[4]))
	var fps := int(slot[5])
	var index := mini(floori(phase*count),count-1) if fps == 31 else posmod(floori(seconds*fps)+carried_id%97,count)
	return int(slot[1])+index
