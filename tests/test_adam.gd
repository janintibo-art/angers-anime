extends "res://tests/test_gens.gd"
## Tests de la quête 5, « Le Tricouillard fait des siennes » (v57) : chaque réplique a sa voix, chaque sculpture se laisse aborder
## depuis la rue, le bois dort le jour et parle le soir, la quête se joue du début à la fin avec ses deux dénouements, le souvenir
## de la maison se regarde ou se passe et rend la ville comme il l'a trouvée, et ce qu'on se dit après ne se redit pas.
## Appelé par test_auto.gd avec --adam-seul ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=donnees,places,jour,quete,souvenir,bavardages,reprise : seulement celles-là.

const MaisonAdam := preload("res://scripts/maison_adam.gd")
const Souvenir := preload("res://scripts/souvenir_maison.gd")
const BOIS := ["tricouillard", "adam_flute", "adam_cornemuse", "adam_couple"]
const PARLEURS := ["Tricouillard", "Flûtiau", "Bourdon", "Aubépine", "Copeau", "Narcisse", "La Maison"]
## La vraie Maison d'Adam, 1 place Sainte-Croix : le coin de la rue Montault, à un mètre près.
const VRAIE_PLACE := Vector2(138.4, 17.1)

var maison: Node3D          # maison_bavarde.gd


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	r = h.rumeur
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	maison = h.maison
	seed(1491)
	var parties := {"donnees": _donnees, "places": _places, "jour": _jour, "quete": _quete, "souvenir": _souvenir, "bavardages": _bavardages, "reprise": _reprise}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			_table_rase()
			_au_debut()
			await (parties[nom] as Callable).call()
			print("maison d'Adam : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

## La quête 5 commence, à cette heure du jour (0 le jour, 1 le soir, 2 la nuit).
func _au_debut(ambiance := 1) -> void:
	for cle: String in h.faits.keys():
		if cle.begins_with("Q05."):
			h.faits.erase(cle)
	for d in ["mains_jointes", "grelot_rendu", "grelot_vrai", "narcisse_rendu"]:
		h.drapeaux.erase(d)
	for o in ["plume_paon", "grains_mais", "paillette", "grelot", "sceau_memoire"]:
		h.objets.erase(o)
	h.quetes = {"Q01": "finie", "Q02": "finie", "Q03": "finie", "Q04": "finie", "Q05": "active"}
	h.entendus = {}
	maison._changer_l_heure(ambiance)


func _attendre_que(vrai: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if vrai.call():
			return true
		await t.get_tree().physics_frame
	return vrai.call()


func _etape() -> String:
	return String(h.objectif_courant("Q05").get("id", ""))


func _parler(id: String, reponses: Variant = 0) -> void:
	t._verifier(h.parler(id), "%s ne répond pas" % id)
	await t._derouler(h, reponses)
	await _images(3)


## Le roi se poste devant la sculpture, sur le pavé, là où le passant s'arrêterait.
func _devant(id: String) -> Vector3:
	var p: Vector3 = h.lieux[id]
	var a: float = h.orientations.get(id, 0.0)
	return Relief.au_sol(p - Vector3(sin(a), 0.0, cos(a)) * 1.9)


# --- Les textes et les voix -------------------------------------------------------------------

func _donnees() -> void:
	var dialogues: Dictionary = h.donnees["dialogues"]
	var dites_ := {}
	for id: String in dialogues:
		for n: Dictionary in (dialogues[id]["noeuds"] as Dictionary).values():
			if String(n.get("qui", "")) in PARLEURS:
				for texte: String in [n["texte"]] + n.get("autres", []):
					dites_[[n["qui"], texte]] = id
	for id: String in h.donnees["bavardages"]:
		if id == "plus_rien":
			t._verifier((h.donnees["bavardages"][id] as Array).size() >= 3, "trop peu de façons de ne plus rien avoir à dire")
			continue
		for b: Dictionary in h.donnees["bavardages"][id]:
			for l: Array in b["lignes"]:
				t._verifier(not dites_.has([l[0], l[1]]) or l[0] == "René", "« %s » se dit deux fois" % l[1])
				t._verifier(l.size() < 3 or Perso.HUMEURS.has(l[2]), "« %s », mine inconnue : %s" % [l[1], l[-1]])
				dites_[[l[0], l[1]]] = "bavardages " + id
	for l: Array in Souvenir.RECIT:
		var m: PackedStringArray = String(l[1]).trim_suffix(" »").split(" : « ")
		dites_[[m[0], m[1]]] = "le souvenir"
	t._verifier(dites_.size() >= 115, "il n'y a que %d répliques" % dites_.size())
	for d: Array in dites_:
		t._verifier(String(d[1]).length() <= 158 and not String(d[1]).contains("—"), "%s : réplique trop longue ou mal ponctuée : « %s »" % [dites_[d], d[1]])
		t._verifier(d[1] == "…" or ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte(d[0], d[1])), "%s : pas de voix pour « %s »" % [dites_[d], d[1]])
	t._verifier((r.textes["nouvelles"] as Dictionary).has("grelot"), "la ville ne sait pas parler du grelot")


# --- La maison et ses gens ----------------------------------------------------------------------

func _places() -> void:
	t._verifier(MaisonAdam.COIN.distance_to(VRAIE_PLACE) < 2.5, "la Maison d'Adam n'est pas au coin de la place Sainte-Croix (%s)" % MaisonAdam.COIN)
	for id: String in BOIS + ["narcisse", "pixel_adam", "maison_main"]:
		t._verifier(h.pnj.has(id), "%s n'est pas là" % id)
	h.faits["Q05.soir"] = true
	for id: String in BOIS:
		var ici := _devant(id)
		t._verifier(not t._dans_un_batiment(ici), "%s : on se retrouverait dans un mur" % id)
		await t._aller(ici, 0.0, 30)
		t._verifier(joueur.is_on_floor(), "%s : pas de sol devant (%s, sol à %.2f, vitesse %s)" % [id, joueur.global_position, Relief.hauteur(ici.x, ici.z), joueur.velocity])
		t._verifier(h.proche == id, "devant %s, le jeu propose « %s »" % [id, h.proche])
	# Le mur est un mur : le roi qui fonce dessus n'entre pas.
	for k in 3:
		await t._aller(_devant(BOIS[k]), 0.0, 10)
		var vers: Vector3 = h.lieux[BOIS[k]] - joueur.global_position
		joueur.lacet = atan2(-vers.x, -vers.z)
		Input.action_press(&"avant")
		Input.action_press(&"courir")
		for f in 90:
			await t.get_tree().physics_frame
		Input.action_release(&"avant")
		Input.action_release(&"courir")
		t._verifier(not t._dans_un_batiment(joueur.global_position), "%s : le roi traverse le mur" % BOIS[k])


## Le jour, le bois dort : on le regarde, il ne dit rien, et personne ne s'appelle.
func _jour() -> void:
	maison._changer_l_heure(0)
	await _images(40)
	for id: String in BOIS:
		t._verifier(h.donnees["pnj"][id]["verbe"] == "regarder" and not (h.pnj[id].get_meta("etiquette") as Label3D).visible, "%s est réveillé en plein jour" % id)
		t._verifier(h.parler(id) and h.dialogue.ouvert, "%s ne se regarde pas" % id)
		t._verifier(not String(h.dialogue.noeuds[h.dialogue.courant].get("qui", "")) in PARLEURS, "%s parle en plein jour" % id)
		await t._derouler(h, 0)
	t._verifier(_etape() == "adam" or _etape() == "soir", "le jour, la quête avance toute seule (%s)" % _etape())
	# Aller devant la maison, puis demander le soir à Pixel.
	await t._aller(h.lieux["maison_adam"], 0.0, 40)
	t._verifier(_etape() == "soir", "arriver devant la maison ne compte pas (%s)" % _etape())
	await _parler("pixel_adam", 1)
	t._verifier(_etape() == "soir" and int(t.principal.ambiance) == 0, "refuser le soir le fait tomber quand même")
	await _parler("pixel_adam", 0)
	t._verifier(_etape() == "ecouter" and int(t.principal.ambiance) == 1, "Pixel ne fait pas venir le soir (%s)" % _etape())
	await _images(40)
	t._verifier(h.donnees["pnj"]["tricouillard"]["verbe"] == "parler au", "le soir venu, le Tricouillard dort encore")


# --- La quête, et ses deux fins -------------------------------------------------------------------

func _jusqu_au_nid() -> void:
	h.faits["Q05.adam"] = true
	h.faits["Q05.soir"] = true
	t._verifier(_etape() == "ecouter", "la quête n'attend pas le Tricouillard (%s)" % _etape())
	await _parler("tricouillard", 1)
	t._verifier(_etape() == "temoins", "le Tricouillard ne lance pas l'enquête (%s)" % _etape())
	# Les trois témoins, chacun son indice ; on peut leur poser toutes les questions avant de regarder.
	await _parler("adam_flute", [0, 2, 1])
	t._verifier(h.objets.has("plume_paon"), "le flûtiste garde la plume")
	await _parler("adam_cornemuse", [0, 1, 2])
	t._verifier(h.objets.has("grains_mais") and _etape() == "temoins", "le joueur de cornemuse garde les grains, ou deux témoins suffisent")


func _quete() -> void:
	await _jusqu_au_nid()
	await _parler("adam_couple", [1, 2, 0, 0])
	t._verifier(h.objets.has("paillette") and h.drapeaux.has("mains_jointes"), "les amoureux gardent la paillette, ou ne se donnent pas la main")
	t._verifier(_etape() == "coupable", "trois témoins ne suffisent pas (%s)" % _etape())
	await _parler("tricouillard", [0, 1, 2, 3])
	t._verifier(_etape() == "nid" and h.pnj["narcisse"].visible, "Narcisse n'est pas démasqué (%s)" % _etape())
	await _parler("narcisse", [2, 0])
	t._verifier(h.objets.has("grelot") and h.drapeaux.has("narcisse_rendu") and _etape() == "rendre", "Narcisse ne rend pas le grelot (%s)" % _etape())
	# La première fin : on lui rend son grelot en plastique, et il est heureux.
	await _parler("tricouillard", 0)
	t._verifier(h.drapeaux.has("grelot_rendu") and not h.objets.has("grelot") and not h.drapeaux.has("grelot_vrai"), "le grelot n'est pas rendu")
	t._verifier(_etape() == "memoire", "la maison n'attend pas (%s)" % _etape())
	t._verifier(r.nouvelles.has("grelot"), "personne ne parle du grelot retrouvé")
	# Le jour, la porte est froide ; le soir, elle montre.
	maison._changer_l_heure(0)
	await _parler("maison_main")
	t._verifier(_etape() == "memoire" and not t.principal.has_node("Cinematique"), "en plein jour, la maison montre tout de même")
	# La seconde fin : on dit la vérité, et l'on rend le bidule au pigeon.
	_au_debut()
	await _jusqu_au_nid()
	await _parler("adam_couple", [0, 1])
	t._verifier(not h.drapeaux.has("mains_jointes") and _etape() == "coupable", "on ne peut pas laisser les amoureux tranquilles")
	await _parler("tricouillard", 3)
	await _parler("narcisse", [0, 1])
	t._verifier(not h.drapeaux.has("narcisse_rendu") and _etape() == "rendre", "garder le secret de Narcisse ne marche pas")
	var avant: int = h.reputation
	await _parler("tricouillard", 1)
	t._verifier(h.drapeaux.has("grelot_vrai") and not h.drapeaux.has("grelot_rendu") and not h.objets.has("grelot") and h.reputation == avant + 2, "dire la vérité ne marche pas")
	t._verifier(_etape() == "memoire", "après la vérité, la maison n'attend pas (%s)" % _etape())
	await _images(40)
	t._verifier(maison.grelot.visible, "le bidule n'est pas retourné au musée")


# --- Le souvenir de la maison ---------------------------------------------------------------------

func _souvenir() -> void:
	for e in ["adam", "soir", "ecouter", "temoins.adam_flute", "temoins.adam_cornemuse", "temoins.adam_couple", "temoins", "coupable", "nid", "rendre"]:
		h.faits["Q05." + e] = true
	h.drapeaux["grelot_rendu"] = true
	await t._aller(h.lieux["maison_main"], 1.0, 30)
	await _images(40)
	t._verifier(_etape() == "memoire" and h.proche == "maison_main", "la porte n'est pas proposée (%s, « %s »)" % [_etape(), h.proche])
	var ville := {}
	for nom in Souvenir.A_CACHER:
		var n: Node3D = t.principal.find_child(nom, true, false)
		if n:
			ville[nom] = n.visible
	t._verifier(ville.size() >= 3, "la maison d'aujourd'hui n'est pas là où la scène la cherche (%s)" % [ville.keys()])
	var ecran: Viewport = joueur.get_viewport()          # dans le casque, le jeu a le sien
	var camera: Camera3D = ecran.get_camera_3d()
	await _parler("maison_main")
	t._verifier(await _attendre_que(func() -> bool: return t.principal.has_node("Cinematique"), 3.0), "le souvenir ne commence pas")
	await _images(90)
	t._verifier(ecran.get_camera_3d() != camera, "la scène n'a pas sa caméra")
	for nom in ville:
		t._verifier(not (t.principal.find_child(nom, true, false) as Node3D).visible, "%s reste là pendant le souvenir" % nom)
	# On peut passer : la ville revient comme elle était, et la maison parle.
	t.principal.get_node("Cinematique").terminer()
	t._verifier(await _attendre_que(func() -> bool: return not t.principal.has_node("Cinematique"), 8.0), "le souvenir ne se passe pas")
	await _images(10)
	for nom in ville:
		t._verifier((t.principal.find_child(nom, true, false) as Node3D).visible == ville[nom], "après le souvenir, %s ne revient pas" % nom)
	await t._attendre_dialogue(h)
	await t._derouler(h, 0)
	t._verifier(await _attendre_que(func() -> bool: return ecran.get_camera_3d() == camera, 3.0), "la caméra du roi ne revient pas")
	t._verifier(h.quetes.get("Q05", "") == "finie" and h.quetes.get("Q06", "") == "active", "la quête 5 ne finit pas, ou la suite ne s'annonce pas")
	t._verifier(h.objets.has("sceau_memoire"), "le sceau de Mémoire manque")


# --- Après ------------------------------------------------------------------------------------------

## Le soir, l'affaire finie, chacun a de quoi parler ; quand il n'a plus rien, il le dit, et ne recommence pas.
func _bavardages() -> void:
	h.quetes["Q05"] = "finie"
	h.quetes["Q06"] = "active"
	for e in ["adam", "soir", "ecouter", "temoins.adam_flute", "temoins.adam_cornemuse", "temoins.adam_couple", "temoins", "coupable", "nid", "rendre", "memoire"]:
		h.faits["Q05." + e] = true
	maison.regler()
	for id: String in BOIS + ["narcisse"]:
		var reserve: Array = h.donnees["bavardages"][id]
		var dits_ := {}
		for k in reserve.size() + 2:
			t._verifier(maison.bavarder(id), "%s n'a rien à dire du tout" % id)
			if not h.dialogue.ouvert:
				break
			var texte: String = h.dialogue.noeuds[h.dialogue.courant]["texte"]
			t._verifier(not dits_.has(texte), "%s redit « %s »" % [id, texte])
			dits_[texte] = true
			await t._derouler(h, 0)
		var possibles := reserve.filter(func(b: Dictionary) -> bool: return h._condition(b.get("si", "")))
		t._verifier(dits_.size() == possibles.size(), "%s a dit %d choses sur %d" % [id, dits_.size(), possibles.size()])


func _reprise() -> void:
	for e in ["adam", "soir", "ecouter", "temoins.adam_flute"]:
		h.faits["Q05." + e] = true
	h.objets["plume_paon"] = true
	h.sauvegarder()
	var lu: Dictionary = h._lire_sauvegarde()
	t._verifier((lu["faits"] as Dictionary).has("Q05.temoins.adam_flute") if lu["faits"] is Dictionary else "Q05.temoins.adam_flute" in lu["faits"], "la sauvegarde oublie un témoin")
	t._verifier(_etape() == "temoins", "la quête reprise au milieu ne sait plus où elle en est (%s)" % _etape())
	t._verifier(h.cibles().size() == 2 and not "adam_flute" in h.cibles(), "le guide renvoie chez un témoin déjà entendu (%s)" % [h.cibles()])
