extends RefCounted
## Les objets du dessous (plaques, lanterne, vannes, baignoire, rats, jetons…), modelés par outils/blender/objets_dessous.py et
## rangés dans dessous/objets/. Mêmes aplats et même contour que les objets de la ville.

const DOSSIER := "res://dessous/objets/"

static var _mats := {}


## `dessous` : ce qui brille brille tout le temps ; dans la rue, seulement la nuit.
static func matiere(dessous := true) -> ShaderMaterial:
	if not _mats.has(dessous):
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/toon_objet.gdshader")
		m.set_shader_parameter("couleurs_de_blender", true)
		m.set_shader_parameter("toujours_allume", 1.0 if dessous else 0.0)
		var contour := ShaderMaterial.new()
		contour.shader = preload("res://shaders/contour.gdshader")
		contour.set_shader_parameter("epaisseur", 0.0010)
		contour.set_shader_parameter("epaisseur_min", 0.0022)
		m.next_pass = contour
		_mats[dessous] = m
	return _mats[dessous]


static func maille(nom: String) -> ArrayMesh:
	return load(DOSSIER + nom + ".res") if ResourceLoader.exists(DOSSIER + nom + ".res") else null


static func objet(nom: String, dessous := true) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = nom.to_pascal_case()
	mi.mesh = maille(nom)
	mi.material_override = matiere(dessous)
	return mi
