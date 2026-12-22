extends RefCounted
## Décor des deux boutiques où le roi peut s'armer, jeux de société (« Les Dés Pipés ») et
## mangas (« Au Sabre d'Encre »), et du poste du guet. Lieux inventés, comme tous ceux du jeu.
## Appelé par interieurs.gd ; les armes exposées sont posées par larcin.gd, car elles s'en vont.

const Tas := preload("res://scripts/maillage.gd")
const Modeles := preload("res://scripts/modeles.gd")

const MURS := {"jeux": Color(0.46, 0.62, 0.62), "mangas": Color(0.97, 0.88, 0.89), "guet": Color(0.80, 0.86, 0.90)}
const SOLS := {"jeux": Color(0.58, 0.42, 0.30), "mangas": Color(0.82, 0.70, 0.55), "guet": Color(0.62, 0.66, 0.70)}
const BOIS := Color(0.50, 0.34, 0.23)
const VIFS := [Color(0.86, 0.26, 0.24), Color(0.96, 0.74, 0.22), Color(0.22, 0.46, 0.74), Color(0.30, 0.62, 0.42),
	Color(0.56, 0.32, 0.64), Color(0.94, 0.52, 0.20), Color(0.24, 0.62, 0.70), Color(0.92, 0.88, 0.78)]
const TENDRES := [Color(0.96, 0.48, 0.62), Color(0.34, 0.62, 0.92), Color(0.98, 0.80, 0.30), Color(0.40, 0.76, 0.56),
	Color(0.62, 0.44, 0.84), Color(0.95, 0.42, 0.32), Color(0.97, 0.95, 0.92), Color(0.22, 0.22, 0.30)]


static func _alea(k: int) -> int:
	return absi((k * 7919 + 104729) * 31 % 9973)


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


## Rayon de boîtes de jeux : de grandes boîtes plates empilées ou debout, avec leur bandeau clair.
static func _rayon_jeux(t: Tas, centre: Vector3, longueur: float, le_long_x: bool, vers: float, graine: int, hauteur := 2.3) -> void:
	var prof := 0.42
	var dim := func(l: float, h: float, p: float) -> Vector3: return Vector3(l, h, p) if le_long_x else Vector3(p, h, l)
	var ou := func(l: float, y: float, p: float) -> Vector3: return centre + (Vector3(l, y, p * vers) if le_long_x else Vector3(p * vers, y, l))
	t.boite(ou.call(0.0, hauteur * 0.5, -prof * 0.45), dim.call(longueur, hauteur, 0.04), BOIS.darkened(0.25))
	for cote in [-0.5, 0.5]:
		t.boite(ou.call(longueur * cote, hauteur * 0.5, 0.0), dim.call(0.05, hauteur, prof), BOIS)
	var niveaux := int(hauteur / 0.56)
	for n in niveaux + 1:
		var y := 0.10 + n * (hauteur - 0.14) / niveaux
		t.boite(ou.call(0.0, y, 0.0), dim.call(longueur, 0.045, prof), BOIS)
		if n == niveaux:
			break
		var d := -longueur * 0.5 + 0.08
		var k := 0
		while d < longueur * 0.5 - 0.36:
			var a := _alea(graine * 211 + n * 37 + k)
			k += 1
			var col: Color = VIFS[a % VIFS.size()]
			if a % 11 == 0:
				d += 0.22
				continue
			if a % 3 != 0:
				# Pile de boîtes à plat.
				var large := 0.34 + 0.02 * (a % 4)
				var yy := y + 0.025
				for e in 2 + a % 3:
					var c2: Color = VIFS[(a + e * 3) % VIFS.size()]
					t.boite(ou.call(d + large * 0.5, yy + 0.052, 0.0), dim.call(large, 0.10, 0.34), c2)
					t.boite(ou.call(d + large * 0.5, yy + 0.052, 0.172), dim.call(large * 0.55, 0.045, 0.008), c2.lightened(0.6))
					yy += 0.108
				d += large + 0.05
			else:
				# Une boîte debout, de face, avec un dessin tout simple.
				var h := 0.34
				t.boite(ou.call(d + 0.17, y + 0.025 + h * 0.5, 0.08), dim.call(0.33, h, 0.08), col)
				t.boite(ou.call(d + 0.17, y + 0.025 + h * 0.80, 0.123), dim.call(0.25, 0.05, 0.008), col.lightened(0.7))
				t.boite(ou.call(d + 0.17, y + 0.025 + h * 0.40, 0.123), dim.call(0.13, 0.13, 0.008), (VIFS[(a + 5) % VIFS.size()] as Color).lightened(0.2))
				d += 0.38


## Rayon de mangas : des tranches fines rangées par séries, un tome de face de temps en temps.
static func _rayon_mangas(t: Tas, centre: Vector3, longueur: float, le_long_x: bool, vers: float, graine: int, hauteur := 2.2) -> void:
	var blanc := Color(0.96, 0.94, 0.92)
	var prof := 0.30
	var dim := func(l: float, h: float, p: float) -> Vector3: return Vector3(l, h, p) if le_long_x else Vector3(p, h, l)
	var ou := func(l: float, y: float, p: float) -> Vector3: return centre + (Vector3(l, y, p * vers) if le_long_x else Vector3(p * vers, y, l))
	t.boite(ou.call(0.0, hauteur * 0.5, -prof * 0.45), dim.call(longueur, hauteur, 0.03), blanc.darkened(0.18))
	for cote in [-0.5, 0.5]:
		t.boite(ou.call(longueur * cote, hauteur * 0.5, 0.0), dim.call(0.04, hauteur, prof), blanc)
	var niveaux := int(hauteur / 0.36)
	for n in niveaux + 1:
		var y := 0.08 + n * (hauteur - 0.10) / niveaux
		t.boite(ou.call(0.0, y, 0.0), dim.call(longueur, 0.03, prof), blanc)
		if n == niveaux:
			break
		var d := -longueur * 0.5 + 0.06
		var serie := 0
		while d < longueur * 0.5 - 0.30:
			var a := _alea(graine * 173 + n * 41 + serie)
			serie += 1
			var col: Color = TENDRES[a % TENDRES.size()]
			if a % 6 == 0:
				# Le dernier tome, de face : fond de couleur, disque et bandeau de titre.
				t.boite(ou.call(d + 0.09, y + 0.145, 0.06), dim.call(0.17, 0.25, 0.03), col)
				t.boite(ou.call(d + 0.09, y + 0.125, 0.077), dim.call(0.10, 0.10, 0.006), (TENDRES[(a + 3) % TENDRES.size()] as Color))
				t.boite(ou.call(d + 0.09, y + 0.235, 0.077), dim.call(0.14, 0.035, 0.006), blanc)
				d += 0.21
				continue
			var tomes := 3 + a % 6
			for k in tomes:
				if d > longueur * 0.5 - 0.08:
					break
				var h := 0.225 + 0.012 * (a % 3)
				t.boite(ou.call(d + 0.024, y + 0.015 + h * 0.5, 0.02), dim.call(0.043, h, 0.18), col.darkened(0.06 * (k % 2)))
				t.boite(ou.call(d + 0.024, y + 0.015 + h * 0.72, 0.112), dim.call(0.026, h * 0.30, 0.005), blanc)
				d += 0.049
			d += 0.02


## Écriteau posé dans la pièce : `angle` autour de la verticale (0 : il se lit depuis +Z).
static func ecriteau(piece: Node3D, texte: String, ou: Vector3, angle: float, taille := 30, couleur := Color(0.16, 0.12, 0.20), bord := 0) -> Label3D:
	var l := Label3D.new()
	l.text = texte
	l.font_size = taille
	l.outline_size = bord
	l.outline_modulate = Color(1, 1, 1)
	l.pixel_size = 0.004
	l.modulate = couleur
	l.position = ou
	l.rotation.y = angle
	l.add_to_group("ecriteaux")
	piece.add_child(l)
	return l


## « Les Dés Pipés » : jeux de société, table de partie, fanions, et le mur de l'épée au nord.
static func jeux(inter: Node3D, t: Tas, piece: Node3D) -> void:
	_rayon_jeux(t, Vector3(1.95, 0, 0.26), 2.0, true, 1.0, 1)
	_rayon_jeux(t, Vector3(7.35, 0, 0.26), 2.6, true, 1.0, 2)
	_rayon_jeux(t, Vector3(8.74, 0, 4.1), 5.0, false, -1.0, 3)
	_rayon_jeux(t, Vector3(3.2, 0, 6.74), 4.6, true, -1.0, 4)
	inter.call("_comptoir", t, Vector3(7.0, 0, 5.4), 2.4, Color(0.42, 0.24, 0.40), BOIS.lightened(0.15))
	_de_vingt(t, Vector3(6.96, 1.21, 4.55), 0.16, Color(0.80, 0.20, 0.18))
	for k in 3:
		_de_vingt(t, Vector3(6.82 + 0.10 * k, 1.09, 5.05 + 0.13 * (k % 2)), 0.035, VIFS[(k * 2 + 2) % 8], k * 0.9)
	# Le mur de l'épée : panneau de chêne, tenture rouge et deux flambeaux de théâtre.
	var or_ := Color(0.88, 0.68, 0.26)
	t.boite(Vector3(4.55, 1.68, 0.05), Vector3(1.90, 1.24, 0.08), BOIS.darkened(0.30))
	t.boite(Vector3(4.55, 1.68, 0.10), Vector3(1.70, 1.04, 0.03), Color(0.62, 0.14, 0.18))
	for cote in [-1.0, 1.0]:
		t.boite(Vector3(4.55 + cote * 0.85, 1.68, 0.12), Vector3(0.05, 1.12, 0.05), or_)
		t.boite(Vector3(4.55, 1.68 + cote * 0.53, 0.12), Vector3(1.75, 0.05, 0.05), or_)
		t.boule(Vector3(4.55 + cote * 1.22, 1.35, 0.16), Vector3(0.05, 0.42, 0.05), BOIS.darkened(0.2), 8, 1, true)
		t.boule(Vector3(4.55 + cote * 1.22, 1.75, 0.16), Vector3(0.10, 0.06, 0.10), Color(0.30, 0.28, 0.32), 8, 1, true)
		t.boule(Vector3(4.55 + cote * 1.22, 1.92, 0.16), Vector3(0.08, 0.15, 0.08), Color(1.0, 0.62, 0.16), 8, 5)
		t.boule(Vector3(4.55 + cote * 1.22, 1.89, 0.17), Vector3(0.045, 0.09, 0.05), Color(1.0, 0.90, 0.45), 8, 5)
	# Crochets dorés : la poignée et la lame reposent dessus, le fourreau est accroché plus bas.
	for crochet in [Vector2(4.10, 1.855), Vector2(4.93, 1.855), Vector2(4.36, 1.545), Vector2(4.90, 1.545)]:
		t.boite(Vector3(crochet.x, crochet.y, 0.17), Vector3(0.035, 0.03, 0.14), or_)
		t.boite(Vector3(crochet.x, crochet.y + 0.03, 0.235), Vector3(0.035, 0.06, 0.02), or_)
	t.boite(Vector3(4.55, 1.28, 0.125), Vector3(0.44, 0.15, 0.02), Color(0.98, 0.96, 0.90))
	# Table de partie : tapis vert, tuiles, pions et cartes.
	var tx := 3.5
	var tz := 4.75
	t.boite(Vector3(tx, 0.005, tz), Vector3(3.0, 0.012, 2.3), Color(0.60, 0.20, 0.24))
	t.boite(Vector3(tx, 0.012, tz), Vector3(2.7, 0.012, 2.0), Color(0.90, 0.76, 0.48))
	t.boite(Vector3(tx, 0.012, tz), Vector3(2.55, 0.016, 1.85), Color(0.60, 0.20, 0.24))
	t.boite(Vector3(tx, 0.73, tz), Vector3(1.75, 0.06, 1.10), BOIS)
	t.boite(Vector3(tx, 0.765, tz), Vector3(1.62, 0.02, 0.98), Color(0.22, 0.46, 0.34))
	for coin in [Vector2(-0.78, -0.46), Vector2(0.78, -0.46), Vector2(-0.78, 0.46), Vector2(0.78, 0.46)]:
		t.boite(Vector3(tx + coin.x, 0.36, tz + coin.y), Vector3(0.08, 0.70, 0.08), BOIS.darkened(0.15))
	var terres := [Color(0.36, 0.64, 0.30), Color(0.92, 0.78, 0.36), Color(0.62, 0.62, 0.66), Color(0.78, 0.42, 0.26), Color(0.60, 0.80, 0.42), Color(0.30, 0.56, 0.80)]
	for q in range(-2, 3):
		for r in range(-2, 3):
			if absi(q + r) > 2:
				continue
			var a := _alea((q + 3) * 7 + r + 3)
			var px := tx - 0.22 + 0.165 * (q + r * 0.5)
			var pz := tz + 0.143 * r
			t.boule(Vector3(px, 0.775, pz), Vector3(0.088, 0.016, 0.088), terres[a % 6], 6, 1, true)
			if a % 4 == 1:
				t.boule(Vector3(px, 0.79, pz), Vector3(0.018, 0.045, 0.018), VIFS[a % 5], 6, 3)
	for k in 5:
		t.boite(Vector3(tx + 0.42 + 0.08 * k, 0.779 + 0.003 * k, tz + 0.28 - 0.02 * k), Vector3(0.10, 0.004, 0.15), Color(0.97, 0.95, 0.90), 0.25 * k - 0.4)
	_de_vingt(t, Vector3(tx + 0.52, 0.81, tz - 0.20), 0.04, Color(0.24, 0.40, 0.80))
	_de_vingt(t, Vector3(tx + 0.64, 0.81, tz - 0.12), 0.04, Color(0.86, 0.66, 0.20), 1.4)
	for s in [Vector2(-0.55, 0.92), Vector2(0.45, 0.92), Vector2(-1.22, 0.0), Vector2(1.22, 0.0)]:
		t.boule(Vector3(tx + s.x, 0.0, tz + s.y), Vector3(0.05, 0.44, 0.05), Color(0.25, 0.24, 0.28), 6, 1, true)
		t.boule(Vector3(tx + s.x, 0.44, tz + s.y), Vector3(0.20, 0.06, 0.20), VIFS[absi(int(s.x * 10.0)) % 4], 10, 1, true)
	# Vitrine de figurines, près de la fenêtre.
	t.boite(Vector3(0.75, 0.45, 6.1), Vector3(0.7, 0.9, 1.3), BOIS)
	t.boite(Vector3(0.75, 0.92, 6.1), Vector3(0.66, 0.03, 1.26), Color(0.88, 0.93, 0.95))
	for k in 5:
		var z := 5.62 + 0.24 * k
		var col: Color = VIFS[(k * 3 + 1) % 8]
		t.boule(Vector3(0.75, 0.935, z), Vector3(0.07, 0.02, 0.07), Color(0.24, 0.24, 0.28), 8, 1, true)
		t.boule(Vector3(0.75, 1.03, z), Vector3(0.045, 0.08, 0.04), col, 8, 5)
		t.boule(Vector3(0.75, 1.14, z), Vector3(0.036, 0.04, 0.036), Color(0.95, 0.80, 0.66), 8, 5)
		t.boite(Vector3(0.80, 1.08, z + 0.055), Vector3(0.012, 0.20, 0.012), Color(0.85, 0.87, 0.92))
	# Fanions tendus sous le plafond.
	for rang in 2:
		for k in 15:
			var x := 0.9 + k * 0.52
			var creux := 0.16 * sin(PI * float(k) / 14.0)
			t.boite(Vector3(x, 2.98 - creux, 1.70 + rang * 4.6), Vector3(0.24, 0.26, 0.012), VIFS[(k * 3 + rang) % 7])
	t.boite(Vector3(4.55, 2.50, 0.05), Vector3(1.30, 0.32, 0.05), Color(0.98, 0.96, 0.90))
	ecriteau(piece, "NE PAS TOUCHER\n(jet de Volonté requis)", Vector3(4.55, 2.50, 0.085), 0.0, 28)
	t.boite(Vector3(8.95, 2.76, 5.4), Vector3(0.06, 0.62, 2.7), BOIS.darkened(0.35))
	ecriteau(piece, "LES DÉS PIPÉS", Vector3(8.90, 2.84, 5.4), -PI / 2.0, 76, Color(1.0, 0.86, 0.50))
	ecriteau(piece, "parties perdues, amitiés testées", Vector3(8.90, 2.58, 5.4), -PI / 2.0, 32, Color(1.0, 0.95, 0.82))


## « Au Sabre d'Encre » : rayons de mangas, nouveautés, machines à capsules, et l'autel du katana au sud.
static func mangas(inter: Node3D, t: Tas, piece: Node3D) -> void:
	_rayon_mangas(t, Vector3(4.6, 0, 0.18), 6.6, true, 1.0, 1)
	_rayon_mangas(t, Vector3(8.82, 0, 2.9), 5.2, false, -1.0, 2)
	_rayon_mangas(t, Vector3(1.75, 0, 6.82), 1.9, true, -1.0, 3)
	_rayon_mangas(t, Vector3(7.5, 0, 6.82), 2.4, true, -1.0, 4)
	inter.call("_comptoir", t, Vector3(7.0, 0, 1.7), 2.2, Color(0.96, 0.62, 0.72), Color(0.98, 0.96, 0.94))
	# L'autel du katana : estrade noire, tenture blanche au disque rouge, deux lanternes.
	var ax := 4.6
	t.boite(Vector3(ax, 1.75, 6.95), Vector3(2.5, 1.9, 0.05), Color(0.97, 0.95, 0.92))
	t.boite(Vector3(ax, 2.72, 6.92), Vector3(2.7, 0.09, 0.10), Color(0.20, 0.17, 0.24))
	t.boule(Vector3(ax, 1.90, 6.915), Vector3(0.46, 0.46, 0.02), Color(0.86, 0.22, 0.24), 32, 16)
	t.boite(Vector3(ax, 0.30, 6.55), Vector3(2.0, 0.60, 0.62), Color(0.20, 0.17, 0.24))
	t.boite(Vector3(ax, 0.62, 6.55), Vector3(2.1, 0.05, 0.70), Color(0.62, 0.16, 0.20))
	for cote in [-1.0, 1.0]:
		var sx := ax + float(cote) * 0.34
		t.boite(Vector3(sx, 0.67, 6.52), Vector3(0.07, 0.05, 0.34), Color(0.30, 0.18, 0.14))
		t.boite(Vector3(sx, 0.86, 6.62), Vector3(0.06, 0.42, 0.06), Color(0.30, 0.18, 0.14))
		for y in [0.82, 1.03]:
			t.boite(Vector3(sx, y, 6.55), Vector3(0.05, 0.035, 0.14), Color(0.30, 0.18, 0.14))
			t.boite(Vector3(sx, y + 0.03, 6.485), Vector3(0.05, 0.05, 0.025), Color(0.30, 0.18, 0.14))
		_lanterne(t, Vector3(ax + float(cote) * 1.45, 2.05, 6.55), Color(0.92, 0.30, 0.28))
	# Table des nouveautés au milieu.
	t.boite(Vector3(5.1, 0.36, 3.6), Vector3(1.5, 0.72, 1.5), Color(0.97, 0.95, 0.93))
	t.boite(Vector3(5.1, 0.74, 3.6), Vector3(1.62, 0.05, 1.62), Color(0.35, 0.62, 0.90))
	for k in 12:
		var a := _alea(k + 60)
		var px := 4.60 + 0.34 * (k % 4)
		var pz := 3.12 + 0.48 * (k / 4)
		var col: Color = TENDRES[a % 6]
		for e in 2 + a % 4:
			t.boite(Vector3(px, 0.785 + 0.036 * e, pz), Vector3(0.24, 0.033, 0.34), (TENDRES[(a + e) % 6] as Color).lightened(0.12))
		var dessus := 0.785 + 0.036 * (2 + a % 4) - 0.017
		t.boite(Vector3(px, dessus + 0.003, pz + 0.03), Vector3(0.15, 0.005, 0.15), col.lightened(0.55))
		t.boite(Vector3(px, dessus + 0.003, pz - 0.12), Vector3(0.19, 0.005, 0.05), Color(0.98, 0.97, 0.95))
	# Machines à capsules, de chaque côté de la vitrine du fond.
	for k in 2:
		var gz := 0.55 + 0.62 * k
		var rouge: Color = [Color(0.88, 0.24, 0.26), Color(0.28, 0.56, 0.88)][k]
		t.boite(Vector3(0.62, 0.42, gz), Vector3(0.52, 0.84, 0.52), rouge)
		t.boite(Vector3(0.89, 0.46, gz), Vector3(0.03, 0.30, 0.30), Color(0.96, 0.95, 0.93))
		t.boule(Vector3(0.92, 0.52, gz), Vector3(0.03, 0.06, 0.06), Color(0.80, 0.80, 0.84), 8, 4)
		t.boite(Vector3(0.89, 0.18, gz), Vector3(0.03, 0.13, 0.20), Color(0.16, 0.14, 0.20))
		for j in 16:
			var b := _alea(j + 200 + 30 * k)
			t.boule(Vector3(0.46 + 0.105 * (j % 4), 0.90 + 0.10 * (j / 8), gz - 0.16 + 0.105 * ((j / 2) % 4)), Vector3(0.055, 0.055, 0.055), TENDRES[b % 6], 7, 5)
		t.boite(Vector3(0.62, 1.24, gz), Vector3(0.54, 0.06, 0.54), rouge)
		for coin in [Vector2(-0.24, -0.24), Vector2(0.24, -0.24), Vector2(-0.24, 0.24), Vector2(0.24, 0.24)]:
			t.boite(Vector3(0.62 + coin.x, 1.04, gz + coin.y), Vector3(0.03, 0.40, 0.03), Color(0.92, 0.92, 0.95))
	# Coin lecture : deux poufs et un tapis rond.
	t.boule(Vector3(1.75, 0.0, 5.55), Vector3(1.05, 0.014, 0.85), Color(0.62, 0.80, 0.94), 20, 1, true)
	t.boule(Vector3(1.25, 0.20, 5.60), Vector3(0.40, 0.27, 0.38), Color(0.96, 0.52, 0.66), 12, 7)
	t.boule(Vector3(2.25, 0.19, 5.75), Vector3(0.38, 0.25, 0.36), Color(0.42, 0.66, 0.94), 12, 7)
	t.boite(Vector3(2.22, 0.45, 5.66), Vector3(0.26, 0.02, 0.20), Color(0.98, 0.80, 0.30), 0.5)
	# Affiches inventées au-dessus des rayons, et lanternes au plafond.
	var affiches := [[2.3, Color(0.98, 0.80, 0.30), Color(0.88, 0.24, 0.26), "ZAC !"], [3.9, Color(0.30, 0.52, 0.86), Color(0.98, 0.95, 0.90), "TOME 47\nenfin !"],
		[5.5, Color(0.96, 0.48, 0.62), Color(0.30, 0.24, 0.42), "BOUM"], [7.1, Color(0.26, 0.24, 0.34), Color(0.40, 0.88, 0.78), "LE ROI\nSANS WIFI"]]
	for f in affiches:
		var x: float = f[0]
		t.boite(Vector3(x, 2.72, 0.04), Vector3(1.25, 0.86, 0.03), Color(0.98, 0.97, 0.95))
		t.boite(Vector3(x, 2.72, 0.06), Vector3(1.15, 0.76, 0.02), f[1])
		for k in 5:
			# Traits de vitesse, comme dans une case de manga.
			t.boite(Vector3(x - 0.46 + 0.23 * k, 2.72 + 0.30 * (1 if k % 2 == 0 else -1), 0.072), Vector3(0.10, 0.12, 0.006), (f[1] as Color).lightened(0.45))
		ecriteau(piece, String(f[3]), Vector3(x, 2.72, 0.085), 0.0, 52 if String(f[3]).length() < 7 else 36, f[2], 8)
	for p in [Vector3(2.0, 2.85, 2.2), Vector3(5.2, 2.85, 5.0), Vector3(7.6, 2.85, 4.4)]:
		_lanterne(t, p, Color(0.97, 0.94, 0.88) if p.x > 3.0 and p.x < 6.0 else Color(0.92, 0.30, 0.28))
		t.boite(p + Vector3(0, 0.33, 0), Vector3(0.012, 0.28, 0.012), Color(0.2, 0.18, 0.22))
	t.boite(Vector3(ax, 0.42, 6.232), Vector3(0.44, 0.15, 0.02), Color(0.98, 0.96, 0.90))
	t.boite(Vector3(8.95, 2.70, 1.7), Vector3(0.06, 0.66, 2.7), Color(0.20, 0.17, 0.24))
	ecriteau(piece, "AU SABRE D'ENCRE", Vector3(8.90, 2.79, 1.7), -PI / 2.0, 66, Color(1.0, 0.62, 0.70))
	ecriteau(piece, "on lit debout, on achète assis", Vector3(8.90, 2.52, 1.7), -PI / 2.0, 32, Color(0.98, 0.95, 0.92))


static func _lanterne(t: Tas, p: Vector3, couleur: Color) -> void:
	for k in 5:
		var f := -0.16 + 0.08 * k
		t.boule(p + Vector3(0, f, 0), Vector3(0.17 * sqrt(1.0 - pow(f / 0.24, 2.0)), 0.055, 0.17 * sqrt(1.0 - pow(f / 0.24, 2.0))), couleur.lightened(0.10 * (k % 2)), 12, 4)
	for s in [-0.21, 0.18]:
		t.boule(p + Vector3(0, s, 0), Vector3(0.075, 0.035, 0.075), Color(0.18, 0.15, 0.20), 10, 1, true)


## Un képi posé ou accroché : calotte bleue, bandeau orange, visière.
static func _kepi(t: Tas, p: Vector3, drap: Color, bandeau: Color) -> void:
	t.boule(p + Vector3(0, 0.075, 0), Vector3(0.115, 0.075, 0.115), drap, 12, 1, true)
	t.boule(p + Vector3(0, 0.02, 0), Vector3(0.122, 0.03, 0.122), bandeau, 12, 1, true)
	t.boule(p + Vector3(0, 0.0, 0.10), Vector3(0.10, 0.012, 0.075), Color(0.12, 0.10, 0.16), 10, 1, true)


## Une affiche : papier, cadre de punaises et grands aplats ; les textes sont des écriteaux.
static func _affiche(t: Tas, ou: Vector3, taille: Vector2, papier: Color) -> void:
	t.boite(ou, Vector3(taille.x, taille.y, 0.012), papier)
	for cx in [-0.45, 0.45]:
		t.boule(ou + Vector3(cx * taille.x, 0.45 * taille.y, 0.012), Vector3(0.018, 0.018, 0.012), Color(0.88, 0.26, 0.24), 8, 4)


## Le poste du guet : comptoir de la Brigadière, cellule, avis de recherche, matraques en mousse.
static func guet(inter: Node3D, t: Tas, piece: Node3D) -> void:
	var nuit := Color(0.20, 0.23, 0.50)
	var orange := Color(0.93, 0.44, 0.22)
	var fer := Color(0.30, 0.32, 0.40)
	var papier := Color(0.97, 0.94, 0.84)
	# Sol en damier, et une bande bleue et orange tout autour des murs.
	for i in 9:
		for j in 7:
			if (i + j) % 2 == 0:
				t.boite(Vector3(i + 0.5, 0.004, j + 0.5), Vector3(0.98, 0.010, 0.98), Color(0.74, 0.78, 0.80))
	for z in [0.03, 6.97]:
		t.boite(Vector3(4.5, 0.98, z), Vector3(9.0, 0.16, 0.05), nuit)
		t.boite(Vector3(4.5, 1.09, z), Vector3(9.0, 0.05, 0.05), orange)
	t.boite(Vector3(8.97, 0.98, 3.5), Vector3(0.05, 0.16, 7.0), nuit)
	t.boite(Vector3(8.97, 1.09, 3.5), Vector3(0.05, 0.05, 7.0), orange)
	# Le comptoir : sonnette, registre, pile de procès-verbaux et la tasse de la Brigadière.
	inter.call("_comptoir", t, Vector3(6.5, 0, 2.5), 3.4, nuit, Color(0.66, 0.46, 0.30))
	for k in 3:
		t.boite(Vector3(6.13, 0.52, 1.35 + k * 1.15), Vector3(0.03, 0.62, 0.9), nuit.lightened(0.18))
	t.boule(Vector3(6.35, 1.07, 2.0), Vector3(0.07, 0.05, 0.07), Color(0.95, 0.78, 0.30), 12, 6)
	t.boite(Vector3(6.45, 1.085, 2.75), Vector3(0.34, 0.05, 0.46), Color(0.55, 0.16, 0.18), 0.12)
	t.boite(Vector3(6.45, 1.115, 2.75), Vector3(0.30, 0.012, 0.42), papier, 0.12)
	for k in 7:
		t.boite(Vector3(6.55, 1.075 + k * 0.022, 1.25), Vector3(0.24, 0.02, 0.33), papier.darkened(0.05 * (k % 3)), 0.1 * (k % 3) - 0.1)
	t.boule(Vector3(6.72, 1.06, 2.25), Vector3(0.045, 0.10, 0.045), orange, 10, 1, true)
	# Derrière elle : l'enseigne, des képis à leurs patères, un plan de la ville piqué d'épingles.
	t.boite(Vector3(8.95, 2.74, 2.5), Vector3(0.06, 0.60, 3.3), nuit)
	t.boite(Vector3(8.93, 2.42, 2.5), Vector3(0.06, 0.05, 3.3), orange)
	ecriteau(piece, "GUET MUNICIPAL", Vector3(8.90, 2.82, 2.5), -PI / 2.0, 72, Color(1.0, 0.93, 0.74))
	ecriteau(piece, "on veille, on siffle, on range", Vector3(8.90, 2.57, 2.5), -PI / 2.0, 32, Color(0.98, 0.80, 0.62))
	t.boite(Vector3(8.94, 2.02, 0.95), Vector3(0.05, 0.08, 1.4), Color(0.50, 0.34, 0.23))
	for k in 4:
		t.boite(Vector3(8.86, 2.02, 0.42 + 0.35 * k), Vector3(0.14, 0.03, 0.03), Color(0.85, 0.72, 0.36))
		_kepi(t, Vector3(8.80, 2.04, 0.42 + 0.35 * k), nuit if k != 2 else orange, orange if k != 2 else nuit)
	t.boite(Vector3(8.95, 1.72, 2.9), Vector3(0.03, 1.02, 1.5), Color(0.86, 0.92, 0.82))
	t.boite(Vector3(8.93, 1.70, 2.72), Vector3(0.02, 1.0, 0.13), Color(0.45, 0.70, 0.90), 0.0)
	for k in 14:
		var a := _alea(k + 500)
		t.boite(Vector3(8.93, 1.30 + 0.12 * (a % 8), 2.25 + 0.17 * (k % 8)), Vector3(0.02, 0.07 + 0.03 * (a % 2), 0.12), [Color(0.95, 0.88, 0.74), Color(0.88, 0.80, 0.70), Color(0.78, 0.84, 0.90)][a % 3])
	for k in 5:
		var a := _alea(k + 540)
		t.boule(Vector3(8.91, 1.32 + 0.11 * (a % 7), 2.3 + 0.27 * k), Vector3(0.02, 0.025, 0.025), Color(0.90, 0.22, 0.22), 8, 4)
	# La cellule, dans l'angle : barreaux, porte entrouverte, banc, seau, et les bâtons d'un ancien locataire.
	var bas := 0.08
	var haut := 2.75
	for y in [bas, haut]:
		t.boite(Vector3(7.1, y, 4.75), Vector3(3.8, 0.07, 0.07), fer)
		t.boite(Vector3(5.2, y, 4.93), Vector3(0.07, 0.07, 0.42), fer)
		t.boite(Vector3(5.2, y, 6.52), Vector3(0.07, 0.07, 0.96), fer)
	t.boite(Vector3(5.2, haut, 5.6), Vector3(0.07, 0.07, 1.0), fer)
	for k in 24:
		t.boule(Vector3(5.25 + k * 0.16, 0.05, 4.75), Vector3(0.022, haut, 0.022), fer.lightened(0.12), 6, 1, true)
	for z in [4.75, 4.93, 5.12, 6.06, 6.24, 6.42, 6.60, 6.78, 6.95]:
		t.boule(Vector3(5.2, 0.05, z), Vector3(0.022, haut, 0.022), fer.lightened(0.12), 6, 1, true)
	# La porte de la cellule, poussée vers la salle.
	for k in 6:
		t.boule(Vector3(5.2 - 0.145 * k, 0.12, 5.12 + 0.075 * k), Vector3(0.022, 2.05, 0.022), fer.lightened(0.12), 6, 1, true)
	for y in [0.16, 1.15, 2.14]:
		t.boite(Vector3(4.83, y, 5.31), Vector3(0.82, 0.06, 0.05), fer, -0.478)
	t.boite(Vector3(4.55, 1.12, 5.46), Vector3(0.10, 0.18, 0.09), Color(0.85, 0.72, 0.36), -0.478)
	t.boite(Vector3(7.3, 0.42, 6.68), Vector3(2.9, 0.07, 0.52), Color(0.52, 0.36, 0.25))
	for x in [6.1, 7.3, 8.5]:
		t.boite(Vector3(x, 0.20, 6.68), Vector3(0.09, 0.40, 0.44), Color(0.44, 0.30, 0.21))
	t.boite(Vector3(8.2, 0.52, 6.70), Vector3(0.62, 0.13, 0.40), Color(0.88, 0.86, 0.90))
	t.boule(Vector3(8.6, 0.0, 5.2), Vector3(0.15, 0.30, 0.15), Color(0.62, 0.66, 0.72), 12, 1, true)
	var craie := Color(0.42, 0.46, 0.54)
	for g in 5:
		for k in 4:
			t.boite(Vector3(5.75 + g * 0.42 + k * 0.07, 1.62 - 0.02 * (g % 2), 6.965), Vector3(0.018, 0.22, 0.012), craie)
		if g < 4:
			var gx := 5.855 + g * 0.42
			for e in 6:
				t.boite(Vector3(gx - 0.16 + 0.064 * e, 1.55 + 0.026 * e, 6.962), Vector3(0.07, 0.022, 0.012), craie)
	ecriteau(piece, "René fut ici, contre son gré", Vector3(7.95, 1.92, 6.945), PI, 26, craie)
	# Le mur des avis de recherche, au nord.
	t.boite(Vector3(4.05, 1.86, 0.045), Vector3(2.75, 1.36, 0.05), Color(0.78, 0.58, 0.38))
	for bord in [[Vector3(4.05, 2.55, 0.05), Vector3(2.85, 0.06, 0.08)], [Vector3(4.05, 1.17, 0.05), Vector3(2.85, 0.06, 0.08)], [Vector3(2.66, 1.86, 0.05), Vector3(0.06, 1.42, 0.08)], [Vector3(5.44, 1.86, 0.05), Vector3(0.06, 1.42, 0.08)]]:
		t.boite(bord[0], bord[1], Color(0.45, 0.30, 0.20))
	_affiche(t, Vector3(3.20, 1.86, 0.085), Vector2(0.86, 1.14), papier)
	_affiche(t, Vector3(4.18, 1.90, 0.085), Vector2(0.82, 1.02), Color(0.96, 0.86, 0.62))
	_affiche(t, Vector3(5.02, 2.02, 0.085), Vector2(0.62, 0.78), Color(0.86, 0.92, 0.96))
	# Le portrait-robot du roi : une couronne, deux yeux, un nez, et rien d'autre de sûr.
	var or_ := Color(0.93, 0.74, 0.28)
	t.boite(Vector3(3.20, 2.06, 0.098), Vector3(0.30, 0.09, 0.012), or_)
	for k in 5:
		t.boite(Vector3(3.08 + 0.06 * k, 2.12 + (0.02 if k % 2 == 0 else 0.0), 0.098), Vector3(0.03, 0.08, 0.012), or_)
	t.boule(Vector3(3.20, 1.89, 0.093), Vector3(0.13, 0.16, 0.012), Color(0.94, 0.80, 0.68), 16, 8)
	for s in [-1.0, 1.0]:
		t.boite(Vector3(3.20 + 0.14 * s, 1.88, 0.094), Vector3(0.05, 0.24, 0.012), Color(0.36, 0.24, 0.18))
		t.boite(Vector3(3.20 + 0.05 * s, 1.92, 0.108), Vector3(0.022, 0.022, 0.008), Color(0.12, 0.10, 0.16))
	t.boite(Vector3(3.20, 1.80, 0.108), Vector3(0.09, 0.014, 0.008), Color(0.55, 0.20, 0.20))
	ecriteau(piece, "RECHERCHÉ", Vector3(3.20, 2.31, 0.096), 0.0, 36, Color(0.62, 0.12, 0.14))
	ecriteau(piece, "« Roi », sans papiers\nBrille au soleil\nRécompense :\n1 ticket restaurant", Vector3(3.20, 1.50, 0.096), 0.0, 20)
	# Les Écorcheurs : une crête et un casque.
	for s in [-1.0, 1.0]:
		t.boule(Vector3(4.18 + 0.19 * s, 1.94, 0.093), Vector3(0.11, 0.13, 0.012), Color(0.96, 0.82, 0.70), 14, 8)
		for q in [-1.0, 1.0]:
			t.boite(Vector3(4.18 + 0.19 * s + 0.04 * q, 1.96, 0.108), Vector3(0.022, 0.022, 0.008), Color(0.12, 0.10, 0.16))
	for k in 4:
		t.boite(Vector3(3.99, 2.07 + 0.03 * k, 0.098), Vector3(0.09 - 0.018 * k, 0.03, 0.012), Color(0.92, 0.24, 0.52))
	t.boite(Vector3(4.37, 2.07, 0.098), Vector3(0.23, 0.09, 0.014), Color(0.72, 0.77, 0.86))
	ecriteau(piece, "LES ÉCORCHEURS", Vector3(4.18, 2.31, 0.096), 0.0, 27, Color(0.62, 0.12, 0.14))
	ecriteau(piece, "Armés de baguettes\nrassises. Prévenir\nle boulanger.", Vector3(4.18, 1.60, 0.096), 0.0, 20)
	ecriteau(piece, "PERDU\n\nun pigeon\ntrès bavard", Vector3(5.02, 2.04, 0.096), 0.0, 24, Color(0.18, 0.30, 0.50))
	# Le râtelier des matraques en mousse, près de la porte.
	t.boite(Vector3(1.55, 1.52, 0.05), Vector3(1.5, 0.10, 0.06), Color(0.50, 0.34, 0.23))
	t.boite(Vector3(1.55, 0.36, 0.14), Vector3(1.5, 0.08, 0.24), Color(0.50, 0.34, 0.23))
	var mousse := Modeles.maillage("frite")
	for k in 5:
		if mousse == null:
			break
		var mi := MeshInstance3D.new()
		mi.mesh = mousse
		mi.material_override = preload("res://scripts/equipement.gd").matiere()
		mi.position = Vector3(1.0 + 0.27 * k, 0.62, 0.17)
		mi.rotation.y = 0.7 * k
		piece.add_child(mi)
	ecriteau(piece, "MATÉRIEL DE COMBAT\n(100 % mousse)", Vector3(1.55, 2.05, 0.03), 0.0, 30, nuit)
	# Le coin d'attente : trois chaises, une plante, un distributeur d'eau.
	for k in 3:
		var x := 1.35 + 0.62 * k
		t.boite(Vector3(x, 0.44, 6.55), Vector3(0.48, 0.05, 0.46), orange)
		t.boite(Vector3(x, 0.74, 6.77), Vector3(0.48, 0.50, 0.05), orange)
		for c in [Vector2(-0.2, -0.18), Vector2(0.2, -0.18), Vector2(-0.2, 0.18), Vector2(0.2, 0.18)]:
			t.boite(Vector3(x + c.x, 0.21, 6.55 + c.y), Vector3(0.035, 0.42, 0.035), fer)
	t.boule(Vector3(3.62, 0.0, 6.55), Vector3(0.19, 0.34, 0.19), Color(0.70, 0.42, 0.30), 10, 1, true)
	for k in 6:
		var a := TAU * k / 6.0
		t.boule(Vector3(3.62 + cos(a) * 0.15, 0.66 + 0.10 * (k % 3), 6.55 + sin(a) * 0.15), Vector3(0.10, 0.30, 0.10), Color(0.34, 0.60, 0.34).lightened(0.10 * (k % 2)), 8, 5)
	t.boite(Vector3(4.35, 0.50, 6.70), Vector3(0.36, 1.0, 0.36), Color(0.92, 0.94, 0.96))
	t.boule(Vector3(4.35, 1.22, 6.70), Vector3(0.15, 0.22, 0.15), Color(0.55, 0.78, 0.94), 12, 1, true)
	ecriteau(piece, "PATIENCE.\nLe guet aussi attend.", Vector3(1.97, 1.62, 6.94), PI, 30, nuit)
