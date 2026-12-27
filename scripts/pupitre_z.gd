extends CanvasLayer
## Le pupitre du Tram Z (quête 7) : d'abord la ritournelle, quatre morceaux qui s'emboîtent ; puis le départ, à battre en mesure ou,
## sans aucun chronomètre, à relier par les formes ; enfin l'année, sur quatre rouleaux. L'affaire finie, il sert à choisir une promenade.
##
## Tout se joue sans rien entendre : les morceaux ont des bords, les temps ont des ronds. Une erreur ne coûte qu'un mot du tram.
## Répondre : touches 1 à 6, clic, appui ou manette. R : réécouter. Échap : remettre à plus tard, ce qui est fait le reste.

signal finie(reussie: bool)
signal promenade(rang: int)

const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Voyage := preload("res://scripts/voyage_z.gd")

const FAUX := Color("a03326")
const GRIS := Color("6b5a52")
const ANNEE := "1456"
## Les quatre morceaux : leur air (outils/musique/airs_tram.py), leurs bords et leurs notes (croches, degrés de la gamme).
## Un bord : 0 plat, 1 rond, 2 pointu, 3 carré. Le bord droit d'un morceau entre dans le bord gauche du suivant.
const MORCEAUX := [
	{"gauche": 0, "droite": 1, "teinte": Color("d8574a"), "notes": [[0, 0], [2, -3], [3, 0], [4, 2], [6, 4]]},
	{"gauche": 1, "droite": 2, "teinte": Color("e0a030"), "notes": [[0, 3], [2, 1], [3, 3], [4, 2]]},
	{"gauche": 2, "droite": 3, "teinte": Color("2f9a8a"), "notes": [[0, 1], [2, -1], [3, 1], [4, 4], [6, 3]]},
	{"gauche": 3, "droite": 0, "teinte": Color("5a6ad0"), "notes": [[0, 2], [1, 1], [2, -1], [4, 0]]},
]
const DESORDRE := [2, 0, 3, 1]
## Le départ : sons/airs/z_depart.ogg, 112 à la noire, quatre temps pour rien ; on frappe un temps sur deux.
const TEMPS := 60.0 / 112.0
const COUPS := [4, 6, 8, 10, 12, 14, 16, 18, 20, 22]
const JUSTE := 0.24
const ASSEZ := 6
## Relier les formes : l'annonce du tram, et le levier qui lui répond.
const FORMES := ["le rond", "le triangle", "le carré", "le losange"]
const ANNONCES := [
	[1, "« Attention à la fermeture des siècles. » Le voyant dessine un triangle."],
	[3, "« Veuillez laisser descendre les ancêtres. » Le voyant dessine un losange."],
	[0, "« Départ imminent, ou déjà passé. » Le voyant dessine un rond."],
	[2, "« Le conducteur vous salue. Il n'y a pas de conducteur. » Le voyant dessine un carré."],
]
const BRAVO := "La ritournelle ! Quatre mesures, soixante-dix-sept ans de poussière. Le plancher tremble de joie."
const ERREURS := ["Couac. Le tram toussote : ces deux morceaux ne s'emboîtent pas.", "Non. Le tram fait semblant de ne pas avoir entendu.", "Presque. C'est-à-dire : pas du tout."]
const INDICE := "Regardez le bord droit du dernier morceau posé : lequel entre dedans ?"
const PREMIER := "Le premier morceau a le bord gauche tout plat. Rien ne vient avant lui."
const REFUS := {
	"2026": "« Nous y sommes déjà. Merci de vous réveiller. »", "1949": "« Pas cette année-là. Nous n'en parlons pas. »", "1896": "« Ma plus belle année ! Mais ce n'est pas la vôtre. »",
	"1409": "« Votre naissance ? Vous n'aviez rien bu, à l'époque. »", "1471": "« Cette année-là, vous partez pour la Provence. On vous manquerait de peu. »", "1480": "« Mauvaise idée. Vous n'y restez pas longtemps. »",
	"1434": "« Vous devenez duc. Félicitations. Aucun guignolet au menu. »", "0000": "« Le terminus du terminus. Non desservi. »",
}
const REFUS_AVANT := "« Trop tôt. Vous n'avez pas encore bu. »"
const REFUS_APRES := "« Trop tard. Vous avez déjà bu. »"
const REFUS_FUTUR := "« Cette année n'est pas encore livrée. »"
const INDICE_ANNEE := "Le banquet, le guignolet, Gaspard : c'était en 1456. C'est même écrit dans votre journal."

var ouverte := false
var faits: Dictionary = {}          # les drapeaux de l'histoire
var moment := ""                    # « ritournelle », « entendue », « depart », « rythme », « formes », « annee », « tour »
var erreurs := 0
var poses: Array = []               # les morceaux déjà en place
var coups: Array = []               # pour chaque coup attendu : 0 à venir, 1 juste, -1 raté
var rang_forme := 0
var chiffres := [2, 0, 2, 6]
var rouleau := 0
var lecteur: AudioStreamPlayer
var _souris := Input.MOUSE_MODE_VISIBLE
var _consigne: Label
var _question: Label
var _haut: HBoxContainer            # ce qui est posé, la bande du rythme ou les rouleaux
var _rang: HBoxContainer            # ce que l'on peut toucher
var _retour: Label
var _pied: Label
var _boutons: Array[Button] = []
var _bande: Control
var _rouleaux: Array[Label] = []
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
	var titre := Label.new()
	titre.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Apparence.en_titre(titre, 32)
	titre.text = "Le pupitre du Tram Z"
	colonne.add_child(titre)
	colonne.add_child(Apparence.filet())
	_consigne = _texte(20, GRIS)
	colonne.add_child(_consigne)
	_haut = _rangee(14)
	_haut.custom_minimum_size.y = 150
	colonne.add_child(_haut)
	_question = _texte(25, Apparence.ENCRE)
	colonne.add_child(_question)
	_rang = _rangee(18)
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


func _rangee(ecart: int) -> HBoxContainer:
	var r := HBoxContainer.new()
	r.alignment = BoxContainer.ALIGNMENT_CENTER
	r.add_theme_constant_override("separation", ecart)
	return r


func _texte(taille: int, couleur: Color) -> Label:
	var l := Label.new()
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_color", couleur)
	return l


## `p_faits` : les drapeaux de l'histoire ; `libre` : l'affaire est finie, on choisit seulement où aller.
func ouvrir(p_faits: Dictionary, libre := false) -> void:
	faits = p_faits
	ouverte = true
	visible = true
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_dire("", GRIS)
	poses = []
	if libre:
		_demander("tour")
	elif not faits.has("z_ritournelle"):
		_demander("ritournelle")
	elif not faits.has("z_depart"):
		_demander("depart")
	else:
		_demander("annee")


func fermer(reussie: bool) -> void:
	if not ouverte:
		return
	ouverte = false
	visible = false
	lecteur.stop()
	if not OS.has_feature("mobile"):
		Input.mouse_mode = _souris
	finie.emit(reussie)


func _dire(texte: String, couleur := FAUX) -> void:
	_retour.add_theme_color_override("font_color", couleur)
	_retour.text = texte


func _vider(boite: Control) -> void:
	for n in boite.get_children():
		boite.remove_child(n)
		n.queue_free()


func _demander(quoi: String) -> void:
	moment = quoi
	erreurs = 0
	_boutons.clear()
	_rouleaux.clear()
	_bande = null
	_vider(_rang)
	_vider(_haut)
	var touches := ""
	match quoi:
		"ritournelle":
			_consigne.text = "Le tram a oublié sa ritournelle. Quatre morceaux, dans le bon ordre : chacun s'emboîte dans le suivant."
			for k in 4:
				_haut.add_child(_case(k))
			for k in 4:
				_ajouter_morceau(DESORDRE[k])
			_question.text = "Quel morceau vient en premier ?"
			touches = "1 à 4 : poser un morceau   R : réécouter   Échap : plus tard"
		"entendue":
			_question.text = "Voilà ! C'est elle."
			for k in 4:
				_haut.add_child(_piece(k))
			_ajouter("Continuer", Vector2(250, 66))
			touches = "1 ou Entrée : continuer"
			_jouer("z_ritournelle")
		"depart":
			_consigne.text = "Un tram ne part jamais tout seul : il faut lui donner le départ."
			_question.text = "Comment donne-t-on le départ ?"
			_ajouter("Battre la mesure\n(en musique)", Vector2(330, 120))
			_ajouter("Relier les formes\n(sans se presser)", Vector2(330, 120))
			touches = "1 : battre la mesure   2 : relier les formes   Échap : plus tard"
		"rythme":
			_consigne.text = "Frappez quand la lumière passe sur un rond. Six sur dix suffisent : le tram n'est pas musicien non plus."
			_question.text = ""
			coups = []
			for k in COUPS:
				coups.append(0)
			_bande = Control.new()
			_bande.custom_minimum_size = Vector2(820, 140)
			_bande.draw.connect(_dessiner_la_bande)
			_haut.add_child(_bande)
			_ajouter("Frapper !", Vector2(300, 110))
			_ajouter("Plutôt relier\nles formes", Vector2(230, 110))
			touches = "Espace ou 1 : frapper   2 : relier les formes   Échap : plus tard"
			_jouer("z_depart")
		"formes":
			_consigne.text = "À chaque annonce, le voyant dessine une forme. Poussez le levier qui porte la même."
			rang_forme = 0
			for k in 4:
				var b := _ajouter(FORMES[k], Vector2(170, 150))
				b.draw.connect(_dessiner_le_levier.bind(b, k))
			touches = "1 à 4 : pousser un levier   Échap : plus tard"
			_annoncer()
		"annee":
			_consigne.text = "La ritournelle tourne, le frein est lâché. Il ne manque que l'année."
			_question.text = "Quelle année, Majesté ?"
			for k in 4:
				_haut.add_child(_rouleau(k))
			_ajouter("En voiture !", Vector2(260, 80))
			touches = "Flèches ou chiffres : régler   Entrée : en voiture   Échap : plus tard"
			_montrer_l_annee()
		"tour":
			_consigne.text = "La ligne Z est ouverte toutes les nuits. Retour assuré, à l'heure près, au siècle près."
			_question.text = "Où va-t-on se promener ?"
			for k in Voyage.EPOQUES.size():
				_ajouter(Voyage.EPOQUES[k], Vector2(138, 110))
			touches = "1 à 6 : choisir une année   Échap : plus tard"
	_pied.text = "" if Tactile.actif() else Casque.dire(touches)


func _ajouter(nom: String, taille: Vector2) -> Button:
	var b := Button.new()
	b.text = nom
	b.add_theme_font_size_override("font_size", 23)
	b.custom_minimum_size = taille
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.focus_mode = Control.FOCUS_NONE
	if moment == "rythme" and _boutons.is_empty():
		b.button_down.connect(repondre.bind(0))        # le coup compte quand le doigt touche, pas quand il se lève
	else:
		b.pressed.connect(repondre.bind(_boutons.size()))
	_rang.add_child(b)
	_boutons.append(b)
	return b


func _jouer(air: String) -> void:
	lecteur.stream = load("res://sons/airs/%s.ogg" % air)
	lecteur.play()


func ecouter() -> void:
	if not ouverte:
		return
	match moment:
		"ritournelle":
			if not poses.is_empty():
				_jouer("z_%d" % (int(poses[-1]) + 1))
		"rythme":
			_demander("rythme")                       # du début
			_dire("", GRIS)
		_:
			_jouer("z_ritournelle")


# --- La ritournelle -----------------------------------------------------------------------------------------------------------------------

const TUILE := Vector2(196, 132)
const DENT := 24.0


func _case(k: int) -> Control:
	var c := Control.new()
	c.custom_minimum_size = TUILE
	c.draw.connect(func() -> void:
		if k < poses.size():
			_dessiner_un_morceau(c, int(poses[k]))
		else:
			c.draw_rect(Rect2(Vector2(6, 10), TUILE - Vector2(12, 20)), Color(GRIS, 0.35), false, 3.0)
			c.draw_string(ThemeDB.get_project_theme().default_font, Vector2(0, 78), str(k + 1), HORIZONTAL_ALIGNMENT_CENTER, TUILE.x, 34, Color(GRIS, 0.6)))
	return c


func _piece(k: int) -> Control:
	var c := Control.new()
	c.custom_minimum_size = TUILE
	c.draw.connect(_dessiner_un_morceau.bind(c, k))
	return c


func _ajouter_morceau(k: int) -> void:
	var b := _ajouter("", TUILE + Vector2(0, 30))
	b.set_meta("morceau", k)
	b.flat = true
	var rang := _boutons.size()
	b.draw.connect(func() -> void:
		if poses.has(k):
			return
		_dessiner_un_morceau(b, k)
		if not Tactile.actif() and not Casque.actif():
			b.draw_string(ThemeDB.get_project_theme().default_font, Vector2(0, TUILE.y + 24), str(rang), HORIZONTAL_ALIGNMENT_CENTER, TUILE.x, 20, GRIS))


## Le bord d'un morceau, de haut en bas : ce qui dépasse, en points, à chaque hauteur.
static func bord(sorte: int, x: float, haut: float, bas: float) -> PackedVector2Array:
	var m := (haut + bas) * 0.5
	var p := PackedVector2Array([Vector2(x, haut)])
	match sorte:
		1:
			for i in 13:
				var a := -PI / 2 + PI * i / 12.0
				p.append(Vector2(x + DENT * cos(a), m + DENT * sin(a)))
		2:
			p.append_array(PackedVector2Array([Vector2(x, m - DENT), Vector2(x + DENT, m), Vector2(x, m + DENT)]))
		3:
			p.append_array(PackedVector2Array([Vector2(x, m - DENT * 0.8), Vector2(x + DENT, m - DENT * 0.8), Vector2(x + DENT, m + DENT * 0.8), Vector2(x, m + DENT * 0.8)]))
	p.append(Vector2(x, bas))
	return p


func _dessiner_un_morceau(c: Control, k: int) -> void:
	var f: Dictionary = MORCEAUX[k]
	var teinte: Color = f["teinte"]
	var contour := bord(f["droite"], TUILE.x - DENT - 2.0, 10.0, TUILE.y - 10.0)
	var gauche := bord(f["gauche"], 3.0, 10.0, TUILE.y - 10.0)
	gauche.reverse()
	contour.append_array(gauche)
	c.draw_colored_polygon(contour, teinte)
	var ferme := contour.duplicate()
	ferme.append(contour[0])
	c.draw_polyline(ferme, Apparence.ENCRE, 3.5, true)
	# Sa musique : trois lignes et des notes rondes, plus hautes quand ça monte.
	for l in 3:
		c.draw_line(Vector2(36, 42.0 + 22.0 * l), Vector2(TUILE.x - 36, 42.0 + 22.0 * l), Color(1, 1, 1, 0.40), 2.0)
	for n: Array in f["notes"]:
		var p := Vector2(44.0 + 15.5 * n[0], 78.0 - 9.0 * n[1])
		c.draw_line(p + Vector2(7, 0), p + Vector2(7, -26), Apparence.ENCRE, 2.5, true)
		c.draw_circle(p, 8.5, Apparence.ENCRE, true, -1.0, true)
		c.draw_circle(p, 6.0, Color("fff4dc"), true, -1.0, true)


func _poser(k: int) -> void:
	if poses.has(k):
		return
	_jouer("z_%d" % (k + 1))
	if k != poses.size():
		_rater(ERREURS[_tours % ERREURS.size()], PREMIER if poses.is_empty() else INDICE)
		return
	poses.append(k)
	erreurs = 0
	Sons.jouer("bouton", -5.0)
	_dire("", GRIS)
	for c in _haut.get_children() + _boutons:
		(c as Control).queue_redraw()
	for b in _boutons:
		if int(b.get_meta("morceau")) == k:
			b.disabled = true
	if poses.size() == 4:
		faits["z_ritournelle"] = true
		Sons.jouer("jingle_bon", -5.0)
		_demander("entendue")
		_dire(BRAVO, Apparence.VERT)
	else:
		_question.text = "Et ensuite ?"


func _rater(mot: String, indice: String) -> void:
	erreurs += 1
	_tours += 1
	Sons.jouer("tram_z_bougon", -9.0)
	_dire(mot + ("\n" + indice if erreurs >= 2 else ""))


# --- Le départ -----------------------------------------------------------------------------------------------------------------------------

func seconde() -> float:
	return maxf(lecteur.get_playback_position() + AudioServer.get_time_since_last_mix() - AudioServer.get_output_latency(), 0.0) if lecteur.playing else -1.0


## Un coup à cette seconde-là : juste si un rond passe.
func frapper(quand: float) -> void:
	for k in COUPS.size():
		if coups[k] == 0 and absf(quand - COUPS[k] * TEMPS) <= JUSTE:
			coups[k] = 1
			Sons.jouer("bouton", -6.0)
			return


func justes() -> int:
	return coups.count(1)


func _suivre_le_rythme() -> void:
	var t := seconde()
	for k in COUPS.size():
		if coups[k] == 0 and (t > COUPS[k] * TEMPS + JUSTE or t < 0.0):
			coups[k] = -1
	_question.text = "Attendez…" if t < (COUPS[0] - 1.5) * TEMPS else "%d sur %d" % [justes(), COUPS.size()]
	_bande.queue_redraw()
	if coups.has(0):
		return
	if justes() >= ASSEZ:
		_partir("%d sur %d. « Vous battez la mesure comme on bat un tapis. Départ accordé. »" % [justes(), COUPS.size()])
	else:
		_demander("depart")
		_dire("%d sur %d. « Je n'ai rien contre le jazz. » On recommence, ou l'on relie les formes." % [justes(), COUPS.size()])


func _dessiner_la_bande() -> void:
	var l := _bande.size.x
	var y := 74.0
	var t := maxf(seconde(), 0.0)
	var ou := func(temps: float) -> float: return 40.0 + (l - 80.0) * temps / float(COUPS[-1] + 2)
	for c in [-10.0, 10.0]:
		_bande.draw_line(Vector2(20, y + c), Vector2(l - 20, y + c), GRIS, 3.0)
	for k in COUPS.size():
		var p := Vector2(ou.call(float(COUPS[k])), y)
		var teinte: Color = [Color("f2c94c"), Apparence.VERT, Color("c9b8a4")][int(coups[k])]
		_bande.draw_circle(p, 25.0, Apparence.ENCRE, true, -1.0, true)
		_bande.draw_circle(p, 21.0, teinte, true, -1.0, true)
		if coups[k] == 1:
			_bande.draw_polyline(PackedVector2Array([p + Vector2(-9, 0), p + Vector2(-2, 8), p + Vector2(11, -9)]), Color.WHITE, 5.0, true)
	# Le petit tram qui avance.
	var x: float = ou.call(t / TEMPS)
	_bande.draw_rect(Rect2(x - 3, 20, 6, 108), Color("8a3a9a"))
	_bande.draw_rect(Rect2(x - 26, 4, 52, 26), Apparence.ENCRE)
	_bande.draw_rect(Rect2(x - 23, 7, 46, 20), Color("3b3476"))
	for q in 3:
		_bande.draw_rect(Rect2(x - 19 + 14 * q, 10, 10, 9), Color("ffd27a"))


static func forme(k: int, centre: Vector2, r: float) -> PackedVector2Array:
	var p := PackedVector2Array()
	match k:
		0:
			for i in 28:
				p.append(centre + Vector2.from_angle(TAU * i / 28.0) * r)
		1:
			for i in 3:
				p.append(centre + Vector2(0, r * 0.15) + Vector2.from_angle(-PI / 2 + TAU * i / 3.0) * r * 1.15)
		2:
			for i in 4:
				p.append(centre + Vector2.from_angle(PI / 4 + TAU * i / 4.0) * r * 1.2)
		3:
			for i in 4:
				p.append(centre + Vector2.from_angle(TAU * i / 4.0) * r * Vector2(0.85, 1.25))
	return p


func _tracer(c: Control, k: int, centre: Vector2, r: float, teinte: Color) -> void:
	var p := forme(k, centre, r)
	c.draw_colored_polygon(p, teinte)
	p.append(p[0])
	c.draw_polyline(p, Apparence.ENCRE, 4.0, true)


func _dessiner_le_levier(b: Button, k: int) -> void:
	_tracer(b, k, Vector2(b.size.x * 0.5, 34.0), 21.0, MORCEAUX[k]["teinte"])


func _annoncer() -> void:
	_vider(_haut)
	var voyant := Control.new()
	voyant.custom_minimum_size = Vector2(150, 150)
	var k: int = ANNONCES[rang_forme][0]
	voyant.draw.connect(func() -> void:
		voyant.draw_circle(Vector2(75, 75), 70.0, Apparence.ENCRE, true, -1.0, true)
		voyant.draw_circle(Vector2(75, 75), 64.0, Color("2a2350"), true, -1.0, true)
		_tracer(voyant, k, Vector2(75, 75), 32.0, Color("f2c94c")))
	_haut.add_child(voyant)
	_question.text = "%d sur %d.  %s" % [rang_forme + 1, ANNONCES.size(), ANNONCES[rang_forme][1]]


func _partir(mot: String) -> void:
	faits["z_depart"] = true
	Sons.jouer("jingle_bon", -5.0)
	_demander("annee")
	_dire(mot, Apparence.VERT)


# --- L'année ---------------------------------------------------------------------------------------------------------------------------------

func _rouleau(k: int) -> Control:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 2)
	for sens in [1, 0, -1]:
		if sens == 0:
			var l := Label.new()
			Apparence.en_titre(l, 58)
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			l.custom_minimum_size = Vector2(104, 64)
			v.add_child(l)
			_rouleaux.append(l)
			continue
		var b := Button.new()
		b.text = "+" if sens > 0 else "−"
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(116 if Tactile.actif() else 104, 70 if Tactile.actif() else 42)
		b.add_theme_font_size_override("font_size", 26)
		b.pressed.connect(tourner.bind(k, sens))
		v.add_child(b)
	return v


func tourner(k: int, sens: int) -> void:
	rouleau = k
	chiffres[k] = posmod(int(chiffres[k]) + sens, 10)
	Sons.jouer("bouton", -10.0)
	_montrer_l_annee()


func annee() -> String:
	return "%d%d%d%d" % chiffres


func _montrer_l_annee() -> void:
	for k in _rouleaux.size():
		_rouleaux[k].text = str(chiffres[k])
		_rouleaux[k].modulate = Color(1.0, 0.72, 0.55) if k == rouleau and not Tactile.actif() and not Casque.actif() else Color.WHITE


func _valider_l_annee() -> void:
	var a := annee()
	if a == ANNEE:
		fermer(true)
		return
	var mot := String(REFUS.get(a, REFUS_AVANT if int(a) < 1456 else (REFUS_FUTUR if int(a) > 2026 else REFUS_APRES)))
	_rater(mot, INDICE_ANNEE)


# --- Répondre --------------------------------------------------------------------------------------------------------------------------------

func repondre(k: int) -> void:
	if not ouverte or k < 0 or k >= _boutons.size():
		return
	match moment:
		"ritournelle":
			_poser(int(_boutons[k].get_meta("morceau")))
		"entendue":
			_dire("", GRIS)
			_demander("depart")
		"depart":
			_dire("", GRIS)
			_demander("rythme" if k == 0 else "formes")
		"rythme":
			if k == 0:
				frapper(seconde())
			else:
				lecteur.stop()
				_demander("formes")
		"formes":
			if k != int(ANNONCES[rang_forme][0]):
				_rater("Le levier revient tout seul, vexé.", "Cherchez le levier qui porte %s." % FORMES[ANNONCES[rang_forme][0]])
				return
			Sons.jouer("bouton", -4.0)
			rang_forme += 1
			erreurs = 0
			if rang_forme == ANNONCES.size():
				_partir("« Toutes les formes sont en ordre. C'est la première fois depuis 1949. Départ accordé. »")
			else:
				_dire("", GRIS)
				_annoncer()
		"annee":
			_valider_l_annee()
		"tour":
			fermer(false)
			promenade.emit(k)


func _process(_delta: float) -> void:
	if ouverte and moment == "rythme" and _bande != null:
		_suivre_le_rythme()


func _input(event: InputEvent) -> void:
	if not ouverte:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		_touche(event.physical_keycode)
		get_viewport().set_input_as_handled()
	elif event is InputEventJoypadButton and event.pressed:
		_bouton(event.button_index)
		get_viewport().set_input_as_handled()


func _touche(k: int) -> void:
	var chiffre := k - KEY_0 if k >= KEY_0 and k <= KEY_9 else (k - KEY_KP_0 if k >= KEY_KP_0 and k <= KEY_KP_9 else -1)
	var valide: bool = k in [KEY_E, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]
	if k == KEY_ESCAPE:
		fermer(false)
	elif moment == "annee":
		if chiffre >= 0:
			chiffres[rouleau] = chiffre
			rouleau = (rouleau + 1) % 4
			_montrer_l_annee()
		elif valide:
			_valider_l_annee()
		else:
			_glisser({KEY_LEFT: Vector2i(-1, 0), KEY_RIGHT: Vector2i(1, 0), KEY_UP: Vector2i(0, 1), KEY_DOWN: Vector2i(0, -1)}.get(k, Vector2i.ZERO))
	elif k == KEY_R:
		ecouter()
	elif chiffre > 0:
		repondre(chiffre - 1)
	elif valide and moment in ["entendue", "rythme"]:
		repondre(0)


func _glisser(d: Vector2i) -> void:
	if d.y != 0:
		tourner(rouleau, d.y)
	elif d.x != 0:
		rouleau = posmod(rouleau + d.x, 4)
		_montrer_l_annee()


## À la manette, les quatre boutons de droite répondent dans l'ordre ; dans le casque, on pointe, et B remet à plus tard.
func _bouton(b: int) -> void:
	if b in [JOY_BUTTON_BACK, JOY_BUTTON_START] or b == JOY_BUTTON_B and Casque.actif():
		fermer(false)
	elif b == JOY_BUTTON_RIGHT_SHOULDER:
		ecouter()
	elif Casque.actif():
		if moment == "rythme" and b == JOY_BUTTON_A:
			repondre(0)
	elif moment == "annee":
		if b == JOY_BUTTON_A:
			_valider_l_annee()
		else:
			_glisser({JOY_BUTTON_DPAD_LEFT: Vector2i(-1, 0), JOY_BUTTON_DPAD_RIGHT: Vector2i(1, 0), JOY_BUTTON_DPAD_UP: Vector2i(0, 1), JOY_BUTTON_DPAD_DOWN: Vector2i(0, -1)}.get(b, Vector2i.ZERO))
	elif moment in ["entendue", "rythme"]:
		repondre(0)
	elif b in [JOY_BUTTON_X, JOY_BUTTON_Y, JOY_BUTTON_B, JOY_BUTTON_A]:
		repondre([JOY_BUTTON_X, JOY_BUTTON_Y, JOY_BUTTON_B, JOY_BUTTON_A].find(b))
	elif moment == "tour" and b in [JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT]:
		repondre(4 if b == JOY_BUTTON_DPAD_LEFT else 5)
