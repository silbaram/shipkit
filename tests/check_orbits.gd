extends SceneTree
# Run in a generated proto with a real renderer and -- --flight=fighter_01.
var game
var system
var cam: Camera3D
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

func capture(label: String) -> void:
	for i in 4:
		await RenderingServer.frame_post_draw
	if folder != "":
		check(root.get_texture().get_image().save_png(folder.path_join(label+".png"))==OK,label)

func inspect(path: Dictionary) -> void:
	var host = path.body
	var star: Vector3 = system.get_node("star").position
	var offset: Vector3 = path.start-star
	var spin_axis: Basis = host._axis
	for phase in [0.0,0.25,0.5,0.75,1.0,104.25]:
		system.seek(path.period*phase)
		var target := star+offset.rotated(path.axis,TAU*fposmod(phase,1.0))
		check(host.position.distance_to(target)<0.12,host.name+" orbital position")
		check(absf(host.position.distance_to(star)-offset.length())<0.10,host.name+" radius")
		var sun: Vector3 = (star-host.position).normalized()
		check(host._surface.get_shader_parameter("sun_direction").dot(sun)>0.99999,host.name+" light")
		check(host._axis==spin_axis,host.name+" fixed axis")
		if host._belt:
			var parent: Vector4 = host._rock_material.get_shader_parameter("parent_sphere")
			check(Vector3(parent.x,parent.y,parent.z).distance_to(host.position)<0.05,host.name+" belt centre")
			check(host._belt.global_basis.y.dot(spin_axis.y)>0.99999,host.name+" ring pole")
			check(host._dust_material.get_shader_parameter("source")==host._surface.get_shader_parameter("source"),host.name+" dust light")
		for o in system.orbits:
			if o.planet==host:
				check(absf(o.moon.position.distance_to(host.position)-o.offset.length())<0.08,o.moon.name+" carried orbit")
		if phase==1.0:
			check(host.position==path.start,host.name+" exact return")
		game.camrig.watching = host
		game.camrig._process(1.0)
		game._process(0.0)
		system.project()
		check(cam.is_position_in_frustum(host.position),host.name+" tracking")
		if phase==0.5:
			await capture(host.name+"_opposite")
	# A stationary pilot in the planet's path must retain the approach margin.
	system.seek(0)
	var pilot = game.pilot
	var limit: float = host.radius_m+maxf(32.0, maxf(1.4*pilot.length,host.radius_m*0.02))
	var before: Vector3 = pilot.position
	pilot.position = host.position+path.tangent.normalized()*(limit+0.5)
	pilot.stick = Vector3.ZERO
	pilot.speed = 0.0
	system.speed = 2.0
	for step in 90:
		system.advance(game.STEP)
		pilot._fly(game.STEP)
		check(pilot.position.distance_to(host.position)>=limit-0.02,host.name+" moving clearance")
	check(pilot.approach_assist,host.name+" moving planet triggers assist")
	pilot.position = before
	system.speed = 1.0
	system.seek(0)
	print(host.name," period ",path.period," radius ",offset.length())

func run() -> void:
	if root.size!=Vector2i(1280,720) or (folder!="" and DirAccess.make_dir_recursive_absolute(folder)!=OK):
		quit(1)
		return
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	for i in 12:
		await RenderingServer.frame_post_draw
	if not game.pilot or not game.pilot.model or not game.bodies:
		push_error("Import a proto and start test flight")
		quit(1)
		return
	system = game.bodies
	cam = game.camrig.cam
	game.set_process(false)
	game.camrig.set_process(false)
	system.seek(0)
	var toggle := game.menu.find_child("PlanetOrbits",true,false) as CheckBox
	var sky := game.menu.find_child("SkyToggle",true,false) as CheckBox
	var enabled := not OS.get_cmdline_user_args().has("--planet-orbits=0")
	check(toggle.button_pressed==enabled and system.planet_orbits==enabled,"startup setting")
	check(toggle.disabled==system.planets.is_empty(),"orbit availability")
	if system.moving:
		check(system.planets.size()==(load("res://backdrop/system.json") as JSON).data.planets.size(),"all moving planets")
		toggle.button_pressed = false
		sky.button_pressed = false
		check(toggle.disabled,"sky off")
		sky.button_pressed = true
		check(not toggle.disabled and not system.planet_orbits,"retain orbit setting")
		system.seek(120)
		for path in system.planets:
			check(path.body.position==path.start and path.body._phase>0.0,"fixed centre with spin")
		toggle.button_pressed = true
		var p = system.planets[0]
		check(p.body.position.distance_to(p.start)>50,"resume orbital position")
		system.paused = true
		var stop: Vector3 = p.body.position
		system.advance(120)
		check(p.body.position==stop,"pause")
		system.paused = false
		system.speed = 0.5
		system.advance(60)
		check(system.elapsed==150 and p.body.position!=stop,"half speed")
		system.speed = 1.0
		for t in [0,60,180,360]:
			system.seek(t)
			game._process(0.0)
			system.project()
			await capture("flight_"+str(t))
		for path in system.planets:
			await inspect(path)
	else:
		check(system.planets.is_empty() and system.orbits.is_empty(),"legacy static")
	print("ORBIT failures ",failures)
	quit(0 if failures==0 else 1)
