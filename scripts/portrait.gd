extends PanelContainer
## Le portrait de qui parle au roi dans un véhicule, où la caméra ne peut pas le montrer : son modèle,
## qui respire devant une vitre, dans un cadre posé sur la boîte de dialogue (dialogue.gd).

const Perso := preload("res://scripts/personnage.gd")
const Tas := preload("res://scripts/maillage.gd")
const Apparence := preload("res://scripts/apparence.gd")
const COTE := 270.0

var _qui := ""
var _vue: SubViewport
var _modele: Node3D
var _barre: MeshInstance3D       # celle où l'on se tient debout : il n'y en a pas dans un taxi


func _ready() -> void:
	visible = false
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(COTE, COTE)
	size = custom_minimum_size
	add_theme_stylebox_override("panel", Apparence.cartouche(Vector2(13, 13)))


## Montre ce personnage (nom de son modèle), ou cache le cadre si le nom est vide.
func montrer(modele: String) -> void:
	visible = modele != "" and Perso.existe(modele)
	if not visible or modele == _qui:
		return
	_qui = modele
	if _vue == null:
		_batir()
	if _modele:
		_modele.queue_free()
	_modele = Perso.creer(modele)
	_vue.add_child(_modele)
	_barre.visible = modele != "chauffeuse"


## Celui du portrait parle sous ce nom : sa bouche et sa mine suivent (acteurs.gd, sons.gd).
func nommer(nom: String) -> void:
	if visible and _modele and nom != "René":
		Perso.nommer(_modele, nom)


## Un petit monde à part : une lumière, une caméra à hauteur de visage, et l'intérieur du véhicule.
func _batir() -> void:
	var c := SubViewportContainer.new()
	c.stretch = true
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(c)
	_vue = SubViewport.new()
	_vue.own_world_3d = true
	_vue.msaa_3d = Viewport.MSAA_4X
	_vue.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	c.add_child(_vue)
	var ciel := WorldEnvironment.new()
	ciel.environment = Environment.new()
	ciel.environment.background_mode = Environment.BG_COLOR
	ciel.environment.background_color = Color(0.55, 0.78, 0.95)
	ciel.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	ciel.environment.ambient_light_color = Color(0.75, 0.78, 0.90)
	ciel.environment.ambient_light_energy = 0.7
	_vue.add_child(ciel)
	var soleil := DirectionalLight3D.new()
	soleil.rotation_degrees = Vector3(-38, 155, 0)
	_vue.add_child(soleil)
	var camera := Camera3D.new()
	camera.fov = 24.0
	_vue.add_child(camera)
	camera.look_at_from_position(Vector3(0.32, 1.50, -1.95), Vector3(0.0, 1.40, 0.0))
	camera.make_current()
	_vue.add_child(_objet(_paroi()))
	_barre = _objet(_barre_jaune())
	_vue.add_child(_barre)


## La vitre et sa paroi crème ; dehors, un ciel, deux nuages et trois maisons de tuffeau.
func _paroi() -> Tas:
	var t := Tas.new()
	var creme := Tas.couleur(0xF1E8D4)
	var acier := Tas.couleur(0x46566B)
	t.boite(Vector3(0, 0.60, 1.10), Vector3(4.0, 0.86, 0.08), creme)
	t.boite(Vector3(0, 2.36, 1.10), Vector3(4.0, 0.90, 0.08), creme)
	t.boite(Vector3(0, 1.05, 1.05), Vector3(4.0, 0.05, 0.12), acier)
	t.boite(Vector3(0, 1.89, 1.05), Vector3(4.0, 0.05, 0.12), acier)
	for x in [-0.98, 0.98]:
		t.boite(Vector3(x, 1.47, 1.08), Vector3(0.13, 0.82, 0.10), acier)
	for m in [[-0.95, 0.42, 0.34], [0.30, 0.36, 0.22], [1.05, 0.50, 0.44]]:
		t.boite(Vector3(m[0], 1.0 + m[2] * 0.5, 3.2), Vector3(m[1], m[2], 0.3), Tas.couleur(0xF3E6C8))
		t.boite(Vector3(m[0], 1.0 + m[2] + 0.04, 3.2), Vector3(m[1] + 0.05, 0.10, 0.36), Tas.couleur(0x55607A))
	for n in [[-0.45, 1.86, 0.30], [-0.18, 1.80, 0.20], [0.98, 1.92, 0.26]]:
		t.boule(Vector3(n[0], n[1], 3.6), Vector3(n[2], n[2] * 0.36, 0.05), Color.WHITE, 14, 8)
	return t


func _barre_jaune() -> Tas:
	var t := Tas.new()
	t.boule(Vector3(-0.44, 0, 0.55), Vector3(0.026, 3.0, 0.026), Tas.couleur(0xF2B632), 10, 1, true)
	return t


func _objet(t: Tas) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(false)
	mi.material_override = ShaderMaterial.new()
	(mi.material_override as ShaderMaterial).shader = preload("res://shaders/toon_objet.gdshader")
	return mi
