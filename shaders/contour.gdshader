shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled, fog_disabled;

uniform vec3 couleur_contour : source_color = vec3(0.16, 0.13, 0.22);
uniform float epaisseur = 0.0022;
uniform float epaisseur_min = 0.025;
uniform float epaisseur_max = 0.45;
uniform bool normales_lissees = true;

void vertex() {
	vec3 n = normales_lissees ? CUSTOM0.xyz : NORMAL;
	vec3 vue = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float d = clamp(length(vue) * epaisseur, epaisseur_min, epaisseur_max);
	VERTEX += n * d;
}

void fragment() {
	ALBEDO = couleur_contour;
}
