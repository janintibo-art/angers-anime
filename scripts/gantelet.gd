extends Node3D
## La main du roi en VR : son vrai gantelet et son avant-bras, découpés dans son modèle, avec ses matières. L'index suit la
## gâchette, les autres doigts la poignée. Le repère est celui de la prise en main d'OpenXR (« grip »).

const Perso := preload("res://scripts/personnage.gd")
const NOM_OS := "mixamorig_%s%s"
const DOIGTS := ["Index", "Middle", "Ring", "Pinky"]
## L'avant-bras ne sort pas tout droit d'une manette tenue en main : la prise est un peu penchée.
const PENCHE := 0.45
## La manche est coupée avant le coude, qui se verrait en baissant les yeux.
const MANCHE := 0.74
const DOUBLURE := Color("6e2433")
## De combien se plie chaque phalange, doigt ouvert puis fermé (radians).
const PLIS := [[0.16, 1.15], [0.20, 1.45], [0.12, 1.00]]

var cote := "Right"
var _sk: Skeleton3D
var _paume: BoneAttachment3D
var _doigts := {}          # nom du doigt -> [[os, repos, axe] × 3]
var _ferme := {"Index": -1.0, "Middle": -1.0, "Ring": -1.0, "Pinky": -1.0, "Thumb": -1.0}


func preparer(gauche: bool) -> bool:
	cote = "Left" if gauche else "Right"
	var roi := Perso.creer("roi_rene", false)
	if roi == null:
		return false
	var mi: MeshInstance3D = roi.find_children("*", "MeshInstance3D", true, false).filter(func(n: Node) -> bool: return (n as MeshInstance3D).skin != null)[0]
	_sk = roi.find_children("*", "Skeleton3D", true, false)[0]
	for n in roi.find_children("*", "", true, false):
		if n is AnimationPlayer or (n is MeshInstance3D and n != mi):
			n.queue_free()
	_decouper(mi)
	roi.remove_meta("anim")
	add_child(roi)
	_sk.reset_bone_poses()
	# Le repère de la main au repos : vers les doigts, vers l'index, et la paume.
	var poignet := _ou("Hand")
	var doigts := (_ou("HandMiddle1") - poignet).normalized()
	var index := (_ou("HandIndex1") - _ou("HandPinky1"))
	index = (index - doigts * index.dot(doigts)).normalized()
	var paume := doigts.cross(index) if gauche else index.cross(doigts)
	for d in DOIGTS:
		_doigts[d] = _phalanges(d, doigts.cross(paume))
	var pouce := (_ou("HandThumb3") - _ou("HandThumb1")).normalized()
	_doigts["Thumb"] = _phalanges("Thumb", pouce.cross((paume + doigts * 0.35 - index * 0.35).normalized()))
	# Prise OpenXR : -Z du petit doigt vers l'index, X vers le dos de la main droite (la paume de la gauche).
	var main := Basis(paume if gauche else -paume, -doigts, -index)
	var creux := poignet + doigts * poignet.distance_to(_ou("HandMiddle1")) * 0.62 + paume * 0.030
	var vers := Transform3D(Basis(Vector3.RIGHT, PENCHE), Vector3.ZERO) * Transform3D(main.transposed(), main.transposed() * -creux)
	var espace := _sk.transform
	var p := _sk.get_parent()
	while p != roi and p is Node3D:
		espace = (p as Node3D).transform * espace
		p = p.get_parent()
	roi.transform = vers * espace.affine_inverse()
	fermer(0.0, 0.0)
	return true


func _ou(os: String) -> Vector3:
	return _sk.get_bone_global_rest(_sk.find_bone(NOM_OS % [cote, os])).origin


func _phalanges(doigt: String, axe: Vector3) -> Array:
	var res := []
	for k in 3:
		var os := _sk.find_bone(NOM_OS % [cote, "Hand%s%d" % [doigt, k + 1]])
		if os >= 0:
			res.append([os, _sk.get_bone_rest(os).basis.get_rotation_quaternion(), (_sk.get_bone_global_rest(os).basis.orthonormalized().inverse() * axe).normalized()])
	return res


## Ne garde du maillage que la main et l'avant-bras de ce côté.
func _decouper(mi: MeshInstance3D) -> void:
	var garde := {}
	for i in mi.skin.get_bind_count():
		var nom := String(mi.skin.get_bind_name(i))
		if nom == "" and mi.skin.get_bind_bone(i) >= 0:
			nom = _sk.get_bone_name(mi.skin.get_bind_bone(i))
		if nom.begins_with(NOM_OS % [cote, "Hand"]) or nom == NOM_OS % [cote, "ForeArm"]:
			garde[i] = true
	var tout := mi.mesh.surface_get_arrays(0)
	var os: PackedInt32Array = tout[Mesh.ARRAY_BONES]
	var poids: PackedFloat32Array = tout[Mesh.ARRAY_WEIGHTS]
	var sommets: PackedVector3Array = tout[Mesh.ARRAY_VERTEX]
	var par := os.size() / sommets.size()
	# Les sommets sont dans la pose de repos : la main au bout, le coude de l'autre côté.
	var vers_coude := _ou("ForeArm") - _ou("Hand")
	var poignet := _ou("Hand")
	var bons := PackedByteArray()
	bons.resize(sommets.size())
	for s in sommets.size():
		if (sommets[s] - poignet).dot(vers_coude) > MANCHE * vers_coude.length_squared():
			continue
		var somme := 0.0
		for k in par:
			if garde.has(os[s * par + k]):
				somme += poids[s * par + k]
		bons[s] = 1 if somme > 0.5 else 0
	# On renumérote les sommets gardés : le reste du roi ne doit rien coûter au casque.
	var neuf := PackedInt32Array()
	neuf.resize(sommets.size())
	neuf.fill(-1)
	var liste := PackedInt32Array()
	var faces := PackedInt32Array()
	var indices: PackedInt32Array = tout[Mesh.ARRAY_INDEX]
	for f in range(0, indices.size(), 3):
		if bons[indices[f]] and bons[indices[f + 1]] and bons[indices[f + 2]]:
			for k in 3:
				var s := indices[f + k]
				if neuf[s] < 0:
					neuf[s] = liste.size()
					liste.append(s)
				faces.append(neuf[s])
	# Les bords libres, au bout de la manche. On compare les places, pas les numéros : le long d'une couture de la
	# texture, un même point a deux sommets.
	var bords := {}
	for f in range(0, faces.size(), 3):
		for k in 3:
			var a := faces[f + k]
			var b := faces[f + (k + 1) % 3]
			var retour := [sommets[liste[b]], sommets[liste[a]]]
			if bords.has(retour):
				bords.erase(retour)
			else:
				bords[[sommets[liste[a]], sommets[liste[b]]]] = Vector2i(a, b)
	var coupe := bords.values().filter(func(e: Vector2i) -> bool: return (sommets[liste[e.x]] - poignet).dot(vers_coude) > 0.4 * vers_coude.length_squared())
	var m := ArrayMesh.new()
	var huit := Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if par == 8 else 0
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, _garder(tout, liste, faces), [], {}, huit)
	# Une doublure ferme la manche : chaque bord libre rejoint le milieu de la coupe, plus sombre, comme s'il était loin.
	if not coupe.is_empty():
		var tour := PackedInt32Array()
		var milieu := Vector3.ZERO
		var eventail := PackedInt32Array()
		for e in coupe:
			milieu += sommets[liste[e.x]] / coupe.size()
			eventail.append_array([tour.size() + 1, tour.size(), 2 * coupe.size()])
			tour.append_array([liste[e.x], liste[e.y]])
		tour.append(tour[0])
		var fond := _garder(tout, tour, eventail)
		fond[Mesh.ARRAY_VERTEX][tour.size() - 1] = milieu
		var ombre := PackedColorArray()
		ombre.resize(tour.size())
		ombre.fill(DOUBLURE.srgb_to_linear())
		ombre[tour.size() - 1] = Color(0.012, 0.004, 0.006)
		fond[Mesh.ARRAY_COLOR] = ombre
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, fond, [], {}, huit)
	var matiere := mi.get_surface_override_material(0)
	mi.mesh = m
	mi.set_surface_override_material(0, matiere)
	if m.get_surface_count() > 1:
		var sombre := StandardMaterial3D.new()
		sombre.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		sombre.vertex_color_use_as_albedo = true
		mi.set_surface_override_material(1, sombre)


## Les mêmes tableaux, réduits aux sommets de la liste.
static func _garder(tout: Array, liste: PackedInt32Array, faces: PackedInt32Array) -> Array:
	var sommets: int = tout[Mesh.ARRAY_VERTEX].size()
	var res := []
	res.resize(Mesh.ARRAY_MAX)
	res[Mesh.ARRAY_INDEX] = faces
	for genre in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS]:
		var source: Variant = tout[genre]
		if source == null or source.is_empty():
			continue
		var n: int = source.size() / sommets
		var pris: Variant = source.duplicate()
		pris.resize(liste.size() * n)
		for i in liste.size():
			for k in n:
				pris[i * n + k] = source[liste[i] * n + k]
		res[genre] = pris
	return res


## Là où s'accroche ce qu'elle tient, dans le repère de l'os de la main du roi : les places de son modèle valent ici aussi.
func dans_la_paume() -> Node3D:
	if _paume == null:
		_paume = BoneAttachment3D.new()
		_paume.bone_name = NOM_OS % [cote, "Hand"]
		_sk.add_child(_paume)
	return _paume


## `gachette` et `poignee`, de 0 (main ouverte) à 1 (poing fermé).
func fermer(gachette: float, poignee: float) -> void:
	for d in _doigts:
		var vise := gachette if d == "Index" else poignee
		if absf(vise - float(_ferme[d])) < 0.004:
			continue
		_ferme[d] = vise
		for k in (_doigts[d] as Array).size():
			var o: Array = _doigts[d][k]
			var plis: Array = [[0.05, 0.45], [0.08, 0.60], [0.10, 0.70]][k] if d == "Thumb" else PLIS[k]
			_sk.set_bone_pose_rotation(o[0], o[1] * Quaternion(o[2], lerpf(plis[0], plis[1], vise)))
