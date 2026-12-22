// Ce que le shader dessine sur les personnages anime : leur visage, leurs cheveux, les plis et les motifs des vêtements.
// UV : x = zone + place en travers (de 0,02 à 0,98 ; 0,5 = devant), y = place en long. Les zones sont celles de
// outils/blender/corps.py ; les réglages de chacun viennent de donnees/visages.json (scripts/personnage.gd).
// Les couleurs passées en réglage sont linéaires, comme celles des modèles : `montre` les prépare pour l'écran.

const float Z_PEAU = 1.0;
const float Z_VISAGE = 2.0;
const float Z_CHEVEUX = 3.0;
const float Z_HAUT = 4.0;
const float Z_MANCHES = 5.0;
const float Z_BAS = 6.0;
const float Z_JUPE = 7.0;
const float Z_CHAUSSURES = 8.0;
const float Z_ACCENT = 9.0;

uniform vec3 iris = vec3(0.05, 0.03, 0.02);
uniform vec3 poils = vec3(0.04, 0.03, 0.03);
uniform vec3 levres = vec3(0.0);
uniform vec4 oeil = vec4(0.27, 0.30, 0.05, 0.42);     // demi-largeur, demi-hauteur, pente, écart au nez
uniform float cils = 0.0;
uniform float frange = 0.0;                           // l'ombre des mèches sur le front
uniform vec4 teint = vec4(0.0);                       // rougeur, rides, taches de rousseur, barbe rase
uniform vec4 mimique = vec4(0.0);                     // paupières baissées, pente des sourcils, leur hauteur, yeux rieurs
uniform vec4 bouche = vec4(0.0, 0.17, 0.35, 0.0);     // ouverture, demi-largeur, sourire, rondeur
uniform vec2 regard = vec2(0.0);
uniform float chance = 0.0;                           // chacun cligne à son heure
uniform vec4 motif = vec4(0.0, 1.0, 0.0, 1.0);        // dessin du haut, sa taille ; du bas, sa taille
uniform vec3 motif_a = vec3(0.8);
uniform vec3 motif_b = vec3(0.1);
// Couleurs de rechange pour les passants (a = 1 : remplace celle du modèle).
uniform vec4 teinte_peau = vec4(0.0);
uniform vec4 teinte_cheveux = vec4(0.0);
uniform vec4 teinte_haut = vec4(0.0);
uniform vec4 teinte_bas = vec4(0.0);
uniform vec4 teinte_accent = vec4(0.0);

vec3 montre(vec3 c, bool telephone) {
	return telephone ? 0.94 * pow(max(c, vec3(0.0)), vec3(1.0 / 1.8)) : c;
}

float plein(float d, float px) {
	return 1.0 - smoothstep(-px, px, d);
}

float ellipse(vec2 p, vec2 r) {
	// Distance approchée au bord, assez juste pour un trait net.
	float k = length(p / r);
	return (k - 1.0) * min(r.x, r.y);
}

// Un trait qui s'effile aux deux bouts : y = f(x) entre -1 et 1, `e` demi-épaisseur.
float trait_courbe(float x, float y, float e, float px) {
	float bout = clamp(1.0 - x * x, 0.0, 1.0);
	return plein(abs(y) - e * sqrt(bout), px) * step(abs(x), 1.0);
}

vec3 un_oeil(vec3 c, vec2 q, float cote, vec3 blanc, vec3 ombre, vec3 cil, vec3 col_iris, float ferme, vec2 vise, float px) {
	float l = oeil.x;
	float h = oeil.y;
	q.y -= oeil.z * q.x;
	float t = q.x / l;
	float t2 = min(t * t, 1.0);
	// Un arc large et un peu plat en haut, plus rond en bas.
	float arc = pow(1.0 - pow(min(abs(t), 1.0), 2.5), 0.60);
	float haut = h * arc * (1.0 + 0.10 * t);
	float bas = -h * 0.92 * pow(1.0 - pow(min(abs(t), 1.0), 2.2), 0.74) * (1.0 - 0.08 * t);
	float rieur = mimique.w;
	float paup = clamp(max(ferme, mimique.x), 0.0, 1.0);
	// La paupière descend vers le bas de l'œil ; pour un œil rieur, c'est le bas qui monte.
	float bord_haut = mix(haut, bas + 0.03, paup);
	float bord_bas = mix(bas, haut * 0.55, rieur * 0.55);
	bord_haut = max(bord_haut, bord_bas);
	float ouvert = plein(q.y - bord_haut, px) * plein(bord_bas - q.y, px) * plein(abs(t) * l - l, px);
	ouvert *= smoothstep(0.02, 0.06, bord_haut - bord_bas + 0.04 * (1.0 - paup)) * (1.0 - smoothstep(0.90, 0.97, paup));
	// Le blanc, dans l'ombre de la paupière.
	vec3 o = mix(blanc, ombre, smoothstep(bord_haut - 0.13, bord_haut - 0.03, q.y));
	// L'iris : sombre en haut, clair en bas, cerné ; une pupille et deux reflets.
	vec2 ci = vec2(vise.x * cote * 0.10 - 0.012, vise.y * 0.07 + 0.05 * h + 0.02 * paup);
	vec2 r = vec2(min(l * 0.74, h * 0.92), h * 1.02);
	vec2 e = (q - ci) / r;
	float d = length(e);
	float epx = px / r.x;
	vec3 ir = mix(col_iris * 1.55 + 0.06, col_iris * 0.55, smoothstep(-0.55, 0.45, e.y));
	ir = mix(ir, col_iris * 1.9 + 0.12, smoothstep(0.62, 0.52, length((e - vec2(0.0, -0.52)) / vec2(1.0, 0.62))) * 0.55);
	ir = mix(ir, col_iris * 0.26, smoothstep(0.87 - epx, 0.90 + epx, d));
	ir = mix(ir, col_iris * 0.10, 1.0 - smoothstep(0.40 - epx, 0.40 + epx, length(e / vec2(0.92, 1.12))));
	o = mix(o, ir, 1.0 - smoothstep(1.0 - epx, 1.0 + epx, d));
	vec2 lueur = e - vec2(-0.30 * cote, 0.34);
	o = mix(o, vec3(1.0), 1.0 - smoothstep(0.27 - epx, 0.27 + epx, length(lueur * vec2(1.0, 0.82))));
	lueur = e - vec2(0.36 * cote, -0.42);
	o = mix(o, vec3(1.0), 0.85 * (1.0 - smoothstep(0.13 - epx, 0.13 + epx, length(lueur))));
	c = mix(c, o, ouvert);
	// Le pli de la paupière, puis les cils : un trait épais en haut, relevé au coin, un trait fin en bas.
	c = mix(c, c * 0.72, 0.8 * trait_courbe(t * 0.95 - 0.02, q.y - (haut + 0.070 - 0.02 * paup), 0.010, px) * (1.0 - rieur));
	float ferme_a = mix(bord_haut, -h * 0.30 + h * (0.42 * rieur - 0.10) * arc * 2.0, smoothstep(0.80, 1.0, paup));
	float epais = mix(0.024, 0.019, smoothstep(0.7, 1.0, paup)) * (1.0 + 0.85 * smoothstep(-0.3, 1.0, t)) * (1.0 + 0.30 * cils);
	float ligne = plein(abs(q.y - ferme_a - epais * 0.5) - epais, px) * plein(abs(q.x) - l * 1.02, px);
	// Le coin relevé.
	vec2 w = q - vec2(l * 0.94, oeil.z * 0.0 + ferme_a * 0.2 + 0.02);
	float coin = plein(max(abs(w.y - w.x * (0.55 + 0.5 * cils)) - 0.030 * (1.0 - w.x / (0.075 + 0.05 * cils)), max(-w.x - 0.02, w.x - (0.075 + 0.05 * cils))), px);
	c = mix(c, cil, max(ligne, coin * step(-0.02, w.x)));
	c = mix(c, cil, 0.75 * trait_courbe(t * 1.05, q.y - (bord_bas - 0.010), 0.010, px) * smoothstep(-0.25, 0.25, t) * (1.0 - paup));
	// Des cils du bas, en éventail.
	if (cils > 0.5) {
		float k = fract(t * 3.0) - 0.5;
		c = mix(c, cil, plein(abs(k) / 3.0 * l - 0.007, px) * plein(q.y - bord_bas, px) * plein(bord_bas - 0.055 - q.y, px) * step(0.25, t) * step(t, 0.95) * (1.0 - paup));
	}
	return c;
}

vec3 visage(vec2 p, vec3 c, float px, bool telephone) {
	vec3 peau = c;
	vec3 creux = c * vec3(0.80, 0.66, 0.64);
	vec3 encre = montre(vec3(0.030, 0.014, 0.020), telephone);
	vec3 cil = montre(min(poils * 0.35, vec3(0.05)) + vec3(0.006, 0.004, 0.008), telephone);
	vec3 sourcil = montre(poils, telephone);
	float cote = p.x < 0.0 ? -1.0 : 1.0;
	float ax = abs(p.x);
	float yeux = -0.075;
	// Les joues, puis les taches de rousseur, puis la barbe rase.
	float joue = ellipse(vec2(ax - 0.60, p.y + 0.345), vec2(0.20, 0.105));
	c = mix(c, c * vec3(1.06, 0.72, 0.70), teint.x * 0.62 * smoothstep(0.045, -0.075, joue));
	if (teint.z > 0.01) {
		vec2 g = vec2(ax * 11.0, p.y * 11.0);
		vec2 ou = floor(g);
		float tache = length(fract(g) - 0.5 - 0.28 * (vec2(hash2(ou), hash2(ou + 7.0)) - 0.5)) - 0.16;
		c = mix(c, c * vec3(0.80, 0.62, 0.52), teint.z * 0.75 * plein(tache, px * 11.0) * step(0.45, hash2(ou + 3.0)) * smoothstep(0.27, 0.16, abs(p.y + 0.31)) * smoothstep(0.72, 0.55, ax));
	}
	c = mix(c, c * vec3(0.72, 0.74, 0.80), teint.w * 0.7 * smoothstep(-0.44, -0.62, p.y - 0.26 * ax * ax * 2.0) * (1.0 - smoothstep(0.13, 0.10, abs(p.x)) * smoothstep(-0.70, -0.62, p.y) * 0.6));
	if (frange > 0.0) {
		float dents = 0.050 * abs(fract(p.x * 3.1 + 0.25) - 0.5) * 2.0;
		c = mix(c, creux, 0.55 * smoothstep(-px, px, p.y - 0.40 - dents + 0.16 * p.x * p.x));
	}
	// Le nez : une ombre légère d'un côté, un reflet.
	vec2 n = p - vec2(0.030, -0.345);
	c = mix(c, creux, 0.85 * plein(max(ellipse(n, vec2(0.050, 0.030)), -ellipse(n - vec2(-0.012, 0.020), vec2(0.052, 0.034))), px));
	// La bouche.
	float my = -0.585;
	float large = bouche.y * (1.0 - 0.45 * bouche.w);
	float bx = p.x / large;
	float sourire = bouche.z * 0.085;
	vec2 b = vec2(p.x, p.y - my);
	float ligne = sourire * (bx * bx - 0.35);
	vec3 rouge = levres.r > 0.0 ? montre(levres, telephone) : creux * vec3(0.95, 0.80, 0.82);
	if (bouche.x > 0.03) {
		float ouv = bouche.x * 0.17;
		float arc = sqrt(clamp(1.0 - bx * bx, 0.0, 1.0));
		float hb = mix(ligne * 0.6 + 0.014 * arc, ouv * 0.55 * arc, bouche.w);
		float bb = mix(ligne - ouv * arc * (0.9 + 0.5 * bouche.z), -ouv * 0.75 * arc, bouche.w);
		float dedans = plein(b.y - hb, px) * plein(bb - b.y, px) * step(abs(bx), 1.0);
		vec3 fond = montre(vec3(0.150, 0.020, 0.024), telephone);
		fond = mix(fond, montre(vec3(0.62, 0.13, 0.13), telephone), plein(ellipse(b - vec2(0.0, bb * 0.98), vec2(large * 0.62, ouv * 0.62)), px));
		fond = mix(fond, vec3(0.97, 0.96, 0.95), plein(hb - 0.032 - b.y, px) * (1.0 - bouche.w));
		if (levres.r > 0.0) {
			c = mix(c, rouge, plein(b.y - hb - 0.020 * arc, px) * plein(bb - 0.026 * arc - b.y, px) * step(abs(bx), 1.02));
		}
		c = mix(c, fond, dedans);
		c = mix(c, encre, 0.9 * max(trait_courbe(bx, b.y - hb, 0.0125, px), 0.8 * trait_courbe(bx, b.y - bb, 0.009, px)));
	} else {
		if (levres.r > 0.0) {
			c = mix(c, rouge, trait_courbe(bx * 1.08, b.y - ligne * 0.8, 0.034, px));
		}
		c = mix(c, encre, 0.88 * trait_courbe(bx, b.y - ligne, 0.0125, px));
		// L'ombre sous la lèvre.
		c = mix(c, creux, 0.55 * trait_courbe(p.x / 0.07, b.y + 0.085, 0.010, px));
	}
	// Les rides de l'âge : du nez aux coins de la bouche, sous les yeux, au front.
	if (teint.y > 0.05) {
		float r = teint.y * 0.55;
		c = mix(c, creux, r * trait_courbe((p.y + 0.47) / 0.13, ax - 0.225 + 0.22 * (p.y + 0.40), 0.011, px));
		c = mix(c, creux, r * trait_courbe((ax - oeil.w) / 0.20, p.y - yeux + oeil.y * 0.92 + 0.10 - 0.8 * (ax - oeil.w) * (ax - oeil.w), 0.010, px));
		c = mix(c, creux, r * 0.8 * trait_courbe(p.x / 0.34, p.y - 0.52 + 0.02 * cos(p.x * 9.0), 0.010, px));
		c = mix(c, creux, r * trait_courbe((ax - 0.80) / 0.075, p.y - yeux - 0.5 * (ax - 0.76), 0.010, px));
	}
	// Les yeux ; ils clignent toutes les quatre secondes, parfois deux fois de suite.
	float t = TIME * (0.21 + 0.07 * fract(chance * 7.31)) + chance * 17.0;
	float f = fract(t);
	float bis = step(0.68, fract(floor(t) * 0.618 + chance));
	float ferme = smoothstep(0.016, 0.004, abs(f - 0.50)) + bis * smoothstep(0.016, 0.004, abs(f - 0.57));
	vec3 blanc = vec3(0.985, 0.985, 0.99);
	vec3 ombre = telephone ? vec3(0.74, 0.77, 0.90) : vec3(0.52, 0.57, 0.80);
	// Le regard vagabonde un peu, par petits sauts.
	float saut = TIME * 0.62 + chance * 31.0;
	float vers = floor(saut);
	float va = smoothstep(0.0, 0.06, fract(saut));
	vec2 vise = regard + 0.55 * mix(vec2(hash2(vec2(vers - 1.0, chance)), hash2(vec2(chance, vers - 1.0))), vec2(hash2(vec2(vers, chance)), hash2(vec2(chance, vers))), va) - 0.275;
	c = un_oeil(c, vec2(ax - oeil.w, p.y - yeux), cote, blanc, ombre, cil, montre(iris, telephone), min(ferme, 1.0), vise, px);
	// Les sourcils : l'humeur tient surtout à eux.
	vec2 s = vec2(ax - oeil.w - 0.015, p.y - yeux - oeil.y - 0.175 - mimique.z * 0.12 - teint.y * 0.01);
	float pente = mimique.y * 0.55 + oeil.z * 0.6;
	float bx2 = s.x / 0.235;
	float arcade = pente * s.x + 0.055 * (1.0 - bx2 * bx2) - 0.02;
	float effile = mix(1.0, 0.35, smoothstep(-0.6, 1.0, bx2));
	c = mix(c, sourcil, 0.95 * plein(abs(s.y - arcade) - 0.030 * effile * sqrt(clamp(1.0 - pow(abs(bx2), 5.0), 0.0, 1.0)), px) * step(abs(bx2), 1.0));
	// Froncé, le front se plisse entre les sourcils.
	c = mix(c, creux, 0.8 * smoothstep(0.35, 0.9, mimique.y) * plein(abs(ax - 0.045 - 0.12 * (p.y - 0.20)) - 0.008, px) * smoothstep(0.075, 0.055, abs(p.y - 0.215)));
	return c;
}

// Des plis : des coups de pinceau plus sombres, serrés autour des articulations.
float plis(vec2 p, float ou, float large) {
	float n = bruit(p) * 0.65 + bruit(p * 2.1 + 9.0) * 0.35;
	return smoothstep(0.52, 0.58, n) * smoothstep(0.35, 0.6, exp(-pow(ou / large, 2.0)));
}

vec3 carreaux(vec3 c, vec3 a, vec2 p, vec2 w) {
	float x = boite(vec2(fract(p.x), 0.5), vec2(0.0, 0.0), vec2(0.42, 1.0), vec2(w.x, 0.01));
	float y = boite(vec2(fract(p.y), 0.5), vec2(0.0, 0.0), vec2(0.42, 1.0), vec2(w.y, 0.01));
	float fil = boite(vec2(fract(p.x + 0.28), 0.5), vec2(0.0, 0.0), vec2(0.07, 1.0), vec2(w.x, 0.01)) + boite(vec2(fract(p.y + 0.28), 0.5), vec2(0.0, 0.0), vec2(0.07, 1.0), vec2(w.y, 0.01));
	c = mix(c, a, 0.38 * x + 0.38 * y);
	return mix(c, a * 0.45, 0.5 * clamp(fil, 0.0, 1.0));
}

// Le haut : p = (x, y) en mètres, le devant au milieu, y depuis le bas du vêtement.
vec3 haut_dessine(vec3 c, vec2 p, float v, bool manche, vec2 w, bool telephone) {
	int sorte = int(motif.x + 0.5);
	float k = max(motif.y, 0.2);
	vec3 a = montre(motif_a, telephone);
	vec3 b = montre(motif_b, telephone);
	float px = max(w.x, w.y);
	if (sorte == 1) {
		c = mix(c, a, boite(vec2(0.5, fract(p.y / (0.044 * k))), vec2(0.0, 0.0), vec2(1.0, 0.40), vec2(0.01, w.y / (0.044 * k))) * (manche ? 1.0 : smoothstep(0.40, 0.385, p.y)));
	} else if (sorte == 5) {
		c = carreaux(c, a, p / (0.075 * k), w / (0.075 * k));
	} else if (sorte == 6) {
		vec2 g = p / (0.050 * k);
		g.x += 0.5 * mod(floor(g.y), 2.0);
		c = mix(c, a, plein(length(fract(g) - 0.5) - 0.20, px / (0.050 * k)));
	} else if (sorte == 11) {
		vec2 g = p / vec2(0.075, 0.105) / k;
		float d = abs(fract(g.x) - 0.5) + abs(fract(g.y) - 0.5);
		c = mix(c, mod(floor(g.x) + floor(g.y), 2.0) < 0.5 ? a : b, plein(d - 0.46, px / (0.075 * k)));
		vec2 f = abs(fract(vec2(g.x + g.y, g.x - g.y)) - 0.5);
		c = mix(c, vec3(dot(c, vec3(0.3, 0.6, 0.1))) * 1.25, 0.5 * plein(min(f.x, f.y) - 0.02, px / (0.075 * k)));
	} else if (!manche) {
		if (sorte == 2) {
			// Une veste : le V de la chemise, les revers, deux boutons, une poche.
			float bas_v = 0.165;
			float v_ = (p.y - bas_v) * 0.32;
			float dans = plein(abs(p.x) - v_, px) * step(bas_v, p.y);
			c = mix(c, c * 0.62, plein(abs(abs(p.x) - v_ - 0.028 - 0.018 * sin(clamp((p.y - bas_v) / 0.25, 0.0, 1.0) * 3.14)) - 0.0022, px) * step(bas_v + 0.02, p.y));
			c = mix(c, a, dans);
			c = mix(c, a * 0.70, dans * plein(v_ - abs(p.x) - 0.007, px));
			c = mix(c, c * 0.55, plein(abs(p.x - 0.004) - 0.0018, px) * step(p.y, bas_v));
			for (int i = 0; i < 2; i++) {
				c = mix(c, c * 0.42, plein(length(p - vec2(0.013, bas_v - 0.020 - 0.075 * float(i))) - 0.0085, px));
			}
			c = mix(c, a, plein(max(abs(p.x - 0.085) - 0.020, abs(p.y - 0.268 - 0.12 * abs(p.x - 0.085)) - 0.007), px));
		} else if (sorte == 3) {
			c = mix(c, c * 0.80, plein(abs(abs(p.x) - 0.014) - 0.0016, px));
			c = mix(c, a, plein(length(vec2(p.x, (fract(p.y / 0.068) - 0.5) * 0.068)) - 0.0062, px));
			c = mix(c, c * 0.80, plein(abs(max(abs(p.x - 0.085) - 0.032, abs(p.y - 0.255) - 0.034)) - 0.0016, px));
		} else if (sorte == 4) {
			c = mix(c, a, plein(abs(p.x) - 0.0045, px));
			c = mix(c, c * 0.70, plein(abs(abs(p.x) - 0.017) - 0.0016, px));
			vec2 q = vec2(abs(p.x) - 0.095, p.y - 0.105);
			c = mix(c, c * 0.50, plein(abs(q.x * 0.86 + q.y * 0.5) - 0.0030, px) * plein(abs(q.y * 0.86 - q.x * 0.5) - 0.045, px));
			c = mix(c, c * 0.78, plein(abs(p.y - 0.345) - 0.0018, px));
		} else if (sorte == 7) {
			float d = length(p - vec2(0.0, 0.265)) / k;
			c = mix(c, a, plein(d - 0.060, px));
			c = mix(c, b, plein(max(d - 0.040, 0.012 - abs(p.y - 0.265 - 0.4 * p.x)), px));
		} else if (sorte == 8) {
			c = mix(c, a, plein(abs(p.y - 0.255) - 0.040 * k, px));
			c = mix(c, a, 0.9 * plein(abs(p.y - 0.190) - 0.007, px));
		} else if (sorte == 9) {
			// Un gilet ouvert sur un haut clair, avec sa rangée de boutons.
			float bord = 0.034 + 0.035 * smoothstep(0.18, 0.42, p.y);
			c = mix(c, c * 0.72, plein(abs(abs(p.x) - bord - 0.014) - 0.0020, px));
			c = mix(c, a, plein(abs(p.x) - bord, px));
			c = mix(c, a * 0.75, plein(abs(abs(p.x) - bord + 0.004) - 0.004, px));
			c = mix(c, a, plein(length(vec2(p.x - bord - 0.007, (fract(p.y / 0.070) - 0.5) * 0.070)) - 0.0050, px));
		} else if (sorte == 10) {
			// Une salopette : la bavette et les bretelles, leurs boucles.
			float bav = plein(max(abs(p.x) - 0.092, p.y - 0.235), px);
			float bret = plein(abs(abs(p.x) - 0.072 - 0.10 * (p.y - 0.235)) - 0.016, px) * step(0.20, p.y);
			c = mix(c, a, max(max(bav, bret), step(p.y, 0.075)));
			c = mix(c, a * 0.72, plein(abs(max(abs(p.x) - 0.045, abs(p.y - 0.165) - 0.034)) - 0.0018, px));
			c = mix(c, telephone ? vec3(0.95, 0.80, 0.40) : vec3(0.85, 0.55, 0.12), plein(length(vec2(abs(p.x) - 0.074, p.y - 0.222)) - 0.0095, px));
		}
	}
	if (sorte == 2 || sorte == 12) {
		return c;
	}
	// Le bord-côte des lainages, en bas et aux poignets.
	if (sorte < 2 || sorte > 6) {
		float cote_ = manche ? smoothstep(0.915, 0.925, v) : smoothstep(0.075, 0.068, v);
		float maille = 1.0 - smoothstep(0.25, 0.7, w.x / 0.012);
		c = mix(c, c * mix(0.90, 0.80 + 0.20 * smoothstep(0.35, 0.5, abs(fract(p.x / 0.012) - 0.5) * 2.0), maille), cote_ * (sorte == 10 && !manche ? 0.0 : 1.0));
	}
	return c;
}

vec3 bas_dessine(vec3 c, vec2 p, float v, bool jupe, vec2 w, bool telephone) {
	int sorte = int(motif.z + 0.5);
	float px = max(w.x, w.y);
	vec3 a = montre(motif_a, telephone);
	if (sorte == 1 && !jupe) {
		// Un jean : usé aux genoux et aux cuisses, coutures ocre.
		float use = exp(-pow((v - 0.52) / 0.09, 2.0)) * 0.7 + exp(-pow((v - 0.80) / 0.10, 2.0));
		c *= 1.0 + 0.20 * use * smoothstep(0.10, 0.0, abs(p.x) - 0.02);
		c *= 0.94 + 0.10 * bruit(p * vec2(420.0, 60.0)) * (1.0 - smoothstep(0.0012, 0.004, px));
		vec3 fil = telephone ? vec3(0.82, 0.62, 0.34) : vec3(0.62, 0.34, 0.10);
		c = mix(c, fil, 0.7 * plein(abs(v - 0.035) - 0.0022, w.y / 0.87) * step(0.4, fract(p.x * 90.0)));
		c = mix(c, c * 0.72, plein(abs(abs(p.x) - 0.092) - 0.0020, px));
	} else if (sorte == 2 && !jupe) {
		c = mix(c, c * 1.16, plein(abs(p.x + 0.0025) - 0.0025, px) * smoothstep(0.02, 0.10, v));
		c = mix(c, c * 0.80, plein(abs(p.x - 0.0030) - 0.0030, px) * smoothstep(0.02, 0.10, v));
	} else if (sorte == 3) {
		c = carreaux(c, a, p / 0.085, w / 0.085);
	} else if (sorte == 4 && !jupe) {
		c = mix(c, a, plein(abs(abs(p.x) - 0.092) - 0.011, px));
	} else if (sorte == 5 && !jupe) {
		c = mix(c, montre(motif_b, telephone), plein(p.x, px));
	}
	if (jupe) {
		c = mix(c, c * 0.80, plein(abs(v - 0.045) - 0.004, w.y));
		c *= mix(1.0, 0.90 + 0.10 * smoothstep(0.88, 0.70, v), 1.0);
	}
	return c;
}

vec3 cheveux_dessines(vec3 c, float u, float v, vec3 n, float loin) {
	// Des mèches fines, une racine plus sombre, et l'anneau de lumière des héros de manga.
	float pres = 1.0 - smoothstep(6.0, 16.0, loin);
	float raie = bruit(vec2(u * 15.0, v * 1.4 + 3.0));
	c *= mix(1.0, 0.86 + 0.24 * smoothstep(0.36, 0.44, raie), pres * 0.8);
	c *= mix(0.86, 1.06, smoothstep(0.0, 0.75, v));
	float a = atan(n.x, n.z);
	float dent = 0.050 * sin(a * 19.0) + 0.030 * sin(a * 43.0 + 1.0);
	float h = n.y + dent;
	float anneau = smoothstep(0.40, 0.44, h) * (1.0 - smoothstep(0.56, 0.60, h));
	return mix(c, c * 1.35 + vec3(0.10, 0.10, 0.115), anneau * 0.62);
}

// Tout le personnage : c est la couleur du sommet, prête pour l'écran.
vec3 habiller(vec3 c, vec2 uv, vec2 w, vec3 n, float loin, bool telephone) {
	float zone = floor(uv.x + 0.0005);
	float u = clamp((uv.x - zone - 0.02) / 0.96, 0.0, 1.0);
	float v = uv.y;
	float wu = w.x / 0.96;
	float pres = 1.0 - smoothstep(7.0, 18.0, loin);
	if (zone == Z_PEAU || zone == Z_VISAGE) {
		if (teinte_peau.a > 0.5) {
			c = montre(teinte_peau.rgb, telephone);
		}
		if (zone == Z_VISAGE) {
			vec2 p = (vec2(u, v) - 0.5) * 2.4;
			return visage(p, c, clamp(max(wu, w.y) * 2.4 * 0.75, 0.0015, 0.09), telephone);
		}
		return v > 1.5 ? c * vec3(0.84, 0.72, 0.70) : c;
	}
	if (zone == Z_CHEVEUX) {
		if (teinte_cheveux.a > 0.5) {
			c = montre(teinte_cheveux.rgb, telephone);
		}
		return cheveux_dessines(c, u, v, n, loin);
	}
	if (zone == Z_HAUT || zone == Z_MANCHES) {
		if (teinte_haut.a > 0.5) {
			c = montre(teinte_haut.rgb, telephone);
		}
		bool manche = zone == Z_MANCHES;
		// En mètres : le tour de buste fait 90 cm, celui d'une manche 30.
		vec2 tissu = manche ? vec2(0.30, 0.52) : vec2(0.90, 0.445);
		vec2 p = vec2((u - 0.5) * tissu.x, v * tissu.y);
		c = haut_dessine(c, p, v, manche, vec2(wu, w.y) * tissu, telephone);
		float ombre = manche ? plis(vec2(u * 3.0 + v * 4.0, v * 62.0), v - 0.58, 0.09) + 0.8 * plis(vec2(u * 3.0 + 7.0, v * 70.0), v - 0.92, 0.06)
				: 0.8 * plis(vec2(u * 7.0, v * 30.0 + abs(u - 0.5) * 26.0), v - 0.19, 0.11);
		return c * (1.0 - 0.13 * ombre * pres);
	}
	if (zone == Z_BAS || zone == Z_JUPE) {
		if (teinte_bas.a > 0.5) {
			c = montre(teinte_bas.rgb, telephone);
		}
		bool jupe = zone == Z_JUPE;
		vec2 tissu = jupe ? vec2(1.20, 0.42) : vec2(0.37, 0.87);
		vec2 p = vec2((u - 0.5) * tissu.x, v * tissu.y);
		c = bas_dessine(c, p, v, jupe, vec2(wu, w.y) * tissu, telephone);
		if (!jupe) {
			float ombre = plis(vec2(u * 3.0 + v * 4.0, v * 72.0), v - 0.46, 0.06) + 0.9 * plis(vec2(u * 3.0 + 3.0, v * 90.0), v - 0.06, 0.045) + 0.7 * plis(vec2(u * 4.0 + 5.0, v * 50.0 + abs(u - 0.5) * 22.0), v - 0.93, 0.05);
			c *= 1.0 - 0.14 * ombre * pres;
		}
		return c;
	}
	if (zone == Z_CHAUSSURES) {
		// Les lacets, sur le cou-de-pied.
		float lace = plein(abs(fract(v * 17.0) - 0.5) - 0.17, w.y * 17.0) * plein(abs(u - 0.5) - 0.085, wu) * step(0.40, v) * step(v, 0.66);
		return mix(c, c * 0.45 + 0.42, lace * 0.8 * pres);
	}
	if (zone == Z_ACCENT && teinte_accent.a > 0.5) {
		c = montre(teinte_accent.rgb, telephone);
	}
	return c;
}
