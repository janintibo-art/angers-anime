extends Node
## La Rumeur : l'intelligence de la ville. Elle relie les cerveaux de tous les gens d'Angers (cerveau.gd).
## Ce que fait le roi devient une nouvelle. Ceux qui l'ont vu la savent, et la racontent à ceux qu'ils connaissent, de proche
## en proche ; passée par trop de bouches, elle enfle. C'est elle aussi qui fait comparer à deux amis ce que le roi leur a
## répondu, qui porte un secret mal gardé jusqu'à son propriétaire, et qui choisit qui l'on croise dans la rue.
##
## Les nouvelles et ce qu'elles changent sont dans donnees/causeries.json. Pour en lancer une : Rumeur.fait("evasion").

const Cerveau := preload("res://scripts/cerveau.gd")
const Repliques := preload("res://scripts/repliques.gd")
const TEXTES := "res://donnees/causeries.json"
## Une conversation entre deux habitants, toutes les tant de secondes.
const TOUR := 6.0
## La même nouvelle, deux fois de suite, n'en fait qu'une.
const REDITE := 90.0
## Au-delà de tant de bouches, plus personne n'écoute.
const BOUCHES := 7
## Jusqu'où l'on voit ce que fait le roi.
const VUE := 32.0

## Quelqu'un vient de changer d'avis sur le roi : son nouveau degré (cerveau.gd), et celui d'avant.
signal avis_change(c: Cerveau, avant: int)
## On connaît désormais le nom de cette personne.
signal rencontre(c: Cerveau)

static var instance: Node = null

var histoire: Node3D
var cerveaux := {}
var textes := {}
var nouvelles := {}     # nouvelle -> {"a": heure, "fois": combien de fois, "qui": la victime}
var messages := {}      # « de>pour » -> 1 confié au roi, 2 remis, 3 la réponse est revenue
var secrets := {}       # ce que le roi sait : id -> heure
var trahis := {}        # id -> heure où la personne apprendra que le roi a parlé
var connus := {}        # id -> vrai : le roi connaît son nom
var renoues := {}       # « id>id » -> ce qu'ils sont désormais l'un pour l'autre, grâce à lui
## Les derniers sujets abordés, tous interlocuteurs confondus : on n'entend pas deux fois de suite parler de la même chose.
var sujets: Array[String] = []
var _dans := TOUR


func _init() -> void:
	instance = self
	textes = JSON.parse_string(FileAccess.get_file_as_string(TEXTES))
	for id in Cerveau.fiches():
		cerveaux[id] = Cerveau.new(id)


func _exit_tree() -> void:
	if instance == self:
		instance = null


# --- Les nouvelles ---------------------------------------------------------------------------------

## Le roi vient de faire quelque chose qui se raconte. `victime` : l'habitant à qui il l'a fait, s'il a un nom.
static func fait(nouvelle: String, victime := "") -> void:
	if instance:
		instance._arrive(nouvelle, victime)


func _arrive(nouvelle: String, victime: String) -> void:
	if not (textes["nouvelles"] as Dictionary).has(nouvelle):
		return
	var h := Cerveau.heure()
	var deja: Dictionary = nouvelles.get(nouvelle, {})
	var recente: bool = not deja.is_empty() and h - float(deja["a"]) < REDITE
	nouvelles[nouvelle] = {"a": h, "fois": int(deja.get("fois", 0)) + 1, "qui": victime if victime != "" else String(deja.get("qui", ""))}
	if cerveaux.has(victime):
		_faire_tort(cerveaux[victime], nouvelle)
	if recente:
		return
	var vu := false
	for id in _temoins():
		if id != victime:
			apprendre(cerveaux[id], nouvelle, "", 0)
			vu = true
	if not vu:
		# Personne de connu dans les parages, mais la rue a des yeux : cela arrive à l'oreille des plus bavards.
		var reste := cerveaux.values().filter(func(c: Cerveau) -> bool: return not c.sait.has(nouvelle) and c.caractere("bavard") >= 7.0)
		reste.shuffle()
		for c in reste.slice(0, 2):
			apprendre(c, nouvelle, "*", 1)


## Les habitants assez près du roi pour avoir tout vu.
func _temoins() -> Array:
	return histoire.presents(VUE) if histoire else []


## Celui à qui le roi a fait du mal n'a besoin de personne pour l'apprendre.
func _faire_tort(c: Cerveau, nouvelle: String) -> void:
	c.sait[nouvelle] = ["", Cerveau.heure(), 0, true]
	c.noter("tort")
	c.noter("faute")        # tant qu'il n'a pas pardonné
	aimer(c, -30.0 if nouvelle in ["coup", "impot"] else -24.0)


## Quelqu'un apprend une nouvelle, et en pense ce que son caractère lui en fait penser.
func apprendre(c: Cerveau, nouvelle: String, de: String, bouches: int) -> void:
	if c.sait.has(nouvelle):
		return
	c.apprendre(nouvelle, de, bouches)
	var n: Dictionary = textes["nouvelles"][nouvelle]
	var gouts: Dictionary = (textes["gouts"] as Dictionary).get(c.id, {})
	var effet := float(gouts.get(nouvelle, n["tous"]))
	var victime := String((nouvelles.get(nouvelle, {}) as Dictionary).get("qui", ""))
	if victime != "" and (c.fiche["liens"] as Dictionary).has(victime):
		effet += float(n["amis"]) * float(c.fiche["liens"][victime][0]) / 8.0      # le malheur d'un ennemi ne fâche personne
	aimer(c, effet)


## L'avis d'un habitant sur le roi change ; on prévient quand il passe un cap.
func aimer(c: Cerveau, combien: float) -> void:
	var avant := c.degre()
	c.aimer(combien)
	if c.degre() != avant:
		avis_change.emit(c, avant)


func connaitre(id: String) -> void:
	if cerveaux.has(id) and not connus.has(id):
		connus[id] = true
		rencontre.emit(cerveaux[id])


## Son nom si le roi le connaît, sinon son allure.
func nom_de(c: Cerveau) -> String:
	return c.nom() if connus.has(c.id) else String(c.fiche["allure"])


## Ce que le narrateur dit de quelqu'un, sans redite : « gestes/paie », « cadeaux/aime »…
func raconter(rubrique: String, c: Cerveau) -> String:
	var liste: Variant = textes
	for cle in rubrique.split("/"):
		liste = liste[cle]
	return Repliques.majuscule(Repliques.tirer("narrateur/" + rubrique, liste).format({"nom": nom_de(c)}))


## Cet habitant est-il du côté du roi ? Un nom vide (un simple passant) ne l'est pas.
func ami(id: String) -> bool:
	return cerveaux.has(id) and (cerveaux[id] as Cerveau).degre() >= Cerveau.COPAIN


## Le roi a rapproché deux personnes (une soirée, logis.gd) : leur lien vaut désormais autant, dans les deux sens.
func renouer(a: String, b: String, valeur: int) -> void:
	for x in [[a, b], [b, a]]:
		renoues["%s>%s" % x] = valeur
		_relier(x[0], x[1], valeur)


func _relier(a: String, b: String, valeur: int) -> void:
	var liens: Dictionary = (cerveaux[a] as Cerveau).fiche["liens"]
	liens[b] = [valeur, String((liens.get(b, [0, ""]) as Array)[1])]


## Le roi a payé ce qu'il devait à cette personne : elle n'attend plus d'excuse.
func reparer(id: String) -> void:
	if cerveaux.has(id):
		(cerveaux[id] as Cerveau).notes.erase("faute")
		aimer(cerveaux[id], 18.0)


# --- De bouche à oreille ---------------------------------------------------------------------------

func _process(delta: float) -> void:
	if histoire == null or not histoire.pret:
		return
	_dans -= delta
	if _dans <= 0.0:
		_dans = TOUR
		tour()


## Du temps a passé d'un coup (une nuit au poste, un trajet) : les langues, elles, n'ont pas arrêté.
func laisser_passer(secondes: float) -> void:
	for k in mini(int(secondes / TOUR), 60):
		tour()


## Deux personnes qui se connaissent se croisent quelque part en ville. Les plus bavards sortent le plus.
func tour() -> void:
	var h := Cerveau.heure()
	for id in trahis.keys():
		if h >= float(trahis[id]) and not (cerveaux[id] as Cerveau).notes.has("trahi"):
			_apprendre_la_trahison(cerveaux[id])
	var pleins := cerveaux.values().filter(func(c: Cerveau) -> bool: return not c.sait.is_empty() or c.reponses.has("question"))
	if pleins.is_empty():
		return
	var total := 0.0
	for c in pleins:
		total += 1.0 + c.caractere("bavard")
	var de := randf() * total
	for c in pleins:
		de -= 1.0 + c.caractere("bavard")
		if de <= 0.0:
			_se_parler(c, cerveaux[(c.fiche["liens"] as Dictionary).keys().pick_random()])
			return


func _se_parler(a: Cerveau, b: Cerveau) -> void:
	_raconter(a, b)
	_raconter(b, a)
	# « Il m'a dit qu'il était acteur. — À moi, qu'il était roi. »
	if a.reponses.has("question") and b.reponses.has("question") and a.reponses["question"] != b.reponses["question"]:
		for c: Cerveau in [a, b]:
			if not c.notes.has("contradiction") and c.inedit(c.dit.get("contradiction")):
				c.noter("contradiction")
				break       # un seul des deux ira demander des comptes


## La nouvelle la plus fraîche que l'un sait et que l'autre ignore.
func _raconter(de: Cerveau, a: Cerveau) -> void:
	var mieux := ""
	for n in de.sait:
		if not a.sait.has(n) and int(de.sait[n][2]) < BOUCHES and (mieux == "" or float(de.sait[n][1]) > float(de.sait[mieux][1])):
			mieux = n
	if mieux != "":
		apprendre(a, mieux, de.id, int(de.sait[mieux][2]) + 1)


# --- Les secrets et les messages --------------------------------------------------------------------

## Le roi répète un secret : son propriétaire finira par l'apprendre.
func trahir(id: String) -> void:
	if not trahis.has(id):
		trahis[id] = Cerveau.heure() + randf_range(150.0, 420.0)
	_arrive("bavard", "")


func _apprendre_la_trahison(c: Cerveau) -> void:
	c.noter("trahi")
	if c.id in textes["ravis_d_etre_trahis"]:
		aimer(c, 14.0)
	else:
		c.noter("faute")
		aimer(c, -38.0)


## Les messages que le roi doit remettre à cette personne : [celui qui l'a confié, le message].
func messages_pour(id: String) -> Array:
	var l := []
	for cle in messages:
		if int(messages[cle]) == 1 and String(cle).get_slice(">", 1) == id:
			l.append([String(cle).get_slice(">", 0), message(cle)])
	return l


## Ce qui a été remis de la part de cette personne, et dont elle ignore encore la réponse.
func reponses_pour(id: String) -> Array:
	var l := []
	for cle in messages:
		if int(messages[cle]) == 2 and String(cle).get_slice(">", 0) == id:
			l.append([String(cle).get_slice(">", 1), message(cle)])
	return l


func message(cle: String) -> Dictionary:
	for m in (cerveaux[cle.get_slice(">", 0)] as Cerveau).dit["commissions"]:
		if m["pour"] == cle.get_slice(">", 1):
			return m
	return {}


func en_poche() -> int:
	return messages.values().count(1)


# --- Qui l'on croise ---------------------------------------------------------------------------------

## Ce qu'une personne a sur le cœur : plus c'est haut, plus elle a de raisons de croiser le roi.
func a_dire(c: Cerveau) -> float:
	var n := 0.0
	if not messages_pour(c.id).is_empty() or not reponses_pour(c.id).is_empty():
		n += 5.0
	for note in ["tort", "contradiction", "trahi"]:
		if c.notes.has(note) and c.inedit(c.dit.get(note)):
			n += 2.0
	for nouvelle in c.sait:
		if not c.commentaire(nouvelle).is_empty():
			n += 0.8
	if c.rencontres == 0:
		n += 0.6
	return minf(n, 6.0)


## À combien de mètres de ce point commence le quartier de cette personne : zéro ou moins, elle est chez elle. Infini
## pour qui n'est pas dehors : il a sa boutique ou son guichet, ou ce n'est pas son heure.
func loin_de(c: Cerveau, ou: Vector3, nuit: bool) -> float:
	var loin := INF
	if c.fiche["heures"] != ("jour" if nuit else "nuit"):
		for l in c.fiche["lieux"]:
			loin = minf(loin, Vector2(l[0] - ou.x, l[1] - ou.z).length() - float(l[2]))
	return loin


## Les habitants à faire marcher dans la rue autour de ce point, du plus attendu au moins attendu. `deja` : ceux qui y
## sont, et que l'on garde de préférence. `voulus` : celui que le roi cherche, ceux qui ont à se parler ; pour eux,
## l'heure ne compte pas.
func qui_croiser(ou: Vector3, nuit: bool, portee: float, combien: int, deja: Array, voulus := []) -> Array:
	var notes := []
	for c: Cerveau in cerveaux.values():
		if c.fiche.has("poste"):
			continue             # celui-là a sa place : on sait où le trouver (habitants.gd)
		var voulu: bool = c.id in voulus
		var loin := loin_de(c, ou, c.fiche["heures"] == "nuit" if voulu else nuit)
		if loin > portee:
			continue
		var note := a_dire(c) + randf() * 1.5 - maxf(loin, 0.0) / portee
		if voulu:
			note += 100.0
		if c.id in deja:
			note += 1.6
		elif Cerveau.heure() - c.vue < 300.0:
			note -= 2.0          # on vient de se quitter
		notes.append([note, c.id])
	notes.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	return notes.slice(0, combien).map(func(n: Array) -> String: return n[1])


# --- Sauvegarde ----------------------------------------------------------------------------------------

func etat() -> Dictionary:
	var tetes := {}
	for id in cerveaux:
		if not (cerveaux[id] as Cerveau).vierge():
			tetes[id] = (cerveaux[id] as Cerveau).etat()
	return {"tetes": tetes, "nouvelles": nouvelles, "messages": messages, "secrets": secrets, "trahis": trahis, "connus": connus.keys(), "renoues": renoues}


func charger(e: Dictionary) -> void:
	nouvelles = e.get("nouvelles", {})
	messages = {}
	for cle in e.get("messages", {}):
		messages[cle] = int(e["messages"][cle])
	secrets = e.get("secrets", {})
	trahis = e.get("trahis", {})
	connus = {}
	for id in e.get("connus", []):
		connus[id] = true
	sujets.clear()
	renoues = e.get("renoues", {})
	for cle in renoues:
		_relier(String(cle).get_slice(">", 0), String(cle).get_slice(">", 1), int(renoues[cle]))
	for id in cerveaux:
		(cerveaux[id] as Cerveau).charger((e.get("tetes", {}) as Dictionary).get(id, {}))
