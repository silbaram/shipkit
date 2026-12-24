extends SceneTree
# Run against an imported prototype, including the pre-21 template. Keep the
# real HUD and sounds enabled. One fixed simulation step per rendered frame
# lets different builds sample the same actions irrespective of their FPS.
const WARMUP := 90
var game
var samples := 240
var folder := ""

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--profile-dir="):
			folder = arg.trim_prefix("--profile-dir=")
		elif arg.begins_with("--samples="):
			samples = arg.trim_prefix("--samples=").to_int()
	if samples < 1 or DisplayServer.get_name() == "headless":
		push_error("Battle profiling requires a renderer and a positive --samples count")
		quit(1)
		return
	if folder != "" and DirAccess.make_dir_recursive_absolute(folder) != OK:
		push_error("Cannot create " + folder)
		quit(1)
		return
	call_deferred("run")

func setup_game() -> bool:
	await RenderingServer.frame_post_draw
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	game.set_process(false)
	game.camrig.set_process(false)
	if game.auto or game.flight_file != "" or game.kinds.is_empty():
		push_error("Use an imported game pack without --auto or --flight")
		return false
	Engine.max_fps = 0
	game.speed = 1.0
	return true

func run() -> void:
	if not await setup_game():
		quit(1)
		return
	for scene in ["command25", "command50", "watch25", "watch50", "close50", "flight"]:
		if not await measure(scene):
			quit(1)
			return
		game._to_menu()
		await process_frame
		await RenderingServer.frame_post_draw
	# Let the audio thread release stopped voices before shutting down.
	await create_timer(0.25).timeout
	quit()

func prepare(scene: String) -> bool:
	var rig = game.camrig
	seed(game.seed_i) # Visual camera shake uses the global RNG.
	game.size = "small" if scene.ends_with("25") else "large"
	game.watch = scene.begins_with("watch") or scene == "close50"
	if scene == "flight":
		game._start_flight()
		if not game.pilot:
			return false
		game.pilot.manual = false
		game.pilot.stick.z = 1.0
		rig.yaw_off = 45.0
		return true
	game._start()
	var count := 25 if game.size == "small" else 50
	if game.ships[0].size() != count or game.ships[1].size() != count:
		return false
	rig.yaw = -22.0
	rig.pitch = 42.0
	rig.look(Vector3.ZERO if game.watch else Vector3(0, 0, 520), 240.0 if scene == "close50" else 1350.0)
	rig.snap()
	if not game.watch:
		game.selected.assign(game.ships[0])
		game._command(rig.cam.unproject_position(Vector3(0, 0, -400)))
		if not game.selected.all(func(ship): return ship.order == "move"):
			return false
	for i in (540 if game.watch else 120):
		game._step(game.STEP)
	return true

func battle_state() -> int:
	var state := []
	for side in game.ships:
		for ship in side:
			state.append([ship.file, ship.position, ship.hp, ship.shots_fired, ship.dealt])
	return hash(state)

func measure(scene: String) -> bool:
	if not prepare(scene):
		push_error("Cannot create scenario " + scene)
		return false
	var frames := PackedFloat64Array()
	var updates := PackedFloat64Array()
	var draws := 0.0
	var previous := 0
	for i in WARMUP + samples:
		await process_frame
		var start := Time.get_ticks_usec()
		game._process(game.STEP)
		if game.flight:
			game.camrig._process(game.STEP)
		var elapsed := Time.get_ticks_usec() - start
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		if i >= WARMUP:
			frames.append((now - previous) / 1000.0)
			updates.append(elapsed / 1000.0)
			draws += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
		previous = now
	if game.result != "" or draws <= 0:
		push_error("Incomplete scenario " + scene)
		return false
	frames.sort()
	updates.sort()
	print("FRAME ", JSON.stringify({
		"scene": scene, "seed": game.seed_i, "size": str(root.size), "samples": samples,
		"state": battle_state(), "p50_ms": frames[samples / 2], "p95_ms": frames[ceili(samples * 0.95) - 1],
		"update_ms": updates[samples / 2], "draws": snappedf(draws / samples, 0.1),
	}))
	# Readback stalls the renderer. Keep it outside the timed section.
	if folder != "":
		var path := folder.path_join(scene + ".png")
		if root.get_texture().get_image().save_png(path) != OK:
			push_error("Could not save " + path)
			return false
	return true
