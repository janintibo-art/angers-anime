extends "res://tests/test_gens.gd"
## Tests des monuments que l'on visite. Ceux d'Angers (v53) : la collégiale Saint-Martin, l'abbatiale Toussaint, l'église de
## la Trinité, l'abbatiale du Ronceray, la tour Saint-Aubin et le logis Pincé. Ceux du sud (v54) : l'église Saint-Aubin, le
## château et l'église Saint-Maurille des Ponts-de-Cé, l'église Saint-Pierre d'Érigné et l'église Saint-Venant de Mûrs. Ceux de
## la v55 : le palais des évêques et le Muséum, où l'on monte à l'étage, la chapelle de l'Esvière, la Madeleine, Saint-Léonard
## et l'église de Sainte-Gemmes-sur-Loire. Ceux de l'ouest (v56), trois maisons du roi René : le logis de Belligan et son
## escalier à vis, le couvent de la Baumette, le cellier de Chanzé.
## Les vingt salles et leurs textes sont là, on entre par la porte de la rue et l'on ressort par celle de la salle, on ne
## traverse aucun mur, on monte les escaliers et les marches des chœurs, le roi dit ce qu'il a à dire une fois et pas deux, la
## chronique compte, la partie s'en souvient, et deux salles voisines ne se gênent pas.
## Appelé par test_auto.gd avec --monuments-seuls ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=donnees,portes,salles,etages,estrades,visites,voisines,reprise,carte : seulement celles-là.
## --salles=pince,museum… : les parties « portes », « salles » et « estrades » ne regardent que ces monuments.

const Visites := preload("res://scripts/visites.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Paysage := preload("res://scripts/paysage.gd")
const PageCarte := preload("res://scripts/page_carte.gd")
const Parties := preload("res://scripts/parties.gd")
const Casque := preload("res://scripts/casque.gd")

## Ce que chaque salle doit au moins avoir : sa hauteur sous voûte (m), ses cartels, ses triangles.
const ATTENDU := {"collegiale": [15.0, 6, 30000], "toussaint": [15.0, 12, 30000], "trinite": [18.0, 5, 40000], "ronceray": [12.0, 12, 20000],
	"tour_aubin": [8.0, 5, 5000], "pince": [4.0, 9, 10000],
	"aubin_pdc": [12.0, 7, 30000], "chateau_pdc": [5.0, 12, 15000], "maurille": [14.0, 6, 40000], "erigne": [9.0, 5, 12000], "venant": [11.0, 5, 50000],
	"eveche": [13.0, 9, 90000], "museum": [10.0, 14, 60000], "esviere": [8.0, 6, 40000], "madeleine": [15.0, 8, 60000], "leonard": [25.0, 8, 40000], "gemmes": [11.0, 7, 50000],
	"belligan": [14.0, 21, 90000], "baumette": [11.0, 11, 30000], "chanze": [6.0, 8, 20000]}
## Combien il y en a, en chiffres et en toutes lettres.
const NOMBRE := 20
const EN_LETTRES := "Vingt monuments sur vingt"
## Les étages, à pied depuis l'entrée : la salle, la hauteur du plancher d'en haut, puis les points de passage (x, z).
const ESCALIERS := [
	["eveche", 6.0, [3.0, 27.5], [2.0, 33.0], [1.0, 37.5], [-3.5, 37.7], [-3.5, 42.1], [-7.7, 42.1], [-7.7, 37.5], [-2.0, 37.5], [1.2, 37.5], [4.3, 34.5], [4.3, 25.0]],
	["museum", 4.8, [3.0, 25.0], [3.0, 19.0], [4.3, 13.5], [4.3, 11.0], [1.1, 10.4], [1.1, 4.7], [7.5, 4.7], [7.5, 10.9], [4.3, 11.0], [4.3, 14.5], [4.3, 26.0]],
	["belligan", 4.1, [7.0, 9.55], "un tour", [7.0, 9.55], [5.0, 9.8]],
	["belligan", 8.2, [7.0, 9.55], "un tour", "un tour", [7.4, 9.55], [5.5, 9.55], [4.0, 6.0]]]
## Un tour de l'escalier à vis, de la porte de la tour à la porte du dessus.
const VIS := [[8.75, 9.55], [8.97, 8.86], [9.44, 8.46], [10.05, 8.35], [10.64, 8.57], [11.04, 9.04], [11.15, 9.65], [10.93, 10.24], [10.46, 10.64],
	[9.85, 10.75], [9.26, 10.53], [8.75, 9.55]]
## D'autres salles du jeu ont un chœur, ou une estrade.
const AUTRES_CHOEURS := ["cathedrale", "chapelle", "apocalypse"]

var v: Visites
var inter: Node3D
var portes := []            # les monuments à regarder (--salles=)


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	r = h.rumeur
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	inter = t.principal.get_node("Interieurs")
	v = h.visites
	Interieurs.desactive = false          # les portes prennent le roi, comme dans le jeu
	seed(1480)
	t._verifier(v != null and v.pret, "les visites ne sont pas prêtes")
	if v == null or not v.pret:
		return
	var parties := {"donnees": _donnees, "portes": _portes, "salles": _salles, "etages": _etages, "estrades": _estrades, "visites": _visites, "voisines": _voisines, "reprise": _reprise, "carte": _carte}
	var voulues := PackedStringArray()
	portes = Visites.PORTES
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
		if a.begins_with("--salles="):
			var noms := a.trim_prefix("--salles=").split(",")
			portes = Visites.PORTES.filter(func(p: Dictionary) -> bool: return String(p["id"]) in noms)
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			_table_rase()
			_remettre()
			await (parties[nom] as Callable).call()
			print("monuments : %s teste" % nom)
	_remettre()


# --- Aides -------------------------------------------------------------------------------------------------------------

## Le roi est dehors, il n'a rien visité et n'a rien dit.
func _remettre() -> void:
	for a: StringName in [&"avant", &"courir"]:
		Input.action_release(a)
	if inter.dedans != "":
		inter.sortir_direct(true)
	for p: Dictionary in Visites.PORTES:
		h.drapeaux.erase(Visites.DRAPEAU + String(p["id"]))
	Chronique.compte.erase("monuments")
	h.bandeau.text = ""


func _attendre_que(vrai: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if vrai.call():
			return true
		await t.get_tree().physics_frame
	return vrai.call()


func _piece(id: String) -> Node3D:
	return inter.pieces[id] as Node3D


## Où est le roi dans la salle, vu d'en haut.
func _ici(id: String) -> Vector3:
	return joueur.global_position - _piece(id).position


func _contour(id: String) -> PackedVector2Array:
	var c := PackedVector2Array()
	for p in (_piece(id).get_meta("fiche") as Dictionary)["contour"]:
		c.append(Vector2(p[0], p[1]))
	return c


## Marche tout droit dans la salle, de `depart` vers `lacet`, et rend où il s'arrête.
func _marcher(id: String, depart: Vector3, lacet: float, images: int, courir := true) -> Vector3:
	joueur.global_position = _piece(id).position + depart
	joueur.velocity = Vector3.ZERO
	joueur.lacet = lacet
	Input.action_press(&"avant")
	if courir:
		Input.action_press(&"courir")
	for f in images:
		await t.get_tree().physics_frame
	Input.action_release(&"avant")
	Input.action_release(&"courir")
	return _ici(id)


## Marche d'un point de passage (x, z) à l'autre, et rend où il s'arrête.
func _suivre(id: String, points: Array) -> Vector3:
	joueur.velocity = Vector3.ZERO
	for k in points.size():
		var but: Vector3 = _piece(id).position + Vector3(points[k][0], 0, points[k][1])
		Input.action_press(&"avant")
		for f in 420:
			var reste: Vector3 = but - joueur.global_position
			reste.y = 0.0
			if reste.length() < 0.35:
				break
			joueur.lacet = atan2(-reste.x, -reste.z)
			await t.get_tree().physics_frame
		Input.action_release(&"avant")
	return _ici(id)


## Y a-t-il un meuble ou une colonne à moins de `marge` de ce point du sol ?
func _encombre(fiche: Dictionary, ou: Vector3, marge: float, au_dessus := 0.05) -> bool:
	for s: Array in fiche.get("solides", []):
		if float(s[1]) - float(s[4]) * 0.5 < 1.7 and float(s[1]) + float(s[4]) * 0.5 > au_dessus:
			var d := Vector3(ou.x - float(s[0]), 0, ou.z - float(s[2])).rotated(Vector3.UP, -float(s[6]))
			if absf(d.x) < float(s[3]) * 0.5 + marge and absf(d.z) < float(s[5]) * 0.5 + marge:
				return true
	for c: Array in fiche.get("colonnes", []):
		if Vector2(ou.x - float(c[0]), ou.z - float(c[2])).length() < float(c[3]) + marge:
			return true
	return false


# --- Les parties ----------------------------------------------------------------------------------------------------------

func _donnees() -> void:
	var fiches: Dictionary = Interieurs.fiches()
	var textes: Dictionary = v.textes
	t._verifier(Visites.PORTES.size() == NOMBRE and ATTENDU.size() == NOMBRE and Chronique.MONUMENTS == NOMBRE, "il n'y a pas %d monuments (%d)" % [NOMBRE, Visites.PORTES.size()])
	var dits := {}
	for p: Dictionary in Visites.PORTES:
		var id := String(p["id"])
		t._verifier(ATTENDU.has(id) and v.en_est(id), "%s : monument inattendu" % id)
		t._verifier(absf(Vector2(p["nx"], p["nz"]).length() - 1.0) < 0.01 and p.has("pierre") and String(p["nom"]).length() > 8, "%s : porte mal décrite" % id)
		# La salle : son maillage, son image, et ce que le jeu doit en savoir.
		t._verifier(fiches.has(id) and ResourceLoader.exists("res://salles/%s.res" % id) and ResourceLoader.exists("res://salles/%s.png" % id), "%s : il manque la salle" % id)
		if not fiches.has(id) or not ATTENDU.has(id):
			continue
		var f: Dictionary = fiches[id]
		var contour: Array = f["contour"]
		var z0 := INF
		var z1 := -INF
		for c in contour:
			z0 = minf(z0, c[1])
			z1 = maxf(z1, c[1])
		t._verifier(contour.size() >= 4 and float(f["hauteur"]) >= float(ATTENDU[id][0]), "%s : salle trop basse (%.1f m) ou sans contour" % [id, float(f["hauteur"])])
		t._verifier(float(f["milieu"]) > z0 + 1.0 and float(f["milieu"]) < z1 - 1.0, "%s : la porte de sortie n'est pas sur un mur de la salle" % id)
		t._verifier(not (f.get("lampes", []) as Array).is_empty() and f.has("clarte") and f.has("soleil"), "%s : pas de lampes, ou pas de lumière pour les personnages" % id)
		var cartels: Array = f.get("cartels", [])
		t._verifier(cartels.size() >= int(ATTENDU[id][1]), "%s : %d cartels" % [id, cartels.size()])
		for c in cartels:
			var titre := String(c[4])
			var texte := String(c[5])
			t._verifier(titre.length() >= 4 and titre.length() <= 36 and texte.length() >= 12 and texte.split("\n").size() <= 3, "%s : cartel mal écrit (%s)" % [id, titre])
			t._verifier(not (titre + texte).contains("\\") and Array(texte.split("\n")).all(func(l: String) -> bool: return l.length() <= 40), "%s : cartel trop long (%s)" % [id, titre])
		# Les textes : une première phrase, trois réflexions, toutes différentes, toutes dites par le roi avec sa voix.
		var d: Dictionary = textes.get(id, {})
		var lignes: Array = [d.get("premiere", "")] + (d.get("retour", []) as Array)
		t._verifier(lignes.size() >= 4, "%s : il manque des phrases (%d)" % [id, lignes.size()])
		for x: String in lignes:
			t._verifier(x.begins_with("René : « ") and x.ends_with(" »") and x.length() <= 170 and not x.contains("\n"), "%s : phrase mal écrite : %s" % [id, x])
			t._verifier(_voix_de(x), "%s : pas de voix pour : %s" % [id, x])
			t._verifier(not dits.has(x), "%s : phrase dite deux fois : %s" % [id, x])
			dits[x] = true
		# L'air qu'on y joue, le fond de pierre, le dessin de la carte.
		t._verifier(Sons.LIEUX.has(id) and Paysage.fond_de(id) == "ville/salle_pierre", "%s : pas d'air, ou pas le fond sonore d'une salle de pierre" % id)
		t._verifier(PageCarte.SALLES.has(id) and Apparence.objet(String(PageCarte.SALLES.get(id, "inconnu"))).region.position != Apparence.objet("inconnu").region.position,
			"%s : pas de dessin pour la carte" % id)
	var fin := String(textes.get("tout_vu", ""))
	t._verifier(fin.contains("René : « ") and fin.contains(EN_LETTRES) and _voix_de(fin), "la phrase de la dernière visite est mal écrite, ou sans voix")
	t._verifier(v.mot("logis", true) == "" and v.mot("tout_vu", true) == "" and not v.en_est("tout_vu"), "le roi parle de monuments qui n'en sont pas")
	# Tous les cartels du jeu tiennent sur leur plaque, ceux de la galerie du château compris : titre sur une ligne ou deux,
	# texte sans mot coupé (c'est le jeu qui met en page : interieurs.gd).
	var plaques := 0
	for nom: String in fiches:
		for c: Array in (fiches[nom] as Dictionary).get("cartels", []):
			var page: Dictionary = Interieurs.page_de_cartel(String(c[4]), String(c[5]))
			plaques += 1
			t._verifier(page["tient"] and int(page["corps"][0]) >= 42, "%s : le cartel « %s » déborde de sa plaque" % [nom, c[4]])
	t._verifier(plaques >= 90, "il manque des cartels (%d)" % plaques)


## On entre par la rue en marchant, on ressort par la porte de la salle en marchant.
func _portes() -> void:
	for p: Dictionary in portes:
		var id := String(p["id"])
		var n := Vector3(p["nx"], 0, p["nz"])
		var seuil := Vector3(p["x"], 0, p["z"])
		t._verifier(inter.portes.has(id) and h.lieux.has("porte_" + id), "%s : la porte n'est pas dans la ville" % id)
		if not inter.portes.has(id):
			continue
		# L'écriteau : le nom en entier, et plus loin du mur que sa demi-largeur. Tourné vers la caméra, il s'enfonçait
		# dans la façade dès qu'on arrivait de biais, et son début disparaissait (« eau des Ponts-de-Cé »).
		var ecriteau: Label3D = null
		for enfant in t.principal.ville.get_children():
			if enfant is Label3D and String(enfant.text).begins_with("Entrer") and Vector2(enfant.position.x - seuil.x, enfant.position.z - seuil.z).length() < 2.5:
				ecriteau = enfant
		var prevu: Array = Interieurs.ecriteau_de_porte(String(p["nom"]))
		t._verifier(ecriteau != null and ecriteau.text.replace("\n", " ") == "Entrer " + String(p["nom"]), "%s : l'écriteau de la porte ne dit pas le nom du lieu" % id)
		if ecriteau != null:
			var ecart := Vector2(ecriteau.position.x - seuil.x, ecriteau.position.z - seuil.z).dot(Vector2(n.x, n.z))
			t._verifier(ecriteau.text == String(prevu[0]) and ecart >= float(prevu[1]) and float(prevu[1]) < 1.0,
				"%s : l'écriteau s'enfonce dans la façade vu de biais (large de %.2f m, à %.2f m du mur)" % [id, float(prevu[1]) * 2.0, ecart])
		await _poser(seuil + n * 3.2, -n, 30)
		var devant: Vector3 = joueur.global_position
		t._verifier(Vector2(devant.x - seuil.x - n.x * 3.2, devant.z - seuil.z - n.z * 3.2).length() < 0.6 and joueur.is_on_floor(),
			"%s : on ne tient pas debout devant la porte (%s)" % [id, devant])
		# La porte est dans le plan de la façade : ni noyée dans le mur, ni plantée devant lui.
		var oeil := Vector3(seuil.x + n.x * 3.0, devant.y + 1.8, seuil.z + n.z * 3.0)
		var touche: Dictionary = joueur.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(oeil, oeil - n * 6.0, 1, [joueur.get_rid()]))
		var avance := 3.0 - oeil.distance_to(touche["position"]) if not touche.is_empty() else INF
		t._verifier(absf(avance) < 0.12, "%s : la façade est à %.2f m de la porte" % [id, avance])
		Input.action_press(&"avant")
		var entre := await _attendre_que(func() -> bool: return inter.dedans == id, 5.0)
		Input.action_release(&"avant")
		t._verifier(entre, "%s : on n'entre pas en marchant vers la porte (roi en %s)" % [id, joueur.global_position])
		if not entre:
			continue
		await _attendre_que(func() -> bool: return not inter.occupe, 4.0)
		var arrive := _ici(id)
		var milieu := float(_piece(id).get_meta("milieu"))
		t._verifier(not inter.occupe and not t.principal.ville.visible and _piece(id).visible, "%s : la salle ne s'ouvre pas" % id)
		t._verifier(Vector2(arrive.x - 3.0, arrive.z - milieu).length() < 1.2 and arrive.y > -0.1 and arrive.y < 0.6, "%s : le roi n'arrive pas devant la porte de la salle (%s)" % [id, arrive])
		t._verifier(_piece(id).get_node_or_null("Sortie") != null, "%s : pas d'écriteau de sortie" % id)
		# Demi-tour : la porte est dans son dos.
		joueur.lacet = PI * 0.5
		Input.action_press(&"avant")
		var sorti := await _attendre_que(func() -> bool: return inter.dedans == "", 5.0)
		Input.action_release(&"avant")
		t._verifier(sorti, "%s : on ne ressort pas en marchant vers la porte (roi en %s)" % [id, _ici(id)])
		if not sorti:
			inter.sortir_direct(true)
			continue
		await _attendre_que(func() -> bool: return not inter.occupe, 4.0)
		await _images(20)
		var dehors: Vector3 = joueur.global_position
		t._verifier(t.principal.ville.visible and Vector2(dehors.x - seuil.x, dehors.z - seuil.z).length() < 5.0 and absf(dehors.y - Relief.hauteur(dehors.x, dehors.z)) < 0.6,
			"%s : le roi ne se retrouve pas devant le monument (%s)" % [id, dehors])
		# Ressorti, il ne rentre pas tout seul.
		await _images(60)
		t._verifier(inter.dedans == "", "%s : la porte reprend le roi qui vient de sortir" % id)


## Dans chaque salle : elle est entière, le roi tient debout où il arrive, et aucun mur ne le laisse passer.
func _salles() -> void:
	for p: Dictionary in portes:
		var id := String(p["id"])
		inter.entrer_direct(id)
		var piece := _piece(id)
		var fiche: Dictionary = piece.get_meta("fiche")
		var milieu := float(piece.get_meta("milieu"))
		var salle := piece.get_node_or_null("Salle") as MeshInstance3D
		var triangles := 0
		if salle and salle.mesh:
			for k in salle.mesh.get_surface_count():
				triangles += (salle.mesh.surface_get_arrays(k)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		t._verifier(triangles >= int(ATTENDU[id][2]), "%s : salle vide ou trop pauvre (%d triangles)" % [id, triangles])
		var ecrits := piece.find_children("*", "Label3D", true, false).size()
		t._verifier(ecrits >= 2 * (fiche["cartels"] as Array).size() + 1, "%s : il manque des cartels (%d écrits)" % [id, ecrits])
		await _lecture(id, piece, fiche["cartels"])
		# Il tient debout où il arrive, sans rien sous les pieds ni dans le ventre.
		for f in 40:
			await t.get_tree().physics_frame
		var ou := _ici(id)
		t._verifier(Vector2(ou.x - 3.0, ou.z - milieu).length() < 0.3 and ou.y > -0.05 and ou.y < 0.2 and joueur.is_on_floor(), "%s : le roi arrive dans un meuble, ou en l'air (%s)" % [id, ou])
		# Huit directions, en courant : il reste dans les murs, les pieds par terre.
		var contour := _contour(id)
		for d in 8:
			var fin := await _marcher(id, Vector3(3.0, 0.3, milieu), TAU * d / 8.0, 170)
			if inter.dedans != id or inter.occupe:
				# Vers l'ouest, c'est la porte : il est sorti par elle, on le fait rentrer.
				t._verifier(d in [1, 2, 3], "%s : le roi se retrouve dehors en courant vers %d" % [id, d])
				await _attendre_que(func() -> bool: return not inter.occupe and inter.dedans == "", 5.0)
				t._verifier(inter.dedans == "" and t.principal.ville.visible, "%s : la porte de sortie ne rend pas le roi à la ville" % id)
				inter.entrer_direct(id)
				continue
			t._verifier(Geometry2D.is_point_in_polygon(Vector2(fin.x, fin.z), contour) and fin.y > -0.3 and fin.y < 2.6, "%s : le roi sort des murs vers %d (%s)" % [id, d, fin])
		inter.sortir_direct(true)
		await _images(4)
		t._verifier(t.principal.ville.visible and not piece.visible and piece.process_mode == Node.PROCESS_MODE_DISABLED, "%s : la salle ne se referme pas derrière le roi" % id)


## Devant chaque cartel, tourné vers lui, le roi en lit le texte en grand, en haut de l'image ; le dos tourné, plus rien.
## Dans le casque, on se penche sur la plaque : rien ne s'affiche.
func _lecture(id: String, piece: Node3D, cartels: Array) -> void:
	var contour := _contour(id)
	var face := Vector3.ZERO
	for c: Array in cartels:
		face = Vector3(sin(float(c[3])), 0, cos(float(c[3])))
		var place: Vector3 = Vector3(c[0], float(c[1]) - 0.90, c[2]) + face * 0.85          # au pied de la plaque, à son étage
		t._verifier(Geometry2D.is_point_in_polygon(Vector2(place.x, place.z), contour), "%s : pas de place pour lire le cartel « %s »" % [id, c[4]])
		joueur.velocity = Vector3.ZERO
		joueur.global_position = piece.position + place
		inter._regarder(-face)
		await _images(3)
		t._verifier(inter.cartel_lu() == ("" if Casque.actif() else String(c[4])), "%s : le cartel « %s » ne se lit pas (lu : « %s »)" % [id, c[4], inter.cartel_lu()])
	inter._regarder(face)
	await _images(3)
	t._verifier(inter.cartel_lu() != String(cartels[-1][4]), "%s : un cartel reste affiché quand le roi lui tourne le dos" % id)
	joueur.global_position = piece.position + Vector3(3.0, 0.3, float(piece.get_meta("milieu")))


## Au palais des évêques et au Muséum, il y a un étage ; au logis de Belligan, deux, et l'on y monte par la vis de la tour. Le
## roi monte et redescend à pied, le plancher le porte, et c'est la lumière d'en haut qui l'éclaire.
func _etages() -> void:
	for e: Array in ESCALIERS:
		var id := String(e[0])
		inter.entrer_direct(id)
		await _images(10)
		var fiche: Dictionary = _piece(id).get_meta("fiche")
		var plancher := float(e[1])
		var chemin := []
		for p in e.slice(2):
			chemin += VIS if p is String else [p]
		var etages: Array = fiche.get("etages", [])
		t._verifier(etages.any(func(x: Dictionary) -> bool: return absf(float(x["y"]) - plancher) < 0.05), "%s : l'étage à %.1f m n'a pas sa lumière" % [id, plancher])
		var monte := await _suivre(id, chemin)
		t._verifier(absf(monte.y - plancher) < 0.15 and joueur.is_on_floor(), "%s : on ne monte pas à l'étage (roi en %s)" % [id, monte])
		inter._eclairer_personnages(1.0)
		var en_haut := float(_piece(id).get_meta("force_perso"))
		# Le plancher tient : huit directions en courant. Vers l'escalier, on peut descendre ; ailleurs, non.
		var contour := _contour(id)
		for d in 8:
			var fin := await _marcher(id, Vector3(monte.x, plancher + 0.1, monte.z), TAU * d / 8.0, 130)
			var escalier := false
			for r: Array in fiche.get("rampes", []):
				escalier = escalier or Geometry2D.get_closest_point_to_segment(Vector2(fin.x, fin.z), Vector2(r[0], r[2]), Vector2(r[3], r[5])).distance_to(Vector2(fin.x, fin.z)) < 2.5
			# La vis monte aussi : dans la tour, on peut se retrouver plus haut comme plus bas.
			var tour := (fiche.get("vis", []) as Array).any(func(x: Array) -> bool: return Vector2(fin.x - float(x[0]), fin.z - float(x[1])).length() < float(x[3]) + 0.5)
			t._verifier(Geometry2D.is_point_in_polygon(Vector2(fin.x, fin.z), contour) and (tour or fin.y < plancher + 1.2) and (fin.y > plancher - 0.1 or escalier or tour),
				"%s : à l'étage, en courant vers %d, le roi passe à travers (%s)" % [id, d, fin])
		joueur.global_position = _piece(id).position + Vector3(monte.x, plancher + 0.1, monte.z)
		chemin.reverse()
		var descend := await _suivre(id, chemin)
		t._verifier(descend.y > -0.1 and descend.y < 0.2, "%s : on ne redescend pas (roi en %s)" % [id, descend])
		joueur.global_position = _piece(id).position + Vector3(monte.x, 0.1, monte.z)
		inter._eclairer_personnages(1.0)
		t._verifier(absf(float(_piece(id).get_meta("force_perso")) - en_haut) > 0.005, "%s : la même lumière en haut et en bas (%.3f)" % [id, en_haut])
		inter.sortir_direct(true)
		await _images(4)


## Les chœurs sont sur une marche, et le roi y monte à pied au lieu de buter dessus : par un côté au moins.
func _estrades() -> void:
	var noms: Array = portes.map(func(p: Dictionary) -> String: return String(p["id"]))
	if portes.size() == Visites.PORTES.size():
		noms += AUTRES_CHOEURS
	var montees := 0
	for id: String in noms:
		var fiche: Dictionary = Interieurs.fiches()[id]
		var tous: Array = fiche.get("solides", [])
		var basses: Array = tous.filter(func(s: Array) -> bool: return Interieurs.se_monte(s, tous))
		if basses.is_empty():
			continue
		inter.entrer_direct(id)
		await _images(6)
		for s: Array in basses:
			var haut := float(s[1]) + float(s[4]) * 0.5
			var sous := maxf(haut - float(s[4]), 0.0) + 0.05          # la marche du dessous ne gêne pas
			var essais := 0
			var monte := false
			for cote in 8:
				var le_long := cote % 2 == 0
				var vers := Vector3(1 if le_long else 0, 0, 0 if le_long else 1) * (1.0 if cote % 4 < 2 else -1.0)
				var travers := Vector3(vers.z, 0, vers.x) * (0.0 if cote < 4 else float(s[5 if le_long else 3]) * 0.3)
				var depart := Vector3(s[0], sous + 0.05, s[2]) + (vers * (float(s[3 if le_long else 5]) * 0.5 + 1.3) + travers).rotated(Vector3.UP, float(s[6]))
				var dir := vers.rotated(Vector3.UP, float(s[6]))
				if not Geometry2D.is_point_in_polygon(Vector2(depart.x, depart.z), _contour(id)) or _encombre(fiche, depart, 0.45, sous) or _encombre(fiche, depart - dir * 0.8, 0.40, sous):
					continue
				essais += 1
				var fin := await _marcher(id, depart, atan2(dir.x, dir.z), 75, false)
				# Une deuxième marche peut suivre de près la première.
				monte = fin.y > haut - 0.06 and fin.y < haut + 0.4 and joueur.is_on_floor()
				if monte:
					break
			montees += int(monte)
			t._verifier(monte or essais == 0, "%s : le roi bute sur la marche du chœur (haute de %.2f m, %d essais)" % [id, haut, essais])
			if essais == 0:
				print("monuments : %s, une estrade sans abord libre" % id)
		inter.sortir_direct(true)
		await _images(4)
	t._verifier(portes.size() < Visites.PORTES.size() or montees >= 12, "trop peu d'estrades montées à pied (%d)" % montees)


## Ce que dit le roi : une première fois, puis trois réflexions, puis plus rien ; et la chronique compte.
func _visites() -> void:
	var textes: Dictionary = v.textes
	t._verifier(v.vus() == 0 and Chronique.valeur("monuments") == 0.0, "une partie neuve a déjà vu des monuments")
	# Entré et ressorti aussitôt : ce n'était pas une visite.
	inter.entrer_direct("pince")
	await _images(20)
	inter.sortir_direct(true)
	await _images(140)
	t._verifier(v.vus() == 0 and h.bandeau.text == "", "une porte ouverte et refermée compte pour une visite")
	# La première visite : la phrase du roi, le compte, le drapeau.
	inter.entrer_direct("collegiale")
	await _images(30)
	t._verifier(h.bandeau.text == "", "le roi parle avant d'avoir vu la salle")
	await _images(90)
	t._verifier(h.bandeau.text == String(textes["collegiale"]["premiere"]), "première visite : le roi ne dit pas sa phrase (« %s »)" % h.bandeau.text)
	t._verifier(v.vus() == 1 and Chronique.valeur("monuments") == 1.0 and h.drapeaux.has("monument_collegiale"), "première visite : elle n'est pas comptée")
	inter.sortir_direct(true)
	# Les suivantes : trois réflexions, jamais deux fois la même, puis le silence. La première phrase ne revient pas.
	var entendues := {}
	for k in 12:
		h.bandeau.text = ""
		inter.entrer_direct("collegiale")
		await _images(120)
		var dit: String = h.bandeau.text
		t._verifier(dit != String(textes["collegiale"]["premiere"]), "le roi redit sa première phrase")
		if dit != "":
			t._verifier(dit in (textes["collegiale"]["retour"] as Array) and not entendues.has(dit), "le roi se répète : %s" % dit)
			entendues[dit] = true
		inter.sortir_direct(true)
	t._verifier(entendues.size() >= 1 and entendues.size() <= 3 and Chronique.valeur("monuments") == 1.0, "retours : %d réflexions entendues en douze visites, compte %d" % [entendues.size(), int(Chronique.valeur("monuments"))])
	var restent := 0
	for k in 6:
		restent += int(v.mot("collegiale", false) != "")
	t._verifier(entendues.size() + restent == 3 and v.mot("collegiale", false) == "" and v.mot("collegiale", false, false) == "", "le roi a plus de trois réflexions, ou ne sait pas se taire")
	# Tous les autres ; à la dernière, il fait le compte.
	var ordre: Array = Visites.PORTES.map(func(p: Dictionary) -> String: return String(p["id"])).filter(func(id: String) -> bool: return id != "collegiale")
	for k in ordre.size():
		var id: String = ordre[k]
		h.bandeau.text = ""
		inter.entrer_direct(id)
		await _images(120)
		t._verifier(h.bandeau.text == String(textes[id]["premiere"]) and v.vus() == k + 2, "%s : première visite sans phrase, ou mal comptée (%d)" % [id, v.vus()])
		if k == ordre.size() - 1:
			await _images(int(Visites.SUITE * 60.0) + 30)
			t._verifier(h.bandeau.text == String(textes["tout_vu"]), "dernière visite : le roi ne fait pas le compte (« %s »)" % h.bandeau.text)
		inter.sortir_direct(true)
	t._verifier(v.vus() == NOMBRE and Chronique.valeur("monuments") == float(NOMBRE), "toutes les visites sont faites, et le compte n'y est pas (%d)" % v.vus())
	# La chronique : sa ligne, et le surnom.
	var ligne: Array = Chronique.pages({}).filter(func(l: Array) -> bool: return String(l[1]) == "Monuments visités")
	t._verifier(ligne.size() == 1 and String(ligne[0][2]) == "%d sur %d" % [NOMBRE, NOMBRE] and Apparence.objet(String(ligne[0][0])).region.position != Apparence.objet("inconnu").region.position,
		"la chronique ne compte pas les monuments")
	t._verifier(String(Chronique.surnom({"duree": 1000.0})[0]) == "le Touriste", "tous les monuments, et pas de surnom (%s)" % Chronique.surnom({"duree": 1000.0})[0])
	# Tout vu : il ne refait pas le compte à chaque porte.
	h.bandeau.text = ""
	inter.entrer_direct("pince")
	await _images(int((Visites.ATTENTE + Visites.SUITE) * 60.0) + 60)
	t._verifier(h.bandeau.text != String(textes["tout_vu"]) and h.bandeau.text != String(textes["pince"]["premiere"]), "le roi refait le compte, ou redit sa première phrase")
	inter.sortir_direct(true)


## La Trinité et le Ronceray sont voisins : là-haut leurs salles se recouvrent, et l'une ne doit pas barrer l'autre.
func _voisines() -> void:
	inter.entrer_direct("trinite")
	await _images(10)
	inter.sortir_direct(true)
	await _images(10)
	inter.entrer_direct("ronceray")
	await _images(10)
	var trinite := _piece("trinite")
	var ronceray := _piece("ronceray")
	t._verifier(not trinite.visible and trinite.process_mode == Node.PROCESS_MODE_DISABLED and ronceray.visible and ronceray.process_mode == Node.PROCESS_MODE_INHERIT,
		"la salle d'à côté reste éveillée")
	# Là où serait la porte de sortie de la Trinité : rien ne se passe.
	var porte := trinite.position + Vector3(0.75, 0.3, float(trinite.get_meta("milieu"))) - ronceray.position
	t._verifier(Geometry2D.is_point_in_polygon(Vector2(porte.x, porte.z), _contour("ronceray")), "les deux salles ne se recouvrent plus : cet essai ne sert plus à rien")
	joueur.global_position = ronceray.position + porte
	joueur.velocity = Vector3.ZERO
	for f in 60:
		await t.get_tree().physics_frame
	t._verifier(inter.dedans == "ronceray" and not inter.occupe, "la porte d'une salle cachée fait sortir le roi d'une autre")
	t._verifier(Vector2(_ici("ronceray").x - porte.x, _ici("ronceray").z - porte.z).length() < 0.6, "un meuble d'une salle cachée pousse le roi (%s)" % _ici("ronceray"))
	# De la croisée à la nef, tout droit, à côté de l'échelle : le mur de la Trinité serait en travers.
	var fin := await _marcher("ronceray", Vector3(4.0, 0.3, 17.0), PI * 0.5, 150)
	t._verifier(fin.x < -2.0 and inter.dedans == "ronceray", "un mur qu'on ne voit pas barre le Ronceray (%s)" % fin)
	# Et dans l'autre sens : après le Ronceray, la Trinité est libre jusqu'au chœur.
	inter.sortir_direct(true)
	inter.entrer_direct("trinite")
	await _images(10)
	t._verifier(not ronceray.visible and ronceray.process_mode == Node.PROCESS_MODE_DISABLED and trinite.process_mode == Node.PROCESS_MODE_INHERIT, "le Ronceray reste éveillé sous la Trinité")
	fin = await _marcher("trinite", Vector3(3.0, 0.3, float(trinite.get_meta("milieu"))), -PI * 0.5, 420)
	t._verifier(fin.x > 40.0 and inter.dedans == "trinite", "on ne remonte pas la nef de la Trinité (%s)" % fin)
	inter.sortir_direct(true)
	# Aucune salle cachée ne reste éveillée.
	for cle in inter.pieces:
		var piece := inter.pieces[cle] as Node3D
		t._verifier(not piece.visible and (piece.process_mode == Node.PROCESS_MODE_DISABLED or not piece.has_meta("fiche")), "dehors, la salle « %s » reste éveillée" % cle)


## La partie se souvient de ce que le roi a vu et de ce qu'il a déjà dit.
func _reprise() -> void:
	var textes: Dictionary = v.textes
	for id: String in ["tour_aubin", "ronceray"]:
		inter.entrer_direct(id)
		await _images(120)
		inter.sortir_direct(true)
	var dite := v.mot("ronceray", false)
	t._verifier(v.vus() == 2 and dite != "", "reprise : deux visites mal comptées (%d)" % v.vus())
	h.sauvegarder()
	var lu: Dictionary = h._lire_sauvegarde()
	t._verifier((lu.get("drapeaux", {}) as Dictionary).has("monument_tour_aubin") and (lu["drapeaux"] as Dictionary).has("monument_ronceray")
		and int((lu.get("chronique", {}) as Dictionary).get("monuments", 0)) == 2, "reprise : la sauvegarde oublie les monuments")
	# Un règne copié (le grimoire) ou porté par le pigeon garde ses visites.
	var copie: Dictionary = Parties.filtrer(JSON.parse_string(JSON.stringify(lu)))
	t._verifier((copie.get("drapeaux", {}) as Dictionary).has("monument_ronceray") and int((copie.get("chronique", {}) as Dictionary).get("monuments", 0)) == 2,
		"reprise : un règne copié ailleurs perd ses visites")
	# Tout s'oublie, puis tout revient : le roi ne redit ni sa première phrase, ni la réflexion déjà faite.
	_table_rase()
	_remettre()
	t._verifier(v.vus() == 0, "reprise : une partie neuve garde les visites de l'ancienne")
	h.drapeaux = (lu["drapeaux"] as Dictionary).duplicate()
	Chronique.compte = (lu["chronique"] as Dictionary).duplicate()
	Repliques.charger(lu.get("repliques", {}))
	t._verifier(v.vus() == 2 and Chronique.valeur("monuments") == 2.0, "reprise : les visites ne reviennent pas")
	var redites := 0
	for k in 6:
		redites += int(v.mot("ronceray", false) == dite)
	t._verifier(redites == 0, "reprise : le roi refait une réflexion déjà faite avant la sauvegarde")
	h.bandeau.text = ""
	inter.entrer_direct("tour_aubin")
	await _images(120)
	t._verifier(h.bandeau.text != String(textes["tour_aubin"]["premiere"]) and v.vus() == 2, "reprise : le roi redécouvre la tour")
	inter.sortir_direct(true)
	_table_rase()
	_remettre()


## Tous les monuments sont sur la carte du livre, chacun avec son dessin.
func _carte() -> void:
	var livre: CanvasLayer = t.principal.menu
	livre.ouvrir("carte")
	for f in 90:
		if livre.visible:
			break
		await t.get_tree().process_frame
	await _images(8)
	var page: Control = livre._pages["carte"]
	var reperes: Array = page.carte.noms.reperes.filter(func(x: Dictionary) -> bool: return x["sorte"] == "visite")
	var dessins := {}
	for p: Dictionary in Visites.PORTES:
		var trouve: Array = reperes.filter(func(x: Dictionary) -> bool: return String(x["nom"]) == String(p["nom"]))
		t._verifier(trouve.size() == 1 and trouve[0]["texture"] != null, "carte : « %s » n'y est pas" % p["nom"])
		if trouve.size() == 1:
			var ou: Vector3 = trouve[0]["place"]
			t._verifier(Vector2(ou.x - float(p["x"]), ou.z - float(p["z"])).length() < 6.0, "carte : « %s » n'est pas à sa porte" % p["nom"])
			dessins[(trouve[0]["texture"] as AtlasTexture).region.position] = true
	t._verifier(dessins.size() == NOMBRE, "carte : deux monuments ont le même dessin (%d dessins)" % dessins.size())
	livre.fermer()
	await _images(18)
	t._verifier(not livre.visible and not t.get_tree().paused, "carte : le livre ne se referme pas")
