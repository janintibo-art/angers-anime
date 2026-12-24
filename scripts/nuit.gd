extends CanvasLayer
## Une nuit chez un ami du roi. Il se couche comme il a été sculpté, sur le dos et les mains jointes, et ce qu'il rêve
## s'écrit dans le noir, d'une main penchée. Puis il fait jour.

const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const MAIN := preload("res://polices/main.ttf")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
## De la tête aux pieds, et du dos au milieu du corps.
const TAILLE := 1.80
const DOS := 0.13

var _camera: Camera3D
var _voile: ColorRect
var _reve: Label
var _suite: Label
var _logis: Node3D
var _passe := false


func _init() -> void:
	layer = 33


func _ready() -> void:
	_voile = ColorRect.new()
	_voile.color = Color(0.05, 0.05, 0.15, 0.40)      # les lampes sont éteintes
	_voile.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_voile)
	_reve = _ligne(34)
	_reve.offset_left = 220.0
	_reve.offset_right = -220.0
	_suite = _ligne(20)
	_suite.text = "Toucher l'écran pour se réveiller" if Tactile.actif() else Casque.dire("E : se réveiller")
	_suite.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_suite.offset_bottom = -46.0


func _ligne(taille: int) -> Label:
	var l := Label.new()
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_override("font", MAIN)
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_color", Color("e8e4ff"))
	l.add_theme_constant_override("line_spacing", 8)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.modulate.a = 0.0
	add_child(l)
	return l


## `lit` : [x, y, z du milieu du lit, de quel côté va la tête (0 : vers +z)] ; `oeil` : d'où on le regarde.
func coucher(logis: Node3D, maison: String, lit: Array, oeil: Vector3) -> void:
	_logis = logis
	var piece: Node3D = logis.interieurs.pieces[logis.interieurs.dedans]
	var pieds := Vector3(lit[0], float(lit[1]) + DOS, lit[2]) - Vector3(sin(lit[3]), 0, cos(lit[3])) * TAILLE * 0.5
	logis.asseoir_le_roi(maison, [pieds.x, pieds.y, pieds.z, lit[3], 2.0], "gisant")
	(logis.joueur.get("corps_visuel") as Node3D).rotation.x = PI / 2.0      # le geste est debout, c'est lui qui s'allonge
	_camera = Camera3D.new()
	_camera.fov = 44.0
	_camera.near = 0.06
	add_child(_camera)
	_camera.look_at_from_position(piece.position + oeil, piece.position + Vector3(lit[0], float(lit[1]) + 0.12, lit[2]))
	_camera.current = true


## Il dort ; on lit son rêve par-dessus son épaule. Il se réveille quand on veut.
func rever(texte: String) -> void:
	var tw := create_tween()
	tw.tween_interval(1.6)
	tw.tween_property(_voile, "color:a", 0.80, 1.4)
	tw.tween_property(_reve, "modulate:a", 1.0, 1.0)
	tw.tween_interval(0.8)
	tw.tween_property(_suite, "modulate:a", 0.7, 0.6)
	_reve.text = texte
	await get_tree().create_timer(3.4).timeout
	_passe = false
	var reste := 4.0 + texte.length() / 11.0
	while reste > 0.0 and not _passe:
		reste -= get_process_delta_time()
		await get_tree().process_frame


func _input(event: InputEvent) -> void:
	if event.is_action_pressed(&"interagir") or event.is_action_pressed(&"ui_accept") or (event is InputEventScreenTouch and event.pressed) or (event is InputEventMouseButton and event.pressed):
		_passe = true
	if not event is InputEventMouseMotion:
		get_viewport().set_input_as_handled()


func lever() -> void:
	(_logis.joueur.get("corps_visuel") as Node3D).rotation.x = 0.0
	(_logis.joueur.get("camera") as Camera3D).current = true
