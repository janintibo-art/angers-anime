extends "res://scripts/monuments.gd"
## Les trois maisons du roi René à l'ouest d'Angers : le manoir de Belligan et sa tourelle, le couvent de la Baumette et son
## cloître, la closerie de Chanzé et son cellier ; et, en aval, le pont de fer de Pruniers. Leurs murs et leurs toits sont dans donnees/ouest.bin (posés par
## outils/monuments_ouest.py) ; ici se sculpte ce qui les habille : croisées de tuffeau, lucarnes, chaînes d'angle, arcades,
## contreforts, clocheton. Les mesures viennent du relevé laser de l'IGN et des dossiers de l'Inventaire
## (outils/monuments/SOURCES.md) ; on s'en inspire, on ne les copie pas.

## Le niveau du sol de chacune, le même que dans outils/monuments_ouest.py.
const BELLIGAN := 6.1
const COUR := 9.4
const JARDIN := 9.6
const CHANZE := 3.4
const CELLIER := 4.2
## Le jardin du cloître, entre les galeries : sud-ouest, nord-ouest, nord-est, sud-est.
const CARRE: Array[Vector2] = [Vector2(-2380.96, 2195.10), Vector2(-2378.13, 2183.76), Vector2(-2364.18, 2189.99), Vector2(-2369.20, 2201.77)]
const SCHISTE := Color(0.60, 0.55, 0.49)
const BRIQUE := Color(0.72, 0.40, 0.29)
const BLANC := Color(0.95, 0.94, 0.90)
const BLEU := Color(0.18, 0.29, 0.60)
const ARDOISES := Vector2(32, 0)
## Un mur aveugle en moellons (toon.gdshaderinc) : style 1, famille 6, côté 1 ; la graine choisit les pierres.
const MOELLONS := 1 + 256 * (6 + 8)
## Au-delà, on ne voit plus que les grandes formes.
const PRES := 170.0
## Le pont de Pruniers, d'une rive à l'autre (monuments_ouest.py règle son tablier et ses piles, aux tiers).
const PONT: Array[Vector2] = [Vector2(-3100.0, 2881.0), Vector2(-2960.0, 2941.0)]
const ACIER := Color(0.37, 0.45, 0.47)


## Est-on sur le tablier de bois du pont de Pruniers ?
static func sur_les_planches(p: Vector3) -> bool:
	var ici := Vector2(p.x, p.z)
	return ici.distance_squared_to(Geometry2D.get_closest_point_to_segment(ici, PONT[0], PONT[1])) < 9.0


static func dresser(racine: Node3D, matiere: ShaderMaterial) -> void:
	for quoi in ["belligan", "baumette", "chanze", "pruniers"]:
		var m := new()
		m.t = Tas.new()
		m.fin = Tas.new()
		m.t.pentes = true
		m.fin.pentes = true
		m.call(quoi)
		m._rendre(racine, "Demeure_" + String(quoi), matiere, PRES)


# --- Ce qui sert aux trois ------------------------------------------------------------------------------------

## Un pan de moellons : un contour convexe, dans le plan de la façade, à la profondeur z.
func moellons(ou: Tas, contour: PackedVector2Array, z: float, graine := 3) -> void:
	var u2 := Vector2(MOELLONS + 8192.0 * graine, 90.0)
	var zero := Vector3.ZERO
	for i in range(1, contour.size() - 1):
		var a := contour[0]
		var b := contour[i]
		var c := contour[i + 1]
		ou.triangle(p(a.x, a.y, z), p(b.x, b.y, z), p(c.x, c.y, z), n, SCHISTE, zero, zero, zero,
				Vector2(a.x + 50.0, 90.0), Vector2(b.x + 50.0, 90.0), Vector2(c.x + 50.0, 90.0), u2)


## Se place devant le mur d'un pignon : `a` et `b` sont les deux bouts de l'égout, au bord du toit, qui déborde de vingt-deux
## centimètres. Rend sa demi-largeur.
func bout(a: Vector2, b: Vector2, niveau: float) -> float:
	var vers := Vector2((b - a).y, -(b - a).x).normalized()
	var ici := (a + b) * 0.5 - vers * 0.21
	repere(Vector3(ici.x, niveau, ici.y), vers)
	return a.distance_to(b) * 0.5


## Le pignon d'un comble, habillé de moellons, avec ses rampants de tuffeau.
func pignon(demi: float, pied: float, haut: float, graine := 3) -> void:
	const BORD := 0.24
	moellons(t, PackedVector2Array([Vector2(-demi, pied), Vector2(demi, pied), Vector2(0, pied + haut)]), BORD, graine)
	for c in [-1.0, 1.0]:
		poutre(t, c * (demi + 0.05), pied - 0.05, 0.0, pied + haut + 0.05, 0.30, BORD - 0.3, BORD + 0.07, PIERRE_CLAIRE)


## Une croisée : les petits carreaux, la croix de pierre, le jambage en dents de scie. `y` : son appui.
func croisee(x: float, y: float, large: float, haut: float, z := 0.0, croix := true) -> void:
	var d := large * 0.5
	plaque(t, x - d, x + d, y, y + haut, z + 0.03, PIERRE, PETITS_CARREAUX)
	var nb := maxi(int(haut / 0.42), 1)
	var pas := haut / nb
	for c in [-1.0, 1.0]:
		bloc(t, x + c * (d + 0.09), y, 0.18, haut, z, z + 0.11, PIERRE_CLAIRE)
		for k in range(0, nb, 2):
			bloc(fin, x + c * (d + 0.29), y + pas * k, 0.24, pas - 0.02, z, z + 0.05, PIERRE_CLAIRE)
	bloc(t, x, y + haut, large + 0.76, 0.28, z, z + 0.11, PIERRE_CLAIRE)
	bloc(t, x, y - 0.20, large + 0.56, 0.20, z, z + 0.17, PIERRE_CLAIRE)
	if croix:
		bloc(t, x, y, 0.13, haut, z + 0.02, z + 0.13, PIERRE_CLAIRE)
		bloc(t, x, y + haut * 0.60, large, 0.13, z + 0.02, z + 0.13, PIERRE_CLAIRE)


## Un petit jour d'escalier ou de cellier, dans son cadre de tuffeau.
func jour(x: float, y: float, large: float, haut: float, z := 0.0) -> void:
	plaque(t, x - large * 0.5, x + large * 0.5, y, y + haut, z + 0.03, PIERRE, PETITS_CARREAUX)
	for c in [-1.0, 1.0]:
		bloc(t, x + c * (large * 0.5 + 0.07), y - 0.14, 0.14, haut + 0.28, z, z + 0.09, PIERRE_CLAIRE)
	bloc(t, x, y - 0.14, large, 0.14, z, z + 0.09, PIERRE_CLAIRE)
	bloc(t, x, y + haut, large, 0.14, z, z + 0.09, PIERRE_CLAIRE)


## Les pierres claires qui tiennent les coins d'un mur, longues et courtes tour à tour.
func chaine(x: float, vers: float, pied: float, haut: float, z := 0.0, decale := 0) -> void:
	const PAS := 0.42
	for k in int((haut - pied) / PAS):
		var l := 0.62 if (k + decale) % 2 == 0 else 0.34
		bloc(fin, x + vers * l * 0.5, pied + PAS * k, l, PAS - 0.025, z, z + 0.045, PIERRE_CLAIRE)


## Une lucarne de pierre dressée sur le mur, sous son gâble. `pente` : celle du grand toit, où la petite s'enfonce ;
## `egout` : la hauteur où commence ce grand toit.
func lucarne(x: float, y: float, large: float, haut: float, gable: float, egout: float, pente: float, vitre: Vector2) -> void:
	const AVANT := 0.24
	var d := large * 0.5
	var haut_mur := y + haut
	var fond_mur := (haut_mur - egout) / pente + 0.3
	var fond_faite := (haut_mur + gable - egout) / pente + 0.3
	bloc(t, x, y, large, haut, -fond_mur, AVANT, PIERRE_CLAIRE, true)
	relief_plat(t, x, haut_mur, PackedVector2Array([Vector2(-d - 0.05, 0), Vector2(d + 0.05, 0), Vector2(0, gable)]), -0.2, AVANT + 0.03, PIERRE_CLAIRE, true)
	for c in [-1.0, 1.0]:
		var bas := Vector2(x + c * (d + 0.2), haut_mur - 0.2 * gable / d)
		var cime := Vector2(x, haut_mur + gable + 0.05)
		var q := [p(bas.x, bas.y, 0.02), p(cime.x, cime.y, 0.02), p(cime.x, cime.y, -fond_faite), p(bas.x, bas.y, -fond_mur)]
		var vers: Vector3 = (r * c * gable + Vector3.UP * d).normalized()
		var u := Vector2.ZERO
		t.triangle(q[0], q[1], q[2], vers, ARDOISE, r * c, Vector3.UP, Vector3.UP, u, u, u, ARDOISES)
		t.triangle(q[0], q[2], q[3], vers, ARDOISE, r * c, Vector3.UP, r * c, u, u, u, ARDOISES)
		solides.append_array([q[0], q[1], q[2], q[0], q[2], q[3]])
		poutre(t, bas.x, bas.y - 0.02, cime.x, cime.y + 0.02, 0.20, 0.0, AVANT + 0.12, PIERRE)
	if gable > 1.6:
		for k in 3:                 # les crochets de feuillage, puis le fleuron
			for c in [-1.0, 1.0]:
				var f := (k + 0.7) / 3.6
				fin.boule(p(x + c * d * (1.0 - f) + c * 0.14, haut_mur + gable * f + 0.12, AVANT), Vector3(0.10, 0.12, 0.10), PIERRE, 6, 3)
		t.boule(p(x, haut_mur + gable + 0.28, AVANT - 0.05), Vector3(0.14, 0.20, 0.14), PIERRE_CLAIRE, 7, 4)
		fin.boule(p(x, haut_mur + gable + 0.50, AVANT - 0.05), Vector3(0.07, 0.12, 0.07), PIERRE_CLAIRE, 6, 3)
	croisee(x, y + (haut - vitre.y) * 0.55, vitre.x, vitre.y, AVANT)


## Une souche de cheminée en brique, à cheval sur le mur du pignon.
func souche(x: float, y0: float, y1: float, large: float, epais: float, z := 0.2) -> void:
	bloc(t, x, y0, large, y1 - y0, z - epais, z, BRIQUE, true)
	bloc(t, x, y1, large + 0.16, 0.16, z - epais - 0.08, z + 0.08, PIERRE)
	bloc(t, x, y1 - 0.55, large + 0.10, 0.12, z - epais - 0.05, z + 0.05, BRIQUE.darkened(0.15))
	for k in int((y1 - y0 - 0.6) / 0.30):
		bloc(fin, x, y0 + 0.30 * k, large + 0.012, 0.03, z - epais - 0.006, z + 0.006, BRIQUE.lightened(0.18))
	for k in 2:
		t.boule(p(x + (k - 0.5) * large * 0.5, y1 + 0.16, z - epais * 0.5), Vector3(0.17, 0.42, 0.17), BRIQUE.darkened(0.1), 8, 1, true)


## Une fenêtre haute en arc brisé, avec son vitrail.
func lancette(x: float, y: float, large: float, naissance: float, sommet: float, z := 0.0) -> void:
	var c := arcade(large, naissance, sommet, true, 5)
	fond(t, x, y, c, z + 0.03, PIERRE_CLAIRE, VITRAIL)
	moulure(t, x, y, c, 0.22, z, z + 0.14, PIERRE_CLAIRE)
	bloc(t, x, y - 0.22, large + 0.6, 0.22, z, z + 0.2, PIERRE_CLAIRE)


# --- Belligan ---------------------------------------------------------------------------------------------------

const TOURELLE := Vector2(-2473.9, 3510.9)
const RAYON := 2.3
## La pente du grand toit : sept mètres de comble pour une demi-largeur de 4,56 m et son débord.
const PENTE_BELLIGAN := 1.47


func belligan() -> void:
	# La façade de l'ouest, que l'on voit de la Maine : deux travées de croisées sous leurs lucarnes, la tourelle au milieu.
	repere(Vector3(-2473.1, BELLIGAN, 3510.45), Vector2(-0.9967, -0.0807))
	for c in [-1.0, 1.0]:
		chaine(c * 8.67, -c, -0.4, 7.9)
	for x in [-5.35, 5.5]:
		croisee(x, 1.35, 1.36, 2.55)
		croisee(x, 5.30, 1.36, 2.0)
		lucarne(x, 7.95, 2.35, 4.35, 2.35, 8.2, PENTE_BELLIGAN, Vector2(1.36, 2.35))
	_tourelle()
	# La cour, à l'est : c'est par là que l'on entre (scripts/visites.gd), entre deux croisées, sous deux lucarnes plus sages.
	repere(Vector3(-2464.0, BELLIGAN, 3511.15), Vector2(0.9967, 0.0806))
	chaine(-8.67, 1.0, 5.6, 7.9)
	chaine(8.67, -1.0, 3.6, 7.9)
	for x in [-3.3, 2.7]:
		croisee(x, 1.35, 1.30, 2.3)
	for x in [-6.4, -3.3, 2.7, 6.2]:
		croisee(x, 5.35 if x > -6.0 else 6.0, 1.15 if x > -6.0 else 0.8, 1.85 if x > -6.0 else 1.1, 0.0, x > -6.0)
	for x in [-3.3, 2.7]:
		lucarne(x, 7.95, 2.1, 3.6, 1.5, 8.2, PENTE_BELLIGAN, Vector2(1.15, 1.9))
	# Les deux pignons, leurs cheminées de brique et le jour des galetas.
	pignon(bout(Vector2(-2472.60, 3501.56), Vector2(-2463.06, 3502.30), BELLIGAN), 8.2, 7.0, 5)
	souche(0.0, 13.6, 17.0, 2.0, 1.0)
	jour(1.9, 9.3, 0.55, 0.9, 0.25)
	for c in [-1.0, 1.0]:
		chaine(c * 4.55, -c, -0.4 if c > 0 else 3.8, 7.9, 0.0, 1)
	pignon(bout(Vector2(-2464.50, 3520.04), Vector2(-2474.04, 3519.30), BELLIGAN), 8.2, 7.0, 9)
	souche(0.0, 13.6, 17.9, 2.0, 1.0)
	jour(-2.0, 9.6, 0.55, 0.9, 0.25)
	chaine(-4.55, 1.0, -0.4, 7.9, 0.0, 1)
	# L'aile basse du sud : deux petites fenêtres vers la prairie, une vers les champs.
	pignon(bout(Vector2(-2468.23, 3523.19), Vector2(-2468.01, 3519.37), BELLIGAN), 5.4, 2.92, 12)
	jour(0.1, 1.5, 0.7, 1.05)
	jour(0.1, 3.7, 0.55, 0.75)
	repere(Vector3(-2465.55, BELLIGAN, 3523.35), Vector2(-0.1414, 0.9899))
	croisee(0.0, 1.35, 1.0, 1.5)
	jour(0.0, 3.8, 0.55, 0.75)
	repere(Vector3(-2462.75, BELLIGAN, 3520.15), Vector2(0.9951, 0.0981))
	croisee(0.6, 1.35, 0.95, 1.4, 0.0, false)
	pignon(bout(Vector2(-2438.04, 3506.62), Vector2(-2438.82, 3510.85), BELLIGAN), 2.7, 1.66, 6)


## La tourelle à huit pans : son escalier monte jusqu'aux galetas, et ses jours tournent avec lui.
func _tourelle() -> void:
	const COTES := 8
	const HAUT := 11.55
	const DECAL := -0.3126                                   # un pan regarde l'ouest, celui de la porte basse
	var plat := RAYON * cos(PI / COTES)
	var demi := RAYON * sin(PI / COTES)
	var centre := Vector3(TOURELLE.x, BELLIGAN, TOURELLE.y)
	for i in COTES:
		var a := DECAL + TAU * (i + 0.5) / COTES
		var dehors := Vector2(cos(a), sin(a))
		if dehors.x > 0.75:
			continue                                         # ce pan-là est dans la maison
		repere(centre + Vector3(dehors.x, 0, dehors.y) * plat, dehors)
		moellons(t, PackedVector2Array([Vector2(-demi, -0.8), Vector2(demi, -0.8), Vector2(demi, HAUT), Vector2(-demi, HAUT)]), 0.0, 3)
		_mur_solide([p(-demi, -0.8, -0.3), p(-demi, -0.8, 0.0), p(demi, -0.8, 0.0), p(demi, -0.8, -0.3)], HAUT + 0.8)
		for c in [-1.0, 1.0]:
			chaine(c * (demi + 0.02), -c, -0.3, HAUT, 0.0, i if c > 0 else i + 1)
		# Les jours de l'escalier : un par pan, de plus en plus haut.
		if absf(dehors.x + 0.9967) < 0.01:
			jour(0.0, 9.6, 0.42, 1.0)
			_ecu(0.0, 3.05, 0.0)
			_porte_close(0.0, 0.86)
		elif dehors.y > 0.5:
			jour(0.0, 7.5 if dehors.x < -0.3 else 4.4, 0.40, 1.1)
		elif dehors.y < -0.5:
			jour(0.0, 6.1 if dehors.x < -0.3 else 2.6, 0.40, 1.1)
	# La corniche, le toit en poivrière, la girouette aux couleurs d'Anjou.
	a_pans(t, centre, COTES, [[HAUT - 0.35, RAYON + 0.03], [HAUT, RAYON + 0.24], [HAUT + 0.12, RAYON + 0.24]], PIERRE_CLAIRE, DECAL)
	a_pans(t, centre, COTES, [[HAUT + 0.05, RAYON + 0.42], [HAUT + 0.9, RAYON - 0.10], [HAUT + 5.1, 0.0]], ARDOISE, DECAL, ARDOISES)
	var pointe := centre + Vector3(0, HAUT + 5.0, 0)
	t.barre(pointe, pointe + Vector3(0, 2.2, 0), 0.05, Color(0.16, 0.17, 0.22), 6)
	t.boule(pointe + Vector3(0, 0.55, 0), Vector3(0.20, 0.22, 0.20), DORE, 8, 5)
	t.boite(pointe + Vector3(0.45, 1.75, 0), Vector3(0.9, 0.46, 0.05), BLEU)
	t.boite(pointe + Vector3(0.45, 1.75, 0), Vector3(0.9, 0.11, 0.07), DORE)


## Un petit écu aux lis d'Anjou, sur sa tablette.
func _ecu(x: float, y: float, z: float) -> void:
	bloc(t, x, y - 0.12, 0.95, 0.12, z, z + 0.16, PIERRE_CLAIRE)
	relief_plat(t, x, y, PackedVector2Array([Vector2(-0.33, 0.85), Vector2(-0.33, 0.32), Vector2(0.0, 0.0), Vector2(0.33, 0.32), Vector2(0.33, 0.85)]), z, z + 0.10, BLEU)
	for q in [[-0.14, 0.60], [0.14, 0.60], [0.0, 0.34]]:
		lis(x + q[0], y + q[1], z + 0.11, 0.17)


## Une petite porte de planches, sa pierre de seuil, son linteau, son larmier. Elle reste fermée : on entre par la cour.
func _porte_close(x: float, large: float) -> void:
	bloc(t, x, -0.4, large + 0.5, 0.5, 0.0, 0.5, PIERRE)
	bloc(t, x, 0.1, large, 2.1, 0.0, 0.05, Color(0.30, 0.18, 0.11))
	for k in range(1, 5):
		bloc(fin, x + large * (k / 5.0 - 0.5), 0.1, 0.02, 2.1, 0.05, 0.065, Color(0.19, 0.11, 0.07))
	for c in [-1.0, 1.0]:
		bloc(t, x + c * (large * 0.5 + 0.10), -0.1, 0.20, 2.3, 0.0, 0.14, PIERRE_CLAIRE)
	bloc(t, x, 2.2, large + 0.40, 0.32, 0.0, 0.14, PIERRE_CLAIRE)
	bloc(t, x, 2.58, large + 0.62, 0.12, 0.0, 0.26, PIERRE_CLAIRE)
	fin.boule(p(x + large * 0.33, 1.15, 0.08), Vector3(0.05, 0.05, 0.03), Color(0.12, 0.12, 0.14), 6, 3)


# --- La Baumette ------------------------------------------------------------------------------------------------

func baumette() -> void:
	# Le chevet de l'église, vers l'amont : la grande baie et son remplage, entre deux contreforts.
	pignon(bout(Vector2(-2344.30, 2185.43), Vector2(-2349.44, 2193.82), COUR), 8.4, 6.8, 7)
	_grande_baie(0.0, 2.7)
	for c in [-1.0, 1.0]:
		contrefort(t, c * 4.25, 0.95, -3.4, [[1.6, 1.7], [5.6, 0.95]], PIERRE)
	t.barre(p(0, 15.2, 0.1), p(0, 16.9, 0.1), 0.07, PIERRE_CLAIRE, 5)
	bloc(t, 0.0, 16.25, 0.85, 0.15, 0.03, 0.17, PIERRE_CLAIRE)
	# Le flanc du nord tombe droit sur le quai : de gros contreforts le tiennent, comme en vrai.
	repere(Vector3(-2356.55, COUR, 2178.20), Vector2(0.5223, -0.8528))
	for x in [-13.3, -7.4, -1.5]:
		contrefort(t, x, 1.0, -3.6, [[1.2, 1.5], [5.4, 0.85]], PIERRE)
	for x in [3.6, 8.5, 13.4]:
		contrefort(t, x, 1.35, -7.4, [[-2.6, 2.9], [1.4, 1.9], [5.6, 0.95]], PIERRE)
	for x in [-10.4, -4.5, 1.1, 6.1, 11.0]:
		lancette(x, 2.4, 1.10, 2.7, 4.1)
	# Le pignon de l'ouest, au-dessus des petits toits.
	pignon(bout(Vector2(-2373.69, 2178.97), Vector2(-2368.55, 2170.58), COUR), 8.4, 6.8, 7)
	jour(0.0, 10.6, 0.7, 1.3, 0.25)
	_clocheton(Vector3(-2364.20, COUR, 2179.05))
	# L'aile de l'ouest : son bout sur la Maine, ses lucarnes vers le jardin.
	repere(Vector3(-2381.55, JARDIN, 2169.35), Vector2(0.2453, -0.9695))
	for x in [-3.3, 0.1, 3.5]:
		contrefort(t, x, 1.2, -7.6, [[-2.8, 2.7], [0.6, 1.7]], PIERRE)
	repere(Vector3(-2389.25, JARDIN, 2181.55), Vector2(-0.9661, -0.2588))
	for x in [-8.2, 0.0, 8.2]:
		lucarne(x, 7.2, 1.45, 1.9, 0.95, 7.4, 0.83, Vector2(0.8, 1.1))
	souche(-10.4, 9.4, 12.6, 1.5, 0.9, -3.4)
	souche(9.8, 9.4, 12.6, 1.5, 0.9, -3.4)
	# Le corps du sud, vers le jardin d'en haut.
	repere(Vector3(-2370.35, 19.0, 2210.95), Vector2(-0.4679, 0.8838))
	for x in [-6.0, -2.0, 2.0, 6.0]:
		lucarne(x, 5.4, 1.3, 1.6, 0.85, 5.6, 0.86, Vector2(0.7, 0.95))
	pignon(bout(Vector2(-2359.39, 2210.12), Vector2(-2362.62, 2215.29), 19.0), 5.6, 2.6, 4)
	jour(0.0, 5.7, 0.55, 0.8, 0.25)
	pignon(bout(Vector2(-2378.31, 2206.98), Vector2(-2375.08, 2201.91), 19.0), 5.6, 2.57, 8)
	# Le long corps du sud-ouest, entre les deux jardins.
	pignon(bout(Vector2(-2381.96, 2197.60), Vector2(-2374.69, 2202.13), 15.6), 6.6, 2.57, 11)
	jour(0.0, 6.7, 0.6, 0.85, 0.25)
	pignon(bout(Vector2(-2389.87, 2224.34), Vector2(-2396.49, 2217.72), 15.6), 6.6, 2.7, 13)
	jour(0.0, 6.7, 0.6, 0.85, 0.25)
	_cloitre()
	_porte_du_cloitre()


## Deux lancettes et un oculus sous un grand arc.
func _grande_baie(x: float, y: float) -> void:
	var c := arcade(2.7, 3.0, 5.35, true, 8)
	fond(t, x, y, c, 0.03, PIERRE_CLAIRE, VITRAIL)
	moulure(t, x, y, c, 0.34, 0.0, 0.26, PIERRE_CLAIRE)
	moulure(fin, x, y, arcade(3.38, 3.0, 5.95, true, 8), 0.10, 0.0, 0.36, PIERRE)
	bloc(t, x, y - 0.30, 3.6, 0.30, 0.0, 0.40, PIERRE_CLAIRE)
	bloc(t, x, y, 0.16, 3.2, 0.03, 0.18, PIERRE_CLAIRE)
	for cote in [-1.0, 1.0]:
		moulure(t, x + cote * 0.68, y, arcade(1.12, 2.6, 3.55, true, 5), 0.09, 0.03, 0.17, PIERRE_CLAIRE)
	moulure(t, x, y + 4.15, cercle(0.40, 14), 0.10, 0.03, 0.17, PIERRE_CLAIRE)


## Le petit clocher d'ardoise, à cheval sur le faîte : on l'aperçoit de l'autre rive.
func _clocheton(ici: Vector3) -> void:
	const COTES := 8
	a_pans(t, ici, COTES, [[13.6, 1.25], [15.7, 1.15]], ARDOISE, 0.0, ARDOISES, false)
	a_pans(t, ici, COTES, [[15.7, 1.30], [15.85, 1.30], [15.85, 0.0]], PIERRE_CLAIRE, 0.0, Vector2.ZERO, false)
	for k in COTES:
		var a := TAU * k / COTES
		var pied := ici + Vector3(cos(a) * 0.95, 15.8, sin(a) * 0.95)
		t.barre(pied, pied + Vector3(0, 1.75, 0), 0.075, BOIS.lightened(0.25), 6)
	t.boule(ici + Vector3(0, 16.65, 0), Vector3(0.40, 0.42, 0.40), BRONZE, 10, 5)
	t.barre(ici + Vector3(0, 17.0, 0), ici + Vector3(0, 17.5, 0), 0.05, BOIS, 5)
	a_pans(t, ici, COTES, [[17.5, 0.0], [17.5, 1.38], [17.62, 1.38]], PIERRE_CLAIRE, 0.0, Vector2.ZERO, false)
	a_pans(t, ici, COTES, [[17.62, 1.34], [18.3, 0.78], [22.4, 0.0]], ARDOISE, 0.0, ARDOISES, false)
	t.barre(ici + Vector3(0, 22.2, 0), ici + Vector3(0, 23.8, 0), 0.045, DORE, 5)
	t.boite(ici + Vector3(0, 23.25, 0), Vector3(0.62, 0.09, 0.09), DORE, 0.55)


## Les quatre galeries : des arcs de tuffeau sur un mur bas, ouvert au milieu de chaque côté vers le jardin.
func _cloitre() -> void:
	const EGOUT := 4.0
	const DEMI := 0.20                                       # la moitié de l'épaisseur du mur d'arcades
	const APPUI := 0.72
	var centre := (CARRE[0] + CARRE[1] + CARRE[2] + CARRE[3]) * 0.25
	for k in 4:
		var a := CARRE[k]
		var b := CARRE[(k + 1) % 4]
		var l := a.distance_to(b)
		var nb := int(l / 2.3) | 1                           # un nombre impair : une arche au milieu
		var pas := l / nb
		var ouvre := pas - 0.52
		var milieu := (a + b) * 0.5
		var dedans := Vector2(-(b - a).y, (b - a).x).normalized()
		if dedans.dot(centre - milieu) < 0.0:
			dedans = -dedans
		var baies := []
		for i in nb:
			@warning_ignore("integer_division")
			baies.append([-l * 0.5 + pas * (i + 0.5), 0.0 if i == nb / 2 else APPUI, ouvre, 2.35 - (0.0 if i == nb / 2 else APPUI), 0.0, false])
		for baie_ in baies:
			baie_[4] = float(baie_[3]) + minf(ouvre * 0.5, 0.95)
		for cote in [1.0, -1.0]:
			repere(Vector3(milieu.x, COUR, milieu.y), dedans * cote)
			var courbes := mur_perce(t, -l * 0.5, l * 0.5, -0.4, EGOUT, DEMI, baies, PIERRE)
			for i in nb:
				moulure(t, baies[i][0], baies[i][1], courbes[i], 0.13, 0.0, DEMI + 0.06, PIERRE_CLAIRE)
			for i in nb + 1:                                 # le chapiteau de chaque pile
				bloc(fin, -l * 0.5 + pas * i, 2.27, 0.66, 0.13, 0.0, DEMI + 0.09, PIERRE_CLAIRE)
			bloc(t, 0.0, EGOUT - 0.22, l + 0.4, 0.22, 0.0, DEMI + 0.10, PIERRE_CLAIRE)
		for i in nb:
			@warning_ignore("integer_division")
			if i != nb / 2:
				bloc(t, baies[i][0], APPUI - 0.02, ouvre + 0.1, 0.09, -DEMI - 0.10, DEMI + 0.10, PIERRE_CLAIRE)
				_mur_solide([p(baies[i][0] - pas * 0.5, -0.4, -DEMI), p(baies[i][0] - pas * 0.5, -0.4, DEMI), p(baies[i][0] + pas * 0.5, -0.4, DEMI), p(baies[i][0] + pas * 0.5, -0.4, -DEMI)], APPUI + 0.47)
		for i in nb + 1:
			var x := -l * 0.5 + pas * i
			_mur_solide([p(x - 0.27, -0.4, -DEMI), p(x - 0.27, -0.4, DEMI), p(x + 0.27, -0.4, DEMI), p(x + 0.27, -0.4, -DEMI)], EGOUT + 0.4)
	_puits(Vector3(centre.x, COUR, centre.y))


## Le puits du jardin : sa margelle, sa potence de fer, son seau.
func _puits(ici: Vector3) -> void:
	const FER := Color(0.13, 0.14, 0.18)
	repere(ici, Vector2(0.0, 1.0))
	a_pans(t, ici, 8, [[-0.4, 0.92], [0.14, 0.92], [0.14, 0.80], [0.80, 0.76], [0.80, 0.86], [0.92, 0.86], [0.92, 0.56], [0.4, 0.56]], PIERRE_CLAIRE, PI / 8.0)
	a_pans(t, ici, 8, [[0.4, 0.56], [0.4, 0.0]], CREUX, PI / 8.0)
	for c in [-1.0, 1.0]:
		t.barre(p(c * 0.70, 0.9, 0.0), p(c * 0.54, 2.15, 0.0), 0.032, FER, 6)
		t.barre(p(c * 0.54, 2.15, 0.0), p(0.0, 2.60, 0.0), 0.032, FER, 6)
	t.boule(p(0.0, 2.68, 0.0), Vector3(0.08, 0.12, 0.08), DORE, 7, 4)
	fin.barre(p(0.0, 2.58, 0.0), p(0.0, 1.44, 0.0), 0.010, Color(0.55, 0.44, 0.28), 5)
	fin.boule(p(0.0, 1.06, 0.0), Vector3(0.16, 0.32, 0.16), BOIS.lightened(0.22), 9, 1, true)
	fin.boule(p(0.0, 1.30, 0.0), Vector3(0.17, 0.05, 0.17), FER, 9, 1, true)
	# Des fleurs dans les carrés de buis (outils/monuments_ouest.py), chacun de sa couleur.
	const FLEURS := [Color(0.93, 0.33, 0.36), Color(0.98, 0.80, 0.28), Color(0.62, 0.42, 0.86), Color(0.97, 0.62, 0.76)]
	for k in 4:
		var s := 0.235 if k < 2 else 0.765
		var v := 0.235 if k % 2 == 0 else 0.765
		for i in 13:
			var a := i * 2.4
			var u := Vector2(s + 0.095 * cos(a) * sqrt(i / 13.0), v + 0.095 * sin(a) * sqrt(i / 13.0))
			var q := CARRE[0].lerp(CARRE[1], u.y).lerp(CARRE[3].lerp(CARRE[2], u.y), u.x)
			var sol := Vector3(q.x, Relief.hauteur(q.x, q.y), q.y)
			var haut := 0.32 + 0.16 * absf(sin(i * 5.1))
			fin.barre(sol, sol + Vector3(0, haut, 0), 0.02, Color(0.30, 0.52, 0.22), 4)
			fin.boule(sol + Vector3(0, haut, 0), Vector3(0.10, 0.08, 0.10), FLEURS[k].lightened(0.12 * (i % 3)), 6, 3)


## La porte du cloître : un arc entre deux ailes, au bas de l'allée.
func _porte_du_cloitre() -> void:
	const HAUT := 4.3
	for cote in [1.0, -1.0]:
		repere(Vector3(-2383.1, COUR, 2197.2), Vector2(-0.504, 0.8637) * cote)
		var courbes := mur_perce(t, -1.45, 1.45, -0.5, HAUT, 0.26, [[0.0, 0.0, 1.9, 2.25, 3.2, false]], PIERRE)
		moulure(t, 0.0, 0.0, courbes[0], 0.24, 0.0, 0.34, PIERRE_CLAIRE)
		bloc(t, 0.0, HAUT, 3.1, 0.18, 0.0, 0.42, PIERRE_CLAIRE)
		if cote > 0.0:
			_ecu(0.0, 3.32, 0.27)
	for c in [-1.0, 1.0]:
		_mur_solide([p(c * 1.2 - 0.25, -0.5, -0.26), p(c * 1.2 - 0.25, -0.5, 0.26), p(c * 1.2 + 0.25, -0.5, 0.26), p(c * 1.2 + 0.25, -0.5, -0.26)], HAUT + 0.6)


# --- Chanzé -----------------------------------------------------------------------------------------------------

func chanze() -> void:
	# Le logis : une grosse cheminée de brique sur chaque faîte, et des lucarnes blanches.
	repere(Vector3(-2441.65, CHANZE, 2241.55), Vector2(0.9824, 0.1865))
	souche(0.0, 7.4, 10.2, 1.7, 0.9)
	jour(0.0, 6.2, 0.7, 0.9, 0.25)
	repere(Vector3(-2453.50, CHANZE, 2231.40), Vector2(-0.9731, -0.2305))
	souche(0.0, 6.8, 9.6, 1.6, 0.9)
	# Le cellier : un pignon de moellons troué de petites fenêtres à volets blancs, comme on le voit de la cour.
	pignon(bout(Vector2(-2434.30, 2234.27), Vector2(-2430.57, 2228.30), CELLIER), 3.1, 3.2, 14)
	for q in [[-1.6, 1.2, 0.0], [1.5, 1.2, 0.0], [0.0, 3.6, 0.25]]:
		_volets(q[0], q[1], 0.75, 0.8, q[2])
	pignon(bout(Vector2(-2415.80, 2237.53), Vector2(-2419.53, 2243.50), CELLIER), 3.1, 3.2, 14)
	_volets(0.0, 3.6, 0.75, 0.8, 0.25)
	repere(Vector3(-2426.80, CELLIER, 2238.70), Vector2(-0.5300, 0.8480))
	for x in [-5.4, 5.2]:
		_volets(x, 1.2, 0.8, 0.85, 0.0)
	# Trois fûts à la porte : le vin du roi partait jusqu'en Provence.
	for q in [[2.35, 0.95], [3.15, 0.75], [2.75, 1.55]]:
		_tonneau(p(q[0], 0.0, q[1]))


## Une petite fenêtre et ses deux volets de bois peint, rabattus sur le mur.
func _volets(x: float, y: float, large: float, haut: float, z: float) -> void:
	jour(x, y, large, haut, z)
	for c in [-1.0, 1.0]:
		var ou: float = x + float(c) * (large * 0.5 + 0.17 + large * 0.24)
		bloc(t, ou, y - 0.04, large * 0.48, haut + 0.08, z + 0.02, z + 0.07, BLANC)
		for k in 2:
			bloc(fin, ou, y + haut * (0.2 + 0.5 * k), large * 0.46, 0.05, z + 0.07, z + 0.09, BLANC.darkened(0.15))


## Un fût debout.
func _tonneau(ici: Vector3) -> void:
	ici.y = Relief.hauteur(ici.x, ici.z)
	const CHENE := Color(0.47, 0.30, 0.17)
	a_pans(t, ici, 12, [[0.0, 0.27], [0.45, 0.36], [0.90, 0.27], [0.90, 0.24], [0.86, 0.0]], CHENE)
	for y in [0.10, 0.28, 0.62, 0.80]:
		var large := 0.285 + 0.075 * (1.0 - absf(y - 0.45) / 0.45)
		a_pans(fin, ici, 12, [[y - 0.025, large], [y + 0.025, large]], Color(0.17, 0.17, 0.20), 0.0, Vector2.ZERO, false)


# --- Le pont de Pruniers --------------------------------------------------------------------------------------

## Le vieux pont de fer du Petit Anjou : trois travées de cinquante mètres, deux poutres en treillis, un tablier de planches. Le
## train ne passe plus ; les promeneurs et les vélos, si. L'allure du treillis est supposée.
func pruniers() -> void:
	const PANNEAUX := 30
	const COTE := 2.80                                       # du milieu du tablier à l'axe de chaque poutre
	const HAUT := 5.4
	var long := PONT[0].distance_to(PONT[1])
	var u := (PONT[1] - PONT[0]) / long
	var y0 := Relief.hauteur(PONT[0].x, PONT[0].y)
	var y1 := Relief.hauteur(PONT[1].x, PONT[1].y)
	var travers := Vector3(-u.y, 0, u.x)
	var sens := Vector3(u.x, (y1 - y0) / long, u.y).normalized()
	var lieu := func(k: float, cote: float, haut: float) -> Vector3:
		var q := PONT[0] + u * (long * k / PANNEAUX)
		return Vector3(q.x, y0 + (y1 - y0) * k / PANNEAUX + haut, q.y) + travers * cote
	t.niveau = snappedf(y0, 1.0 / 32.0)
	fin.niveau = t.niveau
	for c: float in [-COTE, COTE]:
		var dedans := c - signf(c) * 0.16
		fer(t, lieu.call(0.0, c, -0.05), lieu.call(PANNEAUX, c, -0.05), travers, 0.26, 0.62)
		fer(t, lieu.call(0.0, c, HAUT), lieu.call(PANNEAUX, c, HAUT), travers, 0.30, 0.34)
		for h: float in [0.62, 1.10]:
			fer(t, lieu.call(0.0, dedans, h), lieu.call(PANNEAUX, dedans, h), travers, 0.05, 0.07, ACIER.darkened(0.25))
		for k in PANNEAUX + 1:
			var gros := 0.34 if k % 10 == 0 else 0.20
			fer(t, lieu.call(k, c, 0.0), lieu.call(k, c, HAUT), travers, 0.22, gros)
			for h: float in [0.36, HAUT - 0.30]:
				fer(fin, lieu.call(k - 0.055, c, h), lieu.call(k + 0.055, c, h), travers, 0.30, 0.42, ACIER.lightened(0.10))
			if k < PANNEAUX:
				fer(t, lieu.call(k, c - 0.05, 0.2), lieu.call(k + 1, c - 0.05, HAUT - 0.1), travers, 0.07, 0.15)
				fer(t, lieu.call(k, c + 0.05, HAUT - 0.1), lieu.call(k + 1, c + 0.05, 0.2), travers, 0.07, 0.15)
	# Au-dessus des têtes, les entretoises ; à chaque bout de travée, un portique.
	for k in PANNEAUX + 1:
		fer(t, lieu.call(k, -COTE, HAUT), lieu.call(k, COTE, HAUT), sens, 0.16, 0.20)
		if k < PANNEAUX:
			for c: float in [-COTE, COTE]:
				fer(fin, lieu.call(k, c, HAUT + 0.05), lieu.call(k + 1, -c, HAUT + 0.05), Vector3.UP, 0.05, 0.10)
		if k % 10 == 0:
			fer(t, lieu.call(k, -COTE, HAUT - 0.95), lieu.call(k, COTE, HAUT - 0.95), sens, 0.12, 0.16)
			for c: float in [-COTE, COTE]:
				fer(t, lieu.call(k, c, HAUT - 1.9), lieu.call(k, c * 0.62, HAUT - 0.95), sens, 0.10, 0.14)
				for m in 4:
					var a := COTE * (0.5 * m - 1.0)
					var montant := [HAUT - 0.95, HAUT] if c > 0.0 else [HAUT, HAUT - 0.95]
					fer(fin, lieu.call(k, a, montant[0]), lieu.call(k, a + COTE * 0.5, montant[1]), sens, 0.05, 0.08)
	# Les planches, posées sur la chaussée, chacune de sa teinte ; elles dépassent un peu, sur la rive gauche.
	var nb := int((long + 2.8) / 0.5)
	for i in nb:
		var a := i * 0.5 * PANNEAUX / long
		var b := (i + 0.93) * 0.5 * PANNEAUX / long
		var bois := Color(0.60, 0.45, 0.30).lerp(Color(0.47, 0.34, 0.23), float((i * 7919) % 97) / 97.0)
		var q: Array = [lieu.call(a, -2.42, 0.035), lieu.call(b, -2.42, 0.035), lieu.call(b, 2.42, 0.035), lieu.call(a, 2.42, 0.035)]
		var zero := Vector3.ZERO
		t.triangle(q[0], q[1], q[2], Vector3.UP, bois, zero, zero, zero)
		t.triangle(q[0], q[2], q[3], Vector3.UP, bois, zero, zero, zero)


## Une barre d'acier d'un point à un autre. `cote` : vers où regarde sa face, épaisse de `epais` ; `large` : l'autre mesure.
func fer(ou: Tas, a: Vector3, b: Vector3, cote: Vector3, epais: float, large: float, col := ACIER) -> void:
	var dessus := cote.cross(b - a).normalized()
	var zero := Vector3.ZERO
	for f in [[cote, dessus, epais, large], [-cote, dessus, epais, large], [dessus, cote, large, epais], [-dessus, cote, large, epais]]:
		var vers: Vector3 = f[0]
		var e := vers * float(f[2]) * 0.5
		var w := (f[1] as Vector3) * float(f[3]) * 0.5
		ou.triangle(a + e - w, b + e - w, b + e + w, vers, col, zero, zero, zero)
		ou.triangle(a + e - w, b + e + w, a + e + w, vers, col, zero, zero, zero)
	# Ses deux bouts.
	var c := cote * epais * 0.5
	var h := dessus * large * 0.5
	for q: Vector3 in [a, b]:
		var vers := (b - a).normalized() * (1.0 if q == b else -1.0)
		ou.triangle(q - c - h, q + c - h, q + c + h, vers, col, zero, zero, zero)
		ou.triangle(q - c - h, q + c + h, q - c + h, vers, col, zero, zero, zero)
