shader_type spatial;
render_mode unshaded, shadows_disabled;

// Un bouton d'émail, comme un registre d'orgue : deux tons, un reflet, et une lueur quand il appelle la main (scripts/orgue.gd).

uniform vec3 teinte = vec3(0.86, 0.12, 0.14);
uniform float clarte = 1.0;
uniform float appel : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	float l = dot(normalize(NORMAL), normalize(vec3(-0.40, 0.72, 0.56)));
	vec3 c = teinte * mix(0.46, 1.0, smoothstep(-0.02, 0.10, l)) * clarte;
	c += vec3(0.62) * smoothstep(0.945, 0.975, l) * clarte;
	c += teinte * appel * (0.55 + 0.35 * sin(TIME * 3.0));
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(1.9));
}
