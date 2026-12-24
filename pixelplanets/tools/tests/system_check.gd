# Check a solar system: put it at res://systems/sol and run godot --path . -s res://system_check.gd
extends SceneTree
func _initialize():
	_run()
func _run():
	await process_frame
	var cam = Camera2D.new(); root.add_child(cam); cam.make_current()
	var sys = load("res://systems/sol/system.tscn").instantiate()
	root.add_child(sys)
	var earth = sys.get_node("Center/Orbit_earth/earth")
	var sun = sys.get_node("Center/sun")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://frames"))
	var info = []
	for k in 60:
		await create_timer(0.1667).timeout
		var img = root.get_texture().get_image()
		img.save_png("res://frames/f%03d.png" % k)
		if k % 15 == 0:
			var ep = earth.get_global_transform_with_canvas().origin
			info.append({"k": k, "earth_screen": str(ep), "moon": str(sys.get_node("Center/Orbit_earth/Orbit_moon").global_position), "earth_size": earth.current_size_index()})
	print(JSON.stringify(info))
	quit()
