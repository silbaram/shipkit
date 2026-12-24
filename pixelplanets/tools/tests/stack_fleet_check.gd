# Run in a standard 30-ship stack game with a GPU and --disable-vsync.
extends SceneTree

var failures := 0

func _initialize():
	_check.call_deferred()

func _check():
	var vp := SubViewport.new()
	vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	await _visibility(vp)
	var sun := DirectionalLight2D.new()
	sun.height = 0.6
	sun.rotation = -PI / 4
	vp.add_child(sun)
	var index = JSON.parse_string(FileAccess.get_file_as_string("res://fleet/ships.json"))
	for count in [50, 100]:
		for models in [1, index.ships.size()]:
			for trial in 2:
				await _profile(vp, index.ships.slice(0, models), count, trial)
	print("STACK FLEET failures ", failures)
	quit(0 if failures == 0 else 1)

func _read(vp: SubViewport) -> Image:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	return vp.get_texture().get_image()

func _visibility(vp: SubViewport):
	vp.size = Vector2i(480, 160)
	var fighters := []
	for i in 3:
		var ship = load("res://fleet/fighter_0%d.tscn" % (i + 1)).instantiate()
		ship.position = Vector2(i * 160 + 80, 80)
		vp.add_child(ship)
		fighters.append(ship)
		if ship.faction != ["vanguard", "corsair", "sovereign"][i]:
			failures += 1
	# With no sun the ambient shader cannot light a pixel above 0.53.
	# Sweep past the rear where the engine cores must remain visible.
	var sampled := 0
	for factor in [1, 2, 4]:
		for ship in fighters:
			ship.scale = Vector2.ONE * factor
		var dark := [0, 0, 0]
		for angle in range(225, 316):
			for ship in fighters:
				ship.heading = deg_to_rad(angle)
			var image := await _read(vp)
			for i in 3:
				var ship = fighters[i]
				for key in ship.sockets:
					if not key.begins_with("socket_engine_"):
						continue
					var cores := 0
					sampled += 1
					var p := Vector2i(ship.to_global(ship.socket_position(key)).floor())
					for dx in range(-1, 2):
						for dy in range(-1, 2):
							var pixel := image.get_pixelv(p + Vector2i(dx, dy))
							if pixel.a > 0.9 and pixel.v > 0.53:
								cores += 1
					if not cores:
						dark[i] += 1
		print("EXHAUST ", factor, "x dark nozzles ", dark)
		for missing in dark:
			failures += missing
	print("EXHAUST samples ", sampled)
	if sampled == 0:
		failures += 1
	for ship in fighters:
		ship.self_modulate = Color.WHITE
	var full := await _read(vp)
	for ship in fighters:
		ship.self_modulate = Color(1, 1, 1, 0.5)
	var faded := await _read(vp)
	var pixels := 0
	for y in vp.size.y:
		for x in vp.size.x:
			if full.get_pixel(x, y).a > 0.95:
				pixels += 1
				if absf(faded.get_pixel(x, y).a - 0.5) > 0.01:
					failures += 1
	for ship in fighters:
		ship.self_modulate = Color(1, 0.1, 0.1)
	var hit := await _read(vp)
	for ship in fighters:
		ship.self_modulate = Color(1, 1, 1, 0)
	var hidden := await _read(vp)
	for ship in fighters:
		ship.self_modulate = Color.WHITE
	var restored := await _read(vp)
	if full.get_data() != restored.get_data():
		push_error("A previous CanvasGroup rectangle survived a fade")
		failures += 1
	if not pixels or hit.get_data() == full.get_data() or hidden.get_used_rect().has_area():
		failures += 1
	print("TINT pixels ", pixels, " hidden ", hidden.get_used_rect().size)
	for ship in fighters:
		ship.free()

func _profile(vp: SubViewport, entries: Array, count: int, trial: int):
	vp.size = Vector2i(1920, 1080)
	vp.canvas_transform = Transform2D.IDENTITY.scaled(Vector2(2, 2))
	var ships := []
	var meshes := {}
	var materials := {}
	for i in count:
		var ship = load("res://fleet/" + entries[i % entries.size()].scene).instantiate()
		ship.position = Vector2(48 + 96 * (i % 10), (0.5 + (i / 10)) * 5400.0 / count)
		vp.add_child(ship)
		ships.append(ship)
		meshes[ship.hull.mesh.get_instance_id()] = true
		materials[ship.lit.get_instance_id()] = true
	if meshes.size() != entries.size() or materials.size() != count:
		failures += 1
	var intervals := []
	var calls := []
	var last := Time.get_ticks_usec()
	for frame in 420:
		for i in count:
			ships[i].heading = i * 0.2 + frame * 0.012
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		if frame >= 120:
			intervals.append(now - last)
			calls.append(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		last = now
	intervals.sort()
	calls.sort()
	if calls[150] > count + 2:
		push_error("Opaque ships should not use the extra composite pass")
		failures += 1
	print("FLEET ", count, " ships ", meshes.size(), " meshes run ", trial,
			" median_us ", intervals[150], " p95_us ", intervals[284], " calls ", calls[150])
	for ship in ships:
		ship.free()
	await process_frame
