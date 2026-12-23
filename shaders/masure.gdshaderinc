// Une maison abandonnée (scripts/masures.gd) : l'enduit tombe par plaques, les carreaux sont cassés sur des pièces
// noires, la mousse et les coulures ont gagné. masures.gd compte ses fenêtres de la même façon, et y cloue de vraies
// planches.

// Les fenêtres où l'on vit de nouveau : un bit par fenêtre du mur d'entrée, six par étage, de gauche à droite.
uniform int eveil = 0;
// Au rez-de-chaussée du même mur, les travées laissées nues : la porte, une vitrine, un garage y sont en relief.
uniform int nus = 0;
// Le squat est tenu : la crasse recule (0 à 1).
uniform float entretien : hint_range(0.0, 1.0) = 0.0;

const float TRAVEE = 2.9;
const float DEMI_FENETRE = 0.51;
const float APPUI = 0.92;

// La place d'un point entre l'enduit (négatif) et la plaque tombée (positif).
float plaque_tombee(vec2 p, float g) {
	return bruit(p * 0.62 + g * 3.1) * 0.62 + bruit(p * 2.3 + g) * 0.38 + 0.13 * (1.0 - smoothstep(0.0, 2.4, p.y)) - mix(0.655, 0.76, entretien);
}

// Le mur, tel que vingt hivers l'ont laissé. `nu` : ce qu'il y a sous l'enduit.
vec3 salir(vec3 c, vec3 nu, vec2 p, float haut, float g, float w) {
	float usure = 1.0 - 0.8 * entretien;
	vec3 res = c * mix(vec3(1.0), vec3(0.88, 0.87, 0.84), usure);
	// De grandes auréoles d'humidité, en deux aplats, et des coulures sous le toit.
	float tache = bruit(p * vec2(0.33, 0.24) + g * 1.7);
	res *= 1.0 - usure * (0.10 * smoothstep(0.44, 0.47, tache) + 0.11 * smoothstep(0.62, 0.65, tache));
	float coule = bruit(vec2(p.x * 1.9 + g, p.y * 0.12)) + 0.22 * (p.y - haut + 1.6);
	res *= 1.0 - 0.20 * usure * smoothstep(0.55, 0.60, coule) * step(p.y, haut);
	// Des fissures : là où deux bruits se croisent, un trait fin et cassé.
	float fil = abs(bruit(p * vec2(1.1, 0.75) + g * 7.0) + 0.10 * bruit(p * 9.0) - 0.55);
	float ou = smoothstep(0.52, 0.60, bruit(p * 0.4 + g * 5.0));
	res *= 1.0 - 0.50 * usure * ou * (1.0 - smoothstep(0.006, 0.010 + w * 0.9, fil));
	// Une plaque tombée montre la pierre ; l'épaisseur de l'enduit fait une ombre en haut, une arête claire en bas.
	float ici = plaque_tombee(p, g);
	float net = 0.010 + w * 0.5;
	float dessus = plaque_tombee(p + vec2(0.0, 0.09), g);
	vec3 pierre = nu * mix(1.0, 0.62, 1.0 - smoothstep(-net, net, dessus));
	res = mix(res, res * 0.66, smoothstep(-0.026 - net, -0.020, ici));
	res = mix(res, pierre, smoothstep(-net, net, ici));
	// La mousse, au pied.
	float pied = smoothstep(0.95, 0.80, p.y + (bruit(p * vec2(1.7, 1.1) + g) - 0.5) * 1.5);
	return mix(res, res * vec3(0.60, 0.74, 0.48), pied * 0.75 * usure);
}

// Un carreau : `q` de -1 à 1, `k` son hasard. Rend sa couleur, et dans alpha ce qui reste de verre.
vec4 carreau(vec2 q, float k, float w) {
	vec3 sale = TON(vec3(0.36, 0.45, 0.50)) * (0.86 + 0.24 * step(0.5, fract((q.x * 0.7 + q.y) * 0.8 + k)));
	if (k > 0.72) {
		return vec4(sale, 1.0);                  // encore entier, gris de poussière
	}
	if (k < 0.24) {
		// Tombé : il ne reste que des éclats dans les coins du bas.
		float dent = abs(fract(q.x * 1.9 + k * 7.0) - 0.5) * 0.9;
		return vec4(sale * 1.35, step(q.y + 1.0, dent * step(0.62, abs(q.x) + 0.35 * k)));
	}
	// Cassé en étoile : le trou, puis des fêlures qui filent vers le bord.
	vec2 d = q - vec2(k - 0.5, 0.5 - k) * 0.7;
	float tour = atan(d.y, d.x) / 6.2832 * 7.0 + 7.0 + k * 5.0;
	float a = hash1(mod(floor(tour), 7.0) + k * 31.0);
	float b = hash1(mod(floor(tour) + 1.0, 7.0) + k * 31.0);
	float r = length(d);
	float bord = 0.30 + 0.62 * mix(a, b, fract(tour));
	float felure = step(abs(fract(tour + 0.5) - 0.5) * r, 0.020 + w) * step(r, bord + 0.75);
	return vec4(mix(sale, vec3(0.86, 0.94, 0.97), max(felure, step(abs(r - bord), 0.045))), step(bord, r));
}

vec3 masure(vec2 p, float longueur, float haut, float h_etage, int famille, float g, int cote, bool entree, vec3 c, vec2 px, vec2 fuite, float creux, inout float lum) {
	float w = max(px.x, px.y);
	vec2 br = vec2(p.x / 0.25, p.y / 0.075);
	br.x += 0.5 * mod(floor(br.y), 2.0);
	vec2 wb = px / vec2(0.25, 0.075);
	vec3 brique = mix(TON(vec3(0.70, 0.42, 0.34)) * (0.90 + 0.18 * hash2(floor(br))), vec3(0.80, 0.75, 0.68), 0.7 * clamp(traits(br.y, 0.16, wb.y) + traits(br.x, 0.05, wb.x), 0.0, 1.0));
	vec3 nu = famille == 5 || famille == 2 ? brique : moellon(p, g, px);
	vec3 fond = famille == 6 ? nu : (famille == 2 ? brique : c);
	vec3 pierre = famille == 2 || famille == 6 ? vec3(0.80, 0.76, 0.68) : min(c * 1.05, vec3(0.95));
	float travees = max(floor(longueur / TRAVEE + 0.5), 1.0);
	float cellule = longueur / travees;
	float idx = floor(p.x / cellule);
	float etage = floor(p.y / h_etage);
	vec2 q = vec2(p.x - (idx + 0.5) * cellule, p.y - etage * h_etage);
	float haut_f = min(h_etage - 0.50, 2.32);
	float trottoir = mix(sol_mur.x, sol_mur.y, (idx + 0.5) / travees);
	int rang_mur = int(travees - 1.0 - idx);      // de gauche à droite, vu de la rue
	bool nue = entree && etage < 1.0 && ((nus >> rang_mur) & 1) == 1;
	bool percee = cote != 1 && longueur > 2.4 && etage >= 0.0 && !nue && etage * h_etage + APPUI > trottoir + 0.45 && etage * h_etage + haut_f < haut - 0.30;

	vec3 res = salir(fond, nu, p, haut, g, w);
	// Le soubassement, les bandeaux d'étage et la corniche.
	if (p.y < 0.55 && famille != 6) {
		res *= p.y > 0.49 ? 1.04 : 0.84;
	} else if (haut - p.y < 0.34) {
		res = haut - p.y < 0.28 ? mix(res, pierre * 0.86, 0.6) : res * 0.72;
	} else if (etage >= 1.0 && q.y < 0.12 && famille != 6) {
		res *= q.y > 0.10 ? 1.08 : (q.y < 0.02 ? 0.80 : 0.97);
	}
	if (percee) {
		bool vecue = entree && ((eveil >> (rang_mur + 6 * int(etage))) & 1) == 1;
		vec2 a = vec2(-DEMI_FENETRE, APPUI);
		vec2 b = vec2(DEMI_FENETRE, haut_f);
		float k = hash1(g * 0.37 + idx * 3.7 + etage * 11.3);
		// Les coulures sous l'appui.
		if (abs(q.x) < DEMI_FENETRE + 0.10 && q.y < APPUI) {
			float trace = bruit(vec2(q.x * 7.0 + k * 40.0, q.y * 0.35)) - 0.40 * (APPUI - q.y);
			res *= 1.0 - 0.26 * (1.0 - 0.8 * entretien) * smoothstep(0.38, 0.44, trace);
		}
		if (dans_boite(q, a - vec2(0.13, 0.0), b + vec2(0.13, 0.15))) {
			res = pierre * (0.84 + 0.10 * entretien) * (0.94 + 0.10 * bruit(p * 5.0));
			res *= 1.0 - 0.20 * step(0.60, bruit(p * vec2(6.0, 1.2) + 9.0)) * (1.0 - entretien);
		} else if (dans_boite(q, a - vec2(0.20, 0.10), vec2(b.x + 0.20, a.y))) {
			res = pierre * (q.y > APPUI - 0.02 ? 1.05 : 0.90);
		} else if (dans_boite(q, a - vec2(0.18, 0.17), vec2(b.x + 0.22, a.y - 0.10))) {
			res *= 0.72;
		}
		if (dans_boite(q, a, b)) {
			int joue;
			vec2 v = creuser(q, a, b, fuite, 0.24 * creux, joue);
			vec2 t = (v - a) / (b - a);
			// La pièce : vide et noire, ou de nouveau habitée.
			vec3 dedans = TON(vec3(0.085, 0.095, 0.17)) * (0.7 + 0.7 * t.y);
			if (creux > 0.0) {
				dedans = mix(dedans, piece(vec2(v.x + 1.45, v.y), vec2(TRAVEE, h_etage), 3.4, fuite, k * 3.0 + g, vecue) * (vecue ? mix(0.55, 1.0, nuit) : 0.13), 0.65 * creux);
			}
			vec2 m = vec2(abs(t.x - 0.5) * 2.0, t.y < 0.62 ? t.y / 0.62 : (t.y - 0.62) / 0.38);
			vec2 wt = px / (b - a);
			// La croisée : un montant, une traverse ; le bois est écaillé.
			float bois = max(1.0 - smoothstep(0.055, 0.055 + wt.x * 2.0, m.x), 1.0 - smoothstep(0.022, 0.022 + wt.y, abs(t.y - 0.62)));
			bois = max(bois, 1.0 - boite(t, vec2(0.065, 0.035), vec2(0.935, 0.965), wt));
			vec3 peint = vecue ? vec3(0.95, 0.94, 0.92) : TON(vec3(0.62, 0.60, 0.56)) * (0.80 + 0.35 * step(0.45, bruit(v * vec2(23.0, 5.0) + g)));
			vec2 rang = vec2(step(0.5, t.x), step(0.62, t.y));
			if (vecue) {
				vec3 verre = mix(vitre(t, k), dedans, 0.55);
				if (abs(t.x - 0.5) > 0.47 - 0.30 * t.y) {
					verre = mix(verre, mix(vec3(0.94, 0.72, 0.52), vec3(0.86, 0.50, 0.44), step(0.5, k)) * (0.88 + 0.14 * abs(sin(t.x * 60.0))), 0.92);
				}
				res = mix(mix(verre, LAMPE * (0.85 + 0.2 * k), nuit * 0.72), peint, bois);
				lum = (1.0 - bois) * 0.9;
			} else {
				vec4 verre = carreau(vec2(m.x * 2.0 - 1.0, m.y * 2.0 - 1.0), hash1(k * 17.0 + rang.x * 3.0 + rang.y * 7.0), w * 2.0);
				res = mix(mix(dedans, verre.rgb * mix(0.80, 0.30, nuit), verre.a * 0.80), peint, bois);
			}
			res *= mix(0.62, 1.0, smoothstep(0.0, 0.13, b.y - v.y));
			if (joue != 0) {
				res = embrasure(pierre * 0.86, joue, fuite.x);
				lum = 0.0;
			}
		}
	}
	return res * mix(0.88, 1.03, smoothstep(0.0, 8.0, p.y - trottoir));
}
