extends SceneTree
# Use a generated proto project with --resolution 1280x720 -- --flight=fighter_01.
var game
var camera: Camera3D
var system
var star
var folder := ""
var failures := 0

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
	run.call_deferred()

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func capture(label := "") -> Image:
	for i in 4:
		await RenderingServer.frame_post_draw
	var frame := root.get_texture().get_image()
	if folder != "" and label != "":
		check(frame.save_png(folder.path_join(label+".png")) == OK, "capture "+label)
	return frame

func brightness(frame: Image, x: int, y: int) -> float:
	return frame.get_pixel(x, y).get_luminance()

func delta(a: Image, b: Image, rolled := false) -> float:
	var total := 0.0
	var count := 0
	for x in range(320,960,2):
		for y in range(40,680,2):
			var r2 := (x-640)*(x-640)+(y-360)*(y-360)
			if r2 < 320*320:
				var value := brightness(b,1279-x,719-y) if rolled else brightness(b,x,y)
				total += absf(brightness(a,x,y)-value)
				count += 1
	return total/count

func aim(radii: float) -> void:
	var eye: Vector3 = star.position - star.position.normalized()*star.radius_m*radii
	camera.look_at_from_position(eye,star.position,Vector3.UP)
	system.seek(system.elapsed)

func check_layers() -> void:
	var sites: PackedVector4Array = star._surface.get_shader_parameter("active_sites")
	check(sites.size()==12 and sites==star._plasma.get_shader_parameter("active_sites"),"shared sites")
	check(star._surface.get_shader_parameter("active_axes")==star._plasma.get_shader_parameter("active_axes"),"shared axes")
	var blank := PackedVector4Array()
	blank.resize(sites.size())
	var spots := 0
	var arcs := 0
	var rays := 0
	for t in [0.0,12.0,32.0]:
		system.seek(t)
		var live := await capture("near_%02d" % t)
		star._loops.visible = false
		var quiet := await capture()
		star._surface.set_shader_parameter("active_sites",blank)
		var base := await capture()
		star._surface.set_shader_parameter("active_sites",sites)
		for x in range(300,980,2):
			for y in range(20,700,2):
				var r2 := (x-640)*(x-640)+(y-360)*(y-360)
				var level := brightness(quiet,x,y)
				if r2 < 225*225 and brightness(base,x,y)>level+0.12:
					spots += 1
				elif r2 > 245*245:
					if brightness(live,x,y)>level+0.035:
						arcs += 1
					if level>brightness(base,x,y)+0.01:
						rays += 1
	print("sampled differences: spots ",spots," arcs ",arcs," rays ",rays)
	check(spots>40 and arcs>20 and rays>50,"visible spots, prominences and corona")

func run() -> void:
	if root.size != Vector2i(1280,720) or (folder != "" and DirAccess.make_dir_recursive_absolute(folder)!=OK):
		quit(1)
		return
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	for i in 12:
		await RenderingServer.frame_post_draw
	if not game.pilot or not game.pilot.model or not game.bodies:
		push_error("Import the project and select a test flight")
		quit(1)
		return
	system = game.bodies
	camera = game.camrig.cam
	star = system.get_node("star")
	game.set_process(false)
	game.camrig.set_process(false)
	system.set_process(false)
	game.ui.visible = false
	game.camrig.watching = star
	game.camrig._process(1.0)
	system.seek(0.0)
	await capture("flight")
	game.fleet.visible = false
	game.fx.visible = false
	for b in system.get_children():
		if b != star:
			b.visible = false
	aim(40.0)
	check(not star._loops.visible,"skip distant ribbons")
	aim(2.8)
	check(star._loops.visible,"near ribbons")
	await check_layers()
	system.seek(0.0)
	var initial := await capture()
	game.paused = true
	system._process(13.0)
	check(system.elapsed==0.0 and delta(initial,await capture()) < 0.0001,"pause")
	camera.rotate_object_local(Vector3.BACK,PI)
	system.seek(0.0)
	var roll := delta(initial,await capture("roll"),true)
	print("camera roll mean difference ",roll)
	check(roll < 0.006,"patterns follow star during camera roll")
	aim(2.8)
	game.paused = false
	system.speed = 2.0
	system._process(6.0)
	var active := await capture()
	check(system.elapsed==12.0 and delta(initial,active)>0.015,"double speed")
	var expected: Basis = star._axis * Basis(Vector3.UP,TAU*12.0/210.0)
	check(star._loops.basis.orthonormalized().is_equal_approx(expected),"surface rotation")
	system.seek(0.0)
	check(delta(initial,await capture()) < 0.0001,"reset")
	system.seek(839.999)
	var wrap := delta(initial,await capture())
	print("clock boundary mean difference ",wrap)
	check(wrap<0.003,"smooth rollover")
	system.seek(840.0)
	check(delta(initial,await capture()) < 0.0001,"full cycle")
	print("STELLAR failures ",failures)
	quit(0 if failures==0 else 1)
