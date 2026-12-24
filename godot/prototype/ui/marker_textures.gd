extends RefCounted
# At tactical zoom many ships share a handful of tiny symbols. A radial
# texture keeps the rim smooth at fractional viewport scales and lets Godot
# batch adjacent markers without tessellating each circle every frame.

static func _radial(stops: PackedFloat32Array, colors: PackedColorArray) -> GradientTexture2D:
	var gradient := Gradient.new()
	gradient.offsets = stops
	gradient.colors = colors
	var texture := GradientTexture2D.new()
	texture.width = 64
	texture.height = 64
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(0.5, 0.5)
	texture.fill_to = Vector2(1.0, 0.5)
	texture.gradient = gradient
	return texture

# 3 px ring in a 10 px square with a dark centre and outer rim.
static func slot(ink: Color, tint: Color) -> GradientTexture2D:
	return _radial([0.0, 0.37, 0.53, 0.67, 0.83, 1.0], [ink, ink, tint, tint, ink, Color(ink, 0)])

# 1.4 px centre (1.8 px when selected) in a 6 px square.
static func dot(ink: Color, tint: Color, selected: bool) -> GradientTexture2D:
	var edge := (1.8 if selected else 1.4) / 3.0
	return _radial([0.0, edge - 0.08, edge + 0.08, 0.86, 1.0], [tint, tint, ink, ink, Color(ink, 0)])
