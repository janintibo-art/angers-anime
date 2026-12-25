extends Node3D
## Les coins de ceux qui ont une place à eux : le port de la Fontenelle (pliants, cannes, glacière, seau, mât), la
## tente bleue de Léandre au bord de la Maine, la baraque à frites de Momo, le kiosque de Mado, le cageot de Bruno.
## Depuis la v51 : le jeu de boule de fort de Mûrs, la guinguette de Suzon au bord de la Loire, le marché de la Roseraie,
## le chantier de Bébert, et le chevalet, le brasero, la lunette, la planche et la couverture de ceux qui vivent dehors.
## Les places viennent des fiches (« poste », dans outils/gens/textes) : qui déplace quelqu'un déplace son décor.
## Les modèles viennent d'outils/blender/coins.py et placettes.py ; ici, leur matière, leurs collisions, leurs écriteaux
## et les bouchons.

const Modeles := preload("res://scripts/modeles.gd")
const Tas := preload("res://scripts/maillage.gd")
const Relief := preload("res://scripts/relief.gd")
const Herbe := preload("res://scripts/herbe.gd")
const TITRE := preload("res://interface/Almendra-Bold.ttf")
## Le bout d'une canne posée sur sa pique, et où tombe son fil (coins.py).
const BOUT := Vector3(0.0, 1.57, -3.0)
const FIL := 1.5
## Ce qui brille la nuit : le bandeau de la baraque, ses frites, la monnaie du kiosque.
const LUEURS := [0xF2C94C, 0xE9B23C]
const VUE := 230.0
## Ceux dont la place a un décor. Les autres de la v51 (Germaine, Gustave, Léon, Gilbert) se tiennent dans celui d'un voisin.
const TENANTS := [
	"franky", "pierre", "leandre", "friturier", "kiosquiere", "bruno",
	"abel", "suzon", "selim", "lulu", "basile", "bebert", "camille", "justin", "celeste", "arsene",
]
## Les encres des écriteaux.
const BORDEAUX := Color(0.42, 0.08, 0.10)
const PAPIER := Color(1.0, 0.93, 0.62)
const CRAIE := Color(0.96, 0.96, 0.90)
const TABLEAU := Color(0.12, 0.16, 0.14)
const SOLIDES := {
	"pliant": [[Vector3(0, 0.21, 0), Vector3(0.40, 0.42, 0.36)]],
	"canne": [[Vector3(0, 0.22, 0.05), Vector3(0.12, 0.44, 0.95)]],
	"glaciere": [[Vector3(0, 0.19, 0), Vector3(0.58, 0.38, 0.38)]],
	"seau": [[Vector3(0, 0.13, 0), Vector3(0.28, 0.26, 0.28)]],
	"mat": [[Vector3(0, 1.6, 0), Vector3(0.14, 3.2, 0.14)]],
	"chaise": [[Vector3(0, 0.22, 0), Vector3(0.46, 0.44, 0.44)], [Vector3(0, 0.64, -0.22), Vector3(0.46, 0.44, 0.06)]],
	"tente": [
		[Vector3(0, 0.30, 0), Vector3(1.50, 0.60, 2.20)], [Vector3(0, 0.85, 0), Vector3(0.76, 0.56, 2.20)],
		[Vector3(-1.25, 0.20, 1.55), Vector3(0.50, 0.40, 0.42)], [Vector3(0.95, 0.14, 1.65), Vector3(0.26, 0.28, 0.26)],
		[Vector3(0.78, 0.65, -0.40), Vector3(0.08, 1.30, 0.08)],
	],
	"baraque": [
		[Vector3(0, 1.22, -0.86), Vector3(2.80, 2.30, 0.10)], [Vector3(-1.36, 1.22, 0), Vector3(0.10, 2.30, 1.80)], [Vector3(1.36, 1.22, 0), Vector3(0.10, 2.30, 1.80)],
		[Vector3(0, 0.59, 0.98), Vector3(2.86, 1.18, 0.42)], [Vector3(0, 2.38, 0), Vector3(3.0, 0.14, 2.0)], [Vector3(0, 2.25, 1.40), Vector3(2.90, 0.10, 0.90)],
		[Vector3(2.2, 0.55, 1.5), Vector3(0.50, 1.10, 0.50)], [Vector3(-1.95, 0.38, 1.2), Vector3(0.46, 0.76, 0.46)],
	],
	"kiosque": [
		[Vector3(0, 0.58, 0), Vector3(2.0, 1.16, 2.0)], [Vector3(0, 1.70, -0.75), Vector3(2.0, 1.10, 0.60)],
		[Vector3(-0.90, 1.70, -0.10), Vector3(0.30, 1.10, 1.30)], [Vector3(0.90, 1.70, -0.10), Vector3(0.30, 1.10, 1.30)],
		[Vector3(0, 2.70, 0), Vector3(2.5, 1.0, 2.5)], [Vector3(1.75, 0.80, 0.95), Vector3(0.36, 1.60, 0.36)],
	],
	"cageot": [[Vector3(0, 0.21, 0), Vector3(0.50, 0.42, 0.36)], [Vector3(0.62, 0.15, 0.10), Vector3(0.52, 0.30, 0.40)]],
	# v51. Le jeu de boule : la dalle, le fond du jeu, ses quatre bordures, huit poteaux, le mur du fond, le banc, les casiers, la table.
	"jeu_boule": [
		[Vector3(0, -0.05, 0), Vector3(13.4, 0.20, 5.6)], [Vector3(0, 0.03, -0.55), Vector3(11.4, 0.08, 2.9)],
		[Vector3(0, 0.15, -2.02), Vector3(11.6, 0.30, 0.08)], [Vector3(0, 0.15, 0.92), Vector3(11.6, 0.30, 0.08)],
		[Vector3(-5.75, 0.185, -0.55), Vector3(0.08, 0.37, 3.02)], [Vector3(5.75, 0.185, -0.55), Vector3(0.08, 0.37, 3.02)],
		[Vector3(-6.4, 1.3, 2.55), Vector3(0.16, 2.6, 0.16)], [Vector3(-2.15, 1.3, 2.55), Vector3(0.16, 2.6, 0.16)],
		[Vector3(2.15, 1.3, 2.55), Vector3(0.16, 2.6, 0.16)], [Vector3(6.4, 1.3, 2.55), Vector3(0.16, 2.6, 0.16)],
		[Vector3(-6.4, 1.3, -2.55), Vector3(0.16, 2.6, 0.16)], [Vector3(-2.15, 1.3, -2.55), Vector3(0.16, 2.6, 0.16)],
		[Vector3(2.15, 1.3, -2.55), Vector3(0.16, 2.6, 0.16)], [Vector3(6.4, 1.3, -2.55), Vector3(0.16, 2.6, 0.16)],
		[Vector3(0, 0.62, -2.60), Vector3(12.8, 1.25, 0.10)], [Vector3(1.2, 0.23, -2.28), Vector3(6.0, 0.46, 0.36)],
		[Vector3(-6.12, 0.56, 1.70), Vector3(0.36, 1.10, 1.36)], [Vector3(6.12, 0.78, -1.85), Vector3(0.36, 1.54, 1.06)],
		[Vector3(-2.45, 0.37, -2.20), Vector3(0.50, 0.74, 0.50)],
	],
	"buvette": [
		[Vector3(0, 0.01, -0.15), Vector3(3.5, 0.07, 2.5)], [Vector3(0, 1.25, -1.30), Vector3(3.3, 2.40, 0.10)],
		[Vector3(-1.62, 1.25, -0.75), Vector3(0.10, 2.40, 1.12)], [Vector3(1.62, 1.25, -0.75), Vector3(0.10, 2.40, 1.12)],
		[Vector3(-1.62, 1.25, 1.00), Vector3(0.12, 2.40, 0.12)], [Vector3(1.62, 1.25, 1.00), Vector3(0.12, 2.40, 0.12)],
		[Vector3(0, 0.52, 0.80), Vector3(3.36, 1.05, 0.62)],
	],
	"piste": [
		[Vector3(0, 0.015, 0), Vector3(4.72, 0.06, 4.72)],
		[Vector3(-2.45, 1.65, -2.45), Vector3(0.12, 3.3, 0.12)], [Vector3(2.45, 1.65, -2.45), Vector3(0.12, 3.3, 0.12)],
		[Vector3(2.45, 1.65, 2.45), Vector3(0.12, 3.3, 0.12)], [Vector3(-2.45, 1.65, 2.45), Vector3(0.12, 3.3, 0.12)],
	],
	"gueridon": [
		[Vector3(0, 0.37, 0), Vector3(0.62, 0.74, 0.62)], [Vector3(-0.66, 0.40, 0.10), Vector3(0.40, 0.80, 0.40)],
		[Vector3(0.60, 0.40, -0.26), Vector3(0.40, 0.80, 0.40)],
	],
	"chaise_verte": [[Vector3(0, 0.40, 0), Vector3(0.40, 0.80, 0.40)]],
	"portique": [[Vector3(-2.2, 1.8, 0), Vector3(0.14, 3.6, 0.14)], [Vector3(2.2, 1.8, 0), Vector3(0.14, 3.6, 0.14)]],
	"etal": [
		[Vector3(0, 0.56, 0), Vector3(2.7, 1.12, 1.02)],
		[Vector3(-1.38, 1.1, -0.52), Vector3(0.06, 2.2, 0.06)], [Vector3(1.38, 1.1, -0.52), Vector3(0.06, 2.2, 0.06)],
		[Vector3(-1.38, 1.05, 0.52), Vector3(0.06, 2.1, 0.06)], [Vector3(1.38, 1.05, 0.52), Vector3(0.06, 2.1, 0.06)],
	],
	"rotissoire": [
		[Vector3(0, 1.0, 0.02), Vector3(2.3, 2.0, 0.94)], [Vector3(0, 0.52, 0.62), Vector3(2.2, 1.04, 0.34)],
		[Vector3(-1.48, 0.34, -0.10), Vector3(0.32, 0.68, 0.32)],
	],
	"planche": [[Vector3(0, 0.45, 0), Vector3(2.1, 0.90, 0.60)]],
	# Le chantier : quatre côtés de barrières, le panneau, la planche du plan, et les onze cônes.
	"chantier": [
		[Vector3(0.02, 0.52, -2.02), Vector3(5.3, 1.04, 0.10)], [Vector3(0.02, 0.52, 1.52), Vector3(5.3, 1.04, 0.16)],
		[Vector3(-2.62, 0.52, -0.18), Vector3(0.16, 1.04, 3.8)], [Vector3(2.66, 0.52, -0.18), Vector3(0.10, 1.04, 3.8)],
		[Vector3(-2.30, 1.1, 2.07), Vector3(0.86, 2.2, 0.08)], [Vector3(1.75, 0.70, 1.98), Vector3(1.02, 1.40, 0.14)],
		[Vector3(-2.9, 0.25, 2.2), Vector3(0.26, 0.5, 0.26)], [Vector3(-1.7, 0.25, 2.35), Vector3(0.26, 0.5, 0.26)],
		[Vector3(-0.4, 0.25, 2.25), Vector3(0.26, 0.5, 0.26)], [Vector3(0.9, 0.25, 2.4), Vector3(0.26, 0.5, 0.26)],
		[Vector3(2.2, 0.25, 2.25), Vector3(0.26, 0.5, 0.26)], [Vector3(3.1, 0.12, 2.3), Vector3(0.50, 0.24, 0.50)],
		[Vector3(3.2, 0.25, 0.6), Vector3(0.26, 0.5, 0.26)], [Vector3(3.15, 0.25, -1.0), Vector3(0.26, 0.5, 0.26)],
		[Vector3(-3.1, 0.25, 0.4), Vector3(0.26, 0.5, 0.26)], [Vector3(-3.05, 0.12, -1.3), Vector3(0.50, 0.24, 0.50)],
		[Vector3(0.6, 0.25, -2.5), Vector3(0.26, 0.5, 0.26)],
	],
	"chevalet": [
		[Vector3(0, 0.85, 0.20), Vector3(0.84, 1.7, 0.74)], [Vector3(-0.62, 0.30, -0.42), Vector3(0.36, 0.60, 0.36)],
		[Vector3(0.50, 0.15, -0.38), Vector3(0.14, 0.30, 0.14)],
	],
	"brasero": [
		[Vector3(0, 0.5, 0), Vector3(0.66, 1.0, 0.66)], [Vector3(-0.52, 0.44, 0.06), Vector3(0.32, 0.88, 0.22)],
		[Vector3(-0.02, 1.2, -0.44), Vector3(0.08, 2.4, 0.08)],
	],
	"telescope": [
		[Vector3(0, 0.67, 0), Vector3(0.74, 1.34, 0.74)], [Vector3(0.72, 0.36, -0.48), Vector3(0.38, 0.72, 0.34)],
		[Vector3(-0.72, 0.51, 0.30), Vector3(0.56, 1.02, 0.36)],
	],
	# La couverture : on ne marche pas sur la marchandise.
	"couverture": [[Vector3(0, 0.15, 0), Vector3(1.9, 0.30, 1.3)], [Vector3(0.55, 0.28, -0.60), Vector3(0.86, 0.56, 0.16)]],
	# La section équestre de la v52 (ecurie.gd, outils/blender/manege.py). L'écurie : le bâtiment, et les sept poteaux de l'auvent.
	"ecurie": [
		[Vector3(0, 1.45, 0), Vector3(24.3, 3.5, 5.2)],
		[Vector3(-12, 1.6, 3.35), Vector3(0.14, 3.2, 0.14)], [Vector3(-8, 1.6, 3.35), Vector3(0.14, 3.2, 0.14)],
		[Vector3(-4, 1.6, 3.35), Vector3(0.14, 3.2, 0.14)], [Vector3(0, 1.6, 3.35), Vector3(0.14, 3.2, 0.14)],
		[Vector3(4, 1.6, 3.35), Vector3(0.14, 3.2, 0.14)], [Vector3(8, 1.6, 3.35), Vector3(0.14, 3.2, 0.14)],
		[Vector3(12, 1.6, 3.35), Vector3(0.14, 3.2, 0.14)],
	],
	# La guérite : trois murs et le toit, on y entre par devant.
	"guerite": [
		[Vector3(0, 1.2, -0.55), Vector3(1.2, 2.4, 0.10)], [Vector3(-0.55, 1.2, 0), Vector3(0.10, 2.4, 1.2)],
		[Vector3(0.55, 1.2, 0), Vector3(0.10, 2.4, 1.2)], [Vector3(0, 2.6, 0), Vector3(1.5, 0.5, 1.5)],
	],
	"barriere_panne": [[Vector3(0, 0.62, 0), Vector3(0.52, 1.24, 0.52)]],
	"obstacle_barres": [
		[Vector3(0, 0.45, 0), Vector3(3.3, 0.90, 0.12)],
		[Vector3(-1.72, 0.78, 0), Vector3(0.16, 1.56, 0.95)], [Vector3(1.72, 0.78, 0), Vector3(0.16, 1.56, 0.95)],
	],
	"obstacle_haie": [
		[Vector3(0, 0.45, 0), Vector3(3.2, 0.90, 0.52)],
		[Vector3(-1.70, 0.63, 0), Vector3(0.16, 1.26, 0.94)], [Vector3(1.70, 0.63, 0), Vector3(0.16, 1.26, 0.94)],
	],
	"abreuvoir": [[Vector3(0, 0.35, 0), Vector3(2.0, 0.70, 0.62)], [Vector3(1.34, 0.15, 0.12), Vector3(0.30, 0.30, 0.30)]],
	"foin": [[Vector3(0, 0.23, 0), Vector3(1.05, 0.46, 0.52)], [Vector3(0.08, 0.69, 0.02), Vector3(0.95, 0.46, 0.80)]],
	"fumier": [[Vector3(0, 0.25, 0), Vector3(1.6, 0.50, 1.3)], [Vector3(-0.95, 0.6, 0.50), Vector3(0.10, 1.2, 0.10)]],
	"panneau_caserne": [
		[Vector3(-2.6, 1.75, 0), Vector3(0.20, 3.5, 0.20)], [Vector3(2.6, 1.75, 0), Vector3(0.20, 3.5, 0.20)],
		[Vector3(3.55, 2.65, 0), Vector3(0.12, 5.3, 0.12)],
	],
	"lettre_manege": [[Vector3(0, 0.48, 0), Vector3(0.10, 0.96, 0.10)]],
}

## Le port, pour la pêche (peche.gd) : « roi » où le roi lance, « eau » vers où, « mat » le haut du mât, « angle ».
var port := {}
var _bouchons: Array = []      # [bouchon, fil, bout de la canne, place sur l'eau, rythme]
var _drapeau: Node3D
var _chaise: Node3D
var _place_chaise := Vector2.ZERO
var _joueur: Node3D
var _temps := 0.0
var _dalles: Array = []        # ce qui couvre la pelouse : l'herbe ne pousse pas à travers (herbe.gd)
## Les maillages et la matière déjà prêts : six guéridons ne font qu'un modèle.
static var _maillages := {}
static var _matiere: ShaderMaterial


func preparer(histoire: Node3D) -> void:
	_joueur = histoire.joueur
	var postes := {}
	for id in TENANTS:
		var c: Object = histoire.rumeur.cerveaux.get(id)
		if c != null and (c.fiche as Dictionary).has("poste"):
			postes[id] = c.fiche["poste"]
	if postes.has("franky") and postes.has("pierre"):
		_le_port(postes["franky"], postes["pierre"])
	if postes.has("leandre"):
		# L'entrée de la tente regarde le chemin, comme lui ; il se tient devant, entre la caisse et le réchaud.
		_derriere("tente", postes["leandre"], 2.35)
	if postes.has("friturier"):
		var b := _derriere("baraque", postes["friturier"], 0.30)
		_ecrire(b, "CHEZ MOMO", 58, Vector3(0, 2.62, 0.945), Color(0.42, 0.08, 0.10), Color(1.0, 0.93, 0.62), TITRE)
		_ecrire(b, "Frites  •  Barquettes  •  Parlote", 20, Vector3(0, 2.43, 0.945), Color(0.42, 0.08, 0.10), Color(1.0, 0.93, 0.62))
		_ecrire(b, "La petite ....... 2 €\nLa grande ....... 3 €\nLa royale ....... on verra\nLe sourire ....... offert", 15, Vector3(0, 1.75, -0.79),
			Color(0.96, 0.96, 0.90), Color(0.12, 0.16, 0.14), null, 14.0)
	if postes.has("kiosquiere"):
		var k := _derriere("kiosque", postes["kiosquiere"], 0.38)
		_ecrire(k, "JOURNAUX", 40, Vector3(0, 2.305, 1.185), Color(1.0, 0.90, 0.60), Color(0.08, 0.16, 0.12), TITRE)
	if postes.has("bruno"):
		var p: Dictionary = postes["bruno"]
		_mettre("cageot", Vector2(p["x"], p["z"]), float(p["angle"]))
	_les_placettes(postes)
	Herbe.dalles = _dalles


## Un objet des coins, avec sa matière peinte, son trait d'encre et ses collisions.
static func objet(nom: String, solide := true) -> Node3D:
	var n := Node3D.new()
	n.name = nom.capitalize()
	var mi := MeshInstance3D.new()
	if not _maillages.has(nom):
		_maillages[nom] = Modeles.maillage("coin_" + nom, {}, 0.0, Modeles.lumieres(LUEURS))
	mi.mesh = _maillages[nom]
	if _matiere == null:
		_matiere = ShaderMaterial.new()
		_matiere.shader = preload("res://shaders/toon_objet.gdshader")
		_matiere.set_shader_parameter("couleurs_de_blender", true)
		var encre := ShaderMaterial.new()
		encre.shader = preload("res://shaders/contour.gdshader")
		encre.set_shader_parameter("epaisseur_min", 0.008)
		_matiere.next_pass = encre
	mi.material_override = _matiere
	mi.visibility_range_end = VUE
	n.add_child(mi)
	if solide and SOLIDES.has(nom):
		var t := Tas.new()
		for s in SOLIDES[nom]:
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


## Pose un objet sur le sol : `ou` (x, z), `angle` comme pour un habitant (il regarde vers -Z).
## `pente` : il se couche sur la pente, mesurée sur ce rayon ; un étal sur l'herbe, douze mètres de jeu de boule.
func _mettre(nom: String, ou: Vector2, angle: float, enfonce := 0.02, pente := 0.0) -> Node3D:
	var n := objet(nom)
	add_child(n)
	n.position = Vector3(ou.x, Relief.hauteur(ou.x, ou.y) - enfonce, ou.y)
	if pente > 0.0:
		n.basis = Relief.assiette(Basis(Vector3.UP, angle), ou.x, ou.y, pente)
	else:
		n.rotation.y = angle
	return n


## Une baraque autour de celui qui la tient : son comptoir (+Z du modèle) regarde où il regarde, lui est `recul` mètres
## derrière le milieu… ou devant, pour une tente.
func _derriere(nom: String, poste: Dictionary, recul: float) -> Node3D:
	var a := float(poste["angle"])
	var devant := Vector2(-sin(a), -cos(a))
	return _mettre(nom, Vector2(poste["x"], poste["z"]) - devant * recul, a + PI)


## Un décor autour de celui qui s'y tient : il est au point `ou` (x, z) du modèle, et regarde vers son +Z.
func _autour(nom: String, poste: Dictionary, ou: Vector2, enfonce := 0.02, pente := 0.0) -> Node3D:
	var a := float(poste["angle"]) + PI
	var centre := Vector2(poste["x"], poste["z"]) - Vector2(ou.x * cos(a) + ou.y * sin(a), -ou.x * sin(a) + ou.y * cos(a))
	return _mettre(nom, centre, a, enfonce, pente)


## Ce décor couvre la pelouse sur ce rectangle (centre et taille en x, z du modèle) : l'herbe n'y pousse plus.
func _couvrir(n: Node3D, centre: Vector2, taille: Vector2) -> void:
	var c := n.transform * Vector3(centre.x, 0.0, centre.y)
	var axe := n.transform.basis.x
	_dalles.append([Vector2(c.x, c.z), Vector2(axe.x, axe.z).normalized(), taille.x * 0.5, taille.y * 0.5])


## Un écriteau, lisible d'un seul côté : de face par défaut (+Z du décor), `tourne` le fait regarder ailleurs.
func _ecrire(sur: Node3D, texte: String, taille: int, ou: Vector3, couleur: Color, bord: Color, police: Font = null, portee := 60.0,
		tourne := 0.0) -> Label3D:
	var e := Label3D.new()
	e.text = texte
	e.font_size = taille
	e.outline_size = 8 if taille >= 30 else 3
	e.pixel_size = 0.005
	e.modulate = couleur
	e.outline_modulate = bord
	e.position = ou
	e.rotation.y = tourne
	e.double_sided = false
	e.visibility_range_end = portee
	if police:
		e.font = police
	sur.add_child(e)
	return e


## Écrit sur une planche penchée (une ardoise appuyée, un carton calé) : `centre` et `penche` comme dans le modèle,
## `haut` mètres au-dessus du milieu de la planche.
func _sur_planche(sur: Node3D, texte: String, taille: int, centre: Vector3, penche: float, haut: float, couleur: Color, bord: Color,
		police: Font = null, portee := 14.0) -> void:
	var b := Basis(Vector3.RIGHT, penche)
	var e := _ecrire(sur, texte, taille, centre + b * Vector3(0, haut, 0.014), couleur, bord, police, portee)
	e.rotation.x = penche


## Les coins de la v51.
func _les_placettes(postes: Dictionary) -> void:
	if postes.has("abel"):
		# Le jeu de boule de fort : Abel à l'entrée, près des chaussons. Germaine et Gustave ont leur place dans leur
		# fiche, comptée depuis la sienne. La pelouse penche : le jeu aussi, d'un rien. Personne ne l'a dit à Gustave.
		var j := _autour("jeu_boule", postes["abel"], Vector2(-4.3, 1.70), 0.0, 5.0)
		_couvrir(j, Vector2.ZERO, Vector2(13.4, 5.6))
		_ecrire(j, "LA FIDÈLE PANTOUFLE", 58, Vector3(0, 2.40, 2.695), BORDEAUX, PAPIER, TITRE, 90.0)
		_ecrire(j, "Société de boule de fort", 24, Vector3(-4.45, 2.40, 2.695), BORDEAUX, PAPIER, null, 40.0)
		_ecrire(j, "Fondée un jeudi, à cause de la pluie", 24, Vector3(4.30, 2.40, 2.695), BORDEAUX, PAPIER, null, 40.0)
		_ecrire(j, "ICI, ON ENTRE\nEN CHAUSSONS", 26, Vector3(-6.22, 1.50, 1.70), BORDEAUX, PAPIER, TITRE, 30.0, PI / 2.0)
		for k in 3:
			_ecrire(j, ["Abel", "Germ.", "Gust."][k], 10, Vector3(5.69 + 0.17 * k, 1.84, 2.682), CRAIE, TABLEAU, null, 12.0)
	if postes.has("suzon"):
		_la_guinguette(postes["suzon"])
	if postes.has("selim"):
		_autour("etal", postes["selim"], Vector2(0.0, -0.90), 0.02, 1.0)
	if postes.has("lulu"):
		# Elle se tient au bout de sa rôtissoire, côté bouteille de gaz : derrière le four, on ne la verrait pas.
		var r := _autour("rotissoire", postes["lulu"], Vector2(-2.10, -0.80), 0.02, 1.0)
		_ecrire(r, "POULETS RÔTIS", 38, Vector3(0, 2.27, 0.452), Color(0.14, 0.24, 0.44), PAPIER, TITRE)
	if postes.has("basile"):
		var p := _autour("planche", postes["basile"], Vector2(0.0, -1.05), 0.02, 1.0)
		_sur_planche(p, "SERVEZ-VOUS", 17, Vector3(0, 0.36, 0.33), -0.22, 0.09, CRAIE, TABLEAU, TITRE)
		_sur_planche(p, "Les sous dans la boîte.\nMerci. Basile", 8, Vector3(0, 0.36, 0.33), -0.22, -0.07, CRAIE, TABLEAU)
	if postes.has("bebert"):
		# Le chantier tourne le dos à l'immeuble : Bébert est devant ses cônes, face au trottoir.
		var c := _autour("chantier", postes["bebert"], Vector2(0.5, 3.4), 0.03, 3.0)
		_couvrir(c, Vector2(0.1, -0.25), Vector2(5.6, 3.9))
		_ecrire(c, "ICI, ON CHERCHE\nUN TUYAU", 13, Vector3(-2.30, 1.26, 2.092), Color(0.10, 0.10, 0.12), Color(0.91, 0.83, 0.35), TITRE, 25.0)
		_sur_planche(c, "PLAN DES TUYAUX", 8, Vector3(1.75, 1.06, 2.01), -0.08, 0.25, Color(0.10, 0.10, 0.12), Color(0.97, 0.96, 0.92))
	if postes.has("camille"):
		# Assez près pour que le pinceau touche la toile.
		_autour("chevalet", postes["camille"], Vector2(0.05, -0.74))
	if postes.has("justin"):
		# Il est à la poêle, du côté du manche : de face, son écriteau le cacherait.
		var b := _autour("brasero", postes["justin"], Vector2(0.72, -0.42))
		_ecrire(b, "MARRONS\nCHAUDS", 16, Vector3(-0.02, 1.62, -0.388), BORDEAUX, PAPIER, TITRE, 30.0)
	if postes.has("celeste"):
		var t := _autour("telescope", postes["celeste"], Vector2(0.55, 0.30))
		_sur_planche(t, "LE CIEL", 17, Vector3(-0.72, 0.70, 0.385), -0.10, 0.19, PAPIER, Color(0.12, 0.14, 0.25), TITRE)
		_sur_planche(t, "La Lune : une pièce\nSaturne : deux pièces\n(à cause des anneaux)", 8, Vector3(-0.72, 0.70, 0.385), -0.10, -0.03,
			PAPIER, Color(0.12, 0.14, 0.25))
	if postes.has("arsene"):
		# Sur des pavés, posés un rien plus haut que l'herbe : la couverture se pose dessus, pas dessous.
		var g := _autour("couverture", postes["arsene"], Vector2(-0.35, -1.05), -0.03)
		_couvrir(g, Vector2.ZERO, Vector2(1.9, 1.3))
		_sur_planche(g, "GALERIES\nBABIOLE", 24, Vector3(0.55, 0.30, -0.58), 0.22, 0.05, Color(0.20, 0.12, 0.08), Color(0.79, 0.66, 0.47), TITRE, 30.0)
		_sur_planche(g, "Soldes toute l'année", 8, Vector3(0.55, 0.30, -0.58), 0.22, -0.20, Color(0.20, 0.12, 0.08), Color(0.79, 0.66, 0.47))


## La guinguette : la buvette autour de Suzon, la piste devant elle (Léon y danse, sa place est dans sa fiche), six
## tables, la chaise verte, et le portique du côté du chemin de la berge.
func _la_guinguette(s: Dictionary) -> void:
	var a := float(s["angle"])
	var ici := Vector2(s["x"], s["z"])
	var devant := Vector2(-sin(a), -cos(a))
	var droite := Vector2(cos(a), -sin(a))
	var b := _derriere("buvette", s, 0.25)
	_couvrir(b, Vector2(0, -0.15), Vector2(3.5, 2.5))
	_ecrire(b, "CHEZ SUZON", 58, Vector3(0, 2.88, 1.125), BORDEAUX, PAPIER, TITRE, 90.0)
	_sur_planche(b, "Friture\nAnjou\nLimonade", 9, Vector3(1.22, 1.20, 0.86), -0.25, 0.0, CRAIE, TABLEAU)
	_couvrir(_mettre("piste", ici + devant * 5.25 + droite * 0.8, a + PI, 0.01), Vector2.ZERO, Vector2(4.72, 4.72))
	var tables := [[4.1, -3.9, 0.4], [7.6, -3.5, 2.1], [10.2, -0.9, 1.2], [10.0, 2.9, -0.6], [8.3, 5.3, 2.6], [5.2, 4.9, 0.9]]
	for t in tables:
		_mettre("gueridon", ici + devant * float(t[0]) + droite * float(t[1]), a + float(t[2]))
	_mettre("chaise_verte", ici + devant * 2.0 + droite * 3.2, a + 2.2)
	# Le portique regarde le chemin : on lit « GUINGUETTE » en arrivant, et l'autre côté en repartant.
	var p := _mettre("portique", ici + devant * 5.4 + droite * 7.6, atan2(droite.x, droite.y))
	_ecrire(p, "GUINGUETTE", 92, Vector3(0, 2.98, 0.034), Color(0.14, 0.27, 0.21), PAPIER, TITRE, 120.0)
	_ecrire(p, "REVENEZ DANSER", 64, Vector3(0, 2.98, -0.034), Color(0.14, 0.27, 0.21), PAPIER, TITRE, 60.0, PI)


## Le port : chacun son pliant et sa canne, Micheline à gauche de Franky, un pliant pour le roi à droite de Pierre.
func _le_port(f: Dictionary, p: Dictionary) -> void:
	var a := float(f["angle"])
	var eau := Vector2(-sin(a), -cos(a))                 # vers le large
	var rive := Vector2(cos(a), -sin(a))                 # le long de l'eau, vers la droite de qui pêche
	var franky := Vector2(f["x"], f["z"])
	var pierre := Vector2(p["x"], p["z"])
	var roi := pierre + rive * 1.30
	for place in [franky, pierre, roi]:
		_mettre("pliant", place, a)
	var cannes := [[franky + eau * 0.95, a - 0.05], [pierre + eau * 0.95, a + 0.06], [franky - rive * 1.15 + eau * 0.80, a + 0.16]]
	for k in cannes.size():
		var c := _mettre("canne", cannes[k][0], cannes[k][1], 0.0)
		_tendre(c, 1.3 + 0.37 * k)
	_mettre("glaciere", franky - rive * 0.62 - eau * 0.30, a + 0.35)
	_mettre("seau", pierre + rive * 0.52 + eau * 0.42, a - 0.5)
	var mat := _mettre("mat", franky - rive * 2.3 - eau * 0.7, a)
	_place_chaise = franky - rive * 3.3 - eau * 0.5
	_drapeau = objet("slip", false)
	_drapeau.position = Vector3(0.24, 3.16, 0.0)
	_drapeau.visible = false
	mat.add_child(_drapeau)
	var debout := roi + eau * 0.55
	port = {
		"roi": Vector3(debout.x, Relief.hauteur(debout.x, debout.y), debout.y), "eau": Vector3(eau.x, 0.0, eau.y), "angle": a,
		"mat": mat.position + Vector3(0, 3.0, 0), "milieu": Vector3(franky.x, Relief.hauteur(franky.x, franky.y), franky.y).lerp(mat.position, 0.3),
	}


## Le fil d'une canne posée, et son bouchon sur l'eau.
func _tendre(canne: Node3D, rythme: float) -> void:
	var bout: Vector3 = canne.position + canne.basis * BOUT
	var large: Vector3 = canne.basis * Vector3(0, 0, -1)
	var sur_l_eau := bout + large * FIL
	sur_l_eau.y = Relief.hauteur(sur_l_eau.x, sur_l_eau.z)
	var b := bouchon()
	add_child(b)
	var f := fil()
	add_child(f)
	_bouchons.append([b, f, bout, sur_l_eau, rythme])
	tirer(f, bout, sur_l_eau)
	b.position = sur_l_eau


## Un bouchon rouge et blanc, avec son antenne.
static func bouchon() -> Node3D:
	var n := Node3D.new()
	for k in 3:
		var mi := MeshInstance3D.new()
		var forme: Mesh
		if k < 2:
			var s := SphereMesh.new()
			s.radius = 0.034
			s.height = 0.068
			s.radial_segments = 10
			s.rings = 5
			s.is_hemisphere = true
			forme = s
		else:
			var c := CylinderMesh.new()
			c.top_radius = 0.004
			c.bottom_radius = 0.006
			c.height = 0.12
			c.radial_segments = 5
			forme = c
		mi.mesh = forme
		var mat := StandardMaterial3D.new()
		mat.albedo_color = [Color(0.92, 0.17, 0.15), Color(0.97, 0.96, 0.92), Color(0.95, 0.55, 0.12)][k]
		mat.roughness = 0.6
		mi.material_override = mat
		mi.rotation.x = PI if k == 1 else 0.0
		mi.position.y = 0.09 if k == 2 else 0.0
		mi.visibility_range_end = 90.0
		n.add_child(mi)
	return n


## Un fil de pêche : un brin clair, tendu entre deux points par `tirer`.
static func fil() -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var c := CylinderMesh.new()
	c.top_radius = 0.0035
	c.bottom_radius = 0.0035
	c.height = 1.0
	c.radial_segments = 4
	c.rings = 1
	mi.mesh = c
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.95, 0.97, 1.0)
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 60.0
	return mi


static func tirer(f: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	var d := b - a
	var long := d.length()
	if long < 0.01:
		f.visible = false
		return
	f.visible = true
	var haut := d / long
	var cote := haut.cross(Vector3.RIGHT if absf(haut.x) < 0.9 else Vector3.FORWARD).normalized()
	f.transform = Transform3D(Basis(cote, haut * long, cote.cross(haut)), (a + b) * 0.5)


## La chaise de jardin que le roi a sortie de l'eau sèche à côté du mât.
func montrer_la_chaise(vrai: bool) -> void:
	if vrai and _chaise == null and not port.is_empty():
		_chaise = _mettre("chaise", _place_chaise, float(port["angle"]) + 2.6)
	elif not vrai and _chaise != null:
		_chaise.queue_free()
		_chaise = null


## Le slip de Pierre flotte en haut du mât, une fois repêché.
func hisser(vrai: bool) -> void:
	if _drapeau:
		_drapeau.visible = vrai


func _process(dt: float) -> void:
	if _bouchons.is_empty() or _joueur == null or port.is_empty():
		return
	if (_joueur.global_position - (port["roi"] as Vector3)).length_squared() > 70.0 * 70.0:
		return
	_temps += dt
	for x in _bouchons:
		var p: Vector3 = x[3]
		var r := float(x[4])
		var ici := p + Vector3(0.05 * sin(_temps * 0.31 * r), 0.012 * sin(_temps * 1.7 * r) - 0.012, 0.05 * cos(_temps * 0.27 * r))
		(x[0] as Node3D).position = ici
		(x[0] as Node3D).rotation.z = 0.10 * sin(_temps * 1.1 * r)
		tirer(x[1], x[2], ici + Vector3(0, 0.14, 0))
	if _drapeau and _drapeau.visible:
		_drapeau.rotation.y = 0.5 * sin(_temps * 1.3) + 0.2 * sin(_temps * 3.1)
		_drapeau.rotation.z = 0.10 * sin(_temps * 2.2)
