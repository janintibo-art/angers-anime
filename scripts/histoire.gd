extends Node3D
## L'histoire du jeu, « René, ça déraille ! » : quêtes, personnages à qui parler, repères à
## atteindre, journal et sauvegarde. Les textes sont dans donnees/histoire.json.
##
## E (ou X à la manette, bouton « Parler » sur téléphone) : parler au personnage proche.
## J (ou Select à la manette, bouton « Journal ») : ouvrir le journal des quêtes.
## `-- --nouvelle-partie` : efface la sauvegarde au lancement.
##
## Les touches 1 à 9 (visite libre) ne valident rien : seuls la marche jusqu'à un losange
## doré et les dialogues font avancer une quête.

const DONNEES := "res://donnees/histoire.json"
const Perso := preload("res://scripts/personnage.gd")
const Dialogue := preload("res://scripts/dialogue.gd")
const Cinematique := preload("res://scripts/cinematique.gd")
const SCHEMA := 1
const PORTEE := 3.2
const RAYON_REPERE := 6.0

## Mis à vrai par le test des collisions, qui n'a pas besoin de l'histoire.
static var desactive := false
## Fichier de sauvegarde ; les tests automatiques en utilisent un autre.
static var fichier := "user://sauvegarde.json"

var principal: Node3D
var joueur: CharacterBody3D
var interieurs: Node3D
var donnees := {}
var dialogue: Dialogue
var pret := false

# État sauvegardé.
var quetes := {}      # id -> "active" ou "finie"
var faits := {}       # "Q01.parler_pixel" -> vrai, "Q01.reperes.statue" -> vrai
var drapeaux := {}
var objets := {}

var pnj := {}         # id -> Node3D
var lieux := {}       # id -> Vector3 (repères et cibles des objectifs)
var balises := {}     # id -> MeshInstance3D
var proche := ""
var _temps := 0.0
var _derniere_sauvegarde := 0.0

var couche: CanvasLayer
var panneau_objectif: Label
var invite: Label
var bandeau: Label
var journal: PanelContainer
var texte_journal: Label
var bouton_parler: Button
var bouton_nouvelle: Button
var losanges := {}    # id -> Label
var camera_dialogue: Camera3D
var aide_voulue := false


## Vrai si la sauvegarde contient ce drapeau (lu avant même de créer l'histoire).
static func sauvegarde_a(drapeau: String) -> bool:
	var s := _lire_sauvegarde()
	return (s.get("drapeaux", {}) as Dictionary).has(drapeau)


static func _lire_sauvegarde() -> Dictionary:
	for chemin in [fichier, fichier + ".bak"]:
		if not FileAccess.file_exists(chemin):
			continue
		var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(chemin))
		if lu is Dictionary and int((lu as Dictionary).get("schema", 0)) == SCHEMA:
			return lu
	return {}


static func effacer_sauvegarde() -> void:
	for chemin in [fichier, fichier + ".bak", fichier + ".tmp"]:
		if FileAccess.file_exists(chemin):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(chemin))


func preparer(p_principal: Node3D, p_joueur: CharacterBody3D, p_interieurs: Node3D) -> void:
	principal = p_principal
	joueur = p_joueur
	interieurs = p_interieurs
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))
	if not (lu is Dictionary):
		push_warning("Histoire : donnees/histoire.json illisible.")
		return
	donnees = lu
	dialogue = Dialogue.new()
	add_child(dialogue)
	dialogue.effet.connect(_effet)
	dialogue.termine.connect(_fin_dialogue)
	_interface()
	couche.visible = false
	_demarrer()


func _demarrer() -> void:
	# Deux images d'attente : les murs de la ville doivent exister pour chercher des places libres.
	await get_tree().physics_frame
	await get_tree().physics_frame
	if not is_inside_tree():
		return
	_placer_lieux()
	var s := _lire_sauvegarde()
	quetes = s.get("quetes", {})
	faits = s.get("faits", {})
	drapeaux = s.get("drapeaux", {})
	objets = s.get("objets", {})
	var cine := principal.get_node_or_null("Cinematique")
	if cine == null:
		var pos: Array = s.get("position", [])
		if pos.size() == 3:
			joueur.global_position = Vector3(pos[0], pos[1], pos[2])
			joueur.set("lacet", float(s.get("lacet", 0.0)))
		else:
			_au_reveil()
		joueur.velocity = Vector3.ZERO
	else:
		await cine.tree_exited
		if not is_inside_tree():
			return
	drapeaux["intro_vue"] = true
	if quetes.is_empty():
		quetes["Q01"] = "active"
	_creer_pnj()
	pret = true
	print("Histoire prête : quête en cours %s" % quete_active())
	_alleger(false)
	couche.visible = true
	_rafraichir()
	sauvegarder()


## Place le joueur au point de réveil, face à la statue.
func _au_reveil() -> void:
	if not lieux.has("reveil"):
		return
	var p: Vector3 = lieux["reveil"]
	joueur.global_position = p
	if lieux.has("statue_centre"):
		var c: Vector3 = lieux["statue_centre"]
		joueur.set("lacet", atan2(p.x - c.x, p.z - c.z))
		(joueur.get("corps_visuel") as Node3D).rotation.y = float(joueur.get("lacet"))


# --- Lieux et personnages --------------------------------------------------------

func _placer_lieux() -> void:
	var trouve: Array = Cinematique.pres_de_la_statue(joueur, principal.get("statues") as Array)
	if trouve.is_empty():
		return
	var reveil: Vector3 = trouve[0]
	var statue: Vector3 = trouve[1]
	lieux["reveil"] = reveil
	lieux["statue_centre"] = statue
	var vers_statue := (statue - reveil)
	vers_statue.y = 0
	vers_statue = vers_statue.normalized()
	var cote := vers_statue.cross(Vector3.UP)
	lieux["pixel"] = _libre(reveil + vers_statue * 2.6 + cote * 1.6, [0.0, 1.0, 2.0, 3.0], reveil)
	lieux["statue"] = _libre(statue + (reveil - statue).normalized() * 5.0, [0.0, 1.5, 3.0], reveil)
	# Le boulevard : la voiture garée la plus proche de la statue (à plus de 15 m).
	var garees: Array = (principal.get("voitures_garees") as Array)
	var mieux := INF
	for v in garees:
		var p := Vector3(float(v[0]), 0, float(v[1]))
		var d := p.distance_to(statue)
		if d > 15.0 and d < mieux:
			mieux = d
			lieux["carrosses"] = p
	if lieux.has("carrosses"):
		lieux["carrosses"] = _libre(lieux["carrosses"], [2.5, 3.5, 5.0, 7.0], lieux["carrosses"])
	# La porte du château : l'entrée percée dans la muraille, vue du dehors.
	var porte: Array = principal.get("porte_chateau") as Array
	if porte.size() >= 2:
		var c := Vector3(float(porte[0]), 0, float(porte[1]))
		var dehors := (statue - c)
		dehors.y = 0
		dehors = dehors.normalized()
		lieux["porte"] = _libre(c + dehors * 9.0, [0.0, 2.0, 4.0, 6.0], c)
		lieux["agent"] = _libre(c + dehors * 6.0 + dehors.cross(Vector3.UP) * 2.5, [0.0, 1.5, 3.0, 5.0], c)
	# Le BAP (fictif), près de la place du Ralliement : le point de départ d'origine de la ville.
	var depart: Array = (principal.get("ville") as Node3D).get_meta("depart", [0, 0])
	lieux["bap"] = _libre(Vector3(float(depart[0]) - 14.0, 0, float(depart[1]) + 10.0), [0.0, 3.0, 6.0, 10.0], Vector3(float(depart[0]), 0, float(depart[1])))


## Point libre le plus proche de `centre` (le joueur peut s'y tenir), sinon `repli`.
func _libre(centre: Vector3, rayons: Array, repli: Vector3) -> Vector3:
	for rayon in rayons:
		for k in 12:
			var a := TAU * k / 12.0
			var p: Vector3 = centre + Vector3(cos(a), 0, sin(a)) * float(rayon)
			if joueur.call("_place_libre", p):
				return Vector3(p.x, 0.0, p.z)
			if float(rayon) == 0.0:
				break
	return Vector3(repli.x, 0.0, repli.z)


func _creer_pnj() -> void:
	var fiches: Dictionary = donnees.get("pnj", {})
	for id in fiches:
		if pnj.has(id) or not lieux.has(id):
			continue
		var fiche: Dictionary = fiches[id]
		var n := Node3D.new()
		n.name = "Pnj_%s" % id
		add_child(n)
		n.position = lieux[id]
		var modele := Perso.creer(String(fiche.get("modele", "")))
		if modele:
			modele.scale *= float(fiche.get("echelle", 1.0))
			n.add_child(modele)
			n.set_meta("modele", modele)
		var nom := Label3D.new()
		nom.text = String(fiche.get("nom", id))
		nom.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		nom.font_size = 40
		nom.outline_size = 10
		nom.pixel_size = 0.004
		nom.modulate = Color(1.0, 0.95, 0.7)
		nom.outline_modulate = Color(0.18, 0.12, 0.3)
		nom.position.y = float(fiche.get("hauteur", 1.6)) + 0.45
		nom.visibility_range_end = 25.0
		n.add_child(nom)
		pnj[id] = n
		_tourner_vers(n, joueur.global_position)


## Caméra de dialogue : par-dessus l'épaule du roi, le personnage dans la moitié haute de
## l'image, au-dessus de la boîte de texte. Le roi se tourne vers celui qui lui parle.
func _cadrer(n: Node3D, hauteur_tete: float) -> void:
	if joueur.get("camera_libre"):
		return
	var ici := joueur.global_position
	var dir := n.global_position - ici
	dir.y = 0
	if dir.length() < 0.2:
		return
	dir = dir.normalized()
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-dir.x, -dir.z)
	if camera_dialogue == null:
		camera_dialogue = Camera3D.new()
		camera_dialogue.near = 0.1
		camera_dialogue.far = 2500.0
		camera_dialogue.fov = 52.0
		add_child(camera_dialogue)
	var cote := dir.cross(Vector3.UP)
	var tete := n.global_position + Vector3(0, hauteur_tete, 0)
	# On essaie l'épaule droite puis la gauche, et on se rapproche si un mur gêne.
	var espace := get_world_3d().direct_space_state
	var choix := ici + Vector3(0, 1.75, 0)
	for essai in [[1.2, 2.3], [-1.2, 2.3], [0.8, 1.4], [-0.8, 1.4]]:
		var p: Vector3 = ici - dir * float(essai[1]) + cote * float(essai[0]) + Vector3(0, 1.75, 0)
		var rayon := PhysicsRayQueryParameters3D.create(ici + Vector3(0, 1.5, 0), p, 1)
		if espace.intersect_ray(rayon).is_empty():
			choix = p
			break
	camera_dialogue.global_position = choix
	camera_dialogue.look_at(tete.lerp(ici + Vector3(0, 1.0, 0), 0.35) - Vector3(0, 0.75, 0))
	camera_dialogue.current = true


## Pendant un dialogue ou le journal : on cache l'aide et les noms de lieux qui flottent.
func _alleger(oui: bool) -> void:
	var aide: Variant = principal.get("aide")
	if aide is CanvasLayer:
		(aide as CanvasLayer).visible = aide_voulue and not oui
	for n in (principal.get("ville") as Node3D).find_children("*", "Label3D", true, false):
		(n as Label3D).visible = not oui
	panneau_objectif.visible = not oui


func _tourner_vers(n: Node3D, cible: Vector3) -> void:
	var d := cible - n.global_position
	if Vector2(d.x, d.z).length() > 0.1:
		n.rotation.y = atan2(-d.x, -d.z)


# --- Quêtes ---------------------------------------------------------------------

func _quete(id: String) -> Dictionary:
	return (donnees.get("quetes", {}) as Dictionary).get(id, {})


## L'objectif en cours d'une quête active (dictionnaire vide s'il n'y en a pas).
func objectif_courant(id_quete: String) -> Dictionary:
	if String(quetes.get(id_quete, "")) != "active":
		return {}
	for o in _quete(id_quete).get("objectifs", []):
		if not faits.has("%s.%s" % [id_quete, o["id"]]):
			return o
	return {}


func quete_active() -> String:
	for id in quetes:
		if String(quetes[id]) == "active":
			return id
	return ""


func _compte(id_quete: String, o: Dictionary) -> int:
	var n := 0
	var prefixe := "%s.%s." % [id_quete, o["id"]]
	for cle in faits:
		if String(cle).begins_with(prefixe):
			n += 1
	return n


## Fait avancer l'objectif `id_objectif` de la quête, seulement si c'est l'objectif en cours.
## `cle` distingue les éléments d'un objectif à compter (les trois repères).
func accomplir(id_quete: String, id_objectif: String, cle := "") -> bool:
	var o := objectif_courant(id_quete)
	if o.is_empty() or String(o["id"]) != id_objectif:
		return false
	var besoin := int(o.get("compte", 1))
	if besoin > 1:
		if cle == "" or faits.has("%s.%s.%s" % [id_quete, id_objectif, cle]):
			return false
		faits["%s.%s.%s" % [id_quete, id_objectif, cle]] = true
		if _compte(id_quete, o) < besoin:
			_rafraichir()
			sauvegarder()
			return true
	faits["%s.%s" % [id_quete, id_objectif]] = true
	if objectif_courant(id_quete).is_empty():
		_finir_quete(id_quete)
	_rafraichir()
	sauvegarder()
	return true


func _finir_quete(id: String) -> void:
	var q := _quete(id)
	if q.get("a_suivre", false):
		# La suite n'est pas encore écrite dans le jeu : la quête reste ouverte.
		return
	quetes[id] = "finie"
	for o in q.get("objets", []):
		objets[String(o)] = true
	annoncer("Quête terminée : %s" % String(q.get("titre", id)))
	var suite := String(q.get("suite", ""))
	if suite != "" and not quetes.has(suite) and not _quete(suite).is_empty():
		quetes[suite] = "active"


## Effets permis dans les dialogues : objectif:Q01.nom, drapeau:nom, objet:nom. Rien d'autre.
func _effet(e: String) -> void:
	var morceaux := e.split(":", true, 1)
	if morceaux.size() < 2:
		return
	match morceaux[0]:
		"objectif":
			var cible := morceaux[1].split(".", true, 1)
			if cible.size() == 2:
				_en_attente.append(cible)
		"drapeau":
			drapeaux[morceaux[1]] = true
		"objet":
			objets[morceaux[1]] = true


var _en_attente: Array = []


func _fin_dialogue() -> void:
	joueur.set("bloque", false)
	_alleger(false)
	if camera_dialogue and camera_dialogue.current:
		(joueur.get("camera") as Camera3D).current = true
	# Les objectifs gagnés dans le dialogue sont validés à la fin, pour ne pas couper la parole.
	for cible in _en_attente:
		accomplir(String(cible[0]), String(cible[1]))
	_en_attente.clear()
	sauvegarder()


func _condition(si: String) -> bool:
	if si == "":
		return true
	var m := si.split(":", true, 1)
	if m.size() < 2:
		return false
	match m[0]:
		"objectif":
			var c := m[1].split(".", true, 1)
			return c.size() == 2 and String(objectif_courant(c[0]).get("id", "")) == c[1]
		"quete_active":
			return String(quetes.get(m[1], "")) == "active"
		"quete_finie":
			return String(quetes.get(m[1], "")) == "finie"
		"drapeau":
			return drapeaux.has(m[1])
	return false


## Engage la conversation avec un personnage (le plus proche si `id` est vide).
func parler(id := "") -> bool:
	if not pret or dialogue.ouvert:
		return false
	if id == "":
		id = proche
	if not pnj.has(id):
		return false
	var fiche: Dictionary = (donnees.get("pnj", {}) as Dictionary).get(id, {})
	for d in fiche.get("dialogues", []):
		if _condition(String(d.get("si", ""))):
			var contenu: Dictionary = (donnees.get("dialogues", {}) as Dictionary).get(String(d.get("dialogue", "")), {})
			if contenu.is_empty():
				return false
			_tourner_vers(pnj[id], joueur.global_position)
			joueur.set("bloque", true)
			joueur.velocity = Vector3.ZERO
			invite.visible = false
			bouton_parler.visible = false
			_cadrer(pnj[id], float(fiche.get("hauteur", 1.6)))
			_alleger(true)
			dialogue.ouvrir(contenu)
			return true
	return false


# --- Balises, repères à l'écran, déroulement ---------------------------------------

## Les lieux que l'objectif en cours demande d'atteindre ou de regarder.
func cibles() -> Array:
	var id := quete_active()
	var o := objectif_courant(id)
	if o.is_empty():
		return []
	if String(o["id"]) == "reperes":
		var liste := []
		for cle in ["statue", "carrosses", "porte"]:
			if lieux.has(cle) and not faits.has("%s.reperes.%s" % [id, cle]):
				liste.append(cle)
		return liste
	var cible := String(o.get("cible", ""))
	return [cible] if lieux.has(cible) else []


func _balise(id: String) -> MeshInstance3D:
	if balises.has(id):
		return balises[id]
	var mi := MeshInstance3D.new()
	var m := CylinderMesh.new()
	m.top_radius = 0.35
	m.bottom_radius = 0.35
	m.height = 40.0
	m.radial_segments = 10
	m.cap_top = false
	m.cap_bottom = false
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(1.0, 0.84, 0.35, 0.22)
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.material = mat
	mi.mesh = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = (lieux[id] as Vector3) + Vector3(0, 20.0, 0)
	add_child(mi)
	balises[id] = mi
	return mi


func _process(delta: float) -> void:
	if not pret:
		return
	_temps += delta
	var dehors := String(interieurs.get("dedans")) == ""
	var libre := dehors and not dialogue.ouvert and principal.get_node_or_null("Cinematique") == null
	visible = dehors
	bandeau.visible = not dialogue.ouvert and not journal.visible
	# Personnage le plus proche, à portée de voix.
	proche = ""
	var mieux := PORTEE
	if libre:
		for id in pnj:
			var d := (pnj[id] as Node3D).global_position.distance_to(joueur.global_position)
			if d < mieux:
				mieux = d
				proche = id
	var tactile := OS.has_feature("mobile") or DisplayServer.is_touchscreen_available()
	invite.visible = proche != "" and not journal.visible and not tactile
	bouton_parler.visible = proche != "" and not journal.visible and tactile
	if proche != "":
		var nom := String(((donnees.get("pnj", {}) as Dictionary).get(proche, {}) as Dictionary).get("nom", proche))
		invite.text = "E : parler à %s" % nom
		bouton_parler.text = "Parler à %s" % nom
	# Pixel sautille sur place.
	if pnj.has("pixel") and (pnj["pixel"] as Node3D).has_meta("modele"):
		((pnj["pixel"] as Node3D).get_meta("modele") as Node3D).position.y = absf(sin(_temps * 5.0)) * 0.04 if fmod(_temps, 3.0) < 1.2 else 0.0
	# Repères atteints à pied.
	var actives := cibles()
	if libre and not joueur.get("camera_libre"):
		var id_q := quete_active()
		for cle in actives:
			if pnj.has(cle):
				continue
			if (lieux[cle] as Vector3).distance_to(joueur.global_position) < RAYON_REPERE and joueur.is_on_floor():
				var fiche: Dictionary = (donnees.get("reperes", {}) as Dictionary).get(cle, {})
				var o := objectif_courant(id_q)
				if accomplir(id_q, String(o["id"]), cle):
					annoncer(String(fiche.get("texte", "")), 6.0)
				break
	# Colonnes dorées et losanges à l'écran.
	for id in balises:
		(balises[id] as MeshInstance3D).visible = id in actives
	for id in losanges:
		(losanges[id] as Label).visible = false
	var camera := get_viewport().get_camera_3d()
	if camera == null or not dehors or journal.visible or dialogue.ouvert:
		return
	var ecran := get_viewport().get_visible_rect().size
	for cle in actives:
		# Une colonne dorée marque un lieu ; un personnage n'a que le losange au-dessus de lui.
		if not pnj.has(cle):
			_balise(cle).visible = true
		var p: Vector3 = (lieux[cle] as Vector3) + Vector3(0, 2.4, 0)
		if pnj.has(cle):
			p.y = float((((donnees.get("pnj", {}) as Dictionary).get(cle, {})) as Dictionary).get("hauteur", 1.6)) + 0.9
		var l := _losange(cle)
		var distance := (lieux[cle] as Vector3).distance_to(joueur.global_position)
		var pos := camera.unproject_position(p)
		if camera.is_position_behind(p):
			pos = Vector2(ecran.x - pos.x, ecran.y * 0.9)
		pos = pos.clamp(Vector2(40, 110), ecran - Vector2(120, 150))
		l.position = pos - Vector2(40, 20)
		l.text = "◆ %d m" % int(distance)
		l.visible = distance > (PORTEE if pnj.has(cle) else RAYON_REPERE)
	if _temps - _derniere_sauvegarde > 20.0:
		sauvegarder()


func _losange(id: String) -> Label:
	if losanges.has(id):
		return losanges[id]
	var l := _etiquette(22)
	l.add_theme_color_override("font_color", Color(1.0, 0.84, 0.35))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(l)
	losanges[id] = l
	return l


func _unhandled_input(event: InputEvent) -> void:
	if not pret or dialogue.ouvert:
		return
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F1:
		# L'aide de la visite libre (touches, lieux 1 à 9) est repliée pendant l'histoire.
		aide_voulue = not aide_voulue
		_alleger(journal.visible)
	elif event.is_action_pressed(&"journal"):
		basculer_journal()
	elif journal.visible and event is InputEventKey and event.pressed and event.physical_keycode == KEY_ESCAPE:
		basculer_journal()
	elif event.is_action_pressed(&"interagir") and proche != "" and not journal.visible:
		get_viewport().set_input_as_handled()
		parler()


# --- Interface --------------------------------------------------------------------

func _etiquette(taille: int) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_outline_color", Color(0.15, 0.1, 0.25))
	l.add_theme_constant_override("outline_size", 6)
	return l


func _interface() -> void:
	couche = CanvasLayer.new()
	couche.layer = 20
	add_child(couche)
	var tactile := OS.has_feature("mobile") or DisplayServer.is_touchscreen_available()
	panneau_objectif = _etiquette(19)
	panneau_objectif.anchor_left = 1.0
	panneau_objectif.anchor_right = 1.0
	panneau_objectif.offset_left = -470
	panneau_objectif.offset_right = -16
	panneau_objectif.offset_top = 12
	panneau_objectif.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	panneau_objectif.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panneau_objectif.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(panneau_objectif)
	invite = _etiquette(24)
	invite.anchor_left = 0.0
	invite.anchor_right = 1.0
	invite.anchor_top = 0.74
	invite.anchor_bottom = 0.8
	invite.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	invite.visible = false
	invite.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(invite)
	bandeau = _etiquette(24)
	bandeau.anchor_left = 0.1
	bandeau.anchor_right = 0.9
	bandeau.anchor_top = 0.82
	bandeau.anchor_bottom = 0.95
	bandeau.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	bandeau.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	bandeau.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	bandeau.modulate.a = 0.0
	bandeau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(bandeau)
	bouton_parler = Button.new()
	bouton_parler.anchor_left = 0.5
	bouton_parler.anchor_right = 0.5
	bouton_parler.anchor_top = 0.72
	bouton_parler.anchor_bottom = 0.72
	bouton_parler.offset_left = -190
	bouton_parler.offset_right = 190
	bouton_parler.offset_bottom = 84
	bouton_parler.add_theme_font_size_override("font_size", 30)
	bouton_parler.visible = false
	bouton_parler.focus_mode = Control.FOCUS_NONE
	bouton_parler.pressed.connect(func() -> void: parler())
	couche.add_child(bouton_parler)
	if tactile:
		var bj := Button.new()
		bj.text = "Journal"
		bj.anchor_left = 1.0
		bj.anchor_right = 1.0
		bj.offset_left = -200
		bj.offset_right = -16
		bj.offset_top = 96
		bj.offset_bottom = 170
		bj.add_theme_font_size_override("font_size", 28)
		bj.focus_mode = Control.FOCUS_NONE
		bj.pressed.connect(basculer_journal)
		couche.add_child(bj)
	# Le journal des quêtes.
	journal = PanelContainer.new()
	journal.anchor_left = 0.2
	journal.anchor_right = 0.8
	journal.anchor_top = 0.12
	journal.anchor_bottom = 0.88
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.97, 0.93, 0.82, 0.97)
	style.border_color = Color(0.40, 0.26, 0.16)
	style.set_border_width_all(5)
	style.set_corner_radius_all(10)
	style.set_content_margin_all(28)
	journal.add_theme_stylebox_override("panel", style)
	journal.visible = false
	couche.add_child(journal)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 12)
	journal.add_child(colonne)
	texte_journal = Label.new()
	texte_journal.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	texte_journal.add_theme_font_size_override("font_size", 22)
	texte_journal.add_theme_color_override("font_color", Color(0.20, 0.13, 0.10))
	texte_journal.size_flags_vertical = Control.SIZE_EXPAND_FILL
	colonne.add_child(texte_journal)
	var bas := HBoxContainer.new()
	bas.alignment = BoxContainer.ALIGNMENT_END
	bas.add_theme_constant_override("separation", 14)
	colonne.add_child(bas)
	bouton_nouvelle = Button.new()
	bouton_nouvelle.text = "Recommencer l'histoire"
	bouton_nouvelle.add_theme_font_size_override("font_size", 20)
	bouton_nouvelle.focus_mode = Control.FOCUS_NONE
	bouton_nouvelle.pressed.connect(_recommencer)
	bas.add_child(bouton_nouvelle)
	var fermer := Button.new()
	fermer.text = "Fermer"
	fermer.add_theme_font_size_override("font_size", 20)
	fermer.focus_mode = Control.FOCUS_NONE
	fermer.pressed.connect(basculer_journal)
	bas.add_child(fermer)


func _rafraichir() -> void:
	var id := quete_active()
	var o := objectif_courant(id)
	if id == "" or o.is_empty():
		panneau_objectif.text = "" if id == "" else "%s\nÀ suivre dans une prochaine version" % String(_quete(id).get("titre", ""))
	else:
		var ligne := String(o.get("texte", ""))
		if int(o.get("compte", 1)) > 1:
			ligne += " (%d/%d)" % [_compte(id, o), int(o["compte"])]
		panneau_objectif.text = "%s\n▸ %s" % [String(_quete(id).get("titre", "")), ligne]
	if not (OS.has_feature("mobile") or DisplayServer.is_touchscreen_available()):
		panneau_objectif.text += "\nJ : journal   F1 : aide"
	texte_journal.text = _texte_journal()


func _texte_journal() -> String:
	var t := "« Les Emmerdes Royales »\nJournal de René, roi sans papiers\n" if objets.has("journal") else "Journal\n"
	for id in (donnees.get("quetes", {}) as Dictionary):
		if not quetes.has(id):
			continue
		var q := _quete(id)
		var finie := String(quetes[id]) == "finie"
		t += "\n%s  %s\n" % ["✔" if finie else "▸", String(q.get("titre", id))]
		t += "%s\n" % String(q.get("resume", ""))
		var courant := objectif_courant(id)
		for o in q.get("objectifs", []):
			var fait := faits.has("%s.%s" % [id, o["id"]])
			if not fait and courant.get("id", "") != o["id"]:
				continue
			var ligne := String(o.get("texte", ""))
			if int(o.get("compte", 1)) > 1:
				ligne += " (%d/%d)" % [mini(_compte(id, o), int(o["compte"])), int(o["compte"])]
			t += "    %s %s\n" % ["☑" if fait else "☐", ligne]
		if q.get("a_suivre", false) and courant.is_empty():
			t += "    À suivre dans une prochaine version.\n"
	if objets.has("depliant"):
		t += "\nObjets : un dépliant touristique à votre effigie."
	return t


func basculer_journal() -> void:
	if not pret or dialogue.ouvert:
		return
	journal.visible = not journal.visible
	bouton_nouvelle.text = "Recommencer l'histoire"
	joueur.set("bloque", journal.visible)
	_alleger(journal.visible)
	if not OS.has_feature("mobile"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if journal.visible else Input.MOUSE_MODE_CAPTURED
	_rafraichir()


## Deux appuis pour éviter d'effacer la partie par erreur.
func _recommencer() -> void:
	if bouton_nouvelle.text != "Confirmer : tout effacer ?":
		bouton_nouvelle.text = "Confirmer : tout effacer ?"
		return
	effacer_sauvegarde()
	pret = false
	Cinematique.desactive = false
	get_tree().reload_current_scene()


## Phrase qui s'affiche quelques secondes en bas de l'écran.
func annoncer(phrase: String, duree := 4.0) -> void:
	if phrase == "":
		return
	bandeau.text = phrase
	var tw := create_tween()
	tw.tween_property(bandeau, "modulate:a", 1.0, 0.25)
	tw.tween_interval(duree)
	tw.tween_property(bandeau, "modulate:a", 0.0, 0.6)


# --- Sauvegarde ---------------------------------------------------------------------

func sauvegarder() -> void:
	if not pret:
		return
	_derniere_sauvegarde = _temps
	var etat := {"schema": SCHEMA, "quetes": quetes, "faits": faits, "drapeaux": drapeaux, "objets": objets}
	# La position n'est gardée que dehors, les pieds au sol : on ne reprend jamais dans un mur.
	var ancien := _lire_sauvegarde()
	if String(interieurs.get("dedans")) == "" and joueur.is_on_floor() and joueur.global_position.y < 60.0:
		var p := joueur.global_position
		etat["position"] = [snappedf(p.x, 0.01), snappedf(p.y + 0.1, 0.01), snappedf(p.z, 0.01)]
		etat["lacet"] = float(joueur.get("lacet"))
	elif ancien.has("position"):
		etat["position"] = ancien["position"]
		etat["lacet"] = ancien.get("lacet", 0.0)
	# Écriture dans un fichier provisoire, puis échange : une coupure ne casse pas la partie.
	var f := FileAccess.open(fichier + ".tmp", FileAccess.WRITE)
	if f == null:
		return
	f.store_string(JSON.stringify(etat, "\t"))
	f.close()
	var dossier := DirAccess.open("user://")
	if dossier == null:
		return
	var nom := fichier.get_file()
	if dossier.file_exists(nom):
		dossier.rename(nom, nom + ".bak")
	dossier.rename(nom + ".tmp", nom)
