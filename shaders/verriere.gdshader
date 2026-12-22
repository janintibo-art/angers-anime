shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

// Verre des auvents et de la marquise : on voit le ciel à travers, avec quelques reflets en biais.

global uniform float nuit;
uniform vec3 teinte : source_color = vec3(0.66, 0.84, 0.93);

varying vec3 pos_monde;

void vertex() {
	pos_monde = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float d = fract((pos_monde.x * 0.8 + pos_monde.z) * 0.17);
	float reflet = step(0.52, d) * step(d, 0.66);
	ALBEDO = mix(teinte, vec3(1.0), reflet) * mix(1.0, 0.30, nuit);
	ALPHA = mix(0.30, 0.58, reflet);
}
