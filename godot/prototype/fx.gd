extends Node3D
# Battle effects for the prototype: bolts (cannons, railguns), beams (lasers), missiles, and glows (muzzle flashes,
# hits, explosions). Every kind of mark is one MultiMesh, so the whole battle's shots cost two draw calls however
# many fly: streaks (a quad stretched between two points, facing the camera) and glows (camera-facing discs).
# Hull fragments share the shot buffer, but don't enter projectile simulation or statistics.
#
# The game asks for shots; a shot that hits calls back the ship it was aimed at (ship.damage) when it arrives.

const ImpactEffects := preload("res://battle/impact_effects.gd")
const STREAK_SHADER := preload("res://battle/streak.gdshader")
const GLOW_SHADER := preload("res://battle/glow.gdshader")

const STRIDE := 20         # floats per instance: 3x4 transform, colour, custom

var streaks: MultiMesh
var glows: MultiMesh
var _sbuf := PackedFloat32Array()
var _gbuf := PackedFloat32Array()

# bolts: hits and flight times are fixed at launch. Only the visible line can be corrected.
var bolt_from := PackedVector3Array()
var bolt_vel := PackedVector3Array()
var bolt_t := PackedFloat32Array()          # seconds flown
var bolt_end := PackedFloat32Array()        # seconds to fly
var bolt_len := PackedFloat32Array()
var bolt_w := PackedFloat32Array()
var bolt_col := PackedColorArray()
var bolt_hit: Array = []                    # [ship, damage, shooter, weapon] or null (a miss flies on and fades)

# beams: lasers, drawn for a moment from muzzle to the hit (or miss) point
var beam_a := PackedVector3Array()
var beam_b := PackedVector3Array()
var beam_t := PackedFloat32Array()
var beam_w := PackedFloat32Array()
var beam_col := PackedColorArray()
var beam_dur := PackedFloat32Array()       # seconds shown (pulse lasers ~.1, the prism lance .55)

# missiles: steer towards their target, hit within its radius, or run out of fuel
var mis_pos := PackedVector3Array()
var mis_vel := PackedVector3Array()
var mis_life := PackedFloat32Array()
var mis_turn := PackedFloat32Array()        # radians per second
var mis_col := PackedColorArray()
var mis_target: Array = []                  # ship or null
var mis_dmg := PackedFloat32Array()
var mis_size := PackedFloat32Array()
var mis_by: Array = []                      # the ship that fired it (kills)
var mis_w: Array = []                       # and its weapon (statistics)

# glows: position, drift, size from/to, seconds, age, colour, kind, smallest px
var glow_pos := PackedVector3Array()
var glow_drift := PackedVector3Array()
var glow_s0 := PackedFloat32Array()
var glow_s1 := PackedFloat32Array()
var glow_dur := PackedFloat32Array()
var glow_age := PackedFloat32Array()
var glow_col := PackedColorArray()
var glow_kind := PackedFloat32Array()
var glow_px := PackedFloat32Array()
var impacts := ImpactEffects.new()
var prime_materials := false
var rng := RandomNumberGenerator.new()      # game draws (missile dodges); main.gd seeds it

func _ready() -> void:
	streaks = _make(_streak_mesh(), STREAK_SHADER, "Streaks")
	glows = _make(QuadMesh.new(), GLOW_SHADER, "Glows")

func _make(mesh: Mesh, shader: Shader, n: String) -> MultiMesh:
	var mat := ShaderMaterial.new()
	mat.shader = shader
	mesh.surface_set_material(0, mat)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = 0
	var mi := MultiMeshInstance3D.new()
	mi.name = n
	mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3.ONE * -1e5, Vector3.ONE * 2e5)      # shots are everywhere: never culled
	add_child(mi)
	return mm

# a quad from x 0 to 1, y -0.5 to 0.5: the streak shader puts x on the line and y across it
func _streak_mesh() -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(0, -0.5, 0), Vector3(1, -0.5, 0), Vector3(1, 0.5, 0), Vector3(0, 0.5, 0)])
	a[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	a[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m

# --- asking for shots ----------------------------------------------------------------------------------------------

## A straight shot from `from` to `to` at `speed`; `hit` = [ship, damage, shooter] lands when it gets there (null: a miss,
## which flies on past the point and fades).
# fly: seconds to the target in game time (from the gun's place at rest, so a hit lands at the same moment whether
# the camera was near enough to turn the visible turret or not); the bolt is drawn from `from` (the visible muzzle)
func bolt(from: Vector3, to: Vector3, speed: float, length: float, width: float, col: Color, hit, fly := -1.0) -> void:
	var d := to - from
	var dist := d.length()
	if dist < 0.01:
		return
	if fly <= 0.0:
		fly = dist / speed
	bolt_from.append(from)
	bolt_vel.append(d / fly)
	bolt_t.append(0.0)
	bolt_end.append(fly + (0.0 if hit else 0.6))
	bolt_len.append(length)
	bolt_w.append(width)
	bolt_col.append(col)
	bolt_hit.append(hit)

func beam(from: Vector3, to: Vector3, width: float, col: Color, dur := BEAM_S) -> void:
	beam_a.append(from)
	beam_b.append(to)
	beam_t.append(0.0)
	beam_w.append(width)
	beam_col.append(col)
	beam_dur.append(maxf(dur, 0.02))

func missile(from: Vector3, dir: Vector3, speed: float, turn: float, life: float, size: float, col: Color, target, dmg: float, by = null, w = null) -> void:
	mis_pos.append(from)
	mis_vel.append(dir.normalized() * speed)
	mis_life.append(life)
	mis_turn.append(turn)
	mis_col.append(col)
	mis_target.append(target)
	mis_dmg.append(dmg)
	mis_size.append(size)
	mis_by.append(by)
	mis_w.append(w)

func glow(pos: Vector3, s0: float, s1: float, dur: float, col: Color, kind := 0, px := 2.0,
		drift := Vector3.ZERO) -> void:
	glow_pos.append(pos)
	glow_drift.append(drift)
	glow_s0.append(s0)
	glow_s1.append(s1)
	glow_dur.append(dur)
	glow_age.append(0.0)
	# A phase from the birth position stays fixed as a cloud drifts and
	# MultiMesh slots are reused. No new random draws per frame.
	if kind in [ImpactEffects.BLAST, ImpactEffects.BREAKUP, ImpactEffects.SECONDARY]:
		col.a = fposmod(pos.dot(Vector3(0.103, 0.271, 0.061)), 1.0)
	glow_col.append(col)
	glow_kind.append(kind)
	glow_px.append(px)

func impact(ship, at: Vector3, weapon) -> void:
	impacts.hit(self, ship, at, weapon)

func count() -> int:
	return bolt_from.size() + beam_a.size() + mis_pos.size()

# --- every frame ----------------------------------------------------------------------------------------------------

func tick(dt: float) -> void:
	_tick_bolts(dt)
	_tick_beams(dt)
	_tick_missiles(dt)
	tick_effects(dt)

func draw(show_shots := true) -> void:
	_draw_streaks(show_shots)
	_draw_glows(mis_pos.size() if show_shots else 0)
	if prime_materials:
		# Exercise both shaders once without emitting a shot or changing the RNG.
		prime_materials = false
		_sbuf = _fit(streaks, _sbuf, 1)
		_gbuf = _fit(glows, _gbuf, 1)
		for mm in [streaks, glows]:
			if mm.visible_instance_count == 0:
				mm.set_instance_transform(0, Transform3D.IDENTITY)
				mm.set_instance_color(0, Color.TRANSPARENT)
				mm.set_instance_custom_data(0, Color.TRANSPARENT)
				mm.visible_instance_count = 1

# The original lead can be many hull lengths off after a turn. Keep its
# scatter inside the target, easing larger corrections into the drawn line.
# Neither the hit roll nor its arrival time depends on this adjustment.
func _align_bolt(i: int, ship, dt: float) -> void:
	var remaining := maxf(0.0, bolt_end[i] - bolt_t[i])
	var center: Vector3 = ship.position + ship.velocity() * remaining
	var aim := bolt_from[i] + bolt_vel[i] * bolt_end[i]
	var offset := aim - center
	var radius: float = ship.radius * 0.5
	if offset.length_squared() <= radius * radius:
		return
	var contact := center + offset.limit_length(radius)
	var blend := dt / (dt + minf(remaining, 0.10))
	bolt_vel[i] = bolt_vel[i].lerp((contact - bolt_from[i]) / bolt_end[i], blend)

func _tick_bolts(dt: float) -> void:
	var i := 0
	while i < bolt_from.size():
		bolt_t[i] += dt
		var arrived := bolt_t[i] >= bolt_end[i]
		var h = bolt_hit[i]
		if h != null and is_instance_valid(h[0]) and h[0].alive:
			_align_bolt(i, h[0], dt)
			if arrived:
				var p: Vector3 = bolt_from[i] + bolt_vel[i] * bolt_end[i]
				h[0].damage(h[1], p, h[2], h[3] if h.size() > 3 else null)
		if arrived:
			_remove_bolt(i)
		else:
			i += 1

func _remove_bolt(i: int) -> void:
	var last := bolt_from.size() - 1
	if i != last:
		bolt_from[i] = bolt_from[last]; bolt_vel[i] = bolt_vel[last]; bolt_t[i] = bolt_t[last]
		bolt_end[i] = bolt_end[last]; bolt_len[i] = bolt_len[last]; bolt_w[i] = bolt_w[last]
		bolt_col[i] = bolt_col[last]; bolt_hit[i] = bolt_hit[last]
	bolt_from.resize(last); bolt_vel.resize(last); bolt_t.resize(last); bolt_end.resize(last)
	bolt_len.resize(last); bolt_w.resize(last); bolt_col.resize(last); bolt_hit.resize(last)

const BEAM_S := 0.14       # a beam's time on screen unless the weapon says otherwise (ship.gd VFX)

func _tick_beams(dt: float) -> void:
	var i := 0
	while i < beam_a.size():
		beam_t[i] += dt
		if beam_t[i] >= beam_dur[i]:
			var last := beam_a.size() - 1
			beam_a[i] = beam_a[last]; beam_b[i] = beam_b[last]; beam_t[i] = beam_t[last]
			beam_w[i] = beam_w[last]; beam_col[i] = beam_col[last]; beam_dur[i] = beam_dur[last]
			beam_a.resize(last); beam_b.resize(last); beam_t.resize(last); beam_w.resize(last); beam_col.resize(last)
			beam_dur.resize(last)
		else:
			i += 1

func _tick_missiles(dt: float) -> void:
	var i := 0
	while i < mis_pos.size():
		var t = mis_target[i]
		var v: Vector3 = mis_vel[i]
		var speed := v.length()
		var done := false
		if is_instance_valid(t) and t.alive:
			var to: Vector3 = t.global_position - mis_pos[i]
			var dist := to.length()
			if dist <= t.radius:
				# fast small ships dodge: the missile loses them and flies on until its fuel is out
				if rng.randf() < clampf((t.velocity().length() - 20.0) / 100.0, 0.0, 0.6):
					mis_target[i] = null
				else:
					t.damage(mis_dmg[i], mis_pos[i], mis_by[i], mis_w[i])
					done = true
			else:
				var want := to / dist
				var now := v / speed
				var ang := now.angle_to(want)
				var step := mis_turn[i] * dt
				if ang > 1e-4:
					var axis := now.cross(want)
					if axis.length_squared() < 1e-10:
						axis = Vector3.UP
					now = now.rotated(axis.normalized(), minf(step, ang))
				v = now * speed
		mis_life[i] -= dt
		if not done and mis_life[i] <= 0.0:
			glow(mis_pos[i], 1.0, 4.0, 0.3, mis_col[i], 0, 2.0)
			done = true
		if done:
			var last := mis_pos.size() - 1
			mis_pos[i] = mis_pos[last]; mis_vel[i] = mis_vel[last]; mis_life[i] = mis_life[last]
			mis_turn[i] = mis_turn[last]; mis_col[i] = mis_col[last]; mis_target[i] = mis_target[last]
			mis_dmg[i] = mis_dmg[last]; mis_size[i] = mis_size[last]; mis_by[i] = mis_by[last]; mis_w[i] = mis_w[last]
			mis_pos.resize(last); mis_vel.resize(last); mis_life.resize(last); mis_turn.resize(last)
			mis_col.resize(last); mis_target.resize(last); mis_dmg.resize(last); mis_size.resize(last); mis_by.resize(last); mis_w.resize(last)
		else:
			mis_vel[i] = v
			mis_pos[i] += v * dt
			i += 1

func tick_effects(dt: float) -> void:
	impacts.tick(self, dt)
	var i := 0
	while i < glow_pos.size():
		glow_age[i] += dt
		if glow_age[i] >= glow_dur[i]:
			var last := glow_pos.size() - 1
			glow_drift[i] = glow_drift[last]
			glow_drift.resize(last)
			glow_pos[i] = glow_pos[last]; glow_s0[i] = glow_s0[last]; glow_s1[i] = glow_s1[last]
			glow_dur[i] = glow_dur[last]; glow_age[i] = glow_age[last]; glow_col[i] = glow_col[last]
			glow_kind[i] = glow_kind[last]; glow_px[i] = glow_px[last]
			glow_pos.resize(last); glow_s0.resize(last); glow_s1.resize(last); glow_dur.resize(last)
			glow_age.resize(last); glow_col.resize(last); glow_kind.resize(last); glow_px.resize(last)
		else:
			i += 1

# --- buffers ---------------------------------------------------------------------------------------------------------

# instance i of a buffer: a streak from a to b (basis x = b - a, the rest any unit axes), colour, custom
func _put(buf: PackedFloat32Array, i: int, a: Vector3, x: Vector3, col: Color, c0: float, c1: float, c2: float, c3: float) -> void:
	var o := i * STRIDE
	var y := Vector3.UP if absf(x.normalized().y) < 0.9 else Vector3.RIGHT
	var z := x.cross(y).normalized()
	y = z.cross(x).normalized()
	buf[o] = x.x; buf[o + 1] = y.x; buf[o + 2] = z.x; buf[o + 3] = a.x
	buf[o + 4] = x.y; buf[o + 5] = y.y; buf[o + 6] = z.y; buf[o + 7] = a.y
	buf[o + 8] = x.z; buf[o + 9] = y.z; buf[o + 10] = z.z; buf[o + 11] = a.z
	buf[o + 12] = col.r; buf[o + 13] = col.g; buf[o + 14] = col.b; buf[o + 15] = col.a
	buf[o + 16] = c0; buf[o + 17] = c1; buf[o + 18] = c2; buf[o + 19] = c3

func _fit(mm: MultiMesh, buf: PackedFloat32Array, n: int) -> PackedFloat32Array:
	if n > mm.instance_count:
		var cap := maxi(256, mm.instance_count)
		while cap < n:
			cap *= 2
		mm.instance_count = cap
		buf.resize(cap * STRIDE)
	return buf

func _write_shots() -> void:
	var i := 0
	for k in bolt_from.size():
		var head: Vector3 = bolt_from[k] + bolt_vel[k] * bolt_t[k]
		var dir: Vector3 = bolt_vel[k].normalized()
		var l := minf(bolt_len[k], bolt_vel[k].length() * bolt_t[k] + 0.01)
		var fade := 1.0 - clampf((bolt_t[k] - bolt_end[k] + 0.6) / 0.6, 0.0, 1.0) if bolt_hit[k] == null else 1.0
		var c: Color = bolt_col[k]
		c.a = fade
		_put(_sbuf, i, head - dir * l, dir * l, c, bolt_w[k], 2.0, 0.0, 0.0)
		i += 1
	for k in beam_a.size():
		var c: Color = beam_col[k]
		c.a = 1.0 - beam_t[k] / beam_dur[k]
		_put(_sbuf, i, beam_a[k], beam_b[k] - beam_a[k], c, beam_w[k], 2.0, 0.0, 0.0)
		i += 1
	for k in mis_pos.size():
		var v: Vector3 = mis_vel[k]
		var tail: float = mis_size[k] * 14.0
		_put(_sbuf, i, mis_pos[k] - v.normalized() * tail, v.normalized() * tail, mis_col[k], mis_size[k] * 0.6, 1.8, 0.0, 0.0)
		i += 1

func _draw_streaks(show_shots: bool) -> void:
	var i := count() if show_shots else 0
	var n := i + impacts.fragments.size()
	_sbuf = _fit(streaks, _sbuf, n)
	if show_shots:
		_write_shots()
	for f in impacts.fragments:
		var age: float = f.age / f.life
		var head: Vector3 = f.origin + f.velocity * f.age
		var tail: Vector3 = f.velocity * minf(f.age + 0.001, f.tail * (1.0 - 0.7 * age))
		var c: Color = f.tint
		c.a = 1.0 - smoothstep(0.24, 1.0, age)
		_put(_sbuf, i, head - tail, tail, c, f.width, 1.35, 1.0, age)
		i += 1
	streaks.visible_instance_count = n
	if n > 0:
		streaks.buffer = _sbuf

func _draw_glows(missiles: int) -> void:
	var n := glow_pos.size() + missiles
	_gbuf = _fit(glows, _gbuf, n)
	var i := 0
	for k in glow_pos.size():
		var t := glow_age[k] / glow_dur[k]
		var s := lerpf(glow_s0[k], glow_s1[k], 1.0 - pow(1.0 - t, 2.0))
		var c: Color = glow_col[k]
		var p := glow_pos[k] + glow_drift[k] * glow_age[k]
		_put(_gbuf, i, p, Vector3.RIGHT, c, s, glow_px[k], glow_kind[k], t)
		i += 1
	for k in missiles:
		_put(_gbuf, i, mis_pos[k], Vector3.RIGHT, mis_col[k], mis_size[k] * 3.0, 3.0, 0.0, 0.0)
		i += 1
	glows.visible_instance_count = n
	if n > 0:
		glows.buffer = _gbuf
