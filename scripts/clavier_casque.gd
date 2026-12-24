extends PanelContainer
## Un clavier à pointer : avec un casque sur les yeux, on ne trouve pas les vraies touches. Il écrit dans le champ qu'on lui confie, et
## s'en va avec lui.

const Casque := preload("res://scripts/casque.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
const RANGS := ["azertyuiop", "qsdfghjklm", "wxcvbn'-"]
const TOUCHE := Vector2(54, 50)

var _champ: LineEdit


## Le pose au bas de ce cadre, s'il y a un casque.
static func poser(champ: LineEdit, cadre: Container) -> void:
	if not Casque.actif():
		return
	var c := new()
	c.name = "Clavier"
	c._champ = champ
	cadre.add_child(c)
	champ.tree_exiting.connect(c.queue_free)


func _ready() -> void:
	add_theme_stylebox_override("panel", Apparence.cadre("reponse", 14.0, Vector2(12, 10)))
	size_flags_horizontal = SIZE_SHRINK_CENTER
	size_flags_vertical = SIZE_SHRINK_END
	var rangs := Papeterie.colonne(6)
	add_child(rangs)
	for lettres: String in RANGS:
		var r := Papeterie.rangee(6)
		r.alignment = BoxContainer.ALIGNMENT_CENTER
		rangs.add_child(r)
		for l in lettres:
			r.add_child(_touche(l.to_upper(), _ecrire.bind(l)))
	var bas := Papeterie.rangee(6)
	rangs.add_child(bas)
	bas.add_child(Papeterie.large(_touche("Espace", _ecrire.bind(" ")), 2.0))
	bas.add_child(Papeterie.large(_touche("Effacer", _effacer)))


## Le champ garde la main : une touche pointée ne la lui prend pas.
func _touche(mot: String, action: Callable) -> Button:
	var b := Papeterie.bouton(mot, action, "", "Reponse")
	b.custom_minimum_size = TOUCHE
	b.alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.focus_mode = Control.FOCUS_NONE
	return b


func _ecrire(l: String) -> void:
	_champ.insert_text_at_caret(l)
	_champ.text_changed.emit(_champ.text)


func _effacer() -> void:
	if _champ.caret_column > 0:
		_champ.delete_text(_champ.caret_column - 1, _champ.caret_column)
		_champ.text_changed.emit(_champ.text)
