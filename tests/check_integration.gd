extends SceneTree
# Use the default imported proto with a moving sky, or --expected-ships=30 for a smaller pack.
# Exercise real menu controls and advance in fixed increments to compare two rounds exactly.
var game
var folder := ""
var expected_ships := 60
var failures := 0

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
		elif arg.begins_with("--expected-ships="):
			expected_ships = arg.trim_prefix("--expected-ships=").to_int()
	run.call_deferred()

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func picture(label: String) -> void:
	for i in 3:
		await RenderingServer.frame_post_draw
	if game.stats_label.is_visible_in_tree():
		var stats: Rect2 = game.stats_label.get_global_rect()
		if game.flight:
			check(stats.position.y >= game.hud.get_global_rect().end.y, label + ": stats overlap flight HUD")
		else:
			for area in game.battle_hud.occupied:
				check(not stats.intersects(area), label + ": stats overlap battle HUD")
		check(root.get_visible_rect().encloses(stats), label + ": stats outside viewport")
	if folder != "":
		check(root.get_texture().get_image().save_png(folder.path_join(label+".png")) == OK,label)

func key(code: Key) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.pressed = true
	root.push_input(event,true)
	event.pressed = false
	root.push_input(event,true)

func click(button: Control) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.position = button.get_global_rect().get_center()
	event.pressed = true
	root.push_input(event,true)
	event.pressed = false
	root.push_input(event,true)

func button(panel: Control, caption: String) -> Button:
	for item in panel.find_children("*","Button",true,false):
		if item.text.strip_edges().begins_with(caption):
			return item
	return null

func run() -> void:
	if folder != "" and DirAccess.make_dir_recursive_absolute(folder) != OK:
		quit(1)
		return
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	await picture("01_menu")
	if not game.menu.visible or not game.bodies or not game.bodies.moving:
		push_error("Start from the menu with a moving sky")
		quit(1)
		return
	if expected_ships <= 0 or game.catalog.size() != expected_ships:
		push_error("Expected %d ships in the catalog, found %d" % [expected_ships, game.catalog.size()])
		quit(1)
		return
	game.set_process(false)
	game.limit = 12.0
	var watch := button(game.menu,"구경하기")
	var fly := button(game.menu,"비행")
	var start := button(game.menu,"전투 시작")
	var sky = game.menu.find_child("SkyToggle",true,false)
	var orbit = game.menu.find_child("PlanetOrbits",true,false)
	var flash = game.menu.find_child("SkyLightning",true,false)
	var system = game.bodies
	var obs = game.observatory
	var rig = game.camrig
	check(root.get_visible_rect().encloses(game.menu.get_global_rect()),"menu fits viewport")
	click(watch)
	check(watch.button_pressed and game.watch,"watch selected")
	click(fly)
	if not game.flight or not game.pilot:
		push_error("flight start")
		quit(1)
		return
	var first: String = game.pilot.file
	check(not game.is_ai(0) and rig.chase == game.pilot,"manual pilot with battle spectator selected")
	key(KEY_N)
	check(first != game.pilot.file and game.pilot.model != null,"next ship")
	var chosen: String = game.pilot.file
	game.pilot.stick.z = 0.8
	game._process(37.0/60.0)
	var ship_pose: Transform3D = game.pilot.global_transform
	check(ship_pose.origin.length() > 0.1,"actual flight movement")
	key(KEY_C)
	key(KEY_C)
	key(KEY_F3)
	game._process(0.0)
	await picture("02_flight")
	check(game.stats_label.is_visible_in_tree(), "flight stats enabled")
	var sky_time: float = system.elapsed
	var camera: Transform3D = rig.cam.global_transform
	key(KEY_O)
	check(obs.visible and obs.target == rig.watching,"tracking to observation")
	game._process(0.0)
	await picture("03_observation")
	click(obs.map_button)
	await picture("04_map")
	click(obs.speeds[3600])
	game._process(3.0)
	await picture("05_preview")
	check(system.elapsed == sky_time+10800 and game.pilot.global_transform == ship_pose,"3 hour preview")
	key(KEY_ESCAPE)
	check(root.get_camera_3d() == rig.cam and rig.cam.global_transform == camera,"camera restored")
	check(game.stats_label.visible and system.elapsed == sky_time and game.pilot.file == chosen,"flight restored")
	await picture("06_return")
	key(KEY_ESCAPE)
	await picture("07_menu")
	check(game.menu.visible and not game.running and not game.flight and not obs.visible,"back to menu")
	check(not game.stats_label.visible and not game.hud.visible and not game.help.visible and not game.overlay.visible,"no flight HUD")
	check(not game.planet_fill.visible and game.env.ambient_light_sky_contribution == 1.0,"light reset")
	check(game.watch == watch.button_pressed,"watch option survives flight")
	var selector := game.menu.find_child("ShipChoice", true, false) as OptionButton
	check(selector.get_item_text(selector.selected).begins_with(chosen.get_basename()),"ship selector matches next flight")
	check(not rig.chase and not rig.watching and not game.fleet and not game.fx,"flight cleanup")
	click(orbit)
	if not flash.disabled:
		click(flash)
	click(sky)
	check(not system.visible and orbit.disabled and flash.disabled,"disable backdrop")
	click(sky)
	check(system.visible and not orbit.disabled and not system.planet_orbits,"preserve fixed positions")
	check(flash.disabled or (not game.lightning and not flash.button_pressed),"preserve lightning")
	click(start)
	if not game.running or game.flight:
		push_error("battle start")
		quit(1)
		return
	check(game.watch and game.is_ai(0) and game.is_ai(1),"both fleets controlled by AI")
	check(game.battle_hud.visible and game.battle_hud.watching and game.battle_hud.occupied.size() == 3,"spectator scoreboard only")
	check(not game.help.visible and not game.pilot and not game.show_stats,"no flight controls in watch mode")
	check(game.start_count == [25,25] and game.fleet.get_child_count() == 50,"50 ships")
	key(KEY_O)
	check(not obs.visible,"viewer unavailable in battle")
	var snapshot: Array = await round_result("08_battle")
	click(button(game.end_panel,"다시 하기"))
	await RenderingServer.frame_post_draw
	var replay: Array = await round_result("09_replay")
	check(snapshot == replay,"identical simulation state on replay")
	click(button(game.end_panel,"메뉴"))
	await picture("10_menu")
	check(not game.running and game.menu.visible and not game.end_panel,"return after battle")
	click(watch)
	click(orbit)
	click(fly)
	check(game.pilot.file == chosen and not game.watch,"manual flight re-entry")
	key(KEY_O)
	check(obs.visible and obs.elapsed == 0.0 and not obs.chart and obs.close_rate == 1,"new preview")
	key(KEY_V)
	key(KEY_ESCAPE)
	await RenderingServer.frame_post_draw
	click(start)
	check(game.running and not game.is_ai(0) and game.is_ai(1) and game.battle_hud.visible,"player command")
	check(not game.battle_hud.watching and game.battle_hud.occupied.size() >= 5,"show command and camera shortcuts")
	key(KEY_F3)
	game._process(0.25)
	await picture("11_command")
	check(game.stats_label.is_visible_in_tree(), "command stats enabled")
	print("INTEGRATION failures ",failures)
	quit(0 if failures == 0 else 1)

func round_result(label: String) -> Array:
	check(game.bodies.elapsed == 0 and game.time == 0 and not game.paused,"new clocks")
	check(game._push_t == 0 and not game._flip,"fresh step order and spacing")
	check(game._cam_t == 0 and game._cam_mode == "overview","fresh camera tour")
	for i in 52:
		game._process(0.25)
		if i == 18:
			await picture(label)
		if game.result != "":
			break
	await picture(label+"_end")
	check(game.end_panel != null and game.result != "","round complete")
	check(not game.battle_hud.visible and game.battle_hud.detail.is_empty(), "no battle HUD on results")
	var state := [game.result, game.time, game.lost.duplicate(true)]
	for side in game._all:
		for ship in side:
			state.append([ship.file,ship.position,ship.yaw,ship.hp,ship.alive])
	return state
