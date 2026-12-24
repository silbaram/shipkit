# Compare the actual opening view, then isolate each body at a fixed distance in radii.
# Run in the default prototype at 1280 x 720, with --disable-vsync -- --flight=fighter_01.
extends SceneTree

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	var game = load("res://main.tscn").instantiate()
	root.add_child(game)
	for i in 12:
		await RenderingServer.frame_post_draw
	if not game.pilot or not game.bodies or game.bodies.seeded or root.size != Vector2i(1280,720):
		push_error("Use the default system, 1280x720 and --flight=fighter_01")
		quit(1)
		return
	game.set_process(false)
	game.camrig.set_process(false)
	game.fleet.hide()
	game.fx.hide()
	game.ui.hide()
	var camera: Camera3D = game.camrig.cam
	var system = game.bodies
	system.set_process(false)
	system.planet_orbits = false
	for scene in ["opening","terran","gas","horizon"]:
		system.seek(0.0)
		if scene != "opening":
			var target = system.get_node("terran" if scene == "horizon" else scene)
			for b in system.get_children():
				b.visible = b == target
			var origin: Vector3 = target.global_position
			var radius: float = target.radius_m
			if scene == "horizon":
				camera.global_position = origin + Vector3.UP*radius*1.05
				camera.global_basis = Basis(Vector3.RIGHT,deg_to_rad(-12.0))
			else:
				camera.look_at_from_position(origin + Vector3.BACK*radius*2.8,origin,Vector3.UP)
		var times: Array[float] = []
		var last := Time.get_ticks_usec()
		for frame in 144:
			system.seek(frame / 60.0)
			await RenderingServer.frame_post_draw
			var now := Time.get_ticks_usec()
			if frame >= 24:
				times.append((now-last)*0.001)
			last = now
		times.sort()
		print("PLANET ",scene," median_ms ",times[59]," p95_ms ",times[113])
	quit()
