shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, depth_draw_never, shadows_disabled;

// Ce que fait un roi en arrivant dans un lac : une couronne d'eau, déchirée en haut (scripts/lac.gd la fait monter et retomber).
uniform float age = 0.0;
uniform float graine = 0.0;

float h1(float n) {
	return fract(sin(n * 91.3 + graine) * 43758.5453);
}

void fragment() {
	float a = UV.x * 18.0;
	float k = floor(a);
	float doux = smoothstep(0.0, 1.0, fract(a));
	float bord = mix(h1(mod(k, 18.0)), h1(mod(k + 1.0, 18.0)), doux);
	float haut = 1.0 - UV.y;
	float plein = step(haut, 0.45 + 0.55 * bord);
	float raie = step(0.55, fract(a * 1.5 + 0.35 * sin(haut * 9.0 + graine)));
	vec3 c = mix(vec3(0.40, 0.78, 0.80), vec3(0.94, 1.0, 0.98), max(raie * 0.7, smoothstep(0.45, 0.9, haut)));
	if (!OUTPUT_IS_SRGB) {
		c = pow(c, vec3(1.9));
	}
	ALBEDO = c;
	ALPHA = plein * (0.92 - 0.75 * smoothstep(0.55, 1.0, age)) * smoothstep(0.0, 0.10, haut + 0.05);
}
