shader_type spatial;
render_mode blend_mix, unshaded, cull_back, depth_draw_never, shadows_disabled;

// Ce qui est écrit sur la grande ardoise, et ce que l'éponge en a laissé (scripts/compte.gd).
global uniform vec4 torche;
global uniform vec4 penombre;
uniform sampler2D ecrit : filter_linear_mipmap, repeat_disable, hint_default_transparent;
uniform vec2 taille = vec2(7.8, 5.2);
uniform sampler2D passee : filter_linear, repeat_disable, hint_default_black;    // où l'éponge est passée
uniform float sec = 0.0;

float h2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float bruit(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	vec2 p = UV * taille;
	float passe = smoothstep(0.42, 0.62, texture(passee, UV).r + 0.16 * (bruit(p * 5.0) - 0.5));
	// L'eau descend toute seule, par filets, et emporte ce qu'elle trouve.
	float filet = smoothstep(0.62, 0.70, bruit(vec2(p.x * 7.0, 3.7)));
	float longueur = 0.25 + 1.15 * bruit(vec2(p.x * 3.1, 8.3));
	for (int k = 1; k <= 5; k++) {
		passe = max(passe, filet * smoothstep(0.45, 0.60, texture(passee, UV - vec2(0.0, longueur * float(k) / 5.0 / taille.y)).r));
	}
	float craie = texture(ecrit, UV).a * (0.70 + 0.30 * smoothstep(0.25, 0.55, bruit(p * 46.0)));
	// L'éponge mouille ; en séchant, il reste un voile de poussière.
	float mouille = passe * (1.0 - sec) * (0.55 + 0.25 * bruit(p * vec2(1.2, 5.0)));
	float voile = passe * 0.05 * bruit(p * vec2(2.0, 0.6) + 4.0);
	vec3 c = mix(vec3(0.05, 0.075, 0.12), vec3(0.93, 0.94, 0.90), step(0.001, craie * (1.0 - passe)));
	float force = max(craie * (1.0 - passe), max(mouille, voile));
	c = mix(c, vec3(0.75, 0.80, 0.86), step(mouille, voile) * passe);
	float loin = length(VERTEX);
	float brume = 1.0 - exp(-max(loin - 4.0, 0.0) * penombre.w);
	c = mix(c, penombre.rgb, brume);
	if (!OUTPUT_IS_SRGB) {
		c = pow(c, vec3(1.9));
	}
	ALBEDO = c;
	ALPHA = force;
}
