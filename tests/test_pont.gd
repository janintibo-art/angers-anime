extends "res://tests/test_gens.gd"
## Tests de la quête 8, « La traversée des pigeons syndiqués » (v60) : chaque réplique a sa voix, le pont se ferme et se rouvre, les bus et
## les passants font le tour, la table se règle (et se rate), le concours aussi, les trois voies mènent à la signature, la haie d'honneur
## s'ouvre, une partie reprise à n'importe quelle étape retrouve le piquet, et l'affaire finie le pont garde l'accord.
## Appelé par test_auto.gd avec --pont-seul ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=donnees,pont,route,table,concours,quete,tribunal,estrade,reprise,apres : seulement celles-là.

const Interieurs := preload("res://scripts/interieurs.gd")
const Piquet := preload("res://scripts/piquet.gd")
const Table := preload("res://scripts/table_syndicat.gd")
const Roucoulade := preload("res://scripts/roucoulade.gd")
const ETAPES := ["pont", "president", "besoins", "accord_syndicat", "signer", "traverser", "adresse"]
const DELEGUES := ["ventre_creux", "plumeau", "goutte_d_or"]
const PARLEURS := ["Président Jabot", "Ventre-Creux", "Dame Plumeau", "Père Goutte-d'Or", "La Roucoulante", "Rafale", "Juge Hulotte", "Maître Ricane", "René", "Pixel"]
## Où l'on se poste pour parler à chacun (repère du pont).
const POSTES := {"pixel_pont": Vector2(9.6, 2.4), "jabot": Vector2(34.4, 3.9), "ventre_creux": Vector2(34.6, -4.6), "plumeau": Vector2(49.4, 2.5),
		"goutte_d_or": Vector2(81.6, 5.0), "table_greve": Vector2(65.0, 3.4), "roucoulante": Vector2(93.8, -4.3), "hulotte": Vector2(65.2, -1.6),
		"ricane": Vector2(62.4, -2.3), "rafale": Vector2(107.6, 4.6)}

var piquet: Node


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	r = h.rumeur
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	piquet = h.piquet
	seed(1789)
	Interieurs.desactive = false
	var parties := {"donnees": _donnees, "pont": _pont, "route": _route, "table": _table, "concours": _concours, "quete": _quete,
			"tribunal": _tribunal, "estrade": _estrade, "reprise": _reprise, "apres": _apres}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			_table_rase()
			_a_l_etape("pont")
			await (parties[nom] as Callable).call()
			piquet.fermer()
			print("pont : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

## La partie en est là : tout ce qui vient avant est fait, le reste non.
func _a_l_etape(etape: String) -> void:
	piquet.fermer()
	for cle: String in h.faits.keys():
		if cle.begins_with("Q08."):
			h.faits.erase(cle)
	for d: String in h.drapeaux.keys():
		if d.begins_with("voie_") or d.begins_with("accord_"):
			h.drapeaux.erase(d)
	for o in ["sceau_identite", "sceau_parole", "sceau_memoire", "sceau_rythme"]:
		h.objets[o] = true
	h.objets.erase("alliance_pigeons")
	h.quetes = {"Q01": "finie", "Q02": "finie", "Q03": "finie", "Q04": "finie", "Q05": "finie", "Q06": "finie", "Q07": "finie", "Q08": "active"}
	h.entendus = {}
	Repliques.servies.erase("dialogues")
	for o: Dictionary in h._quete("Q08")["objectifs"]:
		if o["id"] == etape:
			break
		h.faits["Q08." + o["id"]] = true
		if o["id"] == "besoins":
			for d in DELEGUES:
				h.faits["Q08.besoins." + d] = true
	if ETAPES.find(etape) > ETAPES.find("accord_syndicat") or etape == "fini":
		piquet._noter_l_accord(1, 1, 1)
	if etape == "fini":
		h.quetes["Q08"] = "finie"
		h.quetes["Q09"] = "active"
		h.objets["alliance_pigeons"] = true
	piquet._tour = 0.0
	h._rafraichir()


func _etape() -> String:
	return String(h.objectif_courant("Q08").get("id", ""))


func _attendre_que(vrai: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if vrai.call():
			return true
		await t.get_tree().physics_frame
	return vrai.call()


func _au_pont(p: Vector2) -> void:
	if h.interieurs.dedans != "":
		h.interieurs.sortir_direct(true)
		await _images(6)
	joueur.global_position = Piquet.sur_le_pont(p, 0.1)
	joueur.velocity = Vector3.ZERO
	if joueur.batir.is_valid():
		joueur.batir.call(joueur.global_position)
	await _images(40)


func _se_poster(id: String) -> void:
	await _au_pont(POSTES[id])
	var d: Vector3 = h.pnj[id].global_position - joueur.global_position
	joueur.lacet = atan2(-d.x, -d.z)
	await _images(20)


func _parler(id: String, reponses: Variant = 0) -> void:
	t._verifier(h.parler(id), "%s ne répond pas" % id)
	await _derouler(reponses)
	await _images(6)


## Mène la conversation jusqu'au bout ; un choix qui n'est plus là devient le dernier de la liste.
func _derouler(reponses: Variant = 0) -> void:
	var liste: Array = reponses if reponses is Array else [reponses]
	var rang := 0
	for garde in 90:
		if not h.dialogue.ouvert:
			break
		if h.dialogue.a_des_choix():
			var combien: int = h.dialogue._choix_de(h.dialogue.noeuds[h.dialogue.courant]).size()
			h.dialogue.choisir(mini(int(liste[mini(rang, liste.size() - 1)]), combien - 1))
			rang += 1
		else:
			h.dialogue.avancer(true)
		await t.get_tree().process_frame
	t._verifier(not h.dialogue.ouvert, "une conversation ne se termine pas")


## Il marche d'un point à l'autre, comme au clavier. Faux s'il reste coincé en route.
func _marcher(vers: Array) -> bool:
	for p: Vector2 in vers:
		var but := Piquet.sur_le_pont(p)
		var loin := joueur.global_position.distance_to(but)
		Input.action_press(&"avant")
		var arrive := false
		for f in int((loin / 1.6 + 3.0) * 60.0):
			var d := but - joueur.global_position
			d.y = 0.0
			if d.length() < 0.7:
				arrive = true
				break
			joueur.lacet = atan2(-d.x, -d.z)
			await t.get_tree().physics_frame
		Input.action_release(&"avant")
		if not arrive:
			return false
	return true


## Chante juste les trois manches.
func _chanter() -> void:
	var c: Roucoulade = piquet.roucoulade
	for manche in 3:
		t._verifier(await _attendre_que(func() -> bool: return c.moment == "repete", 25.0), "manche %d : elle ne finit pas sa phrase (%s)" % [manche + 1, c.moment])
		for k: int in c.phrase.duplicate():
			c.repondre(k)
			await _images(3)
		t._verifier(c.moment == "bravo", "manche %d : juste, et pas de bravo (%s)" % [manche + 1, c.moment])
		c.continuer()
		await _images(4)


# --- Les textes et les voix -------------------------------------------------------------------

func _donnees() -> void:
	var dites := {}
	var vus := {}
	for id: String in h.donnees["pnj"]:
		if Piquet.GENS.has(id):
			for d: Dictionary in h.donnees["pnj"][id]["dialogues"]:
				vus[d["dialogue"]] = true
	for id: String in ["roucoulante_bis", "pixel_q09"]:
		vus[id] = true
	for id: String in vus:
		t._verifier(h.donnees["dialogues"].has(id), "le dialogue %s n'existe pas" % id)
		for n: Dictionary in (h.donnees["dialogues"][id]["noeuds"] as Dictionary).values():
			for texte: String in [n["texte"]] + n.get("autres", []):
				dites[[n["qui"], texte]] = id
			t._verifier(n.get("mine", "") == "" or Perso.HUMEURS.has(n["mine"]), "%s : mine inconnue, %s" % [id, n.get("mine", "")])
			for c: Dictionary in n.get("choix", []):
				t._verifier(String(c["texte"]).length() <= 84, "%s : choix trop long, « %s »" % [id, c["texte"]])
	for id: String in Piquet.GENS:
		for b: Dictionary in h.donnees["bavardages"].get(id, []):
			for l: Array in b["lignes"]:
				dites[[l[0], l[1]]] = "bavardages"
	var bandeaux: Array = Piquet.DIRES.values() + Piquet.RIEN_ENCORE + [Piquet.SAC_PLEIN, Roucoulade.AIDE] + Roucoulade.ERREURS + Roucoulade.BRAVOS
	for c: Array in Piquet.COLIS:
		bandeaux.append(c[1])
		t._verifier(s.objets.has(c[0]) if "objets" in s else true, "colis inconnu : %s" % c[0])
	for texte: String in bandeaux:
		var m := texte.trim_suffix(" »").split(" : « ")
		t._verifier(m.size() == 2, "« %s » ne dit pas qui parle" % texte)
		dites[[m[0], m[1]]] = "cris"
		t._verifier(texte.length() <= 178, "trop long pour le bandeau : « %s »" % texte)
	var qui_parle := {}
	for d: Array in dites:
		qui_parle[d[0]] = int(qui_parle.get(d[0], 0)) + 1
		t._verifier(not String(d[1]).contains("—") and not String(d[1]).contains("–"), "%s : tiret long dans « %s »" % [dites[d], d[1]])
		t._verifier(d[1] == "…" or ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte(d[0], d[1])), "%s : pas de voix pour %s, « %s »" % [dites[d], d[0], d[1]])
	for qui in PARLEURS:
		t._verifier(qui_parle.has(qui), "%s ne dit rien" % qui)
	t._verifier(dites.size() >= 150, "il n'y a que %d répliques" % dites.size())
	print("  %d répliques : %s" % [dites.size(), qui_parle])
	# Les deux phrases que le scénario veut.
	t._verifier(dites.has(["René", "J'espère bien qu'on ne parle pas de ceux sur mes épaules."]), "le roi ne répond pas sur ses privilèges")
	t._verifier((r.textes["nouvelles"] as Dictionary).has("syndicat"), "la ville ne sait pas parler de l'accord")
	var parlent := (r.cerveaux.values() as Array).filter(func(c: RefCounted) -> bool: return ((c.fiche["dit"] as Dictionary).get("faits", {}) as Dictionary).has("syndicat"))
	t._verifier(parlent.size() >= 40, "seulement %d habitants parlent de l'accord" % parlent.size())
	for bruit in ["airs/syndicat_haie", "envol", "maillet", "roucoule_0", "roucoule_1", "roucoule_2", "roucoule_3"]:
		t._verifier(ResourceLoader.exists("res://sons/%s.ogg" % bruit), "il manque le bruit %s" % bruit)
	t._verifier(FileAccess.get_file_as_string("res://interface/objets.json").contains("alliance_pigeons"), "l'alliance n'a pas son dessin")
	# Six arrangements conviennent sur vingt-sept, et chaque refus dit à qui il déplaît.
	var bons := 0
	for k in 27:
		var c := [k / 9, (k / 3) % 3, k % 3]
		if Table.convient(c):
			bons += 1
		else:
			t._verifier(Table.avis(c).any(func(a: Array) -> bool: return not a[0]), "%s : refusé sans que personne se plaigne" % [c])
	t._verifier(bons == 6, "%d arrangements conviennent, il en faut six" % bons)


# --- Le pont --------------------------------------------------------------------------------------------

func _pont() -> void:
	# Avant la quête, le pont est comme les autres.
	h.quetes.erase("Q08")
	await _au_pont(Vector2(12, 0))
	t._verifier(not h.pnj["jabot"].visible and (piquet._lieu == null or not piquet._lieu.visible), "le piquet est là avant la quête")
	_a_l_etape("pont")
	await _images(40)
	t._verifier(piquet.ferme and piquet._lieu.visible and piquet._de_greve.visible, "la quête commencée, le pont n'est pas occupé")
	t._verifier(piquet.nuee.pigeons.size() >= 30, "il n'y a que %d pigeons" % piquet.nuee.pigeons.size())
	for id: String in POSTES:
		t._verifier(h.pnj[id].visible == (id != "table_greve"), "%s : %s" % [id, "absent" if id != "table_greve" else "la table s'offre trop tôt"])
	# On traverse à pied, d'un délégué à l'autre, sans se cogner.
	t._verifier(await _marcher([Vector2(20, 0), Vector2(29, 0), POSTES["jabot"], POSTES["ventre_creux"], POSTES["plumeau"], Vector2(58, 0), POSTES["hulotte"], POSTES["table_greve"],
			Vector2(74, 1), POSTES["goutte_d_or"], Vector2(88, 0), POSTES["roucoulante"], Vector2(100, 0), Vector2(107, 0), POSTES["rafale"]]),
			"on reste coincé sur le pont (%s)" % Piquet.compte_sur_le_pont(joueur.global_position))
	# La barricade arrête : on n'entre que par le passage.
	await _au_pont(Vector2(20, -4.6))
	t._verifier(not await _marcher([Vector2(32, -4.6)]), "on traverse les cageots")
	# Les pigeons s'écartent devant le roi.
	await _au_pont(Vector2(58, 0))
	var pres: Array = piquet.nuee.pigeons.filter(func(p: RefCounted) -> bool:
		return p.vol < 0.0 and piquet.nuee.to_global(p.ici).distance_to(joueur.global_position) < 0.8)
	t._verifier(pres.is_empty(), "%d pigeons restent dans ses pieds" % pres.size())


## Les voitures, les bus et les passants font le tour ; tout revient ensuite.
func _route() -> void:
	await _au_pont(Vector2(15, 0))
	await _attendre_que(func() -> bool: return piquet.ferme, 3.0)
	for rue in Piquet.RUES:
		t._verifier(Reseau.est_fermee(rue), "la rue %d reste ouverte" % rue)
	await _images(300)
	for f in 30:
		await _images(20)
		for m in vie.mobiles:
			if m.sorte in ["voiture", "bus"] and m.noeud != null and m.noeud.visible:
				var ou := Piquet.compte_sur_le_pont(m.noeud.global_position)
				t._verifier(not (ou.x > 27.0 and ou.x < 103.0 and absf(ou.y) < 5.0), "un %s roule sur le pont occupé (%s)" % [m.sorte, ou])
	# L'accord signé, la route rouvre quand le roi s'éloigne.
	_a_l_etape("fini")
	await _images(60)
	t._verifier(piquet.ferme, "la barricade s'évapore sous les yeux du roi")
	joueur.global_position = Relief.au_sol(Vector3(100, 0, -60), 0.1)
	await _images(60)
	t._verifier(not piquet.ferme and not Reseau.est_fermee(481), "l'affaire finie, le pont reste fermé")


# --- Les jeux -------------------------------------------------------------------------------------------

func _table() -> void:
	_a_l_etape("accord_syndicat")
	await _se_poster("table_greve")
	t._verifier(h.proche == "table_greve", "devant la table, le bouton vise « %s »" % h.proche)
	h.agir()
	await _images(6)
	var j: Table = piquet.table
	t._verifier(j.ouverte and h.occupe(), "la table ne s'ouvre pas")
	j.proposer()
	t._verifier(j.essais == 0, "on propose sans rien avoir choisi")
	for k in 3:
		j.choisir(k, 0)
	j.proposer()
	t._verifier(j.ouverte and _etape() == "accord_syndicat" and j.juges == [true, true, true], "ce qu'ils ont crié leur convient ?")
	j.choisir(0, 1)
	t._verifier(j.juges == [false, true, true], "changer une proposition efface l'avis des autres")
	# On remet à plus tard, on revient.
	piquet.fermer()
	await _images(6)
	t._verifier(not h.occupe() and not joueur.bloque, "la table fermée, le roi reste figé")
	h.parler("table_greve")
	await _images(4)
	for k in 3:
		j.choisir(k, [2, 2, 1][k])
	j.proposer()
	t._verifier(j._adopte, "un bon arrangement est refusé")
	j.proposer()
	await _images(10)
	t._verifier(not j.ouverte and _etape() == "signer", "adopté, et rien ne suit (%s)" % _etape())
	t._verifier([piquet._accord("pain"), piquet._accord("miettes"), piquet._accord("banc")] == [2, 2, 1], "l'accord noté n'est pas celui de la table")


func _concours() -> void:
	_a_l_etape("accord_syndicat")
	await _se_poster("roucoulante")
	t._verifier(h.proche == "roucoulante", "devant l'estrade, le bouton vise « %s »" % h.proche)
	await _parler("roucoulante", 0)
	var c: Roucoulade = piquet.roucoulade
	t._verifier(c.ouverte and joueur.bloque, "le concours ne s'ouvre pas")
	c.repondre(2)
	t._verifier(c.erreurs == 0, "on peut répondre pendant qu'elle chante")
	for k in 2:
		await _attendre_que(func() -> bool: return c.moment == "repete", 20.0)
		c.repondre((int(c.phrase[0]) + 1) % 4)
		t._verifier(c.erreurs == k + 1 and c.moment == "ecoute", "une fausse note ne se rattrape pas")
	t._verifier(c._aide, "deux erreurs, et la phrase ne s'écrit pas")
	await _chanter()
	await _images(10)
	t._verifier(not c.ouverte and _etape() == "signer", "le concours gagné ne mène à rien (%s)" % _etape())


# --- Les trois voies --------------------------------------------------------------------------------------

func _jusqu_a_la_table() -> void:
	await _se_poster("pixel_pont")
	t._verifier(h.proche == "pixel_pont", "à l'entrée du pont, le bouton vise « %s »" % h.proche)
	await _parler("pixel_pont")
	t._verifier(_etape() == "president", "Pixel n'avoue rien (%s)" % _etape())
	await _se_poster("jabot")
	t._verifier(h.proche == "jabot", "devant la tribune, le bouton vise « %s »" % h.proche)
	await _parler("jabot")
	for id: String in DELEGUES:
		t._verifier(_etape() == "besoins", "on n'écoute que %s" % id)
		await _se_poster(id)
		t._verifier(h.proche == id, "devant %s, le bouton vise « %s »" % [id, h.proche])
		await _parler(id, DELEGUES.find(id))
	t._verifier(_etape() == "accord_syndicat", "les trois écoutés, on n'avance pas (%s)" % _etape())


func _signer_et_traverser() -> void:
	t._verifier(_etape() == "signer", "pas d'accord à signer (%s)" % _etape())
	await _se_poster("jabot")
	await _parler("jabot", 2)
	t._verifier(_etape() == "traverser" and h.objets.has("alliance_pigeons"), "signé, et rien ne suit (%s)" % _etape())
	await _images(60)
	t._verifier(piquet._haie and piquet._air.playing, "pas de haie d'honneur")
	var en_vol: int = piquet.nuee.pigeons.filter(func(p: RefCounted) -> bool: return p.vol >= 0.0).size()
	t._verifier(en_vol > 10, "seulement %d pigeons en l'air" % en_vol)
	await _au_pont(Vector2(94, 0))
	t._verifier(await _marcher([Vector2(100, 0), Vector2(107, 0), Vector2(113, 0)]), "on n'arrive pas au bout du pont")
	await _images(40)
	t._verifier(_etape() == "adresse" and not piquet._haie, "le pont passé, on n'avance pas (%s)" % _etape())
	await _se_poster("rafale")
	t._verifier(h.proche == "rafale", "devant Rafale, le bouton vise « %s »" % h.proche)
	await _parler("rafale")
	t._verifier(h.quetes["Q08"] == "finie" and h.quetes.get("Q09", "") == "active", "la quête 8 ne finit pas, ou la 9 ne s'ouvre pas")
	t._verifier(r.nouvelles.has("syndicat") if "nouvelles" in r else true, "la ville n'en sait rien")


## La voie de la table, choisie auprès du président : la carte ne montre plus qu'elle.
func _quete() -> void:
	await _jusqu_a_la_table()
	t._verifier(h.cibles().size() == 3, "la carte devrait montrer les trois voies (%s)" % [h.cibles()])
	await _se_poster("jabot")
	await _parler("jabot", 0)
	await _images(40)
	t._verifier(h.cibles().size() == 1, "une voie choisie, la carte montre %s" % [h.cibles()])
	h.drapeaux.erase("voie_roucoulante")
	h.parler("table_greve")
	await _images(4)
	for k in 3:
		piquet.table.choisir(k, 1)
	piquet.table.proposer()
	piquet.table.proposer()
	await _images(10)
	await _signer_et_traverser()


func _tribunal() -> void:
	_a_l_etape("accord_syndicat")
	await _se_poster("ricane")
	t._verifier(h.proche in ["ricane", "hulotte"], "devant le tribunal, le bouton vise « %s »" % h.proche)
	await _parler("ricane")
	if _etape() == "accord_syndicat":
		await _se_poster("hulotte")
		await _parler("hulotte", [0, 1, 0, 2, 0, 1, 2, 0])
	await _images(10)
	await _signer_et_traverser()


func _estrade() -> void:
	_a_l_etape("accord_syndicat")
	await _se_poster("roucoulante")
	await _parler("roucoulante", 0)
	await _chanter()
	await _images(10)
	await _signer_et_traverser()


# --- Une partie reprise n'importe où -------------------------------------------------------------------

func _reprise() -> void:
	for etape: String in ETAPES:
		_a_l_etape(etape)
		h.sauvegarder()
		await _au_pont(Vector2(50, 0))
		t._verifier(_etape() == etape, "reprise à « %s », on se retrouve à « %s »" % [etape, _etape()])
		t._verifier(piquet.ferme and h.pnj["jabot"].visible, "%s : le piquet a disparu" % etape)
		t._verifier(h.pnj["table_greve"].visible == (etape == "accord_syndicat"), "%s : la table" % etape)
		t._verifier(piquet._haie == (etape == "traverser"), "%s : la haie d'honneur" % etape)
		t._verifier((piquet._accord("pain") >= 0) == (ETAPES.find(etape) > 3), "%s : l'accord posé" % etape)
		for id: String in h.cibles():
			t._verifier(h.pnj[id].visible if h.pnj.has(id) else h.lieux.has(id), "%s : la carte envoie vers %s, invisible" % [etape, id])


# --- Après -----------------------------------------------------------------------------------------------

func _apres() -> void:
	_a_l_etape("fini")
	joueur.global_position = Relief.au_sol(Vector3(100, 0, -60), 0.1)
	await _images(60)
	await _au_pont(Vector2(50, 0))
	t._verifier(not piquet._de_greve.visible and piquet._pain.get_child_count() >= 5, "l'accord ne se voit pas sur le pont")
	t._verifier(not h.pnj["pixel_pont"].visible and h.pnj["goutte_d_or"].visible, "qui est encore là ?")
	t._verifier(piquet.nuee.pigeons.size() < 30, "ils sont restés %d" % piquet.nuee.pigeons.size())
	# Chacun raconte une chose différente à chaque fois, puis se tait.
	for id: String in ["jabot", "ventre_creux", "plumeau", "goutte_d_or", "ricane"]:
		await _se_poster(id)
		var dits_ := {}
		for k in 8:
			h.parler(id)
			if not h.dialogue.ouvert:
				break
			var texte: String = h.dialogue.noeuds[h.dialogue.courant]["texte"]
			t._verifier(not dits_.has(texte), "%s redit « %s »" % [id, texte])
			dits_[texte] = true
			await _derouler(0)
		t._verifier(dits_.size() >= 2, "%s n'a que %d choses à dire" % [id, dits_.size()])
	# La revanche.
	await _se_poster("roucoulante")
	await _parler("roucoulante", 0)
	if not piquet.roucoulade.ouverte:
		await _parler("roucoulante", 0)
	t._verifier(piquet.roucoulade.ouverte, "elle refuse la revanche")
	await _chanter()
	await _images(6)
	t._verifier(not piquet.roucoulade.ouverte and h.quetes["Q08"] == "finie", "la revanche ne se finit pas")
	# Rafale : un colis, puis de la patience.
	await _se_poster("rafale")
	await _parler("rafale", 0)
	piquet._colis = 0.0
	h.parler("rafale")
	await _images(4)
	t._verifier(piquet._colis > 500.0 and not h.dialogue.ouvert, "Rafale n'apporte rien")
