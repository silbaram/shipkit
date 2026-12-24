extends RefCounted
# Fixed-step history in world space. A single pose describes every rigid nozzle.
# Only the visuals read this state; steering, weapons and ship RNG never do.
const SAMPLE_PERIOD := 1.0 / 30.0
const SAMPLES := 12
const BRAKE_RESPONSE := 0.10  # Simulation seconds to dim or relight under full braking.

var lights: Node3D
var offsets := PackedVector3Array()
var axes := PackedVector3Array()
var widths := PackedFloat32Array()
var tracers := PackedInt32Array()
var poses: Array[Transform3D] = []
var elapsed := 0.0
var power := 0.0
var boost := 0.0
var brake := 0.0
var fraction := 0.0
var _last_speed := 0.0

func _init(ship, lamps: Node3D) -> void:
	lights = lamps
	_last_speed = maxf(0.0, ship.speed)
	var inverse: Transform3D = ship.global_transform.affine_inverse()
	for socket in ship.mesh.find_children("socket_engine_*", "Node3D", true, false):
		var local: Transform3D = inverse * socket.global_transform
		offsets.append(local.origin)
		axes.append(-local.basis.z.normalized())
	if offsets.is_empty():
		return
	# The GLB provides centres and axes, not diameters. Limit the width by
	# the spacing between adjacent nozzles so close banks don't merge.
	var left := 0
	var right := 0
	for i in offsets.size():
		var width: float = ship.length * 0.096
		for j in offsets.size():
			if i != j:
				width = minf(width, offsets[i].distance_to(offsets[j]) * 0.76)
		widths.append(maxf(0.06, width))
		if offsets[i].x < offsets[left].x:
			left = i
		if offsets[i].x > offsets[right].x:
			right = i
	tracers.append(left)
	if right != left and offsets[right].x - offsets[left].x > widths[left] * 0.8:
		tracers.append(right)

func clear_path() -> void:
	poses.clear()
	elapsed = 0.0

func reset() -> void:
	clear_path()
	power = 0.0
	boost = 0.0
	brake = 0.0
	fraction = 0.0

func sample(ship, dt: float) -> void:
	# Flight assistance can cap actual travel below the throttle. Battle
	# spacing pushes are external motion and should not ignite the engines.
	var speed: float = -ship.basis.z.dot(ship.flight_velocity) if ship.piloted else ship.speed
	var accel := (speed - _last_speed) / maxf(0.0001, dt * ship.stats.accel)
	_last_speed = maxf(0.0, speed)
	if speed <= 0.01 or offsets.is_empty() or not lights.lights_on or not ship.game.lights:
		reset()
		return
	fraction = clampf(speed / ship.stats.speed, 0.0, 1.0)
	boost = lerpf(boost, clampf(accel, 0.0, 1.0), 1.0 - exp(-dt * 11.0))
	# A throttle change switches the sign of acceleration in a single tick.
	# Give the plume a short response in both directions, even when the
	# pilot taps the brake and immediately returns to full thrust.
	brake = move_toward(brake, clampf(-accel, 0.0, 1.0), dt / BRAKE_RESPONSE)
	power = smoothstep(0.0, 0.18, fraction) * (0.16 + 0.54 * fraction + 0.46 * boost) * (1.0 - 0.78 * brake)
	# Short, slow motion only needs the jet. Never bridge a teleport or an
	# old high-speed turn after braking, reversing or changing ships.
	if fraction < 0.26 or brake >= 0.99:
		clear_path()
		return
	var pose: Transform3D = ship.global_transform
	if not poses.is_empty() and pose.origin.distance_to(poses[0].origin) > ship.stats.speed * (SAMPLE_PERIOD + dt) * 1.5:
		clear_path()
	elapsed += dt
	if elapsed >= SAMPLE_PERIOD:
		elapsed = fmod(elapsed, SAMPLE_PERIOD)
		poses.push_front(pose)
		if poses.size() > SAMPLES:
			poses.pop_back()
