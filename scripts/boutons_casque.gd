extends Node
## Les deux manettes du casque, traduites pour le jeu, qui ne connaît que la manette ordinaire et la souris :
## - stick gauche : marcher (enfoncé : courir, jusqu'à ce qu'on le relâche) ; stick droit : tourner, ou faire défiler ;
## - A : sauter, valider. B : retour, lâcher prise. X : agir, parler. Y : le livre du roi. Bouton Menu : le règne ;
## - gâchette droite : ce que propose la rue, et frapper quand on se bat ; gâchette gauche : parer. Sur l'écran : cliquer ;
## - poignée droite : se mettre en garde, dégainer ; poignée gauche : acheter, mendier. Dans le livre : tourner les pages ;
## - stick droit enfoncé : se recentrer.
## Et l'on se bat aussi pour de vrai : un grand geste du bras frappe, les deux mains devant le visage parent.

const Qualite := preload("res://scripts/qualite.gd")
const Casque := preload("res://scripts/casque.gd")
## Un coup : la main part plus vite que ça (m/s), puis se repose un peu.
const ELAN := 2.3
const REPOS := 0.38

var monture: Node3D
## La main qui pointe : la dernière qui a cliqué.
var main := 1
var _boutons := {}           # bouton de la manette ordinaire -> tenu
var _axes := {}
var _tenus := {}             # bouton du casque -> ce qu'on a pressé à sa place
var _role := ["", ""]        # ce que fait chaque gâchette tant qu'elle est tenue
var _gachette := [false, false]
var _poignee := [false, false]
var _pousse := false         # le stick droit
var _choix := false          # le stick gauche, dans une conversation
var _court := false
var _pret := 0.0             # avant le prochain coup donné du bras
var _pare := false
var _roule := 0.0
var _deux_sticks := 0.0
var _relache := []           # ce qui se relâche à l'image suivante


func lire(delta: float) -> void:
	for b in _relache:
		b.call()
	_relache.clear()
	var g: XRController3D = monture.mains[0]
	var d: XRController3D = monture.mains[1]
	var prise: bool = monture.prise()
	var voyage := _en_voyage()
	_bouton_du_casque(d, &"ax_button", JOY_BUTTON_A)
	_bouton_du_casque(d, &"by_button", JOY_BUTTON_B)
	_bouton_du_casque(g, &"ax_button", JOY_BUTTON_X)
	_bouton_du_casque(g, &"by_button", JOY_BUTTON_Y if prise and not voyage and not _livre_ouvert() else JOY_BUTTON_BACK)
	_bouton_du_casque(g, &"menu_button", JOY_BUTTON_START)
	var sg := g.get_vector2(&"primary")
	var sd := d.get_vector2(&"primary")
	_axe(JOY_AXIS_LEFT_X, sg.x)
	_axe(JOY_AXIS_LEFT_Y, -sg.y)
	_courir(g, sg)
	_choisir(sg.y)
	if _enfonce(d, &"primary_click"):
		monture.recentrer()
	# Les deux sticks enfoncés deux secondes : l'écran change de façon de s'afficher. C'est le secours si l'on ne voit plus rien.
	_deux_sticks = _deux_sticks + delta if g.is_button_pressed(&"primary_click") and d.is_button_pressed(&"primary_click") else 0.0
	if _deux_sticks >= 2.0:
		_deux_sticks = -INF
		monture.changer_d_ecran()
	# Le stick droit tourne le roi ; dès qu'un écran est pris, il fait défiler, ou regarde.
	var neuf := absf(sd.x) > 0.65 and not _pousse
	_pousse = absf(sd.x) > (0.3 if _pousse else 0.65)
	if not prise:
		_axe(JOY_AXIS_RIGHT_X, 0.0)
		_axe(JOY_AXIS_RIGHT_Y, 0.0)
		if absf(sd.x) > 0.25:
			monture.tourner_au_stick(sd.x, neuf, delta)
	else:
		_axe(JOY_AXIS_RIGHT_X, sd.x)
		_axe(JOY_AXIS_RIGHT_Y, -sd.y)
	var vise: bool = monture.ecran.viser(monture.visees[main] if prise and _suivie(main) else null)
	_roule -= delta
	if vise and absf(sd.y) > 0.4 and _roule <= 0.0:
		_roule = lerpf(0.16, 0.05, absf(sd.y))
		monture.ecran.rouler(signi(roundi(signf(sd.y))))
	for k in 2:
		_lire_gachette(k, prise)
		_lire_poignee(k, prise)
	_gestes(delta, prise)


func _suivie(k: int) -> bool:
	return (monture.visees[k] as XRController3D).get_is_active()


func _livre_ouvert() -> bool:
	return monture.principal != null and monture.principal.menu != null and monture.principal.menu.ouvert


func _histoire() -> Node3D:
	return monture.principal.histoire if monture.principal else null


## Le roi se bat, ou on le cherche.
func en_combat() -> bool:
	var h := _histoire()
	return h != null and h.pret and (h.survie.bagarre.menacant() or not h.survie.bagarre.adversaires.is_empty())


# --- Les gâchettes et les poignées -----------------------------------------------------------------------

func _lire_gachette(k: int, prise: bool) -> void:
	var t: float = monture.mains[k].get_float(&"trigger")
	var avant: bool = _gachette[k]
	_gachette[k] = t > (0.35 if avant else 0.60)
	if _gachette[k] == avant:
		return
	if not _gachette[k]:
		_relacher(k)
	elif prise:
		if k != main:
			main = k
		if monture.ecran.viser(monture.visees[k]):
			_role[k] = "clic"
			monture.ecran.appuyer()
			monture.vibrer(k, 0.25, 0.03)
		elif _oui_permis():
			_role[k] = "oui"
			_bouton(JOY_BUTTON_A, true)
	elif k == 0:
		_role[k] = "parer"
		_axe(JOY_AXIS_TRIGGER_LEFT, 1.0)
	elif en_combat():
		_role[k] = "coup"
		_axe(JOY_AXIS_TRIGGER_RIGHT, 1.0)
	else:
		_role[k] = "agir"
		_bouton(JOY_BUTTON_X, true)


## À côté de l'écran, la gâchette dit oui : écouter la suite, ou taper en rythme sans viser. Jamais à la place d'un bouton.
func _oui_permis() -> bool:
	var h := _histoire()
	if h == null or not h.pret or get_tree().paused or h.epreuve.ouverte or h.orgue.occupe() or h.ligne_z.occupe() or h.piquet.occupe() or h.survie.ouvert or h.squats.occupe() or monture.principal.has_node("Cinematique"):
		return false
	return h.dialogue.ouvert or not monture.en_ville


func _relacher(k: int) -> void:
	match _role[k]:
		"clic":
			monture.ecran.lacher()
		"oui":
			_bouton(JOY_BUTTON_A, false)
		"parer":
			_axe(JOY_AXIS_TRIGGER_LEFT, 0.0)
		"coup":
			_axe(JOY_AXIS_TRIGGER_RIGHT, 0.0)
		"agir":
			_bouton(JOY_BUTTON_X, false)
	_role[k] = ""


func _lire_poignee(k: int, prise: bool) -> void:
	var t: float = monture.mains[k].get_float(&"grip")
	var avant: bool = _poignee[k]
	_poignee[k] = t > (0.35 if avant else 0.65)
	if not _poignee[k] or avant:
		return
	if prise and not (k == 0 and _en_voyage()):
		_presser(JOY_BUTTON_RIGHT_SHOULDER if k == 1 else JOY_BUTTON_LEFT_SHOULDER)
	elif k == 1:
		_presser(JOY_BUTTON_DPAD_UP)
	else:
		_seconde_action()


## Assis dans un tram ou un taxi, sans rien d'ouvert : Y et la poignée gauche gardent leur rôle de la rue.
func _en_voyage() -> bool:
	var h := _histoire()
	return h != null and h.pret and h.a_bord != null and not h.occupe() and not get_tree().paused


## La poignée gauche fait ce que propose la deuxième ligne : B chez un marchand, G devant un passant.
func _seconde_action() -> void:
	var h := _histoire()
	var invite := String(h.survie.get("_action")) if h and h.pret else ""
	if invite.length() < 4:
		return
	var touche := KEY_G if invite.begins_with("G") else KEY_B
	for tenu in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = touche
		e.keycode = touche
		e.pressed = tenu
		Input.parse_input_event(e)


# --- Les sticks --------------------------------------------------------------------------------------------

## Le stick enfoncé fait courir, et l'on court tant qu'il est poussé : le garder enfoncé fatigue le pouce.
func _courir(m: XRController3D, stick: Vector2) -> void:
	if _enfonce(m, &"primary_click") and stick.length() > 0.3:
		_court = true
	elif stick.length() < 0.25:
		_court = false
	_bouton(JOY_BUTTON_LEFT_STICK, _court)


## Dans une conversation, le stick passe d'une réponse à l'autre.
func _choisir(y: float) -> void:
	var avant := _choix
	_choix = absf(y) > (0.3 if _choix else 0.6)
	var h := _histoire()
	if _choix and not avant and h != null and h.dialogue != null and h.dialogue.ouvert:
		_presser(JOY_BUTTON_DPAD_UP if y > 0.0 else JOY_BUTTON_DPAD_DOWN)


# --- Se battre pour de vrai ----------------------------------------------------------------------------------

func _gestes(delta: float, prise: bool) -> void:
	_pret -= delta
	var parade := false
	if not prise and Qualite.casque["gestes"] and en_combat():
		var tete: Transform3D = monture.tete.transform
		var devant := 0
		for k in 2:
			var m: XRController3D = monture.mains[k]
			var pose := m.get_pose()
			if pose == null or not m.get_is_active():
				continue
			if pose.linear_velocity.length() > ELAN and _pret <= 0.0:
				_pret = REPOS
				_axe(JOY_AXIS_TRIGGER_RIGHT, 1.0)
				_relache.append(func() -> void: _axe(JOY_AXIS_TRIGGER_RIGHT, 0.0))
			# La garde haute : les deux mains devant le visage.
			var ici := tete.affine_inverse() * m.position
			if ici.z < -0.08 and ici.z > -0.60 and absf(ici.x) < 0.32 and ici.y > -0.28:
				devant += 1
		parade = devant == 2 and _pret <= 0.0
	if parade != _pare:
		_pare = parade
		if _role[0] != "parer":
			_axe(JOY_AXIS_TRIGGER_LEFT, 1.0 if parade else 0.0)


# --- La manette ordinaire ---------------------------------------------------------------------------------------

func _enfonce(m: XRController3D, nom: StringName) -> bool:
	var cle := "%s_%s" % [m.name, nom]
	var avant: bool = _tenus.get(cle, false)
	_tenus[cle] = m.is_button_pressed(nom)
	return _tenus[cle] and not avant


## Ce bouton-ci vaut ce bouton-là. S'il change de sens pendant qu'on le tient, c'est le premier qui se relâche.
func _bouton_du_casque(m: XRController3D, nom: StringName, vaut: JoyButton) -> void:
	var cle := "%s_%s" % [m.name, nom]
	var tenu := m.is_button_pressed(nom)
	if tenu and not _tenus.has(cle):
		_tenus[cle] = vaut
		_bouton(vaut, true)
	elif not tenu and _tenus.has(cle):
		_bouton(_tenus[cle], false)
		_tenus.erase(cle)


func _bouton(b: JoyButton, tenu: bool) -> void:
	if bool(_boutons.get(b, false)) == tenu:
		return
	_boutons[b] = tenu
	var e := InputEventJoypadButton.new()
	e.button_index = b
	e.pressed = tenu
	e.pressure = 1.0 if tenu else 0.0
	Input.parse_input_event(e)


func _presser(b: JoyButton) -> void:
	_bouton(b, true)
	_relache.append(_bouton.bind(b, false))


func _axe(a: JoyAxis, valeur: float) -> void:
	valeur = 0.0 if absf(valeur) < 0.08 else valeur
	if absf(float(_axes.get(a, 0.0)) - valeur) < 0.01 and (valeur != 0.0 or float(_axes.get(a, 0.0)) == 0.0):
		return
	_axes[a] = valeur
	var e := InputEventJoypadMotion.new()
	e.axis = a
	e.axis_value = valeur
	Input.parse_input_event(e)


## Le casque s'en va, ou son menu s'ouvre : rien ne reste enfoncé.
func tout_lacher() -> void:
	for b in _relache:
		b.call()
	_relache.clear()
	for k in 2:
		_relacher(k)
		_gachette[k] = false
		_poignee[k] = false
	for b in _boutons:
		_bouton(b, false)
	for a in _axes:
		_axe(a, 0.0)
	_tenus.clear()
	_court = false
	_pare = false
