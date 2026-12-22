extends Node3D
## La nuit, quelques vraies lampes : les réverbères les plus proches du joueur éclairent pour de bon les murs, les
## passants et le roi. Tous les autres n'ont que leur halo peint (principal.gd, `_halos`). Leur nombre dépend de la
## qualité ; aucune sur téléphone ni sur Quest.

const CASE := 40.0
const PORTEE := 11.0
const LOIN := 46.0
const FORCE := 1.5
const TEINTE := Color(1.0, 0.76, 0.44)

var joueur: Node3D
var allumees := false
var _lampes: Array[OmniLight3D] = []
var _ou: Array[Vector3] = []            # le réverbère que chacune éclaire, ou INF
var _cases := {}                         # case de 40 m -> { quartier : places }
var _dans := 0.0


func preparer(nombre: int) -> void:
	for k in nombre:
		var l := OmniLight3D.new()
		l.light_color = TEINTE
		l.light_energy = 0.0
		l.omni_range = PORTEE
		l.omni_attenuation = 0.9
		l.light_specular = 0.0
		l.shadow_enabled = false
		l.visible = false
		add_child(l)
		_lampes.append(l)
		_ou.append(Vector3.INF)


func ajouter(quartier: String, places: PackedVector3Array) -> void:
	for p in places:
		var c := _case(p)
		if not _cases.has(c):
			_cases[c] = {}
		if not _cases[c].has(quartier):
			_cases[c][quartier] = PackedVector3Array()
		_cases[c][quartier].append(p)


func retirer(quartier: String) -> void:
	for c in _cases.keys():
		_cases[c].erase(quartier)
		if _cases[c].is_empty():
			_cases.erase(c)


func _case(p: Vector3) -> Vector2i:
	return Vector2i(floori(p.x / CASE), floori(p.z / CASE))


func _process(delta: float) -> void:
	if joueur == null or _lampes.is_empty():
		return
	_dans -= delta
	if _dans <= 0.0:
		_dans = 0.3
		_choisir()
	for k in _lampes.size():
		var l := _lampes[k]
		var but := FORCE if allumees and _ou[k] != Vector3.INF else 0.0
		if but > 0.0 and l.position != _ou[k]:
			if l.light_energy <= 0.01:
				l.position = _ou[k]
			else:
				but = 0.0                       # elle s'éteint ici avant de se rallumer là-bas
		l.light_energy = move_toward(l.light_energy, but, delta * 3.0)
		l.visible = l.light_energy > 0.01


## Les réverbères les plus proches ; une lampe déjà placée sur l'un d'eux y reste.
func _choisir() -> void:
	var ici := joueur.global_position
	var proches := []
	if allumees:
		var c := _case(ici)
		for dx in [-1, 0, 1]:
			for dz in [-1, 0, 1]:
				for places in (_cases.get(c + Vector2i(dx, dz), {}) as Dictionary).values():
					for p in places:
						var d := ici.distance_to(p)
						if d < LOIN:
							proches.append([d, p])
	proches.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	proches.resize(mini(proches.size(), _lampes.size()))
	var places := proches.map(func(q: Array) -> Vector3: return q[1])
	for k in _ou.size():
		if _ou[k] in places:
			places.erase(_ou[k])
		else:
			_ou[k] = Vector3.INF
	for k in _ou.size():
		if _ou[k] == Vector3.INF and not places.is_empty():
			_ou[k] = places.pop_front()
