extends RefCounted
## Personnages modelés dans Blender (dossier modeles/, fabriqués par outils/blender/personnages.py).
## Charge un modèle glTF, lui applique le shader toon et le contour, et prépare ses
## animations en boucle : repos, marche, course.

const Qualite := preload("res://scripts/qualite.gd")
const DOSSIER := "res://modeles/"
## Animations de la cinématique, jouées une seule fois.
const UNE_FOIS := ["hisser", "franchir", "atterrir", "boire", "vertige", "chute", "regarder", "degainer", "frapper", "touche", "siffler", "tendre",
	"poing_d", "poing_g", "encaisser", "col", "saluer", "reverence", "hausser", "surpris", "content", "pointer", "tamponner"]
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
## Ceux-là n'ont pas de squelette : leurs morceaux bougent un par un. Les oiseaux avec scripts/pigeon.gd, les sculptures de la
## Maison d'Adam avec scripts/bois_vivant.gd.
const PIGEONS := ["pixel", "narcisse", "syndicat_president", "syndicat_affame", "syndicat_plumeau", "syndicat_ancien", "syndicat_diva",
	"syndicat_eclaireur", "syndicat_juge", "syndicat_avocat"]
const DE_BOIS := ["adam_tricouillard", "adam_flute", "adam_cornemuse", "adam_belle", "adam_galant"]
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


## Ce que le shader doit savoir de chaque personnage anime (visage, motifs) : donnees/visages.json, écrit avec les modèles.
const FICHES := "res://donnees/visages.json"
static var _visages: Dictionary = {}

## Les humeurs d'un visage. D'abord les yeux : paupières baissées, pente des sourcils (froncés au-dessus de zéro),
## leur hauteur, yeux rieurs. Puis la bouche : ouverture, demi-largeur, sourire, rondeur.
const HUMEURS := {
	"neutre": [Vector4(0, 0, 0, 0), Vector4(0, 0.17, 0.35, 0)],
	"gaie": [Vector4(0, -0.05, 0.25, 0.30), Vector4(0, 0.21, 0.95, 0)],
	"joie": [Vector4(1, -0.10, 0.50, 1.0), Vector4(0.80, 0.21, 1.0, 0)],
	"colere": [Vector4(0.12, 0.95, -0.55, 0), Vector4(0.45, 0.16, -0.9, 0)],
	"severe": [Vector4(0.24, 0.55, -0.35, 0), Vector4(0, 0.13, -0.35, 0)],
	"tristesse": [Vector4(0.24, -0.90, 0.10, 0), Vector4(0, 0.12, -1.0, 0)],
	"surprise": [Vector4(0, -0.12, 1.0, 0), Vector4(0.75, 0.13, 0, 0.9)],
	"peur": [Vector4(0, -0.85, 0.85, 0), Vector4(0.50, 0.18, -0.8, 0)],
	"malice": [Vector4(0.28, 0.32, 0.15, 0.25), Vector4(0, 0.20, 1.15, 0)],
	"las": [Vector4(0.44, -0.25, -0.10, 0), Vector4(0, 0.14, -0.05, 0)],
	"inquiet": [Vector4(0, -0.75, 0.40, 0), Vector4(0.10, 0.11, -0.6, 0.3)],
	"curieux": [Vector4(0, -0.18, 0.75, 0), Vector4(0, 0.14, 0.15, 0)],
	"tendresse": [Vector4(0.30, -0.45, 0.15, 0.15), Vector4(0, 0.16, 0.75, 0)],
	"douleur": [Vector4(1, 0.80, -0.50, 0), Vector4(0.45, 0.18, -0.7, 0)],
	"sonne": [Vector4(1, -0.30, 0.30, 0), Vector4(0.28, 0.11, 0, 0.8)],
}
## L'humeur qui va avec chaque geste ; les autres gestes gardent celle du personnage.
const HUMEUR_DU_GESTE := {"garde": "colere", "frapper": "colere", "touche": "douleur", "assomme": "sonne", "mains": "peur", "rire": "joie",
	"telephone": "inquiet", "saluer": "gaie", "reverence": "gaie", "applaudir": "joie", "surpris": "surprise", "content": "joie",
	"tamponner": "severe"}
## Les os qui restent sur la chaise pendant que les mains parlent.
const BAS_DU_CORPS := ["bassin", "cuisse_D", "tibia_D", "pied_D", "cuisse_G", "tibia_G", "pied_G"]
const MARCHES := ["marche", "trot", "course", "sprint"]
## Les trois allures du roi, et la vitesse (m/s) où ses pieds collent au sol pour chacune (mesurées par essai_pas.gd).
const ALLURES_ANIME := ["marche", "course", "sprint"]
const ALLURES_DU_ROI := ["marche", "trot", "course"]
const PAS_DU_ROI := Vector3(1.6, 3.8, 5.6)
## Où en est le clip quand un de ses pieds se pose ; l'autre se pose une moitié de clip plus tard.
const POSE_DU_PIED := 0.30
## Son trot : tant de sa course, le reste de sa marche.
const PART_DE_COURSE := 0.65
## Les personnages connus par leur nom affiché : la bouche de celui qui parle bouge (sons.gd).
static var _parleurs := {}


static func _fiches() -> Dictionary:
	if _visages.is_empty() and FileAccess.file_exists(FICHES):
		_visages = JSON.parse_string(FileAccess.get_file_as_string(FICHES))
	return _visages.get("visages", {})


static func _v3(l: Array) -> Vector3:
	return Vector3(l[0], l[1], l[2])


static func _dessiner(mat: ShaderMaterial, fiche: Dictionary) -> void:
	if fiche.is_empty():
		return
	mat.set_shader_parameter("chance", randf())
	for cle in ["iris", "poils", "motif_a", "motif_b", "levres"]:
		if fiche.has(cle):
			mat.set_shader_parameter(cle, _v3(fiche[cle]))
	for cle in ["oeil", "teint", "motif"]:
		if fiche.has(cle):
			var l: Array = fiche[cle]
			mat.set_shader_parameter(cle, Vector4(l[0], l[1], l[2], l[3]))
	for cle in ["cils", "frange"]:
		mat.set_shader_parameter(cle, float(fiche.get(cle, 0.0)))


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
	var fiche: Dictionary = _fiches().get(nom, {})
	var contour: ShaderMaterial = null
	if avec_contour:
		contour = ShaderMaterial.new()
		contour.shader = preload("res://shaders/contour.gdshader") if fiche.is_empty() else preload("res://shaders/contour_perso.gdshader")
		contour.set_shader_parameter("normales_lissees", false)
		contour.set_shader_parameter("epaisseur", 0.0011)
		contour.set_shader_parameter("epaisseur_min", 0.0045 if fiche.is_empty() else 0.0035)
		contour.set_shader_parameter("epaisseur_max", 0.2)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/toon_objet.gdshader") if fiche.is_empty() else preload("res://shaders/toon_perso.gdshader")
	mat.set_shader_parameter("couleurs_de_blender", true)
	if nom in DE_BOIS or nom == "narcisse":        # au pied des lanternes de la Maison d'Adam : leur quête se joue le soir
		mat.set_shader_parameter("sous_la_lampe", 0.8)
	mat.next_pass = contour
	_dessiner(mat, fiche)
	modele.scale *= float(fiche.get("taille", 1.0))
	if not fiche.is_empty():
		modele.set_meta("matiere", mat)
		modele.set_meta("naturel", String(fiche.get("humeur", "neutre")))
		var a: Dictionary = _visages["allures"]
		modele.set_meta("allures", Vector3(a["marche"], a["course"], a["sprint"]))
		expression(modele, "", 0.0)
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
	racine.set_meta("fiche", nom)
	if not nom in DE_BOIS:
		preload("res://scripts/ombres.gd").sous(racine, Vector2(0.95, 0.80))
	if nom in PIGEONS or nom in DE_BOIS:
		var bete: Node = (preload("res://scripts/pigeon.gd") if nom in PIGEONS else preload("res://scripts/bois_vivant.gd")).new()
		modele.add_child(bete)
		modele.set_meta("pigeon", bete)
	var anims := modele.find_children("*", "AnimationPlayer", true, false)
	if not anims.is_empty():
		var anim := anims[0] as AnimationPlayer
		_ajouter_gestes(anim, GESTES.get(nom, GESTES_ANIME))
		if nom in REALISTES:
			_ajouter_le_trot(anim)
			racine.set_meta("allures", PAS_DU_ROI)
			racine.set_meta("clips", ALLURES_DU_ROI)
		for cle in anim.get_animation_list():
			anim.get_animation(cle).loop_mode = Animation.LOOP_NONE if cle.trim_prefix("assis_") in UNE_FOIS else Animation.LOOP_LINEAR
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


## Le même geste, assis : le buste et les bras de celui qui parle, les jambes de celui qui est à table. Rend son nom, ou
## rien si ce modèle ne sait pas le faire. Fabriqué à la première demande.
static func geste_assis(modele: Node3D, geste: String) -> String:
	var anim := lecteur(modele)
	if anim == null or geste == "":
		return ""
	var nom := "assis_" + geste
	if anim.has_animation(nom):
		return nom
	if not anim.has_animation(geste) or not anim.has_animation("assis"):
		return ""
	var g := anim.get_animation(geste).duplicate() as Animation
	var assis := anim.get_animation("assis")
	for t in range(g.get_track_count() - 1, -1, -1):
		if String(g.track_get_path(t)).get_slice(":", 1) in BAS_DU_CORPS:
			g.remove_track(t)
	for t in assis.get_track_count():
		if String(assis.track_get_path(t)).get_slice(":", 1) in BAS_DU_CORPS:
			var ici := g.add_track(assis.track_get_type(t))
			g.track_set_path(ici, assis.track_get_path(t))
			g.track_insert_key(ici, 0.0, assis.track_get_key_value(t, 0))
	anim.get_animation_library("").add_animation(nom, g)
	return nom


## Entre la marche et la course du roi, il manquait un pas : à sa vitesse ordinaire, ses pieds glissaient. Les deux clips
## posent le même pied au même instant ; le trot est donc, à chaque instant, une pose entre les deux.
static func _ajouter_le_trot(anim: AnimationPlayer) -> void:
	if anim.has_animation("trot") or not anim.has_animation("marche") or not anim.has_animation("course"):
		return
	var pas := anim.get_animation("marche")
	var course := anim.get_animation("course")
	var trot := Animation.new()
	trot.length = lerpf(pas.length, course.length, PART_DE_COURSE)
	const CLES := 24
	for a in pas.get_track_count():
		var sorte := pas.track_get_type(a)
		var b := course.find_track(pas.track_get_path(a), sorte)
		if b < 0 or not sorte in [Animation.TYPE_ROTATION_3D, Animation.TYPE_POSITION_3D]:
			continue
		var t := trot.add_track(sorte)
		trot.track_set_path(t, pas.track_get_path(a))
		for k in CLES + 1:
			var u := float(k) / CLES
			if sorte == Animation.TYPE_ROTATION_3D:
				trot.rotation_track_insert_key(t, u * trot.length, pas.rotation_track_interpolate(a, u * pas.length).slerp(
						course.rotation_track_interpolate(b, u * course.length), PART_DE_COURSE))
			else:
				trot.position_track_insert_key(t, u * trot.length, pas.position_track_interpolate(a, u * pas.length).lerp(
						course.position_track_interpolate(b, u * course.length), PART_DE_COURSE))
	anim.get_animation_library("").add_animation("trot", trot)


## Ses animations, ou rien (Pixel n'en a pas).
static func lecteur(modele: Node3D) -> AnimationPlayer:
	return modele.get_meta("anim") if modele.has_meta("anim") else null


static func _matiere(modele: Node3D) -> ShaderMaterial:
	return modele.get_meta("matiere") if modele.has_meta("matiere") else null


## Joue un geste une fois, depuis le début.
static func jouer(modele: Node3D, nom: String, fondu := 0.12) -> void:
	var anim := lecteur(modele)
	if anim and anim.has_animation(nom):
		anim.speed_scale = 1.0
		if anim.current_animation == nom:
			anim.stop(true)   # sinon le même geste, déjà en cours, ne repart pas du début
		anim.play(nom, fondu)
		_humeur_du_geste(modele, nom)


## Garde un geste en boucle (« garde », « assomme »…) ; à rappeler à chaque image sans risque.
static func tenir(modele: Node3D, nom: String, fondu := 0.2) -> void:
	var anim := lecteur(modele)
	if anim and anim.has_animation(nom) and anim.current_animation != nom:
		anim.speed_scale = 1.0
		anim.play(nom, fondu)
		_humeur_du_geste(modele, nom)


## Joue l'animation qui correspond à la vitesse (m/s) : repos, marche, puis deux allures de plus en plus vives. Chacun
## connaît la vitesse où ses pieds collent au sol. `seuil_course` : au-delà, il ne marche plus ; sinon, c'est à mi-chemin.
static func animer(modele: Node3D, vitesse: float, seuil_course := 0.0) -> void:
	var anim := lecteur(modele)
	if anim == null:
		return
	var nom: String = modele.get_meta("repos", "repos")
	var rythme := 1.0
	if vitesse > 0.25:
		var clips: Array = modele.get_meta("clips", ALLURES_ANIME)
		var pas: Vector3 = modele.get_meta("allures", Vector3(2.6, 6.2, 6.2))
		if not modele.has_meta("clips"):
			pas *= modele.global_basis.get_scale().y / 0.93
		if seuil_course <= 0.0:
			seuil_course = 0.5 * (pas.x + pas.y)
		var k := 0 if vitesse <= seuil_course else (1 if vitesse <= 0.5 * (pas.y + pas.z) else 2)
		nom = clips[k]
		rythme = clampf(vitesse / pas.x, 0.5, 2.2) if k == 0 else vitesse / pas[k]
	if modele.has_meta("parapluie") and anim.has_animation(nom + "_couvert"):
		nom += "_couvert"      # le bras qui tient le manche ne se balance pas (parapluie.gd)
	if anim.current_animation != nom and anim.has_animation(nom):
		# D'une allure à l'autre, le pas continue là où il en était.
		var ou := anim.current_animation_position / anim.current_animation_length if anim.current_animation in MARCHES and nom in MARCHES else 0.0
		anim.play(nom, 0.18)
		if ou > 0.0:
			anim.seek(ou * anim.current_animation_length, true)
		if modele.has_meta("en_geste"):
			modele.remove_meta("en_geste")
			expression(modele, "")
	anim.speed_scale = rythme


# --- Le visage des personnages anime -----------------------------------------------------------

static func _humeur_du_geste(modele: Node3D, geste: String) -> void:
	if geste.begins_with("assis_"):
		return          # à table, c'est la conversation qui fait les visages (soiree.gd)
	if HUMEUR_DU_GESTE.has(geste):
		modele.set_meta("en_geste", true)
		expression(modele, HUMEUR_DU_GESTE[geste])
	elif modele.has_meta("en_geste"):
		modele.remove_meta("en_geste")
		expression(modele, "")


## Change l'expression du visage, en `duree` secondes ; un nom vide rend au personnage son humeur habituelle.
static func expression(modele: Node3D, nom: String, duree := 0.16) -> void:
	if modele.has_meta("pigeon"):
		modele.get_meta("pigeon").mine(nom)
	var mat := _matiere(modele)
	if mat == null:
		return
	if nom == "":
		nom = modele.get_meta("naturel")
	if modele.get_meta("humeur", "") == nom:
		return
	modele.set_meta("humeur", nom)
	var yeux: Vector4 = HUMEURS[nom][0]
	var bouche: Vector4 = HUMEURS[nom][1]
	modele.set_meta("bouche", bouche)
	if modele.has_meta("fondu"):
		(modele.get_meta("fondu") as Tween).kill()
		modele.remove_meta("fondu")
	if duree <= 0.0 or not modele.is_inside_tree():
		mat.set_shader_parameter("mimique", yeux)
		mat.set_shader_parameter("bouche", bouche)
		return
	var fondu := modele.create_tween().set_parallel()
	fondu.tween_method(func(v: Vector4) -> void: mat.set_shader_parameter("mimique", v), mat.get_shader_parameter("mimique"), yeux, duree)
	fondu.tween_method(func(v: Vector4) -> void: mat.set_shader_parameter("bouche", v), mat.get_shader_parameter("bouche"), bouche, duree)
	modele.set_meta("fondu", fondu)


## Une émotion qui passe : l'expression dure `secondes`, puis l'humeur habituelle revient.
static func emotion(modele: Node3D, nom: String, secondes := 2.0) -> void:
	if not modele.has_meta("matiere") or not modele.is_inside_tree():
		return
	expression(modele, nom)
	var retour := modele.create_tween()          # attaché au modèle : il s'en va avec lui
	retour.tween_interval(secondes)
	retour.tween_callback(func() -> void:
		if modele.get_meta("humeur", "") == nom and not modele.has_meta("en_geste"):
			expression(modele, ""))


## Donne à ce modèle le nom qui s'affiche quand il parle. `seul` : plus personne d'autre ne répond à ce nom.
static func nommer(modele: Node3D, nom: String, seul := false) -> void:
	var l: Array = [] if seul else (_parleurs.get(nom, []) as Array).filter(func(m: Variant) -> bool: return is_instance_valid(m))
	if not l.has(modele):
		l.append(modele)
	_parleurs[nom] = l


static func parleurs(nom: String) -> Array:
	return (_parleurs.get(nom, []) as Array).filter(func(m: Variant) -> bool: return is_instance_valid(m) and (m as Node3D).is_visible_in_tree())


## La bouche de celui qui parle : `ouverture` et `rondeur` de 0 à 1. Les deux à zéro la rendent à son expression.
static func parler(modele: Node3D, ouverture: float, rondeur: float) -> void:
	if modele.has_meta("pigeon"):
		modele.get_meta("pigeon").ouverture = ouverture
	var mat := _matiere(modele)
	if mat == null:
		return
	var b: Vector4 = modele.get_meta("bouche")
	if ouverture > 0.02:
		b = Vector4(ouverture, lerpf(maxf(b.y, 0.15), 0.12, rondeur) * (1.0 + 0.12 * (1.0 - rondeur) * (1.0 - ouverture)), b.z * 0.7, rondeur)
	elif b.x > 0.0:
		b.x *= 0.3       # entre deux mots, la bouche se referme presque
	mat.set_shader_parameter("bouche", b)


## La tête suit quelque chose des yeux (un Node3D), ou regarde de nouveau devant elle (null).
static func regarder(modele: Node3D, cible: Node3D) -> void:
	if modele.has_meta("pigeon"):
		modele.get_meta("pigeon").cible = cible
		return
	var oeil: LookAtModifier3D = modele.get_meta("regard") if modele.has_meta("regard") else null
	if oeil == null:
		if cible == null or not modele.has_meta("matiere"):
			return
		var os_ := modele.find_children("*", "Skeleton3D", true, false)
		if os_.is_empty():
			return
		oeil = LookAtModifier3D.new()
		oeil.bone_name = "tete"
		oeil.forward_axis = SkeletonModifier3D.BONE_AXIS_MINUS_Z
		oeil.primary_rotation_axis = Vector3.AXIS_Y
		oeil.use_angle_limitation = true
		oeil.symmetry_limitation = true
		oeil.primary_limit_angle = deg_to_rad(130.0)
		oeil.primary_damp_threshold = 0.6
		oeil.secondary_limit_angle = deg_to_rad(50.0)
		oeil.secondary_damp_threshold = 0.6
		oeil.duration = 0.35
		oeil.ease_type = Tween.EASE_IN_OUT
		oeil.transition_type = Tween.TRANS_SINE
		(os_[0] as Skeleton3D).add_child(oeil)
		modele.set_meta("regard", oeil)
	if cible == null:
		if oeil.has_meta("actif"):
			oeil.remove_meta("actif")
			oeil.target_node = NodePath()
		return
	if oeil.has_meta("actif") and oeil.get_meta("actif") == cible.get_instance_id():
		return
	oeil.set_meta("actif", cible.get_instance_id())
	oeil.target_node = oeil.get_path_to(cible)


# --- Des passants tous différents --------------------------------------------------------------

const PEAUX := [0xFFE3D0, 0xF5D2B4, 0xE8B890, 0xC99773, 0x9A6844, 0x7A4C32]
const TIGNASSES := [0x2A1E2E, 0x3A2A22, 0x5A3A2A, 0x7A5230, 0xD8B35A, 0xA84A2E, 0x8A3B2E, 0x3A4E9A, 0xE7A0C0, 0x4FA9A0, 0x7F68B8]
const HAUTS := [0xE45B5B, 0x5B8FE4, 0xF2F0E8, 0xF2C94C, 0x4FB389, 0xF29BC0, 0x9B7BD8, 0xF08A4B, 0x3F5F8A, 0x7A9A4A, 0x8A3B4A, 0x5AA6B8]
const BAS := [0x2D3550, 0x4A4E58, 0x6B4F3A, 0x26303F, 0xD9CDB5, 0x5A6E9A, 0x7A4A4A, 0x4A6A5A]


static func _lineaire(hexa: int, melange := 1.0) -> Vector4:
	var c := Color.hex((hexa << 8) | 0xFF).srgb_to_linear()
	return Vector4(c.r, c.g, c.b, melange)


## D'autres couleurs pour la même silhouette : deux passants du même modèle ne se ressemblent plus. Les cheveux
## blancs, les uniformes et les manteaux gardent les leurs.
static func varier(modele: Node3D, nom: String, alea: RandomNumberGenerator) -> void:
	var mat := _matiere(modele)
	if mat == null:
		return
	var fige: Array = VETEMENTS_FIGES.get(nom, [])
	for r in [["teinte_peau", PEAUX, 0.7], ["teinte_cheveux", TIGNASSES, 0.8], ["teinte_haut", HAUTS, 0.85], ["teinte_bas", BAS, 0.7], ["teinte_accent", HAUTS, 0.8]]:
		var tire: float = alea.randf()
		var couleur: int = r[1][alea.randi() % (r[1] as Array).size()]
		if tire < float(r[2]) and not String(r[0]) in fige:
			mat.set_shader_parameter(r[0], _lineaire(couleur))
	modele.scale *= alea.randf_range(0.96, 1.05)


const VETEMENTS_FIGES := {
	"passant_1": ["teinte_haut"], "passant_5": ["teinte_haut", "teinte_accent"], "passant_8": ["teinte_haut", "teinte_bas", "teinte_accent"],
	"passant_9": ["teinte_cheveux", "teinte_accent"], "passant_10": ["teinte_bas"], "passant_11": ["teinte_haut"],
}
