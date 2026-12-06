shader_type spatial;
// Diesel Shop surfaces, procedural in world space (no UVs): 0 concrete with oil stains, 1 brick,
// 2 corrugated tin, 3 worn paint (columns, railings, crane), 4 plain.
uniform int mode = 0;
uniform vec3 color_a : source_color = vec3(0.17, 0.16, 0.15);
uniform vec3 color_b : source_color = vec3(0.27, 0.26, 0.24);
uniform float scale = 0.35;
uniform float stains = 0.8;
uniform float rough = 0.7;
uniform float metal = 0.0;
uniform float emit = 0.0;

varying vec3 wp;
varying vec3 wn;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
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
	for (int i = 0; i < 5; i++) {
		v += a * vnoise(p);
		p = p * 2.03 + vec3(1.7, 9.2, 3.1);
		a *= 0.5;
	}
	return v;
}
void fragment() {
	vec3 col = color_a;
	float r = rough;
	float m = metal;
	if (mode == 0) {
		float n = mix(fbm(wp * scale), fbm(wp * 9.0), 0.35);
		col = mix(color_a, color_b, smoothstep(0.25, 0.75, n));
		// oil and fuel stains, heavier near the track (x = 0)
		float near = (1.0 - smoothstep(1.0, 4.0, abs(wp.x))) * 0.22;
		float st = smoothstep(0.62 - near, 0.7 - near, fbm(wp * 1.6 + vec3(3.0)) * (0.6 + 0.5 * stains));
		st = clamp(st, 0.0, 1.0);
		col = mix(col, color_a * vec3(0.45, 0.42, 0.38), st * 0.85);
		r = mix(mix(0.6, 0.9, fbm(wp * 9.0)), 0.55, st);
	} else if (mode == 1) {
		// bricks run along whichever wall this is
		float u = (abs(wn.x) > abs(wn.z)) ? wp.z : wp.x;
		float row = floor(wp.y / 0.075);
		float uu = u / 0.22 + mod(row, 2.0) * 0.5;
		float bi = floor(uu);
		vec2 f = vec2(fract(uu), fract(wp.y / 0.075));
		float mortar = step(f.x, 0.04) + step(f.y, 0.1);
		vec3 bc = mix(vec3(0.24, 0.085, 0.05), vec3(0.16, 0.06, 0.04), h3(vec3(bi, row, 1.0)));
		col = mix(bc, vec3(0.3, 0.27, 0.23), clamp(mortar, 0.0, 1.0));
		col = mix(col, vec3(0.04, 0.035, 0.03), (1.0 - smoothstep(0.0, 1.6, wp.y)) * 0.55);
		r = 0.9;
	} else if (mode == 2) {
		float u = (abs(wn.y) > 0.5) ? wp.z : ((abs(wn.x) > abs(wn.z)) ? wp.z : wp.x);
		float rib = sin(u * 6.2832 * 2.6);
		float n = fbm(wp * 0.8);
		col = mix(color_a, vec3(0.2, 0.11, 0.06), smoothstep(0.4, 0.75, n));
		col *= 0.85 + 0.15 * rib;
		r = 0.6;
		m = 0.5;
	} else if (mode == 3) {
		float n = fbm(wp * 2.5);
		float wear = smoothstep(0.68, 0.85, n + fbm(wp * 12.0) * 0.25);
		col = mix(color_a, color_a * 0.55 + vec3(0.05, 0.03, 0.02), smoothstep(0.3, 0.8, fbm(wp * 0.7)) * 0.5);
		col = mix(col, vec3(0.22, 0.12, 0.06), wear * 0.4);
		r = mix(rough, 0.85, wear);
	}
	ALBEDO = col;
	ROUGHNESS = r;
	METALLIC = m;
	EMISSION = col * emit;
}
