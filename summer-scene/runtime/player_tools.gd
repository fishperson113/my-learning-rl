extends Node2D
## A shared pointing workflow for mouse and native touch in a live valley.
signal order_requested(order: Dictionary)
signal mode_requested(auto: bool)
const TOOLS := {"change_weather":"Biến đổi thời tiết","change_terrain":"Vẽ địa hình","smooth_qi":"San khí","tribulation":"Giáng kiếp","move_entity":"Nhấc sinh vật","support_village":"Chuyển lương","create_species":"Tạo sinh linh","modify_blueprint":"Đổi đặc tính","guide_entity":"Dẫn đường"}
const WEATHER := {"rain":"Mưa","clear":"Trời quang","cloudy":"Nhiều mây","storm":"Giông","fog":"Sương mù","wind":"Gió mạnh","heat":"Nắng nóng","snow":"Tuyết","blizzard":"Bão tuyết","dust_storm":"Bão bụi"}
const TERRAINS := {"water":"Nước","mountain":"Đất cao","grass":"Đồng cỏ","vein":"Linh mạch"}
const SPECIES := {"tree":"Cây","herbivore":"Thú ăn cỏ","predator":"Thú săn mồi","mortal":"Phàm nhân","cultivator":"Tu sĩ"}
const HINTS := {"change_weather":"Chọn thời tiết để búng tay đổi trời khắp bản đồ","change_terrain":"Kéo để vẽ · rẽ một góc hoặc chạm để chấm","smooth_qi":"Chạm vùng cần điều hòa linh khí","tribulation":"Chạm tu sĩ muốn giáng kiếp","move_entity":"Chọn sinh vật rồi chạm nơi đặt xuống","guide_entity":"Chọn sinh vật rồi chạm đích trên đất","support_village":"Chạm vùng có làng thiếu lương","create_species":"Chạm vùng muốn tạo sinh linh","modify_blueprint":"Chạm để áp dụng đặc tính cho lứa mới"}
var board
var menu: GridContainer
var mode_buttons: Array[Button] = []
var hotbar := {}
var manual := false
var hint_timer: Timer
var hint: Label
var tool := ""
var option := ""
var preset := ""
var actor := -1
var pointer := -2
var start_cell := Vector2i.ZERO
var pointer_cell := Vector2i.ZERO
var horizontal := false
var axis_latched := false
var corner := Vector2i(-1,-1)
var waiting := false

func _ready() -> void:
	board = get_parent()
	for enabled in [true,false]:
		var slot := mode_buttons.size()
		var b: Button = board._hud_button("auto" if enabled else "manual","Tự động · Thiên Đạo tự vận hành" if enabled else "Thủ công · bạn chọn quyền năng",Rect2(14+slot*53,8,46,46),_request_mode.bind(enabled))
		b.toggle_mode = true
		mode_buttons.append(b)
	for key in TOOLS:
		var i := hotbar.size()
		var b: Button = board._hud_button("manual" if key=="move_entity" else key,TOOLS[key]+" · "+HINTS[key],Rect2((960-TOOLS.size()*53+7)*.5+i*53,430,46,46),_pick_tool.bind(key))
		b.toggle_mode = true
		hotbar[key] = b
	menu = GridContainer.new()
	menu.columns = 5
	menu.position = Vector2(271,377)
	board.hud.add_child(menu)
	menu.hide()
	hint = Label.new()
	hint.position = Vector2(16,320)
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hint.add_theme_stylebox_override("normal",board._style("normal"))
	board.hud.add_child(hint)
	hint.hide()
	hint_timer = Timer.new()
	hint_timer.one_shot = true
	add_child(hint_timer)
	hint_timer.timeout.connect(hint.hide)
	set_auto(board.steward_active)
	get_window().focus_exited.connect(_cancel_drag)

func _message(text: String) -> void:
	hint.text = text
	hint.visible = not text.is_empty()
	if hint.visible:
		hint_timer.start(2.5)

func _cancel_drag() -> void:
	pointer = -2
	queue_redraw()

func _request_mode(enabled: bool) -> void:
	mode_buttons[0].set_pressed_no_signal(not manual)
	mode_buttons[1].set_pressed_no_signal(manual)
	if enabled == manual:
		mode_requested.emit(enabled)

func set_auto(enabled: bool) -> void:
	manual = not enabled
	waiting = false
	_reset()
	mode_buttons[0].set_pressed_no_signal(enabled)
	mode_buttons[1].set_pressed_no_signal(manual)
	for button in hotbar.values():
		button.visible = manual

func _reset() -> void:
	menu.hide()
	_cancel_drag()
	tool = ""
	actor = -1
	for button in hotbar.values():
		button.set_pressed_no_signal(false)
	_message("")

func _choices(items: Dictionary, callback: Callable) -> void:
	for child in menu.get_children():
		menu.remove_child(child)
		child.queue_free()
	for id in items:
		var symbol = {"resilient":"ward","blizzard":"snow","dust_storm":"wind"}.get(id,id)
		var button: Button = board._hud_button(symbol,items[id],Rect2(0,0,46,46),callback.bind(id))
		button.custom_minimum_size = Vector2(46,46)
		button.reparent(menu,false)
	menu.columns = items.size()
	menu.position.x = clampf(hotbar[tool].position.x + 23 - (items.size()*50-4)*.5,8,952-items.size()*50)
	menu.show()

func _pick_tool(key: String) -> void:
	var previous := tool
	_reset()
	if previous == key:
		return
	hotbar[key].set_pressed_no_signal(true)
	tool = key
	option = ""
	preset = ""
	actor = -1
	if tool == "change_weather":
		var skies := WEATHER.duplicate()
		var season: String = board.current_frame.get("weather",{}).get("season","")
		if season != "winter":
			skies.erase("blizzard")
		if season not in ["spring","winter"]:
			skies.erase("dust_storm")
		if season not in ["summer","autumn"]:
			skies.erase("storm")
		_choices(skies,_pick_option)
	elif tool == "change_terrain":
		_choices(TERRAINS,_pick_option)
	elif tool in ["create_species","modify_blueprint"]:
		var species := SPECIES.duplicate()
		if tool == "create_species":
			species.erase("cultivator")
		_choices(species,_pick_option)
	else:
		_arm()

func _pick_option(key: String) -> void:
	option = key
	if tool == "change_weather":
		_reset()
		waiting = true
		order_requested.emit({"type":"change_weather","target":key})
	elif tool == "modify_blueprint":
		_choices({"standard":"Tiêu chuẩn","resilient":"Bền bỉ"},_pick_preset)
	else:
		_arm()

func _pick_preset(key: String) -> void:
	preset = key
	_arm()

func _arm() -> void:
	menu.hide()
	board.set_directing(false)
	_message("")

func _cell(pos: Vector2) -> Vector2i:
	return Vector2i(((pos-board.map_origin)/board.cell_size).floor())

func _inside(pos: Vector2) -> bool:
	return not Rect2((960-TOOLS.size()*53+7)*.5,430,TOOLS.size()*53-7,46).has_point(pos) and board.view_rect.has_point(pos) and not board.hud_cover().has_point(pos) and Rect2i(Vector2i.ZERO,board.grid).has_point(_cell(pos))

func _track(cell: Vector2i) -> void:
	pointer_cell = cell
	var d := cell-start_cell
	if tool == "change_terrain" and not axis_latched and d != Vector2i.ZERO:
		horizontal = absi(d.x)>=absi(d.y)
		axis_latched = true
	if tool == "change_terrain" and axis_latched and corner.x<0:
		var across := d.y if horizontal else d.x
		var along := d.x if horizontal else d.y
		if absi(across)>=2 and absi(along)>=1:
			corner = Vector2i(cell.x,start_cell.y) if horizontal else Vector2i(start_cell.x,cell.y)
	queue_redraw()

func _path() -> Array[Vector2i]:
	var path: Array[Vector2i] = [start_cell]
	var last := Vector2i(pointer_cell.x,start_cell.y) if horizontal else Vector2i(start_cell.x,pointer_cell.y)
	if corner.x>=0:
		path.append(corner)
		last = Vector2i(corner.x,pointer_cell.y) if horizontal else Vector2i(pointer_cell.x,corner.y)
	if last!=path[-1]:
		path.append(last)
	return path

func _region(cell: Vector2i) -> Rect2i:
	return Rect2i(cell-Vector2i(5,5),Vector2i(12,12)).intersection(Rect2i(Vector2i.ZERO,board.grid))

func _nearest(cell: Vector2i) -> Dictionary:
	var picked := {}
	var radius := maxf(1.,22./board.cell_size)
	for e in board.current_frame.get("entities",[]):
		if e.kind not in ["mortal","cultivator","herbivore","predator"] or (tool=="tribulation" and e.kind!="cultivator"):
			continue
		var dist := Vector2(e.x-cell.x,e.y-cell.y).length()
		if dist <= radius:
			picked = e
			radius = dist
	return picked

func _release() -> void:
	var area := _region(pointer_cell)
	var order := {"type":tool}
	if tool == "change_terrain":
		var path := _path()
		area = Rect2i(path[0],Vector2i.ONE)
		for pt in path:
			area = area.merge(Rect2i(pt,Vector2i.ONE))
		if path.size()>1:
			area = area.grow(2).intersection(Rect2i(Vector2i.ZERO,board.grid))
			order.path = []
			for pt in path:
				order.path.append([pt.x,pt.y])
		order.target = option
	elif tool in ["tribulation","guide_entity","move_entity"]:
		if actor < 0:
			var e := _nearest(pointer_cell)
			if e.is_empty():
				_message("Chọn tu sĩ trong vùng." if tool=="tribulation" else "Chạm gần một sinh vật đang sống.")
				return
			actor = int(e.id)
			if tool!="tribulation":
				_message("Đã chọn "+str(SPECIES.get(e.kind,e.kind))+" · chạm đất để chọn đích")
				return
			area = _region(Vector2i(e.x,e.y))
		order.entity_id = actor
		if tool!="tribulation":
			order.target = [pointer_cell.x,pointer_cell.y]
	elif tool in ["create_species","modify_blueprint"]:
		order.kind = option
		if tool=="modify_blueprint":
			order.preset = preset
	order.region = [area.position.x,area.position.y,area.size.x,area.size.y]
	actor = -1
	waiting = true
	_message("Đã nhận nét · chờ Thiên Đạo thi triển")
	order_requested.emit(order)

func feedback(result: Dictionary) -> void:
	if not manual:
		return
	waiting = false
	if result.get("ok",false):
		_message("Đã thi triển")
	else:
		var why := str(result.get("reason",""))
		var reason := "Mục tiêu hoặc vùng chọn đã thay đổi."
		if "population" in why: reason = "Loài còn đủ số lượng, hoặc vùng thiếu chỗ hay linh khí."
		elif "Weather change" in why: reason = "Trời đã như vậy hoặc thế giới thiếu linh khí."
		elif "Terrain stroke" in why: reason = "Địa hình đã phù hợp hoặc vùng thiếu linh khí."
		elif "illage support" in why: reason = "Cần làng thiếu lương, nguồn lương gần làng và đủ linh khí."
		elif "ribulation" in why: reason = "Tu sĩ đã rời vùng hoặc vùng thiếu linh khí."
		elif "dry" in why: reason = "Hãy chọn điểm đến trên đất."
		elif "qi" in why: reason = "Vùng chọn thiếu linh khí."
		elif "preset" in why: reason = "Loài đã có đặc tính này."
		_message("Chưa thi triển · "+reason)

func _input(event: InputEvent) -> void:
	if board==null or board.filming:
		return
	if event is InputEventKey and event.pressed and event.keycode==KEY_ESCAPE and (menu.visible or tool!=""):
		_reset()
		get_viewport().set_input_as_handled()
		return
	if pointer!=-2:
		_pointer_event(event)

func _unhandled_input(event: InputEvent) -> void:
	if board!=null and not board.filming and not waiting and not menu.visible and tool!="" and pointer==-2:
		_pointer_event(event)

func _pointer_event(event: InputEvent) -> void:
	if event.device==InputEvent.DEVICE_ID_EMULATION:
		return
	if not (event is InputEventMouseButton or event is InputEventMouseMotion or event is InputEventScreenTouch or event is InputEventScreenDrag):
		return
	var ev := make_input_local(event)
	var id := int(ev.index) if ev is InputEventScreenTouch or ev is InputEventScreenDrag else -1
	if pointer!=-2 and id!=pointer:
		return
	if ev is InputEventMouseButton and ev.button_index!=MOUSE_BUTTON_LEFT:
		return
	var pos: Vector2 = ev.position
	if ev is InputEventMouseButton or ev is InputEventScreenTouch:
		if ev.pressed:
			if not _inside(pos):
				return
			pointer = id
			start_cell = _cell(pos)
			corner = Vector2i(-1,-1)
			axis_latched = false
			_track(start_cell)
		elif pointer==id:
			if _inside(pos) and not ev.canceled:
				_track(_cell(pos))
				_release()
			_cancel_drag()
		else:
			return
	elif pointer==id:
		_track(_cell(pos).clamp(Vector2i.ZERO,board.grid-Vector2i.ONE))
	else:
		return
	get_viewport().set_input_as_handled()

func _draw() -> void:
	if board==null or board.filming or pointer==-2:
		return
	var tint := Color("#f4df9a")
	if tool=="change_terrain":
		var path := _path()
		var prev: Vector2 = board.cell_position(path[0])
		for pt in path:
			var at: Vector2 = board.cell_position(pt)
			draw_line(prev,at,Color(tint,.62),maxf(4.,board.cell_size*.65))
			prev = at
		draw_circle(prev,maxf(3.,board.cell_size*.32),tint)
	else:
		var r := _region(pointer_cell)
		var box := Rect2(board.map_origin+Vector2(r.position)*board.cell_size,Vector2(r.size)*board.cell_size).intersection(board.view_rect)
		draw_rect(box,Color(tint,.13))
		draw_rect(box,tint,false,2.)
