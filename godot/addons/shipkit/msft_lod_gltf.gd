@tool
extends GLTFDocumentExtension
# Reads MSFT_lod on glTF nodes. The lower levels are nodes outside the scene, so Godot builds no node for them;
# keep their meshes and switch errors on the ship's node as metadata for ship_import.gd.
# Also keeps a shipkit ship's far mesh (extras.far_node: a node outside the scene, with LOD levels of its own) and the
# distance it takes over from (extras.far_m), for ship_import.gd to show it there.

const META := "_msft_lod"
const FAR := "_shipkit_far"

func _get_supported_extensions() -> PackedStringArray:
	return PackedStringArray(["MSFT_lod"])

func _import_preflight(state: GLTFState, extensions: PackedStringArray) -> Error:
	return OK  # also for files without MSFT_lod: a far mesh can come without levels

func _import_post(state: GLTFState, root: Node) -> Error:
	var json_nodes: Array = state.json.get("nodes", [])
	for i in json_nodes.size():
		var node := state.get_scene_node(i)
		if not node is ImporterMeshInstance3D:
			continue
		var lod := _levels(state, i, node.name)
		if not lod.is_empty():
			node.set_meta(META, lod)
		var extras: Dictionary = json_nodes[i].get("extras", {})
		if extras.has("far_node") and extras.has("far_m"):
			var f := _index(json_nodes, str(extras["far_node"]))
			var mesh: int = state.get_nodes()[f].mesh if f >= 0 else -1
			if mesh < 0:
				push_warning("'%s': far mesh '%s' not found" % [node.name, extras["far_node"]])
				continue
			node.set_meta(FAR, {"name": str(extras["far_node"]), "mesh": state.get_meshes()[mesh].mesh,
					"distance": float(extras["far_m"]), "lod": _levels(state, f, str(extras["far_node"]))})
	return OK

# The MSFT_lod meshes of node i and their switch errors, or {} if it has none.
func _levels(state: GLTFState, i: int, who: String) -> Dictionary:
	var json_node: Dictionary = state.json["nodes"][i]
	var lod: Dictionary = json_node.get("extensions", {}).get("MSFT_lod", {})
	if lod.is_empty():
		return {}
	var meshes: Array[ImporterMesh] = []
	for id in lod.get("ids", []):
		var gltf_node: GLTFNode = state.get_nodes()[int(id)]
		if gltf_node.mesh < 0:
			push_warning("MSFT_lod level %d of '%s' has no mesh: LODs skipped" % [int(id), who])
			return {}
		meshes.append(state.get_meshes()[gltf_node.mesh].mesh)
	if meshes.is_empty():
		return {}
	var extras: Dictionary = json_node.get("extras", {})
	return {"meshes": meshes, "error_m": extras.get("lod_error_m", []), "coverage": extras.get("MSFT_screencoverage", [])}

func _index(json_nodes: Array, name: String) -> int:
	for i in json_nodes.size():
		if json_nodes[i].get("name", "") == name:
			return i
	return -1
