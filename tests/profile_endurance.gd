extends "profile_battle.gd"
# Repeat complete 50v50 battles in one renderer process. Keep each camera
# fixed: a spectator tour would change the workload every 10 or 20 seconds.
const SCENES := ["watch50", "close50", "command50"]
var cycles := 2
var baseline := {}
var menu_nodes := 0
var menu_orphans := 0

func run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--cycles="):
			cycles = arg.trim_prefix("--cycles=").to_int()
	if cycles < 1 or not await setup_game():
		push_error("Expected a rendered game and a positive --cycles count")
		quit(1)
		return
	print("ENDURANCE ", JSON.stringify({"cycles":cycles, "samples":samples, "seed":game.seed_i,
			"size":str(root.size), "pid":OS.get_process_id()}))
	for cycle in range(1, cycles + 1):
		for scene in SCENES:
			if not await play_round(scene, cycle):
				push_error("Incomplete or unstable battle %s cycle %d" % [scene, cycle])
				quit(1)
				return
	print("ENDURANCE OK ", cycles * SCENES.size())
	quit()

func counters() -> Dictionary:
	return {
		"wall_ms":Time.get_ticks_msec(), "nodes":get_node_count(),
		"orphans":int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)),
		"objects":int(Performance.get_monitor(Performance.OBJECT_COUNT)),
		"resources":int(Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT)),
		"static_bytes":OS.get_static_memory_usage(),
		"video_bytes":int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)),
	}

func play_round(scene: String, cycle: int) -> bool:
	if not prepare(scene) or game.result != "":
		return false
	game.tracking.release()
	var camera: Transform3D = game.camrig.cam.global_transform
	var fleet: WeakRef = weakref(game.fleet)
	var effects: WeakRef = weakref(game.fx)
	var ship: WeakRef = weakref(game.ships[0][0])
	var frames := PackedInt64Array()
	var updates := PackedInt64Array()
	var draws := PackedInt64Array()
	var previous := 0
	var step := 0
	var begin: float = game.time
	while game.result == "":
		await process_frame
		var start := Time.get_ticks_usec()
		game._process(game.STEP)
		var elapsed := Time.get_ticks_usec() - start
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		if step >= WARMUP:
			frames.append(now - previous)
			updates.append(elapsed)
			draws.append(int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
		elif step == WARMUP - 1:
			begin = game.time
		previous = now
		step += 1
		if step > ceili(game.limit / game.STEP) + 1 or not camera.is_equal_approx(game.camrig.cam.global_transform):
			return false
	if frames.is_empty() or draws.has(0):
		return false
	# Sorting and printing between windows would inflate the next frame.
	for i in range(0, frames.size(), samples):
		var end := mini(i + samples, frames.size())
		report_window(scene, cycle, begin + i * game.STEP, frames.slice(i, end),
				updates.slice(i, end), draws.slice(i, end))
	var outcome := [game.result, step, battle_state()]
	var end_row := counters()
	end_row.merge({"scene":scene, "cycle":cycle, "seconds":game.time, "outcome":outcome})
	print("BATTLE ", JSON.stringify(end_row))
	if baseline.has(scene) and baseline[scene] != outcome:
		push_error("Battle result, duration or surviving ships changed")
		return false
	baseline[scene] = outcome
	game._to_menu()
	# Drain queued frees, audio voices and deferred render work before sampling.
	await create_timer(0.5).timeout
	await RenderingServer.frame_post_draw
	var menu := counters()
	menu.merge({"scene":scene, "cycle":cycle})
	print("MENU ", JSON.stringify(menu))
	if menu_nodes == 0:
		menu_nodes = menu.nodes
		menu_orphans = menu.orphans
	if fleet.get_ref() or effects.get_ref() or ship.get_ref() or menu.nodes != menu_nodes or menu.orphans != menu_orphans:
		push_error("Battle objects or extra nodes remain after returning to the menu")
		return false
	return true

func report_window(scene: String, cycle: int, start: float, frames: PackedInt64Array,
		updates: PackedInt64Array, draws: PackedInt64Array) -> void:
	var count := frames.size()
	var slow := 0
	var calls := 0
	for i in count:
		if frames[i] > 1000000.0 / 60.0:
			slow += 1
		calls += draws[i]
	frames.sort()
	updates.sort()
	var p95 := ceili(count * 0.95) - 1
	print("WINDOW ", JSON.stringify({
		"scene":scene, "cycle":cycle, "start_s":snappedf(start, 0.001), "frames":count,
		"p50_ms":frames[count / 2] / 1000.0, "p95_ms":frames[p95] / 1000.0,
		"p99_ms":frames[ceili(count * 0.99) - 1] / 1000.0, "max_ms":frames[-1] / 1000.0,
		"update_p95_ms":updates[p95] / 1000.0, "slow":slow, "draws":snappedf(float(calls) / count, 0.1),
	}))
