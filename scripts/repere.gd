extends Control
## Le repère d'une quête, posé sur l'image : une fleur de lys sur un écu et la distance dessous. Hors du champ, il se
## range au bord et une pointe dit où tourner la tête. Tout près, il ne disparaît pas : il se pose, plus petit,
## au-dessus de la personne ou de la chose, et l'invite « E : … » prend le relais.

const Apparence := preload("res://scripts/apparence.gd")
const Casque := preload("res://scripts/casque.gd")
const RAYON := 21.0
## En dessous, la distance ne sert plus à rien.
const PRES := 14.0

var teinte := Apparence.OR
var icone := "lys"
var mot := ""
var _distance := 0.0
var _pointe := NAN
var _taille := 1.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(120, 80)


## Place le repère d'un point du monde. `marges` : à gauche, en haut, à droite, en bas.
func viser(camera: Camera3D, p: Vector3, distance: float, ecran: Vector2, marges: Vector4) -> void:
	var pos := Casque.point(camera, p)
	var derriere := camera.is_position_behind(p)
	var milieu := ecran * 0.5
	if derriere:
		# Derrière la caméra, la projection est à l'envers : la pointe part vers le bas de l'image, du bon côté.
		pos = milieu + (milieu - pos).normalized() * ecran.length()
		pos.y = maxf(pos.y, ecran.y * 0.75)
	var cadre := Rect2(marges.x, marges.y, ecran.x - marges.x - marges.z, ecran.y - marges.y - marges.w)
	_pointe = NAN
	if derriere or not cadre.has_point(pos):
		_pointe = (pos - milieu).angle()
		pos = pos.clamp(cadre.position, cadre.end)
	_distance = distance
	_taille = lerpf(0.72, 1.0, smoothstep(PRES * 0.4, PRES * 1.6, distance))
	position = (pos - Vector2(size.x * 0.5, RAYON)).round()
	queue_redraw()


func _draw() -> void:
	var c := Vector2(size.x * 0.5, RAYON)
	var r := RAYON * _taille
	if not is_nan(_pointe):
		var d := Vector2.from_angle(_pointe)
		var n := d.orthogonal()
		for i in 2:
			var g := 2.5 * (1 - i)
			draw_colored_polygon(PackedVector2Array([c + d * (r + 14.0 + g), c + d * (r - 1.0) + n * (10.0 + g), c + d * (r - 1.0) - n * (10.0 + g)]), [Color(Apparence.ENCRE, 0.9), teinte][i])
	draw_circle(c, r + 2.0, Color(Apparence.ENCRE, 0.85), true, -1.0, true)
	draw_circle(c, r, teinte, true, -1.0, true)
	draw_circle(c, r - 3.0, Color("241d3a"), true, -1.0, true)
	draw_texture_rect(Apparence.icone(icone), Rect2(c - Vector2.ONE * r * 0.78, Vector2.ONE * r * 1.56), false)
	if _distance > PRES or mot != "":
		var police := get_theme_default_font()
		var texte := ("%s %d m" % [mot, int(_distance)] if _distance > PRES else mot).strip_edges()
		var large := police.get_string_size(texte, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x
		var ou := Vector2(c.x - large * 0.5, RAYON * 2.0 + 20.0)
		draw_string_outline(police, ou, texte, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, 7, Color(Apparence.ENCRE, 0.92))
		draw_string(police, ou, texte, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Apparence.CREME)
