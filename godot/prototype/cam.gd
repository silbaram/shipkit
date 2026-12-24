extends Node3D
# Strategy camera: looks down at a focus point from a yaw, a pitch and a distance.
#   W A S D / arrows  pan (faster when far out; keys read by place: a Korean input mode doesn't stop them)       Q E  turn         mouse wheel  zoom
#   middle mouse drag turn and tilt                    edge of the window pans too (mouse in the outer 8 px)
# main.gd moves the focus (F: to the selection) and runs the camera in auto mode (auto = true: it leaves input alone).
# Test flight: chase = the flown ship; the camera stays behind it (its heading + yaw_off), the keys fly the ship, so
# only the wheel (zoom) and the middle drag (look round: yaw_off, pitch) move the camera.

signal manual_motion(pan: bool)

@export var focus := Vector3.ZERO
@export var yaw := 0.0                 # degrees; 0 looks along -Z
@export var pitch := 45.0              # degrees down from level
@export var dist := 900.0
@export var min_dist := 30.0
@export var max_dist := 4000.0
var auto := false
var chase = null                       # a ship (position, yaw in radians) to follow from behind, or null
var yaw_off := 0.0                     # chase: degrees round from straight behind
var shake := 0.0                       # chase: camera shake (kick() on each shot of the flown ship), dies away
var cam: Camera3D
var backdrop
var watching: Node3D
var _want_dist := 900.0
var _want_focus := Vector3.ZERO
var _approach := 1.0
var _duration := 0.0
var _drag := false
var _edge_pan := false

func _ready() -> void:
	cam = Camera3D.new()
	cam.fov = 60.0
	cam.near = 0.5
	cam.far = 20000.0
	add_child(cam)
	cam.current = true
	_want_dist = dist
	_want_focus = focus
	_place()

func look(at: Vector3, d := -1.0) -> void:
	_want_focus = at
	if d > 0.0:
		_want_dist = clampf(d, min_dist, max_dist)

func snap() -> void:
	_approach = 1.0
	focus = _want_focus
	dist = _want_dist
	_place()

func hold_view() -> void:
	_approach = 1.0
	_want_focus = focus
	_want_dist = dist
	_edge_pan = false

func track(at: Vector3, framing: float, previous: float) -> void:
	# Move with the actual ship even at high simulation speeds. Ease the
	# initial approach and preserve the user's relative zoom on later frames.
	if previous > 0.0:
		focus += at - _want_focus
		look(at, framing * (_want_dist / previous))
	else:
		_edge_pan = false
		look(at, framing)
		_approach = 0.0
		_duration = minf(0.85, 0.32 + 0.11 * absf(log(_want_dist / dist)))

func _approach_subject(delta: float) -> void:
	# Use the fraction of the remaining curve so moving subjects and wheel
	# input can change the destination without restarting the transition.
	var previous := smoothstep(0.0, 1.0, _approach)
	_approach = minf(1.0, _approach + delta / _duration)
	if _approach >= 1.0 or previous >= 1.0:
		snap()
		return
	var weight := (smoothstep(0.0, 1.0, _approach) - previous) / (1.0 - previous)
	# Equal ratios look like equal zoom steps. When pulling back, delay
	# panning until there is room in frame. When closing in, keep the
	# subject's screen offset shrinking even as magnification increases.
	var old := dist
	dist *= pow(_want_dist / old, weight)
	if _want_dist < old:
		weight = 1.0 - (1.0 - weight) * dist / old
	elif _want_dist > old + 0.001:
		weight = (dist - old) / (_want_dist - old)
	focus = focus.lerp(_want_focus, weight)
	_place()

func _unhandled_input(e: InputEvent) -> void:
	if auto:
		return
	if e is InputEventKey and e.pressed and not e.echo and not e.ctrl_pressed:
		var key: Key = e.physical_keycode if e.physical_keycode != KEY_NONE else e.keycode
		if key in [KEY_W, KEY_A, KEY_S, KEY_D, KEY_UP, KEY_LEFT, KEY_DOWN, KEY_RIGHT]:
			manual_motion.emit(true)
		elif key in [KEY_Q, KEY_E]:
			manual_motion.emit(false)
	elif e is InputEventMouseButton:
		var b := e as InputEventMouseButton
		if b.pressed and b.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			manual_motion.emit(false)
		if b.pressed and b.button_index == MOUSE_BUTTON_WHEEL_UP:
			_want_dist = clampf(_want_dist / 1.18, min_dist, max_dist)
		elif b.pressed and b.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_want_dist = clampf(_want_dist * 1.18, min_dist, max_dist)
		elif b.button_index == MOUSE_BUTTON_MIDDLE:
			_drag = b.pressed
	elif e is InputEventMouseMotion and _drag:
		manual_motion.emit(false)
		var m := e as InputEventMouseMotion
		if chase != null:
			if watching:
				watching = null
				yaw_off = yaw - rad_to_deg(chase.yaw)
			yaw_off -= m.relative.x * 0.3
		else:
			yaw -= m.relative.x * 0.3
		pitch = clampf(pitch + m.relative.y * 0.2, 8.0, 88.0)
	elif e is InputEventMouseMotion:
		_edge_pan = true
	elif e is InputEventMagnifyGesture:
		manual_motion.emit(false)
		_want_dist = clampf(_want_dist / (e as InputEventMagnifyGesture).factor, min_dist, max_dist)

func _process(delta: float) -> void:
	var k := 1.0 - exp(-8.0 * delta)
	if chase != null and is_instance_valid(chase):
		dist = lerpf(dist, _want_dist, k)
		var want := deg_to_rad(yaw_off) + float(chase.yaw)
		if watching and watching.is_visible_in_tree():
			var dir := (watching.global_position - (chase as Node3D).global_position).normalized()
			want = atan2(-dir.x, -dir.z)
			# Frame the body above the ship without changing the pilot's heading.
			var elevation := rad_to_deg(asin(clampf(dir.y,-1.0,1.0)))
			pitch = lerpf(pitch, clampf(14.0 - elevation, -80.0, 88.0), k)
		yaw = rad_to_deg(lerp_angle(deg_to_rad(yaw), want, 1.0 - exp(-4.0 * delta)))
		focus = (chase as Node3D).position + Vector3.UP * float(chase.radius) * 0.35   # no lag: fighters are fast
		_want_focus = focus
		_place()
		if shake > 0.0:
			shake = move_toward(shake, 0.0, delta * 5.0)
			var j := Vector3(randf() - 0.5, randf() - 0.5, 0.0) * shake * dist * 0.01
			global_position += global_basis * j
		return
	if not auto:
		var move := Vector2.ZERO
		if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP): move.y -= 1
		if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN): move.y += 1
		if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT): move.x -= 1
		if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT): move.x += 1
		var vp := get_viewport()
		var mp := vp.get_mouse_position()
		var vs := vp.get_visible_rect().size
		if _edge_pan and DisplayServer.window_is_focused() and Rect2(Vector2.ZERO, vs).has_point(mp) and not _drag:
			if mp.x < 8: move.x -= 1
			if mp.x > vs.x - 8: move.x += 1
			if mp.y < 8: move.y -= 1
			if mp.y > vs.y - 8: move.y += 1
		if Input.is_physical_key_pressed(KEY_Q): yaw += 70.0 * delta
		if Input.is_physical_key_pressed(KEY_E): yaw -= 70.0 * delta
		if move != Vector2.ZERO and not Input.is_physical_key_pressed(KEY_CTRL):
			manual_motion.emit(true)
			_edge_pan = true
			var r := move.normalized().rotated(-deg_to_rad(yaw)) * dist * 0.9 * delta
			_want_focus += Vector3(r.x, 0, r.y)
	if _approach < 1.0:
		_approach_subject(delta)
		return
	dist = lerpf(dist, _want_dist, k)
	focus = focus.lerp(_want_focus, k)
	_place()

func _place() -> void:
	var b := Basis.from_euler(Vector3(-deg_to_rad(pitch), deg_to_rad(yaw), 0.0))
	var eye := focus + b.z * dist
	if chase and backdrop and backdrop.visible and backdrop.moving:
		eye = backdrop.camera_position(focus, eye)
	global_transform = Transform3D(b, eye)
	if cam:
		cam.transform = Transform3D.IDENTITY
		cam.near = clampf(eye.distance_to(focus) * 0.004, 0.1, 4.0)

## A shot's jolt: shake that dies away in a few tenths of a second (test flight; visual only)
func kick(amount: float) -> void:
	shake = minf(shake + amount, 2.0)

## The point on the horizontal plane at height y under a screen point (null if the ray runs away from it).
func ground(screen: Vector2, y := 0.0):
	var o := cam.project_ray_origin(screen)
	var d := cam.project_ray_normal(screen)
	return Plane(Vector3.UP, y).intersects_ray(o, d)
