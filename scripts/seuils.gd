extends "res://scripts/devantures.gd"
## Les portes des amis du roi. On reconnaît chacun à ce qu'il a laissé devant chez lui : une cloche et du raisin, une
## ficelle qui monte jusqu'au toit, un trait de craie qui coupe la rue en deux… Ce qui change une fois la soirée passée
## est rangé à part, dans le groupe « apres_soiree » (logis.gd). Le bateau d'Hector est dans bateau_hector.gd.

const MAIN: Font = preload("res://polices/main.ttf")
const TITRES: Font = preload("res://polices/titres.ttf")
const PAPIER := Color(0.97, 0.95, 0.88)
const ENCRE := Color(0.17, 0.15, 0.27)
const FER := Color(0.10, 0.10, 0.13)
const VERT := Color(0.33, 0.55, 0.27)


## Dresse la porte `d` (logis.gd, PORTES) au pied `base` de son mur ; `dehors` regarde la rue.
static func dresser(racine: Node3D, d: Dictionary, base: Vector3, dehors: Vector2) -> void:
	preparer_la_matiere()
	var maison := String(d["ami"])
	if maison == "hector":
		load("res://scripts/bateau_hector.gd").poser(racine)
		return
	var m = outils(base, dehors)
	var avant = outils(base, dehors)
	var apres = outils(base, dehors)
	m.call("_" + maison, avant, apres)
	var nom := "Porte_" + String(d["id"])
	m.poser_tout(racine, nom)
	avant.poser_a_part(racine, nom + "_avant", maison, false)
	apres.poser_a_part(racine, nom + "_apres", maison, true)


static func outils(base: Vector3, dehors: Vector2) -> RefCounted:
	var m := new()
	m.t = Tas.new()
	m.fin = Tas.new()
	m.repere(base, dehors)
	return m


func poser_tout(racine: Node3D, nom: String, portee := 70.0) -> void:
	_rendre(racine, nom, _matiere, portee)
	var corps := racine.get_node_or_null(nom + "_solide")
	if corps:
		corps.add_to_group("insaisissable")


func poser_a_part(racine: Node3D, nom: String, maison: String, apres: bool) -> void:
	if t.vide() and fin.vide() and textes.is_empty():
		return
	var porteur := Node3D.new()
	porteur.name = nom
	porteur.set_meta("maison", maison)
	porteur.set_meta("apres", apres)
	porteur.add_to_group("apres_soiree")
	porteur.visible = not apres
	racine.add_child(porteur)
	poser_tout(porteur, nom)


# --- Outils ----------------------------------------------------------------------------------------------------------

## Le sol, à cet endroit du trottoir : les rues penchent.
func _sol(x: float, z: float) -> float:
	var q := p(x, 0.0, z)
	return Relief.hauteur(q.x, q.z) - o.y


## Un mot, aussi haut qu'il peut sans dépasser `place`. À la main, ou dans la police des titres.
func ecrit(texte: String, x: float, y: float, z: float, place: float, haut: float, col: Color, a_la_main := false) -> Label3D:
	var police := MAIN if a_la_main else TITRES
	var long := police.get_string_size(texte, HORIZONTAL_ALIGNMENT_LEFT, -1, 72).x / 72.0
	ecrire(texte, x, y, z, minf(haut, place / maxf(long, 0.1)), col, 40.0)
	textes[-1].outline_size = 0
	textes[-1].font = police
	return textes[-1]


## Une surface de révolution : pavillon, cloche, bobine. `profil` : des points (distance le long de l'axe, rayon).
func tour(ou: Tas, pied: Vector3, axe: Vector3, profil: Array, col: Color, segs := 14) -> void:
	var u := axe.cross(Vector3.UP if absf(axe.y) < 0.9 else Vector3.RIGHT).normalized()
	var w := axe.cross(u)
	for i in profil.size() - 1:
		var a: Vector2 = profil[i]
		var b: Vector2 = profil[i + 1]
		for k in segs:
			var r0 := u * cos(TAU * k / segs) + w * sin(TAU * k / segs)
			var r1 := u * cos(TAU * (k + 1) / segs) + w * sin(TAU * (k + 1) / segs)
			var n0 := (r0 * (b.x - a.x) - axe * (b.y - a.y)).normalized()
			var n1 := (r1 * (b.x - a.x) - axe * (b.y - a.y)).normalized()
			var a0 := [pied + axe * a.x + r0 * a.y, n0]
			var a1 := [pied + axe * a.x + r1 * a.y, n1]
			var b0 := [pied + axe * b.x + r0 * b.y, n0]
			var b1 := [pied + axe * b.x + r1 * b.y, n1]
			if a.y > 0.0001:
				ou._tri_lisse(a0, a1, b1, col)
			if b.y > 0.0001:
				ou._tri_lisse(a0, b1, b0, col)


## Une corde, un tuyau, une branche : des bouts droits d'un point à l'autre.
func fil(ou: Tas, points: Array, rayon: float, col: Color, segs := 6) -> void:
	for i in points.size() - 1:
		ou.barre(points[i], points[i + 1], rayon, col, segs)


## Un vantail plein, ses panneaux en relief, sa poignée de cuivre.
func _vantail(x0: float, x1: float, haut: float, z: float, col: Color, panneaux: Array, poignee := 0.0) -> void:
	var m := (x0 + x1) * 0.5
	var l := x1 - x0
	bloc(t, m, 0.04, l, haut - 0.04, 0.0, z, col)
	for q in panneaux:
		bloc(fin, m, q[0], l - 0.20, q[1], z, z + 0.018, col.darkened(0.24))
		bloc(fin, m, q[0] + 0.05, l - 0.30, q[1] - 0.10, z + 0.018, z + 0.036, col.lightened(0.08))
	if poignee != 0.0:
		bloc(fin, poignee, 0.94, 0.055, 0.24, z, z + 0.02, ton(OR))
		fin.boule(p(poignee, 1.06, z + 0.07), Vector3.ONE * 0.038, ton(OR), 8, 5)


func _chambranle(l: float, haut: float, epais: float, sort: float, col: Color) -> void:
	for c in [-1.0, 1.0]:
		bloc(t, c * (l + epais) * 0.5, -0.3, epais, haut + 0.3, 0.0, sort, col)
	bloc(t, 0.0, haut, l + 2.0 * epais, epais * 1.1, 0.0, sort, col)


func _marche(l: float, sort := 0.42) -> void:
	bloc(t, 0.0, -0.35, l, 0.40, 0.0, sort, ton(Color(0.80, 0.76, 0.68)))


## Une feuille de papier, plus ou moins droite.
func feuille(x: float, y: float, large: float, haut: float, z: float, penche := 0.0, col := PAPIER) -> void:
	var d := Vector2(sin(penche), cos(penche)) * haut * 0.5
	poutre(fin, x - d.x, y - d.y, x + d.x, y + d.y, large, z - 0.004, z, ton(col))


## Un pigeon posé. `cap` : vers où il regarde, dans le repère de la porte (0 : la rue).
func _pigeon(ici: Vector3, cap: float, col: Color) -> void:
	var f := (n * cos(cap) + r * sin(cap)).normalized()
	var u := Vector3.UP
	fin.barre(ici + u * 0.075 - f * 0.055, ici + u * 0.095 + f * 0.05, 0.058, col, 8)
	fin.boule(ici + u * 0.095 + f * 0.055, Vector3(0.062, 0.062, 0.062), col.lightened(0.06), 8, 5)
	fin.barre(ici + u * 0.07 - f * 0.06, ici + u * 0.05 - f * 0.19, 0.026, col.darkened(0.25), 5)
	fin.boule(ici + u * 0.185 + f * 0.075, Vector3(0.042, 0.042, 0.042), ton(Color(0.36, 0.46, 0.50)), 8, 5)
	fin.barre(ici + u * 0.18 + f * 0.11, ici + u * 0.172 + f * 0.145, 0.011, ton(Color(0.95, 0.68, 0.34)), 4)
	var cote := u.cross(f)
	for c in [-1.0, 1.0]:
		fin.boule(ici + u * 0.195 + f * 0.092 + cote * (c * 0.034), Vector3.ONE * 0.010, Color(0.08, 0.07, 0.10), 5, 3)
		fin.barre(ici + u * 0.03 + cote * (c * 0.022), ici + cote * (c * 0.022) + f * 0.02, 0.007, ton(Color(0.90, 0.45, 0.38)), 4)


func _livres(x: float, z: float, combien: int, no: int) -> float:
	var teintes := [Color(0.62, 0.20, 0.20), Color(0.20, 0.34, 0.52), Color(0.24, 0.44, 0.34), Color(0.78, 0.62, 0.30), Color(0.44, 0.28, 0.46), Color(0.55, 0.38, 0.26)]
	var y := _sol(x, z)
	for k in combien:
		var h := 0.045 + 0.05 * _hasard(no + k)
		var de := (_hasard(no + 40 + k) - 0.5) * 0.5
		var l := 0.30 + 0.08 * _hasard(no + 80 + k)
		var ici := p(x + (_hasard(no + 120 + k) - 0.5) * 0.05, y + h * 0.5, z)
		fin.boite(ici, Vector3(0.22, h, l), ton(teintes[(k * 5 + no) % 6]), angle + de)
		fin.boite(ici + n * 0.006, Vector3(0.215, h * 0.72, l - 0.03), ton(Color(0.94, 0.89, 0.76)), angle + de)
		y += h
	_mur_solide([p(x - 0.17, 0.0, z - 0.12), p(x - 0.17, 0.0, z + 0.12), p(x + 0.17, 0.0, z + 0.12), p(x + 0.17, 0.0, z - 0.12)], y)
	return y


# --- Raymonde : on entre comme dans un moulin ---------------------------------------------------------------------------

func _raymonde(_avant, _apres) -> void:
	var pierre := ton(Color(0.86, 0.79, 0.66))
	var chene := ton(Color(0.45, 0.30, 0.19))
	var sauge := ton(Color(0.42, 0.60, 0.56))
	for c in [-1.0, 1.0]:
		for k in 5:
			var l := 0.24 + 0.08 * (k % 2)
			bloc(t, c * (0.50 + l * 0.5), -0.3 + k * 0.48, l, 0.47, 0.0, 0.10 + 0.01 * (k % 2), pierre.darkened(0.05 * (k % 3)))
	bloc(t, 0.0, 2.08, 1.78, 0.27, 0.0, 0.16, chene)
	_marche(1.24, 0.36)
	# Le battant du haut reste ouvert, été comme hiver : on voit la cuisine, un jambon, de l'ail, et une tarte qui refroidit.
	var chaud := ton(Color(1.0, 0.80, 0.48))
	chaud.a = 0.68
	plaque(t, -0.50, 0.50, 0.0, 2.08, 0.012, chaud)
	fin.barre(p(-0.24, 2.08, 0.06), p(-0.24, 1.86, 0.06), 0.006, FER, 4)
	fin.boule(p(-0.24, 1.70, 0.06), Vector3(0.085, 0.165, 0.045), ton(Color(0.62, 0.30, 0.22)), 9, 6)
	for k in 6:
		fin.boule(p(0.22 + 0.028 * (k % 2), 1.98 - 0.066 * k, 0.05), Vector3(0.040, 0.036, 0.034), ton(Color(0.95, 0.91, 0.82)), 7, 4)
	bloc(fin, 0.02, 1.30, 0.86, 0.03, 0.012, 0.05, chene)
	for k in 5:
		fin.boule(p(-0.30 + 0.15 * k, 1.33, 0.04), Vector3(0.036, 0.15, 0.026), ton([Color(0.80, 0.34, 0.22), Color(0.46, 0.20, 0.42), Color(0.90, 0.66, 0.24)][k % 3]), 7, 1, true)
	bloc(t, 0.0, 0.05, 1.0, 1.02, 0.0, 0.075, sauge)
	for k in 4:
		bloc(fin, -0.30 + 0.20 * k, 0.07, 0.014, 0.98, 0.075, 0.079, sauge.darkened(0.4))
	for y in [0.16, 0.84]:
		bloc(fin, 0.0, y, 0.92, 0.10, 0.075, 0.098, sauge.darkened(0.12))
	poutre(fin, -0.42, 0.28, 0.42, 0.82, 0.09, 0.075, 0.095, sauge.darkened(0.12))
	bloc(t, 0.0, 1.07, 1.06, 0.045, 0.0, 0.25, chene.lightened(0.08))
	tour(fin, p(-0.16, 1.115, 0.13), Vector3.UP, [Vector2(0.0, 0.10), Vector2(0.045, 0.135), Vector2(0.03, 0.120), Vector2(0.045, 0.0)], ton(Color(0.80, 0.55, 0.28)), 14)
	for k in 7:
		var a := TAU * k / 7.0
		fin.boule(p(-0.16 + 0.07 * cos(a), 1.155, 0.13 + 0.07 * sin(a)), Vector3.ONE * 0.020, ton(Color(0.44, 0.18, 0.44)), 6, 4)
	tour(fin, p(0.28, 1.115, 0.13), Vector3.UP, [Vector2(0.0, 0.055), Vector2(0.09, 0.070), Vector2(0.17, 0.045), Vector2(0.20, 0.052), Vector2(0.17, 0.0)], ton(Color(0.95, 0.93, 0.86)), 12)
	bloc(t, -0.535, 1.12, 0.05, 0.94, 0.10, 0.60, sauge)
	for y in [1.22, 1.86]:
		bloc(fin, -0.507, y, 0.012, 0.09, 0.14, 0.56, sauge.darkened(0.12))
	ecrit("Treille, vigneronne", 0.0, 2.215, 0.163, 1.15, 0.17, ton(Color(1.0, 0.95, 0.82)), true)
	# La cloche, que personne n'a jamais tirée : la porte est ouverte.
	fin.barre(p(0.94, 2.00, 0.0), p(0.94, 2.00, 0.27), 0.014, FER, 5)
	fin.barre(p(0.94, 1.80, 0.0), p(0.94, 1.99, 0.20), 0.010, FER, 5)
	tour(fin, p(0.94, 1.97, 0.24), Vector3.DOWN, [Vector2(0.0, 0.02), Vector2(0.02, 0.055), Vector2(0.12, 0.070), Vector2(0.17, 0.105), Vector2(0.15, 0.08), Vector2(0.05, 0.0)], ton(OR), 14)
	var chanvre := ton(Color(0.80, 0.70, 0.50))
	fil(fin, [p(0.94, 1.86, 0.24), p(0.95, 1.50, 0.24), p(0.93, 1.16, 0.23)], 0.009, chanvre, 5)
	fin.boule(p(0.93, 1.13, 0.23), Vector3(0.030, 0.045, 0.030), chanvre, 7, 5)
	# La treille, évidemment.
	var pied := _sol(-0.98, 0.10)
	var tige := [p(-0.98, pied - 0.05, 0.12), p(-0.93, 0.7, 0.09), p(-1.00, 1.35, 0.10), p(-0.90, 2.0, 0.12), p(-0.72, 2.44, 0.15), p(-0.20, 2.52, 0.16), p(0.35, 2.47, 0.15), p(0.95, 2.55, 0.12), p(1.45, 2.46, 0.10)]
	for i in tige.size() - 1:
		fin.barre(tige[i], tige[i + 1], 0.034 - 0.0028 * i, ton(Color(0.36, 0.25, 0.17)), 6)
	for k in 40:
		var f := 2.0 + 6.0 * k / 40.0
		var i := mini(int(f), tige.size() - 2)
		var ici: Vector3 = (tige[i] as Vector3).lerp(tige[i + 1], f - i)
		ici += r * ((_hasard(k) - 0.5) * 0.26) + Vector3(0, (_hasard(k + 50) - 0.35) * 0.30, 0) + n * (0.03 + 0.07 * _hasard(k + 90))
		var g := 0.055 + 0.03 * _hasard(k + 130)
		fin.boule(ici, Vector3(g, g * 0.9, g), ton(VERT.lightened(0.12 * (k % 3))), 5, 3)
	for q in [[-0.86, 2.30], [-0.45, 2.42], [0.66, 2.40], [1.22, 2.36]]:
		_grappe(p(q[0], q[1], 0.21))
	# Un panier de raisin pour les passants, et un tonneau qui sert de table.
	var y0 := _sol(1.10, 0.34)
	var osier := ton(Color(0.72, 0.53, 0.31))
	tour(t, p(1.10, y0, 0.34), Vector3.UP, [Vector2(0.0, 0.15), Vector2(0.24, 0.215), Vector2(0.24, 0.19), Vector2(0.20, 0.0)], osier, 12)
	for k in 8:
		var a := PI * k / 8.0
		var b := PI * (k + 1) / 8.0
		fin.barre(p(1.10 - 0.20 * cos(a), y0 + 0.23 + 0.24 * sin(a), 0.34), p(1.10 - 0.20 * cos(b), y0 + 0.23 + 0.24 * sin(b), 0.34), 0.012, osier.darkened(0.15), 5)
	for k in 16:
		var a := k * 2.4
		var d := 0.15 * sqrt(_hasard(k + 7))
		fin.boule(p(1.10 + d * cos(a), y0 + 0.25 + 0.05 * _hasard(k + 20), 0.34 + d * sin(a)), Vector3.ONE * 0.043, ton(Color(0.42, 0.18, 0.46).lightened(0.10 * (k % 3))), 7, 4)
	var y1 := _sol(-1.52, 0.42)
	tour(t, p(-1.52, y1, 0.42), Vector3.UP, [Vector2(0.0, 0.24), Vector2(0.22, 0.285), Vector2(0.48, 0.295), Vector2(0.72, 0.265), Vector2(0.84, 0.235), Vector2(0.84, 0.21), Vector2(0.81, 0.0)], chene.lightened(0.12), 14)
	for q in [[0.06, 0.262], [0.24, 0.296], [0.62, 0.290], [0.78, 0.262]]:
		tour(fin, p(-1.52, y1 + q[0], 0.42), Vector3.UP, [Vector2(0.0, q[1]), Vector2(0.045, q[1])], FER.lightened(0.15), 14)
	for q in [[-0.06, 0.02], [0.10, -0.05]]:
		tour(fin, p(-1.52 + q[0], y1 + 0.81, 0.42 + q[1]), Vector3.UP, [Vector2(0.0, 0.030), Vector2(0.004, 0.006), Vector2(0.06, 0.006), Vector2(0.09, 0.034), Vector2(0.15, 0.030), Vector2(0.11, 0.0)], ton(Color(0.62, 0.16, 0.26)), 8)
	_mur_solide([p(-1.80, y1, 0.14), p(-1.80, y1, 0.70), p(-1.24, y1, 0.70), p(-1.24, y1, 0.14)], 0.86)
	_mur_solide([p(0.90, y0, 0.14), p(0.90, y0, 0.54), p(1.30, y0, 0.54), p(1.30, y0, 0.14)], 0.30)


func _grappe(ici: Vector3) -> void:
	var raisin := ton(Color(0.44, 0.19, 0.48))
	for k in 9:
		var rang: int = [0, 0, 0, 0, 1, 1, 1, 2, 3][k]
		var a := k * 1.7
		var d: float = [0.052, 0.044, 0.026, 0.0][rang]
		fin.boule(ici + (r * cos(a) + n * sin(a)) * d + Vector3(0, -0.052 * rang, 0), Vector3.ONE * 0.034, raisin.lightened(0.09 * (k % 3)), 6, 4)


# --- Lucien : la ficelle monte jusqu'aux pigeons -----------------------------------------------------------------------------

func _lucien(_avant, _apres) -> void:
	var brun := ton(Color(0.46, 0.29, 0.18))
	var bleute := ton(Color(0.36, 0.46, 0.50))
	_chambranle(1.06, 2.16, 0.17, 0.11, ton(Color(0.88, 0.82, 0.70)))
	_marche(1.40)
	_vantail(-0.53, 0.53, 2.16, 0.07, brun, [[0.16, 0.62], [0.88, 0.24], [1.22, 0.78]], 0.42)
	fin.boule(p(0.0, 1.62, 0.108), Vector3(0.035, 0.035, 0.02), ton(OR), 9, 5)
	bloc(fin, 0.0, 2.19, 0.34, 0.13, 0.11, 0.125, ton(Color(0.16, 0.28, 0.56)))
	ecrit("7 ter", 0.0, 2.255, 0.129, 0.28, 0.12, Color(0.96, 0.96, 0.92))
	# Les boîtes aux lettres. La dernière n'attend pas de courrier.
	var gris := ton(Color(0.62, 0.66, 0.68))
	bloc(t, 1.13, 0.86, 0.66, 0.92, 0.0, 0.17, gris.darkened(0.25))
	var noms := ["Mme Petit", "Dr Azal", "Famille Roy", "Studio 4", "A. Louer", "Moineau"]
	for k in 6:
		var x := 1.13 + (-0.155 if k % 2 == 0 else 0.155)
		var y := 1.47 - 0.29 * (k / 2)
		if k == 5:
			bloc(fin, x, y, 0.28, 0.26, 0.17, 0.185, ton(Color(0.80, 0.62, 0.38)))
			fin.barre(p(x, y + 0.155, 0.18), p(x, y + 0.155, 0.192), 0.070, Color(0.09, 0.07, 0.08), 14)
			fin.barre(p(x, y + 0.055, 0.18), p(x, y + 0.055, 0.27), 0.009, brun, 5)
			fin.boule(p(x, y + 0.15, 0.20), Vector3(0.045, 0.045, 0.045), bleute, 8, 5)
			fin.barre(p(x, y + 0.145, 0.24), p(x, y + 0.138, 0.275), 0.011, ton(Color(0.95, 0.68, 0.34)), 4)
			for c in [-1.0, 1.0]:
				fin.boule(p(x + c * 0.022, y + 0.165, 0.238), Vector3.ONE * 0.010, Color(0.95, 0.95, 0.92), 5, 3)
			ecrit(noms[k], x, y + 0.022, 0.189, 0.24, 0.05, ENCRE, true)
			continue
		bloc(fin, x, y, 0.28, 0.26, 0.17, 0.185, gris)
		bloc(fin, x, y + 0.18, 0.19, 0.022, 0.185, 0.189, FER)
		bloc(fin, x, y + 0.05, 0.20, 0.07, 0.185, 0.188, ton(PAPIER))
		ecrit(noms[k], x, y + 0.085, 0.191, 0.18, 0.055, ENCRE, true)
	# La ficelle des quarante : on tire, et l'on attend que ça roucoule.
	fin.barre(p(1.60, 1.18, 0.10), p(1.60, 11.2, 0.10), 0.008, ton(Color(0.84, 0.74, 0.54)), 4)
	for k in 5:
		fin.barre(p(1.60, 2.4 + 2.1 * k, 0.0), p(1.60, 2.4 + 2.1 * k, 0.10), 0.012, FER, 4)
	fin.barre(p(1.52, 1.16, 0.10), p(1.68, 1.16, 0.10), 0.020, brun, 7)
	feuille(1.60, 1.40, 0.24, 0.17, 0.125, 0.10)
	ecrit("Tirer.", 1.605, 1.44, 0.130, 0.20, 0.07, ENCRE, true).rotation.z = -0.10
	ecrit("Lever la tête.", 1.60, 1.375, 0.130, 0.21, 0.07, ENCRE, true).rotation.z = -0.10
	var plumes := [Color(0.62, 0.66, 0.72), Color(0.80, 0.78, 0.76), Color(0.50, 0.55, 0.64), Color(0.72, 0.62, 0.56)]
	for q in [[-0.44, 2.35, 0.05, 0.6], [-0.10, 2.35, 0.06, -0.2], [0.36, 2.35, 0.05, -1.0], [1.02, 1.78, 0.09, -0.4], [1.33, 1.78, 0.08, 0.5]]:
		_pigeon(p(q[0], q[1], q[2]), q[3], ton(plumes[int(absf(q[0]) * 10.0) % 4]))
	for q in [[-0.44, 2.18, 0.115, 0.16], [0.30, 2.20, 0.115, 0.11], [1.04, 1.68, 0.172, 0.09]]:
		bloc(fin, q[0], q[1], 0.026, q[3], q[2] - 0.004, q[2], ton(Color(0.95, 0.95, 0.90)))
	for k in 14:                                   # du grain, pour ceux qui passent
		var x := -0.5 + 1.1 * _hasard(k)
		var z := 0.50 + 0.35 * _hasard(k + 30)
		fin.boule(p(x, _sol(x, z) + 0.012, z), Vector3(0.014, 0.010, 0.014), ton(Color(0.95, 0.78, 0.36)), 4, 2)
	_pigeon(p(0.86, _sol(0.86, 0.62), 0.62), -1.9, ton(plumes[2]))


# --- Les sœurs Doublure : un portail, deux battants, un trait -------------------------------------------------------------------

func _doublure(avant, apres) -> void:
	var violet := ton(Color(0.50, 0.32, 0.66))
	var vert := ton(Color(0.30, 0.58, 0.42))
	var pierre := ton(Color(0.90, 0.84, 0.72))
	var arc := arcade(2.10, 1.84, 2.88, false, 9)
	moulure(t, 0.0, 0.0, arc, 0.17, 0.0, 0.13, pierre)
	bloc(t, 0.0, 2.86, 0.26, 0.24, 0.0, 0.19, pierre.lightened(0.05))
	bloc(t, 0.0, -0.35, 2.46, 0.40, 0.0, 0.40, ton(Color(0.80, 0.76, 0.68)))
	var milieu := arc.size() / 2
	fond(t, 0.0, 0.0, arc.slice(0, milieu + 1), 0.06, violet)
	fond(t, 0.0, 0.0, arc.slice(milieu), 0.06, vert)
	for c: float in [-1.0, 1.0]:
		var gauche := c < 0.0
		var col: Color = violet if gauche else vert
		for q in [[0.18, 0.62], [0.92, 0.88]]:
			bloc(fin, c * 0.52, q[0], 0.74, q[1], 0.06, 0.08, col.darkened(0.24))
			bloc(fin, c * 0.52, q[0] + 0.06, 0.62, q[1] - 0.12, 0.08, 0.098, col.lightened(0.10))
		# En haut de chaque battant, un œil. Les deux se regardent de travers.
		fin.barre(p(c * 0.46, 2.18, 0.055), p(c * 0.46, 2.18, 0.085), 0.21, col.darkened(0.28), 18)
		var clair := ton(Color(1.0, 0.86, 0.58))
		clair.a = 0.68
		fin.barre(p(c * 0.46, 2.18, 0.08), p(c * 0.46, 2.18, 0.090), 0.17, clair, 18)
		bloc(fin, c * 0.46, 2.01, 0.022, 0.34, 0.09, 0.10, col.darkened(0.28))
		bloc(fin, c * 0.46, 2.169, 0.34, 0.022, 0.09, 0.10, col.darkened(0.28))
		fin.barre(p(c * 0.10, 0.98, 0.12), p(c * 0.10, 1.30, 0.12), 0.015, ton(OR), 6)
		for y in [0.98, 1.30]:
			fin.barre(p(c * 0.10, y, 0.06), p(c * 0.10, y, 0.12), 0.012, ton(OR), 5)
		# Deux sonnettes, deux plaques : la même maison, vue de deux côtés.
		var x := c * 1.50
		bloc(fin, x, 1.22, 0.46, 0.30, 0.0, 0.03, col.darkened(0.10))
		bloc(fin, x, 1.24, 0.42, 0.26, 0.03, 0.034, ton(PAPIER))
		ecrit("Ginette Doublure" if gauche else "Paulette Doublure", x, 1.43, 0.038, 0.37, 0.075, ENCRE)
		ecrit("couture, la vraie" if gauche else "couture, la bonne", x, 1.36, 0.038, 0.36, 0.075, ENCRE, true)
		ecrit("(l'aînée)" if gauche else "(la plus jeune)", x, 1.285, 0.038, 0.30, 0.06, ENCRE, true)
		tour(fin, p(x, 1.10, 0.0), n, [Vector2(0.0, 0.055), Vector2(0.025, 0.055), Vector2(0.03, 0.035), Vector2(0.05, 0.030), Vector2(0.055, 0.0)], ton(OR), 12)
		# Une bobine géante de chaque côté, plantée d'une aiguille.
		var y0 := _sol(c * 1.42, 0.36)
		var ici := p(c * 1.42, y0, 0.36)
		var bois := ton(Color(0.80, 0.62, 0.40))
		tour(t, ici, Vector3.UP, [Vector2(0.0, 0.25), Vector2(0.07, 0.25), Vector2(0.10, 0.19)], bois, 14)
		tour(t, ici, Vector3.UP, [Vector2(0.10, 0.185), Vector2(0.32, 0.215), Vector2(0.54, 0.185)], col.lightened(0.06), 14)
		for k in 7:
			var g := 0.197 + 0.020 * sin(PI * (k + 0.5) / 7.0)
			tour(fin, ici + Vector3(0, 0.12 + 0.062 * k, 0), Vector3.UP, [Vector2(0.0, g), Vector2(0.012, g + 0.006), Vector2(0.024, g)], col.darkened(0.16), 14)
		tour(t, ici, Vector3.UP, [Vector2(0.54, 0.19), Vector2(0.57, 0.25), Vector2(0.64, 0.25), Vector2(0.64, 0.05), Vector2(0.60, 0.0)], bois, 14)
		var acier := ton(Color(0.80, 0.84, 0.90))
		fin.barre(ici + Vector3(0, 0.50, 0) + r * (c * 0.03), ici + Vector3(0, 1.12, 0) - r * (c * 0.12), 0.013, acier, 6)
		fin.boule(ici + Vector3(0, 1.12, 0) - r * (c * 0.12), Vector3(0.022, 0.05, 0.022), acier, 6, 4)
		_mur_solide([p(c * 1.42 - 0.24, y0, 0.12), p(c * 1.42 - 0.24, y0, 0.60), p(c * 1.42 + 0.24, y0, 0.60), p(c * 1.42 + 0.24, y0, 0.12)], 0.66)
	bloc(fin, 0.0, 0.05, 0.035, 2.80, 0.06, 0.105, ton(Color(0.24, 0.20, 0.26)))
	# Le trait de craie passe sur la marche, descend, et continue dans la rue. On ne marche pas du mauvais côté.
	var craie := ton(Color(0.98, 0.98, 0.96))
	for k in 9:
		avant.bloc(avant.fin, 0.006 * sin(k * 2.0), 0.10 + 0.30 * k, 0.045, 0.27, 0.10, 0.109, craie)
	avant.bloc(avant.fin, 0.0, 0.05, 0.05, 0.006, 0.12, 0.38, craie)
	for k in 7:
		var z0 := 0.46 + 0.34 * k
		var q: Array[Vector3] = [p(-0.03, 0.0, z0), p(0.03, 0.0, z0), p(0.03, 0.0, z0 + 0.29), p(-0.03, 0.0, z0 + 0.29)]
		for i in 4:
			q[i].y = Relief.hauteur(q[i].x, q[i].z) + 0.022
		avant.fin.triangle(q[0], q[1], q[2], Vector3.UP, craie, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
		avant.fin.triangle(q[0], q[2], q[3], Vector3.UP, craie, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
	# Après : un écriteau cousu à deux mains.
	apres.feuille(0.0, 1.62, 0.62, 0.30, 0.130, 0.03, Color(0.98, 0.94, 0.86))
	apres.ecrit("Doublure et Doublure", 0.0, 1.68, 0.136, 0.54, 0.12, ENCRE, true)
	apres.ecrit("poussez les deux", 0.0, 1.57, 0.136, 0.46, 0.10, ENCRE, true)


# --- Violette : la maison qui soupire ------------------------------------------------------------------------------------------

func _violette(_avant, apres) -> void:
	var violet := ton(Color(0.36, 0.20, 0.46))
	var lilas := ton(Color(0.94, 0.88, 1.0))
	_chambranle(1.06, 2.14, 0.20, 0.12, ton(Color(0.94, 0.92, 0.88)))
	_marche(1.46)
	_vantail(-0.53, 0.53, 2.14, 0.07, violet, [[0.16, 0.56]], 0.42)
	bloc(fin, 0.0, 0.84, 0.86, 1.16, 0.07, 0.088, violet.darkened(0.24))
	# Le cœur, et la bougie derrière, qui ne s'éteint jamais avant deux heures du matin.
	var rose := ton(Color(1.0, 0.62, 0.72))
	rose.a = 0.60
	fond(fin, 0.0, 1.48, _coeur(0.36), 0.100, violet.lightened(0.16))
	fond(fin, 0.0, 1.48, _coeur(0.29), 0.104, rose)
	bloc(fin, 0.0, 1.20, 0.016, 0.50, 0.104, 0.112, violet.lightened(0.16))
	ecrit("V. Soupir, poétesse", 0.0, 1.02, 0.093, 0.74, 0.13, lilas, true)
	ecrit("frapper doucement", 0.0, 0.92, 0.093, 0.56, 0.09, lilas.darkened(0.15), true)
	# La boîte aux lettres ne reçoit rien : elle envoie. Les éditeurs renvoient.
	var noir := ton(Color(0.20, 0.17, 0.28))
	bloc(t, 1.04, 1.02, 0.36, 0.50, 0.0, 0.20, noir)
	bloc(fin, 1.04, 1.52, 0.42, 0.04, 0.0, 0.25, noir.lightened(0.12))
	bloc(fin, 1.04, 1.36, 0.27, 0.04, 0.20, 0.205, Color(0.05, 0.04, 0.07))
	ecrit("Refus", 1.04, 1.16, 0.204, 0.26, 0.11, lilas, true)
	var mauve := Color(0.90, 0.84, 0.96)
	for k in 9:
		feuille(0.94 + 0.026 * k, 1.44 + 0.05 * _hasard(k), 0.15, 0.24, 0.212 + 0.006 * k, (k - 4) * 0.16, PAPIER if k % 3 else mauve)
	for k in 11:                                   # et le reste, par terre
		var x := 0.62 + 0.95 * _hasard(k + 3)
		var z := 0.14 + 0.60 * _hasard(k + 23)
		fin.boite(p(x, _sol(x, z) + 0.012 + 0.004 * k, z), Vector3(0.20, 0.004, 0.145), ton(PAPIER if k % 4 else mauve), angle + 6.0 * _hasard(k + 43))
	for k in 4:
		var x := -0.72 - 0.16 * k
		fin.boule(p(x, _sol(x, 0.5) + 0.045, 0.38 + 0.13 * (k % 2)), Vector3(0.052, 0.045, 0.050), ton(PAPIER), 6, 4)
	# Un rosier noir, enfin, très foncé : il fait ce qu'il peut.
	var branche := [p(-0.92, _sol(-0.92, 0.1), 0.14), p(-0.84, 0.6, 0.12), p(-0.95, 1.2, 0.13), p(-0.80, 1.85, 0.15), p(-0.62, 2.36, 0.16), p(-0.05, 2.50, 0.17), p(0.55, 2.42, 0.16), p(0.90, 2.20, 0.15)]
	fil(fin, branche, 0.020, ton(Color(0.22, 0.30, 0.22)), 5)
	for k in 26:
		var f := 0.6 + 6.3 * k / 26.0
		var i := int(f)
		var ici: Vector3 = (branche[i] as Vector3).lerp(branche[i + 1], f - i) + r * ((_hasard(k) - 0.5) * 0.20) + Vector3(0, (_hasard(k + 40) - 0.5) * 0.18, 0) + n * 0.03
		if k % 3 == 0:
			var fleur := ton([Color(0.42, 0.10, 0.24), Color(0.62, 0.16, 0.36), Color(0.36, 0.14, 0.40)][(k / 3) % 3])
			fin.boule(ici + n * 0.02, Vector3(0.062, 0.056, 0.050), fleur, 8, 5)
			fin.boule(ici + n * 0.055, Vector3(0.034, 0.034, 0.024), fleur.lightened(0.16), 7, 4)
		else:
			fin.boule(ici, Vector3(0.050, 0.038, 0.034), ton(Color(0.20, 0.34, 0.24).lightened(0.08 * (k % 2))), 5, 3)
	# La lanterne, et le cordon à pompon : quand on tire, la maison soupire.
	fin.barre(p(-0.86, 2.02, 0.12), p(-0.86, 2.02, 0.34), 0.012, FER, 5)
	fin.barre(p(-0.86, 2.02, 0.32), p(-0.86, 1.94, 0.32), 0.008, FER, 4)
	fin.boite(p(-0.86, 1.82, 0.32), Vector3(0.12, 0.19, 0.12), LUEUR, angle)
	fin.boite(p(-0.86, 1.93, 0.32), Vector3(0.16, 0.03, 0.16), FER, angle)
	fin.boite(p(-0.86, 1.715, 0.32), Vector3(0.15, 0.03, 0.15), FER, angle)
	var soie := ton(Color(0.56, 0.36, 0.66))
	fil(fin, [p(0.74, 1.94, 0.14), p(0.745, 1.60, 0.15), p(0.74, 1.30, 0.15)], 0.008, soie, 5)
	tour(fin, p(0.74, 1.30, 0.15), Vector3.DOWN, [Vector2(0.0, 0.012), Vector2(0.02, 0.030), Vector2(0.045, 0.022), Vector2(0.14, 0.036), Vector2(0.14, 0.0)], soie, 9)
	apres.feuille(-0.04, 0.62, 0.50, 0.20, 0.098, -0.04, Color(0.98, 0.92, 0.95))
	apres.ecrit("(ça va mieux, merci)", -0.04, 0.62, 0.104, 0.44, 0.09, ENCRE, true)


## Un cœur, dans le sens qu'attend fond().
func _coeur(taille: float) -> PackedVector2Array:
	var res := PackedVector2Array()
	for i in 25:
		var a := -TAU * i / 24.0
		res.append(Vector2(0.80 * pow(sin(a), 3.0), 0.68 * cos(a) - 0.27 * cos(2.0 * a) - 0.12 * cos(3.0 * a) - 0.05 * cos(4.0 * a)) * taille * 0.85)
	return res


# --- Le professeur Parchemin : sonnez comme une source sûre --------------------------------------------------------------------------

func _achille(_avant, apres) -> void:
	var vert := ton(Color(0.13, 0.36, 0.27))
	var pierre := ton(Color(0.93, 0.88, 0.76))
	for c in [-1.0, 1.0]:                           # un fronton, parce que c'est une affaire sérieuse
		bloc(t, c * 0.68, -0.3, 0.26, 2.94, 0.0, 0.16, pierre)
		bloc(t, c * 0.68, -0.3, 0.32, 0.52, 0.0, 0.19, pierre.darkened(0.06))
		bloc(fin, c * 0.68, 2.46, 0.32, 0.07, 0.0, 0.20, pierre.darkened(0.06))
		for k in 3:
			bloc(fin, c * 0.68 - 0.06 + 0.06 * k, 0.30, 0.018, 2.08, 0.16, 0.166, pierre.darkened(0.18))
	bloc(t, 0.0, 2.64, 1.76, 0.17, 0.0, 0.22, pierre)
	relief_plat(t, 0.0, 2.81, PackedVector2Array([Vector2(-0.94, 0.0), Vector2(0.0, 0.40), Vector2(0.94, 0.0)]), 0.0, 0.24, pierre)
	relief_plat(fin, 0.0, 2.86, PackedVector2Array([Vector2(-0.66, 0.0), Vector2(0.0, 0.28), Vector2(0.66, 0.0)]), 0.24, 0.245, pierre.darkened(0.16))
	_marche(1.62, 0.46)
	_vantail(-0.55, 0.55, 2.20, 0.07, vert, [[0.16, 0.58], [0.84, 0.26], [1.20, 0.86]], 0.44)
	var verre := ton(Color(1.0, 0.86, 0.58))
	verre.a = 0.68
	bloc(t, 0.0, 2.20, 1.10, 0.05, 0.0, 0.10, vert.lightened(0.10))
	plaque(t, -0.55, 0.55, 2.25, 2.64, 0.03, verre)
	for k in 5:                                    # l'imposte en éventail
		var a := PI * (k + 0.5) / 5.0
		poutre(fin, 0.0, 2.25, 0.56 * cos(a), 2.25 + 0.39 * sin(a), 0.022, 0.03, 0.06, vert.lightened(0.10))
	# Le heurtoir : un lion de bronze, l'anneau entre les dents, l'air d'avoir lu la thèse.
	var bronze := ton(Color(0.66, 0.50, 0.22))
	fin.boule(p(0.0, 1.66, 0.115), Vector3(0.115, 0.115, 0.05), bronze.darkened(0.25), 11, 6)
	for k in 10:
		var a := TAU * k / 10.0
		fin.boule(p(0.105 * cos(a), 1.66 + 0.105 * sin(a), 0.125), Vector3(0.040, 0.040, 0.034), bronze.darkened(0.12 * (k % 2) + 0.12), 6, 4)
	fin.boule(p(0.0, 1.665, 0.150), Vector3(0.080, 0.080, 0.060), bronze, 10, 6)
	fin.boule(p(0.0, 1.640, 0.205), Vector3(0.044, 0.034, 0.030), bronze.lightened(0.10), 8, 5)
	for c in [-1.0, 1.0]:
		fin.boule(p(c * 0.030, 1.692, 0.198), Vector3(0.014, 0.014, 0.012), Color(0.08, 0.06, 0.05), 6, 4)
		fin.boule(p(c * 0.066, 1.728, 0.160), Vector3(0.024, 0.024, 0.018), bronze, 6, 4)
	for k in 14:
		var a := TAU * k / 14.0
		var b := TAU * (k + 1) / 14.0
		fin.barre(p(0.085 * sin(a), 1.535 + 0.085 * cos(a), 0.215), p(0.085 * sin(b), 1.535 + 0.085 * cos(b), 0.215), 0.013, bronze.lightened(0.10), 6)
	bloc(fin, 1.10, 1.30, 0.50, 0.34, 0.0, 0.025, bronze)
	bloc(fin, 1.10, 1.315, 0.47, 0.31, 0.025, 0.029, ton(Color(0.88, 0.72, 0.36)))
	ecrit("A. Parchemin", 1.10, 1.54, 0.033, 0.43, 0.11, Color(0.22, 0.13, 0.06))
	ecrit("professeur", 1.10, 1.455, 0.033, 0.30, 0.075, Color(0.22, 0.13, 0.06))
	ecrit("sources exigées", 1.10, 1.37, 0.033, 0.40, 0.085, Color(0.30, 0.10, 0.08), true)
	# Des livres, de chaque côté : ceux qui ne tiennent plus dedans.
	_livres(-0.98, 0.26, 13, 0)
	_livres(-1.34, 0.30, 8, 17)
	_livres(1.02, 0.26, 10, 31)
	var haut := _livres(1.40, 0.32, 5, 47)
	fin.boule(p(1.40, haut, 0.32), Vector3(0.050, 0.085, 0.050), ton(PAPIER), 8, 1, true)
	fin.boule(p(1.40, haut + 0.081, 0.32), Vector3(0.042, 0.006, 0.042), ton(Color(0.34, 0.19, 0.10)), 8, 1, true)
	apres.feuille(0.0, 0.98, 0.56, 0.20, 0.112, 0.03)
	apres.ecrit("Entrée libre aux recalés", 0.0, 0.98, 0.118, 0.50, 0.09, ENCRE, true)


# --- Barnabé : la sonnette est un tuba ---------------------------------------------------------------------------------------------

func _barnabe(avant, apres) -> void:
	var bleu := ton(Color(0.17, 0.33, 0.62))
	_chambranle(1.0, 2.52, 0.17, 0.11, ton(Color(0.94, 0.93, 0.90)))
	_marche(1.36)
	_vantail(-0.50, 0.50, 2.12, 0.07, bleu, [[0.16, 0.50], [0.76, 0.18]], -0.40)
	var verre := ton(Color(1.0, 0.84, 0.54))
	verre.a = 0.68
	bloc(t, 0.0, 2.12, 1.0, 0.06, 0.0, 0.10, bleu.lightened(0.10))
	plaque(t, -0.50, 0.50, 2.18, 2.52, 0.03, verre)
	for y in [2.23, 2.29, 2.35, 2.41, 2.47]:        # cinq fers en travers de l'imposte : une portée, et trois notes
		bloc(fin, 0.0, y - 0.006, 1.0, 0.012, 0.03, 0.055, FER)
	for q in [[-0.28, 2.29], [0.0, 2.38], [0.27, 2.32]]:
		fin.boule(p(q[0], q[1], 0.055), Vector3(0.036, 0.028, 0.020), FER, 8, 5)
		fin.barre(p(q[0] + 0.030, q[1], 0.055), p(q[0] + 0.030, q[1] + 0.13, 0.055), 0.007, FER, 4)
	# Le tuba : on souffle en bas, ça sort en haut, et tout l'immeuble sait que vous êtes là.
	var cuivre := ton(Color(0.93, 0.72, 0.28))
	var bec := p(0.80, 1.24, 0.24)
	fil(fin, [bec, p(0.86, 1.22, 0.15), p(0.98, 1.10, 0.12), p(1.14, 1.12, 0.12), p(1.20, 1.28, 0.12), p(1.20, 1.60, 0.12)], 0.024, cuivre, 8)
	fil(fin, [p(1.20, 1.60, 0.12), p(1.17, 1.72, 0.12), p(1.08, 1.76, 0.12), p(1.00, 1.70, 0.12), p(0.97, 1.56, 0.12), p(0.97, 1.36, 0.12), p(1.02, 1.27, 0.12), p(1.09, 1.30, 0.12), p(1.11, 1.44, 0.12), p(1.11, 1.86, 0.13)], 0.032, cuivre, 8)
	for k in 3:
		fin.barre(p(1.02 + 0.055 * k, 1.42, 0.17), p(1.02 + 0.055 * k, 1.60, 0.17), 0.022, cuivre.lightened(0.10), 7)
		fin.boule(p(1.02 + 0.055 * k, 1.63, 0.17), Vector3(0.018, 0.012, 0.018), ton(PAPIER), 6, 4)
	tour(fin, bec - r * 0.05 + n * 0.03, (r * 0.75 - n * 0.55).normalized(), [Vector2(0.0, 0.0), Vector2(0.0, 0.034), Vector2(0.03, 0.022), Vector2(0.06, 0.014)], cuivre.lightened(0.14), 10)
	var vers := (n * 0.80 + Vector3.UP * 0.60).normalized()
	tour(t, p(1.11, 1.84, 0.12), vers, [Vector2(0.0, 0.040), Vector2(0.14, 0.060), Vector2(0.26, 0.105), Vector2(0.34, 0.180), Vector2(0.38, 0.270), Vector2(0.365, 0.262), Vector2(0.30, 0.155), Vector2(0.20, 0.0)], cuivre, 18)
	bloc(fin, 0.94, 0.78, 0.36, 0.22, 0.0, 0.025, ton(Color(0.80, 0.24, 0.22)))
	ecrit("Souffler", 0.94, 0.925, 0.029, 0.30, 0.10, Color(1.0, 0.97, 0.90))
	ecrit("fort", 0.94, 0.83, 0.029, 0.20, 0.08, Color(1.0, 0.97, 0.90))
	# Les voisins ont pensé à vous.
	var y0 := _sol(-0.98, 0.32)
	var bois := ton(Color(0.66, 0.46, 0.28))
	bloc(t, -0.98, y0 + 0.52, 0.42, 0.05, 0.12, 0.50, bois)
	for q in [[-1.15, 0.16], [-0.81, 0.16], [-1.15, 0.46], [-0.81, 0.46]]:
		fin.barre(p(q[0], y0, q[1]), p(q[0], y0 + 0.52, q[1]), 0.018, bois.darkened(0.15), 5)
	tour(fin, p(-1.03, y0 + 0.57, 0.30), Vector3.UP, [Vector2(0.0, 0.080), Vector2(0.02, 0.105), Vector2(0.20, 0.105)], ton(Color(0.74, 0.88, 0.92)), 12)
	for k in 13:
		var a := k * 2.4
		var d := 0.075 * sqrt(_hasard(k))
		var ici := p(-1.03 + d * cos(a), y0 + 0.75 + 0.05 * _hasard(k + 9), 0.30 + d * sin(a))
		fin.barre(ici, ici + (r * cos(a * 3.0) + Vector3.UP * 0.6).normalized() * 0.045, 0.017, ton(Color(0.98, 0.56, 0.18) if k % 3 else Color(0.98, 0.86, 0.30)), 6)
	feuille(-0.86, y0 + 0.68, 0.20, 0.15, 0.40, -0.12)
	ecrit("Bouchons d'oreilles", -0.86, y0 + 0.71, 0.406, 0.17, 0.05, ENCRE, true)
	ecrit("Servez-vous", -0.86, y0 + 0.655, 0.406, 0.15, 0.05, ENCRE, true)
	_mur_solide([p(-1.20, y0, 0.12), p(-1.20, y0, 0.52), p(-0.76, y0, 0.52), p(-0.76, y0, 0.12)], 0.60)
	# La pétition d'Édith Palissade. Barnabé a signé en gros, sans lire. Après la soirée, il y a deux lettres de plus.
	for quoi: Array in [[avant, "Pétition", "contre le tuba"], [apres, "Répétition", "tous les jeudis, seize heures"]]:
		var m = quoi[0]
		m.feuille(0.06, 1.48, 0.50, 0.80, 0.082, 0.02)
		m.ecrit(quoi[1], 0.06, 1.795, 0.088, 0.42, 0.15, ton(Color(0.72, 0.14, 0.14)))
		m.ecrit(quoi[2], 0.06, 1.685, 0.088, 0.42, 0.085, ENCRE, true)
		for k in 21:                               # une page sur deux des quarante-deux signatures
			if (k / 2) in [4, 5, 6]:
				continue
			var x := -0.10 + 0.21 * (k % 2)
			var y := 1.60 - 0.044 * (k / 2)
			m.poutre(m.fin, x - 0.07, y, x - 0.02 + 0.06 * _hasard(k), y + 0.012 * sin(k * 1.9), 0.010, 0.082, 0.086, ENCRE.lightened(0.10 * (k % 3)))
		m.ecrit("Barnabé !", 0.06, 1.39, 0.089, 0.40, 0.17, ton(Color(0.16, 0.30, 0.66)), true).rotation.z = 0.10
		for c in [-1.0, 1.0]:
			m.fin.boule(p(0.06 + c * 0.21, 1.85, 0.088), Vector3.ONE * 0.012, ton(Color(0.90, 0.30, 0.20)), 6, 4)
