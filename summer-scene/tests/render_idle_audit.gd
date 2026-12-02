extends SceneTree
func _initialize():
	call_deferred("run")

func run():
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for tick in [0,99]:
		var game = load("res://runtime/replay_game.gd").new()
		game.replay_path = OS.get_environment("TEMP").path_join("td-audit-%d.jsonl" % tick)
		root.add_child(game)
		game.set_process(false)
		for entities in [false,true]:
			game.board.show_entities = entities
			var elapsed: Array = []
			var start = Time.get_ticks_usec()
			for i in 72:
				game.board.playback_seconds = i/60.0
				game.board.queue_redraw()
				await process_frame
				var now = Time.get_ticks_usec()
				if i >= 12:
					elapsed.append((now-start)/1000.0)
				start = now
			elapsed.sort()
			print("RESULT tick=%d entities=%s median_ms=%.2f p95_ms=%.2f" % [tick,entities,elapsed[30],elapsed[56]])
		game.free()
	quit()
