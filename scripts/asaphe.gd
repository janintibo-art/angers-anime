extends Node3D
## Mémé Asaphe : une trilobite de deux mètres, quatre cent soixante-cinq millions d'années, un châle et des lunettes. Elle
## tricote des six pattes à la fois, sans jamais regarder son ouvrage (outils/blender/objets_fonds.py en fait les morceaux).

const Objets := preload("res://scripts/objets_dessous.gd")
const Perso := preload("res://scripts/personnage.gd")
const Sons := preload("res://scripts/sons.gd")
const COU := Vector3(0, 2.02, 0.10)
const EPAULES := [Vector3(0.62, 1.72, 0.24), Vector3(0.60, 1.50, 0.24), Vector3(0.42, 1.30, 0.24)]

var cible: Node3D
var _nom := ""
var _tete: Node3D
var _bouche: Node3D
var _pattes: Array[Node3D] = []
var _temps := 0.0
var _force := 0.0
var _regard := Vector2.ZERO


func batir(nom: String) -> void:
	_nom = nom
	add_child(_morceau("asaphe_corps", Vector3.ZERO))
	add_child(_morceau("asaphe_tricot", Vector3.ZERO))
	_tete = _morceau("asaphe_tete", COU)
	add_child(_tete)
	_bouche = _morceau("asaphe_bouche", Vector3(0, 0.005, 0.335))
	_tete.add_child(_bouche)
	for e: Vector3 in EPAULES:
		for m in [-1.0, 1.0]:
			var p := _morceau("asaphe_patte_g" if m < 0.0 else "asaphe_patte_d", Vector3(e.x * m, e.y, e.z))
			add_child(p)
			_pattes.append(p)
	Perso.nommer(self, nom)
	var a := Sons.attacher("aiguilles", self, 2.4)
	if a:
		a.volume_db = -8.0
		a.play()


func _morceau(objet: String, ou: Vector3) -> Node3D:
	var mi := Objets.objet(objet)
	mi.position = ou
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


func yeux() -> float:
	return 2.12


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_temps += delta
	var s := Sons.instance
	var voix: float = s._bouche.x if s and s._parleur == _nom else 0.0
	_force = lerpf(_force, voix, 1.0 - exp(-delta * (20.0 if voix > _force else 8.0)))
	var vers := Vector2.ZERO
	if is_instance_valid(cible):
		var d := global_basis.inverse() * (cible.global_position - to_global(COU))
		vers = Vector2(clampf(atan2(d.x, d.z), -0.7, 0.7), clampf(atan2(d.y, Vector2(d.x, d.z).length()), -0.35, 0.2))
	_regard = _regard.lerp(vers, 1.0 - exp(-delta * 2.5))
	_tete.rotation = Vector3(-_regard.y + 0.05 * sin(_temps * 0.8) + 0.05 * _force * sin(_temps * 7.0), _regard.x, 0.04 * sin(_temps * 0.6))
	_bouche.scale = Vector3(1.0 - 0.12 * _force, 1.0 + 1.9 * _force, 1.0)
	for k in _pattes.size():
		var m := -1.0 if k % 2 == 0 else 1.0
		var u := _temps * (5.2 + 0.4 * (k / 2)) + k * 1.3
		_pattes[k].rotation = Vector3(0.16 * sin(u), 0.12 * m * cos(u * 0.5), 0.10 * m * sin(u + 0.7))
