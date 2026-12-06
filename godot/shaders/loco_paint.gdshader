shader_type spatial;
// Locomotive exterior paint with earned weathering. Everything is procedural in model space
// (metres, y up, front toward -z), so no UVs or textures are needed and colours change live.

uniform int zone = 0;                 // 0 body (two-tone), 1 band/pin/lettering, 2 frame & trucks, 3 handrails, 4 bare metal
uniform vec3 color_a : source_color = vec3(0.36, 0.08, 0.07);   // body upper (or the zone colour)
uniform vec3 color_b : source_color = vec3(0.17, 0.10, 0.07);   // body lower
uniform float split_y = 2.84;          // two-tone split height above the rail
uniform float deck_y = 1.84;
uniform float roof_y = 4.4;
uniform float finish = 0.5;            // 0 gloss, 0.5 satin, 1 sun faded (chalky)
uniform float metallic_v = 0.0;
uniform float base_rough = 0.45;
// weathering 0..1 (earned on the road; see design/DIESEL_SHOP.md)
uniform float grime = 0.0;
uniform float dust = 0.0;
uniform float soot = 0.0;
uniform float brake = 0.0;
uniform float fade = 0.0;
uniform float rust = 0.0;

varying vec3 mp;
varying vec3 mn;

void vertex() {
	mp = VERTEX;
	mn = NORMAL;
}

float h3(vec3 p) {
	p = fract(p * 0.3183099 + vec3(0.71, 0.113, 0.419));
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}
float vnoise(vec3 x) {
	vec3 i = floor(x);
	vec3 f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(h3(i), h3(i + vec3(1, 0, 0)), f.x), mix(h3(i + vec3(0, 1, 0)), h3(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(h3(i + vec3(0, 0, 1)), h3(i + vec3(1, 0, 1)), f.x), mix(h3(i + vec3(0, 1, 1)), h3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float fbm(vec3 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		v += a * vnoise(p);
		p = p * 2.03 + vec3(1.7, 9.2, 3.1);
		a *= 0.5;
	}
	return v;
}

void fragment() {
	vec3 col = color_a;
	if (zone == 0) {
		float edge = smoothstep(-0.004, 0.004, mp.y - split_y);
		col = mix(color_b, color_a, edge);
	}
	float rough = base_rough;
	float metal = metallic_v;
	bool painted = zone <= 3;
	float n1 = fbm(mp * vec3(1.4, 1.4, 1.4));
	float n2 = fbm(mp * vec3(7.0, 7.0, 7.0));
	if (painted) {
		// finish: gloss / satin / chalky
		rough = mix(0.22, 0.62, finish);
		// sun fade: the upper surfaces lose saturation and go chalky first
		float f = clamp(fade + finish * 0.35, 0.0, 1.0) * (0.55 + 0.45 * smoothstep(deck_y, roof_y, mp.y)) * (0.8 + 0.4 * n1);
		float lum = dot(col, vec3(0.3, 0.59, 0.11));
		col = mix(col, vec3(lum) * 1.25 + vec3(0.06, 0.05, 0.04), clamp(f * 0.6, 0.0, 0.6));
		rough = mix(rough, 0.85, f * 0.6);
	}
	// rust and paint chips: blotches that grow with age, more low down
	if (painted && rust > 0.0) {
		float n3 = fbm(mp * 16.0);
		float r = smoothstep(0.86 - rust * 0.22, 0.9 - rust * 0.22, n3 * 0.75 + n1 * 0.3 + (1.0 - smoothstep(0.0, roof_y, mp.y)) * 0.1) * smoothstep(0.0, 0.3, rust);
		col = mix(col, mix(vec3(0.28, 0.12, 0.05), vec3(0.16, 0.07, 0.03), n1), r);
		rough = mix(rough, 0.9, r);
	}
	// road grime: dark spray from the bottom up, streaked
	float low = 1.0 - smoothstep(0.2, split_y + 0.4, mp.y);
	float streak = fbm(vec3(mp.x * 3.0, mp.y * 0.6, mp.z * 3.0));
	float g = clamp(grime * (low * 1.2 + 0.15) * (0.55 + 0.7 * streak), 0.0, 0.92);
	col = mix(col, vec3(0.07, 0.06, 0.05), g);
	rough = mix(rough, 0.8, g);
	// brake and sand dust on the running gear
	float bk = brake * (1.0 - smoothstep(0.2, deck_y * 0.85, mp.y)) * (0.6 + 0.6 * n2);
	col = mix(col, vec3(0.17, 0.085, 0.04), clamp(bk, 0.0, 0.8));
	// dust: settles on upward faces and the lower body, heavier toward the rear (+z)
	float up = smoothstep(0.35, 0.9, mn.y);
	float rear = 0.75 + 0.25 * smoothstep(-6.0, 10.0, mp.z);
	float d = clamp(dust * (up * 0.9 + low * 0.45 + 0.1) * rear * (0.5 + 0.8 * n1), 0.0, 0.9);
	col = mix(col, vec3(0.36, 0.31, 0.24), min(d * 0.55, 0.42));
	rough = mix(rough, 0.95, d);
	// exhaust soot: the roof, and streaks running down the hood sides from the roof edge
	float roofmask = up * smoothstep(roof_y - 0.9, roof_y - 0.1, mp.y);
	float runs = smoothstep(deck_y + 0.6, roof_y, mp.y) * (1.0 - up) * smoothstep(0.45, 0.8, fbm(vec3(mp.x * 2.0, mp.y * 0.35, mp.z * 6.0)));
	float s = clamp(soot * (roofmask * 1.1 + runs * 0.8) * (0.6 + 0.6 * n1), 0.0, 0.95);
	col = mix(col, vec3(0.025, 0.022, 0.02), s);
	rough = mix(rough, 0.75, s);
	ALBEDO = col;
	ROUGHNESS = clamp(rough, 0.05, 1.0);
	METALLIC = metal * (1.0 - max(g, max(d, s)));
}
