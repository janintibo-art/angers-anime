shader_type spatial;
render_mode cull_back, specular_disabled;

// Les rues, les pelouses, les falaises et les murs de quai (toon.gdshaderinc, sans les façades).
#define SOLS
#include "toon.gdshaderinc"
