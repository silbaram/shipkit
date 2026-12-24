extends Node3D
const EngineWake := preload("res://flight/engine_wake.gd")
# One ship in the prototype battle: a Node3D carrying a shipkit GLB scene (model), its flares (ship_lights.gd) and its
# turret aiming (turret_aim.gd). main.gd moves every ship with tick(dt) from one place, so pause and time scale hold
# for all. Ships live under a node at the origin with no turn, so position here is the world position.
#
# Everything about the ship comes from the GLB: its size (mesh box), its weapons (socket_<weapon>_N nodes and their
# extras: weapon, mount turret/fixed, firing arc), its turrets (head and gun nodes). The role (fleet.json) sets speed,
# turning and armour; hit points grow with the ship's size, a turret's damage with its size.

const ROLES := {
	# speed m/s, turn deg/s, accel m/s^2, armour (x hit points), behaviour, height band m
	"fighter": {"speed": 70.0, "turn": 110.0, "accel": 35.0, "armour": 1.0, "ai": "strafe", "alt": 30.0},
	"corvette": {"speed": 48.0, "turn": 70.0, "accel": 22.0, "armour": 1.2, "ai": "strafe", "alt": 18.0},
	"frigate": {"speed": 32.0, "turn": 45.0, "accel": 12.0, "armour": 1.3, "ai": "standoff", "alt": 10.0},
	"destroyer": {"speed": 30.0, "turn": 40.0, "accel": 10.0, "armour": 1.4, "ai": "standoff", "alt": 6.0},
	"cruiser": {"speed": 22.0, "turn": 28.0, "accel": 7.0, "armour": 1.6, "ai": "standoff", "alt": 0.0},
	"battleship": {"speed": 15.0, "turn": 18.0, "accel": 4.0, "armour": 2.0, "ai": "standoff", "alt": -6.0},
	"carrier": {"speed": 16.0, "turn": 18.0, "accel": 4.0, "armour": 1.5, "ai": "standoff", "alt": -4.0},
	"transport": {"speed": 20.0, "turn": 25.0, "accel": 6.0, "armour": 0.6, "ai": "standoff", "alt": -10.0},
	"miner": {"speed": 16.0, "turn": 20.0, "accel": 5.0, "armour": 0.7, "ai": "standoff", "alt": -12.0},
	"freighter": {"speed": 12.0, "turn": 12.0, "accel": 3.0, "armour": 0.35, "ai": "standoff", "alt": -16.0},
}
# per weapon: damage per shot, seconds between shots, shot speed m/s (0 = beam), range m, spread (radians), fire
# cone of fixed mounts (degrees off the nose), streak length and width m
const WEAPONS := {
	"cannon": {"dmg": 12.0, "reload": 1.6, "speed": 450.0, "range": 650.0, "spread": 0.012, "cone": 20.0, "len": 7.0, "w": 0.35},
	"laser": {"dmg": 5.0, "reload": 0.45, "speed": 0.0, "range": 480.0, "spread": 0.008, "cone": 20.0, "len": 0.0, "w": 0.2},
	"railgun": {"dmg": 80.0, "reload": 4.5, "speed": 1600.0, "range": 950.0, "spread": 0.003, "cone": 8.0, "len": 30.0, "w": 0.3},
	"missile": {"dmg": 60.0, "reload": 6.0, "speed": 170.0, "range": 1000.0, "turn_rad_s": 2.4, "spread": 0.0, "cone": 60.0, "len": 0.0, "w": 0.0},
	# the factions' own weapons (design_system/tokens/weapons.json stats): vanguard rail turrets, corsair gatlings and
	# rocket pods, the sovereign prism lance (a beam)
	"rail_cannon": {"dmg": 18.0, "reload": 1.8, "speed": 900.0, "range": 780.0, "spread": 0.007, "cone": 20.0, "len": 16.0, "w": 0.28},
	"rotary": {"dmg": 4.2, "reload": 0.14, "speed": 520.0, "range": 480.0, "spread": 0.028, "cone": 22.0, "len": 5.5, "w": 0.26},
	"rocket": {"dmg": 22.0, "reload": 4.2, "speed": 310.0, "range": 620.0, "spread": 0.045, "cone": 32.0, "len": 6.5, "w": 0.42},
	"prism_beam": {"dmg": 65.0, "reload": 3.6, "speed": 0.0, "range": 780.0, "spread": 0.002, "cone": 12.0, "len": 0.0, "w": 0.65},
}
# The socket stays a missile. Apply the heavy_torpedo token before rolling cooldown or scaling damage and range.
const TORPEDO := {"dmg": 120.0, "reload": 8.5, "speed": 135.0, "range": 920.0, "turn_rad_s": 1.1, "cone": 45.0}

# share of its damage per second a weapon deals while its ship is in the fight (target within 1.2 x its longest
# reach), by weapon and mount. Includes downtime from arcs, range and steering as well as misses.
# tests/profile_combat.gd measures total credited damage / total possible damage across seeded battles.
# For the four faction weapons and torpedoes, blend 75% of the pooled estimate with 25% of the prior.
# See plans/archive/19_preview_and_quality.md for both calibration runs and the separate 60-ship check.
const LANDS := {"cannon": 0.29, "laser": 0.26, "railgun": 0.3, "missile": 0.41,
		"cannon fixed": 0.13, "laser fixed": 0.12, "railgun fixed": 0.2,
		"rail_cannon": 0.35, "rotary": 0.16, "rotary fixed": 0.07, "rocket fixed": 0.09, "prism_beam fixed": 0.25,
		"torpedo fixed": 0.35}
const TRAVERSE := 70.0           # turret turn, degrees per second
const AIMED := 8.0               # a turret fires within this many degrees of its target
const HP_PER_M2 := 1.6           # hit points = HP_PER_M2 x armour x length^2
const ACQUIRE := 1.15            # idle ships take on enemies out to this many times their longest range
const ARENA := 3000.0            # nobody steers further than this from the middle
const COLORS := [Color(0.45, 0.8, 1.0), Color(1.0, 0.45, 0.2)]    # shots by side (ships with no faction): cyan, orange
# shots by faction (design_system/tokens/weapons.json shot_color_hex): vanguard cyan, corsair orange, sovereign
# turquoise; main.faction_color() falls back to COLORS when a faction fights on both sides
const SHOT := {"regular": Color(0.22, 0.91, 1.0), "outlaw": Color(1.0, 0.55, 0.1), "sovereign": Color(0.0, 0.94, 0.83)}
# how shots look, by weapon, mount and faction (weapons.json "vfx"; drawing only, the battle is the same): streak
# length/width (len, w), beam time (dur, s), a white core in the beam (core), the hit's blast size (blast x), rockets
# drawn beside each one that counts (salvo), a flash ring at the muzzle (ring), tracer colour (col), missile trail
# colour (trail). Apply weapon, mount, faction, then the torpedo launcher override.
const VFX := {
	"railgun": {"len": 38.0, "w": 0.36, "ring": true},
	"laser": {"dur": 0.14}, "laser fixed": {"dur": 0.1},
	"prism_beam": {"dur": 0.55, "core": true},
	"rotary": {"col": Color(1.0, 0.72, 0.3)},
	"rocket": {"salvo": 2, "blast": 1.6},
	"outlaw cannon": {"len": 9.0, "w": 0.45, "blast": 1.4},
	"outlaw missile": {"trail": Color(0.98, 0.57, 0.24)},
	"regular missile": {"trail": Color(0.73, 0.9, 0.99)},
	"torpedo": {"trail": Color(0.98, 0.57, 0.24), "blast": 2.2},
}

var game: Node                   # main.gd: ships, fx, is_ai(), ship_died()
var side := 0                    # 0 the player's fleet, 1 the computer's
var role := "frigate"
var file := ""
var look := ""                   # faction (fleet.json look): regular = vanguard, outlaw = corsair, sovereign
var shot := Color.WHITE          # shot colour (main.faction_color)
var by_faction := false          # shot is the faction's colour (else the side's)
var stats: Dictionary
var model: Node3D                # the GLB scene's root
var mesh: Node3D                 # the ship node (extras shipkit = 1)
var aim: Node                    # turret_aim.gd, or null
var wake: EngineWake
var length := 10.0
var radius := 3.0                # hits, spacing, picking
var far_m := 300.0               # beyond this the add-on shows the far mesh (turrets at rest)
var hp := 100.0
var hp_max := 100.0
var alive := true
var weapons: Array[Dictionary] = []
var reach := 0.0                 # longest weapon range (0: unarmed)
var close := 0.0                 # shortest gun range (missiles aside): standoff ships keep inside it
var shots_fired := 0
var kills := 0
var dealt := 0.0                 # damage done to enemies

# orders and AI
var order := "idle"              # idle, move, attack
var goal := Vector3.ZERO         # where to steer
var target = null                # ship the guns point at (an attack order chases it)
var ordered_target := false      # target given by the player: kept until it dies
var home_y := 0.0
var _hold := true                # stop and turn the nose to the target
var _think := 0.0
var _break := 0.0                # strafe: seconds left flying past before turning back
var _break_dir := Vector3.ZERO
var _aim_on := false
var _orbit := 1.0

# test flight (main.gd): the player flies this ship by hand, or it is a still target that never fires
var piloted := false
var flight_velocity := Vector3.ZERO
var approach_assist := false
var dummy := false
var stick := Vector3.ZERO        # piloted: x turn (-1 right .. 1 left), y climb (-1 .. 1), z throttle (-.3 .. 1)
var guns := true                 # piloted, auto fire: weapons fire at the target (they still track it when off)
var manual := true               # piloted: the player fires (trigger) where the mouse points; false: auto fire
var trigger := false             # piloted, manual: fire button held
var aim_point = null             # piloted, manual: world point the mouse points at (turrets turn to it), or null

# motion
var speed := 0.0
var yaw := 0.0
var pitch := 0.0
var roll := 0.0
var push := Vector3.ZERO         # spacing from neighbours (main.gd, 10 times a second)
var rng := RandomNumberGenerator.new()

func setup(g: Node, s: int, r: String, f: String, scene: PackedScene, pos: Vector3, heading: float, seed_i: int,
		lights: Script, turret_aim: Script) -> void:
	game = g
	side = s
	role = r if ROLES.has(r) else "frigate"
	file = f
	look = String((g.info.get(f, {}) as Dictionary).get("look", ""))
	var fc = g.faction_color(s, look)
	by_faction = fc is Color
	shot = fc if by_faction else COLORS[s]
	stats = ROLES[role]
	rng.seed = seed_i
	_orbit = 1.0 if rng.randf() < 0.5 else -1.0
	model = scene.instantiate() as Node3D
	for b in model.find_children("*", "StaticBody3D", true, false):    # the import's collision body: not used here
		b.free()
	add_child(model)
	mesh = _ship_node(model)
	if mesh is MeshInstance3D and (mesh as MeshInstance3D).mesh:
		var s3 := (mesh as MeshInstance3D).mesh.get_aabb().size
		length = maxf(s3.x, maxf(s3.y, s3.z))
		radius = 0.25 * (s3.x + s3.y + s3.z)
	var x = mesh.get_meta("extras") if mesh and mesh.has_meta("extras") else {}
	if x is Dictionary:
		far_m = float(x.get("far_m", far_m))
	hp_max = HP_PER_M2 * float(stats.armour) * length * length
	hp = hp_max
	position = pos
	yaw = heading
	home_y = pos.y
	goal = pos
	_orient()
	if mesh and lights:
		var l := Node3D.new()
		l.name = "Lights"
		l.set_script(lights)
		l.set("ship", mesh)
		l.set("engine_tint", SHOT.get(look, shot))
		add_child(l)
	if mesh and turret_aim:
		aim = Node.new()
		aim.name = "TurretAim"
		aim.set_script(turret_aim)
		aim.set("ship", mesh)
		aim.set("yaw_speed", TRAVERSE)
		aim.set("pitch_speed", 50.0)
		add_child(aim)
	_find_weapons()

func _ready() -> void:
	if has_node("Lights") and not dummy:
		wake = EngineWake.new(self, get_node("Lights"))

func _ship_node(root: Node) -> Node3D:
	for c in root.find_children("*", "Node3D", true, false):
		var e = c.get_meta("extras") if c.has_meta("extras") else null
		if e is Dictionary and int(e.get("shipkit", 0)) == 1:
			return c as Node3D
	return null

# weapons from the sockets' extras; a turret's size (its head's box) scales its damage and a little its range
func _find_weapons() -> void:
	if mesh == null:
		return
	var heads := {}
	for n in mesh.find_children("turret_*", "Node3D", true, false):
		var e = n.get_meta("extras") if n.has_meta("extras") else null
		if e is Dictionary and e.has("socket") and e.has("weapon"):
			heads[String(e.socket)] = n
	for n in mesh.find_children("socket_*", "Node3D", true, false):
		var e = n.get_meta("extras") if n.has_meta("extras") else null
		if not (e is Dictionary) or not e.has("weapon"):
			continue
		var kind := String(e.weapon)
		if not WEAPONS.has(kind):
			continue
		var w: Dictionary = WEAPONS[kind].duplicate()
		if kind == "missile":
			w.launcher = String(e.get("launcher", ""))
			w.lift_m = float(e.get("launch_lift_m", 0.0)) * float(e.get("up", 1))
			if w.launcher == "torpedo":
				w.merge(TORPEDO, true)
		var turret := String(e.get("mount", "fixed")) == "turret"
		var sc := clampf(length / 14.0, 0.8, 3.0)       # fixed mounts: by the ship's size
		var key := String(n.name)
		if turret and heads.has(key):
			var head := heads[key] as MeshInstance3D
			if head and head.mesh:
				var hs := head.mesh.get_aabb().size
				sc = clampf(maxf(hs.x, hs.z) / 0.8, 0.4, 5.0)
		var flat: Array = e.get("arc", [-180.0, 180.0])
		var arcs := []
		for i in range(0, flat.size() - 1, 2):
			arcs.append(Vector2(flat[i], flat[i + 1]))
		w.merge({"kind": kind, "socket": n, "turret": turret, "arcs": arcs, "scale": sc, "rest": _rel(n),
				"dealt": 0.0, "up": 0.0, "cool": rng.randf_range(0.0, float(w.reload))}, true)
		w.merge({"dur": 0.14, "core": false, "blast": 1.0, "salvo": 0, "ring": false}, true)
		for vk in [kind, kind + " fixed" if not turret else "", look + " " + kind]:
			w.merge(VFX.get(vk, {}), true)
		if kind == "missile" and w.launcher == "torpedo":
			w.merge(VFX.torpedo, true)
		w.col = w.col if w.has("col") and by_faction else shot
		if not w.has("trail"):
			w.trail = shot.lerp(Color.WHITE, 0.3)
		w.dmg = float(w.dmg) * sc
		w.range = float(w.range) * (0.85 + 0.15 * minf(sc, 3.0))
		reach = maxf(reach, w.range)
		if kind != "missile":
			close = w.range if close == 0.0 else minf(close, w.range)
		weapons.append(w)
	if close == 0.0:
		close = reach

## Estimated damage per second during engagement (for evening the sides).
func dps() -> float:
	var t := 0.0
	for w in weapons:
		t += float(w.dmg) / float(w.reload) * lands(w)
	return t

func lands(w: Dictionary) -> float:
	var kind := String(w.kind)
	var key := weapon_group(w)
	return float(LANDS.get(key if w.turret else key + " fixed", LANDS.get(kind, 0.3)))

# Keep the GLB weapon key "missile", but distinguish launchers in stats, HUD and audio.
func weapon_group(w: Dictionary) -> String:
	if w.kind == "missile" and w.get("launcher") in ["torpedo", "vls"]:
		return w.launcher
	return w.kind

## scale every weapon's damage and the hit points (main.gd evens the sides role by role)
func even_out(dmg_k: float, hp_k: float) -> void:
	for w in weapons:
		w.dmg = float(w.dmg) * dmg_k
	hp_max *= hp_k
	hp = hp_max

func armed() -> bool:
	return not weapons.is_empty()

func velocity() -> Vector3:
	return -basis.z * speed + push

# --- orders ----------------------------------------------------------------------------------------------------------

func order_move(p: Vector3) -> void:
	order = "move"
	goal = _bounded(Vector3(p.x, home_y, p.z))
	ordered_target = false
	_hold = false

func order_attack(t) -> void:
	order = "attack"
	target = t
	ordered_target = true
	_think = 0.0

func order_stop() -> void:
	order = "idle"
	ordered_target = false
	_hold = true

# --- every frame (main.gd) -------------------------------------------------------------------------------------------

func tick(dt: float, cam_pos: Vector3) -> void:
	if not alive:
		return
	if dummy:
		if aim and aim.is_processing():
			aim.set_process(false)            # turrets stay at rest
		return
	_think -= dt
	if _think <= 0.0:
		_think = 0.4 + rng.randf() * 0.2
		if piloted:
			_pick_target()
		else:
			_decide()
	if piloted:
		_fly(dt)
		if manual:
			_fire_manual(dt)
		elif guns:
			_fire(dt)
	else:
		_steer(dt)
		_fire(dt)
	if wake:
		wake.sample(self, dt)
	# turrets turn only up close (beyond the far-mesh distance the far mesh shows them at rest anyway), in game time:
	# turret_aim.gd's own _process is off and run from here
	if aim:
		if aim.is_processing():
			aim.set_process(false)        # Godot turned it on at ready (the script has _process)
		_aim_on = cam_pos.distance_to(position) < far_m * 1.15
		if _aim_on:
			if piloted and manual:
				aim.call("aim_at", aim_point)
			else:
				aim.call("aim_at", _lead_point(450.0) if _has_target() else null)
			aim.call("_process", dt)

func _has_target() -> bool:
	return is_instance_valid(target) and target.alive

# the nearest enemy; fighters and corvettes (strike craft) count other strike craft as twice as far: they go for
# the bigger ships and leave a dogfight to those that come at them
func _nearest_enemy(max_d: float):
	var best = null
	var bd := max_d * max_d
	var strike: bool = stats.ai == "strafe"
	for e in game.ships[1 - side]:
		var d := position.distance_squared_to(e.position)
		if strike and e.stats.ai == "strafe":
			d *= 4.0
		if d < bd:
			bd = d
			best = e
	return best

func _bounded(p: Vector3) -> Vector3:
	var f := Vector2(p.x, p.z)
	if f.length() > ARENA:
		f = f.normalized() * ARENA
	return Vector3(f.x, p.y, f.y)

# choose a target and where to steer (2-3 times a second)
func _decide() -> void:
	if ordered_target and not _has_target():
		ordered_target = false
		target = null
		if order == "attack":
			order_stop()
	var ai: bool = game.is_ai(side)
	if not ordered_target:
		var engage := reach * ACQUIRE if armed() else 600.0
		if ai and order == "idle":
			engage = 1e9                 # the computer's ships always go looking for a fight
		target = _nearest_enemy(reach if order == "move" else engage)
	if order == "move":
		_hold = false
		if Vector2(goal.x - position.x, goal.z - position.z).length() < maxf(radius * 2.0, 15.0):
			order_stop()
		return
	if not _has_target():
		_hold = true
		return
	var t = target
	var to: Vector3 = t.position - position
	var d := to.length()
	if not armed():
		# unarmed (civil ships): keep away from the nearest enemy
		_hold = d > 700.0
		goal = _bounded(position - to / maxf(d, 1.0) * 400.0)
		goal.y = home_y
		return
	var chase: bool = order == "attack" or ai or stats.ai == "strafe"
	if not chase:
		_hold = true                     # hold position and shoot what comes in range
		return
	_hold = false
	if stats.ai == "strafe":
		if _break > 0.0:
			goal = position + _break_dir * 300.0
		elif d < maxf(120.0, reach * 0.25):
			_break = rng.randf_range(1.5, 3.0)        # fly past, then come round again
			_break_dir = (-basis.z + Vector3(rng.randf_range(-0.6, 0.6), 0, rng.randf_range(-0.6, 0.6))).normalized()
			goal = position + _break_dir * 300.0
		else:
			goal = t.position
		goal.y = lerpf(home_y, t.position.y, 0.5)
	else:
		var want := close * 0.8
		if d > want:
			goal = t.position - to / d * want * 0.9
		else:
			# in range: circle slowly round the target at this distance (down to half of `want`): backing out to
			# `want` let a ship with longer guns keep one with shorter guns (lasers) out of range for good
			var r := maxf(d, want * 0.5)
			var around := Vector3(-to.z, 0, to.x).normalized() * _orbit
			goal = t.position - to / d * r + around * r * 0.5
		goal.y = home_y
	goal = _bounded(goal)

func _steer(dt: float) -> void:
	_break = maxf(0.0, _break - dt)
	var max_v: float = stats.speed
	var want_v := 0.0
	var want_yaw := yaw
	var to := goal - position
	var dist := Vector2(to.x, to.z).length()
	if _hold:
		if _has_target():
			var tt: Vector3 = target.position - position
			want_yaw = atan2(-tt.x, -tt.z)                     # nose towards the target (fixed guns)
	elif dist > 3.0:
		want_yaw = atan2(-to.x, -to.z)
		var stop := sqrt(2.0 * float(stats.accel) * dist)       # slow down to arrive
		want_v = minf(max_v, stop) if order == "move" or stats.ai != "strafe" else max_v
		if stats.ai != "strafe":
			var off := absf(wrapf(want_yaw - yaw, -PI, PI))
			want_v *= clampf(1.2 - off / PI * 1.4, 0.25, 1.0)  # big ships slow down to turn
	var turn := deg_to_rad(float(stats.turn)) * dt
	var dyaw := clampf(wrapf(want_yaw - yaw, -PI, PI), -turn, turn)
	yaw = wrapf(yaw + dyaw, -PI, PI)
	speed = move_toward(speed, want_v, float(stats.accel) * dt)
	var climb := clampf((goal.y - position.y) / maxf(dist, 30.0), -0.35, 0.35) if not _hold else 0.0
	pitch = lerpf(pitch, climb, clampf(dt * 2.0, 0.0, 1.0))
	var bank := dyaw / maxf(dt, 1e-4) / deg_to_rad(float(stats.turn)) * (0.6 if stats.ai == "strafe" else 0.15)
	roll = lerpf(roll, clampf(bank, -0.7, 0.7), clampf(dt * 3.0, 0.0, 1.0))
	_orient()
	position += velocity() * dt
	if _hold:
		position.y = move_toward(position.y, home_y, 2.0 * dt)

# test flight: the player's stick and throttle, the role's speed, turn rate and acceleration (no autopilot)
func _fly(dt: float) -> void:
	var turn := deg_to_rad(float(stats.turn))
	var dyaw := clampf(stick.x, -1.0, 1.0) * turn * dt
	yaw = wrapf(yaw + dyaw, -PI, PI)
	speed = move_toward(speed, clampf(stick.z, -0.3, 1.0) * float(stats.speed), float(stats.accel) * dt)
	pitch = lerpf(pitch, clampf(stick.y, -1.0, 1.0) * 0.45, clampf(dt * 2.0, 0.0, 1.0))
	var bank := clampf(stick.x, -1.0, 1.0) * absf(speed) / float(stats.speed) * (0.6 if stats.ai == "strafe" else 0.15)
	roll = lerpf(roll, clampf(bank, -0.7, 0.7), clampf(dt * 3.0, 0.0, 1.0))
	_orient()
	flight_velocity = velocity()
	var goal_pos := position + flight_velocity * dt
	approach_assist = false
	if game.bodies and game.bodies.visible and game.bodies.moving:
		var safe: Vector3 = game.bodies.flight_position(position, goal_pos, length, dt)
		if safe != goal_pos:
			flight_velocity = (safe - position) / dt
			approach_assist = true
			goal_pos = safe
	position = goal_pos

# test flight: the target the player picked while it lives, else the nearest enemy in reach
func _pick_target() -> void:
	if ordered_target and _has_target():
		return
	ordered_target = false
	target = _nearest_enemy(reach * ACQUIRE) if armed() else null

func _orient() -> void:
	basis = Basis.from_euler(Vector3(pitch, yaw, roll))

# where to aim at a moving target for a shot of this speed (first-order lead)
func _lead_point(shot_speed: float) -> Vector3:
	var p: Vector3 = target.global_position
	if shot_speed <= 0.0:
		return p
	var tv: Vector3 = target.velocity()
	return p + tv * (p.distance_to(global_position) / shot_speed)

# Weapons. A turret's aim is kept here as a yaw in the ship's frame for every ship alike, near the camera or not:
# it turns at TRAVERSE towards the target while the target is inside one of the socket's arcs, and fires within
# AIMED degrees (turret_aim.gd turns the visible turrets the same way while the camera is near). Fixed mounts fire
# when the target is inside their cone off the nose.
func _fire(dt: float) -> void:
	var ok := _has_target()
	var engaged := ok and position.distance_to(target.position) < reach * 1.2
	for w in weapons:
		w.cool = float(w.cool) - dt
		if engaged:
			w.up = float(w.up) + dt                      # seconds its ship was in the fight (statistics)
		if not ok:
			continue
		var from := _muzzle(w)
		var d := from.distance_to(target.global_position)
		if d > float(w.range) * 1.2:
			continue
		var p := _lead_point(float(w.speed))
		if w.turret:
			var y := _arc_yaw(w, p)
			if is_nan(y):
				continue
			if not w.has("yaw"):
				w.yaw = _yaw_of(from + mesh.global_basis * -(w.rest as Transform3D).basis.z, from)    # at rest
			var off := wrapf(y - float(w.yaw), -180.0, 180.0)
			w.yaw = wrapf(float(w.yaw) + clampf(off, -TRAVERSE * dt, TRAVERSE * dt), -180.0, 180.0)
			if absf(off) > AIMED:
				continue
		elif rad_to_deg((-basis.z).angle_to(p - from)) > float(w.cone):
			continue
		if w.cool > 0.0 or d > float(w.range):
			continue
		w.cool = float(w.reload) * rng.randf_range(0.9, 1.1)
		shots_fired += 1
		_shoot(w, from, p, d)

# Test flight, manual fire: turrets keep turning towards the mouse's point (inside their arcs) and fire within AIMED
# while the trigger is held; fixed guns fire along the nose, bent towards the mouse's point when it lies within their
# cone (a gimbal, as games do). Shots fly where they are aimed and hit the first enemy ship on their way.
func _fire_manual(dt: float) -> void:
	var fwd := -basis.z
	for w in weapons:
		w.cool = float(w.cool) - dt
		var from := _muzzle(w)
		var p: Vector3
		if w.turret:
			if aim_point == null:
				continue
			p = aim_point
			var y := _arc_yaw(w, p)
			if is_nan(y):
				continue
			if not w.has("yaw"):
				w.yaw = _yaw_of(from + mesh.global_basis * -(w.rest as Transform3D).basis.z, from)
			var off := wrapf(y - float(w.yaw), -180.0, 180.0)
			w.yaw = wrapf(float(w.yaw) + clampf(off, -TRAVERSE * dt, TRAVERSE * dt), -180.0, 180.0)
			if absf(off) > AIMED:
				continue
		else:
			p = from + fwd * float(w.range)
			if aim_point != null and rad_to_deg(fwd.angle_to((aim_point as Vector3) - from)) <= float(w.cone):
				p = aim_point
		if not trigger or w.cool > 0.0:
			continue
		w.cool = float(w.reload)
		shots_fired += 1
		_shoot_free(w, from, p)

# a shot along from -> p (spread by the weapon): the first enemy ship on the way takes it
func _shoot_free(w: Dictionary, from: Vector3, p: Vector3) -> void:
	var dir := (p - from).normalized()
	var sp := float(w.spread)
	dir = (dir + Vector3(rng.randf_range(-sp, sp), rng.randf_range(-sp, sp), rng.randf_range(-sp, sp))).normalized()
	var reach_w := float(w.range)
	var hit = _ray_hit(from, dir, reach_w)
	var end: Vector3 = hit[1] if hit else from + dir * reach_w
	var fx = game.fx
	var col: Color = w.col
	var sc: float = w.scale
	var muzzle := (w.socket as Node3D).global_position
	game.shot_fired(self, w, muzzle)
	match String(w.kind):
		"laser", "prism_beam":
			_beam(w, muzzle, end, col, sc)
			if hit:
				hit[0].damage(w.dmg, end, self, w)
		"missile":
			var t = hit[0] if hit else (target if _has_target() else null)
			# Manual fire can launch straight ahead without a lock. An off-axis selection must not bypass the cone.
			if t and w.launcher == "torpedo":
				var to: Vector3 = t.global_position - from
				if to.length() > reach_w or rad_to_deg((-basis.z).angle_to(to)) > float(w.cone):
					t = null
			_launch(w, from, dir, t)
		_:
			var fly := from.distance_to(end) / float(w.speed)
			fx.bolt(muzzle, end, float(w.speed), float(w.len) * minf(sc, 2.5), float(w.w) * sc, col,
					[hit[0], w.dmg, self, w] if hit else null, fly)
			_bolt_fx(w, muzzle, end, col, sc, fly)

# VLS sockets stay on the deck. Show the ejection stroke, then start guidance above the hull.
func _launch(w: Dictionary, from: Vector3, dir: Vector3, t) -> void:
	var sc := clampf(float(w.scale), 0.6, 2.0)
	if w.launcher == "vls" and w.lift_m != 0.0:
		var clear := from + mesh.global_basis.y * float(w.lift_m)
		game.fx.beam(from, clear, 0.12 * sc, w.trail, 0.08)
		from = clear
		dir = -mesh.global_basis.z.normalized()
	var size := 0.65 if w.launcher == "torpedo" else 0.4
	game.fx.missile(from, dir, float(w.speed), float(w.turn_rad_s), float(w.range) / float(w.speed) * 1.4, size * sc,
			w.trail, t, w.dmg, self, w)

# a beam's look: its time and width by weapon (VFX), the prism lance's white core, a flash at the emitter
func _beam(w: Dictionary, a: Vector3, b: Vector3, col: Color, sc: float) -> void:
	var fx = game.fx
	var dur := float(w.dur)
	fx.beam(a, b, float(w.w) * sc, col, dur)
	if w.core:
		fx.beam(a, b, float(w.w) * sc * 0.35, Color.WHITE, dur)
	var k := 2.0 if w.core else 1.0
	fx.glow(a, 0.3 * sc * k, 0.8 * sc * k, 0.12 * k, col, 0, 1.5 * k)

# around a bolt: the muzzle flash, the railgun's flash ring, the rocket salvo's other rockets (drawn only: they fly
# past the aim point and fade; placed by fixed offsets, so no random draw changes the battle)
func _bolt_fx(w: Dictionary, a: Vector3, b: Vector3, col: Color, sc: float, fly: float) -> void:
	var fx = game.fx
	fx.glow(a, 0.4 * sc, 1.4 * sc, 0.1, col.lerp(Color.WHITE, 0.5), 0, 1.5)
	if w.ring:
		fx.glow(a, 0.8 * sc, 4.5 * sc, 0.3, col, 0, 4.0)
	var n := int(w.salvo)
	if n <= 0:
		return
	var d := b - a
	var up := global_transform.basis.y.normalized()
	var across := d.cross(up).normalized()
	if across.length_squared() < 0.5:
		across = global_transform.basis.x.normalized()
	var spread := 1.5 + d.length() * 0.02
	for j in n:
		var sgn := 1.0 if j % 2 == 0 else -1.0
		var off := (across * sgn * (1.0 + 0.5 * float(j / 2)) + up * sgn * 0.35) * spread
		fx.bolt(a + off * 0.04, b + off, float(w.speed), float(w.len) * minf(sc, 2.5), float(w.w) * sc, col, null,
				fly * (1.0 + 0.05 * float(j + 1)))

# the first enemy ship a ray meets within `length` (a sphere of .75 x its radius): [ship, point] or null
func _ray_hit(from: Vector3, dir: Vector3, length: float):
	var best = null
	var bt := length
	for e in game.ships[1 - side]:
		if not e.alive:
			continue
		var r: float = e.radius * 0.75
		var oc: Vector3 = from - e.position
		var b := oc.dot(dir)
		var c := oc.length_squared() - r * r
		var disc := b * b - c
		if disc < 0.0:
			continue
		var t := -b - sqrt(disc)
		if t < 0.0:
			t = -b + sqrt(disc)
		if t >= 0.0 and t < bt:
			bt = t
			best = e
	return [best, from + dir * bt] if best != null else null

# a socket's place in the ship's frame as built (turret_aim.gd turns the visible turrets near the camera only, so the
# game reads every gun at rest: where the camera is changes nothing in the battle)
func _rel(n: Node) -> Transform3D:
	var t := Transform3D.IDENTITY
	while n != mesh and n is Node3D:
		t = (n as Node3D).transform * t
		n = n.get_parent()
	return t

func _muzzle(w: Dictionary) -> Vector3:
	return mesh.global_transform * (w.rest as Transform3D).origin

# yaw (degrees, 0 = ship forward, + = left) of a point seen from another, in the ship's frame
func _yaw_of(p: Vector3, from: Vector3) -> float:
	var frame := mesh.global_transform
	var up := frame.basis.y.normalized()
	var fwd := -frame.basis.z.normalized()
	var d := p - from
	return rad_to_deg(atan2(d.dot(up.cross(fwd)), d.dot(fwd)))

# the yaw of a point seen from the socket if it lies inside one of the socket's arcs (as turret_aim.gd), else NAN
func _arc_yaw(w: Dictionary, p: Vector3) -> float:
	var y := _yaw_of(p, _muzzle(w))
	for a: Vector2 in w.arcs:
		for k in [-360.0, 0.0, 360.0]:
			if y + k >= a.x and y + k <= a.y:
				return y
	return NAN

func _shoot(w: Dictionary, from: Vector3, p: Vector3, d: float) -> void:
	var t = target
	var fx = game.fx
	var col: Color = w.col
	var hit_r: float = t.radius
	var tv: Vector3 = t.velocity()
	# chance to hit: the target's size against the spread at this range, less when it moves fast (fighters)
	var chance := hit_r / (hit_r + float(w.spread) * d * 2.0 + 0.5) * (1.0 - minf(0.7, tv.length() / 100.0))
	var hit := rng.randf() < clampf(chance, 0.04, 0.95)
	var at := p + Vector3(rng.randf_range(-1, 1), rng.randf_range(-0.5, 0.5), rng.randf_range(-1, 1)) * hit_r * 0.35
	if not hit:
		var across := (p - from).cross(Vector3.UP).normalized()
		if across.length_squared() < 0.5:
			across = Vector3.RIGHT
		at = p + across * hit_r * rng.randf_range(1.3, 3.0) * (1.0 if rng.randf() < 0.5 else -1.0) \
				+ Vector3.UP * rng.randf_range(-1, 1) * hit_r
	var sc: float = w.scale
	var muzzle := (w.socket as Node3D).global_position    # drawn from the visible gun (turned near the camera)
	game.shot_fired(self, w, muzzle)
	match String(w.kind):
		"laser", "prism_beam":
			_beam(w, muzzle, at, col, sc)
			if hit:
				t.damage(w.dmg, at, self, w)
		"missile":
			_launch(w, from, (-basis.z).lerp((p - from).normalized(), 0.3), t)
		_:
			var fly := from.distance_to(at) / float(w.speed)
			fx.bolt(muzzle, at, float(w.speed), float(w.len) * minf(sc, 2.5), float(w.w) * sc, col,
					[t, w.dmg, self, w] if hit else null, fly)
			_bolt_fx(w, muzzle, at, col, sc, fly)

# by: the ship that fired, w: its weapon (statistics: damage dealt per ship and per weapon)
func damage(amount: float, at: Vector3, by = null, w = null) -> void:
	if not alive:
		return
	hp -= amount
	var real := minf(amount, amount + hp)
	if is_instance_valid(by):
		by.dealt += real
	if w is Dictionary:
		w.dealt = float(w.dealt) + real
	# The destruction flash and its sound both originate at the hull centre.
	if hp <= 0.0:
		at = position
	game.fx.impact(self, at, w)
	game.shot_landed(self, at, w)
	if hp <= 0.0:
		hp = 0.0
		alive = false
		if is_instance_valid(by) and by.alive:
			by.kills += 1
		game.ship_died(self)
