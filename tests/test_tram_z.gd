extends "res://tests/test_gens.gd"
## Tests de la quête 7, « Le tram qui refuse de travailler » (v59) : chaque réplique a sa voix, la rame vient à quai la nuit et retient les
## vrais trams, la cabine se traverse à pied, le pupitre se règle (et se rate), les siècles défilent dans l'ordre ou plus vite, une partie
## reprise à n'importe quelle étape retrouve la rame, et l'affaire finie on se promène.
## Appelé par test_auto.gd avec --tram-z-seul ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=donnees,quai,cabine,pupitre,quete,presser,reprise,apres : seulement celles-là.

const Interieurs := preload("res://scripts/interieurs.gd")
const LigneZ := preload("res://scripts/ligne_z.gd")
const Pupitre := preload("res://scripts/pupitre_z.gd")
const Voyage := preload("res://scripts/voyage_z.gd")
const ETAPES := ["mina", "attendre", "composter", "monter", "negocier", "console_validee", "voyage", "terminus", "descendre"]
const PARLEURS := ["Mina Moteur", "Tram Z", "René", "Pixel"]
## Où l'on se poste pour toucher chaque chose : dans la cabine, puis sur le quai (repère de la station).
const POSTES := {"mina_bord": Vector2(9.6, 1.5), "voix_tram_z": Vector2(10.6, 2.2), "pupitre_z": Vector2(12.0, 1.7)}
const AU_QUAI := {"mina": Vector2(7.2, 5.2), "composteur_z": Vector2(5.4, 5.0), "porte_tram_z": Vector2(3.0, 3.6)}

var ligne: Node


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	r = h.rumeur
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	ligne = h.ligne_z
	seed(1456)
	Interieurs.desactive = false          # les portes prennent le roi, comme dans le jeu
	var parties := {"donnees": _donnees, "quai": _quai, "cabine": _cabine, "pupitre": _pupitre, "quete": _quete, "presser": _presser,
			"reprise": _reprise, "apres": _apres}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			_table_rase()
			_a_l_etape("mina")
			await (parties[nom] as Callable).call()
			if h.interieurs.dedans != "":
				h.interieurs.sortir_direct(true)
				await _images(10)
			print("tram_z : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

## La partie en est là : tout ce qui vient avant est fait, le reste non.
func _a_l_etape(etape: String, ambiance := 0) -> void:
	for cle: String in h.faits.keys():
		if cle.begins_with("Q07."):
			h.faits.erase(cle)
	for d in ["z_ritournelle", "z_depart"]:
		h.drapeaux.erase(d)
	for o in ["sceau_rythme", "ticket_composte"]:
		h.objets.erase(o)
	for o in ["sceau_identite", "sceau_parole", "sceau_memoire", "ticket_vierge"]:
		h.objets[o] = true
	h.quetes = {"Q01": "finie", "Q02": "finie", "Q03": "finie", "Q04": "finie", "Q05": "finie", "Q06": "finie", "Q07": "active"}
	h.entendus = {}
	Repliques.servies.erase("dialogues")
	for o: Dictionary in h._quete("Q07")["objectifs"]:
		if o["id"] == etape:
			break
		h.faits["Q07." + o["id"]] = true
	if etape == "fini":
		h.quetes["Q07"] = "finie"
		h.quetes["Q08"] = "active"
		h.objets.erase("ticket_vierge")
		h.objets["sceau_rythme"] = true
		h.objets["ticket_composte"] = true
	h.maison.changer_l_heure(ambiance)
	if _rame():
		_rame().effacer()
	ligne._essais = 0.0
	h._rafraichir()


func _rame() -> Node3D:
	return t.principal.get_node_or_null("TramZ")


func _attendre_que(vrai: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if vrai.call():
			return true
		await t.get_tree().physics_frame
	return vrai.call()


func _etape() -> String:
	return String(h.objectif_courant("Q07").get("id", ""))


func _au_quai(p := Vector2(6.0, 6.5)) -> void:
	if h.interieurs.dedans != "":
		h.interieurs.sortir_direct(true)
		await _images(6)
	joueur.global_position = LigneZ.au_quai(p) + Vector3(0, 0.1, 0)
	joueur.velocity = Vector3.ZERO
	await _images(30)


func _a_bord() -> void:
	if h.interieurs.dedans != "tram_z":
		await _au_quai()
		h.interieurs.entrer_direct("tram_z")
	await _images(30)


func _salle(p: Vector2, y := 0.05) -> Vector3:
	return (h.interieurs.pieces["tram_z"] as Node3D).to_global(Vector3(p.x, y, p.y))


## Le roi se poste là, tourné vers la chose.
func _se_poster(id: String) -> void:
	joueur.global_position = _salle(POSTES[id]) if POSTES.has(id) else LigneZ.au_quai(AU_QUAI[id]) + Vector3(0, 0.1, 0)
	joueur.velocity = Vector3.ZERO
	var d: Vector3 = h.pnj[id].global_position - joueur.global_position
	joueur.lacet = atan2(-d.x, -d.z)
	await _images(30)


func _parler(id: String, reponses: Variant = 0) -> void:
	t._verifier(h.parler(id), "%s ne répond pas" % id)
	await _derouler(reponses)
	await _images(4)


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
func _marcher(vers: Array[Vector3]) -> bool:
	for but in vers:
		var loin := joueur.global_position.distance_to(but)
		Input.action_press(&"avant")
		var arrive := false
		for f in int((loin / 1.6 + 3.0) * 60.0):
			var d := but - joueur.global_position
			d.y = 0.0
			if d.length() < 0.6:
				arrive = true
				break
			joueur.lacet = atan2(-d.x, -d.z)
			await t.get_tree().physics_frame
		Input.action_release(&"avant")
		if not arrive:
			return false
	return true


func _regler_l_annee(annee: String) -> void:
	var p: Pupitre = ligne.pupitre
	for k in 4:
		for garde in 12:
			if p.annee()[k] == annee[k]:
				break
			p.tourner(k, 1)


# --- Les textes et les voix -------------------------------------------------------------------

func _donnees() -> void:
	var dites := {}
	for id: String in h.donnees["dialogues"]:
		if not (id.begins_with("mina_") or id.begins_with("tram_") or id in ["pixel_q07", "pixel_q08"]):
			continue
		for n: Dictionary in (h.donnees["dialogues"][id]["noeuds"] as Dictionary).values():
			for texte: String in [n["texte"]] + n.get("autres", []):
				dites[[n["qui"], texte]] = id
			t._verifier(n.get("mine", "") == "" or Perso.HUMEURS.has(n["mine"]), "%s : mine inconnue, %s" % [id, n.get("mine", "")])
			for c: Dictionary in n.get("choix", []):
				t._verifier(String(c["texte"]).length() <= 84, "%s : choix trop long, « %s »" % [id, c["texte"]])
	for b: Dictionary in h.donnees["bavardages"]["mina"]:
		for l: Array in b["lignes"]:
			dites[[l[0], l[1]]] = "bavardages"
	for texte: String in LigneZ.DIRES.values() + LigneZ.REMONTER + LigneZ.PAS_TOUCHE:
		var m := texte.trim_suffix(" »").split(" : « ")
		t._verifier(m.size() == 2, "« %s » ne dit pas qui parle" % texte)
		dites[[m[0], m[1]]] = "cris"
		t._verifier(texte.length() <= 178, "trop long pour le bandeau : « %s »" % texte)
	t._verifier(dites.size() >= 100, "il n'y a que %d répliques" % dites.size())
	var qui_parle := {}
	for d: Array in dites:
		qui_parle[d[0]] = int(qui_parle.get(d[0], 0)) + 1
		t._verifier(not String(d[1]).contains("—") and not String(d[1]).contains("–"), "%s : tiret long dans « %s »" % [dites[d], d[1]])
		t._verifier(d[1] == "…" or ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte(d[0], d[1])), "%s : pas de voix pour %s, « %s »" % [dites[d], d[0], d[1]])
	for qui in PARLEURS:
		t._verifier(qui_parle.has(qui), "%s ne dit rien" % qui)
	print("  %d répliques : %s" % [dites.size(), qui_parle])
	# Les deux phrases que le scénario veut.
	t._verifier(dites.has(["Tram Z", "Prochain arrêt : 1472. Correspondance avec votre crise existentielle."]), "le tram n'annonce pas 1472")
	t._verifier((r.textes["nouvelles"] as Dictionary).has("tram_z"), "la ville ne sait pas parler du Tram Z")
	var parlent := (r.cerveaux.values() as Array).filter(func(c: RefCounted) -> bool: return ((c.fiche["dit"] as Dictionary).get("faits", {}) as Dictionary).has("tram_z"))
	t._verifier(parlent.size() >= 40, "seulement %d habitants parlent du Tram Z" % parlent.size())
	for air in ["z_1", "z_2", "z_3", "z_4", "z_ritournelle", "z_depart", "z_voyage"]:
		t._verifier(ResourceLoader.exists("res://sons/airs/%s.ogg" % air), "il manque l'air %s" % air)
	for bruit in ["tram_z_roule", "composteur", "tram_z_porte", "tram_z_frein", "tram_z_bougon"]:
		t._verifier(ResourceLoader.exists("res://sons/%s.ogg" % bruit), "il manque le bruit %s" % bruit)
	var objets := FileAccess.get_file_as_string("res://interface/objets.json")
	t._verifier(objets.contains("sceau_rythme") and objets.contains("ticket_composte"), "les deux objets n'ont pas leur dessin")


# --- Le quai -----------------------------------------------------------------------------------------

func _quai() -> void:
	# Avant la quête, la station est comme les autres.
	h.quetes.erase("Q07")
	await _au_quai()
	t._verifier(not h.pnj["mina"].visible and not h.pnj["porte_tram_z"].visible, "Mina est là avant qu'on la cherche")
	_a_l_etape("mina")
	await _images(40)
	t._verifier(h.pnj["mina"].visible and not h.pnj["porte_tram_z"].visible, "la quête commencée, Mina n'est pas sur le quai")
	# On va de l'un à l'autre à pied, sans se cogner dans un poteau.
	await _au_quai(Vector2(13.0, 6.5))
	t._verifier(await _marcher([LigneZ.au_quai(AU_QUAI["mina"])]), "on n'arrive pas jusqu'à Mina (%s)" % joueur.global_position)
	await _se_poster("mina")
	t._verifier(h.proche == "mina", "à côté de Mina, le bouton vise « %s »" % h.proche)
	await _parler("mina")
	t._verifier(_etape() == "attendre", "Mina n'explique rien (%s)" % _etape())
	# De jour, il ne vient pas.
	await _images(120)
	t._verifier(not _rame().a_quai, "le Tram Z vient en plein jour")
	h.maison.changer_l_heure(2)
	t._verifier(await _attendre_que(func() -> bool: return _rame().a_quai, 45.0), "la nuit, le Tram Z ne s'arrête pas")
	t._verifier(_etape() == "composter", "la rame à quai, on attend encore (%s)" % _etape())
	var ou: Array = _rame()._chemin.a(_rame()._d)
	var d := Vector2(ou[0].x - LigneZ.RAILS.x, ou[0].z - LigneZ.RAILS.y).length()
	t._verifier(d < 3.0, "elle s'arrête à %.0f m de la station" % d)
	await _images(40)
	t._verifier(h.pnj["porte_tram_z"].visible, "elle est à quai, et sa porte n'y est pas")
	# Les vraies rames attendent derrière.
	for f in 40:
		await _images(15)
		for m in vie.mobiles:
			if m.sorte == "tram" and m.chemin == _rame()._chemin and m != vie.a_bord:
				t._verifier(absf(m.d - _rame()._but) > 8.0, "une vraie rame traverse le Tram Z")
	# Sans billet, on ne monte pas.
	await _se_poster("porte_tram_z")
	t._verifier(h.proche == "porte_tram_z", "devant la porte, le bouton vise « %s »" % h.proche)
	h.parler("porte_tram_z")
	await _images(60)
	t._verifier(h.interieurs.dedans == "", "on monte sans composter")
	t._verifier(await _marcher([LigneZ.au_quai(AU_QUAI["composteur_z"])]), "on n'arrive pas jusqu'au composteur (%s)" % joueur.global_position)
	await _se_poster("composteur_z")
	t._verifier(h.proche == "composteur_z", "devant le composteur, le bouton vise « %s »" % h.proche)
	h.parler("composteur_z")
	t._verifier(_etape() == "monter", "le billet n'est pas composté (%s)" % _etape())
	# On repart se promener : elle attend, on ne l'attend pas deux fois.
	await _au_quai(Vector2(6.0, 40.0))
	await _au_quai()
	t._verifier(await _attendre_que(func() -> bool: return _rame().a_quai, 45.0), "partie, la rame ne revient pas")
	await _se_poster("porte_tram_z")
	h.parler("porte_tram_z")
	t._verifier(await _attendre_que(func() -> bool: return h.interieurs.dedans == "tram_z" and not h.interieurs.occupe, 8.0), "on ne monte pas à bord")
	t._verifier(_etape() == "negocier", "monté, l'étape reste « %s »" % _etape())


# --- La cabine, à pied -----------------------------------------------------------------------------------

func _cabine() -> void:
	_a_l_etape("negocier", 2)
	await _a_bord()
	var la: Array[Vector3] = [_salle(Vector2(6.0, 1.8)), _salle(Vector2(9.0, 1.9)), _salle(POSTES["voix_tram_z"]), _salle(POSTES["pupitre_z"])]
	t._verifier(await _marcher(la), "la cabine ne se traverse pas (%s)" % h.interieurs.pieces["tram_z"].to_local(joueur.global_position))
	for id: String in POSTES:
		await _se_poster(id)
		t._verifier(h.proche == id, "à côté de %s, le bouton vise « %s »" % [id, h.proche])
	# Personne ne passe à travers les vitres.
	for z in [-0.6, 4.2]:
		joueur.global_position = _salle(Vector2(6.0, 1.8))
		await _marcher([_salle(Vector2(6.0, z))])
		var ou: Vector3 = h.interieurs.pieces["tram_z"].to_local(joueur.global_position)
		t._verifier(ou.z > 0.1 and ou.z < 3.5 and ou.y > -0.3, "le roi sort par la fenêtre (%s)" % ou)
	# On ressort par la porte, sur le quai, au sol.
	h.interieurs.sortir_direct(true)
	await _images(40)
	t._verifier(joueur.is_on_floor() and ligne._loin() < 14.0, "on ressort loin du quai (%s)" % joueur.global_position)
	t._verifier(await _marcher([LigneZ.au_quai(AU_QUAI["composteur_z"])]), "descendu, le roi reste coincé (%s)" % joueur.global_position)


# --- Le pupitre ------------------------------------------------------------------------------------------

func _pupitre() -> void:
	_a_l_etape("negocier", 2)
	await _a_bord()
	var p: Pupitre = ligne.pupitre
	await _se_poster("pupitre_z")
	h.parler("pupitre_z")
	t._verifier(not p.ouverte, "le pupitre s'ouvre pendant la grève")
	_a_l_etape("console_validee", 2)
	await _images(6)
	h.parler("pupitre_z")
	t._verifier(p.ouverte and p.moment == "ritournelle" and joueur.bloque, "le pupitre ne s'ouvre pas")
	p.repondre(Pupitre.DESORDRE.find(2))
	await _images(10)
	t._verifier(p.moment == "ritournelle" and p._retour.text != "", "un mauvais morceau ne dit rien")
	for k in 4:
		p.repondre(Pupitre.DESORDRE.find(k))
		await _images(6)
	t._verifier(p.moment == "entendue" and h.drapeaux.has("z_ritournelle"), "la ritournelle dans l'ordre ne suffit pas (%s)" % p.moment)
	# Fermer, puis revenir : on ne recommence pas la ritournelle.
	p.fermer(false)
	await _images(10)
	t._verifier(not joueur.bloque and _etape() == "console_validee", "fermer le pupitre bloque le roi")
	h.parler("pupitre_z")
	t._verifier(p.moment == "depart", "revenu, il faut refaire la ritournelle (%s)" % p.moment)
	# Le rythme, raté puis réussi. Sans carte son, c'est l'essai qui dit l'heure.
	p.repondre(0)
	t._verifier(p.moment == "rythme", "on ne bat pas la mesure (%s)" % p.moment)
	for c: float in Pupitre.COUPS:
		p.frapper((c + 0.5) * Pupitre.TEMPS)
	t._verifier(p.justes() == 0, "à contretemps, il compte %d coups justes" % p.justes())
	for c: float in Pupitre.COUPS:
		p.frapper(c * Pupitre.TEMPS + 0.06)
	t._verifier(p.justes() == Pupitre.COUPS.size(), "en mesure, il ne compte que %d coups" % p.justes())
	p.fermer(false)
	h.drapeaux.erase("z_depart")
	h.parler("pupitre_z")
	# Les formes : une faute, puis les quatre.
	p.repondre(1)
	t._verifier(p.moment == "formes", "les formes ne viennent pas (%s)" % p.moment)
	var juste: int = Pupitre.ANNONCES[0][0]
	p.repondre((juste + 1) % 4)
	await _images(6)
	t._verifier(p.moment == "formes", "une mauvaise forme passe")
	for garde in 8:
		if p.moment != "formes":
			break
		p.repondre(int(Pupitre.ANNONCES[p.rang_forme][0]))
		await _images(6)
	t._verifier(p.moment == "annee" and h.drapeaux.has("z_depart"), "les quatre formes ne donnent pas le départ (%s)" % p.moment)
	# L'année : aujourd'hui, une autre, puis la bonne.
	p._valider_l_annee()
	t._verifier(p.ouverte and _etape() == "console_validee", "on part pour l'année où l'on est")
	_regler_l_annee("1472")
	p._valider_l_annee()
	t._verifier(p.ouverte, "on part pour 1472")
	_regler_l_annee("1456")
	t._verifier(p.annee() == "1456", "les rouleaux ne tournent pas (%s)" % p.annee())
	p._valider_l_annee()
	t._verifier(await _attendre_que(func() -> bool: return not p.ouverte, 6.0), "l'année réglée, le pupitre reste ouvert")
	t._verifier(_etape() == "voyage", "l'année réglée, on ne part pas (%s)" % _etape())


# --- D'un bout à l'autre ------------------------------------------------------------------------------------

## Trois façons de négocier, un seul voyage : à chaque fois la quête se finit.
func _quete() -> void:
	for style in 3:
		_a_l_etape("negocier", 2)
		await _a_bord()
		await _se_poster("voix_tram_z")
		await _parler("voix_tram_z", style)
		t._verifier(_etape() == "console_validee", "négocier (%d) ne marche pas (%s)" % [style, _etape()])
		h.drapeaux["z_ritournelle"] = true
		h.drapeaux["z_depart"] = true
		h.parler("pupitre_z")
		t._verifier(ligne.pupitre.moment == "annee", "il ne manque que l'année, et le pupitre veut « %s »" % ligne.pupitre.moment)
		_regler_l_annee("1456")
		ligne.pupitre._valider_l_annee()
		t._verifier(await _attendre_que(func() -> bool: return ligne.voyage.en_route, 8.0), "la rame ne part pas")
		var vues: Array[int] = [0]
		if style > 0:
			ligne.voyage.presse = true
		var fini: bool = await _attendre_que(func() -> bool:
			if vues[-1] != ligne.voyage.epoque:
				vues.append(ligne.voyage.epoque)
			return _etape() == "terminus", 75.0)
		t._verifier(fini and vues == [0, 1, 2, 3, 4, 5], "les siècles passent dans le désordre (%s, %s)" % [vues, _etape()])
		await _se_poster("mina_bord")
		await _parler("mina_bord", 0)
		t._verifier(_etape() == "descendre" and h.objets.has("sceau_rythme") and h.objets.has("ticket_composte") and not h.objets.has("ticket_vierge"),
				"au terminus, il manque quelque chose (%s, %s)" % [_etape(), h.objets.keys()])
		t._verifier(await _attendre_que(func() -> bool: return ligne.voyage.epoque == 0 and not ligne.voyage.en_route, 30.0), "on ne revient pas en 2026")
		h.interieurs.sortir_direct(true)
		await _images(40)
		t._verifier(h.quetes.get("Q07", "") == "finie" and h.quetes.get("Q08", "") == "active", "la quête 7 ne finit pas, ou la suite ne s'annonce pas (%s)" % h.quetes)
		t._verifier(r.nouvelles.has("tram_z"), "personne ne parle du Tram Z")


## « Peut-on aller plus vite ? » : Mina presse la rame, et rien ne se perd en route.
func _presser() -> void:
	_a_l_etape("voyage", 2)
	await _a_bord()
	t._verifier(await _attendre_que(func() -> bool: return ligne.voyage.en_route, 4.0), "reprise en plein voyage, la rame ne repart pas")
	h.parler("pupitre_z")
	t._verifier(not ligne.pupitre.ouverte, "le pupitre s'ouvre pendant le voyage")
	await _se_poster("mina_bord")
	await _parler("mina_bord", 1)
	t._verifier(ligne.voyage.presse, "Mina n'accélère rien")
	t._verifier(await _attendre_que(func() -> bool: return _etape() == "terminus", 35.0), "pressée, la rame n'arrive pas (%s)" % _etape())


# --- Une partie reprise au milieu ----------------------------------------------------------------------

func _reprise() -> void:
	for etape: String in ETAPES.slice(0, -1):
		await _au_quai()
		_a_l_etape(etape, 0)
		h.sauvegarder()
		await _au_quai()
		var a_bord: bool = etape in LigneZ.A_BORD
		t._verifier(h.pnj["mina"].visible, "%s : Mina n'est pas sur le quai" % etape)
		if etape == "mina" or etape == "attendre":
			t._verifier(not _rame().a_quai, "%s : la rame est déjà là" % etape)
			continue
		t._verifier(await _attendre_que(func() -> bool: return _rame().a_quai, 40.0), "%s : la rame ne revient pas" % etape)
		t._verifier(int(t.principal.ambiance) == 2, "%s : il ne fait pas nuit" % etape)
		if not a_bord:
			continue
		await _images(30)
		t._verifier(h.cibles() == ["porte_tram_z"] or h.cibles() == ["porte_porte_tram_z"], "%s : dehors, le guide envoie à %s" % [etape, h.cibles()])
		await _a_bord()
		if etape == "voyage":
			await _attendre_que(func() -> bool: return ligne.voyage.en_route, 4.0)
		t._verifier(_etape() == etape, "reprise à « %s », on se retrouve à « %s »" % [etape, _etape()])
		t._verifier(ligne.voyage.epoque == (5 if etape == "terminus" else 0), "%s : par la fenêtre, on voit %s" % [etape, Voyage.EPOQUES[ligne.voyage.epoque]])
		t._verifier(h.pnj["mina_bord"].visible, "%s : Mina n'est pas à bord" % etape)
	# Le sceau gagné, on a quitté la partie à bord : reprise sur le quai, la quête se finit toute seule.
	await _au_quai()
	_a_l_etape("descendre", 2)
	t._verifier(await _attendre_que(func() -> bool: return h.quetes["Q07"] == "finie", 4.0), "reprise dehors, il faudrait remonter pour descendre")


# --- Après --------------------------------------------------------------------------------------------

func _apres() -> void:
	_a_l_etape("fini", 0)
	await _au_quai()
	t._verifier(not _rame().a_quai, "l'affaire finie, elle attend en plein jour")
	# Mina : chaque histoire une fois, puis elle se remet au travail.
	var reserve: Array = h.donnees["bavardages"]["mina"].filter(func(b: Dictionary) -> bool: return h._condition(b.get("si", "")))
	var dits_ := {}
	for k in reserve.size() + 3:
		h.parler("mina")
		if not h.dialogue.ouvert:
			break
		var texte: String = h.dialogue.noeuds[h.dialogue.courant]["texte"]
		t._verifier(not dits_.has(texte), "Mina redit « %s »" % texte)
		dits_[texte] = true
		await _derouler(0)
	t._verifier(dits_.size() >= reserve.size(), "Mina a dit %d choses sur %d" % [dits_.size(), reserve.size()])
	# La nuit, elle revient, et l'on choisit son siècle.
	h.maison.changer_l_heure(2)
	t._verifier(await _attendre_que(func() -> bool: return _rame().a_quai, 60.0), "l'affaire finie, la rame ne revient plus la nuit")
	await _a_bord()
	h.parler("pupitre_z")
	var p: Pupitre = ligne.pupitre
	t._verifier(p.ouverte and p.moment == "tour", "le pupitre n'offre pas la promenade (%s)" % p.moment)
	p.repondre(3)
	await _images(20)
	t._verifier(not p.ouverte and ligne.voyage.en_route, "choisir un siècle ne fait pas partir la rame")
	t._verifier(await _attendre_que(func() -> bool: return not ligne.voyage.en_route, 40.0), "la promenade ne s'arrête pas")
	t._verifier(ligne.voyage.epoque == 3 and h.quetes["Q07"] == "finie", "la promenade mène en %s" % Voyage.EPOQUES[ligne.voyage.epoque])
