shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

// Un vitrail dessiné (outils/vitraux/vitraux.py, posé par scripts/verrieres.gd). Le jour, c'est le ciel qui l'allume, avec les
// nuages qui passent derrière ; la nuit, il ne reste que du plomb et du noir. `eveil` l'allume de lui-même : la quête 6.

global uniform float nuit;
uniform sampler2D image : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float eveil : hint_range(0.0, 1.0) = 0.0;
uniform float eteint : hint_range(0.0, 1.0) = 0.0;          // 1 : même en plein jour, plus rien ne passe
uniform vec3 teinte = vec3(1.0);
// La rose du nord s'allume pétale par pétale, depuis le haut, dans le sens des aiguilles ; moins que rien : toute la fenêtre à la fois.
uniform float petales = -1.0;
uniform float cachee : hint_range(0.0, 1.0) = 0.0;          // 1 : le seizième pétale est encore vide

varying vec3 ici;

float h2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float bruit2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	ici = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 c = texture(image, UV).rgb;
	if (cachee > 0.0) {
		float la = smoothstep(0.0475, 0.0445, distance(UV, vec2(0.3802, 0.2108)));
		float dore = smoothstep(0.02, -0.06, c.b - c.r) * smoothstep(0.10, 0.30, max(c.r, c.g));
		c = mix(c, vec3(0.105, 0.314, 0.352), la * dore * cachee);
	}
	float allume = eveil;
	if (petales >= 0.0) {
		vec2 q = UV - 0.5;
		float rang = floor(fract(atan(q.x, -q.y) / 6.28318 + 0.03125) * 16.0);
		float du_coeur = smoothstep(0.125, 0.115, length(q));
		float depuis = mix(petales - rang, (petales - 14.0) * 0.5, du_coeur);
		allume *= smoothstep(0.0, 0.9, depuis) * (1.0 + 0.75 * exp(-max(depuis, 0.0) * 1.4) * (1.0 - du_coeur));
	}
	float nuage = bruit2(vec2(ici.x + ici.z, ici.y) * 0.16 + TIME * vec2(0.05, 0.012));
	vec3 jour = c * (1.12 + 0.30 * nuage);
	vec3 noir = c * vec3(0.105, 0.115, 0.185);
	vec3 v = mix(jour, noir, max(smoothstep(0.2, 0.95, nuit), eteint));
	// Réveillé, le verre brille de lui-même et respire.
	float souffle = 0.88 + 0.12 * sin(TIME * 1.7 + ici.y * 0.5);
	v = mix(v, c * (1.55 * souffle) * teinte + c * c * 0.25, allume);
	v = pow(clamp(v, 0.0, 1.6), vec3(OUTPUT_IS_SRGB ? 0.864 : 1.9));
	ALBEDO = v;
}
