shader_type canvas_item;

// Trouble de la vue pendant la cinématique : l'image ondule, se dédouble et vire au violet.

uniform sampler2D ecran : hint_screen_texture, filter_linear, repeat_disable;
uniform float force : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec2 uv = SCREEN_UV;
	float t = TIME;
	vec2 onde = vec2(sin(uv.y * 9.0 + t * 2.3), cos(uv.x * 7.0 + t * 1.9)) * 0.012 * force;
	vec2 ecart = vec2(0.006 + 0.004 * sin(t * 3.1), 0.0) * force;
	vec3 c;
	c.r = texture(ecran, uv + onde + ecart).r;
	c.g = texture(ecran, uv + onde).g;
	c.b = texture(ecran, uv + onde - ecart).b;
	c = mix(c, c * vec3(0.92, 0.70, 1.12) + vec3(0.06, 0.0, 0.10), force * 0.7);
	float bord = smoothstep(0.25, 0.85, length(uv - 0.5));
	c = mix(c, vec3(0.10, 0.02, 0.18), bord * force * 0.85);
	COLOR = vec4(c, step(0.001, force));
}
