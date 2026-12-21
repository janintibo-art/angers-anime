extends RefCounted
## Décor modelé dans Blender (dossier modeles/, fabriqué par outils/blender/decor.py).
## Transforme un fichier glTF en maillage du jeu : couleurs de sommet, et normales
## lissées rangées dans CUSTOM0 pour le contour, comme les maillages de maillage.gd.

const DOSSIER := "res://modeles/"
const BLANC := Color(1, 1, 1)
const MAGENTA := Color(1, 0, 1)

static var _cache := {}


static func existe(nom: String) -> bool:
	return ResourceLoader.exists(DOSSIER + nom + ".glb")


## Tableaux bruts du modèle (sommets, normales, couleurs, indices), lus une seule fois.
static func _lire(nom: String) -> Array:
	if _cache.has(nom):
		return _cache[nom]
	var res := []
	if existe(nom):
		var scene := load(DOSSIER + nom + ".glb") as PackedScene
		if scene:
			var racine := scene.instantiate()
			var v := PackedVector3Array()
			var n := PackedVector3Array()
			var c := PackedColorArray()
			var idx := PackedInt32Array()
			for noeud in racine.find_children("*", "MeshInstance3D", true, false):
				var mi := noeud as MeshInstance3D
				var t := Transform3D.IDENTITY
				var p: Node = mi
				while p != null and p is Node3D:
					t = (p as Node3D).transform * t
					p = p.get_parent()
				for s in mi.mesh.get_surface_count():
					var a := mi.mesh.surface_get_arrays(s)
					var sv: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
					var sn: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
					var base := v.size()
					for i in sv.size():
						v.append(t * sv[i])
						n.append((t.basis * sn[i]).normalized())
					if a[Mesh.ARRAY_COLOR] != null:
						c.append_array(a[Mesh.ARRAY_COLOR])
					else:
						for i in sv.size():
							c.append(BLANC)
					if a[Mesh.ARRAY_INDEX] != null:
						for i in (a[Mesh.ARRAY_INDEX] as PackedInt32Array):
							idx.append(base + i)
					else:
						for i in sv.size():
							idx.append(base + i)
			racine.free()
			# Normales lissées par position, pour que le contour ne se déchire pas aux arêtes vives.
			var somme := {}
			for i in v.size():
				var cle := Vector3i(roundi(v[i].x * 500.0), roundi(v[i].y * 500.0), roundi(v[i].z * 500.0))
				somme[cle] = somme.get(cle, Vector3.ZERO) + n[i]
			var lisse := PackedFloat32Array()
			lisse.resize(v.size() * 3)
			for i in v.size():
				var cle := Vector3i(roundi(v[i].x * 500.0), roundi(v[i].y * 500.0), roundi(v[i].z * 500.0))
				var m: Vector3 = (somme[cle] as Vector3).normalized()
				lisse[i * 3] = m.x
				lisse[i * 3 + 1] = m.y
				lisse[i * 3 + 2] = m.z
			res = [v, n, c, idx, lisse]
	_cache[nom] = res
	return res


## Maillage prêt pour le shader toon, ou null si le modèle manque.
## `remplacements` : couleur repère -> couleur voulue (blanc = carrosserie, magenta = ligne de tram).
## `angle` tourne le modèle autour de la verticale.
## `partie` : 0 tout, 1 seulement les faces neutres (blanc ou gris : feuillage à teinter),
## 2 seulement les faces colorées (troncs, qui ne doivent pas prendre la teinte du feuillage).
static func maillage(nom: String, remplacements := {}, angle := 0.0, partie := 0) -> ArrayMesh:
	var brut := _lire(nom)
	if brut.is_empty():
		return null
	var v: PackedVector3Array = brut[0]
	var n: PackedVector3Array = brut[1]
	var c: PackedColorArray = brut[2]
	var lisse: PackedFloat32Array = brut[4]
	if angle != 0.0:
		var b := Basis(Vector3.UP, angle)
		v = v.duplicate()
		n = n.duplicate()
		lisse = lisse.duplicate()
		for i in v.size():
			v[i] = b * v[i]
			n[i] = b * n[i]
			var l := b * Vector3(lisse[i * 3], lisse[i * 3 + 1], lisse[i * 3 + 2])
			lisse[i * 3] = l.x
			lisse[i * 3 + 1] = l.y
			lisse[i * 3 + 2] = l.z
	if not remplacements.is_empty():
		c = c.duplicate()
		for i in c.size():
			for repere in remplacements:
				var r: Color = repere
				if absf(c[i].r - r.r) < 0.02 and absf(c[i].g - r.g) < 0.02 and absf(c[i].b - r.b) < 0.02:
					c[i] = remplacements[repere]
					break
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_COLOR] = c
	var uv := PackedVector2Array()
	uv.resize(v.size())
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv
	var idx: PackedInt32Array = brut[3]
	if partie != 0:
		var garde := PackedInt32Array()
		var cb: PackedColorArray = brut[2]
		for i in range(0, idx.size(), 3):
			var col := cb[idx[i]]
			var neutre := maxf(col.r, maxf(col.g, col.b)) - minf(col.r, minf(col.g, col.b)) < 0.03
			if neutre == (partie == 1):
				garde.append(idx[i])
				garde.append(idx[i + 1])
				garde.append(idx[i + 2])
		idx = garde
		if idx.is_empty():
			return null
	arrays[Mesh.ARRAY_INDEX] = idx
	arrays[Mesh.ARRAY_CUSTOM0] = lisse
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return m
