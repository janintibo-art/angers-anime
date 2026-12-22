shader_type spatial;
render_mode cull_back, specular_disabled;

// Grandes baies de la gare : meneaux, reflets de ciel, et le hall qu'on devine derrière, avec ses
// lampes et ses voyageurs en ombres. UV : mètres le long de la façade (vers la droite) et en hauteur.

#include "lumiere_toon.gdshaderinc"

global uniform float nuit;
uniform float hauteur = 7.0;
uniform vec2 maille = vec2(1.55, 2.35);

varying vec3 normale_monde;
varying vec3 pos_monde;

void vertex() {
	normale_monde = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	pos_monde = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 regard = normalize(pos_monde - CAMERA_POSITION_WORLD);
	vec3 droite = cross(vec3(0.0, 1.0, 0.0), normale_monde);
	float face = max(-dot(regard, normale_monde), 0.12);
	vec2 fuite = vec2(dot(regard, droite), regard.y) / face;

	// Le fond du hall, à six mètres derrière la vitre.
	vec2 q = UV + fuite * 6.0;
	vec3 fond = mix(vec3(0.20, 0.24, 0.36), vec3(0.34, 0.40, 0.52), smoothstep(0.0, 6.0, q.y));
	float n = floor(q.x / 5.2);
	vec2 a = vec2(fract(q.x / 5.2) * 5.2, q.y);
	float h = hasard(vec2(n, 7.0));
	if (q.y < 0.0) {
		fond = vec3(0.26, 0.27, 0.34) * (0.9 + 0.2 * step(0.5, fract(q.x * 0.5)));
	} else if (h > 0.35 && a.x > 1.1 && a.x < 3.9 && a.y > 0.9 && a.y < 2.9) {
		// Guichets et affiches.
		fond = h > 0.75 ? vec3(0.86, 0.66, 0.30) : (h > 0.55 ? vec3(0.62, 0.30, 0.34) : vec3(0.34, 0.56, 0.58));
		fond *= 0.72 + 0.28 * step(1.5, a.y);
	}
	vec2 lampe = vec2(fract(q.x / 2.6) - 0.5, q.y - 5.6) * vec2(2.6, 1.0);
	float lueur = 1.0 - smoothstep(0.16, 0.26, length(lampe * vec2(0.55, 1.4)));
	fond = mix(fond, vec3(1.0, 0.90, 0.66), lueur);
	// Les voyageurs, à deux mètres derrière la vitre : tous regardent le panneau.
	vec2 v = UV + fuite * 2.2;
	float m = floor(v.x / 1.7);
	float qui = hasard(vec2(m, 1.0));
	if (qui > 0.42) {
		vec2 c = vec2(fract(v.x / 1.7) * 1.7 - 0.55 - 0.6 * hasard(vec2(m, 2.0)), v.y);
		float taille = 1.45 + 0.35 * hasard(vec2(m, 5.0));
		float corps = step(abs(c.x), 0.23 - 0.05 * abs(c.y - 0.9)) * step(c.y, taille - 0.24) * step(-0.2, c.y);
		float tete = step(length((c - vec2(0.0, taille - 0.12)) * vec2(1.0, 0.85)), 0.135);
		float valise = step(abs(c.x - 0.42), 0.16) * step(abs(c.y - 0.30), 0.27) * step(0.7, qui);
		fond = mix(fond, vec3(0.12, 0.13, 0.22), clamp(corps + tete + valise, 0.0, 1.0) * 0.92);
	}

	// Le ciel dans la vitre, et de grands reflets en biais qui glissent quand on marche.
	vec3 ciel = mix(vec3(0.24, 0.36, 0.56), vec3(0.62, 0.78, 0.94), clamp(UV.y / hauteur, 0.0, 1.0));
	float d = fract((UV.x * 0.62 + UV.y) * 0.105 + fuite.x * 0.05);
	float reflet = step(0.42, d) * step(d, 0.56) + step(0.61, d) * step(d, 0.645);
	ciel = mix(ciel, vec3(0.92, 0.97, 1.0), reflet * 0.8);
	float miroir = mix(0.42 + 0.30 * reflet, 0.10, nuit) + 0.35 * pow(1.0 - face, 3.0) * (1.0 - nuit);
	vec3 c = mix(fond, ciel, clamp(miroir, 0.0, 0.92));

	// Meneaux et traverses blancs, adoucis sur un pixel.
	vec2 g = UV / maille;
	vec2 bord = (0.5 - abs(fract(g) - 0.5)) * maille;
	vec2 l = fwidth(UV) * 0.7;
	vec2 trait = 1.0 - smoothstep(vec2(0.035) - l, vec2(0.035) + l, bord);
	float cadre = max(trait.x, trait.y) * (1.0 - 0.45 * smoothstep(0.05, 0.22, l.x));
	c = mix(c, vec3(0.93, 0.94, 0.95), cadre);
	ALBEDO = c;
	EMISSION = fond * vec3(1.25, 1.0, 0.72) * nuit * 1.1 * (1.0 - cadre);
	SPECULAR = 0.0;
	ROUGHNESS = 1.0;
}
