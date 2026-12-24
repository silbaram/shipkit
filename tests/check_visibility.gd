extends SceneTree
# Run the imported default prototype with a renderer, seed 1 and lights on.
const Groups := preload("res://ui/contact_groups.gd")
var failures := 0
var game
var folder := ""

class IconSheet:
	extends "res://overlay.gd"
	const ROLES := ["fighter", "miner", "destroyer", "battleship"]

	func _draw() -> void:
		draw_rect(Rect2(0, 0, 128, 128), Color.BLACK)
		for row in 4:
			for col in ROLES.size():
				var ship := {"role":ROLES[col], "side":row / 2}
				_icon(Vector2(16 + 32 * col, 16 + 32 * row), ship, row % 2 == 1)

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
	run.call_deferred()

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func capture(label := "") -> Image:
	for i in 4:
		await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if folder != "" and label != "":
		check(image.save_png(folder.path_join(label + ".png")) == OK, label)
	return image

func zoom(distance: float) -> void:
	var focus := Vector3(0, 0, 850)
	if game.flight:
		focus = game.pilot.position + Vector3.UP * game.pilot.radius * 0.35
	game.camrig.look(focus, distance)
	game.camrig.snap()
	game._process(0.0)

func bright_pixels(image: Image) -> int:
	var count := 0
	for y in range(image.get_height() / 2, image.get_height() * 4 / 5):
		for x in image.get_width():
			if image.get_pixel(x, y).get_luminance() > 0.39:
				count += 1
	return count

func engine_pixels(lamps, flares: MultiMesh) -> int:
	# Exclude the original blinking lamps from the comparison. Only the last
	# instances in the same draw contain engine flares.
	var saved := flares.buffer
	for i in lamps.lamps.size():
		flares.set_instance_custom_data(i, Color(1.0, -1.0, 0.0, 0.0))
	game.ui.visible = false
	lamps.lights_on = false
	var base := await capture()
	lamps.lights_on = true
	var lit := await capture()
	flares.buffer = saved
	game.ui.visible = true
	var count := 0
	var centre := lit.get_size() / 2
	for y in range(centre.y - 40, centre.y + 40):
		for x in range(centre.x - 40, centre.x + 40):
			if lit.get_pixel(x,y).b > base.get_pixel(x,y).b + 0.08:
				count += 1
	return count

func check_layout() -> void:
	var points := []
	for x in [1, 25, 65, 13]:
		points.append({"point":Vector2(x, 10)})
	var groups := Groups.group(points)
	check(groups.size() == 2 and groups[0].size() == 3 and points.size() == 4, "chain and isolated contact")
	var screen := Rect2(0, 0, 320, 120)
	var bounds := Rect2(310, 6, 9, 5)
	var size := Vector2(40, 20)
	var first := Groups.label_rect(bounds, size, screen, [])
	var second := Groups.label_rect(bounds, size, screen, [first])
	check(first.has_area() and second.has_area() and screen.encloses(first) and screen.encloses(second), "count fits")
	check(not first.intersects(second), "counts separate")
	var margin := Rect2(first.end.x + 1.0, first.position.y, 1.0, 1.0)
	check(Groups.label_rect(bounds, size, screen, [margin]) == second, "two-pixel label clearance")
	check(not Groups.label_rect(bounds, size, screen, [screen]).has_area(), "dots alone when full")

func check_group_dots(cam: Camera3D) -> void:
	# Place two isolated groups at known pixels. One blue contact is part
	# of a multiple selection, so its dot should be white without a bracket.
	var points := [Vector2(450, 220), Vector2(460, 220), Vector2(820, 220), Vector2(830, 220)]
	var colors := [Color.WHITE, game.overlay.SIDE[0], game.overlay.SIDE[1], game.overlay.SIDE[1]]
	for i in points.size():
		game.ships[i / 2][1 + i % 2].position = cam.project_position(points[i], 1400.0)
	game.selected.assign([game.ships[0][1], game.ships[0][3]])
	game.overlay.set_hover(null)
	game.overlay.queue_redraw()
	var frame := await capture("group_dots")
	var scale := Vector2(frame.get_size()) / root.get_visible_rect().size
	for i in points.size():
		var c := frame.get_pixelv(Vector2i(points[i] * scale))
		var expected: Color = colors[i]
		check(absf(c.r - expected.r) < 0.12 and absf(c.g - expected.g) < 0.12 and absf(c.b - expected.b) < 0.12,
				"group dot %d at original position" % i)

func check_group_label(cam: Camera3D) -> void:
	# Place two distant fighters just below a large, unselected hull. Their
	# normal first label position would cover the centre of the battleship.
	game.selected.clear()
	game.overlay.set_hover(null)
	for fleet in game.ships:
		for ship in fleet:
			ship.position = cam.global_position + cam.global_basis.z * 200.0
	var ship = game.ships[1].filter(func(s): return s.role == "battleship").front()
	var middle := root.get_visible_rect().get_center()
	ship.position = cam.project_position(middle, 500.0)
	var points := [middle + Vector2(-6, 17), middle + Vector2(6, 17)]
	for i in points.size():
		game.ships[0][i].position = cam.project_position(points[i], 900.0)
	game._update_hud()
	game.overlay.queue_redraw()
	var frame := await capture("label_clearance")
	var scale := Vector2(frame.get_size()) / root.get_visible_rect().size
	var focal := 0.5 * root.get_visible_rect().size.y / tan(deg_to_rad(cam.fov) * 0.5)
	var hull := Groups.hull_rect(ship, cam, middle, focal)
	var bounds := Rect2(points[0], Vector2.ZERO).expand(points[1])
	var text_size := game.overlay.get_theme_default_font().get_string_size("×2", HORIZONTAL_ALIGNMENT_LEFT, -1, 13) as Vector2
	var box := Groups.label_rect(bounds, Vector2(ceilf(text_size.x)+8,20), root.get_visible_rect().grow(-4), [hull])
	check(box.has_area() and not hull.intersects(box), "group count clears the nearby battleship")
	# Confirm that the actual overlay uses this location and keeps the text.
	var cyan := 0
	for y in range(int(box.position.y * scale.y), int(box.end.y * scale.y)):
		for x in range(int(box.position.x * scale.x), int(box.end.x * scale.x)):
			var c := frame.get_pixel(x, y)
			if c.b > 0.65 and c.b - c.r > 0.3:
				cyan += 1
	check(cyan > 3, "group count visible at the clear location")

func check_icons() -> void:
	var sheet := IconSheet.new()
	root.add_child(sheet)
	var frame := await capture("symbols")
	var scale := Vector2(frame.get_size()) / root.get_visible_rect().size
	for row in 4:
		var tint: Color = sheet.SIDE[row / 2]
		if row % 2 == 1:
			tint = tint.lerp(Color.WHITE, 0.5)
		for col in 4:
			var p := Vector2(16 + 32 * col, 16 + 32 * row)
			var centre := frame.get_pixelv(Vector2i(p * scale))
			var hollow := col == 1 or col == 2
			if hollow:
				check(centre.v < 0.12, "civil and warship symbols keep a hollow centre")
			var ink := frame.get_pixelv(Vector2i((p + Vector2(4.5, 0)) * scale)) if hollow else centre
			check(absf(ink.r - tint.r) < 0.06 and absf(ink.g - tint.g) < 0.06 and absf(ink.b - tint.b) < 0.06,
					"tactical symbol shape, side and selection %d/%d" % [col, row])
	sheet.free()

func check_battle() -> void:
	game._start()
	game.camrig.set_process(false)
	check_flare_materials()
	var cam: Camera3D = game.camrig.cam
	zoom(350)
	var close: float = game._point_brightness
	zoom(700)
	var middle: float = game._point_brightness
	zoom(1400)
	check(close > middle and middle > game._point_brightness, "strategy zoom")
	await capture("fleet")
	var ours = game.ships[0][0]
	var enemy = game.ships[1][0]
	game._select_click(cam.unproject_position(ours.position), false)
	check(game.selected == [ours], "pick original position")
	game._command(cam.unproject_position(enemy.position))
	check(ours.target == enemy and ours.ordered_target, "attack original position")
	game.overlay.set_hover(enemy)
	game.overlay.queue_redraw()
	await capture("command")
	await check_group_dots(cam)
	await check_group_label(cam)
	game._to_menu()
	check(game._point_brightness < 0, "restore menu sky")

func check_flare_materials() -> void:
	var first: MultiMesh = game.ships[0][0].get_node("Lights/Flares").multimesh
	var other: MultiMesh = game.ships[1][0].get_node("Lights/Flares").multimesh
	var a: ShaderMaterial = first.mesh.material
	var b: ShaderMaterial = other.mesh.material
	check(a.shader != null and a.shader == b.shader, "one flare shader across fleets")
	check(first != other and a != b, "independent flare instances and uniforms")
	var energy: float = a.get_shader_parameter("energy")
	var original: float = b.get_shader_parameter("energy")
	a.set_shader_parameter("energy", original + 1.0)
	check(is_equal_approx(b.get_shader_parameter("energy"), original), "other ship keeps its brightness")
	a.set_shader_parameter("energy", energy)

func check_flight() -> void:
	game._start_flight()
	game.camrig.set_process(false)
	zoom(100)
	var near: float = game._point_brightness
	check(is_equal_approx(near, 0.75), "near star setting")
	zoom(300)
	var mid: float = game._point_brightness
	await capture("flight")
	var lamps = game.pilot.get_node("Lights")
	var flares: MultiMesh = lamps.get_node("Flares").multimesh
	var sockets: Array[Node] = game.pilot.model.find_children("socket_engine_*", "Node3D", true, false)
	check(sockets.size() > 0 and flares.instance_count == lamps.lamps.size() + sockets.size(), "one flare per socket")
	for i in sockets.size():
		var tf: Transform3D = lamps.global_transform * flares.get_instance_transform(lamps.lamps.size() + i)
		check(tf.origin.distance_to(sockets[i].global_position) < 0.001, "exhaust position")
		check((-tf.basis.z.normalized()).dot(game.pilot.global_basis.z) > 0.9, "stern direction")
	lamps.lights_on = false
	check(not lamps.get_node("Flares").visible, "lights switch")
	lamps.lights_on = true
	var stern := await engine_pixels(lamps, flares)
	game.camrig.yaw = 180.0
	game.camrig.snap()
	var bow := await engine_pixels(lamps, flares)
	game.camrig.yaw = 0.0
	game.camrig.snap()
	print("Engine pixels stern / bow ", [stern, bow])
	check(stern > 0 and bow == 0, "visible stern glow only")
	game.observatory.open(game)
	check(game._point_brightness < 0, "original observation sky")
	game.observatory.close()
	check(is_equal_approx(game._point_brightness, mid), "restore flight sky")
	zoom(600)
	check(near > mid and mid > game._point_brightness and game._point_brightness >= 0.55 - 0.001, "flight zoom")
	game.ui.visible = false
	game.fleet.visible = false
	var material: ShaderMaterial = game.sky_res.sky_material
	var far := bright_pixels(await capture())
	material.set_shader_parameter("point_brightness", near)
	var close := bright_pixels(await capture())
	material.set_shader_parameter("point_brightness", -1.0)
	var original := bright_pixels(await capture())
	print("Bright pixels original / close / far ", [original, close, far])
	check(original > close and close > far and far > 0, "point stars dim without disappearing")
	game.ui.visible = true
	game.fleet.visible = true
	game._to_menu()
	game._set_sky(false)
	game.lights = false
	game._start_flight()
	zoom(600)
	check(not game.pilot.has_node("Lights") and not game.env.sky and game._point_brightness < 0, "optional features off")
	game._to_menu()

func run() -> void:
	if folder != "" and DirAccess.make_dir_recursive_absolute(folder) != OK:
		quit(1)
		return
	check_layout()
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	await check_icons()
	await check_battle()
	await check_flight()
	print("VISIBILITY failures ", failures)
	quit(0 if failures == 0 else 1)
