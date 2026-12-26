extends RefCounted
## Tests de la grande carte (v35) : les quartiers du sud, du bord du centre jusqu'à Mûrs-Érigné.
## Appelé par test_auto.gd avec --sud-seul ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=quartiers,murs,bords,roche,vie,bus,tram,taxi,guet,rixe,malaise,domaine,reprise : seulement celles-là.
## --part=0/2 : les parties « murs » et « roche » ne prennent qu'un lieu sur deux.

const Reseau := preload("res://scripts/reseau.gd")
const Relief := preload("res://scripts/relief.gd")
const Transports := preload("res://tests/test_transports.gd")

const PORTEE_A_PIED := 60.0

var RALLIEMENT := Relief.au_sol(Vector3(300.5, 0, -80.5), 0.1)
var t: Node             # test_auto.gd
var h: Node             # l'histoire
var s: CanvasLayer      # la survie
var tr_: CanvasLayer    # les transports
var vie: Node3D
var secteurs: Node3D
var joueur: CharacterBody3D
var aides: RefCounted   # les gestes des essais de transports
var pays := "sud"        # test_ouest.gd reprend ces gestes


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	tr_ = s.transports
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	secteurs = t.principal.secteurs
	aides = Transports.new()
	for cle in ["t", "h", "s", "tr_", "vie", "joueur"]:
		aides.set(cle, get(cle))
	h.drapeaux["guet_explique"] = true
	var parties := _parties()
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await aides._table_rase()
			await (parties[nom] as Callable).call()
			print("%s : %s teste" % [pays, nom])


func _parties() -> Dictionary:
	return {"quartiers": _quartiers, "murs": _murs, "bords": _bords, "roche": _roche, "vie": _vie, "bus": _bus, "tram": _tram, "taxi": _taxi,
		"guet": _guet, "rixe": _rixe, "malaise": _malaise, "domaine": _domaine, "reprise": _reprise}


# --- Aides ----------------------------------------------------------------------------------

## Pose le roi près d'un point du sud, comme à la fin d'un trajet : le quartier se bâtit d'abord.
func _aller(p: Vector3) -> void:
	await aides._poser_le_roi(aides._a_cote(Relief.au_sol(p), 1.5))
	t.principal.arriver()
	await aides._attendre(0.2)


func _arret(sorte: String, nom: String) -> Dictionary:
	return tr_.arrets.filter(func(a): return a["sorte"] == sorte and a["nom"] == nom)[0]


func _station(nom: String) -> int:
	for i in tr_.stations.size():
		if String(tr_.stations[i]["nom"]).contains(nom):
			return i
	return -1


## Le quartier est là, sous les pieds du roi et autour de lui.
func _verifier_le_quartier(quoi: String) -> void:
	var p := joueur.global_position
	t._verifier(t.principal.dans_le_sud(p), "%s : le roi n'est pas au sud (%s)" % [quoi, p])
	t._verifier(secteurs.pret(p, PORTEE_A_PIED), "%s : le quartier n'est pas bâti" % quoi)
	t._verifier(not t._dans_un_batiment(p), "%s : le roi arrive dans un bâtiment (%s)" % [quoi, p])
	t._verifier(await aides._jusqu_a(joueur.is_on_floor, 1.5), "%s : le roi ne touche pas le sol" % quoi)


# --- Les essais -----------------------------------------------------------------------------

## Là où un quartier est bâti, sa silhouette lointaine ne se montre plus : sinon un bois de papier et des
## maisons à volets se mêlent à l'église.
func _verifier_les_silhouettes(quoi: String) -> void:
	for n in secteurs.get_children():
		if not String(n.name).begins_with("Loin_") or not (n as Node3D).visible:
			continue
		var place := String(n.name).split("_")
		var case := Vector2i(int(place[1]), int(place[2]))
		t._verifier(not (secteurs.carres.has(case) and secteurs.carres[case].entier), "%s : la silhouette du quartier %s reste visible" % [quoi, case])


## Chaque lieu du sud et de l'ouest se bâtit à l'arrivée, et les quartiers laissés derrière soi s'en vont.
func _quartiers() -> void:
	var lieux := 0
	for i in joueur.reperes.size():
		var r: Array = joueur.reperes[i]
		if not t.principal.dans_le_sud(Vector3(r[1], 0, r[2])):
			continue
		lieux += 1
		await joueur.aller_au_lieu(i)
		await _verifier_le_quartier(r[0])
		t._verifier(absf(_au_dessus_du_sol()) < 1.0, "%s : le roi arrive à %.1f m du sol" % [r[0], _au_dessus_du_sol()])
		t._verifier(r[0] != "La Roche de Mûrs" or joueur.global_position.y > 26.0, "la Roche de Mûrs n'est plus qu'à %.1f m" % joueur.global_position.y)
		t._verifier(Vector2(joueur.global_position.x - r[1], joueur.global_position.z - r[2]).length() < 62.0, "%s : le roi arrive trop loin" % r[0])
		# Il voit loin tout de suite, comme à la descente d'un bus après un long sommeil.
		secteurs.batir(joueur.global_position, secteurs.portee, 900.0)
		_verifier_les_silhouettes(r[0])
		for case in secteurs.carres:
			if secteurs.carres[case].entier:
				t._verifier(h.quartiers.has(case) and vie._des_quartiers.has(case), "%s : le quartier %s n'est pas rangé" % [r[0], case])
	t._verifier(lieux == 16, "%d lieux au sud et à l'ouest" % lieux)
	# Le fil qui bâtit finit par poser tout ce qui est à portée, puis il se repose.
	var debut := Time.get_ticks_msec()
	while (secteurs._tache >= 0 or not secteurs._entrants.is_empty() or secteurs._choisir(Vector2(joueur.global_position.x, joueur.global_position.z)) != null) and Time.get_ticks_msec() - debut < 40000:
		await t.get_tree().process_frame
	print("sud : tout l'horizon en %.1f s" % ((Time.get_ticks_msec() - debut) / 1000.0))
	await aides._attendre(1.0)
	t._verifier(secteurs.pret(joueur.global_position, secteurs.portee), "le tour d'horizon ne se termine pas")
	var trop := []
	for case in secteurs.carres:
		if secteurs._distance(case, Vector2(joueur.global_position.x, joueur.global_position.z)) > secteurs.portee + secteurs.SURSIS:
			trop.append(case)
	t._verifier(trop.is_empty() and h.quartiers.size() == secteurs.carres.size() and vie._des_quartiers.size() == secteurs.carres.size(),
		"des quartiers restent en trop : %s (%d bâtis, %d dans l'histoire, %d dans la rue)" % [trop, secteurs.carres.size(), h.quartiers.size(), vie._des_quartiers.size()])
	# Un aller et retour en dormant : le premier quartier n'a pas fini d'être démonté quand on y revient.
	for nom in ["Église d'Érigné", "Église de la Madeleine", "Église d'Érigné"]:
		var i: int = joueur.reperes.find_custom(func(r): return r[0] == nom)
		await joueur.aller_au_lieu(i)
		secteurs.batir(joueur.global_position, secteurs.portee, 900.0)
		await aides._attendre(0.1)
		_verifier_les_silhouettes("aller et retour, %s" % nom)
	# De retour au centre, il n'en reste aucun de lointain. Le fil qui bâtissait finit d'abord son carré, en temps réel.
	joueur.global_position = RALLIEMENT
	var ranges := func() -> bool: return secteurs.carres.keys().all(func(c): return secteurs._distance(c, Vector2(RALLIEMENT.x, RALLIEMENT.z)) < secteurs.portee + secteurs.SURSIS)
	debut = Time.get_ticks_msec()
	while not ranges.call() and Time.get_ticks_msec() - debut < 20000:
		await t.get_tree().process_frame
	t._verifier(ranges.call(), "le sud reste bâti derrière le roi")


func _part() -> PackedStringArray:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--part="):
			return a.trim_prefix("--part=").split("/")
	return PackedStringArray(["0", "1"])


func _au_dessus_du_sol() -> float:
	return joueur.global_position.y - Relief.hauteur(joueur.global_position.x, joueur.global_position.z)


## Partout sur la Roche de Mûrs, le roi court dans quatre directions : seule la falaise l'arrête. Une pente de
## moins de 40°, jamais ; un arbre, un rang de vigne ou une pierre, si.
func _roche() -> void:
	await _aller(Vector3(848.0, 0, 7484.0))
	secteurs.batir(joueur.global_position, 320.0)
	await aides._attendre(0.1)
	var part := _part()
	var n := 0
	for x in range(655, 900, 20):
		for z in range(7418, 7480, 12):
			n += 1
			if n % int(part[1]) != int(part[0]):
				continue
			for k in 4:
				var p := Relief.au_sol(Vector3(x, 0, z))
				if rad_to_deg(Relief.normale(x, z).angle_to(Vector3.UP)) > 36.0 or not joueur._place_libre(p):
					continue
				joueur.global_position = p + Vector3(0, 0.1, 0)
				joueur.velocity = Vector3.ZERO
				joueur.lacet = TAU * k / 4.0
				await t._courir(1.2)
				var fait := Vector2(joueur.global_position.x - x, joueur.global_position.z - z).length()
				var seule := joueur.get_slide_collision_count() > 0
				for c in joueur.get_slide_collision_count():
					seule = seule and (joueur.get_slide_collision(c).get_collider() as Node).is_in_group("relief")
				if fait < 3.0 and seule:
					var devant := joueur.global_position - Basis(Vector3.UP, joueur.lacet).z * 0.6
					var pente := rad_to_deg(atan((Relief.hauteur(devant.x, devant.z) - Relief.hauteur(joueur.global_position.x, joueur.global_position.z)) / 0.6))
					t._verifier(pente > 40.0, "Roche : parti de %s vers %d, le roi s'arrête au bout de %.1f m en %s devant une pente de %.0f°" % [p, k, fait, joueur.global_position, pente])


## Est-ce ici que cet essai travaille ? L'ouest a le sien (test_ouest.gd).
func _du_pays(p: Vector3) -> bool:
	return t.principal.dans_le_sud(p) and p.x >= -1440.0 and p.z >= 850.0


## Le roi fonce dans les murs du sud, dans huit directions, depuis des arrêts et des places de taxis.
func _murs() -> void:
	var depuis := {}
	for a in tr_.arrets:
		if _du_pays(a["ou"]) and not String(a["nom"]).ends_with("retour"):
			depuis["arrêt " + a["nom"]] = a["ou"]
	for st in tr_.stations:
		if _du_pays(st["ou"]):
			depuis["taxis, " + st["nom"]] = st["josiane"]
	var part := _part()
	var noms: Array = depuis.keys()
	for i in range(int(part[0]), noms.size(), int(part[1])):
		var place: Vector3 = Vector3.ZERO
		await aides._batir(depuis[noms[i]])
		place = aides._a_cote(depuis[noms[i]])
		for k in 8:
			await aides._poser_le_roi(place)
			await t._foncer(noms[i], k)
		print("%s, murs : %s" % [pays, noms[i]])


## On passe du centre au sud sans rien heurter, et l'on ne sort pas de la carte.
func _bords() -> void:
	# La route du bus 1480 traverse l'ancien bord de la carte ; les rails du tram aussi.
	for trajet in [["la route", Vector3(604.0, 0, 791.0), Vector3(650.0, 0, 906.0)], ["la route, au retour", Vector3(650.0, 0, 906.0), Vector3(604.0, 0, 791.0)],
			["les rails", Vector3(63.0, 0, 800.0), Vector3(74.0, 0, 892.0)]]:
		await aides._batir(trajet[1])
		await aides._batir(trajet[2])
		joueur.global_position = Relief.au_sol(trajet[1], 0.1)
		joueur.velocity = Vector3.ZERO
		var dir: Vector3 = (trajet[2] - trajet[1]).normalized()
		joueur.lacet = atan2(-dir.x, -dir.z)
		await t.get_tree().physics_frame
		await t._courir(14.0)
		var fait: float = (joueur.global_position - trajet[1]).dot(dir)
		t._verifier(fait > 80.0, "%s : le roi s'arrête au bout de %.0f m, en %s" % [trajet[0], fait, joueur.global_position])
	# Le bout du monde : un mur invisible, tout autour.
	var region := Rect2(-1440.0, 850.0, 14 * 320.0, 24 * 320.0)
	for b in [[Vector3(region.end.x - 6.0, 0, 5000.0), Vector3.RIGHT], [Vector3(region.position.x + 6.0, 0, 5000.0), Vector3.LEFT],
			[Vector3(2200.0, 0, region.end.y - 6.0), Vector3.BACK], [Vector3(1900.0, 0, region.position.y + 6.0), Vector3.FORWARD]]:
		await aides._batir(b[0])
		var bord := Relief.au_sol(b[0])
		var place: Vector3 = bord if joueur._place_libre(bord) else aides._a_cote(bord, 4.0)
		await aides._poser_le_roi(place)
		joueur.lacet = atan2(-b[1].x, -b[1].z)
		await t._courir(3.0)
		var p := joueur.global_position
		t._verifier(region.grow(0.5).has_point(Vector2(p.x, p.z)) and _au_dessus_du_sol() > -0.5, "le roi sort de la carte en %s" % p)


## Il y a du monde partout où le roi arrive, et les voitures roulent.
func _vie() -> void:
	for nom in ["La Roseraie", "Château des Ponts-de-Cé", "Église d'Érigné", "Église de la Madeleine"]:
		for r in joueur.reperes:
			if r[0] == nom:
				await _aller(Vector3(r[1], 0, r[2]) if joueur._place_libre(Relief.au_sol(Vector3(r[1], 0, r[2]))) else Vector3(r[1] + 30.0, 0, r[2]))
		await aides._attendre(1.0)
		var ici := joueur.global_position
		var pres: int = vie.mobiles.filter(func(m): return m.sorte == "passant" and m.noeud.global_position.distance_to(ici) < 260.0).size()
		var autos: Array = vie.mobiles.filter(func(m): return m.sorte == "voiture" and m.noeud.global_position.distance_to(ici) < 330.0)
		var total: int = vie.mobiles.filter(func(m): return m.sorte == "passant" and m.tics.is_empty()).size()
		t._verifier(pres >= total / 2, "%s : %d passants sur %d" % [nom, pres, total])
		t._verifier(autos.size() >= 3, "%s : %d voitures" % [nom, autos.size()])
		var avant := autos.map(func(m): return m.noeud.global_position)
		await aides._attendre(4.0)
		var roulent := 0
		for i in autos.size():
			if autos[i].noeud.global_position.distance_to(avant[i]) > 5.0:
				roulent += 1
		t._verifier(roulent >= autos.size() / 2, "%s : %d voitures roulent sur %d" % [nom, roulent, autos.size()])
		print("sud, vie : %s, %d passants, %d voitures" % [nom, pres, autos.size()])
	await _enchainer()


## Une voiture arrive au bout de son trajet : le suivant est prêt (un fil à part l'a calculé), elle s'y
## engage sans saut ni arrêt.
func _enchainer() -> void:
	var m: Object = vie.mobiles.filter(func(x): return x.sorte == "voiture")[0]
	var premier: RefCounted = m.chemin
	m.d = maxf(premier.longueur - 90.0, 0.0)
	var prete := false
	var ou := Vector3.INF
	var allure := 0.0
	for f in 60 * 60:
		joueur.global_position = m.noeud.global_position + Vector3(0, 40, 0)
		joueur.velocity = Vector3.ZERO
		await t.get_tree().physics_frame
		var ici: Vector3 = m.noeud.global_position
		if m.chemin != premier:
			t._verifier(prete, "voiture : son nouveau trajet n'était pas prêt")
			t._verifier(ou.distance_to(ici) < 2.0, "voiture : saut de %.1f m en changeant de trajet" % ou.distance_to(ici))
			t._verifier(m.allure > allure * 0.5, "voiture : freinage de %.1f à %.1f m/s en changeant de trajet" % [allure, m.allure])
			print("sud, vie : une voiture enchaîne deux trajets")
			await _aller(RALLIEMENT)
			return
		prete = m.suite != null
		ou = ici
		allure = m.allure
	t._verifier(false, "voiture : elle n'arrive pas au bout de son trajet")


## Le roi ferme les yeux jusqu'à un arrêt, puis descend : le quartier est là, et il est sur un trottoir.
func _dormir(m: Object, nom: String) -> void:
	var n: int = m.noms.find(nom)
	t._verifier(n in tr_._prochains(m), "« %s » n'est pas proposé pour se réveiller" % nom)
	m.pause = 0.05
	t._verifier(await aides._jusqu_a(func(): return m.pause <= 0.0, 90.0), "le véhicule ne repart pas")
	tr_.controle = true          # pas de contrôle pendant cet essai
	await tr_.fermer_les_yeux(n)
	t._verifier(m.pause > 0.0 and m.arret == n and h.a_bord == m, "le roi se réveille ailleurs qu'à « %s »" % nom)
	t._verifier(h.agir() and h.a_bord == null, "« %s » : on ne descend pas au réveil" % nom)
	await _verifier_le_quartier(nom)
	await aides._au_sec(nom)


func _bus() -> void:
	var gares := _arret("bus", "Les Gares")
	await aides._poser_le_roi(aides._a_cote(gares["ou"]))
	var p: Dictionary = tr_.passages(gares).filter(func(x): return x["ligne"] == "1480")[0]
	t._verifier(p["vers"] == "Mûrs-Érigné" and p["attente"] <= tr_.PATIENCE, "à la gare : le 1480 va vers « %s », dans %.0f s" % [p["vers"], p["attente"]])
	await tr_.attendre(p)
	await aides._attendre(0.1)
	var m: Object = h.vehicule_proche
	t._verifier(m != null and m.ligne == "1480" and h.agir(), "on ne monte pas dans le 1480")
	if m == null:
		return
	await _dormir(m, "Château des Ponts-de-Cé")
	# On reprend le même jusqu'au bout de la ligne.
	m.pause = 20.0
	t._verifier(tr_.monter(m), "on ne remonte pas dans le 1480")
	await _dormir(m, "La Roche de Mûrs")
	t._verifier(vie.destination(m) == "Les Gares", "au bout de la ligne, le 1480 repart vers « %s »" % vie.destination(m))


func _tram() -> void:
	var moliere := _arret("tram", "Molière")
	await aides._poser_le_roi(aides._a_cote(moliere["ou"], 0.95))
	var p: Dictionary = tr_.passages(moliere).filter(func(x): return x["vers"] == "La Roseraie")[0]
	await tr_.attendre(p)
	await aides._attendre(0.1)
	var m: Object = h.vehicule_proche
	t._verifier(m != null and tr_.nom_du(m).contains("La Roseraie") and h.agir(), "on ne monte pas dans le tram de La Roseraie")
	if m == null:
		return
	await _dormir(m, "La Roseraie")
	# Dans l'autre sens, du terminus vers le centre.
	var retour: Array = tr_.passages(_arret("tram", "La Roseraie"))
	t._verifier(retour.size() == 1 and retour[0]["vers"] == "Le Quai", "au terminus du tram : %s" % [retour.map(func(x): return x["vers"])])


## De la Roche de Mûrs au Ralliement en taxi : la plus longue course du jeu.
func _taxi() -> void:
	t._verifier(await aides._prendre_josiane(_station("Roche")), "Josiane n'est pas à la Roche")
	await aides._repondre(0)
	t._verifier(await aides._jusqu_a(func(): return s.ouvert, 1.0), "la liste des destinations ne s'ouvre pas")
	var vers: Dictionary = tr_.destinations().filter(func(d): return d["station"] == _station("Ralliement"))[0]
	t._verifier(vers["longueur"] > 9000.0 and vers["prix"] <= 3000, "la course de la Roche au Ralliement : %.0f m pour %d" % [vers["longueur"], vers["prix"]])
	await tr_.partir(vers)
	await aides._attendre(3.0)
	t._verifier(h.a_bord != null and h.a_bord.d > 5.0, "le taxi ne part pas")
	await tr_.fermer_les_yeux()
	t._verifier(await aides._jusqu_a(func(): return h.dialogue.ouvert, 12.0), "Josiane n'arrive pas")
	await aides._repondre(0)
	await aides._jusqu_a(func(): return h.a_bord == null and not tr_.occupe, 4.0)
	t._verifier(not t.principal.dans_le_sud(joueur.global_position) and s.argent == 3000 - vers["prix"], "la course ne mène pas au Ralliement, ou coûte %d" % (3000 - s.argent))
	await aides._au_sec("Ralliement")


## Le guet ne quitte pas le centre : il renonce à la limite, et lit le courrier au retour du roi.
func _guet() -> void:
	var g: CanvasLayer = s.guet
	joueur.global_position = RALLIEMENT
	await aides._attendre(0.3)
	g.signaler(2)
	t._verifier(g.niveau == 2 and not g.hors_du_centre(), "le guet ne poursuit plus personne au centre")
	await _aller(_arret("bus", "Madeleine")["ou"])
	t._verifier(g.hors_du_centre() and g.niveau == 0, "le guet poursuit le roi jusqu'à la Madeleine")
	await aides._attendre(3.0)
	t._verifier(g.en_patrouille().is_empty() and g.niveau == 0, "une ronde passe au sud")
	g.signaler(1)
	t._verifier(g.niveau == 0 and g._courrier == 1, "un délit au sud ne donne pas de courrier")
	t._verifier(h.bandeau.text.contains("passant"), "personne ne dit qu'il écrit : %s" % h.bandeau.text)
	joueur.global_position = RALLIEMENT
	await aides._attendre(2.0)
	t._verifier(g.niveau == 0, "le courrier arrive avant le roi")
	t._verifier(await aides._jusqu_a(func(): return g.niveau >= 1, 14.0) and g._courrier == 0, "le courrier se perd")
	g.oublier(false)
	g.vider()
	await _aller(_arret("bus", "Madeleine")["ou"])
	g.signaler(1)
	g.vider()
	t._verifier(g._courrier == 0, "le courrier survit à une nouvelle partie")


## Lever l'impôt au château des Ponts-de-Cé : la passante se fâche, court après le roi, puis s'en va.
func _rixe() -> void:
	var b: CanvasLayer = s.bagarre
	await _aller(_arret("bus", "Château des Ponts-de-Cé")["ou"])
	var elle: Object = null
	for m in vie.mobiles:
		if m.sorte == "passant" and m.modele != null and m.noeud.visible and m.geste == "" and String(m.fiche) in b.PASSANTES and m.noeud.global_position.distance_to(joueur.global_position) < 330.0:
			elle = m
			break
	t._verifier(elle != null, "pas une passante au château")
	if elle == null:
		return
	elle.pause = 5.0
	await aides._poser_le_roi(aides._a_cote(elle.noeud.global_position, 1.3))
	b.en_garde = true
	b._imposes[elle.get_instance_id()] = b._temps + 600.0
	b.subir_l_impot(elle, "riposte", null, false)
	t._verifier(b.adversaires.size() == 1 and not elle.noeud.visible, "la passante ne se fâche pas")
	var qui: Node3D = b.adversaires[0]
	await aides._poser_le_roi(aides._a_cote(joueur.global_position, 7.0))
	var loin := qui.global_position.distance_to(joueur.global_position)
	await aides._attendre(2.0)
	t._verifier(is_instance_valid(qui) and qui.global_position.distance_to(joueur.global_position) < loin, "sans plan des rues, elle ne sait pas rejoindre le roi")
	joueur.global_position = RALLIEMENT
	t._verifier(await aides._jusqu_a(func(): return b.adversaires.is_empty(), 4.0), "elle court après le roi jusqu'au Ralliement")
	b.cesser()


## Le ventre vide à Érigné : le roi se réveille à un arrêt voisin, pas à six kilomètres de là.
func _malaise() -> void:
	await _aller(tr_.stations[_station("Érigné")]["josiane"])
	var ou := joueur.global_position
	s.faim = 0.0
	s.energie = 0.0
	await s._s_evanouir()
	await _verifier_le_quartier("après le malaise")
	t._verifier(joueur.global_position.distance_to(ou) < 900.0, "le roi se réveille à %.0f m de là" % joueur.global_position.distance_to(ou))
	t._verifier(not joueur.bloque and not s.malaise and s.faim >= 30.0, "le roi ne se remet pas de son malaise")
	t._verifier(h.bandeau.text.contains("arrêt"), "personne ne dit où il s'est réveillé : %s" % h.bandeau.text)
	t._verifier(not tr_._arret_proche(joueur.global_position).is_empty(), "le roi n'est pas à un arrêt")


## Le tour du domaine : un mot de René dans chacun des dix lieux, le livre qui compte, et la prime.
func _domaine() -> void:
	var dom: Node = h.domaine
	t._verifier(dom.lieux.size() == 10 and (dom.fiche["lieux"] as Dictionary).size() == 10, "le domaine compte %d lieux" % dom.lieux.size())
	for nom in dom.lieux:
		h.faits.erase("domaine." + nom)
	h.drapeaux.erase("domaine_vu")
	h.quetes["Q01"] = "finie"
	t._verifier((await t.lire_le_livre("quetes", "domaine")).contains("0 / 10"), "le livre ne parle pas du domaine")
	var n := 0
	for i in joueur.reperes.size():
		var nom: String = joueur.reperes[i][0]
		if not dom.lieux.has(nom):
			continue
		if nom == "La Roche de Mûrs":
			await _gravir(dom)
		else:
			await joueur.aller_au_lieu(i)
		n += 1
		t._verifier(await aides._jusqu_a(func(): return dom.vu(nom), 12.0), "%s : le roi n'a rien à dire" % nom)
		t._verifier(h.bandeau.text.begins_with("%s, %d sur 10\nRené : « " % [nom, n]), "%s : on lit « %s »" % [nom, h.bandeau.text])
	t._verifier((await t.lire_le_livre("quetes", "domaine")).contains("10 / 10"), "le livre ne compte pas les dix lieux")
	var avant: int = s.argent
	t._verifier(await aides._jusqu_a(func(): return h.drapeaux.has("domaine_vu"), 14.0), "le tour du domaine ne finit pas")
	t._verifier(s.argent == avant + int(dom.fiche["prime"]) and h.bandeau.text.contains("25,00 €"), "le promeneur ne paie pas la visite : %s" % h.bandeau.text)
	await aides._attendre(12.0)
	t._verifier(s.argent == avant + int(dom.fiche["prime"]), "la visite se paie deux fois")


## Du pied de la falaise, au bord de l'eau, jusqu'au belvédère : à pied, on fait le tour par l'ouest, en longeant la vigne.
const SENTIER := [Vector2(781, 7392), Vector2(779, 7394), Vector2(704, 7394), Vector2(699, 7399), Vector2(635, 7402), Vector2(597, 7441),
	Vector2(597, 7457), Vector2(610, 7470), Vector2(611, 7480), Vector2(622, 7480), Vector2(637, 7477), Vector2(645, 7472.8),
	Vector2(684, 7473), Vector2(721, 7440), Vector2(750, 7439), Vector2(761, 7430), Vector2(778, 7428), Vector2(781, 7424)]

## La Roche se découvre d'en haut : au pied, René le fait remarquer, puis il monte.
func _gravir(dom: Node) -> void:
	await _aller(Vector3(SENTIER[0].x, 0, SENTIER[0].y))
	t._verifier(await aides._jusqu_a(func(): return h.bandeau.text == dom.fiche["en_bas"], 20.0), "au pied de la Roche, on lit « %s »" % h.bandeau.text)
	t._verifier(not dom.vu("La Roche de Mûrs"), "la Roche se découvre d'en bas")
	await _suivre(SENTIER, "sentier de la Roche")
	t._verifier(joueur.global_position.y > 37.0, "le belvédère est à %.1f m" % joueur.global_position.y)


## Le roi court d'un point à l'autre (x, z). Vrai s'il arrive au dernier.
func _suivre(points: Array, quoi: String) -> bool:
	Input.action_press(&"avant")
	Input.action_press(&"courir")
	var ecarte := 0
	var cote := 1.0
	var arrive := true
	for but: Vector2 in points:
		var avant := Vector3.INF
		for f in 600 + int(but.distance_to(Vector2(joueur.global_position.x, joueur.global_position.z)) * 14.0):
			var d: Vector2 = but - Vector2(joueur.global_position.x, joueur.global_position.z)
			arrive = d.length() < 1.5
			if arrive:
				break
			# Un promeneur en travers du chemin : le roi fait un pas de côté, comme tout le monde.
			for k in joueur.get_slide_collision_count():
				if joueur.get_slide_collision(k).get_collider() is AnimatableBody3D:
					ecarte = 25
			# Plus d'un demi-pas depuis une seconde ? Sinon il essaie de l'autre côté, un peu plus longtemps.
			if f % 60 == 59:
				if joueur.global_position.distance_to(avant) < 0.5:
					ecarte = 45
					cote = -cote
				avant = joueur.global_position
			ecarte -= 1
			joueur.lacet = atan2(-d.x, -d.y) + (cote * 1.2 if ecarte > 0 else 0.0)
			await t.get_tree().physics_frame
		t._verifier(arrive, "%s : le roi reste en %s au lieu d'aller vers %s, devant %s" % [quoi, joueur.global_position, but, _devant(joueur)])
		if not arrive:
			break
	Input.action_release(&"avant")
	Input.action_release(&"courir")
	return arrive


func _devant(roi: CharacterBody3D) -> String:
	var l := []
	for k in roi.get_slide_collision_count():
		var c := roi.get_slide_collision(k)
		l.append("%s (%s)" % [(c.get_collider() as Node).name if c.get_collider() is Node else "?", c.get_normal().snappedf(0.1)])
	return ", ".join(l) if not l.is_empty() else "rien"


## La partie enregistrée au sud reprend au sud, sur un sol et entre des murs.
func _reprise() -> void:
	await _aller(tr_.stations[_station("Roche")]["josiane"])
	await _verifier_le_quartier("avant la sauvegarde")
	var ou := joueur.global_position
	h.sauvegarder()
	t.principal.queue_free()
	await t.get_tree().process_frame
	await t.get_tree().process_frame
	t.principal = load("res://scenes/principal.tscn").instantiate()
	t.add_child(t.principal)
	await t.get_tree().process_frame
	t.joueur = t.principal.get_node("Joueur")
	h = await t._attendre_histoire()
	joueur = t.joueur
	secteurs = t.principal.secteurs
	aides.set("joueur", joueur)
	t._verifier(joueur.global_position.distance_to(ou) < 1.0, "la partie reprend à %.0f m de là" % joueur.global_position.distance_to(ou))
	await _verifier_le_quartier("à la reprise")
	t._verifier(h.quartiers.size() > 0 and h.quartiers.has(secteurs.case_de(joueur.global_position)), "à la reprise, on ne peut rien examiner")
