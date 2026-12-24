extends RefCounted
## Aller d'un point à un autre sous la ville : le plus court par les galeries, sur la banquette plutôt que dans la rigole, et
## d'une porte à l'autre des salles qu'on traverse. Le fil d'or (guide.gd) et la carte (page_carte.gd) s'en servent.

const Dessous := preload("res://scripts/dessous.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
const PAS := 1.4
## De combien le fil s'écarte du milieu : là où l'eau coule, il prend la banquette ; ailleurs, il longe le mur. Sous une
## voûte basse, l'oeil est derrière le roi : un fil au milieu ne se verrait pas.
const ECART := {"collecteur": 1.12, "mousse": 1.05, "cuvelage": 0.85, "ovoide": 0.6, "tuffeau": 0.62, "schiste": 0.68, "vigneron": 0.75, "technique": 0.85, "romaine": 0.64, "mine": 0.8}
## Ce que coûte une échelle, en mètres de marche.
const ECHELLE := 12.0

## La galerie que le Gras bouche, et à quel mètre : on ne la traverse pas tant qu'il y est.
const GRAS := ["g_baudriere_bas", 25.0]
static var bouchee := true

static var _graphe := {}      # lieu -> [[galerie, sens, lieu d'en face, mètres], …]
static var _fils := {}


# --- Le réseau -------------------------------------------------------------------------------------------------------------

static func _voisins(lieu: String) -> Array:
	if _graphe.is_empty():
		for g: String in Dessous.plan()["galeries"]:
			var f: Dictionary = Dessous.plan()["galeries"][g]
			var l := Dessous.longueur(g) + _traversee(f["de"]) + _traversee(f["vers"])
			for b in [[f["de"], 1, f["vers"]], [f["vers"], -1, f["de"]]]:
				if not _graphe.has(b[0]):
					_graphe[b[0]] = []
				_graphe[b[0]].append([g, b[1], b[2], l])
	return _graphe.get(lieu, [])


## La moitié de ce qu'on marche dans une salle qui a deux portes.
static func _traversee(lieu: String) -> float:
	var l := 0.0
	var p := PackedVector3Array(_passage(lieu).map(_monde))
	var portes: Array = _toile(lieu).get("portes", {}).values()
	if portes.size() == 2:
		_tranche(p, lieu, portes[0], portes[1])
	for k in range(1, p.size()):
		l += p[k - 1].distance_to(p[k])
	return l * 0.5


static func _passage(lieu: String) -> Array:
	return (Dessous.plan()["salles"].get(lieu, {}) as Dictionary).get("passage", [])


## La grande chambre n'est pas un couloir : {"points", "liens", "portes"} (outils/dessous/plan.py). Vide pour toutes les autres.
static func _toile(lieu: String) -> Dictionary:
	return (Dessous.plan()["salles"].get(lieu, {}) as Dictionary).get("toile", {})


static func _monde(p: Array) -> Vector3:
	return Vector3(p[0], float(p[1]) + Dessous.ALTITUDE, p[2])


## À quelle distance d'ici est chaque lieu du dessous : lieu -> [mètres, lieu d'avant, galerie, sens].
static func tout_autour(de: Vector3) -> Dictionary:
	var ici := Dessous.situer(de)
	if ici.is_empty():
		var g := Dessous.galerie_proche(de, 40.0)
		if g[0] == "":
			return {}
		ici = {"sorte": "galerie", "nom": g[0], "s": g[2]}
	var vus := {}
	if ici["sorte"] == "galerie":
		var f: Dictionary = Dessous.plan()["galeries"][ici["nom"]]
		var s: float = ici["s"]
		var mur: bool = bouchee and ici["nom"] == GRAS[0]
		if not mur or s < GRAS[1]:
			vus[f["de"]] = [s, "", ici["nom"], -1]
		if not mur or s >= GRAS[1]:
			vus[f["vers"]] = [Dessous.longueur(ici["nom"]) - s, "", ici["nom"], 1]
	else:
		vus[ici["nom"]] = [0.0, "", "", 0]
	var faits := {}
	while faits.size() < vus.size():
		var n := ""
		for k: String in vus:
			if not faits.has(k) and (n == "" or vus[k][0] < vus[n][0]):
				n = k
		faits[n] = true
		for v: Array in _voisins(n):
			if bouchee and v[0] == GRAS[0]:
				continue
			var m: float = vus[n][0] + v[3]
			if not vus.has(v[2]) or m < vus[v[2]][0]:
				vus[v[2]] = [m, n, v[0], v[1]]
	return vus


static func metres(de: Vector3, lieu: String) -> float:
	return float(tout_autour(de).get(lieu, [INF])[0])


# --- Passer d'un étage à l'autre --------------------------------------------------------------------------------------------------

static func _loin(regard: String, p: Vector3) -> float:
	var t: Array = Dessous.plan()["regards"][regard]["tampon"]
	return Vector2(p.x - float(t[0]), p.z - float(t[1])).length() * 1.3


static func _au_pied(regard: String) -> Vector3:
	var r: Dictionary = Dessous.plan()["regards"][regard]
	return Vector3(r["x"], float(r["y"]) + Dessous.ALTITUDE + 0.2, r["z"])


## L'échelle à prendre pour ce lieu de la ville : [regard, mètres en tout].
static func par_ou_remonter(de: Vector3, vers: Vector3) -> Array:
	var mieux := ["", INF]
	var autour := tout_autour(de)
	for r: String in Dessous.plan()["regards"]:
		if autour.has(r):
			var m: float = autour[r][0] + ECHELLE + _loin(r, vers)
			if m < mieux[1]:
				mieux = [r, m]
	return mieux


## La plaque à soulever pour ce lieu du dessous, parmi celles qui s'ouvrent d'en haut : [regard, mètres en tout].
static func par_ou_descendre(ouvertes: Dictionary, de: Vector3, lieu: String) -> Array:
	var mieux := ["", INF]
	var y := _au_pied(lieu) if Dessous.plan()["regards"].has(lieu) else _fil(lieu)[0] + Vector3(0, 0.2, 0)
	var autour := tout_autour(y)
	for r: String in ouvertes:
		if autour.has(r):
			var m: float = autour[r][0] + ECHELLE + _loin(r, de)
			if m < mieux[1]:
				mieux = [r, m]
	return mieux


# --- Le chemin, point par point -----------------------------------------------------------------------------------------------------

## Le fil d'un lieu : le milieu d'un regard, à l'écart de l'échelle ; de la porte d'une salle à ses choses, ou à l'autre porte.
static func _fil(lieu: String) -> PackedVector3Array:
	if _fils.has(lieu):
		return _fils[lieu]
	var t := PackedVector3Array()
	if Dessous.plan()["regards"].has(lieu):
		var r: Dictionary = Dessous.plan()["regards"][lieu]
		var e: Array = Morceaux.fiches()["r_" + lieu]["echelle"]
		t.append(Vector3(r["x"], float(r["y"]) + Dessous.ALTITUDE, r["z"]) - Vector3(e[0], 0, e[2]).normalized() * 0.5)
	else:
		for p: Array in _passage(lieu) + Dessous.plan()["salles"][lieu].get("vers_la_vanne", []) + _toile(lieu).get("points", []):
			t.append(_monde(p))
		if t.is_empty():
			var s: Dictionary = Dessous.plan()["salles"][lieu]
			t.append(Vector3(s["x"], float(s["y"]) + Dessous.ALTITUDE, s["z"]))
			var d: Array = Morceaux.fiches()["s_" + lieu]["points"]["devant"]
			t.append(Morceaux.origine("s_" + lieu) + Vector3(d[0], d[1], d[2]))
	_fils[lieu] = t
	return t


## Par quel bout de ce fil on entre en venant de cette galerie.
static func _porte(lieu: String, galerie: String) -> int:
	if not _toile(lieu).is_empty():
		return int(_toile(lieu)["portes"][galerie])
	return maxi(_passage(lieu).size() - 1, 0) if Dessous.plan()["galeries"][galerie]["de"] == lieu and Dessous.plan()["salles"].has(lieu) else 0


static func _proche(t: PackedVector3Array, p: Vector3) -> int:
	var mieux := 0
	for k in t.size():
		if t[k].distance_squared_to(p) < t[mieux].distance_squared_to(p):
			mieux = k
	return mieux


## Ajoute à ce chemin ce qui va d'un point à un autre du fil d'un lieu : la suite des points, ou le plus court dans sa toile.
static func _tranche(dans: PackedVector3Array, lieu: String, de: int, a: int) -> void:
	var t := _fil(lieu)
	if _toile(lieu).is_empty():
		for k in absi(a - de) + 1:
			dans.append(t[de + k * signi(a - de)])
		return
	# On part de l'arrivée : chaque point sait alors vers lequel aller.
	var loin := {a: 0.0}
	var vers := {}
	var faits := {}
	while not faits.has(de):
		var n := -1
		for k: int in loin:
			if not faits.has(k) and (n < 0 or loin[k] < loin[n]):
				n = k
		if n < 0:
			return
		faits[n] = true
		for l: Array in _toile(lieu)["liens"]:
			if int(l[0]) != n and int(l[1]) != n:
				continue
			var autre := int(l[0]) + int(l[1]) - n
			var m: float = loin[n] + t[n].distance_to(t[autre])
			if m < loin.get(autre, INF):
				loin[autre] = m
				vers[autre] = n
	while de != a:
		dans.append(t[de])
		de = vers[de]
	dans.append(t[a])


## Les derniers pas, tout droit, sauf si l'échelle est en travers.
static func _finir(dans: PackedVector3Array, lieu: String, place: Vector3) -> void:
	if Dessous.plan()["regards"].has(lieu) and not dans.is_empty():
		var e: Array = Morceaux.fiches()["r_" + lieu]["echelle"]
		var ici := Vector2(dans[-1].x, dans[-1].z)
		var la := Vector2(place.x, place.z)
		var pied := Vector2(float(Dessous.plan()["regards"][lieu]["x"]) + e[0], float(Dessous.plan()["regards"][lieu]["z"]) + e[2])
		var q := Geometry2D.get_closest_point_to_segment(pied, ici, la)
		if q.distance_to(pied) < 0.7 and la.distance_to(pied) > 0.6:
			var cote := (la - ici).normalized().orthogonal()
			q = pied + cote * (0.95 if (q - pied).dot(cote) >= 0.0 else -0.95)
			dans.append(Vector3(q.x, dans[-1].y, q.y))
	dans.append(place)


## `cote` : de quel côté de la marche se tient le fil, 1 à droite, -1 à gauche.
static func _longer(dans: PackedVector3Array, galerie: String, s: float, sens: int, cote := 1.0) -> void:
	var long := Dessous.longueur(galerie)
	var fin := long if sens > 0 else 0.0
	var ecart: float = ECART.get(Dessous.plan()["galeries"][galerie]["sorte"], 0.0) * cote * sens
	while absf(fin - s) > PAS:
		s += PAS * sens
		var q := Dessous.au_long(galerie, s)
		var droite := (q[1] as Vector3).cross(Vector3.UP).normalized()
		dans.append(q[0] + droite * ecart * clampf((minf(s, long - s) - 4.5) / 3.0, 0.0, 1.0))


## Le chemin d'ici à un lieu, et jusqu'à cette `place` du lieu si l'on en donne une. Vide si l'on n'est pas sous la ville.
static func trouver(de: Vector3, lieu: String, place := Vector3.INF) -> PackedVector3Array:
	var t := PackedVector3Array()
	var autour := tout_autour(de)
	if not autour.has(lieu):
		return t
	var par := []
	var k := lieu
	while k != "" and String(autour[k][2]) != "":
		par.push_front([autour[k][2], autour[k][3], k])
		k = autour[k][1]
	t.append(de)
	var ici := Dessous.situer(de)
	var fil := _fil(lieu)
	if par.is_empty():
		if place != Vector3.INF:
			if not _passage(lieu).is_empty() or not _toile(lieu).is_empty():
				_tranche(t, lieu, _proche(fil, de), _proche(fil, place))
			_finir(t, lieu, place)
		return t
	# De là où il est jusqu'à la première porte.
	if ici.get("sorte", "galerie") != "galerie":
		_tranche(t, ici["nom"], _proche(_fil(ici["nom"]), de), _porte(ici["nom"], par[0][0]))
	var cote := 1.0
	for i in par.size():
		var g: String = par[i][0]
		var sens: int = par[i][1]
		var s := 0.0 if sens > 0 else Dessous.longueur(g)
		if i == 0 and ici.get("sorte", "galerie") == "galerie":
			s = float(ici["s"]) if ici.has("s") else Dessous.galerie_proche(de, 40.0)[2]
			var q := Dessous.au_long(g, s)
			if (de - q[0]).dot((q[1] as Vector3).cross(Vector3.UP).normalized()) * sens > 0.5:
				cote = -1.0                 # il marche de ce côté-là : le fil prend l'autre
		_longer(t, g, s, sens, cote)
		if i + 1 < par.size():
			_tranche(t, par[i][2], _porte(par[i][2], g), _porte(par[i][2], par[i + 1][0]))
	# Et de la dernière porte à la place, ou à trois pas dans la salle.
	var porte := _porte(lieu, par[-1][0])
	var fin := _proche(fil, place) if place != Vector3.INF else porte
	if place == Vector3.INF and _toile(lieu).is_empty():
		var sens := -1 if porte > 0 else 1
		while fin + sens >= 0 and fin + sens < fil.size() and fil[porte].distance_to(fil[fin]) < 2.4:
			fin += sens
	_tranche(t, lieu, porte, fin)
	if place != Vector3.INF:
		_finir(t, lieu, place)
	return t
