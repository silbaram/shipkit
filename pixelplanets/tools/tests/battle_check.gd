# Saves 60 frames of examples/battle (0.1 s apart) to res://frames, for checking
# the battle scene without opening the editor. Copy into the game folder made by
# examples/battle/make.sh, then:
#   xvfb-run -a godot --path GAME --rendering-driver opengl3 --rendering-method gl_compatibility -s res://battle_check.gd
extends SceneTree

func _initialize():
	var vp = SubViewport.new()
	vp.size = Vector2i(960, 540)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var b = load("res://battle.tscn").instantiate()
	vp.add_child(b)
	await process_frame
	b.set_process(false)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://frames"))
	for k in 60:
		b.set_time(k * 0.1)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("res://frames/f%03d.png" % k)
	print("saved 60 frames to res://frames")
	quit()
