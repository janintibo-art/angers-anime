shader_type spatial;
render_mode cull_back, specular_disabled, ambient_light_disabled;

// La salle vue d'en haut, sans son plafond : pour aménager un squat (scripts/amenager.gd).
#define COUPE
#include "salle_corps.gdshaderinc"
