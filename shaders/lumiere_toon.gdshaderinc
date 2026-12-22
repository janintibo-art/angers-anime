// Éclairage en aplats de toon.gdshader, pour les petits shaders de la gare.

uniform vec3 couleur_ombre : source_color = vec3(0.66, 0.68, 0.90);

float hasard(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float bruit_doux(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hasard(i), hasard(i + vec2(1.0, 0.0)), f.x),
			mix(hasard(i + vec2(0.0, 1.0)), hasard(i + vec2(1.0, 1.0)), f.x), f.y);
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	if (LIGHT_IS_DIRECTIONAL) {
		float eclaire = smoothstep(0.0, 0.04, ndl) * smoothstep(0.35, 0.65, ATTENUATION);
		DIFFUSE_LIGHT += mix(couleur_ombre, vec3(1.0), eclaire) * LIGHT_COLOR / PI;
	}
}
