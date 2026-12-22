extends RefCounted
## Test de l'image et de l'interface (v38) : le menu « Réglages », le mode photo, la pluie, les cases de manga et les
## signes, les visages et les gestes, les décors de quête, la caméra et le Tram Z.
## Appelé par test_auto.gd avec --image-seule (à lancer avec « --headless --fixed-fps 60 »).
## --parties=donnees,reglages,camera,photo,pluie,cases,effets,decors,tramz : seulement celles-là.

const Qualite := preload("res://scripts/qualite.gd")
const Perso := preload("res://scripts/personnage.gd")
const Effets := preload("res://scripts/effets.gd")
const Relief := preload("res://scripts/relief.gd")
const DecorsQuetes := preload("res://scripts/decors_quetes.gd")
const Photo := preload("res://scripts/photo.gd")

var t: Node             # test_auto.gd
var h: Node             # l'histoire
var p: Node3D           # principal
var joueur: CharacterBody3D


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	p = t.principal
	joueur = h.joueur
	# Rien de ce qu'on change ici ne doit rester dans les réglages de celui qui lance les essais.
	var garde := [Qualite.niveau, Qualite.choix.duplicate(), Qualite.confort.duplicate(), Qualite.camera.duplicate()]
	var fichier := FileAccess.get_file_as_bytes(Qualite.FICHIER) if FileAccess.file_exists(Qualite.FICHIER) else PackedByteArray()
	var parties := {"donnees": _donnees, "reglages": _reglages, "camera": _camera, "photo": _photo, "pluie": _pluie, "cases": _cases, "effets": _effets,
		"decors": _decors, "tramz": _tramz}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await (parties[nom] as Callable).call()
			print("image : %s teste" % nom)
	Qualite.niveau = garde[0]
	Qualite.choix = garde[1]
	Qualite.confort = garde[2]
	Qualite.camera = garde[3]
	if fichier.is_empty():
		DirAccess.remove_absolute(ProjectSettings.globalize_path(Qualite.FICHIER))
	else:
		FileAccess.open(Qualite.FICHIER, FileAccess.WRITE).store_buffer(fichier)


func _attendre(secondes: float) -> void:
	for f in int(ceilf(secondes * 60.0)):
		await t.get_tree().physics_frame


## Quand le jeu est en pause, seules les images passent.
func _images(n: int) -> void:
	for f in n:
		await t.get_tree().process_frame


## Chaque mine, chaque geste et chaque case écrits dans les données existent chez celui qui parle.
func _donnees() -> void:
	var qui_est := {}
	for id in h.donnees["pnj"]:
		qui_est[String(h.donnees["pnj"][id].get("nom", id))] = h.pnj.get(id)
	var modeles := {}
	var cases := 0
	for d in h.donnees["dialogues"]:
		for n in (h.donnees["dialogues"][d]["noeuds"] as Dictionary).values():
			var ou := "%s : « %s »" % [d, String(n.get("texte", "")).left(40)]
			if n.has("humeur"):
				t._verifier(Perso.HUMEURS.has(n["humeur"]), "%s, mine inconnue : %s" % [ou, n["humeur"]])
			if n.has("case"):
				cases += 1
				t._verifier(String(n["case"]).length() <= 16, "%s, case trop longue : %s" % [ou, n["case"]])
			if n.has("geste"):
				var acteurs: Array = Perso.parleurs(String(n["qui"]))
				if acteurs.is_empty() and qui_est.get(n["qui"]):
					acteurs = [qui_est[n["qui"]]]
				for m in acteurs:
					var anim := Perso.lecteur(m)
					modeles[n["qui"]] = true
					t._verifier(anim != null and anim.has_animation(n["geste"]), "%s, %s ne sait pas faire « %s »" % [ou, n["qui"], n["geste"]])
	t._verifier(cases >= 15, "seulement %d cases de manga" % cases)
	t._verifier(modeles.size() >= 6, "seulement %d personnages font un geste" % modeles.size())
	for pose in Photo.POSES:
		t._verifier(pose[0] == "" or Perso.lecteur(joueur.corps_visuel).has_animation(pose[0]), "le roi ne sait pas prendre la pose « %s »" % pose[1])


## Ouvrir, feuilleter, changer à chaud, demander à rebâtir, se raviser, fermer.
func _reglages() -> void:
	var o: CanvasLayer = p.options
	t._verifier(o != null and not o.ouvert, "pas de menu « Réglages »")
	o.ouvrir()
	await _images(3)
	t._verifier(o.ouvert and t.get_tree().paused, "le jeu continue derrière les réglages")
	for page in o.PAGES:
		o.montrer(page)
		await _images(2)
		t._verifier(o._liste.get_child_count() > 0, "réglages : la page « %s » est vide" % o.PAGES[page])
		t._verifier(t.get_viewport().get_visible_rect().encloses(Rect2(o._panneau.global_position, o._panneau.size)), "réglages : « %s » déborde (%s)" % [o.PAGES[page], o._panneau.size])
	# À chaud : la finesse et les ombres changent sans rien rebâtir.
	Qualite.choisir("finesse", 3)
	p.regler_image()
	o._changer("finesse", -1)
	t._verifier(is_equal_approx(t.get_viewport().scaling_3d_scale, 0.8), "la finesse de l'image ne change pas (%s)" % t.get_viewport().scaling_3d_scale)
	t._verifier(o._note.text == "" and o._a_rebatir.is_empty(), "la finesse demande de rebâtir la ville")
	o._changer("finesse", 1)
	Qualite.choisir("ombres", 1)
	o._changer("ombres", -1)
	t._verifier(not p.soleil.shadow_enabled, "les ombres ne s'éteignent pas")
	o._changer("ombres", 1)
	t._verifier(p.soleil.shadow_enabled, "les ombres ne se rallument pas")
	# À froid : la ville se rebâtira, sauf si l'on se ravise.
	var foule := Qualite.rang("foule")
	var sens := 1 if foule < 3 else -1
	o._changer("foule", sens)
	t._verifier(o._note.text != "" and Qualite.rang("foule") == foule + sens, "changer la foule n'annonce pas que la ville sera rebâtie")
	o._changer("foule", -sens)
	t._verifier(o._note.text == "" and o._a_rebatir.is_empty() and Qualite.rang("foule") == foule, "revenu où l'on était, la ville se rebâtirait quand même")
	# Un choix reste écrit, et le niveau suivant l'oublie.
	Qualite.choisir("traits", 0)
	var cfg := ConfigFile.new()
	t._verifier(cfg.load(Qualite.FICHIER) == OK and int(cfg.get_value("options", "traits", -1)) == 0, "un choix ne s'enregistre pas")
	t._verifier(is_zero_approx(float(Qualite.reglages()["trait"])), "« Traits d'encre : aucun » n'enlève rien")
	var niveau := Qualite.actuel()
	Qualite.prendre_niveau(niveau)
	t._verifier(Qualite.choix.is_empty(), "un autre niveau garde les options d'avant")
	p.regler_image()
	# Le confort : les noms et les repères s'en vont.
	for cle in Qualite.CONFORT:
		var avant := Qualite.option(cle)
		Qualite.basculer(cle)
		p.confort_change(cle)
		t._verifier(Qualite.option(cle) != avant, "le choix « %s » ne change pas" % Qualite.CONFORT[cle]["nom"])
		Qualite.basculer(cle)
		p.confort_change(cle)
	o.fermer()
	await _images(2)
	t._verifier(not o.ouvert and not t.get_tree().paused, "le jeu ne repart pas après les réglages")


## La distance et l'épaule choisies se voient sur la caméra.
func _camera() -> void:
	joueur.global_position = Relief.au_sol(Vector3(300.5, 0, -80.5), 0.1)
	var loins := []
	for distance in [2.5, 5.5]:
		Qualite.camera["distance"] = distance
		joueur.regler_camera()
		await _attendre(1.2)
		loins.append(joueur.camera.global_position.distance_to(joueur.global_position + Vector3(0, 1.5, 0)))
	t._verifier(loins[1] > loins[0] + 1.5, "la distance de la caméra ne change rien (%.1f m puis %.1f m)" % [loins[0], loins[1]])
	var ecarts := []
	for epaule in [-1, 1]:
		Qualite.camera["epaule"] = epaule
		joueur.regler_camera()
		await _attendre(1.2)
		ecarts.append(joueur.camera.get_camera_transform().affine_inverse() * (joueur.global_position + Vector3(0, 1.5, 0)))
	t._verifier((ecarts[0] as Vector3).x > (ecarts[1] as Vector3).x + 0.3, "l'épaule ne change rien (%.2f puis %.2f)" % [ecarts[0].x, ecarts[1].x])
	Qualite.camera = {"distance": 4.5, "epaule": 0}
	joueur.regler_camera()
	await _attendre(0.5)


func _photo() -> void:
	var f: CanvasLayer = p.photo
	joueur.global_position = Relief.au_sol(Vector3(300.5, 0, -80.5), 0.1)
	await _attendre(0.5)
	var avant := t.get_viewport().get_camera_3d()
	f.entrer()
	await _images(3)
	t._verifier(f.actif and t.get_tree().paused, "le mode photo n'arrête pas le temps")
	t._verifier(not h.couche.visible and not h.survie.visible, "le mode photo laisse l'interface à l'écran")
	t._verifier(t.get_viewport().get_visible_rect().encloses(Rect2(f._barre.global_position, f._barre.size)), "le menu du mode photo déborde (%s)" % f._barre.size)
	p.options.ouvrir()
	t._verifier(not p.options.ouvert, "les réglages s'ouvrent par-dessus le mode photo")
	var ici: Vector3 = f._camera.global_position
	f.avancer(Vector3(0, 0, -1.0))
	t._verifier(f._camera.global_position.distance_to(ici) > 0.5, "la caméra du mode photo ne bouge pas")
	f.avancer(Vector3(0, -30.0, 0))
	t._verifier(f._camera.global_position.y > Relief.hauteur(f._camera.global_position.x, f._camera.global_position.z), "la caméra du mode photo passe sous la rue")
	f.avancer(Vector3(0, 90.0, 0))
	t._verifier(f._camera.global_position.distance_to(joueur.global_position) < Photo.LOIN + 3.0, "la caméra du mode photo s'enfuit")
	for k in Photo.POSES.size():
		f._changer("pose", 1)
	t._verifier(f.pose == 0, "les poses ne font pas le tour")
	f._changer("focale", 1)
	f._changer("penche", 1)
	t._verifier(f._valeurs["penche"].text == "5°" and f._valeurs["focale"].text == "24 mm", "le mode photo n'écrit pas ses réglages (%s, %s)" % [f._valeurs["penche"].text, f._valeurs["focale"].text])
	f._montrer_le_roi()
	t._verifier(not joueur.corps_visuel.visible, "« Avec ou sans le roi » ne cache pas le roi")
	var ou: String = Photo.ranger(Image.create_empty(8, 8, false, Image.FORMAT_RGB8))
	t._verifier(ou != "" and FileAccess.file_exists(ou), "la photo ne s'enregistre pas")
	if ou != "":
		DirAccess.remove_absolute(ou)
	f.quitter()
	await _images(3)
	t._verifier(not t.get_tree().paused and h.couche.visible and joueur.corps_visuel.visible, "le mode photo ne rend pas tout comme avant")
	t._verifier(t.get_viewport().get_camera_3d() == avant, "la caméra du jeu ne revient pas")


## Le jour, l'heure dorée, la nuit, avec ou sans pluie ; sous la pluie, les parapluies sortent, et ils rentrent quand elle s'arrête.
func _pluie() -> void:
	var noms := {}
	var vie: Node = p.get_node("Vie")
	for k in p.AMBIANCES.size():
		p.ambiance_suivante()
		await _attendre(0.2)
		noms[p.nom_ambiance()] = true
		t._verifier(p.averse.visible == p.pluie, "%s : la pluie ne suit pas" % p.nom_ambiance())
		var ouverts: int = vie.mobiles.filter(func(m: Object) -> bool: return m.modele != null and m.modele.has_meta("parapluie")).size()
		t._verifier((ouverts > 0) == p.pluie, "%s : %d parapluies ouverts" % [p.nom_ambiance(), ouverts])
	t._verifier(noms.size() == p.AMBIANCES.size() and p.ambiance == 0 and not p.pluie, "les heures ne font pas le tour (%s)" % ", ".join(noms.keys()))
	t._verifier(vie.mobiles.size() > 0, "plus personne en ville après la pluie")


## Une case s'ouvre, se ferme seule, et ne s'ouvre pas quand on n'en veut pas.
func _cases() -> void:
	for d in h.donnees["dialogues"]:
		for n in (h.donnees["dialogues"][d]["noeuds"] as Dictionary).values():
			if n.has("case"):
				var fiches: Array = Perso.parleurs(String(n["qui"])).filter(func(m: Node3D) -> bool: return m.has_meta("fiche"))
				if fiches.is_empty():
					continue
				h._mettre_en_case(String(n["qui"]), n)
				await _images(2)
				t._verifier(h.case.visible and h.case._mot.text == n["case"], "la case « %s » ne s'ouvre pas" % n["case"])
	await _attendre(2.8)
	t._verifier(not h.case.visible, "la dernière case reste à l'écran")
	Qualite.regler_confort("cases", false)
	h.case.montrer("clovis", "YO !", "joie", "saluer")
	t._verifier(not h.case.visible, "une case s'ouvre alors qu'on n'en veut pas")
	Qualite.regler_confort("cases", true)


## Signes, auras, contrat et sceau : tout se pose, puis tout s'en va, avec et sans les effets.
func _effets() -> void:
	var clovis: Node3D = h.pnj["clovis"]
	joueur.global_position = clovis.global_position + Vector3(1.6, 0.1, 0)
	await _attendre(0.3)
	for oui in [true, false]:
		Qualite.regler_confort("effets", oui)
		var avant := t.get_tree().get_node_count()
		for nom in Effets.RANGS:
			Effets.signe(clovis, nom, 0.3)
		h._cadrer(clovis, 1.6)
		h._montrer_le_contrat(true)
		await _attendre(0.6)
		t._verifier(is_instance_valid(h._contrat) and h._contrat.is_inside_tree(), "le contrat ne se montre pas")
		h._montrer_le_contrat(false)
		Effets.sceau(h, clovis.global_position + Vector3(0, 1.2, 0))
		await _attendre(4.0)
		t._verifier(not is_instance_valid(h._contrat), "le contrat reste en l'air")
		var restes := t.get_tree().get_node_count() - avant
		t._verifier(restes < 12, "les effets laissent %d nœuds derrière eux" % restes)
	Qualite.regler_confort("effets", true)
	joueur.camera.make_current()


## Le guichet et le studio : bien solides, et l'on peut se tenir partout où une quête envoie.
func _decors() -> void:
	for nom in ["Guichet_BAP", "Studio_Clovis"]:
		t._verifier(h.has_node(nom), "pas de décor « %s »" % nom)
	var espace := joueur.get_world_3d().direct_space_state
	var forme := CapsuleShape3D.new()
	forme.radius = 0.28
	forme.height = 1.6
	var cles := ["bap", "imprimante", "pile_1", "pile_2", "pile_3", "clovis", "anneau", "camera_clovis", "pub_1", "pub_2", "pub_3"]
	for cle in cles:
		t._verifier(h.lieux.has(cle), "le lieu « %s » a disparu" % cle)
		if not h.lieux.has(cle):
			continue
		var q := PhysicsShapeQueryParameters3D.new()
		q.shape = forme
		q.transform.origin = (h.lieux[cle] as Vector3) + Vector3(0, 1.15, 0)
		q.collision_mask = 1
		var genes := espace.intersect_shape(q, 1).map(func(r: Dictionary) -> String: return String((r["collider"] as Node).get_path()).right(60))
		t._verifier(genes.is_empty(), "on ne tient pas debout devant « %s » : %s" % [cle, genes])
	# On fonce dans le comptoir, puis dans l'estrade et l'imprimante : rien ne se traverse.
	var g: Node3D = h.get_node("Guichet_BAP")
	for but in [Vector3(0, 0, -0.02), DecorsQuetes.IMPRIMANTE, DecorsQuetes.PILES[0][0]]:
		var ici: Vector3 = g.global_transform * (but + Vector3(0, 0, 1.6))
		var loin: Vector3 = g.global_transform * (but + Vector3(0, 0, -1.6))
		var rayon := PhysicsRayQueryParameters3D.create(ici + Vector3(0, 0.6, 0), loin + Vector3(0, 0.6, 0), 1)
		t._verifier(not espace.intersect_ray(rayon).is_empty(), "guichet : on passe à travers %s" % but)


## La nuit, la rame se tisse, passe devant le roi, l'étonne une fois, et s'en va sans rien laisser.
func _tramz() -> void:
	var z: Node3D = p.get_node("TramZ")
	joueur.global_position = Relief.au_sol(Vector3(300, 0, -64), 0.1)
	await _attendre(0.4)
	t._verifier(not z.en_route, "le Tram Z roule en plein jour")
	p.ambiance = 2
	p._appliquer_ambiance()
	h.drapeaux.erase("tram_z_vu")
	var parti := false
	for k in 40:          # une vraie rame peut occuper les rails
		if z.partir():
			parti = true
			break
		await _attendre(2.0)
	t._verifier(parti, "le Tram Z ne trouve jamais de rails libres")
	var pres := INF
	var fini := false
	for f in 60 * 60:
		await t.get_tree().physics_frame
		if not z.en_route:
			fini = true
			break
		pres = minf(pres, z._voitures[0].global_position.distance_to(joueur.global_position))
	t._verifier(fini and not z.visible, "le Tram Z ne s'en va pas")
	t._verifier(pres < 45.0 and h.drapeaux.has("tram_z_vu"), "le Tram Z passe au loin (%.0f m), ou le roi n'en dit rien" % pres)
	p.ambiance = 0
	p._appliquer_ambiance()
	await _attendre(0.3)
	t._verifier(not z.en_route, "le Tram Z roule en plein jour")
