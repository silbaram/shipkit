# A ship sprite from shipkit.py pixel ships: picks the drawn heading that
# matches `heading`, and uses the normal map with 2D lights.
# Turn the ship by setting `heading` (radians, Godot's way: 0 = right, clockwise),
# not `rotation`: pixel art looks broken when rotated, so each heading is drawn.
extends Sprite2D

@export var sheet: Texture2D
@export var normal_map: Texture2D
@export var directions: int = 16
@export var columns: int = 8
## Where the ship points, in radians. 0 = right, PI/2 = down.
@export var heading: float = 0.0:
	set(v):
		heading = v
		_update_frame()

var _cell := 0
var squash := 1.0
var sockets := {}
var _frames := []

func _ready() -> void:
	if normal_map:
		var ct := CanvasTexture.new()
		ct.diffuse_texture = sheet
		ct.normal_texture = normal_map
		ct.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		texture = ct
	else:
		texture = sheet
	_cell = sheet.get_width() / maxi(columns, 1)
	if not scene_file_path.is_empty():
		var path := scene_file_path.get_basename() + ".json"
		if FileAccess.file_exists(path):
			var data = JSON.parse_string(FileAccess.get_file_as_string(path))
			if data is Dictionary:
				sockets = data.get("sockets_px", {})
				squash = data.get("squash", 1.0)
				_frames = data.get("sockets_by_frame_px", [])
	region_enabled = true
	_update_frame()

## The drawn heading nearest to `heading`.
func frame_index() -> int:
	if not _frames.is_empty():
		# The clockwise neighbour wins an exact tie, also just below zero.
		return floori(fposmod(heading, TAU) * directions / TAU + 0.5 + 1e-9) % directions
	return posmod(roundi(heading / (TAU / directions)), directions)

## A point given at heading 0 (like sockets_px in the ship's .json), turned to
## the heading actually drawn, so shots leave from where the gun is.
func turn_point(p: Vector2) -> Vector2:
	return p.rotated(frame_index() * TAU / directions)

## For named hardpoints use the visible frame, including the socket's height.
func socket_position(key: String) -> Vector2:
	if not sockets.has(key):
		push_error("Unknown socket: " + key)
		return Vector2.ZERO
	if _frames.size() == directions:
		var p = _frames[frame_index()][key]
		return Vector2(p[0], p[1])
	var p = sockets[key]
	return turn_point(Vector2(p[0], p[1]))

func project_vector(delta: Vector2) -> Vector2:
	return Vector2(delta.x, delta.y * squash)

func aim_at(screen_delta: Vector2) -> void:
	heading = Vector2(screen_delta.x, screen_delta.y / squash).angle()

func fire_vector() -> Vector2:
	return project_vector(Vector2.from_angle(frame_index() * TAU / directions))

func _update_frame() -> void:
	if not is_inside_tree() or _cell == 0:
		return
	var i := frame_index()
	region_rect = Rect2((i % columns) * _cell, (i / columns) * _cell, _cell, _cell)
