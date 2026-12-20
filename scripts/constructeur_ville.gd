extends RefCounted
## Construit la ville en 3D à partir de donnees/angers_centre.json
## (données OpenStreetMap converties par outils/construire_ville.py).
## Chaque morceau de 160 m reçoit ses maillages et ses collisions.

const TAILLE_MORCEAU := 160.0
const COUCHE_DECOR := 1

const SHADER_TOON := preload("res://shaders/toon.gdshader")
const SHADER_CONTOUR := preload("res://shaders/contour.gdshader")
const SHADER_EAU := preload("res://shaders/eau.gdshader")

var mat_bati: ShaderMaterial
var mat_sol: ShaderMaterial
var mat_eau: ShaderMaterial
var mat_arbre: ShaderMaterial
var morceaux := {}


class Morceau:
	var bati := Tas.new()
	var sol := Tas.new()
	var eau := Tas.new()
	var collisions := PackedVector3Array()


class Tas:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var c := PackedColorArray()
	var o := PackedFloat32Array()

	func point(p: Vector3, normale: Vector3, couleur: Color, contour: Vector3) -> void:
		v.append(p)
		n.append(normale)
		c.append(couleur)
		o.append(contour.x)
		o.append(contour.y)
		o.append(contour.z)

	## Ajoute un triangle en garantissant que sa face avant regarde vers `normale`
	## (Godot affiche les faces dont les sommets tournent dans le sens horaire).
	func triangle(a: Vector3, b: Vector3, c2: Vector3, normale: Vector3, couleur: Color,
			oa: Vector3, ob: Vector3, oc: Vector3) -> void:
		if (b - a).cross(c2 - a).dot(normale) > 0.0:
			point(a, normale, couleur, oa)
			point(c2, normale, couleur, oc)
			point(b, normale, couleur, ob)
		else:
			point(a, normale, couleur, oa)
			point(b, normale, couleur, ob)
			point(c2, normale, couleur, oc)

	func vide() -> bool:
		return v.is_empty()

	func maillage(avec_contour: bool) -> ArrayMesh:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = v
		arrays[Mesh.ARRAY_NORMAL] = n
		arrays[Mesh.ARRAY_COLOR] = c
		var drapeaux := 0
		if avec_contour:
			arrays[Mesh.ARRAY_CUSTOM0] = o
			drapeaux = Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, drapeaux)
		return m


func _init() -> void:
	var contour := ShaderMaterial.new()
	contour.shader = SHADER_CONTOUR
	mat_bati = ShaderMaterial.new()
	mat_bati.shader = SHADER_TOON
	mat_bati.next_pass = contour
	mat_sol = ShaderMaterial.new()
	mat_sol.shader = SHADER_TOON
	mat_sol.set_shader_parameter("lueur_bord", 0.0)
	mat_eau = ShaderMaterial.new()
	mat_eau.shader = SHADER_EAU
	var contour_arbre := ShaderMaterial.new()
	contour_arbre.shader = SHADER_CONTOUR
	contour_arbre.set_shader_parameter("normales_lissees", false)
	contour_arbre.set_shader_parameter("couleur_contour", Color(0.12, 0.22, 0.12))
	mat_arbre = ShaderMaterial.new()
	mat_arbre.shader = SHADER_TOON
	mat_arbre.next_pass = contour_arbre


static func lire_donnees(chemin: String) -> Dictionary:
	var f := FileAccess.open(chemin, FileAccess.READ)
	if f == null:
		push_error("Données introuvables : " + chemin)
		return {}
	var d = JSON.parse_string(f.get_as_text())
	return d if d is Dictionary else {}


static func couleur(hex: int, bandes := false) -> Color:
	var c := Color8((hex >> 16) & 255, (hex >> 8) & 255, hex & 255).srgb_to_linear()
	c.a = 0.0 if bandes else 1.0
	return c


func _morceau(x: float, z: float) -> Morceau:
	var cle := Vector2i(floori(x / TAILLE_MORCEAU), floori(z / TAILLE_MORCEAU))
	if not morceaux.has(cle):
		morceaux[cle] = Morceau.new()
	return morceaux[cle]


func construire(donnees: Dictionary) -> Node3D:
	var racine := Node3D.new()
	racine.name = "Ville"
	for p in donnees.get("prismes", []):
		_prisme(p)
	for t in donnees.get("toits", []):
		_toit(t)
	for f in donnees.get("fleches", []):
		_fleche(f)
	_poser_morceaux(racine)
	_sol(racine, donnees.get("limites", [-800, -600, 800, 600]))
	_arbres(racine, donnees.get("arbres", []))
	_reperes(racine, donnees.get("reperes", []))
	racine.set_meta("reperes", donnees.get("reperes", []))
	racine.set_meta("depart", donnees.get("depart", [0, 0]))
	racine.set_meta("limites", donnees.get("limites", [-800, -600, 800, 600]))
	return racine


## Prisme : [type, couleur, y0, y1, anneaux, triangles]
## b = bâtiment/mur visible avec collision, s = sol, e = eau, x = bloqueur invisible.
func _prisme(p: Array) -> void:
	var type_: String = p[0]
	var y0: float = p[2]
	var y1: float = p[3]
	var anneaux: Array = p[4]
	var tris: Array = p[5]
	var premier: Array = anneaux[0]
	var m := _morceau(premier[0], premier[1])
	var col := couleur(int(p[1]), int(p[1]) == 0x6B5D63)
	var points: Array[Vector2] = []
	for anneau in anneaux:
		for i in range(0, anneau.size(), 2):
			points.append(Vector2(anneau[i], anneau[i + 1]))

	if type_ == "s" or type_ == "e":
		var tas: Tas = m.eau if type_ == "e" else m.sol
		for i in range(0, tris.size(), 3):
			var a: Vector2 = points[tris[i]]
			var b: Vector2 = points[tris[i + 1]]
			var c: Vector2 = points[tris[i + 2]]
			tas.triangle(Vector3(a.x, y1, a.y), Vector3(b.x, y1, b.y), Vector3(c.x, y1, c.y),
					Vector3.UP, col, Vector3.UP, Vector3.UP, Vector3.UP)
		return

	var visible := type_ != "x"
	var haut_contour := {}
	for anneau in anneaux:
		var n_pts: int = anneau.size() / 2
		var pts: Array[Vector2] = []
		for i in n_pts:
			pts.append(Vector2(anneau[i * 2], anneau[i * 2 + 1]))
		var normales: Array[Vector2] = []
		for i in n_pts:
			var d: Vector2 = pts[(i + 1) % n_pts] - pts[i]
			normales.append(Vector2(d.y, -d.x).normalized())
		for i in n_pts:
			var j := (i + 1) % n_pts
			var a := pts[i]
			var b := pts[j]
			var nn := normales[i]
			var normale := Vector3(nn.x, 0, nn.y)
			var ba := Vector3(a.x, y0, a.y)
			var bb := Vector3(b.x, y0, b.y)
			var ha := Vector3(a.x, y1, a.y)
			var hb := Vector3(b.x, y1, b.y)
			m.collisions.append_array([ba, hb, bb, ba, ha, hb])
			if visible:
				var oa := _contour(normales[(i - 1 + n_pts) % n_pts], nn)
				var ob := _contour(nn, normales[j])
				var oa_bas := Vector3(oa.x, 0, oa.y)
				var ob_bas := Vector3(ob.x, 0, ob.y)
				var oa_haut := Vector3(oa.x, 0.6, oa.y)
				var ob_haut := Vector3(ob.x, 0.6, ob.y)
				m.bati.triangle(ba, bb, hb, normale, col, oa_bas, ob_bas, ob_haut)
				m.bati.triangle(ba, hb, ha, normale, col, oa_bas, ob_haut, oa_haut)
				haut_contour[a] = oa_haut
	for i in range(0, tris.size(), 3):
		var a: Vector2 = points[tris[i]]
		var b: Vector2 = points[tris[i + 1]]
		var c: Vector2 = points[tris[i + 2]]
		var pa := Vector3(a.x, y1, a.y)
		var pb := Vector3(b.x, y1, b.y)
		var pc := Vector3(c.x, y1, c.y)
		m.collisions.append_array([pa, pb, pc])
		if visible:
			m.bati.triangle(pa, pb, pc, Vector3.UP, col, haut_contour.get(a, Vector3.UP),
					haut_contour.get(b, Vector3.UP), haut_contour.get(c, Vector3.UP))


static func _contour(n1: Vector2, n2: Vector2) -> Vector2:
	var s := n1 + n2
	if s.length_squared() < 0.0001:
		return n1
	s = s.normalized()
	var cosinus := maxf(s.dot(n1), 0.5)
	return s / cosinus


## Toit à quatre pans : [couleur, y_base, hauteur, [x0,z0, x1,z1, x2,z2, x3,z3]]
func _toit(t: Array) -> void:
	var col := couleur(int(t[0]))
	var y: float = t[1]
	var h: float = t[2]
	var q: Array = t[3]
	var coins: Array[Vector2] = []
	for i in 4:
		coins.append(Vector2(q[i * 2], q[i * 2 + 1]))
	var centre := (coins[0] + coins[1] + coins[2] + coins[3]) / 4.0
	# Petit débord du toit.
	for i in 4:
		coins[i] = centre + (coins[i] - centre) * 1.04 + (coins[i] - centre).normalized() * 0.25
	var l01 := coins[0].distance_to(coins[1])
	var l12 := coins[1].distance_to(coins[2])
	var axe: Vector2
	var longueur: float
	var largeur: float
	if l01 >= l12:
		axe = (coins[1] - coins[0]).normalized()
		longueur = l01
		largeur = l12
	else:
		axe = (coins[2] - coins[1]).normalized()
		longueur = l12
		largeur = l01
	var demi_faite := maxf((longueur - largeur) * 0.5, 0.0)
	var f1 := centre + axe * demi_faite
	var f2 := centre - axe * demi_faite
	var m := _morceau(centre.x, centre.y)
	var c3 := Vector3(centre.x, y + h * 0.5, centre.y)
	var sommets: Array[Vector3] = []
	for cc in coins:
		sommets.append(Vector3(cc.x, y, cc.y))
	var F1 := Vector3(f1.x, y + h, f1.y)
	var F2 := Vector3(f2.x, y + h, f2.y)
	for i in 4:
		var a := sommets[i]
		var b := sommets[(i + 1) % 4]
		# Chaque bord rejoint le point de faîte le plus proche (ou les deux pour un long pan).
		var milieu := (a + b) * 0.5
		var da := Vector2(a.x, a.z)
		var db := Vector2(b.x, b.z)
		var g1 := F1 if da.distance_to(f1) <= da.distance_to(f2) else F2
		var g2 := F1 if db.distance_to(f1) <= db.distance_to(f2) else F2
		var oa := _contour_toit(a, c3)
		var ob := _contour_toit(b, c3)
		var o_faite := Vector3(0, 1, 0)
		if g1 == g2:
			var nrm := (b - a).cross(g1 - a).normalized()
			if nrm.dot(milieu - c3) < 0:
				nrm = -nrm
			m.bati.triangle(a, b, g1, nrm, col, oa, ob, o_faite)
			m.collisions.append_array([a, b, g1])
		else:
			var nrm2 := (b - a).cross(g2 - a).normalized()
			if nrm2.dot(milieu - c3) < 0:
				nrm2 = -nrm2
			m.bati.triangle(a, b, g2, nrm2, col, oa, ob, o_faite)
			m.bati.triangle(a, g2, g1, nrm2, col, oa, o_faite, o_faite)
			m.collisions.append_array([a, b, g2, a, g2, g1])
	# Dessous du débord, pour ne pas voir à travers depuis la rue.
	m.bati.triangle(sommets[0], sommets[1], sommets[2], Vector3.DOWN, col, Vector3.DOWN, Vector3.DOWN, Vector3.DOWN)
	m.bati.triangle(sommets[0], sommets[2], sommets[3], Vector3.DOWN, col, Vector3.DOWN, Vector3.DOWN, Vector3.DOWN)


static func _contour_toit(p: Vector3, centre: Vector3) -> Vector3:
	var d := Vector3(p.x - centre.x, 0, p.z - centre.z).normalized()
	return Vector3(d.x, 0.5, d.z)


## Flèche de clocher : [couleur, x, z, y_base, rayon, y_pointe, côtés]
func _fleche(f: Array) -> void:
	var col := couleur(int(f[0]))
	var x: float = f[1]
	var z: float = f[2]
	var y0: float = f[3]
	var r: float = f[4]
	var y1: float = f[5]
	var cotes: int = int(f[6])
	var m := _morceau(x, z)
	var pointe := Vector3(x, y1, z)
	var base := Vector3(x, y0, z)
	for i in cotes:
		var a0 := TAU * i / cotes + PI / cotes
		var a1 := TAU * (i + 1) / cotes + PI / cotes
		var pa := Vector3(x + cos(a0) * r, y0, z + sin(a0) * r)
		var pb := Vector3(x + cos(a1) * r, y0, z + sin(a1) * r)
		var milieu := (pa + pb) * 0.5
		var nrm := (pb - pa).cross(pointe - pa).normalized()
		if nrm.dot(milieu - base) < 0:
			nrm = -nrm
		var oa := Vector3(cos(a0), 0.3, sin(a0))
		var ob := Vector3(cos(a1), 0.3, sin(a1))
		m.bati.triangle(pa, pb, pointe, nrm, col, oa, ob, Vector3.UP)
		m.collisions.append_array([pa, pb, pointe])


func _poser_morceaux(racine: Node3D) -> void:
	for cle in morceaux:
		var m: Morceau = morceaux[cle]
		var noeud := Node3D.new()
		noeud.name = "Morceau_%d_%d" % [cle.x, cle.y]
		racine.add_child(noeud)
		if not m.bati.vide():
			_instance(noeud, "Batiments", m.bati.maillage(true), mat_bati, true)
		if not m.sol.vide():
			_instance(noeud, "Sol", m.sol.maillage(false), mat_sol, false)
		if not m.eau.vide():
			_instance(noeud, "Eau", m.eau.maillage(false), mat_eau, false)
		if not m.collisions.is_empty():
			var corps := StaticBody3D.new()
			corps.name = "Collisions"
			corps.collision_layer = COUCHE_DECOR
			var forme := ConcavePolygonShape3D.new()
			forme.backface_collision = true
			forme.set_faces(m.collisions)
			var cs := CollisionShape3D.new()
			cs.shape = forme
			corps.add_child(cs)
			noeud.add_child(corps)


func _instance(parent: Node3D, nom: String, mesh: Mesh, mat: Material, ombre: bool) -> void:
	var mi := MeshInstance3D.new()
	mi.name = nom
	mi.mesh = mesh
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if ombre else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)


func _sol(racine: Node3D, limites: Array) -> void:
	var minx: float = limites[0]
	var minz: float = limites[1]
	var maxx: float = limites[2]
	var maxz: float = limites[3]
	var centre := Vector3((minx + maxx) * 0.5, 0, (minz + maxz) * 0.5)
	var taille := Vector2(maxx - minx, maxz - minz)
	var tas := Tas.new()
	var marge := 900.0
	var col_ville := couleur(0xC8C3BA)
	var col_loin := couleur(0xA9C08C)
	var coins := [
		Vector3(minx, 0, minz), Vector3(maxx, 0, minz), Vector3(maxx, 0, maxz), Vector3(minx, 0, maxz)]
	tas.triangle(coins[0], coins[1], coins[2], Vector3.UP, col_ville, Vector3.UP, Vector3.UP, Vector3.UP)
	tas.triangle(coins[0], coins[2], coins[3], Vector3.UP, col_ville, Vector3.UP, Vector3.UP, Vector3.UP)
	# Campagne autour de la zone construite, un peu plus basse.
	var a := Vector3(minx - marge, -0.05, minz - marge)
	var b := Vector3(maxx + marge, -0.05, minz - marge)
	var c := Vector3(maxx + marge, -0.05, maxz + marge)
	var d := Vector3(minx - marge, -0.05, maxz + marge)
	tas.triangle(a, b, c, Vector3.UP, col_loin, Vector3.UP, Vector3.UP, Vector3.UP)
	tas.triangle(a, c, d, Vector3.UP, col_loin, Vector3.UP, Vector3.UP, Vector3.UP)
	_instance(racine, "Sol", tas.maillage(false), mat_sol, false)
	var corps := StaticBody3D.new()
	corps.name = "SolCollision"
	corps.collision_layer = COUCHE_DECOR
	var forme := BoxShape3D.new()
	forme.size = Vector3(taille.x + 200, 2, taille.y + 200)
	var cs := CollisionShape3D.new()
	cs.shape = forme
	cs.position = centre + Vector3(0, -1, 0)
	corps.add_child(cs)
	racine.add_child(corps)


func _arbres(racine: Node3D, arbres: Array) -> void:
	if arbres.is_empty():
		return
	var tas := Tas.new()
	_boule(tas, Vector3(0, 0.0, 0), Vector3(0.22, 2.6, 0.22), couleur(0x8A6A4E), 6, 2, true)
	_boule(tas, Vector3(0, 3.6, 0), Vector3(1.9, 1.7, 1.9), couleur(0xFFFFFF), 10, 7, false)
	_boule(tas, Vector3(0.9, 3.0, 0.5), Vector3(1.3, 1.2, 1.3), couleur(0xFFFFFF), 8, 6, false)
	_boule(tas, Vector3(-0.8, 3.1, -0.6), Vector3(1.3, 1.25, 1.3), couleur(0xFFFFFF), 8, 6, false)
	_boule(tas, Vector3(0.1, 4.7, 0.1), Vector3(1.1, 1.0, 1.1), couleur(0xFFFFFF), 8, 6, false)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = tas.maillage(false)
	mm.instance_count = arbres.size()
	var verts := [couleur(0x6DB84E), couleur(0x5AA845), couleur(0x7CC75A), couleur(0x8BCB4F)]
	var corps := StaticBody3D.new()
	corps.name = "ArbresCollision"
	corps.collision_layer = COUCHE_DECOR
	var tronc := CylinderShape3D.new()
	tronc.radius = 0.35
	tronc.height = 4.0
	for i in arbres.size():
		var a: Array = arbres[i]
		var e: float = a[2]
		var t := Transform3D(Basis().rotated(Vector3.UP, float(i) * 1.7).scaled(Vector3(e, e, e)), Vector3(a[0], 0, a[1]))
		mm.set_instance_transform(i, t)
		mm.set_instance_color(i, verts[int(a[3]) % verts.size()])
		var cs := CollisionShape3D.new()
		cs.shape = tronc
		cs.position = Vector3(a[0], 2.0, a[1])
		corps.add_child(cs)
	var mmi := MultiMeshInstance3D.new()
	mmi.name = "Arbres"
	mmi.multimesh = mm
	mmi.material_override = mat_arbre
	racine.add_child(mmi)
	racine.add_child(corps)


## Ellipsoïde ou cylindre à facettes, en couleur de sommet.
func _boule(tas: Tas, centre: Vector3, rayon: Vector3, col: Color, segs: int, anneaux: int, cylindre: bool) -> void:
	var grille := []
	for j in anneaux + 1:
		var ligne := []
		var v := float(j) / anneaux
		for i in segs:
			var u := TAU * i / segs
			var p: Vector3
			var nrm: Vector3
			if cylindre:
				p = Vector3(cos(u), v, sin(u))
				nrm = Vector3(cos(u), 0, sin(u))
				p = centre + Vector3(p.x * rayon.x, p.y * rayon.y, p.z * rayon.z)
			else:
				var phi := PI * v
				nrm = Vector3(sin(phi) * cos(u), -cos(phi), sin(phi) * sin(u))
				p = centre + Vector3(nrm.x * rayon.x, nrm.y * rayon.y, nrm.z * rayon.z)
			ligne.append([p, nrm])
		grille.append(ligne)
	for j in anneaux:
		for i in segs:
			var a: Array = grille[j][i]
			var b: Array = grille[j][(i + 1) % segs]
			var c: Array = grille[j + 1][(i + 1) % segs]
			var d: Array = grille[j + 1][i]
			var n1: Vector3 = (a[1] + b[1] + c[1]).normalized()
			var n2: Vector3 = (a[1] + c[1] + d[1]).normalized()
			_tri_lisse(tas, a, b, c, n1, col)
			_tri_lisse(tas, a, c, d, n2, col)


func _tri_lisse(tas: Tas, a: Array, b: Array, c: Array, face: Vector3, col: Color) -> void:
	var pa: Vector3 = a[0]
	var pb: Vector3 = b[0]
	var pc: Vector3 = c[0]
	if (pb - pa).cross(pc - pa).dot(face) > 0.0:
		var t := pb
		pb = pc
		pc = t
		var tb: Array = b
		b = c
		c = tb
	tas.v.append_array([pa, pb, pc])
	tas.n.append_array([a[1], b[1], c[1]])
	tas.c.append_array([col, col, col])
	for k in 9:
		tas.o.append(0.0)


func _reperes(racine: Node3D, reperes: Array) -> void:
	for r in reperes:
		var l := Label3D.new()
		l.text = r[0]
		l.position = Vector3(r[1], r[3], r[2])
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.no_depth_test = true
		l.fixed_size = true
		l.pixel_size = 0.0011
		l.font_size = 48
		l.outline_size = 14
		l.modulate = Color(1, 1, 1)
		l.outline_modulate = Color(0.18, 0.12, 0.3)
		l.visibility_range_end = 700.0
		racine.add_child(l)
