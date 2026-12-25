extends CanvasLayer
## Le guet municipal (institution inventée) : des agents en képi patrouillent dans le centre,
## accourent quand un délit est dénoncé, poursuivent le roi par les rues, perdent sa trace s'il
## se cache, et l'emmènent au poste s'ils mettent la main dessus.
##
## Les képis en haut de l'écran donnent le niveau de recherche (0 à 3) ; la barre dessous se vide
## pendant qu'on oublie le roi. Textes, vitesses et amendes : rubrique « guet » de donnees/survie.json.
## Les agents sont des combattants (combattant.gd) ; quand le roi se défend, bagarre.gd les mène.
##
## Leur juridiction s'arrête au bord du centre (celui du plan des piétons). Au sud, personne n'accourt,
## mais les témoins écrivent : le courrier attend le roi à son retour.

const Plan := preload("res://scripts/plan.gd")
const Relief := preload("res://scripts/relief.gd")
const Combattant := preload("res://scripts/combattant.gd")
const Modeles := preload("res://scripts/modeles.gd")
const Equipement := preload("res://scripts/equipement.gd")
const Sons := preload("res://scripts/sons.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Effets := preload("res://scripts/effets.gd")
const Promenade := preload("res://scripts/promenade.gd")

const POSTE := "commerce_guet"
## Niveau de recherche -> nombre d'agents, allure (m/s), secondes sans voir le roi avant l'oubli.
const NOMBRE := [0, 2, 3, 4]
const ALLURES := [1.3, 5.6, 6.3, 7.0]
const OUBLI := [0.0, 14.0, 22.0, 32.0]
const VUE_JOUR := 38.0
const VUE_NUIT := 28.0
const VUE_PATROUILLE := 22.0
const PORTEE_MAIN := 1.75
const DUREE_PRISE := 1.4
## Un agent qui voit une lame sortie prévient d'abord, puis donne l'alerte.
const AVERTISSEMENT := 5.0
## Un agent qui s'attarde à moins de FLAIR mètres d'une cachette finit par la trouver.
const FLAIR := 1.35
const DUREE_FLAIR := 1.0
## Hauteur du haut de la couronne quand le roi est accroupi.
const COURONNE := 1.34
const VAGUES := 2
## Secondes entre le retour du roi au centre et l'arrivée du courrier de ses méfaits au sud.
const COURRIER := 9.0

## Mis à vrai par les tests qui ne portent pas sur la police.
static var desactive := false

var survie: CanvasLayer
var histoire: Node3D
var joueur: CharacterBody3D
var plan := Plan.new()
## Tous ceux qui se battent dans la rue sont rangés ici : cachés et arrêtés avec elle.
var troupe: Node3D
var agents: Array[Agent] = []
var niveau := 0
var vu := false             # un agent a le roi sous les yeux
var dernier := Vector3.INF  # dernier endroit où on l'a vu
var arrestation := false
var alea := RandomNumberGenerator.new()
var _temps := 0.0
var _reste := 0.0           # avant l'oubli
var _sur_place := false     # un agent est arrivé là où l'on cherche
var _alerte_a := 0.0
var _depuis_vu := 0.0
var _a_venir := 0
var _arrivee := 0.0
var _prochain_essai := 0.0
var _prochaine_ronde := 12.0
var _prochaine_sommation := 0.0
var _renforts := 0
var _renfort_a := -1.0
var _prise := 0.0
var _avertissement := 0.0
var _suivant := 0           # alterne les deux modèles d'agents
var _vu_se_cacher := false
var _courrier := 0           # gravité des délits commis hors du centre
var _courrier_dans := 0.0
var _journal_tenu: MeshInstance3D
var _kepis: Kepis
var _fleches: Fleches
var _mot: Label
var _barre: ProgressBar


class Agent:
	var c: Combattant
	var ronde := true        # en patrouille tant qu'aucune alerte ne l'appelle
	var part := false        # rentre au poste et disparaît
	var voit := false
	var regard_a := 0.0
	var signe_a := 0.0       # pas de nouveau « ! » au-dessus de sa tête avant cette heure
	var attente := 0.0
	var ecart := Vector3.ZERO
	var fouille := false     # cherche autour du dernier endroit connu
	var soupcon := 0.0       # secondes passées juste à côté du roi caché


## Trois képis : autant de pleins que le niveau de recherche.
class Kepis:
	extends Control
	var niveau := 0
	var battement := 0.0

	func _draw() -> void:
		for k in 3:
			var plein := k < niveau
			var c := Vector2(size.x * 0.5 + (k - 1) * 58.0, size.y * 0.55)
			var e := 1.0 + (0.10 * battement if plein else 0.0)
			var encre := Color(0.10, 0.08, 0.20, 0.95 if plein else 0.35)
			var drap := Color(0.27, 0.32, 0.72) if plein else Color(0.10, 0.08, 0.20, 0.25)
			var calotte := PackedVector2Array([Vector2(-17, 4), Vector2(-15, -15), Vector2(-9, -19), Vector2(11, -19), Vector2(16, -15), Vector2(18, 4)])
			var visiere := PackedVector2Array([Vector2(-18, 9), Vector2(-27, 15), Vector2(-24, 18), Vector2(-8, 13), Vector2(4, 10)])
			draw_colored_polygon(_place(calotte, c, e), drap)
			if plein:
				draw_colored_polygon(_place(PackedVector2Array([Vector2(-18, 4), Vector2(18, 4), Vector2(18, 10), Vector2(-18, 10)]), c, e), Color(0.95, 0.45, 0.24))
				draw_circle(c + Vector2(-4, -8) * e, 4.0 * e, Color(1.0, 0.84, 0.35))
			draw_colored_polygon(_place(visiere, c, e), encre)
			var bord := PackedVector2Array([Vector2(-18, 10), Vector2(-17, 4), Vector2(-15, -15), Vector2(-9, -19), Vector2(11, -19), Vector2(16, -15), Vector2(18, 4), Vector2(18, 10), Vector2(-18, 10)])
			draw_polyline(_place(bord, c, e), encre, 2.5, true)

	func _place(points: PackedVector2Array, c: Vector2, e: float) -> PackedVector2Array:
		var r := PackedVector2Array()
		for p in points:
			r.append(c + p * e)
		return r


## Au bord de l'écran, une pointe rouge vers chaque agent qui court après le roi sans être visible.
class Fleches:
	extends Control
	var angles := PackedFloat32Array()

	func _draw() -> void:
		var c := size * 0.5
		var rayon := Vector2(size.x * 0.40, size.y * 0.36)
		for a in angles:
			var d := Vector2(cos(a), sin(a))
			var p := c + d * rayon
			var n := Vector2(-d.y, d.x)
			var pointe := PackedVector2Array([p + d * 20.0, p - d * 10.0 + n * 15.0, p - d * 3.0, p - d * 10.0 - n * 15.0])
			draw_colored_polygon(pointe, Color(1.0, 0.36, 0.26, 0.9))
			pointe.append(pointe[0])
			draw_polyline(pointe, Color(0.12, 0.06, 0.16, 0.9), 2.5, true)


func preparer(p_survie: CanvasLayer, p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	survie = p_survie
	histoire = p_histoire
	joueur = p_joueur
	layer = 21
	alea.randomize()
	troupe = Node3D.new()
	troupe.name = "Troupe"
	histoire.add_child(troupe)
	_interface()


func _donnees() -> Dictionary:
	return survie.donnees.get("guet", {})


## `qui` : l'agent qui parle, pour que la voix soit la sienne.
func _phrase(cas: String, qui: Agent = null) -> String:
	var v: Variant = _donnees().get(cas, "")
	if qui and v is Array:
		return Repliques.tirer("guet/%s/%s" % [cas, qui.c.nom], Repliques.de(qui.c.nom, v))
	return Repliques.phrase("guet/" + cas, v)


func _nuit() -> bool:
	return int(histoire.principal.get("ambiance")) == 2


func _dedans() -> String:
	return String(histoire.interieurs.get("dedans"))


## Caché pour de bon : dans un massif ou derrière un journal, sans qu'on l'ait vu s'y mettre.
func cache() -> bool:
	return String(joueur.get("cachette")) != "" and not _vu_se_cacher


func recherche() -> bool:
	return niveau > 0


## Vrai quand la musique doit s'emballer.
func poursuite() -> bool:
	return niveau > 0 and not arrestation and (vu or _depuis_vu < 6.0)


## Au-delà du centre, le guet n'a plus ni plan ni paperasse. Les salles, elles, sont toutes au centre.
func hors_du_centre() -> bool:
	var p := joueur.global_position
	return Relief.dehors(p) and not Plan.couvre(p.x, p.z)


## Le roi vient de franchir la limite, képis aux trousses : ils s'arrêtent net.
func _a_la_limite() -> void:
	oublier(false)
	Sons.jouer("sifflet", -10.0)
	histoire.annoncer(_phrase("limite"), 6.0)


## Un rapport écrit part pour le poste (le planton de la caserne, ecurie.gd) : personne ne téléphone, rien ne s'annonce.
## Au centre, c'est un délit comme un autre.
func prevenir(gravite: int) -> void:
	if desactive or Promenade.treve or arrestation:
		return
	if hors_du_centre():
		_courrier = maxi(_courrier, gravite)
		_courrier_dans = COURRIER
	else:
		signaler(gravite)


## De retour au centre après des méfaits au sud : une carte postale est arrivée au poste avant lui.
func _lire_le_courrier(delta: float) -> void:
	if _courrier == 0 or niveau > 0 or histoire.a_bord != null or _dedans() != "":
		return
	_courrier_dans -= delta
	if _courrier_dans <= 0.0:
		var gravite := mini(_courrier, 2)
		_courrier = 0
		signaler(gravite)
		histoire.annoncer(_phrase("courrier"), 6.0)


# --- Alerte -------------------------------------------------------------------------------

## Un délit est connu. `gravite` : 1 larcin, 2 coup ou flagrant délit, 3 tout le poste.
## `temoin` : le passant qui téléphone, ou null. `immediat` : un agent l'a vu faire.
func signaler(gravite: int, temoin: Object = null, immediat := false) -> void:
	if desactive or Promenade.treve or arrestation or histoire.a_bord != null:
		return
	if hors_du_centre():
		_courrier = maxi(_courrier, gravite)
		_courrier_dans = COURRIER
		if temoin != null and temoin.get("modele") != null:
			temoin.pause = maxf(temoin.pause, 6.0)
			temoin.geste = "telephone"
			histoire.call("_tourner_vers", temoin.noeud, joueur.global_position)
		histoire.annoncer(_phrase("hors"), 6.0)
		return
	if _dedans() != "":
		# Vol en boutique : le commerçant appelle, et le guet attendra devant la porte.
		dernier = histoire.interieurs.get("retour")
	else:
		dernier = joueur.global_position
	var avant := niveau
	niveau = clampi(maxi(gravite, niveau + (1 if niveau > 0 and _temps - _alerte_a > 6.0 else 0)), 1, 3)
	if avant > 0 and niveau == avant:
		_reste = OUBLI[niveau]
		return
	_alerte_a = _temps
	_reste = OUBLI[niveau]
	if avant == 0:
		_sur_place = false
		_renforts = 0
		_renfort_a = -1.0
		_depuis_vu = 99.0
		_prise = 0.0
	# Les agents déjà dehors accourent ; les autres arrivent un peu plus tard.
	for a in agents:
		if not a.part or avant == 0:
			a.part = false
			a.ronde = false
			a.fouille = false
	_a_venir = maxi(_effectif() - agents.size(), 0)
	_arrivee = _temps + (alea.randf_range(1.0, 2.5) if immediat or avant > 0 else alea.randf_range(5.0, 8.0))
	if temoin != null and temoin.get("modele") != null:
		temoin.pause = maxf(temoin.pause, 6.0)
		temoin.geste = "telephone"
		histoire.call("_tourner_vers", temoin.noeud, joueur.global_position)
	Sons.jouer("sifflet" if immediat else "guet", -4.0)
	if not histoire.drapeaux.has("guet_explique"):
		histoire.drapeaux["guet_explique"] = true
		_conseiller.call_deferred()


func _conseiller() -> void:
	await get_tree().create_timer(4.0).timeout
	if niveau > 0 and is_inside_tree() and not histoire.occupe():
		histoire.annoncer(String(_donnees().get("conseil_tactile" if survie.call("_tactile") else "conseil", "")), 8.0)


func _effectif() -> int:
	var maxi_ := 4 if int(histoire.principal.reglages.get("passants", 30)) >= 24 else 3
	return mini(NOMBRE[niveau], maxi_)


## La trace est perdue, ou l'affaire est réglée : chacun rentre.
func oublier(phrase := true) -> void:
	if niveau == 0:
		return
	niveau = 0
	vu = false
	_a_venir = 0
	_renfort_a = -1.0
	_prise = 0.0
	dernier = Vector3.INF
	_prochaine_ronde = _temps + 25.0
	for a in agents:
		a.part = true
		a.voit = false
		a.c.regarder(Vector3.INF)
		a.c.posture = ""
		survie.bagarre.lacher(a.c)
	if phrase:
		Rumeur.fait("evasion")
		histoire.annoncer(_phrase("oubli"), 5.0)
		Sons.jouer("jingle_bon", -8.0)


# --- Arrivée et départ des agents ----------------------------------------------------------

## Un point de la rue d'où l'on peut venir à pied, hors de l'image, ou null pour cet essai.
## `autour` : le roi, ou l'endroit où on l'a vu pour la dernière fois.
func point_d_apparition(pres: float, loin: float, essais := 3, autour := Vector3.INF) -> Variant:
	var ici := joueur.global_position if autour == Vector3.INF else autour
	for k in essais:
		var angle := alea.randf() * TAU
		var d := alea.randf_range(pres, loin)
		var c: Variant = Plan.libre_pres_de(Plan.case_de(ici + Vector3(cos(angle), 0, sin(angle)) * d), 4)
		if c == null:
			continue
		var p := Plan.centre(c)
		if a_l_image(p):
			continue
		var pris := false
		for n in troupe.get_children():
			if (n as Node3D).global_position.distance_to(p) < 1.4:
				pris = true
		if pris:
			continue
		var route := plan.chemin(p, ici)
		if not route.is_empty() and Plan.longueur(p, route) < loin * 2.2:
			return p
	return null


## Vrai si quelqu'un debout à cet endroit se verrait à l'écran.
func a_l_image(p: Vector3) -> bool:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return false
	var tete := p + Vector3(0, 1.3, 0)
	if not camera.is_position_in_frustum(tete):
		return false
	var rayon := PhysicsRayQueryParameters3D.create(camera.global_position, tete, 1)
	return joueur.get_world_3d().direct_space_state.intersect_ray(rayon).is_empty()


func _creer_agent(p: Vector3, chef := false) -> Agent:
	var a := Agent.new()
	a.c = Combattant.new()
	_suivant += 1
	var contour: bool = histoire.principal.reglages.get("contours_passants", true)
	a.c.preparer(plan, "brigadiere" if chef else ("guet_a" if _suivant % 2 == 0 else "guet_b"), "frite_chef" if chef else "frite", contour)
	a.c.camp = "guet"
	a.c.nom = "Brigadière Sifflet" if chef else ("Agent du guet" if _suivant % 2 == 0 else "Agente du guet")
	a.c.vie_max = 8.0 if chef else 4.0
	a.c.vie = a.c.vie_max
	a.c.force = 14.0 if chef else 10.0
	a.c.adresse = 0.45 if chef else 0.30
	troupe.add_child(a.c)
	a.c.global_position = p + Vector3(0, 0.1, 0)
	a.c.rotation.y = alea.randf() * TAU
	survie.bagarre.accueillir(a.c)
	agents.append(a)
	return a


func _retirer(a: Agent) -> void:
	survie.bagarre.lacher(a.c)
	a.c.queue_free()
	agents.erase(a)


## Plus personne dans la rue (arrestation, nouvelle partie).
func vider() -> void:
	for a in agents.duplicate():
		_retirer(a)
	_a_venir = 0
	_courrier = 0


func _faire_venir() -> void:
	if _a_venir <= 0 or _temps < _arrivee or _temps < _prochain_essai or _dedans() != "":
		return
	_prochain_essai = _temps + 0.12
	# Ils viennent là où on l'a vu, pas là où il est : semer le guet sert à quelque chose.
	var ou := dernier if dernier != Vector3.INF else joueur.global_position
	if ou.distance_to(joueur.global_position) > 60.0:
		_sur_place = true   # on fouille un quartier qu'il a quitté
		return
	var p: Variant = point_d_apparition(32.0, 70.0, 3, ou)
	if p == null:
		return
	var chef := niveau >= 3
	for a in agents:
		if a.c.nom == "Brigadière Sifflet":
			chef = false
	var a := _creer_agent(p, chef)
	a.ronde = false
	_a_venir -= 1


## Une ronde d'un ou deux agents, même quand tout va bien : on peut les saluer.
func _faire_les_rondes() -> void:
	if niveau > 0 or _temps < _prochaine_ronde or _dedans() != "" or histoire.a_bord != null or joueur.get("camera_libre"):
		return
	_prochaine_ronde = _temps + 0.5
	var en_ronde := agents.filter(func(a: Agent) -> bool: return not a.part).size()
	if en_ronde > 0:
		_prochaine_ronde = _temps + 20.0
		return
	var p: Variant = point_d_apparition(36.0, 72.0, 2)
	if p == null:
		return
	_creer_agent(p)
	_prochaine_ronde = _temps + 30.0
	if alea.randf() < 0.5 and int(histoire.principal.reglages.get("passants", 30)) >= 24:
		var c: Variant = Plan.libre_pres_de(Plan.case_de(p + Vector3(1.6, 0, 0.6)), 3)
		if c != null:
			_creer_agent(Plan.centre(c))


## Les agents en ronde que l'on peut saluer.
func en_patrouille() -> Array:
	return agents.filter(func(a: Agent) -> bool: return a.ronde and not a.part and a.c.debout()) if niveau == 0 else []


# --- Regard ------------------------------------------------------------------------------------

## `portee` : jusqu'où cet agent voit le roi, s'il est tourné vers lui et que rien ne le cache.
func _voit(a: Agent, portee: float) -> bool:
	if a.c.etat == Combattant.Etat.ASSOMME or a.c.etat == Combattant.Etat.ETOURDI:
		return false
	var yeux := a.c.global_position + Vector3(0, 1.6, 0)
	var haut := 0.8 if String(joueur.get("cachette")) == "massif" else 1.3
	var d := joueur.global_position + Vector3(0, haut, 0) - yeux
	var distance := d.length()
	if distance > portee * float(survie.effet_habits("guet")):   # une moustache brouille les pistes, une pancarte non
		return false
	if cache():
		return false
	if distance > 4.0 and (-a.c.global_basis.z).dot(d / distance) < 0.35:
		return false
	if String(joueur.get("cachette")) == "massif":
		return true   # le massif lui-même arrêterait le rayon
	var rayon := PhysicsRayQueryParameters3D.create(yeux, yeux + d, 1)
	return joueur.get_world_3d().direct_space_state.intersect_ray(rayon).is_empty()


## Vrai si un agent (en ronde ou en poursuite) regarde le roi à cet instant.
func temoin_du_guet(portee := VUE_PATROUILLE) -> bool:
	for a in agents:
		if _voit(a, portee):
			return true
	return false


func _regarder(delta: float) -> void:
	var portee := VUE_NUIT if _nuit() else VUE_JOUR
	var avant := vu
	vu = false
	if cache():
		_flairer(delta)
	for a in agents:
		if a.part:
			a.voit = false
			continue
		if _temps >= a.regard_a:
			a.regard_a = _temps + 0.15
			var voyait := a.voit
			a.voit = _dedans() == "" and histoire.a_bord == null and _voit(a, portee if niveau > 0 else VUE_PATROUILLE)
			if niveau > 0 and a.voit != voyait and a.c.modele and _temps > a.signe_a:
				a.signe_a = _temps + 4.0
				Effets.signe(a.c.modele, "exclamation" if a.voit else "question", 1.0)
		vu = vu or a.voit
	if niveau == 0:
		return
	if vu:
		if not avant and _depuis_vu > 3.0 and _temps > _prochaine_sommation:
			_prochaine_sommation = _temps + 14.0
			Sons.jouer("sifflet", -3.0)
			histoire.annoncer(_phrase("sommation"), 4.0)
		dernier = joueur.global_position + joueur.velocity * 0.7
		_depuis_vu = 0.0
		_sur_place = true
		if String(joueur.get("cachette")) == "":
			_reste = OUBLI[niveau]


## Le roi est bien caché, mais un képi stationne devant son buisson…
func _flairer(delta: float) -> void:
	for a in agents:
		var d := joueur.global_position - a.c.global_position
		var pres: bool = niveau > 0 and not a.part and a.c.debout() and Vector2(d.x, d.z).length() < FLAIR
		a.soupcon = a.soupcon + delta if pres else maxf(a.soupcon - delta, 0.0)
		if a.soupcon > DUREE_FLAIR:
			a.soupcon = 0.0
			_vu_se_cacher = true
			survie.equipement.exclamer(a.c, "Ah ah !", 2.2)
			Sons.jouer("sifflet", -3.0)
			histoire.annoncer(_phrase("cache_vu", a), 4.5)
			return


## Un endroit où chercher autour du dernier point connu. Les agents ne pensent pas à fouiller
## le buisson lui-même : ils tournent autour.
func _endroit(pres: float, loin: float) -> Vector3:
	for k in 6:
		var angle := alea.randf() * TAU
		var c: Variant = Plan.libre_pres_de(Plan.case_de(dernier + Vector3(cos(angle), 0, sin(angle)) * alea.randf_range(pres, loin)), 3)
		if c != null and not (cache() and Plan.centre(c).distance_to(joueur.global_position) < 2.4):
			return Plan.centre(c)
	return Vector3.INF


# --- Que fait chacun ? ----------------------------------------------------------------------------

func _mener(delta: float) -> void:
	# Perché sur un toit ou accroché à une façade.
	var hors_d_atteinte := joueur.global_position.y - Relief.hauteur(joueur.global_position.x, joueur.global_position.z) > 2.4
	for a in agents.duplicate():
		var d: float = a.c.global_position.distance_to(joueur.global_position)
		if a.c.global_position.y < Relief.hauteur(a.c.global_position.x, a.c.global_position.z) - 3.0 or d > 150.0 or (a.part and (d > 85.0 or (d > 40.0 and not a_l_image(a.c.global_position)))):
			_retirer(a)
			continue
		if a.c.perdu():
			# Pas de route pour venir (cour fermée, autre rive) : un collègue prendra le relais.
			if niveau > 0 and not a.part and not a_l_image(a.c.global_position):
				_retirer(a)
				_a_venir += 1
				continue
			a.attente = 0.0
			a.c.arreter()
		if survie.bagarre.engage(a.c):
			continue
		a.c.posture = ""
		if a.part or a.ronde:
			_flaner(a, delta)
		elif niveau > 0:
			_chercher(a, delta, hors_d_atteinte)


## En ronde, ou sur le chemin du retour : d'un bout de rue à l'autre, sans se presser.
func _flaner(a: Agent, delta: float) -> void:
	if a.c.but != Vector3.INF and not a.c.arrive(1.2):
		return
	a.attente -= delta
	if a.attente > 0.0:
		return
	a.attente = 0.4 if a.part else alea.randf_range(2.0, 6.0)
	a.c.regarder(Vector3.INF)
	var angle := alea.randf() * TAU
	var centre := a.c.global_position if a.part else joueur.global_position
	var c: Variant = Plan.libre_pres_de(Plan.case_de(centre + Vector3(cos(angle), 0, sin(angle)) * alea.randf_range(22.0, 50.0)), 4)
	if c != null:
		a.c.aller(Plan.centre(c), 2.4 if a.part else ALLURES[0])


func _chercher(a: Agent, delta: float, hors_d_atteinte: bool) -> void:
	var allure: float = ALLURES[niveau]
	if vu and _dedans() == "":
		a.fouille = false
		a.c.regarder(joueur.global_position)
		var d := a.c.global_position.distance_to(joueur.global_position)
		if hors_d_atteinte and d < 6.0:
			a.c.arreter()
			return
		# De loin on coupe la route ; de près on va droit sur lui.
		var devant := joueur.velocity * clampf(d / 14.0, 0.0, 1.1)
		if d < 1.3:
			a.c.arreter()
		else:
			a.c.aller(joueur.global_position + Vector3(devant.x, 0, devant.z), allure)
		return
	if dernier == Vector3.INF:
		return
	if a.c.but != Vector3.INF and not a.c.arrive(2.0) and (a.fouille or a.c.but.distance_to(dernier + a.ecart) < 1.0):
		if Vector2(a.c.global_position.x - dernier.x, a.c.global_position.z - dernier.z).length() < 12.0:
			_sur_place = true
		return
	if not a.fouille:
		var ici := Vector2(a.c.global_position.x - dernier.x, a.c.global_position.z - dernier.z).length()
		if ici > 4.0:
			# D'abord là où on l'a vu pour la dernière fois, chacun un peu à côté des autres.
			var ou := _endroit(2.4, 3.4) if cache() else Vector3.INF
			a.ecart = ou - dernier if ou != Vector3.INF else Vector3(alea.randf_range(-1.6, 1.6), 0, alea.randf_range(-1.6, 1.6))
			a.c.regarder(Vector3.INF)
			a.c.aller(dernier + a.ecart, allure)
			return
		_sur_place = true
		a.fouille = true
		a.attente = alea.randf_range(0.6, 1.6)
		a.c.arreter()
	a.attente -= delta
	if a.attente > 0.0:
		return
	# Puis au hasard autour : à la porte d'une boutique, ils ne s'éloignent pas.
	a.attente = alea.randf_range(1.0, 2.4)
	var porte := _dedans() != ""
	var ou := _endroit(2.0, 4.5) if porte else _endroit(8.0, 24.0)
	a.c.regarder(Vector3.INF)
	if ou != Vector3.INF:
		a.c.aller(ou, minf(allure * 0.6, 3.6))


# --- Arrestation ------------------------------------------------------------------------------------

## Une main sur l'épaule d'un roi qui ne se défend pas, et la barre rouge se remplit.
func _saisir(delta: float) -> void:
	var mains := 0
	if niveau > 0 and _dedans() == "" and histoire.a_bord == null and not survie.bagarre.se_defend():
		for a in agents:
			var d := joueur.global_position - a.c.global_position
			if not a.part and a.c.disponible() and absf(d.y) < 1.2 and Vector2(d.x, d.z).length() < PORTEE_MAIN and not cache():
				mains += 1
				a.c.posture = "tendre"
	if mains > 0:
		_prise += delta * (1.0 + 0.5 * (mains - 1)) / DUREE_PRISE
	else:
		_prise = maxf(_prise - delta * 0.8, 0.0)
	if _prise >= 1.0:
		arreter_le_roi()


## Le roi est pris : menottes, écran noir, et réveil au poste devant la Brigadière.
func arreter_le_roi() -> void:
	if arrestation:
		return
	arrestation = true
	Chronique.noter("arrestations")
	Rumeur.fait("prison")
	_prise = 0.0
	survie.malaise = true
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	if joueur.get("assis"):
		joueur.call("se_lever", false)
	histoire.ecurie.pied_a_terre()
	survie.equipement.call("_rengainer_vite")
	survie.larcin.arreter()
	survie.bagarre.disperser()
	joueur.call("tenir", "arrete")
	Sons.jouer("menottes", -2.0)
	histoire.annoncer(_phrase("arret"), 4.5)
	for a in agents:
		a.c.arreter()
		a.c.regarder(joueur.global_position)
	await get_tree().create_timer(2.6).timeout
	var inter: Node3D = histoire.interieurs
	inter.set("occupe", true)
	await inter.call("_fondu", 1.0, "Au poste…")
	niveau = 0
	vu = false
	vider()
	survie.trafic.confisquer()
	survie.larcin.confisquer()
	histoire.ecurie.saisir()
	survie.bagarre.dignite = maxf(survie.bagarre.dignite, 60.0)
	joueur.call("lacher")
	inter.call("entrer_direct", POSTE)
	var piece: Node3D = inter.get("pieces")[POSTE]
	joueur.global_position = piece.global_position + Vector3(4.6, 0.2, 2.6)
	joueur.velocity = Vector3.ZERO
	joueur.set("lacet", -PI / 2.0)
	(joueur.get("corps_visuel") as Node3D).rotation.y = -PI / 2.0
	histoire.drapeaux["arrete"] = true
	Sons.jouer("grille", -3.0)
	await get_tree().create_timer(0.7).timeout
	await inter.call("_fondu", 0.0, "")
	inter.set("occupe", false)
	joueur.set("bloque", false)
	survie.malaise = false
	arrestation = false
	_prochaine_ronde = _temps + 40.0
	histoire.sauvegarder()
	histoire.parler("sifflet")


## Poussé la porte du poste en pleine poursuite : autant s'épargner la course.
func _se_livrer() -> void:
	Rumeur.fait("prison")
	niveau = 0
	vu = false
	vider()
	survie.trafic.confisquer()
	survie.larcin.confisquer()
	histoire.drapeaux["arrete"] = true
	_prochaine_ronde = _temps + 40.0
	histoire.sauvegarder()
	histoire.parler("sifflet")


func amende() -> int:
	return int(_donnees().get("amende", 500)) * clampi(survie.larcin.delits, 1, 8)


## La fin de l'histoire au poste (effets « guet:amende » et « guet:corvee » des dialogues).
## Rend la phrase à afficher une fois le dialogue fini.
func solder(comment: String) -> String:
	var phrase := ""
	if comment == "amende":
		var somme := mini(amende(), int(survie.argent))
		survie.argent -= somme
		Sons.jouer("pieces", -4.0)
		phrase = "Amende payée : %s. Le casier est vide." % survie.call("euros", somme)
	else:
		survie.energie = maxf(survie.energie - 30.0, 12.0)
		survie.faim = maxf(survie.faim - 12.0, 5.0)
		phrase = _phrase("corvee")
	survie.larcin.delits = 0
	histoire.drapeaux.erase("arrete")
	return phrase


# --- Se cacher ----------------------------------------------------------------------------------------

## E près d'un massif ou d'un banc pendant qu'on est recherché.
func se_cacher(sorte: String, ou: Vector3, angle: float) -> bool:
	if joueur.get("assis") or arrestation:
		return false
	_vu_se_cacher = vu
	var sol := ou.y
	if sorte == "massif":
		var de := joueur.global_position - ou
		de.y = 0
		de = de.normalized() if de.length() > 0.1 else Vector3(0, 0, 1)
		# `angle` est ici la taille du massif : quelle qu'elle soit, seule la couronne dépasse.
		joueur.call("asseoir", Vector3(ou.x, sol, ou.z), atan2(-de.x, -de.z), joueur.global_position, "accroupi", COURONNE - angle - 0.20)
	else:
		var face := Basis(Vector3.UP, -angle) * Vector3(0, 0, 1)
		var siege := Vector3(ou.x, sol, ou.z) + face * 0.2
		var debout := siege + face * 0.75
		debout.y = maxf(debout.y, Relief.hauteur(debout.x, debout.z))
		if not joueur.call("_place_libre", debout):
			debout = joueur.global_position
		joueur.call("asseoir", siege, atan2(-face.x, -face.z), debout, "lire")
	if not joueur.get("assis"):
		return false
	joueur.set("cachette", sorte)
	Sons.jouer("feuillage" if sorte == "massif" else "papier", -4.0)
	histoire.annoncer(_phrase("cache_vu" if _vu_se_cacher else "cache_" + sorte), 5.0)
	return true


## Le journal à deux trous, tenu devant le visage sur un banc.
func _montrer_journal() -> void:
	var lit := String(joueur.get("cachette")) == "banc"
	if _journal_tenu == null:
		if not lit:
			return
		_journal_tenu = MeshInstance3D.new()
		_journal_tenu.mesh = Modeles.maillage("journal_troue")
		_journal_tenu.material_override = Equipement.matiere()
		_journal_tenu.position = Vector3(0, 1.43, -0.44)
		_journal_tenu.rotation.y = PI
		(joueur.get("corps_visuel") as Node3D).add_child(_journal_tenu)
	_journal_tenu.visible = lit


# --- Une lame sous le nez d'un agent ---------------------------------------------------------------

func _surveiller_les_lames(delta: float) -> void:
	if niveau > 0 or not survie.equipement.degainee or not survie.bagarre.adversaires.is_empty():
		_avertissement = 0.0
		return
	var qui: Agent = null
	for a in agents:
		if a.voit and not a.part and a.c.global_position.distance_to(joueur.global_position) < 16.0:
			qui = a
	if qui == null:
		_avertissement = maxf(_avertissement - delta * 0.5, 0.0)
		return
	if _avertissement == 0.0:
		Sons.jouer("sifflet", -6.0)
		survie.equipement.exclamer(qui.c, "!", 2.2)
		histoire.annoncer(_phrase("lame", qui), 4.5)
	qui.c.regarder(joueur.global_position)
	qui.c.pause = maxf(qui.c.pause, 0.4)
	_avertissement += delta
	if _avertissement > AVERTISSEMENT:
		_avertissement = 0.0
		survie.larcin.denoncer(1, null, true)


# --- Déroulement ------------------------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	if histoire == null or not histoire.get("pret"):
		return
	_montrer_journal()
	# Le livre du roi ou un dialogue ouvert arrêtent la poursuite.
	var fige: bool = histoire.occupe() or (histoire.interieurs.get("occupe") and not arrestation)
	troupe.process_mode = Node.PROCESS_MODE_DISABLED if fige else Node.PROCESS_MODE_INHERIT
	if fige or arrestation or survie.malaise:
		return
	_temps += delta
	if desactive:
		return
	if niveau > 0 and _dedans() == POSTE:
		_se_livrer()
		return
	var hors := hors_du_centre()
	if hors and niveau > 0:
		_a_la_limite()
	if String(joueur.get("cachette")) == "":
		_vu_se_cacher = false
	if not hors:
		if _dedans() == "" and histoire.a_bord == null:
			plan.suivre(joueur.global_position)
		_faire_venir()
		_faire_les_rondes()
		_lire_le_courrier(delta)
	_regarder(delta)
	_surveiller_les_lames(delta)
	_mener(delta)
	_saisir(delta)
	if niveau > 0:
		_perdre_la_trace(delta)


func _perdre_la_trace(delta: float) -> void:
	if vu:
		_renfort_a = -1.0
		return
	_depuis_vu += delta
	var debout := agents.filter(func(a: Agent) -> bool: return not a.part and a.c.debout()).size()
	if debout == 0 and _a_venir == 0 and not agents.is_empty():
		# Tous assommés : des renforts, deux fois au plus.
		if _renfort_a < 0.0:
			_renfort_a = _temps + 10.0
		elif _temps > _renfort_a and _renforts < VAGUES and _dedans() == "":
			_renforts += 1
			_renfort_a = -1.0
			_a_venir = 2
			_arrivee = _temps
			dernier = joueur.global_position
			histoire.annoncer(_phrase("renforts"), 4.0)
	# Tant que personne n'est arrivé sur place, on ne peut pas l'oublier.
	if not _sur_place and _temps - _alerte_a < 45.0:
		return
	var rythme := 1.0
	if histoire.a_bord != null:
		rythme = 4.0
	elif cache():
		rythme = 2.0
	elif _dedans().begins_with("squat_"):
		rythme = 3.0        # personne ne fouille une maison où il n'y a personne
	elif _dedans() == "dessous":
		rythme = 4.0        # et personne ne descend là-dedans en uniforme
	elif _dedans() != "":
		rythme = 1.2
	_reste -= delta * rythme
	if _reste <= 0.0:
		oublier()


func _process(delta: float) -> void:
	if histoire == null or not histoire.get("pret"):
		visible = false
		return
	visible = niveau > 0 and not histoire.occupe() and not arrestation
	if not visible:
		return
	_kepis.niveau = niveau
	_kepis.battement = move_toward(_kepis.battement, absf(sin(_temps * 5.0)) if vu else 0.0, delta * 5.0)
	_kepis.queue_redraw()
	var teinte := Color(1.0, 0.40, 0.34)
	if _prise > 0.02:
		_mot.text = "On vous attrape !"
		_barre.value = 100.0 * _prise
	elif vu:
		_mot.text = "On vous voit !"
		_barre.value = 100.0
	else:
		teinte = Color(0.55, 0.92, 0.60) if cache() else Color(1.0, 0.80, 0.36)
		_mot.text = "Caché : ne bougez plus" if cache() else ("Le guet arrive" if not _sur_place else "Ils vous cherchent")
		_barre.value = 100.0 * clampf(_reste / OUBLI[niveau], 0.0, 1.0)
	_mot.add_theme_color_override("font_color", teinte)
	Apparence.teindre(_barre, teinte)
	_pointer()


## Direction des agents qui courent, quand ils ne sont pas à l'image.
func _pointer() -> void:
	var angles := PackedFloat32Array()
	var camera := get_viewport().get_camera_3d()
	if camera and _dedans() == "" and histoire.a_bord == null:
		for a in agents:
			var d := a.c.global_position - joueur.global_position
			if a.part or not a.c.debout() or d.length() > 60.0 or camera.is_position_in_frustum(a.c.global_position + Vector3(0, 1.2, 0)):
				continue
			var local := camera.global_basis.inverse() * d
			angles.append(atan2(local.z, local.x))
	if not angles.is_empty() or not _fleches.angles.is_empty():
		_fleches.angles = angles
		_fleches.queue_redraw()


## Hauteur prise en haut de l'écran : l'œil des larcins se place dessous.
func hauteur() -> float:
	return 112.0 if visible else 0.0


func _interface() -> void:
	_fleches = Fleches.new()
	_fleches.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fleches.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_fleches)
	var panneau := Apparence.en_haut(4.0)
	add_child(panneau)
	var colonne := panneau.get_child(0) as VBoxContainer
	_kepis = Kepis.new()
	_kepis.custom_minimum_size = Vector2(190, 46)
	_kepis.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_kepis.mouse_filter = Control.MOUSE_FILTER_IGNORE
	colonne.add_child(_kepis)
	_mot = Label.new()
	_mot.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Apparence.sur_l_image(_mot, 23)
	colonne.add_child(_mot)
	_barre = Apparence.barre(Vector2(240, 18), Color.WHITE)
	_barre.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	colonne.add_child(_barre)
	visible = false
