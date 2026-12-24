extends RefCounted
## La garde-robe : tout ce que le roi peut porter par-dessus son armure, et qui ne lui va pas. Les pièces sont fabriquées
## ici, en traits et en aplats comme la ville, et s'accrochent à ses os : le roi du jeu et celui du menu s'habillent pareil.
##
## Un article de donnees/survie.json se porte s'il a une rubrique « place » : tete, yeux, visage, cou, taille ou bras.
## Une seule chose par place. Ce que cela change dans le jeu est demandé à survie.gd (porte_t_il, habit).

const Tas := preload("res://scripts/maillage.gd")
const Apparence := preload("res://scripts/apparence.gd")
const P := "mixamorig_"
const PLACES := {"tete": "Sur la tête", "yeux": "Devant les yeux", "visage": "Sous le nez", "cou": "Autour du cou", "taille": "À la taille", "bras": "Au bras"}
const ATTACHES := {"tete": "Head", "yeux": "Head", "visage": "Head", "cou": "Spine2", "taille": "Hips", "bras": "LeftHand"}
## Le milieu de la couronne, sur le roi debout, les bras écartés (+X : sa gauche, +Z : devant lui).
const COURONNE := Vector3(0.0, 1.80, -0.030)

static var _mailles := {}
static var _mat: ShaderMaterial


## Met au roi ces articles, et rien d'autre.
static func habiller(modele: Node3D, articles: Array) -> void:
	var squelettes := modele.find_children("*", "Skeleton3D", true, false) if modele else []
	if squelettes.is_empty():
		return
	var sk := squelettes[0] as Skeleton3D
	for a in sk.get_children():
		if a.has_meta("habit"):
			sk.remove_child(a)
			a.queue_free()
	for id in articles:
		var place := place_de(id)
		var os := sk.find_bone(P + String(ATTACHES.get(place, "")))
		if os < 0:
			continue
		var attache := BoneAttachment3D.new()
		attache.set_meta("habit", id)
		attache.bone_name = P + String(ATTACHES[place])
		sk.add_child(attache)
		var repos := sk.get_bone_global_rest(os).affine_inverse()
		if place == "bras":
			var pendu := Pendu.new()
			attache.add_child(pendu)
			pendu.add_child(_piece(id))
			continue
		var m := _piece(id)
		m.transform = repos
		attache.add_child(m)
		if id == "pancarte":
			for l in _ecriteau():
				(l as Node3D).transform = repos * (l as Node3D).transform
				attache.add_child(l)


static func place_de(id: String) -> String:
	return {"casquette": "tete", "couronne_galette": "tete", "couronne_fleurs": "tete", "casquette_second": "tete", "bob": "tete", "lunettes": "yeux",
		"moustache": "visage", "nez_rouge": "visage", "barbe": "visage", "echarpe": "cou", "pancarte": "cou", "manteau_paix": "cou", "bouee": "taille",
		"cabas": "bras"}.get(id, "")


static func _piece(id: String) -> MeshInstance3D:
	if not _mailles.has(id):
		var t := Tas.new()
		match id:
			"casquette": _casquette(t)
			"casquette_second": _casquette_second(t)
			"bob": _bob(t)
			"barbe": _barbe(t)
			"manteau_paix": _manteau(t)
			"couronne_galette": _galette(t)
			"couronne_fleurs": _fleurs(t)
			"lunettes": _lunettes(t)
			"moustache": _moustache(t)
			"nez_rouge": t.boule(Vector3(0, 1.716, 0.126), Vector3.ONE * 0.0235, Tas.couleur(0xD8342A), 16, 10)
			"echarpe": _echarpe(t)
			"pancarte": _pancarte(t)
			"bouee": _bouee(t)
			"cabas": _cabas(t)
		_mailles[id] = t.maillage(true)
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = preload("res://shaders/toon_objet.gdshader")
		_mat.set_shader_parameter("couleurs_de_blender", true)
		var contour := ShaderMaterial.new()
		contour.shader = preload("res://shaders/contour.gdshader")
		contour.set_shader_parameter("epaisseur", 0.0010)
		contour.set_shader_parameter("epaisseur_min", 0.0022)
		_mat.next_pass = contour
	var mi := MeshInstance3D.new()
	mi.mesh = _mailles[id]
	mi.material_override = _mat
	return mi


## Ce qui pend au bras reste d'aplomb, et se balance un peu quand le roi presse le pas.
class Pendu extends Node3D:
	var _avant := Vector3.ZERO
	var _penche := Vector2.ZERO

	func _process(delta: float) -> void:
		var main := get_parent() as Node3D
		var corps := main.get_parent() as Node3D
		var lacet := corps.global_basis.get_euler().y
		var ici := main.global_position
		var v := (ici - _avant) / maxf(delta, 0.001) if _avant != Vector3.ZERO and _avant.distance_to(ici) < 2.0 else Vector3.ZERO
		_avant = ici
		v = Basis(Vector3.UP, -lacet) * v
		_penche = _penche.lerp(Vector2(clampf(v.z * 0.10, -0.5, 0.5), clampf(-v.x * 0.10, -0.4, 0.4)), minf(delta * 6.0, 1.0))
		global_transform = Transform3D(Basis(Vector3.UP, lacet) * Basis.from_euler(Vector3(_penche.x, 0, _penche.y)), ici)


# --- Les outils --------------------------------------------------------------------------------------------

## Un boudin le long d'un chemin ; `ferme` : le dernier point rejoint le premier. `teinte` : la couleur de chaque tronçon.
static func _boudin(t: Tas, points: Array, rayon: Callable, teinte: Callable, segs := 10, ferme := false, plat := 1.0) -> void:
	var anneaux := []
	var n := points.size()
	for i in n:
		var avant: Vector3 = points[(i + 1) % n] if ferme else points[mini(i + 1, n - 1)]
		var apres: Vector3 = points[(i - 1 + n) % n] if ferme else points[maxi(i - 1, 0)]
		var axe := (avant - apres).normalized()
		var u := axe.cross(Vector3.UP if absf(axe.y) < 0.92 else Vector3.BACK).normalized()
		var w := u.cross(axe)
		var ligne := []
		for k in segs:
			var a := TAU * k / segs
			var normale := (u * cos(a) + w * sin(a) / plat).normalized()
			ligne.append([points[i] + (u * cos(a) + w * sin(a) * plat) * float(rayon.call(i)), normale])
		anneaux.append(ligne)
	for i in (n if ferme else n - 1):
		var col: Color = teinte.call(i)
		for k in segs:
			var a: Array = anneaux[i][k]
			var b: Array = anneaux[i][(k + 1) % segs]
			var c: Array = anneaux[(i + 1) % n][(k + 1) % segs]
			var d: Array = anneaux[(i + 1) % n][k]
			t._tri_lisse(a, b, c, col)
			t._tri_lisse(a, c, d, col)
	if not ferme:
		for bout in [0, n - 1]:
			var centre: Vector3 = points[bout]
			var dehors: Vector3 = (centre - (points[1] if bout == 0 else points[n - 2])).normalized()
			for k in segs:
				t.triangle(centre, anneaux[bout][k][0], anneaux[bout][(k + 1) % segs][0], dehors, teinte.call(mini(bout, n - 2)), dehors, anneaux[bout][k][1], anneaux[bout][(k + 1) % segs][1])


static func _cercle(centre: Vector3, rx: float, rz: float, n: int, penche := 0.0) -> Array:
	var l := []
	for k in n:
		var a := TAU * k / n
		l.append(centre + Vector3(cos(a) * rx, -sin(a) * rz * sin(penche), sin(a) * rz * cos(penche)))
	return l


## Une forme tournée autour de la verticale : `profil` donne [hauteur, rayon], du bas vers le haut.
static func _tour(t: Tas, centre: Vector3, profil: Array, teinte: Callable, segs := 24, rz := 1.0, dedans := false) -> void:
	for j in profil.size() - 1:
		for k in segs:
			var q := []
			for e in [[j, k], [j, k + 1], [j + 1, k + 1], [j + 1, k]]:
				var a := TAU * float(e[1]) / segs
				var pente := float(profil[j][1]) - float(profil[j + 1][1])
				var normale := Vector3(cos(a), pente / maxf(float(profil[j + 1][0]) - float(profil[j][0]), 0.0001), sin(a) / rz).normalized()
				q.append([centre + Vector3(cos(a) * float(profil[e[0]][1]), float(profil[e[0]][0]), sin(a) * float(profil[e[0]][1]) * rz), -normale if dedans else normale])
			t._tri_lisse(q[0], q[1], q[2], teinte.call(k, j))
			t._tri_lisse(q[0], q[2], q[3], teinte.call(k, j))


static func _uni(hexa: int) -> Callable:
	var c := Tas.couleur(hexa)
	return func(_a := 0, _b := 0) -> Color: return c


# --- Sur la tête -------------------------------------------------------------------------------------------

## Posée par-dessus la couronne : on ne quitte pas la couronne, c'est elle qui vous quitte.
static func _casquette(t: Tas) -> void:
	var bleu := Tas.couleur(0x3F4F86)
	var jaune := Tas.couleur(0xE3B23C)
	var c := COURONNE + Vector3(0, 0.055, 0.0)
	_tour(t, c, [[0.0, 0.137], [0.035, 0.139], [0.070, 0.128], [0.098, 0.100], [0.115, 0.060], [0.121, 0.0]], func(k: int, _j: int) -> Color: return bleu if k % 4 else Tas.couleur(0x35446F), 24, 1.06)
	t.boule(c + Vector3(0, 0.122, 0), Vector3(0.013, 0.008, 0.013), jaune, 10, 6)
	# La visière, en deux nappes : le dessus jaune et le dessous plus sombre.
	var n := 14
	for cote in [1.0, -1.0]:
		for k in n:
			var q := []
			for e in [[k, 0], [k + 1, 0], [k + 1, 1], [k, 1]]:
				var a := lerpf(0.18, PI - 0.18, float(e[0]) / n)
				var loin := 0.105 * pow(sin(a), 0.8) if e[1] == 1 else 0.0
				q.append(c + Vector3(cos(a) * (0.137 + loin * 0.35), 0.006 - loin * 0.30 + 0.003 * cote, sin(a) * 0.144 + loin))
			var nrm := Vector3(0, cote, 0.25)
			var col := jaune if cote > 0.0 else Tas.couleur(0x9A7424)
			t.triangle(q[0], q[1], q[2], nrm, col, Vector3(0, cote, 0), Vector3(0, cote, 0), Vector3(0, cote * 0.4, 1))
			t.triangle(q[0], q[2], q[3], nrm, col, Vector3(0, cote, 0), Vector3(0, cote * 0.4, 1), Vector3(0, cote * 0.4, 1))
	# L'écusson, et sa fleur de lys brodée.
	var ecu := c + Vector3(0, 0.055, 0.141)
	var lie := Tas.couleur(0x7D2533)
	t.boule(ecu, Vector3(0.031, 0.031, 0.008), Tas.couleur(0xF6E9C8), 16, 8)
	t.boule(ecu + Vector3(0, 0.006, 0.0075), Vector3(0.0062, 0.0180, 0.0040), lie, 8, 8)
	t.boule(ecu + Vector3(0, -0.0085, 0.0080), Vector3(0.0115, 0.0030, 0.0038), lie, 8, 6)
	t.boule(ecu + Vector3(0, -0.0170, 0.0065), Vector3(0.0040, 0.0070, 0.0036), lie, 8, 6)
	for s in [-1.0, 1.0]:
		var petale := [Vector3(0.0030, -0.0075, 0.0074), Vector3(0.0065, 0.0000, 0.0072), Vector3(0.0105, 0.0065, 0.0068), Vector3(0.0155, 0.0098, 0.0060), Vector3(0.0205, 0.0075, 0.0052),
			Vector3(0.0215, 0.0015, 0.0050), Vector3(0.0185, -0.0020, 0.0056)]
		_boudin(t, petale.map(func(q: Vector3) -> Vector3: return ecu + q * Vector3(s, 1, 1)), func(i: int) -> float: return [0.0018, 0.0028, 0.0035, 0.0037, 0.0032, 0.0022, 0.0008][i], _uni(0x7D2533), 7)
		t.boule(ecu + Vector3(0.0075 * s, -0.0150, 0.0065), Vector3(0.0030, 0.0055, 0.0032), lie, 6, 6)


## La casquette du père d'Hector : le plateau blanc, le bandeau marine, l'ancre. Elle tient au vent.
static func _casquette_second(t: Tas) -> void:
	var c := COURONNE + Vector3(0, 0.040, 0.0)
	var blanc := Tas.couleur(0xF4EDDC)
	var marine := Tas.couleur(0x2E3E6E)
	var or_ := Tas.couleur(0xE3B23C)
	_tour(t, c, [[0.0, 0.133], [0.048, 0.137]], func(_k: int, _j: int) -> Color: return marine, 26, 1.06)
	_tour(t, c, [[0.010, 0.1365], [0.016, 0.1375]], func(_k: int, _j: int) -> Color: return or_, 26, 1.06)
	# Le plateau déborde, et penche un peu vers l'avant.
	var plateau := c + Vector3(0, 0.048, 0.006)
	_tour(t, plateau, [[0.0, 0.137], [0.022, 0.166], [0.040, 0.172], [0.056, 0.160], [0.068, 0.120], [0.073, 0.0]], func(_k: int, _j: int) -> Color: return blanc, 28, 1.04)
	_boudin(t, _cercle(plateau + Vector3(0, 0.030, 0), 0.171, 0.178, 32), func(_i: int) -> float: return 0.0042, _uni(0xD8CDB0), 6, true)
	var n := 14
	for cote in [1.0, -1.0]:
		for k in n:
			var q := []
			for e in [[k, 0], [k + 1, 0], [k + 1, 1], [k, 1]]:
				var a := lerpf(0.42, PI - 0.42, float(e[0]) / n)
				var loin := 0.062 * pow(sin(a), 1.2) if e[1] == 1 else 0.0
				q.append(c + Vector3(cos(a) * (0.135 + loin * 0.30), 0.006 - loin * 0.62 + 0.003 * cote, sin(a) * 0.143 + loin))
			var nrm := Vector3(0, cote, 0.5)
			var noir := Tas.couleur(0x26252B) if cote > 0.0 else Tas.couleur(0x16151C)
			t.triangle(q[0], q[1], q[2], nrm, noir, Vector3(0, cote, 0.3), Vector3(0, cote, 0.3), Vector3(0, cote * 0.4, 1))
			t.triangle(q[0], q[2], q[3], nrm, noir, Vector3(0, cote, 0.3), Vector3(0, cote * 0.4, 1), Vector3(0, cote * 0.4, 1))
	# L'ancre : un anneau, une tige, une traverse, deux pattes.
	var ancre := c + Vector3(0, 0.050, 0.152)
	_boudin(t, _anneau(ancre + Vector3(0, 0.026, 0), 0.0055, 10), func(_i: int) -> float: return 0.0018, _uni(0xE3B23C), 6, true)
	t.barre(ancre + Vector3(0, 0.021, 0), ancre + Vector3(0, -0.020, 0.002), 0.0024, or_, 6)
	t.barre(ancre + Vector3(-0.011, 0.012, 0), ancre + Vector3(0.011, 0.012, 0), 0.0020, or_, 6)
	var pattes := []
	for k in 9:
		var a := lerpf(PI * 1.08, PI * 1.92, k / 8.0)
		pattes.append(ancre + Vector3(cos(a) * 0.017, -0.003 + sin(a) * 0.017, 0.001))
	_boudin(t, pattes, func(i: int) -> float: return 0.0024 if i in range(1, 8) else 0.0012, _uni(0xE3B23C), 6)


## Le bob de pêcheur de Nadège, enfoncé sur la couronne : le bord tombe tout autour, trois leurres sont piqués au ruban.
static func _bob(t: Tas) -> void:
	var c := COURONNE + Vector3(0.0, 0.050, 0.0)
	var toile := Tas.couleur(0xC9B77E)
	var ombre := Tas.couleur(0xA9965F)
	var raies := func(k: int, _j: int) -> Color: return toile if k % 6 else ombre
	_tour(t, c, [[0.0, 0.140], [0.030, 0.139]], _uni(0x6E7F4A), 24, 1.06)
	_tour(t, c, [[0.030, 0.139], [0.070, 0.130], [0.096, 0.108], [0.110, 0.066], [0.114, 0.0]], raies, 24, 1.06)
	# Le bord : le dessus, et le dessous plus sombre.
	var bord := [[-0.052, 0.232], [-0.026, 0.196], [-0.004, 0.160], [0.004, 0.140]]
	_tour(t, c, bord, raies, 24, 1.06)
	_tour(t, c + Vector3(0, -0.004, 0), bord, _uni(0xA9965F), 24, 1.06, true)
	# Les leurres, sur le devant : une cuiller rouge, une mouche jaune, un poisson nageur bleu.
	var teintes := [0xD8342A, 0xF0C445, 0x3F7FBF]
	for k in 3:
		var a := 1.05 + 0.42 * k
		t.boule(c + Vector3(cos(a) * 0.143, 0.016, sin(a) * 0.143 * 1.06), Vector3(0.008, 0.013, 0.008), Tas.couleur(teintes[k]), 8, 6)


## La barbe postiche de Sacha : blanche, en pointe, tenue par deux élastiques qui passent derrière les oreilles.
static func _barbe(t: Tas) -> void:
	var blanc := Tas.couleur(0xECE8DC)
	var gris := Tas.couleur(0xCFCABB)
	# La moustache du dessus, les joues, le menton, puis la pointe.
	t.boule(Vector3(0, 1.686, 0.104), Vector3(0.048, 0.011, 0.014), blanc, 12, 6)
	for s in [-1.0, 1.0]:
		t.boule(Vector3(s * 0.050, 1.655, 0.068), Vector3(0.034, 0.045, 0.034), gris, 12, 8)
	t.boule(Vector3(0, 1.628, 0.080), Vector3(0.056, 0.048, 0.036), blanc, 14, 10)
	t.boule(Vector3(0, 1.574, 0.084), Vector3(0.038, 0.050, 0.028), blanc, 12, 8)
	t.boule(Vector3(0, 1.526, 0.084), Vector3(0.019, 0.032, 0.017), gris, 10, 6)
	for s in [-1.0, 1.0]:
		_boudin(t, [Vector3(s * 0.076, 1.668, 0.054), Vector3(s * 0.098, 1.700, 0.022), Vector3(s * 0.104, 1.735, -0.020), Vector3(s * 0.098, 1.745, -0.060)],
			func(_i: int) -> float: return 0.0022, _uni(0x3A3A3A), 6)


static func _anneau(centre: Vector3, r: float, n: int) -> Array:
	var l := []
	for k in n:
		l.append(centre + Vector3(cos(TAU * k / n) * r, sin(TAU * k / n) * r, 0))
	return l


## La couronne en carton de la galette, enfilée sur l'autre. Deux couronnes valent mieux qu'une.
static func _galette(t: Tas) -> void:
	var c := COURONNE + Vector3(0.012, 0.052, 0.0)
	var or_ := Tas.couleur(0xF0C445)
	var ocre := Tas.couleur(0xD8A02E)
	var n := 22
	for dedans in [false, true]:
		_tour(t, c, [[0.0, 0.130], [0.030, 0.134]], func(k: int, _j: int) -> Color: return Tas.couleur(0xB8452F) if k % 2 == 0 and not dedans else ocre, n, 1.05, dedans)
		_tour(t, c, [[0.030, 0.134], [0.062, 0.139]], func(_k: int, _j: int) -> Color: return or_, n, 1.05, dedans)
		var s := -1.0 if dedans else 1.0
		for k in n / 2:
			var a0 := TAU * (2 * k) / n
			var a1 := TAU * (2 * k + 2) / n
			var am := (a0 + a1) * 0.5
			var p0 := c + Vector3(cos(a0) * 0.139, 0.062, sin(a0) * 0.139 * 1.05)
			var p1 := c + Vector3(cos(a1) * 0.139, 0.062, sin(a1) * 0.139 * 1.05)
			var pm := c + Vector3(cos(am) * 0.147, 0.062, sin(am) * 0.147 * 1.05)
			var h := c + Vector3(cos(am) * 0.152, 0.128 if k % 2 else 0.108, sin(am) * 0.152 * 1.05)
			var nrm := Vector3(cos(am), 0, sin(am)) * s
			t.triangle(p0, pm, h, nrm, or_, nrm, nrm, Vector3.UP)
			t.triangle(pm, p1, h, nrm, or_, nrm, nrm, Vector3.UP)


static func _fleurs(t: Tas) -> void:
	var c := COURONNE + Vector3(0, -0.012, 0.0)
	_boudin(t, _cercle(c, 0.120, 0.128, 28), func(_i: int) -> float: return 0.010, _uni(0x5E8A3C), 6, true)
	var teintes := [0xE3A096, 0xF5CC3A, 0xFFFFFF, 0x5F8FD0, 0xD8503C]
	for k in 13:
		var a := TAU * k / 13.0
		var hors := Vector3(cos(a), 0.25, sin(a) * 1.05).normalized()
		var o := c + Vector3(cos(a) * 0.126, 0.004 * sin(k * 2.3), sin(a) * 0.134)
		var u := hors.cross(Vector3.UP).normalized()
		var w := u.cross(hors)
		for j in 5:
			var g := TAU * j / 5.0 + k
			t.boule(o + (u * cos(g) + w * sin(g)) * 0.0135 + hors * 0.006, Vector3.ONE * 0.0098, Tas.couleur(teintes[k % 5]), 7, 5)
		t.boule(o + hors * 0.011, Vector3.ONE * 0.0078, Tas.couleur(0xE8A92C if k % 5 != 1 else 0x8A5B3A), 7, 5)
		var f := o + (u * 0.026 + w * (0.012 if k % 2 else -0.012))
		t.boule(f, Vector3(0.011, 0.006, 0.011), Tas.couleur(0x6FA04A), 6, 4)


# --- Au milieu de la figure --------------------------------------------------------------------------------

static func _lunettes(t: Tas) -> void:
	var noir := Tas.couleur(0x1E1A2C)
	var verre := Tas.couleur(0x2C2748)
	for s in [-1.0, 1.0]:
		var c := Vector3(0.0345 * s, 1.7440, 0.1115)
		# Un verre en amande, un peu bombé, et sa monture.
		var bord := []
		for k in 18:
			var a := TAU * k / 18.0
			var x := cos(a) * 0.0315
			var y := sin(a) * (0.0215 if sin(a) < 0.0 else 0.0165)
			bord.append(c + Vector3(x, y, -absf(x + 0.0345 * s) * absf(x + 0.0345 * s) * 3.6))
		_boudin(t, bord, func(_i: int) -> float: return 0.0032, func(_i: int) -> Color: return noir, 6, true)
		for k in 18:
			t.triangle(c + Vector3(0, 0, 0.004), bord[k], bord[(k + 1) % 18], Vector3(0, 0.15, 1), verre, Vector3.BACK, Vector3.BACK, Vector3.BACK)
			t.triangle(c, bord[k], bord[(k + 1) % 18], Vector3(0, 0, -1), noir, Vector3.FORWARD, Vector3.FORWARD, Vector3.FORWARD)
		# Un reflet, et la branche qui file sous les cheveux.
		t.triangle(c + Vector3(-0.020, 0.010, 0.0045), c + Vector3(-0.008, 0.012, 0.0055), c + Vector3(-0.018, -0.010, 0.0045), Vector3.BACK, Tas.couleur(0x8E86C0), Vector3.BACK, Vector3.BACK, Vector3.BACK)
		_boudin(t, [Vector3(0.064 * s, 1.7485, 0.096), Vector3(0.083 * s, 1.7485, 0.070), Vector3(0.096 * s, 1.746, 0.020), Vector3(0.100 * s, 1.738, -0.030)], func(_i: int) -> float: return 0.0030, func(_i: int) -> Color: return noir, 6)
	_boudin(t, [Vector3(-0.0085, 1.7475, 0.1125), Vector3(0, 1.7505, 0.1150), Vector3(0.0085, 1.7475, 0.1125)], func(_i: int) -> float: return 0.0028, func(_i: int) -> Color: return noir, 6)


static func _moustache(t: Tas) -> void:
	for s in [-1.0, 1.0]:
		var chemin := []
		for k in 13:
			var u := k / 12.0
			# Elle descend sous le nez, s'élargit, puis remonte en pointe.
			chemin.append(Vector3(s * (0.002 + 0.074 * u), 1.6925 - 0.0125 * sin(u * PI * 0.95) + 0.020 * pow(u, 3.2), 0.1165 - 0.030 * u * u))
		_boudin(t, chemin, func(i: int) -> float: return 0.0118 * pow(sin(clampf(0.28 + 0.72 * (1.0 - i / 12.0), 0.0, 1.0) * PI * 0.62), 1.3) + 0.0008,
			func(i: int) -> Color: return Tas.couleur(0x5A3420 if i % 3 else 0x6E4329), 8, false, 0.9)


# --- Autour du cou -----------------------------------------------------------------------------------------

static func _echarpe(t: Tas) -> void:
	var raye := func(i: int) -> Color: return Tas.couleur(0x26252B if (i / 2) % 2 == 0 else 0xF4F0E6)
	_boudin(t, _cercle(Vector3(0, 1.582, -0.028), 0.128, 0.122, 28, 0.20), func(_i: int) -> float: return 0.034, raye, 10, true, 1.05)
	_boudin(t, _cercle(Vector3(0, 1.550, -0.020), 0.150, 0.138, 28, 0.24), func(_i: int) -> float: return 0.034, raye, 10, true, 1.05)
	# Le pan qui descend sur l'armure.
	var pan := []
	for k in 15:
		var u := k / 14.0
		pan.append(Vector3(0.060 + 0.045 * u, 1.545 - 0.36 * u, 0.112 + 0.086 * smoothstep(0.0, 0.45, u) - 0.004 * u))
	var large := 0.046
	for i in 14:
		var col: Color = raye.call(i)
		for f in [1.0, -1.0]:
			var a: Vector3 = pan[i] + Vector3(-large, 0, 0.007 * f)
			var b: Vector3 = pan[i] + Vector3(large, 0, 0.007 * f)
			var c: Vector3 = pan[i + 1] + Vector3(large, 0, 0.007 * f)
			var d: Vector3 = pan[i + 1] + Vector3(-large, 0, 0.007 * f)
			var nrm := Vector3(0, 0.2, f)
			t.triangle(a, b, c, nrm, col, Vector3(-1, 0, f), Vector3(1, 0, f), Vector3(1, 0, f))
			t.triangle(a, c, d, nrm, col, Vector3(-1, 0, f), Vector3(1, 0, f), Vector3(-1, 0, f))
	for k in 6:
		var x := -large + 0.010 + k * 0.0145
		var o: Vector3 = pan[14] + Vector3(x, 0, 0)
		t.barre(o, o + Vector3(0.002, -0.045, 0.004), 0.0038, Tas.couleur(0x26252B if k % 2 else 0xF4F0E6), 5)


## Le manteau de la paix : la gauche est de Paulette, la droite de Ginette. Quatre minutes les séparent, et un doigt d'ourlet.
static func _manteau(t: Tas) -> void:
	# [hauteur, demi-largeur, avant, arrière] : du col aux coudes, par-dessus l'épaule de l'armure et la cape.
	var rangs := [[1.618, 0.098, 0.090, 0.120], [1.602, 0.192, 0.118, 0.160], [1.568, 0.256, 0.144, 0.194], [1.515, 0.298, 0.170, 0.218], [1.440, 0.328, 0.200, 0.238], [1.350, 0.352, 0.226, 0.252], [1.255, 0.374, 0.250, 0.264]]
	var n := 48
	for dedans in [false, true]:
		var grille := []
		for j in rangs.size():
			var ligne := []
			for k in n + 1:
				var a := TAU * k / n
				var pli := 1.0 + 0.030 * sin(a * 11.0) * smoothstep(2.0, 6.0, float(j)) - (0.012 if dedans else 0.0)
				var z := sin(a)
				var bas := 0.020 * smoothstep(3.0, 6.0, float(j)) * (1.0 if cos(a) < 0.0 else -0.35)
				var p := Vector3(cos(a) * float(rangs[j][1]) * pli, float(rangs[j][0]) - bas, z * float(rangs[j][2] if z > 0.0 else rangs[j][3]) * pli - 0.022)
				var suite: Array = rangs[mini(j + 1, rangs.size() - 1)]
				var pente := (float(suite[1]) - float(rangs[j][1])) / maxf(float(rangs[j][0]) - float(suite[0]), 0.02)
				var nrm := (Vector3(cos(a), 0, z * 1.35).normalized() + Vector3(0, clampf(pente, 0.0, 2.5), 0)).normalized()
				nrm = (nrm + Vector3(-sin(a), 0, cos(a)) * -0.33 * cos(a * 11.0) * smoothstep(2.0, 6.0, float(j))).normalized()
				ligne.append([p, -nrm if dedans else nrm])
			grille.append(ligne)
		for j in rangs.size() - 1:
			for k in n:
				var gauche := cos(TAU * (k + 0.5) / n) > 0.0
				var col := Tas.couleur((0x3F6E44 if dedans else 0x5E9A5A) if gauche else (0x51397C if dedans else 0x7A5AA8))
				if j == rangs.size() - 2 and not dedans:
					col = Tas.couleur(0x6DAE68 if gauche else 0x8E6CC0)
				t._tri_lisse(grille[j][k], grille[j][k + 1], grille[j + 1][k + 1], col)
				t._tri_lisse(grille[j][k], grille[j + 1][k + 1], grille[j + 1][k], col)
	# Le col blanc, la couture d'or, et l'unique bouton qu'elles ont cousu ensemble.
	_boudin(t, _cercle(Vector3(0, 1.622, -0.026), 0.106, 0.108, 28, 0.10), func(_i: int) -> float: return 0.019, _uni(0xF4EDDC), 8, true, 1.1)
	for face in [1.0, -1.0]:
		var chemin := []
		for j in range(1, rangs.size()):
			chemin.append(Vector3(0, float(rangs[j][0]) - (0.006 if j == rangs.size() - 1 else 0.0), face * float(rangs[j][2] if face > 0.0 else rangs[j][3]) - 0.022 + 0.003 * face))
		_boudin(t, chemin, func(_i: int) -> float: return 0.0055, func(i: int) -> Color: return Tas.couleur(0xE3B23C if i % 2 else 0xF3D98A), 6)
	t.boule(Vector3(0, 1.545, 0.138), Vector3(0.022, 0.022, 0.011), Tas.couleur(0xE3B23C), 14, 8)
	for q in [Vector2(-1, 1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, -1)]:
		t.boule(Vector3(q.x * 0.0062, 1.545 + q.y * 0.0062, 0.1485), Vector3.ONE * 0.0027, Tas.couleur(0x7D5A1E), 6, 4)


static func _pancarte(t: Tas) -> void:
	var bois := Tas.couleur(0xD9B27C)
	t.boite(Vector3(0, 1.255, 0.205), Vector3(0.40, 0.235, 0.014), bois)
	for y in [1.352, 1.158]:
		t.boite(Vector3(0, y, 0.2135), Vector3(0.40, 0.012, 0.005), Tas.couleur(0xB98E58))
	for s in [-1.0, 1.0]:
		_boudin(t, [Vector3(0.155 * s, 1.345, 0.206), Vector3(0.135 * s, 1.43, 0.172), Vector3(0.112 * s, 1.535, 0.085), Vector3(0.098 * s, 1.585, 0.0), Vector3(0.050 * s, 1.600, -0.118), Vector3(0, 1.600, -0.134)],
			func(_i: int) -> float: return 0.0055, _uni(0x8A5B3A), 6)


## Ce que dit la pancarte.
static func _ecriteau() -> Array:
	var l := []
	for m in [["ROI", 1.285, 108, Apparence.BORDEAUX], ["disponible", 1.205, 60, Apparence.ENCRE]]:
		var texte := Label3D.new()
		texte.text = m[0]
		texte.font = Apparence.TITRE
		texte.font_size = m[2]
		texte.pixel_size = 0.00112
		texte.modulate = m[3]
		texte.outline_size = 0
		texte.double_sided = false
		texte.position = Vector3(0, m[1], 0.2145)
		texte.set_meta("ecriteau", true)
		l.append(texte)
	return l


# --- À la taille, au bras ----------------------------------------------------------------------------------

## Le canard gonflable. En cas de crue, ou de bal.
static func _bouee(t: Tas) -> void:
	var jaune := Tas.couleur(0xF5CC3A)
	var c := Vector3(0, 1.055, 0.012)
	_boudin(t, _cercle(c, 0.272, 0.248, 36), func(_i: int) -> float: return 0.074, func(i: int) -> Color: return jaune if (i / 3) % 3 else Tas.couleur(0xFBE389), 14, true, 0.92)
	var tete := c + Vector3(0, 0.235, 0.315)
	_boudin(t, [c + Vector3(0, 0.02, 0.255), c + Vector3(0, 0.10, 0.300), c + Vector3(0, 0.18, 0.312)], func(i: int) -> float: return [0.070, 0.056, 0.050][i], func(_i: int) -> Color: return jaune, 14)
	t.boule(tete, Vector3(0.074, 0.070, 0.078), jaune, 18, 12)
	t.boule(tete + Vector3(0, -0.012, 0.086), Vector3(0.036, 0.014, 0.040), Tas.couleur(0xE8782C), 14, 8)
	for s in [-1.0, 1.0]:
		t.boule(tete + Vector3(0.036 * s, 0.022, 0.052), Vector3(0.018, 0.022, 0.014), Color.WHITE, 12, 8)
		t.boule(tete + Vector3(0.038 * s, 0.021, 0.064), Vector3(0.0085, 0.012, 0.006), Tas.couleur(0x1E1A2C), 10, 6)
	t.boule(c + Vector3(0, 0.075, -0.30), Vector3(0.040, 0.050, 0.055), jaune, 12, 8)


## Pendu à la main, l'anse en haut : carreaux, poireaux, dignité.
static func _cabas(t: Tas) -> void:
	var haut := Vector2(0.155, 0.085)
	var bas := Vector2(0.125, 0.070)
	var y0 := -0.18
	var y1 := -0.47
	var rouge := Tas.couleur(0xC9604E)
	var bleu := Tas.couleur(0x7C9CC8)
	var creme := Tas.couleur(0xF6E9C8)
	var croise := Tas.couleur(0x8E5E78)
	for face in 4:
		var cotes := 6 if face % 2 == 0 else 4
		var rangs := 6
		for i in cotes:
			for j in rangs:
				var q := []
				for e in [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]]:
					var u := float(e[0]) / cotes * 2.0 - 1.0
					var v := float(e[1]) / rangs
					var d := haut.lerp(bas, v)
					var y := lerpf(y0, y1, v)
					q.append([Vector3(d.x * u, y, d.y), Vector3(d.x, y, -d.y * u), Vector3(-d.x * u, y, -d.y), Vector3(-d.x, y, d.y * u)][face])
				var nrm: Vector3 = [Vector3.BACK, Vector3.RIGHT, Vector3.FORWARD, Vector3.LEFT][face]
				var col := croise if i % 2 and j % 2 else (rouge if i % 2 else (bleu if j % 2 else creme))
				var o := []
				for p in q:
					o.append((p as Vector3 - Vector3(0, (y0 + y1) * 0.5, 0)).normalized())
				t.triangle(q[0], q[1], q[2], nrm, col, o[0], o[1], o[2])
				t.triangle(q[0], q[2], q[3], nrm, col, o[0], o[2], o[3])
	var fond := Tas.couleur(0x5A3420)
	t.boite(Vector3(0, y0 - 0.018, 0), Vector3(haut.x * 2.0, 0.002, haut.y * 2.0), fond)
	t.boite(Vector3(0, y1, 0), Vector3(bas.x * 2.0, 0.006, bas.y * 2.0), fond)
	for z in [-0.075, 0.075]:
		var anse := []
		for k in 11:
			var a := PI * k / 10.0
			anse.append(Vector3(-cos(a) * 0.085, y0 + sin(a) * 0.175, z * (1.0 - 0.75 * sin(a))))
		_boudin(t, anse, func(_i: int) -> float: return 0.0072, _uni(0x8A5B3A), 7)
	for l in [[-0.075, 0.02, -0.22], [0.0, -0.02, 0.06], [0.072, 0.025, 0.30]]:
		var pied := Vector3(l[0], y0 - 0.03, l[1])
		var axe := Vector3(sin(l[2]), 1.0, 0.12).normalized()
		_boudin(t, [pied, pied + axe * 0.10], func(_i: int) -> float: return 0.017, _uni(0xEFF3DC), 9)
		for f in 4:
			var g := TAU * f / 4.0 + float(l[2])
			var ecart := Vector3(cos(g), 0, sin(g))
			var base := pied + axe * 0.095
			var bout := base + axe * 0.105 + ecart * 0.050
			var travers := ecart.cross(axe).normalized() * 0.017
			for s in [1.0, -1.0]:
				t.triangle(base - travers, base + travers, bout, ecart * s, Tas.couleur(0x6FA04A if f % 2 else 0x86B25C), ecart * s, ecart * s, axe)
