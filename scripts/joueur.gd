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
	bras.spring_length = float(Qualite.camera["distance"])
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
	if assis or passager or camera_libre:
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
	if Casque.en_ville():
		return             # c'est la tête du joueur qui regarde
	var regard := Input.get_vector(&"regard_gauche", &"regard_droite", &"regard_haut", &"regard_bas")
	if regard.length() > 0.1:
		tourner(regard * delta * 2.6)
	if tactile and tactile.has_method("prendre_regard"):
		var glisse: Vector2 = tactile.prendre_regard()
		if not bloque:   # sinon, faire défiler le sac tournerait la caméra derrière lui
			tourner(glisse * 0.005)
	pivot.position.y = minf(HAUTEUR_DU_BRAS, plafond - SOUS_LES_POUTRES)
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
