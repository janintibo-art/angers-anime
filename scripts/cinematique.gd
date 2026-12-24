extends Node3D
## Cinématique d'ouverture, d'après le prologue du scénario « René, ça déraille ! » (Q00).
## Au château d'Angers, en 1456, le bouffon Gaspard présente au roi René un guignolet
## maudit, dont l'étiquette porte un dessin de belladone. Le roi boit, les fils des tapisseries
## s'échappent des murs et l'enveloppent. En 2026, près de sa propre statue, une porte se tisse
## dans l'air et le roi en sort, encore retenu par quelques fils. Le joueur prend alors la main.
## Rien n'est préparé ni dosé à l'écran : le voyage vient d'une malédiction imaginaire.
##
## Entrée, Espace, Échap, un clic ou un appui sur l'écran : passer la cinématique.
## `-- --sans-intro` : ne pas la jouer. `-- --sans-trouble` : pas d'effet de vertige, comme avec
## l'option « Effets de l'image » coupée (réglages, confort).
## `-- --captures-intro` : enregistre une image de chaque plan dans user://captures puis
## quitte (pour les vérifications).

const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const Perso := preload("res://scripts/personnage.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Relief := preload("res://scripts/relief.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Fils := preload("res://scripts/fils.gd")
const Effets := preload("res://scripts/effets.gd")

## La dernière seconde.
const FIN := 39.8
## La porte est à tant de mètres derrière la place du roi ; lui attend encore un peu plus loin.
const PORTE := 2.4
const CACHE := 0.75
## D'où la caméra le regarde sortir : presque de face.
const DE_FACE := PI * 0.88
## Les fils qui le retiennent : [d'où, sur l'arc de la porte, à quel os, la teinte].
const AMARRES := [[Vector3(-0.92, 1.35, 0), "mixamorig_LeftArm", Fils.OR], [Vector3(0.95, 0.9, 0), "mixamorig_RightForeArm", Fils.ROUGE], [Vector3(0.80, 2.0, 0), "mixamorig_RightShoulder", Fils.OR_PALE],
	[Vector3(-0.70, 2.15, 0), "mixamorig_Neck", Fils.CYAN], [Vector3(-0.95, 0.75, 0), "mixamorig_LeftForeArm", Fils.OR]]

## Mis à vrai par les tests automatiques, et après la première lecture (F2 recharge la scène).
static var desactive := false

var principal: Node3D
var joueur: CharacterBody3D
var interieurs: Node3D
var camera: Camera3D
var acteur: Node3D
var bouffon: Node3D
var avec_trouble := true
var anim: AnimationPlayer
var decor: Node3D
var table: MeshInstance3D
var coupe: Node3D
var portail: Fils.Portail
var amarres: Fils.Amarres
var main: BoneAttachment3D
var couche: CanvasLayer
var rideau: ColorRect
var carte: Label
var sous_titre: Label
var trouble: ShaderMaterial
var origine := Vector3.ZERO
var statue := Vector3.ZERO
var note: Label
var depart := Vector3.ZERO
var regard := Vector3.ZERO
var temps := 0.0
var fini := false
var dans_la_piece := false
var captures := false
var numero := 0
var _parti := false
var _pied := 0.0


static func voulue() -> bool:
	return not desactive and not OS.get_cmdline_user_args().has("--sans-intro") and Perso.existe("roi_rene")


func lancer(p_principal: Node3D, p_joueur: CharacterBody3D, p_interieurs: Node3D) -> void:
	principal = p_principal
	joueur = p_joueur
	interieurs = p_interieurs
	captures = OS.get_cmdline_user_args().has("--captures-intro")
	avec_trouble = Qualite.option("effets") and not OS.get_cmdline_user_args().has("--sans-trouble")
	depart = joueur.global_position
	joueur.process_mode = Node.PROCESS_MODE_DISABLED
	joueur.visible = false
	principal.montrer_interface(false)
	_ecran()
	camera = Camera3D.new()
	camera.near = 0.1
	camera.far = 2500.0
	add_child(camera)
	camera.current = true
	acteur = Perso.creer("roi_rene")
	add_child(acteur)
	anim = acteur.get_meta("anim", null)
	_jouer()


# --- Écran : bandes noires, sous-titres, cartons et trouble de la vue ----------

func _ecran() -> void:
	couche = CanvasLayer.new()
	couche.layer = 40
	add_child(couche)
	var flou := ColorRect.new()
	flou.set_anchors_preset(Control.PRESET_FULL_RECT)
	flou.mouse_filter = Control.MOUSE_FILTER_IGNORE
	trouble = ShaderMaterial.new()
	trouble.shader = preload("res://shaders/vertige.gdshader")
	trouble.set_shader_parameter("force", 0.0)
	flou.material = trouble
	couche.add_child(flou)
	for haut in [true, false]:
		var bande := ColorRect.new()
		bande.color = Color(0.03, 0.02, 0.05)
		bande.anchor_right = 1.0
		bande.anchor_top = 0.0 if haut else 0.9
		bande.anchor_bottom = 0.1 if haut else 1.0
		bande.mouse_filter = Control.MOUSE_FILTER_IGNORE
		couche.add_child(bande)
	sous_titre = _texte(28)
	sous_titre.anchor_top = 0.9
	sous_titre.anchor_bottom = 1.0
	sous_titre.anchor_right = 1.0
	couche.add_child(sous_titre)
	var passer := _texte(20 if Tactile.actif() else 15)
	passer.text = "Toucher l'écran pour passer" if Tactile.actif() else Casque.dire("Entrée : passer")
	passer.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	passer.anchor_right = 1.0
	passer.anchor_bottom = 0.1
	passer.offset_right = -18
	passer.modulate.a = 0.6
	couche.add_child(passer)
	rideau = ColorRect.new()
	rideau.color = Color(0.03, 0.02, 0.05, 1.0)
	rideau.add_to_group("rideaux")
	rideau.set_anchors_preset(Control.PRESET_FULL_RECT)
	rideau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(rideau)
	carte = _texte(50)
	Apparence.en_titre(carte, 50, Color("ecd9a4"))
	carte.set_anchors_preset(Control.PRESET_FULL_RECT)
	couche.add_child(carte)
	note = _texte(19)
	note.anchor_top = 0.88
	note.anchor_bottom = 1.0
	note.anchor_right = 1.0
	note.modulate.a = 0.75
	couche.add_child(note)


func _texte(taille: int) -> Label:
	var l := Label.new()
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	Apparence.sur_l_image(l, taille)
	return l


# --- Accessoires : guéridon, bouteille de guignolet, cerises, belladone, coupe --

func _accessoires() -> void:
	decor = Node3D.new()
	add_child(decor)
	decor.position = origine
	# Le guéridon de Gaspard : le guignolet, son étiquette à la belladone (un dessin, rien de plus) et les cerises.
	table = interieurs.objet("gueridon")
	table.position = Vector3(18.35, 0.0, 5.35)
	decor.add_child(table)
	# Le feu de la cheminée, dans le dos du roi.
	var feu := Sons.attacher("feu", decor, 3.0)
	if feu:
		feu.position = Vector3(17.5, 0.5, 8.4)
		feu.volume_db = -4.0
		feu.play()
	# La coupe d'étain et d'or, tenue dans la main droite du roi.
	var squelettes := acteur.find_children("*", "Skeleton3D", true, false)
	if squelettes.is_empty():
		return
	var sk := squelettes[0] as Skeleton3D
	var os_main := sk.find_bone("mixamorig_RightHand")
	if os_main < 0:
		return
	var attache := BoneAttachment3D.new()
	sk.add_child(attache)
	attache.bone_idx = os_main
	coupe = Node3D.new()
	coupe.add_child(interieurs.objet("coupe"))
	attache.add_child(coupe)
	main = attache
	coupe.top_level = true


## La coupe suit la main mais reste droite ; elle se penche vers la bouche quand la main monte.
func _tenir_coupe() -> void:
	var m := main.global_transform
	var monte := smoothstep(1.15, 1.48, m.origin.y - acteur.global_position.y)
	var recul := 0.03 * (1.0 - monte) + 0.07 * monte
	var vers_visage := acteur.global_basis.z
	var axe := Vector3.UP.cross(vers_visage).normalized()
	var base := Basis(axe, monte * 1.25)
	coupe.global_transform = Transform3D(base, m.origin + m.basis.y.normalized() * 0.08 - base.y * 0.06 - vers_visage * recul - Vector3(0, 0.02 * monte, 0))


## Les fils quittent les tentures du mur du fond, de part et d'autre du roi, et s'enroulent autour de lui.
func _enrouler() -> void:
	var sources := PackedVector3Array()
	var alea := RandomNumberGenerator.new()
	alea.seed = 2026
	for k in 26:
		var x := alea.randf_range(11.2, 14.7) if k % 2 == 0 else alea.randf_range(25.0, 26.9)
		sources.append(Vector3(x, alea.randf_range(1.6, 3.8), 8.94))
	var cocon := Fils.cocon(sources, Vector3(17.5, 0.0, 5.6))
	decor.add_child(cocon)
	Fils.mener(cocon, "tisse" if avec_trouble else "force", 3.4)
	Sons.jouer("froisse", -7.0)
	Sons.jouer("tissage", -8.0)


## Gaspard fait un geste, avec la mine qui va.
func _bouffonner(geste: String, mine: String) -> void:
	if bouffon:
		Perso.jouer(bouffon, geste)
		Perso.expression(bouffon, mine)


# --- Déroulement ----------------------------------------------------------------

## Les secondes sont celles de la musique (outils/musique/airs.py, REPERES) : elle est écrite sur ces images.
func _jouer() -> void:
	carte.text = "René, ça déraille !\n\nAngers, 1456\nChâteau du roi René"
	note.text = "Fiction comique. La vraie belladone est une plante toxique : il ne faut jamais en consommer."
	# L'écran d'attente porte le même titre : on le laisse finir de s'effacer avant d'écrire celui-ci.
	for t: Label in [carte, note]:
		t.modulate.a = 0.0
		create_tween().tween_property(t, "modulate:a", 1.0, 0.7).set_delay(0.6)
	if not await _a(0.4):
		return
	# Cherché après les premières images, quand les murs de la ville existent pour la physique.
	depart = _pres_de_la_statue()
	# Le Logis royal sert de décor ; sans lui, on passe directement au réveil.
	if interieurs.portes.has("logis"):
		interieurs.entrer_direct("logis")
		dans_la_piece = true
		origine = (interieurs.pieces["logis"] as Node3D).position
		_accessoires()
		_soir(true)
		acteur.position = origine + Vector3(17.5, 0.0, 5.6)
		acteur.rotation.y = -0.35
		_jouer_anim("repos")
		# Gaspard le bouffon, à côté du guéridon, tourné vers le roi.
		bouffon = Perso.creer("gaspard")
		if bouffon:
			add_child(bouffon)
			Perso.nommer(bouffon, "Gaspard")
			bouffon.position = origine + Vector3(19.15, 0.0, 5.0)
			bouffon.rotation.y = 1.25
			var visage_du_roi := Node3D.new()
			decor.add_child(visage_du_roi)
			visage_du_roi.position = Vector3(17.5, 1.62, 5.6)
			Perso.regarder(bouffon, visage_du_roi)
			Perso.expression(bouffon, "malice", 0.0)
		_plan(Vector3(11.0, 2.6, 1.1), Vector3(17.6, 1.3, 5.6), 50.0)
		if not await _a(3.6):
			return
		carte.text = ""
		note.text = ""
		_fondu(0.0, 1.0)
		_glisser(Vector3(13.4, 2.0, 1.5), 5.0)
		_dire("Gaspard : « Majesté, j'ai inventé un breuvage qui fait oublier les soucis. »")
		_bouffonner("reverence", "malice")
		if not await _a(4.0):
			return
		Sons.jouer("grelots", -9.0)
		if not await _a(5.0):
			return
		Sons.jouer("grelots", -13.0)
		if not await _a(8.6):
			return
		await _image()
		_plan(Vector3(18.1, 1.2, 4.55), Vector3(18.45, 1.06, 5.38), 30.0)
		_glisser(Vector3(18.25, 1.17, 4.6), 4.0)
		_dire("Du guignolet. Sur l'étiquette, le dessin d'une belladone…")
		Effets.aura(table, 2.6)
		if not await _a(12.5):
			return
		Sons.jouer("verse", -8.0)      # on sert le roi, hors de l'image
		if not await _a(13.1):
			return
		await _image()
		_plan(Vector3(16.6, 1.55, 3.2), Vector3(17.5, 1.42, 5.6), 38.0)
		_dire("René : « Avec toi, ce seraient plutôt mes soucis qui devraient boire. »")
		_bouffonner("tendre", "malice")
		# Il finit sa phrase, il boit, et tout se tait pour écouter.
		if not await _a(16.75):
			return
		_jouer_anim("boire")
		if coupe:
			Effets.aura(coupe, 0.0, 0.006)
		if not await _a(17.6):
			return
		Sons.jouer("boire", -4.0)
		await _image()
		if not await _a(19.6):
			return
		_dire("René : « Gaspard… les murs se plissent comme du papier… »")
		_jouer_anim("vertige")
		_enrouler()
		_bouffonner("surpris", "surprise")
		_glisser(Vector3(16.9, 1.6, 3.8), 4.0)
		if avec_trouble:
			create_tween().tween_method(_troubler, 0.0, 1.0, 3.6)
		if not await _a(22.2):
			return
		await _image()
		if not await _a(23.6):
			return
		_jouer_anim("chute")
		_fondu(1.0, 1.2)
		Sons.jouer("siecles", -3.0)
		if not await _a(25.0):
			return
	else:
		temps = 25.0
	_dire("")
	_troubler(0.0)
	carte.text = "Six siècles plus tard…\n\nAngers, 2026"
	_revenir_en_ville()
	if not await _a(27.6):
		return
	carte.text = ""
	_fondu(0.0, 0.8)
	_de_face(0.0)
	create_tween().tween_method(_de_face, 0.0, 1.0, 4.2).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	portail.visible = true
	portail.ouvrir(2.5)
	if not await _a(29.4):
		return
	await _image()
	Sons.jouer_ici("ville/rafale", portail.global_position + Vector3(0, 1.5, 0), -4.0, 9.0)
	if not await _a(29.65):
		return
	_passer_la_porte()
	if not await _a(30.5):
		return
	await _image()
	for quand: float in [30.7, 30.95, 31.15, 31.4]:
		if not await _a(quand):
			return
		amarres.lacher()
	await _image()
	if not await _a(31.7):
		return
	_dire("René : « Par saint Maurice… ceci n'est pas mon Angers. »")
	if not await _a(32.2):
		return
	amarres.lacher()       # le dernier fil le tenait par la manche
	portail.fermer(2.0)
	create_tween().tween_method(_tourner_autour, 0.0, 1.0, 6.8).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	if not await _a(34.2):
		return
	await _image()
	# La ville d'aujourd'hui est bien de cet avis.
	Sons.jouer_ici("ville/klaxon_loin", depart + acteur.global_basis.x * 34.0, -2.0, 24.0)
	if not await _a(34.7):
		return
	_dire("Il est le seul homme réel dans une ville dessinée. Et sa statue le regarde.")
	if not await _a(36.6):
		return
	await _image()
	if not await _a(FIN):
		return
	await _image()
	terminer()


func _pres_de_la_statue() -> Vector3:
	var trouve := pres_de_la_statue(joueur, principal.get("statues") as Array)
	if trouve.is_empty():
		return joueur.global_position
	statue = trouve[1]
	return trouve[0]


## Point libre à quelques mètres de la statue du roi René (le groupe de statuettes le plus
## serré des données, au pied du château). Renvoie [point, centre de la statue], ou un
## tableau vide si la statue n'est pas dans les données. L'histoire s'en sert aussi.
static func pres_de_la_statue(p_joueur: CharacterBody3D, statues: Array) -> Array:
	var meilleure := Vector3.ZERO
	var voisins_max := 3
	for a in statues:
		var voisins := 0
		for b in statues:
			if Vector2(float(a[0]) - float(b[0]), float(a[1]) - float(b[1])).length() < 4.0:
				voisins += 1
		if voisins > voisins_max:
			voisins_max = voisins
			meilleure = Relief.au_sol(Vector3(float(a[0]), 0, float(a[1])))
	if meilleure == Vector3.ZERO:
		return []
	for rayon in [7.0, 9.0, 12.0, 16.0]:
		for k in 16:
			var angle := TAU * k / 16.0
			var p := Relief.au_sol(meilleure + Vector3(cos(angle), 0, sin(angle)) * float(rayon))
			if p_joueur.call("_place_libre", p):
				return [p + Vector3(0, 0.2, 0), meilleure]
	return []


## Soir d'hiver au château : la nuit aux fenêtres, la cheminée et les bougies éclairent la scène.
func _soir(oui: bool) -> void:
	if oui:
		interieurs.regler_heure("logis", Vector3(0.02, 0.03, 0.07), Vector3(1.05, 0.95, 0.85))
	else:
		interieurs.regler_heure("logis")


## Le roi se retrouve au point de départ du joueur, dans la ville d'aujourd'hui.
func _revenir_en_ville() -> void:
	if dans_la_piece:
		_soir(false)
		interieurs.sortir_direct(false)
		dans_la_piece = false
	if coupe:
		coupe.visible = false
	if decor:
		decor.visible = false
	if bouffon:
		bouffon.visible = false
	joueur.global_position = depart
	# Le roi fait face à sa statue ; la caméra du joueur sera dans son dos.
	if statue != Vector3.ZERO:
		joueur.set("lacet", atan2(depart.x - statue.x, depart.z - statue.z))
		(joueur.get("corps_visuel") as Node3D).rotation.y = float(joueur.get("lacet"))
	acteur.rotation.y = float(joueur.get("lacet"))
	# La porte sera dans son dos ; il attend derrière sa toile, où personne ne le voit.
	portail = Fils.Portail.new()
	portail.visible = false
	add_child(portail)
	portail.global_position = Relief.au_sol(depart + acteur.global_basis.z * PORTE)
	portail.rotation.y = acteur.rotation.y
	acteur.visible = false
	_avancer(0.0)
	_de_face(0.0)


## La caméra attend devant la porte qui se tisse, et s'approche de celui qui en sort.
func _de_face(k: float) -> void:
	var centre := Relief.au_sol(depart) + Vector3(0, 1.5, 0)
	camera.global_position = centre + Basis(Vector3.UP, float(joueur.get("lacet")) + DE_FACE) * Vector3(0, lerpf(0.3, 0.1, k), lerpf(3.2, 2.9, k))
	regard = centre + acteur.global_basis.z * PORTE * (1.0 - k) * 0.6 - Vector3(0, 0.12 * (1.0 - k), 0)
	camera.fov = 50.0


## Il sort de la toile en marchant, d'un bon pas de roi. Des fils voudraient le garder.
func _passer_la_porte() -> void:
	acteur.visible = true
	_jouer_anim("marche")
	var duree := (PORTE + CACHE) / Perso.PAS_DU_ROI.x
	var marche := create_tween()
	marche.tween_method(_avancer, 0.0, 1.0, duree)
	marche.tween_callback(_jouer_anim.bind("regarder"))
	amarres = Fils.Amarres.new()
	add_child(amarres)
	var squelettes := acteur.find_children("*", "Skeleton3D", true, false)
	if avec_trouble and not squelettes.is_empty():
		for f: Array in AMARRES:
			amarres.nouer(portail.global_transform * (f[0] as Vector3), squelettes[0], f[1], f[2])


func _avancer(k: float) -> void:
	acteur.global_position = Relief.au_sol(depart + acteur.global_basis.z * (PORTE + CACHE) * (1.0 - k))


## La caméra part de face et vient se placer derrière le roi, là où sera celle du joueur.
func _tourner_autour(k: float) -> void:
	var angle: float = float(joueur.get("lacet")) + lerpf(DE_FACE, 0.0, k)
	var distance := lerpf(2.9, 4.3, k)
	var centre := acteur.global_position + Vector3(0, 1.5, 0)
	camera.global_position = centre + Basis(Vector3.UP, angle) * Vector3(0, lerpf(0.1, 1.0, k), distance)
	regard = centre + Vector3(0, lerpf(0.0, 0.1, k), 0)
	camera.fov = lerpf(50.0, 70.0, k)


func terminer() -> void:
	if fini:
		return
	fini = true
	desactive = true
	var passe := temps < FIN - 0.5
	if passe:
		Sons.taire()
	Sons.apres_le_prologue(passe)
	if dans_la_piece:
		_soir(false)
		interieurs.sortir_direct(false)
	# Prologue passé dès la première image : on n'avait pas encore cherché où le roi se réveille.
	if statue == Vector3.ZERO:
		depart = _pres_de_la_statue()
	if statue != Vector3.ZERO:
		joueur.set("lacet", atan2(depart.x - statue.x, depart.z - statue.z))
		(joueur.get("corps_visuel") as Node3D).rotation.y = float(joueur.get("lacet"))
	joueur.global_position = depart
	joueur.velocity = Vector3.ZERO
	joueur.visible = true
	joueur.process_mode = Node.PROCESS_MODE_INHERIT
	(joueur.get("camera") as Camera3D).current = true
	principal.montrer_interface(true)
	if captures:
		get_tree().quit()
	queue_free()


func _input(event: InputEvent) -> void:
	if fini:
		return
	var passer := false
	if event is InputEventKey and event.pressed and not event.echo:
		passer = event.physical_keycode in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_ESCAPE]
	elif event is InputEventMouseButton or event is InputEventScreenTouch or event is InputEventJoypadButton:
		passer = event.pressed
	if passer:
		get_viewport().set_input_as_handled()
		terminer()


func _process(delta: float) -> void:
	if fini or camera == null:
		return
	# La première image compte encore tout le chargement du règne ; la musique, elle, part maintenant.
	temps += delta if _parti else 0.0
	_parti = true
	if coupe and coupe.visible and main:
		_tenir_coupe()
	if acteur.visible and anim and anim.current_animation == "marche":
		var u := fposmod(anim.current_animation_position / anim.current_animation_length - Perso.POSE_DU_PIED, 0.5)
		if u < _pied:
			Sons.jouer_ici("pas_pierre", acteur.global_position, 4.0, 6.0)
		_pied = u
	if camera.global_position.distance_to(regard) > 0.05:
		camera.look_at(regard)


# --- Petits outils --------------------------------------------------------------

## Attend cette seconde-là du prologue, et renvoie faux si on l'a passé entre-temps. Tout se compte depuis le début : des
## attentes mises bout à bout prendraient peu à peu du retard sur la musique.
func _a(seconde: float) -> bool:
	while temps < seconde and not fini and is_inside_tree():
		await get_tree().process_frame
	return not fini and is_inside_tree()


func _plan(position_camera: Vector3, cible: Vector3, champ: float) -> void:
	camera.global_position = origine + position_camera
	regard = origine + cible
	camera.fov = champ


func _glisser(vers: Vector3, duree: float) -> void:
	create_tween().tween_property(camera, "global_position", origine + vers, duree).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)


func _fondu(cible: float, duree: float) -> void:
	create_tween().tween_property(rideau, "color:a", cible, duree)


func _dire(phrase: String) -> void:
	sous_titre.text = phrase
	# « Nom : « réplique » » : la voix du personnage ; sinon la voix off du narrateur.
	var morceaux := phrase.split(" : ", true, 1)
	if morceaux.size() == 2 and morceaux[1].begins_with("«"):
		Sons.dire(morceaux[0], morceaux[1].trim_prefix("« ").trim_suffix(" »"))
	else:
		Sons.dire("Narrateur", phrase, false)


func _troubler(force: float) -> void:
	trouble.set_shader_parameter("force", force)


func _jouer_anim(nom: String) -> void:
	if anim and anim.has_animation(nom):
		anim.speed_scale = 1.0
		anim.play(nom, 0.25)


func _image() -> void:
	if not captures:
		return
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute("user://captures")
	get_viewport().get_texture().get_image().save_png("user://captures/intro_%d.png" % numero)
	numero += 1
