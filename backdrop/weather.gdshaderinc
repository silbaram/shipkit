// Coordinates are in the planet's rotating frame. The four-turn clock in
// sky_body.gd is also used by the winds, flashes and polar lights.
uniform vec4 fronts[3]; // longitude, latitude (UV), angular radius, time offset
uniform bool weather_enabled = true;
uniform bool lightning_enabled = true;

// Wrap the displacement before scaling at the centre's latitude. None of
// the storms reach the poles, so the same footprint works across the seam.
vec2 weather_delta(vec2 uv, vec2 center) {
	return vec2((fract(uv.x-center.x+0.5)-0.5)*TAU*sin(center.y*PI),(uv.y-center.y)*PI);
}

// Short backlit cloud patches. Limit the bright core to the storm, and
// fade it out at flight distance so single distant pixels don't flash.
float lightning(vec2 q, float offset) {
	if (!lightning_enabled || density <= 48.0) { return 0.0; }
	float tick = phase*48.0 + offset;
	float t = fract(tick);
	if (t >= 0.13) { return 0.0; }
	float pulse = smoothstep(0.0,0.029,t)*(1.0-smoothstep(0.033,0.13,t));
	// Three successive discharges, spaced around the eyewall.
	float angle = TAU*(offset+mod(floor(tick),3.0)/3.0);
	vec2 radial = vec2(cos(angle),sin(angle));
	vec2 p = vec2(dot(q,radial)-0.37,dot(q,vec2(-radial.y,radial.x)));
	float fog = exp(-dot(p,p)*43.0);
	float zig = 0.021*sin(p.y*59.0) + 0.011*sin(p.y*127.0+offset);
	float line = exp(-abs(p.x+zig-0.20*p.y)*83.0-abs(p.y)*8.0);
	float fork = exp(-abs(p.x-zig+0.66*p.y)*108.0-abs(p.y-0.06)*16.0);
	return pulse*(0.50*fog+0.76*line+0.42*fork)*smoothstep(48.0,135.0,density);
}

vec3 lightning_colour(float flash, float light) {
	return vec3(0.52,0.72,1.0)*flash*(1.0-0.66*smoothstep(-0.2,0.65,light));
}

// Return the cloud density and local discharge together. Calling this at a
// sunward offset casts the same spiralling cloud deck onto the water.
vec2 cyclone(vec2 wind, float lod, float clouds, bool shadow) {
	if (!weather_enabled || density <= 24.0) { return vec2(clouds,0.0); }
	for (int i=0; i<3; i++) {
		vec4 front = fronts[i];
		vec2 center = front.xy + vec2(0.0,0.014*sin(TAU*(phase*2.0+front.w)));
		vec2 q = weather_delta(wind,center)/(0.81*front.z);
		float r = length(q);
		if (r >= 1.32) { continue; }
		// The eye weakens over high terrain. Sample a broad area rather
		// than switching states as it crosses a single shoreline pixel.
		float h = sample_field(center+vec2(phase*0.25,0.0),4.0).r;
		float coast = kind==6 ? 0.73 : 0.49;
		float strength = 1.0-0.72*smoothstep(coast-0.04,coast+0.18,h);
		strength *= smoothstep(24.0,80.0,density)*(0.86+0.14*sin(TAU*(phase*3.0+front.w)));
		float hand = center.y<0.5 ? 1.0 : -1.0;
		float turn = hand*(TAU*(phase*8.0+front.w) + 5.6*log(0.48+r));
		vec2 p = mat2(vec2(cos(turn),sin(turn)),vec2(-sin(turn),cos(turn)))*q;
		vec2 sample_uv = front.xy + p*vec2(0.096,0.192);
		vec3 billow = sample_field(sample_uv,lod);
		// Break up the eyewall with smaller cloud cells. The outer rain
		// bands draw out into streaks as the wind shears them apart.
		float cells = sample_field(front.xy+p*vec2(0.25,0.34),lod).g - 0.40;
		float fringe = billow.g-0.40;
		float angle = atan(p.y,p.x+0.00001) + 0.94*fringe + 0.45*cells;
		float arms = 0.50+0.25*cos(2.0*angle)+0.17*cos(3.0*angle+0.8)+0.08*cos(7.0*angle+front.w*TAU);
		float eye = smoothstep(0.036,0.117,r+0.052*cells);
		float wall = exp(-51.0*(r-0.175)*(r-0.175));
		float bands = 0.38 + 0.40*arms + 0.36*fringe + 0.22*cells + 0.33*wall;
		float mask = (1.0-smoothstep(0.45,1.32,r))*strength;
		float cover = mix(clouds,eye*bands,mask);
		float flash = shadow ? 0.0 : lightning(q,front.w)*mask*smoothstep(0.36,0.64,cover);
		return vec2(cover,flash);
	}
	return vec2(clouds,0.0);
}

// An advancing, scalloped dust wall with a long wind-streaked wake. Terrain
// stays in the ground frame while the suspended sand travels over it.
vec3 dust_storm(vec3 ground, vec2 uv, vec3 terrain, float lod) {
	if (!weather_enabled || density <= 24.0) { return ground; }
	for (int i=0; i<3; i++) {
		vec4 front = fronts[i];
		vec2 center = front.xy + vec2(phase*0.75,0.032*sin(TAU*(phase*2.0+front.w)));
		vec2 q = weather_delta(uv,center)/(front.z*vec2(1.9,0.77));
		if (abs(q.y)>1.1 || q.x < -1.6 || q.x > 0.85) { continue; }
		vec2 trail = front.xy + q*vec2(0.09,0.16) - vec2(phase,0.0);
		vec3 dust_field = sample_field(trail,lod);
		float billow = dust_field.r;
		float wave = 0.09*sin(q.y*11.0+phase*TAU*3.0) + 0.24*(billow-0.5) + 0.065*(dust_field.b-0.5);
		float edge = q.x + 0.55*q.y*q.y + wave - 0.39 + 0.13*terrain.r;
		float mask = (1.0-smoothstep(0.60,1.10,abs(q.y)))*smoothstep(-1.60,-0.56,q.x);
		mask *= smoothstep(24.0,84.0,density)*(0.84+0.16*sin(TAU*(phase*4.0+front.w)));
		float ridge = exp(-abs(edge)*12.0);
		float shadow = exp(-abs(edge-0.082)*20.0);
		float streak = sin(q.y*48.0+billow*7.0+phase*TAU*5.0+2.6*dust_field.b);
		float sand = 0.24 + 0.31*billow + 0.13*streak + 0.15*dust_field.b;
		float opacity = mask*(1.0-smoothstep(-0.08,0.06,edge))*smoothstep(-1.45,-0.24,edge);
		vec3 dust = mix(vec3(0.82,0.41,0.16),vec3(1.0,0.88,0.59),clamp(sand+0.54*ridge,0.0,1.0));
		ground *= 1.0 - mask*shadow*0.45;
		return mix(ground,dust,opacity*(0.70+0.28*ridge));
	}
	return ground;
}

// Folded curtains at both magnetic poles. Use integer longitude harmonics
// and offset the southern oval. The green base fades into a violet fringe.
vec3 aurora(vec2 uv, float light, float clouds) {
	float lat = abs(uv.y-0.5);
	if (!weather_enabled || lat<0.23 || light>0.04 || density<=24.0) { return vec3(0.0); }
	float u = TAU*(uv.x+fronts[0].w+step(0.5,uv.y)*0.38);
	float time = TAU*phase;
	float bend = 0.23*sin(u*5.0+time*4.0) + 0.075*sin(u*13.0-time*8.0);
	float arc = lat - 0.34 - 0.03*sin(u*2.0+time) - 0.058*bend;
	float rays = 0.63+0.22*sin(u*37.0+bend*9.0-time*11.0)+0.15*sin(u*61.0+time*7.0);
	float wave = 0.50+0.50*sin(u*3.0+time*6.0+bend*2.0);
	float night = (1.0-smoothstep(-0.35,0.04,light))*smoothstep(24.0,86.0,density);
	float curtain = smoothstep(-0.008,0.002,arc)*(1.0-smoothstep(0.002,0.04+0.026*wave,arc));
	float ribbon = exp(-abs(arc)*114.0) + 0.46*exp(-abs(arc+0.019+0.014*bend)*162.0);
	vec3 tint = mix(vec3(0.06,0.80,0.48),vec3(0.53,0.24,0.86),smoothstep(0.001,0.032,arc));
	return tint*(0.70*ribbon+0.56*curtain*rays)*night*(0.33+0.67*wave)*(1.0-0.27*clouds);
}
