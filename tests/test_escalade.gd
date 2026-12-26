extends RefCounted
## Tests du relief et de l'escalade (v36). Appelé par test_auto.gd avec --escalade-seule ; à lancer avec
## « --headless --fixed-fps 60 ». --parties=sol,facades,obstacles,coins,falaises,chute,souffle,interdits,sommets : seulement celles-là.
## --part=0/2 : la première moitié des murs, des obstacles, des coins, des falaises et des sommets.

const Relief := preload("res://scripts/relief.gd")
const Escalade := preload("res://scripts/escalade.gd")

var t: Node             # test_auto.gd
var h: Node             # l'histoire
var joueur: CharacterBody3D
var esc: Escalade


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	joueur = h.joueur
	esc = joueur.escalade
	# Les meubles abandonnés sur les trottoirs changent de place à chaque tournée : il s'en trouve un, parfois, juste au pied du mur.
	h.trouvailles.set_process(false)
	for case in h.trouvailles._cases.keys():
		h.trouvailles._vider(case)
	var parties := {"sol": _sol, "facades": _facades, "obstacles": _obstacles, "coins": _coins, "falaises": _falaises,
		"chute": _chute, "souffle": _souffle, "interdits": _interdits, "sommets": _sommets}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await (parties[nom] as Callable).call()
			print("escalade : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

func _attendre(secondes: float) -> void:
	for f in int(secondes * 60.0):
		await t.get_tree().physics_frame


func _appuyer(action: StringName) -> void:
	Input.action_press(action)
	await t.get_tree().physics_frame
	await t.get_tree().physics_frame
	Input.action_release(action)


## Pose le roi les pieds au sol, tourné vers ce côté.
func _poser(p: Vector3, vers: Vector3) -> void:
	joueur.escalade.lacher()
	joueur.global_position = p
	joueur.velocity = Vector3.ZERO
	joueur.lacet = atan2(-vers.x, -vers.z)
	joueur.corps_visuel.rotation = Vector3(0, joueur.lacet, 0)
	esc.souffle = 100.0
	await _attendre(0.25)


func _au_dessus_du_sol() -> float:
	return joueur.global_position.y - Relief.hauteur(joueur.global_position.x, joueur.global_position.z)


## --nombre=120 : plus de façades que d'habitude ; --graine=7 : d'autres.
func _nombre(defaut: int, nom := "--nombre=") -> int:
	for a in OS.get_cmdline_user_args():
		if a.begins_with(nom):
			return int(a.trim_prefix(nom))
	return defaut


func _part() -> PackedStringArray:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--part="):
			return a.trim_prefix("--part=").split("/")
	return PackedStringArray(["0", "1"])


# --- Les essais -----------------------------------------------------------------------------

## Le sol solide est bien là où les scripts le croient, partout.
func _sol() -> void:
	var espace := joueur.get_world_3d().direct_space_state
	var alea := RandomNumberGenerator.new()
	alea.seed = 11
	var pire := 0.0
	var ou := Vector2.ZERO
	var bas := INF
	var haut := -INF
	for n in 6000:
		var x := alea.randf_range(-788.0, 788.0)
		var z := alea.randf_range(-608.0, 848.0)
		var y: float = Relief.hauteur(x, z)
		bas = minf(bas, y)
		haut = maxf(haut, y)
		var ecart := 9.0
		var q := PhysicsRayQueryParameters3D.create(Vector3(x, y + 6.0, z), Vector3(x, y - 6.0, z), 1)
		for essai in 8:                     # jusqu'au terrain, sous ce qui est posé dessus
			var r := espace.intersect_ray(q)
			if r.is_empty():
				break
			if (r["collider"] as Node).is_in_group("relief"):
				ecart = absf(r["position"].y - y)
				break
			q.exclude = q.exclude + [r["rid"]]
		if ecart > pire:
			pire = ecart
			ou = Vector2(x, z)
	print("sol : de %.1f m à %.1f m, pire écart %.3f m en %s" % [bas, haut, pire, ou])
	t._verifier(pire < 0.05, "sol : %.2f m entre le sol dessiné et le sol solide en %s" % [pire, ou])
	t._verifier(haut - bas > 25.0, "sol : la ville est plate (%.1f m)" % (haut - bas))


## Des façades prises au hasard dans toute la ville : [pied, vers le mur, altitude du toit].
func _tirer(nombre: int) -> Array:
	var prismes: Array = JSON.parse_string(FileAccess.get_file_as_string("res://donnees/angers_centre.json"))["prismes"]
	var alea := RandomNumberGenerator.new()
	alea.seed = _nombre(36, "--graine=")
	var part := _part()
	var l := []
	var n := 0
	while l.size() < nombre / int(part[1]) and n < 6000:
		n += 1
		var p: Array = prismes[alea.randi() % prismes.size()]
		var i := alea.randi()
		if p[0] != "b" or p[9] is Array or float(p[3]) - float(p[2]) < 5.0 or float(p[2]) > 0.5 or float(p[3]) > 34.0:
			continue
		var a: Array = p[4][0]
		i = (i % (a.size() / 2)) * 2
		var u := Vector2(a[i], a[i + 1])
		var v := Vector2(a[(i + 2) % a.size()], a[(i + 3) % a.size()])
		if u.distance_to(v) < 4.0:
			continue
		var d := (v - u).normalized()
		var dehors := Vector3(d.y, 0, -d.x)
		var pied := Vector3((u.x + v.x) * 0.5, 0, (u.y + v.y) * 0.5) + dehors * 0.75
		pied = Relief.au_sol(pied, 0.05)
		if joueur._place_libre(pied) and n % int(part[1]) == int(part[0]):
			l.append([pied, -dehors, float(p[9]) + float(p[3])])
	return l


## Il s'accroche, monte, et finit debout sur le toit.
func _facades() -> void:
	var essais := 0
	var hauts := 0
	var rates := []
	for f in _tirer(_nombre(40)):
		var pied: Vector3 = f[0]
		var toit: float = f[2]
		essais += 1
		await _poser(pied, f[1])
		var quoi: String = esc.chercher().get("geste", "rien")
		var duree := await _grimper(26.0)
		await _attendre(0.3)
		var ici := joueur.global_position
		var bien := ici.y > toit - 0.6
		if OS.get_cmdline_user_args().has("--details"):
			print("  %s : %.1f m en %.1f s, souffle %.0f, fini à %.1f m, sol sous lui %s, pente max %.0f°" % [quoi, toit - pied.y, duree, esc.souffle, ici.y - pied.y, joueur.is_on_floor(), rad_to_deg(joueur.get_floor_angle())])
		hauts += int(bien)
		if not bien:
			rates.append("%s %s vers %s : toit à %.1f m, il est à %.1f m, %s, souffle %.0f, état %d, n %s" % [quoi, pied.snapped(Vector3.ONE * 0.1), (f[1] as Vector3).snapped(Vector3.ONE * 0.01), toit - pied.y, ici.y - pied.y,
				(ici - pied).snapped(Vector3.ONE * 0.1), esc.souffle, esc.etat, esc._n.snapped(Vector3.ONE * 0.01)])
	print("facades : %d toits atteints sur %d" % [hauts, essais])
	for r in rates:
		print("  raté : ", r)
	t._verifier(hauts * 10 >= essais * 9, "escalade : %d toits atteints sur %d" % [hauts, essais])


## Accroché, il fait le tour de la maison : au coin, il passe sur le mur d'à côté.
func _coins() -> void:
	var tournes := 0
	var essais := 0
	var perdus := 0
	for f in _tirer(_nombre(24)):
		await _poser(f[0], f[1])
		if esc.chercher().get("geste", "") != "grimper":
			continue
		essais += 1
		await _appuyer(&"sauter")
		Input.action_press(&"avant")
		await _attendre(1.3)
		Input.action_release(&"avant")
		if esc.etat != Escalade.MUR:
			essais -= 1
			continue
		var cote := &"droite" if essais % 2 == 0 else &"gauche"
		var n: Vector3 = esc._n
		var avant := joueur.global_position
		var loin := 0.0
		var tour := 0.0
		Input.action_press(cote)
		for k in 14 * 60:
			await t.get_tree().physics_frame
			loin += Vector2(joueur.global_position.x - avant.x, joueur.global_position.z - avant.z).length()
			avant = joueur.global_position
			tour = maxf(tour, rad_to_deg(n.angle_to(esc._n)))
			if esc.etat == Escalade.RIEN:
				break
		Input.action_release(cote)
		tournes += int(tour > 50.0)
		perdus += int(esc.etat == Escalade.RIEN and esc.souffle > 1.0)
		if OS.get_cmdline_user_args().has("--details"):
			print("  %s : %.1f m de côté, tourné de %.0f°, état %d, souffle %.0f, à %.1f m du sol" % [(f[0] as Vector3).snapped(Vector3.ONE * 0.1), loin, tour, esc.etat, esc.souffle, _au_dessus_du_sol()])
		esc.lacher()
	print("coins : %d murs, %d coins tournés, %d fois décroché" % [essais, tournes, perdus])
	t._verifier(perdus * 10 <= essais * 2, "coins : décroché %d fois sur %d" % [perdus, essais])
	t._verifier(tournes * 10 >= essais * 2, "coins : %d coins tournés sur %d murs" % [tournes, essais])


## La falaise du château, puis la Roche de Mûrs : du pied jusqu'en haut.
func _falaises() -> void:
	var cas := [["château", Vector3(-262, 0, -72), Vector3(-250, 0, -50), 30.0], ["château", Vector3(-288, 0, -46), Vector3(-270, 0, -20), 30.0],
		["château", Vector3(-310, 0, -4), Vector3(-280, 0, 10), 30.0], ["château", Vector3(-318, 0, 40), Vector3(-280, 0, 50), 30.0]]
	for x in [655, 680, 720, 760, 781, 800, 830]:
		cas.append(["Roche de Mûrs", Vector3(x, 0, 7392), Vector3(x, 0, 7480), 28.0])
	var part := _part()
	var hauts := 0
	var essais := 0
	for k in cas.size():
		if k % int(part[1]) != int(part[0]):
			continue
		var c: Array = cas[k]
		h.principal.secteurs.batir(Relief.au_sol(c[1]), h.principal.secteurs.portee, h.principal.secteurs.portee_loin)
		await t.get_tree().physics_frame
		essais += 1
		await _poser(Relief.au_sol(c[1], 0.05), (c[2] - c[1]).normalized())
		var de := joueur.global_position
		var a := await _ascension(c[2], float(c[3]), 45.0)
		hauts += int(a[0] >= float(c[3]))
		print("  %s %s : de %.1f m à %.1f m en %.0f s, %d prises, souffle %.0f%s" % [c[0], de.snapped(Vector3.ONE * 0.1), de.y, a[0], a[1], a[2], esc.souffle, "" if a[0] >= float(c[3]) else ", RATÉ en %s, état %d, n %s" % [joueur.global_position.snapped(Vector3.ONE * 0.1), esc.etat, esc._n.snapped(Vector3.ONE * 0.01)]])
	print("falaises : %d sur %d" % [hauts, essais])
	t._verifier(hauts * 10 >= essais * 7, "falaises : %d gravies sur %d" % [hauts, essais])


## Du haut d'un toit : on tombe, on se relève, on y laisse un peu d'énergie. Un simple saut ne compte pas.
func _chute() -> void:
	var recu := []
	var note := func(m: float) -> void: recu.append(m)
	esc.tombe.connect(note)
	var place := Relief.au_sol(Vector3(300.5, 0, -80.5))
	await _poser(place + Vector3(0, 0.05, 0), Vector3.FORWARD)
	await _appuyer(&"sauter")
	await _attendre(1.2)
	t._verifier(recu.is_empty(), "chute : un simple saut compte pour une chute")
	var energie: float = h.survie.energie
	joueur.global_position = place + Vector3(0, 14.0, 0)
	joueur.velocity = Vector3.ZERO
	await _attendre(3.0)
	print("chute : ", recu, ", énergie ", energie, " puis ", h.survie.energie)
	t._verifier(recu.size() == 1 and absf(recu[0] - 14.0) < 1.0, "chute de 14 m : %s" % [recu])
	t._verifier(joueur.is_on_floor(), "chute : il n'est pas retombé sur ses pieds")
	t._verifier(h.survie.energie < energie - 1.0 and h.survie.energie > 0.0, "chute : l'énergie passe de %.0f à %.0f" % [energie, h.survie.energie])
	var de := joueur.global_position
	Input.action_press(&"avant")
	await _attendre(0.8)
	Input.action_release(&"avant")
	t._verifier(joueur.global_position.distance_to(de) > 1.0, "chute : il ne peut plus marcher")
	esc.tombe.disconnect(note)


## À bout de souffle, il lâche ; les pieds au sol, le souffle revient.
func _souffle() -> void:
	var f: Array = []
	for g in _tirer(12):
		if float(g[2]) - (g[0] as Vector3).y > 9.0:
			f = g
			break
	await _poser(f[0], f[1])
	t._verifier(esc.propose == "grimper", "souffle : devant un mur, le jeu propose « %s »" % esc.propose)
	await _appuyer(&"sauter")
	Input.action_press(&"avant")
	await _attendre(2.5)
	Input.action_release(&"avant")
	var apres := esc.souffle
	t._verifier(esc.etat == Escalade.MUR and apres < 96.0, "souffle : grimper ne coûte rien (%.0f)" % apres)
	var haut := _au_dessus_du_sol()
	await _attendre(3.0)
	t._verifier(esc.etat == Escalade.MUR and absf(_au_dessus_du_sol() - haut) < 0.05, "souffle : il glisse quand on ne touche à rien (%.2f m)" % (_au_dessus_du_sol() - haut))
	var repos := apres - esc.souffle
	t._verifier(repos > 0.2 and repos < 6.0, "souffle : trois secondes suspendu coûtent %.1f" % repos)
	esc.souffle = 0.8
	await _attendre(2.5)
	t._verifier(esc.etat == Escalade.RIEN and joueur.is_on_floor(), "souffle : à bout de souffle, il ne lâche pas")
	await _attendre(5.0)
	t._verifier(esc.souffle > 99.0, "souffle : au sol, il ne revient pas (%.0f)" % esc.souffle)
	# Lâcher prise, puis se rattraper au même mur.
	await _poser(f[0], f[1])
	await _appuyer(&"sauter")
	Input.action_press(&"avant")
	await _attendre(1.5)
	Input.action_release(&"avant")
	t._verifier(esc.propose == "lâcher", "souffle : accroché, le jeu propose « %s »" % esc.propose)
	await _appuyer(&"sauter")
	t._verifier(esc.etat == Escalade.RIEN, "souffle : « Sauter » ne fait pas lâcher")
	await _attendre(1.5)
	t._verifier(joueur.is_on_floor(), "souffle : il reste en l'air après avoir lâché")
	print("souffle : %.0f après 2,5 s de montée, %.1f pour trois secondes suspendu" % [apres, repos])


## Ni les gens, ni les murs invisibles du bord de la carte, ni les salles. Accroché, on ne parle ni ne frappe.
func _interdits() -> void:
	# Les gens.
	for qui in ["pixel"]:
		var n: Node3D = h.pnj[qui]
		await _poser(Relief.au_sol(n.global_position + Vector3(0.85, 0, 0), 0.05), Vector3.LEFT)
		t._verifier(esc.chercher().is_empty(), "interdits : on grimpe sur %s" % qui)
	# Le bord de la carte.
	var devant := 0
	for k in 40:
		var p := Vector3(-786.0, 0, -560.0 + k * 34.0)
		if not joueur._place_libre(Relief.au_sol(p, 0.05)):
			continue
		await _poser(Relief.au_sol(p, 0.05), Vector3.LEFT)
		Input.action_press(&"avant")
		await _attendre(0.9)
		Input.action_release(&"avant")
		var r := esc.rayon(joueur.global_position + Vector3(0, 1.2, 0), joueur.global_position + Vector3(-1.0, 1.2, 0))
		if not r.is_empty() and (r["collider"] as Node).is_in_group("insaisissable"):
			devant += 1
			t._verifier(esc.chercher().is_empty(), "interdits : on grimpe le bord de la carte en %s" % joueur.global_position)
	print("interdits : %d fois devant le mur invisible" % devant)
	t._verifier(devant >= 3, "interdits : le bord de la carte n'a pas été essayé (%d)" % devant)
	# Accroché à une façade : ni dialogue, ni coup.
	var f: Array = _tirer(4)[0]
	await _poser(f[0], f[1])
	await _appuyer(&"sauter")
	Input.action_press(&"avant")
	await _attendre(1.2)
	Input.action_release(&"avant")
	await _attendre(0.2)
	t._verifier(esc.etat == Escalade.MUR, "interdits : il n'est pas accroché")
	t._verifier(h.survie.equipement.empechement() != "", "interdits : accroché, il peut encore frapper")
	t._verifier(String(h._action) == "", "interdits : accroché, le jeu propose « %s »" % h._action)
	# Une salle : il lâche, et on n'y grimpe pas.
	h.interieurs.entrer_direct("logis")
	await _attendre(1.0)
	t._verifier(not Relief.dehors(joueur.global_position), "interdits : il n'est pas entré")
	t._verifier(esc.etat == Escalade.RIEN and not joueur._forme.disabled, "interdits : encore accroché dans la salle")
	for k in 8:
		joueur.corps_visuel.rotation.y = k * TAU / 8.0
		Input.action_press(&"avant")
		joueur.lacet = k * TAU / 8.0
		await _attendre(1.0)
		Input.action_release(&"avant")
		t._verifier(esc.chercher().is_empty(), "interdits : on grimpe dans une salle")
	h.interieurs.sortir_direct(true)
	await _attendre(1.0)


## Pousse sur « Sauter » puis avance, jusqu'à ce qu'il ait fini de grimper.
func _grimper(au_plus: float) -> float:
	await _appuyer(&"sauter")
	Input.action_press(&"avant")
	var duree := 0.0
	while duree < au_plus and (esc.actif() or duree < 0.5):
		await t.get_tree().physics_frame
		duree += 1.0 / 60.0
	Input.action_release(&"avant")
	return duree


## Murets, haies, parapets, puis voitures garées et mobilier : il passe par-dessus, ou finit debout dessus.
func _obstacles() -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://donnees/angers_centre.json"))
	var alea := RandomNumberGenerator.new()
	alea.seed = _nombre(36, "--graine=")
	var part := _part()
	var cas := []                       # [quoi, pied, direction du mur, hauteur]
	var n := 0
	while cas.size() < _nombre(60) and n < 20000:
		n += 1
		var p: Array = d["prismes"][alea.randi() % (d["prismes"] as Array).size()]
		var i := alea.randi()
		if p[0] != "b" or not p[9] is Array or float(p[3]) < 0.5 or float(p[3]) > 3.2:
			continue
		var a: Array = p[4][0]
		i = (i % (a.size() / 2)) * 2
		var u := Vector2(a[i], a[i + 1])
		var v := Vector2(a[(i + 2) % a.size()], a[(i + 3) % a.size()])
		if u.distance_to(v) < 1.6:
			continue
		var dehors := Vector3((v - u).y, 0, -(v - u).x).normalized()
		cas.append(["mur de %.1f m" % float(p[3]), Vector3((u.x + v.x) * 0.5, 0, (u.y + v.y) * 0.5) + dehors * 0.75, -dehors, float(p[3])])
	for quoi in ["voiture_garee", "banc", "boite_lettres", "abribus", "distributeur", "statue", "arbre", "lampadaire", "feu", "poteau_tram"]:
		var liste: Array = d["arbres"] if quoi == "arbre" else d["objets"][quoi]
		for k in 5:
			var o: Array = liste[alea.randi() % liste.size()]
			var cap := alea.randf() * TAU
			var dir := Vector3(sin(cap), 0, cos(cap))
			cas.append([quoi, Vector3(o[0], 0, o[1]) - dir * 2.6, dir, 1.0])
	var essais := 0
	var passes := 0
	for k in cas.size():
		if k % int(part[1]) != int(part[0]):
			continue
		var c: Array = cas[k]
		var pied := Relief.au_sol(c[1], 0.05)
		if not joueur._place_libre(pied):
			continue
		var dir: Vector3 = c[2]
		await _poser(pied, dir)
		if not String(c[0]).begins_with("mur"):       # il marche jusqu'à l'objet
			Input.action_press(&"avant")
			for f in 90:
				await t.get_tree().physics_frame
				if not esc.chercher().is_empty():
					break
			Input.action_release(&"avant")
		var geste: String = esc.chercher().get("geste", "rien")
		if geste == "rien" and not String(c[0]).begins_with("mur"):
			continue                                  # passé à côté
		essais += 1
		var de := joueur.global_position
		var duree := await _grimper(12.0)
		await _attendre(0.25)
		var ici := joueur.global_position
		var bien := esc.etat == Escalade.RIEN and (ici.y > de.y + float(c[3]) - 0.45 or (ici - de).dot(dir) > 0.95)
		passes += int(bien)
		if not bien or OS.get_cmdline_user_args().has("--details"):
			print("  %s%s, %s en %s vers %s : %.1f s, déplacé de %s, état %d, souffle %.0f" % ["" if bien else "raté : ", c[0], geste, de.snapped(Vector3.ONE * 0.1), dir.snapped(Vector3.ONE * 0.01), duree, (ici - de).snapped(Vector3.ONE * 0.1), esc.etat, esc.souffle])
	print("obstacles : %d passés sur %d" % [passes, essais])
	t._verifier(passes * 10 >= essais * 8, "obstacles : %d passés sur %d" % [passes, essais])


## Monte vers ce point comme le ferait un joueur : il pousse le joystick, appuie quand le jeu dit « Grimper »
## et reprend son souffle quand il est debout. Rend [altitude atteinte, durée, prises].
func _ascension(vers: Vector3, haut: float, au_plus: float) -> Array:
	var duree := 0.0
	var prises := 0
	var top := joueur.global_position.y
	while duree < au_plus and joueur.global_position.y < haut:
		var ici := joueur.global_position
		if esc.etat == Escalade.RIEN:
			joueur.lacet = lerp_angle(joueur.lacet, atan2(ici.x - vers.x, ici.z - vers.z), 0.2)
		var repos: bool = esc.etat == Escalade.RIEN and esc.pose() and esc.souffle < esc.capacite - 1.0
		if repos:
			Input.action_release(&"avant")
		else:
			Input.action_press(&"avant")
			if esc.etat == Escalade.RIEN and esc.propose == "grimper" and esc.pose() and int(duree * 60.0) % 20 == 0:
				prises += 1
				Input.action_press(&"sauter")
				await t.get_tree().physics_frame
				await t.get_tree().physics_frame
				Input.action_release(&"sauter")
		await t.get_tree().physics_frame
		duree += 1.0 / 60.0
		top = maxf(top, joueur.global_position.y)
	Input.action_release(&"avant")
	return [top, duree, prises]


## Par où commencer, quand la rue la plus proche n'est pas la bonne : l'aile de la gare, sans marquise, le
## côté de la ville pour les remparts, et le pied d'une des deux tours de la cathédrale.
const DEPARTS := {"La gare Saint-Laud": Vector2(5, 640), "Les remparts du château": Vector2(-200, 110), "Les flèches de la cathédrale": Vector2(75, -50)}
const VERS := {"Les remparts du château": Vector2(-223, 122), "Les flèches de la cathédrale": Vector2(59, -43)}


## Les dix sommets, à la force des bras, dans l'ordre du livre et avec le souffle qu'on a à ce moment-là.
func _sommets() -> void:
	var som: Node = h.sommets
	await _attendre(1.2)
	var noms: Array = som.liste().keys()
	t._verifier(noms.size() == 10, "sommets : %d dans la liste" % noms.size())
	var part := _part()
	for k in noms.size():
		if k % int(part[1]) != int(part[0]):
			continue
		var nom: String = noms[k]
		var s: Dictionary = som.liste()[nom]
		for i in noms.size():
			if i < k:
				h.faits["sommets." + noms[i]] = true
			else:
				h.faits.erase("sommets." + noms[i])
		var c := Relief.au_sol(Vector3(s["ou"][0], 0, s["ou"][1]))
		h.principal.secteurs.batir(c, h.principal.secteurs.portee, h.principal.secteurs.portee_loin)
		await _attendre(0.4)
		t._verifier(absf(esc.capacite - 100.0 - 8.0 * k) < 0.1, "sommets : %d gravis, souffle de %.0f" % [k, esc.capacite])
		# Les départs possibles : dans la rue, au plus près, de trois côtés.
		var departs := []
		if DEPARTS.has(nom):
			departs.append(Relief.au_sol(Vector3(DEPARTS[nom].x, 0, DEPARTS[nom].y), 0.05))
		if VERS.has(nom):
			c = Relief.au_sol(Vector3(VERS[nom].x, 0, VERS[nom].y))
		var r := 3.0
		while r < float(s["rayon"]) + 60.0 and departs.size() < 4:
			for i in 24:
				var d := Vector3(cos(i * TAU / 24.0), 0, sin(i * TAU / 24.0))
				var p := Relief.au_sol(c + d * r, 0.05)
				if departs.size() < 4 and joueur._place_libre(p) and departs.all(func(q: Vector3) -> bool: return q.distance_to(p) > r * 0.9):
					departs.append(p)
			r += 1.5
		var recit := []
		for p in departs:
			await _poser(p, (c - p).normalized())
			esc.souffle = esc.capacite
			var a := await _ascension(c, float(s["haut"]), 50.0)
			recit.append("%s → %.1f m en %.0f s (%d prises)" % [p.snapped(Vector3.ONE * 0.1), a[0], a[1], a[2]])
			if a[0] >= float(s["haut"]):
				for f in 180:
					await t.get_tree().physics_frame
					if som.atteint(nom):
						break
				break
		var bien: bool = som.atteint(nom)
		print("  %s (%.1f m) : %s%s" % [nom, float(s["haut"]), ", puis ".join(recit), "" if bien else ", RATÉ en %s, état %d, souffle %.0f" % [joueur.global_position.snapped(Vector3.ONE * 0.1), esc.etat, esc.souffle]])
		t._verifier(bien, "sommets : %s ne se gravit pas" % nom)
		t._verifier(not bien or esc.capacite > 107.0 + 8.0 * k, "sommets : %s ne donne pas de souffle" % nom)
		esc.lacher()
	# Le livre les compte, et le couvreur paie.
	if int(part[0]) == 0:
		for i in noms.size():
			h.faits["sommets." + noms[i]] = true
		h.faits.erase("sommets." + noms[0])
		h.drapeaux.erase("sommets_finis")
		var lu: String = await t.lire_le_livre("quetes", "sommets")
		t._verifier(lu.contains("9 / 10") and lu.contains("Encore 1") and lu.contains(noms[0]), "sommets : le livre ne les compte pas")
		var bourse: int = h.survie.argent
		som._gravir(noms[0])
		t._verifier(h.survie.argent == bourse + int(som.fiche["prime"]), "sommets : pas de prime")
		t._verifier((await t.lire_le_livre("quetes", "sommets")).contains("10 / 10"), "sommets : le livre n'en compte pas dix")
