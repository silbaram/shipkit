# Run in the exported example project with the sheets under res://fleet/.
extends SceneTree

func _initialize():
	verify.call_deferred()

func verify():
	var failures := 0
	var count := 0
	var sockets := 0
	var index = JSON.parse_string(FileAccess.get_file_as_string("res://fleet/ships.json"))
	for ship in index.ships:
		var meta = JSON.parse_string(FileAccess.get_file_as_string("res://fleet/" + ship.name + ".json"))
		var obj = load("res://fleet/" + ship.scene).instantiate()
		root.add_child(obj)
		if not obj.texture or not obj.normal_map or not obj.material.get_shader_parameter("glow_map"):
			failures += 1
		var cols := int(meta.columns)
		for i in int(meta.directions):
			var angle = TAU * i / meta.directions
			obj.heading = angle
			var c = meta.cell
			if obj.frame_index() != i or obj.region_rect != Rect2((i % cols)*c, floor(i/float(cols))*c, c, c):
				failures += 1
			count += 1
			for key in meta.sockets_px:
				var pos = meta.sockets_px[key]
				var p := Vector2(pos[0], pos[1])
				var expected := Vector2(p.x*cos(angle) - p.y*sin(angle), p.x*sin(angle) + p.y*cos(angle))
				if meta.has("sockets_by_frame_px"):
					var values = meta.sockets_by_frame_px[i][key]
					expected = Vector2(values[0], values[1])
				if obj.socket_position(key).distance_to(expected) > 0.001:
					failures += 1
				sockets += 1
			for offset in [-0.499, 0.499, 0.501]:
				obj.heading = angle + offset * TAU / meta.directions - TAU
				if obj.frame_index() != posmod(i + int(offset > 0.5), int(meta.directions)):
					failures += 1
			if meta.has("sockets_by_frame_px"):
				obj.heading = angle - 0.5 * TAU / meta.directions
				if obj.frame_index() != i:
					failures += 1
			obj.aim_at(obj.project_vector(Vector2.from_angle(angle)))
			if obj.frame_index() != i or obj.fire_vector().distance_to(Vector2(cos(angle), sin(angle) * obj.squash)) > 0.001:
				failures += 1
		obj.free()
	print("SHIP SCENES ", count, " sockets ", sockets, " failures ", failures)
	quit(0 if count > 0 and failures == 0 else 1)
