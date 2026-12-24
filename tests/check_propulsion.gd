extends "battle_scene.gd"
# Use the normal 60 Hz simulation and recorded camera poses. Only the held
# controls are supplied by the test; the ship steers and accelerates itself.
func fly(steps: int, throttle: float, turn := 0.0, climb := 0.0) -> void:
	game.pilot.stick = Vector3(turn, climb, throttle)
	for i in steps:
		game._step(game.STEP)

func view(label: String, angle := 55.0, pitch := 22.0, lengths := 2.65) -> Image:
	var sh = game.pilot
	var rig = game.camrig
	rig.yaw = rad_to_deg(sh.yaw) + angle
	rig.pitch = pitch
	rig.look(sh.position + sh.basis.z * sh.length * 0.45, sh.length * lengths)
	rig.snap()
	game._process(0.0)
	await picture(label)
	return root.get_texture().get_image()

func added_pixels(active: Image) -> int:
	# Keep the camera, lamps, velocity and hull frozen, hide just the new batch.
	game.propulsion.hide()
	for i in 3:
		await RenderingServer.frame_post_draw
	var base := root.get_texture().get_image()
	game.propulsion.show()
	var mid := base.get_size() / 2
	var hits := 0
	for y in range(mid.y - 130, mid.y + 180):
		for x in range(mid.x - 330, mid.x + 90):
			var a := active.get_pixel(x, y)
			var b := base.get_pixel(x, y)
			if a.get_luminance() - b.get_luminance() > 0.12:
				hits += 1
	return hits

func check_lengths(sh, expected: float) -> void:
	# Sum the actual rendered segments of each fighter ribbon, including its
	# partial final segment. The two nozzles can travel different arcs.
	var mm: MultiMesh = game.propulsion.multimesh
	var lengths: Array[float] = []
	for i in mm.visible_instance_count:
		var data := mm.get_instance_custom_data(i)
		var span: float = mm.get_instance_transform(i).basis.z.length() / sh.length
		if data.r < 1.5:
			if data.r > 0.5:
				check(span <= 0.241, "compact nozzle jet")
			continue
		if data.r < 2.001:
			lengths.append(0.0)
		lengths[-1] += span
	check(lengths.size() == sh.wake.tracers.size(), "each nozzle trail drawn")
	for length in lengths:
		check(absf(length - expected) < 0.005, "trail length in hulls: " + str(length))
	print("TRAIL hull lengths ", lengths, " ship length ", sh.length)

func check_emitters(sh, sockets: Array) -> void:
	# Read the final draw transforms so a displaced or swapped glow cannot
	# pass just because the wake stored the right local transforms.
	var mm: MultiMesh = game.propulsion.multimesh
	check(mm.visible_instance_count >= 2 * sockets.size(), sh.file + " every nozzle lit")
	for j in sockets.size():
		var socket := sockets[j] as Node3D
		for k in 2:
			var index := 2 * j + k
			var pose := mm.get_instance_transform(index)
			var data := mm.get_instance_custom_data(index)
			check(pose.origin.distance_to(socket.global_position) < 0.001, sh.file + " emitter centre")
			check(pose.basis.z.normalized().dot(socket.global_basis.z.normalized()) > 0.999, sh.file + " emitter axis")
			check(data.g > 0.0, sh.file + " lit emitter")
			if k == 0:
				check(is_equal_approx(data.r, 1.0) and pose.basis.z.length() <= sh.length * 0.241, sh.file + " short jet")
			else:
				check(is_zero_approx(data.r), sh.file + " nozzle glow")

func check_brake_response(sh) -> void:
	fly(24, 1.0)
	await view("06_cruise")
	var mm: MultiMesh = game.propulsion.multimesh
	var last_power: float = sh.wake.power
	var last_reach := mm.get_instance_transform(0).basis.z.length()
	var last_trail := INF
	for tick in range(1, 7):
		fly(1, -0.3)
		if tick in [1, 3, 6]:
			await view("06_brake_" + str(tick))
		else:
			game._process(0.0)
		var reach := mm.get_instance_transform(0).basis.z.length()
		var trail := 0.0
		for i in range(2 * sh.wake.offsets.size(), mm.visible_instance_count):
			trail += mm.get_instance_transform(i).basis.z.length()
		check(sh.wake.power < last_power and last_power - sh.wake.power < 0.20, "gradual brake")
		check(reach < last_reach and reach > 0.0, "jet retracts at nozzle")
		check(trail < last_trail and (trail > 0.0) == (tick < 6), "trail retracts before cutoff")
		last_power = sh.wake.power
		last_reach = reach
		last_trail = trail
		if tick == 3:
			game.paused = true
			game._process(0.8)
			check(sh.wake.power == last_power and sh.wake.poses.size() > 0, "pause freezes braking")
			game.paused = false
	check(sh.wake.poses.is_empty() and sh.wake.power < 0.20, "brake clears history within 100 ms")
	for tick in range(1, 7):
		fly(1, 1.0)
		check(sh.wake.power > last_power and sh.wake.power - last_power < 0.20, "gradual relight")
		last_power = sh.wake.power
	await view("06_relight")
	check(sh.wake.power > 0.8 and sh.wake.poses.size() <= 3, "relight uses only fresh positions")
	check(mm.visible_instance_count > 2 * sh.wake.offsets.size(), "new trail after relight")

func check_catalog() -> void:
	var total := 0
	var looks := {}
	for i in game.catalog.size():
		game.pick = i
		game._fly(game.catalog[i], Vector3.ZERO, 0.0, 0.0)
		var sh = game.pilot
		var sockets: Array = sh.mesh.find_children("socket_engine_*", "Node3D", true, false)
		check(sh.wake.offsets.size() == sockets.size(), sh.file + " sockets")
		check(sh.wake.tracers.size() <= 2 and sh.wake.poses.is_empty(), sh.file + " fresh trails")
		check(sockets.size() == game.info[sh.file].sockets.engine, sh.file + " catalog count")
		total += sockets.size()
		looks[sh.look] = true
		for j in sockets.size():
			var p: Vector3 = sh.global_transform * sh.wake.offsets[j]
			var axis: Vector3 = sh.global_basis * sh.wake.axes[j]
			check(p.distance_to(sockets[j].global_position) < 0.001, sh.file + " nozzle origin")
			check(axis.dot(sh.global_basis.z) > 0.9, sh.file + " stern direction")
		if sh.file in ["fighter_02.glb", "fighter_03.glb", "frigate_01.glb", "battleship_01.glb", "battleship_03.glb"]:
			await view("idle_" + sh.file.get_basename(), 10.0, 8.0, 1.12)
			fly(100 if sh.role == "fighter" else 160, 1.0)
			await view("engine_" + sh.file.get_basename(), 44.0, 21.0, 2.4)
			check_emitters(sh, sockets)
			var tint: Color = game.propulsion.multimesh.get_instance_color(0)
			var want: Color = sh.SHOT[sh.look]
			check(absf(tint.r - want.r) + absf(tint.b - want.b) < 0.025, "faction tint")
			await view("stern_" + sh.file.get_basename(), 10.0, 8.0, 1.12)
			check_emitters(sh, sockets)
	print("ENGINES ", game.catalog.size(), " ships / ", total, " sockets")
	check(looks.size() == 3, "all factions")

func check_battle() -> void:
	game._to_menu()
	game.size = "large"
	game._start()
	var sh = game.ships[0][0]
	sh.order_move(sh.position + Vector3.FORWARD * 400)
	for i in 90:
		game._step(game.STEP)
	game.camrig.look(sh.position, sh.length * 3.8)
	game.camrig.yaw = 36.0
	game.camrig.snap()
	game._process(0.0)
	check(sh.wake.power > 0.5 and game.propulsion.used > 0, "battle propulsion")
	await picture("09_battle")
	sh.damage(sh.hp, sh.position)
	check(sh.wake.poses.is_empty() and sh.wake.power == 0.0, "kill clears history")
	game._to_menu()
	game.lights = false
	game._start()
	check(game.propulsion == null and game.ships[0][0].wake == null, "lights disabled on launch")
	game._to_menu()

func run() -> void:
	if not await begin():
		return
	game._to_menu()
	game.targets_on = false
	game.pick = 0
	game._start_flight()
	var sh = game.pilot
	await view("01_idle")
	var exhaust = game.propulsion
	check(exhaust.used == 0 and sh.wake.power == 0.0, "idle has no jet")
	fly(92, 1.0)
	var boosted := await view("02_boost")
	check_lengths(sh, 0.80)
	var boost := float(sh.wake.power)
	var boost_pixels := await added_pixels(boosted)
	check(boost_pixels > 120, "visible thrust")
	check(sh.wake.boost > 0.95 and sh.wake.fraction < 0.8, "accelerating below top speed")
	fly(70, 1.0)
	await view("03_cruise")
	check_lengths(sh, 0.55)
	check(sh.wake.power < boost and sh.wake.boost < 0.01, "cruise settles")
	var path: Array = sh.wake.poses.duplicate()
	game.paused = true
	game._process(0.8)
	check(path == sh.wake.poses, "pause preserves history")
	game.paused = false
	fly(35, 1.0, 0.9, 0.45)
	await view("04_turn", 40, 40, 3.8)
	check_lengths(sh, 1.10)
	var old: Vector3 = sh.wake.poses[-1].origin - sh.position
	check(absf(old.dot(sh.basis.x)) > 1.0, "world-space turn")
	check(exhaust.used > 2 * sh.wake.offsets.size(), "trails drawn")
	var mm: MultiMesh = exhaust.multimesh
	for i in range(2 * sh.wake.offsets.size() + 1, exhaust.used):
		var data := mm.get_instance_custom_data(i)
		if data.r > 2.001:
			var prev := mm.get_instance_custom_data(i-1)
			check(absf(prev.a - data.b) < 0.005, "joined edges")
	await view("05_stern", 0, 14, 2.4)
	await view("06_far", 0, 14, 42)
	check(exhaust.used == 0 and sh.wake.poses.is_empty(), "far cutoff")
	fly(30, 1.0)
	await view("06_near")
	var cam: Camera3D = game.camrig.cam
	var focal := 0.5 * cam.get_viewport().get_visible_rect().size.y / tan(deg_to_rad(cam.fov) * 0.5)
	await view("06_middle", 55, 22, focal / 30.0)
	check(exhaust.used == 2 * sh.wake.offsets.size() and sh.wake.poses.is_empty(), "jets only at middle distance")
	fly(30, 1.0)
	await view("06_return")
	check(not sh.wake.poses.is_empty(), "new path after zoom")
	sh.wake.lights.lights_on = false
	game._process(0.0)
	check(exhaust.used == 0 and sh.wake.poses.is_empty(), "lights off clears trail")
	sh.wake.lights.lights_on = true
	fly(3, 1.0)
	check(sh.wake.poses.size() <= 2, "no stale history after enabling lights")
	await check_brake_response(sh)
	fly(170, -0.3)
	await view("07_reverse")
	check(sh.speed < 0.0 and exhaust.used == 0, "reverse has no aft jet")
	fly(50, 0.0)
	await view("08_stop")
	check(sh.speed == 0.0 and exhaust.used == 0, "full stop")
	fly(80, 1.0)
	sh.position += Vector3.RIGHT * 100.0
	fly(2, 1.0)
	check(sh.wake.poses.size() <= 1, "no trail across a position jump")
	sh.flight_velocity = Vector3.ZERO
	sh.wake.sample(sh, game.STEP)
	check(sh.speed > 0.0 and sh.wake.power == 0.0 and sh.wake.poses.is_empty(), "travel capped despite throttle")
	print("BOOST pixels ", boost_pixels)
	await check_catalog()
	await check_battle()
	print("PROPULSION failures ", failures)
	quit(0 if failures == 0 else 1)
