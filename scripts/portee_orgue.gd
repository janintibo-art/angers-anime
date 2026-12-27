extends Control
## La bande de Sœur Octave (quête 6) : la musique d'un vitrail telle qu'on l'écrivait de son temps, et un trait d'or qui la suit.
## Des carrés noirs vers 1170, des losanges blancs vers 1452, des barres aujourd'hui : on reconnaît l'air sans avoir à l'entendre.
## Les notes viennent de la partition elle-même (donnees/airs_orgue.json, écrit par outils/musique/airs_orgue.py).

const DONNEES := "res://donnees/airs_orgue.json"
const AIRS := ["enfance", "rose", "roi"]
const LIN := Color("f3e7c8")
const LIGNES := Color("a8443c")
const ENCRE := Color("2b1f22")
const NUIT := Color("1f1a38")
const NEONS := [Color("ff6fc4"), Color("45e6d4")]
const VOIX := [Color("2b1f22"), Color("6e2430"), Color("2f4a86")]
const MARGE := 18.0

static var _partition := {}

## Où en est la musique, en secondes ; moins que rien : elle se tait, on voit toute la bande.
var position_ := -1.0:
	set(v):
		if v != position_:
			position_ = v
			queue_redraw()
var air := "":
	set(v):
		air = v
		queue_redraw()


static func partition() -> Dictionary:
	if _partition.is_empty():
		_partition = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))
	return _partition


static func duree() -> float:
	return float(partition()["duree"])


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _draw() -> void:
	if air == "":
		return
	var cadre := Rect2(Vector2.ZERO, size)
	if air == "tout":                    # la nuit, les trois à la fois : une seule feuille, et personne ne s'y retrouve
		_fond(cadre, LIN, 0.0)
		for k in 3:
			_une(AIRS[k], cadre, [1.6, -1.1, 0.7][k])
	else:
		_fond(cadre, NUIT if air == "roi" else LIN, 1.0)
		_une(air, cadre, 0.0)
	if position_ >= 0.0 and position_ <= duree():
		var x := _x(position_, cadre)
		for k in 3:
			draw_line(Vector2(x, 5), Vector2(x, size.y - 5), Color(1.0, 0.78, 0.25, [0.16, 0.34, 1.0][k]), [12.0, 6.0, 2.5][k])


func _fond(r: Rect2, teinte: Color, lignes: float) -> void:
	draw_rect(r, teinte)
	draw_rect(r, Color("c9a860"), false, 3.0)
	draw_rect(r.grow(-3.0), Color(0, 0, 0, 0.18), false, 1.0)
	if lignes <= 0.0:
		return
	if air == "roi":                     # la grille d'une machine : un temps, une case
		for k in 49:
			var x := _x(k * duree() / 48.0, r)
			draw_line(Vector2(x, 6), Vector2(x, r.size.y - 6), Color(1, 1, 1, 0.16 if k % 6 == 0 else 0.05), 1.0)
		return
	var combien := 4 if air == "enfance" else 5
	for k in combien:
		var y := _y(_ligne(k), r)
		draw_line(Vector2(MARGE * 0.6, y), Vector2(r.size.x - MARGE * 0.6, y), LIGNES if air == "enfance" else Color(ENCRE, 0.55), 1.6)


## Sur quel degré passe la ligne `k` : quatre lignes au temps des chantres, cinq pour la danse.
func _ligne(k: int) -> float:
	return 1.5 + 2.0 * k if air == "enfance" else 3.0 + 4.0 * k


func _x(t: float, r: Rect2) -> float:
	return MARGE + (r.size.x - 2.0 * MARGE) * t / duree()


func _y(degre: float, r: Rect2) -> float:
	var haut := 9.0 if air == "enfance" else 22.0
	return r.size.y - 14.0 - (r.size.y - 28.0) * degre / haut


## `penche` : de combien la feuille est de travers, quand il y en a trois l'une sur l'autre.
func _une(nom: String, r: Rect2, penche: float) -> void:
	var melee := penche != 0.0
	if melee:
		draw_set_transform(Vector2(0, -penche * 9.0), deg_to_rad(penche), Vector2.ONE)
	for n: Array in partition()[nom]["notes"]:
		var x := _x(n[0], r)
		var large := (r.size.x - 2.0 * MARGE) * float(n[1]) / duree()
		var h := 9.0 if nom == "enfance" else 22.0
		var y := r.size.y - 14.0 - (r.size.y - 28.0) * float(n[2]) / h
		var sonne := not melee and position_ >= float(n[0]) and position_ < float(n[0]) + float(n[1])
		var passee := melee or position_ < 0.0 or position_ >= float(n[0])
		match nom:
			"enfance":
				_carre(Vector2(x, y), large, n, sonne, passee)
			"rose":
				_losange(Vector2(x, y), n, sonne, passee)
			_:
				_barre(Vector2(x, y), large, n, sonne, passee, melee)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _halo(ou: Vector2, rayon: float) -> void:
	draw_circle(ou, rayon * 1.6, Color(1.0, 0.80, 0.25, 0.28))
	draw_circle(ou, rayon * 1.15, Color(1.0, 0.86, 0.40, 0.55))


## Une note carrée, noire ; tenue, elle s'allonge et porte une queue.
func _carre(ou: Vector2, large: float, n: Array, sonne: bool, passee: bool) -> void:
	var c: Color = VOIX[0] if int(n[3]) == 1 else VOIX[1]
	var cote := 11.0
	var l := cote if float(n[1]) < 0.7 else minf(large * 0.55, 46.0)
	if sonne:
		_halo(ou + Vector2(l * 0.5, 0), cote)
	draw_rect(Rect2(ou.x, ou.y - cote * 0.5, l, cote), Color(c, 1.0 if passee else 0.40))
	if float(n[1]) >= 0.7:
		draw_line(Vector2(ou.x + l - 1.0, ou.y), Vector2(ou.x + l - 1.0, ou.y + 19.0), Color(c, 1.0 if passee else 0.40), 2.4)


## Un losange blanc, la pointe en l'air ; les notes vives ont une hampe.
func _losange(ou: Vector2, n: Array, sonne: bool, passee: bool) -> void:
	var c: Color = [VOIX[0], VOIX[2], VOIX[1]][int(n[3])]
	var r := 6.2 if float(n[1]) < 0.7 else 7.6
	var m := ou + Vector2(r, 0)
	if sonne:
		_halo(m, r)
	var p := PackedVector2Array([m + Vector2(0, -r * 1.12), m + Vector2(r * 0.86, 0), m + Vector2(0, r * 1.12), m + Vector2(-r * 0.86, 0)])
	draw_colored_polygon(p, Color(1.0, 0.99, 0.94, 1.0 if passee else 0.55))
	p.append(p[0])
	draw_polyline(p, Color(c, 1.0 if passee else 0.45), 1.9, true)
	if float(n[1]) < 0.5:
		draw_line(m + Vector2(0, -r * 1.12), m + Vector2(0, -r * 1.12 - 11.0), Color(c, 1.0 if passee else 0.45), 1.7)


## Une barre de lumière, comme sur l'écran d'une machine à musique.
func _barre(ou: Vector2, large: float, n: Array, sonne: bool, passee: bool, melee: bool) -> void:
	var c: Color = NEONS[int(n[3])]
	if melee:
		c = c.darkened(0.25)
	var r := Rect2(ou.x, ou.y - 4.0, maxf(large - 3.0, 5.0), 8.0)
	if sonne:
		draw_rect(r.grow(5.0), Color(c, 0.35))
	draw_rect(r, Color(c, 1.0 if passee else 0.36))
	draw_rect(Rect2(r.position, Vector2(r.size.x, 2.0)), Color(1, 1, 1, 0.55 if passee else 0.15))
