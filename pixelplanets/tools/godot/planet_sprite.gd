# Plays a PixelPlanets sprite sheet made by shipkit.py pixel bundle.
# Drop the bundle's .tscn into a scene: it spins on its own, uses the normal map
# with 2D lights when there is one, and swaps to a larger sheet as the camera
# zooms in so the planet gets more detail instead of bigger blocks.
extends Sprite2D

## Sheets from small to large, one per size in "pixels".
@export var sheets: Array[Texture2D] = []
## Normal maps in the same order (leave empty if the bundle has none).
@export var normal_maps: Array[Texture2D] = []
## Planet body size of each sheet, in pixels.
@export var sizes: PackedInt32Array = PackedInt32Array([100])
## Cell size / body size (1, or 2 to 3 for planets with rings or glow).
@export var relative_scale: float = 1.0
@export var frames: int = 1
@export var columns: int = 1
## Frames per second; a full turn takes frames / fps seconds.
@export var fps: float = 10.0
## 0 stops the spin, negative turns it the other way.
@export var speed_scale: float = 1.0
## Planet body diameter in world pixels.
@export var diameter: float = 100.0
## Pick the sheet by how big the planet is on screen.
@export var auto_size: bool = true

var _textures: Array = []
var _time := 0.0
var _size_index := -1
var _applied_diameter := -1.0

func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	region_enabled = true
	centered = true
	for i in sheets.size():
		if i < normal_maps.size() and normal_maps[i] != null:
			var ct := CanvasTexture.new()
			ct.diffuse_texture = sheets[i]
			ct.normal_texture = normal_maps[i]
			_textures.append(ct)
		else:
			_textures.append(sheets[i])
	_pick_size()
	_update_frame()

func _process(delta: float) -> void:
	_time += delta * fps * speed_scale
	_pick_size()
	_update_frame()

## The sheet in use, as an index into sheets.
func current_size_index() -> int:
	return _size_index

func _pick_size() -> void:
	if sheets.is_empty():
		return
	var pick := sizes.size() - 1
	if auto_size:
		var on_screen: float = diameter * get_global_transform_with_canvas().get_scale().x / maxf(scale.x, 0.0001)
		for i in sizes.size():
			if sizes[i] >= on_screen:
				pick = i
				break
	if pick != _size_index or diameter != _applied_diameter:
		_size_index = pick
		_applied_diameter = diameter
		texture = _textures[pick]
		scale = Vector2.ONE * diameter / float(sizes[pick])

func _update_frame() -> void:
	if _size_index < 0:
		return
	var cell := int(round(sizes[_size_index] * relative_scale))
	var f := posmod(int(floor(_time)), maxi(frames, 1))
	region_rect = Rect2((f % columns) * cell, (f / columns) * cell, cell, cell)
