extends Node3D
## Les passants du dessous. De temps en temps, un rat pressé, ou trois, filent au ras du mur, loin devant la lanterne, et
## rentrent chez eux par un trou que l'on n'avait pas vu. Personne ne les attrape.

const Objets := preload("res://scripts/objets_dessous.gd")
const Sons := preload("res://scripts/sons.gd")
const Repliques := preload("res://scripts/repliques.gd")
## Où ils courent, à combien de mètres du milieu, selon la galerie.
const COTE := {"collecteur": 1.38, "mousse": 1.28, "cuvelage": 1.30, "vigneron": 1.15, "technique": 1.18, "schiste": 1.02, "tuffeau": 0.98, "ovoide": 0.95, "romaine": 1.02}
const ATTENTE := Vector2(16.0, 38.0)
const ALLURE := 3.4

var dessous: Node3D
var _dans := 9.0
var _bandes := []              # [noeud, galerie, s, sens, côté, reste à courir, âge]


func preparer(p_dessous: Node3D) -> void:
	dessous = p_dessous


func vider() -> void:
	for b in _bandes:
		(b[0] as Node3D).queue_free()
	_bandes.clear()


func suivre(delta: float, calme: bool) -> void:
	for b in _bandes:
		_courir(b, delta)
	_bandes = _bandes.filter(func(b: Array) -> bool:
		if float(b[5]) > 0.0:
			return true
		(b[0] as Node3D).queue_free()
		return false)
	var p: Dictionary = dessous.place
	if calme or p.is_empty() or p["sorte"] != "galerie":
		return
	_dans -= delta
	if _dans > 0.0:
		return
	_dans = randf_range(ATTENTE.x, ATTENTE.y)
	var long: float = dessous.longueur(p["nom"])
	var sorte := String(dessous.plan()["galeries"][p["nom"]]["sorte"])
	# Devant lui, là où sa lanterne n'éclaire presque plus.
	var axe: Vector3 = dessous.au_long(p["nom"], p["s"])[1]
	var face := -(dessous.joueur.get("corps_visuel") as Node3D).global_basis.z
	var sens := 1.0 if axe.dot(face) >= 0.0 else -1.0
	var s: float = p["s"] + sens * randf_range(7.5, 10.0)
	if s < 5.0 or s > long - 5.0 or not COTE.has(sorte):
		_dans = 4.0
		return
	var cote := float(COTE[sorte]) * (1.0 if randf() < 0.5 else -1.0)
	var nb := 1 if randf() < 0.65 else 3
	for k in nb:
		lacher(p["nom"], s + sens * 0.55 * k, sens, cote, randf_range(6.0, 9.0))
	Sons.jouer_ici("rats", dessous.au_long(p["nom"], s)[0], -6.0, 4.0)
	if randf() < 0.3 and not dessous.histoire.bandeau.modulate.a > 0.05:
		dessous.histoire.annoncer(Repliques.tirer("dessous/rat", dessous.communs("rat"), true), 4.0)


func lacher(galerie: String, s: float, sens: float, cote: float, loin: float) -> void:
	var n := Node3D.new()
	add_child(n)
	for k in 2:
		n.add_child(Objets.objet("rat_galop_%d" % (k + 1)))
	n.get_child(1).visible = false
	_bandes.append([n, galerie, s, sens, cote, loin, randf()])
	_courir(_bandes[-1], 0.0)


func _courir(b: Array, delta: float) -> void:
	var n: Node3D = b[0]
	var pas := ALLURE * delta
	b[2] += b[3] * pas
	b[5] -= pas
	b[6] += delta
	var q: Array = dessous.au_long(b[1], b[2])
	var axe: Vector3 = q[1] * float(b[3])
	var droite: Vector3 = (q[1] as Vector3).cross(Vector3.UP).normalized()
	# Au bout, il tourne court et disparaît dans le mur.
	var fin := clampf(1.0 - float(b[5]) / 0.45, 0.0, 1.0)
	var mur := signf(b[4])
	n.position = q[0] + droite * (float(b[4]) + mur * 0.40 * fin)
	n.rotation.y = lerp_angle(atan2(-axe.x, -axe.z), atan2(-droite.x * mur, -droite.z * mur), fin * 0.8)
	n.scale = Vector3.ONE * (1.0 - 0.75 * fin * fin)
	var pose := int(fposmod(float(b[6]) * 7.5, 2.0))
	n.position.y += 0.02 * absf(sin(float(b[6]) * 23.0))
	(n.get_child(0) as Node3D).visible = pose == 0
	(n.get_child(1) as Node3D).visible = pose == 1
