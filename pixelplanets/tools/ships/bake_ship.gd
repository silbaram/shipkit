# Bakes a ship model (GLB, e.g. from shipkit) into orthographic pictures, one per
# heading, for shipkit.py pixel ships to shrink into pixel sprites.
#   godot --path PIXELPLANETS --rendering-driver opengl3 --rendering-method gl_compatibility \
#         -s res://tools/ships/bake_ship.gd -- SHIP.glb OUT_DIR METRES_PER_PIXEL DIRECTIONS SUPERSAMPLE SQUASH AZIMUTH_DEG
# Writes OUT_DIR/info.json, and for each heading i: color_i.png (flat colour, glowing
# parts in their glow colour), normal_i.png (screen-space normals, green = up) and
# glow_i.png (white where the ship glows).
# Heading i turns +X toward +Z by i * 360 / DIRECTIONS degrees in the world plane.
# At 45 degrees camera azimuth, these axes project down-right and down-left.
extends SceneTree

const NORMAL_SHADER = """
shader_type spatial;
render_mode unshaded, cull_disabled;
void fragment() {
	// view space: x right, y up, z toward the camera = a normal map's own axes
	vec3 n = normalize(NORMAL) * 0.5 + 0.5;
	ALBEDO = n;
}
"""
const MASK_SHADER = """
shader_type spatial;
render_mode unshaded, cull_disabled;
uniform float glow = 0.0;
void fragment() { ALBEDO = vec3(glow); }
"""

func _initialize():
	var a = OS.get_cmdline_user_args()
	var glb: String = a[0]
	var out_dir: String = a[1]
	var mpp := float(a[2])
	var dirs := int(a[3])
	var ss := int(a[4])
	var squash := float(a[5]) if a.size() > 5 else 1.0
	var azimuth := deg_to_rad(float(a[6])) if a.size() > 6 else 0.0
	var lift := sqrt(1.0 - squash * squash)
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(glb, state) != OK:
		push_error("cannot read " + glb)
		quit(1)
		return
	var ship: Node3D = doc.generate_scene(state)
	var meshes: Array[MeshInstance3D] = []
	var sockets := {}
	_collect(ship, meshes, sockets)
	if meshes.is_empty():
		push_error("no ship mesh in " + glb)
		quit(1)
		return
	# the sprite turns about the middle of the ship seen from above (x, z), and
	# reaches as far as the furthest corner from there
	var all := AABB()
	var first := true
	for m in meshes:
		var box: AABB = _xf(m) * m.get_aabb()
		all = box if first else all.merge(box)
		first = false
	var mid := all.get_center()
	if squash == 1.0:
		mid.y = 0.0
	var reach := 0.0
	for m in meshes:
		var box: AABB = _xf(m) * m.get_aabb()
		for i in 8:
			var p := box.get_endpoint(i) - mid
			var radius := Vector2(p.x, p.z).length()
			reach = maxf(reach, maxf(radius, radius * squash + absf(p.y) * lift))
	var cell := 2 * int(ceil(reach / mpp)) + 4
	if cell * ss > 8192 or cell * mini(dirs, 8) > 16384:
		push_error("Ship sprite too large. Increase --mpp or reduce --supersample.")
		ship.free()
		quit(1)
		return
	var vp := SubViewport.new()
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_DISABLED
	vp.size = Vector2i(cell * ss, cell * ss)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var we := WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	var pivot := Node3D.new()
	vp.add_child(pivot)
	pivot.add_child(ship)
	ship.position -= mid
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = cell * mpp
	cam.near = 0.05
	cam.far = 1000.0
	vp.add_child(cam)
	var offset := Vector3(0, squash, lift) * 200
	var up := Vector3(0, lift, -squash)
	if azimuth != 0.0:
		offset = offset.rotated(Vector3.UP, azimuth)
		up = up.rotated(Vector3.UP, azimuth)
	cam.look_at_from_position(offset, Vector3.ZERO, up)
	cam.current = true
	# three looks at the same geometry: colour, normals, glow mask
	var looks := {"color": {}, "normal": {}, "glow": {}}
	var normal_mat := ShaderMaterial.new()
	var ns := Shader.new()
	ns.code = NORMAL_SHADER
	normal_mat.shader = ns
	var ms := Shader.new()
	ms.code = MASK_SHADER
	var mask_on := ShaderMaterial.new()
	mask_on.shader = ms
	mask_on.set_shader_parameter("glow", 1.0)
	var mask_off := ShaderMaterial.new()
	mask_off.shader = ms
	for m in meshes:
		for s in m.mesh.get_surface_count():
			var src = m.get_active_material(s)
			var flat := StandardMaterial3D.new()
			var glows := false
			if src is BaseMaterial3D:
				flat.albedo_color = src.albedo_color
				flat.albedo_texture = src.albedo_texture
				flat.transparency = src.transparency
				# GLTFDocument can reuse a material first imported without vertex colours
				# (e.g. on the FAR mesh). Inspect this primitive's COLOR_0 instead.
				flat.vertex_color_use_as_albedo = (m.mesh.surface_get_format(s) & Mesh.ARRAY_FORMAT_COLOR) != 0
				flat.vertex_color_is_srgb = src.vertex_color_is_srgb
				glows = src.emission_enabled and src.emission.get_luminance() > 0.01
				if glows and src.albedo_texture == null:
					flat.albedo_color = src.emission
			flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			flat.cull_mode = BaseMaterial3D.CULL_DISABLED
			looks["color"][[m, s]] = flat
			looks["normal"][[m, s]] = normal_mat
			looks["glow"][[m, s]] = mask_on if glows else mask_off
	var dir := DirAccess.open(out_dir)
	if dir == null:
		DirAccess.make_dir_recursive_absolute(out_dir)
	var frames := []
	if squash != 1.0:
		# SceneTree._initialize runs before the camera enters the viewport.
		await process_frame
	for i in dirs:
		pivot.rotation = Vector3(0, -TAU * i / dirs, 0)
		if squash != 1.0:
			var frame := {}
			for key in sockets:
				var world := pivot.to_global(sockets[key] - mid)
				var px := cam.unproject_position(world) / ss - Vector2.ONE * cell * 0.5
				frame[key] = [snappedf(px.x, 0.0001), snappedf(px.y, 0.0001)]
			frames.append(frame)
		for look in looks:
			for key in looks[look]:
				key[0].set_surface_override_material(key[1], looks[look][key])
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			vp.get_texture().get_image().save_png("%s/%s_%d.png" % [out_dir, look, i])
	var sock := {}
	for k in sockets:
		var p: Vector3 = sockets[k] - mid
		sock[k] = [p.x, p.z]  # top view, metres from the middle: x = forward, z = screen down at heading 0
	var info := {"cell": cell, "supersample": ss, "metres_per_pixel": mpp, "directions": dirs,
		"reach_m": reach, "sockets_m": sock, "middle_m": [mid.x, mid.z],
		"size_m": [all.size.x, all.size.z]}
	if squash != 1.0:
		info["center_m"] = [mid.x, mid.y, mid.z]
		info["sockets_by_frame_px"] = frames
	var f := FileAccess.open(out_dir + "/info.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(info, "  "))
	f.close()
	quit()

func _collect(n: Node, meshes: Array[MeshInstance3D], sockets: Dictionary) -> void:
	var nm := String(n.name)
	if n is MeshInstance3D:
		# only the full-detail body: skip LODs and collision hulls
		if not (nm.ends_with("_FAR") or "_LOD" in nm or "convcolonly" in nm or "colonly" in nm or nm.ends_with("-col")):
			meshes.append(n)
		else:
			n.visible = false
	elif n is Node3D and nm.begins_with("socket_"):
		sockets[nm] = _pos(n)
	for c in n.get_children():
		_collect(c, meshes, sockets)

func _pos(n: Node3D) -> Vector3:
	return _xf(n).origin

func _xf(n: Node3D) -> Transform3D:
	var t := n.transform
	var p := n.get_parent()
	while p is Node3D:
		t = p.transform * t
		p = p.get_parent()
	return t
