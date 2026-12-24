# Compare the compact game mesh with the original full-layer geometry at the same origin.
extends SceneTree

func _initialize():
	_check.call_deferred()

func _check():
	var vp := SubViewport.new()
	vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var index = JSON.parse_string(FileAccess.get_file_as_string("res://fleet/ships.json"))
	var frames := 0
	var differences := 0
	for row in index.ships:
		var obj = load("res://fleet/" + row.scene).instantiate()
		vp.add_child(obj)
		if not obj.stack_data.has("regions") or obj.stack_data.regions.size() != obj.size.z:
			push_error("Re-export the game with compact geometry before checking it.")
			quit(1)
			return
		var compact = obj.hull.mesh
		var full = obj._make_mesh(obj.stack_data.bounds, [])
		if frames == 0 and not _shared_variants(vp, row.scene, obj, full):
			push_error("Reused incompatible mesh geometry for a shared slice atlas")
			quit(1)
			return
		for factor in [1, 2, 4, 0.25, 0.50, 0.83, 1.2, 1.73, 2.49]:
			var moving: bool = factor != floorf(factor)
			var radius := ceili(Vector3(obj.size).length() * factor / (2 * obj.density * obj.metres_per_pixel)) + 4
			obj.scale = Vector2.ONE * factor
			vp.size = Vector2i.ONE * radius * 2
			obj.position = Vector2.ONE * radius
			for degree in [0, 1, 3, 7, 9, 15, 22.5, 30, 41, 45, 51, 60, 73, 75, 89, 90, 95, 131, 137, 166, 180, 227, 270, 271, 313, 351, 355]:
				if moving:
					obj.position = Vector2.ONE * radius + Vector2(fposmod(degree * 0.37, 1.0), fposmod(degree * 0.19, 1.0))
				obj.heading = deg_to_rad(degree + (0.31 if moving else 0.0))
				obj.hull.mesh = full
				await RenderingServer.frame_post_draw
				var original := vp.get_texture().get_image()
				obj.hull.mesh = compact
				await RenderingServer.frame_post_draw
				var result := vp.get_texture().get_image()
				frames += 1
				if not original.get_used_rect().has_area() or original.get_data() != result.get_data():
					if differences < 5:
						print("Mismatch ", row.name, " scale ", factor, " angle ", degree)
					differences += 1
		obj.free()
	print("REGIONS frames ", frames, " different frames ", differences)
	quit(0 if frames > 0 and differences == 0 else 1)

func _shared_variants(vp: SubViewport, path: String, original, full: ArrayMesh) -> bool:
	var scene = load("res://fleet/" + path)
	var legacy = scene.instantiate()
	legacy.stack_data = legacy.stack_data.duplicate(true)
	legacy.stack_data.erase("regions")
	vp.add_child(legacy)
	var scaled = scene.instantiate()
	scaled.stack_data = scaled.stack_data.duplicate(true)
	scaled.stack_data.metres_per_pixel *= 0.5
	vp.add_child(scaled)
	var copy = scene.instantiate()
	vp.add_child(copy)
	var variant: WeakRef = weakref(scaled.hull.mesh)
	var valid: bool = legacy.atlas == original.atlas and scaled.atlas == original.atlas \
			and legacy.hull.mesh.surface_get_array_len(0) == full.surface_get_array_len(0) \
			and is_equal_approx(scaled.hull.mesh.custom_aabb.size.x, 2.0 * full.custom_aabb.size.x) \
			and copy.hull.mesh == original.hull.mesh
	legacy.free()
	scaled.free()
	copy.free()
	return valid and variant.get_ref() == null
