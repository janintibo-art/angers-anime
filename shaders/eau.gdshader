shader_type spatial;
render_mode cull_back, specular_disabled;

uniform vec3 couleur_eau : source_color = vec3(0.30, 0.62, 0.86);
uniform vec3 couleur_reflet : source_color = vec3(0.86, 0.95, 1.0);
uniform vec3 couleur_ombre : source_color = vec3(0.66, 0.68, 0.90);
uniform float vitesse = 0.35;
global uniform float nuit;   // 0 le jour, 1 la nuit : la Loire s'éteint avec le reste

varying vec3 pos_monde;

void vertex() {
	pos_monde = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float vague(vec2 p, float t) {
	return sin(p.x * 0.21 + t) * sin(p.y * 0.17 - t * 0.8) + 0.5 * sin((p.x + p.y) * 0.43 + t * 1.7);
}

void fragment() {
	float t = TIME * vitesse;
	float v = vague(pos_monde.xz, t);
	float trait = smoothstep(0.86, 0.92, v) * (1.0 - smoothstep(0.98, 1.06, v));
	float frais = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	vec3 fond = couleur_eau * mix(vec3(1.0), vec3(0.62, 0.52, 0.42), nuit);
	vec3 reflet = couleur_reflet * mix(vec3(1.0), vec3(0.42, 0.46, 0.55), nuit);
	ALBEDO = mix(fond, reflet, clamp(trait * 0.85 + frais * 0.35, 0.0, 1.0));
}

void light() {
	float eclaire = smoothstep(0.35, 0.65, ATTENUATION);
	DIFFUSE_LIGHT += mix(couleur_ombre, vec3(1.0), eclaire) * LIGHT_COLOR / PI;
}
