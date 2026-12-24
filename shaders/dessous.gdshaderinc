// Le dessous d'Angers : les matières des galeries, la torche du roi, l'eau et la pénombre.
// Comme les salles (salle_corps.gdshaderinc), tout est peint et cuit d'avance ; seule la torche se calcule ici, en une
// ligne : elle marche pareil sur téléphone et sur PC.
#define SCHISTE 29
#define VIEILLE_BRIQUE 30
#define FONTE 31
#define BETON 32
#define TERRE 33
#define EAU 34
#define GRILLE_JOUR 35
#define OPUS 36
#define TUFFEAU 37
#define LUEUR 38
#define ROUILLE 39
#define PLANCHE 40
#define VERDURE 41
#define RIVIERE 42
#define ETOILES 43
#define MOSAIQUE 44
#define ARDOISE 45
#define SOL_ARDOISE 46
#define FENDUE 47

global uniform vec4 torche;          // où elle est (x, y, z), et sa force ; 0 : éteinte
global uniform vec4 penombre;        // la couleur du fond des galeries, et à quelle vitesse on s'y perd

varying vec3 ici;

// Des coulures sombres, des auréoles de salpêtre : ce que l'humidité écrit sur un vieux mur. p.y part du sol.
vec3 patine(vec3 c, vec2 p, float pres) {
	float tache = bruit2(p * vec2(0.55, 0.9) + 3.7);
	float sel = smoothstep(0.62, 0.80, bruit2(p * vec2(0.8, 1.3) + 21.0)) * smoothstep(0.25, 0.9, bruit2(p * 7.0));
	float coule = smoothstep(0.55, 0.92, bruit2(vec2(p.x * 3.1, p.y * 0.22 + 9.0)));
	c *= 0.86 + 0.24 * tache;
	c = mix(c, c * vec3(0.62, 0.66, 0.70), coule * 0.55);
	c = mix(c, vec3(0.86, 0.85, 0.80), sel * 0.34 * mix(0.5, 1.0, pres));
	// Le pied du mur boit l'eau du sol.
	float pied = 1.0 - smoothstep(0.05, 0.55 + 0.25 * tache, p.y);
	return mix(c, c * vec3(0.56, 0.66, 0.62), pied * 0.75);
}

// Des plaques de schiste couchées, de longueurs inégales, avec un fil d'or ici et là.
vec3 schiste(vec3 c, vec2 p, vec2 w, float pres) {
	float q = p.y / 0.115 + 0.55 * bruit2(p * vec2(0.9, 1.4));
	float rang = floor(q);
	float long = 0.34 + 0.40 * h1(rang * 2.3);
	float x = p.x / long + 5.0 * h1(rang * 7.7);
	float id = h2(vec2(floor(x), rang));
	c *= 0.74 + 0.46 * id;
	c = mix(c, c * vec3(1.16, 0.98, 0.84), step(0.78, h1(id * 31.0)) * 0.7);
	c = mix(c, vec3(0.62, 0.50, 0.36), step(0.93, h1(id * 53.0)) * 0.35);
	float jy = trait(q, 0.13, w.y / 0.115);
	float jx = trait(x, 0.022 / long, w.x / long);
	c *= 1.0 + 0.16 * smoothstep(0.62, 0.95, fract(q)) * pres;
	return c * (1.0 - 0.52 * clamp(max(jy, jx), 0.0, 1.0));
}

vec3 fonte(vec3 c, vec2 p, vec2 w, float pres) {
	// Un caisson tous les soixante-quinze centimètres de tour, une nervure, des points de rouille.
	vec2 q = vec2(p.x / 1.5, p.y / 0.74);
	vec2 f = abs(fract(q) - 0.5) * 2.0;
	float creux = smoothstep(0.80, 0.86, max(f.x, f.y));
	c *= mix(0.80, 1.14, creux);
	float rouille = smoothstep(0.56, 0.78, bruit2(p * vec2(1.7, 0.8) + 4.0)) * (0.5 + 0.5 * bruit2(p * 11.0));
	c = mix(c, vec3(0.58, 0.32, 0.20), rouille * 0.72);
	vec2 b = (fract(q * vec2(5.0, 3.0)) - 0.5) / vec2(5.0, 3.0) * vec2(1.5, 0.74);
	float tete = 1.0 - smoothstep(0.018, 0.026, length(b));
	c = mix(c, c * 1.35, tete * step(0.80, max(f.x, f.y)) * pres);
	return c * (1.0 - 0.35 * smoothstep(0.96, 0.99, max(f.x, f.y)));
}

vec3 beton(vec3 c, vec2 p, vec2 w, float pres) {
	// Les traces des planches du coffrage, et leurs trous.
	float x = p.y / 0.30;
	c *= 0.93 + 0.10 * h1(floor(x) * 3.1) + 0.08 * (bruit2(p * 1.3) - 0.5);
	c *= 1.0 - 0.16 * trait(x, 0.02, w.y / 0.30);
	c *= 1.0 - 0.14 * trait(p.x / 2.4, 0.006, w.x / 2.4);
	vec2 t = vec2(mod(p.x, 1.2) - 0.6, mod(p.y, 0.9) - 0.45);
	c *= 1.0 - 0.45 * (1.0 - smoothstep(0.018, 0.026, length(t))) * pres;
	float coule = smoothstep(0.62, 0.95, bruit2(vec2(p.x * 2.3, p.y * 0.25 + 2.0)));
	return mix(c, c * vec3(0.72, 0.74, 0.72), coule * 0.6);
}

// La roche taillée au pic : des bancs couchés, et les coups d'outil, rangée après rangée, tous dans le même sens ou presque.
vec3 terre(vec3 c, vec2 p, vec3 n, vec2 w, float pres) {
	float onde = bruit2(p * 0.8) + 0.5 * bruit2(p * 2.1 + 5.0);
	c *= 0.90 + 0.14 * onde;
	float banc = p.y * 3.4 + 0.55 * onde;
	c *= 0.95 + 0.10 * h1(floor(banc) * 3.7);
	c = mix(c, c * vec3(0.80, 0.76, 0.78), (1.0 - smoothstep(0.03, 0.10 + w.y * 3.4, abs(fract(banc) - 0.5))) * 0.55 * step(abs(n.y), 0.8));
	vec2 q = vec2(p.x + p.y * 0.55, p.y - p.x * 0.10) / vec2(0.17, 0.125);
	float rang = floor(q.y);
	q.x += 0.5 * mod(rang, 2.0) + 0.3 * h1(rang * 1.9);
	vec2 id = floor(q);
	vec2 f = fract(q) - 0.5;
	float a = h2(id + 7.0);
	float coup = smoothstep(0.42, 0.10, abs(f.x + 0.5 * f.y + 0.16 * (a - 0.5))) * smoothstep(0.50, 0.34, abs(f.y)) * step(0.22, a);
	float bord = smoothstep(0.02, 0.20, f.x + 0.5 * f.y) * coup;
	c *= 1.0 - 0.17 * (coup - bord) * pres;
	return c * (1.0 + 0.10 * bord * pres);
}

// La brique d'un siècle : quelques-unes trop cuites, d'autres pâles, et deux ou trois qui manquent.
vec3 vieille_brique(vec3 c, vec2 p, vec2 w, float pres) {
	const vec2 t = vec2(0.235, 0.078);
	float rang = floor(p.y / t.y);
	vec2 q = vec2(p.x / t.x + 0.5 * mod(rang, 2.0), p.y / t.y);
	vec2 id = floor(q);
	float a = h2(id + 3.0), b = h2(id * 1.7 + 11.0);
	vec3 d = c * (0.84 + 0.26 * a);
	d = mix(d, vec3(0.40, 0.20, 0.22), step(0.90, b) * 0.62);
	d = mix(d, vec3(0.84, 0.60, 0.44), step(b, 0.09) * 0.55);
	d = mix(d, vec3(0.20, 0.13, 0.14), step(0.988, b) * 0.85);
	vec2 f = fract(q) * t;
	d *= 1.0 + 0.10 * smoothstep(t.y - 0.022, t.y - 0.012, f.y) * pres - 0.10 * smoothstep(0.024, 0.012, f.y) * pres;
	vec2 ww = w / t;
	float j = clamp(max(trait(q.x, 0.011 / t.x, ww.x), trait(q.y, 0.011 / t.y, ww.y)), 0.0, 1.0);
	return mix(d, vec3(0.66, 0.58, 0.50), j * 0.52);
}

// La mousse : des coussins ronds, clairs dessus et noirs entre eux.
vec3 verdure(vec3 c, vec2 p, float pres) {
	vec2 q = p * 9.0;
	float pre = 9.0;
	vec2 id = vec2(0.0);
	for (int i = -1; i <= 1; i++) {
		for (int k = -1; k <= 1; k++) {
			vec2 g = floor(q) + vec2(float(i), float(k));
			float d = length(q - g - vec2(h2(g), h2(g + 31.0)));
			id = d < pre ? g : id;
			pre = min(pre, d);
		}
	}
	float a = h2(id + 5.0);
	c *= 0.62 + 0.50 * a;
	c = mix(c, vec3(0.62, 0.70, 0.30), step(0.80, a) * 0.45);
	return c * mix(1.0, 1.16 - 0.75 * smoothstep(0.15, 0.75, pre), pres);
}

// Petits moellons carrés, et trois lits de briques tous les quatre-vingts centimètres.
vec3 opus(vec3 c, vec2 p, vec2 w) {
	float y = mod(p.y, 0.80);
	if (y > 0.62) {
		return appareil(vec3(0.72, 0.38, 0.27), vec2(p.x, y - 0.62), vec2(0.36, 0.06), 0.5, 0.0, 0.012, vec3(0.82, 0.76, 0.68), w);
	}
	return appareil(c, p, vec2(0.135, 0.103), 0.5, 0.6, 0.016, vec3(0.84, 0.79, 0.70), w);
}

vec3 tuffeau(vec3 c, vec2 p, vec2 w, float pres) {
	c = appareil(c, p, vec2(0.62, 0.31), 0.5, 0.45, 0.008, c * 0.66, w);
	c *= 1.0 + 0.10 * (bruit2(p * 0.9) - 0.5) + 0.06 * (bruit2(p * 13.0) - 0.5) * pres;
	return c;
}

// La grille du caniveau, vue d'en dessous : des barreaux noirs, et l'heure qu'il est dehors.
vec3 grille_jour(vec2 p, vec2 w) {
	vec3 ciel = mix(mix(vec3(0.86, 0.95, 1.0), vec3(1.0, 0.72, 0.46), smoothstep(0.05, 0.3, nuit) * (1.0 - smoothstep(0.5, 0.9, nuit))), vec3(0.20, 0.27, 0.52), smoothstep(0.5, 0.95, nuit));
	float b = max(trait(p.x / 0.095, 0.42, w.x / 0.095), trait(p.y / 0.31, 0.10, w.y / 0.31));
	return mix(ciel * 1.12, vec3(0.06, 0.07, 0.10), clamp(b, 0.0, 1.0));
}

// L'eau qui file : des traits clairs couchés dans le courant, plus vifs au milieu. p.x suit la pente, p.y va d'un bord à l'autre.
vec3 eau_du_dessous(vec3 c, vec2 p, out float brille) {
	float t = TIME;
	float bord = abs(p.y);
	float a = bruit2(vec2(p.x * 1.5 - t * 1.15, p.y * 3.4));
	float b = bruit2(vec2(p.x * 3.3 - t * 1.9 + 7.0, p.y * 6.0 + 3.0));
	float ride = smoothstep(0.60, 0.68, a * 0.6 + b * 0.5);
	float fil = smoothstep(0.70, 0.76, bruit2(vec2(p.x * 0.8 - t * 1.5, p.y * 9.0 + 11.0)));
	c *= 0.72 + 0.36 * a;
	c = mix(c, vec3(0.62, 0.84, 0.82), ride * 0.34 + fil * 0.22);
	c = mix(c, vec3(0.86, 0.94, 0.90), smoothstep(0.82, 0.96, bord + 0.12 * (b - 0.5)) * 0.42);
	brille = ride * 0.6 + 0.4 * fil;
	return c;
}

// Le fond de la Maine, vu du salon aux hublots : le jour d'en haut, des herbes qui ondulent, des bancs de petits poissons.
vec3 riviere(vec2 p) {
	float t = TIME;
	float haut = clamp((p.y + 1.6) / 5.4, 0.0, 1.0);
	vec3 c = mix(vec3(0.05, 0.20, 0.22), vec3(0.24, 0.58, 0.52), haut);
	c = mix(c, vec3(0.10, 0.16, 0.34), 0.55 * smoothstep(0.4, 0.95, nuit));
	float x = p.x + p.y * 0.45;
	float rayon = smoothstep(0.52, 0.86, bruit2(vec2(x * 0.9 + t * 0.05, 3.0)) * 0.6 + bruit2(vec2(x * 2.3 - t * 0.08, 9.0)) * 0.5);
	c += vec3(0.20, 0.30, 0.22) * rayon * haut * (1.0 - 0.7 * nuit);
	for (int i = 0; i < 3; i++) {
		float k = float(i);
		vec2 q = vec2(p.x * (1.9 - 0.4 * k) + k * 7.3, p.y + 1.9 - 0.2 * k);
		q.x += 0.16 * sin(t * 0.7 + q.y * 1.7 + k * 2.0) * max(q.y, 0.0);
		float id = floor(q.x);
		float h = 0.6 + 1.7 * h1(id * 3.1 + k * 17.0);
		float w = 0.20 * (1.0 - q.y / h) * (0.6 + 0.5 * h1(id + 5.0));
		float herbe = step(abs(fract(q.x) - 0.5), w) * step(q.y, h);
		c = mix(c, mix(vec3(0.05, 0.22, 0.20), vec3(0.10, 0.36, 0.26), k / 2.0), herbe * 0.85);
	}
	for (int i = 0; i < 2; i++) {
		float k = float(i);
		float sens = i == 0 ? 1.0 : -1.0;
		vec2 q = vec2(p.x * sens + t * (0.34 + 0.16 * k), p.y - 0.5 - 1.1 * k + 0.12 * sin(t * 0.6 + k)) / vec2(0.62, 0.40);
		vec2 id = floor(q);
		float la = step(0.70, h2(id + k * 13.0)) * step(abs(id.y), 1.0);
		vec2 f = (fract(q) - 0.5 + 0.18 * (vec2(h2(id + 3.0), h2(id + 9.0)) - 0.5)) * vec2(0.62, 0.40);
		float corps = smoothstep(1.0, 0.86, length(f / vec2(0.115, 0.042)));
		float queue = step(-0.18, f.x) * step(f.x, -0.09) * step(abs(f.y + 0.012 * sin(t * 9.0 + id.x * 3.0)), (-0.09 - f.x) * 0.62);
		vec3 argent = mix(vec3(0.62, 0.80, 0.78), vec3(0.30, 0.48, 0.50), smoothstep(-0.02, 0.03, f.y));
		c = mix(c, argent, clamp(corps + queue, 0.0, 1.0) * la * 0.85);
		c = mix(c, vec3(0.04, 0.08, 0.10), smoothstep(0.012, 0.008, length(f - vec2(0.075, 0.008))) * la);
	}
	return c;
}

// La voûte de Mithra : le ciel d'une nuit d'hiver, à fresque, avec les sept planètes un peu plus grosses que les étoiles.
vec3 etoiles(vec3 c, vec2 p, vec2 w, float pres) {
	c *= 0.82 + 0.30 * bruit2(p * 0.8);
	vec2 q = p / 0.46;
	vec2 id = floor(q);
	vec2 f = (fract(q) - 0.5 + 0.56 * (vec2(h2(id), h2(id + 17.0)) - 0.5)) * 0.46;
	float r = 0.026 + 0.034 * h2(id + 5.0);
	float a = atan(f.y, f.x) + 3.0 * h2(id + 2.0);
	float branche = r * (0.52 + 0.48 * abs(cos(a * 4.0)));
	float eclat = smoothstep(branche + max(w.x, 0.002), branche - max(w.x, 0.002), length(f)) * step(0.24, h2(id + 31.0));
	vec3 orr = mix(vec3(0.98, 0.80, 0.42), vec3(1.0, 0.94, 0.80), h2(id + 8.0));
	return mix(c, orr, eclat);
}

// Petites pierres carrées : un fond clair, des vagues bleues, un liseré rouge tous les mètres.
vec3 mosaique(vec3 c, vec2 p, vec2 w) {
	vec2 q = p / 0.042;
	vec2 id = floor(q);
	vec2 m = (id + 0.5) * 0.042;
	vec2 g = mod(m, 1.0) - 0.5;
	float bord = max(abs(g.x), abs(g.y));
	float vague = abs(g.y - 0.13 * sin(g.x * 12.566)) - 0.05;
	float rond = abs(length(g) - 0.19);
	c = mix(c, vec3(0.20, 0.38, 0.56), step(vague, 0.0) * step(bord, 0.36));
	c = mix(c, vec3(0.72, 0.30, 0.22), step(0.43, bord) + step(rond, 0.022));
	c = mix(c, vec3(0.93, 0.74, 0.36), step(length(g), 0.09));
	c *= 0.84 + 0.30 * h2(id);
	float j = clamp(max(trait(q.x, 0.14, w.x / 0.042), trait(q.y, 0.14, w.y / 0.042)), 0.0, 1.0);
	return mix(c, vec3(0.50, 0.46, 0.42), j * 0.5);
}

// Une rangée de lames debout, serrées comme les feuillets d'un livre : leur teinte, l'arête claire d'un côté, l'ombre de l'autre.
vec3 lames_d_ardoise(vec3 c, vec2 p, float large, float haute, vec2 w, float force) {
	// Penchées, et jamais deux de la même largeur : sinon, ce sont des planches.
	float x = (p.x + p.y * 0.105) / large;
	x += 1.25 * bruit2(vec2(x * 0.62 + 4.0, 0.21 * p.y / haute));
	float col = floor(x);
	float f = fract(x);
	float y = p.y / (haute * (0.55 + 0.9 * h1(col * 1.7))) + 9.0 * h1(col * 5.3) + (f - 0.5) * (h1(col * 9.1) - 0.5) * 0.9 * large;
	float id = h2(vec2(col, floor(y)));
	float wx = w.x / large;
	c *= 1.0 + force * (id - 0.5);
	c *= 1.0 + force * 0.9 * (1.0 - smoothstep(0.0, 0.07 + wx, f)) - force * 1.1 * smoothstep(0.93 - wx, 1.0, f);
	c *= 1.0 - force * 1.2 * trait(y, 0.018 / haute, w.y / haute);
	return c;
}

// L'ardoise à vif, dans la mine. Le fil de la pierre est debout : des lames, des feuillets, et leur grain. Çà et là les
// cannelures des fleurets, un fil de calcite, un peu de rouille. `brille` : là où l'eau ruisselle.
vec3 ardoise(vec3 c, vec2 p, vec2 w, float pres, out float brille) {
	float tache = bruit2(vec2(p.x * 0.35, p.y * 0.10));
	c *= 0.86 + 0.26 * tache;
	c = lames_d_ardoise(c, p, 1.35, 6.2, w, 0.15);
	c = lames_d_ardoise(c, p + 17.0, 0.31, 1.6, w, 0.15 * (1.0 - smoothstep(0.03, 0.12, w.x)));
	// De longues traînées d'eau, plus sombres et plus bleues, de la voûte jusqu'au lac.
	float coulee = smoothstep(0.50, 0.78, bruit2(vec2(p.x * 0.42 + 3.0, p.y * 0.022)));
	c = mix(c, c * vec3(0.62, 0.74, 0.86), coulee * (0.55 + 0.45 * bruit2(vec2(p.x * 3.3, p.y * 0.15))));
	c *= 1.0 + 0.16 * (bruit2(vec2(p.x * 26.0, p.y * 0.8)) - 0.5) * pres;
	// Une cannelure de fleuret, tous les soixante centimètres, là où l'on a foré.
	float col = p.x / 0.62;
	float id = floor(col);
	float la = step(0.74, h1(id * 7.1)) * smoothstep(0.46, 0.50, bruit2(vec2(id * 3.7, p.y * 0.21)));
	float g = (fract(col) - 0.5) * 0.62 / 0.026;
	c *= 1.0 + smoothstep(1.0, 0.8, abs(g)) * la * pres * (0.30 * g - 0.14);
	// La calcite : quelques fils blancs, de biais, cassés net.
	vec2 q = vec2(p.x + p.y * 0.42, p.y - p.x * 0.30) / vec2(5.3, 2.1);
	float v = abs(fract(q.y + 0.08 * bruit2(vec2(p.x * 0.9, p.y * 0.4))) - 0.5) * 2.1;
	float veine = (1.0 - smoothstep(0.004, 0.012 + 0.6 * max(w.x, w.y), v)) * step(0.88, h2(floor(q) + 3.0)) * (1.0 - smoothstep(0.02, 0.07, max(w.x, w.y)));
	c = mix(c, vec3(0.80, 0.86, 0.95), veine * 0.50);
	float pleure = smoothstep(0.80, 0.90, bruit2(vec2(p.x * 0.8, p.y * 0.04 + 3.0))) * (0.4 + 0.6 * bruit2(vec2(p.x * 7.0, p.y * 0.3)));
	c = mix(c, c * vec3(1.30, 0.90, 0.62), pleure * 0.55);
	brille = 0.35 + 1.1 * smoothstep(0.52, 0.80, bruit2(vec2(p.x * 0.9 + 40.0, p.y * 0.07)));
	return c * (1.0 - 0.18 * smoothstep(0.7, 1.3, brille));
}

// Le même rocher, vu de dessus : des dalles éclatées, la poussière bleue dans les fentes.
vec3 sol_ardoise(vec3 c, vec2 p, float pres) {
	vec2 q = vec2(p.x + 0.25 * p.y, p.y) * vec2(3.9, 2.4);
	float pre = 9.0;
	float deux = 9.0;
	vec2 id = vec2(0.0);
	for (int i = -1; i <= 1; i++) {
		for (int k = -1; k <= 1; k++) {
			vec2 g = floor(q) + vec2(float(i), float(k));
			vec2 e = q - g - vec2(h2(g), h2(g + 31.0));
			float d = abs(e.x) + 0.8 * abs(e.y);
			if (d < pre) {
				deux = pre;
				pre = d;
				id = g;
			} else {
				deux = min(deux, d);
			}
		}
	}
	float a = h2(id + 5.0);
	c *= 0.86 + 0.20 * a + 0.22 * (bruit2(p * 0.4) - 0.5);
	c *= 1.0 - 0.17 * (1.0 - smoothstep(0.02, 0.12, deux - pre)) * pres;
	c *= 1.0 + 0.12 * (bruit2(p * vec2(9.0, 3.0) + a * 20.0) - 0.5) * pres;
	return c;
}

vec3 peindre_dessous(vec3 c, int s, vec2 p, vec3 n, inout float seul, inout float mouille) {
	vec2 w = max(vec2(length(vec2(dFdx(p.x), dFdy(p.x))), length(vec2(dFdx(p.y), dFdy(p.y)))), vec2(0.0005));
	float pres = finesse * (1.0 - smoothstep(0.02, 0.08, max(w.x, w.y)));
	mouille = 0.25;
	if (s == SCHISTE) {
		c = patine(schiste(c, p, w, pres), p, pres);
		mouille = 0.8;
	} else if (s == VIEILLE_BRIQUE) {
		c = patine(vieille_brique(c, p, w, pres), p, pres);
		mouille = 0.5;
	} else if (s == FONTE) {
		c = fonte(c, p, w, pres);
		mouille = 1.0;
	} else if (s == BETON) {
		c = beton(c, p, w, pres);
	} else if (s == TERRE) {
		c = terre(c, p, n, w, pres);
	} else if (s == VERDURE) {
		c = verdure(c, p, pres);
		mouille = 0.4;
	} else if (s == OPUS) {
		c = patine(opus(c, p, w), p, pres);
	} else if (s == TUFFEAU) {
		c = tuffeau(c, p, w, pres);
	} else if (s == GRILLE_JOUR) {
		c = grille_jour(p, w);
		seul = 1.0;
	} else if (s == EAU) {
		c = eau_du_dessous(c, p, mouille);
		mouille = 0.8 + mouille;
	} else if (s == RIVIERE) {
		c = riviere(p);
		seul = 1.0;
	} else if (s == ETOILES) {
		c = etoiles(c, p, w, pres);
	} else if (s == MOSAIQUE) {
		c = mosaique(c, p, w);
		mouille = 0.7;
	} else if (s == ARDOISE) {
		c = ardoise(c, p, w, pres, mouille);
	} else if (s == SOL_ARDOISE) {
		c = sol_ardoise(c, p, pres);
		mouille = 0.6;
	} else if (s == FENDUE) {
		c *= 0.93 + 0.14 * bruit2(p * vec2(3.0, 17.0));
		mouille = 0.5;
	} else if (s == LUEUR) {
		seul = 0.62;
	} else if (s == ROUILLE) {
		c = mix(c, vec3(0.36, 0.38, 0.42), smoothstep(0.4, 0.7, bruit2(p * vec2(9.0, 4.0))) * 0.6);
	} else if (s == PLANCHE) {
		c = lame(c, p, vec2(1.6, 0.16), w);
	}
	return c;
}

// La torche, en trois couronnes à peine visibles : le pinceau d'un décor, pas un projecteur.
vec3 lueur_de_torche(vec3 n, vec3 v, float mouille, out float reflet) {
	vec3 l = torche.xyz - ici;
	float d = length(l);
	l /= max(d, 0.001);
	float face = dot(n, l);
	float dose = torche.w / (1.0 + d * d * 0.115) * (1.0 - smoothstep(9.0, 15.0, d));
	float part = clamp(face * 0.70 + 0.30, 0.10, 1.0);
	float q = dose * part;
	float palier = floor(q * 9.0 + 0.5) / 9.0;
	q = mix(q, palier, 0.30 * finesse);
	reflet = smoothstep(0.90, 0.97, dot(normalize(l + v), n)) * mouille * dose * step(0.0, face);
	return vec3(1.0, 0.70, 0.40) * q;
}
