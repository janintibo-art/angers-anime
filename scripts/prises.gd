extends Node
## Les deux mains du roi, le temps d'un petit jeu : sur la poignée de la draisine, autour du ciseau et du maillet, sur la perche
## de la barque. Elles passent après ses gestes et après sa lanterne ; quand ce nœud s'en va, elles lui sont rendues. Il peut
## aussi se pencher : une poignée qui descend, cela se suit du dos.

const Mains := preload("res://scripts/mains.gd")
const Poignee := preload("res://scripts/poignee.gd")

var mains: Mains
var dos: Dos
var _tout: Array[SkeletonModifier3D] = []


## `corps` : le corps du roi (joueur.corps_visuel). Sans squelette à sa mesure, il garde les bras de l'animation.
func prendre(corps: Node3D) -> void:
	var os := corps.find_children("*", "Skeleton3D", true, false)
	if os.is_empty():
		return
	var sk := os[0] as Skeleton3D
	mains = Mains.new()
	if not mains.installer(sk, corps):
		mains.free()
		mains = null
		return
	dos = Dos.new()
	dos.corps = corps
	sk.add_child(dos)
	_tout.append(dos)
	sk.add_child(mains)
	mains.prise = 1.0
	_tout.append(mains)
	for cote: String in ["Left", "Right"]:
		var p := Poignee.new()
		if p.installer(sk, cote):
			sk.add_child(p)
			p.prise = 1.0
			_tout.append(p)
		else:
			p.free()


## Où va cette main (« Left » ou « Right »), dans le repère du corps : voir mains.gd.
func tenir(cote: String, ou: Vector3, doigts: Vector3, paume: Vector3, coude: Vector3) -> void:
	if mains:
		mains.buts[cote] = {"ou": ou, "doigts": doigts, "paume": paume, "coude": coude}


## De combien il se penche en avant, en radians, et de combien il tourne les épaules.
func pencher(avant: float, tourne := 0.0) -> void:
	if dos:
		dos.avant = avant
		dos.tourne = tourne


func _exit_tree() -> void:
	for m in _tout:
		if is_instance_valid(m):
			m.queue_free()
	_tout.clear()
	mains = null
	dos = null


## Le dos se plie en trois endroits, et la tête reste à peu près droite.
class Dos extends SkeletonModifier3D:
	const P := "mixamorig_"
	var corps: Node3D
	var avant := 0.0
	var tourne := 0.0

	func _process_modification_with_delta(_delta: float) -> void:
		var sk := get_skeleton()
		if sk == null or corps == null or absf(avant) + absf(tourne) < 0.001:
			return
		var vers_os := sk.global_basis.orthonormalized().inverse() * corps.global_basis.orthonormalized()
		var axe := (vers_os * Vector3.LEFT).normalized()
		var haut := (vers_os * Vector3.UP).normalized()
		for part: Array in [["Spine", 0.40, 0.3], ["Spine1", 0.35, 0.3], ["Spine2", 0.25, 0.4], ["Neck", -0.35, -0.5]]:
			var os := sk.find_bone(P + part[0])
			if os < 0:
				continue
			var t := sk.get_bone_global_pose(os)
			t.basis = Basis(haut, tourne * float(part[2])) * Basis(axe, avant * float(part[1])) * t.basis
			sk.set_bone_global_pose(os, t)
