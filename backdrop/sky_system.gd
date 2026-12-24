extends Node3D
# One clock for the flight and benchmark backdrops. A paused clock still projects
# the scene from the current camera. All positions are relative to this node.
const BODY := preload("sky_body.gd")
const STAR_LIGHT := {3200: Color("ff9365"), 5700: Color("ffdf9f"), 9800: Color("a8d6ff")}
const REFLECTED := {
	"terran": Color("7abfff"), "ocean": Color("65d2ef"), "ice": Color("b4edff"),
	"gas": Color("ffc589"), "desert": Color("ffb875"), "lava": Color("ff7545"),
}
var elapsed := 0.0
var speed := 1.0
var paused := false
var moving := false
var star_direction: Vector3
var star_light: Color
var seeded := false
var system_seed := ""
var planet_orbits := true
var planets: Array[Dictionary] = []
var orbits: Array[Dictionary] = []
var _star: Node3D
var _blockers: Array[Node3D] = []

func _vector(v: Array) -> Vector3:
	return Vector3(v[0], v[1], v[2])

func _place(spec: Dictionary) -> Vector3:
	return _vector(spec.direction).normalized() * float(spec.distance_m)

func _create(spec: Dictionary, at: Vector3):
	var b := BODY.new()
	b.name = spec.get("id", spec.kind)
	b.spec = spec
	var asset: String = spec.kind if spec.kind in ["star", "gas", "moon"] else "terran"
	b.sprites = "res://backdrop/bodies/%s.json" % asset
	b.radius_m = spec.radius_m
	b.position = at
	if spec.kind == "star":
		b.glow_color = star_light.lerp(Color.WHITE, 0.35)
	else:
		b.sun_direction = (_star.position - at).normalized()
		if seeded:
			b.light_tint = star_light.lerp(Color.WHITE, 0.68)
		_blockers.append(b)
	add_child(b)
	b.set_process(false)
	moving = moving or b.has_surface()
	return b

func configure(layout: Dictionary, light: Color) -> void:
	process_priority = 1
	star_direction = _vector(layout.star.direction).normalized()
	seeded = layout.seed != null
	system_seed = str(layout.seed) if seeded else ""
	star_light = STAR_LIGHT[int(layout.star.temperature_k)] if seeded else light
	_star = _create(layout.star, _place(layout.star))
	for spec in layout.planets:
		var planet = _create(spec, _place(spec))
		var light_dir: Vector3 = (_star.position - planet.position).normalized()
		var family := [planet]
		var path := {"turn":Basis.IDENTITY}
		if planet.has_surface() and spec.has("orbit"):
			var axis := _vector(spec.orbit.axis).normalized()
			var radial: Vector3 = planet.position - _star.position
			path = {"body":planet, "start":planet.position, "radial":radial,
					"axis":axis, "tangent":axis.cross(radial), "period":float(spec.orbit.period_s),
					"turn":Basis.IDENTITY}
			planets.append(path)
		for i in spec.moons.size():
			var m: Dictionary = spec.moons[i]
			var axis: Vector3
			var offset: Vector3
			if m.has("offset_m"):
				# The original opening frame fixes the first moon's position.
				offset = _vector(m.offset_m)
				axis = offset.cross(light_dir).normalized()
			else:
				axis = Vector3.UP.slide(light_dir).normalized().rotated(light_dir, deg_to_rad(m.inclination_deg))
				offset = light_dir.rotated(axis, deg_to_rad(m.phase_deg)) * float(m.orbit_m)
			var moon = _create(m, planet.position + offset)
			moon.moon_host_kind = spec.kind
			moon.moon_number = i + 1
			if planet.has_surface() and moon.has_surface():
				family.append(moon)
				orbits.append({"planet":planet, "path":path, "moon":moon, "axis":axis,
						"offset":offset, "period":float(m.period_s)})
		if family.size() > 1:
			for member in family:
				member.blockers = family.duplicate()
				member.blockers.erase(member)
	seek(0.0)

func _process(delta: float) -> void:
	advance(delta)
	project()

func advance(delta: float) -> void:
	if not paused and speed != 0.0:
		sample_time(elapsed + delta * speed)

func seek(seconds: float) -> void:
	sample_time(seconds)
	project()

# A tracking camera needs the new positions before projecting the bodies.
func sample_time(seconds: float) -> void:
	elapsed = seconds
	for path in planets:
		var angle := TAU*fposmod(elapsed/path.period,1.0) if planet_orbits else 0.0
		# Start-relative displacement avoids losing precision near the fleet.
		path.body.position = path.start + path.radial*(cos(angle)-1.0) + path.tangent*sin(angle)
		path.turn = Basis(path.axis,angle)
	# Transport the moon's orbital frame with the sun direction so that the
	# specified phases still give eclipses. Surface and ring axes stay inertial.
	for orbit in orbits:
		var angle := TAU * fposmod(elapsed / orbit.period, 1.0)
		var offset: Vector3 = orbit.offset
		orbit.moon.position = orbit.planet.position + orbit.path.turn * offset.rotated(orbit.axis, angle)
	for b in get_children():
		if b != _star and b.has_surface():
			b.set_lighting(_star)
		b.sample_time(elapsed)

func project() -> void:
	for b in get_children():
		b.project()

# Only the test pilot uses the approach assist. Keep the tangential component
# free so a ship grazing a planet can skim along the surface and turn away.
func flight_position(start: Vector3, goal: Vector3, length_m: float, dt: float) -> Vector3:
	for b in get_children():
		var limit := float(b.radius_m) + maxf(32.0, maxf(1.4 * length_m, b.radius_m * 0.02))
		var offset: Vector3 = start - b.global_position
		var distance := offset.length()
		var normal := offset / distance if distance > 0.0 else Vector3.UP
		var along := (goal - start).dot(normal)
		# An exponential approach also handles an orbiting moon catching a stationary ship.
		var room := distance - limit
		var minimum := -room * (1.0 - exp(-dt * 1.25)) if room > 0.0 else -room
		if along < minimum:
			goal += normal * (minimum - along)
	return goal

# Shorten the chase arm at the first intersected limb, even when both ends
# of the arm are outside. Leave the user's requested zoom distance intact.
func camera_position(focus: Vector3, eye: Vector3) -> Vector3:
	var arm := eye - focus
	var reach := arm.length()
	if reach < 0.001:
		return eye
	var ray := arm / reach
	for b in get_children():
		var r := float(b.radius_m) * 1.002 + 6.0
		var to_center: Vector3 = b.global_position - focus
		var along := ray.dot(to_center)
		if along <= 0.0 or along > reach + r:
			continue
		var sq := r*r - (to_center - ray*along).length_squared()
		if sq > 0.0 and to_center.length_squared() > r*r:
			reach = minf(reach, along - sqrt(sq))
	return focus + ray * reach

# From the pilot's position the star is a finite disc. Use the cross-section
# of its cone at each intervening body to give a continuous penumbra.
func sunlight_at(point: Vector3) -> float:
	var to_star := _star.global_position - point
	var distance := to_star.length()
	if distance < 0.001:
		return 1.0
	var ray := to_star / distance
	var light := 1.0
	for b in _blockers:
		var offset := b.global_position - point
		var along := offset.dot(ray)
		if along <= 0.0 or along >= distance:
			continue
		var separation := (offset - along*ray).length()
		var penumbra := maxf(0.01, _star.radius_m * along / distance)
		light = minf(light, smoothstep(b.radius_m - penumbra, b.radius_m + penumbra, separation))
	return light

func light_ship(point: Vector3, sun: DirectionalLight3D, fill: DirectionalLight3D, energy: float) -> void:
	var dir := (_star.global_position - point).normalized()
	sun.basis = Basis.looking_at(-dir, Vector3.RIGHT if absf(dir.y) > 0.99 else Vector3.UP)
	sun.light_energy = energy * sunlight_at(point)
	# Combine reflected light into the existing fill. Crossing between a moon
	# and its planet must not switch the light direction in a single frame.
	var total := 0.0
	var incoming := Vector3.ZERO
	var tint := Color.BLACK
	for b in _blockers:
		var offset := b.global_position - point
		var size := minf(1.0, float(b.radius_m) / maxf(offset.length(), 1.0))
		if size < 0.16:
			continue
		var normal := offset.normalized()
		var to_sun := (_star.global_position - b.global_position).normalized()
		var angle := acos(clampf(-normal.dot(to_sun), -1.0, 1.0))
		var phase := (sin(angle) + (PI-angle)*cos(angle)) / PI
		var area := 1.0 - sqrt(1.0-size*size)
		var strength := smoothstep(0.16, 0.25, size) * (area*0.59*phase + 0.044*size*size)
		# Bias toward the illuminated limb of a crescent.
		var centre := (normal + to_sun.slide(normal)*size*0.35).normalized()
		incoming += centre * strength
		tint += REFLECTED.get(b.spec.kind,Color("c1c7da")) * strength
		total += strength
	fill.light_energy = incoming.length()
	fill.visible = fill.light_energy > 0.001
	if fill.visible:
		var toward := incoming.normalized()
		fill.basis = Basis.looking_at(-toward, Vector3.RIGHT if absf(toward.y) > 0.99 else Vector3.UP)
		fill.light_color = Color(tint/total, 1.0)

func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED and is_inside_tree():
		for b in get_children():
			var pick := b.get_node_or_null("Pick") as Area3D
			if pick:
				pick.collision_layer = 1 if is_visible_in_tree() else 0
