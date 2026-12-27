shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

// La Brodeuse (quête 6, scripts/brodeuse.gd) : une image brodée qui se tisse rang par rang, de bas en haut, la navette allant et venant.
// Ses yeux et sa bouche viennent d'une planche ; ses cheveux et sa robe flottent un peu, son visage non.

uniform sampler2D ouvrage : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D mines : filter_linear_mipmap, repeat_disable;
uniform float tisse : hint_range(0.0, 1.0) = 1.0;
uniform float regard = 0.0;                                  // le rang de la mine
uniform float ferme = 0.0;                                   // les paupières : 0 ouvertes, 1 fermées
uniform float forme = 0.0;                                   // la bouche : sa forme, puis son ouverture
uniform float ouvre = 0.0;

const float RANGS = 120.0;
const float FRONT = 9.0;                                     // combien de rangs se tissent à la fois

vec4 poser(vec4 fond, vec2 uv, vec4 cadre, vec4 dans) {
	vec2 q = (uv - cadre.xy) / cadre.zw;
	if (q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0) {
		return fond;
	}
	vec4 c = textureLod(mines, dans.xy + q * dans.zw, 0.0);
	return vec4(mix(fond.rgb, c.rgb, c.a), max(fond.a, c.a));
}

void fragment() {
	vec2 uv = UV;
	float loin = smoothstep(0.17, 0.52, distance(uv * vec2(1.0, 1.5), vec2(0.5, 0.60)));
	uv.x += loin * (0.0042 * sin(uv.y * 8.0 + TIME * 1.1) + 0.0016 * sin(uv.y * 21.0 - TIME * 1.9));
	uv.y += loin * 0.0018 * sin(uv.x * 9.0 - TIME * 0.9);
	vec4 c = texture(ouvrage, uv);
	c = poser(c, uv, vec4(0.33594, 0.32552, 0.32813, 0.11458), vec4(ferme * 0.27344, regard * 0.14063, 0.27344, 0.14063));
	c = poser(c, uv, vec4(0.43750, 0.44401, 0.12500, 0.05208), vec4(0.56250 + ouvre * 0.13281, forme * 0.08594, 0.12500, 0.07813));
	// Le métier : chaque rang se couvre d'un bord à l'autre, une fois vers la droite, une fois vers la gauche.
	float rang = floor((1.0 - UV.y) * RANGS);
	float x = mod(rang, 2.0) < 1.0 ? UV.x : 1.0 - UV.x;
	float avance = tisse * (RANGS + FRONT + 1.0) - rang - x * FRONT;
	float la = step(0.0, avance) * step(0.0001, tisse);
	float neuf = exp(-max(avance, 0.0) * 0.55) * (1.0 - smoothstep(0.985, 1.0, tisse));
	vec3 v = c.rgb * 1.04 + vec3(1.0, 0.80, 0.36) * neuf * 1.1;
	ALBEDO = OUTPUT_IS_SRGB ? v : pow(max(v, vec3(0.0)), vec3(1.9));
	ALPHA = c.a * la;
}
