extends Node3D
## Le dessous d'Angers, morceau par morceau : ceux qui entourent le roi sont là, les autres attendent sur le disque.
## Maillages, lumière et sols solides sortent de l'atelier (outils/blender/dessous.py) ; ici, on les pose et on les allume.

const Echoppes := preload("res://scripts/echoppes.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Lac := preload("res://scripts/lac.gd")
const DOSSIER := "res://dessous/"
## Le dessous est rangé tout en haut du monde, à l'écart de la ville et des autres pièces.
const ALTITUDE := 700.0
## Comme les salles : leur lumière est déjà peinte, les lampes du jeu n'éclairent que ceux qui y passent.
const COUCHE := 1 << 18
## Combien de vraies lampes suivent les plus proches lampes peintes, pour éclairer les personnages.
const LUEURS := 3
## La clarté qui traîne partout quand la voûte est ouverte.
const CLARTE := Vector3(0.095, 0.150, 0.160)

static var _fiches := {}
static var _places := []

var poses := {}
var _demandes := {}
var _lueurs: Array[OmniLight3D] = []
var force_jour := Vector3.ONE
## Ce que chaque morceau reçoit du jour, quand ce n'est pas tout : le puits de la grande chambre a son bouchon.
var parts := {}
var _lacs := {}


static func fiches() -> Dictionary:
	if _fiches.is_empty():
		_fiches = JSON.parse_string(FileAccess.get_file_as_string(DOSSIER + "dessous.json"))
	return _fiches


## Ceux qui ont une place sous la ville. Les autres (« t_ligne ») sont des bouts de décor qu'un jeu pose où il veut (draisine.gd).
static func places() -> Array:
	if _places.is_empty():
		_places = fiches().keys().filter(func(nom: String) -> bool: return not nom.begins_with("t_"))
	return _places


static func origine(nom: String) -> Vector3:
	var o: Array = fiches()[nom]["origine"]
	return Vector3(o[0], float(o[1]) + ALTITUDE, o[2])


## À quelle distance de ce point commence le morceau (0 : on est dedans).
static func distance(nom: String, ou: Vector3) -> float:
	var b: Array = fiches()[nom]["boite"]
	var q := ou - origine(nom)
	return Vector3(maxf(maxf(float(b[0]) - q.x, q.x - float(b[3])), 0.0), maxf(maxf(float(b[1]) - q.y, q.y - float(b[4])), 0.0), maxf(maxf(float(b[2]) - q.z, q.z - float(b[5])), 0.0)).length()


func _ready() -> void:
	for i in LUEURS:
		var o := OmniLight3D.new()
		o.light_cull_mask = 0xFFFFF & ~COUCHE
		o.visible = false
		add_child(o)
		_lueurs.append(o)


## Pose tout de suite les morceaux nommés : on attend qu'ils soient là (en descendant une échelle, sous le voile noir).
func poser(noms: Array) -> void:
	for nom: String in noms:
		if not poses.has(nom):
			_batir(nom, load(DOSSIER + nom + ".res"))


## Les morceaux qui commencent à moins de `rayon` mètres de ce point.
func autour(ou: Vector3, rayon: float) -> Array:
	return places().filter(func(nom: String) -> bool: return distance(nom, ou) < rayon)


## Quand il entre plus de jour que l'atelier n'en a cuit, il y en a partout, jusque dans l'ombre.
func _clarte(part: float) -> Vector3:
	return CLARTE * force_jour * clampf(part - 1.0, 0.0, 2.0)


## Ce qui reste du jour sous les grilles : la nuit, presque rien.
func regler_le_jour(force: Vector3) -> void:
	force_jour = force
	for nom: String in poses:
		_regler(nom, (poses[nom] as Node3D).get_node("Pierre"))


func _regler(nom: String, mi: MeshInstance3D) -> void:
	var part := float(parts.get(nom, 1.0))
	var m := mi.mesh.surface_get_material(0) as ShaderMaterial
	m.set_shader_parameter("force_jour", force_jour * part)
	m.set_shader_parameter("clarte", _clarte(part))
	if is_instance_valid(_lacs.get(nom)):
		(_lacs[nom] as Lac).regler(part * clampf(force_jour.length() / sqrt(3.0), 0.0, 1.0), force_jour * part, _clarte(part))


## Le lac d'un morceau posé, ou rien.
func lac(nom: String) -> Lac:
	return _lacs[nom] if is_instance_valid(_lacs.get(nom)) else null


## Demande les morceaux proches, pose ceux qui sont arrivés, range ceux que l'on a laissés loin derrière.
func suivre(ou: Vector3, pres: float, loin: float) -> void:
	for nom: String in places():
		var d := distance(nom, ou)
		var chemin := DOSSIER + nom + ".res"
		if poses.has(nom):
			if d > loin:
				(poses[nom] as Node3D).queue_free()
				poses.erase(nom)
		elif _demandes.has(nom):
			if ResourceLoader.load_threaded_get_status(chemin) == ResourceLoader.THREAD_LOAD_LOADED:
				_demandes.erase(nom)
				_batir(nom, ResourceLoader.load_threaded_get(chemin))
				return                                          # un seul par image : aucun à-coup
		elif d < pres:
			ResourceLoader.load_threaded_request(chemin)
			_demandes[nom] = true


func vider() -> void:
	for nom: String in poses:
		(poses[nom] as Node3D).queue_free()
	poses.clear()


func _batir(nom: String, m: ArrayMesh) -> void:
	var fiche: Dictionary = fiches()[nom]
	var piece := Node3D.new()
	piece.name = nom
	piece.position = origine(nom)
	var mi := MeshInstance3D.new()
	mi.name = "Pierre"
	mi.mesh = m
	mi.layers = COUCHE
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	(m.surface_get_material(0) as ShaderMaterial).set_shader_parameter("finesse", 1.0 if Qualite.actuel() != Qualite.BASSE else 0.0)
	piece.add_child(mi)
	var corps := StaticBody3D.new()
	corps.name = "Solide"
	var forme := CollisionShape3D.new()
	forme.shape = m.get_meta("sol")
	corps.add_child(forme)
	piece.add_child(corps)
	for e in fiche.get("ecriteaux", []):
		var l := Echoppes.ecriteau(piece, String(e[7]), Vector3(e[0], e[1], e[2]), float(e[3]), int(e[4]), Color(String(e[5])), int(e[6]))
		l.modulate = l.modulate.darkened(0.12)
	if fiche.has("flammes"):
		piece.add_child(_flammes(fiche["flammes"]))
	if fiche.has("halos"):
		piece.add_child(_halos(fiche["halos"]))
	if fiche.has("rais"):
		piece.add_child(_rais(fiche["rais"]))
	add_child(piece)
	poses[nom] = piece
	if fiche.has("lac"):
		_lacs[nom] = Lac.new()
		(_lacs[nom] as Lac).preparer(piece, m, fiche, Basis(Vector3(fiche["axe"][0], 0, fiche["axe"][1]), Vector3.UP, Vector3(-float(fiche["axe"][1]), 0, fiche["axe"][0])))
	_regler(nom, mi)


## Les flammes des cierges et des torches : une petite image tournée vers l'œil, stable, à peine vivante.
func _flammes(liste: Array) -> MultiMeshInstance3D:
	var q := QuadMesh.new()
	q.size = Vector2(1.0, 2.0)
	q.center_offset = Vector3(0, 0.8, 0)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = q
	mm.instance_count = liste.size()
	for i in liste.size():
		var f: Array = liste[i]
		mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ONE * float(f[3])), Vector3(f[0], f[1], f[2])))
		mm.set_instance_color(i, Color(fposmod(i * 0.37, 1.0), 0, 0))
	return _nuee("Flammes", mm, preload("res://shaders/flamme.gdshader"))


## Les lampes au loin, dans la grande chambre : l'air humide s'allume autour d'elles.
func _halos(liste: Array) -> MultiMeshInstance3D:
	var q := QuadMesh.new()
	q.size = Vector2(2.0, 2.0)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = q
	mm.instance_count = liste.size()
	for i in liste.size():
		var h: Array = liste[i]
		mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ONE * float(h[3])), Vector3(h[0], h[1], h[2])))
	return _nuee("Halos", mm, preload("res://shaders/lueur.gdshader"))


## Le jour qui tombe d'une grille : un fût de lumière, large en bas, et la poussière qui danse dedans.
func _rais(liste: Array) -> MultiMeshInstance3D:
	var c := CylinderMesh.new()
	c.top_radius = 1.0
	c.bottom_radius = 1.42
	c.height = 1.0
	c.radial_segments = 20
	c.rings = 1
	c.cap_top = false
	c.cap_bottom = false
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = c
	mm.instance_count = liste.size()
	for i in liste.size():
		var f: Array = liste[i]
		var h := float(f[4])
		mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3(f[3], h, f[3])), Vector3(f[0], float(f[1]) - h * 0.5, f[2])))
	return _nuee("Rais", mm, preload("res://shaders/rai.gdshader"))


func _nuee(nom: String, mm: MultiMesh, shader: Shader) -> MultiMeshInstance3D:
	var mi := MultiMeshInstance3D.new()
	mi.name = nom
	mi.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = shader
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


## Les lampes peintes les plus proches d'ici éclairent pour de vrai les visages qui passent.
func eclairer(ou: Vector3) -> void:
	var proches := []
	for nom: String in poses:
		var o := origine(nom)
		for l: Array in fiches()[nom].get("lampes", []):
			var q := o + Vector3(l[0], l[1], l[2])
			var d := q.distance_squared_to(ou)
			if d < 400.0:
				proches.append([d, q, l])
	proches.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	for i in LUEURS:
		_lueurs[i].visible = i < proches.size()
		if i < proches.size():
			var l: Array = proches[i][2]
			_lueurs[i].global_position = proches[i][1]
			_lueurs[i].light_energy = float(l[3]) * 0.9
			_lueurs[i].omni_range = float(l[4])
			_lueurs[i].light_color = Color(String(l[5]))
