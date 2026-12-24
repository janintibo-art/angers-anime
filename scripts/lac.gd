extends Node3D
## Le lac de la grande chambre. L'eau ne calcule aucun reflet : sous elle, on pose les parois une deuxième fois, la tête en bas,
## et par-dessus une vitre turquoise. C'est exact, c'est net, et cela ne coûte que des triangles, même sur un téléphone.

const EAU := preload("res://shaders/lac.gdshader")
const RAI := preload("res://shaders/rai_geant.gdshader")
const Qualite := preload("res://scripts/qualite.gd")
## Le soleil : d'où il entre et vers où il va, dans le repère de la chambre (outils/blender/ardoisieres.py).
const PUITS := Vector3(56.0, 54.0, 0.0)
const PENTE := Vector3(-11.0, -102.0, -3.0)
const RAYON := 3.7

var niveau := 0.0                 # la hauteur de l'eau, dans le monde
var eau: ShaderMaterial
var miroir: ShaderMaterial
var _rai: MeshInstance3D
var _depuis := 99.0                # combien de secondes depuis le dernier plongeon


## `piece` : la chambre posée ; `m` : son maillage ; `fiche` : ce qu'en dit l'atelier ; `repere` : celui de la salle.
func preparer(piece: Node3D, m: ArrayMesh, fiche: Dictionary, repere: Basis) -> void:
	name = "Lac"
	piece.add_child(self)
	var y := float(fiche["lac"])
	niveau = piece.position.y + y
	var renverse := MeshInstance3D.new()
	renverse.name = "Miroir"
	renverse.mesh = m
	renverse.layers = 1 << 18
	renverse.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	renverse.scale = Vector3(1, -1, 1)
	renverse.position.y = 2.0 * y
	miroir = (m.surface_get_material(0) as ShaderMaterial).duplicate()
	miroir.set_shader_parameter("miroir", 1.0)
	miroir.set_shader_parameter("niveau", niveau)
	renverse.material_override = miroir
	add_child(renverse)
	var p := PackedVector2Array()
	for q: Array in fiche["rive"]:
		p.append(Vector2(q[0], q[1]))
	var t := []
	t.resize(Mesh.ARRAY_MAX)
	var v := PackedVector3Array()
	for q in p:
		v.append(Vector3(q.x, y, q.y))
	t[Mesh.ARRAY_VERTEX] = v
	t[Mesh.ARRAY_INDEX] = Geometry2D.triangulate_polygon(p)
	var nappe := ArrayMesh.new()
	nappe.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, t)
	eau = ShaderMaterial.new()
	eau.shader = EAU
	eau.set_shader_parameter("finesse", 1.0 if Qualite.actuel() != Qualite.BASSE else 0.0)
	var mi := MeshInstance3D.new()
	mi.name = "Eau"
	mi.mesh = nappe
	mi.material_override = eau
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	_batir_le_rai(repere, y)


func _batir_le_rai(repere: Basis, y: float) -> void:
	var haut := repere * PUITS
	var sens := (repere * PENTE).normalized()
	var long := (haut.y - y) / -sens.y
	var bas := haut + sens * long
	var c := CylinderMesh.new()
	c.top_radius = RAYON
	c.bottom_radius = RAYON * 1.10
	c.height = 1.0
	c.radial_segments = 28
	c.rings = 1
	c.cap_top = false
	c.cap_bottom = false
	_rai = MeshInstance3D.new()
	_rai.name = "Soleil"
	_rai.mesh = c
	var m := ShaderMaterial.new()
	m.shader = RAI
	_rai.material_override = m
	_rai.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var haut_y := -sens
	var cote := haut_y.cross(Vector3.RIGHT).normalized()
	_rai.transform = Transform3D(Basis(cote.cross(haut_y).normalized() * -1.0, haut_y * long, cote), (haut + bas) * 0.5)
	add_child(_rai)
	var monde := (get_parent() as Node3D).position + bas
	eau.set_shader_parameter("tache", Vector4(monde.x, monde.z, RAYON * 1.15, 0.0))


## Le jour qui entre : de rien (le puits est bouché) à 1, et davantage quand la voûte est ouverte.
func regler(jour: float, force_jour: Vector3, clarte: Vector3) -> void:
	miroir.set_shader_parameter("force_jour", force_jour)
	miroir.set_shader_parameter("clarte", clarte)
	eau.set_shader_parameter("jour", minf(jour, 1.4))
	(_rai.material_override as ShaderMaterial).set_shader_parameter("force", jour)
	_rai.visible = jour > 0.01


## Quelqu'un vient de tomber là : une gerbe, puis des ronds.
func eclabousser(ou: Vector3, force := 1.0) -> void:
	_depuis = 0.0
	eau.set_shader_parameter("plouf", Vector4(ou.x, ou.z, 0.0, force))
	var c := CylinderMesh.new()
	c.top_radius = 1.0
	c.bottom_radius = 0.42
	c.height = 1.0
	c.radial_segments = 36
	c.rings = 6
	c.cap_top = false
	c.cap_bottom = false
	for k in 2:
		var mi := MeshInstance3D.new()
		mi.mesh = c
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/gerbe.gdshader")
		m.set_shader_parameter("graine", 3.7 * k)
		mi.material_override = m
		add_child(mi)
		mi.global_position = Vector3(ou.x, niveau, ou.z)
		mi.rotation.y = 1.1 * k
		var haut := (3.6 if k == 0 else 5.4) * force
		var large := (1.9 if k == 0 else 0.75) * force
		mi.scale = Vector3(0.3, 0.05, 0.3)
		var tw := mi.create_tween()
		tw.tween_method(func(u: float) -> void:
			mi.scale = Vector3(lerpf(0.35, large, sqrt(u)), maxf(haut * 4.0 * u * (1.0 - u), 0.02), lerpf(0.35, large, sqrt(u)))
			mi.global_position.y = niveau + mi.scale.y * 0.5 - 0.05
			m.set_shader_parameter("age", u), 0.0, 1.0, (1.15 if k == 0 else 1.45) * sqrt(maxf(force, 0.3)))
		tw.tween_callback(mi.queue_free)


func _process(delta: float) -> void:
	if _depuis < 12.0:
		_depuis += delta
		var p: Vector4 = eau.get_shader_parameter("plouf")
		eau.set_shader_parameter("plouf", Vector4(p.x, p.y, _depuis, p.w))
