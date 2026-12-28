extends RefCounted
## Construit la ville en 3D à partir de donnees/angers_centre.json
## (données OpenStreetMap converties par outils/construire_ville.py).
## Chaque morceau de 160 m reçoit ses maillages et ses collisions.
## Le niveau de qualité (scripts/qualite.gd) règle la quantité de détails.
## Les quartiers du sud sont au même format, un carré de 320 m à la fois : `construire_carre`.
## Tout est posé sur le relief (scripts/relief.gd) ; les sols, eux, arrivent déjà drapés, en nappes de
## triangles prêtes à dessiner (outils/relief/poser_ville.py).

const Modeles := preload("res://scripts/modeles.gd")
const TAILLE_MORCEAU := 160.0
const CARRE_ARBRES := 160.0          # un quart de carré du sud
const COUCHE_DECOR := 1
const STYLE_ARDOISE := 32
const STYLE_SERRE := 60
const TRES_RAIDE := 0.56               # au-dessus de 56 degrés, on ne tient plus debout sur un toit

const Tas := preload("res://scripts/maillage.gd")
const Relief := preload("res://scripts/relief.gd")
const Paquet := preload("res://scripts/paquet.gd")
const Mobilier := preload("res://scripts/mobilier.gd")
const SHADER_TOON := preload("res://shaders/toon.gdshader")
const SHADER_SOL := preload("res://shaders/toon_sol.gdshader")
const SHADER_OBJET := preload("res://shaders/toon_objet.gdshader")
const SHADER_CONTOUR := preload("res://shaders/contour.gdshader")
const Eau := preload("res://scripts/eau.gd")
const Ombres := preload("res://scripts/ombres.gd")
const Arbres := preload("res://scripts/arbres.gd")
const Phares := preload("res://scripts/phares.gd")
const Monuments := preload("res://scripts/monuments.gd")
const Demeures := preload("res://scripts/demeures.gd")
const MaisonAdam := preload("res://scripts/maison_adam.gd")
const Vitrines := preload("res://scripts/vitrines.gd")
const Masures := preload("res://scripts/masures.gd")
const SHADER_VERRIERE := preload("res://shaders/verriere.gdshader")

var reglages: Dictionary
var entrees: Array[Vector2] = []           # les portes par où l'on entre (interieurs.gd)
var mat_bati: ShaderMaterial
var _mat_nu: ShaderMaterial       # les murs sans leur trait d'encre, quand il ne va pas jusqu'au bout de la rue
var _encre: ShaderMaterial
var mat_sol: ShaderMaterial
var mat_eau: ShaderMaterial
var mat_objet: ShaderMaterial
var morceaux := {}
var mobilier: Mobilier
var _flaque: PlaneMesh
## Coin de la grille des morceaux, et vrai pour un quartier du sud : pas de corniches en relief.
var coin := Vector2.ZERO
var leger := false
static var _troncs: Array[CylinderShape3D] = []        # mince, moyen, gros


class Morceau:
	var bati := preload("res://scripts/maillage.gd").new()
	var eau := preload("res://scripts/maillage.gd").new()
	var collisions := PackedVector3Array()
	var bornes := PackedVector3Array()      # les murs invisibles : solides, mais on n'y grimpe pas
	var devantures: RefCounted = null       # celles de ses boutiques (vitrines.gd), quand il en a
	var masures := {}                       # les maisons abandonnées, qui ont leur propre matière : nom -> maillage

	func masure(nom: String) -> RefCounted:
		if not masures.has(nom):
			masures[nom] = preload("res://scripts/maillage.gd").new()
		return masures[nom]


## `modele` : un constructeur déjà prêt, dont on partage les matériaux et les modèles.
func _init(p_reglages: Dictionary = {}, modele: RefCounted = null) -> void:
	reglages = p_reglages
	if modele:
		mat_bati = modele.mat_bati
		_mat_nu = modele._mat_nu
		_encre = modele._encre
		mat_sol = modele.mat_sol
		mat_eau = modele.mat_eau
		mat_objet = modele.mat_objet
		mobilier = modele.mobilier
		_flaque = modele._flaque
		return
	var distance: float = reglages.get("distance_details", 300.0)
	var contour := ShaderMaterial.new()
	contour.shader = SHADER_CONTOUR
	mat_bati = ShaderMaterial.new()
	mat_bati.shader = SHADER_TOON
	mat_bati.next_pass = contour
	mat_bati.set_shader_parameter("avec_niveau", true)
	mat_bati.set_shader_parameter("distance_details", distance)
	mat_bati.set_shader_parameter("volets", reglages.get("volets", true))
	mat_bati.set_shader_parameter("balcons", reglages.get("balcons", true))
	mat_bati.set_shader_parameter("matiere", reglages.get("matiere", 1.0))
	mat_bati.set_shader_parameter("profondeur", reglages.get("profondeur", 0.0))
	Vitrines.lire()
	mat_bati.set_shader_parameter("enseignes", preload("res://textures/enseignes.png"))
	mat_bati.set_shader_parameter("etalages", preload("res://textures/etalages.png"))
	mat_bati.set_shader_parameter("haut_dessins", float(Vitrines.fiche["dessins"][0][1]))
	Masures.preparer(mat_bati)
	if reglages.has("portee_traits"):       # le trait d'encre redessine chaque maison : ici, seules les proches y ont droit
		_mat_nu = mat_bati.duplicate()
		_mat_nu.next_pass = null
		_encre = contour
	mat_sol = ShaderMaterial.new()
	mat_sol.shader = SHADER_SOL
	mat_sol.set_shader_parameter("lueur_bord", 0.0)
	mat_sol.set_shader_parameter("distance_details", distance * 0.6)
	mat_sol.set_shader_parameter("matiere", reglages.get("matiere", 1.0))
	mat_eau = Eau.matiere(int(reglages.get("eau", 1)))
	var contour_objet := ShaderMaterial.new()
	contour_objet.shader = SHADER_CONTOUR
	contour_objet.set_shader_parameter("epaisseur_min", 0.012)
	mat_objet = ShaderMaterial.new()
	mat_objet.shader = SHADER_OBJET
	mat_objet.next_pass = contour_objet
	mobilier = Mobilier.new(mat_objet, reglages)
	var lueur := ShaderMaterial.new()
	lueur.shader = preload("res://shaders/halo.gdshader")
	lueur.set_shader_parameter("couleur", Color(1.0, 0.74, 0.40))
	lueur.set_shader_parameter("force", 0.85)
	_flaque = PlaneMesh.new()
	_flaque.size = Vector2.ONE
	_flaque.material = lueur


static func lire_donnees(chemin: String) -> Dictionary:
	var f := FileAccess.open(chemin, FileAccess.READ)
	if f == null:
		push_error("Données introuvables : " + chemin)
		return {}
	var d = JSON.parse_string(f.get_as_text())
	return d if d is Dictionary else {}


static func couleur(hex: int, bandes := false) -> Color:
	return Tas.couleur(hex, bandes)


func _morceau(x: float, z: float) -> Morceau:
	var cle := Vector2i(floori((x - coin.x) / TAILLE_MORCEAU), floori((z - coin.y) / TAILLE_MORCEAU))
	if not morceaux.has(cle):
		morceaux[cle] = Morceau.new()
	return morceaux[cle]


## Ce qu'on appelle entre deux étapes, avec la part déjà faite (0 à 1) : l'écran de chargement respire. Vide : d'une traite.
var entre_deux := Callable()
var _prochaine_pause := 0


func construire(donnees: Dictionary) -> Node3D:
	var racine := Node3D.new()
	racine.name = "Ville"
	for e in donnees.get("interieurs", []) + donnees.get("entrees", []):
		entrees.append(Vector2(e["x"], e["z"]))
	var prismes: Array = donnees.get("prismes", [])
	for k in prismes.size():
		_prisme(prismes[k])
		if entre_deux.is_valid() and Time.get_ticks_msec() > _prochaine_pause:
			await _pause(0.42 * k / prismes.size())
	for t in donnees.get("toits", []):
		_toit(t)
	for t in donnees.get("toitures", []):
		_toiture(t)
	for f in donnees.get("fleches", []):
		_fleche(f)
	await _pause(0.48)
	_poser_morceaux(racine)
	await _pause(0.62)
	racine.add_child(Relief.corps())
	if Relief.charger():
		_sols(racine, Relief.paquet.octets("centre"))
	await _pause(0.70)
	_arbres(racine, donnees.get("arbres", []))
	await _pause(0.80)
	mobilier.poser(racine, donnees)
	await _pause(0.90)
	_auvents(racine, donnees.get("auvents", []))
	Monuments.poser(racine, donnees, mat_bati, reglages)
	MaisonAdam.dresser(racine, mat_bati)
	if "ouest" in donnees.get("secteurs", []):
		Demeures.dresser(racine, mat_bati)
	await _pause(1.0)
	_reperes(racine, donnees.get("reperes", []))
	racine.set_meta("reperes", donnees.get("reperes", []))
	racine.set_meta("depart", donnees.get("depart", [0, 0]))
	racine.set_meta("limites", donnees.get("limites", [-800, -600, 800, 600]))
	racine.set_meta("lignes", donnees.get("lignes", {}))
	return racine


func _pause(part: float) -> void:
	if entre_deux.is_valid():
		await entre_deux.call(part)
		_prochaine_pause = Time.get_ticks_msec() + 120


## Un carré des quartiers du sud, sous un nœud que personne ne voit encore. Peut tourner dans un
## fil à part (scripts/secteurs.gd) : rien ici ne touche à l'arbre de la scène.
func construire_carre(donnees: Dictionary, p_coin: Vector2, sols: PackedByteArray) -> Node3D:
	coin = p_coin
	leger = true
	morceaux.clear()
	var racine := Node3D.new()
	for p in donnees.get("prismes", []):
		_prisme(p)
	for t in donnees.get("toits", []):
		_toit(t)
	for t in donnees.get("toitures", []):
		_toiture(t)
	for f in donnees.get("fleches", []):
		_fleche(f)
	_sols(racine, sols)
	_poser_morceaux(racine)
	_arbres(racine, donnees.get("arbres", []))
	mobilier.poser(racine, donnees, coin)
	return racine


## Les teintes que les outils donnent aux grilles et aux haies (construire_ville.py, fabriquer_sud.py).
const GRILLE := 0x59606E
const HAIES := [0x5E9E45, 0x6DAA4C, 0x4F8F3E, 0x79B255]
## Les murs de pierre : clôtures et soutènements, puis parapets, margelles et murets, toujours en blocs taillés.
const CLOTURES := [0xE6DCC8, 0xD5CAB4]
const MURETS := [0xE2D8C4, 0xCFC2A8, 0xDDD3C0, GRILLE]


## Prisme : [type, couleur, y0, y1, anneaux, triangles, style, famille, côtés, pose, panneaux]
## b = bâtiment/mur visible avec collision, e = eau, x = bloqueur invisible.
## `pose` : le niveau du rez-de-chaussée, d'où se comptent y0 et y1 ; ou bien le sol sous chaque coin, pour
## un mur, une haie ou une grille qui suit la pente. `panneaux` : ses boutiques et les portes entre elles (vitrines.gd).
func _prisme(p: Array) -> void:
	var type_: String = p[0]
	var y0: float = p[2]
	var y1: float = p[3]
	var anneaux: Array = p[4]
	var tris: Array = p[5]
	var style: int = int(p[6]) if p.size() > 6 else 0
	var famille: int = int(p[7]) if p.size() > 7 else 0
	@warning_ignore("integer_division")
	var epoque := famille / 8
	famille %= 8
	var pose: Variant = p[9] if p.size() > 9 else 0.0
	var suit := pose is Array
	var base: float = 0.0 if suit else float(pose)
	var premier: Array = anneaux[0]
	var m := _morceau(premier[0], premier[1])
	# Un muret bas de la teinte des grilles est en pierre : en fer, il faisait une grosse barre noire.
	var col := couleur(0xC4B9A9 if int(p[1]) == GRILLE and y1 <= 0.8 else int(p[1]), int(p[1]) == 0x6B5D63)
	var cotes: Array = p[8] if p.size() > 8 else []
	var graine := absi(int(premier[0] * 7.0 + premier[1] * 13.0)) % 500
	var code := float(style + 256 * (famille + 32 * (graine + 512 * epoque))) if style != 0 else 0.0
	# Une grille de fer se voit au travers ; une haie est faite de feuilles.
	var grille := style == 0 and int(p[1]) == GRILLE and y1 > 0.8 and y1 < 1.8
	if grille:
		code = 8.0
	elif style == 0 and y1 < 3.6 and int(p[1]) in HAIES:
		code = 24.0
	elif style == 0 and suit and y0 < 0.5 and y1 < 4.5 and (int(p[1]) in CLOTURES or int(p[1]) in MURETS):
		code = 52.0 + 256.0 * ((4 if int(p[1]) in MURETS else 0) + 32 * graine)
	var en_pierre := int(code) % 256 == 52
	var no_mur := 0
	var h_etage := hauteur_etage(famille, epoque, graine, y1, (style & 2) != 0)
	var etage_filant := 1 + (graine / 3) % 2
	var avec_relief: bool = reglages.get("balcons", true)
	var a_filant := avec_relief and (style & 1) != 0 and (famille == 0 or famille == 4) and epoque < 2 and (graine * 13 + 5) % 100 < 45 \
			and (y1 - y0) > 2.6 * h_etage and y0 < 0.5
	var points: Array[Vector2] = []
	for anneau in anneaux:
		for i in range(0, anneau.size(), 2):
			points.append(Vector2(anneau[i], anneau[i + 1]))

	if type_ == "e":
		var u2 := Vector2(code, 0)
		var y := base + y1
		for i in range(0, tris.size(), 3):
			var a: Vector2 = points[tris[i]]
			var b: Vector2 = points[tris[i + 1]]
			var c: Vector2 = points[tris[i + 2]]
			m.eau.triangle(Vector3(a.x, y, a.y), Vector3(b.x, y, b.y), Vector3(c.x, y, c.y),
					Vector3.UP, col, Vector3.UP, Vector3.UP, Vector3.UP,
					Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, u2)
		return

	var visible := type_ != "x"
	var solide := y1 > 0.3
	# Un bâtiment qui part du sol descend jusqu'au point le plus bas de chacun de ses murs.
	var au_sol := visible and not suit and y0 < 0.5
	var haut_contour := {}
	# Comble mansardé : le haut des murs d'ardoise rentre vers l'intérieur (brisis incliné).
	var pente := 0.0
	if visible and (style & STYLE_ARDOISE) != 0 and (style & 1) == 0 and style != STYLE_SERRE and y1 - y0 > 1.2:
		var boite_pts := Rect2(points[0], Vector2.ZERO)
		for pt in points:
			boite_pts = boite_pts.expand(pt)
		pente = minf(0.85, minf(boite_pts.size.x, boite_pts.size.y) * 0.14)
	var haut_pos := {}
	var masure := Masures.de(premier) if style & 1 != 0 else ""
	var bati: Tas = m.bati if masure == "" else m.masure(masure)
	if MaisonAdam.est_son_mur(premier):
		bati = m.masure("adam")
	bati.pentes = true
	bati.niveau = base
	var debut := 0
	for anneau in anneaux:
		var n_pts: int = anneau.size() / 2
		var pts: Array[Vector2] = []
		for i in n_pts:
			pts.append(points[debut + i])
		var parcouru := 0.0
		var normales: Array[Vector2] = []
		for i in n_pts:
			var d: Vector2 = pts[(i + 1) % n_pts] - pts[i]
			normales.append(Vector2(d.y, -d.x).normalized())
		for i in n_pts:
			var j := (i + 1) % n_pts
			var a := pts[i]
			var b := pts[j]
			var nn := normales[i]
			var normale := Vector3(nn.x, 0, nn.y)
			var longueur := a.distance_to(b)
			var na := float(pose[debut + i]) if suit else base
			var nb := float(pose[debut + j]) if suit else base
			var pied_a := na + y0
			var pied_b := nb + y0
			bati.sol = Vector2.ZERO
			if au_sol:
				var sa := Relief.hauteur(a.x + nn.x * 0.3, a.y + nn.y * 0.3)
				var sb := Relief.hauteur(b.x + nn.x * 0.3, b.y + nn.y * 0.3)
				var bas := minf(minf(sa, sb), pied_a)
				for k in range(1, int(longueur / 5.0) + 1):
					var q := a.lerp(b, k / (int(longueur / 5.0) + 1.0)) + nn * 0.3
					bas = minf(bas, Relief.hauteur(q.x, q.y))
				pied_a = bas - 0.35
				pied_b = pied_a
				bati.sol = Vector2(sa - base, sb - base)
			var ba := Vector3(a.x, pied_a, a.y)
			var bb := Vector3(b.x, pied_b, b.y)
			var ha := Vector3(a.x, na + y1, a.y)
			var hb := Vector3(b.x, nb + y1, b.y)
			if solide:
				(m.collisions if visible else m.bornes).append_array([ba, hb, bb, ba, ha, hb])
			if visible:
				if suit:
					bati.niveau = na
				var oa := _contour(normales[(i - 1 + n_pts) % n_pts], nn)
				var ob := _contour(nn, normales[j])
				var oa_bas := Vector3(oa.x, 0, oa.y)
				var ob_bas := Vector3(ob.x, 0, ob.y)
				var oa_haut := Vector3(oa.x, 0.6, oa.y)
				var ob_haut := Vector3(ob.x, 0.6, ob.y)
				var cote: int = int(cotes[no_mur]) if no_mur < cotes.size() else 0
				if masure != "" and no_mur == int(Masures.fiches()[masure]["mur"]):
					cote = Masures.COTE_NU
				if grille:
					var rien := Vector3.ZERO
					bati.triangle(ba, bb, hb, normale, col, rien, rien, rien, Vector2.ZERO, Vector2(longueur, 0), Vector2(longueur, 1), Vector2(8, 1))
					bati.triangle(ba, hb, ha, normale, col, rien, rien, rien, Vector2.ZERO, Vector2(longueur, 1), Vector2(0, 1), Vector2(8, 1))
					no_mur += 1
					continue
				var u2 := Vector2(code + 2048.0 * cote if style != 0 else code, longueur)
				if pente > 0.0:
					ha = Vector3(a.x - oa.x * pente, na + y1, a.y - oa.y * pente)
					hb = Vector3(b.x - ob.x * pente, nb + y1, b.y - ob.y * pente)
					normale = Vector3(nn.x, pente / (y1 - y0), nn.y).normalized()
					haut_pos[a] = Vector2(ha.x, ha.z)
					if (style & 16) != 0 and avec_relief and longueur > 2.5:
						_lucarnes(bati, a, b, nn, longueur, base + y0, base + y1, pente, graine, col)
				var ua := Vector2(0, y1)
				var ub := Vector2(longueur, y1)
				var filant_mur := a_filant and (cote == 0 or cote == 3) and longueur >= 3.0
				var col_mur := col
				if filant_mur:
					col_mur = Color(col.r, col.g, col.b, 0.9 if etage_filant == 1 else 0.8)
				if en_pierre:
					# Le dessin des pierres court d'un pan à l'autre, et monte avec la rue.
					ua.x = parcouru
					ub.x = parcouru + longueur
					parcouru = ub.x
					u2.y = y1
					bati.triangle(ba, bb, hb, normale, col, oa_bas, ob_bas, ob_haut, Vector2(ua.x, y0), Vector2(ub.x, y0), ub, u2)
					bati.triangle(ba, hb, ha, normale, col, oa_bas, ob_haut, oa_haut, Vector2(ua.x, y0), ub, ua, u2)
					haut_contour[a] = oa_haut
					no_mur += 1
					continue
				bati.triangle(ba, bb, hb, normale, col_mur, oa_bas, ob_bas, ob_haut, ua, ub, ub, u2)
				bati.triangle(ba, hb, ha, normale, col_mur, oa_bas, ob_haut, oa_haut, ua, ub, ua, u2)
				if filant_mur and maxf(bati.sol.x, bati.sol.y) < etage_filant * h_etage - 2.3:
					_balcon(bati, a, b, nn, longueur, base + etage_filant * h_etage, col, cote != 3 or etage_filant > 1)
				if not leger and (style & 1) != 0 and cote != 1 and famille != 3 and epoque < 2 and y0 < 0.5 and longueur > 1.5 and y1 > 5.0:
					var angle_c := atan2(-nn.y, nn.x)
					var milieu_c := (a + b) * 0.5 + nn * 0.14
					var teinte_c := Color(col.r * 0.9, col.g * 0.9, col.b * 0.9)
					bati.boite(Vector3(milieu_c.x, base + y1 - 0.2, milieu_c.y), Vector3(0.28, 0.3, longueur + 0.28), teinte_c, angle_c)
				haut_contour[a] = oa_haut
			no_mur += 1
		debut += n_pts
	if p.size() > 10:
		if m.devantures == null:
			m.devantures = Vitrines.new()
			m.devantures.t = bati
			m.devantures.fin = bati
			m.devantures.riche = reglages.get("volets", true)
		for v in p[10]:
			m.devantures.dresser(v, base, h_etage, y1, entrees, a_filant and avec_relief and etage_filant == 1)
	bati.niveau = base
	bati.sol = Vector2.ZERO
	var code_toit := Vector2(float(STYLE_ARDOISE + 8192 * graine), 0) if (style & STYLE_ARDOISE) != 0 and style != STYLE_SERRE else Vector2(24.0 if code == 24.0 else 0.0, 0)
	# Un volume suspendu (corniche, étage en avancée, mâchicoulis) est fermé par-dessous : en grimpant, René ne
	# doit pas entrer dedans. Rien à dessiner, le mur du dessous le cache.
	var ferme := solide and visible and not suit and y0 >= 1.5 and _grand(premier)
	for i in range(0, tris.size(), 3):
		var a: Vector2 = points[tris[i]]
		var b: Vector2 = points[tris[i + 1]]
		var c: Vector2 = points[tris[i + 2]]
		var ya := (float(pose[tris[i]]) if suit else base) + y1
		var yb := (float(pose[tris[i + 1]]) if suit else base) + y1
		var yc := (float(pose[tris[i + 2]]) if suit else base) + y1
		var pa := Vector3(a.x, ya, a.y)
		var pb := Vector3(b.x, yb, b.y)
		var pc := Vector3(c.x, yc, c.y)
		if solide:
			(m.collisions if visible else m.bornes).append_array([pa, pb, pc])
		if ferme:
			m.collisions.append_array([Vector3(a.x, base + y0, a.y), Vector3(c.x, base + y0, c.y), Vector3(b.x, base + y0, b.y)])
		if pente > 0.0:
			var a2: Vector2 = haut_pos.get(a, a)
			var b2: Vector2 = haut_pos.get(b, b)
			var c2: Vector2 = haut_pos.get(c, c)
			pa = Vector3(a2.x, ya, a2.y)
			pb = Vector3(b2.x, yb, b2.y)
			pc = Vector3(c2.x, yc, c2.y)
		if visible and not grille:
			bati.triangle(pa, pb, pc, Vector3.UP, col, haut_contour.get(a, Vector3.UP),
					haut_contour.get(b, Vector3.UP), haut_contour.get(c, Vector3.UP),
					Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, code_toit)
	bati.niveau = 0.0


## Un mur se partage en étages entiers sous sa corniche : la même règle que `hauteur_etage` dans toon.gdshaderinc,
## pour que les balcons tombent au pied des fenêtres. `haut` : du rez-de-chaussée au haut du mur.
static func hauteur_etage(famille: int, epoque: int, graine: int, haut: float, commerce: bool) -> float:
	# Sans les 0,0013, un mur d'un compte rond hésiterait entre deux nombres d'étages, d'un point de l'écran à l'autre.
	var voulu := 2.7 if epoque >= 2 else 3.0 + 0.1 * float(graine % 4)
	match famille:
		1:
			voulu = 2.7
		3:
			voulu = 3.4
		4:
			voulu = 4.3
		7:
			voulu = 2.8
	var nb := floorf((haut - 0.25) / voulu + 0.4513)
	if commerce:
		nb = minf(nb, floorf((haut - 0.25) / 3.16 + 0.0013))
	return minf((haut - 0.25) / maxf(nb, 1.0), voulu * 1.25)


## Plus d'un mètre carré et demi : ni un cadre de fenêtre, ni un corbeau.
static func _grand(contour: Array) -> bool:
	var aire := 0.0
	var n := contour.size()
	for i in range(0, n, 2):
		aire += float(contour[i]) * float(contour[(i + 3) % n]) - float(contour[(i + 2) % n]) * float(contour[i + 1])
	return absf(aire) > 3.0


## Lucarnes en volume sur le brisis des toits mansardés, alignées sur celles
## que dessine le shader (même règle entière pour l'espacement).
func _lucarnes(tas: Tas, a: Vector2, b: Vector2, nn: Vector2, longueur: float, y0: float, y1: float,
		pente: float, graine: int, col: Color) -> void:
	var cellule := 2.8 + 0.2 * float(graine % 10)
	var n := int(longueur / cellule)
	if n < 1:
		return
	var decal := (longueur - n * cellule) * 0.5
	var dir := (b - a) / longueur
	var dehors := Vector3(nn.x, 0, nn.y)
	var le_long := Vector3(dir.x, 0, dir.y)
	var angle := atan2(-nn.y, nn.x)
	var bas := maxf(y1 - 2.6, y0 + 0.15)
	var hauteur := minf(1.6, y1 - 0.15 - bas)
	if hauteur < 0.8:
		return
	var largeur := minf(cellule * 0.42, 1.7)
	var fond := pente * (bas + hauteur - y0) / (y1 - y0) + 0.1
	var profondeur := fond + 0.06
	var blanc := Color(0.95, 0.94, 0.92)
	var zero := Vector3.ZERO
	var u2 := Vector2(float(12 + 8192 * graine), 0)
	for k in n:
		var p := a + dir * (decal + (k + 0.5) * cellule)
		var centre := Vector3(p.x, bas + hauteur * 0.5, p.y) + dehors * (0.06 - profondeur * 0.5)
		tas.boite(centre, Vector3(profondeur, hauteur, largeur), col, angle)
		tas.boite(centre + Vector3(0, hauteur * 0.5 + 0.06, 0) + dehors * 0.08, Vector3(profondeur + 0.2, 0.12, largeur + 0.24), col.darkened(0.15), angle)
		var q0 := Vector3(p.x, bas, p.y) + dehors * 0.075 - le_long * (largeur * 0.5)
		var q1 := q0 + le_long * largeur
		var h3 := Vector3(0, hauteur, 0)
		tas.triangle(q0, q1, q1 + h3, dehors, blanc, zero, zero, zero, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), u2)
		tas.triangle(q0, q1 + h3, q0 + h3, dehors, blanc, zero, zero, zero, Vector2(0, 0), Vector2(1, 1), Vector2(0, 1), u2)


## Balcon filant en vrai relief : dalle, consoles et garde-corps ajouré.
## Sans collision : il est à hauteur d'étage, au-dessus des têtes.
## `consoles` : non juste au-dessus d'une boutique, où elles cacheraient son nom.
func _balcon(tas: Tas, a: Vector2, b: Vector2, nn: Vector2, longueur: float, y: float, col: Color, consoles := true) -> void:
	var dir := (b - a) / longueur
	var dehors := Vector3(nn.x, 0, nn.y)
	var le_long := Vector3(dir.x, 0, dir.y)
	var angle := atan2(-nn.y, nn.x)
	var portee := 0.75
	var d0 := a + dir * 0.2
	var long_b := longueur - 0.4
	var milieu := a + dir * (longueur * 0.5)
	var pierre := Color(col.r * 0.86, col.g * 0.86, col.b * 0.86)
	tas.boite(Vector3(milieu.x, y - 0.07, milieu.y) + dehors * (portee * 0.5), Vector3(portee, 0.14, long_b), pierre, angle)
	var n_consoles := maxi(int(long_b / 2.8), 1) + 1
	for i in (n_consoles if consoles else 0):
		var p := d0 + dir * (0.15 + (long_b - 0.3) * float(i) / float(n_consoles - 1))
		tas.boite(Vector3(p.x, y - 0.3, p.y) + dehors * 0.25, Vector3(0.5, 0.32, 0.18), pierre, angle)
	# Garde-corps : trois panneaux ajourés (style 8), visibles des deux côtés.
	var base := Vector3(d0.x, y, d0.y)
	var coin0 := base + dehors * (portee - 0.05)
	var coin1 := coin0 + le_long * long_b
	var fin := base + le_long * long_b
	var haut := Vector3(0, 1.0, 0)
	var u2 := Vector2(8, 0)
	var zero := Vector3.ZERO
	var noir := Color(0.12, 0.12, 0.16)
	var panneaux := [[base, coin0, portee - 0.05, -le_long], [coin0, coin1, long_b, dehors], [coin1, fin, portee - 0.05, le_long]]
	for pan in panneaux:
		var p0: Vector3 = pan[0]
		var p1: Vector3 = pan[1]
		var l: float = pan[2]
		var nrm: Vector3 = pan[3]
		for sens in [nrm, -nrm]:
			tas.triangle(p0, p1, p1 + haut, sens, noir, zero, zero, zero, Vector2(0, 0), Vector2(l, 0), Vector2(l, 1), u2)
			tas.triangle(p0, p1 + haut, p0 + haut, sens, noir, zero, zero, zero, Vector2(0, 0), Vector2(l, 1), Vector2(0, 1), u2)


static func _contour(n1: Vector2, n2: Vector2) -> Vector2:
	var s := n1 + n2
	if s.length_squared() < 0.0001:
		return n1
	s = s.normalized()
	var cosinus := maxf(s.dot(n1), 0.5)
	return s / cosinus


## Toit à quatre pans : [couleur, y_base, hauteur, [x0,z0, x1,z1, x2,z2, x3,z3]]
func _toit(t: Array) -> void:
	var col := couleur(int(t[0]))
	var y: float = t[1]
	var h: float = t[2]
	var q: Array = t[3]
	var coins: Array[Vector2] = []
	for i in 4:
		coins.append(Vector2(q[i * 2], q[i * 2 + 1]))
	var centre := (coins[0] + coins[1] + coins[2] + coins[3]) / 4.0
	for i in 4:
		coins[i] = centre + (coins[i] - centre) * 1.04 + (coins[i] - centre).normalized() * 0.25
	var l01 := coins[0].distance_to(coins[1])
	var l12 := coins[1].distance_to(coins[2])
	var axe: Vector2
	var longueur: float
	var largeur: float
	if l01 >= l12:
		axe = (coins[1] - coins[0]).normalized()
		longueur = l01
		largeur = l12
	else:
		axe = (coins[2] - coins[1]).normalized()
		longueur = l12
		largeur = l01
	var demi_faite := maxf((longueur - largeur) * 0.5, 0.0)
	var f1 := centre + axe * demi_faite
	var f2 := centre - axe * demi_faite
	var m := _morceau(centre.x, centre.y)
	var c3 := Vector3(centre.x, y + h * 0.5, centre.y)
	var sommets: Array[Vector3] = []
	for cc in coins:
		sommets.append(Vector3(cc.x, y, cc.y))
	var F1 := Vector3(f1.x, y + h, f1.y)
	var F2 := Vector3(f2.x, y + h, f2.y)
	var u2 := Vector2(float(STYLE_ARDOISE + 8192 * (absi(int(centre.x * 3.0)) % 500)), 0)
	var z := Vector2.ZERO
	for i in 4:
		var a := sommets[i]
		var b := sommets[(i + 1) % 4]
		var milieu := (a + b) * 0.5
		var da := Vector2(a.x, a.z)
		var db := Vector2(b.x, b.z)
		var g1 := F1 if da.distance_to(f1) <= da.distance_to(f2) else F2
		var g2 := F1 if db.distance_to(f1) <= db.distance_to(f2) else F2
		var oa := _contour_toit(a, c3)
		var ob := _contour_toit(b, c3)
		var o_faite := Vector3(0, 1, 0)
		if g1 == g2:
			var nrm := (b - a).cross(g1 - a).normalized()
			if nrm.dot(milieu - c3) < 0:
				nrm = -nrm
			m.bati.triangle(a, b, g1, nrm, col, oa, ob, o_faite, z, z, z, u2)
			m.collisions.append_array([a, b, g1])
		else:
			var nrm2 := (b - a).cross(g2 - a).normalized()
			if nrm2.dot(milieu - c3) < 0:
				nrm2 = -nrm2
			m.bati.triangle(a, b, g2, nrm2, col, oa, ob, o_faite, z, z, z, u2)
			m.bati.triangle(a, g2, g1, nrm2, col, oa, o_faite, o_faite, z, z, z, u2)
			m.collisions.append_array([a, b, g2, a, g2, g1])
	m.bati.triangle(sommets[0], sommets[1], sommets[2], Vector3.DOWN, col, Vector3.DOWN, Vector3.DOWN, Vector3.DOWN)
	m.bati.triangle(sommets[0], sommets[2], sommets[3], Vector3.DOWN, col, Vector3.DOWN, Vector3.DOWN, Vector3.DOWN)


## Toit à pans calculé par outils/fabriquer_sud.py : [couleur, couleur du mur, y, nombre de coins,
## [x, z, hauteur...], triangles des pans, triangles des pignons, graine, matière]. Les coins viennent d'abord ;
## matières : 0 ardoise, 1 tuile, 2 zinc ou tôle, 3 verre (outils/ign/batir.py).
func _toiture(t: Array) -> void:
	var col := couleur(int(t[0]))
	var col_mur := couleur(int(t[1]))
	var y0: float = t[2]
	var nb: int = int(t[3])
	var plat: Array = t[4]
	var pts := PackedVector3Array()
	var centre := Vector3.ZERO
	for i in range(0, plat.size(), 3):
		pts.append(Vector3(plat[i], y0 + float(plat[i + 2]), plat[i + 1]))
	for i in nb:
		centre += pts[i] / nb
	var contours := PackedVector3Array()
	for i in pts.size():
		contours.append(_contour_toit(pts[i], centre) if i < nb else Vector3.UP)
	var m := _morceau(centre.x, centre.z)
	var bati := m.bati
	for nom in m.masures:
		if nom != "adam" and Masures.couvre(nom, Vector2(centre.x, centre.z)):
			bati = m.masures[nom]
	var z := Vector2.ZERO
	var u2 := Vector2(float(STYLE_ARDOISE + 256 * (int(t[8]) if t.size() > 8 else 0) + 8192 * int(t[7])), 0)
	var pans: Array = t[5]
	var raides := {}                       # chaque arête d'un pan très raide, et le point qui lui fait face
	for i in range(0, pans.size(), 3):
		var a: int = pans[i]
		var b: int = pans[i + 1]
		var c: int = pans[i + 2]
		var nrm := (pts[b] - pts[a]).cross(pts[c] - pts[a]).normalized()
		if nrm.y < 0.0:
			nrm = -nrm
		bati.triangle(pts[a], pts[b], pts[c], nrm, col, contours[a], contours[b], contours[c], z, z, z, u2)
		m.collisions.append_array([pts[a], pts[b], pts[c]])
		if nrm.y < TRES_RAIDE:
			for e: Vector3i in [Vector3i(a, b, c), Vector3i(b, c, a), Vector3i(c, a, b)]:
				var arete := mini(e.x, e.y) * 4096 + maxi(e.x, e.y)
				if raides.has(arete):
					_faitiere(m, pts[e.x], pts[e.y], pts[e.z], pts[raides[arete]])
				raides[arete] = e.z
	var pignons: Array = t[6]
	for i in range(0, pignons.size(), 3):
		var a: int = pignons[i]
		var b: int = pignons[i + 1]
		var c: int = pignons[i + 2]
		var nrm := (pts[b] - pts[a]).cross(Vector3.UP).normalized()
		if nrm.dot(pts[a] - centre) < 0.0:
			nrm = -nrm
		bati.triangle(pts[a], pts[b], pts[c], nrm, col_mur, contours[a], contours[b], Vector3.UP)
		m.collisions.append_array([pts[a], pts[b], pts[c]])
	# Le dessous du débord, qu'on voit depuis le trottoir.
	var bas := PackedVector2Array()
	for i in nb:
		bas.append(Vector2(pts[i].x, pts[i].z))
	var tris := Geometry2D.triangulate_polygon(bas)
	for i in range(0, tris.size(), 3):
		bati.triangle(pts[tris[i]], pts[tris[i + 1]], pts[tris[i + 2]], Vector3.DOWN, col_mur, Vector3.DOWN, Vector3.DOWN, Vector3.DOWN)


## Entre deux pans trop raides pour y tenir debout, une faîtière plate, large comme une semelle, où René marche en
## équilibre. Solide, mais rien à dessiner.
static func _faitiere(m: Morceau, a: Vector3, b: Vector3, face: Vector3, dos: Vector3) -> void:
	var bas := minf(a.y, b.y)
	var long := Vector2(b.x - a.x, b.z - a.z)
	if maxf(face.y, dos.y) > bas - 0.3 or long.length() < 1.2 or absf(b.y - a.y) > 0.35 * long.length():
		return
	var bord := Vector3(-long.y, 0, long.x).normalized() * 0.2
	m.collisions.append_array([a - bord, b - bord, b + bord, a - bord, b + bord, a + bord])


static func _contour_toit(p: Vector3, centre: Vector3) -> Vector3:
	var d := Vector3(p.x - centre.x, 0, p.z - centre.z).normalized()
	return Vector3(d.x, 0.5, d.z)


## Flèche de clocher : [couleur, x, z, y_base, rayon, y_pointe, côtés]
func _fleche(f: Array) -> void:
	var col := couleur(int(f[0]))
	var x: float = f[1]
	var z: float = f[2]
	var y0: float = f[3]
	var r: float = f[4]
	var y1: float = f[5]
	var cotes: int = int(f[6])
	var m := _morceau(x, z)
	var pointe := Vector3(x, y1, z)
	var base := Vector3(x, y0, z)
	var u2 := Vector2(float(STYLE_ARDOISE), 0)
	var zz := Vector2.ZERO
	for i in cotes:
		var a0 := TAU * i / cotes + PI / cotes
		var a1 := TAU * (i + 1) / cotes + PI / cotes
		var pa := Vector3(x + cos(a0) * r, y0, z + sin(a0) * r)
		var pb := Vector3(x + cos(a1) * r, y0, z + sin(a1) * r)
		var milieu := (pa + pb) * 0.5
		var nrm := (pb - pa).cross(pointe - pa).normalized()
		if nrm.dot(milieu - base) < 0:
			nrm = -nrm
		var oa := Vector3(cos(a0), 0.3, sin(a0))
		var ob := Vector3(cos(a1), 0.3, sin(a1))
		m.bati.triangle(pa, pb, pointe, nrm, col, oa, ob, Vector3.UP, zz, zz, zz, u2)
		m.collisions.append_array([pa, pb, pointe])
	if f.size() > 7:
		# Une girouette et son fanion, sur un toit qui n'est pas celui d'une église.
		m.bati.boite(pointe + Vector3(0, 1.0, 0), Vector3(0.1, 2.0, 0.1), couleur(0x3A3D48))
		m.bati.boite(pointe + Vector3(0.65, 1.6, 0), Vector3(1.3, 0.7, 0.05), couleur(0x2F4A9A))
		m.bati.boite(pointe + Vector3(0.65, 1.6, 0), Vector3(1.3, 0.16, 0.07), couleur(0xE8C04C))
		return
	# Petite croix dorée au sommet.
	m.bati.boite(pointe + Vector3(0, 1.2, 0), Vector3(0.18, 2.4, 0.18), couleur(0xE2B84A))
	m.bati.boite(pointe + Vector3(0, 1.7, 0), Vector3(1.1, 0.18, 0.18), couleur(0xE2B84A))


func _poser_morceaux(racine: Node3D) -> void:
	for cle in morceaux.keys():
		var m: Morceau = morceaux[cle]
		# Rien à garder ici : les sommets du centre pèsent 110 Mo, et le constructeur reste en vie.
		morceaux.erase(cle)
		var noeud := Node3D.new()
		noeud.name = "Morceau_%d_%d" % [cle.x, cle.y]
		racine.add_child(noeud)
		if not m.bati.vide():
			var murs := _instance(noeud, "Batiments", m.bati.maillage(true), _mat_nu if _mat_nu else mat_bati, true)
			if _encre:
				_instance(noeud, "Traits", murs.mesh, _encre, false).visibility_range_end = float(reglages["portee_traits"])
		for nom in m.masures:
			_instance(noeud, "Masure_" + nom, m.masures[nom].maillage(true), Masures.matieres.get(nom, mat_bati), true)
		if not m.eau.vide():
			_instance(noeud, "Eau", m.eau.maillage(false), mat_eau, false)
		if m.devantures and not m.devantures.halos.is_empty():
			var lueurs := MultiMeshInstance3D.new()
			lueurs.name = "LueursVitrines"
			lueurs.multimesh = Mobilier.lot(_flaque, m.devantures.halos, m.devantures.lueurs)
			lueurs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			lueurs.visibility_range_end = 170.0
			lueurs.visible = Phares.allumes
			lueurs.add_to_group("phares")
			noeud.add_child(lueurs)
		_solide(noeud, "Collisions", m.collisions)
		var bornes := _solide(noeud, "Bornes", m.bornes)
		if bornes:
			bornes.add_to_group("insaisissable")


## Les sols drapés sur le terrain (rues, trottoirs, pelouses) et la maçonnerie des quais et des ponts, un
## bloc de 160 m à la fois.
func _sols(racine: Node3D, octets: PackedByteArray) -> void:
	if octets.is_empty():
		return
	var place := 4
	for k in octets.decode_u32(0):
		for nom in ["Sol", "Ouvrages"]:
			var lue: Array = Paquet.nappe(octets, place, nom == "Ouvrages")
			place = lue[1]
			if lue[0]:
				_instance(racine, "%s_%d" % [nom, k], lue[0], mat_sol, nom == "Ouvrages")


func _solide(parent: Node3D, nom: String, faces: PackedVector3Array) -> StaticBody3D:
	if faces.is_empty():
		return null
	var corps := StaticBody3D.new()
	corps.name = nom
	corps.collision_layer = COUCHE_DECOR
	var forme := ConcavePolygonShape3D.new()
	forme.backface_collision = true
	forme.set_faces(faces)
	ajouter_forme(corps, forme, Transform3D.IDENTITY)
	parent.add_child(corps)
	return corps


## Donne une forme de plus à un corps, sans créer de nœud : la ville en compte des milliers.
static func ajouter_forme(corps: CollisionObject3D, forme: Shape3D, place: Transform3D) -> void:
	var proprietaire := corps.create_shape_owner(corps)
	corps.shape_owner_set_transform(proprietaire, place)
	corps.shape_owner_add_shape(proprietaire, forme)


func _instance(parent: Node3D, nom: String, mesh: Mesh, mat: Material, ombre: bool) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = nom
	mi.mesh = mesh
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if ombre else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


## Fabrique les modèles que tous les quartiers se partagent. À appeler dans le fil principal.
func preparer_modeles() -> void:
	mobilier.preparer()
	if not _troncs.is_empty():
		return
	Arbres.preparer()
	for rayon in [0.22, 0.38, 0.7]:
		var tronc := CylinderShape3D.new()
		tronc.radius = rayon
		tronc.height = 4.0
		_troncs.append(tronc)


## Un arbre : [x, z, échelle, code, largeur]. Code : une nuance (0 à 3), puis 4 * (1 + espèce) quand on la connaît
## (outils/ign/planter.py). Largeur : celle du houppier, en centièmes de son modèle.
func _arbres(racine: Node3D, arbres: Array) -> void:
	if arbres.is_empty():
		return
	preparer_modeles()
	var corps := StaticBody3D.new()
	corps.name = "ArbresCollision"
	corps.collision_layer = COUCHE_DECOR
	# Un carré de ville à la fois : seuls les arbres qu'on regarde sont dessinés.
	var carres := {}
	for a in arbres:
		var pied := Vector3(a[0], Relief.hauteur(a[0], a[1]) - 0.06, a[1])
		# Cinq espèces : tilleul rond, platane haut à l'écorce claire, conifère, chêne large, peuplier élancé.
		var code := int(a[3])
		@warning_ignore("integer_division")
		var espece := code / 4 - 1
		if espece < 0:
			var g := absi(int(a[0] * 3.0) + int(a[1] * 5.0)) % 100
			espece = 0 if g < 55 else (1 if g < 85 else 2)
		var taille := float(a[2])
		var gros := taille * float(Arbres.TRONCS[espece])
		ajouter_forme(corps, _troncs[0 if gros < 0.8 else (1 if gros < 1.9 else 2)], Transform3D(Basis(), pied + Vector3(0, 2.0, 0)))
		var cle := Vector2i.ZERO if leger else Vector2i(floori(a[0] / CARRE_ARBRES), floori((a[1] - 50.0) / CARRE_ARBRES))
		if not carres.has(cle):
			carres[cle] = []
		carres[cle].append([pied, taille, espece, code % 4, float(a[4]) * 0.01 if a.size() > 4 else 1.0])
	for cle in carres:
		Arbres.planter(racine, "Arbres_%d_%d" % [cle.x, cle.y], carres[cle], Mobilier.lot)
		if Ombres.voulues():
			var poses: Array[Transform3D] = []
			for a in carres[cle]:
				poses.append(Transform3D(Basis.from_scale(Vector3.ONE * a[1] * a[4] * float(Arbres.OMBRAGES[a[2]])), a[0]))
			Mobilier.ombrer(racine, "OmbresArbres_%d_%d" % [cle.x, cle.y], poses, AABB(Vector3(-1.9, 0, -1.9), Vector3(3.8, 1, 3.8)), 120.0)
	racine.add_child(corps)


## Auvents : un toit sur des poteaux, sous lequel on passe (quais, gares routières, verrières du
## Ralliement). Chacun : {sorte, hauteur, contour [x, z...], poteaux [x, z...]}. Les toits ont
## leur propre corps physique, groupe « auvents » : le plan des piétons ne les prend pas pour des murs.
func _auvents(racine: Node3D, liste: Array) -> void:
	if liste.is_empty():
		return
	var toits := StaticBody3D.new()
	toits.name = "Auvents"
	toits.collision_layer = COUCHE_DECOR
	toits.add_to_group("auvents")
	racine.add_child(toits)
	var pieds := StaticBody3D.new()
	pieds.name = "PoteauxAuvents"
	pieds.collision_layer = COUCHE_DECOR
	racine.add_child(pieds)
	var mat_verre := ShaderMaterial.new()
	mat_verre.shader = SHADER_VERRIERE
	for a in liste:
		var t := Tas.new()
		var verre := Tas.new()
		_auvent(a, t, verre, toits, pieds)
		_instance(racine, "Auvent", t.maillage(true), mat_objet, true)
		if not verre.vide():
			_instance(racine, "Verriere", verre.maillage(false), mat_verre, false)


func _auvent(a: Dictionary, t: Tas, verre: Tas, toits: StaticBody3D, pieds: StaticBody3D) -> void:
	var sorte: String = a["sorte"]
	var pts := PackedVector2Array()
	var plat: Array = a["contour"]
	var h := 0.0
	for i in range(0, plat.size(), 2):
		pts.append(Vector2(plat[i], plat[i + 1]))
		h = maxf(h, Relief.hauteur(plat[i], plat[i + 1]))
	h += float(a["hauteur"])
	var aire := 0.0
	for i in pts.size():
		aire += pts[i].cross(pts[(i + 1) % pts.size()])
	if aire < 0.0:
		pts.reverse()
	var acier := couleur(0x46566B)
	var bandeau := acier if sorte == "verriere" else couleur(0xF4F1E8)
	var filet := couleur(0x2F8F8A) if sorte == "quai" else couleur(0xF2B632)
	var epais := 0.18 if sorte == "verriere" else 0.30
	# Bandeau de rive, et l'axe du toit : son plus long côté.
	var axe := Vector2.RIGHT
	var mieux := 0.0
	for i in pts.size():
		var p := pts[i]
		var q := pts[(i + 1) % pts.size()]
		var d := q - p
		var l := d.length()
		if l < 0.05:
			continue
		if l > mieux:
			mieux = l
			axe = d / l
		var nn := Vector2(d.y, -d.x) / l
		var milieu := (p + q) * 0.5
		var angle := atan2(-nn.y, nn.x)
		t.boite(Vector3(milieu.x, h + epais * 0.5, milieu.y), Vector3(0.14, epais, l + 0.14), bandeau, angle)
		if sorte != "verriere":
			t.boite(Vector3(milieu.x, h + epais * 0.36, milieu.y), Vector3(0.18, 0.08, l + 0.18), filet, angle)
	var faces := PackedVector3Array()
	var tris := Geometry2D.triangulate_polygon(pts)
	for i in range(0, tris.size(), 3):
		var c := [pts[tris[i]], pts[tris[i + 1]], pts[tris[i + 2]]]
		var bas: Array[Vector3] = []
		for k in 3:
			bas.append(Vector3(c[k].x, h, c[k].y))
		faces.append_array(bas)
		var haut := Vector3(0, epais - 0.03, 0)
		var z := Vector3.ZERO
		if sorte == "verriere":
			verre.triangle(bas[0] + haut, bas[1] + haut, bas[2] + haut, Vector3.UP, Color.WHITE, z, z, z)
		else:
			t.triangle(bas[0] + haut, bas[1] + haut, bas[2] + haut, Vector3.UP, couleur(0x97A1AE), z, z, z)
			t.triangle(bas[0], bas[1], bas[2], Vector3.DOWN, couleur(0xE4E8EC), z, z, z)
	var travers := Vector2(-axe.y, axe.x)
	var angle_axe := atan2(-axe.y, axe.x)
	var centre := Vector2.ZERO
	for p in pts:
		centre += p / pts.size()
	# Pannes d'acier en travers, tous les deux ou trois mètres.
	var demi := 0.0
	for p in pts:
		demi = maxf(demi, absf((p - centre).dot(axe)))
	var pas := 1.9 if sorte == "verriere" else 3.0
	for k in range(-ceili(demi / pas), ceili(demi / pas) + 1):
		var m := centre + axe * (k * pas)
		for trait_ in Geometry2D.intersect_polyline_with_polygon(PackedVector2Array([m - travers * 60.0, m + travers * 60.0]), pts):
			var p: Vector2 = trait_[0]
			var q: Vector2 = trait_[trait_.size() - 1]
			var c := (p + q) * 0.5
			t.boite(Vector3(c.x, h + (0.04 if sorte == "verriere" else -0.05), c.y), Vector3(0.08, 0.12, p.distance_to(q)), acier if sorte == "verriere" else couleur(0xC4CBD4), angle_axe)
	var forme := ConcavePolygonShape3D.new()
	forme.backface_collision = true
	forme.set_faces(faces)
	var cs := CollisionShape3D.new()
	cs.shape = forme
	toits.add_child(cs)
	var poteaux: Array = a.get("poteaux", [])
	for i in range(0, poteaux.size(), 2):
		var pied := Vector3(poteaux[i], Relief.hauteur(poteaux[i], poteaux[i + 1]), poteaux[i + 1])
		var long := h - pied.y
		var tube := CylinderShape3D.new()
		tube.radius = 0.15
		tube.height = long
		t.boule(pied, Vector3(0.11, long, 0.11), acier, 10, 1, true)
		t.boule(pied, Vector3(0.20, 0.55, 0.20), acier, 10, 1, true)
		for s in [1.0, -1.0]:
			var bras: Vector3 = Vector3(travers.x, 0, travers.y) * s
			t.barre(pied + Vector3(0, long - 1.25, 0), pied + bras * 1.5 + Vector3(0, long - 0.04, 0), 0.055, acier)
		var c2 := CollisionShape3D.new()
		c2.shape = tube
		c2.position = pied + Vector3(0, long * 0.5, 0)
		pieds.add_child(c2)


func _reperes(racine: Node3D, reperes: Array) -> void:
	for r in reperes:
		var l := Label3D.new()
		l.text = r[0]
		l.position = Vector3(r[1], r[3], r[2])
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		# Discret : caché par les murs, à taille réelle, légèrement transparent, et visible
		# seulement à moyenne distance (ni sous le nez, ni à l'autre bout de la ville).
		l.no_depth_test = false
		l.fixed_size = false
		l.pixel_size = 0.03
		l.font_size = 48
		l.outline_size = 10
		l.modulate = Color(1, 1, 1, 0.78)
		l.outline_modulate = Color(0.18, 0.12, 0.3, 0.6)
		l.visibility_range_begin = 30.0
		l.visibility_range_begin_margin = 10.0
		l.visibility_range_end = 220.0
		l.visibility_range_end_margin = 40.0
		l.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		l.add_to_group("noms_lieux")
		racine.add_child(l)
