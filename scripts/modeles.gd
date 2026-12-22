extends RefCounted
## Décor modelé dans Blender (dossier modeles/, fabriqué par outils/blender/decor.py).
## Transforme un fichier glTF en maillage du jeu : couleurs de sommet, et normales
## lissées rangées dans CUSTOM0 pour le contour, comme les maillages de maillage.gd.

const DOSSIER := "res://modeles/"
const BLANC := Color(1, 1, 1)
const MAGENTA := Color(1, 0, 1)
## Couleurs que tous les véhicules partagent (outils/blender/decor.py et transports.py).
const PHARE := 0xFFF8DC
const FEU := 0xC8302C
const LANTERNE := 0xFFF1BE
const VITRE := 0x2B3A52
const ENJOLIVEUR := 0xB8BCC6
const AMBRE := 0xF2A33A
## Les longues voitures à passagers : la hauteur du bas de leurs vitres, et de combien leur conducteur est décalé.
const RAMES := {"tram_tete": [1.65, 0.0], "tram_milieu": [1.65, 0.0], "transport_bus": [1.38, -0.62],
	"transport_train_tete": [1.95, 0.0], "transport_train_milieu": [1.95, 0.0]}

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


## Un véhicule pour vehicule.gdshader : le même maillage, dont UV dit ce qui est vitre, roue ou feu (voir ce shader).
static func vehicule(nom: String, remplacements := {}, eclaires := {}) -> ArrayMesh:
	var m := maillage(nom, remplacements, 0.0, eclaires)
	if m == null:
		return null
	if not _organes.has(nom):
		_organes[nom] = _reperer(nom)
	var arrays := m.surface_get_arrays(0)
	arrays[Mesh.ARRAY_TEX_UV] = _organes[nom]
	var res := ArrayMesh.new()
	res.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return res


static var _organes := {}


## Retrouve les organes d'un véhicule à leurs couleurs, et les mesure.
static func _reperer(nom: String) -> PackedVector2Array:
	var v: PackedVector3Array = _lire(nom)[0]
	var c: PackedColorArray = _lire(nom)[2]
	var uv := PackedVector2Array()
	uv.resize(v.size())
	var vitres := AABB()
	var essieux: Array[Vector2] = []          # hauteur et place de chaque essieu
	var feux := 0.0
	for i in v.size():
		if meme_couleur(c[i], _lineaire(VITRE)):
			vitres = AABB(v[i], Vector3.ZERO) if vitres.size == Vector3.ZERO and vitres.position == Vector3.ZERO else vitres.expand(v[i])
		elif meme_couleur(c[i], _lineaire(PHARE)) or meme_couleur(c[i], _lineaire(FEU)):
			feux = maxf(feux, absf(v[i].x))
		elif meme_couleur(c[i], _lineaire(ENJOLIVEUR)) and v[i].y < 1.0 and not essieux.any(func(e): return absf(e.y - v[i].z) < 0.7):
			var roue := AABB(v[i], Vector3.ZERO)
			for j in v.size():
				if meme_couleur(c[j], _lineaire(ENJOLIVEUR)) and v[j].y < 1.0 and absf(v[j].z - v[i].z) < 0.7:
					roue = roue.expand(v[j])
			essieux.append(Vector2(roue.get_center().y, roue.get_center().z))
	for i in v.size():
		if meme_couleur(c[i], _lineaire(VITRE)):
			if RAMES.has(nom):
				uv[i] = Vector2(1.0 + float(RAMES[nom][0]) * 0.1, RAMES[nom][1])
			else:
				uv[i] = Vector2(2.0 + (vitres.position.y + vitres.size.y * 0.56) * 0.1, vitres.position.z + 0.98)
		elif meme_couleur(c[i], _lineaire(ENJOLIVEUR)) and v[i].y < 1.0:
			for e in essieux:
				if absf(e.y - v[i].z) < 0.7:
					uv[i] = Vector2(3.0 + e.x * 0.1, e.y)
		elif meme_couleur(c[i], _lineaire(PHARE)) or meme_couleur(c[i], _lineaire(FEU)):
			uv[i] = Vector2(4.0 + (feux - 0.11) * 0.1, 0.0 if meme_couleur(c[i], _lineaire(PHARE)) else 1.0)
		elif meme_couleur(c[i], _lineaire(AMBRE)):
			uv[i] = Vector2(4.0, 2.0)
	return uv


static func meme_couleur(a: Color, b: Color) -> bool:
	return absf(a.r - b.r) < 0.007 and absf(a.g - b.g) < 0.007 and absf(a.b - b.b) < 0.007


## Ce qui s'allume la nuit : couleur du modèle -> opacité, que lit toon.gdshader (0,60 : brille de sa
## propre couleur ; 0,68 : vitre éclairée du dedans).
static func lumieres(teintes: Array, vitres := false) -> Dictionary:
	var res := {}
	for t in teintes:
		res[_lineaire(t)] = 0.60
	if vitres:
		res[_lineaire(VITRE)] = 0.68
	return res


static func _lineaire(hex: int) -> Color:
	return Color8((hex >> 16) & 255, (hex >> 8) & 255, hex & 255).srgb_to_linear()


## Maillage prêt pour le shader toon, ou null si le modèle manque.
## `remplacements` : couleur repère -> couleur voulue (blanc = carrosserie, magenta = ligne de tram).
## `angle` tourne le modèle autour de la verticale.
## `eclaires` : les couleurs qui s'allument la nuit (voir `lumieres`).
static func maillage(nom: String, remplacements := {}, angle := 0.0, eclaires := {}) -> ArrayMesh:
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
	if not eclaires.is_empty():
		c = c.duplicate()
		var origine: PackedColorArray = brut[2]
		for i in c.size():
			for teinte in eclaires:
				if meme_couleur(origine[i], teinte):
					c[i].a = eclaires[teinte]
					break
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_COLOR] = c
	var uv := PackedVector2Array()
	uv.resize(v.size())
	arrays[Mesh.ARRAY_TEX_UV2] = uv
	arrays[Mesh.ARRAY_TEX_UV] = uv
	var idx: PackedInt32Array = brut[3]
	arrays[Mesh.ARRAY_INDEX] = idx
	arrays[Mesh.ARRAY_CUSTOM0] = lisse
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return m
