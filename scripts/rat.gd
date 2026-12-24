extends Node3D
## Un rat de la cour de Grignote Ier : un corps, une tête, deux bras, une queue, cinq objets (outils/blender/objets_dessous.py)
## que l'on bouge ici à la main. Il respire, renifle, suit le roi des yeux, parle avec tout le corps et applaudit.

const Objets := preload("res://scripts/objets_dessous.gd")
const Perso := preload("res://scripts/personnage.gd")
const Sons := preload("res://scripts/sons.gd")
## Le modèle 0 est Sa Majesté, le 7 Bielle, le contrepoids de la draisine. Où s'attachent la tête, l'épaule droite et la queue, et la taille de celle-ci.
const COURTISAN := {"tete": Vector3(0, 0.228, 0), "epaule": Vector3(0.045, 0.19, 0), "queue": Vector3(0, 0.04, -0.06), "long": 1.0, "haut": 0.36}
const MAJESTE := {"tete": Vector3(0, 0.445, 0), "epaule": Vector3(-0.115, 0.35, 0.02), "queue": Vector3(0.1, 0.03, -0.15), "long": 3.0, "haut": 0.78}
## Jusqu'où tourne un cou de rat.
const COU := Vector2(1.25, 0.95)

## « repos », « applaudit », « joue » (l'orchestre) ou « salue ».
var attitude := "repos"
## Ce qu'il regarde ; personne : droit devant lui.
var cible: Node3D
var modele := 1
var nom := ""
## Le battement de l'orchestre, en secondes, et de combien celui-ci est décalé.
var mesure := 0.5
var decale := 0.0
var _m := COURTISAN
var _tete: Node3D
var _machoire: Node3D
var _bras: Array[Node3D] = []
var _queue: Node3D
var _corps: Node3D
var _temps := 0.0
var _regard := Vector2.ZERO
var _reniflera := 1.0
var _renifle := 0.0
var _force := 0.0
var _salut := -1.0


func batir(p_modele: int, p_nom: String) -> void:
	modele = p_modele
	nom = p_nom
	_temps = randf() * 20.0
	_reniflera = randf_range(0.6, 4.0)
	_m = MAJESTE if modele == 0 else COURTISAN
	if modele == 0:
		_corps = _morceau("grignote", self, Vector3.ZERO)
		_tete = _morceau("grignote_tete", self, _m["tete"])
		_machoire = _morceau("grignote_machoire", _tete, Vector3(0, 0, 0.04))
		_bras.append(_morceau("grignote_bras", self, _m["epaule"]))
	else:
		_corps = _morceau("rat_corps_%d" % modele, self, Vector3.ZERO)
		_tete = _morceau("rat_tete_%d" % modele, self, _m["tete"])
		var e: Vector3 = _m["epaule"]
		_bras.append(_morceau("rat_bras_g_%d" % modele, self, e))
		_bras.append(_morceau("rat_bras_d_%d" % modele, self, Vector3(-e.x, e.y, e.z)))
	_queue = _morceau("rat_queue", self, _m["queue"])
	_queue.scale = Vector3.ONE * float(_m["long"])
	set_meta("bulle", _m["haut"])           # la pointe de la bulle va à sa tête, pas à celle d'un homme (dialogue.gd)
	Perso.nommer(self, nom)


func _morceau(objet: String, parent: Node3D, ou: Vector3) -> Node3D:
	var mi := Objets.objet(objet)
	mi.position = ou
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


## À quelle hauteur sont ses yeux, au-dessus de son sol.
func yeux() -> float:
	return (_m["tete"] as Vector3).y + (0.13 if modele == 0 else 0.05)


func saluer() -> void:
	_salut = 0.0


## Sa voix, si c'est lui qu'on entend (sons.gd) : de 0 à 1.
func _voix() -> float:
	return Sons.instance._bouche.x if Sons.instance and Sons.instance._parleur == nom and nom != "" else 0.0


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_temps += delta
	var voix := _voix()
	_force = lerpf(_force, voix, 1.0 - exp(-delta * (22.0 if voix > _force else 7.0)))
	# Les yeux sur quelqu'un, dans les limites d'un cou.
	var vers := Vector2.ZERO
	if is_instance_valid(cible):
		var d := global_basis.inverse() * (cible.global_position - to_global(_m["tete"]))
		vers = Vector2(clampf(atan2(d.x, d.z), -COU.x, COU.x), clampf(atan2(d.y, Vector2(d.x, d.z).length()), -0.6, COU.y))
		if absf(atan2(d.x, d.z)) > 2.4:
			vers = Vector2.ZERO           # il est dans son dos
	_regard = _regard.lerp(vers, 1.0 - exp(-delta * 5.0))
	_reniflera -= delta
	if _reniflera <= 0.0:
		_reniflera = randf_range(2.0, 6.5)
		_renifle = 0.55
	_renifle = maxf(_renifle - delta, 0.0)
	var nez := sin(_temps * 52.0) * 0.035 * float(_renifle > 0.0)
	var hoche := sin(_temps * 8.7) * 0.10 * _force
	var penche := 0.0
	if _salut >= 0.0:
		_salut += delta
		penche = sin(clampf(_salut / 1.3, 0.0, 1.0) * PI) * 0.75
		if _salut > 1.3:
			_salut = -1.0
	_tete.rotation = Vector3(-_regard.y * 0.8 + nez + hoche - _force * 0.16 + penche * 0.4, _regard.x, sin(_temps * 0.7) * 0.05 + _force * sin(_temps * 4.1) * 0.09)
	_corps.scale = Vector3(1.0, 1.0 + 0.012 * sin(_temps * 2.3) + 0.02 * _force, 1.0)
	_queue.rotation.y = sin(_temps * 1.25) * 0.4
	if modele > 0:
		_corps.rotation.x = penche * 0.5
		_corps.rotation.z = 0.06 * _force * sin(_temps * 5.3)
	if _machoire:
		_machoire.rotation.x = 0.62 * clampf(_force * 1.25, 0.0, 1.0)
	_gesticuler()


## Le chef d'orchestre lève la baguette : tous repartent du premier temps.
func reprendre_du_debut() -> void:
	_temps = 0.0


func _gesticuler() -> void:
	match attitude:
		"applaudit":
			var c := 0.5 + 0.5 * sin(_temps * 15.0 + decale)
			for k in _bras.size():
				var m := 1.0 if k == 0 else -1.0
				_bras[k].rotation = Vector3(-0.55, -m * (0.15 + 0.60 * c), 0) if modele > 0 else Vector3(-0.25 - 0.35 * c, 0, 0)
			_corps.position.y = 0.012 * absf(sin(_temps * 7.5 + decale))
			_tete.position.y = (_m["tete"] as Vector3).y + _corps.position.y
		"joue":
			var u := fposmod((_temps + decale) / mesure, 1.0)
			for k in _bras.size():
				var coup := pow(1.0 - fposmod(u + 0.5 * k, 1.0), 3.0)
				_bras[k].rotation = Vector3(0.28 * coup - 0.38, 0, 0)
			_tete.rotation.x += 0.10 * cos(TAU * u)
			_corps.rotation.z = 0.05 * sin(PI * (_temps + decale) / mesure)
		_:
			for k in _bras.size():
				var m := 1.0 if k == 0 else -1.0
				_bras[k].rotation = Vector3(-_force * (0.55 + 0.35 * sin(_temps * 6.0 + 2.0 * k)), -m * 0.2 * _force, 0.03 * sin(_temps * 1.7 + k))
