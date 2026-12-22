shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

// De l'autre côté du portail : le soir de 1456, le château et ses tours, dessinés comme sur la tapisserie.
// UV : x en mètres depuis le milieu, y en mètres depuis le sol.

uniform float ouvert = 1.0;
uniform float large = 1.7;
uniform float haut = 2.7;

float tour(vec2 p, float x, float l, float h, float toit) {
	float corps = step(abs(p.x - x), l) * step(p.y, h);
	float t = (p.y - h) / toit;
	return max(corps, step(abs(p.x - x), l * 1.25 * (1.0 - t)) * step(0.0, t) * step(t, 1.0));
}

void fragment() {
	vec2 p = UV;
	float h = p.y / haut;
	vec3 c = mix(vec3(1.0, 0.80, 0.45), vec3(0.80, 0.36, 0.42), smoothstep(0.20, 0.55, h));
	c = mix(c, vec3(0.20, 0.17, 0.42), smoothstep(0.45, 0.85, h));
	// Le soleil bas, en trois ronds nets.
	float d = distance(p, vec2(0.22, 0.98));
	c = mix(c, vec3(1.0, 0.90, 0.62), 1.0 - smoothstep(0.40, 0.41, d));
	c = mix(c, vec3(1.0, 0.98, 0.86), 1.0 - smoothstep(0.24, 0.25, d));
	// Les étoiles.
	vec2 q = p * 5.0;
	vec2 i = floor(q);
	float g = fract(sin(dot(i, vec2(12.9, 78.2))) * 43758.5);
	float e = distance(fract(q), vec2(0.5) + 0.3 * vec2(sin(g * 40.0), cos(g * 57.0)));
	c = mix(c, vec3(1.0, 0.93, 0.72), step(0.62, g) * step(0.62, h) * (1.0 - smoothstep(0.05, 0.08, e)) * (0.6 + 0.4 * sin(TIME * 0.7 + g * 30.0)));
	// Les tours, puis la rive.
	float loin = max(tour(p, -0.72, 0.13, 1.05, 0.34), max(tour(p, -0.42, 0.10, 0.92, 0.28), tour(p, 0.62, 0.11, 0.95, 0.30)));
	c = mix(c, vec3(0.52, 0.27, 0.42), max(loin, step(p.y, 0.70 + 0.03 * step(0.5, fract(p.x * 6.0)))));
	float pres = max(tour(p, -0.62, 0.17, 0.86, 0.42), max(tour(p, -0.14, 0.16, 0.76, 0.38), tour(p, 0.46, 0.18, 0.80, 0.40)));
	c = mix(c, vec3(0.24, 0.15, 0.32), max(pres, step(p.y, 0.56 + 0.05 * step(0.5, fract(p.x * 4.5)))));
	c = mix(c, vec3(0.14, 0.10, 0.22), step(p.y, 0.30 + 0.05 * sin(p.x * 3.0)));
	// Au bord, la lueur de l'ouverture.
	float bord = 1.0 - smoothstep(0.0, 0.35, large * 0.5 - abs(p.x));
	c = mix(c, vec3(1.0, 0.86, 0.50), bord * 0.55);
	if (abs(p.x) > large * 0.5 * ouvert) {
		discard;
	}
	if (!OUTPUT_IS_SRGB) {
		c = pow(c, vec3(1.9));
	}
	ALBEDO = c;
}
