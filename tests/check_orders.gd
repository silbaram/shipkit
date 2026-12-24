extends "battle_scene.gd"
const Guides := preload("res://ui/order_guides.gd")

func button(at: Vector2, which: MouseButton, down: bool, shift := false) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = which
	event.position = at
	event.shift_pressed = shift
	event.pressed = down
	root.push_input(event, true)

func drag(start: Vector2, finish: Vector2, shift := false) -> Array:
	button(start, MOUSE_BUTTON_LEFT, true, shift)
	var motion := InputEventMouseMotion.new()
	motion.position = finish
	motion.button_mask = MOUSE_BUTTON_MASK_LEFT
	motion.shift_pressed = shift
	root.push_input(motion, true)
	check(game.dragging and game.drag_add == shift, "drag modifiers")
	return game.box_selection(game.drag_rect(), game.drag_add)

func right(p: Vector2) -> void:
	button(p, MOUSE_BUTTON_RIGHT, true)
	button(p, MOUSE_BUTTON_RIGHT, false)

# Sample rendered pixels near a destination or reticle, in viewport units.
func colored(frame: Image, p: Vector2, r: float, red: bool) -> int:
	var scale := Vector2(frame.get_size()) / root.get_visible_rect().size
	var center := Vector2i(p * scale)
	var extent := ceili(r * scale.x)
	var hits := 0
	for y in range(maxi(0, center.y - extent), mini(frame.get_height(), center.y + extent + 1)):
		for x in range(maxi(0, center.x - extent), mini(frame.get_width(), center.x + extent + 1)):
			var c := frame.get_pixel(x, y)
			if red:
				if c.r > 0.8 and c.g < 0.58 and c.b < 0.55:
					hits += 1
			elif c.r < 0.5 and c.g > 0.75 and c.b > 0.55 and c.g > c.b:
				hits += 1
	return hits

func run() -> void:
	if not await begin():
		return
	var cam: Camera3D = game.camrig.cam
	var mid := root.get_visible_rect().get_center()
	game.camrig.look(Vector3(0, 0, 690), 400)
	game.camrig.pitch = 45.0
	game.camrig.snap()
	var fighters: Array = game.ships[0].filter(func(s): return s.role == "fighter")
	var box := Rect2(cam.unproject_position(fighters[0].position), Vector2.ZERO)
	for ship in fighters:
		box = box.expand(cam.unproject_position(ship.position))
	box = box.grow(20)
	var preview := drag(box.end, box.position)
	check(preview == fighters and game.selected.is_empty(), "reverse drag previews only fighters")
	await picture("01_drag")
	button(box.position, MOUSE_BUTTON_LEFT, false)
	check(game.selected == preview, "preview matches actual selection")
	var extra := cam.unproject_position(game.ships[0][8].position)
	var first := cam.unproject_position(fighters[0].position)
	var added := drag(first - Vector2(7,7), extra + Vector2(12,12), true)
	check(added.size() > preview.size() and added.count(fighters[0]) == 1, "add without duplicates")
	key(KEY_ESCAPE)
	button(extra, MOUSE_BUTTON_LEFT, false)
	check(not game.dragging and game.selected == fighters, "cancel drag without replacing selection")
	added = drag(extra - Vector2(10,10), extra + Vector2(10,10), true)
	button(extra + Vector2(10,10), MOUSE_BUTTON_LEFT, false, true)
	check(added.size() == 9 and game.selected == added, "shift commit")
	button(extra, MOUSE_BUTTON_LEFT, true, true)
	button(extra, MOUSE_BUTTON_LEFT, false, true)
	check(game.selected == fighters, "shift click removes one")

	var destination := mid + Vector2(160, -162)
	right(destination)
	var plan := Guides.new(game.selected)
	check(plan.moves == fighters and plan.attacks.is_empty(), "move formation")
	await picture("02_move")
	var frame := root.get_texture().get_image()
	for ship in fighters:
		check(is_equal_approx(ship.home_y, ship.goal.y), "keep flight level")
		check(colored(frame, cam.unproject_position(ship.goal), 7, false) > 4, "actual projected goal")
	var old_goal: Vector3 = fighters[0].goal
	right(mid + Vector2(-160,-154))
	check(fighters[0].goal != old_goal, "new goal replaces old one")
	click(fighters[0], MOUSE_BUTTON_LEFT)
	await picture("03_single")
	check(Guides.new(game.selected).moves.size() == 1, "only show selected routes")
	key(KEY_ESCAPE)
	check(Guides.new(game.selected).moves.is_empty() and fighters[0].order == "move", "deselect keeps order")
	key(KEY_A, true)
	key(KEY_H)
	check(Guides.new(game.selected).moves.is_empty(), "halt clears movement")

	# Stage a visible enemy in the same shot without advancing the simulation.
	var enemy = game.ships[1].filter(func(s): return s.role == "battleship").front()
	enemy.position = game.camrig.ground(destination, enemy.home_y)
	game.selected = fighters.duplicate()
	right(destination)
	plan = Guides.new(game.selected)
	check(plan.attacks.size() == 1 and plan.attacks.get(enemy, []) == fighters, "one focused attack")
	await picture("04_attack")
	var red := colored(root.get_texture().get_image(), destination, 90.0, true)
	key(KEY_H)
	await picture("05_stop")
	check(red > colored(root.get_texture().get_image(), destination, 90.0, true) + 60, "reticle disappears on stop")
	check(fighters[0]._has_target() and Guides.new(game.selected).attacks.is_empty(), "auto aim is not an order")
	key(KEY_A, true)
	right(destination)
	plan = Guides.new(game.selected)
	check(plan.attacks.get(enemy, []).size() == hud.fleets[0].armed, "unarmed ships excluded")
	enemy.damage(enemy.hp + 1, enemy.position)
	check(Guides.new(game.selected).attacks.is_empty(), "target loss before next tick")
	game._to_menu()
	game.size = "large"
	game._start()
	key(KEY_A, true)
	right(mid + Vector2(270, -116))
	check(Guides.new(game.selected).moves.size() == 50, "50 actual arrival slots")
	await picture("06_fleet")
	frame = root.get_texture().get_image()
	var visible_slots := 0
	for ship in game.selected:
		var p := cam.unproject_position(ship.goal)
		if root.get_visible_rect().grow(-6).has_point(p) and not hud.occupied.any(func(rect): return rect.grow(6).has_point(p)):
			visible_slots += 1
			check(colored(frame, p, 5, false) > 2, "fleet slot at projected goal")
	check(visible_slots > Guides.MAX_ROUTES, "more visible slots than sampled routes")
	var mover = game.selected[0]
	mover.position = mover.goal
	mover._decide()
	check(Guides.new(game.selected).moves.size() == 49, "individual arrival")
	mover = game.selected[1]
	mover.damage(mover.hp + 1, mover.position)
	check(Guides.new(game.selected).moves.size() == 48, "individual loss")
	game._to_menu()
	check(not game.dragging and game.selected.is_empty(), "menu reset")
	print("ORDERS failures ", failures)
	quit(0 if failures == 0 else 1)
