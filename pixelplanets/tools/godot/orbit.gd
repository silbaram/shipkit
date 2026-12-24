# Moves this node around its parent on a circle (or an ellipse seen at a slant).
# The planet sits at this node's origin; a moon's orbit node is a child of the
# planet's orbit node, so the moon follows its planet.
extends Node2D

## Distance from the centre, in world pixels.
@export var radius: float = 200.0
## Seconds for one full orbit; 0 keeps it still, negative goes the other way.
@export var period: float = 20.0
## Starting angle in degrees (0 = right of the centre).
@export var phase_degrees: float = 0.0
## 1 is seen from straight above; below 1 tilts the orbit into an ellipse, and
## the body passes behind the centre on the far side.
@export_range(0.1, 1.0) var squash: float = 1.0
## Draw the orbit path.
@export var show_path: bool = false
@export var path_color: Color = Color(1, 1, 1, 0.25)

var _angle := 0.0

func _ready() -> void:
	_angle = deg_to_rad(phase_degrees)
	_place()

func _process(delta: float) -> void:
	if period != 0.0:
		_angle = fmod(_angle + TAU * delta / period, TAU)
	_place()

func _place() -> void:
	position = Vector2(cos(_angle), sin(_angle) * squash) * radius
	if squash < 1.0:
		z_index = 1 if position.y >= 0.0 else -1
	if show_path:
		queue_redraw()

func _draw() -> void:
	if not show_path:
		return
	var pts := PackedVector2Array()
	for i in 97:
		var a := TAU * i / 96.0
		pts.append(Vector2(cos(a), sin(a) * squash) * radius - position)
	draw_polyline(pts, path_color, 1.0)
