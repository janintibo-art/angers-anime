extends RefCounted
## Tests des squats (v43) : les trouvailles dans les rues, le portage, les dix maisons condamnées, leur confort, l'écran
## d'aménagement et la sauvegarde. Appelé par test_auto.gd avec --squats-seuls ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=donnees,rues,porter,ouvrir,meubler,vivre,sauvegarde --maisons=montee,nord… : seulement celles-là.

const Masures := preload("res://scripts/masures.gd")
const Trouvailles := preload("res://scripts/trouvailles.gd")
const Squats := preload("res://scripts/squats.gd")
const Chambre := preload("res://scripts/chambre.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Relief := preload("res://scripts/relief.gd")
const Sons := preload("res://scripts/sons.gd")

var t: Node             # test_auto.gd
var h: Node3D           # l'histoire
var q: Squats
var c: Chambre
var s: CanvasLayer      # la survie
var joueur: CharacterBody3D
var maisons := []


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	q = h.squats
	c = q.chambre
	s = h.survie
	joueur = h.joueur
	seed(1409)
	Interieurs.desactive = false
	s.tranquille = true
	maisons = Masures.fiches().keys()
	var parties := {"donnees": _donnees, "rues": _rues, "porter": _porter, "ouvrir": _ouvrir, "meubler": _meubler, "vivre": _vivre, "sauvegarde": _sauvegarde}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
		if a.begins_with("--maisons="):
			maisons = Array(a.trim_prefix("--maisons=").split(","))
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await (parties[nom] as Callable).call()
			print("squats : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

func _verifier(vrai: bool, mot: String) -> void:
	t._verifier(vrai, mot)


func _images(n: int) -> void:
	for f in n:
		await t.get_tree().process_frame


## Attend que ce soit vrai, `secondes` de jeu au plus. Les modèles et les façades se chargent en vraies secondes.
func _jusqua(quoi: Callable, secondes := 20.0) -> bool:
	for f in int(secondes * 60.0):
		if quoi.call():
			return true
		if f % 4 == 0:
			OS.delay_msec(2)
		await t.get_tree().process_frame
	return false


## Emmène le roi quelque part, et attend que les murs y soient.
func _aller(ou: Vector3, vers := Vector3.INF) -> void:
	joueur.global_position = Relief.au_sol(ou, 0.05)
	joueur.velocity = Vector3.ZERO
	h.principal.arriver()
	var secteurs: Node = h.principal.secteurs
	if secteurs and not secteurs.table.is_empty():
		await _jusqua(func() -> bool: return secteurs.pret(ou, 12.0), 30.0)
	for f in 3:
		await t.get_tree().physics_frame
	joueur.global_position = Relief.au_sol(ou, 0.05)
	if vers != Vector3.INF:
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-(vers.x - ou.x), -(vers.z - ou.z))
	await _images(4)


func _table_rase() -> void:
	if joueur.get("assis"):
		joueur.call("se_lever", false)
	if h.interieurs.dedans != "":
		h.interieurs.sortir_direct(true)
	await _images(2)
	q.charger({})
	s.equipement.degainee = false


func _agir() -> void:
	h.agir()
	await _images(2)


## Entre tout de suite, sans les planches ni la visite.
func _chez(id: String) -> void:
	q.maisons[id]["arrachees"] = 3
	q.maisons[id]["visite"] = 1
	q.maisons[id]["vu"] = 1
	h.interieurs.entrer_direct("squat_" + id)
	await _images(4)


# --- Les parties -------------------------------------------------------------------------------

func _donnees() -> void:
	var d := Masures.donnees()
	var primes := Trouvailles.fiches().keys().filter(func(nom: String) -> bool: return int(Trouvailles.fiche(nom).get("rare", 1)) == 0)
	_verifier(Trouvailles.fiches().size() - primes.size() == 41 and primes.size() == 9 and Masures.fiches().size() == 10,
		"%d objets, dont %d récompenses des chasses ; %d maisons" % [Trouvailles.fiches().size(), primes.size(), Masures.fiches().size()])
	for nom in Trouvailles.fiches():
		var f := Trouvailles.fiche(nom)
		var mi := Interieurs.objet("t_" + nom)
		_verifier(mi != null and Trouvailles.boite(nom).size.y > 0.005, "%s : pas de modèle" % nom)
		mi.free()
		_verifier(FileAccess.get_file_as_string("res://interface/trouvailles.json").contains('"%s"' % nom), "%s : pas de vignette" % nom)
		_verifier(String(f["trouve"]).begins_with("René : « "), "%s : « trouve » n'est pas dit par René" % nom)
		_verifier(not f["usage"] in ["dormir", "asseoir", "baigner", "pedaler"] or f.has("ou"), "%s : on ne sait pas où se mettre" % nom)
		_verifier(f["usage"] in Chambre.VERBES, "%s : usage inconnu" % nom)
		_verifier(not f.has("lampe") or (f["lampe"] as Array).size() == 6, "%s : lampe mal décrite" % nom)
		var voix := "res://sons/voix/%s.ogg" % Sons.empreinte("René", String(f["trouve"]).trim_prefix("René : « ").trim_suffix(" »"))
		_verifier(ResourceLoader.exists(voix), "%s : René n'a pas la voix de ce qu'il en dit" % nom)
	for id in Masures.fiches():
		var f: Dictionary = Masures.fiches()[id]
		_verifier(Interieurs.fiches().has("squat_" + id) and (Interieurs.fiches()["squat_" + id] as Dictionary).has("curio"), "%s : pas de pièce, ou rien à y faire" % id)
		_verifier(f["nom"] != f["nom_curio"] and (f["mots"] as Array).size() >= 4 and (f["visite"] as Array).size() == 2, "%s : fiche incomplète" % id)
		for v in f["visite"]:
			_verifier(ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte("René", String(v).trim_prefix("René : « ").trim_suffix(" »"))), "%s : la visite n'a pas sa voix" % id)
	for cle in ["approche", "planche", "voisin", "ouvert", "retour", "refuge", "mal", "bien", "royal", "encore", "lacher", "boutique", "voyage", "plein", "serre", "casserole"]:
		_verifier((d["communs"][cle] as Array).size() >= 3, "communs : « %s »" % cle)
	for cle in ["vide", "sans_toit"]:              # dites une seule fois dans tout un règne
		_verifier((d["communs"][cle] as Array).size() >= 1, "communs : « %s »" % cle)
	for nom in ["planche_grince", "planche_craque", "planche_tombe", "meuble_pose", "meuble_leve", "voisin", "grosse_caisse", "piano_0", "piano_1", "piano_2", "feu", "feu_prend", "interrupteur", "velo", "bain",
			"musique_radio", "pendule", "tic_tac", "chariot"]:
		_verifier(ResourceLoader.exists("res://sons/%s.ogg" % nom), "le son « %s » manque" % nom)


## Les trottoirs : ce qu'on y trouve est contre un mur, sur un sol plat, et l'on peut s'en approcher.
func _rues() -> void:
	await _table_rase()
	var total := 0
	var noms := {}
	var places := [Vector3(300, 0, -60), Vector3(8, 0, -80), Vector3(-460, 0, 240), Vector3(784, 0, -190), Vector3(1075, 0, 1305), Vector3(1930, 0, 2915), Vector3(2119, 0, 4500), Vector3(2060, 0, 7270)]
	for p: Vector3 in places:
		await _aller(p)
		await _jusqua(func() -> bool: return h.trouvailles._cases.size() >= 4, 12.0)
		await _images(150)
		var ici := 0
		for case in h.trouvailles._cases:
			for x in h.trouvailles._cases[case]["objets"]:
				ici += 1
				noms[x["nom"]] = true
				_verifier(int(Trouvailles.fiche(x["nom"]).get("rare", 1)) > 0, "%s : une récompense des chasses traîne sur le trottoir" % x["nom"])
				var ou: Vector3 = x["ou"]
				_verifier(Relief.dehors(ou) and absf(ou.y - Relief.hauteur(ou.x, ou.z)) < 0.05, "%s flotte ou s'enterre en %s" % [x["nom"], ou])
				var place := false
				var n: Node3D = x["noeud"]
				for k in 12:
					var a := TAU * k / 12.0
					var e: AABB = x["emprise"]
					var essai := ou + Vector3(cos(a), 0, sin(a)) * (maxf(e.size.x, e.size.z) * 0.5 + 0.75)
					place = place or joueur.call("_place_libre", Relief.au_sol(essai, 0.05))
				_verifier(place, "%s en %s : on ne peut pas s'en approcher" % [x["nom"], ou])
				_verifier(n.get_node("Objet") != null, "%s sans modèle" % x["nom"])
		total += ici
		print("squats : autour de %s, %d trouvailles dans %d cases" % [p, ici, h.trouvailles._cases.size()])
	_verifier(total >= 40, "les trottoirs sont vides : %d trouvailles en huit quartiers" % total)
	print("squats : %d trouvailles vues, %d sortes" % [total, noms.size()])


func _porter() -> void:
	await _table_rase()
	await _aller(Vector3(8, 0, -78))
	await _jusqua(func() -> bool: return h.trouvailles._cases.values().any(func(k: Dictionary) -> bool: return not k["objets"].is_empty()), 15.0)
	await _images(60)
	var liste := []
	for case in h.trouvailles._cases:
		liste.append_array(h.trouvailles._cases[case]["objets"])
	liste.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["ou"].distance_to(joueur.global_position) < b["ou"].distance_to(joueur.global_position))
	_verifier(liste.size() >= 2, "rien à ramasser près du premier squat")
	if liste.is_empty():
		return
	var x: Dictionary = liste[0]
	print("squats : la trouvaille la plus proche du Petit Tarascon est à %.0f m (%s)" % [x["ou"].distance_to(Masures.porte("montee")[0]), x["nom"]])
	var e: AABB = x["emprise"]
	var devant: Vector3 = (x["noeud"] as Node3D).global_basis.z
	await _aller(x["ou"] + devant * (e.size.z * 0.5 + 0.7), x["ou"])
	_verifier(not h.curiosite.is_empty() and h.curiosite[0] == "trouvaille", "devant %s, E propose « %s »" % [x["nom"], h._action])
	print("squats : « %s »" % h._action)
	_agir()
	await _jusqua(func() -> bool: return h.portage.porte() and not h.portage.occupe, 6.0)
	_verifier(h.portage.objet == x["nom"], "il porte « %s » au lieu de %s" % [h.portage.objet, x["nom"]])
	_verifier(h.bandeau.text == Trouvailles.fiche(x["nom"])["trouve"], "la première fois, René ne dit rien : « %s »" % h.bandeau.text)
	_verifier(not is_instance_valid(x.get("noeud")) or (x["noeud"] as Node).is_queued_for_deletion(), "l'objet est encore dans la rue")
	await _images(30)
	_verifier(joueur.get("fardeau") <= 1.0, "le fardeau ne pèse rien")
	# Le poser, puis le reprendre : René n'en reparle pas.
	h.portage.charger("commode")
	await _images(4)
	_verifier(h.portage.mains_prises() and joueur.get("fardeau") < 0.8, "la commode se porte d'une main")
	_verifier(s.equipement.interdit_ici() == "-", "il dégaine avec une commode sur la tête")
	await _aller(joueur.global_position + devant * 2.0)
	_verifier(h._action.begins_with("poser "), "la commode sur la tête, E propose « %s »" % h._action)
	_agir()
	await _jusqua(func() -> bool: return not h.portage.occupe, 6.0)
	_verifier(not h.portage.porte() and h.trouvailles.laisses.size() == 1, "la commode n'est pas posée (%d laissés)" % h.trouvailles.laisses.size())
	if h.trouvailles.laisses.size() == 1:
		_verifier(is_instance_valid(h.trouvailles.laisses[0].get("noeud")), "la commode posée ne se voit pas")
		await _images(4)
		_verifier(h._action == "ramasser une commode", "devant la commode posée : « %s »" % h._action)
		_agir()
		await _jusqua(func() -> bool: return h.portage.porte() and not h.portage.occupe, 6.0)
		_verifier(h.trouvailles.laisses.is_empty() and h.portage.objet == "commode", "la commode ne se reprend pas")
	# On entre dans une boutique : elle attend dehors.
	h.interieurs.entrer_direct("commerce_pigeonnier" if h.interieurs.portes.has("commerce_pigeonnier") else h.interieurs.portes.keys().filter(func(k: String) -> bool: return k.begins_with("commerce"))[0])
	await _images(4)
	_verifier(h.portage.attend and not h.portage.porte(), "il entre en boutique avec sa commode")
	h.interieurs.sortir_direct(true)
	await _images(4)
	_verifier(h.portage.porte() and not h.portage.attend, "la commode n'a pas attendu")
	# Un coup, et tout tombe.
	s.malaise = true
	await _images(3)
	s.malaise = false
	_verifier(not h.portage.porte() and (h.trouvailles.laisses.size() == 1 or q.remise.has("commode")), "le malaise ne lui fait rien lâcher")
	# Tous se portent, et les mains trouvent où se poser.
	for nom in Trouvailles.fiches():
		h.portage.charger(nom)
		await _images(2)
		var p: String = Trouvailles.fiche(nom)["porte"]
		_verifier(is_instance_valid(h.portage._tient) and (p == "chapeau") == (h.portage.mains.buts.is_empty()), "%s : mains %s" % [nom, h.portage.mains.buts.keys()])
	h.portage.charger("")
	await _images(2)
	_verifier(joueur.get("fardeau") == 1.0, "les mains vides, il traîne encore")


## Chaque maison, comme un joueur : s'approcher, trois planches, entrer, visiter, ressortir.
func _ouvrir() -> void:
	await _table_rase()
	for id: String in maisons:
		var p := Masures.porte(id)
		var devant: Vector3 = p[0] + p[1] * 1.25
		await _aller(devant, p[0])
		_verifier(joueur.call("_place_libre", Relief.au_sol(devant, 0.05)), "%s : le seuil est encombré" % id)
		_verifier(await _jusqua(func() -> bool: return q._facades.has(id), 12.0), "%s : la façade ne se bâtit pas" % id)
		await _jusqua(func() -> bool: return int(q.maisons[id]["vu"]) == 1, 4.0)
		_verifier(int(q.maisons[id]["vu"]) == 1, "%s : personne ne remarque la maison" % id)
		await _images(3)
		_verifier(h._action == "arracher une planche", "%s : devant la porte, « %s »" % [id, h._action])
		for k in 3:
			_agir()
			await _images(6)
			_verifier(q.occupe(), "%s : la planche %d ne vient pas (« %s », curiosité %s, planches %s, à %.2f m)" % [id, k, h._action, str(h.curiosite).left(90),
				(q._facades[id] as Node3D).get_children().map(func(n: Node) -> String: return n.name).filter(func(n: String) -> bool: return n.begins_with("Planche")), joueur.global_position.distance_to(p[0])])
			_verifier(await _jusqua(func() -> bool: return not q.occupe(), 8.0), "%s : la planche %d ne lâche pas" % [id, k])
			await _images(4)
			_verifier(int(q.maisons[id]["arrachees"]) == k + 1, "%s : %d planches arrachées" % [id, int(q.maisons[id]["arrachees"])])
		_verifier(q.ouvert(id) and h._action == "entrer", "%s : ouverte, « %s »" % [id, h._action])
		_agir()
		var entre := await _jusqua(func() -> bool: return c.id == id, 8.0)
		_verifier(entre, "%s : on n'entre pas" % id)
		if not entre:
			continue
		await _jusqua(func() -> bool: return q._affaire, 4.0)
		await _images(40)
		q._passe = true
		_verifier(await _jusqua(func() -> bool: return not q.occupe() and not h.interieurs.occupe, 12.0), "%s : la visite ne finit pas" % id)
		await _images(60)
		_verifier(joueur.get("camera").current and not joueur.get("bloque") and (joueur.get("corps_visuel") as Node3D).visible, "%s : après la visite, le roi n'est pas rendu" % id)
		_verifier(c.libre(joueur.global_position - c.piece.global_position), "%s : on arrive dans un meuble" % id)
		_verifier(c.meubles.is_empty() and q.points(id) == 0, "%s : la maison n'est pas vide" % id)
		_verifier(s.seconde_action() == "aménager", "%s : G propose « %s »" % [id, s.seconde_action()])
		# Ressortir : la rue doit avoir de la place devant.
		joueur.global_position = c.piece.global_position + Vector3(0.7, 0.1, float(c.fiche["milieu"]))
		_verifier(await _jusqua(func() -> bool: return h.interieurs.dedans == "" and not h.interieurs.occupe, 8.0), "%s : on ne ressort pas" % id)
		await _images(6)
		_verifier(joueur.call("_place_libre", joueur.global_position), "%s : on ressort dans un mur, en %s" % [id, joueur.global_position])
		_verifier(c.id == "" and q._facades.has(id), "%s : la maison reste ouverte derrière lui" % id)
		_verifier(h._action != "arracher une planche", "%s : les planches sont revenues" % id)
	_verifier(q.ouvertes().size() == maisons.size(), "%d maisons ouvertes" % q.ouvertes().size())


## Tout ce qui se ramasse trouve sa place dans une pièce, sans mordre sur le reste, et le confort monte.
## Une caisse près de la porte, et dessus un objet qui dépasse un peu dans le passage : ce qui se pose doit pouvoir y rester.
func _deborder(id: String) -> void:
	var vus := 0
	for pas in 12:
		var ou := Vector3(2.0 + 0.1 * pas, 0, float(c.fiche["milieu"]))
		if not c.tient("caisse", ou, 0.0):
			continue
		var caisse: Dictionary = c.ajouter("caisse", ou, 0.0)
		var dessus: Array = Trouvailles.fiche("caisse")["dessus"]
		for nom: String in Trouvailles.fiches():
			var la := ou + Vector3(-float(dessus[1]), float(dessus[0]), 0)
			if Trouvailles.fiche(nom)["pose"] != "table" or not c.tient(nom, la, 0.0, caisse) or c._tient_seul(nom, la, 0.0, null, {}):
				continue
			var m: Dictionary = c.ajouter(nom, la, 0.0, caisse)
			vus += 1
			_verifier(c.tient("caisse", caisse["ou"], caisse["angle"], null, caisse), "%s : la caisse ne tient plus avec %s dessus" % [id, nom])
			c.oter(m)
		c.oter(caisse)
	print("squats : %s, %d objets qui dépassent" % [id, vus])


func _meubler() -> void:
	for id: String in maisons:
		await _table_rase()
		await _chez(id)
		var vu := 0
		var refus := []
		h.interieurs.occupe = true          # les meubles le poussent : qu'il ne passe pas la porte
		_deborder(id)
		for nom in Trouvailles.fiches():
			joueur.global_position = c.piece.global_position + c.arrivee() + Vector3(0, 0.05, 0)
			(joueur.get("corps_visuel") as Node3D).rotation.y = randf() * TAU
			var m: Dictionary = c.poser_devant(nom)
			if m.is_empty():
				refus.append(nom)
				continue
			_verifier(c.tient(nom, m["ou"], m["angle"], m["sur"], m), "%s : %s ne tient pas là où on l'a posé" % [id, nom])
			_verifier(q.niveau(id) >= vu, "%s : le confort baisse avec %s" % [id, nom])
			vu = q.niveau(id)
			for f in 2:
				await t.get_tree().physics_frame
		h.interieurs.occupe = false
		q.confort_change()
		print("squats : %s, %d meubles, %d points (%s), refusés : %s" % [id, c.meubles.size(), q.points(id), Squats.niveaux()[q.niveau(id)]["nom"], ", ".join(refus)])
		_verifier(c.meubles.size() >= 24, "%s : %d meubles seulement" % [id, c.meubles.size()])
		_verifier(q.niveau(id) >= 3, "%s : la maison pleine n'est que « %s »" % [id, Squats.niveaux()[q.niveau(id)]["nom"]])
		# Il reste un passage de la porte vers le milieu.
		_verifier(c.libre(c.arrivee()), "%s : on ne peut plus entrer" % id)
		# Sauvés, ils reviennent à la même place.
		var avant := JSON.stringify(q.maisons[id]["meubles"] if c.id == "" else (func() -> Array:
			c.ranger()
			return q.maisons[id]["meubles"]).call())
		h.interieurs.sortir_direct(true)
		await _images(3)
		await _chez(id)
		c.ranger()
		_verifier(JSON.stringify(q.maisons[id]["meubles"]) == avant, "%s : les meubles ont bougé tout seuls" % id)
		# L'écran d'aménagement.
		await _amenager(id)
	await _table_rase()


func _amenager(id: String) -> void:
	var a: CanvasLayer = q.amenager
	_verifier(a.ouvrir() and a.ouvert, "%s : l'aménagement ne s'ouvre pas" % id)
	await _images(4)
	_verifier(h.occupe() and h._action == "", "%s : on marche encore pendant qu'on aménage" % id)
	var ecran := t.get_viewport().get_visible_rect().size
	# Toute la pièce est dans la place libre, sous les quatre angles.
	for k in 4:
		var place: Rect2 = a._place()
		for p in c.contour():
			var e: Vector2 = a._camera.unproject_position(c.piece.global_position + Vector3(p.x, 0.0, p.y))
			_verifier(place.grow(8.0).has_point(e), "%s, vue %d : un coin de la pièce sort de l'image (%s)" % [id, a._vue, e])
		a.tourner_la_vue()
		a._cadrer(true)
		await _images(24)
	# Chaque meuble : on le touche, on le tire à l'autre bout, on le lâche. Il est quelque part, et rien ne se mord.
	var combien := c.meubles.size()
	for m in c.meubles.duplicate():
		if m["sur"] != null:
			continue
		a._choisir(m)
		a._saisir(a._camera.unproject_position((m["noeud"] as Node3D).global_position + Vector3(0, 0.2, 0)), m, false)
		a._suivre(Vector2(randf_range(0.15, 0.8) * ecran.x, randf_range(0.2, 0.75) * ecran.y))
		a._lacher()
		_verifier(c.tient(m["nom"], m["ou"], m["angle"], m["sur"], m), "%s : %s, tiré puis lâché, mord sur le reste" % [id, m["nom"]])
		a.tourner()
		_verifier(c.tient(m["nom"], m["ou"], m["angle"], m["sur"], m), "%s : %s, tourné, mord sur le reste" % [id, m["nom"]])
	_verifier(c.meubles.size() == combien, "%s : %d meubles au lieu de %d" % [id, c.meubles.size(), combien])
	# Deux à la remise, puis on en ressort un d'une simple touche.
	var points := q.points(id)
	a._choisir(c.meubles[0])
	a._ranger_le_choisi()
	a._choisir(c.meubles[1])
	a._ranger_le_choisi()
	var range := 0
	for nom in q.remise:
		range += int(q.remise[nom])
	_verifier(range >= 2 and c.meubles.size() == combien - range and q.points(id) < points, "%s : la remise compte %d" % [id, range])
	var nom: String = q.remise.keys()[0]
	# L'étagère : tirer de côté la fait défiler, tirer vers le haut sort l'objet, une simple touche le pose.
	await _images(3)
	var carte := (a._barre.get_child(0) as Control).get_global_rect().get_center()
	a._presser(carte, 0)
	a._bouger(carte + Vector2(-60, 6))
	_verifier(a._defile and not a._glisse, "%s : l'étagère ne défile pas" % id)
	a._relacher()
	_verifier(c.meubles.size() == combien - range and not a._glisse, "%s : l'étagère a lâché un objet en défilant" % id)
	a._presser(carte, 0)
	a._bouger(carte + Vector2(4, -60))
	_verifier(a._glisse and a._neuf, "%s : tiré vers le haut, l'objet ne sort pas" % id)
	a._bouger(carte)
	a._relacher()
	if a._choisi.is_empty() or int(q.remise.get(nom, 0)) > 0:      # pas la place : il est revenu de lui-même
		pass
	else:
		a._ranger_le_choisi()
	await _images(3)
	for b in a._barre.get_children():
		if b.get_meta("objet") == nom:
			carte = (b as Control).get_global_rect().get_center()
	a._presser(carte, 0)
	_verifier(not a._glisse, "%s : l'objet sort avant qu'on ait bougé" % id)
	a._relacher()
	# Dans une pièce comble, il peut ne plus tenir : il retourne alors à la remise, sans se perdre.
	var ressorti := c.meubles.size() == combien - range + 1 and int(q.remise.get(nom, 0)) == 0
	_verifier(ressorti or (c.meubles.size() == combien - range and int(q.remise.get(nom, 0)) == 1 and c.meubles.size() > 25), "%s : %s ne ressort pas de la remise" % [id, nom])
	a.fermer()
	await _images(4)
	_verifier(not a.ouvert and joueur.get("camera").current and not joueur.get("bloque"), "%s : l'aménagement ne rend pas la main" % id)
	for f in 3:
		await t.get_tree().physics_frame
	_verifier(c.libre(joueur.global_position - c.piece.global_position), "%s : le roi est resté dans un meuble" % id)


## Tout ce dont on se sert, une fois ; et la curiosité de chaque maison.
func _vivre() -> void:
	var essayes := {}
	for id: String in maisons:
		await _table_rase()
		await _chez(id)
		# La curiosité.
		s.faim = 20.0
		s.bagarre.dignite = 20.0
		var argent: int = s.argent
		h.bandeau.text = ""
		var k: Array = c.fiche["curio"]
		joueur.global_position = c.piece.global_position + Vector3(k[0], 0.05, k[1])
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-(float(k[2]) - float(k[0])), -(float(k[4]) - float(k[1])))
		await _images(6)
		_verifier(h._action == c.verbe("curio"), "%s : devant la curiosité, « %s »" % [id, h._action])
		_agir()
		await _jusqua(func() -> bool: return not q.occupe(), 20.0)
		await _images(4)
		_verifier(h.bandeau.text == Masures.fiches()[id]["mots"][0] or id == "pyramide", "%s : la curiosité dit « %s »" % [id, h.bandeau.text])
		match id:
			"gare", "cholet":
				_verifier(s.faim > 25.0, "%s ne nourrit pas" % id)
			"pyramide":
				_verifier(s.argent > argent, "la fosse ne rapporte rien")
			"madeleine", "marceau":
				_verifier(s.bagarre.dignite > 30.0, "%s : la dignité ne remonte pas" % id)
		if id in ["gare", "cholet", "pyramide"]:
			argent = s.argent
			var faim: float = s.faim
			_agir()
			await _jusqua(func() -> bool: return not q.occupe(), 20.0)
			_verifier(s.argent == argent and s.faim <= faim + 0.1, "%s : deux fois dans la même journée" % id)
		print("squats : %s, « %s »" % [id, c.verbe("curio")])
		# Quelques meubles, différents d'une maison à l'autre.
		for nom in Trouvailles.fiches():
			if essayes.has(nom) or essayes.size() % 5 == 4 and id != maisons[-1]:
				if not essayes.has(nom):
					essayes[nom] = true
					await _essayer(id, nom)
					break
				continue
			essayes[nom] = true
			await _essayer(id, nom)
	_verifier(maisons.size() < 10 or essayes.size() == Trouvailles.fiches().size(), "%d objets essayés" % essayes.size())
	await _table_rase()


func _essayer(id: String, nom: String) -> void:
	for m in c.meubles.duplicate():
		c.oter(m)
	await t.get_tree().physics_frame
	await t.get_tree().physics_frame
	joueur.global_position = c.piece.global_position + c.arrivee() + Vector3(0, 0.05, 0)
	(joueur.get("corps_visuel") as Node3D).rotation.y = -PI / 2.0
	var m: Dictionary = c.poser_devant(nom)
	_verifier(not m.is_empty(), "%s : %s ne se pose pas dans une pièce vide" % [id, nom])
	if m.is_empty():
		return
	for f in 3:
		await t.get_tree().physics_frame
	# Le roi s'en approche, comme on le ferait, et la touche E parle de cet objet-là.
	var f := Trouvailles.fiche(nom)
	joueur.global_position = c.piece.global_position + c._a_cote(m) + Vector3(0, 0.05, 0)
	if f["pose"] in ["mur", "plafond", "tapis"]:
		var n := (m["noeud"] as Node3D).basis.z
		var devant: Vector3 = m["ou"] + (n * 0.6 if f["pose"] == "mur" else Vector3.ZERO)
		joueur.global_position = c.piece.global_position + Vector3(devant.x, 0.05, devant.z)
	var d: Vector3 = (m["noeud"] as Node3D).global_position - joueur.global_position
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-d.x, -d.z)
	await _images(6)
	# Un tapis déroulé sur une curiosité lui laisse la parole.
	var recouvre: bool = Trouvailles.fiche(nom)["pose"] == "tapis" and h._action == c.verbe("curio")
	_verifier(h._action == c.verbe(m) or recouvre, "%s : à côté, E propose « %s » au lieu de « %s »" % [nom, h._action, c.verbe(m)])
	var energie: float = s.energie
	s.energie = 30.0
	h.bandeau.text = ""
	c.servir(m)
	match String(f["usage"]):
		"dormir":
			await _jusqua(func() -> bool: return not c.occupee(), 40.0)
			_verifier(s.energie > 55.0 and not joueur.get("assis") and joueur.get("camera").current, "%s : après la nuit, énergie %.0f" % [nom, s.energie])
		"coffre":
			await _images(4)
			_verifier(s.ouvert, "%s : le coffre ne s'ouvre pas" % nom)
			s.fermer()
		"asseoir", "baigner", "pedaler":
			await _images(20)
			_verifier(joueur.get("assis"), "%s : le roi reste debout" % nom)
			await _images(6)
			_verifier(h._action == "se lever", "%s : assis, « %s »" % [nom, h._action])
			joueur.call("se_lever")
		"allumer", "regarder", "ecouter", "chauffer":
			await _images(6)
			_verifier(m["allume"], "%s ne s'allume pas" % nom)
			_verifier(not f.has("lampe") or (m["noeud"] as Node3D).has_node("Lampe"), "%s n'éclaire rien" % nom)
			c.basculer(m)
			_verifier(not m["allume"] and not (m["noeud"] as Node3D).has_node("Lampe"), "%s ne s'éteint pas" % nom)
		"cuire":
			s.faim = 20.0
			await _jusqua(func() -> bool: return s.faim > 40.0, 6.0)
			_verifier(s.faim > 40.0, "le réchaud ne nourrit pas")
	await _images(4)
	if f["usage"] != "coffre":
		_verifier(h.bandeau.text in f["mots"], "%s : « %s »" % [nom, h.bandeau.text])
	_verifier(c.libre(joueur.global_position - c.piece.global_position), "%s : le roi finit dans le meuble" % nom)
	s.energie = energie


func _sauvegarde() -> void:
	await _table_rase()
	q.maisons["montee"] = {"vu": 1, "arrachees": 3, "visite": 1, "feu": true, "meubles": [["formica", 4.0, 0.0, 3.0, 0.5, 0, -1], ["champignon", 4.0, 0.755, 3.0, 0.0, 1, 0]], "jours": {"cuisine": [1, 1200]}}
	q.maisons["nord"]["arrachees"] = 1
	q.remise = {"nain": 2}
	q.nuits = 4
	h.trouvailles.connus = {"nain": 3}
	h.trouvailles.laisses = [{"nom": "yucca", "ou": Vector3(300, Relief.hauteur(300, -60), -60), "angle": 0.5, "cle": ""}]
	h.portage.charger("cone")
	var avant := JSON.stringify(q.etat())
	var relu: Dictionary = JSON.parse_string(avant)
	q.charger({})
	_verifier(q.remise.is_empty() and q.ouvertes().is_empty() and h.portage.objet == "" and h.trouvailles.connus.is_empty(), "la table n'est pas rase")
	q.charger(relu)
	_verifier(JSON.stringify(JSON.parse_string(JSON.stringify(q.etat()))) == JSON.stringify(JSON.parse_string(avant)), "la sauvegarde change les squats :\n%s\n%s" % [JSON.stringify(q.etat()), avant])
	_verifier(q.ouvert("montee") and not q.ouvert("nord") and h.portage.objet == "cone" and h.trouvailles.laisses.size() == 1, "les squats ne reviennent pas")
	# Une partie d'avant la v43, ou un objet qui n'existe plus : rien ne casse.
	q.charger({"maisons": {"inconnue": {}, "montee": {"arrachees": 9, "meubles": [["nexistepas", 1, 0, 1, 0, 0, -1]]}}, "remise": {"nexistepas": 1}, "porte": "nexistepas", "rue": {"laisses": [["nexistepas", 0, 0, 0]]}})
	_verifier(q.remise.is_empty() and h.portage.objet == "" and q.points("montee") == 0, "un objet inconnu a été gardé")
	h.interieurs.entrer_direct("squat_montee")
	await _images(3)
	_verifier(c.meubles.is_empty(), "un meuble inconnu est dans la pièce")
	await _table_rase()
