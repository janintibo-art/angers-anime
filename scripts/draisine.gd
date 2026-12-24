extends "res://scripts/jeu_des_fonds.gd"
## La Ligne du Fond, à la force des bras : le roi d'un côté du balancier, Bielle de l'autre. Quand sa poignée est en haut, il
## appuie ; Bielle s'envole, et l'on avance. On ne peut pas perdre : on va plus ou moins vite, et l'on arrive toujours.
##
## Le balancier ne s'arrête jamais : un aller et retour sur le premier temps de chaque mesure de la musique (musique_ligne dans
## outils/sons/sons_des_fonds.py). Elle va vers -z ; les poignées sont à z = ±0,54 autour du pivot.

const Rat := preload("res://scripts/rat.gd")
## Le temps d'un aller et retour, en secondes.
const PAS := 1.2
## D'ici à là, il est encore temps d'appuyer.
const TOLERANCE := 0.30
const PIVOT := Vector3(0, 1.12, 0)
const POIGNEE := 0.54
## De combien monte et descend la poignée du roi : plus haut que plus bas, c'est un roi, pas un ressort.
const HAUT := 0.44
const BAS := -0.12
const ROUES := [Vector3(0, 0.198, -0.62), Vector3(0, 0.198, 0.68)]
const PLACE_DU_ROI := Vector3(0, 0.46, 0.90)
## Où Bielle attend, quand la draisine est à l'arrêt : debout sur sa poignée, en bas.
const PERCHOIR := Vector3(0, 0.915, -0.49)
## La voie : des bouts de cinquante-deux mètres, posés à l'écart de tout, l'un après l'autre.
const LOIN := Vector3(2600.0, Morceaux.ALTITUDE, 0.0)
const TRONCON := 52.0
## La durée du trajet, au pas et au galop.
const LENT := 57.0
const VITE := 43.0
## À quel endroit du trajet on se parle.
const PAROLES := [0.05, 0.18, 0.30, 0.43, 0.57, 0.71, 0.86]

var bons := 0
var _wagon: Node3D
var _balancier: Node3D
var _roues: Array[Node3D] = []
var _bielle: Rat
var _troncons: Array[Node3D] = []
var _s := 0.0
var _v := 0.0
var _phase := 0.55              # 0 et 1 : la poignée du roi est tout en haut
var _cycle := 0
var _servi := -1                # le dernier tour où il a appuyé
var _elan := 0.0
var _fait := 0.0
var _vol := 9.0                 # depuis quand Bielle est en l'air
var _force := 0.0
var _suite := 0                 # combien de fois de suite il est tombé juste
var _ratees := 0
var _calme := 0.0
var _cible: Cible
var _bruit: AudioStreamPlayer3D
var _fin := -1.0
var _paroles := 0


## La machine en trois morceaux. Au repos, la poignée du roi est en haut.
static func monter(n: Node3D) -> Dictionary:
	n.add_child(Objets.objet("draisine"))
	var roues: Array[Node3D] = []
	for ou: Vector3 in ROUES:
		var r := Objets.objet("draisine_roues")
		r.position = ou
		n.add_child(r)
		roues.append(r)
	var b := Objets.objet("draisine_balancier")
	b.position = PIVOT
	b.rotation.x = -HAUT
	n.add_child(b)
	return {"roues": roues, "balancier": b}


func batir() -> void:
	air = "musique_ligne"
	oeil.far = 220.0
	var maille: ArrayMesh = load(Morceaux.DOSSIER + "t_ligne.res")
	for k in 4:
		var t := MeshInstance3D.new()
		t.name = "Voie%d" % k
		t.mesh = maille
		t.layers = Morceaux.COUCHE
		t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		piece.add_child(t)
		_decor.append(t)
		_troncons.append(t)
	_wagon = Node3D.new()
	_wagon.name = "Draisine"
	piece.add_child(_wagon)
	_decor.append(_wagon)
	var m := monter(_wagon)
	_roues = m["roues"]
	_balancier = m["balancier"]
	_bielle = Rat.new()
	_wagon.add_child(_bielle)
	_bielle.batir(7, "Bielle")
	_bielle.cible = dessous.principal.acteurs._yeux
	_bruit = Sons.attacher("draisine", _wagon, 6.0)
	_cible = Cible.new()
	_cible.set_anchors_preset(Control.PRESET_FULL_RECT)
	_cible.jeu = self
	add_child(_cible)


func commencer() -> void:
	consigne("E ou clic : appuyer quand la poignée du roi est tout en haut", "Touchez l'écran quand la poignée du roi est tout en haut")
	emmener_le_roi()
	dessous.lanterne.confier(_wagon, Vector3(0.50, 0.95, -1.05))
	_placer(0.0)
	_cadrer()
	if _bruit:
		_bruit.play()


## À quelle hauteur est la poignée du roi, de 0 (en bas) à 1 : elle descend d'un coup, elle remonte sans se presser.
static func leve(u: float) -> float:
	return 1.0 - smoothstep(0.0, 0.34, u) if u < 0.46 else smoothstep(0.46, 1.0, u)


## Combien de secondes le séparent du bon moment : moins de zéro, c'est trop tôt.
func ecart() -> float:
	return (_phase if _phase < 0.5 else _phase - 1.0) * PAS


func appuye() -> void:
	if _fin >= 0.0 or temps < 0.6:
		return
	var tour := _cycle + (1 if _phase >= 0.5 else 0)
	if tour == _servi:
		return
	var e := absf(ecart())
	if e > TOLERANCE:
		_suite = 0
		_ratees += 1
		Sons.jouer("pompe_vide", -6.0, randf_range(0.94, 1.06))
		_cible.rater()
		return
	_servi = tour
	bons += 1
	_suite += 1
	_ratees = 0
	_force = 1.0 - 0.55 * e / TOLERANCE
	_elan = minf(_elan + 0.20 * _force, 1.0)
	# Bielle ne part que lorsque sa poignée arrive en haut.
	var attente := maxf(-ecart(), 0.0) + 0.17
	get_tree().create_timer(attente).timeout.connect(_envoler)
	_cible.reussir(_force)
	Sons.jouer("pompe", -7.0 + 4.0 * _force, 0.94 + 0.14 * _elan)
	if bons == 3:
		consigne("", "")


func _envoler() -> void:
	if _fin < 0.0 and is_instance_valid(_bielle):
		_vol = 0.0


func jouer(delta: float) -> void:
	var avant := _phase
	_phase += delta / PAS
	# La musique bat la mesure ; on se cale sur elle, sans à-coup.
	var ou := Sons.position_de("musique_ligne")
	if ou >= 0.0 and DisplayServer.get_name() != "headless":
		_phase += clampf(angle_difference(TAU * _phase, TAU * fposmod(ou / PAS, 1.0)) / TAU, -0.25, 0.25) * minf(delta * 2.5, 1.0)
	if _phase >= 1.0:
		_phase -= 1.0
		_cycle += 1
		if _servi < _cycle - 1:
			_suite = 0
	_elan = maxf(_elan - delta * (0.115 if _fin < 0.0 else 0.8), 0.0)
	if _fin >= 0.0:
		_fin += delta
		_v = move_toward(_v, 0.0, delta * 5.0)
		if _fin > 2.4:
			finir(bons)
	else:
		_v = move_toward(_v, lerpf(4.2, 12.5, _elan) * smoothstep(0.0, 2.5, temps), delta * 5.0)
		_fait += delta / lerpf(LENT, VITE, _elan)
		if _fait >= 1.0:
			_fin = 0.0
			consigne("", "")
	_s += _v * delta
	_vol += delta
	_placer(delta)
	_cadrer()
	_bavarder(delta)
	if _bruit:
		_bruit.pitch_scale = 0.62 + 0.055 * _v
		_bruit.volume_db = lerpf(-14.0, -3.0, clampf(_v / 9.0, 0.0, 1.0))


func _placer(delta: float) -> void:
	# Elle avance vers +x du monde, au milieu de sa galerie, et les rails ne sont pas très droits.
	var secousse := 0.010 * sin(_s * 2.7) + 0.006 * sin(_s * 6.1)
	_wagon.global_transform = Transform3D(Basis(Vector3.UP, -PI * 0.5) * Basis(Vector3.FORWARD, 0.012 * sin(_s * 1.3)), LOIN + Vector3(_s, secousse * minf(_v / 6.0, 1.0), 0.0))
	# On regarde vers l'arrière : c'est derrière elle qu'il faut de la galerie, deux bouts au moins.
	var premier := floorf((_s - 2.0 * TRONCON) / TRONCON)
	for k in _troncons.size():
		_troncons[k].global_position = LOIN + Vector3((premier + k + 0.5) * TRONCON, 0.0, 0.0)
	for r in _roues:
		r.rotation.x = -_s / 0.198
	var h := leve(_phase)
	var a := lerpf(BAS, HAUT, h)
	_balancier.rotation.x = -a
	# Bielle est debout sur sa poignée ; un bon coup, et elle quitte le bord.
	var pied := PIVOT + Vector3(0, -POIGNEE * sin(a) + 0.022, -POIGNEE * cos(a))
	var haut := 0.0
	var dure := 0.50 + 0.12 * _force
	if _vol < dure:
		var u := _vol / dure
		haut = (0.30 + 0.62 * _force * (0.6 + 0.4 * _elan)) * 4.0 * u * (1.0 - u)
		_bielle.attitude = "applaudit" if _force > 0.8 else "repos"
		_bielle.rotation.x = -0.55 * sin(PI * u) if _suite % 5 != 4 else -TAU * smoothstep(0.0, 1.0, u)
	else:
		_bielle.attitude = "repos"
		_bielle.rotation.x = 0.0
	_bielle.position = Vector3(pied.x, maxf(pied.y, 0.90) + haut, pied.z) if haut > 0.0 else pied
	var j := _wagon.global_transform * Transform3D(Basis(), PLACE_DU_ROI)
	poser_le_roi(j)
	if prises:
		var main := PIVOT + Vector3(0, POIGNEE * sin(a) + 0.02, POIGNEE * cos(a)) - PLACE_DU_ROI
		prises.pencher(lerpf(1.02, 0.34, h))
		for m in [-1.0, 1.0]:
			prises.tenir("Left" if m < 0.0 else "Right", main + Vector3(0.235 * m, 0, 0), Vector3(-0.10 * m, -0.25, -1.0), Vector3(0, -1.0, 0.15), Vector3(0.75 * m, 0.25, 0.65))
	if delta > 0.0:
		dessous.lanterne.eclairer_d_ici()


## Devant eux, tournée vers eux : on voit la tête de Bielle au premier plan, et la galerie qui s'en va derrière le roi.
func _cadrer() -> void:
	var tour := sin(temps * 0.16)
	var ou := _wagon.global_transform * Vector3(0.92 * tour, 1.78 + 0.12 * cos(temps * 0.21), -2.55 - 0.25 * _elan)
	var vers := _wagon.global_transform * Vector3(0.0, 1.30, 0.30)
	oeil.fov = 60.0 + 7.0 * _elan
	oeil.look_at_from_position(ou, vers)


func _bavarder(delta: float) -> void:
	if _reste > 0.0 or _fin >= 0.0:
		return
	if _paroles < PAROLES.size() and _fait >= PAROLES[_paroles]:
		var l: Array = dessous.textes()["effets"]["fonds_trajet"]
		_crier(l[_paroles])
		_paroles += 1
		_calme = 0.0
		return
	_calme += delta
	if _calme > 2.2 and _paroles < PAROLES.size() and PAROLES[_paroles] - _fait > 0.075:
		if _elan > 0.80:
			_calme = 0.0
			souffler("fonds_vite")
		elif _elan < 0.10 and temps > 7.0:
			_calme = 0.0
			souffler("fonds_mou")


## Où est la poignée du roi à l'écran.
func poignee_a_l_ecran() -> Vector2:
	var a := lerpf(BAS, HAUT, 1.0)
	return oeil.unproject_position(_wagon.global_transform * (PIVOT + Vector3(0.0, POIGNEE * sin(a), POIGNEE * cos(a))))


## Le bon moment, dessiné : un rond de craie se referme autour de la poignée. Une fois le geste pris, il s'efface.
class Cible extends Control:
	const RAYON := 34.0
	var jeu: CanvasLayer
	var _eclat := 0.0
	var _faux := 0.0
	var _voir := 1.0

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func reussir(force: float) -> void:
		_eclat = 0.6 + 0.4 * force

	func rater() -> void:
		_faux = 1.0

	func _process(delta: float) -> void:
		_eclat = maxf(_eclat - delta * 2.6, 0.0)
		_faux = maxf(_faux - delta * 3.0, 0.0)
		_voir = move_toward(_voir, 0.0 if jeu._suite >= 6 or jeu._fin >= 0.0 else 1.0, delta * 1.4)
		queue_redraw()

	func _draw() -> void:
		var c: Vector2 = jeu.poignee_a_l_ecran()
		var g := size.y / 720.0
		var craie := Color(0.98, 0.97, 0.90, 0.85 * _voir)
		if _voir > 0.01:
			var u: float = jeu._phase
			var reste := 1.0 - u if u > 0.40 else 0.0
			draw_arc(c, RAYON * g, 0.0, TAU, 40, craie, 3.0 * g, true)
			if reste > 0.0:
				draw_arc(c, (RAYON + 95.0 * reste) * g, 0.0, TAU, 48, Color(1.0, 0.86, 0.42, _voir * (1.0 - 0.75 * reste)), 5.0 * g, true)
		if _eclat > 0.0:
			for k in 10:
				var v := Vector2.RIGHT.rotated(TAU * k / 10.0 + 0.2)
				draw_line(c + v * (RAYON + 34.0 * (1.0 - _eclat)) * g, c + v * (RAYON + 26.0 + 40.0 * (1.0 - _eclat)) * g, Color(1.0, 0.92, 0.55, _eclat), 5.0 * g, true)
		if _faux > 0.0:
			var d := 20.0 * g
			for m in [-1.0, 1.0]:
				draw_line(c + Vector2(-d, -d * m), c + Vector2(d, d * m), Color(0.95, 0.38, 0.32, _faux), 6.0 * g, true)
