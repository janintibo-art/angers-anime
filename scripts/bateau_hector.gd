extends Node3D
## La Belle Ligérienne, au bout de la cale pavée des Ponts-de-Cé : départ imminent, depuis trente ans. Après la grande
## soirée d'Hector (logis.gd), elle est amarrée douze mètres plus loin, et c'est le plus beau voyage de sa vie.
## On monte à bord par la porte d'interieurs.gd ; ici, tout est pour les yeux : l'échelle, le ponton, la toue et son linge.

const Seuils := preload("res://scripts/seuils.gd")
const QUAI := Vector3(2350.186, 0.1, 5333.852)       # le pied du mur du quai, à fleur d'eau
const DEHORS := Vector2(-0.0317, 0.9995)             # du quai vers le large
const PLACE := Vector2(2.2, 3.55)                    # le milieu du bateau : le long du quai, puis vers le large
const VOYAGE := 12.0
const HAUT := 5.06                                   # le bout de la cale, au-dessus de l'eau
## Les membrures : x, demi-largeur au plat-bord, puis au fond, altitude du fond, puis du plat-bord.
const MEMBRURES := [[-8.2, 1.55, 1.20, 0.22, 1.05], [-6.9, 1.98, 1.62, -0.18, 0.92], [-5.0, 2.22, 1.88, -0.34, 0.84], [-1.5, 2.30, 1.98, -0.36, 0.80],
		[2.0, 2.28, 1.94, -0.34, 0.82], [4.6, 2.06, 1.70, -0.22, 0.90], [6.3, 1.68, 1.34, 0.08, 1.06], [7.5, 1.26, 0.98, 0.50, 1.28], [8.5, 0.84, 0.66, 0.98, 1.55]]
const CABINE := [Vector2(-5.4, -1.80), Vector2(2.4, -1.80), Vector2(4.3, -0.92), Vector2(4.3, 0.92), Vector2(2.4, 1.80), Vector2(-5.4, 1.80)]
const PLANCHER := 0.48
const PLAFOND := 2.62
const MAT := Vector3(5.5, 0.0, 0.0)

var m: Seuils              # les outils de seuils.gd
var girouette: Node3D
var planche: Node3D
var ecriteaux: Array[Node3D] = []
var _t := 0.0

var bois: Color
var marine: Color
var creme: Color
var laiton: Color
var corde: Color


static func poser(racine: Node3D) -> void:
	var b := new()
	b.name = "BelleLigerienne"
	b.add_to_group("bateau_d_hector")
	racine.add_child(b)
	b._construire(racine)
	b.amarrer(false)


## À quai, ou douze mètres plus loin.
func amarrer(loin: bool) -> void:
	var dx := PLACE.x - (VOYAGE if loin else 0.0)
	var vers := Vector3(DEHORS.x, 0, DEHORS.y)
	position = QUAI + Vector3.UP.cross(vers) * dx + vers * PLACE.y
	rotation = Vector3(0, atan2(vers.x, vers.z), 0)
	planche.visible = loin
	ecriteaux[0].visible = not loin
	ecriteaux[1].visible = loin


## Trois fois rien : la Loire respire.
func _process(delta: float) -> void:
	_t += delta
	rotation.x = 0.011 * sin(_t * 0.74)
	rotation.z = 0.0035 * sin(_t * 0.51 + 1.0)
	position.y = QUAI.y + 0.025 * sin(_t * 0.93)
	girouette.rotation.y = 0.9 + 0.35 * sin(_t * 0.6) + 0.12 * sin(_t * 2.3)


func _construire(racine: Node3D) -> void:
	bois = Seuils.ton(Color(0.60, 0.42, 0.27))
	marine = Seuils.ton(Color(0.18, 0.31, 0.47))
	creme = Seuils.ton(Color(0.94, 0.90, 0.80))
	laiton = Seuils.ton(Color(0.86, 0.66, 0.28))
	corde = Seuils.ton(Color(0.80, 0.70, 0.48))
	m = Seuils.outils(Vector3.ZERO, Vector2(0, 1))
	_coque()
	_cabine()
	m.repere(Vector3.ZERO, Vector2(0, 1))
	_toit()
	_greement()
	_amarres()
	m.poser_tout(self, "Toue", 120.0)
	_girouette()
	_quai(racine)


# --- La toue ----------------------------------------------------------------------------------------------------------

func _demi_largeur(q: Array, y: float) -> float:
	return lerpf(q[2], q[1], clampf((y - float(q[3])) / (float(q[4]) - float(q[3])), 0.0, 1.0))


func _coque() -> void:
	var teintes := [Seuils.ton(Color(0.24, 0.36, 0.20)), Seuils.ton(Color(0.23, 0.16, 0.13)), marine]      # la mousse, le goudron, la peinture
	var rangs := []
	for q in MEMBRURES:
		rangs.append([q[3], clampf(0.13, q[3], q[4]), float(q[4]) - 0.32, q[4]])
	for c: float in [-1.0, 1.0]:
		for i in MEMBRURES.size() - 1:
			var a: Array = MEMBRURES[i]
			var b: Array = MEMBRURES[i + 1]
			var na := _dehors_de_la_coque(i, c)
			var nb := _dehors_de_la_coque(i + 1, c)
			for k in 3:
				var q := []
				for e in [[a, na, rangs[i][k]], [b, nb, rangs[i + 1][k]], [b, nb, rangs[i + 1][k + 1]], [a, na, rangs[i][k + 1]]]:
					q.append([Vector3(e[0][0], e[2], c * _demi_largeur(e[0], e[2])), e[1]])
				m.t._tri_lisse(q[0], q[1], q[2], teintes[k])
				m.t._tri_lisse(q[0], q[2], q[3], teintes[k])
			# Le plat-bord, la paroi du dedans, et le pont, planche à planche.
			var ga := Vector3(a[0], a[4], c * float(a[1]))
			var gb := Vector3(b[0], b[4], c * float(b[1]))
			m.t.barre(ga, gb, 0.065, creme, 6)
			var da := float(a[4]) - 0.36
			var db := float(b[4]) - 0.36
			var la := _demi_largeur(a, da) - 0.05
			var lb := _demi_largeur(b, db) - 0.05
			var dedans := Vector3(0, 0, -c)
			var pa := Vector3(a[0], da, c * la)
			var pb := Vector3(b[0], db, c * lb)
			m.t.triangle(ga, gb, pb, dedans, bois.darkened(0.15), Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
			m.t.triangle(ga, pb, pa, dedans, bois.darkened(0.15), Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
			for k in 4:
				var f0 := k / 4.0
				var f1 := (k + 1) / 4.0
				var q0 := Vector3(a[0], da, c * la * f0)
				var q1 := Vector3(b[0], db, c * lb * f0)
				var q2 := Vector3(b[0], db, c * lb * f1)
				var q3 := Vector3(a[0], da, c * la * f1)
				var col := bois.lightened(0.05 * ((k + i) % 3))
				m.t.triangle(q0, q1, q2, Vector3.UP, col, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
				m.t.triangle(q0, q2, q3, Vector3.UP, col, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
	# L'avant et l'arrière sont coupés net.
	for i in [0, MEMBRURES.size() - 1]:
		var q: Array = MEMBRURES[i]
		var vers := Vector3(-1.0 if i == 0 else 1.0, 0, 0)
		for k in 3:
			var y0: float = rangs[i][k]
			var y1: float = rangs[i][k + 1]
			if y1 - y0 < 0.01:
				continue
			var a := Vector3(q[0], y0, -_demi_largeur(q, y0))
			var b := Vector3(q[0], y0, _demi_largeur(q, y0))
			var c := Vector3(q[0], y1, _demi_largeur(q, y1))
			var d := Vector3(q[0], y1, -_demi_largeur(q, y1))
			m.t.triangle(a, b, c, vers, teintes[k], vers, vers, vers)
			m.t.triangle(a, c, d, vers, teintes[k], vers, vers, vers)
		m.t.barre(Vector3(q[0], q[4], -float(q[1])), Vector3(q[0], q[4], q[1]), 0.065, creme, 6)
	# Le gouvernail, sa longue barre, et l'ancre, qui a pris racine.
	m.t.boite(Vector3(-8.72, 0.42, 0.0), Vector3(1.0, 1.25, 0.08), bois.darkened(0.2))
	m.t.barre(Vector3(-8.30, 1.05, 0.0), Vector3(-6.75, 1.50, 0.0), 0.045, bois, 7)
	for c in [-1.0, 1.0]:
		for x in [-7.3, 6.7]:
			var y := 0.55 if x < 0.0 else 0.75
			m.t.barre(Vector3(x, y, c * 1.10), Vector3(x, y + 0.72, c * 1.10), 0.065, bois.darkened(0.25), 8)
			m.t.barre(Vector3(x, y + 0.52, c * 1.10 - 0.16), Vector3(x, y + 0.52, c * 1.10 + 0.16), 0.030, bois.darkened(0.25), 6)
	for k in 30:
		var x: float = -7.0 + 13.0 * m._hasard(k)
		var c := -1.0 if k % 2 else 1.0
		m.fin.boule(Vector3(x, 0.05 + 0.06 * m._hasard(k + 40), c * (2.12 - 0.012 * x * x * (0.5 if x < 0.0 else 1.0))), Vector3(0.16, 0.07, 0.05), Seuils.ton(Color(0.36, 0.52, 0.24).lightened(0.10 * (k % 3))), 6, 3)


func _dehors_de_la_coque(i: int, c: float) -> Vector3:
	var a: Array = MEMBRURES[maxi(i - 1, 0)]
	var b: Array = MEMBRURES[mini(i + 1, MEMBRURES.size() - 1)]
	var q: Array = MEMBRURES[i]
	return Vector3(-(float(b[1]) - float(a[1])) / (float(b[0]) - float(a[0])), -(float(q[1]) - float(q[2])) / (float(q[4]) - float(q[3])), c).normalized()


func _cabine() -> void:
	var lueur := Seuils.ton(Color(1.0, 0.84, 0.54))
	lueur.a = 0.68
	for i in CABINE.size():
		var a: Vector2 = CABINE[i]
		var b: Vector2 = CABINE[(i + 1) % CABINE.size()]
		var d := (b - a).normalized()
		var dehors := Vector2(d.y, -d.x)
		var l := a.distance_to(b)
		var milieu := (a + b) * 0.5
		m.repere(Vector3(milieu.x, 0, milieu.y), dehors)
		m.plaque(m.t, -l * 0.5, l * 0.5, PLANCHER, 1.14, 0.0, marine)
		m.plaque(m.t, -l * 0.5, l * 0.5, 1.14, PLAFOND, 0.0, creme)
		m.bloc(m.t, 0.0, 1.10, l, 0.08, 0.0, 0.035, bois)
		m.bloc(m.t, -l * 0.5, PLANCHER, 0.10, PLAFOND - PLANCHER, -0.05, 0.05, bois)
		var hublots := []
		match i:
			0, 4:
				hublots = [-2.9, -0.6, 1.9]
			1, 3:
				hublots = [0.0]
			2:                                     # la grande vitre de la timonerie
				m.bloc(m.t, 0.0, 1.30, 1.56, 0.92, 0.0, 0.04, bois)
				m.plaque(m.t, -0.70, 0.70, 1.37, 2.15, 0.045, lueur)
				for x in [-0.235, 0.235]:
					m.bloc(m.fin, x, 1.37, 0.035, 0.78, 0.04, 0.065, bois)
			5:                                     # la porte, son œil rond, et la bouée qu'on n'a jamais lancée
				m.bloc(m.t, 0.0, PLANCHER, 1.08, 1.98, 0.0, 0.05, bois)
				m.bloc(m.t, 0.0, PLANCHER, 0.90, 1.90, 0.05, 0.075, marine.lightened(0.08))
				m.bloc(m.fin, 0.0, PLANCHER + 0.18, 0.62, 0.62, 0.075, 0.09, marine)
				m.fin.boule(m.p(0.34, PLANCHER + 0.95, 0.11), Vector3.ONE * 0.035, laiton, 7, 4)
				_hublot(0.0, 1.90, 0.17, lueur, 0.075)
				for k in 8:
					var g := TAU * k / 8.0
					var h := TAU * (k + 1) / 8.0
					m.fin.barre(m.p(1.20 + 0.25 * cos(g), 1.72 + 0.25 * sin(g), 0.08), m.p(1.20 + 0.25 * cos(h), 1.72 + 0.25 * sin(h), 0.08), 0.062, Seuils.ton(Color(0.86, 0.24, 0.20)) if k % 2 else creme, 7)
		for x in hublots:
			_hublot(x, 1.74, 0.20, lueur, 0.0)


func _hublot(x: float, y: float, rayon: float, lueur: Color, z: float) -> void:
	m.tour(m.fin, m.p(x, y, z), m.n, [Vector2(0.0, rayon + 0.055), Vector2(0.045, rayon + 0.055), Vector2(0.055, rayon), Vector2(0.015, rayon - 0.01)], laiton, 16)
	m.t.barre(m.p(x, y, z), m.p(x, y, z + 0.02), rayon, lueur, 16)


func _toit() -> void:
	var rouge := Seuils.ton(Color(0.66, 0.27, 0.21))
	var bandes := 8
	for k in bandes:
		var z0 := -1.98 + 3.96 * k / bandes
		var z1 := -1.98 + 3.96 * (k + 1) / bandes
		var a := Vector3(-5.62, _faitage(z0), z0)
		var b := Vector3(_bout_du_toit(z0), _faitage(z0), z0)
		var c := Vector3(_bout_du_toit(z1), _faitage(z1), z1)
		var d := Vector3(-5.62, _faitage(z1), z1)
		var vers := Vector3(0, 1, (z0 + z1) * 0.11).normalized()
		var col := rouge.lightened(0.05 * (k % 2))
		m.t.triangle(a, b, c, vers, col, Vector3.UP, Vector3.UP, Vector3.UP)
		m.t.triangle(a, c, d, vers, col, Vector3.UP, Vector3.UP, Vector3.UP)
	var bord := [Vector3(-5.62, PLAFOND, -1.98), Vector3(2.5, PLAFOND, -1.98), Vector3(4.55, PLAFOND + 0.13, -1.0), Vector3(4.55, PLAFOND + 0.13, 1.0), Vector3(2.5, PLAFOND, 1.98), Vector3(-5.62, PLAFOND, 1.98), Vector3(-5.62, PLAFOND, -1.98)]
	m.fil(m.t, bord, 0.055, creme, 6)
	# Son nom, en grand, sur le toit : vu du quai, on ne peut pas se tromper de bateau.
	m.repere(Vector3(-0.9, _faitage(-0.95) + 0.035, -0.95), Vector2(0, -1))
	var l: Label3D = m.ecrit("La Belle Ligérienne", 0.0, 0.0, 0.0, 6.0, 0.78, creme)
	l.rotation = Vector3(-PI / 2.0 + 0.10, PI, 0)
	l.visibility_range_end = 140.0
	m.repere(Vector3.ZERO, Vector2(0, 1))
	# Le tuyau du poêle, le lanterneau, le transat du capitaine.
	var fer: Color = Seuils.FER.lightened(0.12)
	m.t.barre(Vector3(-4.3, 2.6, 1.0), Vector3(-4.3, 3.62, 1.0), 0.075, fer, 9)
	m.tour(m.fin, Vector3(-4.3, 3.66, 1.0), Vector3.UP, [Vector2(0.0, 0.15), Vector2(0.10, 0.02), Vector2(0.11, 0.0)], fer, 10)
	var clair := Seuils.ton(Color(1.0, 0.86, 0.58))
	clair.a = 0.68
	m.t.boite(Vector3(-2.7, _faitage(0.95) + 0.08, 0.95), Vector3(1.0, 0.22, 0.62), bois)
	m.fin.boite(Vector3(-2.7, _faitage(0.95) + 0.195, 0.95), Vector3(0.88, 0.02, 0.50), clair)
	var y := _faitage(0.75)
	for c in [-0.26, 0.26]:
		m.fin.barre(Vector3(0.55, y, 0.75 + c), Vector3(1.55, y + 0.85, 0.75 + c), 0.018, bois, 5)
		m.fin.barre(Vector3(1.45, y, 0.75 + c), Vector3(0.75, y + 0.42, 0.75 + c), 0.018, bois, 5)
	for k in 5:
		var toile := Seuils.ton(Color(0.88, 0.30, 0.26)) if k % 2 else creme
		var z0 := 0.75 - 0.24 + 0.096 * k
		for q in [[Vector3(0.80, y + 0.30, z0), Vector3(1.02, y + 0.26, z0)], [Vector3(1.02, y + 0.26, z0), Vector3(1.50, y + 0.80, z0)]]:
			var a: Vector3 = q[0]
			var b: Vector3 = q[1]
			var large := Vector3(0, 0, 0.096)
			for vers in [Vector3(-0.6, 0.8, 0), Vector3(0.6, -0.8, 0)]:
				m.fin.triangle(a, b, b + large, vers, toile, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
				m.fin.triangle(a, b + large, a + large, vers, toile, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
	# Des géraniums, côté quai. Et, tout devant, une oie qui n'a pas demandé la permission.
	for x0: float in [-4.7, -2.9, 2.0]:
		m.t.boite(Vector3(x0, PLAFOND + 0.16, -1.78), Vector3(1.15, 0.20, 0.24), bois.darkened(0.12))
		for k in 9:
			var ici := Vector3(x0 - 0.48 + 0.12 * k, PLAFOND + 0.32 + 0.07 * m._hasard(k + int(x0 * 10.0)), -1.78 + 0.06 * (k % 3 - 1))
			m.fin.boule(ici, Vector3(0.085, 0.075, 0.085), Seuils.ton(Seuils.VERT.lightened(0.10 * (k % 2))), 6, 4)
			if k % 2 == 0:
				m.fin.boule(ici + Vector3(0.02, 0.085, -0.02), Vector3(0.060, 0.050, 0.060), Seuils.ton(Color(0.90, 0.20, 0.24) if x0 < 0.0 else Color(0.95, 0.45, 0.60)), 7, 4)
	_oie(Vector3(3.35, _faitage(0.0), 0.0))


func _faitage(z: float) -> float:
	return PLAFOND + 0.24 * (1.0 - pow(z / 1.98, 2.0))


func _bout_du_toit(z: float) -> float:
	return 4.55 if absf(z) < 1.0 else lerpf(4.55, 2.5, (absf(z) - 1.0) / 0.98)


func _oie(ici: Vector3) -> void:
	var paille := Seuils.ton(Color(0.84, 0.70, 0.38))
	var blanc := Seuils.ton(Color(0.98, 0.97, 0.93))
	for k in 16:
		var a := TAU * k / 16.0
		m.fin.barre(ici + Vector3(0.30 * cos(a), 0.05 + 0.03 * (k % 3), 0.30 * sin(a)), ici + Vector3(0.32 * cos(a + 0.6), 0.10 + 0.03 * (k % 2), 0.32 * sin(a + 0.6)), 0.035, paille.darkened(0.10 * (k % 2)), 5)
	m.fin.boule(ici + Vector3(0, 0.20, 0), Vector3(0.27, 0.16, 0.19), blanc, 10, 6)
	m.fin.boule(ici + Vector3(-0.27, 0.27, 0), Vector3(0.11, 0.055, 0.08), blanc, 7, 4)
	m.fil(m.fin, [ici + Vector3(0.18, 0.24, 0), ici + Vector3(0.27, 0.42, 0), ici + Vector3(0.25, 0.60, 0.0)], 0.045, blanc, 7)
	m.fin.boule(ici + Vector3(0.27, 0.65, 0), Vector3(0.072, 0.058, 0.055), blanc, 8, 5)
	m.fin.barre(ici + Vector3(0.32, 0.645, 0), ici + Vector3(0.42, 0.625, 0), 0.024, Seuils.ton(Color(0.96, 0.60, 0.22)), 6)
	for c in [-1.0, 1.0]:
		m.fin.boule(ici + Vector3(0.295, 0.672, c * 0.046), Vector3.ONE * 0.011, Color(0.06, 0.05, 0.08), 5, 3)


func _greement() -> void:
	var fut := bois.lightened(0.10)
	m.t.barre(MAT + Vector3(0, 0.5, 0), MAT + Vector3(0, 6.0, 0), 0.095, fut, 9)
	m.t.barre(MAT + Vector3(0, 6.0, 0), MAT + Vector3(0, 10.6, 0), 0.065, fut, 8)
	for y in [2.4, 5.4, 8.2]:
		m.tour(m.fin, MAT + Vector3(0, y, 0), Vector3.UP, [Vector2(0.0, 0.10), Vector2(0.10, 0.10)], laiton, 9)
	for q in [Vector3(8.35, 1.62, 0.0), Vector3(2.9, 0.85, 2.18), Vector3(2.9, 0.85, -2.18)]:
		m.t.barre(MAT + Vector3(0, 10.2, 0), q, 0.014, corde.darkened(0.35), 4)
	# La voile, roulée depuis trente ans : elle a gardé les plis.
	var a := MAT + Vector3(-0.85, 6.35, -2.25)
	var b := MAT + Vector3(0.85, 6.95, 2.25)
	m.t.barre(a, b, 0.055, fut.darkened(0.15), 7)
	for k in 9:
		var f0 := 0.05 + 0.90 * k / 9.0
		var f1 := 0.05 + 0.90 * (k + 1) / 9.0
		var q0 := a.lerp(b, f0) - Vector3(0.10, 0.16 + 0.10 * sin(PI * f0), 0)
		var q1 := a.lerp(b, f1) - Vector3(0.10, 0.16 + 0.10 * sin(PI * f1), 0)
		m.t.barre(q0, q1, 0.15 + 0.05 * sin(PI * (f0 + f1) * 0.5), creme.darkened(0.03 * (k % 2)), 9)
		m.fin.barre(q0 - (q1 - q0) * 0.04, q0 + (q1 - q0) * 0.06, 0.205, corde, 9)
	# La corde à linge du capitaine : quatre pavillons, trois chaussettes, un caleçon à ancres.
	var c0 := Vector3(-5.2, 3.75, -0.35)
	var c1 := MAT + Vector3(-0.08, 4.7, 0)
	m.t.barre(Vector3(-5.2, 2.75, -0.35), c0, 0.030, bois, 6)
	var fil := []
	for k in 13:
		var f := k / 12.0
		fil.append(c0.lerp(c1, f) - Vector3(0, 0.42 * sin(PI * f), 0))
	m.fil(m.fin, fil, 0.010, corde, 4)
	var linge := [Color(0.90, 0.26, 0.22), Color(0.97, 0.94, 0.86), Color(0.22, 0.42, 0.72), Color(0.96, 0.76, 0.24), Color(0.36, 0.62, 0.42)]
	for k in 11:
		var h: Vector3 = fil[k + 1]
		var col := Seuils.ton(linge[k % 5])
		if k in [2, 3, 7]:                         # les chaussettes
			m.fin.barre(h, h - Vector3(0, 0.26, 0), 0.040, col, 7)
			m.fin.barre(h - Vector3(0, 0.25, 0), h - Vector3(-0.13, 0.28, 0), 0.040, col, 7)
		elif k == 5:                               # le caleçon
			for z in [-0.015, 0.015]:
				m.fin.boite(h - Vector3(0, 0.12, z), Vector3(0.40, 0.18, 0.02), Seuils.ton(linge[1]))
				for d in [-0.11, 0.11]:
					m.fin.boite(h - Vector3(d, 0.28, z), Vector3(0.17, 0.18, 0.02), Seuils.ton(linge[1]))
			for d in [Vector2(-0.12, 0.10), Vector2(0.10, 0.14), Vector2(-0.10, 0.27), Vector2(0.12, 0.29)]:
				m.fin.boite(h - Vector3(d.x, d.y, 0), Vector3(0.035, 0.05, 0.056), marine)
		else:
			for vers in [Vector3(0, 0, 1), Vector3(0, 0, -1)]:
				m.fin.triangle(h - Vector3(0.17, 0, 0), h + Vector3(0.17, 0, 0), h - Vector3(0, 0.36, 0), vers, col, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
	# Deux feux : un à l'arrière, un dans le mât.
	for q in [Vector3(-7.9, 1.55, -1.1), MAT + Vector3(0.14, 3.6, 0)]:
		m.fin.boite(q, Vector3(0.13, 0.19, 0.13), Seuils.LUEUR)
		m.fin.boite(q + Vector3(0, 0.115, 0), Vector3(0.17, 0.035, 0.17), Seuils.FER)
		m.fin.boite(q - Vector3(0, 0.115, 0), Vector3(0.16, 0.03, 0.16), Seuils.FER)
	m.fin.barre(Vector3(-7.9, 0.95, -1.1), Vector3(-7.9, 1.45, -1.1), 0.022, bois, 5)


## Trois amarres, trente ans de mousse. Et des pneus, pour le quai.
func _amarres() -> void:
	var mur := -PLACE.y + 0.04
	for q: Array in [[Vector3(-7.3, 1.12, -1.10), Vector3(-9.7, 1.35, mur)], [Vector3(6.7, 1.32, -1.10), Vector3(9.2, 0.95, mur)], [Vector3(-7.3, 1.05, -1.10), Vector3(-5.6, 1.60, mur)]]:
		var a: Vector3 = q[0]
		var b: Vector3 = q[1]
		var points := []
		for k in 9:
			var f := k / 8.0
			points.append(a.lerp(b, f) - Vector3(0, 0.55 * sin(PI * f), 0))
		m.fil(m.t, points, 0.030, corde, 6)
		m.tour(m.fin, b, Vector3(0, 0, 1), [Vector2(0.0, 0.11), Vector2(0.05, 0.11), Vector2(0.05, 0.06), Vector2(0.0, 0.06)], Seuils.FER.lightened(0.15), 10)
		for k in 10:
			var f: float = 0.25 + 0.55 * m._hasard(k + int(a.x * 3.0))
			var ici := a.lerp(b, f) - Vector3(0, 0.55 * sin(PI * f) + 0.05, 0)
			m.fin.boule(ici, Vector3(0.045, 0.09 + 0.07 * m._hasard(k + 70), 0.045), Seuils.ton(Color(0.34, 0.52, 0.24).lightened(0.08 * (k % 3))), 5, 3)
	for x in [-3.6, -0.4, 2.7]:
		m.tour(m.t, Vector3(x, 0.52, -2.50), Vector3(0, 0, 1), [Vector2(0.0, 0.16), Vector2(0.0, 0.28), Vector2(0.05, 0.33), Vector2(0.14, 0.33), Vector2(0.19, 0.28), Vector2(0.19, 0.16), Vector2(0.0, 0.16)], Seuils.FER.lightened(0.05), 14)
		m.fin.barre(Vector3(x, 0.82, -2.40), Vector3(x, 1.0, -2.26), 0.014, corde, 5)


func _girouette() -> void:
	girouette = Node3D.new()
	girouette.name = "Girouette"
	girouette.position = MAT + Vector3(0, 10.35, 0)
	add_child(girouette)
	var g: Seuils = Seuils.outils(Vector3.ZERO, Vector2(0, 1))
	var rouge := Seuils.ton(Color(0.88, 0.22, 0.20))
	for vers in [Vector3(0, 0, 1), Vector3(0, 0, -1)]:
		g.t.triangle(Vector3(0.05, 0.22, 0), Vector3(0.05, -0.22, 0), Vector3(1.45, 0.02, 0), vers, rouge, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
	g.t.boule(Vector3(0, 0.34, 0), Vector3.ONE * 0.075, laiton, 8, 5)
	g.poser_tout(girouette, "Pavillon")


# --- Le quai -------------------------------------------------------------------------------------------------------------

func _quai(racine: Node3D) -> void:
	var q: Seuils = Seuils.outils(QUAI, DEHORS)
	var sombre := bois.darkened(0.22)
	# L'échelle de coupée descend le long du mur, jusqu'à un ponton qui flotte.
	q.bloc(q.t, -0.10, HAUT - 0.10, 1.30, 0.10, -0.46, 0.95, bois)
	for k in 15:
		var f := (k + 0.5) / 15.0
		q.bloc(q.t, lerpf(0.55, 5.05, f), lerpf(HAUT - 0.10, 0.42, f), 0.30, 0.05, 0.12, 0.88, bois.lightened(0.05 * (k % 2)))
	for z in [0.13, 0.93]:
		q.poutre(q.t, 0.50, HAUT - 0.06, 5.20, 0.36, 0.22, z - 0.05, z, sombre)
	for z in [0.10, 0.92]:
		var mains := []
		for k in 6:
			var f := k / 5.0
			var pied := q.p(lerpf(0.50, 5.10, f), lerpf(HAUT - 0.05, 0.40, f), z)
			q.t.barre(pied, pied + Vector3(0, 0.95, 0), 0.028, sombre, 6)
			mains.append(pied + Vector3(0, 0.90, 0))
			if k < 5:
				var g := (k + 0.5) / 5.0
				mains.append(q.p(lerpf(0.50, 5.10, g), lerpf(HAUT - 0.05, 0.40, g) + 0.74, z))
		q.fil(q.t, mains, 0.020, corde, 5)
	q.bloc(q.t, 6.75, 0.28, 4.3, 0.10, 0.10, 1.10, bois.lightened(0.06))
	for k in 9:
		q.bloc(q.fin, 4.80 + 0.48 * k, 0.38, 0.02, 0.006, 0.12, 1.08, sombre)
	for k in 4:
		q.t.barre(q.p(5.0 + 1.15 * k, 0.10, 0.16), q.p(5.0 + 1.15 * k, 0.10, 1.04), 0.20, Seuils.ton(Color(0.24, 0.44, 0.66)), 10)
	# Une chaînette ferme l'échelle : elle est réservée à l'équipage, qui est composé d'Hector.
	for x in [-0.70, 0.50]:
		q.t.barre(q.p(x, HAUT, -0.40), q.p(x, HAUT + 0.95, -0.40), 0.035, sombre, 7)
		_fanal(q, q.p(x, HAUT + 0.95, -0.40), 0.7)
	var chaine := []
	for k in 9:
		var f := k / 8.0
		chaine.append(q.p(lerpf(-0.70, 0.50, f), HAUT + 0.84 - 0.18 * sin(PI * f), -0.40))
	q.fil(q.fin, chaine, 0.016, laiton, 5)
	_ecriteau_de_la_chaine(racine)
	q.poser_tout(racine, "Quai_d_Hector", 120.0)
	# Passé le bout de la cale, il n'y a que la Loire : le roi s'arrête au bord, la caméra, elle, peut regarder.
	var garde := StaticBody3D.new()
	garde.name = "Garde_du_quai"
	garde.collision_layer = 4
	garde.collision_mask = 0
	garde.add_to_group("insaisissable")
	for b: Array in [[Vector3(-4.0, 4.5, 3.9), Vector3(31.0, 13.0, 7.5)], [Vector3(-0.10, HAUT + 2.0, -0.05), Vector3(1.30, 4.0, 0.60)]]:
		var forme := CollisionShape3D.new()
		var boite := BoxShape3D.new()
		boite.size = b[1]
		forme.shape = boite
		forme.position = b[0]
		garde.add_child(forme)
	garde.position = QUAI
	garde.rotation.y = atan2(DEHORS.x, DEHORS.y)
	racine.add_child(garde)
	# Une planche, du bord au quai : elle n'est là qu'au bout du voyage.
	planche = Node3D.new()
	planche.name = "Planche"
	racine.add_child(planche)
	var pl: Seuils = Seuils.outils(QUAI, DEHORS)
	var x0 := -13.9
	for k in 6:
		var a := pl.p(x0 - 0.30 + 0.10 * k + 0.05, 1.98, -0.35)
		var b := pl.p(x0 - 0.30 + 0.10 * k + 0.05, 0.98, 1.35)
		pl.t.barre(a, b, 0.052, bois.lightened(0.05 * (k % 2)), 5)
	pl.poser_tout(planche, "Planche_du_bord")


## Une petite lanterne de marine, posée sur un poteau : la nuit, on la voit depuis la levée.
func _fanal(q: Seuils, ici: Vector3, k: float) -> void:
	q.t.boite(ici + Vector3(0, 0.015, 0) * k, Vector3(0.17, 0.03, 0.17) * k, Seuils.FER, q.angle)
	q.t.boite(ici + Vector3(0, 0.13, 0) * k, Vector3(0.13, 0.20, 0.13) * k, Seuils.LUEUR, q.angle)
	q.t.boite(ici + Vector3(0, 0.245, 0) * k, Vector3(0.18, 0.03, 0.18) * k, Seuils.FER, q.angle)
	q.fin.boule(ici + Vector3(0, 0.29, 0) * k, Vector3.ONE * 0.030 * k, laiton, 7, 4)


## Les pancartes regardent la cale : dans l'autre sens que le bateau.
func _ecriteau_de_la_chaine(racine: Node3D) -> void:
	var terre := -DEHORS
	var e: Seuils = Seuils.outils(QUAI, terre)
	e.feuille(0.10, HAUT + 0.50, 0.44, 0.17, 0.43, 0.02)
	e.ecrit("Équipage seulement", 0.10, HAUT + 0.50, 0.436, 0.38, 0.09, Seuils.ENCRE, true)
	# La corne de brume, sur son poteau, et l'écriteau du départ.
	var x := 1.45
	e.t.barre(e.p(x, HAUT - 0.6, 0.62), e.p(x, HAUT + 2.35, 0.62), 0.055, bois.darkened(0.22), 8)
	e.bloc(e.t, x, HAUT + 1.42, 1.62, 0.86, 0.66, 0.71, marine)
	e.bloc(e.t, x, HAUT + 1.46, 1.54, 0.78, 0.71, 0.72, creme)
	e.ecrit("La Belle Ligérienne", x, HAUT + 2.05, 0.726, 1.40, 0.22, marine)
	e.ecrit("capitaine H. Boussole", x, HAUT + 1.87, 0.726, 1.10, 0.14, marine, true)
	var bec := e.p(x - 0.10, HAUT + 1.12, 0.74)
	var vers: Vector3 = (e.n * 0.8 + e.r * 0.5 + Vector3.UP * 0.15).normalized()
	e.tour(e.t, bec, vers, [Vector2(-0.10, 0.035), Vector2(0.12, 0.040), Vector2(0.26, 0.075), Vector2(0.34, 0.150), Vector2(0.32, 0.14), Vector2(0.20, 0.0)], laiton, 14)
	e.fin.boule(bec - vers * 0.17, Vector3(0.085, 0.085, 0.085), Seuils.ton(Color(0.80, 0.22, 0.20)), 9, 6)
	e.fin.barre(e.p(x, HAUT + 1.12, 0.62), bec, 0.020, laiton, 5)
	_fanal(e, e.p(x, HAUT + 2.35, 0.62), 1.2)
	e.poser_tout(racine, "Ecriteau_d_Hector", 90.0)
	for k in 2:
		var mot: Seuils = Seuils.outils(QUAI, terre)
		mot.ecrit("Départ imminent" if k == 0 else "Départ : fait", x, HAUT + 1.70, 0.727, 1.38, 0.22, Seuils.ton(Color(0.78, 0.18, 0.16)))
		mot.ecrit("(depuis 1996)" if k == 0 else "(douze mètres, en trente ans)", x, HAUT + 1.54, 0.727, 1.20, 0.13, Seuils.ENCRE, true)
		var porteur := Node3D.new()
		porteur.name = "Depart_%d" % k
		racine.add_child(porteur)
		mot.poser_tout(porteur, "Mots")
		ecriteaux.append(porteur)
