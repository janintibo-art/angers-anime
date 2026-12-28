extends Node
## Test automatique : vérifie les collisions (le joueur ne traverse pas les
## murs) puis, si un écran existe, enregistre des captures dans user://captures.
## Lancer : godot --path . res://tests/test_auto.tscn

const Relief := preload("res://scripts/relief.gd")
const Parties := preload("res://scripts/parties.gd")

var principal: Node3D
var joueur: CharacterBody3D
var echecs := 0


func _ready() -> void:
	# Ces deux essais vident les archives : chez quelqu'un qui joue, ils ne commencent pas.
	if (OS.get_cmdline_user_args().has("--menus-seuls") or OS.get_cmdline_user_args().has("--pigeons-seuls")) and not Parties.lister().is_empty():
		print("Des règnes sont rangés dans %s, et cet essai les effacerait : donnez-lui un dossier vide (XDG_DATA_HOME)." % ProjectSettings.globalize_path(Parties.DOSSIER))
		get_tree().quit(2)
		return
	var Interieurs := load("res://scripts/interieurs.gd")
	Interieurs.desactive = true
	load("res://scripts/cinematique.gd").desactive = true
	# L'histoire n'est active que pour son propre test, avec une sauvegarde à part.
	var Histoire := load("res://scripts/histoire.gd")
	Histoire.desactive = not (OS.get_cmdline_user_args().has("--histoire-seule") or OS.get_cmdline_user_args().has("--survie-seule")
			or OS.get_cmdline_user_args().has("--delits-seuls") or OS.get_cmdline_user_args().has("--tactile-seul")
			or OS.get_cmdline_user_args().has("--transports-seuls") or OS.get_cmdline_user_args().has("--sud-seul")
			or OS.get_cmdline_user_args().has("--escalade-seule") or OS.get_cmdline_user_args().has("--image-seule")
			or OS.get_cmdline_user_args().has("--menus-seuls") or OS.get_cmdline_user_args().has("--gens-seuls")
			or OS.get_cmdline_user_args().has("--logis-seuls") or OS.get_cmdline_user_args().has("--squats-seuls")
			or OS.get_cmdline_user_args().has("--dessous-seul") or OS.get_cmdline_user_args().has("--fonds-seuls")
			or OS.get_cmdline_user_args().has("--pigeons-seuls") or OS.get_cmdline_user_args().has("--casque-seul")
			or OS.get_cmdline_user_args().has("--promenade-seule") or OS.get_cmdline_user_args().has("--sons-seuls")
			or OS.get_cmdline_user_args().has("--peche-seule") or OS.get_cmdline_user_args().has("--chevaux-seuls")
			or OS.get_cmdline_user_args().has("--monuments-seuls") or OS.get_cmdline_user_args().has("--ouest-seul")
			or OS.get_cmdline_user_args().has("--souvenirs-seuls") or OS.get_cmdline_user_args().has("--adam-seul")
			or OS.get_cmdline_user_args().has("--orgue-seul") or OS.get_cmdline_user_args().has("--tram-z-seul")
			or OS.get_cmdline_user_args().has("--pont-seul"))
	load("res://scripts/commandes_tactiles.gd").force = OS.get_cmdline_user_args().has("--tactile-seul")
	# Ni police ni bande pendant les autres tests : elles ont le leur (--delits-seuls). Les fraudeurs, si.
	load("res://scripts/guet.gd").desactive = not (OS.get_cmdline_user_args().has("--delits-seuls") or OS.get_cmdline_user_args().has("--transports-seuls")
			or OS.get_cmdline_user_args().has("--sud-seul"))
	load("res://scripts/bagarre.gd").sans_bande = true
	# --tactile : fait croire à un écran tactile, pour voir les boutons du téléphone.
	if OS.get_cmdline_user_args().has("--tactile"):
		Input.emulate_touch_from_mouse = true
	Histoire.fichier = "user://sauvegarde_test.json"
	effacer_la_partie()
	# Chaque essai a ses portes de pigeonnier : quatre tournent ensemble, et le jeu est peut-être ouvert à côté.
	var porte := 10000 + OS.get_process_id() % 7000 * 3
	load("res://scripts/colombier.gd").ports = [porte, porte + 1, porte + 2]
	if OS.get_cmdline_user_args().has("--casque-seul") or OS.get_cmdline_user_args().has("--casque"):
		# Le jeu se joue derrière l'écran du casque : c'est la monture qui le lance. Avec --casque, n'importe quel autre essai
		# se joue dedans.
		load("res://tests/faux_casque.gd").mettre()
		var monture: Node3D = load("res://scenes/casque.tscn").instantiate()
		add_child(monture)
		principal = monture.principal
	else:
		principal = load("res://scenes/principal.tscn").instantiate()
		add_child(principal)
	await get_tree().process_frame
	await get_tree().physics_frame
	joueur = principal.get_node("Joueur")
	var args := OS.get_cmdline_user_args()
	if args.has("--histoire-seule"):
		await _test_histoire()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--delits-seuls"):
		var hd: Node = await _attendre_histoire()
		_test_donnees(hd)
		await load("res://tests/test_delits.gd").new().lancer(self, hd)
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--transports-seuls"):
		var ht: Node = await _attendre_histoire()
		_test_donnees(ht)
		await load("res://tests/test_transports.gd").new().lancer(self, ht)
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--sud-seul"):
		await load("res://tests/test_sud.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--ouest-seul"):
		await load("res://tests/test_ouest.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--escalade-seule"):
		await load("res://tests/test_escalade.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--image-seule"):
		await load("res://tests/test_image.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--menus-seuls"):
		await load("res://tests/test_menus.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--gens-seuls"):
		await load("res://tests/test_gens.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--logis-seuls"):
		await load("res://tests/test_logis.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--squats-seuls"):
		await load("res://tests/test_squats.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--dessous-seul"):
		await load("res://tests/test_dessous.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--fonds-seuls"):
		await load("res://tests/test_fonds.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--pigeons-seuls"):
		await load("res://tests/test_pigeons.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--casque-seul"):
		await load("res://tests/test_casque.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--promenade-seule"):
		await load("res://tests/test_promenade.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--peche-seule"):
		await load("res://tests/test_peche.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--chevaux-seuls"):
		await load("res://tests/test_chevaux.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--monuments-seuls"):
		await load("res://tests/test_monuments.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--souvenirs-seuls"):
		await load("res://tests/test_souvenirs.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--adam-seul"):
		await load("res://tests/test_adam.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--tram-z-seul"):
		await load("res://tests/test_tram_z.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--pont-seul"):
		await load("res://tests/test_pont.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--orgue-seul"):
		await load("res://tests/test_orgue.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--sons-seuls"):
		await load("res://tests/test_sons.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--tactile-seul"):
		await load("res://tests/test_tactile.gd").new().lancer(self, await _attendre_histoire())
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	if args.has("--survie-seule"):
		var h: Node = await _attendre_histoire()
		# La logique se teste sans écran (quelques secondes) ; avec un écran, on ne prend que les vues.
		if DisplayServer.get_name() == "headless":
			await _test_survie(h)
		else:
			var volets := "boutique,rue,nuit"   # --volets=boutique : seulement ces vues
			for a in args:
				if a.begins_with("--volets="):
					volets = a.trim_prefix("--volets=")
			await _captures_survie(h, volets.split(","))
		effacer_la_partie()
		print("TESTS TERMINES, echecs = %d" % echecs)
		get_tree().quit(1 if echecs > 0 else 0)
		return
	# --murs-seuls et --interieurs-seuls : les deux moitiés du test, à lancer en parallèle.
	# --part=0/3 : un tiers des lieux seulement, pour partager les murs entre trois processus.
	# Avec « --fixed-fps 60 » (option de Godot), le test tourne plus vite que le temps réel.
	if args.has("--interieurs-seuls"):
		await _test_interieurs()
	elif args.has("--murs-seuls"):
		await _test_murs()
	elif not args.has("--captures-seules"):
		await _test_murs()
		await _test_interieurs()
	if DisplayServer.get_name() != "headless":
		await _captures()
	print("TESTS TERMINES, echecs = %d" % echecs)
	get_tree().quit(1 if echecs > 0 else 0)


## Pour chaque lieu : on fonce dans 8 directions pendant 4 s, puis on vérifie
## avec un rayon vertical qu'on n'est pas à l'intérieur d'un bâtiment.
func _test_murs() -> void:
	var reperes: Array = joueur.reperes
	var part := PackedStringArray(["0", "1"])
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--part="):
			part = a.trim_prefix("--part=").split("/")
	if part[0] == "0":
		await _test_ponts()
		await _test_portes()
	for i in range(int(part[0]), reperes.size(), int(part[1])):
		for k in 8:
			await joueur.aller_au_lieu(i)
			await get_tree().physics_frame
			if k == 0 and _dans_un_batiment(joueur.global_position):
				echecs += 1
				print("ECHEC lieu %s : le roi arrive dans un bâtiment (%s)" % [reperes[i][0], joueur.global_position])
			await _foncer(reperes[i][0], k)
		print("lieu teste : %s" % reperes[i][0])


## Le joueur court droit devant lui.
func _courir(secondes: float) -> void:
	Input.action_press(&"avant")
	Input.action_press(&"courir")
	for f in int(secondes * 60.0):
		await get_tree().physics_frame
	Input.action_release(&"avant")
	Input.action_release(&"courir")


## Court dans la direction `k` (sur huit) depuis l'endroit où il est, et vérifie où cela mène :
## ni dans un mur, ni dans l'eau, ni hors de la carte.
func _foncer(nom: String, k: int) -> void:
	joueur.lacet = TAU * k / 8.0
	await _courir(2.5)
	var espace := joueur.get_world_3d().direct_space_state
	var p := joueur.global_position
	var rayon := PhysicsRayQueryParameters3D.create(p + Vector3(0, 120, 0), p + Vector3(0, 1.0, 0), 1)
	var touche := espace.intersect_ray(rayon)
	var dedans := false
	if not touche.is_empty():
		# Un toit au-dessus : on vérifie qu'on n'est pas sous un porche ouvert.
		var q := PhysicsShapeQueryParameters3D.new()
		var s := SphereShape3D.new()
		s.radius = 0.2
		q.shape = s
		q.transform = Transform3D(Basis(), p + Vector3(0, 1.0, 0))
		q.collision_mask = 1
		dedans = not espace.intersect_shape(q, 1).is_empty()
	dedans = dedans or _dans_un_batiment(p)
	var limites: Array = principal.ville.get_meta("limites")
	var hors: bool = p.x < limites[0] - 1 or p.x > limites[2] + 1 or p.z < limites[1] - 1 or p.z > limites[3] + 1
	hors = hors and not principal.dans_le_sud(p)
	var dans_eau: bool = _sur_eau(p)
	if dedans or hors or p.y < Relief.hauteur(p.x, p.z) - 0.5 or dans_eau:
		echecs += 1
		print("ECHEC lieu %s dir %d : %s dedans=%s hors=%s eau=%s" % [nom, k, p, dedans, hors, dans_eau])


const CASE_BATIS := 40.0
var _batis := {}        # case de 40 m : [anneaux, altitude du toit] des bâtiments qui la touchent
var _eaux := {}         # de même pour l'eau : [anneaux, altitude de la surface]
var _batis_lus := {}    # le centre et les quartiers du sud déjà rangés

## Lit le plan au lieu d'interroger la physique : enfermé dans un bâtiment creux, le roi ne touche aucun mur.
## Debout sur le toit, il n'est pas dedans.
func _dans_un_batiment(p: Vector3) -> bool:
	_lire_les_batis(p)
	var ici := Vector2(p.x, p.z)
	for bati in _batis.get(Vector2i((ici / CASE_BATIS).floor()), []):
		if p.y < float(bati[1]) - 0.3 and _dans(ici, bati[0]):
			return true
	return false


## Dans l'eau, et pas sur un pont.
func _sur_eau(p: Vector3) -> bool:
	_lire_les_batis(p)
	var ici := Vector2(p.x, p.z)
	for eau in _eaux.get(Vector2i((ici / CASE_BATIS).floor()), []):
		if p.y < float(eau[1]) + 0.6 and _dans(ici, eau[0]):
			return true
	return false


func _dans(ici: Vector2, anneaux: Array) -> bool:
	if not Geometry2D.is_point_in_polygon(ici, anneaux[0]):
		return false
	for k in range(1, anneaux.size()):
		if Geometry2D.is_point_in_polygon(ici, anneaux[k]):   # une cour, une île
			return false
	return true


func _lire_les_batis(p: Vector3) -> void:
	if not _batis_lus.has("centre"):
		_batis_lus["centre"] = true
		_ranger_les_batis(JSON.parse_string(FileAccess.get_file_as_string("res://donnees/angers_centre.json")).get("prismes", []))
	if principal.dans_le_sud(p):
		for case in principal.secteurs.carres:
			if not _batis_lus.has(case) and principal.secteurs.carres[case].entier:
				_batis_lus[case] = true
				_ranger_les_batis(principal.secteurs._lire("carres", case).get("prismes", []))


func _ranger_les_batis(prismes: Array) -> void:
	for pr in prismes:
		# Les murets, les ponts et les étages au-dessus d'un passage n'enferment personne.
		if pr[0] != "e" and (pr[0] != "b" or pr[2] > 1.0 or pr[3] < 2.5):
			continue
		var base: Variant = pr[9] if pr.size() > 9 else 0.0
		var haut := float(pr[3]) + (float((base as Array).max()) if base is Array else float(base))
		var rangement := _eaux if pr[0] == "e" else _batis
		var anneaux: Array[PackedVector2Array] = []
		for plat in pr[4]:
			var pts := PackedVector2Array()
			for i in range(0, plat.size(), 2):
				pts.append(Vector2(plat[i], plat[i + 1]))
			anneaux.append(pts)
		var boite := Rect2(anneaux[0][0], Vector2.ZERO)
		for pt in anneaux[0]:
			boite = boite.expand(pt)
		var a := Vector2i((boite.position / CASE_BATIS).floor())
		var b := Vector2i((boite.end / CASE_BATIS).floor())
		for cx in range(a.x, b.x + 1):
			for cz in range(a.y, b.y + 1):
				if not rangement.has(Vector2i(cx, cz)):
					rangement[Vector2i(cx, cz)] = []
				rangement[Vector2i(cx, cz)].append([anneaux, haut])


## Les ponts se traversent à pied : jusqu'à la v33, leur tablier faisait une marche où l'on butait. Et l'on entre
## au château par la porte de la Ville, restée murée jusqu'à la v36.
func _test_ponts() -> void:
	for pont in [["pont de Verdun", Vector3(-125, 0.1, -252), Vector3(-160, 0, -286), 30.0], ["pont de Verdun, au retour", Vector3(-236, 0.1, -360), Vector3(-200, 0, -325), 30.0],
			["pont de la Basse-Chaîne", Vector3(-630, 0.1, -40), Vector3(-560, 0, 5), 30.0],
			["porte de la Ville", Vector3(-226.1, 0.1, -1.3), Vector3(-240.8, 0, 12.2), 18.0]]:
		joueur.global_position = Relief.au_sol(pont[1], 0.1)
		joueur.velocity = Vector3.ZERO
		var dir: Vector3 = ((pont[2] - pont[1]) * Vector3(1, 0, 1)).normalized()
		joueur.lacet = atan2(-dir.x, -dir.z)
		await get_tree().physics_frame
		Input.action_press(&"avant")
		Input.action_press(&"courir")
		for f in 300:
			await get_tree().physics_frame
		Input.action_release(&"avant")
		Input.action_release(&"courir")
		var fait: float = (joueur.global_position - pont[1]).dot(dir)
		if fait < pont[3]:
			echecs += 1
			print("ECHEC %s : le roi s'arrête au bout de %.1f m (%s)" % [pont[0], fait, joueur.global_position])
	print("ponts testes")


## Devant chaque porte où l'on entre, on marche tout droit : rien ne doit arrêter le roi avant le seuil.
func _test_portes() -> void:
	var inter: Node3D = principal.get_node("Interieurs")
	for id in inter.portes:
		var d: Dictionary = inter.portes[id]
		var n := Vector3(d["nx"], 0, d["nz"]).normalized()
		var seuil := Vector3(d["x"], 0, d["z"])
		joueur.global_position = Relief.au_sol(seuil + n * 4.5, 0.1)
		joueur.velocity = Vector3.ZERO
		joueur.lacet = atan2(n.x, n.z)
		await get_tree().physics_frame
		Input.action_press(&"avant")
		var arrive := false
		var reste := Vector3.ZERO
		for f in 200:
			await get_tree().physics_frame
			reste = (joueur.global_position - seuil) * Vector3(1, 0, 1)
			if reste.dot(n) < 1.4 and reste.cross(n).length() < 0.9:
				arrive = true
				break
		Input.action_release(&"avant")
		if not arrive:
			echecs += 1
			print("ECHEC porte %s : le roi s'arrête à %.1f m du seuil (%s)" % [id, reste.length(), joueur.global_position])
	print("portes testees")


## Entre dans chaque intérieur, y court dans 8 directions et vérifie que le joueur
## reste dans la pièce (ni chute, ni traversée de mur), puis ressort dans la ville.
func _test_interieurs() -> void:
	var inter: Node3D = principal.get_node("Interieurs")
	for id in inter.portes:
		if inter.portes[id].has("haut"):
			continue
		inter.entrer_direct(id)
		var depart: Vector3 = joueur.global_position
		# L'emprise de la salle : elle peut s'étendre des deux côtés de sa porte (la nef du Ronceray est derrière le roi).
		var bas := Vector2(INF, INF)
		var haut := Vector2(-INF, -INF)
		for c in ((inter.pieces[id] as Node3D).get_meta("fiche") as Dictionary)["contour"]:
			bas = bas.min(Vector2(c[0], c[1]))
			haut = haut.max(Vector2(c[0], c[1]))
		for d in 8:
			joueur.global_position = depart
			joueur.velocity = Vector3.ZERO
			joueur.lacet = TAU * d / 8.0
			Input.action_press(&"avant")
			Input.action_press(&"courir")
			for f in 150:
				await get_tree().physics_frame
			Input.action_release(&"avant")
			Input.action_release(&"courir")
			var p: Vector3 = joueur.global_position
			var local: Vector3 = p - (inter.pieces[id] as Node3D).position
			if local.y < -0.5 or local.y > 3.0 or local.x < bas.x - 0.5 or local.x > haut.x + 0.5 or local.z < bas.y - 0.5 or local.z > haut.y + 0.5:
				echecs += 1
				print("ECHEC interieur ", id, " direction ", d, " ", local)
		print("interieur teste : ", id)
		inter.sortir_direct(true)
		if not principal.ville.visible:
			echecs += 1
			print("ECHEC : la ville n'est pas revenue apres ", id)


func _captures() -> void:
	DirAccess.make_dir_recursive_absolute("user://captures")
	# Vues au niveau de la rue seulement (pour juger les matières) : -- --captures-seules --rue-seule
	if OS.get_cmdline_user_args().has("--rue-seule"):
		var vues: Array = range(1) if OS.get_cmdline_user_args().has("--une") else range(6)
		for a in OS.get_cmdline_user_args():
			if a.begins_with("--vues="):
				vues = Array(a.trim_prefix("--vues=").split(",")).map(func(x): return int(x))
		for i in vues:
			joueur.aller_au_lieu(i)
			joueur.tangage = -0.06
			for f in 30:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("user://captures/rue_%d.png" % i)
		return
	# Portraits du personnage modelé dans Blender : de face au repos, de trois quarts en course.
	if joueur.corps_visuel.has_meta("anim") and not OS.get_cmdline_user_args().has("--decor-seul") and not OS.get_cmdline_user_args().has("--mobilier-seul"):
		joueur.aller_au_lieu(5)
		var anim_j: AnimationPlayer = joueur.corps_visuel.get_meta("anim")
		var longueur_bras: float = joueur.bras.spring_length
		joueur.bras.spring_length = 2.3
		joueur.set_physics_process(false)
		for vue_p in [["portrait", PI, "repos", 0.0], ["face", PI, "repos", 0.0], ["course", PI * 0.72, "course", 0.22], ["marche", PI * 1.3, "marche", 0.3], ["dos", 0.0, "marche", 0.75]]:
			joueur.lacet = 0.6
			joueur.tangage = 0.08 if vue_p[0] == "portrait" else -0.08
			joueur.bras.spring_length = 0.75 if vue_p[0] == "portrait" else 2.3
			joueur.corps_visuel.rotation.y = joueur.lacet + vue_p[1]
			anim_j.play(vue_p[2])
			anim_j.seek(vue_p[3], true)
			anim_j.pause()
			for f in 12:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("user://captures/perso_%s.png" % vue_p[0])
			if OS.get_cmdline_user_args().has("--portrait"):
				return
		joueur.bras.spring_length = longueur_bras
		joueur.set_physics_process(true)
		# Les passants : on se place à côté de ceux qui ont un modèle Blender.
		var vie_n := principal.get_node_or_null("Vie")
		var faits := 0
		if vie_n:
			for mob in vie_n.mobiles:
				if mob.modele == null or faits >= 4:
					continue
				var pm: Vector3 = mob.noeud.global_position
				var devant: Vector3 = -mob.noeud.global_basis.z.normalized()
				joueur.global_position = pm + devant * 3.2 + Vector3(0, 0.3, 0)
				joueur.velocity = Vector3.ZERO
				joueur.lacet = atan2(devant.x, devant.z) + 0.5
				joueur.tangage = -0.05
				joueur.corps_visuel.visible = false
				joueur.bras.spring_length = 0.6
				for f in 5:
					await get_tree().process_frame
				await RenderingServer.frame_post_draw
				get_viewport().get_texture().get_image().save_png("user://captures/passant_%d.png" % faits)
				faits += 1
			joueur.corps_visuel.visible = true
			joueur.bras.spring_length = longueur_bras
	if OS.get_cmdline_user_args().has("--perso-seul"):
		return
	# Décor modelé dans Blender : arbres, voitures garées, voiture en marche, tram.
	var cibles := []
	for sp in 3:
		var meilleur := Vector3.ZERO
		for mmi_a: MultiMeshInstance3D in principal.ville.find_children("Arbres_%d_*" % sp, "MultiMeshInstance3D", true, false):
			for k in mmi_a.multimesh.instance_count:
				var o := mmi_a.multimesh.get_instance_transform(k).origin
				if meilleur == Vector3.ZERO or o.distance_to(Vector3(315, 0, -75)) < meilleur.distance_to(Vector3(315, 0, -75)):
					meilleur = o
		if meilleur != Vector3.ZERO:
			cibles.append(["arbre_%d" % sp, meilleur + Vector3(0, 1.8, 0), 14.0])
	for n_v in principal.ville.find_children("Mobilier_voiture_*", "MultiMeshInstance3D", true, false):
		if cibles.size() < 6:
			cibles.append(["garee_%d" % cibles.size(), (n_v as MultiMeshInstance3D).multimesh.get_instance_transform(0).origin + Vector3(0, 0.6, 0), 6.5])
	if OS.get_cmdline_user_args().has("--mobilier-seul"):
		cibles.clear()
		for type_m in ["lampadaire", "banc", "poubelle", "arceau", "borne_incendie", "potelet", "feu", "abribus", "poteau_tram", "statue", "fontaine", "boite_lettres", "terrasse"]:
			var trouves: Array = principal.ville.find_children("Mobilier_%s_*" % type_m, "MultiMeshInstance3D", true, false)
			var pres := Vector3.ZERO
			for n_m in trouves:
				var o_m := (n_m as MultiMeshInstance3D).multimesh.get_instance_transform(0).origin
				if pres == Vector3.ZERO or o_m.distance_to(Vector3(315, 0, -75)) < pres.distance_to(Vector3(315, 0, -75)):
					pres = o_m
			if pres != Vector3.ZERO:
				var grand: bool = type_m in ["lampadaire", "abribus", "poteau_tram", "statue", "feu", "terrasse"]
				cibles.append([type_m, pres + Vector3(0, 1.8 if grand else 0.7, 0), 6.5 if grand else 3.2])
	var vie_d := principal.get_node_or_null("Vie")
	if vie_d:
		var tram_vu := false
		var auto_vue := false
		for mob in vie_d.mobiles:
			if OS.get_cmdline_user_args().has("--mobilier-seul"):
				break
			if not mob.wagons.is_empty() and not tram_vu:
				tram_vu = true
				cibles.append(["tram", (mob.wagons[0][0] as Node3D).global_position + Vector3(0, 1.6, 0), 13.0])
			elif mob.wagons.is_empty() and mob.modele == null and mob.jambes.is_empty() and mob.noeud and not auto_vue:
				auto_vue = true
				cibles.append(["voiture", mob.noeud.global_position + Vector3(0, 0.6, 0), 6.5])
		vie_d.process_mode = Node.PROCESS_MODE_DISABLED
	joueur.set_physics_process(false)
	joueur.corps_visuel.visible = false
	var bras_avant: float = joueur.bras.spring_length
	joueur.bras.spring_length = 0.3
	for cb in cibles:
		var meilleure_dir := Vector3(1, 0, 0)
		var espace := joueur.get_world_3d().direct_space_state
		var libre_max := 0.0
		for k in 12:
			var dir_k := Vector3(cos(k * TAU / 12.0), 0.12, sin(k * TAU / 12.0)).normalized()
			var rq := PhysicsRayQueryParameters3D.create(cb[1], cb[1] + dir_k * cb[2], 1)
			var touche := espace.intersect_ray(rq)
			var libre: float = cb[2] if touche.is_empty() else (touche.position as Vector3).distance_to(cb[1])
			if libre > libre_max + 0.01:
				libre_max = libre
				meilleure_dir = dir_k
		var pos_cam: Vector3 = cb[1] + meilleure_dir * maxf(libre_max - 0.6, 2.0)
		joueur.global_position = pos_cam - Vector3(0, 1.55, 0)
		joueur.lacet = atan2(meilleure_dir.x, meilleure_dir.z)
		joueur.tangage = -asin(meilleure_dir.y)
		for f in 5:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("user://captures/decor_%s.png" % cb[0])
	joueur.bras.spring_length = bras_avant
	joueur.corps_visuel.visible = true
	joueur.set_physics_process(true)
	if vie_d:
		vie_d.process_mode = Node.PROCESS_MODE_INHERIT
	if OS.get_cmdline_user_args().has("--decor-seul") or OS.get_cmdline_user_args().has("--mobilier-seul"):
		return
	var inter_c: Node3D = principal.get_node("Interieurs")
	for id in inter_c.portes:
		if inter_c.portes[id].has("haut"):
			inter_c.passage_direct(inter_c.portes[id], true)
			joueur.lacet = PI * 0.75
			joueur.tangage = -0.25
			for f in 6:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("user://captures/interieur_%s.png" % id)
			print("sur la muraille : ", joueur.global_position)
			inter_c.passage_direct(inter_c.portes[id], false)
			continue
		inter_c.entrer_direct(id)
		joueur.lacet = -PI * 0.5
		joueur.tangage = -0.05
		for f in 4:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("user://captures/interieur_%s.png" % id)
		if id == "cathedrale":
			var vues_c := [["orgue", Vector3(30, 0.3, 20), PI * 0.5, 0.3], ["choeur", Vector3(60, 0.3, 20), -PI * 0.5, 0.12], ["transept", Vector3(55, 0.3, 26), 0.0, 0.3]]
			for vc in vues_c:
				joueur.global_position = (inter_c.pieces[id] as Node3D).position + vc[1]
				joueur.lacet = vc[2]
				joueur.tangage = vc[3]
				for f in 4:
					await get_tree().process_frame
				await RenderingServer.frame_post_draw
				get_viewport().get_texture().get_image().save_png("user://captures/interieur_cathedrale_%s.png" % vc[0])
		inter_c.sortir_direct(true)
	for cle_p in ["cathedrale", "commerce_0", "commerce_1", "commerce_2", "commerce_3", "commerce_4", "commerce_5"]:
		if not inter_c.portes.has(cle_p):
			continue
		var dc: Dictionary = inter_c.portes[cle_p]
		var nc := Vector3(dc["nx"], 0, dc["nz"]).normalized()
		joueur.velocity = Vector3.ZERO
		joueur.global_position = Vector3(dc["x"], 0.3, dc["z"]) + nc * (13.0 if cle_p == "cathedrale" else 6.0)
		joueur.lacet = atan2(nc.x, nc.z)
		joueur.tangage = 0.12
		for f in 6:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("user://captures/porte_%s.png" % cle_p)
	for f in 2:
		await get_tree().process_frame
	var vues := [
		["ralliement", 5, Vector3(0, 0, 0), 0.0],
		["chateau", 0, Vector3(0, 0, 0), 0.0],
		["cathedrale", 2, Vector3(0, 0, 0), 0.0],
	]
	var reperes: Array = joueur.reperes
	for i in (0 if OS.get_cmdline_user_args().has("--sans-sol") else reperes.size()):
		joueur.aller_au_lieu(i)
		joueur.lacet = atan2(joueur.global_position.x - reperes[i][1], joueur.global_position.z - reperes[i][2])
		joueur.tangage = -0.12
		for f in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("user://captures/sol_%02d.png" % i)
		print("capture sol ", i, " ", Time.get_ticks_msec())
	joueur.basculer_camera_libre()
	var cam: Camera3D = joueur.cam_libre
	var plans := [
		[Vector3(-160, 140, 120), Vector3(-260, 0, -40)],
		[Vector3(250, 180, 300), Vector3(0, 0, 0)],
		[Vector3(-600, 450, 500), Vector3(-100, 0, 0)],
	]
	for r in reperes:
		if String(r[0]).begins_with("Cathédrale") or String(r[0]).begins_with("Place du Ralliement") or String(r[0]).begins_with("Château"):
			var c := Vector3(r[1], 0, r[2])
			var haut := 45.0 if String(r[0]).begins_with("Cathédrale") else 30.0
			plans.append([c + Vector3(-70, haut, 55), c + Vector3(0, haut * 0.35, 0)])
	var lieux := {}
	for r in reperes:
		lieux[String(r[0]).get_slice(" ", 0)] = Vector3(r[1], 0, r[2])
	if lieux.has("Place") and lieux.has("Cathédrale"):
		var ra: Vector3 = lieux["Place"]
		var ca: Vector3 = lieux["Cathédrale"]
		plans.append([ra + Vector3(0, 9, 0), ca + Vector3(0, 6, 0)])
	# Points de vue au niveau de la rue, aux mêmes endroits que le relevé Street View.
	for v in [[500.0, 161.0, 200.0], [451.0, 0.0, 250.0], [-188.0, -399.0, 310.0], [-286.0, -466.0, 300.0], [500.0, 161.0, 20.0]]:
		var cap := deg_to_rad(v[2])
		var ici := Vector3(v[0], 2.4, v[1])
		plans.append([ici, ici + Vector3(sin(cap), 0.22, -cos(cap)) * 30.0])
	for j in plans.size():
		cam.global_position = plans[j][0]
		cam.look_at(plans[j][1])
		joueur.camera_libre = false
		for f in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("user://captures/air_%02d.png" % j)
	print("Captures : ", ProjectSettings.globalize_path("user://captures"))


# --- Histoire : quête Q01 du début à la fin, sauvegarde et reprise ---------------

func _verifier(vrai: bool, message: String) -> void:
	if not vrai:
		echecs += 1
		print("ECHEC histoire : ", message)


func _image(nom: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
	DirAccess.make_dir_recursive_absolute("user://captures")
	for f in 6:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("user://captures/histoire_%s.png" % nom)


func _attendre_histoire() -> Node:
	var h := principal.get_node_or_null("Histoire")
	for f in 240:
		if h and h.pret:
			break
		await get_tree().physics_frame
	return h


func effacer_la_partie() -> void:
	Parties.effacer_fichier(load("res://scripts/histoire.gd").fichier)


## Ouvre le livre du roi à cette page, à cette rubrique, rend tout ce qu'on y lit, et le referme.
func lire_le_livre(page: String, rubrique := "", image := "") -> String:
	var livre: CanvasLayer = principal.menu
	livre.ouvrir(page)
	# Avec un écran, il attend d'abord l'image du jeu qu'il garde derrière lui.
	for f in 90:
		if livre.visible:
			break
		await get_tree().process_frame
	_verifier(livre.visible and livre.page == page and get_tree().paused, "le livre du roi ne s'ouvre pas à la page « %s »" % page)
	if not livre.visible:
		return ""
	if rubrique != "":
		livre._pages[page].montrer(rubrique)
	for f in 3:
		await get_tree().process_frame
	if image != "":
		await get_tree().create_timer(0.5).timeout
		await _image(image)
	var lu := PackedStringArray()
	for l in livre._pages[page].find_children("*", "Label", true, false) + livre._pages[page].find_children("*", "Button", true, false):
		if (l as Control).is_visible_in_tree() and String(l.text) != "":
			lu.append(l.text)
	livre.fermer()
	_verifier(not livre.visible and not get_tree().paused, "le livre du roi ne se referme pas")
	await get_tree().process_frame
	await get_tree().process_frame
	return "\n".join(lu)


## Va se placer près d'un point, tourné vers lui, et laisse le joueur retomber au sol.
## Dehors, le roi arrive toujours sur le sol : la hauteur demandée ne compte que si elle est plus grande (un quai).
func _aller(p: Vector3, recul := 0.0, images := 40) -> void:
	var d := Vector3(1, 0, 0.4).normalized() * recul
	joueur.global_position = p + d + Vector3(0, 0.3, 0)
	if Relief.dehors(p):
		joueur.global_position.y = maxf(p.y, Relief.hauteur(p.x + d.x, p.z + d.z)) + 0.3
	joueur.velocity = Vector3.ZERO
	joueur.lacet = atan2(d.x, d.z) if recul > 0.0 else joueur.lacet
	joueur.tangage = -0.12
	for f in images:
		await get_tree().physics_frame
	# L'histoire regarde autour du joueur à chaque image affichée : on lui en laisse deux.
	await get_tree().process_frame
	await get_tree().process_frame


## Déroule le dialogue ouvert. `reponse` : le numéro à prendre à chaque choix, ou une liste
## de numéros à prendre l'un après l'autre (le dernier sert ensuite pour tous les choix).
func _derouler(h: Node, reponse: Variant, image := "") -> void:
	var garde := 0
	var prise := false
	var liste: Array = reponse if reponse is Array else [reponse]
	var rang := 0
	while h.dialogue.ouvert and garde < 60:
		garde += 1
		if h.dialogue.a_des_choix():
			if image != "" and not prise:
				prise = true
				h.dialogue.avancer()
				await _image(image)
			h.dialogue.choisir(int(liste[mini(rang, liste.size() - 1)]))
			rang += 1
		else:
			h.dialogue.avancer(true)
		await get_tree().process_frame
	_verifier(not h.dialogue.ouvert, "un dialogue ne se termine pas")


## Attend qu'un dialogue lancé en différé soit ouvert.
func _attendre_dialogue(h: Node) -> void:
	for f in 30:
		if h.dialogue.ouvert:
			return
		await get_tree().process_frame
	_verifier(false, "le dialogue attendu ne s'ouvre pas")


func _test_histoire() -> void:
	# 1. Les textes : chaque suite et chaque réponse mène à une réplique qui existe.
	var textes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://donnees/histoire.json"))
	for id in textes["dialogues"]:
		var noeuds: Dictionary = textes["dialogues"][id]["noeuds"]
		_verifier(noeuds.has(textes["dialogues"][id]["debut"]), "début absent dans %s" % id)
		for cle in noeuds:
			var n: Dictionary = noeuds[cle]
			if n.has("suite"):
				_verifier(noeuds.has(n["suite"]), "%s.%s : suite inconnue" % [id, cle])
			for c in n.get("choix", []):
				_verifier(c["vers"] == "" or noeuds.has(c["vers"]), "%s.%s : réponse sans suite" % [id, cle])
	var h: Node = await _attendre_histoire()
	_verifier(h != null and h.pret, "l'histoire ne démarre pas")
	if h == null or not h.pret:
		return
	for cle in ["reveil", "pixel", "statue", "carrosses", "porte", "agent", "bap"]:
		_verifier(h.lieux.has(cle), "lieu absent : %s" % cle)
	_verifier(h.pnj.has("pixel") and h.pnj.has("agent"), "personnages absents")
	_verifier(h.quete_active() == "Q01" and h.objectif_courant("Q01").get("id", "") == "parler_pixel", "Q01 ne commence pas par Pixel")
	await _image("1_reveil")
	# 2. Tricher ne marche pas : aller à un repère avant d'avoir parlé à Pixel ne compte pas.
	await _aller(h.lieux["statue"])
	_verifier(h.objectif_courant("Q01").get("id", "") == "parler_pixel", "un repère a compté avant Pixel")
	_verifier(not h.parler("agent") or h.objectif_courant("Q01").get("id", "") == "parler_pixel", "l'agent a validé trop tôt")
	await _derouler(h, 0)
	_verifier(h.quetes.get("Q01", "") == "active", "Q01 finie trop tôt")
	# 3. Pixel.
	await _aller(h.lieux["pixel"], 2.0)
	_verifier(h.proche == "pixel", "Pixel n'est pas à portée de voix")
	_verifier(h.parler(), "impossible de parler à Pixel")
	_verifier(joueur.bloque, "le joueur n'est pas arrêté pendant le dialogue")
	await _derouler(h, 1, "2_pixel")
	_verifier(not joueur.bloque, "le joueur reste bloqué après le dialogue")
	_verifier(h.objectif_courant("Q01").get("id", "") == "reperes", "après Pixel, l'objectif n'est pas les repères")
	await _aller(h.lieux["reveil"], 0.0, 20)
	await _image("3_losanges")
	# 4. Les trois repères, à pied.
	for cle in ["statue", "carrosses", "porte"]:
		await _aller(h.lieux[cle], 0.0, 50)
		if cle == "carrosses":
			await _image("4_boulevard")
	_verifier(h.objectif_courant("Q01").get("id", "") == "parler_accueil", "les trois repères ne valident pas l'objectif")
	# 5. L'agent d'accueil.
	await _aller(h.lieux["agent"], 2.0)
	_verifier(h.parler(), "impossible de parler à l'agent")
	await _derouler(h, 2, "5_agent")
	_verifier(h.quetes.get("Q01", "") == "finie", "Q01 n'est pas finie")
	_verifier(h.quetes.get("Q02", "") == "active", "Q02 ne s'ouvre pas")
	_verifier(h.objets.has("journal") and h.objets.has("depliant"), "journal ou dépliant non reçus")
	_verifier(h.drapeaux.has("accueil_depliant"), "le choix fait devant l'agent n'est pas retenu")
	_verifier((await lire_le_livre("quetes", "", "6_quetes")).contains(String(h.donnees["quetes"]["Q02"]["titre"])), "le livre ne montre pas la nouvelle quête")
	# 6. Reparler ne redonne rien.
	var nombre: int = h.faits.size()
	_verifier(h.parler("agent"), "l'agent ne répond plus")
	await _derouler(h, 0)
	_verifier(h.faits.size() == nombre and h.quetes.get("Q01", "") == "finie", "reparler à l'agent change la quête")
	# 7. Sauvegarde et reprise : on recharge toute la scène.
	h.sauvegarder()
	var ou := joueur.global_position
	principal.queue_free()
	await get_tree().process_frame
	await get_tree().process_frame
	principal = load("res://scenes/principal.tscn").instantiate()
	add_child(principal)
	await get_tree().process_frame
	await get_tree().physics_frame
	joueur = principal.get_node("Joueur")
	h = await _attendre_histoire()
	_verifier(h != null and h.pret, "l'histoire ne redémarre pas après rechargement")
	if h == null or not h.pret:
		return
	_verifier(principal.get_node_or_null("Cinematique") == null, "la cinématique rejoue après rechargement")
	_verifier(h.quetes.get("Q01", "") == "finie" and h.quetes.get("Q02", "") == "active", "les quêtes ne sont pas reprises")
	_verifier(h.objets.has("journal"), "les objets ne sont pas repris")
	_verifier(joueur.global_position.distance_to(ou) < 3.0, "la position n'est pas reprise")
	# 8. Q02 : le guichet du BAP, loin des rails.
	for cle in ["bap", "tampon", "imprimante", "pile_1", "pile_2", "pile_3"]:
		_verifier(h.lieux.has(cle) and h.pnj.has(cle) or cle == "bap" and h.lieux.has(cle), "guichet : %s absent" % cle)
	var site := Vector2(h.lieux["tampon"].x, h.lieux["tampon"].z)
	_verifier(h._distance_lignes(site, "tram") > 8.0 and h._distance_lignes(site, "route") > 8.0, "le guichet est trop près des voies")
	_verifier(not h.parler("imprimante") or h.objectif_courant("Q02").get("id", "") == "aller_bap", "imprimante trop tôt")
	await _derouler(h, 0)
	await _aller(h.lieux["bap"], 0.0, 50)
	_verifier(h.faits.has("Q02.aller_bap"), "l'arrivée au BAP n'est pas notée")
	await _image("7_bap")
	var devant: Vector3 = h.lieux["tampon"] + (h.lieux["bap"] - h.lieux["tampon"]).normalized() * 2.4
	await _aller(Vector3(devant.x, 0, devant.z), 0.0, 40)
	_verifier(h.proche == "tampon", "Madame Tampon n'est pas à portée de voix depuis le comptoir")
	_verifier(h.parler(), "impossible de parler à Madame Tampon")
	await _derouler(h, 0, "")
	_verifier(h.objectif_courant("Q02").get("id", "") == "dossier", "après l'accueil, l'objectif n'est pas le dossier")
	# 8a. Chemin du tampon « Exception », essayé sur une copie de la partie.
	var copie := [h.quetes.duplicate(true), h.faits.duplicate(true), h.drapeaux.duplicate(true), h.objets.duplicate(true)]
	for k in [1, 2]:
		_verifier(h.parler("pile_%d" % k), "pile %d muette" % k)
		await _derouler(h, 0)
	_verifier(not h.drapeaux.has("tampon_trouve"), "le tampon sort de la mauvaise pile")
	_verifier(h.parler("pile_3"), "pile 3 muette")
	await _derouler(h, 0)
	_verifier(h.drapeaux.has("tampon_trouve") and h.objets.has("tampon_exception"), "le tampon Exception n'est pas trouvé")
	_verifier(h.parler("tampon"), "Tampon muette")
	await _derouler(h, 0)
	_verifier(h.objectif_courant("Q02").get("id", "") == "imprimante" and h.drapeaux.has("voie_tampon"), "le tampon Exception ne valide pas le dossier")
	h.quetes = copie[0]
	h.faits = copie[1]
	h.drapeaux = copie[2]
	h.objets = copie[3]
	# 8b. Chemin du dossier : remettre à plus tard, se tromper, puis classer.
	_verifier(h.parler("tampon"), "Tampon muette")
	await _derouler(h, 0)
	_verifier(h.epreuve.ouverte and joueur.bloque, "l'épreuve de classement ne s'ouvre pas")
	h.epreuve.fermer(false)
	_verifier(not joueur.bloque and not h.drapeaux.has("epreuve_classement_bap"), "remettre l'épreuve à plus tard la valide ou bloque le joueur")
	_verifier(h.parler("tampon"), "Tampon muette")
	await _derouler(h, 0)
	await _image("8_classement")
	h.epreuve.repondre(2)
	_verifier(h.epreuve.etape == 0 and h.epreuve.erreurs == 1, "une mauvaise réponse fait avancer le classement")
	for k in 4:
		h.epreuve.repondre(k)
	_verifier(not h.epreuve.ouverte and h.drapeaux.has("epreuve_classement_bap"), "le classement juste n'est pas validé")
	await _attendre_dialogue(h)
	await _derouler(h, [0, 2, 1], "9_tampon")
	_verifier(h.objectif_courant("Q02").get("id", "") == "imprimante" and h.drapeaux.has("voie_dossier"), "la contradiction résolue ne valide pas le dossier")
	# 8c. L'imprimante.
	await get_tree().process_frame
	_verifier(h.papiers != null and h.papiers.emitting, "les feuilles ne volent pas")
	_verifier(h.parler("imprimante"), "imprimante muette")
	await _derouler(h, 0)
	_verifier(h.epreuve.ouverte, "l'épreuve de l'imprimante ne s'ouvre pas")
	for f in 900:
		if not h.epreuve.en_demonstration and f > 5:
			break
		await get_tree().process_frame
	await _image("10_imprimante")
	h.epreuve.repondre(0)
	_verifier(h.epreuve.ouverte and h.epreuve.etape == 0, "une erreur sur l'imprimante n'est pas pardonnée")
	for k in [2, 0, 1]:
		h.epreuve.repondre(k)
	_verifier(not h.epreuve.ouverte and h.objectif_courant("Q02").get("id", "") == "recevoir_carte", "l'imprimante n'est pas calmée")
	await _attendre_dialogue(h)
	await _derouler(h, 0)
	_verifier(h.quetes.get("Q02", "") == "finie" and h.quetes.get("Q03", "") == "active", "Q02 ne se termine pas ou Q03 ne s'ouvre pas")
	_verifier(h.objets.has("sceau_identite") and h.objets.has("carte_identite"), "sceau ou carte non reçus")
	await get_tree().process_frame
	_verifier(not h.papiers.emitting, "les feuilles volent encore")
	_verifier((await lire_le_livre("quetes", "sceaux", "11_sceaux")).contains("Sceau d'identité"), "le livre ne montre pas le premier sceau")
	# 9. Le décor : un banc, puis un passant.
	var banc: Array = principal.objets_ville["banc"][0]
	for o in principal.objets_ville["banc"]:
		if Vector2(o[0] - 314.9, o[1] + 75.5).length() < Vector2(banc[0] - 314.9, banc[1] + 75.5).length():
			banc = o
	await _aller(Vector3(banc[0] + 1.0, 0, banc[1]), 0.0, 6)
	_verifier(not h.curiosite.is_empty() and h.curiosite[0] == "banc", "le banc n'est pas proposé")
	var avant_banc: Vector3 = joueur.global_position
	_verifier(h.agir() and h.vus.has("banc") and joueur.assis, "s'asseoir sur le banc ne marche pas")
	for f in 30:
		await get_tree().physics_frame
	_verifier(joueur.assis and Vector2(joueur.global_position.x - banc[0], joueur.global_position.z - banc[1]).length() < 0.4, "le roi ne reste pas assis sur le banc")
	joueur.lacet = float(joueur.corps_visuel.rotation.y) + PI - 0.7
	joueur.tangage = -0.2
	await _image("13_banc")
	h.sauvegarder()
	_verifier(h.agir() and not joueur.assis, "se lever du banc ne marche pas")
	for f in 20:
		await get_tree().physics_frame
	_verifier(joueur.is_on_floor() and joueur.global_position.distance_to(avant_banc) < 3.0, "le roi ne se relève pas devant le banc")
	var vie := principal.get_node("Vie")
	for m in vie.mobiles:
		if m.modele != null and not m.rame_blender:
			await _aller(m.noeud.global_position + Vector3(1.2, 0, 0), 0.0, 3)
			_verifier(not h.curiosite.is_empty() and h.curiosite[0] == "passant", "le passant n'est pas proposé")
			var salue: Object = h.curiosite[2] if h.curiosite.size() > 2 else null      # un autre passe parfois plus près
			_verifier(h.agir() and salue != null and salue.pause >= 4.0, "saluer le passant ne l'arrête pas")
			await _image("12_passant")
			break
	var fontaine: Array = principal.objets_ville["fontaine"][0]
	await _aller(Vector3(fontaine[0] + 1.2, 0, fontaine[1]), 0.0, 6)
	_verifier(h.agir() and h.vus.has("fontaine"), "boire à la fontaine ne marche pas")
	# 10. Le tram : monter à l'arrêt, rouler, demander l'arrêt, descendre sur le trottoir.
	var tram: Object = null
	for m in vie.mobiles:
		if not m.wagons.is_empty():
			tram = m
			break
	_verifier(tram != null and tram.arrets.size() > 0, "pas de tram ou pas d'arrêts")
	if tram != null:
		tram.pause = 60.0
		for f in 5:
			await get_tree().physics_frame
		var rame: Node3D = tram.wagons[1][0]
		var quai: Vector3 = rame.global_position + rame.global_basis.x * 2.6
		quai.y = rame.global_position.y - 0.15
		await _aller(quai, 0.0, 6)
		_verifier(h.vehicule_proche == tram, "le tram arrêté n'est pas proposé")
		joueur.lacet = atan2(joueur.global_position.x - rame.global_position.x, joueur.global_position.z - rame.global_position.z)
		await _image("14_tram_quai")
		_verifier(h.agir() and h.a_bord == tram and joueur.passager, "monter dans le tram ne marche pas")
		var depart: Vector3 = rame.global_position
		tram.pause = 0.0
		for f in 240:
			await get_tree().physics_frame
		_verifier(rame.global_position.distance_to(depart) > 5.0, "le tram ne repart pas")
		_verifier(Vector2(joueur.global_position.x - rame.global_position.x, joueur.global_position.z - rame.global_position.z).length() < 0.5, "le roi ne suit pas le tram")
		_verifier(h.quete_active() == "Q03" and h.vus.has("tram"), "le voyage en tram dérègle les quêtes")
		await _image("15_tram_voyage")
		_verifier(h.agir() and h.survie.transports.arret_demande and h.a_bord == tram, "demander l'arrêt ne marche pas")
		tram.pause = 8.0
		for f in 12:
			await get_tree().physics_frame
		_verifier(h.a_bord == null and not joueur.passager and joueur.corps_visuel.visible, "le roi ne descend pas à l'arrêt")
		var pied := Vector2(joueur.global_position.x, joueur.global_position.z)
		_verifier(h._distance_lignes(pied, "tram") >= 2.2, "le roi descend sur les rails")
		for f in 30:
			await get_tree().physics_frame
		_verifier(joueur.is_on_floor(), "le roi ne retombe pas au sol après le tram")
		await _image("16_tram_descente")
	# 11. Les commerçants : chacun attend dans sa boutique et répond.
	var interieurs: Node = principal.get_node("Interieurs")
	var commerces := {"boulangere": "commerce_0", "libraire": "commerce_1", "cafetier": "commerce_2", "fleuriste": "commerce_3", "epicier": "commerce_4", "vendeuse": "commerce_5"}
	for id in commerces:
		interieurs.entrer_direct(commerces[id])
		for f in 6:
			await get_tree().physics_frame
		await get_tree().process_frame
		await get_tree().process_frame
		_verifier(h.pnj.has(id), "%s n'est pas dans sa boutique" % id)
		if not h.pnj.has(id):
			interieurs.sortir_direct(true)
			continue
		var marchand: Node3D = h.pnj[id]
		var face_m: Vector3 = marchand.global_position - marchand.global_basis.z * 1.9
		joueur.global_position = face_m + Vector3(0, 0.2, 0)
		joueur.velocity = Vector3.ZERO
		joueur.lacet = atan2(face_m.x - marchand.global_position.x, face_m.z - marchand.global_position.z) + 0.5
		for f in 20:
			await get_tree().physics_frame
		await get_tree().process_frame
		await get_tree().process_frame
		_verifier(h.proche == id, "%s n'est pas à portée de voix (%s)" % [id, h.proche])
		_verifier(h.curiosite.is_empty() and h.vehicule_proche == null, "une curiosité de la rue est proposée dans une boutique")
		await _image("17_%s_avant" % id)
		_verifier(h.parler(id), "%s ne répond pas" % id)
		await _derouler(h, 0, "18_%s" % id)
		_verifier(h.drapeaux.has("vu_" + id), "%s ne laisse pas de trace" % id)
		_verifier(h.parler(id), "%s ne répond pas la deuxième fois" % id)
		await _derouler(h, 0)
		interieurs.sortir_direct(true)
		for f in 6:
			await get_tree().physics_frame
	_verifier(h.objets.has("croissant"), "la boulangère ne donne pas de croissant")
	# 12. Le croissant pour Pixel.
	await _aller(h.lieux["pixel"], 2.0)
	_verifier(h.proche == "pixel" and h.parler(), "Pixel ne répond pas au croissant")
	await _derouler(h, 0, "19_pixel_croissant")
	_verifier(not h.objets.has("croissant") and h.objets.has("plume_pixel") and h.drapeaux.has("croissant_donne"), "l'échange du croissant ne marche pas")
	_verifier(h.quete_active() == "Q03", "les à-côtés dérèglent les quêtes")
	await _test_q03(h)
	await _test_q04(h)
	_test_sons()
	await _test_survie(h)
	print("histoire testee")
	effacer_la_partie()


## Q03 : le studio de Clovis Click, les trois interviews, les trois publicités, le contrat.
func _test_q03(h: Node) -> void:
	for cle in ["clovis", "snob", "ado", "retraitee", "pub_1", "pub_2", "pub_3", "anneau", "camera_clovis", "ecran_clovis"]:
		_verifier(h.lieux.has(cle) and h.pnj.has(cle), "studio : %s absent" % cle)
	if not h.pnj.has("clovis"):
		return
	var site := Vector2(h.lieux["clovis"].x, h.lieux["clovis"].z)
	_verifier(h._distance_lignes(site, "tram") > 8.0 and h._distance_lignes(site, "route") > 8.0, "le studio est trop près des voies")
	_verifier(h.lieux["clovis"].distance_to(h.lieux["tampon"]) > 12.0, "le studio touche le guichet du BAP")
	_verifier(h.ecran_studio != null and h.ecran_studio.text.contains("FILTRE"), "l'écran ne montre pas la rumeur du filtre")
	var clovis: Vector3 = h.lieux["clovis"]
	var devant: Vector3 = h.lieux["camera_clovis"]
	await _aller(Vector3(clovis.x, 0, clovis.z).lerp(Vector3(devant.x, 0, devant.z), 0.45), 0.0, 40)
	joueur.lacet = atan2(joueur.global_position.x - clovis.x, joueur.global_position.z - clovis.z)
	await _image("20_studio")
	_verifier(h.proche == "clovis", "Clovis n'est pas à portée de voix devant l'estrade (%s)" % h.proche)
	_verifier(h.parler("clovis"), "Clovis ne répond pas")
	await _derouler(h, [1, 0], "21_clovis")
	_verifier(h.objets.has("micro") and h.objectif_courant("Q03").get("id", "") == "interviews", "la rencontre avec Clovis ne lance pas les interviews")
	_verifier(h.cibles().size() == 3, "les trois passants à interviewer ne sont pas indiqués")
	for f in 40:
		await get_tree().process_frame
	var vie := principal.get_node("Vie")
	var pres := 0
	for m in vie.mobiles:
		if m.modele != null and not m.rame_blender and m.noeud.global_position.distance_to(clovis) < 30.0:
			pres += 1
	_verifier(pres == 0 or h._compteurs.size() > 0, "pas de compteurs d'abonnés au-dessus des passants")
	print("compteurs d'abonnés allumés : %d" % h._compteurs.size())
	# Une réponse digne, une ironique, une de vendeur : 2 + 1 - 1.
	var reponses := {"snob": 0, "ado": 1, "retraitee": 2}
	for id in reponses:
		await _aller(h.lieux[id], 1.6, 30)
		_verifier(h.proche == id, "%s n'est pas à portée de voix (%s, %s)" % [id, h.proche, joueur.global_position.distance_to(h.lieux[id])])
		_verifier(h.parler(id), "%s ne répond pas" % id)
		await _derouler(h, reponses[id], "22_%s" % id)
		_verifier(h.faits.has("Q03.interviews." + id), "l'interview de %s ne compte pas" % id)
		_verifier(h.parler(id), "%s muet après l'interview" % id)
		await _derouler(h, 0)
	_verifier(h.reputation == 2, "réputation inattendue : %d" % h.reputation)
	_verifier(h.objectif_courant("Q03").get("id", "") == "contradictions", "après les interviews, l'objectif n'est pas les publicités")
	_verifier(h.ecran_studio.text.contains("SONDAGE"), "l'écran n'affiche pas le sondage")
	_verifier(h.parler("clovis"), "Clovis muet")
	await _derouler(h, 0)
	# Les publicités : une erreur, un « plus tard », puis les bonnes réponses.
	await _aller(h.lieux["pub_1"], 0.0, 30)
	_verifier(h.proche == "pub_1", "la publicité 1 n'est pas proposée (%s)" % h.proche)
	_verifier(h.parler(), "la publicité 1 ne se lit pas")
	await _derouler(h, [0, 1], "23_publicite")
	_verifier(h.faits.has("Q03.contradictions.pub_1"), "la contradiction 1 ne compte pas")
	_verifier(h.parler("pub_2"), "la publicité 2 ne se lit pas")
	await _derouler(h, 0)
	_verifier(h.parler("pub_3"), "la publicité 3 ne se lit pas")
	await _derouler(h, 3)
	_verifier(not h.faits.has("Q03.contradictions.pub_3"), "« plus tard » valide la publicité 3")
	_verifier(h.parler("pub_3"), "la publicité 3 ne se relit pas")
	await _derouler(h, [0, 2])
	_verifier(h.objectif_courant("Q03").get("id", "") == "contrat", "les trois contradictions ne mènent pas au contrat")
	for id in ["anneau", "camera_clovis", "ecran_clovis"]:
		_verifier(h.parler(id), "%s muet" % id)
		await _derouler(h, 0)
	_verifier(h.drapeaux.has("vu_anneau") and h.drapeaux.has("vu_camera"), "l'anneau ou la caméra ne réagissent pas")
	# Le contrat, voie « version d'essai », sur une copie de la partie.
	var copie := [h.quetes.duplicate(true), h.faits.duplicate(true), h.drapeaux.duplicate(true), h.objets.duplicate(true), h.reputation]
	_verifier(h.parler("clovis"), "Clovis muet au moment du contrat")
	await _derouler(h, 2)
	_verifier(h.drapeaux.has("contrat_teste") and h.objets.has("brouillon_clovis") and h.drapeaux.has("contrat_interrompu"), "la version d'essai ne donne pas le brouillon")
	_verifier(h.objectif_courant("Q03").get("id", "") == "invitation", "le contrat interrompu ne mène pas à Madame Ardoise")
	_verifier(h.parler("retraitee"), "Madame Ardoise muette")
	await _derouler(h, 0)
	_verifier(h.quetes.get("Q03", "") == "finie" and h.quetes.get("Q04", "") == "active" and h.objets.has("invitation_theatre") and h.drapeaux.has("piste_octave"), "Q03 ne se termine pas par la voie d'essai")
	h.quetes = copie[0]
	h.faits = copie[1]
	h.drapeaux = copie[2]
	h.objets = copie[3]
	h.reputation = copie[4]
	h._rafraichir()
	# Voie digne : lire les contradictions à voix haute.
	_verifier(h.parler("clovis"), "Clovis muet au moment du contrat")
	await _derouler(h, 0, "24_contrat")
	_verifier(h.drapeaux.has("contradictions_lues") and not h.objets.has("brouillon_clovis") and h.reputation == 5, "lire les contradictions ne marche pas")
	_verifier(h.ecran_studio.text.contains("404"), "l'écran ne tombe pas en panne")
	await _aller(h.lieux["clovis"], 3.5, 20)
	await _image("25_ecran_panne")
	_verifier(h.parler("retraitee"), "Madame Ardoise muette")
	await _derouler(h, 0, "26_ardoise")
	_verifier(h.quetes.get("Q03", "") == "finie" and h.quetes.get("Q04", "") == "active", "Q03 ne se termine pas par la voie digne")
	for f in 40:
		await get_tree().process_frame
	var allumes := 0
	for m in h._compteurs:
		if h._compteurs[m].visible:
			allumes += 1
	_verifier(allumes == 0, "les compteurs d'abonnés restent allumés après Q03")
	h.sauvegarder()
	var lu: Dictionary = h._lire_sauvegarde()
	_verifier(int(lu.get("reputation", -99)) == 5, "la réputation n'est pas sauvegardée")
	_verifier(h.parler("pixel"), "Pixel muet après Q03")
	await _derouler(h, 0)
	_verifier((await lire_le_livre("regne", "", "27_regne")).contains("admiré"), "la chronique ne dit pas la réputation")


## Va dans la salle du théâtre, à un point local de la pièce, tourné vers `vers` (local aussi).
func _aller_salle(salle: Node3D, ou: Vector3, vers: Vector3) -> void:
	joueur.global_position = salle.global_position + ou + Vector3(0, 0.3, 0)
	joueur.velocity = Vector3.ZERO
	joueur.lacet = atan2(ou.x - vers.x, ou.z - vers.z)
	joueur.tangage = -0.1
	for f in 20:
		await get_tree().physics_frame
	await get_tree().process_frame
	await get_tree().process_frame


## Q04 : le Grand Théâtre, la pièce, les faux applaudissements, le sceau de Parole.
func _test_q04(h: Node) -> void:
	_verifier(h.quete_active() == "Q04", "Q04 n'est pas la quête en cours")
	_verifier(h.cibles() == ["porte_theatre"], "le losange ne mène pas au théâtre (%s)" % [h.cibles()])
	await _aller(h.lieux["porte_theatre"], 0.0, 40)
	_verifier(h.faits.has("Q04.entrer_theatre"), "arriver devant le théâtre ne compte pas")
	_verifier(h.objectif_courant("Q04").get("id", "") == "parler_directeur", "après l'arrivée, l'objectif n'est pas le directeur")
	_verifier(h.cibles() == ["porte_theatre"], "dehors, le directeur n'est pas indiqué par la porte du théâtre")
	await _aller(h.lieux["porte_theatre"] + Vector3(0, 0, 0), 0.0, 4)
	_verifier(h.objectif_courant("Q04").get("id", "") == "parler_directeur", "la porte valide le directeur à sa place")
	var interieurs: Node = principal.get_node("Interieurs")
	interieurs.entrer_direct("theatre")
	for f in 6:
		await get_tree().physics_frame
	await get_tree().process_frame
	await get_tree().process_frame
	var salle: Node3D = interieurs.pieces.get("theatre", null)
	_verifier(salle != null, "la salle du théâtre n'est pas bâtie")
	if salle == null:
		return
	for id in ["directeur", "souffleur", "clovis_theatre", "scene", "haut_parleur", "rideau", "poursuite", "trone"]:
		_verifier(h.pnj.has(id), "théâtre : %s absent" % id)
	_verifier((salle.get_meta("spectateurs", []) as Array).size() > 40, "la salle est vide de spectateurs")
	await _aller_salle(salle, Vector3(3.5, 0, 11), Vector3(25, 2, 11))
	await _image("28_theatre")
	await _aller_salle(salle, Vector3(17.6, 0, 13.0), Vector3(19.4, 0, 13.6))
	_verifier(h.proche == "directeur", "Monsieur Rideau n'est pas à portée de voix (%s)" % h.proche)
	_verifier(h.parler(), "Monsieur Rideau ne répond pas")
	await _derouler(h, 0, "29_directeur")
	_verifier(h.drapeaux.has("methode_satire") and h.objectif_courant("Q04").get("id", "") == "jouer_piece", "le choix de la satire ne lance pas la pièce")
	await _aller_salle(salle, Vector3(18.9, 0, 11.0), Vector3(25, 1, 11))
	_verifier(h.proche == "scene", "la scène n'est pas proposée (%s)" % h.proche)
	_verifier(h.parler(), "la scène ne répond pas")
	await _derouler(h, 1)
	_verifier(not h.epreuve.ouverte and h.objectif_courant("Q04").get("id", "") == "jouer_piece", "« j'ai le trac » lance quand même la pièce")
	_verifier(h.parler("scene"), "la scène ne répond pas la deuxième fois")
	await _derouler(h, 0)
	_verifier(h.epreuve.ouverte and h.epreuve.nom == "piece_satire", "la pièce ne s'ouvre pas")
	var sur_scene: Vector3 = joueur.global_position - salle.global_position
	_verifier(sur_scene.x > 22.0 and sur_scene.y > 0.9, "le roi n'est pas monté sur scène (%s)" % sur_scene)
	await _image("30_scene")
	h.epreuve.repondre(0)
	_verifier(h.epreuve.erreurs == 1 and h.epreuve.etape == 0, "une réplique mal placée est acceptée")
	for k in [1, 2, 0]:
		h.epreuve.repondre(k)
	_verifier(not h.epreuve.ouverte and h.objectif_courant("Q04").get("id", "") == "applaudissements", "la pièce jouée ne mène pas aux applaudissements")
	await _attendre_dialogue(h)
	await _derouler(h, 0)
	_verifier(h.drapeaux.has("faux_bravo"), "Clovis ne lance pas ses faux applaudissements")
	for f in 20:
		await get_tree().process_frame
	await _image("31_public")
	var bulles := 0
	for n in salle.get_children():
		if n is Label3D:
			bulles += 1
	_verifier(bulles > 0, "le public ne réagit pas")
	# Les faux applaudissements.
	await _aller_salle(salle, Vector3(9.6, 0, 10.6), Vector3(10.4, 0.5, 8.4))
	_verifier(h.proche == "haut_parleur", "le fauteuil vide n'est pas proposé (%s)" % h.proche)
	_verifier(h.parler(), "le fauteuil vide ne répond pas")
	await _derouler(h, 0)
	_verifier(h.epreuve.ouverte and h.epreuve.nom == "applaudissements", "le tri des applaudissements ne s'ouvre pas")
	await _image("32_applaudissements")
	h.epreuve.repondre(0)
	_verifier(h.epreuve.erreurs == 1, "un faux applaudissement passe pour vrai")
	for k in [1, 0, 1, 0]:
		h.epreuve.repondre(k)
	_verifier(not h.epreuve.ouverte and h.objectif_courant("Q04").get("id", "") == "demasquer", "le tri ne mène pas à Clovis")
	await _attendre_dialogue(h)
	await _derouler(h, 0)
	var avant: int = h.reputation
	await _aller_salle(salle, Vector3(5.0, 0, 5.2), Vector3(3.6, 0, 4.2))
	_verifier(h.proche == "clovis_theatre", "Clovis n'est pas à la régie (%s)" % h.proche)
	_verifier(h.parler(), "Clovis muet au théâtre")
	await _derouler(h, 1, "33_clovis")
	_verifier(h.drapeaux.has("faux_coupe") and h.reputation == avant + 2 and h.objectif_courant("Q04").get("id", "") == "salut", "confondre Clovis ne marche pas")
	# Le décor : la poursuite, le rideau, le trône.
	_verifier(h.parler("poursuite"), "la poursuite muette")
	await _derouler(h, 1)
	var spot: SpotLight3D = salle.get_node("Poursuite")
	_verifier(spot.light_color.b > spot.light_color.r, "la poursuite ne passe pas au bleu")
	_verifier(h.parler("rideau"), "le rideau muet")
	await _derouler(h, 0)
	_verifier(h.drapeaux.has("rideau_ferme"), "le rideau ne se ferme pas")
	for f in 100:
		await get_tree().physics_frame
	_verifier((salle.get_node("Rideau_G") as Node3D).scale.z > 0.9, "le rideau ne bouge pas")
	_verifier(h.parler("rideau"), "le rideau muet")
	await _derouler(h, 0)
	_verifier(not h.drapeaux.has("rideau_ferme"), "le rideau ne se rouvre pas")
	_verifier(h.parler("trone"), "le trône muet")
	await _derouler(h, 0)
	_verifier(h.drapeaux.has("vu_trone"), "le trône ne réagit pas")
	await _aller_salle(salle, Vector3(17.6, 0, 13.0), Vector3(19.4, 0, 13.6))
	_verifier(h.parler("directeur"), "Monsieur Rideau muet au salut")
	await _derouler(h, 0, "")
	await _image("34_salut")
	_verifier(h.quetes.get("Q04", "") == "finie" and h.quetes.get("Q05", "") == "active", "Q04 ne se termine pas ou Q05 ne s'ouvre pas")
	_verifier(h.objets.has("sceau_parole") and h.drapeaux.has("piste_brodeuse"), "sceau de Parole ou piste de la brodeuse absents")
	for id in ["directeur", "souffleur", "clovis_theatre", "scene", "haut_parleur"]:
		_verifier(h.parler(id), "%s muet après Q04" % id)
		await _derouler(h, 0)
	interieurs.sortir_direct(true)
	for f in 6:
		await get_tree().physics_frame
	_verifier(h.parler("pixel"), "Pixel muet après Q04")
	await _derouler(h, 0)
	h.sauvegarder()
	print("q04 testee, reputation %d" % h.reputation)


## Les sons sont chargés et la bonne musique suit le lieu (ici le théâtre, où finit Q04).
func _test_sons() -> void:
	var sons = load("res://scripts/sons.gd").instance
	_verifier(sons != null, "pas de gestionnaire de sons")
	if sons == null:
		return
	for nom in ["musique_ville_jour", "musique_theatre", "ambiance_ville", "pas_pierre_0", "jingle_quete", "babil_moyen_0", "pigeon_0"]:
		_verifier(sons._son(nom) != null, "son introuvable : " + nom)
	_verifier(sons._son("voix/" + sons.empreinte("René", "Par saint Maurice… ceci n'est pas mon Angers.")) != null, "voix de René introuvable")
	print("sons : piste %s, %d véhicules sonores" % [sons._piste, sons._vehicules.size()])


## Survie : bourse, achat, repas, revente, poubelle, manche, malaise, sauvegarde.
## Les données se tiennent : chaque réplique peut être atteinte, chaque article existe.
func _test_donnees(h: Node) -> void:
	var dialogues: Dictionary = h.donnees["dialogues"]
	for nom in dialogues:
		var noeuds: Dictionary = dialogues[nom]["noeuds"]
		var vus := {}
		var pile: Array = [String(dialogues[nom]["debut"])] + (dialogues[nom] as Dictionary).get("encore", [])
		while not pile.is_empty():
			var cle: String = pile.pop_back()
			if vus.has(cle):
				continue
			vus[cle] = true
			_verifier(noeuds.has(cle), "dialogue %s : réplique %s absente" % [nom, cle])
			var n: Dictionary = noeuds.get(cle, {})
			if n.has("suite"):
				pile.append(String(n["suite"]))
			for c in n.get("choix", []):
				if c["vers"] != "":                    # rien : ce choix-là ferme la conversation
					pile.append(String(c["vers"]))
		_verifier(vus.size() == noeuds.size(), "dialogue %s : %d réplique(s) jamais dite(s)" % [nom, noeuds.size() - vus.size()])
	for id in h.donnees["pnj"]:
		for d in h.donnees["pnj"][id].get("dialogues", []):
			_verifier(dialogues.has(d["dialogue"]), "%s : dialogue %s absent" % [id, d["dialogue"]])
	var s: Dictionary = h.survie.donnees
	for qui in s["boutiques"]:
		var b: Dictionary = s["boutiques"][qui]
		for id in b["vend"]:
			_verifier(int(h.survie.article(id).get("prix", 0)) > 0, "%s vend %s sans prix" % [qui, id])
		for id in b["achete"]:
			_verifier(int(h.survie.article(id).get("valeur", 0)) > 0, "%s rachète %s sans valeur" % [qui, id])
	for id in (s["poubelle"]["trouve"] as Array) + (s["voiture"]["trouve"] as Array):
		_verifier(id in ["", "monnaie"] or not h.survie.article(id).is_empty(), "butin inconnu : %s" % id)


func _test_survie(h: Node) -> void:
	_test_donnees(h)
	var s = h.survie
	s.charger({})
	_verifier(int(s.sac.get("ecu", 0)) == 12 and s.argent == 0, "la bourse de départ est fausse")
	_verifier(not s.acheter("pain"), "on achète sans argent")
	h.interieurs.entrer_direct("commerce_1")
	for f in 5:
		await get_tree().process_frame
	await _aller(h.pnj["libraire"].global_position, 1.6, 20)
	_verifier(h.proche == "libraire" and s._commercant() == "libraire", "le collectionneur n'est pas à portée")
	s.ouvrir("libraire")
	_verifier(s.ouvert and h.occupe() and not h.agir(), "la boutique ne bloque pas les autres actions")
	var premier: int = s.prix_revente("ecu")
	s._vendre_ici("ecu")
	_verifier(s.argent == premier and int(s.sac["ecu"]) == 11 and s.prix_revente("ecu") < premier, "la revente des écus est fausse")
	s.fermer()
	_verifier(not joueur.bloque, "la boutique laisse le roi bloqué")
	h.interieurs.sortir_direct(true)
	s.faim = 40.0
	_verifier(s.acheter("pain") and s.consommer("pain") and s.faim > 60.0 and not s.sac.has("pain"), "le repas ne nourrit pas")
	s.fouiller(Vector3(1, 0, 1))
	_verifier(s.fouiller(Vector3(1, 0, 1)) in s.donnees["poubelle"]["deja"], "une poubelle se vide sans fin")
	# La manche : sur beaucoup de passants, il y a des dons, et jamais deux fois de suite le même.
	var avant: int = s.argent
	var p0 = null
	for m in principal.get_node("Vie").mobiles:
		if m.sorte == "passant":
			p0 = m if p0 == null else p0
			s.mendier(m)
	_verifier(s.argent > avant, "personne ne donne au roi")
	avant = s.argent
	_verifier(not s.mendier(p0) and s.argent == avant, "le même passant donne sans fin")
	for i in 100:
		s.ajouter("eau")
	_verifier(s.poids() <= 12.0, "le sac n'a pas de limite")
	_verifier((await lire_le_livre("sac")).contains("kg"), "le sac n'affiche pas son poids")
	# Les jauges, puis le malaise et le réveil près de la statue.
	s.faim = 50.0
	s.tranquille = true
	await get_tree().process_frame
	await get_tree().process_frame
	_verifier(s.faim == 50.0, "le mode tranquille n'arrête pas la faim")
	s.tranquille = false
	s.energie = 0.0
	s.faim = 0.0
	await get_tree().process_frame
	await get_tree().process_frame
	_verifier(s.malaise and joueur.bloque and not h.agir(), "le malaise ne commence pas")
	for f in 1200:
		if not s.malaise:
			break
		await get_tree().process_frame
	_verifier(not s.malaise and s.energie > 40.0 and joueur.global_position.distance_to(h.lieux["reveil"]) < 3.0, "le malaise ne ramène pas le roi à sa statue")
	_verifier(not joueur.bloque, "le roi reste bloqué après le malaise")
	# Affamé, il ne court plus ; reposé sur un banc, il récupère.
	s.faim = 0.0
	s.energie = 50.0
	await get_tree().process_frame
	await get_tree().process_frame
	_verifier(joueur.essouffle, "le roi affamé court encore")
	s.faim = 60.0
	joueur.assis = true
	s._depenser(4.0)
	joueur.assis = false
	_verifier(s.energie > 58.0, "le banc ne repose pas")
	await get_tree().process_frame
	await get_tree().process_frame
	_verifier(not joueur.essouffle, "le roi nourri ne court plus")
	# Une sauvegarde abîmée ou d'une autre version ne casse rien.
	var bon: Dictionary = s.etat().duplicate(true)
	s.charger({"faim": 400, "energie": -5, "argent": -30, "sac": {"licorne": 3, "pain": 2, "eau": 0}})
	_verifier(s.faim == 100.0 and s.energie == 0.0 and s.argent == 0 and s.sac == {"pain": 2}, "une sauvegarde abîmée est mal lue")
	s.charger(bon)
	if DisplayServer.get_name() != "headless":
		await _captures_survie(h, PackedStringArray(["boutique", "rue", "nuit"]))
	h.sauvegarder()
	var garde: Dictionary = h._lire_sauvegarde().get("survie", {})
	_verifier(int(garde.get("argent", -1)) == s.argent and (garde.get("sac", {}) as Dictionary).has("ecu"), "la survie n'est pas sauvegardée")
	print("survie testee, bourse %s" % s.euros(s.argent))
	await _test_equipement(h)
	await _test_voitures(h)


## Vues de la survie : jauges près d'un passant, poubelle, jauges basses, roi la nuit.
func _captures_survie(h: Node, volets: PackedStringArray) -> void:
	var s = h.survie
	s.charger({"faim": 72, "energie": 55, "argent": 4360, "sac": {"ecu": 9, "pain": 1, "pomme": 3, "cafe": 1, "livre": 1, "canette": 4, "figurine": 1}, "ecus_vendus": 3})
	if "comptoir" in volets:
		for chez in [["commerce_1", "libraire"], ["commerce_4", "epicier"]]:
			h.interieurs.entrer_direct(chez[0])
			for f in 4:
				await get_tree().process_frame
			await _aller(h.pnj[chez[1]].global_position, 1.6, 40)
			await _image("34_comptoir_" + String(chez[1]))
		h.interieurs.sortir_direct(true)
	for chez in ([["commerce_0", "boulangere"], ["commerce_1", "libraire"], ["commerce_4", "epicier"], ["commerce_2", "cafetier"]] if "boutique" in volets else []):
		h.interieurs.entrer_direct(chez[0])
		for f in 4:
			await get_tree().process_frame
		await _aller(h.pnj[chez[1]].global_position, 1.6, 15)
		s.ouvrir(chez[1])
		if chez[1] == "boulangere":
			s._acheter_ici("sandwich")
		await _image("35_boutique_" + String(chez[1]))
		s.fermer()
	if "boutique" in volets:
		h.interieurs.sortir_direct(true)
		await _aller(h.lieux["reveil"], 0.0, 20)
		await lire_le_livre("sac", "", "36_sac")
	if "rue" in volets:
		await _captures_rue(h)
	if "nuit" in volets:
		await _captures_nuit()
	if "echoppes" in volets:
		await _captures_echoppes(h)
	if "portes" in volets:
		await _captures_portes(h)
	if "larcin" in volets:
		await _captures_larcin(h)
	if "arme" in volets:
		await _captures_arme(h)


func _captures_rue(h: Node) -> void:
	var s = h.survie
	for m in principal.get_node("Vie").mobiles:
		if m.sorte != "passant" or m.modele == null:
			continue
		m.pause = 60.0
		var devant: Vector3 = -m.noeud.global_basis.z.normalized()
		joueur.global_position = m.noeud.global_position + devant * 1.7 + Vector3(0, 0.2, 0)
		joueur.lacet = atan2(devant.x, devant.z) + 0.6
		joueur.tangage = -0.1
		for f in 30:
			await get_tree().physics_frame
		await get_tree().process_frame
		await get_tree().process_frame
		s._chercher_passant()
		if s._passant_proche() != null:
			break
	await _image("37_manche")
	for essai in 30:
		s._passants.clear()
		if s.mendier(s._passant_proche()):
			break
	await get_tree().create_timer(0.6).timeout
	await _image("38_don")
	s.faim = 12.0
	s.energie = 15.0
	await _aller(h.lieux["reveil"], 0.0, 20)
	h.annoncer(String(s.donnees["alertes"]["faim"][0]), 9.0)
	await get_tree().create_timer(0.6).timeout
	await _image("39_alerte")


## Le roi la nuit, de face.
func _captures_nuit() -> void:
	principal.set("ambiance", 2)
	principal.appliquer_ambiance()
	joueur.aller_au_lieu(5)
	joueur.bras.spring_length = 2.6
	joueur.tangage = -0.08
	for vue in [["face", PI]]:
		joueur.set_physics_process(false)
		joueur.corps_visuel.rotation.y = joueur.lacet + float(vue[1])
		await _image("40_nuit_" + String(vue[0]))
	joueur.set_physics_process(true)


## Place le roi dans une boutique, à un point local de la pièce, la caméra tournée vers `vers`.
func _dans_la_boutique(h: Node, piece: String, ou: Vector2, vers: Vector2, images := 40) -> void:
	if String(h.interieurs.dedans) != piece:
		h.interieurs.entrer_direct(piece)
		for f in 4:
			await get_tree().process_frame
	await _aller_salle(h.interieurs.pieces[piece], Vector3(ou.x, 0, ou.y), Vector3(vers.x, 0, vers.y))
	joueur.corps_visuel.rotation.y = joueur.lacet
	for f in images:
		await get_tree().physics_frame


## Les deux boutiques d'armes : vue depuis la porte, le mur de l'arme, le comptoir.
func _captures_echoppes(h: Node) -> void:
	for v in [["commerce_jeux", "entree", Vector2(2.2, 3.4), Vector2(9, 3.0)], ["commerce_jeux", "epee", Vector2(4.4, 2.6), Vector2(4.6, 0)],
			["commerce_jeux", "comptoir", Vector2(5.4, 4.2), Vector2(7.9, 5.4)], ["commerce_jeux", "retour", Vector2(7.6, 2.6), Vector2(0, 5.4)],
			["commerce_mangas", "entree", Vector2(2.2, 3.6), Vector2(9, 3.8)], ["commerce_mangas", "katana", Vector2(4.4, 4.9), Vector2(4.6, 7)],
			["commerce_mangas", "comptoir", Vector2(5.6, 2.3), Vector2(7.9, 1.6)], ["commerce_mangas", "retour", Vector2(7.4, 5.0), Vector2(0, 2.0)]]:
		await _dans_la_boutique(h, v[0], v[2], v[3])
		await _image("41_%s_%s" % [String(v[0]).trim_prefix("commerce_"), v[1]])
	h.interieurs.sortir_direct(true)


## Les deux portes dans la rue.
func _captures_portes(h: Node) -> void:
	for id in ["commerce_jeux", "commerce_mangas"]:
		var d: Dictionary = h.interieurs.portes[id]
		var n := Vector3(float(d["nx"]), 0, float(d["nz"])).normalized()
		joueur.global_position = Relief.au_sol(Vector3(float(d["x"]), 0, float(d["z"])) + n * 4.5, 0.3)
		joueur.velocity = Vector3.ZERO
		joueur.lacet = atan2(n.x, n.z)
		joueur.tangage = -0.05
		for f in 40:
			await get_tree().physics_frame
		await _image("42_porte_" + id)


## Le vol à l'étalage : le vendeur de dos, puis qui se retourne ; les étals, la dette, une voiture.
func _captures_larcin(h: Node) -> void:
	var s = h.survie
	for v in [["commerce_jeux", "dede", Vector2(4.2, 1.25), Vector2(5.9, 0.2)], ["commerce_mangas", "maud", Vector2(4.9, 5.55), Vector2(6.6, 6.6)]]:
		await _dans_la_boutique(h, v[0], v[2], v[3], 10)
		_tourner_le_dos(h, v[1])
		for f in 12:
			await get_tree().physics_frame
		await get_tree().process_frame
		h.agir()
		await get_tree().create_timer(1.4).timeout
		await _image("43_vol_" + String(v[1]))
		s.larcin._vendeurs[v[1]].merge({"dos": false, "depuis": 1.0}, true)
		await get_tree().create_timer(0.5).timeout
		await _image("44_surpris_" + String(v[1]))
		s.larcin.arreter()
		s.ouvrir(v[1])
		await _image("45_etal_" + String(v[1]))
		s.fermer()
	s.larcin.dettes["maud"] = 21900
	s.ouvrir("maud")
	await _image("46_dette")
	s.fermer()
	s.larcin.dettes.clear()
	h.interieurs.sortir_direct(true)
	if await _aller_a_une_voiture(h, false):
		h.agir()
		await get_tree().create_timer(0.8).timeout
		await _image("47_voiture")
		s.larcin.arreter()


## Le vendeur tourne le dos pour un bon moment.
func _tourner_le_dos(h: Node, id: String, reste := 30.0) -> void:
	h.survie.larcin._vendeurs[id] = {"dos": true, "reste": reste, "mefiance": 0.0, "prises": 0, "depuis": 1.0}
	h.pnj[id].rotation.y = float(h.donnees["pnj"][id]["angle"]) + PI


## Place le roi contre une voiture garée du centre, fermée ou ouverte, sans alarme.
func _aller_a_une_voiture(h: Node, fermee: bool) -> bool:
	var essais := 0
	for case in h.grille:
		for c in h.grille[case]:
			var p: Vector3 = c[1]
			if c[0] != "voiture_garee" or h.survie.larcin.fermee(p) != fermee or h.survie.larcin._caractere(p, 1) < 20:
				continue
			for k in 4:
				var ici := p + Vector3(cos(k * PI / 2.0 + 0.4), 0, sin(k * PI / 2.0 + 0.4)) * 1.75
				if not joueur._place_libre(ici):
					continue
				essais += 1
				await _aller(ici, 0.0, 12)
				joueur.lacet = atan2(ici.x - p.x, ici.z - p.z) + 0.5
				await get_tree().process_frame
				await get_tree().process_frame
				if not h.curiosite.is_empty() and h.curiosite[0] == "voiture_garee" and (h.curiosite[1] as Vector3).distance_to(p) < 0.1:
					return true
			if essais > 40:
				return false
	return false


## Le roi armé : l'arme à la ceinture, dégainée, le coup, et la réaction des passants.
func _captures_arme(h: Node) -> void:
	var s = h.survie
	var e = s.equipement
	for arme in ["epee", "katana"]:
		s.ajouter(arme)
		e.porter(arme)
		joueur.aller_au_lieu(5)
		joueur.bras.spring_length = 2.6
		joueur.tangage = -0.10
		for f in 30:
			await get_tree().physics_frame
		joueur.corps_visuel.rotation.y = joueur.lacet + PI * 0.80
		await _image("48_ceinture_" + arme)
		e.basculer()
		await get_tree().create_timer(1.6).timeout
		joueur.corps_visuel.rotation.y = joueur.lacet + PI * 1.15
		await _image("49_degainee_" + arme)
		# Au ralenti : sinon le coup est fini avant que l'image soit prise.
		Engine.time_scale = 0.12
		var pose: float = joueur.lacet
		for vue in [["a", 2.6, 0.14], ["b", 2.6, 0.10]]:
			joueur.lacet = pose
			if vue[0] == "a":
				e.frapper()
			joueur.lacet = pose + float(vue[1])
			await get_tree().create_timer(float(vue[2])).timeout
			await _image("50_frapper_%s_%s" % [arme, vue[0]])
		Engine.time_scale = 1.0
		e._rengainer_vite()
	joueur.bras.spring_length = 4.5
	for m in principal.get_node("Vie").mobiles:
		if m.sorte != "passant" or m.modele == null:
			continue
		var devant: Vector3 = -m.noeud.global_basis.z.normalized()
		joueur.global_position = m.noeud.global_position + devant * 4.0 + Vector3(0, 0.2, 0)
		joueur.lacet = atan2(devant.x, devant.z) + 0.35
		joueur.tangage = -0.1
		for f in 6:
			await get_tree().physics_frame
		e._changer(true)
		Engine.time_scale = 0.3
		await get_tree().create_timer(0.3).timeout
		await _image("51_passants")
		await get_tree().create_timer(0.8).timeout
		e.frapper()
		await get_tree().create_timer(0.42).timeout
		await _image("52_cri")
		Engine.time_scale = 1.0
		break
	for id in ["gps", "lunettes", "de20", "manga"]:
		s.ajouter(id)
	s.utiliser("de20")
	await lire_le_livre("sac", "", "53_sac_armes")


## Attend, en temps du jeu.
func _patienter(secondes: float) -> void:
	await get_tree().create_timer(secondes).timeout
	await get_tree().process_frame


## Oublie les armes et les vols, sans toucher au reste de la partie.
func _sans_armes(h: Node, survie: Dictionary) -> void:
	for cle in h.drapeaux.keys():
		for mot in ["achat_", "vol_", "dette_", "dede_client", "maud_client"]:
			if String(cle).begins_with(mot):
				h.drapeaux.erase(cle)
	h.survie.charger(survie)


## Les armes : achat, port, dégainer, coup ; vol réussi, vol vu, dette, renvoi ; sauvegarde.
func _test_equipement(h: Node) -> void:
	var s = h.survie
	var e = s.equipement
	var l = s.larcin
	_sans_armes(h, {"argent": 40000})
	await _dans_la_boutique(h, "commerce_jeux", Vector2(4.4, 1.3), Vector2(4.5, 0), 5)
	var mur: Node3D = h.pnj.get("epee_exposee")
	_verifier(h.pnj.has("dede") and mur != null and mur.visible and mur.get_child_count() >= 3, "l'épée ou son vendeur manque aux Dés Pipés")
	_verifier(h.proche == "epee_exposee", "l'épée au mur n'est pas à portée (%s)" % h.proche)
	s.ouvrir("dede")
	s._acheter_ici("epee")
	s.fermer()
	_verifier(s.argent == 40000 - 14900 and s.sac.has("epee") and e.portee == "epee" and l.pris.get("epee", "") == "achat", "l'achat de l'épée est faux")
	await get_tree().process_frame
	await get_tree().process_frame
	_verifier(not mur.visible and h.proche != "epee_exposee" and not s.acheter("epee"), "l'épée achetée reste au mur")
	e.basculer()
	await _patienter(0.8)
	_verifier(not e.degainee, "on dégaine dans une boutique")
	h.interieurs.sortir_direct(true)
	await _aller(h.lieux["reveil"], 0.0, 30)
	e.basculer()
	await _patienter(1.3)
	_verifier(e.degainee and e._en_main.visible and not e._au_cote[2].visible and e._au_cote[1].visible, "l'épée ne passe pas dans la main")
	var avant: Vector3 = joueur.global_position
	e.frapper()
	_verifier(e._coup > 0.0, "le coup ne part pas")
	await _patienter(1.2)
	_verifier(joueur.global_position.distance_to(avant) < 0.3, "frapper déplace le roi")
	await lire_le_livre("regne")
	_verifier(e.degainee, "lire son livre désarme le roi")
	e.basculer()
	await _patienter(1.3)
	_verifier(not e.degainee, "la lame ne rentre pas au fourreau")
	# Un passant frôlé s'enfuit en criant, une seule fois, puis retrouve son allure.
	var m = principal.get_node("Vie").mobiles.filter(func(x): return x.sorte == "passant" and x.modele != null)[0]
	var allure: float = m.vitesse
	_verifier(e.effrayer(m) and not e.effrayer(m) and e.effrayer(m, "Aaah !", true) and not e.effrayer(m, "Aaah !", true), "la peur d'un passant est mal comptée")
	_verifier(m.vitesse > allure * 2.0 and m.vitesse < allure * 2.5, "le passant effrayé ne court pas")
	await _patienter(5.3)
	_verifier(is_equal_approx(m.vitesse, allure), "le passant garde son allure de fuite")
	h.sauvegarder()
	var lu: Dictionary = h._lire_sauvegarde().get("survie", {})
	_verifier(lu.get("arme", "") == "epee" and (lu.get("pris", {}) as Dictionary).get("epee", "") == "achat", "l'arme n'est pas sauvegardée")
	s.charger(lu)
	_verifier(e.portee == "epee" and l.pris.has("epee"), "l'arme n'est pas relue")

	# Le vol : on ne prend rien sous les yeux de la vendeuse ; de dos, on y arrive.
	_sans_armes(h, {})
	var reputation: int = h.reputation
	await _dans_la_boutique(h, "commerce_mangas", Vector2(4.6, 5.5), Vector2(4.6, 7), 5)
	_verifier(h.proche == "katana_expose" and (h.pnj["katana_expose"] as Node3D).visible, "le katana n'est pas à portée (%s)" % h.proche)
	l._vendeurs["maud"].merge({"dos": false, "reste": 30.0, "depuis": 2.0}, true)
	_verifier(h.agir() and not l.en_cours(), "on vole sous les yeux de la vendeuse")
	_tourner_le_dos(h, "maud")
	_verifier(h.agir() and l.en_cours(), "le vol ne commence pas")
	await _patienter(1.0)
	_verifier(l.en_cours() and l.regard == 0, "le vol s'arrête tout seul (regard %d)" % l.regard)
	_verifier(h.agir() and not l.en_cours(), "on ne peut pas renoncer au vol")
	h.agir()
	await _patienter(3.2)
	_verifier(l._oeil_utile, "l'œil disparaît alors qu'il faut filer")
	_verifier(l.pris.get("katana", "") == "vol" and s.sac.has("katana") and not (h.pnj["katana_expose"] as Node3D).visible, "le vol n'aboutit pas")
	_verifier(l.dettes.is_empty() and h.reputation == reputation, "un vol discret laisse déjà une trace")
	l._vendeurs["maud"].merge({"dos": false, "reste": 30.0, "depuis": 0.0}, true)
	await _patienter(1.2)
	_verifier(l.dettes.get("maud", 0) == 21900 and l.delits == 1 and h.reputation == reputation - 1, "la vendeuse ne voit pas que le katana manque")
	_verifier((await lire_le_livre("regne")).contains("Délits signalés"), "la chronique ne parle pas du délit")
	s.ouvrir("maud")
	s._payer_ici()
	_verifier(l.dettes.has("maud"), "on paie sans argent")
	s.argent = 22000
	s._payer_ici()
	s.fermer()
	_verifier(l.dettes.is_empty() and s.argent == 100 and l.pris["katana"] == "achat" and l.delits == 0 and h.reputation == reputation, "payer sa dette ne l'efface pas")

	# Vol parfait, puis retour avec l'arme volée à la ceinture : elle est reconnue.
	_sans_armes(h, {})
	h.interieurs.sortir_direct(true)
	await _patienter(0.1)
	await _dans_la_boutique(h, "commerce_mangas", Vector2(4.6, 5.5), Vector2(4.6, 7), 5)
	_verifier((h.pnj["katana_expose"] as Node3D).visible, "le katana ne revient pas dans une nouvelle partie")
	_tourner_le_dos(h, "maud")
	h.agir()
	await _patienter(4.0)
	h.interieurs.sortir_direct(true)
	await _patienter(0.2)
	_verifier(l.pris.get("katana", "") == "vol" and l.delits == 0, "le vol parfait est dénoncé")
	await _dans_la_boutique(h, "commerce_mangas", Vector2(5.4, 2.2), Vector2(7.9, 1.7), 5)
	await _patienter(1.0)
	_verifier(l.dettes.is_empty() and h.parler("maud"), "le vol est découvert sans preuve")
	_verifier(h.dialogue.ouvert, "la vendeuse volée ne dit rien")
	await _derouler(h, 0)
	e.porter("katana")
	await _patienter(1.0)
	_verifier(l.dettes.has("maud"), "la vendeuse ne reconnaît pas son katana")

	# Pris deux fois la main dans le sac : dehors.
	_sans_armes(h, {})
	h.interieurs.sortir_direct(true)
	await _patienter(0.1)
	load("res://scripts/interieurs.gd").desactive = false
	await _dans_la_boutique(h, "commerce_jeux", Vector2(4.4, 1.3), Vector2(4.5, 0), 5)
	for essai in 2:
		_verifier(String(h.interieurs.dedans) == "commerce_jeux", "renvoyé trop tôt")
		var prises: int = l._vendeurs["dede"]["prises"]
		_tourner_le_dos(h, "dede")
		l._vendeurs["dede"]["prises"] = prises
		h.agir()
		await _patienter(0.4)
		l._vendeurs["dede"].merge({"dos": false, "depuis": 1.0}, true)
		await _patienter(0.4)
		_verifier(not l.en_cours() and not s.sac.has("epee"), "le vol continue sous les yeux du vendeur")
	await _patienter(1.6)
	_verifier(String(h.interieurs.dedans) == "" and l.delits == 1, "le voleur maladroit n'est pas mis dehors (%s, %d)" % [h.interieurs.dedans, l.delits])
	load("res://scripts/interieurs.gd").desactive = true
	_sans_armes(h, {})
	print("equipement teste")


## Les voitures garées : fermée, puis alarme ; ouverte, butin et délai ; un passant qui voit tout.
func _test_voitures(h: Node) -> void:
	var s = h.survie
	var l = s.larcin
	if not await _aller_a_une_voiture(h, true):
		_verifier(false, "aucune voiture fermée à portée")
		return
	for essai in 3:
		_verifier(h.agir() and not l.en_cours(), "une voiture fermée s'ouvre")
	_verifier(h.bandeau.text in s.donnees["voiture"]["alarme"], "insister ne déclenche pas l'alarme (%s)" % h.bandeau.text)
	if not await _aller_a_une_voiture(h, false):
		_verifier(false, "aucune voiture ouverte à portée")
		return
	# Personne autour : les passants attendent ailleurs, le temps du test.
	var vie: Node = principal.get_node("Vie")
	vie.process_mode = Node.PROCESS_MODE_DISABLED
	for m in vie.mobiles:
		if m.sorte == "passant":
			m.noeud.global_position += Vector3(0, 500, 0)
	var bourse: int = s.argent + s.sac.size() * 1000
	_verifier(h.agir() and l.en_cours(), "la voiture ouverte ne se fouille pas")
	await _patienter(3.2)
	var rien: bool = h.bandeau.text in s.donnees["voiture"]["rien"]
	_verifier(not l.en_cours() and (rien or s.argent + s.sac.size() * 1000 != bourse or h.bandeau.text.contains("Trouvé")), "fouiller la voiture ne donne rien (%s)" % h.bandeau.text)
	h.agir()
	_verifier(h.bandeau.text in s.donnees["voiture"]["deja"], "la même voiture se fouille sans fin")
	l._voitures.clear()
	var delits: int = l.delits
	h.agir()
	await _patienter(0.4)
	_verifier(l.en_cours() and l.regard == 0, "vu alors qu'il n'y a personne")
	for m in vie.mobiles:
		if m.sorte == "passant" and m.modele != null:
			# Un passant du côté dégagé, tourné vers le roi.
			var cote: Vector3 = joueur.global_position - (h.curiosite[1] as Vector3)
			cote.y = 0
			m.noeud.global_position = joueur.global_position + cote.normalized() * 1.9
			h._tourner_vers(m.noeud, joueur.global_position)
			break
	await _patienter(1.2)
	_verifier(not l.en_cours() and l.delits == delits + 1 and h.bandeau.text in s.donnees["voiture"]["temoin"], "le témoin ne dit rien (%s, délits %d)" % [h.bandeau.text, l.delits])
	vie.process_mode = Node.PROCESS_MODE_INHERIT
	print("voitures testees")
