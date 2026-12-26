extends Node
## Une sculpture qui parle. Le jour, c'est du chêne : les yeux clos, pas un copeau ne bouge. Quand le soir tombe, les paupières
## se lèvent comme des volets, la tête tourne cran par cran, la mâchoire claque sur les mots. Les morceaux viennent de
## outils/blender/maison_adam.py ; le reste du jeu lui parle comme à un pigeon (pigeon.gd : mine, ouverture, cible).

const Pigeon := preload("res://scripts/pigeon.gd")
const Sons := preload("res://scripts/sons.gd")
## Un cran de son cou, en radians, et le temps qu'il met à passer d'un cran au suivant.
const CRAN := 0.075
const TEMPS_DU_CRAN := 0.045

var modele: Node3D
var cible: Node3D
var ouverture := 0.0
## De 0 (du bois) à 1 (tout à fait réveillée).
var eveil := 0.0
var reveillee := false:
	set(oui):
		if oui != reveillee:
			reveillee = oui
			_sursaut = 0.7 if oui else 0.0
var _mine: Array = Pigeon.MINES[""]
var _repos := {}
var _morceaux := {}
var _cap := Vector2.ZERO        # lacet et tangage de la tête, en crans entiers
var _vers := Vector2.ZERO
var _prochain_cran := 0.0
var _prochain_regard := 0.0
var _sursaut := 0.0
var _t := randf() * 20.0
var _ouvert := 0.0
var _paupiere := 1.0
var _sourcil := Vector2.ZERO
var _geste := 0.0


func _ready() -> void:
	modele = get_parent()
	for nom in ["tete", "machoire", "paupiere_G", "paupiere_D", "sourcil_G", "sourcil_D", "bras"]:
		var n := modele.find_child(nom, true, false) as Node3D
		if n:
			_morceaux[nom] = n
			_repos[nom] = n.transform
	_fermer(1.0)


## Un morceau qu'on montre ou qu'on cache : l'indice laissé par le voleur, le troisième grelot.
func montrer(morceau: String, oui: bool) -> void:
	var n := modele.find_child(morceau, true, false) as Node3D
	if n:
		n.visible = oui


func mine(humeur: String) -> void:
	_mine = Pigeon.MINES.get(humeur, Pigeon.MINES[""])


func _process(delta: float) -> void:
	if not modele.is_visible_in_tree() or (not reveillee and eveil <= 0.0):
		return
	_t += delta
	eveil = move_toward(eveil, 1.0 if reveillee else 0.0, delta * 1.4)
	_sursaut = maxf(_sursaut - delta, 0.0)
	_tourner_la_tete(delta)
	_ouvert = lerpf(_ouvert, ouverture * eveil, 1.0 - exp(-delta * 30.0))
	var frisson := 0.03 * sin(_t * 61.0) * minf(_sursaut * 3.0, 1.0)
	_poser("tete", Basis.from_euler(Vector3((_cap.y * CRAN - 0.05 * _ouvert), _cap.x * CRAN + frisson, 0.0)))
	_poser("machoire", Basis(Vector3.RIGHT, 0.46 * _ouvert))
	var ferme: float = maxf(float(_mine[0]) * 0.8, smoothstep(0.10, 0.02, absf(fmod(_t, 3.7) - 1.9)))
	_paupiere = lerpf(_paupiere, lerpf(1.0, ferme, eveil), 1.0 - exp(-delta * 22.0))
	_fermer(_paupiere)
	_sourcil = _sourcil.lerp(Vector2(_mine[1], _mine[2]) * eveil, 1.0 - exp(-delta * 12.0))
	for c in [["sourcil_G", 1.0], ["sourcil_D", -1.0]]:
		_poser(c[0], Basis(Vector3.BACK, c[1] * _sourcil.x * 0.7), Vector3(0, 0.014 * _sourcil.y, 0))
	# Le bras appuie sur les mots ; entre deux, il respire.
	_geste = lerpf(_geste, 0.0 if ouverture < 0.02 else 0.55 + 0.45 * sin(_t * 5.0), 1.0 - exp(-delta * 7.0))
	_poser("bras", Basis.from_euler(Vector3(-0.16 * _geste, 0.05 * sin(_t * 1.1) * eveil, (0.02 * sin(_t * 1.6) + 0.10 * _geste) * eveil)))


func _fermer(part: float) -> void:
	for nom in ["paupiere_G", "paupiere_D"]:
		_poser(nom, Basis.from_scale(Vector3(1.0, maxf(part, 0.03), 1.0)))


func _poser(nom: String, tour: Basis, saut := Vector3.ZERO) -> void:
	if _morceaux.has(nom):
		var r: Transform3D = _repos[nom]
		(_morceaux[nom] as Node3D).transform = Transform3D(r.basis * tour, r.origin + r.basis * saut)


## Un cou de chêne ne glisse pas : il saute d'un cran à l'autre, en grinçant.
func _tourner_la_tete(delta: float) -> void:
	_prochain_regard -= delta
	if _prochain_regard <= 0.0:
		_prochain_regard = randf_range(0.8, 2.6)
		if not reveillee:
			_vers = Vector2.ZERO
		elif is_instance_valid(cible):
			var d := modele.to_local(cible.global_position) - Vector3(0, 0.85, 0)
			_vers = Vector2(clampf(atan2(-d.x, -d.z), -0.95, 0.95), clampf(atan2(d.y, Vector2(d.x, d.z).length()) * 0.8, -0.55, 0.35))
		else:
			_vers = Vector2(randf_range(-0.6, 0.6), randf_range(-0.35, 0.10))
		_vers = (_vers / CRAN).round()
		if _vers.distance_to(_cap) > 4.0 and _morceaux.has("tete"):
			Sons.jouer_ici("planche_grince", (_morceaux["tete"] as Node3D).global_position, -17.0, 5.0)
	_prochain_cran -= delta
	if _prochain_cran <= 0.0 and _cap != _vers:
		_prochain_cran = TEMPS_DU_CRAN
		_cap += Vector2(signf(_vers.x - _cap.x), signf(_vers.y - _cap.y))
