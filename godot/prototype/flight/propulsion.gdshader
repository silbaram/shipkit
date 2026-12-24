shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

// The instance starts at the nozzle or a historical nozzle position.
// Its local -Z spans the segment. UV.x runs from the ship toward the tail.
varying vec3 hue;
varying float mode;
varying float power;
varying float boost;
varying float age;
void vertex() {
	vec3 p = MODELVIEW_MATRIX[3].xyz;
	vec3 line = -MODELVIEW_MATRIX[2].xyz;
	vec3 eye = -p / max(length(p), 0.001);
	vec3 axis = normalize(line);
	float width = length(MODELVIEW_MATRIX[0].xyz);
	float facing = dot(eye, axis);
	float pixels = width * 0.5 * VIEWPORT_SIZE.y * abs(PROJECTION_MATRIX[1][1]) / max(-p.z, 0.001);
	hue = COLOR.rgb;
	mode = INSTANCE_CUSTOM.x;
	power = INSTANCE_CUSTOM.y;
	boost = INSTANCE_CUSTOM.z;
	age = 0.0;
	if (mode < 0.5) {
		// When the mouth is resolved, let the mesh show its liner and
		// luminous ring. Keep the existing distant flare and bow cutoff.
		float close = smoothstep(10.0, 32.0, pixels);
		power *= smoothstep(-0.08, 0.65, facing);
		power *= 1.0 - 0.94 * close * smoothstep(0.4, 0.98, facing);
		p += axis * (0.08 * width);
		p.xy += VERTEX.xy * width * mix(1.0, 0.56, close);
	} else if (mode > 1.5) {
		// Trail data = 2 + starting age, ending age, start and end edge angles.
		age = mix(mode - 2.0, INSTANCE_CUSTOM.y, UV.x);
		float edge = mix(INSTANCE_CUSTOM.z, INSTANCE_CUSTOM.w, UV.x);
		p += UV.x * line;
		power = COLOR.a * smoothstep(width, 8.0 * width, -p.z);
		p.xy += vec2(cos(edge), sin(edge)) * VERTEX.y * width * (1.0 - 0.64 * age);
	} else {
		vec3 side = cross(axis, eye);
		float aspect = length(side);
		side /= max(aspect, 0.0001);
		// A foreshortened jet should not paint over the nozzle on axis.
		float close = smoothstep(5.0, 14.0, pixels);
		power *= smoothstep(mix(0.025, 0.12, close), mix(0.24, 0.65, close), aspect);
		p += UV.x * line;
		p += VERTEX.y * width * 1.65 * side;
	}
	POSITION = PROJECTION_MATRIX * vec4(p, 1.0);
}

void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	vec3 light;
	if (mode < 0.5) {
		float r2 = dot(q, q);
		light = hue * (0.6 * exp(-5.0*r2) + 1.45 * exp(-17.0*r2));
		light += vec3(1.25) * exp(-31.0*r2);
	} else if (mode < 1.5) {
		float x = UV.x;
		float taper = 1.0 - smoothstep(0.0, 1.0, x);
		// The bright cells spread with thrust, with no wall-clock animation
		// while the simulation is paused.
		float cell = 0.5 + 0.5 * cos(mix(22.0, 17.5, boost)*x - 0.9);
		float y = abs(q.y) / (0.36 + 0.64*taper);
		float core = exp(-y*y*(25.0 - 10.0*cell));
		float halo = exp(-y*y*5.5);
		light = hue * (0.8*halo + 1.45*core) + vec3(1.0) * core * (0.28 + cell * (0.34 + 0.8*boost));
		light *= taper * (1.0 - smoothstep(0.82, 1.0, y));
	} else {
		float fade = 1.0 - smoothstep(0.0, 1.0, age);
		float profile = exp(-q.y*q.y*5.5) + 0.65 * exp(-q.y*q.y*29.0);
		// Avoid a second bright core where the ribbon overlaps the jet.
		light = hue * profile * fade * mix(0.09, 0.37, smoothstep(0.0, 0.26, age));
	}
	ALBEDO = light * power;
}
