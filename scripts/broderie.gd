extends Control
## La bande de tapisserie où se brode ce que le roi raconte (souvenirs.gd). Elle se déroule en haut de l'image, une aiguille d'or y
## court de gauche à droite au rythme de sa voix, puis un tampon dit si c'est vrai, si c'est une légende, ou si l'on en discute encore.
## Le livre du roi montre les mêmes bandes, achevées (image, Cachet). Les scènes sont dans souvenirs/ (outils/souvenirs/broder.py).

signal fermee

const Apparence := preload("res://scripts/apparence.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Sons := preload("res://scripts/sons.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const TOILE := preload("res://shaders/broderie.gdshader")
const DOSSIER := "res://souvenirs/%s.webp"
const FORME := 1024.0 / 384.0
## Le vide autour de la toile, comme dans le shader : son ombre, ses franges, ses vagues.
const MARGE := Vector2(0.03, 0.075)
## Au doigt, la place que prennent les jauges à gauche et les boutons du haut à droite.
const JAUGES := 236.0
const BOUTONS := 500.0
const TAMPONS := {"vrai": ["C'EST VRAI", Color("23663a")], "legende": ["C'EST UNE LÉGENDE", Color("8a2463")], "discute": ["ON EN DISCUTE", Color("a84a12")]}

var part := 0.0                  # ce qui est brodé, de 0 à 1 : souvenirs.gd le fait avancer
var defile := 0.0                # où en est la frise, en nombre de scènes
var _frise: Array = []           # les scènes qui défilent, dans l'ordre ; vide : une seule
var _toile: TextureRect
var _dessus: Control
var _titre: Label
var _cachet: Cachet
var _mat: ShaderMaterial
var _deroule := 0.0
var _vers := 0.0
var _rang := -1
var _temps := 0.0
var _fil: Array[Vector2] = []    # par où l'aiguille vient de passer


static func image(id: String) -> Texture2D:
	return load(DOSSIER % id)


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	_toile = TextureRect.new()
	_toile.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_toile.stretch_mode = TextureRect.STRETCH_SCALE
	_toile.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_toile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mat = ShaderMaterial.new()
	_mat.shader = TOILE
	_mat.set_shader_parameter("marge", MARGE)
	_mat.set_shader_parameter("forme", FORME)
	_toile.material = _mat
	add_child(_toile)
	_dessus = Control.new()
	_dessus.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dessus.draw.connect(_dessiner_l_aiguille)
	add_child(_dessus)
	_cachet = Cachet.new()
	add_child(_cachet)
	_titre = Label.new()
	Apparence.sur_l_image(_titre, 25, Apparence.OR_CLAIR)
	_titre.add_theme_font_override("font", Apparence.TITRE)
	_titre.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_titre)


func _ready() -> void:
	get_viewport().size_changed.connect(_se_placer)
	_se_placer()


## Au milieu, en haut ; jamais plus de la moitié de la largeur, ni plus d'un tiers de la hauteur. Au doigt, entre les jauges et les
## boutons du haut.
func _se_placer() -> void:
	var ecran := get_viewport_rect().size
	var l := minf(ecran.x * 0.52, ecran.y * 0.93)
	var milieu := ecran.x * 0.5
	if Tactile.actif():
		var gauche := JAUGES + Tactile.marges().x
		var droite := ecran.x - BOUTONS - Tactile.marges().y
		l = minf(l, droite - gauche)
		milieu = minf(milieu, droite - l * 0.5)
	var h := l * (1.0 - 2.0 * MARGE.x) / FORME / (1.0 - 2.0 * MARGE.y)
	size = Vector2(l, h)
	position = Vector2(roundf(milieu - l * 0.5), 0.0)
	_toile.size = size
	_dessus.size = size
	_cachet.size = Vector2(l * 0.36, l * 0.36 / 3.6)
	_cachet.position = Vector2(l * 0.60, h * 0.60)
	_titre.position = Vector2(-60.0, h * (1.0 - MARGE.y) + 1.0)
	_titre.size = Vector2(l + 120.0, 34.0)


## Déroule la bande : le lin est nu, `titre` s'écrit dessous.
func ouvrir(id: String, titre: String) -> void:
	_frise = []
	part = 0.0
	defile = 0.0
	_fil.clear()
	_cachet.part = 0.0
	_titre.text = titre
	_titre.modulate.a = 0.0
	_toile.texture = image(id)
	_mat.set_shader_parameter("lin", image("lin"))
	_mat.set_shader_parameter("glisse", 0.0)
	_mat.set_shader_parameter("ondule", 1.0 if Qualite.option("effets") else 0.0)
	_vers = 1.0
	_deroule = 0.0 if not visible else _deroule
	visible = true
	_regler()
	Sons.jouer("tissage", -9.0)


## La même bande, mais longue de toutes ces scènes : elles passent l'une après l'autre (`defile`), et la dernière se brode.
func derouler_la_frise(ids: Array) -> void:
	_frise = ids
	_rang = -1
	_montrer_la_scene(0)


func _montrer_la_scene(k: int) -> void:
	if k == _rang or _frise.is_empty():
		return
	_rang = k
	_toile.texture = _prendre(_frise[k])
	if k + 1 < _frise.size():
		_mat.set_shader_parameter("suivante", _prendre(_frise[k + 1]))
	if k + 2 < _frise.size():
		ResourceLoader.load_threaded_request(DOSSIER % _frise[k + 2])


static func _prendre(id: String) -> Texture2D:
	var chemin := DOSSIER % id
	if ResourceLoader.load_threaded_get_status(chemin) in [ResourceLoader.THREAD_LOAD_LOADED, ResourceLoader.THREAD_LOAD_IN_PROGRESS]:
		return ResourceLoader.load_threaded_get(chemin)
	return load(chemin)


## Le tampon tombe : vrai, légende, ou discuté. `mot` remplace le titre.
func tamponner(verite: String, mot: String) -> void:
	_cachet.verite = verite
	Sons.jouer("tampon", -5.0)
	var tw := create_tween()
	tw.tween_property(_cachet, "part", 1.0, 0.15 if Qualite.option("effets") else 0.01)
	_titre.text = mot


func fermer() -> void:
	if _vers > 0.0:
		_vers = 0.0
		Sons.jouer("tissage", -13.0, 1.25)


## Tout de suite, sans s'enrouler : quelqu'un d'autre prend l'écran.
func couper() -> void:
	_vers = 0.0
	_deroule = 0.0
	visible = false


func ouverte() -> bool:
	return visible and _vers > 0.0


func deroulee() -> bool:
	return _deroule >= 1.0


func _process(delta: float) -> void:
	if not visible:
		return
	_temps += delta
	var allure := 1.35 if _vers > 0.0 else 1.9
	if not Qualite.option("effets"):
		allure = 6.0
	_deroule = move_toward(_deroule, _vers, delta * allure)
	if _deroule <= 0.0 and _vers <= 0.0:
		visible = false
		fermee.emit()
		return
	_titre.modulate.a = move_toward(_titre.modulate.a, 1.0 if _vers > 0.0 and _deroule > 0.8 else 0.0, delta * 3.0)
	_cachet.modulate.a = clampf((_deroule - 0.86) * 9.0, 0.0, 1.0)
	_coudre(delta)
	_regler()


func _regler() -> void:
	if not _frise.is_empty():
		_montrer_la_scene(clampi(int(defile), 0, _frise.size() - 1))
		_mat.set_shader_parameter("glisse", clampf(defile - _rang, 0.0, 1.0) if _rang + 1 < _frise.size() else 0.0)
	var doux := smoothstep(0.0, 1.0, _deroule)
	_mat.set_shader_parameter("tisse", part)
	_mat.set_shader_parameter("deroule", doux if Qualite.option("effets") else 1.0)
	_mat.set_shader_parameter("opacite", 1.0 if Qualite.option("effets") else doux)


# --- L'aiguille ---------------------------------------------------------------------------------------------------

func _au_travail() -> bool:
	return part > 0.002 and part < 0.999 and _deroule >= 1.0


## Où l'aiguille pique, à cet instant : sur le front de l'ouvrage, de haut en bas et de bas en haut.
func _ou_elle_pique() -> Vector2:
	var x := part * 1.05 - 0.025
	return Vector2(MARGE.x + clampf(x, 0.0, 1.0) * (1.0 - 2.0 * MARGE.x), 0.5 + 0.31 * sin(_temps * 1.9) + 0.03 * sin(_temps * 9.5)) * size


func _coudre(_delta: float) -> void:
	if _au_travail():
		_fil.push_front(_ou_elle_pique())
		if _fil.size() > 26:
			_fil.resize(26)
	elif not _fil.is_empty():
		_fil.pop_back()
	_dessus.queue_redraw()


func _dessiner_l_aiguille() -> void:
	if _fil.size() < 3:
		return
	var ici := _fil[0]
	var sens := (_fil[0] - _fil[mini(5, _fil.size() - 1)]).normalized()
	# Elle penche vers là où elle va, et s'enfonce à moitié dans la toile à chaque point.
	var pointe := (sens + Vector2(0.55, 0.0)).normalized()
	var longue := 58.0 + 16.0 * sin(_temps * 9.5)
	var chas := ici - pointe * longue
	var trace := PackedVector2Array([chas])
	for k in range(3, _fil.size()):
		var t := float(k) / _fil.size()
		trace.append(_fil[k] + Vector2(-26.0 * sin(t * PI) - 6.0 * t, 0.0))
	if trace.size() > 2:
		for c in [[Color(Apparence.ENCRE, 0.55), 4.6], [Color("c63a45"), 2.8], [Color("f0a08c", 0.8), 1.0]]:
			_dessus.draw_polyline(trace, c[0], c[1], true)
	var n := pointe.orthogonal()
	for c in [[Color(0.06, 0.03, 0.08, 0.35), 5.4, Vector2(4.0, 7.0)], [Color("5b3c12"), 5.0, Vector2.ZERO], [Color("e9b93f"), 3.3, Vector2.ZERO]]:
		var g: float = c[1]
		var d: Vector2 = c[2]
		_dessus.draw_colored_polygon(PackedVector2Array([ici + pointe * (g * 0.8) + d, ici - pointe * 20.0 + n * g * 0.72 + d, chas - pointe * 2.0 + n * g + d, chas - pointe * (g + 3.0) + d,
				chas - pointe * 2.0 - n * g + d, ici - pointe * 20.0 - n * g * 0.72 + d]), c[0])
	_dessus.draw_line(ici - pointe * 6.0 - n * 0.8, chas - pointe * 1.0 - n * 1.4, Color("fff3c4"), 1.4, true)
	_dessus.draw_line(chas + pointe * 9.0, chas + pointe * 1.0, Color("4a2f10"), 2.0, true)


# --- Le tampon ----------------------------------------------------------------------------------------------------

## Un coup d'encre sur la toile, un peu de travers. `part` : de 0 (en l'air) à 1 (posé).
class Cachet extends Control:
	var verite := "vrai":
		set(v):
			verite = v
			queue_redraw()
	var part := 0.0:
		set(v):
			part = v
			queue_redraw()

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		if part <= 0.0:
			return
		var mot: String = TAMPONS[verite][0]
		var encre := Color(TAMPONS[verite][1], 0.90 * part)
		var h := size.y
		var police := Apparence.TITRE
		var corps := int(h * 0.62)
		var large := police.get_string_size(mot, HORIZONTAL_ALIGNMENT_LEFT, -1, corps).x
		if large > size.x - h * 0.7:
			corps = int(corps * (size.x - h * 0.7) / large)
			large = police.get_string_size(mot, HORIZONTAL_ALIGNMENT_LEFT, -1, corps).x
		var l := large + h * 0.62
		draw_set_transform(size * 0.5, -0.10, Vector2.ONE * lerpf(2.2, 1.0, part))
		# Un voile de lin sous l'encre : le mot se lit même sur une scène chargée.
		draw_rect(Rect2(-l * 0.5, -h * 0.5, l, h), Color(0.96, 0.91, 0.80, 0.78 * part))
		draw_rect(Rect2(-l * 0.5, -h * 0.5, l, h), encre, false, maxf(h * 0.075, 1.5))
		draw_rect(Rect2(-l * 0.5 + h * 0.13, -h * 0.5 + h * 0.13, l - h * 0.26, h * 0.74), encre, false, maxf(h * 0.028, 1.0))
		draw_string(police, Vector2(-large * 0.5, corps * 0.335), mot, HORIZONTAL_ALIGNMENT_LEFT, -1, corps, encre)
		# L'encre a manqué par endroits.
		for k in 9:
			var p := Vector2(fposmod(sin(k * 12.9 + mot.length()) * 437.5, 1.0) - 0.5, fposmod(sin(k * 78.2 + mot.length()) * 437.5, 1.0) - 0.5) * Vector2(l, h) * 0.94
			draw_line(p, p + Vector2(h * 0.30, -h * 0.05), Color(0.96, 0.91, 0.80, 0.50 * part), maxf(h * 0.035, 1.0))
		draw_set_transform(Vector2.ZERO)
