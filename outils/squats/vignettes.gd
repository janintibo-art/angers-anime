extends SceneTree
## Photographie les 41 trouvailles avec la vraie matière du jeu, sur fond vide : une image par objet, que vignettes.py
## entoure d'encre et range dans interface/trouvailles.png.
##
##     godot --path . --script res://outils/squats/vignettes.gd -- dossier     (demande un écran)

const COTE := 512


func _initialize() -> void:
	_faire.call_deferred()


func _faire() -> void:
	var dossier := OS.get_cmdline_user_args()[0]
	var trouvailles: GDScript = load("res://scripts/trouvailles.gd")
	var vue := SubViewport.new()
	vue.size = Vector2i(COTE, COTE)
	vue.transparent_bg = true
	vue.own_world_3d = true
	vue.msaa_3d = Viewport.MSAA_4X
	vue.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vue)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 1.0
	cam.position = Vector3(0, 0, 20)
	cam.far = 60.0
	vue.add_child(cam)
	cam.current = true
	for nom in trouvailles.fiches():
		var f: Dictionary = trouvailles.fiche(nom)
		var mi: MeshInstance3D = trouvailles.maille(nom)
		var brille: bool = f.has("lampe") and f["usage"] != "chauffer"
		trouvailles.eclairer(mi, Vector3.ONE * (1.35 if brille else 2.0), Vector3.ONE * (1.0 if brille else 0.45))
		var penche := 0.36
		var tour := 0.52
		if f["pose"] in ["mur", "plafond"]:
			penche = 0.10
			tour = 0.30
		elif f["pose"] == "tapis":
			penche = 0.95
		var base := Basis(Vector3.RIGHT, penche) * Basis(Vector3.UP, tour)
		var r := Rect2()
		var premier := true
		for p in mi.mesh.get_faces():
			var q := base * p
			r = Rect2(q.x, q.y, 0, 0) if premier else r.expand(Vector2(q.x, q.y))
			premier = false
		var echelle := 0.86 / maxf(r.size.x, r.size.y)
		vue.add_child(mi)
		mi.transform = Transform3D(base.scaled(Vector3.ONE * echelle), Vector3(-r.get_center().x, -r.get_center().y, 0) * echelle)
		for k in 4:
			await process_frame
		await RenderingServer.frame_post_draw
		vue.get_texture().get_image().save_png("%s/%s.png" % [dossier, nom])
		mi.free()
	quit()
