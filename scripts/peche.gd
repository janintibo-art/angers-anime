extends Node3D
## La pêche à la ligne. Au port de la Fontenelle, Pierre a perdu son slip de rechange : Franky prête sa canne, le roi
## sort une botte, une chaise de jardin, puis un silure qui porte le slip à la moustache. Le slip rendu, Bernadette est
## au roi : il pêche alors au bord de toute eau (donnees/rives.bin) et vend ses poissons à la poissonnière.
## Un seul bouton : lancer, attendre la touche, ferrer, puis mouliner quand le poisson souffle et lâcher quand il tire.
## Rien ne se perd qu'une prise. Les textes : donnees/peche.json ; les répliques de Franky et de Pierre :
## outils/gens/textes/20_port.txt (lignes « q ») ; le décor du port : coins.gd.

const Apparence := preload("res://scripts/apparence.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Casque := preload("res://scripts/casque.gd")
const Sons := preload("res://scripts/sons.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Relief := preload("res://scripts/relief.gd")
const Paquet := preload("res://scripts/paquet.gd")
const Coins := preload("res://scripts/coins.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const DONNEES := "res://donnees/peche.json"
const RIVES := "res://donnees/rives.bin"

enum {REPOS, LANCER, VOL, ATTENTE, TOUCHE, COMBAT, SORTIE, MONTRE, RELACHE}

## Le scion de Bernadette tenue en main, et où sont les mains du roi (outils/blender/coins.py).
const SCION := Vector3(0.0, 1.78, -2.54)
const MAINS := Vector3(0.12, 1.02, -0.40)
## À combien du pliant libre le roi peut lancer, au port ; et jusqu'où porte un lancer, du plus mou au plus beau.
const PORTEE_PORT := 1.8
const LANCER_COURT := 4.6
const LANCER_LONG := 9.4
## Le temps qu'a le roi pour ferrer.
const FERRAGE := 1.5
## Au même endroit, les poissons finissent par se méfier : de combien l'attente s'allonge à chaque prise, et jusqu'où.
const MEFIANCE := 0.7
const MEFIANCE_MAX := 9.0

var histoire: Node3D
var joueur: CharacterBody3D
var textes := {}
## 0 : rien ; 1 : Franky a prêté Bernadette ; 2 : le slip est dans le sac du roi ; 3 : il est rendu, Bernadette est au roi.
var quete := 0
## Combien de prises de la quête sont déjà sorties de l'eau (la botte, la chaise).
var sorties := 0
## Tout ce que le roi a pris depuis toujours : article -> combien.
var prises := {}

var _phase := REPOS
var _t := 0.0
var _appui := false
var _doigts := {}
var _pied := Vector3.ZERO
var _cap := Vector3.FORWARD
var _au_port := false
var _force := 0.5
var _loin := 6.0                 # où est tombé le bouchon, depuis le roi
var _distance := 6.0             # où en est la prise, pendant qu'on la ramène
var _attente := 4.0
var _tension := 0.0
var _tire := false
var _humeur := 0.0               # ce qui reste à la prise de son humeur du moment (elle tire, ou elle souffle)
var _moulin := 0.0
var _mordillage := 0.0
var _prise := ""
var _ratees := 0
var _prises_ici := 0
var _coin := Vector3.INF
var _a_pris := false
var _apres := ""                 # ce qu'on annonce une fois le dialogue fermé
var _bord := false
var _face := false
var _bord_cap := Vector3.FORWARD
var _regard := 0.0
var _dit := ""
var _nom_prise := ""             # « Une botte dépareillée ! »
var _echec := ""                 # le titre d'un raté, le temps de le lire
var _montre := 9.0               # combien de temps la prise se laisse admirer, si l'on ne touche à rien
var _vise := Vector3.ZERO        # ce que regarde la caméra
var _fin := false                # le silure est sorti : il n'y a plus qu'à le regarder repartir

var _canne: Node3D
var _fil: MeshInstance3D
var _bouchon: Node3D
var _chose: Node3D
var _slip: Node3D
var _oeil: Camera3D
var _ecran: CanvasLayer
var _titre: Label
var _consigne: Label
var _jauge: Jauge
var _ranger: Button
# La carte des rives : la distance à la rive, positive dans l'eau.
var _formes := PackedByteArray()
var _table := {}


## La force du lancer, puis la tension du fil.
class Jauge extends Control:
	var valeur := 0.0
	var combat := false
	var reste := 0.0             # ce qu'il reste de fil à reprendre, de 0 à 1

	func _draw() -> void:
		var fond := Color(0.10, 0.08, 0.14, 0.74)
		draw_rect(Rect2(Vector2.ZERO, size), fond)
		var plein := Vector2((size.x - 8.0) * clampf(valeur, 0.0, 1.0), size.y - 8.0 - (10.0 if combat else 0.0))
		var teinte := Color(0.97, 0.80, 0.36)
		if combat:
			teinte = Color(0.47, 0.80, 0.48) if valeur < 0.6 else (Color(0.96, 0.70, 0.26) if valeur < 0.85 else Color(0.90, 0.27, 0.24))
		draw_rect(Rect2(Vector2(4, 4), plein), teinte)
		if combat:
			# Dessous : le chemin qu'il reste à la prise pour arriver au bord.
			draw_rect(Rect2(4, size.y - 10.0, size.x - 8.0, 6.0), Color(0.20, 0.32, 0.48))
			draw_rect(Rect2(4, size.y - 10.0, (size.x - 8.0) * clampf(1.0 - reste, 0.0, 1.0), 6.0), Color(0.56, 0.78, 0.96))
			draw_rect(Rect2(4.0 + (size.x - 8.0) * 0.85, 2.0, 2.0, plein.y + 4.0), Color(1, 1, 1, 0.55))


func preparer(p_histoire: Node3D) -> void:
	histoire = p_histoire
	joueur = histoire.joueur
	textes = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))
	var paquet := Paquet.new()
	if paquet.ouvrir(RIVES):
		_table = paquet.table
		_formes = paquet.octets("formes")
	set_process_input(false)


func etat() -> Dictionary:
	return {"quete": quete, "sorties": sorties, "prises": prises}


## Le nom d'une prise : celui de l'article du sac, ou le sien si elle n'y va pas (la chaise, le silure).
func nom_de(id: String) -> String:
	return String((histoire.survie.article(id) as Dictionary).get("nom", (textes["prises"][id] as Dictionary).get("nom", id)))


## Combien de sortes de prises le roi a déjà sorties de l'eau (le carnet de pêche, page_quetes.gd).
func especes() -> int:
	var n := 0
	for id: String in textes["prises"]:
		n += int(int(prises.get(id, 0)) > 0)
	return n


## Un règne peut venir d'un autre jeu, d'un grimoire, ou de travers : on ne garde que ce qu'on comprend.
func charger(s: Dictionary) -> void:
	quete = clampi(int(s.get("quete", 0)), 0, 3)
	sorties = clampi(int(s.get("sorties", 0)), 0, (textes["quete"] as Array).size() - 1)
	prises = {}
	if s.get("prises") is Dictionary:
		for id in s["prises"]:
			if (textes["prises"] as Dictionary).has(id):
				prises[id] = maxi(int(s["prises"][id]), 0)
	if histoire.coins:
		histoire.coins.hisser(quete >= 3)
		histoire.coins.montrer_la_chaise(sorties >= 2 or quete >= 2)


func occupe() -> bool:
	return _phase != REPOS


# --- La quête du slip ------------------------------------------------------------------------------------------------

## Ce que le roi peut dire de plus à Franky ou à Pierre : {"sujet", "debut", "noeuds"}, ou rien.
func affaire(id: String) -> Dictionary:
	if not id in ["franky", "pierre"] or quete >= 3:
		return {}
	var scene := []
	var sujet := "slip_aide"
	var effet := ""
	if quete == 0:
		scene = [["pierre", "appel"], ["franky", "pret"]] if id == "pierre" else [["franky", "pret"]]
		effet = "accepter"
	elif quete == 1:
		sujet = "slip_lecon"
		scene = [[id, "encore" if id == "pierre" else "lecon"]]
	else:
		sujet = "slip_rendu"
		scene = [["pierre", "rendu"], ["franky", "cadeau"]] if id == "pierre" else [["franky", "a_pierre"]]
		effet = "rendre" if id == "pierre" else ""
	var bulles := []
	for x in scene:
		var c: Cerveau = histoire.rumeur.cerveaux.get(x[0])
		if c == null:
			return {}
		for t in (c.dit.get("quete", {}) as Dictionary).get(x[1], []):
			bulles.append({"qui": c.nom(), "texte": t, "bande": c.id})
	if bulles.is_empty():
		return {}
	var noeuds := {}
	for k in bulles.size():
		if k + 1 < bulles.size():
			bulles[k]["suite"] = "peche_%d" % (k + 1)
		noeuds["peche_%d" % k] = bulles[k]
	if effet != "":
		bulles[-1]["effets"] = ["peche:" + effet]
	return {"sujet": sujet, "debut": "peche_0", "noeuds": noeuds}


## Ce qu'une scène écrite déclenche (histoire.gd, « peche:… »).
func effet(quoi: String) -> void:
	if quoi == "accepter" and quete == 0:
		quete = 1
		_apres = "debut_quete"
		Sons.jouer("jingle_quete", -4.0)
	elif quoi == "rendre" and quete == 2:
		quete = 3
		var survie: Node = histoire.survie
		survie.retirer("slip")
		if not survie.ajouter("canne"):
			survie.sac["canne"] = int(survie.sac.get("canne", 0)) + 1        # un présent ne se refuse pas, même le sac plein
		for x in [["pierre", 24.0], ["franky", 15.0]]:
			var c: Cerveau = histoire.rumeur.cerveaux.get(x[0])
			if c:
				histoire.rumeur.connaitre(c.id)
				histoire.rumeur.aimer(c, x[1])
		histoire.coins.hisser(true)
		Rumeur.fait("slip")
		Sons.jouer("jingle_quete", -3.0)
		_apres = "cadeau"


func apres_dialogue() -> void:
	if _apres != "":
		histoire.annoncer(_mot(_apres), 7.0)
		_apres = ""


# --- Où l'on peut pêcher ----------------------------------------------------------------------------------------------

## Le roi est au pliant libre du port, avec la canne prêtée, ou la sienne : la pêche passe avant le reste.
func au_port() -> bool:
	if _phase != REPOS or histoire.coins == null or (histoire.coins.port as Dictionary).is_empty():
		return false
	if quete != 1 and not (quete >= 3 and _a_la_canne()):
		return false
	var d: Vector3 = joueur.global_position - (histoire.coins.port["roi"] as Vector3)
	return Vector2(d.x, d.z).length() < PORTEE_PORT and absf(d.y) < 1.5


## Le roi a Bernadette dans son sac, et il regarde l'eau, à ses pieds.
func au_bord() -> bool:
	return quete >= 3 and _phase == REPOS and _bord and _face and _a_la_canne()


func _a_la_canne() -> bool:
	return int(histoire.survie.sac.get("canne", 0)) > 0


## La distance à la rive la plus proche : positive dans l'eau, négative sur terre (-99 hors de la carte).
func rive(x: float, z: float) -> float:
	if _formes.is_empty():
		return -99.0
	var pas := float(_table["pas"])
	var large := int(_table["colonnes"])
	var u := (x - float(_table["x0"])) / pas
	var v := (z - float(_table["z0"])) / pas
	var i := int(floor(u))
	var j := int(floor(v))
	if i < 0 or j < 0 or i >= large - 1 or j >= int(_table["rangs"]) - 1:
		return -99.0
	var a := u - i
	var b := v - j
	var k := (j * large + i) * 4 + 2
	var haut := lerpf(float(_formes[k]), float(_formes[k + 4]), a)
	var bas := lerpf(float(_formes[k + large * 4]), float(_formes[k + large * 4 + 4]), a)
	var bornes: Array = _table["rive"]
	return lerpf(haut, bas, b) / 255.0 * (float(bornes[1]) - float(bornes[0])) + float(bornes[0])


## Y a-t-il de l'eau à portée de lancer, et de quel côté ?
func _voir_la_rive() -> void:
	_bord = false
	var p := joueur.global_position
	var d := rive(p.x, p.z)
	if d < -7.0 or d > 4.0 or not joueur.is_on_floor():
		return
	var pente := Vector2(rive(p.x + 5.0, p.z) - rive(p.x - 5.0, p.z), rive(p.x, p.z + 5.0) - rive(p.x, p.z - 5.0))
	if pente.length() < 0.5:
		return
	pente = pente.normalized()
	for loin: float in [LANCER_COURT + 1.4, LANCER_LONG + 1.0]:
		var x := p.x + pente.x * loin
		var z := p.z + pente.y * loin
		# De l'eau pour de bon, et pas dix mètres plus bas que le roi (un quai, un pont).
		if rive(x, z) < 2.0 or p.y - Relief.hauteur(x, z) > 4.5:
			return
	_bord = true
	_bord_cap = Vector3(pente.x, 0.0, pente.y)
	# Le bouton « pêcher » ne vient que si le roi se tourne vers l'eau : on ne l'a pas sous le nez tout le long d'un quai.
	_face = d > -5.0 and (-(joueur.get("corps_visuel") as Node3D).global_basis.z).dot(_bord_cap) > 0.35


## Depuis le sac (« Pêcher ») : on ferme le livre, et on lance si l'eau est là.
func depuis_le_sac() -> void:
	if quete < 3:
		histoire.survie.dire(_mot("pas_la_canne"))
		return
	_voir_la_rive()
	if not _bord:
		histoire.survie.dire(_mot("pas_d_eau"))
		return
	var menu: Node = histoire.principal.menu
	if menu and menu.ouvert:
		menu.fermer()
	commencer.call_deferred(true)


# --- La partie de pêche ------------------------------------------------------------------------------------------------

## « de_son_sac » : le roi a sorti la canne lui-même, il n'a pas besoin de regarder l'eau d'abord.
func commencer(de_son_sac := false) -> bool:
	if _phase != REPOS or histoire.occupe():
		return false
	_au_port = au_port()
	if not _au_port and not au_bord() and not (de_son_sac and _bord and quete >= 3 and _a_la_canne()):
		return false
	if _au_port:
		_pied = histoire.coins.port["roi"]
		_cap = histoire.coins.port["eau"]
		joueur.global_position = _pied
	else:
		_pied = joueur.global_position
		_cap = _bord_cap
	if _coin.distance_to(_pied) > 120.0:
		_coin = _pied
		_prises_ici = 0
	_a_pris = false
	_ratees = 0
	_doigts = {}
	_appui = false
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	var angle := atan2(-_cap.x, -_cap.z)
	(joueur.get("corps_visuel") as Node3D).rotation.y = angle
	joueur.call("tenir", "barre")
	histoire.call("_alleger", true)
	_canne = Coins.objet("bernadette", false)
	add_child(_canne)
	_canne.rotation.y = angle
	_canne.position = _pied + Basis(Vector3.UP, angle) * MAINS
	_fil = Coins.fil()
	add_child(_fil)
	_bouchon = Coins.bouchon()
	add_child(_bouchon)
	if not Casque.en_ville():
		_oeil = Camera3D.new()
		_oeil.fov = 58.0
		_oeil.near = 0.08
		add_child(_oeil)
		var droite := _cap.cross(Vector3.UP)
		var tete := _pied + Vector3(0, 1.6, 0)
		var ou := _pied - _cap * 3.3 + droite * 1.9 + Vector3(0, 2.35, 0)
		var rayon := PhysicsRayQueryParameters3D.create(tete, ou, 1, [joueur.get_rid()])
		var mur := get_world_3d().direct_space_state.intersect_ray(rayon)
		if not mur.is_empty():
			ou = tete.lerp(mur["position"], 0.85)
		_vise = _large()
		_oeil.look_at_from_position(ou, _vise)
		_oeil.current = true
	_batir_l_ecran()
	set_process_input(true)
	_passer(LANCER)
	return true


## On range tout, et le roi retrouve ses jambes.
func ranger() -> void:
	if _phase == REPOS:
		return
	_phase = REPOS
	set_process_input(false)
	for n in [_canne, _fil, _bouchon, _chose, _slip, _oeil, _ecran]:
		if n != null and is_instance_valid(n):
			n.queue_free()
	_canne = null
	_fil = null
	_bouchon = null
	_chose = null
	_slip = null
	_oeil = null
	_ecran = null
	joueur.call("lacher")
	histoire.rendre_la_main()
	histoire.coins.montrer_la_chaise(sorties >= 2 or quete >= 2)
	if _a_pris:
		Rumeur.fait("peche")
	histoire.sauvegarder()


func _batir_l_ecran() -> void:
	_ecran = CanvasLayer.new()
	_ecran.layer = 26
	add_child(_ecran)
	_titre = _ligne(40, -312.0, -248.0)
	_consigne = _ligne(20, -186.0, -152.0)
	_consigne.modulate = Color(1, 1, 1, 0.9)
	_jauge = Jauge.new()
	_jauge.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_jauge.offset_left = -190.0
	_jauge.offset_right = 190.0
	_jauge.offset_top = -238.0
	_jauge.offset_bottom = -196.0
	_jauge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ecran.add_child(_jauge)
	_ranger = Button.new()
	_ranger.text = String(textes["titres"]["ranger"])
	_ranger.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_ranger.offset_left = -300.0
	_ranger.offset_right = -24.0
	_ranger.offset_top = 96.0
	_ranger.offset_bottom = 156.0
	_ranger.focus_mode = Control.FOCUS_NONE
	_ranger.visible = Tactile.actif() or not Casque.actif()
	_ranger.pressed.connect(_vouloir_ranger)
	_ecran.add_child(_ranger)


func _ligne(taille: int, haut: float, bas: float) -> Label:
	var l := Label.new()
	l.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	l.offset_top = haut
	l.offset_bottom = bas
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Apparence.sur_l_image(l, taille)
	_ecran.add_child(l)
	return l


func _mot(cle: String, mots := {}) -> String:
	return Repliques.tirer("peche/" + cle, textes["dits"][cle]).format(mots)


func _consigner(cle: String) -> void:
	var c: Array = textes["consignes"][cle]
	_consigne.text = String(c[1]) if Tactile.actif() else Casque.dire(String(c[0]))


## Une réplique de quête de Franky ou de Pierre, dite tout haut : [[qui, clé]…]. Rend le temps qu'elle reste à l'écran.
func _commenter(lignes: Array) -> float:
	var voix := []
	var ecrit := PackedStringArray()
	for x in lignes:
		var c: Cerveau = histoire.rumeur.cerveaux.get(x[0])
		if c == null:
			continue
		for t in (c.dit.get("quete", {}) as Dictionary).get(x[1], []):
			voix.append([c.nom(), t, c.id])
			ecrit.append("%s : « %s »" % [c.nom(), t])
	if voix.is_empty():
		return 0.0
	var duree := 3.0 + "".join(ecrit).length() / 16.0
	histoire.annoncer("\n".join(ecrit), duree, voix)
	return duree


func _passer(phase: int) -> void:
	_phase = phase
	_t = 0.0
	_jauge.visible = phase in [LANCER, COMBAT]
	_jauge.combat = phase == COMBAT
	match phase:
		LANCER:
			_titre.text = String(textes["titres"][_echec if _echec != "" else "lancer"])
			_consigner("lancer")
			_bouchon.visible = false
			_fil.visible = false
			if _chose:
				_chose.queue_free()
				_chose = null
				_slip = null
				histoire.coins.montrer_la_chaise(sorties >= 2 or quete >= 2)
		VOL:
			_titre.text = ""
			_consigne.text = ""
			_bouchon.visible = true
			_fil.visible = true
			_echec = ""
			Sons.jouer("lancer", -9.0)
		ATTENTE:
			_titre.text = String(textes["titres"]["attente"])
			_consigner("attente")
			_mordillage = randf_range(1.0, 2.2)
		TOUCHE:
			_titre.text = String(textes["titres"]["touche"])
			_consigner("touche")
			Sons.jouer("plouf", -9.0, 1.35)
			Sons.jouer("grelots_0", -9.0)
			Casque.vibrer(1, 0.8, 0.15)
			if OS.has_feature("mobile"):
				Input.vibrate_handheld(110, 0.7)
		COMBAT:
			_titre.text = ""
			_tension = 0.2
			_distance = _loin
			_tire = false
			_humeur = randf_range(0.9, 1.5)
			_moulin = 0.0
			Sons.jouer("frein", -11.0)
		SORTIE:
			_titre.text = ""
			_consigne.text = ""
			Sons.jouer("plouf", -7.0)
		MONTRE:
			_titre.text = _nom_prise
			_consigner("montre")
		RELACHE:
			_titre.text = ""
			_consigne.text = ""


func _process(dt: float) -> void:
	if _phase == REPOS:
		_regard -= dt
		if _regard <= 0.0:
			_regard = 0.3
			if quete >= 3 and histoire.pret and not histoire.occupe() and _a_la_canne():
				_voir_la_rive()
			else:
				_bord = false
		return
	_t += dt
	match _phase:
		LANCER:
			if _echec != "" and _t > 1.7:
				_echec = ""
				_titre.text = String(textes["titres"]["lancer"])
			# La canne part en arrière, et la jauge va et vient.
			_force = 0.5 - 0.5 * cos(_t * TAU / 1.7)
			_jauge.valeur = _force
			_canne.rotation.x = 0.18 + 0.55 * _force
		VOL:
			var u := clampf(_t / 0.7, 0.0, 1.0)
			_canne.rotation.x = lerpf(0.18 + 0.55 * _force, -0.22, clampf(u * 3.0, 0.0, 1.0)) + 0.22 * clampf(u * 2.0 - 1.0, 0.0, 1.0)
			var arrivee := _sur_l_eau(_loin)
			var depart := _bout()
			_bouchon.position = depart.lerp(arrivee, u) + Vector3(0, 2.0 * sin(u * PI), 0)
			Coins.tirer(_fil, _bout(), _bouchon.position)
			if u >= 1.0:
				Sons.jouer("plouf", -13.0, 1.6)
				_passer(ATTENTE)
		ATTENTE:
			var p := _sur_l_eau(_loin)
			_mordillage -= dt
			var creux := 0.0
			if _mordillage < 0.0:
				# Ça goûte : le bouchon tressaille, sans plonger.
				creux = 0.035 * sin(_mordillage * 40.0)
				if _mordillage < -0.35:
					_mordillage = randf_range(1.2, 2.6)
					Sons.jouer("glop", -17.0)
			_poser_le_bouchon(p + Vector3(0.03 * sin(_t * 0.9), 0.012 * sin(_t * 2.3) - creux, 0.03 * cos(_t * 0.7)))
			if _t > _attente:
				_passer(TOUCHE)
		TOUCHE:
			var p := _sur_l_eau(_loin)
			_poser_le_bouchon(p + Vector3(0.05 * sin(_t * 31.0), -0.11, 0.05 * cos(_t * 27.0)))
			if _t > FERRAGE:
				_rater("trop_tard")
		COMBAT:
			_ramener(dt)
		SORTIE:
			var u := clampf(_t / 0.8, 0.0, 1.0)
			_canne.rotation.x = lerpf(_canne.rotation.x, 0.55, minf(dt * 6.0, 1.0))
			if _chose:
				var depart := _sur_l_eau(1.2)
				_chose.position = depart.lerp(_presentoir(), u) + Vector3(0, 0.9 * sin(u * PI), 0)
				_chose.rotation.y += dt * 5.0
				Coins.tirer(_fil, _bout(), _chose.position)
			if u >= 1.0:
				_passer(MONTRE)
		MONTRE:
			if _chose:
				_chose.rotation.y += dt * 1.2
				_chose.position = _presentoir() + Vector3(0, 0.04 * sin(_t * 2.0), 0)
				Coins.tirer(_fil, _bout(), _chose.position + Vector3(0, 0.12, 0))
			if _t > _montre:
				_suite()
		RELACHE:
			# Le silure retourne à l'eau ; le slip reste au bout du fil.
			var u := clampf(_t / 0.7, 0.0, 1.0)
			if _chose and _chose.visible:
				_chose.position = _presentoir().lerp(_sur_l_eau(2.4, 0.6), u) + Vector3(0, 0.5 * sin(u * PI), 0)
				_chose.rotation.x = -1.2 * u
				if u >= 1.0:
					_chose.visible = false
					Sons.jouer("plouf", -6.0, 0.8)
			if _slip:
				_slip.rotation.y += dt * 1.6
			if _t > 2.3:
				_rendre_le_silure()
	_jauge.queue_redraw()
	if _oeil:
		# La caméra regarde l'eau, puis vient voir la prise de près.
		var pres: bool = _phase in [SORTIE, MONTRE, RELACHE] and _chose != null
		_vise = _vise.lerp(_presentoir() - Vector3(0, 0.45, 0) if pres else _large(), minf(dt * 3.2, 1.0))
		_oeil.fov = lerpf(_oeil.fov, 27.0 if pres else 58.0, minf(dt * 3.2, 1.0))
		_oeil.look_at(_vise)


## Le bout du scion, où qu'en soit la canne.
func _bout() -> Vector3:
	return _canne.transform * SCION


func _sur_l_eau(loin: float, de_cote := 0.0) -> Vector3:
	var p := _pied + _cap * loin + _cap.cross(Vector3.UP) * de_cote
	return Vector3(p.x, Relief.hauteur(p.x, p.z), p.z)


## Où la prise se laisse admirer : à main droite du roi, du côté de la caméra.
func _presentoir() -> Vector3:
	return _pied + _cap * 0.35 + _cap.cross(Vector3.UP) * 1.25 + Vector3(0, 1.45, 0)


func _large() -> Vector3:
	return _pied + _cap * 5.2 + Vector3(0, 0.1, 0)


func _poser_le_bouchon(p: Vector3) -> void:
	_bouchon.position = p
	_fil.visible = true
	Coins.tirer(_fil, _bout(), p + Vector3(0, 0.14, 0))


## La prise et le roi se disputent le fil.
func _ramener(dt: float) -> void:
	var fiche: Dictionary = textes["prises"][_prise]
	var v := float(fiche["vigueur"])
	var chose := v < 0.05
	_humeur -= dt
	if _humeur <= 0.0 and not chose:
		_tire = not _tire
		_humeur = randf_range(0.7, 1.1) + 0.5 * v if _tire else randf_range(1.5, 2.6) - 0.5 * v
		if _tire:
			Sons.jouer("frein", -11.0, 0.9 + 0.3 * v)
			Casque.vibrer(1, 0.4 + 0.4 * v, 0.2)
	if _appui:
		if chose:
			# Une botte, une chaise : ça ne se débat pas, ça pèse. On mouline par à-coups.
			_distance -= 1.2 * dt
			_tension += 0.46 * dt
		elif _tire:
			_distance -= 0.2 * dt
			_tension += (0.45 + 0.35 * v) * dt
		else:
			# Quand il souffle, le fil se tend sans danger : on peut mouliner tant qu'on veut.
			_distance -= (2.2 - 0.9 * v) * dt
			_tension = move_toward(_tension, 0.35 + 0.15 * v, 0.5 * dt)
		_moulin -= dt
		if _moulin <= 0.0:
			_moulin = 0.34
			Sons.jouer("moulinet", -13.0, 0.9 + 0.35 * _tension)
	else:
		_tension -= 0.78 * dt
		_distance += (0.06 if chose else (0.10 + 0.15 * v if not _tire else 0.25 + 0.30 * v)) * dt
	_tension = maxf(_tension, 0.0)
	_jauge.valeur = _tension
	_jauge.reste = clampf((_distance - 1.2) / maxf(_loin - 1.2, 0.5), 0.0, 1.0)
	_consigner("lourd" if chose else ("tire" if _tire else "souffle"))
	_titre.text = String(textes["titres"]["tire"]) if _tire and not chose else ""
	_canne.rotation.x = lerpf(_canne.rotation.x, 0.10 + 0.55 * _tension, minf(dt * 8.0, 1.0))
	var zigzag := (0.55 * v * sin(_t * 7.0) if _tire else 0.18 * v * sin(_t * 2.2))
	_poser_le_bouchon(_sur_l_eau(_distance, zigzag) + Vector3(0, -0.06, 0))
	if _tension >= 1.0:
		Sons.jouer("fil_lache_%d" % randi_range(0, 5), -6.0)
		_rater("casse")
	elif _distance > _loin + 3.5:
		_rater("echappe")
	elif _distance <= 1.2:
		_sortir()


func _rater(pourquoi: String) -> void:
	_ratees += 1
	_dit = _mot(pourquoi)
	_echec = pourquoi if (textes["titres"] as Dictionary).has(pourquoi) else ""
	if _au_port and pourquoi in ["casse", "echappe"]:
		_commenter([["franky", "rate%d" % randi_range(1, 3)]])
	else:
		histoire.annoncer(_dit, 4.5)
	if pourquoi == "trop_tard" and _ratees < 6:
		# Il revient vite : on ne relance pas pour si peu.
		_attente = randf_range(1.4, 2.8)
		_passer(ATTENTE)
	else:
		_passer(LANCER)


## La prise sort de l'eau. Tout est acquis dès cet instant : ranger la canne ne fait rien perdre.
func _sortir() -> void:
	var fiche: Dictionary = textes["prises"][_prise]
	_chose = Coins.objet(String(fiche["modele"]), false)
	_chose.scale = Vector3.ONE * float(fiche["taille"])
	add_child(_chose)
	_chose.position = _sur_l_eau(1.2)
	_bouchon.visible = false
	var survie: Node = histoire.survie
	var article: Dictionary = survie.article(_prise)
	_nom_prise = ("Une %s !" if fiche.get("une", false) else "Un %s !") % nom_de(_prise)
	_montre = 9.0
	var de_quete := _au_port and quete == 1
	if _prise == "silure":
		# Le slip de Pierre, accroché à la moustache.
		_slip = Coins.objet("slip", false)
		_slip.position = Vector3(0.74, 0.02, 0.0)
		_slip.rotation.y = PI * 0.5
		_chose.add_child(_slip)
		_montre = _commenter([["franky", "silure"], ["pierre", "silure"]]) + 1.0
		prises[_prise] = int(prises.get(_prise, 0)) + 1
		if de_quete:
			_fin = true
			quete = 2
			if not survie.ajouter("slip"):
				survie.sac["slip"] = 1        # il ne pèse rien, et il n'est pas à nous
	elif _prise == "chaise":
		_commenter([["franky", "chaise"]])
		prises[_prise] = int(prises.get(_prise, 0)) + 1
	else:
		var dit := String(article.get("texte", ""))
		if survie.ajouter(_prise):
			prises[_prise] = int(prises.get(_prise, 0)) + 1
		else:
			dit = _mot("plein")
		if de_quete and _prise == "botte":
			_commenter([["franky", "botte"]])
		else:
			histoire.annoncer(dit, 6.0)
	if de_quete and not _fin:
		sorties = mini(sorties + 1, (textes["quete"] as Array).size() - 1)
	_a_pris = true
	_prises_ici += 1
	Sons.jouer("jingle_objet" if _prise != "silure" else "jingle_bon", -5.0)
	_passer(SORTIE)


## Après une prise : la suivante ; ou le silure repart, et laisse le slip.
func _suite() -> void:
	if _fin:
		_passer(RELACHE)
		if _slip and _chose:
			# Le slip quitte la moustache : il reste au bout du fil.
			var ou := _slip.global_transform
			_chose.remove_child(_slip)
			add_child(_slip)
			_slip.global_transform = ou
			_slip.position = _presentoir()
		return
	if _prise == "chaise" and _au_port:
		histoire.annoncer(_mot("chaise"), 6.0)
	_passer(LANCER)


## Fin de la partie de pêche de la quête : le roi a le slip.
func _rendre_le_silure() -> void:
	_fin = false
	ranger()
	Sons.jouer("jingle_quete", -4.0)
	histoire.annoncer(_mot("silure"), 8.0)


## Ce qui mord cette fois-ci.
func _choisir_la_prise() -> String:
	if _au_port and quete == 1:
		return String((textes["quete"] as Array)[sorties])
	var lot := []
	var total := 0.0
	for id: String in textes["prises"]:
		var f: Dictionary = textes["prises"][id]
		# Les gros se tiennent au large : un beau lancer les trouve.
		var chance := float(f["chance"]) * maxf(1.0 + (_force - 0.5) * 2.0 * float(f.get("large", 0.0)), 0.1)
		if chance > 0.0:
			lot.append([id, chance])
			total += chance
	var tire := randf() * total
	for x in lot:
		tire -= float(x[1])
		if tire <= 0.0:
			return x[0]
	return lot[0][0]


func _appuye() -> void:
	match _phase:
		LANCER:
			if _t < 0.3:
				return
			_loin = lerpf(LANCER_COURT, LANCER_LONG, _force)
			_prise = _choisir_la_prise()
			# Le bob de pêcheur presse le poisson ; un coin trop pêché le rend méfiant.
			_attente = randf_range(2.6, 6.0) * float(histoire.survie.effet_habits("peche", 1.0)) + minf(_prises_ici * MEFIANCE, MEFIANCE_MAX)
			if _au_port:
				_attente = minf(_attente, 4.5)
			elif _prises_ici == 7:
				histoire.annoncer(_mot("coin_vide"), 5.0)
			_passer(VOL)
		ATTENTE:
			if _t > 0.7:
				_rater("trop_tot")
		TOUCHE:
			if _au_port and _prise == "silure":
				_commenter([["pierre", "touche"]])
			_passer(COMBAT)
		MONTRE:
			if _t > 1.1:
				_suite()


func _vouloir_ranger() -> void:
	if _phase == REPOS:
		return
	if _fin:
		_rendre_le_silure()
		return
	if not _phase in [LANCER, SORTIE, MONTRE]:
		histoire.annoncer(_mot("ranger"), 3.0)
	ranger()


func _sur_le_bouton(p: Vector2) -> bool:
	return _ranger != null and _ranger.visible and _ranger.get_global_rect().has_point(p)


func _input(event: InputEvent) -> void:
	if _phase == REPOS:
		return
	var presse := false
	var lache := false
	if event is InputEventScreenTouch:
		if _sur_le_bouton(event.position):
			return
		if event.pressed:
			_doigts[event.index] = true
			presse = true
		else:
			_doigts.erase(event.index)
			lache = _doigts.is_empty()
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if _sur_le_bouton(event.position):
			return
		presse = event.pressed
		lache = not event.pressed
	elif event.is_action_pressed(&"interagir") or event.is_action_pressed(&"ui_accept"):
		presse = not event.is_echo()
	elif event.is_action_released(&"interagir") or event.is_action_released(&"ui_accept"):
		lache = true
	elif event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		_vouloir_ranger()
		return
	elif not (event is InputEventKey or event is InputEventJoypadButton):
		return
	get_viewport().set_input_as_handled()
	if presse:
		_appui = true
		_appuye()
	if lache:
		_appui = false
