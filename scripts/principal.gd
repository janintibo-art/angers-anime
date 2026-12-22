extends Node3D
## Scène principale : ciel, soleil, ville d'Angers et joueur.
## La version VR (étiquette d'export « vr ») démarre OpenXR,
## les autres versions utilisent le personnage de test.

const DONNEES := "res://donnees/angers_centre.json"
const Constructeur := preload("res://scripts/constructeur_ville.gd")
const Joueur := preload("res://scripts/joueur.gd")
const JoueurVR := preload("res://scripts/joueur_vr.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Secteurs := preload("res://scripts/secteurs.gd")
const Relief := preload("res://scripts/relief.gd")
const Eau := preload("res://scripts/eau.gd")
const Vie := preload("res://scripts/vie.gd")
const Phares := preload("res://scripts/phares.gd")
const Lampes := preload("res://scripts/lampes.gd")
const Herbe := preload("res://scripts/herbe.gd")
const Plaques := preload("res://scripts/plaques.gd")
const Gare := preload("res://scripts/gare.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
## Façade du Grand Théâtre côté place du Ralliement (relevée sur le contour OpenStreetMap du bâtiment).
const PORTE_THEATRE := {"id": "theatre", "nom": "Grand Théâtre", "x": 287.0, "z": -54.1, "nx": 0.68, "nz": -0.74}
## Les deux boutiques (inventées) où trouver une arme, à une minute à pied du Ralliement. Portes
## choisies comme les autres commerces : mur droit, rue piétonne dégagée, loin du mobilier.
const PORTES_ARMES := [
	{"id": "commerce_jeux", "nom": "Jeux Les Dés Pipés", "type": "jeux", "x": 256.99, "z": -83.26, "nx": 0.72, "nz": 0.69},
	{"id": "commerce_mangas", "nom": "Mangas Au Sabre d'Encre", "type": "mangas", "x": 365.84, "z": -58.78, "nx": -0.73, "nz": -0.69},
]
## Le poste du guet (institution inventée), à l'ouest de la place du Ralliement.
const PORTE_GUET := {"id": "commerce_guet", "nom": "Poste du Guet", "type": "guet", "x": 282.83, "z": -110.38, "nx": 0.72, "nz": 0.69}
const Cinematique := preload("res://scripts/cinematique.gd")
const Histoire := preload("res://scripts/histoire.gd")
const Sons := preload("res://scripts/sons.gd")
## La couleur que prend tout ce qui est à l'ombre : bleue le jour, mauve au couchant, profonde la nuit.
const TEINTES_OMBRE: Array[Color] = [Color(0.66, 0.68, 0.90), Color(0.64, 0.53, 0.78), Color(0.58, 0.64, 0.95)]

var en_vr := false
var ville: Node3D
var secteurs: Node3D
var gare: Node3D
var soleil: DirectionalLight3D
var reglages: Dictionary
var env: Environment
var mat_ciel: ShaderMaterial
var mat_eau: ShaderMaterial
var halos: Node3D
var lampes: Lampes
var herbe: Herbe
var plaques: Plaques
var _lueurs: Array[Mesh] = []
var aide: CanvasLayer
var _dernier_retour := -100000
var tactile: CanvasLayer
var statues: Array = []
var voitures_garees: Array = []
var objets_ville: Dictionary = {}
var arbres: Array = []
var vegetation: Array = []
var porte_chateau: Array = []
var histoire: Node3D

## Ambiances : 0 jour, 1 heure dorée, 2 nuit. F3 pour changer,
## ou lancer avec `-- --ambiance=doree` (jour, doree, nuit).
const AMBIANCES := ["Jour", "Heure dorée", "Nuit"]
static var ambiance := -1


func _ready() -> void:
	get_tree().quit_on_go_back = false   # voir _retour
	_commandes()
	en_vr = _demarrer_vr()
	reglages = Qualite.reglages()
	print("Qualité : %s (rendu %s)" % [Qualite.NOMS[Qualite.actuel()], RenderingServer.get_current_rendering_method()])
	_environnement()
	var debut := Time.get_ticks_msec()
	var donnees := Constructeur.lire_donnees(DONNEES)
	var constructeur := Constructeur.new(reglages)
	donnees["entrees"] = PORTES_ARMES + [PORTE_GUET]
	ville = constructeur.construire(donnees)
	mat_eau = constructeur.mat_eau
	add_child(ville)
	# Les quartiers du sud, jusqu'à Mûrs-Érigné, se bâtissent autour du joueur à mesure qu'il avance.
	secteurs = Secteurs.new()
	secteurs.name = "Secteurs"
	add_child(secteurs)
	if secteurs.preparer(reglages, constructeur):
		secteurs.pose.connect(_quartier_pose)
		secteurs.retire.connect(_quartier_retire)
	var vie := Vie.new(reglages)
	vie.name = "Vie"
	add_child(vie)
	var depart: Array = donnees.get("depart", [0, 0])
	vie.centre_vie = Relief.au_sol(Vector3(depart[0], 0.0, depart[1]))
	vie.peupler(ville.get_meta("lignes", {}), ville.get_meta("reperes", []))
	if donnees.has("gare"):
		gare = Gare.new(reglages)
		ville.add_child(gare)
		gare.construire(donnees["gare"])
	print("Ville construite en %d ms" % (Time.get_ticks_msec() - debut))
	if int(reglages.get("lampes", 0)) > 0:
		lampes = Lampes.new()
		lampes.name = "Lampes"
		add_child(lampes)
		lampes.preparer(int(reglages["lampes"]))
	herbe = Herbe.new()
	herbe.name = "Herbe"
	add_child(herbe)
	herbe.preparer(float(reglages.get("herbe", 20.0)), float(reglages.get("herbe_maille", 1.1)))
	plaques = Plaques.new()
	plaques.name = "Plaques"
	add_child(plaques)
	plaques.preparer(constructeur.mat_objet)
	_halos(donnees.get("objets", {}).get("lampadaire", []))
	statues = donnees.get("objets", {}).get("statue", [])
	voitures_garees = donnees.get("objets", {}).get("voiture_garee", [])
	objets_ville = donnees.get("objets", {})
	arbres = donnees.get("arbres", [])
	vegetation = donnees.get("vegetation", [])
	porte_chateau = donnees.get("porte_chateau", [])
	if ambiance < 0:
		ambiance = 0
		for a in OS.get_cmdline_user_args():
			if a.begins_with("--ambiance="):
				ambiance = maxi(["jour", "doree", "nuit"].find(a.trim_prefix("--ambiance=").to_lower()), 0)
	_appliquer_ambiance()
	_placer_joueur()
	secteurs.joueur = get_node("Joueur")
	if lampes:
		lampes.joueur = get_node("Joueur")
	vie.joueur = get_node("Joueur")
	if gare:
		gare.joueur = vie.joueur
	var interieurs := Interieurs.new()
	interieurs.name = "Interieurs"
	add_child(interieurs)
	# La porte du Grand Théâtre (salle inventée), sur la façade qui donne sur le Ralliement,
	# et les deux boutiques d'armes de collection.
	var portes_interieurs: Array = (donnees.get("interieurs", []) as Array).duplicate()
	portes_interieurs.append(PORTE_THEATRE)
	portes_interieurs.append_array(PORTES_ARMES)
	portes_interieurs.append(PORTE_GUET)
	interieurs.preparer(self, get_node("Joueur"), portes_interieurs)
	# Musique, ambiances et bruitages (fabriqués par programme, libres de droits).
	var sons := Sons.new()
	sons.name = "Sons"
	add_child(sons)
	sons.preparer(self, get_node("Joueur"))
	if tactile:
		tactile.son_demande.connect(sons.basculer_son)
	# L'histoire (quêtes, dialogues, journal) et sa cinématique d'ouverture. Pas encore en VR :
	# les dialogues s'affichent sur l'écran, que le casque ne montre pas.
	if en_vr or Histoire.desactive:
		if not en_vr and Cinematique.voulue():
			_cinematique(interieurs)
		return
	if OS.get_cmdline_user_args().has("--nouvelle-partie"):
		Histoire.effacer_sauvegarde()
	if Cinematique.voulue() and not Histoire.sauvegarde_a("intro_vue"):
		_cinematique(interieurs)
	histoire = Histoire.new()
	histoire.name = "Histoire"
	add_child(histoire)
	histoire.preparer(self, get_node("Joueur"), interieurs)


func _cinematique(interieurs: Node3D) -> void:
	var cine := Cinematique.new()
	cine.name = "Cinematique"
	add_child(cine)
	cine.lancer(self, get_node("Joueur"), interieurs)


## Ce que le téléphone nous dit : Retour, départ vers une autre application, fermeture.
func _notification(quoi: int) -> void:
	match quoi:
		NOTIFICATION_WM_GO_BACK_REQUEST:
			_retour()
		NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_CLOSE_REQUEST:
			if histoire:
				histoire.sauvegarder()   # Android peut fermer le jeu sans prévenir davantage
		NOTIFICATION_APPLICATION_FOCUS_OUT:
			if tactile:
				tactile.relacher()


## Le bouton Retour d'Android passe la cinématique ou referme ce qui est ouvert ; sinon, il faut
## deux appuis pour quitter (Godot quittait au premier, en pleine partie).
func _retour() -> void:
	if has_node("Cinematique"):
		get_node("Cinematique").terminer()
		return
	if (histoire and histoire.fermer_panneau()) or (tactile and tactile.fermer_menu()):
		return
	if Time.get_ticks_msec() - _dernier_retour < 2500:
		if histoire:
			histoire.sauvegarder()
		get_tree().quit()
		return
	_dernier_retour = Time.get_ticks_msec()
	if histoire:
		histoire.annoncer("Encore une fois Retour pour quitter. La partie est sauvegardée.", 2.4)


func ambiance_suivante() -> void:
	ambiance = (ambiance + 1) % AMBIANCES.size()
	_appliquer_ambiance()


## Règle le soleil (ou la lune), le ciel, la brume et l'éclairage des fenêtres.
func _appliquer_ambiance() -> void:
	var fp := RenderingServer.get_current_rendering_method() == "forward_plus"
	var nuit := 0.0
	match ambiance:
		1:
			nuit = 0.25
			soleil.rotation_degrees = Vector3(-15, -62, 0)
			soleil.light_color = Color(1.0, 0.72, 0.45)
			soleil.light_energy = 1.0 if fp else 0.78
			env.ambient_light_color = Color(0.86, 0.70, 0.74)
			env.ambient_light_energy = 0.36 if fp else 0.26
			env.fog_light_color = Color(1.0, 0.80, 0.64)
			env.fog_density = 0.0011
			_ciel(Color(0.24, 0.36, 0.74), Color(1.0, 0.72, 0.45), Color(0.85, 0.66, 0.56), Color(1.0, 0.86, 0.70), Color(0.80, 0.56, 0.64), 0.0, Color(1.0, 0.85, 0.6))
		2:
			nuit = 1.0
			soleil.rotation_degrees = Vector3(-52, 40, 0)
			soleil.light_color = Color(0.55, 0.65, 1.0)
			soleil.light_energy = 0.34 if fp else 0.27
			env.ambient_light_color = Color(0.30, 0.36, 0.64)
			env.ambient_light_energy = 0.55 if fp else 0.42
			env.fog_light_color = Color(0.10, 0.13, 0.27)
			env.fog_density = 0.0009
			_ciel(Color(0.02, 0.04, 0.12), Color(0.10, 0.15, 0.32), Color(0.05, 0.06, 0.12), Color(0.24, 0.29, 0.48), Color(0.08, 0.11, 0.24), 1.0, Color(0.95, 0.97, 1.0))
		_:
			soleil.rotation_degrees = Vector3(-48, -35, 0)
			soleil.light_color = Color(1.0, 0.97, 0.9)
			soleil.light_energy = 0.95 if fp else 0.72
			env.ambient_light_color = Color(0.78, 0.82, 0.95)
			env.ambient_light_energy = 0.3 if fp else 0.2
			env.fog_light_color = Color(0.76, 0.86, 0.97)
			env.fog_density = 0.0007
			_ciel(Color(0.20, 0.47, 0.92), Color(0.70, 0.86, 0.98), Color(0.78, 0.84, 0.90), Color(1, 1, 1), Color(0.74, 0.80, 0.94), 0.0, Color(1.0, 0.95, 0.85))
	env.volumetric_fog_albedo = env.fog_light_color.lightened(0.2)
	if env.glow_enabled:
		env.glow_intensity = lerpf(0.35, 0.9, nuit)
		env.glow_hdr_threshold = lerpf(1.05, 0.9, nuit)
	RenderingServer.global_shader_parameter_set("nuit", nuit)
	Eau.regler(mat_eau, ambiance, soleil)
	preload("res://scripts/personnage.gd").eclairer_realistes(nuit)
	RenderingServer.global_shader_parameter_set("teinte_ombre", TEINTES_OMBRE[clampi(ambiance, 0, 2)])
	if halos:
		halos.visible = nuit > 0.0
	if lampes:
		lampes.allumees = nuit > 0.5
	Phares.regler(get_tree(), nuit > 0.0)


func _ciel(haut: Color, horizon: Color, bas: Color, clair: Color, ombre: Color, etoiles: float, astre: Color) -> void:
	mat_ciel.set_shader_parameter("haut", haut)
	mat_ciel.set_shader_parameter("horizon", horizon)
	mat_ciel.set_shader_parameter("bas", bas)
	mat_ciel.set_shader_parameter("nuage_clair", clair)
	mat_ciel.set_shader_parameter("nuage_ombre", ombre)
	mat_ciel.set_shader_parameter("etoiles", etoiles)
	mat_ciel.set_shader_parameter("couleur_astre", astre)


## Un quartier du sud vient d'être bâti autour du joueur : ses lampadaires, et ce qu'on y touche.
func _quartier_pose(case: Vector2i, d: Dictionary) -> void:
	_halos((d.get("objets", {}) as Dictionary).get("lampadaire", []), "Halos_%d_%d" % [case.x, case.y])
	(get_node("Vie") as Vie).ranger_quartier(case, d)
	if histoire:
		histoire.ranger_quartier(case, d)


func _quartier_retire(case: Vector2i, _d: Dictionary) -> void:
	var h := halos.get_node_or_null("Halos_%d_%d" % [case.x, case.y]) if halos else null
	if h:
		h.queue_free()
	if lampes:
		lampes.retirer("Halos_%d_%d" % [case.x, case.y])
	(get_node("Vie") as Vie).oublier_quartier(case)
	if histoire:
		histoire.oublier_quartier(case)


## Vrai dans les quartiers du sud, bâtis à mesure (scripts/secteurs.gd).
func dans_le_sud(p: Vector3) -> bool:
	return Relief.dehors(p) and (secteurs.table["carres"] as Dictionary).has("%d_%d" % [secteurs.case_de(p).x, secteurs.case_de(p).y]) if secteurs and not secteurs.table.is_empty() else false


func _batir_un_lieu(p: Vector3) -> bool:
	if secteurs.pret(p, 120.0):
		return false
	secteurs.batir(p, 120.0)
	return true


## Le joueur vient d'arriver d'un coup quelque part (taxi, somme à bord, partie reprise) : le quartier se
## bâtit sans attendre et la rue se peuple. À appeler pendant un écran noir.
func arriver() -> void:
	var p := (get_node("Joueur") as Node3D).global_position
	if Relief.dehors(p):
		secteurs.batir(p, minf(secteurs.portee, 170.0))
		(get_node("Vie") as Vie).repeupler()


## Halos des lampadaires : une flaque de lumière au sol et une lueur autour de chaque lanterne.
func _halos(lampadaires: Array, nom := "Centre") -> void:
	if lampadaires.is_empty():
		return
	if halos == null:
		halos = Node3D.new()
		halos.name = "Halos"
		halos.visible = ambiance == 2 or ambiance == 1
		add_child(halos)
		var shader_halo := preload("res://shaders/halo.gdshader")
		for sorte in 2:
			var mat := ShaderMaterial.new()
			mat.shader = shader_halo
			mat.set_shader_parameter("face_camera", sorte == 1)
			mat.set_shader_parameter("force", 0.42 if sorte == 0 else 0.9)
			var mesh: Mesh
			if sorte == 0:
				var plan := PlaneMesh.new()
				plan.size = Vector2(11, 11)
				mesh = plan
			else:
				var carre := QuadMesh.new()
				carre.size = Vector2(1.7, 1.7)
				mesh = carre
			mesh.surface_set_material(0, mat)
			_lueurs.append(mesh)
	var groupe := Node3D.new()
	groupe.name = nom
	halos.add_child(groupe)
	# Un lot par carré de 240 m : seuls ceux qu'on regarde sont dessinés.
	var carres := {}
	var tetes := PackedVector3Array()
	for l in lampadaires:
		var tete := Basis(Vector3.UP, float(l[2])) * Vector3(0.7, 0.0, 0.0)
		var p := Vector3(l[0], Relief.hauteur(l[0], l[1]) + 3.5, l[1]) + tete
		tetes.append(p)
		var cle := Vector2i(floori(p.x / 240.0), floori(p.z / 240.0))
		if not carres.has(cle):
			carres[cle] = [[] as Array[Transform3D], [] as Array[Transform3D]]
		# La flaque se couche sur la rue.
		carres[cle][0].append(Transform3D(Relief.assiette(Basis(), p.x, p.z, 4.0), Vector3(p.x, Relief.hauteur(p.x, p.z) + 0.18, p.z)))
		carres[cle][1].append(Transform3D(Basis(), p))
	for cle in carres:
		for sorte in 2:
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = Constructeur.Mobilier.lot(_lueurs[sorte], carres[cle][sorte], [] as Array[Color])
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mmi.visibility_range_end = 420.0 if sorte == 0 else 900.0
			groupe.add_child(mmi)
	if lampes:
		lampes.ajouter(nom, tetes)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F2 and not en_vr:
		Qualite.changer()
		get_tree().reload_current_scene()
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F3:
		ambiance_suivante()


## Touches définies par position physique : ZQSD sur AZERTY = WASD sur QWERTY.
func _commandes() -> void:
	var touches := {
		&"avant": [KEY_W, KEY_UP], &"arriere": [KEY_S, KEY_DOWN],
		&"gauche": [KEY_A, KEY_LEFT], &"droite": [KEY_D, KEY_RIGHT],
		&"sauter": [KEY_SPACE], &"courir": [KEY_SHIFT], &"descendre": [KEY_C, KEY_CTRL],
		&"interagir": [KEY_E], &"journal": [KEY_J],
		&"garde": [KEY_R], &"frapper": [], &"parer": [],
	}
	for action in touches:
		if not InputMap.has_action(action):
			InputMap.add_action(action, 0.2)
		for k in touches[action]:
			var e := InputEventKey.new()
			e.physical_keycode = k
			InputMap.action_add_event(action, e)
	var axes := {
		&"gauche": [JOY_AXIS_LEFT_X, -1.0], &"droite": [JOY_AXIS_LEFT_X, 1.0],
		&"avant": [JOY_AXIS_LEFT_Y, -1.0], &"arriere": [JOY_AXIS_LEFT_Y, 1.0],
		&"regard_gauche": [JOY_AXIS_RIGHT_X, -1.0], &"regard_droite": [JOY_AXIS_RIGHT_X, 1.0],
		&"regard_haut": [JOY_AXIS_RIGHT_Y, -1.0], &"regard_bas": [JOY_AXIS_RIGHT_Y, 1.0],
	}
	for action in axes:
		if not InputMap.has_action(action):
			InputMap.add_action(action, 0.2)
		var m := InputEventJoypadMotion.new()
		m.axis = axes[action][0]
		m.axis_value = axes[action][1]
		InputMap.action_add_event(action, m)
	# Le combat : la souris (clic gauche, clic droit) ou les gâchettes de la manette.
	for c in [[&"frapper", MOUSE_BUTTON_LEFT, JOY_AXIS_TRIGGER_RIGHT], [&"parer", MOUSE_BUTTON_RIGHT, JOY_AXIS_TRIGGER_LEFT]]:
		var clic := InputEventMouseButton.new()
		clic.button_index = c[1]
		InputMap.action_add_event(c[0], clic)
		var gachette := InputEventJoypadMotion.new()
		gachette.axis = c[2]
		gachette.axis_value = 1.0
		InputMap.action_add_event(c[0], gachette)
	var boutons := {&"garde": JOY_BUTTON_DPAD_UP, &"sauter": JOY_BUTTON_A, &"courir": JOY_BUTTON_LEFT_STICK, &"descendre": JOY_BUTTON_B,
		&"interagir": JOY_BUTTON_X, &"journal": JOY_BUTTON_BACK}
	for action in boutons:
		var b := InputEventJoypadButton.new()
		b.button_index = boutons[action]
		InputMap.action_add_event(action, b)


func _demarrer_vr() -> bool:
	print("Version VR : %s, OpenXR dans les réglages : %s" % [OS.has_feature("vr"), ProjectSettings.get_setting("xr/openxr/enabled")])
	# Version VR exportée, ou lancement de test avec « --xr-mode on -- --vr ».
	if not OS.has_feature("vr") and not OS.get_cmdline_user_args().has("--vr"):
		return false
	var xr := XRServer.find_interface("OpenXR")
	if xr and xr.is_initialized():
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		get_viewport().use_xr = true
		return true
	push_warning("OpenXR indisponible : démarrage en mode écran.")
	return false


var we_attributs: CameraAttributesPractical = null


func _environnement() -> void:
	var ciel := Sky.new()
	mat_ciel = ShaderMaterial.new()
	mat_ciel.shader = preload("res://shaders/ciel.gdshader")
	mat_ciel.set_shader_parameter("nuages", preload("res://textures/nuages.png"))
	ciel.sky_material = mat_ciel
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = ciel
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.78, 0.82, 0.95)
	env.ambient_light_energy = 0.3 if RenderingServer.get_current_rendering_method() == "forward_plus" else 0.2
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.fog_enabled = true
	env.fog_light_color = Color(0.76, 0.86, 0.97)
	env.fog_density = 0.0007
	env.fog_sky_affect = 0.0
	var forward_plus := RenderingServer.get_current_rendering_method() == "forward_plus"
	if reglages.get("lueur", false):
		env.glow_enabled = true
		env.glow_intensity = 0.35
		env.glow_bloom = 0.04
		env.glow_hdr_threshold = 1.05
	if forward_plus and reglages.get("ssao", false):
		env.ssao_enabled = true
		env.ssao_radius = 1.6
		env.ssao_intensity = 1.6
		env.ssao_light_affect = 0.15
	if forward_plus and reglages.get("brume_volumetrique", false):
		env.volumetric_fog_enabled = true
		env.volumetric_fog_density = 0.0003
		env.volumetric_fog_albedo = Color(0.85, 0.9, 1.0)
		env.volumetric_fog_length = 400.0
		env.volumetric_fog_sky_affect = 0.0
	env.adjustment_enabled = true
	# Sur PC, couleurs plus franches : sans cela l'image Forward+ paraît délavée au soleil.
	var vif := RenderingServer.get_current_rendering_method() == "forward_plus"
	env.adjustment_saturation = 1.3 if vif else 1.12
	env.adjustment_contrast = 1.1 if vif else 1.04
	get_viewport().msaa_3d = reglages.get("msaa", Viewport.MSAA_2X)
	# Anticrénelage de l'image (SMAA) en plus du MSAA : il lisse aussi les détails dessinés par
	# le shader (joints, cadres de fenêtres, contours), que le MSAA ne touche pas.
	if reglages.get("smaa", false) and RenderingServer.get_current_rendering_method() != "gl_compatibility":
		get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA
	# Lumière qui rebondit (le soleil sur un mur clair éclaire un peu la rue).
	if forward_plus and reglages.get("ssil", false):
		env.ssil_enabled = true
		env.ssil_radius = 6.0
		env.ssil_intensity = 0.9
	# Lointain légèrement flou, comme les décors peints des films d'animation.
	if forward_plus and reglages.get("flou_lointain", false):
		var cam_attr := CameraAttributesPractical.new()
		cam_attr.dof_blur_far_enabled = true
		cam_attr.dof_blur_far_distance = 260.0
		cam_attr.dof_blur_far_transition = 200.0
		cam_attr.dof_blur_amount = 0.05
		we_attributs = cam_attr
	RenderingServer.directional_shadow_atlas_set_size(int(reglages.get("taille_ombres", 2048)), true)
	var we := WorldEnvironment.new()
	we.environment = env
	we.camera_attributes = we_attributs
	add_child(we)
	soleil = DirectionalLight3D.new()
	soleil.rotation_degrees = Vector3(-48, -35, 0)
	soleil.light_color = Color(1.0, 0.97, 0.9)
	soleil.light_energy = 0.95 if RenderingServer.get_current_rendering_method() == "forward_plus" else 0.72
	soleil.shadow_enabled = reglages.get("ombres", true)
	match Qualite.actuel():
		Qualite.ULTRA:
			RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
			soleil.directional_shadow_max_distance = 450.0
			soleil.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
			soleil.shadow_blur = 1.5
		Qualite.HAUTE:
			soleil.directional_shadow_max_distance = 260.0
			soleil.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		_:
			soleil.directional_shadow_max_distance = 140.0
			soleil.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	add_child(soleil)


func _placer_joueur() -> void:
	var depart: Array = ville.get_meta("depart", [0, 0])
	var reperes: Array = ville.get_meta("reperes", [])
	var j: CharacterBody3D
	if en_vr:
		j = JoueurVR.new()
	else:
		j = Joueur.new()
	j.name = "Joueur"
	j.reperes = reperes
	j.batir = _batir_un_lieu
	add_child(j)
	j.global_position = Relief.au_sol(Vector3(depart[0], 0.0, depart[1]), 0.1)
	if not en_vr and Tactile.actif():
		var t := Tactile.new()
		add_child(t)
		tactile = t
		j.tactile = t
		t.camera_libre_demandee.connect(j.basculer_camera_libre)
		t.lieu_suivant_demande.connect(j.lieu_suivant)
		t.ambiance_demandee.connect(ambiance_suivante)
	if not en_vr:
		_aide()


func _aide() -> void:
	var c := CanvasLayer.new()
	var l := Label.new()
	l.position = Vector2(16, 12)
	l.add_theme_font_size_override("font_size", 18)
	l.add_theme_color_override("font_outline_color", Color(0.15, 0.1, 0.25))
	l.add_theme_constant_override("outline_size", 6)
	if OS.has_feature("mobile"):
		l.text = "Angers - centre-ville\nGauche : marcher   Droite : regarder"
	else:
		var lieux := ""
		var reperes: Array = ville.get_meta("reperes", [])
		for i in mini(reperes.size(), 9):
			lieux += "\n  %d : %s" % [i + 1, reperes[i][0]]
		l.text = "Angers - centre-ville, version %s   (qualité %s, F2 pour changer)\nZQSD : marcher   Maj : courir   Espace : sauter, ou grimper devant un mur\nE : parler, examiner   J : journal   Souris : regarder   F : caméra libre   F3 : jour / soir / nuit   Échap : souris\nR : se battre   Clic gauche : frapper   Clic droit : parer   G : tendre la main, ou lever l'impôt poings levés\nTram, bus, taxis : E à l'arrêt pour les horaires et les tickets, E à la porte pour monter, E à bord pour descendre" % [ProjectSettings.get_setting("application/config/version", "?"), Qualite.NOMS[Qualite.actuel()]] + lieux
	c.add_child(l)
	add_child(c)
	aide = c
	var credits := Label.new()
	credits.text = "Données © contributeurs OpenStreetMap (ODbL)   Relief : IGN, RGE ALTI   Voix de synthèse : Piper et Supertonic"
	credits.add_theme_font_size_override("font_size", 14)
	credits.anchor_top = 1.0
	credits.anchor_bottom = 1.0
	credits.offset_top = -26
	credits.offset_left = 12
	c.add_child(credits)
