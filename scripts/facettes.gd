extends MultiMeshInstance3D
## La boule à facettes : elle tourne sans se presser, et ses petits carrés de lumière courent sur les murs, le sol et le
## plafond. Ni éclair ni clignotement : un tour en quarante secondes.

const COMBIEN := 90
const TOUR := 40.0

var _murs := PackedVector2Array()
var _haut := 3.0
var _boule := Vector3.ZERO
var _rayons: Array[Vector3] = []
var _angle := 0.0


func preparer(contour: PackedVector2Array, haut: float, boule: Vector3) -> void:
	_murs = contour
	_haut = haut
	_boule = boule
	var a := RandomNumberGenerator.new()
	a.seed = 7
	for i in COMBIEN:
		# Rangés comme les facettes : par couronnes, avec un peu de désordre.
		var haut_ := a.randf_range(-0.85, 0.72)
		var tour := TAU * a.randf()
		_rayons.append(Vector3(cos(tour) * sqrt(1.0 - haut_ * haut_), haut_, sin(tour) * sqrt(1.0 - haut_ * haut_)))
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var q := QuadMesh.new()
	q.size = Vector2.ONE * 0.11
	mm.mesh = q
	mm.instance_count = COMBIEN
	for i in COMBIEN:
		var teinte: Color = [Color(1.0, 0.95, 0.86), Color(0.80, 0.90, 1.0), Color(1.0, 0.80, 0.90), Color(0.86, 1.0, 0.90)][i % 4]
		mm.set_instance_color(i, teinte * a.randf_range(0.35, 0.75))
	multimesh = mm
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	material_override = m
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	extra_cull_margin = 20.0
	top_level = true
	_poser()


func _process(delta: float) -> void:
	_angle += delta * TAU / TOUR
	_poser()


## Où chaque rayon rencontre la pièce.
func _poser() -> void:
	var piece := get_parent().get_parent().get_parent() as Node3D
	if piece == null:
		return
	global_transform = piece.global_transform
	var tourne := Basis(Vector3.UP, _angle)
	for i in COMBIEN:
		var d := tourne * _rayons[i]
		var t := INF
		var n := Vector3.UP
		if d.y > 0.001:
			t = (_haut - _boule.y) / d.y
			n = Vector3.DOWN
		elif d.y < -0.001:
			t = -_boule.y / d.y
		var o2 := Vector2(_boule.x, _boule.z)
		var d2 := Vector2(d.x, d.z)
		for k in _murs.size():
			var a := _murs[k]
			var u := _murs[(k + 1) % _murs.size()] - a
			var det := d2.x * -u.y + u.x * d2.y
			if absf(det) < 0.0001:
				continue
			var w := a - o2
			var tk := (w.x * -u.y + u.x * w.y) / det
			var s := (d2.x * w.y - d2.y * w.x) / det
			if tk > 0.01 and tk < t and s >= 0.0 and s <= 1.0:
				t = tk
				var long := u.normalized()
				n = Vector3(-long.y, 0, long.x)
		var ou := _boule + d * t + n * 0.015
		var cote := (d - n * d.dot(n)).normalized()
		var etire := clampf(1.0 / maxf(absf(d.dot(n)), 0.3), 1.0, 2.6)
		multimesh.set_instance_transform(i, Transform3D(Basis(cote * etire, n.cross(cote), n), ou))
