extends CanvasLayer
## Le compteur d'images du casque (Réglages, « Casque ») : ce que la machine tient vraiment, à lire et à recopier. Sur un Quest, il
## vise 72 images par seconde. « calcul » : le travail du jeu par image ; « dessins » et « triangles » : ce que voient les yeux.

const Apparence := preload("res://scripts/apparence.gd")

var _mots: Label
var _images := 0
var _depuis := 0.0
var _pire := 0.0


func _ready() -> void:
	layer = 120
	process_mode = Node.PROCESS_MODE_ALWAYS
	_mots = Label.new()
	_mots.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_mots.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_mots.offset_top = 8.0
	_mots.add_theme_font_size_override("font_size", 20)
	_mots.add_theme_color_override("font_color", Color(1.0, 0.95, 0.80))
	_mots.add_theme_color_override("font_outline_color", Color(0.12, 0.08, 0.18))
	_mots.add_theme_constant_override("outline_size", 7)
	_mots.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_mots)


func _process(delta: float) -> void:
	if not visible:
		return
	_images += 1
	_depuis += delta
	_pire = maxf(_pire, delta)
	if _depuis < 0.5:
		return
	var yeux := get_tree().root.get_viewport_rid()
	var calcul := (Performance.get_monitor(Performance.TIME_PROCESS) + Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)) * 1000.0
	var dessins := RenderingServer.viewport_get_render_info(yeux, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
	var triangles := RenderingServer.viewport_get_render_info(yeux, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
	_mots.text = "%d images/s (la plus lente : %d ms), calcul %s ms, %d dessins, %d 000 triangles" % [
		roundi(_images / _depuis), roundi(_pire * 1000.0), ("%.1f" % calcul).replace(".", ","), dessins, roundi(triangles / 1000.0)]
	_images = 0
	_depuis = 0.0
	_pire = 0.0
