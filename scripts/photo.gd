extends CanvasLayer
## Le mode photo : touche P, ou « Photo » dans le menu du téléphone. Le temps s'arrête, toute l'interface s'en va, et
## la caméra tourne librement autour du roi, qui prend la pose. Les photos vont dans le dossier Images, « Angers Anime ».
##
## PC : glisser pour regarder, ZQSD pour avancer, Espace et C pour monter et descendre, molette pour la focale.
## Téléphone : un doigt pour regarder, deux doigts pour se déplacer, les écarter pour avancer.
## Rien de tout cela en VR : la tête du joueur y est la caméra.

const Apparence := preload("res://scripts/apparence.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Casque := preload("res://scripts/casque.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Perso := preload("res://scripts/personnage.gd")
const Relief := preload("res://scripts/relief.gd")
const Sons := preload("res://scripts/sons.gd")

## Des focales de vrai appareil (24 x 36), du grand angle au téléobjectif.
const FOCALES := [14, 18, 24, 35, 50, 85, 135]
const POSES := [["", "Comme il est"], ["repos", "Debout"], ["regarder", "Il cherche"], ["garde", "En garde"], ["parer", "Il pare"], ["tendre", "La main tendue"],
	["lire", "Il lit"], ["boire", "À la vôtre"], ["accroupi", "Accroupi"], ["marche", "En marche"], ["course", "En courant"], ["frapper", "Il frappe"],
	["en_l_air", "En plein saut"], ["moulinets", "Il tombe"], ["vertige", "Mal de siècle"], ["arrete", "Mains en l'air"], ["assomme", "Il fait la sieste"]]
const LOIN := 30.0

var principal: Node3D
var actif := false
var focale := 1
var penche := 0.0
var pose := 0
var flou := 0
var _camera: Camera3D
var _avant: Camera3D
var _lacet := 0.0
var _tangage := 0.0
var _caches: Array = []           # ce qu'on a caché en entrant : [nœud, propriété]
var _barre: PanelContainer
var _message: Label
var _grille: Control
var _eclair: ColorRect
var _valeurs := {}
var _glisse := false
var _doigts := {}
var _souris := Input.MOUSE_MODE_CAPTURED
var _anim_avant := ""


## Les tiers de l'image, pour cadrer.
class Tiers:
	extends Control

	func _draw() -> void:
		for i in [1, 2]:
			draw_line(Vector2(size.x * i / 3.0, 0), Vector2(size.x * i / 3.0, size.y), Color(1, 1, 1, 0.35), 1.5)
			draw_line(Vector2(0, size.y * i / 3.0), Vector2(size.x, size.y * i / 3.0), Color(1, 1, 1, 0.35), 1.5)


func preparer(p_principal: Node3D) -> void:
	principal = p_principal
	layer = 60
	visible = false
	process_mode = Node.PROCESS_MODE_ALWAYS
	_grille = Tiers.new()
	_grille.set_anchors_preset(Control.PRESET_FULL_RECT)
	_grille.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_grille.visible = false
	add_child(_grille)
	var tactile := Tactile.actif()
	var haut := 58.0 if tactile else 40.0
	_barre = PanelContainer.new()
	_barre.theme_type_variation = "PanneauRoi"
	_barre.anchor_left = 0.5
	_barre.anchor_right = 0.5
	_barre.anchor_top = 1.0
	_barre.anchor_bottom = 1.0
	_barre.offset_bottom = -10
	_barre.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_barre.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_barre.add_theme_stylebox_override("panel", Apparence.cartouche(Vector2(26, 14)))
	add_child(_barre)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 8)
	_barre.add_child(colonne)
	var rangs := HBoxContainer.new()
	rangs.add_theme_constant_override("separation", 18)
	rangs.alignment = BoxContainer.ALIGNMENT_CENTER
	colonne.add_child(rangs)
	_reglage(rangs, "pose", "Pose", 170, haut)
	_reglage(rangs, "focale", "Focale", 86, haut)
	_reglage(rangs, "penche", "Inclinaison", 70, haut)
	if RenderingServer.get_current_rendering_method() == "forward_plus":
		_reglage(rangs, "flou", "Arrière-plan", 100, haut)
	_reglage(rangs, "heure", "Heure et temps", 150, haut)
	var bas := HBoxContainer.new()
	bas.add_theme_constant_override("separation", 10)
	bas.alignment = BoxContainer.ALIGNMENT_CENTER
	colonne.add_child(bas)
	for b in [["Grille", func() -> void: _grille.visible = not _grille.visible], ["Avec ou sans le roi", _montrer_le_roi], ["Cacher ce menu", _cacher_la_barre],
			["Prendre la photo", prendre], ["Quitter", quitter]]:
		var bouton := _bouton(b[0], b[1], haut)
		if b[0] != "Prendre la photo":
			bouton.theme_type_variation = "ReponseRoi"
		bas.add_child(bouton)
	_message = Label.new()
	Apparence.sur_l_image(_message, 21)
	_message.anchor_right = 1.0
	_message.offset_top = 14
	_message.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_message)
	_eclair = ColorRect.new()
	_eclair.set_anchors_preset(Control.PRESET_FULL_RECT)
	_eclair.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_eclair.color = Color(1, 1, 1, 0)
	add_child(_eclair)


func _bouton(texte: String, action: Callable, haut: float) -> Button:
	var b := Button.new()
	b.text = texte
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(haut, haut)
	b.pressed.connect(action)
	return b


func _reglage(rangee: Control, cle: String, nom: String, large: float, haut: float) -> void:
	var c := VBoxContainer.new()
	c.add_theme_constant_override("separation", 2)
	rangee.add_child(c)
	var l := Label.new()
	l.text = nom
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", 17)
	l.add_theme_color_override("font_color", Apparence.OR_CLAIR)
	c.add_child(l)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 4)
	c.add_child(h)
	for s in [-1, 0, 1]:
		if s == 0:
			var v := Label.new()
			v.custom_minimum_size.x = large
			v.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			v.add_theme_font_size_override("font_size", 20)
			h.add_child(v)
			_valeurs[cle] = v
		else:
			var b := _bouton("‹" if s < 0 else "›", _changer.bind(cle, s), haut)
			b.theme_type_variation = "ReponseRoi"
			b.add_theme_font_size_override("font_size", 24)
			h.add_child(b)


# --- Entrer, sortir --------------------------------------------------------------------------------

func entrer() -> void:
	if actif or principal.occupe():
		return
	_avant = get_viewport().get_camera_3d()
	if _avant == null:
		return
	if Casque.en_ville():
		principal.get_node("Joueur").rendre_la_camera()      # derrière le roi, pas dans son oeil
	actif = true
	visible = true
	_barre.visible = true
	penche = 0.0
	pose = 0
	flou = 0
	var roi := _roi()
	_anim_avant = String(Perso.lecteur(roi).current_animation) if roi and Perso.lecteur(roi) else ""
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_camera = Camera3D.new()
	_camera.near = 0.05
	_camera.far = _avant.far
	principal.add_child(_camera)
	_camera.process_mode = Node.PROCESS_MODE_ALWAYS
	_camera.global_transform = _avant.global_transform
	var e := _avant.global_basis.get_euler()
	_lacet = e.y
	_tangage = e.x
	focale = 1
	_camera.current = true
	if RenderingServer.get_current_rendering_method() == "forward_plus":
		_camera.attributes = CameraAttributesPractical.new()
	_cacher_l_interface()
	if roi:
		roi.process_mode = Node.PROCESS_MODE_ALWAYS     # le monde se fige, mais lui prend la pose
	get_tree().paused = true
	_ecrire()
	_dire("Un doigt : regarder.  Deux doigts : se déplacer, les écarter pour avancer." if Tactile.actif() else "Stick droit : regarder.  Stick gauche : se déplacer.  A : monter.  X : la photo.  B : sortir." if Casque.actif() \
		else "Glisser : regarder.  ZQSD, Espace, C : se déplacer.  Molette : focale.  Entrée : la photo.  Échap : sortir.", 7.0)


func quitter() -> void:
	if not actif:
		return
	actif = false
	visible = false
	get_tree().paused = false
	var roi := _roi()
	if roi:
		roi.process_mode = Node.PROCESS_MODE_INHERIT
		roi.visible = roi.get_meta("photo_visible", true)
		if pose != 0 and _anim_avant != "" and Perso.lecteur(roi):
			Perso.lecteur(roi).play(_anim_avant)
	for c in _caches:
		if is_instance_valid(c):
			c.visible = true
	_caches.clear()
	if is_instance_valid(_avant):
		_avant.current = true
	_camera.queue_free()
	_camera = null
	_doigts.clear()
	_glisse = false
	if not OS.has_feature("mobile"):
		Input.mouse_mode = _souris


func _roi() -> Node3D:
	var j := principal.get_node_or_null("Joueur")
	return j.get("corps_visuel") if j else null


## Tout ce qui est écrit sur l'image ou qui flotte dans la ville : panneaux, noms, repères, colonnes de fils d'or.
func _cacher_l_interface() -> void:
	_caches.clear()
	var roi := _roi()
	if roi:
		roi.set_meta("photo_visible", roi.visible)
	for n in get_tree().root.find_children("*", "CanvasLayer", true, false):
		if n != self and n.visible:
			_caches.append(n)
	for n in principal.find_children("*", "Label3D", true, false):
		if n.visible and (n as Label3D).billboard != BaseMaterial3D.BILLBOARD_DISABLED:
			_caches.append(n)
	for n in get_tree().get_nodes_in_group("reperes"):
		if n.visible:
			_caches.append(n)
	for n in _caches:
		n.visible = false


# --- Réglages ----------------------------------------------------------------------------------------

func _changer(cle: String, s: int) -> void:
	match cle:
		"focale":
			focale = clampi(focale + s, 0, FOCALES.size() - 1)
		"penche":
			penche = clampf(penche + 5.0 * s, -45.0, 45.0)
		"flou":
			flou = clampi(flou + s, 0, 3)
		"heure":
			principal.ambiance_suivante(s)
		"pose":
			pose = posmod(pose + s, POSES.size())
			_poser()
	_ecrire()


func _poser() -> void:
	var roi := _roi()
	var nom: String = POSES[pose][0] if POSES[pose][0] != "" else _anim_avant
	var anim := Perso.lecteur(roi) if roi else null
	if anim and anim.has_animation(nom):
		anim.speed_scale = 1.0
		anim.play(nom, 0.25)
		# Un geste qui ne se joue qu'une fois s'arrête à son plus bel instant, pas à sa fin.
		if anim.get_animation(nom).loop_mode == Animation.LOOP_NONE:
			anim.seek(anim.get_animation(nom).length * 0.45, true)
			anim.speed_scale = 0.0


func _ecrire() -> void:
	_camera.fov = rad_to_deg(2.0 * atan(12.0 / FOCALES[focale]))
	_valeurs["pose"].text = POSES[pose][1]
	_valeurs["focale"].text = "%d mm" % FOCALES[focale]
	_valeurs["penche"].text = "%d°" % int(penche)
	_valeurs["heure"].text = principal.nom_ambiance()
	if _valeurs.has("flou"):
		_valeurs["flou"].text = ["Net", "Doux", "Flou", "Très flou"][flou]
		var a := _camera.attributes as CameraAttributesPractical
		a.dof_blur_far_enabled = flou > 0
		var roi := _roi()
		var d := _camera.global_position.distance_to(roi.global_position + Vector3(0, 1.4, 0)) if roi else 4.0
		a.dof_blur_far_distance = d + 0.8
		a.dof_blur_far_transition = maxf(d, 2.0) * 1.5
		a.dof_blur_amount = 0.05 * flou


func _montrer_le_roi() -> void:
	var roi := _roi()
	if roi:
		roi.visible = not roi.visible


func _cacher_la_barre() -> void:
	_barre.visible = false
	_dire("Toucher l'écran pour retrouver le menu." if Tactile.actif() else "X : la photo.  Gâchette sur l'image : retrouver le menu." if Casque.actif() else "Entrée : la photo.  Clic : retrouver le menu.", 1.6)


func _dire(phrase: String, duree: float) -> void:
	_message.text = phrase
	_message.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_interval(duree)
	tw.tween_property(_message, "modulate:a", 0.0, 0.5)


# --- Prendre la photo ------------------------------------------------------------------------------------

func prendre() -> void:
	if not actif:
		return
	visible = false
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	visible = true
	var ou := ranger(image)
	Sons.jouer("declencheur", -4.0)
	if Qualite.option("effets"):
		_eclair.color.a = 0.85
		create_tween().tween_property(_eclair, "color:a", 0.0, 0.35)
	_dire("Photo rangée dans %s" % ou if ou != "" else "La photo n'a pas pu être enregistrée.", 4.0)


## Le dossier Images de l'appareil, sinon celui du jeu. Renvoie où est la photo.
static func ranger(image: Image) -> String:
	var quand := Time.get_datetime_string_from_system().replace("T", "_").replace(":", "-")
	for dossier in [OS.get_system_dir(OS.SYSTEM_DIR_PICTURES).path_join("Angers Anime"), "user://photos"]:
		if dossier == "Angers Anime":
			continue
		DirAccess.make_dir_recursive_absolute(dossier)
		var fichier: String = dossier.path_join("rene_%s.png" % quand)
		if image.save_png(fichier) == OK:
			return ProjectSettings.globalize_path(fichier)
	return ""


# --- La caméra ----------------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if not actif or _camera == null:
		return
	var e := Input.get_vector(&"gauche", &"droite", &"avant", &"arriere")
	var v := Vector3(e.x, Input.get_action_strength(&"sauter") - Input.get_action_strength(&"descendre"), e.y)
	var r := Input.get_vector(&"regard_gauche", &"regard_droite", &"regard_haut", &"regard_bas")
	_tourner(r * delta * 1.6)
	if v != Vector3.ZERO:
		avancer(v * delta * (6.0 if Input.is_action_pressed(&"courir") else 2.4))
	_camera.global_basis = Basis.from_euler(Vector3(_tangage, _lacet, deg_to_rad(-penche)))


func _tourner(d: Vector2) -> void:
	# Au téléobjectif, le même geste tourne moins.
	var k := _camera.fov / 70.0
	_lacet -= d.x * k
	_tangage = clampf(_tangage - d.y * k, -1.45, 1.45)


## Déplace la caméra dans son propre repère, sans traverser les murs, ni le sol, ni s'éloigner trop du roi.
func avancer(d: Vector3) -> void:
	var de := _camera.global_position
	var vers := de + Basis(Vector3.UP, _lacet) * Vector3(d.x, d.y, 0.0) + _camera.global_basis * Vector3(0, 0, d.z)
	var roi := _roi()
	if roi:
		var centre := roi.global_position + Vector3(0, 1.4, 0)
		vers = centre + (vers - centre).limit_length(LOIN)
	if Relief.dehors(vers):
		vers.y = maxf(vers.y, Relief.hauteur(vers.x, vers.z) + 0.12)
	var pas := vers - de
	if pas.length() < 0.0001:
		return
	var rayon := PhysicsRayQueryParameters3D.create(de, vers + pas.normalized() * 0.18, 1)
	if principal.get_world_3d().direct_space_state.intersect_ray(rayon).is_empty():
		_camera.global_position = vers


func _unhandled_input(event: InputEvent) -> void:
	if principal == null:
		return
	if not actif:
		if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_P:
			get_viewport().set_input_as_handled()
			entrer()
		return
	if event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_ESCAPE, KEY_P:
				quitter()
			KEY_ENTER, KEY_KP_ENTER:
				prendre()
			KEY_F3:
				_changer("heure", 1)
		get_viewport().set_input_as_handled()
	elif event is InputEventJoypadButton and event.pressed:
		match event.button_index:
			JOY_BUTTON_X:
				prendre()
			JOY_BUTTON_B, JOY_BUTTON_BACK, JOY_BUTTON_START, JOY_BUTTON_Y:
				quitter()
			JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT:
				_changer("pose", 1 if event.button_index == JOY_BUTTON_DPAD_RIGHT else -1)
			JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN:
				_changer("focale", 1 if event.button_index == JOY_BUTTON_DPAD_UP else -1)
	elif event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_glisse = event.pressed
			if event.pressed:
				_barre.visible = true
		elif event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			_changer("focale", 1 if event.button_index == MOUSE_BUTTON_WHEEL_UP else -1)
	elif event is InputEventMouseMotion and _glisse:
		_tourner(event.relative * 0.0035)
	elif event is InputEventScreenTouch:
		if event.pressed:
			_doigts[event.index] = event.position
			_barre.visible = true
		else:
			_doigts.erase(event.index)
	elif event is InputEventScreenDrag and _doigts.has(event.index):
		if _doigts.size() == 1:
			_tourner(event.relative * 0.0035)
		else:
			# Deux doigts : ensemble, ils poussent l'image ; écartés ou rapprochés, ils avancent ou reculent.
			var autre: Vector2 = event.position
			for i in _doigts:
				if i != event.index:
					autre = _doigts[i]
			var ecart: float = event.position.distance_to(autre) - (_doigts[event.index] as Vector2).distance_to(autre)
			avancer(Vector3(-event.relative.x * 0.004, event.relative.y * 0.004, -ecart * 0.012))
		_doigts[event.index] = event.position


## Le bouton Retour d'Android quitte le mode photo.
func _notification(quoi: int) -> void:
	if quoi == NOTIFICATION_PREDELETE and actif and is_inside_tree():
		get_tree().paused = false
