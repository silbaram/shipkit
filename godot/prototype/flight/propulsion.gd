extends MultiMeshInstance3D
# One shared, depth-tested batch for the whole battle. Each instance is a
# nozzle glow, a tapered jet, or one segment of the recent flight path.
const Wake := preload("res://flight/engine_wake.gd")
const GLOW := 0.0
const JET := 1.0
const TRAIL := 2.0
const CAPACITY := 2048
const JET_SPAN := 22.0
const TRAIL_SPAN := 40.0
# Maximum lengths measured from the nozzle, in hull lengths.
const JET_LIMIT := 0.24
const CRUISE_LIMIT := 0.55
const BOOST_LIMIT := 0.80
const TURN_LIMIT := 1.10
var used := 0

func _init() -> void:
	name = "Propulsion"
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = QuadMesh.new()
	mm.instance_count = CAPACITY
	mm.visible_instance_count = 0
	multimesh = mm
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://flight/propulsion.gdshader")
	material_override = mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3.ONE * -1e6, Vector3.ONE * 2e6)

func _put(point: Vector3, axis: Vector3, span: float, width: float, tint: Color, data: Color) -> void:
	if used >= CAPACITY or span < 0.0001:
		return
	var up := Vector3.RIGHT if absf(axis.y) > 0.95 else Vector3.UP
	var frame := Basis.looking_at(axis, up).scaled_local(Vector3(width, width, span))
	multimesh.set_instance_transform(used, Transform3D(frame, point))
	multimesh.set_instance_color(used, tint)
	multimesh.set_instance_custom_data(used, data)
	used += 1

func draw(ships: Array, cam: Camera3D, enabled: bool) -> void:
	used = 0
	var eye := cam.global_position
	var view := cam.global_transform.affine_inverse()
	var focal := 0.5 * cam.get_viewport().get_visible_rect().size.y / tan(deg_to_rad(cam.fov) * 0.5)
	for side in ships:
		for ship in side:
			var wake: Wake = ship.wake
			if not wake or wake.power <= 0.0:
				continue
			if not enabled or not wake.lights.lights_on or not ship.is_visible_in_tree():
				wake.reset()
				continue
			var pose: Transform3D = ship.global_transform
			var span: float = ship.length * focal / maxf(0.1, eye.distance_to(pose.origin))
			if span <= JET_SPAN or cam.is_position_behind(pose.origin):
				wake.clear_path()
				continue
			var tint: Color = wake.lights.engine_tint
			var strength := wake.power * smoothstep(JET_SPAN, 56.0, span)
			for i in wake.offsets.size():
				var origin := pose * wake.offsets[i]
				var axis := pose.basis * wake.axes[i]
				var width := wake.widths[i]
				var reach := minf(width * (0.85 + 1.5 * wake.power), ship.length * JET_LIMIT)
				_put(origin, axis, reach, width, tint, Color(JET, strength, wake.boost, 0))
				_put(origin, axis, width, width * 2.3, tint, Color(GLOW, strength, 0, 0))
			if span <= TRAIL_SPAN:
				wake.clear_path()
			elif not wake.poses.is_empty():
				# Retract the tail towards its own nozzle during braking. The
				# small jet stays visible until the ship actually stops.
				var sustain := 1.0 - smoothstep(0.0, 1.0, wake.brake)
				var trail := strength * sustain * smoothstep(TRAIL_SPAN, 85.0, span) * smoothstep(0.26, 0.8, wake.fraction)
				# Fade ribbons when looking directly along their length.
				var facing := absf(pose.basis.z.dot(eye.direction_to(pose.origin)))
				tint.a = trail * (1.0 - smoothstep(0.83, 0.999, facing))
				if tint.a < 0.001:
					continue
				# Keep straight flight compact, leaving a little more of a turn visible.
				var bend := pose.basis.z.distance_to(wake.poses[-1].basis.z)
				var straight := lerpf(CRUISE_LIMIT, BOOST_LIMIT, wake.boost)
				var limit: float = ship.length * sustain * lerpf(straight, TURN_LIMIT, smoothstep(0.05, 0.5, bend))
				for i in wake.tracers:
					_trail(wake, pose, i, tint, view, limit)
	multimesh.visible_instance_count = used

func _trail(wake: Wake, pose: Transform3D, i: int, tint: Color, view: Transform3D, limit: float) -> void:
	var p := pose * wake.offsets[i]
	var width := wake.widths[i]
	var distance := 0.0
	var t := 0.0
	var edge := 0.0
	for j in wake.poses.size():
		var end := wake.poses[j] * wake.offsets[i]
		var delta := end - p
		var length := delta.length()
		if length < 0.001:
			continue
		# Fade by distance as well as time. Clip the last segment between samples
		# so fast fighters don't gain a whole extra segment from one tick to the next.
		var span := minf(length, limit - distance)
		distance += span
		var age := (j + wake.elapsed / Wake.SAMPLE_PERIOD) / Wake.SAMPLES
		var next := maxf(age, distance / limit)
		# Adjacent quads must use exactly the same cross section at the joint.
		# Store both view-space angles so turns don't open a wedge in the ribbon.
		if t == 0.0:
			edge = _angle(view, p, delta)
		var after := wake.poses[j+1] * wake.offsets[i] if j+1 < wake.poses.size() else end
		var other := _angle(view, end, after - p)
		_put(p, delta / length, span, width, tint, Color(TRAIL + t, next, edge, other))
		if distance >= limit:
			break
		edge = other
		p = end
		t = next

func _angle(view: Transform3D, point: Vector3, tangent: Vector3) -> float:
	var cross := (view.basis * tangent).cross(-(view * point))
	return atan2(cross.y, cross.x)
