// Ce qui fait vivre un véhicule vu de près : les vitres et ceux qui sont derrière, les roues qui tournent, les
// clignotants et les feux stop. Aucun triangle de plus : les passagers sont dessinés dans la profondeur de la vitre.
// UV.x : le morceau (1 vitre d'une rame ou d'un bus, 2 vitre d'une voiture, 3 roue, 4 feu), plus un dixième de sa
// hauteur utile (bas de la vitre, tête du conducteur, essieu) ; UV.y : sa place en longueur. Voir modeles.gd.

// Mètres parcourus ; clignotant (-1 à gauche, 1 à droite), ou -2 et 2 pour la première et la dernière voiture d'une rame ;
// frein ; et qui est à bord (0 : personne).
instance uniform vec4 conduite = vec4(0.0);

varying flat float organe;
varying flat vec2 repere;
varying vec3 place;
varying vec3 normale_ici;
varying flat vec3 oeil;

// Une tête et des épaules, vues à travers la vitre : x en travers du corps, y depuis le menton.
float quelqu_un(vec2 p, float w, out float tete) {
	tete = 1.0 - smoothstep(1.0 - w * 6.0, 1.0 + w * 6.0, length((p - vec2(0.0, 0.14)) / vec2(0.115, 0.145)));
	tete = max(tete, (1.0 - smoothstep(0.045 - w, 0.045 + w, abs(p.x))) * step(-0.09, p.y) * step(p.y, 0.10));      // le cou
	// Des épaules rondes, puis un corps droit jusqu'au plancher.
	vec2 b = abs(p - vec2(0.0, -1.18)) - vec2(0.105, 1.0);
	float corps = 1.0 - smoothstep(-w, w, length(max(b, 0.0)) + min(max(b.x, b.y), 0.0) - 0.105);
	return max(tete, corps);
}

// Un rang de voyageurs derrière la vitre, un tous les 82 cm, assis ou debout.
vec3 voyageurs(vec3 c, float z, float y, float bas, float w, float graine, float force) {
	float s = z / 0.82 + graine * 7.0;
	float k = floor(s);
	float h = hash1(k * 3.7 + graine * 31.0);
	if (h < 0.36) {
		return c;
	}
	float debout = step(0.80, h);
	vec2 p = vec2((fract(s) - 0.5) * 0.82 + 0.10 * (hash1(k * 9.1) - 0.5), y - bas - 0.20 - 0.24 * debout - 0.05 * hash1(k * 5.3));
	float tete;
	float ombre = quelqu_un(p, w, tete);
	float t = hash1(k * 7.7 + graine);
	vec3 habit = t < 0.3 ? vec3(0.52, 0.26, 0.30) : (t < 0.55 ? vec3(0.26, 0.38, 0.52) : (t < 0.8 ? vec3(0.32, 0.44, 0.38) : vec3(0.55, 0.46, 0.34)));
	vec3 tif = mix(vec3(0.20, 0.15, 0.18), vec3(0.62, 0.44, 0.26), step(0.55, hash1(k * 2.9 + graine)));
	// Ils sont de profil : le visage vers l'avant, les cheveux derrière. Quelques-uns voyagent à reculons.
	float vers = hash1(k * 4.3 + graine) < 0.25 ? -p.x : p.x;
	bool coiffe = p.y > 0.215 || p.y > 0.17 - 1.7 * vers - 0.05 * hash1(k * 6.1);
	vec3 lui = mix(habit, coiffe ? tif : vec3(0.80, 0.62, 0.52), tete);
	return mix(c, TON(mix(lui * 0.72, lui * vec3(0.72, 0.52, 0.46), nuit)), ombre * force);
}

// Une boule aplatie sur le chemin du regard : à quelle distance, ou -1.
float boule_vue(vec3 o, vec3 d, vec3 ou, vec3 r) {
	vec3 q = (o - ou) / r;
	vec3 e = d / r;
	float b = dot(q, e);
	float a = dot(e, e);
	float k = b * b - a * (dot(q, q) - 1.0);
	return k < 0.0 ? -1.0 : (-b - sqrt(k)) / a;
}

vec3 dans_la_voiture(vec3 c, vec3 p, vec3 d, float graine) {
	float loin = 9.0;
	vec3 vu = c;
	for (int i = 0; i < 3; i++) {
		// Le conducteur est toujours là ; les autres places, selon la voiture.
		float h = hash1(graine * 17.0 + float(i) * 3.1);
		if (i > 0 && h < 0.55) {
			continue;
		}
		vec3 ou = vec3(i == 0 ? -0.36 : (i == 1 ? 0.36 : 0.30 * sign(h - 0.78)), repere.x, repere.y + (i == 2 ? 0.88 : 0.0));
		float a = boule_vue(p, d, ou, vec3(0.105, 0.14, 0.12));
		float b = boule_vue(p, d, ou - vec3(0.0, 0.40, 0.0), vec3(0.23, 0.27, 0.16));
		if (a > 0.0 && a < loin) {
			loin = a;
			vec3 q = p + d * a - ou;
			vu = q.y > 0.045 || q.z > 0.05 ? mix(vec3(0.24, 0.18, 0.20), vec3(0.60, 0.44, 0.28), step(0.7, h)) : vec3(0.86, 0.68, 0.57);
		}
		if (b > 0.0 && b < loin) {
			loin = b;
			vu = h < 0.7 ? vec3(0.30, 0.42, 0.56) : vec3(0.60, 0.32, 0.32);
		}
	}
	// Les dossiers des sièges, juste derrière.
	float t = (repere.y + 0.24 - p.z) / d.z;
	if (t > 0.0 && t < loin) {
		vec3 q = p + d * t;
		if (abs(abs(q.x) - 0.36) < 0.21 && q.y < repere.x + 0.10) {
			vu = vec3(0.24, 0.25, 0.31);
		}
	}
	return loin < 9.0 ? TON(vu * mix(0.78, 0.30, nuit)) : vu;
}

vec3 peindre_vehicule(vec3 c, float recul, bool srgb, inout float eclat) {
	vec3 n = normalize(normale_ici);
	if (organe < 0.5) {
		// La tôle vernie renvoie la rue à grands traits : le ciel, les façades, la chaussée.
		vec3 vu = normalize(place - oeil);
		vec3 r = reflect(vu, n);
		float bord = max(fwidth(r.y) * 0.8, 0.004);
		vec3 rue = mix(vec3(0.30, 0.31, 0.38), vec3(0.62, 0.58, 0.54), smoothstep(-0.10 - bord, -0.10 + bord, r.y + 0.03 * sin(r.z * 7.0)));
		rue = mix(rue, vec3(0.80, 0.91, 1.0), smoothstep(0.16 - bord, 0.16 + bord, r.y + 0.05 * step(0.0, sin(r.z * 11.0 + r.x * 5.0))));
		rue = mix(rue, rue * vec3(0.20, 0.24, 0.44), nuit);
		float vernis = smoothstep(0.015, 0.09, max(c.r, max(c.g, c.b)));
		return mix(c, TON(rue), vernis * (0.10 + 0.42 * pow(1.0 - max(-dot(vu, n), 0.0), 3.0)));
	}
	if (organe > 3.5) {
		// Les feux : ils brillent la nuit, le stop s'allume au freinage, et le coin clignote avant de tourner.
		eclat = nuit;
		bool rouge = abs(repere.y - 1.0) < 0.5;
		bool rame = abs(conduite.y) > 1.5;
		c = TON(rouge ? vec3(0.78, 0.19, 0.17) : (repere.y < 0.5 ? vec3(1.0, 0.97, 0.86) : vec3(0.95, 0.64, 0.23)));
		if (repere.y > 1.5 || rame && rouge != (conduite.y > 0.0)) {
			eclat *= 0.2;
			c *= 0.75;
		} else if (rouge) {
			c = mix(c * 0.86, TON(vec3(1.0, 0.20, 0.13)), conduite.z);
			eclat = max(eclat * 0.7, conduite.z * 0.9);
		}
		if (!rame && conduite.y * place.x > 0.0 && abs(place.x) > repere.x) {
			float bat = smoothstep(0.42, 0.50, abs(fract(TIME * 1.15) - 0.5) * 2.0);
			c = mix(c, TON(vec3(1.0, 0.60, 0.12)), bat);
			eclat = max(eclat, bat);
		}
		return c;
	}
	if (organe > 2.5) {
		// L'enjoliveur : cinq branches, qui tournent avec la route parcourue.
		c = TON(vec3(0.72, 0.74, 0.79));
		vec2 q = vec2(place.y, place.z) - repere;
		float r = length(q) / max(repere.x, 0.1);
		if (abs(n.x) > 0.5 && r < 0.62) {
			float a = (atan(q.y, q.x) + conduite.x / max(repere.x, 0.1)) / TAU * 5.0;
			float branche = abs(fract(a) - 0.5) * 2.0;
			float w = clamp(recul * 0.02, 0.02, 0.6);
			c = mix(c * 0.30, c, max(smoothstep(0.46 - w, 0.46 + w, branche), max(1.0 - smoothstep(0.17, 0.20, r), smoothstep(0.50, 0.53, r))));
		}
		return c;
	}
	// Une vitre. `d` va de l'œil vers le fond du véhicule.
	vec3 d = normalize(place - oeil);
	float face = max(-dot(d, n), 0.0);
	float graine = conduite.w;
	bool rame = organe < 1.5;
	vec3 lampe = LAMPE;
	vec3 fond = TON(vec3(0.20, 0.25, 0.35));
	float w = clamp(recul * 0.0016, 0.004, 0.12);
	if (rame) {
		bool cote = abs(n.x) > 0.6;
		float s = cote ? -sign(n.x) : 0.0;
		vec3 clair = TON(vec3(0.60, 0.72, 0.82));
		if (cote && recul < 60.0) {
			float pente = max(d.x * s, 0.14);
			// L'autre côté : ses vitres laissent voir le jour, ses montants non.
			vec3 q = place + d * (2.3 / pente);
			float baie = smoothstep(0.02 - w, 0.02 + w, q.y - repere.x) * (1.0 - smoothstep(0.96 - w, 0.96 + w, q.y - repere.x)) * smoothstep(0.05, 0.05 + w * 2.0, 0.5 - abs(fract(q.z / 1.25) - 0.5));
			fond = mix(fond, clair, baie * 0.75 * (1.0 - nuit));
			fond = mix(fond, lampe * (0.80 + 0.20 * smoothstep(-0.3, 0.9, q.y - repere.x)), nuit);
			if (graine > 0.0) {
				q = place + d * (1.75 / pente);
				fond = voyageurs(fond, q.z, q.y, repere.x, w, graine + 0.37, 0.62);
				q = place + d * (0.50 / pente);
				fond = voyageurs(fond, q.z, q.y, repere.x, w, graine, 0.96);
			}
		} else {
			fond = mix(fond, lampe * 0.9, nuit * (cote ? 1.0 : 0.62));
			if (!cote && graine > 0.0 && conduite.y < 1.5 && n.z < 0.0 && recul < 60.0) {
				// Derrière le pare-brise, celui qui conduit.
				vec3 q = place + d * (0.75 / max(d.z, 0.2));
				float tete;
				float lui = quelqu_un(vec2(q.x - repere.y, q.y - repere.x - 0.34), w, tete);
				fond = mix(fond, TON(mix(vec3(0.22, 0.34, 0.50), q.y > repere.x + 0.52 ? vec3(0.20, 0.22, 0.34) : vec3(0.82, 0.64, 0.54), tete) * mix(0.9, 0.55, nuit)), lui);
			}
		}
		eclat = nuit * 0.92;
	} else {
		fond = mix(fond, TON(vec3(0.10, 0.12, 0.20)), nuit * 0.8);
		if (graine > 0.0 && recul < 45.0) {
			fond = dans_la_voiture(fond, place, d, graine);
		}
	}
	// Dessus, le ciel : plus on regarde de biais, plus il cache le dedans. Deux bandes claires glissent quand on bouge.
	float biais = pow(1.0 - face, 2.0);
	float u = abs(n.x) > abs(n.z) ? place.z : place.x;
	float g = fract((u + place.y * 0.62 + dot(oeil, vec3(0.05, 0.0, 0.07))) / 2.1);
	float bande = smoothstep(0.10 - w, 0.10 + w, g) - smoothstep(0.24 - w, 0.24 + w, g) + 0.8 * (smoothstep(0.29 - w, 0.29 + w, g) - smoothstep(0.33 - w, 0.33 + w, g));
	vec3 ciel = TON(mix(vec3(0.66, 0.82, 0.95), vec3(0.16, 0.20, 0.40), nuit));
	c = mix(fond, ciel, (0.13 + 0.52 * biais) * (rame ? 1.0 - 0.8 * nuit : 1.0));
	c = mix(c, TON(vec3(0.90, 0.96, 1.0)), clamp(bande, 0.0, 1.0) * mix(0.24, rame ? 0.05 : 0.12, nuit));
	return c;
}
