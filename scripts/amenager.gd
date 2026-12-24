extends CanvasLayer
## Aménager un squat : la pièce vue d'en haut, sans son plafond, comme une maison de poupée. On prend un meuble du bout du
## doigt, on le fait glisser, on le tourne, on le range dans la remise ; ce qui est dans la remise se pose de la même façon.
## Les meubles ne se traversent pas, ils longent les murs, les petits montent sur les tables, les cadres vont aux murs.
##
## Sur l'étagère du bas : toucher un objet le pose tout seul, le tirer vers le haut le sort, tirer de côté fait défiler.
##
## Doigt ou souris : glisser. Molette ou R : tourner. Suppr : ranger. V : tourner la vue. G ou Échap : terminer.
## Manette : stick pour viser, A pour prendre et poser, LB et RB pour tourner, X pour ranger, Y pour la vue, B pour finir.

const Trouvailles := preload("res://scripts/trouvailles.gd")
const Chambre := preload("res://scripts/chambre.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Casque := preload("res://scripts/casque.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Sons := preload("res://scripts/sons.gd")
const PLONGEE := deg_to_rad(62.0)
const CHAMP := 26.0
## Au-dessus, on enlève : poutres, lustres et plafond cacheraient les meubles.
const COUPE := 2.45
const PAS := 0.05
const TOUR := PI / 4.0
const TOUR_FIN := PI / 12.0
## Près d'un mur, le meuble s'y colle.
const AIMANT := 0.14
const BARRE := 118.0
## Ce que le doigt parcourt sur l'étagère avant qu'on sache s'il fait défiler ou s'il sort un objet.
const HESITE := 14.0
## La place des deux colonnes, de part et d'autre de la pièce.
const GAUCHE := 262.0
const DROITE := 208.0
const ROUGE := Vector3(1.5, 0.30, 0.26)

var squats: Node
var chambre: Node
var joueur: CharacterBody3D
var ouvert := false

var _camera: Camera3D
var _vue := 0                  # le quart de tour de la vue
var _choisi := {}              # le meuble en main ou choisi
var _glisse := false
var _neuf := false             # il sort de la remise : s'il ne trouve pas de place, il y retourne
var _avant := {}               # d'où il vient
var _decal := Vector3.ZERO     # du point touché à l'origine du meuble
var _hauteur := 0.0            # la hauteur du point touché, au-dessus du pied du meuble
var _bon := true
var _doigt := -1
var _ici := Vector2.ZERO
var _etagere: ScrollContainer
var _sur_l_etagere := false    # le doigt est parti de là
var _vignette := ""            # l'objet qu'il touche, pas encore sorti
var _defile := false
var _depart := Vector2.ZERO
var _defile_avant := 0
var _curseur: Control          # la visée de la manette
var _cadre: MeshInstance3D
var _tout: Control
var _barre: HBoxContainer
var _vide: Label
var _titre: Label
var _jauge: ProgressBar
var _nom: Label
var _tourner: Button
var _ranger: Button
var _niveau_au_debut := 0


func _init() -> void:
	layer = 31


func preparer(p_squats: Node) -> void:
	squats = p_squats
	chambre = squats.chambre
	joueur = squats.joueur
	visible = false


# --- Ouvrir, fermer -----------------------------------------------------------------------------------------------------

func ouvrir() -> bool:
	if ouvert or chambre.id == "" or squats.occupe():
		return false
	if _tout == null:
		_interface()
	ouvert = true
	visible = true
	_niveau_au_debut = squats.niveau(chambre.id)
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	if joueur.get("assis"):
		joueur.call("se_lever")
	var portage: Node = squats.histoire.portage
	var pris := {}
	if portage.porte():
		pris = chambre.poser_devant(portage.objet)
		if pris.is_empty():
			squats.remise[portage.objet] = int(squats.remise.get(portage.objet, 0)) + 1
		portage.decharger()
	_camera = Camera3D.new()
	_camera.fov = CHAMP
	_camera.near = 0.5
	_camera.far = 80.0
	var env: Environment = (squats.principal.env as Environment).duplicate()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.075, 0.065, 0.125)
	_camera.environment = env
	chambre.piece.add_child(_camera)
	_vue = _meilleure_vue()
	_cadrer(true)
	_camera.current = true
	_couper(true)
	_choisir(pris)
	_garnir_la_barre()
	_dire_le_confort()
	squats.histoire.call("_alleger", true)
	if not Tactile.actif():
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Sons.jouer("papier", -6.0)
	return true


func fermer() -> void:
	if not ouvert:
		return
	_lacher()
	_choisir({})
	ouvert = false
	visible = false
	_couper(false)
	(joueur.get("camera") as Camera3D).current = true
	_camera.queue_free()
	_camera = null
	squats.histoire.call("_alleger", false)
	_degager()
	joueur.set("bloque", false)
	if not Tactile.actif():
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	squats.confort_change()
	if squats.niveau(chambre.id) > _niveau_au_debut:
		squats.feter()
	squats.sauver()


## On a peut-être posé une armoire sur le roi : il se retrouve à côté. Un meuble posé à l'instant n'existe pour la physique
## qu'au pas suivant : on l'attend.
func _degager() -> void:
	var piece: Node3D = chambre.piece
	for k in 2:
		await get_tree().physics_frame
	if chambre.id != "" and is_same(chambre.piece, piece) and not chambre.libre(joueur.global_position - piece.global_position):
		joueur.global_position = piece.global_position + chambre.arrivee() + Vector3(0, 0.05, 0)


## Le toit s'ouvre : le haut de la salle disparaît, ainsi que le mot « Sortir ».
func _couper(oui: bool) -> void:
	var m: ShaderMaterial = chambre.piece.get_meta("matiere")
	m.shader = load("res://shaders/salle_coupe.gdshader") if oui else load("res://shaders/salle.gdshader")
	if oui:
		m.set_shader_parameter("coupe", COUPE)
	(chambre.piece.get_node("Sortie") as Node3D).visible = not oui


# --- La vue --------------------------------------------------------------------------------------------------------------------

## La place qui reste pour la pièce, entre le titre et la remise.
func _place() -> Rect2:
	var e := get_viewport().get_visible_rect().size
	var m := Tactile.marges()
	return Rect2(m.x + GAUCHE, 12.0, e.x - m.x - m.y - GAUCHE - DROITE, e.y - BARRE - 26.0)


func _meilleure_vue() -> int:
	var c: PackedVector2Array = chambre.contour()
	var fin := Vector2.ZERO
	for p in c:
		fin = fin.max(p)
	return 0 if fin.y >= fin.x * 0.98 else 3


## La caméra recule jusqu'à ce que toute la pièce tienne dans la place libre.
func _cadrer(tout_de_suite := false) -> void:
	var c: PackedVector2Array = chambre.contour()
	var fin := Vector2.ZERO
	for p in c:
		fin = fin.max(p)
	var coins: Array[Vector3] = []
	for p in c:
		coins.append(Vector3(p.x, 0.0, p.y))
		coins.append(Vector3(p.x, 1.9, p.y))
	# Vue 0 : on regarde vers le fond (+x), la porte en bas de l'image.
	var cap := -PI / 2.0 + _vue * PI / 2.0
	var base := Basis(Vector3.UP, cap) * Basis(Vector3.RIGHT, -PLONGEE)
	var ecran := get_viewport().get_visible_rect().size
	var place := _place()
	var demi := tan(deg_to_rad(CHAMP) * 0.5)
	var cible := Vector3(fin.x * 0.5, 0.5, fin.y * 0.5)
	var loin := 6.0
	for tour in 12:
		var r := Rect2()
		for i in coins.size():
			var v := base.inverse() * (coins[i] - (cible + base.z * loin))
			var p := Vector2(v.x, -v.y) / (-v.z * demi) * ecran.y * 0.5 + ecran * 0.5
			r = Rect2(p, Vector2.ZERO) if i == 0 else r.expand(p)
		var trop := maxf(r.size.x / place.size.x, r.size.y / place.size.y)
		var d := (r.get_center() - place.get_center()) * demi * loin * 2.0 / ecran.y
		cible += base.x * d.x - base.y * d.y
		loin = clampf(loin * lerpf(1.0, trop, 0.9), 4.0, 60.0)
	var devant := {}
	var face := -INF
	for mur: Array in chambre.murs():
		var s := (mur[2] as Vector2).dot(Vector2(-base.z.x, -base.z.z))
		if s > face:
			face = s
			devant = {"sens": mur[2], "loin": (mur[2] as Vector2).dot(mur[0])}
	(chambre.piece.get_meta("matiere") as ShaderMaterial).set_shader_parameter("mur_devant", Vector3(devant["sens"].x, devant["sens"].y, devant["loin"]))
	var t := Transform3D(base, cible + base.z * loin)
	if tout_de_suite:
		_camera.transform = t
	else:
		var tw := create_tween()
		tw.tween_property(_camera, "transform", t, 0.35).set_trans(Tween.TRANS_CUBIC)


func tourner_la_vue() -> void:
	_vue = (_vue + 1) % 4
	_cadrer()
	Sons.jouer("bouton", -10.0)


## Du doigt à la pièce : [d'où, vers où], dans le repère de la pièce.
func _rayon(p: Vector2) -> Array:
	return [_camera.project_ray_origin(p) - chambre.piece.global_position, _camera.project_ray_normal(p)]


# --- Prendre ----------------------------------------------------------------------------------------------------------------------

## Le meuble sous le doigt, ou le plus proche si le doigt est un peu à côté.
func _sous(p: Vector2) -> Dictionary:
	var r := _rayon(p)
	var mieux := INF
	var choix := {}
	for m in chambre.meubles:
		var b := Trouvailles.boite(m["nom"]).grow(0.02)
		var inv := Transform3D(Basis(Vector3.UP, m["angle"]), m["ou"]).affine_inverse()
		var touche: Variant = b.intersects_ray(inv * (r[0] as Vector3), inv.basis * (r[1] as Vector3))
		var note := INF
		if touche != null:
			note = (inv * (r[0] as Vector3)).distance_to(touche) + (50.0 if Trouvailles.fiche(m["nom"])["pose"] == "tapis" else 0.0)
		else:
			var e := _camera.unproject_position(chambre.piece.global_position + m["ou"] + Vector3(0, b.get_center().y, 0)).distance_to(p)
			if e < 42.0:
				note = 100.0 + e
		if note < mieux:
			mieux = note
			choix = m
	return choix


func _prendre(p: Vector2) -> void:
	var m := _sous(p)
	if m.is_empty():
		_choisir({})
		return
	_choisir(m)
	_saisir(p, m, false)


func _saisir(p: Vector2, m: Dictionary, neuf: bool) -> void:
	_glisse = true
	_neuf = neuf
	_ici = p
	_avant = {"ou": m["ou"], "angle": m["angle"], "sur": m["sur"]}
	var r := _rayon(p)
	var b := Trouvailles.boite(m["nom"])
	_hauteur = clampf(b.get_center().y, 0.0, 0.8)
	_decal = Vector3.ZERO
	if not neuf:
		var ou := _a_hauteur(r, m["ou"].y + _hauteur)
		if ou != Vector3.INF and Vector2(ou.x - m["ou"].x, ou.z - m["ou"].z).length() < b.size.length():
			_decal = Vector3(m["ou"].x - ou.x, 0, m["ou"].z - ou.z)
	Sons.jouer("meuble_leve", -10.0)
	_solide(m, false)


static func _a_hauteur(r: Array, y: float) -> Vector3:
	var d: Vector3 = r[1]
	if absf(d.y) < 0.001:
		return Vector3.INF
	var t: float = (y - (r[0] as Vector3).y) / d.y
	return (r[0] as Vector3) + d * t if t > 0.0 else Vector3.INF


## Le meuble suit le doigt.
func _suivre(p: Vector2) -> void:
	_ici = p
	var m := _choisi
	var f := Trouvailles.fiche(m["nom"])
	var r := _rayon(p)
	_bon = true
	match String(f["pose"]):
		"mur":
			_au_mur(r)
		"plafond":
			var haut := float(chambre.fiche["hauteur"])
			var ou := _a_hauteur(r, haut - 0.55)
			m["ou"] = _arrondi(Vector3(ou.x, haut, ou.z))
			m["sur"] = null
			_bon = chambre.tient(m["nom"], m["ou"], m["angle"], null, m)
		_:
			var sur := {}
			if f["pose"] == "table":
				for autre in chambre.meubles:
					var d: Array = Trouvailles.fiche(autre["nom"]).get("dessus", [])
					if d.is_empty() or is_same(autre, m) or autre["sur"] != null:
						continue
					var ici := _a_hauteur(r, autre["ou"].y + float(d[0]) + _hauteur) + _decal
					if not chambre.plateau_sous(Vector2(ici.x, ici.z), m).is_empty() and is_same(chambre.plateau_sous(Vector2(ici.x, ici.z), m), autre):
						sur = autre
						m["ou"] = Vector3(snappedf(ici.x, 0.02), autre["ou"].y + float(d[0]), snappedf(ici.z, 0.02))
			if sur.is_empty():
				var ici := _a_hauteur(r, _hauteur) + _decal
				var y := 0.0
				if f["pose"] == "tapis":
					y = 0.004 + 0.003 * maxi(chambre.meubles.find(m), 0)
				m["ou"] = _longer_les_murs(m, _arrondi(Vector3(ici.x, y, ici.z)))
			m["sur"] = null if sur.is_empty() else sur
			_bon = chambre.tient(m["nom"], m["ou"], m["angle"], m["sur"], m)
	_montrer()


static func _arrondi(p: Vector3) -> Vector3:
	return Vector3(snappedf(p.x, PAS), p.y, snappedf(p.z, PAS))


## Un cadre glisse d'un mur à l'autre ; il suit le mur que vise le doigt.
func _au_mur(r: Array) -> void:
	var m := _choisi
	var murs: Array = chambre.murs()
	var haut := float(chambre.fiche["hauteur"])
	var mieux := INF
	for i in murs.size():
		var dedans := Vector3(murs[i][2].x, 0, murs[i][2].y)
		var face: float = (r[1] as Vector3).dot(dedans)
		if face > -0.02:
			continue
		var a := Vector3(murs[i][0].x, 0, murs[i][0].y)
		var t: float = (a - (r[0] as Vector3)).dot(dedans) / face
		if t <= 0.0:
			continue
		var ici: Vector3 = (r[0] as Vector3) + (r[1] as Vector3) * t
		var le_long := Vector3((murs[i][1] - murs[i][0]).normalized().x, 0, (murs[i][1] - murs[i][0]).normalized().y)
		var s := (ici - a).dot(le_long)
		var dehors := maxf(maxf(-s, s - float(murs[i][3])), 0.0) + maxf(maxf(0.3 - ici.y, ici.y - COUPE), 0.0)
		if dehors < mieux:
			mieux = dehors
			var b := Trouvailles.boite(m["nom"])
			var large := b.size.x * 0.5
			s = clampf(snappedf(s, PAS), large + 0.03, maxf(float(murs[i][3]) - large - 0.03, large + 0.03))
			var y := clampf(snappedf(ici.y, PAS), 0.12 - b.position.y, minf(haut, COUPE + 0.35) - 0.06 - b.end.y)
			var place: Array = chambre.accrocher(m["nom"], i, s, y, m)
			_bon = not place.is_empty()
			m["ou"] = a + le_long * s + dedans * 0.012 + Vector3(0, y, 0)
			m["angle"] = atan2(dedans.x, dedans.z)
			m["sur"] = null


## Un meuble ne traverse pas les murs : il s'y colle dès qu'il en est tout près.
func _longer_les_murs(m: Dictionary, ou: Vector3) -> Vector3:
	if Trouvailles.fiche(m["nom"])["pose"] == "table" and Trouvailles.boite(m["nom"]).size.x < 0.5:
		return ou
	for tour in 2:
		for mur: Array in chambre.murs():
			var pres := INF
			for c in chambre.coins(Trouvailles.boite(m["nom"]), ou, m["angle"]):
				pres = minf(pres, (c - (mur[0] as Vector2)).dot(mur[2]))
			if pres < AIMANT:
				ou += Vector3(mur[2].x, 0, mur[2].y) * (0.025 - pres)
	return ou


## On le lâche : il se pose là, ou à la place libre la plus proche.
func _lacher() -> void:
	if not _glisse:
		return
	_glisse = false
	_doigt = -1
	var m := _choisi
	_solide(m, true)
	if not _bon:
		var place: Dictionary = chambre.trouver_place(m["nom"], m["ou"], m["angle"], m)
		if place.is_empty() and _neuf:
			_bon = true
			_ranger_le_choisi()
			squats.histoire.annoncer("", 0.0)
			_dire("Plus un pouce de libre ici.")
			return
		if place.is_empty() or Vector2(place["ou"].x - m["ou"].x, place["ou"].z - m["ou"].z).length() > 1.6 and not _neuf:
			place = _avant
		_deplacer(m, place["ou"], place["angle"])
		m["sur"] = place["sur"]
		_bon = true
	else:
		_deplacer(m, m["ou"], m["angle"])
	Chambre.lier(m)
	_neuf = false
	Sons.jouer("meuble_pose", -5.0, clampf(1.25 - Trouvailles.boite(m["nom"]).size.length() * 0.22, 0.75, 1.2))
	_montrer()
	chambre.eclairer()
	_garnir_la_barre()
	_dire_le_confort()


## Change un meuble de place ; ce qu'il porte vient avec lui.
func _deplacer(m: Dictionary, ou: Vector3, angle: float) -> void:
	m["ou"] = Chambre.net(ou)
	m["angle"] = snappedf(angle, Chambre.FIN)
	chambre.emmener(m)


func tourner(pas := TOUR) -> void:
	if _choisi.is_empty() or Trouvailles.fiche(_choisi["nom"])["pose"] == "mur":
		return
	var m := _choisi
	var angle := wrapf(snappedf(m["angle"] + pas, TOUR_FIN), -PI, PI)
	var vieux := {"ou": m["ou"], "angle": m["angle"], "sur": m["sur"]}
	_deplacer(m, m["ou"], angle)
	Sons.jouer("bouton", -12.0)
	if _glisse:
		_suivre(_ici)
		return
	_deplacer(m, _longer_les_murs(m, m["ou"]) if m["sur"] == null and Trouvailles.fiche(m["nom"])["pose"] != "plafond" else m["ou"], angle)
	if not chambre.tient(m["nom"], m["ou"], angle, m["sur"], m):
		var place: Dictionary = chambre.trouver_place(m["nom"], m["ou"], angle, m)
		if place.is_empty() or place["ou"].distance_to(vieux["ou"]) > 1.0:
			_deplacer(m, vieux["ou"], vieux["angle"])
			_dire("Pas la place de tourner.")
		else:
			_deplacer(m, place["ou"], place["angle"])
			m["sur"] = place["sur"]
	Chambre.lier(m)
	_bon = true
	_montrer()
	chambre.eclairer()


func _ranger_le_choisi() -> void:
	if _choisi.is_empty():
		return
	var m := _choisi
	_glisse = false
	_choisir({})
	for nom in chambre.oter(m):
		squats.remise[nom] = int(squats.remise.get(nom, 0)) + 1
	Sons.jouer("fouille", -8.0)
	_garnir_la_barre()
	_dire_le_confort()


## Un objet sort de la remise, sous le doigt ou, d'une simple touche, au milieu de la pièce.
func _sortir(nom: String, p: Vector2) -> void:
	if int(squats.remise.get(nom, 0)) <= 0 or _glisse:
		return
	squats.remise[nom] = int(squats.remise[nom]) - 1
	if int(squats.remise[nom]) <= 0:
		squats.remise.erase(nom)
	var milieu: Vector2 = chambre.contour_milieu()
	var m: Dictionary = chambre.ajouter(nom, Vector3(milieu.x, 0, milieu.y), _camera.global_rotation.y)
	_choisir(m)
	_bon = false
	_saisir(p, m, true)
	_garnir_la_barre()
	_montrer()


# --- Ce qu'on voit ------------------------------------------------------------------------------------------------------------------

func _choisir(m: Dictionary) -> void:
	_choisi = m
	_bon = true
	_montrer()
	if _tout:
		_nom.text = Repliques.majuscule(String(Trouvailles.fiche(m["nom"])["nom"])) if not m.is_empty() else ("Touchez un meuble pour le déplacer." if not chambre.meubles.is_empty() else "")
		_tourner.disabled = m.is_empty() or Trouvailles.fiche(m["nom"])["pose"] == "mur"
		_ranger.disabled = m.is_empty()


## Le meuble en main se soulève un peu ; en rouge, il n'a pas la place.
func _montrer() -> void:
	if _cadre == null:
		_cadre = MeshInstance3D.new()
		_cadre.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.no_depth_test = true
		mat.render_priority = 10
		_cadre.material_override = mat
	if _choisi.is_empty() or not ouvert:
		_cadre.visible = false
		if _cadre.get_parent():
			_cadre.get_parent().remove_child(_cadre)
		return
	var m := _choisi
	chambre.replacer(m)
	var n: Node3D = m["noeud"]
	if _glisse:
		n.position.y += 0.05 if Trouvailles.fiche(m["nom"])["pose"] != "mur" else 0.0
		chambre.emmener(m)
	if _cadre.get_parent() != n:
		if _cadre.get_parent():
			_cadre.get_parent().remove_child(_cadre)
		n.add_child(_cadre)
	_cadre.visible = true
	var b := Trouvailles.boite(m["nom"]).grow(0.035)
	_cadre.mesh = _contour_de(b, Trouvailles.fiche(m["nom"])["pose"] == "mur")
	(_cadre.material_override as StandardMaterial3D).albedo_color = Color(0.98, 0.82, 0.40) if _bon else Color(0.95, 0.28, 0.22)
	if not _bon:
		Trouvailles.eclairer(n.get_node("Objet"), ROUGE)
	else:
		var c: Array = chambre._clarte(m["ou"])
		var j: Vector3 = chambre.piece.get_meta("force_jour")
		var l: Vector3 = chambre.piece.get_meta("force_lampes")
		Trouvailles.eclairer(n.get_node("Objet"), (c[0] as Vector3) * j + (c[1] as Vector3) * l, Vector3.ONE if m["allume"] else Vector3.ZERO)


## Un liseré autour du meuble : au sol, ou contre le mur.
static func _contour_de(b: AABB, au_mur: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var a := Vector3(b.position.x, 0.02, b.position.z)
	var u := Vector3(b.size.x, 0, 0)
	var v := Vector3(0, 0, b.size.z)
	if au_mur:
		a = Vector3(b.position.x, b.position.y, 0.01)
		v = Vector3(0, b.size.y, 0)
	var e := 0.022
	var du := u.normalized() * e
	var dv := v.normalized() * e
	for bande: Array in [[a - du - dv, u + du * 2.0, dv], [a + v - du, u + du * 2.0, dv], [a - du, v, du], [a + u, v, du]]:
		for k in [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2]:
			st.add_vertex([bande[0], bande[0] + bande[1], bande[0] + bande[1] + bande[2], bande[0] + bande[2]][k])
	return st.commit()


func _solide(m: Dictionary, oui: bool) -> void:
	var n: Node3D = m.get("noeud")
	if n and n.has_node("Solide"):
		(n.get_node("Solide").get_child(0) as CollisionShape3D).disabled = not oui


func _dire_le_confort() -> void:
	var liste: Array = squats.niveaux()
	var p: int = squats.points(chambre.id)
	var k: int = squats.niveau(chambre.id)
	_titre.text = String(liste[k]["nom"])
	var bas := float(liste[k]["points"])
	var haut := float(liste[mini(k + 1, liste.size() - 1)]["points"])
	_suite.text = "" if k == liste.size() - 1 else "Prochain rang : %s" % liste[k + 1]["nom"]
	_jauge.max_value = 1.0
	_jauge.value = 1.0 if k == liste.size() - 1 else clampf((p - bas) / maxf(haut - bas, 1.0), 0.0, 1.0)


var _suite: Label
var _tween_mot: Tween


func _dire(mot: String) -> void:
	_nom.text = mot
	if _tween_mot:
		_tween_mot.kill()
	_tween_mot = create_tween()
	_tween_mot.tween_interval(2.5)
	_tween_mot.tween_callback(func() -> void: _choisir(_choisi))


func _garnir_la_barre() -> void:
	Papeterie.vider(_barre)
	for nom in squats.remise:
		var b := Papeterie.carton()
		b.custom_minimum_size = Vector2(104, 96)
		b.tooltip_text = String(Trouvailles.fiche(nom)["nom"])
		b.focus_mode = Control.FOCUS_NONE
		var im := Papeterie.image(Apparence.objet(nom, "trouvailles"), 60)
		im.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 5)
		b.add_child(im)
		if int(squats.remise[nom]) > 1:
			var n := Papeterie.texte("× %d" % int(squats.remise[nom]), 20, Apparence.BORDEAUX, false)
			n.position = Vector2(66, 66)
			b.add_child(n)
		b.set_meta("objet", nom)
		_barre.add_child(b)
	_vide.visible = squats.remise.is_empty()


func _interface() -> void:
	_tout = Control.new()
	_tout.set_anchors_preset(Control.PRESET_FULL_RECT)
	_tout.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_tout)
	var m := Tactile.marges()
	# À gauche : le rang de la maison, ce qui manque pour le suivant, et le meuble qu'on tient.
	var gauche := Papeterie.colonne(10)
	gauche.offset_left = 24.0 + m.x
	gauche.offset_right = GAUCHE - 14.0 + m.x
	gauche.offset_top = 66.0
	gauche.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tout.add_child(gauche)
	_titre = Label.new()
	_titre.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	Apparence.en_titre(_titre, 32, Apparence.OR_CLAIR)
	gauche.add_child(_titre)
	_jauge = Apparence.barre(Vector2(212, 14), Color("e8b04a"))
	_jauge.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	gauche.add_child(_jauge)
	_suite = Label.new()
	_suite.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	Apparence.sur_l_image(_suite, 18, Color(Apparence.CREME, 0.8))
	gauche.add_child(_suite)
	var air := Control.new()
	air.custom_minimum_size.y = 14.0
	gauche.add_child(air)
	_nom = Label.new()
	_nom.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	Apparence.sur_l_image(_nom, 22)
	gauche.add_child(_nom)
	# À droite : les gestes.
	var droite := Papeterie.colonne(10)
	droite.anchor_left = 1.0
	droite.anchor_right = 1.0
	droite.anchor_top = 0.0
	droite.anchor_bottom = 1.0
	droite.offset_left = -196.0 - m.y
	droite.offset_right = -14.0 - m.y
	droite.offset_top = 14.0
	droite.offset_bottom = -BARRE - 12.0
	_tout.add_child(droite)
	var clavier := not Tactile.actif() and not Casque.actif()
	droite.add_child(_bouton("Terminer" + ("  (G)" if clavier else ""), fermer))
	var vide := Control.new()
	vide.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vide.mouse_filter = Control.MOUSE_FILTER_IGNORE
	droite.add_child(vide)
	_tourner = _bouton("Tourner" + ("  (R)" if clavier else ""), tourner)
	droite.add_child(_tourner)
	_ranger = _bouton("Ranger" + ("  (Suppr)" if clavier else ""), _ranger_le_choisi)
	droite.add_child(_ranger)
	droite.add_child(_bouton("Autre côté" + ("  (V)" if clavier else ""), tourner_la_vue))
	# En bas : la remise, sur une étagère.
	var bas := PanelContainer.new()
	bas.add_theme_stylebox_override("panel", Apparence.cadre("cartouche", 34.0, Vector2(18, 9), 2.0, true))
	bas.anchor_top = 1.0
	bas.anchor_bottom = 1.0
	bas.anchor_right = 1.0
	bas.offset_left = 10.0 + m.x
	bas.offset_right = -10.0 - m.y
	bas.offset_top = -BARRE - 2.0
	bas.offset_bottom = -6.0
	_tout.add_child(bas)
	_etagere = ScrollContainer.new()
	_etagere.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	bas.add_child(_etagere)
	_barre = Papeterie.rangee(10)
	_etagere.add_child(_barre)
	_vide = Label.new()
	_vide.text = "La remise est vide. Tout ce que vous ramassez dans la rue peut finir ici."
	_vide.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_vide.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_vide.add_theme_font_size_override("font_size", 22)
	_vide.add_theme_color_override("font_color", Color(Apparence.CREME, 0.8))
	_vide.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bas.add_child(_vide)
	_curseur = Apparence.vignette("main", 46.0)
	_curseur.visible = false
	_tout.add_child(_curseur)


func _bouton(texte: String, action: Callable) -> Button:
	var b := Papeterie.bouton(texte, Callable())
	b.pressed.connect(func() -> void: action.call())
	b.focus_mode = Control.FOCUS_NONE
	return b


# --- Le doigt, la souris, les touches ---------------------------------------------------------------------------------------------------

## Le bouton ou l'objet de la remise qui est là ; rien : on est dans la pièce.
func _controle_sous(p: Vector2) -> Control:
	for b in _tout.find_children("*", "Button", true, false):
		if (b as Control).is_visible_in_tree() and (b as Control).get_global_rect().has_point(p):
			return b
	return null


func _input(event: InputEvent) -> void:
	if not ouvert:
		return
	var fait := true
	if event is InputEventScreenTouch:
		if event.pressed and _doigt < 0:
			fait = _presser(event.position, event.index)
		elif not event.pressed and event.index == _doigt:
			_relacher()
		else:
			fait = false
	elif event is InputEventScreenDrag:
		if event.index == _doigt:
			_bouger(event.position)
		else:
			fait = false
	elif event is InputEventMouseButton and not Tactile.actif():
		match event.button_index:
			MOUSE_BUTTON_LEFT:
				if event.pressed:
					fait = _presser(event.position, 0)
				elif _doigt == 0:
					_relacher()
				else:
					fait = false
			MOUSE_BUTTON_RIGHT:
				if event.pressed:
					tourner()
			MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
				if event.position.y > get_viewport().get_visible_rect().size.y - BARRE:
					fait = false
				elif event.pressed:
					tourner(TOUR_FIN if event.button_index == MOUSE_BUTTON_WHEEL_UP else -TOUR_FIN)
			_:
				fait = false
	elif event is InputEventMouseMotion and not Tactile.actif():
		if _doigt == 0:
			_bouger(event.position)
		else:
			fait = false
	elif event is InputEventKey and event.pressed and not event.echo:
		fait = _touche(event)
	elif event is InputEventJoypadButton:
		fait = _manette(event)
	else:
		fait = event is InputEventKey or event is InputEventJoypadMotion
	if fait and get_viewport():
		get_viewport().set_input_as_handled()


## Vrai si l'on s'en occupe ici ; faux si c'est un bouton qui doit répondre.
func _presser(p: Vector2, doigt: int) -> bool:
	var b := _controle_sous(p)
	if b != null and not b.has_meta("objet"):
		return false
	_doigt = doigt
	_depart = p
	_defile = false
	_sur_l_etagere = b != null or p.y > get_viewport().get_visible_rect().size.y - BARRE
	_vignette = String(b.get_meta("objet")) if b != null else ""
	if _sur_l_etagere:
		_defile_avant = _etagere.scroll_horizontal
	else:
		_prendre(p)
	return true


## Le doigt avance : le meuble suit ; parti de l'étagère, il la fait défiler, ou il en sort l'objet s'il monte.
func _bouger(p: Vector2) -> void:
	if _glisse:
		_suivre(p)
		return
	if not _sur_l_etagere:
		return
	var d := p - _depart
	var monte := d.y < -HESITE and -d.y > absf(d.x) * 0.45 and not _defile
	if _vignette != "" and (monte or p.y < get_viewport().get_visible_rect().size.y - BARRE - 4.0):
		_sortir(_vignette, p)
	elif _defile:
		_etagere.scroll_horizontal = _defile_avant - roundi(d.x)
	elif absf(d.x) > HESITE:
		_defile = true


func _relacher() -> void:
	_doigt = -1
	if not _glisse and _vignette != "" and not _defile:
		_sortir(_vignette, _depart)
	_vignette = ""
	_sur_l_etagere = false
	if not _glisse:
		return
	if _ici.y > get_viewport().get_visible_rect().size.y - BARRE - 6.0:
		if _neuf:            # une simple touche sur la remise : il se pose tout seul
			_bon = false
			_lacher()
		else:                # glissé jusqu'en bas : on le range
			_ranger_le_choisi()
		return
	_lacher()


func _touche(event: InputEventKey) -> bool:
	match event.physical_keycode:
		KEY_R:
			tourner(-TOUR if event.shift_pressed else TOUR)
		KEY_V:
			tourner_la_vue()
		KEY_DELETE, KEY_BACKSPACE:
			_ranger_le_choisi()
		KEY_G, KEY_ESCAPE, KEY_ENTER:
			fermer()
		KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN:
			_pousser({KEY_LEFT: Vector2.LEFT, KEY_RIGHT: Vector2.RIGHT, KEY_UP: Vector2.UP, KEY_DOWN: Vector2.DOWN}[event.physical_keycode])
		KEY_TAB:
			if not chambre.meubles.is_empty() and not _glisse:
				_choisir(chambre.meubles[(chambre.meubles.find(_choisi) + 1) % chambre.meubles.size()])
	return true


## Une flèche du clavier : le meuble choisi avance d'un cran, dans le sens de l'image.
func _pousser(vers: Vector2) -> void:
	if _choisi.is_empty() or _glisse or Trouvailles.fiche(_choisi["nom"])["pose"] == "mur":
		return
	var d := Basis(Vector3.UP, _camera.rotation.y) * Vector3(vers.x, 0, vers.y) * PAS * 2.0
	var ou: Vector3 = _choisi["ou"] + d
	if chambre.tient(_choisi["nom"], ou, _choisi["angle"], _choisi["sur"], _choisi):
		_deplacer(_choisi, ou, _choisi["angle"])
		_montrer()
		chambre.eclairer()


func _manette(event: InputEventJoypadButton) -> bool:
	if not _curseur.visible:
		_curseur.visible = true
		_curseur.position = _place().get_center()
	var p := _curseur.position + Vector2(12, 4)
	match event.button_index:
		JOY_BUTTON_A:
			if event.pressed:
				var b := _controle_sous(p)
				if b is Button and not b.has_meta("objet"):
					(b as Button).pressed.emit()
				else:
					_presser(p, 0)
			elif _doigt == 0:
				_relacher()
		JOY_BUTTON_LEFT_SHOULDER, JOY_BUTTON_RIGHT_SHOULDER:
			if event.pressed:
				tourner(TOUR if event.button_index == JOY_BUTTON_LEFT_SHOULDER else -TOUR)
		JOY_BUTTON_X:
			if event.pressed:
				_ranger_le_choisi()
		JOY_BUTTON_Y:
			if event.pressed:
				tourner_la_vue()
		JOY_BUTTON_B:
			if event.pressed:
				fermer()
	return true


func _process(delta: float) -> void:
	if not ouvert:
		return
	if chambre.id == "":
		fermer()
		return
	var v := Vector2(Input.get_joy_axis(0, JOY_AXIS_LEFT_X), Input.get_joy_axis(0, JOY_AXIS_LEFT_Y))
	if v.length() > 0.2:
		_curseur.visible = true
		_curseur.position = (_curseur.position + v * delta * 620.0).clamp(Vector2.ZERO, get_viewport().get_visible_rect().size - Vector2(20, 20))
		if _doigt == 0:
			_bouger(_curseur.position + Vector2(12, 4))
