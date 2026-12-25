@tool
extends EditorScenePostImportPlugin
# Import steps for glTF ships. Ships from shipkit carry extras.shipkit on the ship node; only they are turned and get
# their collision moved. MSFT_lod is read from any glTF file.
#  Forward: shipkit builds ships nose along +X. _pre_process turns the whole ship to Godot's forward (-Z) before Godot
#    makes its shadow mesh and LODs: mesh data, the MSFT_lod meshes, collision points and every node's transform, so a
#    socket's -Z (its -basis.z) is the way it fires or blows. Import option shipkit/forward picks another way.
#  Collision: Godot makes the -convcolonly node a StaticBody3D under the ship. When the scene root is a physics body
#    (Import dock: Root Type, e.g. RigidBody3D, CharacterBody3D or Area3D), its shapes move straight under the root
#    and the StaticBody3D goes. Otherwise it stays: a StaticBody3D for a ship that doesn't move.
#  LODs: the MSFT_lod meshes kept by msft_lod_gltf.gd go into the finished mesh as its LODs, replacing Godot's own
#    (made after msft_lod_gltf.gd ran). Each surface (one per material) gets the LOD meshes' vertices appended to its
#    own, and one index list per level; the renderer then picks a level by its error, like Godot's own. The shadow
#    mesh (positions only, for depth and shadow passes) is made again from them with the same levels: the renderer
#    picks the level on the mesh and draws it from the shadow mesh, and Godot's own shadow mesh has Godot's levels
#    (often none), which crashed the Compatibility renderer once a ship's shadow was drawn at a far level.
#  Far mesh: a shipkit ship carries one more mesh outside the scene, the whole ship (turrets at rest) with two
#    materials and LODs of its own. It becomes a MeshInstance3D <ship>_FAR beside the ship, visible from far_m metres
#    (extras; times the import option shipkit/far_distance, 0 = none), and the ship node's visibility_parent, so the
#    ship and everything under it (turrets) are drawn only nearer than that: a far ship is 2 draw calls, not 5-20.
#  Materials: keep the hull's vertex paint and remove the depth pre-pass on alpha-blended markings.

const META := "_msft_lod"
const FAR := "_shipkit_far"
const FORWARD := "shipkit/forward"
const FAR_SCALE := "shipkit/far_distance"
const FAR_MARGIN := 0.05  # hysteresis, share of the distance: a ship at the edge doesn't flip every frame
const WAYS := ["-Z (Godot forward)", "+Z (glTF model front)", "+X (as exported)"]
# Exact turns about +Y (columns: where +X, +Y, +Z go). -Z: +X -> -Z, left (-Z) -> -X. +Z: +X -> +Z.
const TURNS := [Basis(Vector3(0, 0, -1), Vector3(0, 1, 0), Vector3(1, 0, 0)),
		Basis(Vector3(0, 0, 1), Vector3(0, 1, 0), Vector3(-1, 0, 0)), Basis()]

func _get_import_options(path: String) -> void:
	if path.get_extension().to_lower() in ["glb", "gltf"]:
		add_import_option_advanced(TYPE_INT, FORWARD, 0, PROPERTY_HINT_ENUM, ",".join(WAYS))
		add_import_option_advanced(TYPE_FLOAT, FAR_SCALE, 1.0, PROPERTY_HINT_RANGE, "0,4,0.05")

func _pre_process(scene: Node) -> void:
	if not _is_shipkit(scene):
		return
	var way = get_option_value(FORWARD)  # null in an .import file written before the add-on: the default
	var turn: Basis = TURNS[clampi(int(way) if way != null else 0, 0, TURNS.size() - 1)]
	if turn != Basis():
		_turn(scene, scene, turn, {})

func _post_process(scene: Node) -> void:
	var far = get_option_value(FAR_SCALE)
	_walk(scene, scene, float(far) if far != null else 1.0)
	if _is_shipkit(scene):
		_materials(scene, {})
	if scene is CollisionObject3D and _is_shipkit(scene):
		_shapes_to_root(scene as CollisionObject3D)

func _is_shipkit(node: Node) -> bool:
	if node.has_meta("extras") and node.get_meta("extras") is Dictionary and node.get_meta("extras").has("shipkit"):
		return true
	for child in node.get_children():
		if _is_shipkit(child):
			return true
	return false

# Turns everything under root by r about root's origin: geometry is turned where it is stored, and each node's
# transform T becomes r * T * r^-1, so a node's axes turn with the ship (a socket's old +X is its new -Z for -Z).
func _turn(node: Node, root: Node, r: Basis, done: Dictionary) -> void:
	if node != root and node is Node3D:
		var n := node as Node3D
		n.transform = Transform3D(r, Vector3.ZERO) * n.transform * Transform3D(r.inverse(), Vector3.ZERO)
	if node is ImporterMeshInstance3D and node.mesh:
		_turn_mesh(node.mesh, r, done)
	if node.has_meta(META):
		for m in node.get_meta(META)["meshes"]:
			_turn_mesh(m, r, done)
	if node.has_meta(FAR):
		var far: Dictionary = node.get_meta(FAR)
		_turn_mesh(far["mesh"], r, done)
		for m in far["lod"].get("meshes", []):
			_turn_mesh(m, r, done)
	if node is CollisionShape3D and node.shape:
		if node.shape is ConvexPolygonShape3D:
			if not done.has(node.shape):
				done[node.shape] = true
				var p: PackedVector3Array = node.shape.points
				for i in p.size():
					p[i] = r * p[i]
				node.shape.points = p
		else:  # shape kept as it is, node turned once more instead
			node.transform.basis = node.transform.basis * r
	for child in node.get_children():
		_turn(child, root, r, done)

func _turn_mesh(mesh: ImporterMesh, r: Basis, done: Dictionary) -> void:
	if done.has(mesh):
		return
	done[mesh] = true
	if mesh.get_blend_shape_count() > 0:
		push_warning("shipkit: mesh '%s' has blend shapes: not turned" % mesh.resource_name)
		return
	var surfaces := []
	for s in mesh.get_surface_count():
		var lods := {}
		for l in mesh.get_surface_lod_count(s):
			lods[mesh.get_surface_lod_size(s, l)] = mesh.get_surface_lod_indices(s, l)
		surfaces.append([mesh.get_surface_primitive_type(s), _turned(mesh.get_surface_arrays(s), r), lods,
				mesh.get_surface_material(s), mesh.get_surface_name(s), mesh.get_surface_format(s)])
	mesh.clear()
	for a in surfaces:
		mesh.add_surface(a[0], a[1], [], a[2], a[3], a[4], a[5])

func _turned(arrays: Array, r: Basis) -> Array:
	for t in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL]:
		if arrays[t] != null:
			var v: PackedVector3Array = arrays[t]
			for i in v.size():
				v[i] = r * v[i]
			arrays[t] = v
	if arrays[Mesh.ARRAY_TANGENT] != null:  # xyz turn, w (handedness) stays
		var tg: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT]
		for i in range(0, tg.size(), 4):
			var v := r * Vector3(tg[i], tg[i + 1], tg[i + 2])
			tg[i] = v.x
			tg[i + 1] = v.y
			tg[i + 2] = v.z
		arrays[Mesh.ARRAY_TANGENT] = tg
	return arrays

# Root Type made the root a physics body: its shapes must be its own children to count, so the shapes of the
# StaticBody3D Godot made from -convcolonly move up to the root, keeping where they are, and the StaticBody3D goes.
func _shapes_to_root(root: CollisionObject3D) -> void:
	for body in root.find_children("*", "StaticBody3D", true, false):
		for shape in body.get_children():
			if not shape is CollisionShape3D:
				continue
			var t := (shape as Node3D).transform
			var up: Node = body
			while up != root:
				t = (up as Node3D).transform * t
				up = up.get_parent()
			shape.owner = null  # set again below: an owner that is no ancestor while it moves makes Godot warn
			body.remove_child(shape)
			root.add_child(shape, true)
			shape.transform = t
			shape.owner = root
		if body.get_child_count() == 0:
			body.get_parent().remove_child(body)
			body.free()

# Markings and lamp lenses share the material 'lights', alphaMode BLEND (soft letter edges that fade with distance).
# Godot imports BLEND with a depth pre-pass: one more draw per ship, and markings (lifted a little off the plating)
# casting shadows. Plain alpha blending draws them once and casts none. They lie on an opaque hull, so nothing behind
# them can show through: drawn first among the transparent things (lowest priority), everything in front comes after.
# The see-through canopy of an ultra ship (material 'canopy', BLEND too) keeps the usual priority: its cockpit would lie
# in the shadow of the glass.
# Only the material the file made (no resource path): a material the user put in its place is theirs.
func _materials(node: Node, done: Dictionary) -> void:
	if node is MeshInstance3D and (node as MeshInstance3D).mesh:
		var mesh := (node as MeshInstance3D).mesh
		for s in mesh.get_surface_count():
			var m := mesh.surface_get_material(s) as BaseMaterial3D
			if not m or done.has(m) or not m.resource_path.is_empty():
				continue
			# Some Godot imports retain COLOR_0 but leave the hull material white. Only
			# opt in on generated surfaces carrying this attribute, including older packs.
			if m.resource_name == "hull" and mesh is ArrayMesh \
					and (mesh as ArrayMesh).surface_get_format(s) & Mesh.ARRAY_FORMAT_COLOR:
				done[m] = true
				m.vertex_color_use_as_albedo = true
			elif m.resource_name in ["lights", "canopy"] \
					and m.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS:
				done[m] = true
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				if m.resource_name == "lights":
					m.render_priority = Material.RENDER_PRIORITY_MIN
	for child in node.get_children():
		_materials(child, done)

func _walk(node: Node, root: Node, far_scale: float) -> void:
	if node is MeshInstance3D and node.has_meta(META):
		var mi := node as MeshInstance3D
		if mi.mesh is ArrayMesh:
			mi.mesh = _with_lods(mi.mesh as ArrayMesh, mi.get_meta(META), mi.name)
		mi.remove_meta(META)
	for child in node.get_children():
		_walk(child, root, far_scale)
	if node.has_meta(FAR):  # after the children: the far node is added beside this one
		var data: Dictionary = node.get_meta(FAR)
		node.remove_meta(FAR)
		if node is MeshInstance3D and far_scale > 0.0 and node.get_parent():
			_add_far(node as MeshInstance3D, data, root, far_scale)

# The far mesh as a MeshInstance3D beside the ship, with the ship's materials, and the ship hidden beyond its distance.
func _add_far(ship: MeshInstance3D, data: Dictionary, root: Node, far_scale: float) -> void:
	var lod: Dictionary = data["lod"] if not data["lod"].is_empty() else {"meshes": [], "error_m": [], "coverage": []}
	# its levels and, if the ship has one (import option), a shadow mesh with the same levels
	var mesh := _with_lods((data["mesh"] as ImporterMesh).get_mesh(), lod, data["name"], ship.mesh != null and ship.mesh.shadow_mesh != null)
	if ship.mesh is ArrayMesh:  # the materials the ship ended up with (Godot may have replaced the glTF ones)
		for s in mesh.get_surface_count():
			var j := _surface_like(ship.mesh as ArrayMesh, mesh, s)
			if j >= 0:
				mesh.surface_set_material(s, ship.mesh.surface_get_material(j))
	var far := MeshInstance3D.new()
	far.name = data["name"]
	far.mesh = mesh
	far.transform = ship.transform
	far.cast_shadow = ship.cast_shadow
	far.layers = ship.layers
	far.gi_mode = ship.gi_mode
	far.visibility_range_begin = data["distance"] * far_scale
	far.visibility_range_begin_margin = far.visibility_range_begin * FAR_MARGIN
	ship.get_parent().add_child(far, true)
	ship.get_parent().move_child(far, ship.get_index() + 1)
	far.owner = root
	ship.visibility_parent = ship.get_path_to(far)

func _surface_like(ship: ArrayMesh, far: ArrayMesh, s: int) -> int:
	var mat := far.surface_get_material(s)
	for j in ship.get_surface_count():
		if ship.surface_get_name(j) == far.surface_get_name(s) \
				or (mat and ship.surface_get_material(j) and ship.surface_get_material(j).resource_name == mat.resource_name):
			return j
	return -1

func _with_lods(src: ArrayMesh, data: Dictionary, who: String, with_shadow := src.shadow_mesh != null) -> ArrayMesh:
	var levels: Array = data["meshes"]
	var error := _errors(data, src, levels.size(), who)
	var out := ArrayMesh.new()
	var shadow: ArrayMesh = ArrayMesh.new() if with_shadow else null  # the import option may turn it off
	for s in src.get_surface_count():
		var arrays := src.surface_get_arrays(s)
		var lods := {}
		var full: int = (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
		for k in levels.size():
			# Godot takes a level whose index list is shorter than the surface's own (RenderingServer
			# mesh_create_surface_data_from_arrays) and picks levels by distance alone. A level that lost this surface
			# draws none of it there (one degenerate triangle), so no piece of a finer level (a marking, a lamp lens)
			# stays drawn over a coarser hull; a level not shorter than LOD0 is left out (the level before stays).
			var j := _same_surface(levels[k], src, s)
			var more: Array = (levels[k] as ImporterMesh).get_surface_arrays(j) if j >= 0 else []
			var count: int = (more[Mesh.ARRAY_INDEX] as PackedInt32Array).size() if j >= 0 else 0
			if count == 0:
				if full > 3:
					lods[error[k]] = PackedInt32Array([0, 0, 0])
				continue
			if count >= full:
				continue
			lods[error[k]] = _append(arrays, more)
		var flags := src.surface_get_format(s) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], lods, flags)
		out.surface_set_name(s, src.surface_get_name(s))
		out.surface_set_material(s, src.surface_get_material(s))
		if shadow:
			_add_shadow_surface(shadow, arrays, lods, flags)
			shadow.surface_set_name(s, src.surface_get_name(s))
	out.resource_name = src.resource_name
	if shadow:
		shadow.resource_name = src.shadow_mesh.resource_name if src.shadow_mesh else src.resource_name + "_shadow"
	out.shadow_mesh = shadow
	out.lightmap_size_hint = src.lightmap_size_hint
	for m in src.get_meta_list():
		out.set_meta(m, src.get_meta(m))
	return out

# Godot's shadow mesh, made the way ImporterMesh.create_shadow_mesh makes it: one point per position, and the same
# levels, keyed by the same errors, so whatever level the renderer picks on the mesh exists on the shadow mesh.
func _add_shadow_surface(shadow: ArrayMesh, arrays: Array, lods: Dictionary, flags: int) -> void:
	var at := {}
	var points := PackedVector3Array()
	var remap := PackedInt32Array()
	for v in arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array:
		var i: int = at.get(v, -1)
		if i < 0:
			i = points.size()
			at[v] = i
			points.append(v)
		remap.append(i)
	var plain := []
	plain.resize(Mesh.ARRAY_MAX)
	plain[Mesh.ARRAY_VERTEX] = points
	plain[Mesh.ARRAY_INDEX] = _remapped(arrays[Mesh.ARRAY_INDEX], remap)
	var levels := {}
	for k in lods:
		levels[k] = _remapped(lods[k], remap)
	shadow.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, plain, [], levels, flags)

func _remapped(idx: PackedInt32Array, remap: PackedInt32Array) -> PackedInt32Array:
	var out := PackedInt32Array(idx)
	for i in out.size():
		out[i] = remap[out[i]]
	return out

# Error of each level in metres (the mesh's own units): what the renderer compares with the LOD threshold in pixels.
# shipkit writes it as extras.lod_error_m; for other files it comes from MSFT_screencoverage, read the way shipkit
# writes it (share of a 1920x1080 screen covered by the bounding sphere when the level's error is one pixel).
func _errors(data: Dictionary, src: ArrayMesh, n: int, who: String) -> Array:
	var e: Array = data["error_m"]
	if e.size() != n:
		var c: Array = data["coverage"]
		var r := src.get_aabb().size.length() / 2.0
		e = []
		for k in n:
			var cov: float = c[k] if k < c.size() and float(c[k]) > 0.0 else 0.01 / pow(4.0, k)
			e.append(r * sqrt(PI / (16.0 / 9.0 * 1080.0 * 1080.0 * cov)))
		if c.size() < n:
			push_warning("'%s': MSFT_lod without lod_error_m or MSFT_screencoverage, guessed LOD distances" % who)
	var out := []
	for k in n:  # dictionary keys: must grow
		out.append(maxf(float(e[k]), out[k - 1] * 1.001 if k > 0 else 0.0))
	return out

func _same_surface(level: ImporterMesh, src: ArrayMesh, s: int) -> int:
	var mat := src.surface_get_material(s)
	for j in level.get_surface_count():
		if level.get_surface_name(j) == src.surface_get_name(s) \
				or (mat and level.get_surface_material(j) and level.get_surface_material(j).resource_name == mat.resource_name):
			return j
	return -1

# Appends a level's vertices to arrays and returns its indices, shifted to point at them.
func _append(arrays: Array, more: Array) -> PackedInt32Array:
	var base: int = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var n: int = (more[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	for t in Mesh.ARRAY_MAX:
		if t == Mesh.ARRAY_INDEX or arrays[t] == null:
			continue
		var add = more[t]
		if add == null:  # the level lacks an attribute the ship has: fill it
			add = _filler(arrays[t], n, t)
		var grown = arrays[t]  # packed arrays are values: grow a copy and put it back
		grown.append_array(add)
		arrays[t] = grown
	var idx := PackedInt32Array(more[Mesh.ARRAY_INDEX])
	for i in idx.size():
		idx[i] += base
	return idx

func _filler(like, n: int, t: int):
	var f = like.duplicate()
	f.resize(0)
	var per := 4 if t in [Mesh.ARRAY_TANGENT, Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS] else 1
	f.resize(n * per)
	if t == Mesh.ARRAY_TANGENT:
		for i in n:
			f[i * 4] = 1.0
			f[i * 4 + 3] = 1.0
	return f
