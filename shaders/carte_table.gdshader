shader_type spatial;
render_mode unshaded, shadows_disabled;
// La table sous la carte : des planches de chêne, l'ombre de la feuille, et la nuit autour.

uniform vec4 feuille;
varying vec2 lieu;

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
	lieu = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec2 p = lieu / 1000.0;
	float planche = floor(p.x / 1.9);
	float veine = bruit(vec2(p.x * 9.0 + planche * 7.0, p.y * 0.55 + planche * 3.1) + 0.7 * bruit(p * vec2(3.0, 0.4)));
	vec3 c = mix(vec3(0.205, 0.115, 0.062), vec3(0.115, 0.060, 0.034), veine) * (0.86 + 0.28 * alea(vec2(planche, 4.0)));
	float joint = abs(fract(p.x / 1.9) - 0.5) * 2.0;
	c *= 1.0 - 0.75 * smoothstep(0.978, 0.992, joint);
	vec2 centre = feuille.xy + feuille.zw * 0.5 + vec2(90.0, 150.0);
	vec2 d = abs(lieu - centre) - feuille.zw * 0.5;
	float loin = length(max(d, vec2(0.0))) + min(max(d.x, d.y), 0.0);
	c *= mix(0.30, 1.0, smoothstep(-150.0, 420.0, loin));
	c *= 1.0 - 0.70 * smoothstep(1500.0, 9000.0, loin);
	ALBEDO = OUTPUT_IS_SRGB ? pow(c, vec3(0.4545)) * 0.8 : c;
}
