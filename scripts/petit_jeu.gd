extends CanvasLayer
## Ce que les petits jeux des soirées ont en commun (jeu_barre, jeu_rythme, jeu_de) : un œil posé dans la pièce, les voix
## des convives avec leurs mots écrits dessous, une consigne d'une ligne, et de quoi savoir quand on appuie, au clavier, à la
## manette ou au doigt. Aucun ne se perd : on y joue plus ou moins bien, et la soirée continue.

signal fini(resultat: int)

const Apparence := preload("res://scripts/apparence.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Perso := preload("res://scripts/personnage.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const MAIN := preload("res://polices/main.ttf")
const CRAYON := Color("4a4258")
const ROUGE := Color("c8303a")

var logis: Node3D
var soiree: Node3D            # rien quand on rejoue pour le plaisir
var piece: Node3D
var oeil: Camera3D
var temps := 0.0
var en_jeu := false
var _doigts := {}             # doigt -> où il est posé
var _mots: Label
var _voile: Panel             # l'ombre sous les mots, pour les lire sur n'importe quoi
var _consigne: Label
var _repliques := []          # ce qui se dira pendant le jeu : {"a": seconde, "q": qui, "t": mots, "h": humeur}
var _reste := 0.0


func _init() -> void:
	layer = 28


func preparer(p_logis: Node3D, p_soiree: Node3D) -> void:
	logis = p_logis
	soiree = p_soiree
	piece = logis.interieurs.pieces[logis.interieurs.dedans]
	oeil = Camera3D.new()
	oeil.near = 0.06
	oeil.far = 60.0
	add_child(oeil)
	batir()
	_mots = _ligne(23, -96.0, -44.0)
	_voile = Panel.new()
	_voile.add_theme_stylebox_override("panel", Apparence.voile("centre", Vector2.ZERO, 0.72))
	_voile.show_behind_parent = true
	_voile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_voile.hide()
	_mots.add_child(_voile)
	_consigne = _ligne(18, -42.0, -12.0)
	_consigne.modulate = Color(1, 1, 1, 0.85)
	oeil.current = true
	en_jeu = true
	commencer()


## Le décor du jeu ; puis son début. À chaque jeu de les écrire.
func batir() -> void:
	pass


func commencer() -> void:
	pass


## Quelqu'un vient d'appuyer : une touche, un bouton, un clic ou un doigt.
func appuye() -> void:
	pass


## On regarde la pièce d'ici, vers là (mesures de la pièce, en mètres).
func regarder(d_ici: Vector3, vers: Vector3, champ := 50.0) -> void:
	oeil.fov = champ
	oeil.look_at_from_position(piece.global_position + d_ici, piece.global_position + vers)


func finir(resultat: int) -> void:
	if en_jeu:
		en_jeu = false
		fini.emit(resultat)


# --- Les mots ------------------------------------------------------------------------------------------------

func _ligne(taille: int, haut: float, bas: float) -> Label:
	var l := Label.new()
	l.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	l.offset_top = haut
	l.offset_bottom = bas
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	Apparence.sur_l_image(l, taille)
	add_child(l)
	return l


## `clavier` et `doigt` : la même chose, dite à l'un et à l'autre.
func consigne(clavier: String, doigt: String) -> void:
	_consigne.text = doigt if Tactile.actif() else Casque.dire(clavier)


## Une réplique pendant le jeu : la voix, et les mots en bas de l'image.
func dire(r: Dictionary) -> void:
	var nom: String = logis.rumeur.cerveaux[r["q"]].nom()
	_mots.text = "%s : « %s »" % [nom, r["t"]]
	_voile.size = Vector2(_mots.get_theme_font("font").get_string_size(_mots.text, HORIZONTAL_ALIGNMENT_LEFT, -1, _mots.get_theme_font_size("font_size")).x + 150.0, 62.0)
	_voile.position = (_mots.size - _voile.size) * 0.5
	_voile.show()
	_reste = 1.6 + String(r["t"]).length() / 17.0
	Sons.dire(nom, r["t"], false, r["q"])
	for m in Perso.parleurs(nom):
		Perso.emotion(m, String(r.get("h", "gaie")), 3.0)


## Une phrase criée en route : « Nom : « … » », ou le narrateur.
func _crier(phrase: String) -> void:
	if phrase == "":
		return
	_mots.text = phrase
	var police := _mots.get_theme_font("font")
	var taille := _mots.get_theme_font_size("font_size")
	var lignes := phrase.split("\n")
	var large := 0.0
	for l in lignes:
		large = maxf(large, police.get_string_size(l, HORIZONTAL_ALIGNMENT_LEFT, -1, taille).x)
	_voile.size = Vector2(large + 150.0, 62.0 + 30.0 * (lignes.size() - 1))
	_voile.position = (_mots.size - _voile.size) * 0.5
	_voile.show()
	_reste = 1.8 + phrase.length() / 18.0
	Sons.dire_annonce(phrase)


func _process(delta: float) -> void:
	if not en_jeu:
		return
	temps += delta
	while not _repliques.is_empty() and float(_repliques[0]["a"]) <= temps:
		dire(_repliques.pop_front())
	if _reste > 0.0:
		_reste -= delta
		if _reste <= 0.0:
			_mots.text = ""
			_voile.hide()
	jouer(delta)


## Une image du jeu.
func jouer(_delta: float) -> void:
	pass


# --- Les mains -------------------------------------------------------------------------------------------------

func _input(event: InputEvent) -> void:
	if not en_jeu:
		return
	if event is InputEventScreenTouch:
		if event.pressed:
			_doigts[event.index] = event.position
			appuye()
		else:
			_doigts.erase(event.index)
	elif event is InputEventScreenDrag:
		_doigts[event.index] = event.position
	elif (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT) or event.is_action_pressed(&"interagir") or event.is_action_pressed(&"ui_accept"):
		appuye()
	elif not (event is InputEventKey or event is InputEventJoypadButton):
		return
	if not event.is_action(&"ui_cancel"):
		get_viewport().set_input_as_handled()


## De -1 (à gauche) à 1 (à droite) : les touches, le stick, ou le côté de l'écran où l'on appuie.
func penche() -> float:
	var v := Input.get_axis(&"gauche", &"droite")
	var milieu := get_viewport().get_visible_rect().size.x * 0.5
	for d in _doigts.values():
		v += 1.0 if (d as Vector2).x > milieu else -1.0
	return clampf(v, -1.0, 1.0)
