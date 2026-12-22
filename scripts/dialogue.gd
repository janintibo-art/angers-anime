extends CanvasLayer
## Boîte de dialogue de l'histoire : un nom, une réplique qui s'écrit, et parfois des choix.
## Les personnages de la ville parlent dans une bulle claire ; René répond dans un
## cartouche sombre et sobre, comme le veut le scénario.
##
## Avancer : E, Entrée, Espace, clic, appui du doigt n'importe où, bouton A de la manette.
## Choisir : touches 1 à 4, ou haut / bas puis valider, ou appui sur le choix.

signal effet(nom: String)
signal termine

const Sons := preload("res://scripts/sons.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Portrait := preload("res://scripts/portrait.gd")

const VITESSE := 55.0

var ouvert := false
## Dit si un choix qui porte une règle « si » est proposé (histoire.gd, _condition).
var condition := Callable()
## Remplace les montants d'une réponse, comme « {amende} », par leur valeur (transports.gd).
var montants := Callable()
var noeuds := {}
var courant := ""
var choisi := 0
var _souris := Input.MOUSE_MODE_VISIBLE
var _cadre: PanelContainer
var _nom: Label
var _texte: Label
var _choix: VBoxContainer
var _aide: Label
var _style_pnj: StyleBoxFlat
var _style_roi: StyleBoxFlat
var _ecriture: Tween
var _portrait: Portrait


func _ready() -> void:
	layer = 30
	visible = false
	_style_pnj = _style(Color(0.99, 0.97, 0.90, 0.96), Color(0.20, 0.14, 0.32), 5, 22)
	_style_roi = _style(Color(0.07, 0.06, 0.10, 0.92), Color(0.80, 0.66, 0.34), 2, 4)
	_cadre = PanelContainer.new()
	_cadre.anchor_left = 0.14
	_cadre.anchor_right = 0.86
	_cadre.anchor_top = 0.66
	_cadre.anchor_bottom = 0.97
	_cadre.grow_vertical = Control.GROW_DIRECTION_BEGIN   # de longues réponses montent au lieu de sortir par le bas
	_cadre.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_cadre)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 8)
	colonne.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cadre.add_child(colonne)
	_nom = Label.new()
	_nom.add_theme_font_size_override("font_size", 24)
	colonne.add_child(_nom)
	_texte = Label.new()
	_texte.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_texte.add_theme_font_size_override("font_size", 26)
	_texte.size_flags_vertical = Control.SIZE_EXPAND_FILL
	colonne.add_child(_texte)
	_choix = VBoxContainer.new()
	_choix.add_theme_constant_override("separation", 6)
	colonne.add_child(_choix)
	_aide = Label.new()
	_aide.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_aide.add_theme_font_size_override("font_size", 20 if Tactile.actif() else 15)
	_aide.modulate.a = 0.7
	colonne.add_child(_aide)
	_portrait = Portrait.new()
	add_child(_portrait)


## Le portrait repose sur la boîte, qui grandit vers le haut avec les longues réponses.
func _process(_delta: float) -> void:
	if _portrait.visible:
		_portrait.position = Vector2(_cadre.position.x + 20.0, maxf(_cadre.position.y - _portrait.size.y + 4.0, 8.0))


func _style(fond: Color, bord: Color, epaisseur: int, rayon: int) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fond
	s.border_color = bord
	s.set_border_width_all(epaisseur)
	s.set_corner_radius_all(rayon)
	s.set_content_margin_all(18)
	return s


## Lance un dialogue : `d` vient de donnees/histoire.json ({"debut", "noeuds"}). `visage` : le modèle
## de la personne qui parle, quand elle n'est pas debout devant le roi (dans un bus, un taxi).
func ouvrir(d: Dictionary, visage := "") -> void:
	noeuds = d.get("noeuds", {})
	_portrait.montrer(visage)
	ouvert = true
	visible = true
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_montrer(String(d.get("debut", "")))


func _montrer(id: String) -> void:
	if not noeuds.has(id):
		fermer()
		return
	courant = id
	var n: Dictionary = noeuds[id]
	for e in n.get("effets", []):
		effet.emit(String(e))
	var roi := String(n.get("qui", "")) == "René"
	_cadre.add_theme_stylebox_override("panel", _style_roi if roi else _style_pnj)
	var encre := Color(0.95, 0.92, 0.84) if roi else Color(0.16, 0.12, 0.24)
	_nom.text = String(n.get("qui", ""))
	_nom.add_theme_color_override("font_color", Color(0.86, 0.72, 0.40) if roi else Color(0.78, 0.25, 0.35))
	_texte.add_theme_color_override("font_color", encre)
	_aide.add_theme_color_override("font_color", encre)
	for b in _choix.get_children():
		b.queue_free()
	var liste := _choix_de(n)
	_texte.text = "" if not liste.is_empty() and String(n.get("texte", "")) == "…" else String(n.get("texte", ""))
	_texte.visible = _texte.text != ""
	Sons.dire(String(n.get("qui", "")), _texte.text)
	choisi = 0
	for i in liste.size():
		var b := Button.new()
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
	if liste.is_empty():
		_aide.text = "Toucher l'écran pour continuer" if Tactile.actif() else "E ou Entrée : continuer"
	else:
		_aide.text = "Toucher une réponse" if Tactile.actif() else "1, 2, 3 : répondre"
	if _ecriture:
		_ecriture.kill()
	_texte.visible_ratio = 0.0
	_ecriture = create_tween()
	_ecriture.tween_property(_texte, "visible_ratio", 1.0, maxf(_texte.text.length() / VITESSE, 0.05))


func _surligner() -> void:
	var boutons := _choix.get_children()
	for i in boutons.size():
		(boutons[i] as Button).modulate = Color(1.0, 0.92, 0.6) if i == choisi and not Tactile.actif() else Color.WHITE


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
