extends RefCounted
## Outils pour fabriquer des maillages en couleurs de sommet (style toon) :
## triangles orientés, boîtes, cylindres, ellipsoïdes.

var v := PackedVector3Array()
var n := PackedVector3Array()
var c := PackedColorArray()
var o := PackedColorArray()        # direction du contour, puis le niveau du rez-de-chaussée
var uv := PackedVector2Array()
var uv2 := PackedVector2Array()
var sols := PackedVector2Array()   # le sol aux deux bouts du mur, compté depuis ce niveau

## Ce que toon.gdshader doit savoir des murs qu'on pose : à régler avant `triangle`. Seuls les murs de la
## ville en ont besoin ; ailleurs, `pentes` reste faux et rien n'est rangé.
var pentes := false
var niveau := 0.0
var sol := Vector2.ZERO


func point(p: Vector3, normale: Vector3, couleur: Color, contour: Vector3,
		u: Vector2 = Vector2.ZERO, u2: Vector2 = Vector2.ZERO) -> void:
	v.append(p)
	n.append(normale)
	c.append(couleur)
	o.append(Color(contour.x, contour.y, contour.z, niveau))
	uv.append(u)
	uv2.append(u2)
	if pentes:
		sols.append(sol)


## Triangle dont la face avant regarde vers `normale`
## (Godot affiche les faces dont les sommets tournent dans le sens horaire).
func triangle(a: Vector3, b: Vector3, c2: Vector3, normale: Vector3, couleur: Color,
		oa: Vector3, ob: Vector3, oc: Vector3,
		ua := Vector2.ZERO, ub := Vector2.ZERO, uc := Vector2.ZERO, u2 := Vector2.ZERO) -> void:
	if (b - a).cross(c2 - a).dot(normale) > 0.0:
		point(a, normale, couleur, oa, ua, u2)
		point(c2, normale, couleur, oc, uc, u2)
		point(b, normale, couleur, ob, ub, u2)
	else:
		point(a, normale, couleur, oa, ua, u2)
		point(b, normale, couleur, ob, ub, u2)
		point(c2, normale, couleur, oc, uc, u2)


func vide() -> bool:
	return v.is_empty()


func maillage(avec_contour: bool) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_COLOR] = c
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	var drapeaux := 0
	if avec_contour:
		# En demi-précision : deux fois moins de mémoire, et les niveaux sont des multiples de 1/32 m.
		arrays[Mesh.ARRAY_CUSTOM0] = _demi(o.to_byte_array(), v.size(), Image.FORMAT_RGBAF, Image.FORMAT_RGBAH)
		drapeaux = Mesh.ARRAY_CUSTOM_RGBA_HALF << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
		if pentes:
			arrays[Mesh.ARRAY_CUSTOM1] = _demi(sols.to_byte_array(), v.size(), Image.FORMAT_RGF, Image.FORMAT_RGH)
			drapeaux |= Mesh.ARRAY_CUSTOM_RG_HALF << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, drapeaux)
	return m


## Des nombres sur quatre octets ramenés à deux, d'un seul coup.
static func _demi(octets: PackedByteArray, combien: int, de: Image.Format, vers: Image.Format) -> PackedByteArray:
	var large := mini(combien, 4096)
	var haut := ceili(float(combien) / large)
	var taille := octets.size() / combien
	var utile := combien * taille / 2
	octets.resize(large * haut * taille)
	var im := Image.create_from_data(large, haut, false, de, octets)
	im.convert(vers)
	return im.get_data().slice(0, utile)


## Boîte centrée sur `centre`, tournée de `angle` autour de l'axe vertical.
func boite(centre: Vector3, taille: Vector3, col: Color, angle := 0.0) -> void:
	var b := Basis(Vector3.UP, angle)
	var h := taille * 0.5
	var faces := [
		[Vector3.RIGHT, Vector3.UP, Vector3.BACK], [Vector3.LEFT, Vector3.UP, Vector3.FORWARD],
		[Vector3.UP, Vector3.BACK, Vector3.RIGHT], [Vector3.DOWN, Vector3.FORWARD, Vector3.RIGHT],
		[Vector3.BACK, Vector3.UP, Vector3.LEFT], [Vector3.FORWARD, Vector3.UP, Vector3.RIGHT],
	]
	for f in faces:
		var nrm: Vector3 = f[0]
		var a1: Vector3 = f[1]
		var a2: Vector3 = f[2]
		var ce := nrm * h
		var e1 := a1 * h
		var e2 := a2 * h
		var p := [ce - e1 - e2, ce + e1 - e2, ce + e1 + e2, ce - e1 + e2]
		var q: Array[Vector3] = []
		var oc: Array[Vector3] = []
		for k in 4:
			q.append(centre + b * (p[k] as Vector3))
			oc.append(b * ((p[k] as Vector3) / h).normalized())
		var nw := b * nrm
		triangle(q[0], q[1], q[2], nw, col, oc[0], oc[1], oc[2])
		triangle(q[0], q[2], q[3], nw, col, oc[0], oc[2], oc[3])


## Ellipsoïde (ou cylindre si `cylindre`) à facettes, normales lisses.
func boule(centre: Vector3, rayon: Vector3, col: Color, segs: int, anneaux: int, cylindre := false) -> void:
	var grille := []
	for j in anneaux + 1:
		var ligne := []
		var t := float(j) / anneaux
		for i in segs:
			var u := TAU * i / segs
			var p: Vector3
			var nrm: Vector3
			if cylindre:
				nrm = Vector3(cos(u), 0, sin(u))
				p = centre + Vector3(nrm.x * rayon.x, t * rayon.y, nrm.z * rayon.z)
			else:
				var phi := PI * t
				nrm = Vector3(sin(phi) * cos(u), -cos(phi), sin(phi) * sin(u))
				p = centre + Vector3(nrm.x * rayon.x, nrm.y * rayon.y, nrm.z * rayon.z)
			ligne.append([p, nrm])
		grille.append(ligne)
	for j in anneaux:
		for i in segs:
			var a: Array = grille[j][i]
			var b: Array = grille[j][(i + 1) % segs]
			var c3: Array = grille[j + 1][(i + 1) % segs]
			var d: Array = grille[j + 1][i]
			_tri_lisse(a, b, c3, col)
			_tri_lisse(a, c3, d, col)
	if cylindre:
		var haut := centre + Vector3(0, rayon.y, 0)
		for i in segs:
			var a: Vector3 = grille[anneaux][i][0]
			var b: Vector3 = grille[anneaux][(i + 1) % segs][0]
			triangle(a, b, haut, Vector3.UP, col, Vector3.UP, Vector3.UP, Vector3.UP)


## Barre ronde entre deux points quelconques (bras d'un auvent, aiguille, câble).
func barre(a: Vector3, b: Vector3, rayon: float, col: Color, segs := 6) -> void:
	var axe := (b - a).normalized()
	var u := axe.cross(Vector3.UP if absf(axe.y) < 0.9 else Vector3.RIGHT).normalized()
	var w := axe.cross(u)
	for i in segs:
		var n0 := u * cos(TAU * i / segs) + w * sin(TAU * i / segs)
		var n1 := u * cos(TAU * (i + 1) / segs) + w * sin(TAU * (i + 1) / segs)
		_tri_lisse([a + n0 * rayon, n0], [a + n1 * rayon, n1], [b + n1 * rayon, n1], col)
		_tri_lisse([a + n0 * rayon, n0], [b + n1 * rayon, n1], [b + n0 * rayon, n0], col)
		for bout in [[a, -axe], [b, axe]]:
			triangle(bout[0], bout[0] + n0 * rayon, bout[0] + n1 * rayon, bout[1], col, bout[1], n0, n1)


func _tri_lisse(a: Array, b: Array, c3: Array, col: Color) -> void:
	var face: Vector3 = (a[1] + b[1] + c3[1]).normalized()
	var pa: Vector3 = a[0]
	var pb: Vector3 = b[0]
	var pc: Vector3 = c3[0]
	var na: Vector3 = a[1]
	var nb: Vector3 = b[1]
	var nc: Vector3 = c3[1]
	if (pb - pa).cross(pc - pa).dot(face) > 0.0:
		point(pa, na, col, na)
		point(pc, nc, col, nc)
		point(pb, nb, col, nb)
	else:
		point(pa, na, col, na)
		point(pb, nb, col, nb)
		point(pc, nc, col, nc)


static func couleur(hex: int, bandes := false) -> Color:
	var col := Color8((hex >> 16) & 255, (hex >> 8) & 255, hex & 255).srgb_to_linear()
	col.a = 0.0 if bandes else 1.0
	return col
