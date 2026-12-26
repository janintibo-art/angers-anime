shader_type canvas_item;

// La tapisserie des souvenirs du roi (scripts/broderie.gd) : une bande de lin qui se déroule, qui ondule un peu, et une scène qui s'y
// brode de gauche à droite. TEXTURE : la scène ; `lin` : la même toile, nue ; `suivante` : la scène d'après, quand la bande défile.

uniform sampler2D lin : filter_linear_mipmap, repeat_disable;
uniform sampler2D suivante : filter_linear_mipmap, repeat_disable;
// La part brodée, et la part déroulée, de 0 à 1.
uniform float tisse = 1.0;
uniform float deroule = 1.0;
// De combien la bande a défilé vers la gauche : 0, la scène ; 1, la suivante.
uniform float glisse = 0.0;
// L'air qui la fait bouger ; zéro : à plat (« effets réduits », et dans le livre).
uniform float ondule = 1.0;
// Ce qu'on garde de vide autour de la toile, pour son ombre, ses franges et ses vagues.
uniform vec2 marge = vec2(0.03, 0.075);
uniform float opacite = 1.0;
// Le rapport de la largeur à la hauteur.
uniform float forme = 2.667;

float hasard(float n) {
	return fract(sin(n * 127.1) * 43758.5453);
}

float vague(float x) {
	return ondule * (sin(x * 7.3 - TIME * 0.75) * 0.011 + sin(x * 16.0 + TIME * 0.5) * 0.004);
}

void fragment() {
	vec2 q = (UV - marge) / (1.0 - 2.0 * marge);
	float pli = ondule * (cos(q.x * 7.3 - TIME * 0.75) * 0.055 + cos(q.x * 16.0 + TIME * 0.5) * 0.030);
	vec2 p = vec2(q.x, q.y - vague(q.x));
	// Le rouleau : ce qui n'est pas encore déroulé, à droite.
	float r = 0.030 * step(0.001, 1.0 - deroule);
	float fin = min(deroule, 1.0);
	vec4 c = vec4(0.0);
	// Le bord de gauche et celui de droite s'effilochent : un fil sur deux dépasse.
	float fil = floor(p.y * 74.0);
	float frange = 0.010 * hasard(fil) + 0.003;
	bool dans_les_fils = fract(p.y * 74.0) > 0.42;
	bool haut = p.y >= 0.0 && p.y <= 1.0;
	bool toile = haut && p.x >= 0.0 && p.x <= fin;
	bool effile = haut && dans_les_fils && ((p.x < 0.0 && p.x > -frange) || (deroule >= 1.0 && p.x > 1.0 && p.x < 1.0 + frange));
	if (toile) {
		float x = p.x + glisse;
		vec3 nu = texture(lin, p).rgb;
		vec3 scene = x <= 1.0 ? texture(TEXTURE, vec2(x, p.y)).rgb : texture(suivante, vec2(x - 1.0, p.y)).rgb;
		// Le front de l'ouvrage n'est pas droit : chaque rang de laine s'arrête où il peut.
		float dent = (hasard(floor(p.y * 58.0)) - 0.5) * 0.034 + sin(p.y * 11.0 + tisse * 60.0) * 0.007;
		float front = tisse * 1.05 - 0.025;
		float fait = step(p.x + dent, front);
		// Au bord, on devine le trait de craie de ce qui va suivre.
		vec3 craie = mix(nu, nu * (0.55 + 0.45 * dot(scene, vec3(0.33))), 0.55 * (1.0 - smoothstep(0.0, 0.16, p.x - front)));
		c.rgb = mix(craie, scene, fait);
		// Le point qu'on vient de faire luit un instant.
		c.rgb += vec3(0.16, 0.12, 0.04) * fait * (1.0 - smoothstep(0.0, 0.045, front - p.x)) * step(tisse, 0.999);
		c.rgb *= 1.0 + pli;
		// Un ourlet, en haut et en bas.
		float ourlet = min(p.y, 1.0 - p.y);
		c.rgb *= 0.80 + 0.20 * smoothstep(0.0, 0.016, ourlet);
		c.a = 1.0;
	} else if (effile) {
		c = vec4(texture(lin, vec2(clamp(p.x, 0.01, 0.99), p.y)).rgb * 0.92, 1.0);
	}
	// Le rouleau de lin, vu de côté.
	if (r > 0.0 && p.x > fin - 0.002 && p.x < fin + r) {
		float t = (p.x - fin) / r;
		float dehors = 0.016;
		if (q.y > -dehors && q.y < 1.0 + dehors) {
			float rond = sin(3.14159 * clamp(t, 0.0, 1.0));
			c = vec4(texture(lin, vec2(0.5 + t * 0.03, clamp(q.y, 0.0, 1.0))).rgb * (0.42 + 0.62 * rond), 1.0);
		}
	}
	// L'ombre qu'elle fait sur la ville.
	if (c.a < 0.5) {
		vec2 s = UV - vec2(0.004, 0.028);
		vec2 o = (s - marge) / (1.0 - 2.0 * marge);
		vec2 b = max(max(-o, o - vec2(fin + r, 1.0)), vec2(0.0)) * vec2(forme, 1.0);
		c = vec4(0.05, 0.02, 0.08, 0.42 * (1.0 - smoothstep(0.0, 0.085, length(b))) * step(0.004, deroule));
	}
	COLOR = vec4(c.rgb, c.a * opacite);
}
