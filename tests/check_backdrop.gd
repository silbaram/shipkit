extends SceneTree
# Run with a generated proto/ project and a real renderer. See plans/archive/16_celestial_detail.md.
# Uses the flight camera, backdrop and ships from the game.
var game
var cam: Camera3D
var folder := ""
var failures := 0
var legacy := false

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
		elif arg == "--legacy":
			legacy = true
	run.call_deferred()

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func frames(n: int) -> void:
	for i in n:
		await RenderingServer.frame_post_draw

func capture(label: String) -> Image:
	await frames(6)
	var frame := root.get_texture().get_image()
	if not folder.is_empty():
		check(frame.save_png(folder.path_join(label + ".png")) == OK, "save " + label)
	return frame

func hits(body: Node3D, fraction: float) -> bool:
	# A ray through the centre or either side of the true tangent cone.
	var eye := cam.global_position
	var direction := body.global_position - eye
	var angle := asin(float(body.get("radius_m")) / direction.length()) * fraction
	var ray := direction.normalized().rotated(cam.global_basis.y, angle)
	var q := PhysicsRayQueryParameters3D.create(eye, eye + ray * 400000.0)
	q.collide_with_areas = true
	q.collide_with_bodies = false
	var hit := root.world_3d.direct_space_state.intersect_ray(q)
	return hit.get("collider") == body.get_node("Pick")

func brightness(frame: Image, x: int, y: int) -> int:
	return roundi(frame.get_pixel(x, y).get_luminance() * 255.0)

func isolated(frame: Image, x: int, y: int, center: int) -> bool:
	for i in range(-4, 5):
		for j in range(-4, 5):
			if i == 0 and j == 0:
				continue
			var v := brightness(frame, x+i, y+j)
			if v >= center or (maxi(absi(i), absi(j)) >= 3 and v >= 50):
				return false
	return true

func star_sample() -> void:
	var still := cam.global_transform
	game.bodies.hide()
	game.fleet.hide()
	game.fx.hide()
	# The original coverage check predates gameplay's point-star thinning.
	# Keep its sample and test the filtered sky separately, including cube edges.
	var material: ShaderMaterial = game.sky_res.sky_material
	var saved: float = game._point_brightness
	material.set_shader_parameter("point_brightness", -1.0)
	await star_pan("original", Vector3.UP, 201)
	if not legacy:
		material.set_shader_parameter("point_brightness", 0.75)
		await star_pan("flight", Vector3.UP, 120)
		cam.global_basis = Basis.from_euler(Vector3(deg_to_rad(-12), deg_to_rad(45), 0))
		await star_pan("edge", Vector3.UP, 120)
		cam.global_basis = Basis.from_euler(Vector3(deg_to_rad(-10), deg_to_rad(90), 0))
		await star_pan("side", Vector3.RIGHT, 100)
		material.set_shader_parameter("point_brightness", 0.55)
		cam.global_transform = still
		await star_pan("far", Vector3.UP, 55)
		cam.global_basis = Basis.from_euler(Vector3(deg_to_rad(-37), deg_to_rad(-129), 0))
		await star_pan("corner", Vector3(1, 1, 0).normalized(), 30)
	material.set_shader_parameter("point_brightness", saved)
	cam.global_transform = still
	game.bodies.show()
	game.fleet.show()
	game.fx.show()

func star_pan(label: String, axis: Vector3, minimum: int) -> void:
	var still := cam.global_transform
	var images: Array[Image] = []
	for offset in [0.0, 0.0, 0.25, 0.5, 0.75, 1.0]:
		cam.global_transform = still
		cam.rotate_object_local(axis, atan(offset * 2.0 * tan(deg_to_rad(cam.fov)*0.5) / root.size.y))
		images.append(await capture("stars_%s_%d" % [label, images.size()]))
	cam.global_transform = still
	var drops := []
	var large_drops := 0
	var static_delta := 0
	for x in range(320, 960):
		for y in range(160, 560):
			var center := brightness(images[0], x, y)
			if center < 100 or not isolated(images[0], x, y, center):
				continue
			var lowest := center
			for k in range(1, images.size()):
				var peak := 0
				for i in range(-2, 3):
					for j in range(-2, 3):
						peak = maxi(peak, brightness(images[k], x+i, y+j))
				lowest = mini(peak, lowest)
				if k == 1:
					static_delta = maxi(static_delta, absi(center - peak))
			drops.append(center - lowest)
			if center - lowest >= center * 0.25:
				large_drops += 1
	if not drops.is_empty():
		drops.sort()
		print("stars ", label, " ", drops.size(), " static delta ", static_delta, " drops >=25% ", large_drops,
				" median ", drops[drops.size()/2], " max ", drops.max())
	if not legacy:
		check(drops.size() >= minimum and static_delta == 0, label + " star coverage and stationary brightness")
		check(large_drops * 100 < drops.size(), label + " fewer than one percent of stars dim by 25%")

func grid_check(system,earth) -> void:
	var samples: Array[Image] = []
	var spans := []
	for diameter in [255.98,256.02]:
		var focal := root.size.y/tan(deg_to_rad(cam.fov)*0.5)
		var distance: float = earth.radius_m * sqrt(1.0 + pow(focal/diameter,2.0))
		cam.look_at_from_position(earth.position - earth.position.normalized()*distance, earth.position, Vector3.UP)
		system.seek(0.0)
		spans.append(earth.size_px)
		samples.append(await capture("grid_%d" % earth.size_px))
	check(spans == [64,128], "cross the 128-texel threshold")
	var diff := 0
	for x in range(540,740):
		for y in range(260,460):
			diff += absi(brightness(samples[0],x,y) - brightness(samples[1],x,y))
	print("grid mean brightness change ",diff/40000.0)
	check(diff < 40000, "continuous grid transition")

func hull_contrast(label: String, place: Vector3, stern: Vector3, distance: float) -> void:
	var pilot = game.pilot
	var lamps = pilot.get_node("Lights")
	var pose: Transform3D = pilot.transform
	var zoom: float = game.camrig.dist
	pilot.position = place
	pilot.basis = Basis.looking_at(-stern, Vector3.UP)
	var toward: Vector3 = (stern + pilot.basis.y * 0.32 + pilot.basis.x * 0.19).normalized()
	cam.look_at_from_position(place + toward * distance, place, Vector3.UP)
	game.camrig.dist = distance
	game.bodies.seek(260.0)
	game._process(0.0)
	# A bright engine alone must not pass the hull check. Compare the same
	# sky with the hull hidden, then with its lamps off and finally on.
	pilot.hide()
	var sky := await capture(label + "_sky")
	pilot.show()
	lamps.lights_on = false
	var hull := await capture(label + "_hull")
	lamps.lights_on = true
	var lit := await capture(label)
	var contrast := 0
	var lights := 0
	var mid := root.size / 2
	var radius := 40 if distance < 200 else 14
	for y in range(mid.y - radius, mid.y + radius):
		for x in range(mid.x - radius, mid.x + radius):
			var value := brightness(hull, x, y)
			if value < 210 and absi(value - brightness(sky, x, y)) >= 20:
				contrast += 1
			if brightness(lit, x, y) > value + 20:
				lights += 1
	print("HULL ", label, " contrast ", contrast, " lights ", lights)
	check(contrast >= (50 if distance < 200 else 6), label + " visible hull")
	check(lights > 0, label + " visible lights")
	pilot.transform = pose
	game.camrig.dist = zoom

func approach_checks(system) -> void:
	var earth = system.get_node("terran")
	var pilot = game.pilot
	system.seek(0.0)
	await grid_check(system,earth)
	system.seek(260.0)
	var center: Vector3 = earth.position
	var r: float = earth.radius_m
	var light: Vector3 = (system.get_node("star").position - center).normalized()
	var day := center + light*r*1.25
	var night := center - light*r*1.25
	check(system.sunlight_at(day) > 0.99 and system.sunlight_at(night) < 0.01, "pilot day and night")
	var edge := night + light.cross(Vector3.UP).normalized()*r
	check(absf(system.sunlight_at(edge) - 0.5) < 0.3, "pilot penumbra")
	game.fleet.visible = true
	game.paused = true
	await hull_contrast("backlit100", Vector3.ZERO, -system.star_direction, 100.0)
	await hull_contrast("shadow100", night, Vector3.BACK, 100.0)
	await hull_contrast("shadow300", night, Vector3.BACK, 300.0)
	check(is_zero_approx(game.sun.light_energy), "shadow keeps direct light off")
	for place in [day,night]:
		pilot.position = place
		cam.look_at_from_position(place+Vector3(9,9,22),place,Vector3.UP)
		system.seek(260.0)
		game._process(0.0)
		check(game.planet_fill.visible, "local planet fill")
		check(is_equal_approx(game.sun.light_energy,game.SUN_ENERGY if place == day else 0.0), "ship key light")
		await capture("day_ship" if place == day else "night_ship")
	pilot.position = center + Vector3.UP*r*1.05
	game.camrig.yaw = 0.0
	game.camrig.pitch = 12.0
	game.camrig.look(pilot.position, pilot.length*2.4)
	game.camrig.snap()
	system.seek(260.0)
	game._process(0.0)
	await capture("horizon")
	game.paused = false
	pilot.position = center + Vector3.BACK*(r+130.0)
	pilot.yaw = 0.0
	pilot.stick = Vector3(0,0,1)
	pilot.speed = pilot.stats.speed
	for i in 360:
		pilot._fly(game.STEP)
	var height: float = pilot.position.distance_to(center)-r
	print("approach height ",height," speed ",pilot.flight_velocity.length())
	var clearance := maxf(32.0, maxf(1.4 * pilot.length, r * 0.02))
	check(pilot.approach_assist and height >= clearance-0.1 and height < clearance+2.0 and pilot.flight_velocity.length()<1, "surface braking")
	var end: Vector3 = system.flight_position(pilot.position,pilot.position+Vector3(1,0,-1),pilot.length,game.STEP)
	check(is_equal_approx(end.x,pilot.position.x+1.0), "tangential motion")
	game.camrig.yaw = 180
	game.camrig.look(pilot.position, 3800)
	game.camrig.snap()
	check(cam.global_position.distance_to(center)>r*1.001 and cam.global_position.z>center.z, "chase arm clipped at near surface")
	pilot.yaw = PI
	pilot._fly(game.STEP)
	check(not pilot.approach_assist and pilot.position.distance_to(center)>height+r, "can leave surface")

func belt_check(system) -> void:
	var gas = system.get_node("gas")
	var belt := gas.get_node("Belt") as MultiMeshInstance3D
	var mm := belt.multimesh
	check(mm.use_custom_data and mm.get_instance_custom_data(0) != mm.get_instance_custom_data(1), "individual rock shape and spin")
	var rock := mm.get_instance_transform(0)
	for t in [0.0,12.0,960.0]:
		system.seek(t)
		var point := belt.to_global(rock.origin)
		var normal: Vector3 = (point - gas.global_position).normalized()
		var light: Vector3 = (system.get_node("star").global_position - point).normalized()
		var eye := point + (normal + light*0.9 + belt.global_basis.y*0.6).normalized() * 820.0
		cam.look_at_from_position(eye,point,Vector3.UP)
		system.seek(t)
		await capture("rock_%d" % t)

func orbit_checks(system) -> void:
	var earth = system.get_node("terran")
	var moon = system.get_node("moon")
	var gas = system.get_node("gas")
	var belt = gas.get_node_or_null("Belt")
	system.seek(0.0)
	var offset: Vector3 = moon.position - earth.position
	var light: Vector3 = (system.get_node("star").position - earth.position).normalized()
	var period: float = moon.spec.period_s
	var alignment := offset.angle_to(light) * period / TAU
	system.seek(alignment)
	var aligned: Vector3 = moon.position - earth.position
	check(is_equal_approx(aligned.length(),offset.length()), "orbit radius")
	if legacy:
		check(belt == null and aligned.is_equal_approx(offset), "static sprite pack")
		return
	check(aligned.normalized().dot(earth.sun_direction) > 0.9999, "solar alignment")
	check(belt != null and belt.multimesh.instance_count == 320, "instanced asteroid belt")
	var turn: Basis = belt.basis
	cam.look_at_from_position(earth.position + (light+Vector3.UP*0.65+Vector3.BACK*0.45).normalized()*earth.radius_m*2.8,
			earth.position, Vector3.UP)
	await shadow_check(system,earth,"solar")
	system.seek(alignment + period*0.5)
	light = earth.sun_direction
	check((moon.position-earth.position).normalized().dot(light) < -0.9999, "lunar alignment")
	check(not turn.is_equal_approx(belt.basis), "belt rotation")
	cam.look_at_from_position(moon.position + (light+Vector3.UP*0.35).normalized()*moon.radius_m*2.8,
			moon.position, Vector3.UP)
	await shadow_check(system,moon,"lunar")
	system.seek(period)
	var axis: Vector3 = Vector3(earth.spec.orbit.axis[0],earth.spec.orbit.axis[1],earth.spec.orbit.axis[2])
	var turn_angle: float = TAU*period/earth.spec.orbit.period_s if system.planet_orbits else 0.0
	check((moon.position-earth.position).distance_to(offset.rotated(axis,turn_angle))<0.02, "closed orbit in solar frame")
	system.seek(0.0)
	light = earth.sun_direction
	cam.look_at_from_position(earth.position + (-light+Vector3.BACK*0.25+Vector3.UP*0.45).normalized()*earth.radius_m*2.8,
			earth.position, Vector3.UP)
	system.seek(0.0)
	await capture("night")
	print("Eclipses at ", alignment, " and ", alignment + period*0.5)

func shadow_check(system,body,label: String) -> void:
	system.seek(system.elapsed)
	var shadow := await capture(label)
	body._surface.set_shader_parameter("occluder",Vector4.ZERO)
	var lit := await capture(label+"_lit")
	system.seek(system.elapsed)
	# At conjunction the shadow is centred on the point facing the star,
	# which is off-centre for an oblique observer.
	var sun: Vector3 = (system.get_node("star").global_position-body.global_position).normalized()
	var point := Vector2i(cam.unproject_position(body.global_position + body.radius_m*sun))
	var dim := 0
	for x in range(point.x-40,point.x+40):
		for y in range(point.y-40,point.y+40):
			if brightness(shadow,x,y) < brightness(lit,x,y)-5:
				dim += 1
	check(dim > 1000,label+" shadow visible on the surface")

func run() -> void:
	if root.size != Vector2i(1280, 720):
		push_error("Use --resolution 1280x720")
		quit(1)
		return
	if not folder.is_empty() and DirAccess.make_dir_recursive_absolute(folder) != OK:
		quit(1)
		return
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	await frames(12)
	if not game.pilot or not game.bodies or game.bodies.get_child_count() != 4:
		push_error("Expected --flight=fighter_01 and all four bodies")
		quit(1)
		return
	cam = game.camrig.cam
	game.set_process(false)
	game.camrig.set_process(false)
	game.ui.visible = false
	var system = game.bodies
	system.set_process(false)
	system.seek(0.0)
	check(system.moving != legacy, "pack type")
	var space := InputEventKey.new()
	space.pressed = true
	space.physical_keycode = KEY_SPACE
	game._unhandled_input(space)
	system._process(1.0)
	check(game.paused and system.elapsed == 0.0, "space pauses the clock")
	var earth = system.get_node("terran")
	var start_px: float = earth.disc_px
	var still := cam.global_transform
	cam.translate_object_local(Vector3.FORWARD*1000)
	system._process(1.0)
	check(system.elapsed == 0.0 and earth.disc_px != start_px, "projection while paused")
	cam.global_transform = still
	game._unhandled_input(space)
	var button := game.menu.find_child("SkySpeed",true,false) as OptionButton
	check(button.disabled == legacy and game.SKY_RATES[button.selected] == system.speed, "sky speed option")
	for i in game.SKY_RATES.size():
		button.select(i)
		button.item_selected.emit(i)
		system._process(2.0)
		check(system.elapsed == game.SKY_RATES[i]*2.0, "sky rate")
		system.seek(0.0)
	button.select(2)
	button.item_selected.emit(2)
	await capture("planets")
	system.seek(60.0)
	await capture("orbit_60")
	system.seek(0.0)
	await star_sample()
	game.camrig.yaw = -83
	game.camrig.pitch = 2
	game.camrig.snap()
	system.seek(0.0)
	await capture("sun")
	game.fleet.visible = false
	game.fx.visible = false
	for body in game.bodies.get_children():
		system.seek(0.0)
		var label := String(body.name)
		var center: Vector3 = body.global_position
		var distance: float = body.radius_m * 2.8
		cam.look_at_from_position(center - center.normalized()*distance, center, Vector3.UP)
		system.seek(0.0)
		await physics_frame
		check(hits(body, 0.0) and hits(body, 0.9) and not hits(body, 1.15), label + " picking")
		var start := await capture("near_" + label)
		var area := Rect2i(root.size / 2 - Vector2i(100,100), Vector2i(200,200))
		system.seek(12.0)
		var end := await capture("later_" + label)
		var same := start.get_region(area).get_data() == end.get_region(area).get_data()
		check(same == legacy, label + " rotation")
		var steps := []
		for radii in [60.0, 30.0, 15.0, 7.5, 3.8, 2.0, 1.3]:
			cam.look_at_from_position(center - center.normalized() * body.radius_m * radii, center, Vector3.UP)
			system.seek(0.0)
			var n: int = body.size_px
			if label == "gas" and not legacy:
				var belt := body.get_node("Belt") as MultiMeshInstance3D
				if radii == 60.0:
					check(belt.multimesh.visible_instance_count == 0, "subpixel belt hidden")
				if radii == 2.0:
					check(belt.multimesh.visible_instance_count == 320, "full belt close up")
			if not steps.has(n):
				steps.append(n)
		check(steps == [16,32,64,128,256,512], label + " pixel levels at 720p")
		print(label, " levels ", steps, " motion ", not same)
	await orbit_checks(system)
	if not legacy:
		await belt_check(system)
		await approach_checks(system)
	game._set_sky(false)
	check(is_equal_approx(game.sun.light_energy, game.SUN_ENERGY) and not game.planet_fill.visible, "restore fleet lighting")
	check(is_equal_approx(game.env.ambient_light_energy, 0.55) and game.env.ambient_light_sky_contribution == 1.0,
			"restore ambient light")
	check(not game.bodies.visible and not game.env.sky, "sky disabled")
	check(system.get_node("terran/Pick").collision_layer == 0, "sky picking disabled")
	game._set_sky(true)
	check(game.bodies.visible and game.env.sky != null, "sky enabled")
	check(system.get_node("terran/Pick").collision_layer != 0, "sky picking restored")
	game.ui.visible = true
	game._to_menu()
	await capture("menu")
	print("BACKDROP failures ", failures)
	quit(0 if failures == 0 else 1)
