shader_type spatial;
// Le fil de lumière qui va de la main à l'écran : franc au départ, il s'éteint avant d'arriver.
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

uniform vec4 teinte : source_color = vec4(0.98, 0.84, 0.46, 1.0);
uniform float force = 1.0;

void fragment() {
	ALBEDO = teinte.rgb;
	ALPHA = teinte.a * force * smoothstep(0.0, 0.12, UV.y) * smoothstep(1.0, 0.35, UV.y);
}
