extends XRInterfaceExtension
## Un casque de papier, pour essayer la version VR sans matériel : deux yeux, une tête et deux manettes que l'essai déplace et presse
## lui-même. Le jeu le prend pour un vrai. Voir test_casque.gd.

## La taille d'un oeil : petite, pour les machines sans carte graphique.
static var oeil := Vector2i(520, 560)
const ECART := 0.063
const COTES := [&"left_hand", &"right_hand"]

var tete := Transform3D(Basis(), Vector3(0, 1.70, 0))
## Les deux manettes, telles qu'on les tient ; elles pointent dans la direction de `visees`.
var mains: Array[Transform3D] = [Transform3D(Basis(), Vector3(-0.22, 1.15, -0.32)), Transform3D(Basis(), Vector3(0.22, 1.15, -0.32))]
var visees: Array[Transform3D] = []
var elans: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var secousses := [0, 0]
var _suivi_tete: XRPositionalTracker
var _manettes: Array[XRControllerTracker] = []
var _pret := false


## Le met en place, et en fait le casque du jeu.
static func mettre() -> XRInterface:
	var c: XRInterface = load("res://tests/faux_casque.gd").new()
	XRServer.add_interface(c)
	c.initialize()
	load("res://scripts/casque.gd").marque = "Casque de papier"
	return c


func _get_name() -> StringName:
	return &"Casque de papier"


func _get_capabilities() -> int:
	return XRInterface.XR_STEREO


func _is_initialized() -> bool:
	return _pret


func _initialize() -> bool:
	visees = mains.duplicate()
	_suivi_tete = XRPositionalTracker.new()
	_suivi_tete.type = XRServer.TRACKER_HEAD
	_suivi_tete.name = &"head"
	XRServer.add_tracker(_suivi_tete)
	for k in 2:
		var m := XRControllerTracker.new()
		m.name = COTES[k]
		m.hand = XRPositionalTracker.TRACKER_HAND_LEFT if k == 0 else XRPositionalTracker.TRACKER_HAND_RIGHT
		XRServer.add_tracker(m)
		_manettes.append(m)
	XRServer.primary_interface = self
	_pret = true
	_process()
	return true


func _uninitialize() -> void:
	_pret = false


func _get_system_info() -> Dictionary:
	return {"XRRuntimeName": "Casque de papier"}


func _supports_play_area_mode(mode: int) -> bool:
	return mode == XRInterface.XR_PLAY_AREA_STAGE


func _get_play_area_mode() -> int:
	return XRInterface.XR_PLAY_AREA_STAGE


func _get_render_target_size() -> Vector2:
	return Vector2(oeil)


func _get_view_count() -> int:
	return 2


func _get_tracking_status() -> int:
	return XRInterface.XR_NORMAL_TRACKING


func _get_camera_transform() -> Transform3D:
	return XRServer.get_reference_frame() * tete


func _get_camera_offsets(nom: StringName) -> Array[Transform3D]:
	var r: Array[Transform3D] = []
	if nom == &"head":
		r.append(Transform3D(Basis(), Vector3(-ECART * 0.5, 0, 0)))
		r.append(Transform3D(Basis(), Vector3(ECART * 0.5, 0, 0)))
	return r


## Le champ d'un Quest 3, à peu près : 52 degrés vers la tempe, 42 vers le nez, 47 en haut et en bas.
func _get_camera_projections(nom: StringName, _aspect: float, pres: float, loin: float) -> Array[Projection]:
	var r: Array[Projection] = []
	if nom == &"head":
		var tempe := pres * tan(deg_to_rad(52.0))
		var nez := pres * tan(deg_to_rad(42.0))
		var haut := pres * tan(deg_to_rad(47.0))
		r.append(Projection.create_frustum(-tempe, nez, -haut, haut, pres, loin))
		r.append(Projection.create_frustum(-nez, tempe, -haut, haut, pres, loin))
	return r


func _process() -> void:
	_suivi_tete.set_pose(&"default", tete, Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH)
	for k in 2:
		_manettes[k].set_pose(&"grip", mains[k], elans[k], Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH)
		_manettes[k].set_pose(&"aim", visees[k], Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH)


func _trigger_haptic_pulse(_action: String, manette: StringName, _hz: float, _force: float, _duree: float, _delai: float) -> void:
	secousses[COTES.find(manette)] += 1


func _pre_draw_viewport(_cible: RID) -> bool:
	return true


## Les deux yeux côte à côte dans la fenêtre.
func _post_draw_viewport(cible: RID, ecran: Rect2) -> void:
	if ecran.size.x < 2.0:
		return
	var moitie := Vector2i(int(ecran.size.x) / 2, int(ecran.size.y))
	for k in 2:
		add_blit(cible, Rect2(0, 0, 1, 1), Rect2i(Vector2i(moitie.x * k, 0), moitie), true, k, false, Vector2(), 0.0, 0.0, 1.0, 1.0)


# --- Ce que fait le joueur --------------------------------------------------------------------------------

## Tient ou lâche un bouton : trigger, grip, ax_button, by_button, menu_button, primary_click ; ou pousse un stick (primary).
func presser(main: int, nom: StringName, valeur: Variant) -> void:
	_manettes[main].set_input(nom, valeur)


## Tourne la tête vers un point du repère du casque.
func regarder(cap: float, haut := 0.0) -> void:
	tete.basis = Basis(Vector3.UP, cap) * Basis(Vector3.RIGHT, haut)
