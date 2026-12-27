shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back, shadows_disabled;

// Clovis « en direct » (quête 6) : par-dessus lui, des lignes qui montent et une lueur sur les bords. Rien n'y clignote.

uniform float force : hint_range(0.0, 1.0) = 1.0;
varying vec3 ici;

void vertex() {
	ici = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float bord = pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 1.5);
	float ligne = 0.5 + 0.5 * sin(ici.y * 92.0 - TIME * 5.0);
	float bande = smoothstep(0.86, 1.0, sin(ici.y * 2.3 - TIME * 1.5));
	vec3 c = mix(vec3(0.20, 0.92, 0.95), vec3(1.0, 0.34, 0.82), 0.5 + 0.5 * sin(ici.y * 1.8 + TIME * 0.6));
	c *= (0.62 * bord + 0.17 * ligne + 0.22 * bande) * force;
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(1.9));
}
