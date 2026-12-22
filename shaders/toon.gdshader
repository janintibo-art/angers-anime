shader_type spatial;
render_mode cull_back, specular_disabled;

// Ombrage toon (aplats) + détails dessinés des façades.
// UV  : x = position le long du mur (m), y = hauteur du haut du mur (m)
// UV2 : x = style + 256 * (famille + 8 * (cote + 4 * graine)), y = longueur du mur (m)
// CUSTOM0 : direction du contour, puis w = niveau du rez-de-chaussée ; CUSTOM1 : x, y = le sol aux deux bouts
// du mur, compté depuis ce niveau (murs de la ville seulement, voir `avec_niveau`).
// Familles : 0 tuffeau, 1 colombages, 2 brique, 3 moderne, 4 monumental, 5 crépi, 6 moellon, 7 barre d'habitation.
// Côtés : 0 rue, 1 pignon aveugle, 2 cour.
// Styles : 1 fenêtres, 2 commerce, 4 église, 8 garde-corps ajouré (seul), 12 face de lucarne (seul), 20 tenture d'intérieur (seul), 16 lucarnes, 32 ardoise, 64 route, 128 pavés
// (avec la famille 1 : pavage qui suit le relief, UV2.y = sa raideur ; trop raide pour des pavés, ce sont des marches).

uniform vec3 couleur_ombre : source_color = vec3(0.66, 0.68, 0.90);
uniform float douceur : hint_range(0.001, 0.3) = 0.04;
uniform vec3 couleur_bande : source_color = vec3(0.92, 0.88, 0.79);
uniform float hauteur_bande = 1.6;
uniform float lueur_bord : hint_range(0.0, 1.0) = 0.18;
uniform float distance_details = 300.0;
uniform bool volets = true;
uniform bool balcons = true;
uniform float vent = 0.0;
// Hauteur du sol de l'objet : 0 pour la ville, l'altitude de la pièce pour un intérieur.
uniform float niveau_sol = 0.0;
// Murs de la ville : chaque bâtiment dit son niveau, et le sol devant ses murs.
uniform bool avec_niveau = false;
// Matière peinte (grain, taches, coulures) : 0 sans, 1 pour la ville et les salles.
uniform float matiere = 0.0;
// Personnages de Blender : leurs couleurs sont linéaires, alors que le rendu des téléphones et
// du Quest travaille en sRGB. Sans conversion, les peaux y viraient au brun presque noir.
uniform bool couleurs_de_blender = false;
// 0 le jour, 1 la nuit : allume les fenêtres et les vitrines.
global uniform float nuit;

varying vec3 pos_monde;
varying float vertical;
varying float distance_vue;
varying flat float code_plat;
varying vec3 normale_monde;
varying float feuillage;
varying float niveau;
varying flat vec2 sol_mur;

float hash1(float n) {
	return fract(sin(n * 12.9898) * 43758.5453);
}

float hash2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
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

// Matière façon décor d'anime peint : taches douces, grain de pinceau, coulures sous les
// rebords des murs, usure des sols. Le tout s'efface avec la distance.
vec3 matiere_peinte(vec3 c, float dist) {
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
	if (mur && feuillage < 0.5) {
		// Coulures verticales, comme le ruissellement de la pluie sous les rebords.
		float coulure = smoothstep(0.58, 0.80, bruit(vec2(p.x * 2.2, p.y * 0.18)));
		f -= 0.10 * coulure;
	} else if (!mur) {
		// Sol : zones d'usure plus sombres et reprises de teinte plus chaudes.
		float usure = smoothstep(0.2, 0.8, clamp((bruit3(p * 0.12 + 7.0) - 0.5) * 2.6, -1.0, 1.0));
		f -= 0.10 * usure;
		c = mix(c, c * vec3(1.06, 1.0, 0.90), smoothstep(0.55, 0.75, bruit(p * 0.3 + 3.0)) * 0.7);
		if (c.g > c.r * 1.1 && c.g > c.b * 1.25) {
			// Pelouse : touffes plus sombres ou plus jaunes, et brins de près.
			float touffes = smoothstep(0.3, 0.7, bruit3(p * 0.35 + 5.0));
			c = mix(c * vec3(0.90, 0.96, 0.86), c * vec3(1.15, 1.10, 0.80), touffes);
			f += 0.06 * (bruit(pt * 6.0) - 0.5) * (1.0 - smoothstep(5.0, 16.0, dist));
		} else {
			// Gravillons et mouchetures, seulement de près.
			f += 0.07 * (hash2(floor(pt * 22.0)) - 0.5) * (1.0 - smoothstep(6.0, 18.0, dist));
		}
	}
	// Légère variation de teinte (plus chaud ou plus froid) pour casser les aplats.
	float t = (bruit(p * 0.2 + 11.0) - 0.5) * 2.0;
	vec3 teinte = c * vec3(1.0 + 0.05 * t, 1.0, 1.0 - 0.05 * t);
	return mix(c, teinte * f, pres * matiere);
}

float boite(vec2 p, vec2 a, vec2 b) {
	// Bords adoucis sur la largeur d'un pixel : les cadres et les vitres ne scintillent plus de loin.
	vec2 w = max(fwidth(p) * 0.6, vec2(0.0001));
	vec2 dedans = smoothstep(a - w, a + w, p) * (1.0 - smoothstep(b - w, b + w, p));
	return dedans.x * dedans.y;
}

vec3 vitre(vec2 p, float g) {
	// Verre façon anime : dégradé bleu et reflet en diagonale.
	vec3 bas = vec3(0.22, 0.33, 0.52);
	vec3 haut = vec3(0.55, 0.72, 0.90);
	vec3 c = mix(bas, haut, clamp(p.y, 0.0, 1.0));
	float d = fract((p.x * 0.8 + p.y) * 1.3 + g);
	float reflet = step(0.55, d) * step(d, 0.72);
	return mix(c, vec3(0.88, 0.95, 1.0), reflet * 0.75);
}

vec3 moellon(vec2 p, float graine) {
	// Mur en moellons de schiste : pierres irrégulières et joints clairs.
	vec2 q = vec2(p.x / 0.44, p.y / 0.25);
	q.x += hash1(floor(q.y) * 1.3 + graine) * 0.9;
	vec2 f = fract(q);
	float t = hash2(floor(q) + graine);
	vec3 pierre = mix(vec3(0.44, 0.40, 0.43), vec3(0.64, 0.57, 0.50), t);
	if (t > 0.86) {
		pierre = vec3(0.76, 0.70, 0.60);
	}
	float joint = clamp(step(f.x, 0.08) + step(f.y, 0.14), 0.0, 1.0);
	return mix(pierre, vec3(0.80, 0.75, 0.66), joint * 0.9);
}

// Barre d'habitation des années 60 : fenêtres à volets roulants, loggias habitées, cages d'escalier.
// p : place dans la travée (0 à 1), lieu : numéro de travée et d'étage. Rend la couleur, et dans .a
// ce qui s'allume la nuit.
vec4 barre(vec2 p, vec2 lieu, float travees, float graine, vec3 c) {
	float genre = floor(hash1(graine * 27.1) * 3.0);
	float kt = hash1(graine * 8.3);
	vec3 touche = kt < 0.25 ? vec3(0.95, 0.66, 0.40) : (kt < 0.5 ? vec3(0.44, 0.68, 0.74) : (kt < 0.75 ? vec3(0.88, 0.50, 0.46) : vec3(0.64, 0.74, 0.48)));
	float g = hash2(lieu + graine * 1.7);
	vec3 res = c * ((p.y < 0.025 || p.x < 0.012) ? 0.84 : 1.0);
	float feu = 0.0;
	bool allume = hash1(g * 7.7 + graine) > 0.45;
	vec3 lampe = vec3(1.0, 0.80, 0.48) * (0.8 + 0.3 * hash1(g * 3.1));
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
				res = vec3(0.66, 0.68, 0.70) * (0.85 + 0.15 * step(0.12, fract(p.y * 18.0)));
			}
		} else {
			// Pavés de verre de la cage d'escalier.
			res = touche;
			if (abs(p.x - 0.5) < 0.2) {
				vec2 carreau = fract(vec2(p.x * 12.0, p.y * 11.0));
				res = vec3(0.70, 0.82, 0.86) * (0.84 + 0.16 * step(0.14, min(carreau.x, carreau.y)));
				res = mix(res, vec3(1.0, 0.86, 0.60), nuit * 0.6);
				feu = 0.7;
			}
		}
	} else if (loggia && p.x > 0.05 && p.x < 0.95 && p.y > 0.03 && p.y < 0.93) {
		res = c * 0.56;
		if (p.x > 0.2 && p.x < 0.8 && p.y < 0.84) {
			res = vitre(vec2(fract(p.x * 3.3), p.y), g) * 0.72;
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
			if (plein || p.y > 0.33 || fract(p.x * 16.0) < 0.22) {
				res = plein ? touche * (p.y > 0.33 ? 0.82 : 1.0) : vec3(0.90, 0.90, 0.88);
				feu = 0.0;
			}
		} else if (g < 0.22 && p.y < 0.43 + 0.05 * hash1(floor(p.x * 13.0) + g * 50.0)) {
			res = mix(vec3(0.30, 0.58, 0.30), vec3(0.94, 0.42, 0.48), step(0.72, hash1(floor(p.x * 26.0) + g * 70.0)));
			feu = 0.0;
		}
	} else if (!loggia) {
		if (genre == 0.0 && mod(lieu.x, 3.0) == 1.0 && lieu.y >= 1.0) {
			res = mix(res, touche, 0.85);
		}
		float large = lieu.y < 1.0 ? 0.18 : 0.27;
		float dx = abs(p.x - 0.5);
		if (dx < large && p.y > 0.31 && p.y < 0.82) {
			// Le volet roulant est plus ou moins baissé.
			float baisse = g < 0.16 ? 0.0 : (g < 0.45 ? 0.66 - 0.3 * hash1(g * 21.0) : 1.0);
			float yv = (p.y - 0.31) / 0.51;
			if (yv > baisse) {
				res = vec3(0.93, 0.92, 0.88) * (0.88 + 0.12 * step(0.25, fract(yv * 13.0)));
			} else if (dx > large - 0.03 || dx < 0.014 || yv < 0.07 || yv > 0.94) {
				res = vec3(0.97, 0.97, 0.96);
			} else {
				res = vitre(vec2(p.x * 2.0, yv), g);
				if (g > 0.6 && dx > large * (0.9 - 0.45 * yv)) {
					res = mix(res, vec3(0.97, 0.94, 0.88), 0.8);
				}
				res = mix(res, allume ? lampe : res * 0.25, nuit);
				feu = allume ? 1.0 : 0.0;
			}
		} else if (dx < large + 0.03 && p.y > 0.27 && p.y <= 0.31) {
			res = c * 0.78;
		}
	}
	return vec4(res, feu);
}

void vertex() {
	// Le code du mur est transmis sans interpolation : interpolé, il perdait en
	// précision sur les murs vus de biais et les détails se mélangeaient.
	code_plat = UV2.x;
	pos_monde = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	niveau = avec_niveau ? CUSTOM0.w : niveau_sol;
	sol_mur = avec_niveau ? CUSTOM1.xy : vec2(0.0);
	if (vent > 0.0) {
		// Arbres : chacun a sa teinte de vert, que seul le feuillage prend (UV.x vaut 0 sur le tronc).
		COLOR.rgb *= mix(vec3(1.0), INSTANCE_CUSTOM.rgb, UV.x);
	}
	if (vent > 0.0 && VERTEX.y > 2.2) {
		vec3 base = MODEL_MATRIX[3].xyz;
		float t = TIME * 1.4 + base.x * 0.13 + base.z * 0.11;
		float force = (VERTEX.y - 2.2) * vent;
		VERTEX.x += sin(t) * 0.05 * force;
		VERTEX.z += cos(t * 0.8) * 0.04 * force;
	}
	normale_monde = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	feuillage = (vent > 0.0 && VERTEX.y > 2.2) ? 1.0 : 0.0;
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
	// Ce que couvre un pixel sur le mur, en mètres (hors de tout branchement : le téléphone l'exige).
	vec2 large_pixel = vec2(fwidth(UV.x), fwidth(pos_monde.y));
	// Véhicules : une opacité de 0,60 brille la nuit de sa propre couleur (phares, feux, lanterne) ;
	// 0,68 est une vitre, éclairée du dedans (modeles.gd, `lumieres`).
	float eclat = 0.0;
	if (COLOR.a > 0.55 && COLOR.a < 0.72) {
		eclat = nuit;
		if (COLOR.a > 0.64) {
			c = mix(c, vec3(1.0, 0.80, 0.50), nuit);
		}
	}
	if (COLOR.a < 0.5 && vertical > 0.5) {
		// Château : moellons de schiste sombre, assises de tuffeau clair, meurtrières.
		float pres = 1.0 - smoothstep(180.0, 320.0, distance_vue);
		float uc = dot(pos_monde.xz, vec2(-normale_monde.z, normale_monde.x));
		float yc = pos_monde.y;
		vec3 schiste = moellon(vec2(uc, yc), 3.0) * vec3(0.72, 0.70, 0.78);
		c = mix(c, schiste, pres);
		float rang = fract(yc / 2.6);
		if (rang > 0.80) {
			vec2 bl = vec2(uc / 0.8, yc / 0.26);
			bl.x += step(0.5, fract(bl.y * 0.5)) * 0.5;
			vec2 fb = fract(bl);
			float joint = clamp(step(fb.x, 0.04) + step(fb.y, 0.1), 0.0, 1.0);
			c = couleur_bande * (0.95 + 0.06 * hash2(floor(bl))) * (1.0 - 0.12 * joint * pres);
		}
		float cm = uc / 6.5;
		float ym = (yc - niveau - 5.2) / 1.7;
		if (ym > 0.0 && ym < 1.0 && hash1(floor(cm) * 1.37) > 0.45) {
			float dxm = abs(fract(cm) - 0.5) * 6.5;
			if (dxm < 0.09) {
				c = vec3(0.07, 0.07, 0.10);
			} else if (dxm < 0.26) {
				c = couleur_bande * 0.92;
			}
		}
		c *= mix(0.86, 1.03, smoothstep(0.0, 14.0, yc - niveau));
	}
	if (feuillage > 0.5) {
		// Feuillage façon anime : dessous sombre, dessus clair, touffes éclairées.
		// Touffes en bouquets arrondis (bruit doux sur deux plans croisés), plus de blocs carrés.
		float touffe = 0.5 * bruit(vec2(pos_monde.x + 0.5 * pos_monde.z, pos_monde.y) * 1.9)
			+ 0.5 * bruit(vec2(pos_monde.z - 0.5 * pos_monde.x, pos_monde.y) * 1.9 + 13.0);
		touffe = smoothstep(0.30, 0.70, touffe);
		float haut_f = smoothstep(-0.35, 0.45, normale_monde.y);
		c = mix(c * vec3(0.62, 0.74, 0.78), c, haut_f);
		c = mix(c, c * 1.16 + vec3(0.06, 0.07, 0.0), smoothstep(0.58, 0.66, touffe) * smoothstep(0.15, 0.35, normale_monde.y));
		c = mix(c, c * 0.86, (1.0 - smoothstep(0.24, 0.32, touffe)) * (1.0 - smoothstep(0.4, 0.6, normale_monde.y)));
	}
	int code = int(code_plat + 0.5);
	int style = code % 256;
	if (style == 8) {
		// Garde-corps en fer forgé : barreaux, lisses et volutes, le reste est ajouré.
		float fer = step(0.72, fract(UV.x * 9.0)) + step(0.9, UV.y) + step(UV.y, 0.07)
				+ step(abs(fract(UV.x * 1.5) - 0.5), 0.05) * step(UV.y, 0.72) * step(0.5, UV.y);
		if (fer < 0.5) {
			discard;
		}
		c = vec3(0.12, 0.12, 0.16);
	}
	int famille = (code / 256) % 8;
	int cote = (code / 2048) % 4;
	float graine = float(code / 8192);
	if (style == 20) {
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
	}
	if (style == 12) {
		// Face avant d'une lucarne en volume : cadre clair et vitre à petits bois.
		c = vec3(0.95, 0.94, 0.92);
		if (UV.x > 0.16 && UV.x < 0.84 && UV.y > 0.1 && UV.y < 0.86) {
			c = vitre(vec2((UV.x - 0.16) / 0.68, (UV.y - 0.1) / 0.76), hash1(graine + floor(pos_monde.x)));
			if (abs(UV.x - 0.5) < 0.03 || abs(UV.y - 0.5) < 0.02) {
				c = vec3(0.95, 0.94, 0.92);
			}
		}
	}
	float proche = 1.0 - smoothstep(distance_details * 0.7, distance_details, distance_vue);
	float lueur_loin = 0.0;

	if (proche < 1.0 && vertical > 0.5 && (style & 1) != 0 && cote != 1) {
		// De loin, une façade garde la trace de ses fenêtres, allumées la nuit : elles se fondent
		// dans le mur avant de scintiller.
		vec2 q = vec2(UV.x / 3.0, (pos_monde.y - niveau) / 3.1);
		float net = 1.0 - smoothstep(0.25, 0.7, max(large_pixel.x / 3.0, large_pixel.y / 3.1));
		vec2 demi = famille == 3 ? vec2(0.47, 0.29) : vec2(0.23, 0.27);
		vec2 bord = max(large_pixel / vec2(6.0, 6.2), vec2(0.01));
		vec2 e = 1.0 - smoothstep(demi - bord, demi + bord, abs(fract(q) - vec2(0.5, 0.56)));
		float dessous = step(pos_monde.y - niveau, UV.y - 0.7);
		float fenetre = mix(famille == 3 ? 0.54 : 0.25, e.x * e.y, net) * dessous;
		float allume = mix(0.45, step(0.55, hash2(floor(q) + graine)), net);
		vec3 loin = mix(c, c * vec3(0.48, 0.60, 0.78), fenetre * 0.9);
		loin = mix(loin, vec3(1.0, 0.80, 0.48), nuit * fenetre * allume);
		lueur_loin = fenetre * allume * (1.0 - proche);
		c = mix(loin, c, proche);
	}
	if (style != 0 && proche > 0.0) {
		vec3 detail = c;
		float y = pos_monde.y - niveau;
		float y_haut = UV.y;
		float longueur = UV2.y;
		float u = UV.x;

		if (vertical > 0.5 && (style & 1) != 0 && cote == 1 && famille != 3 && famille != 4) {
			// Mur pignon aveugle : moellons apparents ou enduit nu, rive en haut.
			if (famille == 6 || hash1(graine * 12.7) > 0.35) {
				detail = moellon(vec2(u, y), graine);
			} else {
				detail = c * (0.93 + 0.04 * hash2(floor(vec2(u, y) * 0.7)));
			}
			if (y > y_haut - 0.3) {
				detail = c * 0.8;
			}
		} else if (vertical > 0.5 && (style & 1) != 0 && longueur > 2.0) {
			int st = cote == 2 ? style - (style & 2) : style;
			// Paramètres propres à chaque bâtiment, tirés de sa graine.
			float cellule = mix(2.4, 3.4, hash1(graine * 1.1));
			float h_etage = 3.0 + 0.1 * float(int(graine) % 7);
			float largeur_f = mix(0.34, 0.46, hash1(graine * 3.7));
			bool cintre = hash1(graine * 4.1) > 0.7;
			bool avec_volets = volets && hash1(graine * 5.3) > 0.35;
			bool chaines = hash1(graine * 6.1) > 0.5;
			if (famille == 1) { cellule = 2.2; h_etage = 2.9; largeur_f = 0.3; avec_volets = false; }
			if (famille == 3) { cellule = 1.6; h_etage = 3.4; }
			if (famille == 4) { cellule = 3.6; h_etage = 4.3; cintre = true; avec_volets = false; }
			if (famille == 6) { largeur_f = min(largeur_f, 0.38); }
			if (famille == 7) { cellule = 3.1; h_etage = 2.8; }
			// Caractère propre à chaque immeuble : type de fenêtre, décor et appareil de pierre.
			float type_f = float((int(graine) / 7) % 4);
			float decor = floor(hash1(graine * 25.9) * 4.0);
			float appareil = floor(hash1(graine * 26.3) * 4.0);
			if (famille == 1 || famille == 3 || famille == 4 || famille == 7) {
				type_f = 0.0;
			}
			if (type_f == 3.0) { largeur_f = min(largeur_f * 1.4, 0.6); cellule *= 1.2; avec_volets = false; }
			if (type_f == 2.0) { cintre = false; }
			if (type_f == 1.0) { largeur_f *= 0.9; h_etage += 0.2; }
			float n = max(floor(longueur / cellule), 1.0);
			cellule = longueur / n;
			float cu = u / cellule;
			float idx = floor(cu);
			float fx = fract(cu);
			// Rue en pente : le trottoir devant cette travée, et l'étage qui y sert de rez-de-chaussée. Les
			// étages restent d'équerre ; entre le trottoir et le rez-de-chaussée, c'est le soubassement.
			float trottoir = mix(sol_mur.x, sol_mur.y, (idx + 0.5) / n);
			float rdc = floor(trottoir / h_etage + 0.8);
			float vrai_etage = floor(y / h_etage);
			float etage = vrai_etage - rdc;
			float fy = fract(y / h_etage);
			bool dans = y < y_haut - 1.0;
			float g = hash1(graine * 7.13 + idx * 1.7 + vrai_etage * 3.1);
			float x0 = 0.5 - largeur_f * 0.5;
			float x1 = 0.5 + largeur_f * 0.5;
			float kv = hash1(graine * 1.9);
			vec3 teinte_volet = kv < 0.3 ? vec3(0.42, 0.55, 0.62) : (kv < 0.55 ? vec3(0.45, 0.60, 0.42) : (kv < 0.75 ? vec3(0.92, 0.90, 0.86) : (kv < 0.9 ? vec3(0.62, 0.30, 0.28) : vec3(0.55, 0.52, 0.70))));
			float porte_idx = floor(hash1(graine * 13.1) * n);
			float garage_idx = floor(hash1(graine * 14.3) * n);
			bool a_garage = hash1(graine * 15.7) > 0.6 && n >= 3.0 && garage_idx != porte_idx && famille != 4;
			bool cochere = (famille == 0 || famille == 4 || famille == 6) && hash1(graine * 16.9) > 0.68 && cellule > 2.6;
			// Le balcon filant est posé en vrai relief par le constructeur, qui le signale dans COLOR.a.
			bool filant = COLOR.a > 0.75 && COLOR.a < 0.95;
			float etage_filant = COLOR.a < 0.85 ? 2.0 : 1.0;
			bool bandes = famille == 3 && hash1(graine * 11.3) > 0.45 && y_haut > 11.0;

			// Fond du mur selon la famille.
			if (famille == 6) {
				detail = moellon(vec2(u, y), graine);
			} else if (famille == 2) {
				// Brique : rangs décalés et joints clairs.
				vec2 b = vec2(u / 0.25, y / 0.075);
				b.x += step(0.5, fract(b.y * 0.5)) * 0.5;
				vec2 f = fract(b);
				float joint = step(f.y, 0.16) + step(f.x, 0.05);
				detail = mix(c * (0.92 + 0.12 * hash2(floor(b))), vec3(0.86, 0.82, 0.76), clamp(joint, 0.0, 1.0) * 0.8);
			} else if (famille == 1 && etage >= 1.0) {
				// Colombages : poteaux, sablières et croix de Saint-André.
				float fxp = fract(u / (cellule * 0.5));
				float poteau = step(fxp, 0.09 / (cellule * 0.5) * 1.8);
				float sabliere = step(fy, 0.07) + step(0.93, fy) + step(abs(fy - 0.33), 0.03);
				float diag = 0.0;
				if (hash1(graine + idx * 2.1 + etage) > 0.5 && (fx < x0 - 0.06 || fx > x1 + 0.06)) {
					float lx = fx < 0.5 ? fx / (x0 - 0.06) : (fx - x1 - 0.06) / (0.94 - x1);
					diag = step(abs(lx - fy), 0.09) + step(abs(1.0 - lx - fy), 0.09);
				}
				if (poteau + sabliere + diag > 0.5) {
					detail = vec3(0.30, 0.20, 0.15);
				}
			} else if (famille == 4 && etage < 1.0) {
				// Rez-de-chaussée à refends.
				detail = c * (1.0 - 0.12 * step(fract(y / 0.45), 0.08));
			} else if (famille == 0 && appareil == 1.0) {
				// Refends horizontaux sur toute la hauteur.
				detail = c * (1.0 - 0.10 * step(fract(y / 0.5), 0.07));
			} else if ((famille == 0 || famille == 4) && appareil == 2.0) {
				// Pierre de taille : assises et joints visibles.
				vec2 b = vec2(u / 0.9, y / 0.42);
				b.x += step(0.5, fract(b.y * 0.5)) * 0.5;
				vec2 f = fract(b);
				detail = c * (0.96 + 0.07 * hash2(floor(b) + graine)) * (1.0 - 0.09 * clamp(step(f.x, 0.03) + step(f.y, 0.06), 0.0, 1.0));
			} else if (famille == 5 && appareil >= 2.0 && etage < 1.0) {
				// Rez-de-chaussée peint d'une autre teinte.
				detail = mix(c, appareil == 2.0 ? vec3(0.62, 0.66, 0.70) : vec3(0.80, 0.70, 0.58), 0.55);
			}
			if (famille == 4 && (fx < 0.07 || fx > 0.93)) {
				// Pilastres.
				detail = c * 1.04 + vec3(0.02);
			}
			// Chaînes d'angle en pierre.
			if (chaines && (famille == 0 || famille == 2 || famille == 5 || famille == 6) && (u < 0.55 || u > longueur - 0.55)) {
				float bloc = step(0.5, fract(y / 1.0));
				float large = u < 0.55 ? step(u, 0.3 + 0.25 * bloc) : step(longueur - u, 0.3 + 0.25 * bloc);
				if (large > 0.5) {
					detail = (famille == 2 || famille == 6) ? vec3(0.90, 0.86, 0.78) : c * 0.9 + vec3(0.03);
				}
			}
			// Soubassement et corniche.
			if (famille != 3 && y < rdc * h_etage + 0.8) {
				detail = rdc * h_etage - trottoir > 0.7 && famille != 7 && y < rdc * h_etage ? moellon(vec2(u, y), graine) * 0.92 : c * 0.8;
			} else if (etage < 0.0) {
				detail = c * 0.72;
			}
			if (y > y_haut - 0.55 && y < y_haut - 0.2) {
				detail = ((famille == 2 || famille == 6) ? vec3(0.88, 0.84, 0.76) : c * 0.82);
			} else if (fy < (appareil == 3.0 ? 0.11 : 0.05) && etage >= 1.0 && famille != 1 && famille != 2 && famille != 6) {
				detail = c * 0.9;
			}

			bool commerce = (st & 2) != 0;
			bool garage = a_garage && idx == garage_idx;
			if (etage < 1.0 && (commerce || idx == porte_idx || garage)) {
				// Vitrines et portes se comptent depuis le trottoir.
				fy = (y - trottoir) / h_etage;
			}
			if (dans && etage < 0.0 && (famille == 3 || famille == 7)) {
				detail = c * 0.72;
			} else if (dans && bandes && etage >= 1.0) {
				// Grand immeuble : bandes de balcons en béton et loggias dans l'ombre.
				vec3 garde = hash1(graine * 9.1) > 0.6 ? mix(vec3(0.30, 0.62, 0.66), vec3(0.93, 0.56, 0.30), step(0.5, hash1(graine * 8.3))) : c * 1.03;
				if (fy < 0.30) {
					detail = garde * (fy > 0.27 ? 0.8 : 1.0);
				} else if (fy < 0.93) {
					float fx2 = fract(fx * 2.0);
					detail = (fx2 > 0.14 && fx2 < 0.86 && fy < 0.88) ? vitre(vec2(fx2, (fy - 0.3) / 0.6), g) * 0.8 : c * 0.6;
				} else {
					detail = c * 0.84;
				}
				if (fx < 0.035) {
					detail = c * 0.9;
				}
			} else if (dans && famille == 7) {
				vec4 b = barre(vec2(fx, fy), vec2(idx, etage), n, graine, c);
				detail = b.rgb;
				lum = b.a;
			} else if (dans && famille == 3) {
				// Moderne : bandeaux vitrés et allèges colorées.
				vec3 allege = mix(vec3(0.85, 0.88, 0.92), mix(vec3(0.30, 0.62, 0.66), vec3(0.93, 0.56, 0.30), step(0.5, hash1(graine * 8.3))), step(0.55, hash1(graine * 9.1)));
				if (etage < 1.0) {
					if (fy > 0.04 && fy < 0.86) {
						detail = vitre(vec2(fx, fy), g);
						if (fx < 0.04 || fx > 0.96) { detail = vec3(0.35, 0.38, 0.44); }
					}
				} else if (fy > 0.32 && fy < 0.9) {
					detail = vitre(vec2(fx, (fy - 0.32) / 0.58), hash1(graine + etage));
					if (hash1(g * 5.1) > 0.5) {
						lum = 1.0;
						detail = mix(detail, vec3(0.95, 0.95, 0.85), nuit * 0.7);
					} else {
						detail *= 1.0 - 0.7 * nuit;
					}
					if (fx < 0.035 || fx > 0.965) { detail = vec3(0.35, 0.38, 0.44); }
				} else {
					detail = allege;
				}
			} else if (dans) {
				if (etage < 1.0 && commerce) {
					// Vitrine, store rayé ou enseigne.
					float k = hash1(graine + idx * 0.37);
					vec3 store = k < 0.25 ? vec3(0.80, 0.26, 0.30) : (k < 0.5 ? vec3(0.22, 0.45, 0.66) : (k < 0.75 ? vec3(0.25, 0.55, 0.35) : vec3(0.95, 0.70, 0.25)));
					bool devanture = hash1(graine * 3.3 + idx) > 0.55;
					float type_v = floor(hash1(graine * 5.9 + idx * 2.3) * 4.0);
					float k2 = hash1(graine * 6.7 + idx * 1.3);
					float pa = 0.42;
					float pb = 0.58;
					float base = 0.04;
					if (type_v == 1.0) { pa = 0.08; pb = 0.27; base = 0.14; }
					else if (type_v == 2.0) { pa = 0.49; pb = 0.51; base = 0.12; }
					else if (type_v == 3.0) { pa = 0.35; pb = 0.65; }
					if (boite(vec2(fx, fy), vec2(0.06, 0.04), vec2(0.94, 0.74)) > 0.5) {
						detail = mix(vitre(vec2((fx - 0.06) / 0.88, (fy - 0.04) / 0.7), g), vec3(1.0, 0.90, 0.70), nuit * 0.6);
						lum = 1.0;
						if (boite(vec2(fx, fy), vec2(pa, 0.04), vec2(pb, type_v == 2.0 ? 0.74 : 0.6)) > 0.5) {
							detail = devanture ? store * 0.6 : vec3(0.30, 0.22, 0.20);
							if (type_v == 3.0 && fy > 0.16 && abs(abs(fx - 0.5) - 0.07) < 0.055) {
								detail = vitre(vec2(fx, fy), g) * 0.75;
							}
						} else if (fy < base) {
							detail = devanture ? store * 0.6 : c * 0.74;
						}
					} else if (devanture && (fx < 0.06 || fx > 0.94 || fy < 0.04 || fy > 0.74) && fy < 0.96) {
						detail = store * 0.75;
						if (fy > 0.78 && fy < 0.93 && fx > 0.15 && fx < 0.85) {
							float lettre = step(0.45, fract(fx * 14.0)) * step(0.82, fy) * step(fy, 0.89);
							detail = mix(store * 0.45, vec3(0.98, 0.94, 0.80), lettre);
						}
					} else if (fy > 0.78 && fy < 0.95) {
						float raye = step(0.5, fract(fx * 6.0));
						detail = mix(store, vec3(0.96, 0.94, 0.90), raye * (k2 < 0.35 ? 0.0 : 0.85));
						if (k2 > 0.7) {
							// Bandeau d'enseigne sombre avec lettrage clair.
							float lettre = step(0.4, fract(fx * 11.0)) * step(0.82, fy) * step(fy, 0.9) * step(0.2, fx) * step(fx, 0.8);
							detail = mix(store * 0.32, vec3(0.98, 0.94, 0.80), lettre);
						}
					}
				} else if (etage < 1.0 && idx == porte_idx) {
					// Porte d'entrée ou porte cochère, avec son seuil.
					float kp = hash1(graine * 21.7);
					vec3 porte = kp < 0.2 ? vec3(0.16, 0.32, 0.26) : (kp < 0.4 ? vec3(0.45, 0.16, 0.18) : (kp < 0.6 ? vec3(0.18, 0.26, 0.42) : (kp < 0.78 ? vec3(0.45, 0.30, 0.18) : (kp < 0.9 ? vec3(0.45, 0.55, 0.62) : vec3(0.14, 0.14, 0.17)))));
					float demi = cochere ? 0.30 : 0.5 * 1.05 / cellule;
					float haut_p = cochere ? 0.92 : 0.72;
					float dxp = abs(fx - 0.5) / demi;
					float yp = fy / haut_p;
					float forme = cochere ? step(yp, 0.72 + 0.28 * sqrt(max(1.0 - dxp * dxp, 0.0))) : 1.0;
					if (dxp < 1.0 && yp < 1.0 && forme > 0.5) {
						detail = porte;
						float px = fract(dxp * (cochere ? 1.0 : 0.5) + 0.5);
						float py = fract(yp * 3.0);
						if (px > 0.18 && px < 0.82 && py > 0.14 && py < 0.86 && yp < (cochere ? 0.66 : 0.8)) {
							detail = porte * 0.78;
						}
						if (!cochere && yp > 0.84) {
							detail = vitre(vec2(dxp * 0.5 + 0.5, (yp - 0.84) / 0.16), g);
						}
						if (dxp < 0.04 && cochere) {
							detail = porte * 0.5;
						}
						if (abs(dxp - 0.72) < 0.07 && abs(yp - 0.45) < 0.02 && !cochere) {
							detail = vec3(0.85, 0.72, 0.35);
						}
						if (fy * h_etage < 0.16) {
							detail = c * 0.72;
						}
					} else if (dxp < 1.0 + 0.09 / demi * 0.5 && yp < 1.06) {
						detail = (famille == 2 || famille == 6) ? vec3(0.90, 0.86, 0.78) : c * 0.84;
					}
				} else if (etage < 1.0 && garage) {
					// Porte de garage à lames.
					if (boite(vec2(fx, fy), vec2(0.1, 0.0), vec2(0.9, 0.7)) > 0.5) {
						float kg = hash1(graine * 23.9);
						vec3 tole = kg < 0.45 ? vec3(0.90, 0.90, 0.88) : (kg < 0.7 ? vec3(0.55, 0.58, 0.62) : (kg < 0.85 ? vec3(0.22, 0.38, 0.30) : vec3(0.48, 0.32, 0.22)));
						detail = tole * (0.92 + 0.08 * step(0.5, fract(fy * 14.0)));
					} else if (boite(vec2(fx, fy), vec2(0.07, 0.0), vec2(0.93, 0.74)) > 0.5) {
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
					float yf = (fy - bas_f) / (haut_f - bas_f);
					float dx = abs(fx - 0.5) / (largeur_f * 0.5);
					float arc = cintre ? step(yf, 0.86 + 0.14 * sqrt(max(1.0 - dx * dx, 0.0))) : 1.0;
					float cadre = boite(vec2(fx, fy), vec2(x0, bas_f), vec2(x1, haut_f)) * arc;
					float m = 0.035;
					float verre = boite(vec2(fx, fy), vec2(x0 + m, bas_f + m), vec2(x1 - m, haut_f - m)) * (cintre ? step(yf, 0.83 + 0.14 * sqrt(max(1.0 - dx * dx * 1.2, 0.0))) : 1.0);
					vec3 bois = famille == 1 ? vec3(0.30, 0.20, 0.15) : vec3(0.95, 0.94, 0.92);
					bool ferme = avec_volets && !cintre && g < (etage < 1.0 ? 0.4 : 0.07);
					if (cadre > 0.5 && ferme) {
						// Volets fermés.
						float lame = step(0.5, fract(fy * 28.0));
						detail = teinte_volet * (0.88 + 0.1 * lame);
						if (abs(fx - 0.5) < 0.006) {
							detail = teinte_volet * 0.6;
						}
					} else if (cadre > 0.5) {
						float xw = (fx - x0) / largeur_f;
						vec3 verre_c = vitre(vec2(xw, yf), g);
						if (g > 0.42 && g < 0.74 && abs(xw - 0.5) > 0.47 - 0.3 * yf) {
							// Rideaux clairs retenus sur les côtés.
							verre_c = mix(verre_c, hash1(g * 31.0) > 0.5 ? vec3(0.97, 0.95, 0.90) : vec3(0.93, 0.88, 0.80), 0.86);
						} else if (g > 0.9) {
							// Pièce éclairée : lueur chaude derrière la vitre.
							verre_c = mix(verre_c, vec3(1.0, 0.86, 0.56), 0.5);
						} else if (g < 0.2) {
							// Intérieur sombre.
							verre_c *= 0.72;
						}
						bool allume = hash1(g * 7.7 + graine) > 0.45;
						if (nuit > 0.0) {
							verre_c = mix(verre_c, allume ? vec3(1.0, 0.80, 0.48) * (0.8 + 0.3 * hash1(g * 3.1)) : verre_c * 0.25, nuit);
						}
						lum = allume ? verre : 0.0;
						detail = mix(bois, verre_c, verre);
						float petits_bois = famille == 1 ? 6.0 : (type_f == 3.0 ? 3.0 : 2.0);
						float pb_y = famille == 1 ? 4.0 : (type_f == 1.0 ? 3.0 : (type_f == 2.0 ? 1.0 : 2.0));
						if (verre > 0.5 && (abs(fract((fx - x0) / largeur_f * petits_bois) - 0.5) > 0.47 || abs(fract(yf * pb_y) - 0.5) > 0.47)) {
							detail = bois;
						}
					} else if ((famille == 2 || famille == 6) && boite(vec2(fx, fy), vec2(x0 - 0.05, bas_f - 0.04), vec2(x1 + 0.05, haut_f + 0.07)) > 0.5) {
						detail = vec3(0.90, 0.86, 0.78);
					} else if ((famille == 0 || famille == 5) && decor == 1.0 && boite(vec2(fx, fy), vec2(x0 - 0.045, bas_f - 0.035), vec2(x1 + 0.045, haut_f + 0.05)) > 0.5) {
						detail = mix(c, vec3(0.98, 0.96, 0.91), 0.65);
					} else if ((famille == 0 || famille == 5) && decor == 2.0 && !cintre && fy > haut_f + 0.015 && fy < haut_f + 0.11 && abs(fx - 0.5) < (largeur_f * 0.62) * (1.0 - (fy - haut_f - 0.015) / 0.095)) {
						detail = c * 0.8;
					} else if ((famille == 0 || famille == 5) && decor == 3.0 && abs(fx - 0.5) < 0.028 && fy >= haut_f && fy < haut_f + 0.1) {
						detail = c * 0.76;
					} else if (famille != 1 && boite(vec2(fx, fy), vec2(x0 - 0.03, haut_f), vec2(x1 + 0.03, haut_f + 0.06)) > 0.5) {
						detail = c * 0.86;
					} else if (avec_volets && ((fx > x0 - largeur_f * 0.45 && fx < x0 - 0.01) || (fx > x1 + 0.01 && fx < x1 + largeur_f * 0.45)) && fy > bas_f && fy < haut_f && !cintre && !ferme) {
						vec3 v = teinte_volet;
						float lame = step(0.5, fract(fy * 28.0));
						detail = v * (0.9 + 0.1 * lame);
					}
					// Balcon en fer forgé au premier étage (et parfois au deuxième).
					bool a_balcon = balcons && cote == 0 && famille != 1 && hash1(graine * 2.7) > 0.4 && (etage > 0.5 && etage < 1.5 || (etage > 1.5 && etage < 2.5 && hash1(graine * 3.9) > 0.6));
					if (type_f == 1.0 && etage >= 1.0) {
						a_balcon = true;
					}
					if (a_balcon && fx > x0 - 0.06 && fx < x1 + 0.06 && fy > bas_f - 0.02 && fy < bas_f + 0.16) {
						float barreau = step(0.7, fract(fx * 30.0));
						float lisse = step(bas_f + 0.13, fy) + step(fy, bas_f);
						if (barreau + lisse > 0.5) {
							detail = vec3(0.12, 0.12, 0.16);
						}
					} else if (g > 0.74 && etage >= 1.0 && fx > x0 - 0.02 && fx < x1 + 0.02 && fy > bas_f - 0.045 && fy < bas_f + 0.055) {
						// Jardinière fleurie sur l'appui de fenêtre.
						float kf = hash2(floor(vec2(u * 11.0, y * 14.0)) + graine);
						vec3 fleur = kf < 0.33 ? vec3(0.92, 0.30, 0.36) : (kf < 0.66 ? vec3(0.98, 0.62, 0.78) : vec3(0.98, 0.85, 0.35));
						detail = fy < bas_f ? vec3(0.55, 0.36, 0.26) : mix(vec3(0.30, 0.56, 0.28), fleur, step(0.55, hash2(floor(vec2(u * 11.0, y * 14.0)))));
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
				// Descente de gouttière en zinc.
				if (cote != 1 && hash1(graine * 19.9) > 0.45 && longueur > 5.0 && famille != 3 && abs(u - cellule) < 0.055 && y < y_haut - 0.5 && (etage >= 1.0 || !commerce)) {
					detail = vec3(0.52, 0.56, 0.62) * (1.0 - 0.25 * step(fract(y / 1.8), 0.05));
				}
			}
			// Lumière : façade plus sombre au pied, plus claire en haut, ombre sous la corniche et sous le balcon.
			detail *= mix(0.90, 1.04, smoothstep(0.0, 9.0, y - mix(sol_mur.x, sol_mur.y, u / longueur)));
			if (cote != 1 && famille != 3 && famille != 7 && y > y_haut - 0.95 && y < y_haut - 0.35) {
				detail *= mix(0.80, 1.0, (y_haut - 0.35 - y) / 0.6);
			}
			if (filant && y < etage_filant * h_etage - 0.14 && y > etage_filant * h_etage - 0.75) {
				detail *= mix(0.80, 1.0, (etage_filant * h_etage - 0.14 - y) / 0.61);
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
			bl.x += step(0.5, fract(bl.y * 0.5)) * 0.5;
			vec2 fb = fract(bl);
			detail = c * (0.95 + 0.07 * hash2(floor(bl) + graine)) * (1.0 - 0.09 * clamp(step(fb.x, 0.025) + step(fb.y, 0.05), 0.0, 1.0));
			bool dans_travee = idx >= 0.0 && idx < n;
			bool portail = dans_travee && idx == floor(n * 0.5) && hash1(graine * 3.1 + longueur) > 0.35 && longueur > 9.0;
			// Contreforts entre les travées, avec leur ombre et leurs ressauts.
			if (dans_travee && (fx < 0.085 || fx > 0.915) && y < y_haut - 2.0) {
				float ressaut = step(fract(y / 6.0), 0.04);
				detail = c * (fx < 0.085 ? 1.05 : 0.9) * (1.0 - 0.2 * ressaut);
			} else if (dans_travee && (fx < 0.11 || fx > 0.89) && y < y_haut - 2.0) {
				detail *= 0.84;
			}
			// Soubassement, bandeau et corniche à modillons.
			if (y < 1.1) {
				detail *= 0.84;
			} else if (abs(y - 3.0) < 0.12) {
				detail = c * 0.86;
			}
			if (y > y_haut - 1.0) {
				detail = c * (y > y_haut - 0.45 ? 0.82 : (fract(u / 0.7) < 0.45 ? 0.72 : 0.95));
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
				float fy = (y - bas) / (haut - bas);
				float ogive = fy < 0.8 ? 1.0 : step(dx, 0.15 * sqrt(max(1.0 - pow((fy - 0.8) / 0.2, 2.0), 0.0)));
				if (dx < 0.15 && ogive > 0.5) {
					// Vitrail : petits verres colorés sertis de plomb, meneau central et rosace.
					vec2 cel = floor(vec2(u * 3.4, y * 3.4 + step(0.5, fract(u * 1.7)) * 0.5));
					float hv = hash2(cel + graine);
					vec3 vit = hv < 0.3 ? vec3(0.16, 0.28, 0.72) : (hv < 0.55 ? vec3(0.70, 0.16, 0.22) : (hv < 0.72 ? vec3(0.93, 0.74, 0.26) : (hv < 0.87 ? vec3(0.20, 0.55, 0.40) : vec3(0.50, 0.28, 0.66))));
					float plomb = step(0.86, fract(u * 3.4)) + step(0.86, fract(y * 3.4));
					detail = mix(vit, vec3(0.10, 0.10, 0.14), clamp(plomb, 0.0, 1.0));
					detail = mix(detail, detail * 1.5 + vec3(0.2, 0.16, 0.08), nuit * 0.5);
					lum = 0.8;
					vec2 rose = vec2(dx * cellule, (fy - 0.74) * (haut - bas));
					float rr = length(rose);
					if (dx < 0.012 && fy < 0.7) {
						detail = c * 0.8;
						lum = 0.0;
					} else if (abs(rr - 0.42) < 0.06 || (rr < 0.42 && abs(fract(atan(rose.y, rose.x) / 1.0472) - 0.5) > 0.44)) {
						detail = c * 0.8;
						lum = 0.0;
					}
				} else if (dx < 0.185 && (fy < 0.8 ? 1.0 : step(dx, 0.185 * sqrt(max(1.0 - pow((fy - 0.8) / 0.24, 2.0), 0.0)))) > 0.5) {
					detail = c * (dx < 0.165 ? 0.78 : 0.9);
				}
			}
			detail *= mix(0.88, 1.04, smoothstep(0.0, 16.0, y));
		}

		if ((style & 32) != 0) {
			// Rangs d'ardoises.
			float rang = step(fract(y / 0.34), 0.1);
			float decal_rang = step(0.5, fract(y / 0.68));
			float joint = step(fract((pos_monde.x + pos_monde.z) * 1.6 + decal_rang * 0.5), 0.05);
			detail *= 1.0 - 0.13 * rang - 0.06 * joint;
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
						detail = vitre(vec2((fx - 0.37) / 0.26, (fy - 0.12) / 0.54), hash1(graine + idx));
					}
				}
			}
		}
		if ((style & 64) != 0) {
			// Grain de l'asphalte.
			float grain = hash2(floor(pos_monde.xz * 3.0));
			detail *= 0.95 + 0.07 * grain;
		}
		if ((style & 128) != 0) {
			// Pavés.
			vec2 p = pos_monde.xz / 0.55;
			p.x += step(0.5, fract(p.y * 0.5)) * 0.5;
			vec2 f = fract(p);
			float joint = step(f.x, 0.07) + step(f.y, 0.07);
			float teinte = hash2(floor(p));
			float pave = (0.96 + 0.06 * teinte) * (1.0 - 0.1 * clamp(joint, 0.0, 1.0));
			// Des marches : le nez éclairé, l'ombre de la suivante au pied.
			float marche = fract(pos_monde.y / 0.16);
			float net = 1.0 - smoothstep(0.25, 0.8, large_pixel.y / 0.16);
			float escalier = mix(0.92, marche > 0.76 ? 1.07 : (marche < 0.18 ? 0.68 : 0.93), net);
			detail *= mix(pave, escalier, famille == 1 ? smoothstep(0.195, 0.21, longueur) : 0.0);
		}
		c = mix(c, detail, proche);
	}
	if (matiere > 0.0) {
		c = matiere_peinte(c, distance_vue);
	}
	ALBEDO = c;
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
		float eclaire = smoothstep(0.0, douceur, ndl) * smoothstep(0.35, 0.65, ATTENUATION);
		vec3 teinte = mix(couleur_ombre, vec3(1.0), eclaire);
		float bord = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0) * eclaire * lueur_bord;
		DIFFUSE_LIGHT += (teinte + bord) * LIGHT_COLOR / PI;
	}
}
