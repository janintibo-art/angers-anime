shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;

// Le Tram Z, la rame qui n'est sur aucun plan : une toile couleur de nuit, des fils d'or, de cyan et de magenta qui
// coulent le long de ses flancs, et derrière ses vitres chaudes, des voyageurs de tous les siècles, cernés d'or.
// Rien ne clignote. UV.x dit ce qui est vitre ou feu, comme pour les vraies rames (vehicule.gdshaderinc).

#include "tram_z.gdshaderinc"

const vec3 OR = vec3(0.98, 0.78, 0.38);
const vec3 CYAN = vec3(0.36, 0.88, 0.94);
const vec3 MAGENTA = vec3(0.93, 0.38, 0.68);

varying flat float organe;
varying flat vec2 repere;
varying vec3 place;
varying vec3 normale_ici;
varying flat vec3 oeil;

void vertex() {
	organe = floor(UV.x + 0.0005);
	repere = vec2(fract(UV.x + 0.0005) * 10.0, UV.y);
	place = VERTEX;
	normale_ici = NORMAL;
	oeil = (CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz) * mat3(MODEL_MATRIX);
}

float ovale(vec2 p, vec2 r) {
	return (length(p / r) - 1.0) * min(r.x, r.y);
}

float boite(vec2 p, vec2 r, float rond) {
	vec2 q = abs(p) - r + rond;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - rond;
}

// Un voyageur de profil, en mètres depuis le menton (x vers l'arrière de la rame) : distance à son bord.
float voyageur(vec2 p, float sorte) {
	float d = min(ovale(p - vec2(0.0, 0.14), vec2(0.105, 0.135)), boite(p - vec2(0.0, -0.52), vec2(0.17, 0.47), 0.13));
	d = min(d, boite(p - vec2(0.0, -0.02), vec2(0.042, 0.08), 0.0));
	if (sorte < 1.0) {
		// Une couronne.
		float pointe = 0.09 * (1.0 - abs(fract((p.x + 0.105) / 0.07) - 0.5) * 2.0);
		d = min(d, max(abs(p.x) - 0.105, max(0.21 - p.y, (p.y - 0.265 - pointe) * 0.6)));
	} else if (sorte < 2.0) {
		// Un hennin, ce grand cône penché, et son voile.
		vec2 axe = normalize(vec2(0.42, 0.90));
		vec2 q = p - vec2(0.02, 0.18);
		float haut = dot(q, axe);
		float large = abs(dot(q, vec2(axe.y, -axe.x)));
		d = min(d, max(large - mix(0.105, 0.012, clamp(haut / 0.44, 0.0, 1.0)), max(-haut, haut - 0.44)));
		d = min(d, max(abs(p.x - 0.215 - 0.03 * sin(p.y * 9.0)) - 0.014, max(p.y - 0.56, 0.04 - p.y)));
	} else if (sorte < 3.0) {
		// Un heaume.
		d = min(d, boite(p - vec2(0.0, 0.15), vec2(0.125, 0.175), 0.07));
	} else if (sorte < 4.0) {
		// Un chaperon, large et rond.
		d = min(d, ovale(p - vec2(0.03, 0.265), vec2(0.20, 0.075)));
	}
	return d;
}

vec3 vitre(vec3 n, float le_long, float w) {
	float haut = place.y - repere.x;
	vec3 c = mix(vec3(0.95, 0.47, 0.30), vec3(1.0, 0.83, 0.48), smoothstep(-0.05, 0.85, haut));
	float d;
	bool cote = abs(n.x) > 0.6;
	if (cote) {
		float s = le_long / 0.92;
		float k = floor(s);
		float h = alea(k * 3.7);
		vec2 p = vec2((fract(s) - 0.5) * 0.92 + 0.12 * (alea(k * 9.1) - 0.5), haut - 0.20 - 0.10 * alea(k * 5.3));
		d = h < 0.26 ? 1.0 : voyageur(p, alea(k * 7.7) * 5.0);
	} else {
		// Celle qui conduit, avec son chignon et ses grosses lunettes orange.
		vec2 p = vec2(place.x, haut - 0.30) / 1.3;
		d = n.z * voiture.y < 0.0 && voiture.x < 9.0 ? 1.3 * min(voyageur(p, 9.0), length(p - vec2(0.0, 0.315)) - 0.062) : 1.0;
	}
	float vu = 1.0 - smoothstep(0.05, 0.12, w);
	c = mix(c, vec3(0.13, 0.08, 0.26), (1.0 - smoothstep(-w, w, d)) * vu);
	c = mix(c, vec3(1.0, 0.93, 0.68), (1.0 - smoothstep(0.007, 0.007 + w, abs(d))) * vu);
	if (!cote && d < 0.0) {
		vec2 q = vec2(abs(place.x) - 0.066, haut - 0.505);
		c = mix(c, vec3(1.0, 0.55, 0.16), 1.0 - smoothstep(0.050, 0.050 + w, length(q)));
	}
	// Les montants, tous les mètres vingt-cinq.
	float montant = abs(fract(le_long / 1.25) - 0.5) * 1.25;
	return mix(c, vec3(0.20, 0.13, 0.36), cote ? 1.0 - smoothstep(0.022, 0.022 + w, montant) : 0.0);
}

void fragment() {
	vec3 n = normalize(normale_ici);
	float w = clamp(max(fwidth(place.y), fwidth(place.z)), 0.002, 0.4);
	float le_long = voiture.x + place.z * voiture.y;
	float rangee;
	float passe = fil_passe(place, n, le_long, rangee);
	if (passe < 0.0) {
		discard;
	}
	vec3 c;
	if (organe > 0.5 && organe < 1.5) {
		c = vitre(n, le_long, w);
	} else if (organe > 3.5) {
		// Devant, deux phares couleur de lune ; derrière, deux braises.
		bool rouge = repere.y > 0.5;
		bool tete = voiture.x < 9.0;
		c = rouge ? MAGENTA : vec3(0.86, 1.0, 1.0);
		c *= rouge == tete ? 0.35 : 1.0;
	} else {
		c = mix(vec3(0.075, 0.060, 0.200), vec3(0.165, 0.125, 0.370), smoothstep(0.3, 3.3, place.y));
		// La toile, vue de près : une rangée sur deux prend mieux la lumière.
		c *= 1.0 + 0.30 * step(0.5, fract(rangee)) * (1.0 - smoothstep(0.012, 0.035, w));
		float biais = 1.0 - max(dot(n, normalize(oeil - place)), 0.0);
		c += vec3(0.30, 0.20, 0.62) * biais * biais * biais * 0.7;
		if (abs(n.y) < 0.6) {
			// Six fils qui se croisent et coulent vers l'arrière, avec leur lueur.
			for (int i = 0; i < 6; i++) {
				float f = float(i);
				float a = le_long * 0.36 - TIME * 0.50 + f * 1.05;
				float ici = place.y - 1.02 - 0.34 * sin(a) * cos(le_long * 0.10 + f * 0.7) - 0.10 * sin(le_long * 0.95 - TIME * 0.62 + f * 2.2);
				vec3 teinte = i == 1 || i == 4 ? CYAN : (i == 2 ? MAGENTA : OR);
				c += teinte * exp(-abs(ici) * 15.0) * 0.26;
				c = mix(c, teinte, 1.0 - smoothstep(0.017, 0.017 + w, abs(ici)));
			}
			// La frise du haut : deux filets d'or et un semis de losanges.
			float y = place.y - 2.90;
			float frise = max(1.0 - smoothstep(0.012, 0.012 + w, abs(abs(y) - 0.115)), 1.0 - smoothstep(0.052, 0.052 + w, abs(y) + abs(fract(le_long / 0.42) - 0.5) * 0.42));
			c = mix(c, OR, frise);
		}
	}
	// Là où le fil est en train de passer, il luit.
	c = mix(c, vec3(1.0, 0.95, 0.78), (1.0 - smoothstep(0.0, 1.3, passe)) * 0.9);
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(1.9));
}
