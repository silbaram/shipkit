extends "battle_scene.gd"
# Run with the Dummy audio driver. Measure the stereo mix after 3D panning
# without routing any test signal to the user's speakers.
const WEAPONS := ["cannon", "rotary", "rail_cannon", "railgun", "laser", "prism_beam", "rocket", "missile", "vls", "torpedo"]
const HITS := ["metal", "pierce", "arc", "blast", "heavy", "wreck"]
var mixer
var camera: Camera3D
var capture := AudioEffectCapture.new()

func active() -> Array:
	return mixer._players.filter(func(v): return v.playing)

func source(x: float, z: float) -> Vector3:
	return camera.global_transform * Vector3(x, 0, -z)

func signal_stats(frames: PackedVector2Array) -> Vector3:
	var energy := Vector2.ZERO
	var peak := 0.0
	for frame in frames:
		energy += frame * frame
		peak = maxf(peak, maxf(absf(frame.x), absf(frame.y)))
	return Vector3(energy.x, energy.y, peak)

func read_mix() -> PackedVector2Array:
	var n := capture.get_frames_available()
	check(n > 0, "audio driver supplied samples")
	return capture.get_buffer(n) if n > 0 else PackedVector2Array()

func settle_scene() -> void:
	# First-frame shader work can take longer than an entire sound. The
	# dummy mixer runs independently, even while the renderer is blocked.
	for i in 3:
		await RenderingServer.frame_post_draw

func finish_cue() -> void:
	# 3D playback starts on a physics tick. Wait for the voice to finish,
	# not just a SceneTreeTimer that can expire during the starting frame.
	await physics_frame
	var deadline := Time.get_ticks_msec() + 4000
	while not active().is_empty() and Time.get_ticks_msec() < deadline:
		await process_frame
	check(active().is_empty(), "cue completed")
	await create_timer(0.16).timeout

func save_mix(label: String, frames: PackedVector2Array) -> void:
	if folder == "":
		return
	var wave := AudioStreamWAV.new()
	wave.mix_rate = roundi(AudioServer.get_mix_rate())
	wave.format = AudioStreamWAV.FORMAT_16_BITS
	wave.stereo = true
	var pcm := PackedByteArray()
	pcm.resize(frames.size() * 4)
	for i in frames.size():
		pcm.encode_s16(4*i, roundi(clampf(frames[i].x, -1, 1) * 32767))
		pcm.encode_s16(4*i+2, roundi(clampf(frames[i].y, -1, 1) * 32767))
	wave.data = pcm
	check(wave.save_to_wav(folder.path_join(label + ".wav")) == OK, "save " + label)

func probe(x: float, z: float) -> Vector3:
	mixer.reset()
	await create_timer(0.12).timeout
	capture.clear_buffer()
	mixer.fire("cannon", source(x, z), 1.0, false)
	mixer.mix_frame(0.01)
	await finish_cue()
	return signal_stats(read_mix())

func spatial() -> void:
	var left := await probe(-60, 60)
	var right := await probe(60, 60)
	var far := await probe(600, 600)
	print("STEREO energy L/R and peak ", left, " ", right, " far ", far)
	check(left.x > left.y * 1.35 and right.y > right.x * 1.35, "camera-relative stereo")
	check(right.z > 0.02 and far.z > 0.001 and far.z < right.z * 0.5, "audible distance rolloff")
	mixer.reset()
	mixer.fire("railgun", source(0, 3300), 1.0, false)
	check(mixer._pending.is_empty(), "inaudible shots culled")
	var start := camera.global_position
	mixer.impact("", source(0, 50), true, 50.0)
	mixer.mix_frame(0.01)
	var voice = active().front()
	var near_db: float = voice.volume_db
	camera.global_position += camera.global_basis.z * 1150.0
	mixer.mix_frame(0.01)
	check(voice.volume_db < near_db - 5.0, "camera movement changes active tail")
	camera.global_position = start
	mixer.reset()

func competing_hits() -> void:
	# A distant port-side hit precedes a nearby starboard hit by one step.
	await create_timer(0.15).timeout
	capture.clear_buffer()
	mixer.impact("cannon", source(-720, 720), false, 10.0)
	mixer.mix_frame(game.STEP)
	await physics_frame
	var near := source(60, 60)
	mixer.impact("cannon", near, false, 10.0)
	mixer.mix_frame(game.STEP)
	check(active().any(func(v): return v.global_position.is_equal_approx(near)), "near hit overrides distant guard")
	await finish_cue()
	var frames := read_mix()
	var level := signal_stats(frames)
	print("COMPETING energy L/R and peak ", level)
	check(level.y > level.x * 1.35 and level.z < 1.0, "near hit audible on the correct side")
	save_mix("competing", frames)
	mixer.reset()

func limits() -> void:
	var at := source(0, 20)
	for i in 100:
		mixer.fire("cannon", source(0, 20+i), 1.0, false)
	check(mixer._pending.size() == 1 and mixer._pending.cannon.at == at, "coalesce a broadside")
	mixer.mix_frame(0.016)
	mixer.fire("cannon", at, 1.0, false)
	mixer.mix_frame(0.032)
	check(active().size() == 1, "short retrigger guard")
	mixer.fire("cannon", at, 1.0, false)
	mixer.mix_frame(0.016)
	check(active().size() == 2, "retrigger after 48 ms without an extra silent frame")
	var state: int = game.rng.state
	for cue in WEAPONS + HITS:
		mixer._queue(cue, at, 1.0, 3.0 if cue == "wreck" else 1.0)
	mixer.mix_frame(0.016)
	check(active().size() == 12 and mixer._players.size() == 12, "bounded pool")
	check(active().any(func(v): return v.cue == "wreck"), "destruction wins a busy slot")
	var sum := 0.0
	for voice in active():
		sum += db_to_linear(voice.volume_db)
	check(sum <= 1.001 and game.rng.state == state, "bounded mix and independent RNG")
	await create_timer(0.12).timeout
	key(KEY_SPACE)
	check(game.paused and active().all(func(v): return v.stream_paused), "pause active sounds")
	await create_timer(0.15).timeout
	capture.clear_buffer()
	await create_timer(0.15).timeout
	check(signal_stats(read_mix()).z < 0.0001, "silent pause")
	key(KEY_SPACE)
	await create_timer(0.15).timeout
	check(signal_stats(read_mix()).z > 0.0001, "resume audible tail")
	key(KEY_M)
	game._update_hud()
	check(not game.sound and not hud.audible and active().is_empty(), "M cuts off active voices")
	await picture("01_muted")
	key(KEY_M)
	check(game.sound and mixer._pending.is_empty() and active().is_empty(), "no backlog after unmute")

func check_routes() -> void:
	var sh = game.ships[0][0]
	var t = game.ships[1][0]
	var w: Dictionary = sh.weapons[0]
	sh.target = t
	var at: Vector3 = sh._muzzle(w)
	sh._shoot(w, at, t.position, at.distance_to(t.position))
	check(mixer._pending.has(sh.weapon_group(w)), "AI muzzle")
	var expected := {"cannon":"metal", "railgun":"pierce", "prism_beam":"arc", "missile":"blast", "torpedo":"heavy"}
	for kind in expected:
		mixer.reset()
		var shot := {"kind": "missile" if kind == "torpedo" else kind, "launcher": kind, "dealt": 0.0}
		t.damage(0.01, t.position, sh, shot)
		check(mixer._pending.keys() == [expected[kind]], kind + " impact")
	mixer.reset()
	t.damage(t.hp, t.position + Vector3.RIGHT * t.radius, sh, w)
	t.damage(1.0, t.position, sh, w)
	check(mixer._pending.keys() == ["wreck"], "lethal shot has no extra hit")
	check(mixer._pending.wreck.at == game.fx.glow_pos[-1], "wreck sound centred on breakup")
	game._process(0.0)
	game._to_menu()
	check(active().is_empty() and mixer._pending.is_empty() and mixer._cooldown.is_empty(), "clean menu")
	game.targets_on = false
	game._start_flight()
	var found := {}
	for i in game.catalog.size():
		game.pick = i
		game._fly(game.catalog[i], Vector3.ZERO, 0.0, 0.0)
		var ship = game.pilot
		for weapon in ship.weapons:
			var kind: String = ship.weapon_group(weapon)
			if found.has(kind):
				continue
			var start: Vector3 = ship._muzzle(weapon)
			ship._shoot_free(weapon, start, start + Vector3.FORWARD * 200.0)
			check(mixer._pending.keys() == [kind], "one sample per " + kind + " socket shot")
			found[kind] = true
			mixer.reset()
	print("WEAPON sockets ", found.keys())
	for cue in WEAPONS:
		check(found.has(cue), "socket for " + cue)
	game._to_menu()
	game.pick = 0
	game.targets_on = true
	game._start_flight()
	var pilot = game.pilot
	var gun: Dictionary = pilot.weapons[0]
	var muzzle: Vector3 = pilot._muzzle(gun)
	pilot._shoot_free(gun, muzzle, muzzle + Vector3.FORWARD * 100.0)
	check(mixer._pending.has(pilot.weapon_group(gun)), "manual muzzle")
	mixer.reset()
	var dummy = game.ships[1][0]
	pilot.manual = false
	pilot.target = dummy
	pilot._shoot(gun, muzzle, dummy.position, muzzle.distance_to(dummy.position))
	check(mixer._pending.has(pilot.weapon_group(gun)), "automatic flight muzzle")
	mixer.reset()
	dummy.damage(dummy.hp, dummy.position, pilot)
	check(mixer._pending.keys() == ["wreck"], "one dummy explosion")
	if game.bodies and game.bodies.moving:
		key(KEY_O)
		check(game.observatory.visible and mixer._paused, "observation freezes audio")
		key(KEY_M)
		check(game.sound, "map key leaves audio alone")
		key(KEY_ESCAPE)
		check(not mixer._paused and not game.observatory.visible, "flight restores audio")
	key(KEY_M)
	check(not game.sound and mixer._pending.is_empty(), "mute drops pending voices")
	game._to_menu()
	game.watch = true
	game.size = "large"
	game._start()
	check(game._sounds == mixer and not game.sound and not hud.audible, "restart retains mute and pool")
	key(KEY_M)
	check(game.sound and hud.watching, "spectator toggle")

func audition(label: String, cues: Array) -> void:
	var reel := PackedVector2Array()
	for cue in cues:
		mixer.reset()
		capture.clear_buffer()
		mixer._queue(cue, source(0, 45), 1.0, 1.0)
		mixer.mix_frame(0.01)
		await finish_cue()
		var frames := read_mix()
		var level := signal_stats(frames)
		check(level.z > 0.015 and level.z < 1.0, cue + " audible and unclipped")
		save_mix(cue, frames)
		reel.append_array(frames)
	save_mix(label, reel)

func fleet() -> void:
	game.tracking.release()
	for i in 720:
		game._step(game.STEP)
	game.camrig.look(Vector3.ZERO, 350)
	game.camrig.snap()
	mixer.reset()
	game._process(0.0)
	await settle_scene()
	capture.clear_buffer()
	var start := Time.get_ticks_usec()
	var last := start
	var most := 0
	while Time.get_ticks_usec() - start < 4000000:
		await process_frame
		var now := Time.get_ticks_usec()
		game._process(minf((now-last) / 1000000.0, 0.1))
		last = now
		most = maxi(most, active().size())
	var frames := read_mix()
	var level := signal_stats(frames)
	print("BATTLE voices ", most, " stereo energy and peak ", level)
	check(level.z > 0.01 and level.z < 1.0 and most >= 2 and most <= 12, "50 vs 50 output")
	save_mix("battle", frames)
	await picture("02_watch")
	game._to_menu()
	check(active().is_empty(), "no battle tail in menu")
	# Let the audio thread drain the last output block before measuring
	# silence and releasing the capture effect.
	await create_timer(0.20).timeout
	capture.clear_buffer()
	await create_timer(0.15).timeout
	check(signal_stats(read_mix()).z < 0.0001, "silent menu after combat")

func run() -> void:
	if not await begin():
		return
	camera = game.camrig.cam
	mixer = game._sounds
	if "--sound=0" in OS.get_cmdline_user_args():
		check(not game.sound and not hud.audible, "muted launch")
		key(KEY_M)
	var seen := []
	for cue in WEAPONS + HITS:
		var wave: AudioStreamWAV = mixer._bank[cue]
		check(wave.data.decode_s16(0) == 0 and wave.data.decode_s16(wave.data.size()-2) == 0, cue + " clean edges")
		check(not seen.has(wave.data), cue + " unique wave")
		seen.append(wave.data)
	capture.buffer_length = 6.0
	var index := AudioServer.get_bus_effect_count(0)
	AudioServer.add_bus_effect(0, capture)
	await settle_scene()
	await spatial()
	await competing_hits()
	await limits()
	check_routes()
	await settle_scene()
	if folder != "":
		await audition("weapons", WEAPONS)
		await audition("impacts", HITS)
	await fleet()
	AudioServer.remove_bus_effect(0, index)
	print("SOUNDS failures ", failures)
	quit(0 if failures == 0 else 1)
