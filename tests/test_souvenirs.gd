extends "res://tests/test_gens.gd"
## Tests des vrais souvenirs du roi (v57) : vingt-cinq récits complets, chacun avec sa broderie, sa source et sa voix ; vingt-cinq
## aiguilles où l'on arrive à pied ; le roi raconte jusqu'au tampon, se tait quand on le dérange, reprend la phrase qu'on lui a coupée ;
## le dernier attend tous les autres ; le livre, la carte et la partie s'en souviennent.
## Appelé par test_auto.gd avec --souvenirs-seuls ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=donnees,places,recit,coupures,dernier,livre,reprise : seulement celles-là.

const Souvenirs := preload("res://scripts/souvenirs.gd")
const Broderie := preload("res://scripts/broderie.gd")
const Parties := preload("res://scripts/parties.gd")
const NOMBRE := 25
## Une phrase tient sur deux lignes en bas de l'écran.
const LONG := 178

var so: Souvenirs


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	r = h.rumeur
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	so = h.souvenirs
	seed(1409)
	var parties := {"donnees": _donnees, "places": _places, "recit": _recit, "coupures": _coupures, "dernier": _le_dernier, "livre": _livre, "reprise": _reprise}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	h.quetes = {"Q01": "finie", "Q02": "active"}
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			_table_rase()
			_oublier()
			await (parties[nom] as Callable).call()
			print("souvenirs : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

func _oublier() -> void:
	so.taire()
	so._plus_tard.clear()
	for cle: String in h.faits.keys():
		if cle.begins_with("souvenir."):
			h.faits.erase(cle)
	h.bandeau.text = ""


func _trouver(combien: int) -> void:
	for id: String in so.ordre:
		if combien > 0 and id != so.dernier:
			h.faits["souvenir." + id] = true
			combien -= 1


func _attendre_que(vrai: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if vrai.call():
			return true
		await t.get_tree().physics_frame
	return vrai.call()


## Le roi se pose à deux pas de l'aiguille, et le jeu lui propose de se souvenir.
func _approcher(id: String) -> bool:
	await t._aller(so.place(id), 0.7, 30)
	return await _attendre_que(func() -> bool: return not h.curiosite.is_empty() and h.curiosite[0] == "souvenir" and h.curiosite[4] == id, 1.5)


## Il écoute la suite sans attendre la voix, jusqu'à ce que la bande se referme.
func _tout_entendre(id: String) -> int:
	var phrases := 0
	var recit: Array = so.fiches[id]["recit"]
	await _attendre_que(func() -> bool: return h.bandeau.text == "René : « %s »" % recit[0], 3.5)
	for k in recit.size():
		if h.bandeau.text == "René : « %s »" % recit[k]:
			phrases += 1
		await _images(3)
		h.agir()
		await _images(2)
	return phrases


# --- Les textes -----------------------------------------------------------------------------

func _donnees() -> void:
	t._verifier(so.ordre.size() == NOMBRE and so.fiches.size() == NOMBRE and so.dernier in so.ordre, "il n'y a pas %d souvenirs (%d)" % [NOMBRE, so.ordre.size()])
	t._verifier(so.total() == Chronique.SOUVENIRS, "la page Règne en attend %d, il y en a %d" % [Chronique.SOUVENIRS, so.total()])
	var avant := 0
	var deja := {}
	for id: String in so.ordre:
		var f: Dictionary = so.fiches[id]
		for cle in ["titre", "quand", "ou", "note", "source", "broderie"]:
			t._verifier(String(f.get(cle, "")).length() > 3, "%s : il manque « %s »" % [id, cle])
		t._verifier(Broderie.TAMPONS.has(f["verite"]), "%s : ni vrai, ni légende, ni discuté (%s)" % [id, f["verite"]])
		t._verifier(id == so.dernier or int(f["an"]) >= avant, "%s n'est pas à sa place dans l'ordre des années" % id)
		avant = int(f["an"])
		t._verifier(ResourceLoader.exists(Broderie.DOSSIER % id), "%s n'a pas sa broderie" % id)
		t._verifier((f["recit"] as Array).size() >= 4, "%s : récit trop court" % id)
		for phrase: String in f["recit"]:
			t._verifier(("René : « %s »" % phrase).length() <= LONG, "%s : %d signes pour « %s »" % [id, phrase.length(), phrase])
			t._verifier(not deja.has(phrase) and not phrase.contains("—") and not phrase.contains("–"), "%s : phrase redite, ou mal ponctuée : « %s »" % [id, phrase])
			t._verifier(ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte("René", phrase)), "%s : pas de voix pour « %s »" % [id, phrase])
			deja[phrase] = true
	t._verifier(ResourceLoader.exists(Broderie.DOSSIER % "lin"), "la toile nue manque")
	for cle in ["premier", "premier_roi", "8", "16", "24", "fin"]:
		t._verifier(so.dits.has(cle), "il manque la réplique « %s »" % cle)
	for cle in so.dits:
		t._verifier(ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte(so.dits[cle][0], so.dits[cle][1])), "pas de voix pour la réplique « %s »" % cle)
	t._verifier((r.textes["nouvelles"] as Dictionary).has("conteur"), "la ville ne sait pas parler du roi qui raconte")


# --- Les places -----------------------------------------------------------------------------

## Chacune est dehors, au sec, hors des murs ; on y arrive à pied, et l'on en repart.
func _places() -> void:
	for a: String in so.ordre:
		for b: String in so.ordre:
			t._verifier(a >= b or so.place(a).distance_to(so.place(b)) > 8.0, "%s et %s se marchent dessus" % [a, b])
	for id: String in so.ordre:
		var p := so.place(id)
		t._verifier(not t._dans_un_batiment(p) and not t._sur_eau(p), "%s : l'aiguille est dans un mur ou dans l'eau" % id)
		if id == so.dernier:
			_trouver(so.total())
		t._verifier(await _approcher(id), "%s : devant l'aiguille, le jeu propose %s" % [id, h.curiosite.slice(0, 1)])
		t._verifier(joueur.is_on_floor() and absf(joueur.global_position.y - p.y) < 1.2, "%s : le roi n'a pas pied (%.1f m, sol à %.1f m)" % [id, joueur.global_position.y, p.y])
		# Il n'est pas enfermé : d'au moins trois côtés sur six, on s'en va.
		var libres := 0
		for k in 6:
			joueur.global_position = p + Vector3(0, 0.3, 0)
			joueur.velocity = Vector3.ZERO
			joueur.lacet = TAU * k / 6.0
			for f in 6:
				await t.get_tree().physics_frame
			Input.action_press(&"avant")
			for f in 60:
				await t.get_tree().physics_frame
			Input.action_release(&"avant")
			if Vector2(joueur.global_position.x - p.x, joueur.global_position.z - p.z).length() > 2.2:
				libres += 1
		t._verifier(libres >= 3, "%s : on n'en repart que de %d côtés sur 6" % [id, libres])
	_oublier()


# --- Le récit -------------------------------------------------------------------------------

func _recit() -> void:
	# Tant que le roi n'a pas compris où il est, il ne se souvient de rien.
	h.quetes = {"Q01": "active"}
	await t._aller(so.place("duchesse"), 0.7, 40)
	t._verifier(so._aiguilles.is_empty() and not so.ouverts(), "les aiguilles sont là avant la fin de la première quête")
	h.quetes = {"Q01": "finie", "Q02": "active"}
	t._verifier(await _approcher("duchesse"), "la duchesse n'est pas proposée")
	await _images(2)
	t._verifier(h._action == "se souvenir", "le verbe n'est pas le bon (%s)" % h._action)
	h.bandeau.text = ""
	t._verifier(h.agir() and so.en_cours == "duchesse" and so.trouve("duchesse"), "le roi ne se souvient pas")
	t._verifier(so.bande.ouverte() and not so._aiguilles.has("duchesse"), "la bande ne se déroule pas, ou l'aiguille reste là")
	# Tout seul, sans qu'on touche à rien : la voix, la broderie, le tampon, et Pixel qui s'étonne.
	var recit: Array = so.fiches["duchesse"]["recit"]
	var vues := {}
	var cachee := true
	var recule := false
	var part := 0.0
	for f in 90 * 60:
		if so.en_cours != "duchesse":
			break
		vues[h.bandeau.text] = true
		cachee = cachee and not h.panneau_objectif.visible
		recule = recule or so.bande.part < part - 0.001
		part = so.bande.part
		await t.get_tree().physics_frame
	for phrase: String in recit:
		t._verifier(vues.has("René : « %s »" % phrase), "le roi n'a pas dit « %s »" % phrase)
	t._verifier(cachee, "l'objectif reste affiché sous la bande")
	t._verifier(not recule and part >= 1.0, "l'ouvrage recule, ou ne se finit pas (%.2f)" % part)
	t._verifier(not so.raconte() and so.combien() == 1, "le récit ne finit pas")
	t._verifier(await _attendre_que(func() -> bool: return h.bandeau.text == "%s : « %s »" % so.dits["premier"], 90.0), "Pixel ne dit rien du premier souvenir")
	# Les images défilent plus vite que le temps, la voix, non : on lui laisse de la marge.
	t._verifier(await _attendre_que(func() -> bool: return h.bandeau.text == "%s : « %s »" % so.dits["premier_roi"], 240.0), "le roi ne parle pas du tampon")
	await _attendre_que(func() -> bool: return h.panneau_objectif.visible, 3.0)
	t._verifier(not so.bande.ouverte() and h.panneau_objectif.visible, "la bande ne s'en va pas, ou l'objectif ne revient pas")
	t._verifier(int(h.etat_du_regne()["souvenirs"]) == 1, "la page Règne ne compte pas le souvenir")
	# Retrouvé, il ne se propose plus.
	await t._aller(so.place("duchesse"), 0.7, 30)
	t._verifier(h.curiosite.is_empty() or h.curiosite[0] != "souvenir", "un souvenir retrouvé se propose encore")
	# Au cinquième, toute la ville en parle.
	_trouver(3)
	h.faits.erase("souvenir.lions")
	while so.combien() < 4:
		_trouver(so.combien() + 1)
		h.faits.erase("souvenir.lions")
	t._verifier(so.combien() == 4 and not r.nouvelles.has("conteur"), "la nouvelle court trop tôt")
	t._verifier(await _approcher("lions") and h.agir(), "les lions ne se racontent pas")
	var entendues: int = await _tout_entendre("lions")
	t._verifier(entendues == (so.fiches["lions"]["recit"] as Array).size(), "en pressant le roi, on perd des phrases (%d)" % entendues)
	h.agir()
	await _images(4)
	t._verifier(so.combien() == 5 and r.nouvelles.has("conteur"), "au cinquième souvenir, personne n'en parle")


# --- Ce qui l'interrompt ------------------------------------------------------------------------

func _coupures() -> void:
	# Quelqu'un lui parle : la bande s'en va, et le dialogue a toute la place.
	so.commencer("lions")
	await _attendre_que(func() -> bool: return so._etape == "raconte", 3.5)
	h.parler("pixel")
	await _images(4)
	t._verifier(h.dialogue.ouvert and not so.raconte() and not so.bande.ouverte(), "le roi raconte par-dessus un dialogue")
	await t._derouler(h, 0)
	await _images(6)
	t._verifier(so.trouve("lions") and h.panneau_objectif.visible, "après le dialogue, rien ne revient")
	# Une annonce lui coupe la parole : il attend, et reprend sa phrase.
	so.commencer("jeanne")
	await _attendre_que(func() -> bool: return so._etape == "raconte", 3.5)
	var phrase: String = h.bandeau.text
	await _images(20)
	h.annoncer("Le tram sonne, et il a priorité.", 1.0)
	await _images(10)
	t._verifier(so.raconte() and h.bandeau.text != phrase, "l'annonce ne passe pas")
	t._verifier(await _attendre_que(func() -> bool: return h.bandeau.text == phrase, 6.0), "le roi ne reprend pas sa phrase")
	# Un autre souvenir commence : le premier se tait.
	so.commencer("triboulet")
	await _attendre_que(func() -> bool: return so._etape == "raconte", 3.5)
	t._verifier(so.en_cours == "triboulet" and h.bandeau.text == "René : « %s »" % so.fiches["triboulet"]["recit"][0], "deux souvenirs se mélangent")
	# Le livre s'ouvre pendant qu'il parle : tout s'arrête, et tout reprend.
	await t.lire_le_livre("regne")
	t._verifier(so.en_cours == "triboulet", "ouvrir le livre fait oublier l'histoire en cours")
	# Une porte : dedans, on n'est plus au même endroit.
	var inter: Node3D = t.principal.get_node("Interieurs")
	inter.entrer_direct("cathedrale")
	await _images(12)
	t._verifier(not so.raconte() and not so.bande.ouverte(), "le roi raconte encore, la porte passée")
	inter.sortir_direct(true)
	await _images(12)
	# Une partie qu'on recharge en pleine phrase.
	so.commencer("croix")
	await _images(30)
	so.taire()
	t._verifier(await _attendre_que(func() -> bool: return not so.bande.ouverte() and (h.bandeau.modulate.a < 0.05 or not h.bandeau.text.begins_with("René")), 3.0),
		"le roi ne se tait pas quand on le lui demande")


# --- Le dernier -----------------------------------------------------------------------------

func _le_dernier() -> void:
	_trouver(so.total() - 1)
	var reste := so.a_trouver()
	t._verifier(reste.size() == 1 and reste[0] != so.dernier, "le dernier souvenir se montre trop tôt (%s)" % [reste])
	h.faits["souvenir." + String(reste[0])] = true
	t._verifier(so.a_trouver() == [so.dernier], "le dernier souvenir ne vient pas (%s)" % [so.a_trouver()])
	t._verifier(await _approcher(so.dernier), "le dernier souvenir n'est pas proposé")
	t._verifier(h.agir() and so.bande._frise.size() == NOMBRE, "la frise n'a pas ses %d scènes" % NOMBRE)
	var dites: int = await _tout_entendre(so.dernier)
	t._verifier(dites == (so.fiches[so.dernier]["recit"] as Array).size(), "le dernier récit perd des phrases (%d)" % dites)
	t._verifier(so._etape == "tampon", "le dernier souvenir n'a pas son tampon")
	h.agir()
	t._verifier(await _attendre_que(func() -> bool: return h.bandeau.text == "%s : « %s »" % so.dits["fin"], 240.0), "Pixel ne conclut pas")
	await _attendre_que(func() -> bool: return so._aiguilles.is_empty(), 3.0)
	t._verifier(so.a_trouver().is_empty() and so._aiguilles.is_empty() and so.combien() == so.total(), "il reste des aiguilles après la dernière")


# --- Le livre et la carte ---------------------------------------------------------------------

func _livre() -> void:
	var livre: CanvasLayer = t.principal.menu
	_trouver(3)
	var lu: String = await t.lire_le_livre("quetes", "souvenirs")
	var quetes: Control = livre._pages["quetes"]       # les pages se font la première fois qu'on les ouvre
	var premier := String(so.ordre[0])
	t._verifier(lu.contains(so.fiches[premier]["titre"]) and lu.contains("3 sur"), "le livre ne montre pas les souvenirs retrouvés")
	t._verifier(not lu.contains(so.fiches[so.dernier]["titre"]) and not lu.contains(so.fiches["coeur"]["titre"]), "le livre montre ce qu'on n'a pas retrouvé")
	livre.ouvrir("quetes")
	await _attendre_que(func() -> bool: return livre.visible, 1.5)
	quetes.montrer("souvenirs")
	await _images(3)
	quetes._ouvrir_le_souvenir(premier)
	await _images(3)
	var ecrit := ""
	for l: Label in quetes.find_children("*", "Label", true, false):
		if l.is_visible_in_tree():
			ecrit += l.text + "\n"
	for phrase: String in so.fiches[premier]["recit"]:
		t._verifier(ecrit.contains(phrase), "dans le livre, il manque « %s »" % phrase)
	t._verifier(ecrit.contains(so.fiches[premier]["note"]) and ecrit.contains(so.fiches[premier]["source"]), "le livre ne dit pas d'où vient le souvenir")
	t._verifier(quetes.reculer(), "du souvenir ouvert, on ne revient pas à la tapisserie")
	await _images(2)
	quetes._sur_la_carte("coeur")
	await _images(4)
	var carte: Control = livre._pages["carte"]
	t._verifier(livre.page == "carte" and carte.filtres["souvenirs"], "« Voir sur la carte » n'ouvre pas la carte")
	var reperes: Array = carte._souvenirs()
	t._verifier(reperes.size() == so.total() and reperes.filter(func(x: Dictionary) -> bool: return x["fait"]).size() == 3, "la carte montre %d souvenirs" % reperes.size())
	livre.fermer()
	await _images(3)
	# La pelote y mène, et chaque aiguille a une adresse.
	for id: String in so.ordre:
		var but := so.but(id)
		t._verifier(String(but["nom"]).length() > 24 and (but["ou"] as Vector3).distance_to(so.place(id)) < 0.1, "%s : la pelote ne sait pas y aller" % id)
	h.quetes = {"Q01": "active"}
	lu = await t.lire_le_livre("quetes")
	t._verifier(not lu.contains("Les souvenirs du roi"), "le livre parle des souvenirs avant qu'il y en ait")
	h.quetes = {"Q01": "finie", "Q02": "active"}


# --- La partie ------------------------------------------------------------------------------

func _reprise() -> void:
	_trouver(7)
	h.sauvegarder()
	var lu: Dictionary = h._lire_sauvegarde()
	var copie: Dictionary = Parties.filtrer(JSON.parse_string(JSON.stringify(lu)))
	_oublier()
	t._verifier(so.combien() == 0, "une partie neuve garde les souvenirs de l'ancienne")
	for source: Dictionary in [lu, copie]:
		var gardes: Variant = source.get("faits", {})
		var n := 0
		for id: String in so.ordre:
			if gardes.has("souvenir." + id):
				n += 1
		t._verifier(n == 7, "la sauvegarde garde %d souvenirs sur 7" % n)
