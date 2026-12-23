shader_type spatial;
render_mode unshaded, skip_vertex_transform, shadows_disabled;
// La feuille de la carte (scripts/carte.gd) : la peinture, gonflée par le relief, et le grain du parchemin.

uniform sampler2D ensemble : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D carreau : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : filter_linear, repeat_disable;
uniform vec4 feuille;             // le coin et la taille de toute la feuille, bord compris, en mètres
uniform vec4 grille;              // le coin des altitudes, leur pas, la largeur du fondu vers les bords
uniform vec3 place;               // le coin du carreau et sa taille
uniform float fondu = 0.0;        // 0 : la vue d'ensemble, 1 : le carreau peint de près
uniform float gonfle = 1.6;       // de combien le relief est exagéré
global uniform float champ_carte;
varying vec2 lieu;

float hauteur(vec2 p) {
	vec2 n = vec2(textureSize(relief, 0));
	vec2 c = (p - grille.xy) / grille.z;
	vec2 b = min(c, n - 1.0 - c) * grille.z / grille.w;
	return textureLod(relief, (clamp(c, vec2(0.0), n - 1.0) + 0.5) / n, 0.0).r * smoothstep(0.0, 1.0, min(b.x, b.y));
}

float alea(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

float bruit(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(alea(i), alea(i + vec2(1.0, 0.0)), f.x), mix(alea(i + vec2(0.0, 1.0)), alea(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	vec3 m = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	lieu = m.xz;
	m.y += hauteur(m.xz) * gonfle;
	VERTEX = (VIEW_MATRIX * vec4(m, 1.0)).xyz;
}

void fragment() {
	vec3 c = texture(ensemble, (lieu - feuille.xy) / feuille.zw).rgb;
	if (fondu > 0.0) {
		c = mix(c, texture(carreau, (lieu - place.xy) / place.z).rgb, fondu);
	}
	// Les fibres : la même finesse à l'écran quel que soit le grossissement, d'une octave à l'autre.
	float o = log2(max(champ_carte, 1.0) * 0.0045);
	float e = exp2(floor(o));
	vec2 p = lieu / e;
	float g = mix(bruit(p) + 0.6 * bruit(p * vec2(0.35, 2.3)), bruit(p * 0.5) + 0.6 * bruit(p * 0.5 * vec2(0.35, 2.3)), fract(o));
	ALBEDO = c * (0.955 + 0.056 * g);
}
