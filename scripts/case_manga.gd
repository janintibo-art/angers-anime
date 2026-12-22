extends CanvasLayer
## Un gag, une case : le temps d'une réplique, une case de manga se pose de travers dans un coin de l'image, avec le
## visage de celui qui parle et son cri en grosses lettres. Les répliques concernées portent « case » dans
## donnees/histoire.json. Jamais en VR ; on peut s'en passer dans les réglages (page Confort). Rien n'attend la case :
## on lit, on avance, elle s'en va.

const Perso := preload("res://scripts/personnage.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Sons := preload("res://scripts/sons.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Effets := preload("res://scripts/effets.gd")
const TENUE := 1.7
## L'humeur donne la couleur de la case.
const TEINTES := {"colere": Color("f0705c"), "surprise": Color("7cc4ee"), "joie": Color("f7cd5c"), "malice": Color("b48ae0"), "peur": Color("8fa6d8")}

var _planche: Control
var _case: ColorRect
var _vue: SubViewport
var _modele: Node3D
var _camera: Camera3D
var _mot: Label
var _marche: Tween


func _ready() -> void:
	layer = 29                   # sous la bulle, qui reste lisible
	visible = false


## `fiche` : le nom du modèle de celui qui parle.
func montrer(fiche: String, mot: String, humeur: String, geste: String) -> void:
	if not Qualite.option("cases") or not Perso.existe(fiche):
		return
	if _planche == null:
		_batir()
	if _modele:
		_modele.queue_free()
	_modele = Perso.creer(fiche)
	_vue.add_child(_modele)
	Perso.expression(_modele, humeur, 0.0)
	var anim := Perso.lecteur(_modele)
	if anim and anim.has_animation(geste):
		anim.play(geste)
		anim.advance(minf(anim.get_animation(geste).length * 0.45, 0.8))
	_cadrer()
	var mat := _case.material as ShaderMaterial
	mat.set_shader_parameter("teinte", TEINTES.get(humeur, Color("f7cd5c")))
	mat.set_shader_parameter("graine", float(hash(mot) % 97))
	_mot.text = mot
	_placer()
	visible = true
	Sons.jouer("case_manga", -5.0)
	if _marche:
		_marche.kill()
	_marche = create_tween()
	_planche.modulate.a = 0.0
	if Qualite.option("effets"):
		_planche.scale = Vector2.ONE * 1.35
		_mot.scale = Vector2.ONE * 0.3
		_marche.tween_property(_planche, "modulate:a", 1.0, 0.10)
		_marche.parallel().tween_property(_planche, "scale", Vector2.ONE, 0.15).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		_marche.tween_property(_mot, "scale", Vector2.ONE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	else:
		_planche.scale = Vector2.ONE
		_mot.scale = Vector2.ONE
		_marche.tween_property(_planche, "modulate:a", 1.0, 0.25)
	_marche.tween_interval(TENUE)
	_marche.tween_property(_planche, "modulate:a", 0.0, 0.18)
	_marche.tween_callback(fermer)


func fermer() -> void:
	visible = false
	if _marche:
		_marche.kill()
	if _modele:
		_modele.queue_free()
		_modele = null


## En haut à droite, à l'écart de la bulle et de celui qui parle.
func _placer() -> void:
	var ecran := get_viewport().get_visible_rect().size
	var taille := Vector2(minf(ecran.x * 0.40, 620.0), minf(ecran.y * 0.50, 360.0))
	_planche.size = taille
	_planche.pivot_offset = taille * 0.5
	_planche.position = Vector2(ecran.x * 0.965 - taille.x, ecran.y * 0.06)
	_planche.rotation = -0.045
	(_case.material as ShaderMaterial).set_shader_parameter("taille", taille)
	_vue.size = Vector2i(taille)
	var corps := clampf(taille.x * 0.86 / maxf(_mot.text.length() * 0.52, 3.0), 38.0, 96.0)
	_mot.add_theme_font_size_override("font_size", int(corps))
	_mot.reset_size()
	_mot.pivot_offset = _mot.size * 0.5
	_mot.position = Vector2(taille.x * 0.97 - _mot.size.x, taille.y * 0.90 - _mot.size.y)
	_mot.rotation = -0.06


## Le visage et les épaules, d'un peu plus bas, comme on dessine quelqu'un qui s'emporte.
func _cadrer() -> void:
	var h := Effets.hauteur(_modele)
	var visage := h * (0.84 if h > 0.9 else 0.62)
	var loin := maxf(h * 0.86, 0.62)
	_camera.look_at_from_position(Vector3(loin * 0.34, visage - h * 0.10, -loin * 1.05), Vector3(-h * 0.11, visage - h * 0.055, 0.0))
	_camera.rotate_object_local(Vector3.BACK, 0.07)


func _batir() -> void:
	_vue = SubViewport.new()
	_vue.own_world_3d = true
	_vue.transparent_bg = true
	_vue.msaa_3d = Viewport.MSAA_4X
	_vue.render_target_update_mode = SubViewport.UPDATE_WHEN_PARENT_VISIBLE
	var ciel := WorldEnvironment.new()
	ciel.environment = Environment.new()
	ciel.environment.background_mode = Environment.BG_COLOR
	ciel.environment.background_color = Color(0, 0, 0, 0)
	ciel.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	ciel.environment.ambient_light_color = Color(0.80, 0.80, 0.90)
	ciel.environment.ambient_light_energy = 0.8
	_vue.add_child(ciel)
	var soleil := DirectionalLight3D.new()
	soleil.rotation_degrees = Vector3(-36, 150, 0)
	_vue.add_child(soleil)
	_camera = Camera3D.new()
	_camera.fov = 34.0
	_vue.add_child(_camera)
	_camera.make_current()
	_planche = Control.new()
	_planche.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_planche)
	_planche.add_child(_vue)
	_case = ColorRect.new()
	_case.set_anchors_preset(Control.PRESET_FULL_RECT)
	_case.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/case_manga.gdshader")
	mat.set_shader_parameter("portrait", _vue.get_texture())
	_case.material = mat
	_planche.add_child(_case)
	_mot = Label.new()
	Apparence.en_titre(_mot, 80, Color("fff3c4"))
	_mot.add_theme_color_override("font_outline_color", Color("2a1631"))
	_mot.add_theme_constant_override("outline_size", 26)
	_mot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_planche.add_child(_mot)
