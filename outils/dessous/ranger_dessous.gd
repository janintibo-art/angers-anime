extends SceneTree
## Range les morceaux du dessous sortis de l'atelier (outils/blender/dessous.py) dans dessous/ : un fichier par morceau, qui
## contient le maillage, son image de lumière et ce que l'on y heurte ; et toutes leurs fiches dans dessous/dessous.json.
## godot --headless --path . -s outils/dessous/ranger_dessous.gd -- <dossier des .brut> [noms…]

const DOSSIER := "res://dessous/"


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var dossier: String = args[0]
	var noms := args.slice(1)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DOSSIER))
	PortableCompressedTexture2D.set_keep_all_compressed_buffers(true)
	var fiches := {}
	if FileAccess.file_exists(DOSSIER + "dessous.json"):
		fiches = JSON.parse_string(FileAccess.get_file_as_string(DOSSIER + "dessous.json"))
	var poids := 0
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
		var image := Image.load_from_file(dossier.path_join(nom + ".png"))
		image.convert(Image.FORMAT_RGB8)
		var lumiere := PortableCompressedTexture2D.new()
		lumiere.create_from_image(image, PortableCompressedTexture2D.COMPRESSION_MODE_LOSSLESS)
		var matiere := ShaderMaterial.new()
		matiere.shader = load("res://shaders/dessous.gdshader")
		matiere.set_shader_parameter("lumiere", lumiere)
		m.surface_set_material(0, matiere)
		var sol := ConcavePolygonShape3D.new()
		sol.backface_collision = true
		sol.set_faces(_v3(FileAccess.get_file_as_bytes(dossier.path_join(nom + ".sol"))))
		m.set_meta("sol", sol)
		ResourceSaver.save(m, DOSSIER + nom + ".res", ResourceSaver.FLAG_COMPRESS)
		var fiche: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dossier.path_join(nom + ".json")))
		for vide in ["solides", "colonnes", "sol", "clarte"]:
			fiche.erase(vide)
		fiches[nom] = fiche
		var a := m.get_aabb()
		fiche["boite"] = [snappedf(a.position.x, 0.01), snappedf(a.position.y, 0.01), snappedf(a.position.z, 0.01), snappedf(a.end.x, 0.01), snappedf(a.end.y, 0.01), snappedf(a.end.z, 0.01)]
		poids += FileAccess.get_file_as_bytes(DOSSIER + nom + ".res").size()
	var s := FileAccess.open(DOSSIER + "dessous.json", FileAccess.WRITE)
	s.store_string(JSON.stringify(fiches, "", true))
	s.close()
	print("%d fiches, %.1f Mo de plus ou refaits" % [fiches.size(), poids / 1e6])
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
