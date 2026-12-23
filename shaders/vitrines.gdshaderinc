// Les devantures des boutiques et ce qui s'écrit dessus, pour les murs de toon.gdshaderinc (scripts/vitrines.gd les pose).
//
// Style 48, un panneau dressé à cinq centimètres devant son mur :
//   UV : la place en mètres, depuis la gauche vue de la rue et depuis le pas de la porte ; CUSTOM1 : sa largeur et sa hauteur ;
//   UV2.x = 48 + 256 * (genre + 8 * (métier + 128 * porte)) ; UV2.y = graine + 256 * (voisin + 128 * (salle + 16 * rideau)).
//   genre : 0 bois, 1 verre, 2 caisson, 3 pierre, 4 porte d'immeuble, 5 porte cochère, 6 fenêtre ; les quatre derniers
//     laissent voir le vrai mur autour de leurs ouvertures ;
//   porte : de 0 (à gauche) à 4 (à droite), ou 7 pour le bandeau qui porte le nom ;
//   voisin : le métier dont l'étalage alterne avec le sien quand la boutique est large ;
//   salle : 0 rayons, 1 tables, 2 fauteuils, 3 bureaux, 4 portants, 5 machines, 6 comptoir, 7 images, 8 vide ;
//   rideau : 1 pour une boutique qui baisse son rideau de fer la nuit.
// Style 28, une enseigne : UV = sa place dans la planche, COLOR = son fond, UV2.y = façon + 8 * la couleur de ses lettres (six
//   bits par teinte). Façons : 0 peinte, 1 lettres découpées, 2 toile rayée, 3 toile unie, 4 silhouette cernée d'encre,
//   5 enseigne de barbier, 6 caisson lumineux, 7 néon.

// La planche des étalages (outils/commerces/dessiner_etalages.py) : 93 cases, six par rang. La couleur, et dans l'alpha la distance
// au trait : 0 dehors, de 0,25 à 0,75 l'encre, 1 dedans.
uniform sampler2D etalages : hint_default_transparent, filter_linear_mipmap, repeat_disable;
// La planche des enseignes (outils/enseignes/fabriquer_enseignes.py) : la distance au bord des lettres, 0,5 au bord.
uniform sampler2D enseignes : hint_default_black, filter_linear_mipmap, repeat_disable;
// Où y commencent les petits dessins des métiers, vingt et un par rang.
uniform float haut_dessins = 3224.0;

const vec3 ENCRE = vec3(0.13, 0.11, 0.17);
const int BOITE_DE_NUIT = 75;
const float VITRINE = 0.42;            // la profondeur de l'étalage derrière la glace

// 1 sur un trait de demi-largeur `ep`, 0 à côté, adouci sur la largeur d'un pixel. d : la distance à son axe.
float filet(float d, float ep, float px) {
	return 1.0 - smoothstep(ep - 0.5 * px, ep + 0.5 * px, d);
}

// Une case de la planche des étalages, trois mètres sur 1,69. p : la place depuis son coin du bas ; px : ce qu'y couvre un
// pixel. Au-dessus de la case, son dernier rang se prolonge : les fils des lampes montent jusqu'au plafond.
vec4 dessin(vec2 p, int no, float px) {
	if (p.x <= 0.0 || p.x >= 3.0 || p.y <= 0.0) {
		return vec4(0.0);
	}
	float flou = clamp(log2(px * 113.333), 0.0, 4.0);
	float marge = 0.5 + 0.5 * exp2(flou);
	vec2 t = clamp(vec2(p.x, 1.6941 - p.y) * 113.333, vec2(marge), vec2(340.0, 192.0) - marge);
	vec4 v = textureLod(etalages, (vec2(float(no % 6), float(no / 6)) * vec2(340.0, 192.0) + t) / vec2(2048.0, 3072.0), flou);
	float w = clamp(px * 14.0, 0.04, 0.24);
	return vec4(mix(TON(ENCRE), TON(v.rgb), smoothstep(0.75 - w, 0.75 + w, v.a)), smoothstep(0.25 - w, 0.25 + w, v.a));
}

// La salle derrière la glace : ses murs, son sol, ses plafonniers, et son mobilier dessiné sur deux plans, à 2,20 m et au fond.
// p : la place sur la façade ; f : de combien le regard glisse par mètre d'enfoncement ; loin : la distance de l'œil.
vec3 interieur(vec2 p, vec2 taille, vec2 f, int salle, vec3 teinte, float px, float loin, float g) {
	const float FOND = 4.2;
	const float MILIEU = 2.2;
	f = vec2(abs(f.x) < 0.001 ? 0.001 : f.x, abs(f.y) < 0.001 ? 0.001 : f.y);
	vec2 t = (mix(vec2(0.0), taille, step(vec2(0.0), f)) - p) / f;
	float s = min(FOND, min(t.x, t.y));
	vec2 q = p + f * s;
	vec3 mur = mix(teinte, TON(vec3(0.97, 0.91, 0.80)), 0.72);
	vec3 res = mur * (q.y < 0.95 ? 0.90 : 1.0);
	if (s >= FOND) {
		if (salle < 8) {
			vec4 d = dessin(vec2(fract((q.x + g * 9.0) / 4.65) * 3.0, q.y / 1.55), 77 + salle, px * (1.0 + FOND / loin) / 1.55);
			res = mix(res, mix(d.rgb, mur, 0.22), d.a);
		}
	} else if (t.y >= t.x) {
		res = mur * 0.84;
	} else if (f.y > 0.0) {
		vec2 l = vec2(fract(q.x / 1.9) - 0.5, fract(s / 1.5) - 0.5) * vec2(1.9, 1.5);
		res = length(l) < 0.24 ? vec3(1.35, 1.25, 1.02) : TON(vec3(0.95, 0.92, 0.86));
	} else {
		vec2 k = floor(vec2(q.x, s) / 0.45);
		res = TON(mod(k.x + k.y, 2.0) < 0.5 ? vec3(0.82, 0.76, 0.66) : vec3(0.60, 0.52, 0.45));
	}
	if (s > MILIEU && salle < 8) {
		vec2 m = p + f * MILIEU;
		vec4 d = dessin(vec2(fract((m.x + g * 5.0) / 3.9) * 3.0, m.y / 1.3), 85 + salle, px * (1.0 + MILIEU / loin) / 1.3);
		res = mix(res, d.rgb, d.a);
	}
	return res * mix(1.0, 0.82, s / FOND);
}

// La lumière de la salle, la nuit : dorée ; dans une boîte de nuit, elle tourne du rose au bleu.
vec3 eclairer(vec3 c, int metier, float x) {
	vec3 lampe = OUTPUT_IS_SRGB ? vec3(1.16, 1.0, 0.76) : vec3(1.24, 0.90, 0.50);
	if (metier == BOITE_DE_NUIT) {
		lampe = mix(vec3(1.25, 0.40, 0.95), vec3(0.40, 0.80, 1.35), 0.5 + 0.5 * sin(TIME * 1.7 + x * 1.3));
	}
	return c * mix(vec3(1.0), lampe, nuit);
}

// Le reflet du ciel sur une glace, d'autant plus fort qu'on la regarde de biais. face : 1 de face, 0 en rasant.
vec3 refleter(vec3 c, vec2 p, float g, float face) {
	float biais = 1.0 - clamp(face, 0.0, 1.0);
	return mix(c, vitre(vec2(p.x * 0.45, p.y / 2.4), g), (0.10 + 0.60 * biais * biais * biais) * (1.0 - 0.7 * nuit));
}

// Le panneau d'une boutique. Rend sa couleur ; .a = 0 : ici, on voit le mur. lum : ce qui s'allume la nuit.
vec4 devanture(vec2 p, vec2 taille, int genre, int metier, int porte, int suite, vec3 teinte, vec2 f, float creux, vec2 px, float loin,
		float face, inout float lum) {
	float large = taille.x;
	float g = float(suite % 256) / 256.0;
	float fin = max(px.y, px.x * 0.6);
	if (porte == 7) {
		// Le bandeau, et le filet clair qui l'encadre.
		float bord = min(min(p.x, large - p.x), min(p.y, taille.y - p.y));
		return vec4(teinte * (1.0 + (genre == 0 ? 0.32 : 0.0) * filet(abs(bord - 0.065), 0.008, fin)), 1.0);
	}
	int salle = (suite / 32768) % 16;
	float sous = taille.y - 0.05;
	float pilier = genre == 0 ? 0.24 : (genre == 3 ? 0.0 : 0.08);
	float bas = genre == 0 ? 0.44 : (genre == 1 ? 0.14 : (genre == 2 ? 0.34 : 0.62));
	float ep = genre == 0 ? 0.05 : (genre == 1 ? 0.022 : 0.035);
	vec3 cadre = genre == 0 ? teinte : (genre == 1 ? mix(TON(vec3(0.16, 0.17, 0.21)), teinte, 0.2) : TON(genre == 2 ? vec3(0.84, 0.86, 0.88) : vec3(0.24, 0.21, 0.22)));
	vec3 tuffeau = TON(vec3(0.92, 0.88, 0.79));
	if (p.y < 0.0) {
		// La rue descend : le soubassement va la chercher, et une marche devant la porte.
		return genre == 3 ? vec4(0.0) : vec4(genre == 0 ? teinte * 0.70 : tuffeau * 0.70, 1.0);
	}
	float xd = mix(pilier + 0.58, large - pilier - 0.58, float(porte) * 0.25);
	// Les deux glaces, de part et d'autre de la porte, puis celle où nous sommes.
	float w1 = xd - 0.58 - pilier;
	float w2 = large - pilier - xd - 0.58;
	w1 = w1 < 0.5 ? 0.0 : w1;
	w2 = w2 < 0.5 ? 0.0 : w2;
	bool gauche = p.x < xd;
	vec2 bouts = gauche ? vec2(pilier, pilier + w1) : vec2(large - pilier - w2, large - pilier);
	bool ferme = suite >= 524288 && p.y > sous * (1.0 - smoothstep(0.30, 0.62, nuit));
	vec3 vu;
	vec2 a;
	vec2 b;
	if (abs(p.x - xd) < 0.5 && p.y < sous) {
		// La porte, en retrait, sous son imposte.
		a = vec2(xd - 0.5, 0.0);
		b = vec2(xd + 0.5, sous);
		if (!ferme) {
			int joue;
			vec2 q = creuser(p, a, b, f, 0.32 * creux, joue);
			if (joue != 0) {
				return vec4(embrasure(genre == 3 ? tuffeau : cadre, joue, f.x), 1.0);
			}
			float bord = min(q.x - a.x, b.x - q.x);
			float cote = genre == 0 ? 0.10 : 0.055;
			float plein = genre == 0 ? 0.70 : 0.14;
			float haut_p = min(2.06, sous - 0.12);
			vu = eclairer(interieur(vec2(q.x, q.y), vec2(large, taille.y + 0.6), f, salle, teinte, fin, loin, g), metier, q.x);
			// Les horaires, collés sur la vitre.
			vec2 h = abs(q - vec2(xd - 0.17, 1.46)) - vec2(0.10, 0.13);
			if (max(h.x, h.y) < 0.0) {
				vu = TON(vec3(0.96, 0.94, 0.88)) * (1.0 - 0.45 * traits((q.y - 1.33) / 0.045, 0.4, fin / 0.045) * step(max(h.x, h.y), -0.025));
			}
			vu = refleter(vu, q, g + 0.3, face);
			lum = 1.0;
			float bois = max(max(filet(bord, cote, fin), filet(q.y, plein, fin)), max(filet(abs(q.y - haut_p), 0.045, fin), filet(b.y - q.y, 0.05, fin)));
			vec3 ici = cadre;
			if (genre == 0 && q.y < plein) {
				float m = min(bord - cote, min(q.y - 0.12, plein - 0.08 - q.y));
				ici *= m > 0.035 ? 0.90 : (m > 0.0 ? 0.70 : 1.06);
			}
			vu = mix(vu, ici, bois);
			lum *= 1.0 - bois;
			vec2 poignee = abs(q - vec2(xd + 0.36, 1.08)) - vec2(0.014, genre == 0 ? 0.11 : 0.34);
			vu = max(poignee.x, poignee.y) < 0.0 ? TON(genre == 0 ? vec3(0.88, 0.72, 0.36) : vec3(0.80, 0.82, 0.85)) : vu;
			return vec4(vu * mix(0.70, 1.0, smoothstep(0.0, 0.14, b.y - q.y)), 1.0);
		}
	} else if (bouts.y > bouts.x && p.x > bouts.x && p.x < bouts.y) {
		// Une glace ; dans la pierre, des baies séparées par des trumeaux.
		float n = genre == 3 ? max(floor((bouts.y - bouts.x) / 2.2 + 0.5), 1.0) : 1.0;
		float pas = (bouts.y - bouts.x) / n;
		float debut = bouts.x + floor((p.x - bouts.x) / pas) * pas;
		float bout = genre == 3 ? 0.28 : 0.0;
		a = vec2(debut + bout, bas);
		b = vec2(debut + pas - bout, sous);
		if (p.x > a.x && p.x < b.x && p.y > a.y && p.y < b.y) {
			if (!ferme) {
				int joue;
				vec2 q = creuser(p, a, b, f, 0.10 * creux, joue);
				if (joue != 0) {
					return vec4(embrasure(genre == 3 ? tuffeau : cadre, joue, f.x), 1.0);
				}
				// Les montants, et l'imposte à petits carreaux des vieilles devantures.
				float m = max(floor((b.x - a.x) / (genre == 1 ? 2.8 : 1.8) + 0.5), 1.0);
				float carreau = (b.x - a.x) / m;
				float bois = max(filet((0.5 - abs(fract((q.x - a.x) / carreau) - 0.5)) * carreau, ep, fin), filet(min(q.y - a.y, b.y - q.y), ep, fin));
				if (genre == 0 && sous - bas > 1.85 && g > 0.25) {
					float y = b.y - 0.38 - q.y;
					bois = max(bois, filet(abs(y), 0.028, fin));
					if (y < 0.0) {
						float petit = (b.x - a.x) / floor((b.x - a.x) / 0.36 + 0.5);
						bois = max(bois, filet((0.5 - abs(fract((q.x - a.x) / petit) - 0.5)) * petit, 0.014, fin));
					}
				}
				// Au fond, la salle ; devant, l'étalage, qui court d'une glace à l'autre par-dessus la porte.
				if (creux > 0.0) {
					vu = interieur(q, vec2(large, taille.y + 0.6), f, salle, teinte, fin, loin, g);
				}
				vec3 fond = mix(teinte, TON(vec3(0.93, 0.86, 0.74)), 0.72) * mix(0.96, 0.72, clamp((p.y - bas) / (sous - bas), 0.0, 1.0));
				vu = creux > 0.0 ? mix(fond, vu, creux) : fond;
				vec2 e = q + f * VITRINE * creux;
				float w = w1 + w2;
				float nb = max(floor(w / 3.3 + 0.5), 1.0);
				float part = w / nb;
				float ech = clamp(part / 2.85, 0.70, min(1.35, (sous - bas) / 1.52));
				float x = e.x - bouts.x + (gauche ? 0.0 : w1);
				float k = clamp(floor(x / part), 0.0, nb - 1.0);
				if (e.y < a.y + 0.03) {
					vu = mix(TON(vec3(0.80, 0.70, 0.56)), teinte, 0.25) * 0.92;
				} else if (e.x > bouts.x - 0.4 && e.x < bouts.y + 0.4) {
					vec4 d = dessin(vec2(1.5 + (x - (k + 0.5) * part) / ech, (e.y - a.y - 0.03) / ech), mod(k, 2.0) < 0.5 ? metier : (suite / 256) % 128, fin / ech);
					vu = mix(vu, d.rgb, d.a);
				}
				vu = refleter(eclairer(vu, metier, q.x), p, g, face);
				vu = mix(vu, cadre * 1.04, bois);
				lum = 1.0 - bois;
				return vec4(vu * mix(0.72, 1.0, smoothstep(0.0, 0.16, b.y - q.y)), 1.0);
			}
		} else if (genre == 3) {
			vec2 e = max(a - p, p - b);
			return max(e.x, e.y) < 0.11 ? vec4(tuffeau * (max(e.x, e.y) > 0.075 ? 0.86 : 1.02), 1.0) : vec4(0.0);
		}
		if (p.y < bas) {
			// Le soubassement et ses panneaux moulurés.
			if (genre != 0) {
				return vec4(genre == 1 ? cadre : teinte * 0.86, 1.0);
			}
			float m = max(floor((bouts.y - bouts.x) / 0.9 + 0.5), 1.0);
			float l = (bouts.y - bouts.x) / m;
			float d = min((0.5 - abs(fract((p.x - bouts.x) / l) - 0.5)) * l - 0.05, min(p.y - 0.10, bas - 0.07 - p.y));
			return vec4(teinte * (d > 0.03 ? 0.90 : (d > 0.0 ? 0.68 : (p.y > bas - 0.035 ? 1.22 : 1.0))), 1.0);
		}
	}
	if (ferme && p.y < sous && (abs(p.x - xd) < 0.5 || (p.x > a.x && p.x < b.x && p.y > bas))) {
		// Le rideau de fer, et le dessin du métier peint dessus.
		vec3 fer = TON(vec3(0.60, 0.63, 0.68)) * (1.0 - 0.26 * traits(p.y / 0.085, 0.3, px.y / 0.085));
		vec2 q = vec2(p.x - (a.x + b.x) * 0.5, p.y - sous * 0.52) / min(1.5, b.x - a.x) + 0.5;
		if (q.x > 0.02 && q.x < 0.98 && q.y > 0.02 && q.y < 0.98) {
			vec2 t = vec2(float(metier % 21) + q.x, float(metier / 21) + 1.0 - q.y) * 96.0;
			float d = textureLod(enseignes, (t + vec2(0.0, haut_dessins)) / vec2(textureSize(enseignes, 0)), 0.0).r;
			fer = mix(fer, teinte * 0.9 + 0.08, smoothstep(0.44, 0.56, d) * 0.85);
		}
		return vec4(fer, 1.0);
	}
	if (genre == 3) {
		float e = abs(p.x - xd) - 0.5;
		return e < 0.13 && p.y < sous + 0.05 ? vec4(tuffeau * (e > 0.09 ? 0.86 : 1.02), 1.0) : vec4(0.0);
	}
	if (genre == 0) {
		// Les pilastres : une plinthe, des cannelures, un chapiteau.
		float x = min(p.x, large - p.x);
		if (x < pilier) {
			float cannelure = p.y > 0.34 && p.y < sous - 0.22 && x > 0.045 && x < 0.195 ? traits((x - 0.045) / 0.05, 0.36, px.x / 0.05) : 0.0;
			float moulure = max(filet(abs(p.y - 0.31), 0.014, fin), filet(abs(p.y - sous + 0.18), 0.014, fin));
			return vec4(teinte * (1.08 - 0.30 * cannelure - 0.34 * moulure), 1.0);
		}
		return vec4(teinte * 0.92, 1.0);
	}
	return vec4(p.y > sous ? cadre * 0.80 : cadre, 1.0);
}

// Une porte d'immeuble, une porte cochère ou une fenêtre du rez-de-chaussée, entre deux boutiques.
vec4 ouverture(vec2 p, vec2 taille, int genre, int suite, vec3 teinte, vec2 f, float creux, vec2 px, float loin, float face, inout float lum) {
	float g = float(suite % 256) / 256.0;
	float fin = max(px.y, px.x * 0.6);
	float demi = genre == 5 ? 1.22 : 0.5;
	float y0 = genre == 6 ? 0.92 : 0.0;
	float y1 = min(taille.y, genre == 4 ? 2.62 : (genre == 5 ? 3.30 : 2.44));
	vec3 pierre = TON(vec3(0.92, 0.88, 0.79));
	vec2 q = vec2(p.x - taille.x * 0.5, p.y);
	// La porte cochère s'arrondit en haut.
	float voute = genre == 5 ? 0.60 * (1.0 - sqrt(max(1.0 - q.x * q.x / (demi * demi), 0.0))) : 0.0;
	if (abs(q.x) >= demi || q.y <= y0 || q.y >= y1 - voute) {
		vec2 e = vec2(abs(q.x) - demi, max(q.y - y1 + (abs(q.x) < demi ? voute : (genre == 5 ? 0.55 : 0.0)), y0 - q.y));
		float bord = max(e.x, e.y);
		bool appui = genre == 6 && q.y < y0 && q.y > y0 - 0.09 && e.x < 0.20;
		return appui ? vec4(pierre * 1.05, 1.0) : (bord < 0.13 && q.y > max(y0 - 0.09, 0.0) ? vec4(pierre * (bord > 0.095 ? 0.84 : 0.98), 1.0) : vec4(0.0));
	}
	int joue;
	q = creuser(q, vec2(-demi, y0), vec2(demi, y1), f, (genre == 5 ? 0.45 : (genre == 4 ? 0.26 : 0.18)) * creux, joue);
	if (genre == 5 && q.y > y1 - 0.60 * (1.0 - sqrt(max(1.0 - q.x * q.x / (demi * demi), 0.0)))) {
		joue = 2;
	}
	if (joue != 0) {
		return vec4(embrasure(pierre, joue, f.x), 1.0);
	}
	float ombre = mix(0.70, 1.0, smoothstep(0.0, 0.16, y1 - q.y));
	float x = abs(q.x);
	if (genre == 6) {
		vec2 t = vec2(q.x / demi * 0.5 + 0.5, (q.y - y0) / (y1 - y0));
		if (g < 0.34) {
			// Volets fermés.
			float lames = traits(q.y / 0.075, 0.35, px.y / 0.075);
			bool bati = x < 0.012 || x > demi - 0.06 || abs(x - 0.03) < 0.028 || t.y < 0.05 || t.y > 0.95 || abs(t.y - 0.5) < 0.025;
			return vec4(teinte * (bati ? (x < 0.012 ? 0.6 : 1.04) : 0.96 - 0.20 * lames) * ombre, 1.0);
		}
		vec3 vu = piece(vec2(q.x + demi, q.y), vec2(2.0 * demi, y1), 3.2, f, g * 7.0, g > 0.62);
		vu = mix(vitre(t, g), vu * mix(0.80, 1.0, nuit), 0.55 * creux);
		// Des rideaux de dentelle, à mi-hauteur ou retenus sur les côtés.
		bool rideau = g < 0.70 ? t.y < 0.48 : x > demi * (0.92 - 0.42 * t.y);
		vu = rideau ? mix(vu, TON(vec3(0.97, 0.95, 0.90)) * (0.90 + 0.10 * abs(sin(q.x * 42.0))), 0.86) : vu;
		vu = mix(vu, g > 0.62 ? mix(vu, LAMPE, 0.75) : vu * 0.3, nuit);
		float bois = max(max(filet(demi - x, 0.05, fin), filet(x, 0.028, fin)), max(filet(min(q.y - y0, y1 - q.y), 0.05, fin), filet(abs(t.y - 0.66) * (y1 - y0), 0.016, fin)));
		lum = g > 0.62 ? 1.0 - bois : 0.0;
		return vec4(mix(vu, TON(vec3(0.96, 0.95, 0.92)), bois) * ombre, 1.0);
	}
	// Une porte de bois : des panneaux moulurés, un seuil de pierre, et une imposte vitrée pour l'immeuble.
	if (q.y < 0.10) {
		return vec4(pierre * 0.82, 1.0);
	}
	float haut_p = genre == 4 ? min(2.10, y1 - 0.30) : y1 - 0.62;
	if (genre == 4 && q.y > haut_p + 0.04) {
		vec3 vu = mix(vitre(vec2(q.x + 0.5, (q.y - haut_p) / 0.5), g), LAMPE, nuit * 0.8);
		lum = 0.8;
		float fer = max(filet(demi - x, 0.05, fin), max(filet(min(q.y - haut_p - 0.04, y1 - q.y), 0.04, fin), filet(abs(fract(q.x * 5.0) - 0.5) * 0.2, 0.012, fin)));
		return vec4(mix(vu, teinte, fer) * ombre, 1.0);
	}
	float vantail = genre == 5 ? demi : demi * 2.0;
	float mx = genre == 5 ? x : q.x + demi;
	float hp = haut_p / 3.0;
	float d = min(min(mx, vantail - mx) - 0.11, (0.5 - abs(fract(q.y / hp) - 0.5)) * hp - 0.07);
	vec3 c = teinte * (d > 0.04 ? 0.88 : (d > 0.0 ? 0.62 : 1.04));
	c = genre == 5 && x < 0.012 ? teinte * 0.45 : c;
	vec2 bouton = genre == 5 ? vec2(x - 0.10, q.y - 1.10) : vec2(q.x - 0.40, q.y - 1.06);
	c = length(bouton) < 0.038 ? TON(vec3(0.88, 0.72, 0.36)) : c;
	return vec4(c * ombre, 1.0);
}

// Une enseigne. Rend sa couleur ; .a = 0 : rien ici. eclat : ce qui brille même en plein jour.
vec4 enseigne(vec2 uv, int suite, vec3 fond, vec2 px, inout float lum, inout float eclat) {
	int facon = suite % 8;
	int l = suite / 8;
	vec3 lettres = TON(vec3(float(l / 4096), float((l / 64) % 64), float(l % 64)) / 63.0);
	if (facon == 2 || facon == 3) {
		// La toile d'un store : des rayures, ou un ton uni.
		return vec4(mix(fond, TON(vec3(0.97, 0.94, 0.87)), facon == 2 ? traits(uv.x / 0.56, 0.5, px.x / 0.56) : 0.0) * (1.0 - 0.10 * smoothstep(0.85, 1.0, uv.y)), 1.0);
	}
	if (facon == 5) {
		// Trois couleurs qui montent en spirale, sans jamais arriver.
		float t = fract((uv.y + uv.x) / 0.36 - TIME * 0.30);
		lum = 0.8;
		return vec4(TON(t < 0.25 ? vec3(0.80, 0.16, 0.18) : (t > 0.5 && t < 0.75 ? vec3(0.16, 0.30, 0.62) : vec3(0.97, 0.96, 0.94))), 1.0);
	}
	float reduit = max(px.x * 2048.0, 0.02);
	float d = textureLod(enseignes, uv, clamp(log2(reduit), 0.0, 5.0)).r;
	float w = clamp(reduit * 0.07, 0.03, 0.42);
	float encre = smoothstep(0.5 - w, 0.5 + w, d);
	if (facon == 1) {
		lum = 0.7;
		return vec4(fond, step(0.5, d));
	}
	if (facon == 4) {
		lum = 0.5 * encre;
		return vec4(mix(TON(ENCRE), fond, encre), step(0.20, d));
	}
	if (facon == 6) {
		lum = 1.0;
		return vec4(mix(fond, lettres, encre), 1.0);
	}
	if (facon == 7) {
		// Un tube de néon qui suit le bord des lettres, et son halo sur le bandeau.
		float tube = mix(1.0 - smoothstep(0.07, 0.07 + w, abs(d - 0.5)), encre, smoothstep(0.10, 0.30, w));
		float halo = smoothstep(0.05, 0.55, d);
		eclat = max(eclat, tube * (0.45 + 0.65 * nuit));
		lum = max(tube, halo * 0.6);
		return vec4(mix(mix(fond, lettres, halo * (0.22 + 0.40 * nuit)), mix(lettres, vec3(1.0), 0.45), tube), 1.0);
	}
	lum = 0.35 + 0.65 * encre;
	return vec4(mix(fond, lettres, encre), 1.0);
}
