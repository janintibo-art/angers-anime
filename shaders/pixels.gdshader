shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

// Le contrat de Clovis tombe en pixels : chaque carré se détache à son tour, s'envole et rapetisse.
// INSTANCE_CUSTOM : sa place dans la file (0 à 1), puis sa direction.

uniform float chute = 0.0;

void vertex() {
	float t = clamp(chute * 2.0 - INSTANCE_CUSTOM.x, 0.0, 1.0);
	vec3 vers = INSTANCE_CUSTOM.yzw * 2.0 - 1.0;
	VERTEX *= 1.0 - t * t;
	VERTEX += vec3(vers.x * 0.55 * t, 0.42 * t - 1.05 * t * t + vers.y * 0.25 * t, vers.z * 0.45 * t);
}

void fragment() {
	vec3 c = COLOR.rgb;
	if (!OUTPUT_IS_SRGB) {
		c = pow(c, vec3(1.9));
	}
	ALBEDO = c;
}
