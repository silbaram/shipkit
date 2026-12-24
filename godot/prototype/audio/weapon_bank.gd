extends RefCounted
# Short, original mono samples. Frequencies are in Hz, decay constants in
# inverse seconds. A local noise source keeps the simulation RNG untouched.
const RATE := 22050
const DURATIONS := {
	"cannon": 0.34, "rotary": 0.115, "rail_cannon": 0.42, "railgun": 0.80,
	"laser": 0.22, "prism_beam": 0.58, "rocket": 0.40, "missile": 0.78,
	"vls": 0.92, "torpedo": 1.10,
	"metal": 0.22, "pierce": 0.34, "arc": 0.24, "blast": 0.56,
	"heavy": 0.94, "wreck": 1.72,
}
const IMPACT := {
	"laser": "arc", "prism_beam": "arc", "railgun": "pierce", "rail_cannon": "pierce",
	"missile": "blast", "vls": "blast", "rocket": "blast", "torpedo": "heavy",
}

static func build() -> Dictionary:
	var noise := RandomNumberGenerator.new()
	noise.seed = 11
	var bank := {}
	for cue in DURATIONS:
		bank[cue] = _synth(cue, noise)
	return bank

# Integrate an exponential pitch sweep so the pitch settles on the given note.
static func _sweep(t: float, note: float, drop: float, rate: float) -> float:
	return sin(TAU * (note * t + drop * (1.0 - exp(-rate * t)) / rate))

static func _wave(cue: String, t: float, hiss: float, mid: float, low: float) -> float:
	match cue:
		"cannon":
			return (mid * 0.95 + hiss * exp(-90*t)) * exp(-17*t) + _sweep(t, 68, 130, 38) * exp(-11*t)
		"rotary":
			var cycle := maxf(0.0, t - 0.032)
			return (hiss + mid + _sweep(t, 145, 420, 80)) * exp(-50*t) \
					+ (hiss + 0.48*sin(4100*t)) * smoothstep(0.0, 0.001, cycle) * exp(-80*cycle)
		"rail_cannon":
			var ring := sin(7430*t) + 0.57*sin(11200*t)
			return (hiss + mid) * exp(-58*t) + ring * 0.27 * exp(-16*t) \
					+ (_sweep(t, 94, 270, 65) + low) * exp(-12*t)
		"railgun":
			var discharge := maxf(0.0, t - 0.042)
			return _sweep(t, 1880, -1510, 37) * exp(-40*t) * 0.65 + smoothstep(0.0, 0.002, discharge) * ( \
					(hiss + 0.6*mid) * exp(-64*discharge) + _sweep(discharge, 88, 1470, 10) * exp(-8*discharge) * 0.42 \
					+ (_sweep(discharge, 47, 100, 29) + low) * exp(-5*discharge))
		"laser":
			return _sweep(t, 340, 1840, 14) * exp(-16*t) + hiss * exp(-52*t) * 0.16
		"prism_beam":
			var chord := _sweep(t, 196, 795, 13) + 0.52*_sweep(t, 294, 1192, 13) + 0.28*_sweep(t, 398, 1590, 13)
			return (chord * (0.8 + 0.2*cos(148*t)) + mid * 0.23) * exp(-3.4*t) * smoothstep(0.0, 0.014, t)
		"rocket":
			return (mid + hiss * 0.35) * exp(-9*t) + _sweep(t, 270, -180, 16) * exp(-16*t) * 0.5
		"missile":
			return (low * 1.6 + mid * 0.62 + hiss * 0.12) * exp(-4*t) * smoothstep(0.0, 0.045, t) \
					+ _sweep(t, 510, -389, 4.8) * exp(-7*t) * 0.33
		"vls":
			# Ejection, then ignition as the missile clears the deck.
			var burn := maxf(0.0, t - 0.10)
			return (_sweep(t, 85, 325, 52) + mid) * exp(-32*t) \
					+ (low*1.8 + mid*0.7 + hiss*0.20) * smoothstep(0.0, 0.03, burn) * exp(-4*burn)
		"torpedo":
			return (_sweep(t, 48, 155, 19) + low) * exp(-5*t) \
					+ (mid*0.35 + low*1.5 + _sweep(t, 165, -110, 3)*0.32) * smoothstep(0.0, 0.16, t) * exp(-2.8*t)
		"metal":
			return (hiss + mid) * exp(-38*t) + (sin(2540*t) + 0.5*sin(6350*t)) * exp(-21*t) * 0.46
		"pierce":
			return (hiss + mid) * exp(-29*t) + (sin(5240*t) + 0.67*sin(9015*t)) * exp(-15*t) * 0.33
		"arc":
			return (hiss - mid) * exp(-17*t) * (0.6 + 0.4*cos(306*t)) + _sweep(t, 820, -690, 12) * exp(-20*t) * 0.52
		"blast":
			return (low + mid + hiss * 0.45) * exp(-8*t) + _sweep(t, 66, 140, 42) * exp(-12*t)
		"heavy":
			return (mid + hiss * 0.5) * exp(-12*t) + (low*1.7 + _sweep(t, 45, 124, 21)) * exp(-4.5*t)
		"wreck":
			# Hull rupture, a low rolling second shock and a fading debris tail.
			var tail := maxf(t - 0.18, 0.0)
			return (hiss*0.48 + mid) * exp(-9*t) + (low*1.25 + _sweep(t, 43, 110, 20)) * exp(-3.4*t) \
					+ (low*1.7 + mid*0.52 + _sweep(tail, 57, 45, 10)*0.56) * smoothstep(0.0, 0.035, tail) * exp(-2.7*tail)
	return 0.0

static func _synth(cue: String, noise: RandomNumberGenerator) -> AudioStreamWAV:
	var n := roundi(float(DURATIONS[cue]) * RATE)
	var wave := PackedFloat32Array()
	wave.resize(n)
	var mid := 0.0
	var low := 0.0
	var peak := 0.00001
	for i in n:
		var white := noise.randf_range(-1.0, 1.0)
		mid += 0.32 * (white - mid)
		low += 0.047 * (white - low)
		var sample := _wave(cue, float(i) / RATE, white, mid * 1.65, low * 4.0)
		wave[i] = sample * minf(1.0, i / 20.0) * minf(1.0, (n-1-i) / 480.0)
		peak = maxf(peak, absf(wave[i]))
	var pcm := PackedByteArray()
	pcm.resize(n * 2)
	for i in n:
		pcm.encode_s16(i * 2, roundi(wave[i] / peak * 0.9 * 32767.0))
	var sample := AudioStreamWAV.new()
	sample.format = AudioStreamWAV.FORMAT_16_BITS
	sample.mix_rate = RATE
	sample.data = pcm
	return sample
