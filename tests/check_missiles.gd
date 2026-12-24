extends SceneTree
const Impacts := preload("res://battle/impact_effects.gd")
# Run against an imported three-faction prototype. Read actual socket extras before Formation.even_sides.
var game
var failures := 0
var samples := {}

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func load_samples() -> void:
	for file in game.info:
		var row: Dictionary = game.info[file]
		for entry in row.weapons:
			if entry.type != "missile":
				continue
			var launcher := String(entry.get("launcher", ""))
			if samples.has(launcher):
				continue
			var ship = game.ShipScript.new()
			ship.setup(game, 0, row.role, file, load(game.PACK.path_join(file)), Vector3.ZERO, 0.0, 5, null, null)
			game.fleet.add_child(ship)
			for w in ship.weapons:
				if String(w.socket.name) != entry.socket:
					continue
				check(w.kind == "missile" and not w.turret and w.launcher == launcher, file + " socket contract")
				check(w.socket.get_meta("extras").weapon == "missile", file + " GLB weapon")
				samples[launcher] = [ship, w]
				break

func check_impact(launcher: String, stats: Dictionary, target) -> void:
	var ship = samples[launcher][0]
	var w: Dictionary = samples[launcher][1]
	var fx = game.fx
	var heavy := launcher == "torpedo"
	var scale := float(w.scale)
	check(ship.weapon_group(w) == (launcher if launcher != "" else "missile"), launcher + " summary group")
	check(is_equal_approx(ship.lands(w), ship.LANDS["torpedo fixed"] if heavy else ship.LANDS.missile),
			launcher + " fleet balance key")
	for key in ["speed", "turn_rad_s", "reload", "cone"]:
		check(is_equal_approx(w[key], stats[key]), launcher + " " + key)
	check(is_equal_approx(w.dmg, stats.dmg * scale), launcher + " damage scaling")
	check(is_equal_approx(w.range, stats.range * (0.85 + 0.15 * minf(scale, 3.0))), launcher + " range scaling")
	check(w.cool >= 0.0 and w.cool <= w.reload, launcher + " initial cooldown")
	var origin: Vector3 = ship._muzzle(w)
	var beams := int(fx.beam_a.size())
	ship._launch(w, origin, Vector3.FORWARD, target)
	var start: Vector3 = origin
	if launcher == "vls":
		check(w.lift_m != 0.0, "VLS lift")
		start += ship.mesh.global_basis.y * w.lift_m
		check(fx.beam_a.size() == beams + 1 and fx.beam_b[-1].is_equal_approx(start), "VLS ejection")
	else:
		check(fx.beam_a.size() == beams, "forward launch")
	check(fx.mis_pos[0].is_equal_approx(start), launcher + " origin")
	check(is_equal_approx(fx.mis_vel[0].length(), stats.speed), launcher + " speed")
	check(is_equal_approx(fx.mis_turn[0], stats.turn_rad_s), launcher + " steering")
	check(is_equal_approx(fx.mis_life[0], w.range / stats.speed * 1.4), launcher + " fuel")
	check(is_equal_approx(fx.mis_size[0], (0.65 if heavy else 0.4) * clampf(scale, 0.6, 2.0)), launcher + " size")
	var hp := float(target.hp)
	var glows := int(fx.glow_kind.size())
	target.position = start
	# An impact on the final tick must not produce a second expiry effect.
	fx.mis_life[0] = game.STEP
	fx._tick_missiles(game.STEP)
	fx._tick_missiles(game.STEP)
	check(fx.mis_pos.is_empty() and is_equal_approx(hp - target.hp, w.dmg), launcher + " single hit")
	check(is_equal_approx(w.dealt, w.dmg) and is_equal_approx(ship.dealt, w.dmg), launcher + " single credit")
	var kinds: PackedFloat32Array = fx.glow_kind.slice(glows)
	var expected := [Impacts.BLAST] if heavy else [Impacts.HIT, Impacts.BLAST]
	check(kinds == PackedFloat32Array(expected), launcher + " impact count")
	if heavy:
		check(is_equal_approx(fx.glow_s1[-1], (target.radius * 0.25 + 0.8) * 2.2), "torpedo blast size")

func check_targeting(target) -> void:
	var ship = samples.torpedo[0]
	var w: Dictionary = samples.torpedo[1]
	ship.weapons.assign([w])
	ship.target = target
	var muzzle: Vector3 = ship._muzzle(w)
	var fx = game.fx
	for offset in [Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(46)) * 500, Vector3.FORWARD * (w.range + 1)]:
		target.position = muzzle + offset
		w.cool = 0.0
		ship._fire(game.STEP)
		check(fx.mis_pos.is_empty(), "AI rejects a target outside the envelope")
		ship.trigger = true
		ship.aim_point = target.position
		ship._fire_manual(game.STEP)
		check(fx.mis_target.size() == 1 and fx.mis_target[0] == null, "manual launch without lock")
		check(is_equal_approx(w.cool, w.reload), "manual reload")
		var hp := float(target.hp)
		var glows := int(fx.glow_kind.size())
		fx._tick_missiles(20.0)
		check(target.hp == hp and fx.glow_kind.size() == glows + 1 and fx.glow_kind[-1] == 0, "expiry only")
	target.position = muzzle + Vector3.FORWARD.rotated(Vector3.UP, deg_to_rad(44)) * 500
	w.cool = 0.0
	ship._fire(game.STEP)
	ship._fire(game.STEP)
	check(fx.mis_pos.size() == 1 and fx.mis_target[0] == target, "AI lock and reload")
	var velocity: Vector3 = fx.mis_vel[0]
	fx._tick_missiles(0.1)
	check(is_equal_approx(velocity.angle_to(fx.mis_vel[0]), 0.11), "torpedo turn in 0.1 s")
	var dealt := float(w.dealt)
	target.position = fx.mis_pos[0]
	target.hp = 1.0
	var before := int(fx.glow_kind.size())
	fx._tick_missiles(game.STEP)
	check(not target.alive and ship.kills == 1 and is_equal_approx(w.dealt - dealt, 1.0), "lethal hit and overkill")
	check(fx.glow_kind.slice(before) == PackedFloat32Array([Impacts.BREAKUP]), "lethal hit replaces torpedo explosion")

func run() -> void:
	game = load("res://main.tscn").instantiate()
	root.add_child(game)
	game.set_process(false)
	if not game._prepare():
		quit(1)
		return
	load_samples()
	var token_path := ProjectSettings.globalize_path(get_script().resource_path).get_base_dir().path_join("../design_system/tokens/weapons.json")
	var tokens = JSON.parse_string(FileAccess.get_file_as_string(token_path))
	if not tokens or not samples.has_all(["", "vls", "torpedo"]):
		push_error("Expected design tokens and all three missile launchers")
		quit(1)
		return
	var target = game.ShipScript.new()
	target.game = game
	target.hp = 5000.0
	game.fleet.add_child(target)
	var normal := {"dmg": 60.0, "range": 1000.0, "speed": 170.0, "reload": 6.0, "turn_rad_s": 2.4, "cone": 60.0}
	check_impact("", normal, target)
	check_impact("vls", normal, target)
	check_impact("torpedo", tokens.factions.corsair.weapons.heavy_torpedo.stats, target)
	check_targeting(target)
	game.free()
	print("Missile checks, failures ", failures)
	quit(1 if failures else 0)
