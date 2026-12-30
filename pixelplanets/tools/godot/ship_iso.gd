# A grid sheet keeps heading in world radians. Frame zero points along the +X tile edge.
extends "ship_sprite.gd"

@export var azimuth_deg: float = 45.0

func project_vector(delta: Vector2) -> Vector2:
	return super.project_vector(delta.rotated(deg_to_rad(azimuth_deg)))

func aim_at(screen_delta: Vector2) -> void:
	var yaw := atan2(screen_delta.y / squash, screen_delta.x) - deg_to_rad(azimuth_deg)
	# Vector2 rounds to float32. Restore projected half-steps for clockwise ties.
	var step := TAU / directions
	var middle := (floorf(yaw / step) + 0.5) * step
	heading = middle if absf(yaw - middle) <= 5e-7 else yaw

# Rotate projected ground-plane offsets only. Use socket_position for elevated parts.
func turn_point(p: Vector2) -> Vector2:
	var plane := Vector2(p.x, p.y / squash).rotated(frame_index() * TAU / directions)
	return Vector2(plane.x, plane.y * squash)
