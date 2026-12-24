extends SceneTree
# Inspect a flight in the real renderer. The second pass isolates the hull
# and its FAR sibling without changing their ranges, LODs or visibility parent.
const PROBE_LAYER := 1 << 18
const SWEEP := [0.10, 0.30, 0.50, 0.90, 0.98, 1.00, 1.02, 1.10, 1.25, 1.02, 1.00, 0.98, 0.90, 0.75]
var game
var battles := false
var folder := ""
var names := PackedStringArray(["battleship_01", "battleship_03", "corvette_03"])
var failures := 0

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
		elif arg.begins_with("--ships="):
			names = arg.trim_prefix("--ships=").split(",", false)
		elif arg == "--battles":
			battles = true
	if DisplayServer.get_name() == "headless" or names.is_empty():
		push_error("Ship LOD inspection needs a renderer and at least one ship")
		quit(1)
		return
	if folder != "" and DirAccess.make_dir_recursive_absolute(folder) != OK:
		push_error("Cannot create " + folder)
		quit(1)
		return
	run.call_deferred()

func check(ok: bool, label: String) -> void:
	if not ok:
		push_error(label)
		failures += 1

func frame(target: Node3D, distance: float, yaw: float, pitch: float) -> Image:
	var rig = game.camrig
	rig.yaw = yaw
	rig.pitch = pitch
	rig.look(target.position, distance)
	rig.snap()
	game._process(0.0)
	for i in 4:
		await RenderingServer.frame_post_draw
	return root.get_texture().get_image()

func colour(value: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = value
	return mat

func pixels(image: Image) -> Vector2i:
	var centre := image.get_size() / 2
	var result := Vector2i.ZERO
	var half := mini(90, mini(centre.x, centre.y))
	for y in range(centre.y - half, centre.y + half):
		for x in range(centre.x - half, centre.x + half):
			var c := image.get_pixel(x, y)
			if c.r > 0.5 and c.g < 0.2:
				result.x += 1
			elif c.g > 0.5 and c.r < 0.2:
				result.y += 1
	return result

func inspect(id: String) -> void:
	var index: int = game.catalog.find_custom(func(e): return e[2][0] == id + ".glb")
	if index < 0:
		check(false, "Missing ship " + id)
		return
	game.pick = index
	game._start_flight()
	if game.pilot and game.pilot.file == id + ".glb":
		await probe(game.pilot, "flight")
	else:
		check(false, "Cannot start flight " + id)
	game._to_menu()
	await process_frame

func inspect_battle(size: String, count: int) -> void:
	game.size = size
	game.watch = true
	game._start()
	if game.ships[0].size() != count or game.ships[1].size() != count:
		check(false, "Incomplete battle " + size)
	else:
		for i in 540:
			game._step(game.STEP)
		var index: int = game.ships[0].find_custom(func(ship): return ship.role == "battleship" and ship.alive)
		if index >= 0:
			await probe(game.ships[0][index], "battle" + str(count))
		else:
			check(false, "No live battleship in " + size)
	game._to_menu()
	await process_frame

func probe(ship, scene: String) -> void:
	game.ui.visible = false
	var id := str(ship.file).get_basename()
	var hull := ship.mesh as MeshInstance3D
	var far := ship.model.find_child(id + "_FAR", true, false) as MeshInstance3D
	if not hull or not far:
		check(false, id + " missing hull or FAR")
		return
	var cut: float = far.visibility_range_begin
	check(cut > 0 and is_equal_approx(cut, ship.far_m), id + " FAR distance")
	if folder != "":
		var prefix := id if scene == "flight" else scene + "_" + id
		for shot in [["side", 1.12 * ship.length, 90.0, 0.0], ["opposite", 1.12 * ship.length, -90.0, 0.0],
				["aft_quarter", 1.12 * ship.length, 78.0, 0.0], ["bow_quarter", 1.12 * ship.length, 102.0, 0.0],
				["stern", 1.3 * ship.length, 24.0, 14.0],
				["mid", 4.0 * ship.length, 58.0, 35.0], ["near_cut", 0.90 * cut, 58.0, 35.0],
				["far", 1.10 * cut, 58.0, 35.0]]:
			var image := await frame(ship, shot[1], shot[2], shot[3])
			var path := folder.path_join(prefix + "_" + str(shot[0]) + ".png")
			check(image.save_png(path) == OK, path)
	var cam: Camera3D = game.camrig.cam
	var layers := cam.cull_mask
	var env := cam.environment
	cam.environment = Environment.new()
	cam.environment.background_mode = Environment.BG_COLOR
	cam.environment.background_color = Color.BLACK
	cam.cull_mask = PROBE_LAYER
	hull.layers = PROBE_LAYER
	far.layers = PROBE_LAYER
	hull.material_override = colour(Color.RED)
	far.material_override = colour(Color.GREEN)
	var states := ""
	var areas := []
	var primitives := []
	var expect_far := false
	for factor in SWEEP:
		var shot := await frame(ship, cut * factor, 58.0, 35.0)
		primitives.append(root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME))
		var counts := pixels(shot)
		var tag := "%s at %.2f × FAR" % [id, factor]
		check((counts.x > 0) != (counts.y > 0), tag + " missing or double hull " + str(counts))
		# Inside the 5% margin, the previous representation should persist.
		if factor <= 0.90:
			expect_far = false
		elif factor >= 1.10:
			expect_far = true
		check((counts.y > 0) == expect_far, tag + " incorrect hysteresis")
		states += "H" if counts.x > 0 else "F"
		areas.append(counts.x + counts.y)
	check(states.count("HF") == 1 and states.count("FH") == 1, id + " oscillating transition " + states)
	print("LOD ", JSON.stringify({"id": id, "scene": scene, "distance": cut, "states": states, "pixels": areas,
			"factors": SWEEP, "primitives": primitives}))
	cam.cull_mask = layers
	cam.environment = env

func run() -> void:
	await RenderingServer.frame_post_draw
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	game.set_process(false)
	game.camrig.set_process(false)
	game.targets_on = false
	for id in names:
		await inspect(id)
	if battles:
		await inspect_battle("small", 25)
		await inspect_battle("large", 50)
		# Allow the audio thread to release stopped battle voices before exit.
		await create_timer(0.25).timeout
	print("SHIP LOD failures ", failures)
	quit(1 if failures else 0)
