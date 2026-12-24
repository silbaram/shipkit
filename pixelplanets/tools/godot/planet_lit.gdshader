// Night side for one planet without a CanvasModulate (which would darken the
// whole game): the sprite is drawn at `ambient`, and each 2D light adds the
// full colour back on the side that faces it, using the normal map.
shader_type canvas_item;

uniform vec3 ambient : source_color = vec3(0.16, 0.16, 0.22);

void fragment() {
	COLOR.rgb *= ambient;
}

void light() {
	vec3 albedo = COLOR.rgb / max(ambient, vec3(0.001));
	float facing = max(dot(NORMAL, LIGHT_DIRECTION), 0.0);
	LIGHT = vec4(albedo * LIGHT_COLOR.rgb * LIGHT_ENERGY * facing, LIGHT_COLOR.a);
}
