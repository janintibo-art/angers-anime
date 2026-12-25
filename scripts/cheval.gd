extends RefCounted
## Le cheval du manège (modeles/cheval.glb, fabriqué par outils/blender/chevaux.py). Un seul modèle pour toute
## l'écurie : la robe de chacun se peint ici, à la place des six couleurs-clés du modèle, et sa taille est celle
## du nœud. Ses animations : repos, broute, pas, trot, galop, en_l_air, cabre, hennit.

const FICHIER := "res://modeles/cheval.glb"
## Les couleurs-clés, dans l'ordre d'une robe : la robe, les crins, les balzanes, la liste, les sabots, le museau.
const CLES := [Color(1, 0, 0), Color(0, 1, 0), Color(0, 0, 1), Color(1, 1, 0), Color(0, 1, 1), Color(1, 0, 1)]
const UNE_FOIS := ["cabre", "hennit"]
## Les allures, de la plus lente à la plus vive ; la vitesse (m/s) où les sabots ne glissent pas, pour un cheval de taille 1
## (outils/blender/chevaux.py les annonce) ; et les instants du cycle où un sabot se pose : c'est là que le bruit tombe.
const ALLURES := ["pas", "trot", "galop"]
const VITESSES := {"pas": 1.33, "trot": 4.32, "galop": 12.22}
const POSES := {"pas": [0.0, 0.25, 0.5, 0.75], "trot": [0.0, 0.5], "galop": [0.0, 0.10, 0.34, 0.46]}
const Ombres := preload("res://scripts/ombres.gd")

static var _maillages := {}       # robe -> maillage peint
static var _matiere: ShaderMaterial


static func existe() -> bool:
	return ResourceLoader.exists(FICHIER)


## Un cheval prêt à poser, ou null si le modèle manque. `robe` : six couleurs « rrggbb », dans l'ordre de CLES.
## Dans ses métas : « anim » (ses animations), « squelette », « selle » (l'os où le roi s'assoit).
static func creer(robe: Array, taille := Vector3.ONE) -> Node3D:
	if not existe():
		return null
	var scene := load(FICHIER) as PackedScene
	if scene == null:
		return null
	var modele := scene.instantiate() as Node3D
	modele.scale = taille
	if _matiere == null:
		_matiere = ShaderMaterial.new()
		_matiere.shader = preload("res://shaders/toon_objet.gdshader")
		_matiere.set_shader_parameter("couleurs_de_blender", true)
		var encre := ShaderMaterial.new()
		encre.shader = preload("res://shaders/contour.gdshader")
		encre.set_shader_parameter("normales_lissees", false)
		encre.set_shader_parameter("epaisseur", 0.0011)
		encre.set_shader_parameter("epaisseur_min", 0.0045)
		encre.set_shader_parameter("epaisseur_max", 0.2)
		_matiere.next_pass = encre
	var cle := "/".join(PackedStringArray(robe))
	for n in modele.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if not _maillages.has(cle):
			_maillages[cle] = _peindre(mi.mesh as ArrayMesh, robe)
		mi.mesh = _maillages[cle]
		mi.material_override = _matiere
		mi.extra_cull_margin = 1.5
	Ombres.sous(modele, Vector2(1.1, 2.6))
	var squelettes := modele.find_children("*", "Skeleton3D", true, false)
	if not squelettes.is_empty():
		var s := squelettes[0] as Skeleton3D
		modele.set_meta("squelette", s)
		modele.set_meta("selle", s.find_bone("selle"))
	var anims := modele.find_children("*", "AnimationPlayer", true, false)
	if not anims.is_empty():
		var anim := anims[0] as AnimationPlayer
		for nom in anim.get_animation_list():
			anim.get_animation(nom).loop_mode = Animation.LOOP_NONE if nom in UNE_FOIS else Animation.LOOP_LINEAR
		modele.set_meta("anim", anim)
		if anim.has_animation("repos"):
			anim.play("repos")
	return modele


## Le même maillage, aux couleurs de cette robe. Les couleurs de Blender sont linéaires : celles de la robe aussi.
static func _peindre(source: ArrayMesh, robe: Array) -> ArrayMesh:
	var teintes: Array[Color] = []
	for k in CLES.size():
		teintes.append(Color.html(String(robe[k])).srgb_to_linear() if k < robe.size() else Color.WHITE)
	var peint := ArrayMesh.new()
	for s in source.get_surface_count():
		var a := source.surface_get_arrays(s)
		var c: PackedColorArray = a[Mesh.ARRAY_COLOR]
		for i in c.size():
			for k in CLES.size():
				var cle: Color = CLES[k]
				if absf(c[i].r - cle.r) + absf(c[i].g - cle.g) + absf(c[i].b - cle.b) < 0.1:
					c[i] = teintes[k]
					break
		a[Mesh.ARRAY_COLOR] = c
		peint.add_surface_from_arrays(source.surface_get_primitive_type(s), a, [], {}, source.surface_get_format(s) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
	return peint


static func lecteur(modele: Node3D) -> AnimationPlayer:
	return modele.get_meta("anim") if modele != null and modele.has_meta("anim") else null


## Garde une animation en boucle ; à rappeler à chaque image sans risque. `rythme` : sa vitesse de lecture.
static func tenir(modele: Node3D, nom: String, rythme := 1.0, fondu := 0.25) -> void:
	var anim := lecteur(modele)
	if anim == null or not anim.has_animation(nom):
		return
	if anim.current_animation != nom:
		# D'une allure à l'autre, la foulée continue là où elle en était.
		var ou := anim.current_animation_position / anim.current_animation_length if anim.current_animation in ALLURES and nom in ALLURES else 0.0
		anim.play(nom, fondu)
		if ou > 0.0:
			anim.seek(ou * anim.current_animation_length, true)
	anim.speed_scale = rythme


## Joue une fois une animation (« cabre », « hennit »), depuis le début ; rend sa durée.
static func jouer(modele: Node3D, nom: String, fondu := 0.15) -> float:
	var anim := lecteur(modele)
	if anim == null or not anim.has_animation(nom):
		return 0.0
	anim.speed_scale = 1.0
	if anim.current_animation == nom:
		anim.stop(true)
	anim.play(nom, fondu)
	return anim.get_animation(nom).length


## L'allure qui va à cette vitesse : on change de l'une à l'autre là où les deux foulées sont aussi loin de leur
## vitesse naturelle.
static func allure(vitesse: float) -> String:
	return "pas" if vitesse < 2.4 else ("trot" if vitesse < 7.3 else "galop")


## La selle dans le monde, sans la taille du cheval : où le roi pose son bassin, et comment le dos est tourné.
static func assise(modele: Node3D) -> Transform3D:
	var s := modele.get_meta("squelette", null) as Skeleton3D
	var os_: int = modele.get_meta("selle", -1)
	if s == null or os_ < 0:
		return Transform3D(modele.global_basis.orthonormalized(), modele.global_transform * Vector3(0, 1.5, -0.12))
	var ici := s.global_transform * s.get_bone_global_pose(os_)
	var repos := s.global_transform * s.get_bone_global_rest(os_)
	return Transform3D(ici.basis.orthonormalized() * repos.basis.orthonormalized().inverse() * modele.global_basis.orthonormalized(), ici.origin)


## Les sabots qui se sont posés depuis le dernier appel : 0 la plupart du temps, 1, parfois 2 au trot. `memoire` : un
## dictionnaire qu'on lui rend à chaque fois (il y range où en était la foulée).
static func sabots_poses(modele: Node3D, memoire: Dictionary) -> int:
	var anim := lecteur(modele)
	if anim == null or not anim.is_playing() or not POSES.has(anim.current_animation):
		memoire["u"] = -1.0
		return 0
	var u := anim.current_animation_position / anim.current_animation_length
	var avant := float(memoire.get("u", -1.0))
	memoire["u"] = u
	if avant < 0.0 or memoire.get("allure", "") != anim.current_animation:
		memoire["allure"] = anim.current_animation
		return 0
	var n := 0
	for p: float in POSES[anim.current_animation]:
		if (avant < p and p <= u) if u >= avant else (p > avant or p <= u):
			n += 1
	return n
