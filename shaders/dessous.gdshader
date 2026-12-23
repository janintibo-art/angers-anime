shader_type spatial;
render_mode cull_back, specular_disabled, ambient_light_disabled;

// Le dessous d'Angers : les mêmes couleurs peintes et la même lumière cuite que les salles, et la torche en plus.
global uniform float nuit;
uniform sampler2D lumiere : filter_linear, repeat_disable, hint_default_white;
uniform vec3 force_jour = vec3(1.0);
uniform vec3 force_lampes = vec3(1.0);
uniform float part_ombre = 0.0;
uniform float finesse = 1.0;

varying flat int style;
varying vec3 jour_sommet;
varying vec3 lampes_sommet;
varying vec3 normale_salle;

const float PLAFOND = 2.6;

#include "salle.gdshaderinc"
#include "dessous.gdshaderinc"

void vertex() {
	style = int(COLOR.a * 255.0 + 0.5);
	jour_sommet = CUSTOM0.rgb;
	lampes_sommet = CUSTOM1.rgb;
	normale_salle = NORMAL;
	ici = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 a = jour_sommet;
	vec3 b = lampes_sommet;
	if (UV2.x >= 0.0) {
		a = texture(lumiere, UV2).rgb;
		b = texture(lumiere, UV2 + vec2(0.5, 0.0)).rgb;
	}
	vec3 n = normalize(normale_salle);
	vec3 vers = CAMERA_POSITION_WORLD - ici;
	float loin = length(vers);
	vers /= max(loin, 0.001);
	float seul = 0.0;
	float mouille = 0.0;
	vec3 c = style < 29 ? peindre(COLOR.rgb, style, UV, NORMAL, VIEW, normale_salle, seul) : peindre_dessous(COLOR.rgb, style, UV, n, seul, mouille);
	float reflet = 0.0;
	vec3 feu = lueur_de_torche(n, vers, mouille, reflet);
	vec3 l = (a * a * force_jour + b * b * force_lampes) * PLAFOND + feu;
	// Les ombres tirent vers le bleu de l'eau, les pleines lumières vers le doré.
	float force = dot(l, vec3(0.3, 0.6, 0.1));
	vec3 eclat = sqrt(l) * mix(vec3(0.78, 0.90, 1.12), vec3(1.02, 1.0, 0.97), smoothstep(0.02, 0.45, force));
	float haut = max(eclat.r, max(eclat.g, eclat.b));
	eclat *= haut > 0.90 ? (0.90 + (haut - 0.90) * 0.45) / haut : 1.0;
	c = c * mix(eclat, vec3(1.0), seul) + vec3(1.0, 0.80, 0.55) * reflet * 0.34;
	// Plus c'est loin, plus la galerie se noie dans la pénombre.
	float brume = 1.0 - exp(-max(loin - 4.0, 0.0) * penombre.w);
	c = mix(c, penombre.rgb * (0.6 + 0.8 * min(force, 1.0)), brume * (1.0 - 0.55 * seul));
	if (!OUTPUT_IS_SRGB) {
		c = pow(clamp(c, 0.0, 1.4), vec3(1.9));
	}
	ALBEDO = c;
	EMISSION = c * (1.0 - part_ombre * (1.0 - seul));
	ROUGHNESS = 1.0;
}

void light() {
	if (LIGHT_IS_DIRECTIONAL) {
		DIFFUSE_LIGHT += vec3(part_ombre * smoothstep(0.2, 0.8, ATTENUATION));
	}
}
