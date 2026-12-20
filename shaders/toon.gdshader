shader_type spatial;
render_mode cull_back, specular_disabled;

uniform vec3 couleur_ombre : source_color = vec3(0.60, 0.62, 0.88);
uniform float douceur : hint_range(0.001, 0.3) = 0.04;
uniform vec3 couleur_bande : source_color = vec3(0.92, 0.88, 0.79);
uniform float hauteur_bande = 1.6;
uniform float lueur_bord : hint_range(0.0, 1.0) = 0.18;

varying vec3 pos_monde;
varying float vertical;

void vertex() {
	pos_monde = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vertical = 1.0 - abs((MODEL_MATRIX * vec4(NORMAL, 0.0)).y);
}

void fragment() {
	vec3 c = COLOR.rgb;
	if (COLOR.a < 0.5 && vertical > 0.5) {
		float b = step(0.70, fract(pos_monde.y / hauteur_bande));
		c = mix(c, couleur_bande, b);
	}
	ALBEDO = c;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float eclaire = smoothstep(0.0, douceur, ndl) * smoothstep(0.35, 0.65, ATTENUATION);
	vec3 teinte = mix(couleur_ombre, vec3(1.0), eclaire);
	float bord = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0) * eclaire * lueur_bord;
	DIFFUSE_LIGHT += (teinte + bord) * LIGHT_COLOR / PI;
}
