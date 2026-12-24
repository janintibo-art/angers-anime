shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, depth_draw_never, shadows_disabled;

// Le lac de la grande chambre : une vitre teintée posée sur l'image renversée des parois (scripts/lac.gd). À plat, on y voit la
// voûte ; droit dessous, c'est la profondeur. Des gouttes tombent de cent mètres et font des ronds.
global uniform vec4 penombre;
global uniform vec4 torche;
uniform float jour = 0.0;                 // le soleil qui entre par le puits, de 0 à 1
uniform vec4 tache = vec4(0.0, 0.0, 4.0, 0.0);      // où il touche l'eau : x, z, rayon
uniform vec4 barque = vec4(0.0, -1000.0, 0.0, 0.0); // où passe la barque : x, z, son élan, son cap
uniform vec4 plouf = vec4(0.0, 0.0, 99.0, 0.0);     // là où quelqu'un vient de tomber : x, z, depuis combien de secondes, sa force
uniform float finesse = 1.0;
varying vec3 ici;

float h2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float bruit2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Une goutte par carré de sept mètres, chacune à son heure : son rond s'élargit et s'efface.
float gouttes(vec2 p) {
	float r = 0.0;
	for (int i = 0; i <= 1; i++) {
		vec2 q = p / 7.0 + float(i) * 0.5;
		vec2 id = floor(q) + float(i) * 57.0;
		float t = TIME * 0.19 + h2(id) * 9.0;
		float n = floor(t);
		vec2 ou = 0.25 + 0.5 * vec2(h2(id + n * 3.1), h2(id + n * 7.7 + 4.0));
		float d = length(fract(q) - ou) * 7.0;
		float age = fract(t);
		float rayon = age * 5.5;
		float force = (1.0 - smoothstep(0.1, 0.55, age)) * step(d, 1.8);
		r += force * (smoothstep(0.16, 0.0, abs(d - rayon)) + 0.6 * smoothstep(0.10, 0.0, abs(d - rayon * 0.62)));
	}
	return r;
}

void vertex() {
	ici = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 vers = CAMERA_POSITION_WORLD - ici;
	float loin = length(vers);
	vers /= max(loin, 0.001);
	float plonge = abs(vers.y);
	vec2 p = ici.xz;
	float t = TIME;
	float onde = bruit2(p * 0.55 + vec2(t * 0.11, -t * 0.07)) + 0.6 * bruit2(p * 1.4 + vec2(-t * 0.16, t * 0.10));
	// Où le soleil tombe, l'eau s'allume jusqu'au fond.
	float d = length(p - tache.xy);
	float coeur = 1.0 - smoothstep(tache.z * 0.72, tache.z * 1.05, d + 0.5 * (onde - 0.8));
	float halo = exp(-max(d - tache.z, 0.0) * 0.085);
	vec3 fond = mix(vec3(0.030, 0.150, 0.190), vec3(0.050, 0.300, 0.330), clamp(onde - 0.35, 0.0, 1.0));
	fond += vec3(0.05, 0.42, 0.40) * halo * jour + vec3(0.42, 0.55, 0.42) * coeur * jour;
	// Les reflets du soleil au fond : le filet de lumière des piscines.
	float maille = abs(bruit2(p * 1.1 + vec2(t * 0.25, t * 0.17)) - 0.5) + abs(bruit2(p * 1.7 - vec2(t * 0.21, t * 0.13)) - 0.5);
	fond += vec3(0.30, 0.50, 0.40) * smoothstep(0.16, 0.02, maille) * jour * halo * halo * finesse;
	float a = mix(0.24, 0.95, smoothstep(0.04, 0.70, plonge));
	// Des rides claires, couchées ; et les ronds des gouttes.
	float ride = smoothstep(0.90, 1.02, onde + 0.25 * bruit2(p * vec2(0.6, 4.0) + t * 0.2)) * (1.0 - smoothstep(20.0, 70.0, loin));
	float ronds = gouttes(p) * (1.0 - smoothstep(25.0, 60.0, loin));
	// Quelqu'un est tombé : trois grands ronds qui n'en finissent pas.
	float dp = length(p - plouf.xy);
	for (int i = 0; i < 3; i++) {
		float large = max(plouf.z - 0.55 * float(i), 0.0) * 4.6;
		ronds += plouf.w * exp(-plouf.z * 0.42) * smoothstep(0.42 + 0.05 * large, 0.0, abs(dp - large)) * step(0.05, large) * (1.0 - 0.25 * float(i));
	}
	// Le sillage de la barque.
	vec2 q = p - barque.xy;
	float s = sin(barque.w);
	float k = cos(barque.w);
	vec2 l = vec2(q.x * k + q.y * s, -q.x * s + q.y * k);      // x devant, y de côté
	float derriere = max(-l.x, 0.0);
	float v = abs(abs(l.y) - 0.55 - derriere * 0.30);
	float sillage = smoothstep(0.16 + derriere * 0.02, 0.0, v) * step(l.x, 0.9) * exp(-derriere * 0.16) * barque.z;
	vec3 c = fond + vec3(0.35, 0.62, 0.60) * (ride * 0.16 + ronds * 0.42 + sillage * 0.55);
	float feu = torche.w / (1.0 + dot(torche.xyz - ici, torche.xyz - ici) * 0.10);
	c += vec3(0.55, 0.42, 0.24) * feu * (0.25 + 0.6 * ride);
	a = clamp(a + ronds * 0.25 + sillage * 0.35 + coeur * jour * 0.4, 0.0, 1.0);
	float brume = 1.0 - exp(-max(loin - 4.0, 0.0) * penombre.w);
	c = mix(c, penombre.rgb * (0.7 + 0.9 * jour), brume * 0.75);
	if (!OUTPUT_IS_SRGB) {
		c = pow(clamp(c, 0.0, 1.4), vec3(1.9));
	}
	ALBEDO = c;
	ALPHA = a;
}
