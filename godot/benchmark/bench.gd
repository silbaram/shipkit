extends Node3D
# shipkit frame benchmark. `python shipkit.py bench` puts this scene, the shipkit add-on, the light example
# (ship_lights.gd) and a game pack of ships (ships/game) into one Godot project; open it, press Run (F5), press Start.
#
# A fleet of 50/100/200 ships (every kind in ships/game in turn, a seeded jittered grid, all facing -Z) is measured in
# four camera passes, each a short warm-up and then `seconds` of orbiting:
#   far     1200 m beyond the fleet's edge: every ship its far mesh (a ship switches at ~15 x its length),
#   mid     300 m beyond the edge: ships over ~20 m on their LODs, smaller ones far meshes,
#   near    100 m beyond the edge: LOD0 up front, fighters far at the back,
#   inside  flying between the fleet's layers (ships 20-130 m away, flares and shadows close up).
# Before the passes the camera visits each pass once unmeasured, so shaders compile there (shown as "warm-up").
# The space backdrop (on by default; off: a plain dark background) is the one the owner picked: the smooth sky
# (backdrop/space3d.py, space colours, its sun hidden) as a sky shader on six face textures, the ambient light from it,
# and the star system in backdrop/system.json, rendered on pixel grids by sky_body.gd. The sun light comes
# from the star (low on the right; the planets show in the far and mid passes, the star and its glow in mid and near).
# Per pass: frame time (average, median, 95th and 99th percentile, worst; from the wall clock, not the smoothed delta),
# fps, GPU and CPU render time when the driver reports them, draw calls, triangles and objects drawn (per frame).
# The results show on screen with a Copy button and are saved to user://shipkit_bench.txt.
# Anti-aliasing: MSAA off (default), 2x, 4x or 8x on the 3D view, the one kind every renderer has (Compatibility has
# no FXAA/TAA): smooth ship outlines; a game turns it on in Project Settings (rendering/anti_aliasing/quality/msaa_3d).
#
# Command line (after --): --auto starts at once and quits when done; --count=100 --lights=1 --shadows=1 --far=1
# --sky=1 --msaa=0 (0, 2, 4, 8) --seconds=8 --warmup=1.5 --out=<file> --shots=<folder> (a PNG per pass, for checking
# what was drawn).
#   godot --path bench -- --auto --count=200

const COUNTS := [50, 100, 200]
const MSAA := [0, 2, 4, 8]           # samples: Viewport.MSAA_DISABLED, _2X, _4X, _8X in this order
const PASSES := [
	{"name": "far", "edge": 1200.0, "turn": 40.0, "pitch": -12.0},
	{"name": "mid", "edge": 300.0, "turn": 60.0, "pitch": -18.0},
	{"name": "near", "edge": 100.0, "turn": 70.0, "pitch": -22.0},
	{"name": "inside", "edge": 0.0, "turn": 90.0, "pitch": 0.0},
]
const PACK := "res://ships/game"
const LIGHTS := "res://ship_lights.gd"
const RESULTS := "user://shipkit_bench.txt"
const VERSION := 12                # 11: asteroid belts, 12: planetary orbits
const BACKDROP := "res://backdrop"
const FACES := ["front", "back", "left", "right", "top", "bottom"]
const DEFAULT_SUN := Vector3(0.85, 0.15, 0.10)
const SUN_COLOR := Color(1.0, 0.96, 0.9)     # without the backdrop; with it, the star's colour half towards white

var count := 100
var lights := true
var shadows := true
var far := true
var sky := true
var msaa := 0                        # samples, one of MSAA
var seconds := 8.0
var warmup := 1.5
var auto := false
var out_path := ""
var shots := ""

var fleet: Node3D
var cam: Camera3D
var sun: DirectionalLight3D
var env: Environment
var sky_res: Sky
var star_light := SUN_COLOR
var system_label := "off"
var bodies
var ui: Control
var menu: Control
var hud: Label
var report: Control

var kinds: Array[PackedScene] = []
var kind_names: PackedStringArray = []
var centre := Vector3.ZERO
var half := Vector3.ONE           # half the fleet box
var cell := 80.0
var layer_gap_y := 0.0           # a height between two layers of ships (the inside pass flies there)
var load_s := 0.0
var first_frame_ms := 0.0
var prewarm_s := 0.0

var _pass := -1
var _t := 0.0                    # seconds into the current pass
var _last_us := 0
var _frames: PackedFloat64Array = []
var _gpu: PackedFloat64Array = []
var _cpu: PackedFloat64Array = []
var _draws: PackedFloat64Array = []
var _tris: PackedFloat64Array = []
var _objs: PackedFloat64Array = []
var _results: Array[Dictionary] = []
var _hud_t := 0.0
var _shot_done := false
var _warming := false

func _ready() -> void:
	_read_args()
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	Engine.max_fps = 0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_find_kinds()
	_make_world()
	_set_sky(sky)
	_make_ui()
	if auto:
		_start.call_deferred()

func _read_args() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		var k := kv[0]
		var v := kv[1] if kv.size() > 1 else "1"
		match k:
			"auto": auto = true
			"count": count = maxi(1, v.to_int())
			"lights": lights = v != "0"
			"shadows": shadows = v != "0"
			"far": far = v != "0"
			"sky": sky = v != "0"
			"msaa": msaa = v.to_int() if MSAA.has(v.to_int()) else 0
			"seconds": seconds = maxf(0.5, v.to_float())
			"warmup": warmup = maxf(0.0, v.to_float())
			"out": out_path = v
			"shots": shots = v

# --- scene -------------------------------------------------------------------------------------------------------

func _make_world() -> void:
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.008, 0.01, 0.018)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.32, 0.36, 0.46)
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true                      # the flares bloom (ship_lights.gd energy above 1)
	env.glow_hdr_threshold = 1.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.basis = Basis.looking_at(-DEFAULT_SUN.normalized(), Vector3.UP)
	sun.light_energy = 1.6
	sun.light_color = SUN_COLOR
	add_child(sun)
	cam = Camera3D.new()
	cam.fov = 75.0
	cam.near = 0.1
	cam.far = 8000.0
	add_child(cam)
	cam.current = true
	cam.position = Vector3(0, 300, 900)
	cam.look_at(Vector3.ZERO)

func _backdrop_ready() -> bool:
	for f in ["skybox_faces.gdshader", "sky_body.gd", "sky_system.gd", "system.json", "sky/front.png", "sky/params.json", "bodies/star.json"]:
		if not ResourceLoader.exists(BACKDROP.path_join(f)):
			return false
	return true

# The backdrop on or off: the sky as background and ambient light (radiance from a static shader: made once), the
# bodies shown and run, the camera's far plane out to the star. Off: the plain background, ambient colour, sun colour.
func _set_sky(on: bool) -> void:
	on = on and _backdrop_ready()
	if on and sky_res == null:
		var mat := ShaderMaterial.new()
		mat.shader = load(BACKDROP.path_join("skybox_faces.gdshader"))
		for f in FACES:
			mat.set_shader_parameter("f_" + f, load(BACKDROP.path_join("sky/%s.png" % f)))
		sky_res = Sky.new()
		sky_res.sky_material = mat
		var p = (load(BACKDROP.path_join("sky/params.json")) as JSON).data
		if p is Dictionary and p.get("stellar_color", false):
			mat.set_shader_parameter("stellar_color", true)
		if p is Dictionary and p.get("sun") is Dictionary:
			var c: Array = p.sun.color
			star_light = Color(c[0], c[1], c[2])
		_make_bodies()
	env.background_mode = Environment.BG_SKY if on else Environment.BG_COLOR
	env.sky = sky_res if on else null
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY if on else Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_energy = 0.45 if on else 0.55
	sun.light_color = star_light.lerp(Color.WHITE, 0.5) if on else SUN_COLOR
	var direction: Vector3 = bodies.star_direction if on else DEFAULT_SUN.normalized()
	sun.basis = Basis.looking_at(-direction, Vector3.UP)
	cam.far = 600000.0 if on else 8000.0
	if bodies:
		bodies.visible = on
		bodies.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED

func _make_bodies() -> void:
	var system: Script = load(BACKDROP.path_join("sky_system.gd"))
	bodies = system.new()
	bodies.name = "Backdrop"
	add_child(bodies)
	var layout: Dictionary = (load(BACKDROP.path_join("system.json")) as JSON).data
	bodies.configure(layout, star_light)
	system_label = "%s, %d planets, %d moons" % ["default" if layout.seed == null else JSON.stringify(layout.seed),
			layout.planets.size(), bodies.orbits.size()]
	star_light = bodies.star_light

func _find_kinds() -> void:
	var names := PackedStringArray()
	for f in ResourceLoader.list_directory(PACK):          # in exported projects too (imported files are remapped)
		if f.get_extension().to_lower() in ["glb", "gltf"] and not f in names:
			names.append(f)
	names.sort()
	kind_names = names

func _build_fleet() -> void:
	if fleet:
		fleet.free()
	fleet = Node3D.new()
	fleet.name = "Fleet"
	add_child(fleet)
	var t0 := Time.get_ticks_usec()
	if kinds.is_empty():
		for f in kind_names:
			var ps := load(PACK.path_join(f)) as PackedScene
			if ps:
				kinds.append(ps)
	if kinds.is_empty():
		return
	var light_script: Script = load(LIGHTS) if lights and ResourceLoader.exists(LIGHTS) else null
	# every kind in turn, so each role is there about count / kinds times; sizes first, for the grid
	var ships: Array[Node3D] = []
	var lens: PackedFloat64Array = []
	var biggest := 1.0
	for i in count:
		var root := kinds[i % kinds.size()].instantiate() as Node3D
		var ship := _ship_node(root)
		var l := _length(ship) if ship else 10.0
		ships.append(root)
		lens.append(l)
		biggest = maxf(biggest, l)
		if ship and not far:
			_far_off(root, ship)
		if ship and light_script:
			var n := Node3D.new()
			n.name = "Lights"
			n.set_script(light_script)
			n.set("ship", ship)
			root.add_child(n)
	# grid: a few layers of nx x nz cells, a cell 1.25 x the longest ship; seeded, so every run has the same fleet
	cell = biggest * 1.25
	var ny := maxi(1, roundi(pow(count, 1.0 / 3.0) * 0.6))
	var nx := ceili(sqrt(float(count) / ny))
	var cells: Array[Vector3i] = []
	for y in ny:
		for x in nx:
			for z in nx:
				cells.append(Vector3i(x, y, z))
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in range(cells.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var c := cells[i]
		cells[i] = cells[j]
		cells[j] = c
	var lo := Vector3(INF, INF, INF)
	var hi := -lo
	for i in ships.size():
		var c := cells[i]
		var p := Vector3((c.x - (nx - 1) * 0.5) * cell, (c.y - (ny - 1) * 0.5) * cell, (c.z - (nx - 1) * 0.5) * cell)
		var room := maxf(0.0, (cell - lens[i]) * 0.5)
		p += Vector3(rng.randf_range(-room, room), rng.randf_range(-0.15, 0.15) * cell, rng.randf_range(-room, room))
		ships[i].position = p
		ships[i].rotation.y = deg_to_rad(rng.randf_range(-6.0, 6.0))
		fleet.add_child(ships[i])
		lo = lo.min(p - Vector3.ONE * lens[i] * 0.5)
		hi = hi.max(p + Vector3.ONE * lens[i] * 0.5)
	centre = (lo + hi) * 0.5
	half = (hi - lo) * 0.5
	layer_gap_y = (floori(ny / 2.0) - 0.5 - (ny - 1) * 0.5) * cell if ny > 1 else half.y + cell * 0.3
	load_s = (Time.get_ticks_usec() - t0) / 1e6
	sun.shadow_enabled = shadows

func _ship_node(root: Node) -> Node3D:
	for c in root.find_children("*", "Node3D", true, false):
		var x = c.get_meta("extras") if c.has_meta("extras") else null
		if x is Dictionary and int(x.get("shipkit", 0)) == 1:
			return c as Node3D
	return null

func _length(ship: Node3D) -> float:
	if ship is MeshInstance3D and (ship as MeshInstance3D).mesh:
		var s := (ship as MeshInstance3D).mesh.get_aabb().size
		return maxf(s.x, maxf(s.y, s.z))
	return 10.0

# far meshes off: the ship node draws at every distance (its LODs only), as without the add-on's far switch
func _far_off(root: Node, ship: Node3D) -> void:
	(ship as GeometryInstance3D).visibility_parent = NodePath()
	for n in root.find_children("*_FAR", "MeshInstance3D", true, false):
		n.free()

# --- run ---------------------------------------------------------------------------------------------------------

func _start() -> void:
	if kind_names.is_empty():
		_show_text("No ships found in %s.\nRun `python shipkit.py bench` to make this project with ships, then open it\nin the Godot editor once, so it imports them." % PACK)
		if auto:
			get_tree().quit(1)
		return
	menu.visible = false
	_set_sky(sky)
	if bodies:
		bodies.seek(0.0)
	get_viewport().msaa_3d = MSAA.find(msaa) as Viewport.MSAA
	if report:
		report.queue_free()
		report = null
	hud.visible = true
	hud.text = "loading %d ships..." % count
	await get_tree().process_frame
	await get_tree().process_frame
	_build_fleet()
	if kinds.is_empty():                  # listed but not loadable: not imported yet
		hud.visible = false
		menu.visible = true
		_show_text("Could not load the ships in %s.\nOpen this project in the Godot editor once, so it imports them." % PACK)
		if auto:
			get_tree().quit(1)
		return
	_results.clear()
	var t := Time.get_ticks_usec()
	await get_tree().process_frame        # the first frame with the fleet: shaders and buffers
	first_frame_ms = (Time.get_ticks_usec() - t) / 1000.0
	# unmeasured tour of every pass (start, middle, end), so first-time shader compiles don't land in the numbers
	_warming = true
	for i in PASSES.size():
		_pass = i
		for s in [0.0, 0.5, 1.0]:
			_t = s * (seconds + warmup) - warmup
			_place_camera()
			hud.text = "warm-up: %s" % PASSES[i].name
			await get_tree().process_frame
			await get_tree().process_frame
	_warming = false
	prewarm_s = (Time.get_ticks_usec() - t) / 1e6
	_pass = -1
	_next_pass()

func _next_pass() -> void:
	_pass += 1
	if _pass >= PASSES.size():
		_pass = -1
		_finish()
		return
	_t = -warmup
	_shot_done = false
	_frames.clear(); _gpu.clear(); _cpu.clear(); _draws.clear(); _tris.clear(); _objs.clear()
	_last_us = Time.get_ticks_usec()
	_place_camera()

func _process(delta: float) -> void:
	if _pass < 0 or _warming:
		return
	var now := Time.get_ticks_usec()
	var dt_us := now - _last_us
	_last_us = now
	_t += dt_us / 1e6
	_place_camera()
	if _t > 0.0:
		_frames.append(dt_us / 1000.0)
		var vp := get_viewport().get_viewport_rid()
		var g := RenderingServer.viewport_get_measured_render_time_gpu(vp)
		if g > 0.0:
			_gpu.append(g)
		_cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu())
		_draws.append(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		_tris.append(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
		_objs.append(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME))
		if shots != "" and not _shot_done and _t > seconds * 0.5:
			_shot_done = true
			_save_shot("bench_%d_%s.png" % [count, PASSES[_pass].name])
	_hud_t -= delta
	if _hud_t <= 0.0:
		_hud_t = 0.25
		var p: Dictionary = PASSES[_pass]
		hud.text = "%s  %d/%d  %s   %d fps   %d ships" % [p.name, _pass + 1, PASSES.size(),
				"warm-up" if _t < 0.0 else "%.0f / %.0f s" % [_t, seconds], Engine.get_frames_per_second(), count]
	if _t >= seconds:
		_results.append(_summary(PASSES[_pass]))
		_next_pass()

# Orbit round the fleet's centre: far/mid/near at their distance beyond the fleet's edge, looking at the centre;
# inside along a circle between two layers of ships, looking ahead and a little inwards.
func _place_camera() -> void:
	var p: Dictionary = PASSES[_pass]
	var s := clampf((_t + warmup) / (seconds + warmup), 0.0, 1.0)
	var a := deg_to_rad(25.0 + float(p.turn) * s + 90.0 * _pass)
	if p.name == "inside":
		var r := maxf(half.x, half.z) * 0.45
		var pos := centre + Vector3(cos(a) * r, 0, sin(a) * r)
		pos.y = layer_gap_y                       # grid coordinates are centred on 0
		var ahead := Vector3(-sin(a), 0, cos(a)) * 0.9 - Vector3(cos(a), 0, sin(a)) * 0.45
		cam.position = pos
		cam.look_at(pos + ahead, Vector3.UP)
	else:
		var d := maxf(half.x, half.z) + float(p.edge)
		var pitch := deg_to_rad(float(p.pitch))
		cam.position = centre + Vector3(cos(a) * cos(pitch), -sin(pitch), sin(a) * cos(pitch)) * d
		cam.look_at(centre, Vector3.UP)

func _summary(p: Dictionary) -> Dictionary:
	var f := _frames.duplicate()
	f.sort()
	var n := f.size()
	var total := 0.0
	for x in f:
		total += x
	var d := {"pass": p.name, "frames": n}
	if p.name == "inside":
		d.dist = "%d-%d" % [roundi(cell * 0.3), roundi(cell * 1.9)]
	else:
		d.dist = str(roundi(maxf(half.x, half.z) + float(p.edge)))
	d.fps = 1000.0 * n / total if total > 0.0 else 0.0
	d.avg = total / n if n else 0.0
	d.med = _pct(f, 0.5)
	d.p95 = _pct(f, 0.95)
	d.p99 = _pct(f, 0.99)
	d.worst = f[n - 1] if n else 0.0
	d.gpu = _mean(_gpu)
	d.cpu = _mean(_cpu)
	d.draws = _mean(_draws)
	d.tris = _mean(_tris)
	d.objs = _mean(_objs)
	return d

func _pct(sorted: PackedFloat64Array, q: float) -> float:
	if sorted.is_empty():
		return 0.0
	return sorted[clampi(ceili(q * sorted.size()) - 1, 0, sorted.size() - 1)]

func _mean(a: PackedFloat64Array) -> float:
	if a.is_empty():
		return 0.0
	var t := 0.0
	for x in a:
		t += x
	return t / a.size()

func _save_shot(file: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	if img:
		DirAccess.make_dir_recursive_absolute(shots)
		img.save_png(shots.path_join(file))

# --- results -----------------------------------------------------------------------------------------------------

func _device() -> PackedStringArray:
	var vs := ["off", "on", "adaptive", "mailbox"]
	var size := DisplayServer.window_get_size()
	var tex_size := get_viewport().get_texture().get_size()
	var hz := DisplayServer.screen_get_refresh_rate()
	var vram := Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0
	var mem := Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0
	var ver := Engine.get_version_info()
	return PackedStringArray([
		"shipkit benchmark %d, Godot %s" % [VERSION, ver.get("string", "")],
		"system: %s" % [system_label if env.sky else "off"],
		"device: %s | %s | %s" % [OS.get_name(), OS.get_model_name(), OS.get_processor_name()],
		"gpu: %s (%s), %s %s" % [RenderingServer.get_video_adapter_name(), RenderingServer.get_video_adapter_vendor(),
				RenderingServer.get_current_rendering_method(), RenderingServer.get_current_rendering_driver_name()],
		"screen: %dx%d (3D %dx%d), vsync %s, refresh %s Hz, MSAA %s" % [size.x, size.y, tex_size.x, tex_size.y,
				vs[clampi(DisplayServer.window_get_vsync_mode(), 0, 3)], "%.0f" % hz if hz > 0.0 else "?",
				"%dx" % msaa if msaa > 0 else "off"],
		"fleet: %d ships of %d kinds, flares %s, sun shadows %s (to %d m), far meshes %s, space backdrop %s" % [
				count, kinds.size(), "on" if lights else "off", "on" if shadows else "off",
				roundi(sun.directional_shadow_max_distance), "on" if far else "off", "on" if env.sky else "off"],
		"load %.2f s, first frame %.0f ms, warm-up tour %.1f s, video memory %.0f MB, static memory %.0f MB" % [
				load_s, first_frame_ms, prewarm_s, vram, mem],
	])

const COLS := ["pass", "dist_m", "fps", "ms_avg", "ms_med", "ms_p95", "ms_p99", "ms_worst", "gpu_ms", "cpu_ms",
		"draws", "tris", "objects"]

func _row(d: Dictionary) -> PackedStringArray:
	return PackedStringArray([d.pass, d.dist, "%.1f" % d.fps, "%.2f" % d.avg, "%.2f" % d.med, "%.2f" % d.p95,
			"%.2f" % d.p99, "%.1f" % d.worst, "%.2f" % d.gpu if d.gpu > 0.0 else "-", "%.2f" % d.cpu,
			str(roundi(d.draws)), str(roundi(d.tris)), str(roundi(d.objs))])

func _text() -> String:
	var lines := _device()
	var rows: Array[PackedStringArray] = [PackedStringArray(COLS)]
	for d in _results:
		rows.append(_row(d))
	var w := []
	for c in COLS.size():
		var m := 0
		for r in rows:
			m = maxi(m, r[c].length())
		w.append(m)
	for r in rows:
		var s := ""
		for c in r.size():
			s += (r[c].rpad(w[c]) if c == 0 else r[c].lpad(w[c])) + "  "
		lines.append(s.strip_edges(false, true))
	return "\n".join(lines) + "\n"

func _finish() -> void:
	hud.visible = false
	var text := _text()
	print(text)
	var path := out_path if out_path != "" else RESULTS
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f:
		f.store_string(text)
		f.close()
	if auto:
		get_tree().quit()
		return
	_show_report(text, ProjectSettings.globalize_path(path))

# --- ui ----------------------------------------------------------------------------------------------------------

func _make_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	ui = Control.new()
	ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(ui)
	hud = Label.new()
	hud.position = Vector2(16, 12)
	hud.add_theme_font_size_override("font_size", 22)
	hud.add_theme_color_override("font_outline_color", Color.BLACK)
	hud.add_theme_constant_override("outline_size", 6)
	hud.visible = false
	ui.add_child(hud)
	menu = _panel()
	var box := menu.get_child(0) as VBoxContainer
	_title(box, "shipkit benchmark")
	var info := Label.new()
	info.text = "%d ship kinds in %s" % [kind_names.size(), PACK]
	box.add_child(info)
	var row := HBoxContainer.new()
	var l := Label.new()
	l.text = "Ships"
	row.add_child(l)
	var opt := OptionButton.new()
	for c in COUNTS:
		opt.add_item(str(c))
	opt.select(maxi(0, COUNTS.find(count)))
	opt.item_selected.connect(func(i): count = COUNTS[i])
	row.add_child(opt)
	box.add_child(row)
	var aa := HBoxContainer.new()
	var al := Label.new()
	al.text = "Anti-aliasing (MSAA)"
	aa.add_child(al)
	var ao := OptionButton.new()
	for c in MSAA:
		ao.add_item("%dx" % c if c > 0 else "off")
	ao.select(maxi(0, MSAA.find(msaa)))
	ao.item_selected.connect(func(i): msaa = MSAA[i])
	aa.add_child(ao)
	box.add_child(aa)
	_check(box, "Ship lights (flares)", lights, func(v): lights = v)
	_check(box, "Sun shadows", shadows, func(v): shadows = v)
	_check(box, "Far meshes", far, func(v): far = v)
	if _backdrop_ready():
		_check(box, "Space sky and planets", sky, func(v):
			sky = v
			_set_sky(v))
	var go := Button.new()
	go.text = "Start (about %d s)" % roundi(PASSES.size() * (seconds + warmup) + 3)
	go.pressed.connect(_start)
	box.add_child(go)
	ui.add_child(menu)

func _panel() -> PanelContainer:
	var p := PanelContainer.new()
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
	return p

func _title(box: Container, t: String) -> void:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", 30)
	box.add_child(l)

func _check(box: Container, t: String, on: bool, f: Callable) -> void:
	var c := CheckBox.new()
	c.text = t
	c.button_pressed = on
	c.toggled.connect(f)
	box.add_child(c)

func _show_text(t: String) -> void:
	printerr("shipkit bench: ", t)
	var l := Label.new()
	l.text = t
	(menu.get_child(0) as Container).add_child(l)

func _show_report(text: String, path: String) -> void:
	report = _panel()
	var box := report.get_child(0) as VBoxContainer
	_title(box, "Results")
	for s in _device():
		var l := Label.new()
		l.text = s
		l.add_theme_font_size_override("font_size", 16)
		box.add_child(l)
	var grid := GridContainer.new()
	grid.columns = COLS.size()
	grid.add_theme_constant_override("h_separation", 14)
	for c in COLS:
		grid.add_child(_cell(c, true, c == COLS[0]))
	for d in _results:
		var r := _row(d)
		for i in r.size():
			grid.add_child(_cell(r[i], false, i == 0))
	box.add_child(grid)
	var saved := Label.new()
	saved.text = "Saved to " + path
	saved.add_theme_font_size_override("font_size", 14)
	box.add_child(saved)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var copy := Button.new()
	copy.text = "Copy results"
	copy.pressed.connect(func():
		DisplayServer.clipboard_set(text)
		copy.text = "Copied")
	row.add_child(copy)
	var again := Button.new()
	again.text = "Again"
	again.pressed.connect(func():
		report.queue_free()
		report = null
		menu.visible = true)
	row.add_child(again)
	box.add_child(row)
	ui.add_child(report)

func _cell(t: String, head: bool, left: bool) -> Label:
	var l := Label.new()
	l.text = t
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT if left else HORIZONTAL_ALIGNMENT_RIGHT
	l.add_theme_font_size_override("font_size", 16)
	if head:
		l.add_theme_color_override("font_color", Color(0.7, 0.8, 1.0))
	return l
