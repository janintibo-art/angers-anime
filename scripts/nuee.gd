extends Node3D
## Une foule de pigeons (piquet.gd) : posés, ils picorent, se tournent et sautillent ; quand le roi passe trop près, ils s'envolent et se
## reposent ailleurs ; à la haie d'honneur, ils traversent le pont en arches, d'un parapet à l'autre. Chacun est une ligne de MultiMesh :
## quatre robes, trois poses (posé, ailes levées, ailes baissées), douze appels en tout, et rien quand le roi est loin.

const Modeles := preload("res://scripts/modeles.gd")
const Equipement := preload("res://scripts/equipement.gd")
const Sons := preload("res://scripts/sons.gd")
const ROBES := [Color("a3adc2"), Color("8f8a9c"), Color("c9b196"), Color("eeeae4")]
const POSES := ["syndicat_biset", "syndicat_vol_haut", "syndicat_vol_bas"]
const PEUR := 1.35
const LOIN := 140.0


class Pigeon:
	var ici := Vector3.ZERO
	var cap := 0.0
	var vers := 0.0               # le cap qu'il va prendre
	var taille := 1.5
	var robe := 0
	var phase := 0.0
	var prochain := 0.0
	var pic := 0.0                # il picore : de 1 à 0
	var saut := 0.0
	var vol := -1.0               # en l'air : de 0 à 1, sinon négatif
	var duree := 1.0
	var haut := 2.0
	var depuis := Vector3.ZERO
	var but := Vector3.ZERO


var roi: Node3D
var pigeons: Array[Pigeon] = []
## Où ils peuvent se poser, au sol.
var places: Array = []
## Les deux bords des arches : [départ, arrivée] ; vide quand personne ne fait la haie.
var arches: Array = []
var _tas: Array = []              # robe -> pose -> MultiMesh
var _rangs := PackedInt32Array()  # combien de pigeons dans chaque pose, cette image-ci
var _a := RandomNumberGenerator.new()
var _t := 0.0
var _cache := false


func _init() -> void:
	name = "Nuee"
	_a.seed = 1789


## Pose `nombre` pigeons sur les places données, au hasard.
func peupler(p_places: Array, nombre: int) -> void:
	places = p_places
	for n in get_children():
		n.queue_free()
	_tas.clear()
	pigeons.clear()
	var combien := [0, 0, 0, 0]
	var libres := places.duplicate()
	for k in mini(nombre, places.size()):
		var p := Pigeon.new()
		var i := _a.randi() % libres.size()
		p.ici = libres[i]
		libres.remove_at(i)
		p.cap = _a.randf() * TAU
		p.vers = p.cap
		p.taille = _a.randf_range(1.25, 1.65)
		p.robe = [0, 0, 1, 1, 2, 3][_a.randi() % 6]
		p.phase = _a.randf() * TAU
		p.prochain = _a.randf() * 3.0
		combien[p.robe] += 1
		pigeons.append(p)
	var matiere := Equipement.matiere()
	for r in ROBES.size():
		var poses := []
		for nom in POSES:
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = Modeles.maillage(nom, {Modeles.BLANC: ROBES[r]})
			mm.instance_count = combien[r]
			var mi := MultiMeshInstance3D.new()
			mi.multimesh = mm
			mi.material_override = matiere
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mi.custom_aabb = AABB(Vector3(-90, -6, -90), Vector3(180, 24, 180))
			add_child(mi)
			mm.visible_instance_count = 0
			poses.append(mm)
		_tas.append(poses)
	_t = 0.0
	_cache = false


func _process(delta: float) -> void:
	if pigeons.is_empty() or not is_visible_in_tree():
		return
	var ou := to_local(roi.global_position) if roi else Vector3.ZERO
	var loin := ou.length() > LOIN
	if loin != _cache:
		_cache = loin
		for n in get_children():
			(n as Node3D).visible = not loin
	if loin:
		return
	_t += delta
	var partis := 0
	_rangs.resize(ROBES.size() * 3)
	_rangs.fill(0)
	for p in pigeons:
		if p.vol >= 0.0:
			_voler(p, delta)
		else:
			if Vector2(p.ici.x - ou.x, p.ici.z - ou.z).length_squared() < PEUR * PEUR and absf(p.ici.y - ou.y) < 1.5 and arches.is_empty():
				if _s_envoler(p, ou):
					partis += 1
			_vivre(p, delta)
		_poser(p)
	for k in _rangs.size():
		(_tas[k / 3][k % 3] as MultiMesh).visible_instance_count = _rangs[k]
	if partis > 0:
		Sons.jouer_ici("envol", to_global(ou), -9.0 + minf(partis, 5.0), 9.0)


func _vivre(p: Pigeon, delta: float) -> void:
	p.prochain -= delta
	if p.prochain <= 0.0:
		p.prochain = _a.randf_range(0.6, 3.6)
		if not arches.is_empty():
			_faire_une_arche(p)
			return
		match _a.randi() % 5:
			0, 1:
				p.pic = 1.0
			2:
				p.saut = 1.0
			_:
				p.vers = p.cap + _a.randf_range(-1.6, 1.6)
	p.cap = lerp_angle(p.cap, p.vers, 1.0 - exp(-delta * 12.0))
	p.pic = maxf(p.pic - delta * 1.6, 0.0)
	p.saut = maxf(p.saut - delta * 3.6, 0.0)


func _voler(p: Pigeon, delta: float) -> void:
	p.vol += delta / p.duree
	if p.vol >= 1.0:
		p.vol = -1.0
		p.ici = p.but
		p.prochain = _a.randf_range(0.15, 0.9) if not arches.is_empty() else _a.randf_range(0.5, 3.0)
		return
	p.ici = p.depuis.lerp(p.but, p.vol) + Vector3(0, 4.0 * p.haut * p.vol * (1.0 - p.vol), 0)
	var d := p.but - p.depuis
	p.cap = lerp_angle(p.cap, atan2(-d.x, -d.z), 1.0 - exp(-delta * 9.0))
	p.vers = p.cap


func _partir(p: Pigeon, but: Vector3, haut: float, vitesse: float) -> void:
	p.depuis = p.ici
	p.but = but
	p.haut = haut
	p.duree = maxf(p.ici.distance_to(but) / vitesse, 0.9)
	p.vol = 0.0


## Il file du côté où le roi n'est pas, vers une place libre à quelques mètres.
func _s_envoler(p: Pigeon, ou: Vector3) -> bool:
	for essai in 8:
		var but: Vector3 = places[_a.randi() % places.size()]
		var d := but.distance_to(p.ici)
		if d > 3.0 and d < 16.0 and but.distance_to(ou) > 3.0:
			_partir(p, but, _a.randf_range(1.3, 2.4), _a.randf_range(4.5, 6.0))
			return true
	return false


func _faire_une_arche(p: Pigeon) -> void:
	var a: Array = arches[_a.randi() % arches.size()]
	var but: Vector3 = a[0] if p.ici.distance_squared_to(a[0]) > p.ici.distance_squared_to(a[1]) else a[1]
	_partir(p, but, _a.randf_range(2.6, 3.9), _a.randf_range(5.0, 6.5))


## Tout le monde rejoint sa place, à la fin de la haie.
func se_reposer() -> void:
	arches = []
	for p in pigeons:
		if p.vol < 0.0:
			_partir(p, places[_a.randi() % places.size()], _a.randf_range(1.2, 2.4), 5.5)


func _poser(p: Pigeon) -> void:
	var pose := 0
	var penche := 0.0
	var monte := 0.0
	if p.vol >= 0.0:
		pose = 1 if fposmod(_t * 8.0 + p.phase, 1.0) < 0.5 else 2
		penche = clampf(0.45 - p.vol, -0.35, 0.45) * 1.1
		monte = 0.05 if pose == 2 else 0.0
	else:
		penche = -0.85 * absf(sin(p.pic * PI * 2.0)) * minf(p.pic * 4.0, 1.0)
		monte = 0.09 * sin(p.saut * PI)
	var base := Basis(Vector3.UP, p.cap) * Basis(Vector3.RIGHT, penche)
	var t := Transform3D(base.scaled(Vector3.ONE * p.taille), p.ici + Vector3(0, monte, 0))
	# Chaque pose ne dessine que ceux qui la tiennent.
	var mm: MultiMesh = _tas[p.robe][pose]
	mm.set_instance_transform(_rangs[p.robe * 3 + pose], t)
	_rangs[p.robe * 3 + pose] += 1
