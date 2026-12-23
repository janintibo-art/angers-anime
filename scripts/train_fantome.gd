extends Node3D
## Le train de 1948. On abaisse le levier, le feu passe au vert, et quelque chose traverse le tunnel, la voiture arrêtée, le
## heurtoir et le mur du fond. Trois chapeaux s'envolent sur le quai. Après, il n'y avait rien.

signal passe

const Objets := preload("res://scripts/objets_dessous.gd")
const Sons := preload("res://scripts/sons.gd")
const VOIE := -0.80            # l'axe de la voie, dans le repère du tunnel
const LONGUEUR := 44.0
const DEPART := -12.0
const ALLURE := 10.5
## Le temps que le bruit arrive avant lui, puis celui qu'il faut pour que tout se taise.
const APPROCHE := 1.9
const FEU := Vector3(35.44, 2.42, 1.90)

var repere: Transform3D
var temps := 0.0
var _mat: ShaderMaterial
var _train: Node3D
var _lueur: OmniLight3D
var _feu: Node3D
var _chapeaux := []
var _fini := false


func preparer(p_repere: Transform3D) -> void:
	repere = p_repere
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/fantome.gdshader")
	_mat.set_shader_parameter("sortie", repere.origin)
	_mat.set_shader_parameter("le_long", repere.basis.x)
	_mat.set_shader_parameter("longueur", LONGUEUR)
	_train = Node3D.new()
	add_child(_train)
	for k in 3:
		var m := _spectre("train_fantome" if k == 0 else "voiture_fantome")
		m.position.z = 0.0 if k == 0 else 7.6 + 8.9 * (k - 1)
		_train.add_child(m)
	# Il va vers -z : on tourne ce -z vers le fond du tunnel.
	# Un rien plus large que la voiture arrêtée : on le voit lui passer autour.
	_train.global_basis = Basis(Vector3.UP, atan2(-repere.basis.x.x, -repere.basis.x.z)).scaled_local(Vector3(1.12, 1.10, 1.0))
	_lueur = OmniLight3D.new()
	_lueur.light_color = Color(0.62, 0.92, 1.0)
	_lueur.omni_range = 9.0
	_lueur.light_energy = 0.0
	add_child(_lueur)
	_feu = Node3D.new()
	add_child(_feu)
	_feu.global_position = repere * FEU
	var verre := MeshInstance3D.new()
	var b := SphereMesh.new()
	b.radius = 0.085
	b.height = 0.17
	verre.mesh = b
	var vert := StandardMaterial3D.new()
	vert.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	vert.albedo_color = Color(0.45, 1.0, 0.62)
	verre.material_override = vert
	verre.scale = Vector3(0.35, 1.0, 1.0)
	verre.basis = repere.basis * verre.basis
	_feu.add_child(verre)
	for k in 3:
		var c := _spectre("chapeau_fantome")
		c.visible = false
		add_child(c)
		_chapeaux.append(c)
	_placer()
	Sons.jouer("interrupteur", -2.0, 0.7)
	Sons.jouer("train_fantome", -1.0)


func _spectre(nom: String) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = Objets.maille(nom)
	m.material_override = _mat
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m


## Où est son fanal, en mètres depuis l'entrée du tunnel.
func tete() -> float:
	return DEPART + ALLURE * maxf(temps - APPROCHE, 0.0)


func _placer() -> void:
	var x := tete()
	_train.global_position = repere * Vector3(x - 3.0, 0.0, VOIE)
	_lueur.global_position = repere * Vector3(clampf(x - 6.0, 1.0, LONGUEUR - 2.0), 1.9, VOIE + 0.9)
	_lueur.light_energy = 1.3 * smoothstep(-8.0, 6.0, x) * (1.0 - smoothstep(LONGUEUR + 8.0, LONGUEUR + 26.0, x))
	_mat.set_shader_parameter("presence", smoothstep(DEPART, DEPART + 8.0, x))


func _process(delta: float) -> void:
	if _fini or _train == null:
		return
	temps += delta
	_placer()
	var x := tete()
	for k in 3:
		var c := _chapeaux[k] as Node3D
		var t := (x - 27.5 - 2.2 * k) / ALLURE
		c.visible = t > 0.0 and t < 2.6
		if c.visible:
			# Ils montent d'un coup, planent, et s'en vont avec lui.
			var haut := 1.72 + 1.25 * (1.0 - exp(-3.4 * t)) - 0.55 * maxf(t - 1.0, 0.0)
			c.global_position = repere * Vector3(28.0 + 2.2 * k + 2.4 * t + 1.6 * t * t, haut, 1.45 - 0.35 * t + 0.2 * sin(t * 4.0 + k))
			c.global_basis = Basis(Vector3.UP, t * (3.0 + k)) * Basis(Vector3.RIGHT, 0.35 * sin(t * 5.0 + k * 2.0))
	if x > LONGUEUR + 27.0:
		_fini = true
		passe.emit()
