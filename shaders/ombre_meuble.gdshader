shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_never, cull_back;

// L'ombre d'un objet posé : un rectangle aux bords fondus, à ses mesures (scripts/trouvailles.gd).

uniform vec2 demi = vec2(0.5);
uniform float flou = 0.15;
uniform float force = 0.5;

varying vec2 ici;

void vertex() {
	ici = VERTEX.xz;
}

void fragment() {
	vec2 q = abs(ici) - (demi - flou);
	float loin = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - flou;
	// Presque noire : une ombre plus claire que le carreau sombre qu'elle couvre se voit comme une tache.
	ALBEDO = vec3(0.012, 0.008, 0.016);
	ALPHA = 0.86 * force * (1.0 - smoothstep(-flou, flou, loin));
}
