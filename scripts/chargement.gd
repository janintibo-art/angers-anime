extends CanvasLayer
## L'écran de chargement : le tram-escargot traverse la feuille pendant que la ville se bâtit, et l'on dit pourquoi c'est long.

const Apparence := preload("res://scripts/apparence.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
const Logo := preload("res://scripts/logo.gd")
## La couleur du tout premier écran (project.godot, boot_splash) : on passe de l'un à l'autre sans clignoter.
const NUIT := Color("1d1830")
const TRAVAUX := ["On redresse les pavés, un par un.", "On négocie le passage avec les pigeons.", "On compte les tours du château : dix-sept. On recompte.",
	"On arrose les platanes. Un notaire aussi, par erreur.", "On remplit la Maine. Attention, ça déborde un peu.", "On taille le tuffeau au couteau à beurre.",
	"On prévient le Tram Z. Il ne répond pas.", "On cherche la couronne. Elle était sur sa tête.", "On range les trottinettes. On renonce.",
	"On accorde l'orgue de la cathédrale à l'oreille du voisin.", "On ouvre trois mille boutiques, et une seule caisse.", "On demande son chemin à un silure.",
	"On repeint les volets pendant que personne ne regarde.", "On allume les réverbères. Celui du fond fait des manières.", "On apprend aux feux rouges à dire bonjour.",
	"On monte jusqu'à Mûrs-Érigné. À pied, forcément.", "On retourne les ardoises pour qu'elles bronzent des deux côtés.", "On réveille un roi. Doucement."]

static var _reste := []          # aucune phrase ne revient avant que toutes aient servi

var _tout: Control
var _mots: Label
var _tram: TextureRect
var _voie: Control
var _part := 0.0
var _depuis := -10000
var _t := 0.0


func _ready() -> void:
	layer = 60
	process_mode = Node.PROCESS_MODE_ALWAYS
	_tout = ColorRect.new()
	(_tout as ColorRect).color = NUIT
	_tout.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_tout)
	var logo := Logo.new(104.0)
	logo.anime = false
	logo.anchor_left = 0.5
	logo.anchor_right = 0.5
	logo.offset_left = -logo.size.x * 0.52
	logo.offset_top = 96.0
	_tout.add_child(logo)
	_voie = Control.new()
	_voie.anchor_left = 0.18
	_voie.anchor_right = 0.82
	_voie.anchor_top = 1.0
	_voie.anchor_bottom = 1.0
	_voie.offset_top = -196.0
	_voie.offset_bottom = -170.0
	_voie.draw.connect(_dessiner_la_voie)
	_tout.add_child(_voie)
	_tram = Papeterie.image(Apparence.objet("tram", "droleries"), 116.0)
	_tram.size = Vector2(116, 116)
	_voie.add_child(_tram)
	_mots = Papeterie.texte("", 24, Apparence.CREME)
	_mots.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_mots.anchor_right = 1.0
	_mots.anchor_top = 1.0
	_mots.anchor_bottom = 1.0
	_mots.offset_top = -132.0
	_mots.offset_bottom = -84.0
	_tout.add_child(_mots)
	_placer()


## `part` : ce qui est fait, de 0 à 1. Rend la main une image, le temps de se redessiner ; à 1, tout s'efface.
func avancer(part: float) -> void:
	_part = maxf(_part, part)
	if Time.get_ticks_msec() - _depuis > 1700:
		_depuis = Time.get_ticks_msec()
		if _reste.is_empty():
			_reste = TRAVAUX.duplicate()
			_reste.shuffle()
		_mots.text = _reste.pop_back()
	_placer()
	await get_tree().process_frame
	if part >= 1.0:
		_tout.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var tw := create_tween()
		tw.tween_interval(0.15)
		tw.tween_property(_tout, "modulate:a", 0.0, 0.55)
		tw.tween_callback(queue_free)


## Le tram avance par petits bonds : la ville occupe tout le monde.
func _placer() -> void:
	_t += 0.35
	_tram.position = Vector2((_voie.size.x - _tram.size.x) * _part, -_tram.size.y + 15.0 - absf(sin(_t)) * 3.0)
	_voie.queue_redraw()


func _dessiner_la_voie() -> void:
	var l := _voie.size.x
	var y := 12.0
	var x := 0.0
	while x < l:
		_voie.draw_line(Vector2(x, y + 7.0), Vector2(x + 14.0, y + 7.0), Color("6b4a32"), 6.0)
		x += 28.0
	_voie.draw_line(Vector2(0, y), Vector2(l, y), Color("8d8798"), 4.0)
	_voie.draw_line(Vector2(0, y), Vector2((l - _tram.size.x) * _part + _tram.size.x * 0.3, y), Apparence.OR, 4.0)
