// Les matières des salles. L'ordre est celui de outils/blender/atelier.py.
#define UNI 0
#define BOIS 1
#define PARQUET 2
#define CHEVRON 3
#define TOMETTES 4
#define DAMIER 5
#define CABOCHON 6
#define CIMENT 7
#define DALLES 8
#define PIERRE 9
#define BRIQUE 10
#define FAIENCE 11
#define PAPIER 12
#define RAYURES 13
#define VELOURS 14
#define TISSU 15
#define DORURE 16
#define METAL 17
#define MARBRE 18
#define FEUILLE 19
#define VITRE 20
#define VITRAIL 21
#define TENTURE 22
#define LUMIERE 23
#define POTERIE 24
#define PAIN 25
#define TRAME6 26
#define LIVRES 27
#define GLACE 28

float h1(float n) {
	return fract(sin(n * 12.9898) * 43758.5453);
}

float h2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float bruit2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Un trait régulier (période 1, largeur l), fondu quand il devient plus fin qu'un point de l'écran.
float trait(float x, float l, float w) {
	w = clamp(w, 0.001, 8.0);
	float a = x + w * 0.5;
	float b = x - w * 0.5;
	return (floor(a) * l + min(fract(a), l) - floor(b) * l - min(fract(b), l)) / w;
}

// Le fil du bois : des veines allongées le long de x.
float veines(vec2 p) {
	float v = bruit2(vec2(p.x * 1.3, p.y * 26.0)) - 0.5;
	float n = bruit2(vec2(p.x * 0.9 + 3.0, p.y * 7.0)) - 0.5;
	return v * 0.55 + n * 0.75;
}

// Une lame de parquet : sa teinte, son fil et ses joints.
vec3 lame(vec3 c, vec2 p, vec2 taille, vec2 w) {
	float rang = floor(p.y / taille.y);
	float x = p.x / taille.x + h1(rang * 3.7) * 7.0;
	float id = h2(vec2(floor(x), rang));
	c *= 0.90 + 0.20 * id + 0.10 * veines(p + id * 9.0);
	c *= mix(vec3(1.0), vec3(1.05, 0.99, 0.90), h1(id * 17.0));
	float joint = max(trait(x, 0.006 / taille.x, w.x / taille.x), trait(p.y / taille.y, 0.006 / taille.y, w.y / taille.y));
	return c * (1.0 - 0.42 * clamp(joint, 0.0, 1.0));
}

// Des pièces rectangulaires en quinconce (pierre, brique, carreaux) : teinte, joint, arête claire.
vec3 appareil(vec3 c, vec2 p, vec2 taille, float decale, float jeu, float joint, vec3 mortier, vec2 w) {
	float rang = floor(p.y / taille.y);
	vec2 q = vec2(p.x / taille.x + decale * mod(rang, 2.0) + jeu * h1(rang * 5.1), p.y / taille.y);
	vec2 id = floor(q);
	float h = h2(id + 3.0);
	vec2 ww = w / taille;
	float j = clamp(max(trait(q.x, joint / taille.x, ww.x), trait(q.y, joint / taille.y, ww.y)), 0.0, 1.0);
	vec2 f = fract(q) * taille;
	float lisere = (1.0 - smoothstep(joint, joint + 0.02, f.y)) * 0.0 + smoothstep(taille.y - 0.025, taille.y, f.y) * 0.5;
	c *= 0.91 + 0.16 * h + 0.05 * lisere;
	return mix(c, mortier, j * 0.55);
}

// Ce que l'on voit ailleurs que sur les toits : la campagne de Mûrs-Érigné (1), la Loire (2), la voisine d'en face (3).
vec3 paysage(vec2 p, int lieu, vec3 c, float noir) {
	if (lieu == 1) {
		float loin = 0.47 + 0.05 * sin(p.x * 5.3 + 1.0) + 0.02 * sin(p.x * 17.0);
		float vigne = 0.36 + 0.06 * sin(p.x * 3.7 + 4.0);
		float haie = 0.21 + 0.07 * abs(sin(p.x * 13.0)) + 0.02 * abs(sin(p.x * 41.0));
		c = p.y < loin ? vec3(0.62, 0.75, 0.70) : c;
		c = p.y < vigne ? mix(vec3(0.52, 0.66, 0.34), vec3(0.76, 0.78, 0.46), step(0.5, fract((p.x * 0.5 + p.y * 1.7) * 12.0))) : c;
		c = p.y < haie ? mix(vec3(0.25, 0.45, 0.29), vec3(0.36, 0.56, 0.32), step(0.0, sin(p.x * 26.0) * 0.03 + haie - 0.05 - p.y)) : c;
		c = p.y < 0.15 ? vec3(0.60, 0.76, 0.40) : c;
	} else if (lieu == 2) {
		float rive = 0.53 + 0.035 * abs(sin(p.x * 21.0)) + 0.05 * abs(sin(p.x * 9.0 + 1.0));
		c = p.y < rive ? mix(vec3(0.42, 0.58, 0.44), vec3(0.54, 0.68, 0.50), step(0.5, fract(p.x * 23.0))) : c;
		if (p.y < 0.50) {
			c = mix(vec3(0.55, 0.70, 0.74), vec3(0.72, 0.84, 0.86), p.y * 2.0);
			c = fract(p.y * 13.0 + 0.4 * sin(p.x * 30.0 + p.y * 60.0)) < 0.16 ? c * 1.13 : c;
			vec2 q = (p - vec2(0.05, 0.38)) / vec2(0.22, 0.045);
			c = dot(q, q) < 1.0 ? vec3(0.93, 0.85, 0.66) : c;
		}
	} else {
		c = mix(vec3(0.94, 0.89, 0.79), vec3(0.88, 0.82, 0.72), step(0.94, fract(p.y * 7.0)));
		vec2 q = p - vec2(0.02, 0.52);
		if (abs(q.y) < 0.33 && abs(q.x) < 0.29) {
			c = abs(q.x) > 0.17 ? vec3(0.44, 0.58, 0.72) * (fract(p.y * 26.0) < 0.2 ? 0.86 : 1.0) : vec3(0.98, 0.96, 0.92);
			if (abs(q.x) < 0.15 && abs(q.y) < 0.31) {
				c = mix(vec3(0.52, 0.62, 0.70), vec3(1.0, 0.82, 0.50), noir);
				c = abs(q.x) > 0.055 + 0.04 * (0.31 - q.y) ? vec3(0.96, 0.72, 0.76) * (0.90 + 0.10 * sin(q.x * 190.0)) : c;
				vec2 t = q - vec2(0.0, -0.255);
				c = abs(t.x) < 0.024 && abs(t.y) < 0.055 || length((t - vec2(0.030, 0.0)) / vec2(1.0, 2.2)) < 0.014 ? vec3(0.95, 0.96, 0.98) : c;
			}
			c /= mix(1.0, 0.75, noir);
		}
	}
	return c;
}

// Le ciel par la fenêtre, et les toits d'Angers en face. Cent mètres de décalage dans l'image : un autre paysage.
vec3 dehors(vec2 p, out float force) {
	int lieu = int(floor((p.x + 50.0) / 100.0));
	p.x -= float(lieu) * 100.0;
	float soir = smoothstep(0.05, 0.25, nuit) * (1.0 - smoothstep(0.5, 0.95, nuit));
	float noir = smoothstep(0.5, 0.95, nuit);
	vec3 bas = mix(mix(vec3(0.93, 0.96, 0.97), vec3(1.0, 0.80, 0.58), soir), vec3(0.17, 0.21, 0.40), noir);
	vec3 haut = mix(mix(vec3(0.62, 0.81, 0.94), vec3(0.72, 0.62, 0.78), soir), vec3(0.06, 0.08, 0.20), noir);
	vec3 c = mix(bas, haut, smoothstep(0.1, 1.0, p.y));
	float nuage = smoothstep(0.52, 0.72, bruit2(vec2(p.x * 1.6, p.y * 3.4 + 2.0)));
	c = mix(c, mix(vec3(1.0, 0.99, 0.97), vec3(0.24, 0.26, 0.42), noir), nuage * 0.6);
	force = 1.0;
	if (lieu > 0) {
		vec3 q = paysage(p, lieu, c, noir);
		q = q == c ? c : mix(mix(q, q * vec3(1.0, 0.86, 0.78), soir), q * vec3(0.26, 0.29, 0.48), noir);
		return q * 0.76;
	}
	float maison = floor(p.x * 1.7);
	float t = 0.16 + 0.15 * h1(maison + 2.0) + 0.09 * (0.5 - abs(fract(p.x * 1.7) - 0.5)) * 2.0;
	if (p.y < t) {
		bool toit = p.y > t - 0.09;
		c = toit ? vec3(0.52, 0.57, 0.68) : mix(vec3(0.90, 0.85, 0.76), vec3(0.95, 0.80, 0.70), h1(maison));
		vec2 q = fract(vec2(p.x * 6.8, p.y * 9.0)) - 0.5;
		bool carreau = !toit && abs(q.x) < 0.2 && abs(q.y) < 0.28;
		c = carreau ? vec3(0.55, 0.66, 0.78) : c;
		c = mix(mix(c, c * vec3(1.0, 0.82, 0.72), soir), c * vec3(0.20, 0.23, 0.42), noir);
		c = carreau && h2(floor(vec2(p.x * 6.8, p.y * 9.0))) > 0.45 ? mix(c, vec3(1.0, 0.80, 0.48), noir) : c;
		c = mix(c, bas, 0.25 * (1.0 - noir));
	}
	return c;
}

// Un vitrail : losanges et médaillons sertis de plomb, dans la couleur dominante de la baie.
vec3 vitrail(vec3 domine, vec2 p, vec2 w) {
	vec2 q = vec2(p.x + p.y * 0.62, p.y * 0.62 - p.x) * 2.6;
	vec2 id = floor(q);
	float h = h2(id + 7.0);
	vec3 v = h < 0.52 ? domine : (h < 0.68 ? domine.brg : (h < 0.82 ? vec3(0.95, 0.76, 0.30) : (h < 0.92 ? vec3(0.86, 0.90, 0.96) : domine * 0.55)));
	v *= 0.84 + 0.32 * h2(id * 3.1);
	// Un médaillon tous les deux mètres vingt.
	vec2 m = vec2(p.x, mod(p.y, 2.2) - 1.1);
	float r = length(m);
	float bord = max(w.x, w.y);
	if (r < 0.46) {
		float part = floor((atan(m.y, m.x) + PI) / TAU * 8.0);
		v = r < 0.17 ? vec3(0.98, 0.84, 0.42) : mix(domine, vec3(0.96, 0.92, 0.84), mod(part, 2.0) * 0.75);
		q = vec2((atan(m.y, m.x) + PI) / TAU * 8.0, r / 0.17);
	}
	vec2 lq = clamp(vec2(bord * 2.6), 0.004, 1.0);
	float plomb = clamp(trait(q.x + 0.05, 0.10, lq.x) + trait(q.y + 0.05, 0.10, lq.y), 0.0, 1.0);
	plomb = max(plomb, 1.0 - smoothstep(0.018, 0.018 + bord, abs(r - 0.46)));
	v = mix(v, vec3(0.10, 0.09, 0.13), plomb * 0.9);
	return v;
}

// Une tenture tissée : `scene` change les personnages et le décor. Fonds rouges et bleus, bordure de fil d'or.
// (évocation dessinée, pas une reproduction d'une œuvre)
vec3 tenture(vec2 p, float graine) {
	float idx = floor(p.x);
	vec2 q = vec2(fract(p.x), fract(p.y));
	float rang = floor(p.y) + graine;
	bool rouge = mod(idx + rang, 2.0) < 0.5;
	vec3 fond = rouge ? vec3(0.60, 0.17, 0.16) : vec3(0.16, 0.24, 0.47);
	vec3 c = fond;
	if (q.x < 0.035 || q.x > 0.965 || q.y < 0.06 || q.y > 0.94) {
		float g = fract((q.x * 2.2 + q.y) * 9.0);
		c = mix(vec3(0.74, 0.60, 0.34), vec3(0.42, 0.20, 0.18), step(0.62, g));
		c = abs(fract(g * 2.0) - 0.5) < 0.12 ? vec3(0.90, 0.80, 0.54) : c;
	} else {
		// Des rinceaux et de petites fleurs sur le fond.
		vec2 f = fract(q * vec2(15.0, 10.0) + vec2(0.5 * mod(floor(q.y * 10.0), 2.0), 0.0)) - 0.5;
		float fl = length(f);
		c = fl < 0.12 ? vec3(0.88, 0.76, 0.50) : (fl < 0.24 && fract(atan(f.y, f.x) * 0.796) < 0.5 ? fond * 1.35 : c);
		float colline = 0.17 + 0.035 * sin(q.x * 9.0 + idx * 2.0) + 0.02 * sin(q.x * 23.0 + idx);
		if (q.y < colline) {
			c = mix(vec3(0.24, 0.36, 0.24), vec3(0.42, 0.52, 0.30), smoothstep(0.0, 1.0, q.y / colline));
			c *= 0.9 + 0.2 * step(0.6, h2(floor(q * vec2(60.0, 50.0))));
		}
		// Un arbre d'un côté, un dais de l'autre.
		float ax = 0.90 - 0.06 * h1(idx + rang * 3.0);
		if (abs(q.x - ax) < 0.010 && q.y < 0.62) {
			c = vec3(0.46, 0.32, 0.20);
		}
		vec2 ar = (q - vec2(ax, 0.66)) / vec2(0.075, 0.15);
		float fe = length(ar) + 0.16 * sin(atan(ar.y, ar.x) * 7.0);
		if (fe < 1.0) {
			c = fe < 0.55 ? vec3(0.46, 0.58, 0.32) : vec3(0.28, 0.42, 0.28);
			c = h2(floor(q * vec2(52.0, 34.0))) > 0.93 ? vec3(0.90, 0.60, 0.28) : c;
		}
		float ex = 0.09 + 0.06 * h1(idx * 3.7 + rang * 11.0);
		if ((abs(q.x - ex) < 0.010 || abs(q.x - ex - 0.16) < 0.010) && q.y < 0.74 || q.y > 0.70 && q.y < 0.76 && q.x > ex - 0.02 && q.x < ex + 0.18
				|| q.y >= 0.76 && q.y < 0.88 && abs(q.x - ex - 0.08) < 0.10 * (0.88 - q.y) / 0.12) {
			c = vec3(0.84, 0.76, 0.58) * (abs(q.x - ex - 0.08) < 0.03 ? 0.8 : 1.0);
		}
		for (int k = 0; k < 4; k++) {
			float fk = float(k);
			if (h1(idx + fk * 2.3 + rang * 5.0) > 0.28) {
				float px = 0.36 + 0.13 * fk + 0.04 * h1(idx * 1.3 + fk * 7.1 + rang);
				float hx = 0.46 + 0.05 * h1(idx * 2.1 + fk * 3.3);
				vec3 robe = h1(idx * 5.1 + fk) > 0.5 ? vec3(0.86, 0.79, 0.64) : (rouge ? vec3(0.22, 0.34, 0.58) : vec3(0.70, 0.27, 0.21));
				float large = mix(0.050, 0.022, smoothstep(0.14, hx + 0.18, q.y));
				float d = abs(q.x - px);
				if (d < large && q.y > 0.13 && q.y < hx + 0.18) {
					c = robe * (fract((q.x - px) * 46.0 + q.y * 3.0) < 0.22 ? 0.72 : 1.0);
				}
				// Le bras levé, la tête et ses cheveux.
				vec2 br = q - vec2(px, hx + 0.10);
				float s = h1(fk + idx) > 0.5 ? 1.0 : -1.0;
				if (br.x * s > 0.0 && br.x * s < 0.055 && abs(br.y - br.x * s * 1.6) < 0.018) {
					c = robe * 0.85;
				}
				vec2 te = (q - vec2(px, hx + 0.225)) / vec2(0.020, 0.042);
				float rt = length(te);
				c = rt < 1.5 && te.y > -0.4 ? vec3(0.62, 0.42, 0.24) : c;
				c = rt < 1.0 ? vec3(0.93, 0.79, 0.66) : c;
				c = rt > 1.55 && rt < 1.95 && h1(idx + fk * 9.0) > 0.7 ? vec3(0.95, 0.82, 0.42) : c;
			}
		}
	}
	return c;
}

// Un miroir : la pièce d'en face, à grands traits, puis deux reflets en biais sur le verre. `r` : là où va le regard.
vec3 glace(vec3 c, vec3 r, vec2 p) {
	float e = r.y / max(length(r.xz), 0.08);
	float az = fract(atan(r.z, r.x) * 1.4) - 0.5;
	vec3 mur = mix(vec3(0.86, 0.79, 0.68), vec3(0.70, 0.63, 0.56), smoothstep(0.02, 0.5, abs(az)));
	float jour = (1.0 - smoothstep(0.15, 0.17, abs(az))) * smoothstep(-0.06, -0.03, e) * (1.0 - smoothstep(0.24, 0.27, e));
	mur = mix(mur, mix(vec3(0.93, 0.97, 1.0), vec3(0.20, 0.25, 0.44), nuit), jour * (0.35 + 0.65 * smoothstep(0.01, 0.022, abs(az))));
	vec3 m = mix(vec3(0.46, 0.31, 0.23), mur, smoothstep(-0.16, -0.13, e));
	m = mix(vec3(0.70, 0.60, 0.50), m, smoothstep(-0.52, -0.47, e));
	m = mix(m, vec3(0.96, 0.93, 0.87), smoothstep(0.42, 0.47, e));
	float biais = fract((p.x + p.y * 0.7) * 0.8);
	return c * m + 0.16 * (step(0.30, biais) * step(biais, 0.46) + step(0.50, biais) * step(biais, 0.54));
}

vec3 peindre(vec3 c, int s, vec2 p, vec3 n, vec3 v, vec3 n_salle, inout float seul) {
	vec2 w = max(vec2(length(vec2(dFdx(p.x), dFdy(p.x))), length(vec2(dFdx(p.y), dFdy(p.y)))), vec2(0.0005));
	float pres = finesse * (1.0 - smoothstep(0.03, 0.10, max(w.x, w.y)));
	float ndv = clamp(dot(n, v), 0.0, 1.0);
	if (s == UNI || s == POTERIE) {
		// Un aplat de gouache : à peine un nuage dans la couleur.
		c *= 1.0 + 0.045 * (bruit2(p * 1.7 + n_salle.xz * 3.0) - 0.5) + 0.03 * (bruit2(p * vec2(9.0, 5.0)) - 0.5) * pres;
	} else if (s == BOIS) {
		c *= 1.0 + 0.24 * veines(p) * mix(0.4, 1.0, pres);
	} else if (s == PARQUET) {
		c = lame(c, p, vec2(1.15, 0.13), w);
	} else if (s == CHEVRON) {
		// Point de Hongrie : des lames en biais, qui se répondent d'une travée à l'autre.
		float tr = floor(p.x / 0.55);
		float x = fract(p.x / 0.55);
		float y = p.y + (mod(tr, 2.0) < 0.5 ? x : 1.0 - x) * 0.55;
		float id = h2(vec2(tr, floor(y / 0.11)));
		c *= 0.88 + 0.24 * id + 0.10 * veines(vec2(p.x + y, y) + id * 7.0);
		float j = max(trait(y / 0.11, 0.06, w.y / 0.11 * 1.6), trait(p.x / 0.55, 0.012, w.x / 0.55));
		c *= 1.0 - 0.40 * clamp(j, 0.0, 1.0);
	} else if (s == TOMETTES) {
		vec2 q = p / 0.135;
		vec2 r = vec2(1.0, 1.7320508);
		vec2 a = mod(q, r) - r * 0.5;
		vec2 b = mod(q - r * 0.5, r) - r * 0.5;
		vec2 g = dot(a, a) < dot(b, b) ? a : b;
		vec2 id = q - g;
		float d = max(abs(g.x), dot(abs(g), vec2(0.5, 0.8660254)));
		float h = h2(floor(id * 2.0 + 0.5));
		c *= 0.86 + 0.26 * h;
		c = mix(c, c * vec3(1.05, 0.95, 0.88), h1(h * 31.0) * 0.6);
		float lw = max(w.x, w.y) / 0.135;
		c = mix(c, vec3(0.70, 0.62, 0.54), smoothstep(0.455 - lw, 0.47 + lw, d) * 0.6 * (1.0 - smoothstep(0.3, 0.8, lw)));
	} else if (s == DAMIER || s == CABOCHON) {
		float t = s == DAMIER ? 0.42 : 0.40;
		vec2 q = p / t;
		vec2 id = floor(q);
		vec2 f = abs(fract(q) - 0.5);
		float lw = max(w.x, w.y) / t;
		vec3 autre = c * vec3(0.36, 0.36, 0.42);
		if (s == DAMIER) {
			c = mix(c, autre, mod(id.x + id.y, 2.0));
		} else {
			c = mix(autre, c, smoothstep(0.80 - lw, 0.80 + lw, 1.0 - (f.x + f.y - 0.64)));
		}
		c *= 0.94 + 0.12 * h2(id) + 0.05 * (bruit2(p * 6.0) - 0.5);
		c *= 1.0 - 0.22 * clamp(trait(q.x, 0.02, w.x / t) + trait(q.y, 0.02, w.y / t), 0.0, 1.0);
	} else if (s == CIMENT) {
		// Carreaux de ciment : une rosace, un cercle, des coins qui se rejoignent.
		vec2 q = p / 0.26;
		vec2 f = fract(q) - 0.5;
		float r = length(f);
		float a = atan(f.y, f.x);
		float lw = max(w.x, w.y) / 0.26;
		vec3 clairet = mix(c, vec3(0.97, 0.94, 0.88), 0.72);
		float fleur = smoothstep(lw, -lw, r - 0.20 - 0.13 * cos(a * 4.0));
		float coin = smoothstep(lw, -lw, length(abs(f) - 0.5) - 0.24);
		vec3 m = mix(clairet, c, fleur);
		m = mix(m, c * vec3(0.55, 0.58, 0.66), max(coin, smoothstep(lw, -lw, r - 0.09)));
		m = mix(m, c * 0.7, smoothstep(lw * 1.5, 0.0, abs(r - 0.40) - 0.012) * 0.8);
		c = mix(m, mix(clairet, c, 0.42), smoothstep(0.12, 0.6, lw));
		c *= 0.96 + 0.08 * h2(floor(q));
		c *= 1.0 - 0.18 * clamp(trait(q.x, 0.025, w.x / 0.26) + trait(q.y, 0.025, w.y / 0.26), 0.0, 1.0);
	} else if (s == DALLES) {
		c = appareil(c, p, vec2(0.92, 0.62), 0.5, 0.6, 0.012, c * 0.62, w);
		c *= 1.0 + 0.10 * (bruit2(p * 1.1) - 0.5) + 0.07 * (bruit2(p * 11.0) - 0.5) * pres;
	} else if (s == PIERRE) {
		c = appareil(c, p, vec2(0.78, 0.36), 0.5, 0.35, 0.010, c * 0.70, w);
		c *= 1.0 + 0.08 * (bruit2(p * 0.8) - 0.5) + 0.05 * (bruit2(p * 9.0) - 0.5) * pres;
	} else if (s == BRIQUE) {
		c = appareil(c, p, vec2(0.24, 0.08), 0.5, 0.0, 0.010, vec3(0.80, 0.74, 0.66), w);
	} else if (s == FAIENCE) {
		c = appareil(c, p, vec2(0.15, 0.075), 0.5, 0.0, 0.004, c * 0.70, w);
		c += 0.10 * pow(1.0 - ndv, 3.0);
	} else if (s == PAPIER) {
		// Papier peint : une grande palmette toutes les deux paumes.
		vec2 q = p / vec2(0.36, 0.52);
		q.y += 0.5 * mod(floor(q.x), 2.0);
		vec2 f = fract(q) - 0.5;
		f.x = abs(f.x);
		float m = 0.0;
		float r = length(f * vec2(1.0, 0.72) - vec2(0.0, 0.02));
		float a = atan(f.x, f.y);
		m = step(r, 0.20 + 0.10 * cos(a * 5.0)) - step(r, 0.10 + 0.05 * cos(a * 5.0));
		m = max(m, step(abs(length(f - vec2(0.20, -0.24)) - 0.10), 0.018));
		m = max(m, step(abs(f.x - 0.03 - 0.05 * sin(f.y * 12.0)), 0.012) * step(f.y, -0.12));
		c = mix(c, c * vec3(1.13, 1.11, 1.05), m * (1.0 - smoothstep(0.02, 0.05, max(w.x, w.y))) * 0.9);
		c *= 1.0 + 0.04 * (bruit2(p * 1.3) - 0.5);
	} else if (s == RAYURES) {
		float r = trait(p.x / 0.22, 0.5, w.x / 0.22);
		c = mix(c, mix(c, vec3(1.0), 0.45), clamp(r, 0.0, 1.0));
	} else if (s == VELOURS) {
		// Le velours s'éclaire sur les bords, et garde la trace de la main.
		float bord = pow(1.0 - ndv, 2.2);
		c *= 0.86 + 0.75 * bord + 0.16 * (bruit2(p * vec2(5.0, 3.0)) - 0.5);
	} else if (s == TISSU) {
		c *= 0.96 + 0.18 * pow(1.0 - ndv, 2.0) + 0.05 * (bruit2(p * vec2(7.0, 3.0)) - 0.5);
		c *= 1.0 - 0.06 * (trait(p.x / 0.012, 0.5, w.x / 0.012) + trait(p.y / 0.012, 0.5, w.y / 0.012) - 1.0) * pres;
	} else if (s == DORURE || s == METAL) {
		// Des reflets peints en bandes : ce que la forme voit d'une pièce éclairée d'en haut.
		vec3 r = reflect(-v, n);
		float h = r.y * 0.6 + r.x * 0.25 + 0.06 * (bruit2(p * 6.0) - 0.5);
		float bande = 0.62 + 0.30 * smoothstep(-0.25, 0.05, h) + 0.30 * smoothstep(0.18, 0.30, h) - 0.22 * smoothstep(0.42, 0.52, h) + 0.50 * smoothstep(0.62, 0.70, h);
		c *= s == DORURE ? mix(vec3(0.86, 0.70, 0.52), vec3(1.0), clamp(bande, 0.0, 1.0)) * bande : vec3(bande);
		c += vec3(0.10, 0.09, 0.06) * pow(1.0 - ndv, 3.0);
	} else if (s == MARBRE) {
		float a = bruit2(p * 1.6) * 3.0 + bruit2(p * 4.0) * 1.2;
		float veine = 1.0 - smoothstep(0.0, 0.10, abs(fract(p.x * 0.7 + p.y * 0.5 + a * 0.42) - 0.5));
		c = mix(c, c * vec3(0.72, 0.72, 0.78), veine * 0.55);
		c *= 0.97 + 0.07 * bruit2(p * 2.0);
		c += 0.08 * pow(1.0 - ndv, 3.0);
	} else if (s == FEUILLE) {
		c *= 0.90 + 0.30 * (1.0 - abs(fract(p.x) - 0.5) * 2.0);
		c = mix(c, c * vec3(1.18, 1.20, 0.80), 0.35 * step(0.5, fract(p.x)));
	} else if (s == VITRE) {
		float f;
		c *= dehors(p, f);
		c += 0.06 * step(0.62, fract((p.x + p.y * 0.8) * 0.55)) * (1.0 - nuit);
		seul = 1.0;
	} else if (s == VITRAIL) {
		c = vitrail(c, p, w);
		c = mix(c * 1.16, c * vec3(0.26, 0.28, 0.42), smoothstep(0.2, 0.95, nuit));
		seul = 1.0;
	} else if (s == TENTURE) {
		c = tenture(p, floor(c.r * 255.0 + 0.5));
		float fil = trait(p.x / 0.0045, 0.5, w.x / 0.0045) - 0.5;
		c *= 1.0 + 0.10 * fil * pres + 0.10 * (h2(floor(p * vec2(150.0, 64.0))) - 0.5) * pres;
	} else if (s == TRAME6) {
		// La Sixième Trame, qui n'existe dans aucune collection : des fils de lumière d'une ville qui n'est pas encore là.
		vec2 q = p;
		c = mix(vec3(0.10, 0.09, 0.24), vec3(0.20, 0.12, 0.36), q.y);
		float tour = floor(q.x * 11.0);
		float ht = 0.22 + 0.42 * h1(tour * 3.3 + 1.0);
		if (q.y < ht && fract(q.x * 11.0) > 0.12) {
			c = mix(vec3(0.14, 0.24, 0.42), vec3(0.24, 0.42, 0.56), q.y / ht);
			vec2 fe = fract(vec2(q.x * 11.0 * 4.0, q.y * 26.0)) - 0.5;
			c = abs(fe.x) < 0.25 && abs(fe.y) < 0.28 && h2(floor(vec2(q.x * 44.0, q.y * 26.0))) > 0.4 ? vec3(0.96, 0.78, 0.46) : c;
		}
		for (int k = 0; k < 5; k++) {
			float fk = float(k);
			float y = 0.30 + 0.12 * fk + 0.06 * sin(q.x * (5.0 + fk) + fk * 1.7);
			float d = abs(q.y - y);
			vec3 fil = fk < 1.5 ? vec3(0.98, 0.44, 0.80) : (fk < 3.5 ? vec3(0.34, 0.92, 0.86) : vec3(0.99, 0.84, 0.42));
			c = mix(c, fil, (1.0 - smoothstep(0.004, 0.012, d)) * 0.95);
		}
		vec2 so = q - vec2(0.72, 0.76);
		float r = length(so * vec2(2.4, 1.0));
		c = r < 0.13 ? vec3(0.99, 0.86, 0.46) : (abs(r - 0.18) < 0.012 && fract(atan(so.y, so.x) * 2.55) > 0.4 ? vec3(0.99, 0.86, 0.46) : c);
		if (q.x < 0.02 || q.x > 0.98 || q.y < 0.045 || q.y > 0.955) {
			c = fract((q.x * 3.0 + q.y) * 12.0) < 0.5 ? vec3(0.34, 0.92, 0.86) : vec3(0.98, 0.44, 0.80);
		}
		c *= 1.0 + 0.16 * (h2(floor(p * vec2(420.0, 120.0))) - 0.5) * pres;
		seul = 0.45;
	} else if (s == LUMIERE) {
		seul = 1.0;
	} else if (s == PAIN) {
		// Une croûte : dorée sur les bords, plus claire et farinée sur le dessus.
		float farine = smoothstep(0.55, 0.75, bruit2(p * 14.0)) * smoothstep(0.35, 0.9, n_salle.y);
		c *= 0.86 + 0.34 * bruit2(p * 9.0);
		c = mix(c, vec3(0.97, 0.88, 0.70), farine * 0.45);
	} else if (s == LIVRES) {
		// Un rang de livres : UV en mètres, x le long du rayon, y depuis la planche. Chaque dos a sa couleur, ses filets.
		float x = p.x / 0.036;
		float bloc = floor(x);
		float h = h1(bloc * 1.7 + 0.31);
		vec3 dos = h < 0.2 ? vec3(0.60, 0.22, 0.20) : (h < 0.38 ? vec3(0.22, 0.34, 0.52) : (h < 0.54 ? vec3(0.26, 0.44, 0.35) : (h < 0.70 ? vec3(0.76, 0.61, 0.33) : (h < 0.84 ? vec3(0.42, 0.29, 0.44) : vec3(0.84, 0.78, 0.66)))));
		dos = mix(dos, c, 0.35) * (0.9 + 0.2 * h1(bloc * 5.3));
		float bombe = abs(fract(x) - 0.5);
		float t = fract(h * 23.0);
		float filet = max(trait((p.y - 0.030) / 0.21, 0.018, w.y / 0.21), t > 0.4 ? step(abs(p.y - 0.150), 0.022) * step(bombe, 0.30) * 0.8 : 0.0);
		vec3 encre = h > 0.70 ? dos * 0.45 : vec3(0.93, 0.82, 0.55);
		dos = mix(dos, encre, clamp(filet, 0.0, 1.0) * (1.0 - smoothstep(0.012, 0.03, w.x)));
		c = dos * (1.0 - 0.50 * smoothstep(0.32, 0.5, bombe) * (1.0 - smoothstep(0.02, 0.05, w.x)));
	}
	return c;
}
