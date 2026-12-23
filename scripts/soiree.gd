extends Node3D
## Une soirée chez un ami du roi : les invités à leur place, ce qu'ils se disent, ce que le roi répond, et la caméra qui
## passe de l'un à l'autre. Tout est écrit d'avance (outils/gens/soirees/, compilé dans donnees/logis.json) ; ici, on joue.
##
## Une scène est une suite d'étapes, rangées sous des étiquettes :
##   {"q": qui, "t": ce qu'il dit, "h": son humeur, "g": son geste}     « * » : le narrateur
##   {"c": une réponse du roi, "v": où elle mène, "m": ce qu'on en retient}
##   {"v": on saute à cette étiquette}
##   {"e": [un ordre de mise en scène]}                                 voir _ordonner
## « si » : les conditions de l'étape (voir vrai). La boîte de dialogue demande les bulles une à une, à bulle().

const Perso := preload("res://scripts/personnage.gd")
const Sons := preload("res://scripts/sons.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Habitants := preload("res://scripts/habitants.gd")
const Plans := preload("res://scripts/plans.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
const Ardoise := preload("res://scripts/ardoise.gd")

## Un pas vers l'amitié, dans les textes, vaut un peu plus qu'une politesse.
const POIDS_DU_LIEN := 1.6
## Ce que l'on voit sur les visages de ceux qui écoutent : [humeur, une chance sur combien].
const ECHOS := {"joie": ["gaie", 0.8], "malice": ["gaie", 0.6], "gaie": ["gaie", 0.4], "tristesse": ["tristesse", 0.7], "tendresse": ["tendresse", 0.8],
	"surprise": ["surprise", 0.6], "colere": ["inquiet", 0.6], "peur": ["inquiet", 0.6], "inquiet": ["curieux", 0.4]}
## Le narrateur a la parole : on voit la pièce. Une réplique longue après un changement de place commence par là aussi.
const LARGE := 1.5


## Quelqu'un à la table du roi.
class Convive:
	var id := ""
	var nom := ""
	var modele: Node3D
	var tete: Node3D          # ce que les autres regardent quand il parle
	var assis := false


signal finie

var logis: Node3D
var histoire: Node3D
var joueur: CharacterBody3D
var rumeur: Rumeur
var nom := ""                 # « raymonde »
var texte := {}               # sa fiche dans donnees/logis.json
var piece: Node3D
var salle := {}               # la salle : postes, place des objets
var convives := {}            # id -> Convive, ceux qui sont là
var plans: Plans
var ardoise: Ardoise          # la copie d'examen, le poème, la balance
## Ce que la soirée laisse derrière elle.
var marques := {}
var vers := []
var bilan: PackedStringArray = []
var resultat := 0             # du dernier petit jeu : 0 raté, 1, 2 réussi, 3 parfait
var en_cours := false

var _etiquette := ""
var _rang := 0
var _numero := 0
var _reponses := {}           # nom d'une bulle -> [étiquette, ce qu'on retient]
var _balance := {"ginette": 0, "paulette": 0}
var _jeu := ""                # le petit jeu qui attend que la boîte se ferme
var _au_bout := false
var _large := 0.0             # encore tant de secondes de plan large avant d'aller à celui qui parle
var _vise := ""               # celui qui parle


## Met tout le monde en place, pendant que l'écran est noir.
func installer(p_logis: Node3D, p_nom: String) -> void:
	logis = p_logis
	histoire = logis.histoire
	joueur = histoire.joueur
	rumeur = histoire.rumeur
	nom = p_nom
	texte = logis.textes()[nom]
	piece = histoire.interieurs.pieces[texte["salle"]]
	salle = piece.get_meta("fiche")
	position = Vector3.ZERO
	_ecriteau(false)
	salle["eclat"] = Interieurs.ECLAT_AMI       # on filme de près, même dans la boutique de Dédé
	plans = Plans.new()
	add_child(plans)
	plans.preparer(piece, logis.objets_de(nom))
	plans.lampe = logis.lampe_du_roi(nom)
	ardoise = Ardoise.new()
	add_child(ardoise)
	_etiquette = texte["ordre"][0]
	for id in _presents():
		_inviter(id)
	_placer("accueil")
	histoire.principal.acteurs.tablee = true
	Sons.garder_les_voix(texte["invites"] + [texte["hote"]])
	plans.large()


## L'écran s'éclaire : on commence.
func commencer() -> void:
	en_cours = true
	histoire.dialogue.replique.connect(_a_l_image)
	_parler()


func _parler() -> void:
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	histoire._alleger(true)
	histoire.dialogue.ouvrir({"debut": _nom_de_bulle(), "noeuds": {}, "source": bulle})


## La boîte s'est refermée : un petit jeu voulait l'écran, ou tout est dit.
func boite_fermee() -> void:
	if _au_bout:
		en_cours = false
		histoire.dialogue.replique.disconnect(_a_l_image)
		finie.emit()
	elif _jeu != "":
		var j := _jeu
		_jeu = ""
		_jouer.call_deferred(j)
	else:
		_parler.call_deferred()


func _jouer(jeu: String) -> void:
	resultat = await logis.jouer(jeu, self)
	if is_inside_tree():
		plans.reprendre()
		_parler()


# --- Le texte --------------------------------------------------------------------------------------------

func _nom_de_bulle() -> String:
	_numero += 1
	return "soiree_%d" % _numero


func _aller(etiquette: String) -> void:
	_etiquette = etiquette
	_rang = 0


## L'étape suivante dont les conditions sont remplies. Au bout d'une étiquette, on coule dans la suivante.
func _etape() -> Dictionary:
	while true:
		var l: Array = texte["scene"][_etiquette]
		if _rang >= l.size():
			var k := (texte["ordre"] as Array).find(_etiquette) + 1
			if k >= (texte["ordre"] as Array).size():
				return {}
			_aller(texte["ordre"][k])
			continue
		_rang += 1
		if (l[_rang - 1].get("si", []) as Array).all(vrai):
			return l[_rang - 1]
	return {}


## La bulle suivante, ou celle qu'entraîne une réponse du roi ; un dictionnaire vide ferme la boîte.
func bulle(id: String) -> Dictionary:
	if _reponses.has(id):
		var r: Array = _reponses[id]
		for m in r[1]:
			marques[m] = true
		_reponses.clear()
		ardoise.repondu(r[2])
		_aller(r[0])
	while true:
		var e := _etape()
		if e.is_empty():
			_au_bout = true
			return {}
		if e.has("e"):
			_ordonner(e["e"])
			if _jeu != "":
				return {}
		elif e.has("c"):
			return _demander(e)
		elif e.has("v"):
			_aller(e["v"])
		else:
			return _dire(e)
	return {}


func _dire(e: Dictionary) -> Dictionary:
	var b := {"texte": e["t"], "suite": _nom_de_bulle(), "redite": true, "source": e["q"]}
	match String(e["q"]):
		"*":
			b.merge({"qui": "", "muet": true})
		"rene":
			b["qui"] = "René"
		"cave":
			b["qui"] = "Une voix, dans la cave"
		_:
			b.merge({"qui": (rumeur.cerveaux[e["q"]] as Cerveau).nom(), "bande": e["q"]})
	if e.has("h"):
		b["humeur"] = e["h"]
	if e.has("g"):
		b["geste"] = e["g"]
	return b


## Les réponses qui se suivent forment une seule question.
func _demander(premiere: Dictionary) -> Dictionary:
	var choix := []
	var l: Array = texte["scene"][_etiquette]
	var e := premiere
	while true:
		var vers_ou := _nom_de_bulle()
		_reponses[vers_ou] = [e["v"], e.get("m", []), e["c"]]
		choix.append({"texte": e["c"], "vers": vers_ou})
		while _rang < l.size() and l[_rang].has("c") and not (l[_rang].get("si", []) as Array).all(vrai):
			_rang += 1
		if _rang >= l.size() or not l[_rang].has("c"):
			break
		e = l[_rang]
		_rang += 1
	return {"qui": "René", "texte": "…", "choix": choix, "source": "?"}


## Une condition des textes : « dit:hector:demain », « secret:hector », « fait:vol », « jeu:3 »… ; « ! » devant la retourne.
func vrai(mot: String) -> bool:
	if mot.begins_with("!"):
		return not vrai(mot.substr(1))
	var m := mot.split(":")
	match m[0]:
		"dit":
			return (rumeur.cerveaux[m[1]] as Cerveau).reponses.values().has(m[2])
		"fait":
			return rumeur.nouvelles.has(m[1])
		"secret":
			return rumeur.secrets.has(m[1])
		"trahi":
			return rumeur.trahis.has(m[1])
		"marque":
			return marques.has(m[1])
		"jeu":
			return resultat == int(m[1])
		"balance":
			var ecart: int = _balance["ginette"] - _balance["paulette"]
			return ecart == 0 if m[1] == "egal" else (ecart > 0 if m[1] == "ginette" else ecart < 0)
	return false


# --- La mise en scène --------------------------------------------------------------------------------------

func _ordonner(e: Array) -> void:
	match String(e[0]):
		"place":
			_placer(e[1])
			_large = LARGE
		"son":
			Sons.jouer("logis_" + String(e[1]), -3.0)
		"marque":
			marques[e[1]] = true
		"lien":
			rumeur.aimer(rumeur.cerveaux[e[1]], float(e[2]) * POIDS_DU_LIEN)
		"renouer":
			rumeur.renouer(e[1], e[2], int(e[3]))
		"sort", "sortent":
			for id in e.slice(1):
				_raccompagner(id)
			Sons.jouer("logis_porte", -8.0)
			_large = LARGE
		"entre", "entrent":
			for id in e.slice(1):
				_inviter(id)
				_poser(convives[id], "porte")
			plans.oublier()
		"don":
			bilan.append(logis.donner(e[1]))
		"jeu":
			_jeu = e[1]
		"objet":
			logis.bouger_objet(nom, e[1], int(e[2]) == 1)
			_large = LARGE
		"applaudir":
			_applaudir()
		"vers":
			vers.append(e[1])
			ardoise.ecrire_un_vers(texte["vers"][e[1]])
		"note":
			ardoise.noter(int(e[1]) == 1)
		"feuille":
			if e[1] == "range":
				ardoise.degager()
			else:
				ardoise.copie(e[1] == "resultat")
		"balance":
			_peser(e.slice(1))
		"calme":
			plans.roulis(0.0)
		"derive":
			plans.roulis(0.6)
		"accoste":
			plans.secouer()
			plans.roulis(0.25)
		"maurice":
			logis.percher_maurice(true)
		"nuee":
			logis.saluer_les_pigeons()


func _peser(e: Array) -> void:
	match String(e[0]) if not e.is_empty() else "montre":
		"egal":
			for k in _balance:
				_balance[k] += 1
		"ginette", "paulette":
			_balance[e[0]] += int(e[1])
	ardoise.peser(_balance["ginette"], _balance["paulette"])


# --- Les invités ---------------------------------------------------------------------------------------------

## Ceux qui sont déjà là quand le roi arrive : tous, sauf ceux que la scène fait entrer plus tard.
func _presents() -> Array:
	var vus := {}
	for k in texte["ordre"]:
		for e in texte["scene"][k]:
			if e.has("e") and e["e"][0] in ["entre", "entrent", "sort", "sortent"]:
				for id in e["e"].slice(1):
					if not vus.has(id):
						vus[id] = String(e["e"][0]).begins_with("sort")
	return ([texte["hote"]] + texte["invites"]).filter(func(id: String) -> bool: return vus.get(id, true))


func _inviter(id: String) -> void:
	if convives.has(id):
		return
	var c := Convive.new()
	c.id = id
	c.nom = (rumeur.cerveaux[id] as Cerveau).nom()
	convives[id] = c
	_habiller(c, logis.modele_de(id))
	rumeur.connaitre(id)


## Donne au convive son modèle, ou lui en fait changer (Barnabé pose Marcelle, ou la reprend).
func _habiller(c: Convive, fichier: String) -> void:
	var ou := Transform3D()
	if c.modele:
		ou = (c.modele.get_parent() as Node3D).transform
		c.modele.get_parent().queue_free()
	var porteur := Node3D.new()
	porteur.name = "Convive_" + c.id
	piece.add_child(porteur)
	porteur.transform = ou
	c.modele = Perso.creer(fichier)
	porteur.add_child(c.modele)
	Perso.nommer(c.modele, c.nom)
	var sk := c.modele.find_children("*", "Skeleton3D", true, false)
	c.tete = BoneAttachment3D.new() if not sk.is_empty() else Node3D.new()
	if sk.is_empty():
		porteur.add_child(c.tete)
		c.tete.position.y = 0.2
	else:
		(c.tete as BoneAttachment3D).bone_name = "tete"
		sk[0].add_child(c.tete)


func changer_de_modele(id: String, fichier: String) -> void:
	if convives.has(id):
		_habiller(convives[id], fichier)
		_poser(convives[id], "")


func _raccompagner(id: String) -> void:
	if convives.has(id):
		var c: Convive = convives[id]
		convives.erase(id)
		(c.modele.get_parent() as Node3D).queue_free()
		plans.oublier()


## Tout le monde à sa place pour cette partie de la soirée : son poste « id@situation », sinon sa place ordinaire.
func _placer(situation: String) -> void:
	for c in convives.values():
		_poser(c, situation)
	logis.placer_le_roi(salle, situation)
	plans.oublier()


func _poser(c: Convive, situation: String) -> void:
	var postes: Dictionary = salle.get("postes", logis.POSTES.get(nom, {}))
	var p: Array = postes.get("%s@%s" % [c.id, situation], [])
	if p.is_empty():
		p = postes.get(c.id, [])
	if situation == "porte" and not postes.has(c.id + "@porte"):
		p = [1.55, 0.0, float(salle["milieu"]), -PI / 2.0, 0.0]
	c.assis = float(p[4]) > 0.5
	logis.poser(c.modele, p)
	var acteurs: Node = histoire.principal.acteurs
	acteurs.asseoir(c.modele, c.assis, Habitants.STATUES.get(c.id, []))


func _applaudir() -> void:
	Sons.jouer("logis_applaudir", -5.0)
	for c: Convive in convives.values():
		Perso.expression(c.modele, "joie")
		histoire.principal.acteurs.faire(c.modele, "assis_applaudir" if c.assis else "applaudir", 2.6)


# --- La caméra ---------------------------------------------------------------------------------------------------

## Une bulle s'affiche : la caméra va à celui qui parle, les autres se tournent vers lui, et leur visage lui répond.
func _a_l_image(_qui: Variant, n: Dictionary) -> void:
	var id := String(n.get("source", "*"))
	if id == "?":              # au roi de répondre : on reste sur celui qui attend
		plans.descendre(true)
		return
	plans.descendre(false)
	if id in ["*", "cave"]:
		_vise = ""
		plans.large()
		_large = 0.0
		return
	var tete: Node3D = null
	if id == "rene":
		tete = logis.tete_du_roi()
	elif convives.has(id):
		tete = (convives[id] as Convive).tete
	if tete == null:               # on l'entend derrière la porte, ou depuis le quai
		_vise = ""
		plans.large()
		return
	_tourner_les_tetes(id, tete)
	_faire_echo(id, String(n.get("humeur", "")))
	if id == _vise:
		return
	_vise = id
	if _large > 0.0 and String(n["texte"]).length() > 34:
		plans.large()
	else:
		_large = 0.0
		_viser(id)


func _viser(id: String) -> void:
	var autres := []
	for c: Convive in convives.values():
		if c.id != id:
			autres.append(c.modele.get_parent())
	if id == "rene":
		plans.visage(id, logis.tete_du_roi(), joueur.get("corps_visuel"), autres)
	else:
		autres.append(joueur)
		plans.visage(id, (convives[id] as Convive).tete, (convives[id] as Convive).modele, autres)


func _process(delta: float) -> void:
	if _large > 0.0 and _vise != "" and histoire.dialogue.ouvert:
		_large -= delta
		if _large <= 0.0 and (convives.has(_vise) or _vise == "rene"):
			_viser(_vise)


func _tourner_les_tetes(id: String, vers_qui: Node3D) -> void:
	for c: Convive in convives.values():
		Perso.regarder(c.modele, logis.tete_du_roi() if c.id == id else vers_qui)


func _faire_echo(id: String, humeur: String) -> void:
	for c: Convive in convives.values():
		if c.id == id:
			continue
		var echo: Array = ECHOS.get(humeur, ["", 1.0])
		if randf() < float(echo[1]):
			Perso.expression(c.modele, echo[0], 0.4)


## On ne sort pas de table avant la fin : l'écriteau de la porte se tait.
func _ecriteau(oui: bool) -> void:
	var e := piece.get_node_or_null("Sortie") as Node3D
	if e:
		e.visible = oui


## On range tout : les invités, la caméra, les ardoises.
func ranger() -> void:
	_ecriteau(true)
	salle.erase("eclat")
	for id in convives.keys():
		_raccompagner(id)
	histoire.principal.acteurs.tablee = false
	Sons.garder_les_voix([])
	queue_free()
