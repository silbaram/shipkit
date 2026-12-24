shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec3 eye;
uniform vec3 vel;                  // the flown ship's velocity, m/s
uniform float box = 200.0;
uniform float speck = 0.2;
uniform float streak = 0.035;      // seconds of motion a streak shows
uniform vec4 tint : source_color = vec4(0.42, 0.47, 0.58, 1.0);
varying float fade;
float h(uint n) {
	n = n * 747796405u + 2891336453u;
	n = ((n >> ((n >> 28u) + 4u)) ^ n) * 277803737u;
	return float((n >> 22u) ^ n) / 4294967295.0;
}
void vertex() {
	uint id = uint(INSTANCE_ID) * 3u;
	vec3 u = vec3(h(id), h(id + 1u), h(id + 2u));
	vec3 w = eye + mod(u * box - eye + box * 0.5, box) - box * 0.5;
	float d = length(w - eye);
	fade = (1.0 - smoothstep(box * 0.25, box * 0.5, d)) * smoothstep(speck * 6.0, speck * 25.0, d);
	vec4 head = VIEW_MATRIX * vec4(w, 1.0);
	vec4 tail = VIEW_MATRIX * vec4(w + vel * streak, 1.0);    // the speck streams back past the ship
	vec4 hp = PROJECTION_MATRIX * head;
	vec4 tp = PROJECTION_MATRIX * tail;
	vec2 dir = tp.xy / tp.w - hp.xy / hp.w;
	vec2 n = length(dir) > 1e-5 ? normalize(vec2(-dir.y, dir.x)) : vec2(1.0, 0.0);
	vec4 v = mix(head, tail, VERTEX.y + 0.5);
	vec4 c = PROJECTION_MATRIX * v;
	// width in view space at this depth, along the screen-space normal of the streak
	c.xy += n * VERTEX.x * 2.0 * speck * PROJECTION_MATRIX[0][0] ;
	POSITION = c;
}
void fragment() {
	float r = abs(UV.x - 0.5) * 2.0;
	ALBEDO = tint.rgb * fade * (1.0 - smoothstep(0.2, 1.0, r)) * mix(0.25, 1.0, UV.y);     // bright at the head (UV.y 1), dim at the tail
}
