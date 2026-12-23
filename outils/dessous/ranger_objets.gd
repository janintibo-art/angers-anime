extends SceneTree
## Range les objets du dessous sortis de l'atelier (outils/blender/objets_dessous.py) dans dessous/objets/.
## godot --headless --path . -s outils/dessous/ranger_objets.gd -- <dossier des .objet> [noms…]

const DOSSIER := "res://dessous/objets/"


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var dossier: String = args[0]
	var noms := args.slice(1)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DOSSIER))
	var combien := 0
	var poids := 0
	for f in DirAccess.get_files_at(dossier):
		if not f.ends_with(".objet") or not (noms.is_empty() or noms.has(f.get_basename())):
			continue
		var d := FileAccess.open(dossier.path_join(f), FileAccess.READ)
		var nb := d.get_32()
		var tri := d.get_32()
		var des_os := d.get_32() == 1
		var t := []
		t.resize(Mesh.ARRAY_MAX)
		t[Mesh.ARRAY_VERTEX] = _v3(d.get_buffer(nb * 12))
		t[Mesh.ARRAY_NORMAL] = _v3(d.get_buffer(nb * 12))
		t[Mesh.ARRAY_CUSTOM0] = d.get_buffer(nb * 12).to_float32_array()
		var teintes := d.get_buffer(nb * 4)
		var couleurs := PackedColorArray()
		couleurs.resize(nb)
		for i in nb:
			couleurs[i] = Color8(teintes[i * 4], teintes[i * 4 + 1], teintes[i * 4 + 2], teintes[i * 4 + 3])
		t[Mesh.ARRAY_COLOR] = couleurs
		# Godot tourne ses triangles dans l'autre sens.
		var index := d.get_buffer(tri * 12).to_int32_array()
		for i in tri:
			var a := index[i * 3 + 1]
			index[i * 3 + 1] = index[i * 3 + 2]
			index[i * 3 + 2] = a
		t[Mesh.ARRAY_INDEX] = index
		if des_os:
			var o := d.get_buffer(nb * 8).to_int32_array()
			var w := d.get_buffer(nb * 8).to_float32_array()
			var os_ := PackedInt32Array()
			var poids_ := PackedFloat32Array()
			for i in nb:
				os_.append_array([o[i * 2], o[i * 2 + 1], 0, 0])
				poids_.append_array([w[i * 2], w[i * 2 + 1], 0.0, 0.0])
			t[Mesh.ARRAY_BONES] = os_
			t[Mesh.ARRAY_WEIGHTS] = poids_
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, t, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		m.resource_name = f.get_basename()
		ResourceSaver.save(m, DOSSIER + f.get_basename() + ".res", ResourceSaver.FLAG_COMPRESS)
		combien += 1
		poids += FileAccess.get_file_as_bytes(DOSSIER + f.get_basename() + ".res").size()
	print("%d objets, %.2f Mo" % [combien, poids / 1e6])
	quit()


func _v3(o: PackedByteArray) -> PackedVector3Array:
	var f := o.to_float32_array()
	var r := PackedVector3Array()
	r.resize(f.size() / 3)
	for i in r.size():
		r[i] = Vector3(f[i * 3], f[i * 3 + 1], f[i * 3 + 2])
	return r
