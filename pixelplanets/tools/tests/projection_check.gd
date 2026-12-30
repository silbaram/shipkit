# Run against a standalone four-view comparison, with a real renderer.
extends SceneTree

var failures := 0


func _initialize() -> void:
	_check.call_deferred()


func expect(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)


func _check_aim(ship) -> void:
	var original: int = ship.directions
	ship.directions = 4
	ship.aim_at(Vector2.UP)
	expect(ship.frame_index() == 3 and ship.fire_vector().x > 0, "upward tie must fire to the right")
	for count in range(1, 65):
		ship.directions = count
		for frame in count:
			var middle: float = (frame + 0.5) * TAU / count
			for offset in [-0.00001, 0.0, 0.00001]:
				ship.aim_at(ship.project_vector(Vector2.from_angle(middle + offset)))
				var expected: int = frame if offset < 0 else (frame + 1) % count
				expect(ship.frame_index() == expected, "aim at half-step %d/%d offset %s" % [frame, count, offset])
	ship.directions = original
	ship.heading = 0.0


func _check() -> void:
	var lab = load("res://compare.tscn").instantiate()
	root.add_child(lab)
	var counts := 0
	for i in 4:
		var ship = lab.ships[i]
		var x: Vector2 = ship.project_vector(Vector2.RIGHT)
		var z: Vector2 = ship.project_vector(Vector2.DOWN)
		if i >= 2:
			_check_aim(ship)
			var slope := 1.0 / sqrt(3.0) if i == 2 else 0.5
			expect(x.is_equal_approx(Vector2(1, slope) / sqrt(2.0)), "wrong +X tile edge")
			expect(z.is_equal_approx(Vector2(-1, slope) / sqrt(2.0)), "wrong +Z tile edge")
			expect(is_equal_approx((x - z).length() / (x + z).length(), 1.0 / slope), "tile ratio")
		expect(ship.texture.normal_texture != null, "missing normal map")
		expect(ship.material.get_shader_parameter("glow_map") != null, "missing glow map")
		var meta = JSON.parse_string(FileAccess.get_file_as_string(ship.scene_file_path.get_basename() + ".json"))
		for frame in int(ship.directions):
			var angle: float = frame * TAU / ship.directions
			var bow := x * cos(angle) + z * sin(angle)
			ship.aim_at(bow)
			expect(ship.frame_index() == frame, "aim changed frame")
			expect(ship.fire_vector().is_equal_approx(bow), "fire vector differs from bow")
			if i >= 2:
				expect(ship.turn_point(x).is_equal_approx(bow), "ground-plane rotation")
			ship.heading = angle - TAU
			expect(ship.frame_index() == frame, "negative heading")
			for key in meta.sockets_px:
				var p = meta.sockets_px[key]
				var expected := Vector2(p[0], p[1]).rotated(angle)
				if meta.has("sockets_by_frame_px"):
					p = meta.sockets_by_frame_px[frame][key]
					expected = Vector2(p[0], p[1])
				expect(ship.socket_position(key).distance_to(expected) < .001, "socket mismatch: " + key)
			counts += 1
		ship.heading = 0.0
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		expect(root.get_texture().get_image().save_png(args[0]) == OK, "cannot save comparison")
	var event := InputEventKey.new()
	event.pressed = true
	for code in [KEY_RIGHT, KEY_RIGHT, KEY_S]:
		event.keycode = code
		lab._unhandled_key_input(event)
	await RenderingServer.frame_post_draw
	expect(lab.sockets and lab.ships[0].frame_index() == 1 and lab.ships[3].frame_index() == 2, "controls")
	if failures == 0:
		print("PROJECTIONS OK ", counts, " frames")
	quit(0 if failures == 0 else 1)
