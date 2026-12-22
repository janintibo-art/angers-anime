// Le Tram Z se tisse rangée par rangée, du nez vers l'arrière, et se défait de même (scripts/tram_z.gd).

// Ce qui est tissé, puis ce qui s'est défait, de 0 à 1.
uniform float tisse = 1.0;
uniform float defait = 0.0;
// Le milieu de cette voiture, en mètres derrière le nez de la rame ; -1 si son modèle est retourné (la dernière).
instance uniform vec2 voiture = vec2(5.3, 1.0);

const float LONGUEUR = 31.5;
const float RANGEE = 0.07;

float alea(float n) {
	return fract(sin(n * 91.7 + 3.1) * 43758.5);
}

// Mètres de fil déjà passés en ce point : négatif, la rangée n'y est pas encore, ou n'y est plus.
float fil_passe(vec3 p, vec3 n, float le_long, out float rangee) {
	rangee = (abs(n.y) > 0.6 ? p.x + 7.0 : p.y) / RANGEE;
	float retard = alea(floor(rangee)) * 9.0;
	float venu = tisse < 1.0 ? tisse * (LONGUEUR + 9.0) - retard - le_long : 9.0;
	float reste = defait > 0.0 ? le_long + retard - defait * (LONGUEUR + 9.0) : 9.0;
	return min(venu, reste);
}
