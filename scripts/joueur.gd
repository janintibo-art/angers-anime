extends CharacterBody3D
## Personnage de test (PC et Android) : marche, course, saut, caméra à la
## troisième personne qui ne traverse pas les murs, et caméra libre. Il grimpe aussi : scripts/escalade.gd.
##
## Clavier (AZERTY ou QWERTY) : ZQSD/WASD bouger, Maj courir, Espace sauter (devant un mur : grimper),
## souris regarder, molette rapprocher ou éloigner la caméra, F caméra libre, 1 à 9 lieux.
## Manette : stick gauche bouger, stick droit regarder, A sauter, Y caméra libre.

const VITESSE_MARCHE := 4.2
const VITESSE_COURSE := 8.5
const VITESSE_LIBRE := 25.0
const SAUT := 4.6
const SENSIBILITE := 0.0025
## De combien le modèle descend pour que le bassin se pose sur l'assise d'un banc.
const HAUTEUR_ASSISE := 0.33
## D'où part le bras de la caméra ; dans une pièce basse, il part plus bas que le plafond permis.
const HAUTEUR_DU_BRAS := 1.55
const SOUS_LES_POUTRES := 0.5
const Perso := preload("res://scripts/personnage.gd")
const Sons := preload("res://scripts/sons.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Relief := preload("res://scripts/relief.gd")
const Escalade := preload("res://scripts/escalade.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Casque := preload("res://scripts/casque.gd")
const Cheval := preload("res://scripts/cheval.gd")
## À cheval : le temps de sauter en selle, de combien le bassin se tient au-dessus de la selle, et ce qu'il faut de
## plus à la caméra pour voir le cheval entier.
const ELAN_EN_SELLE := 0.34
const ASSISE := 0.10
const RECUL_A_CHEVAL := 1.3
## Ce qu'un cheval contourne de lui-même quand il bute dessus : un réverbère, un banc, un arbre, une borne (chemin.gd).
const PETITS_OBSTACLES := ["MobilierCollision", "ArbresCollision", "Bornes"]

var gravite: float = ProjectSettings.get_setting("physics/3d/default_gravity", 9.8)
var lacet := 0.0
var tangage := -0.25
## La hauteur que la caméra ne dépasse pas, dans une pièce basse : au-dessus, les poutres boucheraient la vue.
var plafond := INF
## Dans une galerie, son dos boucherait la vue : la caméra passe d'office par-dessus son épaule (dessous.gd).
var a_l_etroit := false
var camera_libre := false
var reperes: Array = []
## Bâtit les quartiers autour d'un point avant qu'on y arrive ; vrai s'il a fallu en bâtir (principal.gd).
var batir: Callable
var tactile: Node = null
## Vrai pendant un dialogue ou quand le journal est ouvert : le roi ne bouge plus.
var bloque := false
var _geste := 0.0
var _tenu := false   # geste en boucle (fouiller) jusqu'à lacher()
var _fige := 0.0     # secondes pendant lesquelles les commandes de marche sont ignorées
## Assis sur un banc : le roi ne bouge plus tant qu'on ne touche pas aux commandes.
var assis := false
## Sorte de cachette où il se tient (« massif », « banc »), ou vide ; il est alors « assis ».
var cachette := ""
## Passager d'un tram, d'un bus ou d'un taxi : le roi est caché, la caméra suit le véhicule.
var passager := false
## Affamé ou épuisé (scripts/survie.gd) : on ne peut plus courir.
var essouffle := false
## Ce qu'il lui reste de sa vitesse, avec un meuble sur la tête (portage.gd). Moins de 1 : il ne grimpe plus non plus.
var fardeau := 1.0
## Posture tenue à l'arrêt à la place du repos (« garde », « parer ») ; voir scripts/bagarre.gd.
var posture := ""
## Vrai pendant une parade : les pieds ne quittent pas le sol.
var ancre := false
## À l'arrêt, le roi reste tourné vers ce point (son adversaire) ; INF : personne.
var regarde := Vector3.INF
## Où les commandes veulent aller, à plat (longueur 1 au plus).
var voulu := Vector3.ZERO
## Qui le mène quand personne ne touche au joystick, et lui tient la laisse : les pas du joueur dans la vraie rue (promenade.gd).
var meneur: Node = null
## Vrai quand ce sont ces pas-là qui le portent : il passe devant les portes sans entrer.
var mene := false
var escalade: Escalade
## Le cheval qu'il monte (scripts/ecurie.gd), ou null. Le roi reste le corps qui bouge : le cheval est porté sous lui.
var cheval: Node3D = null
## De combien la selle le hausse : la caméra monte d'autant, et le casque s'y fie pour la tête du joueur (monture.gd).
var selle_haute := 0.0
## Sa vitesse du moment, le long de son cap (m/s) : l'écurie y règle le bruit des sabots.
var train := 0.0
var _harnais := {}             # ce cheval-là : « pas », « trot », « galop » (m/s), « saut », « taille »
var _cap := 0.0                # où regarde le cheval
var _esquive := Vector3.ZERO   # le pas de côté qu'il fait devant un petit obstacle
var _cote_d_esquive := 1.0
var _en_selle := 0.0           # depuis quand il est monté : le temps de sauter en selle
var _d_ou := Transform3D()     # d'où il a sauté
var _hanches := Vector3.INF    # son bassin, dans son modèle : c'est lui qu'on pose sur la selle
var _echelle := Vector3.ONE
var _numero := 0.0             # le cheval se cabre ou hennit : on le laisse finir
var _hausse := 0.0
var _glisse := Vector3.ZERO    # la caméra rattrape en douceur un roi qui vient de changer de place
## Vrai quand il est accroché à un mur, ou en train de se hisser.
var grimpe: bool:
	get: return escalade != null and escalade.actif()
var _elan := Vector3.ZERO    # recul dû à un coup reçu
var _epaule := 1.0   # côté de la caméra quand un mur la colle au roi : 1 à droite, -1 à gauche
var _recul := 4.5    # distance de la caméra en ce moment
var _debout := Vector3.ZERO
var _forme: CollisionShape3D

var pivot: Node3D
var bras: SpringArm3D
var camera: Camera3D
var corps_visuel: Node3D
var cam_libre: Camera3D


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1 | 4   # la ville, et les gens qui se battent (scripts/combattant.gd)
	floor_max_angle = deg_to_rad(46)
	floor_snap_length = 0.4
	safe_margin = 0.02
	var forme := CapsuleShape3D.new()
	forme.radius = 0.35
	forme.height = 1.75
	var cs := CollisionShape3D.new()
	cs.shape = forme
	cs.position.y = 0.875
	add_child(cs)
	_forme = cs
	corps_visuel = _creer_personnage()
	add_child(corps_visuel)
	_ombre = corps_visuel.get_node_or_null("OmbreContact")
	pivot = Node3D.new()
	pivot.position.y = HAUTEUR_DU_BRAS
	add_child(pivot)
	bras = SpringArm3D.new()
	bras.collision_mask = 1
	var sphere := SphereShape3D.new()
	sphere.radius = 0.25
	bras.shape = sphere
	bras.add_excluded_object(get_rid())
	pivot.add_child(bras)
	camera = Camera3D.new()
	camera.near = 0.1
	camera.far = 2500.0
	camera.fov = 70.0
	# Pas au bout du bras : elle le suit, sans les à-coups (voir _suivre).
	pivot.add_child(camera)
	camera.position.z = _recul
	camera.current = true
	cam_libre = Camera3D.new()
	cam_libre.near = 0.1
	cam_libre.far = 2500.0
	cam_libre.fov = 70.0
	get_parent().add_child.call_deferred(cam_libre)
	escalade = Escalade.new()
	escalade.name = "Escalade"
	add_child(escalade)
	regler_camera()


## La distance choisie dans les réglages, ou à la molette.
func regler_camera() -> void:
	if passager:
		return
	var degagee := _recul >= bras.spring_length - 0.05
	bras.spring_length = float(Qualite.camera["distance"]) + (RECUL_A_CHEVAL if cheval != null else 0.0)
	if degagee and get_tree().paused:     # dans le menu, on voit tout de suite ce que l'on choisit
		_recul = bras.spring_length
		camera.position.z = _recul
		camera.h_offset = 0.5 * int(Qualite.camera["epaule"])


func _creer_personnage() -> Node3D:
	# Le roi René est le personnage principal ; l'ancien personnage sert de repli.
	for nom in ["roi_rene", "personnage"]:
		var modele := Perso.creer(nom)
		if modele:
			return modele
	var n := Node3D.new()
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/toon_objet.gdshader")
	var contour := ShaderMaterial.new()
	contour.shader = preload("res://shaders/contour.gdshader")
	contour.set_shader_parameter("normales_lissees", false)
	mat.next_pass = contour
	var pieces := [
		[CapsuleMesh.new(), Vector3(0, 0.62, 0), Vector3(0.62, 0.95, 0.5), Color(0.24, 0.32, 0.62)],
		[SphereMesh.new(), Vector3(0, 1.45, 0), Vector3(0.48, 0.5, 0.46), Color(1.0, 0.87, 0.76)],
		[SphereMesh.new(), Vector3(0, 1.56, 0.04), Vector3(0.54, 0.44, 0.54), Color(0.35, 0.22, 0.42)],
		[SphereMesh.new(), Vector3(0.11, 1.45, -0.21), Vector3(0.09, 0.13, 0.06), Color(0.1, 0.1, 0.2)],
		[SphereMesh.new(), Vector3(-0.11, 1.45, -0.21), Vector3(0.09, 0.13, 0.06), Color(0.1, 0.1, 0.2)],
	]
	for p in pieces:
		var mesh: PrimitiveMesh = p[0]
		if mesh is CapsuleMesh:
			mesh.radius = 0.5
			mesh.height = 1.3
		else:
			mesh.radius = 0.5
			mesh.height = 1.0
		var arrays := mesh.get_mesh_arrays()
		var nb: int = arrays[Mesh.ARRAY_VERTEX].size()
		var couleurs := PackedColorArray()
		couleurs.resize(nb)
		couleurs.fill((p[3] as Color).srgb_to_linear())
		arrays[Mesh.ARRAY_COLOR] = couleurs
		var am := ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var mi := MeshInstance3D.new()
		mi.mesh = am
		mi.material_override = mat
		mi.position = p[1]
		mi.scale = p[2]
		n.add_child(mi)
	return n


func _unhandled_input(event: InputEvent) -> void:
	if bloque:
		return
	if event is InputEventMouseButton and event.pressed and not _est_mobile():
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not passager and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			var pas := -0.25 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 0.25
			Qualite.camera["distance"] = clampf(float(Qualite.camera["distance"]) + pas, 2.5, 5.5)
			regler_camera()
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		tourner(event.relative * SENSIBILITE)
	if event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_ESCAPE:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_F:
				if not passager:
					basculer_camera_libre()
			_:
				var k: int = event.physical_keycode - KEY_1
				if k >= 0 and k < 9 and not passager:
					aller_au_lieu(k)
	if event is InputEventJoypadButton and event.pressed and not passager:
		if event.button_index == JOY_BUTTON_Y:
			basculer_camera_libre()
		elif event.button_index == JOY_BUTTON_RIGHT_SHOULDER:
			lieu_suivant()


## Joue une fois une animation du personnage (« boire », « regarder »), s'il la possède.
## `fige` : secondes pendant lesquelles le roi ne marche pas ; `envers` : à reculons (rengainer).
func geste(nom: String, fige := 0.0, envers := false) -> void:
	var anim := corps_visuel.get_meta("anim", null) as AnimationPlayer
	if anim and anim.has_animation(nom):
		anim.speed_scale = 1.0
		if anim.current_animation == nom and not envers:
			anim.stop(true)   # deux coups de suite : le second repart du début
		if envers:
			anim.play_backwards(nom, 0.2)
		else:
			anim.play(nom, 0.2 if fige <= 0.0 or fige > 0.45 else 0.08)
		_geste = anim.get_animation(nom).length
		_fige = fige
		_tenu = false
	if nom == "boire":
		Sons.jouer("boire", -4.0)


## Garde un geste en boucle (« fouiller ») jusqu'à lacher(), ou jusqu'à ce que le roi reparte.
func tenir(nom: String) -> void:
	geste(nom)
	_tenu = _geste > 0.0


func lacher() -> void:
	_tenu = false
	_geste = 0.0


## Recule sous un coup : une poussée qui s'éteint vite, sans interrompre le geste en cours.
func pousser(vers: Vector3) -> void:
	escalade.lacher()
	_elan = Vector3(vers.x, 0, vers.z)


## Les murs comptent-ils pour lui ? Pas pendant un bond ou un rétablissement : la courbe est déjà choisie.
func forme_active(oui: bool) -> void:
	_forme.disabled = not oui


## Assoit le roi à l'endroit donné, tourné selon `angle` (rotation du modèle autour de la verticale).
## `geste` : « assis », « lire » ou « accroupi » ; `baisse` : de combien le modèle descend.
func asseoir(siege: Vector3, angle: float, debout: Vector3, geste_tenu := "assis", baisse := HAUTEUR_ASSISE) -> void:
	if assis or passager or camera_libre or cheval != null:
		return
	escalade.lacher()
	assis = true
	_debout = debout
	velocity = Vector3.ZERO
	_forme.disabled = true
	global_position = siege
	corps_visuel.rotation.y = angle
	corps_visuel.position.y = -baisse
	var anim := corps_visuel.get_meta("anim", null) as AnimationPlayer
	if anim and anim.has_animation(geste_tenu):
		anim.speed_scale = 1.0
		anim.play(geste_tenu, 0.3)
	_geste = 0.0


## Relève le roi et le repose devant le banc.
func se_lever(replacer := true) -> void:
	if not assis:
		return
	assis = false
	cachette = ""
	corps_visuel.position.y = 0.0
	_forme.disabled = false
	velocity = Vector3.ZERO
	if replacer:
		global_position = _debout
	Perso.animer(corps_visuel, 0.0)


## Fait du roi un passager (caché, sans collision) ou le rend à la rue.
func embarquer(oui: bool) -> void:
	escalade.lacher()
	if oui and cheval != null:
		demonter(true)         # le cheval reste sur le trottoir : l'écurie le reprend
	if assis:
		se_lever(false)
	passager = oui
	corps_visuel.visible = not oui
	_forme.disabled = oui
	velocity = Vector3.ZERO
	bras.spring_length = 9.0 if oui else float(Qualite.camera["distance"])
	if oui and camera_libre:
		basculer_camera_libre()


func _est_mobile() -> bool:
	return OS.has_feature("mobile")


func tourner(delta_vue: Vector2) -> void:
	lacet -= delta_vue.x
	tangage = clampf(maxf(tangage, _plongee()) - delta_vue.y, _plongee(), 1.2)


func basculer_camera_libre() -> void:
	camera_libre = not camera_libre
	if camera_libre:
		cam_libre.global_transform = camera.global_transform
		cam_libre.current = true
	else:
		camera.current = true


var _lieu := -1


func lieu_suivant() -> void:
	if reperes.is_empty():
		return
	_lieu = (_lieu + 1) % reperes.size()
	aller_au_lieu(_lieu)


func aller_au_lieu(i: int) -> void:
	if i < 0 or i >= reperes.size() or meneur:      # en promenade, ce sont les pas du joueur qui décident
		return
	_lieu = i
	escalade.lacher()
	se_lever(false)
	var r: Array = reperes[i]
	var cible := Relief.au_sol(Vector3(r[1], 0, r[2]))
	if batir.is_valid() and batir.call(cible):
		# Les murs tout neufs ne comptent qu'au prochain pas de la physique.
		await get_tree().physics_frame
		await get_tree().physics_frame
	if camera_libre:
		cam_libre.global_position = cible + Vector3(0, 60, 90)
		cam_libre.look_at(Vector3(cible.x, lerpf(cible.y, r[3], 0.4), cible.z))
		return
	# On cherche un point libre au sol autour du lieu (pas dans un mur).
	for rayon in [0.0, 12.0, 20.0, 30.0, 45.0, 60.0]:
		for k in 12:
			var a := TAU * k / 12.0
			var p: Vector3 = cible + Vector3(cos(a), 0, sin(a)) * rayon
			p.y = Relief.hauteur(p.x, p.z)
			if _place_libre(p):
				global_position = p + Vector3(0, 0.1, 0)
				velocity = Vector3.ZERO
				lacet = atan2(p.x - cible.x, p.z - cible.z)
				return
			if rayon == 0.0:
				break


func _place_libre(p: Vector3) -> bool:
	var espace := get_world_3d().direct_space_state
	var q := PhysicsShapeQueryParameters3D.new()
	var forme := CapsuleShape3D.new()
	forme.radius = 0.45
	forme.height = 1.9
	q.shape = forme
	q.transform = Transform3D(Basis(), p + Vector3(0, 1.05, 0))
	q.collision_mask = 1
	if not espace.intersect_shape(q, 1).is_empty():
		return false
	# Il doit y avoir du sol dessous et rien au-dessus (pas dans un bâtiment) ; sous un auvent, on est dehors.
	var auvents: Array[RID] = []
	for a in get_tree().get_nodes_in_group("auvents"):
		auvents.append((a as CollisionObject3D).get_rid())
	var haut := PhysicsRayQueryParameters3D.create(p + Vector3(0, 120, 0), p + Vector3(0, 2.5, 0), 1, auvents)
	return espace.intersect_ray(haut).is_empty()


## « Sauter » vient-il d'être pressé, au clavier ou au doigt ? Ne le dit qu'une fois.
func saut_demande() -> bool:
	if bloque or ancre or _fige > 0.0:
		return false
	return Input.is_action_just_pressed(&"sauter") or (tactile != null and tactile.has_method("prendre_saut") and tactile.prendre_saut())


func _entree() -> Vector2:
	var v := Input.get_vector(&"gauche", &"droite", &"avant", &"arriere")
	if tactile and tactile.has_method("direction"):
		var t: Vector2 = tactile.direction()
		if t.length() > v.length():
			v = t
	return v


## Dans le casque, sa caméra est la tête du joueur, et il regarde où elle regarde (monture.gd).
func porter_le_casque(yeux: Transform3D, cap: float) -> void:
	lacet = cap
	tangage = clampf(asin(clampf(-yeux.basis.z.y, -1.0, 1.0)), -1.35, 1.2)
	pivot.rotation = Vector3(maxf(tangage, _plongee()), lacet, 0)
	camera.global_transform = yeux
	camera.h_offset = 0.0


## Le casque lui rend sa caméra : elle reprend sa place au bout du bras.
func rendre_la_camera() -> void:
	_recul = minf(bras.spring_length, bras.get_hit_length())
	pivot.rotation = Vector3(maxf(tangage, _plongee()), lacet, 0)
	camera.transform = Transform3D(Basis(), Vector3(0.0, 0.0, _recul))


func _process(delta: float) -> void:
	if cheval != null:
		_tenir_en_selle()
	_hausse = lerpf(_hausse, selle_haute, 1.0 - exp(-6.0 * delta))
	_glisse = _glisse.lerp(Vector3.ZERO, 1.0 - exp(-9.0 * delta))
	if Casque.en_ville():
		return             # c'est la tête du joueur qui regarde
	var regard := Input.get_vector(&"regard_gauche", &"regard_droite", &"regard_haut", &"regard_bas")
	if regard.length() > 0.1:
		tourner(regard * delta * 2.6)
	if tactile and tactile.has_method("prendre_regard"):
		var glisse: Vector2 = tactile.prendre_regard()
		if not bloque:   # sinon, faire défiler le sac tournerait la caméra derrière lui
			tourner(glisse * 0.005)
	pivot.position = Vector3(_glisse.x, minf(HAUTEUR_DU_BRAS + _hausse, plafond - SOUS_LES_POUTRES) + _glisse.y, _glisse.z)
	pivot.rotation = Vector3(maxf(tangage, _plongee()), lacet, 0)
	if camera_libre:
		cam_libre.rotation = Vector3(tangage, lacet, 0)
		var e := _entree()
		var vitesse := VITESSE_LIBRE * (3.0 if Input.is_action_pressed(&"courir") else 1.0)
		var dir := cam_libre.global_basis * Vector3(e.x, 0, e.y)
		if Input.is_action_pressed(&"sauter"):
			dir.y += 1.0
		if Input.is_action_pressed(&"descendre"):
			dir.y -= 1.0
		cam_libre.global_position += dir * vitesse * delta


## Jusqu'où la caméra peut regarder d'en haut.
func _plongee() -> float:
	return -1.35 if plafond == INF or camera_libre else -asin(minf(SOUS_LES_POUTRES / bras.spring_length, 1.0))


## La caméra suit le bout du bras. Un obstacle dans son dos la rapproche vite ; la place revenue, elle recule en
## douceur, au lieu de sauter d'une distance à l'autre à chaque poteau.
func _suivre(delta: float) -> void:
	var libre := bras.get_hit_length()
	_recul = lerpf(_recul, libre, 1.0 - exp((-30.0 if libre < _recul else -3.5) * delta))
	camera.position.z = _recul


## Par-dessus l'épaule choisie dans les réglages. Coincée contre un mur (petites boutiques, ruelles), elle y glisse
## toute seule, du côté où il y a de la place, pour que le dos du roi ne bouche pas toute la vue.
func _degager_vue(delta: float) -> void:
	_suivre(delta)
	var longueur := bras.get_hit_length()
	var choisie := int(Qualite.camera["epaule"])
	var voulu := 0.0
	if not passager:
		if choisie != 0 or a_l_etroit:
			voulu = 0.5 if not a_l_etroit else 0.62
			if longueur >= bras.spring_length - 0.1 and choisie != 0:
				_epaule = float(choisie)
		if longueur < bras.spring_length - 0.1:
			voulu = maxf(voulu * clampf(longueur / 2.2, 0.0, 1.0), 0.7 * clampf(1.0 - longueur / 2.2, 0.0, 1.0))
	if voulu > 0.02:
		var ici := _place_sur_le_cote(_epaule, voulu)
		var autre := _place_sur_le_cote(-_epaule, voulu)
		if ici < voulu * 0.6 and autre > ici + 0.1:
			_epaule = -_epaule
			ici = autre
		voulu = ici * _epaule
	camera.h_offset = lerpf(camera.h_offset, voulu, 1.0 - exp(-8.0 * delta))


func _place_sur_le_cote(sens: float, voulu: float) -> float:
	var depart := camera.global_position
	var marge := 0.25
	var rayon := PhysicsRayQueryParameters3D.create(depart, depart + camera.global_basis.x * sens * (voulu + marge), 1, [get_rid()])
	var touche := get_world_3d().direct_space_state.intersect_ray(rayon)
	return voulu if touche.is_empty() else maxf(depart.distance_to(touche["position"]) - marge, 0.0)


func _physics_process(delta: float) -> void:
	var casque := Casque.en_ville()
	if not casque:
		_degager_vue(delta)
	if passager:
		return
	if assis:
		# On reste assis tant qu'on ne touche ni aux directions ni au saut.
		var veut_bouger := not bloque and (_entree().length() > 0.3 or Input.is_action_just_pressed(&"sauter"))
		if tactile and tactile.has_method("prendre_saut") and tactile.prendre_saut():
			veut_bouger = not bloque
		if not veut_bouger:
			return
		se_lever()
	if cheval != null:
		_chevaucher(delta, casque)
		return
	if escalade.avancer(delta):
		return
	if not is_on_floor():
		velocity.y -= gravite * delta
	if camera_libre:
		velocity.x = 0
		velocity.z = 0
		move_and_slide()
		return
	_fige = maxf(_fige - delta, 0.0)
	var e := Vector2.ZERO if bloque or ancre or _fige > 0.0 else _entree()
	var courir: bool = Input.is_action_pressed(&"courir") or (tactile != null and tactile.has_method("direction") and tactile.direction().length() > 0.95)
	var vitesse := (VITESSE_COURSE if courir and not essouffle else VITESSE_MARCHE) * fardeau * (Casque.ALLURE if casque else 1.0)
	var dir := Basis(Vector3.UP, lacet) * Vector3(e.x, 0, e.y)
	if dir.length() > 1.0:
		dir = dir.normalized()
	var elan := dir * vitesse
	mene = false
	if meneur:
		dir = meneur.retenir(dir)
		elan = dir * vitesse
		if dir == Vector3.ZERO and not (bloque or ancre or _fige > 0.0):
			elan = meneur.mener(delta)
			dir = elan / VITESSE_MARCHE
			mene = meneur.porte
	voulu = dir
	velocity.x = move_toward(velocity.x, elan.x, 40.0 * delta)
	velocity.z = move_toward(velocity.z, elan.z, 40.0 * delta)
	# Devant un mur, « Sauter » s'y accroche ; en l'air aussi, si l'on y revient. Ailleurs, il saute.
	if saut_demande() and not (fardeau >= 1.0 and meneur == null and escalade.saisir()) and escalade.pose():
		velocity.y = SAUT
	if escalade.actif():
		return
	if _elan == Vector3.ZERO:
		move_and_slide()
	else:
		var marche := velocity
		velocity += _elan
		move_and_slide()
		velocity = Vector3(marche.x, velocity.y, marche.z)
		_elan = _elan.move_toward(Vector3.ZERO, 16.0 * delta)
	var vers := dir
	if dir.length() <= 0.05 and regarde != Vector3.INF:
		vers = regarde - global_position
	elif dir.length() <= 0.05 and casque and _geste <= 0.0:
		vers = Basis(Vector3.UP, lacet) * Vector3.FORWARD
	if Vector2(vers.x, vers.z).length() > 0.05:
		corps_visuel.rotation.y = lerp_angle(corps_visuel.rotation.y, atan2(-vers.x, -vers.z), minf(12.0 * delta, 1.0))
	# Un geste (boire, regarder autour de soi) se joue jusqu'au bout, sauf si l'on repart.
	var allure := Vector2(velocity.x, velocity.z).length()
	if _geste > 0.0 and allure < 0.5:
		if not _tenu:
			_geste -= delta
	else:
		_geste = 0.0
		_tenu = false
		if posture != "" and allure < 0.35 and is_on_floor():
			Perso.tenir(corps_visuel, posture, 0.15)
		else:
			_marcher_ou_voler(allure, delta)
	# Filet de sécurité : si on passe sous le sol, on remonte.
	if global_position.y < Relief.hauteur(global_position.x, global_position.z) - 3.0:
		global_position = Relief.au_sol(global_position, 0.5)
		velocity = Vector3.ZERO


var _vol := 0.0
var _moulinait := false
var _ombre: Node3D


## Les pieds au sol, il marche ou court ; en l'air, il saute ; et si la chute dure, il fait des moulinets.
func _marcher_ou_voler(allure: float, delta: float) -> void:
	_vol = 0.0 if escalade.pose() else _vol + delta
	if _ombre:                                  # peinte au sol (Quest, qualité Basse) : pas sous un roi qui saute
		_ombre.visible = _vol < 0.08
	if _vol < 0.12:
		if _moulinait and _vol == 0.0:
			_moulinait = false
			Chronique.noter("chutes")
		Perso.animer(corps_visuel, allure)
	else:
		_moulinait = _moulinait or velocity.y < -9.0
		Perso.tenir(corps_visuel, "moulinets" if velocity.y < -9.0 else "en_l_air", 0.15)


# --- À cheval -----------------------------------------------------------------------------------------------------------

## Saute en selle : le cheval (un modèle de cheval.gd) passe sous lui et le porte. `harnais` : « pas », « trot », « galop »
## (m/s), « saut » et « taille ». Faux s'il ne peut pas : déjà monté, assis, passager.
func monter(modele: Node3D, harnais: Dictionary) -> bool:
	if cheval != null or modele == null or passager or assis or camera_libre:
		return false
	escalade.lacher()
	lacher()
	if _hanches == Vector3.INF:
		_echelle = corps_visuel.scale
		_hanches = Vector3(0.0, 0.97, 0.0)
		for s: Skeleton3D in corps_visuel.find_children("*", "Skeleton3D", true, false):
			for i in s.get_bone_count():
				if s.get_bone_name(i).ends_with("Hips"):
					_hanches = corps_visuel.global_transform.affine_inverse() * (s.global_transform * s.get_bone_global_rest(i).origin)
					break
			break
	_d_ou = corps_visuel.global_transform
	var place := modele.global_position
	_cap = modele.global_rotation.y
	var taille := modele.scale
	if modele.get_parent():
		modele.get_parent().remove_child(modele)
	add_child(modele)
	modele.transform = Transform3D(Basis(Vector3.UP, _cap) * Basis.from_scale(taille), Vector3.ZERO)
	# L'animation du cheval se joue avant qu'on y pose le roi : il ne traîne pas d'une image derrière sa selle.
	var anim := Cheval.lecteur(modele)
	if anim:
		anim.process_priority = process_priority - 10
	_glisse = global_position - place
	global_position = place
	velocity = Vector3.ZERO
	cheval = modele
	_harnais = harnais
	train = 0.0
	_esquive = Vector3.ZERO
	_en_selle = 0.0
	_numero = 0.0
	_geste = 0.0
	_tenu = false
	var k := float(harnais.get("taille", 1.0))
	selle_haute = 1.5 * k + ASSISE - _hanches.y * _echelle.y
	var forme := _forme.shape as CapsuleShape3D
	forme.radius = clampf(0.58 * k, 0.42, 0.72)
	forme.height = 1.5 * k + 0.95
	_forme.position.y = forme.height * 0.5
	if _ombre:
		_ombre.visible = false
	Perso.tenir(corps_visuel, "en_l_air", 0.1)
	regler_camera()
	return true


## Met pied à terre : à gauche du cheval s'il y a la place, sinon à droite, sinon derrière. Le cheval reste où il est, rendu
## à la rue (l'écurie le reprend). Faux s'il n'y a de place nulle part, ou en plein saut ; `force` : il descend quand même ;
## `sur_place` : sans faire un pas, parce qu'on l'a déjà mis ailleurs (une porte, le poste du guet).
func demonter(force := false, sur_place := false) -> bool:
	if cheval == null or (not force and not is_on_floor()):
		return false
	var k := maxf(float(_harnais.get("taille", 1.0)), 0.85)
	var tour := Basis(Vector3.UP, _cap)
	var ou := global_position if sur_place else Vector3.INF
	for cote in [] if sur_place else [Vector3(-1.2, 0, 0.1), Vector3(1.2, 0, 0.1), Vector3(-1.2, 0, 0.95), Vector3(1.2, 0, 0.95), Vector3(0, 0, 2.1), Vector3(-1.2, 0, -0.8), Vector3(1.2, 0, -0.8)]:
		var p := _pied_a_terre(global_position + tour * (cote * k))
		if p != Vector3.INF:
			ou = p
			break
	if ou == Vector3.INF:
		if not force:
			return false
		ou = global_position
	var modele := cheval
	var ici := modele.global_transform
	cheval = null
	var anim := Cheval.lecteur(modele)
	if anim:
		anim.process_priority = 0
	remove_child(modele)
	get_parent().add_child(modele)
	modele.global_transform = ici
	var forme := _forme.shape as CapsuleShape3D
	forme.radius = 0.35
	forme.height = 1.75
	_forme.position.y = 0.875
	selle_haute = 0.0
	train = 0.0
	_glisse = global_position - ou
	global_position = ou
	velocity = Vector3.ZERO
	corps_visuel.transform = Transform3D(Basis(Vector3.UP, _cap) * Basis.from_scale(_echelle), Vector3.ZERO)
	if _ombre:
		_ombre.visible = true
	_geste = 0.0
	_tenu = false
	_fige = maxf(_fige, 0.2)
	Perso.animer(corps_visuel, 0.0)
	regler_camera()
	return true


## Le sol où poser le pied près de `p`, s'il y en a un à sa hauteur et que rien n'y gêne ; sinon Vector3.INF.
func _pied_a_terre(p: Vector3) -> Vector3:
	var espace := get_world_3d().direct_space_state
	var rayon := PhysicsRayQueryParameters3D.create(p + Vector3(0, 1.3, 0), p + Vector3(0, -1.6, 0), 1, [get_rid()])
	var sol := espace.intersect_ray(rayon)
	if sol.is_empty() or (sol["normal"] as Vector3).y < 0.7:
		return Vector3.INF
	var pied: Vector3 = sol["position"]
	var q := PhysicsShapeQueryParameters3D.new()
	var forme := CapsuleShape3D.new()
	forme.radius = 0.40
	forme.height = 1.8
	q.shape = forme
	q.transform = Transform3D(Basis(), pied + Vector3(0, 1.02, 0))
	q.collision_mask = 1
	q.exclude = [get_rid()]
	return pied + Vector3(0, 0.05, 0) if espace.intersect_shape(q, 1).is_empty() else Vector3.INF


## Le cheval joue un numéro (« cabre », « hennit ») : il ne bouge pas tant qu'il dure, et le roi tient bon.
func faire_le_beau(nom: String) -> void:
	if cheval == null:
		return
	_numero = Cheval.jouer(cheval, nom)
	_fige = maxf(_fige, _numero)
	train = 0.0


## Tourne le cheval d'un coup (une sauvegarde reprise, un essai) : `cap` comme l'angle d'un personnage.
func tourner_le_cheval(cap: float) -> void:
	_cap = cap
	if cheval != null:
		cheval.rotation.y = cap


## Pose le bassin du roi sur la selle, qui suit le dos du cheval : il se penche avec lui quand il se cabre ou qu'il saute.
func _tenir_en_selle() -> void:
	var s := Cheval.assise(cheval)
	var t := Transform3D(s.basis * Basis.from_scale(_echelle), s.origin + s.basis * (Vector3(0.0, ASSISE, 0.0) - _hanches * _echelle))
	if _en_selle < ELAN_EN_SELLE:
		var k := smoothstep(0.0, 1.0, _en_selle / ELAN_EN_SELLE)
		t = _d_ou.interpolate_with(t, k)
		t.origin.y += 0.42 * sin(PI * k)
	corps_visuel.global_transform = t


## Le cheval bute de face contre un réverbère, un banc, un arbre : il fait de lui-même un pas de côté, du côté le plus court,
## et repart. Un mur, une lice, une voiture : là, c'est au cavalier de tourner.
func _contourner(devant: Vector3) -> void:
	for k in get_slide_collision_count():
		var c := get_slide_collision(k)
		var n := c.get_normal()
		if absf(n.y) > 0.5 or n.dot(devant) > -0.6 or not (c.get_collider() is Node) or not (String((c.get_collider() as Node).name) in PETITS_OBSTACLES):
			continue
		var droite := Vector3(-devant.z, 0.0, devant.x)
		var cote := (c.get_position() - global_position).dot(droite)
		if absf(cote) > 0.03:
			_cote_d_esquive = -signf(cote)
		_esquive = droite * _cote_d_esquive * 4.0
		return


## À cheval, il va où regarde le cheval, et le cheval tourne vers où on le mène : au pas si l'on pousse à peine, au trot
## sinon, au galop en courant. « Sauter » le fait sauter : assez haut pour une lice, pas pour un mur.
func _chevaucher(delta: float, casque: bool) -> void:
	_en_selle += delta
	if not is_on_floor():
		velocity.y -= gravite * delta
	_fige = maxf(_fige - delta, 0.0)
	_numero = maxf(_numero - delta, 0.0)
	var e := Vector2.ZERO if bloque or ancre or _fige > 0.0 or camera_libre else _entree()
	var dir := Basis(Vector3.UP, lacet) * Vector3(e.x, 0, e.y)
	var force := minf(dir.length(), 1.0)
	voulu = dir
	mene = false
	var pas := float(_harnais.get("pas", 1.7))
	var trot := float(_harnais.get("trot", 5.6))
	var galop := float(_harnais.get("galop", 13.0))
	var but := 0.0
	if force > 0.12:
		var presse: bool = Input.is_action_pressed(&"courir") or (tactile != null and tactile.has_method("direction") and tactile.direction().length() > 0.95)
		but = galop if presse else (pas if force < 0.55 else trot)
		# Il tourne court à l'arrêt et large au galop, et il ralentit de lui-même pour tourner serré.
		var ecart := angle_difference(_cap, atan2(-dir.x, -dir.z))
		var souple := lerpf(3.8, 1.8, clampf(train / galop, 0.0, 1.0))
		_cap += clampf(ecart, -souple * delta, souple * delta)
		but *= clampf(1.3 - absf(ecart) / 1.5, 0.3, 1.0)
	if casque:
		but *= Casque.ALLURE
	train = move_toward(train, but, (7.5 if but > train else 12.0) * delta)
	var devant := Vector3(-sin(_cap), 0.0, -cos(_cap))
	velocity.x = devant.x * train
	velocity.z = devant.z * train
	if saut_demande() and is_on_floor():
		velocity.y = float(_harnais.get("saut", 6.2))
	if _elan == Vector3.ZERO and _esquive == Vector3.ZERO:
		move_and_slide()
	else:
		var marche := velocity
		velocity += _elan + _esquive
		move_and_slide()
		velocity = Vector3(marche.x, velocity.y, marche.z)
		_elan = _elan.move_toward(Vector3.ZERO, 16.0 * delta)
		_esquive = _esquive.move_toward(Vector3.ZERO, 14.0 * delta)
	# Contre un mur, il piétine : il ne galope pas sur place.
	var allure := Vector2(get_real_velocity().x, get_real_velocity().z).length()
	train = minf(train, allure + 0.8)
	if but > 1.0 and allure < but * 0.5:
		_contourner(devant)
	cheval.rotation.y = _cap
	_vol = 0.0 if is_on_floor() else _vol + delta
	var foulee := "repos"
	if _numero > 0.0:
		foulee = ""
	elif _vol > 0.12:
		foulee = "en_l_air"
		Cheval.tenir(cheval, foulee, 1.0, 0.12)
	elif allure < 0.3:
		Cheval.tenir(cheval, foulee, 1.0, 0.3)
	else:
		foulee = Cheval.allure(allure)
		Cheval.tenir(cheval, foulee, allure / (float(Cheval.VITESSES[foulee]) * float(_harnais.get("taille", 1.0))), 0.2)
	# Un geste (boire, frapper) se joue jusqu'au bout ; sinon il se tient en selle, penché en avant au galop et en l'air.
	if _geste > 0.0:
		if not _tenu:
			_geste -= delta
	elif _en_selle >= ELAN_EN_SELLE:
		Perso.tenir(corps_visuel, "cavalier_galop" if foulee in ["galop", "en_l_air"] else "cavalier", 0.25)
	if global_position.y < Relief.hauteur(global_position.x, global_position.z) - 3.0:
		global_position = Relief.au_sol(global_position, 0.5)
		velocity = Vector3.ZERO
