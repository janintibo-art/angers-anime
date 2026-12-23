extends RefCounted
## Les lumières des véhicules, la nuit : un halo sur chaque phare et chaque feu, et la nappe claire
## des phares sur la chaussée. Les verres et les vitres eux-mêmes sont allumés par toon.gdshader,
## qui lit leur opacité (modeles.gd, `lumieres`).

const Modeles := preload("res://scripts/modeles.gd")
const Tas := preload("res://scripts/maillage.gd")
const SHADER := preload("res://shaders/halo.gdshader")
const BLANC := Color(1.0, 0.90, 0.66)
const ROUGE := Color(1.0, 0.13, 0.07)
const AMBRE := Color(1.0, 0.66, 0.22)

## Vrai quand il fait assez sombre pour rouler phares allumés.
static var allumes := false
static var _halo: ShaderMaterial
static var _nappe: ShaderMaterial
static var _connus := {}         # « modèle diamètre » -> ses feux, cherchés une seule fois


## Allume ou éteint tous les véhicules déjà posés, et ceux qui viendront.
static func regler(arbre: SceneTree, oui: bool) -> void:
	allumes = oui
	arbre.set_group(&"phares", &"visible", oui)


## Les feux d'un modèle, retrouvés à leur couleur : [[position, couleur, diamètre], …].
static func feux_de(modele: String, diametre := 1.5) -> Array:
	var cle := "%s %.2f" % [modele, diametre]
	if _connus.has(cle):
		return _connus[cle]
	var res := []
	_connus[cle] = res
	var brut: Array = Modeles._lire(modele)
	if brut.is_empty():
		return res
	for e in [[Modeles.PHARE, BLANC, diametre], [Modeles.FEU, ROUGE, diametre * 0.55]]:
		var voulue := Tas.couleur(e[0])
		for cote in [-1.0, 1.0]:
			var boite := AABB()
			var vide := true
			for i in (brut[0] as PackedVector3Array).size():
				var p: Vector3 = brut[0][i]
				if p.x * cote > 0.0 and Modeles.meme_couleur(brut[2][i], voulue):
					boite = AABB(p, Vector3.ZERO) if vide else boite.expand(p)
					vide = false
			if not vide:
				res.append([boite.get_center() + Vector3(0, 0, 0.1 * signf(boite.get_center().z)), e[1], e[2]])
	return res


## Une rame a le même nez aux deux bouts : phares blancs devant, feux rouges derrière.
static func d_une_rame(modele: String, diametre: float, en_tete: bool) -> Array:
	return feux_de(modele, diametre).filter(func(f): return (f[1] == BLANC) == en_tete)


## Pose les halos sur un véhicule, dans son repère (l'avant est vers −Z). `avant` : distance du
## milieu au nez, où commence la nappe de lumière ; 0 pour un véhicule garé, qui n'en a pas.
static func poser(vehicule: Node3D, feux: Array, avant: float, portee: float) -> void:
	if feux.is_empty():
		return
	if _halo == null:
		_halo = _matiere(true, 0.85)
		_nappe = _matiere(false, 0.36)
	var carre := QuadMesh.new()
	carre.material = _halo
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = carre
	mm.instance_count = feux.size()
	for i in feux.size():
		mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * float(feux[i][2])), feux[i][0]))
		mm.set_instance_color(i, feux[i][1])
	var halos := MultiMeshInstance3D.new()
	halos.multimesh = mm
	_ajouter(vehicule, halos, portee)
	if avant <= 0.0:
		return
	var sol := PlaneMesh.new()
	sol.size = Vector2(4.6, 10.0)
	sol.material = _nappe
	var nappe := MeshInstance3D.new()
	nappe.mesh = sol
	nappe.position = Vector3(0, 0.12, -avant - 4.4)
	_ajouter(vehicule, nappe, portee * 0.6)


## Une lueur autour d'un objet, la nuit seulement.
static func luire(objet: Node3D, couleur: Color, taille: float, force: float) -> void:
	var carre := QuadMesh.new()
	carre.size = Vector2(taille, taille)
	var halo := MeshInstance3D.new()
	halo.mesh = carre
	halo.material_override = _matiere(true, force)
	(halo.material_override as ShaderMaterial).set_shader_parameter("couleur", couleur)
	_ajouter(objet, halo, 160.0)


static func _ajouter(vehicule: Node3D, n: GeometryInstance3D, portee: float) -> void:
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.visibility_range_end = portee
	n.visible = allumes
	n.add_to_group(&"phares")
	vehicule.add_child(n)


static func _matiere(face_camera: bool, force: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("couleur", Color.WHITE if face_camera else BLANC)
	m.set_shader_parameter("face_camera", face_camera)
	m.set_shader_parameter("force", force)
	m.set_shader_parameter("avance", 0.5 if face_camera else 0.0)
	return m
