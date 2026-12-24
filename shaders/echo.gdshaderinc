// L'Écho : un visage à la craie sur la paroi de la grande chambre, haut comme une maison. Il est tracé sur la pierre telle
// qu'elle est, avec ses bosses ; scripts/visage_echo.gd lui ouvre la bouche, lui ferme les yeux et lui fronce les sourcils.
uniform vec4 echo_ou = vec4(0.0);                  // le milieu du visage, et sa demi-largeur (0 : pas de visage ici)
uniform vec4 echo_axe = vec4(1.0, 0.0, 0.0, 0.0);  // vers la droite de qui le regarde ; w : de combien il est là
uniform vec4 echo_mine = vec4(0.0);                // la bouche ouverte, les yeux fermés, les sourcils, le sourire

float craie_segment(vec2 p, vec2 a, vec2 b) {
	vec2 q = b - a;
	return length(p - a - q * clamp(dot(p - a, q) / dot(q, q), 0.0, 1.0));
}

// À peu près la distance au bord d'une ellipse : assez juste pour un trait.
float craie_ellipse(vec2 p, vec2 r) {
	float k = length(p / r);
	return (k - 1.0) * k / max(length(p / (r * r)), 0.001);
}

float visage_de_l_echo(vec2 p, float grain) {
	float ouvre = echo_mine.x;
	float ferme = echo_mine.y;
	float leve = echo_mine.z;
	float rit = echo_mine.w;
	float d = 10.0;
	vec2 m = vec2(abs(p.x), p.y);
	float cote = sign(p.x);
	// Les yeux, qui clignent, et leurs prunelles pleines.
	vec2 oeil = m - vec2(0.37, 0.20);
	float h = mix(0.21, 0.012, ferme);
	d = min(d, abs(craie_ellipse(oeil, vec2(0.185, h))));
	float plein = 1.0 - smoothstep(0.060, 0.085, length((p - vec2(cote * 0.37 + 0.03 * sin(TIME * 0.7), 0.17)) * vec2(1.0, 1.0 + 6.0 * ferme)));
	d = min(d, craie_segment(m, vec2(0.52, 0.02 + 0.05 * rit), vec2(0.27, -0.045 + 0.05 * rit)) + 0.006);
	// Les sourcils : bas au milieu quand il se fâche, hauts quand il s'étonne.
	d = min(d, craie_segment(m, vec2(0.17, 0.53 + 0.13 * leve), vec2(0.40, 0.60 + 0.05 * leve)));
	d = min(d, craie_segment(m, vec2(0.40, 0.60 + 0.05 * leve), vec2(0.62, 0.50 - 0.02 * leve)));
	// Le nez, d'un seul geste.
	d = min(d, craie_segment(p, vec2(0.015, 0.10), vec2(0.085, -0.145)));
	d = min(d, craie_segment(p, vec2(0.085, -0.145), vec2(-0.045, -0.165)));
	// La bouche s'ouvre vers le bas ; fermée, c'est une ligne qui sourit ou non.
	vec2 b = p - vec2(0.0, -0.44 - 0.10 * ouvre + rit * (1.6 * p.x * p.x - 0.10));
	d = min(d, abs(craie_ellipse(b, vec2(0.36 - 0.10 * ouvre, 0.014 + 0.25 * ouvre))));
	d = min(d, craie_segment(m, vec2(0.41 - 0.10 * ouvre, -0.40 + 0.12 * rit), vec2(0.45 - 0.10 * ouvre, -0.47 + 0.14 * rit)));
	// Le tour du visage, en trois traits qui ne se rejoignent pas.
	float a = atan(p.y + 0.02, p.x);
	float r = length((p + vec2(0.0, 0.02)) * vec2(1.02, 0.93)) + 0.018 * sin(a * 5.0 + 1.0);
	float trou = smoothstep(0.02, 0.10, abs(fract(a / 6.2832 * 3.0 + 0.18) - 0.5) - 0.02);
	d = min(d, abs(r - 0.93) + (1.0 - trou) * 0.4);
	// Des hachures sur les joues.
	vec2 j = m - vec2(0.66, -0.16);
	if (max(abs(j.x), abs(j.y)) < 0.13) {
		d = min(d, abs(fract((j.x + j.y * 0.8) / 0.062) - 0.5) * 0.062 + 0.010 + 0.25 * max(abs(j.y) - 0.07, 0.0));
	}
	float trace = max(1.0 - smoothstep(0.012, 0.034, d), plein * 0.95);
	return trace * smoothstep(0.10, 0.55, grain + 0.42) * echo_axe.w;
}
