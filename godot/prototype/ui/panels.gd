extends RefCounted

static func content(p: PanelContainer) -> VBoxContainer:
	p.set_anchors_preset(Control.PRESET_CENTER)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BOTH
	p.theme = Theme.new()
	p.theme.default_font_size = 22
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.06, 0.09, 0.92)
	sb.set_corner_radius_all(8)
	sb.set_content_margin_all(24)
	p.add_theme_stylebox_override("panel", sb)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 12)
	p.add_child(box)
	return box

static func title(box: Container, t: String) -> void:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", 30)
	box.add_child(l)

static func results(lines: PackedStringArray, restart: Callable, leave: Callable) -> PanelContainer:
	var panel := PanelContainer.new()
	var box := content(panel)
	title(box, lines[0])
	for i in range(1, lines.size()):
		var l := Label.new()
		l.text = lines[i]
		l.add_theme_font_size_override("font_size", 18)
		box.add_child(l)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var again := Button.new()
	again.text = "다시 하기"
	again.pressed.connect(restart)
	row.add_child(again)
	var back := Button.new()
	back.text = "메뉴"
	back.pressed.connect(leave)
	row.add_child(back)
	box.add_child(row)
	return panel
