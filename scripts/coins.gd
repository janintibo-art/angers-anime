extends Node3D
## Les coins de ceux qui ont une place à eux : le port de la Fontenelle (pliants, cannes, glacière, seau, mât), la
## tente bleue de Léandre au bord de la Maine, la baraque à frites de Momo, le kiosque de Mado, le cageot de Bruno.
## Les places viennent des fiches (« poste », dans outils/gens/textes) : qui déplace quelqu'un déplace son décor.
## Les modèles viennent d'outils/blender/coins.py ; ici, leur matière, leurs collisions, leurs écriteaux et les bouchons.

const Modeles := preload("res://scripts/modeles.gd")
const Tas := preload("res://scripts/maillage.gd")
const Relief := preload("res://scripts/relief.gd")
const TITRE := preload("res://interface/Almendra-Bold.ttf")
## Le bout d'une canne posée sur sa pique, et où tombe son fil (coins.py).
const BOUT := Vector3(0.0, 1.57, -3.0)
const FIL := 1.5
## Ce qui brille la nuit : le bandeau de la baraque, ses frites, la monnaie du kiosque.
const LUEURS := [0xF2C94C, 0xE9B23C]
const VUE := 230.0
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
}

## Le port, pour la pêche (peche.gd) : « roi » où le roi lance, « eau » vers où, « mat » le haut du mât, « angle ».
var port := {}
var _bouchons: Array = []      # [bouchon, fil, bout de la canne, place sur l'eau, rythme]
var _drapeau: Node3D
var _chaise: Node3D
var _place_chaise := Vector2.ZERO
var _joueur: Node3D
var _temps := 0.0


func preparer(histoire: Node3D) -> void:
	_joueur = histoire.joueur
	var postes := {}
	for id in ["franky", "pierre", "leandre", "friturier", "kiosquiere", "bruno"]:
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


## Un objet des coins, avec sa matière peinte, son trait d'encre et ses collisions.
static func objet(nom: String, solide := true) -> Node3D:
	var n := Node3D.new()
	n.name = nom.capitalize()
	var mi := MeshInstance3D.new()
	mi.mesh = Modeles.maillage("coin_" + nom, {}, 0.0, Modeles.lumieres(LUEURS))
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/toon_objet.gdshader")
	mat.set_shader_parameter("couleurs_de_blender", true)
	var encre := ShaderMaterial.new()
	encre.shader = preload("res://shaders/contour.gdshader")
	encre.set_shader_parameter("epaisseur_min", 0.008)
	mat.next_pass = encre
	mi.material_override = mat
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
func _mettre(nom: String, ou: Vector2, angle: float, enfonce := 0.02) -> Node3D:
	var n := objet(nom)
	add_child(n)
	n.position = Vector3(ou.x, Relief.hauteur(ou.x, ou.y) - enfonce, ou.y)
	n.rotation.y = angle
	return n


## Une baraque autour de celui qui la tient : son comptoir (+Z du modèle) regarde où il regarde, lui est `recul` mètres
## derrière le milieu… ou devant, pour une tente.
func _derriere(nom: String, poste: Dictionary, recul: float) -> Node3D:
	var a := float(poste["angle"])
	var devant := Vector2(-sin(a), -cos(a))
	return _mettre(nom, Vector2(poste["x"], poste["z"]) - devant * recul, a + PI)


func _ecrire(sur: Node3D, texte: String, taille: int, ou: Vector3, couleur: Color, bord: Color, police: Font = null, portee := 60.0) -> void:
	var e := Label3D.new()
	e.text = texte
	e.font_size = taille
	e.outline_size = 8 if taille >= 30 else 3
	e.pixel_size = 0.005
	e.modulate = couleur
	e.outline_modulate = bord
	e.position = ou
	e.visibility_range_end = portee
	if police:
		e.font = police
	sur.add_child(e)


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
