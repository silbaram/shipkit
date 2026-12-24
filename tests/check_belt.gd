extends SceneTree
# Screen-space checks for the generated 1280x720 proto using a real renderer.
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

func capture(label := "") -> Image:
	for i in 3:
		await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if not folder.is_empty() and not label.is_empty():
		check(image.save_png(folder.path_join(label+".png"))==OK,"capture "+label)
	return image

func difference(a: Image, b: Image) -> float:
	var sum := 0.0
	for x in range(570,710,2):
		for y in range(290,430,2):
			sum += absf(a.get_pixel(x,y).get_luminance()-b.get_pixel(x,y).get_luminance())
	return sum/4900.0

func mean_light(image: Image) -> float:
	var sum := 0.0
	for x in range(590,690,2):
		for y in range(310,410,2):
			sum += image.get_pixel(x,y).get_luminance()
	return sum/2500.0

# Trace an instance independently of the GPU's middle-lane-relative rotation.
func centre(body, index: int, seconds: float) -> Vector3:
	var rock: Transform3D = body._belt.multimesh.get_instance_transform(index)
	var spin := TAU*fposmod(seconds/[960.0,840.0,1080.0][index%3],1.0)
	return body.position+body._axis*rock.origin.rotated(Vector3.UP,spin)

func track(body, index: int, seconds: float) -> void:
	system.seek(seconds)
	var target := centre(body,index,seconds)
	var outward: Vector3 = (target-body.position).normalized()
	var sun: Vector3 = (system.get_node("star").position-target).normalized()
	var size: float = body._belt.multimesh.get_instance_transform(index).basis.get_scale().length()/sqrt(3.0)
	var eye: Vector3 = target+(outward+sun*0.38+body._axis.y*0.19).normalized()*size*2.2
	cam.look_at_from_position(eye,target,Vector3.UP)
	system.project()

func inspect(body, index: int, label: String) -> void:
	system.seek(0)
	var pole: Vector3 = body._axis.y
	var start: Vector3 = (centre(body,index,0)-body.position).slide(pole)
	var goal: Vector3 = body.sun_direction.slide(pole).rotated(pole,0.82)
	var t: float = fposmod(start.signed_angle_to(goal,pole)/TAU,1.0)*[960,840,1080][index%3]
	track(body,index,t)
	var live := await capture(label)
	body._belt.visible = false
	var base := await capture()
	body._belt.visible = true
	var visibility := difference(live,base)
	print(label," i=",index," t=",t," visible=",visibility)
	check(visibility>0.055,label+" on predicted orbit")
	system.paused = true
	system._process(4.0)
	check(system.elapsed==t and difference(live,await capture())==0.0,label+" pause")
	system.paused = false
	system.speed = 2.0
	system._process(6.0)
	check(is_equal_approx(system.elapsed,t+12.0),label+" speed")
	track(body,index,t+12.0)
	check(difference(live,await capture(label+"_later"))>0.012,label+" spin")
	track(body,index,t)
	check(difference(live,await capture())==0.0,label+" replay")
	# The planet does not share the belt's joint period. Keep its position,
	# lighting and our camera fixed while advancing just the local clock.
	body.sample_time(t+60480.0)
	body.project()
	check(difference(live,await capture())<0.005,label+" joint period")
	system.seek(t)

func check_shadow(body) -> void:
	# Look outwards from the planet side and move just the shader's light
	# across the limb. This works for both low and high stellar inclinations.
	system.seek(0)
	var target := centre(body,0,0)
	var toward: Vector3 = (body.position-target).normalized()
	var pole: Vector3 = body._axis.y
	var eye: Vector3 = target+(toward+pole*0.35)*body.radius_m*0.12
	cam.look_at_from_position(eye,target,Vector3.UP)
	system.seek(0)
	var mat: ShaderMaterial = body._rock_material
	var normal: Vector4 = mat.get_shader_parameter("source")
	var label: String = body.name
	mat.set_shader_parameter("source",Vector4(toward.x,toward.y,toward.z,0.045)*30.0)
	var shade := await capture(label+"_shadow")
	var tilted := (toward+pole*0.89).normalized()
	mat.set_shader_parameter("source",Vector4(tilted.x,tilted.y,tilted.z,0.045)*30.0)
	var day := await capture(label+"_light")
	mat.set_shader_parameter("source",normal)
	print(label," shadow/day ",mean_light(shade)," / ",mean_light(day))
	check(mean_light(day)>mean_light(shade)*1.6,label+" parent blocks sunlight")

func inspect_belt(body) -> void:
	for b in system.get_children():
		b.visible = b==body
	var mm: MultiMesh = body._belt.multimesh
	var samples := [-1,-1,-1]
	var kinds := [0,0,0]
	check(mm.instance_count==320 and mm.use_colors and mm.use_custom_data,"instancing")
	for i in mm.instance_count:
		var tr := mm.get_instance_transform(i)
		var radius: float = tr.origin.length()/body.radius_m
		check(absf(radius-[2.31,2.12,2.51][i%3])<0.052,"lane "+str(i))
		check(radius+tr.basis.get_scale().length()/body.radius_m<2.65,"orbit clearance")
		var material := roundi(mm.get_instance_color(i).a*2.0)
		kinds[material] += 1
		if samples[material]<0:
			samples[material] = i
	print(body.name," stone/iron/ice ",kinds," layout=",hash(mm.buffer))
	check(not samples.has(-1),"all materials")
	for j in 3:
		if samples[j]>=0:
			await inspect(body,samples[j],body.name+["_stone","_iron","_ice"][j])
	for lane in 3:
		track(body,lane,216.0)
		var live := await capture(body.name+"_lane"+str(lane))
		body._belt.visible = false
		var plain := await capture()
		body._belt.visible = true
		check(difference(live,plain)>0.01,"track lane "+str(lane))
	await check_shadow(body)
	system.seek(0)
	var eye: Vector3 = body.position+body._axis*Vector3(0.46,3.75,4.25)*body.radius_m
	cam.look_at_from_position(eye,body.position,Vector3.UP)
	system.seek(0.0)
	var dusty := await capture(body.name+"_wide")
	body._belt_dust.visible = false
	var clean := await capture(body.name+"_clear")
	var changed := 0
	for x in range(0,1280,4):
		for y in range(0,720,4):
			if absf(dusty.get_pixel(x,y).get_luminance()-clean.get_pixel(x,y).get_luminance())>0.02:
				changed += 1
	check(changed>100,"dust beside the rocks")
	system.seek(180.0)
	await capture(body.name+"_wide_later")
	# Check the neighbouring bands on both sides of the middle clock's reset.
	for index in [1,2]:
		track(body,index,959.999)
		var earlier := await capture()
		track(body,index,960.001)
		check(difference(earlier,await capture())<0.012,"continuous at 960 s")
	cam.look_at_from_position(body.position+body._axis.y*body.radius_m*60.0,body.position,body._axis.z)
	system.seek(0.0)
	check(not body._belt_dust.visible and mm.visible_instance_count==0,"distant debris culled")

func run() -> void:
	if root.size!=Vector2i(1280,720) or (folder!="" and DirAccess.make_dir_recursive_absolute(folder)!=OK):
		quit(1)
		return
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	for i in 12:
		await RenderingServer.frame_post_draw
	if not game.pilot or not game.pilot.model or not game.bodies:
		push_error("Import a proto project and start a test flight")
		quit(1)
		return
	system = game.bodies
	cam = game.camrig.cam
	game.set_process(false)
	game.camrig.set_process(false)
	system.set_process(false)
	system.seek(0)
	await capture("flight")
	game.ui.visible = false
	game.fx.visible = false
	game.fleet.visible = false
	var count := 0
	for b in system.get_children():
		check((b._belt!=null)==(b.has_surface() and b.spec.has("ring")),b.name+" belt presence")
		if b._belt:
			await inspect_belt(b)
			count += 1
	print("BELTS ",count," failures ",failures)
	quit(0 if failures==0 else 1)
