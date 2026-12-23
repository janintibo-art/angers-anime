extends "res://scripts/petit_jeu.gd"
## La boule de fort, dans l'allée de la cave. On vise, on dose, on lance ; ensuite la boule n'en fait qu'à sa tête, parce qu'elle
## a un côté fort et un côté faible. On peut se pencher pour l'aider, comme tout le monde : elle y est un peu sensible.
## Rend la distance au maître, en centimètres ; 0 : elle le touche.

const Objets := preload("res://scripts/objets_dessous.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
## L'allée, dans le repère de la cave : on lance vers l'entrée (x décroît), entre les foudres et la table.
const DEPART := Vector3(12.0, 0.0, -1.05)
const LARGE := 1.0
const LE_ROI := Vector3(12.75, 0.0, -1.62)
const RAYON := 0.115
const RAYON_DU_MAITRE := 0.05
## Ce que le sol lui prend (m/s²), ce que son côté fort lui fait, ce que l'on gagne à se pencher.
const FREIN := 0.85
const FORT := 0.16
const PENCHER := 0.16
const FORCES := Vector2(2.5, 4.7)
const PLEINE := Color("d8402c")
const CRAIE := Color("2c3a78")

enum { VISER, DOSER, ROULER, MESURER }

var dessous: Node3D
var repere: Transform3D
var _etape := VISER
var _angle := 0.0
var _dose := 0.0
var _depuis := 0.0
var _cote := 1.0
var _v := Vector2.ZERO         # le long de l'allée (vers l'entrée), et de côté
var _vm := Vector2.ZERO        # la même chose, pour le maître quand on le bouscule
var _boule: MeshInstance3D
var _maitre: MeshInstance3D
var _p := DEPART
var _m := DEPART
var _fleches: Array[MeshInstance3D] = []
var _tour := Basis()
var _oeil_ou := Vector3.ZERO
var _oeil_vers := Vector3.ZERO
var _bruit: AudioStreamPlayer3D
var _lueur: OmniLight3D         # la lanterne reste avec le roi : la boule emporte un peu de sa lumière


func batir() -> void:
	repere = dessous.repere_de("caves")
	_cote = 1.0 if randf() < 0.5 else -1.0
	_m = DEPART + Vector3(-randf_range(7.4, 9.6), 0, randf_range(-0.55, 0.55))
	_maitre = Objets.objet("maitre")
	add_child(_maitre)
	_boule = Objets.objet("boule")
	add_child(_boule)
	_lueur = OmniLight3D.new()
	_lueur.light_color = Color(1.0, 0.86, 0.66)
	_lueur.light_energy = 0.9
	_lueur.omni_range = 5.0
	_lueur.light_cull_mask = 0xFFFFF & ~Morceaux.COUCHE
	add_child(_lueur)
	_tour = Basis(Vector3.UP, atan2(-repere.basis.x.x, -repere.basis.x.z)) * Basis(Vector3.BACK, 0.10 * _cote)
	for k in 6:
		var f := MeshInstance3D.new()
		f.mesh = _chevron()
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		f.material_override = mat
		f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(f)
		_fleches.append(f)
	if Tactile.actif():
		var Fleche: GDScript = load("res://scripts/nacelle.gd").Fleche
		for sens in [-1.0, 1.0]:
			var f: Control = Fleche.new()
			f.sens = sens
			f.jeu = self
			f.name = "Pencher%d" % int(sens)
			f.anchor_left = 0.0 if sens < 0.0 else 1.0
			f.anchor_right = f.anchor_left
			f.anchor_top = 1.0
			f.anchor_bottom = 1.0
			var m := Tactile.marges()
			f.position = Vector2(76.0 + m.x if sens < 0.0 else -76.0 - m.y, -150.0)
			f.visible = false
			f.add_to_group("pencher_la_boule")
			add_child(f)


## Une pointe de craie, à plat, qui montre +z.
static func _chevron() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for m in [-1.0, 1.0]:
		var a := Vector3(0, 0, 0.13)
		var b := Vector3(0.12 * m, 0, 0.0)
		var c := Vector3(0.12 * m, 0, -0.07)
		var d := Vector3(0, 0, 0.06)
		for p in [a, b, c, a, c, d]:
			st.add_vertex(p)
	return st.commit()


func commencer() -> void:
	var j: CharacterBody3D = dessous.joueur
	j.global_position = repere * LE_ROI
	(j.get("corps_visuel") as Node3D).rotation.y = atan2(repere.basis.x.x, repere.basis.x.z)
	consigne("E ou Espace : viser", "Touchez pour viser")
	_oeil_ou = Vector3(14.75, 1.28, -0.20)
	_oeil_vers = Vector3(8.2, 0.20, -1.0)
	oeil.fov = 52.0
	_placer()
	_cadrer(1.0)


func appuye() -> void:
	if temps < 0.4:
		return
	match _etape:
		VISER:
			_etape = DOSER
			_depuis = temps
			Sons.jouer("logis_craie", -8.0)
			consigne("E ou Espace : doser", "Touchez pour doser")
		DOSER:
			_etape = ROULER
			_depuis = temps
			_v = Vector2(cos(_angle), sin(_angle)) * lerpf(FORCES.x, FORCES.y, _dose)
			dessous.joueur.call("geste", "tendre", 0.8)
			Sons.jouer("logis_choc", -8.0, 1.5)
			_bruit = Sons.attacher("boule", _boule, 4.0)
			if _bruit:
				_bruit.play()
			consigne("Q et D : se pencher (ça n'aide pas, mais tout le monde le fait)", "Appuyez à gauche ou à droite pour vous pencher")
			for f in get_tree().get_nodes_in_group("pencher_la_boule"):
				(f as Control).visible = true
			for f in _fleches:
				f.visible = false


func jouer(delta: float) -> void:
	match _etape:
		VISER:
			_angle = 0.17 * sin(temps * 1.9)
		DOSER:
			_dose = 0.5 - 0.5 * cos((temps - _depuis) * 2.5)
		ROULER:
			_rouler(delta)
		MESURER:
			if temps - _depuis > 1.3:
				finir(_ecart())
	_placer()
	_cadrer(1.0 - exp(-3.2 * delta))


func _rouler(delta: float) -> void:
	var pas := 4
	var dt := delta / pas
	for k in pas:
		var vite := _v.length()
		if vite > 0.02:
			var vers := _v / vite
			# Plus elle ralentit, plus son côté fort l'emporte.
			vers = vers.rotated(FORT * _cote / maxf(vite, 0.55) * dt)
			_v = vers * maxf(vite - FREIN * dt, 0.0)
			_v.y += penche() * -PENCHER * dt * float(vite > 0.25)
			_avancer(dt)
		else:
			_v = Vector2.ZERO
		var fuite := _vm.length()
		_vm = _vm / maxf(fuite, 0.001) * maxf(fuite - FREIN * 1.3 * dt, 0.0) if fuite > 0.02 else Vector2.ZERO
		_m += Vector3(-_vm.x, 0, _vm.y) * dt
		_m.z = clampf(_m.z, DEPART.z - LARGE, DEPART.z + LARGE)
	if _bruit:
		_bruit.volume_db = linear_to_db(clampf(_v.length() / 3.5, 0.0, 1.0) + 0.0001)
		_bruit.pitch_scale = 0.75 + 0.12 * _v.length()
	if _v == Vector2.ZERO and _vm == Vector2.ZERO or _p.x < 0.9:
		_etape = MESURER
		_depuis = temps
		if _bruit:
			_bruit.stop()
		consigne("", "")
		for f in get_tree().get_nodes_in_group("pencher_la_boule"):
			(f as Control).visible = false
		var e := _ecart()
		if e < 25:
			Sons.jouer("logis_applaudir", -6.0)
		var c: Dictionary = dessous.royaume.cour.gens.get("celestin", {})
		if not c.is_empty():
			Perso.jouer(c["modele"], "applaudir" if e < 60 else "hausser")


func _avancer(dt: float) -> void:
	var d := Vector3(-_v.x, 0, _v.y) * dt
	_p += d
	# Elle roule autour de l'axe couché en travers de son chemin.
	var monde := repere.basis * d
	if monde.length() > 0.00001:
		_tour = Basis(Vector3.UP.cross(monde).normalized(), monde.length() / RAYON) * _tour
	if absf(_p.z - DEPART.z) > LARGE:
		_p.z = DEPART.z + LARGE * signf(_p.z - DEPART.z)
		_v = Vector2(_v.x * 0.72, -_v.y * 0.5)
		Sons.jouer("logis_choc", -9.0, 1.7)
	var vers := Vector2(_p.x - _m.x, _m.z - _p.z)
	var touche := RAYON * 0.94 + RAYON_DU_MAITRE
	if vers.length() < touche:
		var n := vers.normalized()
		var elan := maxf(_v.dot(n), 0.0)
		if elan > 0.05:
			_vm += n * elan * 0.9
			_v -= n * elan * 0.62
			Sons.jouer("logis_choc", -7.0, 2.2)
		_m += Vector3(-n.x, 0, n.y) * (touche - vers.length())


## D'un bord à l'autre, en centimètres.
func _ecart() -> int:
	return maxi(roundi((Vector2(_p.x - _m.x, _p.z - _m.z).length() - RAYON * 0.94 - RAYON_DU_MAITRE) * 100.0 - 0.8), 0)


func _placer() -> void:
	_maitre.global_position = repere * _m
	_boule.global_transform = Transform3D(_tour, repere * (_p + Vector3(0, RAYON * 0.985, 0)))
	_lueur.global_position = repere * (_p + Vector3(0.9, 1.3, 0.4))
	for k in _fleches.size():
		var f := _fleches[k]
		var loin := 0.44 + 0.34 * k
		var l := Vector3(-cos(_angle), 0, sin(_angle))
		f.global_position = repere * (DEPART + l * loin + Vector3(0, 0.012, 0))
		var d := repere.basis * l
		f.rotation = Vector3(0, atan2(d.x, d.z), 0)
		var plein := _etape == DOSER and _dose * 6.0 > float(k)
		(f.material_override as StandardMaterial3D).albedo_color = Color(PLEINE if plein else CRAIE, 0.95 if plein else (0.80 if _etape == VISER else 0.30))
		f.scale = Vector3.ONE * (1.9 if plein else 1.6)


func _cadrer(vite: float) -> void:
	if _etape == ROULER:
		_oeil_ou = _oeil_ou.lerp(Vector3(maxf(_p.x + 1.75, 2.2), 0.74, lerpf(_p.z, DEPART.z, 0.5) + 0.12), vite)
		_oeil_vers = _oeil_vers.lerp(Vector3(_p.x - 2.2, 0.10, lerpf(_p.z, _m.z, 0.4)), vite)
	elif _etape == MESURER:
		var milieu := (_p + _m) * 0.5
		_oeil_ou = _oeil_ou.lerp(milieu + Vector3(1.05, 0.95, 0.35), vite)
		_oeil_vers = _oeil_vers.lerp(milieu, vite)
	oeil.look_at_from_position(repere * _oeil_ou, repere * _oeil_vers)
