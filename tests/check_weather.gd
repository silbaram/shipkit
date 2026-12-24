extends SceneTree
# Test the actual proto materials in a 1280x720, --flight=fighter_01 scene.
var game
var camera: Camera3D
var system
var flash: CheckBox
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
	for i in 3:
		await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if folder != "" and label != "":
		check(image.save_png(folder.path_join(label+".png")) == OK,"capture "+label)
	return image

func difference(a: Image, b: Image) -> int:
	var count := 0
	for x in range(320,960,2):
		for y in range(40,680,2):
			var d := a.get_pixel(x,y)-b.get_pixel(x,y)
			if maxf(absf(d.r),maxf(absf(d.g),absf(d.b)))>0.035:
				count += 1
	return count

# Aim at a weather system as it turns into the light (or onto the night side).
# Derive the observation point from the generated body's own seed and axis.
func locate(body, label: String, night: bool) -> Dictionary:
	var light: Vector3 = body.sun_direction.normalized()
	if label=="aurora":
		var pole: Vector3 = body._axis.y
		if light.dot(pole)>0.0:
			pole = -pole
		return {"dir":(-light+pole*1.55).normalized(),"time":0.0}
	var fronts: PackedVector4Array = body._surface.get_shader_parameter("fronts")
	var best := -2.0
	var result := {}
	for i in (1 if label=="gas" else 3):
		var f := fronts[i]
		for event in range(1,49):
			var turn := (event+0.034-f.w)/48.0
			var lon := (f.x-0.5+turn*1.25)*TAU
			var lat := (0.5-f.y-0.014*sin(TAU*(turn*2.0+f.w)))*PI
			if label=="desert":
				lon = (f.x-0.5+turn*1.75)*TAU
				lat = (0.5-f.y-0.032*sin(TAU*(turn*2.0+f.w)))*PI
			elif label=="gas":
				var eye: Vector3 = body._surface.get_shader_parameter("storm_center")
				lon = eye.x+turn*TAU
				lat = eye.y
			var dir: Vector3 = body._axis*Vector3(sin(lon)*cos(lat),sin(lat),cos(lon)*cos(lat))
			# Keep specular reflections away from the eye when inspecting the clouds.
			var score := -absf(dir.dot(light)-(-0.90 if night else 0.68))
			if score>best:
				best = score
				result = {"dir":dir,"time":turn*body._period}
	return result

func aim(body, pose: Dictionary) -> void:
	system.seek(pose.time)
	camera.look_at_from_position(body.position+pose.dir*body.radius_m*2.42,body.position,Vector3.UP)
	system.project()

func check_weather(body, label: String) -> void:
	for b in system.get_children():
		b.visible = b==body
	var pose := locate(body,label,false)
	aim(body,pose)
	var live := await capture(label)
	body._surface.set_shader_parameter("weather_enabled",false)
	var base := await capture(label+"_off")
	body._surface.set_shader_parameter("weather_enabled",true)
	var changed := difference(live,base)
	print(label," weather samples ",changed," t=",pose.time," dir=",pose.dir)
	check(changed>70,label+" visible at close range")
	system.paused = true
	system._process(5.0)
	check(system.elapsed==pose.time and difference(live,await capture())==0,label+" pause")
	system.paused = false
	system.speed = 2.0
	system._process(4.0)
	check(is_equal_approx(system.elapsed,pose.time+8.0),label+" speed")
	camera.look_at_from_position(body.position+pose.dir*body.radius_m*2.42,body.position,Vector3.UP)
	system.project()
	var later := await capture(label+"_later")
	body._surface.set_shader_parameter("weather_enabled",false)
	var later_base := await capture()
	body._surface.set_shader_parameter("weather_enabled",true)
	var animated := 0
	for x in range(320,960,3):
		for y in range(40,680,3):
			var a := live.get_pixel(x,y)-base.get_pixel(x,y)
			var b := later.get_pixel(x,y)-later_base.get_pixel(x,y)
			if absf(a.get_luminance()-b.get_luminance())>0.025:
				animated += 1
	check(animated>24,label+" weather evolves separately from surface")
	aim(body,pose)
	check(difference(live,await capture())==0,label+" reset")
	# Only advance this surface. Moons, their shadows and the rock belt
	# follow independent orbital clocks that need not repeat in four turns.
	system.seek(0.0)
	camera.look_at_from_position(body.position+pose.dir*body.radius_m*2.42,body.position,Vector3.UP)
	system.project()
	if body._belt:
		body._belt.visible = false
	var first := await capture()
	body.sample_time(4.0*body._period-0.001)
	body.project()
	var wrap := difference(first,await capture())
	print(label," clock wrap samples ",wrap)
	check(wrap<100,label+" clock wrap")
	if body._belt:
		body._belt.visible = true
	system.seek(0.0)

func check_lightning(body) -> void:
	for b in system.get_children():
		b.visible = b==body
	var pose := locate(body,body.spec.kind,true)
	aim(body,pose)
	var lit := await capture(body.name+"_flash")
	flash.button_pressed = false
	var quiet := await capture(body.name+"_quiet")
	var count := difference(lit,quiet)
	print(body.name," lightning samples ",count," t=",pose.time," dir=",pose.dir)
	check(not game.lightning and count>6 and count<2200,"local lightning "+body.name)
	flash.button_pressed = true
	check(difference(lit,await capture())==0,"toggle restores flash")
	camera.look_at_from_position(body.position+pose.dir*body.radius_m*18.0,body.position,Vector3.UP)
	system.seek(pose.time)
	var far := await capture()
	flash.button_pressed = false
	check(difference(far,await capture())==0,"no distant flashes")
	flash.button_pressed = true

func run() -> void:
	if root.size!=Vector2i(1280,720) or (folder!="" and DirAccess.make_dir_recursive_absolute(folder)!=OK):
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
	game.set_process(false)
	game.camrig.set_process(false)
	system.set_process(false)
	system.seek(0.0)
	flash = game.menu.find_child("SkyLightning",true,false) as CheckBox
	check(flash!=null and flash.disabled==not game._has_storms(),"lightning enabled only on supported skies")
	check(flash.button_pressed==not OS.get_cmdline_user_args().has("--lightning=0"),"CLI lightning")
	for b in system.get_children():
		if b.has_storms():
			check(b._surface.get_shader_parameter("lightning_enabled")==flash.button_pressed,"initial flash state")
	await capture("flight")
	var sky := game.menu.find_child("SkyToggle",true,false) as CheckBox
	flash.button_pressed = false
	sky.button_pressed = false
	check(flash.disabled,"no flashes without sky")
	sky.button_pressed = true
	check(not game.lightning and flash.disabled==not game._has_storms(),"sky toggle retains lightning setting")
	game.ui.visible = false
	game.fleet.visible = false
	game.fx.visible = false
	flash.button_pressed = not flash.disabled
	for b in system.get_children():
		if not b.has_surface():
			continue
		if b.has_storms():
			await check_lightning(b)
		if b.spec.kind in ["terran","ocean","desert"]:
			await check_weather(b,b.spec.kind)
		if b.spec.kind=="ice" or (b.spec.kind=="terran" and not system.has_node("ice")):
			await check_weather(b,"aurora")
	for b in system.get_children():
		b.visible = true
	game._to_menu()
	game.ui.visible = true
	await capture("menu")
	print("WEATHER failures ",failures)
	quit(0 if failures==0 else 1)
