shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

// L'ombre peinte sous ce qui touche le sol, là où le rendu n'a pas d'ombres portées (casque autonome) :
// sans elle, les passants, les voitures et les bancs ont l'air de flotter. Voir scripts/ombres.gd.

global uniform float nuit;
uniform float force = 0.50;

void fragment() {
	float d = length(UV - vec2(0.5)) * 2.0;
	ALBEDO = vec3(0.05, 0.05, 0.13);
	ALPHA = force * (1.0 - smoothstep(0.58, 0.96, d)) * (1.0 - 0.45 * nuit);
}
