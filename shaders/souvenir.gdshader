shader_type spatial;
render_mode unshaded, shadows_disabled;

// La Maison d'Adam telle qu'elle s'en souvient : brodée. Chaque pièce arrive en volant, d'or, puis se pose et prend sa couleur.
// Maillage fait par scripts/souvenir_maison.gd : CUSTOM0 = (milieu de la pièce, son tour de 0 à 1), CUSTOM1 = (d'où elle vient, et
// de combien elle tourne en route), UV2.x = le code des vitres, UV.x = 1 pour ce qui est du grand pignon, 2 pour un grand versant.

// Où en est le chantier, de 0 à 1 ; ce que dure le vol d'une pièce, sur la même mesure.
uniform float chantier = 0.0;
uniform float vol = 0.11;
// Le grand pignon : 1 à sa place, 0 décroché.
uniform float pignon = 1.0;
// Sans son pignon, le comble s'arrête en croupe : le plan au-delà duquel les versants sont coupés.
uniform vec4 croupe = vec4(0.0, 0.0, 0.0, 1.0);
// En effets réduits, rien ne vole : les pièces paraissent à leur place.
uniform float envol = 1.0;
// La lueur de la fin ; celle des fenêtres.
uniform float eclat = 0.0;
uniform float vitres = 1.0;
// Les figures sortent de Blender : leurs couleurs sont comptées autrement.
uniform bool de_blender = false;

varying vec3 ici;
varying vec3 vers;
varying float pose;

void vertex() {
	float tour = clamp((chantier - CUSTOM0.w * (1.0 - vol)) / vol, 0.0, 1.0);
	if (UV.x > 0.5 && UV.x < 1.5) {
		tour = min(tour, clamp((pignon - CUSTOM0.w * 0.4 + 0.1) / 0.6, 0.0, 1.0));
	}
	float reste = pow(1.0 - tour, 3.0);
	float a = CUSTOM1.w * reste * envol;
	vec3 p = VERTEX - CUSTOM0.xyz;
	mat2 r = mat2(vec2(cos(a), -sin(a)), vec2(sin(a), cos(a)));
	p.xz = r * p.xz;
	p.xy = r * p.xy;
	NORMAL.xz = r * NORMAL.xz;
	NORMAL.xy = r * NORMAL.xy;
	VERTEX = CUSTOM0.xyz + p * smoothstep(0.0, 0.18, tour) + CUSTOM1.xyz * reste * envol;
	ici = VERTEX;
	vers = NORMAL;
	pose = tour;
}

void fragment() {
	vec3 n = abs(normalize(vers));
	// Le plan où l'on brode : celui que la face regarde.
	vec2 q = n.y > 0.7 ? ici.xz : vec2(n.x > n.z ? ici.z : ici.x, ici.y);
	bool vitre = UV2.x > 35.5 && UV2.x < 36.5;
	vec3 c = vitre ? mix(vec3(0.10, 0.09, 0.16), vec3(0.95, 0.66, 0.25), vitres) : COLOR.rgb;
	if (de_blender && OUTPUT_IS_SRGB) {
		c = pow(c, vec3(1.0 / 2.2));
	}
	if (vitre) {
		vec2 g = abs(fract(q / 0.24) - 0.5);
		c *= mix(1.0, 0.25, step(0.42, max(g.x, g.y)));
	}
	float lum = 0.55 + 0.45 * clamp(dot(normalize(vers), normalize(vec3(-0.45, 0.62, 0.64))), 0.0, 1.0);
	c *= vitre ? 1.0 : lum * 1.15;
	// Le point : des brins couchés, un rang sur deux décalé. De loin, il se fond.
	float pas = 0.045;
	float loin = 1.0 - smoothstep(0.25, 0.8, fwidth(q.x + q.y) / pas);
	float rang = floor(q.y / pas);
	float brin = abs(fract((q.x + q.y * 0.35) / (pas * 1.9) + rang * 0.5) - 0.5) * 2.0;
	float fil = abs(fract(q.y / pas) - 0.5) * 2.0;
	c *= 1.0 - loin * (0.34 * smoothstep(0.62, 1.0, fil) + 0.22 * smoothstep(0.80, 1.0, brin));
	c += loin * 0.05 * (1.0 - smoothstep(0.0, 0.45, fil));
	// Tant qu'elle vole, la pièce est d'or ; elle prend sa couleur en se posant.
	vec3 or_ = vec3(0.86, 0.60, 0.17) * (0.75 + 0.5 * lum);
	c = mix(or_, c, smoothstep(0.72, 1.0, pose));
	// L'éclat : elle repasse tout entière au fil d'or, le dessin compris.
	float clair = smoothstep(0.04, 0.85, dot(c, vec3(0.30, 0.59, 0.11)));
	c = mix(c, mix(vec3(0.58, 0.30, 0.06), vec3(1.0, 0.87, 0.52), clair), eclat);
	if (pose <= 0.0 || (UV.x > 1.5 && pignon < 0.45 && dot(ici, croupe.xyz) > croupe.w)) {
		discard;
	}
	ALBEDO = c;
}
