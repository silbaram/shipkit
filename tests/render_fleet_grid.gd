# Run with --path pixelplanets -s <absolute script> -- <review root> <role> [role ...].
# GLBs are loaded directly so equally named ships in different packs remain independent.
extends SceneTree

const FACTIONS := ["vanguard", "corsair", "sovereign"]
const ACCENTS := [Color("85caff"), Color("ffae66"), Color("84e3ce")]
const CELL := Vector2i(252, 144)
const GAP := 8
const WIDTH := (252 + GAP) * 5 + 32
const HEIGHT := 58 + (144 + GAP) * 6 + 16

func _initialize():
	_review.call_deferred()

func _label(parent: Node, value: String, at: Vector2i, pixels: int, color: Color):
	var label := Label.new()
	label.text = value
	label.position = at
	label.add_theme_font_size_override("font_size", pixels)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)

func _model(parent: Node, path: String, at: Vector2i) -> bool:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return false
	var model := doc.generate_scene(state)
	if not model:
		return false
	var vp := SubViewport.new()
	vp.size = Vector2i(CELL.x * 2, (CELL.y - 22) * 2)
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	parent.add_child(vp)
	vp.add_child(model)
	var camera := Camera3D.new()
	vp.add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.look_at_from_position(Vector3(-0.45, 1, 0.72).normalized() * 180, Vector3.ZERO)
	var box := AABB()
	for m in model.find_children("*", "MeshInstance3D", true, false):
		var id := String(m.name)
		if "_LOD" in id or "_FAR" in id or "colonly" in id or id.ends_with("-col"):
			m.hide()
			continue
		# Runtime GLTFDocument skips the Shipkit editor import hook. Apply
		# the same hull vertex colours and decal blending as ship_import.gd.
		for surface in m.mesh.get_surface_count():
			var mat := m.get_active_material(surface) as BaseMaterial3D
			if not mat:
				continue
			if mat.resource_name == "hull" and m.mesh.surface_get_format(surface) & Mesh.ARRAY_FORMAT_COLOR:
				mat.vertex_color_use_as_albedo = true
			if mat.resource_name == "lights":
				mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				mat.render_priority = Material.RENDER_PRIORITY_MIN
		var bounds: AABB = (camera.global_transform.affine_inverse() * m.global_transform) * m.get_aabb()
		box = box.merge(bounds) if box.has_surface() else bounds
	if not box.has_surface():
		return false
	camera.translate_object_local(Vector3(box.get_center().x, box.get_center().y, 0))
	camera.size = maxf(box.size.y, box.size.x * vp.size.y / vp.size.x) * 1.08
	var env := Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("c0d4ff")
	env.ambient_light_energy = 0.48
	camera.environment = env
	for side in [false, true]:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-48, -36, 0) if not side else Vector3(-22, 154, 0)
		sun.light_energy = 0.87 if not side else 0.55
		vp.add_child(sun)
	var rect := TextureRect.new()
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	rect.texture = vp.get_texture()
	rect.position = at
	rect.size = Vector2(vp.size) / 2
	parent.add_child(rect)
	return true

func _review():
	var args := OS.get_cmdline_user_args()
	root.content_scale_size = Vector2i.ZERO
	root.size = Vector2i(WIDTH, HEIGHT)
	var folder := args[0].path_join("boards")
	DirAccess.make_dir_recursive_absolute(folder)
	for role in args.slice(1):
		var page := ColorRect.new()
		page.color = Color("0c131f")
		page.size = root.size
		root.add_child(page)
		_label(page, "SHIPKIT   /   " + role.to_upper(), Vector2i(20, 12), 23, Color("edf5ff"))
		_label(page, "GAME    ·    LOD 0    /    SEEDS  00 – 09    /    FIT TO CELL", Vector2i(WIDTH - 394, 20), 13, Color("9db3cd"))
		for i in FACTIONS.size():
			for seed in 10:
				var at := Vector2i(20 + (seed % 5) * (CELL.x + GAP), 58 + (i * 2 + seed / 5) * (CELL.y + GAP))
				var tile := ColorRect.new()
				tile.color = Color("182333")
				tile.size = CELL
				tile.position = at
				page.add_child(tile)
				var path := args[0].path_join("%s/game/%s_%02d.glb" % [FACTIONS[i], role, seed + 1])
				if not _model(page, path, at):
					push_error("Cannot review " + path)
					quit(1)
					return
				_label(page, "%s   /   %02d" % [FACTIONS[i].to_upper(), seed], at + Vector2i(10, CELL.y - 23), 12, ACCENTS[i])
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var shot := root.get_texture().get_image()
		if shot.get_size() != root.size or shot.save_png(folder.path_join(role + ".png")) != OK:
			push_error("Cannot save " + role)
			quit(1)
			return
		print("FLEET GRID ", role, " 30")
		page.free()
		await process_frame
	quit()
