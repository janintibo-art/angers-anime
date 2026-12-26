extends RefCounted
## Tests des délits (v31) : plan des rues, police, cachettes, arrestation, combat, impôt,
## Écorcheurs et livraisons de Griotte. Appelé par test_auto.gd avec --delits-seuls ; à lancer
## avec « --headless --fixed-fps 60 », le temps du jeu y passe bien plus vite que le vrai.

const Plan := preload("res://scripts/plan.gd")
const Combattant := preload("res://scripts/combattant.gd")
const Guet := preload("res://scripts/guet.gd")
const Bagarre := preload("res://scripts/bagarre.gd")

const Relief := preload("res://scripts/relief.gd")

var PLACE := Relief.au_sol(Vector3(300.5, 0, -80.5), 0.1)   # au large, sur le Ralliement
var t: Node             # test_auto.gd
var h: Node             # l'histoire
var s: CanvasLayer      # la survie
var g: CanvasLayer
var b: CanvasLayer
var joueur: CharacterBody3D


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	g = s.guet
	b = s.bagarre
	joueur = h.joueur
	Bagarre.sans_bande = true
	h.drapeaux["guet_explique"] = true
	var parties := {"plan": _plan, "police": _police, "cachettes": _cachettes, "arrestation": _arrestation,
		"combat": _combat, "impot": _impot, "bande": _bande, "trafic": _trafic, "sauvegarde": _sauvegarde}
	var voulues := PackedStringArray()   # --parties=police,combat : seulement celles-là
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await _table_rase()
			await (parties[nom] as Callable).call()
			print("delits : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

func _attendre(secondes: float) -> void:
	for f in int(secondes * 60.0):
		await t.get_tree().physics_frame


## Attend qu'une condition soit vraie ; faux si elle ne l'est pas à temps.
func _jusqu_a(condition: Callable, secondes: float) -> bool:
	for f in int(secondes * 60.0):
		if condition.call():
			return true
		await t.get_tree().physics_frame
	return condition.call()


## Remet la ville au calme et le roi debout au milieu de la place, sans rien dans les mains.
func _table_rase() -> void:
	if String(h.interieurs.dedans) != "":
		h.interieurs.sortir_direct(true)
	if joueur.assis:
		joueur.se_lever(false)   # il était resté dans sa cachette
	g.oublier(false)
	g.vider()
	g._prochaine_ronde = INF   # pas de ronde de hasard au milieu d'un essai
	b.cesser()
	for c in b.bande:
		if is_instance_valid(c):
			c.queue_free()
	b.dignite = 100.0
	s.charger({"faim": 80, "energie": 90, "argent": 3000, "sac": {}, "ecus_vendus": 0})
	s.larcin.delits = 0
	s.larcin.dettes.clear()
	s.trafic.charger({})
	joueur.global_position = PLACE
	joueur.velocity = Vector3.ZERO
	await _attendre(0.6)


func _agent(a: Vector3, chef := false) -> Object:
	var agent = g._creer_agent(Plan.centre(Plan.libre_pres_de(Plan.case_de(a), 3)), chef)
	agent.ronde = false
	return agent


## Le roi se tourne vers ce point, comme quand le joueur y regarde.
func _face_a(p: Vector3) -> void:
	var d := p - joueur.global_position
	joueur.lacet = atan2(-d.x, -d.z)
	joueur.corps_visuel.rotation.y = joueur.lacet


func _passant(femme: bool) -> Object:
	for m in t.principal.get_node("Vie").mobiles:
		if m.sorte == "passant" and not m.enfant and m.modele != null and m.noeud.visible and m.geste == "" and not b._imposes.has(m.get_instance_id()) \
				and (String(m.fiche) in Bagarre.PASSANTES) == femme and not s.trafic.est_client(m):
			return m
	return null


## Place le roi devant ce passant, qui s'arrête.
func _aborder(m: Object, distance := 1.3) -> void:
	m.pause = 5.0
	var q: Vector3 = m.noeud.global_position
	var c: Variant = Plan.libre_pres_de(Plan.case_de(q + Vector3(distance, 0, 0)), 3)
	joueur.global_position = (Plan.centre(c) if c != null else q + Vector3(distance, 0, 0)) + Vector3(0, 0.1, 0)
	joueur.velocity = Vector3.ZERO
	_face_a(q)
	await _attendre(0.3)


# --- Le plan des rues -------------------------------------------------------------------------

func _plan() -> void:
	t._verifier(Plan.charger(), "le plan des piétons est illisible")
	var espace := joueur.get_world_3d().direct_space_state
	var q := PhysicsShapeQueryParameters3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.30
	capsule.height = 1.7
	q.shape = capsule
	q.collision_mask = 1
	var exclus: Array[RID] = []
	for m in t.principal.get_node("Vie").mobiles:   # ce qui bouge n'est pas un mur
		if m.corps:
			exclus.append((m.corps as CollisionObject3D).get_rid())
	var gare: Node3D = t.principal.gare
	exclus.append_array(gare.corps_du_train())
	q.exclude = exclus
	var alea := RandomNumberGenerator.new()
	alea.seed = 49
	var libres := 0
	var fausses := 0
	for k in 60000:
		var c := Vector2i(Plan._x0 + alea.randi() % Plan._largeur, Plan._z0 + alea.randi() % Plan._hauteur)
		if not Plan.libre(c):
			continue
		libres += 1
		q.transform = Transform3D(Basis(), Vector3(c.x + 0.5, 1.05 + gare.hauteur_du_sol(Plan.centre(c)), c.y + 0.5))
		if not espace.intersect_shape(q, 1).is_empty():
			fausses += 1
	print("plan des rues : %d cases libres essayées, %d dans un mur" % [libres, fausses])
	t._verifier(libres > 5000 and fausses * 200 < libres, "le plan des rues ne correspond plus aux murs : relancer outils/plan/fabriquer_plan.gd")
	# De la place au poste, et chez Griotte, on va à pied sans traverser un mur.
	var plan := Plan.new()
	plan.suivre(PLACE.lerp(h.IMPASSE, 0.5))
	for but in [h.interieurs.portes["commerce_guet"], {"x": h.IMPASSE.x - 1.5, "z": h.IMPASSE.z - 1.5, "nx": 0.0, "nz": 0.0}]:
		var fin := Vector3(float(but["x"]) + float(but["nx"]) * 1.6, 0, float(but["z"]) + float(but["nz"]) * 1.6)
		var chemin := plan.chemin(PLACE, fin)
		t._verifier(not chemin.is_empty() and Plan.longueur(PLACE, chemin) < 220.0, "pas de chemin à pied jusqu'à %s" % fin)
		var ici := PLACE
		for p in chemin:
			var r := PhysicsRayQueryParameters3D.create(ici + Vector3(0, 0.9, 0), p + Vector3(0, 0.9, 0), 1, exclus)
			t._verifier(espace.intersect_ray(r).is_empty(), "le chemin traverse un mur entre %s et %s" % [ici, p])
			ici = p
	# À l'ouest de la carte (abscisses négatives) aussi, les murs comptent.
	plan.suivre(Vector3(-166.5, 0, 146.6))
	t._verifier(plan._grille.is_point_solid(Vector2i(-191, 141)) and not plan._grille.is_point_solid(Vector2i(-187, 141)), "les murs de l'ouest manquent au plan")


# --- La police ----------------------------------------------------------------------------------

func _police() -> void:
	# En temps normal : une ronde passe, et on peut la saluer.
	g._prochaine_ronde = 0.0
	t._verifier(await _jusqu_a(func() -> bool: return not g.agents.is_empty(), 25.0), "aucune ronde ne passe")
	if not g.agents.is_empty():
		# Un habitant qui passe au même instant se propose avant l'agent : on se remet à côté de lui, comme le ferait un joueur.
		var vu := []
		for essai in 6:
			joueur.global_position = g.agents[0].c.global_position + Vector3(1.2 if essai % 2 == 0 else -1.2, 0.1, 0)
			await _attendre(0.2 + 0.8 * essai)
			vu = h._curiosite_proche()
			if vu.size() > 0 and vu[0] == "agent_guet":
				break
		t._verifier(vu.size() > 0 and vu[0] == "agent_guet", "on ne peut pas saluer la ronde (à la place : %s)" % [vu.slice(0, 2)])
	g.vider()
	joueur.global_position = PLACE
	await _attendre(0.3)
	# Un délit vu : deux agents arrivent, le voient, et courent vers lui.
	s.larcin.denoncer(1, null, true)
	t._verifier(g.niveau == 1 and s.larcin.delits == 1, "le délit n'est pas compté")
	await _attendre(0.2)
	t._verifier(not h.panneau_objectif.text.contains("F1"), "le rappel des touches reste affiché pendant la poursuite")
	t._verifier(await _jusqu_a(func() -> bool: return g.agents.size() == 2, 20.0), "les deux agents n'arrivent pas")
	t._verifier(await _jusqu_a(func() -> bool: return g.vu, 40.0), "les agents ne voient pas le roi au milieu de la place")
	t._verifier(await _jusqu_a(func() -> bool: return g.agents.any(func(a) -> bool: return a.c.global_position.distance_to(joueur.global_position) < 6.0), 30.0), "les agents n'approchent pas")
	# Il disparaît : ils le cherchent, puis l'oublient.
	joueur.global_position = Plan.centre(Plan.libre_pres_de(Plan.case_de(PLACE + Vector3(-95, 0, 60)), 12)) + Vector3(0, 0.1, 0)
	for a in g.agents:   # ils regardent sept fois par seconde : pas question qu'ils le voient se téléporter
		a.voit = false
		a.regard_a = g._temps + 0.2
	g.dernier = PLACE
	t._verifier(await _jusqu_a(func() -> bool: return g.niveau == 0, 60.0), "le guet n'oublie jamais")
	t._verifier(not g.arrestation and g.agents.all(func(a) -> bool: return a.part), "les agents ne rentrent pas")
	await _attendre(0.2)
	t._verifier(s._tactile() or h.panneau_objectif.text.contains("F1"), "le rappel des touches ne revient pas")
	# Un deuxième délit pendant l'alerte la fait monter ; en mode boutique ils attendent dehors.
	s.larcin.denoncer(1, null, true)
	await _attendre(6.5)
	s.larcin.denoncer(1, null, true)
	t._verifier(g.niveau == 2, "un second délit ne fait pas monter l'alerte")
	# Livre ouvert : tout le monde s'arrête.
	s.ouvrir()
	t._verifier(t.principal.menu.ouvert, "le sac ne s'ouvre pas pendant la poursuite")
	await _attendre(0.2)
	var ou: Array = g.agents.map(func(a) -> Vector3: return a.c.global_position)
	await _attendre(0.5)
	var bouge := false
	for k in mini(ou.size(), g.agents.size()):
		bouge = bouge or (ou[k] as Vector3).distance_to(g.agents[k].c.global_position) > 0.05
	t._verifier(not bouge, "la poursuite continue pendant que le sac est ouvert")
	t.principal.menu.fermer()
	# Évanoui de faim en pleine course : on ne l'arrête pas en plus, et l'affaire est oubliée.
	s.faim = 0.0
	s.energie = 0.0
	t._verifier(await _jusqu_a(func() -> bool: return s.malaise, 3.0), "le roi ne s'évanouit plus")
	t._verifier(await _jusqu_a(func() -> bool: return not s.malaise, 8.0), "le roi ne se réveille plus")
	t._verifier(g.niveau == 0 and g.agents.is_empty() and not g.arrestation and not joueur.bloque, "la police profite de l'évanouissement")


func _cachettes() -> void:
	for sorte in ["massif", "banc"]:
		await _table_rase()
		var liste := []
		for cle in h.grille:
			for f in h.grille[cle]:
				if f[0] == sorte and (sorte == "banc" or f[2] >= h.MASSIF_ASSEZ_GRAND):
					liste.append(f)
		liste.sort_custom(func(x: Array, y: Array) -> bool: return (x[1] as Vector3).distance_to(PLACE) < (y[1] as Vector3).distance_to(PLACE))
		t._verifier(liste.size() > 20, "trop peu de cachettes : %d %ss" % [liste.size(), sorte])
		var ou: Vector3 = liste[0][1]
		joueur.global_position = Plan.centre(Plan.libre_pres_de(Plan.case_de(ou + Vector3(1, 0, 0)), 4)) + Vector3(0, 0.1, 0)
		await _attendre(0.4)
		t._verifier(not h._cachette_proche(), "on se cache sans être recherché")
		g.signaler(1)
		await _attendre(0.3)
		t._verifier(h._cachette_proche() and h.agir() and joueur.cachette == sorte and g.cache(), "le roi ne se cache pas (%s)" % sorte)
		t._verifier(await _jusqu_a(func() -> bool: return g.niveau == 0, 80.0) and not g.arrestation, "caché (%s), le roi n'est pas oublié" % sorte)
		h.agir()
		await _attendre(0.5)
		t._verifier(not joueur.assis and joueur.cachette == "" and not joueur.bloque, "le roi ne sort pas de sa cachette (%s)" % sorte)
	# Un agent qui s'attarde devant la cachette finit par comprendre.
	g.signaler(1)
	await _attendre(0.3)
	h.agir()
	var a = _agent(joueur.global_position + Vector3(1, 0, 0))
	for f in 150:
		a.c.global_position = joueur.global_position + joueur.corps_visuel.global_basis.x * 1.0
		a.c.arreter()
		await t.get_tree().physics_frame
		if not g.cache():
			break
	t._verifier(not g.cache() and joueur.cachette != "", "personne ne trouve jamais une cachette")


func _arrestation() -> void:
	s.argent = 1500
	s.larcin.delits = 2
	s.ajouter("guignolet")
	s.ajouter("guignolet")
	# Il est en selle sur un cheval de la caserne (v52) : arrêté, il met pied à terre, et le guet ramène le cheval.
	var ecurie: Node3D = h.ecurie
	var ici := joueur.global_position
	ecurie.charger({"vols": 1, "dehors": {"pioche": [ici.x, ici.y, ici.z, 0.0, 1]}, "monte": "pioche"})
	t._verifier(await _jusqu_a(func() -> bool: return ecurie.en_selle(), 2.0), "le roi n'est pas en selle sur la place")
	b.appeler_la_bande()
	g.signaler(1, null, true)
	_agent(PLACE + Vector3(3, 0, 0))
	t._verifier(await _jusqu_a(func() -> bool: return g.arrestation, 15.0), "les agents n'arrêtent pas le roi")
	t._verifier(not ecurie.en_selle() and joueur.cheval == null and is_equal_approx((joueur._forme.shape as CapsuleShape3D).height, 1.75), "arrêté, le roi reste en selle")
	t._verifier(b.phase in ["", "depart"], "les Écorcheurs attendent un roi menotté")
	t._verifier(await _jusqu_a(func() -> bool: return h.dialogue.ouvert, 20.0), "la Brigadière ne dit rien")
	t._verifier(String(h.interieurs.dedans) == Guet.POSTE and g.agents.is_empty() and g.niveau == 0, "le roi n'est pas au poste")
	t._verifier(ecurie.betes[0].chez_lui and not ecurie.betes[0].vole and ecurie.dans_le_manege(ecurie.betes[0].modele.global_position), "le guet ne ramène pas le cheval volé à la caserne")
	t._verifier(not s.sac.has("guignolet") and int(s.larcin.dettes.get("griotte", 0)) == 1000, "les bouteilles ne sont pas confisquées")
	await t._derouler(h, 0)   # « René. D'Anjou. Roi. », puis payer
	await _attendre(0.3)
	t._verifier(s.argent == 500 and s.larcin.delits == 0 and not h.drapeaux.has("arrete") and not joueur.bloque, "l'amende n'est pas payée")
	# Sans un sou, seule la corvée est proposée ; et entrer au poste recherché, c'est se livrer.
	h.interieurs.sortir_direct(true)
	joueur.global_position = PLACE
	s.argent = 0
	s.larcin.delits = 1
	await _attendre(0.3)
	t._verifier(String(h.bandeau.text).contains("Pioche") and String(h.bandeau.text).contains("Guet"), "en sortant du poste, nul ne dit au roi où est son cheval (« %s »)" % h.bandeau.text)
	g.signaler(2, null, true)
	h.interieurs.entrer_direct(Guet.POSTE)
	t._verifier(await _jusqu_a(func() -> bool: return h.dialogue.ouvert, 5.0) and g.niveau == 0, "se livrer au poste ne marche pas")
	var energie: float = s.energie
	# La Brigadière l'a déjà vu : elle passe les présentations.
	h.dialogue.avancer(true)
	t._verifier(h.dialogue._choix_de(h.dialogue.noeuds["b"]).size() == 2, "on propose de payer à un roi sans le sou")
	await t._derouler(h, 0)
	await _attendre(0.3)
	t._verifier(s.larcin.delits == 0 and s.energie < energie - 20.0, "la corvée de képis ne compte pas")


# --- La bagarre -------------------------------------------------------------------------------------

func _combat() -> void:
	h._unhandled_input(InputEventKey.new())
	s.equipement.basculer()   # R, sans arme : les poings
	t._verifier(b.en_garde and b.menacant() and b.se_defend(), "le roi ne lève pas les poings")
	await _attendre(0.2)
	t._verifier(joueur.posture == "garde", "le roi n'est pas en garde")
	# Un coup de poing porte ; trois de suite pèsent quatre ; puis les étoiles.
	var a = _agent(PLACE + Vector3(1.2, 0, 0))
	a.c.adresse = 0.0
	g.niveau = 1
	g._reste = 14.0
	a.c.pause = 60.0
	for k in 3:
		a.c.global_position = joueur.global_position + Vector3(1.2, 0, 0)
		_face_a(a.c.global_position)
		var vie: float = a.c.vie
		b.poing()
		await _attendre(0.45)
		t._verifier(a.c.vie == vie - (2.0 if k == 2 else 1.0) or not a.c.debout(), "le coup %d ne porte pas (%s puis %s)" % [k + 1, vie, a.c.vie])
	t._verifier(not a.c.debout() and g.niveau >= 2, "trois coups n'assomment pas un agent")
	a.c._reste = 0.1
	await _attendre(0.3)
	t._verifier(a.c.debout() and a.c.vie > 0.0, "l'agent assommé ne se relève pas")
	# Un coup reçu sans garde, puis paré, puis paré au bon moment.
	b.dignite = 100.0
	for cas in ["nu", "pare", "parfait"]:
		await _attendre(0.8)
		b._intouchable = 0.0
		a.c.etat = Combattant.Etat.LIBRE
		a.c.global_position = joueur.global_position + Vector3(1.2, 0, 0)
		a.c.look_at(Vector3(joueur.global_position.x, a.c.global_position.y, joueur.global_position.z))
		_face_a(a.c.global_position)
		var avant: float = b.dignite
		b.pare = cas != "nu"
		b._voulu_parer = cas != "nu"
		b._depuis_parade = 1.0 if cas == "pare" else 0.05
		b._parade_nette = true
		b._coup_adverse(a.c)
		var perdu: float = avant - b.dignite
		b._voulu_parer = false
		b.pare = false
		match cas:
			"nu": t._verifier(is_equal_approx(perdu, a.c.force), "un coup reçu coûte %s de dignité" % perdu)
			"pare": t._verifier(is_equal_approx(perdu, a.c.force * Bagarre.PART_PAREE), "un coup paré coûte %s" % perdu)
			"parfait": t._verifier(perdu == 0.0 and a.c.etat == Combattant.Etat.ETOURDI, "la parade parfaite n'étourdit pas")
	# Face à deux agents bien vivants, un roi qui ne fait rien finit par être emmené.
	g.vider()
	g.niveau = 2
	g._reste = 22.0
	for k in 2:
		_agent(PLACE + Vector3(2.5, 0, 2.0 * k - 1.0))
	b.en_garde = true
	b.dignite = 30.0
	t._verifier(await _jusqu_a(func() -> bool: return g.arrestation, 40.0), "vaincu, le roi n'est pas arrêté")
	t._verifier(await _jusqu_a(func() -> bool: return h.dialogue.ouvert, 20.0), "vaincu, le roi n'arrive pas au poste")
	t._verifier(not b.en_garde and b.adversaires.is_empty(), "le combat continue au poste")
	await t._derouler(h, 1)
	t._verifier(s.equipement.interdit_ici(true) == "pas_ici_poings", "on boxe la Brigadière")


func _impot() -> void:
	b.basculer_garde()
	var m = _passant(false)
	await _aborder(m)
	b.en_garde = true
	await _attendre(0.1)
	t._verifier(b.proposition() == "lever l'impôt", "on ne propose pas l'impôt")
	var avant: int = s.argent
	b._imposes[m.get_instance_id()] = b._temps + 600.0
	b.subir_l_impot(m, "paie", null, false)
	t._verifier(s.argent >= avant + 100, "celui qui paie ne donne rien")
	avant = s.argent
	b.racketter(m)
	t._verifier(s.argent == avant, "le même passant paie deux fois")
	t._verifier(g.niveau == 0, "le guet vient sans témoin")
	m = _passant(false)
	await _aborder(m)
	b.subir_l_impot(m, "appelle", null, false)
	t._verifier(g.niveau == 1 and m.geste == "telephone", "la victime n'appelle pas le guet")
	b.subir_l_impot(m, "riposte", null, false)
	t._verifier(b.adversaires.is_empty(), "un homme sort son sac à main")
	g.oublier(false)
	g.vider()
	# La dame au sac à main : elle prend la place du passant, puis la lui rend.
	m = _passant(true)
	await _aborder(m)
	b.en_garde = true
	b._imposes[m.get_instance_id()] = b._temps + 600.0
	b.subir_l_impot(m, "riposte", null, false)
	t._verifier(b.adversaires.size() == 1 and not m.noeud.visible, "la passante ne se fâche pas")
	var elle: Node3D = b.adversaires[0]
	_face_a(elle.global_position)
	elle.global_position = joueur.global_position + Basis(Vector3.UP, joueur.lacet) * Vector3(0, 0, -1.2)
	b.toucher(9.0, 1.75, "PAF !")
	t._verifier(not elle.debout() and b.adversaires.is_empty(), "la passante est invincible")
	var debut: float = b._temps
	t._verifier(await _jusqu_a(func() -> bool: return m.noeud.visible, 20.0) and m.corps.collision_layer == 1, "la passante ne reprend pas son chemin")
	print("la passante reprend son chemin en %.1f s" % (b._temps - debut))
	# Si le roi file, elle se lasse et retourne d'où elle venait.
	m = _passant(true)
	await _aborder(m)
	b.en_garde = true
	b.subir_l_impot(m, "riposte", null, false)
	var place: Vector3 = m.noeud.global_position
	await _attendre(1.0)
	joueur.global_position = Plan.centre(Plan.libre_pres_de(Plan.case_de(place + Vector3(30, 0, 10)), 12)) + Vector3(0, 0.1, 0)
	t._verifier(await _jusqu_a(func() -> bool: return b.adversaires.is_empty(), 3.0), "la passante court après le roi sans jamais se lasser")
	t._verifier(await _jusqu_a(func() -> bool: return m.noeud.visible, 25.0) and m.corps.collision_layer == 1 and b._remplaces.is_empty(), "la passante ne rentre pas chez elle")
	# Un coup perdu assoit un passant et réveille le quartier.
	m = _passant(false)
	await _aborder(m, 1.0)
	b.en_garde = true
	var reputation: int = h.reputation
	b.heurter(m)
	t._verifier(m.geste == "assomme" and h.reputation < reputation and g.niveau == 2, "un passant assommé ne fait pas d'histoires")
	t._verifier(await _jusqu_a(func() -> bool: return m.geste == "", 9.0), "le passant reste assis")


func _bande() -> void:
	s.argent = 3000
	t._verifier(await _jusqu_a(func() -> bool: return b.appeler_la_bande(), 5.0) and b.bande.size() == 2, "les Écorcheurs ne viennent pas")
	t._verifier(await _jusqu_a(func() -> bool: return b.phase == "sommation", 45.0), "les Écorcheurs n'abordent pas le roi")
	t._verifier(b.proposition().begins_with("payer") and b.rancon() == 600, "la rançon n'est pas proposée")
	t._verifier(b.accepter() and s.argent == 2400 and b.phase == "depart", "payer ne calme pas la bande")
	t._verifier(await _jusqu_a(func() -> bool: return b.phase == "", 60.0) and b.bande.is_empty(), "la bande reste")
	# Une ronde qui passe les fait décamper.
	t._verifier(await _jusqu_a(func() -> bool: return b.appeler_la_bande(), 5.0), "les Écorcheurs ne viennent plus")
	_agent(b.bande[0].global_position + Vector3(4, 0, 0)).ronde = true
	t._verifier(await _jusqu_a(func() -> bool: return b.phase == "depart", 2.0), "les Écorcheurs n'ont pas peur du guet")
	g.vider()
	for c in b.bande:
		c.queue_free()
	await _attendre(0.3)
	# La fois d'après, on se bat.
	t._verifier(await _jusqu_a(func() -> bool: return b.appeler_la_bande(), 5.0), "les Écorcheurs ne reviennent pas")
	t._verifier(await _jusqu_a(func() -> bool: return b.phase == "sommation", 45.0), "la bande n'aborde plus le roi")
	b.basculer_garde()
	t._verifier(await _jusqu_a(func() -> bool: return b.phase == "combat" and b.adversaires.size() == 2, 3.0), "les Écorcheurs ne se battent pas")
	b._intouchable = INF
	for c in b.bande.duplicate():
		c.recevoir(9.0, joueur.global_position)
		b._touche(c, true)
	b._intouchable = 0.0
	t._verifier(b.phase == "depart" and s.argent > 2400 and h.drapeaux.has("ecorcheurs_battus"), "battre la bande ne rapporte rien")
	for c in b.bande:
		c.queue_free()
	await _attendre(0.3)
	# Et s'il perd, sa bourse s'allège.
	t._verifier(await _jusqu_a(func() -> bool: return b.appeler_la_bande(), 5.0), "les Écorcheurs ne reviennent pas une troisième fois")
	s.argent = 1000
	b._combattre()
	b._vaincu(b.bande[0])
	t._verifier(s.argent == 700 and joueur.bloque, "battu, le roi garde tout")
	t._verifier(await _jusqu_a(func() -> bool: return not joueur.bloque, 8.0) and b.dignite >= 45.0, "le roi battu ne se relève pas")


func _trafic() -> void:
	var tr = s.trafic
	joueur.global_position = h.pnj["griotte"].global_position + Vector3(-1.4, 0.2, -1.2)
	await _attendre(0.5)
	t._verifier(h.proche == "griotte" and h.agir(), "on ne peut pas parler à Griotte")
	await t._derouler(h, 0)
	await _attendre(0.3)
	t._verifier(tr.etat == "livraison" and tr.restantes() == 3, "Griotte ne donne pas ses bouteilles")
	t._verifier(await _jusqu_a(func() -> bool: return tr.clients.size() == 3, 6.0), "il n'y a pas trois clients : %d" % tr.clients.size())
	var avant: int = s.argent
	while not tr.clients.is_empty():
		var c = tr.clients[0]
		c.civil = false
		await _aborder(c.m)
		t._verifier(h._curiosite_proche()[0] == "client" and h.agir(), "on ne peut pas livrer")
		await _attendre(0.2)
	t._verifier(s.argent == avant + 1200 and tr.etat == "prime" and tr.restantes() == 0, "les livraisons ne sont pas payées")
	t._verifier(h._condition("survie:prime_entiere"), "la prime n'est pas due")
	h.parler("griotte")
	await t._derouler(h, 0)
	await _attendre(0.2)
	t._verifier(s.argent == avant + 1800 and tr.etat == "" and tr.tournees == 1, "la prime n'est pas versée")
	# Deuxième tournée : une bouteille bue, un agent en civil, une ardoise.
	tr.commencer()
	s.consommer("guignolet")
	t._verifier(tr.restantes() == 3 or int(s.larcin.dettes.get("griotte", 0)) == 500, "boire la marchandise ne se paie pas")
	if tr.restantes() == 3:
		s.retirer("guignolet")
		tr.perdre(1)
	t._verifier(await _jusqu_a(func() -> bool: return tr.clients.size() == 2, 6.0), "les clients de la deuxième tournée manquent")
	var c2 = tr.clients[0]
	c2.civil = true
	await _aborder(c2.m)
	avant = s.argent
	tr.livrer(c2.m)
	t._verifier(g.niveau == 2 and s.argent == avant, "l'agent en civil paie sa bouteille")
	g.oublier(false)
	g.vider()
	c2 = tr.clients[0]
	c2.civil = false
	await _aborder(c2.m)
	tr.livrer(c2.m)
	t._verifier(tr.etat == "prime" and h._condition("survie:dette_griotte") and not h._condition("survie:prime_entiere"), "l'ardoise de Griotte est vide")
	avant = s.argent
	h.parler("griotte")
	await t._derouler(h, 0)
	await _attendre(0.2)
	t._verifier(s.argent == avant - 500 and tr.etat == "" and s.larcin.dettes.is_empty(), "la dette n'est pas réglée")


func _sauvegarde() -> void:
	var tr = s.trafic
	tr.commencer()
	s.larcin.delits = 3
	h.sauvegarder()
	var garde: Dictionary = h._lire_sauvegarde().get("survie", {})
	tr.charger({})
	s.charger(garde)
	t._verifier(tr.etat == "livraison" and tr.restantes() == 3 and s.larcin.delits == 3, "le trafic ou le casier n'est pas sauvegardé")
	s.charger({"trafic": {"etat": 12, "perdues": "x"}})   # une sauvegarde abîmée ne casse rien
	t._verifier(tr.restantes() == 0, "une sauvegarde abîmée laisse des bouteilles")
