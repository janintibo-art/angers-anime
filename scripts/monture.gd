extends Node3D
## La monture du casque (Quest 3, PCVR) : la scène de départ de la version VR. Le jeu entier, menus et histoire compris, tourne dans
## une vue à part (`vue`), dont l'image se pose sur un écran flottant (ecran_flottant.gd). On regarde de deux façons :
## - en ville, on est le roi : ses yeux, ses mains, ses pas ; l'écran devient une vitre et ne porte plus que ce qui s'écrit ;
## - au spectacle, on est assis dans une petite salle (petite_salle.gd), et la grande toile montre l'image du jeu telle qu'elle est
##   sur un ordinateur : scènes filmées, petits jeux, voyages, écran-titre. Rien n'y bouge que la toile : pas de mal de mer.
## C'est la caméra du jeu qui décide : celle du roi, on est en ville ; n'importe quelle autre, on est au spectacle.

const Casque := preload("res://scripts/casque.gd")
const Ecran := preload("res://scripts/ecran_flottant.gd")
const Boutons := preload("res://scripts/boutons_casque.gd")
const Salle := preload("res://scripts/petite_salle.gd")
const Compteur := preload("res://scripts/compteur_casque.gd")
const Gantelet := preload("res://scripts/gantelet.gd")
const Garde := preload("res://scripts/garde_robe.gd")
const Qualite := preload("res://scripts/qualite.gd")
const JEU := "res://scenes/principal.tscn"
## La hauteur des yeux du roi. On la lui donne, qu'on joue debout ou assis (réglable : page « Casque » des réglages).
const YEUX := 1.62
## Les images par seconde qu'on demande au Quest.
const CADENCE := 72.0
## Assis, accroché ou en conversation, on peut se pencher d'autant, pas s'en aller.
const PENCHE := 0.45
const CRANS := [deg_to_rad(30.0), deg_to_rad(45.0)]
const TOUR_DOUX := 1.9            # radians par seconde
## Du milieu de l'écran au bas de la bulle, plus un peu d'air (radians).
const SOUS_LA_BULLE := 0.36
## Devant un étal, la feuille des prix est dans la moitié droite de l'écran : on l'écarte d'autant, et l'on voit encore le marchand.
const A_DROITE_DU_MARCHAND := -0.24
## Le temps de fermer les yeux, puis de les rouvrir.
const CLIN := 0.13
const REVEIL := 0.32

var vue: SubViewport
var principal: Node3D
var support: XROrigin3D
var tete: XRCamera3D
var mains: Array[XRController3D] = []         # la gauche, la droite : là où on les tient
var visees: Array[XRController3D] = []        # et là où elles pointent
var gantelets: Array[Gantelet] = []
var ecran: Ecran
var salle: Salle
var _compteur: Compteur
var boutons: Boutons
var en_ville := false
## Un casque sans ordinateur : on ménage sa carte graphique.
var leger := RenderingServer.get_current_rendering_method() != "forward_plus"
## Qui parle au roi : l'écran se tient entre eux deux.
var interlocuteur := Vector3.INF

var _monde_salle: World3D
var _monde_ville: World3D
var _voile: MeshInstance3D
var _mat_voile: ShaderMaterial
var _noir := 1.0                  # les yeux fermés, de 0 à 1
var _ferme := true
var _change := false              # on passe d'un endroit à l'autre
var _desaccord := 0
var _cap := 0.0                   # l'orientation du casque dans la ville
var _lacet := 0.0                 # le dernier cap donné au roi
var _ancre := Vector2.ZERO        # l'endroit de la pièce qui se trouve à la verticale du roi
var _hausse := 0.0
var _taille := 0.0                # la hauteur des yeux du joueur, la dernière fois qu'on l'a mesurée
var _avant := Vector3.ZERO        # le roi au pas de physique d'avant, et au dernier
var _apres := Vector3.ZERO
var _sol := NAN                   # la hauteur de ses pieds, marches adoucies
var _serre := 0.0                 # les œillères
var _libre := Ecran.DISTANCE
var _assis := false
var _pose_photo := false
var _dort := false                # le menu du casque est ouvert, ou il est posé sur la table
var _arrete := false
var _depuis_habits := 0.0
var _attaches := []               # ce qui s'accroche à ses mains : [la gauche ou la droite, l'attache]
var _reflets := {}                # ce qu'il tient -> sa copie dans la main du joueur
var _image := 0


func _ready() -> void:
	Casque.porte = self
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = -50                # la tête d'abord, le jeu ensuite
	process_physics_priority = 50         # le roi a marché, on le suit
	_monde_salle = get_viewport().find_world_3d()
	_monde_salle.environment = Salle.air()
	_monde_ville = World3D.new()
	_batir()
	_reveiller_le_casque()
	_basculer(false)
	jouer()


func _exit_tree() -> void:
	if Casque.porte == self:
		Casque.porte = null
	get_viewport().use_xr = false
	get_viewport().world_3d = _monde_salle


func _batir() -> void:
	support = XROrigin3D.new()
	support.name = "Support"
	add_child(support)
	tete = XRCamera3D.new()
	tete.name = "Tete"
	# Assez loin des yeux pour que les lointains ne scintillent pas, assez près pour voir ses mains.
	tete.near = 0.08
	tete.far = Casque.LOIN
	support.add_child(tete)
	tete.make_current()
	for k in 2:
		var cote := [&"left_hand", &"right_hand"][k] as StringName
		mains.append(_manette(cote, &"grip"))
		visees.append(_manette(cote, &"aim"))
		var g := Gantelet.new()
		g.name = "Gantelet"
		mains[k].add_child(g)
		g.preparer(k == 0)
		gantelets.append(g)
	salle = Salle.new()
	salle.name = "PetiteSalle"
	add_child(salle)
	vue = SubViewport.new()
	vue.name = "Vue"
	# L'image du jeu : ses mesures habituelles, dessinées plus finement pour rester nettes de près.
	vue.size = Vector2i(1920, 1080)       # le décor, lui, y est plus léger dans le Quest (Casque.part_du_decor)
	vue.size_2d_override = Vector2i(Ecran.NORMALES)
	vue.size_2d_override_stretch = true
	vue.gui_embed_subwindows = true
	vue.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vue.world_3d = _monde_ville
	vue.process_mode = Node.PROCESS_MODE_PAUSABLE      # la pause arrête le jeu, jamais la tête
	add_child(vue)
	ecran = Ecran.new()
	ecran.name = "Ecran"
	add_child(ecran)
	ecran.preparer(vue, tete)
	_compteur = Compteur.new()
	_compteur.name = "Compteur"
	vue.add_child(_compteur)
	regler_l_ecran()
	boutons = Boutons.new()
	boutons.name = "Boutons"
	boutons.monture = self
	add_child(boutons)
	_voile = MeshInstance3D.new()
	var carre := QuadMesh.new()
	carre.size = Vector2(3.0, 3.0)
	_voile.mesh = carre
	_mat_voile = ShaderMaterial.new()
	_mat_voile.shader = preload("res://shaders/voile_casque.gdshader")
	_mat_voile.render_priority = 90       # par-dessus la ville, sous l'écran
	_voile.material_override = _mat_voile
	_voile.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_voile.extra_cull_margin = 4.0
	_voile.position.z = -0.24
	tete.add_child(_voile)


func _manette(cote: StringName, prise_en_main: StringName) -> XRController3D:
	var c := XRController3D.new()
	c.name = String(prise_en_main).capitalize() + ("G" if cote == &"left_hand" else "D")
	c.tracker = cote
	c.pose = prise_en_main
	support.add_child(c)
	return c


# --- Le casque ---------------------------------------------------------------------------------------

func _reveiller_le_casque() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	get_viewport().use_xr = true
	var xr := XRServer.primary_interface as OpenXRInterface
	if xr == null:
		return
	xr.session_begun.connect(_au_rythme)
	xr.session_focussed.connect(_revenir)
	xr.session_visible.connect(_s_eloigner)
	xr.session_stopping.connect(_s_eloigner)
	xr.pose_recentered.connect(recentrer)
	_au_rythme()


## Le roi avance au rythme des images du casque : 60 pas par seconde sous 72 images, et la rue tressaute.
func _au_rythme() -> void:
	var xr := XRServer.primary_interface as OpenXRInterface
	var hz := roundi(xr.display_refresh_rate)
	if leger:
		# Le Quest à 72 images par seconde, et ses deux processeurs éveillés : mieux vaut 72 images tenues que 90 manquées.
		if CADENCE in xr.get_available_display_refresh_rates():
			xr.display_refresh_rate = CADENCE
			hz = roundi(CADENCE)
		xr.set_cpu_level(OpenXRInterface.PERF_SETTINGS_LEVEL_SUSTAINED_HIGH)
		xr.set_gpu_level(OpenXRInterface.PERF_SETTINGS_LEVEL_SUSTAINED_HIGH)
	Engine.physics_ticks_per_second = hz if hz >= 60 else 90


## Dans la petite salle, tout se dessine finement, bords compris. En ville, le Quest peut alléger le coin de l'œil.
func _regler_les_bords() -> void:
	var xr := XRServer.primary_interface as OpenXRInterface
	if xr and leger:
		xr.foveation_dynamic = en_ville
		xr.foveation_level = 3 if en_ville else 0


## Les choix « Écran très net » et « Compteur d'images » de la page des réglages.
func regler_l_ecran() -> void:
	ecran.confier_au_casque(bool(Qualite.casque["net"]))
	_compteur.visible = bool(Qualite.casque["compteur"])


## Le secours : si l'écran confié au casque ne se voit pas, il revient dans le décor (ou l'inverse).
func changer_d_ecran() -> void:
	if ecran.couche_possible():
		Qualite.casque["net"] = not Qualite.casque["net"]
		Qualite.enregistrer()
		regler_l_ecran()
		for k in 2:
			vibrer(k, 0.6, 0.15)


## Le menu du casque passe devant le jeu, ou on enlève le casque : tout s'arrête, et la partie est enregistrée.
func _s_eloigner() -> void:
	if _dort:
		return
	_dort = true
	boutons.tout_lacher()
	if principal:
		principal.sauver()
	_arrete = get_tree().paused
	get_tree().paused = true


func _revenir() -> void:
	if _dort:
		_dort = false
		get_tree().paused = _arrete
	if absf(tete.position.y - _taille) > 0.30:      # il vient de le mettre, ou de s'asseoir
		recentrer()


## Le devant du joueur redevient le devant du roi, et ses yeux reprennent leur hauteur.
func recentrer() -> void:
	_mesurer()
	ecran.ramener_devant()
	if not en_ville:
		_s_asseoir()


func _mesurer() -> void:
	_taille = tete.position.y
	# Sans sol connu du casque, sa hauteur ne veut rien dire : on lui donne celle du roi.
	_hausse = YEUX - _taille if int(Qualite.casque["hauteur"]) == 0 or _taille < 0.5 else 0.0


## Le casque sait-il déjà où est la tête ?
func _suivie() -> bool:
	var t := XRServer.get_tracker(&"head") as XRPositionalTracker
	var p := t.get_pose(&"default") if t else null
	return p != null and p.has_tracking_data


func vibrer(main: int, force: float, duree: float) -> void:
	mains[main].trigger_haptic_pulse(&"haptic", 0.0, clampf(force, 0.0, 1.0), duree, 0.0)


# --- Le jeu ------------------------------------------------------------------------------------------

## Le creux de la main du joueur, dans la ville (0 la gauche, 1 la droite).
func paume(main: int) -> Vector3:
	return gantelets[main].dans_la_paume().global_position


## Vrai quand c'est le jeu, et non un essai, qui a mis le casque.
func en_vrai() -> bool:
	return get_tree().current_scene == self


func jouer() -> void:
	principal = (load(JEU) as PackedScene).instantiate()
	vue.add_child(principal)
	_ferme = false


## La ville se rebâtit (principal.gd) : on attend dans la petite salle.
func rebatir() -> void:
	_change = true
	_ferme = true
	while _noir < 1.0:
		await get_tree().process_frame
	_basculer(false)
	var ancien := principal
	principal = null
	_reflets.clear()
	ancien.queue_free()
	await ancien.tree_exited
	await get_tree().process_frame
	_change = false
	jouer()


func _roi() -> CharacterBody3D:
	return principal.get_node_or_null("Joueur") as CharacterBody3D if principal else null


## Un menu, une parole, une scène : ce n'est pas le moment de marcher, c'est celui de pointer.
func prise() -> bool:
	return not en_ville or get_tree().paused or principal == null or principal.get_node_or_null("Interieurs") == null or principal.occupe()


func _ville_voulue() -> bool:
	var j := _roi()
	return j != null and principal.en_partie() and vue.get_camera_3d() == j.camera and not j.passager


func _basculer(ville: bool) -> void:
	en_ville = ville
	var yeux := get_viewport()
	salle.visible = not ville
	_regler_les_bords()
	yeux.world_3d = _monde_ville if ville else _monde_salle
	yeux.audio_listener_enable_3d = ville
	vue.audio_listener_enable_3d = not ville      # au spectacle, on entend ce qu'entend la caméra
	vue.disable_3d = ville or (principal != null and principal.has_node("Veille"))     # la veille laisse la machine se reposer
	vue.transparent_bg = ville
	_pose_photo = false
	ecran.cache = false
	tete.cull_mask = 0xFFFFF & ~Casque.COUCHE_DU_ROI if ville else 0xFFFFF
	ecran.reparent(support if ville else self as Node3D, false)
	_serre = 0.0
	if ville:
		var j := _roi()
		_cap = j.lacet - _cap_de_la_tete()
		_lacet = j.lacet
		_ancre = Vector2(tete.position.x, tete.position.z)
		_avant = j.global_position
		_apres = _avant
		_sol = NAN
		if absf(tete.position.y - _taille) > 0.30:       # assis pendant le voyage, debout à l'arrivée
			_mesurer()
		ecran.suspendre()
		_habiller(j)
		_placer_le_support(j, 0.0)
	else:
		vue.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		if _roi():
			_roi().rendre_la_camera()
		ecran.tendre(Salle.TOILE, Salle.LARGEUR)
		_s_asseoir()


## La toile est droit devant, où qu'on regardait en s'asseyant.
func _s_asseoir() -> void:
	var cap := -_cap_de_la_tete()
	var h := tete.position
	support.transform = Transform3D(Basis(Vector3.UP, cap), Salle.SIEGE - Basis(Vector3.UP, cap) * Vector3(h.x, 0.0, h.z) - Vector3(0.0, h.y, 0.0))


func _cap_de_la_tete() -> float:
	return ecran._cap_de_la_tete()


# --- À chaque image ------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if _taille == 0.0 and _suivie():
		recentrer()
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE      # la main du joueur est la souris ; celle du PC reste libre
	if not _change:
		_desaccord = _desaccord + 1 if _ville_voulue() != en_ville else 0
		if _desaccord > 2:
			_desaccord = 0
			_changer_de_place()
	var j := _roi()
	if en_ville and j:
		_marcher(j, delta)
	_regler_les_yeux(j, delta)
	_image += 1
	if leger and en_ville and not _pose_photo:       # les jauges peuvent attendre une image sur deux
		vue.render_target_update_mode = SubViewport.UPDATE_ONCE if _image % 2 == 0 or prise() else SubViewport.UPDATE_DISABLED
	for k in 2:
		gantelets[k].fermer(mains[k].get_float(&"trigger"), mains[k].get_float(&"grip"))
	boutons.lire(delta)


func _changer_de_place() -> void:
	_change = true
	_ferme = true
	while _noir < 1.0 and _rideau() < 0.98:
		await get_tree().process_frame
	_noir = 1.0
	if principal and _ville_voulue() != en_ville:
		_basculer(not en_ville)
	for k in 2:
		await get_tree().process_frame
	_ferme = false
	_change = false


## Un battement de paupières : l'œil supporte de changer de place, pas de le voir.
func cligner() -> void:
	_noir = 1.0


## Les rideaux du jeu (portes, sommeil, voyage) : ils ferment les yeux, pas seulement l'écran.
func _rideau() -> float:
	var a := 0.0
	for r: CanvasItem in get_tree().get_nodes_in_group("rideaux"):
		if r.is_visible_in_tree():
			a = maxf(a, r.modulate.a * (r.color.a if r is ColorRect else 1.0))
	return a


func _regler_les_yeux(j: CharacterBody3D, delta: float) -> void:
	_noir = move_toward(_noir, 1.0 if _ferme else 0.0, delta / (CLIN if _ferme else REVEIL))
	var noir := maxf(_noir, _rideau()) if en_ville else _noir
	var vite := 0.0
	if en_ville and j and int(Qualite.casque["oeilleres"]) > 0 and not get_tree().paused:
		var allure: float = maxf(Vector2(j.velocity.x, j.velocity.z).length() - 1.0, absf(j.velocity.y) - 2.0)
		vite = clampf(allure / 5.5, 0.0, 1.0) * [0.0, 0.62, 1.0][int(Qualite.casque["oeilleres"])]
		if j.grimpe:
			vite = maxf(vite, 0.55)
	_serre = lerpf(_serre, vite, 1.0 - exp(-7.0 * delta))
	_voile.visible = noir > 0.004 or _serre > 0.01
	_mat_voile.set_shader_parameter("noir", smoothstep(0.0, 1.0, noir))
	_mat_voile.set_shader_parameter("oeilleres", _serre)
	ecran.opacite = 1.0 - _noir if _change or not en_ville else 1.0
	if en_ville:
		var large := Ecran.OUVERTURE
		var h: Node3D = principal.histoire if principal else null
		var etal: bool = h != null and h.pret and h.survie.ouvert and h.survie.boutique != ""
		if etal:
			large = Ecran.ETAL
		elif get_tree().paused or (h != null and h.pret and (h.survie.ouvert or h.epreuve.ouverte or h.orgue.occupe() or h.ligne_z.occupe() or h.piquet.occupe())):
			large = Ecran.LECTURE             # un livre, des réglages, une épreuve : on les approche des yeux
		ecran.suivre(delta, prise(), _libre, _pencher_l_ecran(), A_DROITE_DU_MARCHAND if etal else 0.0, large)


## L'écran se tient un peu sous le regard. Mais un pigeon ou un rat parle du ras du sol : la bulle se tient alors au-dessus de sa
## tête, pour qu'on les voie tous les deux.
func _pencher_l_ecran() -> float:
	if interlocuteur == Vector3.INF:
		return 0.10 if prise() else 0.06
	var d := interlocuteur - tete.global_position
	var hauteur := atan2(d.y, Vector2(d.x, d.z).length())
	return 0.10 if hauteur > -0.26 else clampf(-hauteur - SOUS_LA_BULLE, -0.10, 0.45)


# --- Être le roi -----------------------------------------------------------------------------------------

func _placer_le_support(j: CharacterBody3D, delta: float) -> void:
	var ici := _avant.lerp(_apres, Engine.get_physics_interpolation_fraction())
	var pieds: float = ici.y + (j.selle_haute if j.cheval != null else j.corps_visuel.position.y)       # assis, il descend ; en selle, il monte
	_sol = pieds if is_nan(_sol) or absf(pieds - _sol) > 0.7 else lerpf(_sol, pieds, 1.0 - exp(-14.0 * delta))
	var tour := Basis(Vector3.UP, _cap)
	support.global_transform = Transform3D(tour, Vector3(ici.x, _sol + _hausse, ici.z) - tour * Vector3(_ancre.x, 0.0, _ancre.y))


## Le casque se tient où se tient le roi ; le roi regarde où regarde le joueur.
func _marcher(j: CharacterBody3D, delta: float) -> void:
	var tourne := angle_difference(_lacet, j.lacet)
	if absf(tourne) > 0.02:                      # une porte, une scène : quelqu'un l'a tourné
		_tourner(tourne)
	if j.assis != _assis:
		_assis = j.assis
		if _assis:
			_tourner(angle_difference(_cap + _cap_de_la_tete(), j.corps_visuel.rotation.y))
	_placer_le_support(j, delta)
	_lacet = _cap + _cap_de_la_tete()
	if not _pose_photo:
		j.porter_le_casque(tete.global_transform.orthonormalized(), _lacet)
	_depuis_habits += delta
	if _depuis_habits > 0.8:                     # un chapeau neuf, un étui : eux non plus, il ne les voit pas de l'intérieur
		_habiller(j)
	_tenir()


func _tourner(angle: float) -> void:
	_cap = wrapf(_cap + angle, -PI, PI)
	if absf(angle) > 0.35:
		cligner()


## Le stick droit. `x` : de -1 à 1 ; `neuf` : il vient d'être poussé.
func tourner_au_stick(x: float, neuf: bool, delta: float) -> void:
	var facon := int(Qualite.casque["tourner"])
	if facon < CRANS.size():
		if neuf:
			_cap = wrapf(_cap - CRANS[facon] * signf(x), -PI, PI)
			_lacet = wrapf(_lacet - CRANS[facon] * signf(x), -PI, PI)
	else:
		var pas := -signf(x) * TOUR_DOUX * smoothstep(0.25, 1.0, absf(x)) * delta
		_cap = wrapf(_cap + pas, -PI, PI)
		_lacet = wrapf(_lacet + pas, -PI, PI)
	var j := _roi()
	if j:
		j.lacet = _lacet


## Quelqu'un parle au roi : si c'est dans son dos, on le retourne, les yeux fermés le temps d'un battement. L'écran se met entre eux.
func faire_face(p: Vector3) -> void:
	interlocuteur = p
	var d := p - tete.global_position
	var angle := angle_difference(_cap + _cap_de_la_tete(), atan2(-d.x, -d.z))
	if absf(angle) > 0.50:
		_tourner(angle)
		angle = 0.0
	ecran.se_tourner(_cap_de_la_tete() + angle)


func _physics_process(_delta: float) -> void:
	var j := _roi()
	if not en_ville or j == null:
		return
	_avant = _apres
	var h := Vector2(tete.position.x, tete.position.z)
	if not (get_tree().paused or j.bloque or j.assis or j.grimpe or j.passager):
		# Un pas dans la pièce est un pas dans la rue. Contre un mur, c'est la rue qui recule : la tête reste dehors.
		var pas := Basis(Vector3.UP, _cap) * Vector3(h.x - _ancre.x, 0.0, h.y - _ancre.y)
		if pas.length() > 0.012:
			var la := j.global_position
			j.move_and_collide(pas)
			_avant += j.global_position - la
			_ancre = h
	elif h.distance_to(_ancre) > PENCHE:
		_ancre = h - (h - _ancre).normalized() * PENCHE
	_apres = j.global_position
	if _apres.distance_to(_avant) > 2.5:
		_avant = _apres
		cligner()
	_mesurer_la_place()


## Jusqu'où l'écran peut se tenir : pas dans un mur, ni derrière celui qui parle.
func _mesurer_la_place() -> void:
	_libre = Ecran.DISTANCE
	var ici := tete.global_position
	var vers := -ecran.global_basis.z
	var q := PhysicsRayQueryParameters3D.create(ici, ici + vers * (Ecran.DISTANCE + 0.3), 1)
	var t := _monde_ville.direct_space_state.intersect_ray(q)
	if not t.is_empty():
		_libre = ici.distance_to(t["position"]) - 0.12
	if interlocuteur != Vector3.INF:
		if principal.histoire and principal.histoire.dialogue.ouvert:
			_libre = minf(_libre, Vector2(interlocuteur.x - ici.x, interlocuteur.z - ici.z).length() - 0.42)
		else:
			interlocuteur = Vector3.INF


## Son corps ne se dessine pas pour ses propres yeux, mais garde son ombre. Et l'écran suit les couleurs de l'heure.
func _habiller(j: CharacterBody3D) -> void:
	_depuis_habits = 0.0
	var air: Environment = principal.env
	ecran.corriger(Vector2(air.adjustment_saturation, air.adjustment_contrast) if air.adjustment_enabled else Vector2.ONE)
	for n: VisualInstance3D in j.corps_visuel.find_children("*", "VisualInstance3D", true, false):
		if n.layers == 1:
			n.layers = Casque.COUCHE_DU_ROI
	var pied := j.corps_visuel.get_node_or_null("OmbreContact") as VisualInstance3D
	if pied:
		pied.layers = 1
	_attaches.clear()
	for a: BoneAttachment3D in j.corps_visuel.find_children("*", "BoneAttachment3D", true, false):
		if a.bone_name.ends_with("LeftHand") or a.bone_name.ends_with("RightHand"):
			_attaches.append([0 if a.bone_name.ends_with("LeftHand") else 1, a])


## Ce que le roi a dans les mains (sa lame, sa lanterne) passe dans celles du joueur.
func _tenir() -> void:
	for source in _reflets.keys():
		if not is_instance_valid(source) or not (source as Node3D).is_visible_in_tree():
			(_reflets[source] as Node3D).queue_free()
			_reflets.erase(source)
	for paire in _attaches:
		if not is_instance_valid(paire[1]) or not (paire[1] as Node3D).is_visible_in_tree():
			continue
		var a: BoneAttachment3D = paire[1]
		var creux := gantelets[paire[0]].dans_la_paume()
		for mi: MeshInstance3D in a.find_children("*", "MeshInstance3D", true, false):
			if mi.mesh == null or not mi.is_visible_in_tree():
				continue
			if not _reflets.has(mi):
				var copie := MeshInstance3D.new()
				copie.mesh = mi.mesh
				copie.material_override = mi.material_override
				for s in mi.get_surface_override_material_count():
					copie.set_surface_override_material(s, mi.get_surface_override_material(s))
				creux.add_child(copie)
				_reflets[mi] = copie
			var c := _reflets[mi] as MeshInstance3D
			c.mesh = mi.mesh
			var pendu := _pendu(mi, a)
			if pendu:            # une lanterne, un cabas : la main tourne, eux pendent
				c.global_transform = Transform3D(Basis(Vector3.UP, _lacet), creux.global_position) * pendu.global_transform.affine_inverse() * mi.global_transform
			else:                # à sa taille à lui : le roi n'est pas tout à fait à l'échelle de son squelette
				c.transform = a.global_transform.orthonormalized().affine_inverse() * mi.global_transform


func _pendu(n: Node, jusqu_a: Node) -> Node3D:
	while n != jusqu_a:
		if n is Garde.Pendu:
			return n
		n = n.get_parent()
	return null


# --- Les photos --------------------------------------------------------------------------------------------

## Le temps d'une image, la vue du jeu dessine la ville comme sur un ordinateur : elle servira de vignette au règne.
func poser_pour_la_photo(oui: bool) -> void:
	if not en_ville:
		return
	_pose_photo = oui
	ecran.cache = oui
	vue.disable_3d = not oui
	vue.transparent_bg = not oui
	vue.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if oui:
		_roi().rendre_la_camera()


## Ce qui se passe hors de l'écran du jeu (clavier du PC, vraies manettes) y entre par ici.
func _input(event: InputEvent) -> void:
	if event is InputEventMouse or event is InputEventScreenTouch or event is InputEventScreenDrag:
		return
	vue.push_input(event)
	get_viewport().set_input_as_handled()
