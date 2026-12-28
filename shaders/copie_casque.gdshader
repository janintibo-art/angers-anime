shader_type canvas_item;
// L'image du jeu, telle que le casque l'attend pour la poser lui-même (ecran_flottant.gd, « l'écran confié au casque »). Il mélange
// en lumière, et non en couleurs d'écran : sans cette copie, tout ce qui est à demi transparent s'assombrirait.
render_mode unshaded, blend_disabled;

uniform sampler2D image : filter_linear, repeat_disable;
uniform float opacite = 1.0;
// 1 : toile de spectacle, pleine, bords adoucis ; 0 : simple vitre.
uniform float toile = 0.0;

vec3 en_lumiere(vec3 c) {
	return mix(pow((c + vec3(0.055)) * (1.0 / 1.055), vec3(2.4)), c * (1.0 / 12.92), lessThan(c, vec3(0.04045)));
}

vec3 en_ecran(vec3 c) {
	return mix(vec3(1.055) * pow(c, vec3(1.0 / 2.4)) - vec3(0.055), c * 12.92, lessThan(c, vec3(0.0031308)));
}

void fragment() {
	vec4 t = texture(image, UV);
	float a = t.a;
	vec3 c = t.rgb;
	if (toile > 0.5) {
		vec2 bord = smoothstep(vec2(0.0), vec2(0.004, 0.007), min(UV, 1.0 - UV));
		a = bord.x * bord.y;
	} else {
		c = a > 0.002 ? clamp(c / a, vec3(0.0), vec3(1.0)) : vec3(0.0);
	}
	a *= opacite;
	COLOR = vec4(a > 0.998 ? c : en_ecran(en_lumiere(c) * a), a);
}
