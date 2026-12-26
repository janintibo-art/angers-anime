extends MeshInstance3D
## Une fuite : une goutte se forme sous la voûte, tombe dans son seau et fait « plic » (la grotte de la Baumette).
## Elle ne tombe pas à intervalles réguliers : une fuite qui bat la mesure rend fou.

const Sons := preload("res://scripts/sons.gd")

var _haut: Vector3
var _bas: float
var _tous_les: float
var _depuis := 0.0
var _attente := 1.0
var _chute := -1.0


## `haut` : d'où elle part, dans la salle ; `bas` : la hauteur de l'eau ; `tous_les` : les secondes entre deux gouttes, en moyenne.
func _init(haut: Vector3, bas: float, tous_les: float) -> void:
	_haut = haut
	_bas = bas
	_tous_les = tous_les
	name = "Goutte"
	position = haut
	var s := SphereMesh.new()
	s.radius = 0.016
	s.height = 0.044
	s.radial_segments = 8
	s.rings = 4
	mesh = s
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(0.72, 0.88, 0.95)
	material_override = m
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_depuis += delta
	if _chute < 0.0:                       # elle gonfle, pendue à sa stalactite
		scale = Vector3.ONE * clampf(_depuis / _attente, 0.05, 1.0)
		if _depuis >= _attente:
			_chute = 0.0
		return
	_chute += delta
	position.y = _haut.y - 4.9 * _chute * _chute
	if position.y > _bas:
		return
	Sons.jouer_ici("goutte", get_parent_node_3d().to_global(Vector3(_haut.x, _bas, _haut.z)), -9.0, 2.5)
	position = _haut
	_chute = -1.0
	_depuis = 0.0
	_attente = _tous_les * randf_range(0.6, 1.7)
