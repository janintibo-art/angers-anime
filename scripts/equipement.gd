extends Node
## L'arme du roi : portée à la ceinture, dégainée, rengainée, et le coup d'épée. Les armes sont
## des articles « arme » de donnees/survie.json ; leurs modèles viennent de outils/blender/armes.py.
##
## R : dégainer ou rengainer (sans arme : lever les poings, voir bagarre.gd). Clic gauche : frapper
## du plat de la lame. Des boutons font la même chose sur téléphone.
## La lame se range toute seule dans un dialogue, une boutique, un tram ou sur un banc.

const Modeles := preload("res://scripts/modeles.gd")
const Poignee := preload("res://scripts/poignee.gd")
const Sons := preload("res://scripts/sons.gd")
const Perso := preload("res://scripts/personnage.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Promenade := preload("res://scripts/promenade.gd")
const P := "mixamorig_"
## Place du ceinturon et du fourreau sur le roi debout (+X : sa gauche, +Z : devant lui).
## roi_gestes.py envoie la main droite au même endroit pour dégainer.
const CEINTURE := Vector3(0.0, 1.024, 0.0)
const BOUCHE_FOURREAU := Vector3(0.250, 1.045, 0.085)
const PENTE_FOURREAU := Vector3(0.10, -0.80, -0.55)
## Instants des gestes (secondes) : la main prend la poignée, la lame passe devant le roi.
const PRISE := 0.38
const PASSAGE := 0.34
const DUREE_COUP := 0.62
const PORTEE_COUP := 2.6
const PEUR := 6.0

var survie: CanvasLayer
var histoire: Node3D
var joueur: CharacterBody3D
## Article porté à la ceinture (vide : aucun), sauvegardé par survie.gd.
var portee := ""
var degainee := false

var _hanche: BoneAttachment3D
var _paume: BoneAttachment3D
var _poignee: Poignee
var _gauche: Poignee      # la main gauche ne se ferme que pour boxer
var _au_cote: Array[MeshInstance3D] = []   # ceinture, fourreau, arme rangée
var _en_main: MeshInstance3D
var _temps := 0.0
var _echange := -1.0     # instant où l'arme change de place pendant le geste
var _apres := false      # ce que vaudra `degainee` à cet instant
var _coup := -1.0        # instant où la lame passe devant le roi
var _libre_a := 0.0
var _prochain_regard := 0.0
var _effrayes := {}
var _mat: ShaderMaterial
var _bouton_arme: Button
var _bouton_coup: Button


## Matière des armes : aplats toon et contour fin, comme les objets de la ville.
static func matiere() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/toon_objet.gdshader")
	m.set_shader_parameter("couleurs_de_blender", true)
	var contour := ShaderMaterial.new()
	contour.shader = preload("res://shaders/contour.gdshader")
	contour.set_shader_parameter("epaisseur", 0.0010)
	contour.set_shader_parameter("epaisseur_min", 0.0025)
	m.next_pass = contour
	return m


func preparer(p_survie: CanvasLayer, p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	survie = p_survie
	histoire = p_histoire
	joueur = p_joueur
	_boutons()
	var corps := joueur.get("corps_visuel") as Node3D
	var squelettes := corps.find_children("*", "Skeleton3D", true, false) if corps else []
	if squelettes.is_empty():
		return
	var sk := squelettes[0] as Skeleton3D
	var bassin := sk.find_bone(P + "Hips")
	_poignee = Poignee.new()
	_gauche = Poignee.new()
	if bassin < 0 or not _poignee.installer(sk) or not _gauche.installer(sk, "Left"):
		_poignee.free()
		_gauche.free()
		_poignee = null
		return
	_mat = matiere()
	sk.add_child(_poignee)
	sk.add_child(_gauche)
	_hanche = _attache(sk, "Hips")
	_paume = _attache(sk, "RightHand")
	var repos := sk.get_bone_global_rest(bassin).affine_inverse()
	var lame := PENTE_FOURREAU.normalized()
	var fil := Vector3(0, 0.55, -0.80)
	fil = (fil - lame * fil.dot(lame)).normalized()
	var fourreau := repos * Transform3D(Basis(fil, lame, fil.cross(lame)), BOUCHE_FOURREAU - lame * 0.095)
	_au_cote = [_piece(_hanche, repos * Transform3D(Basis(), CEINTURE)), _piece(_hanche, fourreau), _piece(_hanche, fourreau)]
	_en_main = _piece(_paume, _poignee.place_de_l_arme(sk))
	_au_cote[0].mesh = Modeles.maillage("arme_ceinture")


func _attache(sk: Skeleton3D, os: String) -> BoneAttachment3D:
	var a := BoneAttachment3D.new()
	a.bone_name = P + os
	sk.add_child(a)
	return a


func _piece(parent: Node3D, place: Transform3D) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.material_override = _mat
	mi.transform = place
	mi.visible = false
	parent.add_child(mi)
	return mi


# --- Porter, dégainer, frapper ---------------------------------------------------------

## Passe l'arme à la ceinture (ou la range dans le sac si `id` est vide).
func porter(id: String) -> void:
	_rengainer_vite()
	portee = id
	if _poignee == null:
		return
	if id != "":
		var modele := String((survie.call("article", id) as Dictionary).get("modele", ""))
		_au_cote[1].mesh = Modeles.maillage(modele + "_fourreau")
		_au_cote[2].mesh = Modeles.maillage(modele)
		_en_main.mesh = _au_cote[2].mesh
	_montrer()


func _montrer() -> void:
	if _poignee == null:
		return
	# Assis, le fourreau traverserait le banc : on le devine sous la cotte.
	var cote: bool = portee != "" and not joueur.get("assis")
	_au_cote[0].visible = portee != ""
	_au_cote[1].visible = cote
	_au_cote[2].visible = cote and not degainee
	_en_main.visible = portee != "" and degainee


## Pourquoi le roi ne peut pas sortir sa lame ici ; vide s'il peut.
func empechement() -> String:
	return "-" if portee == "" else interdit_ici()


## Pourquoi l'on ne peut pas se battre ici (« - » : sans explication, sinon une rubrique de « armes ») ; vide si l'on peut.
func interdit_ici(poings := false) -> String:
	if Promenade.treve or histoire.occupe() or survie.get("malaise") or joueur.get("bloque") or joueur.get("assis") or joueur.get("passager") or joueur.get("camera_libre") or joueur.get("grimpe"):
		return "-"
	if (survie.get("larcin") as Object).call("en_cours") or histoire.portage.mains_prises():
		return "-"
	var ou := String(histoire.interieurs.get("dedans"))
	if ou.begins_with("commerce") or ou == "theatre":
		return "pas_ici_poings" if poings else "pas_ici"
	return ""


func expliquer(non: String) -> void:
	if non != "-":
		histoire.annoncer(Repliques.phrase("armes/" + non, (survie.donnees.get("armes", {}) as Dictionary).get(non, "")), 3.5)


func basculer() -> void:
	if portee == "":
		survie.bagarre.basculer_garde()
		return
	if _temps < _libre_a:
		return
	if degainee:
		_changer(false)
		return
	var non := empechement()
	if non == "":
		_changer(true)
	else:
		expliquer(non)


## À l'arrêt, le geste se joue en entier ; en marche, la lame change de main d'un coup.
func _changer(sortir: bool) -> void:
	_apres = sortir
	if Vector2(joueur.velocity.x, joueur.velocity.z).length() > 0.5 or not joueur.is_on_floor():
		_echange = _temps
		_libre_a = _temps + 0.3
		return
	joueur.call("geste", "degainer", 0.55, not sortir)
	var duree := 27.0 / 24.0
	_echange = _temps + (PRISE if sortir else duree - PRISE)
	_libre_a = _temps + duree * 0.85


func _rengainer_vite() -> void:
	_echange = -1.0
	_coup = -1.0
	if degainee:
		degainee = false
		_montrer()


func frapper() -> void:
	if not degainee:
		if portee == "":
			survie.bagarre.poing()
		elif not survie.bagarre.adversaires.is_empty():
			basculer()   # attaqué l'épée au côté : le premier clic la dégaine
		return
	if _temps < _libre_a or survie.bagarre.pare or empechement() != "":
		return
	_libre_a = _temps + DUREE_COUP
	_coup = _temps + PASSAGE
	# Le coup part là où regarde le joueur, ou vers l'adversaire le plus proche.
	survie.bagarre.viser()
	joueur.call("geste", "frapper", 0.50)
	Sons.jouer("fendre", -5.0, randf_range(0.94, 1.06))


## La lame passe devant le roi : elle sonne les combattants, et ceux qui sont trop près ont très peur.
func _trancher_l_air() -> void:
	if survie.bagarre.toucher(2.0, 2.2, "BONK !") > 0 or survie.bagarre._passant_devant(1.6):
		return
	var avant := -(joueur.get("corps_visuel") as Node3D).global_basis.z
	var crie := false
	for m in _passants_a(PORTEE_COUP):
		var d: Vector3 = m.noeud.global_position - joueur.global_position
		if avant.dot(d.normalized()) < 0.2:
			continue
		if effrayer(m, "Aaah !", true) and not crie:
			crie = true
			histoire.annoncer(survie.bagarre.phrase_de(m, "cris", "armes"), 4.0)
			histoire.reputation -= 1


# --- Les passants --------------------------------------------------------------------------

func _passants_a(rayon: float) -> Array:
	var vie: Node = histoire.principal.get_node_or_null("Vie")
	if vie == null or String(histoire.interieurs.get("dedans")) != "":
		return []
	return (vie.get("mobiles") as Array).filter(func(m): return m.sorte == "passant" and not m.enfant and (m.noeud as Node3D).visible \
			and (m.noeud as Node3D).global_position.distance_to(joueur.global_position) < rayon)


## Le passant s'éloigne en pressant le pas : à la vue de la lame, ou parce qu'un coup l'a frôlé.
## Faux s'il a déjà réagi à la même chose il y a peu.
func effrayer(m: Object, cri := "!", frole := false) -> bool:
	if m.immobile or (not frole and histoire.rumeur.ami(m.habitant)):
		return false          # une statue ne court pas, et un ami en a vu d'autres
	var cle := m.get_instance_id()
	var e: Dictionary = _effrayes.get_or_add(cle, {"vu": -1.0, "frole": -1.0, "fuit": -1.0})
	if _temps < float(e["frole" if frole else "vu"]):
		return false
	e["vu"] = _temps + 12.0
	if frole:
		e["frole"] = _temps + 12.0
	var loin: Vector3 = m.noeud.global_position - joueur.global_position
	var sens: Vector3 = (m.chemin.a(m.d)[1] as Vector3) * float(m.sens)
	if sens.dot(loin) < 0.0:
		m.sens = -m.sens
	m.pause = 0.0
	if _temps >= float(e["fuit"]):
		# Il court cinq secondes ; la marge évite de l'accélérer deux fois de suite.
		e["fuit"] = _temps + 5.5
		var allure: float = m.vitesse
		m.vitesse = allure * 2.3
		get_tree().create_timer(5.0).timeout.connect(func() -> void: m.vitesse = allure)
	exclamer(m.noeud, cri)
	if m.modele:
		Perso.emotion(m.modele, "peur", 5.0)
	return true


## Un mot qui saute au-dessus d'une tête, façon manga.
## `duree` courte (bagarre) : le mot claque et s'efface vite, un peu de travers.
func exclamer(sur: Node3D, texte: String, hauteur := 2.1, duree := 1.5) -> void:
	var l := Label3D.new()
	l.text = texte
	l.font_size = 72
	l.outline_size = 16
	l.pixel_size = 0.008
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.modulate = Color(1.0, 0.86, 0.30)
	l.outline_modulate = Color(0.45, 0.08, 0.12)
	l.visibility_range_end = 40.0
	if duree < 1.0:
		# Le roi crie à gauche, l'adversaire à droite : deux coups en même temps restent lisibles.
		l.offset = Vector2(randf_range(100.0, 150.0) * (-1.0 if sur == joueur else 1.0), randf_range(-25.0, 45.0))
		l.font_size = 60
	l.position = Vector3(0, hauteur, 0)
	sur.add_child(l)
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", hauteur + 0.35, 0.18).set_ease(Tween.EASE_OUT)
	tw.tween_interval(duree)
	tw.tween_property(l, "modulate:a", 0.0, 0.3)
	tw.parallel().tween_property(l, "outline_modulate:a", 0.0, 0.3)
	tw.tween_callback(l.queue_free)


# --- Déroulement -----------------------------------------------------------------------------

func _process(delta: float) -> void:
	_temps += delta
	if histoire == null or not histoire.get("pret"):
		return
	var non := empechement()
	if (degainee or _echange >= 0.0) and non != "":
		_rengainer_vite()
	if _echange >= 0.0 and _temps >= _echange:
		_echange = -1.0
		degainee = _apres
		Sons.jouer("degainer" if degainee else "rengainer", -6.0)
	_montrer()
	if _coup >= 0.0 and _temps >= _coup:
		_coup = -1.0
		_trancher_l_air()
	if _poignee:
		# Pendant un geste, c'est l'animation qui tient le poignet.
		var geste: bool = _temps < _libre_a
		var poings: bool = survie.bagarre.en_garde
		var posture: bool = String(joueur.get("posture")) != "" and joueur.velocity.length() < 0.5
		_poignee.prise = move_toward(_poignee.prise, 1.0 if degainee or poings else 0.0, delta * 9.0)
		_poignee.oriente = move_toward(_poignee.oriente, 1.0 if degainee and not geste and not posture else 0.0, delta * 7.0)
		_gauche.prise = move_toward(_gauche.prise, 1.0 if poings else 0.0, delta * 9.0)
	if degainee and _temps >= _prochain_regard:
		_prochain_regard = _temps + 0.25
		for m in _passants_a(PEUR):
			effrayer(m)
	var tactile: bool = survie.call("_tactile")
	_bouton_arme.visible = tactile and portee != "" and non != "-"
	_bouton_arme.text = "Rengainer" if degainee else "Dégainer"
	_bouton_coup.visible = tactile and (degainee or survie.bagarre.en_garde) and interdit_ici(true) == ""


func _unhandled_input(event: InputEvent) -> void:
	if histoire == null or not histoire.get("pret") or histoire.occupe():
		return
	if event.is_action_pressed(&"garde"):
		basculer()
	elif event.is_action_pressed(&"frapper"):
		# La souris ne frappe que si le jeu la tient : sinon ce clic sert à la reprendre.
		if not event is InputEventMouseButton or (Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not survie.call("_tactile")):
			frapper()


func _boutons() -> void:
	_bouton_arme = survie.bouton_tactile("barre", "Dégainer", basculer, [4, "epee"])
	# À la place d'« Action », tant que les poings ou la lame sont sortis.
	_bouton_coup = survie.bouton_tactile("rond", "Frapper", frapper, [164.0, Vector2(-276, -120)])


## Le bouton « Frapper » a pris la place du bouton « Action ».
func frappe_au_doigt() -> bool:
	return _bouton_coup.visible
