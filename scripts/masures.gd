extends "res://scripts/seuils.gd"
## Les maisons abandonnées d'Angers. Elles se reconnaissent de loin à leurs planches clouées, de près à la couronne tracée
## à la craie sur leur porte. Le mur abîmé et ses carreaux cassés sont peints par masure.gdshader ; les planches, la porte,
## les volets et ce qui reste des vitrines sont ici, en relief. Une fois le squat ouvert (squats.gd), les planches quittent
## la porte ; à mesure qu'il devient confortable, les fenêtres se rallument une à une.
##
## Les maisons sont dans donnees/squats.json, fabriqué par outils/squats/squats.py.

const FICHIER := "res://donnees/squats.json"
const SHADER := preload("res://shaders/masure.gdshader")
const TRAVEE := 2.9              # comme dans masure.gdshaderinc, ainsi que l'appui et la demi-largeur des fenêtres
const APPUI := 0.92
const DEMI := 0.51
const COTE_NU := 3               # le côté que le constructeur donne au mur de la porte
const CRAIE := Color(0.97, 0.96, 0.92)
const PLANCHES := [Color(0.80, 0.61, 0.40), Color(0.70, 0.55, 0.41), Color(0.62, 0.55, 0.47), Color(0.86, 0.69, 0.47), Color(0.44, 0.60, 0.59), Color(0.71, 0.42, 0.33)]
const PORTES_PEINTES := [Color(0.27, 0.42, 0.40), Color(0.47, 0.25, 0.23), Color(0.30, 0.36, 0.50), Color(0.44, 0.36, 0.24), Color(0.50, 0.44, 0.52)]
const HAUT_PORTE := 2.12
const DEMI_PORTE := 0.52
## Les trois planches qui barrent la porte, dans l'ordre où on les arrache : [x, y, x, y, largeur, couleur], depuis le milieu
## du seuil. Chacune est un objet à part (« Planche0 » à « Planche2 »).
const BARRES := [[-0.69, 1.08, 0.72, 0.98, 0.16, 1], [-0.71, 1.98, 0.68, 1.84, 0.17, 3], [-0.72, 0.56, 0.70, 0.74, 0.17, 0]]

static var _donnees := {}
static var _coins := {}          # le premier coin de chaque volume -> sa maison
static var matieres := {}

var _alea := RandomNumberGenerator.new()
var _seuil := Vector3.ZERO       # le milieu du pied de la porte
var _face := Basis()             # et le sens de son mur (les autres murs passent après lui)


static func donnees() -> Dictionary:
	if _donnees.is_empty():
		_donnees = JSON.parse_string(FileAccess.get_file_as_string(FICHIER))
		for id in _donnees["masures"]:
			var c: Array = _donnees["masures"][id]["contour"]
			_coins[_cle(c)] = id
	return _donnees


static func fiches() -> Dictionary:
	return donnees()["masures"]


static func _cle(contour: Array) -> Vector2i:
	return Vector2i(roundi(float(contour[0]) * 100.0), roundi(float(contour[1]) * 100.0))


## La maison abandonnée dont le volume commence à ce coin, ou rien (constructeur_ville.gd, qui peut tourner dans un fil à part).
static func de(contour: Array) -> String:
	return _coins.get(_cle(contour), "")


## Ce point est-il dans les murs de la maison ? Son toit prend alors la même matière qu'elle.
static func couvre(id: String, ou: Vector2) -> bool:
	var c: Array = fiches()[id]["contour"]
	var contour := PackedVector2Array()
	for k in range(0, c.size(), 2):
		contour.append(Vector2(c[k], c[k + 1]))
	return Geometry2D.is_point_in_polygon(ou, contour)


## Une matière par maison, faite dans le fil principal avant de bâtir la ville.
static func preparer(modele: ShaderMaterial) -> void:
	for id in fiches():
		var m := ShaderMaterial.new()
		m.shader = SHADER
		m.next_pass = modele.next_pass
		for cle in ["avec_niveau", "distance_details", "volets", "balcons", "matiere", "profondeur"]:
			m.set_shader_parameter(cle, modele.get_shader_parameter(cle))
		var nus := 0
		var rez: Array = fiches()[id]["rez"]
		for k in rez.size():
			if rez[k] != "fenetre":
				nus |= 1 << k
		m.set_shader_parameter("nus", nus)
		matieres[id] = m


## Les murs de la maison, comme le constructeur les pose : [coin a, coin b, dehors, longueur, côté].
static func murs(id: String) -> Array:
	var f: Dictionary = fiches()[id]
	var c: Array = f["contour"]
	var nb := c.size() / 2
	var res := []
	for k in nb:
		var a := Vector2(c[2 * k], c[2 * k + 1])
		var b := Vector2(c[(2 * k + 2) % c.size()], c[(2 * k + 3) % c.size()])
		var d := (b - a).normalized()
		res.append([a, b, Vector2(d.y, -d.x), a.distance_to(b), COTE_NU if k == int(f["mur"]) else int(f["cotes"][k])])
	return res


static func hauteur_d_etage(id: String) -> float:
	var f: Dictionary = fiches()[id]
	return load("res://scripts/constructeur_ville.gd").hauteur_etage(int(f["famille"]), int(f["epoque"]), int(f["graine"]), float(f["haut"]), false)


## Les fenêtres d'un mur, de gauche à droite vu de la rue : [travée, étage, milieu, appui, linteau]. La même règle que
## `percee` dans masure.gdshaderinc.
static func fenetres(id: String, mur: Array) -> Array:
	var f: Dictionary = fiches()[id]
	var res := []
	var long: float = mur[3]
	if int(mur[4]) == 1 or long <= 2.4:
		return res
	var entree := int(mur[4]) == COTE_NU
	var h := hauteur_d_etage(id)
	var travees := maxi(floori(long / TRAVEE + 0.5), 1)
	var pose := float(f["pose"])
	var dehors: Vector2 = mur[2]
	var sols := []
	for bout: Vector2 in [mur[0], mur[1]]:
		sols.append(Relief.hauteur(bout.x + dehors.x * 0.3, bout.y + dehors.y * 0.3) - pose)
	var haut_f := minf(h - 0.50, 2.32)
	for etage in 6:
		for k in travees:
			if entree and etage == 0 and f["rez"][k] != "fenetre":
				continue
			var trottoir := lerpf(sols[1], sols[0], (k + 0.5) / travees)
			if etage * h + APPUI > trottoir + 0.45 and etage * h + haut_f < float(f["haut"]) - 0.30:
				res.append([k, etage, (k + 0.5) * long / travees, etage * h + APPUI, etage * h + haut_f])
	return res


## Le pied de la porte, au sol, et le côté de la rue.
static func porte(id: String) -> Array:
	var f: Dictionary = fiches()[id]
	var n2 := Vector3(f["nx"], 0, f["nz"])
	return [Relief.au_sol(Vector3(f["x"], 0, f["z"]) + n2 * 0.7), n2]


## Tout le relief de la maison, à poser dans la ville. `ouvert` : le squat est au roi ; `reveil` : combien de fenêtres
## revivent ; `niveau` : son confort, de 0 à 5 ; `arrachees` : les planches de la porte déjà parties. Peut se faire dans un
## fil à part, une fois la matière prête.
static func monter(id: String, ouvert := false, reveil := 0, niveau := 0, arrachees := 0) -> Node3D:
	preparer_la_matiere()
	var racine := Node3D.new()
	racine.name = "Masure_" + id
	var m := new()
	m.t = Tas.new()
	m.fin = Tas.new()
	m._habiller(id, ouvert, reveil, niveau)
	m._rendre(racine, "Planches", _matiere, 90.0)
	if not ouvert:
		for i in range(arrachees, BARRES.size()):
			racine.add_child(m._barre(i))
	for corps in racine.find_children("*", "StaticBody3D", true, false):
		corps.add_to_group("insaisissable")
	return racine


## L'ordre dans lequel les fenêtres du mur d'entrée se rallument : d'abord à l'étage, près de la porte.
static func ordre_du_reveil(id: String) -> Array:
	var f: Dictionary = fiches()[id]
	var liste := fenetres(id, murs(id)[int(f["mur"])])
	liste.sort_custom(func(a: Array, b: Array) -> bool:
		var pa := absi(a[0] - int(f["porte"])) * 3 + absi(a[1] - 1) * 2
		var pb := absi(b[0] - int(f["porte"])) * 3 + absi(b[1] - 1) * 2
		return pa < pb or (pa == pb and a[0] < b[0]))
	return liste


## Dit au mur combien de fenêtres revivent, et s'il est tenu.
static func reveiller(id: String, combien: int, entretien: float) -> void:
	if not matieres.has(id):
		return
	var masque := 0
	var ordre := ordre_du_reveil(id)
	for i in mini(combien, ordre.size()):
		masque |= 1 << (int(ordre[i][0]) + 6 * int(ordre[i][1]))
	(matieres[id] as ShaderMaterial).set_shader_parameter("eveil", masque)
	(matieres[id] as ShaderMaterial).set_shader_parameter("entretien", entretien)


# --- Le mur ----------------------------------------------------------------------------------------------------------

func _habiller(id: String, ouvert: bool, reveil: int, niveau: int) -> void:
	var f: Dictionary = fiches()[id]
	_alea.seed = int(f["graine"]) + 17
	var pose := float(f["pose"])
	var vivantes := {}
	var ordre := ordre_du_reveil(id)
	for i in mini(reveil, ordre.size()):
		vivantes[Vector2i(ordre[i][0], ordre[i][1])] = true
	var tous := murs(id)
	for no in tous.size():
		var mur: Array = tous[no]
		if int(mur[4]) == 1 or float(mur[3]) <= 2.4:
			continue
		var b: Vector2 = mur[1]
		repere(Vector3(b.x, pose, b.y), mur[2])
		var entree := no == int(f["mur"])
		for v in fenetres(id, mur):
			var k := (int(f["graine"]) * 7 + int(v[0]) * 5 + int(v[1]) * 11 + no * 3) % 6
			if entree and vivantes.has(Vector2i(v[0], v[1])):
				_fenetre_vecue(v[2], v[3], v[4], k)
			else:
				_condamner(v[2], v[3], v[4], k)
		_herbes_folles(float(mur[3]), 1.0 if not ouvert or not entree else 0.4)
		if entree:
			_rez_de_chaussee(f, mur, ouvert, niveau)


## Une planche clouée par ses deux bouts, avec une veine du bois.
func _planche(x0: float, y0: float, x1: float, y1: float, z: float, large := 0.15, col := Color.TRANSPARENT, clous := true) -> void:
	if col.a == 0.0:
		col = PLANCHES[_alea.randi() % PLANCHES.size()]
	col = ton(col.lightened(_alea.randf_range(-0.04, 0.06)))
	poutre(t, x0, y0, x1, y1, large, z, z + 0.035, col)
	var d := Vector2(x1 - x0, y1 - y0)
	var c := Vector2(-d.y, d.x).normalized() * large * _alea.randf_range(-0.28, 0.28)
	var a := Vector2(x0, y0) + d * 0.04 + c
	var b := Vector2(x0, y0) + d * _alea.randf_range(0.55, 0.92) + c * 0.6
	poutre(fin, a.x, a.y, b.x, b.y, 0.012, z + 0.034, z + 0.038, col.darkened(0.30))
	if clous:
		for bout: float in [0.05, 0.95]:
			var q := Vector2(x0, y0) + d * bout
			for e: float in [-0.25, 0.25]:
				var o2 := Vector2(-d.y, d.x).normalized() * large * e
				_clou(q.x + o2.x, q.y + o2.y, z + 0.039)


## La tête d'un clou.
func _clou(x: float, y: float, z: float, cote := 0.011) -> void:
	plaque(fin, x - cote, x + cote, y - cote, y + cote, z, FER)


## La planche `i` de la porte, seule, son milieu à l'origine.
func _barre(i: int) -> Node3D:
	var b: Array = BARRES[i]
	var milieu := Vector2(b[0] + b[2], b[1] + b[3]) * 0.5
	var m := new()
	m.t = Tas.new()
	m.fin = Tas.new()
	m._alea.seed = i + 5
	m.repere(Vector3.ZERO, Vector2(0, 1))
	m._planche(b[0] - milieu.x, b[1] - milieu.y, b[2] - milieu.x, b[3] - milieu.y, -0.018, b[4], PLANCHES[b[5]])
	m._dos_de_planche(Vector2(b[0], b[1]) - milieu, Vector2(b[2], b[3]) - milieu, b[4], -0.018, 0.017, ton((PLANCHES[b[5]] as Color).darkened(0.12)))
	var racine := Node3D.new()
	racine.name = "Planche%d" % i
	m._rendre(racine, "Bois", _matiere, 60.0)
	racine.transform = Transform3D(_face, _seuil + _face * Vector3(milieu.x, milieu.y, 0.133))
	return racine


## Le dos et les deux bouts d'une planche : on ne les voit qu'une fois qu'elle est arrachée.
func _dos_de_planche(de: Vector2, vers: Vector2, large: float, z0: float, z1: float, col: Color) -> void:
	var c := (vers - de).normalized().orthogonal() * large * 0.5
	var q := [de - c, vers - c, vers + c, de + c]
	var dos := q.map(func(v: Vector2) -> Vector3: return p(v.x, v.y, z0))
	var face := q.map(func(v: Vector2) -> Vector3: return p(v.x, v.y, z1))
	_pan(dos[3], dos[2], dos[1], dos[0], -n, col)
	for k: int in [1, 3]:
		var l := (k + 1) % 4
		_pan(face[k], face[l], dos[l], dos[k], (r * (vers - de).x + Vector3.UP * (vers - de).y).normalized() * (1.0 if k == 1 else -1.0), col.lightened(0.10))


## Un panneau à quatre coins, tourné du côté de `normale` quel que soit l'ordre des coins.
func _pan(a: Vector3, b: Vector3, c: Vector3, d: Vector3, normale: Vector3, col: Color) -> void:
	if (c - a).cross(b - a).dot(normale) < 0.0:
		var x := b
		b = d
		d = x
	t.triangle(a, b, c, normale, col, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
	t.triangle(a, c, d, normale, col, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)


## Des planches en travers d'une fenêtre, jamais tout à fait de la même façon.
func _condamner(x: float, bas: float, haut: float, k: int) -> void:
	var l := DEMI + 0.17
	var h := haut - bas
	match k:
		0, 5:
			for i in 3:
				var y := bas + h * (0.20 + 0.30 * i)
				var penche := _alea.randf_range(-0.09, 0.09)
				_planche(x - l - _alea.randf_range(0.0, 0.10), y - penche, x + l + _alea.randf_range(0.0, 0.10), y + penche, 0.04)
			if k == 5:
				# Celle-ci ne tient plus que par un clou.
				_planche(x + l - 0.05, bas + h * 0.94, x + l - 0.24, bas - 0.12, 0.076, 0.14)
		1:
			_planche(x - l, bas + 0.06, x + l, haut - 0.10, 0.04)
			_planche(x - l, haut - 0.08, x + l, bas + 0.10, 0.076)
			_planche(x - l - 0.05, bas + h * 0.5, x + l + 0.06, bas + h * 0.5 + 0.05, 0.112)
		2:
			# Un panneau de contreplaqué, et quelqu'un qui passait avec un pinceau.
			var gris := ton(Color(0.74, 0.65, 0.53))
			bloc(t, x, bas - 0.06, 2.0 * DEMI + 0.22, h + 0.12, 0.03, 0.055, gris)
			for c in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
				_clou(x + c.x * (DEMI + 0.05), bas + h * 0.5 + c.y * h * 0.46, 0.059, 0.014)
			for i in 3:
				poutre(fin, x - DEMI + 0.1 + _alea.randf() * 0.2, bas + h * (0.2 + 0.3 * i), x + DEMI - 0.1 - _alea.randf() * 0.3, bas + h * (0.2 + 0.3 * i) + 0.02, 0.010, 0.054, 0.058, gris.darkened(0.22))
			_barbouillage(x, bas + h * 0.52, 0.060)
			_planche(x - l - 0.04, haut - 0.12, x + l + 0.02, haut - 0.02, 0.058)
		3:
			# Des volets clos : l'un pend à son dernier gond.
			var peint := ton(PORTES_PEINTES[_alea.randi() % PORTES_PEINTES.size()].lightened(0.12))
			_volet(x - DEMI * 0.5, bas, h, 0.0, peint)
			_volet(x + DEMI * 0.5 + 0.05, bas - 0.06, h, 0.09, peint)
			_planche(x - l, bas + h * 0.42, x + l + 0.05, bas + h * 0.52, 0.085)
		_:
			for i in 4:
				var u := x + (i - 1.5) * 0.29
				_planche(u + _alea.randf_range(-0.03, 0.03), bas - 0.14 - 0.06 * (i % 2), u + _alea.randf_range(-0.05, 0.05), haut + 0.06 + 0.07 * ((i + 1) % 2), 0.04, 0.17)
			_planche(x - l, bas + h * 0.72, x + l, bas + h * 0.66, 0.076, 0.13)


## Un volet de bois, ses lames et ses deux écharpes.
func _volet(x: float, bas: float, h: float, penche: float, col: Color) -> void:
	var d := Vector2(sin(penche), cos(penche))
	var b := Vector2(x, bas)
	var haut := b + d * h
	poutre(t, b.x, b.y, haut.x, haut.y, DEMI - 0.02, 0.03, 0.065, col)
	for i in 9:
		var m := b + d * h * (0.10 + 0.10 * i)
		var c := Vector2(d.y, -d.x) * (DEMI * 0.5 - 0.06)
		poutre(fin, m.x - c.x, m.y - c.y, m.x + c.x, m.y + c.y, 0.022, 0.064, 0.070, col.darkened(0.28))


## Un mot ou un dessin au pinceau, sur un panneau.
const GRAFFITIS := ["NON", "OUI MAIS NON", "COUCOU", "ICI RIEN", "MUR", "ÉCHO", "PLUS TARD", "TROP TARD", "FENÊTRE", "C'EST VIDE"]

func _barbouillage(x: float, y: float, z: float) -> void:
	var peinture: Color = [Color(0.18, 0.24, 0.42), Color(0.66, 0.18, 0.18), Color(0.16, 0.16, 0.20), CRAIE][_alea.randi() % 4]
	ecrit(GRAFFITIS[_alea.randi() % GRAFFITIS.size()], x, y, z, 0.86, 0.30, peinture, true).rotation.z = _alea.randf_range(-0.10, 0.10)


## Une fenêtre où l'on vit : ses volets sont ouverts, il y a des fleurs dans ce qu'on a trouvé.
func _fenetre_vecue(x: float, bas: float, haut: float, k: int) -> void:
	var peint := ton(PORTES_PEINTES[k % PORTES_PEINTES.size()].lightened(0.25))
	for c in [-1.0, 1.0]:
		_volet(x + c * (DEMI * 1.5 + 0.02), bas, haut - bas, 0.0, peint)
	var bac: Color = ton([Color(0.72, 0.42, 0.28), Color(0.45, 0.56, 0.62), Color(0.80, 0.66, 0.36)][k % 3])
	bloc(t, x, bas - 0.02, 0.82, 0.17, 0.05, 0.25, bac)
	for i in 6:
		var ici := p(x - 0.33 + 0.132 * i, bas + 0.19 + 0.03 * (i % 2), 0.15)
		fin.boule(ici, Vector3(0.085, 0.075, 0.08), ton(Color(0.30, 0.54, 0.28)), 6, 3)
		var fleur: Color = [Color(0.92, 0.32, 0.36), Color(0.98, 0.80, 0.32), Color(0.95, 0.94, 0.90), Color(0.80, 0.46, 0.78)][(k + i) % 4]
		for j in 2:
			fin.boule(ici + r * (0.045 * (j * 2 - 1)) + Vector3(0, 0.075, 0) + n * 0.03 * j, Vector3.ONE * 0.034, ton(fleur), 5, 3)


# --- Au pied du mur ------------------------------------------------------------------------------------------------------

## Ce qui pousse quand personne ne balaie : des touffes, et quelques cailloux d'enduit.
func _herbes_folles(long: float, force: float) -> void:
	var x := 0.25
	while x < long - 0.2:
		if _alea.randf() < 0.62 * force:
			_touffe(x, _alea.randf_range(0.22, 0.62) * (0.6 + 0.4 * force))
		elif _alea.randf() < 0.30 * force:
			var q := p(x, _sol(x, 0.22) + 0.02, 0.10 + 0.25 * _alea.randf())
			var cote := _alea.randf_range(0.05, 0.13)
			fin.boite(q, Vector3(cote, cote * 0.6, cote * 0.8), ton(Color(0.80, 0.76, 0.68)), _alea.randf() * PI)
		x += _alea.randf_range(0.22, 0.60)


func _touffe(x: float, haut: float, z := 0.13) -> void:
	var pied := p(x, _sol(x, z) - 0.03, z)
	var vert := ton(Color(0.42, 0.58, 0.26).lerp(Color(0.66, 0.66, 0.34), _alea.randf() * 0.7))
	var zero := Vector3.ZERO
	for i in 6 + _alea.randi() % 4:
		var vers := r * _alea.randf_range(-1.0, 1.0) + n * _alea.randf_range(-0.10, 0.75)
		var h := haut * _alea.randf_range(0.55, 1.0)
		var base := pied + r * _alea.randf_range(-0.09, 0.09)
		var large := (r * 0.9 + n * _alea.randf_range(-0.6, 0.6)).normalized() * 0.018
		var milieu := base + vers * h * 0.22 + Vector3(0, h * 0.62, 0)
		var bout := base + vers * h * 0.60 + Vector3(0, h, 0)
		var col := vert.lightened(_alea.randf_range(-0.08, 0.12))
		for face in [n, -n]:
			fin.triangle(base - large, base + large, milieu + large * 0.7, face, col, zero, zero, zero)
			fin.triangle(base - large, milieu + large * 0.7, milieu - large * 0.7, face, col, zero, zero, zero)
			fin.triangle(milieu - large * 0.7, milieu + large * 0.7, bout, face, col.lightened(0.10), zero, zero, zero)


# --- Le rez-de-chaussée ----------------------------------------------------------------------------------------------------

func _rez_de_chaussee(f: Dictionary, mur: Array, ouvert: bool, niveau: int) -> void:
	var travees: int = (f["rez"] as Array).size()
	var cellule: float = float(mur[3]) / travees
	var origine := o
	for k in travees:
		var x := cellule * (k + 0.5)
		match f["rez"][k]:
			"porte":
				_porte(f, x, ouvert, niveau)
			"vitrine":
				_vitrine(f, x, cellule - 0.36, ouvert, k)
			"garage":
				_garage(f, x, cellule - 0.30)
		o = origine
	_mot(f, mur, cellule, ouvert)


## La porte : son cadre, son vieux vantail, la couronne à la craie, et trois planches tant que personne ne les a arrachées.
func _porte(f: Dictionary, x: float, ouvert: bool, niveau: int) -> void:
	var sol := _sol(x, 0.55)
	var graine := int(f["graine"])
	var pierre := ton(Color(0.80, 0.75, 0.66))
	var bois := ton(PORTES_PEINTES[graine % PORTES_PEINTES.size()])
	for c in [-1.0, 1.0]:
		bloc(t, x + c * (DEMI_PORTE + 0.09), sol - 0.3, 0.18, HAUT_PORTE + 0.3, 0.0, 0.11, pierre)
	bloc(t, x, sol + HAUT_PORTE, 2.0 * DEMI_PORTE + 0.36, 0.20, 0.0, 0.13, pierre)
	bloc(t, x, sol - 0.32, 2.0 * DEMI_PORTE + 0.44, 0.38, 0.0, 0.42, ton(Color(0.70, 0.66, 0.58)))
	bloc(t, x, sol + 0.06, 2.0 * DEMI_PORTE, HAUT_PORTE - 0.06, 0.0, 0.035, bois)
	# Des lames verticales, une traverse, et la peinture qui s'en va.
	for i in 5:
		bloc(fin, x - DEMI_PORTE + 0.2 * (i + 0.6), sol + 0.08, 0.012, HAUT_PORTE - 0.12, 0.034, 0.038, bois.darkened(0.38))
	for y in [0.34, 1.86]:
		bloc(fin, x, sol + y, 2.0 * DEMI_PORTE - 0.06, 0.13, 0.035, 0.058, bois.darkened(0.12))
	for i in 7:
		var q := Vector2(x + _alea.randf_range(-0.42, 0.42), sol + 0.12 + _alea.randf() * 0.62)
		bloc(fin, q.x, q.y, _alea.randf_range(0.03, 0.10), _alea.randf_range(0.05, 0.17), 0.034, 0.0375, ton(Color(0.60, 0.48, 0.36)))
	fin.boule(p(x + DEMI_PORTE - 0.12, sol + 1.02, 0.075), Vector3.ONE * 0.036, ton(Color(0.50, 0.42, 0.30)), 7, 4)
	couronne(x, sol + 1.24, 0.061, 0.50)
	_seuil = p(x, sol, 0.0)
	_face = Basis(r, Vector3.UP, n)
	if ouvert:
		_porte_du_roi(f, x, sol, niveau)
	# La boîte aux lettres déborde de réclames ; l'écriteau est de l'autre côté.
	var cote := -_cote_du_mot(f)
	var bx := x + cote * (DEMI_PORTE + 0.42)
	bloc(t, bx, sol + 1.06, 0.26, 0.34, 0.0, 0.13, ton(Color(0.52, 0.56, 0.60)))
	bloc(fin, bx, sol + 1.32, 0.20, 0.025, 0.13, 0.135, FER)
	if not ouvert:
		for i in 5:
			feuille(bx - 0.07 + 0.035 * i, sol + 1.36 + 0.02 * (i % 2), 0.10, 0.17, 0.138 + 0.006 * i, -0.5 + 0.25 * i, [PAPIER, Color(0.95, 0.84, 0.60), Color(0.80, 0.88, 0.92)][i % 3])
		feuille(bx + 0.10, sol + 0.10, 0.15, 0.20, 0.30, 1.1, Color(0.95, 0.84, 0.60))


## Une couronne à la craie, cinq pointes et trois ronds, d'un seul geste et deux fois plutôt qu'une.
func couronne(x: float, y: float, z: float, large: float) -> void:
	var m := large * 0.5
	var h := large * 0.72
	var points := [Vector2(-m, 0.0), Vector2(-m * 1.08, h * 0.78), Vector2(-m * 0.52, h * 0.34), Vector2(-m * 0.30, h * 0.94), Vector2(0.0, h * 0.38),
		Vector2(m * 0.32, h * 0.97), Vector2(m * 0.54, h * 0.33), Vector2(m * 1.10, h * 0.80), Vector2(m, 0.02), Vector2(-m, 0.0)]
	for passe in 2:
		var decal := Vector2(0.006, -0.008) * passe
		for i in points.size() - 1:
			var a: Vector2 = points[i] + decal * (1.0 + 0.6 * sin(i * 2.1))
			var b: Vector2 = points[i + 1] + decal * (1.0 + 0.6 * sin(i * 2.1 + 2.1))
			poutre(fin, x + a.x, y + a.y, x + b.x, y + b.y, 0.026 - 0.010 * passe, z - 0.002, z + 0.002 * passe, CRAIE)
	poutre(fin, x - m * 0.98, y + h * 0.15, x + m * 0.98, y + h * 0.17, 0.018, z - 0.002, z, CRAIE)
	for q in [Vector2(-m * 1.08, h * 0.88), Vector2(-m * 0.30, h * 1.05), Vector2(m * 0.32, h * 1.08), Vector2(m * 1.10, h * 0.90)]:
		fin.boule(p(x + q.x, y + q.y, z), Vector3(0.026, 0.026, 0.004), CRAIE, 8, 4)


## Le squat est au roi : son nom à la craie au-dessus de la porte, les planches rangées contre le mur, et avec le confort un
## paillasson, une lanterne, une guirlande, enfin une bannière.
func _porte_du_roi(f: Dictionary, x: float, sol: float, niveau: int) -> void:
	var cote := _cote_du_mot(f)
	ardoise(String(f["nom"]), x, sol + HAUT_PORTE + 0.42)
	for i in 3:
		var bx := x + cote * (DEMI_PORTE + 0.30 + 0.11 * i)
		var pied := _sol(bx, 0.35)
		poutre(t, bx, pied, bx - cote * 0.05 * i, pied + 1.55 - 0.12 * i, 0.16, 0.12 + 0.045 * i, 0.155 + 0.045 * i, ton(PLANCHES[i]))
	if niveau >= 1:
		bloc(t, x, sol + 0.055, 0.78, 0.03, 0.44, 0.86, ton(Color(0.62, 0.36, 0.26)))
		bloc(fin, x, sol + 0.086, 0.66, 0.004, 0.50, 0.80, ton(Color(0.80, 0.62, 0.36)))
	if niveau >= 2:
		var ou := p(x - (DEMI_PORTE + 0.26), sol + 1.86, 0.24)
		fin.barre(p(x - (DEMI_PORTE + 0.26), sol + 2.12, 0.02), ou + Vector3(0, 0.17, 0), 0.014, FER, 5)
		fin.boite(ou, Vector3(0.15, 0.20, 0.15), LUEUR, angle)
		fin.boite(ou + Vector3(0, 0.13, 0), Vector3(0.20, 0.05, 0.20), FER, angle)
		fin.boite(ou - Vector3(0, 0.12, 0), Vector3(0.18, 0.03, 0.18), FER, angle)
	if niveau >= 3:
		_guirlande(x - 1.5, x + 1.5, sol + HAUT_PORTE + 0.86)
	if niveau >= 5:
		banniere(x - DEMI_PORTE - 0.62, sol + 3.35, 0.50, 1.25, 0.30)


## Le nom du squat, sur une planche.
func ardoise(nom: String, x: float, y: float) -> void:
	bloc(t, x, y - 0.18, 1.92, 0.40, 0.03, 0.07, ton(Color(0.30, 0.23, 0.20)))
	bloc(fin, x, y - 0.155, 1.84, 0.012, 0.07, 0.074, CRAIE)
	ecrit(nom, x, y + 0.03, 0.078, 1.70, 0.27, CRAIE, true)


func _guirlande(x0: float, x1: float, y: float) -> void:
	var couleurs := [Color(1.0, 0.62, 0.36, 0.60), Color(1.0, 0.86, 0.46, 0.60), Color(0.62, 0.86, 1.0, 0.60), Color(1.0, 0.66, 0.78, 0.60)]
	var avant := p(x0, y, 0.10)
	for i in range(1, 13):
		var u := i / 12.0
		var ici := p(lerpf(x0, x1, u), y - 0.34 * (1.0 - pow(2.0 * u - 1.0, 2.0)), 0.13)
		fin.barre(avant, ici, 0.007, FER, 4)
		fin.boule(ici - Vector3(0, 0.05, 0), Vector3(0.034, 0.045, 0.034), couleurs[i % 4], 6, 4)
		avant = ici


## Ce qui reste d'une vitrine : la boiserie délavée, une palissade à la place du verre, des lettres en moins.
func _vitrine(f: Dictionary, x: float, large: float, ouvert: bool, k: int) -> void:
	var sol := _sol(x, 0.4)
	var teinte: Color = [Color(0.36, 0.46, 0.50), Color(0.52, 0.34, 0.36), Color(0.40, 0.46, 0.34), Color(0.46, 0.38, 0.54)][int(f["graine"]) % 4]
	var bois := ton(teinte)
	var haut := 2.36
	var a := x - large * 0.5
	var b := x + large * 0.5
	for c in [a + 0.09, b - 0.09]:
		bloc(t, c, sol - 0.3, 0.18, haut + 0.3, 0.0, 0.17, bois)
	bloc(t, x, sol - 0.3, large, 0.72, 0.0, 0.15, bois)
	bloc(fin, x, sol + 0.10, large - 0.5, 0.24, 0.15, 0.165, bois.darkened(0.22))
	bloc(t, x, sol + haut, large + 0.10, 0.46, 0.0, 0.22, bois)
	bloc(t, x, sol + haut + 0.46, large + 0.24, 0.08, 0.0, 0.32, bois.lightened(0.10))
	var noir := ton(Color(0.10, 0.11, 0.17))
	plaque(t, a + 0.18, b - 0.18, sol + 0.42, sol + haut, 0.02, noir)
	if f.has("enseigne") and (k == 0 or f["rez"][0] != "vitrine"):
		# Les lettres parties ont laissé leur ombre.
		var lettres := ecrit(String(f["enseigne"]), x, sol + haut + 0.23, 0.225, large - 0.5, 0.30, ton(Color(0.90, 0.84, 0.66)))
		lettres.rotation.z = -0.012
	var dedans := large - 0.40
	var nb := int(dedans / 0.235)
	for i in nb:
		# Une fois ouvert, on a retiré trois planches pour y voir clair.
		if ouvert and i > 1 and i < 5:
			continue
		var u := a + 0.20 + dedans * (i + 0.5) / nb
		_planche(u, sol + 0.36 - 0.03 * (i % 3), u + _alea.randf_range(-0.03, 0.03), sol + haut - 0.03 - 0.16 * _alea.randf(), 0.06, 0.20)
	_planche(a + 0.10, sol + 1.72, b - 0.10, sol + 1.60, 0.098, 0.15)
	if not ouvert:
		_planche(a + 0.10, sol + 0.86, b - 0.10, sol + 0.96, 0.098, 0.15)


## Un garage : deux grands vantaux rouillés, une chaîne, et la barre qu'on a mise en travers.
func _garage(f: Dictionary, x: float, large: float) -> void:
	var sol := _sol(x, 0.4)
	var tole := ton(Color(0.42, 0.50, 0.52))
	var rouille := ton(Color(0.62, 0.36, 0.24))
	var haut := 2.40
	bloc(t, x, sol - 0.3, large, 0.32, 0.0, 0.10, ton(Color(0.62, 0.60, 0.56)))
	for c in [-1.0, 1.0]:
		bloc(t, x + c * large * 0.25, sol + 0.03, large * 0.5 - 0.04, haut, 0.0, 0.07, tole)
		for i in 7:
			bloc(fin, x + c * large * 0.25 + (i - 3) * (large * 0.5 - 0.12) / 7.0, sol + 0.12, 0.020, haut - 0.2, 0.07, 0.082, tole.darkened(0.24))
		for i in 6:
			bloc(fin, x + c * large * 0.25 + _alea.randf_range(-0.5, 0.5), sol + 0.04 + _alea.randf() * 0.3, _alea.randf_range(0.06, 0.24), _alea.randf_range(0.06, 0.22), 0.068, 0.0735, rouille)
		bloc(fin, x + c * 0.14, sol + 1.0, 0.04, 0.30, 0.07, 0.13, FER)
	bloc(t, x, sol + haut + 0.02, large + 0.14, 0.44, 0.0, 0.16, ton(Color(0.76, 0.66, 0.44)))
	if f.has("enseigne"):
		ecrit(String(f["enseigne"]), x, sol + haut + 0.24, 0.166, large - 0.6, 0.31, ton(Color(0.40, 0.17, 0.15))).rotation.z = 0.02
	_planche(x - large * 0.5 - 0.08, sol + 0.62, x + large * 0.5 + 0.08, sol + 0.78, 0.13, 0.18)
	_planche(x - large * 0.5 - 0.06, sol + 1.76, x + large * 0.5 + 0.08, sol + 1.62, 0.13, 0.18)
	# Deux pneus oubliés contre la porte.
	for i in 2:
		var ici := p(x - large * 0.5 + 0.42 + 0.34 * i, sol + 0.32, 0.22 + 0.17 * i)
		tour(t, ici - n * 0.09, n, [Vector2(0.0, 0.17), Vector2(0.0, 0.29), Vector2(0.03, 0.32), Vector2(0.15, 0.32), Vector2(0.18, 0.29), Vector2(0.18, 0.17), Vector2(0.0, 0.17)], ton(Color(0.17, 0.17, 0.20)), 14)


## De quel côté de la porte est l'écriteau : là où il reste du mur.
static func _cote_du_mot(f: Dictionary) -> float:
	return 1.0 if int(f["porte"]) * 2 < (f["rez"] as Array).size() - 1 else -1.0


## L'écriteau que quelqu'un a laissé, et ce qu'un autre a ajouté dessous.
func _mot(f: Dictionary, mur: Array, cellule: float, ouvert: bool) -> void:
	if not f.has("mot"):
		return
	# À côté de la porte s'il reste du mur ; sinon, sur la palissade ou le vantail voisin.
	var voisin := int(f["porte"]) + int(_cote_du_mot(f))
	var bois := String((f["rez"] as Array)[voisin]) != "fenetre"
	var x := cellule * (voisin + 0.5) if bois else clampf(cellule * (int(f["porte"]) + 0.5 + 0.5 * _cote_du_mot(f)), 0.62, float(mur[3]) - 0.62)
	var y := _sol(x, 0.5) + (1.33 if bois else 1.97 if ouvert else 1.92)
	var z := 0.135 if bois else 0.02
	bloc(t, x, y - 0.31, 0.98, 0.62, z, z + 0.03, ton(Color(0.93, 0.90, 0.80)))
	ecrit(f["mot"][0], x, y + 0.15, z + 0.036, 0.86, 0.17, ton(Color(0.62, 0.16, 0.16)))
	ecrit(f["mot"][1], x, y - 0.03, z + 0.036, 0.86, 0.115, ENCRE)
	if String(f["ajout"]) != "":
		ecrit(f["ajout"], x + 0.02, y - 0.20, z + 0.036, 0.80, 0.105, Color(0.24, 0.32, 0.60), true).rotation.z = 0.045
	for c in [Vector2(-0.44, 0.26), Vector2(0.44, 0.26), Vector2(-0.44, -0.26)]:
		_clou(x + c.x, y + c.y, z + 0.034)
