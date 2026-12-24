extends SceneTree
# args: SKY_DIR GLB OUT_PREFIX
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var sky_dir: String = a[0]
	root.size = Vector2i(1280, 720)
	var mat := ShaderMaterial.new()
	mat.shader = load("res://skybox_faces.gdshader")
	for f in ["front", "back", "left", "right", "top", "bottom"]:
		mat.set_shader_parameter("f_" + f, ImageTexture.create_from_image(Image.load_from_file(sky_dir + "/%s.png" % f)))
	var sky := Sky.new(); sky.sky_material = mat
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY; env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.ambient_light_energy = 0.6
	var we := WorldEnvironment.new(); we.environment = env
	root.add_child(we)
	var p: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(sky_dir + "/params.json"))
	var light := DirectionalLight3D.new()
	root.add_child(light)
	if p.sun != null:
		var s := Vector3(p.sun.pos[0], p.sun.pos[1], p.sun.pos[2]).normalized()
		light.look_at_from_position(Vector3.ZERO, -s, Vector3.UP if absf(s.y) < 0.99 else Vector3.FORWARD)
		light.light_color = Color(p.sun.color[0], p.sun.color[1], p.sun.color[2]).lerp(Color.WHITE, 0.5)
	else:
		light.rotation_degrees = Vector3(-40, 30, 0)
	var doc := GLTFDocument.new(); var st := GLTFState.new()
	doc.append_from_file(a[1], st)
	var ship: Node3D = doc.generate_scene(st)
	for m in ship.find_children("*colonly*", "Node3D", true, false):   # a kit GLB's collision hull: the editor import
		m.free()                                    # makes it a shape, a scene loaded here would draw it
	root.add_child(ship)
	await process_frame
	var aabb := AABB()
	for m in ship.find_children("*", "MeshInstance3D", true, false):
		aabb = aabb.merge((m as MeshInstance3D).global_transform * (m as MeshInstance3D).get_aabb()) if aabb.size != Vector3.ZERO else (m as MeshInstance3D).global_transform * (m as MeshInstance3D).get_aabb()
	ship.position = -aabb.get_center()
	var r := aabb.size.length()
	var cam := Camera3D.new(); cam.fov = 60.0
	root.add_child(cam)
	var i := 0
	for yaw in [30.0, 150.0, 260.0]:
		var dir := Vector3(sin(deg_to_rad(yaw)), 0.35, cos(deg_to_rad(yaw))).normalized()
		cam.look_at_from_position(dir * r * 1.1, Vector3.ZERO)
		for k in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(a[2] + "_%d.png" % i)
		i += 1
	quit()
