shader_type spatial;
render_mode world_vertex_coords, unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

// La pluie : des traits fins qui tombent dans une boîte d'air autour de l'œil. Chacun garde sa place dans la ville
// quand on avance ; celui qui sort par un bord rentre par l'autre (scripts/pluie.gd).

global uniform float nuit;
uniform vec3 boite = vec3(20.0, 12.0, 20.0);
uniform vec2 vent = vec2(0.9, 0.35);      // de combien elle penche en tombant de dix mètres

varying float force;

void vertex() {
	vec3 oeil = CAMERA_POSITION_WORLD;
	float vite = 10.0 + 4.0 * COLOR.a;
	vec3 chute = vec3(vent.x * 0.1, -1.0, vent.y * 0.1);
	vec3 p = COLOR.rgb * boite + chute * vite * TIME;
	p = oeil + mod(p - oeil, boite) - boite * 0.5;
	vec3 vers = p - oeil;
	float loin = length(vers);
	vec3 cote = normalize(cross(chute, vers));
	// Un trait trop fin scintillerait : au loin, il garde la largeur d'un point de l'écran, mais il pâlit.
	float large = max(0.0040, loin * 0.0012);
	p += normalize(chute) * (UV.y - 0.5) * (0.34 + 0.30 * COLOR.a) + cote * (UV.x - 0.5) * 2.0 * large;
	force = smoothstep(0.7, 1.8, loin) * (1.0 - smoothstep(boite.x * 0.36, boite.x * 0.5, length(vers.xz))) * (0.55 + 0.45 * COLOR.a);
	VERTEX = p;
}

void fragment() {
	// Plus clair en bas, là où la goutte arrive ; pâle le jour, bleuté la nuit.
	ALBEDO = mix(vec3(0.93, 0.96, 1.0), vec3(0.62, 0.70, 0.95), smoothstep(0.35, 1.0, nuit));
	ALPHA = force * smoothstep(0.0, 0.75, UV.y) * (1.0 - smoothstep(0.92, 1.0, UV.y)) * mix(0.60, 0.42, smoothstep(0.35, 1.0, nuit));
}
