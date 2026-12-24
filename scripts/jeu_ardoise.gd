extends "res://scripts/jeu_des_fonds.gd"
## Fendre l'ardoise, à la manière de Séraphin : toujours par le milieu. Cinq coups de maillet ; chaque fois que le ciseau est au
## milieu, tout ce qui est debout se fend en deux. À côté, c'est du gravier. D'une allée de jardin à trente-deux ardoises.

const COUPS := 5
## Où le roi s'accroupit, dans le repère de la chambre, et vers où il regarde ; le bloc est devant lui.
const PLACE := Vector3(7.15, 0.0, 10.55)
const DEVANT := 0.50
const BLOC := Vector2(0.30, 0.44)          # sa largeur et sa hauteur
const EPAIS := 0.12
const FEUILLES := 32
## Jusqu'où va le ciseau, de chaque côté du milieu, et ce qu'on lui pardonne, coup après coup (1 : tout le bloc).
const COURSE := 0.13
const PARDON := [0.40, 0.33, 0.27, 0.22, 0.18]
const ALLURE := [0.42, 0.50, 0.58, 0.66, 0.74]
## La lanterne, posée par terre à sa gauche : dans sa main, elle cacherait le bloc.
const LANTERNE := Vector3(-0.72, 0.455, -0.55)
## Séraphin regarde faire, un peu en arrière.
const TEMOIN := [Vector3(8.35, 0.0, 11.75), Vector3(-1.0, 0, -0.9)]

## Ce que les ratés d'avant ont appris au roi : un peu plus de pardon.
var aide := 0
var fendues := 1
var _coup := 0
var _bloc: Node3D
var _feuilles: MultiMesh
var _ouvert := 0.0              # de combien l'éventail est ouvert, coup après coup
var _ouvre := 0.0
var _groupes := 1
var _u := 0.0                   # le ciseau : -1 à gauche, 1 à droite
var _phase := 0.0
var _ciseau: Node3D
var _maillet: Node3D
var _frappe := -1.0             # depuis quand le maillet est parti
var _bien := false
var _vise := 0.0
var _gravier := []              # [noeud, vitesse]
var _regle: Regle
var _compte: Label
var _temoin: Node3D
var _temoin_avant := Transform3D()
var _fin := -1.0


func batir() -> void:
	oeil.far = 200.0
	var r: Transform3D = dessous.repere_de("chambre")
	_bloc = Node3D.new()
	_bloc.name = "Bloc"
	piece.add_child(_bloc)
	_decor.append(_bloc)
	_bloc.global_transform = r * Transform3D(Basis(Vector3.UP, PI * 0.5), PLACE) * Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(0, 0, -DEVANT))
	_feuilles = MultiMesh.new()
	_feuilles.transform_format = MultiMesh.TRANSFORM_3D
	_feuilles.use_colors = false
	_feuilles.mesh = Objets.maille("ardoise")
	_feuilles.instance_count = FEUILLES
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = _feuilles
	mi.material_override = Objets.matiere()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_bloc.add_child(mi)
	_ciseau = poser("ciseau")
	_maillet = poser("maillet")
	_regle = Regle.new()
	_regle.jeu = self
	_regle.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	add_child(_regle)
	_compte = Label.new()
	Apparence.sur_l_image(_compte, 44)
	_compte.position = Vector2(40.0 + Tactile.marges().x, 26.0)
	add_child(_compte)
	var g: Dictionary = dessous.fonds.cour.gens.get("seraphin", {})
	if not g.is_empty():
		_temoin = g["noeud"]
		_temoin_avant = _temoin.global_transform
		_temoin.global_transform = dessous.fonds.cour.dans("chambre", TEMOIN[0], TEMOIN[1])


func commencer() -> void:
	consigne("E ou clic : frapper quand le ciseau est au milieu", "Touchez l'écran quand le ciseau est au milieu")
	emmener_le_roi("accroupi")
	var l := poser("lanterne")
	l.global_transform = dessous.repere_de("chambre") * Transform3D(Basis(Vector3.UP, PI * 0.5), PLACE) * Transform3D(Basis(), LANTERNE)
	dessous.lanterne.confier(l, Vector3(0, dessous.lanterne.FLAMME, 0))
	_compter()
	_etaler()
	_placer()
	_cadrer(1.0)


func _compter() -> void:
	_compte.text = "%d ardoise%s" % [fendues, "s" if fendues > 1 else ""]


## Trente-deux feuilles debout, serrées en autant de paquets qu'il y a eu de bons coups, et ouvertes comme un jeu de cartes.
func _etaler() -> void:
	var ouvert := 0.62 * _ouvert
	var par := FEUILLES / _groupes
	for k in FEUILLES:
		var dedans := (float(k) + 0.5) / FEUILLES - 0.5
		var q := (float(k / par) + 0.5) / _groupes - 0.5
		var a := q * ouvert * 2.0
		var x := dedans * EPAIS + q * 0.10 * _ouvert
		_feuilles.set_instance_transform(k, Transform3D(Basis(Vector3.RIGHT, a) * Basis.from_scale(Vector3(BLOC.x / 0.22, BLOC.y / 0.32, 0.72)), Vector3(0, 0, x)))


func appuye() -> void:
	if _frappe >= 0.0 or _fin >= 0.0 or temps < 0.5:
		return
	_frappe = 0.0
	_vise = _u
	_bien = absf(_u) <= PARDON[_coup] + 0.09 * aide
	_regle.juger(_bien)


func jouer(delta: float) -> void:
	if _fin >= 0.0:
		_fin += delta
		if _fin > 1.1:
			finir(fendues)
	elif _frappe >= 0.0:
		var avant := _frappe
		_frappe += delta
		if avant < 0.20 and _frappe >= 0.20:
			_fendre()
		if _frappe > 0.95:
			_frappe = -1.0
			_coup += 1
			_phase = PI * 0.5 * (1.0 if _coup % 2 == 0 else -1.0)
			if _coup >= COUPS:
				_fin = 0.0
				consigne("", "")
			elif _coup == 2:
				consigne("", "")
	else:
		_phase += delta * TAU * ALLURE[_coup]
		_u = sin(_phase)
	_ouvert = lerpf(_ouvert, _ouvre, 1.0 - exp(-9.0 * delta))
	_etaler()
	_placer()
	_cadrer(1.0 - exp(-2.5 * delta))
	for g: Array in _gravier.duplicate():
		g[1] += Vector3(0, -9.8, 0) * delta
		var n: Node3D = g[0]
		n.global_position += (g[1] as Vector3) * delta
		n.rotate_x(delta * 9.0)
		if n.global_position.y < _bloc.global_position.y + 0.02:
			n.global_position.y = _bloc.global_position.y + 0.02
			_gravier.erase(g)


func _fendre() -> void:
	if _bien:
		fendues *= 2
		_groupes = fendues
		_ouvre = 0.30 + 0.70 * float(_coup + 1) / COUPS
		_ouvert *= 0.6
		Sons.jouer("ardoise_fendue", -2.0, 0.92 + 0.07 * _coup)
	else:
		Sons.jouer("ardoise_cassee", -3.0, randf_range(0.92, 1.08))
		var haut := _bloc.global_transform * Vector3(0, BLOC.y, -_vise * COURSE)
		for k in 9:
			var n := poser("ardoise")
			n.scale = Vector3(randf_range(0.10, 0.24), randf_range(0.08, 0.20), 2.0)
			n.global_position = haut
			n.rotation = Vector3(randf() * TAU, randf() * TAU, 0)
			_gravier.append([n, Vector3(randf_range(-1.2, 1.2), randf_range(1.0, 2.4), randf_range(-1.2, 1.2))])
	_compter()
	_compte.pivot_offset = _compte.size * 0.5
	_compte.scale = Vector2.ONE * (1.4 if _bien else 0.9)
	_compte.create_tween().tween_property(_compte, "scale", Vector2.ONE, 0.25)


## Le ciseau va et vient au-dessus de la tranche, la main gauche autour ; la droite lève le maillet, et l'abat.
func _placer() -> void:
	var r: Transform3D = dessous.repere_de("chambre")
	poser_le_roi(r * Transform3D(Basis(Vector3.UP, PI * 0.5), PLACE))
	var enfonce := smoothstep(0.17, 0.22, _frappe) * (1.0 - smoothstep(0.55, 0.85, _frappe)) if _frappe >= 0.0 else 0.0
	# On le voit de face : sa droite est notre gauche.
	var pointe := Vector3(-(_vise if _frappe >= 0.0 else _u) * COURSE, BLOC.y + 0.025 - 0.055 * enfonce, -DEVANT)
	var ici := corps().global_transform
	_ciseau.global_transform = ici * Transform3D(Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.RIGHT, 0.10), pointe)
	# Le maillet : en l'air sur le côté, puis sur la tête du ciseau.
	var tete := pointe + Vector3(0, 0.33, 0)
	var haut := smoothstep(0.0, 0.10, _frappe) - smoothstep(0.12, 0.20, _frappe) if _frappe >= 0.0 else 0.0
	var pose := smoothstep(0.10, 0.20, _frappe) * (1.0 - smoothstep(0.35, 0.80, _frappe)) if _frappe >= 0.0 else 0.0
	var a := lerpf(-0.55, 0.0, pose) - 0.75 * haut
	var main := Vector3(0.30, 0.66, -0.36).lerp(tete + Vector3(0.05, 0.03, 0.27), pose) + Vector3(0.0, 0.16, 0.03) * haut
	_maillet.global_transform = ici * Transform3D(Basis(Vector3.RIGHT, -PI * 0.5 - a), main)
	if prises:
		prises.pencher(0.10 + 0.10 * pose)
		prises.tenir("Left", _vers_le_roi(_ciseau, Vector3(0, 0.235, 0)), Vector3(0.75, 0.05, -0.65), Vector3(0.45, -0.1, 0.75), Vector3(-0.8, -0.5, 0.1))
		prises.tenir("Right", _vers_le_roi(_maillet, Vector3(0, 0.05, 0)), Vector3(-0.55, 0.30, -0.75), Vector3(-0.75, 0.1, 0.5), Vector3(0.85, -0.55, 0.15))


func _vers_le_roi(n: Node3D, ou: Vector3) -> Vector3:
	return corps().global_transform.affine_inverse() * (n.global_transform * ou)


## En face de lui, un peu de côté : le bloc au premier plan, le roi derrière, et derrière le roi, cent mètres de vide.
func _cadrer(vite: float) -> void:
	var b := _bloc.global_position
	var ici := corps().global_transform
	var pres := 1.0 - 0.06 * _coup
	var ou := b + ici.basis * Vector3(-0.42, 0.98, -1.55 * (0.55 + 0.45 * pres))
	var vers := b + Vector3(0, 0.43, 0) + ici.basis * Vector3(0, 0, 0.10)
	oeil.global_position = oeil.global_position.lerp(ou, vite) if vite < 1.0 else ou
	oeil.fov = 55.0
	oeil.look_at(vers)


func ranger() -> void:
	if is_instance_valid(_temoin):
		_temoin.global_transform = _temoin_avant
	super()


## La tranche du bloc, vue de tout près : c'est là que l'on vise.
class Regle extends Control:
	const LARGE := 460.0
	var jeu: CanvasLayer
	var _juge := 0.0
	var _bon := false

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		position.y -= 118.0

	func juger(bon: bool) -> void:
		_juge = 1.0
		_bon = bon

	func _process(delta: float) -> void:
		_juge = maxf(_juge - delta * 1.5, 0.0)
		queue_redraw()

	func _draw() -> void:
		if jeu._fin >= 0.0:
			return
		var encre := Color("20283a")
		var r := Rect2(-LARGE * 0.5, -23.0, LARGE, 46.0)
		draw_rect(r.grow(7.0), Color(encre, 0.85))
		var n := 16
		for k in n:
			var c := Color("5a6e94").lerp(Color("7f93b8"), fposmod(sin(k * 12.7) * 43.7, 1.0))
			draw_rect(Rect2(r.position + Vector2(LARGE * k / n, 0), Vector2(LARGE / n - 1.5, r.size.y)), c)
		# Le milieu : ce que le bloc accepte, un peu plus clair, sans trait. C'est l'oeil qui fait le reste.
		var p: float = (PARDON[mini(jeu._coup, COUPS - 1)] + 0.09 * jeu.aide) * LARGE * 0.5
		draw_rect(Rect2(-p, r.position.y, 2.0 * p, r.size.y), Color(1.0, 0.95, 0.72, 0.20))
		draw_line(Vector2(0, r.position.y - 7.0), Vector2(0, r.position.y + 6.0), Color(1, 0.97, 0.86, 0.9), 3.0)
		draw_line(Vector2(0, r.end.y - 6.0), Vector2(0, r.end.y + 7.0), Color(1, 0.97, 0.86, 0.9), 3.0)
		var x: float = (jeu._vise if jeu._frappe >= 0.0 else jeu._u) * LARGE * 0.5
		var bas := r.position.y + (12.0 if jeu._frappe > 0.18 else -4.0)
		var acier := PackedVector2Array([Vector2(x - 4, bas), Vector2(x + 4, bas), Vector2(x + 9, bas - 34), Vector2(x + 9, bas - 62), Vector2(x - 9, bas - 62), Vector2(x - 9, bas - 34)])
		draw_colored_polygon(acier, Color("e4e9f2"))
		acier.append(acier[0])
		draw_polyline(acier, encre, 3.0, true)
		if _juge > 0.0:
			var c := Color(1.0, 0.92, 0.55, _juge) if _bon else Color(0.95, 0.38, 0.32, _juge)
			for m in [-1.0, 1.0]:
				draw_line(Vector2(x + 16.0 * m, bas - 6.0), Vector2(x + (28.0 + 26.0 * (1.0 - _juge)) * m, bas - 26.0), c, 5.0, true)
				draw_line(Vector2(x + 18.0 * m, bas + 4.0), Vector2(x + (36.0 + 26.0 * (1.0 - _juge)) * m, bas + 2.0), c, 5.0, true)
