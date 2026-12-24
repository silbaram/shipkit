extends "battle_scene.gd"
const Effects := preload("res://battle/impact_effects.gd")
# Compare the same hull, camera, hit points and simulation steps across renderers.
var ship
var fx
var center: Vector3
var near_distance: float
const FAR := 1800.0

func frame(label: String, distance: float) -> Image:
	game.camrig.look(center, distance)
	game.camrig.snap()
	game._update_point_stars()
	fx.draw()
	await picture(label)
	return root.get_texture().get_image()

func advance(steps: int) -> void:
	for i in steps:
		fx.tick(game.STEP)

func light_delta(before: Image, after: Image) -> float:
	var half := before.get_size() / 2
	var total := 0.0
	for y in range(half.y - 40, half.y + 40):
		for x in range(half.x - 40, half.x + 40):
			var a := before.get_pixel(x, y)
			var b := after.get_pixel(x, y)
			total += maxf(0.0, b.get_luminance() - a.get_luminance())
	return total

func ember_pixels(active: Image, clear: Image) -> int:
	var mid := active.get_size() / 2
	var scale := active.get_height() / 720.0
	var hits := 0
	# Check the fragments outside the fireball. Subtract the same sky.
	for y in range(-mid.y, mid.y):
		for x in range(-mid.y, mid.y):
			if x*x + y*y < 190.0 * 190.0 * scale * scale:
				continue
			var a := active.get_pixel(mid.x + x, mid.y + y)
			if a.r > 0.35 and a.r > a.b * 1.5 and a.r - clear.get_pixel(mid.x + x, mid.y + y).r > 0.25:
				hits += 1
	return hits

func check_arrival() -> void:
	game._start()
	fx = game.fx
	ship = game.ships[0].filter(func(s): return s.role == "fighter").front()
	var shooter = game.ships[1][0]
	var sound = game._sounds
	var shot := {"kind":"cannon", "dealt":0.0, "scale":1.0}
	var aim: Vector3 = ship.position
	var start := aim + Vector3.BACK * 225.0
	var hp: float = ship.hp
	game.shot_fired(shooter, shot, start)
	fx.bolt(start, aim, 450, 7, 0.35, Color.WHITE, [ship, 1.0, shooter, shot])
	fx.bolt(start, aim, 450, 7, 0.35, Color.WHITE, null)
	check(sound._pending.keys() == ["cannon"] and sound._pending.cannon.at == start, "only muzzle at launch")
	sound.reset()
	# A fighter crosses the old aim point during the half-second flight.
	ship.push = Vector3.RIGHT * 60.0
	for i in 29:
		ship.position += ship.velocity() * game.STEP
		advance(1)
	check(ship.hp == hp and fx.glow_pos.is_empty() and sound._pending.is_empty(), "no early impact")
	var head: Vector3 = start + fx.bolt_vel[0] * fx.bolt_t[0]
	check(head.distance_to(ship.position) < 7.5 + ship.radius, "tracer already closing on moving target")
	check(fx.bolt_vel[1].is_equal_approx(Vector3.FORWARD * 450.0), "miss stays straight")
	ship.position += ship.velocity() * game.STEP
	advance(1)
	check(ship.hp == hp - 1.0 and shot.dealt == 1.0 and fx.count() == 1, "one hit at original arrival")
	check(fx.glow_pos.size() == 1 and fx.glow_pos[0].distance_to(ship.position) <= ship.radius, "hit on fighter")
	check(sound._pending.keys() == ["metal"] and sound._pending.metal.at == fx.glow_pos[0], "sound at flash")
	advance(40)
	check(fx.count() == 0 and ship.hp == hp - 1.0, "miss fades without damage")

func check_lifecycle() -> void:
	game._start()
	fx = game.fx
	ship = game.ships[0].filter(func(s): return s.role == "battleship").front()
	check(fx.impacts.fragments.is_empty() and fx.impacts.pending.is_empty(), "new battle")
	var state := int(game.rng.state)
	var dodge := int(fx.rng.state)
	for i in 100:
		ship.damage(1.0, ship.position)
	check(fx.impacts.fragments.size() == Effects.HIT_LIMIT, "reserve space for destruction")
	for s in game.ships[0].duplicate():
		s.damage(s.hp, s.position)
	check(fx.impacts.fragments.size() == Effects.MAX_FRAGMENTS, "cap simultaneous losses")
	check(state == game.rng.state and dodge == fx.rng.state, "visuals never consume combat RNG")
	game.paused = true
	game._process(0.4)
	check(fx.impacts.fragments[0].age == 0.0 and fx.glow_age[0] == 0.0, "pause")
	game.paused = false
	var survivor = game.ships[1][0]
	var hp := float(survivor.hp)
	fx.bolt(survivor.position + Vector3.UP, survivor.position, 5, 1, 1, Color.WHITE, [survivor, hp, null])
	game._end()
	var time := float(game.time)
	for i in 150:
		game._process(game.STEP)
	check(survivor.hp == hp and game.time == time, "results never advance combat")
	check(game._dying.is_empty() and fx.glow_pos.is_empty() and fx.impacts.fragments.is_empty(), "last kill fades")
	check(fx.glows.visible_instance_count == 0 and fx.streaks.visible_instance_count == 0, "no frozen shots")
	game._to_menu()
	game.targets_on = true
	game.sound = false
	game._start_flight()
	var count := int(game.ships[1].size())
	var dummy = game.ships[1][0]
	dummy.damage(dummy.hp, dummy.position, game.pilot)
	check(game.fx.glow_kind.size() == 1 and game._respawn.size() == 1, "one flight kill")
	for i in 245:
		game._step(game.STEP)
	check(game.ships[1].size() == count and game._respawn.is_empty(), "target respawns")
	game._to_menu()

func run() -> void:
	if not await begin():
		return
	fx = game.fx
	ship = game.ships[0].filter(func(s): return s.role == "battleship").front()
	center = ship.position
	near_distance = ship.length * 2.2
	game.camrig.pitch = 24.0
	game.camrig.yaw = 56.0
	# Isolate the effect from the screen-space contact icon.
	game.overlay.hide()
	for fleet in game.ships:
		for other in fleet:
			if other != ship:
				other.hide()
	var at: Vector3 = center + ship.basis * Vector3(0.035, 0.039, -0.095) * ship.length
	var shot := {"kind":"cannon", "dealt":0.0}
	var heavy := {"kind":"missile", "launcher":"torpedo", "blast":2.2, "dealt":0.0}
	var clean := await frame("00_clean", near_distance)
	var initial_rng := int(fx.impacts.random.state)
	ship.damage(3.0, at, null, shot)
	var first: Vector3 = fx.impacts.fragments[0].velocity
	check(fx.glow_kind == PackedFloat32Array([Effects.HIT]) and fx.count() == 0, "surface hit only")
	advance(5)
	var hit := await frame("01_hit", near_distance)
	check(light_delta(clean, hit) > 0.5, "visible surface hit")
	var pairs := {"rail_cannon":[Effects.PIERCE, "pierce"], "railgun":[Effects.PIERCE, "pierce"],
			"rocket":[Effects.BLAST, "blast"], "laser":[Effects.HIT, "arc"], "prism_beam":[Effects.HIT, "arc"]}
	for kind in pairs:
		advance(60)
		game._sounds.reset()
		ship.damage(1.0, at, null, {"kind":kind, "blast":1.6 if kind == "rocket" else 1.0, "dealt":0.0})
		check(fx.glow_kind == PackedFloat32Array([pairs[kind][0]]) and game._sounds._pending.keys() == [pairs[kind][1]],
				kind + " pair")
		advance(5)
		var impact := await frame("01_" + kind, near_distance)
		check(light_delta(clean, impact) > 0.5, kind + " visible")
	advance(60)
	ship.damage(10.0, at, null, heavy)
	check(fx.glow_kind == PackedFloat32Array([Effects.BLAST]), "single surviving torpedo blast")
	advance(8)
	await frame("02_torpedo", near_distance)
	advance(60)
	var far := await frame("03_far_clean", FAR)
	for i in 8:
		ship.damage(1.0, at, null, shot)
	advance(4)
	var volley := await frame("04_far_volley", FAR)
	var volley_light := light_delta(far, volley)
	advance(60)
	ship.damage(ship.hp + 1.0, at, null, heavy)
	ship.damage(5.0, at, null, heavy)
	check(game._dying.size() == 1 and game.lost[0].battleship == 1, "one death")
	check(fx.glow_kind == PackedFloat32Array([Effects.BREAKUP]), "no ordinary hit on death")
	check(fx.impacts.pending.size() == 4, "capital ship chain")
	for i in 5:
		game._step(game.STEP)
	await frame("05_break", near_distance)
	for i in 13:
		game._step(game.STEP)
	check(not ship.visible, "hull hidden during breakup")
	await frame("06_blast", near_distance)
	var far_blast := await frame("07_far_blast", FAR)
	var blast_light := light_delta(far, far_blast)
	print("LIGHT volley ", volley_light, " blast ", blast_light)
	var scale := far.get_height() / 720.0
	check(blast_light > volley_light and blast_light > 1.0, "visible far kill")
	check(blast_light < 230.0 * scale * scale and volley_light < 18.0 * scale * scale, "bounded distant glare")
	advance(27)
	var debris := await frame("08_debris", near_distance)
	advance(120)
	var clear := await frame("09_clear", near_distance)
	var pixels := ember_pixels(debris, clear)
	print("EMBERS ", pixels)
	check(pixels > 8, "visible debris")
	check(fx.glow_pos.is_empty() and fx.impacts.fragments.is_empty() and fx.impacts.pending.is_empty(), "effects expire")
	game._start()
	fx = game.fx
	ship = game.ships[0].filter(func(s): return s.role == "battleship").front()
	check(initial_rng == fx.impacts.random.state, "reset visual seed")
	ship.damage(3.0, at, null, shot)
	check(fx.impacts.fragments[0].velocity.is_equal_approx(first), "repeatable ejection")
	check_arrival()
	check_lifecycle()
	print("IMPACTS failures ", failures)
	quit(0 if failures == 0 else 1)
