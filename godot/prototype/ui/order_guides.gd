extends RefCounted
# One frame of player orders. Use the ship's actual goal after formation
# spacing, altitude and arena limits. Never retain a waypoint after a stop.
const Groups := preload("res://ui/contact_groups.gd")
const Markers := preload("res://ui/marker_textures.gd")
const MOVE := Color("58f3bc")
const ATTACK := Color("ff715e")
const SELECT := Color("75dfff")
const INK := Color("07131ef5")
const MAX_ROUTES := 12
const MAX_RAYS := 6

static var _slot := Markers.slot(INK, MOVE)
var moves := []
var attacks := {}

func _init(selection: Array) -> void:
	for ship in selection:
		if not is_instance_valid(ship) or not ship.alive:
			continue
		if ship.order == "move":
			moves.append(ship)
		elif ship.order == "attack" and ship.ordered_target and ship._has_target():
			if not attacks.has(ship.target):
				attacks[ship.target] = []
			attacks[ship.target].append(ship)

static func radius(ship, cam: Camera3D, k: float) -> float:
	return maxf(14.0, 1.15 * ship.radius * k / maxf(0.1, cam.global_position.distance_to(ship.position)))

# Spread representative routes over the selection, including both flanks.
static func _sample(index: int, count: int, limit: int) -> bool:
	if count <= limit or index == 0:
		return true
	var span := float(count - 1)
	return floori(index * (limit - 1) / span) != floori((index - 1) * (limit - 1) / span)

func draw_routes(canvas: Control, cam: Camera3D, k: float, taken: Array) -> void:
	var screen := canvas.get_viewport_rect()
	var dense := moves.size() > MAX_ROUTES
	var destinations := PackedVector2Array()
	for i in moves.size():
		var ship = moves[i]
		if cam.is_position_behind(ship.goal):
			continue
		var point := cam.unproject_position(ship.goal)
		if _sample(i, moves.size(), MAX_ROUTES):
			_route(canvas, cam, k, ship, point, 8.0, true, dense)
		if screen.has_point(point):
			destinations.append(point)
	for point in destinations:
		var r := 3.0 if dense else 5.0
		if dense:
			canvas.draw_texture_rect(_slot, Rect2(point - Vector2(5, 5), Vector2(10, 10)), false)
		else:
			canvas.draw_circle(point, r + 1.5, INK)
			canvas.draw_arc(point, r, 0, TAU, 16, MOVE, 1.5, true)
			canvas.draw_circle(point, 1.5, MOVE)
		taken.append(Rect2(point - Vector2.ONE * r, Vector2.ONE * (2 * r)))
	for target in attacks:
		if cam.is_position_behind(target.position):
			continue
		var point := cam.unproject_position(target.position)
		var group: Array = attacks[target]
		# Keep a concentrated attack readable. The caption counts every attacker.
		var gap := radius(target, cam, k) + 8.0
		for i in group.size():
			if _sample(i, group.size(), MAX_RAYS):
				_route(canvas, cam, k, group[i], point, gap, false, group.size() > 3)

func _route(canvas: Control, cam: Camera3D, k: float, ship, point: Vector2, gap: float,
		moving: bool, dense: bool) -> void:
	if cam.is_position_behind(ship.position):
		return
	var start := cam.unproject_position(ship.position)
	var screen := canvas.get_viewport_rect()
	if not screen.has_point(start) and not screen.has_point(point):
		return
	var delta := point - start
	var inset := radius(ship, cam, k) + 2.0
	if delta.length() < inset + gap + 5.0:
		return
	var dir := delta.normalized()
	var a := start + dir * inset
	var b := point - dir * gap
	# A point close to the camera plane can project many screens away.
	# Bound the number of dashes even when one endpoint is outside the view.
	var span := screen.size.length() + 32.0
	if not screen.has_point(start):
		a = b + (a - b).limit_length(span)
	else:
		b = a + (b - a).limit_length(span)
	var tint := MOVE if moving else ATTACK
	var color := Color(tint, 0.48 if dense else 0.8)
	if moving:
		canvas.draw_dashed_line(a, b, color, 1.0 if dense else 1.5, 6.0)
	else:
		canvas.draw_line(a, b, color, 1.5, true)
	if a.distance_to(b) > 22.0:
		var tip := a.lerp(b, 0.7)
		var wing := dir.orthogonal() * 4.0
		var tail := tip - dir * 7.0
		canvas.draw_polyline(PackedVector2Array([tail+wing, tip, tail-wing]), tint, 2.0, true)

static func reticle(canvas: Control, p: Vector2, r: float) -> void:
	for i in 4:
		var angle := i * PI * 0.5
		var dir := Vector2.from_angle(angle)
		canvas.draw_arc(p, r, angle + 0.24, angle + PI * 0.5 - 0.24, 16, INK, 4.0, true)
		canvas.draw_arc(p, r, angle + 0.24, angle + PI * 0.5 - 0.24, 16, ATTACK, 2.0, true)
		canvas.draw_line(p + dir * (r-3), p + dir * (r+5), ATTACK, 2.0, true)

static func _caption(canvas: Control, bounds: Rect2, text: String, tint: Color, taken: Array, allow_inside := false) -> void:
	var font := canvas.get_theme_default_font()
	var w := ceilf(font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x) + 20.0
	var screen := canvas.get_viewport_rect().grow(-6)
	var box := Groups.label_rect(bounds, Vector2(w, 25), screen, taken)
	if not box.has_area() and allow_inside:
		# A full-height drag may have no free space outside the selection.
		box = Groups.label_rect(Rect2(bounds.get_center(), Vector2.ZERO), Vector2(w, 25), screen, taken)
	if not box.has_area():
		return
	taken.append(box)
	canvas.draw_rect(box, INK)
	canvas.draw_rect(box, tint.darkened(0.36), false, 1.0)
	canvas.draw_string(font, box.position + Vector2(10, 18), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, tint)

func draw_captions(canvas: Control, cam: Camera3D, k: float, taken: Array) -> void:
	var screen := canvas.get_viewport_rect()
	for target in attacks:
		if cam.is_position_behind(target.position):
			continue
		var p := cam.unproject_position(target.position)
		if screen.has_point(p):
			var bounds := Rect2(p, Vector2.ZERO).grow(radius(target, cam, k) + 5.0).grow_side(SIDE_BOTTOM, 10)
			_caption(canvas, bounds, "공격  %d척" % attacks[target].size(), ATTACK, taken)
	if moves.size() == 1:
		var ship = moves[0]
		if not cam.is_position_behind(ship.goal):
			var p := cam.unproject_position(ship.goal)
			if screen.has_point(p):
				var distance := roundi(ship.position.distance_to(ship.goal))
				_caption(canvas, Rect2(p, Vector2.ZERO).grow(6), "이동  %d m" % distance, MOVE, taken)

static func draw_selection(canvas: Control, rect: Rect2, count: int, add: bool, taken: Array) -> void:
	canvas.draw_rect(rect, Color(SELECT, 0.09))
	canvas.draw_rect(rect, Color(SELECT, 0.75), false, 1.0)
	var l := minf(15.0, minf(rect.size.x, rect.size.y) * 0.4)
	for x in [-1, 1]:
		for y in [-1, 1]:
			var p := rect.get_center() + rect.size * Vector2(x, y) * 0.5
			canvas.draw_polyline(PackedVector2Array([p-Vector2(x*l,0), p, p-Vector2(0,y*l)]), SELECT, 2.0)
	var text := ("추가 후  %d척" if add else "선택  %d척") % count
	_caption(canvas, rect, text, SELECT, taken, true)
