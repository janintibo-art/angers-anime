// Les ronds que font les gouttes de pluie : dans chaque case, une goutte tombe, son rond s'élargit et s'efface, puis
// une autre tombe ailleurs. Pour les flaques (toon.gdshaderinc) et pour la Maine (eau.gdshaderinc).

float ronds(vec2 p, float pixel) {
	float total = 0.0;
	for (int k = 0; k < 2; k++) {
		float serre = k == 0 ? 1.7 : 2.6;
		vec2 q = p * serre + float(k) * 17.3;
		vec2 i = floor(q);
		float h = fract(sin(dot(i, vec2(127.1, 311.7))) * 43758.5453);
		float t = TIME * (1.2 + 0.6 * h) + h * 9.0;
		float tour = floor(t);
		float age = t - tour;
		vec2 centre = 0.32 + 0.36 * fract(vec2(h * 57.0 + tour * 0.618, h * 91.0 + tour * 0.414));
		float epais = 0.030 + pixel * serre * 1.5;
		float rayon = distance(q - i, centre);
		total += (1.0 - smoothstep(0.0, epais, abs(rayon - age * 0.31))) * (1.0 - age) * step(0.55, fract(h * 13.0 + tour * 0.37));
	}
	return min(total, 1.0);
}
