extends "res://tests/test_gens.gd"
## Tests de la pêche et des coins (v50) : la quête du slip se joue de bout en bout au port de la Fontenelle, on rate de toutes
## les façons sans rien perdre, on pêche au bord de la Maine et jamais sur une place, les habitants qui tiennent boutique
## vendent et achètent, et chacun de ceux qui ont une place à eux s'y laisse aborder.
## Appelé par test_auto.gd avec --peche-seule ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=donnees,quete,rates,rives,boutiques,postes : seulement celles-là.

const Peche := preload("res://scripts/peche.gd")
const Coins := preload("res://scripts/coins.gd")
const Parties := preload("res://scripts/parties.gd")
const Apparence := preload("res://scripts/apparence.gd")

## Un bout de berge de la Maine, loin de tout le monde ; et une place sans eau.
const BERGE := Vector3(-322.8, 0, -114.7)
const PLACE := Vector3(266.0, 0, -60.0)
## Les répliques de quête de chacun (outils/gens/textes/20_port.txt, lignes « q »).
const REPLIQUES := {"franky": ["pret", "lecon", "botte", "chaise", "silure", "rate1", "rate2", "rate3", "a_pierre", "cadeau"], "pierre": ["appel", "encore", "touche", "silure", "rendu"]}
const OBJETS := ["pliant", "canne", "bernadette", "glaciere", "seau", "mat", "slip", "tente", "baraque", "kiosque", "cageot", "botte", "chaise", "ballon", "poisson", "brochet", "silure"]

var pe: Peche


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	r = h.rumeur
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	pe = h.peche
	bandes = JSON.parse_string(FileAccess.get_file_as_string(Sons.INDEX_DES_BANDES))
	seed(1502)
	var parties := {"donnees": _donnees, "quete": _quete, "rates": _rates, "rives": _rives, "boutiques": _boutiques, "postes": _postes}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			_table_rase()
			pe.ranger()
			pe.charger({})
			await (parties[nom] as Callable).call()
			print("peche : %s teste" % nom)


# --- Aides -------------------------------------------------------------------------------------------------------------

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
		joueur.lacet = atan2(-vers.x, -vers.z)       # dans le casque, le roi regarde où regarde le joueur
	await _images(images)


## Attend que quelqu'un ait pris sa place.
func _venir(id: String, secondes := 25.0) -> Object:
	for k in int(secondes * 4.0):
		if h.habitants.en_ville.has(id):
			break
		await _images(15)
		OS.delay_msec(4)
	return h.habitants.en_ville.get(id)


## À qui la touche E propose de parler.
func _cible() -> String:
	return String(h.curiosite[2].habitant) if not h.curiosite.is_empty() and h.curiosite[0] == "habitant" else ""


func _phase() -> int:
	return int(pe.get("_phase"))


func _jusqu_a(phase: int, secondes: float) -> bool:
	for k in int(secondes * 60.0):
		if _phase() == phase:
			return true
		await t.get_tree().process_frame
	return _phase() == phase


## Le choix du roi qui mène à la pêche, sinon le dernier (on prend congé).
func _vers_la_peche(l: Array) -> int:
	for q in l.size():
		if String(l[q].get("vers", l[q].get("suite", ""))).begins_with("peche_"):
			return q
	return l.size() - 1


## Une prise entière, d'un lancer de cette force. `main` dit à chaque image s'il faut mouliner ; sans elle on joue comme il
## faut, avec un quart de seconde de retard. `prise` force ce qui mord. Rend la phase où l'on s'arrête.
func _prendre(force := 0.5, main := Callable(), prise := "") -> int:
	if not await _jusqu_a(Peche.LANCER, 12.0):
		return _phase()
	await _images(24)        # (un appui dans le premier tiers de seconde ne compte pas)
	for k in 240:
		if absf(float(pe.get("_force")) - force) < 0.06:
			break
		await t.get_tree().process_frame
	pe.call("_appuye")
	if prise != "":
		pe.set("_prise", prise)
	if not await _jusqu_a(Peche.ATTENTE, 4.0):
		return _phase()
	pe.set("_attente", minf(float(pe.get("_attente")), 1.2))       # on n'a pas toute la journée
	if not await _jusqu_a(Peche.TOUCHE, 6.0):
		return _phase()
	await _images(12)
	pe.call("_appuye")
	var vu: Array[bool] = []
	for k in 70 * 60:
		if _phase() != Peche.COMBAT:
			break
		vu.append(bool(pe.get("_tire")))
		var tire: bool = vu[maxi(vu.size() - 16, 0)]
		pe.set("_appui", bool(main.call()) if main.is_valid() else (not tire and float(pe.get("_tension")) < 0.78))
		await t.get_tree().process_frame
	pe.set("_appui", false)
	if _phase() == Peche.SORTIE:
		await _jusqu_a(Peche.MONTRE, 3.0)
	return _phase()


## On a regardé la prise : on passe à la suite.
func _continuer() -> void:
	await _images(75)
	pe.call("_appuye")
	await _images(4)


## Ce que dit le carnet de pêche, dans le livre du roi (page des quêtes).
func _carnet() -> String:
	var livre: Node = t.principal.menu
	livre.ouvrir("quetes")
	await _images(20)
	var page: Node = livre._pages["quetes"]
	page.montrer("peche")
	await _images(3)
	var l := PackedStringArray()
	for c in page.find_children("*", "Label", true, false) + page.find_children("*", "Button", true, false):
		if c.is_visible_in_tree() and c.text != "":
			l.append(c.text)
	livre.fermer()
	await _images(20)
	return "\n".join(l)


func _repos() -> bool:
	return not pe.occupe() and not joueur.bloque and (Casque.en_ville() or (joueur.get("camera") as Camera3D).current)


const Casque := preload("res://scripts/casque.gd")


# --- Ce qui est écrit -----------------------------------------------------------------------------------------------------

func _donnees() -> void:
	var textes: Dictionary = pe.textes
	for cle in ["lancer", "attente", "touche", "souffle", "tire", "lourd", "montre"]:
		var c: Array = (textes["consignes"] as Dictionary).get(cle, [])
		t._verifier(c.size() == 2 and String(c[0]) != "" and String(c[1]) != "" and not String(c[1]).contains("E "), "consigne « %s » mal écrite" % cle)
	for cle in ["lancer", "attente", "touche", "tire", "casse", "echappe", "ranger"]:
		t._verifier(String((textes["titres"] as Dictionary).get(cle, "")) != "", "pas de titre « %s »" % cle)
	for cle in ["debut_quete", "trop_tot", "trop_tard", "casse", "echappe", "plein", "pas_d_eau", "pas_la_canne", "coin_vide", "chaise", "silure", "cadeau", "ranger"]:
		var l: Array = (textes["dits"] as Dictionary).get(cle, [])
		t._verifier(not l.is_empty() and l.all(func(x: String) -> bool: return x.length() > 8 and x.length() <= 170 and not x.contains("{")), "phrases « %s » mal écrites" % cle)
	var ordre: Array = textes["quete"]
	t._verifier(ordre.size() == 3 and ordre[-1] == "silure", "la quête ne finit pas par le silure")
	for id: String in textes["prises"]:
		var f: Dictionary = textes["prises"][id]
		t._verifier(ResourceLoader.exists("res://modeles/coin_%s.glb" % f["modele"]), "pas de modèle pour « %s »" % id)
		if float(f["chance"]) > 0.0:
			var a: Dictionary = s.article(id)
			t._verifier(not a.is_empty() and int(a.get("valeur", 0)) > 0 and not s.acheteurs(id).is_empty(), "« %s » ne se vend nulle part" % id)
			t._verifier(not (Apparence.objet(id).region.position == Apparence.objet("inconnu").region.position), "« %s » n'a pas son dessin dans le sac" % id)
	for id: String in ordre:
		t._verifier((textes["prises"] as Dictionary).has(id), "« %s » n'est pas une prise" % id)
	# Le carnet de pêche du livre : une étape par état de la quête ; pour chaque prise, un indice et un dessin.
	var carnet: Dictionary = textes.get("carnet", {})
	t._verifier((carnet.get("etapes", []) as Array).size() == 4 and String(carnet.get("intro", "")) != "", "le carnet de pêche n'a pas ses quatre étapes")
	t._verifier((carnet.get("fois", []) as Array).size() == 2 and String(carnet.get("inconnue", "")) != "", "le carnet de pêche ne sait pas compter")
	for id: String in textes["prises"]:
		var indice := String((carnet.get("indices", {}) as Dictionary).get(id, ""))
		t._verifier(indice.length() > 8 and indice.length() <= 32, "carnet : l'indice de « %s » manque, ou ne tient pas sur une ligne" % id)
		t._verifier(not (Apparence.objet(id).region.position == Apparence.objet("inconnu").region.position), "« %s » n'a pas son dessin dans le carnet" % id)
		t._verifier(pe.nom_de(id) != "", "« %s » n'a pas de nom" % id)
	var avis: String = h.guide.conseil("peche")
	t._verifier(avis != "" and ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte("Pixel", avis)), "Pixel n'a rien à dire du carnet de pêche")
	# Les objets des coins.
	for nom: String in OBJETS:
		var o := Coins.objet(nom)
		t._verifier(o != null and o.get_child_count() > 0, "l'objet « %s » est vide" % nom)
		if o:
			o.free()
	# Les articles de la quête : le slip ne se jette ni ne s'offre, la canne sert à pêcher.
	t._verifier(s.article("slip").has("garde") and float(s.article("slip").get("poids", 1.0)) < 0.2, "le slip de Pierre peut se perdre")
	t._verifier(String(s.article("canne").get("usage", "")) != "", "la canne ne sert à rien depuis le sac")
	for id in ["slip", "canne"]:
		t._verifier(not (Apparence.objet(id).region.position == Apparence.objet("inconnu").region.position), "« %s » n'a pas son dessin dans le sac" % id)
	t._verifier(Parties.RUBRIQUES.has("peche"), "la pêche n'est pas gardée dans les règnes")
	# Les répliques de quête, et leurs voix.
	var muettes := 0
	for id: String in REPLIQUES:
		var c: Cerveau = r.cerveaux.get(id)
		t._verifier(c != null, "%s n'existe pas" % id)
		if c == null:
			continue
		for cle: String in REPLIQUES[id]:
			var l: Array = (c.dit.get("quete", {}) as Dictionary).get(cle, [])
			t._verifier(not l.is_empty(), "%s n'a pas de réplique « %s »" % [id, cle])
			for x: String in l:
				t._verifier(x.length() <= 158, "%s, « %s » : bulle trop longue" % [id, cle])
				if not (bandes.get(id, {}) as Dictionary).has(Repliques.marque(x)):
					muettes += 1
					print("sans voix : %s, %s" % [id, x])
	t._verifier(muettes == 0, "%d répliques de quête sans voix" % muettes)
	for cle in ["slip_aide", "slip_lecon", "slip_rendu"]:
		t._verifier(not ((r.textes["roi"] as Dictionary).get(cle, []) as Array).is_empty(), "le roi n'a rien à dire pour « %s »" % cle)
	for cle in ["slip", "peche"]:
		t._verifier((r.textes["nouvelles"] as Dictionary).has(cle), "la nouvelle « %s » ne court pas la ville" % cle)


# --- La quête du slip ------------------------------------------------------------------------------------------------------

func _quete() -> void:
	var port: Dictionary = h.coins.port
	t._verifier(not port.is_empty(), "le port n'a pas son coin de pêche")
	if port.is_empty():
		return
	await _poser((port["roi"] as Vector3) + Vector3(2.5, 0, 2.5))
	t.principal.arriver()
	var pierre: Object = await _venir("pierre")
	var franky: Object = await _venir("franky")
	t._verifier(pierre != null and franky != null, "Franky et Pierre ne sont pas à la pêche")
	if pierre == null or franky == null:
		return
	t._verifier(pierre.noeud.global_position.distance_to(franky.noeud.global_position) < 2.0, "Franky et Pierre ne sont pas côte à côte")
	for m: Object in [pierre, franky]:
		var d := pe.rive(m.noeud.global_position.x, m.noeud.global_position.z)
		t._verifier(d < 0.0 and d > -4.0, "%s n'est pas assis au bord de l'eau (%.1f m)" % [m.habitant, d])
	t._verifier(not pe.au_port() and not pe.au_bord(), "on pêche sans canne")
	t._verifier(not (h.coins.get("_drapeau") as Node3D).visible and h.coins.get("_chaise") == null, "le mât a déjà son drapeau, ou la berge sa chaise")
	# Le livre du roi en parle déjà : c'est par lui qu'on apprend que le port existe, et la pelote y mène.
	var lu_au_livre := await _carnet()
	t._verifier(lu_au_livre.contains("0 sur 8") and lu_au_livre.contains("Fontenelle") and lu_au_livre.contains("Me guider"), "le carnet de pêche n'annonce pas la quête : %s" % lu_au_livre.left(200))
	t._verifier(lu_au_livre.count(String(pe.textes["carnet"]["inconnue"])) == 8, "le carnet montre des prises que le roi n'a pas faites")
	t._verifier(String(h.habitants.but("pierre").get("cle", "")) == "gens:pierre" and (h.habitants.but("pierre")["ou"] as Vector3).distance_to(pierre.noeud.global_position) < 3.0, "la pelote ne mène pas à Pierre")
	# Pierre demande, Franky prête Bernadette.
	await _poser(pierre.noeud.global_position + (-pierre.noeud.global_basis.z) * 0.2 + pierre.noeud.global_basis.x * 1.3)
	t._verifier(_cible() == "pierre", "E ne propose pas de parler à Pierre, mais à « %s »" % _cible())
	t._verifier(h.agir() and h.dialogue.ouvert, "Pierre ne répond pas")
	var lu := "\n".join(await _suivre_le_dialogue(_vers_la_peche))
	t._verifier(pe.quete == 1, "Franky n'a pas prêté sa canne")
	t._verifier(lu.contains("Bernadette") and lu.contains("Louet"), "la demande de Pierre est tronquée")
	await _images(10)
	t._verifier(String(h.bandeau.text).contains("pliant"), "personne ne dit où s'installer : « %s »" % h.bandeau.text)
	# Franky redonne la leçon tant qu'on n'a rien pris.
	await _poser(franky.noeud.global_position + (-franky.noeud.global_basis.z) * 0.2 - franky.noeud.global_basis.x * 1.3)
	t._verifier(_cible() == "franky", "E ne propose pas de parler à Franky, mais à « %s »" % _cible())
	t._verifier(h.agir() and h.dialogue.ouvert, "Franky ne répond pas")
	lu = "\n".join(await _suivre_le_dialogue(_vers_la_peche))
	t._verifier(lu.contains("moulinez"), "Franky ne redonne pas la leçon")
	t._verifier(pe.quete == 1, "la leçon change la quête")
	# Au pliant libre : pêcher passe avant « parler à Pierre », qui est à un pas.
	await _poser((port["roi"] as Vector3) + Vector3(0.5, 0, 0.4))
	t._verifier(pe.au_port() and String(h.get("_action")) == "pêcher", "au pliant, E propose « %s »" % h.get("_action"))
	t._verifier(h.agir() and pe.occupe() and joueur.bloque, "la partie de pêche ne commence pas")
	t._verifier(joueur.global_position.distance_to(port["roi"]) < 0.4, "le roi n'est pas devant son pliant")
	t._verifier(not h.agir() or pe.occupe(), "E fait autre chose pendant la pêche")
	var noms: Array = pe.textes["quete"]
	for k in noms.size():
		var fin := await _prendre(0.8)
		t._verifier(fin == Peche.MONTRE and String(pe.get("_prise")) == noms[k], "prise n° %d : « %s » attendu, « %s » au bout, phase %d" % [k + 1, noms[k], pe.get("_prise"), fin])
		if fin != Peche.MONTRE:
			pe.ranger()
			return
		t._verifier(String(h.bandeau.text).begins_with("Franky"), "Franky ne dit rien de la prise « %s »" % noms[k])
		t._verifier(String((pe.get("_titre") as Label).text).length() > 6, "la prise « %s » n'a pas de nom à l'écran" % noms[k])
		if k == 0:
			t._verifier(int(s.sac.get("botte", 0)) == 1 and pe.sorties == 1, "la botte n'est pas dans le sac")
		elif k == 1:
			t._verifier(pe.sorties == 2, "la chaise ne compte pas")
		else:
			t._verifier(pe.quete == 2 and int(s.sac.get("slip", 0)) == 1, "le slip n'est pas dans le sac")
			t._verifier(pe.get("_slip") != null, "le silure n'a pas le slip à la moustache")
		await _continuer()
		if k == 1:
			t._verifier(h.coins.get("_chaise") != null, "la chaise ne sèche pas sur la berge")
	t._verifier(_phase() == Peche.RELACHE, "le silure ne repart pas à l'eau")
	t._verifier(await _jusqu_a(Peche.REPOS, 6.0), "la partie de pêche ne finit pas")
	await _images(12)
	t._verifier(_repos() and not h.occupe(), "le roi ne retrouve pas ses jambes après le silure")
	t._verifier(String(h.bandeau.text).contains("Pierre"), "personne ne dit de rendre le slip : « %s »" % h.bandeau.text)
	t._verifier(not pe.au_port() and not pe.au_bord(), "on pêche encore sans avoir rendu le slip")
	t._verifier(pe.especes() == 3 and int(pe.prises.get("silure", 0)) == 1 and int(pe.prises.get("chaise", 0)) == 1, "le carnet ne compte pas la botte, la chaise et le silure : %s" % [pe.prises])
	# Le slip ne se donne à personne d'autre, et ne se jette pas.
	var causerie := Causerie.new(r.cerveaux["franky"], r, h)
	t._verifier(not "slip" in causerie.call("_a_offrir"), "on peut offrir le slip de Pierre à Franky")
	# Franky n'en veut pas.
	await _poser(franky.noeud.global_position + (-franky.noeud.global_basis.z) * 0.2 - franky.noeud.global_basis.x * 1.3)
	t._verifier(h.agir() and h.dialogue.ouvert, "Franky ne répond plus")
	lu = "\n".join(await _suivre_le_dialogue(_vers_la_peche))
	t._verifier(lu.contains("Rendez-le-lui") and pe.quete == 2 and int(s.sac.get("slip", 0)) == 1, "Franky prend le slip de Pierre")
	# Pierre le reconnaît : le slip monte au mât, Bernadette est au roi.
	var lien := float((r.cerveaux["pierre"] as Cerveau).lien)
	await _poser(pierre.noeud.global_position + (-pierre.noeud.global_basis.z) * 0.2 + pierre.noeud.global_basis.x * 1.3)
	t._verifier(_cible() == "pierre" and h.agir() and h.dialogue.ouvert, "Pierre ne répond plus")
	lu = "\n".join(await _suivre_le_dialogue(_vers_la_peche))
	t._verifier(pe.quete == 3 and int(s.sac.get("canne", 0)) == 1 and int(s.sac.get("slip", 0)) == 0, "le slip rendu, la canne n'est pas au roi (quête %d, sac %s)" % [pe.quete, s.sac])
	t._verifier(lu.contains("drapeau") and lu.contains("Marinette"), "la fin de la quête est tronquée")
	t._verifier((h.coins.get("_drapeau") as Node3D).visible, "le slip ne flotte pas au mât")
	t._verifier(float((r.cerveaux["pierre"] as Cerveau).lien) > lien + 15.0, "Pierre n'est pas plus ami qu'avant")
	await _images(10)
	t._verifier(String(h.bandeau.text).contains("Bernadette"), "personne ne dit que la canne est au roi : « %s »" % h.bandeau.text)
	lu_au_livre = await _carnet()
	t._verifier(lu_au_livre.contains("3 sur 8") and lu_au_livre.contains("mât") and not lu_au_livre.contains("Me guider"), "le carnet de pêche ne dit pas que le slip est rendu : %s" % lu_au_livre.left(200))
	t._verifier(lu_au_livre.contains("Silure") and lu_au_livre.contains("Chaise de jardin") and lu_au_livre.contains("Botte"), "le carnet ne nomme pas les trois prises de la quête")
	# Plus rien à demander : la conversation redevient ordinaire.
	t._verifier(pe.affaire("pierre").is_empty() and pe.affaire("franky").is_empty(), "la quête finie, on en parle encore")
	# La sauvegarde garde tout : le drapeau, la chaise, la canne.
	h.sauvegarder()
	var garde: Dictionary = h._lire_sauvegarde()
	t._verifier(garde.get("peche") is Dictionary and int((garde["peche"] as Dictionary).get("quete", 0)) == 3, "la sauvegarde oublie la pêche")
	pe.charger({})
	t._verifier(pe.quete == 0 and not (h.coins.get("_drapeau") as Node3D).visible and h.coins.get("_chaise") == null, "un règne neuf garde le drapeau ou la chaise")
	pe.charger(garde.get("peche", {}))
	t._verifier(pe.quete == 3 and (h.coins.get("_drapeau") as Node3D).visible and h.coins.get("_chaise") != null, "le règne repris n'a plus son drapeau ni sa chaise")
	pe.charger({"quete": 9, "sorties": -4, "prises": {"gardon": 3, "licorne": 2}})
	t._verifier(pe.quete == 3 and pe.sorties == 0 and pe.prises == {"gardon": 3}, "un règne de travers n'est pas redressé : %s" % [pe.etat()])
	# Au même pliant, avec sa canne à soi : de vrais poissons, et Franky commente toujours.
	await _poser((port["roi"] as Vector3) + Vector3(0.5, 0, 0.4))
	t._verifier(pe.au_port() and String(h.get("_action")) == "pêcher", "la quête finie, on ne pêche plus au pliant (« %s »)" % h.get("_action"))
	t._verifier(h.agir() and pe.occupe(), "la partie de pêche ne recommence pas")
	var fin := await _prendre(0.3)
	t._verifier(fin == Peche.MONTRE and (pe.textes["prises"] as Dictionary).has(pe.get("_prise")) and not pe.get("_prise") in ["chaise", "silure"], "après la quête, il sort encore « %s »" % pe.get("_prise"))
	pe.call("_vouloir_ranger")
	await _images(10)
	t._verifier(_repos(), "le roi ne retrouve pas ses jambes")


# --- Les ratés ---------------------------------------------------------------------------------------------------------------

func _rates() -> void:
	pe.charger({"quete": 3})
	s.sac = {"canne": 1}
	await _poser(BERGE)
	t.principal.arriver()
	await _images(30)
	pe.call("_voir_la_rive")
	t._verifier(bool(pe.get("_bord")), "pas d'eau au bord de la Maine")
	t._verifier(pe.commencer(true) and pe.occupe(), "la canne ne sort pas du sac")
	# Trop tôt : on relève une ligne vide.
	await _jusqu_a(Peche.LANCER, 3.0)
	await _images(30)
	pe.call("_appuye")
	t._verifier(await _jusqu_a(Peche.ATTENTE, 4.0), "le bouchon ne se pose pas")
	t._verifier(pe.rive((pe.get("_bouchon") as Node3D).position.x, (pe.get("_bouchon") as Node3D).position.z) > 0.0, "le bouchon est tombé sur la berge")
	await _images(60)
	pe.call("_appuye")
	t._verifier(_phase() == Peche.LANCER and int(pe.get("_ratees")) == 1, "relever trop tôt ne fait rien")
	# Trop tard : il revient, sans qu'on relance.
	await _images(30)
	pe.call("_appuye")
	pe.set("_prise", "brochet")
	await _jusqu_a(Peche.ATTENTE, 4.0)
	pe.set("_attente", 0.5)
	t._verifier(await _jusqu_a(Peche.TOUCHE, 3.0), "rien ne mord")
	t._verifier(await _jusqu_a(Peche.ATTENTE, Peche.FERRAGE + 1.0), "la touche dure toujours")
	t._verifier(int(pe.get("_ratees")) == 2 and String(pe.get("_prise")) == "brochet", "le poisson raté ne revient pas")
	# Il casse : on mouline pendant qu'il tire.
	t._verifier(await _jusqu_a(Peche.TOUCHE, 5.0), "il ne revient pas mordre")
	pe.call("_appuye")
	for k in 60 * 30:
		if _phase() != Peche.COMBAT:
			break
		pe.set("_appui", true)
		await t.get_tree().process_frame
	pe.set("_appui", false)
	t._verifier(_phase() == Peche.LANCER and int(pe.get("_ratees")) == 3 and int(s.sac.get("brochet", 0)) == 0, "mouliner sans relâche ne casse rien (phase %d)" % _phase())
	t._verifier(String((pe.get("_titre") as Label).text) == String(pe.textes["titres"]["casse"]), "rien ne dit que le fil a cassé")
	# Il se décroche : on ne mouline jamais.
	var fin := await _prendre(0.5, func() -> bool: return false, "brochet")
	t._verifier(fin == Peche.LANCER and int(pe.get("_ratees")) == 4 and int(s.sac.get("brochet", 0)) == 0, "ne jamais mouliner ne décroche rien (phase %d)" % fin)
	# Un brochet bien mené, lui, vient.
	fin = await _prendre(0.9, Callable(), "brochet")
	t._verifier(fin == Peche.MONTRE and int(s.sac.get("brochet", 0)) == 1 and int(pe.prises.get("brochet", 0)) == 1, "le brochet bien mené ne vient pas (phase %d)" % fin)
	# Sac trop lourd : la prise repart, et on le dit.
	await _continuer()
	s.sac["brochet"] = 40
	fin = await _prendre(0.2, Callable(), "gardon")
	t._verifier(fin == Peche.MONTRE and int(s.sac.get("gardon", 0)) == 0, "un sac plein prend encore du poisson")
	t._verifier(String(h.bandeau.text) in (pe.textes["dits"]["plein"] as Array), "personne ne dit que le sac est plein : « %s »" % h.bandeau.text)
	s.sac = {"canne": 1}
	# On range à tout moment, sans rien casser.
	for phase: int in [Peche.MONTRE, Peche.LANCER, Peche.ATTENTE, Peche.COMBAT]:
		if not pe.occupe():
			pe.commencer(true)
		if phase == Peche.ATTENTE or phase == Peche.COMBAT:
			await _jusqu_a(Peche.LANCER, 3.0)
			await _images(30)
			pe.call("_appuye")
			await _jusqu_a(Peche.ATTENTE, 4.0)
		if phase == Peche.COMBAT:
			pe.set("_attente", 0.2)
			await _jusqu_a(Peche.TOUCHE, 3.0)
			pe.call("_appuye")
			await _images(20)
		t._verifier(_phase() == phase, "on n'arrive pas à la phase %d (on est à %d)" % [phase, _phase()])
		pe.call("_vouloir_ranger")
		await _images(8)
		t._verifier(_repos() and not h.occupe(), "ranger la canne en phase %d laisse le roi planté" % phase)
	t._verifier(pe.get("_canne") == null and pe.get("_ecran") == null, "la canne ou l'écran restent après la pêche")


# --- Partout où il y a de l'eau -----------------------------------------------------------------------------------------------

func _rives() -> void:
	pe.charger({"quete": 3})
	s.sac = {"canne": 1}
	# Sur une place, rien : ni bouton, ni lancer depuis le sac.
	await _poser(PLACE)
	t.principal.arriver()
	await _images(40)
	t._verifier(not pe.au_bord() and String(h.get("_action")) != "pêcher", "on pêche sur une place")
	pe.depuis_le_sac()
	await _images(6)
	t._verifier(not pe.occupe(), "la canne sort du sac sans eau")
	# Sans la canne, pas davantage au bord de l'eau.
	await _poser(BERGE)
	t.principal.arriver()
	await _images(40)
	var eau: Vector3 = Vector3.ZERO
	pe.call("_voir_la_rive")
	eau = pe.get("_bord_cap")
	t._verifier(bool(pe.get("_bord")) and eau.length() > 0.9, "la berge de la Maine n'a pas d'eau")
	s.sac = {}
	await _poser(BERGE, eau)
	t._verifier(not pe.au_bord() and String(h.get("_action")) != "pêcher", "on pêche sans canne")
	s.sac = {"canne": 1}
	# Dos à l'eau, le bouton ne vient pas ; face à l'eau, il vient.
	await _poser(BERGE, -eau, 40)
	t._verifier(not pe.au_bord() and String(h.get("_action")) != "pêcher", "dos à l'eau, E propose de pêcher")
	await _poser(BERGE, eau, 40)
	t._verifier(pe.au_bord() and String(h.get("_action")) == "pêcher", "face à l'eau, E propose « %s »" % h.get("_action"))
	# Depuis le sac, livre ouvert, même dos à l'eau.
	await _poser(BERGE, -eau, 40)
	t.principal.menu.ouvrir("sac")
	await _images(20)
	s.utiliser("canne")
	await _images(20)
	t._verifier(not t.principal.menu.ouvert and pe.occupe(), "« Pêcher », depuis le sac, ne lance rien")
	t._verifier((-(joueur.get("corps_visuel") as Node3D).global_basis.z).dot(eau) > 0.9, "le roi ne se tourne pas vers l'eau")
	# Six prises d'affilée : tout va dans le sac, et le coin s'épuise.
	var attentes: Array[float] = []
	var total := 0
	for k in 6:
		if not await _jusqu_a(Peche.LANCER, 12.0):
			break
		await _images(24)
		for q in 240:
			if absf(float(pe.get("_force")) - (0.15 if k < 5 else 0.95)) < 0.06:
				break
			await t.get_tree().process_frame
		pe.call("_appuye")
		attentes.append(float(pe.get("_attente")))
		var loin := float(pe.get("_loin"))
		t._verifier((loin < 6.0) == (k < 5), "la force du lancer ne change pas la distance (%.1f m)" % loin)
		await _jusqu_a(Peche.ATTENTE, 4.0)
		var b: Vector3 = (pe.get("_bouchon") as Node3D).position
		t._verifier(pe.rive(b.x, b.z) > 0.0 and absf(b.y - Relief.hauteur(b.x, b.z)) < 0.3, "le bouchon n'est pas sur l'eau (%.1f m de la rive)" % pe.rive(b.x, b.z))
		pe.set("_attente", 0.4)
		await _jusqu_a(Peche.TOUCHE, 3.0)
		pe.call("_appuye")
		var vu: Array[bool] = []
		for q in 70 * 60:
			if _phase() != Peche.COMBAT:
				break
			vu.append(bool(pe.get("_tire")))
			pe.set("_appui", not vu[maxi(vu.size() - 16, 0)] and float(pe.get("_tension")) < 0.78)
			await t.get_tree().process_frame
		pe.set("_appui", false)
		if _phase() == Peche.SORTIE:
			await _jusqu_a(Peche.MONTRE, 3.0)
			total += 1
			await _continuer()
	var dans_le_sac := 0
	for id: String in s.sac:
		if id != "canne":
			dans_le_sac += int(s.sac[id])
			t._verifier((pe.textes["prises"] as Dictionary).has(id) and float(pe.textes["prises"][id]["chance"]) > 0.0, "« %s » sort de la Maine" % id)
	t._verifier(total >= 5 and dans_le_sac == total, "%d prises sur 6, %d dans le sac" % [total, dans_le_sac])
	t._verifier(attentes.size() == 6 and attentes[5] > attentes[0] - 3.4 + 5.0 * Peche.MEFIANCE - 0.01, "le coin ne s'épuise pas : %s" % [attentes])
	pe.call("_vouloir_ranger")
	await _images(8)
	t._verifier(_repos(), "le roi ne retrouve pas ses jambes")
	t._verifier(r.nouvelles.has("peche"), "la ville ne sait pas que le roi pêche")
	# Le bob de pêcheur presse le poisson.
	t._verifier(float(s.effet_habits("peche", 1.0)) == 1.0, "le poisson se presse sans bob")
	# Le long des rives de la carte, là où le roi peut se tenir : le bouchon tombe toujours dans l'eau.
	var vus := 0
	var bons := 0
	for k in 600:
		if vus >= 14:
			break
		var x := randf_range(-900.0, 2400.0)
		var z := randf_range(-900.0, 7600.0)
		var d := pe.rive(x, z)
		if d > -1.5 or d < -70.0:
			continue
		# De là, on descend vers l'eau, jusqu'à deux ou trois pas de la rive.
		for q in 4:
			var pente := Vector2(pe.rive(x + 4.0, z) - pe.rive(x - 4.0, z), pe.rive(x, z + 4.0) - pe.rive(x, z - 4.0))
			if pente.length() < 0.2:
				break
			pente = pente.normalized()
			x += pente.x * (-d - 2.5)
			z += pente.y * (-d - 2.5)
			d = pe.rive(x, z)
		if d > -1.5 or d < -3.5 or not Relief.dehors(Vector3(x, 0, z)):
			continue
		vus += 1
		await _poser(Vector3(x, 0, z), Vector3.ZERO, 14)
		if not joueur.is_on_floor():
			continue
		pe.call("_voir_la_rive")
		if not bool(pe.get("_bord")):
			continue
		bons += 1
		var cap: Vector3 = pe.get("_bord_cap")
		for loin: float in [Peche.LANCER_COURT, Peche.LANCER_LONG]:
			var p: Vector3 = joueur.global_position + cap * loin
			t._verifier(pe.rive(p.x, p.z) > 0.0, "à (%d, %d), un lancer de %.1f m tombe sur la terre" % [x, z, loin])
	print("peche : %d rives essayées, %d où l'on peut lancer" % [vus, bons])
	t._verifier(vus >= 8 and bons >= 3, "presque aucune rive où pêcher : %d sur %d" % [bons, vus])


# --- Les boutiques des habitants ----------------------------------------------------------------------------------------------

func _boutiques() -> void:
	var boutiques: Dictionary = s.donnees["boutiques"]
	# Celles que tient un habitant des rues, et non un personnage de l'histoire.
	var tenues := (boutiques.keys() as Array).filter(func(id: String) -> bool: return r.cerveaux.has(id) and not (h.donnees["pnj"] as Dictionary).has(id))
	t._verifier(tenues.size() >= 12, "seulement %d boutiques tenues par des habitants" % tenues.size())
	# Deux d'entre eux vendent en marchant : on fait affaire quand on les croise.
	var postees := tenues.filter(func(id: String) -> bool: return id in h.habitants.postes)
	t._verifier(postees.size() >= tenues.size() - 2, "%d marchands sans place : %s" % [tenues.size() - postees.size(), tenues.filter(func(id: String) -> bool: return not id in postees)])
	for id: String in tenues:
		var b: Dictionary = boutiques[id]
		t._verifier(String(b.get("titre", "")) != "" and not ((b["vend"] as Array) + (b["achete"] as Array)).is_empty(), "la boutique de %s est vide" % id)
		for a: String in b["vend"]:
			t._verifier(int(s.article(a).get("prix", 0)) > 0, "%s vend « %s », qui n'a pas de prix" % [id, a])
		for a: String in b["achete"]:
			t._verifier(int(s.article(a).get("valeur", 0)) > 0, "%s achète « %s », qui ne vaut rien" % [id, a])
		t._verifier(s.marchand(id) != id and s.marchand(id) != "", "%s n'a pas de nom sur son étal" % id)
	# Chacun de ceux qui ont leur place, pour de bon : on l'aborde, sa boutique s'ouvre, on lui achète de tout.
	for id: String in postees:
		var b: Dictionary = boutiques[id]
		var ou: Vector3 = h.habitants.place_de(id)
		await _poser(ou + Vector3(3.0, 0, 3.0))
		t.principal.arriver()
		h.guide.suivre(h.habitants.but(id))        # celui qu'on cherche attend à toute heure
		var m: Object = await _venir(id)
		t._verifier(m != null, "%s n'est pas à sa place" % id)
		if m == null:
			continue
		await _poser(m.noeud.global_position + (-m.noeud.global_basis.z) * 1.7, m.noeud.global_basis.z, 30)
		t._verifier(_cible() == id, "on ne peut pas aborder %s à son comptoir (E propose « %s »)" % [id, h.get("_action")])
		t._verifier(String(s.call("_commercant")) == id and s.seconde_action().contains("acheter"), "%s ne propose pas sa boutique" % id)
		s.argent = 5000
		s.sac = {"gardon": 2, "perche": 1}
		s.ouvrir(id)
		await _images(12)
		t._verifier(s.ouvert and s.boutique == id, "la boutique de %s ne s'ouvre pas" % id)
		t._verifier(String(s.get("_titre").text) == String(b["titre"]), "l'étal de %s s'appelle « %s »" % [id, s.get("_titre").text])
		for a: String in b["vend"]:
			var avant := int(s.argent)
			t._verifier(s.acheter(a) and int(s.sac.get(a, 0)) == 1 and int(s.argent) < avant, "%s ne vend pas « %s »" % [id, a])
		if id == "poissonniere":
			var avant := int(s.argent)
			t._verifier(s.vendre("gardon") and s.vendre("perche") and int(s.argent) == avant + int(s.article("gardon")["valeur"]) + int(s.article("perche")["valeur"]), "Marinette n'achète pas le poisson")
		s.rafraichir()
		await _images(4)
		s.fermer()
		await _images(10)
		t._verifier(not s.ouvert and not joueur.bloque, "la boutique de %s ne se referme pas" % id)
		var nom: Node = m.modele.get_node_or_null("Nom")
		t._verifier(nom == null or (nom as Node3D).visible, "%s a perdu son étiquette" % id)
		h.guide.cesser()
	# Sur la carte du roi.
	var livre: CanvasLayer = t.principal.menu
	livre.ouvrir("carte")
	for k in 90:
		if livre.visible:
			break
		await t.get_tree().process_frame
	t._verifier(livre.visible, "la carte du roi ne s'ouvre pas")
	if not livre.visible:
		return
	var page: Control = livre._pages["carte"]
	var montres: Array = page.call("_marchands", postees)
	t._verifier(montres.size() == postees.size(), "la carte ne montre que %d des %d boutiques des habitants" % [montres.size(), postees.size()])
	page.montrer_les_marchands(s.acheteurs("gardon"), "Où vendre un gardon")
	await _images(6)
	var lu := PackedStringArray()
	for l in page.find_children("*", "Label", true, false) + page.find_children("*", "Button", true, false):
		if (l as Control).is_visible_in_tree() and String(l.text) != "":
			lu.append(l.text)
	t._verifier("\n".join(lu).contains("Poissonnerie"), "la carte ne dit pas où vendre un gardon : %s" % [lu])
	livre.fermer()
	await _images(4)


# --- Ceux qui ont une place -----------------------------------------------------------------------------------------------------

func _postes() -> void:
	var postes: Array = h.habitants.postes
	t._verifier(postes.size() >= 44, "seulement %d habitants ont une place" % postes.size())
	for id: String in postes:
		var ou: Vector3 = h.habitants.place_de(id)
		t._verifier(Relief.dehors(ou) and absf(ou.y - Relief.hauteur(ou.x, ou.z)) < 0.6, "%s n'a pas les pieds sur terre" % id)
		t._verifier(pe.rive(ou.x, ou.z) < 0.0, "%s a sa place dans l'eau" % id)
	# Ceux des coins : derrière leur comptoir, assis sur leur cageot, devant leur tente, sur la piste de danse, au bord du trou.
	for id: String in ["friturier", "kiosquiere", "leandre", "bruno", "suzon", "leon", "selim", "lulu", "basile", "gilbert", "bebert", "camille", "justin", "arsene", "abel",
			"celeste"]:
		if not id in postes:
			t._verifier(false, "%s n'a pas de place" % id)
			continue
		var ou: Vector3 = h.habitants.place_de(id)
		# L'astronome ne sort que la nuit.
		var de_nuit: bool = (h.rumeur.cerveaux[id] as Object).fiche["heures"] == "nuit"
		if de_nuit:
			t.principal.ambiance = 2
			t.principal.appliquer_ambiance()
		await _poser(ou + Vector3(3.0, 0, 3.0))
		t.principal.arriver()
		h.guide.suivre(h.habitants.but(id))        # celui qu'on cherche attend à toute heure
		var m: Object = await _venir(id)
		if de_nuit:
			t.principal.ambiance = 0
			t.principal.appliquer_ambiance()
		t._verifier(m != null, "%s n'est pas à sa place" % id)
		if m == null:
			continue
		t._verifier(m.noeud.global_position.distance_to(ou) < 0.6, "%s n'est pas à sa place (%.1f m)" % [id, m.noeud.global_position.distance_to(ou)])
		await _poser(m.noeud.global_position + (-m.noeud.global_basis.z) * 1.7, m.noeud.global_basis.z, 30)
		t._verifier(joueur.global_position.distance_to(m.noeud.global_position) < 2.6, "on ne tient pas devant %s : le roi est repoussé à %.1f m" % [id, joueur.global_position.distance_to(m.noeud.global_position)])
		t._verifier(_cible() == id, "on ne peut pas aborder %s (E propose « %s »)" % [id, h.get("_action")])
		if _cible() == id:
			t._verifier(h.agir() and h.dialogue.ouvert, "%s ne répond pas" % id)
			await _suivre_le_dialogue()
			await _images(6)
		var la: Vector3 = m.noeud.global_position
		await _images(120)
		t._verifier(h.habitants.en_ville.has(id) and m.noeud.global_position.distance_to(la) < 0.3, "%s quitte sa place" % id)
		h.guide.cesser()
	# Et devant chacun, ou presque, il y a la place pour celui qui vient le voir (la visite, habitants._ou_recevoir).
	var sans := PackedStringArray()
	for id: String in postes:
		if id in h.habitants.SANS_VISITE:
			continue
		var angle := float((h.rumeur.cerveaux[id] as Object).fiche["poste"]["angle"])
		var ou: Vector3 = h.habitants.place_de(id)
		await _poser(ou + Vector3(sin(angle), 0, cos(angle)) * 30.0, Vector3.ZERO, 4)      # le roi derrière lui, à trente mètres : le coin est bâti
		t.principal.arriver()
		for k in 6:
			await t.get_tree().physics_frame
		var place: Vector3 = h.habitants._ou_recevoir(id)
		if not place.is_finite():
			sans.append(id)
			continue
		var entre := Vector2(place.x - ou.x, place.z - ou.z).length()
		t._verifier(entre > 0.7 and entre < 2.8 and pe.rive(place.x, place.z) < -0.5, "celui qui vient voir %s serait mal placé (à %.1f m)" % [id, entre])
	print("peche : %d habitants ont une place ; pas de quoi recevoir chez %d (%s)" % [postes.size(), sans.size(), ", ".join(sans)])
	t._verifier(sans.size() <= 3, "%d habitants n'ont pas de quoi recevoir : %s" % [sans.size(), ", ".join(sans)])
