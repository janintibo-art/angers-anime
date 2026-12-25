extends RefCounted
## Tests des habitants à mémoire (v41) : des centaines de conversations, sans une phrase redite.
## Appelé par test_auto.gd avec --gens-seuls ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=textes,phrases,causeries,scenes,rumeur,rancune,messages,sauvegarde,rue,chercher,duo,visite : seulement celles-là.

const Cerveau := preload("res://scripts/cerveau.gd")
const Causerie := preload("res://scripts/causerie.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Perso := preload("res://scripts/personnage.gd")
const Sons := preload("res://scripts/sons.gd")
const Relief := preload("res://scripts/relief.gd")
const Reseau := preload("res://scripts/reseau.gd")

var t: Node             # test_auto.gd
var h: Node3D           # l'histoire
var s: CanvasLayer      # la survie
var r: Rumeur
var vie: Node3D
var joueur: CharacterBody3D
var bandes := {}
## Ce que chacun a déjà dit, et combien de fois.
var dites := {}
var redites := 0
var sans_voix := 0
var bulles := 0


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	r = h.rumeur
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	bandes = JSON.parse_string(FileAccess.get_file_as_string(Sons.INDEX_DES_BANDES))
	seed(1456)
	var parties := {"textes": _textes, "phrases": _phrases, "causeries": _causeries, "scenes": _scenes, "rumeur": _rumeur, "rancune": _rancune, "messages": _messages, "sauvegarde": _sauvegarde, "rue": _rue, "chercher": _chercher, "duo": _duo, "visite": _visite}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			_table_rase()
			await (parties[nom] as Callable).call()
			print("gens : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

func _table_rase() -> void:
	r.charger({})
	Repliques.charger({})
	h.entendus = {}
	dites = {}
	s.sac = {}
	s.argent = 5000
	s.faim = 80.0
	s.energie = 80.0
	Chronique.compte["duree"] = 1000.0


func _images(n: int) -> void:
	for f in n:
		await t.get_tree().process_frame


func _passer(secondes: float) -> void:
	Chronique.compte["duree"] = Cerveau.heure() + secondes


## Note une bulle, et vérifie qu'elle a sa voix et qu'on ne l'avait jamais entendue.
func _noter(n: Dictionary, ou: String) -> void:
	bulles += 1
	var texte := String(n.get("texte", ""))
	t._verifier(texte != "" and not texte.contains("{") and not texte.contains("<null>"), "%s : bulle mal écrite « %s »" % [ou, texte])
	if n.has("bande") and texte != "…":
		var m := Repliques.marque(texte)
		if not (bandes.get(n["bande"], {}) as Dictionary).has(m):
			sans_voix += 1
			print("sans voix : %s, %s" % [n["bande"], texte])
		if dites.has(texte):
			redites += 1
			print("redite : %s, %s" % [n["bande"], texte])
		dites[texte] = true
	if n.has("choix"):
		var textes := (n["choix"] as Array).map(func(c: Dictionary) -> String: return c["texte"])
		t._verifier(textes.size() <= 4, "%s : %d réponses" % [ou, textes.size()])
		for x in textes:
			t._verifier(x.length() > 3 and x.length() <= 150 and not x.contains("{"), "%s : réponse mal écrite « %s »" % [ou, x])
			t._verifier(textes.count(x) == 1, "%s : deux fois la réponse « %s »" % [ou, x])


## Une conversation entière, réponses choisies par `choisir` (au hasard sinon). Rend les bulles.
func _discuter(c: Cerveau, choisir := Callable()) -> Array:
	var k := Causerie.new(c, r, h)
	var lues := []
	if not k.commencer():
		return lues
	var n: Dictionary = k.noeud("debut")
	while not n.is_empty() and lues.size() < 60:
		_noter(n, c.id)
		lues.append(n)
		if n.has("choix"):
			var i := int(choisir.call(n["choix"])) if choisir.is_valid() else randi() % (n["choix"] as Array).size()
			lues.append({"choisi": n["choix"][i]["texte"]})
			n = k.noeud(n["choix"][i]["vers"])
		else:
			n = k.noeud(n["suite"])
	t._verifier(lues.size() < 60, "%s : la conversation ne finit pas" % c.id)
	return lues


## Choisit la première réponse qui contient ces mots, sinon la dernière (prendre congé).
func _dire(mots: Array) -> Callable:
	return func(choix: Array) -> int:
		for x in mots:
			for i in choix.size():
				if String(choix[i]["texte"]).contains(x):
					return i
		return choix.size() - 1


# --- Tout ce qui se dit d'autre : passants, guet, marchands, cochers -----------------------------------

## Chaque ligne « Nom : « réplique » » d'une phrase a-t-elle sa voix ?
func _voix_de(phrase: String) -> bool:
	for ligne in phrase.split("\n"):
		var m := RegEx.create_from_string("^([^«»:]+) : « (.+) »").search(ligne)
		if m and not ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte(m.get_string(1), m.get_string(2))):
			return false
	return true


## Les listes de phrases, où qu'elles soient rangées.
func _reserves(o: Variant, ou: String, res: Dictionary) -> void:
	if o is Dictionary:
		for cle in o:
			_reserves(o[cle], ou + "/" + String(cle), res)
	elif o is Array:
		if not (o as Array).is_empty() and (o as Array).all(func(x: Variant) -> bool: return x is String and x.contains(" : « ")):
			res[ou] = o
		else:
			for x in o:
				_reserves(x, ou, res)


func _phrases() -> void:
	var transports: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://donnees/transports.json"))
	var res := {}
	for k in {"curiosites": h.donnees["curiosites"], "escalade": h.donnees["escalade"], "survie": s.donnees, "transports": transports}.keys():
		_reserves({"curiosites": h.donnees["curiosites"], "escalade": h.donnees["escalade"], "survie": s.donnees, "transports": transports}[k], k, res)
	var combien := 0
	for ou in res:
		var l: Array = res[ou]
		combien += l.size()
		for p in l:
			t._verifier(_voix_de(p), "%s : sans voix, « %s »" % [ou, String(p).left(60)])
		# On fait le tour de la réserve sans jamais entendre deux fois la même chose.
		var vues := {}
		for x in l.size():
			vues[Repliques.tirer("essai/" + ou, l)] = true
		t._verifier(vues.size() == l.size(), "%s : %d phrases différentes sur %d" % [ou, vues.size(), l.size()])
		if l.size() > 2:
			var derniere := Repliques.tirer("essai/" + ou, l)
			t._verifier(derniere != Repliques.tirer("essai/" + ou, l), "%s : deux fois de suite la même" % ou)
	print("gens : %d réserves, %d phrases" % [res.size(), combien])
	# Les scènes qui se rejouent.
	var autres := 0
	for nom in h.donnees["dialogues"]:
		for n in (h.donnees["dialogues"][nom]["noeuds"] as Dictionary).values():
			for x in (n as Dictionary).get("autres", []):
				autres += 1
				t._verifier(ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte(n["qui"], x)), "%s : sans voix, « %s »" % [nom, String(x).left(60)])
	print("gens : %d variantes de scènes" % autres)
	# Saluer les passants : chacun a son mot, jamais deux fois le même, et ce qu'ils savent du roi s'entend.
	Repliques.charger({})
	Rumeur.fait("coup")
	Rumeur.fait("evasion")
	Rumeur.fait("poubelle")
	_passer(60.0)
	var fiche: Dictionary = h.donnees["curiosites"]["passant"]
	var bruits := {}
	for n in fiche["nouvelles"]:
		for x in fiche["nouvelles"][n]:
			bruits[x] = n
	var inconnus: Array = vie.mobiles.filter(func(m: Object) -> bool: return m.sorte == "passant" and m.modele != null and not m.enfant and m.habitant == "")
	t._verifier(inconnus.size() > 5, "%d passants seulement" % inconnus.size())
	var entendues := {}       # réponse -> le rang du salut où on l'a entendue
	var rumeurs := 0
	var doubles := 0
	for k in 120:
		h.principal.ambiance = [0, 1, 2][k % 3]
		_passer(100.0)        # vie.gd refait passer les mêmes corps : au bout d'un moment, ce sont d'autres gens
		if k % 40 == 39:
			Rumeur.fait("coup")
		var m: Object = inconnus[k % inconnus.size()]
		var mot: String = h._salut_de(m, fiche)
		var femme: bool = String(m.fiche) in s.bagarre.PASSANTES
		t._verifier(mot.begins_with("L'inconnu") or mot.begins_with("Passante :" if femme else "Passant :"), "un passant se trompe de voix : %s" % mot.left(50))
		t._verifier(k - int(entendues.get(mot, -999)) > 40, "« %s » revient après %d saluts" % [mot.left(50), k - int(entendues.get(mot, -999))])
		doubles += int(entendues.has(mot))
		entendues[mot] = k
		if bruits.has(mot):
			rumeurs += 1
			t._verifier(r.nouvelles.has(bruits[mot]), "un passant invente : %s" % mot.left(50))
		if k < 4:
			var encore: String = h._salut_de(m, fiche)
			t._verifier(encore != mot and encore in fiche["encore"], "salué deux fois, il répond « %s »" % encore.left(50))
			var geste: String = h._salut_de(m, fiche)
			t._verifier(geste.begins_with("L'inconnu"), "salué trois fois, il répond « %s »" % geste.left(50))
	h.principal.ambiance = 0
	print("gens : 120 saluts, %d réponses différentes, dont %d sur ce que le roi a fait" % [entendues.size(), rumeurs])
	t._verifier(doubles <= 10, "%d réponses de passants redites" % doubles)
	t._verifier(rumeurs >= 4, "les passants ne savent rien du roi")


# --- Les données ------------------------------------------------------------------------------

func _textes() -> void:
	var fiches := Cerveau.fiches()
	t._verifier(fiches.size() == 165, "%d habitants" % fiches.size())
	for id in fiches:
		var f: Dictionary = fiches[id]
		t._verifier((f["lieux"] as Array).is_empty() == h.donnees["pnj"].has(id), "%s : dans la rue ou dans l'histoire ?" % id)
		if not (f["lieux"] as Array).is_empty():
			t._verifier(Perso.existe("gens_" + id), "%s n'a pas de modèle" % id)
		for autre in f["liens"]:
			t._verifier(fiches.has(autre) and (fiches[autre]["liens"] as Dictionary).has(id), "%s et %s ne se connaissent que dans un sens" % [id, autre])
		for a in f["aime"] + f["deteste"]:
			t._verifier(not s.article(a).is_empty(), "%s : l'article « %s » n'existe pas" % [id, a])
		var service: Dictionary = f["dit"]["service"]
		if String(service["quoi"]) != "":
			t._verifier(not s.article(service["quoi"]).is_empty(), "%s offre « %s », qui n'existe pas" % [id, service["quoi"]])
	for n in r.textes["nouvelles"]:
		t._verifier(fiches.values().any(func(f: Dictionary) -> bool: return f["dit"]["faits"].has(n)), "personne ne parle de « %s »" % n)
	for id in bandes:
		t._verifier(ResourceLoader.exists("res://sons/gens/%s.ogg" % id), "la bande de %s manque" % id)
		# Ce qu'un ancien a appris à dire depuis est sur une bande de plus, dont l'index porte le numéro.
		var en_plus := {}
		for e in (bandes[id] as Dictionary).values():
			if (e as Array).size() > 2:
				en_plus[int(e[2])] = true
		for k in en_plus:
			t._verifier(ResourceLoader.exists("res://sons/gens/%s_%d.ogg" % [id, k]), "la bande %d de %s manque" % [k, id])


# --- Des conversations par centaines ------------------------------------------------------------

func _causeries() -> void:
	var fois := 0
	var muettes := 0
	var tours := 14
	for id in r.cerveaux:
		var c: Cerveau = r.cerveaux[id]
		for k in tours:
			# Le roi vit sa vie entre deux conversations : la ville a de quoi parler.
			if randf() < 0.35:
				Rumeur.fait((r.textes["nouvelles"] as Dictionary).keys().pick_random())
			for a in ["croissant_beurre", "bouquet", "manga", "canette", "parapluie"]:
				s.sac[a] = 1
			t.principal.ambiance = randi() % 3
			r.laisser_passer(60.0)
			_passer(randf_range(300.0, 900.0))
			var lues := _discuter(c)
			fois += 1
			if lues.is_empty():
				muettes += 1
	t.principal.ambiance = 0
	print("gens : %d conversations, %d bulles, %d muettes, %d amis, %d fâchés" % [fois, bulles, muettes, r.cerveaux.values().filter(func(c: Cerveau) -> bool: return c.degre() >= Cerveau.AMI).size(),
		r.cerveaux.values().filter(func(c: Cerveau) -> bool: return c.degre() == Cerveau.FACHE).size()])
	t._verifier(redites == 0, "%d phrases redites" % redites)
	t._verifier(sans_voix == 0, "%d phrases sans voix" % sans_voix)
	# Quand tout est dit, un geste, et jamais deux fois le même.
	var silences := {}
	for k in 200:
		silences[Causerie.silence(r, "Ginette Doublure")] = true
	t._verifier(silences.size() == 200, "%d silences différents sur 200" % silences.size())


# --- Les personnages de l'histoire ------------------------------------------------------------------

## La conversation affichée, réponse après réponse, jusqu'à ce qu'elle se referme. Rend ce qui a été dit.
func _suivre_le_dialogue(choisir := Callable()) -> PackedStringArray:
	var lu := PackedStringArray()
	for k in 80:
		if not h.dialogue.ouvert:
			break
		var n: Dictionary = h.dialogue.noeuds[h.dialogue.courant]
		if h.dialogue._texte.text != "":
			lu.append(h.dialogue._texte.text)
		if h.dialogue.a_des_choix():
			var l: Array = h.dialogue._choix_de(n)
			h.dialogue.choisir(int(choisir.call(l)) if choisir.is_valid() else l.size() - 1)
		else:
			h.dialogue.avancer(true)
		await t.get_tree().process_frame
	t._verifier(not h.dialogue.ouvert, "la conversation reste ouverte")
	return lu


func _scenes() -> void:
	h.quetes = {"Q01": "finie", "Q02": "finie", "Q03": "finie", "Q04": "finie", "Q05": "active"}
	h.drapeaux["contrat_interrompu"] = true
	for piece in ["commerce_0", "commerce_jeux"]:
		h.interieurs.entrer_direct(piece)
		await _images(60)
	h.logis.faites = {"dede": {"marques": [], "vers": [], "quand": 0.0}}      # sa soirée est passée : sinon, dès qu'il a invité le roi, il ferme boutique (test_logis.gd)
	var vues := {}
	for id in ["pixel", "agent", "tampon", "clovis", "snob", "ado", "retraitee", "griotte", "josiane", "chef_gare", "boulangere", "dede"]:
		if not h.pnj.has(id):
			t._verifier(false, "%s n'est pas là" % id)
			continue
		for k in 5:
			_passer(400.0)
			t._verifier(h.parler(id), "%s ne répond pas" % id)
			for texte in await _suivre_le_dialogue():
				t._verifier(not vues.has(texte), "%s redit « %s »" % [id, texte])
				vues[texte] = true
			await t.get_tree().process_frame
			if s.transports.occupe or s.ouvert:
				s.fermer()
				s.transports.fermer_la_carte() if s.transports.has_method("fermer_la_carte") else null
				await t.get_tree().process_frame
		t._verifier((r.cerveaux[id] as Cerveau).rencontres >= 3, "%s ne se souvient pas d'avoir vu le roi" % id)
	print("gens : %d répliques différentes avec les personnages de l'histoire" % vues.size())


# --- La rumeur -------------------------------------------------------------------------------------------

func _qui_sait(nouvelle: String) -> int:
	return r.cerveaux.values().filter(func(c: Cerveau) -> bool: return c.sait.has(nouvelle)).size()


func _rumeur() -> void:
	Rumeur.fait("evasion")
	var debut := _qui_sait("evasion")
	t._verifier(debut >= 1 and debut <= 12, "%d personnes savent aussitôt pour l'évasion" % debut)
	r.laisser_passer(360.0)
	var apres := _qui_sait("evasion")
	r.laisser_passer(360.0)
	r.laisser_passer(360.0)
	r.laisser_passer(360.0)
	var fin := _qui_sait("evasion")
	print("gens : l'évasion est sue de %d, puis %d, puis %d personnes" % [debut, apres, fin])
	t._verifier(apres > debut and fin > apres and fin >= 20, "la rumeur ne court pas (%d, %d, %d)" % [debut, apres, fin])
	# Celui qui l'a appris par un ami sait dire par qui.
	var par_un_ami := r.cerveaux.values().filter(func(c: Cerveau) -> bool: return c.sait.has("evasion") and r.cerveaux.has(c.sait["evasion"][0]))
	t._verifier(not par_un_ami.is_empty(), "personne ne tient la nouvelle d'un ami")
	for c in par_un_ami:
		t._verifier((c.fiche["liens"] as Dictionary).has(c.sait["evasion"][0]), "%s l'a appris de quelqu'un qu'il ne connaît pas" % c.id)
	# Une bouche de trop, et l'histoire enfle.
	var c: Cerveau = r.cerveaux["mireille"]
	c.sait = {}
	c.apprendre("sommet" if not (c.dit["exagere"] as Dictionary).has("evasion") else "evasion", "ginette", 5)
	t._verifier(not c.commentaire(c.sait.keys()[0]).is_empty() or (c.dit["faits"] as Dictionary).get(c.sait.keys()[0]) == null, "Mireille n'a rien à dire de ce qu'elle sait")


# --- Un tort, une excuse, un présent -------------------------------------------------------------------------

func _rancune() -> void:
	for id in ["ginette", "karim", "edith"]:
		var c: Cerveau = r.cerveaux[id]
		_discuter(c, _dire([]))
		var avant := c.lien
		Rumeur.fait("coup", id)
		t._verifier(c.lien < avant - 15.0, "%s ne lui en veut pas" % id)
		_passer(200.0)
		var lues := _discuter(c, _dire([]))
		t._verifier(not lues.is_empty() and lues[0].get("texte") == c.dit["tort"][0], "%s ne parle pas du coup reçu" % id)
		# Les excuses, puis un présent s'il le faut.
		for k in 6:
			if not c.notes.has("faute"):
				break
			_passer(400.0)
			s.sac = {(c.fiche["aime"] as Array)[0]: 1}
			var excuses: Array = r.textes["roi"]["excuse"]
			_discuter(c, _dire(excuses if k % 2 == 0 else ["Offrir", (r.textes["roi"]["offrir"] as Array)[0].left(12)] + r.textes["roi"]["offrir"]))
		t._verifier(not c.notes.has("faute"), "%s ne pardonne jamais" % id)


# --- Porter un message, et la réponse ----------------------------------------------------------------------------

func _messages() -> void:
	for id in ["ginette", "paulette", "violette"]:
		var c: Cerveau = r.cerveaux[id]
		_discuter(c, _dire([]))
		r.aimer(c, 45.0)
		# Un message refusé n'est pas proposé deux fois : c'est au roi de se raviser.
		var cles := []
		for essai in 8:
			_passer(300.0)
			_discuter(c, _dire(r.textes["roi"]["porter"] + r.textes["roi"]["se_raviser"]))
			cles = r.messages.keys().filter(func(k: String) -> bool: return k.begins_with(id + ">"))
			if not cles.is_empty():
				break
		t._verifier(cles.size() == 1, "%s n'a pas confié de message" % id)
		if cles.is_empty():
			continue
		var pour: String = cles[0].get_slice(">", 1)
		var m := r.message(cles[0])
		var d: Cerveau = r.cerveaux[pour]
		_passer(300.0)
		if d.rencontres == 0:
			_discuter(d, _dire([]))
			_passer(300.0)
		_discuter(d, _dire([m["roi"]]))
		t._verifier(int(r.messages[cles[0]]) == 2, "%s n'a pas reçu le message de %s" % [pour, id])
		_passer(300.0)
		var lues := _discuter(c, _dire([]))
		t._verifier(int(r.messages[cles[0]]) == 3, "%s n'a pas eu sa réponse" % id)
		t._verifier(lues.any(func(n: Dictionary) -> bool: return n.get("texte") == m["retour"][0]), "%s ne réagit pas à la réponse" % id)


# --- Sauvegarde ----------------------------------------------------------------------------------------------------

func _sauvegarde() -> void:
	for id in r.cerveaux.keys().slice(0, 20):
		Rumeur.fait((r.textes["nouvelles"] as Dictionary).keys().pick_random(), id if randf() < 0.3 else "")
		_passer(400.0)
		_discuter(r.cerveaux[id])
		r.laisser_passer(120.0)
	h.sauvegarder()
	var lu: Dictionary = h._lire_sauvegarde()
	var avant := JSON.stringify(JSON.parse_string(JSON.stringify(r.etat())), "", true)
	var repliques := JSON.stringify(Repliques.etat(), "", true)
	var chronique := Chronique.compte.duplicate()
	r.charger({})
	Repliques.charger({})
	t._verifier(r.cerveaux.values().all(func(c: Cerveau) -> bool: return c.vierge()), "un cerveau n'est pas oublié")
	Chronique.compte = chronique
	r.charger(lu["gens"])
	Repliques.charger(lu["repliques"])
	t._verifier(JSON.stringify(JSON.parse_string(JSON.stringify(r.etat())), "", true) == avant, "les gens ne se souviennent pas pareil après la sauvegarde")
	t._verifier(JSON.stringify(Repliques.etat(), "", true) == repliques, "les phrases déjà servies ne sont pas retrouvées")
	print("gens : la mémoire de 20 personnes pèse %d signes" % avant.length())
	# Une conversation après la reprise ne redit rien de ce qui a été dit avant.
	redites = 0
	for id in r.cerveaux.keys().slice(0, 20):
		_passer(400.0)
		_discuter(r.cerveaux[id])
	t._verifier(redites == 0, "%d phrases redites après la reprise" % redites)


# --- Dans la rue -----------------------------------------------------------------------------------------------------

func _rue() -> void:
	if h.interieurs.dedans != "":
		h.interieurs.sortir()
		await _images(90)
	h._au_reveil()
	var qui := {}
	for k in 90:
		await _images(30)
		OS.delay_msec(25)          # leurs modèles se chargent en vraies secondes
		for id in h.habitants.en_ville:
			qui[id] = true
		if k >= 40 and qui.size() > 8:
			break
	var attendus: int = h.habitants.combien()
	print("gens : dans la rue, %s (au plus %d)" % [", ".join(PackedStringArray(qui.keys())), attendus])
	t._verifier(qui.size() >= mini(attendus, 6), "il n'y a que %d habitants dans la rue" % qui.size())
	# Ceux qui ont leur place à eux (le commerçant devant sa boutique) ne prennent celle d'aucun passant : ils viennent en plus.
	var sans_poste: int = h.habitants.en_ville.keys().filter(func(id: String) -> bool: return not id in h.habitants.postes).size()
	# Au plus huit de ceux-là à la fois, au cœur du centre.
	t._verifier(sans_poste <= attendus and h.habitants.en_ville.size() <= attendus + 8, "trop d'habitants dans la rue : %d, dont %d sans place à eux" % [h.habitants.en_ville.size(), sans_poste])
	for id in h.habitants.en_ville:
		var m: Object = h.habitants.en_ville[id]
		t._verifier(m.habitant == id and m.modele.get_parent() == m.noeud, "%s est mal habillé" % id)
	# On marche jusqu'au plus proche, et on lui parle avec la touche E.
	var m: Object = null
	for id in h.habitants.en_ville:
		var x: Object = h.habitants.en_ville[id]
		if m == null or x.noeud.global_position.distance_to(joueur.global_position) < m.noeud.global_position.distance_to(joueur.global_position):
			m = x
	joueur.global_position = m.noeud.global_position + (-m.noeud.global_basis.z) * 1.4 + Vector3(0, 0.1, 0)
	joueur.velocity = Vector3.ZERO
	await _images(18)
	if not h.curiosite.is_empty() and h.curiosite[0] == "habitant":
		m = h.curiosite[2]         # un autre passe parfois plus près
	var id_m: String = m.habitant
	t._verifier(not h.curiosite.is_empty() and h.curiosite[0] == "habitant", "E ne propose pas de parler à %s, mais %s" % [id_m, h.curiosite.slice(0, 1)])
	var nom_avant: String = h.habitants.a_qui(id_m)
	t._verifier(h.agir() and h.dialogue.ouvert, "%s ne répond pas" % id_m)
	t._verifier(m.parle_au_roi, "%s continue son chemin" % id_m)
	await _suivre_le_dialogue()
	await t.get_tree().process_frame
	t._verifier(not m.parle_au_roi, "%s reste planté là" % id_m)
	t._verifier(r.connus.has(id_m) and h.habitants.a_qui(id_m) != nom_avant and m.modele.has_node("Nom"), "%s n'a pas donné son nom" % id_m)
	# Un coup : il s'en souvient, et le narrateur le raconte.
	s.bagarre.heurter(m)
	t._verifier((r.cerveaux[id_m] as Cerveau).notes.has("faute"), "%s a déjà oublié le coup" % id_m)
	# Le roi change de quartier : chacun redevient un passant, avec son visage d'avant.
	joueur.global_position = Vector3(560, 60, -400)
	vie.repeupler()
	for k in 30:
		await _images(12)
	t._verifier(not h.habitants.en_ville.has(id_m) or h.habitants.en_ville[id_m].noeud.global_position.distance_to(joueur.global_position) < 330.0, "%s est resté à l'autre bout de la ville" % id_m)
	for x in vie.mobiles:
		if x.sorte == "passant" and not x.habitant in h.habitants.postes:
			t._verifier((x.habitant == "") == x.ordinaire.is_empty(), "un passant a perdu son visage")
	# Et ceux qui tenaient leur place là-bas l'ont quittée : il n'en reste que près d'ici.
	for id: String in h.habitants.postes:
		if h.habitants.en_ville.has(id):
			var loin: float = h.habitants.place_de(id).distance_to(joueur.global_position)
			t._verifier(loin < h.habitants.PORTEE_POSTE + 60.0, "%s tient sa place à %d m du roi" % [id, int(loin)])


## « Me guider » vers quelqu'un : la pelote le suit, il attend le roi, et le fil s'arrête à ses pieds.
func _chercher() -> void:
	if h.interieurs.dedans != "":
		h.interieurs.sortir()
		await _images(90)
	h._au_reveil()
	await _images(20)
	for id in r.cerveaux:
		var o: Dictionary = h.habitants.ou_est(id)
		t._verifier(not o.is_empty() and (o["ou"] as Vector3).is_finite(), "%s est introuvable" % id)
	h.guide.suivre(h.habitants.but("ginette"))
	t._verifier(h.habitants.voulu() == "ginette", "la pelote ne cherche personne")
	joueur.global_position = h.guide.vise["ou"] + Vector3(0, 0.2, 0)      # au cœur de son quartier
	joueur.velocity = Vector3.ZERO
	for k in 300:
		await _images(15)
		if h.habitants.en_ville.has("ginette"):
			break
		OS.delay_msec(6)
	t._verifier(h.habitants.en_ville.has("ginette"), "Ginette ne vient pas quand on la cherche")
	if not h.habitants.en_ville.has("ginette"):
		return
	await _images(40)
	var m: Object = h.habitants.en_ville["ginette"]
	t._verifier((h.guide.vise["ou"] as Vector3).distance_to(m.noeud.global_position) < 32.0, "la pelote mène à %d mètres de Ginette" % (h.guide.vise["ou"] as Vector3).distance_to(m.noeud.global_position))
	joueur.global_position = m.noeud.global_position + (-m.noeud.global_basis.z) * 14.0 + Vector3(0, 0.3, 0)
	await _images(60)
	var la: Vector3 = m.noeud.global_position
	await _images(150)
	t._verifier(m.noeud.global_position.distance_to(la) < 1.0, "Ginette n'attend pas le roi (%.1f m)" % m.noeud.global_position.distance_to(la))
	joueur.global_position = m.noeud.global_position + (-m.noeud.global_basis.z) * 2.4 + Vector3(0, 0.1, 0)
	joueur.velocity = Vector3.ZERO
	await _images(60)
	t._verifier(not h.guide.guide(), "la pelote roule encore aux pieds de Ginette")
	t._verifier(not h.curiosite.is_empty() and h.curiosite[0] == "habitant", "on ne peut pas parler à Ginette, à %.1f m (occupé %s, dedans « %s », vu %s)" % [
		m.noeud.global_position.distance_to(joueur.global_position), h.occupe(), h.interieurs.dedans, h.curiosite.slice(0, 2)])
	h.guide.suivre(h.habitants.but("boulangere"))
	await _images(30)
	t._verifier(h.guide.guide() and h.guide.vise["porte"], "la pelote ne mène pas à la porte de la boulangerie")
	h.guide.cesser()


## Deux habitants bavardent sur le chemin du roi : il les entend en passant, une seule fois.
func _duo() -> void:
	h._au_reveil()
	joueur.global_position = Vector3(300, 60, -64)
	joueur.global_position.y = Relief.hauteur(300, -64) + 0.2
	var hb: Node = h.habitants
	await _images(60)              # le temps de se séparer de ceux du quartier d'avant
	for essai in 4:
		Sons.taire()
		hb._prochain_duo = 0.0
		for k in 600:
			await _images(15)
			if not hb._duo.is_empty():
				break
			if k % 40 == 39:
				joueur.lacet += PI * 0.5       # le roi regarde ailleurs, comme le fait un joueur : c'est là qu'ils se mettent en place
			OS.delay_msec(6)       # l'essai court, mais leurs modèles se chargent en vraies secondes
		t._verifier(not hb._duo.is_empty(), "personne ne bavarde dans la rue (%s)" % _qui_attend(hb))
		if hb._duo.is_empty():
			return
		var x: Dictionary = hb._duo[2]
		var a: Object = hb.en_ville[hb._duo[0]]
		var b: Object = hb.en_ville[hb._duo[1]]
		var d: float = a.noeud.global_position.distance_to(joueur.global_position)
		t._verifier(d < 80.0, "ils bavardent à %d mètres, trop loin pour être entendus" % d)
		# Deux passants se font face sur le trottoir. Celui qui vient voir quelqu'un à sa place se tient devant l'étal. Et deux
		# voisins se parlent chacun de chez soi.
		var roles: Array = hb._duo[3] if hb._duo.size() > 3 else []
		var entre: float = a.noeud.global_position.distance_to(b.noeud.global_position)
		var borne := 1.6
		var pres: Vector3 = a.noeud.global_position + (b.noeud.global_position - a.noeud.global_position).normalized() * 4.0
		if not roles.is_empty():
			borne = 2.8
			var hote: Vector3 = hb.en_ville[roles[0]].noeud.global_position
			pres = hote + (hb.en_ville[roles[1]].noeud.global_position - hote).normalized() * 4.0      # du côté de la rue, pas dans la boutique
		elif hb._duo[0] in hb.postes:
			borne = hb.PORTEE_VOISINS
			pres = a.noeud.global_position + (b.noeud.global_position - a.noeud.global_position).normalized() * minf(4.0, entre * 0.5)
		t._verifier(entre < borne, "ils se parlent à %.1f mètres l'un de l'autre" % entre)
		print("gens : %s et %s bavardent à %d mètres%s" % [hb._duo[0], hb._duo[1], d, "" if roles.is_empty() else " (%s reçoit)" % roles[0]])
		joueur.global_position = pres + Vector3(0, 0.3, 0)
		joueur.velocity = Vector3.ZERO
		for k in 12:
			Sons.taire()           # quelqu'un d'autre a pu prendre la parole
			await _images(30)
			if h.bandeau.text.contains(x["soi"]):
				break
		t._verifier(h.bandeau.text.contains(x["soi"]) and h.bandeau.text.contains(x["autre"]), "le roi n'entend rien de « %s » (occupé %s, dedans « %s », voix %s, à %.1f m, bandeau « %s »)" % [x["soi"], h.occupe(), h.interieurs.dedans, Sons.parle(),
			a.noeud.global_position.distance_to(joueur.global_position), h.bandeau.text])
		t._verifier((r.cerveaux[a.habitant] as Cerveau).deja_dit(x["soi"]), "ils pourraient le redire")
		Sons.taire()
		await _images(20)


## Pour comprendre un essai raté : qui la ville avait choisi de réunir, et où ils en étaient.
func _qui_attend(hb: Node) -> String:
	var att: Array = hb._attendus
	if att.is_empty():
		return "personne de choisi, roi en %s" % joueur.global_position
	var ou := func(id: String) -> String:
		if not hb.en_ville.has(id):
			return "%s pas encore là (modèle prêt : %s)" % [id, hb._modele_pret(id)]
		var p: Vector3 = hb.en_ville[id].noeud.global_position
		return "%s à %d m (caché : %s)" % [id, p.distance_to(joueur.global_position), hb._cache(p)]
	var roles: Array = att[3] if att.size() > 3 else []
	return "choisis : %s, %s%s, roi en %s" % [ou.call(att[0]), ou.call(att[1]), "" if roles.is_empty() else ", %s reçoit" % roles[0], joueur.global_position]


# --- La visite (v51) ------------------------------------------------------------------------------------------

## Pose le roi quelque part dehors, tourné vers « vers », le sol bâti sous ses pieds.
func _poser(ou: Vector3, vers := Vector3.ZERO, images := 24) -> void:
	if joueur.batir.is_valid():
		joueur.batir.call(ou)
	await t.get_tree().physics_frame
	await t.get_tree().physics_frame
	joueur.global_position = Relief.au_sol(ou, 0.1)
	joueur.velocity = Vector3.ZERO
	if vers.length() > 0.1:
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-vers.x, -vers.z)
		joueur.lacet = atan2(-vers.x, -vers.z)
	await _images(images)


## Attend que quelqu'un ait pris sa place.
func _venir(id: String, secondes := 25.0) -> Object:
	for k in int(secondes * 4.0):
		if h.habitants.en_ville.has(id):
			break
		await _images(15)
		OS.delay_msec(4)           # son modèle se charge en vraies secondes
	return h.habitants.en_ville.get(id)


## Ce que ces deux-là ont à se dire : [celui qui commence, l'autre, leurs répliques], ou rien.
func _leur_aparte(a: String, b: String) -> Array:
	for paire: Array in [[a, b], [b, a]]:
		for x: Dictionary in (r.cerveaux[paire[0]] as Cerveau).dit["apartes"]:
			if x["avec"] == paire[1]:
				return [paire[0], paire[1], x]
	return []


## On prépare leur aparté comme le fait la ville (habitants._une_paire), et on attend qu'ils soient en place.
func _les_reunir(paire: Array, roles: Array) -> bool:
	var hb: Node = h.habitants
	if not hb._duo.is_empty():
		hb._separer()
	hb._attendus = paire + [roles]
	hb._patience = Cerveau.heure() + 100000.0
	hb._prochain_duo = 0.0
	for k in 400:
		await _images(15)
		if not hb._duo.is_empty():
			return true
		OS.delay_msec(6)
	hb._attendus = []
	return false


## Le roi vient tout près : il doit entendre les deux répliques, une seule fois.
func _les_entendre(x: Dictionary, qui: String, ou: Vector3, vers: Vector3) -> void:
	await _poser(ou, vers, 6)
	for k in 12:
		Sons.taire()               # quelqu'un d'autre a pu prendre la parole
		await _images(30)
		if h.bandeau.text.contains(x["soi"]):
			break
	t._verifier(h.bandeau.text.contains(x["soi"]) and h.bandeau.text.contains(x["autre"]), "le roi n'entend rien de « %s » (occupé %s, à %.1f m, bandeau « %s »)" % [x["soi"], h.occupe(),
		h.habitants.en_ville[qui].noeud.global_position.distance_to(joueur.global_position) if h.habitants.en_ville.has(qui) else -1.0, h.bandeau.text])
	t._verifier((r.cerveaux[qui] as Cerveau).deja_dit(x["soi"]) and h.habitants._duo.is_empty(), "ils pourraient le redire")
	Sons.taire()


## Un habitant vient voir celui qui tient boutique : il se plante devant lui pendant que le roi regarde ailleurs, on les entend
## en passant, puis il repart et l'autre garde sa place. Deux voisins, eux, se hèlent d'un étal à l'autre sans en bouger.
func _visite() -> void:
	var hb: Node = h.habitants
	for id: String in hb.VISITES.keys() + hb.SANS_VISITE + hb.ASSIS + hb.REPOS.keys():
		t._verifier(id in hb.postes, "%s n'a pas de place à lui" % id)
	for cas: Array in [["poissonniere", "hortense"], ["kiosquiere", "roger"]]:
		var hote: String = cas[0]
		var visiteur: String = cas[1]
		var paire := _leur_aparte(hote, visiteur)
		t._verifier(not paire.is_empty(), "%s et %s n'ont rien à se dire" % [hote, visiteur])
		if paire.is_empty():
			continue
		var x: Dictionary = paire[2]
		var angle := float((r.cerveaux[hote] as Cerveau).fiche["poste"]["angle"])
		var ici: Vector3 = hb.place_de(hote)
		var devant := Vector3(-sin(angle), 0, -cos(angle))
		var droite := Vector3(cos(angle), 0, -sin(angle))
		# Le roi est à deux pas, et tourne le dos à la boutique : c'est là que le visiteur arrive.
		var loin := ici + devant * 30.0 + droite * 16.0
		await _poser(loin, loin - ici, 40)
		var m: Object = await _venir(hote)
		t._verifier(m != null, "%s n'est pas à sa place" % hote)
		if m == null:
			continue
		t._verifier(hb._visite_possible([hote, visiteur], [hote], false), "%s ne pourrait pas venir voir %s" % [visiteur, hote])
		var pose := await _les_reunir(paire, [hote, visiteur])
		t._verifier(pose and hb._visites.get(visiteur, "") == hote and hb.en_ville.has(visiteur), "%s ne vient pas voir %s (place %s)" % [visiteur, hote, hb._ou_recevoir(hote)])
		if not pose or not hb.en_ville.has(visiteur):
			continue
		var v: Object = hb.en_ville[visiteur]
		var la: Vector3 = v.noeud.global_position
		var entre: float = la.distance_to(m.noeud.global_position)
		print("gens : %s est venu voir %s, à %.1f m" % [visiteur, hote, entre])
		t._verifier(entre > 0.7 and entre < 2.8, "%s se tient à %.1f m de %s" % [visiteur, entre, hote])
		t._verifier(v.immobile and not Reseau.sur_la_chaussee(Vector2(la.x, la.z), 0.3, false), "%s attend au milieu de la rue" % visiteur)
		t._verifier(absf(la.y - Relief.hauteur(la.x, la.z)) < 0.35, "%s n'a pas les pieds sur terre" % visiteur)
		var vers_lui: Vector3 = ((m.noeud.global_position - la) * Vector3(1, 0, 1)).normalized()
		t._verifier((-v.noeud.global_basis.z).dot(vers_lui) > 0.8, "%s tourne le dos à %s" % [visiteur, hote])
		t._verifier(not hb._visite_possible([hote, "raymonde"], [hote], false), "%s recevrait deux visiteurs à la fois" % hote)
		# Le roi approche, par la rue.
		var milieu: Vector3 = (la + m.noeud.global_position) * 0.5
		await _les_entendre(x, paire[0], milieu + devant * 4.0 + droite * 2.0, -devant)
		await _images(40)
		t._verifier(hb._visites.has(visiteur) and v.noeud.global_position.distance_to(la) < 0.2, "%s file sous les yeux du roi" % visiteur)
		if hb.se_tourne(m):
			t._verifier((-m.noeud.global_basis.z).dot(-vers_lui) > 0.5, "%s ne regarde pas %s" % [hote, visiteur])
		# Il s'éloigne et regarde ailleurs : le visiteur s'en va, l'hôte reste.
		await _poser(loin, loin - ici, 10)
		for k in 80:
			await _images(15)
			if not hb._visites.has(visiteur):
				break
		t._verifier(not hb._visites.has(visiteur), "%s ne repart jamais" % visiteur)
		t._verifier(not hb.en_ville.has(visiteur) or not hb.en_ville[visiteur].immobile, "%s reste planté devant chez %s" % [visiteur, hote])
		t._verifier(hb.en_ville.has(hote) and hb.en_ville[hote].noeud.global_position.distance_to(ici) < 0.6, "%s a quitté sa place" % hote)
	# Deux voisins : la crêpière et le roi du kebab, chacun devant chez soi.
	var voisins := _leur_aparte("kebabier", "crepiere")
	t._verifier(not voisins.is_empty() and hb._peuvent_se_parler("kebabier", "crepiere") and hb._roles("kebabier", "crepiere", ["kebabier", "crepiere"]).is_empty(), "le kebab et la crêperie ne sont plus voisins")
	if voisins.is_empty():
		return
	var chez_a: Vector3 = hb.place_de(voisins[0])
	var chez_b: Vector3 = hb.place_de(voisins[1])
	await _poser(chez_a.lerp(chez_b, 0.5) + Vector3(0, 0, 22.0), Vector3(0, 0, -1), 40)
	var a: Object = await _venir(voisins[0])
	var b: Object = await _venir(voisins[1])
	t._verifier(a != null and b != null, "les deux voisins ne sont pas à leur place")
	if a == null or b == null:
		return
	var en_place := await _les_reunir(voisins, [])
	t._verifier(en_place and hb._visites.is_empty(), "les deux voisins ne se parlent pas")
	if not en_place:
		return
	print("gens : %s et %s se hèlent à %.0f m" % [voisins[0], voisins[1], chez_a.distance_to(chez_b)])
	# On les entend aussi près de celui qui répond.
	var vers_a: Vector3 = ((chez_a - chez_b) * Vector3(1, 0, 1)).normalized()
	await _les_entendre(voisins[2], voisins[0], chez_b + vers_a * 3.0, -vers_a)
	await _images(40)
	t._verifier(a.noeud.global_position.distance_to(chez_a) < 0.6 and b.noeud.global_position.distance_to(chez_b) < 0.6, "un des deux voisins a quitté sa place")
