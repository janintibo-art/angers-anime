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
const Vie := preload("res://scripts/vie.gd")

var en_vr := false
var ville: Node3D
var soleil: DirectionalLight3D
var reglages: Dictionary


func _ready() -> void:
	_commandes()
	en_vr = _demarrer_vr()
	reglages = Qualite.reglages()
	print("Qualité : %s (rendu %s)" % [Qualite.NOMS[Qualite.actuel()], RenderingServer.get_current_rendering_method()])
	_environnement()
	var debut := Time.get_ticks_msec()
	var donnees := Constructeur.lire_donnees(DONNEES)
	ville = Constructeur.new(reglages).construire(donnees)
	add_child(ville)
	var vie := Vie.new(reglages)
	add_child(vie)
	vie.peupler(ville.get_meta("lignes", {}), ville.get_meta("reperes", []))
	print("Ville construite en %d ms" % (Time.get_ticks_msec() - debut))
	_placer_joueur()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F2 and not en_vr:
		Qualite.changer()
		get_tree().reload_current_scene()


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
		env.volumetric_fog_density = 0.0006
		env.volumetric_fog_albedo = Color(0.85, 0.9, 1.0)
		env.volumetric_fog_length = 400.0
		env.volumetric_fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.12
	env.adjustment_contrast = 1.04
	get_viewport().msaa_3d = reglages.get("msaa", Viewport.MSAA_2X)
	RenderingServer.directional_shadow_atlas_set_size(int(reglages.get("taille_ombres", 2048)), true)
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	soleil = DirectionalLight3D.new()
	soleil.rotation_degrees = Vector3(-48, -35, 0)
	soleil.light_color = Color(1.0, 0.97, 0.9)
	soleil.light_energy = 0.95 if RenderingServer.get_current_rendering_method() == "forward_plus" else 0.72
	soleil.shadow_enabled = reglages.get("ombres", true)
	match Qualite.actuel():
		Qualite.ULTRA:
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
		l.text = "Angers - centre-ville   (qualité %s, F2 pour changer)\nZQSD : marcher   Maj : courir   Espace : sauter\nSouris : regarder   F : caméra libre   Échap : souris" % Qualite.NOMS[Qualite.actuel()] + lieux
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
