# Compare four generated scenes at the same world heading and grid scale.
extends Node2D

const MODES = ["top", "oblique", "isometric", "dimetric"]
const TITLES = ["Top", "Oblique", "Isometric", "2:1 Pixel Isometric"]
const FG = Color("edf5fb")
const MUTED = Color("a3b4cb")
const CYAN = Color("5de1d3")
const GOLD = Color("ffbb73")
const CENTER = Vector2(159, 150)
var ships := []
var panels := []
var model := ""
var step := 0
var sockets := false
var pixels_per_metre := 1.0


func _ready() -> void:
	var cell := 1
	var mpp := 1.0
	for mode in MODES:
		var base := "res://" + str(mode) + "/"
		var index = JSON.parse_string(FileAccess.get_file_as_string(base + "ships.json"))
		var row = index.ships[0]
		model = row.name
		mpp = index.metres_per_pixel
		cell = maxi(cell, int(row.cell))
		var panel := Control.new()
		panel.position = Vector2(20 + panels.size() * 334, 144)
		panel.size = 2 * CENTER
		panel.clip_contents = true
		panel.draw.connect(_grid.bind(panel, ships.size()))
		add_child(panel)
		panels.append(panel)
		var ship = load(base + row.scene).instantiate()
		ship.light_mask = 2
		ship.position = CENTER
		panel.add_child(ship)
		ships.append(ship)
	var zoom := 292.0 / cell
	if zoom >= 1.0:
		zoom = floorf(zoom)
	pixels_per_metre = zoom / mpp
	for ship in ships:
		ship.scale = Vector2.ONE * zoom
		var markers := Node2D.new()
		markers.draw.connect(_markers.bind(markers, ship))
		ship.add_child(markers)
	_refresh()


func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed:
		match event.keycode:
			KEY_RIGHT: step = (step + 1) % 32
			KEY_LEFT: step = posmod(step - 1, 32)
			KEY_HOME: step = 0
			KEY_S: sockets = not sockets
			KEY_ESCAPE: get_tree().quit()
		_refresh()


func _refresh() -> void:
	for ship in ships:
		ship.heading = step * TAU / 32
		ship.get_child(0).queue_redraw()
	queue_redraw()


func _markers(layer: Node2D, ship) -> void:
	if sockets:
		for key in ship.sockets:
			var p: Vector2 = ship.socket_position(key)
			layer.draw_circle(p, 4.0 / ship.scale.x, Color("101828"))
			layer.draw_circle(p, 2.5 / ship.scale.x, GOLD)


func _grid(panel: Control, i: int) -> void:
	panel.draw_rect(Rect2(Vector2.ZERO, panel.size), Color("142337"))
	var ship = ships[i]
	var unit := pixels_per_metre
	# Keep the grid legible even on a large hull.
	unit *= maxf(1.0, ceilf(22.0 / unit))
	var x: Vector2 = ship.project_vector(Vector2.RIGHT) * unit
	var z: Vector2 = ship.project_vector(Vector2.DOWN) * unit
	for axis in [[x, z, CYAN], [z, x, GOLD]]:
		for n in range(-24, 25):
			var p: Vector2 = CENTER + n * axis[1]
			var color := Color("243950") if n != 0 else Color(axis[2], .8)
			panel.draw_line(p - axis[0] * 24, p + axis[0] * 24, color, 1.0, true)
		var ray: Vector2 = axis[0] / maxf(absf(axis[0].x), absf(axis[0].y))
		var end := CENTER + ray * 130
		panel.draw_circle(end, 3.5, axis[2], true, -1, true)


func _text(pos: Vector2, value: String, size: int, color: Color) -> void:
	draw_string(ThemeDB.fallback_font, pos, value, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)


func _draw() -> void:
	draw_rect(Rect2(0, 0, 1360, 560), Color("0b1422"))
	_text(Vector2(24, 42), "Shipkit   /   Sprite projections", 25, FG)
	_text(Vector2(550, 40), model + "     ·     World heading %.2f°" % (step * 11.25), 18, MUTED)
	_text(Vector2(1120, 40), "●   +X   bow", 16, CYAN)
	_text(Vector2(1250, 40), "●   +Z", 16, GOLD)
	draw_line(Vector2(20, 66), Vector2(1340, 66), Color("30455e"))
	for i in ships.size():
		var x := 23 + 334 * i
		var ship = ships[i]
		var elevation := rad_to_deg(asin(float(ship.squash)))
		var azimuth := 45 if i >= 2 else 0
		_text(Vector2(x, 100), TITLES[i], 21, FG)
		_text(Vector2(x, 128), "Elevation %.3f°    ·    Azimuth %d°" % [elevation, azimuth], 15, MUTED)
		_text(Vector2(x, 474), "Frame %02d    /    %d directions" % [ship.frame_index(), ship.directions], 16, CYAN)
	draw_line(Vector2(20, 499), Vector2(1340, 499), Color("30455e"))
	_text(Vector2(24, 536), "←   →     Rotate          S     Sockets          Home     Reset          Esc     Close", 16, MUTED)
	_text(Vector2(1080, 536), "Orthographic   /   %.1f px per m" % pixels_per_metre, 15, MUTED)
