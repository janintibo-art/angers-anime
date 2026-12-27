shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

// La couleur qu'un vitrail jette sur le dallage (scripts/verrieres.gd) : son dessin, un peu flou, étiré par le soleil.
// La cuisson peint la lueur, ceci dessine les couleurs.

uniform sampler2D image : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float jour = 1.0;                                   // le soleil : 1 à midi, 0 la nuit ou sous la pluie
uniform float eveil : hint_range(0.0, 1.0) = 0.0;           // la quête 6 allume le vitrail, même la nuit
uniform vec3 teinte = vec3(1.0);
uniform float flou = 2.0;
uniform float petales = -1.0;                               // la rose du nord : comme dans vitrail.gdshader

varying vec3 ici;

float h2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float bruit2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	ici = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 c = texture(image, UV, flou).rgb;
	vec2 q = smoothstep(vec2(0.0), vec2(0.03, 0.02), UV2) * smoothstep(vec2(0.0), vec2(0.03, 0.02), 1.0 - UV2);
	float nuage = 0.62 + 0.55 * bruit2(ici.xz * 0.16 + TIME * vec2(0.05, 0.012));
	float allume = eveil;
	if (petales >= 0.0) {
		vec2 v = UV - 0.5;
		float rang = floor(fract(atan(v.x, -v.y) / 6.28318 + 0.03125) * 16.0);
		allume *= smoothstep(0.0, 0.9, mix(petales - rang, (petales - 14.0) * 0.5, smoothstep(0.125, 0.115, length(v))));
	}
	float force = clamp(max(jour * nuage, allume), 0.0, 1.0);
	// Le dallage prend la couleur du verre au lieu de blanchir : une teinte vive, plus ou moins posée.
	float fort = max(c.r, max(c.g, c.b));
	vec3 vive = c / max(fort, 0.001);
	vive = mix(vive, vec3(1.0, 0.97, 0.88), 0.16) * teinte * (0.92 + 0.10 * eveil);
	ALBEDO = OUTPUT_IS_SRGB ? pow(vive, vec3(0.90)) : pow(vive, vec3(1.9));
	ALPHA = smoothstep(0.05, 0.62, fort) * force * q.x * q.y * 0.66;
}
