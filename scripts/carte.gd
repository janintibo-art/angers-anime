extends SubViewportContainer
## La carte du royaume : la ville peinte sur parchemin (donnees/carte.bin), posée sur une table, dans un petit
## monde à elle. On la fait glisser, on l'agrandit ; de près, les maisons se dressent comme dans un livre animé.
## Le roi y marche en pion géant. Les noms et les repères se dessinent par-dessus (carte_noms.gd).

const Paquet := preload("res://scripts/paquet.gd")
const Relief := preload("res://scripts/relief.gd")
const Perso := preload("res://scripts/personnage.gd")
const Noms := preload("res://scripts/carte_noms.gd")
## Où se trouve, à l'écran, ce qui est derrière la caméra.
const AILLEURS := Vector2(-1.0e6, -1.0e6)
const PETITS_MOTS := ["le", "la", "les", "un", "une", "de", "du", "des", "et", "ou", "à", "au", "aux", "en", "sur", "sous", "pour", "par", "sans", "dans", "chez", "qui", "que", "pas", "ne", "très", "plus"]
const Tas := preload("res://scripts/maillage.gd")
const FICHIER := "res://donnees/carte.bin"
const FOV := 32.0
## De combien le relief et les maisons sont exagérés.
const GONFLE := 1.6
const PRES := 220.0              # le plus près : ce que l'écran montre en hauteur, en mètres
const LOIN := 11500.0
## La taille du pion, comparée à ce que montre l'écran.
const TAILLE_DU_ROI := 0.085

## On a touché un point de la carte, sans glisser : où c'est dans la ville, et sur l'écran.
signal touche_en(place: Vector3, pixel: Vector2)

var paquet := Paquet.new()
var noms: Noms
## 0 : la ville ; 1 : la nuit d'en dessous (shaders/carte_dessous.gdshader), et les galeries que le roi connaît par-dessus.
var nuit := 0.0
var centre := Vector2.ZERO       # le point qu'on regarde
var champ := 1600.0              # la hauteur de carte visible, en mètres
var limites := Rect2()
var souple := true               # faux : les mouvements sont immédiats (essais)

var _vue: SubViewport
var _camera: Camera3D
var _vers := Vector2.ZERO
var _champ_vers := 1600.0
var _elan := Vector2.ZERO
var _doigts := {}
var _bouge := 0.0
var _glisse := false
var _sols := {}                  # carreau -> [MeshInstance3D, matière]
var _volumes := {}               # carré -> MeshInstance3D
var _demandes := {}              # clé -> [tâche, résultat]
var _feuille: ImageTexture
var _relief: ImageTexture
var _finesses: Array[PlaneMesh] = []
var _mat_murs: ShaderMaterial
var _mat_encre: ShaderMaterial
var _voile: ColorRect
var _pion: Node3D
var _roi: Node3D
var _t := 0.0
var _regle := {}


func _init() -> void:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_NONE
	mouse_default_cursor_shape = Control.CURSOR_DRAG


## Lit la carte et bâtit sa table. Faux si le fichier manque.
func preparer() -> bool:
	if not paquet.ouvrir(FICHIER):
		return false
	var t := paquet.table
	limites = Rect2(float(t["x0"]), float(t["z0"]), float(t["large"]), float(t["haut"]))
	var leger := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	# Combien de carreaux peints tenir en mémoire, et à partir de quel champ montrer chaque détail.
	_regle = {"carreaux": 16 if leger else 40, "entier": 1300.0 if leger else 2600.0, "peinture": 4200.0 if leger else 6500.0,
		"volumes": 1700.0 if leger else 2600.0, "traits": 1300.0}
	_vue = SubViewport.new()
	_vue.own_world_3d = true
	_vue.msaa_3d = Viewport.MSAA_4X
	_vue.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	add_child(_vue)
	_batir_le_monde()
	_voile = ColorRect.new()
	_voile.set_anchors_preset(Control.PRESET_FULL_RECT)
	_voile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_voile.material = ShaderMaterial.new()
	(_voile.material as ShaderMaterial).shader = preload("res://shaders/carte_dessous.gdshader")
	_voile.visible = false
	add_child(_voile)
	noms = Noms.new()
	noms.carte = self
	noms.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(noms)
	var d := paquet.json("noms", "")
	noms.lieux = d.get("lieux", [])
	noms.rues = d.get("rues", [])
	return true


func boutiques() -> Array:
	var l: Array = paquet.json("boutiques", "").get("boutiques", [])
	for b in l:
		b[3] = _en_minuscules(b[3])
	return l


## Beaucoup d'enseignes sont peintes en capitales ; dans une liste, elles crieraient.
static func _en_minuscules(nom: String) -> String:
	if nom != nom.to_upper():
		return nom
	var mots := nom.to_lower().split(" ")
	for i in mots.size():
		var m := mots[i]
		if m == "dj":
			mots[i] = "DJ"
		elif i == 0 or not m.trim_suffix(",") in PETITS_MOTS:
			var k := m.find("'") + 1 if i > 0 else 0        # « l'Oreiller »
			mots[i] = m.substr(0, k) + m.substr(k, 1).to_upper() + m.substr(k + 1)
	return " ".join(mots)


# --- La table et la feuille ------------------------------------------------------------------------

func _batir_le_monde() -> void:
	var t := paquet.table
	var marge := float(t["marge"])
	var feuille := limites.grow(marge)
	var ciel := WorldEnvironment.new()
	ciel.environment = Environment.new()
	ciel.environment.background_mode = Environment.BG_COLOR
	ciel.environment.background_color = Color(0.05, 0.03, 0.02)
	ciel.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	ciel.environment.ambient_light_color = Color(0.80, 0.78, 0.86)
	ciel.environment.ambient_light_energy = 0.75
	_vue.add_child(ciel)
	var soleil := DirectionalLight3D.new()
	soleil.rotation_degrees = Vector3(-46, 40, 0)
	_vue.add_child(soleil)
	_camera = Camera3D.new()
	_camera.fov = FOV
	_vue.add_child(_camera)
	_camera.make_current()

	var image := Image.new()
	image.load_webp_from_buffer(paquet.octets_bruts("image", "ensemble"))
	image.generate_mipmaps()
	_feuille = ImageTexture.create_from_image(image)
	var h := Image.create_from_data(int(t["colonnes"]), int(t["rangs"]), false, Image.FORMAT_RH, paquet.octets("relief"))
	_relief = ImageTexture.create_from_image(h)

	var table := MeshInstance3D.new()
	var plan := PlaneMesh.new()
	plan.size = Vector2(60000, 60000)
	table.mesh = plan
	table.position = Vector3(feuille.get_center().x, -30.0, feuille.get_center().y)
	var bois := ShaderMaterial.new()
	bois.shader = preload("res://shaders/carte_table.gdshader")
	bois.set_shader_parameter("feuille", Vector4(feuille.position.x, feuille.position.y, feuille.size.x, feuille.size.y))
	table.material_override = bois
	_vue.add_child(table)

	var cote := float(t["carreau"])
	for n in [39, 9]:
		var p := PlaneMesh.new()
		p.size = Vector2(cote, cote)
		p.subdivide_width = n
		p.subdivide_depth = n
		_finesses.append(p)
	for j in int(limites.size.y / cote):
		for i in int(limites.size.x / cote):
			var coin := limites.position + Vector2(i, j) * cote
			_sols[Vector2i(i, j)] = _poser_sol(_finesses[1], coin + Vector2(cote, cote) * 0.5, Vector3(coin.x, coin.y, cote), feuille)
	# Le bord de papier, tout autour : quatre bandes.
	for r in [Rect2(feuille.position, Vector2(feuille.size.x, marge)), Rect2(feuille.position.x, limites.end.y, feuille.size.x, marge),
			Rect2(feuille.position.x, limites.position.y, marge, limites.size.y), Rect2(limites.end.x, limites.position.y, marge, limites.size.y)]:
		var bande := PlaneMesh.new()
		bande.size = r.size
		_poser_sol(bande, r.get_center(), Vector3.ONE, feuille)

	_mat_murs = ShaderMaterial.new()
	_mat_murs.shader = preload("res://shaders/carte_volumes.gdshader")
	_mat_murs.set_shader_parameter("gonfle", GONFLE)
	_mat_encre = _mat_murs.duplicate()
	_mat_encre.set_shader_parameter("encre", true)
	_poser_le_pion()


func _poser_sol(maille: Mesh, milieu: Vector2, place: Vector3, feuille: Rect2) -> Array:
	var m := MeshInstance3D.new()
	m.mesh = maille
	m.position = Vector3(milieu.x, 0, milieu.y)
	m.custom_aabb = AABB(Vector3(-maille.get_aabb().size.x * 0.5, -5, -maille.get_aabb().size.z * 0.5), Vector3(maille.get_aabb().size.x, 140, maille.get_aabb().size.z))
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/carte_sol.gdshader")
	mat.set_shader_parameter("ensemble", _feuille)
	mat.set_shader_parameter("relief", _relief)
	mat.set_shader_parameter("feuille", Vector4(feuille.position.x, feuille.position.y, feuille.size.x, feuille.size.y))
	mat.set_shader_parameter("grille", Vector4(limites.position.x, limites.position.y, float(paquet.table["pas"]), 260.0))
	mat.set_shader_parameter("place", place)
	mat.set_shader_parameter("fondu", 0.0)
	mat.set_shader_parameter("gonfle", GONFLE)
	m.material_override = mat
	_vue.add_child(m)
	return [m, mat]


## Le roi, en pièce de jeu : son vrai modèle, sur un socle tourné.
func _poser_le_pion() -> void:
	_pion = Node3D.new()
	_vue.add_child(_pion)
	var t := Tas.new()
	for e in [[0.50, 0.00, 0.10, 0x3A2A22], [0.44, 0.10, 0.07, 0xC9A860], [0.40, 0.17, 0.06, 0x7D2533]]:
		t.boule(Vector3(0, e[1], 0), Vector3(e[0], e[2], e[0]), Tas.couleur(e[3]), 28, 1, true)
		var d := []
		for k in 28:
			var a := TAU * k / 28.0
			d.append(Vector3(cos(a) * e[0], e[1] + e[2], sin(a) * e[0]))
		for k in 28:
			t.triangle(Vector3(0, e[1] + e[2], 0), d[k], d[(k + 1) % 28], Vector3.UP, Tas.couleur(e[3]), Vector3.UP, Vector3.UP, Vector3.UP)
	var socle := MeshInstance3D.new()
	socle.mesh = t.maillage(false)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/toon_objet.gdshader")
	socle.material_override = mat
	_pion.add_child(socle)
	_roi = Perso.creer("roi_rene")
	if _roi:
		_roi.position.y = 0.23
		_pion.add_child(_roi)
		Perso.jouer(_roi, "repos")


## Où est le roi, et vers où il regarde.
func placer_le_roi(p: Vector3, lacet: float) -> void:
	_pion.position = Vector3(p.x, 0, p.z)
	if _roi:
		_roi.rotation.y = lacet
	_pion.position.y = haut(Vector2(p.x, p.z))


## Descend sous la ville, ou en remonte : `galeries` et `salles` sont des lignes et des contours, `ligne` une voie en pointillés,
## en mètres.
func descendre(oui: bool, galeries := [], salles := [], ligne := PackedVector3Array()) -> void:
	noms.galeries = galeries if oui else []
	noms.salles = salles if oui else []
	noms.ligne = ligne if oui else PackedVector3Array()
	var tw := create_tween()
	tw.tween_method(_assombrir, nuit, 1.0 if oui else 0.0, 0.35 if souple else 0.01)


func _assombrir(k: float) -> void:
	nuit = k
	_voile.visible = k > 0.0
	(_voile.material as ShaderMaterial).set_shader_parameter("force", k)
	_eclairer_le_voile()
	noms.queue_redraw()


func _eclairer_le_voile() -> void:
	if not _voile.visible:
		return
	var m := _voile.material as ShaderMaterial
	m.set_shader_parameter("taille", size)
	m.set_shader_parameter("roi", a_l_ecran(_pion.position + Vector3(0, champ * TAILLE_DU_ROI * 0.6, 0)))
	m.set_shader_parameter("rayon", maxf(size.y * 0.19, 70.0 * pixels_par_metre()))


## La hauteur de la feuille en ce point, comme dans carte_sol.gdshader.
func haut(p: Vector2) -> float:
	var b := minf(minf(p.x - limites.position.x, limites.end.x - p.x), minf(p.y - limites.position.y, limites.end.y - p.y))
	return maxf(Relief.hauteur(p.x, p.y), 0.0) * GONFLE * smoothstep(0.0, 260.0, b)


# --- Regarder -------------------------------------------------------------------------------------------

## Va voir ce point ; `p_champ` : combien de mètres montrer en hauteur (0 : comme maintenant).
func viser(p: Vector2, p_champ := 0.0, tout_de_suite := false) -> void:
	_vers = p.clamp(limites.position, limites.end)
	if p_champ > 0.0:
		_champ_vers = clampf(p_champ, PRES, LOIN)
	_elan = Vector2.ZERO
	if tout_de_suite:
		centre = _vers
		champ = _champ_vers
		_cadrer()


## Grossit ou réduit autour d'un point de l'écran.
func grossir(facteur: float, autour := Vector2(-1, -1)) -> void:
	var avant := _champ_vers
	_champ_vers = clampf(_champ_vers * facteur, PRES, LOIN)
	if autour.x >= 0.0:
		var p := lieu_sous(autour)
		var v := Vector2(p.x, p.z) - centre
		_vers = (_vers + v * (1.0 - _champ_vers / avant)).clamp(limites.position, limites.end)


## De combien la vue est penchée : droite au-dessus de loin, de trois quarts de près.
func _penchant() -> float:
	return deg_to_rad(lerpf(46.0, 66.0, smoothstep(900.0, 7000.0, champ)))


func _cadrer() -> void:
	var a := _penchant()
	var d := champ * 0.5 / tan(deg_to_rad(FOV * 0.5))
	var c := Vector3(centre.x, haut(centre), centre.y)
	_camera.position = c + Vector3(0, sin(a), cos(a)) * d
	_camera.near = maxf(d * 0.05, 1.0)
	_camera.far = d * 6.0 + 4000.0
	_camera.look_at(c, Vector3.FORWARD if a > 1.5 else Vector3.UP)
	RenderingServer.global_shader_parameter_set("champ_carte", champ)
	_pion.scale = Vector3.ONE * champ * TAILLE_DU_ROI
	for m in [_mat_murs, _mat_encre]:
		(m as ShaderMaterial).set_shader_parameter("pion", Vector3(_pion.position.x, _pion.position.z, champ * TAILLE_DU_ROI * 0.5))
	_eclairer_le_voile()
	noms.queue_redraw()


## Le point de la carte sous ce point de l'écran.
func lieu_sous(p: Vector2) -> Vector3:
	var o := _camera.project_ray_origin(p)
	var v := _camera.project_ray_normal(p)
	var y := haut(centre)
	if v.y > -0.02:
		v.y = -0.02
	var ici := o + v * ((y - o.y) / v.y)
	# La feuille a du relief : on remonte ou on descend le regard jusqu'à elle.
	for essai in 5:
		y = lerpf(y, haut(Vector2(ici.x, ici.z)), 0.85)
		ici = o + v * ((y - o.y) / v.y)
	return ici


## Le point de l'écran où se trouve ce lieu.
func a_l_ecran(p: Vector3) -> Vector2:
	return AILLEURS if _camera.is_position_behind(p) else _camera.unproject_position(p)


func pixels_par_metre() -> float:
	return size.y / champ


func _process(delta: float) -> void:
	if not is_visible_in_tree() or _camera == null:
		return
	_t += delta
	if _doigts.is_empty() and _elan.length() > 0.5:
		_vers = (_vers + _elan * delta).clamp(limites.position, limites.end)
		_elan *= exp(-delta * 4.5)
	var k := 1.0 - exp(-delta * 14.0) if souple else 1.0
	if centre.distance_squared_to(_vers) > 0.0001 or absf(champ - _champ_vers) > 0.01:
		centre = centre.lerp(_vers, k)
		champ = lerpf(champ, _champ_vers, k)
		if centre.distance_to(_vers) < champ * 0.0004:
			centre = _vers
		if absf(champ - _champ_vers) < champ * 0.0008:
			champ = _champ_vers
		_cadrer()
	_meubler(delta)


# --- Les carreaux et les maisons -----------------------------------------------------------------------------

## Le morceau de carte à l'écran, un peu élargi.
func _visible(marge: float) -> Rect2:
	var r := Rect2(centre, Vector2.ZERO)
	for q in [Vector2.ZERO, Vector2(size.x, 0), size, Vector2(0, size.y)]:
		var p := lieu_sous(q)
		r = r.expand(Vector2(clampf(p.x, centre.x - champ * 3.0, centre.x + champ * 3.0), clampf(p.z, centre.y - champ * 2.0, centre.y + champ)))
	return r.grow(marge)


func _meubler(delta: float) -> void:
	_recevoir()
	var cote := float(paquet.table["carreau"])
	var r := _visible(0.0)
	var pres := champ < 3600.0
	var voulus := []
	for case in _sols:
		var m: MeshInstance3D = _sols[case][0]
		var mat: ShaderMaterial = _sols[case][1]
		var place := Rect2(limites.position + Vector2(case) * cote, Vector2(cote, cote))
		var vu := r.intersects(place)
		var maille := _finesses[0] if pres and vu else _finesses[1]
		if m.mesh != maille:
			m.mesh = maille
		if vu and champ < float(_regle["peinture"]):
			voulus.append([place.get_center().distance_squared_to(centre), case])
		if m.has_meta("image"):
			var f := float(mat.get_shader_parameter("fondu"))
			var but := 1.0 if champ < float(_regle["peinture"]) * 1.05 else 0.0
			if f != but:
				mat.set_shader_parameter("fondu", move_toward(f, but, delta * 3.0) if souple else but)
	voulus.sort()
	var entier := champ < float(_regle["entier"])
	var gardes := {}
	for k in mini(voulus.size(), int(_regle["carreaux"])):
		var case: Vector2i = voulus[k][1]
		gardes[case] = true
		var m: MeshInstance3D = _sols[case][0]
		var a := int(m.get_meta("image", 0))
		if a < (2 if entier else 1):
			_demander("i%d_%d" % [case.x, case.y], _lire_carreau.bind(case, entier))
	for case in _sols:
		var m: MeshInstance3D = _sols[case][0]
		if m.has_meta("image") and not gardes.has(case) and (champ > float(_regle["peinture"]) * 1.3 or _images() > int(_regle["carreaux"])):
			_oublier_image(case)
	_dresser(delta, r)


func _oublier_image(case: Vector2i) -> void:
	(_sols[case][0] as MeshInstance3D).remove_meta("image")
	(_sols[case][1] as ShaderMaterial).set_shader_parameter("fondu", 0.0)
	(_sols[case][1] as ShaderMaterial).set_shader_parameter("carreau", null)


## Livre refermé : les carreaux, les maisons et l'image de la vue rendent leur mémoire, 75 Mo sur un téléphone.
func ranger() -> void:
	if _vue == null:
		return
	for case in _sols:
		if (_sols[case][0] as MeshInstance3D).has_meta("image"):
			_oublier_image(case)
	for case in _volumes:
		_volumes[case].queue_free()
	_volumes.clear()
	stretch = false
	_vue.size = Vector2i(2, 2)


## Livre rouvert : la vue reprend sa taille, le reste revient à mesure qu'on regarde.
func deplier() -> void:
	stretch = true


func _images() -> int:
	var n := 0
	for case in _sols:
		if (_sols[case][0] as MeshInstance3D).has_meta("image"):
			n += 1
	return n


## Les maisons se dressent quand on s'approche, et se couchent quand on s'éloigne.
func _dresser(delta: float, r: Rect2) -> void:
	var cote := float(paquet.table["carre"])
	var debout := champ < float(_regle["volumes"])
	if debout:
		var a := ((r.position - limites.position) / cote).floor()
		var b := ((r.end - limites.position) / cote).floor()
		var liste := []
		for i in range(int(a.x), int(b.x) + 1):
			for j in range(int(a.y), int(b.y) + 1):
				var case := Vector2i(i, j)
				if not _volumes.has(case) and paquet.contient("volume", "%d_%d" % [i, j]):
					liste.append([(limites.position + (Vector2(case) + Vector2(0.5, 0.5)) * cote).distance_squared_to(centre), case])
		liste.sort()
		for k in mini(liste.size(), 6):
			var case: Vector2i = liste[k][1]
			_demander("v%d_%d" % [case.x, case.y], _lire_volume.bind(case))
	for case in _volumes.keys():
		var m: MeshInstance3D = _volumes[case]
		var milieu := Vector2(m.position.x, m.position.z)
		var ici := debout and r.grow(cote).has_point(milieu)
		var y := m.scale.y
		var but := 1.0 if ici else 0.0
		if y != but:
			var k := move_toward(float(m.get_meta("leve")), but, delta * 2.2) if souple else but
			m.set_meta("leve", k)
			# On dépasse un peu la bonne hauteur avant d'y revenir.
			m.scale.y = maxf(ease(k, 0.4) + sin(k * PI) * 0.18 * k, 0.002)
			if k == but:
				m.scale.y = maxf(but, 0.002)
			if k == 0.0:
				m.queue_free()
				_volumes.erase(case)


func _demander(cle: String, travail: Callable) -> void:
	if _demandes.has(cle) or _demandes.size() >= 6:
		return
	var res := {}
	_demandes[cle] = [WorkerThreadPool.add_task(func() -> void: res["rendu"] = travail.call(), false, "Carte"), res]


func _recevoir() -> void:
	var fin := Time.get_ticks_usec() + 4000
	for cle in _demandes.keys():
		var d: Array = _demandes[cle]
		if souple and not WorkerThreadPool.is_task_completed(d[0]):
			continue
		WorkerThreadPool.wait_for_task_completion(d[0])
		_demandes.erase(cle)
		var r: Array = d[1].get("rendu", [])
		if r.size() == 3:
			_poser_image(r[0], r[1], r[2])
		elif r.size() == 2:
			_poser_volume(r[0], r[1])
		if souple and Time.get_ticks_usec() > fin:
			break


## Tout ce qu'on voit d'ici est-il arrivé ? (Essais et images fixes.)
func attendre() -> void:
	souple = false
	for k in 60:
		_meubler(1.0)
		if _demandes.is_empty():
			break
		_recevoir()
	_meubler(1.0)
	souple = true


func _lire_carreau(case: Vector2i, entier: bool) -> Array:
	var im := Image.new()
	im.load_webp_from_buffer(paquet.octets_bruts("image", "%d_%d" % [case.x, case.y]))
	if not entier:
		im.shrink_x2()
	im.generate_mipmaps()
	return [case, im, entier]


func _poser_image(case: Vector2i, im: Image, entier: bool) -> void:
	var m: MeshInstance3D = _sols[case][0]
	if int(m.get_meta("image", 0)) > (2 if entier else 1):
		return
	m.set_meta("image", 2 if entier else 1)
	(_sols[case][1] as ShaderMaterial).set_shader_parameter("carreau", ImageTexture.create_from_image(im))


func _lire_volume(case: Vector2i) -> Array:
	var o := paquet.octets("volume", "%d_%d" % [case.x, case.y])
	var nv := o.decode_u32(0)
	var nt := o.decode_u32(4)
	var nl := o.decode_u32(8)
	var t := []
	t.resize(Mesh.ARRAY_MAX)
	var d := 12
	t[Mesh.ARRAY_VERTEX] = o.slice(d, d + nv * 12).to_vector3_array()
	d += nv * 12
	t[Mesh.ARRAY_TEX_UV] = o.slice(d, d + nv * 8).to_vector2_array()
	d += nv * 8
	t[Mesh.ARRAY_INDEX] = o.slice(d, d + nt * 4).to_int32_array()
	d += nt * 4
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, t)
	if nl > 0:
		t[Mesh.ARRAY_INDEX] = o.slice(d, d + nl * 4).to_int32_array()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, t)
	return [case, m]


func _poser_volume(case: Vector2i, maille: ArrayMesh) -> void:
	if _volumes.has(case):
		return
	var cote := float(paquet.table["carre"])
	var m := MeshInstance3D.new()
	m.mesh = maille
	m.set_surface_override_material(0, _mat_murs)
	if maille.get_surface_count() > 1:
		m.set_surface_override_material(1, _mat_encre)
	var milieu := limites.position + (Vector2(case) + Vector2(0.5, 0.5)) * cote
	m.position = Vector3(milieu.x, 0, milieu.y)
	var b := maille.get_aabb()
	m.custom_aabb = AABB(b.position - Vector3(0, 5, 0), b.size + Vector3(0, 130, 0))
	m.scale.y = 0.002
	m.set_meta("leve", 0.0)
	_vue.add_child(m)
	_volumes[case] = m


# --- Les doigts et la souris ---------------------------------------------------------------------------------

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
			grossir(0.82, e.position)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
			grossir(1.22, e.position)
		elif e.button_index == MOUSE_BUTTON_LEFT:
			_poser_doigt(0, e.position, e.pressed)
			if e.double_click:
				grossir(0.5, e.position)
		accept_event()
	elif e is InputEventMouseMotion and _doigts.has(0) and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
		_glisser(0, e.position)
		accept_event()
	elif e is InputEventScreenTouch:
		_poser_doigt(e.index + 1, e.position, e.pressed)
		if e.double_tap and e.pressed:
			grossir(0.5, e.position)
		accept_event()
	elif e is InputEventScreenDrag:
		_glisser(e.index + 1, e.position)
		accept_event()
	elif e is InputEventMagnifyGesture:
		grossir(1.0 / maxf(e.factor, 0.1), e.position)
		accept_event()


func _poser_doigt(qui: int, ou: Vector2, pose: bool) -> void:
	if pose:
		if _doigts.is_empty():
			_bouge = 0.0
			_glisse = false
			_elan = Vector2.ZERO
			_vers = centre
			_champ_vers = champ
		_doigts[qui] = ou
		if _doigts.size() > 1:
			_glisse = true
		return
	if not _doigts.has(qui):
		return
	_doigts.erase(qui)
	if _doigts.is_empty() and not _glisse:
		_elan = Vector2.ZERO
		touche_en.emit(lieu_sous(ou), ou)


func _glisser(qui: int, ou: Vector2) -> void:
	if not _doigts.has(qui):
		return
	var avant: Vector2 = _doigts[qui]
	_bouge += avant.distance_to(ou)
	if _bouge > 12.0:
		_glisse = true
	if not _glisse:
		return
	if _doigts.size() >= 2:
		# Deux doigts : ils s'écartent, la carte grossit ; ils avancent ensemble, elle suit.
		var autre: Vector2 = Vector2.ZERO
		for k in _doigts:
			if k != qui:
				autre = _doigts[k]
				break
		var d0 := maxf(avant.distance_to(autre), 20.0)
		var d1 := maxf(ou.distance_to(autre), 20.0)
		grossir(d0 / d1, (ou + autre) * 0.5)
		_deplacer((avant - ou) * 0.5)
	else:
		_deplacer(avant - ou)
	_doigts[qui] = ou


func _deplacer(pixels: Vector2) -> void:
	var m := pixels / pixels_par_metre()
	m.y /= maxf(sin(_penchant()), 0.4)
	_vers = (_vers + m).clamp(limites.position, limites.end)
	centre = _vers
	_elan = _elan.lerp(m / maxf(get_process_delta_time(), 0.004), 0.35).limit_length(champ * 3.0)
	_cadrer()


func _exit_tree() -> void:
	for cle in _demandes:
		WorkerThreadPool.wait_for_task_completion(_demandes[cle][0])
	_demandes.clear()
