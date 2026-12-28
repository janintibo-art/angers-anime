extends Node3D
## Le petit théâtre du roi, pour le casque : une toile tendue entre deux rideaux, une rampe de bougies, un pigeon ouvreur. Les scènes
## filmées, les petits jeux, les voyages et l'écran-titre s'y regardent assis : l'image bouge, la salle jamais, et l'estomac non plus.
## Tout est bâti ici, ombres peintes comprises ; il n'y a que le pigeon à éclairer.

const Apparence := preload("res://scripts/apparence.gd")
const Perso := preload("res://scripts/personnage.gd")
## Le milieu de la toile et sa largeur ; l'œil du spectateur assis est à SIEGE.
const TOILE := Vector3(0.0, 1.72, -3.1)
const LARGEUR := 3.7
const SIEGE := Vector3(0.0, 1.55, -0.55)       # assez près pour que l'écrit remplisse le regard
const SCENE := 0.46               # la hauteur du plancher de scène
const NOIR := Color(0.028, 0.022, 0.050)
const ROUGE := Color(0.50, 0.085, 0.13)
const DORE := Color(0.80, 0.60, 0.25)
const CHENE := Color(0.36, 0.22, 0.135)

var ouvreur: Node3D
var _st: SurfaceTool


func _ready() -> void:
	_st = SurfaceTool.new()
	_st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_plancher()
	_scene()
	_cadre()
	for cote in [-1.0, 1.0]:
		_rideau(cote * 2.02, cote * 3.35)
	_lambrequin()
	var mi := MeshInstance3D.new()
	mi.mesh = _st.commit()
	mi.material_override = _peinture()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	_st = null
	var nom := Label3D.new()
	nom.text = "Petit Théâtre du Roi"
	nom.font = Apparence.TITRE
	nom.font_size = 96
	nom.outline_size = 18
	nom.pixel_size = 0.0021
	nom.modulate = Color(0.98, 0.84, 0.52)
	nom.outline_modulate = Color(0.20, 0.04, 0.07)
	nom.position = Vector3(0.0, 3.13, -2.72)
	nom.double_sided = false
	add_child(nom)
	var soleil := DirectionalLight3D.new()       # la lumière de la toile, sur le pigeon et sur les mains du roi
	soleil.rotation_degrees = Vector3(-38.0, 155.0, 0.0)
	soleil.light_color = Color(1.0, 0.92, 0.80)
	soleil.light_energy = 0.75
	add_child(soleil)
	ouvreur = Perso.creer("pixel")
	if ouvreur:
		ouvreur.scale *= 1.35
		ouvreur.position = Vector3(2.42, SCENE, -2.52)
		ouvreur.rotation.y = PI * 0.80
		add_child(ouvreur)


## Le fond de la salle : on n'y voit goutte, à part une lueur tiède sur tout.
static func air() -> Environment:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = NOIR
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.80, 0.72, 0.66)
	e.ambient_light_energy = 0.55
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	return e


static func _peinture() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


# --- Peindre ------------------------------------------------------------------------------------------

func _face(p: Array, c: Array) -> void:
	for k in [0, 1, 2, 0, 2, 3]:
		_st.set_color(c[k])
		_st.add_vertex(p[k])


static func _vers_le_noir(c: Color, part: float) -> Color:
	return c.lerp(NOIR, clampf(part, 0.0, 1.0))


## Des lattes de chêne qui se perdent dans le noir, et le tapis rouge jusqu'à la scène.
func _plancher() -> void:
	var alea := RandomNumberGenerator.new()
	alea.seed = 1409
	var large := 0.34
	for i in range(-16, 16):
		var teinte := CHENE.darkened(alea.randf_range(0.10, 0.34))
		for k in 10:
			var z := -3.4 + k * 0.85
			var p := [Vector3(i * large + 0.006, 0.0, z), Vector3((i + 1) * large - 0.006, 0.0, z), Vector3((i + 1) * large - 0.006, 0.0, z + 0.85), Vector3(i * large + 0.006, 0.0, z + 0.85)]
			_face(p, p.map(func(v: Vector3) -> Color: return _vers_le_noir(teinte, _penombre(v))))
	for k in 12:
		var z := -2.5 + k * 0.42
		for b in [[-0.62, -0.55, DORE.darkened(0.25)], [-0.55, 0.55, ROUGE.darkened(0.15)], [0.55, 0.62, DORE.darkened(0.25)]]:
			var p := [Vector3(b[0], 0.006, z), Vector3(b[1], 0.006, z), Vector3(b[1], 0.006, z + 0.42), Vector3(b[0], 0.006, z + 0.42)]
			_face(p, p.map(func(v: Vector3) -> Color: return _vers_le_noir(b[2], _penombre(v))))


## La lumière vient de la toile et de la rampe : plus on s'en éloigne, moins on y voit.
static func _penombre(v: Vector3) -> float:
	return smoothstep(0.6, 4.6, Vector2(v.x * 0.9, v.z + 2.6).length()) * 0.98 + 0.02


func _scene() -> void:
	var devant := -2.45
	for i in range(-14, 14):
		var x := i * 0.25
		var teinte := CHENE.lightened(0.06 + 0.05 * float(posmod(i * 7, 5)) / 5.0)
		_face([Vector3(x + 0.004, SCENE, -3.45), Vector3(x + 0.246, SCENE, -3.45), Vector3(x + 0.246, SCENE, devant), Vector3(x + 0.004, SCENE, devant)],
			[teinte.darkened(0.35), teinte.darkened(0.35), teinte, teinte])
	_face([Vector3(-3.5, SCENE - 0.05, devant), Vector3(3.5, SCENE - 0.05, devant), Vector3(3.5, 0.0, devant), Vector3(-3.5, 0.0, devant)],
		[ROUGE.darkened(0.30), ROUGE.darkened(0.30), ROUGE.darkened(0.75), ROUGE.darkened(0.75)])
	_barre(Vector3(-3.5, SCENE - 0.055, devant - 0.02), Vector3(3.5, SCENE + 0.012, devant + 0.03), DORE)
	# La rampe : neuf coquilles, et derrière chacune une lueur de bougie.
	for i in 9:
		var x := (i - 4) * 0.62
		_coquille(Vector3(x, SCENE + 0.012, devant - 0.03), 0.10)


func _coquille(c: Vector3, r: float) -> void:
	var avant := []
	for k in 9:
		var a := PI * k / 8.0
		var pli := 1.0 + 0.07 * (1.0 if k % 2 == 0 else -1.0)
		avant.append(c + Vector3(cos(a) * r * pli, sin(a) * r * 0.92 * pli, 0.0))
	for k in 8:
		var clair := DORE.lightened(0.10 if k % 2 == 0 else -0.12)
		_face([c, avant[k], avant[k + 1], c], [clair.darkened(0.45), clair, clair, clair.darkened(0.45)])
		# La lueur, côté scène : on ne voit que ce qui dépasse.
		var chaud := Color(1.0, 0.80, 0.42)
		_face([avant[k] + Vector3(0, 0, -0.01), avant[k + 1] + Vector3(0, 0, -0.01), c + (avant[k + 1] - c) * 1.16 + Vector3(0, 0, -0.012), c + (avant[k] - c) * 1.16 + Vector3(0, 0, -0.012)],
			[chaud, chaud, Color(0.55, 0.30, 0.13), Color(0.55, 0.30, 0.13)])


## Une baguette, plus claire dessus que dessous.
func _barre(a: Vector3, b: Vector3, teinte: Color) -> void:
	var haut := teinte.lightened(0.22)
	var bas := teinte.darkened(0.42)
	var x := [a.x, b.x]
	_face([Vector3(x[0], b.y, b.z), Vector3(x[1], b.y, b.z), Vector3(x[1], a.y, b.z), Vector3(x[0], a.y, b.z)], [haut, haut, bas, bas])
	_face([Vector3(x[0], b.y, a.z), Vector3(x[1], b.y, a.z), Vector3(x[1], b.y, b.z), Vector3(x[0], b.y, b.z)], [teinte, teinte, haut, haut])
	_face([Vector3(x[0], a.y, b.z), Vector3(x[1], a.y, b.z), Vector3(x[1], a.y, a.z), Vector3(x[0], a.y, a.z)], [bas, bas, bas, bas])
	for i in 2:
		_face([Vector3(x[i], b.y, a.z), Vector3(x[i], b.y, b.z), Vector3(x[i], a.y, b.z), Vector3(x[i], a.y, a.z)], [teinte, haut, bas, bas])


func _cadre() -> void:
	var l := LARGEUR * 0.5
	var h := LARGEUR * 9.0 / 32.0
	var e := 0.075
	var z := TOILE.z
	for y in [TOILE.y + h, TOILE.y - h - e]:
		_barre(Vector3(-l - e, y, z - 0.03), Vector3(l + e, y + e, z + 0.06), DORE)
	for x in [-l - e, l]:
		_barre(Vector3(x, TOILE.y - h, z - 0.03), Vector3(x + e, TOILE.y + h, z + 0.055), DORE.darkened(0.06))
	# Un mur sombre derrière : la toile ne flotte pas dans le vide.
	_face([Vector3(-3.6, 3.6, z - 0.12), Vector3(3.6, 3.6, z - 0.12), Vector3(3.6, SCENE, z - 0.12), Vector3(-3.6, SCENE, z - 0.12)],
		[NOIR, NOIR, Color(0.10, 0.045, 0.085), Color(0.10, 0.045, 0.085)])


## Un pan de velours : des plis qui s'ouvrent vers le bas, retenu à mi-hauteur par une embrasse d'or.
func _rideau(x0: float, x1: float) -> void:
	var n := 44
	var m := 14
	var sens := signf(x1)
	var points := []
	for j in m + 1:
		var v := float(j) / m                                  # 0 en haut
		var pince := exp(-pow((v - 0.62) / 0.13, 2.0))           # l'embrasse tire l'étoffe vers le côté
		var rang := []
		for i in n + 1:
			var u := float(i) / n
			var x := lerpf(x0 + sens * pince * 0.52, x1, u)
			var onde := sin(u * TAU * 6.5 + sin(v * 4.0) * 0.35)
			var creux := 0.055 + 0.045 * v
			var ombre := 0.5 + 0.5 * onde
			var c := ROUGE.darkened(0.62).lerp(ROUGE.lightened(0.10), ombre)
			c = _vers_le_noir(c, smoothstep(0.35, 0.0, v) * 0.55 + smoothstep(0.35, 1.0, u) * 0.55)
			rang.append([Vector3(x, lerpf(3.42, SCENE + 0.01, v), -2.86 + onde * creux * (1.0 - pince * 0.6)), c])
		points.append(rang)
	for j in m:
		for i in n:
			var a: Array = points[j][i]
			var b: Array = points[j][i + 1]
			var c: Array = points[j + 1][i + 1]
			var d: Array = points[j + 1][i]
			_face([a[0], b[0], c[0], d[0]], [a[1], b[1], c[1], d[1]])
	var y := lerpf(3.42, SCENE, 0.62)
	_barre(Vector3(minf(x0 + sens * 0.48, x1), y - 0.035, -2.80), Vector3(maxf(x0 + sens * 0.48, x1), y + 0.035, -2.76), DORE)


## Le haut du cadre de scène : cinq festons de velours et leur frange.
func _lambrequin() -> void:
	var n := 90
	for i in n:
		var col := []
		for k in 2:
			var u := float(i + k) / n
			var x := lerpf(-3.4, 3.4, u)
			var f := absf(sin(u * PI * 5.0))
			var bas := 3.03 - 0.17 * f
			var plis := 0.5 + 0.5 * sin(u * TAU * 32.0)
			var c := ROUGE.darkened(0.45).lerp(ROUGE, plis)
			c = _vers_le_noir(c, smoothstep(0.55, 1.0, absf(u - 0.5) * 2.0) * 0.5)
			col.append([x, bas, c, -2.76 + 0.018 * plis])
		var g: Array = col[0]
		var d: Array = col[1]
		_face([Vector3(g[0], 3.45, -2.80), Vector3(d[0], 3.45, -2.80), Vector3(d[0], d[1], d[3]), Vector3(g[0], g[1], g[3])], [_vers_le_noir(g[2], 0.7), _vers_le_noir(d[2], 0.7), d[2], g[2]])
		var or_haut := DORE.lightened(0.15) if i % 2 == 0 else DORE.darkened(0.15)
		_face([Vector3(g[0], g[1], g[3] + 0.002), Vector3(d[0], d[1], d[3] + 0.002), Vector3(d[0], d[1] - 0.055, d[3] + 0.002), Vector3(g[0], g[1] - 0.055, g[3] + 0.002)],
			[or_haut, or_haut, or_haut.darkened(0.45), or_haut.darkened(0.45)])
