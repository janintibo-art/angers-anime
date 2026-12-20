shader_type spatial;
render_mode cull_back, specular_disabled;

// Ombrage toon (aplats) + détails dessinés des façades.
// UV  : x = position le long du mur (m), y = hauteur du haut du mur (m)
// UV2 : x = style + 256 * (famille + 8 * graine), y = longueur du mur (m)
// Familles : 0 tuffeau, 1 colombages, 2 brique, 3 moderne, 4 monumental, 5 crépi.
// Styles : 1 fenêtres, 2 commerce, 4 église, 16 lucarnes, 32 ardoise, 64 route, 128 pavés.

uniform vec3 couleur_ombre : source_color = vec3(0.66, 0.68, 0.90);
uniform float douceur : hint_range(0.001, 0.3) = 0.04;
uniform vec3 couleur_bande : source_color = vec3(0.92, 0.88, 0.79);
uniform float hauteur_bande = 1.6;
uniform float lueur_bord : hint_range(0.0, 1.0) = 0.18;
uniform float distance_details = 300.0;
uniform bool volets = true;
uniform bool balcons = true;
uniform float vent = 0.0;

varying vec3 pos_monde;
varying float vertical;
varying float distance_vue;

float hash1(float n) {
	return fract(sin(n * 12.9898) * 43758.5453);
}

float hash2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float boite(vec2 p, vec2 a, vec2 b) {
	return step(a.x, p.x) * step(p.x, b.x) * step(a.y, p.y) * step(p.y, b.y);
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

void vertex() {
	pos_monde = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (vent > 0.0 && VERTEX.y > 2.2) {
		vec3 base = MODEL_MATRIX[3].xyz;
		float t = TIME * 1.4 + base.x * 0.13 + base.z * 0.11;
		float force = (VERTEX.y - 2.2) * vent;
		VERTEX.x += sin(t) * 0.05 * force;
		VERTEX.z += cos(t * 0.8) * 0.04 * force;
	}
	vertical = 1.0 - abs((MODEL_MATRIX * vec4(NORMAL, 0.0)).y);
	distance_vue = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec3 c = COLOR.rgb;
	if (COLOR.a < 0.5 && vertical > 0.5) {
		float b = step(0.70, fract(pos_monde.y / hauteur_bande));
		c = mix(c, couleur_bande, b);
	}
	int code = int(UV2.x + 0.5);
	int style = code % 256;
	int famille = (code / 256) % 8;
	float graine = float(code / 2048);
	float proche = 1.0 - smoothstep(distance_details * 0.7, distance_details, distance_vue);

	if (style != 0 && proche > 0.0) {
		vec3 detail = c;
		float y = pos_monde.y;
		float y_haut = UV.y;
		float longueur = UV2.y;
		float u = UV.x;

		if (vertical > 0.5 && (style & 1) != 0 && longueur > 2.0) {
			// Paramètres propres à chaque bâtiment, tirés de sa graine.
			float cellule = mix(2.4, 3.4, hash1(graine * 1.1));
			float h_etage = mix(3.0, 3.6, hash1(graine * 2.3));
			float largeur_f = mix(0.34, 0.46, hash1(graine * 3.7));
			bool cintre = hash1(graine * 4.1) > 0.7;
			bool avec_volets = volets && hash1(graine * 5.3) > 0.35;
			bool chaines = hash1(graine * 6.1) > 0.5;
			if (famille == 1) { cellule = 2.2; h_etage = 2.9; largeur_f = 0.3; avec_volets = false; }
			if (famille == 3) { cellule = 1.6; h_etage = 3.4; }
			if (famille == 4) { cellule = 3.6; h_etage = 4.3; cintre = true; avec_volets = false; }
			float n = max(floor(longueur / cellule), 1.0);
			cellule = longueur / n;
			float cu = u / cellule;
			float idx = floor(cu);
			float fx = fract(cu);
			float etage = floor(y / h_etage);
			float fy = fract(y / h_etage);
			bool dans = y < y_haut - 1.0;
			float g = hash1(graine * 7.13 + idx * 1.7 + etage * 3.1);
			float x0 = 0.5 - largeur_f * 0.5;
			float x1 = 0.5 + largeur_f * 0.5;

			// Fond du mur selon la famille.
			if (famille == 2) {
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
			}
			if (famille == 4 && (fx < 0.07 || fx > 0.93)) {
				// Pilastres.
				detail = c * 1.04 + vec3(0.02);
			}
			// Chaînes d'angle en pierre.
			if (chaines && (famille == 0 || famille == 2 || famille == 5) && (u < 0.55 || u > longueur - 0.55)) {
				float bloc = step(0.5, fract(y / 1.0));
				float large = u < 0.55 ? step(u, 0.3 + 0.25 * bloc) : step(longueur - u, 0.3 + 0.25 * bloc);
				if (large > 0.5) {
					detail = famille == 2 ? vec3(0.90, 0.86, 0.78) : c * 0.9 + vec3(0.03);
				}
			}
			// Soubassement et corniche.
			if (famille != 3 && y < 0.8) {
				detail = c * 0.8;
			}
			if (y > y_haut - 0.55 && y < y_haut - 0.2) {
				detail = (famille == 2 ? vec3(0.88, 0.84, 0.76) : c * 0.82);
			} else if (fy < 0.05 && etage >= 1.0 && famille != 1 && famille != 2) {
				detail = c * 0.9;
			}

			if (dans && famille == 3) {
				// Moderne : bandeaux vitrés et allèges colorées.
				vec3 allege = mix(vec3(0.85, 0.88, 0.92), mix(vec3(0.30, 0.62, 0.66), vec3(0.93, 0.56, 0.30), step(0.5, hash1(graine * 8.3))), step(0.55, hash1(graine * 9.1)));
				if (etage < 1.0) {
					if (fy > 0.04 && fy < 0.86) {
						detail = vitre(vec2(fx, fy), g);
						if (fx < 0.04 || fx > 0.96) { detail = vec3(0.35, 0.38, 0.44); }
					}
				} else if (fy > 0.32 && fy < 0.9) {
					detail = vitre(vec2(fx, (fy - 0.32) / 0.58), hash1(graine + etage));
					if (fx < 0.035 || fx > 0.965) { detail = vec3(0.35, 0.38, 0.44); }
				} else {
					detail = allege;
				}
			} else if (dans) {
				if (etage < 1.0 && (style & 2) != 0) {
					// Vitrine, store rayé ou enseigne.
					float k = hash1(graine + idx * 0.37);
					vec3 store = k < 0.25 ? vec3(0.80, 0.26, 0.30) : (k < 0.5 ? vec3(0.22, 0.45, 0.66) : (k < 0.75 ? vec3(0.25, 0.55, 0.35) : vec3(0.95, 0.70, 0.25)));
					bool devanture = hash1(graine * 3.3 + idx) > 0.55;
					if (boite(vec2(fx, fy), vec2(0.06, 0.04), vec2(0.94, 0.74)) > 0.5) {
						detail = vitre(vec2((fx - 0.06) / 0.88, (fy - 0.04) / 0.7), g);
						if (boite(vec2(fx, fy), vec2(0.42, 0.04), vec2(0.58, 0.6)) > 0.5) {
							detail = devanture ? store * 0.6 : vec3(0.30, 0.22, 0.20);
						}
					} else if (devanture && (fx < 0.06 || fx > 0.94 || fy < 0.04 || fy > 0.74) && fy < 0.96) {
						detail = store * 0.75;
						if (fy > 0.78 && fy < 0.93 && fx > 0.15 && fx < 0.85) {
							float lettre = step(0.45, fract(fx * 14.0)) * step(0.82, fy) * step(fy, 0.89);
							detail = mix(store * 0.45, vec3(0.98, 0.94, 0.80), lettre);
						}
					} else if (fy > 0.78 && fy < 0.95) {
						float raye = step(0.5, fract(fx * 6.0));
						detail = mix(store, vec3(0.96, 0.94, 0.90), raye * 0.85);
					}
				} else {
					float haut_f = famille == 4 ? 0.9 : 0.84;
					float bas_f = famille == 4 ? 0.14 : 0.24;
					float yf = (fy - bas_f) / (haut_f - bas_f);
					float dx = abs(fx - 0.5) / (largeur_f * 0.5);
					float arc = cintre ? step(yf, 0.86 + 0.14 * sqrt(max(1.0 - dx * dx, 0.0))) : 1.0;
					float cadre = boite(vec2(fx, fy), vec2(x0, bas_f), vec2(x1, haut_f)) * arc;
					float m = 0.035;
					float verre = boite(vec2(fx, fy), vec2(x0 + m, bas_f + m), vec2(x1 - m, haut_f - m)) * (cintre ? step(yf, 0.83 + 0.14 * sqrt(max(1.0 - dx * dx * 1.2, 0.0))) : 1.0);
					vec3 bois = famille == 1 ? vec3(0.30, 0.20, 0.15) : vec3(0.95, 0.94, 0.92);
					if (cadre > 0.5) {
						detail = mix(bois, vitre(vec2((fx - x0) / largeur_f, yf), g), verre);
						float petits_bois = famille == 1 ? 6.0 : 2.0;
						if (verre > 0.5 && (abs(fract((fx - x0) / largeur_f * petits_bois) - 0.5) > 0.47 || abs(fract(yf * (famille == 1 ? 4.0 : 2.0)) - 0.5) > 0.47)) {
							detail = bois;
						}
					} else if (famille == 2 && boite(vec2(fx, fy), vec2(x0 - 0.05, bas_f - 0.04), vec2(x1 + 0.05, haut_f + 0.07)) > 0.5) {
						detail = vec3(0.90, 0.86, 0.78);
					} else if (famille != 1 && boite(vec2(fx, fy), vec2(x0 - 0.03, haut_f), vec2(x1 + 0.03, haut_f + 0.06)) > 0.5) {
						detail = c * 0.86;
					} else if (avec_volets && ((fx > x0 - largeur_f * 0.45 && fx < x0 - 0.01) || (fx > x1 + 0.01 && fx < x1 + largeur_f * 0.45)) && fy > bas_f && fy < haut_f && !cintre) {
						float kv = hash1(graine * 1.9);
						vec3 v = kv < 0.3 ? vec3(0.42, 0.55, 0.62) : (kv < 0.55 ? vec3(0.45, 0.60, 0.42) : (kv < 0.75 ? vec3(0.92, 0.90, 0.86) : (kv < 0.9 ? vec3(0.62, 0.30, 0.28) : vec3(0.55, 0.52, 0.70))));
						float lame = step(0.5, fract(fy * 28.0));
						detail = v * (0.9 + 0.1 * lame);
					}
					// Balcon en fer forgé au premier étage (et parfois au deuxième).
					bool a_balcon = balcons && famille != 1 && hash1(graine * 2.7) > 0.4 && (etage > 0.5 && etage < 1.5 || (etage > 1.5 && etage < 2.5 && hash1(graine * 3.9) > 0.6));
					if (a_balcon && fx > x0 - 0.06 && fx < x1 + 0.06 && fy > bas_f - 0.02 && fy < bas_f + 0.16) {
						float barreau = step(0.7, fract(fx * 30.0));
						float lisse = step(bas_f + 0.13, fy) + step(fy, bas_f);
						if (barreau + lisse > 0.5) {
							detail = vec3(0.12, 0.12, 0.16);
						}
					}
				}
			}
		} else if (vertical > 0.5 && (style & 4) != 0 && longueur > 3.0) {
			// Grandes baies d'église, vitraux colorés.
			float cellule = 4.6;
			float n = floor(longueur / cellule);
			float decal = (longueur - n * cellule) * 0.5;
			float cu = (u - decal) / cellule;
			float idx = floor(cu);
			float fx = fract(cu);
			float bas = 3.5;
			float haut = y_haut - 3.0;
			if (idx >= 0.0 && idx < n && y > bas && y < haut) {
				float fy = (y - bas) / (haut - bas);
				float dx = abs(fx - 0.5);
				float ogive = fy < 0.82 ? 1.0 : step(dx, 0.14 * (1.0 - (fy - 0.82) / 0.18));
				if (dx < 0.14 && ogive > 0.5) {
					vec2 cel = floor(vec2(u, y) * 2.2);
					float h = hash2(cel + graine);
					vec3 vit = h < 0.33 ? vec3(0.25, 0.35, 0.75) : (h < 0.66 ? vec3(0.75, 0.22, 0.28) : vec3(0.92, 0.75, 0.30));
					float plomb = step(0.88, fract(u * 2.2)) + step(0.88, fract(y * 2.2));
					detail = mix(vit, vec3(0.15, 0.14, 0.18), clamp(plomb, 0.0, 1.0));
				} else if (dx < 0.17 && ogive > 0.5) {
					detail = c * 0.8;
				}
			}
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
			float cellule = 3.4;
			float n = floor(longueur / cellule);
			float decal = (longueur - n * cellule) * 0.5;
			float cu = (u - decal) / cellule;
			float idx = floor(cu);
			float fx = fract(cu);
			float fy = (y - (y_haut - 2.6)) / 2.0;
			if (idx >= 0.0 && idx < n && fy > 0.0 && fy < 1.0) {
				float dx = abs(fx - 0.5);
				float fronton = fy < 0.72 ? 1.0 : step(dx, 0.2 * (1.0 - (fy - 0.72) / 0.28));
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
			detail *= (0.96 + 0.06 * teinte) * (1.0 - 0.1 * clamp(joint, 0.0, 1.0));
		}
		c = mix(c, detail, proche);
	}
	ALBEDO = c;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float eclaire = smoothstep(0.0, douceur, ndl) * smoothstep(0.35, 0.65, ATTENUATION);
	vec3 teinte = mix(couleur_ombre, vec3(1.0), eclaire);
	float bord = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0) * eclaire * lueur_bord;
	DIFFUSE_LIGHT += (teinte + bord) * LIGHT_COLOR / PI;
}
