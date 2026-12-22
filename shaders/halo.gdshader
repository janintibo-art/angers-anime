shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

// Halo lumineux des lampadaires : flaque de lumière au sol ou lueur autour de la lanterne.
// Son intensité suit le paramètre global « nuit » (0 le jour, 1 la nuit).

global uniform float nuit;
uniform vec3 couleur : source_color = vec3(1.0, 0.78, 0.42);
uniform float force = 0.5;
uniform bool face_camera = false;
// Rapproche le halo de l'œil, pour que la carrosserie ne le coupe pas en deux.
uniform float avance = 0.0;

void vertex() {
	if (face_camera) {
		float taille = length(MODEL_MATRIX[0].xyz);
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * taille, INV_VIEW_MATRIX[1] * taille, INV_VIEW_MATRIX[2] * taille, MODEL_MATRIX[3]);
		MODELVIEW_MATRIX[3].xyz *= 1.0 - avance / max(length(MODELVIEW_MATRIX[3].xyz), avance + 0.5);
		MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
	}
}

void fragment() {
	float d = length(UV - vec2(0.5)) * 2.0;
	float a = pow(max(1.0 - d, 0.0), 2.0);
	ALBEDO = couleur * COLOR.rgb * a * force * nuit;
}
