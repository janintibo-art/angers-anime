extends RefCounted
## Tests du casque (v47) : le jeu entier, joué aux deux manettes dans un casque de papier (faux_casque.gd).
## Appelé par test_auto.gd avec --casque-seul ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=mots,pas,paroles,livre,gestes,etal,portes,voyage,dessous,rebatir,ecran : seulement celles-là.

const Casque := preload("res://scripts/casque.gd")
const Dessous := preload("res://scripts/dessous.gd")
const Plan := preload("res://scripts/plan.gd")
const Delits := preload("res://tests/test_delits.gd")
const Transports := preload("res://tests/test_transports.gd")

const YEUX := 1.62
## Devant le comptoir de Maud, dans sa boutique.
const MAUD := Vector3(4.9, 0.15, 1.3)
const GAUCHE := 0
const DROITE := 1
## Ce qui ne se dit pas à quelqu'un qui tient deux manettes de casque.
const CLAVIER := "(?<![\\p{L}\\d])(?:Clic|Échap|Espace|Entrée|Molette|Suppr|F\\d{1,2}|souris|clavier|[EGRIMVNQ] :|B : acheter|touche [A-Z])(?![\\p{L}\\d])"

var t: Node             # test_auto.gd
var h: Node3D           # l'histoire
var s: CanvasLayer      # la survie
var joueur: CharacterBody3D
var m: Node3D           # la monture
var xr: XRInterface     # le casque de papier
var aides: RefCounted   # les gestes des essais de transports
var bagarre: RefCounted # et ceux des délits
var _clavier := RegEx.create_from_string(CLAVIER)


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	m = Casque.porte
	xr = XRServer.primary_interface
	_reprendre(p_histoire)
	Plan.charger()
	var parties := {"mots": _mots, "pas": _pas, "paroles": _paroles, "livre": _livre, "gestes": _gestes, "etal": _etal,
		"portes": _portes, "voyage": _voyage, "dessous": _dessous, "rebatir": _rebatir, "ecran": _ecran}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await _au_calme()
			await (parties[nom] as Callable).call()
			print("casque : %s teste" % nom)


## Le jeu vient de commencer, ou de se rebâtir : tout est neuf, sauf la monture.
func _reprendre(histoire: Node3D) -> void:
	h = histoire
	s = h.survie
	joueur = h.joueur
	h.drapeaux["guet_explique"] = true
	aides = Transports.new()
	aides.t = t
	aides.h = h
	aides.s = s
	aides.tr_ = s.transports
	aides.vie = t.principal.get_node("Vie")
	aides.joueur = joueur
	bagarre = Delits.new()
	bagarre.t = t
	bagarre.h = h
	bagarre.s = s
	bagarre.g = s.guet
	bagarre.b = s.bagarre
	bagarre.joueur = joueur


# --- Aides ----------------------------------------------------------------------------------

func _verifier(vrai: bool, message: String) -> void:
	t._verifier(vrai, "casque : " + message)


func _images(n: int) -> void:
	for f in n:
		await t.get_tree().process_frame


func _attendre(secondes: float) -> void:
	await _images(int(secondes * 60.0))


func _jusqu_a(condition: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if condition.call():
			return true
		await t.get_tree().process_frame
	return condition.call()


## Le roi debout au large, le joueur droit dans ses bottes, les mains le long du corps.
func _au_calme() -> void:
	for k in 2:
		for b in [&"ax_button", &"by_button", &"menu_button", &"primary_click"]:
			xr.presser(k, b, false)
		for b in [&"trigger", &"grip"]:
			xr.presser(k, b, 0.0)
		xr.presser(k, &"primary", Vector2.ZERO)
		xr.elans[k] = Vector3.ZERO
	_mains_basses()
	xr.tete = Transform3D(Basis(), Vector3(0, 1.70, 0))
	await _images(3)
	await bagarre._table_rase()
	_verifier(await _jusqu_a(func() -> bool: return m.en_ville and not m._change and m._noir == 0.0, 6.0), "on n'arrive pas en ville")
	m.recentrer()
	await _images(4)


func _mains_basses() -> void:
	for k in 2:
		xr.mains[k] = Transform3D(Basis(), Vector3(-0.24 if k == GAUCHE else 0.24, 1.05, -0.30))
		xr.visees[k] = Transform3D(Basis(Vector3.RIGHT, 1.2), xr.mains[k].origin)


## Une pression sur un bouton, ou un coup de gâchette.
func _presser(main: int, nom: StringName, images := 5) -> void:
	var fort: Variant = 1.0 if nom in [&"trigger", &"grip"] else true
	xr.presser(main, nom, fort)
	await _images(images)
	xr.presser(main, nom, 0.0 if fort is float else false)
	await _images(4)


func _pousser(main: int, stick: Vector2, secondes: float) -> void:
	xr.presser(main, &"primary", stick)
	await _attendre(secondes)
	xr.presser(main, &"primary", Vector2.ZERO)
	await _images(3)


## La main pointe ce point de l'écran du jeu (1280 x 720).
func _pointer(p: Vector2, main := DROITE) -> void:
	for essai in 2:            # l'écran s'approche encore un peu quand le livre vient de s'ouvrir
		var but: Vector3 = m.support.global_transform.affine_inverse() * m.ecran.dans_le_monde(p)
		xr.visees[main] = Transform3D(Basis.looking_at(but - xr.mains[main].origin), xr.mains[main].origin)
		await _images(4)


func _bouton(mots: String) -> Control:
	for b: Control in m.vue.find_children("*", "BaseButton", true, false):
		if not b.is_visible_in_tree():
			continue
		if ("text" in b and String(b.get("text")).begins_with(mots)) or str(b.get("_mot")) == mots or b.tooltip_text.begins_with(mots):
			return b
		for l: Label in b.find_children("*", "Label", true, false):
			if l.text.begins_with(mots):
				return b
	return null


func _cliquer(mots: String) -> bool:
	var b := _bouton(mots)
	_verifier(b != null, "pas de bouton « %s »" % mots)
	if b == null:
		return false
	await _pointer(b.get_global_rect().get_center())
	await _presser(DROITE, &"trigger")
	return true


## Rien de ce qui se lit ne parle de clavier ni de souris.
func _sans_clavier(ou: String) -> void:
	for n: Control in m.vue.find_children("*", "Control", true, false):
		if not n.is_visible_in_tree() or not (n is Label or n is RichTextLabel or n is Button):
			continue
		var mots: String = (n as RichTextLabel).get_parsed_text() if n is RichTextLabel else String(n.get("text"))
		_verifier(_clavier.search(mots) == null, "%s, on lit « %s »" % [ou, mots.left(90)])


## Du haut vers le bas : où regarde la tête, et où elle est par rapport au roi.
func _regard() -> Vector3:
	var v: Vector3 = -m.tete.global_basis.z
	return Vector3(v.x, 0, v.z).normalized()


func _ecart_au_roi() -> float:
	var d: Vector3 = m.tete.global_position - joueur.global_position
	return Vector2(d.x, d.z).length()


# --- Les mots et les signaux -------------------------------------------------------------------

func _mots() -> void:
	for cas in [["E : parler", "X : parler"], ["", ""], ["Regardez la carte d'Angers.", "Regardez la carte d'Angers."],
			["R : garde   Clic gauche : frapper   Clic droit : parer", "Poignée droite : garde   Gâchette droite : frapper   Gâchette gauche : parer"],
			["I : le sac, M : la carte", "Y : le livre du roi"], ["Entrée : passer", "A : passer"], ["1 à 4 : choisir le dossier   Échap : plus tard", "Gâchette : choisir le dossier   B : plus tard"],
			["B : acheter   G : mendier", "Poignée gauche : acheter   Poignée gauche : mendier"]]:
		_verifier(Casque.dire(cas[0]) == cas[1], "« %s » se dit « %s »" % [cas[0], Casque.dire(cas[0])])
	# Le vrai casque n'est jamais là pendant les essais : ses signaux et ses mots, au moins, existent.
	for nom in ["session_begun", "session_focussed", "session_visible", "session_stopping", "pose_recentered"]:
		_verifier(ClassDB.class_has_signal("OpenXRInterface", nom), "OpenXR n'a pas de signal « %s »" % nom)
	_verifier(ClassDB.class_has_method("OpenXRInterface", "get_display_refresh_rate"), "OpenXR ne dit pas sa cadence")
	_sans_clavier("dans la rue")
	# Le livre et les réglages parlent casque, eux aussi.
	for page in t.principal.menu.PAGES:
		t.principal.menu.ouvrir(page)
		await _images(6)
		_sans_clavier("page « %s »" % page)
	t.principal.menu.fermer()
	await _images(3)
	for page in t.principal.options.PAGES:
		t.principal.options.ouvrir()
		t.principal.options.montrer(page)
		await _images(3)
		_sans_clavier("réglages « %s »" % page)
	t.principal.options.fermer(false)
	await _images(3)


# --- Être le roi -------------------------------------------------------------------------------

func _pas() -> void:
	# Ses yeux à la hauteur des siens, son corps qu'on ne voit pas de l'intérieur, son ombre qui reste.
	var haut: float = m.tete.global_position.y - joueur.global_position.y
	_verifier(absf(haut - YEUX) < 0.08, "les yeux sont à %.2f m du sol" % haut)
	_verifier(_ecart_au_roi() < 0.03, "la tête est à %.2f m du roi" % _ecart_au_roi())
	var vus := 0
	for n: VisualInstance3D in joueur.corps_visuel.find_children("*", "VisualInstance3D", true, false):
		vus += int(n.layers & m.tete.cull_mask != 0 and n.name != "OmbreContact")
	_verifier(vus == 0, "%d morceaux du roi se voient de l'intérieur" % vus)
	# Le stick mène où l'on regarde, et l'on va un peu moins vite qu'à l'écran.
	for cap in [0.0, PI * 0.5]:
		xr.regarder(cap)
		await _images(3)
		var de := joueur.global_position
		var vers := _regard()
		await _pousser(GAUCHE, Vector2(0, 1), 1.0)
		var fait := joueur.global_position - de
		fait.y = 0.0
		_verifier(fait.length() > 1.6 and fait.length() < 4.5 and fait.normalized().dot(vers) > 0.97, "stick en avant, regard à %.0f degrés : %s au lieu de %s" % [rad_to_deg(cap), fait, vers])
		_verifier(_ecart_au_roi() < 0.10, "en marchant, la tête s'éloigne de %.2f m" % _ecart_au_roi())
	xr.regarder(0.0)
	await _attendre(0.4)
	_verifier(m._serre < 0.02, "les œillères restent à l'arrêt")
	# Un cran du stick droit : trente degrés, une seule fois tant qu'il est poussé.
	var avant := _regard()
	await _pousser(DROITE, Vector2(1, 0), 0.5)
	_verifier(absf(rad_to_deg(avant.signed_angle_to(_regard(), Vector3.UP)) + 30.0) < 1.0, "un cran fait %.1f degrés" % rad_to_deg(avant.signed_angle_to(_regard(), Vector3.UP)))
	_verifier(_ecart_au_roi() < 0.05, "tourner éloigne la tête de %.2f m" % _ecart_au_roi())
	# Un vrai pas dans la pièce est un pas dans la rue.
	var ici := joueur.global_position
	var but: Vector3 = m.support.global_basis * Vector3(0.5, 0, -0.3)
	for k in 20:
		xr.tete.origin += Vector3(0.5, 0, -0.3) / 20.0
		await _images(1)
	await _images(4)
	var pas := joueur.global_position - ici
	_verifier(Vector2(pas.x - but.x, pas.z - but.z).length() < 0.06 and _ecart_au_roi() < 0.05, "un pas dans la pièce fait %s au lieu de %s" % [pas, but])
	# Contre un mur, la tête reste dehors.
	var mur := _devant_un_mur()
	_verifier(mur != Vector3.ZERO, "pas de mur autour du Ralliement")
	joueur.lacet = atan2(-mur.x, -mur.z)
	await _images(4)
	_verifier(_regard().dot(mur) > 0.98, "le roi regarde le mur, pas le joueur")
	_verifier(m._noir > 0.0 or _regard().dot(mur) > 0.98, "se faire tourner ne ferme pas les yeux")
	for k in 40:
		xr.tete.origin += xr.tete.basis * Vector3(0, 0, -0.04)
		await _images(1)
	var espace := joueur.get_world_3d().direct_space_state
	var rayon := PhysicsRayQueryParameters3D.create(joueur.global_position + Vector3(0, YEUX, 0) - mur * 0.2, m.tete.global_position, 1)
	_verifier(espace.intersect_ray(rayon).is_empty(), "en avançant dans la pièce, la tête passe à travers le mur")
	_verifier(_ecart_au_roi() < 0.06, "contre un mur, la tête est à %.2f m du roi" % _ecart_au_roi())
	# Téléporté, on cligne, et l'on est tout de suite dans ses yeux.
	joueur.global_position = bagarre.PLACE
	joueur.velocity = Vector3.ZERO
	await _images(3)
	_verifier(_ecart_au_roi() < 0.05 and m._noir > 0.3, "déplacé d'un coup : la tête à %.2f m, les yeux fermés à %.2f" % [_ecart_au_roi(), m._noir])
	# Le joueur s'assoit : on se recentre, et le roi reste debout.
	xr.tete.origin.y = 1.18
	await _images(2)
	await _presser(DROITE, &"primary_click")
	haut = m.tete.global_position.y - joueur.global_position.y
	_verifier(absf(haut - YEUX) < 0.08, "assis dans son fauteuil, le joueur voit la rue de %.2f m" % haut)
	# Le roi s'assoit : on descend avec lui, et l'on ne quitte pas le banc en se penchant.
	xr.tete.origin = Vector3(0, 1.70, 0)
	await _images(2)
	m.recentrer()
	await _images(3)
	joueur.asseoir(joueur.global_position + Vector3(0.4, 0.0, 0.4), PI * 0.25, joueur.global_position)
	_verifier(await _jusqu_a(func() -> bool: return joueur.assis, 3.0), "le roi ne s'assoit pas")
	await _attendre(1.5)
	haut = m.tete.global_position.y - joueur.global_position.y
	_verifier(haut < YEUX - 0.12 and haut > 0.8, "assis, ses yeux sont à %.2f m" % haut)
	ici = joueur.global_position
	xr.tete.origin += Vector3(0.9, 0, 0)
	await _images(10)
	_verifier(joueur.global_position.distance_to(ici) < 0.02 and _ecart_au_roi() < 0.60, "en se penchant sur un banc, on part à %.2f m" % _ecart_au_roi())
	joueur.se_lever(false)
	await _attendre(0.5)


## Pose le roi devant un mur bien droit, à un pas, et dit de quel côté est ce mur.
func _devant_un_mur() -> Vector3:
	var espace := joueur.get_world_3d().direct_space_state
	for k in 48:
		var vers := Vector3(cos(k * TAU / 48.0), 0, sin(k * TAU / 48.0))
		var de: Vector3 = bagarre.PLACE + Vector3(0, 1.5, 0)
		var touche := espace.intersect_ray(PhysicsRayQueryParameters3D.create(de, de + vers * 60.0, 1))
		if touche.is_empty() or absf((touche["normal"] as Vector3).dot(vers)) < 0.96:
			continue
		var place: Vector3 = (touche["position"] as Vector3) - vers * 1.0
		place = aides.Relief.au_sol(place, 0.12)
		if joueur._place_libre(place):
			joueur.global_position = place
			joueur.velocity = Vector3.ZERO
			return vers
	return Vector3.ZERO


# --- Parler ------------------------------------------------------------------------------------

func _paroles() -> void:
	# Pixel est dans son dos : on parle, et l'on se retrouve face à face.
	var pixel: Vector3 = h.lieux["pixel"]
	await aides._poser_le_roi(aides._a_cote(pixel, 1.4))
	var vers := pixel - joueur.global_position
	joueur.lacet = atan2(vers.x, vers.z)
	await _attendre(0.4)
	_verifier(h.proche == "pixel", "à côté de Pixel, on parle à « %s »" % h.proche)
	await _presser(GAUCHE, &"ax_button")
	_verifier(h.dialogue.ouvert and m.prise(), "X n'ouvre pas la conversation")
	if not h.dialogue.ouvert:
		return
	vers = (h.pnj["pixel"] as Node3D).global_position - joueur.global_position
	vers.y = 0.0
	_verifier(_regard().dot(vers.normalized()) > 0.85, "Pixel parle dans le dos du roi")
	_verifier(m.en_ville, "une conversation ramène au théâtre")
	await _attendre(0.6)
	_sans_clavier("dans une conversation")
	_verifier(m.ecran.point_du_monde((h.pnj["pixel"] as Node3D).global_position + Vector3(0, 0.3, 0)).y > 720.0, "la bulle cache Pixel")
	# Pendant qu'on parle, le stick ne fait pas marcher ; il choisit.
	var ici := joueur.global_position
	var vu: String = h.dialogue._texte.text
	var tours := 0
	while h.dialogue.ouvert and not h.dialogue.a_des_choix() and tours < 30:
		tours += 1
		await _presser(DROITE, [&"trigger", &"ax_button"][tours % 2])      # à côté de l'écran, la gâchette dit oui
	_verifier(h.dialogue.ouvert and h.dialogue._texte.text != vu, "la gâchette et A ne font pas avancer Pixel")
	if h.dialogue.a_des_choix():
		h.dialogue._texte.visible_ratio = 1.0
		var n: int = h.dialogue._choix.get_child_count()
		await _pousser(GAUCHE, Vector2(0, -1), 0.3)
		_verifier(n < 2 or h.dialogue.choisi == 1, "le stick vers le bas choisit la réponse %d" % h.dialogue.choisi)
		await _pousser(GAUCHE, Vector2(0, 1), 0.3)
		_verifier(h.dialogue.choisi == 0, "le stick vers le haut choisit la réponse %d" % h.dialogue.choisi)
		vu = h.dialogue._texte.text
		var b := h.dialogue._choix.get_child(0) as Control
		await _pointer(b.get_global_rect().get_center())
		_verifier(m.ecran._point.visible and m.ecran._rayon.visible, "la main pointe sans rayon")
		await _presser(DROITE, &"trigger")
		_verifier(not h.dialogue.ouvert or h.dialogue._texte.text != vu, "pointer une réponse ne la choisit pas")
	_verifier(joueur.global_position.distance_to(ici) < 0.05, "le roi marche en parlant")
	await t._derouler(h, 0)
	_mains_basses()
	await _attendre(0.5)
	_verifier(not m.prise() and not joueur.bloque, "la conversation finie, le roi reste pris")
	var de := joueur.global_position
	joueur.lacet += PI
	await _images(3)
	await _pousser(GAUCHE, Vector2(0, 1), 0.6)
	_verifier(joueur.global_position.distance_to(de) > 0.6, "après avoir parlé, il ne marche plus")


# --- Le livre ----------------------------------------------------------------------------------

func _livre() -> void:
	var livre: CanvasLayer = t.principal.menu
	await _presser(GAUCHE, &"by_button")
	_verifier(await _jusqu_a(func() -> bool: return livre.ouvert and livre.visible, 1.5), "Y n'ouvre pas le livre")
	_verifier(t.get_tree().paused and m.en_ville and m.prise(), "le livre ouvert, la rue continue")
	await _attendre(0.5)
	_verifier(rad_to_deg(2.0 * atan(m.ecran.largeur * 0.5 / m.ecran._distance)) > 68.0, "le livre est écrit trop petit")
	# Les poignées tournent les pages, dans un sens et dans l'autre.
	var vues := [livre.page]
	for k in livre.PAGES.size():
		await _presser(DROITE, &"grip")
		vues.append(livre.page)
	_verifier(vues[-1] == vues[0] and vues[1] != vues[0], "la poignée droite tourne ces pages : %s" % [vues])
	await _presser(GAUCHE, &"grip")
	_verifier(livre.page == vues[-2], "la poignée gauche ne revient pas en arrière : %s" % livre.page)
	# On pointe un onglet, on le touche.
	await _cliquer("Quêtes")
	_verifier(livre.page == "quetes", "l'onglet pointé ouvre « %s »" % livre.page)
	# Chercher une boutique : on écrit en pointant les lettres.
	await _cliquer("Carte")
	await _cliquer("Chercher une boutique…")
	await _images(3)
	var champ := m.vue.find_children("*", "LineEdit", true, false)[0] as LineEdit
	for l in ["V", "I", "N", "Y", "Y", "Effacer", "L"]:
		await _cliquer(l)
	_verifier(champ.text == "vinyl", "on a pointé « vinyl », le champ dit « %s »" % champ.text)
	_verifier(_bouton("Disquaire") != null or _bouton("Vinyle") != null, "« vinyl » ne trouve rien sur la carte")
	await _cliquer("Retour")
	_verifier(m.vue.find_children("Clavier", "", true, false).is_empty(), "le clavier reste sur la carte")
	# La tête tourne toujours, même quand le jeu dort.
	xr.regarder(0.4)
	await _images(3)
	_verifier(absf(m._cap_de_la_tete() - 0.4) < 0.02 and _regard().length() > 0.9, "le livre ouvert, la tête ne tourne plus")
	xr.regarder(0.0)
	_mains_basses()
	await _presser(DROITE, &"by_button")
	_verifier(not livre.ouvert and not t.get_tree().paused, "B ne ferme pas le livre")
	await _presser(GAUCHE, &"menu_button")
	await _jusqu_a(func() -> bool: return livre.visible, 1.5)
	_verifier(livre.ouvert and livre.page == "regne", "le bouton Menu ouvre « %s »" % (livre.page if livre.ouvert else "rien"))
	await _attendre(0.5)
	await _cliquer("Réglages")
	_verifier(t.principal.options.ouvert, "« Réglages » n'ouvre pas les réglages")
	await _cliquer("Casque")
	_verifier(t.principal.options.page == "camera", "pas de page pour le casque : « %s »" % t.principal.options.page)
	await _cliquer("Boutons")
	var noms := []
	for l: Label in t.principal.options.find_children("*", "Label", true, false):
		if l.is_visible_in_tree():
			noms.append(l.text)
	for nom in ["A", "B", "X", "Y", "Poignée gauche", "Gâchette droite"]:
		_verifier(noms.count(nom) == 1, "la page des boutons dit %d fois « %s »" % [noms.count(nom), nom])
	_mains_basses()
	await _presser(DROITE, &"by_button")
	_verifier(not t.principal.options.ouvert, "B ne ferme pas les réglages")
	if livre.ouvert:
		await _presser(DROITE, &"by_button")
	_verifier(not livre.ouvert and not t.get_tree().paused and not m.prise(), "on ne revient pas à la rue")
	# Le casque se pose sur la table : le jeu s'arrête et s'enregistre ; il revient, on reprend.
	var argent := int(s.argent)
	s.argent = 1234
	m._s_eloigner()
	_verifier(t.get_tree().paused, "casque posé, le jeu continue")
	_verifier(FileAccess.get_file_as_string(h.get_script().fichier).contains("1234"), "casque posé, le règne ne s'enregistre pas")
	m._revenir()
	_verifier(not t.get_tree().paused, "casque remis, le jeu dort encore")
	s.argent = argent


# --- Se battre ---------------------------------------------------------------------------------

func _gestes() -> void:
	var b: CanvasLayer = s.bagarre
	var a = bagarre._agent(bagarre.PLACE + Vector3(1.2, 0, 0))
	a.c.adresse = 0.0
	a.c.pause = 60.0
	s.guet.niveau = 1
	s.guet._reste = 60.0
	await _presser(DROITE, &"grip")
	_verifier(b.en_garde, "la poignée droite ne lève pas les poings")
	await _attendre(0.3)
	# La gâchette, puis un vrai geste du bras.
	for facon in ["gâchette", "bras"]:
		a.c.global_position = joueur.global_position + _regard() * 1.2
		var vie_: float = a.c.vie
		if facon == "bras":
			xr.elans[DROITE] = Vector3(0, 0, -3.2)
			await _images(3)
			xr.elans[DROITE] = Vector3.ZERO
		else:
			await _presser(DROITE, &"trigger")
		await _attendre(0.5)
		_verifier(a.c.vie < vie_ or not a.c.debout(), "un coup donné avec la main (%s) ne porte pas" % facon)
	# Les deux mains devant le visage : il pare ; la gâchette gauche aussi.
	for k in 2:
		xr.mains[k] = Transform3D(Basis(), Vector3(-0.14 if k == GAUCHE else 0.14, 1.62, -0.34))
	await _attendre(0.5)
	_verifier(b.pare, "les deux mains devant le visage ne parent pas")
	_mains_basses()
	await _attendre(0.2)
	_verifier(not b.pare, "les mains baissées, il pare encore")
	xr.presser(GAUCHE, &"trigger", 1.0)
	await _attendre(0.3)
	_verifier(b.pare, "la gâchette gauche ne pare pas")
	xr.presser(GAUCHE, &"trigger", 0.0)
	await _attendre(0.2)
	# Un coup reçu se sent dans la main.
	xr.secousses = [0, 0]
	b._intouchable = 0.0
	b._coup_adverse(a.c)
	await _images(3)
	_verifier(xr.secousses[0] + xr.secousses[1] > 0, "un coup reçu ne se sent pas")
	await _presser(DROITE, &"grip")
	_verifier(not b.en_garde, "la poignée droite ne baisse pas les poings")
	s.guet.oublier(false)
	s.guet.vider()
	b.cesser()
	# L'épée sort dans la main du joueur, à la bonne taille, et y reste quand il bouge.
	s.equipement.porter("epee")
	await _attendre(1.0)
	await _presser(DROITE, &"grip")
	_verifier(await _jusqu_a(func() -> bool: return s.equipement.degainee, 3.0), "la poignée droite ne dégaine pas")
	await _attendre(0.9)
	var lame := _dans_la_main(DROITE)
	_verifier(lame != null, "l'épée n'est pas dans la main du joueur")
	if lame:
		xr.mains[DROITE].origin = Vector3(0.3, 1.4, -0.5)
		await _images(3)
		_verifier(lame.global_position.distance_to(m.paume(DROITE)) < 0.6, "l'épée reste à %.2f m de la main" % lame.global_position.distance_to(m.paume(DROITE)))
		var l := lame.global_transform.basis.get_scale()
		_verifier(l.distance_to(s.equipement._en_main.global_transform.basis.get_scale()) < 0.05, "l'épée change de taille : %s au lieu de %s" % [l, s.equipement._en_main.global_transform.basis.get_scale()])
		_verifier(lame.layers & m.tete.cull_mask != 0, "l'épée ne se voit pas")
	_mains_basses()
	await _presser(DROITE, &"grip")
	_verifier(await _jusqu_a(func() -> bool: return not s.equipement.degainee, 3.0), "la poignée droite ne rengaine pas")
	await _images(6)
	_verifier(_dans_la_main(DROITE) == null, "l'épée rengainée reste dans la main")
	s.equipement.porter("")


## Ce que le roi tient de cette main, passé dans celle du joueur.
func _dans_la_main(k: int) -> MeshInstance3D:
	for mi: MeshInstance3D in m._reflets.values():
		if is_instance_valid(mi) and not mi.is_queued_for_deletion() and mi.is_visible_in_tree() and m.gantelets[k].dans_la_paume().is_ancestor_of(mi):
			return mi
	return null


# --- Acheter, passer une épreuve ------------------------------------------------------------------

func _etal() -> void:
	h.interieurs.entrer_direct("commerce_mangas")
	await _images(5)
	joueur.global_position = (h.interieurs.pieces["commerce_mangas"] as Node3D).to_global(MAUD)
	await _attendre(0.5)
	_verifier(h.proche == "maud", "devant Maud, on parle à « %s »" % h.proche)
	await _presser(GAUCHE, &"grip")           # la deuxième ligne de l'invite : acheter
	await _attendre(0.5)
	_verifier(s.ouvert and m.en_ville and m.prise(), "la poignée gauche n'ouvre pas l'étal de Maud")
	_sans_clavier("chez Maud")
	s.argent = 5000
	var avant := int(s.argent)
	var places := PackedVector2Array()         # chaque achat refait la liste : on ne garde que l'endroit des boutons
	for b: Button in s._liste.find_children("*", "Button", true, false):
		if b.is_visible_in_tree() and not b.disabled and m.vue.get_visible_rect().encloses(b.get_global_rect()):
			places.append(b.get_global_rect().get_center())
	for p in places:
		if int(s.argent) == avant:
			await _pointer(p)
			await _presser(DROITE, &"trigger")
	_verifier(int(s.argent) < avant, "on n'achète rien en pointant")
	await _presser(DROITE, &"by_button")
	_verifier(not s.ouvert and not m.prise(), "B ne ferme pas l'étal")
	h.interieurs.sortir_direct(true)
	await _attendre(0.5)
	# Une épreuve : B la remet à plus tard, les autres boutons ne répondent pas à la place du doigt.
	var fini := []
	h.epreuve.finie.connect(func(nom: String, reussie: bool) -> void: fini.append([nom, reussie]))
	var fiche: Dictionary = h.donnees["epreuves"]["classement_bap"]
	h.epreuve.ouvrir("classement_bap", fiche)
	await _attendre(0.3)
	_sans_clavier("dans une épreuve")
	_mains_basses()
	var etape: int = h.epreuve.etape
	for bouton in [[GAUCHE, &"ax_button"], [DROITE, &"ax_button"], [DROITE, &"trigger"]]:
		await _presser(bouton[0], bouton[1])
	_verifier(h.epreuve.ouverte and h.epreuve.etape == etape and h.epreuve.erreurs == 0, "un bouton répond tout seul à l'épreuve")
	await _presser(DROITE, &"by_button")
	_verifier(not h.epreuve.ouverte and fini.size() == 1 and not fini[0][1], "B ne remet pas l'épreuve à plus tard")
	h.epreuve.ouvrir("classement_bap", fiche)
	await _attendre(0.3)
	for p in fiche["pieces"]:
		await _cliquer("%d." % (int(p["dossier"]) + 1))
		await _attendre(0.1)
	_verifier(fini.size() == 2 and fini[1][1], "le classement ne se fait pas en pointant")
	h.dialogue.fermer()


# --- Les portes --------------------------------------------------------------------------------

func _portes() -> void:
	var inter: Node3D = h.interieurs
	inter.set("desactive", false)
	inter.entrer("commerce_1")
	# Les yeux se ferment avant que la ville disparaisse.
	var noir := 0.0
	while inter.dedans == "" and noir < 5.0:
		await _images(1)
		noir += 1.0 / 60.0
	_verifier(inter.dedans == "commerce_1", "on n'entre pas")
	_verifier(maxf(m._noir, m._rideau()) > 0.9, "on entre les yeux ouverts (%.2f)" % maxf(m._noir, m._rideau()))
	await _jusqu_a(func() -> bool: return not inter.occupe and m._noir == 0.0, 4.0)
	_verifier(m.en_ville and _ecart_au_roi() < 0.05 and absf(m.tete.global_position.y - joueur.global_position.y - YEUX) < 0.08, "dedans, la tête n'est pas celle du roi")
	_verifier(_regard().dot(Vector3.RIGHT) > 0.97, "on entre en regardant ailleurs : %s" % _regard())
	inter.sortir()
	await _jusqu_a(func() -> bool: return inter.dedans == "" and not inter.occupe, 6.0)
	await _attendre(0.5)
	_verifier(inter.dedans == "" and _ecart_au_roi() < 0.05, "on ne ressort pas")
	inter.set("desactive", true)


# --- Au spectacle --------------------------------------------------------------------------------

func _voyage() -> void:
	await aides._table_rase()
	var tr_: CanvasLayer = s.transports
	var arret: Dictionary = tr_.arrets.filter(func(a: Dictionary) -> bool: return a["nom"] == "Molière")[0]
	await aides._poser_le_roi(aides._a_cote(arret["ou"], 0.95))
	var rame: Object = aides._mobile("tram")
	await tr_.attendre(tr_.passages(arret)[0])
	rame = tr_._attendu
	await _attendre(0.2)
	_verifier(rame != null and h.agir(), "on ne monte pas dans le tram")
	_verifier(await _jusqu_a(func() -> bool: return not m.en_ville and not m._change and m._noir == 0.0, 4.0), "à bord, on reste dans la rue")
	_verifier(m.salle.visible and not m.vue.disable_3d and m.get_viewport().world_3d == m._monde_salle, "le petit théâtre ne montre rien")
	_verifier(t.principal.get_viewport().get_camera_3d() == joueur.camera, "la toile montre autre chose que le voyage")
	var toile: Vector2 = m.ecran.point_du_monde(m.tete.global_position + -m.tete.global_basis.z * 3.0)
	_verifier(toile.distance_to(Vector2(640, 360)) < 260.0, "la toile n'est pas droit devant : on regarde %s" % toile)
	# Rien ne bouge autour du joueur, même quand la rame file.
	var siege: Transform3D = m.support.global_transform
	rame.pause = 0.05
	await _attendre(2.0)
	_verifier(m.support.global_transform.is_equal_approx(siege), "au spectacle, le fauteuil bouge")
	# Ce que propose la deuxième ligne se fait aussi du fauteuil : dormir jusqu'à l'arrêt.
	tr_.controle = true          # pas de contrôle pendant cet essai
	_verifier(await _jusqu_a(func() -> bool: return tr_.proposition() == "fermer les yeux", 5.0), "à bord, on ne propose pas de fermer les yeux")
	_sans_clavier("à bord du tram")
	await _attendre(0.3)
	await _presser(GAUCHE, &"grip")
	_verifier(s.ouvert, "la poignée gauche ne propose pas de dormir")
	await _presser(DROITE, &"by_button")
	_verifier(not s.ouvert and h.a_bord == rame, "B ne referme pas la liste des arrêts")
	await _presser(GAUCHE, &"grip")
	await _attendre(0.3)
	await _cliquer("Me réveiller là")
	_mains_basses()
	_verifier(tr_.occupe, "l'arrêt pointé, il ne s'endort pas")
	_verifier(await _jusqu_a(func() -> bool: return not tr_.occupe, 20.0), "il ne se réveille pas")
	_verifier(not m.en_ville and h.a_bord == rame, "réveillé, il n'est plus à bord")
	# Le livre s'ouvre aussi en route.
	await _presser(GAUCHE, &"by_button")
	_verifier(await _jusqu_a(func() -> bool: return t.principal.menu.ouvert, 1.5), "à bord, Y n'ouvre pas le livre")
	await _attendre(0.2)
	await _presser(DROITE, &"by_button")
	_verifier(not t.principal.menu.ouvert, "à bord, B ne ferme pas le livre")
	# Se tourner n'importe où, puis se recentrer : la toile revient devant.
	xr.regarder(1.2)
	await _images(2)
	await _presser(DROITE, &"primary_click")
	toile = m.ecran.point_du_monde(m.tete.global_position + -m.tete.global_basis.z * 3.0)
	_verifier(toile.distance_to(Vector2(640, 360)) < 260.0, "recentré, on regarde %s de la toile" % toile)
	xr.regarder(0.0)
	aides._a_l_arret(rame, rame.arret)
	await _attendre(0.3)
	_verifier(h.agir() and h.a_bord == null, "on ne descend pas")
	_verifier(await _jusqu_a(func() -> bool: return m.en_ville and not m._change and m._noir == 0.0, 4.0), "descendu, on reste au théâtre")
	_verifier(_ecart_au_roi() < 0.05 and not m.salle.visible and m.vue.disable_3d, "sur le quai, la tête est à %.2f m du roi" % _ecart_au_roi())
	# Le mode photo : la caméra vole, on la regarde du fauteuil ; B en sort.
	t.principal.photo.entrer()
	_verifier(await _jusqu_a(func() -> bool: return not m.en_ville and not m._change, 4.0), "le mode photo reste dans la rue")
	await _images(6)
	_sans_clavier("en mode photo")
	await _presser(DROITE, &"by_button")
	_verifier(not t.principal.photo.actif, "B ne sort pas du mode photo")
	_verifier(await _jusqu_a(func() -> bool: return m.en_ville and not m._change, 4.0), "après la photo, on reste au théâtre")


# --- Sous terre ----------------------------------------------------------------------------------

func _dessous() -> void:
	var d: Node = h.dessous
	d.arriver_a(Dessous.au_long("g_baudriere_bas", 8.0)[0], Dessous.au_long("g_baudriere_bas", 9.0)[1])
	await _attendre(1.0)
	_verifier(d.dedans() and m.en_ville and d.lanterne.active, "on ne descend pas dans les yeux du roi")
	_verifier(_ecart_au_roi() < 0.05 and m.tete.global_position.y > 600.0, "la tête est restée en ville")
	_verifier(m.tete.global_position.y - joueur.global_position.y < 1.70, "la tête cogne la voûte")
	var lampe := _dans_la_main(GAUCHE)
	_verifier(lampe != null, "la lanterne n'est pas dans la main gauche")
	# On la lève : la lumière suit la main, et la lanterne pend toujours droit.
	xr.mains[GAUCHE] = Transform3D(Basis(Vector3.BACK, 1.1), Vector3(-0.25, 1.55, -0.45))
	await _attendre(0.5)
	_verifier(d.lanterne._lampe.global_position.distance_to(m.paume(GAUCHE)) < 0.6, "la lumière reste à %.2f m de la main" % d.lanterne._lampe.global_position.distance_to(m.paume(GAUCHE)))
	if lampe:
		_verifier(lampe.global_basis.y.normalized().y > 0.9, "la lanterne se couche avec la main : %s" % lampe.global_basis.y)
	d.sortir_direct()
	await _attendre(0.6)
	_verifier(_dans_la_main(GAUCHE) == null and _ecart_au_roi() < 0.05, "remonté, il tient encore sa lanterne")


# --- La ville se rebâtit --------------------------------------------------------------------------

func _rebatir() -> void:
	var ancien: int = t.principal.get_instance_id()
	s.argent = 777
	h.sauvegarder()
	t.principal._rebatir()
	_verifier(await _jusqu_a(func() -> bool: return m.principal != null and m.principal.get_instance_id() != ancien, 20.0), "la ville ne se rebâtit pas")
	_verifier(Casque.porte == m and not m.en_ville, "la monture part avec la ville")
	t.principal = m.principal
	_verifier(await _jusqu_a(func() -> bool: return m.principal.histoire != null and m.principal.histoire.pret, 30.0), "le règne ne reprend pas")
	_reprendre(m.principal.histoire)
	t.joueur = joueur
	_verifier(await _jusqu_a(func() -> bool: return m.en_ville and not m._change and m._noir == 0.0, 6.0), "rebâtie, la ville reste noire")
	_verifier(int(s.argent) == 777 and _ecart_au_roi() < 0.05, "rebâtie, la ville a oublié le roi (%d écus, tête à %.2f m)" % [int(s.argent), _ecart_au_roi()])


# --- L'écran très net, et le compteur --------------------------------------------------------------

func _ecran() -> void:
	const Q := preload("res://scripts/qualite.gd")
	_verifier(not m.ecran.couche_possible() and m.ecran.couche == null and m.ecran._toile_du_decor.visible, "sans vrai casque, l'écran n'est plus dans le décor")
	m.changer_d_ecran()
	_verifier(m.ecran._toile_du_decor.visible, "le secours a caché l'écran")
	Q.casque["compteur"] = true
	m.regler_l_ecran()
	await _attendre(1.4)
	_verifier(m._compteur.visible and "images/s" in m._compteur._mots.text, "le compteur n'écrit rien : « %s »" % m._compteur._mots.text)
	Q.casque["compteur"] = false
	m.regler_l_ecran()
	_verifier(not m._compteur.visible, "le compteur reste affiché")
	# Au spectacle, la toile remplit le regard sans le déborder.
	var large := rad_to_deg(2.0 * atan(m.Salle.LARGEUR * 0.5 / (m.Salle.SIEGE.z - m.Salle.TOILE.z)))
	_verifier(large > 68.0 and large < 80.0, "la toile occupe %.0f degrés" % large)
