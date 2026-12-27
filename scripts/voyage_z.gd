extends Node3D
## Les vitres du Tram Z (quête 7) : dehors, les siècles défilent. La cabine, elle, ne bouge jamais, et la caméra non plus : dans le
## casque, on est dans une pièce immobile dont les fenêtres montrent un paysage. Dessin : shaders/siecles.gdshader et
## outils/tram/siecles.py. Ce nœud se pose à l'origine de la salle « tram_z » (outils/blender/salle_tram_z.py).

signal arrive_a(annee: String)          # la rame vient d'entrer dans un siècle
signal fini()

const Sons := preload("res://scripts/sons.gd")
## Les rangées des frises, dans l'ordre du voyage.
const EPOQUES := ["2026", "1949", "1896", "1789", "1472", "1456"]
const HAUTS := [Color("141a44"), Color("8c9cae"), Color("5fb0e6"), Color("6c4a78"), Color("6f86a4"), Color("2a1f5e")]
const BAS := [Color("5a4a86"), Color("d8d2cc"), Color("ffe9bd"), Color("ff9a5e"), Color("cfd6d2"), Color("e0709a")]
const LUMIERES := [Color(0.66, 0.66, 0.92), Color(0.86, 0.88, 0.92), Color(1.0, 0.98, 0.92), Color(1.0, 0.84, 0.76), Color(0.84, 0.90, 0.96), Color(0.86, 0.72, 0.90)]
const LARGE := 3.6
const LONG := 14.0
const BAIES := [[1.55, 3.25], [3.55, 5.25], [5.55, 7.25], [7.55, 9.25], [9.55, 11.25], [11.75, 13.35]]
const GLACES := [[0.20, 1.02], [1.14, 2.46], [2.58, 3.40]]
## Le tram roule lentement ; le temps passé dans chaque siècle, et celui du tissage de l'un à l'autre.
const ALLURE := 5.2
const HALTE := 16 * 60.0 / 112.0      # quatre mesures de sons/airs/z_voyage.ogg : la musique change avec la fenêtre
const TISSAGE := 2.6
## Au terminus, il s'arrête là où la cruche passe devant la vitre, à main droite du poste de conduite.
const DEVANT_GASPARD := 23.75 - 10.4

var en_route := false
var presse := false                     # « peut-on aller plus vite ? »
var epoque := 0
var avance := 0.0
var vitesse := 0.0
var _matieres: Array[ShaderMaterial] = []
var _annee: Label3D
var _reste: Array = []                  # les siècles qui viennent encore
var _temps := 0.0
var _passe := 1.0
var _but := NAN                         # où s'arrêter, en mètres
var _roule: AudioStreamPlayer


func _ready() -> void:
	for g in 3:
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/siecles.gdshader")
		m.set_shader_parameter("loin", load("res://interface/siecles_loin.webp"))
		m.set_shader_parameter("pres", load("res://interface/siecles_pres.webp"))
		m.set_shader_parameter("genre", float(g))
		m.set_shader_parameter("hauts", PackedColorArray(HAUTS))
		m.set_shader_parameter("bas", PackedColorArray(BAS))
		m.set_shader_parameter("lumiere", PackedColorArray(LUMIERES))
		_matieres.append(m)
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		if g < 2:
			var z := -0.10 if g == 0 else LARGE + 0.10
			for b: Array in BAIES:
				_carreau(st, Vector3(b[0], 0.96, z), Vector3(b[1] - b[0], 0, 0), Vector3(0, 1.28, 0))
		else:
			for b: Array in GLACES:
				_carreau(st, Vector3(LONG + 0.05, 1.08, b[0]), Vector3(0, 0, b[1] - b[0]), Vector3(0, 1.30, 0))
		var mi := MeshInstance3D.new()
		mi.mesh = st.commit()
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
	_annee = Label3D.new()
	_annee.font = preload("res://polices/titres.ttf")
	_annee.font_size = 128
	_annee.pixel_size = 0.0021
	_annee.outline_size = 22
	_annee.modulate = Color("ffe08a")
	_annee.outline_modulate = Color("1e1730")
	_annee.rotation.y = -PI / 2
	_annee.position = Vector3(LONG - 0.02, 2.05, LARGE / 2)
	add_child(_annee)
	_roule = AudioStreamPlayer.new()
	_roule.stream = (load("res://sons/tram_z_roule.ogg") as AudioStreamOggVorbis).duplicate()
	(_roule.stream as AudioStreamOggVorbis).loop = true
	_roule.bus = "Bruits"
	add_child(_roule)
	poser(0)


func _carreau(st: SurfaceTool, o: Vector3, u: Vector3, v: Vector3) -> void:
	for p: Vector3 in [o, o + u, o + u + v, o, o + u + v, o + v]:
		st.add_vertex(p)


## Tout de suite dans ce siècle-là, à l'arrêt.
func poser(k: int) -> void:
	epoque = k
	en_route = false
	presse = false
	vitesse = 0.0
	_reste = []
	_passe = 1.0
	_but = NAN
	if k == EPOQUES.size() - 1:
		avance = DEVANT_GASPARD
	_regler(k, k)


## En voiture : les siècles donnés, l'un après l'autre (leurs rangées). Le dernier est le terminus.
func partir(siecles: Array) -> void:
	_reste = siecles.duplicate()
	en_route = true
	presse = false
	_temps = HALTE * 0.5                # on roule deux mesures avant que le siècle change
	_but = NAN


func combien() -> int:
	return _reste.size()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		_roule.stop()
		return
	var voulue := (ALLURE * (2.2 if presse else 1.0)) if en_route else 0.0
	if not is_nan(_but):                # il freine pour s'arrêter pile
		voulue = minf(voulue, sqrt(maxf(0.0, 2.0 * 0.9 * (_but - avance))) + 0.02)
	vitesse = move_toward(vitesse, voulue, delta * (1.6 if is_nan(_but) else 9.0))
	avance += vitesse * delta
	if vitesse > 0.05 and not _roule.playing:
		_roule.play()
	elif vitesse <= 0.03 and _roule.playing:
		_roule.stop()
	Sons.doser(_roule, linear_to_db(clampf(vitesse / ALLURE, 0.02, 1.0)) - (14.0 if Sons.parle() else 8.0))
	if _passe < 1.0:
		_passe = minf(_passe + delta / TISSAGE, 1.0)
	if en_route:
		_temps -= delta * (3.0 if presse else 1.0)
		if not is_nan(_but) and avance >= _but - 0.03 and _passe >= 1.0:
			en_route = false
			vitesse = 0.0
			fini.emit()
		elif _temps <= 0.0 and not _reste.is_empty() and _passe >= 1.0:
			_changer(int(_reste.pop_front()))
	for m in _matieres:
		m.set_shader_parameter("avance", avance)
		m.set_shader_parameter("passe", _passe)


func _changer(k: int) -> void:
	_regler(epoque, k)
	epoque = k
	_passe = 0.0
	_temps = HALTE
	Sons.jouer("tissage", -8.0)
	if _reste.is_empty():
		# Assez loin pour freiner en douceur, et juste devant la bonne vitre si c'est le terminus de 1456.
		var ici := avance + 30.0
		_but = ici + fposmod(DEVANT_GASPARD - ici, 25.0) if k == EPOQUES.size() - 1 else ici
	arrive_a.emit(EPOQUES[k])


func _regler(d: int, v: int) -> void:
	for m in _matieres:
		m.set_shader_parameter("de", float(d))
		m.set_shader_parameter("vers", float(v))
		m.set_shader_parameter("avance", avance)
		m.set_shader_parameter("passe", _passe)
	_annee.text = EPOQUES[v]
