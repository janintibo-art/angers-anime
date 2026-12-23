extends "res://scripts/petit_jeu.gd"
## Tenir la barre de la Belle Ligérienne. La carte du capitaine, dessinée au crayon, défile ; on garde le bateau dans l'eau,
## entre les bancs de sable, pendant que l'équipage fait les vagues. La corde, elle, est toujours attachée au quai : elle se
## déroule derrière le bateau. Sans toucher : 3 ; une ou deux fois : 2 ; au-delà : 1.

## Vitesse du bateau sur la carte, vitesse de côté et nervosité de la barre (pixels, secondes).
const ALLURE := 152.0
const DE_COTE := 215.0
const NERF := 640.0
const LONGUEUR := 3950.0
## Ce que dit l'équipage et ce qu'il fait : la force de la vague, d'après la seconde.
const VAGUES := {0.4: 120.0, 15.0: 205.0}
const SECOUSSES := Vector2(3.4, 8.4)       # Jean-Loup tape sur la coque

var _carte: Carte
var _barre: Node3D
var _cadre: Vector3
var _derive := 0.0
var _vx := 0.0
var _elan := 0.0
var _repit := 0.0           # après avoir touché, on ne compte pas deux fois le même banc
var _tour := 0.0
var _coup := 0.0
var _arrive := -1.0


func batir() -> void:
	_carte = Carte.new()
	_carte.anchor_left = 0.62
	_carte.anchor_right = 0.62
	_carte.anchor_top = 0.5
	_carte.anchor_bottom = 0.5
	_carte.offset_left = -Carte.LARGE * 0.5
	_carte.offset_right = Carte.LARGE * 0.5
	_carte.offset_top = -Carte.HAUT * 0.5 - 47.0
	_carte.offset_bottom = Carte.HAUT * 0.5 - 47.0
	_carte.pivot_offset = Vector2(Carte.LARGE, Carte.HAUT) * 0.5
	_carte.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_carte)
	_carte.dessiner_la_riviere(LONGUEUR)
	if Tactile.actif():
		for sens in [-1.0, 1.0]:
			var f := Fleche.new()
			f.sens = sens
			f.jeu = self
			f.anchor_left = 0.0 if sens < 0.0 else 1.0
			f.anchor_right = f.anchor_left
			f.anchor_top = 1.0
			f.anchor_bottom = 1.0
			var m := Tactile.marges()
			f.position = Vector2(64.0 + m.x if sens < 0.0 else -64.0 - m.y, -190.0)
			add_child(f)
	_barre = logis.objet("hector", "barre")
	_cadre = Vector3(9.2, 1.55, 1.5)
	regarder(_cadre, Vector3(6.6, 1.10, 1.18), 52.0)


func commencer() -> void:
	consigne("Q et D, ou les flèches : tenir la barre", "Appuyez à gauche ou à droite pour tenir la barre")
	if soiree:
		_repliques = (soiree.texte["barre"] as Array).duplicate()
	else:
		logis.joueur.global_position = piece.global_position + Vector3(7.42, 0.02, 2.2)
		(logis.joueur.get("corps_visuel") as Node3D).rotation.y = -PI * 0.5
	logis.joueur.call("tenir", "barre")
	_carte.position.y += 760.0
	create_tween().tween_property(_carte, "position:y", _carte.position.y - 760.0, 0.55).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	Sons.jouer("papier", -4.0)


func dire(r: Dictionary) -> void:
	super(r)
	if VAGUES.has(float(r["a"])):
		_faire_une_vague(VAGUES[float(r["a"])])
	elif r["q"] == "raymonde":
		_carte.eclabousser(float(r["a"]) > 20.0)
		Sons.jouer("logis_vague", -5.0, 1.1)


func _faire_une_vague(force: float) -> void:
	var sens := 1.0 if randf() < 0.5 else -1.0
	_carte.vague(sens, force)
	Sons.jouer("logis_vague", -4.0, 0.9)
	await get_tree().create_timer(0.55).timeout
	_derive += sens * force
	_coup = maxf(_coup, 0.7)


func jouer(delta: float) -> void:
	var p := penche()
	if temps > 1.0:
		_elan = move_toward(_elan, 1.0, delta * 1.3)
	_derive *= exp(-1.7 * delta)
	_vx = move_toward(_vx, p * DE_COTE * _elan, NERF * delta)
	if _arrive < 0.0:
		_carte.avancer(ALLURE * _elan * delta, (_vx + _derive) * delta, _vx + _derive)
		_repit -= delta
		var heurt := _carte.heurt()
		if heurt != 0.0:
			_vx = -heurt * 60.0
			_derive = 0.0
			if _repit <= 0.0:
				_repit = 1.6
				_elan = 0.25
				_coup = 1.0
				_carte.noter()
				Sons.jouer("logis_choc", -3.0, randf_range(0.9, 1.1))
		if _carte.fait >= LONGUEUR:
			_arrive = 0.0
			_carte.arriver()
			Sons.jouer("tampon", -4.0)
			consigne("", "")
	else:
		_arrive += delta
		if _arrive > 2.1 and not Sons.parle() or _arrive > 5.0:
			logis.joueur.call("lacher")
			_barre.rotation.x = 0.0
			finir(3 if _carte.touches.is_empty() else (2 if _carte.touches.size() <= 2 else 1))
	# La roue, la vraie : elle tourne dans les mains du roi.
	_tour = lerpf(_tour, p * 1.5 + 0.12 * sin(temps * 3.1), 1.0 - exp(-6.0 * delta))
	_barre.rotation.x = _tour
	_tanguer(delta)


## Le bateau est attaché : c'est l'équipage qui le balance. Rien de tout cela pour qui a coupé les effets de trouble.
func _tanguer(delta: float) -> void:
	if soiree and temps > SECOUSSES.x and temps < SECOUSSES.y and fmod(temps, 0.62) < delta:
		_coup = maxf(_coup, 0.45)
		Sons.jouer("logis_choc", -14.0, randf_range(1.2, 1.5))
	_coup = maxf(_coup - delta * 1.8, 0.0)
	regarder(_cadre, Vector3(6.6, 1.10, 1.18), 52.0)
	if not Qualite.option("effets"):
		return
	var force := 1.0 if soiree else 0.45
	oeil.rotation.z += deg_to_rad(2.6) * force * sin(temps * 1.25) + 0.02 * _coup * sin(temps * 25.0)
	oeil.position.y += 0.03 * force * sin(temps * 1.7) + 0.02 * _coup * sin(temps * 21.0)
	_carte.rotation = deg_to_rad(-1.2 + 0.8 * force * sin(temps * 1.25 + 0.6)) + 0.012 * _coup * sin(temps * 27.0)


## Une grosse flèche de chaque côté de l'écran, pour les pouces.
class Fleche extends Control:
	var sens := 1.0
	var jeu: CanvasLayer
	var _appui := 0.0

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _process(delta: float) -> void:
		_appui = move_toward(_appui, 1.0 if signf(jeu.penche()) == sens else 0.0, delta * 9.0)
		queue_redraw()

	func _draw() -> void:
		var r := 56.0 + 5.0 * _appui
		draw_circle(Vector2(0, 4), r + 3.0, Color(0.1, 0.05, 0.2, 0.30), true, -1.0, true)
		draw_circle(Vector2.ZERO, r, Color(1.0, 0.97, 0.88, 0.34 + 0.45 * _appui), true, -1.0, true)
		draw_arc(Vector2.ZERO, r, 0.0, TAU, 48, Color("2b2440", 0.75), 4.0, true)
		var t := PackedVector2Array([Vector2(24, 0) * sens, Vector2(-12 * sens, -22), Vector2(-12 * sens, 22)])
		draw_colored_polygon(t, Color("2b2440", 0.85))


## La feuille qui défile. Une hauteur sur la carte, « y », est le chemin parcouru ; un côté, « x », se compte du milieu.
class Carte extends Control:
	const Encre := preload("res://scripts/apparence.gd")
	const LETTRES := preload("res://polices/main.ttf")
	const LARGE := 470.0
	const HAUT := 590.0
	const OU := 0.75               # le bateau est à cette hauteur de la feuille
	const PAS := 14.0
	const DEMI_BATEAU := 11.0
	## La Loire : de combien elle serpente, sa demi-largeur au départ et à l'arrivée, et ce que mangent les bancs de sable.
	## Mesuré avec un joueur qui met un quart de seconde à réagir : il touche une fois, en moyenne.
	const SERPENTE := 104.0
	const DEMI := Vector2(102.0, 84.0)
	const BANCS := Vector2(12.0, 24.0)
	const MINE := Color("4a4258")
	const ROUGE_VIF := Color("c8303a")
	const EAU := Color("a9d6df")
	const SABLE := Color("f0dca4")
	const HERBE := Color("cfdca6")
	## Ce que le capitaine a noté au bord de l'eau : [chemin parcouru, côté, mots].
	const NOTES := [[60.0, 1, "Départ : ici"], [300.0, -1, "La Loire,\nde mémoire"], [610.0, 1, "sable"], [835.0, -1, "encore du\nsable"], [1080.0, 1, "île (elle\nbouge)"], [1330.0, -1, "banc public\n(2 places)"],
		[1590.0, 1, "ici, un gué.\nIl est parti."], [1850.0, -1, "vaches,\nà éviter"], [2110.0, 1, "épave :\nun vélo"], [2370.0, -1, "poule d'eau,\nprioritaire"], [2640.0, 1, "Nantes,\nun jour"],
		[2900.0, -1, "trou.\nProfond ?"], [3170.0, 1, "courant\nd'air"], [3440.0, -1, "j'ai eu\nfroid, là"], [3720.0, 1, "presque !"], [4010.0, -1, "Arrivée : ici"]]
	const TOUCHES := ["talonné", "re-talonné", "encore", "toujours", "coulé", "re-coulé", "bis", "aïe"]

	var fait := 0.0
	var x := 0.0
	var touches := []              # [y, x, mot]
	var _cap := 0.0
	var _gauche: PackedFloat32Array = []
	var _droite: PackedFloat32Array = []
	var _fonds: ArrayMesh
	var _points := []              # [y, x, rayon] : le sable, au crayon
	var _touffes := []             # [y, x, sorte]
	var _sondes := []              # [y, x, « 1,4 »]
	var _corde: PackedVector2Array = []
	var _taches := []              # [y, x, rayon, couleur, graine]
	var _ondes := []               # [âge, sens, force]
	var _poules := []              # [y, x, sens]
	var _fin := 0.0
	var _choc := 0.0
	var _t := 0.0

	func _init() -> void:
		clip_contents = true
		size = Vector2(LARGE, HAUT)

	# --- La rivière ---------------------------------------------------------------------

	func dessiner_la_riviere(longueur: float) -> void:
		var h := [randf() * TAU, randf() * TAU, randf() * TAU]
		var bancs := []
		var y := 520.0
		while y < longueur - 200.0:
			bancs.append([y, 1.0 if randf() < 0.5 else -1.0, randf_range(BANCS.x, BANCS.y)])
			y += randf_range(210.0, 330.0)
		var n := int((longueur + HAUT * 1.3) / PAS) + 40
		for i in n:
			y = (i - 20) * PAS
			var large := smoothstep(120.0, 640.0, y)
			var milieu: float = SERPENTE * large * (0.62 * sin(y * 0.0041 + h[0]) + 0.38 * sin(y * 0.0097 + h[1]))
			var demi: float = lerpf(DEMI.x, DEMI.y, smoothstep(300.0, 3000.0, y)) + 7.0 * sin(y * 0.017 + h[2])
			var g := milieu - demi + randf_range(-2.5, 2.5)
			var d := milieu + demi + randf_range(-2.5, 2.5)
			for b in bancs:
				var bosse: float = b[2] * exp(-pow((y - b[0]) / 58.0, 2.0))
				if b[1] < 0.0:
					g += bosse
				else:
					d -= bosse
			_gauche.append(g)
			_droite.append(d)
		_peindre()
		for i in range(20, n - 4):
			y = (i - 20) * PAS
			for cote in [-1.0, 1.0]:
				var bord: float = _gauche[i] if cote < 0.0 else _droite[i]
				for k in 3:
					var loin := 5.0 + absf(randfn(0.0, 22.0))
					_points.append([y + randf() * PAS, bord + cote * loin, randf_range(0.9, 2.1)])
				if randf() < 0.13 and not _sous_une_note(y, cote):
					_touffes.append([y, bord + cote * randf_range(66.0, 110.0), randi() % 3])
			if i % 11 == 0:
				var m := (_gauche[i] + _droite[i]) * 0.5
				_sondes.append([y, m + randf_range(-26.0, 26.0), "%d,%d" % [randi_range(1, 3), randi_range(0, 9)]])
				_sondes.append([y + 40.0, _gauche[i] + 13.0, "0,%d" % randi_range(2, 5)])
		for p in [1480.0, 2420.0]:
			var i := int(p / PAS) + 20
			_poules.append([p, _gauche[i] + 26.0, 1.0])
		x = (_gauche[20] + _droite[20]) * 0.5

	## Pas d'arbre sur ce que le capitaine a écrit.
	func _sous_une_note(y: float, cote: float) -> bool:
		return NOTES.any(func(n: Array) -> bool: return signf(n[1]) == cote and y > n[0] - 62.0 and y < n[0] + 34.0)

	## Les grandes surfaces, une fois pour toutes : l'herbe, le sable, l'eau, et l'eau profonde.
	func _peindre() -> void:
		var points := PackedVector2Array()
		var teintes := PackedColorArray()
		var tri := PackedInt32Array()
		var bandes := [[func(_i: int) -> float: return -LARGE, func(i: int) -> float: return _gauche[i], HERBE], [func(i: int) -> float: return _droite[i], func(_i: int) -> float: return LARGE, HERBE],
			[func(i: int) -> float: return _gauche[i] - 58.0 - 12.0 * sin(i * 0.31), func(i: int) -> float: return _gauche[i] + 2.0, SABLE],
			[func(i: int) -> float: return _droite[i] - 2.0, func(i: int) -> float: return _droite[i] + 58.0 + 12.0 * sin(i * 0.27 + 1.0), SABLE],
			[func(i: int) -> float: return _gauche[i], func(i: int) -> float: return _droite[i], EAU],
			[func(i: int) -> float: return _gauche[i] + 24.0, func(i: int) -> float: return _droite[i] - 24.0, EAU.darkened(0.09)]]
		for b in bandes:
			var depart := points.size()
			for i in _gauche.size():
				var y := -(i - 20) * PAS
				points.append(Vector2((b[0] as Callable).call(i), y))
				points.append(Vector2((b[1] as Callable).call(i), y))
				teintes.append(b[2])
				teintes.append(b[2])
				if i > 0:
					var k := depart + i * 2
					tri.append_array([k - 2, k - 1, k, k - 1, k + 1, k])
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = points
		a[Mesh.ARRAY_COLOR] = teintes
		a[Mesh.ARRAY_INDEX] = tri
		_fonds = ArrayMesh.new()
		_fonds.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)

	func _bord(l: PackedFloat32Array, y: float) -> float:
		var i := clampf(y / PAS + 20.0, 0.0, l.size() - 1.001)
		return lerpf(l[int(i)], l[int(i) + 1], fmod(i, 1.0))

	# --- Le voyage ---------------------------------------------------------------------------

	func avancer(dy: float, dx: float, vitesse: float) -> void:
		fait += dy
		x += dx
		_cap = lerpf(_cap, clampf(vitesse / 300.0, -0.62, 0.62), 0.16)
		if _corde.is_empty() or _corde[-1].distance_to(Vector2(x, fait)) > 9.0:
			_corde.append(Vector2(x, fait))

	## De quel côté l'on touche : -1 à gauche, 1 à droite, 0 si tout va bien.
	func heurt() -> float:
		var g := _bord(_gauche, fait) + DEMI_BATEAU
		var d := _bord(_droite, fait) - DEMI_BATEAU
		for p in _poules:
			if absf(p[0] - fait) < 30.0 and absf(p[1] - x) < 24.0:
				p[2] = signf(p[1] - x) * 3.0 if p[1] != x else 3.0        # elle s'en va, très digne
				return signf(p[1] - x)
		if x < g:
			x = g
			return -1.0
		if x > d:
			x = d
			return 1.0
		return 0.0

	func noter() -> void:
		touches.append([fait, x, TOUCHES[mini(touches.size(), TOUCHES.size() - 1)]])
		_choc = 1.0

	func vague(sens: float, force: float) -> void:
		_ondes.append([0.0, sens, force])

	## Ce que Raymonde jette par le hublot : de l'eau, puis de la soupe.
	func eclabousser(soupe: bool) -> void:
		for k in 9:
			var col := Color("7ba653") if soupe else Color("5fb3d6")
			_taches.append([fait + randf_range(-90.0, 380.0), randf_range(-190.0, 190.0), randf_range(9.0, 24.0), Color(col, 0.55), randi() % 100])
		if soupe:
			for k in 4:
				_taches.append([fait + randf_range(-60.0, 330.0), randf_range(-170.0, 170.0), 13.0, Color("e8863a"), -1])

	func arriver() -> void:
		create_tween().tween_method(func(v: float) -> void: _fin = v, 0.0, 1.0, 0.16)

	func _process(delta: float) -> void:
		_t += delta
		_choc = maxf(_choc - delta * 1.4, 0.0)
		for o in _ondes:
			o[0] += delta
		_ondes = _ondes.filter(func(o: Array) -> bool: return o[0] < 1.5)
		for p in _poules:
			p[1] += p[2] * 26.0 * delta
			if absf(p[2]) < 2.0:
				if p[1] < _bord(_gauche, p[0]) + 20.0:
					p[2] = 1.0
				elif p[1] > _bord(_droite, p[0]) - 20.0:
					p[2] = -1.0
		queue_redraw()

	# --- Le dessin ------------------------------------------------------------------------------

	func _voit(y: float, marge := 40.0) -> bool:
		return y > fait - HAUT * (1.0 - OU) - marge and y < fait + HAUT * OU + marge

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color("f7efd8"))
		var o := Vector2(LARGE * 0.5, HAUT * OU + fait)
		draw_set_transform(o)
		draw_mesh(_fonds, null)
		var i0 := maxi(int((fait - HAUT * (1.0 - OU)) / PAS) + 18, 0)
		var i1 := mini(i0 + int(HAUT / PAS) + 6, _gauche.size())
		for t in _touffes:
			if _voit(t[0]):
				_touffe(Vector2(t[1], -t[0]), t[2])
		for p in _points:
			if _voit(p[0], 0.0):
				draw_circle(Vector2(p[1], -p[0]), p[2], Color(0.55, 0.42, 0.22, 0.62))
		for cote in 2:
			var bord := PackedVector2Array()
			var dedans := PackedVector2Array()
			for i in range(i0, i1):
				var bx: float = _droite[i] if cote else _gauche[i]
				bord.append(Vector2(bx, -(i - 20) * PAS))
				dedans.append(Vector2(bx + (-12.0 if cote else 12.0), -(i - 20) * PAS))
			draw_polyline(bord, Color(MINE, 0.85), 3.2, true)
			draw_polyline(dedans, Color(MINE, 0.22), 1.6, true)
		for s in _sondes:
			if _voit(s[0]):
				draw_string(LETTRES, Vector2(s[1] - 10.0, -s[0]), s[2], HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color("33608a", 0.55))
		for n in NOTES:
			if _voit(n[0], 90.0):
				var bord: float = _bord(_droite, n[0]) + 16.0 if n[1] > 0 else _bord(_gauche, n[0]) - 146.0
				bord = clampf(bord, -LARGE * 0.5 + 10.0, LARGE * 0.5 - 138.0)
				draw_multiline_string(LETTRES, Vector2(bord, -float(n[0])), n[2], HORIZONTAL_ALIGNMENT_LEFT if n[1] > 0 else HORIZONTAL_ALIGNMENT_RIGHT, 130, 19, 3, MINE)
		if _voit(455.0, 80.0):
			_rose(Vector2(158, -455))
		for t in _taches:
			if _voit(t[0]):
				_tache(t)
		_nathalie()
		for m in touches:
			if _voit(m[0]):
				var q := Vector2(m[1], -m[0])
				draw_line(q + Vector2(-9, -9), q + Vector2(9, 9), ROUGE_VIF, 4.0, true)
				draw_line(q + Vector2(9, -9), q + Vector2(-9, 9), ROUGE_VIF, 4.0, true)
				draw_string(LETTRES, q + Vector2(14 if m[1] < 60.0 else -96, 6), m[2], HORIZONTAL_ALIGNMENT_LEFT, -1, 21, ROUGE_VIF)
		for p in _poules:
			if _voit(p[0]):
				_poule(Vector2(p[1], -p[0]), signf(p[2]))
		draw_set_transform(Vector2.ZERO)
		for w in _ondes:
			_onde(w)
		_bateau(Vector2(LARGE * 0.5 + x, HAUT * OU))
		_plis()
		if _fin > 0.0:
			draw_set_transform(Vector2(LARGE * 0.5, 190), -0.16, Vector2.ONE * lerpf(2.2, 1.0, _fin))
			var col := Color(ROUGE_VIF, 0.88 * _fin)
			draw_rect(Rect2(-160, -44, 320, 80), col, false, 6.0)
			draw_string(Encre.TITRE, Vector2(-160, 16), "ARRIVÉ, SUR PLACE", HORIZONTAL_ALIGNMENT_CENTER, 320, 34, col)
			draw_set_transform(Vector2.ZERO)

	func _touffe(p: Vector2, sorte: int) -> void:
		if sorte == 0:                 # un arbre vu de très loin, par quelqu'un de pressé
			draw_circle(p, 13.0, Color("9dbd74"), true, -1.0, true)
			draw_arc(p, 13.0, 0.4, TAU, 18, Color(MINE, 0.7), 2.0, true)
			draw_arc(p + Vector2(2, 2), 6.0, 0.0, 2.6, 8, Color(MINE, 0.45), 1.6, true)
		else:
			for k in 3:
				draw_line(p + Vector2(k * 5 - 5, 0), p + Vector2(k * 7 - 7, -9 - 3 * (k % 2)), Color(MINE, 0.55), 1.8, true)

	func _rose(p: Vector2) -> void:
		draw_arc(p, 34.0, 0.0, TAU, 36, Color(MINE, 0.7), 2.0, true)
		for k in 4:
			var a := TAU * k / 4.0 - PI * 0.5 + 0.12
			var v := Vector2.from_angle(a)
			var w := v.orthogonal() * 7.0
			draw_colored_polygon(PackedVector2Array([p + v * (46.0 if k == 0 else 38.0), p + w, p - v * 4.0]), ROUGE_VIF if k == 0 else MINE)
			draw_polyline(PackedVector2Array([p + v * (46.0 if k == 0 else 38.0), p - w, p - v * 4.0]), MINE, 1.8, true)
		draw_string(LETTRES, p + Vector2(-22, -56), "Nord (?)", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, MINE)

	func _tache(t: Array) -> void:
		var p := Vector2(t[1], -t[0])
		if t[4] < 0:                   # une rondelle de carotte
			draw_circle(p, t[2], t[3], true, -1.0, true)
			draw_arc(p, t[2], 0.0, TAU, 20, Color("9c4f1c"), 2.4, true)
			draw_arc(p, t[2] * 0.45, 0.0, TAU, 12, Color("ffc07a"), 2.0, true)
			return
		draw_circle(p, t[2], t[3], true, -1.0, true)
		for k in 5:
			var v := Vector2.from_angle(t[4] + k * 1.9)
			draw_circle(p + v * t[2] * (1.25 + 0.3 * sin(t[4] + k)), t[2] * (0.16 + 0.05 * (k % 3)), t[3], true, -1.0, true)

	## La corde qui retient le bateau au quai, et que personne n'a détachée.
	func _nathalie() -> void:
		var l := PackedVector2Array()
		for p in _corde:
			if _voit(p.y, 60.0) and p.y < fait - 20.0:
				l.append(Vector2(p.x, -p.y) + Vector2(3.0 * sin(p.y * 0.05), 0))
		if l.size() < 2:
			return
		l.append(Vector2(x - 24.0 * sin(_cap), -fait + 24.0))
		draw_polyline(l, Color("5b4326"), 7.0, true)
		draw_polyline(l, Color("dcb878"), 4.0, true)

	func _poule(p: Vector2, sens: float) -> void:
		p.y += sin(_t * 5.0 + p.x * 0.1) * 1.5
		draw_colored_polygon(PackedVector2Array([p + Vector2(-13 * sens, -7), p + Vector2(8 * sens, -3), p + Vector2(12 * sens, 4), p + Vector2(4 * sens, 9), p + Vector2(-8 * sens, 8)]), Color("3a3550"))
		draw_circle(p + Vector2(11 * sens, -7), 6.0, Color("3a3550"), true, -1.0, true)
		draw_colored_polygon(PackedVector2Array([p + Vector2(15 * sens, -10), p + Vector2(23 * sens, -6), p + Vector2(15 * sens, -4)]), Color("e0432f"))
		draw_circle(p + Vector2(12 * sens, -8), 1.6, Color.WHITE)

	func _onde(w: Array) -> void:
		var bas: float = w[0] / 0.75
		var ici := lerpf(-90.0, LARGE + 90.0, bas) if w[1] > 0.0 else lerpf(LARGE + 90.0, -90.0, bas)
		for k in 3:
			var l := PackedVector2Array()
			for j in 15:
				var h := j / 14.0
				l.append(Vector2(ici - w[1] * (k * 26.0 + 46.0 * pow(h * 2.0 - 1.0, 2.0)), lerpf(HAUT * 0.18, HAUT * 0.98, h)))
			draw_polyline(l, Color(0.20, 0.45, 0.72, 0.72 - 0.2 * k), 5.0 - k, true)

	func _bateau(p: Vector2) -> void:
		draw_set_transform(p + Vector2(5, 7), _cap)
		var coque := PackedVector2Array([Vector2(0, -30), Vector2(8, -18), Vector2(11, -3), Vector2(10, 18), Vector2(6, 26), Vector2(-6, 26), Vector2(-10, 18), Vector2(-11, -3), Vector2(-8, -18)])
		draw_colored_polygon(coque, Color(0.1, 0.1, 0.3, 0.25))
		draw_set_transform(p + Vector2(randf_range(-3, 3), 0) * _choc, _cap + 0.05 * sin(_t * 2.2))
		for k in 2:                    # l'eau qu'il écarte
			var s := 1.0 if k else -1.0
			draw_polyline(PackedVector2Array([Vector2(3 * s, -34), Vector2(15 * s, -18), Vector2(19 * s, 2)]), Color(1, 1, 1, 0.75), 3.0, true)
		draw_colored_polygon(coque, Color("99602f"))
		var pont := PackedVector2Array()
		for q in coque:
			pont.append(q * Vector2(0.66, 0.78))
		draw_colored_polygon(pont, Color("d7a765"))
		draw_rect(Rect2(-6, 0, 12, 15), Color("c8463a"))
		draw_rect(Rect2(-6, 0, 12, 15), Encre.ENCRE, false, 2.0)
		coque.append(coque[0])
		draw_polyline(coque, Encre.ENCRE, 3.2, true)
		draw_set_transform(Vector2.ZERO)

	## Une feuille pliée en quatre depuis trente ans.
	func _plis() -> void:
		for y in [HAUT * 0.33, HAUT * 0.66]:
			draw_line(Vector2(0, y), Vector2(LARGE, y), Color(0.3, 0.2, 0.1, 0.10), 3.0)
			draw_line(Vector2(0, y + 2.5), Vector2(LARGE, y + 2.5), Color(1, 1, 1, 0.22), 2.0)
		draw_rect(Rect2(Vector2.ZERO, size), Color("7b5a34"), false, 10.0)
		draw_rect(Rect2(Vector2(5, 5), size - Vector2(10, 10)), Encre.ENCRE, false, 2.5)
