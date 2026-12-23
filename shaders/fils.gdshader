shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, skip_vertex_transform;

// Les fils de tapisserie : des rubans tournés vers l'œil, cernés d'encre, qui se tissent par un bout et se défont par
// l'autre. Maillage fait par scripts/fils.gd : NORMAL = sens du fil, UV.x = place le long du fil (0 à 1), UV.y = son
// bord (0 ou 1), UV2 = (largeur en mètres, départ : 0 tout de suite, 1 en dernier), COLOR = sa teinte.

global uniform float nuit;
// Ce qui est tissé, de 0 à 1 ; ce qui s'est défait, de 0 à 1.
uniform float tisse = 1.0;
uniform float defait = 0.0;
// Frémissement, en mètres.
uniform float souffle = 0.015;
// Les fils s'affinent en montant (la colonne qui marque un lieu).
uniform float pointe = 0.0;
// Une perle de lumière qui court le long de chaque fil ; zéro : aucune.
uniform float perle = 0.6;
uniform float mince = 0.0011;
// Sur quelle part de sa longueur le bout du fil s'éclaire.
uniform float lueur = 0.07;
uniform float force = 1.0;

varying flat float depart;
varying float large_px;

void vertex() {
	depart = UV2.y;
	vec3 p = VERTEX;
	float t = TIME * 1.3;
	p += souffle * vec3(sin(t + UV.x * 17.0 + depart * 40.0), sin(t * 0.8 + UV.x * 11.0 + depart * 23.0) * 0.6, sin(t * 1.1 + UV.x * 14.0 + depart * 31.0));
	vec3 v = (MODELVIEW_MATRIX * vec4(p, 1.0)).xyz;
	vec3 sens = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 travers = cross(sens, normalize(v));
	travers = length(travers) > 0.01 ? normalize(travers) : vec3(1.0, 0.0, 0.0);
	// Jamais plus fin qu'un pixel ou deux : un fil qui clignote au loin serait pire que pas de fil.
	float large = UV2.x * (1.0 - pointe * smoothstep(0.55, 1.0, UV.x));
	float visible = max(large, -v.z * mince);
	large_px = visible / max(-v.z * 0.0011, 0.0001);
	v += travers * (UV.y - 0.5) * visible;
	VERTEX = v;
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float tete = tisse * 1.4 - depart * 0.4;
	float queue = defait * 1.4 - depart * 0.4;
	if (UV.x >= tete || UV.x < queue || force <= 0.0) {
		discard;
	}
	float bord = abs(UV.y - 0.5) * 2.0;
	vec3 c = COLOR.rgb;
	// La torsade du fil : des hachures de biais, vues de près seulement.
	float torsade = step(0.5, fract(UV.x * 26.0 + UV.y * 0.6));
	c *= 1.0 - 0.13 * torsade * smoothstep(5.0, 12.0, large_px);
	c = mix(c, mix(c, vec3(1.0), 0.45), 1.0 - smoothstep(0.14, 0.24, abs(UV.y - 0.32)));
	// Le bout qui avance, et la perle de lumière.
	float tige = tisse < 1.0 ? 1.0 - smoothstep(0.0, lueur, tete - UV.x) : 0.0;
	tige = max(tige, defait > 0.0 ? 1.0 - smoothstep(0.0, lueur, UV.x - queue) : 0.0);
	float court = fract(UV.x * 1.0 - TIME * 0.22 - depart * 3.7);
	tige = max(tige, perle * smoothstep(0.88, 0.94, court) * (1.0 - smoothstep(0.94, 1.0, court)));
	c = mix(c, vec3(1.0, 0.97, 0.84), tige * 0.85);
	// Le trait d'encre au bord, plus discret la nuit où le fil luit.
	float encre = smoothstep(0.66, 0.80, bord) * smoothstep(2.5, 6.0, large_px);
	c = mix(c, vec3(0.16, 0.11, 0.20), encre * mix(0.95, 0.75, nuit));
	if (!OUTPUT_IS_SRGB) {
		c = pow(c, vec3(1.9));
	}
	ALBEDO = c;
}
