extends CanvasLayer
## La table des négociations (quête 8) : trois demandes qui ne vont pas ensemble, trois propositions pour chacune. Ce qui les accorde, ce
## n'est pas ce que les délégués crient, c'est ce dont ils ont besoin : une part pour chacun, un pont propre, quelqu'un au bout du banc.
## Six arrangements conviennent sur vingt-sept. Se tromper ne coûte qu'une remarque.
## Répondre : clic, appui, touches 1 à 9, flèches et Entrée, ou manette. Échap : remettre à plus tard.

signal finie(reussie: bool)

const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Apparence := preload("res://scripts/apparence.gd")
const GRIS := Color("6b5a52")
const FAUX := Color("a03326")
const DEMANDES := [
	{"titre": "Du pain pour tous", "qui": "Ventre-Creux", "robe": Color("b89878"), "coiffe": Color("aeb6c6"),
		"choix": ["À la volée :\npremier arrivé,\npremier servi", "Une écuelle\nchacun,\nà midi pile", "Semé le long\ndu parapet, un\nmètre chacun"]},
	{"titre": "Zéro miette", "qui": "Dame Plumeau", "robe": Color("f0eae2"), "coiffe": Color("d0443c"),
		"choix": ["Défense\nde manger\nsur le pont", "Une nappe,\nqu'on secoue pour\nles poissons", "Des moineaux\nbalayeurs, payés\nen miettes"]},
	{"titre": "Un banc réservé", "qui": "Père Goutte-d'Or", "robe": Color("c9ccd2"), "coiffe": Color("3e6a8e"),
		"choix": ["Interdit\naux humains,\npanneau à l'appui", "Une moitié\nchacun, causette\ncomprise", "Aux pigeons le\nmatin, à tous\nl'après-midi"]},
]
const DEBUT := "Une proposition par demande. Souvenez-vous de ce que chaque délégué vous a dit quand il a cessé de crier."
const ADOPTE := "ADOPTÉ ! Trois délégués contents en même temps : le greffier note l'heure, personne ne le croira."
const REFUSE := ["Pas encore. Lisez leurs têtes, puis changez ce qui fâche.", "Presque. Il y a de l'humeur autour de la table.", "La miche soupire. On recommence."]

var ouverte := false
var choix := [-1, -1, -1]
var essais := 0
var contents := [false, false, false]
var juges := [false, false, false]    # ceux qui se sont prononcés sur la proposition en cours
var _adopte := false
var _curseur := Vector2i(0, 0)       # colonne, rang ; le rang 3 est « Proposer »
var _souris := Input.MOUSE_MODE_VISIBLE
var _boutons: Array = []             # colonne -> ses trois boutons
var _tetes: Array[Control] = []
var _mots: Array[Label] = []
var _retour: Label
var _proposer: Button
var _pied: Label


func _ready() -> void:
	layer = 31
	visible = false
	var tactile := Tactile.actif()
	var cadre := PanelContainer.new()
	cadre.anchor_left = 0.08
	cadre.anchor_right = 0.92
	cadre.anchor_top = 0.015 if tactile else 0.035
	cadre.anchor_bottom = 0.985 if tactile else 0.965
	cadre.add_theme_stylebox_override("panel", Apparence.parchemin(Vector2(44, 22)))
	add_child(cadre)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 6)
	cadre.add_child(colonne)
	var titre := Label.new()
	titre.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Apparence.en_titre(titre, 30)
	titre.text = "La table des négociations"
	colonne.add_child(titre)
	colonne.add_child(Apparence.filet())
	var rang := HBoxContainer.new()
	rang.add_theme_constant_override("separation", 20)
	rang.size_flags_vertical = Control.SIZE_EXPAND_FILL
	colonne.add_child(rang)
	for k in 3:
		rang.add_child(_colonne(k, tactile))
	_retour = _texte(20, GRIS)
	_retour.custom_minimum_size = Vector2(0, 52)
	_retour.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	colonne.add_child(_retour)
	var bas := HBoxContainer.new()
	bas.add_theme_constant_override("separation", 12)
	colonne.add_child(bas)
	_pied = _texte(17, GRIS)
	_pied.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_pied.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	bas.add_child(_pied)
	_proposer = _bouton("Proposer", Vector2(240, 60 if tactile else 48), proposer)
	bas.add_child(_proposer)
	bas.add_child(_bouton("Plus tard", Vector2(160, 60 if tactile else 48), fermer.bind(false)))


func _colonne(k: int, tactile: bool) -> Control:
	var d: Dictionary = DEMANDES[k]
	var c := VBoxContainer.new()
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.size_flags_stretch_ratio = 1.0
	c.add_theme_constant_override("separation", 6)
	var t := _texte(24, Apparence.BORDEAUX)
	t.text = "« %s »" % d["titre"]
	c.add_child(t)
	var ensemble := []
	for i in 3:
		var b := _bouton(String(d["choix"][i]), Vector2(0, 92 if tactile else 84), choisir.bind(k, i))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.toggle_mode = true
		b.add_theme_font_size_override("font_size", 19)
		b.draw.connect(_entourer.bind(b, k, i))
		c.add_child(b)
		ensemble.append(b)
	_boutons.append(ensemble)
	var bas := HBoxContainer.new()
	bas.size_flags_vertical = Control.SIZE_EXPAND_FILL
	bas.add_theme_constant_override("separation", 8)
	c.add_child(bas)
	var tete := Control.new()
	tete.custom_minimum_size = Vector2(92, 96)
	tete.draw.connect(_dessiner_une_tete.bind(tete, k))
	bas.add_child(tete)
	_tetes.append(tete)
	var mot := _texte(17, Apparence.ENCRE)
	mot.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	mot.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	mot.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mot.size_flags_vertical = Control.SIZE_EXPAND_FILL
	mot.custom_minimum_size.x = 60
	bas.add_child(mot)
	_mots.append(mot)
	return c


func _texte(taille: int, couleur: Color) -> Label:
	var l := Label.new()
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_color", couleur)
	return l


func _bouton(nom: String, taille: Vector2, quoi: Callable) -> Button:
	var b := Button.new()
	b.text = nom
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = taille
	b.pressed.connect(quoi)
	return b


func ouvrir() -> void:
	ouverte = true
	visible = true
	_adopte = false
	essais = 0
	choix = [-1, -1, -1]
	contents = [false, false, false]
	juges = [false, false, false]
	_curseur = Vector2i.ZERO
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	for k in 3:
		_mots[k].text = "%s attend." % DEMANDES[k]["qui"]
	_dire(DEBUT, GRIS)
	_proposer.text = "Proposer"
	_pied.text = "" if Tactile.actif() else Casque.dire("1 à 9 ou flèches : choisir   Entrée : proposer   Échap : plus tard")
	_montrer()


func fermer(reussie: bool) -> void:
	if not ouverte:
		return
	ouverte = false
	visible = false
	if not OS.has_feature("mobile"):
		Input.mouse_mode = _souris
	finie.emit(reussie)


func choisir(k: int, i: int) -> void:
	if _adopte:
		return
	choix[k] = i
	_curseur = Vector2i(k, i)
	Sons.jouer("bouton", -8.0)
	# Les autres gardent leur tête et leur remarque : elles servent encore.
	juges[k] = false
	_mots[k].text = "%s vous écoute." % DEMANDES[k]["qui"]
	if essais > 0:
		_dire("Et maintenant ? Proposez, ils ne demandent que ça.", GRIS)
	_montrer()


## Ce que pense chacun d'un arrangement : [content, ce qu'il en dit]. Rien ici ne dépend de l'écran : l'essai s'en sert aussi.
static func avis(c: Array) -> Array:
	var pain: int = c[0]
	var miettes: int = c[1]
	var banc: int = c[2]
	var un := [true, "« Une écuelle à mon nom. Je peux dormir à côté ? »"]
	if miettes == 0:
		un = [false, "« Du pain, et défense de le manger ? Je vais le regarder, alors. »"]
	elif pain == 0:
		un = [false, "« Premier arrivé, premier servi ? C'est déjà comme ça. C'est pour ça que je crie. »"]
	elif pain == 2:
		un = [true, "« Un mètre rien qu'à moi. Même au bout. Surtout au bout. »"]
	var deux := [true, "« Petits, précis, affamés. Engagez-les ! »"]
	if miettes == 0:
		deux = [true, "« C'est propre, oui. Mais personne n'a souri de la journée. »"]
	elif pain == 0:
		deux = [false, "« Ça vole partout, vos miches ! J'ai une croûte sur le lampadaire ! »"]
	elif miettes == 1 and pain == 2:
		deux = [false, "« Une nappe de cent mètres ? Et qui la repasse ? »"]
	elif miettes == 1:
		deux = [true, "« À carreaux ! On secoue, on plie, on n'en parle plus. »"]
	var trois: Array = [[false, "« C'est ce que j'avais écrit. Et maintenant que je le relis, j'ai froid. »"], [true, "« Une moitié chacun. Je prends le côté qui entend. »"],
			[true, "« Le matin, je dors. L'après-midi, on me parle. Vous avez pensé à tout. »"]][banc]
	return [un, deux, trois]


static func convient(c: Array) -> bool:
	return not -1 in c and avis(c).all(func(a: Array) -> bool: return a[0])


func proposer() -> void:
	if _adopte:
		fermer(true)
		return
	if -1 in choix:
		_dire("Il manque une proposition : %s attend." % DEMANDES[choix.find(-1)]["qui"], FAUX)
		return
	var a := avis(choix)
	for k in 3:
		contents[k] = a[k][0]
		juges[k] = true
		_mots[k].text = a[k][1]
	essais += 1
	if convient(choix):
		_adopte = true
		Sons.jouer("tampon", -2.0)
		_dire(ADOPTE, Color("2c6a4a"))
		_proposer.text = "Aller signer"
		_curseur = Vector2i(0, 3)
	else:
		Sons.jouer("pigeon_2", -6.0, 0.8)
		_dire(REFUSE[(essais - 1) % REFUSE.size()], FAUX)
	_montrer()


func _dire(texte: String, couleur: Color) -> void:
	_retour.add_theme_color_override("font_color", couleur)
	_retour.text = texte


func _montrer() -> void:
	for k in 3:
		for i in 3:
			(_boutons[k][i] as Button).set_pressed_no_signal(choix[k] == i)
			(_boutons[k][i] as Button).queue_redraw()
		_tetes[k].queue_redraw()


## La proposition retenue porte un tampon ; au clavier et à la manette, un trait dit où l'on est.
func _entourer(b: Button, k: int, i: int) -> void:
	if choix[k] == i:
		b.draw_rect(Rect2(Vector2(3, 3), b.size - Vector2(6, 6)), Apparence.BORDEAUX, false, 4.0)
	elif _curseur == Vector2i(k, i) and not Tactile.actif() and not Casque.actif():
		b.draw_rect(Rect2(Vector2(5, 5), b.size - Vector2(10, 10)), Color(GRIS, 0.6), false, 2.0)


## La tête du délégué : il attend, il est content, ou il ne l'est pas du tout.
func _dessiner_une_tete(c: Control, k: int) -> void:
	var d: Dictionary = DEMANDES[k]
	var m := Vector2(c.size.x * 0.5, c.size.y * 0.5 + 8)
	var juge: bool = juges[k]
	var encre := Apparence.ENCRE
	c.draw_circle(m + Vector2(0, 30), 24, d["robe"])
	c.draw_arc(m + Vector2(0, 30), 24, 0.35, PI - 0.35, 20, encre, 3.0, true)
	c.draw_circle(m, 31, encre)
	c.draw_circle(m, 28, d["robe"])
	match k:
		0:
			c.draw_rect(Rect2(m + Vector2(-26, -38), Vector2(52, 21)), encre)
			c.draw_rect(Rect2(m + Vector2(-23, -35), Vector2(46, 15)), d["coiffe"])
			c.draw_line(m + Vector2(24, -29), m + Vector2(42, -34), encre, 7.0)
		1:
			c.draw_arc(m, 25, PI + 0.25, TAU - 0.25, 20, d["coiffe"], 11.0, true)
			for x in [-14.0, 0.0, 14.0]:
				c.draw_circle(m + Vector2(x, -25 + absf(x) * 0.3), 2.6, Color.WHITE)
		2:
			c.draw_arc(m + Vector2(0, 6), 27, 0.4, PI - 0.4, 20, d["coiffe"], 9.0, true)
	for x: float in [-12.0, 12.0]:
		var o := m + Vector2(x, -4)
		if juge and contents[k]:
			c.draw_arc(o + Vector2(0, 3), 7, PI + 0.2, TAU - 0.2, 12, encre, 3.5, true)
			continue
		c.draw_circle(o, 9.5, encre)
		c.draw_circle(o, 8, Color.WHITE)
		c.draw_circle(o + Vector2(0, 0.5), 5.5, Color("f08a2e"))
		c.draw_circle(o + Vector2(0, 0.5), 3, encre)
		if juge:
			c.draw_line(o + Vector2(-signf(x) * 8, -5), o + Vector2(signf(x) * 9, -13), encre, 4.5)
	var ouvert := 5.0 if juge and not contents[k] else 0.0
	c.draw_colored_polygon(PackedVector2Array([m + Vector2(-7, 6), m + Vector2(7, 6), m + Vector2(0, 17)]), Color("f2a233"))
	if ouvert > 0.0:
		c.draw_colored_polygon(PackedVector2Array([m + Vector2(-5, 15), m + Vector2(5, 15), m + Vector2(0, 23)]), Color("d08020"))


# --- Clavier et manette --------------------------------------------------------------------------------------------------------------------

func _input(event: InputEvent) -> void:
	if not ouverte:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		_touche(event.physical_keycode)
		get_viewport().set_input_as_handled()
	elif event is InputEventJoypadButton and event.pressed:
		_manette(event.button_index)
		get_viewport().set_input_as_handled()


func _touche(k: int) -> void:
	var chiffre := k - KEY_0 if k >= KEY_0 and k <= KEY_9 else (k - KEY_KP_0 if k >= KEY_KP_0 and k <= KEY_KP_9 else -1)
	if k == KEY_ESCAPE:
		fermer(_adopte)
	elif chiffre > 0:
		choisir((chiffre - 1) / 3, (chiffre - 1) % 3)
	elif k in [KEY_ENTER, KEY_KP_ENTER]:
		proposer()
	elif k in [KEY_E, KEY_SPACE]:
		_valider()
	else:
		_glisser({KEY_LEFT: Vector2i(-1, 0), KEY_RIGHT: Vector2i(1, 0), KEY_UP: Vector2i(0, -1), KEY_DOWN: Vector2i(0, 1)}.get(k, Vector2i.ZERO))


func _manette(b: int) -> void:
	if b in [JOY_BUTTON_BACK, JOY_BUTTON_START, JOY_BUTTON_B]:
		fermer(_adopte)
	elif b == JOY_BUTTON_A:
		_valider()
	elif b == JOY_BUTTON_X or b == JOY_BUTTON_RIGHT_SHOULDER:
		proposer()
	else:
		_glisser({JOY_BUTTON_DPAD_LEFT: Vector2i(-1, 0), JOY_BUTTON_DPAD_RIGHT: Vector2i(1, 0), JOY_BUTTON_DPAD_UP: Vector2i(0, -1),
			JOY_BUTTON_DPAD_DOWN: Vector2i(0, 1)}.get(b, Vector2i.ZERO))


func _glisser(d: Vector2i) -> void:
	if d == Vector2i.ZERO or _adopte:
		return
	_curseur = Vector2i(posmod(_curseur.x + d.x, 3), clampi(_curseur.y + d.y, 0, 3))
	_montrer()


func _valider() -> void:
	if _adopte or _curseur.y == 3 or choix[_curseur.x] == _curseur.y and not -1 in choix:
		proposer()
	else:
		choisir(_curseur.x, _curseur.y)
