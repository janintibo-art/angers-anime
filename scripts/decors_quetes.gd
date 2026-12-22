extends RefCounted
## Les deux décors de quête de la place du Ralliement : le guichet du Bureau des Anomalies Personnelles et le studio de
## Clovis Click. Leurs modèles viennent d'outils/blender/quetes.py ; ici, leur matière, leurs collisions et leurs textes.
## L'avant est vers +z. Les places où l'on parle sont dans histoire.gd.

const Modeles := preload("res://scripts/modeles.gd")
const Tas := preload("res://scripts/maillage.gd")
const TITRE := preload("res://interface/Almendra-Bold.ttf")
## Ce qui brille la nuit, à ces teintes-là dans le modèle : lampes, néons, voyants, écran et damier du studio.
const LUEURS := [0xFFF1BE, 0x5FF2E4, 0xE8364A, 0x18264F, 0xEE92CC, 0x74DCD0, 0xF6F2E2]
## L'imprimante du guichet, et ses trois piles de formulaires : place, hauteur.
const IMPRIMANTE := Vector3(3.3, 0.0, 0.5)
const PILES := [[Vector3(-3.3, 0, 0.7), 0.91], [Vector3(-3.1, 0, -1.5), 1.30], [Vector3(3.6, 0, -1.6), 0.65]]
const ANNEAU := Vector3(-1.75, 1.75, 0.45)
const CAMERA := Vector3(0.6, 0.0, 3.2)
const PUBS := [Vector3(-3.4, 0, 1.4), Vector3(3.4, 0, 1.4), Vector3(-2.3, 0, 3.4)]
const SLOGANS := [
	"CLICK WATER\n100 % NATURELLE\n\nArôme fraise\nde synthèse",
	"L'APPLI CLICK\nGRATUITE*\n\n*Abonnement\n49,99 € par mois",
	"SOYEZ VOUS-MÊME\n\nFiltre « Visage\nparfait » inclus",
]


static func guichet() -> Node3D:
	var solides := [
		[Vector3(0, -0.15, -0.9), Vector3(4.4, 0.5, 2.9)],
		[Vector3(0, 1.45, -2.2), Vector3(4.2, 2.9, 0.14)],
		[Vector3(-2.05, 1.45, -1.1), Vector3(0.2, 2.9, 2.3)],
		[Vector3(2.05, 1.45, -1.1), Vector3(0.2, 2.9, 2.3)],
		[Vector3(0, 0.55, -0.02), Vector3(4.1, 1.1, 0.66)],
		[Vector3(0, 2.62, 0.02), Vector3(4.36, 0.62, 0.16)],
		[Vector3(0, 2.985, -0.80), Vector3(4.86, 0.12, 3.66)],
		[Vector3(0, 3.33, -0.80), Vector3(3.6, 0.56, 2.2)],
		[Vector3(-0.05, 3.90, -0.80), Vector3(1.16, 0.60, 0.78)],
		[Vector3(-0.13, 4.70, -0.80), Vector3(0.40, 1.10, 0.40)],
		[IMPRIMANTE + Vector3(0, 0.66, 0), Vector3(1.06, 1.32, 0.80)],
		# Les cordons de la file : on ne passe pas dessous.
		[Vector3(-1.95, 0.5, 2.0), Vector3(0.12, 1.0, 1.64)],
		[Vector3(1.95, 0.5, 2.0), Vector3(0.12, 1.0, 1.64)],
	]
	for p in PILES:
		solides.append([p[0] + Vector3(0, p[1] * 0.5, 0), Vector3(0.66, p[1], 0.50)])
	var n := _poser("quete_guichet", solides)
	n.name = "Guichet_BAP"
	var titre := ecriteau("BAP", 66, Vector3(0, 2.735, 0.112), Color(1.0, 0.90, 0.62), Color(0.24, 0.07, 0.13))
	titre.font = TITRE
	n.add_child(titre)
	var nom := ecriteau("Bureau des Anomalies Personnelles", 34, Vector3(0, 2.47, 0.112), Color(1.0, 0.94, 0.78), Color(0.24, 0.07, 0.13))
	nom.font = TITRE
	n.add_child(nom)
	n.add_child(ecriteau("On sert le n° 4\nVous avez le n° 1456", 18, Vector3(1.25, 1.80, 0.386), Color(1.0, 0.95, 0.82), Color(0.12, 0.14, 0.24), 22.0))
	return n


static func studio() -> Node3D:
	var solides := [
		[Vector3(0, -0.1, 0), Vector3(4.6, 0.62, 2.6)],
		[Vector3(-2.32, 2.5, -1.62), Vector3(0.26, 5.2, 0.26)],
		[Vector3(2.32, 2.5, -1.62), Vector3(0.26, 5.2, 0.26)],
		[Vector3(0, 5.05, -1.62), Vector3(4.9, 0.26, 0.26)],
		[Vector3(0, 3.45, -1.60), Vector3(4.3, 2.1, 0.16)],
		[Vector3(ANNEAU.x, 1.2, ANNEAU.z), Vector3(0.30, 2.0, 0.20)],
		[CAMERA + Vector3(0, 0.85, 0), Vector3(0.40, 1.7, 0.56)],
		[Vector3(-0.98, 0.70, -0.80), Vector3(0.54, 1.0, 0.48)],
		[Vector3(1.78, 0.42, -0.86), Vector3(0.64, 0.42, 0.46)],
	]
	for p in PUBS:
		solides.append([p + Vector3(0, 1.12, 0), Vector3(0.94, 2.24, 0.12)])
	var n := _poser("quete_studio", solides)
	n.name = "Studio_Clovis"
	n.add_child(ecriteau("CLOVIS CLICK  ★  LIVE", 44, Vector3(0, 4.75, -1.575), Color(1.0, 0.62, 0.92), Color(0.30, 0.06, 0.28)))
	for k in PUBS.size():
		var e := ecriteau(SLOGANS[k], 18, PUBS[k] + Vector3(0, 1.35, 0.03), Color(0.15, 0.12, 0.2), Color(1, 1, 1))
		e.outline_size = 2
		n.add_child(e)
	return n


static func ecriteau(texte: String, taille: int, ou: Vector3, couleur: Color, bord: Color, portee := 60.0) -> Label3D:
	var e := Label3D.new()
	e.text = texte
	e.font_size = taille
	e.outline_size = 8
	e.pixel_size = 0.005
	e.modulate = couleur
	e.outline_modulate = bord
	e.position = ou
	e.visibility_range_end = portee
	return e


static func _poser(modele: String, solides: Array) -> Node3D:
	var n := Node3D.new()
	var mi := MeshInstance3D.new()
	mi.mesh = Modeles.maillage(modele, {}, 0.0, Modeles.lumieres(LUEURS))
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/toon_objet.gdshader")
	mat.set_shader_parameter("couleurs_de_blender", true)
	var encre := ShaderMaterial.new()
	encre.shader = preload("res://shaders/contour.gdshader")
	encre.set_shader_parameter("epaisseur_min", 0.010)
	mat.next_pass = encre
	mi.material_override = mat
	n.add_child(mi)
	var t := Tas.new()
	for s in solides:
		t.boite(s[0], s[1], Color.WHITE)
	var corps := StaticBody3D.new()
	corps.collision_layer = 1
	var forme := CollisionShape3D.new()
	var maille := ConcavePolygonShape3D.new()
	maille.backface_collision = true
	maille.set_faces(t.v)
	forme.shape = maille
	corps.add_child(forme)
	n.add_child(corps)
	return n
