extends RefCounted
## Test du téléphone (v32) : tout le jeu au doigt, avec de vrais InputEventScreenTouch envoyés
## aux coordonnées des boutons. Jusqu'à la v31, les dialogues n'écoutaient que la souris et le
## clavier : sur un téléphone, on restait bloqué à la première réplique.
## Appelé par test_auto.gd avec --tactile-seul (à lancer avec « --headless --fixed-fps 60 »).
## --parties=boutons,marcher,grimper,parler,panneaux,combat,menu,epreuve,bus,controle,taxi,peche,cheval,retour : seulement celles-là.

const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Relief := preload("res://scripts/relief.gd")
const Peche := preload("res://scripts/peche.gd")

var t: Node             # test_auto.gd
var h: Node             # l'histoire
var s: CanvasLayer      # la survie
var d: CanvasLayer      # les commandes tactiles
var joueur: CharacterBody3D


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	d = h.doigts
	joueur = h.joueur
	t._verifier(d != null, "pas de commandes tactiles")
	if d == null:
		return
	h.drapeaux["guet_explique"] = true
	t.get_window().size = Vector2i(1560, 720)      # un téléphone, couché
	var parties := {"boutons": _place_des_boutons, "marcher": _marcher, "grimper": _grimper, "parler": _parler, "panneaux": _panneaux, "combat": _combat,
		"menu": _menu, "epreuve": _epreuve, "bus": _bus, "controle": _controle, "taxi": _taxi, "peche": _peche, "cheval": _cheval, "retour": _retour}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await _attendre(0.2)
			await (parties[nom] as Callable).call()
			print("tactile : %s teste" % nom)


# --- Les doigts -----------------------------------------------------------------------------

func _attendre(secondes: float) -> void:
	for f in int(ceilf(secondes * 60.0)):
		await t.get_tree().physics_frame


func _poser(doigt: int, ou: Vector2) -> void:
	_toucher(doigt, ou, true)


func _lever(doigt: int, ou: Vector2) -> void:
	_toucher(doigt, ou, false)


func _toucher(doigt: int, ou: Vector2, pose: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = doigt
	e.position = t.get_viewport().get_screen_transform() * ou
	e.pressed = pose
	Input.parse_input_event(e)


func _glisser(doigt: int, de: Vector2, a: Vector2, images := 6) -> void:
	for i in images:
		var e := InputEventScreenDrag.new()
		e.index = doigt
		e.position = t.get_viewport().get_screen_transform() * de.lerp(a, (i + 1.0) / images)
		e.relative = (a - de) / images
		Input.parse_input_event(e)
		await t.get_tree().physics_frame


func _appuyer(ou: Vector2, doigt := 0) -> void:
	_poser(doigt, ou)
	await _attendre(0.07)
	_lever(doigt, ou)
	await _attendre(0.07)


func _milieu(b: Control) -> Vector2:
	return b.get_global_transform_with_canvas() * (b.size / 2.0)


func _place(b: Control) -> Rect2:
	return Rect2(b.get_global_transform_with_canvas().origin, b.size)


## Les boutons que le joueur a sous les yeux.
func _boutons() -> Array:
	return t.get_tree().root.find_children("*", "BaseButton", true, false).filter(func(b: Control) -> bool:
		return b.is_visible_in_tree())


## Ce qui est écrit sur un bouton : son texte, le nom d'un signet, ou la première ligne d'un carton.
func _ecrit(b: Control) -> String:
	if b is Button and b.text != "":
		return b.text
	if b.get("_mot") is String:
		return b.get("_mot")
	var lignes := b.find_children("*", "Label", true, false)
	return lignes[0].text if not lignes.is_empty() else b.tooltip_text


func _bouton(debut: String) -> BaseButton:
	for b in _boutons():
		if _ecrit(b).begins_with(debut):
			return b
	return null


## Touche le bouton dont le texte commence ainsi ; dit s'il existait.
func _toucher_bouton(debut: String, doigt := 0) -> bool:
	var b := _bouton(debut)
	t._verifier(b != null, "téléphone : pas de bouton « %s »" % debut)
	if b == null:
		return false
	await _appuyer(_milieu(b), doigt)
	return true


# --- Les essais -----------------------------------------------------------------------------

## Sur tous les écrans, du téléphone long à la tablette : chaque bouton entier à l'écran, assez
## grand pour un pouce, et aucun sur un autre.
func _place_des_boutons() -> void:
	var avant := t.get_window().size
	joueur.global_position = (h.pnj["pixel"] as Node3D).global_position + Vector3(1.6, 0.1, 0)
	for taille in [Vector2i(1280, 720), Vector2i(1600, 720), Vector2i(1680, 720), Vector2i(1024, 768)]:
		t.get_window().size = taille
		await _attendre(0.3)
		var ecran := t.get_viewport().get_visible_rect()
		for garde in [false, true]:
			if s.bagarre.en_garde != garde:
				s.bagarre.basculer_garde()
			await _attendre(0.8)
			var vus := _boutons()
			t._verifier(vus.size() >= 6, "téléphone %s : %d boutons seulement" % [taille, vus.size()])
			for i in vus.size():
				var r := _place(vus[i])
				t._verifier(ecran.encloses(r), "téléphone %s : « %s » sort de l'écran (%s)" % [taille, vus[i].text, r])
				t._verifier(r.size.y >= 60.0, "téléphone %s : « %s » est trop petit" % [taille, vus[i].text])
				for k in i:
					t._verifier(not r.grow(-2).intersects(_place(vus[k])), "téléphone %s : « %s » et « %s » se chevauchent" % [taille, vus[i].text, vus[k].text])
		s.bagarre.basculer_garde()
		await _attendre(0.8)
		# Un trou de caméra de chaque côté : rien dessous, et le bandeau reste entre les commandes.
		d._prochaine_mesure = 1 << 40
		d.ecarter(Vector2(62, 62))
		await _attendre(0.1)
		var libre := ecran.grow_individual(-62, 0, -62, 0)
		for b in _boutons() + [s._etat, h.panneau_objectif, h.bandeau]:
			t._verifier(libre.encloses(_place(b)), "téléphone %s : %s sous le trou de la caméra (%s)" % [taille, b, _place(b)])
		for b in _boutons() + [d._fond]:
			t._verifier(not _place(h.bandeau).intersects(_place(b)), "téléphone %s : le bandeau %s passe sur « %s » %s" % [taille, _place(h.bandeau), b.get("text"), _place(b)])
		d.ecarter(Vector2.ZERO)
		d._prochaine_mesure = 0
	t.get_window().size = avant
	await _attendre(0.8)


func _marcher() -> void:
	joueur.global_position = Relief.au_sol(Vector3(300.5, 0, -80.5), 0.1)
	await _attendre(0.5)
	var ici := Vector2(200, 520)
	_poser(0, ici)
	await _glisser(0, ici, ici + Vector2(0, -100))
	await _attendre(0.5)
	var marche := Vector2(joueur.velocity.x, joueur.velocity.z).length()
	t._verifier(marche > 3.0, "téléphone : le joystick ne fait pas marcher")
	# Un deuxième doigt saute pendant que le premier marche, un troisième regarde.
	await _toucher_bouton("Sauter", 1)
	var haut := 0.0
	for f in 30:
		await t.get_tree().physics_frame
		haut = maxf(haut, joueur.global_position.y - Relief.hauteur(joueur.global_position.x, joueur.global_position.z))
	t._verifier(haut > 0.5, "téléphone : « Sauter » ne saute pas en marchant (%.2f m)" % haut)
	var lacet: float = joueur.lacet
	var regard := Vector2(t.get_viewport().get_visible_rect().size.x * 0.6, 300)
	_poser(2, regard)
	await _glisser(2, regard, regard + Vector2(120, 0))
	await _attendre(0.1)
	_lever(2, regard + Vector2(120, 0))
	t._verifier(absf(joueur.lacet - lacet) > 0.2, "téléphone : glisser ne tourne pas la tête")
	_lever(0, ici + Vector2(0, -100))
	await _attendre(0.5)
	t._verifier(Vector2(joueur.velocity.x, joueur.velocity.z).length() < 0.1, "téléphone : le roi marche tout seul")


## Devant une façade, « Sauter » devient « Grimper » ; accroché, il dit « Lâcher ». Le joystick fait monter.
func _grimper() -> void:
	var esc: Node = joueur.escalade
	joueur.global_position = Relief.au_sol(Vector3(296.0, 0, -56.0), 0.1)
	joueur.lacet = atan2(296.0 - 290.9, -56.0 + 50.5)
	joueur.corps_visuel.rotation.y = joueur.lacet
	await _attendre(0.4)
	t._verifier(_bouton("Sauter") != null, "téléphone : loin du mur, pas de bouton « Sauter »")
	var ici := Vector2(200, 520)
	_poser(0, ici)
	await _glisser(0, ici, ici + Vector2(0, -100))
	t._verifier(await _jusqu_a(func(): return _bouton("Grimper") != null, 4.0), "téléphone : devant une façade, pas de bouton « Grimper »")
	await _toucher_bouton("Grimper", 1)
	await _attendre(1.6)
	var haut: float = joueur.global_position.y - Relief.hauteur(joueur.global_position.x, joueur.global_position.z)
	t._verifier(joueur.grimpe and haut > 1.8, "téléphone : le joystick ne fait pas grimper (%.1f m)" % haut)
	t._verifier(_bouton("Sauter") == null and _bouton("Grimper") == null, "téléphone : accroché, le bouton dit encore autre chose que « Lâcher »")
	_lever(0, ici + Vector2(0, -100))
	await _attendre(0.5)
	var arret: float = joueur.global_position.y
	await _attendre(0.5)
	t._verifier(absf(joueur.global_position.y - arret) < 0.02, "téléphone : sans toucher au joystick, il bouge sur le mur")
	# Vers le bas du joystick, il redescend.
	_poser(0, ici)
	await _glisser(0, ici, ici + Vector2(0, 100))
	await _attendre(0.5)
	t._verifier(joueur.global_position.y < arret - 0.3, "téléphone : le joystick ne fait pas redescendre")
	_lever(0, ici + Vector2(0, 100))
	await _toucher_bouton("Lâcher", 1)
	t._verifier(not joueur.grimpe, "téléphone : « Lâcher » ne lâche pas")
	await _attendre(1.2)
	t._verifier(joueur.is_on_floor() and (_bouton("Sauter") != null or _bouton("Grimper") != null), "téléphone : le bouton « Sauter » ne revient pas")
	esc.lacher()


## De la première réplique de Pixel à la dernière, réponses comprises, sans autre chose que le doigt.
func _parler() -> void:
	joueur.global_position = Relief.au_sol(Vector3(300.5, 0, -80.5), 0.1)
	await _attendre(0.3)
	t._verifier(_bouton("Action") != null, "téléphone : pas de bouton « Action »")
	joueur.global_position = (h.pnj["pixel"] as Node3D).global_position + Vector3(1.6, 0.1, 0)
	await _attendre(0.5)
	t._verifier(_bouton("Parler à Pixel") != null, "téléphone : rien ne dit qu'on peut parler à Pixel")
	await _toucher_bouton("Parler")
	t._verifier(h.dialogue.ouvert, "téléphone : le bouton « Parler » n'ouvre pas le dialogue")
	t._verifier(_bouton("Sauter") == null, "téléphone : les boutons du jeu restent sur le dialogue")
	var bas := Vector2(t.get_viewport().get_visible_rect().size * Vector2(0.5, 0.8))
	var vues := {}
	var reponses := 0
	for i in 80:
		if not h.dialogue.ouvert:
			break
		vues[h.dialogue.courant] = true
		if h.dialogue.a_des_choix():
			await _attendre(0.1)
			var choix: Array = h.dialogue._choix.get_children().filter(func(b: Node) -> bool: return not b.is_queued_for_deletion())
			var avant: String = h.dialogue.courant
			var texte: String = choix[0].text
			await _appuyer(_milieu(choix[0]))
			t._verifier(not h.dialogue.ouvert or h.dialogue.courant != avant, "téléphone : la réponse « %s » ne se choisit pas" % texte)
			reponses += 1
		else:
			await _appuyer(bas)
	t._verifier(not h.dialogue.ouvert, "téléphone : le dialogue ne se termine pas au doigt")
	t._verifier(vues.size() >= 4 and reponses >= 1, "téléphone : %d répliques et %d réponses seulement" % [vues.size(), reponses])
	t._verifier(h.faits.size() > 0, "téléphone : parler à Pixel n'a rien changé")
	# Un appui de trop ne relance pas la conversation.
	await _toucher_bouton("Parler")
	t._verifier(not h.dialogue.ouvert, "téléphone : l'appui de trop relance le dialogue")
	h.dialogue.fermer()


## Le livre du roi, au doigt : chaque bouton ouvre sa page, tout y tient, les listes défilent, la carte glisse et s'approche.
func _panneaux() -> void:
	var livre: CanvasLayer = t.principal.menu
	for id in s.donnees["articles"]:
		s.sac[id] = 1
	for p in [["Quêtes", "quetes"], ["Menu", "regne"], ["Carte", "carte"], ["Sac", "sac"]]:
		await _toucher_bouton(p[0])
		await _attendre(0.4)
		t._verifier(livre.ouvert and livre.page == p[1] and t.get_tree().paused, "téléphone : « %s » n'ouvre pas sa page" % p[0])
		_tout_se_touche("livre, " + p[0])
		await _toucher_bouton("Fermer")
		await _attendre(0.2)
		t._verifier(not livre.ouvert and not t.get_tree().paused, "téléphone : le livre ne se referme pas")
	await _toucher_bouton("Sac")
	await _attendre(0.3)
	await _defiler(livre._pages["sac"], "le sac")
	# Sans fermer, d'un signet à l'autre.
	await _toucher_bouton("Quêtes")
	await _attendre(0.3)
	t._verifier(livre.page == "quetes", "téléphone : les signets ne tournent pas la page")
	livre._pages["quetes"].montrer("curiosites")
	await _attendre(0.2)
	await _defiler(livre._pages["quetes"], "la liste des curiosités")
	await _toucher_bouton("Carte")
	await _attendre(0.3)
	await _carte(livre._pages["carte"].carte)
	await _toucher_bouton("Fermer")
	await _attendre(0.2)
	s.sac.clear()


## La plus longue liste de la page suit le doigt.
func _defiler(page: Control, quoi: String) -> void:
	var longue: ScrollContainer = null
	var reste := 0.0
	for c in page.find_children("*", "ScrollContainer", true, false):
		var barre := (c as ScrollContainer).get_v_scroll_bar()
		if c.is_visible_in_tree() and barre.max_value - barre.page > reste:
			longue = c
			reste = barre.max_value - barre.page
	t._verifier(longue != null, "téléphone : %s n'a rien à faire défiler" % quoi)
	if longue == null:
		return
	var ici: Vector2 = longue.get_global_transform_with_canvas() * (longue.size * Vector2(0.4, 0.85))
	_poser(0, ici)
	await _glisser(0, ici, ici - Vector2(0, 250), 10)
	_lever(0, ici - Vector2(0, 250))
	await _attendre(0.2)
	t._verifier(longue.scroll_vertical >= minf(50.0, reste - 1.0), "téléphone : %s ne défile pas (%d sur %.0f)" % [quoi, longue.scroll_vertical, reste])


## Un doigt la fait glisser, deux doigts l'approchent.
func _carte(carte: Control) -> void:
	var milieu := _milieu(carte)
	var avant: Vector2 = carte.centre
	_poser(0, milieu)
	await _glisser(0, milieu, milieu + Vector2(180, 0), 10)
	_lever(0, milieu + Vector2(180, 0))
	await _attendre(0.6)
	t._verifier(carte.centre.x < avant.x - 20.0, "téléphone : la carte ne glisse pas sous le doigt (%s)" % (carte.centre - avant))
	var champ: float = carte.champ
	_poser(0, milieu - Vector2(60, 0))
	_poser(1, milieu + Vector2(60, 0))
	await _glisser(1, milieu + Vector2(60, 0), milieu + Vector2(240, 0), 10)
	_lever(1, milieu + Vector2(240, 0))
	_lever(0, milieu - Vector2(60, 0))
	await _attendre(0.6)
	t._verifier(carte.champ < champ * 0.8, "téléphone : deux doigts n'approchent pas la carte (%.0f m, puis %.0f m)" % [champ, carte.champ])


func _combat() -> void:
	joueur.global_position = Relief.au_sol(Vector3(300.5, 0, -80.5), 0.1)
	await _attendre(0.3)
	await _toucher_bouton("Se battre")
	await _attendre(0.7)
	t._verifier(s.bagarre.en_garde, "téléphone : on ne peut pas lever les poings")
	t._verifier(_bouton("Frapper") != null and _bouton("Action") == null, "téléphone : « Frapper » ne remplace pas « Action »")
	var parer := _bouton("Parer")
	t._verifier(parer != null, "téléphone : pas de bouton « Parer »")
	if parer:
		var ou := _milieu(parer)
		_poser(0, ou)
		await _attendre(0.2)
		t._verifier(s.bagarre._voulu_parer, "téléphone : « Parer » ne tient pas la parade")
		await _toucher_bouton("Frapper", 1)
		t._verifier(s.bagarre._voulu_parer, "téléphone : frapper lâche la parade")
		_lever(0, ou)
		await _attendre(0.1)
		t._verifier(not s.bagarre._voulu_parer, "téléphone : la parade reste tenue")
	await _attendre(0.6)
	await _toucher_bouton("Se calmer")
	await _attendre(0.6)
	t._verifier(not s.bagarre.en_garde and _bouton("Action") != null, "téléphone : « Action » ne revient pas après la bagarre")


func _menu() -> void:
	t._verifier(_bouton("Flâner") == null, "téléphone : le menu est déjà ouvert")
	await _toucher_bouton("Menu")
	await _attendre(0.3)
	await _toucher_bouton("Flâner")
	await _attendre(0.1)
	_tout_se_touche("flâner")
	await _toucher_bouton("Noms et repères")
	t._verifier(h.noms_caches, "téléphone : « Noms et repères » ne fait rien")
	await _toucher_bouton("Noms et repères")
	await _toucher_bouton("La caméra libre")
	await _attendre(0.2)
	t._verifier(joueur.camera_libre and not t.principal.menu.ouvert, "téléphone : pas de caméra libre")
	await _toucher_bouton("Revenir")
	t._verifier(not joueur.camera_libre, "téléphone : on ne revient pas de la caméra libre")
	await _ecrans()


## Les réglages et le mode photo : tout tient sur l'écran, tout est assez grand pour un pouce, et l'on en sort.
func _ecrans() -> void:
	var principal: Node3D = t.principal
	await _toucher_bouton("Menu")
	await _attendre(0.3)
	if _bouton("Réglages") == null:
		await _toucher_bouton("Retour")      # la page s'était arrêtée sur « Flâner »
	await _toucher_bouton("Réglages")
	t._verifier(principal.options.ouvert, "téléphone : « Réglages » ne s'ouvre pas")
	for page in ["Ville", "Confort", "Son", "Caméra", "Touches", "Crédits", "Image"]:
		await _toucher_bouton(page)
		await _attendre(0.1)
		_tout_se_touche("réglages, " + page, principal.options)
	await _toucher_bouton("Fermer")
	t._verifier(not principal.options.ouvert and principal.menu.ouvert, "téléphone : fermer les réglages ne ramène pas au livre")
	await _toucher_bouton("Mode photo")
	await _attendre(0.2)
	t._verifier(principal.photo.actif, "téléphone : « Photo » ne s'ouvre pas")
	_tout_se_touche("mode photo")
	var lacet: float = principal.photo._lacet
	var regard := Vector2(t.get_viewport().get_visible_rect().size * Vector2(0.5, 0.35))
	_poser(0, regard)
	await _glisser(0, regard, regard + Vector2(160, 0))
	_lever(0, regard + Vector2(160, 0))
	await _attendre(0.1)
	t._verifier(absf(principal.photo._lacet - lacet) > 0.2, "téléphone : en mode photo, glisser ne tourne pas la caméra")
	await _toucher_bouton("Cacher ce menu")
	t._verifier(_bouton("Quitter") == null, "téléphone : le menu du mode photo ne se cache pas")
	await _appuyer(regard)
	await _toucher_bouton("Quitter")
	t._verifier(not principal.photo.actif and not t.get_tree().paused, "téléphone : on ne sort pas du mode photo")


## Chaque bouton qu'on voit est entier à l'écran, assez haut, et aucun n'en cache un autre. Une liste qui défile peut dépasser.
## `devant` : le menu à regarder, quand un autre reste visible derrière lui.
func _tout_se_touche(ou: String, devant: Node = t.get_tree().root) -> void:
	var ecran := t.get_viewport().get_visible_rect()
	# Les bêtes qui se promènent sur la tranche du livre sautent où elles veulent.
	var vus := _boutons().filter(func(b: Control) -> bool: return b is Button and not _defile(b) and devant.is_ancestor_of(b))
	t._verifier(vus.size() >= 5, "téléphone, %s : %d boutons seulement" % [ou, vus.size()])
	for i in vus.size():
		var r := _place(vus[i])
		t._verifier(ecran.encloses(r), "téléphone, %s : « %s » sort de l'écran (%s)" % [ou, _ecrit(vus[i]), r])
		t._verifier(r.size.y >= 57.0, "téléphone, %s : « %s » est trop petit (%s)" % [ou, _ecrit(vus[i]), r.size])
		for k in i:
			t._verifier(not r.grow(-2).intersects(_place(vus[k])), "téléphone, %s : « %s » et « %s » se chevauchent" % [ou, _ecrit(vus[i]), _ecrit(vus[k])])


func _defile(b: Node) -> bool:
	while b:
		if b is ScrollContainer:
			return true
		b = b.get_parent()
	return false


func _epreuve() -> void:
	var fini := []
	h.epreuve.finie.connect(func(nom: String, reussie: bool) -> void: fini.append([nom, reussie]), CONNECT_ONE_SHOT)
	var fiche: Dictionary = h.donnees["epreuves"]["classement_bap"]
	h.epreuve.ouvrir("classement_bap", fiche)
	await _attendre(0.2)
	var ecran := t.get_viewport().get_visible_rect()
	t._verifier(ecran.encloses(_place(h.epreuve._cadre)), "téléphone : le mini-jeu sort de l'écran (%s)" % _place(h.epreuve._cadre))
	for p in fiche["pieces"]:
		await _toucher_bouton("%d." % (int(p["dossier"]) + 1))
		await _attendre(0.1)
	t._verifier(fini.size() == 1 and fini[0][1], "téléphone : le classement ne se fait pas au doigt")
	h.dialogue.fermer()


func _jusqu_a(condition: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if condition.call():
			return true
		await t.get_tree().physics_frame
	return condition.call()


## Attend qu'un bouton paraisse, vérifie sa place, et le touche.
func _toucher_quand(debut: String, secondes := 3.0) -> bool:
	await _jusqu_a(func() -> bool: return _bouton(debut) != null, secondes)
	_a_sa_place("« %s »" % debut)
	return await _toucher_bouton(debut)


## Aucun bouton hors de l'écran, aucun sur un autre. Ce qui défile dans un panneau ne compte pas.
func _a_sa_place(quand: String) -> void:
	var ecran := t.get_viewport().get_visible_rect()
	var vus := _boutons().filter(func(b: Control) -> bool: return not (s._liste as Node).is_ancestor_of(b))
	for i in vus.size():
		t._verifier(ecran.encloses(_place(vus[i])), "téléphone, %s : « %s » sort de l'écran" % [quand, vus[i].text])
		for k in i:
			t._verifier(not _place(vus[i]).grow(-2).intersects(_place(vus[k])), "téléphone, %s : « %s » sur « %s »" % [quand, vus[i].text, vus[k].text])


## Répond au doigt : la réponse dont le texte contient `voulue`, ou la première.
func _repondre(voulue: String) -> void:
	var bas := Vector2(t.get_viewport().get_visible_rect().size * Vector2(0.5, 0.8))
	for i in 40:
		if not h.dialogue.ouvert:
			return
		await _attendre(0.1)
		if not h.dialogue.a_des_choix():
			await _appuyer(bas)
			continue
		var choix: Array = h.dialogue._choix.get_children().filter(func(b: Node) -> bool: return not b.is_queued_for_deletion())
		var bon: Button = choix[0]
		for b in choix:
			if String(b.text).contains(voulue):
				bon = b
		await _appuyer(_milieu(bon))
	t._verifier(false, "téléphone : la conversation ne finit pas (« %s »)" % voulue)


## Consulter un arrêt, attendre, monter, dormir, demander l'arrêt et descendre, sans clavier.
func _bus() -> void:
	var tr_: CanvasLayer = s.transports
	s.argent = 3000
	var arret: Dictionary = tr_.arrets.filter(func(a): return a["nom"] == "Château" and a["sorte"] == "bus")[0]
	joueur.global_position = arret["ou"] + Vector3(1.2, 0.15, 0)
	await _attendre(0.4)
	if h.vehicule_proche != null:      # un bus est justement là : on le laisse partir
		await _jusqu_a(func() -> bool: return h.vehicule_proche == null, 30.0)
	await _toucher_quand("Consulter")
	t._verifier(s.ouvert, "téléphone : la fiche de l'arrêt ne s'ouvre pas")
	await _toucher_quand("Acheter")
	t._verifier(int(s.sac.get("ticket", 0)) == 1, "téléphone : le ticket ne s'achète pas")
	await _toucher_quand("Attendre")
	t._verifier(await _jusqu_a(func() -> bool: return not tr_.occupe and _bouton("Monter") != null, 12.0), "téléphone : le bus attendu ne se propose pas")
	await _toucher_quand("Monter")
	t._verifier(h.a_bord != null, "téléphone : on ne monte pas dans le bus")
	if h.a_bord == null:
		return
	t._verifier(await _jusqu_a(func() -> bool: return _bouton("Arrêt") != null, 40.0), "téléphone : pas de bouton pour demander l'arrêt")
	t._verifier(_bouton("Sauter") == null, "téléphone : « Sauter » reste affiché dans le bus")
	# On choisit où se réveiller : ici, deux arrêts plus loin.
	await _toucher_quand("Fermer les yeux")
	await _attendre(0.2)
	var reveils: Array = _boutons().filter(func(b: Control) -> bool: return (s._liste as Node).is_ancestor_of(b))
	t._verifier(s.ouvert and reveils.size() >= 3, "téléphone : on ne choisit pas où se réveiller (%d arrêts)" % reveils.size())
	if reveils.size() < 3:
		return
	var vise: String = h.a_bord.noms[(h.principal.get_node("Vie")._prochain_arret(h.a_bord) + 1) % h.a_bord.noms.size()]
	await _appuyer(_milieu(reveils[1]))
	await _attendre(0.2)
	t._verifier(await _jusqu_a(func() -> bool: return not tr_.occupe and _bouton("Descendre") != null, 15.0), "téléphone : dormir ne mène pas à l'arrêt choisi")
	t._verifier(h.a_bord != null and h.a_bord.noms[h.a_bord.arret] == vise, "téléphone : réveillé ailleurs qu'à %s" % vise)
	await _toucher_quand("Descendre")
	t._verifier(await _jusqu_a(func() -> bool: return h.a_bord == null, 2.0), "téléphone : on ne descend pas du bus")
	t._verifier(await _jusqu_a(func() -> bool: return _bouton("Sauter") != null, 2.0), "téléphone : « Sauter » ne revient pas à la descente")


## Madame Poinçon à bord : le visage tient dans l'écran au-dessus du texte, et l'on répond au doigt.
func _controle() -> void:
	var tr_: CanvasLayer = s.transports
	var m: Object = null
	for x in h.principal.get_node("Vie").mobiles:
		if x.sorte == "bus":
			m = x
	tr_.monter(m)
	await _attendre(0.2)
	var avant := t.get_window().size
	for taille in [Vector2i(1680, 720), Vector2i(1024, 768), Vector2i(1280, 720)]:
		t.get_window().size = taille
		tr_.controle = false
		tr_._controler()
		await _attendre(0.4)
		var visage := _place(h.dialogue._portrait)
		t._verifier(t.get_viewport().get_visible_rect().encloses(visage), "téléphone %s : le visage sort de l'écran (%s)" % [taille, visage])
		t._verifier(not visage.grow(-4).intersects(_place(h.dialogue._cadre)), "téléphone %s : le visage passe sur le texte" % taille)
		await _repondre("bourse est vide" if s.argent < 800 else "paie")
		t._verifier(h.a_bord == m and not joueur.bloque, "téléphone %s : le contrôle bloque le roi" % taille)
	t.get_window().size = avant
	tr_.descendre()
	await _attendre(0.4)


func _taxi() -> void:
	var tr_: CanvasLayer = s.transports
	s.argent = 5000
	var st: Dictionary = tr_.stations[0]
	joueur.global_position = st["josiane"] + Vector3(1.2, 0.15, 0)
	await _attendre(1.0)
	await _toucher_quand("Prendre")
	t._verifier(h.dialogue.ouvert, "téléphone : Josiane ne répond pas")
	await _repondre("")
	t._verifier(await _jusqu_a(func() -> bool: return s.ouvert, 2.0), "téléphone : pas de liste de destinations")
	var courses: Array = _boutons().filter(func(b: Control) -> bool: return (s._liste as Node).is_ancestor_of(b))
	t._verifier(courses.size() >= 6, "téléphone : %d destinations" % courses.size())
	await _appuyer(_milieu(courses[0]))
	t._verifier(await _jusqu_a(func() -> bool: return h.a_bord != null and not tr_.occupe, 4.0), "téléphone : le taxi ne part pas")
	await _toucher_quand("Fermer les yeux", 6.0)
	t._verifier(await _jusqu_a(func() -> bool: return h.dialogue.ouvert, 15.0), "téléphone : le taxi n'arrive pas")
	await _repondre("Voici")
	t._verifier(await _jusqu_a(func() -> bool: return h.a_bord == null and not tr_.occupe, 4.0), "téléphone : la course ne finit pas")
	t._verifier(s.argent < 5000, "téléphone : la course n'est pas payée")
	await _attendre(0.5)


## Le bouton Retour d'Android referme d'abord ce qui est ouvert, et prévient avant de quitter.
## La pêche au doigt (v50) : le bouton rond lance la partie, puis tout l'écran sert de bouton ; « Ranger la canne » range.
func _peche() -> void:
	var pe: Peche = h.peche
	var sac: Dictionary = s.sac.duplicate()
	var avant: Dictionary = pe.etat().duplicate(true)
	pe.charger({"quete": 3})
	s.sac = {"canne": 1}
	# Au bord de la Maine, face à l'eau.
	var berge := Vector3(-322.8, 0, -114.7)
	if joueur.batir.is_valid():
		joueur.batir.call(berge)
	await _attendre(0.1)
	joueur.global_position = Relief.au_sol(berge, 0.1)
	joueur.velocity = Vector3.ZERO
	t.principal.arriver()
	await _attendre(0.7)
	pe.call("_voir_la_rive")
	var eau: Vector3 = pe.get("_bord_cap")
	t._verifier(eau.length() > 0.9, "téléphone : pas d'eau au bord de la Maine")
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-eau.x, -eau.z)
	await _attendre(0.5)
	t._verifier(_bouton("Pêcher") != null, "téléphone : face à l'eau, rien ne propose de pêcher (« %s »)" % h.get("_action"))
	await _toucher_bouton("Pêcher")
	await _attendre(0.2)
	t._verifier(pe.occupe(), "téléphone : le bouton « Pêcher » ne lance rien")
	t._verifier(_bouton("Sauter") == null and _bouton("Ranger") != null, "téléphone : la pêche n'a pas ses boutons à elle")
	t._verifier(String(pe.get("_consigne").text).begins_with("Touchez"), "téléphone : la consigne parle de touches : « %s »" % pe.get("_consigne").text)
	var milieu := t.get_viewport().get_visible_rect().size * Vector2(0.5, 0.55)
	# Un doigt pour lancer.
	t._verifier(await _phase_de_peche(pe, Peche.LANCER, 4.0), "téléphone : la canne n'est pas prête à lancer")
	await _attendre(0.5)
	await _appuyer(milieu)
	pe.set("_prise", "gardon")
	t._verifier(await _phase_de_peche(pe, Peche.ATTENTE, 4.0), "téléphone : toucher l'écran ne lance pas la ligne")
	pe.set("_attente", minf(float(pe.get("_attente")), 1.2))
	# Un doigt pour ferrer, qui reste posé pour mouliner, et se lève quand le poisson tire.
	t._verifier(await _phase_de_peche(pe, Peche.TOUCHE, 6.0), "téléphone : rien ne mord")
	await _attendre(0.2)
	_poser(0, milieu)
	var pose := true
	t._verifier(await _phase_de_peche(pe, Peche.COMBAT, 1.0), "téléphone : toucher l'écran ne ferre pas")
	var vu: Array[bool] = []
	for k in 70 * 60:
		if int(pe.get("_phase")) != Peche.COMBAT:
			break
		vu.append(bool(pe.get("_tire")))
		var veut: bool = not vu[maxi(vu.size() - 16, 0)] and float(pe.get("_tension")) < 0.78
		if veut != pose:
			pose = veut
			_toucher(0, milieu, pose)
			await t.get_tree().process_frame
			t._verifier(bool(pe.get("_appui")) == pose, "téléphone : le doigt %s, et le moulinet ne suit pas" % ("se pose" if pose else "se lève"))
		await t.get_tree().process_frame
	if pose:
		_lever(0, milieu)
	t._verifier(await _phase_de_peche(pe, Peche.MONTRE, 4.0) and int(s.sac.get("gardon", 0)) == 1, "téléphone : le gardon ne vient pas (phase %d)" % int(pe.get("_phase")))
	# Un doigt pour continuer, puis le bouton pour ranger.
	await _attendre(1.4)
	await _appuyer(milieu)
	t._verifier(await _phase_de_peche(pe, Peche.LANCER, 3.0), "téléphone : toucher l'écran ne relance pas")
	await _toucher_bouton("Ranger")
	await _attendre(0.4)
	t._verifier(not pe.occupe() and not h.occupe(), "téléphone : « Ranger la canne » ne range rien")
	await _attendre(0.3)
	t._verifier(_bouton("Sauter") != null, "téléphone : les boutons du jeu ne reviennent pas après la pêche")
	pe.charger(avant)
	s.sac = sac


## À cheval au doigt (v52) : « Voler » met en selle, le joystick mène au trot, à fond il lance le galop, « Sauter » fait
## sauter le cheval, et « Descendre » remet le roi à pied.
func _cheval() -> void:
	var ecurie: Node3D = h.ecurie
	t._verifier(ecurie != null and ecurie.pret, "téléphone : pas d'écurie")
	if ecurie == null or not ecurie.pret:
		return
	ecurie.charger({"vols": 2})          # au troisième vol, le planton ne se lève plus : il ne viendra pas s'en mêler
	for x in ecurie.betes:
		x.pause = 900.0
	# Brouette : devant elle, le long de l'écurie, la piste est libre sur vingt-cinq mètres.
	var b: Object = ecurie.betes.filter(func(x: Object) -> bool: return x.id == "brouette")[0]
	var m: Node3D = b.modele
	var flanc := m.global_position - Vector3(cos(m.rotation.y), 0.0, -sin(m.rotation.y)) * 1.4
	if joueur.batir.is_valid():
		joueur.batir.call(flanc)
	await _attendre(0.1)
	joueur.global_position = Relief.au_sol(flanc, 0.1)
	joueur.velocity = Vector3.ZERO
	t.principal.arriver()
	await _attendre(0.7)
	t._verifier(_bouton("Voler") != null, "téléphone : près d'un cheval, rien ne propose de le voler (« %s »)" % ecurie.action())
	await _toucher_bouton("Voler")
	await _attendre(0.6)
	t._verifier(ecurie.en_selle() and joueur.cheval == m, "téléphone : « Voler » ne met pas en selle")
	t._verifier(_bouton("Descendre") != null and _bouton("Sauter") != null, "téléphone : en selle, il manque « Descendre » ou « Sauter »")
	t._verifier(ecurie.aide() == "", "téléphone : la consigne du clavier s'affiche au doigt (« %s »)" % ecurie.aide())
	# Vers le sud, le long de l'écurie : le joystick poussé aux neuf dixièmes mène au trot.
	var vers := Vector2(-1181.5, 1646.0) - Vector2(joueur.global_position.x, joueur.global_position.z)
	joueur.lacet = atan2(-vers.x, -vers.y)
	var ici := Vector2(200, 520)
	_poser(0, ici)
	await _glisser(0, ici, ici + Vector2(0, -100))
	await _attendre(1.5)
	var trot := float(b.fiche["trot"])
	t._verifier(absf(float(joueur.train) - trot) < trot * 0.2, "téléphone : le joystick ne mène pas au trot (%.1f m/s, la fiche dit %.1f)" % [float(joueur.train), trot])
	# Poussé à fond, c'est le galop : le même geste qu'à pied pour courir.
	await _glisser(0, ici + Vector2(0, -100), ici + Vector2(0, -125), 3)
	var vite := 0.0
	for f in 70:
		await t.get_tree().physics_frame
		vite = maxf(vite, float(joueur.train))
	t._verifier(vite > trot * 1.4, "téléphone : le joystick à fond ne lance pas le galop (%.1f m/s)" % vite)
	# Un autre doigt saute pendant que le premier mène.
	await _toucher_bouton("Sauter", 1)
	var haut := 0.0
	for f in 40:
		await t.get_tree().physics_frame
		haut = maxf(haut, joueur.global_position.y - Relief.hauteur(joueur.global_position.x, joueur.global_position.z))
	t._verifier(haut > 0.8 and ecurie.en_selle(), "téléphone : « Sauter » ne fait pas sauter le cheval (%.2f m)" % haut)
	_lever(0, ici + Vector2(0, -125))
	for f in 180:
		await t.get_tree().physics_frame
		if float(joueur.train) < 0.2 and joueur.is_on_floor():
			break
	t._verifier(float(joueur.train) < 0.2, "téléphone : le cheval avance tout seul (%.1f m/s)" % float(joueur.train))
	await _toucher_bouton("Descendre")
	await _attendre(0.5)
	t._verifier(not ecurie.en_selle() and joueur.cheval == null and joueur.is_on_floor(), "téléphone : « Descendre » ne remet pas le roi à pied")
	t._verifier(_bouton("Voler") != null or _bouton("Monter") != null, "téléphone : à pied près du cheval, plus rien ne le propose (« %s »)" % ecurie.action())
	ecurie.charger({})
	h.reputation = 0
	s.larcin.delits = 0


## Attend que la pêche en soit là.
func _phase_de_peche(pe: Peche, phase: int, secondes: float) -> bool:
	for k in int(secondes * 60.0):
		if int(pe.get("_phase")) == phase:
			return true
		await t.get_tree().process_frame
	return int(pe.get("_phase")) == phase


func _retour() -> void:
	var livre: CanvasLayer = h.principal.menu
	livre.ouvrir("sac")
	await _attendre(0.2)
	h.principal.notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)
	t._verifier(not livre.ouvert, "téléphone : Retour ne ferme pas le livre")
	# Dans une page, il remonte d'abord d'un cran.
	livre.ouvrir("carte")
	await _attendre(0.2)
	livre._pages["carte"].montrer_un_lieu("domaine", "La Roche de Mûrs")
	h.principal.notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)
	t._verifier(livre.ouvert, "téléphone : Retour ferme le livre au lieu de quitter la fiche")
	h.principal.notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)
	t._verifier(not livre.ouvert, "téléphone : Retour ne ferme pas la carte")
	h.principal.notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)
	t._verifier(h.bandeau.text.contains("Retour"), "téléphone : Retour quitte sans prévenir")
	t._verifier(not t.get_tree().quit_on_go_back, "téléphone : Godot quitte encore au premier Retour")
