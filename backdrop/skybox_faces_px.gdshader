shader_type sky;
// Shows space-3d's six face PNGs as the sky, using the same face bases as the generator.
uniform sampler2D f_front : source_color, filter_nearest, repeat_disable;
uniform sampler2D f_back : source_color, filter_nearest, repeat_disable;
uniform sampler2D f_left : source_color, filter_nearest, repeat_disable;
uniform sampler2D f_right : source_color, filter_nearest, repeat_disable;
uniform sampler2D f_top : source_color, filter_nearest, repeat_disable;
uniform sampler2D f_bottom : source_color, filter_nearest, repeat_disable;
vec2 face_uv(vec3 d, vec3 X, vec3 Y, vec3 F) {
	float z = dot(d, F);
	return vec2(dot(d, X) / z * 0.5 + 0.5, 0.5 - dot(d, Y) / z * 0.5);
}
void sky() {
	vec3 d = EYEDIR; vec3 a = abs(d); vec3 c;
	if (a.x >= a.y && a.x >= a.z) {
		c = d.x > 0.0 ? texture(f_right, face_uv(d, vec3(0,0,1), vec3(0,1,0), vec3(1,0,0))).rgb
			: texture(f_left, face_uv(d, vec3(0,0,-1), vec3(0,1,0), vec3(-1,0,0))).rgb;
	} else if (a.y >= a.z) {
		c = d.y > 0.0 ? texture(f_top, face_uv(d, vec3(1,0,0), vec3(0,0,1), vec3(0,1,0))).rgb
			: texture(f_bottom, face_uv(d, vec3(1,0,0), vec3(0,0,-1), vec3(0,-1,0))).rgb;
	} else {
		c = d.z < 0.0 ? texture(f_front, face_uv(d, vec3(1,0,0), vec3(0,1,0), vec3(0,0,-1))).rgb
			: texture(f_back, face_uv(d, vec3(-1,0,0), vec3(0,1,0), vec3(0,0,1))).rgb;
	}
	COLOR = c;
}
