extends RefCounted
## Les vitraux dessinés d'une salle (outils/vitraux/vitraux.py) : la fiche dit où ils sont, l'atelier a déjà peint au sol la
## couleur qu'ils y jettent. Ceux qui ont un nom restent à part : la quête 6 les réveille un par un.

const DOSSIER := "res://salles/vitraux/"


## Pose les vitraux d'une salle. `couche` : celle des salles, que les lampes des personnages n'éclairent pas. `soleil` : d'où
## il vient (la fiche le dit) ; les vitraux qu'il traverse jettent leur dessin sur le dallage.
static func poser(piece: Node3D, liste: Array, couche: int, soleil := []) -> void:
	if liste.is_empty():
		return
	var s := Vector3(soleil[0], soleil[1], soleil[2]) if soleil.size() == 3 else Vector3.ZERO
	var lots := {}
	for v: Array in liste:                       # [image, nom, coin (3), bas (3), hauteur (3), gauche, haut, droite, bas dans l'image]
		var cle := "%s|%s" % [v[0], v[1]]
		if not lots.has(cle):
			lots[cle] = []
		(lots[cle] as Array).append(v)
	for cle: String in lots:
		var sommets := PackedVector3Array()
		var uv := PackedVector2Array()
		var normales := PackedVector3Array()
		var ordre := PackedInt32Array()
		for v: Array in lots[cle]:
			var o := Vector3(v[2], v[3], v[4])
			var u := Vector3(v[5], v[6], v[7])
			var h := Vector3(v[8], v[9], v[10])
			var k := sommets.size()
			sommets.append_array([o, o + u, o + u + h, o + h])
			uv.append_array([Vector2(v[11], v[14]), Vector2(v[13], v[14]), Vector2(v[13], v[12]), Vector2(v[11], v[12])])
			var n := u.cross(h).normalized()
			normales.append_array([n, n, n, n])
			ordre.append_array([k, k + 2, k + 1, k, k + 3, k + 2])
		var tab := []
		tab.resize(Mesh.ARRAY_MAX)
		tab[Mesh.ARRAY_VERTEX] = sommets
		tab[Mesh.ARRAY_NORMAL] = normales
		tab[Mesh.ARRAY_TEX_UV] = uv
		tab[Mesh.ARRAY_INDEX] = ordre
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, tab)
		var mat := ShaderMaterial.new()
		mat.shader = preload("res://shaders/vitrail.gdshader")
		mat.set_shader_parameter("image", load(DOSSIER + cle.get_slice("|", 0) + ".webp"))
		var mi := MeshInstance3D.new()
		mi.mesh = m
		mi.material_override = mat
		mi.layers = couche
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var nom := cle.get_slice("|", 1)
		mi.name = "Verriere_" + (nom if nom != "" else cle.get_slice("|", 0))
		mi.set_meta("nom", nom)
		mi.set_meta("milieu", (sommets[0] + sommets[2]) * 0.5)
		mi.set_meta("normale", normales[0])
		if nom != "":
			mi.set_meta("baies", lots[cle])
		piece.add_child(mi)
		if s.y < -0.2:
			_jeter(piece, mi, lots[cle], s, mat.get_shader_parameter("image"), couche)


## Un vitrail que le soleil ne traverse jamais jette quand même sa couleur au sol, le jour où il s'éveille : on lui dit vers où.
static func jeter_vers(piece: Node3D, nom: String, vers: Vector3, couche: int) -> void:
	var vitrail := trouver(piece, nom)
	if vitrail == null or vitrail.has_meta("tache"):
		return
	_jeter(piece, vitrail, vitrail.get_meta("baies"), vers, (vitrail.material_override as ShaderMaterial).get_shader_parameter("image"), couche)
	if vitrail.has_meta("tache"):
		(vitrail.get_meta("tache") as Node).set_meta("sans_soleil", true)
		((vitrail.get_meta("tache") as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("jour", 0.0)
		(vitrail.get_meta("tache") as MeshInstance3D).visible = false


## Le dessin d'un vitrail sur le dallage : chaque coin suit le soleil jusqu'au sol.
static func _jeter(piece: Node3D, vitrail: MeshInstance3D, baies: Array, s: Vector3, image: Texture2D, couche: int) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for v: Array in baies:
		var o := Vector3(v[2], v[3], v[4])
		var u := Vector3(v[5], v[6], v[7])
		var h := Vector3(v[8], v[9], v[10])
		# Pas celles que le soleil ne traverse pas, ni les petites roses des voûtes : leur couleur se perd en route.
		if o.y > 20.0 or u.cross(h).normalized().dot(s) < 0.15:
			continue
		var coins := []
		for p: Vector3 in [o, o + u, o + u + h, o + h]:
			coins.append(p - s * (p.y / s.y) + Vector3(0, 0.03, 0))
		var uv := [Vector2(v[11], v[14]), Vector2(v[13], v[14]), Vector2(v[13], v[12]), Vector2(v[11], v[12])]
		var bord := [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
		for k: int in [0, 1, 2, 0, 2, 3]:
			st.set_uv(uv[k])
			st.set_uv2(bord[k])
			st.add_vertex(coins[k])
	var m := st.commit()
	if m.get_surface_count() == 0:
		return
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/tache_vitrail.gdshader")
	mat.set_shader_parameter("image", image)
	var mi := MeshInstance3D.new()
	mi.mesh = m
	mi.material_override = mat
	mi.layers = couche
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.name = String(vitrail.name).replace("Verriere", "Tache")
	mi.add_to_group("taches")
	piece.add_child(mi)
	vitrail.set_meta("tache", mi)


## Le soleil baisse avec l'heure ; sous la pluie, plus de taches. `jour` : la lumière du jour dans la salle (interieurs.gd).
static func regler(piece: Node3D, jour: Vector3, pluie: bool) -> void:
	for mi in piece.get_children():
		if mi is MeshInstance3D and mi.is_in_group("taches"):
			var m := (mi as MeshInstance3D).material_override as ShaderMaterial
			var eveil := float(m.get_shader_parameter("eveil") if m.get_shader_parameter("eveil") != null else 0.0)
			if mi.has_meta("sans_soleil"):
				mi.visible = eveil > 0.0
				continue
			m.set_shader_parameter("jour", 0.12 if pluie and jour.x > 0.3 else clampf(jour.x * 1.1 - 0.1, 0.0, 1.0))
			m.set_shader_parameter("teinte", Vector3(1.0, 0.80, 0.62) if jour.y < jour.x * 0.8 else Vector3.ONE)
			mi.visible = jour.x > 0.1 or eveil > 0.0


## Le vitrail qui porte ce nom, ou rien.
static func trouver(piece: Node3D, nom: String) -> MeshInstance3D:
	return null if piece == null else piece.get_node_or_null(NodePath("Verriere_" + nom)) as MeshInstance3D


## La rose du nord s'allume pétale par pétale, sur le mur et sur le dallage (`k` pétales de faits ; -1 : toute la fenêtre à la fois).
static func petales(vitrail: MeshInstance3D, k: float) -> void:
	if vitrail == null:
		return
	(vitrail.material_override as ShaderMaterial).set_shader_parameter("petales", k)
	if vitrail.has_meta("tache"):
		((vitrail.get_meta("tache") as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("petales", k)


## Allume (ou rendort) un vitrail en douceur. `force` de 0 à 1.
static func eveiller(vitrail: MeshInstance3D, force: float, duree := 1.6) -> void:
	if vitrail == null:
		return
	if vitrail.has_meta("eveil") and (vitrail.get_meta("eveil") as Tween).is_valid():
		(vitrail.get_meta("eveil") as Tween).kill()
	var matieres := [vitrail.material_override]
	if vitrail.has_meta("tache"):
		var tache := vitrail.get_meta("tache") as MeshInstance3D
		tache.visible = tache.visible or force > 0.0
		matieres.append(tache.material_override)
	var depuis: float = matieres[0].get_shader_parameter("eveil") if matieres[0].get_shader_parameter("eveil") != null else 0.0
	if duree <= 0.0 or not vitrail.is_inside_tree():
		for m: ShaderMaterial in matieres:
			m.set_shader_parameter("eveil", force)
		return
	var t := vitrail.create_tween()
	vitrail.set_meta("eveil", t)
	t.tween_method(func(k: float) -> void:
		for m: ShaderMaterial in matieres:
			m.set_shader_parameter("eveil", k), depuis, force, duree).set_trans(Tween.TRANS_SINE)
