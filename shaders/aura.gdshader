shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled, fog_disabled;

// Le contour d'un objet touché par la malédiction : l'encre devient fil d'or, puis cyan et magenta, sans à-coup.

uniform float force = 1.0;
uniform float epaisseur = 0.011;

varying vec3 ou;

void vertex() {
	ou = VERTEX;
	float loin = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
	VERTEX += NORMAL * epaisseur * force * clamp(loin * 0.7, 0.55, 2.5);
}

void fragment() {
	if (force <= 0.0) {
		discard;
	}
	float t = TIME * 0.35 + ou.y * 1.6;
	vec3 c = mix(vec3(0.98, 0.82, 0.38), vec3(0.36, 0.86, 0.90), smoothstep(0.35, 0.65, abs(fract(t) - 0.5) * 2.0));
	c = mix(c, vec3(0.92, 0.40, 0.72), smoothstep(0.55, 0.85, abs(fract(t * 0.5 + 0.3) - 0.5) * 2.0));
	if (!OUTPUT_IS_SRGB) {
		c = pow(c, vec3(1.9));
	}
	ALBEDO = c;
}
