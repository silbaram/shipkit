shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, fog_disabled, shadows_disabled;
#include "stellar.gdshaderinc"

uniform float detail;
varying vec3 point;
varying vec3 eye;
varying float power;
varying float pulse;
varying float strand;

// Each strand rises from one magnetic footpoint and returns to the other.
// Keep the endpoints fixed as the hot core and the two filaments fan out.
vec3 arch(vec3 pole, vec3 across, float span, float t, float lift, float twist, float layer) {
	float loft = sin(PI*t);
	float bend = loft*(0.14*sin(TAU*t+twist) + 0.11*layer);
	vec3 lateral = cross(pole,across);
	vec3 base = normalize(pole + span*across*cos(PI*t));
	return base*(1.0+lift*loft) + lateral*(lift*bend);
}

void vertex() {
	int i = int(VERTEX.x);
	float layer = VERTEX.y;
	strand = layer;
	vec4 site = active_sites[i];
	vec4 along = active_axes[i];
	float burst = eruption(along.w);
	pulse = burst;
	float t = UV.x;
	float twist = TAU*(phase*6.0+along.w);
	float span = 0.119*site.w;
	float lift = (0.055 + 0.016*sin(twist) + burst*0.235)*site.w*(1.0+0.16*layer);
	vec3 p = arch(site.xyz,along.xyz,span,t,lift,twist,layer);
	vec3 next = arch(site.xyz,along.xyz,span,t+0.002,lift,twist,layer);
	vec3 prev = arch(site.xyz,along.xyz,span,t-0.002,lift,twist,layer);
	// The mesh is in stellar radii. Its basis contains one uniform scale.
	mat3 basis = mat3(MODEL_MATRIX);
	eye = transpose(basis)*(CAMERA_POSITION_WORLD-MODEL_MATRIX[3].xyz)/dot(basis[0],basis[0]);
	// A ribbon pointing straight at the eye must narrow before its edges
	// exchange sides, or overlapping triangles leave flashing tips.
	vec3 side = cross(normalize(next-prev),normalize(eye-p));
	float facing = length(side);
	side /= max(facing,0.39);
	float width = (0.014+0.020*burst)*(1.0-0.46*abs(layer));
	point = p + side * ((UV.y*2.0-1.0)*width);
	VERTEX = point;
	float mu = dot(site.xyz,normalize(eye-p));
	power = detail*(0.15+0.85*burst)*(1.0-0.85*smoothstep(0.10,0.65,mu));
	power *= 0.26+0.74*smoothstep(0.08,0.52,facing);
}

void fragment() {
	// The photosphere is ray-cast on a transparent quad. Clip the back half of
	// each ribbon against the actual sphere even when the camera flies close.
	vec3 ray = normalize(eye-point);
	float near_t = max(-dot(point,ray),0.0);
	vec3 nearest = point + ray*near_t;
	float exposed = smoothstep(0.994,1.003,dot(nearest,nearest));
	float d = abs(UV.y*2.0-1.0);
	float core = exp(-d*d*17.0);
	float bead = 0.77+0.23*sin(TAU*(UV.x*3.0-phase*17.0+strand*0.23));
	vec3 tint = mix(plasma_colour(),vec3(1.0),0.47*core*pulse);
	ALBEDO = OUTPUT_IS_SRGB ? tint : pow(tint,vec3(2.2));
	ALPHA = exposed*power*bead*(core+0.44*(1.0-d))*(1.0-0.49*abs(strand));
}
