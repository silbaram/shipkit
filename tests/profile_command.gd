extends "profile_battle.gd"
# Fixed 50v50 command opening. Time the existing drawing callbacks without
# adding counters to the game or disabling any part of the renderer.
const OPENING := 1800

class TimedOverlay:
	extends "res://overlay.gd"
	var draw_us := 0

	func _draw() -> void:
		var start := Time.get_ticks_usec()
		super._draw()
		draw_us += Time.get_ticks_usec() - start

class TimedHud:
	extends "res://ui/battle_hud.gd"
	var draw_us := 0

	func _draw() -> void:
		var start := Time.get_ticks_usec()
		super._draw()
		draw_us += Time.get_ticks_usec() - start

func run() -> void:
	if not await setup_game():
		quit(1)
		return
	game.overlay.set_script(TimedOverlay)
	game.overlay.game = game
	game.battle_hud.set_script(TimedHud)
	if not prepare("command50"):
		push_error("Cannot prepare 50v50 command")
		quit(1)
		return
	var times := {"frame":[], "update":[], "overlay":[], "hud":[], "render":[], "other":[]}
	var draws := PackedInt64Array()
	var previous := 0
	var first := 0.0
	for i in WARMUP + OPENING:
		await process_frame
		game.overlay.draw_us = 0
		game.battle_hud.draw_us = 0
		var start := Time.get_ticks_usec()
		game._process(game.STEP)
		var update := Time.get_ticks_usec() - start
		await RenderingServer.frame_pre_draw
		var pre := Time.get_ticks_usec()
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		if i >= WARMUP:
			var ui: int = game.overlay.draw_us + game.battle_hud.draw_us
			times.frame.append(now - previous)
			times.update.append(update)
			times.overlay.append(game.overlay.draw_us)
			times.hud.append(game.battle_hud.draw_us)
			# The render interval includes submission and waits, not just GPU work.
			times.render.append(now - pre)
			times.other.append(pre - previous - update - ui)
			draws.append(int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
		elif i == WARMUP - 1:
			first = game.time
		previous = now
	if game.result != "" or draws.has(0) or times.overlay.max() <= 0 or times.hud.max() <= 0 or times.other.min() < 0:
		push_error("Missing frames or UI timings")
		quit(1)
		return
	# Keep sorting, log writes and readback outside the measured frames.
	for i in range(0, OPENING, samples):
		var end := i + mini(samples, OPENING - i)
		var row := {"start_s":snappedf(first + game.STEP * i, 0.001), "frames":end - i}
		var calls := 0
		var slow := 0
		for j in range(i, end):
			calls += draws[j]
			if times.frame[j] > 1000000.0 / 60.0:
				slow += 1
		row.draws = snappedf(float(calls) / (end - i), 0.1)
		row.slow = slow
		for phase in times:
			var values: Array = times[phase].slice(i, end)
			values.sort()
			row[phase] = [values[values.size()/2] / 1000.0, values[ceili(values.size()*0.95)-1] / 1000.0]
		print("COMMAND ", JSON.stringify(row))
	print("COMMAND END ", battle_state())
	game._to_menu()
	await create_timer(0.25).timeout
	quit()
