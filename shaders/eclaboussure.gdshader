shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

// Une goutte qui s'écrase : trois petits traits qui jaillissent en couronne et retombent, comme sur un celluloïd.

global uniform float nuit;
uniform float maintenant = 0.0;
const float DUREE = 0.26;

varying float age;

void vertex() {
	age = (maintenant - INSTANCE_CUSTOM.x) / DUREE;
	// Debout, face à l'œil.
	vec3 cote = normalize(vec3(INV_VIEW_MATRIX[0].x, 0.0, INV_VIEW_MATRIX[0].z));
	vec3 p = MODEL_MATRIX[3].xyz + (cote * (UV.x - 0.5) * 1.6 + vec3(0.0, 1.0 - UV.y, 0.0)) * INSTANCE_CUSTOM.y;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}

float trait(vec2 p, vec2 a, vec2 b, float large) {
	vec2 ab = b - a;
	float t = clamp(dot(p - a, ab) / dot(ab, ab), 0.0, 1.0);
	float d = length(p - a - ab * t);
	float w = fwidth(p.y) + 0.0001;
	return 1.0 - smoothstep(large * (1.0 - 0.7 * t) - w, large * (1.0 - 0.7 * t) + w, d);
}

void fragment() {
	if (age < 0.0 || age > 1.0) {
		discard;
	}
	vec2 p = vec2((UV.x - 0.5) * 1.6, 1.0 - UV.y);
	float haut = sin(age * PI) * 0.85;
	float ecart = 0.12 + 0.42 * age;
	float a = trait(p, vec2(-ecart * 0.45, 0.02), vec2(-ecart, haut * 0.75), 0.05);
	a = max(a, trait(p, vec2(ecart * 0.45, 0.02), vec2(ecart, haut * 0.8), 0.05));
	a = max(a, trait(p, vec2(0.0, 0.05), vec2(0.05, haut), 0.045));
	ALBEDO = mix(vec3(0.95, 0.98, 1.0), vec3(0.66, 0.74, 0.98), smoothstep(0.35, 1.0, nuit));
	ALPHA = a * (1.0 - age * age) * 0.75;
}
