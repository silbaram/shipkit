# Run a freshly imported 1280 x 720 prototype with -- --flight=fighter_01.
extends SceneTree

var game
var cam: Camera3D
var system
var folder := ""
var failures := 0

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
	run.call_deferred()

func check(ok: bool, reason: String) -> void:
	if not ok:
		failures += 1
		push_error(reason)

func capture(label: String) -> Image:
	for i in 5:
		await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if not folder.is_empty() and not label.is_empty():
		check(image.save_png(folder.path_join(label+".png")) == OK,"capture "+label)
	return image

func opening() -> void:
	var planets := []
	for body in system.get_children():
		if body.spec.kind not in ["star", "moon"]:
			planets.append(body)
		if planets.size() == 2:
			break
	planets.sort_custom(func(a,b): return a.position.length() < b.position.length())
	var initial: Array[float] = []
	var diameters: Array[float] = []
	for body in planets:
		initial.append(cam.unproject_position(body.global_position).x)
		diameters.append(body.disc_px)
	await capture("start")
	var baseline := cam.global_basis.x * 500.0
	cam.global_position += baseline
	game.pilot.global_position += baseline
	system.project()
	await capture("lateral")
	var shifts: Array[float] = []
	for i in planets.size():
		var b = planets[i]
		var depth := -cam.to_local(b.global_position).z
		var shift := initial[i] - cam.unproject_position(b.global_position).x
		var expected := baseline.length() * 0.5 * root.size.y / (depth*tan(deg_to_rad(cam.fov)*0.5))
		check(absf(shift-expected)<0.01, "translation "+b.name)
		check(b._quad.global_position.is_equal_approx(b.global_position), "disc centred "+b.name)
		for moon in b.blockers:
			check(moon._quad.global_position.is_equal_approx(moon.global_position),"moon "+moon.name)
		if b._belt:
			check(b._belt.global_position.is_equal_approx(b.global_position),"belt "+b.name)
		shifts.append(shift)
	check(diameters[0] > 1.30*diameters[1] and shifts[0] > 1.7*shifts[1], "foreground scale and motion")
	print("OPENING diameters ",diameters," lateral px ",shifts)
	game.pilot.global_position -= baseline
	cam.global_position -= baseline
	system.project()

func light_check(body) -> void:
	var star: Vector3 = body.sun_direction
	var tangent := star.cross(Vector3.UP).normalized()
	var powers: Array[float] = []
	for normal in [star,tangent,-star]:
		var pilot: Vector3 = body.global_position+normal*body.radius_m*1.20
		system.light_ship(pilot,game.sun,game.planet_fill,game.SUN_ENERGY)
		powers.append(game.planet_fill.light_energy)
		check(game.planet_fill.visible and game.planet_fill.basis.is_finite(),"finite fill "+body.name)
		if normal == tangent:
			check(game.planet_fill.basis.z.dot(star) > 0.05,"fill follows illuminated limb")
	check(powers[0] > powers[1] and powers[1] > powers[2],"day, terminator and night fill")
	print("FILL ",body.name," ",powers)

func edge_check(body) -> void:
	# Isolate the edge-on ring outside the solid disc, without the asteroid belt.
	for b in system.get_children():
		b.visible = b == body
	body._belt.hide()
	var center: Vector3 = body.global_position
	cam.look_at_from_position(center + body._axis.x*body.radius_m*3.0,center,body._axis.y)
	system.project()
	var live := await capture("edge_"+body.name)
	var opacity: float = body._surface.get_shader_parameter("ring_opacity")
	body._surface.set_shader_parameter("ring_opacity",0.0)
	var plain := await capture("")
	body._surface.set_shader_parameter("ring_opacity",opacity)
	var count := 0
	var mid := root.size/2
	for y in range(mid.y-12,mid.y+12):
		for x in root.size.x:
			if absf(x-mid.x)<body.disc_px*0.53:
				continue
			if absf(live.get_pixel(x,y).v-plain.get_pixel(x,y).v)>0.04:
				count += 1
	check(count>30,"visible ring at grazing angle "+body.name)
	print("EDGE ",body.name," pixels ",count)
	body._belt.show()

func run() -> void:
	if root.size != Vector2i(1280,720) or (folder != "" and DirAccess.make_dir_recursive_absolute(folder) != OK):
		quit(1)
		return
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	for i in 12:
		await RenderingServer.frame_post_draw
	if not game.pilot or not game.bodies or not game.bodies.moving:
		push_error("Use --flight=fighter_01 with dynamic surfaces")
		quit(1)
		return
	game.set_process(false)
	game.camrig.set_process(false)
	game.ui.hide()
	cam = game.camrig.cam
	system = game.bodies
	system.set_process(false)
	system.seek(0)
	await opening()
	game.fleet.hide()
	game.fx.hide()
	for body in system.get_children():
		if body.spec.kind not in ["moon","star"]:
			light_check(body)
		if body._belt:
			await edge_check(body)
	print("DEPTH failures ",failures)
	quit(int(failures>0))
