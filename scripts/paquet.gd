extends RefCounted
## Un fichier de données rangées par morceaux compressés (outils/relief/poser_ville.py) : une table en JSON,
## puis les morceaux, qu'on lit un à un sans jamais garder le fichier en mémoire.

var table := {}
var _chemin := ""
var _corps := 0


func ouvrir(chemin: String) -> bool:
	var f := FileAccess.open(chemin, FileAccess.READ)
	if f == null:
		push_warning("Données introuvables : " + chemin)
		return false
	var tete := f.get_32()
	var lue: Variant = JSON.parse_string(f.get_buffer(tete).get_string_from_utf8())
	if not lue is Dictionary:
		push_error("Données illisibles : " + chemin)
		return false
	table = lue
	_chemin = chemin
	_corps = 4 + tete
	return true


func contient(rubrique: String, cle: String) -> bool:
	return table.has(rubrique) and (table[rubrique] as Dictionary).has(cle)


## Un morceau déplié. Peut être appelé depuis un fil à part : chaque lecture ouvre le fichier pour elle.
func octets(rubrique: String, cle := "") -> PackedByteArray:
	if not contient(rubrique, cle):
		return PackedByteArray()
	var place: Array = (table[rubrique] as Dictionary)[cle]
	var f := FileAccess.open(_chemin, FileAccess.READ)
	f.seek(_corps + int(place[0]))
	return f.get_buffer(int(place[1])).decompress(int(place[2]), FileAccess.COMPRESSION_ZSTD)


## Un morceau rangé tel quel : une image, qui est déjà compressée.
func octets_bruts(rubrique: String, cle := "") -> PackedByteArray:
	if not contient(rubrique, cle):
		return PackedByteArray()
	var place: Array = (table[rubrique] as Dictionary)[cle]
	var f := FileAccess.open(_chemin, FileAccess.READ)
	f.seek(_corps + int(place[0]))
	return f.get_buffer(int(place[1]))


func json(rubrique: String, cle: String) -> Dictionary:
	var d: Variant = JSON.parse_string(octets(rubrique, cle).get_string_from_utf8())
	return d if d is Dictionary else {}


## Une nappe de triangles colorés, lue à la place `d` : [maillage ou null, place suivante, ce qui est à part].
## `a_part` : les triangles de cette couleur vont dans un maillage à eux (l'eau, vue de loin).
static func nappe(o: PackedByteArray, d: int, avec_uv: bool, a_part := Color.TRANSPARENT) -> Array:
	var nv := o.decode_u32(d)
	var ni := o.decode_u32(d + 4)
	d += 8
	if nv == 0:
		return [null, d, null]
	var t := []
	t.resize(Mesh.ARRAY_MAX)
	t[Mesh.ARRAY_VERTEX] = o.slice(d, d + nv * 12).to_vector3_array()
	d += nv * 12
	t[Mesh.ARRAY_NORMAL] = o.slice(d, d + nv * 12).to_vector3_array()
	d += nv * 12
	t[Mesh.ARRAY_COLOR] = o.slice(d, d + nv * 16).to_color_array()
	d += nv * 16
	t[Mesh.ARRAY_TEX_UV2] = o.slice(d, d + nv * 8).to_vector2_array()
	d += nv * 8
	if avec_uv:
		t[Mesh.ARRAY_TEX_UV] = o.slice(d, d + nv * 8).to_vector2_array()
		d += nv * 8
	var tous := o.slice(d, d + ni * 4).to_int32_array()
	var res := [null, d + ni * 4, null]
	var lots := [tous, PackedInt32Array()]
	if a_part.a > 0.0:
		var couleurs: PackedColorArray = t[Mesh.ARRAY_COLOR]
		var ici := PackedInt32Array()
		var la := PackedInt32Array()
		for i in range(0, tous.size(), 3):
			var c := couleurs[tous[i]]
			var lot := la if absf(c.r - a_part.r) + absf(c.g - a_part.g) + absf(c.b - a_part.b) < 0.004 else ici
			lot.append(tous[i])
			lot.append(tous[i + 1])
			lot.append(tous[i + 2])
		lots = [ici, la]
	for k in 2:
		if not (lots[k] as PackedInt32Array).is_empty():
			t[Mesh.ARRAY_INDEX] = lots[k]
			var m := ArrayMesh.new()
			m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, t)
			res[2 * k] = m
	return res
