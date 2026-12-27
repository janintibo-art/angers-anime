shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

// Un sceau sur sa toile (quête 6, scripts/brodeuse.gd) : d'abord tracé à la craie, puis brodé, en spirale, depuis le milieu.

uniform sampler2D planche : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float rang = 1.0;                                   // sa case : trois colonnes, deux rangs ; la case 0 est le tambour
uniform float brode : hint_range(0.0, 1.0) = 0.0;
uniform float presence : hint_range(0.0, 1.0) = 1.0;

vec4 lire(float k, vec2 uv) {
	return texture(planche, (vec2(mod(k, 3.0), floor(k / 3.0 + 0.001)) + clamp(uv, 0.006, 0.994)) / vec2(3.0, 2.0));
}

void fragment() {
	vec4 t = lire(0.0, UV);
	vec4 s = lire(rang, UV);
	vec2 q = (UV - vec2(0.5, 0.53)) * 2.0;
	float tour = (floor(length(q) * 9.0) + fract(atan(q.y, q.x) / 6.28318 + 0.25)) / 9.0;
	float fait = smoothstep(0.0, 0.02, brode * 1.12 - tour);
	float gris = dot(s.rgb, vec3(0.3, 0.59, 0.11));
	vec3 craie = mix(t.rgb, mix(vec3(0.62, 0.55, 0.50), vec3(0.94, 0.89, 0.80), gris), 0.55);
	vec3 c = mix(t.rgb, mix(craie, s.rgb, fait), s.a);
	c += vec3(1.0, 0.78, 0.32) * exp(-abs(brode * 1.12 - tour) * 34.0) * step(0.001, brode) * step(brode, 0.999) * 0.8 * t.a;
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(1.9));
	ALPHA = max(t.a, s.a * 0.0) * presence;
}
