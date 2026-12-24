extends SceneTree
# Run in an imported proto project with -- --flight=fighter_01.
var game
var obs
var folder := ""
var failures := 0

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
	run.call_deferred()

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func key(code: Key, shift := false) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.shift_pressed = shift
	event.pressed = true
	root.push_input(event,true)
	event.pressed = false
	root.push_input(event,true)

func click(point: Vector2, index := MOUSE_BUTTON_LEFT) -> void:
	var event := InputEventMouseButton.new()
	event.position = point
	event.button_index = index
	event.pressed = true
	root.push_input(event,true)
	event.pressed = false
	root.push_input(event,true)

func capture(label: String) -> void:
	for i in 4:
		await RenderingServer.frame_post_draw
	if folder != "":
		check(root.get_texture().get_image().save_png(folder.path_join(label+".png")) == OK,label)

func run() -> void:
	if folder != "" and DirAccess.make_dir_recursive_absolute(folder) != OK:
		quit(1)
		return
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	for i in 12:
		await RenderingServer.frame_post_draw
	obs = game.observatory
	var system = game.bodies
	check(game.pilot != null, "pilot")
	if not system or not system.visible or not system.moving or game.auto:
		key(KEY_O)
		check(not obs.visible, "disabled")
		print("OBSERVATION disabled failures ",failures)
		quit(0 if failures == 0 else 1)
		return
	var pilot = game.pilot
	var start: Transform3D = pilot.global_transform
	var start_time: float = game.time
	var sky_time: float = system.elapsed
	var sound: bool = game.sound
	var camera: Transform3D = game.camrig.cam.global_transform
	var positions := []
	for b in system.get_children():
		positions.append(b.position)
	key(KEY_O)
	if not obs.visible:
		push_error("O should open the viewer")
		quit(1)
		return
	check(root.get_camera_3d() == obs.view and not game.camrig.is_processing(),"camera")
	check(not game.hud.visible and not game.overlay.visible and not game.fleet.visible,"flight hidden")
	check(obs.target == system.get_child(1) and obs.entries.size() == positions.size(),"first planet")
	check(obs.frozen == (system.speed == 0.0),"respect sky speed zero")
	if not obs.frozen:
		key(KEY_SPACE)
	key(KEY_N)
	key(KEY_F3)
	await capture("planet")
	check(obs.frozen and not game.paused and not game.show_stats,"local pause")
	check(obs.angles.get_global_rect().end.x <= obs.size.x-15,"angles inside viewport")
	var center: Vector2 = obs.view.unproject_position(obs.target.global_position)
	var distance: float = obs.distance
	var yaw: float = obs.yaw
	click(center,MOUSE_BUTTON_WHEEL_UP)
	check(obs.distance < distance,"wheel")
	drag(center)
	check(obs.yaw != yaw and not obs.dragging,"drag")
	key(KEY_R)
	check(is_equal_approx(obs.distance,distance) and is_equal_approx(obs.yaw,yaw),"reset")
	click(obs.angles.get_child(0).get_global_rect().get_center())
	var eye: Vector3 = (obs.view.global_position-obs.target.global_position).normalized()
	check(eye.dot(obs.target.sun_direction)>0.999,"day")
	click(obs.angles.get_child(1).get_global_rect().get_center())
	check(absf(angle_difference(obs.yaw,yaw)) > 2.0,"night")
	await capture("night")
	click(obs.angles.get_child(2).get_global_rect().get_center())
	await capture("pole")
	key(KEY_H)
	await capture("clean")
	check(not obs.chrome.visible and obs.view.unproject_position(obs.target.global_position).distance_to(obs.size/2) < 1.0,"clean framing")
	key(KEY_H)
	key(KEY_M)
	await capture("map")
	check(obs.chart and game.sound == sound and obs.markers.size() == system.planets.size()+1,"map")
	var labels := []
	for box in obs.markers.values():
		check(box.has_area() and not labels.any(func(r): return r.intersects(box)),"map labels")
		labels.append(box)
	drag(obs.markers[system.get_child(1)].get_center())
	check(obs.chart,"dragging from a label rotates the chart")
	key(KEY_R)
	await RenderingServer.frame_post_draw
	click(obs.speeds[3600].get_global_rect().get_center())
	check(obs.map_rate == 3600 and obs.frozen,"set speed while paused")
	check_lightning(false)
	click(obs.play.get_global_rect().get_center())
	game._process(2.0)
	check(obs.elapsed == 7200 and system.elapsed == sky_time+7200,"preview clock")
	check((system.get_child(1).position != positions[1]) == system.planet_orbits,"orbit option")
	key(KEY_SPACE)
	await capture("later")
	var body = system.planets.back().body
	click(obs.markers[body].get_center())
	check(not obs.chart and obs.target == body and obs.close_rate == 1,"label selection and safe rate")
	await capture("picked")
	click(obs.map_button.get_global_rect().get_center())
	await RenderingServer.frame_post_draw
	check(obs.chart and obs.map_rate == 3600,"restore map speed")
	# Let several hours pass while the button is down.
	var down := InputEventMouseButton.new()
	down.button_index = MOUSE_BUTTON_LEFT
	down.position = obs.view.unproject_position(body.global_position)
	down.pressed = true
	root.push_input(down,true)
	obs.elapsed += 14400.0
	await RenderingServer.frame_post_draw
	down.pressed = false
	root.push_input(down,true)
	check(not obs.chart and obs.target == body,"moving marker selection")
	key(KEY_M)
	await RenderingServer.frame_post_draw
	click(obs.view.unproject_position(system.get_child(0).global_position))
	check(not obs.chart and obs.target == system.get_child(0),"star marker")
	await capture("star")
	click(obs.clock.get_parent().get_child(-1).get_global_rect().get_center())
	check(obs.elapsed == 0,"rewind")
	click(obs.speeds[10].get_global_rect().get_center())
	check(obs.close_rate == 10,"close rate")
	check_lightning(false)
	key(KEY_LEFT)
	await capture("last")
	check(obs.target == system.get_child(-1),"wrap")
	check(obs.scroll.get_global_rect().encloses(obs.entries[-1].get_global_rect()),"scroll selected into view")
	key(KEY_RIGHT)
	await capture("first")
	click(obs.entries[1].get_global_rect().get_center())
	check(obs.target == system.get_child(1),"select via list")
	for i in positions.size():
		check(obs.target == system.get_child((i+1)%positions.size()),"next body")
		check(obs.view.is_position_in_frustum(obs.target.global_position),"in frame")
		for b in system.get_children():
			check(b.visible == (b == obs.target),"isolation")
		if obs.target.spec.kind == "moon":
			await capture(obs.target.name)
		key(KEY_C)
	check(game.pilot == pilot and pilot.global_transform == start and game.time == start_time,"flight frozen")
	key(KEY_V)
	check(not obs.visible and game.camrig.is_processing() and game.camrig.is_processing_unhandled_input(),"return")
	check(root.get_camera_3d() == game.camrig.cam and game.camrig.cam.global_transform == camera,"chase preserved")
	check(system.elapsed == sky_time and not game.paused and not system.paused,"restore clock")
	for b in system.get_children():
		check(b.visible and b.position == positions[b.get_index()],"restore positions")
	check_lightning(game.lightning)
	check(game.hud.visible and game.overlay.visible and game.fleet.visible,"visibility restored")
	await capture("return")
	key(KEY_O)
	fire_button(true)
	key(KEY_V)
	game._flight_input(0)
	check(game._wait_for_release and not pilot.trigger,"no shot from a held mouse button")
	fire_button(false)
	game._flight_input(0)
	check(not game._wait_for_release and not pilot.trigger,"released")
	fire_button(true)
	game._flight_input(0)
	check(pilot.trigger,"fresh trigger works")
	fire_button(false)
	game._flight_input(0)
	key(KEY_C,true)
	check(game.camrig.watching == system.get_child(-1),"reverse tracking")
	key(KEY_SPACE)
	key(KEY_O)
	check(obs.frozen and obs.target == game.camrig.watching,"open on tracked body while paused")
	key(KEY_SPACE)
	game._process(1.0)
	key(KEY_ESCAPE)
	check(game.paused and game.running and game.flight and game.camrig.watching == system.get_child(-1),"restore tracking and pause")
	key(KEY_C)
	check(game.camrig.watching == system.get_child(0),"tracking wrap")
	key(KEY_O)
	key(KEY_O)
	check(not obs.visible,"toggle off")
	key(KEY_V)
	key(KEY_O)
	game._set_sky(false)
	check(not obs.visible and not system.visible and game.fleet.visible,"disable while open")
	print("OBSERVATION failures ",failures)
	quit(0 if failures == 0 else 1)

func fire_button(held: bool) -> void:
	var event := InputEventMouseButton.new()
	event.position = Vector2(780,360)
	event.button_index = MOUSE_BUTTON_LEFT
	event.button_mask = MOUSE_BUTTON_MASK_LEFT if held else 0
	event.pressed = held
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func check_lightning(expected: bool) -> void:
	for b in game.bodies.get_children():
		if b.has_storms():
			check(b._surface.get_shader_parameter("lightning_enabled") == expected,"lightning setting")

func drag(point: Vector2) -> void:
	var event := InputEventMouseButton.new()
	event.position = point
	event.button_index = MOUSE_BUTTON_LEFT
	event.pressed = true
	root.push_input(event,true)
	var move := InputEventMouseMotion.new()
	move.relative = Vector2(85,35)
	move.position = point + move.relative
	move.button_mask = MOUSE_BUTTON_MASK_LEFT
	root.push_input(move,true)
	event.position = move.position
	event.pressed = false
	root.push_input(event,true)
