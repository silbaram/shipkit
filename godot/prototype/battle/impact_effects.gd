extends RefCounted
# Presentation only. Fragments and follow-up blasts age in game seconds. No
# reference to a target survives the hit, even for a respawning practice ship.
const BLAST := 1
const BREAKUP := 2
const SECONDARY := 3
const HIT := 4
const PIERCE := 5
const MAX_FRAGMENTS := 512
const HIT_LIMIT := 256  # leave room for a ship breaking up under heavy fire
const FIRE := Color(1.0, 0.36, 0.065)
const METAL := Color(1.0, 0.65, 0.22)
const PLASMA := Color(0.28, 0.84, 1.0)
const ION := Color(0.65, 0.59, 1.0)

class Fragment:
	var origin: Vector3
	var velocity: Vector3
	var width: float
	var tail: float
	var tint: Color
	var age := 0.0
	var life: float

var fragments: Array[Fragment] = []
var pending := []
var random := RandomNumberGenerator.new()

func _spray(at: Vector3, drift: Vector3, normal: Vector3, count: int, speed: float,
		width: float, duration: float, tint: Color, limit: int) -> void:
	for i in clampi(limit - fragments.size(), 0, count):
		var f := Fragment.new()
		var y := random.randf_range(-1, 1)
		var a := random.randf_range(0.0, TAU)
		var r := sqrt(maxf(0.0, 1.0 - y*y))
		var dir := Vector3(r*cos(a), y, r*sin(a))
		f.origin = at
		f.velocity = drift + (dir + normal).normalized() * speed * random.randf_range(0.45, 1.45)
		f.life = duration * random.randf_range(0.55, 1.15)
		f.width = width * random.randf_range(0.6, 1.45)
		f.tail = random.randf_range(0.035, 0.11)
		f.tint = tint
		fragments.append(f)

func hit(fx, ship, at: Vector3, weapon) -> void:
	if ship.hp <= 0.0:
		_destroy(fx, ship)
		return
	var w: Dictionary = weapon if weapon is Dictionary else {}
	var scale := float(w.get("blast", 1.0))
	var start: float = (ship.radius * 0.06 + 0.3) * scale
	var end: float = (ship.radius * 0.25 + 0.8) * scale
	var kind: String = w.get("kind", "")
	var rocket := kind == "rocket"
	var explosive := rocket or kind == "missile"
	var beam := kind in ["laser", "prism_beam"]
	var rail := kind in ["railgun", "rail_cannon"]
	var tint := ION if rail else (PLASMA if beam else METAL)
	var drift: Vector3 = ship.velocity()
	if rocket or w.get("launcher") == "torpedo":
		fx.glow(at, start, end, 0.34 if rocket else 0.5, FIRE, BLAST, 3.0)
	elif rail:
		fx.glow(at, start * 1.5, end * 2.1, 0.18, tint, PIERCE, 1.6, drift)
	else:
		fx.glow(at, start * 1.35, end * 1.55, 0.20 if beam else 0.24, tint, HIT, 1.6, drift)
		if explosive:
			fx.glow(at, ship.radius * 0.3, ship.radius * 0.9, 0.48, FIRE, BLAST, 3.0)
	var normal: Vector3 = (at - ship.position).normalized()
	_spray(at, drift, normal * 0.78, 12 if explosive else (4 if beam else 7),
			maxf(10.0, end * (5.5 if explosive else 9.0)), clampf(end * 0.06, 0.09, 0.44),
			0.48 if explosive else 0.27, tint, HIT_LIMIT)

func _destroy(fx, ship) -> void:
	var size: float = ship.length
	var drift: Vector3 = ship.velocity()
	var scale := clampf(size / 55.0, 0.0, 1.0)
	var duration := lerpf(0.72, 1.38, scale)
	fx.glow(ship.position, size * 0.31, size * 1.56, duration, FIRE, BREAKUP, 5.0, drift)
	_spray(ship.position, drift, Vector3.ZERO, 14 + roundi(34 * scale), maxf(9.0, size * 1.32),
			clampf(size * 0.009, 0.12, 0.65), duration, METAL, MAX_FRAGMENTS)
	# Propagate away from the centre along the bow and stern, in ship space.
	var count := 4 if size >= 40.0 else (2 if size >= 14.0 else 0)
	for i in count:
		var side := 1.0 if i % 2 == 0 else -1.0
		var z := (0.20 if i < 2 else 0.38) * side
		var offset := Vector3(random.randf_range(-0.065, 0.065), random.randf_range(-0.04, 0.04), z)
		var delay := 0.11 + 0.09 * i + random.randf_range(0.0, 0.04)
		pending.append({"delay":delay, "at":ship.position + ship.basis * offset * size + drift * delay,
				"size":size * random.randf_range(0.29, 0.50), "drift":drift})

func tick(fx, dt: float) -> void:
	for i in range(fragments.size() - 1, -1, -1):
		var f := fragments[i]
		f.age += dt
		if f.age >= f.life:
			fragments[i] = fragments.back()
			fragments.pop_back()
	for i in range(pending.size() - 1, -1, -1):
		var e: Dictionary = pending[i]
		e.delay -= dt
		if e.delay <= 0.0:
			fx.glow(e.at, e.size * 0.24, e.size * 1.3, 0.72, FIRE, SECONDARY, 1.0, e.drift)
			_spray(e.at, e.drift, Vector3.ZERO, 7, e.size * 1.6, e.size * 0.012, 0.68, FIRE, MAX_FRAGMENTS)
			pending.remove_at(i)
