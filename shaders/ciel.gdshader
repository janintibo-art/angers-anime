shader_type sky;

uniform vec3 haut : source_color = vec3(0.20, 0.47, 0.92);
uniform vec3 horizon : source_color = vec3(0.70, 0.86, 0.98);
uniform vec3 bas : source_color = vec3(0.78, 0.84, 0.90);
uniform vec3 nuage_clair : source_color = vec3(1.0, 1.0, 1.0);
uniform vec3 nuage_ombre : source_color = vec3(0.74, 0.80, 0.94);
uniform float couverture : hint_range(0.0, 1.0) = 0.48;
uniform float etoiles : hint_range(0.0, 1.0) = 0.0;
uniform vec3 couleur_astre : source_color = vec3(1.0, 0.95, 0.85);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float bruit(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 5; i++) {
		v += a * bruit(p);
		p *= 2.03;
		a *= 0.5;
	}
	return v;
}

void sky() {
	vec3 d = EYEDIR;
	float h = d.y;
	vec3 c = h > 0.0 ? mix(horizon, haut, pow(clamp(h, 0.0, 1.0), 0.55)) : mix(horizon, bas, clamp(-h * 4.0, 0.0, 1.0));
	if (etoiles > 0.0 && h > 0.0) {
		vec2 grille = d.xz / (h + 0.35) * 90.0;
		float e = step(0.992, hash(floor(grille))) * step(length(fract(grille) - 0.5), 0.22);
		c += vec3(0.9, 0.95, 1.0) * e * etoiles * (0.5 + 0.5 * hash(floor(grille) + 3.0));
	}
	if (h > 0.02) {
		vec2 uv = d.xz / (h + 0.18) * 1.6 + vec2(TIME * 0.004, TIME * 0.002);
		float n = fbm(uv);
		float masque = smoothstep(couverture, couverture + 0.03, n);
		float relief = smoothstep(couverture + 0.05, couverture + 0.16, fbm(uv + vec2(0.06, 0.09)));
		vec3 nuage = mix(nuage_ombre, nuage_clair, relief);
		c = mix(c, nuage, masque * smoothstep(0.02, 0.15, h));
	}
	float soleil = dot(d, -LIGHT0_DIRECTION);
	c += couleur_astre * smoothstep(0.9985, 0.9992, soleil) * 0.8;
	c += couleur_astre * pow(max(soleil, 0.0), 24.0) * 0.18;
	COLOR = c;
}
