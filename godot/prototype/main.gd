extends Node3D
# shipkit fleet battle prototype: the kit's ships used the way a game would use them. `python shipkit.py proto` puts
# this scene, the shipkit add-on, the light and turret examples, the space backdrop and a game pack of ships (both
# looks of every role) into one Godot project; open it, press Run (F5), pick a battle size, press Start.
#
# Two fleets meet: yours and the computer's, each of the factions picked in the menu (or --player= / --enemy=, e.g.
# --player=vanguard,sovereign --enemy=corsair, the default): vanguard (fleet.json look regular, sky-blue shots),
# corsair (outlaw, orange) and sovereign (turquoise); a faction on both sides shoots by side (cyan, orange).
# Small: 25 a side (a battleship, a carrier, 2 cruisers, 3 destroyers, 4 frigates, 4 corvettes, 8 fighters and 2
# civil ships); large: 50 a side. A side wins when the other has no armed ships left (its civil
# ships give up).
#
# Ships (ship.gd) read everything from the GLB: size, weapons and firing arcs (socket extras), turrets (turned by
# turret_aim.gd while the camera is near; beyond the far-mesh distance the far mesh shows them at rest). Shots and
# explosions are two MultiMeshes for the whole battle (fx.gd). The overlay (overlay.gd) draws side icons over ships
# too small to see, brackets, health bars and orders.
#
# Controls: left click / drag a box  select your ships (Shift adds; Ctrl+A all)
#           right click              on an enemy: attack it; elsewhere: move there (the selection keeps its shape)
#           H                        stop (hold position, fire at what comes in range)
#           W A S D / arrows, Q E, wheel, middle drag   camera (cam.gd)      F  camera to the selection
#           T follow selection, C frame an engagement, pan to release. In watch: click a ship, V resumes tour.
#           Space  pause    + -  game speed    F3  frame statistics    Esc  clear the selection    M  mute
# Your ships that have no orders fire at enemies in range and fighters and corvettes go for them; the computer's ships
# look for the nearest enemy.
#
# Test flight (the menu's "Fly"): one ship of the pack, flown by hand, the camera behind it; a few still outlaw ships
# for targets (they never fire, and come back a few seconds after they blow up). The ship keeps its role's speed, turn
# rate and acceleration; its turrets track and fire at the target, fixed guns when the nose points at it.
#   W S  throttle (held)   X  stop   A D  turn   R F  up / down   N B  next / previous ship (same place and speed)
#   left click an enemy or T  target (T again: the next)   G  guns on / off   middle drag  look round   V  behind it
#   wheel  zoom   Space  pause   + -  game speed   F3  frame statistics   Esc  back to the menu
#
# Command line (after --): --auto (the computer plays both sides, the camera tours the battle, it quits at the end and
# prints a summary) --size=small|large --speed=1 (game speed) --limit=600 (seconds of game time, then a draw)
# --lights=1 --shadows=1 --sky=1 --sky-speed=1 (0, 0.5, 1 or 2) --lightning=1 --planet-orbits=1 --msaa=0 --seed=1
# --out=<file> --shots=<folder> (PNGs along the way) --sound=0 (M toggles audio, --auto is always silent)
# --flight=<ship> (test flight with that ship at once, e.g. fighter_01); with --auto it flies by itself, takes the next
# ship every 8 s and quits after --limit seconds (default 40)
#   godot --path proto -- --auto --size=large
# The same --seed plays the same battle on any renderer, frame rate, speed or camera path (fixed 1/60 s steps, seeded
# draws only, guns read at rest); the summary also lists each weapon's damage dealt against its nominal (calibrates
# ship.LANDS).

const PACK := "res://ships/game"
const LIGHTS := "res://ship_lights.gd"
const AIM := "res://turret_aim.gd"
const RESULTS := "user://shipkit_proto.txt"
const MSAA := [0, 2, 4, 8]
const SIZES := ["small", "large"]
const LOOKS := ["regular", "sovereign", "outlaw"]   # catalog order (test flight)
# who fights whom: each side's factions (fleet.json look); the menu's list, --player= / --enemy= on the command line
const MATCHUPS := [[["regular", "sovereign"], ["outlaw"]], [["regular"], ["outlaw"]], [["sovereign"], ["outlaw"]],
		[["regular"], ["sovereign"]], [["outlaw"], ["regular", "sovereign"]]]
const FACTION := {"regular": "Vanguard", "outlaw": "Corsair", "sovereign": "Sovereign"}    # English names (summary)
const ALIAS := {"vanguard": "regular", "corsair": "outlaw", "regular": "regular", "outlaw": "outlaw",
		"sovereign": "sovereign"}
const SIDE_NODE := ["Player", "Enemy"]    # ship node names
const BACKDROP := "res://backdrop"
const FACES := ["front", "back", "left", "right", "top", "bottom"]
const DEFAULT_SUN := Vector3(0.85, 0.15, 0.10)
const SUN_COLOR := Color(1.0, 0.96, 0.9)
const SUN_ENERGY := 1.6
const SKY_AMBIENT := 0.45
const SPEEDS := [0.25, 0.5, 1.0, 2.0, 4.0]
const STEP := 1.0 / 60.0         # game step (seconds of game time)
const ROLE_ORDER := ["fighter", "corvette", "frigate", "destroyer", "cruiser", "battleship", "carrier", "transport",
		"miner", "freighter"]
# test flight targets: role, where (the ship starts at the origin facing -Z), heading
const TARGETS := [["corvette", Vector3(-160, 8, -520), 1.6], ["frigate", Vector3(170, -6, -760), -1.3],
		["cruiser", Vector3(-40, 0, -1080), 1.9]]
const RESPAWN := 4.0             # seconds before a destroyed target comes back
const FLIGHT_SWAP := 8.0         # auto test flight: seconds per ship
const Labels := preload("res://ui/labels.gd")
const Hud := preload("res://ui/hud.gd")
const BattleHud := preload("res://ui/battle_hud.gd")
const Panels := preload("res://ui/panels.gd")
const GameMenu := preload("res://ui/game_menu.gd")
const Formation := preload("res://battle/formation.gd")
const BattleTracking := preload("res://battle/tracking.gd")
const FlightDust := preload("res://flight/dust.gd")
const Propulsion := preload("res://flight/propulsion.gd")
const CombatSounds := preload("res://audio/combat_sounds.gd")

var ShipScript: Script = preload("res://ship.gd")
var FxScript: Script = preload("res://fx.gd")
var CamScript: Script = preload("res://cam.gd")
var OverlayScript: Script = preload("res://overlay.gd")

# settings
var size := "small"
var lights := true
var shadows := true
var sky := true
var msaa := 0
var auto := false
var watch := false               # the computer plays both sides (auto, or the menu's "watch" box)
var speed := 1.0
var sound := true:
	set(value):
		sound = value
		if not sound and _sounds:
			_sounds.reset()
var _sounds: CombatSounds
var limit := 600.0
var seed_i := 1
var out_path := ""
var shots := ""
var limit_set := false

# test flight
var flight := false
var flight_file := ""            # --flight=<ship>: fly it at once
var catalog: Array = []          # every kind in the pack, roles in ROLE_ORDER: [role, look, [file, scene]]
var pick := 0                    # the catalog entry flown
var targets_on := true
var pilot = null                 # the flown ship
var _respawn: Array = []         # destroyed targets: [seconds left, role, file, position, heading]
var _arms: Array = []            # the flown ship's weapons by kind and mount, for the HUD: [name, [weapon, ...]]
var mouse := Vector2.ZERO        # the pointer, from motion events (test flight aim and sights)
var _flown := 0.0                # metres flown (auto summary)
var _swap_t := 0.0
var _dust: FlightDust
var propulsion: Propulsion
var _light_script: Script
var _aim_script: Script

# world
var env: Environment
var sun: DirectionalLight3D
var planet_fill: DirectionalLight3D
var sky_res: Sky
var _point_brightness := -1.0
var star_light := SUN_COLOR
var bodies
var lightning := true
var planet_orbits := true
const SKY_RATES := [0.0, 0.5, 1.0, 2.0]
var sky_speed := 1.0:
	set(value):
		sky_speed = value
		if bodies:
			bodies.speed = value
var camrig: Node3D
var tracking: BattleTracking
var fx: Node3D
var fleet: Node3D
var kinds := {}                  # role -> look -> [[file, PackedScene], ...]
var info := {}                   # file -> fleet.json entry
var side_looks: Array = MATCHUPS[0].duplicate(true)    # factions per side: 0 the player, 1 the computer
var side_names := ["", ""]       # "Vanguard+Sovereign", "Corsair" (summary, console)
var side_ko := ["", ""]          # "이지스·소버린", "커세어" (screen)

# battle
var ships := [[], []]            # alive ships per side
var selected: Array = []
var dragging := false
var drag_add := false
var running := false
var paused := false:
	set(value):
		paused = value
		if bodies:
			bodies.paused = value
		_sync_audio_pause()
var time := 0.0
var result := ""
var lost := [{}, {}]             # role -> ships lost, per side
var start_count := [0, 0]
var _all := [[], []]             # every ship of the battle, dead or alive (statistics)
var _dying: Array = []           # [ship, seconds since]
var _push_t := 0.0
var _flip := false
var _drag_from := Vector2.ZERO
var _press := false
var rng := RandomNumberGenerator.new()          # the battle's draws (seeded): never drawn from per frame
var view_rng := RandomNumberGenerator.new()     # the camera tour's
var _acc := 0.0                                 # game seconds not yet stepped

# ui
var ui: Control
var observatory
var _wait_for_release := false
var overlay: Control
var battle_hud: BattleHud
var readouts: VBoxContainer
var hud: Label
var help: Label
var stats_label: Label
var menu: GameMenu
var end_panel: Control
var show_stats := false

# measuring (auto)
var _frames: PackedFloat64Array = []
var _draws: PackedFloat64Array = []
var _tris: PackedFloat64Array = []
var _last_us := 0
var _wall0 := 0
var _print_t := 0.0
var _cam_t := 0.0
var _cam_mode := "overview"
var _close = null
var _close_position := Vector3.ZERO
var _shot_n := 0
var _ending := false

func _ready() -> void:
	_read_args()
	if auto:
		sound = false
	_name_sides()
	Engine.max_fps = 0 if auto else 120
	_find_kinds()
	_make_world()
	_set_sky(sky)
	camrig = Node3D.new()
	camrig.set_script(CamScript)
	camrig.name = "Camera"
	camrig.min_dist = 12.0
	add_child(camrig)
	tracking = BattleTracking.new(camrig)
	_make_ui()
	if flight_file != "":
		_start_flight.call_deferred()
	elif auto:
		watch = true
		_start.call_deferred()

func _read_args() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		var k := kv[0]
		var v := kv[1] if kv.size() > 1 else "1"
		match k:
			"auto": auto = true
			"size": size = v if v in SIZES else "small"
			"speed": speed = clampf(v.to_float(), 0.1, 16.0)
			"limit":
				limit = maxf(10.0, v.to_float())
				limit_set = true
			"lights": lights = v != "0"
			"sound": sound = v != "0"
			"shadows": shadows = v != "0"
			"sky": sky = v != "0"
			"lightning": lightning = v != "0"
			"planet-orbits": planet_orbits = v != "0"
			"sky-speed":
				if v.is_valid_float() and v.to_float() in SKY_RATES:
					sky_speed = v.to_float()
			"msaa": msaa = v.to_int() if MSAA.has(v.to_int()) else 0
			"seed": seed_i = v.to_int()
			"out": out_path = v
			"shots": shots = v
			"flight": flight_file = v
			"player", "enemy":
				var ls := []
				for x in v.to_lower().split(",", false):
					if ALIAS.has(x.strip_edges()) and not ALIAS[x.strip_edges()] in ls:
						ls.append(ALIAS[x.strip_edges()])
				if not ls.is_empty():
					side_looks[0 if k == "player" else 1] = ls
				else:
					push_warning("--%s=%s: no faction (vanguard, corsair, sovereign)" % [k, v])

# --- ships in the pack ------------------------------------------------------------------------------------------------

func _find_kinds() -> void:
	var text := FileAccess.get_file_as_string(PACK.path_join("fleet.json"))
	var data = JSON.parse_string(text) if text != "" else null
	if data is Array:
		for e in data:
			if e is Dictionary and e.has("file"):
				info[String(e.file)] = e
	var files := PackedStringArray()
	for f in ResourceLoader.list_directory(PACK):
		if f.get_extension().to_lower() in ["glb", "gltf"] and not f in files:
			files.append(f)
	files.sort()
	for f in files:
		var e: Dictionary = info.get(f, {})
		var role := String(e.get("role", f.get_basename().rsplit("_", true, 1)[0]))
		var look := String(e.get("look", "regular"))
		if not kinds.has(role):
			kinds[role] = {}
		if not kinds[role].has(look):
			kinds[role][look] = []
		kinds[role][look].append([f, null])
	var roles: Array = ROLE_ORDER.filter(func(r): return kinds.has(r))
	for r in kinds:
		if not r in roles:
			roles.append(r)
	for r in roles:
		var looks: Array = LOOKS.filter(func(l): return kinds[r].has(l))
		for l in kinds[r]:
			if not l in looks:
				looks.append(l)
		for l in looks:
			for k in kinds[r][l]:
				if flight_file != "" and (k[0] == flight_file or k[0].get_basename() == flight_file):
					pick = catalog.size()
				catalog.append([r, l, k])

# the i-th kind of a role in a side's looks (the other side's if it has none); warships take armed kinds first (a
# carrier may be built without guns), civil ships take any
func _kind(role: String, side: int, i: int):
	if not kinds.has(role):
		return null
	var by_look: Dictionary = kinds[role]
	var list := _of_looks(by_look, side_looks[side])
	if list.is_empty():
		list = _of_looks(by_look, side_looks[1 - side])
	if not role in Formation.CIVIL[0] + Formation.CIVIL[1]:
		var armed := list.filter(func(k): return not (info.get(k[0], {}).get("weapons", [1]) as Array).is_empty())
		if not armed.is_empty():
			list = armed
	if list.is_empty():
		return null
	var k: Array = list[i % list.size()]
	if k[1] == null:
		k[1] = load(PACK.path_join(k[0]))
	return k

# the kinds of a role in these looks, interleaved (navy: vanguard, sovereign, vanguard, ...)
func _of_looks(by_look: Dictionary, looks: Array) -> Array:
	var lists: Array = looks.map(func(l): return by_look.get(l, []))
	var out := []
	var n: int = lists.map(func(a): return a.size()).max()
	for j in n:
		for a in lists:
			if j < a.size():
				out.append(a[j])
	return out

# --- world ------------------------------------------------------------------------------------------------------------

func _make_world() -> void:
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.008, 0.01, 0.018)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.32, 0.36, 0.46)
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true
	env.glow_hdr_threshold = 1.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.light_color = SUN_COLOR
	sun.directional_shadow_max_distance = 1500.0
	add_child(sun)
	planet_fill = DirectionalLight3D.new()
	planet_fill.name = "PlanetFill"
	planet_fill.light_specular = 0.0
	add_child(planet_fill)
	_reset_lighting()

func _reset_lighting() -> void:
	var direction: Vector3 = bodies.star_direction if bodies and env.sky else DEFAULT_SUN.normalized()
	sun.basis = Basis.looking_at(-direction, Vector3.UP)
	sun.light_energy = SUN_ENERGY
	planet_fill.visible = false
	env.ambient_light_energy = SKY_AMBIENT if env.sky else 0.55
	env.ambient_light_sky_contribution = 1.0

func _ship_ambient(sunlight: float) -> void:
	# Retain some diffuse light on backlit hulls. As the star disappears,
	# blend towards a cool ambient floor without restoring direct light.
	env.ambient_light_energy = lerpf(0.95, SKY_AMBIENT, sunlight)
	env.ambient_light_sky_contribution = lerpf(0.12, 0.78, sunlight)

func _backdrop_ready() -> bool:
	for f in ["skybox_faces.gdshader", "sky_body.gd", "sky_system.gd", "system.json", "sky/front.png", "sky/params.json", "bodies/star.json"]:
		if not ResourceLoader.exists(BACKDROP.path_join(f)):
			return false
	return true

# Same backdrop as the benchmark. Six sky faces provide ambient light, the star provides direct light.
func _set_sky(on: bool) -> void:
	on = on and _backdrop_ready()
	if not on and observatory and observatory.visible:
		observatory.close()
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
	sun.light_color = star_light.lerp(Color.WHITE, 0.5) if on else SUN_COLOR
	_reset_lighting()
	if bodies:
		bodies.visible = on
		bodies.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED
	_update_point_stars()

func _update_point_stars() -> void:
	if not sky_res:
		return
	var value := -1.0
	if env.sky and running and not observatory.visible:
		# The strategy camera covers a much larger range than the chase camera.
		var zoom := smoothstep(120.0, 650.0, camrig.dist) if flight else smoothstep(350.0, 1600.0, camrig.dist)
		value = snappedf(lerpf(0.75, 0.55, zoom), 0.005)
	if not is_equal_approx(_point_brightness, value):
		_point_brightness = value
		sky_res.sky_material.set_shader_parameter("point_brightness", value)

func _make_bodies() -> void:
	var system: Script = load(BACKDROP.path_join("sky_system.gd"))
	bodies = system.new()
	bodies.name = "Backdrop"
	add_child(bodies)
	bodies.configure((load(BACKDROP.path_join("system.json")) as JSON).data, star_light)
	bodies.set_process(false)
	bodies.planet_orbits = planet_orbits
	_set_lightning(lightning)
	star_light = bodies.star_light
	bodies.speed = sky_speed
	bodies.paused = paused

func _set_lightning(on: bool) -> void:
	lightning = on
	if bodies:
		for b in bodies.get_children():
			b.set_lightning(on)

func _has_storms() -> bool:
	if bodies:
		for b in bodies.get_children():
			if b.has_storms():
				return true
	return false

# --- battle -----------------------------------------------------------------------------------------------------------

# the world a battle or a test flight starts from: no ships yet, settings applied, clocks at zero
func _prepare() -> bool:
	if kinds.is_empty():
		_message("%s 에 배가 없어요.\n`python shipkit.py proto`로 배가 든 프로젝트를 만들고,\nGodot 편집기로 한 번 열어 배를 가져오세요." % PACK)
		if auto:
			get_tree().quit(1)
		return false
	_clear()
	if not auto and not _sounds:
		_sounds = CombatSounds.new(camrig.cam)
		add_child(_sounds)
	get_viewport().msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X, Viewport.MSAA_8X][MSAA.find(msaa)]
	sun.shadow_enabled = shadows
	rng.seed = seed_i
	_acc = 0.0
	# Flight and battle share the step loop. A new round must start on
	# the same side and recompute ship spacing on its first step.
	_flip = false
	_push_t = 0.0
	fleet = Node3D.new()
	fleet.name = "Fleet"
	add_child(fleet)
	fx = Node3D.new()
	fx.set_script(FxScript)
	fx.name = "Fx"
	fx.rng.seed = seed_i
	fx.impacts.random.seed = seed_i
	add_child(fx)
	_light_script = load(LIGHTS) if lights and ResourceLoader.exists(LIGHTS) else null
	if _light_script:
		propulsion = Propulsion.new()
		fx.add_child(propulsion)
	_aim_script = load(AIM) if ResourceLoader.exists(AIM) else null
	camrig.cam.far = 600000.0 if env.sky else 20000.0
	time = 0.0
	result = ""
	paused = false
	if bodies:
		bodies.seek(0.0)
		if bodies.visible and bodies.moving:
			_ship_ambient(1.0)
	_wall0 = Time.get_ticks_msec()
	_last_us = Time.get_ticks_usec()
	menu.visible = false
	overlay.visible = true
	hud.visible = flight
	readouts.position = Vector2(16, 12 if flight else 96)
	return true

func _start() -> void:
	flight = false
	if not _prepare():
		return
	var mult := 2 if size == "large" else 1
	for side in 2:
		for sh in Formation.deploy(side, mult, rng, _create_ship):
			fleet.add_child(sh)
			ships[side].append(sh)
			_all[side].append(sh)
		start_count[side] = ships[side].size()
	Formation.even_sides(ships, auto)
	camrig.yaw = 0.0
	camrig.pitch = 32.0
	camrig.look(Vector3(0, 0, Formation.START_Z + 150.0), 700.0 * mult)
	camrig.snap()
	camrig.auto = auto
	if RenderingServer.get_current_rendering_method() == "gl_compatibility" and DisplayServer.get_name() != "headless":
		# Compile close and distant hulls with the initial frame, before camera cuts.
		preload("res://battle/compatibility_warmup.gd").prepare(fleet, camrig.cam)
		fx.prime_materials = true
	view_rng.seed = seed_i
	if watch:
		tracking.tour()
	running = true
	battle_hud.show()
	battle_hud.refresh(self, null)
	help.visible = false
	print("shipkit prototype: %s battle, %d v %d ships, %s, %s" % [size, start_count[0], start_count[1],
			RenderingServer.get_current_rendering_method(), RenderingServer.get_video_adapter_name()])

func _create_ship(side: int, role: String, slot: int, index: int) -> Node3D:
	var kind = _kind(role, side, slot)
	if kind == null:
		return null
	var sh := Node3D.new()
	sh.set_script(ShipScript)
	sh.setup(self, side, role, kind[0], kind[1], Vector3.ZERO, 0.0 if side == 0 else PI,
			seed_i * 1000 + side * 500 + index, _light_script, _aim_script)
	sh.name = "%s_%s_%02d" % [SIDE_NODE[side], role, index]
	return sh
func _clear() -> void:
	if _sounds:
		_sounds.reset()
	tracking.release()
	battle_hud.reset()
	if observatory and observatory.visible:
		observatory.close()
	_wait_for_release = false
	pilot = null
	_reset_lighting()
	_dust = null
	propulsion = null
	_respawn.clear()
	_arms.clear()
	_press = false
	dragging = false
	overlay.set_hover(null)
	_cam_t = 0.0
	_cam_mode = "overview"
	_close = null
	if camrig:
		camrig.chase = null
		camrig.watching = null
		camrig._drag = false
		camrig.shake = 0.0
		camrig.min_dist = 12.0
	if fleet:
		fleet.free()
	if fx:
		fx.free()
	fleet = null
	fx = null
	ships = [[], []]
	_all = [[], []]
	selected.clear()
	_dying.clear()
	lost = [{}, {}]
	if end_panel:
		end_panel.queue_free()
		end_panel = null

func is_ai(side: int) -> bool:
	return side == 1 or (watch and not flight)

func ship_died(sh) -> void:
	tracking.lost(sh)
	if sh.wake:
		sh.wake.reset()
	ships[sh.side].erase(sh)
	selected.erase(sh)
	lost[sh.side][sh.role] = int(lost[sh.side].get(sh.role, 0)) + 1
	_dying.append([sh, 0.0])
	if flight and sh.dummy:
		_respawn.append([RESPAWN, sh.role, sh.file, sh.position, sh.yaw])
		camrig.kick(0.8)

# --- test flight ------------------------------------------------------------------------------------------------------

func _start_flight() -> void:
	flight = true
	if not _prepare():
		return
	if catalog.is_empty():
		return
	_dust = FlightDust.new()
	fleet.add_child(_dust)
	_fly(catalog[pick], Vector3.ZERO, 0.0, 0.0)
	if targets_on:
		for i in TARGETS.size():
			var k = _kind(TARGETS[i][0], 1, i)
			if k != null:
				_add_target(TARGETS[i][0], k[0], k[1], TARGETS[i][1], TARGETS[i][2])
	camrig.auto = false
	camrig.yaw_off = 0.0
	camrig.yaw = 0.0
	camrig.pitch = 14.0
	camrig.snap()
	_flown = 0.0
	_swap_t = 0.0
	running = true
	help.text = Labels.FLIGHT_HELP
	if bodies and bodies.visible:
		help.text += "   C 천체 추적"
		if bodies.moving:
			help.text += "   O 근접 관찰"
	help.visible = not auto
	print("shipkit prototype: test flight, %s, %s, %s" % [pilot.file, RenderingServer.get_current_rendering_method(),
			RenderingServer.get_video_adapter_name()])

# fly a catalog entry from here (the ship it replaces goes; heading and speed carry over)
func _fly(e: Array, pos: Vector3, heading: float, spd: float) -> void:
	var k: Array = e[2]
	if k[1] == null:
		k[1] = load(PACK.path_join(k[0]))
	var guns := true
	var manual := not auto
	if pilot != null and is_instance_valid(pilot):
		guns = pilot.guns
		manual = pilot.manual
		ships[0].erase(pilot)
		pilot.free()
	var sh := Node3D.new()
	sh.set_script(ShipScript)
	sh.setup(self, 0, e[0], k[0], k[1], pos, heading, seed_i * 1000 + pick, _light_script, _aim_script)
	sh.name = "Flight_" + String(k[0]).get_basename()
	sh.piloted = true
	sh.guns = guns
	sh.manual = manual
	var top: float = sh.stats.speed
	sh.speed = clampf(spd, -0.3 * top, top)
	sh.stick.z = sh.speed / top
	fleet.add_child(sh)
	ships[0] = [sh]
	pilot = sh
	camrig.chase = sh
	camrig.backdrop = bodies
	camrig.min_dist = maxf(3.0, sh.length * 0.6)
	camrig.look(sh.position, sh.length * 2.4)
	if _dust:
		_dust.configure(sh.length, top)
	_arms = Hud.weapon_groups(sh.weapons)

func _add_target(role: String, f: String, scene: PackedScene, pos: Vector3, heading: float) -> void:
	var sh := Node3D.new()
	sh.set_script(ShipScript)
	sh.setup(self, 1, role, f, scene, pos, heading, seed_i * 1000 + 500 + ships[1].size(), _light_script, _aim_script)
	sh.name = "Target_" + f.get_basename()
	sh.dummy = true
	fleet.add_child(sh)
	ships[1].append(sh)

func _swap(d: int) -> void:
	if pilot == null or catalog.is_empty():
		return
	pick = wrapi(pick + d, 0, catalog.size())
	_fly(catalog[pick], pilot.position, pilot.yaw, pilot.speed)

# T: the nearest enemy, then the next nearest each time
func _next_target() -> void:
	if pilot == null or ships[1].is_empty():
		return
	var list: Array = ships[1].duplicate()
	var at: Vector3 = pilot.position
	list.sort_custom(func(a, b): return a.position.distance_squared_to(at) < b.position.distance_squared_to(at))
	var i: int = list.find(pilot.target) if pilot.ordered_target else -1
	pilot.target = list[(i + 1) % list.size()]
	pilot.ordered_target = true

# the stick from the keys (or, auto, a slow weave at full throttle)
func _flight_input(delta: float) -> void:
	if pilot == null or paused:
		return
	if auto:
		pilot.stick = Vector3(sin(time * 0.35) * 0.7, sin(time * 0.2) * 0.4, 1.0)
		return
	var turn := 0.0
	var climb := 0.0
	var th := 0.0
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT): turn += 1.0
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT): turn -= 1.0
	if Input.is_physical_key_pressed(KEY_R): climb += 1.0
	if Input.is_physical_key_pressed(KEY_F): climb -= 1.0
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP): th += 1.0
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN): th -= 1.0
	pilot.stick.x = turn
	pilot.stick.y = climb
	pilot.stick.z = clampf(pilot.stick.z + th * 0.6 * delta, -0.3, 1.0)
	var held := Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or Input.is_physical_key_pressed(KEY_CTRL)
	_wait_for_release = _wait_for_release and held
	pilot.trigger = held and not _wait_for_release
	pilot.aim_point = aim_point()

# where the mouse points: an enemy under it (led for a 450 m/s shot), else a point far along the mouse's ray
func aim_point():
	if pilot == null:
		return null
	var m := mouse
	var e = _pick(m, 1)
	if e != null:
		return e.position + e.velocity() * (pilot.position.distance_to(e.position) / 450.0)
	var cam: Camera3D = camrig.cam
	return cam.project_ray_origin(m) + cam.project_ray_normal(m) * (camrig.dist + maxf(pilot.reach, 400.0))

func _sync_audio_pause() -> void:
	if _sounds:
		_sounds.pause(paused or (observatory and observatory.visible))

func shot_fired(sh, weapon: Dictionary, muzzle: Vector3) -> void:
	if sh == pilot and sh.manual:
		camrig.kick(float(KICK.get(weapon.kind, 0.3)) * clampf(weapon.scale, 0.6, 2.0))
	if sound and _sounds:
		_sounds.fire(sh.weapon_group(weapon), muzzle, weapon.scale, sh == pilot)

func shot_landed(ship, at: Vector3, weapon) -> void:
	if sound and _sounds:
		var kind: String = ship.weapon_group(weapon) if weapon is Dictionary else ""
		_sounds.impact(kind, at, ship.hp <= 0.0, ship.length)

const KICK := {"cannon": 0.35, "laser": 0.1, "railgun": 1.2, "missile": 0.4,    # camera shake per shot
		"rail_cannon": 0.5, "rotary": 0.08, "rocket": 0.3, "prism_beam": 0.6}
func _flight_step(dt: float) -> void:
	if pilot != null:
		_flown += pilot.flight_velocity.length() * dt
	var j := 0
	while j < _respawn.size():
		var r: Array = _respawn[j]
		r[0] -= dt
		if r[0] <= 0.0:
			_add_target(r[1], r[2], load(PACK.path_join(r[2])), r[3], r[4])
			_respawn.remove_at(j)
		else:
			j += 1
	if auto:
		_swap_t += dt
		if shots != "" and _swap_t >= FLIGHT_SWAP - 1.0 and _swap_t - dt < FLIGHT_SWAP - 1.0:
			_save_shot("%02d_%03ds_%s.png" % [_shot_n, roundi(time), pilot.file.get_basename()])
		if _swap_t >= FLIGHT_SWAP:
			_swap_t = 0.0
			print("t=%3ds  %s flew %.0f m, %d shots, %.0f dmg, %d kills" % [roundi(time), pilot.file, _flown,
					pilot.shots_fired, pilot.dealt, pilot.kills])
			_swap(1)
		if time >= (limit if limit_set else 40.0):
			result = "flight"
			_finish_flight.call_deferred()

func _finish_flight() -> void:
	if _ending:
		return
	_ending = true
	var f := _frames.slice(10)
	var ver := Engine.get_version_info()
	var lines := PackedStringArray(["test flight, game time %.0f s, flown %.0f m, last ship %s at %s" % [time, _flown,
			pilot.file, pilot.position.round()]])
	lines.append("Godot %s, %s, %s; frames %d: ms median %.1f, p95 %.1f, worst %.1f; draw calls mean %.0f" % [
			ver.get("string", ""), RenderingServer.get_current_rendering_method(), RenderingServer.get_video_adapter_name(),
			f.size(), _pct(f, 0.5), _pct(f, 0.95), _pct(f, 1.0), _mean(_draws)])
	lines.append("targets destroyed %d" % int(lost[1].values().reduce(func(a, b): return a + b, 0)))
	var text := "\n".join(lines) + "\n"
	print(text)
	var fa := FileAccess.open(out_path if out_path != "" else RESULTS, FileAccess.WRITE)
	if fa:
		fa.store_string(text)
		fa.close()
	get_tree().quit()

func _to_menu() -> void:
	if flight and not catalog.is_empty():
		menu.ship_choice.select(pick)
	_clear()
	paused = false
	flight = false
	running = false
	overlay.visible = false
	hud.visible = false
	help.visible = false
	stats_label.visible = false
	show_stats = false
	menu.visible = true
	_update_point_stars()

func _process(delta: float) -> void:
	if observatory and observatory.visible:
		observatory.tick(delta)
		return
	# Flight assistance and the chase camera must use the same positions as
	# the rendered frame. Project only after the camera has moved.
	if bodies and bodies.visible:
		bodies.advance(delta)
		bodies.project.call_deferred()
	var now_us := Time.get_ticks_usec()
	var frame_ms := (now_us - _last_us) / 1000.0
	_last_us = now_us
	if not running:
		return
	_update_point_stars()
	# fixed steps: the same seed plays the same battle at any frame rate or speed (at most 1 s of game time a frame)
	if flight:
		_flight_input(delta)
		if _dust:
			_dust.update_motion(camrig.cam.global_position, pilot.flight_velocity if pilot and not paused else Vector3.ZERO)
	if not paused and result == "":
		_acc = minf(_acc + delta * speed, 1.0)
	elif not paused and not auto:
		# Finish the final destruction behind the results without resolving
		# more shots or advancing the battle clock.
		fx.tick_effects(delta)
		_tick_wrecks(delta)
	while _acc >= STEP and result == "":
		_acc -= STEP
		_step(STEP)
	if sound and _sounds:
		_sounds.mix_frame(delta)
	if flight and pilot and bodies and bodies.visible and bodies.moving:
		bodies.light_ship(pilot.global_position, sun, planet_fill, SUN_ENERGY)
		_ship_ambient(sun.light_energy / SUN_ENERGY)
	fx.draw(result == "" or auto)
	if propulsion:
		propulsion.draw(ships, camrig.cam, lights and result == "")
	if auto:
		_frames.append(frame_ms)
		_draws.append(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		_tris.append(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	if not flight and result == "":
		if tracking.touring:
			if not paused:
				_tour(delta)
		else:
			tracking.update(0.0 if watch else BattleHud.MARGIN + BattleHud.WIDTH + 20.0)
	if (watch and not flight) or dragging:
		overlay.set_hover(null)
	else:
		overlay.set_hover(_pick(mouse if flight else get_viewport().get_mouse_position(), 1 if flight else -1))
	overlay.queue_redraw()
	_update_hud()

func _tick_wrecks(dt: float) -> void:
	var k := 0
	while k < _dying.size():
		var d: Array = _dying[k]
		d[1] += dt
		var sh = d[0]
		if d[1] > 0.12 and sh.visible:
			sh.visible = false
		if d[1] > 1.5:
			sh.process_mode = Node.PROCESS_MODE_DISABLED
			if flight:
				sh.queue_free()          # targets come back as new ships; the battle keeps its dead (statistics)
			_dying.remove_at(k)
		else:
			k += 1

func _step(dt: float) -> void:
	time += dt
	_push_t -= dt
	if _push_t <= 0.0:
		_push_t = 0.1
		Formation.space_ships(ships)
	var cp: Vector3 = camrig.cam.global_position
	_flip = not _flip                    # the sides take turns to move first
	for side in ([1, 0] if _flip else [0, 1]):
		for sh in ships[side].duplicate():
			sh.tick(dt, cp)
	fx.tick(dt)
	_tick_wrecks(dt)
	if flight:
		_flight_step(dt)
	elif result == "" and (not _armed(0) or not _armed(1) or time >= limit):
		_end()
	if auto:
		_print_t -= dt
		if _print_t <= 0.0:
			_print_t = 10.0
			print("t=%3ds  %s %2d  %s %2d  shots in flight %3d  fps %.1f" % [roundi(time), side_names[0],
					ships[0].size(), side_names[1], ships[1].size(), fx.count(), Engine.get_frames_per_second()])

# a side is beaten when it has no armed ships left (its civil ships give up)
func _armed(side: int) -> bool:
	for sh in ships[side]:
		if sh.armed():
			return true
	return false

func _end() -> void:
	tracking.release()
	var a := [_armed(0), _armed(1)]
	if a[0] and not a[1]:
		result = "navy"
	elif a[1] and not a[0]:
		result = "outlaws"
	else:
		result = "draw"
	if auto:
		_finish.call_deferred()
	else:
		_show_end()

# --- camera tour (auto / watch) -------------------------------------------------------------------------------------

func _tour(delta: float) -> void:
	_cam_t += delta * clampf(speed, 0.5, 2.0)
	var period := 20.0 if _cam_mode == "overview" else 10.0
	if _cam_mode == "close" and not (is_instance_valid(_close) and _close.alive):
		_cam_t = period
	if shots != "" and _cam_t >= period - 1.0 and _cam_t - delta * clampf(speed, 0.5, 2.0) < period - 1.0:
		_save_shot("%02d_%03ds_%s.png" % [_shot_n, roundi(time), _cam_mode])
	if _cam_t >= period:
		_cam_t = 0.0
		_cam_mode = "close" if _cam_mode == "overview" else "overview"
		if _cam_mode == "close":
			_close = _busy_ship()
			if _close == null:
				_cam_mode = "overview"
			else:
				# cut to it from the sun's side (the star is the light): the lit side, a little from the front or back
				var sd: Vector3 = sun.basis.z
				camrig.yaw = rad_to_deg(atan2(sd.x, sd.z)) + view_rng.randf_range(-55.0, 15.0)
				camrig.pitch = 16.0
				_close_position = _close.position
				_close_view()
				camrig.snap()
	if _cam_mode == "close":
		camrig.focus += _close.position - _close_position
		_close_position = _close.position
		_close_view()
		camrig.yaw += 5.0 * delta * clampf(speed, 0.5, 2.0)        # 50 degrees round it in one close-up
	else:
		# the middle of the armed ships, out to where three in four of them are (fleeing civil ships left out)
		_close = null
		var pts: Array = []
		for side in 2:
			for sh in ships[side]:
				if sh.armed():
					pts.append(sh.position)
		if not pts.is_empty():
			var c := Vector3.ZERO
			for p in pts:
				c += p
			c /= pts.size()
			var ds := PackedFloat64Array()
			for p in pts:
				ds.append(Vector2(p.x - c.x, p.z - c.z).length())
			ds.sort()
			camrig.look(Vector3(c.x, 0, c.z), clampf(ds[int(ds.size() * 0.75)] * 1.6, 250.0, 2500.0))
		camrig.yaw += 4.0 * delta
		camrig.pitch = lerpf(camrig.pitch, 35.0, delta)

# the close-up: the ship, and its target too when that is near
func _close_view() -> void:
	var at: Vector3 = _close.position
	var dist: float = _close.length * 1.7
	if _close._has_target():
		var d: float = at.distance_to(_close.target.position)
		if d < maxf(60.0, _close.length * 3.0):
			at = at.lerp(_close.target.position, 0.3)
			dist = maxf(dist, d * 0.6)
	camrig.look(at, clampf(dist, 12.0, 300.0))

# a ship in the thick of it: armed, with a target in range, bigger ships first
func _busy_ship():
	var best = null
	var score := -1.0
	for side in 2:
		for sh in ships[side]:
			if not sh.armed() or not sh._has_target():
				continue
			var d: float = sh.position.distance_to(sh.target.position)
			if d > sh.reach:
				continue
			var s: float = sh.length * view_rng.randf_range(0.5, 1.5)
			if s > score:
				score = s
				best = sh
	return best

func _save_shot(file: String) -> void:
	_shot_n += 1
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	if img:
		DirAccess.make_dir_recursive_absolute(shots)
		img.save_png(shots.path_join(file))

# --- input ------------------------------------------------------------------------------------------------------------

func _input(e: InputEvent) -> void:
	if e is InputEventMouseMotion:
		mouse = (e as InputEventMouseMotion).position
	if _press and e is InputEventWithModifiers:
		drag_add = e.shift_pressed

func _unhandled_input(e: InputEvent) -> void:
	if not running:
		return
	if observatory and observatory.visible:
		observatory.handle(e)
		return
	if e is InputEventKey and e.pressed and not e.echo:
		var k := e as InputEventKey
		# keys by their place on the keyboard: with a Korean (or any non-Latin) input mode on, the letter keys may
		# not arrive as KEY_W etc.; the physical code is the same on every layout
		var code := k.physical_keycode if k.physical_keycode != KEY_NONE else k.keycode
		match code:
			KEY_SPACE: paused = not paused
			KEY_M:
				if not auto:
					sound = not sound
			KEY_F3:
				show_stats = not show_stats
				stats_label.visible = show_stats
			KEY_EQUAL, KEY_KP_ADD: speed = SPEEDS[mini(SPEEDS.find(speed) + 1, SPEEDS.size() - 1)] if speed in SPEEDS else 1.0
			KEY_MINUS, KEY_KP_SUBTRACT: speed = SPEEDS[maxi(SPEEDS.find(speed) - 1, 0)] if speed in SPEEDS else 1.0
		if flight:
			if auto:
				return
			match code:
				KEY_ESCAPE: _to_menu()
				KEY_N, KEY_PAGEDOWN: _swap(1)
				KEY_B, KEY_PAGEUP: _swap(-1)
				KEY_T: _next_target()
				KEY_G:
					if pilot:
						pilot.manual = not pilot.manual
				KEY_X:
					if pilot:
						pilot.stick.z = 0.0
				KEY_C:
					if bodies and bodies.visible:
						var step := -1 if k.shift_pressed else 1
						var index: int = camrig.watching.get_index()+step if camrig.watching else (-1 if k.shift_pressed else 0)
						camrig.watching = bodies.get_child(wrapi(index,0,bodies.get_child_count()))
				KEY_O:
					if bodies and bodies.visible and bodies.moving:
						observatory.open(self)
				KEY_V:
					camrig.watching = null
					camrig.yaw_off = 0.0
					camrig.pitch = 14.0
			return
		if auto or result != "":
			return
		if code == KEY_C:
			if tracking.opponent != null:
				tracking.release()
			else:
				tracking.engage(tracking.subjects if watch else selected, ships)
			return
		if watch:
			if code == KEY_V:
				_cam_mode = "overview"
				_cam_t = 0.0
				_close = null
				tracking.tour()
			elif code == KEY_ESCAPE:
				tracking.release()
			return
		match code:
			KEY_ESCAPE:
				if _press:
					_press = false
					dragging = false
				else:
					tracking.release()
					selected.clear()
			KEY_H:
				for sh in selected:
					sh.order_stop()
			KEY_F: _focus_selection()
			KEY_T:
				if tracking.opponent == null and not tracking.subjects.is_empty():
					tracking.release()
				elif not selected.is_empty():
					tracking.follow(selected)
			KEY_A:
				if k.ctrl_pressed:
					selected = ships[0].duplicate()
					tracking.selection_changed(selected, ships)
		return
	if flight:
		var mb := e as InputEventMouseButton
		if mb and mb.button_index == MOUSE_BUTTON_RIGHT and mb.pressed and pilot != null:
			var enemy = _pick(mb.position, 1)
			if enemy != null:
				pilot.target = enemy
				pilot.ordered_target = true
		return
	if auto or result != "":
		return
	if e is InputEventMouseButton:
		var b := e as InputEventMouseButton
		if watch:
			if b.button_index == MOUSE_BUTTON_LEFT and b.pressed:
				var subject = _pick(b.position, -1)
				if subject != null:
					tracking.follow([subject])
			return
		if b.button_index == MOUSE_BUTTON_LEFT:
			if b.pressed:
				_press = true
				_drag_from = b.position
				drag_add = b.shift_pressed
			elif _press:
				_press = false
				if dragging:
					dragging = false
					selected = box_selection(Rect2(_drag_from, b.position - _drag_from).abs(), b.shift_pressed)
				else:
					_select_click(b.position, b.shift_pressed)
				tracking.selection_changed(selected, ships)
		elif b.button_index == MOUSE_BUTTON_RIGHT and b.pressed:
			_command(b.position)
	elif e is InputEventMouseMotion and _press:
		if not dragging and (e as InputEventMouseMotion).position.distance_to(_drag_from) > 6.0:
			dragging = true

func drag_rect() -> Rect2:
	return Rect2(_drag_from, mouse - _drag_from).abs()

# the ship under a screen point: within its drawn size or 12 px of its middle, nearest first (side -1: either side)
func _pick(p: Vector2, side: int):
	var cam: Camera3D = camrig.cam
	var k := get_viewport().get_visible_rect().size.y * 0.5 / tan(deg_to_rad(cam.fov) * 0.5)
	var best = null
	var bd := INF
	for s in 2:
		if side >= 0 and s != side:
			continue
		for sh in ships[s]:
			if cam.is_position_behind(sh.position):
				continue
			var sp := cam.unproject_position(sh.position)
			var r := maxf(12.0, sh.radius * k / maxf(cam.global_position.distance_to(sh.position), 0.1))
			var d := sp.distance_to(p)
			if d < r and d < bd:
				bd = d
				best = sh
	return best

func _select_click(p: Vector2, add: bool) -> void:
	var sh = _pick(p, 0)
	if not add:
		selected.clear()
	if sh != null:
		if add and selected.has(sh):
			selected.erase(sh)
		else:
			selected.append(sh)

# Both the drag preview and the button release use projected ship centres.
func box_selection(r: Rect2, add: bool) -> Array:
	var found := selected.duplicate() if add else []
	var cam: Camera3D = camrig.cam
	for sh in ships[0]:
		if not cam.is_position_behind(sh.position) and r.has_point(cam.unproject_position(sh.position)) and not found.has(sh):
			found.append(sh)
	return found

func _command(p: Vector2) -> void:
	if selected.is_empty():
		return
	var enemy = _pick(p, 1)
	if enemy != null:
		for sh in selected:
			if sh.armed():
				sh.order_attack(enemy)
		return
	var c := Vector3.ZERO
	for sh in selected:
		c += sh.position
	c /= selected.size()
	var g = camrig.ground(p, c.y)
	if g == null:
		return
	# the selection keeps its shape, squeezed in when it is spread wide
	var spread := 0.0
	for sh in selected:
		spread = maxf(spread, Vector2(sh.position.x - c.x, sh.position.z - c.z).length())
	var room := 60.0 + 30.0 * sqrt(selected.size())
	var squeeze := minf(1.0, room / maxf(spread, 1.0))
	for sh in selected:
		var off: Vector3 = (sh.position - c) * squeeze
		sh.order_move(g + Vector3(off.x, 0, off.z))

func _focus_selection() -> void:
	tracking.release()
	var list: Array = selected if not selected.is_empty() else ships[0]
	if list.is_empty():
		return
	var c := Vector3.ZERO
	for sh in list:
		c += sh.position
	camrig.look(c / list.size())

# --- ui ---------------------------------------------------------------------------------------------------------------

func _make_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	ui = Control.new()
	ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(ui)
	overlay = Control.new()
	overlay.set_script(OverlayScript)
	overlay.set("game", self)
	overlay.visible = false
	ui.add_child(overlay)
	battle_hud = BattleHud.new()
	battle_hud.visible = false
	ui.add_child(battle_hud)
	# Flight details can change the HUD height after text is shaped.
	readouts = VBoxContainer.new()
	readouts.position = Vector2(16, 12)
	readouts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	readouts.add_theme_constant_override("separation", 4)
	ui.add_child(readouts)
	hud = Hud.label(22)
	hud.visible = false
	readouts.add_child(hud)
	stats_label = Hud.label(16)
	stats_label.visible = false
	readouts.add_child(stats_label)
	help = Hud.label(15)
	help.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	help.position = Vector2(16, -60)
	help.grow_vertical = Control.GROW_DIRECTION_BEGIN
	help.visible = false
	ui.add_child(help)
	observatory = preload("res://observatory.gd").new()
	observatory.visible = false
	ui.add_child(observatory)
	observatory.visibility_changed.connect(_update_point_stars)
	observatory.visibility_changed.connect(_sync_audio_pause)
	menu = GameMenu.new()
	menu.configure(self)
	menu.battle_requested.connect(_start)
	menu.flight_requested.connect(_start_flight)
	ui.add_child(menu)
func _message(t: String) -> void:
	printerr("shipkit prototype: ", t)
	var l := Label.new()
	l.text = t
	(menu.get_child(0) as Container).add_child(l)

func _update_hud() -> void:
	if flight:
		hud.text = Hud.flight(pilot, catalog, pick, _arms, camrig.watching, bodies and bodies.planet_orbits, sound, speed, paused)
	elif result == "":
		battle_hud.refresh(self, overlay.hovered)
	if show_stats:
		stats_label.text = Hud.stats(fx.count())
## the shot colour of a ship (ship.gd): its faction's, or null (the side's colour) for a ship with no faction or a
## faction fighting on both sides
func faction_color(side: int, look: String):
	var shot: Dictionary = ShipScript.get_script_constant_map().get("SHOT", {})
	if not shot.has(look) or (look in side_looks[0] and look in side_looks[1]):
		return null
	return shot[look]

# side names from their factions (summary, console, screen) and the menu's lines that name them
func _name_sides() -> void:
	for i in 2:
		side_names[i] = "+".join(PackedStringArray(side_looks[i].map(func(l): return String(FACTION.get(l, l)))))
		side_ko[i] = Labels.side_ko(side_looks[i])
# the battle's result in lines (ko: as the end panel shows it, in Korean; else as --auto prints it)
func _summary(ko := false) -> PackedStringArray:
	if ko:
		return _summary_ko()
	var head := {"navy": "Victory: %s beaten" % side_names[1], "outlaws": "Defeat: %s lost" % side_names[0], "draw": "Draw"}
	if watch:
		head = {"navy": "%s win" % side_names[0], "outlaws": "%s win" % side_names[1], "draw": "Draw"}
	var lines := PackedStringArray([head[result] + " after " + Labels.clock(time)])
	for side in 2:
		var parts := PackedStringArray()
		for r in lost[side]:
			parts.append("%s %d" % [r, lost[side][r]])
		var gave := ""
		if result != "draw" and result != ["navy", "outlaws"][side] and not ships[side].is_empty():
			gave = " (%d unarmed gave up)" % ships[side].size()
		lines.append("%s: %d of %d left%s; lost %s" % [side_names[side], ships[side].size(), start_count[side], gave,
				", ".join(parts) if not parts.is_empty() else "none"])
	return lines

func _summary_ko() -> PackedStringArray:
	var head := {"navy": "승리: %s 물리쳤어요" % Labels.josa(side_ko[1], "을", "를"), "outlaws": "패배: 내 함대를 잃었어요",
			"draw": "무승부"}
	if watch:
		head = {"navy": "%s 이겼어요" % Labels.josa(side_ko[0], "이", "가"), "outlaws": "%s 이겼어요" % Labels.josa(side_ko[1], "이", "가"),
				"draw": "무승부"}
	var lines := PackedStringArray(["%s (%s)" % [head[result], Labels.clock(time)]])
	for side in 2:
		var parts := PackedStringArray()
		for r in lost[side]:
			parts.append("%s %d" % [Labels.ko(r), lost[side][r]])
		var gave := ""
		if result != "draw" and result != ["navy", "outlaws"][side] and not ships[side].is_empty():
			gave = " (무장 없는 배 %d척은 항복)" % ships[side].size()
		lines.append("%s: %d척 중 %d척 남음%s. 잃은 배: %s" % [side_ko[side], start_count[side], ships[side].size(), gave,
				", ".join(parts) if not parts.is_empty() else "없음"])
	return lines

func _show_end() -> void:
	_press = false
	dragging = false
	battle_hud.reset()
	end_panel = Panels.results(_summary(true), _start, _to_menu)
	ui.add_child(end_panel)
# --- auto: summary and quit -----------------------------------------------------------------------------------------

func _pct(a: PackedFloat64Array, q: float) -> float:
	if a.is_empty():
		return 0.0
	var s := a.duplicate()
	s.sort()
	return s[clampi(int(q * (s.size() - 1)), 0, s.size() - 1)]

func _mean(a: PackedFloat64Array) -> float:
	var t := 0.0
	for x in a:
		t += x
	return t / maxf(1.0, a.size())

func _finish() -> void:
	if _ending:
		return
	_ending = true
	if shots != "":
		_cam_mode = "overview"
		_cam_t = 0.0
		_tour(0.0)
		camrig.snap()
		await get_tree().process_frame
		await get_tree().process_frame
		await _save_shot("%02d_%03ds_end.png" % [_shot_n, roundi(time)])
	var lines := _summary()
	var f := _frames.slice(10)          # the first frames load shaders
	var ver := Engine.get_version_info()
	lines.append("%s battle, game time %.0f s at x%s, wall %.0f s, Godot %s, %s, %s, %s" % [size, time, str(speed),
			(Time.get_ticks_msec() - _wall0) / 1000.0, ver.get("string", ""), RenderingServer.get_current_rendering_method(),
			RenderingServer.get_video_adapter_name(), DisplayServer.window_get_size()])
	lines.append("frames %d: ms median %.1f, p95 %.1f, worst %.1f; draw calls mean %.0f, max %.0f; triangles mean %.0fk, max %.0fk" % [
			f.size(), _pct(f, 0.5), _pct(f, 0.95), _pct(f, 1.0), _mean(_draws), _pct(_draws, 1.0),
			_mean(_tris) / 1000.0, _pct(_tris, 1.0) / 1000.0])
	# per role: shots fired and damage done (ships that died count too), then every survivor's state
	for side in 2:
		var by := {}
		for sh in _all[side]:
			var r: Array = by.get(sh.role, [0, 0, 0.0])
			by[sh.role] = [r[0] + 1, r[1] + sh.shots_fired, r[2] + sh.dealt]
		var parts := PackedStringArray()
		for r in by:
			parts.append("%s x%d %d shots %.0f dmg" % [r, by[r][0], by[r][1], by[r][2]])
		lines.append("%s fire: %s" % [side_names[side], ", ".join(parts)])
	# per weapon (and mount): damage dealt against what its damage per second would give over its time in the fight
	for side in 2:
		var by := {}
		for sh in _all[side]:
			for w in sh.weapons:
				var k := "%s %s" % [sh.weapon_group(w), "turret" if w.turret else "fixed"]
				var r: Array = by.get(k, [0, 0.0, 0.0])
				by[k] = [r[0] + 1, r[1] + float(w.dealt), r[2] + float(w.dmg) / float(w.reload) * float(w.up)]
		var parts := PackedStringArray()
		for k in by:
			parts.append("%s x%d %.0f of %.0f dmg (%.0f%%)" % [k, by[k][0], by[k][1], by[k][2], 100.0 * by[k][1] / maxf(by[k][2], 1.0)])
		lines.append("%s weapons: %s" % [side_names[side], ", ".join(parts)])
	for side in 2:
		for sh in ships[side]:
			var d := -1.0
			if sh._has_target():
				d = sh.position.distance_to(sh.target.position)
			lines.append("  %s %s %s hp %.0f%% weapons %d reach %.0f target %s at %.0f m, hold %s, pos %s" % [side_names[side],
					sh.role, sh.file, sh.hp / sh.hp_max * 100.0, sh.weapons.size(), sh.reach,
					sh.target.role if sh._has_target() else "-", d, sh._hold, sh.position.round()])
	lines.append("result " + result)
	var text := "\n".join(lines) + "\n"
	print(text)
	var fa := FileAccess.open(out_path if out_path != "" else RESULTS, FileAccess.WRITE)
	if fa:
		fa.store_string(text)
		fa.close()
	get_tree().quit()
