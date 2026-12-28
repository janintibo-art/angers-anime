extends RefCounted
## Le casque (Quest 3, PCVR), vu du reste du jeu. Le jeu entier tourne derrière un écran flottant que porte la monture
## (monture.gd) ; ici, on répond à ceux qui ont besoin de savoir : y a-t-il un casque, est-on dans la ville ou au
## spectacle, où tombe un point du monde sur l'écran, et quel bouton remplace la touche E. Sans casque, rien ne change.

const SCENE := "res://scenes/casque.tscn"
## Le corps du roi vit sur cette couche : ses propres yeux ne la voient pas ; les autres caméras et les ombres, si.
const COUCHE_DU_ROI := 1 << 19
## Au-delà, le casque ne dessine plus rien ; principal.gd arrête l'horizon juste avant.
const LOIN := 1700.0
## On va un peu moins vite quand on est le roi : à hauteur d'yeux, la même allure paraît le double.
const ALLURE := 0.8
## Les touches du clavier citées dans les consignes, avec les mots du casque.
const BOUTONS := {"Q et D, ou les flèches": "Stick gauche", "Q et D": "Stick gauche", "I : le sac, M : la carte": "Y : le livre du roi", "F1 : les touches": "Bouton Menu, puis Réglages : les boutons", "Souris ou flèches": "Main droite, ou stick gauche", "E ou clic": "Gâchette",
	"E ou Espace": "Gâchette", "1, 2, 3 : répondre": "Gâchette : répondre", "1 à 4 : choisir": "Gâchette : choisir", "E": "X", "Entrée": "A",
	"Espace": "A", "Échap": "B", "Clic gauche": "Gâchette droite", "Clic droit": "Gâchette gauche", "Clic": "Gâchette", "R": "Poignée droite",
	"B": "Poignée gauche", "G": "Poignée gauche", "F1": "Bouton Menu, puis Réglages"}

## La monture, ou rien : elle se pose ici elle-même.
static var porte: Node3D = null
## Le nom de l'interface qu'il parle ; les essais ont la leur (tests/faux_casque.gd).
static var marque := "OpenXR"
static var _touches: RegEx


static func actif() -> bool:
	return porte != null and is_instance_valid(porte)


## Vrai quand on regarde par les yeux du roi ; faux au spectacle, et sans casque.
static func en_ville() -> bool:
	return actif() and porte.en_ville


## La version VR (étiquette d'export « vr »), ou un essai avec `--xr-mode on -- --vr`.
static func voulu() -> bool:
	return OS.has_feature("vr") or OS.get_cmdline_user_args().has("--vr")


## Au démarrage : le jeu lancé tout seul passe derrière l'écran du casque. Faux s'il n'y a pas de casque : il se joue sur l'écran.
static func enfiler(principal: Node) -> bool:
	var arbre := principal.get_tree()
	if actif() or arbre.current_scene != principal or not voulu():
		return false
	print("Version VR : %s, OpenXR dans les réglages : %s" % [OS.has_feature("vr"), ProjectSettings.get_setting("xr/openxr/enabled")])
	var xr := XRServer.find_interface(marque)
	if xr == null or not xr.is_initialized():
		push_warning("OpenXR indisponible : démarrage en mode écran.")
		return false
	arbre.change_scene_to_file.call_deferred(SCENE)
	return true


## Où tombe ce point du monde sur l'écran, dans les mesures du jeu.
static func point(camera: Camera3D, p: Vector3) -> Vector2:
	return porte.ecran.point_du_monde(p) if en_ville() else camera.unproject_position(p)


## Une consigne écrite pour le clavier, dite avec les boutons du casque.
static func dire(phrase: String) -> String:
	if not actif() or phrase == "":
		return phrase
	if _touches == null:
		var mots := BOUTONS.keys()
		mots.sort_custom(func(a: String, b: String) -> bool: return a.length() > b.length())
		_touches = RegEx.create_from_string("(?<![\\p{L}\\d])(%s)(?![\\p{L}\\d])" % "|".join(mots))
	var dite := ""
	var ici := 0
	for m in _touches.search_all(phrase):
		dite += phrase.substr(ici, m.get_start() - ici) + String(BOUTONS[m.get_string()])
		ici = m.get_end()
	return dite + phrase.substr(ici)


## La ville se dessine sur l'écran le temps d'une photo (l'image d'un règne) ; en ville, l'écran ne porte que l'écrit.
static func poser(oui: bool) -> void:
	if actif():
		porte.poser_pour_la_photo(oui)


## La finesse du décor sur la toile, comparée à celle de l'écrit : le Quest dessine la ville un peu moins finement que les mots.
static func part_du_decor() -> float:
	return 0.7 if actif() and porte.leger else 1.0


## Les vues à régler ensemble : celle du jeu, et les yeux du casque s'il y en a un.
static func vues(principal: Node) -> Array[Viewport]:
	var r: Array[Viewport] = [principal.get_viewport()]
	if actif():
		r.append(porte.get_viewport())
	return r


## Une petite secousse dans la main (0 la gauche, 1 la droite), de 0 à 1.
static func vibrer(main: int, force: float, duree := 0.08) -> void:
	if actif():
		porte.vibrer(main, force, duree)
