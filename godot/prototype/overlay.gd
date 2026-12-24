extends Control
# Project contacts, player orders and flight sights onto the same canvas.

const Groups := preload("res://ui/contact_groups.gd")
const Markers := preload("res://ui/marker_textures.gd")
const Guides := preload("res://ui/order_guides.gd")
const ICON_PX := 10.0
const OUTLINE := Color(0.012, 0.022, 0.044, 0.9)
const SIDE := [Color(0.45, 0.85, 1.0), Color(1.0, 0.5, 0.25)]
const Icons := preload("res://ui/contact_icons.gd")

var game: Node
var hovered = null
var _icons := Icons.new(SIDE, OUTLINE)
var _dots := [Markers.dot(OUTLINE, SIDE[0], false), Markers.dot(OUTLINE, SIDE[1], false)]
var _selected_dot := Markers.dot(OUTLINE, Color.WHITE, true)

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)

func _draw() -> void:
	if game == null or game.camrig == null:
		return
	var cam: Camera3D = game.camrig.cam
	var vh := get_viewport_rect().size.y
	var k := vh * 0.5 / tan(deg_to_rad(cam.fov) * 0.5)          # pixels per metre at 1 m
	var cp := cam.global_position
	var taken := []
	if game.battle_hud.visible:
		taken.append_array(game.battle_hud.occupied)
	for control in [game.hud, game.stats_label, game.help]:
		if control.is_visible_in_tree():
			taken.append(control.get_global_rect())
	var selection: Array = game.selected if game.running and not game.watch and game.result == "" else []
	if game.dragging:
		var rect: Rect2 = game.drag_rect()
		selection = game.box_selection(rect, game.drag_add)
		Guides.draw_selection(self, rect, selection.size(), game.drag_add, taken)
	var guides := Guides.new([] if game.dragging else selection)
	guides.draw_routes(self, cam, k, taken)
	var targets := guides.attacks
	var pl = game.pilot                   # test flight: the flown ship's target
	if pl != null and is_instance_valid(pl) and pl._has_target():
		targets = {pl.target:true}
		_edge_arrow(cam, pl.target.position, Color(1, 0.3, 0.2))
	_draw_contacts(cam, k, targets, selection, taken, guides)
	for t in targets:
		if cam.is_position_behind(t.position):
			continue
		var px: float = t.radius * k / maxf(cp.distance_to(t.position), 0.1)
		var sp := cam.unproject_position(t.position)
		var r := maxf(px * 1.15, 9.0)
		if game.flight:
			_bracket(sp, r, Color(1, 0.25, 0.2), 2.0)
			r += 5.0
		else:
			r = Guides.radius(t, cam, k)
			Guides.reticle(self, sp, r)
			r += 9.0
		_bar(sp + Vector2(0, r), maxf(px * 1.6, 26.0), t)
	if game.flight and game.pilot != null and is_instance_valid(game.pilot) and game.pilot.manual and not game.auto:
		_sights(cam)

func _draw_contacts(cam: Camera3D, k: float, targets: Dictionary, selection: Array, taken: Array, guides: Guides) -> void:
	var screen := get_viewport_rect()
	var visible_area := screen.grow(60.0)
	var labels := []
	var highlighted := []
	var dense := selection.size() > Guides.MAX_ROUTES
	for side in 2:
		var contacts := []
		for sh in game.ships[side]:
			if cam.is_position_behind(sh.position):
				continue
			var p := cam.unproject_position(sh.position)
			if not visible_area.has_point(p):
				continue
			var px: float = sh.radius * k / maxf(cam.global_position.distance_to(sh.position), 0.1)
			var selected := selection.has(sh)
			# Reserve visible hulls even when they have no selection bracket.
			if px >= ICON_PX or sh == game.pilot:
				taken.append(Groups.hull_rect(sh, cam, p, k))
			if sh == game.pilot:
				# Keep the actual exhaust visible in the gap between the corners.
				if px < 18.0:
					var c: Color = SIDE[0]
					c.a = 1.0 - smoothstep(10.0, 18.0, px)
					_bracket(p, maxf(px * 1.35, 11.0), c, 1.5)
					taken.append(Rect2(p - Vector2(24,24), Vector2(48,48)))
				continue
			var focus: bool = sh == hovered or targets.has(sh) or (selected and selection.size() == 1) or game.tracking.highlighted(sh)
			if focus or (selected and px >= ICON_PX):
				var half := maxf(px * 1.15, 14.0)
				var pad := 5.0 if guides.attacks.has(sh) else 0.0
				taken.append(Rect2(p, Vector2.ZERO).grow(half + pad).grow_side(SIDE_BOTTOM, 10))
			if px < ICON_PX and screen.has_point(p):
				# Hover and orders must not split a group or change its count.
				var item := {"ship":sh, "point":p, "selected":selected, "focus":focus, "radius":px}
				contacts.append(item)
				if focus:
					highlighted.append(item)
			else:
				_draw_single(p, sh, px, selected, targets.has(sh), dense)
		for members in Groups.group(contacts):
			if members.size() == 1:
				var item: Dictionary = members[0]
				if not item.focus:
					_draw_single(item.point, item.ship, item.radius, item.selected, false, dense)
					taken.append(Rect2(item.point - Vector2(7,7), Vector2(14,14)))
			else:
				for item in members:
					taken.append(Rect2(item.point - Vector2(3,3), Vector2(6,6)))
				labels.append(members)
	guides.draw_captions(self, cam, k, taken)
	for members in labels:
		_draw_group(members, screen, taken)
	for item in highlighted:
		_draw_single(item.point, item.ship, item.radius, item.selected, targets.has(item.ship), dense)

func _draw_single(p: Vector2, sh, px: float, selected: bool, target: bool, dense: bool) -> void:
	if px < ICON_PX:
		_icon(p, sh, selected)
	if not target and (selected or sh == hovered or game.tracking.highlighted(sh)):
		var compact: bool = dense and selected and sh != hovered and px < ICON_PX
		var r := maxf(px * 1.15, 7.0 if compact else 9.0)
		var c: Color = SIDE[sh.side]
		_bracket(p, r, c if selected else c.lerp(Color.WHITE, 0.4), 2.0 if selected and not compact else 1.0)
		# Healthy small ships otherwise form one green stripe across a fleet.
		if not compact or sh.hp < sh.hp_max:
			_bar(p + Vector2(0, r + 5.0), maxf(px * 1.6, 14.0 if compact else 26.0), sh)

func _draw_group(members: Array, screen: Rect2, taken: Array) -> void:
	var bounds := Rect2(members[0].point, Vector2.ZERO)
	var side: int = members[0].ship.side
	var c: Color = SIDE[side]
	var selected := 0
	for item in members:
		bounds = bounds.expand(item.point)
		if not item.focus:
			var dot: Texture2D = _selected_dot if item.selected else _dots[side]
			draw_texture_rect(dot, Rect2(item.point - Vector2(3, 3), Vector2(6, 6)), false)
		if item.selected:
			selected += 1
	var text := "%d/%d" % [selected, members.size()] if selected else "×%d" % members.size()
	var font := get_theme_default_font()
	var width := ceilf(font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x) + 8.0
	var box := Groups.label_rect(bounds, Vector2(width, 20), screen.grow(-4.0), taken)
	if not box.has_area():
		return
	taken.append(box)
	draw_rect(box, OUTLINE)
	draw_rect(box, c.darkened(0.45), false, 1.0)
	draw_string(font, box.position + Vector2(4, 15), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, c)

# a side's mark: a triangle (fighters, corvettes), a diamond (warships), a circle (civil ships)
func _icon(p: Vector2, sh, sel: bool) -> void:
	draw_mesh(_icons.icon(sh.role, sh.side, sel), null, Transform2D(0.0, p))

func _bracket(p: Vector2, r: float, c: Color, w: float) -> void:
	var l := maxf(4.0, r * 0.4)
	var segments := PackedVector2Array()
	for sx in [-1.0, 1.0]:
		for sy in [-1.0, 1.0]:
			var corner := p + Vector2(sx * r, sy * r)
			segments.append(corner)
			segments.append(corner - Vector2(sx * l, 0))
			segments.append(corner)
			segments.append(corner - Vector2(0, sy * l))
	draw_multiline(segments, c, w)

func _bar(p: Vector2, w: float, sh) -> void:
	var f: float = clampf(sh.hp / sh.hp_max, 0.0, 1.0)
	var r := Rect2(p - Vector2(w * 0.5, 0), Vector2(w, 4))
	draw_rect(r, Color(0, 0, 0, 0.6), true)
	var c := Color(0.35, 1.0, 0.45).lerp(Color(1.0, 0.25, 0.15), 1.0 - f) if f < 1.0 else Color(0.35, 1.0, 0.45)
	draw_rect(Rect2(r.position, Vector2(w * f, 4)), c, true)

# test flight, manual fire: a ring round the mouse (red over an enemy) and a small cross where the nose points
func _sights(cam: Camera3D) -> void:
	var pl = game.pilot
	var ahead: Vector3 = pl.position - pl.basis.z * maxf(pl.reach, 300.0)
	if not cam.is_position_behind(ahead):
		var a := cam.unproject_position(ahead)
		var g := Color(0.5, 1.0, 0.6, 0.8)
		draw_line(a - Vector2(7, 0), a - Vector2(2, 0), g, 1.5)
		draw_line(a + Vector2(2, 0), a + Vector2(7, 0), g, 1.5)
		draw_line(a - Vector2(0, 7), a - Vector2(0, 2), g, 1.5)
		draw_line(a + Vector2(0, 2), a + Vector2(0, 7), g, 1.5)
	var m: Vector2 = game.mouse
	var c := Color(1, 0.3, 0.25, 0.95) if hovered != null else Color(1, 1, 1, 0.85)
	draw_arc(m, 11.0, 0, TAU, 24, c, 1.5)
	for d in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)]:
		draw_line(m + d * 14.0, m + d * 20.0, c, 1.5)
	if pl.trigger:
		draw_circle(m, 2.5, c)

# a point off screen (or behind the camera): an arrow at the window's edge pointing the way to it
func _edge_arrow(cam: Camera3D, p: Vector3, c: Color) -> void:
	var vr := get_viewport_rect()
	var behind := cam.is_position_behind(p)
	var sp := cam.unproject_position(p)
	if not behind and vr.grow(-20.0).has_point(sp):
		return
	var mid := vr.size * 0.5
	var d := sp - mid
	if behind:
		d = -d                              # a point behind projects mirrored through the middle
	if d.length() < 1.0:
		d = Vector2(0, 1)
	var room := mid - Vector2(34, 34)
	var s := minf(room.x / maxf(absf(d.x), 1e-3), room.y / maxf(absf(d.y), 1e-3))
	var at := mid + d * s
	var u := d.normalized()
	var n := Vector2(-u.y, u.x)
	draw_colored_polygon(PackedVector2Array([at + u * 12.0, at - u * 6.0 + n * 8.0, at - u * 6.0 - n * 8.0]), c)

func set_hover(sh) -> void:
	hovered = sh
