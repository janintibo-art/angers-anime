extends Node3D
## La Brodeuse (quête 6) : une dame de fils dans un vitrail imaginaire, au-dessus du petit orgue. Elle se tisse rang par rang, cligne des
## yeux, parle du bout du fil, et montre les cinq sceaux sur cinq tambours. Le reste du jeu lui parle comme à un pigeon (pigeon.gd :
## mine, ouverture, cible). L'ouvrage : outils/orgue/brodeuse.py. Elle n'est chargée que lorsqu'on entre dans la cathédrale.

const Sons := preload("res://scripts/sons.gd")
const Qualite := preload("res://scripts/qualite.gd")
const TAILLE := Vector2(4.4, 6.6)
## Le bas de l'ouvrage, dans la salle : juste au-dessus des tuyaux, sous la rose du nord.
const PIED := Vector3(55.8, 4.45, 0.75)
const VISAGE := Vector3(55.8, 8.35, 0.75)
const RANGS := {"neutre": 0, "gaie": 1, "malice": 2, "severe": 3, "inquiet": 4, "tristesse": 5, "tendresse": 6}
## Ce que les autres humeurs lui empruntent.
const COMME := {"joie": "gaie", "colere": "severe", "surprise": "inquiet", "peur": "inquiet", "curieux": "neutre", "las": "tendresse", "douleur": "tristesse", "sonne": "inquiet", "": "neutre"}
## La forme de sa bouche : droite, un sourire, triste, un coin plus haut que l'autre.
const BOUCHES := {"neutre": 1, "gaie": 1, "malice": 3, "severe": 0, "inquiet": 2, "tristesse": 2, "tendresse": 1}
## Où se tiennent les tambours, autour d'elle, dans l'ordre des quêtes.
const TAMBOURS := [Vector3(-2.95, 2.55, 0.5), Vector3(-1.95, 1.35, 0.6), Vector3(0.0, 0.85, 0.7), Vector3(1.95, 1.35, 0.6), Vector3(2.95, 2.55, 0.5)]

var ouverture := 0.0
var cible: Node3D
var _ouvrage: ShaderMaterial
var _gloire: ShaderMaterial
var _part := 0.0                   # combien d'elle est tissé
var _menee: Tween
var _sceaux: Array[ShaderMaterial] = []
var _mine := "neutre"
var _rire := 0.0                   # elle ne garde pas les yeux fermés toute une phrase
var _prochain_clin := 2.0
var _clin := 0.0
var _levres := 0.0
var _t := 0.0
var _part_en_allee := false
var _endormie := false             # le temps de la broder, elle garde les yeux clos


func _ready() -> void:
	position = PIED
	set_meta("pigeon", self)
	set_meta("bulle", VISAGE.y - PIED.y - 0.7)
	set_meta("haut", 2.0)
	_gloire = _toile("res://shaders/gloire.gdshader", Vector2(10.0, 11.0), Vector3(0, TAILLE.y * 0.5, -0.35))
	_ouvrage = _toile("res://shaders/brodeuse.gdshader", TAILLE, Vector3(0, TAILLE.y * 0.5, 0))
	_ouvrage.set_shader_parameter("ouvrage", load("res://textures/brodeuse.webp"))
	_ouvrage.set_shader_parameter("mines", load("res://textures/brodeuse_mines.webp"))
	for k in TAMBOURS.size():
		var m := _toile("res://shaders/sceau_brode.gdshader", Vector2(1.16, 1.16), TAMBOURS[k])
		m.set_shader_parameter("planche", load("res://textures/brodeuse_sceaux.webp"))
		m.set_shader_parameter("rang", float(k + 1))
		m.set_shader_parameter("presence", 0.0)
		m.set_shader_parameter("brode", 0.0)          # une valeur, même nulle : sans elle, rien à animer
		_sceaux.append(m)
	_tisser(0.0)
	mine("")


func _toile(matiere: String, taille: Vector2, ou: Vector3) -> ShaderMaterial:
	var mi := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = taille
	mi.mesh = q
	var m := ShaderMaterial.new()
	m.shader = load(matiere)
	m.render_priority = get_child_count()
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	mi.position = ou
	return m


func _tisser(part: float) -> void:
	_part = part
	visible = part > 0.0
	_ouvrage.set_shader_parameter("tisse", part)
	_gloire.set_shader_parameter("force", smoothstep(0.0, 0.8, part))


## Elle est là, ou elle n'y est plus. Reprise en route, la partie la retrouve déjà tissée.
func presence(oui: bool) -> void:
	if oui and _part <= 0.0 and _menee == null:
		_part_en_allee = false
		_tisser(1.0)
	elif not oui and _part > 0.0 and not _part_en_allee:
		adieu()


## Elle se tisse, en `duree` secondes : la grande scène s'en charge (scene_brodeuse.gd).
func paraitre(duree: float) -> void:
	_part_en_allee = false
	_endormie = true
	_mener(1.0, duree)


func ouvrir_les_yeux() -> void:
	_endormie = false
	_prochain_clin = 1.2
	if _menee and not _part_en_allee:      # la scène est passée avant la fin de l'ouvrage
		_menee.kill()
		_menee = null
		_tisser(1.0)


## Elle se défait par le haut, et le dernier fil s'en va dans la rose.
func adieu() -> void:
	if _part_en_allee or _part <= 0.0:
		return
	_part_en_allee = true
	Sons.jouer("fil", -5.0)
	for m in _sceaux:
		if float(m.get_shader_parameter("presence")) > 0.0:
			create_tween().tween_property(m, "shader_parameter/presence", 0.0, 0.8)
	_mener(0.0, 3.6)


func _mener(vers: float, duree: float) -> void:
	if _menee:
		_menee.kill()
	_menee = create_tween()
	if not Qualite.option("effets"):
		duree = minf(duree, 1.0)
	_menee.tween_method(_tisser, _part, vers, duree).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_menee.tween_callback(func() -> void: _menee = null)


## `gagnes` : combien de sceaux se brodent. 0 : les cinq tambours, tracés à la craie ; 3 : ceux que le roi a déjà ; 5 : on montre les deux autres.
func sceaux(gagnes: int) -> void:
	match gagnes:
		0:
			for k in _sceaux.size():
				var tw := create_tween()
				tw.tween_interval(0.14 * k)
				tw.tween_callback(Sons.jouer.bind("fil", -9.0, 0.9 + 0.07 * k))
				tw.tween_property(_sceaux[k], "shader_parameter/presence", 1.0, 0.5)
		3:
			for k in 3:
				_broder(k, 1.0, 1.3 * k)
		_:
			for k in [3, 4]:            # pas encore gagnés : un seul tour de fil, pour donner envie
				_broder(k, 0.42, 0.9 * (k - 3))


func _broder(k: int, jusqu_ou: float, attente: float) -> void:
	_sceaux[k].set_shader_parameter("presence", 1.0)
	var tw := create_tween()
	tw.tween_interval(attente + 0.01)
	tw.tween_callback(Sons.jouer.bind("tissage", -11.0, 1.1))
	tw.tween_property(_sceaux[k], "shader_parameter/brode", jusqu_ou, 1.2)


## Une humeur de dialogue ; vide : la sienne.
func mine(humeur: String) -> void:
	_mine = COMME.get(humeur, humeur)
	if not RANGS.has(_mine):
		_mine = "neutre"
	_rire = 1.7 if _mine == "gaie" else 0.0


func _process(delta: float) -> void:
	if not visible or _ouvrage == null:
		return
	_t += delta
	_rire = maxf(_rire - delta, 0.0)
	_prochain_clin -= delta
	if _prochain_clin <= 0.0:
		_prochain_clin = randf_range(1.8, 4.6)
		_clin = 0.13
	_clin -= delta
	_levres = lerpf(_levres, ouverture, 1.0 - exp(-delta * 30.0))
	_ouvrage.set_shader_parameter("regard", float(RANGS[_mine] if _mine != "gaie" or _rire > 0.0 else RANGS["tendresse"]))
	_ouvrage.set_shader_parameter("ferme", 1.0 if _clin > 0.0 or _endormie else 0.0)
	_ouvrage.set_shader_parameter("forme", float(BOUCHES[_mine]))
	_ouvrage.set_shader_parameter("ouvre", 0.0 if _levres < 0.10 else (1.0 if _levres < 0.42 else 2.0))
	(get_child(1) as Node3D).position.y = TAILLE.y * 0.5 + 0.04 * sin(_t * 0.8)
