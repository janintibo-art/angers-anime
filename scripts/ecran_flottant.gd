extends Node3D
## L'écran du casque. En ville, une vitre qui suit doucement la tête et ne porte que ce qui s'écrit : jauges, objectif, paroles. Au
## spectacle, la grande toile de la petite salle. On y pointe avec la main : le point devient une souris, la gâchette un clic.

const NORMALES := Vector2(1280, 720)      # les mesures du jeu, quelle que soit la finesse de l'image
## La vitre : sa largeur en angle, dans la rue, devant un étal et quand on y lit ; et sa distance quand rien ne gêne.
const OUVERTURE := deg_to_rad(64.0)
const ETAL := deg_to_rad(66.0)
const LECTURE := deg_to_rad(76.0)
const DISTANCE := 2.6
const PRES := 0.75

var vue: SubViewport
var tete: XRCamera3D
var largeur := 1.0
var toile := false                # la grande toile de la petite salle : elle ne bouge pas
var opacite := 1.0
var cache := false                # le temps d'une photo
var _mat: ShaderMaterial
var _mesh: QuadMesh
var _toile_du_decor: MeshInstance3D
## L'écran confié au casque (Quest) : il le pose lui-même sur l'image finie, à la finesse de ses verres. Dessiné dans le décor,
## l'écrit serait relu deux fois, et flou. `_copie` : l'image du jeu, dans les couleurs que le casque attend.
var couche: OpenXRCompositionLayerQuad
var _copie: SubViewport
var _mat_copie: ShaderMaterial
var _curseur: Control
var _dernier := []
var _point: MeshInstance3D
var _rayon: MeshInstance3D
var _cap := 0.0                   # vers où elle se tient, dans le repère du casque
var _suit := false
var _distance := DISTANCE
var _bas := 0.06
var _cote := 0.0
var _ouverture := OUVERTURE
var _souris := Vector2(-1, -1)
var _dedans := false
var _appuye := false


func preparer(p_vue: SubViewport, p_tete: XRCamera3D) -> void:
	vue = p_vue
	tete = p_tete
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/ecran_flottant.gdshader")
	_mat.set_shader_parameter("image", vue.get_texture())
	_mat.render_priority = 100
	_mesh = QuadMesh.new()
	var mi := MeshInstance3D.new()
	mi.mesh = _mesh
	mi.material_override = _mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = 8.0
	add_child(mi)
	_toile_du_decor = mi
	_point = MeshInstance3D.new()
	var rond := SphereMesh.new()
	rond.radius = 0.5
	rond.height = 1.0
	rond.radial_segments = 16
	rond.rings = 8
	_point.mesh = rond
	_point.material_override = _lumineux(102)
	_point.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_point.visible = false
	add_child(_point)
	_rayon = MeshInstance3D.new()
	var fil := QuadMesh.new()
	fil.size = Vector2.ONE
	_rayon.mesh = fil
	_rayon.top_level = true
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/rayon_casque.gdshader")
	mat.render_priority = 101
	_rayon.material_override = mat
	_rayon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_rayon.visible = false
	add_child(_rayon)
	_agrandir(1.0)


static func _lumineux(rang: int) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(1.0, 0.90, 0.55)
	m.no_depth_test = true
	m.disable_fog = true
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA      # après l'écran, pas avant
	m.render_priority = rang
	return m


func _agrandir(l: float) -> void:
	largeur = l
	_mesh.size = Vector2(l, l * NORMALES.y / NORMALES.x)


# --- Se tenir -----------------------------------------------------------------------------------------

## La grande toile : posée une fois pour toutes.
func tendre(milieu: Vector3, l: float) -> void:
	toile = true
	transform = Transform3D(Basis(), milieu)
	_agrandir(l)
	_mat.set_shader_parameter("toile", 1.0)


## La vitre de la ville.
func suspendre() -> void:
	toile = false
	_mat.set_shader_parameter("toile", 0.0)
	_cap = _cap_de_la_tete()
	_suit = false
	_distance = DISTANCE


## La saturation et le contraste que l'image de la ville reçoit après coup : l'écran les défait, pour garder ses couleurs.
func corriger(couleurs: Vector2) -> void:
	_mat.set_shader_parameter("saturation", couleurs.x)
	_mat.set_shader_parameter("contraste", couleurs.y)


func ramener_devant() -> void:
	se_tourner(_cap_de_la_tete())


## Vers ce cap, dans le repère du casque.
func se_tourner(cap: float) -> void:
	_cap = cap


func _cap_de_la_tete() -> float:
	var v := -tete.basis.z
	if absf(v.y) > 0.92:                   # il regarde ses pieds, ou le ciel
		v = tete.basis.y * -signf(v.y)
	return atan2(-v.x, -v.z)


## En ville : elle suit la tête, sans se presser. `posee` : un menu ou une parole est ouvert, elle attend qu'on ait fini de lire,
## et ne revient que si l'on s'est vraiment détourné. `libre` : la place devant soi, un mur ou celui qui parle. `bas` : de combien elle
## se tient sous le regard ; `cote` : de combien elle s'écarte vers la gauche ; `large` : l'angle qu'elle occupe (radians).
func suivre(delta: float, posee: bool, libre: float, bas: float, cote: float, large: float) -> void:
	var ecart := angle_difference(_cap, _cap_de_la_tete())
	if absf(ecart) > (1.05 if posee else 0.30):
		_suit = true
	elif absf(ecart) < 0.03:
		_suit = false
	if _suit:
		_cap += ecart * (1.0 - exp(-(3.0 if posee else 5.0) * delta))
	_distance = lerpf(_distance, clampf(libre, PRES, DISTANCE), 1.0 - exp(-6.0 * delta))
	_ouverture = lerpf(_ouverture, large, 1.0 - exp(-14.0 * delta))
	_agrandir(2.0 * _distance * tan(_ouverture * 0.5))
	_bas = lerpf(_bas, bas, 1.0 - exp(-5.0 * delta))
	_cote = lerpf(_cote, cote, 1.0 - exp(-14.0 * delta))
	var vers := Basis(Vector3.UP, _cap + _cote) * Basis(Vector3.RIGHT, -_bas)      # penchée vers les yeux
	transform = Transform3D(vers, tete.position - vers.z * _distance)


# --- Viser --------------------------------------------------------------------------------------------

## Où ce rayon perce le plan de l'écran, dans les mesures du jeu. Ce qui est sur le côté, ou derrière, tombe loin dehors.
func _percer(d_ici: Vector3, vers: Vector3) -> Vector2:
	var ici := to_local(d_ici)
	var d := global_basis.inverse() * vers
	var avant := maxf(-d.z, d.length() * 0.04)
	var p := Vector2(ici.x + d.x * ici.z / avant, ici.y + d.y * ici.z / avant)
	return Vector2(p.x / _mesh.size.x + 0.5, 0.5 - p.y / _mesh.size.y) * NORMALES


func point_du_monde(p: Vector3) -> Vector2:
	var oeil := tete.global_position
	return _percer(oeil, p - oeil)


## Le point de l'écran, dans le monde.
func dans_le_monde(p: Vector2) -> Vector3:
	return to_global(Vector3((p.x / NORMALES.x - 0.5) * _mesh.size.x, (0.5 - p.y / NORMALES.y) * _mesh.size.y, 0.0))


## La main pointe. `main` : la visée (son -Z part vers l'écran), ou rien si l'on ne vise pas. Vrai si elle touche l'écran.
func viser(main: Node3D) -> bool:
	var p := _percer(main.global_position, -main.global_basis.z) if main else Vector2(-1, -1)
	var dessus := main != null and (-main.global_basis.z).dot(-global_basis.z) > 0.1 and Rect2(Vector2.ZERO, NORMALES).has_point(p)
	if dessus or (_appuye and main):         # un bouton tenu : on glisse jusqu'au bord sans le perdre
		p = p.clamp(Vector2.ONE, NORMALES - Vector2.ONE)
		if not _dedans:
			_dedans = true
			vue.notification(NOTIFICATION_VP_MOUSE_ENTER)
		if p.distance_to(_souris) > 0.4:
			var e := InputEventMouseMotion.new()
			e.position = p
			e.global_position = p
			e.relative = p - _souris if _souris.x >= 0.0 else Vector2.ZERO
			e.button_mask = MOUSE_BUTTON_MASK_LEFT if _appuye else 0
			_souris = p
			vue.push_input(e, true)
	elif _dedans:
		lacher()
		_dedans = false
		_souris = Vector2(-1, -1)
		vue.notification(NOTIFICATION_VP_MOUSE_EXIT)
	_montrer(main if dessus or _appuye else null)
	return dessus


func _montrer(main: Node3D) -> void:
	var montre := main != null and opacite > 0.5
	_point.visible = montre and couche == null
	_rayon.visible = montre
	if couche:
		_curseur.visible = montre
		_curseur.position = _souris
		_curseur.scale = Vector2.ONE * (0.7 if _appuye else 1.0)
	if main == null:
		return
	var bout := dans_le_monde(_souris)
	var yeux := tete.global_position
	_point.global_position = bout + (yeux - bout).normalized() * 0.01
	_point.scale = Vector3.ONE * bout.distance_to(yeux) * (0.0075 if _appuye else 0.011)
	# Une bande plate, tournée vers les yeux.
	var ici := main.global_position
	var axe := bout - ici
	if axe.length() < 0.05:
		_rayon.visible = false
		return
	var plat := axe.normalized().cross((yeux - ici).normalized())
	if plat.length() < 0.01:
		plat = main.global_basis.x
	plat = plat.normalized()
	_rayon.global_transform = Transform3D(Basis(plat * 0.006, -axe, plat.cross(-axe.normalized())), ici + axe * 0.5)


func appuyer() -> void:
	if _dedans and not _appuye:
		_appuye = true
		_cliquer(MOUSE_BUTTON_LEFT, true)


func lacher() -> void:
	if _appuye:
		_appuye = false
		_cliquer(MOUSE_BUTTON_LEFT, false)


## Un cran de molette, vers le haut ou vers le bas.
func rouler(sens: int) -> void:
	if _dedans:
		for tenu in [true, false]:
			_cliquer(MOUSE_BUTTON_WHEEL_UP if sens > 0 else MOUSE_BUTTON_WHEEL_DOWN, tenu)


func _cliquer(bouton: MouseButton, tenu: bool) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = bouton
	e.pressed = tenu
	e.position = _souris
	e.global_position = _souris
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if _appuye else 0
	vue.push_input(e, true)


func _process(_delta: float) -> void:
	_mat.set_shader_parameter("opacite", opacite)
	visible = opacite > 0.01 and not cache
	if couche:
		_tenir_la_couche()


# --- L'écran confié au casque -----------------------------------------------------------------------------

## Seulement dans un vrai casque sans ordinateur : ailleurs, l'image est assez fine pour s'en passer.
func couche_possible() -> bool:
	return XRServer.primary_interface is OpenXRInterface and RenderingServer.get_current_rendering_method() == "gl_compatibility"


func confier_au_casque(oui: bool) -> void:
	oui = oui and couche_possible()
	if oui == (couche != null):
		return
	_toile_du_decor.visible = not oui
	if not oui:
		couche.queue_free()
		_copie.queue_free()
		couche = null
		_copie = null
		return
	_copie = SubViewport.new()
	_copie.name = "Copie"
	_copie.size = vue.size
	_copie.size_2d_override = Vector2i(NORMALES)
	_copie.size_2d_override_stretch = true
	_copie.disable_3d = true
	_copie.transparent_bg = true
	_copie.gui_disable_input = true
	_copie.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_mat_copie = ShaderMaterial.new()
	_mat_copie.shader = preload("res://shaders/copie_casque.gdshader")
	_mat_copie.set_shader_parameter("image", vue.get_texture())
	var feuille := ColorRect.new()
	feuille.size = NORMALES
	feuille.material = _mat_copie
	_copie.add_child(feuille)
	_curseur = Control.new()
	_curseur.visible = false
	_curseur.draw.connect(func() -> void:
		_curseur.draw_circle(Vector2.ZERO, 8.5, Color(0.16, 0.10, 0.20, 0.85), true, -1.0, true)
		_curseur.draw_circle(Vector2.ZERO, 6.0, Color(1.0, 0.90, 0.55), true, -1.0, true))
	_copie.add_child(_curseur)
	add_child(_copie)
	couche = OpenXRCompositionLayerQuad.new()
	couche.name = "Couche"
	couche.alpha_blend = true
	couche.sort_order = 1
	couche.layer_viewport = _copie
	tete.get_parent().add_child(couche)       # à côté de la tête : le casque ne connaît que ce repère-là
	_dernier.clear()


func _tenir_la_couche() -> void:
	couche.transform = (tete.get_parent() as Node3D).global_transform.affine_inverse() * global_transform
	if not couche.quad_size.is_equal_approx(_mesh.size):
		couche.quad_size = _mesh.size
	# Jamais cachée, seulement transparente : la cacher ferait jeter puis refaire ses images par le casque.
	var force := opacite if visible else 0.0
	# Rien de neuf à montrer (les jauges, une image sur deux) : le casque garde la dernière.
	var etat := [force, toile, _curseur.visible, _curseur.position, _curseur.scale]
	var neuf := vue.render_target_update_mode != SubViewport.UPDATE_DISABLED or etat != _dernier
	_dernier = etat
	_mat_copie.set_shader_parameter("opacite", force)
	_mat_copie.set_shader_parameter("toile", 1.0 if toile else 0.0)
	# « UPDATE_ONCE » ferait refaire toute la chaîne d'images du casque à chaque fois.
	_copie.render_target_update_mode = SubViewport.UPDATE_ALWAYS if neuf else SubViewport.UPDATE_DISABLED
