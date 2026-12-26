extends Node3D
## Le roi patauge. Devant les plages du lac de Maine, il entre dans l'eau jusqu'aux genoux (plus loin, un mur invisible l'arrête) :
## des ronds s'élargissent autour de ses jambes et, s'il court, l'eau saute.

const Relief := preload("res://scripts/relief.gd")
## La surface de l'eau, et le niveau du sol sous lequel on a les pieds mouillés (outils/relief/poser_ville.py).
const SURFACE := 0.10
const MOUILLE := 0.03

var joueur: CharacterBody3D
var _ronds: CPUParticles3D
var _gouttes: CPUParticles3D


## Y a-t-il de l'eau à cet endroit du sol, sous les pieds de quelqu'un ?
static func dans_l_eau(p: Vector3) -> bool:
	return p.y < SURFACE and Relief.dehors(p) and Relief.hauteur(p.x, p.z) < MOUILLE


func _init(p_joueur: CharacterBody3D) -> void:
	joueur = p_joueur
	name = "Barbotage"
	top_level = true
	_ronds = _jet(7, 1.7, _rond(), Color(0.93, 0.98, 1.0))
	_ronds.gravity = Vector3.ZERO
	_ronds.initial_velocity_max = 0.0
	_ronds.scale_amount_max = 1.25
	_ronds.scale_amount_min = 0.85
	_ronds.scale_amount_curve = _courbe([Vector2(0, 0.25), Vector2(1, 1.0)])
	_gouttes = _jet(18, 0.55, _goutte(), Color(0.80, 0.92, 0.98))
	_gouttes.direction = Vector3.UP
	_gouttes.spread = 52.0
	_gouttes.initial_velocity_min = 1.3
	_gouttes.initial_velocity_max = 3.0
	_gouttes.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	_gouttes.emission_sphere_radius = 0.22


func _jet(combien: int, duree: float, forme: Mesh, couleur: Color) -> CPUParticles3D:
	var j := CPUParticles3D.new()
	j.emitting = false
	j.amount = combien
	j.lifetime = duree
	j.mesh = forme
	j.color = couleur
	var fondu := Gradient.new()
	fondu.set_color(0, Color(1, 1, 1, 0.9))
	fondu.set_color(1, Color(1, 1, 1, 0.0))
	j.color_ramp = fondu
	j.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(j)
	return j


func _courbe(points: Array) -> Curve:
	var c := Curve.new()
	for p: Vector2 in points:
		c.add_point(p)
	return c


func _matiere() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true
	m.render_priority = 2              # par-dessus l'eau
	return m


## Un rond dans l'eau : un anneau à plat.
func _rond() -> Mesh:
	var pinceau := Gradient.new()
	pinceau.offsets = PackedFloat32Array([0.0, 0.66, 0.80, 0.90, 1.0])
	pinceau.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0), Color(1, 1, 1, 0.75), Color(1, 1, 1, 0), Color(1, 1, 1, 0)])
	var image := GradientTexture2D.new()
	image.gradient = pinceau
	image.width = 128
	image.height = 128
	image.fill = GradientTexture2D.FILL_RADIAL
	image.fill_from = Vector2(0.5, 0.5)
	image.fill_to = Vector2(1.0, 0.5)
	var f := PlaneMesh.new()
	f.size = Vector2(2.0, 2.0)
	f.material = _matiere()
	(f.material as StandardMaterial3D).albedo_texture = image
	return f


func _goutte() -> Mesh:
	var s := SphereMesh.new()
	s.radius = 0.022
	s.height = 0.06
	s.radial_segments = 6
	s.rings = 3
	s.material = _matiere()
	return s


func _process(_delta: float) -> void:
	var p := joueur.global_position
	var mouille := joueur.visible and dans_l_eau(p)
	_ronds.emitting = mouille
	_gouttes.emitting = mouille and Vector2(joueur.velocity.x, joueur.velocity.z).length() > 3.2
	if mouille:
		global_position = Vector3(p.x, SURFACE + 0.02, p.z)
