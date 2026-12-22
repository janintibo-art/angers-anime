shader_type spatial;
render_mode cull_back, specular_disabled;

// Les bâtiments, les salles, la gare : tout toon.gdshaderinc.
#define MURS
#define SOLS
#include "toon.gdshaderinc"
