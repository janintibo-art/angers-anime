extends CanvasLayer
## Ce qui s'écrit pendant une soirée chez un ami, dans un coin de l'image, au-dessus de la boîte de dialogue : la copie
## d'examen que corrige Achille, le poème que Violette tape vers après vers, la balance entre les deux gratins des sœurs
## Doublure. Et la carte qui montre ce qu'on vient d'offrir au roi.

const Apparence := preload("res://scripts/apparence.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Sons := preload("res://scripts/sons.gd")
const MAIN := preload("res://polices/main.ttf")
const ROUGE := Color("c8303a")
const BLEU := Color("33428a")
const REGLURE := Color(0.42, 0.56, 0.86, 0.34)
const PAPIER := Color("fffdf4")
const VIOLET := Color("7b4aa6")
const VERT := Color("4f9a56")

var _coin: Control
var _copie: Copie
var _poeme: Poeme
var _balance: Balance
var _dernier := ""       # la dernière réponse du roi : c'est elle qu'on note


func _init() -> void:
	layer = 29


func _ready() -> void:
	_coin = Control.new()
	_coin.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_coin.offset_left = -440.0 - Tactile.marges().y
	_coin.offset_top = 34.0
	_coin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_coin)


func _poser(c: Control, incline: float) -> void:
	_coin.add_child(c)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.pivot_offset = c.size * 0.5
	c.rotation = deg_to_rad(incline)
	c.position.x = 520.0
	create_tween().tween_property(c, "position:x", 0.0, 0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	Sons.jouer("papier", -6.0)


## Le coin se vide : ce qui suit ne se note plus, ou ce qu'on y lisait vient d'être donné au roi.
func degager() -> void:
	for c: Control in _coin.get_children():
		var tw := c.create_tween()
		tw.tween_property(c, "modulate:a", 0.0, 0.5)
		tw.tween_callback(c.queue_free)
	_copie = null
	_poeme = null
	_balance = null


func repondu(texte: String) -> void:
	_dernier = texte.trim_prefix("« ").trim_suffix(" »")


# --- La copie d'examen ---------------------------------------------------------------------------------

func copie(resultat: bool) -> void:
	if _copie == null:
		_copie = Copie.new()
		_poser(_copie, 1.6)
	if resultat:
		_copie.recaler()


func noter(bon: bool) -> void:
	if _copie:
		_copie.ajouter(_dernier, bon)


class Copie extends Control:
	const QUESTIONS := ["Né où, et quand ?", "Bulgnéville ?", "Combien d'enfants ?"]
	var lignes := []           # [réponse, juste]
	var encre := 1.0           # la dernière correction se trace
	var tampon := 0.0

	func _init() -> void:
		size = Vector2(410, 392)

	func ajouter(texte: String, bon: bool) -> void:
		lignes.append([texte, bon])
		encre = 0.0
		var tw := create_tween()
		tw.tween_interval(0.35)
		tw.tween_callback(Sons.jouer.bind("logis_craie", -8.0))
		tw.tween_method(func(v: float) -> void: encre = v; queue_redraw(), 0.0, 1.0, 0.45)
		queue_redraw()

	func recaler() -> void:
		var tw := create_tween()
		tw.tween_interval(6.5)          # le temps que le jury fasse semblant de délibérer
		tw.tween_callback(Sons.jouer.bind("tampon", -4.0))
		tw.tween_method(func(v: float) -> void: tampon = v; queue_redraw(), 0.0, 1.0, 0.16)

	func _draw() -> void:
		draw_rect(Rect2(Vector2(7, 9), size), Color(0.1, 0.05, 0.2, 0.35))
		draw_rect(Rect2(Vector2.ZERO, size), PAPIER)
		for k in 11:
			draw_line(Vector2(0, 84 + k * 28), Vector2(size.x, 84 + k * 28), REGLURE, 1.5)
		draw_line(Vector2(58, 0), Vector2(58, size.y), Color(ROUGE, 0.45), 2.0)
		draw_string(MAIN, Vector2(70, 34), "Nom : d'Anjou.  Prénom : René.", HORIZONTAL_ALIGNMENT_LEFT, -1, 21, BLEU)
		draw_string(MAIN, Vector2(70, 64), "Matière : lui-même.", HORIZONTAL_ALIGNMENT_LEFT, -1, 21, BLEU)
		for i in lignes.size():
			var y := 107.0 + i * 88.0
			draw_string(MAIN, Vector2(70, y), QUESTIONS[mini(i, 2)], HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(ROUGE, 0.9))
			draw_multiline_string(MAIN, Vector2(70, y + 28), lignes[i][0], HORIZONTAL_ALIGNMENT_LEFT, 330, 20, 2, BLEU)
			_corriger(Vector2(30, y + 24), lignes[i][1], encre if i == lignes.size() - 1 else 1.0)
		if tampon > 0.0:
			draw_set_transform(size * Vector2(0.56, 0.60), -0.24, Vector2.ONE * lerpf(2.4, 1.0, tampon))
			var t := Color(ROUGE, 0.86 * tampon)
			draw_rect(Rect2(-142, -46, 284, 84), t, false, 6.0)
			draw_string(Apparence.TITRE, Vector2(-142, 20), "RECALÉ", HORIZONTAL_ALIGNMENT_CENTER, 284, 62, t)
			draw_set_transform(Vector2.ZERO)

	## Une coche ou une croix, à l'encre rouge, d'une main qui a corrigé neuf cents copies.
	func _corriger(ou: Vector2, bon: bool, part: float) -> void:
		var traits := [[Vector2(-13, -2), Vector2(-4, 10), Vector2(16, -16)]] if bon else [[Vector2(-11, -11), Vector2(11, 11)], [Vector2(12, -12), Vector2(-10, 12)]]
		for k in traits.size():
			var l := PackedVector2Array()
			var fait: float = clampf(part * traits.size() - k, 0.0, 1.0) * (traits[k].size() - 1)
			for j in traits[k].size():
				if j <= fait:
					l.append(ou + traits[k][j])
				elif j - 1 < fait:
					l.append(ou + traits[k][j - 1].lerp(traits[k][j], fait - j + 1))
			if l.size() > 1:
				draw_polyline(l, ROUGE, 4.0, true)


# --- Le poème --------------------------------------------------------------------------------------------

func ecrire_un_vers(texte: String) -> void:
	if _poeme == null:
		_poeme = Poeme.new()
		_poser(_poeme, -1.4)
	_poeme.ajouter(texte)


## Le poème entier, déjà écrit : Violette le ressort quand on le lui demande.
func relire(vers: Array) -> void:
	ecrire_un_vers(vers[0])
	_poeme.vers = vers
	_poeme.signes = 9999.0


class Poeme extends Control:
	var vers := []
	var signes := 0.0

	func _init() -> void:
		size = Vector2(424, 262)

	func ajouter(texte: String) -> void:
		vers.append(texte)
		var avant := 0.0
		for v in vers.slice(0, -1):
			avant += v.length()
		signes = avant
		var tw := create_tween()
		tw.tween_interval(0.5)
		tw.tween_callback(Sons.jouer.bind("logis_machine", -6.0))
		tw.tween_method(func(v: float) -> void: signes = v; queue_redraw(), avant, avant + texte.length(), texte.length() / 26.0)

	func _draw() -> void:
		draw_rect(Rect2(Vector2(7, 9), size), Color(0.1, 0.05, 0.2, 0.35))
		draw_rect(Rect2(Vector2.ZERO, size), Color("fff6fb"))
		draw_rect(Rect2(Vector2(9, 9), size - Vector2(18, 18)), Color(VIOLET, 0.35), false, 2.0)
		var reste := signes
		for i in vers.size():
			var t: String = vers[i]
			draw_multiline_string(MAIN, Vector2(26, 44 + i * 53), t.left(int(maxf(reste, 0.0))), HORIZONTAL_ALIGNMENT_LEFT, size.x - 44, 20, 2, Color("3a2a5c"))
			reste -= t.length()
		if vers.size() == 4 and reste >= 0.0:
			draw_string(MAIN, Vector2(150, size.y - 12), "Violette, et compagnie", HORIZONTAL_ALIGNMENT_RIGHT, size.x - 170, 17, Color(VIOLET, 0.9))


# --- La balance --------------------------------------------------------------------------------------------

func peser(ginette: int, paulette: int) -> void:
	if _balance == null:
		_balance = Balance.new()
		_poser(_balance, 0.0)
	_balance.peser(ginette, paulette)


class Balance extends Control:
	var penche := 0.0
	var plats := [0, 0]

	func _init() -> void:
		size = Vector2(380, 246)

	func peser(g: int, p: int) -> void:
		if [g, p] != plats:
			Sons.jouer("logis_balance", -8.0)
		plats = [g, p]
		create_tween().tween_method(func(v: float) -> void: penche = v; queue_redraw(), penche, clampf((g - p) * 0.13, -0.34, 0.34), 1.1).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)

	func _draw() -> void:
		var or_ := Color("c9a04a")
		var sombre := Color("5b4326")
		var haut := Vector2(190, 58)
		draw_style_box(Apparence.voile("centre", Vector2.ZERO, 0.5), Rect2(Vector2(-60, -30), size + Vector2(120, 50)))
		draw_colored_polygon(PackedVector2Array([Vector2(126, 226), Vector2(254, 226), Vector2(232, 208), Vector2(148, 208)]), sombre)
		draw_line(Vector2(190, 212), haut, sombre, 13.0, true)
		draw_line(Vector2(190, 212), haut, or_, 7.0, true)
		var bras := Vector2(cos(penche), -sin(penche)) * 128.0        # le plateau de gauche descend quand Ginette l'emporte
		draw_line(haut - bras, haut + bras, sombre, 13.0, true)
		draw_line(haut - bras, haut + bras, or_, 7.0, true)
		draw_circle(haut, 12.0, sombre)
		draw_circle(haut, 8.0, or_)
		for k in 2:
			var bout := haut + (bras if k else -bras)
			var teinte := VERT if k else VIOLET
			var fond := bout + Vector2(0, 92)
			for x in [-46.0, 46.0]:
				draw_line(bout, fond + Vector2(x, 0), sombre, 2.5, true)
			var plat := PackedVector2Array()
			for j in 17:
				plat.append(fond + Vector2(cos(PI * j / 16.0) * 54.0, sin(PI * j / 16.0) * 17.0))
			draw_colored_polygon(plat, sombre)
			# Le gratin, et sa croûte ; celui de Paulette déborde un peu.
			draw_rect(Rect2(fond + Vector2(-34, -24), Vector2(68, 24)), teinte)
			draw_rect(Rect2(fond + Vector2(-38, -30), Vector2(76, 9)), teinte.lightened(0.25))
			draw_circle(fond + Vector2(-16, -31), 11.0, Color("e0a94a"))
			draw_circle(fond + Vector2(4, -34), 13.0, Color("ecbf62"))
			draw_circle(fond + Vector2(20, -30), 10.0, Color("d99a3c"))
			if k:
				draw_circle(fond + Vector2(30, -20), 6.0, Color("ffe08a"))
				draw_circle(fond + Vector2(31, -12), 4.5, Color("ffe08a"))
			draw_string_outline(MAIN, bout + Vector2(-70, -18), ["sans", "avec"][k], HORIZONTAL_ALIGNMENT_CENTER, 140, 31, 8, Color(0.10, 0.07, 0.18, 0.95))
			draw_string(MAIN, bout + Vector2(-70, -18), ["sans", "avec"][k], HORIZONTAL_ALIGNMENT_CENTER, 140, 31, Color("fdf6e3"))


# --- Un présent ----------------------------------------------------------------------------------------------

## Ce que l'on met dans les mains du roi, avec son dessin. Dans le coin : le milieu de l'image est à celui qui parle.
func montrer_un_present(dessin: String, titre: String, dessous: String) -> void:
	degager()
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Apparence.parchemin(Vector2(34, 22)))
	p.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	p.offset_left = -28.0 - Tactile.marges().y
	p.offset_right = p.offset_left
	p.offset_top = 30.0
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 20)
	p.add_child(h)
	h.add_child(Apparence.vignette_objet(dessin, 104))
	var mots := VBoxContainer.new()
	mots.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_child(mots)
	var t := Label.new()
	t.text = titre
	Apparence.en_titre(t, 34)
	mots.add_child(t)
	var d := Label.new()
	d.text = dessous
	d.theme_type_variation = "Encre"
	d.add_theme_font_size_override("font_size", 21)
	d.add_theme_color_override("font_color", Color("6b5a52"))
	d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	d.custom_minimum_size.x = 300.0
	mots.add_child(d)
	add_child(p)
	p.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(p, "modulate:a", 1.0, 0.25)
	tw.tween_interval(6.0)
	tw.tween_property(p, "modulate:a", 0.0, 0.5)
	tw.tween_callback(p.queue_free)
