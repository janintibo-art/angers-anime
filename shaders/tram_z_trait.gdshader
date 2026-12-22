shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;

// Le trait du Tram Z : d'or au lieu d'encre, et tissé avec le reste de la rame.

#include "tram_z.gdshaderinc"

varying vec3 place;
varying vec3 normale_ici;

void vertex() {
	place = VERTEX;
	normale_ici = NORMAL;
	float loin = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
	VERTEX += CUSTOM0.xyz * clamp(loin * 0.0024, 0.028, 0.30);
}

void fragment() {
	float rangee;
	if (fil_passe(place, normalize(normale_ici), voiture.x + place.z * voiture.y, rangee) < 0.0) {
		discard;
	}
	vec3 c = vec3(0.98, 0.78, 0.38);
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(1.9));
}
