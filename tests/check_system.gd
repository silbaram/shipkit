extends SceneTree
# Use a generated proto with --system-seed and --flight=fighter_01 at 1280x720.
var game
var system
var camera: Camera3D
var folder := ""
var failures := 0

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
	run.call_deferred()

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func frames(n: int) -> void:
	for i in n:
		await RenderingServer.frame_post_draw

func capture(label: String) -> Image:
	await frames(5)
	var frame := root.get_texture().get_image()
	if folder != "":
		check(frame.save_png(folder.path_join(label+".png")) == OK, "capture "+label)
	return frame

func key(code: Key) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.pressed = true
	game._unhandled_input(event)

func check_opening() -> void:
	var seen := {}
	for b in system.get_children():
		if b.spec.has("field"):
			var tex: Texture2D = b._surface.get_shader_parameter("field")
			var file: String = b.spec.field + "_field.png"
			check(tex != null and tex.resource_path.get_file()==file, "terrain "+file)
			check(not seen.has(file), "duplicate "+file)
			seen[file] = true
		if b.spec.kind=="moon":
			var kind: int = ["rock", "ice", "volcanic"].find(b.spec.material)
			check(kind>=0 and b._surface.get_shader_parameter("moon_material")==kind, "material "+b.name)
		for other in system.get_children():
			if other == b:
				break
			var gap: float = b.position.angle_to(other.position)
			gap -= asin(b.radius_m/b.position.length()) + asin(other.radius_m/other.position.length())
			check(gap > 0, "initial discs overlap "+b.name+" "+other.name)

func check_orbit(o: Dictionary) -> void:
	var host = o.planet
	var moon = o.moon
	var t: float = fposmod(-moon.spec.phase_deg / 360.0,1.0)*o.period
	system.seek(0)
	var initial: Vector3 = moon.position-host.position
	system.seek(o.period)
	check((moon.position-host.position).distance_to(o.path.turn*initial)<0.02,"closed "+moon.name)
	system.seek(t)
	var dir: Vector3 = (system.get_node("star").position-host.position).normalized()
	var offset: Vector3 = moon.position-host.position
	check(offset.normalized().dot(dir)>0.99999,"conjunction "+moon.name)
	check(absf(offset.length()-moon.spec.orbit_m)<0.02,"orbit radius")
	var index: int = host.blockers.find(moon)
	var param := "occluder" if index == 0 else "occluder_b"
	var v: Vector4 = host._surface.get_shader_parameter(param)
	check(index >= 0 and Vector3(v.x,v.y,v.z).distance_to(offset/host.radius_m)<0.001,"planet shadow "+param)
	check(moon.blockers[0]==host and v.w>0.0,"host linkage")
	system.seek(t + o.period*0.5)
	check(system.sunlight_at(moon.position)<0.001,"moon enters shadow")
	var anchor: Vector3 = moon.position + Vector3.BACK*(moon.radius_m + 32.0)
	var stopped: Vector3 = system.flight_position(anchor,anchor+Vector3.FORWARD*10,12.0,game.STEP)
	check(stopped.distance_to(moon.position)>=moon.radius_m+31.98,"moon clearance")
	var eye: Vector3 = system.camera_position(anchor,moon.position-Vector3.BACK*moon.radius_m*2.0)
	check(eye.z>moon.position.z+moon.radius_m,"moon camera")

func check_second_shadow(o: Dictionary) -> void:
	var host = o.planet
	var t: float = fposmod(-o.moon.spec.phase_deg / 360.0,1.0)*o.period
	system.seek(t)
	var dir: Vector3 = (system.get_node("star").position-host.position).normalized()
	camera.look_at_from_position(host.position+(dir+Vector3.UP*0.62).normalized()*host.radius_m*2.8,host.position,Vector3.UP)
	system.project()
	var shadow := await capture("shadow_"+host.name)
	host._surface.set_shader_parameter("occluder_b",Vector4.ZERO)
	var lit := await capture("lit_"+host.name)
	var p := Vector2i(camera.unproject_position(host.position+dir*host.radius_m))
	var changed := 0
	for x in range(p.x-45,p.x+45):
		for y in range(p.y-45,p.y+45):
			if lit.get_pixel(x,y).get_luminance() > shadow.get_pixel(x,y).get_luminance()+0.01:
				changed += 1
	print(host.name," second shadow pixels ",changed)
	check(changed>50,"second moon visibly shades "+host.name)
	system.seek(0)

func run() -> void:
	if folder != "" and DirAccess.make_dir_recursive_absolute(folder) != OK:
		quit(1)
		return
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	await frames(12)
	if not game.pilot or not game.pilot.model:
		push_error("Missing pilot model. Finish importing the Godot project before capture.")
		quit(1)
		return
	system = game.bodies
	camera = game.camrig.cam
	var layout: Dictionary = (load("res://backdrop/system.json") as JSON).data
	game.set_process(false)
	game.camrig.set_process(false)
	system.set_process(false)
	game.ui.visible = false
	system.seek(0)
	var count := 1
	for spec in layout.planets:
		var host = system.get_node(spec.kind)
		check(host.spec == spec and host.radius_m == spec.radius_m,"spec "+spec.kind)
		check(host.has_node("Belt")==spec.has("ring"),"ring "+spec.kind)
		check(host.blockers.size()==spec.moons.size(),"moon count "+spec.kind)
		count += 1+spec.moons.size()
	check(system.get_child_count()==count,"body count")
	check(game.sun.basis.z.dot(system.star_direction)>0.99999,"sun direction")
	check_opening()
	print("system ",layout.seed," temperature ",layout.star.temperature_k," bodies ",count," moons ",system.orbits.size())
	await capture("flight")
	var heading: float = game.pilot.yaw
	key(KEY_SPACE)
	game.ui.visible = true
	for b in system.get_children():
		key(KEY_C)
		game.camrig._process(1.0)
		game._process(0.0)
		system._process(1.0)
		check(game.camrig.watching==b and game.pilot.yaw==heading,"observe "+b.name)
		check(camera.is_position_in_frustum(b.position) and system.elapsed==0.0,"framing "+b.name)
		if b.get_index()==1:
			await capture("observe")
		if b.get_index()==2:
			await capture("observe_moon")
	key(KEY_V)
	check(game.camrig.watching==null and game.camrig.yaw_off==0.0,"return to chase")
	key(KEY_SPACE)
	game.ui.visible = false
	game.fleet.visible = false
	game.fx.visible = false
	var star = system.get_node("star")
	for b in system.get_children():
		var toward: Vector3 = -b.position.normalized()
		if b.spec.kind == "moon":
			var light: Vector3 = (star.position-b.position).normalized()
			toward = light.rotated(Vector3.UP, 0.72)
		elif b != star:
			toward = (toward+(star.position-b.position).normalized()*0.75+Vector3.UP*0.12).normalized()
		camera.look_at_from_position(b.position+toward*b.radius_m*2.8,b.position,Vector3.UP)
		system.seek(0.0)
		await capture("near_"+b.name)
	for o in system.orbits:
		check_orbit(o)
		if o.planet.blockers.find(o.moon)==1:
			await check_second_shadow(o)
	game._set_sky(false)
	check(not system.visible and not game.planet_fill.visible,"disable")
	game._set_sky(true)
	check(game.sun.basis.z.dot(system.star_direction)>0.99999,"restore sun")
	print("SYSTEM failures ",failures)
	quit(0 if failures == 0 else 1)
