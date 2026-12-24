// Both materials use the same rotating frame and the same seekable clock.
// xyz are orthogonal directions on the unit star, w is scale / timing offset.
uniform vec4 active_sites[12];
uniform vec4 active_axes[12];
uniform float phase;
uniform int temperature = 9800;

float eruption(float offset) {
	// Whole cycles in four turns keep the 840 s clock wrap continuous.
	float t = fract(phase*(3.5 + 0.25*floor(offset*13.0)) + offset);
	return smoothstep(0.07,0.21,t)*(1.0-smoothstep(0.24,0.62,t));
}

vec3 plasma_colour() {
	if (temperature < 4500) { return vec3(1.0,0.23,0.055); }
	if (temperature < 7500) { return vec3(1.0,0.63,0.13); }
	return vec3(0.44,0.70,1.0);
}
