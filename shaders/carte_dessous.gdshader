shader_type canvas_item;
// Le dessous sur la carte : la ville s'éteint, et la lanterne du roi n'éclaire plus qu'autour de lui.
uniform vec2 roi = vec2(-10000.0);      // où il est, en pixels
uniform vec2 taille = vec2(1.0);
uniform float rayon = 160.0;
uniform float force : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	float d = distance(UV * taille, roi) / rayon;
	float halo = 1.0 - smoothstep(0.15, 1.0, d);
	halo *= halo;
	vec3 nuit = mix(vec3(0.050, 0.085, 0.135), vec3(0.42, 0.25, 0.08), halo);
	COLOR = vec4(nuit, force * mix(0.78, 0.20, halo));
}
