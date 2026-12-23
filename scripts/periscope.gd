extends "res://scripts/petit_jeu.gd"
## Le périscope du salon aux hublots. Il sort de la Maine, au ras de l'eau, et c'est la vraie ville que l'on voit au bout, avec son
## heure et son temps. On tourne avec les flèches, la souris ou le doigt ; on appuie sans glisser, et il redescend.

const Objets := preload("res://scripts/objets_dessous.gd")
## Où est la lentille : au milieu de la rivière, entre le pont de Verdun et le château.
const LENTILLE := Vector3(-216.0, 0.56, -262.0)
## Ce que l'on reconnaît d'ici : où c'est, et combien de degrés cela prend.
const VUES := {
	"Le pont de Verdun": [Vector2(-196, -296), 26.0], "Le château": [Vector2(-281, 68), 9.0], "La cathédrale": [Vector2(52, -36), 6.0],
	"Le pont de la Basse-Chaîne": [Vector2(-584, -14), 7.0], "L'église de la Trinité": [Vector2(-404, -522), 6.0], "Les quais de la Doutre": [Vector2(-420, -262), 16.0],
}
const ALLURE := 0.75

var dessous: Node3D
var cap := 3.27                # vers le château
var _elan := 0.0
var _tangage := 0.035
var _verre: ColorRect
var _lettres := {}
var _nom: Label
var _canards: Node3D
var _depuis := -1.0            # quand on a posé le doigt, et de combien on l'a bougé
var _bouge := 0.0


func batir() -> void:
	layer = 18                    # sous les phrases du narrateur (histoire.gd)
	_verre = ColorRect.new()
	_verre.set_anchors_preset(Control.PRESET_FULL_RECT)
	_verre.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/lentille.gdshader")
	_verre.material = m
	add_child(_verre)
	for l: String in ["N", "E", "S", "O"]:
		var e := Label.new()
		e.text = l
		e.size = Vector2(40, 40)
		e.pivot_offset = e.size * 0.5
		e.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		e.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		e.add_theme_font_override("font", MAIN)
		e.add_theme_font_size_override("font_size", 30)
		e.add_theme_color_override("font_color", Color("3a1c12"))
		add_child(e)
		_lettres[l] = e
	_nom = _ligne(27, -196.0, -150.0)


func commencer() -> void:
	oeil.near = 0.12
	oeil.far = 2600.0
	oeil.fov = 38.0
	# La consigne dans le noir, à gauche du verre : rien ne se lit par-dessus la ville.
	_consigne.set_anchors_preset(Control.PRESET_CENTER_LEFT)
	_consigne.offset_left = 28.0 + (Tactile.marges().x if Tactile.actif() else 0.0)
	_consigne.offset_right = _consigne.offset_left + 220.0
	_consigne.offset_top = -80.0
	_consigne.offset_bottom = 80.0
	_consigne.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	consigne("Souris ou flèches : tourner.\nE : redescendre.", "Glissez le doigt pour tourner.\nTouchez pour redescendre.")
	_canards = Node3D.new()
	add_child(_canards)
	for k in 3 if dessous.royaume.tours > 0 else 1:
		var c := Objets.objet("canard", false)
		c.scale = Vector3.ONE * (1.7 if k == 0 else 1.4)
		_canards.add_child(c)
	jouer(0.0)


func jouer(delta: float) -> void:
	_elan = move_toward(_elan, Input.get_axis(&"gauche", &"droite"), delta * 3.0)
	cap = fposmod(cap + _elan * ALLURE * delta, TAU)
	oeil.position = LENTILLE + Vector3(0, 0.045 * sin(temps * 0.9), 0)
	oeil.rotation = Vector3(_tangage, -cap, 0)
	# L'écran a pu tourner ou changer de taille.
	var t := get_viewport().get_visible_rect().size
	(_verre.material as ShaderMaterial).set_shader_parameter("format", t.x / t.y)
	(_verre.material as ShaderMaterial).set_shader_parameter("cap", cap / TAU)
	var k := 0
	for l: String in _lettres:
		var a := k * PI * 0.5 - cap
		var e := _lettres[l] as Label
		e.position = t * 0.5 + Vector2(sin(a), -cos(a)) * t.y * 0.443 - e.size * 0.5
		e.rotation = a
		k += 1
	_nommer(delta)
	_promener_les_canards()


## Le nom de ce qui passe au milieu du verre.
func _nommer(delta: float) -> void:
	var trouve := ""
	var mieux := 1.0
	for nom: String in VUES:
		var d: Vector2 = VUES[nom][0] - Vector2(LENTILLE.x, LENTILLE.z)
		var ecart := absf(rad_to_deg(angle_difference(cap, atan2(d.x, -d.y)))) / float(VUES[nom][1])
		if ecart < mieux:
			mieux = ecart
			trouve = nom
	if trouve != "" and trouve != _nom.text and _nom.modulate.a < 0.05:
		_nom.text = trouve
	_nom.modulate.a = move_toward(_nom.modulate.a, 1.0 if trouve == _nom.text and trouve != "" else 0.0, delta * 4.0)


## Un canard passe devant la lentille, s'arrête, regarde qui est là-dedans, et repart.
func _promener_les_canards() -> void:
	var t := temps - 4.0
	for k in _canards.get_child_count():
		var c := _canards.get_child(k) as Node3D
		var s := t - 0.55 * k
		c.visible = s > 0.0 and s < 15.0
		if not c.visible:
			continue
		var arret := smoothstep(5.0, 6.2, s) * (1.0 - smoothstep(8.6, 9.8, s))
		var a := 1.95 + 0.30 * (s - 1.9 * smoothstep(5.0, 9.8, s))
		var d := Vector3(sin(a), 0, -cos(a))
		c.position = Vector3(LENTILLE.x, 0.0, LENTILLE.z) + d * (1.55 + 0.22 * k) + Vector3(0, 0.02 + 0.025 * sin(temps * 2.6 + k), 0)
		c.basis = Basis.looking_at(Vector3(cos(a), 0, sin(a)).lerp(-d, arret).normalized()).scaled(Vector3.ONE * (1.7 if k == 0 else 1.4))
		if k == 0 and arret > 0.95 and not c.has_meta("coin"):
			c.set_meta("coin", true)
			Sons.jouer("canard", -6.0)


func _input(event: InputEvent) -> void:
	if not en_jeu:
		return
	if event is InputEventScreenTouch or (event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT):
		if event.pressed:
			_depuis = temps
			_bouge = 0.0
		elif _depuis >= 0.0 and temps - _depuis < 0.45 and _bouge < 18.0 and temps > 0.6:
			finir(0)
	elif event is InputEventScreenDrag:
		_tourner(event.relative, 0.0030)
	elif event is InputEventMouseMotion:
		_tourner(event.relative, 0.0016)
	elif temps > 0.6 and (event.is_action_pressed(&"interagir") or event.is_action_pressed(&"ui_accept") or event.is_action_pressed(&"ui_cancel")):
		finir(0)
	elif not (event is InputEventKey or event is InputEventJoypadButton):
		return
	get_viewport().set_input_as_handled()


func _tourner(de: Vector2, pas: float) -> void:
	_bouge += de.length()
	cap = fposmod(cap + de.x * pas, TAU)
	_tangage = clampf(_tangage - de.y * pas * 0.6, -0.06, 0.20)
