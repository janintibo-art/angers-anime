extends CanvasLayer
## Boîte de dialogue de l'histoire : un nom, une réplique qui s'écrit, et parfois des choix.
## Les personnages de la ville parlent dans une bulle de manga, dont la pointe les suit ; René répond
## dans un cartouche bleu nuit semé de fleurs de lys, comme le veut le scénario.
##
## Avancer : E, Entrée, Espace, clic, appui du doigt n'importe où, bouton A de la manette.
## Choisir : touches 1 à 4, ou haut / bas puis valider, ou appui sur le choix.
##
## Une réplique déjà entendue ne se redit pas : une autre la remplace (« autres »), sinon on passe à la suite. Seule une
## réplique marquée « redite » revient telle quelle, parce que le joueur l'a demandée.

signal effet(nom: String)
## Quelqu'un dit cette réplique : à lui de la jouer (acteurs.gd).
signal replique(qui: String, noeud: Dictionary)
signal termine

const Sons := preload("res://scripts/sons.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Casque := preload("res://scripts/casque.gd")
const Portrait := preload("res://scripts/portrait.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Perso := preload("res://scripts/personnage.gd")
const Repliques := preload("res://scripts/repliques.gd")
const POINTE := preload("res://interface/pointe.png")

const VITESSE := 55.0

var ouvert := false
## Dit si un choix qui porte une règle « si » est proposé (histoire.gd, _condition).
var condition := Callable()
## Remplace les montants d'une réponse, comme « {amende} », par leur valeur (transports.gd).
var montants := Callable()
## Fabrique une réplique qui n'est pas écrite d'avance, à partir de son nom (causerie.gd) ; vide : on se quitte.
var source := Callable()
var noeuds := {}
var courant := ""
var choisi := 0
var _souris := Input.MOUSE_MODE_VISIBLE
var _cadre: PanelContainer
var _plaque: PanelContainer      # le nom, à cheval sur le bord de la bulle
var _nom: Label
var _pointe: TextureRect
var _parleur: Node3D             # vers qui va la pointe
var _texte: Label
var _choix: VBoxContainer
var _pied: HBoxContainer
var _touche: Label
var _aide: Label
var _souvenir: Label             # « Ginette s'en souviendra. »
var _bulle: StyleBox
var _cartouche: StyleBox
var _plaque_pnj: StyleBox
var _plaque_roi: StyleBox
var _ecriture: Tween
var _portrait: Portrait


func _ready() -> void:
	layer = 30
	visible = false
	_bulle = Apparence.bulle(Vector2(36, 24))
	_cartouche = Apparence.cartouche(Vector2(38, 26))
	_plaque_pnj = Apparence.cadre("bouton", 20.0, Vector2(20, 3), 3.0)
	_plaque_roi = Apparence.cadre("reponse_roi", 20.0, Vector2(20, 3), 3.0)
	_cadre = PanelContainer.new()
	_cadre.anchor_left = 0.14
	_cadre.anchor_right = 0.86
	_cadre.anchor_top = 0.70
	_cadre.anchor_bottom = 0.965
	_cadre.grow_vertical = Control.GROW_DIRECTION_BEGIN   # de longues réponses montent au lieu de sortir par le bas
	_cadre.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_cadre)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 8)
	colonne.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cadre.add_child(colonne)
	_texte = Label.new()
	_texte.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_texte.add_theme_font_size_override("font_size", 27)
	_texte.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_texte.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	colonne.add_child(_texte)
	_choix = VBoxContainer.new()
	_choix.add_theme_constant_override("separation", 6)
	colonne.add_child(_choix)
	_pied = HBoxContainer.new()
	_pied.alignment = BoxContainer.ALIGNMENT_END
	_pied.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pied.add_theme_constant_override("separation", 9)
	colonne.add_child(_pied)
	_souvenir = Label.new()
	_souvenir.add_theme_font_size_override("font_size", 20)
	_souvenir.add_theme_color_override("font_color", Apparence.BORDEAUX)
	_souvenir.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_pied.add_child(_souvenir)
	_touche = Apparence.touche("E", 17)
	_pied.add_child(_touche)
	_aide = Label.new()
	_aide.add_theme_font_size_override("font_size", 19)
	_pied.add_child(_aide)
	_pointe = TextureRect.new()
	_pointe.texture = POINTE
	_pointe.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_pointe.size = Vector2(48, 48)
	_pointe.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_pointe)
	_portrait = Portrait.new()
	add_child(_portrait)
	_plaque = PanelContainer.new()
	_plaque.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_plaque)
	_nom = Label.new()
	Apparence.en_titre(_nom, 27, Apparence.OR_CLAIR)
	_plaque.add_child(_nom)


func _process(_delta: float) -> void:
	if ouvert:
		_placer()


## Le portrait repose sur la boîte, qui grandit vers le haut avec les longues réponses. Le nom est à cheval sur
## son bord, et la pointe de la bulle va vers celui qui parle.
func _placer() -> void:
	var coin := _cadre.position
	var gauche := coin.x + 38.0
	if _portrait.visible:
		_portrait.position = Vector2(coin.x + 20.0, maxf(coin.y - _portrait.size.y + 4.0, 8.0))
		gauche += _portrait.size.x - 6.0
	_plaque.visible = _nom.text != ""
	_plaque.position = Vector2(gauche, coin.y - _plaque.size.y * 0.66)
	var camera := get_viewport().get_camera_3d()
	var vu := is_instance_valid(_parleur) and not _portrait.visible and camera != null
	if vu:
		var tete := _parleur.global_position + Vector3(0, float(_parleur.get_meta("bulle", 1.3)), 0)
		vu = not camera.is_position_behind(tete)
		if vu:
			var x := Casque.point(camera, tete).x
			var a_droite := x > coin.x + _cadre.size.x * 0.5
			x = clampf(x, gauche + _plaque.size.x + 40.0, coin.x + _cadre.size.x - 60.0)
			_pointe.flip_h = a_droite
			_pointe.position = Vector2(x - (38.0 if a_droite else 10.0), coin.y - 45.0)
	_pointe.visible = vu


## Lance un dialogue : `d` vient de donnees/histoire.json ({"debut", "noeuds"}). `visage` : le modèle
## de la personne qui parle, quand elle n'est pas debout devant le roi (dans un bus, un taxi).
## « source » : ce qui fabrique les répliques au fur et à mesure, quand elles ne sont pas toutes dans « noeuds ».
func ouvrir(d: Dictionary, visage := "") -> void:
	noeuds = d.get("noeuds", {})
	source = d.get("source", Callable())
	_portrait.montrer(visage)
	ouvert = true
	visible = true
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_montrer(String(d.get("debut", "")))


## Cette réplique écrite a-t-elle déjà été dite dans la partie ?
static func entendue(texte: String) -> bool:
	return Repliques.marque(texte) in Repliques.servies.get("dialogues", [])


## Ce que dit ce nœud aujourd'hui : son texte, une autre façon de le dire, ou rien s'il n'a plus rien de neuf.
func _texte_de(n: Dictionary) -> String:
	var texte := String(n.get("texte", ""))
	if texte in ["", "…"] or n.has("bande") or n.has("muet") or n.get("redite", false):
		return texte
	if not entendue(texte):
		Repliques.servies.get_or_add("dialogues", []).append(Repliques.marque(texte))
		return texte
	return Repliques.tirer("autres/" + Repliques.marque(texte), n.get("autres", []), true)


func _montrer(id: String) -> void:
	if not noeuds.has(id):
		var neuf: Dictionary = source.call(id) if source.is_valid() else {}
		if neuf.is_empty():
			fermer()
			return
		noeuds[id] = neuf
	courant = id
	var n: Dictionary = noeuds[id]
	for e in n.get("effets", []):
		effet.emit(String(e))
	var liste := _choix_de(n)
	var texte := _texte_de(n)
	if texte == "" and liste.is_empty():       # rien à dire, ou rien de neuf : l'effet suffit
		_montrer(String(n.get("suite", "")))
		return
	var qui := String(n.get("qui", ""))
	var roi := qui == "René"
	_cadre.add_theme_stylebox_override("panel", _cartouche if roi else _bulle)
	_plaque.add_theme_stylebox_override("panel", _plaque_roi if roi else _plaque_pnj)
	var encre := Apparence.CREME if roi else Apparence.ENCRE
	_nom.text = String(n.get("affiche", qui))       # on ne connaît pas toujours le nom de celui qui parle
	_plaque.reset_size()
	_texte.add_theme_color_override("font_color", encre)
	_aide.add_theme_color_override("font_color", encre)
	_parleur = null if roi else _celui_qui_parle(n.get("parleur", qui))
	for b in _choix.get_children():
		b.queue_free()
	_texte.text = "" if not liste.is_empty() and texte == "…" else texte
	_texte.visible = _texte.text != ""
	_portrait.nommer(_nom.text)
	replique.emit(n.get("parleur", qui), n)
	if n.get("muet", false):
		Sons.taire()
	else:
		Sons.dire(qui, _texte.text, true, String(n.get("bande", "")))
	_souvenir.text = String(n.get("souvenir", ""))
	choisi = 0
	for i in liste.size():
		var b := Button.new()
		b.theme_type_variation = "ReponseRoi" if roi else "Reponse"
		var reponse := String(liste[i].get("texte", ""))
		b.text = "%d.  %s" % [i + 1, montants.call(reponse) if montants.is_valid() else reponse]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		b.add_theme_font_size_override("font_size", 25 if Tactile.actif() else 23)
		b.custom_minimum_size = Vector2(0, 66 if Tactile.actif() else 42)
		b.focus_mode = Control.FOCUS_NONE
		b.pressed.connect(choisir.bind(i))
		_choix.add_child(b)
	_surligner()
	# « Continuer » n'apparaît qu'une fois la réplique écrite ; les réponses, elles, se passent d'explication.
	_pied.visible = liste.is_empty()
	_touche.visible = not Tactile.actif()
	_aide.text = "Toucher l'écran pour continuer" if Tactile.actif() else "continuer"
	_pied.modulate.a = 0.0
	if _ecriture:
		_ecriture.kill()
	_texte.visible_ratio = 0.0
	_ecriture = create_tween()
	_ecriture.tween_property(_texte, "visible_ratio", 1.0, maxf(_texte.text.length() / VITESSE, 0.05))
	_ecriture.tween_property(_pied, "modulate:a", 0.85, 0.25)
	_placer()


## Le personnage de ce nom le plus proche du roi, s'il est là.
func _celui_qui_parle(nom: String) -> Node3D:
	var camera := get_viewport().get_camera_3d()
	var mieux: Node3D = null
	for m: Node3D in Perso.parleurs(nom):
		if camera and m.is_visible_in_tree() and (mieux == null or m.global_position.distance_to(camera.global_position) < mieux.global_position.distance_to(camera.global_position)):
			mieux = m
	return mieux


## Au clavier et à la manette, la réponse choisie prend l'habit du bouton survolé.
func _surligner() -> void:
	var boutons := _choix.get_children().filter(func(n: Node) -> bool: return not n.is_queued_for_deletion())
	for i in boutons.size():
		var b := boutons[i] as Button
		if i == choisi and not Tactile.actif():
			b.add_theme_stylebox_override("normal", b.get_theme_stylebox("hover"))
			b.add_theme_color_override("font_color", b.get_theme_color("font_hover_color"))
		else:
			b.remove_theme_stylebox_override("normal")
			b.remove_theme_color_override("font_color")


## Les réponses proposées : celles sans règle, et celles dont la règle est vraie.
func _choix_de(n: Dictionary) -> Array:
	return (n.get("choix", []) as Array).filter(func(c: Dictionary) -> bool:
		return not c.has("si") or not condition.is_valid() or condition.call(c["si"]))


func a_des_choix() -> bool:
	return ouvert and not _choix_de(noeuds.get(courant, {})).is_empty()


## Passe à la réplique suivante (ou finit d'écrire celle en cours).
func avancer(sans_attendre := false) -> void:
	if not ouvert:
		return
	if _texte.visible_ratio < 1.0 and not sans_attendre:
		if _ecriture:
			_ecriture.kill()
		_texte.visible_ratio = 1.0
		_pied.modulate.a = 0.85
		return
	if a_des_choix():
		return
	var suite := String((noeuds[courant] as Dictionary).get("suite", ""))
	if suite == "":
		fermer()
	else:
		_montrer(suite)


func choisir(i: int) -> void:
	if not a_des_choix():
		return
	var liste := _choix_de(noeuds[courant])
	if i < 0 or i >= liste.size():
		return
	_montrer(String(liste[i].get("vers", "")))


func fermer() -> void:
	if not ouvert:
		return
	ouvert = false
	visible = false
	_portrait.montrer("")
	Sons.taire()
	if not OS.has_feature("mobile"):
		Input.mouse_mode = _souris
	termine.emit()


func _input(event: InputEvent) -> void:
	if not ouvert:
		return
	var valider := false
	if event is InputEventKey and event.pressed and not event.echo:
		var k: int = event.physical_keycode
		if a_des_choix() and k >= KEY_1 and k <= KEY_4:
			choisir(k - KEY_1)
		elif a_des_choix() and k in [KEY_UP, KEY_W, KEY_DOWN, KEY_S]:
			var n := _choix.get_child_count()
			choisi = (choisi + (1 if k in [KEY_DOWN, KEY_S] else n - 1)) % n
			_surligner()
		elif k in [KEY_E, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]:
			valider = true
		get_viewport().set_input_as_handled()
	elif event is InputEventJoypadButton and event.pressed:
		if a_des_choix() and event.button_index in [JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN]:
			var n := _choix.get_child_count()
			choisi = (choisi + (1 if event.button_index == JOY_BUTTON_DPAD_DOWN else n - 1)) % n
			_surligner()
		elif event.button_index in [JOY_BUTTON_A, JOY_BUTTON_X]:
			valider = true
		get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		# Un clic hors des réponses fait avancer ; sur une réponse, le bouton s'en charge.
		if not a_des_choix():
			valider = true
			get_viewport().set_input_as_handled()
	elif event is InputEventScreenTouch and event.pressed:
		# Sur un téléphone, le doigt n'est pas converti en clic : sans ces lignes, rien n'avance.
		if not a_des_choix():
			valider = true
			get_viewport().set_input_as_handled()
		elif _texte.visible_ratio < 1.0:
			avancer()   # la question finit de s'écrire, et l'appui sur une réponse compte quand même
	if valider:
		if a_des_choix() and _texte.visible_ratio >= 1.0:
			choisir(choisi)
		else:
			avancer()
