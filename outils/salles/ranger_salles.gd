extends SceneTree
## Range les salles sorties de l'atelier (outils/blender/salles.py) dans salles/ : un maillage par salle, et leurs fiches.
## godot --headless --path . -s outils/salles/ranger_salles.gd -- <dossier des .brut> [noms…]

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var dossier: String = args[0]
	var noms := args.slice(1)
	var fiches := {}
	if FileAccess.file_exists("res://salles/salles.json"):
		fiches = JSON.parse_string(FileAccess.get_file_as_string("res://salles/salles.json"))
	for f in DirAccess.get_files_at(dossier):
		if not f.ends_with(".brut") or not (noms.is_empty() or noms.has(f.get_basename())):
			continue
		var nom := f.get_basename()
		var d := FileAccess.open(dossier.path_join(f), FileAccess.READ)
		var nb := d.get_32()
		var tri := d.get_32()
		var t := []
		t.resize(Mesh.ARRAY_MAX)
		t[Mesh.ARRAY_VERTEX] = _v3(d.get_buffer(nb * 12))
		t[Mesh.ARRAY_NORMAL] = _v3(d.get_buffer(nb * 12))
		var teintes := d.get_buffer(nb * 4)
		var couleurs := PackedColorArray()
		couleurs.resize(nb)
		for i in nb:
			couleurs[i] = Color8(teintes[i * 4], teintes[i * 4 + 1], teintes[i * 4 + 2], teintes[i * 4 + 3])
		t[Mesh.ARRAY_COLOR] = couleurs
		t[Mesh.ARRAY_TEX_UV] = _v2(d.get_buffer(nb * 8))
		t[Mesh.ARRAY_TEX_UV2] = _v2(d.get_buffer(nb * 8))
		t[Mesh.ARRAY_CUSTOM0] = d.get_buffer(nb * 4)
		t[Mesh.ARRAY_CUSTOM1] = d.get_buffer(nb * 4)
		t[Mesh.ARRAY_INDEX] = d.get_buffer(tri * 12).to_int32_array()
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, t, [], {}, (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT))
		m.resource_name = nom
		ResourceSaver.save(m, "res://salles/%s.res" % nom, ResourceSaver.FLAG_COMPRESS)
		var image := ProjectSettings.globalize_path("res://salles/%s.png" % nom)
		if FileAccess.file_exists(dossier.path_join(nom + ".png")):
			DirAccess.copy_absolute(dossier.path_join(nom + ".png"), image)
		else:                                    # tout est aux sommets
			for f2: String in [image, image + ".import"]:
				if FileAccess.file_exists(f2):
					DirAccess.remove_absolute(f2)
		fiches[nom] = JSON.parse_string(FileAccess.get_file_as_string(dossier.path_join(nom + ".json")))
		print("%s : %d triangles, %d Ko" % [nom, tri, FileAccess.get_file_as_bytes("res://salles/%s.res" % nom).size() / 1024])
	var s := FileAccess.open("res://salles/salles.json", FileAccess.WRITE)
	s.store_string(JSON.stringify(fiches, "", true))
	s.close()
	quit()


func _v3(o: PackedByteArray) -> PackedVector3Array:
	var f := o.to_float32_array()
	var r := PackedVector3Array()
	r.resize(f.size() / 3)
	for i in r.size():
		r[i] = Vector3(f[i * 3], f[i * 3 + 1], f[i * 3 + 2])
	return r


func _v2(o: PackedByteArray) -> PackedVector2Array:
	var f := o.to_float32_array()
	var r := PackedVector2Array()
	r.resize(f.size() / 2)
	for i in r.size():
		r[i] = Vector2(f[i * 2], f[i * 2 + 1])
	return r
