extends CharacterBody3D
## Joueur VR (Quest 3 et PCVR) avec OpenXR.
## Stick gauche : avancer. Stick droit : tourner par crans de 30°.
## Bouton B/Y : lieu suivant. Le corps suit la tête : si on marche
## physiquement dans un mur, le monde est repoussé et la tête reste dehors.

const Relief := preload("res://scripts/relief.gd")
const Gantelet := preload("res://scripts/gantelet.gd")
const VITESSE := 3.2
const VITESSE_COURSE := 6.5
const CRAN := deg_to_rad(30)
## Au-delà, le casque ne dessine plus rien ; principal.gd arrête l'horizon juste avant.
const LOIN := 1700.0

var gravite: float = ProjectSettings.get_setting("physics/3d/default_gravity", 9.8)
var reperes: Array = []
## Bâtit les quartiers autour d'un point avant qu'on y arrive ; vrai s'il a fallu en bâtir (principal.gd).
var batir: Callable
var origine: XROrigin3D
var tete: XRCamera3D
var main_g: XRController3D
var main_d: XRController3D
var _cran_pret := true
var _lieu := -1


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	floor_max_angle = deg_to_rad(46)
	floor_snap_length = 0.4
	var forme := CapsuleShape3D.new()
	forme.radius = 0.25
	forme.height = 1.6
	var cs := CollisionShape3D.new()
	cs.shape = forme
	cs.position.y = 0.8
	add_child(cs)
	origine = XROrigin3D.new()
	add_child(origine)
	tete = XRCamera3D.new()
	# Assez loin des yeux pour que les lointains ne scintillent pas, assez près pour voir ses mains.
	tete.near = 0.08
	tete.far = LOIN
	origine.add_child(tete)
	main_g = _main(&"left_hand")
	main_d = _main(&"right_hand")
	main_d.button_pressed.connect(_bouton)
	main_g.button_pressed.connect(_bouton)


## Une manette, et la main du roi qui la tient : sa manche fleurdelisée, ses doigts qui se ferment.
func _main(tracker: StringName) -> XRController3D:
	var c := XRController3D.new()
	c.tracker = tracker
	c.pose = &"grip"
	origine.add_child(c)
	var g := Gantelet.new()
	g.name = "Gantelet"
	c.add_child(g)
	g.preparer(tracker == &"left_hand")
	return c


func _process(_delta: float) -> void:
	for c in [main_g, main_d]:
		c.get_node("Gantelet").fermer(c.get_float(&"trigger"), c.get_float(&"grip"))


func _bouton(nom: String) -> void:
	if nom == "by_button" or nom == "menu_button":
		_lieu = (_lieu + 1) % maxi(reperes.size(), 1)
		aller_au_lieu(_lieu)


func aller_au_lieu(i: int) -> void:
	if i < 0 or i >= reperes.size():
		return
	var r: Array = reperes[i]
	var cible := Relief.au_sol(Vector3(r[1], 0, r[2]))
	if batir.is_valid() and batir.call(cible):
		await get_tree().physics_frame
		await get_tree().physics_frame
	for rayon in [0.0, 12.0, 20.0, 30.0, 45.0, 60.0]:
		for k in 12:
			var a := TAU * k / 12.0
			var p: Vector3 = cible + Vector3(cos(a), 0, sin(a)) * rayon
			p.y = Relief.hauteur(p.x, p.z)
			if _place_libre(p):
				global_position = p + Vector3(0, 0.1, 0)
				velocity = Vector3.ZERO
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
	var haut := PhysicsRayQueryParameters3D.create(p + Vector3(0, 120, 0), p + Vector3(0, 2.5, 0), 1)
	return espace.intersect_ray(haut).is_empty()


func _physics_process(delta: float) -> void:
	# 1) Le corps rejoint la tête (déplacement réel du joueur dans sa pièce).
	var ecart := tete.global_position - global_position
	ecart.y = 0
	if ecart.length() > 0.02:
		var avant := global_position
		move_and_collide(ecart)
		var fait := global_position - avant
		origine.global_position -= fait
		var reste := ecart - Vector3(fait.x, 0, fait.z)
		# La tête irait dans le mur : on repousse le monde.
		origine.global_position -= reste
	# 2) Stick gauche : déplacement dans la direction du regard.
	var stick := main_g.get_vector2(&"primary")
	var regard := -tete.global_basis.z
	regard.y = 0
	regard = regard.normalized()
	var droite := regard.cross(Vector3.UP)
	var dir := regard * stick.y + droite * stick.x
	var vitesse := VITESSE_COURSE if main_g.is_button_pressed(&"primary_click") else VITESSE
	velocity.x = dir.x * vitesse
	velocity.z = dir.z * vitesse
	if not is_on_floor():
		velocity.y -= gravite * delta
	move_and_slide()
	# 3) Stick droit : rotation par crans autour de la tête.
	var tourne := main_d.get_vector2(&"primary").x
	if absf(tourne) > 0.7 and _cran_pret:
		_cran_pret = false
		var pivot := tete.global_position
		var angle := -CRAN * signf(tourne)
		var t := origine.global_transform
		t.origin -= pivot
		t = Transform3D(Basis(Vector3.UP, angle), Vector3.ZERO) * t
		t.origin += pivot
		origine.global_transform = t
	elif absf(tourne) < 0.3:
		_cran_pret = true
	# Filet de sécurité : si on passe sous le sol, on remonte.
	if global_position.y < Relief.hauteur(global_position.x, global_position.z) - 3.0:
		global_position = Relief.au_sol(global_position, 0.5)
		velocity = Vector3.ZERO
