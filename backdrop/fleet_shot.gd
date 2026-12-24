extends SceneTree
# A small fleet of shipkit ships in front of a backdrop, for screenshots. Runs inside a `shipkit.py bench` project:
# the ships are res://ships/game/*.glb imported by the shipkit add-on, as a game imports them (LODs, forward -Z, the
# collision hull a shape, not a mesh), and this folder's sky shaders sit beside this script. fleet_test.py sets it up.
# args: SKY_DIR SKY_SHADER OUT_PREFIX [PP_DIR] [--ships=a,b,c] [--look=x,y,z]
#   SKY_DIR: space3d.py or pixelate_sky.py output (six faces + params.json); SKY_SHADER: res:// path of a sky shader.
#   PP_DIR: PixelPlanets sprites star.png, giant.png (+ giant_normal.png), moon.png (+ moon_normal.png), galaxy.png as
#   far billboards, one sprite pixel as big as one sky pixel; the star stands where the sky's sun is when the sky was
#   made with --hide-sun.
# Writes OUT_PREFIX_0..2.png (toward the sun, sun behind the camera, from the side; with --look one view only, from
# behind the fleet looking along x,y,z in Godot world axes: OUT_PREFIX_0.png) and prints one line
# "FLEET_SHOT {json}": draw calls / objects / primitives from the first view with a black background, with the sky,
# and with the sky and planets.

const Fleet := preload("res://backdrop/fleet.gd")
const FAR := 20000.0

var planets: Array[MeshInstance3D] = []

func _initialize() -> void:
	var args: Array[String] = []
	var names: Array = Fleet.SHIPS.duplicate()
	var look := Vector3.ZERO
	for x in OS.get_cmdline_user_args():
		if x.begins_with("--ships="):
			names = Array(x.trim_prefix("--ships=").split(",", false))
		elif x.begins_with("--look="):
			var v := x.trim_prefix("--look=").split(",")
			look = Vector3(float(v[0]), float(v[1]), float(v[2])).normalized()
		else:
			args.append(x)
	var sky_dir := args[0]
	var pp := args[3] if args.size() > 3 else ""
	root.size = Vector2i(1280, 720)
	# sky and light
	var p: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(sky_dir.path_join("params.json")))
	var mat := ShaderMaterial.new()
	mat.shader = load(args[1])
	var face_px := 1024
	for f in ["front", "back", "left", "right", "top", "bottom"]:
		var t := _tex(sky_dir.path_join(f + ".png"))
		mat.set_shader_parameter("f_" + f, t)
		face_px = t.get_width()
	var sky := Sky.new()
	sky.sky_material = mat
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.45
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)
	var sun := Vector3(0.3, 0.5, -0.8).normalized()
	var light := DirectionalLight3D.new()
	root.add_child(light)
	if p.get("sun") != null:
		sun = Vector3(p.sun.pos[0], p.sun.pos[1], p.sun.pos[2]).normalized()
		light.light_color = Color(p.sun.color[0], p.sun.color[1], p.sun.color[2]).lerp(Color.WHITE, 0.5)
	light.look_at_from_position(Vector3.ZERO, -sun, Vector3.UP if absf(sun.y) < 0.99 else Vector3.FORWARD)
	light.light_energy = 1.3
	# ships, biggest first into the slots, each with its lamps (ship_lights.gd) beside it
	var placed := Fleet.build(root, names)
	if placed.is_empty():
		quit(1)
		return
	await process_frame
	var box := Fleet.bounds(root.get_node("Fleet"))
	var c := box.get_center()
	var r := box.size.length() * 0.5
	# views: toward the sun (the sun off to one side), with the sun behind the camera, and across the light
	var d_sun := sun.slerp(_flat(sun), 0.5).rotated(Vector3.UP, deg_to_rad(22)).normalized()
	var d_lit := (-sun).slerp(_flat(-sun), 0.6).rotated(Vector3.UP, deg_to_rad(-28)).normalized()
	var d_side := (_flat(sun).rotated(Vector3.UP, deg_to_rad(90)) + Vector3(0, -0.25, 0)).normalized()
	var views := [d_sun, d_lit, d_side] if look == Vector3.ZERO else [look]
	if pp != "":
		# one per view: the star where the sun is (toward the sun), the galaxy opposite (sun behind), the giant and its
		# moon across the light, half lit (side)
		var px_deg := face_px / 90.0
		if p.get("sun_hidden", false):
			planets.append(_quad(pp.path_join("star"), sun, px_deg, false))
		planets.append(_quad(pp.path_join("galaxy"), d_lit.rotated(Vector3.UP, deg_to_rad(24)) + Vector3(0, 0.3, 0), px_deg, false))
		var g_dir := (d_side.rotated(Vector3.UP, deg_to_rad(-20)) + Vector3(0, 0.16, 0)).normalized()
		planets.append(_quad(pp.path_join("giant"), g_dir, px_deg, true))
		planets.append(_quad(pp.path_join("moon"), g_dir.rotated(Vector3.UP, deg_to_rad(-13)) + Vector3(0, -0.1, 0), px_deg, true))
		for q in planets:
			root.add_child(q)
	var cam := Camera3D.new()
	cam.fov = 55.0
	cam.near = 0.1
	cam.far = FAR * 2.5
	root.add_child(cam)
	cam.current = true
	# draw calls: plain background, sky, sky + planets (first view)
	_place(cam, views[0], c, r)
	var draws := {}
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	for q in planets:
		q.visible = false
	draws["plain"] = await _measure()
	env.background_mode = Environment.BG_SKY
	draws["sky"] = await _measure()
	if not planets.is_empty():
		for q in planets:
			q.visible = true
		draws["sky_planets"] = await _measure()
	for i in views.size():
		_place(cam, views[i], c, r)
		for k in 4:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(args[2] + "_%d.png" % i)
	print("FLEET_SHOT ", JSON.stringify({"ships": placed.map(func(x): return x[3]), "sun": [sun.x, sun.y, sun.z],
			"sun_hidden": p.get("sun_hidden", false), "planets": planets.size(), "draws": draws}))
	quit()

func _place(cam: Camera3D, d: Vector3, c: Vector3, r: float) -> void:
	cam.position = c - d * r * 2.0 + Vector3.UP * r * 0.25
	cam.look_at(c, Vector3.UP if absf(d.y) < 0.98 else Vector3.FORWARD)

func _measure() -> Dictionary:
	for k in 4:
		await process_frame
	return {"draws": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
			"objects": Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
			"primitives": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)}

func _flat(v: Vector3) -> Vector3:
	var f := Vector3(v.x, 0, v.z)
	return f.normalized() if f.length() > 1e-3 else Vector3.FORWARD

func _tex(path: String) -> Texture2D:
	var img := Image.load_from_file(path)
	return ImageTexture.create_from_image(img) if img else null

# a PixelPlanets sprite (NAME.png, NAME_normal.png if lit) as a far billboard, px_deg of its pixels to a degree (the
# sky's, so a planet pixel is a sky pixel); lit ones take the sun through their normal map
func _quad(name: String, dir: Vector3, px_deg: float, lit: bool) -> MeshInstance3D:
	var tex := _tex(name + ".png")
	var normal := _tex(name + "_normal.png") if lit else null
	var deg := tex.get_width() / px_deg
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
