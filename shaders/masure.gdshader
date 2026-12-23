shader_type spatial;
render_mode cull_back, specular_disabled;

// Les maisons abandonnées, à part des autres murs de la ville (scripts/masures.gd).
#define MURS
#define SOLS
#define MASURE
#include "toon.gdshaderinc"
