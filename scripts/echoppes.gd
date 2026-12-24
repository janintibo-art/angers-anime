extends RefCounted
## Ce que se partagent les boutiques, les salles et la rue : les couleurs vives des boîtes et des mangas, le dé à vingt
## faces des « Dés Pipés », et les écriteaux.

const Tas := preload("res://scripts/maillage.gd")

const VIFS := [Color(0.86, 0.26, 0.24), Color(0.96, 0.74, 0.22), Color(0.22, 0.46, 0.74), Color(0.30, 0.62, 0.42),
	Color(0.56, 0.32, 0.64), Color(0.94, 0.52, 0.20), Color(0.24, 0.62, 0.70), Color(0.92, 0.88, 0.78)]
const TENDRES := [Color(0.96, 0.48, 0.62), Color(0.34, 0.62, 0.92), Color(0.98, 0.80, 0.30), Color(0.40, 0.76, 0.56),
	Color(0.62, 0.44, 0.84), Color(0.95, 0.42, 0.32), Color(0.97, 0.95, 0.92), Color(0.22, 0.22, 0.30)]


## Dé à vingt faces, arêtes vives, une face sur trois un peu plus claire.
static func _de_vingt(t: Tas, centre: Vector3, rayon: float, couleur: Color, tour := 0.4) -> void:
	var g := (1.0 + sqrt(5.0)) / 2.0
	var pts: Array[Vector3] = []
	for a in [-1.0, 1.0]:
		for b in [-g, g]:
			pts.append(Vector3(0, a, b))
			pts.append(Vector3(a, b, 0))
			pts.append(Vector3(b, 0, a))
	var base := Basis(Vector3.UP, tour) * Basis(Vector3.RIGHT, 0.36)
	for i in pts.size():
		pts[i] = base * pts[i].normalized() * rayon
	var n := 0
	var cote := pts[0].distance_to(pts[0])
	for i in range(1, pts.size()):
		var d := pts[0].distance_to(pts[i])
		if cote == 0.0 or d < cote:
			cote = d
	for i in pts.size():
		for j in range(i + 1, pts.size()):
			for k in range(j + 1, pts.size()):
				if pts[i].distance_to(pts[j]) > cote * 1.05 or pts[j].distance_to(pts[k]) > cote * 1.05 or pts[i].distance_to(pts[k]) > cote * 1.05:
					continue
				var nrm := (pts[i] + pts[j] + pts[k]).normalized()
				n += 1
				t.triangle(centre + pts[i], centre + pts[j], centre + pts[k], nrm, couleur.lightened(0.16 * (n % 3)), nrm, nrm, nrm)


## Écriteau posé dans la pièce : `angle` autour de la verticale (0 : il se lit depuis +Z).
static func ecriteau(piece: Node3D, texte: String, ou: Vector3, angle: float, taille := 30, couleur := Color(0.16, 0.12, 0.20), bord := 0) -> Label3D:
	var l := Label3D.new()
	l.text = texte
	# Les petits caractères se lisent de près : on les dessine en grand, puis on les réduit.
	var fois := maxi(1, ceili(48.0 / taille))
	l.font_size = taille * fois
	l.outline_size = bord * fois
	l.outline_modulate = Color(1, 1, 1)
	l.pixel_size = 0.004 / fois
	l.modulate = couleur
	l.position = ou
	l.rotation.y = angle
	l.double_sided = false                       # la caméra passe parfois derrière : à l'envers, il n'y a rien à lire
	l.add_to_group("ecriteaux")
	piece.add_child(l)
	return l
