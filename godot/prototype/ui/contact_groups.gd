extends RefCounted
# A contact is a visible, small ship with its projected centre and selection state.
# Compute connected groups separately per side. No change to world or picking coordinates.
const GAP := 13.0

# Reserve the same projected hull for labels and the inspector. View depth
# matters at the edges, where distance to the camera understates the span.
static func hull_rect(ship, cam: Camera3D, point: Vector2, focal: float) -> Rect2:
	var depth := maxf(0.1, cam.global_basis.z.dot(cam.global_position - ship.position))
	var radius := maxf(14.0, ship.length * 0.6 * focal / depth)
	return Rect2(point, Vector2.ZERO).grow(radius)

static func group(contacts: Array) -> Array:
	var pending := contacts.duplicate()
	var result := []
	while not pending.is_empty():
		var members := [pending.pop_back()]
		var next := 0
		while next < members.size():
			var p: Vector2 = members[next].point
			next += 1
			for i in range(pending.size() - 1, -1, -1):
				if p.distance_squared_to(pending[i].point) < GAP * GAP:
					members.append(pending.pop_at(i))
		result.append(members)
	return result

# Put a count outside the group, alternating rows to avoid labels from other groups.
# Keep the dots alone if there is no space to label them.
static func label_rect(bounds: Rect2, size: Vector2, screen: Rect2, taken: Array) -> Rect2:
	if screen.size.x < size.x:
		return Rect2()
	var x := clampf(bounds.get_center().x - 0.5 * size.x, screen.position.x, screen.end.x - size.x)
	for row in 3:
		var gap := 7.0 + row * (size.y + 3.0)
		for y in [bounds.position.y - gap - size.y, bounds.end.y + gap]:
			var rect := Rect2(Vector2(x, y).round(), size)
			if not screen.encloses(rect):
				continue
			# A fleet order can reserve over a hundred rectangles. Compute
			# the margin once per candidate, outside the intersection loop.
			var padded := rect.grow(2.0)
			var free := true
			for other: Rect2 in taken:
				if other.intersects(padded):
					free = false
					break
			if free:
				return rect
	return Rect2()
