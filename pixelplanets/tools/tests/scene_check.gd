# Run in a relocated Studio example or in a disposable copy of the battle.
extends SceneTree

var failures := 0


func _initialize() -> void:
	_check.call_deferred()


func expect(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)


func _battle(seed: int) -> void:
	var game = load("res://battle.tscn").instantiate()
	root.add_child(game)
	game.set_process(false)
	var added = game.get_node("Added")
	var body = added.get_child(0)
	var original = game.get_node("Planet")
	expect(added.get_child_count() == 1 and added.position == Vector2(180, 140), "duplicate or moved")
	expect(body.position == Vector2.ZERO and body.planet_seed == seed, "stale planet")
	expect(original.get_index() < added.get_index() and added.get_index() < game.stack_image.get_index(), "order")
	expect(added.get_index() < game.comparison.get_index(), "sheet order")
	expect(body.turn_seconds == 120 and body.pixels == 256 and original.planet_seed == 512, "settings")
	var cloud = original.planet.get_node("Cloud").material
	game.set_time(22.5)
	var quarter = cloud.get_shader_parameter("time")
	original.planet.set_custom_time(0.25)
	expect(is_equal_approx(quarter, cloud.get_shader_parameter("time")), "90 second battle clock")
	body._process(30.0)
	expect(is_equal_approx(body._t, 0.25), "120 second Studio clock")
	expect(game.comparison and game.ships.size() == 12, "fleet")
	print("BATTLE OK ", seed)


func _layout() -> void:
	var game = load("res://preview.tscn").instantiate()
	root.add_child(game)
	var layout = game.get_node("Layout")
	expect(layout.get_child_count() == 7, "placements")
	var a = layout.get_child(0)
	var b = layout.get_child(1)
	expect(a.pixels == 280 and a.turn_seconds == 120 and a.position == Vector2(690, 270), "planet 1")
	expect(b.pixels == 95 and b.turn_seconds == -120 and b.position == Vector2(125, 80), "planet 2")
	a._process(30.0)
	b._process(30.0)
	expect(is_equal_approx(a._t, 0.25) and is_equal_approx(b._t, 0.75), "independent clocks")
	a.set_process(false)
	b.set_process(false)
	var system = layout.get_child(2)
	expect(system.has_node("Center/Orbit_earth/Orbit_moon/moon"), "moon orbit")
	var sprite = layout.get_child(3)
	expect(sprite.frames == 4 and sprite.fps == 10 and sprite.diameter == 64, "baked planet")
	var stack = layout.get_child(4)
	var sun = system.get_node("Center/StarLight")
	expect((sun.range_item_cull_mask & stack.light_mask) == 0, "ship double lighting")
	expect((sun.range_item_cull_mask & system.get_node("Center/Orbit_earth/earth").light_mask) != 0, "orbit light")
	expect(stack.atlas != null and stack.surface != null and stack.sockets.size() > 0, "stack layers")
	expect(is_equal_approx(stack.heading, deg_to_rad(15.0)), "stack heading")
	for i in [5, 6]:
		var sheet = layout.get_child(i)
		expect(sheet.directions == (32 if i == 5 else 16), "directions")
		expect(sheet.normal_map != null and sheet.material.get_shader_parameter("glow_map") != null, "lighting")
		expect(not sheet.sockets.is_empty() and is_equal_approx(sheet.heading, PI / 4), "sheet sockets and heading")
	print("LAYOUT OK ", layout.get_child_count())


func _check() -> void:
	var args := OS.get_cmdline_user_args()
	if args[0] == "layout":
		_layout()
	else:
		_battle(int(args[0]))
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	expect(root.get_texture().get_image().save_png(args[1]) == OK, "capture")
	quit(1 if failures else 0)
