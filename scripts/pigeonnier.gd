extends MultiMeshInstance3D
## Les quarante pensionnaires de Lucien, chacun dans son casier, au nom de sa rue. Un seul maillage, posé quarante fois ; ils
## se dandinent, tournent la tête, et s'inclinent tous ensemble quand on leur présente le roi.

const Interieurs := preload("res://scripts/interieurs.gd")
const SALUT := 2.6

var _places: Array[Vector3] = []
var _hasards: Array[float] = []
var _absents := {}            # le rang de ceux qui n'ont pas répondu à l'appel
var _salut := 0.0
var _t := 0.0


## `casiers` : [x, bas du premier rang, z du milieu, combien par rang, combien de rangs, écart, hauteur d'un rang].
func garnir(casiers: Array) -> void:
	var modele := Interieurs.objet("lucien_pigeon")
	material_override = modele.material_override
	layers = modele.layers
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var par_rang := int(casiers[3])
	for rang in int(casiers[4]):
		for k in par_rang:
			_places.append(Vector3(casiers[0], float(casiers[1]) + rang * float(casiers[6]), float(casiers[2]) + (k - (par_rang - 1) * 0.5) * float(casiers[5])))
			_hasards.append(randf())
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = modele.mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_COLOR == 0
	multimesh.mesh = modele.mesh
	multimesh.instance_count = _places.size()
	modele.free()
	add_to_group("cuits")
	_bouger()


func saluer() -> void:
	_salut = SALUT


## Des casiers restent vides : on les cherche (jeu_pigeons.gd).
func absenter(rangs: Array) -> void:
	_absents.clear()
	for i in rangs:
		_absents[i] = true
	_bouger()


func absents() -> Array:
	return _absents.keys()


func rentrer(i: int) -> void:
	_absents.erase(i)


func place(i: int) -> Vector3:
	return _places[i]


func _process(delta: float) -> void:
	if is_visible_in_tree():
		_t += delta
		_salut = maxf(_salut - delta, 0.0)
		_bouger()


func _bouger() -> void:
	for i in _places.size():
		if _absents.has(i):
			multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * 0.001), _places[i]))
			continue
		var h := _hasards[i]
		# Une tête de pigeon va par saccades : il change d'avis d'un coup, toutes les deux secondes.
		var avis := floorf(_t * 0.55 + h * 7.0)
		var lacet := PI * 0.5 + (fposmod(sin(avis * 12.9898 + i * 4.1) * 43758.5, 1.0) - 0.5) * 0.9
		var penche := 0.03 * sin(_t * 2.4 + h * TAU)
		if _salut > 0.0:
			# La vague part du milieu et gagne les bords.
			var quand := clampf((SALUT - _salut) - absf(i % 10 - 4.5) * 0.09 - h * 0.12, 0.0, 1.6)
			penche -= 0.75 * sin(PI * minf(quand / 1.4, 1.0))
			lacet = PI * 0.5
		multimesh.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(penche, lacet, 0)).scaled(Vector3.ONE * (0.92 + 0.14 * h)), _places[i]))
