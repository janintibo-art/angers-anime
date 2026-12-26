extends "res://scripts/monuments.gd"
## La Maison d'Adam, au coin de la place Sainte-Croix et de la rue Montault, et sa petite voisine du 17 : trois étages qui
## avancent l'un sur l'autre, un grand pignon vers la place, deux sur la rue, une tourelle au coin, sur son arbre de vie.
## Leurs murs sont dans donnees/angers_centre.json (outils/ign/maison_adam.py). Les mesures viennent des plans et de
## l'élévation du dossier de l'Inventaire (outils/monuments/SOURCES.md) ; les figures de bois sortent de
## outils/blender/maison_adam.py, et les cinq qui parlent sont à l'histoire (maison_bavarde.gd).

const BASE := 24.75                                    # le même niveau que dans outils/ign/maison_adam.py
const COIN := Vector2(138.39, 17.12)
const EST := Vector2(145.55, 21.50)
const FOND := Vector2(149.90, 12.88)
const NORD := Vector2(141.65, 7.77)
const BOUT := Vector2(142.94, 4.09)
const VERS_PLACE := Vector2(-0.5218, 0.8530)
const VERS_RUE := Vector2(-0.9442, -0.3294)
const DEMI_PLACE := 4.197
const DEMI_RUE := 4.951
## Le pied, le haut et l'avancée de chaque étage ; puis la sablière du comble et le faîte.
const ETAGES := [[3.4, 6.9, 0.26], [6.9, 9.6, 0.38], [9.6, 12.2, 0.50]]
const COMBLE := 12.2
const FAITE := 20.2
const CHENE := Color(0.215, 0.092, 0.052)
const CHENE_CLAIR := Color(0.33, 0.155, 0.085)
const CHAUX := Color(0.94, 0.83, 0.62)
const SCHISTE := Color(0.50, 0.46, 0.42)
const BRIQUE := Color(0.47, 0.235, 0.17)
const ARDOISES := Vector2(32, 0)
const PRES := 150.0
const FIGURES := "res://modeles/adam_figures.glb"


## Les triangles du grand pignon dans chacun des deux tas, et ceux des grands versants : la maison s'en souvient à part
## (souvenir_maison.gd).
var du_pignon := [[], []]
var des_versants: Array[Vector2i] = []


static func dresser(racine: Node3D, matiere: ShaderMaterial) -> void:
	var m := batir()
	m._rendre(racine, "Maison_Adam", matiere, PRES)
	for enseigne: Label3D in m.textes:
		enseigne.add_to_group("maison_adam")
	_figures(racine)
	_lanternes(racine)


## Les deux maisons, pièce par pièce, sans les poser nulle part.
static func batir() -> RefCounted:
	var m := new()
	m.t = Tas.new()
	m.fin = Tas.new()
	m.t.pentes = true
	m.fin.pentes = true
	m._place()
	m._montault()
	m._tourelle()
	m._toits()
	m._voisine()
	return m


## Ce contour est-il celui d'un de ses deux murs ? La ville les met à part, pour qu'on puisse les cacher avec elle.
static func est_son_mur(contour: Array) -> bool:
	var q := Vector2(contour[0], contour[1])
	return q.distance_squared_to(NORD) < 0.001 or q.distance_squared_to(BOUT) < 0.001


static func au_sol(q: Vector2, y := 0.0) -> Vector3:
	return Vector3(q.x, BASE + y, q.y)


# --- Les pièces de bois ------------------------------------------------------------------------------------------

## Le treillage qui fait la célébrité de la maison : des bois croisés en losanges, coupés au bord du panneau.
func losanges(contour: PackedVector2Array, z: float, pas := 0.50, raide := 1.65) -> void:
	var boite := Rect2(contour[0], Vector2.ZERO)
	for q in contour:
		boite = boite.expand(q)
	var large := boite.size.y / raide
	var nb := ceili((boite.size.x + large) / pas)
	var debut := boite.position.x - large + (boite.size.x + large - nb * pas) * 0.5
	for k in range(0, nb + 1):
		var x := debut + pas * k
		for bout in [[Vector2(x, boite.position.y), Vector2(x + large, boite.end.y)], [Vector2(x + large, boite.position.y), Vector2(x, boite.end.y)]]:
			for bois in Geometry2D.intersect_polyline_with_polygon(PackedVector2Array(bout), contour):
				var a: Vector2 = bois[0]
				var b: Vector2 = bois[bois.size() - 1]
				if a.distance_to(b) > 0.16:
					poutre(fin, a.x, a.y, b.x, b.y, 0.095, z - 0.01, z + 0.045, CHENE_CLAIR)


func panneau(x0: float, x1: float, y0: float, y1: float, z: float) -> void:
	losanges(PackedVector2Array([Vector2(x0, y0), Vector2(x1, y0), Vector2(x1, y1), Vector2(x0, y1)]), z)


## Deux sablières l'une sur l'autre, moulurées, et la rainure sombre entre les deux.
func sabliere(x0: float, x1: float, y: float, z: float, dessous := 0.12) -> void:
	var m := (x0 + x1) * 0.5
	var l := x1 - x0
	bloc(t, m, y - 0.24, l, 0.22, -0.1, z - dessous + 0.10, CHENE)
	bloc(t, m, y - 0.02, l + 0.04, 0.24, -0.1, z + 0.15, CHENE)
	bloc(fin, m, y + 0.05, l + 0.05, 0.05, z, z + 0.185, CHENE_CLAIR)
	bloc(fin, m, y + 0.15, l + 0.05, 0.03, z, z + 0.175, CHENE_CLAIR)


## Un poteau, sa colonnette torse et le petit socle où se tient une figure.
func poteau(x: float, y0: float, y1: float, z: float, large := 0.24, colonnette := true) -> void:
	bloc(t, x, y0, large, y1 - y0, z - 0.05, z + 0.12, CHENE)
	if not colonnette:
		return
	var haut := minf((y1 - y0) * 0.52, 1.6)
	fin.boule(p(x, y0 + 0.25, z + 0.16), Vector3(0.062, haut, 0.062), CHENE_CLAIR, 8, 1, true)
	for k in int(haut / 0.17):                 # les anneaux qui la font paraître torse
		fin.boule(p(x, y0 + 0.36 + 0.17 * k, z + 0.16), Vector3(0.084, 0.034, 0.084), CHENE_CLAIR.lightened(0.08), 7, 3)
	fin.boule(p(x, y0 + 0.30 + haut, z + 0.17), Vector3(0.13, 0.07, 0.12), CHENE_CLAIR, 8, 4)


## La console qui porte l'étage du dessus : deux courbes, une volute.
func console(x: float, y: float, z: float, avance: float) -> void:
	for k in 3:
		bloc(t, x, y - 0.18 * (k + 1), 0.20 - 0.02 * k, 0.18, z - 0.05, z + avance * (1.0 - 0.30 * k), CHENE)
	fin.boule(p(x, y - 0.52, z + avance * 0.42), Vector3(0.10, 0.10, 0.09), CHENE_CLAIR, 7, 4)


## Une fenêtre à petits carreaux dans son châssis de bois. `croix` : le meneau d'une croisée ; `allege` : la hauteur du
## panneau, dessous.
func fenetre(x0: float, x1: float, y0: float, y1: float, z: float, croix := true, allege := 0.0) -> void:
	var m := (x0 + x1) * 0.5
	var l := x1 - x0
	plaque(t, x0, x1, y0, y1, z + 0.055, PIERRE, PETITS_CARREAUX)
	for x in [x0, x1]:
		bloc(t, x, y0 - 0.06, 0.13, y1 - y0 + 0.12, z - 0.02, z + 0.15, CHENE)
	bloc(t, m, y1 - 0.02, l + 0.22, 0.13, z - 0.02, z + 0.17, CHENE)
	bloc(t, m, y0 - 0.12, l + 0.34, 0.13, z - 0.02, z + 0.24, CHENE)
	if croix:
		bloc(t, m, y0, 0.09, y1 - y0, z, z + 0.13, CHENE)
	bloc(t, m, y0 + (y1 - y0) * 0.64, l, 0.08, z, z + 0.13, CHENE)
	# Sous l'appui, l'allège : deux petites croix de Saint-André dans leur cadre, comme sur la vraie.
	if allege < 0.2:
		return
	var bas := y0 - 0.10
	plaque(t, x0, x1, bas - allege, bas, z + 0.05, CHAUX)
	for x in ([x0, m, x1] if l > 0.9 else [x0, x1]):
		bloc(t, x, bas - allege, 0.11, allege, z - 0.02, z + 0.12, CHENE)
	var nb := 2 if l > 0.9 else 1
	for k in nb:
		var g := x0 + l / nb * k + 0.05
		var d := x0 + l / nb * (k + 1) - 0.05
		poutre(fin, g, bas - allege, d, bas, 0.08, z + 0.04, z + 0.09, CHENE_CLAIR)
		poutre(fin, d, bas - allege, g, bas, 0.08, z + 0.04, z + 0.09, CHENE_CLAIR)


## Une devanture d'artisan : le soubassement, les petits carreaux, les vitres hautes et leur corniche.
func devanture(x0: float, x1: float) -> void:
	var m := (x0 + x1) * 0.5
	var l := x1 - x0
	bloc(t, m, -0.5, l, 1.02, -0.1, 0.10, CHENE)
	for k in maxi(int(l / 0.75), 1):
		var pas := l / maxi(int(l / 0.75), 1)
		bloc(fin, x0 + pas * (k + 0.5), 0.10, pas - 0.16, 0.34, 0.08, 0.125, CHENE_CLAIR)
	plaque(t, x0, x1, 0.52, 2.30, 0.04, PIERRE, PETITS_CARREAUX)
	bloc(t, m, 2.28, l + 0.06, 0.16, -0.1, 0.17, CHENE)
	plaque(t, x0, x1, 2.44, 2.82, 0.04, PIERRE, PETITS_CARREAUX)
	bloc(t, m, 2.80, l + 0.06, 0.40, -0.1, 0.15, CHENE.darkened(0.25))
	bloc(t, m, 2.78, l + 0.08, 0.05, -0.1, 0.19, CHENE_CLAIR)
	bloc(t, m, 0.50, l + 0.06, 0.08, -0.1, 0.16, CHENE_CLAIR)
	for k in int(l / 0.62) + 1:
		var x := x0 + l * k / (int(l / 0.62) + 1.0)
		if k > 0:
			bloc(t, x, 0.55, 0.07, 1.75, 0.0, 0.10, CHENE)
			bloc(t, x, 2.44, 0.06, 0.38, 0.0, 0.10, CHENE)


# --- Vers la place -----------------------------------------------------------------------------------------------

## Où s'arrête chaque pan, à gauche, pour rejoindre celui de la rue : la maison fait là un angle plus ouvert que droit.
static func _retour(z: float) -> float:
	return z * 0.79


func _place() -> void:
	repere(au_sol((COIN + EST) * 0.5), VERS_PLACE)
	bloc(t, 0.0, -0.9, DEMI_PLACE * 2.0, 0.95, -0.2, 0.17, SCHISTE, true)
	devanture(-3.35, -0.05)
	devanture(0.48, 2.42)
	ecrire("À L'ARBRE DE VIE", -1.70, 2.99, 0.18, 0.23, DORE.lightened(0.25), 70.0)
	ecrire("tout en bois, même la caisse", 1.45, 2.99, 0.18, 0.13, DORE.lightened(0.25), 45.0)
	bloc(t, -3.80, -0.5, 0.86, 3.7, -0.1, 0.09, CHENE)
	_porte(3.38)
	for x in [0.20, 2.66, 4.08]:
		bloc(t, x, -0.4, 0.34, 3.6, -0.1, 0.24, CHENE, true)
		bloc(t, x, -0.4, 0.46, 0.75, -0.1, 0.34, SCHISTE)
		console(x, 3.18, 0.20, 0.30)
	for e in ETAGES:
		var y0: float = e[0]
		var y1: float = e[1]
		var z: float = e[2]
		var g := -DEMI_PLACE - _retour(z)
		bloc(t, (g + DEMI_PLACE) * 0.5, y0, DEMI_PLACE - g, y1 - y0, -0.2, z, CHAUX, true)
		sabliere(g, DEMI_PLACE + 0.05, y0, z)
		var haut := y1 - 0.28
		panneau(-3.55 if y0 < 9.0 else g + 0.2, 0.02, y0 + 0.24, haut, z)
		panneau(0.38, 3.92, y0 + 0.24, haut, z)
		for x in [0.20, 4.08]:
			poteau(x, y0 + 0.2, y1 - 0.2, z, 0.30)
			console(x, y1 - 0.14, z, 0.16)
		for x in [-1.62, 2.66]:
			poteau(x, y0 + 0.2, y1 - 0.2, z, 0.16, false)
		var appui := y0 + (1.12 if y1 - y0 > 3.0 else 0.92)
		var linteau := y1 - (0.52 if y1 - y0 > 3.0 else 0.42)
		if y0 > 9.0:
			poteau(g + 0.14, y0 + 0.2, y1 - 0.2, z, 0.30)
		fenetre(-2.58, -1.82, appui, linteau, z, false, appui - y0 - 0.34)
		fenetre(0.86, 2.44, appui, linteau, z, true, appui - y0 - 0.34)
		if is_equal_approx(y0, 6.9):              # la seule fenêtre qui ait gardé ses volets
			for c in [-1.0, 1.0]:
				bloc(t, 1.65 + c * 1.10, appui - 0.02, 0.46, linteau - appui + 0.04, z + 0.12, z + 0.19, CHENE_CLAIR)
	_grand_pignon()


## La porte de la place, sous son arc en accolade et son jour à barreaux.
func _porte(x: float) -> void:
	bloc(t, x, -0.4, 1.10, 3.5, -0.2, 0.02, CHENE.darkened(0.3))
	bloc(t, x, -0.30, 0.86, 2.36, 0.0, 0.07, Color(0.26, 0.13, 0.075))
	for k in 4:
		bloc(fin, x - 0.32 + 0.215 * k, -0.30, 0.018, 2.36, 0.07, 0.082, CHENE.darkened(0.35))
	for y in [0.35, 1.05, 1.75]:
		for k in 4:
			fin.boule(p(x - 0.32 + 0.215 * k, y, 0.08), Vector3(0.028, 0.028, 0.022), Color(0.07, 0.07, 0.08), 5, 3)
	fin.boule(p(x + 0.30, 0.95, 0.10), Vector3(0.055, 0.055, 0.035), DORE, 7, 4)
	# L'accolade : deux courbes qui se relèvent en pointe.
	var arc := PackedVector2Array([Vector2(-0.46, 0.0), Vector2(-0.43, 0.13), Vector2(-0.32, 0.22), Vector2(-0.16, 0.27), Vector2(-0.05, 0.37), Vector2(0.0, 0.52),
			Vector2(0.05, 0.37), Vector2(0.16, 0.27), Vector2(0.32, 0.22), Vector2(0.43, 0.13), Vector2(0.46, 0.0)])
	fond(t, x, 1.98, arc, 0.075, Color(0.26, 0.13, 0.075))
	moulure(t, x, 1.98, arc, 0.11, 0.0, 0.22, CHENE_CLAIR)
	fin.boule(p(x, 2.60, 0.17), Vector3(0.075, 0.11, 0.075), CHENE_CLAIR, 7, 4)
	for c in [-1.0, 1.0]:
		bloc(t, x + c * 0.50, -0.4, 0.11, 2.42, 0.0, 0.20, CHENE_CLAIR)
	plaque(t, x - 0.42, x + 0.42, 2.66, 3.08, 0.03, CREUX, PETITS_CARREAUX)
	for k in 5:
		fin.barre(p(x - 0.32 + 0.16 * k, 2.62, 0.10), p(x - 0.32 + 0.16 * k, 3.12, 0.10), 0.016, Color(0.07, 0.07, 0.09), 5)


## Le grand pignon : deux étages de comble, le poinçon qui monte jusqu'au faîte, et ses deux grandes aisseliers courbes. La maison
## n'est pas d'équerre : son toit arrive de biais sur la façade, et le milieu du pignon (MILIEU) n'est pas tout à fait celui du mur.
func _grand_pignon() -> void:
	const Z := 0.62
	const HAUT := FAITE - COMBLE - 0.30
	const MILIEU := 0.10
	const DEMI := DEMI_PLACE + 0.22
	var avant := Vector2i(t.v.size(), fin.v.size())
	var bord := func(y: float) -> float: return DEMI * (1.0 - (y - COMBLE) / HAUT)
	relief_plat(t, MILIEU, COMBLE, PackedVector2Array([Vector2(-DEMI, 0), Vector2(DEMI - 0.09, 0), Vector2(-0.02, HAUT)]), -0.1, Z, CHAUX, true)
	sabliere(-4.34, 4.35, COMBLE, Z)
	for palier in [[COMBLE, 14.75], [14.75, 17.35], [17.35, 19.7]]:
		var y0: float = palier[0]
		var y1: float = palier[1]
		if y0 > COMBLE:
			var l: float = bord.call(y0 + 0.28)          # sous l'ardoise, d'un bout à l'autre
			sabliere(MILIEU - l, MILIEU + l, y0, Z, 0.02)
		for c in [-1.0, 1.0]:
			var b0: float = bord.call(y0 + 0.25) - 0.10
			var b1: float = bord.call(y1 - 0.22) - 0.10
			if b1 > 0.3:
				var contour := PackedVector2Array()
				for q: Vector2 in [Vector2(0.22, y0 + 0.25), Vector2(b0, y0 + 0.25), Vector2(b1, y1 - 0.22), Vector2(0.22, y1 - 0.22)]:
					contour.append(Vector2(MILIEU + c * q.x, q.y))
				losanges(contour, Z)
	fenetre(-1.75, -1.02, 13.05, 14.30, Z, false)
	fenetre(0.62, 2.02, 13.05, 14.30, Z)
	fenetre(-1.02, -0.38, 15.55, 16.75, Z, false)
	fenetre(0.38, 1.02, 15.55, 16.75, Z, false)
	poteau(MILIEU, COMBLE + 0.2, 19.6, Z, 0.26, false)
	for c in [-1.0, 1.0]:
		poteau(MILIEU + c * (DEMI - 0.29), COMBLE - 0.5, COMBLE + 0.35, Z, 0.26, false)
		console(MILIEU + c * (DEMI - 0.29), COMBLE + 0.35, Z, 0.34)
	moulure(t, MILIEU, COMBLE + 0.22, arcade(6.5, 0.35, 4.9, true, 9), 0.20, Z - 0.02, Z + 0.13, CHENE)
	# Le faîtage déborde devant : ses rives, l'entrait et le poinçon qui pend.
	poutre(t, MILIEU - 1.02, 17.9, MILIEU + 1.02, 17.9, 0.20, Z, Z + 0.36, CHENE)
	bloc(t, MILIEU + 0.03, 17.35, 0.22, 2.50, Z + 0.10, Z + 0.34, CHENE)
	fin.boule(p(MILIEU + 0.03, 17.28, Z + 0.22), Vector3(0.12, 0.18, 0.12), CHENE_CLAIR, 7, 4)
	du_pignon[0].append(Vector2i(avant.x, t.v.size()))
	du_pignon[1].append(Vector2i(avant.y, fin.v.size()))


# --- Vers la rue Montault ----------------------------------------------------------------------------------------

const AVANT_CORPS := -0.42


func _montault() -> void:
	repere(au_sol((NORD + COIN) * 0.5), VERS_RUE)
	bloc(t, 0.0, -1.1, DEMI_RUE * 2.0, 1.15, -0.2, 0.17, SCHISTE, true)
	devanture(-4.72, -3.32)
	devanture(-3.02, -1.86)
	devanture(1.06, 3.92)
	bloc(t, AVANT_CORPS, -0.5, 2.0, 3.7, -0.1, 0.05, CHENE.darkened(0.25))
	bloc(t, AVANT_CORPS, -0.35, 1.36, 2.55, 0.0, 0.10, Color(0.24, 0.12, 0.07))
	for k in 5:
		bloc(fin, AVANT_CORPS - 0.55 + 0.275 * k, -0.35, 0.02, 2.55, 0.10, 0.112, CHENE.darkened(0.3))
	for x in [-4.82, -3.17]:
		bloc(t, x, -0.5, 0.26, 3.7, -0.1, 0.20, CHENE)
	for x in [-1.66, 0.82]:                       # les deux jambes de l'avant-corps descendent jusqu'au pavé
		bloc(t, x, -0.5, 0.36, 3.7, -0.1, 0.42, CHENE, true)
		bloc(t, x, -0.5, 0.48, 0.80, -0.1, 0.52, SCHISTE)
		console(x, 3.18, 0.40, 0.28)
	for e in ETAGES:
		var y0: float = e[0]
		var y1: float = e[1]
		var z: float = e[2]
		var d := DEMI_RUE + _retour(z)
		bloc(t, (d - DEMI_RUE) * 0.5, y0, d + DEMI_RUE, y1 - y0, -0.2, z, CHAUX, true)
		sabliere(-DEMI_RUE, d, y0, z)
		var haut := y1 - 0.28
		var appui := y0 + (1.12 if y1 - y0 > 3.0 else 0.92)
		var linteau := y1 - (0.52 if y1 - y0 > 3.0 else 0.42)
		panneau(-4.72, -1.72, y0 + 0.24, haut, z)
		panneau(0.92, 4.2 if y0 < 9.0 else 4.9, y0 + 0.24, haut, z)
		for x in [-4.82, -3.12]:
			poteau(x, y0 + 0.2, y1 - 0.2, z, 0.22, x < -4.0)
		fenetre(-2.98, -1.88, appui, linteau, z, true, appui - y0 - 0.34)
		fenetre(2.02, 2.82, appui, linteau, z, false, appui - y0 - 0.34)
		if y0 > 9.0:
			poteau(d - 0.14, y0 + 0.2, y1 - 0.2, z, 0.30)
		# L'avant-corps : une travée de plus en plus fière, une fenêtre par étage.
		var za := z + 0.34
		bloc(t, AVANT_CORPS, y0, 2.60, y1 - y0, 0.0, za, CHAUX, true)
		sabliere(AVANT_CORPS - 1.33, AVANT_CORPS + 1.33, y0, za)
		panneau(AVANT_CORPS - 1.15, AVANT_CORPS + 1.15, y0 + 0.24, haut, za)
		for c in [-1.0, 1.0]:
			poteau(AVANT_CORPS + c * 1.24, y0 + 0.2, y1 - 0.2, za, 0.26)
			console(AVANT_CORPS + c * 1.24, y1 - 0.14, za, 0.16)
		fenetre(AVANT_CORPS - 0.76, AVANT_CORPS + 0.76, appui, linteau, za, true, appui - y0 - 0.34)
	bloc(t, 4.42, -0.5, 0.98, 3.7, -0.1, 0.09, CHENE)
	_petit_pignon()
	_lucarne_pignon(-2.42, false)
	_lucarne_pignon(2.02, true)


## Le petit pignon de l'avant-corps, blotti entre les deux grands.
func _petit_pignon() -> void:
	const Z := 0.96
	relief_plat(t, AVANT_CORPS, COMBLE, PackedVector2Array([Vector2(-1.32, 0), Vector2(1.32, 0), Vector2(0, 2.45)]), -0.9, Z, CHAUX, true)
	sabliere(AVANT_CORPS - 1.27, AVANT_CORPS + 1.27, COMBLE, Z)
	losanges(PackedVector2Array([Vector2(AVANT_CORPS - 1.05, COMBLE + 0.25), Vector2(AVANT_CORPS + 1.05, COMBLE + 0.25), Vector2(AVANT_CORPS, COMBLE + 2.1)]), Z)
	for c in [-1.0, 1.0]:
		_versant(AVANT_CORPS, c * 1.50, COMBLE - 0.10, COMBLE + 2.62, Z + 0.34, -0.8, -0.8)
	moulure(t, AVANT_CORPS, COMBLE + 0.2, arcade(1.9, 0.1, 1.35, true, 6), 0.12, Z, Z + 0.12, CHENE)


## L'une des deux grandes lucarnes de la rue : un étage carré, puis un pignon aussi haut que le toit. Celle `du_coin` laisse
## descendre son toit jusqu'à la tourelle, où il rejoint celui du grand pignon.
func _lucarne_pignon(x: float, du_coin: bool) -> void:
	const Z := 0.62
	const D := 2.06
	const PIED := 14.75
	const HAUT := FAITE - PIED - 0.2
	bloc(t, x, COMBLE, D * 2.0, PIED - COMBLE, -1.9, Z, CHAUX, true)
	sabliere(x - D, x + D, COMBLE, Z)
	relief_plat(t, x, PIED, PackedVector2Array([Vector2(-D, 0), Vector2(D, 0), Vector2(0, HAUT)]), -0.4, Z, CHAUX, true)
	sabliere(x - D + 0.10, x + D - 0.10, PIED, Z, 0.02)          # la planche de rive cache ses bouts
	panneau(x - D + 0.12, x + D - 0.12, COMBLE + 0.25, PIED - 0.28, Z)
	losanges(PackedVector2Array([Vector2(x - D + 0.32, PIED + 0.25), Vector2(x + D - 0.32, PIED + 0.25), Vector2(x, PIED + HAUT - 0.35)]), Z)
	for c in [-1.0, 1.0]:
		poteau(x + c * (D - 0.12), COMBLE + 0.2, PIED - 0.2, Z, 0.24)
		console(x + c * (D - 0.12), PIED - 0.12, Z, 0.26)
	fenetre(x - 0.72, x + 0.72, 13.10, 14.32, Z)
	fenetre(x - 0.52, x + 0.52, 15.75, 17.05, Z)
	sabliere(x - 0.86, x + 0.86, 17.55, Z, 0.02)
	bloc(t, x, 17.6, 0.18, 1.9, Z, Z + 0.10, CHENE)
	moulure(t, x, PIED + 0.2, arcade(3.2, 0.2, 2.65, true, 8), 0.15, Z - 0.02, Z + 0.12, CHENE)
	_versant(x, -D - 0.24, PIED - 0.42, FAITE + 0.02, Z + 0.46, -4.9, -1.55)
	if not du_coin:
		_versant(x, D + 0.24, PIED - 0.42, FAITE + 0.02, Z + 0.46, -4.9, -1.55)
		bloc(t, x - D - 0.03, COMBLE, 0.06, PIED - COMBLE, -1.9, Z - 0.02, ARDOISE)
		return
	relief_plat(t, x + D, COMBLE, PackedVector2Array([Vector2(0, 0), Vector2(0.98, 0), Vector2(0, 2.55)]), -0.4, Z, CHAUX, true)
	losanges(PackedVector2Array([Vector2(x + D + 0.05, COMBLE + 0.25), Vector2(x + D + 0.82, COMBLE + 0.25), Vector2(x + D + 0.05, COMBLE + 2.2)]), Z)
	sabliere(x + D, x + D + 0.90, COMBLE, Z)
	_versant(x, 3.17, COMBLE - 0.06, FAITE + 0.02, Z + 0.46, -4.9, 0.2)


## Un versant d'ardoise d'un pignon et sa planche de rive : du faîte, en x, à l'égout, `large` plus loin (à gauche si c'est
## négatif). `loin` : la profondeur du faîte ; `loin_bas` : celle de l'égout, là où le petit toit entre dans le grand.
func _versant(x: float, large: float, bas: float, haut: float, devant: float, loin: float, loin_bas: float) -> void:
	var q := [p(x + large, bas, devant), p(x, haut, devant), p(x, haut, loin), p(x + large, bas, loin_bas)]
	var cote := r * signf(large)
	var vers := (cote * (haut - bas) + Vector3.UP * absf(large)).normalized()
	var u := Vector2.ZERO
	t.triangle(q[0], q[1], q[2], vers, ARDOISE, cote, Vector3.UP, Vector3.UP, u, u, u, ARDOISES)
	t.triangle(q[0], q[2], q[3], vers, ARDOISE, cote, Vector3.UP, cote, u, u, u, ARDOISES)
	solides.append_array([q[0], q[1], q[2], q[0], q[2], q[3]])
	poutre(t, x + large, bas - 0.10, x, haut - 0.10, 0.26, devant - 0.42, devant + 0.02, CHENE)


# --- La tourelle du coin et son arbre --------------------------------------------------------------------------

const COTES := 8
const RAYON := 1.24


func _tourelle() -> void:
	var centre := au_sol(COIN)
	var dedans := ((EST + NORD) * 0.5 - COIN).normalized()
	var decal := atan2(-dedans.y, -dedans.x) - TAU * 3.5 / COTES        # un pan regarde droit dans l'angle
	var plat := RAYON * cos(PI / COTES)
	var demi := RAYON * sin(PI / COTES)
	a_pans(t, centre, COTES, [[3.42, RAYON], [6.9, RAYON], [6.9, RAYON + 0.07], [9.6, RAYON + 0.07]], CHAUX, decal)
	# Les corbeaux ronds qui la portent, puis son petit toit.
	a_pans(t, centre, COTES, [[2.72, 0.30], [2.90, 0.50], [3.00, 0.54], [3.06, 0.72], [3.20, 0.80], [3.26, 1.02], [3.44, 1.30], [3.62, 1.34], [3.66, 1.20]], CHENE, decal)
	a_pans(t, centre, COTES, [[6.72, RAYON + 0.02], [6.80, RAYON + 0.15], [7.06, RAYON + 0.17], [7.10, RAYON + 0.02]], CHENE, decal, Vector2.ZERO, false)
	a_pans(t, centre, COTES, [[9.42, RAYON + 0.10], [9.50, RAYON + 0.30], [9.72, RAYON + 0.34], [10.02, RAYON + 0.02], [11.1, 0.12], [11.15, 0.0]], ARDOISE, decal, ARDOISES)
	for i in COTES:
		var a := decal + TAU * (i + 0.5) / COTES
		var dehors := Vector2(cos(a), sin(a))
		if dehors.dot(dedans) > 0.45:
			continue                                                 # ce pan-là est dans la maison
		repere(centre + Vector3(dehors.x, 0, dehors.y) * plat, dehors)
		for c in [-1.0, 1.0]:
			bloc(t, c * demi, 3.6, 0.13, 5.9, -0.06, 0.10, CHENE)
		for y in [4.72, 5.82, 7.95, 8.85]:
			bloc(t, 0.0, y, demi * 2.0, 0.10, -0.05, 0.08, CHENE)
		for y in [3.68, 4.82, 5.92]:                                  # au premier, des croix ; au second, de petites vitres
			for c in [-1.0, 1.0]:
				poutre(fin, -c * demi, y, c * demi, y + 0.98 if y < 5.0 else y + 0.82, 0.075, 0.0, 0.055, CHENE_CLAIR)
		bloc(t, 0.0, 7.1, 0.08, 2.4, -0.05, 0.10, CHENE)
		plaque(t, -demi, demi, 8.05, 8.85, 0.085, PIERRE, PETITS_CARREAUX)
		bloc(t, 0.0, 8.05, 0.07, 0.8, 0.08, 0.12, CHENE)
	_arbre_de_vie(centre)


## L'arbre d'Adam et Ève : la Révolution a décroché les deux, l'arbre est resté. Ses feuilles et ses pommes sont dans le modèle
## des figures ; ici, ce qui en reste de loin, et ce qui arrête le roi.
func _arbre_de_vie(centre: Vector3) -> void:
	a_pans(t, centre + Vector3(0, -0.52, 0), 8, [[0.0, 0.47], [0.90, 0.46], [1.0, 0.36], [1.02, 0.0]], SCHISTE, 0.39)
	a_pans(t, centre + Vector3(0, 0.40, 0), 8, [[0.0, 0.15], [1.7, 0.15]], CHENE_CLAIR, 0.39)
	t.boule(centre + Vector3(0, 2.42, 0), Vector3(0.42, 0.52, 0.42), Color(0.13, 0.13, 0.045), 9, 5)


# --- Les figures de bois ---------------------------------------------------------------------------------------

## Ceux qui parlent, à la quête 5 : la façade, le milieu, la hauteur des pieds, l'avancée. Les autres figures sont toutes dans un seul
## modèle (outils/blender/maison_adam.py), posé au coin de la maison.
const BAVARDS := {
	"tricouillard": ["rue", 0.82, 1.56, 0.44],
	"adam_belle": ["place", 0.47, 1.66, 0.52],
	"adam_galant": ["place", -0.09, 1.66, 0.52],
	"adam_flute": ["place", 2.66, 1.66, 0.50],
	"adam_cornemuse": ["place", 4.10, 1.66, 0.50],
}


## Où se tient une figure qui parle, et l'angle de son mur (0 : elle regarde vers le nord).
static func place(qui: String) -> Array:
	var f: Array = BAVARDS[qui]
	var rue: bool = f[0] == "rue"
	var milieu := (NORD + COIN) * 0.5 if rue else (COIN + EST) * 0.5
	var vers := VERS_RUE if rue else VERS_PLACE
	var droite := Vector2(vers.y, -vers.x)
	return [au_sol(milieu + droite * float(f[1]) + vers * float(f[3]), f[2]), atan2(-vers.x, -vers.y), vers]


## La matière des figures : le chêne et sa vieille peinture, un trait fin.
static func peinture() -> ShaderMaterial:
	var trait_ := ShaderMaterial.new()
	trait_.shader = preload("res://shaders/contour.gdshader")
	trait_.set_shader_parameter("normales_lissees", false)
	trait_.set_shader_parameter("epaisseur", 0.0011)
	trait_.set_shader_parameter("epaisseur_min", 0.0045)
	trait_.set_shader_parameter("epaisseur_max", 0.2)
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/toon_objet.gdshader")
	m.set_shader_parameter("couleurs_de_blender", true)
	m.set_shader_parameter("sous_la_lampe", 0.8)
	m.next_pass = trait_
	return m


## Deux lanternes de fer, une par façade, accrochées aux poteaux : la façade, la place de la flamme le long du mur, sa hauteur et
## son avancée.
const LANTERNES := [[false, 1.12, 2.70, 0.72], [true, 1.86, 2.70, 0.92]]


## Où brûlent leurs flammes : la rue s'en éclaire la nuit, comme des réverbères (principal.gd).
static func flammes() -> PackedVector3Array:
	var ou := PackedVector3Array()
	for l: Array in LANTERNES:
		var vers: Vector2 = VERS_RUE if l[0] else VERS_PLACE
		var milieu := (NORD + COIN) * 0.5 if l[0] else (COIN + EST) * 0.5
		ou.append(au_sol(milieu + Vector2(vers.y, -vers.x) * float(l[1]) + vers * float(l[3]), l[2]))
	return ou


static func _lanternes(racine: Node3D) -> void:
	const FER := Color(0.09, 0.09, 0.11)
	const FLAMME := Color(1.0, 0.80, 0.44, 0.60)        # une opacité de 0,60 brille la nuit de sa propre couleur (toon.gdshaderinc)
	var tas := Tas.new()
	var places := flammes()
	for k in places.size():
		var f := places[k]
		var vers: Vector2 = VERS_RUE if LANTERNES[k][0] else VERS_PLACE
		var mur := f - Vector3(vers.x, 0, vers.y) * (float(LANTERNES[k][3]) - 0.05)
		var a := atan2(vers.x, vers.y)
		tas.barre(mur + Vector3(0, 0.40, 0), f + Vector3(0, 0.40, 0), 0.018, FER, 5)
		tas.barre(mur + Vector3(0, 0.12, 0), f.lerp(mur, 0.42) + Vector3(0, 0.40, 0), 0.013, FER, 5)
		tas.barre(f + Vector3(0, 0.26, 0), f + Vector3(0, 0.40, 0), 0.010, FER, 5)
		tas.boite(f, Vector3(0.17, 0.25, 0.17), FLAMME, a)
		tas.boite(f + Vector3(0, -0.14, 0), Vector3(0.21, 0.03, 0.21), FER, a)
		tas.boite(f + Vector3(0, 0.14, 0), Vector3(0.24, 0.03, 0.24), FER, a)
		tas.boule(f + Vector3(0, 0.17, 0), Vector3(0.10, 0.08, 0.10), FER, 6, 3)
		for coin in 4:
			var d := Vector3(0.093, 0, 0).rotated(Vector3.UP, a + PI * 0.25 + PI * 0.5 * coin) * 1.36
			tas.barre(f + d + Vector3(0, -0.13, 0), f + d + Vector3(0, 0.13, 0), 0.010, FER, 4)
	var mi := MeshInstance3D.new()
	mi.name = "Maison_Adam_lanternes"
	mi.mesh = tas.maillage(false)
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/toon_objet.gdshader")
	mi.material_override = m
	mi.visibility_range_end = 90.0
	racine.add_child(mi)


static func _figures(racine: Node3D) -> void:
	if not ResourceLoader.exists(FIGURES):
		return
	var n := (load(FIGURES) as PackedScene).instantiate() as Node3D
	n.name = "Maison_Adam_figures"
	racine.add_child(n)
	n.position = au_sol(COIN)
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		mi.material_override = peinture()
		mi.visibility_range_end = 70.0


# --- Les grands toits --------------------------------------------------------------------------------------------

## Le point d'une droite qui se trouve à `loin` devant la façade passant par `pied`.
static func _devant(a: Vector2, b: Vector2, pied: Vector2, vers: Vector2, loin: float) -> Vector2:
	var d := (b - a).normalized()
	return a + d * ((loin - (a - pied).dot(vers)) / d.dot(vers))


func _toits() -> void:
	const DEVANT := 1.02
	const FIN_NORD := -0.12
	var vers_est := Vector2((EST - FOND).y, -(EST - FOND).x).normalized() * -1.0
	if vers_est.dot(EST - COIN) < 0.0:
		vers_est = -vers_est
	var nord := -VERS_PLACE
	# Trois lignes par versant : l'égout qui se relève (le coyau), le pied du comble, le faîte.
	var faite := [(COIN + EST) * 0.5, (NORD + FOND) * 0.5]
	for cote in [[COIN, NORD, VERS_RUE], [EST, FOND, vers_est]]:
		var a: Vector2 = cote[0]
		var b: Vector2 = cote[1]
		var dehors: Vector2 = cote[2]
		var sort := 0.86 if dehors == VERS_RUE else 0.34
		var lignes := [[a + dehors * sort, b + dehors * sort, COMBLE - 0.16], [a + dehors * 0.12, b + dehors * 0.12, COMBLE + 0.42], [faite[0], faite[1], FAITE]]
		for k in 2:
			var q := []
			for l in [lignes[k], lignes[k + 1]]:
				q.append(au_sol(_devant(l[0], l[1], COIN, VERS_PLACE, DEVANT), l[2]))
				q.append(au_sol(_devant(l[0], l[1], NORD, nord, -FIN_NORD), l[2]))
			var vers := (q[1] - q[0] as Vector3).cross(q[2] - q[0]).normalized()
			if vers.y < 0.0:
				vers = -vers
			var u := Vector2.ZERO
			var de := Vector3(dehors.x, 0, dehors.y)
			var avant := t.v.size()
			t.triangle(q[0], q[2], q[3], vers, ARDOISE, de, Vector3.UP, Vector3.UP, u, u, u, ARDOISES)
			t.triangle(q[0], q[3], q[1], vers, ARDOISE, de, Vector3.UP, de, u, u, u, ARDOISES)
			des_versants.append(Vector2i(avant, t.v.size()))
			solides.append_array([q[0], q[2], q[3], q[0], q[3], q[1]])
			# La rive du grand pignon : une planche moulurée sous l'ardoise.
			var bas: Vector3 = q[0]
			var haut: Vector3 = q[2]
			for c in 2:
				t.barre(bas + Vector3(0, -0.12 - 0.13 * c, 0), haut + Vector3(0, -0.12 - 0.13 * c, 0), 0.10 - 0.02 * c, CHENE, 6)
			du_pignon[0].append(Vector2i(des_versants[-1].y, t.v.size()))
	# Le mur du nord et sa grande cheminée de brique, qu'on voit de loin.
	repere(au_sol((NORD + FOND) * 0.5), nord)
	var large := NORD.distance_to(FOND) * 0.5
	relief_plat(t, 0.0, COMBLE, PackedVector2Array([Vector2(-large, 0), Vector2(large, 0), Vector2(0, FAITE - COMBLE - 0.1)]), -0.3, 0.05, SCHISTE, true)
	bloc(t, -1.55, COMBLE, 1.95, 11.2, -0.75, 0.12, BRIQUE, true)
	bloc(t, -1.55, COMBLE + 11.2, 2.15, 0.20, -0.85, 0.22, PIERRE)
	bloc(t, -1.55, COMBLE + 10.5, 2.08, 0.14, -0.80, 0.17, BRIQUE.darkened(0.2))
	for k in 3:
		t.boule(p(-2.15 + 0.6 * k, COMBLE + 11.4, -0.32), Vector3(0.15, 0.45, 0.15), BRIQUE.lightened(0.1), 8, 1, true)


# --- La voisine du 17 --------------------------------------------------------------------------------------------

func _voisine() -> void:
	const EGOUT := 10.3
	const CIME := 16.4
	var demi := BOUT.distance_to(NORD) * 0.5
	repere(au_sol((BOUT + NORD) * 0.5), VERS_RUE)
	bloc(t, 0.0, -1.1, demi * 2.0, 1.15, -0.2, 0.14, SCHISTE, true)
	devanture(-demi + 0.22, 0.35)
	bloc(t, 1.05, -0.5, 1.0, 2.95, -0.1, 0.06, Color(0.20, 0.27, 0.24))
	bloc(t, 1.10, 2.45, 1.45, 0.75, -0.1, 0.08, CHENE)
	plaque(t, 0.64, 1.46, 2.58, 3.05, 0.09, PIERRE, PETITS_CARREAUX)
	for x in [-demi + 0.10, 0.46, demi - 0.14]:
		bloc(t, x, -0.5, 0.22, 3.7, -0.1, 0.18, CHENE)
	for e in [[3.4, 6.75, 0.20], [6.75, EGOUT, 0.30]]:
		var z: float = e[2]
		bloc(t, 0.0, e[0], demi * 2.0, e[1] - e[0], -0.2, z, CHAUX.darkened(0.06), true)
		sabliere(-demi, demi, e[0], z)
		panneau(-demi + 0.25, demi - 0.25, e[0] + 0.24, e[1] - 0.28, z)
		for x in [-demi + 0.13, demi - 0.13]:
			poteau(x, e[0] + 0.2, e[1] - 0.2, z, 0.22, false)
		fenetre(-0.70, 0.62, e[0] + 1.10, e[1] - 0.62, z)
	bloc(t, 0.0, EGOUT - 0.24, demi * 2.0, 0.24, -0.1, 0.44, CHENE)
	# Le toit : un versant vers la rue, l'autre vers la cour.
	for v in [[0.72, EGOUT - 0.12, -5.2, CIME, 1.0], [-10.9, EGOUT, -5.2, CIME, -1.0]]:
		var q := [p(-demi, v[1], v[0]), p(demi, v[1], v[0]), p(demi, v[3], v[2]), p(-demi, v[3], v[2])]
		var vers: Vector3 = (n * float(v[4]) * (CIME - EGOUT) + Vector3.UP * 5.6).normalized()
		var u := Vector2.ZERO
		t.triangle(q[0], q[1], q[2], vers, ARDOISE, n, n, Vector3.UP, u, u, u, ARDOISES)
		t.triangle(q[0], q[2], q[3], vers, ARDOISE, n, Vector3.UP, Vector3.UP, u, u, u, ARDOISES)
		solides.append_array([q[0], q[1], q[2], q[0], q[2], q[3]])
	repere(au_sol(BOUT - VERS_RUE * 5.2), Vector2(VERS_RUE.y, -VERS_RUE.x))
	relief_plat(t, 0.0, EGOUT, PackedVector2Array([Vector2(-5.7, 0), Vector2(5.7, 0), Vector2(0, CIME - EGOUT - 0.05)]), -0.2, 0.02, SCHISTE, true)
