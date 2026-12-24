# Run with -- OUT_DIR [SPEC.json [--studio [cancel|close]]]. Use a fresh output folder.
extends SceneTree

func _initialize():
	_run.call_deferred()

func _run():
	var gui = load("res://GUI/GUI.tscn").instantiate()
	root.add_child(gui)
	for i in 5:
		await process_frame
	var args := OS.get_cmdline_user_args()
	if args.size() > 2 and args[2] == "--studio":
		_check_studio(gui, args[3] if args.size() > 3 else "apply")
		return
	if gui.has_node("StudioActions"):
		push_error("Studio actions visible in standalone mode")
		quit(1)
		return
	var pb = ProgressBar.new()
	gui._on_ExportPNG_pressed()
	await gui.export_spritesheet(Vector2(4, 2), pb)
	await gui.export_gif(4, 0.12, pb)
	if not _check_credits(gui):
		push_error("Missing export credits or overwritten local notices")
		quit(1)
		return
	var original = gui._settings()
	var snapshots = []
	var popup = gui.get_node("ImportExportPopup")
	popup.set_current_colors(gui.colors)
	if popup._convert_to_colors().size() != gui.colors.size():
		push_error("Valid palette rejected")
	popup.textedit.text = "#123XYZ"
	if not popup._convert_to_colors().is_empty():
		push_error("Malformed palette accepted")
	gui._on_InputPixels_text_changed("0")
	if gui.pixels != 16:
		push_error("Invalid minimum size")
	gui._on_InputPixels_text_changed(str(int(original.pixels.max() if original.pixels is Array else original.pixels)))
	gui._on_LineEdit_text_changed("9007199254740992")
	if gui.sd != original.seed:
		push_error("Invalid seed accepted")
	gui._on_GifPopup_cancel_gif.call_deferred()
	await gui.export_gif(3, 0.1, pb)
	gui.get_node("Popup")._on_CancelButton_pressed.call_deferred()
	await gui.export_spritesheet(Vector2(2, 2), pb)
	if gui.exporting or gui.viewport_planet.get_child(0).override_time:
		push_error("Cancelled export did not release the viewport")
	for i in gui.planets.size():
		gui._on_OptionButton_item_selected(i)
		await process_frame
		await process_frame
		gui._make_from_seed(42)
		gui._on_RandomizeColors_pressed()
		gui._on_ResetColors_pressed()
		var settings = gui._settings()
		if gui.chosen_type == "Gas giant 2" and settings.colors.size() != 6:
			push_error("Planet and ring must share six palette entries")
		if settings.pixels != original.pixels or settings.get("export") != original.get("export"):
			push_error("Lost shared settings for " + gui.chosen_type)
		snapshots.append(settings)
		if gui.chosen_type == "Asteroid":
			var asteroid = gui.viewport_planet.get_child(0)
			asteroid.set_rotates(0.75)
			asteroid.set_custom_time(0.25)
			var angle = asteroid.get_node("Asteroid").material.get_shader_parameter("rotation")
			if not is_equal_approx(angle, 0.75 + TAU / 4.0):
				push_error("Asteroid lost its initial rotation")
		await RenderingServer.frame_post_draw
		var img = gui.viewport.get_texture().get_image()
		if img.get_used_rect().has_area() == false:
			push_error("Empty image for " + gui.chosen_type)
			quit(1)
			return
	var output = FileAccess.open(gui.output_dir.path_join("editor-check.json"), FileAccess.WRITE)
	output.store_string(JSON.stringify(snapshots, "  "))
	output.close()
	pb.free()
	print("Editor OK ", gui.planets.size())
	quit()


func _check_credits(gui) -> bool:
	var original: String = gui.output_dir
	var notice := FileAccess.get_file_as_string(original.path_join("CREDITS.txt"))
	if not notice.contains("Deep-Fold") or not notice.contains("Igor Santarek"):
		return false
	var folder := original.path_join("credits-check-" + str(OS.get_process_id()))
	if DirAccess.make_dir_absolute(folder) != OK:
		return false
	for name in ["CREDITS.txt", "Shipkit-CREDITS.txt"]:
		var file := FileAccess.open(folder.path_join(name), FileAccess.WRITE)
		if not file:
			return false
		file.store_string("local")
		file.close()
	gui.output_dir = folder
	var saved: bool = gui._save_credits() and gui._save_credits()
	gui.output_dir = original
	return (saved
		and FileAccess.get_file_as_string(folder.path_join("CREDITS.txt")) == "local"
		and FileAccess.get_file_as_string(folder.path_join("Shipkit-CREDITS.txt")) == "local"
		and FileAccess.get_file_as_string(folder.path_join("Shipkit-2-CREDITS.txt")) == notice
		and not FileAccess.file_exists(folder.path_join("Shipkit-3-CREDITS.txt")))


func _check_studio(gui, action):
	var bar = gui.get_node_or_null("StudioActions")
	var form = gui.get_node("HBoxContainer/Settings/VBoxContainer")
	var bounds := Rect2(Vector2.ZERO, gui.size)
	if not bar or not bounds.encloses(form.get_global_rect()) or not bounds.encloses(bar.get_global_rect()):
		push_error("Missing or clipped editor controls")
		quit(1)
		return
	var path = gui.output_dir.path_join("studio-apply.json")
	# Compare both sides as JSON. Godot parses numbers as floats and layer keys as strings.
	var original = JSON.parse_string(JSON.stringify(gui._settings(), "", true, true))
	gui._make_from_seed(42)
	if action == "apply":
		bar.get_node("Apply").pressed.emit()
		var data = JSON.parse_string(FileAccess.get_file_as_string(path))
		if not data or data.seed != 42 or data.pixels != original.pixels or data.colors != original.colors \
				or data.get("export") != original.get("export") or data.layers != original.layers \
				or FileAccess.file_exists(gui.output_dir.path_join("planet.spec.json")):
			push_error("Studio did not receive the original palette, layers and export settings")
			quit(1)
			return
	else:
		gui._on_ExportPNG_pressed()
		if action == "cancel":
			bar.get_node("Cancel").pressed.emit()
		else:
			root.propagate_notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
			quit()
		if FileAccess.file_exists(path) or not FileAccess.file_exists(gui.output_dir.path_join("planet.spec.json")):
			push_error("PNG export changed the Studio settings")
			quit(1)
			return
	print("Studio editor OK ", action)
