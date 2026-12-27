shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

// Une réclame de Clovis (quête 6, scripts/reclames.gd) : une fenêtre qui brille dans le noir. Derrière, il n'y a rien : du carton
// numérique et un petit doigt qui clique.

uniform sampler2D images : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float rang = 0.0;                                   // sa case : quatre colonnes, trois rangs

void fragment() {
	vec3 c;
	if (FRONT_FACING) {
		vec2 k = vec2(mod(rang, 4.0), floor(rang / 4.0 + 0.001));
		c = texture(images, (k + clamp(UV, 0.004, 0.996)) / vec2(4.0, 3.0)).rgb;
		c *= 0.97 + 0.03 * sin(UV.y * 260.0);                 // les lignes d'un écran
	} else {
		vec2 q = abs(fract(UV * vec2(12.0, 8.0)) - 0.5);
		c = mix(vec3(0.17, 0.11, 0.30), vec3(0.36, 0.20, 0.52), smoothstep(0.44, 0.48, max(q.x, q.y)));
		vec2 b = min(UV, 1.0 - UV) * vec2(3.0, 2.0);
		c = mix(vec3(0.93, 0.30, 0.68), c, smoothstep(0.03, 0.05, min(b.x, b.y)));
	}
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(1.9));
}
