# Run in the standalone comparison game. No source GLB or ply2d is needed here.
extends SceneTree

func _initialize():
	_verify.call_deferred()

func _verify():
	var folder := OS.get_cmdline_user_args()[0]
	var index = JSON.parse_string(FileAccess.get_file_as_string("res://fleet/ships.json"))
	var worst := 0.0
	var checks := 0
	var failures := 0
	for entry in index.ships:
		var ship = load("res://fleet/" + entry.scene).instantiate()
		root.add_child(ship)
		var sheet = JSON.parse_string(FileAccess.get_file_as_string("res://sheets/" + entry.name + ".json"))
		if entry.has("source_id") and (entry.source_id != ship.stack_data.source_id or entry.source_id != sheet.source_id):
			failures += 1
		if not ship.atlas or not ship.surface or ship.sockets.size() != sheet.sockets_px.size():
			failures += 1
		for frame in int(sheet.directions):
			ship.heading = TAU * frame / sheet.directions
			for key in sheet.sockets_px:
				var pair = sheet.sockets_by_frame_px[frame][key]
				var expected := Vector2(pair[0], pair[1])
				worst = maxf(worst, ship.socket_position(key).distance_to(expected))
				checks += 1
		ship.heading = deg_to_rad(9.0)
		var ray: Vector2 = ship.fire_vector()
		ship.aim_at(ray)
		if not is_equal_approx(ship.heading, deg_to_rad(9.0)):
			failures += 1
		ship.free()
	print("STACK SCENES ", index.ships.size(), " sockets ", checks, " worst px ", worst, " failures ", failures)
	var game = load("res://battle.tscn").instantiate()
	root.add_child(game)
	game.set_process(false)
	# An optional Studio instance owns a second clock. Freeze it for all three
	# captures so the background under the ship is identical during Tab comparison.
	var args := OS.get_cmdline_user_args()
	if args.size() > 1:
		game.get_node(NodePath(args[1])).get_child(0).set_process(false)
	if not game.comparison or game.ships.size() != 12:
		push_error("Missing comparison mode")
		quit(1)
		return
	var other: Dictionary = game._read_index("res://sheets/ships.json")
	var wrong := other.duplicate(true)
	wrong.ships = [other.ships[0].duplicate(true)]
	wrong.ships[0].source_id = "same name, different ship"
	if game._matching_sheets(index, other).size() != index.ships.size() or not game._matching_sheets(index, wrong).is_empty() or not game._matching_sheets(index, {}).is_empty():
		push_error("Accepted an unrelated or missing comparison")
		quit(1)
		return
	wrong.ships[0].erase("source_id")
	if index.ships[0].has("source_id") and not game._matching_sheets(index, wrong).is_empty():
		push_error("Mixed verified and unverified ships")
		quit(1)
		return
	var tab := InputEventKey.new()
	tab.pressed = true
	tab.keycode = KEY_TAB
	var frames := []
	for mode in ["stack", "oblique", "restored"]:
		if mode != "stack":
			game._unhandled_key_input(tab)
		game.set_time(1.8)
		for i in range(0, 12, 2):
			var a = game.ships[i].node
			var b = game.ships[i + 1].node
			if a.visible == b.visible or a.position.distance_to(b.position) > 0.001:
				failures += 1
		for tick in 3:
			await RenderingServer.frame_post_draw
		var shot := root.get_texture().get_image()
		shot.save_png(folder.path_join("battle_" + mode + ".png"))
		frames.append(shot.get_region(Rect2i(60, 220, 340, 220)).get_data())
	if frames[0] == frames[1] or frames[0] != frames[2]:
		push_error("Tab did not restore ship pixels")
		failures += 1
	print("COMPARE failures ", failures)
	quit(0 if checks > 0 and worst < 0.01 and failures == 0 else 1)
