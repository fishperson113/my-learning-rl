extends SceneTree

func _initialize() -> void:
	call_deferred("check")

func click_at(pos: Vector2, touch: bool) -> void:
	for pressed in [true,false]:
		var ev
		if touch:
			ev = InputEventScreenTouch.new()
			ev.index = 0
		else:
			ev = InputEventMouseButton.new()
			ev.button_index = MOUSE_BUTTON_LEFT
		ev.position = pos
		ev.pressed = pressed
		root.push_input(ev,true)

func click_button(button: Button) -> void:
	click_at(button.get_global_transform_with_canvas() * (button.size*.5),false)

func check() -> void:
	var game = load("res://runtime/replay_game.gd").new()
	root.add_child(game)
	var deadline := Time.get_ticks_msec()+45000
	while not game.player_tools and Time.get_ticks_msec()<deadline:
		await process_frame
	if not game.player_tools:
		push_error("live board missing")
		quit(1)
		return
	var tools = game.player_tools
	var manual_button: Button = tools.mode_buttons[1]
	var touch := InputEventScreenTouch.new()
	touch.index = 0
	touch.position = manual_button.get_global_transform_with_canvas() * (manual_button.size*.5)
	touch.pressed = true
	root.push_input(touch,true)
	await create_timer(.65).timeout
	if not game.board.touch_tip.visible or tools.manual:
		push_error("Holding a HUD icon should explain it without activating it")
		quit(1)
		return
	touch.pressed = false
	root.push_input(touch,true)
	if tools.manual or game.board.touch_tip.visible:
		quit(1)
		return
	click_at(touch.position,true)
	if not tools.manual or tools.hotbar.size()!=9:
		push_error("manual hotbar unavailable")
		quit(1)
		return
	click_button(tools.hotbar.change_terrain)
	await process_frame
	await RenderingServer.frame_post_draw
	var output := OS.get_environment("TD_HOTBAR_SCREENSHOT")
	if not output.is_empty():
		root.get_texture().get_image().save_png(output)
	click_button(tools.menu.get_child(0))
	var board = game.board
	click_at(board.get_global_transform_with_canvas()*Vector2(500,290),true)
	if not tools.waiting:
		push_error("touch order not queued")
		quit(1)
		return
	while tools.waiting and Time.get_ticks_msec()<deadline:
		await process_frame
	print("Manual feedback ",tools.hint.text)
	if tools.waiting or game.live.finished or not tools.hint.text.begins_with("Đã thi triển"):
		quit(1)
		return
	click_button(tools.hotbar.call_rain)
	click_at(board.get_global_transform_with_canvas()*Vector2(500,290),true)
	if not tools.waiting:
		push_error("Rain touch did not submit")
		quit(1)
		return
	while tools.waiting and Time.get_ticks_msec()<deadline:
		await process_frame
	if tools.waiting or not tools.hint.text.begins_with("Đã thi triển"):
		push_error("Rain failed: "+tools.hint.text)
		quit(1)
		return
	click_button(tools.mode_buttons[0])
	if tools.manual or tools.hotbar.change_terrain.visible:
		quit(1)
		return
	print("Live Auto Manual Auto passed")
	quit()
