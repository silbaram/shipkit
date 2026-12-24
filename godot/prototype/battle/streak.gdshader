shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform float energy = 2.2;
varying vec4 tint;
varying float debris;
varying float age;
void vertex() {
	vec3 a = (MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;             // the streak's start, view space
	vec3 b = (MODELVIEW_MATRIX * vec4(1.0, 0.0, 0.0, 1.0)).xyz;             // its end (instance basis x)
	vec3 p = mix(a, b, VERTEX.x);
	vec3 side = cross(b - a, p);                                             // across the streak, seen from the camera
	float sl = length(side);
	side = sl > 1e-7 ? side / sl : vec3(0.0, 1.0, 0.0);
	float d = max(-p.z, 0.01);
	float mpp = d / (0.5 * VIEWPORT_SIZE.y * abs(PROJECTION_MATRIX[1][1])); // positive on flipped viewports too
	float w = max(INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y * mpp);              // width: metres, or the smallest in px
	p += side * VERTEX.y * w;
	tint = COLOR;
	debris = INSTANCE_CUSTOM.z;
	age = INSTANCE_CUSTOM.w;
	if (debris > 0.5) {
		// Fragments smaller than a pixel shouldn't turn into a spray of distant stars.
		tint.a *= smoothstep(0.16, 0.58, INSTANCE_CUSTOM.x / mpp);
	}
	POSITION = PROJECTION_MATRIX * vec4(p, 1.0);
}
void fragment() {
	float e = 1.0 - abs(UV.y * 2.0 - 1.0);                                  // 1 on the axis, 0 at the edges
	float along = smoothstep(0.0, 0.25, UV.x);                               // the tail fades in
	if (debris > 0.5) {
		float tip = smoothstep(0.65, 1.0, UV.x);
		vec3 ember = mix(tint.rgb, vec3(0.55, 0.07, 0.012), age);
		vec3 hot = mix(ember, vec3(1.0, 0.92, 0.7), tip * (1.0 - age));
		ALBEDO = hot * (0.55 + 2.1 * tip) * energy * tint.a * e * along;
	} else {
		float core = smoothstep(0.6, 1.0, e);
		ALBEDO = mix(tint.rgb, vec3(1.0), core * 0.6) * energy * tint.a * e * e * along;
	}
}
