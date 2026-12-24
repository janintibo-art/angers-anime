extends RefCounted
## L'habit de l'interface : couleurs, polices, cadres peints et icônes, les mêmes partout.
##
## Le thème commun (interface/theme.tres, fabriqué par outils/interface/fabriquer_theme.gd) vaut pour tout
## le jeu : boutons, panneaux, barres, texte. Ici, ce qu'il faut pour les cas à part.

const OR := Color("c9a860")
const OR_CLAIR := Color("f6dc96")
const BORDEAUX := Color("7d2533")
const ENCRE := Color("2b2440")
const ARDOISE := Color("39465d")
const CREME := Color("fdf6e3")
const VERT := Color("3f6b3a")
const TITRE := preload("res://interface/Almendra-Bold.ttf")
const CADRE := preload("res://scripts/cadre_peint.gd")
const Casque := preload("res://scripts/casque.gd")
const ICONES := preload("res://interface/icones.png")
## L'ordre des dessins dans interface/icones.png (cinq par rangée).
const RANGS := ["lys", "pain", "energie", "bourse", "sac", "journal", "reglages", "photo", "oeil", "epee", "parler", "main", "fleche",
	"exclamation", "tram", "couronne", "maison", "pluie", "coche", "squat"]
const COTE := 128
## Les objets du sac, les sceaux et les lieux de la carte (outils/interface/dessiner_objets.py), et les drôleries des
## marges (droleries.py), et ce qui se ramasse dans la rue (outils/squats/vignettes.py). Lourdes : elles ne se chargent
## qu'au premier menu ouvert.
const PLANCHES := {"objets": "res://interface/objets", "droleries": "res://interface/droleries", "trouvailles": "res://interface/trouvailles"}

static var _planches := {}


static func icone(nom: String) -> AtlasTexture:
	var a := AtlasTexture.new()
	a.atlas = ICONES
	var i := maxi(RANGS.find(nom), 0)
	a.region = Rect2(COTE * (i % 5), COTE * (i / 5), COTE, COTE)
	return a


## Un cadre peint : son image, l'épaisseur de son bord, et la place laissée autour du texte.
static func cadre(nom: String, bord: float, marge: Vector2, deborde := 0.0, repete := false) -> StyleBox:
	var s := CADRE.new()
	s.image = load("res://interface/%s.png" % nom)
	s.bord = bord
	s.deborde = deborde
	s.repete = repete
	s.content_margin_left = marge.x
	s.content_margin_right = marge.x
	s.content_margin_top = marge.y
	s.content_margin_bottom = marge.y
	return s


static func parchemin(marge := Vector2(44, 38)) -> StyleBox:
	return cadre("parchemin", 48.0, marge, 6.0, true)


static func cartouche(marge := Vector2(34, 24)) -> StyleBox:
	return cadre("cartouche", 48.0, marge, 4.0, true)


static func bulle(marge := Vector2(32, 22)) -> StyleBox:
	return cadre("bulle", 48.0, marge, 6.0, true)


## Le fond discret d'un texte posé sur l'image : « droit », « gauche » ou « centre ».
static func voile(cote: String, marge := Vector2(24, 12), force := 0.62) -> StyleBox:
	var s := cadre("voile_" + cote, 0.0, marge)
	s.set("teinte", Color(1, 1, 1, force))
	return s


## Un petit panneau au milieu, en haut de l'image, sur son voile sombre ; son contenu va dans la colonne du dedans.
static func en_haut(haut: float) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", voile("centre", Vector2(80, 8), 0.72))
	p.anchor_left = 0.5
	p.anchor_right = 0.5
	p.offset_top = haut
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var dedans := VBoxContainer.new()
	dedans.add_theme_constant_override("separation", 4)
	dedans.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(dedans)
	return p


## Habille un texte en titre : la police des livres d'heures.
static func en_titre(l: Control, taille: int, couleur := BORDEAUX) -> void:
	var police := "normal_font" if l is RichTextLabel else "font"
	l.add_theme_font_override(police, TITRE)
	l.add_theme_font_size_override("normal_font_size" if l is RichTextLabel else "font_size", taille)
	l.add_theme_color_override("default_color" if l is RichTextLabel else "font_color", couleur)


## Un texte posé sur l'image du jeu : clair, avec un liseré d'encre, lisible de jour comme de nuit.
static func sur_l_image(l: Label, taille: int, couleur := CREME) -> void:
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_color", couleur)
	l.add_theme_color_override("font_outline_color", Color(ENCRE, 0.92))
	l.add_theme_constant_override("outline_size", 7)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE


## Une petite image de l'atlas, à la taille voulue.
static func vignette(nom: String, cote: float) -> TextureRect:
	var t := TextureRect.new()
	t.texture = icone(nom)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.custom_minimum_size = Vector2(cote, cote)
	t.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t


## Un dessin d'une planche à la plume ; à défaut l'icône de ce nom, sinon « inconnu ».
static func objet(nom: String, planche := "objets") -> AtlasTexture:
	if not _planches.has(planche):
		var lu: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PLANCHES[planche] + ".json"))
		_planches[planche] = [load(PLANCHES[planche] + ".png"), lu["noms"], int(lu["colonnes"]), float(lu["case"])]
	var p: Array = _planches[planche]
	var i: int = p[1].find(nom)
	if i < 0 and RANGS.has(nom):
		return icone(nom)
	if i < 0:
		i = maxi(p[1].find("inconnu"), 0)
	var a := AtlasTexture.new()
	a.atlas = p[0]
	a.region = Rect2(p[3] * (i % p[2]), p[3] * (i / p[2]), p[3], p[3])
	return a


static func vignette_objet(nom: String, cote: float) -> TextureRect:
	var t := vignette("lys", cote)
	t.texture = objet(nom)
	return t


## Une touche de clavier dessinée, avec sa lettre ou son nom ; dans le casque, le bouton qui la remplace.
static func touche(nom: String, taille: int) -> Label:
	var l := Label.new()
	l.text = Casque.dire(nom)
	l.custom_minimum_size = Vector2(taille * 1.7, taille * 1.7)
	l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.theme_type_variation = "Encre"
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_stylebox_override("normal", cadre("touche", 14.0, Vector2(10, 2)))
	return l


## Une petite image de l'atlas au milieu d'un texte en BBCode.
static func dessin(nom: String, cote: int) -> String:
	var r := icone(nom).region
	return "[img region=%d,%d,%d,%d width=%d height=%d]res://interface/icones.png[/img]" % [r.position.x, r.position.y, COTE, COTE, cote, cote]


## Une jauge peinte, de cette couleur.
static func barre(taille: Vector2, teinte: Color) -> ProgressBar:
	var p := ProgressBar.new()
	p.custom_minimum_size = taille
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	p.show_percentage = false
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var plein := cadre("jauge_pleine", 10.0, Vector2.ZERO)
	plein.set("teinte", teinte)
	p.add_theme_stylebox_override("fill", plein)
	return p


static func teindre(p: ProgressBar, teinte: Color) -> void:
	var plein := p.get_theme_stylebox("fill")
	if plein.get("teinte") != teinte:
		plein.set("teinte", teinte)
		p.queue_redraw()


## Le trait d'or sous un titre, avec son losange au milieu.
static func filet() -> Control:
	return Filet.new()


class Filet extends Control:
	func _init() -> void:
		custom_minimum_size = Vector2(0, 13)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var c := (size * 0.5).round()
		for i in 2:
			var fin := Vector2(0.0 if i == 0 else size.x, c.y)
			draw_polyline_colors(PackedVector2Array([c, fin]), PackedColorArray([Color("a8843f"), Color(OR, 0.0)]), 2.0, true)
		draw_colored_polygon(PackedVector2Array([c + Vector2(-9, 0), c + Vector2(0, -5), c + Vector2(9, 0), c + Vector2(0, 5)]), BORDEAUX)
