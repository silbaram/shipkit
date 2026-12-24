shader_type sky;
// Shows space-3d's six face PNGs as the sky, using the same face bases as the generator.
uniform sampler2D f_front : source_color, filter_linear, repeat_disable;
uniform sampler2D f_back : source_color, filter_linear, repeat_disable;
uniform sampler2D f_left : source_color, filter_linear, repeat_disable;
uniform sampler2D f_right : source_color, filter_linear, repeat_disable;
uniform sampler2D f_top : source_color, filter_linear, repeat_disable;
uniform sampler2D f_bottom : source_color, filter_linear, repeat_disable;
uniform bool stellar_color = false;
// Negative in the menu, observatory and viewers that use the original sky.
uniform float point_brightness = -1.0;

// Decide once per source texel, before interpolation. Screen-space noise would
// make the same star blink on every small camera motion. The two diagonal
// half-texel samples include the centre and six surrounding texels.
vec3 point_texel(sampler2D face, vec2 pixel, vec2 step_uv, out vec3 star) {
	star = vec3(0.0);
	vec2 uv = (pixel + 0.5) * step_uv;
	vec3 c = textureLod(face, uv, 0.0).rgb;
	float white = min(c.r, min(c.g, c.b));
	if (white < 0.006) { return c; }
	vec3 near_sum = textureLod(face, uv - 0.5 * step_uv, 0.0).rgb
			+ textureLod(face, uv + 0.5 * step_uv, 0.0).rgb;
	vec3 base = max((2.0 * near_sum - c) / 3.0, vec3(0.0));
	float contrast = white - max(base.r, max(base.g, base.b));
	// Leave diffuse colour and extended light sources alone.
	float isolated = smoothstep(0.006, 0.026, contrast) * smoothstep(0.45, 0.88, contrast / white);
	uint h = uint(pixel.x) * 1664525u + uint(pixel.y) * 1013904223u;
	h = (h ^ (h >> 16u)) * 2246822519u;
	float keep = float((h >> 30u) & 1u);
	float gain = keep * pow(point_brightness, 2.2);
	vec3 filtered = mix(c, base + (c - base) * gain, isolated);
	// Separate compact peaks from the colour that still needs linear interpolation.
	star = filtered * smoothstep(0.005, 0.025, max(contrast, 0.35 * white));
	return filtered - star;
}

vec3 point_sky(sampler2D face, vec2 uv, vec2 step_uv, float footprint) {
	vec2 p = clamp(uv / step_uv - 0.5, vec2(0.0), 1.0 / step_uv - 1.0);
	vec2 mid = floor(p + 0.5);
	// Near a cube corner one screen pixel can cover several source texels.
	// Widen the core there, keeping the outer support inside a 3x3 neighbourhood.
	float span = footprint / step_uv.x;
	float width = clamp(span, 1.0, 1.5);
	float core = mix(0.31, 0.58, smoothstep(1.45, 2.05, span));
	vec3 base = vec3(0.0);
	vec3 peak = vec3(0.0);
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 pixel = mid + vec2(float(i), float(j));
			vec2 dist = abs(p - pixel);
			if (max(dist.x, dist.y) >= width) { continue; }
			vec3 star;
			vec3 v = point_texel(face, clamp(pixel, vec2(0.0), 1.0 / step_uv - 1.0), step_uv, star);
			vec2 linear = max(vec2(0.0), 1.0 - dist);
			base += v * linear.x * linear.y;
			vec2 w = 1.0 - smoothstep(vec2(core * width), vec2(width), dist);
			peak = max(peak, star * w.x * w.y);
		}
	}
	// A wider footprint spreads each peak over more pixels. Limit the extra
	// light while keeping the weakest distant points visible.
	float gain = mix(0.61, 0.41, smoothstep(1.0, 1.6, span));
	gain += 0.05 * (1.0 - smoothstep(0.55, 0.75, point_brightness));
	return base + peak * gain;
}
// Use faint, slowly varying temperature zones anchored to sky directions. Only the
// neutral peaks and their immediate neighbours change. No new stars or time noise.
vec3 sky_texel(sampler2D face, vec2 uv, vec3 dir, bool playing, float footprint) {
	vec3 c = texture(face,uv).rgb;
	if (!stellar_color) { return c; }
	vec2 step_uv = 1.0 / vec2(textureSize(face,0));
	vec3 east = texture(face,uv+vec2(step_uv.x,0.0)).rgb;
	vec3 west = texture(face,uv-vec2(step_uv.x,0.0)).rgb;
	vec3 north = texture(face,uv+vec2(0.0,step_uv.y)).rgb;
	vec3 south = texture(face,uv-vec2(0.0,step_uv.y)).rgb;
	vec3 adjacent = max(max(east,west),max(north,south));
	if (playing) {
		// Only pay for the per-texel filter near a peak. Keep the unfiltered
		// cubemap for ambient lighting and reflections on the ships.
		if (max(c.r,max(c.g,c.b)) > 0.001 || min(adjacent.r,min(adjacent.g,adjacent.b)) > 0.01) {
			c = point_sky(face, uv, step_uv, footprint);
		}
		// The reconstructed point already includes its neighbours. Raw taps
		// would let a discarded star modulate the halo as the camera turns.
		adjacent = c;
	}
	float peak = min(c.r,min(c.g,c.b));
	float neighbour = min(adjacent.r,min(adjacent.g,adjacent.b));
	float temperature = sin(dot(dir,vec3(46.0,-95.0,73.0))) * cos(dot(dir,vec3(68.0,29.0,-57.0)));
	vec3 tint = mix(vec3(1.0,0.71,0.44),vec3(0.48,0.74,1.0),smoothstep(-0.82,0.82,temperature));
	tint = mix(vec3(1.0),tint,smoothstep(0.16,0.74,abs(temperature)));
	float size = smoothstep(0.05,0.93,sin(dot(dir,vec3(-31.0,87.0,19.0))));
	float halo = smoothstep(0.26,0.83,neighbour) * size;
	// Soften subpixel shifts of a bright point across a sky texel.
	float support = smoothstep(0.07,0.25,peak+neighbour);
	c += (adjacent-c) * support * 0.21 * smoothstep(0.012,0.12,peak);
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// Compress the steeper response of the compatibility renderer on point sources.
	// Subtract the local background so this does not lift the entire nebula.
	tint = mix(vec3(1.0), tint, 0.65);
	vec3 floor_color = min(min(east,west),min(north,south));
	vec3 core = max(c - floor_color, vec3(0.0));
	// Bilinear interpolation shares a point between two samples at half-pixel
	// offsets. Compress the response of isolated peaks while retaining their hue.
	float split = smoothstep(0.025,0.08,neighbour) * (1.0-smoothstep(0.08,0.18,peak));
	c += core * ((1.0 + 0.30*split)*inversesqrt(0.05 + 1.16*peak)-1.0);
#endif
	return c * mix(vec3(1.0),tint*(1.0+size*0.46),support) + tint*halo*0.10;
}
vec2 face_uv(vec3 d, vec3 X, vec3 Y, vec3 F) {
	float z = dot(d, F);
	return vec2(dot(d, X) / z * 0.5 + 0.5, 0.5 - dot(d, Y) / z * 0.5);
}
void sky() {
	vec3 d = EYEDIR; vec3 a = abs(d); vec3 c;
	bool playing = point_brightness >= 0.0 && !AT_CUBEMAP_PASS;
	// Take derivatives before adjacent pixels can choose different cube faces.
	vec3 cube = d / max(a.x, max(a.y, a.z));
	float footprint = 0.5 * max(length(dFdx(cube)), length(dFdy(cube)));
	if (a.x >= a.y && a.x >= a.z) {
		c = d.x > 0.0 ? sky_texel(f_right, face_uv(d, vec3(0,0,1), vec3(0,1,0), vec3(1,0,0)), d, playing, footprint)
			: sky_texel(f_left, face_uv(d, vec3(0,0,-1), vec3(0,1,0), vec3(-1,0,0)), d, playing, footprint);
	} else if (a.y >= a.z) {
		c = d.y > 0.0 ? sky_texel(f_top, face_uv(d, vec3(1,0,0), vec3(0,0,1), vec3(0,1,0)), d, playing, footprint)
			: sky_texel(f_bottom, face_uv(d, vec3(1,0,0), vec3(0,0,-1), vec3(0,-1,0)), d, playing, footprint);
	} else {
		c = d.z < 0.0 ? sky_texel(f_front, face_uv(d, vec3(1,0,0), vec3(0,1,0), vec3(0,0,-1)), d, playing, footprint)
			: sky_texel(f_back, face_uv(d, vec3(-1,0,0), vec3(0,1,0), vec3(0,0,1)), d, playing, footprint);
	}
	COLOR = c;
}
