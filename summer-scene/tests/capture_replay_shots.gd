extends SceneTree
## TD_SHOT_LIST points to JSON with replay paths, camera cells and frame counts.

func _initialize() -> void:
	call_deferred("capture")

func capture() -> void:
	var manifest := OS.get_environment("TD_SHOT_LIST")
	var folder := manifest.get_base_dir()
	var shots: Array = JSON.parse_string(FileAccess.get_file_as_string(manifest))
	var number := 0
	for shot in shots:
		var game = load("res://runtime/replay_game.gd").new()
		game.replay_path = folder.path_join(shot.replay + ".jsonl")
		root.add_child(game)
		game.set_process(false)
		if not game.board:
			quit(1)
			return
		var board = game.board
		if shot.has("tree_lifecycle"):
			board.batch.palette.set_shader_parameter("show_tree_lifecycle",bool(shot.tree_lifecycle))
		game.colour_pass.visible = shot.get("palette",true)
		if shot.has("texture_depth"):
			board.ground_material.set_shader_parameter("texture_depth", float(shot.texture_depth))
		board.set_filming(true)
		board.set_directing(false)
		var center := Vector2(shot.x + .5, shot.y + .5)
		board.zoom = float(shot.scale) / board.fit_cell
		board.view_offset = (Vector2(board.grid) * .5 - center) * float(shot.scale)
		board._layout_map()
		for i in int(shot.frames):
			var moment := float(shot.start) + i * float(shot.rate) / 24.
			var tick := floori(moment)
			if i == 0 or tick != game.current_tick:
				game._show_tick(tick, true)
			if shot.get("follow_front",false):
				var weather: Dictionary = board.current_frame.weather
				var c: Array = weather.storm_center
				var prev: Array = weather.get("storm_from",c)
				var focus := Vector2(prev[0],prev[1]).lerp(Vector2(c[0],c[1]),fmod(moment,1.))+Vector2(.5,-.55)
				board.view_offset = (Vector2(board.grid)*.5-focus)*float(shot.scale)
				board._layout_map()
			var seconds: float = moment / game.clock.ticks_per_second
			board.set_playback(fmod(moment, 1.), seconds, true, 1.)
			game.effects.map_view = board.view_rect
			game.effects.size_on_map = board.cell_size * 1.55
			game.effects.hud_cover = board.hud_cover()
			game.effects.present(seconds)
			game.power_cue.present(seconds)
			for cast in game.prior_casts:
				cast.present(seconds)
			game._update_carried_slots()
			await process_frame
			await RenderingServer.frame_post_draw
			var error := root.get_texture().get_image().save_png(folder.path_join("frames/%05d.png" % number))
			if error != OK:
				quit(1)
				return
			number += 1
		game.free()
	print("Recorded ", number, " frames")
	quit()
