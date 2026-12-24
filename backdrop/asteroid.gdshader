shader_type spatial;
render_mode unshaded, fog_disabled;

#include "belt.gdshaderinc"
uniform float orbit;
uniform vec2 lane_edges;
uniform mat3 inner_lane;
uniform mat3 outer_lane;
varying vec3 stone;
varying vec3 rock;
varying vec3 centre;
varying vec3 outward;
varying vec3 seed;
varying vec4 mineral;

float grain(vec3 p) {
	vec3 h = fract(p * vec3(0.1031,0.1030,0.0973));
	h += dot(h, h.yzx + 33.33);
	return fract((h.x+h.y)*h.z);
}

float strata(vec3 p) {
	vec3 i = floor(p);
	vec3 f = smoothstep(vec3(0.0),vec3(1.0),fract(p));
	vec3 x = vec3(1,0,0);
	vec3 y = vec3(0,1,0);
	vec3 z = vec3(0,0,1);
	return mix(
		mix(mix(grain(i),grain(i+x),f.x),mix(grain(i+y),grain(i+x+y),f.x),f.y),
		mix(mix(grain(i+z),grain(i+x+z),f.x),mix(grain(i+y+z),grain(i+x+y+z),f.x),f.y),f.z);
}

void vertex() {
	// Identical directions share displacement across UV seams and at both poles.
	vec3 grid = floor(VERTEX*16.0 + 0.5);
	float shape = dot(grid,vec3(3.1415,7.421,2.337)) + INSTANCE_CUSTOM.x*TAU;
	VERTEX *= 1.0 + 0.16*sin(shape) + 0.075*cos(shape*2.3);
	VERTEX.x += (INSTANCE_CUSTOM.y-0.5)*VERTEX.y*0.52;
	stone = VERTEX;
	seed = INSTANCE_CUSTOM.xyz;
	mineral = COLOR;
	float turns = 3.0 + floor(INSTANCE_CUSTOM.z*9.0);
	float angle = orbit*turns*(INSTANCE_CUSTOM.w < 0.5 ? -1.0 : 1.0);
	mat2 roll = mat2(vec2(cos(angle),sin(angle)),vec2(-sin(angle),cos(angle)));
	VERTEX.xz = roll*VERTEX.xz;
	NORMAL.xz = roll*NORMAL.xz;

	// Rotate the centre and the local frame together. The reference lane
	// already follows Belt, so only its neighbours need an extra rotation.
	mat4 model = MODEL_MATRIX;
	centre = (model[3].xyz-parent_sphere.xyz)/parent_sphere.w;
	float radius = length(centre);
	if (radius<lane_edges.x || radius>lane_edges.y) {
		mat3 shift = radius<lane_edges.x ? inner_lane : outer_lane;
		centre = shift*centre;
		model[0].xyz = shift*model[0].xyz;
		model[1].xyz = shift*model[1].xyz;
		model[2].xyz = shift*model[2].xyz;
		model[3].xyz = parent_sphere.xyz + centre*parent_sphere.w;
		MODELVIEW_MATRIX = VIEW_MATRIX * model;
	}
	rock = mat3(model)*VERTEX;
	outward = mat3(model)*(NORMAL/vec3(dot(model[0].xyz,model[0].xyz),
			dot(model[1].xyz,model[1].xyz),dot(model[2].xyz,model[2].xyz)));
}

// A raised lip and a depressed floor in the rock's own spinning frame.
float impact(vec3 n, vec3 axis, float radius, float roughness) {
	float d = length(n-normalize(axis))/radius + roughness;
	float bowl = 1.0-smoothstep(0.35,0.98,d);
	float lip = 1.0-smoothstep(0.0,0.24,abs(d-1.0));
	return radius*(0.48*lip-bowl);
}

void fragment() {
	float footprint = length(fwidth(stone));
	float detail = 1.0-smoothstep(0.025,0.098,footprint);
	float fine = 1.0-smoothstep(0.010,0.046,footprint);
	float height = 0.0;
	float tone = 0.92;
	float gleam = 0.0;
	if (detail>0.0) {
		vec3 p = stone+seed*8.0;
		float vein = strata(p*vec3(5.0,10.0,6.0));
		float chip = strata(p*26.0);
		vec3 n = normalize(stone);
		vec3 axis = seed*2.0-1.0;
		float jag = (chip-0.5)*0.18*fine;
		float pit = impact(n,vec3(1.0,axis.yz),0.31+0.21*seed.x,jag)
			+ impact(n,vec3(-1.0,axis.zx),0.38,jag)
			+ impact(n,vec3(axis.x,1.0,axis.y),0.27,jag)
			+ impact(n,vec3(axis.y,-1.0,axis.z),0.21,jag)
			+ impact(n,vec3(axis.xy,1.0),0.19,jag)
			+ impact(n,vec3(axis.zx,-1.0),0.24,jag);
		float grit = strata(p*67.0)-0.5;
		float seam = 1.0-smoothstep(0.002,0.034,abs(vein+0.16*chip+0.04*grit-0.55));
		float layer = 0.58*vein+0.42*mix(0.5,chip+grit*0.36,fine);
		height = detail*(0.105*pit+0.026*layer-0.002*seam*fine);
		tone = mix(tone,0.48+floor(layer*10.0)*0.09+0.88*pit,detail);
		gleam = seam*fine;
	}
	vec3 normal = normalize(outward);
	// Compute the relief in rock-relative metres to retain detail even
	// when the planet is tens of kilometres from the world origin.
	vec3 relief = rock+normal*height/length(outward);
	vec3 face = cross(dFdx(relief),dFdy(relief));
	if (dot(face,face)>1e-12) {
		normal = normalize(mix(normal,faceforward(normalize(face),-normal,face),0.79));
	}
	vec3 pos = centre+rock/parent_sphere.w;
	vec3 to_eye = to_camera(pos,CAMERA_POSITION_WORLD);
	if (behind_planet(pos,to_eye)) { discard; }
	vec3 eye = normalize(to_eye);
	vec3 sun = normalize(source.xyz-pos);
	float lit = sunlight(pos);
	float diffuse = max(dot(normal,sun),0.0);
	float bounce = max(dot(normal,-normalize(pos)),0.0);
	float iron = 1.0-smoothstep(0.10,0.34,abs(mineral.a-0.5));
	float ice = step(0.75,mineral.a);
	float spec = pow(max(0.0,dot(normal,normalize(sun+eye))),mix(13.0,38.0,ice));
	vec3 albedo = mineral.rgb*tone*(1.0+gleam*(0.42*iron-0.24*ice-0.15));
	vec3 ambient = vec3(0.115,0.14,0.20)+vec3(0.14,0.13,0.12)*bounce;
	vec3 colour = albedo*(ambient+light_tint*lit*sqrt(diffuse));
	colour += light_tint*lit*spec*(0.04+iron*0.25+ice*0.33+gleam*0.17);
	ALBEDO = OUTPUT_IS_SRGB ? colour : pow(max(colour,vec3(0.0)),vec3(2.2));
}
