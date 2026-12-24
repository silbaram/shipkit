extends "battle_scene.gd"

func inspect(ship) -> void:
	game.camrig.look(ship.position, ship.length * 1.9)
	game.camrig.snap()
	var under_cursor = game._pick(root.get_visible_rect().get_center(), -1)
	check(under_cursor == ship, "pick the ship in view")
	game.overlay.set_hover(under_cursor)

func drag_from_panel() -> void:
	# Start on the scoreboard. The HUD must let the drag reach the game.
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.position = hud.occupied[0].get_center()
	press.pressed = true
	root.push_input(press, true)
	var motion := InputEventMouseMotion.new()
	motion.position = root.get_visible_rect().get_center()
	motion.button_mask = MOUSE_BUTTON_MASK_LEFT
	root.push_input(motion, true)
	check(game.dragging, "drag started over HUD")
	press.pressed = false
	press.position = motion.position
	root.push_input(press, true)
	check(not game.dragging, "drag finished")
	game._update_hud()
	check(game.selected.size() > 1 and hud.detail.count == game.selected.size(), "box selection")
	key(KEY_ESCAPE)

func inspector_placement() -> void:
	game._start()
	var cam: Camera3D = game.camrig.cam
	var flagship = game.ships[0].filter(func(s): return s.role == "battleship").front()
	var enemy = game.ships[1][0]
	var screen := root.get_visible_rect()
	var left := Vector2(173, screen.end.y - 210)
	var right := Vector2(screen.end.x - left.x, left.y)
	flagship.position = cam.project_position(left, 280.0)
	game.overlay.set_hover(flagship)
	await picture("07_hover_left")
	var dock: Rect2 = hud.occupied[3]
	check(dock.has_point(right) and not dock.has_point(left), "hover moves inspector away from hull")
	click(flagship, MOUSE_BUTTON_LEFT)
	game.overlay.set_hover(null)
	game._update_hud()
	check(hud.detail.selected and hud.occupied[3] == dock, "click keeps ship and panel apart")
	# The data stays the same as the ship crosses the old panel edge.
	var focal := 0.5 * screen.size.y / tan(deg_to_rad(cam.fov) * 0.5)
	var edge: float = hud.MARGIN + hud.WIDTH + 0.6 * flagship.length * focal / 280.0
	flagship.position = cam.project_position(Vector2(edge + 16, left.y), 280.0)
	game._update_hud()
	check(hud.occupied[3] == dock, "return margin prevents chatter")
	flagship.position = cam.project_position(Vector2(edge + 40, left.y), 280.0)
	game._update_hud()
	check(hud.occupied[3].has_point(left), "clear hull restores default side")
	flagship.position = cam.project_position(screen.get_center(), 280.0)
	enemy.position = cam.project_position(left, 500.0)
	flagship.order_attack(enemy)
	await picture("08_target_left")
	check(hud.occupied[3] == dock, "leave ordered enemy visible")
	flagship.position = cam.project_position(right, 280.0)
	game._update_hud()
	check(hud.occupied[3] == dock, "both sides occupied keep the current side")
	flagship.order_stop()
	game._update_hud()
	check(hud.occupied[3].has_point(left), "right-hand selection clears inspector")

func run() -> void:
	if not await begin():
		return
	await picture("01_start")
	print("Battle window ", root.size)
	check(hud.visible and hud.mouse_filter == Control.MOUSE_FILTER_IGNORE, "passive HUD")
	check(hud.detail.is_empty() and hud.occupied.size() == 5, "no inspector at start")
	drag_from_panel()
	key(KEY_EQUAL)
	game.time = 79.5
	game._update_hud()
	check(hud.clock_text == "1:19" and game.speed > 1.0 and hud.pace == str(game.speed) + "×", "time and rate")
	key(KEY_MINUS)
	for side in 2:
		var armed := 0
		for ship in game.ships[side]:
			if not ship.weapons.is_empty():
				armed += 1
		check(hud.fleets[side].initial == 25 and hud.fleets[side].armed == armed, "fleet strength")

	var flagship = game.ships[0].filter(func(s): return s.role == "battleship").front()
	var enemy = game.ships[1].filter(func(s): return s.role == "destroyer").front()
	var civilian = game.ships[0].filter(func(s): return not s.armed()).front()
	if not flagship or not enemy or not civilian:
		push_error("Expected a battleship, enemy destroyer and unarmed ship")
		quit(1)
		return
	click(flagship, MOUSE_BUTTON_LEFT)
	click(enemy, MOUSE_BUTTON_RIGHT)
	check(game.selected == [flagship] and flagship.target == enemy, "click selection and attack")
	game.overlay.set_hover(enemy)
	flagship.hp = 0.61 * flagship.hp_max
	for w in flagship.weapons:
		w.cool = 0.0
	flagship.weapons[0].cool = 1.0
	game.camrig.look(flagship.position, flagship.length * 1.9)
	game.camrig.pitch = 24.0
	game.camrig.yaw = 46.0
	game.camrig.snap()
	await picture("02_selected")
	var detail: Dictionary = hud.detail
	if not detail.get("selected", false):
		push_error("Selection must take precedence over hover")
		quit(1)
		return
	check(detail.health.percent == 61 and detail.order == "공격", "damage and attack")
	check(detail.target == "구축함" and not detail.in_range, "distant target")
	var ready := 0
	var total := 0
	for row in detail.weapons:
		ready += row.ready
		total += row.total
	check(total == flagship.weapons.size() and ready == total - 1, "weapon cooldowns")
	check(detail.weapons.any(func(w): return w.name == "수직 발사 미사일"), "vertical launchers")
	var old_pos: Vector3 = enemy.position
	enemy.position = flagship.position + Vector3.FORWARD * flagship.reach * 0.5
	game._update_hud()
	check(hud.detail.in_range and hud.detail.distance == roundi(flagship.reach * 0.5), "inside range")
	enemy.position = old_pos
	key(KEY_ESCAPE)
	inspect(enemy)
	await picture("03_enemy")
	check(not hud.detail.selected and hud.detail.side == 1 and hud.detail.order == "자동 전투", "enemy hover")
	check(hud.detail.weapons.any(func(w): return w.name == "중어뢰"), "heavy torpedoes")
	inspect(civilian)
	civilian.target = enemy
	await picture("04_unarmed")
	check(hud.detail.weapons.is_empty() and hud.detail.side == 0, "unarmed hover")

	game.overlay.set_hover(null)
	game.camrig.look(Vector3(0, 0, 850), 700.0)
	game.camrig.yaw = 0.0
	game.camrig.pitch = 32.0
	game.camrig.snap()
	key(KEY_A, true)
	key(KEY_SPACE)
	key(KEY_F3)
	civilian.order_move(Vector3.ZERO)
	await picture("05_squad")
	detail = hud.detail
	var maximum := 0.0
	for ship in game.ships[0]:
		maximum += ship.hp_max
	check(hud.stopped and detail.count == 25 and detail.armed == hud.fleets[0].armed, "select all and pause")
	check(detail.types.size() == 9 and detail.orders == {"idle":23, "move":1, "attack":1}, "types and orders")
	check(detail.health.percent == roundi(100.0 * (maximum - 0.39 * flagship.hp_max) / maximum), "combined health")
	key(KEY_H)
	game._update_hud()
	check(hud.detail.orders.idle == 25, "stop selection")
	key(KEY_F3)
	key(KEY_SPACE)
	click(flagship, MOUSE_BUTTON_LEFT)
	flagship.order_attack(enemy)
	enemy.damage(enemy.hp + 1.0, enemy.position)
	game._update_hud()
	check(hud.detail.target.is_empty() and hud.detail.order == "대기" and hud.fleets[1].alive == 24, "lost target")
	game.overlay.set_hover(flagship)
	flagship.damage(flagship.hp + 1.0, flagship.position)
	game._update_hud()
	check(hud.detail.is_empty() and hud.fleets[0].alive == 24, "lost selection and hover")
	await inspector_placement()
	game._to_menu()
	check(not hud.visible and hud.occupied.is_empty(), "menu reset")
	game.size = "large"
	game.watch = true
	game._start()
	game.overlay.set_hover(game.ships[0][0])
	await picture("06_watch")
	check(hud.fleets[0].alive == 50 and hud.fleets[1].initial == 50, "large restart")
	check(hud.watching and hud.detail.is_empty() and hud.occupied.size() == 3, "spectator")
	print("BATTLE HUD failures ", failures)
	quit(0 if failures == 0 else 1)
