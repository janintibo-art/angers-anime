extends CanvasLayer
## Commandes tactiles pour la version Android : joystick à gauche,
## glisser à droite pour regarder, boutons Sauter / Caméra libre / Lieu suivant.

signal camera_libre_demandee
signal lieu_suivant_demande
signal ambiance_demandee

const RAYON := 110.0

var _doigt_joystick := -1
var _centre := Vector2.ZERO
var _dir := Vector2.ZERO
var _doigt_regard := -1
var _regard := Vector2.ZERO
var _saut := false
var _fond: Panel
var _bouton: Panel


func _ready() -> void:
	layer = 10
	_fond = _rond(RAYON * 2, Color(1, 1, 1, 0.18))
	_bouton = _rond(RAYON * 0.9, Color(1, 1, 1, 0.45))
	_fond.visible = false
	_bouton.visible = false
	add_child(_fond)
	add_child(_bouton)
	var boite := VBoxContainer.new()
	boite.anchor_left = 1.0
	boite.anchor_right = 1.0
	boite.anchor_top = 1.0
	boite.anchor_bottom = 1.0
	boite.offset_left = -260
	boite.offset_right = -30
	# Quatre boutons de 86 et trois espaces de 14 : la colonne grandit vers le haut, sinon
	# « Sauter » sortait par le bas de l'écran.
	boite.offset_top = -416
	boite.offset_bottom = -30
	boite.grow_vertical = Control.GROW_DIRECTION_BEGIN
	boite.add_theme_constant_override("separation", 14)
	add_child(boite)
	boite.add_child(_bouton_texte("Lieu suivant", func(): lieu_suivant_demande.emit()))
	boite.add_child(_bouton_texte("Caméra libre", func(): camera_libre_demandee.emit()))
	boite.add_child(_bouton_texte("Ambiance", func(): ambiance_demandee.emit()))
	boite.add_child(_bouton_texte("Sauter", func(): _saut = true))


func _rond(taille: float, c: Color) -> Panel:
	var p := Panel.new()
	var style := StyleBoxFlat.new()
	style.bg_color = c
	style.set_corner_radius_all(int(taille / 2))
	style.border_color = Color(0.2, 0.15, 0.35, 0.6)
	style.set_border_width_all(3)
	p.add_theme_stylebox_override("panel", style)
	p.size = Vector2(taille, taille)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return p


func _bouton_texte(texte: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = texte
	b.custom_minimum_size = Vector2(230, 86)
	b.add_theme_font_size_override("font_size", 30)
	b.pressed.connect(action)
	return b


func _input(event: InputEvent) -> void:
	var largeur := get_viewport().get_visible_rect().size.x
	if event is InputEventScreenTouch:
		if event.pressed:
			if event.position.x < largeur * 0.45 and _doigt_joystick == -1:
				_doigt_joystick = event.index
				_centre = event.position
				_dir = Vector2.ZERO
				_placer(event.position)
				_fond.visible = true
				_bouton.visible = true
			elif event.position.x >= largeur * 0.45 and _doigt_regard == -1:
				_doigt_regard = event.index
		else:
			if event.index == _doigt_joystick:
				_doigt_joystick = -1
				_dir = Vector2.ZERO
				_fond.visible = false
				_bouton.visible = false
			elif event.index == _doigt_regard:
				_doigt_regard = -1
	elif event is InputEventScreenDrag:
		if event.index == _doigt_joystick:
			var d: Vector2 = event.position - _centre
			_dir = d.limit_length(RAYON) / RAYON
			_placer(_centre + d.limit_length(RAYON))
		elif event.index == _doigt_regard:
			_regard += event.relative


func _placer(p: Vector2) -> void:
	_fond.position = _centre - _fond.size / 2
	_bouton.position = p - _bouton.size / 2


func direction() -> Vector2:
	return _dir


func prendre_regard() -> Vector2:
	var r := _regard
	_regard = Vector2.ZERO
	return r


func prendre_saut() -> bool:
	var s := _saut
	_saut = false
	return s
