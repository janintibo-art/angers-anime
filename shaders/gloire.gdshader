shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

// La lumière derrière la Brodeuse : une gloire d'or et de bleu, seize rayons qui tournent lentement. Rien n'y clignote.

uniform float force : hint_range(0.0, 1.0) = 1.0;

void fragment() {
	vec2 q = (UV - vec2(0.5, 0.47)) * 2.0;
	float r = length(q * vec2(1.0, 0.92));
	float a = atan(q.y, q.x);
	float rai = 0.5 + 0.5 * sin(a * 16.0 + TIME * 0.12);
	float voile = smoothstep(1.0, 0.25, r);
	vec3 c = mix(vec3(0.30, 0.36, 0.95), vec3(1.0, 0.74, 0.30), smoothstep(0.95, 0.35, r)) * voile * voile * (0.30 + 0.24 * rai * smoothstep(0.30, 0.75, r));
	c *= force;
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(1.9));
}
