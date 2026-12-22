extends RefCounted
## Les effets dessinés dans la scène, chacun réservé à son moment : les signes de manga au-dessus d'une tête, le contour
## coloré d'un objet maudit, le contrat qui tombe en pixels, un sceau temporel qui apparaît.
## « Effets réduits » (réglages, confort) : ils se montrent et s'effacent, sans rebond, ni envol, ni vague.

const Qualite := preload("res://scripts/qualite.gd")
const Sons := preload("res://scripts/sons.gd")
const Fils := preload("res://scripts/fils.gd")
const SIGNES := preload("res://interface/signes.png")
const SCEAU := preload("res://interface/sceau.png")
## L'ordre des dessins dans interface/signes.png (quatre par rangée).
const RANGS := ["exclamation", "question", "goutte", "veine", "eclats", "note", "points", "spirale"]
const COTE := 128
## L'humeur d'une réplique et le signe qui l'accompagne ; les autres humeurs se lisent bien assez sur le visage.
const SIGNE_DE := {"surprise": "exclamation", "curieux": "question", "colere": "veine", "peur": "goutte", "inquiet": "goutte",
	"joie": "eclats", "gaie": "note", "las": "points", "sonne": "spirale"}


## Un signe de manga à côté de la tête de ce personnage, le temps de deux battements.
static func signe(modele: Node3D, nom: String, secondes := 1.5) -> void:
	if not RANGS.has(nom) or not modele.is_inside_tree():
		return
	if modele.has_meta("signe") and is_instance_valid(modele.get_meta("signe")):
		(modele.get_meta("signe") as Node).queue_free()
	var i := RANGS.find(nom)
	var s := Sprite3D.new()
	s.texture = SIGNES
	s.region_enabled = true
	s.region_rect = Rect2(COTE * (i % 4), COTE * (i / 4), COTE, COTE)
	s.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var haut := hauteur(modele)
	var taille := clampf(haut * 0.27, 0.17, 0.46)
	# De loin, un signe grandit un peu : un agent du guet s'exclame à vingt mètres.
	var oeil := modele.get_viewport().get_camera_3d()
	if oeil:
		taille *= clampf(oeil.global_position.distance_to(modele.global_position) / 6.0, 1.0, 2.6)
	s.pixel_size = taille / COTE
	s.offset = Vector2(COTE * 0.62, COTE * 0.10)
	s.position.y = haut
	modele.add_child(s)
	modele.set_meta("signe", s)
	var tw := s.create_tween()
	if Qualite.option("effets"):
		s.scale = Vector3.ONE * 0.2
		tw.tween_property(s, "scale", Vector3.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	else:
		s.modulate.a = 0.0
		tw.tween_property(s, "modulate:a", 1.0, 0.25)
	tw.tween_interval(secondes)
	tw.tween_property(s, "modulate:a", 0.0, 0.25)
	tw.tween_callback(s.queue_free)


## Du sol au sommet du crâne, d'après le modèle.
static func hauteur(modele: Node3D) -> float:
	if modele.has_meta("haut"):
		return modele.get_meta("haut")
	var haut := 0.0
	for mi: MeshInstance3D in modele.find_children("*", "MeshInstance3D", true, false):
		haut = maxf(haut, (modele.global_transform.affine_inverse() * mi.global_transform * mi.get_aabb()).end.y)
	haut = clampf(haut, 0.3, 2.0)
	modele.set_meta("haut", haut)
	return haut


## Cerne un objet d'un fil de couleur, pendant `secondes` (zéro : jusqu'à nouvel ordre).
static func aura(objet: Node3D, secondes := 0.0, epaisseur := 0.011) -> void:
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/aura.gdshader")
	mat.set_shader_parameter("epaisseur", epaisseur)
	mat.set_shader_parameter("force", 0.0)
	var vises := objet.find_children("*", "MeshInstance3D", true, false)
	if objet is MeshInstance3D:
		vises.append(objet)
	for mi: MeshInstance3D in vises:
		mi.material_overlay = mat
	var tw := objet.create_tween()
	tw.tween_property(mat, "shader_parameter/force", 1.0, 0.8)
	if secondes > 0.0:
		tw.tween_interval(secondes)
		tw.tween_property(mat, "shader_parameter/force", 0.0, 0.8)
		tw.tween_callback(func() -> void:
			for mi in vises:
				if is_instance_valid(mi) and mi.material_overlay == mat:
					mi.material_overlay = null)


# --- Le contrat de Clovis ------------------------------------------------------------------------------------

const LARGE := 24
const HAUT := 32


## La feuille lumineuse que projette la tablette : un en-tête rose, des lignes serrées, une case à signer.
static func contrat() -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	var carre := QuadMesh.new()
	carre.size = Vector2(0.0262, 0.0262)
	mm.mesh = carre
	mm.instance_count = LARGE * HAUT
	var alea := RandomNumberGenerator.new()
	alea.seed = 49
	for y in HAUT:
		for x in LARGE:
			var c := Color("fbf6ff")
			if x == 0 or y == 0 or x == LARGE - 1 or y == HAUT - 1:
				c = Color("3b2b57")
			elif y < 6:
				c = Color("f26bd1") if y != 3 or x < 5 or x > 18 else Color.WHITE
			elif y > 24 and x > 12 and x < 22 and y < 30:
				c = Color("3de6c7") if x == 13 or x == 21 or y == 25 or y == 29 else Color("e6fffa")
			elif y % 2 == 0 and x > 2 and x < 21 and y < 24 and alea.randf() < 0.82:
				c = Color("8a7fa8")
			var i := y * LARGE + x
			mm.set_instance_transform(i, Transform3D(Basis(), Vector3((x - LARGE * 0.5 + 0.5) * 0.026, (HAUT * 0.5 - y - 0.5) * 0.026, 0)))
			mm.set_instance_color(i, c)
			# De bas en haut, avec un peu de désordre.
			mm.set_instance_custom_data(i, Color(clampf((1.0 - float(y) / HAUT) * 0.75 + alea.randf() * 0.25, 0.0, 1.0), alea.randf(), alea.randf(), alea.randf()))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = ShaderMaterial.new()
	(mi.material_override as ShaderMaterial).shader = preload("res://shaders/pixels.gdshader")
	(mi.material_override as ShaderMaterial).set_shader_parameter("chute", 0.0)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = 1.5
	mi.scale = Vector3(1, 0.02, 1)
	return mi


static func deplier(feuille: Node3D) -> void:
	if not Qualite.option("effets"):
		feuille.scale = Vector3.ONE
		return
	feuille.create_tween().tween_property(feuille, "scale", Vector3.ONE, 0.28).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## La feuille se défait en pixels, puis disparaît.
static func effriter(feuille: MultiMeshInstance3D) -> void:
	Sons.jouer_ici("pixels", feuille.global_position, 0.0, 9.0)
	if not Qualite.option("effets"):
		feuille.queue_free()
		return
	var tw := feuille.create_tween()
	tw.tween_property(feuille.material_override, "shader_parameter/chute", 1.0, 1.5)
	tw.tween_callback(feuille.queue_free)


# --- Un sceau temporel ----------------------------------------------------------------------------------------

## Un sceau de cire à fleur de lys paraît entre celui qui donne et celui qui reçoit, au milieu d'un écheveau de fils.
static func sceau(parent: Node3D, ou: Vector3) -> void:
	var n := Node3D.new()
	parent.add_child(n)
	n.global_position = ou
	var s := Sprite3D.new()
	s.texture = SCEAU
	s.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	s.pixel_size = 0.40 / SCEAU.get_width()
	s.no_depth_test = true      # les fils tournent autour, aucun ne le barre
	s.modulate.a = 0.0
	n.add_child(s)
	var e := Fils.Echeveau.new()
	for k in 7:
		var axe := Vector3(sin(k * 1.9), 1.6, cos(k * 1.9)).normalized()
		var u := axe.cross(Vector3(0.3, 0.1, 1.0)).normalized()
		var v := axe.cross(u)
		var trace := PackedVector3Array()
		for i in 65:
			var a := TAU * 1.5 * i / 64.0 + k
			trace.append((u * cos(a) + v * sin(a)) * (0.29 + 0.018 * k + 0.05 * i / 64.0))
		e.fil(trace, [Fils.OR, Fils.ROUGE, Fils.OR, Fils.CYAN, Fils.OR_PALE, Fils.BLEU, Fils.MAGENTA][k], 0.014, k / 7.0)
	var fils := Fils.objet(e, 0.006)
	n.add_child(fils)
	Sons.jouer_ici("tissage", ou, -4.0, 8.0)
	Fils.mener(fils, "tisse", 0.8)
	var tw := n.create_tween()
	tw.tween_property(s, "modulate:a", 1.0, 0.6)
	tw.tween_interval(2.2)
	tw.tween_callback(func() -> void: Fils.mener(fils, "defait", 0.8))
	tw.tween_property(s, "modulate:a", 0.0, 0.8)
	tw.tween_callback(n.queue_free)
	if Qualite.option("effets"):
		n.create_tween().tween_property(fils, "rotation:y", 2.4, 4.2)
