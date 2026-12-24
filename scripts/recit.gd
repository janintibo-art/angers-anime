extends Node3D
## Ce qu'ont en commun les histoires du dessous : le royaume des rats (royaume.gd) et l'ardoise du roi (fonds.gd). Aborder
## quelqu'un, le laisser parler, filmer la conversation, regarder une chose, s'asseoir, avancer d'une étape.
##
## Les textes viennent tous de donnees/dessous.json (outils/dessous/) ; les gens se tiennent où leur troupe les met (troupe.gd).

const Troupe := preload("res://scripts/troupe.gd")
const Cadreur := preload("res://scripts/cadreur.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
const Objets := preload("res://scripts/objets_dessous.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Casque := preload("res://scripts/casque.gd")
const Sons := preload("res://scripts/sons.gd")
const Perso := preload("res://scripts/personnage.gd")
const Chronique := preload("res://scripts/chronique.gd")

var dessous: Node3D
var histoire: Node3D
var joueur: CharacterBody3D
var cour: Troupe

## Sauvegardé.
var etape := "inconnu":
	set(v):
		etape = v
		_etape_changee()
var faits := {}                # scènes jouées, conversations servies, titres reçus

var _scene := ""               # avec qui il parle
var _affaire := false
var _parole := false           # une affaire est en cours, mais le narrateur a la parole
var _suites: Array[Callable] = []   # ce qui arrivera une fois la conversation finie
var _vus := {}                 # ceux à qui il a déjà parlé pendant cette visite
var _oeil: Camera3D
var _cote := 1.0


func preparer(p_dessous: Node3D) -> void:
	dessous = p_dessous
	histoire = dessous.histoire
	joueur = dessous.joueur
	cour = _troupe()
	cour.name = "Cour"
	add_child(cour)
	cour.preparer(dessous, self)
	_oeil = Camera3D.new()
	_oeil.name = "Oeil"
	_oeil.near = 0.06
	_oeil.far = 90.0
	add_child(_oeil)
	histoire.dialogue.replique.connect(_filmer)
	histoire.dialogue.termine.connect(_fin_de_scene)


# --- Ce que chaque histoire écrit pour elle ------------------------------------------------------------------------------------------

func _troupe() -> Troupe:
	return Troupe.new()


## Où en est cette étape, dans l'ordre ; et ce qu'en dit le livre : étape -> {"histoire", "objectif"}.
func rang_de(_e: String) -> int:
	return 0


func mots_des_etapes() -> Dictionary:
	return {}


func _etape_changee() -> void:
	pass


## La scène que cette étape réserve à quelqu'un, si elle n'a pas été jouée.
func _scene_due(_id: String) -> String:
	return ""


## A-t-il encore cette conversation-là à lui offrir, dans l'état où sont les choses ?
func _peut_causer(id: String, n: int) -> bool:
	return n < (dessous.textes()["causeries"].get(id, []) as Array).size()


## Ce qu'une réplique déclenche (« royaume:… », « fonds:… » dans les effets, voir histoire.gd).
func effet(nom: String) -> void:
	faits[nom] = 1


## Plusieurs fois par seconde, tant qu'il est chez elle : qui est là, et à qui c'est de parler.
func regarder(_place: Dictionary) -> void:
	pass


func changer_de_lieu(_place: Dictionary) -> void:
	pass


## Il s'en va : tout le monde rentre chez soi.
func partir() -> void:
	cour.vider()


## Où elle l'attend, pour le fil d'or (guide.gd) : {cle, nom, ou, icone, porte, lieu, place}. Rien quand elle est finie.
func but() -> Dictionary:
	return {}


## Ce qu'il a sous la main et qui n'est pas un point du lieu : [sorte, qui]. Le verbe, puis la touche E.
func proche(_ici: Vector3) -> Array:
	return []


func verbe_de(_quoi: Array) -> String:
	return ""


func aborder(_quoi: Array) -> bool:
	return false


## Un point du lieu : répond-il encore, que dit-on en l'approchant, et que se passe-t-il ?
func permis(lieu: String, point: String) -> bool:
	return _reste(lieu, point)


func verbe(_lieu: String, _point: String, fiche: Dictionary) -> String:
	return String(fiche["verbe"])


func examiner(_lieu: String, _point: String, _ou: Vector3, _angle: float) -> bool:
	return false


# --- Où il en est ---------------------------------------------------------------------------------------------------------------------

func rang() -> int:
	return rang_de(etape)


## Il a la parole, il tourne une vanne, il descend un fleuve : rien d'autre ne répond.
func occupe() -> bool:
	return _affaire or _scene != ""


## Le roi n'est plus à lui : une scène filmée, une machine, un petit jeu.
func pris() -> bool:
	return _affaire


func raconte() -> bool:
	return _affaire and _parole


func _pres_de(id: String, portee: float) -> bool:
	if not cour.gens.has(id):
		return false
	var p: Vector3 = (cour.gens[id]["noeud"] as Node3D).global_position
	var ici := joueur.global_position
	return Vector2(p.x - ici.x, p.z - ici.z).length() < portee


## Quelqu'un disparaît derrière lui : la prochaine fois sera une autre visite.
func adieu(id: String) -> void:
	_vus.erase(id)


func _relire_les_faits(e: Dictionary) -> void:
	faits = {}
	for k in e.get("faits", {}):
		faits[k] = int(e["faits"][k])
	cour.vider()
	_vus.clear()


## La première fois qu'il met les pieds quelque part.
func decouvrir(place: Dictionary) -> void:
	_annoncer(String(dessous.textes()["lieux"].get(place["nom"], {}).get("arrivee", "")))


## Un cran de plus dans l'histoire, et ce qu'il reste à faire.
func passer_a(suivante: String) -> void:
	if rang_de(suivante) <= rang():
		return
	etape = suivante
	_vus.clear()
	Sons.jouer("jingle_quete", -4.0)
	_annoncer(String(mots_des_etapes()[etape]["objectif"]), 1.5)
	histoire.sauvegarder()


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


func _tourner_le_roi(vers: Vector3) -> void:
	var d := vers - joueur.global_position
	if Vector2(d.x, d.z).length() > 0.2:
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-d.x, -d.z)


## Il prend la main : le joueur n'a plus que ses yeux.
func _prendre_la_main() -> void:
	_affaire = true
	_parole = false
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	histoire._alleger(true)


func _rendre_la_main() -> void:
	histoire.rendre_la_main()
	_affaire = false
	_parole = false
	histoire.sauvegarder()


# --- Se parler ---------------------------------------------------------------------------------------------------------------------------

## Quelqu'un a-t-il encore quelque chose à lui dire ? Une scène, une conversation par visite, un silence, puis plus rien.
func a_dire(id: String) -> bool:
	if _scene_due(id) != "":
		return true
	if not dessous.textes()["causeries"].has(id):
		return false
	if not _vus.has(id) and _peut_causer(id, int(faits.get("causerie/" + id, 0))):
		return true
	return not _vus.has(id + "/silence") and not Repliques.epuisee("dessous/silence/" + id, dessous.textes()["silences"][id])


## La touche E devant quelqu'un.
func parler(id: String) -> bool:
	if not cour.gens.has(id):
		return false
	var due := _scene_due(id)
	if due != "":
		_jouer(id, due)
		return true
	var n := int(faits.get("causerie/" + id, 0))
	if not _vus.has(id) and _peut_causer(id, n):
		faits["causerie/" + id] = n + 1
		_ouvrir(id, (dessous.textes()["causeries"][id][n] as Dictionary).duplicate(true))
		return true
	_vus[id + "/silence"] = true
	_tourner_le_roi((cour.gens[id]["noeud"] as Node3D).global_position)
	_annoncer(Repliques.tirer("dessous/silence/" + id, dessous.textes()["silences"].get(id, []), true))
	return true


func _jouer(id: String, nom: String) -> void:
	faits["scene/" + nom] = 1
	_ouvrir(id, (dessous.textes()["scenes"][nom] as Dictionary).duplicate(true))


func _ouvrir(id: String, contenu: Dictionary) -> void:
	_vus[id] = true
	_scene = id
	var g: Dictionary = cour.gens[id]
	# Il se tourne vers le roi.
	var n: Node3D = g["noeud"]
	if _se_tourne(id):
		var d := joueur.global_position - n.global_position
		if Vector2(d.x, d.z).length() > 0.2:
			create_tween().tween_property(n, "global_rotation:y", n.global_rotation.y + angle_difference(n.global_rotation.y, atan2(d.x, d.z)), 0.25)
	histoire._ouvrir(n, g["haut"], contenu)


## Celui-ci se tourne-t-il quand on lui parle ?
func _se_tourne(_id: String) -> bool:
	return true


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


## Une scène où il n'y a que lui : devant sa tombe, devant une page blanche.
func _recit(nom: String) -> void:
	faits["scene/" + nom] = 1
	_scene = "René"
	histoire._ouvrir(joueur, 1.6, (dessous.textes()["scenes"][nom] as Dictionary).duplicate(true))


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


# --- La caméra des conversations ----------------------------------------------------------------------------------------------------------------

## Un rat de trente centimètres se filme au ras du sol ; et quand le roi lui répond, on le voit d'en bas, comme lui.
func _filmer(qui: String, _noeud: Dictionary) -> void:
	if _scene == "" or joueur.get("camera_libre") or histoire.camera_dialogue == null or Casque.en_ville():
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

## Le nœud de ce que `proche` a trouvé.
func _noeud_de(quoi: Array) -> Node3D:
	return cour.gens[quoi[1]]["noeud"] if quoi[0] == "gens" else cour.choses[quoi[1]]


## À combien de mètres il est.
func loin_de(quoi: Array, ici: Vector3) -> float:
	var n := _noeud_de(quoi)
	return Vector2(n.global_position.x - ici.x, n.global_position.z - ici.z).length()


## « à Régine », mais « au pilote ».
static func _a_qui(nom: String) -> String:
	if nom.begins_with("Le "):
		return "au " + nom.substr(3)
	if nom.begins_with("Garde") or nom.begins_with("Bourgeois"):
		return "au " + nom[0].to_lower() + nom.substr(1)
	return "à " + nom.replace("Dame ", "dame ")


func _reste(lieu: String, point: String) -> bool:
	return not Repliques.epuisee("dessous/%s/%s" % [lieu, point], dessous.textes()["lieux"][lieu]["points"][point]["mots"])


func _dire_du_lieu(lieu: String, point: String) -> void:
	joueur.call("geste", "fouiller", 0.8)
	_annoncer(Repliques.tirer("dessous/%s/%s" % [lieu, point], dessous.textes()["lieux"][lieu]["points"][point]["mots"], true))


## Le siège est devant lui : on cherche à quelle hauteur.
func _s_asseoir(ou: Vector3, vers: Vector3, cle := "banc") -> bool:
	var espace := get_world_3d().direct_space_state
	for k in 9:
		var p := ou + vers * (0.40 + 0.07 * k)
		var t := espace.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3(0, 1.0, 0), p, 1))
		if t.is_empty() or t["position"].y - ou.y < 0.28 or t["position"].y - ou.y > 0.66:
			continue
		joueur.call("asseoir", t["position"] + vers * 0.16, atan2(vers.x, vers.z), ou)
		_annoncer(Repliques.tirer("dessous/" + cle, _effets(cle), true))
		return true
	return false
