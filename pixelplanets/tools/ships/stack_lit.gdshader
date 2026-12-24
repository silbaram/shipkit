// Each pair of quads covers the thickness of one voxel layer.
// Geometry and texture coordinates stay fixed when the heading changes.
shader_type canvas_item;
uniform sampler2D surface_tex : filter_nearest, repeat_disable;
uniform vec2 turn = vec2(1.0, 0.0);
uniform vec2 pitch = vec2(0.68, 0.7332);
uniform vec3 dimensions;
uniform vec2 grid;
uniform float unit = 1.0;
uniform float resolve_scale = 1.0;
uniform float ambient : hint_range(0.0, 1.0) = 0.48;
uniform bool color_only = false;
uniform int team = 0;
uniform vec3 engine_color;
varying flat vec4 screen_to_layer;
varying flat vec4 layer_origin;
varying float engine;
varying vec3 surface_normal;
varying float shine;
varying float lamp;
varying vec3 paint;
varying float height_shade;

vec2 rotate_xy(vec2 p) {
	return vec2(dot(p, vec2(turn.x, -turn.y)), dot(p, turn.yx));
}

void vertex() {
	// A vertex's position inside its cell cancels its UV offset, even for cropped quads.
	vec2 cell = floor(UV * grid - VERTEX / dimensions.xy);
	float z = cell.y * grid.x + cell.x;
	float up = z - (dimensions.z - 1.0) * 0.5 + (float((VERTEX_ID / 4) % 2) - 0.5) * 0.5;
	mat4 canvas = CANVAS_MATRIX * MODEL_MATRIX;
	mat2 axes = mat2(canvas[0].xy, canvas[1].xy);
	int corner = VERTEX_ID % 4;
	vec2 sign_xy = vec2((corner == 0 || corner == 3) ? -1.0 : 1.0, corner < 2 ? -1.0 : 1.0);
	engine = float(UV.x < 0.0);
	if (engine < 0.5) {
		// All rectangles of a layer must sample exactly the same texel at a
		// given screen pixel, including tie cases on a rotated texel boundary.
		mat2 projected = mat2(vec2(turn.x, turn.y * pitch.x), vec2(-turn.y, turn.x * pitch.x));
		mat2 transform = axes * projected * unit;
		mat2 unproject = abs(determinant(transform)) > 1e-12 ? inverse(transform) : mat2(vec2(1.0, 0.0), vec2(0.0, 1.0));
		screen_to_layer = vec4(unproject[0], unproject[1]);
		vec2 height = vec2(0.0, -up * pitch.y * unit);
		layer_origin = vec4(canvas[3].xy + axes * height, cell * dimensions.xy);
		// Overlap raster edges by a fraction of a texel. The atlas still
		// determines the silhouette and the surface normal on both sides.
		// When zoomed out, 0.05 texels can fall below rasterizer precision.
		float pad = clamp(0.004 * max(length(unproject[0]), length(unproject[1])), 0.05, 0.25);
		VERTEX = projected * (VERTEX + sign_xy * pad) * unit + height;
	} else {
		screen_to_layer = vec4(0.0);
		layer_origin = vec4(0.0);
		up = UV.y;
		vec2 ground = rotate_xy(VERTEX);
		VERTEX = vec2(ground.x, ground.y * pitch.x - up * pitch.y) * unit;
		// Anchor a rear-facing core to each nozzle. Fade out as the modeled
		// opening becomes large enough, including a 2x supersampled preview.
		float scale = max(0.00001, length(axes[0]));
		float extent = dimensions.x * scale * unit;
		float visibility = smoothstep(0.32, 0.60, -turn.y) * smoothstep(4.0, 8.0, extent);
		vec2 offset = sign_xy * 0.65 / scale;
		// A subpixel core can be spread across four output pixels. Keep one
		// resolved pixel lit on small ships, without moving the actual socket.
		if (resolve_scale > 1.0 && extent < 250.0 && abs(determinant(axes)) > 0.000001) {
			vec2 screen = canvas[3].xy + axes * VERTEX;
			vec2 center = (floor(screen / resolve_scale) + 0.5) * resolve_scale;
			vec2 delta = center - screen + sign_xy * 0.5 * resolve_scale;
			// Keep the core aligned throughout its visible range, including fractional zoom.
			offset = inverse(axes) * delta;
		}
		VERTEX += offset * visibility * (1.0 - smoothstep(205.0, 250.0, extent));
	}
	height_shade = mix(0.76, 1.0, z / max(dimensions.z - 1.0, 1.0));
	COLOR = vec4(1.0);
}

void fragment() {
	mat2 unproject = mat2(screen_to_layer.xy, screen_to_layer.zw);
	vec2 point = floor(unproject * (FRAGCOORD.xy - layer_origin.xy) + dimensions.xy * 0.5);
	if (any(lessThan(point, vec2(0.0))) || any(greaterThanEqual(point, dimensions.xy))) { discard; }
	ivec2 pixel = ivec2(point + layer_origin.zw);
	vec4 base = texelFetch(TEXTURE, pixel, 0);
	if (base.a < 0.5 && engine < 0.5) { discard; }
	vec4 data = texelFetch(surface_tex, pixel, 0);
	vec3 n = data.rgb * 2.0 - 1.0;
	vec2 ground = rotate_xy(n.xy);
	surface_normal = normalize(vec3(ground.x, ground.y * pitch.x - n.z * pitch.y,
	                               ground.y * pitch.y + n.z * pitch.x));
	lamp = max(engine, step(0.8, data.a));
	shine = clamp((data.a * 255.0 / 32.0 - 1.0) * 0.5, 0.0, 1.0);
	paint = base.rgb;
	if (team == 1) {
		paint *= vec3(0.95, 0.99, 1.04);
	} else if (team == 2) {
		paint = mix(paint, paint * vec3(1.12, 1.01, 0.91), smoothstep(0.03, 0.25, paint.r - paint.b));
	} else if (team == 3) {
		float gold = smoothstep(0.08, 0.32, paint.r - paint.b);
		paint *= mix(vec3(1.02, 1.02, 1.04), vec3(1.13, 1.04, 0.86), gold);
		shine = max(shine, 0.25 + 0.48 * gold);
	}
	// Cool bounce on upward panels, darker recesses on downward faces.
	float sky = smoothstep(-0.6, 0.9, n.z);
	vec3 fill = paint * height_shade * ambient * mix(vec3(0.68, 0.73, 0.81), vec3(0.94, 1.0, 1.08), sky);
	vec3 emission = min(paint * 1.25 + vec3(0.06), vec3(1.0));
	COLOR = engine > 0.5 ? vec4(engine_color, 1.0) : vec4(color_only ? paint * height_shade : mix(fill, emission, lamp), base.a);
}

void light() {
	vec3 l = normalize(LIGHT_DIRECTION);
	float diffuse = max(dot(surface_normal, l), 0.0);
	vec3 halfway = normalize(l + vec3(0.0, 0.0, 1.0));
	float gloss = team == 1 ? 12.0 : (team == 2 ? 30.0 : (team == 3 ? 15.0 : 22.0));
	float highlight = pow(max(dot(surface_normal, halfway), 0.0), gloss) * shine;
	if (team == 1) { highlight *= 0.65; }
	// Leave headroom on pearl white panels for the specular reflection.
	float albedo = max(paint.r, max(paint.g, paint.b));
	float strength = mix(0.79, 0.53, smoothstep(0.63, 1.0, albedo));
	vec3 metal = team == 2 ? vec3(0.23, 0.18, 0.13) : vec3(0.18, 0.20, 0.22);
	vec3 lit = paint * diffuse * strength + metal * highlight;
	LIGHT = vec4(lit * LIGHT_COLOR.rgb * LIGHT_ENERGY * (color_only ? 0.0 : 1.0 - lamp), LIGHT_COLOR.a);
}
