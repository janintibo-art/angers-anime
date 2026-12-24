extends RefCounted
## Les fournitures du menu du roi et de l'écran-titre : boutons, textes, colonnes, cartes, tous de la même main.
## Les couleurs, les cadres et les dessins viennent d'apparence.gd.

const Apparence := preload("res://scripts/apparence.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const SEPIA := Color("6b5a52")


## La hauteur d'un bouton : assez grande pour un pouce sur un téléphone.
static func haut() -> float:
	return 60.0 if Tactile.actif() else 46.0


static func bouton(texte: String, action: Callable, dessin := "", sorte := "") -> Button:
	var b := Button.new()
	b.text = texte
	b.theme_type_variation = sorte
	b.custom_minimum_size = Vector2(haut(), haut())
	b.add_theme_font_size_override("font_size", 21)
	if dessin != "":
		b.icon = Apparence.objet(dessin)
		b.add_theme_constant_override("icon_max_width", int(haut() * 0.66))
	if action.is_valid():
		b.pressed.connect(action)
	focaliser(b)
	return b


## Le bouton se choisit aussi au clavier et à la manette : un cadre d'or montre lequel.
static func focaliser(b: Control) -> void:
	b.focus_mode = Control.FOCUS_ALL
	var s := StyleBoxFlat.new()
	s.draw_center = false
	s.border_color = Color("f2a93b")
	s.set_border_width_all(3)
	s.set_corner_radius_all(9)
	s.set_expand_margin_all(4.0)
	b.add_theme_stylebox_override("focus", s)


static func texte(t: String, taille := 21, teinte := Apparence.ENCRE, coupe := true) -> Label:
	var l := Label.new()
	l.theme_type_variation = "Encre"
	l.text = t
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_color", teinte)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if coupe:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


static func titre(t: String, taille := 30, teinte := Apparence.BORDEAUX, coupe := true) -> Label:
	var l := texte(t, taille, teinte, coupe)
	Apparence.en_titre(l, taille, teinte)
	return l


## Sur une seule ligne, coupé par des points de suspension s'il manque de place.
static func court(l: Label) -> Label:
	l.autowrap_mode = TextServer.AUTOWRAP_OFF      # sans clip_text, qui rognait l'accent des capitales
	l.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	return l


static func image(quoi: Texture2D, cote: float) -> TextureRect:
	var t := Apparence.vignette("lys", cote)
	t.texture = quoi
	return t


static func colonne(ecart := 8) -> VBoxContainer:
	var c := VBoxContainer.new()
	c.add_theme_constant_override("separation", ecart)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


static func rangee(ecart := 10) -> HBoxContainer:
	var c := HBoxContainer.new()
	c.add_theme_constant_override("separation", ecart)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


## Prend toute la largeur (et la hauteur) qui reste.
static func large(c: Control, part := 1.0) -> Control:
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.size_flags_stretch_ratio = part
	return c


static func plein(c: Control, part := 1.0) -> Control:
	c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return large(c, part)


## Ce qui dépasse se fait défiler, au doigt, à la molette ou en choisissant un bouton plus bas. La marge garde les cadres
## loin de la barre, et laisse paraître celui du bouton choisi.
static func defile(contenu: Control) -> ScrollContainer:
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.follow_focus = true
	s.scroll_deadzone = 12
	plein(s)
	var m := MarginContainer.new()
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for cote in ["left", "top", "right", "bottom"]:
		m.add_theme_constant_override("margin_" + cote, 14 if cote == "right" else 4)
	large(m)
	m.add_child(contenu)
	s.add_child(m)
	return s


## « Place du Ralliement · aujourd'hui, 5 h 41 » : on passe à la ligne entre deux morceaux, jamais au milieu d'une heure.
static func enfilade(morceaux: Array) -> String:
	return "  ·  ".join(morceaux.map(func(m: String) -> String: return m.replace(" ", "\u00a0")))


static func vider(n: Node) -> void:
	for e in n.get_children():
		n.remove_child(e)
		e.queue_free()


## Une carte de papier plus clair, cernée d'or : une fiche, un cadre d'image.
static func fiche(marge := Vector2(16, 12), nom := "reponse") -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Apparence.cadre(nom, 14.0, marge))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return p


## Un bouton-carte, choisi ou non. Laisse le doigt faire défiler la liste où il se trouve.
static func carton(choisi := false) -> Button:
	var b := Button.new()
	b.theme_type_variation = "Reponse"
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	focaliser(b)
	choisir(b, choisi)
	return b


static func choisir(b: Button, choisi: bool) -> void:
	for cas in ["normal", "hover", "pressed", "disabled"]:
		b.add_theme_stylebox_override(cas, Apparence.cadre("reponse_choisie" if choisi or cas == "pressed" else "reponse", 14.0, Vector2(10, 8)))


## Pose `c` dans tout l'intérieur de `dans`, à cette marge des bords.
static func remplir(dans: Control, c: Control, marge := 0.0) -> Control:
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, marge)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dans.add_child(c)
	return c


## Majuscule au premier mot.
static func phrase(t: String) -> String:
	return t.substr(0, 1).to_upper() + t.substr(1)
