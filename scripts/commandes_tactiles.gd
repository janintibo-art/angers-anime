extends CanvasLayer
## Commandes tactiles (téléphone, tablette).
##
## Pouce gauche : un joystick, qui se pose sous le doigt. Partout ailleurs : glisser pour regarder.
## Pouce droit : deux gros boutons ronds, « Action » et « Sauter » (« Grimper » devant un mur). « Action » s'allume et prend le
## nom de ce qu'on peut faire (« Parler », « Monter »…) dès que quelque chose est à portée ; une
## étiquette au-dessus dit avec qui ou avec quoi. Poings levés, il laisse sa place à « Frapper »,
## et « Parer » vient au-dessus de « Sauter » (equipement.gd et bagarre.gd les posent ici).
## En haut à droite, une rangée : se battre, sac, journal, et le menu des outils de visite.
##
## Attention : project.godot coupe la conversion du doigt en clic de souris (sinon le joystick
## cliquerait). Les boutons de Godot répondent au doigt tout seuls, plusieurs à la fois ; mais ce
## qui lit les événements à la main (dialogue.gd, cinematique.gd) doit écouter
## InputEventScreenTouch, sinon il reste sourd sur un téléphone. Voir tests/test_tactile.gd.

signal camera_libre_demandee
signal lieu_suivant_demande
signal ambiance_demandee
signal action_demandee
signal noms_demandes
signal son_demande
## Le trou de la caméra a changé de côté : ce qui est dans les coins s'écarte d'autant.
signal marges_changees(gauche: float, droite: float)

const RAYON := 110.0
const OR := Color(0.97, 0.78, 0.30)
const NUIT := Color(0.09, 0.06, 0.17)
## Un saut demandé en l'air ne part pas à l'atterrissage : au-delà de ce délai (ms), il est oublié.
const SAUT_VALABLE := 250
## Quand le premier mot ne suffit pas à dire l'action.
const RACCOURCIS := {"demander l'arrêt": "Arrêt", "(arrêt demandé)": "Arrêt", "tendre la main": "Mendier",
	"lever l'impôt": "L'impôt", "montrer une bourse vide": "Payer", "revenir au roi": "Revenir", "fermer les yeux": "Dormir"}

## Mis à vrai par le test du tactile, qui tourne sans écran.
static var force := false

## La place des boutons : tout l'écran, moins le côté du trou de la caméra.
var zone: Control
## La rangée du haut à droite.
var rangee: HBoxContainer
var _doigt_joystick := -1
var _centre := Vector2.ZERO
var _dir := Vector2.ZERO
var _doigt_regard := -1
var _regard := Vector2.ZERO
var _saut_a := -100000
var _fond: Panel
var _bouton: Panel
var _sauter: Button
var _voyage := false          # à bord : ni marche ni saut
var _action: Button
var _etiquettes: VBoxContainer
var _menu: GridContainer
var _propose := ""
var _prochaine_mesure := 0


## Vrai s'il faut montrer les commandes au doigt.
static func actif() -> bool:
	return force or OS.has_feature("mobile") or DisplayServer.is_touchscreen_available()


func _ready() -> void:
	layer = 10
	_fond = _rond(RAYON * 2, Color(1, 1, 1, 0.18))
	_bouton = _rond(RAYON * 0.9, Color(1, 1, 1, 0.45))
	add_child(_fond)
	add_child(_bouton)
	zone = Control.new()
	zone.set_anchors_preset(Control.PRESET_FULL_RECT)
	zone.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(zone)
	_sauter = bouton_rond("Sauter", 140, Vector2(-108, -108), func() -> void: _saut_a = Time.get_ticks_msec())
	_action = bouton_rond("Action", 164, Vector2(-276, -120), func() -> void: action_demandee.emit())
	_action.visible = false   # tant que l'histoire n'est pas prête, il n'y a rien à faire
	# Ce qu'on peut faire ici, en toutes lettres, au-dessus des deux ronds.
	_etiquettes = VBoxContainer.new()
	_coin(_etiquettes, 1.0, 1.0, Rect2(-420, -400, 382, 186))
	_etiquettes.alignment = BoxContainer.ALIGNMENT_END
	_etiquettes.add_theme_constant_override("separation", 10)
	_etiquettes.mouse_filter = Control.MOUSE_FILTER_IGNORE
	zone.add_child(_etiquettes)
	rangee = HBoxContainer.new()
	_coin(rangee, 1.0, 0.0, Rect2(-700, 104, 670, 62))
	rangee.alignment = BoxContainer.ALIGNMENT_END
	rangee.add_theme_constant_override("separation", 10)
	rangee.mouse_filter = Control.MOUSE_FILTER_IGNORE
	zone.add_child(rangee)
	bouton_barre("Menu", basculer_menu, 0)
	_menu = GridContainer.new()
	_menu.columns = 2
	_coin(_menu, 1.0, 0.0, Rect2(-470, 178, 440, 200))
	_menu.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_menu.add_theme_constant_override("h_separation", 10)
	_menu.add_theme_constant_override("v_separation", 10)
	_menu.visible = false
	zone.add_child(_menu)
	for outil in [["Lieu suivant", lieu_suivant_demande], ["Caméra libre", camera_libre_demandee], ["Ambiance", ambiance_demandee],
			["Noms des lieux", noms_demandes], ["Son", son_demande]]:
		var b := _bouton_texte(outil[0], func() -> void: (outil[1] as Signal).emit())
		b.custom_minimum_size = Vector2(215, 62)
		_menu.add_child(b)
	# Dans la case qui reste : de quoi dire quelle version on est en train d'essayer.
	var version := Label.new()
	version.text = "Version %s" % ProjectSettings.get_setting("application/config/version", "?")
	version.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	version.add_theme_font_size_override("font_size", 22)
	version.add_theme_color_override("font_outline_color", Color(0.15, 0.1, 0.25))
	version.add_theme_constant_override("outline_size", 8)
	_menu.add_child(version)
	_mesurer()
	relacher()


# --- Fabrique de boutons --------------------------------------------------------------------

## Un gros bouton rond, dont le milieu est compté depuis le coin en bas à droite. Il part dès que
## le doigt se pose, sans attendre qu'il se lève.
func bouton_rond(texte: String, diametre: float, milieu: Vector2, action: Callable) -> Button:
	var b := _bouton_texte(texte, action)
	b.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS
	_coin(b, 1.0, 1.0, Rect2(milieu - Vector2.ONE * diametre / 2.0, Vector2.ONE * diametre))
	b.set_meta("rayon", diametre / 2.0)
	habiller(b)
	zone.add_child(b)
	return b


## Un bouton de la rangée du haut ; `rang` se compte depuis la droite.
func bouton_barre(texte: String, action: Callable, rang: int) -> Button:
	var b := _bouton_texte(texte, action)
	b.custom_minimum_size = Vector2(112, 62)
	b.set_meta("rang", rang)
	var avant := rangee.get_children().filter(func(v: Node) -> bool: return int(v.get_meta("rang")) > rang).size()
	rangee.add_child(b)
	rangee.move_child(b, avant)
	return b


## Une étiquette au-dessus des ronds, pour dire l'action en toutes lettres. On peut aussi la toucher.
func bouton_etiquette(action: Callable) -> Button:
	var b := _bouton_texte("", action)
	b.custom_minimum_size = Vector2(0, 66)
	b.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	b.visible = false
	_etiquettes.add_child(b)
	return b


func _bouton_texte(texte: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = texte
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 26)
	b.pressed.connect(action)
	habiller(b)
	return b


## Les couleurs d'un bouton du téléphone : sombre et léger, ou doré quand il y a quelque chose à faire.
static func habiller(b: Button, allume := false, teinte := OR) -> void:
	var rayon := int(b.get_meta("rayon", 16.0))
	for cas in ["normal", "hover", "pressed", "disabled"]:
		var s := StyleBoxFlat.new()
		s.bg_color = Color(teinte, 0.94) if allume else Color(NUIT, 0.58)
		s.border_color = Color(1.0, 0.95, 0.80, 0.95) if allume else Color(1, 1, 1, 0.42)
		if cas == "pressed":
			s.bg_color = Color(1.0, 0.92, 0.62, 0.96) if allume else Color(0.32, 0.24, 0.52, 0.85)
		s.set_border_width_all(4 if allume else 3)
		s.set_corner_radius_all(rayon)
		s.corner_detail = 14
		s.content_margin_left = 14
		s.content_margin_right = 14
		b.add_theme_stylebox_override(cas, s)
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	for cas in ["font_color", "font_hover_color", "font_pressed_color"]:
		b.add_theme_color_override(cas, NUIT if allume else Color.WHITE)


static func _coin(c: Control, x: float, y: float, r: Rect2) -> void:
	c.anchor_left = x
	c.anchor_right = x
	c.anchor_top = y
	c.anchor_bottom = y
	c.offset_left = r.position.x
	c.offset_top = r.position.y
	c.offset_right = r.end.x
	c.offset_bottom = r.end.y


func _rond(taille: float, c: Color) -> Panel:
	var p := Panel.new()
	var style := StyleBoxFlat.new()
	style.bg_color = c
	style.set_corner_radius_all(int(taille / 2))
	style.corner_detail = 14
	style.border_color = Color(0.2, 0.15, 0.35, 0.6)
	style.set_border_width_all(3)
	p.add_theme_stylebox_override("panel", style)
	p.size = Vector2(taille, taille)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return p


# --- L'action du moment ---------------------------------------------------------------------

## Dit ce que ferait « Action » (« parler à Pixel »), ou rien. `frappe` : les poings ou la lame
## sont sortis, un autre bouton prend sa place.
func proposer(action: String, frappe := false) -> void:
	_action.visible = not frappe
	_etiquettes.visible = not _menu.visible
	_etiquettes.offset_right = -196.0 if frappe else -38.0   # « Parer » est au-dessus de « Sauter »
	_etiquettes.offset_left = _etiquettes.offset_right - 382.0
	if action == _propose:
		return
	_propose = action
	_action.text = verbe(action) if action != "" else "Action"
	habiller(_action, action != "")


## « parler à Pixel » : « Parler ». « se cacher dans le massif » : « Se cacher ».
static func verbe(action: String) -> String:
	if RACCOURCIS.has(action):
		return RACCOURCIS[action]
	var mots := action.split(" ", false)
	if mots.is_empty():
		return ""
	var v := mots[0]
	if v == "se" and mots.size() > 1:
		v += " " + mots[1]
	return v[0].to_upper() + v.substr(1)


func basculer_menu() -> void:
	_menu.visible = not _menu.visible


## Referme le menu ; faux s'il ne l'était pas déjà.
func fermer_menu() -> bool:
	var ouvert := _menu.visible
	_menu.visible = false
	return ouvert


## Première partie : deux mots posés sur l'écran, qui s'effacent tout seuls.
func montrer_aide() -> void:
	var haut := get_viewport().get_visible_rect().size.y
	for a in [["Marcher", 0.0, Rect2(60, -332, 240, 40)], ["Glisser le doigt pour regarder", 0.5, Rect2(-60, -haut * 0.66, 480, 40)]]:
		var l := Label.new()
		l.text = a[0]
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.add_theme_font_size_override("font_size", 26)
		l.add_theme_color_override("font_outline_color", Color(0.15, 0.1, 0.25))
		l.add_theme_constant_override("outline_size", 8)
		_coin(l, a[1], 1.0, a[2])
		zone.add_child(l)
		var tw := l.create_tween()
		tw.tween_interval(11.0)
		tw.tween_property(l, "modulate:a", 0.0, 1.5)
		tw.tween_callback(l.queue_free)


# --- Les doigts -----------------------------------------------------------------------------

## Les boutons sont servis les premiers : n'arrivent ici que les doigts posés à côté.
func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventScreenTouch:
		if event.pressed:
			if not _voyage and event.position.x < get_viewport().get_visible_rect().size.x * 0.45 and _doigt_joystick == -1:
				_doigt_joystick = event.index
				_centre = event.position
				_dir = Vector2.ZERO
				_placer(event.position)
				_eclat(1.0)
			elif event.position.x >= get_viewport().get_visible_rect().size.x * 0.45 and _doigt_regard == -1:
				_doigt_regard = event.index
				_menu.visible = false
		elif event.index == _doigt_joystick:
			_reposer()
		elif event.index == _doigt_regard:
			_doigt_regard = -1
	elif event is InputEventScreenDrag:
		if event.index == _doigt_joystick:
			var d: Vector2 = event.position - _centre
			_dir = d.limit_length(RAYON) / RAYON
			_placer(_centre + d.limit_length(RAYON))
		elif event.index == _doigt_regard:
			_regard += event.relative


## Lâche tout : l'écran a été caché, ou le téléphone est passé à autre chose.
func relacher() -> void:
	_doigt_regard = -1
	_regard = Vector2.ZERO
	_saut_a = -100000
	_reposer()


## Le joystick au repos attend, à peine visible, en bas à gauche.
func _reposer() -> void:
	_doigt_joystick = -1
	_dir = Vector2.ZERO
	_centre = Vector2(zone.offset_left + 180.0, get_viewport().get_visible_rect().size.y - 175.0)
	_placer(_centre)
	_eclat(0.5)


func _eclat(force_du_trait: float) -> void:
	_fond.modulate.a = force_du_trait
	_bouton.modulate.a = force_du_trait


func _placer(p: Vector2) -> void:
	_fond.position = _centre - _fond.size / 2
	_bouton.position = p - _bouton.size / 2


## Montre ou cache tout ; caché, plus aucun doigt ne compte.
func montrer(oui: bool) -> void:
	if visible == oui:
		return
	visible = oui
	_menu.visible = false
	relacher()


## Dans un bus, un tram ou un taxi, tout l'écran sert à regarder : le joystick et « Sauter » s'en vont.
func voyager(oui: bool) -> void:
	if oui == _voyage:
		return
	_voyage = oui
	for c in [_fond, _bouton, _sauter]:
		(c as Control).visible = not oui
	relacher()


func _process(_delta: float) -> void:
	# L'écran peut tourner d'un demi-tour sans changer de taille : le trou de la caméra change de côté.
	if Time.get_ticks_msec() > _prochaine_mesure:
		_mesurer()


func _mesurer() -> void:
	_prochaine_mesure = Time.get_ticks_msec() + 1000
	var m := marges()
	if zone.offset_left != m.x or zone.offset_right != -m.y:
		ecarter(m)


## Laisse libre cette largeur à gauche (x) et à droite (y).
func ecarter(m: Vector2) -> void:
	zone.offset_left = m.x
	zone.offset_right = -m.y
	marges_changees.emit(m.x, m.y)
	if _doigt_joystick == -1:
		_reposer()


## Largeur à laisser libre à gauche et à droite (trou de la caméra), dans les mesures du jeu.
static func marges() -> Vector2:
	if not OS.has_feature("mobile"):
		return Vector2.ZERO
	var ecran := Vector2(DisplayServer.screen_get_size())
	var sur := Rect2(DisplayServer.get_display_safe_area())
	var arbre := Engine.get_main_loop() as SceneTree
	if ecran.x < 1.0 or sur.size.x < ecran.x * 0.5 or arbre == null:
		return Vector2.ZERO
	var echelle := arbre.root.get_visible_rect().size.x / ecran.x
	return Vector2(maxf(sur.position.x, 0.0), maxf(ecran.x - sur.end.x, 0.0)) * echelle


func direction() -> Vector2:
	return _dir


func prendre_regard() -> Vector2:
	var r := _regard
	_regard = Vector2.ZERO
	return r


## Devant un mur, « Sauter » devient « Grimper » ; accroché, « Lâcher ».
func nommer_saut(action: String) -> void:
	var texte := verbe(action) if action != "" else "Sauter"
	if _sauter.text != texte:
		_sauter.text = texte
		habiller(_sauter, action == "grimper")


func prendre_saut() -> bool:
	var s := Time.get_ticks_msec() - _saut_a < SAUT_VALABLE
	_saut_a = -100000
	return s
