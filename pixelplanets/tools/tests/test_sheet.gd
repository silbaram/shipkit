# Checks the spritesheet fix: see tools/tests/match.py for how the cells are compared.
extends SceneTree
# Runs the project's real export_spritesheet, then renders reference frames.
const N = 288
func _initialize():
	_run()
func _run():
	var gui = load("res://GUI/GUI.tscn").instantiate()
	root.add_child(gui)
	for i in 10:
		await process_frame
	var dest := gui.output_dir as String
	var pb = ProgressBar.new()
	await gui.export_spritesheet(Vector2(8, 4), pb)
	var planet = gui.viewport_planet.get_child(0)
	var px = int(gui.pixels * planet.relative_scale)
	planet.override_time = true
	DirAccess.make_dir_recursive_absolute(dest.path_join("ref"))
	for k in range(N):
		planet.set_custom_time(k / float(N))
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var img = gui.viewport.get_texture().get_image()
		img.get_region(Rect2i(0, 0, px, px)).save_png(dest.path_join("ref/%03d.png" % k))
	pb.free()
	print("DONE px=", px)
	quit()
