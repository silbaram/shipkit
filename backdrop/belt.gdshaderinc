// World centre and radius in metres. All lighting calculations below use
// planet-centred coordinates measured in planet radii.
uniform vec4 parent_sphere;
uniform vec4 source;
uniform vec3 light_tint = vec3(1.0);

vec3 to_camera(vec3 pos, vec3 camera) {
	return (camera-parent_sphere.xyz)/parent_sphere.w-pos;
}

// The impostor quad alone cannot hide the belt on a grazing approach.
bool behind_planet(vec3 pos, vec3 view) {
	float t = clamp(-dot(pos,view)/max(1e-12,dot(view,view)),0.0,1.0);
	return length(pos+view*t)<1.0;
}

float sunlight(vec3 pos) {
	vec3 ray = source.xyz-pos;
	vec3 sun = normalize(ray);
	float behind = max(0.0,-dot(pos,sun));
	float penumbra = max(0.001,behind*source.w/length(ray));
	return smoothstep(1.0-penumbra,1.0+penumbra,length(pos+behind*sun));
}
