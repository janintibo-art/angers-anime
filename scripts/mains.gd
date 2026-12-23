extends SkeletonModifier3D
## Les mains du roi vont se poser là où on le leur dit : sous le meuble qu'il porte, sur la planche qu'il arrache, sur la
## barre du chariot. Passe après les animations : les jambes et le dos restent ceux du modèle. Un bras, c'est deux os et un
## angle : le coude se plie juste ce qu'il faut, du côté qu'on lui montre.
##
## Tout se donne dans le repère du corps du roi (joueur.corps_visuel) : x à sa droite, y en haut, il regarde vers -z.

const P := "mixamorig_"
## Du poignet au creux de la main : vers les doigts, puis sous la paume.
const CREUX := Vector2(0.082, 0.024)

## 0 : les bras de l'animation ; 1 : les mains au but.
var prise := 0.0
## « Left » ou « Right » -> {"ou": creux de la main, "doigts": vers où ils pointent, "paume": ce qu'elle regarde, "coude": de
## quel côté il part}. Une main qui n'y est pas reste à l'animation.
var buts := {}
## Appelé juste avant de placer les mains, quand le squelette a sa pose du moment : de quoi suivre la tête (portage.gd).
var avant := Callable()

var _corps: Node3D
var _os := {}        # côté -> [bras, avant-bras, main]
var _repos := {}     # côté -> le repère (doigts, paume, travers) de la main au repos, dans celui de son os
var _tete := -1


## Faux si le squelette n'a pas les os attendus.
func installer(sk: Skeleton3D, corps: Node3D) -> bool:
	_corps = corps
	_tete = sk.find_bone(P + "Head")
	for cote: String in ["Left", "Right"]:
		var bras := sk.find_bone(P + cote + "Arm")
		var avant_bras := sk.find_bone(P + cote + "ForeArm")
		var main := sk.find_bone(P + cote + "Hand")
		var index := sk.find_bone(P + cote + "HandIndex1")
		var petit := sk.find_bone(P + cote + "HandPinky1")
		var milieu := sk.find_bone(P + cote + "HandMiddle1")
		if mini(mini(mini(bras, avant_bras), mini(main, index)), mini(mini(petit, milieu), _tete)) < 0:
			return false
		var poignet := sk.get_bone_global_rest(main)
		var travers := (sk.get_bone_global_rest(index).origin - sk.get_bone_global_rest(petit).origin).normalized()
		var doigts := sk.get_bone_global_rest(milieu).origin - poignet.origin
		doigts = (doigts - travers * doigts.dot(travers)).normalized()
		var paume := travers.cross(doigts) if cote == "Right" else doigts.cross(travers)
		_os[cote] = [bras, avant_bras, main]
		_repos[cote] = poignet.basis.orthonormalized().inverse() * Basis(doigts, paume, doigts.cross(paume))
	return true


## Du repère du squelette à celui du corps.
func _vers_le_corps() -> Transform3D:
	return _corps.global_transform.affine_inverse() * get_skeleton().global_transform


## Où est la tête en ce moment, dans le repère du corps.
func tete() -> Vector3:
	return _vers_le_corps() * get_skeleton().get_bone_global_pose(_tete).origin


func _process_modification_with_delta(_delta: float) -> void:
	var sk := get_skeleton()
	if sk == null or _corps == null or prise <= 0.001:
		return
	if avant.is_valid():
		avant.call()
	var vers_os := _vers_le_corps().affine_inverse()
	for cote: String in _os:
		if buts.has(cote):
			_tendre(sk, cote, buts[cote], vers_os)


func _tendre(sk: Skeleton3D, cote: String, but: Dictionary, vers_os: Transform3D) -> void:
	var os: Array = _os[cote]
	var a := sk.get_bone_global_pose(os[0])
	var b := sk.get_bone_global_pose(os[1])
	var c := sk.get_bone_global_pose(os[2])
	var doigts: Vector3 = (vers_os.basis * (but["doigts"] as Vector3)).normalized()
	var paume: Vector3 = vers_os.basis * (but["paume"] as Vector3)
	paume = (paume - doigts * paume.dot(doigts)).normalized()
	var echelle := vers_os.basis.get_scale().x
	var poignet: Vector3 = vers_os * (but["ou"] as Vector3) - (doigts * CREUX.x + paume * CREUX.y) * echelle
	var cible := c.origin.lerp(poignet, prise)
	var l1 := a.origin.distance_to(b.origin)
	var l2 := b.origin.distance_to(c.origin)
	var vers := cible - a.origin
	var d := clampf(vers.length(), absf(l1 - l2) + 0.02, l1 + l2 - 0.004)
	vers = vers.normalized()
	# De quel côté est le coude dans l'animation, et de quel côté on le veut.
	var ligne := (c.origin - a.origin).normalized()
	var coude := b.origin - a.origin
	var pole := (coude - ligne * coude.dot(ligne)).normalized().lerp((vers_os.basis * (but["coude"] as Vector3)).normalized(), prise)
	pole = (pole - vers * pole.dot(vers)).normalized()
	var ouvert := clampf((l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d), -1.0, 1.0)
	var ou_est_le_coude := a.origin + (vers * ouvert + pole * sqrt(1.0 - ouvert * ouvert)) * l1
	a.basis = Basis(Quaternion(coude.normalized(), (ou_est_le_coude - a.origin).normalized())) * a.basis
	sk.set_bone_global_pose(os[0], a)
	b = sk.get_bone_global_pose(os[1])
	c = sk.get_bone_global_pose(os[2])
	b.basis = Basis(Quaternion((c.origin - b.origin).normalized(), (a.origin + vers * d - b.origin).normalized())) * b.basis
	sk.set_bone_global_pose(os[1], b)
	c = sk.get_bone_global_pose(os[2])
	var tenue := Basis(doigts, paume, doigts.cross(paume)) * (_repos[cote] as Basis).inverse()
	var taille := c.basis.get_scale()
	c.basis = Basis(c.basis.get_rotation_quaternion().slerp(tenue.get_rotation_quaternion(), prise)).scaled_local(taille)
	sk.set_bone_global_pose(os[2], c)
