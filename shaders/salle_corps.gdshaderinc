// Les salles : couleurs peintes et lumière cuite dans l'atelier (outils/blender/atelier.py). Aucune lampe à calculer,
// sauf l'ombre des personnages et le projecteur du théâtre.
// COLOR : la couleur (telle qu'on la voit) et la matière ; UV en mètres ; UV2 : la place dans l'image de lumière, ou
// x < 0 ; CUSTOM0 et CUSTOM1 : la lumière du jour et celle des lampes, au sommet.

global uniform float nuit;
uniform sampler2D lumiere : filter_linear, repeat_disable, hint_default_white;
uniform vec3 force_jour = vec3(1.0);
uniform vec3 force_lampes = vec3(1.0);
// Ce que l'ombre d'un personnage retire au sol (0 : pas d'ombres).
uniform float part_ombre = 0.0;
uniform float finesse = 1.0;
#ifdef COUPE
// Vue d'en haut (scripts/amenager.gd) : on enlève tout ce qui dépasse cette hauteur, et ce qui pend au mur le plus proche
// de la caméra, qu'on ne voit que de dos (le mur : son sens vers dedans, puis sa distance à l'origine).
uniform float coupe = 1000.0;
uniform vec3 mur_devant = vec3(0.0, 0.0, -1000.0);
varying vec3 ici_salle;
#endif

varying flat int style;
varying vec3 jour_sommet;
varying vec3 lampes_sommet;
varying vec3 normale_salle;

const float PLAFOND = 2.6;
// Sur téléphone (rendu Compatibilité), les lumières s'ajoutent une à une sur une image déjà réglée pour l'écran : rendre
// la part d'ombre telle quelle donnait un quart de clarté en trop, et brûlait les murs clairs.
const vec2 RENDU_TELEPHONE = vec2(1.137, 2.4);
// La même clarté sur téléphone que sur PC (1,9 au calcul, 2,2 à l'écran).
const float ECRAN_TELEPHONE = 0.864;

#include "salle.gdshaderinc"

void vertex() {
	style = int(COLOR.a * 255.0 + 0.5);
	jour_sommet = CUSTOM0.rgb;
	lampes_sommet = CUSTOM1.rgb;
	normale_salle = NORMAL;
#ifdef COUPE
	ici_salle = VERTEX;
#endif
}

void fragment() {
#ifdef COUPE
	if (ici_salle.y > coupe || (ici_salle.y > 1.0 && dot(ici_salle.xz, mur_devant.xy) - mur_devant.z < 0.6)) {
		discard;
	}
#endif
	vec3 a = jour_sommet;
	vec3 b = lampes_sommet;
	if (UV2.x >= 0.0) {
		a = texture(lumiere, UV2).rgb;
		b = texture(lumiere, UV2 + vec2(0.5, 0.0)).rgb;
	}
	vec3 l = (a * a * force_jour + b * b * force_lampes) * PLAFOND;
	float seul = 0.0;
	vec3 c = style == GLACE ? glace(COLOR.rgb, mat3(INV_VIEW_MATRIX) * reflect(-VIEW, NORMAL), UV)
			: peindre(COLOR.rgb, style, UV, NORMAL, VIEW, normale_salle, seul);
	// Les ombres tirent un peu vers le mauve, les pleines lumières vers le doré.
	float force = dot(l, vec3(0.3, 0.6, 0.1));
	vec3 eclat = sqrt(l) * mix(vec3(0.93, 0.92, 1.06), vec3(1.02, 1.0, 0.97), smoothstep(0.05, 0.7, force));
	// Jour et lampes ensemble ne brûlent pas les blancs.
	float haut = max(eclat.r, max(eclat.g, eclat.b));
	eclat *= haut > 0.85 ? (0.85 + (haut - 0.85) * 0.5) / haut : 1.0;
	c *= mix(eclat, vec3(1.0), seul);
	c = pow(clamp(c, 0.0, 1.4), vec3(OUTPUT_IS_SRGB ? ECRAN_TELEPHONE : 1.9));
	ALBEDO = c;
	EMISSION = c * (1.0 - part_ombre * (1.0 - seul));
	ROUGHNESS = 1.0;
}

void light() {
	if (LIGHT_IS_DIRECTIONAL) {
		// Il n'y a que les personnages pour faire de l'ombre : ailleurs, on rend tout ce qu'on avait retiré.
		float part = OUTPUT_IS_SRGB ? pow(part_ombre * RENDU_TELEPHONE.x, RENDU_TELEPHONE.y) : part_ombre;
		DIFFUSE_LIGHT += vec3(part * smoothstep(0.2, 0.8, ATTENUATION));
	} else {
		DIFFUSE_LIGHT += LIGHT_COLOR / PI * smoothstep(0.0, 0.35, ATTENUATION) * max(dot(NORMAL, LIGHT), 0.0);
	}
}
