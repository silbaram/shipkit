# Close a real preview deterministically for the Studio worker stress test.
extends "res://tools/ships/stack_view.gd"

func _open():
	super._open()
	if sheets.size() != 2:
		push_error("Both projections should be available")
		quit(1)
		return
	for key in [KEY_1, KEY_SPACE, KEY_SPACE, KEY_SPACE, KEY_RIGHT, KEY_L, KEY_S]:
		var event := InputEventKey.new()
		event.keycode = key
		event.pressed = true
		_input_event(event)
		await RenderingServer.frame_post_draw
	if mode != 0 or not stack.visible or not layer.get_texture().get_image().get_used_rect().has_area():
		push_error("Empty hull after switching sheets")
		quit(1)
		return
	_finish()
