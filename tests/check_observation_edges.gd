extends SceneTree
# Run against an imported proto with --headless -- --flight=fighter_01.
# Optional --expect=mixed (dynamic planets and sprite moons), legacy, default or mist.
const Labels := preload("res://ui/labels.gd")
var failures := 0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func key(code: Key) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.pressed = true
	root.push_input(event, true)
	event.pressed = false
	root.push_input(event, true)

func check_moons(system, obs, expected: String) -> void:
	var host
	var number := 0
	var mixed := 0
	var multiple := false
	for body in system.get_children():
		if body.spec.kind != "moon":
			host = body
			number = 0
			continue
		number += 1
		multiple = multiple or number > 1
		var title := "%s 행성의 위성 %d" % [Labels.WORLD_NAMES[host.spec.kind], number]
		check(Labels.body_name(body) == title, "host and moon number: " + title)
		check(obs.entries[body.get_index()].text.ends_with("위성 %d" % number), "moon list")
		obs.select_body(body)
		check(obs.target == body and obs.entries[body.get_index()].button_pressed, "select moon")
		if not body.has_surface() and host.has_surface():
			mixed += 1
			check(body.blockers.is_empty(), "static moon is not a shadow caster")
			check(not obs._details().contains("자전") and not obs._details().contains("공전"), "static details")
	if expected == "mixed":
		check(mixed > 0, "requires a sprite moon around a moving planet")
	if expected == "mist":
		check(multiple, "requires multiple moons around one planet")
	var orphan = load("res://backdrop/sky_body.gd").new()
	orphan.spec = {"kind":"moon"}
	check(Labels.body_name(orphan) == "위성", "moon without a parent")
	orphan.free()

func check_layout(obs) -> void:
	var original: Vector2 = obs.size
	var camera: Transform3D = obs.view.transform
	obs.size = Vector2(original.x, 0)
	obs.tick(0.1)
	check(obs.size.y == 0 and obs.view.transform == camera, "zero height keeps camera")
	for viewport in [Vector2(960,540), Vector2(1920,1080), original]:
		obs.size = viewport
		obs.tick(0.0)
		await process_frame
		var rect: Rect2 = obs.angles.get_global_rect()
		check(is_equal_approx(rect.end.x, viewport.x - 24) and rect.position.y == 30, "angle controls")
		check(obs.view.transform.is_finite(), "finite camera after resize")
	check(obs.view.transform.is_equal_approx(camera), "camera restored at original size")

func run() -> void:
	var expected := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--expect="):
			expected = arg.trim_prefix("--expect=")
	var game = load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	var obs = game.observatory
	var system = game.bodies
	if not game.pilot or not system or not system.visible:
		push_error("Use a flight with the backdrop enabled")
		quit(1)
		return
	var start: float = system.elapsed
	key(KEY_O)
	if expected != "":
		check(system.moving == (expected != "legacy"), "expected backdrop type")
	if not system.moving:
		check(not obs.visible and game.fleet.visible, "legacy backdrop keeps flight active")
	elif not obs.visible or not obs.angles or obs.entries.size() != system.get_child_count():
		check(false, "observation must open with the complete list")
	else:
		check_moons(system, obs, expected)
		obs.select_body(system.get_child(1))
		await check_layout(obs)
		key(KEY_M)
		check(obs.chart, "enter map")
		key(KEY_V)
		check(not obs.visible and game.fleet.visible and root.get_camera_3d() == game.camrig.cam, "return to flight")
		check(system.elapsed == start, "return to flight time")
	print("OBSERVATION EDGES ",expected," failures ",failures)
	quit(0 if failures == 0 else 1)
