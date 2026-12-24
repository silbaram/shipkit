shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

// INSTANCE_CUSTOM = diameter in metres, minimum pixels, ImpactEffects kind, age.
// No TIME dependency. Camera changes affect detail and brightness only.
varying vec4 tint;
varying float kind;
varying float age;
varying float pixels;

void vertex() {
	vec3 c = (MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float d = max(-c.z, 0.01);
	// Vulkan can invert the projection Y axis. A pixel always spans a positive distance.
	float mpp = d / (0.5 * VIEWPORT_SIZE.y * abs(PROJECTION_MATRIX[1][1]));
	pixels = INSTANCE_CUSTOM.x / mpp;
	float s = max(INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y * mpp);
	tint = COLOR;
	kind = INSTANCE_CUSTOM.z;
	age = INSTANCE_CUSTOM.w;
	// Surface glints must clear the armour. Keep the expanding cloud at the
	// wreck so it doesn't approach the camera as its radius increases.
	float lift = (kind < 1.5 || kind > 3.5) ? 0.6 : 0.14 + 0.25 * (1.0 - smoothstep(0.0, 0.14, age));
	c -= c / max(length(c), 0.001) * min(s * lift, d * 0.5);
	POSITION = PROJECTION_MATRIX * vec4(c + vec3(VERTEX.xy * s, 0.0), 1.0);
}

float hash21(vec2 p) {
	vec3 h = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	h += dot(h, h.yzx + 33.33);
	return fract((h.x + h.y) * h.z);
}

float field(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = fract(p);
	f = f*f*(3.0-2.0*f);
	return mix(mix(hash21(cell), hash21(cell + vec2(1.0,0.0)), f.x),
		mix(hash21(cell + vec2(0.0,1.0)), hash21(cell + vec2(1.0)), f.x), f.y);
}

void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	float r = length(q);
	vec3 light;
	if (kind < 0.5) {
		// Muzzle, missile head or fuel expiry.
		float a = exp(-r*r*9.0) + exp(-r*r*40.0);
		light = mix(tint.rgb, vec3(1.0), exp(-r*r*30.0)) * a * 2.0 * (1.0 - age);
	} else if (kind > 3.5) {
		// A local hot spot, with a narrow glint across the contact point.
		bool rail = kind > 4.5;
		float core = exp(-r*r*(rail ? 30.0 : 14.0));
		float glint = rail ? exp(-abs(q.y)*27.0 - abs(q.x)*1.3) : exp(-abs(q.y)*19.0 - abs(q.x)*2.8);
		light = mix(tint.rgb, vec3(1.0), core) * (2.7*core + 1.4*glint);
		light *= (1.0 - age) * mix(0.06, 1.0, smoothstep(2.5, 12.0, pixels));
	} else {
		bool primary = kind > 1.5 && kind < 2.5;
		bool secondary = kind > 2.5;
		float detail = smoothstep(10.0, 60.0, pixels);
		float n = 0.5;
		if (pixels > 10.0) {
			// Two rolling scales and a fine broken edge, all tied to game age.
			// The otherwise unused alpha channel carries a stable phase per blast.
			vec2 p = q * (3.5 + age) + vec2(5.3*kind, 1.1 - 1.7*age) + tint.a*13.0;
			n = 0.57 * field(p) + 0.29 * field(p.yx * 2.5 + vec2(age*3.0, -1.0));
			n += 0.14 * field(p * 7.0 - vec2(0.0, age*4.0));
			n = mix(0.5, n, detail);
		}
		float front = r + (0.5 - n) * 0.68;
		float body = 1.0 - smoothstep(0.28, 0.79, front + age*0.18);
		float heat = clamp(1.1 + (n-0.5)*1.9 - r*0.87 - age*1.15, 0.0, 1.0);
		vec3 flame = mix(vec3(0.55,0.045,0.006), tint.rgb, smoothstep(0.04, 0.68, heat));
		flame = mix(flame, vec3(1.0,0.84,0.52), smoothstep(0.65,1.0,heat));
		float envelope = 1.0 - smoothstep(0.12, 1.0, age);
		light = flame * body * (0.38 + 1.55*heat) * envelope;
		if (primary) {
			float edge = r - mix(0.54, 0.94, smoothstep(0.0, 0.45, age)) + (n - 0.5)*0.04;
			float shell = exp(-edge*edge*3100.0) * (1.0 - smoothstep(0.06, 0.45, age));
			light += vec3(1.0,0.62,0.26) * shell * detail * (0.04 + 0.46*n);
			light += vec3(1.0,0.94,0.8) * exp(-r*r*15.0 - age*12.0) * 1.7;
		}
		float strength = secondary ? 0.64 : 0.9;
		float distant = primary ? 0.34 : (secondary ? 0.04 : 0.16);
		light *= strength * mix(distant, 1.0, smoothstep(4.0, 54.0, pixels));
	}
	ALBEDO = light * (1.0 - smoothstep(0.92, 1.0, r));
}
