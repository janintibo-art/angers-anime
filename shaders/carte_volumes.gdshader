shader_type spatial;
render_mode unshaded, skip_vertex_transform, shadows_disabled;
// Les maisons de la carte (donnees/carte.bin, « volume ») : du carton peint, qui se dresse quand on s'approche.
// UV : l'altitude du pied de la maison, et la couleur du mur ou du toit. Le nœud s'étire en hauteur (scripts/carte.gd).

uniform float gonfle = 1.6;
uniform bool encre = false;       // les arêtes
uniform vec3 pion = vec3(0.0);    // le roi : où il est, et la place qu'il prend ; les maisons s'aplatissent dessous
global uniform float champ_carte;
varying vec3 lieu;
varying float haut;
varying flat vec3 teinte;

void vertex() {
	vec3 m = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	haut = VERTEX.y;
	m.y = m.y * smoothstep(pion.z, pion.z * 1.8 + 0.01, distance(m.xz, pion.xy)) + UV.x * gonfle;
	lieu = m;
	teinte = vec3(floor(UV.y / 65536.0), floor(mod(UV.y / 256.0, 256.0)), mod(UV.y, 256.0)) / 255.0;
	VERTEX = (VIEW_MATRIX * vec4(m, 1.0)).xyz;
	if (encre) {
		VERTEX *= 0.9985;
	}
}

void fragment() {
	vec3 c = teinte;
	if (encre) {
		// De loin, les traits seraient trop serrés : ils pâlissent vers la couleur de la maison.
		c = mix(vec3(0.29, 0.20, 0.15), c * 0.74, smoothstep(380.0, 1200.0, champ_carte));
	} else {
		vec3 n = normalize(cross(dFdx(lieu), dFdy(lieu)));
		n *= sign(dot(n, CAMERA_POSITION_WORLD - lieu));
		float jour = dot(n, normalize(vec3(-0.52, 0.66, 0.34)));
		c *= 0.62 + 0.50 * max(jour, 0.0) + 0.12 * min(jour, 0.0);
		if (abs(n.y) < 0.35) {
			// Un peu d'ombre au pied, et des fenêtres au crayon quand on est tout près.
			c *= 0.80 + 0.20 * smoothstep(0.0, 6.0, haut);
			vec2 q = vec2(dot(lieu.xz, normalize(vec2(-n.z, n.x))), haut);
			vec2 w = fwidth(q);
			vec2 f = abs(fract(q / vec2(2.5, 3.0)) - vec2(0.5, 0.55));
			vec2 d = (f - vec2(0.17, 0.24)) * vec2(2.5, 3.0);
			float net = 1.0 - smoothstep(0.35, 1.1, max(w.x, w.y));
			float fenetre = 1.0 - smoothstep(0.0, max(w.x, w.y) * 1.5 + 0.02, max(d.x, d.y));
			c = mix(c, c * vec3(0.50, 0.46, 0.50), fenetre * net * 0.8);
		}
	}
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(2.2));
}
