extends RefCounted
## Personnages modelés dans Blender (dossier modeles/, fabriqués par outils/blender/personnages.py).
## Charge un modèle glTF, lui applique le shader toon et le contour, et prépare ses
## animations en boucle : repos, marche, course.

const Qualite := preload("res://scripts/qualite.gd")
const DOSSIER := "res://modeles/"
## Animations de la cinématique, jouées une seule fois.
const UNE_FOIS := ["hisser", "franchir", "atterrir", "boire", "vertige", "chute", "regarder", "degainer", "frapper", "touche", "siffler", "tendre",
	"poing_d", "poing_g", "encaisser"]
## Gestes ajoutés sans refaire les modèles : ceux du roi (outils/blender/roi_gestes.py), et ceux
## que partagent tous les personnages anime, qui ont le même squelette (outils/blender/gestes.py).
const GESTES := {"roi_rene": "roi_rene_gestes"}
const GESTES_ANIME := "anime_gestes"


static func existe(nom: String) -> bool:
	return ResourceLoader.exists(DOSSIER + nom + ".glb")


## Renvoie le modèle prêt à poser dans la scène, ou null si le fichier manque.
## Son AnimationPlayer est rangé dans la méta « anim ».
## Modèles réalistes (matières d'origine gardées) ; tous les autres passent au shader toon.
const REALISTES := ["roi_rene"]
const EMISSION_JOUR := 0.5
const EMISSION_NUIT := 0.18
static var _matieres_realistes: Array = []
static var _nuit := 0.0


## Lumière propre des modèles réalistes selon l'ambiance : 0 le jour, 1 la nuit.
static func eclairer_realistes(nuit: float) -> void:
	_nuit = nuit
	_matieres_realistes = _matieres_realistes.filter(func(m): return is_instance_valid(m))
	for m in _matieres_realistes:
		(m as BaseMaterial3D).emission_energy_multiplier = lerpf(EMISSION_JOUR, EMISSION_NUIT, nuit)


static func creer(nom: String, avec_contour := true) -> Node3D:
	if not existe(nom):
		return null
	# Sur PC, le roi a un modèle plus fin et des textures deux fois plus grandes.
	var fichier := nom
	if nom in REALISTES and Qualite.reglages().get("roi_hd", false) and existe(nom + "_hd"):
		fichier = nom + "_hd"
	var scene := load(DOSSIER + fichier + ".glb") as PackedScene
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
	mat.shader = preload("res://shaders/toon_objet.gdshader")
	mat.set_shader_parameter("couleurs_de_blender", true)
	mat.next_pass = contour
	# Le roi René est le seul personnage réaliste de la ville : il garde ses matières d'origine
	# (toutes ses surfaces), sans aplats ni contour noir. Il est reconnu par son nom, plus par
	# la présence d'une texture.
	var texture_ := nom in REALISTES
	for n in modele.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		mi.extra_cull_margin = 1.0
		if not texture_:
			mi.material_override = mat
			continue
		for k in (mi.mesh.get_surface_count() if mi.mesh else 0):
			var origine := mi.get_active_material(k) as BaseMaterial3D
			if origine == null:
				continue
			# Copie propre à ce modèle : les réglages ne touchent pas la ressource importée.
			var m := origine.duplicate() as BaseMaterial3D
			# L'éclairage de la ville est réglé pour les aplats : sans un complément de lumière
			# propre (texture « lueur » du modèle, assombrie sur le métal), la matière réaliste
			# paraît presque noire à l'ombre. Il baisse la nuit (voir eclairer_realistes), pour
			# que le roi ne luise pas dans le noir.
			m.emission_energy_multiplier = lerpf(EMISSION_JOUR, EMISSION_NUIT, _nuit)
			_matieres_realistes.append(m)
			mi.set_surface_override_material(k, m)
	var racine := modele
	if texture_:
		# Ce modèle regarde vers +Z et a sa vraie taille : on le retourne dans une enveloppe.
		modele.scale = Vector3.ONE * 0.95
		modele.rotation.y = PI
		racine = Node3D.new()
		racine.name = nom
		racine.add_child(modele)
	preload("res://scripts/ombres.gd").sous(racine, Vector2(0.95, 0.80))
	var anims := modele.find_children("*", "AnimationPlayer", true, false)
	if not anims.is_empty():
		var anim := anims[0] as AnimationPlayer
		_ajouter_gestes(anim, GESTES.get(nom, GESTES_ANIME))
		for cle in anim.get_animation_list():
			anim.get_animation(cle).loop_mode = Animation.LOOP_NONE if cle in UNE_FOIS else Animation.LOOP_LINEAR
		racine.set_meta("anim", anim)
		if anim.has_animation("repos"):
			anim.play("repos")
	return racine


## Copie les animations d'un autre fichier du même squelette. Godot a retiré de celui-ci les
## pistes qui ne bougent pas : sans elles, les pieds pendraient. On les reprend de « repos ».
static func _ajouter_gestes(anim: AnimationPlayer, fichier: String) -> void:
	# La bibliothèque est partagée entre les copies du modèle : une seule fois suffit.
	if not existe(fichier) or not anim.has_animation("repos") or anim.has_animation("garde"):
		return
	var scene := (load(DOSSIER + fichier + ".glb") as PackedScene).instantiate()
	var source := scene.find_children("*", "AnimationPlayer", true, false)
	if not source.is_empty():
		var repos := anim.get_animation("repos")
		var gestes := source[0] as AnimationPlayer
		for cle in gestes.get_animation_list():
			if anim.has_animation(cle):
				continue
			var g := gestes.get_animation(cle)
			for t in repos.get_track_count():
				if g.find_track(repos.track_get_path(t), repos.track_get_type(t)) < 0:
					repos.copy_track(t, g)
			anim.get_animation_library("").add_animation(cle, g)
	scene.free()


## Joue un geste une fois, depuis le début.
static func jouer(modele: Node3D, nom: String, fondu := 0.12) -> void:
	var anim := modele.get_meta("anim", null) as AnimationPlayer
	if anim and anim.has_animation(nom):
		anim.speed_scale = 1.0
		if anim.current_animation == nom:
			anim.stop(true)   # sinon le même geste, déjà en cours, ne repart pas du début
		anim.play(nom, fondu)


## Garde un geste en boucle (« garde », « assomme »…) ; à rappeler à chaque image sans risque.
static func tenir(modele: Node3D, nom: String, fondu := 0.2) -> void:
	var anim := modele.get_meta("anim", null) as AnimationPlayer
	if anim and anim.has_animation(nom) and anim.current_animation != nom:
		anim.speed_scale = 1.0
		anim.play(nom, fondu)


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
