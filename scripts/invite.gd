extends PanelContainer
## Ce qu'on peut faire ici : la touche dessinée, et l'action en toutes lettres, sur un voile discret.

const Apparence := preload("res://scripts/apparence.gd")
const Casque := preload("res://scripts/casque.gd")

var _touche: Label
var _action: Label


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", Apparence.voile("centre", Vector2(70, 8)))
	anchor_left = 0.5
	anchor_right = 0.5
	grow_horizontal = Control.GROW_DIRECTION_BOTH
	var ligne := HBoxContainer.new()
	ligne.add_theme_constant_override("separation", 12)
	ligne.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(ligne)
	_touche = Apparence.touche("", 22)
	ligne.add_child(_touche)
	_action = Label.new()
	Apparence.sur_l_image(_action, 25)
	ligne.add_child(_action)
	visible = false


## « E : parler à Pixel » ; vide, l'invite s'en va.
func dire(phrase: String) -> void:
	visible = phrase != ""
	if not visible:
		return
	var m := phrase.split(" : ", true, 1)
	_touche.text = Casque.dire(m[0])
	_action.text = m[1][0].to_upper() + m[1].substr(1)
