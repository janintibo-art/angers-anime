shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, ambient_light_disabled;

// Le train de 1948 : une buée bleue, plus vive sur les bords, à travers laquelle on voit le mur. Rien n'y clignote : elle ondule.
uniform float presence : hint_range(0.0, 1.0) = 1.0;
// Où la terre s'arrête, le long du chemin : il sort d'un mur, il rentre dans l'autre.
uniform vec3 sortie = vec3(0.0);
uniform vec3 le_long = vec3(1.0, 0.0, 0.0);
uniform float longueur = 44.0;

varying vec3 ici;

void vertex() {
	ici = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX.x += 0.018 * sin(ici.y * 5.0 + TIME * 3.1);
}

void fragment() {
	float bord = pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 1.6);
	float onde = 0.5 + 0.5 * sin(ici.y * 7.0 - TIME * 2.4 + sin(dot(ici, le_long) * 1.3) * 1.4);
	float lampe = 1.0 - step(0.65, COLOR.a);          // les fenêtres et le fanal, dans l'opacité des couleurs peintes
	float s = dot(ici - sortie, le_long);
	float dehors = smoothstep(-0.6, 1.6, s) * (1.0 - smoothstep(longueur - 1.2, longueur + 0.4, s));
	// Tout contre l'oeil, il s'efface : on lui passe à travers.
	float pres = smoothstep(0.5, 4.5, -VERTEX.z);
	ALBEDO = COLOR.rgb * mix(0.06 + 0.40 * bord + 0.08 * onde, 0.62, lampe) * (0.25 + 0.75 * pres);
	ALPHA = presence * dehors;
}
