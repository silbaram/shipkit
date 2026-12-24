extends RefCounted
# Battle camera only. References here never become ship orders or AI targets.
var touring := false
var subjects: Array = []
var opponent = null
var _rig: Node3D
var _last_distance := 0.0

func _init(rig: Node3D) -> void:
	_rig = rig
	_rig.manual_motion.connect(_manual_motion)

func release() -> void:
	if touring or not subjects.is_empty():
		_rig.hold_view()
	touring = false
	subjects.clear()
	opponent = null
	_last_distance = 0.0

func tour() -> void:
	release()
	_rig.hold_view()
	touring = true

func _manual_motion(pan: bool) -> void:
	# Allow orbit and zoom around a locked subject. A pan always takes over.
	if pan or touring:
		release()

func highlighted(ship) -> bool:
	return opponent != null and (ship == opponent or ship == subjects[0])

func follow(ships: Array) -> void:
	release()
	subjects = ships.duplicate()

func engage(selection: Array, fleets: Array) -> void:
	# Prefer a real firing pair. Before first contact, frame the nearest
	# approaching pair. Only search both fleets when the user requests it.
	var candidates: Array = selection if not selection.is_empty() else fleets[0] + fleets[1]
	var lead = null
	var other = null
	var best := INF
	for sh in candidates:
		if not sh.armed() or not sh._has_target():
			continue
		var distance: float = sh.position.distance_to(sh.target.position)
		if distance < best and (distance <= sh.reach or not selection.is_empty()):
			best = distance
			lead = sh
			other = sh.target
	if lead == null:
		for sh in (selection if not selection.is_empty() else fleets[0]):
			if not sh.armed() and selection.is_empty():
				continue
			for enemy in fleets[1 - sh.side]:
				if not enemy.armed():
					continue
				var distance: float = sh.position.distance_squared_to(enemy.position)
				if distance < best:
					best = distance
					lead = sh
					other = enemy
	if lead != null:
		follow([lead])
		opponent = other

func selection_changed(selection: Array, fleets: Array) -> void:
	if subjects.is_empty():
		return
	if opponent != null and not selection.is_empty():
		engage(selection, fleets)
	else:
		follow(selection)

func lost(ship) -> void:
	if ship == opponent:
		# Stay with the surviving ship instead of jumping to a different fight.
		opponent = null
		_last_distance = 0.0
	elif subjects.has(ship):
		if subjects.size() == 1:
			release()
		else:
			subjects.erase(ship)
			_last_distance = 0.0

func update(left_margin: float) -> void:
	if subjects.is_empty():
		return
	if opponent != null:
		var lead = subjects[0]
		if lead.armed() and lead._has_target() and lead.target != opponent:
			opponent = lead.target
			_last_distance = 0.0
	var group := subjects if opponent == null else [subjects[0], opponent]
	var center: Vector3 = group[0].position
	var distance: float = group[0].length * 2.8
	if group.size() > 1:
		var bounds := AABB(center, Vector3.ZERO)
		for ship in group:
			bounds = bounds.expand(ship.position)
		center = bounds.get_center()
		distance = _fit(group, center, left_margin)
	distance = clampf(distance, _rig.min_dist, _rig.max_dist)
	_rig.track(center, distance, _last_distance)
	_last_distance = distance

func _fit(group: Array, center: Vector3, left_margin: float) -> float:
	# Project onto the current orbit axes. Allow headroom for the scoreboard
	# and leave horizontal space for the inspector at the left.
	var cam: Camera3D = _rig.cam
	var viewport := cam.get_viewport().get_visible_rect().size
	var aspect := maxf(0.1, viewport.x / maxf(1.0, viewport.y))
	var left := clampf(1.0 - 2.0 * left_margin / maxf(1.0, viewport.x), 0.25, 0.78)
	var tangent := tan(deg_to_rad(cam.fov) * 0.5)
	var view := Basis.from_euler(Vector3(-deg_to_rad(_rig.pitch), deg_to_rad(_rig.yaw), 0)).transposed()
	var distance := 0.0
	for ship in group:
		var p: Vector3 = view * (ship.position - center)
		var radius := maxf(ship.length * 0.6, ship.radius * 1.15)
		var horizontal := maxf((radius - p.x) / left, (radius + p.x) / 0.78) / (tangent * aspect)
		var vertical := (absf(p.y) + radius) / (tangent * 0.66)
		distance = maxf(distance, p.z + maxf(horizontal, vertical))
	return distance
