extends CanvasLayer
## Le téléphone dans la poche : l'écran est noir, la ville n'est plus dessinée, la batterie respire. Restent la voix de Pixel et
## les vibrations. Une poche touche l'écran sans arrêt : il faut y laisser le doigt un moment pour en sortir.

signal sortie

const Apparence := preload("res://scripts/apparence.gd")
const TENIR := 1.3

var _tenu := 0.0
var _doigt := -1
var _ou := Vector2.ZERO
var _anneau: Control
var _mot: Label
var _voile: Tween


func _init() -> void:
	layer = 60
	visible = false


func _ready() -> void:
	var noir := ColorRect.new()
	noir.color = Color.BLACK
	noir.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(noir)
	_mot = Label.new()
	_mot.text = "Laissez le doigt posé pour sortir le roi de votre poche."
	_mot.set_anchors_preset(Control.PRESET_FULL_RECT)
	_mot.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_mot.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_mot.add_theme_font_size_override("font_size", 24)
	_mot.add_theme_color_override("font_color", Color("8a7a4a"))
	add_child(_mot)
	_anneau = Control.new()
	_anneau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_anneau.draw.connect(func() -> void:
		_anneau.draw_arc(Vector2.ZERO, 74.0, -PI / 2.0, -PI / 2.0 + TAU * clampf(_tenu / TENIR, 0.0, 1.0), 48, Apparence.OR_CLAIR, 7.0, true))
	add_child(_anneau)
	set_process(false)


func entrer() -> void:
	visible = true
	_doigt = -1
	_tenu = 0.0
	rappeler()
	get_viewport().disable_3d = true
	set_process(true)


## Comment en sortir, le temps de le lire : un écran tout noir ne consomme presque rien.
func rappeler() -> void:
	_mot.modulate.a = 1.0
	if _voile:
		_voile.kill()
	_voile = create_tween()
	_voile.tween_property(_mot, "modulate:a", 0.0, 6.0)


func sortir() -> void:
	if not visible:
		return
	visible = false
	get_viewport().disable_3d = false
	set_process(false)
	sortie.emit()


func _exit_tree() -> void:
	if visible:
		get_viewport().disable_3d = false


func _process(delta: float) -> void:
	_tenu = _tenu + delta if _doigt >= 0 else 0.0
	_anneau.position = _ou
	_anneau.queue_redraw()
	if _tenu >= TENIR:
		sortir()


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventScreenTouch:
		if event.pressed and _doigt < 0:
			_doigt = event.index
			_ou = event.position
			_tenu = 0.0
			_mot.modulate.a = 0.7
		elif not event.pressed and event.index == _doigt:
			_doigt = -1
			_mot.modulate.a = 0.0
	elif event is InputEventScreenDrag and event.index == _doigt and event.position.distance_to(_ou) > 60.0:
		_doigt = -1
	get_viewport().set_input_as_handled()
