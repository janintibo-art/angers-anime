extends RefCounted
## Le plan des endroits où un piéton tient debout (donnees/plan_pietons.json, une case par mètre,
## fabriqué par outils/plan/fabriquer_plan.gd) et la recherche de chemin qui s'appuie dessus.
## La carte entière reste en mémoire sous forme de bits ; le calcul des chemins ne porte que sur
## une fenêtre autour du roi, refaite quand il s'éloigne (environ 2 ms).

const Relief := preload("res://scripts/relief.gd")
const DONNEES := "res://donnees/plan_pietons.json"
## Demi-côté de la fenêtre, en mètres (multiple de 8, comme les octets du plan).
const DEMI := 96

static var _bits: PackedByteArray
static var _x0 := 0
static var _z0 := 0
static var _largeur := 0
static var _hauteur := 0

var _grille := AStarGrid2D.new()
var _milieu := Vector2i(1 << 20, 0)


static func charger() -> bool:
	if not _bits.is_empty():
		return true
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))
	if not (lu is Dictionary):
		push_warning("Plan des piétons illisible : " + DONNEES)
		return false
	_x0 = int(lu["x0"])
	_z0 = int(lu["z0"])
	_largeur = int(lu["largeur"])
	_hauteur = int(lu["hauteur"])
	_bits = Marshalls.base64_to_raw(String(lu["cases"])).decompress(_largeur / 8 * _hauteur, FileAccess.COMPRESSION_DEFLATE)
	return not _bits.is_empty()


static func case_de(p: Vector3) -> Vector2i:
	return Vector2i(floori(p.x), floori(p.z))


static func centre(c: Vector2i) -> Vector3:
	return Relief.au_sol(Vector3(c.x + 0.5, 0.0, c.y + 0.5))


## Le plan ne connaît que le centre : au sud, on marche au jugé.
static func couvre(x: float, z: float) -> bool:
	return charger() and x >= _x0 and z >= _z0 and x < _x0 + _largeur and z < _z0 + _hauteur


## Vrai si un piéton tient debout au milieu de la case.
static func libre(c: Vector2i) -> bool:
	var x := c.x - _x0
	var z := c.y - _z0
	if x < 0 or z < 0 or x >= _largeur or z >= _hauteur or _bits.is_empty():
		return false
	var i := z * _largeur + x
	return (_bits[i >> 3] >> (i & 7)) & 1 == 1


## La case libre la plus proche de `c`, à moins de `rayon` cases ; `c` si elle l'est déjà.
static func libre_pres_de(c: Vector2i, rayon := 6) -> Variant:
	if libre(c):
		return c
	for r in range(1, rayon + 1):
		var mieux: Variant = null
		var note := INF
		for d in range(-r, r + 1):
			for v in [Vector2i(d, -r), Vector2i(d, r), Vector2i(-r, d), Vector2i(r, d)]:
				var n := float((v as Vector2i).length_squared())
				if n < note and libre(c + v):
					note = n
					mieux = c + v
		if mieux != null:
			return mieux
	return null


## Vrai si l'on va tout droit de l'un à l'autre sans quitter les cases libres. Hors du plan, on essaie.
static func ligne_libre(a: Vector2, b: Vector2) -> bool:
	if not couvre(a.x, a.y) or not couvre(b.x, b.y):
		return true
	var d := b - a
	var longueur := d.length()
	if longueur < 0.01:
		return true
	d /= longueur
	var cote := Vector2(-d.y, d.x) * 0.30
	var t := 0.0
	while t <= longueur:
		var p := a + d * t
		if not (libre(Vector2i(floori(p.x + cote.x), floori(p.y + cote.y))) and libre(Vector2i(floori(p.x - cote.x), floori(p.y - cote.y)))):
			return false
		t += 0.45
	return true


## Refait la fenêtre autour de `ou` si l'on s'est éloigné de son milieu.
func suivre(ou: Vector3, marge := 40.0) -> void:
	var c := case_de(ou)
	if Vector2(c - _milieu).length() < marge or not charger():
		return
	_milieu = c
	# Alignée sur les octets du plan, pour lire huit cases à la fois.
	var gauche := _x0 + floori((c.x - DEMI - _x0) / 8.0) * 8
	var haut := c.y - DEMI
	_grille.region = Rect2i(gauche, haut, DEMI * 2, DEMI * 2)
	_grille.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_grille.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	_grille.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	_grille.jumping_enabled = true
	_grille.update()
	for z in range(haut, haut + DEMI * 2):
		if z < _z0 or z >= _z0 + _hauteur:
			_grille.fill_solid_region(Rect2i(gauche, z, DEMI * 2, 1))
			continue
		var debut := -1   # début d'une suite de cases fermées, compté depuis le bord gauche
		for k in DEMI / 4:
			var x := gauche + k * 8
			var octet := 0
			if x >= _x0 and x < _x0 + _largeur:
				octet = _bits[((z - _z0) * _largeur + x - _x0) >> 3]
			if octet == 0:
				if debut < 0:
					debut = k * 8
				continue
			for b in 8:
				if (octet >> b) & 1 == 0:
					if debut < 0:
						debut = k * 8 + b
				elif debut >= 0:
					_grille.fill_solid_region(Rect2i(gauche + debut, z, k * 8 + b - debut, 1))
					debut = -1
		if debut >= 0:
			_grille.fill_solid_region(Rect2i(gauche + debut, z, DEMI * 2 - debut, 1))


## Chemin à pied, sous forme de points au sol, sans le point de départ. Vide s'il n'y en a pas
## (autre rive, cour fermée, trop loin). `partiel` : à défaut, s'approcher le plus possible.
func chemin(de: Vector3, vers: Vector3, partiel := false) -> PackedVector3Array:
	var res := PackedVector3Array()
	if _grille.region.size.x == 0:
		return res
	var a: Variant = libre_pres_de(case_de(de))
	var b: Variant = libre_pres_de(case_de(vers))
	if a == null or b == null or not _grille.is_in_boundsv(a) or not _grille.is_in_boundsv(b):
		return res
	var cases := _grille.get_id_path(a, b, partiel)
	if cases.is_empty():
		return res
	# Tendre la ficelle : on garde seulement les points où il faut tourner.
	var ici := Vector2(de.x, de.z) if libre(case_de(de)) else Vector2(cases[0]) + Vector2(0.5, 0.5)
	var fin := Vector2(vers.x, vers.z) if cases[cases.size() - 1] == b and libre(case_de(vers)) else Vector2(cases[cases.size() - 1]) + Vector2(0.5, 0.5)
	var i := 0
	while i < cases.size():
		if ligne_libre(ici, fin):
			break
		var pas := i
		while pas + 1 < cases.size() and ligne_libre(ici, Vector2(cases[pas + 1]) + Vector2(0.5, 0.5)):
			pas += 1
		if pas == i:
			pas = mini(i + 1, cases.size() - 1)
			if i == cases.size() - 1:
				break
		i = pas
		ici = Vector2(cases[i]) + Vector2(0.5, 0.5)
		res.append(Relief.au_sol(Vector3(ici.x, 0.0, ici.y)))
	res.append(Relief.au_sol(Vector3(fin.x, 0.0, fin.y)))
	return res


static func longueur(de: Vector3, points: PackedVector3Array) -> float:
	var total := 0.0
	for p in points:
		total += Vector2(p.x - de.x, p.z - de.z).length()
		de = p
	return total
