extends Node3D
## La gare Saint-Laud : façade et marquise, horloge à l'heure, panneau des départs, quais, rails et
## heurtoirs, gare routière, et le train des Chemins de Fer Approximatifs, qui part de temps en
## temps, réfléchit, et revient. Le tracé des voies et des quais vient d'OpenStreetMap
## (donnees/angers_centre.json, rubrique « gare ») ; le bâtiment et la compagnie sont inventés.

const Tas := preload("res://scripts/maillage.gd")
const Modeles := preload("res://scripts/modeles.gd")
const Vie := preload("res://scripts/vie.gd")
const Phares := preload("res://scripts/phares.gd")
const Relief := preload("res://scripts/relief.gd")
const TEXTES := "res://donnees/transports.json"

const PIERRE := 0xF1E6CF
const PIERRE_SOMBRE := 0xDACBAE
const NUIT := 0x2F3B55
const ACIER := 0x46566B
const OR := 0xE2B84A
const GRAVIER := 0xBDB1A2
const QUAI := 0xDAD5CC
const HAUTEUR_QUAI := 0.38
const COULEUR_TRAIN := 0xC8553D

## Le train : longueur d'une voiture avec son soufflet, allure, et ce qui rythme ses hésitations.
const PAS_VOITURE := 19.45
const ALLURE_TRAIN := 13.0
const ATTENTE_A_QUAI := 80.0
const HESITATION := 14.0

var reglages: Dictionary
## Donné par principal.gd : le train freine devant lui.
var joueur: Node3D = null
## Ce qu'on peut examiner ici : [sorte, position, angle], ramassé par histoire.gd.
var curiosites: Array = []
## Le train, pour les curieux : position du milieu de la rame et son humeur (« quai », « part », « doute », « revient »).
var humeur := "quai"
var allure := 0.0                # en mètres par seconde ; sons.gd l'écoute
## Où se tient le chef de gare : à côté du panneau des départs, pour surveiller les excuses.
var poste_du_chef := Vector3.ZERO

var _quai_un := []               # les deux bouts de la façade, côté quai 1
var _quais: Array[PackedVector2Array] = []
var _rampes: Array = []          # [bas x, bas z, haut x, haut z, largeur]
var _mat: ShaderMaterial
var _mat_vehicules: ShaderMaterial
var _mat_sol: ShaderMaterial
var _aiguilles: Array = []       # [pivot, « heure » ou « minute »]
var _colonnes: Array = []        # colonnes du panneau des départs
var _departs: Array = []
var _tour_panneau := 0.0
var _rang_panneau := 0
var _derniere_minute := -1
var _voitures: Array = []        # [noeud, corps, retournée]
var _trajet: Vie.Chemin
var _d := 0.0                    # distance entre le heurtoir et le nez du train
var _attente := 25.0


func _init(p_reglages: Dictionary) -> void:
	reglages = p_reglages
	name = "Gare"
	var contour := ShaderMaterial.new()
	contour.shader = preload("res://shaders/contour.gdshader")
	contour.set_shader_parameter("epaisseur_min", 0.012)
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/toon.gdshader")
	_mat.set_shader_parameter("matiere", reglages.get("matiere", 1.0))
	_mat.next_pass = contour
	_mat_vehicules = Vie.matiere_des_vehicules(contour)
	_mat_sol = ShaderMaterial.new()
	_mat_sol.shader = preload("res://shaders/toon_sol.gdshader")
	_mat_sol.set_shader_parameter("lueur_bord", 0.0)
	_mat_sol.set_shader_parameter("matiere", reglages.get("matiere", 1.0))


static func c(hex: int) -> Color:
	return Tas.couleur(hex)


func construire(gare: Dictionary) -> void:
	# La gare est d'un seul tenant, de plain-pied : tout se compte depuis le trottoir de la façade.
	if (gare.get("facade", []) as Array).size() == 2:
		var devant := Vector2(gare["facade"][0][0], gare["facade"][0][1]).lerp(Vector2(gare["facade"][1][0], gare["facade"][1][1]), 0.5)
		position.y = Relief.hauteur(devant.x, devant.y)
	var textes: Dictionary = {}
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(TEXTES))
	if lu is Dictionary:
		textes = (lu as Dictionary).get("gare", {})
	_departs = textes.get("departs", [])
	_voies(gare.get("voies", []))
	_butoirs_et_rampes(gare.get("heurtoirs", []), gare.get("rampes", []))
	if (gare.get("facade", []) as Array).size() == 2:
		_facade(gare["facade"], textes)
	if (gare.get("facade_quais", []) as Array).size() == 2:
		_facade_des_quais(gare["facade_quais"], textes)
	_panneaux_des_quais(textes)
	_rampes = gare.get("rampes", [])
	for plat in gare.get("quais", []):
		var contour := PackedVector2Array()
		for i in range(0, (plat as Array).size() - 1, 2):
			contour.append(Vector2(plat[i], plat[i + 1]))
		_quais.append(contour)
	_gare_routiere(textes.get("bus_gares", []))
	if (gare.get("train", []) as Array).size() > 4:
		_train(gare["train"])
	# Le reste du jeu les cherche dans la ville, pas dans le repère de la gare.
	for c_ in curiosites:
		c_[1] += position
	poste_du_chef += position


func _poser(t: Tas, parent: Node3D, materiau: Material, contour := true, portee := 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(contour)
	mi.material_override = materiau
	if portee > 0.0:
		mi.visibility_range_end = portee
		mi.visibility_range_end_margin = 20.0
	if materiau != _mat:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


func _solide(parent: Node3D, forme: Shape3D, ou: Transform3D) -> void:
	var corps := parent.get_node_or_null("Solide") as StaticBody3D
	if corps == null:
		corps = StaticBody3D.new()
		corps.name = "Solide"
		corps.collision_layer = 1
		parent.add_child(corps)
	var cs := CollisionShape3D.new()
	cs.shape = forme
	cs.transform = ou
	corps.add_child(cs)


func _bloc_solide(parent: Node3D, centre: Vector3, taille: Vector3, angle := 0.0) -> void:
	var b := BoxShape3D.new()
	b.size = taille
	_solide(parent, b, Transform3D(Basis(Vector3.UP, angle), centre))


## Lettres en relief, qui restent lisibles la nuit comme une enseigne allumée.
func _lettres(parent: Node3D, texte: String, ou: Vector3, haut: float, couleur: Color, epais := 0.10) -> MeshInstance3D:
	var tm := TextMesh.new()
	tm.text = texte
	tm.font_size = 100
	tm.pixel_size = haut / 72.0
	tm.depth = epais
	tm.curve_step = 2.0
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = couleur
	var mi := MeshInstance3D.new()
	mi.mesh = tm
	mi.material_override = m
	mi.position = ou
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


## Écriteau plat : il se lit depuis +Z dans le repère de son parent.
func _ecriteau(parent: Node3D, texte: String, ou: Vector3, haut: float, couleur := Color(1, 1, 1), aligne := HORIZONTAL_ALIGNMENT_CENTER, angle := 0.0, portee := 60.0) -> Label3D:
	var l := Label3D.new()
	l.text = texte
	l.font_size = 64
	l.pixel_size = haut / 46.0
	l.outline_size = 0
	l.modulate = couleur
	l.double_sided = false
	l.horizontal_alignment = aligne
	l.position = ou
	l.rotation.y = angle
	l.visibility_range_end = portee
	l.visibility_range_end_margin = 10.0
	l.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	l.add_to_group("ecriteaux")
	parent.add_child(l)
	return l


# --- Voies, heurtoirs, rampes --------------------------------------------------------------

## Un ruban de ballast et de traverses par voie (shaders/voie.gdshader), et deux rails en relief.
func _voies(voies: Array) -> void:
	var rubans := {}
	var rails := {}
	var acier := c(0xC9CFD8)
	var rouille := c(0x8A6650)
	var gravier := c(GRAVIER)
	var z := Vector3.ZERO
	for k in voies.size():
		var plat: Array = voies[k]
		var pts: Array[Vector3] = []
		for i in range(0, plat.size(), 2):
			var p := Vector3(plat[i], 0, plat[i + 1])
			if pts.is_empty():
				pts.append(_sur_le_ballast(p))
			elif Vector2(pts[-1].x - p.x, pts[-1].z - p.z).length() > 0.2:
				# Au bout de la gare, le sol ondule un peu : la voie l'épouse.
				var avant := pts[-1]
				var morceaux := ceili(Vector2(avant.x - p.x, avant.z - p.z).length() / 20.0)
				for m in range(1, morceaux + 1):
					pts.append(_sur_le_ballast(avant.lerp(p, float(m) / morceaux)))
		if pts.size() < 2:
			continue
		# À chaque point, la direction de travers : moyenne des deux tronçons voisins.
		var travers: Array[Vector3] = []
		for i in pts.size():
			var d := Vector3.ZERO
			if i > 0:
				d += (pts[i] - pts[i - 1]).normalized()
			if i < pts.size() - 1:
				d += (pts[i + 1] - pts[i]).normalized()
			d = d.normalized()
			travers.append(Vector3(-d.z, 0, d.x))
		var y := 0.075 + 0.0025 * (k % 8)
		var parcouru := 0.0
		for i in pts.size() - 1:
			var a := pts[i]
			var b := pts[i + 1]
			var l := a.distance_to(b)
			var case := Vector2i(floori((a.x + b.x) / 320.0), floori((a.z + b.z) / 320.0))
			if not rubans.has(case):
				rubans[case] = Tas.new()
				rails[case] = Tas.new()
			var t: Tas = rubans[case]
			var h := Vector3(0, y, 0)
			var a0 := a - travers[i] * 1.7 + h
			var a1 := a + travers[i] * 1.7 + h
			var b0 := b - travers[i + 1] * 1.7 + h
			var b1 := b + travers[i + 1] * 1.7 + h
			var fin := parcouru + l
			t.triangle(a0, a1, b1, Vector3.UP, gravier, z, z, z, Vector2(-1.7, parcouru), Vector2(1.7, parcouru), Vector2(1.7, fin))
			t.triangle(a0, b1, b0, Vector3.UP, gravier, z, z, z, Vector2(-1.7, parcouru), Vector2(1.7, fin), Vector2(-1.7, fin))
			parcouru = fin
			var r: Tas = rails[case]
			for cote in [-0.72, 0.72]:
				for bord in [-0.04, 0.04]:
					var pa: Vector3 = a + travers[i] * (cote + bord)
					var pb: Vector3 = b + travers[i + 1] * (cote + bord)
					var haut := Vector3(0, 0.235, 0)
					var n := travers[i] * signf(bord)
					r.triangle(pa + h, pb + h, pb + haut, n, rouille, z, z, z)
					r.triangle(pa + h, pb + haut, pa + haut, n, rouille, z, z, z)
				var g0: Vector3 = a + travers[i] * (cote - 0.04) + Vector3(0, 0.235, 0)
				var g1: Vector3 = a + travers[i] * (cote + 0.04) + Vector3(0, 0.235, 0)
				var g2: Vector3 = b + travers[i + 1] * (cote + 0.04) + Vector3(0, 0.235, 0)
				var g3: Vector3 = b + travers[i + 1] * (cote - 0.04) + Vector3(0, 0.235, 0)
				r.triangle(g0, g1, g2, Vector3.UP, acier, z, z, z)
				r.triangle(g0, g2, g3, Vector3.UP, acier, z, z, z)
	var mat_voie := ShaderMaterial.new()
	mat_voie.shader = preload("res://shaders/voie.gdshader")
	var portee: float = maxf(float(reglages.get("distance_objets", 300.0)) * 1.6, 260.0)
	for case in rubans:
		_poser(rubans[case], self, mat_voie, false, portee)
		_poser(rails[case], self, _mat_sol, false, portee * 0.6)


## Le point du sol sous une voie, dans le repère de la gare.
func _sur_le_ballast(p: Vector3) -> Vector3:
	return Vector3(p.x, clampf(Relief.hauteur(p.x, p.z) - position.y, -0.6, 0.1), p.z)


func _butoirs_et_rampes(heurtoirs: Array, rampes: Array) -> void:
	var t := Tas.new()
	var rouge := c(0xD8342E)
	for h in heurtoirs:
		var pied := Vector3(h[0], 0, h[1])
		var avant := Vector3(cos(h[2]), 0, sin(h[2]))
		var cote := Vector3(-avant.z, 0, avant.x)
		var angle := atan2(-avant.z, avant.x)      # l'axe X du bloc suit la voie
		for s in [1.0, -1.0]:
			t.boite(pied + cote * 0.72 * s + avant * 0.35 + Vector3(0, 0.62, 0), Vector3(0.22, 1.24, 0.22), c(ACIER), angle)
			t.barre(pied + cote * 0.72 * s + avant * 1.35 + Vector3(0, 0.12, 0), pied + cote * 0.72 * s + avant * 0.35 + Vector3(0, 1.1, 0), 0.08, c(ACIER))
			t.boule(pied + cote * 0.85 * s - avant * 0.04 + Vector3(0, 1.0, 0), Vector3(0.20, 0.20, 0.20), c(0x22252E), 10, 6)
		for k in 6:
			t.boite(pied + cote * (-1.0 + 0.4 * k) + avant * 0.20 + Vector3(0, 1.0, 0), Vector3(0.16, 0.40, 0.40), rouge if k % 2 == 0 else c(0xF6F2E8), angle)
		_bloc_solide(self, pied + avant * 0.6 + Vector3(0, 0.7, 0), Vector3(1.6, 1.4, 2.6), angle)
		curiosites.append(["heurtoir", pied + avant * 0.4, 0.0])
	for r in rampes:
		var bas := Vector3(r[0], 0, r[1])
		var haut := Vector3(r[2], 0, r[3])
		var d := (haut - bas).normalized()
		var w := Vector3(-d.z, 0, d.x) * float(r[4]) * 0.5
		var y := Vector3(0, HAUTEUR_QUAI + 0.006, 0)
		var sol := Vector3(0, 0.03, 0)
		var normale := (d * -HAUTEUR_QUAI + Vector3.UP * haut.distance_to(bas)).normalized()
		var fond := haut + d * 0.7                 # la rampe mord sur le quai : pas de fente au raccord
		var col := c(0xCFC8BB)
		var u := Vector3.UP
		t.triangle(bas - w + sol, bas + w + sol, haut + w + y, normale, col, u, u, u)
		t.triangle(bas - w + sol, haut + w + y, haut - w + y, normale, col, u, u, u)
		t.triangle(haut - w + y, haut + w + y, fond + w + y, Vector3.UP, col, u, u, u)
		t.triangle(haut - w + y, fond + w + y, fond - w + y, Vector3.UP, col, u, u, u)
		for s in [1.0, -1.0]:
			t.triangle(bas + w * s, haut + w * s, haut + w * s + y, w.normalized() * s, c(0xB9B1A3), u, u, u)
		# Bandes jaunes au pied et en haut, comme sur tous les quais.
		for e in [0.12, 0.92]:
			var m := bas.lerp(haut, e)
			t.boite(Vector3(m.x, HAUTEUR_QUAI * e + 0.012, m.z), Vector3(0.16, 0.02, float(r[4]) - 0.1), c(0xF2C14E), atan2(-d.z, d.x))
		var forme := ConvexPolygonShape3D.new()
		var creux := Vector3(0, -0.4, 0)
		var creneau := Vector3(0, HAUTEUR_QUAI, 0)
		forme.points = PackedVector3Array([bas - w, bas + w, haut + w + creneau, haut - w + creneau, fond - w + creneau, fond + w + creneau,
			bas - w + creux, bas + w + creux, fond - w + creux, fond + w + creux])
		_solide(self, forme, Transform3D.IDENTITY)
	_poser(t, self, _mat, true, float(reglages.get("distance_objets", 300.0)))


# --- Façade --------------------------------------------------------------------------------

## Repère de la façade : X vers la droite quand on la regarde, Y en haut, Z vers la place.
func _facade(f: Array, textes: Dictionary) -> void:
	var g := Vector3(f[1][0], 0, f[1][1])
	var d := Vector3(f[0][0], 0, f[0][1]) - g
	var longueur := d.length()
	var x := d / longueur
	var n := Node3D.new()
	n.name = "Facade"
	n.transform = Transform3D(Basis(x, Vector3.UP, x.cross(Vector3.UP)), g)
	add_child(n)
	var t := Tas.new()
	var sol := Tas.new()
	var vitres := Tas.new()
	var pierre := c(PIERRE)
	var sombre := c(PIERRE_SOMBRE)
	var milieu := longueur * 0.5
	var demi := 13.5                     # demi-largeur de l'avant-corps
	# Parvis pavé d'un seul tenant, du pied de la façade au bord du trottoir.
	var z := Vector3.ZERO
	var pave := Vector2(128.0, 0)
	var y0 := 0.05
	var coins := [Vector3(-2.0, y0, 0.2), Vector3(longueur + 1.0, y0, 0.2), Vector3(longueur + 1.0, y0, 7.4), Vector3(-2.0, y0, 7.4)]
	sol.triangle(coins[0], coins[1], coins[2], Vector3.UP, c(0xDDD0B8), z, z, z, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, pave)
	sol.triangle(coins[0], coins[2], coins[3], Vector3.UP, c(0xDDD0B8), z, z, z, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, pave)
	for bande in [0.95, 7.25]:
		sol.triangle(Vector3(-2.0, y0 + 0.006, bande - 0.15), Vector3(longueur + 1.0, y0 + 0.006, bande - 0.15), Vector3(longueur + 1.0, y0 + 0.006, bande + 0.15), Vector3.UP, sombre, z, z, z)
		sol.triangle(Vector3(-2.0, y0 + 0.006, bande - 0.15), Vector3(longueur + 1.0, y0 + 0.006, bande + 0.15), Vector3(-2.0, y0 + 0.006, bande + 0.15), Vector3.UP, sombre, z, z, z)
	# Les deux ailes : grandes baies entre des pilastres de tuffeau.
	for aile in [[0.6, milieu - demi], [milieu + demi, longueur - 0.6]]:
		var a: float = aile[0]
		var b: float = aile[1]
		var c0 := (a + b) * 0.5
		var large := b - a
		_vitre(vitres, a, b, 0.0, 7.4, 0.12)
		t.boite(Vector3(c0, 0.35, 0.16), Vector3(large, 0.70, 0.32), sombre)
		t.boite(Vector3(c0, 0.74, 0.20), Vector3(large, 0.10, 0.44), pierre)
		var travees := roundi(large / 5.9)
		for k in travees + 1:
			var s := a + large * k / travees
			t.boite(Vector3(s, 3.75, 0.24), Vector3(0.70, 7.5, 0.48), pierre)
			t.boite(Vector3(s, 0.45, 0.28), Vector3(0.90, 0.90, 0.56), sombre)
			t.boite(Vector3(s, 7.10, 0.28), Vector3(0.92, 0.22, 0.56), sombre)
			t.boite(Vector3(s, 6.55, 0.30), Vector3(0.30, 0.62, 0.48), c(OR))
		t.boite(Vector3(c0, 8.05, 0.26), Vector3(large + 0.7, 1.30, 0.52), pierre)
		t.boite(Vector3(c0, 7.44, 0.30), Vector3(large + 0.7, 0.12, 0.62), sombre)
		t.boite(Vector3(c0, 8.82, 0.42), Vector3(large + 1.0, 0.24, 0.86), sombre)
	_lettres(n, "DÉPARTS", Vector3((milieu - demi) * 0.5 + 0.3, 8.06, 0.56), 0.62, Color8(47, 59, 85))
	_lettres(n, "ARRIVÉES, PARFOIS", Vector3(longueur - (milieu - demi) * 0.5 - 0.3, 8.06, 0.56), 0.62, Color8(47, 59, 85))
	_avant_corps(n, t, vitres, milieu, demi)
	_marquise(n, t, milieu)
	_panneau_departs(n, t, milieu + demi + 11.0, textes)
	# Distributeurs, chariots, bacs à fleurs.
	for s in [milieu - demi - 2.2, milieu - demi - 3.8]:
		_objet(n, "transport_distributeur", Vector3(s, 0.05, 0.95), PI, Vector3(0.9, 1.9, 0.7), "distributeur")
	for e in [[milieu - demi - 8.5, 1.7, 0.35], [milieu + demi + 4.6, 2.0, -0.6]]:
		_objet(n, "transport_chariot", Vector3(e[0], 0.05, e[1]), e[2], Vector3(0.7, 1.0, 1.2), "chariot")
	for s in [milieu - demi - 6.0, milieu + demi + 7.2, 6.0, longueur - 6.0]:
		_bac_a_fleurs(n, t, Vector3(s, 0.05, 1.35))
	_poser(t, n, _mat)
	_poser(sol, n, _mat_sol, false)
	var mat_vitre := ShaderMaterial.new()
	mat_vitre.shader = preload("res://shaders/vitrage.gdshader")
	mat_vitre.set_shader_parameter("hauteur", 7.4)
	_poser(vitres, n, mat_vitre, false)


## Le bâtiment vu du quai 1 : vitrines, enseignes peu engageantes, bancs, et une pendule à deux faces.
func _facade_des_quais(f: Array, textes: Dictionary) -> void:
	var g := Vector3(f[0][0], HAUTEUR_QUAI, f[0][1])
	var d := Vector3(f[1][0], HAUTEUR_QUAI, f[1][1]) - g
	var longueur := d.length()
	var x := d / longueur
	var n := Node3D.new()
	n.name = "FacadeQuais"
	n.transform = Transform3D(Basis(x, Vector3.UP, x.cross(Vector3.UP)), g)
	_quai_un = [g, g + d]
	add_child(n)
	var t := Tas.new()
	var vitres := Tas.new()
	var enseignes: Array = textes.get("enseignes_quai", [])
	var travees := 18
	var pas := longueur / travees
	t.boite(Vector3(longueur * 0.5, 0.32, 0.08), Vector3(longueur, 0.64, 0.16), c(PIERRE_SOMBRE))
	t.boite(Vector3(longueur * 0.5, 3.86, 0.10), Vector3(longueur, 0.62, 0.20), c(NUIT))
	t.boite(Vector3(longueur * 0.5, 3.52, 0.12), Vector3(longueur, 0.07, 0.26), c(OR))
	_vitre(vitres, 0.2, longueur - 0.2, 0.62, 3.5, 0.06)
	for k in travees + 1:
		t.boite(Vector3(pas * k, 1.8, 0.14), Vector3(0.62, 3.6, 0.28), c(PIERRE))
		t.boite(Vector3(pas * k, 3.42, 0.17), Vector3(0.74, 0.14, 0.34), c(PIERRE_SOMBRE))
	for k in enseignes.size():
		var s := pas * (1.5 + k * 3.0)
		if s < longueur - 3.0:
			_ecriteau(n, String(enseignes[k]), Vector3(s, 3.86, 0.215), 0.24, Color(0.98, 0.93, 0.78))
			# Une porte sous chaque enseigne.
			t.boite(Vector3(s, 1.35, 0.14), Vector3(2.2, 2.7, 0.22), c(ACIER))
			t.boite(Vector3(s, 1.42, 0.24), Vector3(1.7, 2.3, 0.06), c(0x7FA8C4))
			t.boite(Vector3(s, 1.42, 0.27), Vector3(0.07, 2.3, 0.05), c(ACIER))
	for k in [3, 6, 9, 12, 15]:
		var ou := Vector3(pas * (k + 0.5), 0.0, 0.62)
		_objet(n, "mobilier_banc", ou, 0.0, Vector3(1.8, 0.8, 0.5))
		# Le roi s'y assied comme sur les bancs de la ville : l'angle suit la même convention.
		curiosites.append(["banc", n.transform * ou, atan2(x.z, x.x)])
	for k in [5, 13]:
		var ou := Vector3(pas * k, 2.95, 1.15)
		t.boule(ou + Vector3(0, 0, -0.09), Vector3(0.46, 0.46, 0.09), c(ACIER), 20, 8)
		t.boite(Vector3(pas * k, 3.55, 0.65), Vector3(0.07, 0.07, 1.1), c(ACIER))
		t.boite(Vector3(pas * k, 3.42, 1.06), Vector3(0.06, 0.32, 0.06), c(ACIER))
		_horloge(n, t, ou, 0.38)
	_poser(t, n, _mat, true, float(reglages.get("distance_objets", 300.0)))
	var mat_vitre := ShaderMaterial.new()
	mat_vitre.shader = preload("res://shaders/vitrage.gdshader")
	mat_vitre.set_shader_parameter("hauteur", 3.5)
	mat_vitre.set_shader_parameter("maille", Vector2(pas / 4.0, 1.45))
	_poser(vitres, n, mat_vitre, false)


func _vitre(t: Tas, a: float, b: float, y0: float, y1: float, z: float) -> void:
	var o := Vector3.ZERO
	t.triangle(Vector3(a, y0, z), Vector3(b, y0, z), Vector3(b, y1, z), Vector3.BACK, Color.WHITE, o, o, o, Vector2(a, y0), Vector2(b, y0), Vector2(b, y1))
	t.triangle(Vector3(a, y0, z), Vector3(b, y1, z), Vector3(a, y1, z), Vector3.BACK, Color.WHITE, o, o, o, Vector2(a, y0), Vector2(b, y1), Vector2(a, y1))


## L'avant-corps : trois grandes arches, le nom de la gare, et l'horloge dans son fronton.
func _avant_corps(n: Node3D, t: Tas, vitres: Tas, milieu: float, demi: float) -> void:
	var pierre := c(PIERRE)
	var sombre := c(PIERRE_SOMBRE)
	var avance := 1.5
	var rayon := 2.85
	var naissance := 4.9
	var haut := 9.1
	var axes := [milieu - 8.6, milieu, milieu + 8.6]
	_vitre(vitres, milieu - demi + 0.4, milieu + demi - 0.4, 0.0, 7.9, 0.55)
	# Piles pleines entre les arches.
	var bords := [milieu - demi, axes[0] - rayon, axes[0] + rayon, axes[1] - rayon, axes[1] + rayon, axes[2] - rayon, axes[2] + rayon, milieu + demi]
	for k in range(0, 8, 2):
		var a: float = bords[k]
		var b: float = bords[k + 1]
		var ce := (a + b) * 0.5
		t.boite(Vector3(ce, haut * 0.5, avance * 0.5), Vector3(b - a, haut, avance), pierre)
		t.boite(Vector3(ce, 0.45, avance * 0.5 + 0.08), Vector3(b - a + 0.16, 0.90, avance), sombre)
		t.boite(Vector3(ce, naissance, avance * 0.5 + 0.07), Vector3(b - a + 0.14, 0.24, avance), sombre)
		# Refends de la pierre.
		for r in 8:
			if absf(1.45 + r * 0.95 - naissance) > 0.3:
				t.boite(Vector3(ce, 1.45 + r * 0.95, avance + 0.002), Vector3(b - a - 0.04, 0.045, 0.012), sombre)
		_bloc_solide(n, Vector3(ce, haut * 0.5, avance * 0.5), Vector3(b - a, haut, avance))
	_bloc_solide(n, Vector3(milieu, haut * 0.5, 0.28), Vector3(demi * 2.0, haut, 0.56))
	var o := Vector3.BACK
	for s in axes:
		var pas := 16
		for i in pas:
			var t0 := PI * i / pas
			var t1 := PI * (i + 1) / pas
			var p0 := Vector2(s - cos(t0) * rayon, naissance + sin(t0) * rayon)
			var p1 := Vector2(s - cos(t1) * rayon, naissance + sin(t1) * rayon)
			# Mur au-dessus de l'arc.
			t.triangle(Vector3(p0.x, p0.y, avance), Vector3(p1.x, p1.y, avance), Vector3(p1.x, haut, avance), Vector3.BACK, pierre, o, o, o)
			t.triangle(Vector3(p0.x, p0.y, avance), Vector3(p1.x, haut, avance), Vector3(p0.x, haut, avance), Vector3.BACK, pierre, o, o, o)
			# Dessous de l'arc.
			var dedans := Vector3(cos((t0 + t1) * 0.5), -sin((t0 + t1) * 0.5), 0)
			t.triangle(Vector3(p0.x, p0.y, avance), Vector3(p1.x, p1.y, avance), Vector3(p1.x, p1.y, 0.55), dedans, sombre, dedans, dedans, dedans)
			t.triangle(Vector3(p0.x, p0.y, avance), Vector3(p1.x, p1.y, 0.55), Vector3(p0.x, p0.y, 0.55), dedans, sombre, dedans, dedans, dedans)
			# Claveaux, une pierre sur deux plus claire.
			var e0 := Vector2(s - cos(t0) * (rayon + 0.55), naissance + sin(t0) * (rayon + 0.55))
			var e1 := Vector2(s - cos(t1) * (rayon + 0.55), naissance + sin(t1) * (rayon + 0.55))
			var teinte := sombre if i % 2 == 0 else c(0xF8F0DE)
			var av := avance + 0.06
			t.triangle(Vector3(p0.x, p0.y, av), Vector3(p1.x, p1.y, av), Vector3(e1.x, e1.y, av), Vector3.BACK, teinte, o, o, o)
			t.triangle(Vector3(p0.x, p0.y, av), Vector3(e1.x, e1.y, av), Vector3(e0.x, e0.y, av), Vector3.BACK, teinte, o, o, o)
		t.boite(Vector3(s, naissance + rayon + 0.30, avance + 0.08), Vector3(0.62, 0.95, 0.30), pierre)
		# Rayons du vitrage en demi-lune et portes du hall.
		for k in range(1, 6):
			var r := PI * k / 6.0
			t.barre(Vector3(s, naissance, 0.62), Vector3(s - cos(r) * rayon, naissance + sin(r) * rayon, 0.62), 0.05, c(0xEDEFF2), 5)
		t.boite(Vector3(s, naissance, 0.64), Vector3(rayon * 2.0, 0.22, 0.16), c(0xEDEFF2))
		t.boite(Vector3(s, 2.75, 0.70), Vector3(3.7, 0.22, 0.24), c(ACIER))
		for k in 5:
			t.boite(Vector3(s - 1.8 + 0.9 * k, 1.38, 0.68), Vector3(0.09 if k % 2 == 1 else 0.13, 2.76, 0.20), c(ACIER))
		for k in [-0.12, 0.12]:
			t.boite(Vector3(s + k, 1.15, 0.80), Vector3(0.05, 0.55, 0.05), c(OR))
	# Entablement bleu nuit, lettres dorées, corniche.
	t.boite(Vector3(milieu, 10.2, avance * 0.5 + 0.1), Vector3(demi * 2.0 + 0.3, 2.2, avance + 0.2), c(NUIT))
	t.boite(Vector3(milieu, 9.12, avance * 0.5 + 0.18), Vector3(demi * 2.0 + 0.6, 0.20, avance + 0.36), c(OR))
	t.boite(Vector3(milieu, 11.45, avance * 0.5 + 0.35), Vector3(demi * 2.0 + 1.1, 0.34, avance + 0.7), pierre)
	for k in 28:
		t.boite(Vector3(milieu - demi + 0.5 + k * (demi * 2.0 - 1.0) / 27.0, 11.18, avance + 0.36), Vector3(0.34, 0.22, 0.34), sombre)
	_lettres(n, "GARE SAINT-LAUD", Vector3(milieu, 10.22, avance + 0.26), 1.30, Color8(244, 216, 140), 0.16)
	# Volume arrière et comble d'ardoise.
	var ardoise := Vector2(32.0, 0)
	t.boite(Vector3(milieu, 10.3, -4.2), Vector3(demi * 2.0 - 0.4, 2.6, 9.0), pierre)
	var b0 := [Vector3(milieu - demi - 0.2, 11.6, 1.7), Vector3(milieu + demi + 0.2, 11.6, 1.7), Vector3(milieu + demi + 0.2, 11.6, -9.0), Vector3(milieu - demi - 0.2, 11.6, -9.0)]
	var h0 := [Vector3(milieu - demi + 2.0, 14.6, -0.9), Vector3(milieu + demi - 2.0, 14.6, -0.9), Vector3(milieu + demi - 2.0, 14.6, -6.6), Vector3(milieu - demi + 2.0, 14.6, -6.6)]
	var toit := c(0x56617A)
	for k in 4:
		var p: Vector3 = b0[k]
		var q: Vector3 = b0[(k + 1) % 4]
		var ph: Vector3 = h0[k]
		var qh: Vector3 = h0[(k + 1) % 4]
		var nn := (q - p).cross(ph - p).normalized()
		if nn.y < 0.0:
			nn = -nn
		t.triangle(p, q, qh, nn, toit, nn, nn, nn, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, ardoise)
		t.triangle(p, qh, ph, nn, toit, nn, nn, nn, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, ardoise)
	t.triangle(h0[0], h0[1], h0[2], Vector3.UP, c(0x6B7690), Vector3.UP, Vector3.UP, Vector3.UP)
	t.triangle(h0[0], h0[2], h0[3], Vector3.UP, c(0x6B7690), Vector3.UP, Vector3.UP, Vector3.UP)
	# Fronton de l'horloge.
	var zf := avance + 0.35
	t.boite(Vector3(milieu, 13.7, zf - 0.9), Vector3(6.4, 4.4, 1.8), pierre)
	t.boite(Vector3(milieu, 11.85, zf - 0.8), Vector3(7.4, 0.5, 2.0), sombre)
	t.boite(Vector3(milieu, 15.95, zf - 0.8), Vector3(7.2, 0.30, 2.2), sombre)
	for s in [1.0, -1.0]:
		t.boite(Vector3(milieu + s * 2.85, 13.9, zf + 0.04), Vector3(0.55, 3.6, 0.24), sombre)
		t.boule(Vector3(milieu + s * 4.0, 12.55, zf - 0.8), Vector3(0.75, 0.75, 0.5), pierre, 12, 8)
		t.boule(Vector3(milieu + s * 3.55, 16.15, zf - 0.8), Vector3(0.24, 0.55, 0.24), c(OR), 10, 6)
	var arc := 12
	for i in arc:
		var u0 := -1.0 + 2.0 * i / arc
		var u1 := -1.0 + 2.0 * (i + 1) / arc
		var f0 := 16.1 + 1.5 * sqrt(maxf(1.0 - u0 * u0, 0.0))
		var f1 := 16.1 + 1.5 * sqrt(maxf(1.0 - u1 * u1, 0.0))
		var x0 := milieu + u0 * 3.3
		var x1 := milieu + u1 * 3.3
		for face in [[zf + 0.05, Vector3.BACK], [zf - 1.8, Vector3.FORWARD]]:
			t.triangle(Vector3(x0, 16.1, face[0]), Vector3(x1, 16.1, face[0]), Vector3(x1, f1, face[0]), face[1], pierre, face[1], face[1], face[1])
			t.triangle(Vector3(x0, 16.1, face[0]), Vector3(x1, f1, face[0]), Vector3(x0, f0, face[0]), face[1], pierre, face[1], face[1], face[1])
		var nr := Vector3(-(f1 - f0), x1 - x0, 0).normalized()
		t.triangle(Vector3(x0, f0, zf + 0.05), Vector3(x1, f1, zf + 0.05), Vector3(x1, f1, zf - 1.8), nr, toit, nr, nr, nr)
		t.triangle(Vector3(x0, f0, zf + 0.05), Vector3(x1, f1, zf - 1.8), Vector3(x0, f0, zf - 1.8), nr, toit, nr, nr, nr)
	t.boule(Vector3(milieu, 17.5, zf - 0.85), Vector3(0.07, 2.4, 0.07), c(OR), 8, 1, true)
	t.boule(Vector3(milieu, 17.95, zf - 0.85), Vector3(0.30, 0.34, 0.30), c(OR), 10, 6)
	# Un fanion aux couleurs d'Anjou, figé dans un vent de face.
	var az := c(0x2F5DA8)
	t.boite(Vector3(milieu + 0.62, 19.45, zf - 0.85), Vector3(1.15, 0.75, 0.05), az)
	t.boite(Vector3(milieu + 0.62, 19.45, zf - 0.85), Vector3(0.28, 0.28, 0.08), c(OR), 0.0)
	_horloge(n, t, Vector3(milieu, 13.85, zf + 0.06), 1.62)


## L'horloge donne la vraie heure. C'est bien la seule chose exacte de cette gare.
func _horloge(n: Node3D, t: Tas, ou: Vector3, rayon: float) -> void:
	var cadran := Tas.new()
	var o := Vector3.BACK
	var tours := 36
	for i in tours:
		var a0 := TAU * i / tours
		var a1 := TAU * (i + 1) / tours
		var p0 := Vector3(cos(a0), sin(a0), 0)
		var p1 := Vector3(cos(a1), sin(a1), 0)
		cadran.triangle(ou + o * 0.03, ou + p0 * rayon + o * 0.03, ou + p1 * rayon + o * 0.03, o, Color(0.97, 0.95, 0.88), o, o, o)
		# Couronne dorée.
		var ext := rayon * 1.16
		var z1 := o * (0.10 * rayon)
		t.triangle(ou + p0 * rayon + z1, ou + p1 * rayon + z1, ou + p1 * ext + z1, o, c(OR), o, o, o)
		t.triangle(ou + p0 * rayon + z1, ou + p1 * ext + z1, ou + p0 * ext + z1, o, c(OR), o, o, o)
		t.triangle(ou + p0 * ext, ou + p1 * ext, ou + p1 * ext + z1, p0, c(OR), p0, p1, p1)
		t.triangle(ou + p0 * ext, ou + p1 * ext + z1, ou + p0 * ext + z1, p0, c(OR), p0, p1, p0)
		t.triangle(ou + p0 * rayon, ou + p1 * rayon, ou + p1 * rayon + z1, -p0, c(0xB48F2E), o, o, o)
		t.triangle(ou + p0 * rayon, ou + p1 * rayon + z1, ou + p0 * rayon + z1, -p0, c(0xB48F2E), o, o, o)
	for k in 12:
		var a := TAU * k / 12.0
		var gros := k % 3 == 0
		var m := Vector3(sin(a), cos(a), 0)
		var l := rayon * (0.21 if gros else 0.12)
		var travers := Vector3(m.y, -m.x, 0) * rayon * (0.034 if gros else 0.019)
		var dedans := ou + m * (rayon * 0.93 - l) + o * 0.036
		var dehors := ou + m * (rayon * 0.93) + o * 0.036
		cadran.triangle(dedans - travers, dedans + travers, dehors + travers, o, c(NUIT), o, o, o)
		cadran.triangle(dedans - travers, dehors + travers, dehors - travers, o, c(NUIT), o, o, o)
	var m_cadran := StandardMaterial3D.new()
	m_cadran.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m_cadran.vertex_color_use_as_albedo = true
	_poser(cadran, n, m_cadran, false)
	for quoi in [["heure", 0.52, 0.068], ["minute", 0.80, 0.043]]:
		var pivot := Node3D.new()
		pivot.position = ou + o * (0.05 if quoi[0] == "heure" else 0.075)
		n.add_child(pivot)
		var a := Tas.new()
		var l: float = rayon * quoi[1]
		a.boite(Vector3(0, l * 0.5 - rayon * 0.10, 0), Vector3(float(quoi[2]) * rayon, l + rayon * 0.20, 0.015), c(NUIT))
		if quoi[0] == "minute":
			a.boule(Vector3.ZERO, Vector3(0.08 * rayon, 0.08 * rayon, 0.02), c(OR), 12, 6)
		_poser(a, pivot, m_cadran, false)
		_aiguilles.append([pivot, quoi[0]])
	curiosites.append(["horloge", n.transform * Vector3(ou.x, 0, 4.0 if rayon > 1.0 else 1.2), 0.0])


## Marquise de fer et de verre devant les arches, avec sa dentelle de zinc.
func _marquise(n: Node3D, t: Tas, milieu: float) -> void:
	var fer := c(ACIER)
	var a := milieu - 18.4
	var b := milieu + 18.4
	var zf := 6.1
	var y_mur := 4.30
	var y_bord := 4.72
	var verre := Tas.new()
	var o := Vector3.ZERO
	verre.triangle(Vector3(a, y_mur + 0.10, 0.4), Vector3(b, y_mur + 0.10, 0.4), Vector3(b, y_bord + 0.10, zf), Vector3.UP, Color.WHITE, o, o, o)
	verre.triangle(Vector3(a, y_mur + 0.10, 0.4), Vector3(b, y_bord + 0.10, zf), Vector3(a, y_bord + 0.10, zf), Vector3.UP, Color.WHITE, o, o, o)
	var mat_verre := ShaderMaterial.new()
	mat_verre.shader = preload("res://shaders/verriere.gdshader")
	_poser(verre, n, mat_verre, false)
	var fermes := 18
	for k in fermes + 1:
		var s := lerpf(a, b, float(k) / fermes)
		t.barre(Vector3(s, y_mur, 0.4), Vector3(s, y_bord, zf), 0.05, fer)
	for e in [0.35, 0.68]:
		t.barre(Vector3(a, lerpf(y_mur, y_bord, e), lerpf(0.4, zf, e)), Vector3(b, lerpf(y_mur, y_bord, e), lerpf(0.4, zf, e)), 0.04, fer)
	t.boite(Vector3(milieu, y_bord + 0.02, zf), Vector3(b - a + 0.2, 0.34, 0.12), fer)
	t.boite(Vector3(milieu, y_bord + 0.21, zf), Vector3(b - a + 0.3, 0.06, 0.20), c(OR))
	for s in [a, b]:
		t.boite(Vector3(s, (y_mur + y_bord) * 0.5 + 0.02, (0.4 + zf) * 0.5), Vector3(0.12, 0.40, zf - 0.4), fer)
	# Dentelle : une rangée de pointes de zinc.
	var dents := 92
	for k in dents:
		var s0 := lerpf(a, b, float(k) / dents)
		var s1 := lerpf(a, b, float(k + 1) / dents)
		var pointe := Vector3((s0 + s1) * 0.5, y_bord - 0.40, zf + 0.02)
		for face in [Vector3.BACK, Vector3.FORWARD]:
			t.triangle(Vector3(s0, y_bord - 0.14, zf + 0.02), Vector3(s1, y_bord - 0.14, zf + 0.02), pointe, face, fer, o, o, o)
	var tube := CylinderShape3D.new()
	tube.radius = 0.16
	tube.height = 4.6
	for s in [a + 1.0, milieu - 12.6, milieu - 4.3, milieu + 4.3, milieu + 12.6, b - 1.0]:
		var pied := Vector3(s, 0.04, zf - 0.55)
		t.boule(pied, Vector3(0.10, 4.45, 0.10), fer, 10, 1, true)
		t.boule(pied, Vector3(0.19, 0.75, 0.19), fer, 10, 1, true)
		t.boule(pied + Vector3(0, 0.75, 0), Vector3(0.15, 0.10, 0.15), c(OR), 10, 1, true)
		t.boule(pied + Vector3(0, 3.25, 0), Vector3(0.16, 0.12, 0.16), c(OR), 10, 1, true)
		for cote in [Vector3(1, 0, 0), Vector3(-1, 0, 0), Vector3(0, 0, -1)]:
			t.barre(pied + Vector3(0, 3.35, 0), pied + cote * 1.1 + Vector3(0, 4.36, 0), 0.045, fer)
		_solide(n, tube, Transform3D(Basis(), pied + Vector3(0, 2.3, 0)))
		# Globes lumineux.
		var globe := pied + Vector3(0, 3.05, -0.42)
		t.barre(pied + Vector3(0, 3.35, 0), globe + Vector3(0, 0.24, 0), 0.03, fer)
		t.boule(globe, Vector3(0.20, 0.20, 0.20), c(0xFFF6D8), 10, 7)
		_halo(n, globe)
	# Le toit de la marquise arrête la caméra, comme les autres auvents.
	var corps := StaticBody3D.new()
	corps.collision_layer = 1
	corps.add_to_group("auvents")
	n.add_child(corps)
	var cs := CollisionShape3D.new()
	var dalle := BoxShape3D.new()
	dalle.size = Vector3(b - a, 0.12, zf - 0.3)
	cs.shape = dalle
	cs.position = Vector3(milieu, 4.55, zf * 0.5 + 0.1)
	corps.add_child(cs)


func _halo(parent: Node3D, ou: Vector3) -> void:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/halo.gdshader")
	m.set_shader_parameter("face_camera", true)
	m.set_shader_parameter("force", 0.9)
	var carre := QuadMesh.new()
	carre.size = Vector2(1.9, 1.9)
	var mi := MeshInstance3D.new()
	mi.mesh = carre
	mi.material_override = m
	mi.position = ou
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)


func _objet(parent: Node3D, modele: String, ou: Vector3, angle: float, taille: Vector3, sorte := "") -> void:
	var mesh := Modeles.maillage(modele)
	if mesh:
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = _mat
		mi.position = ou
		mi.rotation.y = angle
		mi.visibility_range_end = float(reglages.get("distance_objets", 300.0)) * 0.6
		parent.add_child(mi)
	_bloc_solide(parent, ou + Vector3(0, taille.y * 0.5, 0), taille, angle)
	if sorte != "":
		curiosites.append([sorte, parent.transform * ou, angle])


func _bac_a_fleurs(n: Node3D, t: Tas, ou: Vector3) -> void:
	t.boite(ou + Vector3(0, 0.30, 0), Vector3(2.0, 0.60, 0.70), c(PIERRE_SOMBRE))
	t.boite(ou + Vector3(0, 0.62, 0), Vector3(2.1, 0.08, 0.80), c(PIERRE))
	var teintes := [0xF28BB0, 0xF5D547, 0xE6534B, 0xFFFFFF, 0xB88AE6]
	for k in 7:
		var p := ou + Vector3(-0.78 + 0.26 * k, 0.74 + 0.05 * (k % 2), 0.08 * (1 if k % 2 == 0 else -1))
		t.boule(p, Vector3(0.20, 0.17, 0.20), c(0x5C9E45), 7, 4)
		t.boule(p + Vector3(0.05, 0.15, 0.06), Vector3(0.09, 0.07, 0.09), c(teintes[(k + int(ou.x)) % 5]), 6, 4)
	_bloc_solide(n, ou + Vector3(0, 0.40, 0), Vector3(2.0, 0.8, 0.7))


# --- Panneau des départs ---------------------------------------------------------------------

func _panneau_departs(n: Node3D, t: Tas, s: float, textes: Dictionary) -> void:
	var ou := Vector3(s, 0.05, 3.3)
	t.boite(ou + Vector3(0, 2.62, 0), Vector3(7.4, 3.0, 0.26), c(0x1E2740))
	t.boite(ou + Vector3(0, 3.86, 0.03), Vector3(7.4, 0.52, 0.28), c(0x2F5D8C))
	t.boite(ou + Vector3(0, 4.17, 0), Vector3(7.6, 0.12, 0.44), c(ACIER))
	t.boite(ou + Vector3(0, 1.07, 0), Vector3(7.6, 0.12, 0.36), c(ACIER))
	for k in 7:
		t.boite(ou + Vector3(0, 1.38 + 0.33 * k, 0.135), Vector3(7.2, 0.012, 0.01), c(0x3A4668))
	for cote in [-3.3, 3.3]:
		t.boite(ou + Vector3(cote, 0.55, 0), Vector3(0.20, 1.1, 0.20), c(ACIER))
		t.boite(ou + Vector3(cote, 0.05, 0), Vector3(0.50, 0.10, 0.60), c(ACIER))
	_bloc_solide(n, ou + Vector3(0, 2.1, 0), Vector3(7.6, 4.2, 0.36))
	_ecriteau(n, String(textes.get("titre", "DÉPARTS")), ou + Vector3(-3.5, 3.87, 0.20), 0.24, Color(1, 1, 1), HORIZONTAL_ALIGNMENT_LEFT)
	var jaune := Color(1.0, 0.86, 0.42)
	for col in [["heure", -3.5, jaune], ["ville", -2.72, Color(0.96, 0.97, 1.0)], ["mot", -0.35, Color(1.0, 0.70, 0.38)]]:
		var l := _ecriteau(n, "", ou + Vector3(col[1], 3.55, 0.145), 0.155, col[2], HORIZONTAL_ALIGNMENT_LEFT)
		l.vertical_alignment = VERTICAL_ALIGNMENT_TOP
		l.line_spacing = 0.33 / l.pixel_size - 88.0
		_colonnes.append(l)
	curiosites.append(["departs", n.transform * (ou + Vector3(0, 0, 1.4)), 0.0])
	poste_du_chef = n.transform * Vector3(ou.x + 5.4, 0, ou.z + 0.9)
	_afficher_departs()


## Sept trains, à des heures plausibles, avec des excuses qui ne le sont pas.
func _afficher_departs() -> void:
	if _colonnes.size() < 3 or _departs.is_empty():
		return
	var h := Time.get_time_dict_from_system()
	var minute := int(h["hour"]) * 60 + int(h["minute"])
	var heures := ""
	var villes := ""
	var mots := ""
	for k in 7:
		var d: Array = _departs[(_rang_panneau + k) % _departs.size()]
		var m := (minute - 11 + 9 * k + (k * k) % 5) % 1440
		heures += "%02d:%02d\n" % [posmod(m, 1440) / 60, posmod(m, 1440) % 60]
		villes += String(d[0]) + "\n"
		mots += String(d[1]) + "\n"
	(_colonnes[0] as Label3D).text = heures
	(_colonnes[1] as Label3D).text = villes
	(_colonnes[2] as Label3D).text = mots


# --- Quais et gare routière ----------------------------------------------------------------------

func _panneaux_des_quais(textes: Dictionary) -> void:
	var t := Tas.new()
	var bleu := c(0x2F5D8C)
	for p in textes.get("panneaux", []):
		var n := Node3D.new()
		n.position = Vector3(p["x"], float(p.get("y", HAUTEUR_QUAI)), p["z"])
		n.rotation.y = deg_to_rad(float(p.get("tourne", 0.0)))
		add_child(n)
		var large := float(p.get("large", 2.6))
		var lignes := String(p["texte"]).count("\n") + 1
		var haut := 0.30 + 0.26 * lignes
		var b := n.transform
		var angle := n.rotation.y
		t.boite(b * Vector3(0, 2.75, 0), Vector3(large, haut, 0.10), bleu, angle)
		t.boite(b * Vector3(0, 2.75 - haut * 0.5, 0), Vector3(large + 0.04, 0.06, 0.13), c(OR), angle)
		for s in [-large * 0.42, large * 0.42]:
			t.boule(b * Vector3(s, 0, 0), Vector3(0.05, 2.75, 0.05), c(ACIER), 8, 1, true)
			var tube := CylinderShape3D.new()
			tube.radius = 0.07
			tube.height = 2.7
			_solide(self, tube, Transform3D(Basis(), b * Vector3(s, 1.35, 0)))
		for face in [0.0, PI]:
			_ecriteau(n, String(p["texte"]), Vector3(0, 2.75, 0.06 if face == 0.0 else -0.06), 0.17, Color(1, 1, 1), HORIZONTAL_ALIGNMENT_CENTER, face)
	_poser(t, self, _mat, true, float(reglages.get("distance_objets", 300.0)))


## Des bus garés, moteur coupé, dont personne ne sait où ils vont.
func _gare_routiere(liste: Array) -> void:
	var teintes := [0x2F6F8F, 0xB8443E, 0x3F7F5A]
	for k in mini(liste.size(), 5 if float(reglages.get("distance_vie", 300.0)) > 200.0 else 3):
		var b: Array = liste[k]
		var mesh := Modeles.vehicule("transport_bus", {Modeles.BLANC: c(0xF6F1E4), Modeles.MAGENTA: c(teintes[k % 3])})
		if mesh == null:
			return
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = _mat_vehicules
		mi.position = Vector3(b[0], 0.0, b[1])
		mi.rotation.y = float(b[2])
		mi.visibility_range_end = float(reglages.get("distance_vie", 300.0))
		add_child(mi)
		_bloc_solide(self, mi.position + Vector3(0, 1.6, 0), Vector3(2.55, 3.0, 11.0), mi.rotation.y)
		curiosites.append(["bus_gare", mi.position, mi.rotation.y])


# --- Le train -----------------------------------------------------------------------------------

func _train(plat: Array) -> void:
	_trajet = Vie.Chemin.new(plat, 0.0)
	var teinte := {Modeles.MAGENTA: c(COULEUR_TRAIN)}
	var allume := Modeles.lumieres([Modeles.PHARE, Modeles.FEU], true)
	var tete := Modeles.vehicule("transport_train_tete", teinte, allume)
	var suite := Modeles.vehicule("transport_train_milieu", teinte, allume)
	if tete == null or suite == null:
		return
	var forme := BoxShape3D.new()
	forme.size = Vector3(2.85, 3.2, 19.0)
	for k in 4:
		var n := MeshInstance3D.new()
		n.mesh = tete if k == 0 or k == 3 else suite
		n.material_override = _mat_vehicules
		n.set_instance_shader_parameter(&"conduite", Vector4(0.0, -2.0 if k == 0 else (2.0 if k == 3 else 0.0), 0.0, 0.13 + 0.21 * k))
		n.visibility_range_end = float(reglages.get("distance_vie", 300.0)) * 1.3
		add_child(n)
		if k == 0 or k == 3:
			Phares.poser(n, Phares.d_une_rame("transport_train_tete", 1.2, k == 0), 9.5 if k == 0 else 0.0, n.visibility_range_end)
		var corps := AnimatableBody3D.new()
		corps.collision_layer = 1
		corps.collision_mask = 0
		corps.sync_to_physics = false
		var cs := CollisionShape3D.new()
		cs.shape = forme
		cs.position.y = 2.2
		corps.add_child(cs)
		add_child(corps)
		_voitures.append([n, corps, k == 3])
	_d = 1.7
	_placer_train()


## Position du milieu de la rame, pour l'approcher et l'entendre.
func milieu_du_train() -> Vector3:
	if _voitures.is_empty():
		return Vector3.INF
	return ((_voitures[1][0] as Node3D).global_position + (_voitures[2][0] as Node3D).global_position) * 0.5


## La voiture la plus proche d'un point, à moins de `rayon` mètres de son flanc ; sinon Vector3.INF.
func flanc_du_train(ou: Vector3, rayon: float) -> Vector3:
	for v in _voitures:
		var p: Vector3 = (v[0] as Node3D).global_transform.affine_inverse() * ou
		if absf(p.z) < 9.4 and absf(p.x) < 1.45 + rayon and absf(p.y) < 3.0:
			return (v[0] as Node3D).global_transform * Vector3(0, 0, p.z)
	return Vector3.INF


## Hauteur du sol : celle du quai ou de la rampe sous ce point, celle du terrain partout ailleurs. Pour le
## plan des piétons, qui ne regarde que les murs.
func hauteur_du_sol(p: Vector3) -> float:
	var sol := Relief.hauteur(p.x, p.z)
	var ici := Vector2(p.x, p.z)
	for r in _rampes:
		var bas := Vector2(r[0], r[1])
		var axe := Vector2(r[2], r[3]) - bas
		var part := (ici - bas).dot(axe) / axe.length_squared()
		if part >= 0.0 and part <= 1.0 and absf((ici - bas).cross(axe.normalized())) <= float(r[4]) * 0.5:
			return maxf(position.y + HAUTEUR_QUAI * part, sol)
	for quai in _quais:
		if Geometry2D.is_point_in_polygon(ici, quai):
			return maxf(position.y + HAUTEUR_QUAI, sol)
	return sol


## Les corps des voitures du train : ce qui bouge n'est pas un mur.
func corps_du_train() -> Array[RID]:
	var res: Array[RID] = []
	for v in _voitures:
		res.append((v[1] as CollisionObject3D).get_rid())
	return res


## Distance d'un point au quai 1, là où portent les haut-parleurs.
func distance_au_quai(p: Vector3) -> float:
	if _quai_un.is_empty():
		return INF
	p -= position
	return p.distance_to(Geometry3D.get_closest_point_to_segment(p, _quai_un[0], _quai_un[1]))


## Où attendent les voyageurs : [de, vers], quelques pas le long du quai 1, puis devant la gare.
func places_d_attente() -> Array:
	var res := []
	var quais := get_node_or_null("FacadeQuais") as Node3D
	var facade := get_node_or_null("Facade") as Node3D
	if quais:
		for e in [[88.0, 3.0, 3.5], [70.0, 4.4, -4.0], [52.0, 2.6, 5.0], [36.0, 4.2, 3.0], [98.0, 4.6, -3.0], [20.0, 3.0, 4.0]]:
			res.append([position + quais.transform * Vector3(e[0], 0, e[1]), position + quais.transform * Vector3(e[0] + e[2], 0, e[1])])
	if facade:
		for e in [[30.0, 4.6, 4.5], [84.0, 5.0, -5.0], [12.0, 3.4, 4.0]]:
			res.insert(1, [position + facade.transform * Vector3(e[0], 0, e[1]), position + facade.transform * Vector3(e[0] + e[2], 0, e[1] + 0.8)])
	return res


func _placer_train() -> void:
	for k in _voitures.size():
		# Le premier nez touche presque le heurtoir ; tout le reste suit, vers l'ouest.
		var centre := _d + 9.5 + PAS_VOITURE * k
		var av: Vector3 = _trajet.a(centre - 6.2)[0]
		var ar: Vector3 = _trajet.a(centre + 6.2)[0]
		var dir := (av - ar).normalized()
		var p := (av + ar) * 0.5 + Vector3(0, 0.10, 0)
		(_voitures[k][1] as Node3D).transform = Transform3D(Basis.looking_at(dir, Vector3.UP), p)
		(_voitures[k][0] as Node3D).transform = Transform3D(Basis.looking_at(-dir if _voitures[k][2] else dir, Vector3.UP), p)


func _physics_process(delta: float) -> void:
	if _voitures.is_empty():
		return
	if _attente > 0.0:
		_attente -= delta
		if _attente <= 0.0:
			humeur = "part" if humeur == "quai" else "revient"
		return
	var fin := _trajet.longueur - PAS_VOITURE * _voitures.size() - 4.0
	var reste := fin - _d if humeur == "part" else _d - 1.7
	var libre := minf(reste, _libre_devant())
	var cible := minf(ALLURE_TRAIN, sqrt(2.0 * 0.8 * maxf(libre, 0.0)))
	allure = move_toward(allure, cible, delta * (0.7 if cible > allure else 4.0))
	_d += (allure if humeur == "part" else -allure) * delta
	if reste < 0.06:
		allure = 0.0
		humeur = "doute" if humeur == "part" else "quai"
		_attente = HESITATION if humeur == "doute" else ATTENTE_A_QUAI
	_placer_train()


## Mètres libres devant le train : il s'arrête pour le roi, même quand il est en retard.
func _libre_devant() -> float:
	if joueur == null or not joueur.visible:
		return INF
	var nez := _d - 0.5 if humeur == "revient" else _d + PAS_VOITURE * _voitures.size() - 0.3
	var r: Array = _trajet.a(nez)
	var dir: Vector3 = (r[1] as Vector3) * (-1.0 if humeur == "revient" else 1.0)
	var lui := joueur.global_position - position
	var v: Vector3 = lui - r[0]
	var long := v.dot(dir)
	if long < -2.0 or long > 130.0 or v.y > 4.0:
		return INF
	# Dans une courbe, on cherche le joueur le long de la voie, pas tout droit.
	for k in range(0, 14):
		var p: Vector3 = _trajet.a(nez + (-1.0 if humeur == "revient" else 1.0) * k * 9.0)[0]
		var q: Vector3 = _trajet.a(nez + (-1.0 if humeur == "revient" else 1.0) * (k + 1) * 9.0)[0]
		var proche := Geometry3D.get_closest_point_to_segment(lui, p, q)
		if Vector2(proche.x - lui.x, proche.z - lui.z).length() < 1.95:
			return maxf(k * 9.0 + p.distance_to(proche) - 2.5, 0.0)
	return INF


func _process(delta: float) -> void:
	var h := Time.get_time_dict_from_system()
	var minute := int(h["hour"]) * 60 + int(h["minute"])
	if minute != _derniere_minute:
		_derniere_minute = minute
		for a in _aiguilles:
			var tour := minute / 720.0 if a[1] == "heure" else (minute % 60) / 60.0
			(a[0] as Node3D).rotation.z = -TAU * tour
		_afficher_departs()
	_tour_panneau += delta
	if _tour_panneau > 9.0:
		_tour_panneau = 0.0
		_rang_panneau = (_rang_panneau + 1) % maxi(_departs.size(), 1)
		if joueur and joueur.global_position.distance_to(position + Vector3(-60, 0, 640)) < 160.0:
			_afficher_departs()
