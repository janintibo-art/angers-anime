extends RefCounted
## Tests des transports (v34) : arrêts, bus, tram, contrôle des tickets, taxi, gare, sauvegarde.
## Appelé par test_auto.gd avec --transports-seuls ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=arrets,bus,tram,controle,taxi,courses,gare,sauvegarde : seulement celles-là.
## --arrets=Molière,La_Roseraie : la partie « arrets » s'en tient à ces arrêts-là.

const Reseau := preload("res://scripts/reseau.gd")
const Relief := preload("res://scripts/relief.gd")
const Sons := preload("res://scripts/sons.gd")

var t: Node             # test_auto.gd
var h: Node             # l'histoire
var s: CanvasLayer      # la survie
var tr_: CanvasLayer    # les transports
var vie: Node3D
var joueur: CharacterBody3D


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	tr_ = s.transports
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	h.drapeaux["guet_explique"] = true
	var parties := {"arrets": _arrets, "bus": _bus, "tram": _tram, "controle": _controle, "taxi": _taxi,
		"courses": _courses, "gare": _gare, "sauvegarde": _sauvegarde}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await _table_rase()
			await (parties[nom] as Callable).call()
			print("transports : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

func _attendre(secondes: float) -> void:
	for f in int(secondes * 60.0):
		await t.get_tree().physics_frame


func _jusqu_a(condition: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if condition.call():
			return true
		await t.get_tree().physics_frame
	return condition.call()


func _table_rase() -> void:
	s.fermer()
	s.guet.oublier(false)
	s.guet.vider()
	s.guet._prochaine_ronde = INF
	s.charger({"faim": 80, "energie": 90, "argent": 3000, "sac": {}, "ecus_vendus": 0})
	tr_.charger({})
	await _attendre(0.3)


## Bâtit le quartier où l'on va poser le roi, s'il est au sud.
func _batir(p: Vector3) -> void:
	if t.principal._batir_un_lieu(p):
		await t.get_tree().physics_frame
		await t.get_tree().physics_frame


func _poser_le_roi(p: Vector3) -> void:
	await _batir(p)
	joueur.global_position = p + Vector3(0, 0.12, 0)
	joueur.velocity = Vector3.ZERO
	await _attendre(0.12)
	await t.get_tree().process_frame
	await t.get_tree().process_frame


func _mobile(sorte: String, rang := 0) -> Object:
	var n := 0
	for m in vie.mobiles:
		if m.sorte == sorte:
			if n == rang:
				return m
			n += 1
	return null


## Une place libre à côté d'un point, ou le point lui-même.
func _a_cote(p: Vector3, distance := 1.3) -> Vector3:
	for k in 16:
		var q := p + Vector3(cos(k * TAU / 16.0), 0, sin(k * TAU / 16.0)) * distance
		q.y += Relief.hauteur(q.x, q.z) - Relief.hauteur(p.x, p.z)
		if joueur._place_libre(q):
			return q
	return p


## Gare ce bus ou ce tram à l'arrêt n, portes ouvertes.
func _a_l_arret(m: Object, n: int, secondes := 60.0) -> void:
	m.d = m.arrets[n]
	m.arret = n
	m.allure = 0.0
	m.pause = secondes
	if m.sorte == "bus":
		vie._poser_bus(m)
	else:
		vie._poser_tram(m)
	await _attendre(0.05)


func _au_sec(quoi: String) -> void:
	var p := Vector2(joueur.global_position.x, joueur.global_position.z)
	t._verifier(h._distance_lignes(p, "tram") >= 2.0, "%s : le roi descend sur les rails" % quoi)
	# Des quais et des trottoirs mordent sur la largeur officielle de la rue : on tolère un bord.
	t._verifier(not Reseau.sur_la_chaussee(p, -1.6), "%s : le roi descend au milieu de la chaussée" % quoi)
	t._verifier(await _jusqu_a(joueur.is_on_floor, 1.5), "%s : le roi ne touche pas le sol" % quoi)
	t._verifier(not t._dans_un_batiment(joueur.global_position), "%s : le roi descend dans un bâtiment" % quoi)


func _repondre(reponse: Variant) -> void:
	await t._derouler(h, reponse)


# --- Les essais -----------------------------------------------------------------------------

## Chaque poteau et chaque distributeur se consulte ; à chaque arrêt, on monte et on descend.
func _arrets() -> void:
	t._verifier(tr_.arrets.size() == 61, "%d arrêts au lieu de 61" % tr_.arrets.size())
	var voulus := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--arrets="):
			voulus = a.trim_prefix("--arrets=").replace("_", " ").split(",")
	for a in tr_.arrets:
		if not voulus.is_empty() and not a["nom"] in voulus:
			continue
		await _batir(a["ou"])
		await _poser_le_roi(_a_cote(a["ou"]))
		var sorte := "poteau_bus" if a["sorte"] == "bus" else "distributeur"
		t._verifier(not h.curiosite.is_empty() and h.curiosite[0] == sorte or h.vehicule_proche != null, "arrêt %s : rien à consulter (%s)" % [a["nom"], h.curiosite])
		var liste: Array = tr_.passages(a)
		# « Les Gares » est aussi le départ du 1480.
		t._verifier(liste.size() == (2 if a["nom"] == "Les Gares" else 1) if a["sorte"] == "bus" else liste.size() >= 1, "arrêt %s : %d passages" % [a["nom"], liste.size()])
		for p in liste:
			t._verifier(p["attente"] >= 0.0 and p["attente"] < 700.0, "arrêt %s : %.0f s d'attente" % [a["nom"], p["attente"]])
	for sorte in ["bus", "tram"]:
		# Un bus de chaque ligne, et les deux rames de la ligne R.
		var a_essayer: Array = []
		if sorte == "bus":
			for ligne in ["1409", "1480"]:
				a_essayer.append(vie.mobiles.filter(func(x): return x.sorte == "bus" and x.ligne == ligne)[0])
		else:
			a_essayer = [_mobile("tram", 0), _mobile("tram", 1)]
		for m in a_essayer:
			var trottoirs: Array = Reseau.arrets_du_bus(m.chemin) if sorte == "bus" else []
			for n in m.arrets.size():
				if not voulus.is_empty() and not m.noms[n] in voulus:
					continue
				var nom := "%s, %s" % [sorte, m.noms[n]]
				await _a_l_arret(m, n)
				await _batir((m.wagons[m.wagons.size() / 2][0] as Node3D).global_position)
				var ou := Vector3.ZERO
				if sorte == "bus":
					ou = trottoirs[n]["trottoir"]
				else:
					var rame: Vector3 = (m.wagons[1][0] as Node3D).global_position
					for a in tr_.arrets:
						if a["sorte"] == "tram" and a["nom"] == m.noms[n] and rame.distance_to(a["ou"]) < 30.0:
							ou = _a_cote(a["ou"], 0.95)
				await _poser_le_roi(ou)
				t._verifier(tr_.a_quai() == m, "%s : on ne peut pas monter depuis le trottoir" % nom)
				t._verifier(tr_.monter(m) and joueur.passager, "%s : monter ne marche pas" % nom)
				await _attendre(0.05)
				t._verifier(h.agir() and h.a_bord == null, "%s : descendre ne marche pas" % nom)
				await _au_sec(nom)
				var voiture: Node3D = m.wagons[m.wagons.size() / 2][0]
				t._verifier(voiture.global_position.distance_to(joueur.global_position) < 14.5, "%s : le roi descend à %.0f m" % [nom, voiture.global_position.distance_to(joueur.global_position)])
			# Il s'en va : au terminus, l'autre rame a besoin de la place.
			m.d = m.arrets[0]
			m.pause = 0.05


## Le voyage en bus de bout en bout : la fiche de l'arrêt, le ticket, l'attente, le trajet.
func _bus() -> void:
	var arret: Dictionary = tr_.arrets.filter(func(a): return a["nom"] == "Château")[0]
	for x in vie.mobiles:
		if x.sorte == "bus":      # ils viennent tous de passer
			x.d = fposmod(x.arrets[x.noms.find("Château")] + 60.0, x.chemin.longueur)
			x.pause = 0.0
	await _poser_le_roi(_a_cote(arret["ou"]))
	t._verifier(h.agir() and s.ouvert, "la fiche de l'arrêt ne s'ouvre pas")
	t._verifier(s._titre.text.contains("Château") and s._liste.get_child_count() >= 4, "la fiche de l'arrêt est vide")
	tr_._acheter_un_ticket()
	t._verifier(int(s.sac.get("ticket", 0)) == 1 and s.argent == 3000 - 160, "l'achat du ticket est faux")
	var p: Dictionary = tr_.passages(arret)[0]
	t._verifier(p["attente"] > 200.0, "le bus vient de passer, et on n'attend que %.0f s" % p["attente"])
	var faim: float = s.faim
	await tr_.attendre(p)
	var m: Object = tr_._attendu
	t._verifier(m != null and m.sorte == "bus" and m.pause > 15.0, "le bus attendu n'est pas là")
	if m == null:
		return
	t._verifier(s.faim < faim - 5.0 and not joueur.bloque and not tr_.occupe, "l'attente ne compte pas, ou bloque le roi")
	await _attendre(0.1)
	t._verifier(h.vehicule_proche == m and h.agir() and h.a_bord == m, "on ne monte pas dans le bus attendu")
	t._verifier(tr_.valide and not s.sac.has("ticket"), "le ticket n'est pas composté")
	await _attendre(0.05)
	t._verifier(tr_._girouette.visible and tr_._texte.text.contains("BUS"), "la girouette ne dit rien")
	m.pause = 0.05
	var depart: Vector3 = joueur.global_position
	await _attendre(6.0)
	t._verifier(joueur.global_position.distance_to(depart) > 12.0, "le bus ne repart pas")
	t._verifier(h.agir() and tr_.arret_demande and h.a_bord == m, "demander l'arrêt ne marche pas")
	t._verifier(await _jusqu_a(func(): return h.a_bord == null, 90.0), "le bus ne dépose pas le roi")
	t._verifier(m.arret == m.noms.find("Cœur de Maine"), "descendu à l'arrêt %s" % m.noms[m.arret])
	await _au_sec("bus")
	t._verifier(h.vus.has("bus"), "le bus ne compte pas parmi les curiosités")


## Le tram : l'attente dans la bonne direction, le sommeil à bord, et la voie unique partagée.
func _tram() -> void:
	var arret: Dictionary = tr_.arrets.filter(func(a): return a["nom"] == "Molière")[0]
	await _poser_le_roi(_a_cote(arret["ou"], 0.95))
	for p in tr_.passages(arret):
		await _poser_le_roi(_a_cote(arret["ou"], 0.95))
		await tr_.attendre(p)
		var m: Object = tr_._attendu
		t._verifier(m != null, "le tram pour %s ne vient pas" % p["vers"])
		if m == null:
			continue
		t._verifier(tr_.nom_du(m).contains(p["vers"]), "ce tram va ailleurs : %s au lieu de %s" % [tr_.nom_du(m), p["vers"]])
		await _attendre(0.1)
		t._verifier(h.vehicule_proche == m and h.agir() and not tr_.valide, "on ne monte pas dans le tram attendu, ou on composte un ticket qu'on n'a pas")
		m.pause = 0.05
		# Elle attend parfois que l'autre rame ait libéré la voie unique.
		t._verifier(await _jusqu_a(func(): return m.pause <= 0.0, 90.0), "le tram ne repart pas")
		await _attendre(1.0)
		var vise: String = vie.prochain_nom(m)
		t._verifier(tr_.proposition() == "fermer les yeux", "fermer les yeux n'est pas proposé")
		tr_.controle = true          # pas de contrôle pendant cet essai
		await tr_.fermer_les_yeux()
		t._verifier(m.pause > 0.0 and m.noms[m.arret] == vise and h.a_bord == m, "le roi se réveille ailleurs qu'à %s" % vise)
		t._verifier(h.agir() and h.a_bord == null, "on ne descend pas au réveil")
		await _au_sec("tram")
	# Une heure de service : les deux rames avancent toujours et ne se rencontrent pas sur la voie unique.
	var rames: Array = vie.mobiles.filter(func(m): return m.sorte == "tram")
	if rames.size() >= 2:
		var parcouru := [0.0, 0.0]
		var ensemble := 0
		var pres := INF
		for k in 3600:
			var avant := [rames[0].d, rames[1].d]
			vie.avancer_le_temps(1.0, func(): return false)
			var dedans := 0
			for i in 2:
				parcouru[i] += absf(rames[i].d - avant[i])
				var u: Vector2 = rames[i].voie_unique
				if u != Vector2.ZERO and rames[i].d > u.x + 1.0 and rames[i].d < u.y - 1.0:
					dedans += 1
			if dedans == 2:
				ensemble += 1
				pres = minf(pres, (rames[0].wagons[1][0] as Node3D).global_position.distance_to((rames[1].wagons[1][0] as Node3D).global_position))
		t._verifier(ensemble == 0, "deux rames sur la voie unique pendant %d s (à %.0f m)" % [ensemble, pres])
		t._verifier(parcouru[0] > 12000.0 and parcouru[1] > 12000.0, "une rame est bloquée : %.0f et %.0f m en une heure" % parcouru)


## Madame Poinçon : en règle, titres du roi, amende, micro, fuite.
func _controle() -> void:
	var m := _mobile("bus")
	var chez := 3
	var embarquer := func(ticket: bool) -> void:
		if h.a_bord:
			tr_.descendre()
		await _a_l_arret(m, chez, 5.0)
		await _poser_le_roi(Reseau.arrets_du_bus(m.chemin)[chez]["trottoir"])
		if ticket:
			s.sac["ticket"] = 1
		else:
			s.sac.erase("ticket")
		t._verifier(tr_.monter(m) and tr_.valide == ticket, "on ne monte pas pour le contrôle")
	for k in 3:
		await embarquer.call(true)
		tr_._controler()
		t._verifier(h.dialogue.ouvert and h.dialogue._portrait.visible, "pas de contrôle, ou pas de visage")
		await _repondre(0)
		t._verifier(h.a_bord == m and not joueur.bloque, "un contrôle en règle fait descendre le roi")
	# Sans ticket : les titres du roi, une seule fois.
	await embarquer.call(false)
	tr_._controler()
	t._verifier(tr_.fraudes == 1 and h.dialogue._choix_de(h.dialogue.noeuds["b"]).size() == 3, "les réponses au contrôle sont fausses")
	await _repondre(0)
	t._verifier(h.drapeaux.has("titres_dits") and tr_.valide and s.argent == 3000, "les titres du roi ne passent pas")
	# L'amende.
	await embarquer.call(false)
	tr_._controler()
	t._verifier(h.dialogue._choix_de(h.dialogue.noeuds["b"]).size() == 2, "le roi peut redire ses titres")
	h.dialogue.avancer(true)
	t._verifier((h.dialogue._choix.get_child(h.dialogue._choix.get_child_count() - 2) as Button).text.contains("8,00 €"), "le montant de l'amende n'est pas écrit")
	await _repondre(0)
	t._verifier(s.argent == 2200 and tr_.valide, "l'amende n'est pas payée")
	# Bourse vide : le roi annonce les arrêts.
	s.argent = 100
	await embarquer.call(false)
	tr_._controler()
	await _repondre(0)
	t._verifier(tr_.annonceur and s.argent == 100, "le roi n'a pas le micro")
	m.pause = 0.05
	await _attendre(0.5)
	t._verifier(h.bandeau.text.begins_with("René : « Oyez"), "le roi n'annonce pas l'arrêt : %s" % h.bandeau.text)
	# La fuite : il descend au prochain arrêt, et le guet l'attend.
	await embarquer.call(false)
	m.pause = 0.05
	await _attendre(1.0)
	tr_._controler()
	await _repondre(1)
	t._verifier(tr_.fuite and h.a_bord == m, "la fuite ne marche pas")
	t._verifier(await _jusqu_a(func(): return h.a_bord == null, 120.0), "le fuyard ne descend jamais")
	await _attendre(0.2)
	t._verifier(s.guet.niveau >= 1, "personne ne poursuit le fraudeur")


func _prendre_josiane(rang: int) -> bool:
	var st: Dictionary = tr_.stations[rang]
	await _poser_le_roi(_a_cote(st["josiane"], 1.5))
	await _attendre(0.7)
	t._verifier(tr_._ici == rang and h.pnj["josiane"].global_position.distance_to(st["josiane"]) < 0.1, "Josiane n'est pas à la station %s" % st["nom"])
	t._verifier(h.proche == "josiane", "station %s : Josiane n'est pas à portée (%s)" % [st["nom"], h.proche])
	return h.parler("josiane")


## Une course payée, une course écourtée, une ardoise remboursée, une course volée.
func _taxi() -> void:
	t._verifier(tr_.stations.size() == 12, "%d stations de taxis" % tr_.stations.size())
	t._verifier(await _prendre_josiane(0), "Josiane ne répond pas")
	await _repondre(0)
	t._verifier(await _jusqu_a(func(): return s.ouvert, 1.0), "la liste des destinations ne s'ouvre pas")
	var liste: Array = tr_.destinations()
	t._verifier(liste.size() >= 6, "%d destinations" % liste.size())
	await tr_.partir(liste[-1])
	t._verifier(h.a_bord != null and h.a_bord.sorte == "taxi" and not (tr_.stations[0]["noeud"] as Node3D).visible, "le taxi ne part pas")
	t._verifier(not (h.pnj["josiane"] as Node3D).visible and h.proche == "", "Josiane est restée sur le trottoir")
	await _attendre(9.0)
	t._verifier(h.bandeau.text != "" and h.a_bord.d > 20.0, "Josiane ne roule pas, ou ne dit rien")
	t._verifier(tr_._texte.text.contains("Compteur"), "le compteur ne s'affiche pas")
	await tr_.fermer_les_yeux()
	t._verifier(await _jusqu_a(func(): return h.dialogue.ouvert, 12.0), "le taxi n'arrive pas")
	await _repondre(0)
	t._verifier(await _jusqu_a(func(): return h.a_bord == null and not tr_.occupe, 4.0), "la course ne finit pas")
	t._verifier(s.argent == 3000 - int(liste[-1]["prix"]), "la course coûte %d au lieu de %d" % [3000 - s.argent, liste[-1]["prix"]])
	var arrivee: Dictionary = tr_.stations[liste[-1]["station"]]
	t._verifier(joueur.global_position.distance_to(arrivee["ou"]) < 12.0 and (arrivee["noeud"] as Node3D).visible, "le roi n'est pas à la station demandée")
	await _au_sec("taxi")
	# Déposé en route : on ne paie que le chemin fait. Sans le sou, Josiane note dans son carnet.
	s.argent = 0
	await _prendre_josiane(1)
	await _repondre(0)
	await _jusqu_a(func(): return s.ouvert, 1.0)
	var longue: Dictionary = tr_.destinations()[-1]
	await tr_.partir(longue)
	await _attendre(6.0)
	t._verifier(h.agir() and h.a_bord.halte < INF, "on ne peut pas se faire déposer en route")
	t._verifier(await _jusqu_a(func(): return h.dialogue.ouvert, 12.0), "Josiane ne s'arrête pas")
	await _repondre(0)
	await _jusqu_a(func(): return h.a_bord == null and not tr_.occupe, 4.0)
	t._verifier(tr_.dette > 0 and tr_.dette < int(longue["prix"]), "l'ardoise est de %d" % tr_.dette)
	await _au_sec("dépose en route")
	# Elle s'en souvient à toutes les stations.
	s.argent = 5000
	var du: int = tr_.dette
	await _prendre_josiane(3)
	t._verifier(h.dialogue.courant == "a" and h.dialogue.noeuds["a"]["texte"].contains("devez"), "Josiane a oublié sa course")
	await _repondre(0)
	t._verifier(tr_.dette == 0 and s.argent == 5000 - du, "la dette n'est pas remboursée")
	await _jusqu_a(func(): return s.ouvert, 1.0)
	# Partir sans payer : au centre, le guet accourt ; au sud, il attendra le courrier.
	for au_sud in [false, true]:
		var liste_: Array = tr_.destinations().filter(func(d): return t.principal.dans_le_sud(tr_.stations[d["station"]]["ou"]) == au_sud)
		await tr_.partir(liste_[-1])
		await tr_.fermer_les_yeux()
		await _jusqu_a(func(): return h.dialogue.ouvert, 12.0)
		await _repondre(1)
		await _jusqu_a(func(): return h.a_bord == null and not tr_.occupe, 4.0)
		await _attendre(0.2)
		t._verifier(s.argent == 5000 - du, "une course volée coûte %d" % (5000 - du - s.argent))
		if au_sud:
			t._verifier(s.guet.niveau == 0 and s.guet._courrier >= 1, "le guet accourt au sud, ou personne n'écrit")
		else:
			t._verifier(s.guet.niveau >= 1, "voler une course n'attire personne")
		s.guet.oublier(false)
		s.guet.vider()
		if not au_sud:
			await _prendre_josiane(3)
			await _repondre(0)
			await _jusqu_a(func(): return s.ouvert, 1.0)
	# Elle finit par être partout à la fois. Le roi ne s'en étonne qu'une fois.
	h.drapeaux.erase("ubiquite")
	await _prendre_josiane(5)
	t._verifier(String(h.dialogue.noeuds["a"]["texte"]).contains("autre bout"), "le roi ne s'étonne pas de revoir Josiane")
	await _repondre(0)
	s.fermer()


## Les 132 courses d'une station à l'autre : le roi trouve toujours un trottoir à l'arrivée.
func _courses() -> void:
	for b in tr_.stations.size():
		await _batir(tr_.stations[b]["ou"])
		for a in tr_.stations.size():
			if a == b:
				continue
			var trajet := Reseau.course(tr_.stations[a]["bout"], tr_.stations[b]["bout"])
			tr_._course = {"prix": 0, "station": b, "de": a, "vers": "", "longueur": trajet.longueur}
			tr_._embarquer(vie.taxi(trajet))
			h.a_bord.d = trajet.longueur
			h.a_bord.arrive = true
			vie._bouger_taxi(h.a_bord, 0.0)
			await _attendre(0.05)
			var nom := "%s vers %s" % [tr_.stations[a]["nom"], tr_.stations[b]["nom"]]
			t._verifier((h.a_bord.noeud as Node3D).global_position.distance_to(tr_.stations[b]["ou"]) < 12.0, "%s : le taxi finit à %.0f m de la station" % [nom, (h.a_bord.noeud as Node3D).global_position.distance_to(tr_.stations[b]["ou"])])
			t._verifier(tr_.descendre(), "%s : pas de trottoir à l'arrivée" % nom)
			vie.ranger_taxi()
			await _au_sec(nom)
	tr_._course = {}
	if h.dialogue.ouvert:
		h.dialogue.fermer()      # Josiane, qui réclame encore la dernière course


## La gare : le chef et ses excuses, tout ce qu'on y examine, le train, les annonces.
func _gare() -> void:
	var gare: Node3D = t.principal.gare
	await _poser_le_roi(_a_cote(gare.poste_du_chef, 1.6))
	t._verifier(h.proche == "chef_gare" and h.parler(), "le chef de gare n'est pas à son poste (%s)" % h.proche)
	await _repondre(0)
	t._verifier(int(s.sac.get("ticket", 0)) == 1, "le chef ne donne pas de ticket")
	for k in 3:
		t._verifier(h.parler("chef_gare"), "le chef ne répond plus")
		await _repondre(0)
	t._verifier(int(s.sac.get("ticket", 0)) == 1, "le chef donne des tickets sans fin")
	var vues := {}
	for c in gare.curiosites:
		var ou: Vector3 = c[1]
		var ok := false
		for essai in 2:
			if essai > 0:
				await _attendre(2.0)      # un passant était devant : il aura avancé
			for r in [1.0, 1.5, 2.1, 2.8, 3.4]:
				var place := _a_cote(ou, r)
				if place == ou:
					continue
				await _poser_le_roi(place)
				if not h.curiosite.is_empty() and h.curiosite[0] == c[0]:
					ok = true
					break
			if ok:
				break
		if not ok and c[0] == "banc" and h.habitants.en_ville.values().any(func(m) -> bool: return m.noeud.global_position.distance_to(ou) < 1.5):
			continue         # un voyageur y est assis
		t._verifier(ok, "gare : %s inaccessible en %s (on propose %s)" % [c[0], ou, h.curiosite.slice(0, 1)])
		if ok and not vues.has(c[0]):
			vues[c[0]] = true
			t._verifier(h.agir() and h.vus.has(c[0]), "gare : rien à dire de %s" % c[0])
			if s.ouvert:
				s.fermer()
			if joueur.assis:
				joueur.se_lever()
	for sorte in ["heurtoir", "horloge", "departs", "chariot", "bus_gare", "distributeur", "banc"]:
		t._verifier(vues.has(sorte), "gare : %s n'est nulle part" % sorte)
	# Le train, le long du quai.
	var flanc: Transform3D = (gare._voitures[1][0] as Node3D).global_transform
	var bord := Vector3.INF
	for cote in [-2.3, 2.3]:
		var p: Vector3 = flanc * Vector3(cote, 0.3, 3.0)
		if joueur._place_libre(p):
			bord = p
	t._verifier(bord != Vector3.INF, "on n'approche pas du train")
	await _poser_le_roi(bord)
	t._verifier(not h.curiosite.is_empty() and h.curiosite[0] == "train" and h.agir(), "le train n'est pas proposé : %s" % [h.curiosite])
	# Les haut-parleurs, une fois que le roi se tait (sa voix dure de vraies secondes, l'essai court plus vite).
	Sons.taire()
	tr_._annonce_gare = 0.1
	t._verifier(await _jusqu_a(func(): return h.bandeau.text.begins_with("Voix de la gare"), 14.0), "les haut-parleurs se taisent (bandeau %s « %s », voix %s, à %.0f m)" % [h.bandeau.modulate.a, h.bandeau.text, Sons.parle(), gare.distance_au_quai(joueur.global_position)])


func _sauvegarde() -> void:
	tr_.dette = 540
	tr_.courses = 3
	tr_.voyages = 7
	tr_.fraudes = 2
	s.sac["ticket"] = 4
	var garde: Dictionary = JSON.parse_string(JSON.stringify(s.etat()))
	s.charger({})
	t._verifier(tr_.dette == 0 and tr_.voyages == 0, "une nouvelle partie garde les dettes de l'ancienne")
	s.charger(garde)
	t._verifier(tr_.dette == 540 and tr_.courses == 3 and tr_.voyages == 7 and tr_.fraudes == 2 and int(s.sac["ticket"]) == 4, "les transports ne sont pas sauvegardés")
