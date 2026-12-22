shader_type canvas_item;

// Une case de manga posée de travers sur l'image : les lignes de vitesse partent du visage, une trame de points monte du
// bas, puis le trait d'encre et la marge blanche de la planche.

uniform sampler2D portrait : filter_linear;
uniform vec3 teinte : source_color = vec3(0.97, 0.80, 0.36);
uniform vec2 taille = vec2(640.0, 380.0);
uniform vec2 foyer = vec2(0.36, 0.46);
uniform float graine = 0.0;

float alea(float n) {
	return fract(sin(n * 91.7 + graine * 7.3) * 43758.5);
}

// Distance (en pixels) au bord d'un quadrilatère penché : positive dedans.
float bord(vec2 p) {
	float g = p.x - taille.x * 0.075 * (1.0 - p.y / taille.y);
	float d = (taille.x - p.x) - taille.x * 0.075 * (p.y / taille.y);
	float h = p.y - taille.y * 0.035 * (p.x / taille.x);
	float b = (taille.y - p.y) - taille.y * 0.035 * (1.0 - p.x / taille.x);
	return min(min(g, d), min(h, b));
}

void fragment() {
	vec2 p = UV * taille;
	vec2 q = p - foyer * taille;
	float r = length(q) / taille.y;
	vec3 c = mix(vec3(1.0, 0.99, 0.95), teinte, smoothstep(0.15, 0.85, r));
	// Les lignes de vitesse : chacune a sa largeur et son départ.
	float a = (atan(q.y, q.x) / TAU + 0.5) * 92.0;
	float k = floor(a);
	float large = (0.10 + 0.34 * alea(k)) * smoothstep(0.34 + 0.20 * alea(k + 40.0), 1.25, r);
	float ligne = step(abs(fract(a) - 0.5), large);
	c = mix(c, vec3(0.17, 0.12, 0.23), ligne * step(0.35, alea(k + 9.0)));
	// La trame de points, en bas à droite.
	vec2 g = mat2(vec2(0.707, 0.707), vec2(-0.707, 0.707)) * p / 9.0;
	float gros = 0.50 * smoothstep(0.45, 1.05, UV.y * 0.7 + UV.x * 0.45);
	c = mix(c, teinte * vec3(0.72, 0.62, 0.66), 1.0 - smoothstep(gros - 0.08, gros + 0.08, length(fract(g) - 0.5)));
	// Celui qui parle, cerné de blanc comme un autocollant.
	vec2 px = 1.0 / vec2(textureSize(portrait, 0));
	float autour = 0.0;
	for (int i = 0; i < 12; i++) {
		float t = float(i) * TAU / 12.0;
		autour = max(autour, texture(portrait, UV + vec2(cos(t), sin(t)) * 7.0 * px).a);
	}
	vec4 lui = texture(portrait, UV);
	c = mix(c, vec3(1.0, 0.99, 0.96), autour);
	c = mix(c, lui.rgb / max(lui.a, 0.001), lui.a);
	// Le cadre.
	float d = bord(p);
	c = mix(vec3(0.13, 0.09, 0.18), c, smoothstep(13.0, 14.5, d));
	c = mix(vec3(1.0, 0.99, 0.96), c, smoothstep(8.0, 9.5, d));
	COLOR = vec4(c, smoothstep(0.0, 1.5, d) * COLOR.a);
}
