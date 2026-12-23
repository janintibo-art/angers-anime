extends SubViewportContainer
## Le roi en pied, dans un petit monde à lui : on le fait tourner du doigt, et il montre ce qu'il porte.

const Perso := preload("res://scripts/personnage.gd")
const GardeRobe := preload("res://scripts/garde_robe.gd")
const Tas := preload("res://scripts/maillage.gd")

var roi: Node3D
var _vue: SubViewport
var _tourne: Node3D
var _camera: Camera3D
var _vers := 0.3
var _tenu := false
var _elan := 0.0


func _init() -> void:
	stretch = true
	mouse_default_cursor_shape = Control.CURSOR_DRAG
	_vue = SubViewport.new()
	_vue.own_world_3d = true
	_vue.transparent_bg = true
	_vue.msaa_3d = Viewport.MSAA_4X
	_vue.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	add_child(_vue)
	var ciel := WorldEnvironment.new()
	ciel.environment = Environment.new()
	ciel.environment.background_mode = Environment.BG_CLEAR_COLOR
	ciel.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	ciel.environment.ambient_light_color = Color(0.95, 0.90, 0.84)
	ciel.environment.ambient_light_energy = 0.55
	_vue.add_child(ciel)
	var soleil := DirectionalLight3D.new()
	soleil.rotation_degrees = Vector3(-34, 146, 0)
	soleil.light_color = Color(1.0, 0.95, 0.86)
	soleil.light_energy = 1.15
	_vue.add_child(soleil)
	_camera = Camera3D.new()
	_camera.fov = 22.0
	_vue.add_child(_camera)
	_camera.look_at_from_position(Vector3(0, 1.25, -5.75), Vector3(0, 0.95, 0))
	_tourne = Node3D.new()
	_vue.add_child(_tourne)
	# Un socle de bois tourné : le roi pose, qu'on le regarde.
	var t := Tas.new()
	for e in [[0.50, -0.16, 0.10, 0x4A3226], [0.44, -0.06, 0.06, 0xC9A860]]:
		t.boule(Vector3(0, e[1], 0), Vector3(e[0], e[2], e[0]), Tas.couleur(e[3]), 36, 1, true)
	var socle := MeshInstance3D.new()
	socle.mesh = t.maillage(false)
	socle.material_override = ShaderMaterial.new()
	(socle.material_override as ShaderMaterial).shader = preload("res://shaders/toon_objet.gdshader")
	(socle.material_override as ShaderMaterial).set_shader_parameter("couleurs_de_blender", true)
	_vue.add_child(socle)
	roi = Perso.creer("roi_rene")
	if roi:
		_tourne.add_child(roi)
		Perso.jouer(roi, "repos", 0.0)


## Livre refermé, l'image de la vue rend sa mémoire ; rouvert, elle reprend sa taille.
func ranger() -> void:
	stretch = false
	_vue.size = Vector2i(2, 2)


func deplier() -> void:
	stretch = true


func habiller(articles: Array) -> void:
	GardeRobe.habiller(roi, articles)


## Un geste, une fois ; il revient ensuite à sa pose.
func geste(nom: String) -> void:
	var a := Perso.lecteur(roi) if roi else null
	if a and a.has_animation(nom):
		Perso.jouer(roi, nom)
		a.clear_queue()
		a.queue("repos")


## Se tourne pour montrer sa face, ou son dos.
func tourner_vers(angle: float) -> void:
	_vers = angle
	_elan = 0.0


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	if not _tenu:
		_vers += _elan * delta
		_elan *= exp(-delta * 3.0)
	_tourne.rotation.y = lerp_angle(_tourne.rotation.y, _vers, 1.0 - exp(-delta * 10.0))


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_tenu = e.pressed
	elif e is InputEventScreenTouch:
		_tenu = e.pressed
	elif (e is InputEventMouseMotion and _tenu) or e is InputEventScreenDrag:
		_vers += e.relative.x * 0.012
		_elan = e.relative.x * 0.35
	else:
		return
	accept_event()
