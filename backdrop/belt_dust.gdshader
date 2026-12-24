shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
#include "belt.gdshaderinc"

uniform vec3 radii;
uniform vec3 drift;
uniform float strength;
uniform float frost;
varying vec2 plane;
varying vec3 pos;

void vertex() {
	plane = VERTEX.xz/parent_sphere.w;
	pos = mat3(MODEL_MATRIX)*(VERTEX/parent_sphere.w);
}

void fragment() {
	float r = length(plane);
	vec3 gap = abs(radii-r);
	float distance_to_lane = min(gap.x,min(gap.y,gap.z));
	if (distance_to_lane>0.085 || behind_planet(pos,to_camera(pos,CAMERA_POSITION_WORLD))) { discard; }
	float phase = gap.x<=distance_to_lane ? drift.x : (gap.y<=distance_to_lane ? drift.y : drift.z);
	float a = atan(plane.y,plane.x)+phase;
	float cluster = 0.5-0.5*cos(5.0*a);
	float profile = 1.0-smoothstep(0.006,0.085,distance_to_lane);
	float wisps = 0.71+0.21*sin(136.0*r+4.0*sin(13.0*a))+0.08*sin(39.0*a+57.0*r);
	vec3 tint = mix(vec3(0.77,0.61,0.46),vec3(0.59,0.81,0.98),frost);
	vec3 colour = tint*light_tint*(0.19+0.81*sunlight(pos));
	ALBEDO = OUTPUT_IS_SRGB ? colour : pow(colour,vec3(2.2));
	ALPHA = strength*profile*wisps*(0.008+0.12*cluster*cluster);
}
