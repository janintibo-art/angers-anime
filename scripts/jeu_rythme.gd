extends "res://scripts/petit_jeu.gd"
## « La Valse du palier », pour tuba et triangle. Marcelle fait « pom », le roi fait « ding » : une petite lumière glisse
## sur la portée, et l'on appuie quand elle arrive au triangle. Barnabé saute toujours la troisième note ; c'est là que le
## triangle tombe le plus souvent. La musique et la partition viennent de outils/sons/sons_des_amis.py.

const PARTITION := "res://donnees/valse.json"
## À combien de secondes près c'est en mesure, et à combien près c'est parfait.
const LARGE := 0.17
const PILE := 0.075
const TENUE := 2.0                 # après la dernière mesure, la dernière note reste en l'air
const COUP := 0.54                 # le geste du roi

var _portee: Portee
var _musique: AudioStreamPlayer
var _t := -99.0                    # le temps de la valse, en secondes
var _fin := 0.0
var _attend_la_voix := true
var _fausses := 0
var _geste := 0.0
var _triangle: Node3D
var _main_du_roi: BoneAttachment3D
var _baguette: BoneAttachment3D
var _range := false
var _barnabe: Node3D               # quand on rejoue sans soirée : lui, avec Marcelle dans les bras
var _balances: Array[Node3D] = []


func batir() -> void:
	var p: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PARTITION))
	_portee = Portee.new()
	_portee.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_portee.offset_top = -258.0
	_portee.offset_bottom = -46.0
	_portee.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_portee)
	_portee.lire(p)
	_fin = float(p["mesures"]) * 3.0 * float(p["temps"]) + TENUE
	_musique = AudioStreamPlayer.new()
	_musique.bus = "Musique"
	_musique.volume_db = 0.0
	_musique.stream = load("res://sons/valse_du_palier.ogg")
	add_child(_musique)
	Sons.se_taire_en_musique(true)
	_installer()
	regarder(Vector3(4.75, 2.02, 5.05), Vector3(4.80, 1.16, 2.0), 46.0)       # par-dessus le pupitre du milieu


## Marcelle quitte son fauteuil, et le triangle quitte son clou.
func _installer() -> void:
	logis.objet("barnabe", "marcelle").visible = false
	if soiree:
		soiree.changer_de_modele("barnabe", "gens_barnabe")
		for c in soiree.convives.values():
			_balances.append(c.modele.get_parent())
	else:
		var hote: Node3D = logis.histoire.pnj.get("logis_barnabe_hote")
		if hote:
			hote.visible = false
		var p: Array = piece.get_meta("fiche")["postes"]["barnabe"]
		_barnabe = Node3D.new()
		piece.add_child(_barnabe)
		var m := Perso.creer("gens_barnabe")
		_barnabe.add_child(m)
		logis.poser(m, p)
		_balances.append(_barnabe)
		logis.placer_le_roi(piece.get_meta("fiche"), "", "barnabe")
	_triangle = logis.objet("barnabe", "triangle")
	var sk: Array = (logis.joueur.get("corps_visuel") as Node3D).find_children("*", "Skeleton3D", true, false)
	if not sk.is_empty():
		_main_du_roi = BoneAttachment3D.new()
		_main_du_roi.bone_name = "mixamorig_LeftHand"
		sk[0].add_child(_main_du_roi)
		_baguette = BoneAttachment3D.new()
		_baguette.bone_name = "mixamorig_RightHand"
		sk[0].add_child(_baguette)
		var tige := MeshInstance3D.new()
		var fer := CylinderMesh.new()
		fer.top_radius = 0.0045
		fer.bottom_radius = 0.0045
		fer.height = 0.24
		fer.radial_segments = 6
		var acier := StandardMaterial3D.new()
		acier.albedo_color = Color("dfe6f0")
		fer.material = acier
		tige.mesh = fer
		tige.layers = 2
		tige.position = Vector3(0.0, 0.11, 0.03)
		tige.rotation = Vector3(0.0, 0.0, PI / 2.0)
		_baguette.add_child(tige)
	logis.joueur.call("tenir", "triangle")


func commencer() -> void:
	_mots.offset_top = -314.0
	_mots.offset_bottom = -264.0
	consigne("E ou Espace : ding, quand la lumière arrive au triangle", "Touchez l'écran quand la lumière arrive au triangle")
	if soiree:
		dire(soiree.texte["rythme"][0])


func appuye() -> void:
	if _t < -0.4:
		return
	var d := _portee.toucher(_t, LARGE)
	_geste = COUP
	logis.joueur.call("geste", "ding", COUP)
	if d.is_empty():
		_fausses += 1
		Sons.jouer("ding", -13.0, 0.84)
	else:
		Sons.jouer("ding", -1.0, pow(2.0, float(d["ton"]) / 12.0))


func jouer(delta: float) -> void:
	if _attend_la_voix:                # « Un, deux, trois ! », et l'on part juste après
		if temps > 0.35:
			_attend_la_voix = false
			_t = -maxf(Sons.reste_a_dire(), 1.6) - 0.12
	elif _t < 0.0:
		_t += delta
		if _t >= 0.0:
			_musique.play()
	else:
		_t += delta
		if _musique.playing and DisplayServer.get_name() != "headless":
			# L'oreille d'abord : la partition suit la musique, pas les images.
			var entendu := _musique.get_playback_position() + AudioServer.get_time_since_last_mix() - AudioServer.get_output_latency()
			_t = entendu if absf(entendu - _t) > 0.2 else lerpf(_t, entendu, 0.12)
	_portee.temps = _t
	_portee.laisser_passer(_t, LARGE)
	_geste -= delta
	if _geste <= 0.0 and _geste + delta > 0.0:
		logis.joueur.call("tenir", "triangle")
	if _main_du_roi:
		_triangle.global_position = _main_du_roi.global_position + Vector3(0, -0.06, 0)
	var pas := _t / float(_portee.battement)
	for i in _balances.size():
		if is_instance_valid(_balances[i]):
			_balances[i].rotation.z = 0.035 * sin(pas * PI / 3.0 + i * 0.7) * clampf(_t, 0.0, 1.0)
	if _t > _fin:
		_ranger()
		finir(_note())


func _note() -> int:
	var part := (_portee.reussis - 0.5 * _fausses) / _portee.lumieres.size()
	return 3 if part > 0.85 else (2 if part > 0.55 else 1)


## On a coupé court (une autre partie, l'écran-titre) : la musique de fond revient quand même, et le roi pose sa baguette.
func _exit_tree() -> void:
	if not _range:
		Sons.se_taire_en_musique(false)
		if is_instance_valid(logis) and is_instance_valid(logis.joueur):
			logis.joueur.call("lacher")
		for o in [_main_du_roi, _baguette]:
			if is_instance_valid(o):
				o.queue_free()


func _ranger() -> void:
	_range = true
	Sons.se_taire_en_musique(false)
	logis.joueur.call("lacher")
	for b in _balances:
		if is_instance_valid(b):
			b.rotation.z = 0.0
	var ou: Array = piece.get_meta("fiche")["triangle"]
	_triangle.position = Vector3(ou[0], ou[1], ou[2])
	logis.objet("barnabe", "marcelle").visible = true
	if _main_du_roi:
		_main_du_roi.queue_free()
		_baguette.queue_free()
	if soiree:
		soiree.changer_de_modele("barnabe", "gens_barnabe_libre")
	else:
		_barnabe.queue_free()
		var hote: Node3D = logis.histoire.pnj.get("logis_barnabe_hote")
		if hote:
			hote.visible = true


## Une bande de papier à musique, qui défile. Les notes du tuba sont à l'encre ; les coups de triangle sont des lumières.
class Portee extends Control:
	const Encre := preload("res://scripts/apparence.gd")
	const LETTRES := preload("res://polices/main.ttf")
	const VITESSE := 250.0            # pixels par seconde
	const HAUT := 58.0                # la première ligne
	const ECART := 23.0
	const PAPIER := Color("f7efd8")
	const BRUN := Color("5b4a3a")
	var temps := -99.0
	var battement := 0.42
	var lumieres := []                # { a : seconde, ton, etat : 0 en route, 1 touchée, 2 manquée, quand, pile }
	var reussis := 0
	var _notes := []                  # [seconde, durée, hauteur]
	var _mesures := 0
	var _frisson := 0.0
	var _t := 0.0

	func lire(p: Dictionary) -> void:
		battement = float(p["temps"])
		_mesures = int(p["mesures"])
		for n in p["chant"]:
			_notes.append([float(n[0]) * battement, float(n[1]) * battement, float(n[2])])
		for d in p["dings"]:
			lumieres.append({"a": float(d[0]) * battement, "ton": float(d[1]), "etat": 0, "quand": 0.0, "pile": false})

	## La lumière la plus proche du triangle, si elle est assez près ; rien sinon.
	func toucher(t: float, marge: float) -> Dictionary:
		_frisson = 1.0
		var mieux := {}
		for l in lumieres:
			if l["etat"] == 0 and absf(l["a"] - t) <= marge and (mieux.is_empty() or absf(l["a"] - t) < absf(mieux["a"] - t)):
				mieux = l
		if not mieux.is_empty():
			mieux["etat"] = 1
			mieux["quand"] = _t
			mieux["pile"] = absf(mieux["a"] - t) <= PILE
			reussis += 1
		return mieux

	func laisser_passer(t: float, marge: float) -> void:
		for l in lumieres:
			if l["etat"] == 0 and l["a"] < t - marge:
				l["etat"] = 2
				l["quand"] = _t

	func _process(delta: float) -> void:
		_t += delta
		_frisson = maxf(_frisson - delta * 2.2, 0.0)
		queue_redraw()

	func _but() -> float:
		return size.x * 0.20

	func _x(a: float) -> float:
		return _but() + (a - temps) * VITESSE

	## Une ligne de la portée n'est jamais droite, surtout quand on vient de taper dessus.
	func _ligne(k: float, x: float) -> float:
		return HAUT + k * ECART + 3.0 * sin(x * 0.006 + _t * 1.1) + 9.0 * _frisson * sin(x * 0.05 - _t * 26.0) * exp(-absf(x - _but()) / 170.0)

	## La hauteur d'une note : le do du milieu sur la troisième ligne, une ligne pour deux notes.
	func _y(ton: float, x: float) -> float:
		return _ligne(2.4 - (ton - 1.0) * 0.21, x)

	func _draw() -> void:
		var l := size.x
		var fond := PackedVector2Array()
		for x in range(0, int(l) + 40, 40):
			fond.append(Vector2(x, 14.0 + 3.0 * sin(x * 0.021)))
		for x in range(int(l) + 20, -40, -40):
			fond.append(Vector2(maxf(x, 0.0), size.y - 12.0 + 3.0 * sin(x * 0.017 + 1.0)))
		draw_set_transform(Vector2(0, 8))
		draw_colored_polygon(fond, Color(0.08, 0.04, 0.16, 0.45))
		draw_set_transform(Vector2.ZERO)
		draw_colored_polygon(fond, PAPIER)
		fond.append(fond[0])
		draw_polyline(fond, Encre.ENCRE, 3.5, true)
		for k in 5:
			var pts := PackedVector2Array()
			for x in range(0, int(l) + 24, 24):
				pts.append(Vector2(x, _ligne(k, x)))
			draw_polyline(pts, Color(BRUN, 0.8), 2.4, true)
		for m in _mesures + 1:
			var x := _x(m * 3.0 * battement) - 34.0
			if x > 96.0 and x < l + 10.0:
				draw_line(Vector2(x, _ligne(0, x)), Vector2(x, _ligne(4, x)), Color(BRUN, 0.7), 2.4 if m < _mesures else 7.0, true)
		_cle(Vector2(54, _ligne(2, 54)))
		_viseur()
		for n in _notes:
			var x := _x(n[0])
			if x > 84.0 and x < l + 40.0:
				_note(Vector2(x, _y(n[2], x)), n[1], clampf(1.0 - (_but() - x) / 120.0, 0.0, 1.0))
		for d in lumieres:
			_lumiere(d)

	## Pas de clé de sol ici : c'est la clé du palier.
	func _cle(p: Vector2) -> void:
		for passe in 2:
			var c: Color = Encre.ENCRE if passe == 0 else Encre.OR
			var e := 5.0 if passe == 0 else 0.0
			draw_arc(p + Vector2(0, -42), 17.0, 0.0, TAU, 28, c, 9.0 + e, true)
			draw_line(p + Vector2(0, -26), p + Vector2(0, 58), c, 9.0 + e, true)
			for y in [36.0, 54.0]:
				draw_line(p + Vector2(0, y), p + Vector2(20.0 + e * 0.5, y), c, 9.0 + e, true)

	func _viseur() -> void:
		var x := _but()
		var c := Vector2(x, _ligne(2, x))
		var pouls := 1.0 - fposmod(temps / battement, 1.0) if temps > 0.0 else 0.0
		draw_line(Vector2(x, 22), Vector2(x, size.y - 20.0), Color(Encre.OR, 0.55), 3.0, true)
		draw_circle(c, 62.0 + 4.0 * pouls, Color(1.0, 0.83, 0.36, 0.26 + 0.12 * pouls), true, -1.0, true)
		draw_arc(c, 62.0 + 4.0 * pouls, 0.0, TAU, 48, Color(Encre.OR, 0.9), 3.0, true)
		var angle := 0.16 * _frisson * sin(_t * 34.0)
		draw_set_transform(c + Vector2(0, -44), angle)
		draw_line(Vector2(0, -34), Vector2(0, 2), Color("8a4a3a"), 3.0, true)
		var t := PackedVector2Array([Vector2(26, 76), Vector2(-40, 76), Vector2(0, 6), Vector2(41, 74)])
		draw_polyline(t, Encre.ENCRE, 13.0, true)
		draw_polyline(t, Color("e4ebf5"), 7.0, true)
		draw_set_transform(Vector2.ZERO)

	func _note(p: Vector2, duree: float, a: float) -> void:
		var c := Color(BRUN, 0.9 * a)
		draw_set_transform(p, -0.35, Vector2(1.25, 0.92))
		draw_circle(Vector2.ZERO, 9.5, c, duree < battement * 1.6, -1.0 if duree < battement * 1.6 else 4.0, true)
		draw_set_transform(Vector2.ZERO)
		draw_line(p + Vector2(10.5, -3), p + Vector2(10.5, -52), c, 3.0, true)

	func _lumiere(d: Dictionary) -> void:
		var x := _x(d["a"])
		var depuis := _t - float(d["quand"])
		if d["etat"] == 0:
			if x < 80.0 or x > size.x + 60.0:
				return
			var p := Vector2(x, _ligne(2, x))
			var pres := clampf(1.0 - absf(x - _but()) / 220.0, 0.0, 1.0)
			draw_circle(p, 34.0 + 5.0 * sin(_t * 7.0 + d["a"]), Color(1.0, 0.80, 0.28, 0.22 + 0.16 * pres), true, -1.0, true)
			_etoile(p, 25.0 + 4.0 * pres, _t * 0.9, Encre.ENCRE)
			_etoile(p, 20.0 + 4.0 * pres, _t * 0.9, Color("ffc93c"))
			draw_circle(p, 6.0, Color("fff6cf"), true, -1.0, true)
		elif d["etat"] == 1:
			if depuis > 0.7:
				return
			var p := Vector2(_but(), _ligne(2, _but()))
			var v := depuis / 0.7
			for k in 9:
				var a: float = TAU * k / 9.0 + d["a"]
				_etoile(p + Vector2.from_angle(a) * (50.0 + 90.0 * sqrt(v)), (10.0 if d["pile"] else 6.0) * (1.0 - v), a, Color("ffc93c"))
			var mot := "ding !" if d["pile"] else "ding"
			draw_string_outline(LETTRES, p + Vector2(74, -54 - 26.0 * v), mot, HORIZONTAL_ALIGNMENT_LEFT, -1, 40 if d["pile"] else 32, 10, Color(PAPIER, 1.0 - v))
			draw_string(LETTRES, p + Vector2(74, -54 - 26.0 * v), mot, HORIZONTAL_ALIGNMENT_LEFT, -1, 40 if d["pile"] else 32, Color(Encre.BORDEAUX, 1.0 - v))
		elif depuis < 1.0:               # partie se promener
			var p := Vector2(x, _ligne(2, x) + 150.0 * depuis * depuis)
			_etoile(p, 18.0 * (1.0 - depuis), _t * 5.0, Color(BRUN, 0.6 * (1.0 - depuis)))

	func _etoile(p: Vector2, r: float, tourne: float, c: Color) -> void:
		if r < 0.6:
			return
		var l := PackedVector2Array()
		for j in 10:
			l.append(p + Vector2.from_angle(tourne + PI * j / 5.0) * (r if j % 2 == 0 else r * 0.52))
		draw_colored_polygon(l, c)
