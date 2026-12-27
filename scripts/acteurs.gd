extends Node
## Le jeu des personnages. Ceux de l'histoire ont chacun leur pose et leurs manies quand ils attendent, leur mine et
## leurs mains quand ils parlent. Dans la rue, les passants les plus proches suivent le roi des yeux : ils s'étonnent,
## sourient, et parfois le saluent.

const Perso := preload("res://scripts/personnage.gd")
const Effets := preload("res://scripts/effets.gd")

## Modèle -> [pose tenue, gestes qui passent, secondes entre deux gestes].
const MANIES := {
	"agent": ["repos", ["regarder_autour", "bras_croises", "telephone", "mains_hanches"], 6.0],
	"tampon": ["repos", ["tamponner", "tamponner", "bras_croises", "regarder_autour", "hausser"], 4.5],
	"boulangere": ["repos", ["servir", "content", "mains_hanches"], 6.0],
	"libraire": ["repos", ["col", "bras_croises", "regarder_autour"], 7.0],
	"cafetier": ["repos", ["servir", "bras_croises", "mains_hanches"], 6.0],
	"fleuriste": ["repos", ["servir", "content", "regarder_autour"], 6.0],
	"epicier": ["repos", ["servir", "mains_hanches", "bras_croises"], 6.0],
	"vendeuse": ["repos", ["telephone", "mains_hanches", "servir"], 6.0],
	"rolistre": ["repos", ["bras_croises", "mains_hanches", "regarder_autour"], 7.0],
	"mangaka": ["repos", ["bras_croises", "regarder_autour"], 8.0],
	"clovis": ["selfie", ["content", "pointer", "telephone"], 6.0],
	"snob": ["bras_croises", ["col", "hausser", "regarder_autour"], 7.0],
	"ado": ["telephone", ["regarder_autour", "content"], 8.0],
	"retraitee": ["repos", ["regarder_autour", "saluer"], 8.0],
	"directeur": ["repos", ["expliquer", "col", "regarder_autour"], 5.0],
	"souffleur": ["repos", ["regarder_autour", "hausser"], 7.0],
	"brigadiere": ["mains_hanches", ["tamponner", "bras_croises", "regarder_autour"], 6.0],
	"griotte": ["repos", ["regarder_autour", "regarder_autour", "col", "hausser"], 5.0],
	"soeur_octave": ["repos", ["regarder_autour", "col", "content", "mains_hanches", "regarder_autour"], 5.5],
	"mina": ["mains_hanches", ["regarder_autour", "expliquer", "bras_croises", "content", "regarder_autour"], 5.5],
	"chauffeuse": ["bras_croises", ["regarder_autour", "mains_hanches"], 7.0],
	"chef_gare": ["repos", ["regarder_autour", "col", "mains_hanches"], 6.0],
	"gens_regine": ["mains_hanches", ["regarder_autour", "bras_croises", "tamponner"], 6.0],
	"gens_taurin": ["repos", ["regarder_autour", "servir", "hausser"], 7.0],
	"gens_celestin": ["repos", ["servir", "content", "regarder_autour"], 5.0],
	"gens_honorine": ["repos", ["tamponner", "col", "mains_hanches", "tamponner", "regarder_autour"], 5.5],
	"gens_seraphin": ["repos", ["hausser", "regarder_autour", "bras_croises"], 7.5],
	"gens_blondine": ["mains_hanches", ["servir", "regarder_autour", "servir", "saluer"], 6.0],
}
## Les mains de quelqu'un qui parle, quand la réplique ne demande rien de précis.
const MAINS := ["parler", "expliquer", "parler", "parler", "mains_hanches", "expliquer"]
## Combien de têtes se tournent à la fois vers le roi, et jusqu'où.
const CURIEUX := 4
## Les humeurs assez fortes pour qu'un signe de manga s'affiche à côté de la tête ; les autres se lisent sur le visage.
const EXCLAMEES := ["surprise", "colere", "peur", "inquiet", "sonne", "joie"]
const PORTEE := 7.0
## À table, chez un ami : ce que font les mains de ceux qui écoutent.
const MANIES_A_TABLE := ["regarder_autour", "col", "content", "hausser"]
const MANIES_DEBOUT := ["regarder_autour", "bras_croises", "mains_hanches", "col"]


class Acteur:
	var modele: Node3D
	var pose := "repos"
	var manies: Array = []
	var souvent := 6.0
	var attente := 0.0       # avant la prochaine manie
	var reste := 0.0         # avant de reprendre sa pose
	var parle := false
	var humeur := ""


var joueur: Node3D
var vie: Node
var alea := RandomNumberGenerator.new()
## Une soirée se joue : les têtes se tournent vers celui qui parle (soiree.gd), plus vers le roi.
var tablee := false
var _acteurs: Array[Acteur] = []
var _yeux: Node3D            # ce que l'on regarde : les yeux du roi, ou le casque du joueur en VR
var _regardent: Array = []   # les modèles dont la tête est tournée vers lui
var _remarque := {}          # passant -> heure où le roi pourra de nouveau l'étonner
var _temps := 0.0
var _tour := 0.0


func preparer(p_joueur: Node3D, p_vie: Node) -> void:
	joueur = p_joueur
	vie = p_vie
	if joueur.get("tete") is Node3D:
		_yeux = joueur.get("tete")
	else:
		_yeux = Node3D.new()
		_yeux.name = "Yeux"
		_yeux.position.y = 1.62
		joueur.add_child(_yeux)


## Un personnage de l'histoire entre en scène. `nom` : celui qui s'affiche au-dessus de lui.
func inscrire(modele: Node3D, fiche: String, nom: String) -> void:
	var a := _acteur(modele)
	var m: Array = MANIES.get(fiche, ["repos", [], 6.0])
	a.pose = m[0]
	a.manies = m[1]
	a.souvent = m[2]
	a.attente = alea.randf_range(1.0, a.souvent)
	modele.set_meta("repos", a.pose)
	Perso.tenir(modele, a.pose, 0.0)
	# « Ludo, le patron » parle sous le nom de « Ludo », « Maud Trame » sous celui de « Maud ».
	for n in [nom, nom.get_slice(",", 0), nom.get_slice(",", 0).get_slice(" ", 0)]:
		Perso.nommer(modele, n)


## Un convive prend sa place, assis ou debout. Celui qui a une pose bien à lui la garde : `statue` = [geste, instant].
func asseoir(modele: Node3D, assis: bool, statue := []) -> void:
	var a := _acteur(modele)
	a.pose = "assis" if assis else "repos"
	a.manies = MANIES_A_TABLE.map(func(m: String) -> String: return Perso.geste_assis(modele, m)) if assis else MANIES_DEBOUT
	a.souvent = 9.0
	a.attente = alea.randf_range(2.0, 12.0)
	a.reste = 0.0
	modele.set_meta("repos", a.pose)
	if statue.is_empty():
		Perso.tenir(modele, a.pose, 0.0)
		if Perso.lecteur(modele):
			Perso.lecteur(modele).advance(0.0)
		return
	a.pose = ""
	a.manies = []
	var anim := Perso.lecteur(modele)
	anim.play(statue[0], 0.0)
	anim.seek(statue[1], true)
	anim.pause()


## Un geste demandé par la scène (soiree.gd), et chacun reprend sa pose.
func faire(modele: Node3D, geste: String, secondes: float) -> void:
	_faire(_acteur(modele), geste, secondes)


func _acteur(modele: Node3D) -> Acteur:
	for a in _acteurs:
		if a.modele == modele:
			return a
	var a := Acteur.new()
	a.modele = modele
	a.pose = modele.get_meta("repos", "repos")
	_acteurs.append(a)
	return a


# --- Les répliques -----------------------------------------------------------------------------

## Celui qui dit cette réplique la joue : sa mine et ses mains suivent « humeur » et « geste » (donnees/histoire.json),
## sinon la ponctuation.
func replique(qui: String, r: Dictionary) -> void:
	se_taire()
	var texte := String(r.get("texte", ""))
	for m in Perso.parleurs(qui):
		var a := _acteur(m)
		a.parle = true
		a.humeur = String(r.get("humeur", humeur_de(texte)))
		var geste := String(r.get("geste", MAINS[absi(hash(texte)) % MAINS.size()] if texte.length() > 28 else ""))
		if a.pose == "assis":
			geste = Perso.geste_assis(m, geste)       # on ne se lève pas pour parler avec les mains
		elif a.pose == "":
			geste = ""                                # une statue ne bouge que les lèvres
		a.reste = clampf(texte.length() / 15.0, 1.0, 9.0)
		if geste != "":
			_faire(a, geste, a.reste)
		else:
			Perso.tenir(m, a.pose)
		Perso.expression(m, a.humeur)
		if r.get("humeur", "") in EXCLAMEES:
			Effets.signe(m, Effets.SIGNE_DE[a.humeur])


## Plus rien à dire : un petit signe, et chacun reprend sa route. `m` : le passant, si c'en est un.
func faire_un_signe(modele: Node3D, m: Object = null) -> void:
	var geste := String(["saluer", "hausser", "content", "col"].pick_random())
	Perso.emotion(modele, "gaie", 2.5)
	if m == null:
		_faire(_acteur(modele), geste, 2.0)
	elif not m.immobile:
		_arreter(m, geste)


func se_taire() -> void:
	for a in _acteurs:
		if a.parle and is_instance_valid(a.modele):
			a.parle = false
			a.humeur = ""
			a.reste = 0.25


static func humeur_de(texte: String) -> String:
	if texte.contains("!") and texte.contains("?"):
		return "surprise"
	if texte.contains("!"):
		return "gaie"
	if texte.contains("?"):
		return "curieux"
	return "las" if texte.contains("…") else ""


## Un geste, puis la pose habituelle. Un geste en boucle dure `secondes` ; les autres vont au bout.
func _faire(a: Acteur, geste: String, secondes: float) -> void:
	var anim := Perso.lecteur(a.modele)
	if anim == null or not anim.has_animation(geste):
		return
	if anim.get_animation(geste).loop_mode == Animation.LOOP_NONE:
		Perso.jouer(a.modele, geste, 0.2)
		a.reste = maxf(anim.get_animation(geste).length - 0.15, 0.2)
	else:
		Perso.tenir(a.modele, geste, 0.3)
		a.reste = secondes


func _process(delta: float) -> void:
	_temps += delta
	var partis := false
	for a in _acteurs:
		if not is_instance_valid(a.modele):
			partis = true
			continue
		if not a.modele.is_visible_in_tree():
			continue
		if a.reste > 0.0:
			a.reste -= delta
			if a.reste <= 0.0:
				Perso.tenir(a.modele, a.pose, 0.3)
				Perso.expression(a.modele, a.humeur)
		elif not a.parle and not a.manies.is_empty():
			a.attente -= delta
			if a.attente <= 0.0:
				a.attente = a.souvent * alea.randf_range(0.6, 1.5)
				_faire(a, a.manies[alea.randi() % a.manies.size()], alea.randf_range(2.5, 5.0))
	if partis:
		_acteurs = _acteurs.filter(func(a: Acteur) -> bool: return is_instance_valid(a.modele))
	_tour -= delta
	if _tour <= 0.0 and joueur:
		_tour = 0.2
		_regards()


# --- Les regards ----------------------------------------------------------------------------------

## Les plus proches tournent la tête vers le roi, s'il n'est pas dans leur dos.
func _regards() -> void:
	if tablee:
		return
	var pres := []
	if joueur.visible and not joueur.get("camera_libre"):
		var ici := joueur.global_position
		if vie:
			for m in vie.get("mobiles"):
				if m.sorte == "passant" and m.modele != null and m.geste != "assomme" and (m.noeud as Node3D).visible:
					var d: float = (m.noeud as Node3D).global_position.distance_to(ici)
					if d < PORTEE:
						pres.append([d, m.modele, m])
		for a in _acteurs:
			if is_instance_valid(a.modele) and a.modele.is_visible_in_tree():
				var d := a.modele.global_position.distance_to(ici)
				if d < PORTEE:
					pres.append([d, a.modele, null])
		pres.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
	var choisis := []
	for p in pres:
		if choisis.size() >= CURIEUX:
			break
		var modele: Node3D = p[1]
		var vers := joueur.global_position - modele.global_position
		vers.y = 0.0
		var face := -modele.global_basis.z.normalized()
		# Celui qui le suivait déjà des yeux ne se détourne pas au premier pas de côté.
		if vers.normalized().dot(face) > (-0.05 if modele in _regardent else 0.25):
			choisis.append(modele)
			if p[2] != null:
				_remarquer(p[2], p[0])
	for modele in _regardent:
		if is_instance_valid(modele) and not modele in choisis:
			Perso.regarder(modele, null)
	for modele in choisis:
		Perso.regarder(modele, _yeux)
	_regardent = choisis


## Un roi dans la rue, ce n'est pas tous les jours.
func _remarquer(m: Object, distance: float) -> void:
	if distance > 4.5 or m.pause > 0.0 or m.habitant != "" or _temps < float(_remarque.get(m, 0.0)):       # les habitants ont leur salut à eux
		return
	_remarque[m] = _temps + alea.randf_range(25.0, 55.0)
	var de := alea.randf()
	if m.enfant:
		de = 0.75 if de < 0.6 else 0.5      # les enfants, eux, sont ravis
	if de < 0.30:
		Perso.emotion(m.modele, "surprise", 1.6)
		Effets.signe(m.modele, "exclamation" if de < 0.18 else "question", 1.1)
	elif de < 0.70:
		Perso.emotion(m.modele, "gaie", 3.5)
	elif de < 0.92 and not m.modele.has_meta("parapluie"):
		_arreter(m, "content" if m.enfant else ("saluer" if de < 0.86 else "reverence"))


## Le passant s'arrête face au roi le temps d'un geste.
func _arreter(m: Object, geste: String) -> void:
	var anim := Perso.lecteur(m.modele)
	if anim and anim.has_animation(geste):
		m.pause = anim.get_animation(geste).length - 0.1
		m.geste = geste
		m.vers = joueur.global_position
