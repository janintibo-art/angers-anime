shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_front, shadows_disabled;

// Le soleil qui entre par le puits et traverse cent mètres de noir : un fût penché, des lames de lumière, de la poussière.
global uniform float nuit;
uniform float force = 0.0;
varying vec3 corps;
varying flat vec3 oeil;

void vertex() {
	corps = VERTEX;
	oeil = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
}

float h(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

float doux(float x) {
	float i = floor(x);
	float f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(fract(sin(i * 12.9898) * 43758.5453), fract(sin((i + 1.0) * 12.9898) * 43758.5453), f);
}

void fragment() {
	// La distance du regard à l'axe du fût : au milieu, on traverse plus de lumière.
	vec2 d = normalize(corps.xz - oeil.xz);
	float ecart = (oeil.x * d.y - oeil.z * d.x);
	float rayon = length(corps.xz);
	float x = clamp(ecart / max(rayon, 0.01), -1.0, 1.0);
	float coeur = sqrt(1.0 - x * x);
	float t = corps.y + 0.5;
	float lames = 0.62 + 0.55 * doux(x * 7.0 + TIME * 0.06) * doux(x * 17.0 - TIME * 0.04 + 5.0) * 2.0;
	vec3 couleur = mix(mix(vec3(1.0, 0.95, 0.80), vec3(1.0, 0.62, 0.36), smoothstep(0.05, 0.3, nuit) * (1.0 - smoothstep(0.5, 0.9, nuit))), vec3(0.34, 0.46, 0.86), smoothstep(0.5, 0.95, nuit));
	vec2 g = vec2(ecart * 5.0 + sin(TIME * 0.21) * 0.6, corps.y * 260.0 + TIME * 0.35);
	float grain = step(0.985, h(floor(g))) * smoothstep(0.5, 0.15, length(fract(g) - 0.5));
	float a = (coeur * (0.13 + 0.20 * t) * lames + grain * coeur * 0.30) * force * smoothstep(0.0, 0.05, t);
	ALBEDO = couleur * (OUTPUT_IS_SRGB ? 1.0 : 0.55);
	ALPHA = clamp(a * (1.0 - 0.45 * smoothstep(0.5, 0.95, nuit)), 0.0, 1.0);
}
