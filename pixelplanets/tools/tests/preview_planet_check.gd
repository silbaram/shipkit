# Run against the standalone Studio preview, with a real renderer.
extends SceneTree

func _initialize() -> void:
	_check.call_deferred()

func _key(scene, code: Key) -> void:
	var key := InputEventKey.new()
	key.keycode = code
	key.pressed = true
	scene._unhandled_key_input(key)

func _frame() -> Image:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()

func _check() -> void:
	var host = load("res://preview.tscn").instantiate()
	root.add_child(host)
	var body = host.body
	var expected := float(OS.get_cmdline_user_args()[0])
	if body.turn_seconds != expected or body.planet_seed != 1234 or body.pixels != 256 or not body.extended_seed:
		push_error("Preview did not open the selected planet")
		quit(1)
		return
	_key(host, KEY_1)
	if body.scale != Vector2.ONE:
		push_error("Actual pixel size unavailable")
		quit(1)
		return
	_key(host, KEY_F)
	if body.scale == Vector2.ONE or body.position != Vector2(root.size) * 0.5:
		push_error("Preview frame did not fit")
		quit(1)
		return
	if expected != 0.0:
		_key(host, KEY_SPACE)
		if body.is_processing():
			push_error("Pause did not stop rotation")
			quit(1)
			return
	var first := await _frame()
	if expected != 0.0:
		_key(host, KEY_SPACE)
		if not body.is_processing():
			push_error("Resume did not restart rotation")
			quit(1)
			return
	# Advance a known interval without including wall time in the comparison.
	body.set_process(false)
	body._process(30.0)
	var second := await _frame()
	var phase := 0.0 if expected == 0.0 else fposmod(30.0 / expected, 1.0)
	if not is_equal_approx(body._t, phase) or (first.get_data() == second.get_data()) != (expected == 0.0):
		push_error("Wrong rotation or rendered pixels")
		quit(1)
		return
	if second.save_png(OS.get_cmdline_user_args()[1]) != OK:
		quit(1)
		return
	print("PREVIEW OK ", expected, " s, phase ", body._t)
	_key(host, KEY_ESCAPE)
