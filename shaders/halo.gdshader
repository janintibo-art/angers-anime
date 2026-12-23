shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

// Halo lumineux des lampadaires : flaque de lumière au sol ou lueur autour de la lanterne.
// Son intensité suit le paramètre global « nuit » (0 le jour, 1 la nuit).

global uniform float nuit;
uniform vec3 couleur : source_color = vec3(1.0, 0.78, 0.42);
uniform float force = 0.5;
// Sous la ville, il fait nuit à toute heure.
uniform float toujours = 0.0;
uniform bool face_camera = false;
// Rapproche le halo de l'œil, pour que la carrosserie ne le coupe pas en deux.
uniform float avance = 0.0;
// Sous la pluie : la lampe se reflète dans la rue, étirée vers l'œil. `hauteur` : celle de la lanterne, `sol_roi` : le
// sol sous le roi, car la rue descend peut-être de l'une à l'autre.
uniform bool trainee = false;
uniform float hauteur = 3.5;
uniform float sol_roi = 0.0;

void vertex() {
	if (trainee) {
		vec3 lampe = MODEL_MATRIX[3].xyz;
		vec3 oeil = CAMERA_POSITION_WORLD;
		vec2 vers = oeil.xz - lampe.xz;
		float loin = max(length(vers), 0.01);
		vers /= loin;
		float pied = lampe.y - hauteur;
		// Le miroir est là où la rue voit la lampe et l'œil sous le même angle.
		float miroir = loin * hauteur / (hauteur + max(oeil.y - sol_roi, 0.4));
		float long = clamp(loin * 0.30, 1.0, 9.0);
		float ou = clamp(miroir + (UV.y - 0.45) * long, 0.0, loin);
		vec2 p = lampe.xz + vers * ou + vec2(-vers.y, vers.x) * (UV.x - 0.5) * clamp(loin * 0.05, 0.5, 1.5);
		VERTEX = (inverse(MODEL_MATRIX) * vec4(p.x, mix(pied, sol_roi, ou / loin) + 0.14, p.y, 1.0)).xyz;
	}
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
	if (trainee) {
		// Trois touches de pinceau côte à côte, que la rue brise.
		float u = abs(UV.x - 0.5) * 2.0;
		float brise = 0.72 + 0.28 * sin(UV.y * 34.0 + sin(UV.x * 9.0) * 2.0 + TIME * 2.0);
		a = (1.0 - smoothstep(0.35, 1.0, u)) * smoothstep(0.0, 0.25, UV.y) * (1.0 - smoothstep(0.55, 1.0, UV.y)) * brise;
	}
	ALBEDO = couleur * COLOR.rgb * a * force * max(nuit, toujours);
}
