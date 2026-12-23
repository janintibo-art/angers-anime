extends Control
## Le titre du jeu. Chaque lettre de « déraille » est un wagon ; les dernières ont quitté la voie. De temps en temps
## quelque chose passe dessous, et tout le monde saute.

const Apparence := preload("res://scripts/apparence.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Sons := preload("res://scripts/sons.gd")
const MOT := "déraille"
## À partir de cette lettre, il n'y a plus de rail.
const BOUT := 4
const PAILLE := Color("fdeec2")

## La hauteur des grandes lettres, en pixels.
var taille := 120.0
var anime := true
var bruyant := false

var _t := 0.0
var _secousse := -10.0
var _prochaine := 7.0


func _init(p_taille := 120.0) -> void:
	taille = p_taille
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(taille * 4.9, taille * 2.35)
	size = custom_minimum_size


func _process(delta: float) -> void:
	if not anime or not is_visible_in_tree():
		return
	_t += delta
	if _t > _prochaine:
		_prochaine = _t + randf_range(9.0, 15.0)
		secouer()
	queue_redraw()


func secouer() -> void:
	_secousse = _t
	if bruyant and Qualite.option("effets"):
		Sons.jouer("logo", -9.0)


## Le saut de la lettre `i` : la secousse court d'un bout à l'autre du mot.
func _bond(i: float) -> float:
	var k := _t - _secousse - i * 0.075
	return sin(k / 0.42 * PI) * 0.17 * taille if k > 0.0 and k < 0.42 else 0.0


func _draw() -> void:
	var g := roundi(taille)
	var p := roundi(taille * 0.72)
	var roule := sin(_t * 9.0) * 0.006 * taille if anime else 0.0
	# « René, ça » : le roi, sa couronne de travers, et ce qui suit.
	var haut := Vector2(taille * 0.18, taille * 0.80)
	var x := haut.x
	var debut := x
	for i in "René, ça".length():
		var c := "René, ça"[i]
		var l := _large(c, p)
		_lettre(c, Vector2(x + l * 0.5, haut.y - _bond(i * 0.6) * 0.5), p, sin(i * 2.3) * 0.05)
		x += l
	var couronne := Apparence.objet("couronne", "droleries")
	var glisse := sin(minf(fmod(_t, 11.0), 1.6) / 1.6 * PI) * 0.14 if anime else 0.0
	draw_set_transform(Vector2(debut + taille * 0.17, haut.y - taille * 0.50 - _bond(0.0) * 0.8), -0.26 - glisse)
	draw_texture_rect(couronne, Rect2(-taille * 0.31, -taille * 0.40, taille * 0.62, taille * 0.62), false)
	draw_set_transform(Vector2.ZERO)
	# La voie, jusqu'où elle va.
	var y := taille * 1.86
	var places := []
	x = taille * 0.10
	for c in MOT:
		var l := _large(c, g) + taille * 0.035
		places.append(x + l * 0.5)
		x += l
	var fin: float = places[BOUT] - taille * 0.05
	_voie(Vector2(-taille * 0.02, y + taille * 0.155), fin)
	for i in MOT.length():
		var hors := maxf(i - BOUT + 1.0, 0.0)
		var pose := Vector2(places[i] + hors * taille * 0.018, y + hors * hors * taille * 0.026)
		var angle: float = [0.0, 0.0, 0.0, -0.02, 0.10, 0.20, 0.34, 0.52][i]
		if hors > 0.0 and anime:
			angle += sin(_t * 1.7 + i) * 0.018
		pose.y -= _bond(i + 3.0) - (roule if hors == 0.0 else 0.0)
		_wagon(MOT[i], pose, g, angle)
	# Le point d'exclamation l'a vu venir.
	_lettre("!", Vector2(x + taille * 0.30, y - taille * 0.34 - _bond(11.0)), g, 0.30 + (sin(_t * 1.1) * 0.02 if anime else 0.0))


static func _large(c: String, t: int) -> float:
	return Apparence.TITRE.get_string_size(c, HORIZONTAL_ALIGNMENT_LEFT, -1, t).x


## Une lettre, de l'encre, un liseré rouge, puis la paille ; `ou` : le milieu de son pied.
func _lettre(c: String, ou: Vector2, t: int, angle: float) -> void:
	var o := Vector2(-_large(c, t) * 0.5, 0.0)
	draw_set_transform(ou + Vector2(0.03, 0.05) * t, angle)
	draw_string_outline(Apparence.TITRE, o, c, HORIZONTAL_ALIGNMENT_LEFT, -1, t, int(t * 0.24), Color(0.05, 0.03, 0.10, 0.35))
	draw_set_transform(ou, angle)
	draw_string_outline(Apparence.TITRE, o, c, HORIZONTAL_ALIGNMENT_LEFT, -1, t, int(t * 0.23), Apparence.ENCRE)
	draw_string_outline(Apparence.TITRE, o, c, HORIZONTAL_ALIGNMENT_LEFT, -1, t, int(t * 0.13), Color("a3293c"))
	draw_string(Apparence.TITRE, o, c, HORIZONTAL_ALIGNMENT_LEFT, -1, t, PAILLE)
	draw_set_transform(Vector2.ZERO)


## La lettre et ses deux roues.
func _wagon(c: String, ou: Vector2, t: int, angle: float) -> void:
	var r := taille * 0.062
	var demi := maxf(_large(c, t) * 0.5 - r * 1.1, r * 0.9)
	draw_set_transform(ou, angle)
	for s in [-1.0, 1.0]:
		var q := Vector2(demi * s, taille * 0.09)
		draw_circle(q, r + 3.0, Apparence.ENCRE, true, -1.0, true)
		draw_circle(q, r, Apparence.OR, true, -1.0, true)
		var a := _t * 7.0 if anime else 0.6
		draw_line(q - Vector2.from_angle(a) * r, q + Vector2.from_angle(a) * r, Apparence.ENCRE, 2.0, true)
		draw_line(q - Vector2.from_angle(a + PI * 0.5) * r, q + Vector2.from_angle(a + PI * 0.5) * r, Apparence.ENCRE, 2.0, true)
	draw_set_transform(Vector2.ZERO)
	_lettre(c, ou, t, angle)


## Deux rails et leurs traverses ; au bout, ils partent en l'air.
func _voie(o: Vector2, fin: float) -> void:
	var x := o.x
	while x < fin - taille * 0.05:
		draw_line(Vector2(x, o.y + taille * 0.06), Vector2(x + taille * 0.10, o.y + taille * 0.06), Color("6b4a32"), taille * 0.055, true)
		x += taille * 0.19
	for passe in 2:
		var teinte := Apparence.ENCRE if passe == 0 else Color("c9c2b8")
		var gros := taille * (0.058 if passe == 0 else 0.026)
		draw_line(o, Vector2(fin, o.y), teinte, gros, true)
		var tordu := PackedVector2Array()
		for k in 9:
			var u := k / 8.0
			tordu.append(Vector2(fin + u * taille * 0.34, o.y + sin(u * PI * 0.9) * taille * 0.10 - u * u * taille * 0.02))
		draw_polyline(tordu, teinte, gros, true)
