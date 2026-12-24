extends RefCounted
## Tests du dessous d'Angers (v44) : marcher dans chaque galerie, passer d'une porte à l'autre de chaque lieu, voir chaque
## chose, suivre le fil d'or, et vivre toute l'histoire. Appelé par test_auto.gd avec --dessous-seul ; à lancer avec
## « --headless --fixed-fps 60 ». --parties=marche,passages,salles,fil,histoire --galeries=0/3 : la première part sur trois
## des galeries, ou des lieux pour « passages ». Les ardoisières ont leurs propres tests (test_fonds.gd).

const Dessous := preload("res://scripts/dessous.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
const Relief := preload("res://scripts/relief.gd")
const Sentiers := preload("res://scripts/sentiers.gd")
const Fonds := preload("res://scripts/fonds.gd")

var t: Node             # test_auto.gd
var h: Node3D           # l'histoire
var d: Dessous
var joueur: CharacterBody3D
var galeries := []
var part := [0, 1]      # la part des lieux : laquelle, sur combien


func lancer(p_test: Node, p_histoire: Node) -> void:
	_preparer(p_test, p_histoire)
	# Au bout de la ligne, rien ne l'arrête en chemin : tout y est fini.
	d.fonds.etape = "fini"
	d.fonds.faits.merge({"vue": 1, "soleil": 1})
	await _jouer({"marche": _marche, "passages": _passages, "salles": _salles, "fil": _fil, "histoire": _histoire}, "dessous")


func _preparer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	d = h.dessous
	joueur = h.joueur
	seed(1409)
	Interieurs.desactive = false
	h.survie.tranquille = true
	galeries = Dessous.plan()["galeries"].keys()


## Celles qu'on a demandées avec --parties=, ou toutes.
func _jouer(parties: Dictionary, titre: String) -> void:
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
		if a.begins_with("--galeries="):
			var l := a.trim_prefix("--galeries=")
			if l.contains("/"):
				part = [int(l.get_slice("/", 0)), int(l.get_slice("/", 1))]
				galeries = range(part[0], galeries.size(), part[1]).map(func(i: int) -> String: return galeries[i])
			else:
				galeries = Array(l.split(","))
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await (parties[nom] as Callable).call()
			print("%s : %s teste" % [titre, nom])


func _verifier(vrai: bool, mot: String) -> void:
	t._verifier(vrai, mot)


func _images(n: int) -> void:
	for f in n:
		await t.get_tree().process_frame


## Marche le long d'un chemin ; rend l'endroit où il est resté coincé, ou INF.
func _suivre(points: Array, secondes: float) -> Vector3:
	var k := 0
	var mieux := INF
	var depuis := 0
	Input.action_press(&"avant")
	Input.action_press(&"courir")
	var bloque := Vector3.INF
	for f in int(secondes * 60.0):
		var ici := joueur.global_position
		while k < points.size() - 1 and Vector2(points[k].x - ici.x, points[k].z - ici.z).length() < 1.1:
			k += 1
			mieux = INF
			depuis = f
		var v: Vector3 = points[k] - ici
		var loin := Vector2(v.x, v.z).length()
		if k == points.size() - 1 and loin < 0.8:
			break
		if loin < mieux - 0.05:
			mieux = loin
			depuis = f
		if f - depuis > 90:
			bloque = ici
			break
		joueur.set("lacet", atan2(-v.x, -v.z))
		if f % 4 == 0:
			OS.delay_msec(1)            # les morceaux se chargent en vraies secondes
		await t.get_tree().physics_frame
	Input.action_release(&"avant")
	Input.action_release(&"courir")
	return bloque


## Le Gras bouche la rue Baudrière : on ne passe ni dessus ni à côté, le fil d'or fait le tour, et une fois parti, on passe.
func _bouchon(nom: String) -> void:
	var r = d.royaume
	_verifier(r.le_gras_est_la() and Sentiers.bouchee, "pas de Gras au debut de l'histoire")
	for cote: Array in [[8.0, 1.0, "baudriere"], [44.0, -1.0, "poissonnerie"]]:
		var points := []
		for k in 24:
			points.append(Dessous.au_long(nom, cote[0] + cote[1] * k * 1.4)[0])
		d.arriver_a(points[0], points[1] - points[0])
		await _images(3)
		var ou := await _suivre(points, 14.0)
		var s: float = Dessous.galerie_proche(joueur.global_position)[2]
		_verifier(ou != Vector3.INF and absf(s - Sentiers.GRAS[1]) < 4.0, "le Gras ne bouche rien en venant de %s : le roi est a %.1f m" % [cote[2], s])
		var autour := Sentiers.tout_autour(joueur.global_position)
		var autre := "poissonnerie" if cote[2] == "baudriere" else "baudriere"
		_verifier(autour[cote[2]][2] == nom and autour[autre][2] != nom, "le fil d'or passe a travers le Gras")
	r.etape = "fini"
	d.royaume.cour.vider()
	await _images(3)
	_verifier(not Sentiers.bouchee and Sentiers.tout_autour(Dessous.au_long(nom, 8.0)[0])["poissonnerie"][2] == nom, "le Gras parti, le fil fait encore le tour")


## D'un bout à l'autre de chaque galerie, en courant, au milieu puis un peu de côté.
func _marche() -> void:
	for nom: String in galeries:
		if nom == Sentiers.GRAS[0]:
			await _bouchon(nom)
		var g: Dictionary = Dessous.plan()["galeries"][nom]
		var long := Dessous.longueur(nom)
		for cote: float in ([0.0] if g["sorte"] in ["ovoide", "tuffeau"] else [0.0, 0.4 if g["sorte"] == "vigneron" else 0.8]):
			var points := []
			var s := 1.0
			while s < long - 0.5:
				var q := Dessous.au_long(nom, s)
				var droite := Vector3.UP.cross(q[1]).normalized()
				# Près des bouts, on revient au milieu pour passer l'arche.
				points.append(q[0] + droite * cote * clampf(minf(s - 5.0, long - 5.0 - s) / 4.0, 0.0, 1.0))
				s += 1.6
			d.arriver_a(points[0], points[1] - points[0])
			await _images(3)
			var ou := await _suivre(points, long / 5.0 + 6.0)
			var p := joueur.global_position
			_verifier(ou == Vector3.INF, "%s (cote %.1f) : coince a %.1f m sur %.0f, en %s" % [nom, cote, Dessous.galerie_proche(p)[2], long, str((p - Vector3(0, 700, 0)).snappedf(0.01))])
			_verifier(absf(p.y - points[-1].y) < 1.2, "%s (cote %.1f) : fini a %.1f m du sol prevu" % [nom, cote, p.y - points[-1].y])
			_verifier(joueur.is_on_floor(), "%s : pas de sol au bout" % nom)
			var fait := String(d.chemins.get(nom, "0"))
			if Dessous.plan()["salles"].has(g["vers"]):
				fait = fait.left(-1)            # il s'est arrêté sur le seuil : le dernier bout se dessine en entrant
			_verifier(not fait.contains("0"), "%s : le plan a des trous (%s)" % [nom, d.chemins.get(nom, "")])
		print("  %s : %.0f m, %d morceaux poses" % [nom, long, d.morceaux.poses.size()])


## D'une porte à l'autre de chaque lieu, puis jusqu'à l'endroit où mène le fil d'or.
func _passages() -> void:
	var lieux: Array = (Dessous.plan()["regards"].keys() + Dessous.plan()["salles"].keys())
	for i in range(part[0], lieux.size(), part[1]):
		if not lieux[i] in Fonds.LIEUX:
			await _passer_par(lieux[i])


func _passer_par(n: String) -> void:
	var portes := []
	for g: String in Dessous.plan()["galeries"]:
		var f: Dictionary = Dessous.plan()["galeries"][g]
		for bout in [[f["de"], 0.0, 1.0], [f["vers"], Dessous.longueur(g), -1.0]]:
			if bout[0] == n:
				portes.append([g, bout[1], bout[2]])
	var bout := Sentiers._fil(n).size() - 1
	var dehors := 5.5 if Dessous.plan()["regards"].has(n) else 2.0
	for a in portes:
		for b in portes:
			if a == b and portes.size() > 1:
				continue
			var points := PackedVector3Array([Dessous.au_long(a[0], a[1] + a[2] * dehors)[0]])
			var de := Sentiers._porte(n, a[0])
			Sentiers._tranche(points, n, de, Sentiers._porte(n, b[0]) if a != b else (0 if de == bout else bout))
			if a != b:
				points.append(Dessous.au_long(b[0], b[1] + b[2] * dehors)[0])
			if points.size() > 1:
				await _aller_de(points, "%s, de %s a %s" % [n, a[0], b[0]])
	print("  %s : %d portes" % [n, portes.size()])


## Il part du premier point et passe par tous les autres, sans se coincer ni changer d'étage.
func _aller_de(p: PackedVector3Array, titre: String, secondes := 40.0) -> void:
	var points := PackedVector3Array([p[0]])
	for k in range(1, p.size()):
		var n := maxi(ceili(p[k - 1].distance_to(p[k]) / 2.0), 1)
		for i in n:
			points.append(p[k - 1].lerp(p[k], (i + 1.0) / n))
	d.arriver_a(points[0], points[1] - points[0])
	await _images(8)
	var ou := await _suivre(Array(points.slice(1)), secondes)
	_verifier(ou == Vector3.INF, "%s : coince en %s" % [titre, str((joueur.global_position - Vector3(0, 700, 0)).snappedf(0.01))])
	_verifier(absf(joueur.global_position.y - points[-1].y) < 0.6 and joueur.is_on_floor(), "%s : fini a %.1f m du sol prevu" % [titre, joueur.global_position.y - points[-1].y])


## Le fil d'or : il se pose sur le sol, mène aux bons endroits, et change d'étage.
func _fil() -> void:
	var g: Node3D = h.guide
	var r = d.royaume
	d.charger({})
	var pret := func() -> bool: return not g.chemin.is_empty()
	# En ville, avant d'avoir vu Régine : vers le parasol.
	joueur.global_position = Relief.au_sol(Vector3(-185, 0, 160), 0.2)
	g.suivre(r.but())
	_verifier(await _attendre(pret, 6.0), "aucun fil vers Regine")
	_verifier(not g.chemin.is_empty() and g.chemin[-1].distance_to(d.tampons.place_de_regine().origin) < 4.0, "le fil ne va pas au parasol")
	r.etape = "descente"
	await _images(40)
	_verifier(g._etage == "roi" and g.chemin[-1].distance_to(d.tampons.ou("roi")) < 3.0, "le fil ne va pas a la plaque (%s)" % g._etage)
	# Il descend : le fil part dans les galeries.
	for etape in [["descente", "r_baudriere", "audience"], ["vannes", "r_freppel", "vanne"], ["baignoire", "r_ralliement", "pilote"], ["traite", "r_port", "signer"]]:
		r.etape = etape[0]
		r.faits["scene/garde"] = 1
		r.faits["scene/audience"] = 1
		d.entrer("toussaint")
		await _images(40)
		var but: Vector3 = r.cour.repere(etape[1], etape[2]).origin
		_verifier(g._sous and not g.chemin.is_empty() and g.chemin[-1].distance_to(but) < 0.6, "%s : le fil finit a %.1f m du but" % [etape[0], g.chemin[-1].distance_to(but) if not g.chemin.is_empty() else INF])
		if etape[0] == "descente":
			r.faits.erase("scene/audience")
			continue             # la suite se joue dans « histoire »
		var long: int = g.chemin.size()
		var pire := 0.0
		var ou := Vector3.INF
		var points := Array(g.chemin.duplicate())
		ou = await _suivre(points.slice(0, long - 1), long / 4.0 + 8.0)
		_verifier(ou == Vector3.INF or h.dialogue.ouvert, "%s : coince en suivant le fil, en %s" % [etape[0], str((joueur.global_position - Vector3(0, 700, 0)).snappedf(0.01))])
		for k in range(maxi(g.chemin.size() - 30, 0), g.chemin.size() - 1):
			var t := joueur.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(g.chemin[k] + Vector3(0, 1, 0), g.chemin[k] - Vector3(0, 2, 0), 1))
			pire = maxf(pire, absf(t["position"].y - g.chemin[k].y) if not t.is_empty() else 9.0)
		_verifier(pire < 0.12, "%s : le fil flotte a %.2f m du sol" % [etape[0], pire])
		print("  %s : %d m de fil" % [etape[0], long])
		if h.dialogue.ouvert:
			await _parler(0)
		_verifier(await _attendre(func() -> bool: return not d.occupe() and not h.dialogue.ouvert, 60.0), "%s : reste occupe" % etape[0])
	# Un but là-haut : le fil mène à une échelle.
	r.etape = "fini"
	d.arriver_a(d.pied("freppel"), Vector3.RIGHT)
	g.suivre({"cle": "lieu", "nom": "essai", "ou": Relief.au_sol(Vector3(-240, 0, -350)), "icone": "fleche", "porte": false})
	await _images(40)
	_verifier(g._etage == "carmes" and g.chemin[-1].distance_to(d.pied("carmes")) < 0.6, "vers la Doutre, il remonte par %s" % g._etage)
	# Et un lieu du dessous vu depuis la ville : la plaque ouverte la plus utile.
	d.sortir_direct()
	await _images(20)
	d.ouvertes = {"roi": true, "marceau": true, "gare": true}
	g.suivre({"cle": "sous", "lieu": "mithra", "nom": "Le temple", "ou": Vector3.ZERO, "icone": "fleche", "porte": false})
	await _images(40)
	_verifier(g._etage == "marceau", "vers Mithra, il descend par %s" % g._etage)
	for lieu: String in Dessous.plan()["salles"].keys() + Dessous.plan()["regards"].keys():
		_verifier(g.itineraires(Vector3.ZERO, lieu).size() == 1 and g.tout_le_chemin(Vector3.ZERO, lieu).size() > 3, "aucun trajet vers %s" % lieu)
	g.cesser()


func _salles() -> void:
	for nom: String in Dessous.plan()["salles"]:
		if nom in Fonds.LIEUX:
			continue
		var points: Dictionary = Morceaux.fiches()["s_" + nom].get("points", {})
		for cle: String in points:
			if not cle in ["axe", "taurin", "gontran"]:        # l'axe d'une vanne, et la place de deux habitants
				await _se_tenir(nom, cle)
	# Devant une chose, c'est elle qui répond ; au pied d'une échelle, c'est l'échelle, même quand quelqu'un veut parler.
	var avant: String = d.royaume.etape
	for etape in ["descente", "baignoire", "fini"]:
		d.royaume.etape = etape
		for morceau: String in Morceaux.fiches():
			var nom := morceau.substr(2)
			if nom in Fonds.LIEUX:
				continue
			var ecrits: Dictionary = Dessous.textes()["lieux"].get(nom, {}).get("points", {})
			var points: Dictionary = {} if morceau.begins_with("g_") else Morceaux.fiches()[morceau].get("points", {})
			for cle: String in ecrits.keys().filter(func(c: String) -> bool: return points.has(c)):
				var p: Array = points[cle]
				d.arriver_a(Morceaux.origine(morceau) + Vector3(p[0], p[1], p[2]), Vector3(sin(p[3]), 0, cos(p[3])))
				await _images(12)
				if d.royaume.permis(nom, cle):
					_verifier(d.action() == d.royaume.verbe(nom, cle, ecrits[cle]), "%s, %s, a l'etape %s : « %s » a la place" % [nom, cle, etape, d.action()])
			if morceau.begins_with("r_"):
				var r: Dictionary = Dessous.plan()["regards"][nom]
				var pied := d.pied(nom)
				d.arriver_a(pied + (Vector3(r["x"], pied.y, r["z"]) - pied).normalized() * 0.55, Vector3(r["x"], pied.y, r["z"]) - pied)
				await _images(12)
				_verifier(d.action() in ["remonter", "pousser la plaque"], "%s, au pied de l'echelle, a l'etape %s : « %s »" % [nom, etape, d.action()])
	d.royaume.etape = avant
	# Quitté sous terre, le règne reprend dehors, les pieds au sol, à côté d'une plaque qui s'ouvre d'en haut.
	for nom in ["hublot", "mithra", "caves", "cairn"]:
		var points: Dictionary = Morceaux.fiches()["s_" + nom]["points"]
		var p: Array = points.values()[0]
		d.arriver_a(Morceaux.origine("s_" + nom) + Vector3(p[0], p[1], p[2]), Vector3.BACK)
		await _images(4)
		var ou: Vector3 = d.au_dessus()
		var plaque := d.regard_proche(joueur.global_position)
		_verifier(Relief.dehors(ou) and absf(ou.y - Relief.hauteur(ou.x, ou.z)) < 0.6 and ou.distance_to(d.tampons.ou(plaque)) < 1.8, "quitte dans %s : il reprendrait en %s" % [nom, ou])
		_verifier(plaque in d.etat()["ouvertes"], "quitte dans %s : la plaque %s resterait fermee" % [nom, plaque])


## À ce point de cette salle, le roi a les pieds sur le sol, et rien ne le repousse.
func _se_tenir(nom: String, cle: String) -> void:
	var p: Array = Morceaux.fiches()["s_" + nom]["points"][cle]
	var ou := Morceaux.origine("s_" + nom) + Vector3(p[0], p[1], p[2])
	d.arriver_a(ou, Vector3(sin(p[3]), 0, cos(p[3])))
	await _images(24)
	var ici := joueur.global_position
	_verifier(joueur.is_on_floor() and absf(ici.y - ou.y) < 0.45, "%s, %s : le roi est a %.2f m du point" % [nom, cle, ici.y - ou.y])
	_verifier(Vector2(ici.x - ou.x, ici.z - ou.z).length() < 0.6, "%s, %s : repousse de %.2f m" % [nom, cle, Vector2(ici.x - ou.x, ici.z - ou.z).length()])
	_verifier(d.place.get("nom", "") == nom, "%s, %s : se croit dans %s" % [nom, cle, d.place])


# --- L'histoire, du parasol au traité --------------------------------------------------------------------------------------------

## Attend qu'une chose soit vraie, au plus `secondes`.
func _attendre(quoi: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if quoi.call():
			return true
		await t.get_tree().process_frame
	return quoi.call()


## Mène la conversation ouverte jusqu'au bout, en prenant à chaque fois la réponse `rang` ; rend ce qui s'est dit.
func _parler(rang := 0) -> PackedStringArray:
	var dit := PackedStringArray()
	for k in 200:
		if not h.dialogue.ouvert:
			break
		var n: Dictionary = h.dialogue.noeuds[h.dialogue.courant]
		dit.append("%s : %s" % [n.get("qui", ""), String(n.get("texte", ""))])
		if h.dialogue.a_des_choix():
			h.dialogue.choisir(mini(rang, h.dialogue._choix_de(n).size() - 1))
		else:
			h.dialogue.avancer(true)
		await _images(2)
	await _images(4)
	return dit


func _tourne_vers(ou: Vector3) -> void:
	var v := ou - joueur.global_position
	joueur.set("lacet", atan2(-v.x, -v.z))


## Devant quelqu'un du dessous, à cette distance ; rend ce que ferait la touche E.
func _devant(id: String, loin: float) -> String:
	var r: Transform3D = d.royaume.cour._distribution()[id][2]
	d.arriver_a(Vector3(r.origin.x, d.morceaux.origine(_morceau_de(r.origin)).y, r.origin.z) + r.basis.z * loin, -r.basis.z)
	await _images(30)
	return d.action()


func _morceau_de(ou: Vector3) -> String:
	var p := Dessous.situer(ou)
	return ("r_" if p["sorte"] == "regard" else "s_") + String(p["nom"])


func _histoire() -> void:
	var r = d.royaume
	d.charger({})
	_verifier(r.etape == "inconnu", "histoire : depart a l'etape %s" % r.etape)
	# Régine, en ville : on ne descend pas sans lui parler.
	joueur.global_position = d.tampons.a_cote("roi")
	await _images(90)
	_verifier(r.cour.gens.has("regine"), "Regine n'est pas a son parasol")
	_verifier(not d.plaque_proche(joueur.global_position).is_empty(), "la premiere plaque n'est pas a portee")
	_verifier(d.soulever("roi") and h.dialogue.ouvert, "la plaque s'ouvre sans parler a Regine")
	var dit := await _parler()
	_verifier(dit.size() > 10 and r.etape == "descente", "Regine : %d repliques, etape %s" % [dit.size(), r.etape])
	# Au bord du trou, on descend ; un pas en arrière, on lui parle encore.
	var trou: Vector3 = d.tampons.ou("roi")
	var bord := joueur.global_position - trou
	_verifier(d.plaque_proche(joueur.global_position)[1] == "roi", "au bord du trou, Regine passe encore devant la plaque")
	var recul: Array = d.plaque_proche(trou + bord.normalized() * 1.5)
	_verifier(not recul.is_empty() and recul[1] == "regine", "un pas en arriere, Regine ne repond plus")
	_verifier(d.soulever("roi"), "la plaque ne s'ouvre pas")
	_verifier(await _attendre(func() -> bool: return d.dedans() and not d.occupe() and not d.interieurs.occupe, 8.0), "il ne descend pas")
	_verifier(d.lanterne.active, "pas de lanterne")
	# Le garde l'arrête tout seul, la cour aussi.
	await _devant("garde", 2.2)
	_verifier(await _attendre(func() -> bool: return h.dialogue.ouvert, 2.0), "le garde le laisse passer sans un mot")
	await _parler(1)
	_verifier(r.faits.has("scene/garde") and r.etape == "descente", "le garde n'a pas fini")
	await _devant("grignote", 3.2)
	_verifier(await _attendre(func() -> bool: return h.dialogue.ouvert, 2.0), "Grignote ne le recoit pas")
	dit = await _parler(2)
	_verifier(r.etape == "vannes", "apres l'audience : etape %s" % r.etape)
	for id in ["rat_1", "rat_2", "rat_3", "rat_7", "rat_8", "rat_9"]:
		_verifier(r.a_dire(id) and r.parler(id), "%s n'a rien a dire" % id)
		await _images(3)
	# Le bouchon dort en travers de la galerie.
	d.arriver_a(Dessous.au_long("g_baudriere_bas", 23.4)[0], Dessous.au_long("g_baudriere_bas", 24.0)[1])
	await _images(30)
	_verifier(d.action() == "toucher le Gras", "devant le Gras : « %s »" % d.action())
	_verifier(d.servir(), "le Gras ne se laisse pas toucher")
	Input.action_press(&"avant")
	_tourne_vers(Dessous.au_long("g_baudriere_bas", 30.0)[0])
	await _images(150)
	Input.action_release(&"avant")
	_verifier(Dessous.galerie_proche(joueur.global_position)[2] < 25.0, "il traverse le Gras")
	# Les trois vannes.
	var k := 0
	for lieu: String in r.VANNES:
		var q: Transform3D = r.cour.repere(r.VANNES[lieu], "vanne")
		d.arriver_a(q.origin, q.basis.z)
		await _images(30)
		_verifier(d.action() == "tourner la vanne", "%s : « %s »" % [lieu, d.action()])
		_verifier(d.servir(), "%s : la vanne ne repond pas" % lieu)
		k += 1
		_verifier(await _attendre(func() -> bool: return r.vannes.size() == k and not d.occupe(), 12.0), "%s : la vanne ne tourne pas" % lieu)
	_verifier(await _attendre(func() -> bool: return r.etape == "baignoire", 5.0), "trois vannes ouvertes, etape %s" % r.etape)
	# La baignoire, le Gras, le silure, le traité.
	var verbe := await _devant("pilote", 1.3)
	_verifier(verbe == "parler à le pilote" or verbe.begins_with("parler"), "devant le pilote : « %s »" % verbe)
	_verifier(d.servir() and h.dialogue.ouvert, "le pilote ne dit rien")
	await _parler(0)
	_verifier(await _attendre(func() -> bool: return r.nacelle != null, 5.0), "il n'embarque pas")
	var debut := Engine.get_process_frames()
	_verifier(await _attendre(func() -> bool: return r.nacelle == null, 110.0), "la descente ne finit pas")
	print("  descente : %.0f s, %d canards" % [(Engine.get_process_frames() - debut) / 60.0, r.record])
	_verifier(await _attendre(func() -> bool: return h.dialogue.ouvert, 30.0), "personne ne signe")
	dit = await _parler(0)
	_verifier(dit.size() > 9 and r.etape == "fini", "le traite : %d repliques, etape %s" % [dit.size(), r.etape])
	_verifier(d.ouvertes.size() == 14, "%d plaques ouvertes" % d.ouvertes.size())
	_verifier(not joueur.get("bloque") and not d.occupe(), "il reste coince apres le traite")
	# Ce que la sauvegarde retient.
	var e: Dictionary = JSON.parse_string(JSON.stringify(d.etat()))
	d.sortir_direct()
	await _images(5)
	d.charger(e)
	_verifier(r.etape == "fini" and r.vannes.size() == 3 and d.ouvertes.size() == 14 and r.record > 0, "la sauvegarde oublie le royaume")

