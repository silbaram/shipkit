extends SceneTree
# Run after import. Optional pack paths follow --, as for check_paint.gd.
const Aim = preload("res://turret_aim.gd")
const STEP := 0.05
const EPS := 0.001
var ships := 0
var turrets := 0
var limited := 0
var aimed := 0
var errors := 0

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var folders := OS.get_cmdline_user_args()
	if folders.is_empty():
		folders.append("res://ships/game")
	for folder in folders:
		var manifest := folder.path_join("fleet.json")
		var rows = JSON.parse_string(FileAccess.get_file_as_string(manifest))
		if not rows is Array or rows.is_empty():
			_fail(manifest + " missing or empty")
			continue
		for row in rows:
			_check_ship(folder.path_join(row.file), row.weapons)
	print("Shipkit aim: %d ships, %d turrets (%d limited), %d in arc, %d errors" %
			[ships, turrets, limited, aimed, errors])
	quit(1 if errors else 0)

func _fail(message: String) -> void:
	push_error(message)
	errors += 1

func _check_ship(path: String, weapons: Array) -> void:
	var packed := load(path) as PackedScene
	if packed == null:
		_fail(path + " failed to load")
		return
	ships += 1
	var ship := packed.instantiate()
	root.add_child(ship)
	var aim := Aim.new()
	ship.add_child(aim)
	aim.set_process(false)
	var expected := {}
	for w in weapons:
		if w.has("turret"):
			expected[w.socket] = w
	for t in aim.turrets:
		var key := str(t.socket.name)
		if not expected.has(key):
			_fail(path + " unexpected turret " + key)
			continue
		_check_mount(path + " " + key, aim, t, expected[key])
		expected.erase(key)
	if not expected.is_empty():
		_fail(path + " missing turrets " + str(expected.keys()))
	ship.free()

func _in_arc(weapon: Dictionary, yaw: float) -> bool:
	for span in weapon.arc:
		for offset in [-360, 0, 360]:
			if yaw + offset >= span[0] and yaw + offset <= span[1]:
				return true
	return false

func _check_mount(label: String, aim: Aim, t: Dictionary, w: Dictionary) -> void:
	turrets += 1
	var limits = null
	if w.has("traverse"):
		limited += 1
		limits = Vector2(w.traverse[0], w.traverse[1])
		if w.up < 0:
			limits = Vector2(-limits.y, -limits.x)
	if t.stops != limits:
		_fail(label + " wrong traverse")
		return
	var parent: Node3D = t.head.get_parent()
	var rest: Transform3D = parent.global_transform * t.head_rest
	# Aim in the local frame. The manifest uses ship yaw, reversed on belly mounts.
	var angles := [105.0, -105.0, 35.0, -35.0, 0.0, 155.0, -155.0]
	if limits != null:
		angles.append_array([limits.x, limits.y])
	# Exercise even narrow firing sectors missed by the common bearings.
	for span in w.arc:
		var middle: float = (span[0] + span[1]) * 0.5 * w.up
		if middle not in angles:
			angles.append(middle)
	var hits := 0
	for angle in angles:
		var turn := Basis(Vector3.UP, deg_to_rad(angle))
		var ray := rest.basis * turn * Basis(Vector3.RIGHT, deg_to_rad(35.0)) * Vector3.FORWARD
		aim.aim_at(rest.origin + ray * 1500)
		for i in 85:
			var prev: float = t.yaw
			aim._process(STEP)
			var jumped := absf(t.yaw - prev) > aim.yaw_speed * STEP + EPS
			if limits != null and (t.yaw < limits.x - EPS or t.yaw > limits.y + EPS or jumped):
				_fail(label + " crossed stop at " + str(angle))
				return
		var expected := _in_arc(w, angle * w.up)
		if t.in_arc != expected or (t.socket in aim.sockets_on_target()) != expected:
			_fail(label + " aim mismatch at " + str(angle))
		if expected:
			hits += 1
			aimed += 1
	if not hits:
		_fail(label + " no bearing tested inside arc")
	aim.aim_at(null)
	aim._process(5.0)
	if absf(t.yaw) + absf(t.pitch) > EPS or not aim.sockets_on_target().is_empty():
		_fail(label + " failed to return to rest")
