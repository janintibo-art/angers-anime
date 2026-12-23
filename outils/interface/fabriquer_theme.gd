extends SceneTree
## Fabrique le thème commun du jeu : interface/theme.tres.
## Usage : godot --headless --path . -s outils/interface/fabriquer_theme.gd
## Il est déclaré dans project.godot (gui/theme/custom) : tout ce qui n'est pas habillé à part le prend.

const Apparence := preload("res://scripts/apparence.gd")


func _init() -> void:
	var t := Theme.new()
	t.default_font = _police("res://interface/AlegreyaSans-Medium.ttf")
	t.default_font_size = 22
	var gras := _police("res://interface/AlegreyaSans-Bold.ttf")
	# Boutons : bordeaux et or. Leurs variantes servent aux réponses des dialogues.
	_bouton(t, "Button", ["bouton", "bouton_survol", "bouton_appuye", "bouton_gris"], [Apparence.CREME, Color.WHITE, Apparence.OR_CLAIR, Color("d8d2cc")], gras)
	_bouton(t, "Reponse", ["reponse", "reponse_choisie", "reponse_choisie", "bouton_gris"], [Apparence.ENCRE, Color("5a1424"), Color("5a1424"), Color("d8d2cc")], gras)
	_bouton(t, "ReponseRoi", ["reponse_roi", "reponse_roi_choisie", "reponse_roi_choisie", "bouton_gris"], [Apparence.CREME, Apparence.OR_CLAIR, Apparence.OR_CLAIR, Color("d8d2cc")], gras)
	t.set_type_variation("Reponse", "Button")
	t.set_type_variation("ReponseRoi", "Button")
	# Panneaux.
	t.set_stylebox("panel", "PanelContainer", Apparence.parchemin())
	t.set_stylebox("panel", "PanneauRoi", Apparence.cartouche())
	t.set_type_variation("PanneauRoi", "PanelContainer")
	t.set_stylebox("panel", "PanneauBulle", Apparence.bulle())
	t.set_type_variation("PanneauBulle", "PanelContainer")
	# Textes : crème par défaut (ils sont le plus souvent sur l'image), encre sur le parchemin.
	t.set_color("font_color", "Label", Apparence.CREME)
	t.set_color("font_color", "Encre", Apparence.ENCRE)
	t.set_type_variation("Encre", "Label")
	t.set_font("font", "Titre", Apparence.TITRE)
	t.set_font_size("font_size", "Titre", 34)
	t.set_color("font_color", "Titre", Apparence.BORDEAUX)
	t.set_type_variation("Titre", "Label")
	t.set_font("normal_font", "RichTextLabel", t.default_font)
	t.set_font("bold_font", "RichTextLabel", gras)
	t.set_font_size("normal_font_size", "RichTextLabel", 22)
	t.set_font_size("bold_font_size", "RichTextLabel", 22)
	t.set_color("default_color", "RichTextLabel", Apparence.ENCRE)
	# Jauges.
	t.set_stylebox("background", "ProgressBar", Apparence.cadre("jauge", 10.0, Vector2(4, 4)))
	t.set_stylebox("fill", "ProgressBar", Apparence.cadre("jauge_pleine", 10.0, Vector2.ZERO))
	# Un champ à remplir : une bande de papier, l'encre du reste.
	t.set_stylebox("normal", "LineEdit", Apparence.cadre("reponse", 14.0, Vector2(18, 8)))
	t.set_stylebox("read_only", "LineEdit", Apparence.cadre("reponse", 14.0, Vector2(18, 8)))
	t.set_stylebox("focus", "LineEdit", StyleBoxEmpty.new())
	t.set_color("font_color", "LineEdit", Apparence.ENCRE)
	t.set_color("font_placeholder_color", "LineEdit", Color("8a7768"))
	t.set_color("caret_color", "LineEdit", Apparence.BORDEAUX)
	t.set_color("selection_color", "LineEdit", Color(Apparence.OR, 0.55))
	for cas in ["", "_pressed"]:
		t.set_color("clear_button_color" + cas, "LineEdit", Apparence.BORDEAUX)
	# Barres de défilement et curseurs : une tige, une poignée.
	for sorte in ["VScrollBar", "HScrollBar"]:
		t.set_stylebox("scroll", sorte, _plat(Color(Apparence.ENCRE, 0.16), 5, 5.0))
		t.set_stylebox("grabber", sorte, _plat(Color(Apparence.BORDEAUX, 0.75), 5, 5.0))
		t.set_stylebox("grabber_highlight", sorte, _plat(Apparence.BORDEAUX, 5, 5.0))
		t.set_stylebox("grabber_pressed", sorte, _plat(Apparence.BORDEAUX, 5, 5.0))
	var tige := _plat(Color(Apparence.ENCRE, 0.30), 4, 4.0)
	t.set_stylebox("slider", "HSlider", tige)
	t.set_stylebox("grabber_area", "HSlider", _plat(Apparence.BORDEAUX, 4, 4.0))
	t.set_stylebox("grabber_area_highlight", "HSlider", _plat(Color("a03c4a"), 4, 4.0))
	var err := ResourceSaver.save(t, "res://interface/theme.tres")
	print("interface/theme.tres : ", error_string(err))
	quit(0 if err == OK else 1)


## Chiffres alignés (« 1472 » de la même hauteur que les capitales) : on lit mieux une somme ou une distance.
func _police(chemin: String) -> FontVariation:
	var f := FontVariation.new()
	f.base_font = load(chemin)
	f.opentype_features = {TextServerManager.get_primary_interface().name_to_tag("lnum"): 1}
	f.spacing_space = 2      # les mots d'Alegreya se touchent presque aux petites tailles
	return f


func _bouton(t: Theme, sorte: String, images: Array, encres: Array, police: Font) -> void:
	for i in 4:
		var cas: String = ["normal", "hover", "pressed", "disabled"][i]
		t.set_stylebox(cas, sorte, Apparence.cadre(images[i], 20.0, Vector2(20, 8), 3.0))
		t.set_color(["font_color", "font_hover_color", "font_pressed_color", "font_disabled_color"][i], sorte, encres[i])
	t.set_stylebox("focus", sorte, StyleBoxEmpty.new())
	t.set_color("font_focus_color", sorte, encres[0])
	t.set_color("font_hover_pressed_color", sorte, encres[2])
	t.set_font("font", sorte, police)
	t.set_font_size("font_size", sorte, 22)


func _plat(c: Color, rayon: int, marge: float) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(rayon)
	s.set_content_margin_all(marge)
	return s
