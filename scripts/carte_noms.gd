extends Control
## Ce qui s'écrit sur la carte : les noms des lieux et des rues, puis les repères (quêtes, marchands, arrêts…).
## Un nom ne se montre que s'il a la place, du plus important au plus petit ; jamais deux l'un sur l'autre.

const Apparence := preload("res://scripts/apparence.gd")
const PLEIN := preload("res://interface/AlegreyaSans-Bold.ttf")
const FIN := preload("res://interface/AlegreyaSans-Medium.ttf")
const PAPIER := Color("f5ead0")
const EAU := Color("2f6272")
const VERDURE := Color("46602f")
const NUIT := Color("0f1826")
const LUNE := Color("93a4b8")
## Le champ (mètres montrés en hauteur) en dessous duquel chaque sorte de lieu s'écrit, selon son importance.
const SEUILS := {
	"c": [20000.0, 20000.0], "e": [9000.0, 9000.0, 9000.0, 5200.0, 3000.0],
	"q": [9000.0, 9000.0, 8200.0, 6200.0, 4200.0, 3000.0, 1500.0],
	"l": [6000.0, 6000.0, 5200.0, 4200.0, 2300.0, 1500.0, 1000.0],
	"p": [3400.0, 3400.0, 3400.0, 3400.0, 2000.0, 1100.0, 800.0],
}
const SEUILS_RUES := [4300.0, 3600.0, 2200.0, 1100.0, 950.0]

var carte: Control
var lieux := []                  # [nom, x, z, sorte, importance]
var rues := []                   # [nom, x, z, angle, rang, longueur]
## Les repères posés par le jeu : {place, texture, cote, nom, teinte, toujours, …}, le plus important d'abord.
var reperes := []
var choisi := {}
## Le dessous, quand la carte y descend : des lignes (les galeries connues) et des contours (les salles vues), en mètres.
var galeries := []
var salles := []
var ligne := PackedVector3Array()   # une voie ferrée, en pointillés
## Un chemin à suivre, en mètres : le fil d'or.
var chemin := PackedVector3Array()

var _pris: Array[Rect2] = []
var _t := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true


func _process(delta: float) -> void:
	_t += delta
	if not choisi.is_empty() or not chemin.is_empty():
		queue_redraw()


## Un facteur pour que l'écriture garde la même taille sur un grand écran et sur un téléphone.
func _echelle() -> float:
	return clampf(size.y / 720.0, 0.8, 1.6)


func _draw() -> void:
	if carte == null:
		return
	_pris.clear()
	var e := _echelle()
	_tracer_le_dessous(e)
	_tracer_le_chemin(e)
	var poses := _placer_les_reperes(e)
	_ecrire_les_lieux(e)
	_ecrire_les_rues(e)
	for r in poses:
		_dessiner_un_repere(r, e)
	for r in poses:
		if r.has("etiquette"):
			_etiquette(String(r["nom"]), r["etiquette"], e, r == choisi)


func _libre(r: Rect2) -> bool:
	for q in _pris:
		if q.intersects(r):
			return false
	return true


func _dedans(p: Vector2, bord := 60.0) -> bool:
	return p.x > -bord and p.y > -bord and p.x < size.x + bord and p.y < size.y + bord


func _a(x: float, z: float) -> Vector2:
	var p := Vector2(x, z)
	return carte.a_l_ecran(Vector3(x, carte.haut(p), z))


# --- Les noms ---------------------------------------------------------------------------------------------

func _ecrire_les_lieux(e: float) -> void:
	var champ: float = carte.champ
	for l in lieux:
		var sorte: String = l[3]
		var seuils: Array = SEUILS[sorte]
		if champ > float(seuils[mini(int(l[4]), seuils.size() - 1)]):
			continue
		var p := _a(l[1], l[2])
		if not _dedans(p, 0.0):
			continue
		var police: Font = Apparence.TITRE
		var taille := 20
		var encre := Apparence.ENCRE
		match sorte:
			"c":
				taille = int(lerpf(34.0, 21.0, smoothstep(4000.0, 11000.0, champ)))
				encre = Apparence.BORDEAUX
			"q":
				taille = 27 if int(l[4]) < 3 else 22
			"e":
				taille = 24 if int(l[4]) < 3 else 19
				encre = EAU
			"l":
				taille = 19 if int(l[4]) < 4 else 17
			"p":
				police = FIN
				taille = 17
				encre = VERDURE
		_ecrire(l[0], p, int(taille * e), police, encre)


func _ecrire(texte: String, p: Vector2, taille: int, police: Font, encre: Color, angle := 0.0) -> bool:
	var t := police.get_string_size(texte, HORIZONTAL_ALIGNMENT_LEFT, -1, taille)
	var demi := t * 0.5
	var boite := Rect2(p - Vector2(demi.x, taille * 0.5), Vector2(t.x, taille))
	if angle != 0.0:
		var c := absf(cos(angle))
		var s := absf(sin(angle))
		var d := Vector2(demi.x * c + taille * 0.5 * s, demi.x * s + taille * 0.5 * c)
		boite = Rect2(p - d, d * 2.0)
	boite = boite.grow(4.0)
	if not _libre(boite):
		return false
	_pris.append(boite)
	draw_set_transform(p, angle)
	var o := Vector2(-demi.x, taille * 0.32)
	# La nuit, l'encre et le papier échangent leurs places.
	var n: float = carte.nuit
	draw_string_outline(police, o, texte, HORIZONTAL_ALIGNMENT_LEFT, -1, taille, maxi(int(taille * 0.42), 5), Color(PAPIER.lerp(NUIT, n), lerpf(0.82, 0.55, n)))
	draw_string(police, o, texte, HORIZONTAL_ALIGNMENT_LEFT, -1, taille, encre.lerp(LUNE, n))
	draw_set_transform(Vector2.ZERO, 0.0)
	return true


func _ecrire_les_rues(e: float) -> void:
	var champ: float = carte.champ
	if champ > SEUILS_RUES[0]:
		return
	for r in rues:
		var rang := int(r[4])
		if champ > SEUILS_RUES[rang]:
			break
		var p := _a(r[1], r[2])
		if not _dedans(p, 0.0):
			continue
		var a := deg_to_rad(float(r[3]))
		var v := Vector2(cos(a), sin(a)) * float(r[5]) * 0.5
		var g := _a(r[1] - v.x, r[2] - v.y)
		var d := _a(r[1] + v.x, r[2] + v.y)
		var taille := int((17 if rang < 3 else 15) * e)
		var police: Font = PLEIN if rang < 3 else FIN
		var large := police.get_string_size(r[0], HORIZONTAL_ALIGNMENT_LEFT, -1, taille).x
		if g.distance_to(d) < large * 1.02:
			continue
		_ecrire(r[0], p, taille, police, Color("4a3426"), (d - g).angle())


# --- Les repères ------------------------------------------------------------------------------------------

func _pied(r: Dictionary) -> Vector3:
	var p: Vector3 = r["place"]
	return Vector3(p.x, carte.haut(Vector2(p.x, p.z)), p.z)


## Quels repères se montrent, lesquels portent leur nom, et où ; les noms de la carte s'écriront autour. Celui qu'on a
## choisi passe avant tous. Du plus lointain au plus proche, pour les dessiner dans cet ordre.
func _placer_les_reperes(e: float) -> Array:
	var poses := []
	var pris: Array[Rect2] = []
	for r in reperes:
		r.erase("boite")
		r.erase("etiquette")
		var p: Vector2 = carte.a_l_ecran(_pied(r))
		var c := float(r.get("cote", 40.0)) * e
		if (carte.champ > float(r.get("jusque", 1.0e9)) and r != choisi) or not _dedans(p, c):
			continue
		var b := Rect2(p - Vector2(c * 0.5, c), Vector2(c, c))
		var serre := b.grow(-c * 0.22)
		if r != choisi and not bool(r.get("toujours", false)) and pris.any(func(q: Rect2) -> bool: return q.intersects(serre)):
			continue
		pris.append(b.grow(-c * 0.16))
		r["boite"] = b
		poses.append(r)
	# Les noms d'abord là où ils comptent le plus, et jamais l'un sur l'autre.
	poses.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return _rang(x) < _rang(y))
	for r in poses:
		var actif: bool = r == choisi
		if not actif and not (r.get("ecrit", false) and carte.champ < float(r.get("ecrit_sous", 1.0e9))):
			continue
		var b: Rect2 = r["boite"]
		var taille := (20.0 if actif else 17.0) * e
		var l := PLEIN.get_string_size(r["nom"], HORIZONTAL_ALIGNMENT_LEFT, -1, int(taille)).x
		var p := Vector2(clampf(b.get_center().x, l * 0.5 + 8.0, maxf(size.x - l * 0.5 - 8.0, l * 0.5 + 8.0)), b.position.y - (b.size.y * 0.36 + 10.0 * e if actif else 6.0 * e))
		var boite := Rect2(p - Vector2(l * 0.5, taille), Vector2(l, taille * 1.15))
		if actif or _libre(boite):
			_pris.append(boite)
			r["etiquette"] = p
	_pris.append_array(pris)
	poses.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return x["boite"].end.y < y["boite"].end.y)
	return poses


## Pour les noms : le choisi, puis le plus près du milieu.
func _rang(r: Dictionary) -> float:
	return -1.0 if r == choisi else (r["boite"] as Rect2).get_center().distance_to(size * 0.5)


func _dessiner_un_repere(r: Dictionary, e: float) -> void:
	var b: Rect2 = r["boite"]
	# Une ombre au pied, et le dessin dressé dessus. Celui qu'on a choisi sautille.
	draw_set_transform(Vector2(b.get_center().x, b.end.y), 0.0, Vector2(1.0, 0.38))
	draw_circle(Vector2.ZERO, b.size.x * 0.24, Color(0.1, 0.05, 0.05, 0.38))
	draw_set_transform(Vector2.ZERO)
	if r == choisi:
		b = Rect2(b.position - Vector2(b.size.x * 0.15, b.size.y * 0.30 + absf(sin(_t * 4.0)) * 6.0 * e), b.size * 1.3)
	if r.get("texture") != null:
		draw_texture_rect(r["texture"], b, false, r.get("teinte", Color.WHITE))


func _etiquette(texte: String, p: Vector2, e: float, actif: bool) -> void:
	var taille := int((20 if actif else 17) * e)
	var l := PLEIN.get_string_size(texte, HORIZONTAL_ALIGNMENT_LEFT, -1, taille).x
	var o := p - Vector2(l * 0.5, taille * 0.2)
	draw_string_outline(PLEIN, o, texte, HORIZONTAL_ALIGNMENT_LEFT, -1, taille, maxi(int(taille * 0.5), 6), PAPIER)
	draw_string(PLEIN, o, texte, HORIZONTAL_ALIGNMENT_LEFT, -1, taille, Apparence.BORDEAUX if actif else Apparence.ENCRE)


## Le repère touché du doigt : le plus proche, avec un peu d'indulgence.
func sous_le_doigt(p: Vector2) -> Dictionary:
	var mieux := {}
	var d_mieux := 34.0 * _echelle()
	for r in reperes:
		if not r.has("boite"):
			continue
		var b: Rect2 = r["boite"]
		var d := 0.0 if b.has_point(p) else p.distance_to(b.get_center()) - b.size.x * 0.4
		if d < d_mieux:
			d_mieux = d
			mieux = r
	return mieux


# --- Le dessous ------------------------------------------------------------------------------------------------

## Les galeries à leur vraie largeur dès qu'on est assez près ; de plus loin, un trait qui se voit encore.
func _tracer_le_dessous(e: float) -> void:
	_tracer_la_ligne(e)
	if galeries.is_empty() and salles.is_empty():
		return
	var large := maxf(5.5 * e, 3.4 * carte.pixels_par_metre())
	var traces := []
	for g: PackedVector3Array in galeries:
		var pts := PackedVector2Array()
		for p in g:
			var q := _a(p.x, p.z)
			if _dedans(q, 400.0):
				pts.append(q)
		if pts.size() > 1:
			traces.append(pts)
	var fonds := []
	for s: PackedVector2Array in salles:
		var pts := PackedVector2Array()
		for p in s:
			pts.append(_a(p.x, p.y))
		if _dedans(pts[0], 400.0) and not Geometry2D.triangulate_polygon(pts).is_empty():
			fonds.append(pts)
	for passe in [[4.5 * e, Color("0a0f18")], [2.0 * e, Color("7a5a34")], [0.0, Color("d9b679")]]:
		for pts: PackedVector2Array in traces:
			draw_polyline(pts, passe[1], large + float(passe[0]) * 2.0, true)
			for bout in [pts[0], pts[-1]]:
				draw_circle(bout, large * 0.5 + float(passe[0]), passe[1], true, -1.0, true)
		for pts: PackedVector2Array in fonds:
			if passe[0] > 0.0:
				draw_polyline(pts + PackedVector2Array([pts[0], pts[1]]), passe[1], float(passe[0]) * 2.0, true)
			else:
				draw_colored_polygon(pts, Color("efd5a2"))


## Une traverse tous les vingt points d'écran, comme sur les vieux plans : on ne sait plus bien où passe la voie.
func _tracer_la_ligne(e: float) -> void:
	var reste := 0.0
	for k in range(1, ligne.size()):
		var a := _a(ligne[k - 1].x, ligne[k - 1].z)
		var b := _a(ligne[k].x, ligne[k].z)
		var long := a.distance_to(b)
		if long > 0.01 and (_dedans(a, 200.0) or _dedans(b, 200.0) or long > 200.0):
			var v := (b - a) / long
			var s := reste
			while s < long:
				var p := a + v * s
				if _dedans(p):
					draw_line(p, p + v * 11.0 * e, Color("0a0f18"), 7.0 * e, true)
					draw_line(p + v * 1.4 * e, p + v * 9.6 * e, Color("d9b679"), 3.6 * e, true)
				s += 20.0 * e
			reste = s - long
		else:
			reste = 0.0


# --- Le fil d'or ---------------------------------------------------------------------------------------------

func _tracer_le_chemin(e: float) -> void:
	if chemin.size() < 2:
		return
	# Un long chemin passe hors de l'image, et même derrière la caméra : on en trace les morceaux qui se voient.
	var pts := PackedVector2Array()
	for p in chemin:
		var q: Vector2 = carte.a_l_ecran(Vector3(p.x, carte.haut(Vector2(p.x, p.z)) + carte.champ * 0.002, p.z))
		if not _dedans(q, 200.0):
			_tracer_un_bout(pts, e)
			pts.clear()
		elif pts.is_empty() or pts[pts.size() - 1].distance_squared_to(q) > 9.0:
			pts.append(q)
	_tracer_un_bout(pts, e)


func _tracer_un_bout(pts: PackedVector2Array, e: float) -> void:
	if pts.size() < 2:
		return
	draw_polyline(pts, Color(0.30, 0.14, 0.05, 0.85), 8.0 * e, true)
	draw_polyline(pts, Color("f2c33c"), 5.0 * e, true)
	# De petites perles qui avancent dans le bon sens.
	var pas := 46.0 * e
	var reste := fmod(_t * 40.0 * e, pas)
	for k in pts.size() - 1:
		var a := pts[k]
		var b := pts[k + 1]
		var l := a.distance_to(b)
		while reste < l:
			var q := a.lerp(b, reste / l)
			if _dedans(q):
				draw_circle(q, 3.4 * e, Color("fff6d8"))
			reste += pas
		reste -= l
