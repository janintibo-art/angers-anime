extends CanvasLayer
## Le concours de roucoulements (quête 8) : la Roucoulante lance une phrase, le roi la répète. Quatre sons, quatre formes, trois manches.
## Tout se joue aussi sans rien entendre : chaque son allume sa forme. Une erreur se rattrape : elle recommence, et dès la deuxième la phrase
## reste écrite. L'affaire finie, on revient pour la revanche, plus longue, tirée au sort.
## Répondre : touches 1 à 4, clic, appui ou manette. R : réécouter. Échap : remettre à plus tard.

signal finie(reussie: bool)
signal bravo

const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Apparence := preload("res://scripts/apparence.gd")
const GRIS := Color("6b5a52")
const FAUX := Color("a03326")
const VERT := Color("2c6a4a")
const NOMS := ["Rou", "Crou", "Rrrou", "Cou !"]
const TEINTES := [Color("4e86c8"), Color("d8574a"), Color("8e52b0"), Color("e0a030")]
## Ce que dure chaque son, et le silence qui suit.
const DUREES := [0.42, 0.46, 0.80, 0.34]
const SILENCE := 0.14
const PHRASES := [[0, 0, 1], [1, 0, 2, 3], [2, 1, 0, 0, 3]]
const LE_ROI := 0.80
const ERREURS := ["La Roucoulante : « Non, trésor. Ça, c'est un pigeon qui a avalé une clé. »",
		"La Roucoulante : « Vous y étiez presque. Presque, c'est le nom d'un autre oiseau. »",
		"La Roucoulante : « Respirez. Par le jabot. Oui, là où il n'y a rien. »",
		"La Roucoulante : « Un silence aurait été plus juste. Mais moins drôle. »"]
const BRAVOS := ["La Roucoulante : « Tiens. Il a de l'oreille, sous la ferraille. »",
		"La Roucoulante : « Oh ! Le deuxième rang s'est levé. Il n'y a qu'un rang, mais il s'est levé deux fois. »",
		"La Roucoulante : « MAGNIFIQUE ! Je pleure ! Ça abîme le maquillage ! »"]
const AIDE := "La Roucoulante : « Allez, je vous l'écris. Ne le dites pas au syndicat. »"

var ouverte := false
var manche := 0
var phrase: Array = []
var rang := 0                       # combien de sons justes déjà répétés
var moment := ""                    # « ecoute », « repete », « bravo », « fin »
var erreurs := 0
var _libre := false                 # la revanche
var _aide := false
var _joue := -1                     # le bouton allumé
var _allume := 0.0
var _file := 0.0                    # le temps qui passe pendant qu'elle chante
var _k := 0
var _souris := Input.MOUSE_MODE_VISIBLE
var _titre: Label
var _ligne: Control                 # la phrase, en formes
var _retour: Label
var _pied: Label
var _jauge: ProgressBar
var _boutons: Array[Button] = []
var _suite: Button


func _ready() -> void:
	layer = 31
	visible = false
	var tactile := Tactile.actif()
	var cadre := PanelContainer.new()
	cadre.anchor_left = 0.12
	cadre.anchor_right = 0.88
	cadre.anchor_top = 0.40 if tactile else 0.44
	cadre.anchor_bottom = 0.985
	cadre.add_theme_stylebox_override("panel", Apparence.parchemin(Vector2(40, 18)))
	add_child(cadre)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 5)
	cadre.add_child(colonne)
	var haut := HBoxContainer.new()
	haut.add_theme_constant_override("separation", 18)
	colonne.add_child(haut)
	_titre = Label.new()
	Apparence.en_titre(_titre, 26)
	_titre.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	haut.add_child(_titre)
	var l := _texte(17, GRIS)
	l.text = "Le jabomètre"
	l.autowrap_mode = TextServer.AUTOWRAP_OFF
	haut.add_child(l)
	_jauge = Apparence.barre(Vector2(190, 18), TEINTES[2])
	_jauge.max_value = 1.0
	_jauge.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	haut.add_child(_jauge)
	_ligne = Control.new()
	_ligne.custom_minimum_size = Vector2(0, 58)
	_ligne.draw.connect(_dessiner_la_phrase)
	colonne.add_child(_ligne)
	var rangee := HBoxContainer.new()
	rangee.alignment = BoxContainer.ALIGNMENT_CENTER
	rangee.add_theme_constant_override("separation", 16)
	rangee.size_flags_vertical = Control.SIZE_EXPAND_FILL
	colonne.add_child(rangee)
	for k in 4:
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(176, 112 if tactile else 104)
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		b.button_down.connect(repondre.bind(k))
		b.draw.connect(_dessiner_un_son.bind(b, k))
		rangee.add_child(b)
		_boutons.append(b)
	_suite = Button.new()
	_suite.focus_mode = Control.FOCUS_NONE
	_suite.custom_minimum_size = Vector2(300, 80)
	_suite.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_suite.add_theme_font_size_override("font_size", 24)
	_suite.pressed.connect(continuer)
	rangee.add_child(_suite)
	_retour = _texte(20, GRIS)
	_retour.custom_minimum_size = Vector2(0, 50)
	_retour.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	colonne.add_child(_retour)
	var bas := HBoxContainer.new()
	bas.add_theme_constant_override("separation", 12)
	colonne.add_child(bas)
	_pied = _texte(16, GRIS)
	_pied.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_pied.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	bas.add_child(_pied)
	for quoi: Array in [["Réécouter", ecouter], ["Plus tard", fermer.bind(false)]]:
		var b := Button.new()
		b.text = quoi[0]
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(160, 56 if tactile else 42)
		b.pressed.connect(quoi[1])
		bas.add_child(b)


func _texte(taille: int, couleur: Color) -> Label:
	var l := Label.new()
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_color", couleur)
	return l


## `libre` : la revanche, une fois la quête finie.
func ouvrir(libre := false) -> void:
	ouverte = true
	visible = true
	_libre = libre
	moment = ""
	manche = 0
	erreurs = 0
	_jauge.value = 0.08
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_pied.text = "" if Tactile.actif() else Casque.dire("1 à 4 : roucouler   R : réécouter   Échap : plus tard")
	_commencer_la_manche()


func fermer(reussie: bool) -> void:
	if not ouverte:
		return
	ouverte = false
	visible = false
	if not OS.has_feature("mobile"):
		Input.mouse_mode = _souris
	finie.emit(reussie)


func _commencer_la_manche() -> void:
	if _libre:
		phrase = []
		for k in 4 + manche:
			phrase.append(randi() % 4)
	else:
		phrase = (PHRASES[manche] as Array).duplicate()
	_aide = false
	erreurs = 0
	_titre.text = ["Première manche", "Deuxième manche", "Le grand air"][manche]
	ecouter()


## Elle chante la phrase, depuis le début.
func ecouter() -> void:
	if not ouverte or moment in ["bravo", "fin"]:
		return
	moment = "ecoute"
	rang = 0
	_k = -1
	_file = 0.55
	_boutonner(false)
	_dire("Écoutez… et regardez les formes.", GRIS)


func _boutonner(suite: bool) -> void:
	_suite.visible = suite
	for b in _boutons:
		b.visible = not suite
		b.queue_redraw()
	_ligne.queue_redraw()


func _process(delta: float) -> void:
	if not ouverte:
		return
	if _allume > 0.0:
		_allume -= delta
		if _allume <= 0.0:
			_joue = -1
			_ligne.queue_redraw()
			for b in _boutons:
				b.queue_redraw()
	if moment != "ecoute":
		return
	_file -= delta
	if _file > 0.0 or (_k < 0 and _file > -4.0 and Sons.parle()):      # elle finit sa remarque avant de roucouler
		return
	_k += 1
	if _k >= phrase.size():
		moment = "repete"
		_dire("À vous, Majesté.", GRIS)
		_ligne.queue_redraw()
		return
	_sonner(phrase[_k], 1.0)
	_file = DUREES[phrase[_k]] + SILENCE


func _sonner(k: int, hauteur: float) -> void:
	Sons.jouer("roucoule_%d" % k, -3.0, hauteur)
	_joue = k
	_allume = DUREES[k]
	_boutons[k].queue_redraw()
	_ligne.queue_redraw()


func repondre(k: int) -> void:
	if not ouverte or moment != "repete" or k < 0 or k > 3:
		return
	_sonner(k, LE_ROI)
	if k != int(phrase[rang]):
		erreurs += 1
		_lui_faire_dire(AIDE if erreurs == 2 else ERREURS[(erreurs - 1 + manche) % ERREURS.size()], FAUX)
		_aide = erreurs >= 2
		moment = "ecoute"
		rang = 0
		_k = -1
		_file = 1.7
		return
	rang += 1
	_ligne.queue_redraw()
	if rang < phrase.size():
		return
	moment = "bravo"
	_jauge.value = [0.40, 0.70, 1.0][manche]
	bravo.emit()
	_lui_faire_dire(BRAVOS[manche], VERT)
	_suite.text = "La suite !" if manche < 2 else "Saluer le public"
	_boutonner(true)


func continuer() -> void:
	if moment != "bravo":
		return
	if manche >= 2:
		moment = "fin"
		fermer(true)
		return
	manche += 1
	moment = ""
	_commencer_la_manche()


## La Roucoulante commente, de vive voix ; son nom n'est pas répété à l'écran.
func _lui_faire_dire(phrase: String, couleur: Color) -> void:
	_dire(phrase.split(" : ", true, 1)[1], couleur)
	Sons.dire_annonce(phrase)


func _dire(texte: String, couleur: Color) -> void:
	_retour.add_theme_color_override("font_color", couleur)
	_retour.text = texte


## Une forme par son : un rond, un triangle, une vague, un carré.
func _forme(c: Control, m: Vector2, r: float, k: int, couleur: Color, plein: bool) -> void:
	match k:
		0:
			if plein:
				c.draw_circle(m, r, couleur)
			else:
				c.draw_arc(m, r, 0, TAU, 28, couleur, 4.0, true)
		1:
			var t := PackedVector2Array([m + Vector2(0, -r * 1.1), m + Vector2(r * 1.1, r * 0.85), m + Vector2(-r * 1.1, r * 0.85)])
			if plein:
				c.draw_colored_polygon(t, couleur)
			else:
				t.append(t[0])
				c.draw_polyline(t, couleur, 4.0, true)
		2:
			var v := PackedVector2Array()
			for i in 25:
				v.append(m + Vector2((i / 24.0 - 0.5) * r * 3.0, sin(i / 24.0 * TAU * 1.5) * r * 0.62))
			c.draw_polyline(v, couleur, r * 0.62 if plein else 5.0, true)
		3:
			c.draw_rect(Rect2(m - Vector2(r, r) * 0.92, Vector2(r, r) * 1.84), couleur, plein, -1.0 if plein else 4.0)


func _dessiner_un_son(b: Button, k: int) -> void:
	var m := b.size * 0.5
	var vif := _joue == k
	if vif:
		b.draw_rect(Rect2(Vector2(5, 5), b.size - Vector2(10, 10)), Color(TEINTES[k], 0.40))
	_forme(b, m + Vector2(0, -13), 25.0 if vif else 21.0, k, TEINTES[k], true)
	var police := ThemeDB.get_project_theme().default_font
	b.draw_string(police, Vector2(0, b.size.y - 13), "« %s »" % NOMS[k], HORIZONTAL_ALIGNMENT_CENTER, b.size.x, 20, Apparence.CREME)
	if not Tactile.actif() and not Casque.actif():
		b.draw_string(police, Vector2(12, 26), str(k + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(Apparence.CREME, 0.7))


## La phrase, au-dessus des boutons : ce qu'elle chante, ce que le roi a déjà répété, et tout le reste quand elle l'a écrit.
func _dessiner_la_phrase() -> void:
	var n := phrase.size()
	for k in n:
		var m := Vector2(_ligne.size.x * 0.5 + (k - (n - 1) * 0.5) * 86.0, 29)
		var chante := moment == "ecoute" and k == _k and _joue >= 0
		if chante or _aide or moment == "bravo" or moment == "repete" and k < rang:
			_forme(_ligne, m, 17.0 if chante or k < rang or moment == "bravo" else 13.0, phrase[k], TEINTES[phrase[k]], chante or k < rang or moment == "bravo")
		else:
			_ligne.draw_circle(m, 6.0, Color(GRIS, 0.45))


# --- Clavier et manette --------------------------------------------------------------------------------------------------------------------

func _input(event: InputEvent) -> void:
	if not ouverte:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var k: int = event.physical_keycode
		var chiffre := k - KEY_0 if k >= KEY_0 and k <= KEY_9 else (k - KEY_KP_0 if k >= KEY_KP_0 and k <= KEY_KP_9 else -1)
		if k == KEY_ESCAPE:
			fermer(false)
		elif k == KEY_R:
			ecouter()
		elif chiffre > 0:
			repondre(chiffre - 1)
		elif k in [KEY_E, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]:
			continuer()
		get_viewport().set_input_as_handled()
	elif event is InputEventJoypadButton and event.pressed:
		_manette(event.button_index)
		get_viewport().set_input_as_handled()


## À la manette, les quatre boutons de droite roucoulent ; dans le casque, on pointe, et B remet à plus tard.
func _manette(b: int) -> void:
	if b in [JOY_BUTTON_BACK, JOY_BUTTON_START] or b == JOY_BUTTON_B and Casque.actif():
		fermer(false)
	elif b == JOY_BUTTON_RIGHT_SHOULDER:
		ecouter()
	elif b == JOY_BUTTON_A and moment == "bravo":
		continuer()
	elif not Casque.actif() and b in [JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_X, JOY_BUTTON_Y]:
		repondre([JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_X, JOY_BUTTON_Y].find(b))
