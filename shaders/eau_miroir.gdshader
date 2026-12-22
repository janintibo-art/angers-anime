shader_type spatial;
render_mode cull_back, unshaded, shadows_disabled;

// L'eau sur PC : la même (eau.gdshaderinc), avec plus de plans sur la rive et le miroir de l'image. Le rayon
// réfléchi est suivi dans ce que l'écran montre déjà ; là où il en sort, la carte des rives prend le relais.

#define PAS_VERS_LA_RIVE 6
#define PLANS_DE_RIVE 4
#define MIROIR

uniform sampler2D image_ecran : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D profondeur : hint_depth_texture, filter_nearest, repeat_disable;

float recul_de(vec2 uv, mat4 inverse) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec3 ndc = vec3(uv, textureLod(profondeur, uv, 0.0).x) * 2.0 - 1.0;
#else
	vec3 ndc = vec3(uv * 2.0 - 1.0, textureLod(profondeur, uv, 0.0).x);
#endif
	vec4 v = inverse * vec4(ndc, 1.0);
	return -v.z / v.w;
}

// p et r dans le repère de la caméra : couleur trouvée, et confiance.
vec4 miroir(vec3 p, vec3 r, mat4 projection, mat4 inverse) {
	float s = 0.6;
	float avant = 0.0;
	for (int k = 0; k < 26; k++) {
		vec3 q = p + r * s;
		vec4 c = projection * vec4(q, 1.0);
		vec2 uv = c.xy / c.w * 0.5 + 0.5;
		if (c.w <= 0.0 || uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
			break;
		}
		float ecart = -q.z - recul_de(uv, inverse);
		if (ecart > 0.0) {
			if (ecart > s * 0.30 + 2.0) {
				avant = s;
				s *= 1.26;
				continue;
			}
			// On est passé derrière : quatre pas en arrière, de moitié en moitié.
			float a = avant;
			float b = s;
			for (int m = 0; m < 4; m++) {
				float mi = (a + b) * 0.5;
				vec3 qm = p + r * mi;
				vec4 cm = projection * vec4(qm, 1.0);
				uv = cm.xy / cm.w * 0.5 + 0.5;
				if (-qm.z - recul_de(uv, inverse) > 0.0) {
					b = mi;
				} else {
					a = mi;
				}
			}
			vec2 marge = smoothstep(vec2(0.0), vec2(0.08), uv) * (1.0 - smoothstep(vec2(0.92), vec2(1.0), uv));
			return vec4(textureLod(image_ecran, uv, 0.0).rgb, marge.x * marge.y);
		}
		avant = s;
		s *= 1.26;
	}
	return vec4(0.0);
}

#include "eau.gdshaderinc"
