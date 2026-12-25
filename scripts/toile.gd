extends Control
## La toile d'Angers : un portrait par personne, un fil entre ceux qui se connaissent. On y suit une nouvelle à la trace :
## ceux qui l'ont vue s'allument les premiers, puis chaque conversation se tend en rouge, dans l'ordre où elle a eu lieu.
## Au doigt, à la souris, ou aux flèches.

signal choisi(id: String)

const Medaillons := preload("res://scripts/medaillons.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Repliques := preload("res://scripts/repliques.gd")
## Le temps d'une conversation quand on rejoue le trajet, et le temps qu'il prend au plus (secondes).
const PAS := 0.17
const AU_PLUS := 5.0
const SENS := {&"ui_left": Vector2.LEFT, &"ui_right": Vector2.RIGHT, &"ui_up": Vector2.UP, &"ui_down": Vector2.DOWN}
## Au-delà, la toile est une foule : on n'y écrit plus tous les noms, seulement celui qu'on vise et ceux que ses fils relient.
const FOULE := 70

var rumeur: Rumeur
var nouvelle := ""
var _places := {}
var _rayon := 26.0
var _liens := []             # [l'un, l'autre, note, le roi les a raccommodés]
var _ordre := []             # ceux qui savent la nouvelle, dans l'ordre où ils l'ont apprise
var _avance := 0.0:          # combien de ceux-là sont déjà allumés
	set(v):
		_avance = v
		queue_redraw()
var _film: Tween
var _vise := ""              # sous la souris, ou choisi aux flèches
var _proches := []           # ceux qu'un fil relie à celui qu'on vise


func _init() -> void:
	focus_mode = Control.FOCUS_ALL
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	resized.connect(_placer)
	mouse_exited.connect(_viser.bind(""))
	focus_exited.connect(_viser.bind(""))


func preparer(p_rumeur: Rumeur) -> void:
	rumeur = p_rumeur
	relier()
	_placer()


## Les fils tels qu'ils sont aujourd'hui : une soirée a pu en raccommoder un.
func relier() -> void:
	_liens.clear()
	for id: String in rumeur.cerveaux:
		var liens: Dictionary = (rumeur.cerveaux[id] as Cerveau).fiche["liens"]
		for autre: String in liens:
			if id < autre:
				_liens.append([id, autre, float(liens[autre][0]), rumeur.renoues.has("%s>%s" % [id, autre])])
	queue_redraw()


func _placer() -> void:
	# Réglé pour cinquante-trois portraits : plus on est nombreux sur la toile, plus on se serre.
	var serre := sqrt(maxf(float(Medaillons.places().size()), 53.0) / 53.0)
	_rayon = clampf(minf(size.x / 22.0, size.y / 16.0), 15.0, 34.0) / serre
	var m := Vector2(_rayon + 12.0, _rayon + 8.0)
	var champ := size - m * 2.0 - Vector2(0, 16)
	for id in Medaillons.places():
		var p: Array = Medaillons.places()[id]
		_places[id] = m + Vector2(p[0], p[1]) * champ
	queue_redraw()


## Rejoue le trajet d'une nouvelle, ou l'efface.
func suivre(n: String) -> void:
	nouvelle = n
	if _film:
		_film.kill()
	_ordre = [] if n == "" else rumeur.cerveaux.keys().filter(func(id: String) -> bool: return (rumeur.cerveaux[id] as Cerveau).sait.has(n))
	_ordre.sort_custom(func(a: String, b: String) -> bool: return float(_sait(a)[1]) < float(_sait(b)[1]))
	_avance = 0.0
	if not _ordre.is_empty():
		_film = create_tween()
		_film.tween_property(self, "_avance", float(_ordre.size()), minf(_ordre.size() * PAS, AU_PLUS)).set_delay(0.15)


func _sait(id: String) -> Array:
	return (rumeur.cerveaux[id] as Cerveau).sait[nouvelle]


# --- Dessiner ----------------------------------------------------------------------------------------------

func _draw() -> void:
	if rumeur == null or _places.is_empty():
		return
	var foule := _places.size() > FOULE
	for l in _liens:
		var connus := int(rumeur.connus.has(l[0])) + int(rumeur.connus.has(l[1]))
		var a: float = [0.34, 0.62, 1.0][connus] * (0.26 if nouvelle != "" else 1.0)
		if _vise != "" and _vise in [l[0], l[1]]:
			a = 1.0
		elif foule and _places.has(_vise):
			a *= 0.4             # dans la foule, on ne suit bien que les fils de celui qu'on regarde
		var pts := _arc(_places[l[0]], _places[l[1]], l[0])
		draw_polyline(pts, Color(Medaillons.fil(l[2]), a), 3.0 if absf(l[2]) >= 5.0 or l[3] else 2.0, true)
		if l[3]:
			_nouer(pts, maxf(a, 0.55))
	for k in _ordre.size():
		var par := String(_sait(_ordre[k])[0])
		if _avance > k and _places.has(par):
			_tendre(par, _ordre[k], clampf(_avance - k, 0.0, 1.0))
	for id in _places:
		if id != _vise and not id in _proches:
			_poser(id, _rayon)
	for id in _proches:
		_poser(id, _rayon * _grossi(id))
	for id in _places:
		if id != _vise and rumeur.connus.has(id) and (not foule or id in _proches):
			_nommer(id)
	if _places.has(_vise):
		_poser(_vise, _rayon * _grossi(_vise))
		_nommer(_vise)


## Dans la foule, celui qu'on vise grossit franchement, et ses proches un peu : on les retrouve d'un coup d'œil.
func _grossi(id: String) -> float:
	var foule := _places.size() > FOULE
	if id == _vise:
		return 1.7 if foule else 1.32
	return 1.2 if foule and id in _proches else 1.0


## Un fil n'est jamais tout à fait droit ; il penche toujours du même côté.
func _arc(a: Vector2, b: Vector2, graine: String) -> PackedVector2Array:
	var pli := (b - a).orthogonal() * (0.07 if hash(graine) % 2 == 0 else -0.07)
	var m := (a + b) * 0.5 + pli
	var pts := PackedVector2Array()
	for k in 13:
		var t := k / 12.0
		pts.append(a.lerp(m, t).lerp(m.lerp(b, t), t))
	return pts


## Ces deux-là s'étaient perdus : le roi a refait le nœud, et il se voit. Deux boucles et deux bouts, cernés de brun.
func _nouer(pts: PackedVector2Array, a: float) -> void:
	for couche: Array in [[1.0, Color("6d4312")], [0.70, Color("f5c955")]]:
		var teinte := Color(couche[1] as Color, a)
		for cote: float in [-1.0, 1.0]:
			draw_set_transform(pts[6], (pts[7] - pts[5]).angle(), Vector2(cote, 1.0) * float(couche[0]))
			for forme: PackedVector2Array in [PackedVector2Array([Vector2(0, -2), Vector2(9, -9), Vector2(15, -8), Vector2(17, 0), Vector2(15, 8), Vector2(9, 9), Vector2(0, 2)]),
					PackedVector2Array([Vector2(0, 0), Vector2(5, 2), Vector2(12, 14), Vector2(6, 15)])]:
				draw_colored_polygon(forme, teinte)
				forme.append(forme[0])
				draw_polyline(forme, teinte, 1.6, true)
		draw_circle(Vector2.ZERO, 5.0, teinte, true, -1.0, true)
	draw_set_transform(Vector2.ZERO)


## La nouvelle passe de l'un à l'autre : un fil rouge, et une pointe qui dit dans quel sens.
func _tendre(de: String, a: String, part: float) -> void:
	var pts := _arc(_places[de], _places[a], de if de < a else a) if de < a else _arc(_places[a], _places[de], a)
	if de > a:
		pts.reverse()
	pts = pts.slice(0, maxi(int(ceilf(12.0 * part)) + 1, 2))
	draw_polyline(pts, Color(Apparence.CREME, 0.8), 6.5, true)
	draw_polyline(pts, Color("cf3a2c"), 3.4, true)
	if part >= 1.0:
		var p := pts[7]
		var sens := (pts[8] - pts[6]).normalized() * 8.0
		draw_colored_polygon(PackedVector2Array([p + sens, p - sens * 0.7 + sens.orthogonal() * 0.8, p - sens * 0.7 - sens.orthogonal() * 0.8]), Color("cf3a2c"))


func _poser(id: String, r: float) -> void:
	var c: Cerveau = rumeur.cerveaux[id]
	var connu := rumeur.connus.has(id)
	var rang := _ordre.find(id)
	var sait := rang >= 0 and _avance > rang + 0.6
	var p: Vector2 = _places[id]
	if sait:
		draw_circle(p, r + 7.0, Color(1.0, 0.80, 0.30, 0.75), true, -1.0, true)
	var voile := 0.55 if nouvelle != "" and not sait and id != _vise else 0.0
	if voile == 0.0 and _places.size() > FOULE and _places.has(_vise) and id != _vise and not id in _proches:
		voile = 0.38         # les autres s'effacent un peu derrière celui qu'on regarde et les siens
	Medaillons.dessiner(self, id, p, r, connu, Medaillons.cadre(c, connu), voile)
	if sait and String(_sait(id)[0]) in ["", "*"]:
		var o := p + Vector2(r, -r) * 0.72
		draw_circle(o, 15.5, Color("cf3a2c"), true, -1.0, true)
		draw_circle(o, 13.5, Apparence.CREME, true, -1.0, true)
		draw_texture_rect(Apparence.icone("oeil"), Rect2(o - Vector2(13, 13), Vector2(26, 26)), false)


## Les noms par-dessus tous les portraits. De celui qu'on vise, on dit au moins à quoi il ressemble.
func _nommer(id: String) -> void:
	var c: Cerveau = rumeur.cerveaux[id]
	var connu := rumeur.connus.has(id)
	var p: Vector2 = _places[id]
	var r := _rayon * _grossi(id)
	var police := get_theme_default_font()
	if id == _vise:
		var mot := Repliques.majuscule(String(c.fiche["court"]) if connu else String(c.fiche["allure"]))
		var l := police.get_string_size(mot, HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x
		var x := clampf(p.x - l * 0.5, 8.0, maxf(size.x - l - 8.0, 8.0))
		var y := p.y + r + 22.0 if p.y + r + 30.0 < size.y else p.y - r - 14.0
		draw_style_box(Apparence.cadre("reponse_choisie", 14.0, Vector2(8, 4)), Rect2(x - 10.0, y - 20.0, l + 20.0, 28.0))
		draw_string(police, Vector2(x, y), mot, HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Apparence.ENCRE)
	else:
		var mot := Repliques.majuscule(String(c.fiche["court"]))
		var q := Vector2(p.x - police.get_string_size(mot, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x * 0.5, p.y + r + 16.0)
		draw_string_outline(police, q, mot, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, 5, Color("f6ecd2"))
		draw_string(police, q, mot, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Apparence.ENCRE)


# --- Toucher -------------------------------------------------------------------------------------------------

func _viser(id: String) -> void:
	if _vise != id:
		_vise = id
		_proches = []
		for l in _liens:
			if id in [l[0], l[1]]:
				_proches.append(l[1] if l[0] == id else l[0])
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if id != "" else Control.CURSOR_ARROW
		queue_redraw()


func _sous(p: Vector2) -> String:
	var mieux := maxf(_rayon * 1.45, 17.0)       # un doigt est plus gros qu'un petit portrait
	var qui := ""
	for id in _places:
		var d := (_places[id] as Vector2).distance_to(p)
		if d < mieux:
			mieux = d
			qui = id
	return qui


## Du bout du doigt, on promène d'abord : les noms s'affichent, et l'on choisit en le levant.
func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion or e is InputEventScreenDrag or (e is InputEventScreenTouch and e.pressed):
		_viser(_sous(e.position))
		accept_event()
	elif e is InputEventScreenTouch or (e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and e.pressed) or e.is_action_pressed(&"ui_accept"):
		if e is InputEventMouseButton:
			_viser(_sous(e.position))
		if _vise != "":
			choisi.emit(_vise)
			accept_event()
	else:
		for a in SENS:
			if e.is_action_pressed(a, true):
				var vers := _voisin(SENS[a])
				if vers != "":
					_viser(vers)
					accept_event()      # au bord de la toile, la flèche passe au bouton d'à côté


func _voisin(sens: Vector2) -> String:
	if not _places.has(_vise):
		return _sous_le_plus_pres(size * 0.5)
	var ici: Vector2 = _places[_vise]
	var mieux := INF
	var qui := ""
	for id in _places:
		var v: Vector2 = (_places[id] as Vector2) - ici
		var devant := v.dot(sens)
		if id == _vise or devant <= 4.0:
			continue
		var note := devant + absf(v.dot(sens.orthogonal())) * 2.2
		if note < mieux:
			mieux = note
			qui = id
	return qui


func _sous_le_plus_pres(p: Vector2) -> String:
	var l := _places.keys()
	l.sort_custom(func(a: String, b: String) -> bool: return (_places[a] as Vector2).distance_squared_to(p) < (_places[b] as Vector2).distance_squared_to(p))
	return "" if l.is_empty() else String(l[0])
