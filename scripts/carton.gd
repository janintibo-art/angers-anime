extends CanvasLayer
## Le carton d'invitation, écrit de la main de celui qui invite (outils/logis/cartons.py). On le lit, on se fait mener à sa
## porte, ou on le range dans le livre du roi, page « Gens », d'où il ressort quand on veut.

const Papeterie := preload("res://scripts/papeterie.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Sons := preload("res://scripts/sons.gd")
const DOSSIER := "res://interface/cartons/%s.png"
const TAILLE := Vector2(648, 415)

signal guider(maison: String)
signal range

var _maison := ""
var _carton: TextureRect
var _adresse: Label
var _boutons: HBoxContainer
var _souris := Input.MOUSE_MODE_VISIBLE


func _init() -> void:
	layer = 32
	visible = false


func _ready() -> void:
	var fond := ColorRect.new()
	fond.color = Color(0.06, 0.04, 0.12, 0.62)
	fond.set_anchors_preset(Control.PRESET_FULL_RECT)
	fond.gui_input.connect(func(e: InputEvent) -> void:
		if (e is InputEventMouseButton or e is InputEventScreenTouch) and e.is_pressed():
			fermer())
	add_child(fond)
	var v := Papeterie.colonne(16)
	v.set_anchors_preset(Control.PRESET_CENTER)
	v.grow_horizontal = Control.GROW_DIRECTION_BOTH
	v.grow_vertical = Control.GROW_DIRECTION_BOTH
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(v)
	_carton = TextureRect.new()
	_carton.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_carton.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_carton.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_carton.custom_minimum_size = TAILLE
	_carton.pivot_offset = TAILLE * 0.5
	_carton.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_carton.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(_carton)
	_adresse = Papeterie.texte("", 21, Apparence.CREME)
	_adresse.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_adresse.custom_minimum_size.x = 760.0
	v.add_child(_adresse)
	_boutons = Papeterie.rangee(18)
	_boutons.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_child(_boutons)
	for b in [["Me guider", _guider, "pelote"], ["Ranger le carton", fermer, ""]]:
		var bouton := Papeterie.bouton(b[0], b[1], b[2])
		bouton.custom_minimum_size.x = 230.0
		_boutons.add_child(bouton)


## `adresse` : ce que le narrateur ajoute au dos du carton.
func montrer(maison: String, adresse: String) -> void:
	_maison = maison
	_carton.texture = load(DOSSIER % maison)
	_adresse.text = adresse
	visible = true
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	(_boutons.get_child(0) as Button).grab_focus()
	Sons.jouer("papier", -4.0)
	_carton.rotation = -0.22
	_carton.scale = Vector2.ONE * 0.7
	var tw := create_tween().set_parallel().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(_carton, "rotation", -0.025, 0.45)
	tw.tween_property(_carton, "scale", Vector2.ONE, 0.45)


func _guider() -> void:
	guider.emit(_maison)
	fermer()


func fermer() -> void:
	if not visible:
		return
	visible = false
	if not OS.has_feature("mobile"):
		Input.mouse_mode = _souris
	range.emit()


func _input(event: InputEvent) -> void:
	if visible and event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		fermer()
