extends Control
const Labels := preload("res://ui/labels.gd")
# In-flight preview. Reuse the live system (including eclipses and weather),
# but never advance the pilot or leave the simulation at the preview time.
const ACCENT := Color("7ef1db")
const MUTED := Color("b3c8df")
const COLORS := {"star":Color("ffda97"), "gas":Color("efaa88"), "terran":Color("91dca1"),
		"ocean":Color("54e4df"), "ice":Color("97baff"), "desert":Color("ffca76"),
		"lava":Color("ff7969"), "moon":Color("b4c3db")}
const CLOSE_RATES := [1, 5, 10, 30, 60]
const MAP_RATES := [1, 10, 60, 600, 3600]
const SIDEBAR := 260.0
var game
var system
var target
var view: Camera3D
var saved_visibility := {}
var rig_process := false
var rig_input := false
var base_time := 0.0
var elapsed := 0.0
var frozen := false
var close_rate := 1
var map_rate := 1
var chart := false
var span := 0.0
var yaw := 0.0
var elevation := 0.0
var distance := 0.0
var dragging := false
var press_at := Vector2.ZERO
var pressed_body
var chrome: Control
var scroll: ScrollContainer
var entries: Array[Button] = []
var speeds := {}
var map_button: Button
var play: Button
var clock: Label
var angles: HBoxContainer
var markers := {}
var traces := {}
var trace_camera: Transform3D
var trace_size: Vector2

func open(owner_game) -> void:
	game = owner_game
	system = game.bodies
	if not view:
		mouse_filter = MOUSE_FILTER_IGNORE
		set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		view = Camera3D.new()
		view.fov = 60.0
		view.near = 1.0
		view.far = 3000000.0
		add_child(view)
		_build_ui()
	base_time = system.elapsed
	elapsed = 0.0
	frozen = game.paused or system.speed == 0.0
	rig_process = game.camrig.is_processing()
	rig_input = game.camrig.is_processing_unhandled_input()
	game.camrig.set_process(false)
	game.camrig.set_process_unhandled_input(false)
	game.camrig._drag = false
	for node in [game.hud, game.help, game.overlay, game.stats_label, game.fleet, game.fx]:
		saved_visibility[node] = node.visible
		node.visible = false
	span = 1.0
	for body in system.get_children():
		saved_visibility[body] = body.visible
		span = maxf(span, body.position.distance_to(system.get_child(0).position) + body.radius_m)
	visible = true
	chrome.visible = true
	view.make_current()
	if game.camrig.watching:
		target = game.camrig.watching
	elif not is_instance_valid(target):
		target = system.get_child(1 if system.get_child_count() > 1 else 0)
	close_rate = 1
	map_rate = 1
	select_body(target)

func close() -> void:
	visible = false
	for node in saved_visibility:
		node.visible = saved_visibility[node]
	saved_visibility.clear()
	game.camrig.cam.make_current()
	game.camrig.set_process(rig_process)
	game.camrig.set_process_unhandled_input(rig_input)
	game._set_lightning(game.lightning)
	system.seek(base_time)
	game._last_us = Time.get_ticks_usec()
	game._wait_for_release = Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or Input.is_physical_key_pressed(KEY_CTRL)

func tick(delta: float) -> void:
	# Keep the last camera transform while the window has no drawable area.
	if size.x <= 0.0 or size.y <= 0.0:
		return
	if not frozen:
		elapsed += delta * (map_rate if chart else close_rate)
	system.sample_time(base_time + elapsed)
	var focus = system.get_child(0) if chart else target
	var direction := Vector3(sin(yaw)*cos(elevation), sin(elevation), cos(yaw)*cos(elevation))
	var center: Vector3 = focus.global_position
	var reach: float = distance * (span if chart else focus.radius_m)
	view.look_at_from_position(center + direction * reach, center, Vector3.UP)
	if chrome.visible:
		# Centre the target in the space to the right of the list.
		view.rotate_object_local(Vector3.UP, atan(SIDEBAR * tan(deg_to_rad(view.fov)*0.5) / size.y))
	if chart:
		system.project()
	else:
		target.project()
	clock.text = "미리보기   +%02d:%02d:%02d" % [floori(elapsed/3600), floori(elapsed/60)%60, floori(elapsed)%60]
	play.text = "재생" if frozen else "일시 정지"
	queue_redraw()

func set_rate(value: int) -> void:
	if chart:
		map_rate = value
	else:
		close_rate = value
	for speed in speeds:
		speeds[speed].visible = speed in (MAP_RATES if chart else CLOSE_RATES)
		speeds[speed].set_pressed_no_signal(speed == value)
	for body in system.get_children():
		body.set_lightning(game.lightning and value == 1)

func select_body(body, show_map := false) -> void:
	target = body
	chart = show_map
	markers.clear()
	set_rate(map_rate if chart else close_rate)
	for b in system.get_children():
		b.visible = chart or b == target
		entries[b.get_index()].set_pressed_no_signal(not chart and b == target)
	map_button.set_pressed_no_signal(chart)
	angles.visible = not chart and target.spec.kind != "star"
	if not chart:
		scroll.ensure_control_visible.call_deferred(entries[target.get_index()])
	reset_view()

func reset_view(side := "default") -> void:
	dragging = false
	pressed_body = null
	var direction := Vector3.BACK
	distance = 3.25
	if chart:
		direction = Vector3(-0.85,0.52,1).normalized()
		distance = 3.05
	elif target.spec.kind == "star":
		distance = 3.8
	else:
		var pole: Vector3 = target._axis.y
		direction = target.sun_direction.rotated(Vector3.UP,0.66)
		if side == "day":
			direction = target.sun_direction
		elif side == "night":
			direction = -direction
		elif side == "pole":
			direction = pole
		if target._belt:
			distance = 6.6 if side == "pole" else 5.3
			if side != "day" and absf(direction.dot(pole)) < 0.35:
				direction = (direction + pole * (0.42 if direction.dot(pole) >= 0.0 else -0.42)).normalized()
	yaw = atan2(direction.x, direction.z)
	elevation = clampf(asin(direction.y), -1.54, 1.54)
	tick(0.0)

func handle(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		var code: int = e.physical_keycode if e.physical_keycode != KEY_NONE else e.keycode
		match code:
			KEY_ESCAPE, KEY_V, KEY_O: close()
			KEY_H:
				chrome.visible = not chrome.visible
				dragging = false
				if chrome.visible and not chart:
					scroll.ensure_control_visible.call_deferred(entries[target.get_index()])
			KEY_SPACE: frozen = not frozen
			KEY_R: reset_view()
			KEY_M: select_body(target, not chart)
			KEY_C, KEY_LEFT, KEY_RIGHT:
				var step := -1 if code == KEY_LEFT or (code == KEY_C and e.shift_pressed) else 1
				select_body(system.get_child(wrapi(target.get_index()+step, 0, entries.size())))
	elif e is InputEventMouseButton:
		if e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_MIDDLE]:
			if e.pressed:
				press_at = e.position
				# At 3600x a planet can move away before the mouse is released.
				pressed_body = _pick(press_at) if chart and chrome.visible and e.button_index == MOUSE_BUTTON_LEFT else null
			elif dragging and pressed_body and e.button_index == MOUSE_BUTTON_LEFT:
				select_body(pressed_body)
			dragging = e.pressed
		elif e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			var factor := 1.15 if e.button_index == MOUSE_BUTTON_WHEEL_DOWN else 1.0/1.15
			distance = clampf(distance*factor, 1.7 if chart else 1.35, 8.0)
	elif e is InputEventMouseMotion and dragging:
		dragging = (e.button_mask & (MOUSE_BUTTON_MASK_LEFT | MOUSE_BUTTON_MASK_MIDDLE)) != 0
		if dragging:
			if pressed_body and press_at.distance_to(e.position) < 5.0:
				return
			pressed_body = null
			yaw -= e.relative.x * 0.006
			elevation = clampf(elevation + e.relative.y * 0.006, -1.54, 1.54)

func _pick(at: Vector2) -> Node3D:
	var nearest
	var reach := 22.0
	for body in markers:
		var d := at.distance_to(view.unproject_position(body.global_position))
		if markers[body].has_point(at):
			nearest = body
			break
		if d < reach:
			nearest = body
			reach = d
	return nearest

func _style(color: Color, margin: int) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.set_corner_radius_all(7)
	style.set_content_margin_all(margin)
	return style

func _button(parent: Control, label: String, action: Callable, toggle := false) -> Button:
	var button := Button.new()
	button.focus_mode = FOCUS_NONE
	button.text = label
	button.toggle_mode = toggle
	button.custom_minimum_size = Vector2(64, 37)
	button.add_theme_font_size_override("font_size", 16)
	button.add_theme_color_override("font_color", Color("daebff"))
	button.add_theme_color_override("font_pressed_color", Color("052438"))
	button.add_theme_color_override("font_hover_pressed_color", Color("052438"))
	button.add_theme_stylebox_override("normal", _style(Color("172b40"), 6))
	button.add_theme_stylebox_override("hover", _style(Color("25415a"), 6))
	button.add_theme_stylebox_override("pressed", _style(ACCENT, 6))
	button.pressed.connect(action)
	parent.add_child(button)
	return button

func _label(parent: Control, value: String, pixels: int, color: Color) -> Label:
	var label := Label.new()
	label.text = value
	label.add_theme_color_override("font_color", color)
	label.add_theme_font_size_override("font_size", pixels)
	parent.add_child(label)
	return label

func _panel() -> PanelContainer:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", _style(Color("091625f5"), 14))
	chrome.add_child(panel)
	return panel

func _build_ui() -> void:
	chrome = Control.new()
	chrome.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(chrome)
	chrome.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	var panel := _panel()
	panel.anchor_bottom = 1.0
	panel.offset_left = 20
	panel.offset_top = 20
	panel.offset_bottom = -20
	panel.offset_right = SIDEBAR
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 10)
	panel.add_child(column)
	_label(column,"천체 관찰",24,Color.WHITE)
	var layout_name: String = system.system_seed if system.seeded else "기본 배치"
	var header := _label(column,"%s   /   천체 %d개" % [layout_name,system.get_child_count()],15,MUTED)
	header.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	header.tooltip_text = layout_name
	map_button = _button(column,"항성계 지도     M",func(): select_body(target, not chart),true)
	scroll = ScrollContainer.new()
	scroll.size_flags_vertical = SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	column.add_child(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(list)
	for body in system.get_children():
		var kind: String = body.spec.kind
		var title: String = Labels.body_name(body)
		if kind == "moon":
			var material: String = Labels.MOON_NAMES.get(body.spec.get("material","rock"),"암석형")
			title = "     └   %s %s" % [material,Labels.moon_name(body)]
		else:
			title = "  ●   " + title
		var button := _button(list, title, select_body.bind(body), true)
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.add_theme_color_override("font_color", COLORS[kind])
		entries.append(button)
	_button(column,"비행 복귀     V",close)

	angles = HBoxContainer.new()
	chrome.add_child(angles)
	angles.set_anchors_and_offsets_preset(PRESET_TOP_RIGHT)
	angles.grow_horizontal = GROW_DIRECTION_BEGIN
	angles.offset_right = -24
	angles.offset_top = 30
	_button(angles, "낮", reset_view.bind("day"))
	_button(angles, "밤", reset_view.bind("night"))
	_button(angles, "극지", reset_view.bind("pole"))
	_button(angles, "초기화", reset_view)
	var bar := _panel()
	bar.set_anchors_and_offsets_preset(PRESET_CENTER_BOTTOM)
	bar.grow_horizontal = GROW_DIRECTION_BOTH
	bar.grow_vertical = GROW_DIRECTION_BEGIN
	bar.offset_left = SIDEBAR/2
	bar.offset_right = SIDEBAR/2
	bar.offset_top = -54
	bar.offset_bottom = -54
	var tools := HBoxContainer.new()
	tools.add_theme_constant_override("separation", 8)
	bar.add_child(tools)
	clock = _label(tools,"",17,ACCENT)
	clock.custom_minimum_size.x = 182
	play = _button(tools,"일시 정지",func(): frozen = not frozen)
	play.custom_minimum_size.x = 96
	for speed in CLOSE_RATES + MAP_RATES:
		if not speeds.has(speed):
			speeds[speed] = _button(tools,str(speed)+"×",set_rate.bind(speed),true)
	_button(tools,"처음으로",func(): elapsed = 0.0)

func _caption(at: Vector2, line: String, pixels: int, color := Color.WHITE) -> void:
	var font := ThemeDB.fallback_font
	draw_string_outline(font,at,line,HORIZONTAL_ALIGNMENT_LEFT,-1,pixels,5,Color(0,0,0,0.8))
	draw_string(font,at,line,HORIZONTAL_ALIGNMENT_LEFT,-1,pixels,color)

func _details() -> String:
	var info := "반지름 %.2f km" % (target.radius_m/1000.0)
	if target.spec.kind == "star":
		info += "   ·   %d K" % target.spec.temperature_k
	elif target.spec.kind == "moon":
		info += "   ·   " + Labels.MOON_NAMES.get(target.spec.get("material","rock"),"암석형")
	if not target.has_surface():
		return info
	info += "   ·   자전 %.1f분" % (target._period/60.0)
	if target.spec.kind == "moon" and target.spec.has("period_s"):
		info += "   ·   공전 %.1f분" % (target.spec.period_s/60.0)
	elif target.spec.has("orbit"):
		info += "   ·   공전 %.1f시간" % (target.spec.orbit.period_s/3600.0) if system.planet_orbits else "   ·   공전 꺼짐"
	return info

func _draw() -> void:
	if not visible or not chrome or not chrome.visible or size.x <= 0.0 or size.y <= 0.0:
		return
	var title: String = Labels.body_name(target)
	var details := _details()
	if chart:
		title = "항성계 지도"
		details = "항성이나 행성을 클릭해 가까이 보기"
		if not system.planet_orbits or system.planets.is_empty():
			details += "   ·   행성 공전 꺼짐"
		_draw_map()
	_caption(Vector2(292,54), title, 27)
	_caption(Vector2(292,85), details, 17, MUTED)
	var hint := "드래그 회전     휠 확대·축소     ← → 천체 선택     R 시점 초기화     Space 재생·정지     H 화면 숨김"
	var width := ThemeDB.fallback_font.get_string_size(hint,HORIZONTAL_ALIGNMENT_LEFT,-1,16).x
	_caption(Vector2((size.x+SIDEBAR-width)/2,size.y-22),hint,16,MUTED)

func _trace_orbits() -> void:
	# Planet motion only moves markers. Reproject the paths on camera changes.
	if trace_camera == view.transform and trace_size == size:
		return
	trace_camera = view.transform
	trace_size = size
	var star: Vector3 = system.get_child(0).global_position
	for path in system.planets:
		var line := PackedVector2Array()
		for i in 145:
			var point: Vector3 = star + path.radial.rotated(path.axis,TAU*i/144.0)
			line.append(view.unproject_position(point))
		traces[path.body] = line

func _label_box(at: Vector2, taken: Array[Rect2]) -> Rect2:
	var area := Rect2(SIDEBAR+12,94,size.x-SIDEBAR-24,size.y-220)
	# Try both sides of the marker before moving away from its latitude.
	for dy in [0,-30,30,-60,60,-90,90,-120,120,-150,150]:
		for dx in [20,-110]:
			var box := Rect2(at+Vector2(dx,dy-13),Vector2(90,26))
			if area.encloses(box) and not taken.any(func(r): return r.intersects(box.grow(2))):
				return box
	return Rect2()

func _draw_map() -> void:
	if system.planet_orbits:
		_trace_orbits()
		for body in traces:
			draw_polyline(traces[body],Color(COLORS[body.spec.kind],0.52),1.5,true)
	markers.clear()
	var taken: Array[Rect2] = []
	for body in system.get_children():
		if body.spec.kind != "moon":
			taken.append(Rect2(view.unproject_position(body.global_position)-Vector2.ONE*13,Vector2.ONE*26))
	for body in system.get_children():
		var kind: String = body.spec.kind
		if kind == "moon":
			continue
		var color: Color = COLORS[kind]
		var at := view.unproject_position(body.global_position)
		draw_arc(at,13,0,TAU,40,color,2.0,true)
		var title: String = Labels.body_name(body)
		var box := _label_box(at,taken)
		markers[body] = box
		if not box.has_area():
			continue
		taken.append(box)
		var end := box.get_center()
		end.x = box.position.x if end.x > at.x else box.end.x
		draw_line(at.direction_to(end)*13+at, end, color, 1.0, true)
		draw_rect(box,Color("091625d9"))
		_caption(box.position + Vector2(7,19),title,16,color)
