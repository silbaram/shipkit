@tool
extends EditorPlugin
# msft_lod_gltf.gd keeps the MSFT_lod meshes of a ship while the glTF file is read (Godot would drop them: they are
# not in the scene). ship_import.gd turns shipkit ships to face -Z before Godot builds meshes, moves their collision
# shape under the root when Root Type is a physics body, and puts the kept meshes into the finished mesh as its LODs
# (a second step, because Godot remakes mesh LODs itself in between).
# Here: mipmaps for the texture files shipkit ships share (see _on_reimported).

var _gltf: GLTFDocumentExtension
var _post: EditorScenePostImportPlugin

func _enter_tree() -> void:
	_gltf = preload("msft_lod_gltf.gd").new()
	GLTFDocument.register_gltf_document_extension(_gltf)
	_post = preload("ship_import.gd").new()
	add_scene_post_import_plugin(_post)
	EditorInterface.get_resource_filesystem().resources_reimported.connect(_on_reimported)

func _exit_tree() -> void:
	EditorInterface.get_resource_filesystem().resources_reimported.disconnect(_on_reimported)
	GLTFDocument.unregister_gltf_document_extension(_gltf)
	remove_scene_post_import_plugin(_post)

# shipkit ships point to shared texture files (textures/ in the pack) instead of carrying them, so Godot imports one
# copy for every ship. Godot imports a texture file with the project defaults, mipmaps off, until the editor first
# draws it in 3D; a texture it extracts from a glTF file gets mipmaps at once. After a shipkit ship is imported, its
# textures still in that first state (mipmaps off, 3D not yet detected) get mipmaps on and are imported again.
func _on_reimported(paths: PackedStringArray) -> void:
	var again := PackedStringArray()
	for path in paths:
		if not path.get_extension().to_lower() in ["glb", "gltf"]:
			continue
		for tex in _shipkit_textures(path):
			if tex in again:
				continue
			var cf := ConfigFile.new()
			if cf.load(tex + ".import") != OK or cf.get_value("remap", "importer", "") != "texture":
				continue
			if cf.get_value("params", "mipmaps/generate", true) or int(cf.get_value("params", "detect_3d/compress_to", 0)) == 0:
				continue
			cf.set_value("params", "mipmaps/generate", true)
			if cf.save(tex + ".import") == OK:
				again.append(tex)
	if not again.is_empty():
		print("shipkit: mipmaps on for shared textures: ", ", ".join(again))
		EditorInterface.get_resource_filesystem().reimport_files(again)

# Image files a shipkit glTF file points to (none if the file isn't from shipkit).
func _shipkit_textures(path: String) -> PackedStringArray:
	var out := PackedStringArray()
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return out
	var text := ""
	if path.get_extension().to_lower() == "glb":
		if f.get_32() != 0x46546C67:  # "glTF"
			return out
		f.get_32()
		f.get_32()
		var n := f.get_32()
		if f.get_32() != 0x4E4F534A:  # JSON chunk
			return out
		text = f.get_buffer(n).get_string_from_utf8()
	else:
		text = f.get_as_text()
	var js = JSON.parse_string(text)
	if not js is Dictionary or not (js.get("nodes", []) as Array).any(
			func(n): return n is Dictionary and n.get("extras", {}) is Dictionary and n.get("extras", {}).has("shipkit")):
		return out
	for im in js.get("images", []):
		var uri: String = im.get("uri", "") if im is Dictionary else ""
		if uri != "" and not uri.begins_with("data:"):
			out.append(path.get_base_dir().path_join(uri.uri_decode()).simplify_path())
	return out
