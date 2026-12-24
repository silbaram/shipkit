extends SceneTree
# Run on the imported 60- or 30-ship prototype with a renderer. Freeze the
# simulation between inputs so a cooldown or a moving camera cannot mask a bug.
var game
var hud
var folder := ""
var capture_size := Vector2i.ZERO
var failures := 0

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
		elif arg.begins_with("--capture-size="):
			var dims := arg.trim_prefix("--capture-size=").split("x")
			if dims.size() != 2 or dims[0].to_int() <= 0 or dims[1].to_int() <= 0:
				push_error("Expected --capture-size=WIDTHxHEIGHT")
				quit(1)
				return
			capture_size = Vector2i(dims[0].to_int(), dims[1].to_int())
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func picture(label: String) -> void:
	game._update_hud()
	game.overlay.queue_redraw()
	for i in 3:
		await RenderingServer.frame_post_draw
	for i in hud.occupied.size():
		var area: Rect2 = hud.occupied[i]
		check(root.get_visible_rect().encloses(area), label + ": outside viewport")
		for j in i:
			check(not area.intersects(hud.occupied[j]), label + ": overlapping panels")
		if game.stats_label.visible:
			check(not area.intersects(game.stats_label.get_global_rect()), label + ": stats overlap")
	if folder != "" or capture_size != Vector2i.ZERO:
		var frame := root.get_texture().get_image()
		if capture_size != Vector2i.ZERO:
			check(frame.get_size() == capture_size, label + ": unexpected pixel dimensions")
		if folder != "":
			check(frame.save_png(folder.path_join(label + ".png")) == OK, label)

func key(code: Key, ctrl := false) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.ctrl_pressed = ctrl
	event.pressed = true
	root.push_input(event, true)
	event.pressed = false
	root.push_input(event, true)

func click(ship, button: MouseButton) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.position = game.camrig.cam.unproject_position(ship.position)
	event.pressed = true
	root.push_input(event, true)
	event.pressed = false
	root.push_input(event, true)

func begin() -> bool:
	if folder != "" and DirAccess.make_dir_recursive_absolute(folder) != OK:
		quit(1)
		return false
	if capture_size != Vector2i.ZERO:
		# Window managers may trim the initial resolution to fit the title bar.
		await RenderingServer.frame_post_draw
		root.mode = Window.MODE_WINDOWED
		root.borderless = true
		root.size = capture_size
		await RenderingServer.frame_post_draw
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.camrig.set_process(false)
	game.watch = false
	game._start()
	hud = game.battle_hud
	if not game.running or not hud or not game.overlay:
		push_error("Could not start the battle with its HUD")
		quit(1)
		return false
	return true
