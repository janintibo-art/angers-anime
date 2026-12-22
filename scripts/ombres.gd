extends RefCounted
## Les ombres de contact, peintes au sol sous les passants, les véhicules, le mobilier et les arbres. Seulement
## quand la qualité n'a pas d'ombres portées (le Quest) : ailleurs, ces fonctions ne font rien.

const Qualite := preload("res://scripts/qualite.gd")
const Relief := preload("res://scripts/relief.gd")
## Au-dessus du sol : la plus haute des nappes de sol est à 9 cm du terrain solide (COUCHES, poser_ville.py).
const DECOLLE := 0.11

static var _tache: PlaneMesh


static func voulues() -> bool:
	return not bool(Qualite.reglages().get("ombres", true))


static func tache() -> PlaneMesh:
	if _tache == null:
		var mat := ShaderMaterial.new()
		mat.shader = preload("res://shaders/ombre.gdshader")
		_tache = PlaneMesh.new()
		_tache.size = Vector2.ONE
		_tache.material = mat
	return _tache


## Sous quelque chose qui bouge : l'ombre suit le nœud. `taille` : largeur et longueur, en mètres.
static func sous(noeud: Node3D, taille: Vector2) -> void:
	if not voulues():
		return
	var mi := MeshInstance3D.new()
	mi.name = "OmbreContact"
	mi.mesh = tache()
	mi.position.y = DECOLLE
	mi.scale = Vector3(taille.x, 1.0, taille.y)
	mi.visibility_range_end = 70.0
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	noeud.add_child(mi)


## Sous un lot d'objets posés : la place de chacun, et la boîte de leur modèle.
static func sous_un_lot(poses: Array[Transform3D], boite: AABB, large := 1.25) -> Array[Transform3D]:
	var res: Array[Transform3D] = []
	for t in poses:
		var centre := t * Vector3(boite.get_center().x, 0.0, boite.get_center().z)
		var place := Vector3(centre.x, Relief.hauteur(centre.x, centre.z) + DECOLLE, centre.z)
		var echelle := t.basis.get_scale()
		var b := Relief.assiette(t.basis.orthonormalized(), centre.x, centre.z)
		res.append(Transform3D(b * Basis.from_scale(Vector3(boite.size.x * echelle.x * large, 1.0, boite.size.z * echelle.z * large)), place))
	return res
