extends Node
# Example: aim a shipkit ship's turrets at a point. Firing is the game's job; this only turns the guns and says which
# ones point at the target inside their firing arc (sockets_on_target()).
#
# Use: add a Node under an imported ship (scene from a shipkit GLB, imported with the shipkit add-on), give it this
# script, then set `target` (a Node3D) or call aim_at(world_point), and fire from sockets_on_target(). Each turret's
# head turns about its own up axis (rotation.y) and its gun lifts about its own right axis (rotation.x), as README
# "포탑" describes; the socket under the gun follows, and its -basis.z is the firing direction. Belly turrets are the
# same nodes upside down, so the same maths works for them.
#
# Turrets are found by the head node's extras (socket, weapon); the gun is the child <head>_gun and the socket is the
# node named in extras.socket. The socket's extras.arc is the yaw range it can fire in without hitting its own ship:
# degrees about the ship's up axis, 0 = ship forward, +90 = ship left, measured from the yaw pivot.

## The ship. Empty: the parent of this node.
@export var ship: Node3D
## Aim at this node. Empty: aim at the point given to aim_at(), or rest.
@export var target: Node3D
## Head turn speed (degrees per second).
@export var yaw_speed := 90.0
## Gun lift speed (degrees per second).
@export var pitch_speed := 60.0
## Gun lift limits (degrees; + = away from the hull: up on top turrets, down on belly turrets).
@export var min_pitch := 0.0
@export var max_pitch := 75.0
## How close (degrees) a gun must point at the target for sockets_on_target().
@export var tolerance := 1.0
## Forward of the ship and of every turret node at rest, in their own frames: -Z with the add-on's default import
## option shipkit/forward, +Z with "+Z", +X with "+X (as exported)". Up is +Y in all three.
@export var forward := Vector3(0, 0, -1)

var turrets: Array[Dictionary] = []
var _point = null  # world point from aim_at(), when target is empty

func _ready() -> void:
	if ship == null:
		ship = get_parent() as Node3D
	_find(ship)

## Aims at a world point (used while target is empty). null: back to rest.
func aim_at(point) -> void:
	_point = point

## Sockets of the turrets that point at the target (within tolerance) inside their firing arc: fire from these.
func sockets_on_target() -> Array[Node3D]:
	var out: Array[Node3D] = []
	var p = _goal_point()
	if p == null:
		return out
	for t in turrets:
		if t.in_arc and _off_target(t, p) <= tolerance:
			out.append(t.socket)
	return out

## Degrees between a turret's firing line and the line from its socket to a world point.
func _off_target(t: Dictionary, p: Vector3) -> float:
	var s: Node3D = t.socket
	return rad_to_deg((s.global_basis * forward).angle_to(p - s.global_position))  # -basis.z with the default forward

func _process(delta: float) -> void:
	var p = _goal_point()
	for t in turrets:
		var goal := Vector2.ZERO  # (yaw, pitch) in degrees; rest
		t.in_arc = false
		if p != null and _in_arc(t, p):
			t.in_arc = true
			goal = _solve(t, p)
		# A limited mount must take the long way round if the shortcut crosses a stop.
		if t.stops != null:
			var limits: Vector2 = t.stops
			goal.x = wrapf(goal.x, limits.x - 0.001, limits.x + 359.999)
			if goal.x > limits.y + 0.001:
				t.in_arc = false
				goal = Vector2.ZERO
			else:
				goal.x = clampf(goal.x, limits.x, limits.y)
		t.yaw = _turn(t.yaw, goal.x, yaw_speed * delta, t.stops == null)
		t.pitch = _turn(t.pitch, goal.y, pitch_speed * delta, false)
		_apply(t)

func _goal_point():
	return target.global_position if target else _point

func _find(node: Node) -> void:
	var x = node.get_meta("extras") if node.has_meta("extras") else null
	if node is Node3D and x is Dictionary and x.has("socket") and x.has("weapon"):
		var gun := node.get_node_or_null(NodePath(node.name + "_gun")) as Node3D
		var socket := gun.find_child(x.socket, true, false) as Node3D if gun else null
		if socket:
			var sx = socket.get_meta("extras") if socket.has_meta("extras") else {}
			var flat: Array = sx.get("arc", [-180.0, 180.0])
			var arcs := []
			for i in range(0, flat.size() - 1, 2):
				arcs.append(Vector2(flat[i], flat[i + 1]))
			# Traverse uses ship yaw. The belly head's local yaw runs the other way.
			var stops = null
			if sx.has("traverse"):
				var span: Array = sx.traverse
				stops = Vector2(span[0], span[1]) if x.get("up", 1) > 0 else Vector2(-span[1], -span[0])
			turrets.append({head = node, gun = gun, socket = socket, weapon = x.weapon, arcs = arcs, stops = stops,
					head_rest = (node as Node3D).transform, gun_rest = gun.transform,
					yaw = 0.0, pitch = 0.0, in_arc = false})
	for c in node.get_children():
		_find(c)

# A moving muzzle would cross the arc boundary while aiming at a stationary target there.
func _in_arc(t: Dictionary, p: Vector3) -> bool:
	var frame := ((t.head as Node3D).get_parent() as Node3D).global_transform  # the ship mesh: arcs are in its frame
	var up := frame.basis.y.normalized()
	var fwd := (frame.basis * forward).normalized()
	var left := up.cross(fwd)
	var d := p - (t.head as Node3D).global_position
	var yaw := rad_to_deg(atan2(d.dot(left), d.dot(fwd)))
	for a: Vector2 in t.arcs:
		for w in [-360.0, 0.0, 360.0]:  # arcs that wrap past 180 are written past 180
			if yaw + w >= a.x - 0.001 and yaw + w <= a.y + 0.001:
				return true
	return false

# Head yaw and gun pitch (degrees, from rest) that put the socket's firing line through p.
func _solve(t: Dictionary, p: Vector3) -> Vector2:
	var head: Node3D = t.head
	var gun: Node3D = t.gun
	var socket: Node3D = t.socket
	var parent_inv := (head.get_parent() as Node3D).global_transform.affine_inverse()
	var h0: Transform3D = t.head_rest
	var c := _axes().transposed()  # local -> (right, up, back) coordinates
	# Yaw: in the head's rest frame the head turns about up and looks along forward; gun and socket sit on that axis.
	var l := h0.affine_inverse() * (parent_inv * p)
	var lc := c * l
	var yaw := atan2(-lc.x, -lc.z)
	# Pitch: in the gun's rest frame (head turned) the gun lifts about right. The socket is off the pitch axis (above
	# the turret), so lift until the point lies on the line through the turned socket along forward: y' = its height.
	var g := c * ((t.gun_rest as Transform3D).affine_inverse() * (Transform3D(Basis(Vector3.UP, yaw)).affine_inverse() * l))
	var sy := (c * socket.transform.origin).y
	var r := Vector2(g.y, g.z).length()
	var pitch := 0.0
	if r > absf(sy) + 1e-4:
		pitch = atan2(g.z, g.y) + acos(clampf(sy / r, -1.0, 1.0))
		pitch = wrapf(pitch, -PI, PI)
	return Vector2(rad_to_deg(yaw), clampf(rad_to_deg(pitch), min_pitch, max_pitch))

# Columns: right, up, back of the turret nodes at rest (right = forward x up).
func _axes() -> Basis:
	var f := forward.normalized()
	return Basis(f.cross(Vector3.UP), Vector3.UP, -f)

func _turn(now: float, goal: float, step: float, wraps: bool) -> float:
	if wraps:
		return wrapf(now + clampf(wrapf(goal - now, -180.0, 180.0), -step, step), -180.0, 180.0)
	return now + clampf(goal - now, -step, step)

func _apply(t: Dictionary) -> void:
	(t.head as Node3D).transform = (t.head_rest as Transform3D) * Transform3D(Basis(Vector3.UP, deg_to_rad(t.yaw)))
	(t.gun as Node3D).transform = (t.gun_rest as Transform3D) * Transform3D(Basis(_axes().x, deg_to_rad(t.pitch)))
