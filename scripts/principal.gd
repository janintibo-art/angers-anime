extends Node3D
## Scène principale : ciel, soleil, ville d'Angers et joueur.
## La version VR (étiquette d'export « vr ») démarre OpenXR,
## les autres versions utilisent le personnage de test.

const DONNEES := "res://donnees/angers_centre.json"
const Constructeur := preload("res://scripts/constructeur_ville.gd")
const Joueur := preload("res://scripts/joueur.gd")
const JoueurVR := preload("res://scripts/joueur_vr.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")

var en_vr := false
var ville: Node3D
var soleil: DirectionalLight3D


func _ready() -> void:
	_commandes()
	en_vr = _demarrer_vr()
	_environnement()
	var debut := Time.get_ticks_msec()
	var donnees := Constructeur.lire_donnees(DONNEES)
	ville = Constructeur.new().construire(donnees)
	add_child(ville)
	print("Ville construite en %d ms" % (Time.get_ticks_msec() - debut))
	_placer_joueur()


## Touches définies par position physique : ZQSD sur AZERTY = WASD sur QWERTY.
func _commandes() -> void:
	var touches := {
		&"avant": [KEY_W, KEY_UP], &"arriere": [KEY_S, KEY_DOWN],
		&"gauche": [KEY_A, KEY_LEFT], &"droite": [KEY_D, KEY_RIGHT],
		&"sauter": [KEY_SPACE], &"courir": [KEY_SHIFT], &"descendre": [KEY_C, KEY_CTRL],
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
	var boutons := {&"sauter": JOY_BUTTON_A, &"courir": JOY_BUTTON_LEFT_STICK, &"descendre": JOY_BUTTON_B}
	for action in boutons:
		var b := InputEventJoypadButton.new()
		b.button_index = boutons[action]
		InputMap.action_add_event(action, b)


func _demarrer_vr() -> bool:
	print("Version VR : %s, OpenXR dans les réglages : %s" % [OS.has_feature("vr"), ProjectSettings.get_setting("xr/openxr/enabled")])
	if not OS.has_feature("vr"):
		return false
	var xr := XRServer.find_interface("OpenXR")
	if xr and xr.is_initialized():
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		get_viewport().use_xr = true
		return true
	push_warning("OpenXR indisponible : démarrage en mode écran.")
	return false


func _environnement() -> void:
	var ciel := Sky.new()
	var mat_ciel := ShaderMaterial.new()
	mat_ciel.shader = preload("res://shaders/ciel.gdshader")
	ciel.sky_material = mat_ciel
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = ciel
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.78, 0.82, 0.95)
	env.ambient_light_energy = 0.2
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.fog_enabled = true
	env.fog_light_color = Color(0.76, 0.86, 0.97)
	env.fog_density = 0.0011
	env.fog_sky_affect = 0.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	soleil = DirectionalLight3D.new()
	soleil.rotation_degrees = Vector3(-48, -35, 0)
	soleil.light_color = Color(1.0, 0.97, 0.9)
	soleil.light_energy = 0.72
	var ombres := not (en_vr and OS.has_feature("android"))
	soleil.shadow_enabled = ombres
	soleil.directional_shadow_max_distance = 220.0
	soleil.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL if OS.has_feature("mobile") else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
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
	add_child(j)
	j.global_position = Vector3(depart[0], 0.2, depart[1])
	if not en_vr and (OS.has_feature("mobile") or DisplayServer.is_touchscreen_available()):
		var t := Tactile.new()
		add_child(t)
		j.tactile = t
		t.camera_libre_demandee.connect(j.basculer_camera_libre)
		t.lieu_suivant_demande.connect(j.lieu_suivant)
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
		l.text = "Angers - centre-ville\nZQSD : marcher   Maj : courir   Espace : sauter\nSouris : regarder   F : caméra libre   Échap : souris" + lieux
	c.add_child(l)
	add_child(c)
	var credits := Label.new()
	credits.text = "Données © contributeurs OpenStreetMap (ODbL)"
	credits.add_theme_font_size_override("font_size", 14)
	credits.anchor_top = 1.0
	credits.anchor_bottom = 1.0
	credits.offset_top = -26
	credits.offset_left = 12
	c.add_child(credits)
