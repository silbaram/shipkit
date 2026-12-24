// Ship sprites from shipkit.py pixel ships: dark where no light reaches,
// lit through the normal map by 2D lights, and engines and lights glowing on
// their own (white in glow_map).
shader_type canvas_item;
uniform vec3 ambient : source_color = vec3(0.16, 0.16, 0.22);
uniform sampler2D glow_map : filter_nearest;

void fragment() {
	float g = texture(glow_map, UV).r;
	COLOR.rgb = mix(COLOR.rgb * ambient, COLOR.rgb, g);
}

void light() {
	float g = texture(glow_map, UV).r;
	vec3 albedo = COLOR.rgb / max(ambient, vec3(0.001));
	float facing = max(dot(NORMAL, LIGHT_DIRECTION), 0.0);
	LIGHT = vec4(albedo * LIGHT_COLOR.rgb * LIGHT_ENERGY * facing * (1.0 - g), LIGHT_COLOR.a);
}
