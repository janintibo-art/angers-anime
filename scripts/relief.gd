extends RefCounted
## Le relief d'Angers : une altitude tous les cinq mètres, de la Doutre à Mûrs-Érigné. C'est le relevé de
## l'IGN (RGE ALTI, Licence Ouverte 2.0), remis en ordre par outils/relief/fabriquer_terrain.py. Le zéro
## est le niveau de la Maine et de la Loire ; le château est à 31 m, la Roche de Mûrs à 33 m.
##
## Tout ce qui touche le sol passe par `hauteur` : elle rend, au millimètre, le sol qu'on voit et qu'on heurte.

const Paquet := preload("res://scripts/paquet.gd")
const FICHIER := "res://donnees/relief.bin"
## Au-dessus, ce n'est plus la ville : les salles des intérieurs sont bâties à 500 m d'altitude.
const PLAFOND := 200.0

static var paquet: Paquet = null
static var _h := PackedFloat32Array()
static var _n := 0            # sommets par rang
static var _x0 := 0.0
static var _z0 := 0.0
static var _pas := 5.0
static var _u_max := 0.0
static var _v_max := 0.0


static func charger() -> bool:
	if _n > 0:
		return true
	paquet = Paquet.new()
	if not paquet.ouvrir(FICHIER):
		return false
	var h := paquet.octets("grille").to_float32_array()
	_x0 = float(paquet.table["x0"])
	_z0 = float(paquet.table["z0"])
	_pas = float(paquet.table["pas"])
	_u_max = float(paquet.table["colonnes"]) - 1.00001
	_v_max = float(paquet.table["rangs"]) - 1.00001
	_h = h
	_n = int(paquet.table["colonnes"])
	return true


## Hauteur du sol en ce point du plan. Chaque case de la grille est coupée en deux triangles, dans un sens
## puis dans l'autre, comme un drapeau : ce sont les morceaux des triangles du terrain (outils/relief/rtin.py).
static func hauteur(x: float, z: float) -> float:
	if _n == 0 and not charger():
		return 0.0
	var u := clampf((x - _x0) / _pas, 0.0, _u_max)
	var v := clampf((z - _z0) / _pas, 0.0, _v_max)
	var i := int(u)
	var j := int(v)
	u -= i
	v -= j
	var k := j * _n + i
	var a := _h[k]
	var b := _h[k + 1]
	var c := _h[k + _n]
	var d := _h[k + _n + 1]
	if (i + j) & 1 == 0:
		if u > v:
			return a + (b - a) * u + (d - b) * v
		return a + (d - c) * u + (c - a) * v
	if u + v < 1.0:
		return a + (b - a) * u + (c - a) * v
	return d + (c - d) * (1.0 - u) + (b - d) * (1.0 - v)


## Les demi-cases de la grille qui touchent ce rectangle du plan (x, z) : trois coins chacune. Le sol y est plan : ce
## qu'on drape dessus, triangle par triangle, ne passe jamais dessous (le sable du manège, ecurie.gd).
static func mailles(zone: Rect2) -> Array[PackedVector2Array]:
	var res: Array[PackedVector2Array] = []
	if _n == 0 and not charger():
		return res
	var i0 := maxi(int(floor((zone.position.x - _x0) / _pas)), 0)
	var i1 := mini(int(floor((zone.end.x - _x0) / _pas)), int(_u_max))
	var j0 := maxi(int(floor((zone.position.y - _z0) / _pas)), 0)
	var j1 := mini(int(floor((zone.end.y - _z0) / _pas)), int(_v_max))
	for j in range(j0, j1 + 1):
		for i in range(i0, i1 + 1):
			var a := Vector2(_x0 + i * _pas, _z0 + j * _pas)
			var b := a + Vector2(_pas, 0.0)
			var c := a + Vector2(0.0, _pas)
			var d := a + Vector2(_pas, _pas)
			if (i + j) & 1 == 0:
				res.append(PackedVector2Array([a, b, d]))
				res.append(PackedVector2Array([a, d, c]))
			else:
				res.append(PackedVector2Array([a, b, c]))
				res.append(PackedVector2Array([b, d, c]))
	return res


## Vrai si l'on est dans la ville, et pas dans une salle.
static func dehors(p: Vector3) -> bool:
	return p.y < PLAFOND


## Le point du sol à la verticale de `p`.
static func au_sol(p: Vector3, au_dessus := 0.0) -> Vector3:
	return Vector3(p.x, hauteur(p.x, p.z) + au_dessus, p.z)


static func normale(x: float, z: float, r := 1.5) -> Vector3:
	return Vector3(hauteur(x - r, z) - hauteur(x + r, z), 2.0 * r, hauteur(x, z - r) - hauteur(x, z + r)).normalized()


## Le plus haut du sol sous un objet de cette taille : posé là, il ne s'enfonce nulle part.
static func sous(x: float, z: float, r: float) -> float:
	return maxf(hauteur(x, z), maxf(maxf(hauteur(x - r, z), hauteur(x + r, z)), maxf(hauteur(x, z - r), hauteur(x, z + r))))


## Une orientation dans le plan, couchée sur la pente : une voiture garée, un véhicule arrêté.
static func assiette(b: Basis, x: float, z: float, r := 1.5) -> Basis:
	var n := normale(x, z, r)
	var axe := Vector3.UP.cross(n)
	var s := axe.length()
	if s < 0.0001:
		return b
	return Basis(axe / s, asin(clampf(s, 0.0, 1.0))) * b


## Le sol solide de toute la carte, par dalles : une forme par dalle, un seul corps.
static func corps() -> StaticBody3D:
	var c := StaticBody3D.new()
	c.name = "SolCollision"
	c.collision_layer = 1
	c.add_to_group("relief")
	if not charger():
		return c
	for cle in (paquet.table["solide"] as Dictionary):
		var forme := ConcavePolygonShape3D.new()
		forme.backface_collision = true
		forme.set_faces(paquet.octets("solide", cle).to_vector3_array())
		var proprietaire := c.create_shape_owner(c)
		c.shape_owner_add_shape(proprietaire, forme)
	return c
