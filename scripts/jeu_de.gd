extends "res://scripts/petit_jeu.gd"
## Le dé de Dédé : un vingt faces qui roule sur sa piste, et qui décide de tout. Vingt vaut 3, dix ou plus vaut 2, moins
## vaut 1, et un vaut 0. Le dé bleu, celui que Dédé prête aux gens qui gardent ses secrets, ne descend jamais sous seize.

const LETTRES := ["Un", "Deux", "Trois", "Quatre", "Cinq", "Six", "Sept", "Huit", "Neuf", "Dix", "Onze", "Douze", "Treize", "Quatorze", "Quinze", "Seize", "Dix-sept", "Dix-huit", "Dix-neuf", "Vingt"]
const COTE := 560.0

var _piste: Piste
var _lance := false


func batir() -> void:
	_piste = Piste.new()
	_piste.bleu = soiree != null and soiree.marques.has("bleu")
	_piste.anchor_left = 0.70
	_piste.anchor_right = 0.70
	_piste.anchor_top = 0.46
	_piste.anchor_bottom = 0.46
	_piste.offset_left = -COTE * 0.5
	_piste.offset_right = COTE * 0.5
	_piste.offset_top = -COTE * 0.5
	_piste.offset_bottom = COTE * 0.5
	_piste.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_piste.pivot_offset = Vector2.ONE * COTE * 0.5
	add_child(_piste)
	regarder(Vector3(3.35, 1.72, 5.78), Vector3(4.25, 1.02, 3.92), 46.0)


func commencer() -> void:
	_piste.invite = "Touchez pour lancer" if Tactile.actif() else Casque.dire("E : lancer")
	_piste.scale = Vector2.ONE * 0.6
	_piste.modulate.a = 0.0
	var tw := create_tween().set_parallel().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(_piste, "scale", Vector2.ONE, 0.35)
	tw.tween_property(_piste, "modulate:a", 1.0, 0.2)


func appuye() -> void:
	if _lance or temps < 0.35:
		return
	_lance = true
	_piste.invite = ""
	var n := randi_range(16, 20) if _piste.bleu else randi_range(1, 20)
	Sons.jouer("de", -2.0, randf_range(0.94, 1.06))
	await _piste.lancer(n)
	_reagir(n)
	await get_tree().create_timer(1.9).timeout
	finir(3 if n == 20 else (2 if n >= 10 else (1 if n > 1 else 0)))


func _reagir(n: int) -> void:
	_piste.annoncer(LETTRES[n - 1] + (" !" if n == 20 else ("…" if n == 1 else "")))
	Sons.jouer("jingle_bon" if n >= 10 else "jingle_faux", -6.0)
	if soiree:
		for c in soiree.convives.values():
			Perso.emotion(c.modele, "joie" if n >= 10 else ("peur" if n == 1 else "surprise"), 2.5)
		if n == 20:
			soiree._applaudir()


## La piste de feutre, vue du dessus, et le dé qui roule dedans.
class Piste extends Control:
	const Encre := preload("res://scripts/apparence.gd")
	const RAYON := 104.0
	const DUREE := 2.1
	const LUMIERE := Vector3(-0.42, -0.62, 0.66)
	var bleu := false
	var invite := ""
	var _sommets: PackedVector3Array = []
	var _faces := []              # [a, b, c, le nombre]
	var _pose := Basis()          # comment le dé est tourné
	var _ou := Vector2.ZERO
	var _haut := 0.0              # il rebondit
	var _route := []              # [d'où, vers où, comment il est tourné au départ, la distance déjà faite]
	var _longueur := 0.0
	var _t := 0.0
	var _mot := ""
	var _taille := 0.0
	var _etoiles := 0.0

	func _init() -> void:
		var o := (1.0 + sqrt(5.0)) * 0.5
		for s in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			_sommets.append(Vector3(0, s.x, s.y * o).normalized())
			_sommets.append(Vector3(s.x, s.y * o, 0).normalized())
			_sommets.append(Vector3(s.y * o, 0, s.x).normalized())
		var libres := range(1, 11)
		libres.shuffle()
		for a in 12:
			for b in range(a + 1, 12):
				for c in range(b + 1, 12):
					if _voisins(a, b) and _voisins(b, c) and _voisins(a, c):
						var f := [a, b, c, 0]
						if (_sommets[b] - _sommets[a]).cross(_sommets[c] - _sommets[a]).dot(_sommets[a]) < 0.0:
							f = [a, c, b, 0]
						_faces.append(f)
		# Deux faces opposées font toujours vingt et un, comme sur tous les dés honnêtes.
		for f in _faces:
			if f[3] == 0:
				f[3] = libres.pop_back()
				if randf() < 0.5:
					f[3] = 21 - f[3]
				for g in _faces:
					if _milieu(g).dot(_milieu(f)) < -0.5:
						g[3] = 21 - f[3]
		_pose = Basis(Vector3(0.3, 1, 0.2).normalized(), 0.7)

	func _voisins(a: int, b: int) -> bool:
		return _sommets[a].distance_to(_sommets[b]) < 1.2

	func _milieu(f: Array) -> Vector3:
		return (_sommets[f[0]] + _sommets[f[1]] + _sommets[f[2]]) / 3.0

	## La base d'une face : à droite de ses chiffres, vers leur haut, et vers nous.
	func _base(f: Array) -> Basis:
		var n := _milieu(f).normalized()
		var haut := (_sommets[f[0]] - _milieu(f)).normalized()
		return Basis(haut.cross(n), haut, n)

	func _process(delta: float) -> void:
		if _route.is_empty() and _mot == "":      # dans la main du roi, il attend, et il s'impatiente
			_t += delta
			_ou = size * 0.5 + Vector2(0, sin(_t * 2.6) * 7.0)
			_haut = 0.55
			_pose = Basis(Vector3(0.25, 1.0, 0.15).normalized(), delta * 0.9) * _pose
			queue_redraw()
		elif _etoiles > 0.0:
			_etoiles = maxf(_etoiles - delta * 0.6, 0.0)
			queue_redraw()

	## Il roule sans glisser, touche deux bords, et s'arrête sur ce nombre. On le calcule à rebours, depuis la fin.
	func lancer(n: int) -> void:
		var c := size * 0.5
		var points := [_ou, c + Vector2(158, randf_range(-90, -20)), c + Vector2(randf_range(-130, -60), -150), c + Vector2(randf_range(-24, 24), randf_range(6, 40))]
		var fin := Basis()
		for f in _faces:
			if f[3] == n:
				var b := _base(f)
				# Les chiffres à l'endroit : leur haut vers le haut de l'écran, à peu de chose près.
				var droit := Basis(Vector3(1, 0, 0), Vector3(0, -1, 0), Vector3(0, 0, 1))
				fin = Basis(Vector3(0, 0, 1), randf_range(-0.3, 0.3)) * droit * Basis(-b.x, b.y, b.z).inverse()
		_route = []
		_longueur = 0.0
		var pose := fin
		for k in range(points.size() - 2, -1, -1):
			var d: Vector2 = points[k + 1] - points[k]
			pose = Basis(_axe(d), -d.length() / RAYON) * pose
			_route.push_front([points[k], points[k + 1], pose, 0.0])
		for r in _route:
			r[3] = _longueur
			_longueur += (r[0] as Vector2).distance_to(r[1])
		var tw := create_tween()
		tw.tween_method(_rouler, 0.0, 1.0, DUREE)
		await tw.finished
		_pose = fin
		_haut = 0.0
		queue_redraw()

	static func _axe(d: Vector2) -> Vector3:
		return Vector3(0, 0, 1).cross(Vector3(d.x, d.y, 0)).normalized()

	func _rouler(t: float) -> void:
		var fait := (1.0 - pow(1.0 - t, 2.4)) * _longueur
		var r: Array = _route[0]
		for q in _route:
			if fait >= float(q[3]):
				r = q
		var d: Vector2 = r[1] - r[0]
		var x := minf(fait - float(r[3]), d.length())
		_ou = (r[0] as Vector2) + d.normalized() * x
		_pose = Basis(_axe(d), x / RAYON) * (r[2] as Basis)
		_haut = 0.55 * pow(1.0 - t, 1.6) * absf(cos(t * 13.0))
		queue_redraw()

	func annoncer(mot: String) -> void:
		_mot = mot
		if mot.ends_with("!"):
			_etoiles = 1.0
		create_tween().tween_method(func(v: float) -> void: _taille = v; queue_redraw(), 0.0, 1.0, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

	func _octogone(r: float) -> PackedVector2Array:
		var l := PackedVector2Array()
		for k in 8:
			l.append(size * 0.5 + Vector2.from_angle(TAU * (k + 0.5) / 8.0) * r)
		return l

	func _tour(l: PackedVector2Array, col: Color, epais: float) -> void:
		var f := l.duplicate()
		f.append(l[0])
		draw_polyline(f, col, epais, true)

	func _draw() -> void:
		var c := size * 0.5
		draw_set_transform(Vector2(8, 14))
		draw_colored_polygon(_octogone(284.0), Color(0.06, 0.03, 0.14, 0.45))
		draw_set_transform(Vector2.ZERO)
		draw_colored_polygon(_octogone(282.0), Color("6d4428"))
		draw_colored_polygon(_octogone(262.0), Color("8f5c36"))
		_tour(_octogone(282.0), Encre.ENCRE, 5.0)
		_tour(_octogone(262.0), Encre.OR, 3.0)
		for k in 8:
			var a := TAU * (k + 0.5) / 8.0
			draw_line(c + Vector2.from_angle(a) * 246.0, c + Vector2.from_angle(a) * 281.0, Color(Encre.ENCRE, 0.55), 3.0, true)
		draw_colored_polygon(_octogone(246.0), Color("7a2b3a"))
		var feutre := _octogone(246.0)
		draw_colored_polygon(PackedVector2Array([feutre[3], feutre[4], feutre[5], feutre[6], c + Vector2(40, -60), c + Vector2(-60, 30)]), Color(0, 0, 0, 0.16))
		_tour(_octogone(246.0), Encre.ENCRE, 4.0)
		var bord := _octogone(212.0)
		for k in 8:                  # la couture
			for j in 9:
				draw_line(bord[k].lerp(bord[(k + 1) % 8], (j + 0.2) / 9.0), bord[k].lerp(bord[(k + 1) % 8], (j + 0.75) / 9.0), Color(Encre.OR, 0.6), 2.5, true)
		if _etoiles > 0.0:
			_semer_des_etoiles(c)
		_dessiner_le_de()
		if invite != "":
			draw_string(Encre.TITRE, c + Vector2(-240, 196), invite, HORIZONTAL_ALIGNMENT_CENTER, 480, 30, Color(Encre.CREME, 0.75 + 0.25 * sin(_t * 4.0)))
		if _mot != "":
			_ecrire_le_mot(c)

	func _dessiner_le_de() -> void:
		var r := RAYON * (1.0 + 0.20 * _haut)
		var ombre := PackedVector2Array()
		for k in 24:
			ombre.append(_ou + Vector2(16, 20) * (1.0 + 2.6 * _haut) + Vector2.from_angle(TAU * k / 24.0) * r * 0.96)
		draw_colored_polygon(ombre, Color(0.10, 0.02, 0.10, 0.42 - 0.2 * _haut))
		var o := _ou - Vector2(0, 26.0 * _haut)
		var teintes := [Color("173a86"), Color("2c62c8"), Color("7fb0f4")] if bleu else [Color("14533f"), Color("2b8a66"), Color("6fcf9f")]
		var p := PackedVector2Array()
		for s in _sommets:
			var v := _pose * s
			p.append(o + Vector2(v.x, v.y) * r)
		var police := Encre.TITRE
		for f in _faces:
			var b := _pose * _base(f)
			if b.z.z < 0.03:
				continue
			var clarte: float = b.z.dot(LUMIERE)
			var col: Color = teintes[2] if clarte > 0.80 else (teintes[1] if clarte > 0.34 else teintes[0])
			var tri := PackedVector2Array([p[f[0]], p[f[1]], p[f[2]]])
			draw_colored_polygon(tri, col)
			if clarte > 0.80:      # un éclat le long d'une arête
				var m := (tri[0] + tri[1] + tri[2]) / 3.0
				draw_line(tri[0].lerp(m, 0.22), tri[1].lerp(m, 0.22), Color(1, 1, 1, 0.55), 4.0, true)
		for f in _faces:
			var b := _pose * _base(f)
			if b.z.z < 0.03:
				continue
			for k in 3:
				draw_line(p[f[k]], p[f[(k + 1) % 3]], Color(Encre.ENCRE, 0.92), 3.4, true)
		for f in _faces:
			var b := _pose * _base(f)
			if b.z.z < 0.22:
				continue
			var m := _pose * _milieu(f)
			var mot := str(f[3])
			var t := 46.0 if b.z.z > 0.97 else 40.0
			var l := police.get_string_size(mot, HORIZONTAL_ALIGNMENT_LEFT, -1, int(t)).x
			draw_set_transform_matrix(Transform2D(-Vector2(b.x.x, b.x.y), -Vector2(b.y.x, b.y.y), o + Vector2(m.x, m.y) * r))
			draw_string_outline(police, Vector2(-l * 0.5, t * 0.32), mot, HORIZONTAL_ALIGNMENT_LEFT, -1, int(t), 7, Color(Encre.ENCRE, 0.85))
			draw_string(police, Vector2(-l * 0.5, t * 0.32), mot, HORIZONTAL_ALIGNMENT_LEFT, -1, int(t), Encre.CREME)
			if f[3] in [6, 9]:
				draw_line(Vector2(-l * 0.42, t * 0.46), Vector2(l * 0.42, t * 0.46), Encre.CREME, 3.0)
			draw_set_transform_matrix(Transform2D())

	func _semer_des_etoiles(c: Vector2) -> void:
		for k in 14:
			var a := TAU * (k + 0.35 * sin(k * 5.1)) / 14.0
			var p := c + Vector2.from_angle(a) * lerpf(150.0 + 95.0 * absf(sin(k * 2.3)), 70.0, _etoiles * _etoiles)
			var r := (9.0 + 8.0 * absf(cos(k * 3.7))) * minf(_etoiles * 2.5, 1.0)
			var l := PackedVector2Array()
			for j in 8:
				l.append(p + Vector2.from_angle(PI * j / 4.0 + _etoiles * 2.0) * (r if j % 2 == 0 else r * 0.36))
			draw_colored_polygon(l, Encre.OR_CLAIR)

	func _ecrire_le_mot(c: Vector2) -> void:
		draw_set_transform(c + Vector2(0, 190), -0.04, Vector2.ONE * _taille)
		var police := Encre.TITRE
		draw_string_outline(police, Vector2(-240, 18), _mot, HORIZONTAL_ALIGNMENT_CENTER, 480, 64, 14, Color(Encre.ENCRE, 0.95))
		draw_string(police, Vector2(-240, 18), _mot, HORIZONTAL_ALIGNMENT_CENTER, 480, 64, Encre.OR_CLAIR)
		draw_set_transform(Vector2.ZERO)
