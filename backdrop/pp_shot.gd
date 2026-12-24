extends SceneTree
# args: SKY_DIR SKY_SHADER GLB PP_DIR OUT_PREFIX
# space-3d sky + PixelPlanets sprites as far billboards (planets lit by the sky's sun via normal maps).
const FAR := 20000.0

func quad(tex: Texture2D, normal: Texture2D, dir: Vector3, deg: float, lit: bool) -> MeshInstance3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = tex
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL if lit else BaseMaterial3D.SHADING_MODE_UNSHADED
	if normal:
		m.normal_enabled = true
		m.normal_texture = normal
	var q := QuadMesh.new()
	var s := 2.0 * FAR * tan(deg_to_rad(deg) * 0.5)
	q.size = Vector2(s, s)
	var mi := MeshInstance3D.new()
	mi.mesh = q
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = dir.normalized() * FAR
	return mi

func tex(p: String) -> Texture2D:
	return ImageTexture.create_from_image(Image.load_from_file(p))

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var sky_dir: String = a[0]; var pp: String = a[3]
	root.size = Vector2i(1280, 720)
	var mat := ShaderMaterial.new()
	mat.shader = load(a[1])
	for f in ["front", "back", "left", "right", "top", "bottom"]:
		mat.set_shader_parameter("f_" + f, tex(sky_dir + "/%s.png" % f))
	var sky := Sky.new(); sky.sky_material = mat
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY; env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.35, 0.3, 0.4); env.ambient_light_energy = 0.5
	var we := WorldEnvironment.new(); we.environment = env
	root.add_child(we)
	var p: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(sky_dir + "/params.json"))
	var sun := Vector3(p.sun.pos[0], p.sun.pos[1], p.sun.pos[2]).normalized()
	var light := DirectionalLight3D.new()
	root.add_child(light)
	light.look_at_from_position(Vector3.ZERO, -sun, Vector3.UP)
	light.light_color = Color(p.sun.color[0], p.sun.color[1], p.sun.color[2]).lerp(Color.WHITE, 0.55)
	light.light_energy = 1.4
	var giant_dir := sun.rotated(Vector3.UP, deg_to_rad(-38)) + Vector3(0, 0.22, 0)
	var moon_dir := giant_dir.rotated(Vector3.UP, deg_to_rad(-13)) + Vector3(0, -0.05, 0)
	var galaxy_dir := Vector3(0.55, 0.35, 0.75)
	root.add_child(quad(tex(pp + "/star.png"), null, sun, 14.0, false))
	root.add_child(quad(tex(pp + "/giant.png"), tex(pp + "/giant_normal.png"), giant_dir, 42.0, true))
	root.add_child(quad(tex(pp + "/moon.png"), tex(pp + "/moon_normal.png"), moon_dir, 4.0, true))
	root.add_child(quad(tex(pp + "/galaxy.png"), null, galaxy_dir, 16.0, false))
	var doc := GLTFDocument.new(); var st := GLTFState.new()
	doc.append_from_file(a[2], st)
	var ship: Node3D = doc.generate_scene(st)
	for m in ship.find_children("*colonly*", "Node3D", true, false):   # a kit GLB's collision hull: the editor import
		m.free()                                    # makes it a shape, a scene loaded here would draw it
	root.add_child(ship)
	await process_frame
	var aabb := AABB(); var first := true
	for m in ship.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = (m as MeshInstance3D).global_transform * (m as MeshInstance3D).get_aabb()
		aabb = b if first else aabb.merge(b); first = false
	ship.position = -aabb.get_center()
	var r := aabb.size.length()
	var cam := Camera3D.new(); cam.fov = 60.0; cam.far = 50000.0
	root.add_child(cam)
	var views := [((sun + giant_dir.normalized()) * 0.5).normalized(), galaxy_dir.normalized()]
	for i in views.size():
		var look: Vector3 = views[i]
		var side := look.cross(Vector3.UP).normalized()
		cam.position = -look * r * 1.25 + Vector3.UP * r * 0.45 - side * r * 0.55
		cam.look_at(look * FAR * 0.2 + Vector3.UP * r * 0.15, Vector3.UP)
		for k in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(a[4] + "_%d.png" % i)
	quit()
