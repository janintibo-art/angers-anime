shader_type spatial;
render_mode cull_back, specular_disabled;

// Voie ferrée : traverses et ballast peints sur un ruban. Les rails, eux, sont en relief.
// UV : x = mètres depuis l'axe de la voie, y = mètres le long de la voie. COLOR : le gravier autour.

#include "lumiere_toon.gdshaderinc"

const float PAS = 0.62;
global uniform float pluie;

varying float distance_vue;

void vertex() {
	distance_vue = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec3 gravier = COLOR.rgb;
	float cote = abs(UV.x);
	float rang = floor(UV.y / PAS);
	float f = abs(fract(UV.y / PAS) - 0.5) * PAS;
	float flou = max(fwidth(UV.y), 0.004);
	float usure = hasard(vec2(rang, 3.0));
	// Une traverse sur vingt est de travers : la compagnie a d'autres priorités.
	float longueur = 1.24 + 0.10 * usure;
	float traverse = (1.0 - smoothstep(0.125 - flou, 0.125 + flou, f)) * (1.0 - smoothstep(longueur, longueur + 0.03, cote));
	// De loin, les traverses se fondent en une teinte moyenne : pas de scintillement.
	float loin = smoothstep(0.10, 0.34, flou);
	traverse = mix(traverse, 0.40 * (1.0 - smoothstep(1.24, 1.34, cote)), loin);
	vec3 bois = gravier * vec3(0.52, 0.44, 0.40) * (0.86 + 0.30 * usure);
	float pres = 1.0 - smoothstep(14.0, 40.0, distance_vue);
	bois *= 1.0 - 0.14 * pres * step(0.6, bruit_doux(vec2(UV.x * 1.5, UV.y * 26.0)));
	// Ballast : cailloux clairs et sombres, et un talus qui s'effiloche sur les bords.
	float caillou = hasard(floor(UV * 13.0));
	float bord = smoothstep(1.35, 1.68, cote + 0.22 * (bruit_doux(UV * 3.0) - 0.5));
	vec3 ballast = gravier * (0.86 + 0.20 * (caillou - 0.5) * pres);
	vec3 c = mix(mix(ballast, bois, traverse), gravier, bord);
	// Ombre et rouille au pied des rails.
	float pied = 1.0 - smoothstep(0.05, 0.17, abs(cote - 0.72));
	c = mix(c, c * vec3(0.66, 0.56, 0.50), pied * 0.8);
	ALBEDO = c * mix(vec3(1.0), vec3(0.70, 0.73, 0.79), pluie);
	SPECULAR = 0.0;
	ROUGHNESS = 1.0;
}
