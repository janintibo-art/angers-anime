shader_type spatial;
// Devant les yeux : le noir d'un battement de paupières, et les œillères qui se resserrent quand on avance.
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

uniform float noir = 0.0;
uniform float oeilleres = 0.0;
uniform vec3 teinte : source_color = vec3(0.0);

void fragment() {
	// L'angle avec l'axe de chaque œil : le rond reste au milieu du regard.
	float a = acos(clamp(-normalize(VERTEX).z, -1.0, 1.0));
	float ouvert = mix(1.15, 0.44, oeilleres);
	ALBEDO = teinte;
	ALPHA = max(noir, smoothstep(ouvert, ouvert + 0.26, a) * smoothstep(0.0, 0.25, oeilleres) * 0.96);
}
