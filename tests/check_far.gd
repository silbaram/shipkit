extends SceneTree
# Run after importing a game pack in the prototype with the default FAR distance.
const PACK := "res://ships/game/"
var failures := 0

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func check_ship(scene: Node, row: Dictionary) -> void:
	var id := str(row.file).get_basename()
	var hull := scene.find_child(id, true, false) as MeshInstance3D
	var far := scene.find_child(row.far.node, true, false) as MeshInstance3D
	check(hull != null and far != null, id + " missing hull or FAR node")
	if not hull or not far:
		return
	check(hull.get_node_or_null(hull.visibility_parent) == far, id + " visibility parent")
	check(hull.get_parent() == far.get_parent() and hull.transform.is_equal_approx(far.transform), id + " alignment")
	var distance := float(row.far.distance_m)
	check(is_equal_approx(far.visibility_range_begin, distance), id + " switch distance")
	check(is_equal_approx(far.visibility_range_begin_margin, distance * 0.05), id + " switch margin")
	check(far.mesh.get_faces().size() == int(row.far.tris) * 3, id + " FAR triangles")
	check(far.mesh.get_surface_count() == 2, id + " FAR surfaces")
	var materials := []
	for i in hull.mesh.get_surface_count():
		materials.append(hull.mesh.surface_get_material(i))
	var names := []
	for i in far.mesh.get_surface_count():
		var material := far.mesh.surface_get_material(i) as BaseMaterial3D
		check(material != null and material in materials, id + " shared material " + str(i))
		if material:
			names.append(material.resource_name)
			if material.resource_name in ["hull", "hull_lights"]:
				check(material.albedo_texture != null and material.normal_texture != null, id + " hull textures")
			if material.resource_name == "hull_lights":
				check(material.emission_texture != null, id + " window emission")
	check("exhaust_burn" in names and ("hull" in names or "hull_lights" in names), id + " FAR materials")

func _initialize() -> void:
	var fleet = JSON.parse_string(FileAccess.get_file_as_string(PACK + "fleet.json"))
	if not fleet is Array or fleet.is_empty():
		push_error("Expected an imported game pack in " + PACK)
		quit(1)
		return
	for row in fleet:
		var packed := load(PACK + row.file) as PackedScene
		check(packed != null and row.has("far"), str(row.file) + " missing scene or FAR data")
		if packed and row.has("far"):
			var scene := packed.instantiate()
			check_ship(scene, row)
			scene.free()
	print("FAR ships ", fleet.size(), ", failures ", failures)
	quit(1 if failures else 0)
