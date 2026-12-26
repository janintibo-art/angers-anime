// Ombrage toon (aplats) et détails dessinés de la ville. Sept shaders s'en servent, chacun avec ses morceaux :
//   toon.gdshader         MURS, SOLS     les bâtiments, la gare
//   masure.gdshader       et MASURE      les maisons abandonnées (masure.gdshaderinc : enduit tombé, carreaux cassés)
//   toon_sol.gdshader     SOLS           les rues, les pelouses, les falaises, les quais
//   toon_arbre.gdshader   FEUILLES       les arbres et les buissons
//   toon_objet.gdshader   rien de plus   le mobilier
//   toon_perso.gdshader   PERSO          les personnages (perso.gdshaderinc : visage, cheveux, vêtements)
//   vehicule.gdshader     VEHICULE       les trams, les bus, les voitures (vehicule.gdshaderinc : vitres, roues, feux)
//
// UV  : x = position le long du mur (m), y = hauteur du haut du mur (m)
// UV2 : x = style + 256 * (famille + 8 * (côté + 4 * (graine + 512 * époque))), y = longueur du mur (m)
// CUSTOM0 : direction du contour, puis w = niveau du rez-de-chaussée ; CUSTOM1 : x, y = le sol aux deux bouts
// du mur, compté depuis ce niveau (murs de la ville seulement, voir `avec_niveau`).
// Les devantures des boutiques et leurs enseignes (styles 48 et 28 des murs) sont dans vitrines.gdshaderinc.
// Familles : 0 tuffeau, 1 colombages, 2 brique, 3 moderne, 4 monumental, 5 crépi, 6 moellon, 7 barre d'habitation.
// Époques : 0 avant 1915, 1 entre-deux-guerres, 2 de 1949 à 1979, 3 depuis 1980 ; un « moderne » d'époque 0 est un hangar.
// Sur un toit (style 32), la famille dit la matière : 0 ardoise, 1 tuile, 2 zinc ou tôle, 3 verre.
// Côtés : 0 rue, 1 pignon aveugle, 2 cour, 3 rue commerçante (son rez-de-chaussée reste nu, les boutiques se posent devant).
// Styles : 1 fenêtres, 2 commerce, 4 église, 8 garde-corps ou grille ajourés (seul), 12 face de lucarne (seul), 16 lucarnes,
// 20 tenture d'intérieur (seul), 28 enseigne (seul), 48 devanture (seul),
// 24 haie (seul), 60 verrière d'une serre (seul), 32 ardoise, 36 grande vitre (seul, UV en mètres), 40 falaise de schiste (seul), 44 vitrail (seul, UV en mètres),
// 48 sur les sols : bordure de trottoir et caniveau (seul, UV2.x = 48 + 256 * sa direction, en 128es de demi-tour ; UV2.y = quatre fois
// la distance au bord de la chaussée, négative dessus), 56 champ en rangs (seul, UV2.x = 56 + 256 * (sa direction, en
// 128es de demi-tour, + 128 * ce qui y pousse)), 64 route,
// 128 pavés (avec la famille 1 : pavage qui suit le relief, UV2.y = sa raideur ; trop raide pour des pavés, ce sont des marches).

uniform float douceur : hint_range(0.001, 0.3) = 0.04;
uniform float lueur_bord : hint_range(0.0, 1.0) = 0.18;
uniform float distance_details = 300.0;
// Hauteur du sol de l'objet : 0 pour la ville, l'altitude de la pièce pour un intérieur.
uniform float niveau_sol = 0.0;
// Matière peinte (grain, taches, coulures) : 0 sans, 1 pour la ville et les salles.
uniform float matiere = 0.0;
// Personnages de Blender : leurs couleurs sont linéaires, alors que le rendu des téléphones et
// du Quest travaille en sRGB. Sans conversion, les peaux y viraient au brun presque noir.
uniform bool couleurs_de_blender = false;
// 0 le jour, 1 la nuit : allume les fenêtres et les vitrines.
global uniform float nuit;
// Sous la ville, il fait toujours nuit : 1 pour ce qui y brille (objets_dessous.gd).
uniform float toujours_allume = 0.0;
// Une figure au pied d'une lanterne : la nuit, elle garde ses couleurs, même là où le jeu n'allume pas de vraie lampe.
uniform float sous_la_lampe = 0.0;
// La couleur des ombres : bleue le jour, mauve au couchant, profonde la nuit.
global uniform vec3 teinte_ombre : source_color;
// 1 quand il pleut : les murs et les toits foncent, la rue luit et se couvre de flaques (« mouiller »).
global uniform float pluie;

#ifdef MURS
uniform vec3 couleur_bande : source_color = vec3(0.92, 0.88, 0.79);
uniform bool volets = true;
uniform bool balcons = true;
// Murs de la ville : chaque bâtiment dit son niveau, et le sol devant ses murs.
uniform bool avec_niveau = false;
// Jusqu'à cette distance, les fenêtres sont creusées dans le mur, avec une pièce derrière la vitre.
uniform float profondeur = 0.0;
// Le sol aux deux bouts du mur (ou la taille d'une devanture), puis UV2.y.
varying flat vec3 sol_mur;
#endif
#ifdef FEUILLES
// Ce que disent UV et UV2 d'un arbre : outils/arbres/fabriquer_arbres.py.
uniform float vent = 0.0;
// La planche des feuillages : rouge la distance au bord d'une feuille (0,5 sur le trait), vert sa nuance.
uniform sampler2D feuillages : hint_default_white, filter_linear_mipmap, repeat_disable;
// Jusqu'où pousse l'herbe autour de l'œil (scripts/herbe.gd).
uniform float portee_herbe = 20.0;
varying flat float feuillage;
varying flat float espece;
varying flat float nuance;
varying vec2 carte;
#endif

varying vec3 pos_monde;
varying float vertical;
varying float distance_vue;
varying flat float code_plat;
varying vec3 normale_monde;
varying float niveau;

// Une couleur écrite ici en sRGB : telle quelle sur téléphone ; en Forward+, où elle paraîtrait délavée, plus dense.
#define TON(x) (OUTPUT_IS_SRGB ? (x) : pow(x, vec3(1.5)))
// La lumière d'une fenêtre la nuit : or doux.
#define LAMPE TON(vec3(1.0, 0.80, 0.48))

float hash1(float n) {
	return fract(sin(n * 12.9898) * 43758.5453);
}

float hash2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float hash3(vec3 p) {
	return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453);
}

// Bruit doux (valeurs interpolées) et sa somme sur trois octaves.
float bruit(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash2(i);
	float b = hash2(i + vec2(1.0, 0.0));
	float c = hash2(i + vec2(0.0, 1.0));
	float d = hash2(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float bruit3(vec2 p) {
	// Chaque octave est tournée pour que la grille du bruit ne se voie pas.
	vec2 q = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * p;
	vec2 r = mat2(vec2(0.28, 0.96), vec2(-0.96, 0.28)) * p;
	return 0.60 * bruit(p) + 0.28 * bruit(q * 2.13 + 17.0) + 0.12 * bruit(r * 4.71 + 41.0);
}

// Un motif de traits réguliers (période 1, largeur l), moyenné sur la largeur w d'un pixel : de loin, il se fond
// dans le mur au lieu de scintiller.
float somme_traits(float x, float l) {
	return floor(x) * l + min(fract(x), l);
}

float traits(float x, float l, float w) {
	w = clamp(w, 0.001, 8.0);
	return (somme_traits(x + w * 0.5, l) - somme_traits(x - w * 0.5, l)) / w;
}

// Un rectangle aux bords adoucis sur la largeur w d'un pixel.
float boite(vec2 p, vec2 a, vec2 b, vec2 w) {
	vec2 dedans = smoothstep(a - w, a + w, p) * (1.0 - smoothstep(b - w, b + w, p));
	return dedans.x * dedans.y;
}

bool dans_boite(vec2 p, vec2 a, vec2 b) {
	return p.x > a.x && p.x < b.x && p.y > a.y && p.y < b.y;
}

// Des petites feuilles serrées, une par maille, chacune penchée et décalée à sa façon : de -1 (l'ombre entre elles) à 1
// (le côté qui prend le jour).
float feuillette(vec2 p) {
	p.x += 0.5 * mod(floor(p.y), 2.0);
	vec2 i = floor(p);
	float h = hash2(i);
	float a = h * 6.2831;
	vec2 d = vec2(cos(a), sin(a));
	vec2 f = p - i - 0.5 - 0.16 * d.yx;
	f = vec2(dot(f, d), d.x * f.y - d.y * f.x);
	float pointe = max(1.0 - 1.2 * abs(f.x), 0.2);
	return f.x * f.x * 3.6 + f.y * f.y * 9.0 / (pointe * pointe) > 1.0 ? -1.0 : (f.y > 0.02 ? 0.85 : 0.25) + 0.6 * (fract(h * 57.0) - 0.5);
}

// Deux rangs de feuilles : celui du dessus, et entre elles celui du dessous, à l'ombre. `w` : la largeur d'un pixel en
// mailles ; de loin tout se fond dans la valeur moyenne. Les mailles ondulent pour que leur quadrillage ne se voie pas.
float feuillu(vec2 p, float w) {
	float net = 1.0 - smoothstep(0.20, 0.55, w);
	if (net <= 0.0) {
		return 0.05;
	}
	p += 0.55 * sin(p.yx * vec2(0.83, 0.71) + 1.3) + 0.30 * sin(p.yx * vec2(-1.93, 2.17));
	float haut = feuillette(p);
	float bas = haut > -0.9 ? 0.0 : feuillette(mat2(vec2(0.77, 0.64), vec2(-0.64, 0.77)) * p + 7.5);
	return mix(0.05, haut > -0.9 ? haut : (bas > -0.9 ? bas * 0.5 - 0.45 : -1.0), net);
}

// Quatre aplats de vert, du creux au plein soleil.
vec3 vert_peint(vec3 v, float t) {
	vec3 res = mix(v * vec3(0.46, 0.58, 0.62), v * vec3(0.76, 0.82, 0.80), smoothstep(-0.42, -0.36, t));
	res = mix(res, v, smoothstep(0.02, 0.08, t));
	return mix(res, v * 1.20 + vec3(0.04, 0.05, 0.0), smoothstep(0.50, 0.56, t));
}

// Les feuilles qui cachent un mur, là où `couvre` est positif.
vec3 couvert(vec3 mur, vec3 v, vec2 p, float couvre, float graine, float w) {
	if (couvre < -0.16) {
		return mur;
	}
	float f = feuillu(p * 7.0 + graine, w * 7.0);
	// Au bord, les feuilles s'espacent, et le mur prend leur ombre.
	if (couvre < 0.10 && f < -0.30 - couvre * 6.0) {
		return couvre > -0.06 ? mur * 0.80 : mur;
	}
	if (couvre < 0.0 && f < couvre * -3.0) {
		return mur;
	}
	return vert_peint(v, (bruit(p * 1.4 + 3.0) - 0.5) * 0.9 + f * 0.62 + 0.10);
}

// Un vieux mur mangé par le lierre : il part d'un angle, au pied, et s'étale en montant. `v` : le vert, mesuré pour
// le rendu. Rend le mur, couvert ou non.
vec3 lierre(vec3 mur, vec3 v, vec2 p, float longueur, float haut, float graine, float w) {
	float depuis = hash1(graine * 33.1) > 0.5 ? p.x : longueur - p.x;
	float large = clamp(longueur * mix(0.30, 0.75, hash1(graine * 17.3)), 2.0, 9.0);
	float monte = haut * mix(0.45, 0.95, hash1(graine * 41.9));
	float bord = (bruit(p * 0.9 + graine) - 0.5) * 0.75 + (bruit(p * 3.1 + graine * 2.0) - 0.5) * 0.35;
	return couvert(mur, v, p, 1.0 - depuis / large - 0.75 * max(p.y, 0.0) / monte + bord, graine, w);
}

// Matière façon décor d'anime peint : taches douces, grain de pinceau, coulures sous les
// rebords des murs, usure des sols. Le tout s'efface avec la distance.
vec3 matiere_peinte(vec3 c, float dist, float feuilles) {
	float pres = 1.0 - smoothstep(25.0, 110.0, dist);
	if (pres <= 0.0) {
		return c;
	}
	bool mur = vertical > 0.5;
	// Coordonnées sur la surface : le long du mur (x + z) et en hauteur, ou au sol.
	vec2 p = mur ? vec2(pos_monde.x + pos_monde.z, pos_monde.y) : pos_monde.xz;
	// Les bruits sont recentrés et étirés vers [-1, 1] : leur moyenne reste près de 0,5.
	float taches = clamp((bruit3(p * 0.45) - 0.5) * 2.6, -1.0, 1.0);
	vec2 pt = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * p;
	float grain = (bruit(pt * 7.0) - 0.5) * 2.0;
	float touches = (bruit(mur ? vec2(p.x * 0.7, p.y * 3.5) : pt * vec2(0.8, 2.6)) - 0.5) * 2.0;
	float fin = 1.0 - smoothstep(8.0, 30.0, dist);
	float f = 1.0 + 0.10 * taches + 0.05 * grain * fin + 0.035 * touches;
	if (mur && feuilles < 0.5) {
		// Coulures verticales, comme le ruissellement de la pluie sous les rebords.
		float coulure = smoothstep(0.58, 0.80, bruit(vec2(p.x * 2.2, p.y * 0.18)));
		f -= 0.10 * coulure;
	} else if (!mur) {
		// Sol : zones d'usure plus sombres et reprises de teinte plus chaudes.
		float usure = smoothstep(0.2, 0.8, clamp((bruit3(p * 0.12 + 7.0) - 0.5) * 2.6, -1.0, 1.0));
		f -= 0.10 * usure;
		c = mix(c, c * vec3(1.06, 1.0, 0.90), smoothstep(0.55, 0.75, bruit(p * 0.3 + 3.0)) * 0.7);
		f += 0.07 * (hash2(floor(pt * 22.0)) - 0.5) * (1.0 - smoothstep(6.0, 18.0, dist));
	}
	// Légère variation de teinte (plus chaud ou plus froid) pour casser les aplats.
	float t = (bruit(p * 0.2 + 11.0) - 0.5) * 2.0;
	vec3 teinte = c * vec3(1.0 + 0.05 * t, 1.0, 1.0 - 0.05 * t);
	return mix(c, teinte * f, pres * matiere);
}

#ifdef SOLS
#include "gouttes.gdshaderinc"

// Le sol sous la pluie : il fonce, il luit quand on le regarde de biais, et dans les creux des flaques gardent un bout
// de ciel, la masse des maisons d'en face et, la nuit, leurs fenêtres étirées.
vec3 mouiller(vec3 c, vec3 p, float plat, float seuil, vec3 vers_oeil, float loin, float pixel, bool srgb) {
	float rase = 1.0 - clamp(vers_oeil.y, 0.0, 1.0);
	float soir = smoothstep(0.35, 1.0, nuit);
	vec3 ciel = mix(vec3(0.80, 0.85, 0.91), vec3(0.17, 0.20, 0.34), soir);
	vec3 murs = mix(vec3(0.50, 0.51, 0.56), vec3(0.09, 0.10, 0.19), soir);
	vec3 or = vec3(1.0, 0.76, 0.42);
	if (!srgb) {
		ciel = pow(ciel, vec3(1.5));
		murs = pow(murs, vec3(1.5));
		or = pow(or, vec3(1.5));
	}
	c *= vec3(0.68, 0.71, 0.77);
	c = mix(c, ciel, 0.34 * rase * rase * rase);
	float reste = 1.0 - smoothstep(70.0, 140.0, loin);
	if (matiere > 0.0 && plat > 0.0 && reste > 0.0) {
		float creux = 0.60 * bruit(p.xz * 0.19 + 5.0) + 0.30 * bruit(p.xz * 0.61 + 31.0) + 0.10 * bruit(p.xz * 2.3 + 3.0);
		float net = 0.005 + min(pixel * 0.12, 0.05);
		float flaque = smoothstep(seuil - net, seuil + net, creux) * plat * reste;
		if (flaque > 0.0) {
			// Là où va le regard une fois renvoyé par l'eau : en haut le ciel et ses nuages, au ras les maisons.
			vec2 vers = -vers_oeil.xz / max(length(vers_oeil.xz), 0.001);
			float azimut = atan(vers.y, vers.x);
			float haut = vers_oeil.y / max(length(vers_oeil.xz), 0.001);
			float toits = 0.34 + 0.34 * bruit(vec2(azimut * 5.0 + p.x * 0.03, p.z * 0.03)) + 0.10 * bruit(vec2(azimut * 23.0, 7.0));
			float nuee = smoothstep(0.50, 0.53, bruit((p.xz + vers * 9.0 / max(haut, 0.1)) * 0.07));
			vec3 vu = ciel * mix(0.88, 1.06, nuee);
			float mur = smoothstep(-0.03, 0.03, toits - haut);
			vu = mix(vu, murs, mur * 0.85);
			if (soir > 0.0) {
				// Les fenêtres allumées : des traînées dorées, étroites, que les rides de l'eau découpent.
				float a = azimut * 34.0 + 0.9 * bruit(p.xz * 2.7);
				float quel = hash1(floor(a) + floor(p.x * 0.05) * 7.0);
				float large = 0.14 + 0.16 * fract(quel * 17.0);
				float trainee = step(0.52, quel) * (1.0 - smoothstep(large * 0.5, large, abs(fract(a) - 0.5)));
				trainee *= 0.35 + 0.65 * smoothstep(0.36, 0.60, bruit(vec2(floor(a) * 3.7, 26.0 * haut / (0.25 + haut) + p.z * 1.9)));
				vu = mix(vu, or, trainee * mur * soir * 0.72 * smoothstep(0.03, 0.10, haut) * (1.0 - smoothstep(toits - 0.20, toits - 0.04, haut)));
			}
			vec3 eau = mix(c * 0.72, vu, 0.42 + 0.50 * rase);
			float pres = 1.0 - smoothstep(6.0, 15.0, loin);
			if (pres > 0.0) {
				eau = mix(eau, mix(ciel, vec3(1.0), 0.25), ronds(p.xz, pixel) * pres * 0.55);
			}
			// Au bord, un trait plus sombre puis l'eau : le contour d'une flaque dessinée.
			eau *= 1.0 - 0.25 * (1.0 - smoothstep(seuil + 0.007, seuil + 0.007 + net * 2.0, creux));
			c = mix(c, eau, flaque);
		}
	}
	return c;
}

// Mur en moellons de schiste : pierres irrégulières et joints clairs. px : la taille d'un pixel, en mètres.
vec3 moellon(vec2 p, float graine, vec2 px) {
	vec2 q = vec2(p.x / 0.44, p.y / 0.25);
	float rang = floor(q.y);
	q.x = (q.x + hash1(rang * 1.3 + graine) * 0.9) * (0.86 + 0.28 * hash1(rang * 2.7 + graine));
	float t = hash2(floor(q) + graine);
	vec3 pierre = mix(vec3(0.47, 0.43, 0.46), vec3(0.62, 0.56, 0.50), t);
	pierre = mix(pierre, vec3(0.72, 0.66, 0.57), step(0.88, t));
	// Chaque pierre prend la lumière par le haut.
	pierre *= 0.95 + 0.10 * smoothstep(0.2, 0.9, fract(q.y));
	vec2 w = px / vec2(0.44, 0.25);
	float joint = clamp(traits(q.x, 0.07, w.x) + traits(q.y, 0.12, w.y), 0.0, 1.0);
	vec3 mur = mix(pierre, vec3(0.73, 0.68, 0.60), joint * 0.75);
	return mix(vec3(0.585, 0.535, 0.500), mur, 1.0 - smoothstep(0.35, 1.1, max(w.x, w.y)));
}

// Pierre de taille : des blocs calés sur `pas` (longueur, hauteur), un rang sur deux décalé.
vec3 taille(vec2 p, vec3 c, vec2 pas, float graine, vec2 px) {
	vec2 b = p / pas;
	vec2 w = px / pas;
	b.x += 0.5 * mod(floor(b.y), 2.0);
	c *= mix(1.0, 0.93 + 0.12 * hash2(floor(b) + graine), 1.0 - smoothstep(0.4, 1.4, w.y));
	return c * (1.0 - 0.24 * clamp(traits(b.x, 0.035, w.x) + traits(b.y, 0.07, w.y), 0.0, 1.0));
}

// Un mur de jardin sous son chaperon. `p` : le long du mur, et la hauteur depuis le sol ; `haut` : celle du faîte.
vec3 cloture(vec2 p, vec3 c, float haut, bool en_blocs, float graine, vec2 px) {
	float sous = haut - p.y;
	float w = max(px.x, px.y);
	if (sous < 0.13) {
		return c * (1.04 - 0.22 * traits(p.x / 0.7, 0.03, px.x / 0.7));
	}
	float sorte = en_blocs ? 0.7 : hash1(graine * 12.7);
	vec3 mur;
	if (sorte < 0.58) {
		mur = moellon(p, graine, px) * vec3(1.04, 1.02, 1.0);
	} else if (sorte < 0.82) {
		mur = taille(p, c * 0.95, haut < 1.3 ? vec2(0.58, 0.29) : vec2(0.74, 0.36), graine, px);
	} else {
		// Un enduit qui s'écaille : les pierres reparaissent par plaques.
		float a = 0.62 * bruit(p * vec2(0.55, 0.8) + graine) + 0.38 * bruit(p * 2.9 + graine);
		mur = mix(c * 0.97, moellon(p, graine, px), smoothstep(0.575, 0.59, a));
		mur *= 1.0 - 0.30 * smoothstep(0.545, 0.575, a) * (1.0 - smoothstep(0.575, 0.59, a));
	}
	mur *= mix(0.74, 1.0, smoothstep(0.17, 0.21, sous));
	// La mousse et l'humidité, au pied.
	float mousse = p.y + (bruit(p * vec2(1.3, 2.0) + graine) - 0.5) * 0.55;
	mur = mix(mur, mur * vec3(0.70, 0.82, 0.62), (1.0 - smoothstep(0.16, 0.24, mousse)) * step(0.7, haut));
	if (haut > 1.5 && hash1(graine * 29.3) > 0.70) {
		// Le lierre du jardin d'à côté déborde du faîte et retombe par paquets.
		float paquet = smoothstep(0.50, 0.70, bruit(vec2(p.x * 0.13 + graine * 3.1, 5.0)));
		float chute = paquet * (0.25 + 1.7 * bruit(vec2(p.x * 1.15, graine)));
		mur = couvert(mur, TON(vec3(0.36, 0.55, 0.25)), p, chute - sous + (bruit(p * 3.1) - 0.5) * 0.3 - 0.2, graine, w);
	}
	return mur;
}

// Falaise de schiste : des bancs inclinés, cassés en blocs, chacun avec sa teinte et son éclairage. Tout est
// compté dans l'espace, pas sur la surface : rien ne s'étire, et deux triangles voisins se raccordent.
vec3 falaise(vec3 p, vec3 c, float px, inout vec3 normale) {
	vec3 q = p;
	q += (vec3(bruit(p.xz * 0.13), bruit(p.xy * 0.11 + 5.0), bruit(p.zy * 0.13 + 9.0)) - 0.5) * vec3(3.4, 2.2, 3.4);
	float banc = dot(q, vec3(0.30, 0.93, 0.21));
	banc += 0.30 * sin(banc * 2.3) + 0.16 * sin(banc * 5.1 + 1.0);
	float x = dot(q, vec3(0.83, -0.22, 0.51));
	float z = dot(q, vec3(-0.52, 0.02, 0.85));
	// Les grands pans d'abord, puis les blocs qui les composent.
	vec3 grand = floor(vec3(x / 5.2 + 0.5 * floor(banc / 3.1), banc / 3.1, z / 5.2));
	vec3 g = vec3(hash3(grand), hash3(grand + 31.0), hash3(grand + 67.0));
	float rang = floor(banc / 0.85);
	vec3 petit = vec3(x / (1.3 + 1.5 * hash1(rang * 3.1)) + hash1(rang * 1.7) * 3.0, banc / 0.85, z / 2.1 + hash1(rang * 2.3) * 3.0);
	vec3 h = vec3(hash3(floor(petit)), hash3(floor(petit) + 17.0), hash3(floor(petit) + 43.0));
	float net = 1.0 - smoothstep(0.18, 0.75, px);
	float net_loin = 1.0 - smoothstep(0.9, 3.5, px);
	normale = normalize(normale + (g - 0.5) * 0.75 * net_loin + (h - 0.5) * vec3(0.55, 0.40, 0.55) * net);
	vec3 res = c * mix(1.0, 0.86 + 0.24 * g.x, net_loin) * mix(1.0, 0.88 + 0.22 * h.x, net);
	res = mix(res, res * vec3(1.10, 1.02, 0.90), step(0.72, h.y) * net);
	// Les fissures sombres entre les blocs, et l'arête claire du dessus de chaque banc.
	vec3 f = fract(petit);
	float w = px * 1.2;
	float fissure = max(max(1.0 - smoothstep(0.0, 0.035 + w, f.x), 1.0 - smoothstep(0.0, 0.05 + w * 1.2, f.y)), (1.0 - smoothstep(0.0, 0.03 + w, f.z)) * 0.7);
	res *= 1.0 - 0.34 * fissure * net;
	res *= 1.0 + 0.13 * smoothstep(0.80, 0.90, f.y) * net;
	// L'herbe et la mousse s'accrochent où ce n'est pas trop raide.
	float plat = smoothstep(0.66, 0.80, normale_monde.y + (bruit(p.xz * 0.9) - 0.5) * 0.35);
	return mix(res, vec3(0.40, 0.52, 0.30) * (0.85 + 0.3 * h.z), plat * 0.85);
}

// La chaussée : reprises de bitume, fissures, plaques d'égout. p en mètres, px la taille d'un pixel.
vec3 chaussee(vec2 p, vec3 c, float px) {
	float net = 1.0 - smoothstep(0.06, 0.30, px);
	vec3 res = c * (0.97 + 0.05 * mix(0.5, hash2(floor(p * 6.0)), 1.0 - smoothstep(0.05, 0.2, px)));
	if (net <= 0.0) {
		return res;
	}
	vec2 t = mat2(vec2(0.82, 0.57), vec2(-0.57, 0.82)) * p;
	// Des rectangles de bitume plus frais, cernés d'un joint noir.
	vec2 q = t / vec2(11.0, 8.0);
	vec2 k = floor(q);
	float h = hash2(k);
	if (h > 0.62) {
		vec2 taille = vec2(1.0 + 3.6 * hash2(k + 3.0), 0.7 + 1.6 * hash2(k + 7.0));
		vec2 ici = abs((fract(q) - 0.5) * vec2(11.0, 8.0) - (vec2(hash2(k + 11.0), hash2(k + 13.0)) - 0.5) * 4.0) - taille;
		float dehors = max(ici.x, ici.y);
		res *= mix(1.0, h > 0.82 ? 0.90 : 1.05, (1.0 - smoothstep(-px, px, dehors)) * net);
		res *= 1.0 - 0.16 * (1.0 - smoothstep(0.03, 0.05 + px, abs(dehors))) * net;
	}
	// Des fissures : là où un bruit passe par son milieu, par endroits seulement.
	float b = bruit(t * 0.55) + 0.35 * bruit(t * 1.9 + 7.0);
	res *= 1.0 - 0.20 * (1.0 - smoothstep(0.006, 0.014 + px * 0.6, abs(b - 0.67))) * smoothstep(0.56, 0.70, bruit(t * 0.11 + 3.0)) * net;
	// Une plaque de fonte de temps en temps.
	vec2 m = p / vec2(23.0, 19.0);
	vec2 km = floor(m);
	vec2 o = (fract(m) - 0.5) * vec2(23.0, 19.0) - (vec2(hash2(km + 5.0), hash2(km + 9.0)) - 0.5) * 12.0;
	float r = length(o);
	if (r < 0.46 && hash2(km + 21.0) > 0.35) {
		float fonte = 1.0 - smoothstep(0.34 - px, 0.34 + px, r);
		vec2 damier = abs(fract(vec2(o.x + o.y, o.x - o.y) * 9.0) - 0.5);
		vec3 metal = vec3(0.36, 0.38, 0.42) * (0.92 + 0.22 * step(0.3, max(damier.x, damier.y)) * step(r, 0.27));
		metal *= 1.0 - 0.3 * (1.0 - smoothstep(0.012, 0.02 + px, abs(r - 0.29)));
		res = mix(res * mix(1.0, 0.80, 1.0 - smoothstep(0.38, 0.46, r)), metal, fonte * net);
	}
	return res;
}

// Le bord d'un trottoir : un caniveau de petits pavés, la face de la pierre dans l'ombre, puis son dessus clair, en
// blocs d'un mètre. `d` : la distance au bord de la chaussée (négative dessus) ; `u` : la place le long du trottoir.
vec3 bordure(float d, float u, vec3 c, float px) {
	float net = 1.0 - smoothstep(0.05, 0.22, px);
	vec3 pierre = c * vec3(0.88, 0.85, 0.81);
	vec3 dessus = pierre * (0.95 + 0.09 * mix(0.5, hash1(floor(u / 0.95) * 1.7), net));
	dessus *= (1.0 - 0.34 * traits(u / 0.95, 0.028, px / 0.95)) * (1.0 + 0.08 * (1.0 - smoothstep(0.08, 0.10, d)));
	dessus *= 1.0 - 0.24 * smoothstep(0.190, 0.205, d) * net;
	vec2 q = vec2(u / 0.21, (d + 0.34) / 0.17);
	q.x += 0.5 * mod(floor(q.y), 2.0);
	vec3 creux = c * vec3(0.29, 0.31, 0.37) * (0.90 + 0.22 * mix(0.5, hash2(floor(q)), net));
	creux *= 1.0 - 0.32 * max(traits(q.x, 0.10, px / 0.21), traits(q.y, 0.12, px / 0.17));
	creux *= 1.0 - 0.20 * smoothstep(-0.20, -0.02, d);
	vec3 face = c * vec3(0.46, 0.46, 0.54);
	return mix(mix(creux, face, smoothstep(-0.5 * px, 0.5 * px, d)), dessus, smoothstep(0.065 - 0.5 * px, 0.065 + 0.5 * px, d));
}

// Le dallage des trottoirs et des places : des dalles de tons voisins, un rang de pavés foncés tous les sept
// mètres environ, un carreau de petits pavés sur cinq.
vec3 dallage(vec2 p, vec3 c, float px) {
	float net = 1.0 - smoothstep(0.10, 0.45, px);
	if (net <= 0.0) {
		return c * 0.985;
	}
	vec2 q = p / 0.55;
	vec2 grand = floor(q / 13.0);
	vec2 place = q - grand * 13.0;
	float w = px / 0.55;
	float bord = max(step(place.x, 1.0), step(place.y, 1.0));
	float menu = step(0.80, hash2(grand + 2.0)) * (1.0 - bord);
	vec3 res;
	if (bord + menu > 0.5) {
		vec2 s = q * (menu > 0.5 ? 3.0 : 2.0);
		s.x += 0.5 * mod(floor(s.y), 2.0);
		float joint = clamp(traits(s.x, 0.14, w * 3.0) + traits(s.y, 0.14, w * 3.0), 0.0, 1.0);
		float ton = hash2(floor(s));
		res = c * (bord > 0.5 ? vec3(0.80, 0.79, 0.82) : vec3(0.90, 0.88, 0.88)) * mix(1.0, 0.88 + 0.24 * ton, 1.0 - smoothstep(0.3, 1.0, w * 3.0)) * (1.0 - 0.20 * joint);
	} else {
		q.x += 0.5 * mod(floor(q.y), 2.0);
		float ton = hash2(floor(q));
		float joint = clamp(traits(q.x, 0.05, w) + traits(q.y, 0.05, w), 0.0, 1.0);
		res = c * (0.94 + 0.10 * ton) * (1.0 - 0.20 * joint);
		res = mix(res, res * vec3(0.95, 0.97, 1.03), step(0.7, fract(ton * 7.3)));
	}
	return mix(c * 0.985, res, net);
}

// Pelouse : un vert moins criard, des plages d'ombre et de soleil, des touffes et des brins de près.
vec3 pelouse(vec2 p, vec3 c, float px, float dist) {
	c = mix(vec3(dot(c, vec3(0.32, 0.53, 0.15))), c, OUTPUT_IS_SRGB ? 0.66 : 0.80) * vec3(1.04, 0.96, 0.98);
	vec2 t = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * p;
	float plage = smoothstep(0.42, 0.52, bruit3(p * 0.16 + 5.0));
	c *= mix(vec3(0.86, 0.91, 0.92), vec3(1.05, 1.03, 0.93), plage);
	float pres = 1.0 - smoothstep(14.0, 45.0, dist);
	if (pres > 0.0) {
		float touffe = bruit(t * 2.3) * 0.6 + bruit(t * 5.1 + 3.0) * 0.4;
		c *= 1.0 + pres * (0.13 * smoothstep(0.54, 0.60, touffe) - 0.12 * smoothstep(0.42, 0.36, touffe));
		// Des brins : de courts traits penchés, clairs sur les touffes.
		vec2 b = vec2(t.x * 26.0 + t.y * 6.0, t.y * 7.0);
		b.y += hash1(floor(b.x)) * 5.0;
		float brin = step(0.60, hash2(floor(b))) * (1.0 - smoothstep(0.02, 0.05, px));
		c *= 1.0 + 0.10 * brin * smoothstep(0.42, 0.56, touffe) * (1.0 - smoothstep(6.0, 16.0, dist));
	}
	return c;
}

// Un champ en rangs. vers : leur direction, mesurée sur la photo aérienne (outils/ign/campagne.py) ; sorte : 0 blé
// mûr, 1 maïs, 2 tournesols, 3 planches de légumes, 4 foin, 5 vigne, 6 terre labourée, 7 verger. Les rangs de la vigne
// et du verger passent exactement sous leurs feuillages.
vec3 champ(vec2 p, vec3 c, float vers, int sorte, float px, float dist) {
	float le_long = dot(p, vec2(cos(vers), sin(vers)));
	float travers = dot(p, vec2(-sin(vers), cos(vers)));
	vec3 terre = TON(vec3(0.68, 0.55, 0.40));
	// Des plages où tout a mieux poussé, étirées dans le sens du travail.
	c *= mix(0.93, 1.05, smoothstep(0.42, 0.54, bruit3(vec2(le_long * 0.02, travers * 0.05) + 11.0)));
	if (sorte == 4 || sorte == 7) {
		c = pelouse(p, c, px, dist);
	}
	float pas = sorte == 0 ? 0.36 : (sorte < 3 ? 0.8 : (sorte == 3 ? 1.6 : (sorte == 4 ? 5.0 : (sorte == 5 ? 2.0 : (sorte == 6 ? 0.7 : 4.0)))));
	float rang = floor(travers / pas);
	float loin_du_rang = abs(fract(travers / pas) - 0.5) * 2.0;         // 0 sur le rang, 1 entre deux
	float w = px / pas;
	float net = 1.0 - smoothstep(0.25, 0.6, w);
	if (sorte == 4) {
		// Le foin : une bande claire, une bande foncée, comme la faucheuse les laisse.
		return c * mix(1.0, mod(rang, 2.0) < 0.5 ? 0.95 : 1.05, net);
	}
	if (sorte == 0) {
		c *= mix(1.0, 0.89 + 0.20 * smoothstep(0.75, 0.35, loin_du_rang), net);
		// Le blé couché par le vent, puis les deux roues du tracteur, tous les vingt-quatre mètres.
		c *= 1.0 - 0.10 * smoothstep(0.60, 0.66, bruit(vec2(le_long * 0.10, travers * 0.45)));
		float roue = abs(abs(fract(travers / 24.0) - 0.5) * 24.0 - 0.95);
		return mix(c, terre * 0.92, 0.65 * (1.0 - smoothstep(0.20 - 0.5 * px, 0.20 + 0.5 * px, roue)) * (1.0 - smoothstep(0.4, 1.6, px)));
	}
	float bord = sorte == 3 ? 0.76 : (sorte == 5 ? 0.36 : (sorte == 7 ? 0.30 : 0.66));   // la part du rang
	vec3 entre = terre;
	if (sorte == 1) {
		entre = c * vec3(0.55, 0.56, 0.60);
	} else if (sorte == 2) {
		entre = TON(vec3(0.38, 0.56, 0.26));
	} else if (sorte == 3) {
		// Des planches de salades, de choux et de poireaux ; de loin en loin, une planche au repos.
		float quoi = hash1(floor(rang / 5.0) + 7.0);
		c = quoi < 0.35 ? c : (quoi < 0.60 ? c * vec3(0.72, 0.86, 1.05) : (quoi < 0.78 ? c * vec3(1.10, 0.62, 0.95) : (quoi < 0.88 ? terre : c * vec3(1.12, 1.10, 0.75))));
	} else if (sorte == 6) {
		entre = c * 0.82;
	} else if (sorte == 5 || sorte == 7) {
		// Sous la vigne et les fruitiers, la terre est nue ; l'herbe pousse entre les rangs.
		entre = c;
		c = mix(terre, c, sorte == 5 ? 0.0 : 0.35);
	}
	// De près, chaque pied se devine.
	float pied = 1.0 - smoothstep(0.06, 0.22, px);
	c *= 1.0 + 0.16 * pied * (hash2(vec2(floor(le_long / (sorte == 3 ? 0.38 : 0.26)), rang * 3.0 + floor(loin_du_rang * 2.0))) - 0.5);
	return mix(mix(entre, c, bord), mix(c, entre, smoothstep(bord - w, bord + w, loin_du_rang)), net);
}
#endif

#ifdef MURS
vec3 vitre(vec2 p, float g) {
	// Verre façon anime : dégradé bleu et reflet en diagonale.
	vec3 bas = vec3(0.22, 0.33, 0.52);
	vec3 haut = vec3(0.55, 0.72, 0.90);
	vec3 c = mix(bas, haut, clamp(p.y, 0.0, 1.0));
	float d = fract((p.x * 0.8 + p.y) * 1.3 + g);
	float reflet = step(0.55, d) * step(d, 0.72);
	return mix(c, vec3(0.88, 0.95, 1.0), reflet * 0.75);
}

// Une ouverture creusée dans le mur. p : la place regardée sur la façade, a et b : les coins de l'ouverture,
// fuite : de combien le regard glisse par mètre d'enfoncement (tout en mètres). Rend la place sur le fond ;
// `joue` dit ce que le regard rencontre avant : 0 rien, 1 un côté, 2 le linteau, 3 l'appui.
vec2 creuser(vec2 p, vec2 a, vec2 b, vec2 fuite, float creux, out int joue) {
	vec2 q = p + fuite * creux;
	joue = q.y > b.y ? 2 : (q.y < a.y ? 3 : 0);
	if (q.x < a.x || q.x > b.x) {
		float tx = ((q.x < a.x ? a.x : b.x) - p.x) / fuite.x;
		float ty = joue == 0 ? 1000.0 : ((joue == 2 ? b.y : a.y) - p.y) / fuite.y;
		joue = tx < ty ? 1 : joue;
	}
	return clamp(q, a, b);
}

// La couleur de cette joue : le côté clair ou sombre, le dessous du linteau à l'ombre, l'appui au soleil.
vec3 embrasure(vec3 c, int joue, float vers) {
	return joue == 1 ? c * (vers > 0.0 ? 0.90 : 0.70) : (joue == 2 ? c * 0.58 : c * 1.05);
}

// La pièce qu'on devine derrière une vitre. p : la place sur la vitre, taille : la pièce vue de face.
vec3 piece(vec2 p, vec2 taille, float fond, vec2 fuite, float g, bool allume) {
	vec2 f = vec2(abs(fuite.x) < 0.001 ? 0.001 : fuite.x, abs(fuite.y) < 0.001 ? 0.001 : fuite.y);
	vec2 t = (mix(vec2(0.0), taille, step(vec2(0.0), f)) - p) / f;
	float s = min(fond, min(t.x, t.y));
	vec2 q = p + f * s;
	float k = hash1(g * 17.3);
	vec3 mur = k < 0.3 ? vec3(0.88, 0.79, 0.64) : (k < 0.55 ? vec3(0.66, 0.74, 0.66) : (k < 0.8 ? vec3(0.84, 0.64, 0.54) : vec3(0.60, 0.68, 0.80)));
	vec3 res;
	if (s >= fond) {
		// Au fond : une armoire ou une bibliothèque, un cadre au mur.
		float x = q.x / taille.x;
		float y = q.y / taille.y;
		float m = 0.12 + 0.45 * hash1(g * 5.7);
		res = mur;
		if (x > m && x < m + 0.30 && y < 0.62) {
			res = vec3(0.44, 0.29, 0.20) * (0.8 + 0.4 * step(0.12, fract(y * 7.0)) * step(0.10, fract(x * 14.0)));
		} else if (abs(x - fract(m + 0.62)) < 0.09 && abs(y - 0.60) < 0.10) {
			res = abs(x - fract(m + 0.62)) < 0.072 && abs(y - 0.60) < 0.075 ? mix(vec3(0.36, 0.56, 0.62), vec3(0.80, 0.50, 0.38), k) : vec3(0.80, 0.64, 0.34);
		}
	} else if (t.y < t.x) {
		// Le plafond et son lustre, ou le plancher.
		res = f.y > 0.0 ? mix(vec3(0.93, 0.91, 0.86), vec3(1.25, 1.15, 0.92), allume ? 1.0 - smoothstep(0.25, 0.9, length(vec2(q.x - taille.x * 0.5, s - fond * 0.5))) : 0.0) : vec3(0.52, 0.37, 0.26);
	} else {
		res = mur * 0.80;
	}
	return res * mix(1.0, 0.72, s / fond);
}

// Un mur se partage en étages entiers sous sa corniche : la même règle que `hauteur_etage` dans constructeur_ville.gd. Les
// 0,0013 : les hauteurs sont des centimètres entiers, qui tomberaient sinon pile sur un seuil (les fenêtres scintillaient).
float hauteur_etage(int famille, int epoque, int graine, float haut, bool commerce) {
	float voulu = famille == 1 ? 2.7 : (famille == 3 ? 3.4 : (famille == 4 ? 4.3 : (famille == 7 ? 2.8 : (epoque >= 2 ? 2.7 : 3.0 + 0.1 * float(graine % 4)))));
	float nb = floor((haut - 0.25) / voulu + 0.4513);
	if (commerce) {
		nb = min(nb, floor((haut - 0.25) / 3.16 + 0.0013));
	}
	return min((haut - 0.25) / max(nb, 1.0), voulu * 1.25);
}

// Un hangar : bardage nervuré, soubassement de parpaings, portes sectionnelles, jours hauts et bandeau de rive.
vec3 hangar(vec2 p, float longueur, float haut, float graine, vec3 c, vec2 px) {
	float nerv = traits(p.x / 0.34, 0.36, px.x / 0.34);
	vec3 res = c * (1.0 - 0.13 * nerv);
	float n = max(floor(longueur / 8.5), 1.0);
	float pas = longueur / n;
	float idx = floor(p.x / pas);
	float dx = abs(p.x - (idx + 0.5) * pas);
	float g = hash1(graine * 3.7 + idx * 5.3);
	vec3 rive = hash1(graine * 9.7) > 0.5 ? c * 0.62 : mix(vec3(0.22, 0.40, 0.58), vec3(0.72, 0.28, 0.24), step(0.5, hash1(graine * 4.9)));
	if (p.y > haut - 0.55) {
		return rive * (p.y > haut - 0.08 ? 1.12 : 1.0);
	}
	float hp = min(3.9, haut - 1.1);
	if (longueur > 7.0 && g > 0.52 && dx < 1.9 && p.y < hp) {
		// Porte sectionnelle à lames, son hublot et son cadre.
		if (dx > 1.78 || p.y > hp - 0.12) {
			return rive * 0.9;
		}
		vec3 porte = hash1(g * 17.0) > 0.5 ? vec3(0.90, 0.91, 0.90) : c * 0.80;
		float lame = fract(p.y / 0.62);
		if (abs(floor(p.y / 0.62) - 2.0) < 0.5 && abs(fract(dx / 0.62) - 0.5) < 0.32 && abs(lame - 0.5) < 0.26) {
			return vitre(vec2(fract(dx / 0.62), lame), g);
		}
		return porte * (1.0 - 0.15 * traits(p.y / 0.62, 0.07, px.y / 0.62));
	}
	if (p.y < 0.9) {
		vec2 b = p / vec2(0.5, 0.225);
		b.x += 0.5 * mod(floor(b.y), 2.0);
		return vec3(0.76, 0.75, 0.72) * (1.0 - 0.12 * clamp(traits(b.x, 0.05, px.x / 0.5) + traits(b.y, 0.09, px.y / 0.225), 0.0, 1.0));
	}
	if (g < 0.40 && haut > 4.2 && p.y > haut - 1.75 && p.y < haut - 0.95 && dx < pas * 0.40) {
		// Des jours en polycarbonate, sous la rive.
		return vec3(0.74, 0.84, 0.88) * (1.0 - 0.14 * traits(p.x / 1.1, 0.06, px.x / 1.1));
	}
	return res;
}

// Barre d'habitation des années 60 : fenêtres à volets roulants, loggias habitées, cages d'escalier.
// p : place dans la travée (0 à 1), lieu : numéro de travée et d'étage. Rend la couleur, et dans .a
// ce qui s'allume la nuit.
vec4 barre(vec2 p, vec2 lieu, float travees, float graine, vec3 c, vec2 px, vec2 glisse) {
	float genre = floor(hash1(graine * 27.1) * 3.0);
	float kt = hash1(graine * 8.3);
	vec3 touche = kt < 0.25 ? vec3(0.95, 0.66, 0.40) : (kt < 0.5 ? vec3(0.44, 0.68, 0.74) : (kt < 0.75 ? vec3(0.88, 0.50, 0.46) : vec3(0.64, 0.74, 0.48)));
	float g = hash2(lieu + graine * 1.7);
	vec3 res = c * (1.0 - 0.16 * max(1.0 - smoothstep(0.02, 0.025 + px.y, p.y), 1.0 - smoothstep(0.01, 0.012 + px.x, p.x)));
	float feu = 0.0;
	bool allume = hash1(g * 7.7 + graine) > 0.45;
	vec3 lampe = LAMPE * (0.8 + 0.3 * hash1(g * 3.1));
	bool escalier = travees >= 4.0 && mod(lieu.x, 6.0) == 2.0;
	bool loggia = !escalier && lieu.y >= 1.0 && (genre == 2.0 || (genre == 1.0 && mod(lieu.x, 2.0) < 0.5));
	if (escalier) {
		if (lieu.y < 1.0) {
			// Entrée : auvent de béton, porte vitrée, rangée de boîtes aux lettres.
			if (p.y > 0.80 && p.y < 0.88) {
				res = c * 0.70;
			} else if (abs(p.x - 0.5) < 0.30 && p.y < 0.76) {
				res = abs(abs(p.x - 0.5) - 0.15) < 0.125 && p.y > 0.05 && p.y < 0.72 ? mix(vitre(vec2(p.x * 2.0, p.y), g), lampe, nuit * 0.8) : touche * 0.7;
				feu = 1.0;
			} else if (p.x > 0.84 && p.x < 0.96 && p.y > 0.34 && p.y < 0.56) {
				res = vec3(0.66, 0.68, 0.70) * (1.0 - 0.15 * traits(p.y * 18.0, 0.12, px.y * 18.0));
			}
		} else {
			// Pavés de verre de la cage d'escalier.
			res = touche;
			if (abs(p.x - 0.5) < 0.2) {
				float trame = max(traits(p.x * 12.0, 0.14, px.x * 12.0), traits(p.y * 11.0, 0.14, px.y * 11.0));
				res = vec3(0.70, 0.82, 0.86) * (1.0 - 0.16 * trame);
				res = mix(res, vec3(1.0, 0.86, 0.60), nuit * 0.6);
				feu = 0.7;
			}
		}
	} else if (loggia && dans_boite(p, vec2(0.05, 0.03), vec2(0.95, 0.93))) {
		// La loggia est un vrai creux : on voit ses joues, son plafond, puis la baie du fond.
		int joue;
		vec2 q = creuser(p, vec2(0.05, 0.03), vec2(0.95, 0.93), glisse, 1.1, joue);
		res = joue == 0 ? c * 0.60 : (joue == 1 ? c * (glisse.x > 0.0 ? 0.80 : 0.62) : c * 0.50);
		if (joue == 0 && q.x > 0.2 && q.x < 0.8 && q.y < 0.84) {
			res = vitre(vec2(fract(q.x * 3.3), q.y), g) * 0.72;
			res = mix(res, allume ? lampe : res * 0.25, nuit);
			feu = allume ? 1.0 : 0.0;
		}
		if (g > 0.72 && p.y > 0.50 && p.y < 0.74 - 0.05 * hash1(floor(p.x * 7.0) + g * 90.0) && fract(p.x * 7.0) > 0.14) {
			// Du linge qui sèche.
			float kl = hash1(floor(p.x * 7.0) * 3.3 + g * 40.0);
			res = kl < 0.3 ? vec3(0.96, 0.95, 0.92) : (kl < 0.55 ? vec3(0.90, 0.42, 0.42) : (kl < 0.8 ? vec3(0.42, 0.62, 0.82) : vec3(0.97, 0.80, 0.42)));
			feu = 0.0;
		}
		if (p.y < 0.36) {
			// Garde-corps : panneau de couleur ou barreaux.
			bool plein = hash1(graine * 9.1) > 0.35;
			float barreau = plein || p.y > 0.33 ? 1.0 : traits(p.x * 16.0, 0.22, px.x * 16.0);
			res = mix(res, plein ? touche * (p.y > 0.33 ? 0.82 : 1.0) : vec3(0.90, 0.90, 0.88), barreau);
			feu *= 1.0 - barreau;
		} else if (g < 0.22 && p.y < 0.43 + 0.05 * hash1(floor(p.x * 13.0) + g * 50.0)) {
			res = mix(vec3(0.34, 0.54, 0.32), vec3(0.90, 0.44, 0.48), step(0.72, hash1(floor(p.x * 26.0) + g * 70.0)));
			feu = 0.0;
		}
	} else if (!loggia) {
		if (genre == 0.0 && mod(lieu.x, 3.0) == 1.0 && lieu.y >= 1.0) {
			res = mix(res, touche, 0.85);
		}
		float large = lieu.y < 1.0 ? 0.18 : 0.27;
		if (abs(p.x - 0.5) < large && p.y > 0.31 && p.y < 0.82) {
			int joue;
			vec2 q = creuser(p, vec2(0.5 - large, 0.31), vec2(0.5 + large, 0.82), glisse, 0.14, joue);
			float dx = abs(q.x - 0.5);
			// Le volet roulant est plus ou moins baissé.
			float baisse = g < 0.16 ? 0.0 : (g < 0.45 ? 0.66 - 0.3 * hash1(g * 21.0) : 1.0);
			float yv = (q.y - 0.31) / 0.51;
			if (joue != 0) {
				res = embrasure(c, joue, glisse.x);
			} else if (yv > baisse) {
				res = vec3(0.93, 0.92, 0.88) * (1.0 - 0.12 * traits(yv * 13.0, 0.25, px.y * 26.0));
			} else if (dx > large - 0.03 || dx < 0.014 || yv < 0.07 || yv > 0.94) {
				res = vec3(0.97, 0.97, 0.96);
			} else {
				res = vitre(vec2(q.x * 2.0, yv), g);
				if (g > 0.6 && dx > large * (0.9 - 0.45 * yv)) {
					res = mix(res, vec3(0.97, 0.94, 0.88), 0.8);
				}
				res = mix(res, allume ? lampe : res * 0.25, nuit);
				feu = allume ? 1.0 : 0.0;
			}
		} else if (abs(p.x - 0.5) < large + 0.03 && p.y > 0.27 && p.y <= 0.31) {
			res = c * (p.y > 0.295 ? 1.06 : 0.78);
		}
	}
	return vec4(res, feu);
}

#include "vitrines.gdshaderinc"
#ifdef MASURE
#include "masure.gdshaderinc"
#endif
#endif

#ifdef PERSO
#include "perso.gdshaderinc"
#endif
#ifdef VEHICULE
#include "vehicule.gdshaderinc"
#endif

void vertex() {
	// Le code du mur est transmis sans interpolation : interpolé, il perdait en
	// précision sur les murs vus de biais et les détails se mélangeaient.
	code_plat = UV2.x;
	pos_monde = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	niveau = niveau_sol;
#ifdef MURS
	niveau = avec_niveau ? CUSTOM0.w : niveau_sol;
	sol_mur = vec3(avec_niveau ? CUSTOM1.xy : vec2(0.0), UV2.y);
	int sorte = int(UV2.x + 0.25) % 256;
	if (avec_niveau && !IN_SHADOW_PASS && (sorte == 28 || sorte == 48)) {
		// À quelques centimètres de leur mur : de loin, les deux se mélangeraient. On les tire un peu vers l'œil.
		VERTEX = mix(VERTEX, CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz, 0.0008);
	}
#endif
	normale_monde = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
#ifdef FEUILLES
	code_plat = 0.0;
	feuillage = UV.x;
	espece = floor(UV.y + 0.01);
	nuance = UV.y - espece;
	carte = UV2;
	// Chaque arbre a sa teinte, que seul son feuillage prend.
	if (UV.x > 0.5 && COLOR.a > 0.95) {
		COLOR.rgb *= INSTANCE_CUSTOM.rgb;
	}
	if (OUTPUT_IS_SRGB) {
		// Le rendu des téléphones montre les couleurs sans les convertir : les verts y viraient au noir.
		COLOR.rgb = pow(COLOR.rgb, vec3(0.78));
	}
	vec3 base = MODEL_MATRIX[3].xyz;
	bool volante = UV.x > 7.5;
	if ((UV.x > 1.5 && UV.x < 5.5) || volante) {
		// Un bouquet de feuilles : un carré tourné vers l'œil, qui frémit.
		int coin = int(UV.x + 0.5) - (volante ? 8 : 2);
		carte = (vec2(mod(espece, 4.0), floor(espece * 0.25)) + vec2(coin == 1 || coin == 2 ? 1.0 : 0.0, coin >= 2 ? 0.0 : 1.0)) * vec2(0.25, 0.5);
		vec2 o = UV2 + vec2(-UV2.y, UV2.x) * vent * 0.08 * sin(TIME * 2.3 + dot(VERTEX, vec3(2.1, 3.3, 2.7)) + base.x);
		if (volante) {
			// Elle se détache, tournoie et dérive avec le vent, puis recommence.
			feuillage = 2.0;
			float phase = INSTANCE_CUSTOM.a;
			float t = fract(TIME * (0.09 + 0.03 * fract(phase * 7.3)) + phase);
			float tour = t * 21.0 + phase * 40.0;
			o = mat2(vec2(cos(tour * 0.6), sin(tour * 0.6)), vec2(-sin(tour * 0.6), cos(tour * 0.6))) * o;
			o.x *= 0.25 + 0.75 * abs(cos(tour));
			o *= smoothstep(0.0, 0.06, t) * (1.0 - smoothstep(0.94, 1.0, t));
			VERTEX = vec3(sin(tour * 0.8) * 0.45 + t * 2.2, (1.0 - t) * 3.4, cos(tour * 0.55) * 0.45 + t * 0.9);
		}
		vec3 vers = INV_VIEW_MATRIX[0].xyz * o.x + INV_VIEW_MATRIX[1].xyz * o.y + INV_VIEW_MATRIX[2].xyz * 0.12;
		VERTEX += vers * mat3(MODEL_MATRIX) / length(MODEL_MATRIX[0].xyz);
	} else if (UV.x > 5.5) {
		// Un brin d'herbe : il plie d'autant plus qu'il est haut.
		float t = TIME * 1.9 + base.x * 0.35 + base.z * 0.22;
		VERTEX.xz += vec2(sin(t), cos(t * 0.83)) * vent * 0.9 * UV2.y * UV2.y;
	}
	if (INSTANCE_CUSTOM.a > 1.5) {
		// Tout ce qui pousse autour de l'œil sort de terre en douceur, au lieu d'apparaître d'un coup.
		VERTEX *= 1.0 - smoothstep(portee_herbe - 5.0, portee_herbe, distance(base.xz, CAMERA_POSITION_WORLD.xz));
	}
	if (vent > 0.0 && VERTEX.y > 2.2) {
		float t = TIME * 1.4 + base.x * 0.13 + base.z * 0.11;
		float force = (VERTEX.y - 2.2) * vent;
		VERTEX.x += sin(t) * 0.05 * force;
		VERTEX.z += cos(t * 0.8) * 0.04 * force;
	}
	pos_monde = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
#endif
#ifdef VEHICULE
	code_plat = 0.0;
	organe = floor(UV.x + 0.0005);
	repere = vec2(fract(UV.x + 0.0005) * 10.0, UV.y);
	place = VERTEX;
	normale_ici = NORMAL;
	oeil = (CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz) * mat3(MODEL_MATRIX);
#endif
	vertical = 1.0 - abs(normale_monde.y);
	distance_vue = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec3 c = COLOR.rgb;
	if (couleurs_de_blender && OUTPUT_IS_SRGB) {
		// Un peu moins que la conversion exacte (2.2) : en plein soleil, les peaux claires brûlaient.
		c = 0.94 * pow(c, vec3(1.0 / 1.8));
	}
	float lum = 0.0;
	float lueur_loin = 0.0;
	float proche = 1.0 - smoothstep(distance_details * 0.7, distance_details, distance_vue);
	// Ce que couvre un pixel, en mètres (hors de tout branchement : le téléphone l'exige).
	vec2 large_pixel = max(vec2(fwidth(UV.x), fwidth(pos_monde.y)), vec2(0.0005));
	vec2 pas_sol = fwidth(pos_monde.xz);
	float pixel_sol = max(max(pas_sol.x, pas_sol.y), 0.0005);
	vec3 normale = normale_monde;
	// Véhicules : une opacité de 0,60 brille la nuit de sa propre couleur (phares, feux, lanterne) ;
	// 0,68 est une vitre, éclairée du dedans (modeles.gd, `lumieres`) ; 0,74 un article en vitrine, sous les lampes.
	float eclat = 0.0;
	float allume = max(nuit, toujours_allume);
	if (COLOR.a > 0.72 && COLOR.a < 0.76) {
		c *= mix(vec3(1.0), vec3(1.0, 0.90, 0.74), allume);
		eclat = allume * 0.8;
	}
	float lampe_ici = nuit * sous_la_lampe;
	c *= mix(vec3(1.0), vec3(1.0, 0.90, 0.74), lampe_ici);
	eclat = max(eclat, lampe_ici);
	if (COLOR.a > 0.55 && COLOR.a < 0.72) {
		eclat = allume;
		if (COLOR.a > 0.64) {
			c = mix(c, LAMPE, allume);
		}
	}
	float feuilles = 0.0;

#ifdef VEHICULE
	c = peindre_vehicule(organe > 0.5 ? COLOR.rgb : c, distance_vue, OUTPUT_IS_SRGB, eclat);
#endif
#ifdef PERSO
	c = habiller(c, UV, fwidth(UV), normale_monde, distance_vue, OUTPUT_IS_SRGB);
#endif
#ifdef FEUILLES
	feuilles = feuillage > 0.5 ? 1.0 : 0.0;
	vec2 carte_x = dFdx(carte);
	vec2 carte_y = dFdy(carte);
	if (feuillage > 0.5 && feuillage < 5.5) {
		float pres = 1.0 - smoothstep(18.0, 60.0, distance_vue);
		float feuille = 0.5;
		float trait = 0.0;
		float coeur = 0.0;
		if (feuillage > 1.5) {
			vec3 f = textureGrad(feuillages, carte, carte_x, carte_y).rgb;
			// Combien de points de la planche tiennent dans un point de l'écran ; de loin, on rogne moins, sinon les
			// bouquets fondraient.
			float reduit = max(length(vec2(carte_x.x, carte_y.x)) * 1024.0, 0.5);
			float seuil = mix(0.5, 0.34, clamp(log2(max(reduit, 1.0)) * 0.33, 0.0, 1.0));
			if (f.r < seuil) {
				discard;
			}
			feuille = f.g + (nuance - 0.45) * 0.35;
			coeur = f.g;
			// Le trait d'encre au bord des feuilles, plus fin que celui des maisons.
			trait = (1.0 - smoothstep(0.0, 0.06 + 0.10 * reduit, f.r - seuil)) * pres;
		}
		if (espece == 4.0 && feuillage > 1.5) {
			// Une corolle : cinq pétales et un cœur jaune.
			c = coeur > 0.88 ? vec3(0.96, 0.74, 0.16) : c * (0.78 + 0.36 * feuille);
			c *= 1.0 - 0.35 * trait;
		} else {
			// Feuillage façon anime, en trois aplats : le dessous dans l'ombre bleutée, le corps, les bouquets au soleil.
			vec3 vif = c;
			c = mix(vec3(dot(c, vec3(0.32, 0.53, 0.15))), c, OUTPUT_IS_SRGB ? 0.74 : 0.90) * vec3(1.05, 0.97, 1.0);
			vec2 p1 = vec2(pos_monde.x + 0.5 * pos_monde.z, pos_monde.y);
			vec2 p2 = vec2(pos_monde.z - 0.5 * pos_monde.x, pos_monde.y);
			float bouquet = 0.5 * bruit(p1 * 1.7) + 0.5 * bruit(p2 * 1.7 + 13.0);
			if (feuillage < 1.5) {
				feuille = 0.5 + (0.5 * bruit(p1 * 6.5 + 3.0) + 0.5 * bruit(p2 * 6.5 + 29.0) - 0.5) * pres;
			}
			float t = normale_monde.y * 0.85 + (bouquet - 0.5) * 1.3 + (feuille - 0.5) * 0.9;
			float bord = 0.03 + 0.05 * (1.0 - pres);
			vec3 res = mix(c * vec3(0.55, 0.68, 0.76), c * vec3(0.82, 0.88, 0.88), smoothstep(-0.42 - bord, -0.42 + bord, t));
			res = mix(res, vif * (OUTPUT_IS_SRGB ? vec3(0.98, 0.90, 1.05) : vec3(1.0, 0.97, 1.0)), smoothstep(-0.02 - bord, -0.02 + bord, t) * 0.9);
			c = mix(res, res * 1.13 + vec3(0.07, 0.07, 0.01), smoothstep(0.52 - bord, 0.52 + bord, t));
			c *= 1.0 - 0.42 * trait;
		}
	} else if (feuillage < 0.5) {
		// L'écorce, dans son repère (tour et hauteur, en mètres) : crevasses du tilleul, plaques claires du platane,
		// écailles des conifères ; et le trait d'encre là où le tronc fuit le regard.
		float pres = 1.0 - smoothstep(14.0, 45.0, distance_vue);
		if (espece > 1.5) {
			vec2 e = vec2(carte.x * 9.0, carte.y * 3.4);
			e.x += 0.5 * mod(floor(e.y), 2.0) + (bruit(carte * 6.0) - 0.5) * 0.9;
			float ecaille = fract(e.y + (bruit(carte * 11.0) - 0.5) * 0.7);
			c *= mix(1.0, (ecaille < 0.16 || fract(e.x) < 0.10 ? 0.66 : 0.90 + 0.22 * hash2(floor(e))), pres);
		} else if (espece > 0.5) {
			float a = bruit(carte * vec2(5.0, 2.6) + 3.0);
			float b = bruit(carte * vec2(7.0, 3.8) + 40.0);
			vec3 plaque = mix(c, c * vec3(0.66, 0.70, 0.60), smoothstep(0.56, 0.59, a));
			plaque = mix(plaque, c * vec3(1.16, 1.15, 1.06), smoothstep(0.62, 0.65, b));
			c = mix(c, plaque, pres);
		} else {
			float crevasse = bruit(vec2(carte.x * 17.0 + bruit(carte * vec2(5.0, 2.0)) * 2.4, carte.y * 1.5));
			c *= mix(1.0, 0.68 + 0.50 * smoothstep(0.30, 0.36, crevasse) - 0.14 * smoothstep(0.62, 0.68, crevasse), pres);
		}
		c *= 1.0 - 0.55 * smoothstep(0.74, 0.84, 1.0 - abs(dot(normalize(NORMAL), VIEW))) * pres;
	}
#endif

	// + 0,25 et non + 0,5 : passé 8 388 608 (les maisons d'après 1949), un flottant ne connaît plus les demis,
	// et l'arrondi effaçait toutes leurs fenêtres.
	int code = int(code_plat + 0.25);
	int style = code % 256;
	int famille = (code / 256) % 8;
	int cote = (code / 2048) % 4;
	bool marchand = cote == 3;
	cote = marchand ? 0 : cote;
	float graine = float((code / 8192) % 512);
	int epoque = code / 4194304;

#ifdef SOLS
	if (style == 40) {
		c = falaise(pos_monde, c, max(length(fwidth(pos_monde)) * 0.6, 0.002), normale);
		style = 0;
#ifndef MURS
	} else if (style == 48) {
		float vers = float(code / 256) * 0.0245436926;
		c = bordure(UV2.y * 0.25, dot(pos_monde.xz, vec2(cos(vers), sin(vers))), c, pixel_sol);
		style = 0;
	} else if (style == 56) {
		c = champ(pos_monde.xz, c, float((code / 256) % 128) * 0.0245436926, code / 32768, pixel_sol, distance_vue);
		style = 0;
#endif
	} else if (style == 0 && vertical < 0.6 && c.g > c.r * 1.1 && c.g > c.b * 1.25 && matiere > 0.0) {
		c = pelouse(pos_monde.xz, c, pixel_sol, distance_vue);
	}
#endif

#ifdef MURS
	// Le regard, dans le repère du mur : ce qu'il glisse le long et en hauteur, par mètre qu'il s'enfonce.
	vec3 regard = normalize(pos_monde - CAMERA_POSITION_WORLD);
	vec3 plat = normalize(vec3(normale_monde.x, 0.0001, normale_monde.z));
	vec2 fuite = vec2(dot(regard, vec3(-plat.z, 0.0, plat.x)), regard.y) / max(-dot(regard, plat), 0.09);
	float creux = 1.0 - smoothstep(profondeur * 0.55, max(profondeur, 0.001), distance_vue);

	if (COLOR.a < 0.5 && vertical > 0.5) {
		// Château : moellons de schiste sombre, assises de tuffeau clair, meurtrières.
		float pres = 1.0 - smoothstep(180.0, 320.0, distance_vue);
		float uc = dot(pos_monde.xz, vec2(-normale_monde.z, normale_monde.x));
		float yc = pos_monde.y;
		vec2 px = vec2(length(pas_sol), large_pixel.y);
		vec3 schiste = moellon(vec2(uc, yc), 3.0, px) * vec3(0.70, 0.68, 0.77);
		c = mix(c, schiste, pres);
		float rang = fract(yc / 2.6);
		float wr = max(large_pixel.y / 2.6, 0.004);
		float bande = smoothstep(0.80 - wr, 0.80 + wr, rang);
		vec2 bl = vec2(uc / 0.8, yc / 0.26);
		bl.x += 0.5 * mod(floor(bl.y), 2.0);
		float joint = clamp(traits(bl.x, 0.04, px.x / 0.8) + traits(bl.y, 0.1, px.y / 0.26), 0.0, 1.0);
		vec3 tuffeau = couleur_bande * (0.95 + 0.06 * hash2(floor(bl))) * (1.0 - 0.12 * joint * pres);
		c = mix(c, tuffeau, bande);
		// L'assise claire dépasse un peu : un trait d'ombre court dessous.
		c *= 1.0 - 0.22 * smoothstep(0.775, 0.795, rang) * (1.0 - bande) * pres;
		float cm = uc / 6.5;
		float ym = (yc - niveau - 5.2) / 1.7;
		if (ym > 0.0 && ym < 1.0 && hash1(floor(cm) * 1.37) > 0.45) {
			float dxm = abs(fract(cm) - 0.5) * 6.5;
			if (dxm < 0.09 || (abs(ym - 0.5) < 0.05 && dxm < 0.2)) {
				c = vec3(0.07, 0.07, 0.10);
			} else if (dxm < 0.30) {
				c = couleur_bande * (dxm < 0.13 ? 0.62 : 0.92);
			}
		}
		// Les coulures sombres du temps, et le pied des tours dans l'ombre des douves.
		c *= 1.0 - 0.16 * smoothstep(0.52, 0.80, bruit(vec2(uc * 0.55, yc * 0.05))) * pres;
		c *= mix(0.84, 1.03, smoothstep(0.0, 14.0, yc - niveau));
	}

	if (style == 8) {
		// Garde-corps en fer forgé : barreaux, lisses et volutes, le reste est ajouré. UV2.y = 1 : une grille de
		// clôture, haute d'un mètre et demi, avec ses poteaux et ses pointes ; UV.y va de 0 à 1.
		float fer;
		if (UV2.y > 0.5) {
			float barreau = abs(fract(UV.x / 0.145) - 0.5) * 0.145;
			float pointe = UV.y > 0.86 ? max(0.0, 0.021 * (1.0 - (UV.y - 0.89) / 0.11)) : 0.012;
			fer = step(barreau, min(pointe, 0.021)) + step(abs(UV.y - 0.10), 0.018) + step(abs(UV.y - 0.80), 0.016)
					+ step(abs(fract(UV.x / 2.61) - 0.5) * 2.61, 0.035) * step(UV.y, 0.96);
			// De loin, un barreau est plus fin qu'un point de l'écran : une trame régulière au lieu d'un scintillement.
			float trame = fract((FRAGCOORD.x + 2.0 * floor(mod(FRAGCOORD.y, 2.0))) * 0.25);
			fer = mix(fer, step(trame, 0.26) + step(abs(UV.y - 0.80), 0.05), step(0.075, large_pixel.x));
			c = vec3(0.13, 0.17, 0.18);
		} else {
			fer = step(0.72, fract(UV.x * 9.0)) + step(0.9, UV.y) + step(UV.y, 0.07)
					+ step(abs(fract(UV.x * 1.5) - 0.5), 0.05) * step(UV.y, 0.72) * step(0.5, UV.y);
			c = vec3(0.12, 0.12, 0.16);
		}
		if (fer < 0.5) {
			discard;
		}
	} else if (style == 28) {
		vec4 vue = enseigne(UV, int(sol_mur.z + 0.25), c, large_pixel, lum, eclat);
		if (vue.a < 0.5) {
			discard;
		}
		c = vue.rgb;
		style = 0;
		lueur_loin = lum * (1.0 - proche);
	} else if (style == 48) {
		int genre = (code / 256) % 8;
		vec3 au_loin = mix(c, vec3(0.42, 0.50, 0.60), genre < 4 ? 0.55 : 0.0);
		if (proche > 0.0) {
			vec2 glisse = vec2(-fuite.x, fuite.y);
			float face = -dot(regard, plat);
			vec4 vue = genre < 4 ? devanture(UV, sol_mur.xy, genre, (code / 2048) % 128, code / 262144, int(sol_mur.z + 0.25), c, glisse, creux, large_pixel, distance_vue, face, lum)
					: ouverture(UV, sol_mur.xy, genre, int(sol_mur.z + 0.25), c, glisse, creux, large_pixel, distance_vue, face, lum);
			if (vue.a < 0.5) {
				discard;
			}
			c = mix(au_loin, vue.rgb, proche);
		} else {
			if (genre > 2) {
				discard;
			}
			c = au_loin;
		}
		lueur_loin = genre < 3 ? (1.0 - proche) * 0.6 : 0.0;
		style = 0;
	} else if (style == 24) {
		// Une haie taillée : des feuilles serrées, plus claires sur le dessus.
		vec2 p = vertical > 0.5 ? vec2(dot(pos_monde.xz, vec2(-normale_monde.z, normale_monde.x)), pos_monde.y) : pos_monde.xz;
		c = OUTPUT_IS_SRGB ? pow(c, vec3(0.62)) : c;
		c = vert_peint(c, normale_monde.y * 0.34 + (bruit(p * 1.3) - 0.5) * 0.9 + feuillu(p * 9.0, max(large_pixel.x, large_pixel.y) * 9.0) * 0.62 + 0.06);
		style = 0;
	} else if (style == 60) {
		// Une serre : des carreaux sertis de fer blanc, et les cultures derrière.
		vec2 q = vec2(UV.x / 0.8, (pos_monde.y - niveau) / 0.7);
		float fer = clamp(traits(q.x, 0.09, large_pixel.x / 0.8) + traits(q.y, 0.07, large_pixel.y / 0.7), 0.0, 1.0);
		float dedans = smoothstep(0.95, 0.35, (pos_monde.y - niveau) * 0.62 + (hash1(floor(UV.x * 1.7)) - 0.5) * 0.5);
		c = mix(mix(c, vitre(fract(q), hash2(floor(q))), 0.35), TON(vec3(0.36, 0.56, 0.32)), dedans * 0.55);
		c = mix(c, vec3(0.95, 0.97, 0.96), fer * 0.85);
		style = 0;
	} else if (style == 52) {
		// Un mur de clôture, un parapet, un muret : UV en mètres, UV2.y = la hauteur du faîte.
		c = cloture(UV, c, UV2.y, famille == 4, graine, large_pixel);
		style = 0;
	} else if (style == 36) {
		// Une grande vitre des monuments, UV en mètres ; UV2.y = le pas de ses petits carreaux de plomb (0 : sans).
		vec2 pan = UV / vec2(1.9, 2.7);
		c = vitre(fract(pan), hash2(floor(pan) + 3.0));
		if (UV2.y > 0.0) {
			vec2 q = UV / vec2(UV2.y, UV2.y * 1.3);
			c *= 0.90 + 0.16 * hash2(floor(q));
			c = mix(c, vec3(0.20, 0.20, 0.24), clamp(traits(q.x, 0.13, large_pixel.x / UV2.y) + traits(q.y, 0.10, large_pixel.y / (UV2.y * 1.3)), 0.0, 1.0));
		}
		c = mix(c, LAMPE * (0.85 + 0.2 * hash2(floor(pan * 1.7))), nuit * 0.85);
		lum = 0.8;
		lueur_loin = lum * (1.0 - proche);
		style = 0;
	} else if (style == 44) {
		// Un vitrail des monuments : des losanges de verre sertis de plomb, UV en mètres depuis le bas de la baie.
		vec2 q = vec2(UV.x + UV.y * 0.62, UV.y * 0.62 - UV.x) * 2.3;
		vec2 id = floor(q);
		float hv = hash2(id + floor(UV.y / 2.4) * 7.0);
		vec3 vit = hv < 0.34 ? vec3(0.16, 0.28, 0.68) : (hv < 0.58 ? vec3(0.68, 0.16, 0.20) : (hv < 0.74 ? vec3(0.92, 0.72, 0.28) : (hv < 0.88 ? vec3(0.20, 0.52, 0.40) : vec3(0.50, 0.28, 0.62))));
		vit *= 0.86 + 0.28 * hash2(id * 3.1);
		vec2 lq = max(fwidth(q), vec2(0.004));
		float plomb = clamp(traits(q.x, 0.12, lq.x) + traits(q.y, 0.12, lq.y) + traits(UV.y / 1.2, 0.05, large_pixel.y / 1.2), 0.0, 1.0);
		c = mix(vit, vec3(0.10, 0.10, 0.14), plomb);
		c = mix(c, vec3(0.70, 0.82, 0.95), 0.15 * step(0.55, fract(UV.x * 0.3 + UV.y * 0.22)));
		c = mix(c, c * 1.5 + vec3(0.2, 0.16, 0.08), nuit * 0.5);
		lum = 0.8;
		lueur_loin = lum * (1.0 - proche);
		style = 0;
	} else if (style == 20) {
		// Tenture médiévale : scènes sur fonds rouges et bleus alternés, bordure dorée.
		// (évocation dessinée, pas une reproduction de l'œuvre)
		float idx = floor(UV.x);
		vec2 q = vec2(fract(UV.x), UV.y);
		bool rouge = mod(idx + graine, 2.0) < 0.5;
		vec3 fond = rouge ? vec3(0.62, 0.17, 0.15) : vec3(0.15, 0.23, 0.48);
		c = fond * (0.88 + 0.16 * hash2(floor(q * vec2(70.0, 46.0)) + idx));
		if (q.x < 0.03 || q.x > 0.97 || q.y < 0.05 || q.y > 0.95) {
			c = vec3(0.78, 0.66, 0.42) * (0.9 + 0.15 * step(0.5, fract((q.x + q.y) * 30.0)));
		} else {
			if (q.y < 0.2) {
				c = vec3(0.30, 0.42, 0.27) * (0.9 + 0.2 * hash2(floor(q * 40.0)));
			}
			float ex = 0.10 + 0.08 * hash1(idx * 3.7 + graine * 11.0);
			bool colonnes = (abs(q.x - ex) < 0.012 || abs(q.x - ex - 0.15) < 0.012) && q.y < 0.78;
			bool dais = q.y > 0.72 && q.y < 0.8 && q.x > ex - 0.025 && q.x < ex + 0.175;
			bool toit = q.y >= 0.8 && q.y < 0.9 && abs(q.x - ex - 0.075) < 0.1 * (0.9 - q.y) / 0.1;
			if (colonnes || dais || toit) {
				c = vec3(0.86, 0.79, 0.62);
			}
			for (int k = 0; k < 4; k++) {
				float fk = float(k);
				if (hash1(idx + fk * 2.3 + graine * 5.0) > 0.3) {
					float px = 0.38 + 0.15 * fk + 0.05 * hash1(idx * 1.3 + fk * 7.1 + graine);
					vec2 robe_p = (q - vec2(px, 0.42)) / vec2(0.045 * (1.3 - q.y), 0.24);
					vec2 tete_p = (q - vec2(px, 0.71)) / vec2(0.028, 0.05);
					vec3 robe = hash1(idx * 5.1 + fk) > 0.5 ? vec3(0.86, 0.80, 0.66) : (rouge ? vec3(0.22, 0.32, 0.58) : vec3(0.72, 0.26, 0.20));
					if (dot(robe_p, robe_p) < 1.0) {
						c = robe * (0.9 + 0.1 * step(0.5, fract(q.x * 90.0)));
					}
					if (dot(tete_p, tete_p) < 1.0) {
						c = vec3(0.91, 0.79, 0.67);
					}
				}
			}
			if (q.y > 0.84 && hash2(floor(q * vec2(34.0, 22.0)) + idx) > 0.9) {
				c = vec3(0.92, 0.82, 0.5);
			}
		}
	} else if (style == 12) {
		// Face avant d'une lucarne en volume : cadre clair et vitre à petits bois.
		c = vec3(0.95, 0.94, 0.92);
		if (UV.x > 0.16 && UV.x < 0.84 && UV.y > 0.1 && UV.y < 0.86) {
			c = vitre(vec2((UV.x - 0.16) / 0.68, (UV.y - 0.1) / 0.76), hash1(graine + floor(pos_monde.x)));
			c = mix(c, LAMPE, nuit * step(0.5, hash1(graine + floor(pos_monde.x * 0.5))));
			if (abs(UV.x - 0.5) < 0.03 || abs(UV.y - 0.5) < 0.02) {
				c = vec3(0.95, 0.94, 0.92);
			} else if (UV.y > 0.78 || UV.x < 0.20) {
				c *= 0.72;
			}
		}
	}

	if (proche < 1.0 && vertical > 0.5 && (style & 1) != 0 && cote != 1 && style != 28) {
		// De loin, une façade garde la trace de ses fenêtres, allumées la nuit : elles se fondent
		// dans le mur avant de scintiller.
		float h_loin = hauteur_etage(famille, epoque, int(graine), UV.y, (style & 2) != 0);
		vec2 q = vec2(UV.x / 3.0, (pos_monde.y - niveau) / h_loin);
		float net = 1.0 - smoothstep(0.25, 0.7, max(large_pixel.x / 3.0, large_pixel.y / h_loin));
		vec2 demi = famille == 3 ? vec2(0.47, 0.29) : vec2(0.23, 0.27);
		vec2 bord = max(large_pixel / vec2(6.0, h_loin * 2.0), vec2(0.01));
		vec2 e = 1.0 - smoothstep(demi - bord, demi + bord, abs(fract(q) - vec2(0.5, 0.56)));
		float dessous = step(pos_monde.y - niveau, UV.y - 0.6) * (famille == 3 && epoque == 0 ? 0.0 : 1.0);
		float fenetre = mix(famille == 3 ? 0.54 : 0.25, e.x * e.y, net) * dessous;
		float allume = mix(0.45, step(0.55, hash2(floor(q) + graine)), net);
		vec3 loin = mix(c, c * vec3(0.48, 0.60, 0.78), fenetre * 0.9);
#ifdef MASURE
		// Des trous noirs, sauf si l'on y vit de nouveau.
		allume *= eveil != 0 ? 1.0 : 0.0;
		loin = mix(c * 0.86, c * vec3(0.22, 0.24, 0.32), fenetre);
#endif
		loin = mix(loin, LAMPE, nuit * fenetre * allume);
		lueur_loin = fenetre * allume * (1.0 - proche);
		c = mix(loin, c, proche);
	}
#endif

#ifdef MASURE
	if (style == 0 && vertical > 0.5) {
		// Le pignon sous le toit, les corniches : du même mur, donc de la même misère.
		vec2 pan = vec2(dot(pos_monde.xz, vec2(-plat.z, plat.x)), pos_monde.y);
		c = mix(c, salir(c, moellon(pan, 3.0, large_pixel), pan, pan.y + 9.0, 3.0, max(large_pixel.x, large_pixel.y)), proche);
	}
#endif

	if (style != 0 && proche > 0.0) {
		vec3 detail = c;
		float y = pos_monde.y - niveau;
		float y_haut = UV.y;
		float longueur = UV2.y;
		float u = UV.x;
#ifdef MASURE
		if (vertical > 0.5 && (style & 1) != 0) {
			detail = masure(vec2(u, y), longueur, y_haut, hauteur_etage(famille, epoque, int(graine), y_haut, false), famille, graine, cote, marchand, c, large_pixel, fuite, creux, lum);
		}
#elif defined(SOLS)
		if (vertical > 0.5 && (style & 1) != 0 && cote == 1 && famille != 3 && famille != 4) {
			// Mur pignon aveugle : moellons apparents ou enduit nu, rive en haut.
			if (famille == 6 || (epoque < 2 && hash1(graine * 12.7) > 0.35)) {
				detail = moellon(vec2(u, y), graine, large_pixel);
			} else {
				detail = c * (0.93 + 0.04 * hash2(floor(vec2(u, y) * 0.7)));
			}
			if (hash1(graine * 29.3) > 0.72 && y_haut > 3.0 && epoque < 2) {
				detail = lierre(detail, TON(vec3(0.36, 0.55, 0.25)), vec2(u, y), longueur, y_haut, graine, max(large_pixel.x, large_pixel.y));
			}
			if (y > y_haut - 0.3) {
				detail = c * 0.8;
			}
		}
#endif
#ifdef MURS
#ifndef MASURE
		if (vertical > 0.5 && (style & 1) != 0 && famille == 3 && epoque == 0) {
			detail = hangar(vec2(u, y - mix(sol_mur.x, sol_mur.y, clamp(u / max(longueur, 0.1), 0.0, 1.0))), longueur, y_haut - mix(sol_mur.x, sol_mur.y, clamp(u / max(longueur, 0.1), 0.0, 1.0)), graine, c, large_pixel);
			detail *= mix(0.90, 1.03, smoothstep(0.0, 7.0, y));
		} else if (vertical > 0.5 && (style & 1) != 0 && longueur > 2.0 && (cote != 1 || famille == 3 || famille == 4)) {
			// Paramètres propres à chaque bâtiment, tirés de sa graine.
			bool neuf = epoque >= 2 && famille != 3 && famille != 7;
			float cellule = mix(2.4, 3.4, hash1(graine * 1.1));
			float h_etage = hauteur_etage(famille, epoque, int(graine), y_haut, (style & 2) != 0);
			float largeur_f = mix(0.34, 0.46, hash1(graine * 3.7));
			bool cintre = hash1(graine * 4.1) > 0.7;
			bool avec_volets = volets && hash1(graine * 5.3) > 0.35;
			bool chaines = hash1(graine * 6.1) > 0.5;
			if (famille == 1) { cellule = 2.2; largeur_f = 0.3; avec_volets = false; }
			if (famille == 3) { cellule = 1.6; }
			if (famille == 4) { cellule = 3.6; cintre = true; avec_volets = false; }
			if (famille == 6) { largeur_f = min(largeur_f, 0.38); }
			if (famille == 7) { cellule = 3.1; }
			// Caractère propre à chaque immeuble : type de fenêtre, décor et appareil de pierre.
			float type_f = float((int(graine) / 7) % 4);
			float decor = floor(hash1(graine * 25.9) * 4.0);
			float appareil = floor(hash1(graine * 26.3) * 4.0);
			if (famille == 1 || famille == 3 || famille == 4 || famille == 7) {
				type_f = 0.0;
			}
			if (type_f == 3.0) { largeur_f = min(largeur_f * 1.4, 0.6); cellule *= 1.2; avec_volets = false; }
			if (type_f == 2.0) { cintre = false; }
			if (type_f == 1.0) { largeur_f *= 0.9; }
			if (neuf) {
				// Un pavillon : de larges fenêtres sans pierre autour, un garage, pas de corniche.
				type_f = 2.0;
				decor = 0.0;
				appareil = 0.0;
				cintre = false;
				chaines = false;
				cellule = mix(3.1, 4.1, hash1(graine * 1.1));
				largeur_f = mix(0.32, 0.42, hash1(graine * 3.7));
				avec_volets = volets && epoque == 2 && hash1(graine * 5.3) > 0.25;
			}
			float n = max(floor(longueur / cellule), 1.0);
			cellule = longueur / n;
			float cu = u / cellule;
			float idx = floor(cu);
			float fx = fract(cu);
			vec2 px = large_pixel / vec2(cellule, h_etage);
			vec2 glisse = fuite / vec2(cellule, h_etage);
			// Rue en pente : le trottoir devant cette travée, et l'étage qui y sert de rez-de-chaussée. Les
			// étages restent d'équerre ; entre le trottoir et le rez-de-chaussée, c'est le soubassement.
			float trottoir = mix(sol_mur.x, sol_mur.y, (idx + 0.5) / n);
			float rdc = floor(trottoir / h_etage + 0.8);
			float vrai_etage = floor(y / h_etage);
			float etage = vrai_etage - rdc;
			float fy = fract(y / h_etage);
			bool dans = y < y_haut - (neuf ? 0.26 : 0.56);
			float g = hash1(graine * 7.13 + idx * 1.7 + vrai_etage * 3.1);
			float x0 = 0.5 - largeur_f * 0.5;
			float x1 = 0.5 + largeur_f * 0.5;
			float kv = hash1(graine * 1.9);
			vec3 teinte_volet = TON(kv < 0.3 ? vec3(0.42, 0.55, 0.62) : (kv < 0.55 ? vec3(0.45, 0.60, 0.42) : (kv < 0.75 ? vec3(0.92, 0.90, 0.86) : (kv < 0.9 ? vec3(0.62, 0.30, 0.28) : vec3(0.55, 0.52, 0.70)))));
			float porte_idx = floor(hash1(graine * 13.1) * n);
			float garage_idx = floor(hash1(graine * 14.3) * n);
			bool a_garage = hash1(graine * 15.7) > (neuf ? 0.25 : 0.6) && n >= 3.0 && cote == 0 && garage_idx != porte_idx && famille != 4;
			bool cochere = !neuf && (famille == 0 || famille == 4 || famille == 6) && hash1(graine * 16.9) > 0.68 && cellule > 2.6;
			// Le balcon filant est posé en vrai relief par le constructeur, qui le signale dans COLOR.a.
			bool filant = COLOR.a > 0.75 && COLOR.a < 0.95;
			float etage_filant = COLOR.a < 0.85 ? 2.0 : 1.0;
			bool bandes = famille == 3 && hash1(graine * 11.3) > 0.45 && y_haut > 11.0;
			vec3 pierre = famille == 2 || famille == 6 ? vec3(0.88, 0.84, 0.76) : c;

			// Fond du mur selon la famille.
			if (famille == 6) {
				detail = moellon(vec2(u, y), graine, large_pixel);
			} else if (famille == 2) {
				// Brique : rangs décalés et joints clairs.
				vec2 b = vec2(u / 0.25, y / 0.075);
				vec2 wb = large_pixel / vec2(0.25, 0.075);
				b.x += 0.5 * mod(floor(b.y), 2.0);
				float joint = clamp(traits(b.y, 0.16, wb.y) + traits(b.x, 0.05, wb.x), 0.0, 1.0);
				detail = c * mix(1.0, 0.92 + 0.14 * hash2(floor(b)), 1.0 - smoothstep(0.4, 1.4, wb.y));
				detail = mix(detail, vec3(0.82, 0.77, 0.71), joint * 0.62);
			} else if (famille == 1 && etage >= 1.0) {
				// Colombages : poteaux, sablières et croix de Saint-André.
				float poteau = traits(u / (cellule * 0.5), 0.162 / (cellule * 0.5), px.x * 2.0);
				float sabliere = 1.0 - smoothstep(0.07 - px.y, 0.07 + px.y, min(fy, 1.0 - fy)) * smoothstep(0.03 - px.y, 0.03 + px.y, abs(fy - 0.33));
				float diag = 0.0;
				if (hash1(graine + idx * 2.1 + etage) > 0.5 && (fx < x0 - 0.06 || fx > x1 + 0.06)) {
					float lx = fx < 0.5 ? fx / (x0 - 0.06) : (fx - x1 - 0.06) / (0.94 - x1);
					diag = step(abs(lx - fy), 0.09) + step(abs(1.0 - lx - fy), 0.09);
				}
				float bois_c = clamp(max(max(poteau, sabliere), diag), 0.0, 1.0);
				detail = mix(c, TON(vec3(0.34, 0.23, 0.17)) * (0.86 + 0.26 * bruit(vec2(u * 9.0, y * 9.0))), bois_c);
				// L'ombre de chaque étage en avancée sur celui du dessous.
				detail *= mix(0.72, 1.0, smoothstep(0.0, 0.16, 1.0 - fy));
			} else if (famille == 4 && etage < 1.0) {
				// Rez-de-chaussée à refends.
				detail = c * (1.0 - 0.16 * traits(y / 0.45, 0.10, large_pixel.y / 0.45));
			} else if (famille == 0 && appareil == 1.0) {
				// Refends horizontaux sur toute la hauteur.
				detail = c * (1.0 - 0.13 * traits(y / 0.5, 0.08, large_pixel.y / 0.5));
			} else if ((famille == 0 || famille == 4) && appareil == 2.0) {
				// Pierre de taille : assises et joints visibles.
				vec2 b = vec2(u / 0.9, y / 0.42);
				vec2 wb = large_pixel / vec2(0.9, 0.42);
				b.x += 0.5 * mod(floor(b.y), 2.0);
				detail = c * mix(1.0, 0.95 + 0.09 * hash2(floor(b) + graine), 1.0 - smoothstep(0.4, 1.4, wb.y));
				detail *= 1.0 - 0.13 * clamp(traits(b.x, 0.03, wb.x) + traits(b.y, 0.06, wb.y), 0.0, 1.0);
			} else if (famille == 5 && appareil >= 2.0 && etage < 1.0) {
				// Rez-de-chaussée peint d'une autre teinte.
				detail = mix(c, appareil == 2.0 ? vec3(0.62, 0.66, 0.70) : vec3(0.80, 0.70, 0.58), 0.55);
			}
			if (famille == 4 && (fx < 0.07 || fx > 0.93)) {
				// Pilastres : une arête au soleil, l'autre à l'ombre.
				detail = c * (abs(fx - 0.5) > 0.485 ? 1.02 : (fx < 0.5 ? 0.84 : 1.10));
			}
			// Chaînes d'angle en pierre.
			if (chaines && (famille == 0 || famille == 2 || famille == 5 || famille == 6) && (u < 0.55 || u > longueur - 0.55)) {
				float bloc = step(0.5, fract(y));
				float large = min(u, longueur - u);
				if (large < 0.3 + 0.25 * bloc) {
					detail = (famille == 2 || famille == 6 ? vec3(0.90, 0.86, 0.78) : c * 0.92 + vec3(0.03)) * (1.0 - 0.16 * traits(y * 2.0, 0.08, large_pixel.y * 2.0));
				}
			}
			// Soubassement, corniche, bandeaux d'étage : l'arête claire dessus, l'ombre dessous.
			if (neuf) {
				if (y < trottoir + 0.34) {
					detail = c * 0.80;
				} else if (y_haut - y < 0.24) {
					// La gouttière et sa planche de rive.
					detail = y_haut - y < 0.17 ? vec3(0.93, 0.93, 0.92) * (y_haut - y > 0.14 ? 0.82 : 1.0) : detail * 0.74;
				}
			} else if (famille != 3 && y < rdc * h_etage + 0.8) {
				detail = rdc * h_etage - trottoir > 0.7 && famille != 7 && y < rdc * h_etage ? moellon(vec2(u, y), graine, large_pixel) * 0.92 : c * (y > rdc * h_etage + 0.74 ? 1.02 : 0.78);
			} else if (etage < 0.0) {
				detail = c * 0.72;
			}
			float sous_toit = y_haut - y;
			if (neuf) {
			} else if (sous_toit < 0.78 && famille != 3 && famille != 7) {
				detail = sous_toit < 0.20 ? pierre * 0.90 : (sous_toit < 0.55 ? pierre * (sous_toit > 0.47 ? 0.80 : 1.03) : detail * 0.74);
			} else if (etage >= 1.0 && famille != 1 && famille != 2 && famille != 6) {
				float epais = appareil == 3.0 ? 0.11 : 0.05;
				if (fy < epais) {
					detail = c * (fy > epais - 0.014 ? 1.10 : 0.97);
				} else if (fy > 0.975) {
					detail *= 0.80;
				}
			}

			if (hash1(graine * 29.3) > 0.90 && !marchand && !neuf && (famille == 0 || famille == 5 || famille == 6)) {
				detail = lierre(detail, TON(vec3(0.36, 0.55, 0.25)), vec2(u, y - trottoir), longueur, y_haut - trottoir, graine, max(large_pixel.x, large_pixel.y));
			}

			bool garage = a_garage && idx == garage_idx;
			if (etage < 1.0 && (idx == porte_idx || garage)) {
				// Les portes se comptent depuis le trottoir.
				fy = (y - trottoir) / h_etage;
			}
			if (marchand && etage < 1.0) {
				// Les boutiques, et les portes entre elles, se posent devant (vitrines.gd) : ici, rien que le mur.
			} else if (dans && etage < 0.0 && (famille == 3 || famille == 7)) {
				detail = c * 0.72;
			} else if (dans && bandes && etage >= 1.0) {
				// Grand immeuble : bandes de balcons en béton et loggias dans l'ombre.
				vec3 garde = hash1(graine * 9.1) > 0.6 ? mix(vec3(0.30, 0.62, 0.66), vec3(0.93, 0.56, 0.30), step(0.5, hash1(graine * 8.3))) : c * 1.03;
				if (fy < 0.30) {
					detail = garde * (fy > 0.27 ? 1.10 : (fy < 0.03 ? 0.78 : 1.0));
				} else if (fy < 0.93) {
					int joue;
					vec2 q = creuser(vec2(fx, fy), vec2(-9.0, 0.10), vec2(9.0, 0.93), glisse, 1.2 * creux, joue);
					float fx2 = fract(q.x * 2.0);
					detail = joue == 2 ? c * 0.50 : ((fx2 > 0.14 && fx2 < 0.86 && q.y < 0.88) ? vitre(vec2(fx2, (q.y - 0.3) / 0.6), g) * 0.8 : c * 0.6);
				} else {
					detail = c * 0.84;
				}
				if (fx < 0.035) {
					detail = c * 0.9;
				}
			} else if (dans && famille == 7) {
				vec4 b = barre(vec2(fx, fy), vec2(idx, etage), n, graine, c, px, glisse * creux);
				detail = b.rgb;
				lum = b.a;
			} else if (dans && famille == 3) {
				// Moderne : bandeaux vitrés et allèges colorées.
				vec3 allege = mix(vec3(0.85, 0.88, 0.92), mix(vec3(0.30, 0.62, 0.66), vec3(0.93, 0.56, 0.30), step(0.5, hash1(graine * 8.3))), step(0.55, hash1(graine * 9.1)));
				bool bas = etage < 1.0;
				vec2 a = vec2(-90.0, bas ? 0.04 : 0.32);
				vec2 b = vec2(90.0, bas ? 0.86 : 0.90);
				if (fy > a.y && fy < b.y) {
					int joue;
					vec2 q = creuser(vec2(fx, fy), a, b, glisse, 0.10 * creux, joue);
					float montant = abs(fract(q.x) - 0.5);
					bool feu = hash1(g * 5.1) > 0.5;
					vec3 verre = vitre(vec2(fract(q.x), (q.y - a.y) / (b.y - a.y)), bas ? g : hash1(graine + etage));
					if (creux > 0.0) {
						vec3 dedans = piece(vec2(u, q.y * h_etage), vec2(longueur, h_etage), 4.5, fuite, graine * 0.37 + etage, feu);
						verre = mix(verre, dedans * mix(0.52, feu ? 1.0 : 0.12, nuit), creux * 0.42);
					}
					lum = feu ? 1.0 : 0.0;
					verre = mix(verre, feu ? mix(verre, TON(vec3(0.98, 0.92, 0.76)), 0.7) : verre * 0.3, nuit);
					detail = joue == 2 ? allege * 0.55 : (joue == 3 ? allege * 1.05 : (montant > 0.465 ? vec3(0.35, 0.38, 0.44) : verre));
				} else {
					detail = bas ? c * 0.9 : allege * (fy >= b.y && fy < b.y + 0.02 ? 0.80 : 1.0);
				}
			} else if (dans) {
				if (etage < 1.0 && idx == porte_idx) {
					// Porte d'entrée ou porte cochère, en retrait, avec son seuil.
					float kp = hash1(graine * 21.7);
					vec3 porte = TON(kp < 0.2 ? vec3(0.16, 0.32, 0.26) : (kp < 0.4 ? vec3(0.45, 0.16, 0.18) : (kp < 0.6 ? vec3(0.18, 0.26, 0.42) : (kp < 0.78 ? vec3(0.45, 0.30, 0.18) : (kp < 0.9 ? vec3(0.45, 0.55, 0.62) : vec3(0.14, 0.14, 0.17))))));
					float demi = cochere ? 0.30 : 0.5 * 1.05 / cellule;
					float haut_p = cochere ? 0.92 : 0.72;
					float dxp = abs(fx - 0.5) / demi;
					float yp = fy / haut_p;
					float forme = cochere ? step(yp, 0.72 + 0.28 * sqrt(max(1.0 - dxp * dxp, 0.0))) : 1.0;
					if (dxp < 1.0 && yp < 1.0 && forme > 0.5) {
						int joue;
						vec2 q = creuser(vec2(fx, fy), vec2(0.5 - demi, 0.0), vec2(0.5 + demi, haut_p), glisse, (cochere ? 0.42 : 0.24) * creux, joue);
						dxp = abs(q.x - 0.5) / demi;
						yp = q.y / haut_p;
						if (cochere && yp > 0.72 + 0.28 * sqrt(max(1.0 - dxp * dxp, 0.0))) {
							joue = 2;
						}
						detail = porte;
						float mx = fract(dxp * (cochere ? 1.0 : 0.5) + 0.5);
						float my = fract(yp * 3.0);
						if (mx > 0.18 && mx < 0.82 && my > 0.14 && my < 0.86 && yp < (cochere ? 0.66 : 0.8)) {
							// Panneaux moulurés : un filet clair en bas, un filet sombre en haut.
							detail = porte * (my > 0.80 ? 0.56 : (my < 0.20 ? 1.18 : 0.80));
						}
						if (!cochere && yp > 0.84) {
							detail = mix(vitre(vec2(dxp * 0.5 + 0.5, (yp - 0.84) / 0.16), g), LAMPE, nuit * 0.8);
							lum = 0.8;
						}
						if (dxp < 0.04 && cochere) {
							detail = porte * 0.5;
						}
						if (abs(dxp - 0.72) < 0.07 && abs(yp - 0.45) < 0.02 && !cochere) {
							detail = vec3(0.85, 0.72, 0.35);
						}
						if (q.y * h_etage < 0.16) {
							detail = c * 0.80;
						}
						if (joue != 0) {
							detail = embrasure(c, joue, glisse.x);
							lum = 0.0;
						} else {
							detail *= mix(0.70, 1.0, smoothstep(0.0, 0.09, 1.0 - yp));
						}
					} else if (dxp < 1.0 + 0.09 / demi * 0.5 && yp < 1.06) {
						detail = pierre * (yp > 1.0 ? 1.04 : 0.88);
					}
				} else if (etage < 1.0 && garage) {
					// Porte de garage à lames.
					if (dans_boite(vec2(fx, fy), vec2(0.1, -1.0), vec2(0.9, 0.7))) {
						int joue;
						vec2 q = creuser(vec2(fx, fy), vec2(0.1, 0.0), vec2(0.9, 0.7), glisse, 0.20 * creux, joue);
						float kg = hash1(graine * 23.9);
						vec3 tole = TON(kg < 0.45 ? vec3(0.90, 0.90, 0.88) : (kg < 0.7 ? vec3(0.55, 0.58, 0.62) : (kg < 0.85 ? vec3(0.22, 0.38, 0.30) : vec3(0.48, 0.32, 0.22))));
						detail = joue != 0 ? embrasure(c, joue, glisse.x) : tole * (1.0 - 0.14 * traits(q.y * 14.0, 0.25, px.y * 14.0)) * mix(0.72, 1.0, smoothstep(0.0, 0.05, 0.7 - q.y));
					} else if (dans_boite(vec2(fx, fy), vec2(0.07, -1.0), vec2(0.93, 0.74))) {
						detail = c * 0.8;
					}
				} else if (etage < 0.0) {
					// Le soupirail de la cave, quand le soubassement est assez haut.
					float sous = rdc * h_etage - y;
					if (rdc * h_etage - trottoir > 1.2 && abs(fx - 0.5) * cellule < 0.42 && sous > 0.35 && sous < 0.80) {
						detail = fract(fx * cellule * 6.0) < 0.22 ? vec3(0.34, 0.34, 0.38) : vec3(0.13, 0.13, 0.17);
					}
				} else {
					float haut_f = famille == 4 ? 0.9 : 0.84;
					float bas_f = famille == 4 ? 0.14 : (type_f == 1.0 ? 0.07 : 0.24);
					// La baie du séjour, côté jardin plus souvent que côté rue, et le volet roulant des maisons récentes.
					bool baie = neuf && etage < 1.0 && g > (cote == 2 ? 0.45 : 0.80);
					if (neuf) {
						haut_f = 0.82;
						bas_f = baie ? 0.05 : 0.36;
						if (baie) {
							largeur_f = min(largeur_f * 1.7, 0.72);
							x0 = 0.5 - largeur_f * 0.5;
							x1 = 0.5 + largeur_f * 0.5;
						}
					}
					float baisse = epoque == 3 && neuf ? (g < 0.5 ? 1.0 : (g < 0.72 ? 0.72 - 0.4 * hash1(g * 21.0) : (g > 0.93 ? 0.0 : 1.0))) : 1.0;
					vec2 p = vec2(fx, fy);
					vec2 a = vec2(x0, bas_f);
					vec2 b = vec2(x1, haut_f);
					float yf = (fy - bas_f) / (haut_f - bas_f);
					float dx = abs(fx - 0.5) / (largeur_f * 0.5);
					float arc = cintre ? step(yf, 0.86 + 0.14 * sqrt(max(1.0 - dx * dx, 0.0))) : 1.0;
					bool ferme = avec_volets && !cintre && g < (etage < 1.0 ? 0.4 : 0.07);
					vec3 bois = famille == 1 ? TON(vec3(0.34, 0.23, 0.17)) : vec3(0.95, 0.94, 0.92);
					if (dans_boite(p, a, b) && arc > 0.5) {
						if (ferme) {
							// Volets fermés.
							detail = teinte_volet * (0.98 - 0.14 * traits(fy * 28.0, 0.35, px.y * 28.0));
							if (abs(fx - 0.5) < 0.006 || yf < 0.03 || yf > 0.97) {
								detail = teinte_volet * 0.62;
							}
						} else {
							int joue;
							vec2 q = creuser(p, a, b, glisse, 0.19 * creux, joue);
							float xq = (q.x - x0) / largeur_f;
							float yq = (q.y - bas_f) / (haut_f - bas_f);
							float dq = abs(xq - 0.5) * 2.0;
							if (cintre && yq > 0.86 + 0.14 * sqrt(max(1.0 - dq * dq, 0.0))) {
								joue = 2;
							}
							bool allume = hash1(g * 7.7 + graine) > 0.45;
							vec3 verre_c = vitre(vec2(xq, yq), g);
							if (creux > 0.0) {
								vec3 dedans = piece(vec2(q.x * cellule, q.y * h_etage), vec2(cellule, h_etage), 3.4, fuite, g * 3.0 + graine, allume);
								verre_c = mix(verre_c, dedans * mix(vec3(0.50, 0.52, 0.60), allume ? (OUTPUT_IS_SRGB ? vec3(1.10, 0.90, 0.60) : vec3(1.20, 0.80, 0.42)) : vec3(0.10, 0.12, 0.20), nuit), creux * mix(0.46, 0.80, nuit));
							}
							if (g > 0.42 && g < 0.74 && abs(xq - 0.5) > 0.47 - 0.3 * yq) {
								// Rideaux clairs retenus sur les côtés.
								verre_c = mix(verre_c, (hash1(g * 31.0) > 0.5 ? vec3(0.97, 0.95, 0.90) : vec3(0.93, 0.88, 0.80)) * (0.88 + 0.12 * abs(sin(xq * 60.0))), 0.86);
							} else if (g > 0.9) {
								// Pièce éclairée : lueur chaude derrière la vitre.
								verre_c = mix(verre_c, vec3(1.0, 0.86, 0.56), 0.5);
							} else if (g < 0.2) {
								// Intérieur sombre.
								verre_c *= 0.72;
							}
							if (nuit > 0.0) {
								verre_c = mix(verre_c, allume ? mix(verre_c, LAMPE * (0.8 + 0.3 * hash1(g * 3.1)), 1.0 - 0.55 * creux) : verre_c * 0.25, nuit);
							}
							float m = 0.032;
							float verre = boite(q, a + m, b - m * 1.1, px) * (cintre ? step(yq, 0.83 + 0.14 * sqrt(max(1.0 - dq * dq * 1.2, 0.0))) : 1.0);
							float petits_bois = famille == 1 ? 6.0 : (type_f == 3.0 ? 3.0 : 2.0);
							float pb_y = famille == 1 ? 4.0 : (type_f == 1.0 ? 3.0 : (type_f == 2.0 ? 1.0 : 2.0));
							float croisee = max(1.0 - smoothstep(0.03, 0.03 + px.x / largeur_f * petits_bois, 0.5 - abs(fract(xq * petits_bois) - 0.5)),
									1.0 - smoothstep(0.03, 0.03 + px.y * 2.0 * pb_y, 0.5 - abs(fract(yq * pb_y) - 0.5)));
							lum = allume ? verre * (1.0 - croisee) : 0.0;
							detail = mix(bois, verre_c, verre * (1.0 - croisee));
							// L'ombre du linteau tombe sur la fenêtre.
							detail *= mix(0.66, 1.0, smoothstep(0.0, 0.055, haut_f - q.y));
							if (joue != 0) {
								detail = embrasure(famille == 2 || famille == 6 ? vec3(0.90, 0.86, 0.78) : c, joue, glisse.x);
								lum = 0.0;
							} else if (neuf && epoque == 3 && (yq > baisse || yq > 0.93)) {
								detail = vec3(0.92, 0.92, 0.90) * (yq > 0.93 ? 0.94 : 1.0 - 0.12 * traits(yq * 15.0, 0.25, px.y * 30.0));
								lum = 0.0;
							}
						}
					} else if (famille != 1 && dans_boite(p, vec2(x0 - 0.035, bas_f - 0.034), vec2(x1 + 0.035, bas_f))) {
						// L'appui de fenêtre, et son ombre juste dessous.
						detail = pierre * 1.08;
					} else if (famille != 1 && dans_boite(p, vec2(x0 - 0.030, bas_f - 0.058), vec2(x1 + 0.045, bas_f - 0.034))) {
						detail *= 0.76;
					} else if ((famille == 2 || famille == 6) && dans_boite(p, vec2(x0 - 0.05, bas_f - 0.04), vec2(x1 + 0.05, haut_f + 0.07))) {
						detail = vec3(0.90, 0.86, 0.78);
					} else if ((famille == 0 || famille == 5) && decor == 1.0 && dans_boite(p, vec2(x0 - 0.045, bas_f - 0.035), vec2(x1 + 0.045, haut_f + 0.05))) {
						detail = mix(c, vec3(0.98, 0.96, 0.91), 0.65);
					} else if ((famille == 0 || famille == 5) && decor == 2.0 && !cintre && fy > haut_f + 0.015 && fy < haut_f + 0.11 && abs(fx - 0.5) < (largeur_f * 0.62) * (1.0 - (fy - haut_f - 0.015) / 0.095)) {
						detail = c * 0.8;
					} else if ((famille == 0 || famille == 5) && decor == 3.0 && abs(fx - 0.5) < 0.028 && fy >= haut_f && fy < haut_f + 0.1) {
						detail = c * 0.76;
					} else if (famille != 1 && dans_boite(p, vec2(x0 - 0.03, haut_f), vec2(x1 + 0.03, haut_f + 0.06))) {
						detail = c * (fy > haut_f + 0.046 ? 1.08 : 0.88);
					} else if (avec_volets && !cintre && !ferme && fy > bas_f - 0.018 && fy < haut_f && abs(fx - 0.5) > largeur_f * 0.5 && abs(fx - 0.5) < largeur_f * 0.95 + 0.016) {
						// Volets ouverts : un cadre, des lames, et l'ombre qu'ils portent sur le mur.
						float dv = (abs(fx - 0.5) - largeur_f * 0.5) / (largeur_f * 0.45);
						if (fy < bas_f || dv > 1.0) {
							detail *= 0.74;
						} else {
							float yv = (fy - bas_f) / (haut_f - bas_f);
							bool cadre_v = dv < 0.12 || dv > 0.88 || yv < 0.04 || yv > 0.96 || abs(yv - 0.5) < 0.02;
							detail = teinte_volet * (cadre_v ? 1.02 : 0.94 - 0.16 * traits(fy * 28.0, 0.35, px.y * 28.0));
						}
					}
					// Balcon en fer forgé au premier étage (et parfois au deuxième).
					bool a_balcon = balcons && !neuf && cote == 0 && famille != 1 && hash1(graine * 2.7) > 0.4 && (etage > 0.5 && etage < 1.5 || (etage > 1.5 && etage < 2.5 && hash1(graine * 3.9) > 0.6));
					if (type_f == 1.0 && etage >= 1.0) {
						a_balcon = true;
					}
					if (a_balcon && fx > x0 - 0.06 && fx < x1 + 0.06 && fy > bas_f - 0.02 && fy < bas_f + 0.16) {
						float lisse = step(bas_f + 0.13, fy) + step(fy, bas_f);
						detail = mix(detail, vec3(0.12, 0.12, 0.16), clamp(traits(fx * 30.0, 0.3, px.x * 30.0) + lisse, 0.0, 1.0));
					} else if (g > (neuf ? 0.94 : 0.74) && etage >= 1.0 && fx > x0 - 0.02 && fx < x1 + 0.02 && fy > bas_f - 0.045 && fy < bas_f + 0.055) {
						// Jardinière fleurie sur l'appui de fenêtre.
						float kf = hash2(floor(vec2(u * 11.0, y * 14.0)) + graine);
						vec3 fleur = kf < 0.33 ? vec3(0.88, 0.34, 0.38) : (kf < 0.66 ? vec3(0.95, 0.64, 0.76) : vec3(0.96, 0.83, 0.42));
						detail = fy < bas_f ? vec3(0.55, 0.36, 0.26) : mix(vec3(0.36, 0.53, 0.32), fleur, step(0.55, hash2(floor(vec2(u * 11.0, y * 14.0)))));
						lum = 0.0;
					}
				}
				// Balcon filant sur toute la façade, porté par des consoles.
				if (filant && vrai_etage == etage_filant) {
					if (fy < 0.035) {
						detail = c * 0.76;
					}
				} else if (filant && vrai_etage == etage_filant - 1.0 && fy > 0.9 && abs(abs(fx - 0.5) - 0.38) < 0.035) {
					detail = c * 0.74;
				}
				// Descente de gouttière en zinc, ronde, avec son ombre à côté.
				if (cote != 1 && hash1(graine * 19.9) > 0.45 && longueur > 5.0 && y < y_haut - 0.5 && (etage >= 1.0 || !marchand)) {
					float dg = u - cellule;
					if (abs(dg) < 0.055) {
						detail = vec3(0.52, 0.56, 0.62) * (dg < -0.01 ? 1.12 : 0.88) * (1.0 - 0.25 * traits(y / 1.8, 0.05, large_pixel.y / 1.8));
						lum = 0.0;
					} else if (dg > 0.0 && dg < 0.13) {
						detail *= 0.78;
					}
				}
			}
			// Lumière : façade plus sombre au pied, plus claire en haut, ombre sous la corniche et sous le balcon.
			detail *= mix(0.88, 1.04, smoothstep(0.0, 9.0, y - mix(sol_mur.x, sol_mur.y, u / longueur)));
			if (cote != 1 && famille != 3 && famille != 7 && !neuf && sous_toit < 1.35 && sous_toit > 0.55) {
				detail *= mix(0.76, 1.0, (sous_toit - 0.55) / 0.8);
			}
			if (filant && y < etage_filant * h_etage - 0.14 && y > etage_filant * h_etage - 0.95) {
				detail *= mix(0.72, 1.0, (etage_filant * h_etage - 0.14 - y) / 0.81);
			}
		} else if (vertical > 0.5 && (style & 4) != 0 && longueur > 3.0) {
			// Cathédrale et églises : pierre de taille, contreforts, baies en ogive à vitraux, portail.
			float cellule = 4.6;
			float n = floor(longueur / cellule);
			float decal = (longueur - n * cellule) * 0.5;
			float cu = (u - decal) / cellule;
			float idx = floor(cu);
			float fx = fract(cu);
			float dx = abs(fx - 0.5);
			float bas = 3.5;
			float haut = y_haut - 3.0;
			// Appareil de pierre de taille.
			vec2 bl = vec2(u / 1.1, y / 0.5);
			vec2 wb = large_pixel / vec2(1.1, 0.5);
			bl.x += 0.5 * mod(floor(bl.y), 2.0);
			detail = c * mix(1.0, 0.94 + 0.10 * hash2(floor(bl) + graine), 1.0 - smoothstep(0.4, 1.4, wb.y));
			detail *= 1.0 - 0.12 * clamp(traits(bl.x, 0.025, wb.x) + traits(bl.y, 0.05, wb.y), 0.0, 1.0);
			bool dans_travee = idx >= 0.0 && idx < n;
			bool portail = dans_travee && idx == floor(n * 0.5) && hash1(graine * 3.1 + longueur) > 0.35 && longueur > 9.0;
			// Contreforts entre les travées, avec leur ombre et leurs ressauts.
			if (dans_travee && (fx < 0.085 || fx > 0.915) && y < y_haut - 2.0) {
				float ressaut = fract(y / 6.0);
				detail = detail * (fx < 0.085 ? 1.07 : 0.86) * (ressaut < 0.03 ? 0.72 : (ressaut < 0.07 ? 1.10 : 1.0));
			} else if (dans_travee && (fx < 0.13 || fx > 0.89) && y < y_haut - 2.0) {
				detail *= fx < 0.13 ? 0.76 : 0.92;
			}
			// Soubassement, bandeau et corniche à modillons.
			if (y < 1.1) {
				detail *= y > 1.02 ? 1.06 : 0.80;
			} else if (abs(y - 3.0) < 0.14) {
				detail = c * (y > 3.02 ? 1.05 : 0.76);
			}
			if (y > y_haut - 1.0) {
				detail = c * (y > y_haut - 0.45 ? (y > y_haut - 0.10 ? 1.06 : 0.88) : (fract(u / 0.7) < 0.45 ? 0.94 : 0.62));
			}
			float parvis = mix(sol_mur.x, sol_mur.y, (decal + (floor(n * 0.5) + 0.5) * cellule) / longueur);
			if (portail && y - parvis < 7.6) {
				// Portail : voussures, tympan et vantaux de bois ferrés.
				float yp = (y - parvis) / 6.4;
				float dp = dx / 0.3;
				float arc = yp < 0.6 ? 1.0 : step(dp, sqrt(max(1.0 - pow((yp - 0.6) / 0.4, 2.0), 0.0)));
				float arc_ext = yp < 0.6 ? step(dp, 1.22) : step(dp, 1.22 * sqrt(max(1.0 - pow((yp - 0.6) / 0.46, 2.0), 0.0)));
				if (dp < 1.0 && arc > 0.5 && yp < 1.0) {
					if (yp > 0.62) {
						detail = c * (0.78 + 0.1 * step(0.5, fract(dp * 3.0 + yp * 6.0)));
					} else {
						vec3 bois = vec3(0.40, 0.24, 0.16);
						detail = bois * (0.9 + 0.1 * step(0.5, fract(dx * cellule / 0.22)));
						if (dx < 0.006 * 4.6 / cellule + 0.004 || abs(fract(yp * 5.0) - 0.5) < 0.03) {
							detail = vec3(0.14, 0.12, 0.14);
						}
					}
				} else if (arc_ext > 0.5 && yp < 1.12) {
					detail = c * (0.74 + 0.16 * step(0.5, fract(dp * 9.0)));
				}
			} else if (dans_travee && y > bas && y < haut) {
				// Les baies : une ogive creusée dans la muraille, le vitrail au fond.
				float fy = (y - bas) / (haut - bas);
				float ogive = fy < 0.8 ? 1.0 : step(dx, 0.17 * sqrt(max(1.0 - pow((fy - 0.8) / 0.2, 2.0), 0.0)));
				if (dx < 0.17 && ogive > 0.5) {
					int joue;
					vec2 q = creuser(vec2(fx, fy), vec2(0.33, 0.0), vec2(0.67, 1.0), fuite / vec2(cellule, haut - bas), 0.55 * creux, joue);
					dx = abs(q.x - 0.5);
					fy = q.y;
					if (fy > 0.8 && dx > 0.17 * sqrt(max(1.0 - pow((fy - 0.8) / 0.2, 2.0), 0.0))) {
						joue = 2;
					}
					if (joue != 0) {
						detail = embrasure(c, joue, fuite.x);
					} else if (dx > 0.150) {
						detail = c * 0.80;
					} else {
						// Vitrail : petits verres colorés sertis de plomb, meneau central et rosace.
						float uv = (idx + q.x) * cellule;
						float yv = bas + fy * (haut - bas);
						vec2 cel = vec2(uv * 3.4, yv * 3.4);
						cel.y += 0.5 * mod(floor(cel.x), 2.0);
						float hv = hash2(floor(cel) + graine);
						vec3 vit = hv < 0.3 ? vec3(0.20, 0.32, 0.68) : (hv < 0.55 ? vec3(0.66, 0.20, 0.24) : (hv < 0.72 ? vec3(0.88, 0.72, 0.32) : (hv < 0.87 ? vec3(0.24, 0.52, 0.42) : vec3(0.50, 0.32, 0.62))));
						float plomb = clamp(traits(cel.x, 0.14, large_pixel.x * 3.4) + traits(cel.y, 0.14, large_pixel.y * 3.4), 0.0, 1.0);
						detail = mix(vit, vec3(0.10, 0.10, 0.14), plomb);
						detail = mix(detail, vec3(0.62, 0.74, 0.88), 0.16 * step(0.5, fract(uv * 0.4 + yv * 0.25)));
						detail = mix(detail, detail * 1.5 + vec3(0.2, 0.16, 0.08), nuit * 0.5);
						lum = 0.8;
						vec2 rose = vec2(dx * cellule, (fy - 0.74) * (haut - bas));
						float rr = length(rose);
						if ((dx < 0.012 && fy < 0.7) || abs(rr - 0.42) < 0.06 || (rr < 0.42 && abs(fract(atan(rose.y, rose.x) / 1.0472) - 0.5) > 0.44)) {
							detail = c * 0.8;
							lum = 0.0;
						}
						detail *= mix(0.62, 1.0, smoothstep(0.0, 0.10, 1.0 - fy));
					}
				} else if (dx < 0.205 && (fy < 0.8 ? 1.0 : step(dx, 0.205 * sqrt(max(1.0 - pow((fy - 0.8) / 0.24, 2.0), 0.0)))) > 0.5) {
					detail = c * (dx < 0.185 ? 0.80 : 1.05);
				}
			}
			detail *= mix(0.86, 1.04, smoothstep(0.0, 16.0, y));
		}
#endif

		if ((style & 32) != 0 && famille > 0 && vertical < 0.9) {
			// Le long de l'égout, et le long de la pente.
			vec2 aval = normale_monde.xz;
			float pli = length(aval);
			vec2 t = pli > 0.03 ? vec2(dot(pos_monde.xz, vec2(-aval.y, aval.x) / pli), dot(pos_monde.xz, aval / pli) / max(normale_monde.y, 0.2)) : pos_monde.xz;
			float wt = pixel_sol;
			if (famille == 1) {
				// Tuiles : l'onde de chaque rang, l'ombre au bout de la tuile, une de temps en temps plus cuite.
				vec2 k = floor(t / vec2(0.24, 0.36));
				float net = 1.0 - smoothstep(0.10, 0.30, wt);
				detail *= mix(1.0, 0.90 + 0.22 * hash2(k), net);
				detail *= 1.0 - 0.20 * traits(t.y / 0.36, 0.14, wt / 0.36) - 0.13 * net * step(0.62, fract(t.x / 0.24));
			} else if (famille == 2) {
				// Zinc et bac acier : les joints debout, d'un trait de lumière et d'une ombre.
				detail *= 1.0 - 0.20 * traits(t.x / 0.55, 0.09, wt / 0.55) + 0.10 * traits(t.x / 0.55 + 0.10, 0.06, wt / 0.55);
				detail *= 0.96 + 0.08 * bruit(t * vec2(1.8, 0.16));
			} else {
				float fer = clamp(traits(t.x / 0.8, 0.08, wt / 0.8) + traits(t.y / 1.6, 0.05, wt / 1.6), 0.0, 1.0);
				detail = mix(mix(c, vec3(0.70, 0.86, 0.92), 0.35 + 0.25 * hash2(floor(t / vec2(0.8, 1.6)))), vec3(0.96, 0.97, 0.97), fer * 0.85);
			}
		} else if ((style & 32) != 0) {
			// Ardoises : des rangs en quinconce, chacune avec sa nuance, l'ombre du rang du dessus.
			float x = (pos_monde.x + pos_monde.z) * 1.6;
			float rang = floor(y / 0.34);
			x += 0.5 * mod(rang, 2.0);
			float w = large_pixel.y / 0.34;
			float net = 1.0 - smoothstep(0.35, 1.2, w);
			detail *= mix(1.0, 0.92 + 0.17 * hash2(vec2(floor(x), rang)), net);
			detail = mix(detail, detail * vec3(0.90, 0.98, 1.10), step(0.78, hash2(vec2(floor(x), rang + 40.0))) * net);
			detail *= 1.0 - 0.17 * traits(y / 0.34, 0.12, w) - 0.08 * net * step(fract(x), 0.06);
		}
		if (vertical > 0.5 && (style & 16) != 0 && longueur > 2.5) {
			// Lucarnes dans le comble en ardoise.
			float cellule = 2.8 + 0.2 * float(int(graine) % 10);
			float n = floor(longueur / cellule);
			float decal = (longueur - n * cellule) * 0.5;
			float cu = (u - decal) / cellule;
			float idx = floor(cu);
			float fx = fract(cu);
			float fy = (y - (y_haut - 2.6)) / 2.0;
			if (idx >= 0.0 && idx < n && fy > 0.0 && fy < 1.0) {
				float dx = abs(fx - 0.5);
				float kl = hash1(graine * 27.1);
				float fronton = fy < 0.72 ? 1.0 : step(dx, 0.2 * (1.0 - (fy - 0.72) / 0.28));
				if (kl < 0.33) {
					fronton = fy < 0.72 ? 1.0 : step(dx, 0.2 * sqrt(max(1.0 - pow((fy - 0.72) / 0.28, 2.0), 0.0)));
				} else if (kl < 0.55) {
					fronton = step(fy, 0.8);
				}
				if (dx < 0.2 && fronton > 0.5) {
					detail = vec3(0.95, 0.94, 0.92);
					if (dx < 0.13 && fy > 0.12 && fy < 0.66) {
						bool allume = hash1(graine * 3.7 + idx) > 0.55;
						detail = vitre(vec2((fx - 0.37) / 0.26, (fy - 0.12) / 0.54), hash1(graine + idx));
						detail = mix(detail, allume ? LAMPE : detail * 0.25, nuit);
						lum = allume ? 1.0 : 0.0;
					}
				}
			}
		}
#endif
#ifdef SOLS
		if ((style & 64) != 0) {
			detail = chaussee(pos_monde.xz, detail, pixel_sol);
		}
		if ((style & 128) != 0) {
			vec3 pave = dallage(pos_monde.xz, detail, pixel_sol);
			// Des marches : le nez éclairé, l'ombre de la suivante au pied.
			float marche = fract(pos_monde.y / 0.16);
			float net = 1.0 - smoothstep(0.25, 0.8, large_pixel.y / 0.16);
			float escalier = mix(0.92, marche > 0.76 ? 1.07 : (marche < 0.18 ? 0.68 : 0.93), net);
			detail = mix(pave, detail * escalier, famille == 1 ? smoothstep(0.195, 0.21, longueur) : 0.0);
		}
#endif
		c = mix(c, detail, proche);
	}
	if (matiere > 0.0 && code % 256 != 48) {
		c = matiere_peinte(c, distance_vue, feuilles);
	}
	if (pluie > 0.0 && pos_monde.y < 300.0) {
#ifdef SOLS
		if (normale_monde.y > 0.72 && (style & 32) == 0) {
			// L'herbe boit : elle ne garde que les plus grandes flaques.
			float seuil = c.g > c.r * 1.1 && c.g > c.b * 1.25 ? 0.68 : 0.625;
			c = mix(c, mouiller(c, pos_monde, smoothstep(0.984, 0.997, normale_monde.y), seuil, normalize(CAMERA_POSITION_WORLD - pos_monde), distance_vue, pixel_sol, OUTPUT_IS_SRGB), pluie);
		} else
#endif
		{
			// Les murs foncent un peu ; les toits, qui boivent tout, davantage.
			c *= mix(vec3(1.0), mix(vec3(0.90, 0.92, 0.95), vec3(0.74, 0.78, 0.85), smoothstep(0.25, 0.6, normale_monde.y)), pluie);
		}
	}
	ALBEDO = c;
#ifdef SOLS
	if (code % 256 == 40) {
		NORMAL = normalize((VIEW_MATRIX * vec4(normale, 0.0)).xyz);
	}
#endif
	// Pas de reflet du ciel sur les aplats : sous Forward+, il voilait toute la ville d'un blanc bleuté.
	SPECULAR = 0.0;
	ROUGHNESS = 1.0;
	EMISSION = c * ((lum * proche + lueur_loin) * nuit * 0.75 + eclat * 0.8);
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	if (!LIGHT_IS_DIRECTIONAL) {
		// Lampes d'intérieur : la lumière s'éteint avec la distance, en deux aplats doux.
		float face = mix(0.45, 1.0, smoothstep(0.0, douceur, ndl));
		float portee = smoothstep(0.0, 0.5, ATTENUATION) * 0.6 + smoothstep(0.5, 0.9, ATTENUATION) * 0.4;
		DIFFUSE_LIGHT += face * portee * LIGHT_COLOR / PI;
	} else {
		// Trois aplats : l'ombre, une demi-teinte chaude où le soleil rase, la pleine lumière.
		float eclaire = smoothstep(0.0, douceur, ndl) * smoothstep(0.35, 0.65, ATTENUATION);
		float plein = smoothstep(0.24, 0.24 + douceur * 2.0, ndl);
#ifdef MURS
		// Un toit à l'ombre voit tout le ciel : il reste plus clair qu'un mur à l'ombre.
		vec3 ombre = teinte_ombre * (1.0 + 0.42 * smoothstep(0.15, 0.75, normale_monde.y));
#else
		vec3 ombre = teinte_ombre;
#endif
		vec3 teinte = mix(ombre, mix(vec3(0.90, 0.86, 0.84), vec3(1.0), plein), eclaire);
		float bord = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0) * eclaire * lueur_bord;
		DIFFUSE_LIGHT += (teinte + bord) * LIGHT_COLOR / PI;
	}
}
