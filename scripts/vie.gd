extends Node3D
## La vie dans la ville : trams et bus sur leurs vraies lignes, voitures qui suivent les rues
## (à droite, sens uniques compris) et tournent aux carrefours, passants sur les trottoirs et
## places, pigeons qui tournent au-dessus des lieux. Les véhicules et les passants sont solides,
## et les véhicules freinent quand le joueur est devant eux.
## Le nombre de chacun dépend du niveau de qualité.

const Tas := preload("res://scripts/maillage.gd")
const Perso := preload("res://scripts/personnage.gd")
const Modeles := preload("res://scripts/modeles.gd")
const Reseau := preload("res://scripts/reseau.gd")
const Sons := preload("res://scripts/sons.gd")
const Phares := preload("res://scripts/phares.gd")
const Ombres := preload("res://scripts/ombres.gd")
const Parapluie := preload("res://scripts/parapluie.gd")
const Relief := preload("res://scripts/relief.gd")
const SHADER_TOON := preload("res://shaders/toon_objet.gdshader")
const SHADER_CONTOUR := preload("res://shaders/contour.gdshader")

## Temps passé par le tram et le bus à chaque arrêt, portes ouvertes (secondes).
const DUREE_ARRET := 9.0
## Démarrage et freinage du tram et du bus (m/s²).
const ELAN := 1.1
const FREIN := 1.5
const COULEUR_BUS := 0x2F6F8F
## La girouette du tram : sa place en haut du pare-brise, et la pente de celui-ci.
const GIROUETTE_TRAM := Vector3(0, 2.53, -4.04)
const PENTE_TRAM := 0.71
## Secondes d'attente derrière un véhicule arrêté avant de forcer le passage (un bus s'arrête 9 s).
const PATIENCE := 14.0
## Un trottoir dessiné dépasse un peu du sol solide (outils/relief/poser_ville.py).
const PIED := 0.02
## Les chemins des passants sont rangés par cases de cette taille (mètres).
const CASE := 80.0
## Le modèle de l'enfant, et ceux qui ne marchent pas au pas des autres : la mamie, l'enfant.
const ENFANT := "passant_10"
const PAS := {"passant_9": 0.60, "passant_10": 0.78}
## Moins de rues que cela autour du roi : c'est la campagne, et les voitures y partent de n'importe où.
const PEU_DE_RUES := 8
## Ce que fait un passant arrêté au bout de son chemin, une fois sur deux.
const FLANERIES := ["regarder_autour", "telephone", "bras_croises", "mains_hanches", "regarder_autour"]

var reglages: Dictionary
var mat: ShaderMaterial
var mat_vehicule: ShaderMaterial
var _noir: StandardMaterial3D
var alea := RandomNumberGenerator.new()
var mobiles: Array = []
var oiseaux: Array = []
## Le joueur, pour que les véhicules freinent devant lui (donné par principal.gd).
var joueur: Node3D = null
## Le véhicule où il voyage : celui-là ne freine pas pour son passager.
var a_bord: Object = null
## Vrai pendant avancer_le_temps() : on ne regarde plus ce qui gêne devant.
var _presse := false
## Voitures et passants sont répartis autour de ce point, puis autour du joueur.
var centre_vie := Vector3.ZERO
var _tour_recyclage := 1.0
var _rang_recyclage := 0
var _route: Route = null     # celle que calcule le fil
var _tache := -1
## Case -> [[Chemin, distance]] : où peut apparaître un passant, dans le centre et les quartiers en place.
var _sentiers := {}
var _des_quartiers := {}     # carré du sud -> cases où il a ajouté des chemins
var _pleut := false
var _barre := []             # le pont barré : [centre, rayon] (piquet.gd)
var _mat_parapluie: ShaderMaterial
var _trait_parapluie: ShaderMaterial


class Chemin:
	var points: PackedVector3Array
	var cumul: PackedFloat32Array
	var longueur := 0.0
	## Vrai : le chemin suit le relief. Faux : il a son altitude à lui (un quai, une voie ferrée).
	var suit := true

	func _init(plat: Array, altitude := NAN) -> void:
		suit = is_nan(altitude)
		for i in range(0, plat.size(), 2):
			points.append(Vector3(plat[i], 0.0 if suit else altitude, plat[i + 1]))
		cumul.append(0.0)
		for i in range(1, points.size()):
			longueur += points[i].distance_to(points[i - 1])
			cumul.append(longueur)

	## Position (au sol) et direction (à plat) à la distance d (0..longueur).
	func a(d: float) -> Array:
		d = clampf(d, 0.0, longueur)
		var i := cumul.bsearch(d)
		i = clampi(i, 1, points.size() - 1)
		var seg := cumul[i] - cumul[i - 1]
		var t := (d - cumul[i - 1]) / seg if seg > 0.0 else 0.0
		var p := points[i - 1].lerp(points[i], t)
		var dir := (points[i] - points[i - 1]).normalized()
		if suit:
			p.y = Relief.hauteur(p.x, p.z)
		return [p, dir]


class Mobile:
	## "tram", "bus", "taxi", "voiture" ou "passant" : la sorte décide du mouvement, pas les pièces du modèle.
	var sorte := ""
	var noeud: Node3D
	var corps: AnimatableBody3D
	var chemin: RefCounted      # Chemin, ou Reseau.Trajet pour ce qui roule dans les rues
	var d := 0.0
	var sens := 1.0
	var vitesse := 1.0
	var decalage := 0.0
	var pause := 0.0
	var wagons: Array = []      # tram et bus : [modèle, corps, retourné]
	var jambes: Array = []
	var modele: Node3D = null
	var fiche := ""      # nom du modèle d'un passant
	var geste := ""      # geste tenu par un passant tant que dure sa pause (« assomme », « telephone »…)
	var rame_blender := false
	var phase := 0.0
	## Tram et bus : la ligne, la place de chaque arrêt le long du trajet, et son nom.
	var ligne := ""
	var arrets: PackedFloat32Array = []
	var noms: PackedStringArray = []
	var arret := -1              # l'arrêt où se trouve le véhicule, ou le dernier desservi
	var allure := 0.0            # vitesse du moment
	var demi := 2.2              # demi-longueur
	var libre := 100.0           # mètres libres devant, revus plusieurs fois par seconde
	var regard := 0.0
	var gene := 0.0              # temps passé bloqué derrière un autre véhicule
	var humeur := 0.0            # temps passé devant le roi, avant de klaxonner
	var terminus := -1           # bus qui va et vient : rang de l'arrêt où il fait demi-tour
	var bouts: PackedStringArray = []     # ce qu'annonce sa girouette à l'aller et au retour
	var girouettes: Array[Label3D] = []
	var voie_unique := Vector2.ZERO
	var tient_voie := false
	var arrive := false          # taxi : course terminée
	var avance := 0.0            # voiture : de combien elle part après le milieu de sa rue
	var halte := INF             # taxi : là où le passager demande à descendre ; voiture : là où elle prend le trajet suivant
	var repos := Vector2(1.0, 5.0)     # passant : durée de ses pauses au bout de son chemin
	var tics: PackedStringArray = []   # passant : gestes qu'il fait en attendant
	var enfant := false          # passant : un enfant, à qui l'on ne vend, ne vole et ne fait rien
	var habitant := ""           # passant : qui il est dans donnees/gens.json, s'il est quelqu'un (habitants.gd)
	var parle_au_roi := false    # en pleine conversation : il lui fait face, et ses gestes sont à lui (acteurs.gd)
	var immobile := false        # une statue, quelqu'un sur un banc : celui-là ne marche jamais
	var ordinaire: Array = []    # ce qu'était ce passant avant de devenir un habitant : [modèle, fiche, vitesse, enfant]
	var vers := Vector3.INF      # passant arrêté : ce qu'il regarde, INF pour rester comme il est
	var ecart := 0.0             # passant : son pas de côté du moment
	## Ce que vehicule.gdshader doit savoir : les morceaux du véhicule, les mètres parcourus, le clignotant, le frein.
	var vues: Array[MeshInstance3D] = []
	var graines: PackedFloat32Array = []
	var route := 0.0
	var tourne := 0.0
	var freinage := false
	var freine := 0.0
	var coup_d_oeil := 0.0
	var rue := 0                 # voiture : la rue où finit son trajet
	var patience := 0.0          # bus : depuis combien de temps il attend devant un pont barré
	var suite: Route = null      # voiture : le trajet d'après, préparé d'avance


## Un trajet de voiture au hasard des carrefours. Il se calcule dans un fil à part, un à la fois : ces
## cinq à dix millisecondes (bien plus sur un téléphone) feraient sauter une image.
class Route:
	var voiture: Mobile
	var depart := 0              # la rue d'où elle part, et celle où elle arrive
	var arrivee := 0
	var graine := 0
	var enchaine := false        # elle s'y engagera au bout de son trajet ; sinon elle y est posée aussitôt
	var avance := 0.0            # et plus loin que le milieu de la rue, d'autant de mètres
	var chemin: Reseau.Trajet

	func calculer() -> void:
		var hasard := RandomNumberGenerator.new()
		hasard.seed = graine
		var liste := Reseau.promenade(depart, 700.0, hasard)
		arrivee = liste[-1]
		chemin = Reseau.tracer(liste, Reseau.longueur_de(depart) * 0.5 - raccord(depart), Reseau.longueur_de(arrivee) * 0.5 + raccord(arrivee), false, 0.95, false)

	## Deux trajets qui se suivent ont ces quelques mètres en commun, de part et d'autre du milieu de
	## leur rue : la voiture passe de l'un à l'autre sans saut.
	static func raccord(rue: int) -> float:
		return minf(3.0, Reseau.longueur_de(rue) * 0.5)


func _init(p_reglages: Dictionary) -> void:
	reglages = p_reglages
	name = "Vie"
	alea.seed = 49000
	var contour := ShaderMaterial.new()
	contour.shader = SHADER_CONTOUR
	contour.set_shader_parameter("epaisseur_min", 0.012)
	mat = ShaderMaterial.new()
	mat.shader = SHADER_TOON
	mat.next_pass = contour
	mat_vehicule = matiere_des_vehicules(contour)


static func matiere_des_vehicules(contour: Material) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/vehicule.gdshader")
	m.next_pass = contour
	return m


static func c(hex: int) -> Color:
	return Tas.couleur(hex)


func peupler(lignes: Dictionary, reperes: Array) -> void:
	var trams := _chemins(lignes.get("tram", []), 80.0)
	var routes := _chemins(lignes.get("route", []), 80.0)
	var pietons := _chemins(lignes.get("pieton", []), 40.0)
	var services: Array = Reseau.donnees().get("tram", [])
	if services.is_empty():
		trams.sort_custom(func(x, y): return x.longueur > y.longueur)
		for i in mini(int(reglages.get("trams", 2)), trams.size()):
			_tram(trams[i], i, {})
	# Toutes les lignes roulent, même sur un petit téléphone : sinon trois arrêts n'auraient aucun passage.
	for i in services.size():
		_tram(Chemin.new(services[i]["points"]), i, services[i])
	for cle in Reseau.lignes_de_bus():
		# Sur la longue ligne du sud, un bus de plus : il y en a un dans chaque sens.
		var nombre := int(reglages.get("bus", 1)) + (1 if cle == "bus_sud" else 0)
		for i in nombre:
			_bus(cle, i, nombre)
	if not routes.is_empty():
		for i in int(reglages.get("voitures", 10)):
			_voiture(routes[alea.randi() % routes.size()])
	for ch in pietons:
		_ranger_un_sentier(ch)
	if not pietons.is_empty():
		for i in int(reglages.get("passants", 30)):
			_passant(pietons[alea.randi() % pietons.size()])
	var lieux := []
	for r in reperes:
		if String(r[0]).begins_with("Château") or String(r[0]).begins_with("Cathédrale") or String(r[0]).begins_with("Place") or String(r[0]).begins_with("Grand"):
			lieux.append(Relief.au_sol(Vector3(r[1], 0, r[2])))
	if lieux.is_empty():
		lieux.append(Vector3.ZERO)
	for i in int(reglages.get("oiseaux", 2)):
		_volee(lieux[i % lieux.size()], 8)


func _chemins(liste: Array, minimum: float) -> Array:
	var res := []
	for plat in liste:
		var ch := Chemin.new(plat)
		if ch.longueur >= minimum:
			res.append(ch)
	return res


func _instance(mesh: Mesh, parent: Node3D) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.visibility_range_end = reglages.get("distance_vie", 300.0)
	parent.add_child(mi)
	return mi


## Un morceau de véhicule : ses vitres, ses roues et ses feux vivent (shaders/vehicule.gdshader).
func _carrosserie(m: Mobile, mesh: Mesh, parent: Node3D, avec_du_monde := true) -> MeshInstance3D:
	var mi := _instance(mesh, parent)
	mi.material_override = mat_vehicule
	m.vues.append(mi)
	m.graines.append(alea.randf_range(0.05, 1.0) if avec_du_monde else 0.0)
	return mi


## Dit au shader où en est le véhicule : roues, clignotant, feux stop. Loin du joueur, rien ne se verrait.
func _animer_vehicule(m: Mobile, delta: float) -> void:
	if m.vues.is_empty():
		return
	m.route = fposmod(m.route + m.allure * delta, 1000.0)
	m.freine = move_toward(m.freine, 1.0 if m.allure < 0.3 or m.freinage else 0.0, delta * 6.0)
	if joueur and m.vues[0].global_position.distance_squared_to(joueur.global_position) > 6400.0:
		return
	m.coup_d_oeil -= delta
	if m.coup_d_oeil <= 0.0 and m.sorte != "tram":
		m.coup_d_oeil = 0.3
		m.tourne = _va_tourner(m)
	for i in m.vues.size():
		var signe := m.tourne if m.sorte != "tram" else (-2.0 if i == 0 else (2.0 if i == m.vues.size() - 1 else 0.0))
		m.vues[i].set_instance_shader_parameter(&"conduite", Vector4(m.route, signe, m.freine, m.graines[i]))


## Le prochain virage serré : -1 à gauche, 1 à droite, 0 s'il va tout droit.
func _va_tourner(m: Mobile) -> float:
	var ici: Vector3 = m.chemin.a(m.d)[1]
	var plus_loin := m.d + m.sens * 16.0
	if m.chemin is Reseau.Trajet and m.chemin.ferme:
		plus_loin = fposmod(plus_loin, m.chemin.longueur)
	var virage := (ici * m.sens).signed_angle_to((m.chemin.a(plus_loin)[1] as Vector3) * m.sens, Vector3.UP)
	return 0.0 if absf(virage) < 0.6 else -signf(virage)


func _corps(forme: Shape3D, hauteur: float) -> AnimatableBody3D:
	var b := AnimatableBody3D.new()
	b.collision_layer = 1
	b.collision_mask = 0
	b.sync_to_physics = false
	var cs := CollisionShape3D.new()
	cs.shape = forme
	cs.position.y = hauteur
	b.add_child(cs)
	add_child(b)
	return b


# --- Tram ------------------------------------------------------------------

## `service` : la fiche de la ligne dans donnees/reseau.json (arrêts nommés, voie unique).
func _tram(chemin: Chemin, i: int, service: Dictionary) -> void:
	var m := Mobile.new()
	m.sorte = "tram"
	m.chemin = chemin
	m.vitesse = 11.0
	m.demi = 15.6
	m.ligne = String(service.get("nom", ""))
	m.sens = 1.0 if i % 2 == 0 else -1.0
	for a in service.get("arrets", []):
		m.noms.append(String(a[0]))
		m.arrets.append(float(a[1]))
	var voie: Array = service.get("voie_unique", [])
	if voie.size() == 2:
		m.voie_unique = Vector2(voie[0], voie[1])
	if m.arrets.is_empty():
		# Un arrêt tous les 300 m environ, et les deux terminus.
		var nb := maxi(1, roundi(chemin.longueur / 300.0))
		for k in nb + 1:
			m.arrets.append(clampf(chemin.longueur * k / nb, 18.0, chemin.longueur - 18.0))
			m.noms.append("")
	# La première rame attend au terminus du Quai, la deuxième à la gare : elles se croisent en ville.
	m.arret = 0 if m.sens > 0.0 else m.arrets.size() - 1
	m.d = m.arrets[m.arret]
	m.pause = 2.0 + 3.0 * i
	var t := Tas.new()
	var blanc := c(0xF4F4F2)
	var couleur_ligne := c(0xE0567A) if m.ligne == "E" or (m.ligne == "" and i % 2 == 1) else c(0x3FA7A0)
	t.boite(Vector3(0, 1.75, 0), Vector3(2.4, 2.9, 10.0), blanc)
	t.boite(Vector3(0, 2.15, 0), Vector3(2.44, 1.0, 9.4), c(0x2C3E58))
	t.boite(Vector3(0, 0.75, 0), Vector3(2.44, 0.35, 10.04), couleur_ligne)
	t.boite(Vector3(0, 3.3, 0), Vector3(1.6, 0.25, 6.0), c(0xB9BEC8))
	t.boite(Vector3(0, 3.65, 0), Vector3(0.1, 0.5, 1.4), c(0x50545C))
	var mesh := t.maillage(true)
	var teinte_ligne := {Modeles.MAGENTA: couleur_ligne}
	var allume := Modeles.lumieres([Modeles.PHARE, Modeles.FEU], true)
	var mesh_tete: ArrayMesh = Modeles.vehicule("tram_tete", teinte_ligne, allume)
	var mesh_milieu: ArrayMesh = Modeles.vehicule("tram_milieu", teinte_ligne, allume)
	var forme := BoxShape3D.new()
	forme.size = Vector3(2.4, 3.2, 10.0)
	for k in 3:
		var w := Node3D.new()
		add_child(w)
		var retourne := false
		if mesh_tete and mesh_milieu:
			# Deux motrices à nez arrondi encadrent la rame du milieu ; la seconde est retournée.
			var mi_w := _carrosserie(m, mesh_milieu if k == 1 else mesh_tete, w)
			mi_w.position.y = -0.15
			retourne = k == 2
			m.rame_blender = true
			if k != 1:
				m.girouettes.append(_girouette(w, GIROUETTE_TRAM, PENTE_TRAM))
				Phares.poser(w, Phares.d_une_rame("tram_tete", 1.3, k == 0), 5.0 if k == 0 else 0.0, reglages.get("distance_vie", 300.0))
		else:
			_instance(mesh, w)
		var corps := _corps(forme, 1.7)
		m.wagons.append([w, corps, retourne])
		Ombres.sous(w, Vector2(3.4, 11.4))
	_annoncer(m)
	mobiles.append(m)


func _bouger_tram(m: Mobile, delta: float) -> void:
	_mener_tram(m, delta)
	_poser_tram(m)
	_animer_vehicule(m, delta)


## `m.d` est la place du wagon du milieu : au terminus, la rame repart dans l'autre sens sans bouger.
func _mener_tram(m: Mobile, delta: float) -> void:
	if m.pause > 0.0:
		m.allure = 0.0
		m.pause -= delta
		if m.pause <= 0.0:
			m.tient_voie = false
			if _prochain_arret(m) < 0:
				m.sens = -m.sens
				_annoncer(m)
			if _voie_unique_devant(m):
				if mobiles.any(func(x): return x != m and x.sorte == "tram" and x.tient_voie):
					m.pause = 0.9        # portes ouvertes, elle laisse passer l'autre rame
				else:
					m.tient_voie = true
	else:
		_avancer(m, delta)


func _poser_tram(m: Mobile) -> void:
	for k in m.wagons.size():
		var dk := m.d + m.sens * (1 - k) * 10.4
		# Chaque voiture repose sur deux bogies : elle s'inscrit doucement dans les courbes.
		var av: Vector3 = m.chemin.a(dk + m.sens * 3.4)[0]
		var ar: Vector3 = m.chemin.a(dk - m.sens * 3.4)[0]
		var dir := (av - ar).normalized() if av.distance_squared_to(ar) > 0.01 else (m.chemin.a(dk)[1] as Vector3) * m.sens
		var p := (av + ar) * 0.5 + Vector3(0, 0.03, 0)
		var t := Transform3D(Basis.looking_at(dir, Vector3.UP), p)
		(m.wagons[k][1] as AnimatableBody3D).global_transform = t
		if m.rame_blender and m.wagons[k][2]:
			t = Transform3D(Basis.looking_at(-dir, Vector3.UP), p)
		(m.wagons[k][0] as Node3D).global_transform = t


# --- Rouler : arrêts, élan, freinage -----------------------------------------

## Le prochain arrêt dans le sens de la marche, ou -1 au terminus.
func _prochain_arret(m: Mobile) -> int:
	if m.arrets.is_empty():
		return -1
	if m.chemin is Reseau.Trajet:
		if not m.chemin.ferme:
			return -1
		for i in m.arrets.size():
			if m.arrets[i] > m.d + 0.01:
				return i
		return 0
	if m.sens > 0.0:
		for i in m.arrets.size():
			if m.arrets[i] > m.d + 0.01:
				return i
	else:
		for i in range(m.arrets.size() - 1, -1, -1):
			if m.arrets[i] < m.d - 0.01:
				return i
	return -1


## Mètres à parcourir jusqu'à l'arrêt n.
func distance_arret(m: Mobile, n: int) -> float:
	if m.chemin is Reseau.Trajet and m.chemin.ferme:
		return fposmod(m.arrets[n] - m.d, m.chemin.longueur)
	return absf(m.arrets[n] - m.d)


## Nom du prochain arrêt, pour l'affichage à bord.
func prochain_nom(m: Mobile) -> String:
	var n := _prochain_arret(m)
	return m.noms[n] if n >= 0 and n < m.noms.size() else ""


## Le tronçon de voie unique commence-t-il avant le prochain arrêt ?
func _voie_unique_devant(m: Mobile) -> bool:
	if m.voie_unique == Vector2.ZERO:
		return false
	var n := _prochain_arret(m)
	if n < 0:
		return false
	var a := minf(m.d, m.arrets[n])
	var b := maxf(m.d, m.arrets[n])
	return a < m.voie_unique.y and b > m.voie_unique.x


## Avance vers le prochain arrêt : élan, allure permise, freinage, et personne sous les roues.
func _avancer(m: Mobile, delta: float) -> void:
	var n := _prochain_arret(m)
	var reste := distance_arret(m, n) if n >= 0 else INF
	var bout := minf(m.chemin.longueur, m.halte)
	var vmax := m.vitesse
	if m.chemin is Reseau.Trajet:
		vmax = minf(vmax, m.chemin.allure_a(m.d) * (1.25 if m.sorte == "taxi" else 1.0))
		if not m.chemin.ferme:
			reste = minf(reste, bout - m.d)
	var libre := _libre_devant(m, delta)
	var cible := minf(vmax, sqrt(2.0 * FREIN * maxf(minf(reste, libre), 0.0)))
	if libre > 1.0:
		cible = maxf(cible, 0.35)
	m.freinage = cible < m.allure - 0.05
	m.allure = move_toward(m.allure, cible, delta * (ELAN * (1.6 if m.sorte == "taxi" else 1.0) if cible > m.allure else FREIN * 3.0))
	var pas := m.allure * delta
	if pas >= reste - 0.02:
		m.allure = 0.0
		if n >= 0:
			m.d = m.arrets[n]
			m.arret = n
			m.pause = DUREE_ARRET
		else:
			m.d = maxf(bout, m.d)
			m.arrive = true
		return
	m.d += m.sens * pas
	if m.chemin is Reseau.Trajet and m.chemin.ferme:
		m.d = fposmod(m.d, m.chemin.longueur)


## Mètres libres devant un véhicule. Le joueur arrête tout le monde ; derrière un autre véhicule,
## on patiente, puis on finit par passer : deux voitures nez à nez ne bloquent pas la rue.
func _libre_devant(m: Mobile, delta: float) -> float:
	if _presse:
		m.gene = 0.0
		return 100.0
	m.libre -= m.allure * delta
	m.regard -= delta
	if m.regard > 0.0:
		return m.libre
	m.regard = 0.12
	var jusque := m.allure * m.allure / (2.0 * FREIN) + 7.0
	var r: Array = m.chemin.a(m.d + m.sens * m.demi)
	var nez: Vector3 = r[0]
	var dir: Vector3 = (r[1] as Vector3) * m.sens
	var droite := dir.cross(Vector3.UP)
	if m.decalage != 0.0:
		nez += droite * m.decalage
	var large := 1.35 if m.sorte in ["tram", "bus"] else 1.0
	m.libre = 100.0
	if joueur and m != a_bord and a_bord == null and joueur.visible:
		var v := joueur.global_position - nez
		var long := v.dot(dir)
		if long > -1.5 and long < jusque and absf(v.dot(droite)) < large + 0.45 and absf(v.y) < 2.4:
			m.libre = maxf(long - 1.6, 0.0)
			m.gene = 0.0
			_s_impatienter(m, nez)
			return m.libre
	m.humeur = 0.0
	if m.sorte == "tram":
		return m.libre       # sur ses rails, il a la priorité
	var bouche := false
	var avant_moi := true
	if m.gene < PATIENCE:
		for x in mobiles:
			if x == m:
				avant_moi = false
				continue
			if x.sorte == "passant" or x.noeud == null and x.wagons.is_empty():
				continue
			# Aux carrefours, un ordre fixe décide qui passe : personne ne s'attend l'un l'autre.
			if x.sorte == "voiture" and not avant_moi and (-x.noeud.global_basis.z).dot(dir) < 0.5:
				continue
			for p in _places(x):
				var v: Vector3 = p - nez
				var long := v.dot(dir)
				var rayon := 4.6 if x.sorte == "tram" else (2.8 if x.sorte == "bus" else 2.1)
				if long > 0.0 and long < jusque + rayon and absf(v.dot(droite)) < large + 1.15:
					var l := maxf(long - rayon - 1.8, 0.0)
					if l < m.libre:
						m.libre = l
						bouche = l < 0.5
	m.gene = m.gene + 0.12 if bouche or m.gene >= PATIENCE else 0.0
	if m.gene > PATIENCE + 3.0:
		m.gene = 0.0
	return m.libre


## Le roi reste planté devant : au bout de deux secondes, on klaxonne ; puis on s'énerve de temps en temps.
func _s_impatienter(m: Mobile, nez: Vector3) -> void:
	if m.allure > 0.6 or m.libre > 6.0:
		return
	m.humeur += 0.12
	if m.humeur < 2.0:
		return
	m.humeur = -randf_range(2.0, 6.0)
	if m.sorte == "tram":
		Sons.jouer_ici("tram_cloche", nez + Vector3(0, 1.5, 0), 0.0, 10.0)
	else:
		Sons.jouer_ici("klaxon", nez + Vector3(0, 0.8, 0), -4.0 if m.sorte == "voiture" else -1.0, 9.0)


## Les points qui représentent un véhicule long : ses trois voitures pour un tram, ses deux bouts pour un bus.
func _places(x: Mobile) -> Array:
	match x.sorte:
		"tram":
			return [(x.wagons[0][0] as Node3D).global_position, (x.wagons[1][0] as Node3D).global_position, (x.wagons[2][0] as Node3D).global_position]
		"bus":
			var n: Node3D = x.wagons[0][0]
			return [n.global_position + n.global_basis.z * 2.7, n.global_position - n.global_basis.z * 2.7]
	return [x.noeud.global_position] if x.noeud and x.noeud.visible else []


## Place un véhicule sur ses deux essieux, distants de `empattement`.
func _sur_essieux(m: Mobile, empattement: float) -> Transform3D:
	var av: Vector3 = m.chemin.a(m.d + m.sens * empattement * 0.5)[0]
	var ar: Vector3 = m.chemin.a(m.d - m.sens * empattement * 0.5)[0]
	var dir := av - ar
	if dir.length_squared() < 0.04:
		dir = (m.chemin.a(m.d)[1] as Vector3) * m.sens
	return Transform3D(Basis.looking_at(dir.normalized(), Vector3.UP), (av + ar) * 0.5)


# --- Attendre ----------------------------------------------------------------

## Le véhicule est-il à l'arrêt n, portes ouvertes ? `sens` : la direction voulue d'un tram, ou 0.
func dessert(m: Mobile, n: int, sens := 0.0) -> bool:
	if m.arret != n or m.pause <= 0.0 or distance_arret(m, n) > 0.5:
		return false
	return sens == 0.0 or m.sens == sens or n == (m.arrets.size() - 1 if m.sens > 0.0 else 0)


## Secondes d'attente, à peu près, avant que le véhicule ne serve l'arrêt n dans la direction voulue.
func attente(m: Mobile, n: int, sens := 0.0) -> float:
	if dessert(m, n, sens):
		return 0.0
	var reste := distance_arret(m, n)
	if m.sorte == "tram" and sens != 0.0:
		var bout: float = m.arrets[-1] if m.sens > 0.0 else m.arrets[0]
		var debut: float = m.arrets[0] if m.sens > 0.0 else m.arrets[-1]
		if sens != m.sens:
			reste = absf(bout - m.d) + absf(bout - m.arrets[n])
		elif (m.arrets[n] - m.d) * m.sens < 0.0:
			reste = absf(bout - m.d) + absf(bout - debut) + absf(debut - m.arrets[n])
	elif reste < 0.5:
		reste = m.chemin.longueur        # le bus vient de partir : un tour complet
	return maxf(m.pause, 0.0) + reste / (9.0 if m.sorte == "tram" else 8.8) + DUREE_ARRET * floorf(reste / 330.0)


## Où va ce bus quand il quitte l'arrêt n (par défaut, l'endroit où il se trouve) ; vide s'il tourne en rond.
## Un tram va toujours au bout de sa ligne.
func destination(m: Mobile, n := -1) -> String:
	if m.sorte == "tram":
		return "" if m.noms.is_empty() else m.noms[-1 if m.sens > 0.0 else 0]
	if m.terminus < 0:
		return ""
	if n < 0:
		n = posmod(_prochain_arret(m) - 1, m.arrets.size())
	return m.bouts[0] if n < m.terminus else m.bouts[1]


## Un bus ou un tram d'une longue ligne est à l'autre bout de la carte : on l'avance, hors de vue, à un
## arrêt ou deux d'ici. Rend faux si ce n'est pas possible sans que cela se voie. `ecran_noir` : personne
## ne regarde.
func rapprocher(m: Mobile, n: int, sens := 0.0, ecran_noir := false) -> bool:
	if m == a_bord or joueur == null or not ecran_noir and _visible(_places(m)[0]):
		return false
	var i := n
	var s := -1.0 if sens < 0.0 else 1.0
	for k in 4:
		var avant := i - int(s)
		if sens == 0.0:
			avant = posmod(avant, m.arrets.size())
		elif avant < 0 or avant >= m.arrets.size():
			s = -s                       # elle vient de l'autre côté et fera demi-tour au terminus
			avant = i - int(s)
		i = avant
		var ou: Vector3 = m.chemin.a(m.arrets[i])[0]
		if not ecran_noir and (ou.distance_to(joueur.global_position) < 240.0 or _visible(ou)):
			continue
		if m.sorte == "bus" and mobiles.any(func(x): return x != m and x.sorte in ["bus", "tram"] and (_places(x)[0] as Vector3).distance_to(ou) < 30.0):
			continue
		m.sens = s
		m.d = m.arrets[i]
		m.arret = i
		m.allure = 0.0
		m.pause = 3.0
		m.tient_voie = false
		_annoncer(m)
		if m.sorte == "tram":
			_poser_tram(m)
		else:
			_poser_bus(m)
		return true
	return false


## Ce point est-il à l'image, et assez près pour qu'on remarque ce qui y apparaît ?
func _visible(p: Vector3) -> bool:
	var camera := get_viewport().get_camera_3d()
	return camera != null and camera.global_position.distance_to(p) < float(reglages.get("distance_vie", 300.0)) * 1.1 and camera.is_position_in_frustum(p + Vector3(0, 1.5, 0))


## Fait rouler trams et bus sans attendre et sans rien devant eux, jusqu'à ce que `fini` soit vrai
## ou que `secondes` soient passées : le roi patiente à l'arrêt, ou somnole à bord. Rend le temps passé.
func avancer_le_temps(secondes: float, fini: Callable) -> float:
	const PAS := 0.1
	var t := 0.0
	_presse = true
	while t < secondes and not fini.call():
		for m in mobiles:
			if m.sorte == "tram":
				_mener_tram(m, PAS)
			elif m.sorte == "bus":
				_mener_bus(m, PAS)
		t += PAS
	_presse = false
	for m in mobiles:
		if m.sorte == "tram":
			_poser_tram(m)
		elif m.sorte == "bus":
			_poser_bus(m)
	return t


# --- Bus -------------------------------------------------------------------

## `cle` : la ligne, dans donnees/reseau.json.
func _bus(cle: String, i: int, nombre: int) -> void:
	var fiche: Dictionary = Reseau.donnees()[cle]
	var m := Mobile.new()
	m.sorte = "bus"
	m.chemin = Reseau.boucle_du_bus(cle)
	m.vitesse = 12.0 if cle == "bus" else 14.0
	m.demi = 5.5
	m.ligne = String(fiche.get("ligne", "1409"))
	m.terminus = int(fiche.get("terminus", -1))
	m.bouts = PackedStringArray(fiche.get("bouts", []))
	for a in Reseau.arrets_du_bus(m.chemin):
		m.noms.append(a["nom"])
		m.arrets.append(a["d"])
	# Les bus se partagent la boucle ; le premier attend devant la gare.
	m.arret = (i * m.arrets.size() / maxi(nombre, 1)) % maxi(m.arrets.size(), 1)
	m.d = m.arrets[m.arret]
	m.pause = 5.0
	var n := Node3D.new()
	add_child(n)
	var mesh: ArrayMesh = Modeles.vehicule("transport_bus", {Modeles.BLANC: c(0xF6F1E4), Modeles.MAGENTA: c(COULEUR_BUS)},
			Modeles.lumieres([Modeles.PHARE, Modeles.FEU], true))
	if mesh:
		Phares.poser(n, Phares.feux_de("transport_bus"), m.demi, reglages.get("distance_vie", 300.0))
		m.girouettes = [_girouette(n, Vector3(0, 2.78, -5.415))]
		_annoncer(m)
	else:
		var t := Tas.new()
		t.boite(Vector3(0, 1.7, 0), Vector3(2.55, 2.7, 11.0), c(0xF6F1E4))
		t.boite(Vector3(0, 2.0, 0), Vector3(2.6, 1.1, 10.4), c(0x2B3A52))
		t.boite(Vector3(0, 0.8, 0), Vector3(2.6, 0.3, 11.04), c(COULEUR_BUS))
		mesh = t.maillage(true)
	_carrosserie(m, mesh, n)
	Ombres.sous(n, Vector2(3.6, 12.6))
	var forme := BoxShape3D.new()
	forme.size = Vector3(2.55, 2.8, 11.0)
	m.wagons.append([n, _corps(forme, 1.6), false])
	m.noeud = n
	mobiles.append(m)


## L'afficheur ambré en haut du pare-brise. `penche` : l'inclinaison de la vitre.
func _girouette(parent: Node3D, ou: Vector3, penche := 0.0) -> Label3D:
	var l := Label3D.new()
	l.font_size = 64
	l.outline_size = 0
	l.modulate = Color(1.0, 0.70, 0.18)
	l.basis = Basis(Vector3.UP, PI) * Basis(Vector3.RIGHT, -penche)
	l.position = ou + l.basis.z * (0.035 if penche != 0.0 else 0.0)
	l.double_sided = false
	l.visibility_range_end = 90.0
	l.add_to_group("ecriteaux")
	parent.add_child(l)
	if penche != 0.0:
		# Sur la vitre éclairée, il lui faut un fond sombre.
		var fond := MeshInstance3D.new()
		var carre := QuadMesh.new()
		carre.size = Vector2(1.26, 0.20)
		fond.mesh = carre
		fond.material_override = _fond_girouette()
		fond.position.z = -0.012
		fond.visibility_range_end = 90.0
		fond.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		l.add_child(fond)
	return l


func _fond_girouette() -> StandardMaterial3D:
	if _noir == null:
		_noir = StandardMaterial3D.new()
		_noir.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_noir.albedo_color = Color(0.05, 0.05, 0.08)
	return _noir


## Écrit sur la girouette où va le véhicule : le bus du centre tourne en rond, celui du sud va et vient.
func _annoncer(m: Mobile) -> void:
	if m.girouettes.is_empty():
		return
	var ou := destination(m)
	var texte := "%s  %s" % [m.ligne, ou.to_upper() if ou != "" else "TOURNE EN ROND"]
	if m.girouettes[0].text == texte:
		return
	var large := 1.72 if m.sorte == "bus" else 1.12
	for g in m.girouettes:
		g.text = texte
		g.pixel_size = minf(large / maxf(ThemeDB.fallback_font.get_string_size(texte, HORIZONTAL_ALIGNMENT_LEFT, -1, 64).x, 1.0), 0.0042)


func _bouger_bus(m: Mobile, delta: float) -> void:
	_mener_bus(m, delta)
	_poser_bus(m)
	_animer_vehicule(m, delta)


func _mener_bus(m: Mobile, delta: float) -> void:
	if m.pause > 0.0:
		m.allure = 0.0
		m.pause -= delta
		if m.pause <= 0.0:
			_annoncer(m)
	elif not _barre.is_empty() and absf(m.d - m.arrets[m.arret]) < 0.5 and _contourner(m, delta):
		m.allure = 0.0
	else:
		_avancer(m, delta)


func _poser_bus(m: Mobile) -> void:
	var t := _sur_essieux(m, 6.0)
	m.noeud.global_transform = t
	(m.wagons[0][1] as AnimatableBody3D).global_transform = t


# --- Taxi ------------------------------------------------------------------

## Le taxi qui emmène le joueur. Un seul suffit : ceux des stations sont garés (scripts/transports.gd).
func taxi(trajet: RefCounted) -> Mobile:
	var m: Mobile = null
	for x in mobiles:
		if x.sorte == "taxi":
			m = x
	if m == null:
		m = Mobile.new()
		m.sorte = "taxi"
		m.vitesse = 16.0
		m.noeud = Node3D.new()
		add_child(m.noeud)
		var mesh: ArrayMesh = Modeles.vehicule("transport_taxi", {Modeles.BLANC: c(0xF2B632)},
				Modeles.lumieres([Modeles.PHARE, Modeles.FEU, Modeles.LANTERNE]))
		if mesh:
			_carrosserie(m, mesh, m.noeud)
			Phares.poser(m.noeud, Phares.feux_de("transport_taxi", 1.1), 2.2, reglages.get("distance_vie", 300.0))
			Ombres.sous(m.noeud, Vector2(2.6, 5.4))
		var forme := BoxShape3D.new()
		forme.size = Vector3(1.8, 1.4, 4.4)
		m.corps = _corps(forme, 0.7)
		m.wagons.append([m.noeud, m.corps, false])
		mobiles.append(m)
	m.chemin = trajet
	m.d = 0.0
	m.allure = 0.0
	m.arrive = false
	m.halte = INF
	m.pause = 0.8
	m.gene = 0.0
	m.noeud.visible = true
	(m.corps.get_child(0) as CollisionShape3D).disabled = false
	m.noeud.global_transform = _sur_essieux(m, 2.7)
	return m


func ranger_taxi() -> void:
	for x in mobiles:
		if x.sorte == "taxi":
			x.arrive = true
			x.noeud.visible = false
			(x.corps.get_child(0) as CollisionShape3D).disabled = true


func _bouger_taxi(m: Mobile, delta: float) -> void:
	if not m.noeud.visible:
		return
	if m.pause > 0.0:
		m.pause -= delta
	elif not m.arrive:
		_avancer(m, delta)
	m.noeud.global_transform = _sur_essieux(m, 2.7)
	m.corps.global_transform = m.noeud.global_transform
	_animer_vehicule(m, delta)


# --- Voitures --------------------------------------------------------------

func _voiture(chemin: Chemin) -> void:
	var m := Mobile.new()
	m.sorte = "voiture"
	m.demi = 2.1
	if (Reseau.donnees().get("rues", []) as Array).is_empty():
		m.chemin = chemin
		m.vitesse = alea.randf_range(6.5, 9.5)
		m.d = alea.randf_range(5.0, chemin.longueur - 5.0)
		m.sens = 1.0 if alea.randf() < 0.5 else -1.0
		m.decalage = 1.7
	else:
		m.vitesse = alea.randf_range(0.78, 1.0)      # part de l'allure permise : chacun son caractère
	var couleurs := [0xF4F4F2, 0xC9CED6, 0x6E7480, 0x3A3D48, 0x2F4A78, 0xB8443E, 0xE8E0CC, 0x9FB7CC, 0x3F6B58, 0xD9A441]
	var t := Tas.new()
	var carrosserie := c(couleurs[alea.randi() % couleurs.size()])
	var vitre := c(0x2B3A52)
	var noir := c(0x1E1F26)
	t.boite(Vector3(0, 0.30, 0), Vector3(1.66, 0.22, 3.9), noir)
	t.boite(Vector3(0, 0.66, 0), Vector3(1.74, 0.52, 4.05), carrosserie)
	t.boite(Vector3(0, 0.95, -1.35), Vector3(1.6, 0.1, 1.2), carrosserie)
	t.boite(Vector3(0, 1.17, 0.25), Vector3(1.5, 0.5, 2.15), vitre)
	t.boite(Vector3(0, 1.44, 0.25), Vector3(1.46, 0.07, 1.95), carrosserie)
	for z in [-0.8, 0.3, 1.3]:
		t.boite(Vector3(0, 1.17, z), Vector3(1.54, 0.5, 0.09), carrosserie)
	for x in [-0.55, 0.55]:
		t.boite(Vector3(x, 0.74, -2.04), Vector3(0.36, 0.14, 0.05), c(0xFFF8DC))
		t.boite(Vector3(x * 1.1, 0.76, 2.04), Vector3(0.3, 0.14, 0.05), c(0xC8302C))
	t.boite(Vector3(0, 0.46, -2.05), Vector3(1.7, 0.16, 0.08), noir)
	t.boite(Vector3(0, 0.46, 2.05), Vector3(1.7, 0.16, 0.08), noir)
	for x in [-0.78, 0.78]:
		for z in [-1.3, 1.3]:
			t.boule(Vector3(x, 0.33, z), Vector3(0.13, 0.34, 0.34), noir, 10, 5)
			t.boule(Vector3(x + 0.05 * signf(x), 0.33, z), Vector3(0.1, 0.18, 0.18), c(0xB8BCC6), 8, 4)
	m.noeud = Node3D.new()
	add_child(m.noeud)
	var genre: String = ["voiture_citadine", "voiture_berline", "voiture_citadine", "voiture_utilitaire", "voiture_berline"][alea.randi() % 5]
	var mesh_blender: ArrayMesh = Modeles.vehicule(genre, {Modeles.BLANC: carrosserie}, Modeles.lumieres([Modeles.PHARE, Modeles.FEU]))
	_carrosserie(m, mesh_blender if mesh_blender else t.maillage(true), m.noeud)
	Phares.poser(m.noeud, Phares.feux_de(genre, 1.0), m.demi, float(reglages.get("distance_vie", 300.0)) * 0.7)
	Ombres.sous(m.noeud, Vector2(2.6, 5.2))
	var forme := BoxShape3D.new()
	forme.size = Vector3(1.8, 1.4, 4.2)
	m.corps = _corps(forme, 0.7)
	mobiles.append(m)
	if m.chemin == null:
		_nouvelle_route(m, _rue_au_hasard(m))


## Une rue de départ pour une voiture : autour du joueur s'il y en a un, hors de sa vue. Où peu de rues ont leur milieu
## (la campagne), la voiture part de n'importe quel point d'une route : `m.avance`.
func _rue_au_hasard(m: Mobile) -> int:
	m.avance = 0.0
	var centre := Vector2(centre_vie.x, centre_vie.z)
	var portee := _portee()
	var liste := Reseau.rues_autour(centre, 0.0 if joueur == null else portee * 0.62, portee * 1.05)
	var points := [] if joueur == null or liste.size() >= PEU_DE_RUES else Reseau.points_autour(centre, portee * 0.62, portee * 1.05)
	var camera := get_viewport().get_camera_3d() if joueur else null
	for essai in 12:
		if liste.is_empty() and points.is_empty():
			break
		var rue := 0
		var p := Vector2.ZERO
		var avance := 0.0
		if not points.is_empty():
			var choix: Array = points[alea.randi() % points.size()]
			rue = choix[0]
			avance = choix[1]
			p = choix[2]
		else:
			var k := liste[alea.randi() % liste.size()]
			var sens := int(Reseau.donnees()["rues"][k - 1][2])
			if sens == 0:
				sens = 1 if alea.randf() < 0.5 else -1
			rue = k * sens
			var pts := Reseau.points_de(rue)
			p = pts[pts.size() / 2]
		if Reseau.est_fermee(rue):
			continue
		var ou := Vector3(p.x, Relief.hauteur(p.x, p.y) + 1.0, p.y)
		if camera and camera.is_position_in_frustum(ou) and camera.global_position.distance_to(ou) < portee * 0.9:
			continue
		if mobiles.any(func(x): return x.sorte != "passant" and x.noeud != null and x.noeud.global_position.distance_squared_to(ou) < 200.0):
			continue
		m.avance = avance
		return rue
	return 0


## Un pont barré : les voitures qui comptaient y passer changent d'avis, et le bus saute d'une rive à l'autre pendant qu'on ne le voit pas.
func fermer_un_pont(rues: Array, centre: Vector3, rayon: float) -> void:
	if _route != null:
		_finir_la_route()
	Reseau.fermer(rues)
	_barre = [] if rues.is_empty() else [centre, rayon]
	if rues.is_empty():
		return
	for m in mobiles:
		if m.sorte != "voiture" or not m.chemin is Reseau.Trajet:
			continue
		m.suite = null
		if Array(m.chemin.points).any(func(p: Vector3) -> bool: return Vector2(p.x - centre.x, p.z - centre.z).length_squared() < 900.0):
			_nouvelle_route(m, _rue_au_hasard(m))


## Le bus va-t-il s'engager sur le pont barré ? Alors il est déjà à l'arrêt d'après. Vrai s'il doit encore attendre qu'on regarde ailleurs.
func _contourner(m: Mobile, delta: float) -> bool:
	if _barre.is_empty() or m.arrets.is_empty():
		return false
	var suivant := (m.arret + 1) % m.arrets.size()
	var ici: Vector3 = m.chemin.a(m.arrets[m.arret])[0]
	var la: Vector3 = m.chemin.a(m.arrets[suivant])[0]
	var milieu: Vector3 = m.chemin.a(m.arrets[m.arret] + fposmod(m.arrets[suivant] - m.arrets[m.arret], m.chemin.longueur) * 0.5)[0]
	if Vector2(milieu.x - _barre[0].x, milieu.z - _barre[0].z).length() > _barre[1] * 0.5:
		return false
	m.patience += delta
	if not _presse and a_bord != m and m.patience < 60.0 and (_visible(ici) or _visible(la)):
		return true
	m.patience = 0.0
	m.arret = suivant
	m.d = m.arrets[suivant]
	m.pause = DUREE_ARRET
	return true


func _route_depuis(m: Mobile, rue: int) -> Route:
	if rue == 0:
		rue = m.rue
		if rue == 0:
			rue = 1 + alea.randi() % (Reseau.donnees()["rues"] as Array).size()
			rue *= 1 if int(Reseau.donnees()["rues"][rue - 1][2]) >= 0 else -1
	var r := Route.new()
	r.voiture = m
	r.depart = rue
	r.graine = alea.randi()
	return r


## Un nouveau trajet, qui commence au milieu de `rue`, calculé sur-le-champ.
func _nouvelle_route(m: Mobile, rue: int) -> void:
	var r := _route_depuis(m, rue)
	r.avance = m.avance
	r.calculer()
	_prendre(r)


func _prendre(r: Route) -> void:
	var m := r.voiture
	m.rue = r.arrivee
	m.chemin = r.chemin
	m.suite = null
	m.halte = m.chemin.longueur - Route.raccord(r.arrivee)
	m.d = minf(Route.raccord(r.depart) + r.avance, m.halte)
	m.sens = 1.0
	m.noeud.global_transform = _sur_essieux(m, 2.6)


## Le même, dans le fil à part. Une seule route à la fois : rend faux s'il est occupé.
func _demander_route(m: Mobile, rue: int, enchaine: bool) -> bool:
	if _route != null:
		return false
	Reseau.graphe()              # bâti ici s'il manquait : le fil ne fait que lire
	_route = _route_depuis(m, rue)
	_route.enchaine = enchaine
	_route.avance = 0.0 if enchaine else m.avance
	_tache = WorkerThreadPool.add_task(_route.calculer, false, "Route")
	return true


func _recevoir_route() -> void:
	if _route == null or not WorkerThreadPool.is_task_completed(_tache):
		return
	var r := _finir_la_route()
	if not r.enchaine:
		_prendre(r)
	elif r.depart == r.voiture.rue:      # sinon elle a changé de quartier entre-temps
		r.voiture.suite = r


func _finir_la_route() -> Route:
	WorkerThreadPool.wait_for_task_completion(_tache)
	var r := _route
	_route = null
	_tache = -1
	return r


func _exit_tree() -> void:
	if _route != null:
		_finir_la_route()
	for m in mobiles:
		if not m.ordinaire.is_empty():
			(m.ordinaire[0] as Node3D).free()      # ce modèle-là attendait hors de la scène
			m.ordinaire = []


## Jusqu'où l'on fait vivre la rue autour du joueur.
func _portee() -> float:
	return minf(float(reglages.get("distance_vie", 300.0)), 260.0)


## La ville se peuple autour du joueur : une voiture ou un passant trop loin de lui repart d'une rue voisine.
func _recycler(delta: float) -> void:
	_tour_recyclage -= delta
	if joueur == null or _tour_recyclage > 0.0 or not Relief.dehors(joueur.global_position):
		return
	_tour_recyclage = 0.25
	centre_vie = joueur.global_position
	# Un passant ne coûte rien à déplacer ; une voiture demande un nouveau trajet : une à la fois.
	for k in mini(6, mobiles.size()):
		_rang_recyclage = (_rang_recyclage + 1) % mobiles.size()
		var m: Mobile = mobiles[_rang_recyclage]
		if not _trop_loin(m):
			continue
		if m.sorte != "voiture":
			_deplacer(m)
			continue
		if _route != null:
			_rang_recyclage = posmod(_rang_recyclage - 1, mobiles.size())      # le fil est pris : à son tour
			break
		var rue := _rue_au_hasard(m)
		if rue != 0:
			_demander_route(m, rue, false)
			break


func _trop_loin(m: Mobile) -> bool:
	if m.sorte == "voiture":
		return m.chemin is Reseau.Trajet and m.noeud.global_position.distance_to(centre_vie) > _portee() * 1.15 + 25.0
	# Les figurants de la gare, eux, restent sur leur quai ; les habitants vont où habitants.gd les envoie.
	return m.sorte == "passant" and m.tics.is_empty() and m.habitant == "" and m.noeud.global_position.distance_to(centre_vie) > _portee() * 1.15 + 25.0


func _deplacer(m: Mobile) -> bool:
	if m.sorte == "voiture":
		var rue := _rue_au_hasard(m)
		if rue != 0:
			_nouvelle_route(m, rue)
		return rue != 0
	var s := _sentier_au_hasard()
	if s.is_empty():
		return false
	m.chemin = s[0]
	m.d = clampf(float(s[1]) + alea.randf_range(-12.0, 12.0), 0.5, m.chemin.longueur - 0.5)
	m.sens = 1.0 if alea.randf() < 0.5 else -1.0
	m.pause = 0.0
	m.geste = ""
	_bouger_passant(m, 0.0)
	return true


## Le joueur arrive d'un coup dans un autre quartier : tout le monde l'y rejoint, pendant l'écran noir. `ou` : là où l'on
## regarde, si ce n'est pas là où il est (periscope.gd).
func repeupler(ou := Vector3.INF) -> void:
	if joueur == null:
		return
	centre_vie = ou if ou.is_finite() else joueur.global_position
	if _route != null:
		_finir_la_route()
	for m in mobiles:
		if _trop_loin(m):
			_deplacer(m)


## Un bout de trottoir autour du joueur, hors de sa vue : [chemin, distance], ou un tableau vide.
func _sentier_au_hasard() -> Array:
	var portee := _portee()
	for essai in 10:
		var angle := alea.randf() * TAU
		var p := centre_vie + Vector3(cos(angle), 0, sin(angle)) * alea.randf_range(portee * 0.3, portee * 1.05)
		var liste: Array = _sentiers.get(_case(p), [])
		if liste.is_empty():
			continue
		var s: Array = liste[alea.randi() % liste.size()]
		if not _visible(s[0].a(s[1])[0]):
			return s
	return []


## Le bout de trottoir le plus proche de ce point : [chemin, distance], ou un tableau vide.
func sentier_pres(p: Vector3) -> Array:
	var mieux := INF
	var choix := []
	var case := _case(p)
	for dx in [-1, 0, 1]:
		for dz in [-1, 0, 1]:
			for s in _sentiers.get(case + Vector2i(dx, dz), []):
				for pas in [-24.0, -12.0, 0.0, 12.0, 24.0]:
					var d := clampf(float(s[1]) + pas, 0.5, s[0].longueur - 0.5)
					var ou: Vector3 = s[0].a(d)[0]
					var loin := Vector2(ou.x - p.x, ou.z - p.z).length()
					if loin < mieux:
						mieux = loin
						choix = [s[0], d]
	return choix


## Pose un passant à cet endroit de ce chemin, prêt à marcher.
func placer(m: Mobile, chemin: Chemin, d: float) -> void:
	m.chemin = chemin
	m.d = clampf(d, 0.5, chemin.longueur - 0.5)
	m.sens = 1.0 if alea.randf() < 0.5 else -1.0
	m.pause = 0.0
	m.geste = ""
	m.ecart = 0.0
	_bouger_passant(m, 0.0)


## Ce passant devient quelqu'un : il prend le modèle de cet habitant, et garde le sien pour plus tard.
func incarner(m: Mobile, habitant: String) -> bool:
	var modele := Perso.creer("gens_" + habitant, bool(reglages.get("contours_passants", true)))
	if modele == null:
		return false
	m.habitant = habitant
	m.ordinaire = [m.modele, m.fiche, m.vitesse, m.enfant]
	_changer_de_modele(m, modele, "gens_" + habitant)
	return true


## Quelqu'un qui a sa place à lui (un commerçant devant sa boutique, un pêcheur au port) : il ne prend celle d'aucun passant,
## ne marche pas, et s'en va comme il est venu. `angle` : vers où il regarde.
func poster(habitant: String, ou: Vector3, angle: float) -> Mobile:
	var modele := Perso.creer("gens_" + habitant, bool(reglages.get("contours_passants", true)))
	if modele == null:
		return null
	var m := Mobile.new()
	m.sorte = "passant"
	m.habitant = habitant
	m.fiche = "gens_" + habitant
	m.immobile = true
	m.chemin = Chemin.new([ou.x, ou.z, ou.x - sin(angle), ou.z - cos(angle)], ou.y)
	m.noeud = Node3D.new()
	add_child(m.noeud)
	m.modele = modele
	m.noeud.add_child(modele)
	var forme := CapsuleShape3D.new()
	forme.radius = 0.28
	forme.height = 1.7
	m.corps = _corps(forme, 0.85)
	m.noeud.position = ou + Vector3(0, PIED, 0)
	m.noeud.rotation.y = angle
	m.corps.global_position = m.noeud.position
	mobiles.append(m)
	return m


func retirer(m: Mobile) -> void:
	mobiles.erase(m)
	m.noeud.queue_free()
	m.corps.queue_free()


func redevenir_passant(m: Mobile) -> void:
	var habitant := m.modele
	m.habitant = ""
	_changer_de_modele(m, m.ordinaire[0], m.ordinaire[1])
	habitant.queue_free()
	m.vitesse = m.ordinaire[2]
	m.enfant = m.ordinaire[3]
	m.ordinaire = []
	m.immobile = false
	m.tics = PackedStringArray()
	m.repos = Vector2(1.0, 5.0)
	_deplacer(m)


func _changer_de_modele(m: Mobile, modele: Node3D, fiche: String) -> void:
	m.noeud.remove_child(m.modele)
	m.noeud.add_child(modele)
	m.modele = modele
	m.fiche = fiche
	_abriter(m)


static func _case(p: Vector3) -> Vector2i:
	return Vector2i(floori(p.x / CASE), floori(p.z / CASE))


## Un long chemin est noté dans chaque case qu'il traverse. Rend les cases touchées.
func _ranger_un_sentier(ch: Chemin) -> Array:
	var res := []
	var d := minf(20.0, ch.longueur * 0.5)
	while d < ch.longueur:
		var case := _case(ch.a(d)[0])
		if not _sentiers.has(case):
			_sentiers[case] = []
		(_sentiers[case] as Array).append([ch, d])
		res.append(case)
		d += 60.0
	return res


## Un quartier du sud entre dans la scène, ou en sort (scripts/secteurs.gd) : ses trottoirs avec lui.
func ranger_quartier(carre: Vector2i, donnees: Dictionary) -> void:
	if _des_quartiers.has(carre):
		return
	var cases := {}
	var chemins := _chemins((donnees.get("lignes", {}) as Dictionary).get("pieton", []), 30.0)
	for ch in chemins:
		for case in _ranger_un_sentier(ch):
			cases[case] = true
	_des_quartiers[carre] = [cases.keys(), chemins]


func oublier_quartier(carre: Vector2i) -> void:
	if not _des_quartiers.has(carre):
		return
	var a_lui: Array = _des_quartiers[carre][1]
	for case in _des_quartiers[carre][0]:
		_sentiers[case] = (_sentiers[case] as Array).filter(func(s): return not s[0] in a_lui)
	_des_quartiers.erase(carre)


func _bouger_voiture(m: Mobile, delta: float) -> void:
	if m.chemin is Reseau.Trajet:
		var vmax: float = m.vitesse * m.chemin.allure_a(m.d)
		var cible := minf(vmax, sqrt(2.0 * FREIN * maxf(_libre_devant(m, delta), 0.0)))
		m.freinage = cible < m.allure - 0.05
		m.allure = move_toward(m.allure, cible, delta * (2.2 if cible > m.allure else 6.0))
		m.d += m.allure * delta
		if m.d >= m.halte:
			if m.suite != null:
				_prendre(m.suite)
			else:
				_nouvelle_route(m, m.rue)
		elif m.suite == null and m.d > m.chemin.longueur - 120.0:
			_demander_route(m, m.rue, true)
		m.noeud.global_transform = _sur_essieux(m, 2.6)
		m.corps.global_transform = m.noeud.global_transform
		_animer_vehicule(m, delta)
		return
	m.d += m.sens * m.vitesse * delta
	if m.d > m.chemin.longueur - 3.0 or m.d < 3.0:
		m.d = clampf(m.d, 3.0, m.chemin.longueur - 3.0)
		m.sens = -m.sens
	var r: Array = m.chemin.a(m.d)
	var dir: Vector3 = r[1] * m.sens
	var droite := dir.cross(Vector3.UP)
	var p: Vector3 = r[0] + droite * m.decalage
	p.y = Relief.hauteur(p.x, p.z)
	var t := Transform3D(Basis.looking_at(dir, Vector3.UP), p)
	m.noeud.global_transform = m.noeud.global_transform.interpolate_with(t, minf(1.0, delta * 8.0))
	m.corps.global_transform = m.noeud.global_transform


# --- Passants --------------------------------------------------------------

func _passant(chemin: Chemin) -> void:
	var m := Mobile.new()
	m.sorte = "passant"
	m.chemin = chemin
	m.vitesse = alea.randf_range(1.0, 1.6)
	m.d = alea.randf_range(0.0, chemin.longueur)
	m.sens = 1.0 if alea.randf() < 0.5 else -1.0
	m.decalage = alea.randf_range(-1.0, 1.0)
	m.phase = alea.randf() * TAU
	var hauts := [0xE45B5B, 0x5B8FE4, 0xF2F2F2, 0xF2C94C, 0x4FB389, 0xF29BC0, 0x9B7BD8, 0xF08A4B]
	var bas := [0x2D3550, 0x4A4E58, 0x6B4F3A, 0x26303F, 0xD9CDB5]
	var cheveux := [0x2A1E2E, 0x5A3A2A, 0xD8B35A, 0x8A3B2E, 0x3A4E9A, 0xE7A0C0]
	var peaux := [0xFFE0C8, 0xF2C9A5, 0xC99773, 0x8E5E3E]
	var echelle := alea.randf_range(0.88, 1.06)
	var nom_modele := "passant_%d" % (alea.randi() % 12)
	if bool(reglages.get("passants_modeles", true)) and Perso.existe(nom_modele):
		m.noeud = Node3D.new()
		add_child(m.noeud)
		m.modele = Perso.creer(nom_modele, bool(reglages.get("contours_passants", true)))
		Perso.varier(m.modele, nom_modele, alea)
		m.noeud.add_child(m.modele)
		m.fiche = nom_modele
		m.enfant = nom_modele == ENFANT
		m.vitesse *= float(PAS.get(nom_modele, 1.0))
		var anim_p := m.modele.get_meta("anim", null) as AnimationPlayer
		if anim_p:
			anim_p.seek(alea.randf(), true)
		var forme_m := CapsuleShape3D.new()
		forme_m.radius = 0.28
		forme_m.height = 1.7
		m.corps = _corps(forme_m, 0.85)
		mobiles.append(m)
		_abriter(m)
		return
	var t := Tas.new()
	var peau := c(peaux[alea.randi() % peaux.size()])
	t.boule(Vector3(0, 0.95, 0), Vector3(0.26, 0.42, 0.2), c(hauts[alea.randi() % hauts.size()]), 10, 6)
	t.boule(Vector3(0, 1.5, 0), Vector3(0.21, 0.23, 0.21), peau, 10, 7)
	t.boule(Vector3(0, 1.58, 0.03), Vector3(0.235, 0.2, 0.235), c(cheveux[alea.randi() % cheveux.size()]), 10, 6)
	t.boule(Vector3(0.075, 1.5, -0.19), Vector3(0.04, 0.06, 0.02), c(0x1C1A2A), 6, 4)
	t.boule(Vector3(-0.075, 1.5, -0.19), Vector3(0.04, 0.06, 0.02), c(0x1C1A2A), 6, 4)
	var corps_mesh := t.maillage(true)
	var jambe := Tas.new()
	var couleur_bas := c(bas[alea.randi() % bas.size()])
	jambe.boite(Vector3(0, -0.3, 0), Vector3(0.13, 0.6, 0.14), couleur_bas)
	jambe.boite(Vector3(0, -0.62, -0.04), Vector3(0.13, 0.08, 0.22), c(0x2A2A30))
	var jambe_mesh := jambe.maillage(true)
	m.noeud = Node3D.new()
	m.noeud.scale = Vector3.ONE * echelle
	add_child(m.noeud)
	_instance(corps_mesh, m.noeud)
	for x in [-0.09, 0.09]:
		var pivot := Node3D.new()
		pivot.position = Vector3(x, 0.66, 0)
		m.noeud.add_child(pivot)
		_instance(jambe_mesh, pivot)
		m.jambes.append(pivot)
	var forme := CapsuleShape3D.new()
	forme.radius = 0.28
	forme.height = 1.7
	m.corps = _corps(forme, 0.85)
	mobiles.append(m)


## Il se met à pleuvoir : deux passants sur trois ouvrent leur parapluie. Le roi n'en a pas : personne ne le lui tient.
func sortir_les_parapluies(oui: bool) -> void:
	_pleut = oui
	for m in mobiles:
		if m.sorte == "passant" and m.modele:
			_abriter(m)


func _abriter(m: Mobile) -> void:
	if not _pleut:
		Parapluie.fermer(m.modele)
		return
	if m.phase > TAU * 0.68 or m.habitant != "":       # un habitant a déjà les mains prises : un tuba, une canne à pêche…
		return            # celui-là a oublié le sien
	if _mat_parapluie == null:
		_mat_parapluie = ShaderMaterial.new()
		_mat_parapluie.shader = SHADER_TOON
		if bool(reglages.get("contours_passants", true)):
			_trait_parapluie = ShaderMaterial.new()
			_trait_parapluie.shader = SHADER_CONTOUR
			_trait_parapluie.set_shader_parameter("epaisseur", 0.0011)
			_trait_parapluie.set_shader_parameter("epaisseur_min", 0.0035)
	Parapluie.ouvrir(m.modele, Parapluie.TEINTES[int(m.phase * 100.0) % Parapluie.TEINTES.size()], _trait_parapluie, _mat_parapluie)


## Quelqu'un qui attend sur place (un quai, un arrêt) : il fait quelques pas, puis s'arrête longtemps.
func figurant(de: Vector3, vers: Vector3, gestes: PackedStringArray) -> Mobile:
	_passant(Chemin.new([de.x, de.z, vers.x, vers.z], de.y))
	var m: Mobile = mobiles[-1]
	m.decalage = 0.0
	m.vitesse = alea.randf_range(0.7, 1.0)
	m.repos = Vector2(14.0, 50.0)
	m.tics = gestes
	_bouger_passant(m, 0.0)
	m.pause = alea.randf_range(2.0, 40.0)
	return m


func _bouger_passant(m: Mobile, delta: float) -> void:
	if m.parle_au_roi or (m.immobile and m.pause <= 0.0):
		if m.vers != Vector3.INF:
			_se_tourner(m, delta)
		return
	if m.pause > 0.0:
		m.pause -= delta
		for j in m.jambes:
			j.rotation.x = 0.0
		if m.modele and m.geste != "":
			Perso.tenir(m.modele, m.geste)
		elif m.modele:
			Perso.animer(m.modele, 0.0)
		if m.modele and m.modele.has_meta("parapluie"):
			(m.modele.get_meta("parapluie") as Node3D).visible = m.geste == ""     # les mains occupées ailleurs
		if m.vers != Vector3.INF:
			_se_tourner(m, delta)
		return
	if m.geste != "" and m.modele and m.modele.has_meta("parapluie"):
		(m.modele.get_meta("parapluie") as Node3D).visible = true
	m.geste = ""
	m.vers = Vector3.INF
	m.d += m.sens * m.vitesse * delta
	if m.d > m.chemin.longueur - 0.5 or m.d < 0.5:
		m.d = clampf(m.d, 0.5, m.chemin.longueur - 0.5)
		m.sens = -m.sens
		m.ecart = -2.0 * m.decalage - m.ecart      # il fait demi-tour où il est
		m.pause = alea.randf_range(m.repos.x, m.repos.y)
		if m.modele and m.modele.has_meta("parapluie"):
			pass                # une main au parapluie, l'autre dans la poche
		elif not m.tics.is_empty():
			m.geste = m.tics[alea.randi() % m.tics.size()]
		elif m.pause > 2.0 and alea.randf() < 0.5:
			m.geste = FLANERIES[alea.randi() % FLANERIES.size()]
	m.phase += delta * m.vitesse * 5.5
	var r: Array = m.chemin.a(m.d)
	var dir: Vector3 = r[1] * m.sens
	var droite := dir.cross(Vector3.UP)
	m.ecart = move_toward(m.ecart, _laisser_passer(m, r[0], dir, droite), delta * (4.5 if _a_cheval() else 2.0))
	var p: Vector3 = r[0] + droite * (m.decalage + m.ecart)
	if m.chemin.suit:
		p.y = Relief.hauteur(p.x, p.z)
	p.y += PIED
	if m.modele:
		Perso.animer(m.modele, m.vitesse, 2.2)
	else:
		p.y += absf(sin(m.phase)) * 0.04
	# Il tourne en marchant : ni pivot d'un coup aux coins de rue, ni demi-tour sur place.
	var cap := atan2(-dir.x, -dir.z)
	m.noeud.rotation.y = lerp_angle(m.noeud.rotation.y, cap, 1.0 - exp(-delta * 8.0)) if delta > 0.0 else cap
	m.noeud.position = p
	if m.modele:
		m.corps.global_position = p
		return
	m.jambes[0].rotation.x = sin(m.phase) * 0.5
	m.jambes[1].rotation.x = -sin(m.phase) * 0.5
	m.corps.global_position = p


func _se_tourner(m: Mobile, delta: float) -> void:
	var d: Vector3 = m.vers - m.noeud.position
	m.noeud.rotation.y = lerp_angle(m.noeud.rotation.y, atan2(-d.x, -d.z), 1.0 - exp(-delta * 7.0))


func _a_cheval() -> bool:
	return joueur != null and joueur.get("cheval") != null


## Le roi vient droit sur lui : il se range d'un pas, du côté où il est déjà, et reprend sa place ensuite.
## Devant un cheval, on se range plus tôt, plus large, et même quand il arrive par-derrière : on l'entend venir.
func _laisser_passer(m: Mobile, milieu: Vector3, dir: Vector3, droite: Vector3) -> float:
	if joueur == null or (not m.tics.is_empty() and m.habitant == ""):
		return 0.0
	var monte := _a_cheval()
	var v := joueur.global_position - milieu
	var cote := v.dot(droite)
	var large := 1.25 if monte else 0.9
	if v.dot(dir) < (-12.0 if monte else -1.0) or v.dot(dir) > (15.0 if monte else 9.0) or absf(v.y) > 2.0 or absf(cote - m.decalage) > large:
		return 0.0
	var pas := large if m.decalage > cote else -large
	return (cote + pas if absf(cote + pas) < (1.6 if monte else 1.15) else cote - pas) - m.decalage


# --- Pigeons ---------------------------------------------------------------

func _volee(centre: Vector3, nombre: int) -> void:
	var corps := Tas.new()
	corps.boule(Vector3.ZERO, Vector3(0.12, 0.1, 0.22), c(0x9EA3B5), 6, 4)
	corps.boule(Vector3(0, 0.05, -0.2), Vector3(0.07, 0.07, 0.07), c(0x7C8194), 6, 4)
	var aile := Tas.new()
	aile.boite(Vector3(0.22, 0, 0), Vector3(0.42, 0.02, 0.18), c(0xB8BCCB))
	var m_corps := corps.maillage(true)
	var m_aile := aile.maillage(true)
	for i in nombre:
		var oiseau := Node3D.new()
		add_child(oiseau)
		_instance(m_corps, oiseau)
		var ailes := []
		for s in [-1.0, 1.0]:
			var pivot := Node3D.new()
			pivot.scale.x = s
			oiseau.add_child(pivot)
			_instance(m_aile, pivot)
			ailes.append(pivot)
		oiseaux.append({
			"noeud": oiseau, "ailes": ailes, "centre": centre,
			"rayon": alea.randf_range(18.0, 34.0), "hauteur": alea.randf_range(16.0, 30.0),
			"angle": alea.randf() * TAU, "vitesse": alea.randf_range(0.35, 0.55), "phase": alea.randf() * TAU,
		})


func _bouger_oiseaux(delta: float) -> void:
	for o in oiseaux:
		o.angle += o.vitesse * delta
		o.phase += delta * 14.0
		var c3: Vector3 = o.centre
		var p := c3 + Vector3(cos(o.angle) * o.rayon, o.hauteur + sin(o.angle * 2.0) * 2.0, sin(o.angle) * o.rayon)
		var dir := Vector3(-sin(o.angle), 0, cos(o.angle))
		var n: Node3D = o.noeud
		n.global_transform = Transform3D(Basis.looking_at(dir, Vector3.UP), p)
		var battement := sin(o.phase) * 0.7
		o.ailes[0].rotation.z = battement
		o.ailes[1].rotation.z = battement


func _physics_process(delta: float) -> void:
	_recevoir_route()
	_recycler(delta)
	for m in mobiles:
		# Les passants modelés dans Blender n'ont pas de jambes séparées : avant la v28, ils
		# étaient pris pour des voitures (ni animation de marche, ni pauses).
		match m.sorte:
			"tram":
				_bouger_tram(m, delta)
			"passant":
				_bouger_passant(m, delta)
			"bus":
				_bouger_bus(m, delta)
			"taxi":
				_bouger_taxi(m, delta)
			_:
				_bouger_voiture(m, delta)


func _process(delta: float) -> void:
	_bouger_oiseaux(delta)
