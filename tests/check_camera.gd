extends "battle_scene.gd"
# Exercise the real input router and camera interpolation at repeatable times.
var rig
var tracker

func step(frames := 1, delta := 1.0 / 60.0) -> void:
	for i in frames:
		game._process(delta)
		rig._process(delta)

func orbit(dx: float, dy: float) -> void:
	var b := InputEventMouseButton.new()
	b.button_index = MOUSE_BUTTON_MIDDLE
	b.pressed = true
	b.position = root.get_visible_rect().get_center()
	root.push_input(b, true)
	var m := InputEventMouseMotion.new()
	m.relative = Vector2(dx, dy)
	m.position = b.position + m.relative
	m.button_mask = MOUSE_BUTTON_MASK_MIDDLE
	root.push_input(m, true)
	b.pressed = false
	root.push_input(b, true)

func framed(ships: Array) -> void:
	var screen := root.get_visible_rect()
	var focal := 0.5 * screen.size.y / tan(deg_to_rad(rig.cam.fov) * 0.5)
	for sh in ships:
		var p: Vector2 = rig.cam.unproject_position(sh.position)
		var radius := maxf(9.0, 1.15 * sh.radius * focal / rig.cam.global_position.distance_to(sh.position))
		check(not rig.cam.is_position_behind(sh.position) and screen.grow(-30).has_point(p), sh.name + " in frame")
		for panel in hud.occupied:
			check(not panel.grow(radius).has_point(p), sh.name + " hull and brackets clear of HUD")

func transitions() -> void:
	var ship = game.ships[0][0]
	key(KEY_SPACE)
	var reference := []
	for fps in [30, 60, 120]:
		var dt := 1.0 / float(fps)
		tracker.release()
		rig.look(Vector3(0, 0, 850), 700.0)
		rig.snap()
		game.selected.assign([ship])
		key(KEY_T)
		step(fps, dt)
		check(rig.focus.distance_to(ship.position) < 0.02, "single ship centred at %d fps" % fps)
		key(KEY_A, true)
		var ratio := 1.0
		var shift := 0.0
		var distances := []
		for i in fps:
			var distance: float = rig.dist
			var at: Vector2 = rig.cam.unproject_position(ship.position)
			step(1, dt)
			check(rig.dist >= distance - 0.001, "fleet zoom stays monotonic")
			ratio = maxf(ratio, rig.dist / distance)
			shift = maxf(shift, at.distance_to(rig.cam.unproject_position(ship.position)))
			if (i+1) % (fps/10) == 0:
				distances.append(rig.dist)
		if reference.is_empty():
			reference = distances
		for i in reference.size():
			check(absf(reference[i] - distances[i]) < 0.02, "same zoom at the same time")
		print("TRANSITION fps ", fps, " peak ratio ", ratio, " fighter shift ", shift)
		check(ratio < exp(8.0 * dt), "no abrupt pullback")
		check(shift < root.get_visible_rect().size.x * 0.7 * dt, "no screen jump")
		framed(game.selected)
	# Cancel during the transition, then exercise a slow frame of manual zoom.
	game.selected.assign([ship])
	tracker.follow([ship])
	step(1, 0.125)
	check(rig.dist > ship.length * 4.0, "slow frame still in transition")
	key(KEY_T)
	var held: float = rig.dist
	var center: Vector3 = rig.focus
	step(12)
	check(is_equal_approx(held, rig.dist) and center.is_equal_approx(rig.focus), "cancel holds distance and centre")
	click(ship, MOUSE_BUTTON_WHEEL_UP)
	step(1, 0.125)
	check(rig.dist < held and rig.dist > rig._want_dist, "slow wheel frame stays smooth")
	game._start()

func command() -> void:
	var ship = game.ships[0][0]
	click(ship, MOUSE_BUTTON_LEFT)
	check(game.selected == [ship], "picked fighter")
	ship.order_move(ship.position + Vector3.FORWARD * 640)
	key(KEY_T)
	step()
	check(rig.dist > ship.length * 3.0, "ease into tracking")
	step(88)
	check(tracker.subjects == [ship] and rig.focus.distance_to(ship.position) < 0.02, "follow moving fighter")
	var dist: float = rig.dist
	click(ship, MOUSE_BUTTON_WHEEL_DOWN)
	orbit(-125, -40)
	step(52)
	check(rig.dist > dist * 1.15 and rig.yaw > 30.0 and tracker.subjects == [ship], "orbit and zoom stay locked")
	check(shows_mode("함선 추적"), "tracking shown")
	await picture("01_follow")
	game.speed = 4.0
	step(12, 1.0 / 30.0)
	check(rig.focus.distance_to(ship.position) < 0.02, "no fast-forward lag")
	game.speed = 1.0
	key(KEY_SPACE)
	var frozen: Vector3 = rig.focus
	step(5)
	check(frozen.distance_to(rig.focus) < 0.01 and game.paused, "pause")
	key(KEY_D)
	check(tracker.subjects.is_empty() and game.selected == [ship], "pan releases camera only")
	key(KEY_SPACE)
	step(20)
	check(frozen.distance_to(rig.focus) < 0.01 and ship.position.distance_to(frozen) > 5.0, "manual view stays put")
	key(KEY_T)
	step(2)
	key(KEY_T)
	frozen = rig.focus
	step(10)
	check(frozen.distance_to(rig.focus) < 0.01, "toggle during approach holds current view")
	key(KEY_T)
	key(KEY_F)
	check(tracker.subjects.is_empty() and rig._want_focus == ship.position, "one-time focus")
	key(KEY_T)
	key(KEY_A, true)
	step(75)
	check(tracker.subjects.size() == 25 and shows_mode("편대 추적"), "track all")
	framed(game.selected)
	await picture("02_fleet")
	ship.damage(ship.hp+1.0, ship.position)
	step(2)
	check(tracker.subjects.size() == 24, "survivors stay tracked")
	var another = game.ships[0][0]
	click(another, MOUSE_BUTTON_LEFT)
	check(tracker.subjects == [another], "track the new selection")
	key(KEY_ESCAPE)
	check(game.selected.is_empty() and tracker.subjects.is_empty(), "clear tracked selection")

func engagement() -> void:
	var lead = game.ships[0].filter(func(s): return s.role == "battleship").front()
	var enemy = game.ships[1].filter(func(s): return s.role == "destroyer").front()
	var next = game.ships[1].filter(func(s): return s.role == "frigate").front()
	key(KEY_SPACE)
	lead.position = Vector3(-78, 10, 30)
	enemy.position = Vector3(78, -10, -30)
	next.position = Vector3(20, 50, 100)
	rig.yaw = 0.0
	rig.pitch = 26.0
	rig.look(Vector3.ZERO, 360)
	rig.snap()
	click(lead, MOUSE_BUTTON_LEFT)
	click(enemy, MOUSE_BUTTON_RIGHT)
	key(KEY_C)
	step(64)
	check(tracker.subjects == [lead] and tracker.opponent == enemy, "lock ordered pair")
	check(shows_mode("교전") and rig.focus.distance_to(Vector3.ZERO) < 0.1, "engagement center")
	framed([lead, enemy])
	await picture("03_engagement")
	var old_dist: float = rig.dist
	enemy.position.x += 180.0
	step(60)
	check(rig.dist > old_dist * 1.4, "frame grows with separation")
	framed([lead, enemy])
	orbit(220, 120)
	step(60)
	framed([lead, enemy])
	click(next, MOUSE_BUTTON_RIGHT)
	step(60)
	check(tracker.opponent == next and lead.target == next, "follow a new attack order")
	next.damage(next.hp + 1.0, next.position)
	step(65)
	check(tracker.opponent == null and tracker.subjects == [lead], "lost target retains lead")
	check(rig.focus.distance_to(lead.position) < 0.1, "recenter after target death")
	await picture("04_survivor")
	var last: Vector3 = rig.focus
	lead.damage(lead.hp + 1.0, lead.position)
	step(15)
	check(tracker.subjects.is_empty() and not tracker.touring and last.distance_to(rig.focus) < 0.01, "hold last position on death")
	key(KEY_C)
	step(3)
	check(tracker.opponent != null and game.selected.is_empty(), "engagement without orders")
	key(KEY_C)
	check(tracker.subjects.is_empty(), "toggle engagement")

func spectator() -> void:
	game._to_menu()
	game.watch = true
	game.size = "large"
	game._start()
	check(tracker.touring and tracker.subjects.is_empty(), "spectator tour on start")
	step(50)
	key(KEY_SPACE)
	var timer: float = game._cam_t
	step(6)
	check(game._cam_t == timer, "pause freezes the tour")
	orbit(-82, 25)
	check(not tracker.touring and shows_mode("자유 시점"), "manual spectator orbit")
	var angle: float = rig.yaw
	key(KEY_SPACE)
	step(20)
	check(rig.yaw == angle, "automatic orbit doesn't take back control")
	var enemy = game.ships[1][0]
	rig.look(enemy.position, 95)
	rig.snap()
	click(enemy, MOUSE_BUTTON_LEFT)
	step(70)
	check(tracker.subjects == [enemy] and game.selected.is_empty(), "spectate either fleet without selection")
	check(game.is_ai(0) and game.is_ai(1) and hud.detail.is_empty(), "both sides are still AI")
	await picture("05_watch_ship")
	key(KEY_C)
	step(60)
	check(tracker.subjects == [enemy] and tracker.opponent != null, "spectator follows engagement")
	await picture("06_watch_engagement")
	key(KEY_V)
	check(tracker.touring and tracker.subjects.is_empty() and game._cam_t == 0, "resume overview")
	step(60)
	await picture("07_tour")
	click(enemy, MOUSE_BUTTON_WHEEL_UP)
	check(not tracker.touring, "wheel takes over from tour")
	key(KEY_V)
	var opponent = game.ships[0][0]
	opponent.position = enemy.position + Vector3.RIGHT * 90.0
	enemy.target = opponent
	game._cam_t = 20.0
	game._tour(0.0)
	check(game._cam_mode == "close" and game._close != null, "tour finds active combat")
	if game._close != null:
		var close = game._close
		close.damage(close.hp+1.0, close.position)
		step()
		check(game._cam_mode == "overview" and tracker.touring, "tour returns to overview on death")
	# Advance to live combat, then frame the action without giving either
	# side an order or using the RNG that controls the simulation.
	for i in 720:
		game._step(game.STEP)
	var seed_state: int = game.rng.state
	key(KEY_C)
	check(game.rng.state == seed_state and game.selected.is_empty(), "watch camera is read-only")
	check(tracker.opponent != null and not tracker.subjects.is_empty(), "find a live engagement")
	if tracker.opponent != null:
		var lead = tracker.subjects[0]
		check(lead.target == tracker.opponent and lead.position.distance_to(lead.target.position) <= lead.reach, "prefer active fire")
		key(KEY_SPACE)
		step(75)
		framed([lead, tracker.opponent])
		await picture("08_action")
		key(KEY_SPACE)
	game._end()
	check(tracker.subjects.is_empty() and not tracker.touring and not hud.visible, "end releases tracking")
	game._to_menu()
	game.watch = false
	game._start()
	check(not tracker.touring and tracker.subjects.is_empty() and hud.camera_text.is_empty(), "manual restart")
	key(KEY_C)
	game._to_menu()
	game._start_flight()
	check(game.pilot == rig.chase and tracker.subjects.is_empty(), "no battle tracking in flight")
	key(KEY_C)
	check(tracker.opponent == null and rig.chase == game.pilot, "flight key remains independent")
	game._to_menu()

func shows_mode(prefix: String) -> bool:
	game._update_hud()
	return hud.camera_text.begins_with(prefix)

func run() -> void:
	if not await begin():
		return
	rig = game.camrig
	tracker = game.tracking
	transitions()
	await command()
	await engagement()
	await spectator()
	print("CAMERA failures ", failures)
	quit(0 if failures == 0 else 1)
