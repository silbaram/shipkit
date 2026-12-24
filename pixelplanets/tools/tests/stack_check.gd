# Run via the pixel engine with STACK_SHOTS pointing to a test directory.
extends "res://tools/ships/stack_view.gd"

func _open():
	super._open()
	root.size = Vector2i(920, 620)
	var folder := OS.get_environment("STACK_SHOTS")
	var first := PackedByteArray()
	for degrees in [0.0, 9.0, 22.5, 45.0, 90.0, 270.0, 360.0]:
		angle = deg_to_rad(degrees)
		_refresh()
		var shot := await _capture()
		var pixels := _hull(shot)
		if degrees == 0.0:
			first = pixels
		elif degrees == 9.0 and pixels == first or degrees == 360.0 and pixels != first:
			push_error("Rotation did not match expected pose at %s" % degrees)
			quit(1)
			return
		shot.save_png(folder.path_join(name_tag + "_%s.png" % degrees))
	for mode in [1, 2, 0]:
		var switch := InputEventKey.new()
		switch.pressed = true
		switch.keycode = KEY_L
		_input_event(switch)
		var shot := await _capture()
		if lighting != mode or (_hull(shot) == first) != (mode == 0):
			push_error("Lighting test failed")
			quit(1)
			return
		shot.save_png(folder.path_join(name_tag + "_lamp%s.png" % mode))
	bright = true
	markers = true
	_refresh()
	var light := await _capture()
	light.save_png(folder.path_join(name_tag + "_light.png"))
	markers = false
	_key(KEY_B)
	angle = deg_to_rad(270.0)
	for scale_key in [KEY_1, KEY_2, KEY_4]:
		_key(scale_key)
		var size := float(scale_key - KEY_0)
		if not is_equal_approx(stack.scale.x * stack.density * stack.metres_per_pixel, size):
			push_error("Game scale did not match")
			quit(1)
			return
		var preview := await _capture()
		preview.save_png(folder.path_join(name_tag + "_%dx.png" % int(size)))
	_key(KEY_B)
	_key(KEY_F)
	_key(KEY_R)
	var previous := angle
	await _capture()
	_key(KEY_R)
	if playing or previous == angle or actual != 0 or planet.visible:
		push_error("Rotation, background or fit controls failed")
		quit(1)
		return
	angle = deg_to_rad(9.0)
	markers = true
	for i in sheets.size():
		_key(KEY_SPACE)
		var game := await _capture()
		game.save_png(folder.path_join(name_tag + ("_game.png" if i == 0 else "_alternate.png")))
		if not sheet.visible or frame != roundi(9.0 * data.directions / 360.0) or mode != i + 1:
			push_error("Sheet selection did not match")
			quit(1)
			return
	_key(KEY_SPACE)
	if not stack.visible or not is_equal_approx(rad_to_deg(angle), 9.0):
		push_error("Did not return to the same yaw")
		quit(1)
		return
	_finish()

func _key(code: Key):
	var key := InputEventKey.new()
	key.pressed = true
	key.keycode = code
	_input_event(key)

func _hull(img: Image) -> PackedByteArray:
	return img.get_region(Rect2i(0, 64, img.get_width(), img.get_height() - 144)).get_data()

func _capture() -> Image:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
