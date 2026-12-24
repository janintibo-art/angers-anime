shader_type spatial;
// L'écran que porte le casque : l'image du jeu, avec sa transparence, par-dessus tout le reste. Au spectacle, elle est pleine.
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

// « source_color » : sans lui, les deux moteurs de rendu ne lisent pas la même couleur dans l'image d'une vue.
uniform sampler2D image : source_color, filter_linear, repeat_disable;
uniform float opacite = 1.0;
// 1 : toile de spectacle, bords adoucis ; 0 : simple vitre.
uniform float toile = 0.0;
// Ce que l'image de la ville reçoit après coup (saturation, contraste) ; l'écrit garde ses vraies couleurs.
uniform float saturation = 1.0;
uniform float contraste = 1.0;

vec3 en_lumiere(vec3 c) {
	return mix(pow((c + vec3(0.055)) * (1.0 / 1.055), vec3(2.4)), c * (1.0 / 12.92), lessThan(c, vec3(0.04045)));
}

vec3 en_ecran(vec3 c) {
	return mix(vec3(1.055) * pow(c, vec3(1.0 / 2.4)) - vec3(0.055), c * 12.92, lessThan(c, vec3(0.0031308)));
}

void fragment() {
	vec4 t = texture(image, UV);
	if (toile > 0.5) {
		vec2 bord = smoothstep(vec2(0.0), vec2(0.004, 0.007), min(UV, 1.0 - UV));
		ALBEDO = t.rgb;
		ALPHA = opacite * bord.x * bord.y;
	} else {
		// La vue mélange ses dessins sur du vide : la couleur y est déjà multipliée par la transparence.
		vec3 c = t.a > 0.002 ? clamp(en_ecran(t.rgb) / t.a, vec3(0.0), vec3(1.0)) : vec3(0.0);
		c = mix(vec3(0.5), c, 1.0 / contraste);
		c = clamp(mix(vec3(dot(c, vec3(0.333333))), c, 1.0 / saturation), vec3(0.0), vec3(1.0));
		ALBEDO = en_lumiere(c);
		ALPHA = t.a * opacite;
	}
}
