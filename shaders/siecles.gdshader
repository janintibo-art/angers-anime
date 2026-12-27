shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

// Ce qu'on voit par les vitres du Tram Z (scripts/voyage_z.gd) : le ciel, les façades à vingt-deux mètres, la rue à cinq mètres.
// Chaque plan est à sa vraie distance : le regard y voit la profondeur, dans le casque comme à l'écran. Rien ne bouge que le dehors.
// Les frises sont dessinées par outils/tram/siecles.py, une rangée par siècle ; en changer, c'est tisser l'une par-dessus l'autre.

uniform sampler2D loin : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D pres : source_color, filter_linear_mipmap, repeat_disable;
uniform float avance = 0.0;                        // les mètres parcourus
uniform float de = 0.0;                            // le siècle d'où l'on vient, celui où l'on va (rangées des frises)
uniform float vers = 0.0;
uniform float passe : hint_range(0.0, 1.0) = 1.0;  // où en est le tissage
uniform float genre = 0.0;                         // 0 : la vitre du mur z = 0 ; 1 : celle d'en face ; 2 : le pare-brise
uniform vec3 hauts[6] : source_color;
uniform vec3 bas[6] : source_color;
uniform vec3 lumiere[6] : source_color;            // ce que l'heure fait aux couleurs du dehors

varying vec3 place;
varying flat vec3 oeil;

const float LARGE_LOIN = 136.533;                  // 4096 points à 30 et à 82 points par mètre
const float LARGE_PRES = 49.951;
const vec3 OR = vec3(0.98, 0.78, 0.38);
const vec3 CYAN = vec3(0.36, 0.88, 0.94);
const vec3 MAGENTA = vec3(0.93, 0.38, 0.68);

void vertex() {
	place = VERTEX;                                // les vitres sont dessinées dans le repère de la salle, qui ne tourne jamais
	oeil = CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz;
}

float alea(float k) {
	return fract(sin(k * 127.1 + 31.7) * 43758.5453);
}

// Un point d'une frise, `p` en mètres (x le long, y au-dessus du bord du bas), `rang` : le siècle.
vec4 frise(sampler2D image, vec2 p, float rang, float large, float haut, vec2 dx, vec2 dy) {
	if (p.y < 0.0 || p.y > haut) {
		return vec4(0.0);
	}
	float v = (rang + 1.0 - clamp(p.y / haut, 0.004, 0.996)) / 6.0;
	vec2 k = vec2(1.0 / large, -1.0 / (6.0 * haut));
	return textureGrad(image, vec2(fract(p.x / large), v), dx * k, dy * k);
}

vec3 dehors(vec3 dir, float rang) {
	int r = int(rang + 0.5);
	bool devant = genre > 1.5;
	float montee = devant ? dir.y / max(dir.x, 0.05) : dir.y / max(abs(dir.z), 0.05);
	vec3 c = mix(bas[r], hauts[r], smoothstep(-0.02, 0.75, montee));
	if (r == 0 || r == 5) {                        // quelques étoiles, qui ne clignotent pas
		vec2 q = (devant ? vec2(dir.z / dir.x, montee) : vec2(dir.x / abs(dir.z), montee)) * 9.0;
		vec2 case_ = floor(q);
		float h = alea(case_.x * 7.3 + case_.y * 131.0);
		float d = length(fract(q) - vec2(0.2 + 0.6 * alea(h * 91.0), 0.2 + 0.6 * alea(h * 57.0)));
		c += vec3(0.9, 0.85, 0.7) * step(0.62, h) * (1.0 - smoothstep(0.02, 0.05, d)) * smoothstep(0.22, 0.6, montee);
	}
	if (devant) {
		// Les façades au bout de la rue, puis les rails : deux fils d'or qui filent, et leurs traverses.
		float t = 60.0 / max(dir.x, 0.05);
		vec3 q = oeil + dir * t;
		vec2 p = vec2(q.z + 60.0, q.y * 0.62 + 0.6);
		vec4 f = frise(loin, p, rang, LARGE_LOIN, 12.8, dFdx(p), dFdy(p));
		c = mix(c, mix(f.rgb * lumiere[r], bas[r], 0.42), f.a);
		if (dir.y < -0.001) {
			float s = (-0.35 - oeil.y) / dir.y;
			vec3 g = oeil + dir * s;
			float voile = exp(-max(g.x - 14.0, 0.0) * 0.045);
			vec3 sol = mix(bas[r], vec3(0.36, 0.30, 0.42) * lumiere[r], voile);
			float trav = abs(fract((g.x + avance) / 0.9) - 0.5) * 0.9;
			float w = fwidth(g.x) + 0.01;
			sol = mix(sol, vec3(0.24, 0.16, 0.18), (1.0 - smoothstep(0.10, 0.10 + w, trav)) * step(abs(g.z - 1.8), 0.85) * voile);
			float rail = min(abs(g.z - 1.3), abs(g.z - 2.3));
			sol = mix(sol, OR, (1.0 - smoothstep(0.035, 0.035 + fwidth(g.z), rail)) * (0.35 + 0.65 * voile));
			c = q.y < -0.35 || s < t ? sol : c;
		}
		return c;
	}
	float mur = genre < 0.5 ? -oeil.z : oeil.z - 3.6;           // de l'œil au mur, en négatif : on est dedans
	float pente = genre < 0.5 ? -dir.z : dir.z;
	vec3 a = oeil + dir * ((22.0 - mur) / max(pente, 0.02));
	float sens = genre < 0.5 ? 1.0 : -1.0;                      // dans la vitre d'en face, la gauche est à droite
	vec2 p = vec2((a.x + avance) * sens + 31.0 * genre, a.y + 0.6);
	vec4 f = frise(loin, p, rang, LARGE_LOIN, 12.8, dFdx(p), dFdy(p));
	c = mix(c, mix(f.rgb * lumiere[r], bas[r], 0.16), f.a);
	vec3 b = oeil + dir * ((4.6 - mur) / max(pente, 0.02));
	// Entre la rue et les façades, la place : une bande unie, de plus en plus pâle.
	if (dir.y < 0.0) {
		float z = (-0.40 - oeil.y) / dir.y * pente + mur;
		c = z < 22.0 ? mix(vec3(0.44, 0.38, 0.46) * lumiere[r], bas[r], smoothstep(3.0, 24.0, z) * 0.7) : c;
	}
	p = vec2((b.x + avance) * sens + 11.0 * genre, b.y + 0.7);
	f = frise(pres, p, rang, LARGE_PRES, 3.902, dFdx(p), dFdy(p));
	return mix(c, f.rgb * mix(lumiere[r], vec3(1.0), 0.25), f.a);
}

void fragment() {
	vec3 dir = normalize(place - oeil);
	vec3 c;
	// Le siècle suivant arrive par l'avant, comme une toile qu'on tire ; à sa lisière, trois fils.
	float ou = genre > 1.5 ? 14.6 : place.x;
	float onde = 0.16 * sin(place.y * 7.0 + 1.3) + 0.07 * sin(place.y * 17.0);
	float bord = ou - mix(16.5, -2.0, passe) + onde;
	c = dehors(dir, bord > 0.0 ? vers : de);
	if (passe > 0.0 && passe < 1.0) {
		float w = 0.012;
		for (int i = 0; i < 3; i++) {
			float d = abs(bord + 0.10 * float(i) + 0.05 * sin(place.y * 11.0 + float(i) * 2.1));
			vec3 fil = i == 0 ? OR : (i == 1 ? CYAN : MAGENTA);
			c = mix(c, fil, max(1.0 - smoothstep(0.022, 0.022 + w, d), 0.35 * exp(-d * 9.0)));
		}
	}
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(1.9));
}
