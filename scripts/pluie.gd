extends Node3D
## L'averse : des traits de pluie autour de l'œil et des gouttes qui s'écrasent au sol. Rien d'autre à calculer : les
## traits tombent dans le shader, dans une boîte d'air qui suit la caméra. Les rues mouillées et leurs flaques sont dans
## toon.gdshaderinc (« mouiller »), les parapluies dans parapluie.gd, le bruit dans sons.gd.

const Relief := preload("res://scripts/relief.gd")
## Selon la qualité : combien de traits, combien d'éclaboussures à la fois.
const TRAITS := [700, 1500, 2600, 4200]
const GOUTTES := [0, 40, 80, 140]
const DUREE := 0.26
const RAYON := 11.0

var joueur: Node3D
var trainees: ShaderMaterial     # les reflets des lampadaires dans la rue (halo.gdshader)
var _traits: MeshInstance3D
var _gouttes: MultiMeshInstance3D
var _matiere_gouttes: ShaderMaterial
var _temps := 0.0
var _prochaine := 0
var _reste := 0.0
var _alea := RandomNumberGenerator.new()


func preparer(qualite: int) -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS      # la pluie tombe aussi pendant le mode photo
	visible = false
	_alea.seed = 1409
	var places := PackedVector3Array()
	var cotes := PackedVector2Array()
	var hasards := PackedColorArray()
	var indices := PackedInt32Array()
	for i in TRAITS[qualite]:
		var h := Color(_alea.randf(), _alea.randf(), _alea.randf(), _alea.randf())
		for coin in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			places.append(Vector3.ZERO)
			cotes.append(coin)
			hasards.append(h)
		indices.append_array([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3])
	var tableaux := []
	tableaux.resize(Mesh.ARRAY_MAX)
	tableaux[Mesh.ARRAY_VERTEX] = places
	tableaux[Mesh.ARRAY_TEX_UV] = cotes
	tableaux[Mesh.ARRAY_COLOR] = hasards
	tableaux[Mesh.ARRAY_INDEX] = indices
	var maillage := ArrayMesh.new()
	maillage.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, tableaux)
	_traits = MeshInstance3D.new()
	_traits.mesh = maillage
	_traits.custom_aabb = AABB(Vector3(-15, -10, -15), Vector3(30, 20, 30))
	_traits.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/pluie.gdshader")
	mat.render_priority = 3
	_traits.material_override = mat
	add_child(_traits)
	if GOUTTES[qualite] == 0:
		return
	var carre := QuadMesh.new()
	_matiere_gouttes = ShaderMaterial.new()
	_matiere_gouttes.shader = preload("res://shaders/eclaboussure.gdshader")
	carre.material = _matiere_gouttes
	var lot := MultiMesh.new()
	lot.transform_format = MultiMesh.TRANSFORM_3D
	lot.use_colors = true          # sans elles, un téléphone lit mal les données de chaque goutte
	lot.use_custom_data = true
	lot.mesh = carre
	lot.instance_count = GOUTTES[qualite]
	for i in lot.instance_count:
		lot.set_instance_color(i, Color.WHITE)
		lot.set_instance_custom_data(i, Color(-10, 0.1, 0, 0))
	_gouttes = MultiMeshInstance3D.new()
	_gouttes.multimesh = lot
	_gouttes.custom_aabb = AABB(Vector3(-4000, -100, -4000), Vector3(12000, 400, 14000))
	_gouttes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_gouttes)


func _process(delta: float) -> void:
	if not visible:
		return
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var oeil := camera.global_position
	var dehors := Relief.dehors(oeil)
	_traits.visible = dehors
	if _gouttes:
		_gouttes.visible = dehors
	if not dehors:
		return
	_traits.position = oeil
	if trainees and joueur:
		trainees.set_shader_parameter("sol_roi", Relief.hauteur(joueur.global_position.x, joueur.global_position.z))
	if _gouttes == null:
		return
	_temps += delta
	_matiere_gouttes.set_shader_parameter("maintenant", _temps)
	# Chaque goutte ne vit qu'un quart de seconde : on les relance l'une après l'autre, devant l'œil surtout.
	var lot := _gouttes.multimesh
	_reste += delta / DUREE * lot.instance_count
	var devant := -camera.global_basis.z
	var cap := atan2(devant.z, devant.x)
	for k in mini(int(_reste), 24):
		var angle := cap + _alea.randfn(0.0, 0.75)
		var d := 1.5 + RAYON * sqrt(_alea.randf())
		var x := oeil.x + cos(angle) * d
		var z := oeil.z + sin(angle) * d
		lot.set_instance_transform(_prochaine, Transform3D(Basis(), Vector3(x, Relief.hauteur(x, z) + 0.02, z)))
		lot.set_instance_custom_data(_prochaine, Color(_temps, _alea.randf_range(0.07, 0.14), 0, 0))
		_prochaine = (_prochaine + 1) % lot.instance_count
	_reste = minf(_reste - floorf(_reste), 1.0)
