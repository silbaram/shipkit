# A battle in front of a big planet: the planet is drawn live behind (backdrop),
# the ships are pixel sprites lit by one sun from the top left, the same side the
# planet is lit from. Ships come from res://fleet/ships.json, biggest first.
extends Node2D

const SPOTS = [  # where, heading, circling speed (0 = holds its place and sways)
	[Vector2(300, 330), 0.0, 0.0],
	[Vector2(560, 180), PI * 0.75, 0.0],
	[Vector2(640, 260), PI * 0.8, 0.0],
	[Vector2(470, 300), 0.0, 1.0],
	[Vector2(470, 300), 0.0, -1.0],
	[Vector2(420, 420), 0.0, 1.3],
]

var ships := []
var t := 0.0
var stack_view: SubViewport
var stack_image: TextureRect
var comparison: Label
var use_stacks := true

# Render the thin slice edges at twice the battle resolution. Only the ship layer
# is reduced, leaving the planet and the original pixel sheets at native resolution.
func _stack_layer() -> SubViewport:
	stack_view = SubViewport.new()
	stack_view.size = Vector2i(1920, 1080)
	stack_view.transparent_bg = true
	stack_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(stack_view)
	stack_view.canvas_transform = Transform2D.IDENTITY.scaled(Vector2(2, 2))
	stack_view.add_child($Sun.duplicate())
	stack_image = TextureRect.new()
	stack_image.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	stack_image.size = Vector2(960, 540)
	stack_image.texture = stack_view.get_texture()
	stack_image.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	stack_image.light_mask = 0
	# The ships already received their sunlight in the transparent buffer.
	var composite := CanvasItemMaterial.new()
	composite.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	composite.blend_mode = CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA
	stack_image.material = composite
	add_child(stack_image)
	return stack_view

class EngineAndGuns extends Node2D:
	var engines := []
	var guns := []
	var phase := 0.0
	var last_shot := -1
	var origin := Vector2.ZERO
	var travel := Vector2.ZERO

	func _ready():
		var unlit := CanvasItemMaterial.new()
		unlit.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
		material = unlit
		for key in get_parent().sockets:
			if key.begins_with("socket_engine_"):
				engines.append(key)
			elif not key.begins_with("socket_light_"):
				guns.append(key)

	func advance(value: float):
		phase = value
		var cycle := floori(phase / 1.6)
		if not guns.is_empty() and cycle != last_shot:
			var ship = get_parent()
			var gun = guns[posmod(cycle, guns.size())]
			origin = ship.to_global(ship.socket_position(gun))
			travel = ship.fire_vector()
			last_shot = cycle
		queue_redraw()

	func _draw():
		var ship = get_parent()
		# Transform the travel vector only. Socket positions already include pitch and height.
		var forward: Vector2 = ship.fire_vector()
		for key in engines:
			var nozzle: Vector2 = ship.socket_position(key)
			var tint: Color = ship.engine_color if ship is CanvasGroup else Color("83dcff")
			draw_line(nozzle, nozzle - forward * (4.0 + sin(phase * 24.0)), tint, 1.5)
		if not guns.is_empty():
			var age := fposmod(phase, 1.6)
			if age < 0.36:
				var start := to_local(origin) + travel * maxf(0, 180.0 * age - 9.0)
				draw_line(start, start + travel * 9, Color("ffcf72"), 1.5)

class Dots extends Node2D:
	func _draw() -> void:
		var rng := RandomNumberGenerator.new()
		rng.seed = 7
		for i in 220:
			var c := Color(1, 1, 1, rng.randf_range(0.25, 0.9))
			draw_rect(Rect2(rng.randi_range(0, 959), rng.randi_range(0, 539), 1, 1), c)

func _read_index(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK or not json.data is Dictionary:
		return {}
	var index: Dictionary = json.data
	if not index.get("projection", "top") is String:
		return {}
	if not index.get("ships") is Array or typeof(index.get("metres_per_pixel")) not in [TYPE_INT, TYPE_FLOAT]:
		return {}
	var scale_m := float(index.metres_per_pixel)
	if not is_finite(scale_m) or scale_m <= 0.0:
		return {}
	var folder := path.get_base_dir()
	var available := []
	for row in index.ships:
		if not row is Dictionary or not row.get("name") is String or not row.get("scene") is String:
			continue
		if row.has("source_id") and (not row.source_id is String or row.source_id.length() != 64 or not row.source_id.is_valid_hex_number()):
			continue
		if row.scene != row.name + ".tscn" or row.scene.get_file() != row.scene:
			continue
		if typeof(row.get("cell")) not in [TYPE_INT, TYPE_FLOAT] or row.cell <= 0:
			continue
		if not ResourceLoader.exists(folder.path_join(row.scene)):
			continue
		if index.get("projection") != "stack" and not FileAccess.file_exists(folder.path_join(row.name + ".json")):
			continue
		available.append(row)
	index.ships = available
	return index

func _matching_sheets(index: Dictionary, other: Dictionary) -> Array:
	if other.get("projection") != "oblique" or not is_equal_approx(other.metres_per_pixel, index.metres_per_pixel):
		return []
	var originals := {}
	for row in index.ships:
		originals[row.scene] = row.get("source_id", "")
	var common := []
	for row in other.ships:
		# Older exports have no IDs. Never pair a verified entry with a
		# different seed, changed paint or an unverified entry.
		if originals.has(row.scene) and originals[row.scene] == row.get("source_id", ""):
			common.append(row)
	return common

func _ready() -> void:
	var dots := Dots.new()
	add_child(dots)
	move_child(dots, 1)
	var index := _read_index("res://fleet/ships.json")
	if index.is_empty() or index.ships.is_empty():
		push_error("No playable ships in fleet/ships.json. Rebuild the example with its fleet and textures.")
		set_process(false)
		return
	var fleet: Array = index.ships
	var layer: Node = self
	if index.get("projection") == "stack":
		layer = _stack_layer()
		var common := _matching_sheets(index, _read_index("res://sheets/ships.json"))
		if not common.is_empty():
			fleet = common
			comparison = Label.new()
			comparison.position = Vector2(16, 12)
			comparison.add_theme_color_override("font_outline_color", Color("#0a0c1c"))
			comparison.add_theme_constant_override("outline_size", 4)
			add_child(comparison)
	fleet.sort_custom(func(a, b): return a["cell"] > b["cell"])
	# the biggest ship, two from the middle third, three from the smallest third
	var n := fleet.size()
	var picks := [fleet[0]]
	var mid := fleet.slice(n / 3, maxi(2 * n / 3, n / 3 + 1))
	var small := fleet.slice(2 * n / 3) if 2 * n / 3 < n else fleet.slice(n - 1)
	for i in 2:
		picks.append(mid[i % mid.size()] if not mid.is_empty() else fleet[0])
	for i in 3:
		picks.append(small[i % small.size()])
	for i in SPOTS.size():
		_spawn(layer, "res://fleet/" + picks[i]["scene"], i)
		if comparison:
			_spawn(self, "res://sheets/" + picks[i]["scene"], i)
	if comparison:
		_select(true)

func _spawn(layer: Node, path: String, i: int):
	var ship = load(path).instantiate()
	ship.position = SPOTS[i][0]
	ship.heading = SPOTS[i][1]
	ship.light_mask = 2
	layer.add_child(ship)
	if layer == stack_view:
		ship.lit.set_shader_parameter("resolve_scale", stack_view.canvas_transform.x.length())
	var fx = null
	if ship.has_method("socket_position"):
		fx = EngineAndGuns.new()
		ship.add_child(fx)
	ships.append({"node": ship, "home": SPOTS[i][0], "turn": SPOTS[i][2],
		"h0": SPOTS[i][1], "fx": fx, "delay": i * 0.47})

func _select(enabled: bool):
	use_stacks = enabled
	stack_image.visible = enabled
	stack_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if enabled else SubViewport.UPDATE_DISABLED
	for ship in ships:
		ship.node.visible = (ship.node.get_parent() == stack_view) == enabled
	comparison.text = ("ply2d 슬라이스" if enabled else "사선 시트") + "    ·    Tab 전환"

func _unhandled_key_input(event: InputEvent):
	if comparison and event is InputEventKey and event.keycode == KEY_TAB and event.pressed and not event.echo:
		_select(not use_stacks)

func _process(delta: float) -> void:
	set_time(t + delta)

func set_time(tt: float) -> void:
	t = tt
	$Planet.planet.set_custom_time(fposmod(tt / 90.0, 1.0))
	for s in ships:
		if s["turn"] != 0.0:  # fighters fly circles, nose along the path
			var a: float = tt * s["turn"] * 1.2
			var offset := Vector2.from_angle(a) * 70.0
			var tangent: float = a + sign(s["turn"]) * PI / 2
			var ship = s["node"]
			if s["fx"]:
				ship.position = s["home"] + ship.project_vector(offset)
				ship.aim_at(ship.project_vector(Vector2.from_angle(tangent)))
			else:
				ship.position = s["home"] + offset
				ship.heading = tangent
		else:
			s["node"].heading = s["h0"] + sin(tt * 0.6) * 0.5
		if s["fx"]:
			s["fx"].advance(tt + s["delay"])
