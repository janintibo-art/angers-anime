shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;

// Le trait d'encre : une coque retournée, un peu plus grande que l'objet. Au loin, il s'amincit et la brume le
// prend comme le reste ; plus loin encore, il disparaît.

uniform vec3 couleur_contour : source_color = vec3(0.16, 0.13, 0.22);
uniform float epaisseur = 0.0022;
uniform float epaisseur_min = 0.025;
uniform float epaisseur_max = 0.45;
uniform bool normales_lissees = true;
uniform float vent = 0.0;
// L'épaisseur choisie dans les réglages : 0 sans trait, 1 le trait d'origine.
global uniform float trait;

const float FIN = 520.0;

varying flat float code_plat;

void vertex() {
	code_plat = UV2.x;
	vec3 n = normales_lissees ? CUSTOM0.xyz : NORMAL;
	int style = int(UV2.x + 0.25) % 256;
	if (vent > 0.0 && VERTEX.y > 2.2) {
		vec3 base = MODEL_MATRIX[3].xyz;
		float t = TIME * 1.4 + base.x * 0.13 + base.z * 0.11;
		float force = (VERTEX.y - 2.2) * vent;
		VERTEX.x += sin(t) * 0.05 * force;
		VERTEX.z += cos(t * 0.8) * 0.04 * force;
	}
	float loin = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
	float fin = mix(1.0, 0.42, smoothstep(35.0, 240.0, loin)) * (1.0 - smoothstep(FIN * 0.7, FIN, loin));
	// Une devanture ou une enseigne plate n'a pas de coque : son envers se verrait derrière les silhouettes découpées.
	bool plate = (style == 28 || style == 48) && dot(n, n) < 0.01;
	VERTEX = trait > 0.0 && !plate ? VERTEX + n * clamp(loin * epaisseur, epaisseur_min, epaisseur_max) * fin * trait : vec3(0.0);
}

void fragment() {
	// Pas de contour plein derrière les garde-corps ajourés, ni de trait dur autour d'une haie.
	int style = int(code_plat + 0.25) % 256;
	if (style == 8 || style == 24) {
		discard;
	}
	ALBEDO = couleur_contour;
}
