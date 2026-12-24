extends SceneTree
# godot --headless --path bench --script res://check_paint.gd
# Optional pack paths after -- (for example res://ships/game res://ships/hi).
# Inspect the actual imported materials. The GLB containing COLOR_0 alone is insufficient.

var ships := 0
var marked := 0
var errors := 0

func _initialize() -> void:
	var folders := OS.get_cmdline_user_args()
	if folders.is_empty():
		folders.append("res://ships/game")
	for folder in folders:
		var path := folder.path_join("fleet.json")
		if not FileAccess.file_exists(path):
			push_error("Missing " + path)
			errors += 1
			continue
		var rows = JSON.parse_string(FileAccess.get_file_as_string(path))
		if not rows is Array or rows.is_empty():
			push_error("Invalid or empty " + path)
			errors += 1
			continue
		for row in rows:
			_check(folder.path_join(row.file), int(row.get("markings", {}).get("tris", 0)))
	print("Shipkit paint: %d ships, %d marked, %d errors" % [ships, marked, errors])
	quit(0 if ships > 0 and errors == 0 else 1)

func _check(path: String, expected_marking_tris: int) -> void:
	var scene := load(path) as PackedScene
	if scene == null:
		push_error("Failed to load " + path)
		errors += 1
		return
	var ship := scene.instantiate()
	ships += 1
	var hulls := 0
	var atlas_indices := 0
	var nodes := ship.find_children("*", "MeshInstance3D", true, false)
	if ship is MeshInstance3D:
		nodes.append(ship)
	for node in nodes:
		var mesh := (node as MeshInstance3D).mesh as ArrayMesh
		if not mesh:
			continue
		for s in mesh.get_surface_count():
			var m := mesh.surface_get_material(s) as BaseMaterial3D
			if not m:
				continue
			if m.resource_name == "hull":
				hulls += 1
				if not m.vertex_color_use_as_albedo or not (mesh.surface_get_format(s) & Mesh.ARRAY_FORMAT_COLOR):
					push_error("%s %s surface %d lost hull paint" % [path, node.name, s])
					errors += 1
			if m.resource_name == "lights":
				if m.transparency != BaseMaterial3D.TRANSPARENCY_ALPHA:
					push_error("%s %s surface %d has a marking depth pre-pass" % [path, node.name, s])
					errors += 1
				if m.albedo_texture and mesh.surface_get_format(s) & Mesh.ARRAY_FORMAT_TEX_UV:
					atlas_indices += mesh.surface_get_array_index_len(s)
	# Lamp lenses share this material. Its LOD0 geometry must at least cover the
	# marking triangles declared by the pack, even if the importer dropped a surface.
	if expected_marking_tris > 0:
		if atlas_indices < expected_marking_tris * 3:
			push_error(path + " missing marking atlas, UVs or marking geometry")
			errors += 1
		else:
			marked += 1
	if not hulls:
		push_error(path + " missing hull material")
		errors += 1
	ship.free()
