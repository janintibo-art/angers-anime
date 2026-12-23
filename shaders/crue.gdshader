shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

// La chasse royale : un ruban d'eau le long des galeries (scripts/nacelle.gd). UV.x : mètres depuis le milieu ; UV.y : mètres
// depuis le départ ; UV2.x : la demi-largeur à cet endroit. L'eau n'existe que derrière le front de la vague.
global uniform vec4 torche;
global uniform vec4 penombre;
uniform float front = 0.0;
uniform float repli = -100.0;        // derrière, elle est déjà redescendue
uniform float niveau = 0.34;
uniform float creux = 0.75;

varying vec3 ici;
varying float hauteur;

float h2(vec2 p) {
	return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5);
}

float bruit2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	float s = UV.y;
	float d = front - s;
	float monte = smoothstep(-0.4, 1.8, d) * (1.0 - smoothstep(0.0, 34.0, repli - s));
	float crete = 0.34 * exp(-pow((d - 1.6) / 1.5, 2.0)) * monte;
	float houle = 0.045 * sin(s * 1.35 - TIME * 5.2) + 0.030 * sin(s * 2.7 + UV.x * 1.6 - TIME * 7.1) + 0.022 * sin(UV.x * 3.3 + s * 0.8 + TIME * 3.1);
	hauteur = houle + crete;
	VERTEX.y += -creux + (creux + niveau) * monte + (houle + crete) * monte;
	ici = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float d = front - UV.y;
	if (d < -0.3) {
		discard;
	}
	// Des filets d'écume couchés dans le courant, qui avancent avec lui.
	vec2 p = vec2(UV.x * 1.5, UV.y * 0.36 - TIME * 1.9);
	float n = bruit2(p * vec2(1.6, 1.0) + bruit2(p * 2.3) * 1.3);
	float filet = smoothstep(0.60, 0.72, n) - smoothstep(0.72, 0.84, n);
	float petit = smoothstep(0.70, 0.86, bruit2(vec2(UV.x * 5.0, UV.y * 1.4 - TIME * 5.0)));
	float bord = smoothstep(UV2.x - 0.30, UV2.x - 0.04, abs(UV.x) + 0.10 * bruit2(vec2(UV.y * 2.2 - TIME * 6.0, 3.0)));
	float mousse = clamp(max(max(filet, petit * 0.7), bord), 0.0, 1.0);
	mousse = max(mousse, 1.0 - smoothstep(0.7, 2.8, d + 0.9 * bruit2(vec2(UV.x * 3.0, TIME * 6.0))));
	mousse = max(mousse, smoothstep(0.075, 0.095, hauteur) * 0.65);
	vec3 c = mix(vec3(0.07, 0.30, 0.34), vec3(0.16, 0.50, 0.50), smoothstep(-0.07, 0.07, hauteur));
	c = mix(c, vec3(0.80, 0.95, 0.92), floor(mousse * 3.0 + 0.35) / 3.0);
	float dt = distance(torche.xyz, ici);
	float lueur = torche.w / (1.0 + dt * dt * 0.075) * (1.0 - smoothstep(12.0, 20.0, dt));
	c *= vec3(0.40, 0.46, 0.50) + vec3(1.0, 0.78, 0.52) * lueur * 1.05;
	float loin = distance(CAMERA_POSITION_WORLD, ici);
	c = mix(c, penombre.rgb, 1.0 - exp(-max(loin - 4.0, 0.0) * penombre.w));
	if (!OUTPUT_IS_SRGB) {
		c = pow(clamp(c, 0.0, 1.2), vec3(1.9));
	}
	ALBEDO = c;
}
