extends "res://scripts/jeu_des_fonds.gd"
## L'ardoise effacée. D'abord, c'est le joueur qui tient l'éponge, au bout de la perche du fil : cinq siècles de comptes, et il
## n'en restera rien. Ensuite, tout s'enchaîne. Séraphin rit, la chambre tremble, les planches de 1986 lâchent, il fait jour.

const Mineurs := preload("res://scripts/mineurs.gd")
const Cadreur := preload("res://scripts/cadreur.gd")
## Ce qu'il faut essuyer à la main ; le reste part tout seul.
const ASSEZ := 0.80
## Au bout de combien de secondes sans rien faire le roi essuie tout seul, et à quelle vitesse.
const PATIENCE := 3.5
const ALLURE := 3.6
const TOUT_SEUL := 5.2
const RANG := 0.66
## La grande ardoise : de combien son bord est au-dessus du sol, et où se tient le roi devant elle.
const HAUT := 6.05
const DU_MUR := 0.92
const PERCHE := 1.15
## La place de chacun, dans le repère de la chambre : pendant que l'on essuie, puis au bord du vide.
const DEVANT := {"honorine": [Vector3(5.2, 0, -8.4), Vector3(-1, 0, -0.25)], "seraphin": [Vector3(4.9, 0, -6.9), Vector3(-1, 0, -0.55)], "blondine": [Vector3(5.1, 0, -12.1), Vector3(-1, 0, 0.35)]}
const AU_BORD := {"honorine": [Vector3(12.35, 0, 3.55), Vector3(1, 0, -0.18)], "seraphin": [Vector3(12.2, 0, 4.85), Vector3(1, 0, -0.30)], "blondine": [Vector3(12.75, 0, 0.75), Vector3(1, 0, 0.12)]}
const ROI_AU_BORD := Vector3(12.5, 0, 2.15)
## Le bouchon met ce temps-là à tomber : le bruit de l'eau est à cet endroit du son (bouchon dans sons_des_fonds.py).
const CHUTE := 2.95
const DERIVE := Vector3(1.4, 0, 1.1)
const CAILLOUX := 90

var _compte: Mineurs.Compte
var _mur: Transform3D
var _taille := Vector2.ZERO
var _vise := Vector2.ZERO        # où va l'éponge, en mètres depuis le coin
var _eponge := Vector2.ZERO
var _sans_rien := 0.0
var _seul := 0.0                 # où en est son zigzag, en mètres
var _roi_u := 0.0
var _mot := false
var _objet: Node3D
var _perche: Node3D
var _bruit: AudioStreamPlayer3D
var _essuie := true
var _passer := false
var _scene := {}
var _tremble := 0.0
var _cadre := Transform3D()      # la caméra, avant qu'elle ne tremble
var _pluie: MultiMesh
var _cailloux := []              # [place, vitesse, axe, attente]
var _chute := -1.0
var _bouchon: Node3D
var _planches := []              # [noeud, retard, tourne]
var _jour := 0.0
var _jour_vise := 0.0


func batir() -> void:
	air = ""                      # rien que l'éponge ; la musique attend le jour
	oeil.far = 240.0
	_scene = dessous.textes()["scenes"]["finale"]["noeuds"]
	_jour = float(dessous.morceaux.parts.get("s_chambre", dessous.fonds.PENOMBRE))
	_jour_vise = _jour
	var c: Node3D = dessous.fonds.cour.choses["compte"]
	_compte = c.get_child(0)
	_mur = c.global_transform
	_taille = (_compte.mesh as QuadMesh).size
	_objet = poser("eponge")
	_objet.scale = Vector3.ONE * 1.9
	_perche = poser("balancier")
	_perche.scale = Vector3.ONE * PERCHE
	var seau := poser("seau_eponge")
	seau.global_position = _mur * Vector3(6.6, -HAUT, 1.25)
	_bruit = Sons.attacher("eponge", _objet, 8.0)
	_placer(DEVANT)
	_vise = Vector2(0.9, 0.7)
	_eponge = _vise
	_roi_u = 1.8


func _placer(places: Dictionary) -> void:
	for id: String in places:
		if dessous.fonds.cour.gens.has(id):
			(dessous.fonds.cour.gens[id]["noeud"] as Node3D).global_transform = dessous.fonds.cour.dans("chambre", places[id][0], places[id][1])


func _modele(id: String) -> Node3D:
	return dessous.fonds.cour.gens[id]["modele"]


func commencer() -> void:
	consigne("Souris ou flèches : passer l'éponge sur toute l'ardoise", "Glissez le doigt sur l'ardoise pour l'effacer")
	emmener_le_roi()
	_filmer_le_mur()
	_tenir_l_eponge(0.0)
	if _bruit:
		_bruit.volume_db = -60.0
		_bruit.play()


func appuye() -> void:
	_passer = not _essuie


func _input(event: InputEvent) -> void:
	if en_jeu and _essuie and event is InputEventMouseMotion and _doigts.is_empty():
		_pousser(Vector2(event.relative.x, event.relative.y) * 0.0085)
		get_viewport().set_input_as_handled()
		return
	super(event)


func _pousser(de: Vector2) -> void:
	_vise = (_vise + de).clamp(Vector2(0.10, 0.10), _taille - Vector2(0.10, 0.10))
	_sans_rien = 0.0


func jouer(delta: float) -> void:
	if _essuie:
		_essuyer(delta)
	_vieillir(delta)


# --- L'éponge -----------------------------------------------------------------------------------------------------------------

func _essuyer(delta: float) -> void:
	_sans_rien += delta
	var d := Input.get_vector(&"gauche", &"droite", &"avant", &"arriere")
	if d.length() > 0.2:
		_pousser(d * ALLURE * delta)
	for doigt: Vector2 in _doigts.values():
		# Un peu au-dessus du doigt : on voit ce que l'on fait.
		var p: Variant = Plane(_mur.basis.z, _mur.origin).intersects_ray(oeil.project_ray_origin(doigt), oeil.project_ray_normal(doigt - Vector2(0, 40)))
		if p != null:
			var q := _mur.affine_inverse() * (p as Vector3)
			_vise = Vector2(q.x, -q.y).clamp(Vector2(0.10, 0.10), _taille - Vector2(0.10, 0.10))
			_sans_rien = 0.0
	if _sans_rien > PATIENCE:
		_seul += TOUT_SEUL * delta
		var large := _taille.x - 0.6
		var rang := int(_seul / large)
		var u := fposmod(_seul, large)
		_vise = Vector2(0.3 + (u if rang % 2 == 0 else large - u), 0.35 + RANG * (rang % ceili(_taille.y / RANG)))
	var avant := _eponge
	_eponge = _eponge.lerp(_vise, 1.0 - exp(-14.0 * delta))
	if _eponge.distance_to(avant) > 0.004:
		_compte.essuyer(avant, _eponge)
	if _bruit:
		var v := _eponge.distance_to(avant) / maxf(delta, 0.001)
		_bruit.volume_db = lerpf(_bruit.volume_db, lerpf(-40.0, -4.0, clampf(v / 3.0, 0.0, 1.0)), minf(delta * 8.0, 1.0))
		_bruit.pitch_scale = 0.92 + 0.05 * clampf(v, 0.0, 4.0)
	_tenir_l_eponge(delta)
	if not _mot and _compte.part_essuyee() > 0.30:
		_mot = true
		consigne("", "")
	if _compte.part_essuyee() > ASSEZ:
		_essuie = false
		_derouler()


## Lui au pied du mur, la perche à deux mains, l'éponge au bout.
func _tenir_l_eponge(delta: float) -> void:
	var bout := _mur * Vector3(_eponge.x, -_eponge.y, 0.13)
	_objet.global_transform = Transform3D(_mur.basis.scaled(Vector3.ONE * 1.9), bout)
	var avant := _roi_u
	_roi_u = lerpf(_roi_u, clampf(_eponge.x, 1.7, _taille.x - 0.2), 1.0 - exp(-2.6 * delta))
	var v := (_roi_u - avant) / maxf(delta, 0.001) if delta > 0.0 else 0.0
	var pieds := _mur * Vector3(_roi_u, -HAUT, DU_MUR)
	poser_le_roi(Transform3D(_mur.basis * Basis(Vector3.UP, clampf(-v * 0.35, -0.6, 0.6)), pieds))
	Perso.animer(corps(), absf(v))
	var t := clampf((HAUT - _eponge.y - 1.0) / 5.0, 0.0, 1.0)
	var poing := pieds + _mur.basis * Vector3(0.12, lerpf(1.42, 1.74, t), -0.32)
	var axe := (bout - poing).normalized()
	var haut := _mur.basis.z if absf(axe.y) > 0.5 else Vector3.UP
	var b := Basis(axe, (haut - axe * haut.dot(axe)).normalized(), Vector3.ZERO)
	b.z = b.x.cross(b.y)
	_perche.global_transform = Transform3D(b.scaled(Vector3.ONE * PERCHE), bout - axe * 2.0 * PERCHE + b.y * 0.16 * PERCHE)
	if prises:
		var ici := corps().global_transform.affine_inverse()
		var a := ici.basis * axe
		var bas := ici * (poing - axe * lerpf(0.30, 0.48, t))
		prises.pencher(-0.10 * t)
		prises.tenir("Right", ici * poing, Vector3(-0.75, 0.25, -0.6).slide(a), Vector3(-0.4, 0.0, 0.9), Vector3(0.85, -0.5, 0.2))
		prises.tenir("Left", bas, Vector3(0.75, 0.25, -0.6).slide(a), Vector3(0.4, 0.0, 0.9), Vector3(-0.8, -0.6, 0.2))


func _filmer_le_mur() -> void:
	var milieu := _mur * Vector3(_taille.x * 0.5, -_taille.y * 0.5 - 0.30, 0.0)
	oeil.fov = 50.0
	oeil.look_at_from_position(milieu + _mur.basis.z * 8.4 + Vector3(0, -0.15, 0), milieu)
	_cadre = oeil.global_transform


# --- Et tout s'enchaîne --------------------------------------------------------------------------------------------------------

func _derouler() -> void:
	consigne("", "")
	if _bruit:
		_bruit.stop()
	# Ce qui restait coule tout seul.
	var tw := create_tween()
	tw.tween_method(func(v: float) -> void: _compte.essuyer(Vector2(0, v), Vector2(_taille.x, v), 0.5), 0.0, _taille.y, 1.1)
	tw.tween_method(_compte.secher, 0.0, 1.0, 5.0)
	await _attendre(1.6)
	for n in [_perche, _objet]:
		n.visible = false
	if prises:
		prises.queue_free()
		prises = null
	Perso.tenir(corps(), "repos", 0.3)
	var r: Transform3D = dessous.repere_de("chambre")
	var pieds := r * Vector3(3.0, 0, -8.6)
	poser_le_roi(Transform3D(r.basis * Basis(Vector3.UP, -PI * 0.5 + 0.35), pieds))
	_portrait("honorine", 1.55, 0.35)
	await _replique(0)
	_portrait("seraphin", 1.35, -0.30)
	await _replique(1)
	await _replique(2)
	# Il rit. Cela n'était pas arrivé depuis 1987.
	Sons.jouer("rire_seraphin", 0.0)
	dessous.principal.acteurs.faire(_modele("seraphin"), "rire", 9.0)
	Perso.emotion(_modele("seraphin"), "joie", 9.0)
	_portrait("seraphin", 1.05, 0.25, 0.03)
	await _attendre(2.3)
	Sons.jouer("tremblement", -1.0)
	_tremble = 1.0
	_faire_pleuvoir()
	_cadrer(Vector3(1.9, 2.2, -11.6), Vector3(6.6, 1.25, -7.4), 62.0)
	for id in ["honorine", "blondine"]:
		Perso.emotion(_modele(id), "peur", 7.0)
	await _replique(3)
	await _le_bouchon()
	await _le_jour()
	_portrait_d_edmond()
	await _replique(4)
	_portrait("honorine", 1.5, -0.35)
	await _replique(5)
	Cadreur.filmer(oeil, corps().global_position + Vector3(0, 1.62, 0), -corps().global_basis.z, 1.6, 0.02, 40.0, -1.0)
	_cadre = oeil.global_transform
	Perso.emotion(corps(), "gaie", 6.0)
	await _replique(6)
	_portrait_de_l_echo()
	await _replique(7)
	await _la_fete()
	finir(0)


## Une réplique de la scène « finale », dite et jouée ; appuyer passe à la suivante.
func _replique(k: int) -> void:
	var r: Dictionary = _scene["r%d" % k]
	var phrase := "%s : « %s »" % [r["qui"], r["texte"]]
	_crier(phrase)
	dessous.principal.acteurs.replique(r["qui"], r)
	if r["qui"] == "L'Écho" and dessous.fonds.cour.gens.has("echo"):
		(dessous.fonds.cour.gens["echo"]["modele"] as Mineurs.Visage).mine(String(r.get("humeur", "")))
	await _attendre(1.5 + String(r["texte"]).length() / 15.5)
	dessous.principal.acteurs.se_taire()
	_mots.text = ""
	_voile.hide()


## Laisse passer ce temps, sauf si l'on appuie.
func _attendre(secondes: float) -> void:
	var debut := temps
	_passer = false
	while temps - debut < secondes and not (_passer and temps - debut > 0.5):
		await get_tree().process_frame


func _cadrer(ici: Vector3, vers: Vector3, champ: float) -> void:
	var r: Transform3D = dessous.repere_de("chambre")
	oeil.fov = champ
	oeil.look_at_from_position(r * ici, r * vers)
	_cadre = oeil.global_transform


## Quelqu'un, de près : `cote` en radians, à partir de là où il regarde.
func _portrait(id: String, recul: float, cote: float, haut := 0.06) -> void:
	var g: Dictionary = dessous.fonds.cour.gens[id]
	var n: Node3D = g["noeud"]
	var visage := n.global_position + Vector3(0, float(g["haut"]) - 0.02, 0)
	oeil.fov = 42.0
	oeil.look_at_from_position(visage + n.global_basis.z.rotated(Vector3.UP, cote) * recul + Vector3(0, haut, 0), visage - Vector3(0, 0.12, 0))
	_cadre = oeil.global_transform


func _portrait_d_edmond() -> void:
	var g: Dictionary = dessous.fonds.cour.gens["edmond"]
	var n: Node3D = g["noeud"]
	oeil.fov = 52.0
	oeil.look_at_from_position(n.global_transform * Vector3(1.05, 0.78, 2.5), n.global_transform * Vector3(0.0, 0.85, 0.0))
	_cadre = oeil.global_transform


func _portrait_de_l_echo() -> void:
	oeil.fov = 40.0
	var p: Vector3 = (dessous.fonds.cour.gens["echo"]["noeud"] as Node3D).global_position
	var r: Transform3D = dessous.repere_de("chambre")
	oeil.look_at_from_position(p + r.basis * Vector3(-4.0, -1.0, -21.0), p + Vector3(0, -1.0, 0))
	_cadre = oeil.global_transform


# --- La voûte -------------------------------------------------------------------------------------------------------------------

## Des éclats d'ardoise tombent du plafond, un par un, puis tous ensemble.
func _faire_pleuvoir() -> void:
	_pluie = MultiMesh.new()
	_pluie.transform_format = MultiMesh.TRANSFORM_3D
	_pluie.mesh = Objets.maille("ardoise")
	_pluie.instance_count = CAILLOUX
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = _pluie
	mi.material_override = Objets.matiere()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	piece.add_child(mi)
	mi.global_transform = Transform3D()
	_decor.append(mi)
	var r: Transform3D = dessous.repere_de("chambre")
	for k in CAILLOUX:
		_cailloux.append([r * Vector3(randf_range(1.2, 12.5), 13.0, randf_range(-15.0, 1.0)), 0.0, Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5).normalized(), 5.5 * pow(randf(), 0.7), randf_range(0.18, 0.5)])
		_pluie.set_instance_transform(k, Transform3D(Basis().scaled(Vector3.ONE * 0.001), Vector3(0, -1000, 0)))


func _vieillir(delta: float) -> void:
	# Le tremblement : l'image bouge de deux centimètres, sans jamais pencher ; et pas du tout si l'on a coupé les effets.
	if _tremble > 0.0:
		_tremble = maxf(_tremble - delta / 6.5, 0.0)
		if Qualite.option("effets"):
			var f := 0.022 * smoothstep(0.0, 0.5, _tremble)
			oeil.global_position = _cadre.origin + _cadre.basis * Vector3(sin(temps * 41.0), cos(temps * 53.0), 0) * f
	if _pluie:
		var sol: float = dessous.repere_de("chambre").origin.y
		for k in _cailloux.size():
			var c: Array = _cailloux[k]
			c[3] -= delta
			if c[3] > 0.0:
				continue
			if (c[0] as Vector3).y > sol + 0.02:
				c[1] -= 9.8 * delta
				c[0] = Vector3(c[0].x, maxf(c[0].y + c[1] * delta, sol + 0.02), c[0].z)
				_pluie.set_instance_transform(k, Transform3D(Basis(c[2], temps * 7.0 + k).scaled(Vector3.ONE * c[4]), c[0]))
	if _jour != _jour_vise:
		_jour = move_toward(_jour, _jour_vise, delta * (0.80 if _jour_vise > 1.0 else 0.12))
		dessous.morceaux.parts["s_chambre"] = _jour
		dessous.eclairer()
	if _chute >= 0.0:
		_tomber(delta)


## Trois planches d'abord, puis tout le bouchon. On le suit des yeux jusqu'en bas.
func _le_bouchon() -> void:
	_bouchon = dessous.fonds.cour.choses.get("bouchon")
	if _bouchon == null:
		return
	# De l'autre côté de la corde : d'en deçà, le bord cacherait le lac.
	_cadrer(Vector3(17.2, 2.4, 2.0), Vector3(55.0, 53.2, 0.0), 27.0)
	_tremble = maxf(_tremble, 0.4)
	for k in 7:
		var n := poser("planche")
		n.scale = Vector3.ONE * 1.6
		n.global_transform = _bouchon.global_transform * Transform3D(Basis(Vector3.UP, 1.3 * k).scaled(Vector3.ONE * 1.6), Vector3(2.4 * cos(2.4 * k), -0.1, 2.4 * sin(2.4 * k)))
		n.visible = k < 3
		_planches.append([n, 0.0 if k >= 3 else -1.6 + 0.6 * k, Vector3(randf_range(-2, 2), randf_range(-1, 1), randf_range(-2, 2)), n.global_position])
	_chute = -1.6
	_jour_vise = _jour + 0.05
	var debut := temps
	while temps - debut < 1.6:
		_chute = -1.6 + temps - debut
		for p: Array in _planches:
			_lacher(p, _chute - float(p[1]))
		await get_tree().process_frame
	Sons.jouer("bouchon", 1.0)
	_jour_vise = 0.45
	for p: Array in _planches:
		(p[0] as Node3D).visible = true
	_chute = 0.0
	while _chute >= 0.0 and _chute < CHUTE + 1.7:
		await get_tree().process_frame
	_chute = -1.0


func _lacher(p: Array, t: float) -> void:
	if t <= 0.0:
		return
	var n: Node3D = p[0]
	n.global_position = (p[3] as Vector3) + Vector3(0, -_descente(t), 0)
	n.rotation = (p[2] as Vector3) * t


## De combien on est tombé au bout de `t` secondes : quatre-vingt-seize mètres en moins de trois secondes.
func _descente(t: float) -> float:
	return (Mineurs.PUITS.y - Mineurs.LAC) * pow(clampf(t / CHUTE, 0.0, 1.2), 1.75)


func _tomber(delta: float) -> void:
	_chute += delta
	var lac: Node3D = dessous.morceaux.lac("s_chambre")
	var haut: Vector3 = dessous.repere_de("chambre") * Mineurs.PUITS
	if is_instance_valid(_bouchon) and _bouchon.visible:
		var u := clampf(_chute / CHUTE, 0.0, 1.0)
		var ou: Vector3 = haut + dessous.repere_de("chambre").basis * DERIVE * u + Vector3(0, -_descente(_chute), 0)
		_bouchon.global_position = ou
		_bouchon.rotate_object_local(Vector3.RIGHT, delta * 0.75)
		if ou.y <= lac.niveau:
			_bouchon.visible = false
			lac.eclabousser(Vector3(ou.x, lac.niveau, ou.z), 2.3)
			_tremble = maxf(_tremble, 0.35)
	for p: Array in _planches:
		_lacher(p, _chute - float(p[1]) if float(p[1]) < 0.0 else _chute - 0.10)
		if (p[0] as Node3D).global_position.y < lac.niveau:
			(p[0] as Node3D).visible = false
	# La caméra le suit, et s'ouvre à mesure qu'il approche.
	var vers := haut + Vector3(0, -minf(_descente(maxf(_chute - 0.08, 0.0)), Mineurs.PUITS.y - Mineurs.LAC - 2.0), 0)
	oeil.look_at(vers)
	oeil.fov = lerpf(27.0, 46.0, smoothstep(0.0, CHUTE, _chute))
	_cadre = oeil.global_transform


# --- Le jour ----------------------------------------------------------------------------------------------------------------------

func _le_jour() -> void:
	Sons.jouer("soleil", 0.0)
	dessous.fonds.grand_jour = true
	_jour_vise = dessous.fonds.PLEIN_JOUR
	_placer(AU_BORD)
	var r: Transform3D = dessous.repere_de("chambre")
	poser_le_roi(r * Transform3D(Basis(Vector3.UP, -PI * 0.5), ROI_AU_BORD))
	Perso.tenir(corps(), "regarder", 0.2)
	for id in ["honorine", "blondine"]:
		Perso.emotion(_modele(id), "surprise", 6.0)
	_cadrer(Vector3(8.3, 1.75, 2.6), Vector3(30.0, 5.2, 1.0), 68.0)
	await _attendre(2.4)
	air = "musique_fonds_jour"
	await _attendre(2.8)


## Ils ne savent pas trop quoi faire du soleil. Alors ils applaudissent.
func _la_fete() -> void:
	for id in ["honorine", "seraphin", "blondine"]:
		Perso.emotion(_modele(id), "joie", 12.0)
	dessous.principal.acteurs.faire(_modele("honorine"), "applaudir", 9.0)
	dessous.principal.acteurs.faire(_modele("seraphin"), "rire", 9.0)
	dessous.principal.acteurs.faire(_modele("blondine"), "content", 2.0)
	for id: String in AU_BORD:
		var n: Node3D = dessous.fonds.cour.gens[id]["noeud"]
		n.look_at(n.global_position * 2.0 - Vector3(corps().global_position.x, n.global_position.y, corps().global_position.z))
	_cadrer(Vector3(17.6, 2.1, -3.4), Vector3(12.4, 1.15, 2.7), 50.0)
	var debut := temps
	var de := _cadre.origin
	_passer = false
	while temps - debut < 7.0 and not (_passer and temps - debut > 1.0):
		if temps - debut > 2.2 and temps - debut < 2.3:
			dessous.principal.acteurs.faire(_modele("blondine"), "applaudir", 6.0)
		oeil.global_position = de + _cadre.basis * Vector3(0.12, 0.05, 0.10) * (temps - debut)
		await get_tree().process_frame


func ranger() -> void:
	dessous.principal.acteurs.se_taire()
	super()
