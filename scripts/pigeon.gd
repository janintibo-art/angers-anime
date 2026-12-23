extends Node
## Pixel. Un pigeon ne bouge pas comme nous : sa tête va par saccades, son bec suit sa voix, une paupière et un sourcil
## font toutes ses mines, et de temps en temps il s'ébroue. Les morceaux viennent de outils/blender/pnj.py.

## Humeur -> paupière baissée, pente du sourcil (froncé au-dessus de zéro), sa hauteur, ailes levées.
const MINES := {
	"": [0.24, 0.12, 0.0, 0.0], "neutre": [0.24, 0.12, 0.0, 0.0], "gaie": [0.10, -0.12, 0.5, 0.0], "joie": [0.55, -0.20, 0.8, 0.35],
	"colere": [0.36, 0.55, -0.7, 0.45], "severe": [0.42, 0.40, -0.5, 0.0], "tristesse": [0.40, -0.50, 0.1, 0.0], "surprise": [0.0, -0.15, 1.3, 0.55],
	"peur": [0.0, -0.45, 1.1, 0.40], "malice": [0.38, 0.38, 0.3, 0.0], "las": [0.62, -0.10, -0.2, 0.0], "curieux": [0.06, -0.28, 0.9, 0.0],
	"inquiet": [0.05, -0.45, 0.6, 0.0], "tendresse": [0.46, -0.30, 0.5, 0.0],
}

var modele: Node3D
## Ce qu'il regarde, ou rien ; de 0 à 1, le bec ouvert.
var cible: Node3D
var ouverture := 0.0
var _mine: Array = MINES[""]
var _repos := {}             # morceau -> sa place au repos
var _morceaux := {}
var _cap := Vector3.ZERO     # lacet, tangage et penché de la tête, là où elle en est
var _vers := Vector3.ZERO    # et là où elle va
var _saccade := 0.0
var _ebroue := 0.0
var _prochain := 4.0
var _saut := 0.0
var _t := 0.0
var _ouvert := 0.0
var _paupiere := 0.24
var _sourcil := Vector2.ZERO
var _ailes := 0.0


func _ready() -> void:
	modele = get_parent()
	for nom in ["corps", "tete", "bec", "paupiere", "sourcil", "aile_G", "aile_D", "queue"]:
		var n := modele.find_child(nom, true, false) as Node3D
		if n == null:
			set_process(false)
			return
		_morceaux[nom] = n
		_repos[nom] = n.transform


func mine(humeur: String) -> void:
	var avant := _mine
	_mine = MINES.get(humeur, MINES[""])
	if _mine != avant and float(_mine[3]) > 0.3:
		_ebroue = 0.5


func _process(delta: float) -> void:
	if not modele.is_visible_in_tree():
		return
	_t += delta
	_tourner_la_tete(delta)
	# Le bec : ses syllabes lui font aussi hocher la tête.
	_ouvert = lerpf(_ouvert, ouverture, 1.0 - exp(-delta * 26.0))
	_poser("tete", Basis.from_euler(Vector3(_cap.y - 0.10 * _ouvert, _cap.x, _cap.z)), Vector3(0, 0, -0.010 * _ouvert))
	_poser("bec", Basis(Vector3.RIGHT, -0.62 * _ouvert))
	# La paupière se déroule vers le bas ; toutes les trois secondes environ, il cligne.
	var ferme: float = maxf(_mine[0], smoothstep(0.10, 0.02, absf(fmod(_t, 3.1) - 1.5)))
	_paupiere = lerpf(_paupiere, ferme, 1.0 - exp(-delta * 30.0))
	_poser("paupiere", Basis.from_scale(Vector3(1.0, maxf(_paupiere, 0.03), 1.0)))
	_sourcil = _sourcil.lerp(Vector2(_mine[1], _mine[2]), 1.0 - exp(-delta * 14.0))
	_poser("sourcil", Basis(Vector3.BACK, -_sourcil.x), Vector3(0, 0.012 * _sourcil.y, 0))
	# Le souffle, les ailes, la queue ; et parfois un petit saut sur place.
	_poser("corps", Basis.from_scale(Vector3(1.0 + 0.010 * sin(_t * 2.6), 1.0 + 0.014 * sin(_t * 2.6), 1.0)))
	_ebroue = maxf(_ebroue - delta, 0.0)
	var battement := absf(sin(_t * 24.0)) * minf(_ebroue * 4.0, 1.0)
	_ailes = lerpf(_ailes, float(_mine[3]) * 0.5, 1.0 - exp(-delta * 9.0))
	for c in [["aile_G", 1.0], ["aile_D", -1.0]]:
		_poser(c[0], Basis(Vector3.BACK, c[1] * (_ailes + 0.95 * battement)))
	_poser("queue", Basis.from_euler(Vector3(0.05 * sin(_t * 1.7) + 0.35 * battement, 0.10 * sin(_t * 0.9), 0)))
	_prochain -= delta
	if _prochain <= 0.0:
		_prochain = randf_range(5.0, 11.0)
		if randf() < 0.5:
			_ebroue = 0.8
		else:
			_saut = 0.9
	_saut = maxf(_saut - delta, 0.0)
	modele.position.y = absf(sin(_saut * PI / 0.3)) * 0.05


func _poser(nom: String, tour: Basis, saut := Vector3.ZERO) -> void:
	var r: Transform3D = _repos[nom]
	(_morceaux[nom] as Node3D).transform = Transform3D(r.basis * tour, r.origin + r.basis * saut)


## Un pigeon fixe une chose, puis une autre, d'un coup sec.
func _tourner_la_tete(delta: float) -> void:
	_saccade -= delta
	if _saccade <= 0.0:
		_saccade = randf_range(0.35, 1.5)
		if is_instance_valid(cible):
			var d := modele.to_local(cible.global_position) - Vector3(0, 0.42, 0)
			var lacet := clampf(atan2(-d.x, -d.z), -1.35, 1.35)
			# Borgne, il montre son bon œil : la tête un peu de côté.
			_vers = Vector3(lacet + randf_range(0.25, 0.60), clampf(atan2(d.y, Vector2(d.x, d.z).length()) * 0.7, -0.2, 0.6), randf_range(-0.10, 0.28))
		else:
			_vers = Vector3(randf_range(-0.9, 0.9), randf_range(-0.15, 0.25), randf_range(-0.15, 0.15))
	_cap = _cap.lerp(_vers, 1.0 - exp(-delta * 20.0))
