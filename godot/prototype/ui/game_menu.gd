extends PanelContainer
const Labels := preload("res://ui/labels.gd")
const Panels := preload("res://ui/panels.gd")

signal flight_requested
signal battle_requested

var ship_choice: OptionButton
var _about: Label                # the menu's lines that name the sides
var _about_ships := ""
var _targets_box: CheckBox

func configure(game) -> void:
	var box := Panels.content(self)
	box.add_theme_constant_override("separation", 8)
	Panels.title(box, "shipkit 함대전 (시제품)")
	var n := 0
	for r in game.kinds:
		for l in game.kinds[r]:
			n += game.kinds[r][l].size()
	_about = Label.new()
	_about_ships = "배 %d종, 함종 %d가지 (%s)" % [n, game.kinds.size(), game.PACK]
	box.add_child(_about)
	var mrow := HBoxContainer.new()
	var ml := Label.new()
	ml.text = "세력"
	mrow.add_child(ml)
	var mo := OptionButton.new()
	var ups: Array = game.MATCHUPS.duplicate(true)
	if not game.side_looks in ups:
		ups.append(game.side_looks.duplicate(true))          # as --player / --enemy asked
	for m in ups:
		mo.add_item("%s 대 %s" % [Labels.side_ko(m[0]), Labels.side_ko(m[1])])
	mo.select(ups.find(game.side_looks))
	mo.item_selected.connect(func(i):
		game.side_looks = ups[i].duplicate(true)
		game._name_sides()
		_update_sides(game))
	mrow.add_child(mo)
	box.add_child(mrow)
	var row := HBoxContainer.new()
	var l := Label.new()
	l.text = "전투 크기"
	row.add_child(l)
	var opt := OptionButton.new()
	opt.add_item("작은 판: 25 대 25")
	opt.add_item("큰 판: 50 대 50")
	opt.select(game.SIZES.find(game.size))
	opt.item_selected.connect(func(i): game.size = game.SIZES[i])
	row.add_child(opt)
	box.add_child(row)
	var aa := HBoxContainer.new()
	var al := Label.new()
	al.text = "안티에일리어싱 (MSAA)"
	aa.add_child(al)
	var ao := OptionButton.new()
	for c in game.MSAA:
		ao.add_item("%dx" % c if c > 0 else "끔")
	ao.select(maxi(0, game.MSAA.find(game.msaa)))
	ao.item_selected.connect(func(i): game.msaa = game.MSAA[i])
	aa.add_child(ao)
	box.add_child(aa)
	_check(box, "배 불빛 (플레어)", game.lights, func(v): game.lights = v)
	_check(box, "해 그림자", game.shadows, func(v): game.shadows = v)
	if game._backdrop_ready():
		_sky_options(box, game)
	_check(box, "구경하기: 컴퓨터가 양쪽을 다 맡아요", game.watch, func(v): game.watch = v)
	var go := Button.new()
	go.text = "전투 시작"
	go.pressed.connect(battle_requested.emit)
	box.add_child(go)
	box.add_child(HSeparator.new())
	var tf := Label.new()
	tf.text = "시험 비행: 배 한 척을 직접 몰아 봐요 (전투 없음)"
	box.add_child(tf)
	var frow := HBoxContainer.new()
	frow.add_theme_constant_override("separation", 12)
	ship_choice = OptionButton.new()
	ship_choice.name = "ShipChoice"
	ship_choice.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for e in game.catalog:
		var file: String = e[2][0]
		var nw := (game.info.get(file, {}).get("weapons", []) as Array).size()
		ship_choice.add_item("%s   %s, %s, 무기 %d" % [file.get_basename(), Labels.ko(e[0]), Labels.ko(e[1]), nw])
	if not game.catalog.is_empty():
		ship_choice.select(game.pick)
	ship_choice.item_selected.connect(func(i): game.pick = i)
	frow.add_child(ship_choice)
	var fly := Button.new()
	fly.text = "  비행  "
	fly.pressed.connect(flight_requested.emit)
	frow.add_child(fly)
	box.add_child(frow)
	_targets_box = _check(box, "", game.targets_on, func(v): game.targets_on = v)
	_update_sides(game)

func _sky_options(box: VBoxContainer, game) -> void:
	var sky_row := HBoxContainer.new()
	box.add_child(sky_row)
	var rate := OptionButton.new()
	rate.name = "SkySpeed"
	for title in ["천체 정지", "느리게 0.5×", "기본 1×", "빠르게 2×"]:
		rate.add_item(title)
	rate.select(game.SKY_RATES.find(game.sky_speed))
	rate.item_selected.connect(func(i): game.sky_speed = game.SKY_RATES[i])
	rate.disabled = not game.sky or not game.bodies or not game.bodies.moving
	var toggle := _check(sky_row, "우주 배경과 행성", game.sky, func(v):
		game.sky = v
		game._set_sky(v)
		rate.disabled = not v or not game.bodies or not game.bodies.moving)
	toggle.name = "SkyToggle"
	sky_row.add_child(rate)
	var flash := _check(sky_row,"번개",game.lightning,game._set_lightning)
	flash.name = "SkyLightning"
	flash.disabled = not game.sky or not game._has_storms()
	toggle.toggled.connect(func(v): flash.disabled = not v or not game._has_storms())
	var orbit := _check(sky_row,"행성 공전",game.planet_orbits,func(v):
		game.planet_orbits = v
		if game.bodies:
			game.bodies.planet_orbits = v
			game.bodies.seek(game.bodies.elapsed))
	orbit.name = "PlanetOrbits"
	orbit.disabled = not game.sky or not game.bodies or game.bodies.planets.is_empty()
	toggle.toggled.connect(func(v): orbit.disabled = not v or not game.bodies or game.bodies.planets.is_empty())

func _check(box: Container, t: String, on: bool, f: Callable) -> CheckBox:
	var c := CheckBox.new()
	c.text = t
	c.button_pressed = on
	c.toggled.connect(f)
	box.add_child(c)
	return c

func _update_sides(game) -> void:
	var cols := []
	for i in 2:
		cols.append("·".join(PackedStringArray(game.side_looks[i].map(func(l): return String(Labels.SHOT_KO.get(l, ""))))))
	_about.text = "%s\n나는 %s(%s 탄), 컴퓨터는 %s(%s 탄)예요." % [_about_ships, game.side_ko[0], cols[0], game.side_ko[1], cols[1]]
	if _targets_box:
		_targets_box.text = "과녁 배 (멈춰 서서 쏘지 않는 %s 배 셋)" % game.side_ko[1]
