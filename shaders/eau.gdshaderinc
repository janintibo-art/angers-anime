// L'eau de la Maine, de la Loire et des étangs, peinte comme un décor : un fond plus sombre près des
// rives, le reflet du ciel et des façades d'en face, des rides poussées par le courant, le soleil.
// Tout vient de donnees/rives.bin (outils/eau/fabriquer_rives.py) : aucune caméra de plus, et le même
// reflet sur téléphone, dans le casque et sur PC. Les versions PC y ajoutent le miroir de l'image (MIROIR).

uniform sampler2D formes : filter_linear, repeat_disable;                 // courant, distance à la rive, hauteur
uniform sampler2D couleurs : source_color, filter_linear, repeat_disable; // façades et arbres, fenêtres
uniform sampler2D ondes : filter_linear_mipmap, repeat_enable;            // pentes, rides, taches
uniform vec4 cadre = vec4(-1605.0, -805.0, 0.000208, 0.000104);           // coin, puis un sur la taille

uniform vec3 fond : source_color = vec3(0.24, 0.45, 0.58);
uniform vec3 bord : source_color = vec3(0.22, 0.36, 0.38);
uniform vec3 ciel_haut : source_color = vec3(0.32, 0.58, 0.92);
uniform vec3 ciel_bas : source_color = vec3(0.72, 0.87, 0.97);
uniform vec3 nuage : source_color = vec3(0.97, 0.98, 1.0);
uniform vec3 astre : source_color = vec3(1.0, 0.95, 0.85);
uniform vec3 vers_astre = vec3(0.4, 0.75, 0.5);
uniform vec3 jour : source_color = vec3(1.0);   // la lumière que reçoivent les façades reflétées
global uniform float nuit;            // 0 le jour, 1 la nuit
global uniform float pluie;           // 1 quand il pleut : la surface se pique de ronds

#include "gouttes.gdshaderinc"

varying vec3 pos_monde;

vec2 case_de(vec2 p) {
	return (p - cadre.xy) * cadre.zw;
}

float rive(vec2 p) {
	return textureLod(formes, case_de(p), 0.0).b * 96.0 - 16.0;
}

// Le sens du courant, en gros : la Maine descend vers le sud-ouest, la Loire va droit vers l'ouest. Les
// rides s'allongent dans ce sens-là. Aucune eau ne passe d'une moitié de la carte à l'autre.
vec2 au_fil(vec2 p) {
	vec2 axe = pos_monde.z < 3000.0 ? vec2(-0.5, 0.866) : vec2(-1.0, 0.0);
	return vec2(dot(p, axe) * 0.42, dot(p, vec2(-axe.y, axe.x)));
}

// La trame glisse avec le courant, en deux temps qui se relaient : elle ne s'étire jamais.
vec4 onde(vec2 p, vec2 courant, float echelle, float allure) {
	float t = TIME * allure * 0.25;
	float a = fract(t);
	float b = fract(t + 0.5);
	vec4 u = texture(ondes, (p - courant * a * 4.0) / echelle);
	vec4 v = texture(ondes, (p - courant * b * 4.0) / echelle + vec2(0.37, 0.61));
	return mix(u, v, abs(a * 2.0 - 1.0));
}

// Ce qui se dresse sur la rive d'en face, là où va ce rayon : couleur, puis ce qu'il cache du ciel.
vec4 rive_d_en_face(vec3 p, vec3 r, float d) {
	float plat = max(length(r.xz), 0.001);
	vec2 dir = r.xz / plat;
	float pente = max(r.y, 0.004) / plat;
	float s = 1.0;
	// On avance d'autant qu'on est loin de toute terre : la rive est atteinte en quelques pas. Au départ, celle
	// qu'on a dans le dos ne retient pas.
	for (int k = 0; k < PAS_VERS_LA_RIVE; k++) {
		s += clamp(d, k < 2 ? 14.0 : 0.0, 80.0);
		d = rive(p.xz + dir * s);
	}
	vec4 res = vec4(0.0);
	float sur_terre = 1.0 - smoothstep(1.0, 8.0, d);
	for (int k = 0; k < PLANS_DE_RIVE; k++) {
		float recul = s + (k == 0 ? 3.0 : (k == 1 ? 17.0 : (k == 2 ? 42.0 : 85.0)));
		vec2 q = case_de(p.xz + dir * recul);
		float haut = textureLod(formes, q, 0.0).a * 64.0 - p.y;
		float vu = recul * pente;
		float plein = smoothstep(-1.2, 1.2, haut - vu) * step(1.0, haut) * sur_terre;
		vec4 c = textureLod(couleurs, q, 0.0);
		float t = clamp(vu / max(haut, 0.1), 0.0, 1.0);
		vec3 mur = c.rgb * mix(0.74, 1.06, t);
		mur = mix(mur, vec3(0.24, 0.30, 0.42), smoothstep(0.78, 0.86, t) * c.a);
		// La nuit, des fenêtres dorées, en colonnes que l'eau étire.
		float colonne = step(0.55, fract(sin(floor(dot(p.xz + dir * recul, vec2(dir.y, -dir.x)) / 3.4) * 12.9898) * 43758.5453));
		mur = mur * jour + vec3(1.0, 0.72, 0.36) * nuit * c.a * colonne * smoothstep(0.16, 0.24, t) * (1.0 - smoothstep(0.72, 0.80, t)) * 0.75;
		res.rgb += mur * plein * (1.0 - res.a);
		res.a += plein * (1.0 - res.a);
	}
	return res;
}

void vertex() {
	pos_monde = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 vers_oeil = CAMERA_POSITION_WORLD - pos_monde;
	float loin = length(vers_oeil);
	vers_oeil /= loin;
	vec4 lieu = texture(formes, case_de(pos_monde.xz));
	vec2 courant = lieu.rg * 2.0 - 1.0;
	// Au-delà de la carte des rives, l'eau est partout du grand large.
	vec2 bout = min(case_de(pos_monde.xz), 1.0 - case_de(pos_monde.xz)) / cadre.zw;
	float connue = smoothstep(5.0, 60.0, min(bout.x, bout.y));
	float d = mix(60.0, lieu.b * 96.0 - 16.0, connue);

	// Deux trames d'ondes, l'ample et la fine ; de loin, la surface se calme au lieu de grésiller.
	vec2 fil = au_fil(pos_monde.xz);
	vec2 pousse = au_fil(courant);
	vec4 ample = onde(fil, pousse, 21.0, 0.45);
	vec4 fine = onde(fil.yx + 9.0, pousse.yx, 6.0, 0.8);
	float calme = 1.0 / (1.0 + loin * 0.012);
	vec2 penche = ((ample.rg - 0.5) * 0.55 + (fine.rg - 0.5) * 0.45) * (0.10 + 0.22 * calme);
	vec3 n = normalize(vec3(-penche.x, 1.0, -penche.y));

	vec3 r = reflect(-vers_oeil, n);
	r.y = max(abs(r.y), 0.006);
	r = normalize(r);

	// Le ciel et ses nuages, tels que l'eau les renvoie.
	vec3 ciel = mix(ciel_bas, ciel_haut, pow(clamp(r.y, 0.0, 1.0), 0.6));
	vec3 lisse = mix(reflect(-vers_oeil, vec3(0.0, 1.0, 0.0)), r, 0.30);
	float nues = texture(ondes, lisse.xz / (lisse.y + 0.22) * 0.11 + TIME * 0.0006).a;
	ciel = mix(ciel, nuage, smoothstep(0.50, 0.62, nues) * 0.7 * smoothstep(0.03, 0.16, lisse.y));
	vec4 terre = connue > 0.0 ? rive_d_en_face(pos_monde, r, d) * vec4(1.0, 1.0, 1.0, connue) : vec4(0.0);
	vec3 reflet = mix(ciel, terre.rgb, terre.a * 0.92);
#ifdef MIROIR
	vec4 image = miroir(VERTEX, normalize((VIEW_MATRIX * vec4(r, 0.0)).xyz), PROJECTION_MATRIX, INV_PROJECTION_MATRIX);
	reflet = mix(reflet, image.rgb, image.a * 0.9);
#endif

	// Le fond : sombre et vert près des quais, bleu au milieu, avec de grandes risées.
	float large = smoothstep(0.0, 22.0, d);
	vec3 eau = mix(bord, fond, large) * (1.0 + 0.10 * clamp((ample.a - 0.5) * 6.0, -1.0, 1.0));
	float rasant = 1.0 - clamp(vers_oeil.y, 0.0, 1.0);
	float part = mix(0.18, 0.86, rasant * rasant);
	vec3 c = mix(eau, reflet, part);

	// Des traits clairs sur les crêtes, que le courant emporte, et l'ombre qui les suit.
	float pres = 1.0 - smoothstep(40.0, 260.0, loin);
	float w = max(fwidth(fine.b), 0.02);
	float trait = smoothstep(0.90 - w, 0.90 + w, fine.b) * smoothstep(0.44, 0.60, ample.a) * pres;
	c = mix(c, mix(ciel_bas, nuage, 0.5), trait * 0.42);
	c *= 1.0 - 0.07 * smoothstep(0.45, 0.75, fine.a) * pres;

	// Au pied des murs : l'eau s'assombrit, puis un liseré d'écume va et vient.
	c *= mix(0.72, 1.0, smoothstep(-1.0, 3.5, d));
	float va = 1.1 + 0.5 * sin(TIME * 0.7 + ample.a * 14.0) + (fine.a - 0.5) * 3.0;
	float ecume = smoothstep(0.55, 0.15, abs(d - va)) * smoothstep(0.42, 0.58, fine.a) * pres;
	c = mix(c, mix(ciel_bas, nuage, 0.6), ecume * 0.65);

	// Le soleil (ou la lune) : une traînée de paillettes.
	float face = max(dot(r, vers_astre), 0.0);
	float eclat = smoothstep(0.975, 0.996, face) * 0.55 + smoothstep(0.90, 0.99, face) * smoothstep(0.62, 0.72, fine.b) * 0.65;
	c += astre * eclat * mix(1.0, 0.45, nuit);
	if (pluie > 0.0 && loin < 60.0) {
		float r1 = ronds(pos_monde.xz * 0.8, max(fwidth(pos_monde.x), fwidth(pos_monde.z)));
		c = mix(c, mix(ciel_bas, nuage, 0.7), r1 * 0.45 * pluie * (1.0 - smoothstep(24.0, 60.0, loin)));
	}
	ALBEDO = c;
}
