extends Node3D
## Les réclames de Clovis (quête 6) : des fenêtres qui s'ouvrent en l'air dans la cathédrale. On en ferme une, il en pousse deux, plus
## haut et plus loin. L'effet d'orage du petit orgue les emporte toutes (scripts/orgue.gd). Les dessins : outils/orgue/reclames.py.

const Sons := preload("res://scripts/sons.gd")
const Qualite := preload("res://scripts/qualite.gd")
const TAILLE := Vector2(1.62, 1.08)
## Vers où elles regardent quand personne ne les regarde : la croisée, d'où vient le roi.
const PUBLIC := Vector3(55.8, 1.9, 11.5)
## Les trois qu'on ferme, à portée de main : [où, sa case dans l'image, son échelle].
const PREMIERES := [[Vector3(53.95, 1.62, 6.5), 0, 0.92], [Vector3(55.85, 2.42, 5.2), 1, 0.92], [Vector3(57.75, 1.62, 6.5), 6, 0.92]]
## Celles qui repoussent, dans l'ordre : deux pour chacune.
const REJETS := [[Vector3(52.2, 3.3, 6.2), 2, 1.15], [Vector3(59.3, 3.2, 6.4), 7, 1.15], [Vector3(54.3, 4.7, 5.4), 4, 1.3], [Vector3(58.0, 5.1, 5.6), 5, 1.4],
	[Vector3(50.3, 4.8, 8.6), 9, 1.4], [Vector3(61.6, 4.7, 9.2), 3, 1.4]]
## Et au troisième, il n'y a plus de raison que cela s'arrête.
const DEFERLANTE := [[Vector3(56.2, 6.9, 4.8), 8, 1.7], [Vector3(52.0, 6.6, 6.0), 1, 1.6], [Vector3(60.3, 6.8, 6.6), 0, 1.6], [Vector3(48.6, 2.6, 11.0), 6, 1.2],
	[Vector3(63.0, 2.6, 12.2), 2, 1.2], [Vector3(49.6, 7.4, 10.6), 7, 1.7], [Vector3(62.2, 7.6, 10.4), 4, 1.7], [Vector3(55.9, 9.4, 5.6), 5, 2.2]]
## Au plus près de l'orgue d'abord ; toutes partent vers l'ouest, vers la grande porte.
const VENT := Vector3(-15.0, 2.6, 0.8)


class Fenetre:
	var noeud: Node3D
	var ici := Vector3.ZERO
	var balance := 0.0
	var vitesse := Vector3.ZERO
	var tour := Vector3.ZERO
	var attente := -1.0           # avant que le vent la prenne ; moins que rien : elle tient encore
	var age := 0.0


var _main: Dictionary = {}        # le rang de celles qu'on peut fermer -> la fenêtre
var _toutes: Array[Fenetre] = []
var _temps := 0.0
var _feuilles: CPUParticles3D
var _rafales: CPUParticles3D


func combien() -> int:
	return _toutes.size()


## Ouvre celles qu'il reste à fermer. `fermees` : le rang de celles qui l'ont déjà été, et qui ont donc fait des petits.
func ouvrir(fermees: Array = []) -> void:
	var attente := 0.0
	for k in PREMIERES.size():
		if not k in fermees:
			_main[k] = _pousser(PREMIERES[k], attente)
			attente += 0.28
	for i in fermees.size() * 2:
		_pousser(REJETS[i], attente)
		attente += 0.10
	if fermees.size() == PREMIERES.size():
		for d in DEFERLANTE:
			_pousser(d, attente)
			attente += 0.06


## Ferme la k-ième, et en voilà deux de plus ; au dernier, c'est la déferlante.
func fermer(k: int, deja: int) -> void:
	if not _main.has(k):
		return
	var f: Fenetre = _main[k]
	_main.erase(k)
	_toutes.erase(f)
	Sons.jouer_ici("reclame_ferme", f.noeud.global_position, 0.0, 9.0)
	var tw := f.noeud.create_tween()
	tw.tween_property(f.noeud, "scale", Vector3(f.noeud.scale.x, 0.03, 1.0), 0.12)
	tw.tween_property(f.noeud, "scale", Vector3(0.01, 0.01, 1.0), 0.12)
	tw.tween_callback(f.noeud.queue_free)
	for i in 2:
		_pousser(REJETS[mini(deja, 2) * 2 + i], 0.35 + 0.22 * i)
	if _main.is_empty():
		for i in DEFERLANTE.size():
			_pousser(DEFERLANTE[i], 0.9 + 0.16 * i)


## Une autre partie, où elles n'ont rien à faire : on range tout, sauf ce que le vent emporte déjà.
func vider() -> void:
	for f in _toutes.duplicate():
		if f.attente < 0.0:
			_toutes.erase(f)
			f.noeud.queue_free()
	_main.clear()


## Où qu'on aille, elles se tournent vers celui qui regarde : c'est leur métier. Dans le casque, on s'est levé de l'orgue et on les a dans
## le dos : sans cela, on ne verrait que le leur. Celles d'en haut se penchent.
func _faire_face(f: Fenetre, part: float) -> void:
	var camera := get_viewport().get_camera_3d()
	var vers := (to_local(camera.global_position) if camera != null else PUBLIC) - f.ici
	var plat := Vector2(vers.x, vers.z).length()
	if plat < 0.2:                                # juste dessous : elle ne sait plus où donner de la tête
		return
	var penche := 0.5 if plat > 2.0 else 1.0
	f.noeud.rotation.y = lerp_angle(f.noeud.rotation.y, atan2(vers.x, vers.z), part)
	f.noeud.rotation.x = lerpf(f.noeud.rotation.x, -clampf(atan2(vers.y, plat), -penche, 0.25), part)


func _pousser(d: Array, attente: float) -> Fenetre:
	var f := Fenetre.new()
	f.ici = d[0]
	f.balance = float(_toutes.size()) * 1.7
	f.noeud = Node3D.new()
	add_child(f.noeud)
	f.noeud.position = f.ici
	_faire_face(f, 1.0)
	var mi := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = TAILLE * float(d[2])
	mi.mesh = q
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/reclame.gdshader")
	m.set_shader_parameter("images", load("res://textures/reclames.webp"))
	m.set_shader_parameter("rang", float(d[1]))
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	f.noeud.add_child(mi)
	f.noeud.scale = Vector3(0.01, 0.01, 1.0)
	f.noeud.visible = false
	var tw := f.noeud.create_tween()
	tw.tween_interval(maxf(attente, 0.01))
	tw.tween_callback(func() -> void:
		f.noeud.visible = true
		Sons.jouer_ici("reclame_ouvre", f.noeud.global_position, -3.0, 9.0))
	tw.tween_property(f.noeud, "scale", Vector3(1.0, 0.04, 1.0), 0.14).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(f.noeud, "scale", Vector3.ONE, 0.26).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_toutes.append(f)
	return f


# --- L'effet d'orage ---------------------------------------------------------------------------------------------------------------

## Le vent se lève à l'est, derrière l'autel, et vide la cathédrale par la grande porte.
func souffler() -> void:
	for f in _toutes:
		f.attente = 0.35 + maxf(63.0 - f.ici.x, 0.0) * 0.10 + 0.05 * fposmod(f.balance, 5.0)
	_main.clear()
	if _feuilles == null:
		_feuilles = _papiers()
		add_child(_feuilles)
		_rafales = _traits()
		add_child(_rafales)
	for p: CPUParticles3D in [_feuilles, _rafales]:
		p.restart()
		p.emitting = true


func _process(delta: float) -> void:
	_temps += delta
	for f: Fenetre in _toutes.duplicate():
		if not is_instance_valid(f.noeud):
			_toutes.erase(f)
			continue
		if f.attente < 0.0:
			f.noeud.position = f.ici + Vector3(0, 0.035 * sin(_temps * 1.3 + f.balance), 0)
			_faire_face(f, 1.0 - exp(-2.6 * delta))
			continue
		f.attente -= delta
		if f.attente > 0.0:                       # elle tremble avant de lâcher
			f.noeud.position = f.ici + Vector3(-0.05 + 0.03 * sin(_temps * 41.0), 0.02 * sin(_temps * 37.0 + f.balance), 0)
			continue
		f.attente = 0.0
		f.age += delta
		f.vitesse += (VENT * (1.0 + 0.25 * sin(f.balance)) - f.vitesse) * minf(delta * 1.7, 1.0)
		f.tour = Vector3(1.6 * sin(f.balance), 3.4, 1.2 * cos(f.balance)) * minf(f.age, 1.0)
		f.noeud.position += (f.vitesse + Vector3(0, sin(_temps * 3.0 + f.balance) * 1.6, cos(_temps * 2.3 + f.balance) * 1.2)) * delta
		f.noeud.rotation += f.tour * delta
		if f.age > 4.2:
			_toutes.erase(f)
			f.noeud.queue_free()


## Des feuilles de cantique et des feuilles tout court, qui traversent la croisée.
func _papiers() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	var feuille := QuadMesh.new()
	feuille.size = Vector2(0.17, 0.23)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	feuille.material = m
	p.mesh = feuille
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.amount = 280 if Qualite.option("effets") else 30
	p.lifetime = 4.6
	p.one_shot = true
	p.explosiveness = 0.05
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(1.5, 3.4, 7.0)
	p.position = Vector3(65.0, 3.9, 7.6)
	p.direction = Vector3(-1.0, 0.18, 0.0)
	p.spread = 13.0
	p.initial_velocity_min = 7.0
	p.initial_velocity_max = 15.0
	p.gravity = Vector3(-2.0, -1.4, 0)
	p.angular_velocity_min = -260.0
	p.angular_velocity_max = 260.0
	p.angle_max = 360.0
	var teintes := Gradient.new()
	teintes.colors = PackedColorArray([Color("f6efd8"), Color("e9d6a2"), Color("c98a3e"), Color("a8553a")])
	teintes.offsets = PackedFloat32Array([0.0, 0.55, 0.75, 1.0])
	teintes.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	p.color_initial_ramp = teintes
	p.emitting = false
	return p


## Le vent lui-même, comme dans un manga : de longs traits clairs.
func _traits() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	var filet := QuadMesh.new()
	filet.size = Vector2(0.034, 4.2)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	filet.material = m
	p.mesh = filet
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.particle_flag_align_y = true
	p.amount = 130 if Qualite.option("effets") else 12
	p.lifetime = 4.4
	p.one_shot = true
	p.explosiveness = 0.0
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(1.0, 3.8, 6.0)
	p.position = Vector3(67.0, 4.2, 6.2)
	p.direction = Vector3(-1.0, 0.03, 0.0)
	p.spread = 3.0
	p.gravity = Vector3.ZERO
	p.initial_velocity_min = 24.0
	p.initial_velocity_max = 34.0
	var fondu := Gradient.new()
	fondu.colors = PackedColorArray([Color(1.0, 0.97, 0.88, 0.0), Color(1.0, 0.97, 0.88, 0.75), Color(1.0, 0.97, 0.88, 0.7), Color(1.0, 0.97, 0.88, 0.0)])
	fondu.offsets = PackedFloat32Array([0.0, 0.05, 0.6, 1.0])
	p.color_ramp = fondu
	p.emitting = false
	return p
