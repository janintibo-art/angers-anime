shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled;

// Le verre des vitrines, vu de dehors : un voile à peine bleuté, plus dense en biais, et deux traits de lumière.

varying vec3 p;
varying vec3 n;

void vertex() {
	p = VERTEX;
	n = NORMAL;
}

void fragment() {
	float biais = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	vec2 q = abs(n.x) > 0.5 ? p.zy : (abs(n.z) > 0.5 ? p.xy : p.xz);
	float r = fract((q.x + q.y * 0.9) * 0.62);
	float trait = smoothstep(0.30, 0.31, r) * (1.0 - smoothstep(0.40, 0.41, r)) + smoothstep(0.45, 0.46, r) * (1.0 - smoothstep(0.48, 0.49, r));
	ALBEDO = vec3(0.90, 0.96, 1.0);
	ALPHA = 0.05 + 0.30 * biais + 0.10 * trait;
}
