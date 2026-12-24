shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "stellar.gdshaderinc"

// Numeric channels (linear, mipmapped), not an sRGB colour texture.
uniform sampler2D field : filter_linear_mipmap, repeat_enable;
uniform int kind; // terran, gas, moon, star, ice, desert, ocean, lava
uniform float meridian = 0.0;
uniform int moon_material = 0; // rock, ice, volcanic
uniform float ring_width = 1.0;
uniform float ring_opacity = 0.0;
uniform vec3 ring_tint = vec3(1.0);
uniform float pixels = 64.0;
uniform float density = 64.0;
uniform float margin = 1.0;
uniform float radius_ratio;
uniform vec3 sun_direction;
uniform vec3 light_tint = vec3(1.0);
uniform mat3 axis;
uniform vec3 storm_center = vec3(0.0); // radians: longitude, latitude, angular radius
// Positions and radii relative to this body, in units of its radius.
uniform vec4 source;
uniform vec4 occluder;
uniform vec4 occluder_b;
varying vec3 right_axis;
varying vec3 up_axis;
varying vec3 toward_eye;

void vertex() {
	right_axis = normalize(MODEL_MATRIX[0].xyz);
	up_axis = normalize(MODEL_MATRIX[1].xyz);
	toward_eye = normalize(MODEL_MATRIX[2].xyz);
}

vec3 sample_field(vec2 uv, float lod) {
	float inset = min(0.48, exp2(lod) * 0.5 / float(textureSize(field, 0).y));
	uv.y = clamp(uv.y, inset, 1.0 - inset);
	return textureLod(field, uv, lod).rgb;
}

#include "weather.gdshaderinc"

vec3 illuminate(vec3 base, float light) {
	float key = sqrt(max(0.0, light + 0.035));
	return base * (vec3(0.115, 0.15, 0.21) + 0.97 * key * light_tint);
}

// Fraction of direct illumination. Finite stellar diameter gives the shadow
// a soft penumbra even at the limb, where light arrives nearly tangentially.
float shadow_from(vec3 n, vec4 body) {
	if (body.w <= 0.0) { return 1.0; }
	vec3 ray = source.xyz - n;
	vec3 blocker = body.xyz - n;
	float dist = length(ray);
	ray /= dist;
	float along = dot(blocker,ray);
	if (along <= 0.0 || along >= dist) { return 1.0; }
	float separation = length(blocker - ray*along);
	float penumbra = max(0.001,source.w*along/dist);
	return smoothstep(body.w-penumbra,body.w+penumbra,separation);
}

float eclipse(vec3 n) {
	return min(shadow_from(n,occluder),shadow_from(n,occluder_b));
}

float ring_density(float radius, float detail) {
	if (ring_width != 1.0) { radius = 1.22 + (radius-1.22)/ring_width; }
	if (radius <= 1.22 || radius >= 1.98) { return 0.0; }
	float inner = smoothstep(1.22,1.27,radius) * (1.0-smoothstep(1.53,1.55,radius));
	float outer = smoothstep(1.59,1.61,radius) * (1.0-smoothstep(1.80,1.86,radius));
	float dust = smoothstep(1.87,1.89,radius) * (1.0-smoothstep(1.94,1.98,radius));
	float fine = 0.84 + detail*(0.10*sin(radius*124.0) + 0.06*cos(radius*74.0));
	fine *= 1.0 - detail*0.54*(1.0-smoothstep(0.004,0.018,abs(radius-1.409)));
	return (0.85*inner + 0.63*outer + 0.29*dust)*fine*ring_opacity;
}

// Clip a ray to the thin equatorial slab, the ring envelope and the first
// visible hemisphere. A ray parallel to the ring can still cross its edge.
vec4 rings(vec3 ray, float surface_depth, float h) {
	vec3 pole = axis[1];
	vec3 eye = toward_eye/h;
	vec3 view = normalize(ray);
	float closest = -dot(view,eye);
	vec3 mid = eye + view*closest;
	float chord2 = 4.0-dot(mid,mid);
	if (chord2 <= 0.0) { return vec4(0.0); }
	float chord = sqrt(chord2);
	float start = max(0.0,closest-chord);
	float end = min(surface_depth*length(ray),closest+chord);
	float height = dot(eye,pole);
	float den = dot(view,pole);
	float half_depth = 0.011*ring_width;
	if (abs(den) > 0.00001) {
		float centre = -height/den;
		float half_path = half_depth/abs(den);
		start = max(start,centre-half_path);
		end = min(end,centre+half_path);
	} else if (abs(height) >= half_depth) {
		return vec4(0.0);
	}
	if (end <= start) { return vec4(0.0); }
	float span = end-start;
	vec3 pos = eye+view*((start+end)*0.5);
	float radius = length(pos);
	// A tilted ring compresses bands along the line of sight. The tips of
	// the ellipse still resolve them because the ray is tangent there.
	float radial = dot(view,pos)/max(radius,0.001);
	float projected = abs(den)/max(length(vec2(den,radial)),0.0001);
	float resolved = density*ring_width*projected;
	float detail = smoothstep(70.0,190.0,resolved);
	float opacity = ring_density(radius,detail);
	if (span > 0.035) {
		float spread = span*0.36;
		float edge = ring_density(length(pos-view*spread),detail)+ring_density(length(pos+view*spread),detail);
		opacity = mix(opacity,(2.0*opacity+edge)*0.25,smoothstep(0.035,0.085,span));
	}
	if (opacity <= 0.0) { return vec4(0.0); }
	float behind = max(0.0,-dot(pos,sun_direction));
	float softness = max(0.018,behind*source.w/max(length(source.xyz-pos),0.01));
	float day = smoothstep(1.0-softness,1.0+softness,length(pos+behind*sun_direction));
	vec3 dust = mix(vec3(0.92,0.80,0.64),vec3(0.57,0.53,0.51),smoothstep(1.4,1.9,radius));
	// Thin clumps share the planet's four-turn clock; no frame-time noise.
	float angle = atan(dot(pos,axis[2]),dot(pos,axis[0])) + phase*TAU*0.5;
	float clumps = sin(17.0*angle+51.0*radius)*sin(7.0*angle-89.0*radius);
	opacity *= 1.0+0.17*clumps*smoothstep(120.0,280.0,resolved);
	opacity *= min(1.32,span/(2.0*half_depth));
	return vec4(dust*ring_tint*light_tint*(0.17+0.83*day),min(0.98,opacity));
}

float ring_shadow(vec3 n) {
	float den = dot(sun_direction,axis[1]);
	if (abs(den) < 0.001) { return 1.0; }
	float d = -dot(n,axis[1])/den;
	if (d <= 0.0) { return 1.0; }
	float radius = length(n+d*sun_direction);
	float blur = clamp(d*source.w/max(length(source.xyz-n),0.01),0.008,0.09);
	// The angular extent of the star also limits detail in the penumbra.
	float detail = smoothstep(70.0,190.0,density*ring_width)
		* (1.0-smoothstep(0.01,0.04,blur/ring_width));
	float shade = 0.50*ring_density(radius,detail) +
		0.25*(ring_density(radius-blur,detail)+ring_density(radius+blur,detail));
	return 1.0-0.60*shade;
}

vec3 moon(vec3 rock, vec3 n, vec3 east, vec3 north, float light) {
	vec2 slope = (rock.gb - 0.5) * 2.5;
	vec3 normal = normalize(n - east * slope.x - north * slope.y);
	float local = dot(normal, sun_direction);
	float sun = mix(light, local, 0.86 * smoothstep(-0.12, 0.10, light));
	vec3 stone = mix(vec3(0.23,0.27,0.36), vec3(0.86,0.86,0.88), rock.r);
	vec3 glow = vec3(0.0);
	if (moon_material == 1) {
		float frost = smoothstep(0.18,0.82,rock.r);
		stone = mix(vec3(0.09,0.29,0.43),vec3(0.88,0.99,1.0),frost);
		stone += vec3(0.16,0.24,0.27)*pow(max(0.0,dot(normal,normalize(sun_direction+toward_eye))),24.0)*frost;
	} else if (moon_material == 2) {
		stone = mix(vec3(0.12,0.08,0.11),vec3(0.65,0.43,0.28),smoothstep(0.08,0.68,rock.r));
		glow = vec3(1.12,0.26,0.035)*smoothstep(0.64,0.92,rock.r);
	}
	return illuminate(stone, sun)*mix(vec3(0.38,0.12,0.07),vec3(1.0),eclipse(n)) + glow;
}

vec3 air_at(vec2 uv, float lod) {
	// Zonal drift oscillates rather than tearing a fixed storm across latitudes.
	float latitude = (0.5-uv.y)*PI;
	vec2 delta = vec2((fract(uv.x-storm_center.x/TAU)-0.5)*TAU,latitude-storm_center.y);
	vec2 scale = vec2(1.8/max(cos(storm_center.y),0.1),1.0)*max(storm_center.z,0.001);
	vec2 q = delta/scale;
	float r = length(q);
	float fade = smoothstep(0.82,1.6,r);
	float time = phase*TAU;
	float drift = 0.012*sin(latitude*15.0)*sin(time*2.0) + 0.009*sin(latitude*7.0)*sin(time);
	vec3 air = sample_field(uv+vec2(fade*drift,0.0),lod);
	if (storm_center.z>0.0 && r<1.12) {
		float a = 5.0*time;
		vec2 spin = mat2(vec2(cos(a),-sin(a)),vec2(sin(a),cos(a)))*q;
		vec2 eye = vec2(0.5,0.5) + (storm_center.xy + spin*scale)*vec2(1.0/TAU,-1.0/PI);
		air = mix(sample_field(eye,lod),air,smoothstep(0.53,1.12,r));
	}
	return air;
}

vec3 gas(vec3 air, float light, float rim, vec2 uv, float sun) {
	float t = floor(air.r * 14.0) / 14.0;
	vec3 bands = mix(vec3(0.34,0.21,0.22), vec3(0.77,0.53,0.37), smoothstep(0.05,0.55,t));
	bands = mix(bands, vec3(1.0,0.92,0.75), smoothstep(0.41,0.84,t));
	vec3 storm = mix(vec3(0.97,0.74,0.47), vec3(0.62,0.26,0.18), smoothstep(0.2,1.0,air.g));
	bands = mix(bands, storm, 0.74*smoothstep(0.09,0.54,air.g));
	vec3 day = illuminate(bands * (0.93 + 0.13*air.b), light) + rim * vec3(0.15,0.16,0.20);
	float flash = 0.0;
	if (weather_enabled && storm_center.z>0.0) {
		vec2 center = vec2(0.5,0.5)+storm_center.xy*vec2(1.0/TAU,-1.0/PI);
		vec2 q = weather_delta(uv,center)/(storm_center.z*vec2(1.8,1.0));
		flash = lightning(q,fronts[0].w)*smoothstep(0.06,0.45,air.g);
	}
	return day*mix(0.35,1.0,sun) + lightning_colour(flash,light);
}

float close_detail() {
	return smoothstep(0.34,0.82,radius_ratio)*smoothstep(132.0,360.0,density);
}

float clouds_at(vec2 wind, float lod) {
	vec3 front = sample_field(wind,lod);
	float moisture = sample_field(wind+vec2(phase*0.5,0.0),lod).b;
	float cover = front.g + (moisture-0.5)*0.35 + 0.058*sin(TAU*(phase*6.0 + front.r));
	// Keep the same small cells in both the cloud and its moving shadow.
	// Integral turns keep the seam and the four-rotation replay continuous.
	float detail = close_detail();
	if (detail > 0.0) {
		vec2 cells = vec2(11.0*wind.x+0.17*front.b,0.5+0.43*sin(23.0*wind.y+front.r));
		float local = sample_field(cells,lod).g;
		cover += (local-0.41)*0.45*detail*smoothstep(0.0,0.11,min(wind.y,1.0-wind.y));
	}
	return cover;
}

// A ground point looks up through a spherical cloud deck. Intersect the
// outgoing eye and light rays independently, so only the visible clouds
// move across the ground when the camera moves. Lengths in planet radii.
vec2 deck_uv(vec3 n, vec3 ray, float altitude) {
	float rise = altitude*(2.0+altitude);
	float mu = max(dot(n,ray),0.0);
	float travel = rise/(sqrt(mu*mu+rise)+mu);
	vec3 local = transpose(axis)*normalize(n+ray*travel);
	return vec2(0.5+atan(local.x,local.z)/TAU-phase*1.25+meridian,
		0.5-asin(clamp(local.y,-1.0,1.0))/PI);
}

vec3 cloud_layer(vec3 n, vec3 eye, float altitude, float lod) {
	vec2 wind = deck_uv(n,eye,altitude);
	vec2 projected = deck_uv(n,sun_direction,altitude);
	vec2 storm = cyclone(wind,lod,clouds_at(wind,lod),false);
	float shade = cyclone(projected,lod,clouds_at(projected,lod),true).x;
	float direct = smoothstep(-0.04,0.20,dot(n,sun_direction));
	// A shortened chase arm can put the camera below the cloud base.
	storm *= smoothstep(altitude*0.80,altitude*1.15,1.0/radius_ratio-1.0);
	return vec3(storm, smoothstep(0.48,0.72,shade)*direct);
}

// Reuse the seeded relief at a finer scale only on approach. Wrap eight
// full turns at the longitude seam and suppress the detail near the poles.
float relief(vec2 uv, float h, float lod, float amount) {
	if (amount <= 0.0) { return h; }
	vec2 fine = vec2(uv.x*8.0,0.5+0.45*sin(uv.y*PI*11.0));
	vec3 sample_data = sample_field(fine,lod);
	float ridge = 0.5-abs(2.0*sample_data.r-1.0);
	float grain = sample_data.b-0.5;
	return h+amount*(0.059*ridge+0.053*grain)*smoothstep(0.0,0.12,min(uv.y,1.0-uv.y));
}

// Path through the low atmosphere, shortened when the camera itself is
// close to the ground. Use view incidence rather than screen radius.
vec3 aerial(vec3 colour, vec3 tint, vec3 n, float light, float strength) {
	vec3 delta = toward_eye-n*radius_ratio;
	float mu = max(dot(n,normalize(delta)),0.0);
	float path = min(length(delta)/radius_ratio,0.0506/(sqrt(mu*mu+0.0506)+mu));
	float haze = strength*smoothstep(0.025,0.203,path);
	float dusk = 1.0-smoothstep(0.015,0.21,abs(light));
	vec3 air = mix(tint,vec3(1.0,0.50,0.21),dusk);
	return mix(colour,air,haze*smoothstep(-0.16,0.30,light));
}

vec3 night_lights(vec2 uv, vec3 terrain, float light, float clouds, float ice) {
	float night = 1.0-smoothstep(-0.35,0.02,light);
	float coast = smoothstep(0.49,0.54,terrain.r)*(1.0-smoothstep(0.60,0.76,terrain.r));
	// A fixed lattice in rotating map coordinates keeps the same ports lit at every zoom.
	vec2 grid = fract(uv)*vec2(160.0,80.0);
	vec2 cell = floor(grid);
	vec3 h = fract(cell.xyx*vec3(0.1031,0.1030,0.0973));
	h += dot(h,h.yzx+33.33);
	float cluster = fract((h.x+h.y)*h.z);
	float city = smoothstep(0.79,0.98,cluster) * coast * (1.0-ice) * (1.0-clouds);
	city *= 1.0 - smoothstep(0.08,0.52,length(fract(grid)-0.5));
	return night*city*vec3(0.97,0.64,0.28) + aurora(uv,light,clouds);
}

vec3 terran(vec2 uv, vec3 terrain, float lod, float light, float rim, vec2 sun_uv, vec3 n) {
	float detail = close_detail();
	float h = relief(uv,terrain.r,lod,detail);
	vec3 sea = mix(vec3(0.07,0.19,0.35), vec3(0.09,0.41,0.57), smoothstep(0.14,0.48,h));
	sea = mix(sea, vec3(0.31,0.73,0.73), smoothstep(0.445,0.495,h));
	vec3 land = mix(vec3(0.72,0.61,0.36), vec3(0.19,0.48,0.32), smoothstep(0.13,0.63,terrain.b));
	land = mix(land, vec3(0.53,0.45,0.34), smoothstep(0.63,0.83,h));
	float ice = smoothstep(0.89,0.97,h) + smoothstep(0.39,0.48, abs(uv.y-0.5) + (terrain.b-0.5)*0.08);
	vec3 ground = mix(sea, land, smoothstep(0.49,0.51,h));
	ground = mix(ground, vec3(0.82,0.89,0.92), min(1.0,ice));
	vec2 uphill = uv + sun_uv*mix(0.42,0.23,detail);
	float slope = h - relief(uphill,sample_field(uphill,lod).r,lod,detail);
	ground *= 1.0 + clamp(slope*(1.6+3.3*detail),-0.32,0.28)*smoothstep(0.51,0.64,h);
	float shore = 1.0-smoothstep(0.003,0.016,abs(h-0.493));
	ground += vec3(0.19,0.21,0.15)*detail*shore*(1.0-min(ice,1.0));
	vec3 eye = normalize(toward_eye-n*radius_ratio);
	vec3 storm = cloud_layer(n,eye,0.009,lod);
	float clouds = storm.x;
	ground *= 1.0 - 0.36*storm.z;
	float glint = pow(max(0.0,dot(eye,reflect(-sun_direction,n))),38.0);
	ground += vec3(0.51,0.46,0.34) * glint * (1.0-smoothstep(0.43,0.49,h)) * (1.0-min(ice,1.0));
	vec3 vapour = mix(vec3(0.65,0.76,0.83), vec3(0.96,0.99,1.0),smoothstep(0.55,0.84,clouds));
	vapour *= 1.0-detail*(0.18*(1.0-smoothstep(0.59,0.84,clouds))+0.04*storm.z);
	vec3 base = mix(ground, vapour, smoothstep(0.48,0.69,clouds));
	base = mix(base, vec3(dot(base,vec3(0.25,0.6,0.15))), 0.23);
	vec3 day = illuminate(base, light) + rim * vec3(0.07,0.16,0.24);
	day = aerial(day,vec3(0.32,0.69,1.0),n,light,0.70);
	day += vec3(0.14,0.055,0.02)*(1.0-smoothstep(0.01,0.20,abs(light)));
	return day*mix(vec3(0.36,0.43,0.55),vec3(1.0),eclipse(n))
		+ night_lights(uv,terrain,light,smoothstep(0.48,0.69,clouds),min(1.0,ice))
		+ lightning_colour(storm.y,light);
}

vec3 sky_tint() {
	if (kind == 4) { return vec3(0.49,0.89,1.0); }
	if (kind == 5) { return vec3(1.0,0.65,0.31); }
	if (kind == 6) { return vec3(0.12,0.81,0.95); }
	if (kind == 7) { return vec3(0.96,0.24,0.06); }
	return vec3(0.24,0.64,1.0);
}

// Separate maps store ground elevation in red. Fractures and dunes stay on
// the ground, while the ocean's cloud deck drifts independently.
vec3 world(vec2 uv, vec3 data, float lod, float light, float rim, vec3 n, vec2 step_uv) {
	float detail = close_detail();
	float h = relief(uv,data.r,lod,detail);
	vec2 uphill = uv + step_uv*mix(1.0,0.26,detail);
	float height = relief(uphill,sample_field(uphill,lod).r,lod,detail);
	float slope = clamp((h-height)*(1.8+2.9*detail),-0.29,0.28);
	float sun = eclipse(n);
	vec3 base;
	vec3 emission = vec3(0.0);
	if (kind == 4) {
		float snow = smoothstep(0.35,0.72,h+0.25*abs(uv.y-0.5));
		base = mix(vec3(0.17,0.48,0.69),vec3(0.81,0.93,1.0),snow);
		base += (data.b - 0.45)*vec3(0.29,0.31,0.32);
		base = mix(base,vec3(0.035,0.22,0.39),smoothstep(0.06,0.78,data.g));
		base *= 1.0 + slope;
		emission = aurora(uv,light,0.0);
	} else if (kind == 5) {
		float terrace = floor(h*10.0)*0.1;
		base = mix(vec3(0.48,0.19,0.12),vec3(1.0,0.81,0.50),smoothstep(0.14,0.78,terrace));
		base *= 1.0 + slope + 0.21*(data.b-0.35)*smoothstep(0.28,0.62,h);
		base = mix(base,vec3(0.26,0.10,0.07),0.76*smoothstep(0.08,0.83,data.g));
		base = dust_storm(base,uv,data,lod);
	} else if (kind == 6) {
		float shelf = smoothstep(0.45,0.74,h);
		float land = smoothstep(0.73,0.76,h);
		base = mix(vec3(0.025,0.11,0.36),vec3(0.07,0.79,0.83),shelf*shelf);
		base = mix(base,vec3(0.21,0.42,0.28)*(1.0+slope),land);
		base += vec3(0.54,0.66,0.53)*(1.0-smoothstep(0.005,0.026,abs(h-0.735)));
		vec3 eye = normalize(toward_eye-n*radius_ratio);
		float glint = pow(max(dot(eye,reflect(-sun_direction,n)),0.0),54.0);
		base += vec3(0.82,0.93,1.0)*glint*(1.0-land);
		vec3 storm = cloud_layer(n,eye,0.012,lod);
		base *= 1.0 - 0.31*storm.z;
		float billow = 1.0-detail*0.22*(1.0-smoothstep(0.54,0.86,storm.x));
		base = mix(base,vec3(0.85,0.95,1.0)*billow,smoothstep(0.49,0.78,storm.x));
		emission = lightning_colour(storm.y,light);
	} else {
		float flow = smoothstep(0.065,0.84,data.g);
		float heat = 0.83+0.17*sin(TAU*(data.b+phase*8.0));
		base = mix(vec3(0.10,0.075,0.10),vec3(0.40,0.31,0.31),data.b)*(1.0+slope);
		emission = mix(vec3(0.91,0.13,0.02),vec3(1.6,0.88,0.26),flow*heat)*flow*heat;
		emission += vec3(0.39,0.055,0.015)*sqrt(data.g);
	}
	float haze = kind == 6 ? 0.64 : (kind == 5 ? 0.47 : 0.23);
	vec3 lit = aerial(illuminate(base,light)+sky_tint()*rim*0.35,sky_tint(),n,light,haze);
	return lit*mix(0.32,1.0,sun) + emission;
}

// Reverse the sphere's rotation so a feature keeps the same longitude under
// camera orbit and roll. Positive rotation around Y advances atan(x,z).
vec3 stellar_frame(vec3 local) {
	float c = cos(phase*TAU);
	float s = sin(phase*TAU);
	return vec3(c*local.x-s*local.z,local.y,s*local.x+c*local.z);
}

vec3 active_regions(vec3 hot, vec3 local, vec3 activity) {
	float detail = smoothstep(18.0,80.0,density);
	if (detail <= 0.0) { return hot; }
	vec3 n = stellar_frame(local);
	for (int i=0; i<12; i++) {
		vec4 site = active_sites[i];
		if (dot(site.xyz,n) < 0.949) { continue; }
		vec4 along = active_axes[i];
		float burst = eruption(along.w);
		float life = 0.5 + 0.5*cos(TAU*(phase*0.75+along.w));
		vec2 q = vec2(dot(n,along.xyz),dot(n,cross(site.xyz,along.xyz)))/site.w;
		q += (activity.gb-vec2(0.5))*0.020;
		// Unequal umbrae in a ragged penumbra, with small trailing pores.
		float main = length(q-vec2(0.118,0.0));
		float pair = length(q+vec2(0.118,0.0))*1.46;
		float pore = min(length(q-vec2(0.065,0.036))*2.4,length(q+vec2(0.074,0.025))*3.1);
		float d = min(main,min(pair,pore))/(0.69+0.36*life+0.10*burst);
		float strength = (0.16+0.84*smoothstep(0.14,0.8,life))*detail;
		float umbra = 1.0-smoothstep(0.019,0.032,d);
		float shade = 1.0-smoothstep(0.035,0.065,d);
		float plage = smoothstep(0.033,0.067,d)*(1.0-smoothstep(0.067,0.102,d));
		hot *= 1.0-strength*(0.51*shade+0.36*umbra);
		hot += plasma_colour()*detail*plage*(0.10+0.39*burst)*(0.46+activity.b);
	}
	return hot;
}

vec3 photosphere(vec2 uv, vec3 activity, float lod, float radius, vec3 local) {
	vec2 current = vec2(sin(TAU*(activity.g+phase*3.0)),cos(TAU*(activity.r-phase*2.0)));
	float fire = sample_field(uv + vec2(phase*0.75,0.0) + 0.013*current,lod).g;
	float t = activity.r*0.42 + activity.g*0.33 + fire*0.25 + 0.20*(activity.b-0.48);
	t = floor(t*14.0)/14.0;
	vec3 hot = mix(vec3(0.27,0.48,0.78),vec3(0.79,0.92,1.12),smoothstep(0.08,0.49,t));
	hot = mix(hot,vec3(1.24,1.28,1.34),smoothstep(0.46,0.90,t));
	if (temperature < 4500) {
		hot = mix(vec3(0.87,0.12,0.035),vec3(1.52,0.79,0.37),smoothstep(0.16,0.82,t));
	} else if (temperature < 7500) {
		hot = mix(vec3(0.96,0.49,0.11),vec3(1.56,1.35,0.82),smoothstep(0.13,0.83,t));
	}
	return active_regions(hot,local,activity) * (1.08 - 0.43*smoothstep(0.55,1.0,radius));
}

// Look up the limb in stellar coordinates. Narrow rays emerge from locally
// active regions and fade into the broad halo before reaching the quad edge.
float corona(vec3 tangent, float r, float h, float lod) {
	vec3 limb = normalize(tangent*sqrt(1.0-h*h) + r*r*h*toward_eye);
	vec3 n = stellar_frame(transpose(axis)*limb);
	float altitude = r / sqrt(1.0+h*h*(r*r-1.0)) - 1.0;
	vec2 uv = vec2(0.5+atan(n.x,n.z)/TAU,0.5-asin(clamp(n.y,-1.0,1.0))/PI);
	vec3 grain = sample_field(uv,lod);
	float jet = 0.0;
	for (int i=0; i<12; i++) {
		float proximity = dot(n,active_sites[i].xyz);
		if (proximity > 0.91) {
			jet = max(jet, smoothstep(0.91,0.999,proximity)*eruption(active_axes[i].w));
		}
	}
	float flow = 0.5+0.5*sin(TAU*(phase*9.0-altitude*3.0+grain.g));
	float rays = (0.24+0.76*grain.b)*(0.54+0.46*flow);
	float haze = (0.58+0.30*grain.g)*exp(-altitude*15.0);
	float stream = (0.26+0.79*jet)*rays*exp(-altitude*(6.4-3.4*jet));
	return (haze+stream)*(1.0-smoothstep(1.32,1.54,r));
}

void fragment() {
	vec2 p = (UV - vec2(0.5)) * vec2(2.0,-2.0) * margin;
	// Split each pixel into four gradually. On a level boundary the last fine
	// grid and the new coarse one sample the same coordinates in either direction.
	vec2 coarse = (floor(p * (pixels*0.5)) + 0.5) * (2.0/pixels);
	vec2 fine = (floor(p * pixels) + 0.5) / pixels;
	p = mix(coarse, fine, smoothstep(1.45,2.0,density / pixels));
	float r = length(p);
	float lod = max(0.0,log2(float(textureSize(field,0).x)/(PI*density)));
	vec3 colour;
	float opacity = 1.0;
	float h = radius_ratio;
	float z = sqrt(max(0.0,1.0-r*r));
	vec3 tangent = p.x*right_axis + p.y*up_axis;
	vec4 ring = vec4(0.0);
	if (ring_opacity > 0.0) {
		vec3 ray = tangent*h/sqrt(1.0-h*h) - toward_eye;
		float depth = r <= 1.0 ? (1.0-h*h)/(h*(1.0+h*z)) : 1e8;
		ring = rings(ray,depth,h);
	}
	if (r > 1.0) {
		if (ring.a > 0.0) {
			colour = ring.rgb;
			opacity = ring.a;
		} else if (kind == 0 || kind >= 4) {
			// Altitude of the view ray's nearest point in units of planet radius.
			float altitude = r / sqrt(1.0 + h*h*(r*r-1.0)) - 1.0;
			// From within the outer haze a ray never reaches the top of the
			// atmosphere at closest approach. Fade before the projected edge.
			altitude = max(altitude, 0.115 * (r-1.0) / min(0.56,margin-1.0));
			if (altitude > 0.115) { discard; }
			vec3 normal = normalize(tangent * sqrt(1.0-h*h) + r*r*h*toward_eye);
			float sun = dot(normal,sun_direction);
			float dusk = 1.0-smoothstep(0.02,0.24,abs(sun));
			float column = exp(-altitude*39.0) * (1.0-smoothstep(0.07,0.115,altitude));
			colour = mix(sky_tint(),vec3(1.0,0.50,0.21),dusk);
			opacity = column*(0.025+0.68*smoothstep(-0.18,0.30,sun))*smoothstep(16.0,52.0,density);
		} else if (kind == 3 && r < 1.55) {
			opacity = clamp(corona(tangent,r,h,lod),0.0,1.0);
			colour = mix(plasma_colour(),vec3(1.0),0.10);
		} else { discard; }
	} else {
		// Intersect the eye ray with the sphere, including the perspective shift at close range.
		vec3 n = normalize(tangent*sqrt(1.0-h*h) + (z+h)*toward_eye);
		vec3 local = transpose(axis)*n;
		float longitude = atan(local.x,local.z);
		vec3 east = axis*vec3(cos(longitude),0.0,-sin(longitude));
		vec3 north = cross(n,east);
		vec2 uv = vec2(0.5+longitude/TAU-phase+meridian, 0.5-asin(clamp(local.y,-1.0,1.0))/PI);
		vec3 data = kind == 1 ? air_at(uv,lod) : sample_field(uv,lod);
		float light = dot(n,sun_direction);
		float rim = smoothstep(0.79,1.0,r) * smoothstep(-0.27,0.64,light);
		vec2 sun_uv = vec2(dot(east,sun_direction),-dot(north,sun_direction)) * vec2(0.006,0.012);
		if (kind == 0) {
			colour = terran(uv,data,lod,light,rim,sun_uv,n);
		} else if (kind == 1) {
			colour = gas(data,light,rim,uv,eclipse(n));
		} else if (kind == 2) {
			colour = moon(data,n,east,north,light);
		} else if (kind == 3) {
			colour = photosphere(uv,data,lod,r,local);
		} else {
			colour = world(uv,data,lod,light,rim,n,sun_uv);
		}
		if (ring_opacity > 0.0) {
			colour = mix(colour*ring_shadow(n),ring.rgb,ring.a);
		}
	}
	ALBEDO = OUTPUT_IS_SRGB ? colour : pow(max(colour,vec3(0.0)),vec3(2.2));
	ALPHA = opacity;
}
