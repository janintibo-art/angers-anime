extends RefCounted
## Une conversation avec quelqu'un qui a de la mémoire. Rien n'est écrit d'avance : elle se fabrique bulle après bulle, avec
## ce que cette personne a sur le cœur (cerveau.gd) et ce que la ville raconte (rumeur.gd).
##   1. Elle aborde son sujet le plus pressant : un tort, un secret trahi, une réponse attendue, une nouvelle, le temps.
##   2. Le roi choisit : demander une histoire, un avis sur quelqu'un, offrir, s'excuser, remettre un message…
##   3. Avant de partir, un ami rend service, ou confie un message.
## Une phrase dite ne l'est plus jamais. Quand il ne reste rien, un geste, et le narrateur le raconte.
##
## La boîte de dialogue (dialogue.gd) demande chaque bulle à noeud(), avec le nom de la réponse choisie.

const Cerveau := preload("res://scripts/cerveau.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Sons := preload("res://scripts/sons.gd")

## Deux conversations plus proches que cela n'en font qu'une : pas de second bonjour, pas de nouvelle histoire.
const ENCORE := 100.0
const TOURS := 2
## Un sujet au-dessus de cette note passe avant les politesses.
const PRESSANT := 70.0
## Un ami ne rend pas service deux fois de suite.
const DELAI_SERVICE := 600.0
## Deux cadeaux coup sur coup, ce serait de l'argenterie.
const ENTRE_CADEAUX := 240.0
const OFFRIR := "Offrir : "
## Un secret gardé aussi longtemps vaut un merci.
const DISCRET := 600.0

var c: Cerveau
var rumeur: Rumeur
var histoire: Node3D
var survie: CanvasLayer
## Les choix qui ne dépendent pas de la mémoire : [{"sujet", "vers"}] (reprendre la quête, monter dans le taxi).
var extras: Array = []
## À lire en bas de l'écran une fois la conversation finie.
var bilan: PackedStringArray = []
## La maison où elle vient d'inviter le roi (logis.gd), ou rien.
var invitation := ""

var _file: Array[Dictionary] = []      # les bulles qui attendent
var _suite := Callable()               # ce qui vient quand il n'y en a plus
var _options := {}                     # nom d'une réponse -> ce qu'elle déclenche
var _rang := 0
var _tours := 0
var _recent := false
var _fini := false
var _faites := {}                      # sortes de choix déjà prises dans cette conversation


func _init(p_cerveau: Cerveau, p_rumeur: Rumeur, p_histoire: Node3D) -> void:
	c = p_cerveau
	rumeur = p_rumeur
	histoire = p_histoire
	survie = histoire.survie


# --- La mécanique -------------------------------------------------------------------------------------

## Prépare l'ouverture. Faux s'il n'y a vraiment rien de neuf à se dire.
func commencer() -> bool:
	_recent = Cerveau.heure() - c.vue < ENCORE
	if not _recent:
		c.rencontres += 1
		if c.rencontres > 1:
			rumeur.aimer(c, 1.5)
	c.vue = Cerveau.heure()
	if c.inedit(c.dit.get("premiere")):
		_dire(c.dit["premiere"])
		_suite = _poser.bind("question")
		return true
	rumeur.connaitre(c.id)       # ceux de l'histoire se sont déjà présentés
	var sujet := _meilleur_sujet()
	if not _recent and c.depuis("scene") > ENCORE and (sujet.is_empty() or float(sujet[0]) < PRESSANT):
		_saluer()
	_suite = _proposer
	if not sujet.is_empty():
		rumeur.sujets.append(String(sujet[1]))
		if rumeur.sujets.size() > 6:
			rumeur.sujets.pop_front()
		(sujet[2] as Callable).call()
	return not _file.is_empty() or not _suite.is_valid() or not _les_choix().is_empty()


## La bulle suivante, ou celle qu'entraîne une réponse ; un dictionnaire vide ferme la conversation.
func noeud(id: String) -> Dictionary:
	if _options.has(id):
		var quoi: Callable = _options[id]
		_options.clear()
		quoi.call()
	while _file.is_empty() and _suite.is_valid():
		var s := _suite
		_suite = Callable()
		var n: Variant = s.call()
		if n is Dictionary and not (n as Dictionary).is_empty():
			return n
	if _file.is_empty():
		c.vue = Cerveau.heure()
		return {}
	var bulle: Dictionary = _file.pop_front()
	bulle["suite"] = _nouveau_nom()
	return bulle


func _nouveau_nom() -> String:
	_rang += 1
	return "causerie_%d" % _rang


## Des phrases à elle, qu'elle ne redira plus.
func _dire(bulles: Array, humeur := "", geste := "", souvenir := false) -> void:
	for t in bulles:
		c.retenir(t)
		var b := {"qui": c.nom(), "texte": t, "bande": c.id}
		if not rumeur.connus.has(c.id):
			b["affiche"] = Repliques.majuscule(c.fiche["allure"])
		if humeur != "":
			b["humeur"] = humeur
		if geste != "":
			b["geste"] = geste
		_file.append(b)
	if souvenir and not _file.is_empty():
		_file[-1]["souvenir"] = Repliques.majuscule(Repliques.tirer("souvenir", rumeur.textes["souvenir"]).format({"court": Repliques.majuscule(c.fiche["court"]), "court_bas": c.fiche["court"]}))


## Le narrateur prend la parole, sans voix.
func _raconter(rubrique: String, humeur := "") -> void:
	var b := {"qui": "", "texte": rumeur.raconter(rubrique, c), "muet": true, "parleur": c.nom()}
	if humeur != "":
		b["humeur"] = humeur
	_file.append(b)


## Ce que le roi peut répondre : [[texte, ce que cela entraîne]…]. Un nom de nœud à la place d'une action y mène tout droit.
func _demander(choix: Array) -> Dictionary:
	var liste := []
	for x in choix:
		var nom := String(x[1]) if x[1] is String else _nouveau_nom()
		if x[1] is Callable:
			_options[nom] = x[1]
		liste.append({"texte": x[0] if String(x[0]).begins_with("«") or String(x[0]).begins_with(OFFRIR) else "« %s »" % x[0], "vers": nom})
	return {"qui": "René", "texte": "…", "choix": liste}


## Une phrase du roi. Aux jeunes gens et aux pigeons, il dit « tu ».
func _roi(cle: String, mots := {}) -> String:
	var tu: Dictionary = rumeur.textes["roi_tu"]
	var liste: Array = tu[cle] if c.id in rumeur.textes["tutoyes"] and tu.has(cle) else rumeur.textes["roi"][cle]
	return Repliques.majuscule(Repliques.tirer("roi/" + cle, liste).format(mots))


# --- 1. Ce qu'elle a sur le cœur --------------------------------------------------------------------------

## [note, sorte, ce qui se dit], ou un tableau vide. Ce dont quelqu'un vient de parler, fût-ce un autre, passe après.
func _meilleur_sujet() -> Array:
	var mieux := []
	for s in _sujets():
		s[0] = float(s[0]) + randf() * 14.0
		if s[1] in rumeur.sujets:
			s[0] -= 22.0
		if mieux.is_empty() or s[0] > mieux[0]:
			mieux = s
	return mieux


func _sujets() -> Array:
	var l := []
	var d := c.dit
	if c.degre() >= Cerveau.COPAIN and survie.guet.recherche() and String(d["service"]["genre"]) == "cache":
		l.append([140, "cache", _rendre_service])
	if c.notes.has("trahi") and c.inedit(d["trahi"]):
		l.append([110, "trahi", _reprocher.bind("trahi")])
	if c.notes.has("tort") and c.inedit(d["tort"]):
		l.append([105, "tort", _reprocher.bind("tort")])
	for r in rumeur.reponses_pour(c.id):
		if c.inedit(r[1]["retour"]):
			l.append([95, "retour", _recevoir_la_reponse.bind(r)])
	if c.notes.has("contradiction") and c.inedit(d["contradiction"]):
		l.append([90, "contradiction", _demander_des_comptes])
	if c.degre() != Cerveau.FACHE and histoire.logis.a_inviter(c.id) != "":
		l.append([88, "invitation", _inviter])
	if _recent or c.degre() == Cerveau.FACHE:
		return l
	if c.notes.has("secret") and not c.notes.has("trahi") and c.depuis("secret") > DISCRET and c.inedit(d.get("confiance")):
		l.append([64, "confiance", _remercier])
	if _peut_rendre_service():
		l.append([58, "service", _rendre_service])
	for q in ["question", "question2"]:
		if c.reponses.has(q) and c.depuis(q) > 240.0 and c.inedit(d["rappel"].get(c.reponses[q])):
			l.append([50, "rappel", _dire.bind(d["rappel"][c.reponses[q]])])
	for n in c.sait:
		if not c.commentaire(n).is_empty():
			l.append([44, "nouvelle " + n, _commenter.bind(n)])
	for a in survie.tenue.values():
		if c.inedit(d["habit"].get(a)):
			l.append([42, "habit", _dire.bind(d["habit"][a], "surprise")])
	if c.recus.values().any(func(h: Variant) -> bool: return Cerveau.heure() - float(h) > 240.0) and c.notes.has("ravi") and c.inedit(d["cadeau"]["rappel"]):
		l.append([40, "cadeau", _dire.bind(d["cadeau"]["rappel"], "gaie")])
	if c.rencontres >= 2 and not c.reponses.has("question2") and c.degre() >= Cerveau.INCONNU:
		l.append([36, "question", _interroger.bind("question2")])
	for ciel in _ciels():
		if c.inedit(d["ciel"].get(ciel)):
			l.append([27, "ciel", _dire.bind(d["ciel"][ciel])])
	return l


## Ce qui se remarque dehors en ce moment.
func _ciels() -> Array:
	var p: Node3D = histoire.principal
	if p.pluie:
		return ["pluie"]
	return [["soleil", "matin"], ["soir"], ["nuit"]][clampi(p.ambiance, 0, 2)]


func _saluer() -> void:
	var cle := "froid" if c.degre() <= Cerveau.MEFIANT else ("ami" if c.degre() >= Cerveau.COPAIN else "bonjour")
	var t := c.variante(cle)
	if t == "" and cle == "ami":
		t = c.variante("bonjour")
	if t != "":
		_dire([t], {"froid": "severe", "ami": "joie"}.get(cle, ""), "saluer" if cle == "ami" else "")


func _reprocher(quoi: String) -> void:
	var ravi: bool = quoi == "trahi" and c.id in rumeur.textes["ravis_d_etre_trahis"]
	_dire(c.dit[quoi], "joie" if ravi else "colere", "" if ravi else "bras_croises")


## Une réponse n'est pas la même que celle qu'il a donnée à un ami.
func _demander_des_comptes() -> void:
	_dire(c.dit["contradiction"], "severe")
	rumeur.aimer(c, -3.0)


func _recevoir_la_reponse(r: Array) -> void:
	_dire(r[1]["retour"], "joie", "content", true)
	rumeur.messages["%s>%s" % [c.id, r[0]]] = 3
	rumeur.aimer(c, 11.0)


func _remercier() -> void:
	_dire(c.dit["confiance"], "gaie")
	rumeur.aimer(c, 9.0)


## Elle a entendu parler du roi, et elle en pense quelque chose.
func _commenter(nouvelle: String) -> void:
	_dire(c.commentaire(nouvelle))
	c.sait[nouvelle][3] = true
	_suite = _repondre_de.bind(nouvelle)


func _repondre_de(nouvelle: String) -> Dictionary:
	var choix := []
	var de := String(c.sait[nouvelle][0])
	if c.inedit(c.dit["source"].get(de)):
		choix.append([_roi("source"), _denoncer.bind(de)])
	if rumeur.textes["nouvelles"][nouvelle]["gene"]:
		if c.inedit(c.dit["nie"]):
			choix.append([_roi("nier"), _nier])
		if c.inedit(c.dit["avoue"]):
			choix.append([_roi("avouer"), _avouer])
	if choix.is_empty():
		return _proposer()
	choix.append([_roi("passer"), _continuer])
	return _demander(choix)


func _continuer() -> void:
	_suite = _proposer


func _denoncer(de: String) -> void:
	_dire(c.dit["source"][de])
	rumeur.connaitre(de)
	_suite = _proposer


func _nier() -> void:
	_dire(c.dit["nie"])
	rumeur.aimer(c, -2.0 if c.caractere("mefiance") >= 6.0 else 1.0)
	_suite = _proposer


func _avouer() -> void:
	_dire(c.dit["avoue"])
	rumeur.aimer(c, 3.0 if c.caractere("coeur") >= 5.0 else 1.0)
	_suite = _proposer


# --- Les questions qu'elle pose -----------------------------------------------------------------------------

func _interroger(cle: String) -> void:
	_suite = _poser.bind(cle)


func _poser(cle: String) -> Dictionary:
	if not c.dit.has(cle):
		return _proposer()
	var q: Dictionary = c.dit[cle]
	if c.inedit(q["q"]):
		_dire(q["q"], "curieux")
		_suite = _poser.bind(cle)
		return {}
	return _demander((q["r"] as Array).map(func(r: Dictionary) -> Array: return [r["roi"], _repondre.bind(cle, r)]))


## Ce que le roi a répondu ne s'oublie pas : elle y reviendra, et d'autres aussi.
func _repondre(cle: String, r: Dictionary) -> void:
	c.reponses[cle] = r["cle"]
	c.noter(cle)
	rumeur.aimer(c, float(r["lien"]) * 2.5)
	_dire(r["dit"], "", "", true)
	if c.inedit(c.dit.get("presente")):
		rumeur.connaitre(c.id)
		_dire(c.dit["presente"], "gaie", "reverence")
	_tours += 1
	_suite = _proposer


# --- 2. Ce que le roi peut dire ---------------------------------------------------------------------------------

func _proposer() -> Dictionary:
	var l := _les_choix()
	if _tours >= TOURS:
		l = l.filter(func(o: Array) -> bool: return float(o[0]) >= 900.0)
	if l.is_empty():
		return _finir()
	# D'abord ce qui compte ; le reste au hasard, chacun selon son poids.
	for o in l:
		o[0] = float(o[0]) if float(o[0]) >= 100.0 else pow(randf(), 1.0 / float(o[0]))
	l.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var choix := []
	for o in l.slice(0, 3):
		var texte: Variant = o[2]
		choix.append([(texte as Callable).call() if texte is Callable else texte, o[3]])
	choix.append([_roi("conge"), _prendre_conge])
	return _demander(choix)


func _prendre_conge() -> void:
	_suite = _finir


## [poids, sorte, texte ou ce qui l'écrit, ce que cela entraîne]. Un poids de cent et plus passe avant le hasard.
func _les_choix() -> Array:
	var l := []
	var d := c.dit
	for x in extras:
		l.append([950, "extra", _roi.bind(x["sujet"]), x["vers"]])
	for m in rumeur.messages_pour(c.id):
		if c.inedit(m[1]["reaction"]):
			l.append([900, "message", m[1]["roi"], _remettre.bind(m)])
	if c.notes.has("faute") and not _faites.has("excuse"):
		l.append([800, "excuse", _roi.bind("excuse"), _s_excuser])
	var cadeaux := _a_offrir()
	if not cadeaux.is_empty() and c.depuis("offert") > ENTRE_CADEAUX:
		l.append([400.0 if c.notes.has("faute") else 3.0, "cadeau", _roi.bind("offrir"), _ouvrir_le_sac.bind(0)])
	if c.degre() == Cerveau.FACHE or _recent:
		return l
	if not _faites.has("histoire"):
		var n := 0
		for e in d["episodes"]:
			if c.inedit(e["dit"]):
				if c.lien >= [-5.0, 8.0, 18.0][mini(n, 2)]:
					l.append([6.0, "histoire", e["roi"], _raconter_une_histoire.bind(e)])
				break
			n += 1
		if n >= (d["episodes"] as Array).size() and c.degre() >= Cerveau.AMI and c.inedit(d["secret"]["dit"]):
			l.append([120, "histoire", d["secret"]["roi"], _confier_un_secret])
	if c.depuis("refus") > ENTRE_CADEAUX and c.notes.has("refus") and rumeur.en_poche() < 3:
		for m in d["commissions"]:
			if c.deja_dit(m["demande"][0]) and not rumeur.messages.has("%s>%s" % [c.id, m["pour"]]):
				l.append([5.0, "message", _roi.bind("se_raviser"), _se_raviser.bind(m)])
				break
	if not _faites.has("avis"):
		var amis := (d["avis"] as Dictionary).keys().filter(func(k: String) -> bool: return c.inedit(d["avis"][k]))
		if not amis.is_empty():
			var k: String = amis.pick_random()
			l.append([3.4, "avis", func() -> String: return _roi("avis", {"nom": (rumeur.cerveaux[k] as Cerveau).nom()}), _donner_son_avis.bind(k)])
	for cle in ["flatter", "taquiner"]:
		if c.inedit(d[cle]["dit"]) and not _faites.has(cle):
			l.append([1.7, cle, d[cle]["roi"], _plaisanter.bind(cle)])
	if c.inedit(d.get("secret_recu")) and not _faites.has("secret"):
		for k in rumeur.secrets:
			if k != c.id and not rumeur.trahis.has(k):
				l.append([1.4, "secret", _souffler.bind(k), _repeter_un_secret.bind(k)])
				break
	return l


## Elle aime assez le roi pour lui ouvrir sa porte.
func _inviter() -> void:
	invitation = histoire.logis.a_inviter(c.id)
	var t: Dictionary = (histoire.logis.textes()[invitation] as Dictionary)["invitation"]
	for d in t["dit"]:
		_dire([d["t"]], String(d.get("h", "gaie")), String(d.get("g", "")))
	_suite = _accepter


func _accepter() -> Dictionary:
	var t: Dictionary = (histoire.logis.textes()[invitation] as Dictionary)["invitation"]
	return _demander((t["roi"] as Array).map(func(r: Dictionary) -> Array: return [r["t"], _venir.bind(r["rep"])]))


## On accepte toujours, à sa façon : le carton, lui, n'expire pas.
func _venir(r: Dictionary) -> void:
	_dire([r["t"]], String(r.get("h", "gaie")), String(r.get("g", "")), true)
	histoire.logis.inviter(invitation)
	rumeur.aimer(c, 4.0)
	bilan.append(String(rumeur.textes["annonces"]["invitation"]).format({"nom": c.nom()}))
	_fait("invitation")


func _fait(sorte: String) -> void:
	_faites[sorte] = true
	_tours += 1
	_suite = _proposer


func _raconter_une_histoire(e: Dictionary) -> void:
	_dire(e["dit"])
	rumeur.aimer(c, 4.0)
	_fait("histoire")


func _confier_un_secret() -> void:
	_dire(c.dit["secret"]["dit"], "inquiet", "", true)
	c.noter("secret")
	rumeur.secrets[c.id] = snappedf(Cerveau.heure(), 0.1)
	rumeur.aimer(c, 8.0)
	_fait("histoire")


func _donner_son_avis(k: String) -> void:
	_dire(c.dit["avis"][k])
	rumeur.connaitre(k)
	rumeur.aimer(c, 1.0)
	_fait("avis")


func _plaisanter(cle: String) -> void:
	_dire(c.dit[cle]["dit"])
	var humour := c.caractere("humour")
	if cle == "taquiner":
		rumeur.aimer(c, 5.0 if humour >= 6.0 else (-4.0 if humour <= 3.0 else 1.5))
	else:
		rumeur.aimer(c, 0.0 if c.caractere("mefiance") >= 7.0 else 4.0)
	_fait(cle)


func _souffler(k: String) -> String:
	var autre: Cerveau = rumeur.cerveaux[k]
	var secret: String = autre.dit["secret"]["court"]
	return _roi("secret", {"court": autre.fiche["court"], "secret": secret, "secret?": secret.trim_suffix(".") + " ?"})


func _repeter_un_secret(k: String) -> void:
	_dire(c.dit["secret_recu"], "surprise")
	rumeur.trahir(k)
	_fait("secret")


func _remettre(m: Array) -> void:
	_dire(m[1]["reaction"], "surprise", "", true)
	rumeur.messages["%s>%s" % [m[0], c.id]] = 2
	rumeur.aimer(c, 5.0)
	Rumeur.fait("facteur")
	if [m[0], c.id] in [["ginette", "paulette"], ["paulette", "ginette"]] and int(rumeur.messages.get("ginette>paulette", 0)) >= 2 and int(rumeur.messages.get("paulette>ginette", 0)) >= 2:
		Rumeur.fait("jumelles")
	_fait("message")


## Un rancunier ne pardonne pas à la première excuse : il lui faut du temps, ou un présent.
func _s_excuser() -> void:
	var rancune := c.caractere("rancune")
	if rancune <= 4.0 or c.notes.has("adouci") or (rancune <= 6.0 and c.depuis("faute") > 180.0):
		_pardonner()
	else:
		_raconter("pas_de_pardon", "severe")
		rumeur.aimer(c, 1.0)
	_fait("excuse")


func _pardonner() -> void:
	if c.inedit(c.dit["pardon"]):
		_dire(c.dit["pardon"], "gaie")
	else:
		_raconter("pardon", "gaie")
	c.notes.erase("faute")
	c.notes.erase("adouci")
	rumeur.aimer(c, maxf(-4.0 - c.lien, 0.0) + 8.0)


# --- Offrir ------------------------------------------------------------------------------------------------------

## Ce qui, dans le sac, peut s'offrir à cette personne : d'abord ce qu'elle n'a pas encore reçu du roi.
func _a_offrir() -> Array:
	var l := (survie.sac as Dictionary).keys().filter(func(a: String) -> bool:
		return int(survie.sac[a]) > 0 and not ((a == "guignolet" or survie.article(a).has("alcool")) and c.id in rumeur.textes["mineurs"]) and not survie.article(a).has("ami") and not survie.article(a).has("garde"))
	l.sort_custom(func(a: String, b: String) -> bool: return not c.recus.has(a) and c.recus.has(b))
	return l


func _ouvrir_le_sac(page: int) -> void:
	_suite = _montrer_le_sac.bind(page)


func _montrer_le_sac(page: int) -> Dictionary:
	var l := _a_offrir()
	var par_page := 3 if l.size() <= 3 else 2
	var choix := []
	for k in mini(par_page, l.size()):
		var a: String = l[(page * par_page + k) % l.size()]
		var nom := String(survie.article(a)["nom"])
		choix.append([OFFRIR + nom.left(1).to_lower() + nom.substr(1), _donner.bind(a)])
	if l.size() > par_page:
		choix.append([_roi("autre_cadeau"), _ouvrir_le_sac.bind(page + 1)])
	choix.append([_roi("pas_de_cadeau"), _continuer])
	return _demander(choix)


func _donner(a: String) -> void:
	if not survie.retirer(a):
		_suite = _proposer
		return
	var gout := "aime" if a in c.fiche["aime"] else ("deteste" if a in c.fiche["deteste"] else "bof")
	if a != "de_bleu" and survie.effet_poche("cadeau", 0.0) > 0.0:       # le dé de Dédé, dans la poche du roi
		gout = {"deteste": "bof", "bof": "aime", "aime": "aime"}[gout]
	var humeur: String = {"aime": "joie", "bof": "gaie", "deteste": "severe"}[gout]
	if c.inedit(c.dit["cadeau"][gout]):
		_dire(c.dit["cadeau"][gout], humeur, "content" if gout == "aime" else "", true)
	else:
		_raconter("cadeaux/" + gout, humeur)
	var deja: bool = c.recus.has(a)
	c.recus[a] = snappedf(Cerveau.heure(), 0.1)
	c.noter("offert")
	if gout == "aime":
		c.noter("ravi")
	if gout != "deteste" and c.notes.has("faute"):
		c.notes["adouci"] = 1.0
	rumeur.aimer(c, {"aime": 4.0 if deja else 13.0, "bof": 1.0 if deja else 4.0, "deteste": -6.0}[gout])
	Rumeur.fait("cadeau")
	_fait("cadeau")


# --- 3. Avant de se quitter ------------------------------------------------------------------------------------------

func _finir() -> Dictionary:
	if _fini:
		return {}
	if invitation == "" and c.degre() != Cerveau.FACHE and histoire.logis.a_inviter(c.id) != "":
		_inviter()          # c'est cette conversation-là qui l'a décidée
		return {}
	_fini = true
	_suite = _au_revoir
	if not _recent and c.degre() >= Cerveau.CONNAISSANCE and rumeur.en_poche() < 3:
		for m in c.dit["commissions"]:
			if c.inedit(m["demande"]) and not rumeur.messages.has("%s>%s" % [c.id, m["pour"]]):
				_dire(m["demande"])
				_suite = _porter_ou_non.bind(m)
				break
	return {}


func _au_revoir() -> void:
	var t := c.variante("adieu")
	if t != "" and not _recent and randf() < 0.7:
		_dire([t])


func _porter_ou_non(m: Dictionary) -> Dictionary:
	return _demander([[_roi("porter"), _porter.bind(m)], [_roi("pas_porter"), _refuser]])


func _se_raviser(m: Dictionary) -> void:
	_porter(m)
	_raconter("confie", "gaie")
	_fait("message")


func _porter(m: Dictionary) -> void:
	c.notes.erase("refus")
	rumeur.messages["%s>%s" % [c.id, m["pour"]]] = 1
	rumeur.connaitre(m["pour"])
	rumeur.aimer(c, 2.0)
	bilan.append(String(rumeur.textes["annonces"]["message"]).format({"nom": (rumeur.cerveaux[m["pour"]] as Cerveau).nom()}))
	_suite = _au_revoir


## Il ne redemandera pas : ce sera au roi de se raviser (voir _les_choix).
func _refuser() -> void:
	rumeur.aimer(c, -1.0)
	c.noter("refus")
	_suite = _au_revoir


## Un ami aide quand il voit que cela sert.
func _peut_rendre_service() -> bool:
	return c.degre() >= Cerveau.COPAIN and c.depuis("service") > DELAI_SERVICE and _besoin(c.dit["service"])


func _besoin(s: Dictionary) -> bool:
	match String(s["genre"]):
		"cache":
			return survie.guet.recherche()
		"temoin":
			return survie.larcin.delits > 0
		"soin":
			return survie.bagarre.dignite < 70.0 or survie.energie < 40.0
		"manger":
			return survie.faim < 60.0
		"boire":
			return survie.energie < 65.0
		"argent":
			return survie.argent < 600
		"ticket":
			return int(survie.sac.get("ticket", 0)) == 0
		"habit":
			return not survie.sac.has(s["quoi"]) and not s["quoi"] in survie.tenue.values()
	return false


func _rendre_service() -> void:
	var s: Dictionary = c.dit["service"]
	if c.inedit(s["dit"]):
		_dire(s["dit"], "gaie", "tendre")
	elif c.inedit(c.dit.get("service2")):
		_dire(c.dit["service2"], "gaie", "tendre")
	else:
		_raconter("service", "gaie")
	c.noter("service")
	var quoi := String(s["quoi"])
	var mots := {}
	var genre := String(s["genre"])
	match genre:
		"cache":
			survie.guet.oublier(false)
		"temoin":
			survie.larcin.delits = maxi(survie.larcin.delits - 1, 0)
		"soin":
			survie.bagarre.dignite = 100.0
			survie.energie = minf(survie.energie + 40.0, 100.0)
		"argent":
			var don: int = [200, 300, 400, 500].pick_random()
			survie.argent += don
			mots["somme"] = survie.euros(don)
			Sons.jouer("pieces", -6.0)
		"manger", "boire", "habit", "ticket":
			var article := quoi if quoi != "" else ("ticket" if genre == "ticket" else "pain")
			if survie.ajouter(article):
				mots["article"] = String(survie.article(article)["nom"]).to_lower()
			elif genre == "manger":
				survie.faim = minf(survie.faim + 30.0, 100.0)
				genre = "repas"
			else:
				survie.energie = minf(survie.energie + 20.0, 100.0)
				genre = "verre"
	bilan.append(String(rumeur.textes["services"][genre]).format(mots))


# --- Quand tout est dit ----------------------------------------------------------------------------------------------

## Un geste, raconté par le narrateur : il y en a des centaines, et le même ne revient pas de la partie.
static func silence(p_rumeur: Rumeur, qui: String, immobile := false) -> String:
	var s: Dictionary = p_rumeur.textes["silences"]
	var nom := Repliques.majuscule(qui)
	for essai in 40:
		# Les derniers gestes demandent des jambes : pas pour une statue, ni sur un banc.
		var a: int = randi() % ((s["gestes"] as Array).size() - (int(s["debout"]) if immobile else 0))
		var b: int = randi() % (s["suites"] as Array).size()
		var marque := Repliques.marque("%d/%d" % [a, b])
		if essai == 39 or not marque in Repliques.servies.get("silences", []):
			Repliques.servies.get_or_add("silences", []).append(marque)
			return String(s["gestes"][a]).format({"nom": nom}) + String(s["suites"][b])
	return ""
