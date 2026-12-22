shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

// Une flamme de bougie dessinée : le cœur presque blanc, l'or, le bord orangé. Elle ondule à peine, sans clignoter.

varying flat float graine;

void vertex() {
	graine = COLOR.r;
	// Tournée vers l'œil, mais toujours debout.
	vec3 centre = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 vers = CAMERA_POSITION_WORLD - centre;
	vec2 plat = normalize(vers.xz + vec2(0.0001, 0.0));
	float taille = length(MODEL_MATRIX[1].xyz);
	vec3 p = centre + (vec3(plat.y, 0.0, -plat.x) * VERTEX.x + vec3(0.0, VERTEX.y, 0.0)) * taille;
	POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(p, 1.0));
}

void fragment() {
	vec2 p = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y);
	float t = TIME * 1.7 + graine * 40.0;
	p.x += (sin(t) * 0.10 + sin(t * 2.3 + 1.0) * 0.05) * p.y * p.y;
	float h = p.y / (0.90 + 0.04 * sin(t * 1.3));
	float large = 0.40 * sqrt(clamp(h, 0.0, 1.0)) * (1.0 - h) * 2.2 + 0.02;
	float d = abs(p.x) / max(large, 0.001);
	float dans = (1.0 - smoothstep(0.86, 1.0, d)) * step(0.0, h) * step(h, 1.0);
	vec3 c = mix(vec3(1.0, 0.98, 0.86), vec3(1.0, 0.80, 0.30), smoothstep(0.25, 0.60, d + h * 0.35));
	c = mix(c, vec3(0.98, 0.52, 0.16), smoothstep(0.62, 0.95, d + h * 0.25));
	c = mix(c, vec3(0.42, 0.54, 0.92), (1.0 - smoothstep(0.0, 0.14, h)) * 0.55);
	// La lueur autour de la mèche.
	float halo = max(0.0, 1.0 - length(vec2(p.x, (p.y - 0.40) * 1.1)) * 1.12);
	float a = max(dans, halo * halo * 0.34);
	ALBEDO = mix(vec3(1.0, 0.72, 0.34), c, dans);
	if (!OUTPUT_IS_SRGB) {
		ALBEDO = pow(ALBEDO, vec3(1.9));
	}
	ALPHA = a;
}
