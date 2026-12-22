extends SkeletonModifier3D
## Main du roi fermée sur la poignée d'une arme (la droite), ou en poing (les deux). Passe après les animations : la marche,
## la course et le repos restent ceux du modèle, seuls les doigts et le poignet changent.
## Les angles viennent du squelette au repos, aucun chiffre n'est propre au modèle.

const P := "mixamorig_"
const DOIGTS := {"Index": [1.15, 1.45, 0.75], "Middle": [1.20, 1.50, 0.80], "Ring": [1.25, 1.50, 0.80], "Pinky": [1.30, 1.45, 0.80]}
## Part de la rotation prise par l'avant-bras, pour ne pas tordre le poignet.
const PART_AVANT_BRAS := 0.45

## 0 : main ouverte, 1 : poing fermé.
var prise := 0.0
## 0 : le poignet suit l'animation, 1 : la lame est tournée vers l'avant du roi.
var oriente := 0.0

var _cote := "Right"
var _main := -1
var _avant_bras := -1
var _travers := Vector3.ZERO   # de l'auriculaire vers l'index : le sens de la lame
var _doigts := Vector3.ZERO    # du poignet vers les doigts : le sens du tranchant
var _paume := Vector3.ZERO
var _fermes := {}              # os du doigt -> rotation, poing fermé


## Prépare la prise. Faux si le squelette n'a pas les os attendus.
func installer(sk: Skeleton3D, cote := "Right") -> bool:
	_cote = cote
	_main = sk.find_bone(P + cote + "Hand")
	_avant_bras = sk.find_bone(P + cote + "ForeArm")
	var index := sk.find_bone(P + cote + "HandIndex1")
	var petit := sk.find_bone(P + cote + "HandPinky1")
	var milieu := sk.find_bone(P + cote + "HandMiddle1")
	if _main < 0 or _avant_bras < 0 or index < 0 or petit < 0 or milieu < 0:
		return false
	var poignet := sk.get_bone_global_rest(_main)
	_travers = (sk.get_bone_global_rest(index).origin - sk.get_bone_global_rest(petit).origin).normalized()
	_doigts = sk.get_bone_global_rest(milieu).origin - poignet.origin
	_doigts = (_doigts - _travers * _doigts.dot(_travers)).normalized()
	_paume = _travers.cross(_doigts)
	# La main gauche est le reflet de la droite : mêmes axes, rotations opposées.
	var sens := 1.0 if cote == "Right" else -1.0
	for nom in DOIGTS:
		for k in 3:
			_plier(sk, "%sHand%s%d" % [cote, nom, k + 1], _travers, sens * float(DOIGTS[nom][k]))
	# Le pouce passe devant la paume, puis se replie sur les autres doigts.
	_plier(sk, cote + "HandThumb1", -_doigts, sens * 0.95)
	_plier(sk, cote + "HandThumb2", (-_travers - _doigts).normalized(), sens * 0.55)
	_plier(sk, cote + "HandThumb3", -_travers, sens * 0.65)
	return true


func _plier(sk: Skeleton3D, nom: String, axe: Vector3, angle: float) -> void:
	var os := sk.find_bone(P + nom)
	if os < 0:
		return
	var local := (sk.get_bone_global_rest(os).basis.orthonormalized().inverse() * axe).normalized()
	_fermes[os] = sk.get_bone_rest(os).basis.get_rotation_quaternion() * Quaternion(local, angle)


## Place de l'arme dans le repère de l'os de la main : lame vers +Y, tranchant vers +X.
func place_de_l_arme(sk: Skeleton3D) -> Transform3D:
	var index := sk.get_bone_global_rest(sk.find_bone(P + "RightHandIndex1")).origin
	var petit := sk.get_bone_global_rest(sk.find_bone(P + "RightHandPinky1")).origin
	var creux := (index + petit) * 0.5 + _paume * 0.026 + _doigts * 0.012
	var monde := Transform3D(Basis(_doigts, _travers, _doigts.cross(_travers)), creux)
	return sk.get_bone_global_rest(_main).affine_inverse() * monde


func _process_modification_with_delta(_delta: float) -> void:
	var sk := get_skeleton()
	if sk == null or _main < 0 or prise <= 0.001:
		return
	if oriente > 0.001:
		var repos := sk.get_bone_global_rest(_main).basis.inverse()
		var main := sk.get_bone_global_pose(_main)
		var axe := (main.basis * (repos * _doigts)).normalized()
		var lame := (main.basis * (repos * _travers)).normalized()
		# Vers l'avant du roi (+Z du modèle) et un peu vers le haut : bras ballant, la lame part
		# devant ; coude plié pour courir, elle se dresse.
		var but := Vector3(-0.10, 0.30, 1.0)
		but -= axe * but.dot(axe)
		if but.length() > 0.15:
			var angle := lame.signed_angle_to(but.normalized(), axe) * oriente
			var ab := sk.get_bone_global_pose(_avant_bras)
			var axe_ab := (main.origin - ab.origin).normalized()
			ab.basis = Basis(axe_ab, angle * PART_AVANT_BRAS) * ab.basis
			sk.set_bone_global_pose(_avant_bras, ab)
			main.basis = Basis(axe, angle) * main.basis
			sk.set_bone_global_pose(_main, main)
	for os in _fermes:
		sk.set_bone_pose_rotation(os, sk.get_bone_pose_rotation(os).slerp(_fermes[os], prise))
