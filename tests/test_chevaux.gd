extends "res://tests/test_gens.gd"
## Tests des chevaux de la caserne (v52) : le manège est en place et ses lices arrêtent, chaque cheval se monte et se quitte,
## on en vole un, on sort par le portail (un délit), le planton court, renonce ou rattrape, on rend le cheval, on saute la
## lice, la partie se sauve et se reprend en selle, et rien n'emmène le roi ailleurs sans qu'il mette pied à terre.
## Appelé par test_auto.gd avec --chevaux-seuls ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=donnees,manege,montures,vol,saut,planton,reprise,garde_fous,portes,flanerie,carte : seulement celles-là.

const Ecurie := preload("res://scripts/ecurie.gd")
const Cheval := preload("res://scripts/cheval.gd")
const Coins := preload("res://scripts/coins.gd")
const Emprises := preload("res://scripts/emprises.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Paquet := preload("res://scripts/paquet.gd")
const Casque := preload("res://scripts/casque.gd")
const Parties := preload("res://scripts/parties.gd")

## Par où fuir sans se prendre dans une haie : le long de la route, vers le sud-ouest.
const FUITE: Array[Vector2] = [Vector2(-1210.0, 1632.3), Vector2(-1226.9, 1649.1), Vector2(-1246.6, 1666.0), Vector2(-1260.7, 1681.0), Vector2(-1277.6, 1692.3)]
## D'où prendre son élan pour sauter la lice du sud, et où elle est.
const ELAN := Vector2(-1196.0, 1649.0)
const LICE_SUD := 1664.0
const HAUT_DE_LICE := 1.2
const DECORS := ["ecurie", "guerite", "barriere_panne", "obstacle_barres", "obstacle_haie", "abreuvoir", "foin", "fumier", "panneau_caserne", "lettre_manege"]
## Les bruits de chevaux, et le nombre de prises de chacun (outils/sons/vrais_sons.py).
const BRUITS := {"sabot": 11, "terre": 8, "hennit": 5, "hennit_poney": 2, "ebroue": 4, "mache": 5}
const ETATS := ["dort", "sursaute", "poursuit", "souffle", "ramène le cheval", "rentre", "est blasé"]

var e: Ecurie
## Ce que le bandeau a dit depuis le début de la partie d'essai, et les états par où le planton est passé.
var entendu := PackedStringArray()
var etats: Array[int] = []
var _vu := ""
var _haut := 0.0
var _image := 0
## Les corps solides des voitures et des passants qu'on a rendus traversables, le temps de l'essai.
var _ranges: Array = []


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	r = h.rumeur
	joueur = h.joueur
	vie = t.principal.get_node("Vie")
	e = h.ecurie
	seed(1409)
	t._verifier(e != null and e.pret, "l'écurie n'est pas prête")
	if e == null or not e.pret:
		return
	var parties := {"donnees": _donnees, "manege": _manege, "montures": _montures, "vol": _vol, "saut": _saut, "planton": _planton,
		"reprise": _reprise, "garde_fous": _garde_fous, "portes": _portes, "flanerie": _flanerie, "carte": _carte}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			_table_rase()
			_remettre()
			await (parties[nom] as Callable).call()
			print("chevaux : %s teste" % nom)
	_remettre()
	_rendre_la_circulation()


# --- Aides -------------------------------------------------------------------------------------------------------------

## Tout le monde rentre : les chevaux à leur place, le planton sur sa chaise, le roi à pied et sans reproche.
func _remettre(etat := {}) -> void:
	for a: StringName in [&"avant", &"courir", &"sauter"]:
		Input.action_release(a)
	if joueur.passager:
		joueur.embarquer(false)
	s.malaise = false
	e.charger(etat)
	h.reputation = 0
	s.larcin.delits = 0
	Sons.taire()
	entendu.clear()
	etats.clear()
	_vu = String(h.bandeau.text)
	_haut = 0.0


func _images(n: int) -> void:
	for f in n:
		await t.get_tree().process_frame
		_noter_ce_qui_change()
		_image += 1
		if _image % 20 == 1:
			_ecarter_la_circulation()


## La circulation n'est pas le sujet : pendant ces essais, ni voiture ni passant ne retient le roi (une voiture arrêtée devant
## le cheval barrait la route une fois sur dix). Chacun retrouve son corps solide à la fin.
func _ecarter_la_circulation() -> void:
	for m in vie.mobiles:
		if m.sorte in ["voiture", "passant"] and is_instance_valid(m.corps) and m.corps.collision_layer != 0:
			m.corps.collision_layer = 0
			_ranges.append(m.corps)


func _rendre_la_circulation() -> void:
	for c: Variant in _ranges:
		if is_instance_valid(c):
			(c as CollisionObject3D).collision_layer = 1
	_ranges.clear()


## Ce qui change d'une image à l'autre : ce que dit le bandeau, ce que fait le planton, et jusqu'où le roi s'élève.
func _noter_ce_qui_change() -> void:
	var dit := String(h.bandeau.text)
	if dit != _vu:
		_vu = dit
		if dit != "":
			entendu.append(dit)
	if etats.is_empty() or etats[-1] != e.planton_etat:
		etats.append(e.planton_etat)
	_haut = maxf(_haut, joueur.global_position.y - Relief.hauteur(joueur.global_position.x, joueur.global_position.z))


## A-t-on entendu une des phrases rangées sous cette clé ?
func _a_dit(cle: String) -> bool:
	for p: String in e.textes[cle]:
		var debut := p.get_slice("{", 0)
		for x in entendu:
			if x.begins_with(debut):
				return true
	return false


func _attendre_que(condition: Callable, secondes: float) -> bool:
	for k in int(secondes * 60.0):
		if condition.call():
			return true
		await _images(1)
	return bool(condition.call())


## Attend une phrase du haut-parleur, qui laisse finir celui qui parle : ici les images vont plus vite que les voix, alors on
## coupe la parole à tout le monde.
func _attendre_l_annonce(cle: String, secondes: float) -> bool:
	for k in int(secondes * 60.0):
		if _a_dit(cle):
			return true
		Sons.taire()
		await _images(1)
	return _a_dit(cle)


func _bete(id: String) -> Ecurie.Bete:
	for b in e.betes:
		if b.id == id:
			return b
	return null


func _ici() -> Vector2:
	return Vector2(joueur.global_position.x, joueur.global_position.z)


func _ou_est(n: Node3D) -> Vector2:
	return Vector2(n.global_position.x, n.global_position.z)


func _en_3d(p: Vector2) -> Vector3:
	return Vector3(p.x, 0.0, p.y)


## Dans le casque, tout va un peu moins vite, pour l'estomac du joueur.
func _allure() -> float:
	return Casque.ALLURE if Casque.en_ville() else 1.0


func _capsule() -> CapsuleShape3D:
	return (joueur.get("_forme") as CollisionShape3D).shape as CapsuleShape3D


## Les chevaux sans cavalier ne bougent plus : rien ne traverse la piste pendant qu'on y galope.
func _figer() -> void:
	for b in e.betes:
		b.pause = 900.0
		b.but = Vector2.INF


## Mène le roi, ou son cheval, vers un point, en regardant où l'on va. Vrai s'il y arrive.
func _mener(cible: Vector2, galop := false, secondes := 12.0, pres := 1.6) -> bool:
	Input.action_press(&"avant")
	if galop:
		Input.action_press(&"courir")
	var arrive := false
	for k in int(secondes * 60.0):
		var d := cible - _ici()
		if d.length() < pres:
			arrive = true
			break
		joueur.lacet = atan2(-d.x, -d.y)
		await _images(1)
		if k % 15 == 0 and OS.get_cmdline_user_args().has("--tres-bavard"):
			var contre := ""
			for i in joueur.get_slide_collision_count():
				var c: KinematicCollision3D = joueur.get_slide_collision(i)
				if absf(c.get_normal().y) < 0.5:
					contre += " contre " + String((c.get_collider() as Node).get_path() if c.get_collider() is Node else "?")
			print("      ", _ici(), " train ", snappedf(float(joueur.train), 0.1), " lacet ", snappedf(joueur.lacet, 0.01), " cap ", snappedf(float(joueur.get("_cap")), 0.01), " voulu ", snappedf(atan2(-d.x, -d.y), 0.01),
				" bloqué ", joueur.get("bloque"), " ancre ", joueur.get("ancre"), " figé ", snappedf(float(joueur.get("_fige")), 0.01), contre)
	Input.action_release(&"avant")
	Input.action_release(&"courir")
	return arrive


## Vient à pied au flanc d'un cheval, jusqu'à ce que la touche E le propose.
func _rejoindre(b: Ecurie.Bete, secondes := 14.0) -> bool:
	Input.action_press(&"avant")
	var propose := false
	for k in int(secondes * 60.0):
		if e.action().ends_with(b.nom):
			propose = true
			break
		var m := b.modele
		var d := _ou_est(m) - Vector2(cos(m.rotation.y), -sin(m.rotation.y)) * 1.3 - _ici()
		joueur.lacet = atan2(-d.x, -d.y)
		await _images(1)
	Input.action_release(&"avant")
	await _images(10)
	return propose


## Pose le roi contre le flanc d'un cheval.
func _a_cote(b: Ecurie.Bete, images := 25) -> void:
	var m := b.modele
	var p := m.global_position - Vector3(cos(m.rotation.y), 0.0, -sin(m.rotation.y)) * 1.4 * maxf(b.taille, 0.85)
	await _poser(p, m.global_position - p, images)


## Prend ce cheval, d'où que soit le roi : vrai s'il est en selle.
func _prendre(b: Ecurie.Bete, attente := 50) -> bool:
	await _a_cote(b)
	var fait: bool = e.action().ends_with(b.nom) and h.agir() and e.en_selle()
	await _images(attente)
	return fait


## Sort du manège au galop, par le portail, et s'arrête à tant de mètres dehors.
func _sortir_par_le_portail(metres: float) -> bool:
	var dedans: bool = await _mener(e._portail - e._vers_dehors * 3.0, true, 14.0, 2.5)
	return dedans and await _mener(e._portail + e._vers_dehors * metres, true, 8.0, 2.5)


# --- Les données ----------------------------------------------------------------------------------------------------------

func _donnees() -> void:
	var d: Dictionary = e.donnees
	t._verifier(e.betes.size() == 6 and (d["chevaux"] as Array).size() == 6, "l'écurie n'a pas ses six chevaux (%d)" % e.betes.size())
	var ids := {}
	for b in e.betes:
		var f: Dictionary = b.fiche
		ids[b.id] = true
		t._verifier(float(f["pas"]) < float(f["trot"]) and float(f["trot"]) < float(f["galop"]) and float(f["galop"]) <= 16.0, "%s : ses allures ne se suivent pas" % b.nom)
		t._verifier(float(f["saut"]) > 5.0 and float(f["saut"]) < 8.5, "%s : saut de %.1f" % [b.nom, float(f["saut"])])
		var portrait := String(f["portrait"])
		t._verifier(portrait.begins_with(b.nom + " : ") and portrait.length() <= 150 and not portrait.contains("«"), "%s : portrait mal écrit" % b.nom)
		var place: Array = f["place"]
		t._verifier(e._passe(Vector2(place[0], place[1]), b), "%s : sa place est hors du manège, ou contre quelque chose" % b.nom)
	t._verifier(ids.size() == 6, "deux chevaux ont le même identifiant")
	# Les phrases : toutes là, courtes, et chacune de celles qu'un personnage dit a sa voix.
	for cle in ["decouverte", "vol", "halte", "renonce", "attrape", "reprise", "blase", "avis", "plus_un", "rendu", "saisi", "coince", "en_l_air"]:
		var l: Array = e.textes.get(cle, [])
		t._verifier(not l.is_empty() and l.all(func(x: String) -> bool: return x.length() > 8 and x.length() <= 170), "phrases « %s » mal écrites" % cle)
		for x: String in l:
			t._verifier(_voix_de(x), "pas de voix pour : %s" % x)
			if cle in ["vol", "halte", "renonce", "attrape", "reprise", "blase", "avis", "plus_un", "rendu"]:
				t._verifier(x.contains(" : « ") and x.ends_with(" »"), "phrase « %s » sans personne pour la dire : %s" % [cle, x])
	for x: String in e.textes["saisi"]:
		t._verifier(x.contains("{nom}"), "« saisi » ne nomme pas le cheval : %s" % x)
	t._verifier(String(d["consignes"]["clavier"]).contains("Maj") and String(d["consignes"]["clavier"]).contains("Espace"), "la consigne ne dit pas les touches")
	# Les modèles, les bruits, le dessin de la carte.
	t._verifier(Cheval.existe() and ResourceLoader.exists("res://modeles/planton.glb"), "il manque le modèle du cheval ou celui du planton")
	for nom: String in DECORS:
		var o := Coins.objet(nom)
		t._verifier(o != null and o.get_child_count() > 0, "le décor « %s » est vide" % nom)
		if o:
			t._verifier(not o.find_children("*", "CollisionShape3D", true, false).is_empty(), "le décor « %s » ne retient personne" % nom)
			o.free()
	for nom: String in BRUITS:
		for k in int(BRUITS[nom]):
			t._verifier(ResourceLoader.exists("res://sons/cheval/%s_%d.ogg" % [nom, k]), "il manque le bruit cheval/%s_%d" % [nom, k])
	t._verifier(Apparence.objet("cheval").region.position != Apparence.objet("inconnu").region.position, "le cheval n'a pas son dessin pour la carte")
	# Le roi sait se tenir en selle.
	var gestes := {}
	for a: AnimationPlayer in (joueur.get("corps_visuel") as Node3D).find_children("*", "AnimationPlayer", true, false):
		for nom in a.get_animation_list():
			gestes[String(nom).get_slice("/", String(nom).get_slice_count("/") - 1)] = true
	t._verifier(gestes.has("cavalier") and gestes.has("cavalier_galop"), "le roi n'a pas ses gestes de cavalier")
	var crins := Cheval.creer(e.betes[0].fiche["robe"], Vector3.ONE)
	var allures := Cheval.lecteur(crins).get_animation_list() if crins != null and Cheval.lecteur(crins) != null else PackedStringArray()
	for nom in ["repos", "pas", "trot", "galop", "en_l_air", "broute", "cabre", "hennit"]:
		t._verifier(Array(allures).any(func(x: String) -> bool: return x == nom or x.ends_with("/" + nom)), "le cheval ne sait pas « %s »" % nom)
	if crins:
		crins.free()
	# Ce que la chronique en retient.
	t._verifier(Chronique.SURNOMS.any(func(x: Array) -> bool: return x[0] == "chevaux"), "la chronique ignore les chevaux")


# --- Le manège ------------------------------------------------------------------------------------------------------------

func _manege() -> void:
	var portail: Vector2 = e._portail
	var dehors: Vector2 = e._vers_dehors
	await _poser(_en_3d(portail + dehors * 6.0), _en_3d(-dehors), 60)
	t._verifier(e.connus.has("_lieu") and _a_dit("decouverte"), "devant le manège, rien n'annonce la caserne")
	for b in e.betes:
		t._verifier(b.chez_lui and not b.vole and e.dans_le_manege(b.modele.global_position) and b.modele.visible, "%s n'est pas au manège" % b.nom)
		t._verifier(absf(b.modele.global_position.y - Relief.hauteur(b.modele.global_position.x, b.modele.global_position.z)) < 0.25, "%s n'a pas les sabots sur le sol" % b.nom)
		t._verifier(not b.forme.disabled and b.corps.global_position.distance_to(b.modele.global_position) < 1.5, "%s : son corps solide n'est pas sur lui" % b.nom)
	t._verifier(e.planton != null and e.planton_etat == Ecurie.DORT, "le planton ne dort pas")
	if e.planton != null:
		t._verifier(not e.dans_le_manege(e.planton.global_position) and _ou_est(e.planton).distance_to(portail) < 9.0, "le planton n'est pas à la porte du manège")
	# Tout ce qu'on y lit est là : le panneau, la guérite, la barrière, les noms des boxes, les lettres de la piste.
	var lu := PackedStringArray()
	for x: Label3D in e.find_children("*", "Label3D", true, false):
		lu.append(x.text)
	for mot in [String(e.donnees["lieu"]["nom"]).to_upper(), "PLANTON", String(e.donnees["ecriteaux"]["barriere"]), "PIOCHE", "BOULON", "G", "?"]:
		t._verifier(lu.has(mot), "on ne lit nulle part « %s »" % mot.replace("\n", " / "))
	# La carte n'a rien planté dans l'emprise : ni buisson en travers d'une lice, ni arbre sur la piste.
	var contours := Emprises.lire()
	t._verifier(contours.size() == 2, "les emprises réservées ne sont pas deux (%d)" % contours.size())
	var secteurs: Node = t.principal.secteurs
	var restes := 0
	for carre in secteurs.autour(_en_3d(e.centre), 80.0):
		for cle in ["vegetation", "arbres"]:
			for v: Variant in carre.get(cle, []):
				if contours.any(func(c: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(Vector2(v[0], v[1]), c)):
					restes += 1
	t._verifier(restes == 0, "%d buissons ou arbres de la carte sont restés dans le manège" % restes)
	var paquet := Paquet.new()
	var case: Vector2i = secteurs.case_de(_en_3d(e.centre))
	var brut: Dictionary = paquet.json("carres", "%d_%d" % [case.x, case.y]) if paquet.ouvrir(secteurs.FICHIERS[0]) else {}
	var avant := 0
	for cle in ["vegetation", "arbres"]:
		avant += (brut.get(cle, []) as Array).size() - Emprises.degager(brut.get(cle, []), contours).size()
	t._verifier(avant >= 1, "la carte n'avait rien à retirer du manège : l'essai ne vérifie plus rien")
	# Les lices arrêtent le roi à pied, de dedans comme de dehors ; le portail, lui, est grand ouvert.
	await _poser(_en_3d(ELAN + Vector2(0.0, 9.0)), Vector3(0, 0, 1), 20)
	t._verifier(e.dans_le_manege(joueur.global_position), "le point d'élan n'est pas dans le manège")
	await _mener(Vector2(ELAN.x, LICE_SUD + 8.0), true, 3.0, 1.0)
	t._verifier(e.dans_le_manege(joueur.global_position), "à pied, on traverse la lice du sud (%s)" % _ici())
	await _poser(_en_3d(portail + dehors * 5.0 + e._le_long * 9.0), _en_3d(-dehors), 20)
	await _mener(portail - dehors * 6.0 + e._le_long * 9.0, true, 3.0, 1.0)
	t._verifier(not e.dans_le_manege(joueur.global_position), "à pied, on traverse la lice de la rue (%s)" % _ici())
	await _poser(_en_3d(portail + dehors * 5.0), _en_3d(-dehors), 20)
	t._verifier(await _mener(portail - dehors * 4.0, false, 8.0, 1.0) and e.dans_le_manege(joueur.global_position), "à pied, on n'entre pas par le portail (%s)" % _ici())
	t._verifier(e.planton_etat == Ecurie.DORT and s.larcin.delits == 0, "entrer au manège réveille le planton")


# --- Chacun des six -------------------------------------------------------------------------------------------------------

## Chaque cheval se prend, porte le roi au trot, et se quitte ; le planton, qui en a vu d'autres, ne se lève pas.
func _montures() -> void:
	var a_pied := [_capsule().radius, _capsule().height]
	for b in e.betes:
		_remettre({"vols": 2})
		_figer()
		await _a_cote(b)
		t._verifier(e.action() == "voler " + b.nom, "%s : la touche E propose « %s »" % [b.nom, e.action()])
		t._verifier(h.agir() and e.en_selle() and joueur.cheval == b.modele, "%s : on ne monte pas dessus" % b.nom)
		if not e.en_selle():
			continue
		t._verifier(b.vole and not b.chez_lui and not b.sorti and e.vols == 3 and b.forme.disabled, "%s : pris, mais pas compté comme tel" % b.nom)
		t._verifier(e.planton_etat == Ecurie.BLASE, "%s : au troisième vol, le planton %s" % [b.nom, ETATS[e.planton_etat]])
		t._verifier(e.action() == "descendre de " + b.nom, "%s : en selle, la touche E propose « %s »" % [b.nom, e.action()])
		t._verifier(_capsule().radius > a_pied[0] and _capsule().height > a_pied[1] and joueur.selle_haute > 0.05,
			"%s : le roi en selle n'est pas plus gros qu'à pied (%.2f x %.2f, selle à %.2f m)" % [b.nom, _capsule().radius, _capsule().height, joueur.selle_haute])
		await _images(90 if b.fiche.get("nerveuse", false) else 30)
		# Au trot vers le milieu de la piste.
		var depart := _ici()
		var vite := 0.0
		Input.action_press(&"avant")
		for k in 150:
			var d: Vector2 = e.centre - _ici()
			joueur.lacet = atan2(-d.x, -d.y)
			await _images(1)
			vite = maxf(vite, float(joueur.train))
			if d.length() < 3.0:
				break
		Input.action_release(&"avant")
		var trot := float(b.fiche["trot"]) * _allure()
		t._verifier(_ici().distance_to(depart) > 3.0, "%s : n'avance pas (%.1f m)" % [b.nom, _ici().distance_to(depart)])
		t._verifier(vite > trot * 0.8 and vite < trot * 1.08, "%s : trotte à %.1f m/s, sa fiche dit %.1f" % [b.nom, vite, trot])
		t._verifier(e.dans_le_manege(joueur.global_position) and s.larcin.delits == 0, "%s : un délit sans avoir quitté le manège" % b.nom)
		await _attendre_que(func() -> bool: return float(joueur.train) < 0.2 and joueur.is_on_floor(), 3.0)
		# Pied à terre : à côté de lui, pas dedans ; au manège, le cheval est rendu aussitôt.
		t._verifier(h.agir() and not e.en_selle() and joueur.cheval == null, "%s : on n'en descend pas" % b.nom)
		await _images(30)
		var ecart: float = _ici().distance_to(_ou_est(b.modele))
		t._verifier(ecart > 0.6 * b.taille and ecart < 3.2 and joueur.is_on_floor(), "%s : le roi met pied à terre à %.2f m de lui" % [b.nom, ecart])
		t._verifier(is_equal_approx(_capsule().radius, a_pied[0]) and is_equal_approx(_capsule().height, a_pied[1]) and is_zero_approx(joueur.selle_haute), "%s : le roi ne retrouve pas sa taille" % b.nom)
		t._verifier(b.chez_lui and not b.vole and not b.forme.disabled and b.modele.get_parent() == e, "%s : laissé au manège, il n'est pas rendu" % b.nom)
		t._verifier(h.reputation == 0 and s.larcin.delits == 0, "%s : un tour de piste change l'estime (%d) ou le casier (%d)" % [b.nom, h.reputation, s.larcin.delits])
		t._verifier(absf(b.modele.global_position.y - Relief.hauteur(b.modele.global_position.x, b.modele.global_position.z)) < 0.25, "%s : laissé en l'air ou sous terre" % b.nom)


# --- Le vol, de bout en bout ----------------------------------------------------------------------------------------------

func _vol() -> void:
	var portail: Vector2 = e._portail
	var dehors: Vector2 = e._vers_dehors
	var b := _bete("pioche")
	var pris_avant := int(Chronique.compte.get("chevaux", 0))
	_figer()
	await _poser(_en_3d(portail + dehors * 6.0), _en_3d(-dehors), 40)
	# À pied par le portail, jusqu'au cheval.
	t._verifier(await _mener(portail - dehors * 2.0, false, 10.0, 1.0), "vol : à pied, on ne passe pas le portail (%s)" % _ici())
	t._verifier(await _rejoindre(b) and e.action() == "voler Pioche", "vol : près de Pioche, la touche E propose « %s »" % e.action())
	t._verifier(h.agir() and e.en_selle(), "vol : on ne monte pas sur Pioche")
	if not e.en_selle():
		return
	t._verifier(e.vols == 1 and b.vole and not b.sorti and int(Chronique.compte.get("chevaux", 0)) == pris_avant + 1, "vol : le vol n'est pas compté")
	t._verifier(e.aide().contains("Maj"), "vol : la première fois, rien ne rappelle les touches (« %s »)" % e.aide())
	await _images(80)
	t._verifier(_a_dit("vol"), "vol : René n'a rien à dire de son premier cheval (%s)" % ", ".join(entendu))
	t._verifier(etats.has(Ecurie.SURSAUTE) and e.planton_etat == Ecurie.POURSUIT, "vol : le planton %s" % ETATS[e.planton_etat])
	# Au galop par le portail : le délit n'est compté qu'une fois la lice passée.
	if OS.get_cmdline_user_args().has("--bavard"):
		print("   départ : ", _ici(), ", le planton ", ETATS[e.planton_etat], " à ", snappedf(_ou_est(e.planton).distance_to(_ici()), 0.1), " m, image ", _image)
	t._verifier(await _mener(portail - dehors * 3.0, true, 14.0, 2.5), "vol : le cheval ne va pas au portail (%s)" % _ici())
	if OS.get_cmdline_user_args().has("--bavard"):
		print("   au portail : ", _ici(), " train ", snappedf(float(joueur.train), 0.1), ", le planton ", ETATS[e.planton_etat], " à ", snappedf(_ou_est(e.planton).distance_to(_ici()), 0.1), " m, image ", _image)
	t._verifier(s.larcin.delits == 0 and not b.sorti and h.reputation == 0, "vol : un délit avant d'avoir quitté le manège")
	t._verifier(await _mener(portail + dehors * 5.0, true, 8.0, 2.5), "vol : le cheval ne passe pas le portail (%s)" % _ici())
	t._verifier(b.sorti and s.larcin.delits == 1 and h.reputation == -1, "vol : sorti %s, délits %d, estime %d" % [b.sorti, s.larcin.delits, h.reputation])
	var vite := 0.0
	for q in FUITE:
		t._verifier(await _mener(q, true, 8.0, 3.0), "vol : la fuite s'arrête avant %s (%s)" % [q, _ici()])
		vite = maxf(vite, float(joueur.train))
		if OS.get_cmdline_user_args().has("--bavard"):
			print("   fuite : ", _ici(), " train ", snappedf(float(joueur.train), 0.1), ", en selle ", e.en_selle(), ", le planton ", ETATS[e.planton_etat], " à ", snappedf(_ou_est(e.planton).distance_to(_ici()), 0.1), " m, image ", _image)
	t._verifier(vite > float(b.fiche["galop"]) * _allure() * 0.9, "vol : Pioche ne galope qu'à %.1f m/s" % vite)
	t._verifier(e.en_selle() and s.larcin.delits == 1, "vol : la fuite finit mal (en selle %s, délits %d)" % [e.en_selle(), s.larcin.delits])
	# Le planton n'a pas de souffle : il renonce, et il retourne dormir.
	t._verifier(await _attendre_que(func() -> bool: return e.planton_etat in [Ecurie.RENTRE, Ecurie.DORT], 30.0), "vol : le planton %s encore" % ETATS[e.planton_etat])
	t._verifier(_a_dit("halte") and _a_dit("renonce") and etats.has(Ecurie.SOUFFLE), "vol : le planton n'a ni crié ni renoncé (%s)" % ", ".join(entendu))
	t._verifier(_ou_est(e.planton).distance_to(Vector2(e._chaise.x, e._chaise.z)) < float(e.donnees["planton"]["laisse"]) + 3.0, "vol : le planton est allé trop loin")
	# Pied à terre : le cheval reste là, il est sur la carte et dans la sauvegarde.
	await _attendre_que(func() -> bool: return float(joueur.train) < 0.2 and joueur.is_on_floor(), 3.0)
	t._verifier(h.agir() and not e.en_selle(), "vol : on ne descend pas de Pioche")
	await _images(30)
	t._verifier(not b.chez_lui and b.vole and not b.forme.disabled and _ici().distance_to(_ou_est(b.modele)) < 3.2, "vol : Pioche n'attend pas là où on l'a laissée")
	var etat: Dictionary = e.etat()
	t._verifier((etat["dehors"] as Dictionary).has("pioche") and int(etat["vols"]) == 1 and String(etat["monte"]) == "", "vol : l'état ne dit pas où est Pioche (%s)" % etat)
	var carte := e.sur_la_carte()
	t._verifier(carte.size() == 2 and carte[0]["caserne"] and String(carte[1]["nom"]) == "Pioche", "vol : la carte ne montre pas la caserne et Pioche (%d)" % carte.size())
	h.sauvegarder()
	var lu: Dictionary = h._lire_sauvegarde()
	t._verifier(lu.get("chevaux") is Dictionary and (lu["chevaux"].get("dehors", {}) as Dictionary).has("pioche"), "vol : Pioche n'est pas dans la sauvegarde")
	# On la remonte : ce n'est pas un nouveau vol, et elle se présente.
	await _images(40)
	t._verifier(e.action() == "monter sur Pioche", "vol : devant Pioche, la touche E propose « %s »" % e.action())
	entendu.clear()
	t._verifier(h.agir() and e.en_selle() and e.vols == 1 and s.larcin.delits == 1, "vol : remonter Pioche compte pour un vol de plus")
	await _images(40)
	t._verifier(e.connus.has("pioche") and entendu.has(String(b.fiche["portrait"])), "vol : Pioche ne se présente pas")
	# Retour par la route, jusque sur la piste : rendue, et l'estime revient.
	var retour: Array[Vector2] = []
	for q in FUITE.slice(0, FUITE.size() - 1):
		retour.push_front(q)
	retour.append(portail + dehors * 5.0)
	for q in retour:
		t._verifier(await _mener(q, true, 9.0, 3.0), "vol : le retour s'arrête avant %s (%s)" % [q, _ici()])
	t._verifier(await _mener(portail - dehors * 9.0, false, 12.0, 1.5), "vol : on ne rentre pas au manège (%s)" % _ici())
	t._verifier(h.reputation == -1 and not b.chez_lui, "vol : rendue avant d'avoir mis pied à terre")
	await _attendre_que(func() -> bool: return float(joueur.train) < 0.2 and joueur.is_on_floor(), 3.0)
	Sons.taire()
	entendu.clear()
	t._verifier(h.agir() and not e.en_selle(), "vol : on ne descend pas de Pioche au manège")
	t._verifier(b.chez_lui and not b.vole and not b.sorti and h.reputation == 0, "vol : Pioche rendue, estime %d" % h.reputation)
	t._verifier(s.larcin.delits == 1 and (e.etat()["dehors"] as Dictionary).is_empty(), "vol : rendre le cheval change le casier, ou il reste « dehors »")
	t._verifier(await _attendre_l_annonce("rendu", 8.0) and not _a_dit("avis"), "vol : le haut-parleur ne dit pas que le cheval est rendu (%s)" % ", ".join(entendu))
	t._verifier(await _attendre_que(func() -> bool: return e.planton_etat == Ecurie.DORT, 60.0), "vol : à la fin, le planton %s" % ETATS[e.planton_etat])
	t._verifier(e.planton.global_position.distance_to(e._chaise) < 0.5, "vol : le planton ne se rassoit pas sur sa chaise")
	t._verifier(e.sur_la_carte().size() == 1, "vol : la carte montre encore un cheval laissé dehors")


# --- Le saut --------------------------------------------------------------------------------------------------------------

func _saut() -> void:
	var c := _bete("parpaing")
	_remettre({"vols": 2})
	_figer()
	t._verifier(await _prendre(c), "saut : on ne monte pas sur Parpaing")
	if not e.en_selle():
		return
	# Droit sur la lice du sud sans sauter, au trot puis au galop : elle arrête.
	for galop: bool in [false, true]:
		t._verifier(await _mener(ELAN, false, 10.0, 2.0), "saut : Parpaing ne va pas à son point d'élan (%s)" % _ici())
		await _mener(Vector2(ELAN.x, LICE_SUD + 8.0), galop, 4.0, 1.0)
		t._verifier(e.dans_le_manege(joueur.global_position) and not c.sorti and e.en_selle(), "saut : %s, on traverse la lice sans sauter (%s)" % ["au galop" if galop else "au trot", _ici()])
	# Au galop, et l'on saute à cinq mètres : on passe par-dessus.
	t._verifier(await _mener(ELAN, false, 10.0, 2.0), "saut : Parpaing ne revient pas à son point d'élan (%s)" % _ici())
	_haut = 0.0
	var appel := Vector2.ZERO
	var en_l_air_refuse := false
	Input.action_press(&"avant")
	Input.action_press(&"courir")
	for k in 300:
		var d := Vector2(ELAN.x, LICE_SUD + 14.0) - _ici()
		joueur.lacet = atan2(-d.x, -d.y)
		if appel == Vector2.ZERO and joueur.global_position.z > LICE_SUD - 5.0:
			appel = _ici()
			Input.action_press(&"sauter")
			await _images(1)
			Input.action_release(&"sauter")
			await _images(8)
			# En plein saut, on ne descend pas.
			en_l_air_refuse = not joueur.is_on_floor() and h.agir() and e.en_selle()
		await _images(1)
		if joueur.global_position.z > LICE_SUD + 9.0:
			break
	Input.action_release(&"avant")
	Input.action_release(&"courir")
	await _attendre_que(func() -> bool: return joueur.is_on_floor(), 3.0)
	t._verifier(not e.dans_le_manege(joueur.global_position) and joueur.global_position.z > LICE_SUD + 1.0, "saut : Parpaing ne passe pas la lice (%s, appel à %s)" % [_ici(), appel])
	t._verifier(_haut > HAUT_DE_LICE and _haut < 4.5, "saut : au plus haut à %.2f m" % _haut)
	t._verifier(en_l_air_refuse, "saut : on peut descendre de cheval en plein saut")
	t._verifier(e.en_selle() and c.sorti and s.larcin.delits == 1 and h.reputation == -1, "saut : passé la lice, sorti %s, délits %d, estime %d" % [c.sorti, s.larcin.delits, h.reputation])
	# Les cinq autres aussi, au galop et d'un appel à cinq mètres : aucun cheval de la caserne n'est prisonnier de sa lice.
	for id: String in ["pioche", "truelle", "brouette", "betonniere", "boulon"]:
		var b := _bete(id)
		_remettre({"vols": 2})
		_figer()
		if not await _prendre(b):
			t._verifier(false, "saut : on ne monte pas sur %s" % b.nom)
			continue
		joueur.global_position = Relief.au_sol(_en_3d(ELAN), 0.3)
		joueur.velocity = Vector3.ZERO
		joueur.tourner_le_cheval(PI)
		await _images(20)
		_haut = 0.0
		var saute := false
		Input.action_press(&"avant")
		Input.action_press(&"courir")
		for k in 360:
			var d := Vector2(ELAN.x, LICE_SUD + 14.0) - _ici()
			joueur.lacet = atan2(-d.x, -d.y)
			if not saute and joueur.global_position.z > LICE_SUD - 5.0:
				saute = true
				Input.action_press(&"sauter")
				await _images(1)
				Input.action_release(&"sauter")
			await _images(1)
			if joueur.global_position.z > LICE_SUD + 6.0:
				break
		Input.action_release(&"avant")
		Input.action_release(&"courir")
		await _attendre_que(func() -> bool: return joueur.is_on_floor(), 3.0)
		t._verifier(joueur.global_position.z > LICE_SUD + 1.0 and _haut > HAUT_DE_LICE, "saut : %s ne passe pas la lice au galop (%s, au plus haut à %.2f m)" % [b.nom, _ici(), _haut])


# --- Le planton -----------------------------------------------------------------------------------------------------------

func _planton() -> void:
	var b := _bete("pioche")
	var chaise := Vector2(e._chaise.x, e._chaise.z)
	# 1. Le roi vole, et reste planté là : rattrapé sur la piste, le cheval n'a même pas à rentrer.
	_figer()
	t._verifier(await _prendre(b, 10), "planton : on ne monte pas sur Pioche")
	t._verifier(await _attendre_que(func() -> bool: return not e.en_selle(), 30.0), "planton : il ne rattrape pas un roi à l'arrêt (il %s)" % ETATS[e.planton_etat])
	t._verifier(_a_dit("attrape") and joueur.cheval == null and joueur.is_on_floor(), "planton : rattrapé sans un mot (%s)" % ", ".join(entendu))
	t._verifier(b.chez_lui and not b.vole and s.larcin.delits == 0 and h.reputation == 0, "planton : repris sur la piste, le cheval n'est pas rendu")
	t._verifier(await _attendre_que(func() -> bool: return e.planton_etat == Ecurie.DORT, 40.0) and _ou_est(e.planton).distance_to(chaise) < 0.5, "planton : il ne retourne pas dormir (il %s)" % ETATS[e.planton_etat])
	t._verifier(not etats.has(Ecurie.RAMENE), "planton : il ramène un cheval qui n'était pas sorti")
	# 2. Rattrapé dehors, en selle : pied à terre, et le cheval rentre à la longe, par le portail.
	_remettre()
	_figer()
	t._verifier(await _prendre(b, 10) and await _sortir_par_le_portail(14.0), "planton : on ne sort pas du manège avec Pioche (%s)" % _ici())
	t._verifier(await _attendre_que(func() -> bool: return not e.en_selle(), 30.0), "planton : dehors, il ne rattrape pas un roi à l'arrêt (il %s)" % ETATS[e.planton_etat])
	t._verifier(_a_dit("attrape") and e.planton_etat == Ecurie.RAMENE and b.mene and not b.chez_lui, "planton : dehors, il ne ramène pas le cheval (il %s)" % ETATS[e.planton_etat])
	t._verifier(e.action() == "", "planton : on peut reprendre le cheval qu'il tient (« %s »)" % e.action())
	var longe := 0.0
	for k in 3600:
		if b.chez_lui:
			break
		await _images(1)
		if b.mene:
			longe = maxf(longe, _ou_est(b.modele).distance_to(_ou_est(e.planton)))
	t._verifier(b.chez_lui and not b.mene and not b.entre and e.dans_le_manege(b.modele.global_position), "planton : le cheval ramené ne rentre pas (%s)" % _ou_est(b.modele))
	t._verifier(longe < 16.0, "planton : le cheval suit à %.1f m" % longe)
	t._verifier((e.etat()["dehors"] as Dictionary).is_empty() and s.larcin.delits == 1 and h.reputation == -1 and not _a_dit("rendu"), "planton : ramené par lui, le cheval est compté comme rendu par le roi")
	t._verifier(await _attendre_que(func() -> bool: return e.planton_etat == Ecurie.DORT, 40.0), "planton : après la longe, il %s" % ETATS[e.planton_etat])
	# 3. Laissé sur le trottoir : il vient le chercher, et il a son mot à dire.
	_remettre()
	_figer()
	t._verifier(await _prendre(b, 10) and await _sortir_par_le_portail(12.0), "planton : on ne ressort pas du manège avec Pioche (%s)" % _ici())
	await _attendre_que(func() -> bool: return float(joueur.train) < 0.2 and joueur.is_on_floor(), 3.0)
	t._verifier(h.agir() and not e.en_selle(), "planton : on ne descend pas de Pioche sur le trottoir")
	await _mener(_ici() + e._vers_dehors * 9.0, true, 4.0, 1.0)
	t._verifier(await _attendre_que(func() -> bool: return b.mene, 30.0) and _a_dit("reprise"), "planton : il ne reprend pas le cheval abandonné (il %s ; %s)" % [ETATS[e.planton_etat], ", ".join(entendu)])
	t._verifier(await _attendre_que(func() -> bool: return b.chez_lui, 60.0), "planton : le cheval abandonné ne rentre pas")
	# 4. Au troisième vol, il ne se lève plus : il le dit, et se rendort.
	_remettre({"vols": 2})
	_figer()
	t._verifier(await _prendre(_bete("truelle"), 5) and e.vols == 3 and e.planton_etat == Ecurie.BLASE, "planton : au troisième vol, il %s" % ETATS[e.planton_etat])
	t._verifier(await _attendre_que(func() -> bool: return _a_dit("blase"), 6.0), "planton : blasé, il ne dit rien (%s)" % ", ".join(entendu))
	t._verifier(_ou_est(e.planton).distance_to(chaise) < 0.3, "planton : blasé, il se lève quand même")
	t._verifier(await _attendre_que(func() -> bool: return e.planton_etat == Ecurie.DORT, 10.0), "planton : blasé, il ne se rendort pas")
	t._verifier(await _attendre_l_annonce("avis", 6.0), "planton : au troisième vol, le haut-parleur ne dit rien (%s)" % ", ".join(entendu))
	t._verifier(e.en_selle() and not etats.has(Ecurie.POURSUIT), "planton : blasé, il a poursuivi le roi")
	# 5. Au quatrième, l'honneur du Génie se réveille.
	_remettre({"vols": 3})
	_figer()
	t._verifier(await _prendre(_bete("truelle"), 5) and e.vols == 4 and e.planton_etat == Ecurie.SURSAUTE, "planton : au quatrième vol, il %s" % ETATS[e.planton_etat])
	# 6. Tous les chevaux dehors : la section équestre devient pédestre.
	var dehors := {}
	for x in e.betes:
		dehors[x.id] = [-1290.0 - 3.0 * dehors.size(), Relief.hauteur(-1290.0 - 3.0 * dehors.size(), 1700.0), 1700.0, 0.0, 1]
	_remettre({"vols": 6, "dehors": dehors})
	t._verifier(e.betes.all(func(x: Ecurie.Bete) -> bool: return not x.chez_lui and x.vole), "planton : on ne peut pas vider le manège")
	t._verifier(String(e.sur_la_carte()[0]["details"][0]).begins_with("Chevaux au manège : 0 sur 6"), "planton : la carte compte mal le manège vide")


# --- La partie reprise ----------------------------------------------------------------------------------------------------

func _reprise() -> void:
	var b := _bete("truelle")
	_figer()
	t._verifier(await _prendre(b, 110) and await _sortir_par_le_portail(8.0), "reprise : on ne sort pas du manège avec Truelle (%s)" % _ici())
	for q in FUITE.slice(0, 3):
		await _mener(q, true, 8.0, 3.0)
	await _attendre_que(func() -> bool: return float(joueur.train) < 0.2 and joueur.is_on_floor(), 3.0)
	t._verifier(e.en_selle() and b.sorti, "reprise : Truelle n'est pas sortie avec le roi")
	var ou := joueur.global_position
	var etat: Dictionary = e.etat()
	t._verifier(String(etat["monte"]) == "truelle" and (etat["dehors"] as Dictionary).has("truelle") and int(etat["vols"]) == 1, "reprise : l'état ne dit pas que le roi est en selle (%s)" % etat)
	h.sauvegarder()
	var lu: Dictionary = h._lire_sauvegarde()
	t._verifier(JSON.stringify(lu.get("chevaux", {})) == JSON.stringify(JSON.parse_string(JSON.stringify(etat))), "reprise : la sauvegarde ne garde pas l'état des chevaux")
	# Un règne copié (le grimoire) ou porté par le pigeon garde ses chevaux ; et une promenade à cheval n'en change pas le fond.
	var copie: Dictionary = Parties.filtrer(JSON.parse_string(JSON.stringify(lu)))
	t._verifier((copie.get("chevaux", {}) as Dictionary).has("dehors") and JSON.stringify(copie["chevaux"]) == JSON.stringify(lu.get("chevaux")), "reprise : un règne copié ailleurs perd ses chevaux")
	var promene: Dictionary = JSON.parse_string(JSON.stringify(lu))
	promene["chronique"]["a_cheval"] = float((promene["chronique"] as Dictionary).get("a_cheval", 0.0)) + 500.0
	t._verifier(Parties.fond(promene) == Parties.fond(lu), "reprise : une promenade à cheval change le fond d'un règne")
	# Tout s'oublie : le roi est à pied, Truelle au manège.
	e.charger({})
	await _images(5)
	t._verifier(not e.en_selle() and joueur.cheval == null and b.chez_lui and not b.vole and e.vols == 0, "reprise : une partie neuve garde le cheval de l'ancienne")
	t._verifier(e.dans_le_manege(b.modele.global_position) and is_zero_approx(joueur.selle_haute) and is_equal_approx(_capsule().height, 1.75), "reprise : le roi ou Truelle ne sont pas remis à leur place")
	# Tout revient : le roi est en selle là où il était, sans nouveau vol, sans alerte, sans un mot.
	s.larcin.delits = 0
	h.reputation = 0
	entendu.clear()
	etats.clear()
	e.charger(lu["chevaux"])
	t._verifier(await _attendre_que(func() -> bool: return e.en_selle(), 2.0), "reprise : le roi ne se retrouve pas en selle")
	await _images(30)
	t._verifier(joueur.cheval == b.modele and b.vole and b.sorti and not b.chez_lui and e.vols == 1, "reprise : Truelle n'est pas reprise comme elle était")
	t._verifier(joueur.global_position.distance_to(ou) < 1.0 and joueur.is_on_floor(), "reprise : le roi a bougé de %.1f m" % joueur.global_position.distance_to(ou))
	t._verifier(s.larcin.delits == 0 and h.reputation == 0 and e.planton_etat == Ecurie.DORT and entendu.is_empty(), "reprise : reprendre la partie rejoue le vol (%s)" % ", ".join(entendu))
	t._verifier(absf(angle_difference(float(joueur.get("_cap")), float(etat["dehors"]["truelle"][3]))) < 0.05, "reprise : Truelle ne regarde plus du même côté")
	# Et l'on repart : elle obéit comme avant.
	var depart := _ici()
	await _mener(FUITE[3], false, 3.0, 2.0)
	t._verifier(_ici().distance_to(depart) > 4.0, "reprise : Truelle n'avance plus (%.1f m, de %s à %s, train %.1f)" % [_ici().distance_to(depart), depart, _ici(), float(joueur.train)])
	for k in joueur.get_slide_collision_count():
		var c: KinematicCollision3D = joueur.get_slide_collision(k)
		if absf(c.get_normal().y) < 0.5:
			print("chevaux : le cheval bute contre ", (c.get_collider() as Node).get_path() if c.get_collider() is Node else c.get_collider())
	# Un cheval laissé dehors, le roi à pied : chacun où il était.
	await _attendre_que(func() -> bool: return float(joueur.train) < 0.2 and joueur.is_on_floor(), 3.0)
	h.agir()
	await _images(20)
	var laisse := b.modele.global_position
	etat = e.etat()
	e.charger({})
	e.charger(JSON.parse_string(JSON.stringify(etat)))
	await _images(20)
	t._verifier(not e.en_selle() and not b.chez_lui and b.vole and b.modele.global_position.distance_to(laisse) < 0.1 and not b.forme.disabled, "reprise : Truelle, laissée dehors, n'y est plus")
	t._verifier(b.corps.global_position.distance_to(laisse) < 1.5, "reprise : le corps solide de Truelle n'a pas suivi")
	# Une sauvegarde abîmée ne casse rien.
	for mauvais: Variant in [{"vols": -4, "connus": "x", "dehors": 3}, {"dehors": {"licorne": [0, 0, 0, 0]}, "monte": "licorne"}, {"dehors": {"pioche": [1, 2]}, "monte": "pioche"}]:
		e.charger(mauvais)
		await _images(4)
		t._verifier(e.vols == 0 and not e.en_selle() and e.betes.all(func(x: Ecurie.Bete) -> bool: return x.chez_lui), "reprise : une sauvegarde abîmée laisse des traces (%s)" % mauvais)


# --- Ce qui emmène le roi ailleurs ----------------------------------------------------------------------------------------

func _garde_fous() -> void:
	var b := _bete("pioche")
	_remettre({"vols": 2})
	_figer()
	t._verifier(await _prendre(b, 10) and await _sortir_par_le_portail(10.0), "garde-fous : on ne sort pas du manège avec Pioche (%s)" % _ici())
	await _attendre_que(func() -> bool: return float(joueur.train) < 0.2 and joueur.is_on_floor(), 3.0)
	var ou := joueur.global_position
	# Le guet l'arrête : pied à terre, le cheval reste là.
	e.pied_a_terre()
	await _images(10)
	t._verifier(not e.en_selle() and joueur.cheval == null and not b.chez_lui and b.modele.global_position.distance_to(ou) < 0.5 and not b.forme.disabled, "garde-fous : l'arrestation ne le fait pas descendre proprement")
	t._verifier(is_equal_approx(_capsule().height, 1.75), "garde-fous : descendu de force, le roi garde la taille d'un cavalier")
	# Un malaise en selle.
	t._verifier(e.action() == "monter sur Pioche" and h.agir() and e.en_selle(), "garde-fous : on ne remonte pas (« %s »)" % e.action())
	await _images(40)
	# En selle, on ne part pas « marcher en vrai » : le cheval ne compterait pas les pas du joueur.
	t._verifier(String(h.promenade.empechement()).contains("pied à terre") and not h.promenade.commencer("partout"), "garde-fous : on part en promenade à cheval (« %s »)" % h.promenade.empechement())
	# Un passant qui marche six mètres devant, dans le même sens : il se range pour un cheval, pas pour un roi à pied.
	var passants: Array = vie.mobiles.filter(func(m: Object) -> bool: return m.sorte == "passant" and m.tics.is_empty())
	var cap := float(joueur.get("_cap"))
	var devant := Vector3(-sin(cap), 0.0, -cos(cap))
	var pas_de_cote := [0.0, 0.0]
	if not passants.is_empty():
		pas_de_cote[0] = float(vie.call("_laisser_passer", passants[0], joueur.global_position + devant * 6.0, devant, devant.cross(Vector3.UP)))
		t._verifier(absf(pas_de_cote[0] + float(passants[0].decalage)) > 1.2, "garde-fous : un passant ne se range pas devant un cheval qui arrive derrière lui (%.2f)" % pas_de_cote[0])
	else:
		print("chevaux : aucun passant sous la main pour essayer le pas de côté")
	s.malaise = true
	await _images(3)
	s.malaise = false
	t._verifier(not e.en_selle() and joueur.cheval == null and b.modele.global_position.distance_to(ou) < 1.5, "garde-fous : évanoui, le roi reste en selle")
	t._verifier(not String(h.promenade.empechement()).contains("pied à terre"), "garde-fous : à pied, la promenade se croit encore à cheval")
	await _images(20)
	# Un tram, un taxi : le cheval ne monte pas à bord.
	await _a_cote(b)
	t._verifier(h.agir() and e.en_selle(), "garde-fous : on ne remonte pas après le malaise (« %s »)" % e.action())
	await _images(40)
	joueur.embarquer(true)
	await _images(3)
	t._verifier(not e.en_selle() and joueur.cheval == null and b.modele.get_parent() == e and not b.forme.disabled, "garde-fous : le cheval monte dans le tram")
	t._verifier(e.action() == "", "garde-fous : passager, on propose encore « %s »" % e.action())
	joueur.embarquer(false)
	await _images(10)
	# Le guet emmène le roi : les chevaux volés qui sont près de lui rentrent, et il l'apprend en sortant du poste.
	await _a_cote(b)
	t._verifier(h.agir() and e.en_selle(), "garde-fous : on ne remonte pas après le tram (« %s »)" % e.action())
	await _images(40)
	entendu.clear()
	Sons.taire()
	e.saisir()
	await _images(20)
	t._verifier(not e.en_selle() and b.chez_lui and not b.vole and e.dans_le_manege(b.modele.global_position), "garde-fous : le guet ne ramène pas le cheval")
	t._verifier(await _attendre_que(func() -> bool: return _a_dit("saisi"), 4.0) and entendu.size() > 0 and entendu[-1].contains("Pioche"), "garde-fous : nul ne dit au roi où est passé son cheval (%s)" % ", ".join(entendu))
	t._verifier(h.reputation == -1 and s.larcin.delits == 1, "garde-fous : saisi, le cheval est compté comme rendu par le roi")
	if not passants.is_empty():
		pas_de_cote[1] = float(vie.call("_laisser_passer", passants[0], joueur.global_position + devant * 6.0, devant, devant.cross(Vector3.UP)))
		t._verifier(is_zero_approx(pas_de_cote[1]), "garde-fous : un passant se range devant un roi à pied qui le suit de loin (%.2f)" % pas_de_cote[1])
	# Rien à voler quand on a les mains prises : assis, on ne saute pas en selle.
	await _a_cote(_bete("brouette"))
	t._verifier(e.action() == "voler Brouette", "garde-fous : près de Brouette, « %s »" % e.action())
	joueur.basculer_camera_libre()
	await _images(3)
	t._verifier(e.action() == "", "garde-fous : la caméra libre vole des chevaux (« %s »)" % e.action())
	joueur.basculer_camera_libre()
	await _images(3)


# --- Les chevaux entre eux ------------------------------------------------------------------------------------------------

## Deux minutes de manège sans y toucher : chacun flâne, personne ne sort, personne ne traverse un obstacle ni un autre.
# --- Les portes -----------------------------------------------------------------------------------------------------------

## De combien le roi est dégagé du corps de ce cheval, à plat : négatif s'il est pris dedans.
func _hors_du_cheval(b: Ecurie.Bete) -> float:
	var p: Vector3 = b.corps.global_transform.affine_inverse() * joueur.global_position
	var demi := (b.forme.shape as BoxShape3D).size * 0.5
	return Vector2(maxf(absf(p.x) - demi.x, 0.0), maxf(absf(p.z) - demi.z, 0.0)).length() - _capsule().radius


## En selle devant une porte : le roi entre, le cheval reste dehors où il était ; et à la sortie, la porte pose le roi là où
## son cheval l'attend, sans qu'il y reste pris.
func _portes() -> void:
	var b := _bete("pioche")
	var porte: Dictionary = h.interieurs.portes["cathedrale"]
	var n := Vector3(porte["nx"], 0.0, porte["nz"]).normalized()
	var devant := Relief.au_sol(Vector3(porte["x"], 0.0, porte["z"]) + n * 2.6, 0.1)
	await _poser(devant, -n, 30)
	_remettre({"vols": 2, "dehors": {"pioche": [devant.x, devant.y, devant.z, atan2(n.x, n.z), 1]}, "monte": "pioche"})
	await _attendre_que(func() -> bool: return e.en_selle(), 3.0)
	await _images(30)
	t._verifier(e.en_selle() and joueur.global_position.distance_to(devant) < 1.5, "portes : le roi n'est pas en selle devant la cathédrale (%s)" % _ici())
	var ou := joueur.global_position
	# La porte s'ouvre : le roi est dedans, à pied ; le cheval est resté devant.
	h.interieurs.entrer_direct("cathedrale")
	await _images(10)
	t._verifier(String(h.interieurs.dedans) == "cathedrale" and not e.en_selle() and joueur.cheval == null and is_equal_approx(_capsule().height, 1.75),
		"portes : le roi entre à cheval dans la cathédrale")
	t._verifier(not b.chez_lui and b.modele.global_position.distance_to(ou) < 1.0 and not b.forme.disabled and b.modele.get_parent() == e,
		"portes : le cheval n'attend pas devant la porte (%s)" % _ou_est(b.modele))
	t._verifier(e.action() == "", "portes : dedans, on propose encore « %s »" % e.action())
	# Il ressort : la porte le pose là où attend le cheval. Il n'y reste pas pris, et il peut s'en aller.
	h.interieurs.sortir_direct(true)
	await _images(45)
	var sorti := _ici()
	t._verifier(String(h.interieurs.dedans) == "" and joueur.is_on_floor() and _hors_du_cheval(b) > -0.05, "portes : sorti, le roi est pris dans son cheval (de %.2f m, %s)" % [-_hors_du_cheval(b), sorti])
	t._verifier(await _mener(_ici() + (_ici() - _ou_est(b.modele)).normalized() * 4.0, false, 6.0, 1.2), "portes : sorti, le roi ne peut pas s'éloigner de son cheval (%s)" % _ici())
	# Et son cheval se remonte.
	await _a_cote(b)
	t._verifier(e.action() == "monter sur Pioche" and h.agir() and e.en_selle(), "portes : on ne remonte pas en sortant (« %s »)" % e.action())
	await _images(30)
	_remettre()
	await _poser(_en_3d(e._portail + e._vers_dehors * 7.0), _en_3d(-e._vers_dehors), 30)


func _flanerie() -> void:
	await _poser(_en_3d(e._portail + e._vers_dehors * 7.0 - e._le_long * 6.0), _en_3d(-e._vers_dehors), 30)
	var places := {}
	for b in e.betes:
		places[b.id] = _ou_est(b.modele)
	var loin := {}
	var pres_des_lices := INF
	var pres_d_un_obstacle := INF
	var entre_eux := INF
	var hors := 0
	for k in 120 * 4:
		await _images(15)
		for b in e.betes:
			var p := _ou_est(b.modele)
			loin[b.id] = maxf(float(loin.get(b.id, 0.0)), p.distance_to(places[b.id]))
			if not e.dans_le_manege(b.modele.global_position):
				hors += 1
			for i in e.manege.size():
				pres_des_lices = minf(pres_des_lices, Geometry2D.get_closest_point_to_segment(p, e.manege[i], e.manege[(i + 1) % e.manege.size()]).distance_to(p))
			for g in e._genes:
				pres_d_un_obstacle = minf(pres_d_un_obstacle, p.distance_to(g[0]) - float(g[1]))
			for autre in e.betes:
				if autre != b:
					entre_eux = minf(entre_eux, p.distance_to(_ou_est(autre.modele)))
			if k % 40 == 0:
				t._verifier(absf(b.modele.global_position.y - Relief.hauteur(p.x, p.y)) < 0.3, "flânerie : %s quitte le sol" % b.nom)
	var partis := loin.values().filter(func(x: float) -> bool: return x > 3.0).size()
	t._verifier(hors == 0, "flânerie : un cheval est sorti du manège tout seul (%d fois)" % hors)
	t._verifier(partis >= 4, "flânerie : %d chevaux seulement ont bougé en deux minutes" % partis)
	t._verifier(pres_des_lices > 0.6, "flânerie : un cheval frôle la lice à %.2f m" % pres_des_lices)
	t._verifier(pres_d_un_obstacle > -1.1, "flânerie : un cheval entre de %.2f m dans un obstacle" % -pres_d_un_obstacle)
	t._verifier(entre_eux > 1.2, "flânerie : deux chevaux se croisent à %.2f m" % entre_eux)
	t._verifier(e.planton_etat == Ecurie.DORT and e.vols == 0 and e.betes.all(func(x: Ecurie.Bete) -> bool: return x.chez_lui), "flânerie : il s'est passé quelque chose sans le roi")
	print("chevaux : en deux minutes, %d flâneurs, lice à %.2f m, obstacle à %.2f m, voisin à %.2f m" % [partis, pres_des_lices, pres_d_un_obstacle, entre_eux])
	# Le roi vient à l'un d'eux : il s'arrête et se laisse approcher.
	var b := _bete("brouette")
	b.pause = 0.0
	await _a_cote(b, 40)
	var avant := _ou_est(b.modele)
	await _images(90)
	t._verifier(_ou_est(b.modele).distance_to(avant) < 0.3 and e.action() == "voler Brouette", "flânerie : Brouette s'en va quand le roi approche (« %s »)" % e.action())


# --- La carte du livre ----------------------------------------------------------------------------------------------------

func _carte() -> void:
	var livre: CanvasLayer = t.principal.menu
	# Tant qu'on n'a pas vu la caserne, la carte n'en dit rien.
	await _poser(_en_3d(FUITE[4] + Vector2(-80.0, 60.0)), Vector3.ZERO, 20)
	e.charger({})
	t._verifier(e.sur_la_carte().is_empty(), "carte : la caserne y est avant qu'on l'ait vue")
	t._verifier(await _reperes_de_la_carte(livre) == 0, "carte : des chevaux sur la carte d'une partie neuve")
	# Vue, avec deux chevaux laissés en ville : un poney et une jument.
	var la := Vector3(FUITE[3].x, Relief.hauteur(FUITE[3].x, FUITE[3].y), FUITE[3].y)
	var ici := Vector3(FUITE[1].x, Relief.hauteur(FUITE[1].x, FUITE[1].y), FUITE[1].y)
	e.charger({"vols": 2, "connus": ["_lieu"], "dehors": {"boulon": [la.x, la.y, la.z, 1.0, 1], "pioche": [ici.x, ici.y, ici.z, 0.0, 1]}})
	await _images(5)
	var l := e.sur_la_carte()
	t._verifier(l.size() == 3 and l[0]["caserne"] and String(l[0]["nom"]) == String(e.donnees["lieu"]["nom"]) and String(l[1]["nom"]) == "Pioche" and String(l[2]["nom"]) == "Boulon",
		"carte : il manque la caserne, Pioche ou Boulon (%d)" % l.size())
	if l.size() == 3:
		t._verifier((l[0]["ou"] as Vector3).distance_to(Relief.au_sol(_en_3d(e.centre))) < 1.0 and (l[2]["ou"] as Vector3).distance_to(la) < 0.5, "carte : la caserne ou Boulon ne sont pas où ils sont")
		t._verifier(String(l[0]["details"][0]) == "Chevaux au manège : 4 sur 6." and String(l[0]["details"][1]) == "Chevaux que vous y avez pris : 2.", "carte : la caserne compte mal (%s)" % ", ".join(PackedStringArray(l[0]["details"])))
		t._verifier(String(l[1]["dit"]).ends_with("laissée") and String(l[1]["details"][1]).begins_with("Ramenée au manège, elle"), "carte : Pioche est une jument, et la carte l'oublie")
		t._verifier(String(l[2]["dit"]).ends_with("laissé") and String(l[2]["details"][1]).begins_with("Ramené au manège, il"), "carte : Boulon est un poney, et la carte l'oublie")
	t._verifier(await _reperes_de_la_carte(livre, "Boulon") == 3, "carte : la caserne, Pioche et Boulon ne sont pas sur la carte du livre")
	e.charger({})


## Ouvre la carte du livre, compte les repères des chevaux, lit la fiche de l'un d'eux, et referme.
func _reperes_de_la_carte(livre: CanvasLayer, fiche := "") -> int:
	livre.ouvrir("carte")
	for f in 90:
		if livre.visible:
			break
		await t.get_tree().process_frame
	await _images(8)
	var page: Control = livre._pages["carte"]
	var reperes: Array = page.carte.noms.reperes.filter(func(x: Dictionary) -> bool: return x["sorte"] == "cheval")
	for x: Dictionary in reperes:
		t._verifier(x["texture"] != null and String(x["dit"]) != "" and not (x["details"] as Array).is_empty(), "carte : le repère « %s » est incomplet" % x["nom"])
		if String(x["nom"]) == fiche:
			page._ouvrir_la_fiche(x)
			await _images(6)
			var lu := PackedStringArray()
			for n in page.find_children("*", "Label", true, false) + page.find_children("*", "RichTextLabel", true, false):
				if (n as Control).is_visible_in_tree():
					lu.append(String(n.text))
			var tout := "\n".join(lu)
			t._verifier(tout.contains(fiche) and tout.contains(String(x["dit"])) and tout.contains(String(x["details"][0])), "carte : la fiche de %s ne dit pas tout (%s)" % [fiche, tout.replace("\n", " / ").left(300)])
	livre.fermer()
	await _images(18)
	t._verifier(not livre.visible and not t.get_tree().paused, "carte : le livre ne se referme pas")
	return reperes.size()
