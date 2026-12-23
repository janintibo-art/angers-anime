extends Node3D
## LUI, et les petits qui l'évitent. Derrière les hublots du salon, sous la Maine, passe de temps en temps quelque chose de six
## mètres. On toque à la vitre : il vient voir. Un maillage, neuf os le long du dos, et un pour la mâchoire.

const Objets := preload("res://scripts/objets_dessous.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
const Sons := preload("res://scripts/sons.gd")
## Ses os, de l'arrière de la tête au bout de la queue (outils/blender/objets_dessous.py, `os_de`).
const VERTEBRES := 9
const AVANT := -1.10
const ARRIERE := 3.10
const CHARNIERE := Vector3(0, -0.06, -1.42)
## La vitre est à cette distance du milieu du salon ; dehors, l'eau a quatre mètres et demi de large.
const VITRE := 2.96
const LONG_DU_SALON := 11.0

var dessous: Node3D
## Le salon : x vers le fond, y en haut, z à droite.
var repere := Transform3D()
var ouvre := 0.0               # sa bouche, de 0 à 1
var _sk: Skeleton3D
var _lui: Node3D
var _lueur: OmniLight3D
var _petits: Array[MeshInstance3D] = []
var _phases: Array[float] = []
var _temps := 0.0
var _passage := {}             # le passage en cours : {"cote", "x", "sens", "loin", "allure", "curieux"}
var _dans := 9.0
var actif := false
var _scene := false            # `avaler` tient la barre


func preparer(p_dessous: Node3D) -> void:
	dessous = p_dessous
	repere = dessous.repere_de("hublot")
	visible = false
	set_process(false)


## Le roi entre dans le salon, ou en sort.
func montrer(oui: bool) -> void:
	if oui == actif:
		return
	actif = oui
	visible = oui
	set_process(oui)
	if oui and _sk == null:
		_batir()
	if oui:
		_dans = randf_range(5.0, 9.0)
		_lui.visible = false
		_lueur.visible = false
		_passage = {}


func _batir() -> void:
	_lui = Node3D.new()
	_lui.name = "Lui"
	add_child(_lui)
	_sk = Skeleton3D.new()
	_lui.add_child(_sk)
	for k in VERTEBRES:
		_sk.add_bone("dos_%d" % k)
		_sk.set_bone_rest(k, Transform3D(Basis(), Vector3(0, 0, _z(k))))
	_sk.add_bone("machoire")
	_sk.set_bone_rest(VERTEBRES, Transform3D(Basis(), CHARNIERE))
	_sk.reset_bone_poses()
	var mi := Objets.objet("silure")
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = 2.0
	_sk.add_child(mi)
	mi.skin = _sk.create_skin_from_rest_transforms()
	mi.skeleton = NodePath("..")
	_lueur = OmniLight3D.new()
	_lueur.light_color = Color(0.62, 0.95, 0.86)
	_lueur.omni_range = 6.5
	_lueur.omni_attenuation = 0.9
	_lueur.light_energy = 0.9
	_lueur.light_cull_mask = 0xFFFFF & ~Morceaux.COUCHE
	add_child(_lueur)
	for k in 14:
		var p := Objets.objet("ablette")
		p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(p)
		_petits.append(p)
		_phases.append(randf() * TAU)


static func _z(k: int) -> float:
	return lerpf(AVANT, ARRIERE, float(k) / (VERTEBRES - 1))


## Il vient voir qui a toqué : tout de suite, tout près, et moins vite.
func appeler(cote := 1.0) -> void:
	if not _passage.is_empty() and _passage["curieux"]:
		return
	_partir(cote, true)


func _partir(cote: float, curieux: bool) -> void:
	var sens := 1.0 if randf() < 0.5 else -1.0
	_passage = {"cote": cote, "sens": sens, "x": -5.5 if sens > 0.0 else LONG_DU_SALON + 5.5, "loin": 0.95 if curieux else randf_range(1.5, 2.8), "allure": 1.15 if curieux else randf_range(1.3, 2.0), "curieux": curieux}
	_lui.visible = true
	_lueur.visible = true


func _process(delta: float) -> void:
	_temps += delta
	_nager_en_banc()
	if _scene:
		return
	if _passage.is_empty():
		_dans -= delta
		if _dans <= 0.0:
			_partir(1.0 if randf() < 0.6 else -1.0, false)
		return
	var p := _passage
	p["x"] = float(p["x"]) + float(p["sens"]) * float(p["allure"]) * delta
	if float(p["x"]) < -7.0 or float(p["x"]) > LONG_DU_SALON + 7.0:
		_passage = {}
		_lui.visible = false
		_lueur.visible = false
		_dans = randf_range(22.0, 45.0)
		return
	var ou := Vector3(p["x"], 1.42 + 0.12 * sin(_temps * 0.6), float(p["cote"]) * (VITRE + float(p["loin"]) + 0.2 * sin(_temps * 0.45)))
	poser(ou, Vector3(p["sens"], 0.04 * sin(_temps * 0.6), 0.0), float(p["allure"]))
	ouvre = move_toward(ouvre, 0.10 + 0.08 * sin(_temps * 1.4), delta)


## Le met quelque part dans l'eau, dans le repère du salon, tourné vers là, et le fait onduler.
func poser(ou: Vector3, vers: Vector3, allure: float) -> void:
	var devant := (repere.basis * vers).normalized()
	_lui.global_transform = Transform3D(Basis.looking_at(devant, Vector3.UP), repere * ou)
	_lueur.global_position = repere * (ou + Vector3(0, 0.9, -signf(ou.z) * 0.9))
	var force := 0.10 + 0.05 * allure
	for k in VERTEBRES:
		var z := _z(k)
		var part := float(k) / (VERTEBRES - 1)
		var phase := z * 1.25 - _temps * (1.8 + allure * 1.1)
		var x := force * (0.12 + 1.5 * part * part) * sin(phase)
		var pente := force * (0.12 + 1.5 * part * part) * 1.25 * cos(phase)
		_sk.set_bone_pose_position(k, Vector3(x, 0, z))
		_sk.set_bone_pose_rotation(k, Quaternion(Vector3.UP, atan(pente)))
	_sk.set_bone_pose_position(VERTEBRES, CHARNIERE + Vector3(_sk.get_bone_pose_position(0).x, 0, 0))
	_sk.set_bone_pose_rotation(VERTEBRES, Quaternion(Vector3.RIGHT, -0.75 * ouvre))


## On lui sert quelque chose, devant la vitre de gauche : cela tourne sur soi, il arrive, il ouvre, et il n'y a plus rien.
func avaler(proie: Node3D) -> void:
	_scene = true
	_passage = {}
	_lui.visible = true
	_lueur.visible = true
	var loin := -(VITRE + 1.75)
	var bouche := 1.75                      # du milieu de sa tête au bout de son nez
	var x := -4.6
	var servi := true
	var fin := 0.0
	var t := 0.0
	while t < 8.0 and fin < 2.6:
		var delta := get_process_delta_time()
		t += delta
		var plat := Vector3(6.3 - 0.13 * t, 1.02 + 0.10 * sin(t * 1.7), loin)
		var ecart := plat.x - (x + bouche)
		var allure := 1.5 if ecart > 1.6 else (3.6 if servi else 1.9)
		x += allure * delta
		ouvre = move_toward(ouvre, clampf(1.25 - ecart * 0.42, 0.06, 1.0) if servi else 0.0, delta * (2.2 if servi else 6.0))
		poser(Vector3(x, 1.40 + 0.08 * sin(t * 0.9), loin), Vector3.RIGHT, allure)
		if servi:
			var avale := clampf(1.0 - (ecart + 0.55) / 0.75, 0.0, 1.0)
			plat.y += 0.28 * avale
			proie.global_transform = Transform3D((repere.basis * Basis(Vector3.UP, 0.5 + 0.35 * sin(t * 0.8)) * Basis(Vector3.BACK, 0.22 * sin(t * 1.3))).scaled(Vector3.ONE * 0.38 * (1.0 - 0.72 * avale)), repere * plat)
			if ecart < -0.55:
				servi = false
				proie.queue_free()
				Sons.jouer("glop", 1.0, 0.72)
		else:
			fin += delta
		await get_tree().process_frame
	_scene = false
	_passage = {"cote": -1.0, "sens": 1.0, "x": x, "loin": 1.75, "allure": 1.9, "curieux": false}


## Les ablettes : deux bancs qui tournent, et qui s'écartent quand il passe.
func _nager_en_banc() -> void:
	for k in _petits.size():
		var cote := 1.0 if k % 2 == 0 else -1.0
		var a := _temps * (0.16 + 0.012 * (k % 5)) + _phases[k] * 0.35 + (k / 2) * 0.16
		var centre := Vector3(LONG_DU_SALON * 0.5, 1.5 + 0.35 * sin(_phases[k]), cote * (VITRE + 1.5))
		var p := centre + Vector3(cos(a) * 6.2, 0.18 * sin(_temps * 0.9 + _phases[k]), sin(a) * (0.75 + 0.05 * (k % 4)))
		var v := Vector3(-sin(a) * 6.2, 0, cos(a) * 0.8)
		if _lui.visible:
			var l := repere.affine_inverse() * _lui.global_position
			var d := p - l
			var loin := Vector2(d.x * 0.45, d.z).length()
			p.y += maxf(1.3 - loin, 0.0) * (0.9 if p.y > l.y else -0.7)
		var frisson := 0.18 * sin(_temps * 11.0 + _phases[k] * 3.0)
		_petits[k].global_transform = Transform3D(Basis.looking_at((repere.basis * v).normalized(), Vector3.UP).rotated(Vector3.UP, frisson), repere * p)
