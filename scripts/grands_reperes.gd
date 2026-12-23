extends Node3D
## Ce qui se voit de loin et dit où l'on est : les châteaux d'eau, les antennes, les cheminées d'usine, les pylônes et
## leurs câbles, les croix de chemin. Places et hauteurs viennent de l'IGN (outils/ign/relever_reperes.py). Tout est
## posé d'un coup au départ, à part des quartiers : un château d'eau se voit bien avant la rue qui l'entoure.

const Relief := preload("res://scripts/relief.gd")
const Tas := preload("res://scripts/maillage.gd")
const FICHIER := "res://donnees/grands_reperes.json"
const BETON := 0xD9D6CB
const BETON_OMBRE := 0xCAC6BA
const GALVA := 0x9BA3AE
const SOMBRE := 0x4C525E
const FIL := Color(0.20, 0.21, 0.27)
## Les câbles pendent : la flèche d'une portée, en part de sa longueur.
const FLECHE := 0.028

## Où sont les châteaux d'eau, pour les essais et la carte : [x, z, rayon, haut].
var chateaux_eau: Array = []


func preparer(mur: Material, objet: Material, horizon: float) -> void:
	var f := FileAccess.open(FICHIER, FileAccess.READ)
	var d = JSON.parse_string(f.get_as_text()) if f else null
	if not d is Dictionary:
		return
	var corps := StaticBody3D.new()
	corps.name = "Solides"
	corps.collision_layer = 1
	corps.add_to_group("insaisissable")       # rien à saisir sur un fût lisse, et personne ne grimpe à une ligne électrique
	add_child(corps)
	for c in d.get("chateaux_eau", []):
		chateaux_eau.append([c[0], c[1], c[2], c[4]])
		_poser("ChateauEau", _chateau_eau(c), mur, c, horizon)
		_cylindre(corps, c, float(c[5]), float(c[7]), 0.0)
		_cylindre(corps, c, float(c[2]), float(c[3]) - float(c[7]), float(c[7]))
	for c in d.get("cheminees", []):
		_poser("Cheminee", _cheminee(c), mur, c, horizon)
		_cylindre(corps, c, float(c[3]) * 1.15, float(c[2]), 0.0)
	for a in d.get("antennes", []):
		_poser("Antenne", _antenne(a), objet, a, minf(horizon, 1100.0))
		if float(a[3]) == 0.0:
			_cylindre(corps, a, 0.45, minf(float(a[2]), 12.0), 0.0)
	var pylones: Array = d.get("pylones", [])
	for p in pylones:
		_poser("Pylone", _pylone(float(p[2]), float(p[3])), objet, p, minf(horizon, 1100.0))
		for q in _pieds(float(p[3])):
			_cylindre(corps, [float(p[0]) + q.x, float(p[1]) + q.y], 0.22, 4.0, 0.0)
	_cables(pylones, d.get("portees", []))
	for c in d.get("croix", []):
		_poser("Croix", _croix(float(c[2])), objet, c, 260.0)
		_cylindre(corps, c, 0.75, 1.1, 0.0)


func _poser(nom: String, t: Tas, materiau: Material, place: Array, portee: float) -> void:
	var mi := MeshInstance3D.new()
	mi.name = nom + "1"
	mi.mesh = t.maillage(true)
	mi.material_override = materiau
	mi.position = Relief.au_sol(Vector3(place[0], 0.0, place[1]))
	mi.visibility_range_end = portee
	add_child(mi, true)


func _cylindre(corps: StaticBody3D, place: Array, rayon: float, haut: float, bas: float) -> void:
	var forme := CylinderShape3D.new()
	forme.radius = rayon
	forme.height = haut
	var p := corps.create_shape_owner(corps)
	corps.shape_owner_set_transform(p, Transform3D(Basis(), Relief.au_sol(Vector3(place[0], bas + haut * 0.5, place[1]), bas + haut * 0.5)))
	corps.shape_owner_add_shape(p, forme)


## Un corps tourné autour de son axe. `profil` : des points (rayon, hauteur), de bas en haut ; `teintes` : une couleur
## par pan. Le trait d'encre suit la moyenne de deux pans voisins, pour ne pas se déchirer aux arêtes.
func _tourner(t: Tas, profil: Array[Vector2], teintes: Array[int], segs: int, cotes := 0.0) -> void:
	var dehors: Array[Vector2] = []
	for k in profil.size() - 1:
		var d := profil[k + 1] - profil[k]
		dehors.append(Vector2(d.y, -d.x).normalized())
	for k in dehors.size():
		var traits_: Array[Vector2] = [(dehors[k] + dehors[maxi(k - 1, 0)]).normalized(), (dehors[k] + dehors[mini(k + 1, dehors.size() - 1)]).normalized()]
		for i in segs:
			var teinte := Tas.couleur(teintes[k])
			teinte = teinte.darkened(cotes) if i & 1 else teinte
			var c: Array[Vector3] = []
			var n: Array[Vector3] = []
			var o: Array[Vector3] = []
			for q in [[i, 0], [i + 1, 0], [i + 1, 1], [i, 1]]:
				var a := TAU * float(q[0]) / segs
				var vers := Vector3(cos(a), 0.0, sin(a))
				var p := profil[k + int(q[1])]
				c.append(vers * p.x + Vector3.UP * p.y)
				n.append(vers * dehors[k].x + Vector3.UP * dehors[k].y)
				o.append(vers * traits_[q[1]].x + Vector3.UP * traits_[q[1]].y)
			for tri in [[0, 1, 2], [0, 2, 3]]:
				for s in tri:
					t.point(c[s], n[s], teinte, o[s], Vector2.ZERO, Vector2.ZERO)


## [x, z, rayon de la cuve, haut du bord, haut du toit, rayon du pied, bas de l'évasement, bas de la cuve].
func _chateau_eau(c: Array) -> Tas:
	var t := _mur(c)
	var r := float(c[2])
	var bord := float(c[3])
	var toit := maxf(float(c[4]), bord + 0.5)
	var pied := float(c[5])
	var bas := float(c[6])
	var cuve := float(c[7])
	var segs := 36 if r > 9.0 else 28
	# Le pied, sa corolle, puis la cuve : un bandeau en bas, un autre en haut sous la corniche.
	_tourner(t, [Vector2(pied + 0.25, -2.0), Vector2(pied + 0.25, 0.7), Vector2(pied, 0.8), Vector2(pied, bas)],
			[BETON_OMBRE, BETON_OMBRE, BETON], segs, 0.045)
	var courbe: Array[Vector2] = []
	for k in 5:
		var s := k / 4.0
		courbe.append(Vector2(lerpf(pied, r, s * s * 0.45 + s * 0.55), lerpf(bas, cuve, s)))
	_tourner(t, courbe, [BETON, BETON, BETON, BETON], segs, 0.045)
	_tourner(t, [Vector2(r, cuve), Vector2(r + 0.12, cuve + 0.1), Vector2(r + 0.12, cuve + 0.6), Vector2(r, cuve + 0.7), Vector2(r, bord - 0.7),
			Vector2(r + 0.22, bord - 0.55), Vector2(r + 0.22, bord), Vector2(r - 0.25, bord), Vector2(r - 0.3, bord - 0.25)],
			[BETON_OMBRE, BETON_OMBRE, BETON_OMBRE, BETON, BETON_OMBRE, BETON_OMBRE, BETON_OMBRE, BETON_OMBRE], segs)
	# Le toit, presque plat, et le lanterneau par où l'on descend voir l'eau.
	var lanterne := clampf(r * 0.2, 0.9, 1.8)
	_tourner(t, [Vector2(r - 0.3, bord - 0.25), Vector2(lanterne, toit - 0.1), Vector2(lanterne, toit + 1.5), Vector2(lanterne + 0.25, toit + 1.55),
			Vector2(lanterne + 0.25, toit + 1.8), Vector2(0.0, toit + 2.3)], [0xC9CCC8, BETON, BETON_OMBRE, BETON_OMBRE, 0xB9BDBE], segs)
	# La porte et ses deux marches, et des meurtrières qui suivent l'escalier.
	for k in 7:
		var h := 0.0 if k == 0 else 2.6 + 3.6 * k
		if k > 0 and h > bas - 1.5:
			break
		var a := 0.6 + 0.9 * k
		var vers := Vector3(cos(a), 0.0, sin(a))
		var taille := Vector3(0.14, 2.3, 1.25) if k == 0 else Vector3(0.14, 1.1, 0.42)
		t.boite(vers * (pied + (0.26 if k == 0 else 0.02)) + Vector3.UP * (h + taille.y * 0.5 + 0.35), taille, Tas.couleur(0x4E6E63 if k == 0 else SOMBRE), -a)
		if k == 0:
			t.boite(vers * (pied + 0.75) + Vector3.UP * 0.05, Vector3(1.0, 0.6, 1.9), Tas.couleur(BETON_OMBRE), -a)
	return t


## [x, z, hauteur, rayon] : une cheminée d'usine, un peu plus large du pied, cerclée, la bouche noircie.
func _cheminee(c: Array) -> Tas:
	var t := _mur(c)
	var h := float(c[2])
	var r := float(c[3])
	var profil: Array[Vector2] = [Vector2(r * 1.5, -2.0), Vector2(r * 1.5, 1.4), Vector2(r * 1.15, 1.7)]
	var teintes: Array[int] = [BETON_OMBRE, BETON_OMBRE]
	var etages := maxi(int(h / 6.0), 2)
	for k in range(1, etages + 1):
		var y := lerpf(1.7, h - 0.8, float(k) / etages)
		var x := r * lerpf(1.15, 1.0, float(k) / etages)
		profil.append_array([Vector2(x, y - 0.3), Vector2(x + 0.1, y - 0.25), Vector2(x + 0.1, y), Vector2(x, y + 0.05)])
		teintes.append_array([0xC8CDD4, GALVA, GALVA, GALVA])
	profil.append_array([Vector2(r, h), Vector2(r * 0.8, h), Vector2(r * 0.78, h - 0.8), Vector2(0.0, h - 0.8)])
	teintes.append_array([SOMBRE, SOMBRE, 0x2B2D36, 0x2B2D36])
	_tourner(t, profil, teintes, 14)
	# L'échelle à crinoline, et une plate-forme de visite aux deux tiers.
	for k in int((h - 3.0) / 1.5):
		t.boite(Vector3(r * 1.15 + 0.28, 2.6 + k * 1.5, 0.0), Vector3(0.05, 1.4, 0.42), Tas.couleur(SOMBRE))
	t.boule(Vector3(0.0, h * 0.66, 0.0), Vector3(r + 0.75, 0.12, r + 0.75), Tas.couleur(SOMBRE), 14, 1, true)
	return t


## Un tas pour la matière des murs, qui veut savoir où est le sol (toon.gdshader, `avec_niveau`).
func _mur(place: Array) -> Tas:
	var t := Tas.new()
	t.pentes = true
	t.niveau = snappedf(Relief.hauteur(place[0], place[1]), 1.0 / 32.0)
	return t


## [x, z, haut du mât, le toit qui le porte ou 0] : un mât de téléphone, ses trois panneaux, ses paraboles.
func _antenne(a: Array) -> Tas:
	var t := Tas.new()
	var haut := float(a[2])
	var bas := float(a[3])
	var gris := Tas.couleur(GALVA)
	var blanc := Tas.couleur(0xE4E7EA)
	var graine := absi(int(float(a[0]) * 7.0 + float(a[1]) * 13.0))
	if bas > 0.0:
		t.barre(Vector3(0, bas, 0), Vector3(0, haut, 0), 0.09, gris, 6)
	elif haut > 20.0 and graine % 3 != 0:
		_treillis(t, haut - 1.5, 0.85, 0.32, 0.0, gris)
		t.barre(Vector3(0, haut - 1.8, 0), Vector3(0, haut, 0), 0.05, gris, 5)
	else:
		_tourner(t, [Vector2(0.42, -1.0), Vector2(0.42, 0.5), Vector2(0.34, 0.6), Vector2(0.16, haut - 0.4), Vector2(0.0, haut - 0.3)],
				[SOMBRE, SOMBRE, GALVA, GALVA], 10)
	var tete := haut - (1.4 if bas > 0.0 else 2.6)
	for k in 3:
		var b := TAU * k / 3.0 + graine % 7
		var vers := Vector3(cos(b), 0.0, sin(b))
		var loin := 0.35 if bas > 0.0 else 0.75
		t.boite(vers * loin + Vector3.UP * tete, Vector3(0.16, 1.2 if bas > 0.0 else 2.1, 0.34), blanc, -b)
		t.barre(Vector3.UP * (tete + 0.4), vers * loin + Vector3.UP * (tete + 0.4), 0.035, gris, 4)
		t.barre(Vector3.UP * (tete - 0.4), vers * loin + Vector3.UP * (tete - 0.4), 0.035, gris, 4)
	if bas == 0.0:
		for k in 1 + graine % 2:
			var b := 1.3 + k * 2.2 + graine % 5
			t.boule(Vector3(cos(b) * 0.55, tete - 3.2 - 1.5 * k, sin(b) * 0.55), Vector3(0.34, 0.34, 0.34), blanc, 8, 5)
		# Les armoires, derrière leur grille.
		t.boite(Vector3(1.6, 0.95, 0.4), Vector3(0.8, 1.9, 1.6), Tas.couleur(0xC9CFC6))
	return t


## Une tour en treillis à quatre pieds, qui s'affine jusqu'en haut.
func _treillis(t: Tas, haut: float, large_bas: float, large_haut: float, angle: float, teinte: Color) -> void:
	var b := Basis(Vector3.UP, angle)
	var etages := maxi(int(haut / (large_bas * 2.2)), 4)
	var rangs: Array = []
	for k in etages + 1:
		# Des étages de plus en plus courts vers le haut.
		var s := 1.0 - pow(1.0 - float(k) / etages, 1.25)
		var l := lerpf(large_bas, large_haut, s)
		var coins: Array[Vector3] = []
		for q in [Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1), Vector2(1, -1)]:
			coins.append(b * Vector3(q.x * l, lerpf(-0.6, haut, s), q.y * l))
		rangs.append(coins)
	var gros := clampf(large_bas * 0.075, 0.05, 0.10)
	for k in etages:
		for i in 4:
			var j := (i + 1) % 4
			t.barre(rangs[k][i], rangs[k + 1][i], gros, teinte, 4)
			if (k + i) & 1:
				t.barre(rangs[k][i], rangs[k + 1][j], gros * 0.55, teinte, 3)
			else:
				t.barre(rangs[k][j], rangs[k + 1][i], gros * 0.55, teinte, 3)
			if k > 0:
				t.barre(rangs[k][i], rangs[k][j], gros * 0.55, teinte, 3)


const EVASE := 1.35


func _pieds(direction: float) -> Array[Vector2]:
	var res: Array[Vector2] = []
	for q in [Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1), Vector2(1, -1)]:
		res.append((q * EVASE).rotated(direction))
	return res


## Où s'accrochent les câbles d'un pylône : [écart de l'axe, hauteur en part de la sienne]. Le dernier est le câble de garde.
const ACCROCHES := [[-2.7, 0.70], [2.9, 0.78], [-2.5, 0.87], [0.0, 1.0]]


func _pylone(h: float, direction: float) -> Tas:
	var t := Tas.new()
	var gris := Tas.couleur(GALVA)
	_treillis(t, h, EVASE, 0.16, -direction, gris)
	var travers := Vector3(-sin(direction), 0.0, cos(direction))
	for a in ACCROCHES:
		if a[0] == 0.0:
			continue
		var y := float(a[1]) * h
		var bout := travers * float(a[0]) + Vector3.UP * y
		var cote := signf(a[0]) * 0.35
		t.barre(travers * cote + Vector3.UP * (y + 0.75), bout, 0.05, gris, 4)
		t.barre(travers * cote + Vector3.UP * (y - 0.1), bout, 0.05, gris, 4)
		# La chaîne d'isolateurs, en verre.
		t.barre(bout, bout - Vector3.UP * 1.1, 0.075, Tas.couleur(0x7FA79B), 5)
	return t


## Les câbles de toutes les lignes, en traits d'un pixel : plus fins, ils clignoteraient.
func _cables(pylones: Array, portees: Array) -> void:
	var pts := PackedVector3Array()
	for paire in portees:
		var a: Array = pylones[int(paire[0])]
		var b: Array = pylones[int(paire[1])]
		var pa := Relief.au_sol(Vector3(a[0], 0.0, a[1]))
		var pb := Relief.au_sol(Vector3(b[0], 0.0, b[1]))
		var ligne := Vector2(pb.x - pa.x, pb.z - pa.z)
		var travers := Vector3(-ligne.y, 0.0, ligne.x).normalized()
		for k in ACCROCHES.size():
			var garde: bool = ACCROCHES[k][0] == 0.0
			var bouts: Array[Vector3] = []
			for p in [[pa, a], [pb, b]]:
				# Un pylône a deux côtés : le câble prend celui qui est du sien.
				var sien := Vector3(-sin(float(p[1][3])), 0.0, cos(float(p[1][3])))
				sien = sien if sien.dot(travers) >= 0.0 else -sien
				bouts.append((p[0] as Vector3) + sien * float(ACCROCHES[k][0]) + Vector3.UP * (float(ACCROCHES[k][1]) * float(p[1][2]) - (0.0 if garde else 1.1)))
			var fleche := bouts[0].distance_to(bouts[1]) * FLECHE * (0.6 if garde else 1.0)
			var avant := bouts[0]
			for i in range(1, 13):
				var s := i / 12.0
				var ici := bouts[0].lerp(bouts[1], s) + Vector3.DOWN * fleche * 4.0 * s * (1.0 - s)
				pts.append(avant)
				pts.append(ici)
				avant = ici
	if pts.is_empty():
		return
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = pts
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, arrays)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = FIL
	# De loin, le câble pâlit avant de devenir un trait dur sur le ciel.
	mat.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA
	mat.distance_fade_min_distance = 620.0
	mat.distance_fade_max_distance = 120.0
	var mi := MeshInstance3D.new()
	mi.name = "Cables"
	mi.mesh = m
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


## Une croix de chemin : trois marches, un fût, la croix, tournée vers la route.
func _croix(direction: float) -> Tas:
	var t := Tas.new()
	var pierre := Tas.couleur(0xD8CFBC)
	var vieille := Tas.couleur(0xC6BCA8)
	for k in 3:
		t.boite(Vector3.UP * (0.05 + 0.24 * k), Vector3(1.9 - 0.45 * k, 0.5 if k == 0 else 0.24, 1.9 - 0.45 * k), vieille if k & 1 else pierre, -direction)
	t.boite(Vector3.UP * 1.05, Vector3(0.62, 0.85, 0.62), pierre, -direction)
	t.boite(Vector3.UP * 1.52, Vector3(0.78, 0.12, 0.78), vieille, -direction)
	t.boite(Vector3.UP * 2.75, Vector3(0.17, 2.4, 0.20), pierre, -direction)
	t.boite(Vector3.UP * 3.35, Vector3(0.17, 0.20, 1.25), pierre, -direction)
	return t
