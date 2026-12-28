extends CanvasLayer
## Les réglages : touche O, ou le bouton « Réglages » de l'écran-titre et de la page « Règne » du menu du roi.
## Le jeu s'arrête pendant ce temps. Chaque option de qualite.gd se change toute seule : ce qui le peut s'applique à
## l'instant ; le reste demande de rebâtir la ville, qui se refait quand on ferme le menu, et la partie reprend au même
## endroit. F1 ouvre la page des touches.

const Qualite := preload("res://scripts/qualite.gd")
const Casque := preload("res://scripts/casque.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
const Sons := preload("res://scripts/sons.gd")
const PAGES := {"image": "Image", "ville": "Ville", "son": "Son", "confort": "Confort", "camera": "Caméra", "touches": "Touches", "credits": "Crédits"}
const CONTENU := {"image": ["finesse", "lissage", "ombres", "lumiere", "traits"], "ville": ["facades", "vue", "foule", "verdure", "eau"]}
const SONS := {"Musique": "Musique", "Bruits": "Bruits de la ville", "Voix": "Voix"}
const EPAULES := {-1: "Gauche", 0: "Au milieu", 1: "Droite"}
## Dans le casque, sa page remplace celle de la caméra : option de Qualite.casque -> [nom, valeurs].
const CASQUE := {"tourner": ["Tourner au stick droit", ["Par crans de 30°", "Par crans de 45°", "En douceur"]], "oeilleres": ["Œillères en marchant", ["Aucune", "Légères", "Serrées"]],
	"hauteur": ["Ma hauteur", ["Celle du roi", "La mienne"]], "gestes": ["Se battre avec les bras", ["Non", "Oui"]],
	"net": ["Écran très net", ["Non", "Oui"]], "compteur": ["Compteur d'images", ["Non", "Oui"]]}
const MAINS := [[["Stick gauche"], "marcher ; enfoncé une fois, courir, ou galoper à cheval"], [["Stick droit"], "tourner, ou faire défiler une page ; enfoncé, se recentrer"], [["A"], "sauter, grimper, valider"], [["B"], "retour, descendre, lâcher prise"],
	[["X"], "parler, examiner, monter à bord"], [["Y"], "le livre du roi"], [["Bouton Menu"], "le règne : sauvegardes, réglages, quitter"], [["Gâchette droite"], "agir ; poings levés, frapper ; sur l'écran, cliquer"],
	[["Gâchette gauche"], "parer ; sur l'écran, cliquer"], [["Poignée droite"], "se mettre en garde, ou dégainer"], [["Poignée gauche"], "acheter, tendre la main, lever l'impôt"], [["Les deux poignées"], "les pages du livre"],
	[["Le bras"], "un grand geste frappe ; les deux mains devant le visage, on pare"]]
## Ce que fait chaque touche. Un nombre est une touche du clavier d'après sa place : la lettre affichée est celle du
## clavier branché (Z Q S D ou W A S D).
const CLAVIER := [[[KEY_W, KEY_A, KEY_S, KEY_D], "marcher"], [["Souris"], "regarder"], [["Maj"], "courir ; à cheval, galoper"], [["Espace"], "sauter, ou grimper devant un mur"],
	[[KEY_E], "parler, examiner, monter à bord, descendre"], [[KEY_I], "le sac"], [["M"], "la carte"], [[KEY_J], "les quêtes"], [["Échap"], "le règne : sauvegardes, réglages, quitter"],
	[["Tab"], "le menu du roi, à la dernière page lue"], [[KEY_B], "acheter et vendre, chez un marchand"],
	[[KEY_G], "tendre la main ; poings levés, lever l'impôt"], [[KEY_R], "se mettre en garde, ou dégainer"], [["Clic gauche"], "frapper"], [["Clic droit"], "parer"],
	[[KEY_O], "ces réglages"], [[KEY_P], "le mode photo"], [["F3"], "changer l'heure et le temps"], [[KEY_F], "la caméra libre"],
	[[KEY_N], "cacher les noms des lieux et les repères"], [["F4"], "couper le son"], [["F2"], "changer la qualité"], [["1", "…", "9"], "aller d'un lieu à l'autre"]]
const MANETTE := [[["A"], "sauter, grimper"], [["X"], "parler, examiner, monter à bord"], [["Y"], "la caméra libre"], [["B"], "descendre"], [["Stick gauche"], "marcher ; appuyé, courir, ou galoper à cheval"],
	[["Stick droit"], "regarder"], [["Croix haut"], "se mettre en garde"], [["Gâchettes"], "frapper, parer"], [["Select"], "le menu du roi"], [["Start"], "le règne : sauvegardes, réglages, quitter"],
	[["LB", "RB"], "les pages du menu ; en ville, RB va au lieu suivant"]]
const DOIGTS := [[["Pouce gauche"], "marcher : le joystick se pose sous le doigt ; poussé à fond, courir ou galoper"], [["Glisser"], "regarder, partout ailleurs"], [["Action"], "ce qui est écrit au-dessus : parler, monter, sentir…"],
	[["Sauter"], "sauter ; devant un mur, grimper"], [["Se battre"], "se mettre en garde : « Frapper » et « Parer » apparaissent"], [["Sac"], "manger, s'habiller, s'équiper"],
	[["Carte"], "toute la ville, et la pelote qui guide"], [["Quêtes"], "où elles en sont, et un conseil de Pixel"], [["Menu"], "les sauvegardes, les réglages, l'appareil photo"],
	[["Retour"], "fermer ce qui est ouvert"]]
const CREDITS := "Une ville d'Angers dessinée, d'après des données ouvertes.\n\nRues : © contributeurs OpenStreetMap, licence ODbL.\nBâtiments, arbres et relief : IGN, Licence Ouverte. Adresses : Base Adresse Nationale, Licence Ouverte.\nPlace et métier des boutiques : Overture Maps, licence CDLA.\nVoix de synthèse : Piper et Supertonic. Musiques écrites pour le jeu.\nInstruments et bruits : VCSL, VSCO 2 et FSD50K (freesound.org), domaine public. Tous les noms sont dans sons/CREDITS.txt.\nPolices : Almendra (Ana Sanfelippo) et Alegreya Sans (Juan Pablo del Peral, Huerta Tipográfica), licence SIL OFL.\nMoteur : Godot.\n\nCommerces, institutions et personnages sont inventés. Le roi René, lui, a vraiment existé : il s'excuse pour le reste."

var principal: Node3D
var ouvert := false
var page := "image"
var _a_rebatir := {}         # options froides changées depuis l'ouverture : option -> valeur d'avant
var _niveau_avant := 0
var _panneau: PanelContainer
var _onglets: HBoxContainer
var _liste: VBoxContainer
var _note: Label
var _souris := Input.MOUSE_MODE_CAPTURED
var _arrete := false         # le jeu l'était-il déjà, sous le menu du roi ?
var _doigts := false         # et les boutons du téléphone, étaient-ils là ?


func preparer(p_principal: Node3D) -> void:
	principal = p_principal
	layer = 36
	visible = false
	process_mode = Node.PROCESS_MODE_ALWAYS
	var tactile := Tactile.actif()
	var haut := 60.0 if tactile else 46.0
	var voile := ColorRect.new()
	voile.color = Color(0.06, 0.05, 0.11, 0.45)
	voile.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(voile)
	_panneau = PanelContainer.new()
	_panneau.anchor_left = 0.1 if tactile else 0.18
	_panneau.anchor_right = 0.9 if tactile else 0.82
	_panneau.anchor_top = 0.02 if tactile else 0.07
	_panneau.anchor_bottom = 0.98 if tactile else 0.93
	add_child(_panneau)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 10)
	_panneau.add_child(colonne)
	var tete := HBoxContainer.new()
	tete.add_theme_constant_override("separation", 12)
	colonne.add_child(tete)
	tete.add_child(Apparence.vignette("reglages", 40))
	var titre := Label.new()
	titre.theme_type_variation = "Titre"
	titre.text = "Réglages"
	tete.add_child(titre)
	_onglets = HBoxContainer.new()
	_onglets.add_theme_constant_override("separation", 8)
	colonne.add_child(_onglets)
	for cle in PAGES:
		var b := _bouton({"camera": "Casque", "touches": "Boutons"}.get(cle, PAGES[cle]) if Casque.actif() else PAGES[cle], montrer.bind(cle), haut)
		b.set_meta("page", cle)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_onglets.add_child(b)
	var defile := ScrollContainer.new()
	defile.size_flags_vertical = Control.SIZE_EXPAND_FILL
	defile.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	defile.follow_focus = true
	colonne.add_child(defile)
	_liste = VBoxContainer.new()
	_liste.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_liste.add_theme_constant_override("separation", 6)
	defile.add_child(_liste)
	_note = Label.new()
	_note.theme_type_variation = "Encre"
	_note.add_theme_color_override("font_color", Apparence.VERT)
	_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_note.add_theme_font_size_override("font_size", 20)
	colonne.add_child(_note)
	var bas := HBoxContainer.new()
	bas.add_theme_constant_override("separation", 12)
	colonne.add_child(bas)
	var vide := Control.new()
	vide.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bas.add_child(vide)
	bas.add_child(_bouton("Fermer", fermer, haut))


func _bouton(texte: String, action: Callable, haut: float) -> Button:
	var b := Button.new()
	b.text = texte
	b.custom_minimum_size = Vector2(haut * 1.2, haut)
	b.pressed.connect(action)
	Papeterie.focaliser(b)
	return b


## Par-dessus l'écran-titre et le menu du roi, ou en pleine ville quand rien d'autre n'est ouvert.
func _permis() -> bool:
	return not principal.photo.actif and (principal.accueil != null or principal.menu.ouvert or not principal.occupe())


## S'ouvre à la page demandée, ou à la dernière vue, et le jeu s'arrête.
func ouvrir(ou := "") -> void:
	if ouvert or not _permis():
		return
	ouvert = true
	visible = true
	if principal.tactile:
		_doigts = principal.tactile.visible
		principal.tactile.visible = false     # ses gros boutons dépasseraient de chaque côté
	_a_rebatir.clear()
	_niveau_avant = Qualite.actuel()
	_arrete = get_tree().paused
	get_tree().paused = true
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Sons.jouer("papier", -4.0)
	montrer(ou if ou != "" else page)


## `rebatir` : appliquer tout de suite ce qui demande de reconstruire la ville. Sinon, ce sera pour la prochaine fois.
func fermer(rebatir := true) -> void:
	if not ouvert:
		return
	ouvert = false
	visible = false
	if principal.tactile:
		principal.tactile.visible = _doigts
	get_tree().paused = _arrete
	if not OS.has_feature("mobile"):
		Input.mouse_mode = _souris
	if rebatir and not _a_rebatir.is_empty():
		principal.recharger()


func montrer(p: String) -> void:
	var tenu := _boutons().find(get_viewport().gui_get_focus_owner())
	page = p
	for b in _onglets.get_children():
		(b as Button).theme_type_variation = "" if b.get_meta("page") == p else "Reponse"
	for n in _liste.get_children():
		_liste.remove_child(n)
		n.queue_free()
	_dire()
	match p:
		"image":
			_ligne("Qualité générale", Qualite.NOMS[Qualite.actuel()], func(s: int) -> void: _changer_niveau(s))
			for cle in CONTENU[p]:
				if not Qualite.OPTIONS[cle].get("pc", false) or RenderingServer.get_current_rendering_method() == "forward_plus":
					_option(cle)
		"ville":
			_ligne("Heure et temps", principal.nom_ambiance(), func(s: int) -> void:
				principal.ambiance_suivante(s)
				montrer("ville"))
			for cle in CONTENU[p]:
				_option(cle)
		"son":
			for cle in SONS:
				_ligne(SONS[cle], "%d sur 10" % int(Qualite.sons[cle]) if int(Qualite.sons[cle]) > 0 else "Muet", func(s: int) -> void: _regler_un_son(cle, s))
			if Sons.air_du_moment() != "":
				_ligne("L'air du moment", Sons.air_du_moment(), func(s: int) -> void:
					Sons.changer_d_air(s)
					montrer("son"))
				_texte("Chaque air passe une fois, puis la ville reprend la parole. Il change avec le lieu, l'heure et le temps qu'il fait.")
			_texte("F4 coupe ou remet tout le son." if not Tactile.actif() and not Casque.actif() else "Tout à zéro, le jeu se suit quand même : chaque parole est écrite.")
		"confort":
			for cle in Qualite.CONFORT:
				_ligne(Qualite.CONFORT[cle]["nom"], "Oui" if Qualite.choisie(cle) else "Non", func(_s: int) -> void:
					Qualite.basculer(cle)
					principal.confort_change(cle)
					montrer("confort"))
			_texte("Sans les vertiges, les éclats et les secousses, l'image ne se tord plus et rien ne clignote : les scènes se suivent en fondu, et tout ce qu'il faut savoir reste écrit.")
			if Casque.actif():
				_texte("Dans le casque, ils ne se voient que sur la toile du petit théâtre, jamais par les yeux du roi.")
		"camera" when Casque.actif():
			for cle in CASQUE:
				if cle == "net" and not Casque.porte.ecran.couche_possible():
					continue
				_ligne(CASQUE[cle][0], CASQUE[cle][1][int(Qualite.casque[cle])], func(s: int) -> void: _regler_le_casque(cle, s))
			_texte("La tête tourne, l'image ne bouge pas toute seule : c'est ce qui évite le mal de mer. Si la rue vous barbouille encore, serrez les œillères. Le stick droit enfoncé remet le roi à votre hauteur et l'écran devant vous.%s" % (" Si l'écran disparaît un jour, gardez les deux sticks enfoncés deux secondes." if Casque.porte.ecran.couche_possible() else ""))
		"camera":
			_ligne("Distance de la caméra", ("%.1f m" % float(Qualite.camera["distance"])).replace(".", ","), func(s: int) -> void:
				_camera("distance", clampf(float(Qualite.camera["distance"]) + 0.5 * s, 2.5, 5.5)))
			_ligne("Par-dessus l'épaule", EPAULES[int(Qualite.camera["epaule"])], func(s: int) -> void:
				_camera("epaule", clampi(int(Qualite.camera["epaule"]) + s, -1, 1)))
			if not Tactile.actif():
				_texte("La molette de la souris règle aussi la distance.")
		"touches":
			_touches()
		"credits":
			_texte("Version %s\n\n%s" % [ProjectSettings.get_setting("application/config/version", "?"), CREDITS])
	# Une valeur vient de changer : le bouton choisi à la manette l'est encore.
	if tenu >= 0 and tenu < _boutons().size():
		_boutons()[tenu].grab_focus.call_deferred()


func _boutons() -> Array:
	return find_children("*", "Button", true, false)


func _regler_un_son(cle: String, s: int) -> void:
	Qualite.sons[cle] = clampi(int(Qualite.sons[cle]) + s, 0, 10)
	Qualite.enregistrer()
	Sons.regler_les_volumes()
	if cle == "Bruits":
		Sons.jouer("jingle_objet", -8.0)
	elif cle == "Voix":
		Sons.dire("René", "Ceci est ma voix. Elle est d'époque.")
	montrer("son")


## La feuille des touches : sur deux colonnes, chaque touche dessinée et ce qu'elle fait.
func _touches() -> void:
	if principal.histoire:
		principal.histoire.touches_vues()
	var parties := {"": DOIGTS} if Tactile.actif() else {"": MAINS} if Casque.actif() else {"": CLAVIER, "À la manette": MANETTE}
	for titre in parties:
		if titre != "":
			var l := Label.new()
			l.text = titre
			Apparence.en_titre(l, 26)
			_liste.add_child(l)
		var grille := GridContainer.new()
		grille.columns = 1 if Tactile.actif() or Casque.actif() else 2
		grille.add_theme_constant_override("h_separation", 28)
		grille.add_theme_constant_override("v_separation", 5)
		_liste.add_child(grille)
		for t in parties[titre]:
			var h := HBoxContainer.new()
			h.add_theme_constant_override("separation", 6)
			h.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			for nom in t[0]:
				var touche := Apparence.touche(nom if nom is String else OS.get_keycode_string(DisplayServer.keyboard_get_label_from_physical(nom)), 20)
				if Casque.actif():
					touche.text = nom           # c'est déjà un bouton du casque : son B n'est pas la touche B
				h.add_child(touche)
			var quoi := Label.new()
			quoi.theme_type_variation = "Encre"
			quoi.text = t[1]
			quoi.add_theme_font_size_override("font_size", 20)
			h.add_child(quoi)
			grille.add_child(h)
	if not Tactile.actif() and not Casque.actif():
		var lieux := PackedStringArray()
		for i in mini(principal.ville.get_meta("reperes", []).size(), 9):
			lieux.append("%d %s" % [i + 1, principal.ville.get_meta("reperes")[i][0]])
		_texte("Les lieux : %s." % ", ".join(lieux))


func _texte(t: String) -> void:
	var l := Label.new()
	l.theme_type_variation = "Encre"
	l.text = t
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", 21)
	_liste.add_child(l)


## Une option : son nom, et sa valeur entre deux flèches.
func _ligne(nom: String, valeur: String, changer: Callable, d_office := true) -> void:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 6)
	var l := Label.new()
	l.theme_type_variation = "Encre"
	l.text = nom
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.add_theme_font_size_override("font_size", 23)
	h.add_child(l)
	var haut := 60.0 if Tactile.actif() else 42.0
	for s in [-1, 0, 1]:
		if s == 0:
			var v := Label.new()
			v.theme_type_variation = "Encre"
			v.text = valeur
			v.custom_minimum_size.x = 230
			v.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			v.add_theme_font_size_override("font_size", 23)
			if not d_office:
				v.add_theme_color_override("font_color", Apparence.BORDEAUX)
			h.add_child(v)
		else:
			var b := _bouton("‹" if s < 0 else "›", changer.bind(s), haut)
			b.add_theme_font_size_override("font_size", 28)
			b.tooltip_text = ""
			h.add_child(b)
	_liste.add_child(h)


func _option(cle: String) -> void:
	var o: Dictionary = Qualite.OPTIONS[cle]
	_ligne(o["nom"], o["valeurs"][Qualite.rang(cle)], func(s: int) -> void: _changer(cle, s), not Qualite.choix.has(cle))


func _changer(cle: String, s: int) -> void:
	var avant := Qualite.rang(cle)
	Qualite.choisir(cle, clampi(avant + s, 0, Qualite.rangs(cle) - 1))
	if Qualite.OPTIONS[cle].get("chaud", false):
		principal.regler_image()
	elif not _a_rebatir.has(cle):
		_a_rebatir[cle] = avant
	elif _a_rebatir[cle] == Qualite.rang(cle):
		_a_rebatir.erase(cle)   # revenu où il était : rien à refaire
	montrer(page)


func _changer_niveau(s: int) -> void:
	Qualite.prendre_niveau(posmod(Qualite.actuel() + s, Qualite.NOMS.size()))
	principal.regler_image()
	_a_rebatir.clear()
	if Qualite.actuel() != _niveau_avant:
		_a_rebatir["niveau"] = _niveau_avant
	montrer(page)


func _regler_le_casque(cle: String, s: int) -> void:
	var rang := clampi(int(Qualite.casque[cle]) + s, 0, (CASQUE[cle][1] as Array).size() - 1)
	Qualite.casque[cle] = rang == 1 if Qualite.casque[cle] is bool else rang
	Qualite.enregistrer()
	if cle == "hauteur":
		Casque.porte.recentrer()
	elif cle in ["net", "compteur"]:
		Casque.porte.regler_l_ecran()
	montrer(page)


func _camera(cle: String, valeur: Variant) -> void:
	Qualite.camera[cle] = valeur
	Qualite.enregistrer()
	principal.get_node("Joueur").regler_camera()
	montrer(page)


func _dire() -> void:
	_note.text = "La ville se rebâtira en fermant ce menu (quelques secondes). La partie reste où elle en est." if not _a_rebatir.is_empty() else ""


## Ouvert, il prend les touches avant tout le monde : l'écran-titre et le menu du roi attendent dessous.
func _input(event: InputEvent) -> void:
	if ouvert:
		_touche(event)


func _unhandled_input(event: InputEvent) -> void:
	if principal != null and not ouvert:
		_touche(event)


func _touche(event: InputEvent) -> void:
	var touche := KEY_NONE
	if event is InputEventKey and event.pressed and not event.echo:
		touche = event.physical_keycode
	elif ouvert and event is InputEventJoypadButton and event.pressed and event.button_index in [JOY_BUTTON_START, JOY_BUTTON_B]:
		touche = KEY_ESCAPE
	if not touche in ([KEY_ESCAPE, KEY_O, KEY_F1] if ouvert else [KEY_O, KEY_F1]) or (not ouvert and not _permis()):
		return
	get_viewport().set_input_as_handled()
	if not ouvert:
		ouvrir("touches" if touche == KEY_F1 else "")
	elif touche == KEY_F1 and page != "touches":
		montrer("touches")
	else:
		fermer()
