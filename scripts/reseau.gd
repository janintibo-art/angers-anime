extends RefCounted
## Le réseau de transports (donnees/reseau.json, fabriqué par outils/transports/fabriquer_reseau.py,
## puis prolongé jusqu'à Mûrs-Érigné par etendre_reseau.py) : graphe des rues avec leurs sens uniques,
## boucles des bus, lignes de tram, stations de taxis.
## Calcule des trajets qu'un véhicule peut suivre : à droite de la chaussée, virages arrondis,
## vitesse réduite dans les courbes.

const Relief := preload("res://scripts/relief.gd")
const FICHIER := "res://donnees/reseau.json"
## Le coût au mètre à partir duquel une rue est un passage étroit, que les voitures évitent (fabriquer_reseau.py : vingt fois
## le coût de sa classe, qui ne dépasse pas 9).
const ETROITE := 20.0
## Les rues sont rangées par cases de cette taille (mètres) : on ne regarde que celles d'à côté.
const CASE := 80.0
## Accélération et freinage des véhicules (m/s²), et ce qu'ils supportent dans les virages.
const ELAN := 1.3
const FREIN := 2.0
const VIRAGE := 2.4
const ALLURE_MIN := 2.4

static var _donnees := {}
static var _graphe: Graphe = null
static var _bus := {}            # clé de la ligne -> Trajet
static var _cases := {}          # case -> rues qui la traversent (rang dans « rues »)
static var _milieux := {}        # case -> rues dont le milieu s'y trouve


## Plus court chemin dans le graphe : le coût d'une rue dépend de sa taille.
class Graphe:
	extends AStar2D
	var couts := {}        # [de, vers] -> coût
	var rues := {}         # [de, vers] -> rue signée (numéro à partir de 1, négatif = à rebours)

	func _compute_cost(de: int, vers: int) -> float:
		return couts.get(Vector2i(de, vers), 1000000.0)

	func _estimate_cost(de: int, vers: int) -> float:
		return get_point_position(de).distance_to(get_point_position(vers))

	func relier(de: int, vers: int, cout: float, rue: int) -> void:
		var cle := Vector2i(de, vers)
		if cout < float(couts.get(cle, INF)):
			couts[cle] = cout
			rues[cle] = rue
			connect_points(de, vers, false)


## Un trajet prêt à suivre : un point par mètre, et l'allure possible à chaque mètre.
class Trajet:
	extends RefCounted
	var points := PackedVector3Array()
	var allure := PackedFloat32Array()
	var longueur := 0.0
	var ferme := false
	var ligne := ""        # la ligne de bus dont c'est la boucle

	func _rang(i: int) -> int:
		return posmod(i, points.size()) if ferme else clampi(i, 0, points.size() - 1)

	## Position (au sol) et direction (à plat) à la distance d, comme Chemin.a() dans vie.gd.
	func a(d: float) -> Array:
		if ferme:
			d = fposmod(d, longueur)
		else:
			d = clampf(d, 0.0, longueur)
		var pas := longueur / float(points.size() if ferme else points.size() - 1)
		var i := int(d / pas)
		var p := points[_rang(i)]
		var q := points[_rang(i + 1)]
		if p.is_equal_approx(q):
			p = points[_rang(i - 1)]
			return [q, Vector3(q.x - p.x, 0.0, q.z - p.z).normalized()]
		return [p.lerp(q, d / pas - i), Vector3(q.x - p.x, 0.0, q.z - p.z).normalized()]

	func allure_a(d: float) -> float:
		var pas := longueur / float(points.size() if ferme else points.size() - 1)
		return allure[_rang(int(d / pas))]

	## Distance, le long du trajet, du point le plus proche de p ; cherchée autour de `vers` si donnée.
	func projeter(p: Vector2, vers := -1.0, marge := 80.0) -> float:
		var pas := longueur / float(points.size() if ferme else points.size() - 1)
		var debut := 0 if vers < 0.0 else int((vers - marge) / pas)
		var fin := points.size() if vers < 0.0 else int((vers + marge) / pas)
		var mieux := INF
		var place := 0
		for i in range(debut, fin):
			var q := points[_rang(i)]
			var d := p.distance_squared_to(Vector2(q.x, q.z))
			if d < mieux:
				mieux = d
				place = _rang(i)
		return place * pas


static func donnees() -> Dictionary:
	if _donnees.is_empty():
		var f := FileAccess.open(FICHIER, FileAccess.READ)
		var d = JSON.parse_string(f.get_as_text()) if f else null
		if d is Dictionary:
			_donnees = d
		else:
			push_error("Réseau introuvable : " + FICHIER)
	return _donnees


static func graphe() -> Graphe:
	if _graphe == null:
		_graphe = Graphe.new()
		var noeuds: Array = donnees().get("noeuds", [])
		_graphe.reserve_space(maxi(noeuds.size() / 2, 1))
		for i in range(0, noeuds.size(), 2):
			_graphe.add_point(i / 2, Vector2(noeuds[i], noeuds[i + 1]))
		var rues: Array = donnees().get("rues", [])
		for k in rues.size():
			var r: Array = rues[k]
			var cout := _longueur(r) * float(r[5])
			if int(r[2]) >= 0:
				_graphe.relier(int(r[0]), int(r[1]), cout, k + 1)
			if int(r[2]) <= 0:
				_graphe.relier(int(r[1]), int(r[0]), cout, -(k + 1))
	return _graphe


static var _fermees := []        # les rues barrées (piquet.gd), numérotées à partir de 1


## Barre ces rues : plus aucun trajet nouveau n'y passe. Une liste vide rouvre tout. Personne ne doit être en train de chercher son chemin.
static func fermer(liste: Array) -> void:
	var g := graphe()
	for sens in 2:
		for k: int in (_fermees if sens == 0 else liste):
			var r: Array = donnees()["rues"][k - 1]
			for de_vers: Vector2i in [Vector2i(r[0], r[1]), Vector2i(r[1], r[0])]:
				if absi(int(g.rues.get(de_vers, 0))) != k:
					continue
				if sens == 0:
					g.connect_points(de_vers.x, de_vers.y, false)
				elif g.are_points_connected(de_vers.x, de_vers.y, false):
					g.disconnect_points(de_vers.x, de_vers.y, false)
	_fermees = liste.duplicate()


static func est_fermee(rue: int) -> bool:
	return absi(rue) in _fermees


static func _case(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / CASE), floori(z / CASE))


## Range les rues par cases, une fois pour toutes. Une rue figure aussi dans les cases que seul le bord
## de sa chaussée touche.
static func _ranger_les_rues() -> void:
	if not _cases.is_empty():
		return
	var rues: Array = donnees()["rues"]
	for k in rues.size():
		var r: Array = rues[k]
		var bord := float(r[3]) * 0.5 + 1.0
		for i in range(11, r.size(), 2):
			var a := _case(minf(r[i - 2], r[i]) - bord, minf(r[i - 1], r[i + 1]) - bord)
			var b := _case(maxf(r[i - 2], r[i]) + bord, maxf(r[i - 1], r[i + 1]) + bord)
			for x in range(a.x, b.x + 1):
				for z in range(a.y, b.y + 1):
					var c := Vector2i(x, z)
					if not _cases.has(c):
						_cases[c] = PackedInt32Array()
					var la: PackedInt32Array = _cases[c]
					if la.is_empty() or la[-1] != k:
						la.append(k)
						_cases[c] = la
		var m := 9 + ((r.size() - 9) / 4) * 2
		var milieu := _case(r[m], r[m + 1])
		if not _milieux.has(milieu):
			_milieux[milieu] = PackedInt32Array()
		var ici: PackedInt32Array = _milieux[milieu]
		ici.append(k)
		_milieux[milieu] = ici


static func longueur_de(signee: int) -> float:
	return _longueur(donnees()["rues"][absi(signee) - 1])


static func _longueur(rue: Array) -> float:
	var l := 0.0
	for i in range(11, rue.size(), 2):
		l += Vector2(rue[i] - rue[i - 2], rue[i + 1] - rue[i - 1]).length()
	return l


## Les points d'une rue, dans le sens où on la parcourt.
static func points_de(signee: int) -> PackedVector2Array:
	var r: Array = donnees()["rues"][absi(signee) - 1]
	var res := PackedVector2Array()
	for i in range(9, r.size(), 2):
		res.append(Vector2(r[i], r[i + 1]))
	if signee < 0:
		res.reverse()
	return res


static func debut_de(signee: int) -> int:
	var r: Array = donnees()["rues"][absi(signee) - 1]
	return int(r[0] if signee > 0 else r[1])


static func fin_de(signee: int) -> int:
	return debut_de(-signee)


static func nom_de(signee: int) -> String:
	return String(donnees()["noms"][int(donnees()["rues"][absi(signee) - 1][6])])


## Rues à prendre pour aller du bout de `depart` au début de `arrivee`, sans demi-tour sur place.
static func itineraire(depart: int, arrivee: int) -> PackedInt32Array:
	var g := graphe()
	var interdits := []
	for s in [depart, arrivee]:
		if g.are_points_connected(fin_de(s), debut_de(s), false):
			g.disconnect_points(fin_de(s), debut_de(s), false)
			interdits.append(s)
	var noeuds := g.get_id_path(fin_de(depart), debut_de(arrivee))
	for s in interdits:
		g.connect_points(fin_de(s), debut_de(s), false)
	if noeuds.is_empty():
		noeuds = g.get_id_path(fin_de(depart), debut_de(arrivee))
	var res := PackedInt32Array()
	for i in range(1, noeuds.size()):
		res.append(int(g.rues[Vector2i(noeuds[i - 1], noeuds[i])]))
	return res


## La rue la plus proche d'un point et la distance le long de cette rue : [rue signée, distance].
## Dans une rue à double sens, on prend le côté du trottoir où se trouve le point.
static func rue_proche(p: Vector2) -> Array:
	_ranger_les_rues()
	var rues: Array = donnees()["rues"]
	var mieux := INF
	var res := [1, 0.0]
	var ici := _case(p.x, p.y)
	var vues := {}
	for anneau in 40:
		# Plus aucune case plus lointaine ne peut contenir une rue plus proche.
		if mieux < pow(maxf(anneau - 1, 0) * CASE, 2):
			break
		for x in range(ici.x - anneau, ici.x + anneau + 1):
			for z in range(ici.y - anneau, ici.y + anneau + 1):
				if maxi(absi(x - ici.x), absi(z - ici.y)) != anneau:
					continue
				for k in _cases.get(Vector2i(x, z), PackedInt32Array()):
					var r: Array = rues[k]
					if vues.has(k) or float(r[5]) > 8.0:
						continue   # le parvis de la gare est réservé à sa station, et rien ne passe dans les ruelles
					vues[k] = true
					var avant := 0.0
					for i in range(11, r.size(), 2):
						var a := Vector2(r[i - 2], r[i - 1])
						var b := Vector2(r[i], r[i + 1])
						var q := Geometry2D.get_closest_point_to_segment(p, a, b)
						var d := p.distance_squared_to(q)
						if d < mieux:
							mieux = d
							var sens := int(r[2])
							if sens == 0:
								sens = 1 if (b - a).cross(p - q) >= 0.0 else -1
							res = [(k + 1) * sens, avant + a.distance_to(q)]
						avant += a.distance_to(b)
					if int(res[0]) == -(k + 1):
						res[1] = avant - float(res[1])
	return res


## Ce point est-il sur la chaussée d'une rue, ou à moins de `marge` mètres d'elle (un mètre au plus) ?
## `meme_etroite` faux : sans compter les passages que les voitures évitent, trop étroits une fois les façades dessinées.
static func sur_la_chaussee(p: Vector2, marge := 0.3, meme_etroite := true) -> bool:
	_ranger_les_rues()
	for k in _cases.get(_case(p.x, p.y), PackedInt32Array()):
		var r: Array = donnees()["rues"][k]
		if not meme_etroite and float(r[5]) >= ETROITE:
			continue
		var demi := float(r[3]) * 0.5 + marge
		for i in range(11, r.size(), 2):
			var a := Vector2(r[i - 2], r[i - 1])
			var b := Vector2(r[i], r[i + 1])
			if minf(a.x, b.x) - demi > p.x or maxf(a.x, b.x) + demi < p.x or minf(a.y, b.y) - demi > p.y or maxf(a.y, b.y) + demi < p.y:
				continue
			if p.distance_squared_to(Geometry2D.get_closest_point_to_segment(p, a, b)) < demi * demi:
				return true
	return false


## Écart entre l'axe de la rue et le milieu du véhicule, vers la droite : au milieu de la voie, sans
## accrocher les murs, les arbres ni les lampadaires (largeurs libres mesurées par l'outil).
static func _place(signee: int, demi: float, range_au_trottoir := false) -> float:
	var r: Array = donnees()["rues"][absi(signee) - 1]
	var largeur := float(r[3])
	var gauche := float(r[7] if signee > 0 else r[8]) - demi - 0.25
	var droite := float(r[8] if signee > 0 else r[7]) - demi - 0.25
	# Sens unique étroit : au milieu ; sinon au milieu de la voie de droite.
	var place := 0.0 if int(r[2]) != 0 and largeur < 8.0 else largeur * 0.25
	if range_au_trottoir:
		place = largeur * 0.5 - 0.2
	if gauche + droite < 0.0:
		return (droite - gauche) * 0.5
	return clampf(place, -gauche, droite)


## Les rues d'une course, d'une station (ou d'un point de dépose) à l'autre. Chaque bout : [rue signée, distance].
static func _rues_de_la_course(depart: Array, arrivee: Array) -> PackedInt32Array:
	var liste := PackedInt32Array([int(depart[0])])
	if int(depart[0]) != int(arrivee[0]) or float(arrivee[1]) < float(depart[1]) + 4.0:
		liste.append_array(itineraire(int(depart[0]), int(arrivee[0])))
		liste.append(int(arrivee[0]))
	return liste


static func course(depart: Array, arrivee: Array) -> Trajet:
	return tracer(_rues_de_la_course(depart, arrivee), float(depart[1]), float(arrivee[1]), false, 0.95)


## Mètres à parcourir pour cette course, sans la tracer.
static func longueur_de_la_course(depart: Array, arrivee: Array) -> float:
	var res := float(arrivee[1]) - float(depart[1])
	var liste := _rues_de_la_course(depart, arrivee)
	for n in liste.size() - 1:
		res += longueur_de(liste[n])
	return res


## Rues dont le milieu se trouve entre r0 et r1 mètres d'un point (numéros à partir de 1).
static func rues_autour(p: Vector2, r0: float, r1: float) -> PackedInt32Array:
	_ranger_les_rues()
	var res := PackedInt32Array()
	var rues: Array = donnees()["rues"]
	var a := _case(p.x - r1, p.y - r1)
	var b := _case(p.x + r1, p.y + r1)
	for x in range(a.x, b.x + 1):
		for z in range(a.y, b.y + 1):
			for k in _milieux.get(Vector2i(x, z), PackedInt32Array()):
				var r: Array = rues[k]
				if float(r[5]) > 8.0:
					continue
				var i := 9 + ((r.size() - 9) / 4) * 2
				var d := p.distance_squared_to(Vector2(r[i], r[i + 1]))
				if d > r0 * r0 and d < r1 * r1:
					res.append(k + 1)
	return res


## À la campagne, une route passe devant la porte et son milieu est à cinq cents mètres. Les points des rues qui se trouvent
## entre r0 et r1 mètres d'ici, tous les trente mètres : [rue, mètres depuis son milieu, place]. La rue est numérotée dans le
## sens où l'on s'éloigne de ce milieu.
static func points_autour(p: Vector2, r0: float, r1: float) -> Array:
	_ranger_les_rues()
	var res := []
	var vues := {}
	var rues: Array = donnees()["rues"]
	var a := _case(p.x - r1, p.y - r1)
	var b := _case(p.x + r1, p.y + r1)
	for x in range(a.x, b.x + 1):
		for z in range(a.y, b.y + 1):
			for k in _cases.get(Vector2i(x, z), PackedInt32Array()):
				if vues.has(k) or float(rues[k][5]) > 8.0:
					continue
				vues[k] = true
				var pts := points_de(k + 1)
				var demi := longueur_de(k + 1) * 0.5
				var fait := 0.0
				for i in range(1, pts.size()):
					var pas := pts[i - 1].distance_to(pts[i])
					var parts := ceili(pas / 30.0)
					for n in parts:
						var u := (n + 0.5) / parts
						var la := pts[i - 1].lerp(pts[i], u)
						var sens := 1 if fait + pas * u >= demi else -1
						var d := p.distance_squared_to(la)
						if d > r0 * r0 and d < r1 * r1 and int(rues[k][2]) * sens >= 0:
							res.append([(k + 1) * sens, absf(fait + pas * u - demi), la])
					fait += pas
	return res


## Balade au hasard des carrefours, à partir d'une rue : les grands axes attirent davantage.
static func promenade(depart: int, metres: float, alea: RandomNumberGenerator) -> PackedInt32Array:
	var g := graphe()
	var res := PackedInt32Array([depart])
	var fait := 0.0
	while fait < metres and res.size() < 90:
		var ici := fin_de(res[-1])
		var choix := []
		var total := 0.0
		for vers in g.get_point_connections(ici):
			if vers == debut_de(res[-1]):
				continue
			var rue: int = g.rues[Vector2i(ici, vers)]
			var cout := float(donnees()["rues"][absi(rue) - 1][5])
			if cout > 8.0:
				continue
			total += 1.0 / (cout * cout)
			choix.append([rue, total])
		if choix.is_empty():
			choix = [[-res[-1], 0.0]]      # impasse : demi-tour
		var tirage := alea.randf() * total
		for x in choix:
			if tirage <= float(x[1]):
				res.append(int(x[0]))
				break
		fait += _longueur(donnees()["rues"][absi(res[-1]) - 1])
	return res


## Transforme une suite de rues en trajet. `debut` et `fin` : distances sur la première et la
## dernière rue. Un trajet ouvert part du trottoir de droite et s'y range à l'arrivée.
## `demi` : demi-largeur du véhicule ; `gare` faux : il est déjà en route et y reste.
static func tracer(liste: PackedInt32Array, debut: float, fin: float, ferme: bool, demi: float, gare := true) -> Trajet:
	# 1. L'axe des rues bout à bout, avec la place à tenir sur la chaussée et la vitesse permise.
	var brut := PackedVector2Array()
	var places := PackedFloat32Array()
	var vitesses := PackedFloat32Array()
	for n in liste.size():
		var r: Array = donnees()["rues"][absi(liste[n]) - 1]
		var pts := points_de(liste[n])
		if not ferme and n == liste.size() - 1:
			pts = _couper(pts, 0.0, fin)
		if not ferme and n == 0:
			pts = _couper(pts, debut, INF)
		var place := _place(liste[n], demi)
		for p in pts:
			if brut.is_empty() or brut[-1].distance_to(p) > 0.05:
				brut.append(p)
				places.append(place)
				vitesses.append(float(r[4]))
	var t := Trajet.new()
	t.ferme = ferme
	if brut.size() < 2:
		t.points = PackedVector3Array([Vector3.ZERO, Vector3.FORWARD])
		t.allure = PackedFloat32Array([1.0, 1.0])
		t.longueur = 1.0
		return t
	# 2. Un point par mètre, puis des virages arrondis (trois moyennes glissantes de 7 m).
	var axe := PackedVector2Array()
	var ecart := PackedFloat32Array()
	var vmax := PackedFloat32Array()
	_echantillonner(brut, places, vitesses, ferme, axe, ecart, vmax)
	for k in 3:
		axe = _lisser(axe, 3, ferme)
	var nb := axe.size()
	if not ferme and gare:
		# On quitte le trottoir et on y revient en une douzaine de mètres.
		var bord_depart := _place(liste[0], demi, true)
		var bord_arrivee := _place(liste[-1], demi, true)
		for i in mini(14, nb / 2):
			var f := smoothstep(2.0, 13.0, float(i))
			ecart[i] = lerpf(bord_depart, ecart[i], f)
			ecart[nb - 1 - i] = lerpf(bord_arrivee, ecart[nb - 1 - i], f)
	# 3. À droite de l'axe ; dans un virage à droite serré, on prend large comme un vrai chauffeur.
	for i in nb:
		var angle := _virage(axe, i, 4, ferme)
		if angle > 0.0:
			ecart[i] *= 1.0 - clampf(angle * 0.75, 0.0, 0.85)
	ecart = _lisser_nombres(ecart, 4, ferme)
	var voie := PackedVector2Array()
	for i in nb:
		var sens := _direction(axe, i, ferme)
		voie.append(axe[i] + Vector2(-sens.y, sens.x) * ecart[i])
	voie = _lisser(voie, 2, ferme)
	# 4. De nouveau un point par mètre, puis l'allure.
	var final := PackedVector2Array()
	var rien := PackedFloat32Array()
	var limites := PackedFloat32Array()
	_echantillonner(voie, ecart, vmax, ferme, final, rien, limites)
	nb = final.size()
	t.longueur = 0.0
	for i in nb if ferme else nb - 1:
		t.longueur += final[i].distance_to(final[(i + 1) % nb])
	for i in nb:
		t.points.append(Vector3(final[i].x, Relief.hauteur(final[i].x, final[i].y), final[i].y))
		var courbure := absf(_virage(final, i, 3, ferme)) / 6.0
		if courbure > 0.004:
			limites[i] = minf(limites[i], maxf(sqrt(VIRAGE / courbure), ALLURE_MIN))
	# Freiner avant le virage, reprendre de l'élan après.
	for tour in 2 if ferme else 1:
		for i in range(1, nb + (1 if ferme else 0)):
			limites[i % nb] = minf(limites[i % nb], sqrt(limites[i - 1] * limites[i - 1] + 2.0 * ELAN))
		for i in range(nb - (1 if ferme else 2), -1, -1):
			var suivant := limites[(i + 1) % nb]
			limites[i] = minf(limites[i], sqrt(suivant * suivant + 2.0 * FREIN))
	t.allure = limites
	return t


static func _couper(pts: PackedVector2Array, de: float, vers: float) -> PackedVector2Array:
	var res := PackedVector2Array()
	var avant := 0.0
	for i in range(1, pts.size()):
		var l := pts[i].distance_to(pts[i - 1])
		if l <= 0.0:
			continue
		var a := clampf((de - avant) / l, 0.0, 1.0)
		var b := clampf((vers - avant) / l, 0.0, 1.0)
		if b > a:
			res.append(pts[i - 1].lerp(pts[i], a))
			res.append(pts[i - 1].lerp(pts[i], b))
		avant += l
	return res


static func _echantillonner(pts: PackedVector2Array, n1: PackedFloat32Array, n2: PackedFloat32Array, ferme: bool,
		sortie: PackedVector2Array, s1: PackedFloat32Array, s2: PackedFloat32Array) -> void:
	var total := 0.0
	var nb := pts.size()
	for i in nb if ferme else nb - 1:
		total += pts[i].distance_to(pts[(i + 1) % nb])
	var combien := maxi(roundi(total), 4)
	var pas := total / (combien if ferme else combien - 1)
	var i := 0
	var avant := 0.0
	var l := pts[0].distance_to(pts[1 % nb])
	for k in combien:
		var d := k * pas
		while d > avant + l and i < (nb - 1 if ferme else nb - 2):
			avant += l
			i += 1
			l = pts[i].distance_to(pts[(i + 1) % nb])
		var f := clampf((d - avant) / l, 0.0, 1.0) if l > 0.0 else 0.0
		sortie.append(pts[i].lerp(pts[(i + 1) % nb], f))
		s1.append(n1[(i + 1) % nb])      # la rue qui arrive en i + 1 est celle où l'on roule
		s2.append(n2[(i + 1) % nb])


## Moyenne glissante sur 2 r + 1 points ; aux bouts d'un trajet ouvert, la fenêtre se resserre.
## Les sommes sont en double précision : au bout de vingt kilomètres, un Vector2 se tromperait de cent mètres.
static func _lisser(pts: PackedVector2Array, r: int, ferme: bool) -> PackedVector2Array:
	var nb := pts.size()
	var sx := PackedFloat64Array()
	var sy := PackedFloat64Array()
	sx.resize(nb + 1)
	sy.resize(nb + 1)
	for i in nb:
		sx[i + 1] = sx[i] + pts[i].x
		sy[i + 1] = sy[i] + pts[i].y
	var res := PackedVector2Array()
	res.resize(nb)
	for i in nb:
		var k := r if ferme else mini(r, mini(i, nb - 1 - i))
		var a := i - k
		var b := i + k + 1
		var x := sx[mini(b, nb)] - sx[maxi(a, 0)]
		var y := sy[mini(b, nb)] - sy[maxi(a, 0)]
		if a < 0:
			x += sx[nb] - sx[nb + a]
			y += sy[nb] - sy[nb + a]
		if b > nb:
			x += sx[b - nb]
			y += sy[b - nb]
		res[i] = Vector2(x, y) / float(2 * k + 1)
	return res


static func _lisser_nombres(v: PackedFloat32Array, r: int, ferme: bool) -> PackedFloat32Array:
	var pts := PackedVector2Array()
	for x in v:
		pts.append(Vector2(x, 0))
	pts = _lisser(_lisser(pts, r, ferme), r, ferme)
	var res := PackedFloat32Array()
	for p in pts:
		res.append(p.x)
	return res


static func _pris(pts: PackedVector2Array, i: int, ferme: bool) -> Vector2:
	return pts[posmod(i, pts.size())] if ferme else pts[clampi(i, 0, pts.size() - 1)]


static func _direction(pts: PackedVector2Array, i: int, ferme: bool) -> Vector2:
	return (_pris(pts, i + 1, ferme) - _pris(pts, i - 1, ferme)).normalized()


## Angle tourné entre k mètres avant et k mètres après : positif vers la droite.
static func _virage(pts: PackedVector2Array, i: int, k: int, ferme: bool) -> float:
	var p := _pris(pts, i, ferme)
	var avant := p - _pris(pts, i - k, ferme)
	var apres := _pris(pts, i + k, ferme) - p
	if avant.length_squared() < 0.01 or apres.length_squared() < 0.01:
		return 0.0
	return avant.angle_to(apres)


## Les lignes de bus, par leur clé dans donnees/reseau.json : la grande boucle du centre et celle du sud.
static func lignes_de_bus() -> PackedStringArray:
	var res := PackedStringArray()
	for cle in ["bus", "bus_sud"]:
		if not (donnees().get(cle, {}) as Dictionary).is_empty():
			res.append(cle)
	return res


## La boucle d'une ligne de bus, calculée une seule fois.
static func boucle_du_bus(cle := "bus") -> Trajet:
	if not _bus.has(cle):
		var liste := PackedInt32Array()
		for n in (donnees().get(cle, {}) as Dictionary).get("boucle", []):
			liste.append(int(n))
		var t := tracer(liste, 0.0, 0.0, true, 1.28)
		t.ligne = cle
		_bus[cle] = t
	return _bus[cle]


## Les arrêts d'une ligne de bus, dans l'ordre de la tournée : nom, place du trottoir, distance sur la boucle.
static func arrets_du_bus(boucle: Trajet) -> Array:
	var fiche: Dictionary = donnees().get(boucle.ligne, {})
	var avant := PackedFloat32Array([0.0])
	for n in fiche.get("boucle", []):
		avant.append(avant[-1] + _longueur(donnees()["rues"][absi(int(n)) - 1]))
	var res := []
	for a in fiche.get("arrets", []):
		var ou := Vector2(a[1], a[2])
		# Les virages arrondis raccourcissent la boucle : plus elle est longue, plus on cherche large.
		var d := boucle.projeter(ou, (avant[int(a[3])] + float(a[4])) * boucle.longueur / avant[-1], maxf(25.0, boucle.longueur * 0.004))
		var p: Vector3 = boucle.a(d)[0]
		res.append({"nom": String(a[0]), "trottoir": Vector3(ou.x, Relief.hauteur(ou.x, ou.y), ou.y), "d": d, "ecart": ou.distance_to(Vector2(p.x, p.z))})
	return res
