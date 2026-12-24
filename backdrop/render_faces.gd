extends SceneTree
# Renders the six faces described in OUT/params.json with space3d.gdshader.
func _initialize() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var p: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(out + "/params.json"))
	var res := int(p.res)
	var vp := SubViewport.new()
	vp.size = Vector2i(res, res)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var rect := ColorRect.new()
	rect.size = Vector2(res, res)
	var mat := ShaderMaterial.new()
	mat.shader = load("res://space3d.gdshader")
	rect.material = mat
	vp.add_child(rect)
	var stars := PackedVector4Array()
	for s in p.stars:
		stars.append(Vector4(s[0], s[1], s[2], s[3]))
	mat.set_shader_parameter("star_count", stars.size())
	if stars.size() > 0:
		mat.set_shader_parameter("stars", stars)
	var nc := PackedVector4Array(); var no := PackedVector4Array(); var nf := PackedFloat32Array()
	for n in p.nebulae:
		nc.append(Vector4(n.color[0], n.color[1], n.color[2], n.scale))
		no.append(Vector4(n.offset[0], n.offset[1], n.offset[2], n.intensity))
		nf.append(n.falloff)
	mat.set_shader_parameter("nebula_count", nc.size())
	if nc.size() > 0:
		mat.set_shader_parameter("neb_color", nc)
		mat.set_shader_parameter("neb_offset", no)
		mat.set_shader_parameter("neb_falloff", nf)
	if p.sun != null:
		mat.set_shader_parameter("sun_on", not p.get("sun_hidden", false))
		mat.set_shader_parameter("sun_pos", Vector3(p.sun.pos[0], p.sun.pos[1], p.sun.pos[2]))
		mat.set_shader_parameter("sun_color", Vector3(p.sun.color[0], p.sun.color[1], p.sun.color[2]))
		mat.set_shader_parameter("sun_size", p.sun.size)
		mat.set_shader_parameter("sun_falloff", p.sun.falloff)
	for face in p.faces:
		var b: Array = p.faces[face]
		mat.set_shader_parameter("face_right", Vector3(b[0][0], b[0][1], b[0][2]))
		mat.set_shader_parameter("face_up", Vector3(b[1][0], b[1][1], b[1][2]))
		mat.set_shader_parameter("face_fwd", Vector3(b[2][0], b[2][1], b[2][2]))
		mat.set_shader_parameter("point_stars", ImageTexture.create_from_image(Image.load_from_file(out + "/ps_%s.png" % face)))
		await process_frame
		await process_frame
		await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png(out + "/%s.png" % face)
	quit()
