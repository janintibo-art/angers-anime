shader_type spatial;
render_mode cull_back, specular_disabled;

// Ombrage toon (aplats) + détails dessinés des façades.
// UV  : x = position le long du mur (m), y = hauteur du haut du mur (m)
// UV2 : x = style + 256 * graine, y = longueur du mur (m)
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
	float graine = float(code / 256);
	float proche = 1.0 - smoothstep(distance_details * 0.7, distance_details, distance_vue);

	if (style != 0 && proche > 0.0) {
		vec3 detail = c;
		float y = pos_monde.y;
		float y_haut = UV.y;
		float longueur = UV2.y;
		float u = UV.x;

		if (vertical > 0.5 && (style & 1) != 0 && longueur > 2.0) {
			float cellule = 2.9;
			float n = floor(longueur / cellule);
			float decal = (longueur - n * cellule) * 0.5;
			float cu = (u - decal) / cellule;
			float idx = floor(cu);
			float fx = fract(cu);
			float etage = floor(y / 3.2);
			float fy = fract(y / 3.2);
			bool dans = idx >= 0.0 && idx < n && y < y_haut - 1.0;
			float g = hash1(graine * 7.13 + idx * 1.7 + etage * 3.1);
			// Corniche en haut du mur et bandeau entre les étages.
			if (y > y_haut - 0.55 && y < y_haut - 0.2) {
				detail = c * 0.82;
			} else if (fy < 0.05 && etage >= 1.0) {
				detail = c * 0.9;
			}
			if (dans) {
				if (etage < 1.0 && (style & 2) != 0) {
					// Vitrine de commerce et store rayé.
					vec3 store = mix(vec3(0.80, 0.26, 0.30), vec3(0.22, 0.45, 0.66), step(0.5, hash1(graine + idx * 0.37)));
					store = mix(store, vec3(0.25, 0.55, 0.35), step(0.8, hash1(graine * 3.3 + idx)));
					if (boite(vec2(fx, fy), vec2(0.06, 0.04), vec2(0.94, 0.74)) > 0.5) {
						detail = vitre(vec2((fx - 0.06) / 0.88, (fy - 0.04) / 0.7), g);
						if (boite(vec2(fx, fy), vec2(0.42, 0.04), vec2(0.58, 0.6)) > 0.5) {
							detail = vec3(0.30, 0.22, 0.20);
						}
					} else if (fy > 0.78 && fy < 0.95) {
						float raye = step(0.5, fract(fx * 6.0));
						detail = mix(store, vec3(0.96, 0.94, 0.90), raye * 0.85);
					}
				} else {
					float cadre = boite(vec2(fx, fy), vec2(0.30, 0.24), vec2(0.70, 0.84));
					float verre = boite(vec2(fx, fy), vec2(0.335, 0.28), vec2(0.665, 0.80));
					if (cadre > 0.5) {
						detail = mix(vec3(0.95, 0.94, 0.92), vitre(vec2((fx - 0.335) / 0.33, (fy - 0.28) / 0.52), g), verre);
						if (verre > 0.5 && (abs(fx - 0.5) < 0.012 || abs(fy - 0.55) < 0.012)) {
							detail = vec3(0.95, 0.94, 0.92);
						}
					} else if (boite(vec2(fx, fy), vec2(0.27, 0.84), vec2(0.73, 0.9)) > 0.5) {
						// Linteau en pierre au-dessus de la fenêtre.
						detail = c * 0.86;
					} else if (volets && ((fx > 0.15 && fx < 0.29) || (fx > 0.71 && fx < 0.85)) && fy > 0.24 && fy < 0.84) {
						vec3 v = mix(vec3(0.42, 0.55, 0.62), vec3(0.45, 0.60, 0.42), step(0.55, hash1(graine * 1.9)));
						v = mix(v, vec3(0.92, 0.90, 0.86), step(0.8, hash1(graine * 5.1)));
						float lame = step(0.5, fract(fy * 28.0));
						detail = v * (0.9 + 0.1 * lame);
					}
					// Balcon en fer forgé au premier étage.
					if (balcons && etage > 0.5 && etage < 1.5 && hash1(graine * 2.7) > 0.45 && fx > 0.24 && fx < 0.76 && fy > 0.22 && fy < 0.40) {
						float barreau = step(0.7, fract(fx * 30.0));
						float lisse = step(0.36, fy) + step(fy, 0.235);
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
