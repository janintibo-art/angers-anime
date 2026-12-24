extends "res://scripts/jeu_des_fonds.gd"
## Le fil de Blondine : trente mètres de câble, quarante-deux de vide, et la soupe d'Edmond sur la couronne. Le roi avance tout
## seul ; on le penche à gauche, on le penche à droite, et l'on arrive avec ce qu'il reste de soupe. S'il tombe, il dit
## « plouf », et la fois d'après le fil est un peu plus gentil. L'image, elle, ne penche jamais.

## Les deux bouts du câble, dans le repère de la chambre (outils/blender/ardoisieres.py).
const D_ICI := Vector3(14.45, 0.645, -3.9)
const LA_BAS := Vector3(45.0, 0.645, -2.25)
const ALLURE := 1.32
## Au-delà, il tombe.
const TROP := 0.60
const POIDS := 1.05
const NERF := 2.2
const FROTTE := 0.75
## Ce que le vent et les genoux ajoutent.
const TREMBLE := 0.42
const PERCHE := Vector3(0, 1.06, -0.36)
const GRAVITE := 9.8
## En tombant, il passe au large du quai et du pilier : de quelle distance, le long du câble, à chaque bout.
const LARGE := Vector2(7.0, 3.5)
## La caméra le suit de si loin ; au retour, la cabane d'Edmond est juste derrière lui, et elle commence plus près.
const RECUL := 3.7

## Il porte la soupe à Edmond ; sinon, il rentre, et personne ne mange.
var aller := true
## Combien de fois il est déjà tombé.
var aide := 0
var soupe := 100.0
var _s := 0.0
var _long := 0.0
var _a := 0.0                   # de combien il penche, en radians ; vers la droite, c'est plus
var _w := 0.0
var _semence := 0.0
var _marmite: Node3D
var _balancier: Node3D
var _gouttes := []
var _compte: Label
var _pas := 0.0
var _chute := -1.0
var _tombe := Vector3.ZERO
var _dans_l_eau := false
var _clapote := 0.0
var _pousse := 0.0
var _lueur: OmniLight3D


func batir() -> void:
	oeil.far = 220.0
	_long = D_ICI.distance_to(LA_BAS)
	_semence = randf() * 100.0
	_balancier = poser("balancier")
	# De quoi le détacher du noir ; les murs, eux, ne la voient pas.
	_lueur = OmniLight3D.new()
	_lueur.light_color = Color(1.0, 0.90, 0.78)
	_lueur.light_energy = 1.5
	_lueur.omni_range = 7.0
	_lueur.shadow_enabled = false
	_lueur.light_cull_mask = 0xFFFFF & ~Morceaux.COUCHE
	piece.add_child(_lueur)
	_decor.append(_lueur)
	if aller:
		_marmite = poser("marmite")
		_marmite.scale = Vector3.ONE * 1.15
		var cadre := HBoxContainer.new()
		cadre.add_theme_constant_override("separation", 10)
		var m := Marmite.new()
		m.custom_minimum_size = Vector2(60, 48)
		m.jeu = self
		cadre.add_child(m)
		_compte = Label.new()
		Apparence.sur_l_image(_compte, 34)
		cadre.add_child(_compte)
		cadre.position = Vector2(34.0 + Tactile.marges().x, 24.0)
		add_child(cadre)
	if Tactile.actif():
		for sens in [-1.0, 1.0]:
			var f := Nacelle.Fleche.new()
			f.sens = sens
			f.jeu = self
			f.anchor_left = 0.0 if sens < 0.0 else 1.0
			f.anchor_right = f.anchor_left
			f.anchor_top = 1.0
			f.anchor_bottom = 1.0
			f.position = Vector2(76.0 + Tactile.marges().x if sens < 0.0 else -76.0 - Tactile.marges().y, -150.0)
			add_child(f)


const Nacelle := preload("res://scripts/nacelle.gd")


func commencer() -> void:
	consigne("Q et D, ou les flèches : se pencher du côté où l'on ne tombe pas", "Appuyez à gauche ou à droite pour garder l'équilibre")
	emmener_le_roi("marche")
	_placer(0.0)
	_cadrer(1.0)


func _bout(s: float) -> Vector3:
	var u := clampf(s / _long, 0.0, 1.0)
	return dessous.repere_de("chambre") * ((D_ICI if aller else LA_BAS).lerp(LA_BAS if aller else D_ICI, u))


func _vers() -> Vector3:
	var v := _bout(_long) - _bout(0.0)
	v.y = 0.0
	return v.normalized()


func jouer(delta: float) -> void:
	if _chute >= 0.0:
		_tomber(delta)
		return
	_s += ALLURE * smoothstep(0.0, 1.2, temps) * delta
	var gentil := pow(0.80, aide) * (1.0 if aller else 0.75)
	var vent := sin(temps * 0.83 + _semence) * 0.6 + sin(temps * 1.71 + _semence * 1.7) * 0.4 + 0.5 * sin(temps * 0.31 + _semence * 0.6)
	var p := penche()
	# Aux deux bouts, il a encore un pied sur quelque chose : on n'y tombe pas.
	var vide := smoothstep(0.4, 2.0, _s) * (1.0 - smoothstep(_long - 2.0, _long - 0.8, _s))
	_w += ((POIDS * gentil * _a + TREMBLE * gentil * vent + NERF * p) * vide - (FROTTE + 4.0 * (1.0 - vide)) * _w - 5.0 * (1.0 - vide) * _a) * delta
	_a += _w * delta
	_pousse += delta * absf(p)
	if _pousse > 1.6 and _consigne.text != "":
		consigne("", "")
	if aller:
		_renverser(delta)
	# Un pas, et le câble le dit à l'autre bout.
	_pas -= delta
	if _pas <= 0.0:
		_pas = 1.05
		Sons.jouer("fil", -9.0, randf_range(0.92, 1.08))
	if absf(_a) > TROP:
		_chute = 0.0
		consigne("", "")
		var droite := _vers().cross(Vector3.UP)
		var la := clampf(_s + 1.5, LARGE.x if aller else LARGE.y, _long - (LARGE.y if aller else LARGE.x))
		_tombe = _vers() * (la - _s) / 2.9 + droite * signf(_a) * 1.25 + Vector3(0, 0.6, 0)
		Perso.expression(corps(), "surprise")
		Sons.jouer("plongeon", -3.0)
	elif _s >= _long:
		finir(roundi(soupe) if aller else 100)
		return
	_placer(delta)
	_cadrer(1.0 - exp(-4.0 * delta))


## Plus il penche, plus elle déborde.
func _renverser(delta: float) -> void:
	var fuite := maxf(absf(_a) - 0.09, 0.0) * 30.0 + maxf(absf(_w) - 0.35, 0.0) * 7.0
	soupe = maxf(soupe - fuite * delta, 0.0)
	_compte.text = "%d %%" % roundi(soupe)
	_clapote -= delta
	if fuite > 2.2 and soupe > 0.5 and _clapote <= 0.0:
		_clapote = randf_range(0.35, 0.6)
		Sons.jouer("soupe", -6.0, randf_range(0.9, 1.15))
		for k in 5:
			_goutte()


func _goutte() -> void:
	var g := MeshInstance3D.new()
	var b := SphereMesh.new()
	b.radius = randf_range(0.012, 0.026)
	b.height = b.radius * 2.4
	b.radial_segments = 6
	b.rings = 4
	g.mesh = b
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color("f0b04a")
	g.material_override = m
	piece.add_child(g)
	_decor.append(g)
	g.global_position = _marmite.global_position + Vector3(0, 0.17, 0) + _vers().cross(Vector3.UP) * signf(_a) * 0.15
	_gouttes.append([g, _vers().cross(Vector3.UP) * signf(_a) * randf_range(0.3, 1.0) + Vector3(randf_range(-0.3, 0.3), randf_range(0.6, 1.5), randf_range(-0.3, 0.3)), 0.0])


func _couler(delta: float) -> void:
	for g: Array in _gouttes.duplicate():
		g[1] += Vector3(0, -GRAVITE, 0) * delta
		g[2] += delta
		(g[0] as Node3D).global_position += (g[1] as Vector3) * delta
		if g[2] > 1.6:
			(g[0] as Node3D).queue_free()
			_gouttes.erase(g)


func _placer(delta: float) -> void:
	var ici := _bout(_s)
	var vers := _vers()
	# Le câble ploie sous un roi, et davantage au milieu.
	ici.y -= 0.16 * sin(PI * clampf(_s / _long, 0.0, 1.0)) + 0.012 * sin(temps * 6.0)
	poser_le_roi(Transform3D(Basis(Vector3.UP, atan2(-vers.x, -vers.z)) * Basis(Vector3.FORWARD, _a), ici))
	Perso.animer(corps(), ALLURE * smoothstep(0.0, 1.2, temps))
	_tenir_la_perche()
	_couler(delta)


## La perche contre lui, en travers ; elle penche moins que lui, c'est même à cela qu'elle sert.
func _tenir_la_perche() -> void:
	var c := corps().global_transform
	_balancier.global_transform = c * Transform3D(Basis(Vector3.FORWARD, -_a * 0.55), PERCHE)
	if prises:
		for m in [-1.0, 1.0]:
			var ou := c.affine_inverse() * (_balancier.global_transform * Vector3(0.27 * m, 0.0, 0.0))
			prises.tenir("Left" if m < 0.0 else "Right", ou, Vector3(0.10 * m, 0.25, -1.0), Vector3(-0.1 * m, -1.0, -0.2), Vector3(0.7 * m, -0.7, 0.2))
	if _marmite and _chute < 0.0:
		var tete: Vector3 = c * (prises.mains.tete() if prises and prises.mains else Vector3(0, 1.62, 0))
		_marmite.global_transform = Transform3D(c.basis.orthonormalized().scaled(Vector3.ONE * 1.15), tete + c.basis.y * 0.285)


## Derrière lui, un peu au-dessus et de côté : le câble file devant, la lumière d'Edmond est au bout.
func _cadrer(vite: float) -> void:
	var vers := _vers()
	var droite := vers.cross(Vector3.UP)
	var ici := _bout(_s)
	var ou := ici - vers * (RECUL if aller else minf(RECUL, 1.5 + 0.9 * _s)) + droite * 0.95 + Vector3(0, 2.35, 0)
	oeil.global_position = ou if vite >= 1.0 else oeil.global_position.lerp(ou, vite)
	_lueur.global_position = ici - vers * 1.4 - droite * 1.5 + Vector3(0, 3.0, 0)
	oeil.fov = 60.0
	oeil.look_at(ici + vers * 3.4 + Vector3(0, 0.55, 0))


# --- Et si je tombe ? -----------------------------------------------------------------------------------------------------

## L'oeil reste là-haut, juste au-dessus du câble : on le voit rapetisser, puis le rond dans l'eau, puis plus rien. On ne
## tombe pas avec lui.
func _tomber(delta: float) -> void:
	_chute += delta
	var lac: Node3D = dessous.morceaux.lac("s_chambre")
	var eau: float = lac.niveau if lac else -INF
	if _dans_l_eau:
		if _chute > 1.9:
			finir(-1)
		return
	_tombe.y -= GRAVITE * delta
	var p := corps().global_position + _tombe * delta
	var c := corps().global_transform
	c.origin = p
	c.basis = c.basis * Basis(Vector3.RIGHT, -delta * 0.8)
	poser_le_roi(c)
	if prises:
		Perso.tenir(corps(), "moulinets", 0.15)
		prises.queue_free()
		prises = null
	_balancier.global_position += (_tombe * 0.8 + Vector3(0, 0.6, 0)) * delta
	_balancier.rotate_object_local(Vector3.UP, delta * 2.2)
	if _marmite:
		_marmite.global_position += (_tombe + Vector3(0, 0.9, 0)) * delta
		_marmite.rotate_object_local(Vector3.RIGHT, delta * 5.0)
	_couler(delta)
	var dehors := _bout(_s) - _vers() * 0.9 - _vers().cross(Vector3.UP) * signf(_a) * 1.1 + Vector3(0, 2.9, 0)
	var la := oeil.global_position.lerp(dehors, 1.0 - exp(-4.5 * delta))
	var vise := Transform3D(Basis(), la).looking_at(p + Vector3(0, 0.8, 0), _vers())
	oeil.global_transform = Transform3D(oeil.global_transform.interpolate_with(vise, 1.0 - exp(-9.0 * delta)).basis, la)
	oeil.fov = move_toward(oeil.fov, 30.0, delta * 12.0)
	_lueur.global_position = p + Vector3(0, 2.6, 0)
	if p.y < eau - 0.4:
		_dans_l_eau = true
		_chute = 0.0
		corps().visible = false
		_balancier.visible = false
		if _marmite:
			_marmite.visible = false
		lac.eclabousser(Vector3(p.x, eau, p.z), 1.0)
		Sons.jouer("plouf", 0.0)


func ranger() -> void:
	corps().visible = true
	super()


## La soupe qu'il reste, en deux coups de pinceau.
class Marmite extends Control:
	var jeu: CanvasLayer

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _process(_delta: float) -> void:
		queue_redraw()

	func _draw() -> void:
		var encre := Color("2a2040")
		var u: float = jeu.soupe / 100.0
		var corps := PackedVector2Array()
		for k in 13:
			var a := PI * k / 12.0
			corps.append(Vector2(30.0 + 22.0 * cos(a), 16.0 + 27.0 * pow(sin(a), 0.7)))
		draw_colored_polygon(corps, encre)
		draw_circle(Vector2(7, 20), 5.0, encre)
		draw_circle(Vector2(53, 20), 5.0, encre)
		var dedans := PackedVector2Array()
		for k in 13:
			var a := PI * k / 12.0
			dedans.append(Vector2(30.0 + 18.0 * cos(a), 18.0 + 22.0 * pow(sin(a), 0.7)))
		draw_colored_polygon(dedans, Color("6a3a34"))
		if u > 0.02:
			var haut := lerpf(39.0, 18.0, u)
			var soupe := PackedVector2Array()
			for q in dedans:
				soupe.append(Vector2(q.x, maxf(q.y, haut)))
			draw_colored_polygon(soupe, Color("f0b04a"))
		draw_rect(Rect2(5, 11, 50, 7), Color("d8503e"))
		draw_rect(Rect2(5, 11, 50, 7), encre, false, 2.5)
