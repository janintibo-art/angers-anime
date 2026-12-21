extends RefCounted
## Personnages modelés dans Blender (dossier modeles/, fabriqués par outils/blender/personnages.py).
## Charge un modèle glTF, lui applique le shader toon et le contour, et prépare ses
## animations en boucle : repos, marche, course.

const DOSSIER := "res://modeles/"
## Animations de la cinématique, jouées une seule fois.
const UNE_FOIS := ["boire", "vertige", "chute", "regarder"]


static func existe(nom: String) -> bool:
	return ResourceLoader.exists(DOSSIER + nom + ".glb")


## Renvoie le modèle prêt à poser dans la scène, ou null si le fichier manque.
## Son AnimationPlayer est rangé dans la méta « anim ».
static func creer(nom: String, avec_contour := true) -> Node3D:
	if not existe(nom):
		return null
	var scene := load(DOSSIER + nom + ".glb") as PackedScene
	if scene == null:
		return null
	var modele := scene.instantiate() as Node3D
	modele.scale = Vector3.ONE * 0.93
	var contour: ShaderMaterial = null
	if avec_contour:
		contour = ShaderMaterial.new()
		contour.shader = preload("res://shaders/contour.gdshader")
		contour.set_shader_parameter("normales_lissees", false)
		contour.set_shader_parameter("epaisseur", 0.0011)
		contour.set_shader_parameter("epaisseur_min", 0.007)
		contour.set_shader_parameter("epaisseur_max", 0.2)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/toon.gdshader")
	mat.next_pass = contour
	var texture_ := false
	for n in modele.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		mi.extra_cull_margin = 1.0
		# Le roi René est le seul personnage réaliste de la ville : il garde sa matière
		# d'origine, sans aplats ni contour noir.
		var origine := mi.mesh.surface_get_material(0) as BaseMaterial3D if mi.mesh and mi.mesh.get_surface_count() > 0 else null
		if origine and origine.albedo_texture:
			origine.roughness = 0.62
			origine.metallic = 0.0
			origine.metallic_specular = 0.35
			# L'éclairage de la ville est réglé pour les aplats : sans ce complément de
			# lumière propre, la matière réaliste paraît presque noire.
			origine.emission_enabled = true
			origine.emission_texture = origine.albedo_texture
			origine.emission_energy_multiplier = 0.5
			texture_ = true
		else:
			mi.material_override = mat
	var racine := modele
	if texture_:
		# Ce modèle regarde vers +Z et a sa vraie taille : on le retourne dans une enveloppe.
		modele.scale = Vector3.ONE * 0.95
		modele.rotation.y = PI
		racine = Node3D.new()
		racine.name = nom
		racine.add_child(modele)
	var anims := modele.find_children("*", "AnimationPlayer", true, false)
	if not anims.is_empty():
		var anim := anims[0] as AnimationPlayer
		for cle in anim.get_animation_list():
			anim.get_animation(cle).loop_mode = Animation.LOOP_NONE if cle in UNE_FOIS else Animation.LOOP_LINEAR
		racine.set_meta("anim", anim)
		if anim.has_animation("repos"):
			anim.play("repos")
	return racine


## Joue l'animation qui correspond à la vitesse (m/s) : repos, marche ou course.
static func animer(modele: Node3D, vitesse: float, seuil_course := 6.0, pas_marche := 2.6, pas_course := 6.2) -> void:
	var anim := modele.get_meta("anim", null) as AnimationPlayer
	if anim == null:
		return
	var nom := "repos"
	var rythme := 1.0
	if vitesse > seuil_course:
		nom = "course"
		rythme = vitesse / pas_course
	elif vitesse > 0.25:
		nom = "marche"
		rythme = clampf(vitesse / pas_marche, 0.5, 2.2)
	if anim.current_animation != nom and anim.has_animation(nom):
		anim.play(nom, 0.18)
	anim.speed_scale = rythme
