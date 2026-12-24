extends RefCounted
## Aller à pied d'un point à un autre par les rues : tout le réseau d'Angers à Mûrs-Érigné, parcouru d'avance dans le jeu
## contre les vrais murs (donnees/rues.bin, outils/carte/verifier_rues.gd). Le fil d'or et la carte s'en servent.

const Paquet := preload("res://scripts/paquet.gd")
const Relief := preload("res://scripts/relief.gd")
const FICHIER := "res://donnees/rues.bin"
const CASE := 200.0
const MARGE := 45.0
## Ce qui se contourne sans cacher la rue.
const PETITS := ["MobilierCollision", "ArbresCollision", "Bornes"]
## De combien une rue peut être plus loin que la plus proche, et rester la bonne (recaler).
const DOUTE := 14.0

static var _astar: AStar2D = null
static var _noeuds := PackedVector3Array()
static var _aretes := PackedInt32Array()       # cinq nombres par tronçon : deux nœuds, un nom, premier point, combien
static var _points := PackedByteArray()
static var _entre := {}                        # paire de nœuds -> tronçon
static var _cases := {}                        # carré de 200 m -> les tronçons qui passent à moins de MARGE
static var _noms := []
static var _tache := -1


## Lit le réseau dans un fil à part : la première recherche n'attend pas.
static func preparer() -> void:
	if _astar == null and _tache < 0:
		_tache = WorkerThreadPool.add_task(_lire, false, "Rues")


static func pret() -> bool:
	return _astar != null or (_tache >= 0 and WorkerThreadPool.is_task_completed(_tache))


static func _attendre() -> bool:
	preparer()
	if _tache >= 0:
		WorkerThreadPool.wait_for_task_completion(_tache)
		_tache = -1
	return _astar != null


static func _lire() -> void:
	var p := Paquet.new()
	if not p.ouvrir(FICHIER):
		return
	_noeuds = p.octets("noeuds").to_vector3_array()
	_aretes = p.octets("aretes").to_int32_array()
	_points = p.octets("points")
	_noms = p.table["noms_"]
	var a := AStar2D.new()
	a.reserve_space(_noeuds.size())
	for k in _noeuds.size():
		a.add_point(k, Vector2(_noeuds[k].x, _noeuds[k].z))
	for k in _aretes.size() / 5:
		var i := _aretes[5 * k]
		var j := _aretes[5 * k + 1]
		if i == j:
			continue
		_ranger(k, _noeuds[i], _noeuds[j])
		var cle := mini(i, j) * 100000 + maxi(i, j)
		# Deux rues entre les mêmes carrefours : on garde la plus directe.
		if _entre.has(cle) and _aretes[5 * int(_entre[cle]) + 4] <= _aretes[5 * k + 4]:
			continue
		_entre[cle] = k
		a.connect_points(i, j)
	_astar = a


## Met un tronçon dans les carrés dont il s'approche.
static func _ranger(k: int, a: Vector3, b: Vector3) -> void:
	for x in range(floori((minf(a.x, b.x) - MARGE) / CASE), floori((maxf(a.x, b.x) + MARGE) / CASE) + 1):
		for z in range(floori((minf(a.z, b.z) - MARGE) / CASE), floori((maxf(a.z, b.z) + MARGE) / CASE) + 1):
			if not _cases.has(Vector2i(x, z)):
				_cases[Vector2i(x, z)] = []
			_cases[Vector2i(x, z)].append(k)


## Les points d'un tronçon, du nœud `depart` à l'autre bout.
static func _tracer(k: int, depart: int) -> PackedVector3Array:
	var o := _noeuds[_aretes[5 * k]]
	var premier := _aretes[5 * k + 3]
	var res := PackedVector3Array()
	for n in _aretes[5 * k + 4]:
		var d := (premier + n) * 6
		res.append(o + Vector3(_points.decode_s16(d) / 20.0, _points.decode_s16(d + 2) / 50.0, _points.decode_s16(d + 4) / 20.0))
	if _aretes[5 * k] != depart:
		res.reverse()
	return res


## À quelle distance passe ce tronçon, en ligne droite d'un carrefour à l'autre.
static func _a_cote(k: int, p: Vector2) -> float:
	var i := _noeuds[_aretes[5 * k]]
	var j := _noeuds[_aretes[5 * k + 1]]
	return Geometry2D.get_closest_point_to_segment(p, Vector2(i.x, i.z), Vector2(j.x, j.z)).distance_to(p)


## Les rues autour d'un point, la plus proche d'abord : [distance, tronçon, après lequel de ses points, ce point].
static func _voisins(p: Vector3) -> Array:
	var ici := Vector2(p.x, p.z)
	var pres := []
	var milieu := Vector2i(floori(p.x / CASE), floori(p.z / CASE))
	for anneau in 24:
		var vus := {}
		for x in range(-anneau, anneau + 1):
			for z in range(-anneau, anneau + 1):
				if maxi(absi(x), absi(z)) == anneau:
					for k in _cases.get(milieu + Vector2i(x, z), []):
						vus[k] = true
		for k in vus:
			pres.append([_a_cote(k, ici), k])
		if not pres.is_empty():
			break
	pres.sort()
	var l := []
	for x in pres.slice(0, 24):
		var t := _tracer(x[1], _aretes[5 * x[1]])
		var mieux := [INF]
		for n in t.size() - 1:
			var q := Geometry3D.get_closest_point_to_segment(p, t[n], t[n + 1])
			# Sur un pont, on reste sur le pont : la rue d'en dessous compte pour loin.
			var d := Vector2(q.x - p.x, q.z - p.z).length() + absf(q.y - p.y) * 2.0
			if d < mieux[0]:
				mieux = [d, x[1], n, q]
		if mieux.size() > 1:
			l.append(mieux)
	l.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	return l


## Où rejoindre les rues : le point le plus proche qu'aucun mur ne cache, si on peut le savoir. Vide au milieu de nulle part.
static func _accroche(p: Vector3, espace: PhysicsDirectSpaceState3D) -> Array:
	var l := _voisins(p)
	if espace:
		for x in l.slice(0, 10):
			if _se_voient(p, x[3], espace):
				return x
	return l[0] if not l.is_empty() else []


## Aucun mur entre les deux. Un banc, un arbre ou un tram ne comptent pas.
static func _se_voient(a: Vector3, b: Vector3, espace: PhysicsDirectSpaceState3D) -> bool:
	var r := PhysicsRayQueryParameters3D.create(a + Vector3(0, 1.0, 0), b + Vector3(0, 1.0, 0), 1)
	for essai in 6:
		var t := espace.intersect_ray(r)
		if t.is_empty():
			return true
		if not (t["collider"] is AnimatableBody3D or String((t["collider"] as Node).name) in PETITS):
			return false
		r.exclude = r.exclude + [t["rid"]]
	return false


## Du point d'accroche jusqu'à ce bout de son tronçon.
static func _bout(x: Array, noeud: int) -> PackedVector3Array:
	var t := _tracer(x[1], _aretes[5 * x[1]])
	var res := PackedVector3Array([x[3]])
	var suite := range(x[2], -1, -1) if noeud == _aretes[5 * x[1]] else range(x[2] + 1, t.size())
	for n in suite:
		res.append(t[n])
	return res


## Le chemin à pied, en points posés sur le sol. Vide si l'on ne peut pas y aller.
static func trouver(depart: Vector3, arrivee: Vector3, espace: PhysicsDirectSpaceState3D = null) -> PackedVector3Array:
	var res := PackedVector3Array()
	if not _attendre():
		return res
	if Vector2(depart.x - arrivee.x, depart.z - arrivee.z).length() < 25.0 and (espace == null or _se_voient(depart, arrivee, espace)):
		return PackedVector3Array([depart, arrivee])
	var a := _accroche(depart, espace)
	var b := _accroche(arrivee, espace)
	if a.is_empty() or b.is_empty():
		return res
	var entre := _relier(a, b)
	if entre.is_empty():
		return res
	res.append(depart)
	res.append_array(entre)
	res.append(arrivee)
	return res


## D'un point de rue à un autre, par les rues.
static func _relier(a: Array, b: Array) -> PackedVector3Array:
	var res := PackedVector3Array()
	if a[1] == b[1]:
		# La même rue, d'un numéro à l'autre.
		var t := _tracer(a[1], _aretes[5 * a[1]])
		res.append(a[3])
		for n in range(a[2] + 1, b[2] + 1) if b[2] >= a[2] else range(a[2], b[2], -1):
			res.append(t[n])
		res.append(b[3])
		return res
	# Deux carrefours provisoires, au milieu de leurs rues.
	var n := _noeuds.size()
	for q in [[n, a], [n + 1, b]]:
		_astar.add_point(q[0], Vector2(q[1][3].x, q[1][3].z))
		_astar.connect_points(q[0], _aretes[5 * q[1][1]])
		_astar.connect_points(q[0], _aretes[5 * q[1][1] + 1])
	var noeuds := _astar.get_id_path(n, n + 1)
	_astar.remove_point(n)
	_astar.remove_point(n + 1)
	if noeuds.size() < 3:
		return res
	res.append_array(_bout(a, noeuds[1]))
	for k in range(1, noeuds.size() - 2):
		var cle := mini(noeuds[k], noeuds[k + 1]) * 100000 + maxi(noeuds[k], noeuds[k + 1])
		res.append_array(_tracer(_entre[cle], noeuds[k]).slice(1))
	var fin := _bout(b, noeuds[noeuds.size() - 2])
	fin.reverse()
	res.append_array(fin.slice(1))
	return res


## À combien de mètres passe la rue la plus proche ; INF loin de tout.
static func a_cote_d_une_rue(p: Vector3) -> float:
	var l := _voisins(p) if _attendre() else []
	return INF if l.is_empty() else Vector2(l[0][3].x - p.x, l[0][3].z - p.z).length()


## Le chemin d'un marcheur parti de `ici`, que son téléphone croit maintenant en `la`. Entre deux hauts murs, le GPS se trompe
## de dix mètres : la rue la plus proche n'est pas toujours la bonne. On préfère celle où l'on va tout droit, sans faire le tour
## du pâté de maisons. Vide si rien ne convient à moins de `au_plus` mètres du point.
static func recaler(ici: Vector3, la: Vector3, espace: PhysicsDirectSpaceState3D, au_plus := INF) -> PackedVector3Array:
	var res := PackedVector3Array()
	if not _attendre():
		return res
	var a := _accroche(ici, espace)
	var l := _voisins(la)
	if a.is_empty() or l.is_empty() or l[0][0] > au_plus:
		return res
	var note := INF
	for b: Array in l.slice(0, 8):
		if b[0] > minf(l[0][0] + DOUTE, au_plus):
			break
		var droit := Vector2(b[3].x - ici.x, b[3].z - ici.z).length()
		if b[0] + 0.3 * droit >= note:
			continue
		var t := _relier(a, b)
		if t.is_empty():
			continue
		var n := float(b[0]) + 0.3 * droit + 0.5 * maxf(longueur(t) + ici.distance_to(t[0]) - droit, 0.0)
		if n < note:
			note = n
			res = t
	# Inutile de passer d'abord au milieu de la chaussée.
	while res.size() > 1 and _se_voient(ici, res[1], espace) and ici.distance_to(res[1]) < 12.0:
		res = res.slice(1)
	return res


static func longueur(t: PackedVector3Array) -> float:
	var l := 0.0
	for k in t.size() - 1:
		l += t[k].distance_to(t[k + 1])
	return l


## Les bouts de rue dont le milieu est dans ce rectangle : [début, fin]. Vide tant que le réseau n'est pas lu.
static func morceaux(r: Rect2) -> Array:
	var l := []
	if _astar == null:
		return l
	var vus := {}
	for x in range(floori(r.position.x / CASE), floori(r.end.x / CASE) + 1):
		for z in range(floori(r.position.y / CASE), floori(r.end.y / CASE) + 1):
			for k in _cases.get(Vector2i(x, z), []):
				if vus.has(k):
					continue
				vus[k] = true
				var t := _tracer(k, _aretes[5 * k])
				for n in t.size() - 1:
					if r.has_point(Vector2(t[n].x + t[n + 1].x, t[n].z + t[n + 1].z) * 0.5):
						l.append([t[n], t[n + 1]])
	return l


## La rue où l'on se trouve, ou un nom vide au milieu des champs.
static func rue(p: Vector3, a_moins_de := 45.0) -> String:
	if not _attendre():
		return ""
	var nom := ""
	var mieux := a_moins_de
	for k in _cases.get(Vector2i(floori(p.x / CASE), floori(p.z / CASE)), []):
		if _noms[_aretes[5 * k + 2]] == "":
			continue
		var d := _a_cote(k, Vector2(p.x, p.z))
		if d < mieux:
			mieux = d
			nom = _noms[_aretes[5 * k + 2]]
	return nom
