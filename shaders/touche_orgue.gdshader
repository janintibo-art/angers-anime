shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

// Une touche de lumière du petit orgue (quête 6, scripts/orgue.gd) : un signe gravé dans un rond. Quand vient son tour, elle respire ;
// jouée, elle reste allumée. Rien ne clignote. Les signes : outils/orgue/signes.py, le rang du bas.

uniform sampler2D signes : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float rang = 0.0;                                   // 0 l'étoile, 1 la fiole, 2 la couronne
uniform vec3 teinte = vec3(1.0, 0.8, 0.4);
uniform float force : hint_range(0.0, 1.0) = 0.0;
uniform float jouee : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	float signe = texture(signes, vec2((UV.x + rang) / 3.0, 0.5 + UV.y * 0.5)).a;
	float r = length(UV * 2.0 - 1.0);
	float souffle = mix(0.74 + 0.26 * sin(TIME * 2.2 + rang * 2.1), 1.0, jouee);
	float fond = smoothstep(1.0, 0.35, r) * (0.20 + 0.30 * jouee);
	vec3 c = (teinte * (signe * 0.95 + fond) + vec3(signe * 0.40 * jouee)) * force * souffle;
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(1.9));
}
