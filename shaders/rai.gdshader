shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_front, shadows_disabled;

// Le jour qui tombe dans le noir : un fût de lumière sans bord net, et un peu de poussière.
global uniform float nuit;
varying vec3 corps;
varying vec3 centre;

void vertex() {
	corps = VERTEX;
	centre = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
}

float h(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	// Plus le regard traverse le milieu du fût, plus il est clair : la distance de l'axe, vue d'ici.
	vec3 oeil = CAMERA_POSITION_WORLD;
	vec3 ici = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec2 d = normalize(ici.xz - oeil.xz);
	vec2 v = centre.xz - oeil.xz;
	float ecart = abs(v.x * d.y - v.y * d.x);
	float rayon = length(ici.xz - centre.xz);
	float coeur = 1.0 - clamp(ecart / max(rayon, 0.01), 0.0, 1.0);
	float t = corps.y + 0.5;
	vec3 jour = mix(mix(vec3(0.62, 0.78, 1.0), vec3(1.0, 0.62, 0.36), smoothstep(0.05, 0.3, nuit) * (1.0 - smoothstep(0.5, 0.9, nuit))), vec3(0.22, 0.32, 0.66), smoothstep(0.5, 0.95, nuit));
	float bande = 0.86 + 0.14 * sin(atan(d.y, d.x) * 60.0 + TIME * 0.2);
	vec2 g = vec2(ecart * 9.0, ici.y * 5.0 + TIME * 0.05);
	float grain = step(0.965, h(floor(g))) * smoothstep(0.5, 0.2, length(fract(g) - 0.5));
	ALBEDO = jour;
	ALPHA = (coeur * coeur * (0.10 + 0.34 * t * t) * bande + grain * coeur * 0.35) * (1.0 - 0.55 * smoothstep(0.5, 0.95, nuit));
	if (!OUTPUT_IS_SRGB) {
		ALBEDO = pow(ALBEDO, vec3(2.2));
	}
}
