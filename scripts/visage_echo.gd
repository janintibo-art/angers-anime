extends Node3D
## L'Écho : un grand visage à la craie, sur la paroi qui fait face à sa chaire. Le trait est dans la pierre même
## (shaders/echo.gdshaderinc) ; ici, on lui donne une humeur, une bouche et des paupières. Tant qu'on ne lui a pas parlé, il dort.

const Sons := preload("res://scripts/sons.gd")
const NOM := "L'Écho"
## La moitié de sa largeur, en mètres.
const DEMI := 6.4
## Ce que chaque humeur fait aux sourcils et à la bouche.
const MINES := {"severe": Vector2(-0.9, -0.8), "las": Vector2(0.2, -0.6), "gaie": Vector2(0.6, 1.0), "malice": Vector2(-0.3, 0.7), "surprise": Vector2(1.0, 0.2)}

var dessous: Node3D
var eveille := false
var _mine := Vector2.ZERO
var _vue := Vector2.ZERO
var _bouche := 0.0
var _paupiere := 1.0
var _cligne := 3.0


func mine(humeur: String) -> void:
	eveille = true
	_mine = MINES.get(humeur, Vector2(0.1, 0.0))


func _process(delta: float) -> void:
	var piece: Node3D = dessous.morceaux.poses.get("s_chambre")
	if piece == null:
		return
	var s := Sons.instance
	var voix: float = s._bouche.x if s and s._parleur == NOM else 0.0
	_bouche = lerpf(_bouche, voix, 1.0 - exp(-delta * (18.0 if voix > _bouche else 8.0)))
	_vue = _vue.lerp(_mine if eveille else Vector2(0.0, -0.1), 1.0 - exp(-delta * 4.0))
	_cligne -= delta
	if _cligne < -0.16:
		_cligne = randf_range(2.2, 6.0)
	_paupiere = lerpf(_paupiere, 1.0 if not eveille or _cligne < 0.0 else 0.0, 1.0 - exp(-delta * 22.0))
	var ici := Vector4(global_position.x, global_position.y, global_position.z, DEMI)
	var droite := global_basis.x
	var etat := Vector4(_bouche, _paupiere, _vue.x, _vue.y)
	var m := ((piece.get_node("Pierre") as MeshInstance3D).mesh.surface_get_material(0)) as ShaderMaterial
	for mat: ShaderMaterial in [m, dessous.morceaux.lac("s_chambre").miroir]:
		mat.set_shader_parameter("echo_ou", ici)
		mat.set_shader_parameter("echo_axe", Vector4(droite.x, droite.y, droite.z, 1.0))
		mat.set_shader_parameter("echo_mine", etat)
