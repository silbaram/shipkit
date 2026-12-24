extends RefCounted
# Four tactical symbols in screen coordinates. Keep their vector outlines at
# every viewport scale and build the triangles only once per colour.
enum Shape { SMALL, CIVIL, WARSHIP, CAPITAL }
var _styles: Array[Array] = []

func _init(sides: Array, outline: Color) -> void:
	for side: Color in sides:
		for tint: Color in [side, side.lerp(Color.WHITE, 0.5)]:
			var icons: Array[ArrayMesh] = []
			for shape in Shape.values():
				icons.append(_build(shape, outline, tint))
			_styles.append(icons)

func icon(role: String, side: int, selected: bool) -> Mesh:
	var icons := _styles[side * 2 + int(selected)]
	match role:
		"fighter", "corvette": return icons[Shape.SMALL]
		"transport", "freighter", "miner": return icons[Shape.CIVIL]
		"battleship", "carrier": return icons[Shape.CAPITAL]
		_: return icons[Shape.WARSHIP]

static func _build(shape: int, outline: Color, tint: Color) -> ArrayMesh:
	var points := PackedVector2Array()
	var colors := PackedColorArray()
	if shape == Shape.SMALL:
		_ring(points, colors, 32, 4.5, 0.0, outline)
		points.append_array(PackedVector2Array([Vector2(0, -3.5), Vector2(3.5, 2.8), Vector2(-3.5, 2.8)]))
		colors.append_array(PackedColorArray([tint, tint, tint]))
	else:
		var sides := 12 if shape == Shape.CIVIL else 4
		var r := 6.5 if shape == Shape.CAPITAL else 5.0
		# Line widths are measured perpendicular to the polygon edges.
		var scale := 1.0 / cos(PI / sides)
		_ring(points, colors, sides, r + 1.75 * scale, r - 1.75 * scale, outline)
		_ring(points, colors, sides, r + 0.75 * scale, r - 0.75 * scale, tint)
		if shape == Shape.CAPITAL:
			_ring(points, colors, 16, 1.6, 0.0, tint)
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	data[Mesh.ARRAY_VERTEX] = points
	data[Mesh.ARRAY_COLOR] = colors
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
	return mesh

static func _ring(points: PackedVector2Array, colors: PackedColorArray, sides: int,
		outer: float, inner: float, tint: Color) -> void:
	var a := Vector2.RIGHT
	for i in range(1, sides + 1):
		var b := Vector2.from_angle(TAU * i / sides)
		points.append_array(PackedVector2Array([a * outer, b * outer, a * inner]))
		if inner > 0:
			points.append_array(PackedVector2Array([a * inner, b * outer, b * inner]))
		a = b
	while colors.size() < points.size():
		colors.append(tint)
