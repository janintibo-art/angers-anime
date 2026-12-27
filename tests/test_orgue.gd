extends "res://tests/test_gens.gd"
## Tests de la quête 6, « L'orgue du dernier avertissement » (v58) : chaque réplique a sa voix, la nef se traverse à pied, chaque chose
## à toucher se laisse approcher, l'orgue s'accorde (et se trompe), Clovis et ses réclames s'en vont dans la tempête, les trois touches se
## jouent dans l'ordre, la grande scène se regarde ou se passe, la Brodeuse parle, et une partie reprise à n'importe quelle étape
## retrouve la cathédrale telle qu'elle était.
## Appelé par test_auto.gd avec --orgue-seul ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=donnees,marche,places,quete,console,scene,bavardages,reprise,visite : seulement celles-là.

const Orgue := preload("res://scripts/orgue.gd")
const Console := preload("res://scripts/console_orgue.gd")
const Scene := preload("res://scripts/scene_brodeuse.gd")
const Verrieres := preload("res://scripts/verrieres.gd")
const ETAPES := ["entrer", "octave", "soleil", "vitraux", "nuit", "melodie_associee", "reclames", "tempete", "touches", "brodeuse_rencontree", "billet"]
const PARLEURS := ["Sœur Octave", "La Brodeuse", "Clovis Click", "Pixel", "René"]
## Où l'on se poste pour toucher chaque chose, dans la salle.
const POSTES := {"soeur_octave": Vector2(51.9, 6.2), "pixel_orgue": Vector2(53.3, 6.2), "petit_orgue": Vector2(55.8, 4.75), "registre_tempete": Vector2(54.1, 4.85),
		"touche_etoile": Vector2(54.8, 4.9), "touche_fiole": Vector2(55.8, 4.9), "touche_couronne": Vector2(56.8, 4.9),
		"vitrail_enfance": Vector2(10.4, 18.7), "vitrail_rose": Vector2(58.2, 30.6), "vitrail_roi": Vector2(23.6, 20.6)}

var orgue: Node3D


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	r = h.rumeur
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	orgue = h.orgue
	seed(1452)
	var parties := {"donnees": _donnees, "marche": _marche, "places": _places, "quete": _quete, "console": _console, "scene": _la_scene,
			"bavardages": _bavardages, "reprise": _reprise, "visite": _visite}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			_table_rase()
			_a_l_etape("entrer")
			await (parties[nom] as Callable).call()
			if h.interieurs.dedans != "":
				h.interieurs.sortir_direct(true)
				await _images(10)
			print("orgue : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

## La partie en est là : tout ce qui vient avant est fait, le reste non.
func _a_l_etape(etape: String, ambiance := 0) -> void:
	for cle: String in h.faits.keys():
		if cle.begins_with("Q06."):
			h.faits.erase(cle)
	for d in ["accord_enfance", "accord_rose", "accord_roi", "trois_vitraux", "sceaux_gagnes", "sceaux_perdus"]:
		h.drapeaux.erase(d)
	for o in ["diagramme_portail", "ticket_vierge"]:
		h.objets.erase(o)
	for o in ["sceau_identite", "sceau_parole", "sceau_memoire"]:
		h.objets[o] = true
	h.quetes = {"Q01": "finie", "Q02": "finie", "Q03": "finie", "Q04": "finie", "Q05": "finie", "Q06": "active"}
	h.entendus = {}
	Repliques.servies.erase("dialogues")          # ce qui a été dit dans la partie d'avant se redit dans celle-ci
	for o: Dictionary in h._quete("Q06")["objectifs"]:
		if o["id"] == etape:
			break
		h.faits["Q06." + o["id"]] = true
		for c in o.get("cibles", []):
			h.faits["Q06.%s.%s" % [o["id"], c]] = true
	if ETAPES.find(etape) > ETAPES.find("reclames"):
		h.entendus["clovis_reclame"] = true
	h.maison.changer_l_heure(ambiance)
	h._rafraichir()
	orgue._se_taire(0.0)


func _attendre_que(vrai: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if vrai.call():
			return true
		await t.get_tree().physics_frame
	return vrai.call()


func _etape() -> String:
	return String(h.objectif_courant("Q06").get("id", ""))


func _dans_la_nef() -> void:
	if h.interieurs.dedans != "cathedrale":
		h.interieurs.entrer_direct("cathedrale")
	await _images(40)


func _au_sol(p: Vector2, y := 0.05) -> Vector3:
	return (h.interieurs.pieces["cathedrale"] as Node3D).to_global(Vector3(p.x, y, p.y))


## Le roi se poste là, tourné vers la chose.
func _se_poster(id: String) -> void:
	joueur.global_position = _au_sol(POSTES[id])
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
func _marcher(vers: Array) -> bool:
	for p: Vector2 in vers:
		var but := _au_sol(p)
		var loin := joueur.global_position.distance_to(but)
		Input.action_press(&"avant")
		Input.action_press(&"courir")
		var arrive := false
		for f in int((loin / 2.4 + 3.0) * 60.0):
			var d := but - joueur.global_position
			d.y = 0.0
			if d.length() < 0.7:
				arrive = true
				break
			joueur.lacet = atan2(-d.x, -d.z)
			await t.get_tree().physics_frame
		Input.action_release(&"avant")
		Input.action_release(&"courir")
		if not arrive:
			return false
	return true


func _eclairs() -> Dictionary:
	var l := {}
	for nom in ["enfance", "rose_sud", "roi_rene", "rose_nord"]:
		l[nom] = float(orgue._eveils.get(nom, 0.0))
	return l


# --- Les textes et les voix -------------------------------------------------------------------

func _donnees() -> void:
	var dites := {}
	for id: String in h.donnees["dialogues"]:
		if not (id.begins_with("octave_") or id.begins_with("pixel_orgue") or id.begins_with("vitrail_") or id in ["clovis_reclame", "brodeuse_parole"]):
			continue
		for n: Dictionary in (h.donnees["dialogues"][id]["noeuds"] as Dictionary).values():
			for texte: String in [n["texte"]] + n.get("autres", []):
				dites[[n["qui"], texte]] = id
			t._verifier(n.get("mine", "") == "" or Perso.HUMEURS.has(n["mine"]), "%s : mine inconnue, %s" % [id, n.get("mine", "")])
			for c: Dictionary in n.get("choix", []):
				t._verifier(String(c["texte"]).length() <= 84, "%s : choix trop long, « %s »" % [id, c["texte"]])
	for b: Dictionary in h.donnees["bavardages"]["soeur_octave"]:
		for l: Array in b["lignes"]:
			dites[[l[0], l[1]]] = "bavardages"
	# Ce qui se crie d'un bout à l'autre de la nef, ce que raconte la grande scène, et ce que répond la console.
	for texte: String in Orgue.DIRES.values() + Orgue.BIS + Orgue.ORAGES:
		var m := texte.trim_suffix(" »").split(" : « ")
		t._verifier(m.size() == 2, "« %s » ne dit pas qui parle" % texte)
		dites[[m[0], m[1]]] = "cris"
		t._verifier(texte.length() <= 178, "trop long pour le bandeau : « %s »" % texte)
	for l: Array in Scene.RECIT:
		var texte := ""
		for x in l:
			if x is String:
				texte = x
		var m := texte.trim_suffix(" »").split(" : « ")
		if m.size() == 2:
			dites[[m[0], m[1]]] = "la scène"
	t._verifier(dites.size() >= 180, "il n'y a que %d répliques" % dites.size())
	var qui_parle := {}
	for d: Array in dites:
		qui_parle[d[0]] = int(qui_parle.get(d[0], 0)) + 1
		t._verifier(not String(d[1]).contains("—") and not String(d[1]).contains("–"), "%s : tiret long dans « %s »" % [dites[d], d[1]])
		t._verifier(d[1] == "…" or ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte(d[0], d[1])), "%s : pas de voix pour %s, « %s »" % [dites[d], d[0], d[1]])
	for qui in PARLEURS:
		t._verifier(qui_parle.has(qui), "%s ne dit rien" % qui)
	print("  %d répliques : %s" % [dites.size(), qui_parle])
	t._verifier((r.textes["nouvelles"] as Dictionary).has("orgue"), "la ville ne sait pas parler de l'orgue")
	var parlent := (r.cerveaux.values() as Array).filter(func(c: RefCounted) -> bool: return ((c.fiche["dit"] as Dictionary).get("faits", {}) as Dictionary).has("orgue"))
	t._verifier(parlent.size() >= 40, "seulement %d habitants parlent de l'orgue" % parlent.size())
	# Ce que la bande dessine dure ce que l'air dure, et chaque air existe.
	var airs: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://donnees/airs_orgue.json"))
	for v: Dictionary in Console.VITRAUX:
		var son: AudioStream = load("res://sons/airs/orgue_%s.ogg" % v["air"])
		t._verifier(son != null and airs.has(v["air"]) and son.get_length() >= float(airs["duree"]) and son.get_length() < float(airs["duree"]) + 6.0,
				"%s : la partition et l'air ne durent pas pareil" % v["air"])
		t._verifier(ResourceLoader.exists("res://salles/vitraux/%s.webp" % v["image"]), "il manque l'image du vitrail %s" % v["image"])
	for bruit in ["orgue_tempete", "orgue_tousse", "orgue_faux", "reclame_ouvre", "reclame_ferme", "reclame_jingle", "vitrail_eveil"]:
		t._verifier(ResourceLoader.exists("res://sons/%s.ogg" % bruit), "il manque le bruit %s" % bruit)
	t._verifier(FileAccess.get_file_as_string("res://interface/objets.json").contains("diagramme_portail") and FileAccess.get_file_as_string("res://interface/objets.json").contains("ticket_vierge"),
			"les deux objets n'ont pas leur dessin")


# --- La nef, à pied ---------------------------------------------------------------------------------

func _marche() -> void:
	await _dans_la_nef()
	t._verifier(await _attendre_que(func() -> bool: return joueur.is_on_floor(), 2.0), "pas de sol à l'entrée de la cathédrale")
	# De la porte au petit orgue, dans le bras nord ; puis à la rose du sud ; puis au vieux vitrail, au bas de la nef.
	for trajet: Array in [["le petit orgue", [Vector2(12, 21.25), Vector2(44, 21.25), Vector2(53.5, 19.5), Vector2(55.8, 9.0), Vector2(55.8, 5.2)]],
			["la rose du sud", [Vector2(56.5, 12.0), Vector2(56.5, 21.0), Vector2(58.2, 30.0)]],
			["le vitrail du roi", [Vector2(55.0, 21.25), Vector2(25.0, 21.25), Vector2(23.8, 20.2)]],
			["le plus vieux vitrail", [Vector2(12.0, 21.0), Vector2(10.4, 18.9)]], ["la porte", [Vector2(9.0, 21.0), Vector2(4.0, 20.6)]]]:
		t._verifier(await _marcher(trajet[1]), "on n'arrive pas à pied jusqu'à : %s (arrêté en %s)" % [trajet[0], h.interieurs.pieces["cathedrale"].to_local(joueur.global_position)])
	t._verifier(h.interieurs.dedans == "cathedrale", "la promenade fait sortir le roi")


# --- Chaque chose à toucher -------------------------------------------------------------------------

func _places() -> void:
	await _dans_la_nef()
	for cas: Array in [["octave", 0, ["soeur_octave"]], ["soleil", 2, ["pixel_orgue"]], ["vitraux", 0, ["vitrail_enfance", "vitrail_rose", "vitrail_roi"]],
			["nuit", 0, ["pixel_orgue"]], ["melodie_associee", 2, ["petit_orgue"]], ["tempete", 2, ["registre_tempete"]],
			["touches", 2, ["touche_etoile", "touche_fiole", "touche_couronne"]], ["billet", 2, ["soeur_octave"]]]:
		_a_l_etape(cas[0], cas[1])
		await _images(40)
		t._verifier(_etape() == cas[0], "on voulait l'étape « %s », on est à « %s »" % [cas[0], _etape()])
		for id: String in cas[2]:
			# Dedans, quelques fils d'or descendent sur ce que l'étape demande ; le pupitre, lui, s'éclaire.
			t._verifier(cas[0] in ["tempete", "touches"] or orgue._colonnes.has(id), "%s : rien ne montre %s (%s)" % [cas[0], id, orgue._colonnes.keys()])
			await _se_poster(id)
			var ecart := joueur.global_position.distance_to(_au_sol(POSTES[id], 0.0))
			t._verifier(ecart < 0.35, "%s : le roi ne tient pas à sa place (écart de %.2f m)" % [id, ecart])
			t._verifier(h.proche == id, "%s, devant %s : le jeu propose « %s »" % [cas[0], id, h.proche])
	# Les trois réclames, l'une après l'autre : quand on en ferme une, une autre devient la plus proche.
	_a_l_etape("reclames", 2)
	h.entendus["clovis_reclame"] = true
	await _images(40)
	t._verifier(orgue.reclames.combien() == 3, "%d réclames ouvertes au lieu de trois" % orgue.reclames.combien())
	# D'où qu'on les regarde, du clavier comme de la croisée, elles se montrent de face.
	for ou: Vector2 in [Vector2(55.8, 4.3), Vector2(55.8, 9.5), Vector2(55.8, 6.4)]:
		joueur.global_position = _au_sol(ou)
		await _images(90)
		var oeil: Vector3 = t.get_viewport().get_camera_3d().global_position
		for f in orgue.reclames._toutes:
			var face: float = f.noeud.global_basis.z.normalized().dot((oeil - f.noeud.global_position).normalized())
			t._verifier(face > 0.8, "du point %s, une réclame montre son dos ou son flanc (%.2f)" % [ou, face])
	for k in 3:
		t._verifier(String(h.proche).begins_with("reclame_"), "au milieu des réclames, le jeu propose « %s »" % h.proche)
		if String(h.proche).begins_with("reclame_"):
			h.parler(h.proche)
		else:
			break
		await _images(50)
	t._verifier(_etape() == "tempete", "les trois réclames fermées, la tempête ne s'annonce pas (%s)" % _etape())


# --- La quête, du début à la fin --------------------------------------------------------------------

func _quete() -> void:
	# Trois rois différents : celui qui dit toujours la première chose, celui qui dit la dernière, et celui qui alterne.
	for style: Variant in [0, [2, 1, 2, 1], [1, 0, 1, 0, 2]]:
		if h.interieurs.dedans != "":
			h.interieurs.sortir_direct(true)
			await _images(10)
		_a_l_etape("entrer")
		h.rumeur.nouvelles.erase("orgue")
		t._verifier(h.objectif_courant("Q06").get("piece", "") == "cathedrale", "la quête n'envoie pas à la cathédrale")
		await _dans_la_nef()
		t._verifier(_etape() == "octave", "entrer dans la cathédrale ne compte pas (%s)" % _etape())
		await _se_poster("soeur_octave")
		await _parler("soeur_octave", style)
		t._verifier(await _attendre_que(func() -> bool: return _etape() == "vitraux", 2.0), "en plein jour, Pixel attend quand même la nuit pour ranger le soleil (%s)" % _etape())
		# Les vitraux, dans l'ordre qu'on veut ; chacun chante, et sa partition se déroule.
		for id: String in (["vitrail_roi", "vitrail_enfance", "vitrail_rose"] if style is int else ["vitrail_rose", "vitrail_roi", "vitrail_enfance"]):
			await _se_poster(id)
			t._verifier(h.parler(id), "%s ne chante pas" % id)
			await _derouler(0)
			await _images(30)
			t._verifier(orgue._chantent == [id.trim_prefix("vitrail_")], "%s : on entend %s" % [id, orgue._chantent])
			t._verifier(h.faits.has("Q06.vitraux." + id), "%s ne compte pas" % id)
		t._verifier(_etape() == "nuit" and h.drapeaux.has("trois_vitraux"), "trois vitraux ne suffisent pas (%s)" % _etape())
		await _se_poster("pixel_orgue")
		await _parler("pixel_orgue", 0)
		await _images(40)
		t._verifier(_etape() == "melodie_associee" and int(t.principal.ambiance) == 2, "Pixel n'apporte pas la nuit (%s, heure %d)" % [_etape(), int(t.principal.ambiance)])
		t._verifier(orgue._penombre, "la nuit de l'orgue est aussi claire que les autres")
		# Le petit orgue.
		await _se_poster("petit_orgue")
		t._verifier(h.parler("petit_orgue") and orgue.occupe(), "la console ne s'ouvre pas")
		await _accorder()
		t._verifier(not orgue.occupe() and _etape() == "reclames", "les trois airs accordés, rien ne se passe (%s)" % _etape())
		t._verifier(not joueur.bloque, "le roi reste collé au clavier")
		# Clovis s'invite, avec ses trois réclames.
		t._verifier(await _attendre_que(func() -> bool: return h.dialogue.ouvert, 5.0), "Clovis ne s'invite pas")
		t._verifier(h.pnj["clovis_reclame"].visible, "Clovis parle sans qu'on le voie")
		await _derouler(0)
		await _images(60)
		t._verifier(orgue.reclames.combien() == 3, "%d réclames au lieu de trois" % orgue.reclames.combien())
		for k in [2, 1, 3]:
			h.parler("reclame_%d" % k)
			await _images(40)
		t._verifier(_etape() == "tempete", "les réclames fermées, le registre rouge n'appelle pas (%s)" % _etape())
		await _se_poster("registre_tempete")
		t._verifier(h.parler("registre_tempete") and orgue.orage, "le registre rouge ne déclenche rien")
		t._verifier(await _attendre_que(func() -> bool: return _etape() == "touches", 9.0), "la tempête ne finit pas (%s)" % _etape())
		await _images(30)
		t._verifier(orgue.reclames.combien() == 0 and not h.pnj["clovis_reclame"].visible, "Clovis ou ses réclames sont restés")
		# Les touches : dans le désordre, rien ; du plus vieux au plus jeune, tout.
		h.parler("touche_couronne")
		h.parler("touche_fiole")
		await _images(10)
		t._verifier(not h.faits.has("Q06.touches.touche_couronne") and _etape() == "touches", "les touches se jouent dans n'importe quel ordre")
		h.parler("touche_etoile")
		await _images(20)
		h.parler("touche_couronne")
		await _images(10)
		t._verifier(h.faits.has("Q06.touches.touche_etoile") and not h.faits.has("Q06.touches.touche_couronne"), "l'étoile seule ne compte pas, ou la couronne passe devant")
		h.parler("touche_fiole")
		await _images(20)
		t._verifier(orgue._chantent == ["enfance", "rose"], "deux siècles d'accord, et l'on entend %s" % [orgue._chantent])
		h.parler("touche_couronne")
		t._verifier(await _attendre_que(func() -> bool: return t.principal.has_node("Cinematique"), 3.0), "la grande scène ne commence pas")
		await _images(120)
		t.principal.get_node("Cinematique").terminer()
		t._verifier(await _attendre_que(func() -> bool: return h.dialogue.ouvert, 6.0), "après la scène, la Brodeuse se tait")
		await _derouler(style)
		await _images(20)
		t._verifier(_etape() == "billet", "la Brodeuse rencontrée, le billet ne vient pas (%s)" % _etape())
		await _se_poster("soeur_octave")
		await _parler("soeur_octave", style)
		await _images(60)
		t._verifier(h.quetes.get("Q06", "") == "finie" and h.quetes.get("Q07", "") == "active", "la quête 6 ne finit pas, ou la suite ne s'annonce pas (%s)" % h.quetes)
		t._verifier(h.objets.has("diagramme_portail") and h.objets.has("ticket_vierge"), "il manque un objet (%s)" % [h.objets.keys()])
		t._verifier(r.nouvelles.has("orgue"), "personne ne parle de l'orgue")
		t._verifier(not orgue._penombre, "la quête finie, il fait encore sombre")


## Accorde les trois airs sans se tromper.
func _accorder() -> void:
	var c: CanvasLayer = orgue.console
	for tour in 3:
		if not c.ouverte:
			break
		c.repondre(c.courant)
		await _images(4)
		t._verifier(c.moment == "signe", "le bon vitrail n'est pas reconnu")
		c.repondre(int(Console.VITRAUX[c.courant]["signe"]))
		await _images(4)
		t._verifier(c.moment == "bravo", "le bon signe n'est pas reconnu")
		c.repondre(0)
		await _images(6)


# --- La console --------------------------------------------------------------------------------------

func _console() -> void:
	_a_l_etape("melodie_associee", 2)
	await _dans_la_nef()
	await _se_poster("petit_orgue")
	h.parler("petit_orgue")
	var c: CanvasLayer = orgue.console
	t._verifier(c.ouverte and joueur.bloque, "la console s'ouvre et le roi se promène")
	t._verifier(h.occupe(), "l'histoire se croit libre pendant que la console est ouverte")
	# On se trompe : rien ne se perd, et l'aide vient au deuxième essai.
	c.repondre((c.courant + 1) % 3)
	t._verifier(c.moment == "vitrail" and not c._retour.text.contains(Console.INDICES[0]), "une seule erreur donne déjà l'indice, ou passe")
	c.repondre((c.courant + 2) % 3)
	t._verifier(c._retour.text.contains(Console.INDICES[0]), "deux erreurs ne donnent pas d'indice")
	c.repondre(c.courant)
	c.repondre((int(Console.VITRAUX[c.courant]["signe"]) + 1) % 3)
	t._verifier(c.moment == "signe", "un mauvais signe passe")
	c.repondre(int(Console.VITRAUX[c.courant]["signe"]))
	c.repondre(0)
	t._verifier(c.accordes() == 1, "%d airs accordés au lieu d'un" % c.accordes())
	# On s'en va au milieu : ce qui est accordé le reste.
	h.fermer_panneau()
	await _images(10)
	t._verifier(not c.ouverte and not joueur.bloque and _etape() == "melodie_associee", "on ne peut pas quitter la console")
	h.parler("petit_orgue")
	t._verifier(c.accordes() == 1 and c.courant != Console.ORDRE[0], "l'air accordé est à refaire")
	# Aux touches du clavier, comme on joue.
	for k in [c.courant + 1, int(Console.VITRAUX[c.courant]["signe"]) + 1]:
		var e := InputEventKey.new()
		e.physical_keycode = KEY_0 + k
		e.pressed = true
		c._input(e)
		await _images(3)
	t._verifier(c.moment == "bravo" and c.accordes() == 2, "les touches 1, 2, 3 ne répondent pas")
	var e2 := InputEventKey.new()
	e2.physical_keycode = KEY_E
	e2.pressed = true
	c._input(e2)
	await _images(3)
	await _accorder()
	t._verifier(not c.ouverte and _etape() == "reclames", "la console finie, la quête n'avance pas (%s)" % _etape())


# --- La grande scène ----------------------------------------------------------------------------------

func _la_scene() -> void:
	_a_l_etape("touches", 2)
	await _dans_la_nef()
	await _se_poster("touche_fiole")
	var ecran: Viewport = joueur.get_viewport()
	var camera: Camera3D = ecran.get_camera_3d()
	h.parler("touche_etoile")
	await _images(10)
	h.parler("touche_fiole")
	await _images(10)
	h.parler("touche_couronne")
	t._verifier(await _attendre_que(func() -> bool: return t.principal.has_node("Cinematique"), 3.0), "la scène ne commence pas")
	await _images(30)
	t._verifier(ecran.get_camera_3d() != camera, "la scène n'a pas sa caméra")
	# Regardée en entier : elle finit toute seule, et la Brodeuse est là, les yeux ouverts.
	var duree := 0
	while t.principal.has_node("Cinematique") and duree < 60 * 60:
		duree += 1
		await t.get_tree().physics_frame
	t._verifier(duree > 25 * 60 and duree < 50 * 60, "la scène dure %.0f secondes" % (duree / 60.0))
	t._verifier(await _attendre_que(func() -> bool: return h.dialogue.ouvert, 6.0), "après la scène, la Brodeuse se tait")
	t._verifier(orgue.brodeuse.visible and orgue.brodeuse._endormie == false, "la Brodeuse dort encore")
	t._verifier(_eclairs()["rose_nord"] == 1.0, "la rose du nord est éteinte")
	await _derouler(0)
	t._verifier(await _attendre_que(func() -> bool: return ecran.get_camera_3d() == camera, 3.0), "la caméra du roi ne revient pas")
	await _images(60)
	t._verifier(_etape() == "billet" and not joueur.bloque, "après la scène, on ne peut pas continuer (%s)" % _etape())
	t._verifier(joueur.is_on_floor() and h.interieurs.dedans == "cathedrale", "le roi n'est plus sur le dallage")


# --- Après --------------------------------------------------------------------------------------------

## L'affaire finie : chaque histoire une fois, puis elle remet son casque ; l'orgue se rejoue, la tempête aussi.
func _bavardages() -> void:
	_a_l_etape("fini", 0)
	h.quetes["Q06"] = "finie"
	h.quetes["Q07"] = "active"
	h.maison.regler()
	await _dans_la_nef()
	await _se_poster("soeur_octave")
	t._verifier(h.proche == "soeur_octave", "l'affaire finie, on ne peut plus parler à Sœur Octave (« %s »)" % h.proche)
	var reserve: Array = h.donnees["bavardages"]["soeur_octave"]
	var dits_ := {}
	for k in reserve.size() + 3:
		t._verifier(h.parler("soeur_octave"), "Sœur Octave n'a rien à dire du tout")
		if not h.dialogue.ouvert:
			break
		var texte: String = h.dialogue.noeuds[h.dialogue.courant]["texte"]
		t._verifier(not dits_.has(texte), "Sœur Octave redit « %s »" % texte)
		dits_[texte] = true
		await _derouler(0)
	t._verifier(dits_.size() == reserve.size(), "Sœur Octave a dit %d choses sur %d" % [dits_.size(), reserve.size()])
	# Le petit orgue rejoue les trois siècles ensemble, et leurs vitraux s'allument.
	await _se_poster("petit_orgue")
	t._verifier(h.parler("petit_orgue") and orgue._chantent.size() == 3, "l'orgue accordé ne rejoue pas")
	await _images(60)
	t._verifier(_eclairs()["enfance"] == 1.0 and _eclairs()["rose_nord"] == 1.0, "les vitraux ne se rallument pas (%s)" % _eclairs())
	h.parler("registre_tempete")
	t._verifier(orgue.orage, "la tempête ne se rejoue pas")
	t._verifier(await _attendre_que(func() -> bool: return not orgue.orage, 9.0), "la tempête ne finit plus")
	t._verifier(h.quetes["Q06"] == "finie", "rejouer l'orage relance la quête")
	# Un air à elle, dans une cathédrale accordée.
	var sons: Node = t.principal.get_node_or_null("Sons")
	if sons:
		orgue._se_taire(0.0)
		t._verifier(sons._lieu(h, 0.1) == "orgue", "la cathédrale accordée joue le répertoire « %s »" % sons._lieu(h, 0.1))


# --- Une partie reprise au milieu ----------------------------------------------------------------------

func _reprise() -> void:
	# Ce qui doit être là à chaque étape, et ce qui ne doit pas y être.
	var attendu := {"octave": [["soeur_octave", "pixel_orgue"], ["petit_orgue", "clovis_reclame", "registre_tempete", "brodeuse"]],
			"vitraux": [["vitrail_enfance", "vitrail_rose", "vitrail_roi"], ["petit_orgue", "clovis_reclame", "touche_etoile"]],
			"melodie_associee": [["petit_orgue"], ["registre_tempete", "clovis_reclame", "touche_fiole", "vitrail_roi"]],
			"tempete": [["registre_tempete", "clovis_reclame"], ["petit_orgue", "touche_etoile", "reclame_1"]],
			"touches": [["touche_etoile", "touche_fiole", "touche_couronne"], ["registre_tempete", "clovis_reclame", "brodeuse"]],
			"brodeuse_rencontree": [["brodeuse"], ["touche_etoile", "clovis_reclame"]], "billet": [["soeur_octave"], ["brodeuse", "touche_couronne"]]}
	for etape: String in ETAPES.slice(1):
		if h.interieurs.dedans != "":
			h.interieurs.sortir_direct(true)
			await _images(6)
		var nuit := ETAPES.find(etape) >= ETAPES.find("melodie_associee")
		_a_l_etape(etape, 2 if nuit else 0)
		h.sauvegarder()
		t._verifier(h.cibles() == ["porte_cathedrale"], "%s : dehors, le guide envoie à %s" % [etape, h.cibles()])
		await _dans_la_nef()
		if etape == "reclames":
			await _se_poster("petit_orgue")
			await _attendre_que(func() -> bool: return h.dialogue.ouvert, 4.0)
			await _derouler(0)
		if etape == "soleil":
			t._verifier(_etape() == "vitraux", "de jour, l'étape du soleil attend quelqu'un")
			continue
		t._verifier(_etape() == etape, "reprise à « %s », on se retrouve à « %s »" % [etape, _etape()])
		var l: Array = attendu.get(etape, [[], []])
		for id: String in l[0]:
			t._verifier(h.pnj[id].visible, "%s : %s n'est pas là" % [etape, id])
		for id: String in l[1]:
			t._verifier(not h.pnj[id].visible, "%s : %s est déjà là, ou encore là" % [etape, id])
		t._verifier(orgue._penombre == nuit, "%s : %s" % [etape, "il fait trop clair" if nuit else "il fait trop sombre"])
	# Deux touches jouées, on quitte, on revient : les deux vitraux brillent, et il ne manque que la couronne.
	h.interieurs.sortir_direct(true)
	await _images(6)
	_a_l_etape("touches", 2)
	h.faits["Q06.touches.touche_etoile"] = true
	h.faits["Q06.touches.touche_fiole"] = true
	await _dans_la_nef()
	t._verifier(_eclairs()["enfance"] == 1.0 and _eclairs()["rose_sud"] == 1.0 and _eclairs()["roi_rene"] == 0.0, "les vitraux joués se sont éteints (%s)" % _eclairs())
	t._verifier(h.pnj["touche_couronne"].visible and not h.pnj["touche_etoile"].visible and not h.pnj["touche_fiole"].visible, "les touches déjà jouées se rejouent")
	# Revenir en plein jour au milieu de la nuit de l'orgue : Pixel remet la nuit.
	h.interieurs.sortir_direct(true)
	await _images(6)
	_a_l_etape("touches", 0)
	await _dans_la_nef()
	t._verifier(await _attendre_que(func() -> bool: return int(t.principal.ambiance) == 2, 3.0), "la nuit de l'orgue ne revient pas")


## Avant la quête, la cathédrale se visite : Sœur Octave est occupée, et rien ne traîne.
func _visite() -> void:
	_a_l_etape("entrer")
	h.quetes = {"Q01": "finie", "Q02": "active"}
	h._rafraichir()
	await _dans_la_nef()
	for id in ["petit_orgue", "registre_tempete", "touche_etoile", "clovis_reclame", "brodeuse", "reclame_1", "vitrail_roi", "pixel_orgue"]:
		t._verifier(not h.pnj[id].visible, "avant la quête, %s est là" % id)
	await _se_poster("soeur_octave")
	t._verifier(h.proche == "soeur_octave", "on ne peut pas aborder Sœur Octave (« %s »)" % h.proche)
	await _parler("soeur_octave", 0)
	t._verifier(h.parler("soeur_octave"), "la deuxième fois, Sœur Octave ne fait rien")
	await _derouler(0)
	t._verifier(not h.quetes.has("Q06"), "parler à Sœur Octave lance la quête trop tôt")
	t._verifier(orgue._emmele == null or not orgue._emmele.playing, "l'orgue s'emmêle avant l'heure")
