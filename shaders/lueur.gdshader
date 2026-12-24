shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

// Une lampe dans l'air humide : un rond de lumière, toujours tourné vers l'œil, qui ne rapetisse pas tout à fait avec la distance.
void vertex() {
	vec3 centre = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float loin = distance(centre, CAMERA_POSITION_WORLD);
	float taille = length(MODEL_MATRIX[0].xyz) * (0.55 + 0.45 * clamp(loin / 30.0, 0.0, 2.2));
	vec3 vers = normalize(CAMERA_POSITION_WORLD - centre);
	vec3 droite = normalize(cross(vec3(0.0, 1.0, 0.0), vers) + vec3(0.0001, 0.0, 0.0));
	vec3 haut = cross(vers, droite);
	vec3 p = centre + (droite * VERTEX.x + haut * VERTEX.y) * taille + vers * 0.15;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float a = max(1.0 - d, 0.0);
	float coeur = smoothstep(0.16, 0.04, d);
	ALBEDO = vec3(1.0, 0.70, 0.34) * (OUTPUT_IS_SRGB ? 1.0 : 0.6);
	ALPHA = a * a * a * 0.42 + coeur * 0.55;
}
