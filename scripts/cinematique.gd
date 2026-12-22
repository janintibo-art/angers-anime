extends Node3D
## Cinématique d'ouverture, d'après le prologue du scénario « René, ça déraille ! » (Q00).
## Au château d'Angers, en 1456, le bouffon Gaspard présente au roi René un guignolet
## maudit, dont l'étiquette porte un dessin de belladone. Le roi boit, les murs se plissent,
## et il se réveille en 2026 près de sa propre statue. Le joueur prend alors la main.
## Rien n'est préparé ni dosé à l'écran : le voyage vient d'une malédiction imaginaire.
##
## Entrée, Espace, Échap, un clic ou un appui sur l'écran : passer la cinématique.
## `-- --sans-intro` : ne pas la jouer. `-- --sans-trouble` : pas d'effet de vertige.
## `-- --captures-intro` : enregistre une image de chaque plan dans user://captures puis
## quitte (pour les vérifications).

const Sons := preload("res://scripts/sons.gd")
const Perso := preload("res://scripts/personnage.gd")
const Tas := preload("res://scripts/maillage.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Relief := preload("res://scripts/relief.gd")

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
var coupe: Node3D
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


static func voulue() -> bool:
	return not desactive and not OS.get_cmdline_user_args().has("--sans-intro") and Perso.existe("roi_rene")


func lancer(p_principal: Node3D, p_joueur: CharacterBody3D, p_interieurs: Node3D) -> void:
	principal = p_principal
	joueur = p_joueur
	interieurs = p_interieurs
	captures = OS.get_cmdline_user_args().has("--captures-intro")
	avec_trouble = not OS.get_cmdline_user_args().has("--sans-trouble")
	depart = joueur.global_position
	joueur.process_mode = Node.PROCESS_MODE_DISABLED
	joueur.visible = false
	_montrer_interface(false)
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


func _montrer_interface(oui: bool) -> void:
	# Les noms des lieux, écrits au-dessus de la ville, ne doivent pas flotter dans l'image.
	for n in (principal.get("ville") as Node3D).find_children("*", "Label3D", true, false):
		(n as Label3D).visible = oui
	for nom in ["aide", "tactile"]:
		var n: Variant = principal.get(nom)
		if n is CanvasLayer:
			(n as CanvasLayer).visible = oui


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
	sous_titre = _texte(26)
	sous_titre.anchor_top = 0.9
	sous_titre.anchor_bottom = 1.0
	sous_titre.anchor_right = 1.0
	couche.add_child(sous_titre)
	var passer := _texte(20 if Tactile.actif() else 15)
	passer.text = "Toucher l'écran pour passer" if Tactile.actif() else "Entrée : passer"
	passer.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	passer.anchor_right = 1.0
	passer.anchor_bottom = 0.1
	passer.offset_right = -18
	passer.modulate.a = 0.6
	couche.add_child(passer)
	rideau = ColorRect.new()
	rideau.color = Color(0.03, 0.02, 0.05, 1.0)
	rideau.set_anchors_preset(Control.PRESET_FULL_RECT)
	rideau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(rideau)
	carte = _texte(44)
	carte.set_anchors_preset(Control.PRESET_FULL_RECT)
	couche.add_child(carte)
	note = _texte(17)
	note.anchor_top = 0.88
	note.anchor_bottom = 1.0
	note.anchor_right = 1.0
	note.modulate.a = 0.75
	couche.add_child(note)


func _texte(taille: int) -> Label:
	var l := Label.new()
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_outline_color", Color(0.12, 0.08, 0.2))
	l.add_theme_constant_override("outline_size", 6)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


# --- Accessoires : guéridon, bouteille de guignolet, cerises, belladone, coupe --

func _accessoires() -> void:
	decor = Node3D.new()
	add_child(decor)
	decor.position = origine
	var t := Tas.new()
	var bois := Color(0.36, 0.24, 0.17)
	var g := Vector3(18.35, 0.0, 5.35)
	_cyl(t, g, 0.22, 0.05, bois, 10)
	_cyl(t, g, 0.05, 0.88, bois, 8)
	_cyl(t, g + Vector3(0, 0.88, 0), 0.36, 0.05, bois.lightened(0.1), 16)
	_cyl(t, g + Vector3(0, 0.93, 0), 0.31, 0.008, Color(0.80, 0.74, 0.60), 16)
	# Bouteille de guignolet : verre sombre, liqueur de cerise, étiquette et bouchon.
	var b := g + Vector3(0.10, 0.938, 0.08)
	var verre := Color(0.36, 0.03, 0.09)
	_cyl(t, b, 0.055, 0.20, verre, 12)
	t.boule(b + Vector3(0, 0.20, 0), Vector3(0.055, 0.045, 0.055), verre, 12, 4)
	_cyl(t, b + Vector3(0, 0.22, 0), 0.02, 0.11, verre, 8)
	_cyl(t, b + Vector3(0, 0.33, 0), 0.024, 0.03, Color(0.62, 0.46, 0.28), 8)
	_cyl(t, b + Vector3(0, 0.06, 0), 0.057, 0.10, Color(0.88, 0.82, 0.64), 12)
	_cyl(t, b + Vector3(0, 0.09, 0), 0.058, 0.035, Color(0.70, 0.10, 0.14), 12)
	# Cerises, par deux, avec leurs queues.
	for k in 4:
		var c := g + Vector3(-0.16 + 0.05 * (k % 2), 0.96, 0.12 + 0.06 * (k / 2))
		t.boule(c, Vector3.ONE * 0.022, Color(0.78, 0.06, 0.12), 8, 5)
		t.boite(c + Vector3(0.008, 0.04, 0), Vector3(0.005, 0.05, 0.005), Color(0.35, 0.45, 0.2))
	# Sur l'étiquette, tournée vers la salle : le dessin d'une belladone (fleur violette, baie noire).
	var e := b + Vector3(0.0, 0.11, -0.058)
	t.boite(e, Vector3(0.05, 0.075, 0.004), Color(0.93, 0.88, 0.72))
	t.boite(e + Vector3(0, -0.005, -0.003), Vector3(0.004, 0.05, 0.002), Color(0.22, 0.40, 0.20))
	t.boule(e + Vector3(-0.012, -0.012, -0.004), Vector3(0.011, 0.006, 0.003), Color(0.22, 0.42, 0.20), 6, 3)
	t.boule(e + Vector3(0.011, 0.022, -0.004), Vector3(0.008, 0.012, 0.004), Color(0.45, 0.18, 0.55), 6, 4)
	t.boule(e + Vector3(-0.010, 0.010, -0.004), Vector3(0.008, 0.008, 0.004), Color(0.05, 0.03, 0.09), 8, 5)
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(false)
	mi.material_override = interieurs.mat
	decor.add_child(mi)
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
	var tc := Tas.new()
	var or_ := Color(0.86, 0.66, 0.24)
	_cyl(tc, Vector3.ZERO, 0.042, 0.01, or_, 10)
	_cyl(tc, Vector3.ZERO, 0.012, 0.08, or_, 8)
	_cyl(tc, Vector3(0, 0.08, 0), 0.048, 0.09, or_.lightened(0.15), 12)
	_cyl(tc, Vector3(0, 0.08, 0), 0.041, 0.092, Color(0.45, 0.04, 0.10), 12)
	coupe = Node3D.new()
	var mc := MeshInstance3D.new()
	mc.mesh = tc.maillage(false)
	mc.material_override = interieurs.mat
	coupe.add_child(mc)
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


func _cyl(t: Tas, base: Vector3, rayon: float, hauteur: float, couleur: Color, segs: int) -> void:
	t.boule(base, Vector3(rayon, hauteur, rayon), couleur, segs, 1, true)


# --- Déroulement ----------------------------------------------------------------

func _jouer() -> void:
	carte.text = "René, ça déraille !\n\nAngers, 1456\nChâteau du roi René"
	note.text = "Fiction comique. La vraie belladone est une plante toxique : il ne faut jamais en consommer."
	if not await _attendre(0.4):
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
			bouffon.position = origine + Vector3(19.15, 0.0, 5.0)
			bouffon.rotation.y = 1.25
		_plan(Vector3(11.0, 2.6, 1.1), Vector3(17.6, 1.3, 5.6), 50.0)
		if not await _attendre(3.2):
			return
		carte.text = ""
		note.text = ""
		_fondu(0.0, 1.0)
		_glisser(Vector3(13.4, 2.0, 1.5), 5.0)
		_dire("Gaspard : « Majesté, j'ai inventé un breuvage qui fait oublier les soucis. »")
		if not await _attendre(5.0):
			return
		await _image()
		_plan(Vector3(18.1, 1.2, 4.55), Vector3(18.45, 1.06, 5.38), 30.0)
		_glisser(Vector3(18.25, 1.17, 4.6), 4.0)
		_dire("Du guignolet. Sur l'étiquette, le dessin d'une belladone…")
		if not await _attendre(4.5):
			return
		await _image()
		_plan(Vector3(16.6, 1.55, 3.2), Vector3(17.5, 1.42, 5.6), 38.0)
		_dire("René : « Avec toi, ce seraient plutôt mes soucis qui devraient boire. »")
		if not await _attendre(1.6):
			return
		_jouer_anim("boire")
		if not await _attendre(1.5):
			return
		await _image()
		if not await _attendre(1.7):
			return
		_dire("René : « Gaspard… les murs se plissent comme du papier… »")
		_jouer_anim("vertige")
		_glisser(Vector3(16.9, 1.6, 3.8), 4.0)
		if avec_trouble:
			create_tween().tween_method(_troubler, 0.0, 1.0, 3.6)
		if not await _attendre(2.6):
			return
		await _image()
		if not await _attendre(1.4):
			return
		_jouer_anim("chute")
		_fondu(1.0, 1.2)
		if not await _attendre(1.4):
			return
	_dire("")
	_troubler(0.0)
	carte.text = "Six siècles plus tard…\n\nAngers, 2026"
	_revenir_en_ville()
	_jouer_anim("regarder")
	if not await _attendre(2.6):
		return
	carte.text = ""
	_fondu(0.0, 1.4)
	create_tween().tween_method(_tourner_autour, 0.0, 1.0, 6.5).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_dire("René : « Par saint Maurice… ceci n'est pas mon Angers. »")
	if not await _attendre(2.8):
		return
	await _image()
	if not await _attendre(1.2):
		return
	_dire("Il est le seul homme réel dans une ville dessinée. Et sa statue le regarde.")
	if not await _attendre(4.9):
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


## Soir d'hiver au château : lampes adoucies, la cheminée éclaire la scène.
func _soir(oui: bool) -> void:
	var piece := interieurs.pieces.get("logis") as Node3D
	if piece == null:
		return
	for l in piece.find_children("*", "OmniLight3D", true, false):
		var lampe := l as OmniLight3D
		if oui and not lampe.has_meta("jour"):
			lampe.set_meta("jour", lampe.light_energy)
			lampe.light_energy *= 0.9 if lampe.position.y < 2.0 else 0.35
		elif not oui and lampe.has_meta("jour"):
			lampe.light_energy = lampe.get_meta("jour")
			lampe.remove_meta("jour")
	if oui:
		(principal.env as Environment).ambient_light_color = Color(0.62, 0.52, 0.62)
		(principal.env as Environment).ambient_light_energy = 0.30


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
	acteur.global_position = depart - Vector3(0, 0.2, 0)
	acteur.rotation.y = float(joueur.get("lacet"))
	camera.fov = 60.0
	_tourner_autour(0.0)


## La caméra part de face et vient se placer derrière le roi, là où sera celle du joueur.
func _tourner_autour(k: float) -> void:
	var angle: float = float(joueur.get("lacet")) + lerpf(PI * 0.88, 0.0, k)
	var distance := lerpf(3.0, 4.3, k)
	var centre := acteur.global_position + Vector3(0, 1.5, 0)
	camera.global_position = centre + Basis(Vector3.UP, angle) * Vector3(0, lerpf(0.1, 1.0, k), distance)
	regard = centre + Vector3(0, lerpf(0.0, 0.1, k), 0)
	camera.fov = lerpf(50.0, 70.0, k)


func terminer() -> void:
	if fini:
		return
	fini = true
	desactive = true
	if dans_la_piece:
		_soir(false)
		interieurs.sortir_direct(false)
	if statue != Vector3.ZERO:
		joueur.set("lacet", atan2(depart.x - statue.x, depart.z - statue.z))
		(joueur.get("corps_visuel") as Node3D).rotation.y = float(joueur.get("lacet"))
	joueur.global_position = depart
	joueur.velocity = Vector3.ZERO
	joueur.visible = true
	joueur.process_mode = Node.PROCESS_MODE_INHERIT
	(joueur.get("camera") as Camera3D).current = true
	_montrer_interface(true)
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
	temps += delta
	if coupe and coupe.visible and main:
		_tenir_coupe()
	if camera.global_position.distance_to(regard) > 0.05:
		camera.look_at(regard)


# --- Petits outils --------------------------------------------------------------

## Attend, et renvoie faux si la cinématique a été passée entre-temps.
func _attendre(duree: float) -> bool:
	await get_tree().create_timer(duree).timeout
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
	get_viewport().get_texture().get_image().save_png("user://captures/intro_%d.png" % numero)
	numero += 1
