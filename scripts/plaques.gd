extends Node3D
## Les plaques de rue, bleues à liseré blanc : au coin des maisons, ou sur un poteau là où il n'y a pas de mur. Les
## places et les vrais noms viennent de donnees/plaques.bin (outils/plaques/fabriquer_plaques.py). On bâtit les
## carrés de ville proches un par un, et seules les plaques les plus proches portent un vrai texte.

const Paquet := preload("res://scripts/paquet.gd")
const Relief := preload("res://scripts/relief.gd")
const Tas := preload("res://scripts/maillage.gd")
const PORTEE := 170.0
const LECTURE := 46.0
const TEXTES := 14
const HAUTE := 0.44
## Le blanc des lettres le jour, au couchant et la nuit (éclairées comme le reste, elles seraient grises au soleil rasant).
const BLANCS: Array[Color] = [Color(0.98, 0.98, 0.94), Color(0.96, 0.88, 0.80), Color(0.50, 0.56, 0.80)]

var materiau: Material
var _paquet: RefCounted
var _noms: Array = []
var _carres := {}                 # « i_j » -> [nœud, plaques]
var _textes: Array[Label3D] = []
var _dans := 0.0


func preparer(p_materiau: Material) -> void:
	materiau = p_materiau
	_paquet = Paquet.new()
	if not _paquet.ouvrir("res://donnees/plaques.bin"):
		_paquet = null
		return
	_noms = _paquet.table["noms"]
	for k in TEXTES:
		var t := Label3D.new()
		t.font = preload("res://polices/plaques.ttf")
		t.font_size = 48
		t.pixel_size = 0.0036
		t.line_spacing = -8.0
		t.outline_size = 0
		t.modulate = BLANCS[0]
		t.double_sided = false
		t.alpha_cut = Label3D.ALPHA_CUT_DISCARD if OS.has_feature("mobile") else Label3D.ALPHA_CUT_DISABLED
		t.visible = false
		add_child(t)
		_textes.append(t)


## « Boulevard du Roi René » : le genre de la voie sur une ligne, son nom sur l'autre.
static func deux_lignes(nom: String) -> String:
	var mots := nom.to_upper().split(" ")
	return nom.to_upper() if mots.size() < 2 else mots[0] + "\n" + " ".join(mots.slice(1))


static func largeur(nom: String) -> float:
	var plus_long := 0
	for l in deux_lignes(nom).split("\n"):
		plus_long = maxi(plus_long, l.length())
	return clampf(0.22 + plus_long * 0.071, 0.62, 1.9)


func _process(delta: float) -> void:
	_dans -= delta
	if _dans > 0.0 or _paquet == null:
		return
	_dans = 0.35
	var camera := get_viewport().get_camera_3d()
	if camera:
		suivre(camera.global_position)


## Bâtit le carré manquant le plus proche, démonte les lointains, et met les textes sur les plaques qu'on peut lire.
func suivre(oeil: Vector3, tous := false) -> void:
	visible = oeil.y < 400.0
	if not visible:
		return
	var cote: float = _paquet.table["cote"]
	var x0: float = _paquet.table["x0"]
	var z0: float = _paquet.table["z0"]
	var manque := []
	for i in range(floori((oeil.x - PORTEE - x0) / cote), floori((oeil.x + PORTEE - x0) / cote) + 1):
		for j in range(floori((oeil.z - PORTEE - z0) / cote), floori((oeil.z + PORTEE - z0) / cote) + 1):
			var cle := "%d_%d" % [i, j]
			if not _carres.has(cle) and _paquet.contient("carres", cle):
				manque.append([Vector2(x0 + (i + 0.5) * cote - oeil.x, z0 + (j + 0.5) * cote - oeil.z).length(), cle])
	manque.sort()
	for m in manque if tous else manque.slice(0, 1):
		_batir(m[1])
	var lisibles := []
	for cle in _carres.keys():
		var c: Array = _carres[cle]
		var ij: PackedStringArray = cle.split("_")
		var coin := Vector2(x0 + int(ij[0]) * cote, z0 + int(ij[1]) * cote)
		var pres := Vector2(clampf(oeil.x, coin.x, coin.x + cote), clampf(oeil.z, coin.y, coin.y + cote))
		var d := pres.distance_to(Vector2(oeil.x, oeil.z))
		if d > PORTEE + 60.0:
			(c[0] as Node3D).queue_free()
			_carres.erase(cle)
		elif d < LECTURE:
			for p in c[1]:
				var vers: Vector3 = oeil - p[0]
				var e := vers.length()
				var face := vers.dot(p[1]) / maxf(e, 0.01)
				if e < LECTURE and (face > 0.08 or (p[3] and face < -0.08)):
					lisibles.append([e, p, 1.0 if face > 0.0 else -1.0])
	lisibles.sort_custom(func(a, b): return a[0] < b[0])
	var ambiance: Variant = get_parent().get("ambiance")
	var lettres := BLANCS[clampi(ambiance if ambiance is int else 0, 0, 2)]
	for k in TEXTES:
		var t := _textes[k]
		t.visible = k < lisibles.size()
		if t.visible:
			t.modulate = lettres
			var p: Array = lisibles[k][1]
			var n: Vector3 = p[1] * lisibles[k][2]
			t.text = deux_lignes(p[2])
			t.global_transform = Transform3D(Basis(Vector3.UP, atan2(n.x, n.z)), p[0] + n * 0.028)


func _batir(cle: String) -> void:
	var noeud := Node3D.new()
	noeud.name = "Plaques_" + cle
	add_child(noeud)
	var tas := Tas.new()
	var corps := StaticBody3D.new()
	corps.name = "Poteaux"
	corps.collision_layer = 1
	corps.add_to_group("insaisissable")
	var tige := CylinderShape3D.new()
	tige.radius = 0.06
	tige.height = 2.6
	var liste := []
	var bleu := Tas.couleur(0x2F68C2)
	var blanc := Tas.couleur(0xF2F1EA)
	var gris := Tas.couleur(0x5B6470)
	for p in _paquet.json("carres", cle).get("plaques", []):
		var n := Vector3(p[3], 0, p[4]).normalized()
		var poteau: bool = p[6] > 0.5
		var pied := Vector3(p[1], Relief.hauteur(p[1] + n.x * 0.6, p[2] + n.z * 0.6), p[2])
		if poteau:
			pied.y = Relief.hauteur(p[1], p[2])
		var nom: String = _noms[int(p[0])]
		var l := largeur(nom)
		var centre := pied + Vector3(0, p[5], 0) + n * (0.0 if poteau else 0.035)
		var angle := atan2(n.x, n.z)
		tas.boite(centre, Vector3(l, HAUTE, 0.04), blanc, angle)
		tas.boite(centre, Vector3(l - 0.05, HAUTE - 0.05, 0.052), bleu, angle)
		if poteau:
			tas.boite(pied + Vector3(0, 1.32, 0) , Vector3(0.07, 2.7, 0.03), gris, angle)
			var proprietaire := corps.create_shape_owner(corps)
			corps.shape_owner_set_transform(proprietaire, Transform3D(Basis(), pied + Vector3(0, 1.3, 0)))
			corps.shape_owner_add_shape(proprietaire, tige)
		liste.append([centre, n, nom, poteau])
	var mi := MeshInstance3D.new()
	mi.name = "Panneaux"
	mi.mesh = tas.maillage(true)
	mi.material_override = materiau
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	noeud.add_child(mi)
	noeud.add_child(corps)
	_carres[cle] = [noeud, liste]
