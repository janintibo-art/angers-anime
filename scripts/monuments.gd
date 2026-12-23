extends RefCounted
## Les grands monuments du centre, sculptés par-dessus leurs murs : la cathédrale Saint-Maurice et ses tours, le
## Grand Théâtre (salle inventée), les dix-sept tours du château et la maison à pans de bois de la place
## Sainte-Croix. Tout est fait de formes simples ; ce qui ne se voit que de près disparaît au loin.

const Tas := preload("res://scripts/maillage.gd")
const Relief := preload("res://scripts/relief.gd")

const PIERRE := Color(0.84, 0.77, 0.63)
const PIERRE_CLAIRE := Color(0.93, 0.87, 0.74)
const CREUX := Color(0.10, 0.11, 0.17)
const ARDOISE := Color(0.10, 0.13, 0.21)
const BRONZE := Color(0.24, 0.40, 0.35)
const DORE := Color(0.80, 0.60, 0.24)
const BOIS := Color(0.17, 0.085, 0.05)
const TORCHIS := Color(0.86, 0.72, 0.48)
const LUEUR := Color(1.0, 0.80, 0.46, 0.60)       # une opacité de 0,60 brille la nuit (toon.gdshader)
const VITRAIL := Vector2(44, 0)                   # les codes de toon.gdshader : vitraux, vitres à petits carreaux
const VITRE := Vector2(36, 0)
const PETITS_CARREAUX := Vector2(36, 0.24)

## Les tours du château : centre et rayon, relevés dans le contour de la muraille.
const TOURS := [[-262.08, -13.81, 9.15], [-244.46, 4.91, 9.69], [-232.88, 15.12, 8.2], [-216.47, 34.06, 9.04],
		[-199.51, 53.24, 9.06], [-182.29, 73.32, 9.79], [-196.92, 97.79, 9.05], [-216.23, 128.12, 8.71],
		[-232.36, 123.63, 10.74], [-263.94, 121.39, 9.11], [-291.19, 116.38, 9.57], [-319.04, 112.28, 8.77],
		[-342.55, 96.91, 8.71], [-365.87, 82.12, 8.3], [-388.34, 65.79, 8.89], [-411.05, 48.95, 9.5], [-278.8, -34.73, 7.05]]
## Les deux portes du château : milieu du seuil au pied de la muraille, direction du dehors. On entre par la
## porte de la Ville ; la porte des Champs reste fermée.
const PORTES_CHATEAU := [[-233.45, 5.46, 0.735, -0.678, true], [-225.65, 134.80, -0.123, 0.992, false]]

var t: Tas                       # ce qu'on voit de partout
var fin: Tas                     # les détails qui ne se voient que de près
var solides := PackedVector3Array()
var textes: Array[Label3D] = []
var prismes: Array = []
var o := Vector3.ZERO            # le repère d'une façade : son pied, sa droite, son dehors
var r := Vector3.RIGHT
var n := Vector3.BACK
var angle := 0.0


static func poser(racine: Node3D, donnees: Dictionary, matiere: ShaderMaterial, reglages: Dictionary) -> void:
	for quoi in ["cathedrale", "theatre", "chateau", "adam"]:
		var m := new()
		m.prismes = donnees.get("prismes", [])
		m.t = Tas.new()
		m.fin = Tas.new()
		m.t.pentes = true
		m.fin.pentes = true
		m.call(quoi)
		m._rendre(racine, quoi.capitalize(), matiere, float(reglages.get("distance_objets", 300.0)) * 1.4)


func _rendre(racine: Node3D, nom: String, matiere: ShaderMaterial, portee: float) -> void:
	for k in 2:
		var tas := t if k == 0 else fin
		if tas.vide():
			continue
		var mi := MeshInstance3D.new()
		mi.name = nom + ("" if k == 0 else "_details")
		mi.mesh = tas.maillage(true)
		mi.material_override = matiere
		if k == 1:
			mi.visibility_range_end = portee
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		racine.add_child(mi)
	if not solides.is_empty():
		var corps := StaticBody3D.new()
		corps.name = nom + "_solide"
		corps.collision_layer = 1
		var forme := CollisionShape3D.new()
		var maille := ConcavePolygonShape3D.new()
		maille.backface_collision = true
		maille.set_faces(solides)
		forme.shape = maille
		corps.add_child(forme)
		racine.add_child(corps)
	for texte in textes:
		racine.add_child(texte)


# --- Les outils : tout se compte dans le repère de la façade, x vers la droite, y vers le haut, z vers dehors ---

func repere(origine: Vector3, dehors: Vector2) -> void:
	o = origine
	n = Vector3(dehors.x, 0, dehors.y).normalized()
	r = Vector3.UP.cross(n)
	angle = atan2(-n.z, n.x)
	t.niveau = snappedf(origine.y, 1.0 / 32.0)
	fin.niveau = t.niveau


func p(x: float, y: float, z: float) -> Vector3:
	return o + r * x + Vector3(0, y, 0) + n * z


## Un bloc : milieu x, pied y, largeur, hauteur, et de z0 à z1 vers dehors.
func bloc(ou: Tas, x: float, y: float, large: float, haut: float, z0: float, z1: float, col: Color, solide := false) -> void:
	ou.boite(p(x, y + haut * 0.5, (z0 + z1) * 0.5), Vector3(z1 - z0, haut, large), col, angle)
	if solide:
		var d := large * 0.5
		_mur_solide([p(x - d, y, z0), p(x - d, y, z1), p(x + d, y, z1), p(x + d, y, z0)], haut)


func _mur_solide(pieds: Array, haut: float) -> void:
	var h := Vector3(0, haut, 0)
	var nb := pieds.size()
	for i in nb:
		var a: Vector3 = pieds[i]
		var b: Vector3 = pieds[(i + 1) % nb]
		solides.append_array([a, b, b + h, a, b + h, a + h])
	for i in range(1, nb - 1):
		solides.append_array([pieds[0] + h, pieds[i] + h, pieds[i + 1] + h])


## La courbe d'une arcade, de son pied gauche à son pied droit : en plein cintre ou brisée.
func arcade(large: float, naissance: float, sommet: float, brisee: bool, pas := 7) -> PackedVector2Array:
	var d := large * 0.5
	var res := PackedVector2Array([Vector2(-d, 0)])
	if brisee:
		for i in pas + 1:
			var a := PI / 3.0 * i / pas
			res.append(Vector2(d - large * cos(a), naissance + (sommet - naissance) * sin(a) / 0.8660254))
		for i in range(pas - 1, -1, -1):
			var a := PI / 3.0 * i / pas
			res.append(Vector2(large * cos(a) - d, naissance + (sommet - naissance) * sin(a) / 0.8660254))
	else:
		for i in 2 * pas + 1:
			var a := PI * i / (2 * pas)
			res.append(Vector2(-d * cos(a), naissance + (sommet - naissance) * sin(a)))
	res.append(Vector2(d, 0))
	return res


## Une moulure qui suit cette courbe : épaisse de `epais`, en saillie de z0 à z1.
func moulure(ou: Tas, x: float, y: float, courbe: PackedVector2Array, epais: float, z0: float, z1: float, col: Color) -> void:
	var nb := courbe.size()
	var dehors := PackedVector2Array()
	for i in nb:
		var a := courbe[maxi(i - 1, 0)]
		var b := courbe[mini(i + 1, nb - 1)]
		var d := (b - a).normalized()
		dehors.append(courbe[i] + Vector2(-d.y, d.x) * epais)
	dehors[0].y = courbe[0].y
	dehors[nb - 1].y = courbe[nb - 1].y
	var z := Vector3.ZERO
	for i in nb - 1:
		var a := courbe[i]
		var b := courbe[i + 1]
		var c := dehors[i + 1]
		var d := dehors[i]
		var q := [p(x + a.x, y + a.y, z1), p(x + b.x, y + b.y, z1), p(x + c.x, y + c.y, z1), p(x + d.x, y + d.y, z1)]
		var f := [p(x + a.x, y + a.y, z0), p(x + b.x, y + b.y, z0), p(x + c.x, y + c.y, z0), p(x + d.x, y + d.y, z0)]
		var bord := (b - a).normalized()
		var vers := (r * -bord.y + Vector3.UP * bord.x).normalized()
		ou.triangle(q[0], q[1], q[2], n, col, z, z, z)
		ou.triangle(q[0], q[2], q[3], n, col, z, vers + n, vers + n)
		ou.triangle(q[3], q[2], f[2], vers, col, vers + n, vers + n, z)
		ou.triangle(q[3], f[2], f[3], vers, col, vers + n, z, z)
		ou.triangle(q[0], q[1], f[1], -vers, col.darkened(0.25), z, z, z)
		ou.triangle(q[0], f[1], f[0], -vers, col.darkened(0.25), z, z, z)


## Le fond d'une arcade, plat, à la profondeur z. `code` : ce que toon.gdshader y peint.
func fond(ou: Tas, x: float, y: float, courbe: PackedVector2Array, z: float, col: Color, code := Vector2.ZERO) -> void:
	var zero := Vector3.ZERO
	for i in courbe.size() - 1:
		var a := courbe[i]
		var b := courbe[i + 1]
		ou.triangle(p(x, y, z), p(x + a.x, y + a.y, z), p(x + b.x, y + b.y, z), n, col, zero, zero, zero, Vector2.ZERO, a, b, code)


## Un mur percé d'une arcade : ce qui reste du rectangle au-dessus de la courbe.
func ecoincons(ou: Tas, x: float, y: float, courbe: PackedVector2Array, haut: float, z: float, col: Color) -> void:
	var zero := Vector3.ZERO
	for i in range(1, courbe.size() - 2):
		var a := courbe[i]
		var b := courbe[i + 1]
		var pa := p(x + a.x, y + a.y, z)
		var pb := p(x + b.x, y + b.y, z)
		ou.triangle(pa, pb, p(x + b.x, y + haut, z), n, col, zero, zero, zero)
		ou.triangle(pa, p(x + b.x, y + haut, z), p(x + a.x, y + haut, z), n, col, zero, zero, zero)


## Une forme plate tirée vers dehors : fronton, pignon. `contour` tourne dans le sens direct vu de face.
func relief_plat(ou: Tas, x: float, y: float, contour: PackedVector2Array, z0: float, z1: float, col: Color, solide := false) -> void:
	var nb := contour.size()
	var centre := Vector2.ZERO
	for q in contour:
		centre += q / nb
	for i in nb:
		var a := contour[i]
		var b := contour[(i + 1) % nb]
		var oa := (r * (a.x - centre.x) + Vector3.UP * (a.y - centre.y)).normalized()
		var ob := (r * (b.x - centre.x) + Vector3.UP * (b.y - centre.y)).normalized()
		var d := (b - a).normalized()
		var vers := r * d.y - Vector3.UP * d.x
		var a1 := p(x + a.x, y + a.y, z1)
		var b1 := p(x + b.x, y + b.y, z1)
		var a0 := p(x + a.x, y + a.y, z0)
		var b0 := p(x + b.x, y + b.y, z0)
		ou.triangle(p(x + centre.x, y + centre.y, z1), a1, b1, n, col, n, oa + n, ob + n)
		ou.triangle(a1, b1, b0, vers, col, oa + n, ob + n, ob)
		ou.triangle(a1, b0, a0, vers, col, oa + n, ob, oa)
		if solide:
			solides.append_array([p(x + centre.x, y + centre.y, z1), a1, b1, a1, b1, b0, a1, b0, a0])


## Une pyramide à base carrée (pinacle, toit de contrefort).
func pyramide(ou: Tas, ici: Vector3, cote: float, haut: float, col: Color, code := Vector2.ZERO) -> void:
	var d := cote * 0.5
	var q := [ici - r * d - n * d, ici + r * d - n * d, ici + r * d + n * d, ici - r * d + n * d]
	var s := ici + Vector3(0, haut, 0)
	var z := Vector2.ZERO
	for i in 4:
		var a: Vector3 = q[i]
		var b: Vector3 = q[(i + 1) % 4]
		var vers := ((a + b) * 0.5 - ici).normalized() * haut + Vector3(0, d, 0)
		ou.triangle(a, b, s, vers.normalized(), col, (a - ici).normalized(), (b - ici).normalized(), Vector3.UP, z, z, z, code)


## Une colonne : socle, fût, chapiteau.
func colonne(ou: Tas, x: float, y: float, z: float, rayon: float, haut: float, col: Color, solide := false) -> void:
	ou.boule(p(x, y + rayon * 0.7, z), Vector3(rayon, haut - rayon * 2.1, rayon), col, 12, 1, true)
	bloc(ou, x, y, rayon * 2.8, rayon * 0.7, z - rayon * 1.4, z + rayon * 1.4, col)
	bloc(ou, x, y + haut - rayon * 0.6, rayon * 3.1, rayon * 0.6, z - rayon * 1.55, z + rayon * 1.55, col)
	ou.boule(p(x, y + haut - rayon * 1.5, z), Vector3(rayon * 1.25, rayon, rayon * 1.25), col.darkened(0.1), 10, 1, true)
	if solide:
		var c := rayon * 1.1
		_mur_solide([p(x - c, y, z - c), p(x - c, y, z + c), p(x + c, y, z + c), p(x + c, y, z - c)], haut)


## Une statue, à grands traits : la robe, les épaules, la tête.
func statue(ou: Tas, ici: Vector3, haut: float, col: Color, coiffe := 0) -> void:
	ou.boule(ici, Vector3(haut * 0.17, haut * 0.55, haut * 0.15), col.darkened(0.12), 8, 1, true)
	ou.boule(ici + Vector3(0, haut * 0.62, 0), Vector3(haut * 0.19, haut * 0.17, haut * 0.13), col, 8, 4)
	ou.boule(ici + Vector3(0, haut * 0.88, 0), Vector3(haut * 0.085, haut * 0.11, haut * 0.09), col.lightened(0.08), 8, 4)
	if coiffe == 1:         # une lance et un écu
		ou.barre(ici + r * haut * 0.24 + n * haut * 0.08, ici + r * haut * 0.24 + n * haut * 0.08 + Vector3(0, haut * 1.15, 0), haut * 0.018, col.darkened(0.3), 5)
		ou.boite(ici - r * haut * 0.17 + n * haut * 0.13 + Vector3(0, haut * 0.45, 0), Vector3(haut * 0.04, haut * 0.26, haut * 0.18), col.darkened(0.2), angle)


## Une balustrade entre deux x : lisse, socle et balustres.
func balustrade(ou: Tas, x0: float, x1: float, y: float, z: float, col: Color, pas := 0.42) -> void:
	var m := (x0 + x1) * 0.5
	var l := x1 - x0
	bloc(ou, m, y, l, 0.16, z - 0.16, z + 0.16, col)
	bloc(ou, m, y + 0.86, l, 0.16, z - 0.18, z + 0.18, col)
	var nb := maxi(int(l / pas), 1)
	for i in nb:
		var x := x0 + (i + 0.5) * l / nb
		fin.boule(p(x, y + 0.16, z), Vector3(0.075, 0.70, 0.075), col.lightened(0.06), 6, 1, true)


## Une pièce de bois entre deux points de la façade.
func poutre(ou: Tas, x0: float, y0: float, x1: float, y1: float, large: float, z0: float, z1: float, col: Color) -> void:
	var d := Vector2(x1 - x0, y1 - y0).normalized()
	var c := Vector2(-d.y, d.x) * large * 0.5
	var zero := Vector3.ZERO
	var q := [Vector2(x0, y0) - c, Vector2(x1, y1) - c, Vector2(x1, y1) + c, Vector2(x0, y0) + c]
	var f := []
	for v in q:
		f.append(p(v.x, v.y, z1))
	ou.triangle(f[0], f[1], f[2], n, col, zero, zero, zero)
	ou.triangle(f[0], f[2], f[3], n, col, zero, zero, zero)
	for k in [0, 2]:
		var a: Vector2 = q[k]
		var b: Vector2 = q[k + 1]
		var s := -1.0 if k == 0 else 1.0
		var vers := (r * c.x + Vector3.UP * c.y).normalized() * s
		ou.triangle(f[k], f[k + 1], p(b.x, b.y, z0), vers, col.darkened(0.2), zero, zero, zero)
		ou.triangle(f[k], p(b.x, b.y, z0), p(a.x, a.y, z0), vers, col.darkened(0.2), zero, zero, zero)


## Une baie de clocher : l'embrasure sombre, ses abat-sons, sa moulure et son meneau.
func baie(x: float, y: float, large: float, naissance: float, sommet: float) -> void:
	var c := arcade(large, naissance, sommet, true, 5)
	fond(t, x, y, c, 0.03, CREUX)
	moulure(t, x, y, c, 0.28, 0.0, 0.34, PIERRE_CLAIRE)
	bloc(t, x, y - 0.22, large + 0.8, 0.22, 0.0, 0.42, PIERRE_CLAIRE)
	bloc(fin, x, y, 0.16, naissance + (sommet - naissance) * 0.55, 0.02, 0.22, PIERRE)
	var nb := int(naissance / 0.85)
	for i in nb:
		bloc(fin, x, y + 0.45 + i * 0.85, large, 0.10, 0.02, 0.24, ARDOISE.lightened(0.12))


## Un panneau plat entre x0 et x1, de y0 à y1, à la profondeur z.
func plaque(ou: Tas, x0: float, x1: float, y0: float, y1: float, z: float, col: Color, code := Vector2.ZERO) -> void:
	if x1 - x0 < 0.01 or y1 - y0 < 0.01:
		return
	var zero := Vector3.ZERO
	var a := Vector2(x0, y0)
	var c := Vector2(x1, y1)
	ou.triangle(p(x0, y0, z), p(x1, y0, z), p(x1, y1, z), n, col, zero, zero, zero, a, Vector2(x1, y0), c, code)
	ou.triangle(p(x0, y0, z), p(x1, y1, z), p(x0, y1, z), n, col, zero, zero, zero, a, c, Vector2(x0, y1), code)


## Un mur percé de baies, chacune [milieu, appui, largeur, naissance, sommet, brisée] : rend leurs courbes.
func mur_perce(ou: Tas, x0: float, x1: float, y0: float, y1: float, z: float, baies: Array, col: Color) -> Array[PackedVector2Array]:
	var res: Array[PackedVector2Array] = []
	var x := x0
	for b in baies:
		var g: float = b[0] - b[2] * 0.5
		var d: float = b[0] + b[2] * 0.5
		plaque(ou, x, g, y0, y1, z, col)
		plaque(ou, g, d, y0, b[1], z, col)
		var c := arcade(b[2], b[3], b[4], b[5])
		ecoincons(ou, b[0], b[1], c, y1 - float(b[1]), z, col)
		res.append(c)
		x = d
	plaque(ou, x, x1, y0, y1, z, col)
	return res


## Un cercle vu de face, parcouru pour que `moulure` déborde vers l'extérieur.
func cercle(rayon: float, pas := 16) -> PackedVector2Array:
	var res := PackedVector2Array()
	for i in pas + 2:
		var a := -TAU * i / pas
		res.append(Vector2(cos(a), sin(a)) * rayon)
	return res


## Un contrefort à ressauts : [haut, saillie] de bas en haut, chaque ressaut couvert d'un glacis.
func contrefort(ou: Tas, x: float, large: float, pied: float, paliers: Array, col: Color) -> void:
	var y := pied
	for k in paliers.size():
		var haut: float = paliers[k][0]
		var sort: float = paliers[k][1]
		var ensuite: float = paliers[k + 1][1] if k + 1 < paliers.size() else 0.0
		bloc(ou, x, y, large, haut - y, 0.0, sort, col, true)
		var d := large * 0.5
		var monte := (sort - ensuite) * 1.6
		var q := [p(x - d, haut, sort), p(x + d, haut, sort), p(x + d, haut + monte, ensuite), p(x - d, haut + monte, ensuite)]
		var vers := (n + Vector3.UP * 0.62).normalized()
		ou.triangle(q[0], q[1], q[2], vers, col.lightened(0.10), n - r, n + r, r)
		ou.triangle(q[0], q[2], q[3], vers, col.lightened(0.10), n - r, r, -r)
		ou.triangle(q[0], q[3], p(x - d, haut, ensuite), -r, col, -r, -r, -r)
		ou.triangle(q[1], q[2], p(x + d, haut, ensuite), r, col, r, r, r)
		y = haut


## Une tour ou un dôme à pans : de y0 à y1, chaque étage [hauteur, rayon].
func a_pans(ou: Tas, centre: Vector3, cotes: int, etages: Array, col: Color, decal := 0.0, code := Vector2.ZERO, solide := true) -> void:
	var z := Vector2.ZERO
	for k in etages.size() - 1:
		var y0: float = etages[k][0]
		var y1: float = etages[k + 1][0]
		var r0: float = etages[k][1]
		var r1: float = etages[k + 1][1]
		for i in cotes:
			var a := TAU * i / cotes + decal
			var b := TAU * (i + 1) / cotes + decal
			var va := Vector3(cos(a), 0, sin(a))
			var vb := Vector3(cos(b), 0, sin(b))
			var q := [centre + va * r0 + Vector3(0, y0, 0), centre + vb * r0 + Vector3(0, y0, 0),
					centre + vb * r1 + Vector3(0, y1, 0), centre + va * r1 + Vector3(0, y1, 0)]
			var vers := ((va + vb).normalized() * (y1 - y0) + Vector3(0, r0 - r1, 0)).normalized()
			ou.triangle(q[0], q[1], q[2], vers, col, va, vb, vb, z, z, z, code)
			if r1 > 0.01:
				ou.triangle(q[0], q[2], q[3], vers, col, va, vb, va, z, z, z, code)
			if solide:
				solides.append_array([q[0], q[1], q[2], q[0], q[2], q[3]])


func ecrire(texte: String, x: float, y: float, z: float, haut: float, col: Color, portee := 160.0) -> void:
	var l := Label3D.new()
	l.text = texte
	l.font = preload("res://polices/titres.ttf")
	l.font_size = 72
	l.pixel_size = haut / 72.0
	l.modulate = col
	l.outline_size = 8
	l.outline_modulate = Color(0.16, 0.08, 0.05)
	l.double_sided = false
	l.visibility_range_end = portee
	l.position = p(x, y, z)
	l.rotation.y = atan2(n.x, n.z)
	l.add_to_group("ecriteaux")   # peint sur le mur : il ne s'efface pas quand on cause devant
	textes.append(l)


# --- La cathédrale Saint-Maurice : la galerie du parvis, la grande baie, les huit chevaliers, les tours --------

const DEVANT := Vector2(-0.717, -0.698)
const TOURS_CATHEDRALE: Array[Vector2] = [Vector2(44.94, -28.77), Vector2(58.90, -43.23)]


func cathedrale() -> void:
	var axe := Vector3(48.10, 28.65625, -39.63)      # le milieu entre les deux tours, dans l'axe du portail
	repere(axe, DEVANT)
	_galerie_du_parvis(7.33)
	# La grande baie, sous son archivolte, dans un parement qui cache les fenêtres peintes.
	var baie_haute := [0.0, 12.4, 6.0, 5.0, 10.0, true]
	var c := mur_perce(t, -5.6, 5.6, 10.6, 25.7, 0.62, [baie_haute], PIERRE)[0]
	fond(t, 0.0, 12.4, c, 0.08, PIERRE, VITRAIL)
	moulure(t, 0.0, 12.4, c, 0.34, 0.08, 0.86, PIERRE_CLAIRE)
	moulure(t, 0.0, 12.4, arcade(7.1, 5.0, 10.7, true), 0.34, 0.5, 1.05, PIERRE)
	bloc(t, 0.0, 12.0, 7.8, 0.4, 0.0, 1.15, PIERRE_CLAIRE)
	for x in [-1.5, 0.0, 1.5]:
		bloc(t, x, 12.4, 0.2, 6.2 if x == 0.0 else 5.4, 0.08, 0.40, PIERRE_CLAIRE)
	for x in [-1.5, 1.5]:
		moulure(t, x, 17.0, arcade(2.8, 0.6, 2.9, true, 5), 0.16, 0.08, 0.40, PIERRE_CLAIRE)
	moulure(t, 0.0, 20.3, cercle(0.86), 0.16, 0.08, 0.42, PIERRE_CLAIRE)
	for i in 6:
		var a := TAU * i / 6.0 + PI / 6.0
		poutre(fin, 0.0, 20.3, cos(a) * 0.86, 20.3 + sin(a) * 0.86, 0.10, 0.08, 0.34, PIERRE_CLAIRE)
	for cote in [-1.0, 1.0]:
		moulure(t, cote * 4.75, 13.2, arcade(0.9, 6.6, 7.7, true, 4), 0.20, 0.55, 0.86, PIERRE_CLAIRE)
		fond(t, cote * 4.75, 13.2, arcade(0.9, 6.6, 7.7, true, 4), 0.64, PIERRE.darkened(0.45))
	bloc(t, -1.0, 25.35, 25.9, 1.0, 0.0, 1.02, PIERRE_CLAIRE)
	for k in 32:
		bloc(fin, -13.6 + 0.81 * k, 25.0, 0.3, 0.36, 0.0, 0.8, PIERRE)
	# Saint Maurice et ses compagnons : huit chevaliers dans leurs niches, au pied de la tour centrale.
	bloc(t, 0.0, 25.8, 11.0, 7.0, -2.6, -0.1, PIERRE, true)
	var niches := []
	for k in 8:
		niches.append([-4.76 + 1.36 * k, 27.0, 1.06, 3.3, 4.3, true])
	var courbes := mur_perce(t, -5.5, 5.5, 26.2, 32.4, 0.42, niches, PIERRE)
	for k in 8:
		fond(t, niches[k][0], 27.0, courbes[k], -0.08, CREUX)
		moulure(t, niches[k][0], 27.0, courbes[k], 0.13, -0.08, 0.58, PIERRE_CLAIRE)
		statue(t, p(niches[k][0], 27.0, 0.26), 2.9, PIERRE_CLAIRE, 1)
	bloc(t, 0.0, 32.3, 11.2, 0.55, -2.6, 0.8, PIERRE_CLAIRE, true)
	balustrade(t, -5.4, 5.4, 32.85, 0.5, PIERRE_CLAIRE)
	# La tour centrale, à pans, sa coupole et son lanternon.
	var pied := axe - n * 6.4
	a_pans(t, pied, 8, [[26.0, 4.5], [42.6, 4.5]], PIERRE, PI / 8.0)
	a_pans(t, pied, 8, [[36.0, 4.5], [36.0, 4.9], [36.5, 4.9], [36.5, 4.5]], PIERRE_CLAIRE, PI / 8.0)
	a_pans(t, pied, 8, [[42.5, 4.5], [42.7, 5.1], [43.3, 5.1], [43.3, 4.2], [44.6, 4.0], [46.2, 3.2], [47.3, 2.0], [47.7, 1.2]], ARDOISE, PI / 8.0, Vector2(32, 0))
	a_pans(t, pied, 8, [[47.6, 1.25], [50.6, 1.25]], PIERRE_CLAIRE, PI / 8.0)
	a_pans(t, pied, 8, [[50.6, 1.25], [50.7, 1.6], [51.0, 1.6], [51.8, 1.2], [52.8, 0.5], [54.4, 0.0]], ARDOISE, PI / 8.0, Vector2(32, 0))
	t.boule(pied + Vector3(0, 54.6, 0), Vector3(0.3, 0.3, 0.3), DORE, 8, 5)
	for k in 8:
		var a := TAU * k / 8.0 + PI / 4.0
		var d := Vector2(cos(a), sin(a))
		repere(pied + Vector3(d.x, 0, d.y) * 4.5 * cos(PI / 8.0), d)
		baie(0.0, 37.6, 1.7, 3.0, 4.4)
		repere(pied + Vector3(d.x, 0, d.y) * 1.25 * cos(PI / 8.0), d)
		fond(t, 0.0, 48.1, arcade(0.6, 1.4, 1.9, false, 4), 0.02, CREUX)
	for tour in TOURS_CATHEDRALE:
		_tour(tour, axe.y)
	_flancs_de_la_nef()


## La galerie du parvis : cinq arcades, le grand portail et ses voussures au milieu.
func _galerie_du_parvis(z: float) -> void:
	var baies := [[-9.1, 0.0, 2.4, 4.9, 7.4, true], [-5.6, 0.0, 2.4, 4.9, 7.4, true], [0.0, 0.0, 6.3, 5.4, 9.2, true],
			[5.6, 0.0, 2.4, 4.9, 7.4, true], [8.35, 0.0, 1.9, 4.9, 7.4, true]]
	var courbes := mur_perce(t, -11.0, 9.88, -1.6, 10.3, z + 0.42, baies, PIERRE)
	for k in 5:
		var b: Array = baies[k]
		if k != 2:
			fond(t, b[0], 0.0, courbes[k], z + 0.05, PIERRE, VITRAIL)
			moulure(t, b[0], 0.0, courbes[k], 0.26, z + 0.05, z + 0.62, PIERRE_CLAIRE)
			bloc(t, b[0], -1.6, b[2] + 0.5, 2.5, z, z + 0.60, PIERRE)
			bloc(t, b[0], 0.9, 0.16, 5.4, z + 0.05, z + 0.34, PIERRE_CLAIRE)
	# Les voussures s'emboîtent, de plus en plus larges vers le parvis ; des statues dans les ébrasements.
	for k in 3:
		moulure(t, 0.0, 0.0, arcade(5.9 + 0.80 * k, 5.4, 8.9 + 0.36 * k, true, 9), 0.38, z + 0.05, z + 0.55 + 0.32 * k, PIERRE_CLAIRE if k % 2 == 0 else PIERRE)
	_tympan(z + 0.34)
	for cote in [-1.0, 1.0]:
		for k in 2:
			var x: float = cote * (3.30 + 0.42 * k)
			bloc(t, x, -0.4, 0.42, 1.9, z + 0.4, z + 1.05 + 0.3 * k, PIERRE)
			statue(t, p(x, 1.5, z + 0.82 + 0.3 * k), 2.5, PIERRE_CLAIRE)
			bloc(t, x, 4.25, 0.5, 0.5, z + 0.4, z + 1.10 + 0.3 * k, PIERRE)
	bloc(t, -0.56, 10.2, 21.3, 0.42, z - 0.3, z + 0.92, PIERRE_CLAIRE)
	for k in 26:
		bloc(fin, -10.7 + 0.81 * k, 9.88, 0.3, 0.32, z + 0.4, z + 0.78, PIERRE)
	balustrade(t, -11.0, 9.88, 10.62, z + 0.6, PIERRE_CLAIRE)


## Le tympan : le Christ en majesté dans sa mandorle, entre les quatre figures ailées. Dessous, le linteau aux
## petits apôtres et le trumeau qui sépare les deux vantaux.
func _tympan(z: float) -> void:
	var c := arcade(5.3, 0.9, 4.0, true, 8)
	fond(t, 0.0, 4.75, c, z, PIERRE.darkened(0.16))
	bloc(t, 0.0, 4.35, 5.4, 0.85, z - 0.3, z + 0.22, PIERRE_CLAIRE)
	for k in 10:
		statue(fin, p(-2.25 + 0.5 * k, 4.42, z + 0.24), 0.70, PIERRE)
	var mandorle := PackedVector2Array()
	for i in 14:
		var a := -TAU * i / 12.0
		mandorle.append(Vector2(sin(a) * 0.72 * absf(sin(a)) ** 0.25, cos(a) * 1.15))
	moulure(t, 0.0, 6.75, mandorle, 0.10, z, z + 0.16, DORE)
	statue(t, p(0.0, 5.75, z + 0.12), 1.75, PIERRE_CLAIRE)
	t.boule(p(0.0, 7.29, z + 0.06), Vector3(0.26, 0.26, 0.26), DORE, 10, 5)
	for q in [Vector2(-1.35, 6.0), Vector2(1.35, 6.0), Vector2(-1.0, 7.3), Vector2(1.0, 7.3)]:
		t.boule(p(q.x, q.y, z + 0.08), Vector3(0.24, 0.30, 0.24), PIERRE_CLAIRE, 8, 5)
		for cote in [-1.0, 1.0]:
			poutre(t, q.x + cote * 0.12, q.y, q.x + cote * 0.46, q.y + 0.34, 0.20, z, z + 0.14, PIERRE_CLAIRE)
	bloc(t, 0.0, -0.3, 0.34, 4.7, z - 0.3, z + 0.30, PIERRE_CLAIRE)
	statue(t, p(0.0, 1.5, z + 0.42), 2.2, PIERRE_CLAIRE)
	bloc(t, 0.0, 0.9, 0.5, 0.6, z, z + 0.66, PIERRE)


## Une tour : contreforts d'angle, deux étages de baies jumelles, corniches, clochetons, crochets de la flèche.
func _tour(centre: Vector2, base: float) -> void:
	var c := Vector3(centre.x, base, centre.y)
	for k in 4:
		var d := DEVANT.rotated(PI / 2.0 * k)
		repere(c + Vector3(d.x, 0, d.y) * 4.47, d)
		for x in [-3.88, 3.88]:
			contrefort(t, x, 1.2, -1.2 if k == 0 else 6.0, [[22.0, 0.95], [36.4, 0.66], [47.2, 0.38]], PIERRE)
		for y in [26.6, 37.4]:
			bloc(t, 0.0, y, 9.2, 0.42, 0.0, 0.42, PIERRE_CLAIRE)
		for x in [-1.42, 1.42]:
			baie(x, 28.4, 1.7, 5.6, 7.4)
			baie(x, 39.2, 1.7, 5.6, 7.4)
		bloc(t, 0.0, 47.6, 9.9, 0.5, 0.0, 0.5, PIERRE)
		bloc(t, 0.0, 48.1, 10.5, 0.7, 0.0, 0.8, PIERRE_CLAIRE)
		bloc(t, 0.0, 48.8, 10.0, 0.7, 0.0, 0.55, PIERRE)
		# Une lucarne de pierre au pied de la flèche, sous son gâble.
		var ici := o
		repere(c + Vector3(d.x, 0, d.y) * 4.6, d)
		bloc(t, 0.0, 49.5, 1.9, 3.0, -1.0, 0.35, PIERRE)
		fond(t, 0.0, 49.8, arcade(1.0, 1.7, 2.5, true, 4), 0.38, CREUX)
		relief_plat(t, 0.0, 52.5, PackedVector2Array([Vector2(-1.15, 0), Vector2(1.15, 0), Vector2(0, 2.3)]), -1.4, 0.5, PIERRE_CLAIRE)
		repere(ici, d)
	for k in 4:
		var d := DEVANT.rotated(PI / 2.0 * k + PI / 4.0)
		var coin := c + Vector3(d.x, 0, d.y) * 6.25 + Vector3(0, 49.5, 0)
		repere(coin, DEVANT)
		bloc(t, 0.0, 0.0, 1.3, 2.6, -0.65, 0.65, PIERRE)
		bloc(t, 0.0, 2.6, 1.6, 0.25, -0.8, 0.8, PIERRE_CLAIRE)
		pyramide(t, coin + Vector3(0, 2.85, 0), 1.3, 4.2, PIERRE)
		t.boule(coin + Vector3(0, 7.1, 0), Vector3(0.2, 0.28, 0.2), PIERRE_CLAIRE, 6, 4)
	# La flèche monte de 78,16 à 103,66 : une arête de pierre et des crochets à chaque angle.
	var pied := Vector3(centre.x, 78.16, centre.y)
	var cime := Vector3(centre.x, 103.66, centre.y)
	for k in 8:
		var a := TAU * k / 8.0 + PI / 8.0
		var bas := pied + Vector3(cos(a), 0, sin(a)) * 5.58
		t.barre(bas, bas.lerp(cime, 0.97), 0.15, PIERRE, 4)
		for j in 9:
			var f := 0.08 + 0.098 * j
			fin.boule(bas.lerp(cime, f) + Vector3(cos(a), 0.4, sin(a)) * 0.18, Vector3(0.26, 0.2, 0.26), PIERRE_CLAIRE, 6, 3)


## Les contreforts de la nef et du chœur, entre les baies que dessine toon.gdshader (une travée : 4,60 m).
func _flancs_de_la_nef() -> void:
	var contour: Array = []
	for q in prismes:
		if String(q[0]) == "b" and int(q[6] if q.size() > 6 else 0) == 4 and float(q[3]) == 26.0 and absf(float(q[4][0][0]) - 58.0) < 0.6 and absf(float(q[4][0][1]) + 13.5) < 0.6:
			contour = q[4][0]
	var nb := contour.size() / 2
	for i in nb:
		var a := Vector2(contour[2 * i], contour[2 * i + 1])
		var b := Vector2(contour[2 * ((i + 1) % nb)], contour[2 * ((i + 1) % nb) + 1])
		var long := a.distance_to(b)
		var d := Vector2(b.y - a.y, a.x - b.x) / maxf(long, 0.01)
		if long < 9.2 or d.dot(DEVANT) > 0.9:
			continue
		var travees := floori(long / 4.6)
		for k in travees + 1:
			var q := a.lerp(b, ((long - travees * 4.6) * 0.5 + k * 4.6) / long)
			var sol := Relief.hauteur(q.x + d.x, q.y + d.y)
			if _occupe(q + d * 1.2):
				continue
			repere(Vector3(q.x, 28.65625, q.y), d)
			contrefort(t, 0.0, 0.85, sol - 28.65625 - 0.6, [[9.0, 1.05], [17.0, 0.75], [22.6, 0.45]], PIERRE)
			pyramide(t, p(0.0, 23.3, 0.22), 0.8, 2.6, PIERRE_CLAIRE)


## Vrai si un autre bâtiment occupe déjà cette place.
func _occupe(q: Vector2) -> bool:
	for pr in prismes:
		if String(pr[0]) != "b" or float(pr[3]) < 2.0:
			continue
		var c: Array = pr[4][0]
		if absf(float(c[0]) - q.x) > 90.0 or absf(float(c[1]) - q.y) > 90.0:
			continue
		if Geometry2D.is_point_in_polygon(q, _contour(pr)):
			return true
	return false


func _contour(pr: Array) -> PackedVector2Array:
	var res := PackedVector2Array()
	for i in range(0, pr[4][0].size(), 2):
		res.append(Vector2(pr[4][0][i], pr[4][0][i + 1]))
	return res


# --- Le Grand Théâtre : arcades, balcon, colonnes jumelées, fronton aux deux masques, dôme d'ardoise ------------

func theatre() -> void:
	repere(Vector3(287.0, 22.6875, -54.1), Vector2(0.68, -0.74))
	var portes := [[-4.3, 0.0, 2.7, 3.5, 4.85, false], [0.0, 0.0, 3.1, 3.6, 5.15, false], [4.3, 0.0, 2.7, 3.5, 4.85, false]]
	var c := mur_perce(t, -6.8, 6.8, -1.6, 6.2, 0.50, portes, PIERRE)
	for k in 3:
		var x: float = portes[k][0]
		fond(t, x, 0.0, c[k], 0.05, Color(0.13, 0.05, 0.05), Vector2.ZERO if k == 1 else VITRE)
		moulure(t, x, 0.0, c[k], 0.24, 0.05, 0.66, PIERRE_CLAIRE)
		relief_plat(t, x, float(portes[k][4]) - 0.1, PackedVector2Array([Vector2(-0.22, 0), Vector2(0.22, 0), Vector2(0.34, 0.75), Vector2(-0.34, 0.75)]), 0.4, 0.92, PIERRE_CLAIRE)
		if k != 1:
			bloc(t, x, 0.0, 0.12, 4.7, 0.05, 0.18, BOIS)
			bloc(t, x, 3.4, 2.7, 0.14, 0.05, 0.2, BOIS)
			bloc(t, x, 0.0, 2.7, 0.9, 0.05, 0.16, BOIS)
	for y in [1.05, 2.1, 3.15, 4.2, 5.25]:           # les refends du soubassement
		for q in [[-6.8, -5.9], [-2.7, -1.8], [1.8, 2.7], [5.9, 6.8]]:
			plaque(fin, q[0], q[1], y, y + 0.06, 0.515, PIERRE.darkened(0.45))
	# Le balcon, ses consoles et ses lanternes.
	bloc(t, 0.0, 6.2, 14.0, 0.45, 0.0, 1.6, PIERRE_CLAIRE, true)
	for x in [-6.3, -2.2, 2.2, 6.3]:
		relief_console(x, 5.0, 1.2, 1.35)
	balustrade(t, -6.9, 6.9, 6.65, 1.36, PIERRE_CLAIRE)
	for x in [-6.05, -2.1, 2.1, 6.05]:
		bloc(t, x, 6.65, 0.62, 1.1, 1.06, 1.62, PIERRE_CLAIRE)
		t.barre(p(x, 7.7, 1.34), p(x, 8.6, 1.34), 0.05, BRONZE, 5)
		t.boule(p(x, 8.8, 1.34), Vector3(0.26, 0.30, 0.26), LUEUR, 8, 6)
	# L'étage noble : trois grandes baies entre quatre paires de colonnes.
	var hautes := [[-4.1, 7.0, 2.5, 5.6, 6.85, false], [0.0, 7.0, 2.5, 5.6, 6.85, false], [4.1, 7.0, 2.5, 5.6, 6.85, false]]
	c = mur_perce(t, -6.8, 6.8, 6.2, 16.5, 0.36, hautes, PIERRE)
	for k in 3:
		var x: float = hautes[k][0]
		fond(t, x, 7.0, c[k], 0.04, PIERRE, VITRE)
		moulure(t, x, 7.0, c[k], 0.24, 0.04, 0.56, PIERRE_CLAIRE)
		bloc(t, x, 7.0, 0.10, 6.7, 0.04, 0.16, PIERRE_CLAIRE)
		for y in [8.6, 10.2, 11.8]:
			bloc(t, x, y, 2.5, 0.09, 0.04, 0.14, PIERRE_CLAIRE)
		bloc(t, x, 12.5, 2.5, 0.16, 0.04, 0.2, PIERRE_CLAIRE)
		# Une guirlande dorée au-dessus de chaque baie.
		for i in 9:
			var f := i / 8.0 * 2.0 - 1.0
			fin.boule(p(x + f * 1.05, 15.0 - 0.42 * (1.0 - f * f), 0.44), Vector3(0.13, 0.12, 0.12), DORE, 6, 4)
	for x in [-6.4, -5.72, -2.42, -1.74, 1.74, 2.42, 5.72, 6.4]:
		colonne(t, x, 6.65, 0.88, 0.27, 9.75, PIERRE_CLAIRE, true)
	# L'entablement et son nom.
	bloc(t, 0.0, 16.4, 13.9, 0.8, 0.0, 1.22, PIERRE, true)
	bloc(t, 0.0, 17.2, 13.8, 1.2, 0.0, 1.10, Color(0.20, 0.03, 0.045), true)
	ecrire("GRAND THÉÂTRE", 0.0, 17.8, 1.13, 1.0, Color(1.0, 0.80, 0.42))
	bloc(t, 0.0, 18.4, 14.3, 0.32, 0.0, 1.36, PIERRE, true)
	bloc(t, 0.0, 18.72, 14.7, 0.28, 0.0, 1.5, PIERRE_CLAIRE, true)
	for k in 24:
		bloc(fin, -6.9 + 0.6 * k, 18.12, 0.26, 0.28, 1.05, 1.26, PIERRE_CLAIRE)
	# L'attique : œils-de-bœuf, pilastres, quatre muses debout sur la corniche.
	bloc(t, 0.0, 19.0, 13.6, 5.2, 0.0, 0.5, PIERRE, true)
	for x in [-4.1, 0.0, 4.1]:
		fond(t, x, 21.6, cercle(0.92), 0.52, PIERRE, VITRE)
		moulure(t, x, 21.6, cercle(0.92), 0.26, 0.45, 0.84, PIERRE_CLAIRE)
		bloc(t, x, 20.68, 0.08, 1.84, 0.5, 0.6, PIERRE_CLAIRE)
		bloc(t, x, 21.56, 1.84, 0.08, 0.5, 0.6, PIERRE_CLAIRE)
	for x in [-6.2, -2.05, 2.05, 6.2]:
		bloc(t, x, 19.0, 0.95, 5.2, 0.4, 0.74, PIERRE_CLAIRE)
		bloc(t, x, 19.0, 0.8, 0.5, 0.7, 1.36, PIERRE_CLAIRE)
		statue(t, p(x, 19.5, 1.04), 3.0, PIERRE_CLAIRE)
	# Le fronton : la Comédie rit, la Tragédie non.
	bloc(t, 0.0, 24.2, 14.5, 0.42, -0.6, 1.2, PIERRE_CLAIRE, true)
	relief_plat(t, 0.0, 24.6, PackedVector2Array([Vector2(-7.1, 0), Vector2(7.1, 0), Vector2(0, 3.7)]), -0.6, 0.62, PIERRE, true)
	poutre(t, -7.4, 24.7, 0.0, 28.5, 0.46, 0.4, 1.15, PIERRE_CLAIRE)
	poutre(t, 0.0, 28.5, 7.4, 24.7, 0.46, 0.4, 1.15, PIERRE_CLAIRE)
	for cote in [-1.0, 1.0]:
		masque(cote * 1.05, 26.0, 0.66, cote < 0.0)
	statue(t, p(0.0, 28.5, 0.5), 3.0, DORE)
	for cote in [-1.0, 1.0]:                          # la lyre d'Apollon
		t.barre(p(cote * 0.30, 29.9, 1.0), p(cote * 0.52, 31.2, 1.0), 0.07, DORE, 5)
	t.barre(p(-0.52, 31.0, 1.0), p(0.52, 31.0, 1.0), 0.05, DORE, 5)
	# Le dôme carré, son lanternon et sa boule dorée.
	var pied := o - n * 9.0
	var carre := PI / 4.0 + atan2(n.z, n.x)
	a_pans(t, pied, 4, [[28.0, 8.6], [30.6, 8.6]], PIERRE, carre)
	a_pans(t, pied, 4, [[30.5, 8.6], [30.7, 9.2], [31.1, 9.2]], PIERRE_CLAIRE, carre)
	a_pans(t, pied, 4, [[31.1, 8.9], [32.8, 8.6], [34.6, 7.8], [36.2, 6.4], [37.4, 4.6], [38.0, 3.0]], ARDOISE, carre, Vector2(32, 0))
	a_pans(t, pied, 4, [[38.0, 3.0], [38.1, 3.3], [38.5, 3.3], [38.5, 0.0]], PIERRE_CLAIRE, carre)
	a_pans(t, pied, 8, [[38.5, 1.5], [41.2, 1.5]], PIERRE_CLAIRE, PI / 8.0)
	a_pans(t, pied, 8, [[41.2, 1.8], [41.6, 1.8], [42.4, 1.5], [43.2, 0.7], [44.2, 0.0]], ARDOISE, PI / 8.0, Vector2(32, 0))
	t.boule(pied + Vector3(0, 44.4, 0), Vector3(0.38, 0.38, 0.38), DORE, 8, 6)
	for k in 4:
		var d := Vector2(n.x, n.z).rotated(PI / 2.0 * k)
		var ici := o
		var dehors := n
		repere(pied + Vector3(d.x, 0, d.y) * 5.9, d)
		moulure(t, 0.0, 33.4, cercle(0.95), 0.34, -1.2, 0.72, PIERRE_CLAIRE)
		fond(t, 0.0, 33.4, cercle(0.95), 0.42, PIERRE, VITRE)
		repere(ici, Vector2(dehors.x, dehors.z))
	# Les ailes : pilastres, bandeau et entablement dans le prolongement du corps central.
	for aile in [[11.5, 9.35, -0.74], [-11.85, 8.5, -0.80]]:
		var x: float = aile[0]
		var l: float = aile[1]
		var z: float = aile[2]
		for cote in [-1.0, 1.0]:
			bloc(t, x + cote * (l * 0.5 - 0.5), -1.6, 0.95, 18.0, z, z + 0.42, PIERRE_CLAIRE)
		bloc(t, x, 6.2, l, 0.45, z, z + 0.55, PIERRE_CLAIRE)
		bloc(t, x, 16.4, l, 0.8, z, z + 0.50, PIERRE)
		bloc(t, x, 17.2, l, 1.2, z, z + 0.42, PIERRE)
		bloc(t, x, 18.4, l + 0.3, 0.6, z, z + 0.80, PIERRE_CLAIRE)
		bloc(t, x, 27.2, l + 0.2, 0.8, z, z + 0.62, PIERRE_CLAIRE)


func relief_console(x: float, y: float, haut: float, sort: float) -> void:
	for k in 3:
		bloc(t, x, y + haut * k / 3.0, 0.62, haut / 3.0 + 0.01, 0.3, 0.5 + (sort - 0.5) * (k + 1) / 3.0, PIERRE_CLAIRE)


## Un masque de théâtre doré, qui rit ou qui pleure.
func masque(x: float, y: float, taille: float, rit: bool) -> void:
	t.boule(p(x, y, 0.62), Vector3(taille * 0.78, taille, taille * 0.78) if absf(n.x) > 2.0 else Vector3(taille * 0.7, taille, taille * 0.7), DORE, 12, 8)
	var z := 0.62 + taille * 0.72
	for cote in [-1.0, 1.0]:
		var pente := -0.10 if rit else 0.12
		poutre(t, x + cote * taille * 0.14, y + taille * 0.24 - pente * taille * 0.4, x + cote * taille * 0.46, y + taille * 0.24 + pente * taille, taille * 0.17, z - 0.2, z, CREUX)
	var bouche := PackedVector2Array()
	for i in 7:
		var f := i / 6.0 * 2.0 - 1.0
		bouche.append(Vector2(f * taille * 0.42, (f * f - 0.5) * taille * 0.26 * (1.0 if rit else -1.0)))
	for i in 6:
		poutre(t, x + bouche[i].x, y - taille * 0.36 + bouche[i].y, x + bouche[i + 1].x, y - taille * 0.36 + bouche[i + 1].y, taille * 0.18, z - 0.2, z, CREUX)


# --- Le château : le talus des dix-sept tours, les deux portes, leurs herses et leurs bannières ----------------

const SCHISTE_CHATEAU := 0x6B5D63


func chateau() -> void:
	var muraille := Tas.couleur(SCHISTE_CHATEAU, true)
	t.niveau = 18.0
	fin.niveau = 18.0
	var murs: Array[PackedVector2Array] = []
	for pr in prismes:
		if int(pr[1]) == SCHISTE_CHATEAU and float(pr[3]) == 30.0:
			murs.append(_contour(pr))
	for q in TOURS:
		_talus(Vector2(q[0], q[1]), q[2], muraille, murs)
	for q in PORTES_CHATEAU:
		_porte_fortifiee(Vector2(q[0], q[1]), Vector2(q[2], q[3]).normalized(), q[4])


## Le pied d'une tour s'évase vers les douves. Du côté de la cour, le sol est plus haut : pas de talus.
func _talus(c: Vector2, rayon: float, col: Color, murs: Array[PackedVector2Array]) -> void:
	const PANS := 24
	var sols := PackedFloat32Array()
	var bas := INF
	for i in PANS:
		var d := Vector2.from_angle(TAU * i / PANS)
		sols.append(Relief.hauteur(c.x + d.x * (rayon + 1.6), c.y + d.y * (rayon + 1.6)))
		bas = minf(bas, sols[i])
	var haut := bas + 7.5
	var garde: Array[bool] = []
	for i in PANS:
		var vers := Vector2.from_angle(TAU * (i + 0.5) / PANS)
		var pied_talus := c + vers * (rayon + 1.2)
		var paroi := c + vers * (rayon - 0.8)
		# Rien devant une porte, ni sous un mur voisin, ni du côté de la cour, où la muraille est droite.
		garde.append(maxf(sols[i], sols[(i + 1) % PANS]) <= haut - 0.9
				and not PORTES_CHATEAU.any(func(q: Array) -> bool: return pied_talus.distance_to(Vector2(q[0], q[1])) < 4.6)
				and not murs.any(func(m: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(pied_talus, m))
				and murs.any(func(m: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(paroi, m)))
	var zero := Vector3.ZERO
	for i in PANS:
		if not garde[i]:
			continue
		var coins: Array[Vector3] = []
		var dirs: Array[Vector3] = []
		for k in [i, (i + 1) % PANS]:
			var d := Vector2.from_angle(TAU * k / PANS)
			var pied := sols[k] - 0.8
			var large := rayon + (haut - pied) * 0.25
			dirs.append(Vector3(d.x, 0.24, d.y).normalized())
			coins.append(Vector3(c.x + d.x * large, pied, c.y + d.y * large))
			coins.append(Vector3(c.x + d.x * (rayon - 0.05), haut, c.y + d.y * (rayon - 0.05)))
		var face := (dirs[0] + dirs[1]).normalized()
		t.triangle(coins[0], coins[2], coins[3], face, col, dirs[0], dirs[1], zero)
		t.triangle(coins[0], coins[3], coins[1], face, col, dirs[0], zero, zero)
		solides.append_array([coins[0], coins[2], coins[3], coins[0], coins[3], coins[1]])
		# Là où le talus s'arrête, sa tranche.
		for bout in 2:
			if garde[posmod(i - 1 + 2 * bout, PANS)]:
				continue
			var d := Vector2.from_angle(TAU * (i + bout) / PANS)
			var bas_ici := coins[2 * bout]
			var creux := Vector3(c.x + d.x * (rayon - 0.6), bas_ici.y, c.y + d.y * (rayon - 0.6))
			t.triangle(bas_ici, coins[2 * bout + 1], creux, Vector3(-d.y, 0, d.x) * (1.0 if bout else -1.0), col, zero, zero, zero)


## Une porte de la forteresse : l'arc clavé, la herse levée (ou les vantaux clos), les armes d'Anjou et deux
## bannières.
func _porte_fortifiee(ou: Vector2, dehors: Vector2, ouverte: bool) -> void:
	var sol := Relief.hauteur(ou.x + dehors.x * 0.5, ou.y + dehors.y * 0.5)
	repere(Vector3(ou.x, sol, ou.y), dehors)
	t.niveau = 18.0
	fin.niveau = 18.0
	var c := arcade(3.7, 3.1, 5.2, true, 6)
	var large := 5.6
	var haut := 14.0 if ouverte else 6.6
	for cote in [-1.0, 1.0]:
		bloc(t, cote * (3.7 + large) * 0.25, -1.5, (large - 3.7) * 0.5, haut + 1.5, -0.9, 0.42, PIERRE, true)
	ecoincons(t, 0.0, 0.0, c, haut, 0.42, PIERRE)
	if ouverte:                                         # l'arc se voit aussi du passage
		repere(o - n * 0.9, -dehors)
		ecoincons(t, 0.0, 0.0, c, haut, 0.0, PIERRE)
		repere(o - n * 0.9, dehors)
	else:
		fond(t, 0.0, 0.0, c, 0.06, Color(0.20, 0.09, 0.045))
		for x in [-1.2, -0.4, 0.4, 1.2]:
			bloc(t, x, 0.0, 0.05, 4.4 if absf(x) < 1.0 else 3.7, 0.06, 0.09, BOIS)
		bloc(t, 0.0, 0.0, 0.10, 5.0, 0.06, 0.16, CREUX)
		for y in [0.8, 2.2, 3.4]:
			bloc(t, 0.0, y, 3.5, 0.16, 0.06, 0.15, CREUX)
			for k in 8:
				fin.boule(p(-1.55 + 0.443 * k, y + 0.08, 0.16), Vector3(0.05, 0.05, 0.05), Color(0.2, 0.2, 0.23), 5, 3)
	moulure(t, 0.0, 0.0, c, 0.62, -0.9, 0.80, PIERRE_CLAIRE)
	var fer := Color(0.045, 0.045, 0.06)
	for k in 7 if ouverte else 0:                       # la herse, à demi relevée
		var x := -1.5 + 0.5 * k
		bloc(t, x, 3.3, 0.09, 2.2, -0.45, -0.36, fer)
		pyramide(t, p(x, 3.3, -0.405), 0.12, -0.3, fer)
	for k in 3 if ouverte else 0:
		bloc(t, 0.0, 3.6 + 0.6 * k, 3.6, 0.09, -0.44, -0.35, fer)
	# Le blason : d'azur à trois lis d'or, bordé de gueules.
	var ecu := PackedVector2Array([Vector2(0, -1.15), Vector2(0.62, -0.62), Vector2(0.95, 0.15), Vector2(0.95, 1.1), Vector2(-0.95, 1.1), Vector2(-0.95, 0.15), Vector2(-0.62, -0.62)])
	relief_plat(t, 0.0, 7.6, ecu, 0.0, 0.72, Color(0.42, 0.03, 0.04))
	var champ := PackedVector2Array()
	for q in ecu:
		champ.append(q * 0.78)
	relief_plat(t, 0.0, 7.62, champ, 0.5, 0.82, Color(0.03, 0.08, 0.36))
	for q in [Vector2(-0.34, 0.42), Vector2(0.34, 0.42), Vector2(0.0, -0.28)]:
		lis(q.x, 7.62 + q.y, 0.84, 0.30)
	for cote in [-1.0, 1.0]:
		banniere(cote * (1.95 if ouverte else 4.2), 12.6 if ouverte else 9.0, 1.15, 5.2, 0.95)


func lis(x: float, y: float, z: float, taille: float) -> void:
	poutre(t, x, y - taille * 0.55, x, y + taille * 0.75, taille * 0.34, z - 0.04, z, DORE)
	for cote in [-1.0, 1.0]:
		poutre(t, x + cote * taille * 0.10, y - taille * 0.1, x + cote * taille * 0.52, y + taille * 0.42, taille * 0.22, z - 0.04, z, DORE)
	poutre(t, x - taille * 0.42, y - taille * 0.08, x + taille * 0.42, y - taille * 0.08, taille * 0.16, z - 0.04, z + 0.01, DORE)


## Une bannière à deux pointes, rouge et or, pendue à sa hampe.
func banniere(x: float, y: float, large: float, haut: float, z: float) -> void:
	t.barre(p(x - large * 0.62, y, z), p(x + large * 0.62, y, z), 0.05, DORE, 5)
	t.barre(p(x, y, 0.0), p(x, y, z), 0.05, BOIS, 5)
	var rouge := Color(0.32, 0.018, 0.035)
	var d := large * 0.5
	for dos in [1.0, -1.0]:
		var nn: Vector3 = n * float(dos)
		var zero := Vector3.ZERO
		var q := [p(x - d, y, z), p(x + d, y, z), p(x + d, y - haut, z), p(x, y - haut * 0.84, z), p(x - d, y - haut, z)]
		t.triangle(q[0], q[1], q[3], nn, rouge, zero, zero, zero)
		t.triangle(q[1], q[2], q[3], nn, rouge, zero, zero, zero)
		t.triangle(q[0], q[3], q[4], nn, rouge, zero, zero, zero)
	for cote in [-1.0, 1.0]:
		poutre(t, x + cote * d * 0.86, y - haut * 0.90, x + cote * d * 0.86, y - 0.05, 0.10, z, z + 0.02, DORE)
	for k in 3:
		lis(x, y - haut * (0.18 + 0.23 * k), z + 0.05, large * 0.34)


# --- La Maison d'Adam : étages en encorbellement, pans de bois en losanges, deux pignons -----------------------

const ETAGES_ADAM := [[3.5, 6.5, 0.38], [6.5, 9.4, 0.62], [9.4, 12.3, 0.86]]


func adam() -> void:
	const BASE := 21.40625
	for mur in [[Vector2(164.2, -49.0), Vector2(180.8, -41.7), 14, 2], [Vector2(161.0, -47.7), Vector2(164.2, -49.0), 2, 0],
			[Vector2(180.8, -41.7), Vector2(178.3, -35.8), 5, 1]]:
		var a: Vector2 = mur[0]
		var b: Vector2 = mur[1]
		var d := Vector2(b.y - a.y, a.x - b.x).normalized()
		repere(Vector3((a.x + b.x) * 0.5, BASE, (a.y + b.y) * 0.5), d)
		_pan_de_bois(a.distance_to(b), mur[2], mur[3])
	# L'arbre de vie, au coin de la maison : Adam et Ève ont disparu à la Révolution, l'arbre est resté.
	var coin := Vector2(180.8, -41.7)
	repere(Vector3(coin.x, BASE, coin.y), Vector2(0.95, -0.55))
	t.barre(p(0, 0.3, 0.45), p(0, 3.6, 0.5), 0.16, BOIS, 7)
	for k in 9:
		var a := TAU * k / 9.0
		t.boule(p(cos(a) * 0.42, 3.55 + 0.5 * sin(k * 2.4), 0.55 + sin(a) * 0.35), Vector3(0.34, 0.30, 0.34), Color(0.12, 0.20, 0.06).lerp(DORE, 0.12 * (k % 3)), 7, 5)
	statue(t, p(0.62, 3.75, 0.95), 1.2, BOIS.lightened(0.25))
	statue(t, p(-0.62, 3.75, 0.95), 1.2, BOIS.lightened(0.25))


## Une façade à pans de bois, longue de `long` : `travees` panneaux, `pignons` pignons pointus par-dessus.
func _pan_de_bois(long: float, travees: int, pignons: int) -> void:
	var d := long * 0.5
	var pas := long / travees
	# Le rez-de-chaussée : piliers de chêne, vitrines à petits carreaux, une porte cloutée.
	bloc(t, 0.0, -1.6, long, 2.4, 0.0, 0.26, PIERRE.darkened(0.30), true)
	plaque(t, -d, d, 0.8, 3.5, 0.08, PIERRE, PETITS_CARREAUX)
	for i in travees + 1:
		var x := -d + pas * i
		if i % 2 == 0 or travees < 6:
			bloc(t, x, 0.0, 0.34, 3.5, 0.0, 0.34, BOIS)
			relief_plat(t, x, 2.9, PackedVector2Array([Vector2(-0.17, 0), Vector2(0.17, 0), Vector2(0.5, 0.6), Vector2(-0.5, 0.6)]), 0.0, 0.40, BOIS)
		else:
			bloc(t, x, 0.8, 0.12, 2.7, 0.0, 0.20, BOIS)
	for y in [1.7, 2.6]:
		bloc(t, 0.0, y, long, 0.08, 0.0, 0.18, BOIS)
	if travees > 6:
		bloc(t, -d + pas * 7.0, -0.2, pas * 1.6, 2.9, 0.0, 0.30, Color(0.24, 0.10, 0.05))
		for k in 12:
			fin.boule(p(-d + pas * 7.0 + (k % 3 - 1) * 0.5, 0.5 + 0.55 * (k / 3), 0.31), Vector3(0.05, 0.05, 0.05), Color(0.05, 0.05, 0.06), 5, 3)
	for e in ETAGES_ADAM.size():
		var y0: float = ETAGES_ADAM[e][0]
		var y1: float = ETAGES_ADAM[e][1]
		var z: float = ETAGES_ADAM[e][2]
		var l := long + z * 1.2
		bloc(t, 0.0, y0, l, y1 - y0, 0.0, z, TORCHIS, true)
		# Sablières, abouts de solives et consoles sculptées sous l'étage qui avance.
		poutre(t, -l * 0.5, y0 + 0.15, l * 0.5, y0 + 0.15, 0.34, z - 0.1, z + 0.16, BOIS)
		poutre(t, -l * 0.5, y1 - 0.12, l * 0.5, y1 - 0.12, 0.24, z - 0.1, z + 0.10, BOIS)
		for i in travees + 1:
			var x := (-d + pas * i) * l / long
			poutre(t, x, y0 + 0.3, x, y1 - 0.2, 0.24, z - 0.1, z + 0.12, BOIS)
			bloc(fin, x, y0 - 0.30, 0.22, 0.32, 0.0, z + 0.10, BOIS)
		for i in travees:
			var x := (-d + pas * (i + 0.5)) * l / long
			var milieu := (y0 + y1) * 0.5 + 0.02
			var h := (y1 - y0) * 0.5 - 0.28
			var demi := pas * 0.5 - 0.10
			if i % 3 == 1 and travees > 2 or travees <= 2 and i == 0:
				fenetre_a_carreaux(x, milieu + 0.12, demi * 1.45, h * 1.42, z)
				poutre(t, x - demi, y0 + 0.62, x + demi, y0 + 0.62, 0.14, z - 0.1, z + 0.10, BOIS)
			else:
				# Le losange qui fait la célébrité de la maison, et sa croix au milieu.
				poutre(t, x, milieu - h, x + demi, milieu, 0.15, z - 0.05, z + 0.08, BOIS)
				poutre(t, x + demi, milieu, x, milieu + h, 0.15, z - 0.05, z + 0.08, BOIS)
				poutre(t, x, milieu + h, x - demi, milieu, 0.15, z - 0.05, z + 0.08, BOIS)
				poutre(t, x - demi, milieu, x, milieu - h, 0.15, z - 0.05, z + 0.08, BOIS)
				poutre(fin, x - demi, milieu, x + demi, milieu, 0.11, z - 0.05, z + 0.06, BOIS)
		for i in range(2, travees, 4):                # de petits personnages de bois montent la garde
			statue(fin, p((-d + pas * i) * l / long, y0 + 0.32, z + 0.22), 1.0, Color(0.36, 0.20, 0.10))
	if pignons == 0:
		return
	var z: float = 1.06
	var l := long + 1.2
	var large := l / pignons
	for k in pignons:
		var x := -l * 0.5 + large * (k + 0.5)
		var demi := large * 0.5
		var haut := minf(large * 0.92, 7.4)
		relief_plat(t, x, 12.3, PackedVector2Array([Vector2(-demi, 0), Vector2(demi, 0), Vector2(0, haut)]), -0.4, z, TORCHIS, true)
		poutre(t, x - demi, 12.45, x + demi, 12.45, 0.34, z - 0.1, z + 0.16, BOIS)
		poutre(t, x, 12.4, x, 12.3 + haut * 0.94, 0.24, z - 0.1, z + 0.12, BOIS)
		var nb := int(large / 1.35)
		for i in range(1, nb):
			var q := -demi + large * i / nb
			var cime := haut * (1.0 - absf(q) / demi)
			poutre(t, x + q, 12.4, x + q, 12.3 + cime - 0.2, 0.18, z - 0.1, z + 0.10, BOIS)
		for f in [0.34, 0.62]:
			poutre(t, x - demi * (1.0 - f), 12.3 + haut * f, x + demi * (1.0 - f), 12.3 + haut * f, 0.20, z - 0.1, z + 0.11, BOIS)
		for cote in [-1.0, 1.0]:
			fenetre_a_carreaux(x + cote * large * 0.14, 12.3 + haut * 0.18, large * 0.15, haut * 0.24, z)
			# La rive du toit et son versant d'ardoise, jusqu'au comble derrière.
			var bas := Vector2(x + float(cote) * (demi + 0.35), 12.3 - 0.35 * haut / demi)
			var sommet := Vector2(x, 12.3 + haut + 0.12)
			poutre(t, bas.x, bas.y, sommet.x, sommet.y, 0.34, z - 0.2, z + 0.42, BOIS)
			var q := [p(bas.x, bas.y + 0.18, z + 0.46), p(sommet.x, sommet.y + 0.18, z + 0.46), p(sommet.x, sommet.y + 0.18, -5.0), p(bas.x, bas.y + 0.18, -5.0)]
			var vers: Vector3 = (r * cote * haut + Vector3.UP * demi).normalized()
			var u := Vector2.ZERO
			t.triangle(q[0], q[1], q[2], vers, ARDOISE, n + r * cote, n + Vector3.UP, Vector3.UP, u, u, u, Vector2(32, 0))
			t.triangle(q[0], q[2], q[3], vers, ARDOISE, n + r * cote, Vector3.UP, r * cote, u, u, u, Vector2(32, 0))
			solides.append_array([q[0], q[1], q[2], q[0], q[2], q[3]])
		t.barre(p(x, 12.3 + haut, z + 0.3), p(x, 13.6 + haut, z + 0.3), 0.07, BOIS, 5)
		t.boule(p(x, 13.7 + haut, z + 0.3), Vector3(0.16, 0.2, 0.16), DORE, 6, 4)


## Une fenêtre ancienne : le cadre et la croisée ; les petits carreaux sont peints par toon.gdshader.
func fenetre_a_carreaux(x: float, y: float, large: float, haut: float, z: float) -> void:
	plaque(t, x - large * 0.5, x + large * 0.5, y - haut * 0.5, y + haut * 0.5, z + 0.02, PIERRE, PETITS_CARREAUX)
	for q in [[x, y - haut * 0.5 - 0.06, large + 0.24, 0.12], [x, y + haut * 0.5 - 0.06, large + 0.24, 0.12], [x, y + haut * 0.12, large, 0.08]]:
		bloc(t, q[0], q[1], q[2], q[3], z - 0.05, z + 0.14, BOIS)
	for c in [-0.5, 0.0, 0.5]:
		bloc(t, x + large * c, y - haut * 0.5, 0.10, haut, z - 0.05, z + 0.12, BOIS)
