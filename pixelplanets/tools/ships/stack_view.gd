# Standalone Studio viewer. Compare one continuous yaw with existing sheet cells.
extends SceneTree

const Stack = preload("res://tools/ships/stack_sprite.gd")
const LIGHTS_EN = ["Left light", "Right light", "Color only"]
const EN_QUALITY = {"low": "Low", "standard": "Standard", "high": "High", "showcase": "Showcase"}
const VIEWS = {"top": "상면", "oblique": "사선", "isometric": "아이소메트릭", "dimetric": "2:1 픽셀 아이소메트릭"}
const EN_VIEWS = {"top": "Top", "oblique": "Oblique", "isometric": "Isometric", "dimetric": "2:1 Pixel Isometric"}
var english := OS.get_environment("SHIPKIT_STUDIO_LANG") == "en"
const LIGHTS = ["좌측광", "우측광", "색상만"]
const QUALITY = {"low": "경량", "standard": "표준", "high": "고품질", "showcase": "전시용"}
var stack := Stack.new()
var layer := SubViewport.new()
var composite := TextureRect.new()
var sheet := Sprite2D.new()
var sheets: Array[Dictionary] = []
var mode := 0
var data := {}
var frame := 0
var angle := 0.0
var zoom := 1.0
var actual := 0.0
var playing := false
var bright := false
var planet: Control
var markers := false
var sun := DirectionalLight2D.new()
var lighting := 0
var name_tag := ""
var overlay := Node2D.new()

func _initialize():
	_open.call_deferred()

func _open():
	var args := OS.get_cmdline_user_args()
	stack.light_mask = 2
	if args.size() < 3 or stack.load_stack(args[0]) != OK:
		push_error("Cannot load ply2d preview.")
		quit(1)
		return
	name_tag = args[2]
	root.title = "Shipkit Studio  /  " + name_tag
	root.content_scale_size = Vector2i.ZERO
	root.min_size = Vector2i(720, 440)
	for i in range(3, args.size()):
		var meta = JSON.parse_string(FileAccess.get_file_as_string(args[i]))
		var image := Image.load_from_file(args[i].get_base_dir().path_join(meta.image))
		if not image:
			quit(1)
			return
		sheets.append({"meta": meta, "texture": ImageTexture.create_from_image(image)})
	sheet.region_enabled = true
	sheet.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	sheet.hide()
	sun.height = 0.65
	sun.range_item_cull_mask = 2
	# Resolve only the hull at twice the display resolution, like the battle.
	# A static pose does not need to render the slice stack every frame.
	layer.transparent_bg = true
	layer.disable_3d = true
	root.add_child(layer)
	layer.add_child(sun)
	layer.add_child(stack)
	composite.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	composite.texture = layer.get_texture()
	composite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	composite.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var unlit := CanvasItemMaterial.new()
	unlit.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	unlit.blend_mode = CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA
	composite.material = unlit
	root.add_child(composite)
	root.add_child(sheet)
	root.add_child(overlay)
	overlay.draw.connect(_overlay)
	root.window_input.connect(_input_event)
	root.size_changed.connect(_resize)
	auto_accept_quit = false
	root.close_requested.connect(_finish)
	angle = deg_to_rad(float(args[1]))
	_refresh()

func _finish():
	print("SHIPKIT_ANGLE ", rad_to_deg(angle))
	quit()

func _process(delta):
	if playing:
		angle += delta * deg_to_rad(24)
		_refresh()
	return false

func _resize():
	if planet:
		var diameter := maxi(root.size.x, root.size.y)
		planet.set_pixels(diameter)
		planet.position = Vector2(root.size) * Vector2(0.84, 0.76) - Vector2.ONE * diameter * 0.5
	_refresh()

func _background():
	# The battle's gas giant, frozen so the same heading is easy to compare.
	if bright:
		bright = false
		if not planet:
			planet = load("res://Planets/GasPlanet/GasPlanet.tscn").instantiate()
			root.add_child(planet)
			root.move_child(planet, 0)
			planet.set_seed(512)
			planet.set_light(Vector2(0.28, 0.3))
			planet.set_rotates(-0.3)
			planet.override_time = true
			planet.set_custom_time(0.02)
			_resize()
		planet.show()
	elif planet and planet.visible:
		planet.hide()
	else:
		bright = true

func _switch():
	mode = (mode + 1) % (sheets.size() + 1)
	sheet.visible = mode > 0
	stack.visible = mode == 0
	composite.visible = stack.visible
	if mode:
		data = sheets[mode - 1].meta
		sheet.texture = sheets[mode - 1].texture

func _input_event(event: InputEvent):
	if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		playing = false
		angle += event.relative.x * 0.009
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			var factor := 1.2 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / 1.2
			if actual > 0:
				actual = clampf(actual * factor, 0.25, 16.0)
			else:
				zoom = clampf(zoom * factor, 0.25, 4.0)
	elif event is InputEventKey and event.pressed:
		if event.echo and event.keycode not in [KEY_LEFT, KEY_RIGHT]:
			return
		match event.keycode:
			KEY_ESCAPE: _finish()
			KEY_LEFT, KEY_RIGHT:
				playing = false
				angle += deg_to_rad(-1 if event.keycode == KEY_LEFT else 1)
			KEY_HOME:
				playing = false
				angle = 0.0
				actual = 0.0
				zoom = 1.0
			KEY_F:
				actual = 0.0
				zoom = 1.0
			KEY_1, KEY_2, KEY_4: actual = float(event.keycode - KEY_0)
			KEY_R: playing = not playing
			KEY_B: _background()
			KEY_L: lighting = (lighting + 1) % LIGHTS.size()
			KEY_S: markers = not markers
			KEY_SPACE: _switch()
	else:
		return
	_refresh()

func _refresh():
	RenderingServer.set_default_clear_color(Color("e1e7ec") if bright else Color("0b131d"))
	angle = fposmod(angle, TAU)
	stack.yaw = angle
	sun.rotation = -PI / 3 if lighting == 0 else PI / 3
	sun.enabled = lighting != 2 and stack.visible
	stack.lit.set_shader_parameter("color_only", lighting == 2)
	var middle := (Vector2(root.size) * 0.5).floor()
	var fit := maxf(1, minf(root.size.x - 80, root.size.y - 162)) / Vector3(stack.size).length()
	var px_per_m := actual / stack.metres_per_pixel if actual > 0 else fit * zoom * stack.density
	stack.scale = Vector2.ONE * px_per_m / stack.density
	# Use a fixed rotation radius and integral offsets to avoid resampling on turns.
	var radius := ceilf(Vector3(stack.size).length() * stack.scale.x * 0.5) + 4.0
	stack.position = (Vector2.ONE * radius).min(middle.max(Vector2.ONE))
	composite.position = middle - stack.position
	composite.size = stack.position * 2.0
	var samples := 2 if maxf(composite.size.x, composite.size.y) <= 2048 else 1
	stack.lit.set_shader_parameter("resolve_scale", float(samples))
	layer.size = Vector2i(composite.size) * samples
	layer.canvas_transform = Transform2D.IDENTITY.scaled(Vector2.ONE * samples)
	layer.render_target_update_mode = SubViewport.UPDATE_ONCE if stack.visible else SubViewport.UPDATE_DISABLED
	if sheet.visible:
		var cell := int(data.cell)
		var cols := int(data.columns)
		frame = floori(angle * data.directions / TAU + 0.5 + 1e-9) % int(data.directions)
		sheet.region_rect = Rect2((frame % cols)*cell, (frame / cols)*cell, cell, cell)
		sheet.position = middle
		sheet.scale = Vector2.ONE * px_per_m * float(data.metres_per_pixel)
	overlay.queue_redraw()

func _overlay():
	var fg := Color("101c2b") if bright else Color("e0edff")
	var accent := Color("106d71") if bright else Color("62e8cd")
	var font := ThemeDB.fallback_font
	var title := "%s 슬라이스   ·   %d층   ·   %s" % [QUALITY[stack.quality], stack.size.z, LIGHTS[lighting]]
	var keys := "R  정지" if playing else "R  자동 회전"
	if english:
		title = "%s slices   ·   %d layers   ·   %s" % [EN_QUALITY[stack.quality], stack.size.z, LIGHTS_EN[lighting]]
		keys = "R  Stop" if playing else "R  Spin"
	if not sheets.is_empty():
		keys = ("Space  Switch sheet      " if english else "Space  시트 전환      ") + keys
	if sheet.visible:
		var view: String = VIEWS[data.get("projection", "top")]
		title = "%s 시트   ·   %d방향   ·   표시 %.2f°" % [view, data.directions, frame * 360.0 / data.directions]
		if english:
			view = EN_VIEWS[data.get("projection", "top")]
			title = "%s sheet   ·   %d directions   ·   %.2f°" % [view, data.directions, frame * 360.0 / data.directions]
	else:
		keys += "      L  Light" if english else "      L  조명"
	var w := root.size.x
	var h := root.size.y
	var bar := Color("e1e7ec") if bright else Color("0b131d")
	overlay.draw_rect(Rect2(0, 0, w, 58), bar)
	overlay.draw_rect(Rect2(0, h-76, w, 76), bar)
	var scale_text := "게임 %s×" % snappedf(actual, 0.01) if actual > 0 else "맞춤 %d%%" % roundi(zoom * 100)
	if english:
		scale_text = "Game %s×" % snappedf(actual, 0.01) if actual > 0 else "Fit %d%%" % roundi(zoom * 100)
	overlay.draw_string(font, Vector2(24, 36), name_tag + "    /    " + title, HORIZONTAL_ALIGNMENT_LEFT, w-318, 15, fg)
	overlay.draw_string(font, Vector2(w-284, 36), "%s   ·   %s m/px" % [scale_text, stack.metres_per_pixel], HORIZONTAL_ALIGNMENT_LEFT, 184, 14, fg)
	overlay.draw_string(font, Vector2(w-100, 37), "%.2f°" % rad_to_deg(angle), HORIZONTAL_ALIGNMENT_LEFT, -1, 18, accent)
	for y in [57, h-76]:
		overlay.draw_line(Vector2(24, y), Vector2(w-24, y), Color(fg, 0.22))
	var scale_keys := "      1 · 2 · 4  Game scale      F  Fit" if english else "      1 · 2 · 4  게임 배율      F  맞춤"
	overlay.draw_string(font, Vector2(0, h-46), keys + scale_keys, HORIZONTAL_ALIGNMENT_CENTER, w, 14, accent)
	var help := "드래그  회전      휠  확대      S  소켓      B  배경      Home  초기화      Esc  닫기"
	if english:
		help = "Drag  Rotate      Wheel  Zoom      S  Sockets      B  Background      Home  Reset      Esc  Close"
	overlay.draw_string(font, Vector2(0, h-20), help, HORIZONTAL_ALIGNMENT_CENTER, w, 13, fg)
	if markers:
		var sockets: Dictionary = data.get("sockets_px", {}) if sheet.visible else stack.sockets
		for key in sockets:
			var point: Vector2
			if sheet.visible:
				if data.has("sockets_by_frame_px"):
					var p = data.sockets_by_frame_px[frame][key]
					point = Vector2(p[0], p[1])
				else:
					var p = sockets[key]
					point = Vector2(p[0], p[1]).rotated(frame * TAU / data.directions)
				point = sheet.to_global(point)
			else:
				point = composite.position + stack.to_global(stack.socket_position(key))
			if point.y > 63 and point.y < h-82:
				overlay.draw_circle(point, 4, Color("101c2b"))
				overlay.draw_arc(point, 4, 0, TAU, 16, accent, 1.5, true)
