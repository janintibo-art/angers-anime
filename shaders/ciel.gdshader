shader_type sky;

// Le ciel d'un film d'animation : des cumulus en boules, assis à l'horizon, et de longs voiles étirés tout en haut.

uniform vec3 haut : source_color = vec3(0.20, 0.47, 0.92);
uniform vec3 horizon : source_color = vec3(0.70, 0.86, 0.98);
uniform vec3 bas : source_color = vec3(0.78, 0.84, 0.90);
uniform vec3 nuage_clair : source_color = vec3(1.0, 1.0, 1.0);
uniform vec3 nuage_ombre : source_color = vec3(0.74, 0.80, 0.94);
uniform float couverture : hint_range(0.0, 1.0) = 0.48;
uniform float etoiles : hint_range(0.0, 1.0) = 0.0;
uniform sampler2D nuages : filter_linear, repeat_enable;
uniform vec3 couleur_astre : source_color = vec3(1.0, 0.95, 0.85);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float bruit(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}

void sky() {
	vec3 d = EYEDIR;
	float h = d.y;
	vec3 c = h > 0.0 ? mix(horizon, haut, pow(clamp(h, 0.0, 1.0), 0.55)) : mix(horizon, bas, clamp(-h * 4.0, 0.0, 1.0));
	if (etoiles > 0.0 && h > 0.0) {
		vec2 grille = d.xz / (h + 0.35) * 90.0;
		float e = step(0.992, hash(floor(grille))) * step(length(fract(grille) - 0.5), 0.22);
		c += vec3(0.9, 0.95, 1.0) * e * etoiles * (0.5 + 0.5 * hash(floor(grille) + 3.0));
	}
	float soleil = dot(d, -LIGHT0_DIRECTION);
	c += couleur_astre * smoothstep(0.9985, 0.9992, soleil) * 0.8;
	c += couleur_astre * pow(max(soleil, 0.0), 24.0) * 0.18;
	if (h > 0.12) {
		// Les voiles d'altitude : du vent dessiné d'un coup de pinceau sec.
		vec2 uv = d.xz / (h + 0.22);
		uv = vec2(uv.x * 0.83 + uv.y * 0.56, uv.y * 0.83 - uv.x * 0.56) + vec2(TIME * 0.0016, 0.0);
		float onde = bruit(uv * vec2(0.8, 1.6)) * 1.3;
		float n = 0.55 * bruit(vec2(uv.x * 0.9, uv.y * 3.6 + onde)) + 0.30 * bruit(vec2(uv.x * 2.4, uv.y * 11.0 + onde * 2.0)) + 0.15 * bruit(vec2(uv.x * 6.0, uv.y * 30.0));
		float voile = smoothstep(1.02 - couverture, 1.22 - couverture, n) * smoothstep(0.12, 0.40, h);
		c = mix(c, mix(nuage_ombre, nuage_clair, 0.75), voile * 0.62);
	}
	float monte = h / max(length(d.xz), 0.05);
	if (monte > -0.02 && monte < 0.86) {
		// Le tour d'horizon peint par outils/ciel/peindre_nuages.py : la distance au bord donne un trait net à toutes
		// les tailles d'écran, l'orientation de chaque boule son côté clair, du côté du soleil.
		float azimut = atan(d.x, d.z);
		vec2 uv = vec2(azimut / 6.2831853 + 0.5 + TIME * 0.00012, (0.86 - monte) / 0.88);
		vec4 peint = textureLod(nuages, uv, 0.0);
		vec2 taille = vec2(textureSize(nuages, 0));
		// Combien de points de l'image tiennent dans un point de l'écran : le bord s'adoucit d'autant.
		float grain = max(fwidth(monte) / 0.88 * taille.y, 0.35);
		float masque = smoothstep(-0.5 * grain, 0.5 * grain, (peint.r - 0.5) * 16.0 - 0.4);
		if (masque > 0.0) {
			vec2 boule = (peint.bg * 2.0 - 1.0) * 1.3;
			vec3 vers = -LIGHT0_DIRECTION;
			float cote = sin(atan(vers.x, vers.z) - azimut);
			float lumiere = dot(boule, normalize(vec2(cote * 0.75, 0.9)));
			// Trois tons, comme sur un celluloïd : le dessous, le flanc, le côté du soleil.
			float ton = smoothstep(-0.26, -0.16, lumiere) * 0.5 + smoothstep(0.10, 0.20, lumiere) * 0.5;
			vec3 nuage = mix(nuage_ombre, nuage_clair, ton);
			c = mix(c, mix(nuage, horizon, peint.a * 0.55), masque);
		}
	}
	COLOR = c;
}
