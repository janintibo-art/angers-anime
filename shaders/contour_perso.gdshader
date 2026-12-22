shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;

// Le trait d'encre des personnages : plus fin que celui des maisons, et teinté par ce qu'il entoure.

uniform vec3 couleur_contour : source_color = vec3(0.16, 0.13, 0.22);
uniform float epaisseur = 0.0011;
uniform float epaisseur_min = 0.0035;
uniform float epaisseur_max = 0.2;
// L'épaisseur choisie dans les réglages : 0 sans trait, 1 le trait d'origine.
global uniform float trait;

varying float loin;

void vertex() {
	loin = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
	float fin = mix(1.0, 0.42, smoothstep(35.0, 240.0, loin));
	VERTEX = trait > 0.0 ? VERTEX + NORMAL * clamp(loin * epaisseur, epaisseur_min, epaisseur_max) * fin * trait : vec3(0.0);
}

void fragment() {
	vec3 c = COLOR.rgb;
	if (OUTPUT_IS_SRGB) {
		c = pow(c, vec3(1.0 / 1.8));
		c = c * c * 0.62;
	} else {
		c = c * 0.16;
	}
	ALBEDO = mix(couleur_contour, c, 0.42 * (1.0 - smoothstep(20.0, 60.0, loin)));
}
