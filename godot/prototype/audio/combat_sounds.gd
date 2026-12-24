extends Node
# One shared spatial mix for command, spectator and test flight.
const Bank := preload("res://audio/weapon_bank.gd")
const CAPACITY := 12
const RETRIGGER_S := 0.045
const OVERRIDE_RATIO := 2.0
# Linear level at the source and distance (metres) to the -3 dB point.
const LEVEL := {
	"cannon": Vector2(0.46, 235), "rotary": Vector2(0.34, 165),
	"rail_cannon": Vector2(0.48, 275), "railgun": Vector2(0.59, 370),
	"laser": Vector2(0.26, 185), "prism_beam": Vector2(0.37, 330),
	"rocket": Vector2(0.42, 220), "missile": Vector2(0.54, 280),
	"vls": Vector2(0.52, 295), "torpedo": Vector2(0.58, 340),
	"metal": Vector2(0.33, 185), "arc": Vector2(0.34, 190),
	"pierce": Vector2(0.44, 270), "blast": Vector2(0.52, 310),
	"heavy": Vector2(0.62, 380), "wreck": Vector2(0.74, 550),
}

class Voice extends AudioStreamPlayer3D:
	var cue := ""
	var gain := 0.0
	var weight := 1.0

var _camera: Camera3D
var _bank: Dictionary
var _players: Array[Voice] = []
var _noise := RandomNumberGenerator.new()
var _pending := {}
var _cooldown := {}
var _paused := false

func _init(camera: Camera3D) -> void:
	_camera = camera
	_noise.seed = 73

func _ready() -> void:
	_bank = Bank.build()
	for i in CAPACITY:
		var voice := Voice.new()
		# Keep Godot's stereo placement, but apply distance exactly once below.
		voice.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
		voice.panning_strength = 0.85
		add_child(voice)
		_players.append(voice)

func reset() -> void:
	_pending.clear()
	_cooldown.clear()
	for voice in _players:
		voice.stop()

func pause(value: bool) -> void:
	if value == _paused:
		return
	_paused = value
	for voice in _players:
		voice.stream_paused = value

func fire(kind: String, at: Vector3, size: float, pilot: bool) -> void:
	_queue(kind, at, clampf(1.12 - 0.12 * size, 0.72, 1.1), 1.6 if pilot else 1.0)

func impact(kind: String, at: Vector3, killed: bool, length: float) -> void:
	if killed:
		_queue("wreck", at, clampf(1.19 - length * 0.008, 0.68, 1.15), 3.0)
	else:
		_queue(Bank.IMPACT.get(kind, "metal"), at, 1.0, 1.15)

func _gain(cue: String, at: Vector3) -> float:
	var d := at.distance_to(_camera.global_position)
	var level: Vector2 = LEVEL[cue]
	var ratio := d / level.y
	return level.x * (1.0 - smoothstep(1700.0, 3200.0, d)) / sqrt(1.0 + ratio * ratio)

func _queue(cue: String, at: Vector3, pitch: float, weight: float) -> void:
	if _paused or not _bank.has(cue):
		return
	var gain := _gain(cue, at)
	# A broadside or several fixed steps in one frame can request the same
	# sample dozens of times. Keep only the most audible instance.
	if gain < 0.008 or (_pending.has(cue) and _pending[cue].score >= gain * weight):
		return
	_pending[cue] = {"at": at, "pitch": pitch, "weight": weight, "score": gain * weight}

func _available(score: float) -> Voice:
	var best: Voice
	for voice in _players:
		if not voice.playing:
			return voice
		# Fading tails yield before new transients, especially a hull rupture.
		var priority := voice.gain * voice.weight / (1.0 + 5.0 * voice.get_playback_position())
		if priority < score:
			score = priority
			best = voice
	return best

func mix_frame(delta: float) -> void:
	if _paused:
		return
	# Age the guard before deciding which events from this frame can play.
	# Otherwise a slow frame adds its entire duration to the 45 ms window.
	for cue in _cooldown.keys():
		_cooldown[cue].remaining -= delta
		if _cooldown[cue].remaining <= 0.0:
			_cooldown.erase(cue)
	for voice in _players:
		if voice.playing:
			voice.gain = _gain(voice.cue, voice.global_position)
			if voice.gain < 0.008:
				voice.stop()
	for cue in _pending:
		var request: Dictionary = _pending[cue]
		# A distant hit should not silence a much closer one on the next frame.
		if _cooldown.has(cue) and request.score < _cooldown[cue].score * OVERRIDE_RATIO:
			continue
		var voice := _available(request.score)
		if voice == null:
			continue
		voice.cue = cue
		voice.weight = request.weight
		voice.gain = request.score / request.weight
		voice.global_position = request.at
		voice.stream = _bank[cue]
		voice.pitch_scale = request.pitch * _noise.randf_range(0.96, 1.04)
		voice.play()
		_cooldown[cue] = {"remaining": RETRIGGER_S, "score": request.score}
	_pending.clear()
	# The mono samples peak at 0.9. Bound their combined gain before stereo
	# panning, including sounds already playing when the camera moved.
	var total := 0.0
	for voice in _players:
		if voice.playing:
			total += voice.gain
	for voice in _players:
		if voice.playing:
			voice.volume_db = linear_to_db(voice.gain / maxf(1.0, total))
