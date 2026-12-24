extends RefCounted

# Compatibility can stall on the first draw of a material that was initially
# outside the camera or hidden by the distance switch. Submit each distinct mesh
# once, behind the camera, without changing visibility or LOD of a live ship.
static func prepare(fleet: Node3D, camera: Camera3D) -> void:
	var samples := Node3D.new()
	var seen := {}
	var instances := fleet.find_children("*", "MeshInstance3D", true, false)
	fleet.add_child(samples)
	for instance in instances:
		var mesh: Mesh = instance.mesh
		if not mesh or seen.has(mesh):
			continue
		seen[mesh] = true
		var sample := MeshInstance3D.new()
		sample.mesh = mesh
		sample.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		samples.add_child(sample)
		var box := mesh.get_aabb()
		var distance := box.size.length() + 1.0
		sample.global_position = camera.global_position + camera.global_basis.z * distance - box.get_center()
		# Submit the mesh, but let the GPU clip every triangle before rasterization.
		sample.extra_cull_margin = distance + 10.0
	RenderingServer.frame_post_draw.connect(samples.queue_free, CONNECT_ONE_SHOT)
