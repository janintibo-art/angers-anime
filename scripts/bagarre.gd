extends CanvasLayer
## Le mode de combat, pour de rire : coups de poing, coups du plat de la lame, parades, et la
## « Dignité » du roi à la place des points de vie. On voit des étoiles, on ne voit jamais de sang.
##
## R : se mettre en garde (ou dégainer, si une arme est à la ceinture). Clic gauche : frapper.
## Clic droit maintenu : parer ; une parade au dernier moment étourdit l'attaquant.
## G devant un passant, en garde : lever l'impôt. G devant les Écorcheurs : payer pour avoir la paix.
## Chiffres et répliques : rubriques « bagarre » et « racket » de donnees/survie.json.

const Combattant := preload("res://scripts/combattant.gd")
const Plan := preload("res://scripts/plan.gd")
const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Promenade := preload("res://scripts/promenade.gd")

const PORTEE_POING := 1.75
const PORTEE_ADVERSAIRE := 2.15
const PARADE_PARFAITE := 0.28
const REPOS_PARADE := 0.6     # pour être parfaite, une parade ne suit pas une autre de trop près
const PART_PAREE := 0.15
const REPRISE := 5.0          # dignité retrouvée par seconde, après un répit
const REPIT := 6.0
const ATTAQUANTS := 2         # jamais plus de deux à la fois sur le roi
const DELAI_IMPOT := 600.0
const LASSITUDE := 14.0       # un passant en colère ne court pas plus loin
## Les passantes qui sortent leur sac à main (modèles de vie.gd) ; les autres s'enfuient.
const PASSANTES := ["passant_0", "passant_2", "passant_3", "passant_5", "passant_9", "passant_11"]
## Celle-là ne paie jamais et ne court plus : elle frappe toujours.
const MAMIE := "passant_9"

## Mis à vrai par les tests qui n'ont pas besoin des Écorcheurs.
static var sans_bande := false

var survie: CanvasLayer
var histoire: Node3D
var joueur: CharacterBody3D
var dignite := 100.0
var en_garde := false         # poings levés, sans arme
var pare := false
var a_terre := false          # assis par terre, des étoiles plein la tête
var adversaires: Array[Combattant] = []
var alea := RandomNumberGenerator.new()
# La bande des Écorcheurs : "", "approche", "sommation", "combat" ou "depart".
var bande: Array[Combattant] = []
var phase := ""
var _temps := 0.0
var _depuis_parade := 0.0
var _parade_nette := false    # levée au bon rythme : peut étourdir l'attaquant
var _fin_parade := -9.0
var _libre_a := 0.0
var _impact := -1.0
var _coup_fort := false
var _rang := 0
var _dernier_poing := -9.0
var _dernier_recu := -99.0
var _intouchable := 0.0
var _agressif := 0.0          # le roi vient de frapper : il se défend, même sans garde
var _prochain_assaut := 0.0
var _reste_phase := 0.0
var _prochaine_bande := 100.0
var _sans_voir := 0.0
var _interpelle := false
var _imposes := {}
var _remplaces := {}          # combattant -> passant caché à sa place
var _retour_a := {}           # combattant -> heure à laquelle il doit avoir repris sa place
var _jauge: ProgressBar
var _bouton_garde: Button
var _bouton_parer: Button
var _voulu_parer := false
var _touches: Label


func preparer(p_survie: CanvasLayer, p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	survie = p_survie
	histoire = p_histoire
	joueur = p_joueur
	layer = 21
	alea.randomize()
	_jauge = survie.ajouter_jauge("couronne", Color("c3a0f0"))
	_jauge.get_parent().visible = false
	_touches = Label.new()
	_touches.text = Casque.dire("R : garde   Clic gauche : frapper   Clic droit : parer")
	_touches.anchor_left = 0.5
	_touches.anchor_right = 0.5
	_touches.offset_left = -400
	_touches.offset_right = 400
	_touches.offset_top = 108
	_touches.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Apparence.sur_l_image(_touches, 20)
	_touches.visible = false
	add_child(_touches)
	_boutons()


func _donnees(rubrique := "bagarre") -> Dictionary:
	return survie.donnees.get(rubrique, {})


func _phrase(cas: String, rubrique := "bagarre") -> String:
	return Repliques.phrase("%s/%s" % [rubrique, cas], _donnees(rubrique).get(cas, ""))


## Une phrase dite par ce passant-là : « Passante » pour une femme, « Passant » pour un homme. Un habitant, lui, a sa
## voix et sa rancune (rumeur.gd) : c'est le narrateur qui raconte.
func phrase_de(m: Object, cas: String, rubrique: String) -> String:
	if m.habitant != "":
		return histoire.rumeur.raconter("gestes/" + cas, histoire.rumeur.cerveaux[m.habitant])
	var autre := "Passant :" if String(m.fiche) in PASSANTES else "Passante :"
	var liste: Array = (_donnees(rubrique).get(cas, []) as Array).filter(func(t: String) -> bool: return not t.begins_with(autre))
	return Repliques.tirer("%s/%s/%s" % [rubrique, cas, autre], liste) if not liste.is_empty() else _phrase(cas, rubrique)


# --- La garde du roi ------------------------------------------------------------------------

## Le roi a les poings levés ou la lame au clair, ou bien il vient de frapper.
func se_defend() -> bool:
	return en_garde or survie.equipement.degainee or _temps < _agressif


## Poings levés ou lame sortie : devant un passant, G devient « lever l'impôt ».
func menacant() -> bool:
	return en_garde or survie.equipement.degainee


## Les touches de combat sont à l'écran.
func touches_affichees() -> bool:
	return _touches.visible


func basculer_garde() -> void:
	if en_garde:
		en_garde = false
		return
	var non: String = survie.equipement.call("interdit_ici", true)
	if non == "":
		en_garde = true
	else:
		survie.equipement.expliquer(non)


## Fin du combat (arrestation, boutique, dialogue) : chacun baisse les bras.
func cesser() -> void:
	en_garde = false
	pare = false
	_voulu_parer = false
	_impact = -1.0
	joueur.set("posture", "")
	joueur.set("ancre", false)
	joueur.set("regarde", Vector3.INF)
	adversaires.clear()


## Le guet emmène le roi, ou il s'est évanoui : plus personne ne l'attend dans la rue.
func disperser() -> void:
	cesser()
	if phase != "" and phase != "depart":
		_partir()


## Clic gauche sans arme : un direct, une main après l'autre ; le troisième compte double.
func poing() -> void:
	if not en_garde:
		if adversaires.is_empty():
			return
		basculer_garde()   # attaqué les bras ballants : le premier clic lève les poings
		return
	if _temps < _libre_a or pare or a_terre or survie.equipement.call("interdit_ici", true) != "":
		return
	_rang = _rang + 1 if _temps - _dernier_poing < 0.85 else 1
	_dernier_poing = _temps
	_coup_fort = _rang % 3 == 0
	viser()
	joueur.call("geste", "poing_g" if _rang % 2 == 1 else "poing_d", 0.30)
	Sons.jouer("fendre", -13.0, 1.55)
	_impact = _temps + (0.17 if _rang % 2 == 1 else 0.21)
	_libre_a = _temps + (0.52 if _coup_fort else 0.36)
	_agressif = _temps + 3.0


## Tourne le roi vers l'adversaire le plus proche de l'endroit où regarde le joueur.
func viser() -> void:
	var regard := Basis(Vector3.UP, float(joueur.get("lacet"))) * Vector3.FORWARD
	var mieux: Combattant = null
	var note := 3.6
	for c: Combattant in combattants():
		if not c.debout():
			continue
		var d := c.global_position - joueur.global_position
		d.y = 0
		var n := d.length() * (1.0 if regard.dot(d.normalized()) > 0.0 else 1.8)
		if n < note:
			note = n
			mieux = c
	var angle := float(joueur.get("lacet"))
	if mieux != null:
		var d := mieux.global_position - joueur.global_position
		angle = atan2(-d.x, -d.z)
	(joueur.get("corps_visuel") as Node3D).rotation.y = angle


## Tous ceux de la rue qui savent se battre (agents, Écorcheurs, passants en colère).
func combattants() -> Array:
	return survie.guet.troupe.get_children().filter(func(n: Node) -> bool: return n is Combattant and not n.is_queued_for_deletion())


## Le coup du roi arrive : le poing touche un seul adversaire, le plat de la lame tous ceux qui
## sont devant. Rend le nombre d'adversaires atteints, même s'ils ont paré.
func toucher(force: float, portee: float, mot: String, fort := true) -> int:
	var avant := -(joueur.get("corps_visuel") as Node3D).global_basis.z
	var poings := mot == "PAF !"
	var devant: Array[Combattant] = []
	for c: Combattant in combattants():
		if not c.debout():
			continue
		var d := c.global_position - joueur.global_position
		if absf(d.y) > 1.5:
			continue
		d.y = 0
		if d.length() > portee + 0.25 or (d.length() > 0.7 and avant.dot(d.normalized()) < 0.45):
			continue
		devant.append(c)
	if devant.is_empty():
		return 0
	if poings:
		var ici := joueur.global_position
		devant.sort_custom(func(x: Combattant, y: Combattant) -> bool:
			return x.global_position.distance_squared_to(ici) < y.global_position.distance_squared_to(ici))
		devant.resize(1)
	_agressif = _temps + 3.0
	for c in devant:
		var effet := c.recevoir(force, joueur.global_position, 3.4 + force, fort)
		if effet == Combattant.Effet.PARE:
			# Paré : la riposte ne tarde pas.
			survie.equipement.exclamer(c, "TOC", 2.15, 0.5)
			Sons.jouer("coup_mousse", -8.0, 1.25)
			Casque.vibrer(1, 0.35)
			c.prochaine_attaque = minf(c.prochaine_attaque, _temps + 0.35)
		else:
			survie.equipement.exclamer(c, "K.-O. !" if effet == Combattant.Effet.ASSOMME else mot, 2.15, 0.5)
			Sons.jouer("coup_poing" if poings else "coup_lame", -3.0, alea.randf_range(0.92, 1.08))
			Casque.vibrer(1, 0.8, 0.12)
		_touche(c, effet == Combattant.Effet.ASSOMME)
	return devant.size()


func _touche(c: Combattant, assomme: bool) -> void:
	if assomme:
		Sons.jouer("etoiles", -6.0)
		lacher(c)
	match c.camp:
		"guet":
			survie.larcin.denoncer(3 if assomme and survie.guet.niveau >= 2 else 2, null, true)
			if not c in adversaires and not assomme:
				engager(c)
		"loubard":
			if not assomme and phase != "combat":
				_combattre()
			if bande.all(func(b: Combattant) -> bool: return not b.debout()):
				_victoire()
		"passant":
			if assomme:
				histoire.annoncer(_phrase("passant_battu"), 4.5)
				_rendre_au_trottoir(c, 5.0)


## Un passant a pris le coup : il s'assoit, voit des étoiles, puis file. Tout le quartier l'a su.
func heurter(m: Object) -> void:
	if m.geste == "assomme":
		return
	m.pause = 6.0
	m.geste = "assomme"
	var etoiles := Combattant.etoiles()
	etoiles.position.y = 1.32
	(m.noeud as Node3D).add_child(etoiles)
	var tw := etoiles.create_tween()
	tw.tween_property(etoiles, "rotation:y", 26.0, 6.0)
	tw.tween_callback(etoiles.queue_free)
	tw.tween_callback(func() -> void:
		m.geste = ""
		survie.equipement.effrayer(m, "Aaah !", true))
	survie.equipement.exclamer(m.noeud, "BONK !", 1.9)
	Sons.jouer("etoiles", -8.0)
	histoire.reputation -= 1
	histoire.annoncer(phrase_de(m, "passant_frappe", "bagarre"), 4.5)
	Rumeur.fait("coup", m.habitant)
	survie.larcin.denoncer(2, survie.larcin.call("_chercher_temoin", m), survie.guet.temoin_du_guet())


# --- Les adversaires -------------------------------------------------------------------------------

func accueillir(c: Combattant) -> void:
	c.coup_porte.connect(_coup_adverse)


func engage(c: Combattant) -> bool:
	return c in adversaires


func engager(c: Combattant) -> void:
	if not c in adversaires:
		adversaires.append(c)
		c.prochaine_attaque = _temps + alea.randf_range(0.7, 1.6)


func lacher(c: Combattant) -> void:
	adversaires.erase(c)
	c.posture = ""


## Deux attaquent, les autres tournent autour ; personne ne frappe en même temps qu'un autre.
func _mener() -> void:
	var guet: CanvasLayer = survie.guet
	# Les agents en poursuite se battent si le roi se défend, sinon ils l'arrêtent.
	for a in guet.agents:
		var d: float = a.c.global_position.distance_to(joueur.global_position)
		if engage(a.c):
			if d > 12.0 or not se_defend() or a.part:
				lacher(a.c)
		elif guet.niveau > 0 and not a.part and a.c.debout() and d < 7.0 and se_defend() and (a.voit or d < 3.0):
			engager(a.c)
	# (Sans type : un combattant déjà parti ne peut plus être passé comme tel.)
	adversaires = adversaires.filter(func(c) -> bool: return is_instance_valid(c) and c.debout())
	if adversaires.is_empty():
		return
	var ici := joueur.global_position
	adversaires.sort_custom(func(x: Combattant, y: Combattant) -> bool:
		return x.global_position.distance_squared_to(ici) < y.global_position.distance_squared_to(ici))
	for k in adversaires.size():
		var c := adversaires[k]
		var d := c.global_position - ici
		d.y = 0
		var distance := d.length()
		c.regarder(ici)
		c.posture = "garde"
		if k >= ATTAQUANTS or a_terre:
			# En attente : à distance, chacun de son côté.
			var angle := atan2(d.x, d.z) + (0.5 if k % 2 == 0 else -0.5)
			if distance < 2.8 or distance > 4.6:
				c.aller(ici + Vector3(sin(angle), 0, cos(angle)) * 3.6, 2.8 if distance < 8.0 else 5.4)
			else:
				c.arreter()
			continue
		if distance > 1.65:
			c.aller(ici + d.normalized() * 1.1, 5.6 if distance > 6.0 else 3.6)
			continue
		c.arreter()
		if c.disponible() and _temps >= c.prochaine_attaque and _temps >= _prochain_assaut and _temps > _intouchable:
			c.attaquer()
			c.prochaine_attaque = _temps + alea.randf_range(1.5, 2.7)
			_prochain_assaut = _temps + 0.6


## L'arme d'un adversaire s'abat.
func _coup_adverse(c: Node3D) -> void:
	var d := joueur.global_position - c.global_position
	if absf(d.y) > 1.5 or histoire.occupe() or survie.malaise or a_terre:
		return
	d.y = 0
	var devant := -c.global_basis.z
	if d.length() > PORTEE_ADVERSAIRE or (d.length() > 0.6 and devant.dot(d.normalized()) < 0.4):
		Sons.jouer("fendre", -14.0, 0.8)
		return
	if _temps < _intouchable:
		return
	var face := -(joueur.get("corps_visuel") as Node3D).global_basis.z
	var pare_bien: bool = pare and face.dot(-d.normalized()) > 0.1
	if pare_bien and _parade_nette and _depuis_parade < PARADE_PARFAITE:
		(c as Combattant).etourdir(1.8)
		survie.equipement.exclamer(joueur, "TING !", 2.2, 0.5)
		Sons.jouer("parade", -1.0)
		Casque.vibrer(0, 0.7, 0.10)
		return
	var degats: float = (c as Combattant).force * (0.5 if survie.tranquille else 1.0) * (PART_PAREE if pare_bien else 1.0) * float(survie.effet_habits("dignite"))
	dignite = maxf(dignite - degats, 0.0)
	_dernier_recu = _temps
	joueur.call("pousser", d.normalized() * (1.5 if pare_bien else 4.0))
	for main in 2:
		Casque.vibrer(main, 0.3 if pare_bien else 0.9, 0.10 if pare_bien else 0.22)
	if pare_bien:
		Sons.jouer("coup_mousse", -8.0, 1.2)
		survie.equipement.exclamer(joueur, "TOC", 2.1, 0.5)
	else:
		_intouchable = _temps + 0.55
		_libre_a = maxf(_libre_a, _temps + 0.28)
		_impact = -1.0
		joueur.call("geste", "encaisser", 0.26)
		Sons.jouer("coup_mousse", -3.0, alea.randf_range(0.9, 1.1))
		survie.equipement.exclamer(joueur, ["BOING !", "POUF !", "SPROTCH !"][alea.randi() % 3], 2.1, 0.5)
	if dignite <= 0.0:
		_vaincu(c as Combattant)


func _vaincu(par: Combattant) -> void:
	Chronique.noter("defaites")
	match par.camp:
		"guet":
			survie.guet.arreter_le_roi()
		"loubard":
			_a_terre_pour(3.4)
			_detrousser()
		_:
			_a_terre_pour(2.8)
			histoire.annoncer(_phrase("passant_gagne"), 4.5)
			_rendre_au_trottoir(par, 1.5)


## Le roi s'assoit par terre et voit des étoiles : vexé, mais entier.
func _a_terre_pour(duree: float) -> void:
	a_terre = true
	survie.equipement.call("_rengainer_vite")
	cesser()
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	joueur.call("tenir", "assomme")
	Sons.jouer("etoiles", -4.0)
	var etoiles := Combattant.etoiles()
	etoiles.position.y = 1.35
	(joueur.get("corps_visuel") as Node3D).add_child(etoiles)
	var tw := etoiles.create_tween()
	tw.tween_property(etoiles, "rotation:y", duree * 4.5, duree)
	await tw.finished
	etoiles.queue_free()
	joueur.call("lacher")
	if not histoire.occupe() and not survie.malaise:
		joueur.set("bloque", false)
	dignite = maxf(dignite, 45.0)
	_intouchable = _temps + 2.0
	a_terre = false


# --- Lever l'impôt ------------------------------------------------------------------------------------

## G devant un passant, en garde : il paie, appelle le guet, s'enfuit, rit, ou sort son sac à main.
func racketter(m: Object) -> void:
	if m == null or not menacant():
		return
	var cle := m.get_instance_id()
	if _temps < float(_imposes.get(cle, -1.0)):
		histoire.annoncer(_phrase("deja", "racket"), 3.5)
		return
	_imposes[cle] = _temps + DELAI_IMPOT
	histoire.call("_tourner_vers", m.noeud, joueur.global_position)
	var d: Vector3 = m.noeud.global_position - joueur.global_position
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-d.x, -d.z)
	histoire.reputation -= 1
	var temoin: Object = survie.larcin.call("_chercher_temoin", m)
	var agent: bool = survie.guet.temoin_du_guet()
	var chances: Dictionary = _donnees("racket").get("chances", {})
	var de := alea.randi_range(1, 100)
	var issue := "fuit"
	for cas in ["paie", "appelle", "rit", "riposte", "fuit"]:
		de -= int(chances.get(cas, 20))
		if de <= 0:
			issue = cas
			break
	subir_l_impot(m, "riposte" if m.fiche == MAMIE else issue, temoin, agent)


## Ce que fait la victime ; à part, pour que les tests choisissent l'issue.
func subir_l_impot(m: Object, issue: String, temoin: Object, agent: bool) -> void:
	if issue == "riposte" and not String(m.fiche) in PASSANTES:
		issue = "fuit"
	var phrase := phrase_de(m, issue, "racket")
	match issue:
		"paie":
			var somme: int = [100, 150, 200, 200, 300, 500][alea.randi() % 6]
			survie.argent += somme
			phrase += "\n+ %s" % survie.call("euros", somme)
			Sons.jouer("pieces", -5.0)
			m.pause = maxf(m.pause, 3.2)
			m.geste = "mains"
			_fuir_apres(m, 3.2)
		"appelle":
			temoin = m
			survie.equipement.exclamer(m.noeud, "Au voleur !")
		"rit":
			m.pause = maxf(m.pause, 4.0)
			m.geste = "rire"
			Sons.jouer("rire", -6.0)
		"riposte":
			_en_colere(m)
		_:
			survie.equipement.effrayer(m, "Aaah !", true)
	histoire.annoncer(phrase, 4.5)
	Rumeur.fait("impot", m.habitant)
	if temoin != null or agent:
		survie.larcin.denoncer(1, temoin, agent)
	histoire.sauvegarder()


func _fuir_apres(m: Object, delai: float) -> void:
	await get_tree().create_timer(delai).timeout
	m.geste = ""
	survie.equipement.effrayer(m, "!", true)


## Le passant se fâche : un combattant prend sa place sur le trottoir, sac à main au poing.
func _en_colere(m: Object) -> void:
	var c := Combattant.new()
	c.preparer(survie.guet.plan, m.fiche, "sac_a_main", histoire.principal.reglages.get("contours_passants", true))
	c.camp = "passant"
	c.nom = "Passante"
	c.vie = 3.0
	c.vie_max = 3.0
	c.force = 8.0
	c.adresse = 0.25
	c.duree_etoiles = 5.0
	survie.guet.troupe.add_child(c)
	c.global_transform = Transform3D(Basis(Vector3.UP, (m.noeud as Node3D).rotation.y), m.noeud.global_position + Vector3(0, 0.05, 0))
	(m.noeud as Node3D).visible = false
	(m.corps as CollisionObject3D).collision_layer = 0
	m.pause = 9999.0
	_remplaces[c] = m
	accueillir(c)
	survie.equipement.exclamer(c, "Ah non !", 2.1)
	engager(c)


## Fin de la colère. Une dame qui a gagné savoure un instant ; une dame sonnée se relève d'abord.
func _rendre_au_trottoir(c: Combattant, delai: float) -> void:
	lacher(c)
	c.regarder(Vector3.INF)
	c.arreter()
	c.pause = delai


## Un passant en colère se lasse quand le roi file, puis retourne à sa place ; là, ou dès que
## personne ne regarde, le vrai passant reprend son chemin.
func _calmer_les_passants() -> void:
	var absent: bool = String(histoire.interieurs.get("dedans")) != "" or histoire.a_bord != null
	for c in _remplaces.keys():
		if not is_instance_valid(c):
			_reprendre_le_trottoir(c)
			continue
		if engage(c):
			if absent or c.global_position.distance_to(joueur.global_position) > LASSITUDE:
				_rendre_au_trottoir(c, 0.8)
			continue
		if not c.debout() or c.pause > 0.0:
			continue
		var place: Vector3 = _remplaces[c].noeud.global_position
		if c.but == Vector3.INF:
			c.aller(place, 2.2)
			_retour_a[c] = _temps + 12.0
		var loin := Vector2(place.x - c.global_position.x, place.z - c.global_position.z).length()
		if loin < 0.5 or _temps > float(_retour_a.get(c, INF)) \
				or not (survie.guet.a_l_image(c.global_position) or survie.guet.a_l_image(place)):
			_reprendre_le_trottoir(c)


func _reprendre_le_trottoir(c: Variant) -> void:
	var m: Object = _remplaces[c]
	_remplaces.erase(c)
	_retour_a.erase(c)
	(m.noeud as Node3D).visible = true
	(m.corps as CollisionObject3D).collision_layer = 1
	m.pause = 0.0
	if is_instance_valid(c):
		(m.noeud as Node3D).rotation.y = c.rotation.y
		c.queue_free()


# --- Les Écorcheurs --------------------------------------------------------------------------------------

## Vont-ils venir ? La nuit, si l'on transporte des bouteilles, ou si l'on doit de l'argent à Griotte.
func _faire_venir_la_bande() -> void:
	if phase != "" or sans_bande or Promenade.treve or _temps < _prochaine_bande:
		return
	_prochaine_bande = _temps + 4.0
	if survie.tranquille or survie.guet.niveau > 0 or not adversaires.is_empty() or a_terre or joueur.get("camera_libre") or joueur.get("assis"):
		return
	var dette: bool = survie.larcin.dettes.has("griotte")
	if not (int(histoire.principal.get("ambiance")) == 2 or int(survie.sac.get("guignolet", 0)) >= 2 or dette):
		return
	for a in survie.guet.agents:
		if a.c.global_position.distance_to(joueur.global_position) < 45.0:
			return   # pas sous le nez du guet
	appeler_la_bande()


## Fait surgir la bande au coin d'une rue. Faux si aucun endroit ne convient pour l'instant.
func appeler_la_bande() -> bool:
	var p: Variant = survie.guet.point_d_apparition(20.0, 42.0, 6)
	if p == null:
		return false
	for k in 2:
		var c: Variant = Plan.libre_pres_de(Plan.case_de((p as Vector3) + Vector3(1.3 * k, 0, 0.8 * k)), 3)
		if c == null:
			continue
		var l := Combattant.new()
		l.preparer(survie.guet.plan, "loubard_a" if k == 0 else "loubard_b", "baguette", histoire.principal.reglages.get("contours_passants", true))
		l.camp = "loubard"
		l.nom = "Loubard"
		l.vie = 5.0 if k == 0 else 4.0
		l.vie_max = l.vie
		l.force = 12.0 if k == 0 else 14.0
		l.adresse = 0.40
		survie.guet.troupe.add_child(l)
		l.global_position = Plan.centre(c) + Vector3(0, 0.1, 0)
		accueillir(l)
		bande.append(l)
	phase = "approche"
	_interpelle = false
	_reste_phase = 45.0
	_sans_voir = 0.0
	return true


## La bourse qu'ils réclament : un cinquième, deux euros au moins.
func rancon() -> int:
	return clampi(maxi(survie.argent / 5, 200), 0, int(survie.argent))


func payer_la_bande() -> void:
	if phase != "sommation":
		return
	var somme := rancon()
	survie.argent -= somme
	Sons.jouer("pieces", -5.0)
	histoire.annoncer("%s\n− %s" % [_phrase("paye" if somme > 0 else "sans_le_sou"), survie.call("euros", somme)], 5.0)
	_partir()


func _combattre() -> void:
	if phase == "combat":
		return
	phase = "combat"
	_sans_voir = 0.0
	for b in bande:
		if b.debout():
			engager(b)


func _partir() -> void:
	phase = "depart"
	_reste_phase = 40.0
	for b in bande:
		lacher(b)
		b.regarder(Vector3.INF)
		b.arreter()


func _victoire() -> void:
	if phase == "depart" or phase == "":
		return
	Chronique.noter("victoires")
	Rumeur.fait("ecorcheurs")
	var butin: int = [150, 200, 250, 300, 400][alea.randi() % 5]
	survie.argent += butin
	histoire.reputation += 1
	histoire.drapeaux["ecorcheurs_battus"] = true
	Sons.jouer("jingle_bon", -4.0)
	histoire.annoncer("%s\n+ %s" % [_phrase("victoire"), survie.call("euros", butin)], 6.0)
	_partir()
	histoire.sauvegarder()


## Battu par eux : la bourse s'allège, et une bouteille s'en va.
func _detrousser() -> void:
	var somme: int = survie.argent * 3 / 10
	survie.argent -= somme
	Rumeur.fait("detrousse")
	var phrase := "%s\n− %s" % [_phrase("detrousse"), survie.call("euros", somme)]
	if survie.call("retirer", "guignolet"):
		survie.trafic.perdre(1)
		phrase += ", et une bouteille"
	histoire.annoncer(phrase, 6.0)
	_partir()
	histoire.sauvegarder()


func _mener_la_bande(delta: float) -> void:
	if phase == "":
		return
	bande = bande.filter(func(b) -> bool: return is_instance_valid(b) and not b.is_queued_for_deletion())
	if bande.is_empty():
		phase = ""
		_prochaine_bande = _temps + alea.randf_range(70.0, 140.0)
		return
	_reste_phase -= delta
	var ici := joueur.global_position
	var pres := INF
	for b in bande:
		pres = minf(pres, b.global_position.distance_to(ici))
	# Une ronde qui passe les fait décamper.
	if phase != "depart":
		for a in survie.guet.agents:
			if a.c.debout() and a.c.global_position.distance_to(bande[0].global_position) < 15.0 and survie.guet.niveau == 0:
				histoire.annoncer(_phrase("guet_en_vue"), 4.5)
				_partir()
				return
	var absent: bool = String(histoire.interieurs.get("dedans")) != "" or histoire.a_bord != null
	match phase:
		"approche":
			if absent or _reste_phase <= 0.0 or pres > 75.0 or joueur.get("assis"):
				_partir()
				return
			for k in bande.size():
				bande[k].aller(ici + Vector3(0.9 * k, 0, 0.5 * k), 3.4 if pres < 14.0 else 4.6)
			if pres < 12.0 and not _interpelle:
				_interpelle = true   # de quoi prendre ses jambes à son cou
				survie.equipement.exclamer(bande[0], "Hé, papy !", 2.2)
				Sons.jouer("rire", -10.0, 0.8)
			if pres < 3.4:
				phase = "sommation"
				_reste_phase = 7.0
				histoire.annoncer(_phrase("sommation" if not survie.larcin.dettes.has("griotte") else "sommation_dette"), 6.0)
				Sons.jouer("rire", -8.0, 0.8)
		"sommation":
			for b in bande:
				b.arreter()
				b.regarder(ici)
				b.posture = "garde"
			if se_defend() or _reste_phase <= 0.0 or pres > 6.5:
				histoire.annoncer(_phrase("refus"), 4.0)
				_combattre()
		"combat":
			_sans_voir = _sans_voir + delta if pres > 16.0 or absent else 0.0
			for b in bande:
				if b.debout() and not engage(b):
					engager(b)
			if _sans_voir > 8.0 or pres > 60.0:
				histoire.annoncer(_phrase("semes"), 4.5)
				_partir()
		"depart":
			for b in bande.duplicate():
				var d: float = b.global_position.distance_to(ici)
				if d > 60.0 or (d > 24.0 and not survie.guet.a_l_image(b.global_position)) or _reste_phase <= 0.0:
					b.queue_free()
					continue
				if b.debout() and (b.but == Vector3.INF or b.arrive(1.5)):
					var angle := alea.randf() * TAU
					var c: Variant = Plan.libre_pres_de(Plan.case_de(ici + Vector3(cos(angle), 0, sin(angle)) * 55.0), 5)
					if c != null:
						b.aller(Plan.centre(c), 5.0)


# --- Déroulement -----------------------------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	if histoire == null or not histoire.get("pret"):
		return
	if histoire.occupe() or survie.malaise:
		if pare or en_garde or not adversaires.is_empty():
			if histoire.dialogue.ouvert or survie.malaise:
				cesser()
		return
	_temps += delta
	if a_terre:
		joueur.set("bloque", true)   # même si on a ouvert puis refermé le sac entre-temps
	if en_garde and survie.equipement.call("interdit_ici", true) != "":
		en_garde = false
	_parer(delta)
	if _impact >= 0.0 and _temps >= _impact:
		_impact = -1.0
		if toucher(2.0 if _coup_fort else 1.0, PORTEE_POING, "PAF !", _coup_fort) == 0:
			_passant_devant(1.5)
	_mener()
	_calmer_les_passants()
	_mener_la_bande(delta)
	_faire_venir_la_bande()
	# Face à l'adversaire le plus proche, la garde haute.
	var proche := adversaires[0] if not adversaires.is_empty() else null
	if proche != null and proche.global_position.distance_to(joueur.global_position) < 6.0 and se_defend():
		joueur.set("regarde", proche.global_position)
	else:
		joueur.set("regarde", Vector3.INF)
	var garde: bool = en_garde or (survie.equipement.degainee and proche != null)
	joueur.set("posture", "parer" if pare else ("garde" if garde else ""))
	if _temps - _dernier_recu > REPIT:
		dignite = minf(dignite + REPRISE * delta, 100.0)


## Un passant sur le trajet du poing ou de la lame.
func _passant_devant(portee: float) -> bool:
	var avant := -(joueur.get("corps_visuel") as Node3D).global_basis.z
	for m in survie.equipement.call("_passants_a", portee):
		var d: Vector3 = m.noeud.global_position - joueur.global_position
		d.y = 0
		if d.length() < 0.5 or avant.dot(d.normalized()) > 0.45:
			heurter(m)
			return true
	return false


func _parer(delta: float) -> void:
	var voulu: bool = (_voulu_parer or Input.is_action_pressed(&"parer")) and menacant() and not a_terre
	if voulu and not pare and _temps >= _libre_a:
		pare = true
		_depuis_parade = 0.0
		_parade_nette = _temps - _fin_parade > REPOS_PARADE
		if not adversaires.is_empty():
			viser()
	elif not voulu and pare:
		pare = false
		_fin_parade = _temps
	if pare:
		_depuis_parade += delta
	joueur.set("ancre", pare)


## Ce que la touche G propose ici, à la place de la manche ; vide s'il n'y a rien.
func proposition() -> String:
	if phase == "sommation":
		return "payer %s" % survie.call("euros", rancon()) if rancon() > 0 else "montrer une bourse vide"
	if menacant() and survie.call("_passant_proche") != null and adversaires.is_empty():
		return "lever l'impôt"
	return ""


## Touche G quand une proposition est affichée. Faux s'il n'y en a pas.
func accepter() -> bool:
	if phase == "sommation":
		payer_la_bande()
		return true
	if proposition() != "":
		racketter(survie.call("_passant_proche"))
		return true
	return false


func _process(_delta: float) -> void:
	if histoire == null or not histoire.get("pret"):
		return
	_jauge.value = dignite
	_jauge.get_parent().visible = dignite < 99.5 or not adversaires.is_empty()
	var tactile: bool = survie.call("_tactile")
	var possible: bool = not histoire.occupe() and not survie.malaise and survie.equipement.call("interdit_ici", true) != "-"
	_bouton_garde.visible = tactile and possible and survie.equipement.portee == ""
	_bouton_garde.text = "Se calmer" if en_garde else "Se battre"
	_bouton_parer.visible = tactile and possible and menacant()
	_touches.visible = possible and not tactile and (menacant() or not adversaires.is_empty() or phase == "sommation")
	if not _bouton_parer.visible:
		_voulu_parer = false


func _boutons() -> void:
	_bouton_garde = survie.bouton_tactile("barre", "Se battre", basculer_garde, [4, "gantelet"])
	_bouton_parer = survie.bouton_tactile("rond", "Parer", func() -> void: pass, [140.0, Vector2(-108, -264)])
	_bouton_parer.button_down.connect(func() -> void: _voulu_parer = true)
	_bouton_parer.button_up.connect(func() -> void: _voulu_parer = false)
