extends CanvasLayer
## Petites épreuves de l'histoire, décrites dans donnees/histoire.json ("epreuves").
## Deux sortes pour l'instant :
## - "classement" : ranger chaque pièce dans le bon dossier ;
## - "sequence" : refaire dans l'ordre une suite de signaux (son + lumière + mot écrit).
## Aucune limite de temps, aucune défaite : une erreur donne une réplique et un indice.
##
## Répondre : touches 1 à 4, clic ou appui sur un bouton. R : réécouter. Échap : remettre à
## plus tard (on peut reprendre l'épreuve quand on veut).

signal finie(nom: String, reussie: bool)

const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Apparence := preload("res://scripts/apparence.gd")

const TEINTES := [Color(0.95, 0.45, 0.40), Color(0.98, 0.82, 0.35), Color(0.45, 0.75, 0.95), Color(0.55, 0.85, 0.55)]
const FAUX := Color("a03326")
const NOTES := [330.0, 440.0, 587.0, 740.0]
const HAUTEURS := ["grave", "moyen", "aigu", "très aigu"]

var ouverte := false
var nom := ""
var fiche := {}
var etape := 0
var erreurs := 0
var en_demonstration := false
var _souris := Input.MOUSE_MODE_VISIBLE
var _cadre: PanelContainer
var _titre: Label
var _consigne: Label
var _sujet: Label
var _retour: Label
var _boutons: VBoxContainer
var _pied: Label
var _sons: Array[AudioStreamWAV] = []
var _haut_parleur: AudioStreamPlayer


func _ready() -> void:
	layer = 31
	visible = false
	var tactile := Tactile.actif()
	_cadre = PanelContainer.new()
	_cadre.anchor_left = 0.2
	_cadre.anchor_right = 0.8
	_cadre.anchor_top = 0.025 if tactile else 0.09
	_cadre.anchor_bottom = 0.975 if tactile else 0.91
	if tactile:   # les boutons sont plus hauts : le reste se serre pour tenir à l'écran
		_cadre.add_theme_stylebox_override("panel", Apparence.parchemin(Vector2(40, 28)))
	add_child(_cadre)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 4 if tactile else 10)
	_cadre.add_child(colonne)
	_titre = Label.new()
	_titre.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_titre.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Apparence.en_titre(_titre, 34)
	colonne.add_child(_titre)
	colonne.add_child(Apparence.filet())
	_consigne = _texte(21, Color("6b5a52"))
	colonne.add_child(_consigne)
	_sujet = _texte(27, Apparence.ENCRE)
	_sujet.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_sujet.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	colonne.add_child(_sujet)
	_boutons = VBoxContainer.new()
	_boutons.add_theme_constant_override("separation", 6 if tactile else 8)
	colonne.add_child(_boutons)
	_retour = _texte(21, FAUX)
	_retour.custom_minimum_size = Vector2(0, 60)
	_retour.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	colonne.add_child(_retour)
	_pied = _texte(17, Color("6b5a52"))
	_pied.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_pied.visible = not tactile
	colonne.add_child(_pied)
	_haut_parleur = AudioStreamPlayer.new()
	_haut_parleur.volume_db = -8.0
	add_child(_haut_parleur)
	for f in NOTES:
		_sons.append(_bip(f))


func _texte(taille: int, couleur: Color) -> Label:
	var l := Label.new()
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_color", couleur)
	return l


## Fabrique un bip court (onde douce, sans fichier son).
func _bip(frequence: float) -> AudioStreamWAV:
	var cadence := 22050
	var n := int(cadence * 0.28)
	var octets := PackedByteArray()
	octets.resize(n * 2)
	for i in n:
		var t := float(i) / cadence
		var enveloppe := minf(t / 0.01, 1.0) * clampf((0.28 - t) / 0.08, 0.0, 1.0)
		var v := (sin(TAU * frequence * t) * 0.7 + sin(TAU * frequence * 2.0 * t) * 0.2) * enveloppe
		octets.encode_s16(i * 2, int(clampf(v, -1.0, 1.0) * 26000.0))
	var son := AudioStreamWAV.new()
	son.format = AudioStreamWAV.FORMAT_16_BITS
	son.mix_rate = cadence
	son.stereo = false
	son.data = octets
	return son


func ouvrir(p_nom: String, p_fiche: Dictionary) -> void:
	nom = p_nom
	fiche = p_fiche
	etape = 0
	erreurs = 0
	ouverte = true
	visible = true
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_titre.text = String(fiche.get("titre", ""))
	_consigne.text = String(fiche.get("consigne", ""))
	_retour.text = ""
	_sujet.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER if String(fiche.get("type", "")) == "sequence" else HORIZONTAL_ALIGNMENT_LEFT
	_construire_boutons()
	_montrer()
	if String(fiche.get("type", "")) == "sequence":
		demontrer()


func _construire_boutons() -> void:
	for b in _boutons.get_children():
		b.queue_free()
	var sequence := String(fiche.get("type", "")) == "sequence"
	var noms: Array = fiche.get("boutons" if sequence else "dossiers", [])
	for i in noms.size():
		var b := Button.new()
		b.text = "%d.  %s" % [i + 1, String(noms[i])]
		if sequence:
			b.text += "   (son %s)" % HAUTEURS[i % HAUTEURS.size()]
			# Un fond gris : chaque bouton s'allume dans sa couleur, que le bordeaux éteindrait.
			for cas in ["normal", "hover", "pressed"]:
				b.add_theme_stylebox_override(cas, b.get_theme_stylebox("disabled", "Button"))
		else:
			b.theme_type_variation = "Reponse"
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.add_theme_font_size_override("font_size", 24)
		b.custom_minimum_size = Vector2(0, 62 if Tactile.actif() else 52)
		b.focus_mode = Control.FOCUS_NONE
		b.pressed.connect(repondre.bind(i))
		_boutons.add_child(b)
	var bas := HBoxContainer.new()
	bas.alignment = BoxContainer.ALIGNMENT_END
	bas.add_theme_constant_override("separation", 12)
	_boutons.add_child(bas)
	if sequence:
		var r := Button.new()
		r.text = "Réécouter"
		r.focus_mode = Control.FOCUS_NONE
		r.pressed.connect(demontrer)
		_a_la_main(r)
		bas.add_child(r)
	var q := Button.new()
	q.text = "Plus tard"
	q.focus_mode = Control.FOCUS_NONE
	q.pressed.connect(fermer.bind(false))
	_a_la_main(q)
	bas.add_child(q)
	_pied.text = "" if Tactile.actif() else Casque.dire("1, 2, 3 : répondre   R : réécouter   Échap : plus tard" if sequence else "1 à 4 : choisir le dossier   Échap : plus tard")


func _a_la_main(b: Button) -> void:
	b.custom_minimum_size = Vector2(170, 60 if Tactile.actif() else 46)


func _montrer() -> void:
	if String(fiche.get("type", "")) == "sequence":
		var ordre: Array = fiche.get("ordre", [])
		_sujet.text = "Signal %d sur %d" % [mini(etape + 1, ordre.size()), ordre.size()]
	else:
		var pieces: Array = fiche.get("pieces", [])
		if etape < pieces.size():
			var p: Dictionary = pieces[etape]
			_sujet.text = "Pièce %d sur %d : %s\n%s" % [etape + 1, pieces.size(), String(p.get("nom", "")), String(p.get("texte", ""))]


## Rejoue la suite à reproduire : chaque bouton s'allume avec son bip.
func demontrer() -> void:
	if not ouverte or en_demonstration or String(fiche.get("type", "")) != "sequence":
		return
	en_demonstration = true
	etape = 0
	_montrer()
	var ordre: Array = fiche.get("ordre", [])
	await get_tree().create_timer(0.5).timeout
	for i in ordre:
		if not ouverte:
			break
		await _eclairer(int(i))
		await get_tree().create_timer(0.18).timeout
	en_demonstration = false


func _eclairer(i: int) -> void:
	if i < 0 or i >= _boutons.get_child_count() - 1:
		return
	var b := _boutons.get_child(i) as Button
	b.modulate = TEINTES[i % TEINTES.size()] * 1.6
	_haut_parleur.stream = _sons[i % _sons.size()]
	_haut_parleur.play()
	await get_tree().create_timer(0.42).timeout
	if is_instance_valid(b):
		b.modulate = Color.WHITE


## Réponse du joueur : le dossier choisi, ou le bouton pressé dans la suite.
func repondre(i: int) -> void:
	if not ouverte or en_demonstration:
		return
	if String(fiche.get("type", "")) == "sequence":
		var ordre: Array = fiche.get("ordre", [])
		_eclairer(i)
		if int(ordre[etape]) == i:
			etape += 1
			_retour.text = ""
			if etape >= ordre.size():
				fermer(true)
				return
			_montrer()
		else:
			erreurs += 1
			etape = 0
			Sons.jouer("jingle_faux", -6.0)
			_retour.text = String(fiche.get("erreur", "Raté. On recommence.")) + (("\nIndice : " + String(fiche.get("indice", ""))) if erreurs >= 2 else "")
			_montrer()
		return
	var pieces: Array = fiche.get("pieces", [])
	if etape >= pieces.size():
		return
	var p: Dictionary = pieces[etape]
	if int(p.get("dossier", -1)) == i:
		etape += 1
		_retour.add_theme_color_override("font_color", Apparence.VERT)
		_retour.text = String(p.get("bravo", "Classé."))
		Sons.jouer("papier", -6.0)
		if etape >= pieces.size():
			fermer(true)
			return
		_montrer()
	else:
		erreurs += 1
		Sons.jouer("jingle_faux", -6.0)
		_retour.add_theme_color_override("font_color", FAUX)
		_retour.text = String(p.get("indice", "Mauvais dossier."))


func fermer(reussie: bool) -> void:
	if not ouverte:
		return
	ouverte = false
	visible = false
	if not OS.has_feature("mobile"):
		Input.mouse_mode = _souris
	finie.emit(nom, reussie)


func _input(event: InputEvent) -> void:
	if not ouverte:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var k: int = event.physical_keycode
		if k >= KEY_1 and k <= KEY_4:
			repondre(k - KEY_1)
		elif k == KEY_R:
			demontrer()
		elif k == KEY_ESCAPE:
			fermer(false)
		get_viewport().set_input_as_handled()
	elif event is InputEventJoypadButton and event.pressed and Casque.actif():
		# On y répond en pointant ; B dit « plus tard », comme partout.
		match event.button_index:
			JOY_BUTTON_RIGHT_SHOULDER:
				demontrer()
			JOY_BUTTON_B, JOY_BUTTON_BACK, JOY_BUTTON_START:
				fermer(false)
		get_viewport().set_input_as_handled()
	elif event is InputEventJoypadButton and event.pressed:
		match event.button_index:
			JOY_BUTTON_X:
				repondre(0)
			JOY_BUTTON_Y:
				repondre(1)
			JOY_BUTTON_B:
				repondre(2)
			JOY_BUTTON_A:
				repondre(3)
			JOY_BUTTON_RIGHT_SHOULDER:
				demontrer()
			JOY_BUTTON_BACK, JOY_BUTTON_START:
				fermer(false)
		get_viewport().set_input_as_handled()
