shader_type canvas_item;

// L'oeil du périscope : un rond de verre dans un cercle de laiton gradué, et du noir autour.
uniform float format = 1.7778;        // la largeur de l'écran sur sa hauteur
uniform float cap = 0.0;              // vers où il regarde, en tours : 0 au nord, 0,25 à l'est

const float VERRE = 0.418;
const float LAITON = 0.468;

void fragment() {
	vec2 p = (UV - 0.5) * vec2(format, 1.0);
	float r = length(p);
	float f = max(fwidth(r), 0.0005);
	float tour = atan(p.x, -p.y) / TAU + cap;
	// Le verre : un peu vert, plus sombre au bord, avec sa mire.
	float ombre = smoothstep(0.24, VERRE, r);
	vec4 c = vec4(0.02, 0.10, 0.10, 0.06 + 0.52 * ombre * ombre);
	vec2 q = abs(p);
	float mire = max((1.0 - smoothstep(0.0008, 0.0008 + f, q.y)) * step(0.030, q.x) * step(q.x, 0.36), (1.0 - smoothstep(0.0008, 0.0008 + f, q.x)) * step(0.030, q.y) * step(q.y, 0.30));
	float cran = (1.0 - smoothstep(0.0008, 0.0008 + f, abs(fract(q.x / 0.045 + 0.5) - 0.5) * 0.045)) * step(q.y, 0.007) * step(0.030, q.x) * step(q.x, 0.36);
	c = mix(c, vec4(0.05, 0.07, 0.06, 0.62), max(mire, cran));
	// Le cercle : sa lumière vient d'en haut à gauche, ses crans tournent avec lui.
	float jour = dot(p / max(r, 0.001), normalize(vec2(-0.55, -0.83)));
	float gorge = abs(r - 0.5 * (VERRE + LAITON)) / (0.5 * (LAITON - VERRE));
	vec3 laiton = mix(vec3(0.34, 0.20, 0.08), vec3(0.93, 0.72, 0.34), 0.5 + 0.5 * jour * (gorge > 0.72 ? -1.0 : 1.0));
	float dix = abs(fract(tour * 36.0 + 0.5) - 0.5) / 36.0 * TAU * r;
	float cinq = abs(fract(tour * 72.0 + 0.5) - 0.5) / 72.0 * TAU * r;
	float grave = max(1.0 - smoothstep(0.0013, 0.0013 + f, dix), (1.0 - smoothstep(0.0009, 0.0009 + f, cinq)) * step(gorge, 0.30)) * step(gorge, 0.55);
	grave *= step(0.034, abs(fract(tour * 4.0 + 0.5) - 0.5) / 4.0 * TAU * r);          // la place des quatre lettres
	laiton = mix(laiton, vec3(0.16, 0.09, 0.05), grave);
	c = mix(c, vec4(laiton, 1.0), smoothstep(VERRE, VERRE + f, r));
	c = mix(c, vec4(0.10, 0.06, 0.05, 1.0), 1.0 - smoothstep(0.0, 0.0022 + f, abs(r - VERRE)));
	c = mix(c, vec4(0.016, 0.014, 0.024, 1.0), smoothstep(LAITON, LAITON + f, r));
	COLOR = c;
}
