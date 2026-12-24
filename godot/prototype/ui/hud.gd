extends RefCounted
const Labels := preload("res://ui/labels.gd")

static func label(fs: int) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", fs)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 5)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

static func weapon_groups(weapons: Array) -> Array:
	var by := {}
	for w in weapons:
		var n := "%s %s" % [Labels.ko("turret" if w.turret else "fixed"), Labels.ko(w.kind)]
		if not by.has(n):
			by[n] = []
		by[n].append(w)
	var groups := []
	for n in by:
		groups.append([n, by[n]])
	return groups

static func flight(p, catalog: Array, pick: int, arms: Array, watching, orbits: bool,
		sound: bool, speed: float, paused: bool) -> String:
	if not is_instance_valid(p):
		return ""
	var e: Array = catalog[pick]
	var s := "%s   %s, %s   길이 %.0f m   (%d / %d, N B로 바꾸기)" % [String(p.file).get_basename(), Labels.ko(e[0]), Labels.ko(e[1]),
			p.length, pick + 1, catalog.size()]
	var actual_speed: float = p.flight_velocity.length() * (-1.0 if p.speed < 0.0 else 1.0)
	s += "\n속도 %.0f / %.0f m/s   스로틀 %+.0f%%   방위 %03.0f°   높이 %+.0f m" % [actual_speed, p.stats.speed,
			p.stick.z * 100.0, fposmod(-rad_to_deg(p.yaw), 360.0), p.position.y]
	if p.approach_assist:
		s += "   천체 접근 감속"
	if watching and watching.is_visible_in_tree():
		var body = watching
		var label := Labels.body_name(body)
		if body.spec.kind == "star":
			label += " %d K" % body.spec.temperature_k
		elif body.spec.kind == "moon":
			if body.spec.has("material"):
				label += " (%s)" % Labels.MOON_NAMES[body.spec.material]
		else:
			if orbits and body.has_surface() and body.spec.has("orbit"):
				label += "   공전 주기 %.1f시간" % (body.spec.orbit.period_s/3600.0)
		s += "\n관찰 중   %s   표면까지 %.2f km" % [label, (p.position.distance_to(body.position)-body.radius_m)/1000.0]
	var parts := PackedStringArray()
	for g in arms:
		var ready := 0
		for w in g[1]:
			if float(w.cool) <= 0.0:
				ready += 1
		parts.append("%s %d/%d" % [g[0], ready, (g[1] as Array).size()])
	s += "\n무기 (준비/전체): %s   %s%s" % [", ".join(parts) if not parts.is_empty() else "없음",
			"수동 사격" if p.manual else "자동 사격", "" if sound else "   소리 끔"]
	if p._has_target():
		var t = p.target
		s += "\n과녁: %s %s, %.0f m, 체력 %.0f%%%s" % [Labels.ko(t.role), String(t.file).get_basename(), p.position.distance_to(t.position),
				t.hp / t.hp_max * 100.0, "" if p.position.distance_to(t.position) <= p.reach else "  (사거리 밖)"]
	elif p.armed():
		s += "\n과녁: %.0f m 안에 없음" % (p.reach * 1.15)
	else:
		s += "\n무기가 없는 배예요"
	if speed != 1.0:
		s += "   %s배속" % str(speed)
	if paused:
		s += "   일시정지"
	return s

static func stats(shots: int) -> String:
	return "%d fps   그리기 호출 %d   삼각형 %d천   객체 %d   날아가는 탄 %d" % [Engine.get_frames_per_second(),
				Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
				roundi(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1000.0),
				Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME), shots]
