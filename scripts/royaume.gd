extends Node3D
## Le royaume d'en dessous : qui dessine des couronnes sur les plaques d'égout, ce que veut Grignote Ier, roi des rats, comment on
## tire une chasse royale, et ce que cachent les lieux. Les étapes : on rencontre Régine, on descend, on est reçu à la cour, on
## ouvre trois vannes, on prend la baignoire, on signe un traité. À côté : les sept jetons de Taurin, la Confrérie, la tombe.
##
## Les textes viennent tous de donnees/dessous.json (outils/dessous/) ; les gens se tiennent où cour.gd les met.

const Cour := preload("res://scripts/cour.gd")
const Cadreur := preload("res://scripts/cadreur.gd")
const Nacelle := preload("res://scripts/nacelle.gd")
const Boule := preload("res://scripts/jeu_boule.gd")
const Periscope := preload("res://scripts/periscope.gd")
const Train := preload("res://scripts/train_fantome.gd")
const Silure := preload("res://scripts/silure.gd")
const Rongeurs := preload("res://scripts/rongeurs.gd")
const Sentiers := preload("res://scripts/sentiers.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
const Objets := preload("res://scripts/objets_dessous.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Sons := preload("res://scripts/sons.gd")
const Perso := preload("res://scripts/personnage.gd")
const Chronique := preload("res://scripts/chronique.gd")

const ETAPES := ["inconnu", "descente", "vannes", "baignoire", "traite", "fini"]
## Où sont les trois vannes : lieu → son morceau.
const VANNES := {"freppel": "r_freppel", "academie": "r_academie", "puits": "s_puits"}
## Les sept jetons de Mithra : la salle, et la place dans son repère (x vers le fond, z à droite).
const JETONS := {1: ["necropole", Vector3(12.7, 0.0, -0.45)], 2: ["ronceray", Vector3(1.7, 0.0, -3.5)], 3: ["casemate", Vector3(6.9, 0.0, 2.1)],
	4: ["cairn", Vector3(4.33, 0.0, -3.95)], 5: ["caves", Vector3(9.75, 0.76, 1.2)], 6: ["thermes", Vector3(6.9, 0.67, -0.5)], 7: ["caveau", Vector3(3.5, 0.0, -0.55)]}
const PORTEE_JETON := 1.15
const PORTEE_GRAS := 2.1
## Ce que la lanterne gagne quand Taurin retrouve ses sept grades.
const LUMIERE := 1.4
## Les choses qui servent à quelque chose chaque fois, même quand il n'y a plus rien à en dire.
const TOUJOURS := ["vitre", "periscope", "boules", "bassin", "tsf", "levier", "banc", "banquette", "table"]
const SIEGES := ["banc", "banquette", "table"]
## De quoi s'asseoir, et ce qui se dit une fois assis.
const ASSIS := {"tunnel": "attente"}

var dessous: Node3D
var histoire: Node3D
var joueur: CharacterBody3D
var cour: Cour
var rongeurs: Rongeurs
var silure: Silure
var nacelle: Nacelle

## Sauvegardé.
var etape := "inconnu":
	set(v):
		etape = v
		Sentiers.bouchee = le_gras_est_la()
var vannes := {}               # lieu -> vrai
var jetons := {}               # numéro -> « trouve » ou « rendu »
var faits := {}                # scènes jouées, conversations servies, titres reçus
var tours := 0
var record := 0
var adresse := -1              # la meilleure boule de fort, en centimètres du maître

var _scene := ""               # avec qui il parle
var _plan_large := false
var _affaire := false
var _parole := false           # une affaire est en cours, mais le narrateur a la parole
var _suites: Array[Callable] = []   # ce qui arrivera une fois la conversation finie
var _vus := {}                 # ceux à qui il a déjà parlé pendant cette visite
var _oeil: Camera3D
var _cote := 1.0
var _poste: AudioStreamPlayer3D
var _attend := 0.0


func preparer(p_dessous: Node3D) -> void:
	dessous = p_dessous
	histoire = dessous.histoire
	joueur = dessous.joueur
	cour = Cour.new()
	cour.name = "Cour"
	add_child(cour)
	cour.preparer(dessous, self)
	rongeurs = Rongeurs.new()
	rongeurs.name = "Rongeurs"
	add_child(rongeurs)
	rongeurs.preparer(dessous)
	silure = Silure.new()
	silure.name = "Silure"
	add_child(silure)
	silure.preparer(dessous)
	_oeil = Camera3D.new()
	_oeil.name = "OeilDuDessous"
	_oeil.near = 0.06
	_oeil.far = 90.0
	add_child(_oeil)
	histoire.dialogue.replique.connect(_filmer)
	histoire.dialogue.termine.connect(_fin_de_scene)


func etat() -> Dictionary:
	return {"etape": etape, "vannes": vannes.keys(), "jetons": jetons, "faits": faits, "tours": tours, "record": record, "adresse": adresse}


func charger(e: Dictionary) -> void:
	cour.au_port = false
	etape = String(e.get("etape", "inconnu"))
	if not etape in ETAPES:
		etape = "inconnu"
	vannes = {}
	for v in e.get("vannes", []):
		vannes[v] = true
	jetons = {}
	for k in e.get("jetons", {}):
		jetons[int(k)] = String(e["jetons"][k])
	faits = {}
	for k in e.get("faits", {}):
		faits[k] = int(e["faits"][k])
	tours = int(e.get("tours", 0))
	record = int(e.get("record", 0))
	adresse = int(e.get("adresse", -1))
	dessous.lanterne.force = LUMIERE if faits.has("lumiere") else 1.0
	cour.vider()
	_vus.clear()


func rang() -> int:
	return ETAPES.find(etape)


## Tant qu'une chasse royale ne l'a pas décollé, le Gras bouche la rue Baudrière.
func le_gras_est_la() -> bool:
	return rang() < ETAPES.find("traite")


## Il a la parole, il tourne une vanne, il descend un fleuve : rien d'autre ne répond.
func occupe() -> bool:
	return _affaire or _scene != ""


func raconte() -> bool:
	return _affaire and _parole


# --- À chaque instant ---------------------------------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if histoire == null or not histoire.pret:
		return
	if dessous.dedans():
		rongeurs.suivre(delta, occupe())
	elif not dessous.interieurs.occupe:
		# En ville, il n'y a que Régine et son parasol.
		_attend -= delta
		if _attend <= 0.0:
			_attend = 0.5
			cour.suivre(joueur.global_position)


## Trois fois par seconde environ, sous la ville : qui est là, et à qui c'est de parler.
func regarder(place: Dictionary) -> void:
	cour.suivre(joueur.global_position)
	if occupe() or histoire.occupe() or place.is_empty() or not joueur.is_on_floor():
		return
	match etape:
		"descente":
			if not faits.has("scene/garde") and _pres_de("garde", 2.5):
				_jouer("garde", "garde")
			elif _pres_de("grignote", 3.4):
				var a := Cour.repere("r_baudriere", "audience")
				_mettre_le_roi(a.origin, a.basis.z)
				_jouer("grignote", "audience")
		"traite":
			if place["nom"] == "port" and _pres_de("regine", 3.6):
				_signer()


func _pres_de(id: String, portee: float) -> bool:
	if not cour.gens.has(id):
		return false
	var p: Vector3 = (cour.gens[id]["noeud"] as Node3D).global_position
	var ici := joueur.global_position
	return Vector2(p.x - ici.x, p.z - ici.z).length() < portee


## Où l'histoire attend le roi, pour le fil d'or (guide.gd) : {cle, nom, ou, icone, porte, lieu, place}. Rien quand elle est
## finie. Des trois vannes, la plus proche.
func but() -> Dictionary:
	var lieu: String = {"descente": "baudriere", "baignoire": "ralliement", "traite": "port"}.get(etape, "")
	var place: Transform3D
	match etape:
		"inconnu": place = dessous.tampons.place_de_regine()
		"descente": place = Cour.repere("r_baudriere", "audience")
		"baignoire": place = Cour.repere("r_ralliement", "pilote")
		"traite": place = Cour.repere("r_port", "signer")
		"vannes":
			var ici: Vector3 = joueur.global_position if dessous.dedans() else dessous.pied(dessous.regard_proche(joueur.global_position))
			var autour := Sentiers.tout_autour(ici)
			for v: String in VANNES:
				if not vannes.has(v) and autour.has(v) and (lieu == "" or autour[v][0] < autour[lieu][0]):
					lieu = v
			if lieu == "":
				return {}
			place = Cour.repere(VANNES[lieu], "vanne")
		_:
			return {}
	var b := {"cle": "dessous", "nom": String(dessous.textes()["etapes"][etape]["objectif"]), "ou": place.origin, "icone": "fleche", "porte": false, "lieu": lieu}
	if lieu != "":
		b["place"] = place.origin
		b["ou"] = dessous.tampons.ou(dessous.regard_proche(place.origin))
	return b


## La première fois qu'il met les pieds quelque part.
func decouvrir(place: Dictionary) -> void:
	var phrase := String(dessous.textes()["lieux"].get(place["nom"], {}).get("arrivee", ""))
	_annoncer(phrase)


func changer_de_lieu(place: Dictionary) -> void:
	silure.montrer(place["nom"] == "hublot")


## Le roi remonte : tout le monde rentre chez soi.
func partir() -> void:
	silure.montrer(false)
	rongeurs.vider()
	cour.vider()
	_eteindre_le_poste()


## Quelqu'un disparaît derrière lui : la prochaine fois sera une autre visite.
func adieu(id: String) -> void:
	_vus.erase(id)


func _annoncer(phrase: String, en_plus := 0.0) -> void:
	if phrase != "":
		histoire.annoncer(phrase, 2.8 + phrase.length() / 21.0 + en_plus)


func _effets(cle: String) -> Array:
	return dessous.textes()["effets"][cle]


func _mettre_le_roi(ou: Vector3, vers: Vector3) -> void:
	joueur.velocity = Vector3.ZERO
	joueur.global_position = Vector3(ou.x, maxf(ou.y, joueur.global_position.y - 0.3) if absf(ou.y - joueur.global_position.y) < 0.4 else ou.y, ou.z)
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-vers.x, -vers.z)
	joueur.set("lacet", atan2(-vers.x, -vers.z))


# --- Se parler ---------------------------------------------------------------------------------------------------------------------------

## La scène que cette étape lui réserve, si elle n'a pas été jouée.
func _scene_due(id: String) -> String:
	var l := []
	match id:
		"regine":
			l = {"inconnu": ["regine_rencontre"], "descente": ["regine_descente"], "vannes": ["regine_vannes"], "baignoire": ["regine_baignoire"], "traite": ["traite"], "fini": ["regine_fini"]}[etape]
		"garde":
			l = ["garde"]
		"grignote":
			l = {"descente": ["audience"], "vannes": ["grignote_vannes", "grignote_vannes_2"], "baignoire": ["grignote_baignoire"], "traite": ["traite"]}.get(etape, [])
		"pilote":
			return "pilote_encore" if faits.has("scene/pilote") else "pilote"
		"taurin":
			l = ["taurin_rencontre"]
		"celestin":
			if not faits.has("confrerie"):
				return "celestin_retour" if faits.has("scene/celestin_rencontre") else "celestin_rencontre"
	for s: String in l:
		if not faits.has("scene/" + s):
			return s
	return ""


## Des jetons retrouvés que Taurin n'a pas encore vus.
func _a_rendre() -> Array:
	var l := jetons.keys().filter(func(k: int) -> bool: return jetons[k] == "trouve")
	l.sort()
	return l


## Quelqu'un a-t-il encore quelque chose à lui dire ? Une scène, une conversation par visite, un silence, puis plus rien.
func a_dire(id: String) -> bool:
	if cour.au_port:
		return false                      # on fête le traité, on ne parle plus affaires
	if dessous.textes()["courtisans"].has(id):
		return not (id == "rat_9" and etape == "traite") and not Repliques.epuisee("dessous/" + id, dessous.textes()["courtisans"][id]["mots"])
	if _scene_due(id) != "" or (id == "taurin" and not _a_rendre().is_empty()):
		return true
	if not dessous.textes()["causeries"].has(id):
		return false
	if not _vus.has(id) and int(faits.get("causerie/" + id, 0)) < (dessous.textes()["causeries"][id] as Array).size():
		return true
	return not _vus.has(id + "/silence") and not Repliques.epuisee("dessous/silence/" + id, dessous.textes()["silences"][id])


## La touche E devant quelqu'un.
func parler(id: String) -> bool:
	if not cour.gens.has(id):
		return false
	var qui: Dictionary = cour.gens[id]
	if dessous.textes()["courtisans"].has(id):
		(qui["modele"] as Node3D).call("saluer")
		_tourner_le_roi((qui["noeud"] as Node3D).global_position)
		_annoncer(Repliques.tirer("dessous/" + id, dessous.textes()["courtisans"][id]["mots"], true))
		return true
	if id == "taurin" and faits.has("scene/taurin_rencontre") and not _a_rendre().is_empty():
		_rendre_les_jetons()
		return true
	var due := _scene_due(id)
	if due == "traite":
		_signer()
		return true
	if due != "":
		_jouer(id, due)
		return true
	var n := int(faits.get("causerie/" + id, 0))
	var causeries: Array = dessous.textes()["causeries"].get(id, [])
	if not _vus.has(id) and n < causeries.size():
		faits["causerie/" + id] = n + 1
		_ouvrir(id, (causeries[n] as Dictionary).duplicate(true))
		return true
	_vus[id + "/silence"] = true
	_tourner_le_roi((qui["noeud"] as Node3D).global_position)
	_annoncer(Repliques.tirer("dessous/silence/" + id, dessous.textes()["silences"].get(id, []), true))
	return true


func _jouer(id: String, nom: String) -> void:
	faits["scene/" + nom] = 1
	_ouvrir(id, (dessous.textes()["scenes"][nom] as Dictionary).duplicate(true))


func _ouvrir(id: String, contenu: Dictionary) -> void:
	_vus[id] = true
	_scene = id
	var g: Dictionary = cour.gens[id]
	# Il se tourne vers le roi ; Sa Majesté, elle, ne bouge pas de son trône.
	var n: Node3D = g["noeud"]
	if id != "grignote":
		var d := joueur.global_position - n.global_position
		if Vector2(d.x, d.z).length() > 0.2:
			create_tween().tween_property(n, "global_rotation:y", n.global_rotation.y + angle_difference(n.global_rotation.y, atan2(d.x, d.z)), 0.25)
	histoire._ouvrir(n, g["haut"], contenu)


## Plusieurs scènes à la suite, comme si c'en était une.
static func enchainer(scenes: Array) -> Dictionary:
	var noeuds := {}
	for k in scenes.size():
		var s: Dictionary = scenes[k]
		for cle: String in s["noeuds"]:
			var n: Dictionary = (s["noeuds"][cle] as Dictionary).duplicate(true)
			if n.has("suite"):
				n["suite"] = "%d.%s" % [k, n["suite"]]
			elif not n.has("choix") and k + 1 < scenes.size():
				n["suite"] = "%d.%s" % [k + 1, scenes[k + 1]["debut"]]
			for c: Dictionary in n.get("choix", []):
				c["vers"] = "%d.%s" % [k, c["vers"]]
			noeuds["%d.%s" % [k, cle]] = n
	return {"debut": "0." + String(scenes[0]["debut"]), "noeuds": noeuds}


## Il dit adieu, on lui rend la main ; puis ce que la conversation a mis en route.
func _fin_de_scene() -> void:
	if _scene == "":
		return
	_scene = ""
	var l := _suites
	_suites = []
	for c in l:
		c.call()
	histoire.sauvegarder()


## Ce qu'une réplique déclenche (« royaume:… » dans les effets, voir histoire.gd).
func effet(nom: String) -> void:
	match nom:
		"descente", "vannes":
			_suites.append(passer_a.bind(nom))
		"fini":
			_suites.append(_paix)
		"embarquer":
			_suites.append(_embarquer)
		"garde":
			pass
		"lumiere":
			faits["lumiere"] = 1
			dessous.lanterne.force = LUMIERE
			Sons.jouer("jingle_bon", -4.0)
		"verre":
			Sons.jouer("verre", -4.0, randf_range(0.95, 1.1))
			_tituber()
		"confrerie":
			faits["confrerie"] = 1
			histoire.objets["tastevin"] = true
			Sons.jouer("jingle_objet", -3.0)
		_:
			faits[nom] = 1


## Un cran de plus dans l'histoire, et ce qu'il reste à faire.
func passer_a(suivante: String) -> void:
	if ETAPES.find(suivante) <= rang():
		return
	etape = suivante
	_vus.clear()
	Sons.jouer("jingle_quete", -4.0)
	_annoncer(String(dessous.textes()["etapes"][etape]["objectif"]), 1.5)
	histoire.sauvegarder()


## Trois verres, et la pièce respire un peu : l'image se resserre et se relâche, sans jamais pencher.
func _tituber() -> void:
	var c: Camera3D = histoire.camera_dialogue
	if c == null or not Qualite.option("effets"):
		return
	var champ := c.fov
	var tw := c.create_tween()
	for k in 3:
		tw.tween_property(c, "fov", champ + 3.5 / (k + 1), 0.55).set_trans(Tween.TRANS_SINE)
		tw.tween_property(c, "fov", champ - 2.0 / (k + 1), 0.55).set_trans(Tween.TRANS_SINE)
	tw.tween_property(c, "fov", champ, 0.4)


# --- La caméra des conversations ----------------------------------------------------------------------------------------------------------------

## Un rat de trente centimètres se filme au ras du sol ; et quand le roi lui répond, on le voit d'en bas, comme lui.
func _filmer(qui: String, _noeud: Dictionary) -> void:
	if _scene == "" or joueur.get("camera_libre") or histoire.camera_dialogue == null:
		return
	var c: Camera3D = histoire.camera_dialogue
	c.near = 0.05
	var g: Dictionary = cour.gens.get(_scene, {})
	var genes := [[dessous.lanterne.ou - Vector3(0, 0.12, 0), dessous.lanterne.ou + Vector3(0, 0.26, 0), 0.24]] if dessous.dedans() else []
	if qui == "René" or qui == "" or g.is_empty():
		var corps := joueur.get("corps_visuel") as Node3D
		var tete := joueur.global_position + Vector3(0, 1.62, 0)
		if not g.is_empty() and g["rat"]:
			var haut: float = (g["noeud"] as Node3D).global_position.y + float(g["haut"]) - tete.y
			Cadreur.filmer(c, tete - Vector3(0, 0.12, 0), -corps.global_basis.z, 1.55, clampf(haut + 0.12, -1.25, -0.2), 50.0, -1.0, genes)
		else:
			Cadreur.filmer(c, tete, -corps.global_basis.z, 1.55, 0.02, 40.0, -1.0, genes)
		return
	for id: String in cour.gens:
		var p: Dictionary = cour.gens[id]
		if p["nom"] != qui:
			continue
		var n: Node3D = p["noeud"]
		var visage := n.global_position + Vector3(0, float(p["haut"]), 0)
		var vers := joueur.global_position - n.global_position
		_cote = -_cote
		genes.append([joueur.global_position, joueur.global_position + Vector3(0, 1.75, 0), 0.30])
		for autre: String in cour.gens:
			if autre != id:
				var pied: Vector3 = (cour.gens[autre]["noeud"] as Node3D).global_position
				genes.append([pied, pied + Vector3(0, float(cour.gens[autre]["haut"]) + 0.1, 0), 0.14 if cour.gens[autre]["rat"] else 0.26])
		if p["rat"]:
			var grand := id == "grignote"
			Cadreur.filmer(c, visage, vers, 1.45 if grand else 0.92, 0.10 if grand else 0.07, 44.0, _cote, genes)
		else:
			Cadreur.filmer(c, visage, vers, 1.55, 0.04, 40.0, _cote, genes)
		return


# --- Ce qu'il a sous la main -------------------------------------------------------------------------------------------------------------------------

func proche(ici: Vector3) -> Array:
	var id := cour.proche(ici, a_dire)
	if id != "":
		return ["gens", id]
	for k: int in JETONS:
		if not jetons.has(k) and cour.chose_proche("jeton_%d" % k, ici, PORTEE_JETON):
			return ["jeton", k]
	if cour.chose_proche("gras", ici, PORTEE_GRAS) and not Repliques.epuisee("dessous/gras", _effets("gras")):
		return ["gras", ""]
	return []


## À combien de mètres est ce que `proche` a trouvé.
func loin_de(quoi: Array, ici: Vector3) -> float:
	var n: Node3D = cour.gens[quoi[1]]["noeud"] if quoi[0] == "gens" else cour.choses["jeton_%d" % quoi[1] if quoi[0] == "jeton" else "gras"]
	return Vector2(n.global_position.x - ici.x, n.global_position.z - ici.z).length()


func verbe_de(quoi: Array) -> String:
	match String(quoi[0]):
		"gens":
			if quoi[1] in ["rat_7", "rat_8"]:
				return "féliciter l'orchestre"
			return "parler " + _a_qui(cour.gens[quoi[1]]["nom"]) if cour.gens.has(quoi[1]) else ""
		"jeton":
			return "ramasser le jeton"
		"gras":
			return "toucher le Gras"
	return ""


## « à Régine », mais « au pilote ».
static func _a_qui(nom: String) -> String:
	if nom.begins_with("Le "):
		return "au " + nom.substr(3)
	if nom.begins_with("Garde") or nom.begins_with("Bourgeois"):
		return "au " + nom[0].to_lower() + nom.substr(1)
	return "à " + nom.replace("Dame ", "dame ")


func aborder(quoi: Array) -> bool:
	match String(quoi[0]):
		"gens":
			return parler(quoi[1])
		"jeton":
			_ramasser(quoi[1])
			return true
		"gras":
			_toucher_le_gras()
			return true
	return false


func permis(lieu: String, point: String) -> bool:
	match point:
		"vanne":
			return not vannes.has(lieu) and (etape == "vannes" or not Repliques.epuisee("dessous/vanne_fermee", _effets("vanne_fermee")))
		"tombe":
			return not faits.has("scene/tombe") or _reste(lieu, point)
		"livre_d_or":
			return not faits.has("scene/livre_d_or")
		"eau":
			return not Repliques.epuisee("dessous/echo", _effets("echo"))
	return point in TOUJOURS or _reste(lieu, point)


func _reste(lieu: String, point: String) -> bool:
	return not Repliques.epuisee("dessous/%s/%s" % [lieu, point], dessous.textes()["lieux"][lieu]["points"][point]["mots"])


func verbe(_lieu: String, point: String, fiche: Dictionary) -> String:
	if point == "tsf" and _poste:
		return "éteindre le poste"
	return String(fiche["verbe"])


func examiner(lieu: String, point: String, ou: Vector3, angle: float) -> bool:
	var vers := Vector3(sin(angle), 0, cos(angle))
	if point in SIEGES:
		return _s_asseoir(lieu, ou, vers)
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-vers.x, -vers.z)
	match point:
		"vanne":
			_tourner_la_vanne(lieu, ou, vers)
		"tombe":
			if faits.has("scene/tombe"):
				_dire_du_lieu(lieu, point)
			else:
				_mettre_le_roi(ou, vers)
				_recit("tombe")
		"livre_d_or":
			_mettre_le_roi(ou, vers)
			_recit("livre_d_or")
		"eau":
			joueur.call("geste", "regarder")
			_annoncer(Repliques.tirer("dessous/echo", _effets("echo"), true))
		"vitre":
			Sons.jouer("toc_vitre", -4.0)
			silure.appeler(1.0)
			_annoncer(Repliques.tirer("dessous/vitre", _effets("vitre"), true))
		"tsf":
			_allumer_le_poste(ou + vers * 0.6)
		"bassin":
			_se_baigner(ou, vers)
		"periscope":
			_regarder_dehors()
		"levier":
			_attendre_le_train(ou, vers)
		"boules":
			_lancer_une_boule()
		_:
			_dire_du_lieu(lieu, point)
	return true


func _dire_du_lieu(lieu: String, point: String) -> void:
	joueur.call("geste", "fouiller", 0.8)
	_annoncer(Repliques.tirer("dessous/%s/%s" % [lieu, point], dessous.textes()["lieux"][lieu]["points"][point]["mots"], true))


## Une scène où il n'y a que lui : devant sa tombe, devant une page blanche.
func _recit(nom: String) -> void:
	faits["scene/" + nom] = 1
	_scene = "René"
	histoire._ouvrir(joueur, 1.6, (dessous.textes()["scenes"][nom] as Dictionary).duplicate(true))


func _tourner_le_roi(vers: Vector3) -> void:
	var d := vers - joueur.global_position
	if Vector2(d.x, d.z).length() > 0.2:
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-d.x, -d.z)


## Le siège est devant lui : on cherche à quelle hauteur.
func _s_asseoir(lieu: String, ou: Vector3, vers: Vector3) -> bool:
	var espace := get_world_3d().direct_space_state
	for k in 9:
		var p := ou + vers * (0.40 + 0.07 * k)
		var t := espace.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3(0, 1.0, 0), p, 1))
		if t.is_empty() or t["position"].y - ou.y < 0.28 or t["position"].y - ou.y > 0.66:
			continue
		joueur.call("asseoir", t["position"] + vers * 0.16, atan2(vers.x, vers.z), ou)
		var cle: String = ASSIS.get(lieu, "banc")
		_annoncer(Repliques.tirer("dessous/" + cle, _effets(cle), true))
		return true
	return false


# --- Les jetons, la Confrérie --------------------------------------------------------------------------------------------------------------------------

func _ramasser(k: int) -> void:
	if jetons.has(k):
		return
	jetons[k] = "trouve"
	var n: Node3D = cour.choses.get("jeton_%d" % k)
	if n:
		_tourner_le_roi(n.global_position)
		cour.choses.erase("jeton_%d" % k)
		var tw := n.create_tween()
		tw.tween_interval(0.35)
		tw.tween_property(n, "global_position", joueur.global_position + Vector3(0, 1.05, 0), 0.30).set_trans(Tween.TRANS_SINE)
		tw.tween_callback(n.queue_free)
	joueur.call("geste", "fouiller", 0.9)
	Sons.jouer("jingle_objet", -3.0)
	_annoncer(String(dessous.textes()["jetons"][str(k)]))
	histoire.sauvegarder()


func _rendre_les_jetons() -> void:
	var l := []
	for k: int in _a_rendre():
		jetons[k] = "rendu"
		l.append(dessous.textes()["scenes"]["taurin_grade_%d" % k])
	if jetons.size() == JETONS.size() and not faits.has("scene/taurin_fin"):
		faits["scene/taurin_fin"] = 1
		l.append(dessous.textes()["scenes"]["taurin_fin"])
	_ouvrir("taurin", enchainer(l))


# --- Les choses qui font quelque chose --------------------------------------------------------------------------------------------------------------------

func _tourner_la_vanne(lieu: String, ou: Vector3, vers: Vector3) -> void:
	if etape != "vannes":
		joueur.call("geste", "fouiller", 1.0)
		Sons.jouer("plaque_coincee", -6.0)
		_annoncer(Repliques.tirer("dessous/vanne_fermee", _effets("vanne_fermee"), true))
		return
	_affaire = true
	_parole = false
	joueur.set("bloque", true)
	_mettre_le_roi(ou, vers)
	histoire._alleger(true)
	var volant: Node3D = cour.choses.get("volant_" + lieu)
	# Trois quarts arrière : ses mains, le volant, et la conduite qui se réveille.
	var but := ou + vers * 0.45 + Vector3(0, 1.22, 0)
	Cadreur.filmer(_oeil, but, -vers, 2.3, 0.42, 46.0, _cote)
	joueur.call("geste", "fouiller", 3.2)
	await get_tree().create_timer(0.45).timeout
	Sons.jouer("vanne", -1.0)
	if volant:
		var tw := volant.create_tween()
		tw.tween_method(func(a: float) -> void: volant.basis = Basis(Vector3.UP, atan2(-vers.x, -vers.z)) * Basis(Vector3.BACK, a), 0.0, 0.35, 0.5).set_trans(Tween.TRANS_BACK)
		tw.tween_method(func(a: float) -> void: volant.basis = Basis(Vector3.UP, atan2(-vers.x, -vers.z)) * Basis(Vector3.BACK, a), 0.35, TAU + 1.1, 1.9).set_trans(Tween.TRANS_SINE)
	await get_tree().create_timer(2.6).timeout
	vannes[lieu] = true
	Sons.jouer("eau_lointaine", -2.0)
	_parole = true
	var phrase := String(_effets("vanne_%d" % vannes.size())[0])
	_annoncer(phrase)
	await get_tree().create_timer(1.4 + phrase.length() / 24.0).timeout
	_rendre_la_main()
	if vannes.size() == VANNES.size():
		await get_tree().create_timer(1.2).timeout
		passer_a("baignoire")


func _rendre_la_main() -> void:
	histoire.rendre_la_main()
	_affaire = false
	_parole = false
	histoire.sauvegarder()


func _toucher_le_gras() -> void:
	var n: Node3D = cour.choses.get("gras")
	if n == null:
		return
	_tourner_le_roi(n.global_position)
	joueur.call("geste", "fouiller", 0.9)
	Sons.jouer("gras", -3.0, randf_range(0.9, 1.05))
	_annoncer(Repliques.tirer("dessous/gras", _effets("gras"), true))
	# Un oeil s'ouvre, tout tremble, et il se rendort.
	(n.get_child(1) as Node3D).visible = false
	(n.get_child(2) as Node3D).visible = true
	var tw := n.create_tween()
	for k in 5:
		tw.tween_property(n, "scale", Vector3(1.0 + 0.05 / (k + 1), 1.0 - 0.06 / (k + 1), 1.0), 0.13)
		tw.tween_property(n, "scale", Vector3(1.0 - 0.03 / (k + 1), 1.0 + 0.04 / (k + 1), 1.0), 0.13)
	tw.tween_property(n, "scale", Vector3.ONE, 0.2)
	tw.tween_interval(1.3)
	tw.tween_callback(func() -> void:
		(n.get_child(1) as Node3D).visible = true
		(n.get_child(2) as Node3D).visible = false)


func _allumer_le_poste(ou: Vector3) -> void:
	Sons.jouer("interrupteur", -6.0)
	if _poste:
		_eteindre_le_poste()
		return
	var n := Node3D.new()
	n.name = "Poste"
	add_child(n)
	n.global_position = ou + Vector3(0, 0.9, 0)
	_poste = Sons.attacher("valse_du_palier", n, 2.6)
	if _poste:
		_poste.volume_db = -3.0
		_poste.play()
	_annoncer(Repliques.tirer("dessous/tsf", _effets("tsf"), true))


func _eteindre_le_poste() -> void:
	if _poste:
		_poste.get_parent().queue_free()
		_poste = null


## Dans l'eau tiède jusqu'au col, couronne comprise. Il en sort quand il veut.
func _se_baigner(ou: Vector3, vers: Vector3) -> void:
	_affaire = true
	joueur.set("bloque", true)
	await dessous.interieurs._fondu(1.0, "")
	var fond := ou + vers * 2.05
	joueur.call("asseoir", Vector3(fond.x, ou.y - 0.62, fond.z), atan2(vers.x, vers.z), ou)
	joueur.set("lacet", atan2(vers.x, vers.z) + 0.5)
	Sons.jouer("bain", -4.0)
	histoire.survie.bagarre.dignite = 100.0
	joueur.set("bloque", false)
	await dessous.interieurs._fondu(0.0, "")
	_affaire = false
	_annoncer(Repliques.tirer("dessous/bain", _effets("bain"), true))


## Le périscope : la vraie ville, vue de la rivière, à travers un rond de verre.
func _regarder_dehors() -> void:
	_affaire = true
	joueur.set("bloque", true)
	Sons.jouer("grille", -8.0, 0.8)
	await dessous.interieurs._fondu(1.0, "")
	histoire._alleger(true)
	dessous.voir_dehors(true, Periscope.LENTILLE)
	var jeu := Periscope.new()
	jeu.dessous = dessous
	add_child(jeu)
	jeu.preparer(histoire.logis, null)
	await get_tree().create_timer(0.25).timeout
	await dessous.interieurs._fondu(0.0, "")
	_parole = true
	_annoncer(Repliques.tirer("dessous/periscope", _effets("periscope"), true))
	await jeu.fini
	_parole = false
	Sons.jouer("grille", -8.0, 0.7)
	await dessous.interieurs._fondu(1.0, "")
	jeu.queue_free()
	dessous.voir_dehors(false)
	_rendre_la_main()
	await dessous.interieurs._fondu(0.0, "")


## Le levier du signal, au terminus oublié. Ce n'est pas l'heure du train : c'est justement pour cela qu'il passe.
func _attendre_le_train(ou: Vector3, vers: Vector3) -> void:
	_affaire = true
	joueur.set("bloque", true)
	_mettre_le_roi(ou, vers)
	histoire._alleger(true)
	joueur.call("geste", "fouiller", 0.9)
	var r: Transform3D = dessous.repere_de("tunnel")
	_oeil.fov = 58.0
	_oeil.look_at_from_position(r * Vector3(37.8, 1.50, 0.42), r * Vector3(20.0, 1.55, 0.05))
	_oeil.current = true
	await get_tree().create_timer(0.35).timeout
	var train := Train.new()
	train.name = "TrainFantome"
	add_child(train)
	train.preparer(r)
	_tourner_le_roi(r * Vector3(20.0, 0.0, -0.8))
	joueur.call("geste", "regarder")
	while train.tete() < 35.0:
		await get_tree().process_frame
	# Il est passé devant : on se retourne pour le voir entrer dans le mur.
	_oeil.look_at_from_position(r * Vector3(28.6, 1.62, 1.78), r * Vector3(43.0, 1.50, -0.55))
	_tourner_le_roi(r * Vector3(44.0, 0.0, -0.8))
	joueur.call("geste", "vertige", 0.5)
	await train.passe
	train.queue_free()
	_parole = true
	_annoncer(Repliques.tirer("dessous/levier", _effets("levier"), true))
	await get_tree().create_timer(0.8).timeout
	_rendre_la_main()


## La boule de fort : quelques secondes d'allée, et une distance au tire-bouchon.
func _lancer_une_boule() -> void:
	_affaire = true
	joueur.set("bloque", true)
	await dessous.interieurs._fondu(1.0, "")
	histoire._alleger(true)
	var jeu := Boule.new()
	jeu.dessous = dessous
	add_child(jeu)
	jeu.preparer(histoire.logis, null)
	await dessous.interieurs._fondu(0.0, "")
	var loin: int = await jeu.fini
	_parole = true
	var phrases: Array = _effets("boules")
	if loin == 0:
		_annoncer(Repliques.tirer("dessous/boules/touche", _effets("boules_touche")))
		await get_tree().create_timer(2.2).timeout
	elif not Repliques.epuisee("dessous/boules", phrases):
		_annoncer(Repliques.tirer("dessous/boules", phrases, true))
		await get_tree().create_timer(2.2).timeout
	if loin > 0:
		var mieux := adresse < 0 or loin < adresse
		_annoncer(Repliques.tirer("dessous/boules/" + ("mieux" if mieux else "mesure"), _effets("boules_mieux" if mieux else "boules_mesure")) % loin)
	if adresse < 0 or loin < adresse:
		adresse = loin
		Sons.jouer("jingle_bon", -5.0)
	await get_tree().create_timer(1.2).timeout
	await dessous.interieurs._fondu(1.0, "")
	jeu.queue_free()
	_rendre_la_main()
	await dessous.interieurs._fondu(0.0, "")


# --- La chasse royale ----------------------------------------------------------------------------------------------------------------------------------------

func _embarquer() -> void:
	_affaire = true
	_parole = false
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	histoire._alleger(true)
	await dessous.interieurs._fondu(1.0, "")
	var premiere := etape == "baignoire"
	for id in ["nacelle", "gras"]:
		if cour.choses.has(id):
			(cour.choses[id] as Node3D).visible = false
	nacelle = Nacelle.new()
	nacelle.name = "Descente"
	nacelle.dessous = dessous
	nacelle.avec_le_gras = premiere
	nacelle.passee_devant_la_cour.connect(func() -> void: cour.applaudir(true))
	add_child(nacelle)
	nacelle.preparer(histoire.logis, null)
	await dessous.interieurs._fondu(0.0, "")
	var pris: int = await nacelle.fini
	var mot := Repliques.tirer("dessous/nacelle/arrivee", dessous.textes()["nacelle"]["arrivee"], true)
	await dessous.interieurs._fondu(1.0, mot)
	await get_tree().create_timer(0.5 + mot.length() / 26.0).timeout
	dessous.vus["port"] = true
	nacelle.ranger()
	nacelle.queue_free()
	nacelle = null
	cour.applaudir(false)
	tours += 1
	var arrivee := Cour.repere("r_port", "signer")
	if premiere:
		await _servir_le_dessert()
		record = pris
		etape = "traite"
		_vus.clear()
		faits.erase("scene/traite")
	dessous.arriver_a(arrivee.origin, arrivee.basis.z)
	cour.vider()
	cour.suivre(joueur.global_position)
	histoire.rendre_la_main()
	joueur.set("bloque", true)
	await get_tree().create_timer(0.3).timeout
	if premiere:
		joueur.set("bloque", false)
		_affaire = false
		histoire.sauvegarder()
		_signer()
		await dessous.interieurs._fondu(0.0, "")
		return
	joueur.set("bloque", false)
	await dessous.interieurs._fondu(0.0, "")
	_affaire = false
	var mieux := pris > record
	record = maxi(record, pris)
	Sons.jouer("jingle_bon" if mieux else "jingle_objet", -4.0)
	var cle := "record" if mieux else "compte"
	_annoncer(Repliques.tirer("dessous/nacelle/" + cle, dessous.textes()["nacelle"][cle]) % pris)
	histoire.sauvegarder()


## Derrière la vitre du salon, quelqu'un attendait qu'on le serve.
func _servir_le_dessert() -> void:
	var r: Transform3D = dessous.repere_de("hublot")
	dessous.morceaux.poser(dessous.morceaux.autour(r * Vector3(5.5, 1.0, 0.0), 14.0))
	silure.montrer(true)
	_oeil.fov = 74.0
	_oeil.look_at_from_position(r * Vector3(6.0, 1.52, -1.35), r * Vector3(5.2, 1.50, -4.6))
	_oeil.current = true
	RenderingServer.global_shader_parameter_set("torche", Vector4(0, -1000, 0, 0))
	var proie := Node3D.new()
	add_child(proie)
	proie.add_child(Objets.objet("gras"))
	proie.add_child(Objets.objet("gras_eveil"))
	proie.scale = Vector3.ONE * 0.42
	await dessous.interieurs._fondu(0.0, "")
	var phrases: Array = dessous.textes()["nacelle"]["gobe"]
	_parole = true
	_annoncer(phrases[0], 0.5)
	await silure.avaler(proie)
	_annoncer(phrases[1], 0.5)
	await get_tree().create_timer(3.4).timeout
	await dessous.interieurs._fondu(1.0, "")
	_parole = false
	silure.montrer(false)


## Le traité : le roi devant la caisse, le chambellan dessus, et la Régie qui surveille.
func _signer() -> void:
	var s := Cour.repere("r_port", "signer")
	cour.suivre(joueur.global_position)
	if not cour.gens.has("rat_9") or not cour.gens.has("regine"):
		return
	_mettre_le_roi(s.origin, s.basis.z)
	_jouer("rat_9", "traite")


## La paix est signée : toutes les plaques s'ouvrent, dans les deux sens.
func _paix() -> void:
	for id: String in dessous.plan()["regards"]:
		dessous.ouvertes[id] = true
	cour.au_port = true
	passer_a("fini")
	Chronique.noter("traites")
	cour.applaudir(true)
	_annoncer(String(dessous.textes()["etapes"]["fini"]["histoire"]), 1.5)
	get_tree().create_timer(6.0).timeout.connect(func() -> void: cour.applaudir(false))
