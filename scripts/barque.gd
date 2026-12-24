extends "res://scripts/jeu_des_fonds.gd"
## La barque de Blondine : trente-six mètres d'eau noire, un roi debout à l'arrière, et une perche. Il pousse, elle glisse. Ce
## n'est pas une épreuve : on regarde, on écoute, et l'on arrive. S'il oublie de pousser, il finit par pousser quand même.

const Mineurs := preload("res://scripts/mineurs.gd")
const PIEDS := Vector3(0, -0.07, 0.98)
## La perche : où sont ses mains, dans le repère du roi ; il pousse à droite.
const MAINS := Vector3(0.44, 1.10, -0.26)
const POUSSEE := 1.05
const FROTTE := 0.40
const VITE := 2.3
## Le temps d'une poussée, et au bout de combien il pousse tout seul.
const GESTE := 1.55
const PATIENCE := 2.9
## Où les plans changent, en part de la traversée.
const PLANS := [0.36, 0.70]

## Il va au vieux fond ; sinon, il en revient.
var aller := true
## Ce qui se dit en route, dans l'ordre.
var paroles: Array = []
## Le soleil entre par le puits.
var soleil := false
var _s := 0.0
var _v := 0.0
var _long := 0.0
var _pousse := 9.0              # depuis quand il a planté la perche
var _barque: Node3D
var _gaffe: Node3D
var _lac: Node3D
var _dites := 0
var _plan := -1
var _coups := 0
var _fin := -1.0


func batir() -> void:
	air = "musique_fonds_jour" if soleil else "musique_fonds"
	oeil.far = 240.0
	_barque = dessous.fonds.cour.choses.get("barque")
	if _barque == null:
		_barque = poser("barque")
	_gaffe = poser("gaffe")
	_lac = dessous.morceaux.lac("s_chambre")
	_long = absf((Mineurs.BARQUE["rive"] as Vector3).x - (Mineurs.BARQUE["quai"] as Vector3).x)


func commencer() -> void:
	consigne("E ou clic : pousser sur la perche", "Touchez l'écran pour pousser sur la perche")
	emmener_le_roi()
	dessous.lanterne.confier(_barque, Vector3(0, 1.46, -2.60))
	_placer()
	_filmer(true)


func appuye() -> void:
	if _pousse > GESTE * 0.80 and _fin < 0.0:
		_pousse = 0.0
		_coups += 1
		Sons.jouer("perche", -5.0, randf_range(0.93, 1.07))
		if _coups == 3:
			consigne("", "")


## Où passe la barque : tout droit, en s'écartant du pilier.
func _ou(s: float) -> Vector3:
	var de: Vector3 = Mineurs.BARQUE["quai" if aller else "rive"]
	var a: Vector3 = Mineurs.BARQUE["rive" if aller else "quai"]
	var p := de.lerp(a, clampf(s / _long, 0.0, 1.0))
	p.z += 2.3 * smoothstep(34.0, 46.0, p.x) * (1.0 - smoothstep(49.0, 57.0, p.x))
	return dessous.repere_de("chambre") * p


func _vers(s: float) -> Vector3:
	return (_ou(minf(s + 0.6, _long)) - _ou(maxf(s - 0.6, 0.0))).normalized()


func jouer(delta: float) -> void:
	_pousse += delta
	if _pousse > PATIENCE:
		appuye()
	if _pousse > 0.30 and _pousse < 1.0:
		_v = minf(_v + POUSSEE * delta / 0.70, VITE)
	_v = maxf(_v - FROTTE * _v * delta, 0.0)
	# On se laisse mourir contre le bord.
	var reste := _long - _s
	if reste < 4.0:
		_v = minf(_v, 0.16 + reste * 0.52)
	_s = minf(_s + _v * delta, _long)
	if _fin < 0.0 and reste < 0.12:
		_fin = 0.0
		Sons.jouer("logis_choc", -14.0, 0.8)
	elif _fin >= 0.0:
		_fin += delta
		if _fin > 0.9:
			finir(_coups)
	_placer()
	_filmer(false)
	if _reste <= 0.0 and _dites < paroles.size() and _s / _long >= (_dites + 0.45) / paroles.size():
		_crier(paroles[_dites])
		_dites += 1


func _placer() -> void:
	var vers := _vers(_s)
	var u := clampf(_pousse / GESTE, 0.0, 1.0)
	var force := smoothstep(0.12, 0.35, u) * (1.0 - smoothstep(0.55, 0.85, u))
	var roulis := 0.018 * sin(temps * 0.9) + 0.030 * force
	var ou := _ou(_s) + Vector3(0, 0.012 * sin(temps * 1.3), 0)
	_barque.global_transform = Transform3D(Basis(Vector3.UP, atan2(-vers.x, -vers.z)) * Basis(Vector3.FORWARD, roulis) * Basis(Vector3.RIGHT, 0.010 * sin(temps * 0.7) + 0.012 * force), ou)
	poser_le_roi(_barque.global_transform * Transform3D(Basis(), PIEDS))
	Perso.tenir(corps(), "repos", 0.2)
	# La perche : plantée devant, il s'appuie, elle reste derrière ; il la sort de l'eau et la ramène.
	var plante := smoothstep(0.0, 0.16, u)
	var a := lerpf(0.34, -0.62, smoothstep(0.14, 0.66, u)) if u < 0.70 else lerpf(-0.62, 0.34, smoothstep(0.70, 1.0, u))
	var haut := 0.62 * (1.0 - plante) if u < 0.70 else 0.62 * smoothstep(0.66, 0.80, u)
	var mains := MAINS + Vector3(0.03 * force, haut * 0.55 - 0.12 * force, -0.10 * a)
	var perche := Transform3D(Basis(Vector3.BACK, 0.40) * Basis(Vector3.RIGHT, a), mains) * Transform3D(Basis(), Vector3(0, 0.25 * (1.0 - plante if u < 0.7 else smoothstep(0.7, 0.9, u)), 0))
	_gaffe.global_transform = corps().global_transform * perche
	if prises:
		prises.pencher(0.10 + 0.30 * force, -0.22 - 0.16 * force)
		var axe := perche.basis.y.normalized()
		prises.tenir("Right", mains, Vector3(-0.75, 0.25, -0.55), Vector3(-0.55, 0.0, 0.85), Vector3(0.85, -0.4, 0.45))
		prises.tenir("Left", mains + axe * 0.40, Vector3(0.80, 0.15, -0.55), Vector3(0.50, 0.0, 0.85), Vector3(-0.55, -0.75, 0.1))
	dessous.lanterne.eclairer_d_ici()
	if _lac:
		_lac.eau.set_shader_parameter("barque", Vector4(ou.x, ou.z, clampf(_v / 1.4, 0.0, 1.0), atan2(vers.z, vers.x)))


## Trois plans, tous au ras de l'eau : on la voit venir, on la voit passer sous la voûte, on arrive avec elle.
func _filmer(neuf: bool) -> void:
	var r: Transform3D = dessous.repere_de("chambre")
	var u := _s / _long
	var k := 0 if u < PLANS[0] else (1 if u < PLANS[1] else 2)
	neuf = neuf or k != _plan
	_plan = k
	var b := _barque.global_position
	var vers := _vers(_s)
	var droite := vers.cross(Vector3.UP)
	match k:
		0:
			var la := _ou(_long * PLANS[0] + 2.0)
			var v := _vers(_long * PLANS[0])
			oeil.global_position = la + v.cross(Vector3.UP) * (-1.7 if aller else -3.2) + Vector3(0, 0.52, 0)
			oeil.fov = lerpf(40.0, 52.0, u / PLANS[0])
			oeil.look_at(b + Vector3(0, 1.25, 0))
		1:
			var part: float = (u - PLANS[0]) / (PLANS[1] - PLANS[0])
			# De côté, bien bas : le roi est tout petit, la chambre ne l'est pas.
			var cote := r.basis.z * (8.5 if soleil else -8.0)
			oeil.global_position = b + cote - r.basis.x * lerpf(2.5, -1.0, part) + Vector3(0, 0.45, 0)
			oeil.fov = 74.0
			oeil.look_at(b + Vector3(0, 6.6, 0) + r.basis.x * (5.0 if soleil else 0.0))
		2:
			var ou := b - vers * 4.1 - droite * 1.25 + Vector3(0, 1.75, 0)
			oeil.global_position = ou if neuf else oeil.global_position.lerp(ou, 0.12)
			oeil.fov = 56.0
			oeil.look_at(b + vers * 5.0 + Vector3(0, 1.15, 0))


func ranger() -> void:
	if _lac:
		_lac.eau.set_shader_parameter("barque", Vector4(0, -1000, 0, 0))
	super()
