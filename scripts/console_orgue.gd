extends CanvasLayer
## La console du petit orgue (quête 6) : trois airs que l'orgue mélange. Pour chacun, le vitrail qui le chante, puis le signe
## qu'on voit dans ce vitrail. La bande (portee_orgue.gd) écrit la musique : on peut répondre sans rien entendre.
##
## Rien ne presse, rien ne se perd : une erreur donne un mot de l'orgue, puis un indice, et ce qui est accordé le reste.
## Répondre : touches 1 à 3, clic ou appui. R : réécouter. Échap : remettre à plus tard.

signal finie(reussie: bool)

const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Portee := preload("res://scripts/portee_orgue.gd")
const Repliques := preload("res://scripts/repliques.gd")

const SIGNES := preload("res://interface/orgue.webp")
const FAUX := Color("a03326")
const GRIS := Color("6b5a52")
## Du plus vieux au plus jeune : l'air, son vitrail, son siècle, son signe, et le bout du vitrail qu'on montre (sur l'image).
const VITRAUX := [
	{"air": "enfance", "image": "enfance", "nom": "L'Enfance du Christ", "date": "vers 1170", "signe": 0, "ici": Rect2(0, 0, 576, 800), "pres": Rect2(0, 0, 576, 576)},
	{"air": "rose", "image": "rose_sud", "nom": "La rose des rois musiciens", "date": "vers 1452", "signe": 1, "ici": Rect2(0, 0, 1536, 1536), "pres": Rect2(588, 118, 360, 360)},
	{"air": "roi", "image": "roi_rene", "nom": "Le vitrail du roi René", "date": "vers 1957", "signe": 2, "ici": Rect2(0, 0, 576, 800), "pres": Rect2(0, 0, 576, 576)},
]
const NOMS := ["l'étoile", "la fiole", "la couronne"]
## Dans quel ordre l'orgue les laisse échapper, et ce qu'il dit quand on l'a compris.
const ORDRE := [2, 0, 1]
const BRAVO := [
	"Des notes carrées, deux voix, une étoile. Le chantre peut se rasseoir.",
	"Losanges blancs, trois voix, une fiole. Les rois ont fait semblant de jouer.",
	"Des barres, un jingle, une couronne. On a déjà envie d'un canapé.",
]
const ERREURS := ["Non. Là, vous venez d'inventer le dubstep.", "Aïe. Même les gargouilles ont grimacé.", "Faux. Mais dit avec assurance. Vous êtes bien un roi."]
const INDICES := ["Regardez l'écriture : des carrés, des losanges ou des barres ?", "Cherchez le signe dans le vitrail. Il y est."]
const CONSIGNE := "L'orgue mélange trois airs. Pour chacun, trouvez le vitrail qui le chante, puis le signe qu'on voit dans ce vitrail."

var ouverte := false
var faits: Dictionary = {}          # les drapeaux de l'histoire : ce qui est accordé y reste
var moment := "vitrail"             # « vitrail », « signe », puis « bravo »
var courant := 0                    # le rang de l'air dans VITRAUX
var erreurs := 0
var lecteur: AudioStreamPlayer
var portee: Control
var _souris := Input.MOUSE_MODE_VISIBLE
var _titre: Label
var _consigne: Label
var _question: Label
var _rang: HBoxContainer
var _retour: Label
var _pied: Label
var _boutons: Array[Button] = []
var _tours := 0


func _ready() -> void:
	layer = 31
	visible = false
	var tactile := Tactile.actif()
	var cadre := PanelContainer.new()
	cadre.anchor_left = 0.10
	cadre.anchor_right = 0.90
	cadre.anchor_top = 0.02 if tactile else 0.045
	cadre.anchor_bottom = 0.98 if tactile else 0.955
	cadre.add_theme_stylebox_override("panel", Apparence.parchemin(Vector2(44, 26)))
	add_child(cadre)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 7)
	cadre.add_child(colonne)
	_titre = Label.new()
	_titre.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Apparence.en_titre(_titre, 32)
	_titre.text = "Le petit orgue de Sœur Octave"
	colonne.add_child(_titre)
	colonne.add_child(Apparence.filet())
	_consigne = _texte(20, GRIS)
	_consigne.text = CONSIGNE
	colonne.add_child(_consigne)
	portee = Portee.new()
	portee.custom_minimum_size = Vector2(0, 128)
	colonne.add_child(portee)
	_question = _texte(25, Apparence.ENCRE)
	colonne.add_child(_question)
	_rang = HBoxContainer.new()
	_rang.alignment = BoxContainer.ALIGNMENT_CENTER
	_rang.add_theme_constant_override("separation", 18)
	_rang.size_flags_vertical = Control.SIZE_EXPAND_FILL
	colonne.add_child(_rang)
	_retour = _texte(21, FAUX)
	_retour.custom_minimum_size = Vector2(0, 54)
	_retour.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	colonne.add_child(_retour)
	var bas := HBoxContainer.new()
	bas.add_theme_constant_override("separation", 12)
	colonne.add_child(bas)
	_pied = _texte(17, GRIS)
	_pied.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_pied.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_pied.text = "" if tactile else Casque.dire("1, 2, 3 : répondre   R : réécouter   Échap : plus tard")
	bas.add_child(_pied)
	for quoi: Array in [["Réécouter", ecouter], ["Plus tard", fermer.bind(false)]]:
		var b := Button.new()
		b.text = quoi[0]
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(170, 58 if tactile else 44)
		b.pressed.connect(quoi[1])
		bas.add_child(b)
	lecteur = AudioStreamPlayer.new()
	lecteur.bus = "Musique"
	add_child(lecteur)


func _texte(taille: int, couleur: Color) -> Label:
	var l := Label.new()
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_color", couleur)
	return l


static func signe(k: int, en_lumiere := false) -> AtlasTexture:
	var a := AtlasTexture.new()
	a.atlas = SIGNES
	a.region = Rect2(256 * k, 256 if en_lumiere else 0, 256, 256)
	return a


func vignette(k: int, pres := false) -> AtlasTexture:
	var a := AtlasTexture.new()
	a.atlas = load("res://salles/vitraux/%s.webp" % VITRAUX[k]["image"])
	a.region = VITRAUX[k]["pres" if pres else "ici"]
	return a


## `p_faits` : les drapeaux de l'histoire.
func ouvrir(p_faits: Dictionary) -> void:
	faits = p_faits
	ouverte = true
	visible = true
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_retour.text = ""
	_suivant()


func accordes() -> int:
	return VITRAUX.filter(func(v: Dictionary) -> bool: return faits.has("accord_" + v["air"])).size()


## Le prochain air qui n'est pas encore accordé ; s'il n'y en a plus, c'est gagné.
func _suivant() -> void:
	for k: int in ORDRE:
		if not faits.has("accord_" + VITRAUX[k]["air"]):
			courant = k
			erreurs = 0
			_demander("vitrail")
			portee.air = VITRAUX[k]["air"]
			ecouter()
			return
	fermer(true)


func _demander(quoi: String) -> void:
	moment = quoi
	for b in _rang.get_children():
		_rang.remove_child(b)
		b.queue_free()
	_boutons.clear()
	match quoi:
		"vitrail":
			_question.text = "Air %d sur 3. Quel vitrail chante cela ?" % (accordes() + 1)
			for k in 3:
				_ajouter(vignette(k), "%s\n%s" % [VITRAUX[k]["nom"], VITRAUX[k]["date"]], Vector2(268, 0))
		"signe":
			_question.text = "Et son signe ?"
			var t := TextureRect.new()
			t.texture = vignette(courant, true)
			t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			t.custom_minimum_size = Vector2(230, 0)
			_rang.add_child(t)
			for k in 3:
				_ajouter(signe(k), NOMS[k], Vector2(178, 0))
		"bravo":
			_question.text = "Accordé !"
			var t := TextureRect.new()
			t.texture = signe(VITRAUX[courant]["signe"])
			t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			t.custom_minimum_size = Vector2(170, 0)
			_rang.add_child(t)
			_ajouter(null, "Continuer", Vector2(230, 0))
			_boutons[0].size_flags_vertical = Control.SIZE_SHRINK_CENTER
			_boutons[0].custom_minimum_size.y = 62


func _ajouter(image: Texture2D, nom: String, taille: Vector2) -> void:
	var b := Button.new()
	var rang := _boutons.size()
	b.text = nom if image == null or Tactile.actif() else "%d.  %s" % [rang + 1, nom]
	b.icon = image
	b.expand_icon = image != null
	b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
	b.add_theme_font_size_override("font_size", 19 if image else 22)
	b.custom_minimum_size = taille
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(repondre.bind(rang))
	_rang.add_child(b)
	_boutons.append(b)


## L'air, une fois ; pour l'entendre encore, on le demande.
func ecouter() -> void:
	if not ouverte:
		return
	lecteur.stream = load("res://sons/airs/orgue_%s.ogg" % VITRAUX[courant]["air"])
	lecteur.play()


func repondre(k: int) -> void:
	if not ouverte or k < 0 or k >= _boutons.size():
		return
	match moment:
		"bravo":
			_retour.text = ""
			_suivant()
		"vitrail":
			if k == courant:
				Sons.jouer("bouton", -4.0)
				_retour.text = ""
				erreurs = 0
				_demander("signe")
			else:
				_rater(0)
		"signe":
			if k == int(VITRAUX[courant]["signe"]):
				faits["accord_" + VITRAUX[courant]["air"]] = true
				Sons.jouer("jingle_bon", -4.0)
				_retour.add_theme_color_override("font_color", Apparence.VERT)
				_retour.text = BRAVO[courant]
				_demander("bravo")
			else:
				_rater(1)


func _rater(quoi: int) -> void:
	erreurs += 1
	Sons.jouer("orgue_faux", -4.0)
	_retour.add_theme_color_override("font_color", FAUX)
	_retour.text = ERREURS[_tours % ERREURS.size()] + ("\n" + INDICES[quoi] if erreurs >= 2 else "")
	_tours += 1


func fermer(reussie: bool) -> void:
	if not ouverte:
		return
	ouverte = false
	visible = false
	lecteur.stop()
	lecteur.stream = null
	if not OS.has_feature("mobile"):
		Input.mouse_mode = _souris
	finie.emit(reussie)


func _process(_delta: float) -> void:
	if ouverte:
		portee.position_ = lecteur.get_playback_position() + AudioServer.get_time_since_last_mix() if lecteur.playing else -1.0


func _input(event: InputEvent) -> void:
	if not ouverte:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var k: int = event.physical_keycode
		if k >= KEY_1 and k <= KEY_3:
			repondre(k - KEY_1)
		elif k in [KEY_E, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE] and moment == "bravo":
			repondre(0)
		elif k == KEY_R:
			ecouter()
		elif k == KEY_ESCAPE:
			fermer(false)
		get_viewport().set_input_as_handled()
	elif event is InputEventJoypadButton and event.pressed:
		match event.button_index:
			JOY_BUTTON_X:
				repondre(0) if not Casque.actif() else null
			JOY_BUTTON_Y:
				repondre(1) if not Casque.actif() else null
			JOY_BUTTON_B:
				if Casque.actif():          # on y répond en pointant ; B dit « plus tard », comme partout
					fermer(false)
				else:
					repondre(2)
			JOY_BUTTON_A:
				if moment == "bravo" and not Casque.actif():
					repondre(0)
			JOY_BUTTON_RIGHT_SHOULDER:
				ecouter()
			JOY_BUTTON_BACK, JOY_BUTTON_START:
				fermer(false)
		get_viewport().set_input_as_handled()
