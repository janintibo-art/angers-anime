shader_type spatial;
render_mode cull_back, specular_disabled, ambient_light_disabled;

// Le public simplifié du Grand Théâtre : les matières et les deux lumières des salles (salle.gdshader), et trois
// mouvements calculés ici, sans squelette : on respire, on rit, on applaudit. UV2.y dit ce qui bouge (1 et 2 : les mains).

global uniform float nuit;
uniform vec3 force_jour = vec3(1.0);
uniform vec3 force_lampes = vec3(1.0);
uniform float finesse = 1.0;
uniform float rire = 0.0;
uniform float bravo = 0.0;
uniform float sursaut = 0.0;

varying flat int style;
varying vec3 jour_sommet;
varying vec3 lampes_sommet;
varying vec3 normale_salle;

const float PLAFOND = 2.6;

#include "salle.gdshaderinc"

void vertex() {
	style = int(COLOR.a * 255.0 + 0.5);
	jour_sommet = CUSTOM0.rgb;
	lampes_sommet = CUSTOM1.rgb;
	normale_salle = NORMAL;
	float qui = fract(sin(float(INSTANCE_ID) * 12.9898 + 0.7) * 43758.5453);
	float t = TIME + qui * 6.283;
	float haut = smoothstep(0.5, 1.2, VERTEX.y);
	// Chacun respire et se penche un peu, à son rythme ; le rire secoue les épaules.
	VERTEX.z += haut * 0.018 * sin(t * (0.5 + 0.4 * qui));
	VERTEX.y += haut * (0.005 * sin(t * 1.7) + 0.030 * rire * abs(sin(t * 9.0)));
	VERTEX.x += haut * (0.05 * rire * (0.5 + 0.5 * sin(t * 2.3)) - 0.07 * sursaut);
	if (UV2.y > 0.5) {
		float cote = UV2.y > 1.5 ? 1.0 : -1.0;
		float bout = smoothstep(0.02, 0.24, VERTEX.x);
		float frappe = 0.5 + 0.5 * sin(TIME * (15.0 + 3.0 * qui) + qui * 9.0);
		VERTEX.z += bout * cote * mix(0.0, mix(-0.066, 0.05, frappe), bravo);
		VERTEX.y += bout * 0.20 * bravo;
	}
}

void fragment() {
	vec3 l = (jour_sommet * jour_sommet * force_jour + lampes_sommet * lampes_sommet * force_lampes) * PLAFOND;
	float seul = 0.0;
	vec3 c = peindre(COLOR.rgb, style, UV, NORMAL, VIEW, normale_salle, seul);
	float force = dot(l, vec3(0.3, 0.6, 0.1));
	c *= sqrt(l) * mix(vec3(0.93, 0.92, 1.06), vec3(1.02, 1.0, 0.97), smoothstep(0.05, 0.7, force));
	if (!OUTPUT_IS_SRGB) {
		c = pow(clamp(c, 0.0, 1.4), vec3(1.9));
	}
	ALBEDO = c;
	EMISSION = c;
	ROUGHNESS = 1.0;
}

void light() {
	DIFFUSE_LIGHT += vec3(0.0);
}
