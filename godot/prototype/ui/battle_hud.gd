extends Control
# Passive instruments. The overlay owns world-space markers and main owns all input.
const Status := preload("res://ui/battle_status.gd")
const Labels := preload("res://ui/labels.gd")
const Groups := preload("res://ui/contact_groups.gd")
const SIDE := [Color("72dbff"), Color("ff955a")]
const INK := Color("f3f8ff")
const MUTED := Color("a9bfd2")
const AMBER := Color("ffce78")
const PANEL := Color("081420ee")
const LINE := Color("2a4155")
const WIDTH := 316.0
const MARGIN := 16.0
const MAX_ROWS := 5

var fleets := []
var detail := {}
var clock_text := ""
var camera_text := ""
var pace := ""
var watching := false
var stopped := false
var audible := true
var occupied: Array[Rect2] = []
var _dock_right := false

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	resized.connect(_layout)

func reset() -> void:
	hide()
	_dock_right = false
	camera_text = ""
	detail = {}
	fleets.clear()
	occupied.clear()

func refresh(game, hovered) -> void:
	var sides := []
	for side in 2:
		sides.append(Status.fleet(game.side_ko[side], game.ships[side], game.start_count[side]))
	var readout := {} if game.watch else Status.inspect_ships(game.selected, hovered)
	var clock := Labels.clock(game.time)
	var camera := Labels.camera(game.tracking, game.watch)
	var rate := "%s×" % str(game.speed)
	# The camera can move while every value in the inspector stays the same.
	var right := not readout.is_empty() and _avoid_subjects(game, hovered, readout)
	if sides == fleets and detail == readout and clock == clock_text and pace == rate \
			and game.watch == watching and game.paused == stopped and camera == camera_text and game.sound == audible \
			and right == _dock_right:
		return
	_dock_right = right
	fleets = sides
	detail = readout
	clock_text = clock
	camera_text = camera
	pace = rate
	watching = game.watch
	stopped = game.paused
	audible = game.sound
	_layout()

func _inspector_rect(data: Dictionary, right: bool) -> Rect2:
	var rows := clampi(data.weapons.size(), 1, MAX_ROWS) if data.single else ceili(data.types.size() / 2.0)
	var height := (202 if data.single else 176) + 24 * rows
	return Rect2(size.x - MARGIN - WIDTH if right else MARGIN, size.y - 62 - height, WIDTH, height)

func _avoid_subjects(game, hovered, data: Dictionary) -> bool:
	var cam: Camera3D = game.camrig.cam
	var focal := size.y * 0.5 / tan(deg_to_rad(cam.fov) * 0.5)
	# Leave a wider return margin so a ship on the edge cannot flip the
	# panel back and forth. If both corners are busy keep the current side.
	var left := _inspector_rect(data, false).grow(28.0 if _dock_right else 6.0)
	var right := _inspector_rect(data, true).grow(6.0 if _dock_right else 28.0)
	var subjects: Array = game.selected
	if subjects.is_empty():
		subjects = [hovered]
	elif subjects.size() == 1:
		var lead = subjects[0]
		if game.tracking.opponent != null:
			subjects = [lead, game.tracking.opponent]
		elif lead.ordered_target and lead._has_target():
			subjects = [lead, lead.target]
	var blocked_left := false
	var blocked_right := false
	for ship in subjects:
		if cam.is_position_behind(ship.position):
			continue
		var point := cam.unproject_position(ship.position)
		var hull := Groups.hull_rect(ship, cam, point, focal).grow_side(SIDE_BOTTOM, 10)
		blocked_left = blocked_left or left.intersects(hull)
		blocked_right = blocked_right or right.intersects(hull)
		if blocked_left and blocked_right:
			return _dock_right
	return blocked_left

func _layout() -> void:
	occupied.clear()
	if fleets.is_empty():
		return
	occupied.append(Rect2(MARGIN, MARGIN, WIDTH, 72))
	occupied.append(Rect2(size.x - MARGIN - WIDTH, MARGIN, WIDTH, 72))
	var width_top := 392 if watching else 294
	occupied.append(Rect2(roundf(size.x * 0.5) - width_top / 2.0, MARGIN, width_top, 46 if camera_text.is_empty() else 76))
	if not detail.is_empty():
		occupied.append(_inspector_rect(detail, _dock_right))
	if not watching:
		# Keep the bottom centre open for the rear row of the starting fleet.
		for hint in [Labels.COMMAND_HELP, Labels.CAMERA_HELP]:
			var width := ceilf(get_theme_default_font().get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x) + 26
			var x := MARGIN if hint == Labels.COMMAND_HELP else size.x - MARGIN - width
			occupied.append(Rect2(x, size.y - 52, width, 36))
	queue_redraw()

func _draw() -> void:
	if occupied.is_empty():
		return
	for side in 2:
		_fleet(occupied[side], fleets[side], SIDE[side])
	_clock(occupied[2])
	if not watching:
		_hint(occupied[-2], Labels.COMMAND_HELP)
		_hint(occupied[-1], Labels.CAMERA_HELP)
	if not detail.is_empty():
		_inspector(occupied[3])

func _hint(rect: Rect2, text: String) -> void:
	draw_rect(rect, PANEL)
	draw_rect(rect, LINE, false, 1.0)
	_text(rect.position + Vector2(13, 23), text, 14, MUTED, rect.size.x - 24)

# Text coordinates are local to the instrument. Bound the width even for a
# custom pack with a long file name or unusually large statistics.
func _text(at: Vector2, text: String, px: int, color: Color, width: float, right := false) -> void:
	var align := HORIZONTAL_ALIGNMENT_RIGHT if right else HORIZONTAL_ALIGNMENT_LEFT
	draw_string(get_theme_default_font(), at, text, align, width, px, color)

func _panel(rect: Rect2, accent: Color) -> void:
	var p := rect.position
	var w := rect.size.x
	var h := rect.size.y
	var border := PackedVector2Array([p, p+Vector2(w,0), p+Vector2(w,h-10), p+Vector2(w-10,h), p+Vector2(0,h), p])
	draw_colored_polygon(border, PANEL)
	draw_polyline(border, LINE, 1.0, true)
	draw_rect(Rect2(p, Vector2(3, h)), accent)

func _meter(p: Vector2, width: float, fraction: float, color: Color) -> void:
	draw_rect(Rect2(p, Vector2(width, 5)), LINE)
	if fraction > 0.0:
		draw_rect(Rect2(p, Vector2(roundf(width * fraction), 5)), color)
	for i in range(1, 10):
		draw_rect(Rect2(p + Vector2(roundf(width * i / 10.0), 0), Vector2(2, 5)), PANEL)

func _fleet(rect: Rect2, data: Dictionary, accent: Color) -> void:
	_panel(rect, accent)
	var p := rect.position
	# A small flight of three chevrons in the side colour.
	for offset in [Vector2(0, -6), Vector2(-9, 5), Vector2(9, 5)]:
		var c: Vector2 = p + Vector2(35, 32) + offset
		draw_colored_polygon(PackedVector2Array([c+Vector2(0,-8), c+Vector2(7,6), c+Vector2(0,3), c+Vector2(-7,6)]), accent)
	_text(p+Vector2(62,27), data.name, 17, INK, 158)
	_text(p+Vector2(62,48), "무장 %d척" % data.armed, 14, accent, 154)
	_text(p+Vector2(212,40), str(data.alive), 27, INK, 46, true)
	_text(p+Vector2(263,40), "/ %d" % data.initial, 15, MUTED, 44)
	_meter(p+Vector2(18,57), WIDTH-36, float(data.alive) / maxi(1,data.initial), accent)

func _clock(rect: Rect2) -> void:
	var p := rect.position
	var color := AMBER if stopped else INK
	draw_rect(rect, PANEL)
	draw_rect(rect, LINE, false, 1.0)
	var w := rect.size.x
	_text(p+Vector2(16,29), "관전" if watching else "지휘", 15, MUTED, 42)
	_text(p+Vector2(68,31), clock_text, 22, color, 80)
	_text(p+Vector2(w * 0.5,29), "M  소리 켬" if audible else "M  소리 끔", 14, MUTED if audible else AMBER, 74)
	_text(p+Vector2(w - 78,29), "일시정지" if stopped else pace, 15, color, 62, true)
	if not camera_text.is_empty():
		draw_rect(Rect2(p+Vector2(12,44), Vector2(w-24,1)), LINE)
		var accent := Color("77e5cb")
		draw_arc(p+Vector2(22,60), 6.0, 0.0, TAU, 24, accent, 1.5, true)
		draw_circle(p+Vector2(22,60), 2.0, accent)
		_text(p+Vector2(37,65), camera_text, 14, accent, 168)
		if watching:
			_text(p+Vector2(205,65), "클릭 추적   C 교전   V 자동", 13, MUTED, w-221, true)

func _inspector(rect: Rect2) -> void:
	var accent: Color = SIDE[detail.side]
	_panel(rect, accent)
	var p := rect.position + Vector2(18, 0)
	var title := "선택 함대"
	var subtitle := ""
	var state := ""
	if detail.single:
		title = "%s  %s" % [detail.faction, detail.role]
		subtitle = "%s   ·   %d m" % [detail.design, detail.length]
		state = "선택" if detail.selected else ("아군" if detail.side == 0 else "적군")
	else:
		subtitle = "무장 %d척   ·   비무장 %d척" % [detail.armed, detail.count - detail.armed]
		state = "%d척" % detail.count
	_text(p+Vector2(0,29), title, 19, INK, 216)
	_text(p+Vector2(216,28), state, 15, accent, 64, true)
	_text(p+Vector2(0,51), subtitle, 14, MUTED, 280)
	var hp: Dictionary = detail.health
	var color := Color("ff786a") if hp.percent < 30 else (AMBER if hp.percent < 60 else Color("68e1be"))
	_text(p+Vector2(0,80), "선체  %d%%" % hp.percent, 15, color, 110)
	_text(p+Vector2(110,80), "%d / %d" % [hp.hp, hp.maximum], 14, INK, 170, true)
	_meter(p+Vector2(0,89), 280, hp.percent * 0.01, color)
	if detail.single:
		_ship(p, accent)
	else:
		_squad(p, accent)

func _ship(p: Vector2, accent: Color) -> void:
	_text(p+Vector2(0,120), "%s   ·   %d m/s" % [detail.order, detail.speed], 15, INK, 148)
	var armed: bool = not detail.weapons.is_empty()
	_text(p+Vector2(148,120), "최대 사거리 %d m" % detail.reach if armed else "비무장", 14, MUTED, 132, true)
	_text(p+Vector2(0,145), "표적" if armed else "인근 적", 14, MUTED, 50)
	var target := "없음"
	if not detail.target.is_empty():
		target = "%s  %d m" % [detail.target, detail.distance]
		if armed:
			target += "   ·   사거리 내" if detail.in_range else "   ·   사거리 밖"
	_text(p+Vector2(50,145), target, 14, accent if detail.in_range else INK, 230, true)
	draw_rect(Rect2(p+Vector2(0,160), Vector2(280,1)), LINE)
	_text(p+Vector2(0,183), "무장", 14, MUTED, 90)
	if not armed:
		_text(p+Vector2(0,207), "탑재 무기 없음", 15, INK, 280)
		return
	_text(p+Vector2(145,183), "준비 / 전체", 13, MUTED, 135, true)
	for i in mini(detail.weapons.size(), MAX_ROWS):
		var row: Dictionary = detail.weapons[i]
		var line := p + Vector2(0,207 + i*24)
		if i == MAX_ROWS-1 and detail.weapons.size() > MAX_ROWS:
			_text(line, "그 외 무장 %d종" % (detail.weapons.size() - i), 14, MUTED, 280)
			break
		_text(line, row.name, 15, INK, 160)
		_text(line+Vector2(172,0), "%d / %d" % [row.ready, row.total], 15, accent if row.ready else MUTED, 108, true)

func _squad(p: Vector2, accent: Color) -> void:
	var x := 0
	for order in Status.ORDERS:
		_text(p+Vector2(x,122), Status.ORDERS[order], 14, MUTED, 42)
		_text(p+Vector2(x+40,122), str(detail.orders[order]), 16, accent, 34)
		x += 100
	draw_rect(Rect2(p+Vector2(0,138), Vector2(280,1)), LINE)
	_text(p+Vector2(0,160), "함종별 편성", 14, MUTED, 200)
	var i := 0
	for role in detail.types:
		var line := p + Vector2((i%2)*150, 184 + floori(i/2.0)*24)
		_text(line, role, 15, INK, 98)
		_text(line+Vector2(98,0), str(detail.types[role]), 15, accent, 32, true)
		i += 1
