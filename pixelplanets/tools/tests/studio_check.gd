# Run by tests/check_studio_workflow.py in a fresh game with two Studio exports.
extends SceneTree

func _initialize():
	verify.call_deferred()

func verify():
	var ship = load("res://ships-fighter_01/fighter_01.tscn").instantiate()
	var oblique = load("res://ships-fighter_01-2/fighter_01.tscn").instantiate()
	root.add_child(oblique)
	oblique.heading = -PI / 2
	if oblique.frame_index() != 24 or oblique.sockets.is_empty() or not is_equal_approx(oblique.squash, 0.68):
		push_error("Oblique projection did not survive export")
		quit(1)
		return
	var system = load("res://system-sun-7/system.tscn").instantiate()
	root.add_child(ship)
	root.add_child(system)
	ship.heading = PI / 2
	if ship.frame_index() != 4 or not ship.texture or not ship.normal_map:
		push_error("The exported fighter must face down at frame 4 and have both textures.")
		quit(1)
		return
	var earth = system.get_node("Center/Orbit_earth")
	var moon = earth.get_node("Orbit_moon")
	var path = OS.get_cmdline_user_args()[0]
	var samples = JSON.parse_string(FileAccess.get_file_as_string(path))
	var worst := 0.0
	for sample in samples:
		for node in [earth, moon]:
			var p = sample[node.name.trim_prefix("Orbit_")]
			worst = maxf(worst, node.global_position.distance_to(Vector2(p[0], p[1])))
		earth._process(1.0 / 6.0)
		moon._process(1.0 / 6.0)
	if samples.size() != 61 or worst > 0.0001:
		push_error("Unexpected orbit sample count or position error: %s, %s px" % [samples.size(), worst])
		quit(1)
		return
	print("STUDIO OK ", samples.size() * 2, " positions, max error ", worst, " px")
	quit()
