extends CanvasLayer
## L'appel des quarante : il en manque cinq. Quatre se cachent dans la mansarde de Lucien ; le cinquième est assis sur la
## tête du roi depuis le début, tout le monde le voit sauf lui. Ce jeu-là se joue à pied et à l'oreille : à tour de rôle,
## chacun fait « crou » et sort la tête un instant. On ne perd pas, et personne n'est pressé.

signal fini(resultat: int)

const Apparence := preload("res://scripts/apparence.gd")
const Decors := preload("res://scripts/decors_quetes.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
const Perso := preload("res://scripts/personnage.gd")
const Pigeonnier := preload("res://scripts/pigeonnier.gd")
const Sons := preload("res://scripts/sons.gd")

## Où l'on peut regarder : [le verbe, ce qu'il vise].
const ENDROITS := {"baignoire": ["regarder", "dans la baignoire"], "sacoche": ["fouiller", "la sacoche"], "horloge": ["écouter", "l'horloge"], "soupiere": ["regarder", "dans la soupière"],
	"oreiller": ["soulever", "l'oreiller"], "malle": ["entrouvrir", "la malle des postes"], "manteau": ["fouiller", "le portemanteau"]}
## Là où il n'y a personne, mais où quelqu'un a son mot à dire (mesures de la pièce).
const VIDES := {"oreiller": [6.9, 0.6, 4.45], "malle": [1.55, 0.5, 0.85], "manteau": [0.78, 0.9, 3.86]}
## De combien chacun se retire dans sa cachette, et vers où il regarde quand il en sort.
const RETRAITS := {"baignoire": [Vector3(0, -0.24, 0), 2.7], "sacoche": [Vector3(0, -0.24, 0), 0.5], "horloge": [Vector3(-0.30, 0, 0), -PI / 2.0], "soupiere": [Vector3(0, -0.24, 0), 0.4]}
## Au bout de tant de secondes sans en trouver, les « crou » s'écrivent dans l'air.
const PATIENCE := 12.0
const VOL := 1.7
const CORPS := 0.30                # place que prend un convive

var logis: Node3D
var soiree: Node3D
var piece: Node3D
var restants: Array[String] = []   # les cachettes encore pleines
var _oiseaux := {}                 # cachette -> le pigeon
var _places := []                  # les casiers vides, dans l'ordre où l'on rentre
var _obstacles: StaticBody3D
var _compte: Label
var _prochain := 1.2
var _depuis := 0.0
var _fini := false


func preparer(p_logis: Node3D, p_soiree: Node3D) -> void:
	logis = p_logis
	soiree = p_soiree
	piece = soiree.piece
	var fiche: Dictionary = soiree.salle
	for ou in fiche["cachettes"]:
		var p: MeshInstance3D = Interieurs.objet("lucien_pigeon")
		p.add_to_group("cuits")
		p.rotation.y = RETRAITS[ou][1]
		p.visible = false
		piece.add_child(p)
		_oiseaux[ou] = p
		restants.append(ou)
	restants.shuffle()
	_places = (logis.objet("lucien", "pigeonnier") as Pigeonnier).absents()
	for ou in ENDROITS:
		_ouvrir(ou, true)
	logis.interieurs.regler_heure(logis.interieurs.dedans)
	logis.interieurs.verrou = "pigeons"
	_barrer_les_convives()
	_compte = Label.new()
	_compte.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_compte.offset_top = 22.0
	_compte.offset_bottom = 66.0
	_compte.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Apparence.sur_l_image(_compte, 26)
	add_child(_compte)
	_compter()
	soiree._placer("debout")
	logis.histoire.rendre_la_main()
	logis.histoire._alleger(true)
	for c in soiree.convives.values():
		Perso.regarder(c.modele, logis.tete_du_roi())


func _ouvrir(ou: String, oui: bool) -> void:
	var n: Node3D = logis.histoire.pnj.get("logis_lucien_" + ou)
	if n:
		n.visible = oui


## On se cogne aux invités : sinon, le roi passe au travers de Placide, qui n'oserait rien dire.
func _barrer_les_convives() -> void:
	_obstacles = StaticBody3D.new()
	_obstacles.collision_layer = 4
	_obstacles.collision_mask = 0
	piece.add_child(_obstacles)
	for c in soiree.convives.values():
		if c.id == "pixel":
			continue
		var forme := CollisionShape3D.new()
		var tonneau := CylinderShape3D.new()
		tonneau.radius = CORPS
		tonneau.height = 1.8
		forme.shape = tonneau
		_obstacles.add_child(forme)
		forme.position = (c.modele.get_parent() as Node3D).position + Vector3(0, 0.9, 0)


func _compter() -> void:
	_compte.text = "%d pigeons sur 40" % (39 - restants.size())


func _process(delta: float) -> void:
	if _fini or restants.is_empty():
		return
	_depuis += delta
	_prochain -= delta
	if _prochain <= 0.0:
		_prochain = randf_range(2.4, 3.4)
		var ou: String = restants.pop_front()
		restants.append(ou)
		_se_montrer(ou)


func _sortie(ou: String) -> Vector3:
	var l: Array = soiree.salle["cachettes"][ou]
	return Vector3(l[0], l[1], l[2])


## « Crou. » Il sort la tête, il regarde si on l'a vu, il se cache.
func _se_montrer(ou: String) -> void:
	var p: MeshInstance3D = _oiseaux[ou]
	var dehors := _sortie(ou)
	var dedans: Vector3 = dehors + RETRAITS[ou][0]
	Sons.jouer_ici("logis_crou", piece.global_position + dehors, 1.0, 5.0)
	p.position = dedans
	p.visible = true
	var tw := p.create_tween()
	p.set_meta("va", tw)
	tw.tween_property(p, "position", dehors, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(p, "rotation:y", RETRAITS[ou][1] + 0.5, 0.07).set_delay(0.35)
	tw.tween_property(p, "rotation:y", RETRAITS[ou][1] - 0.5, 0.09).set_delay(0.3)
	tw.tween_property(p, "rotation:y", RETRAITS[ou][1], 0.07).set_delay(0.25)
	tw.tween_property(p, "position", dedans, 0.14)
	tw.tween_callback(p.hide)
	if _depuis > PATIENCE:
		_ecrire(dehors + Vector3(0, 0.42, 0))


func _ecrire(ou: Vector3) -> void:
	var e := Decors.ecriteau("crou", 40, ou, Color("fff2cf"), Color(0.15, 0.08, 0.2))
	e.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	e.no_depth_test = true
	e.add_to_group("ecriteaux")
	piece.add_child(e)
	var tw := e.create_tween()
	tw.tween_property(e, "position:y", ou.y + 0.35, 1.5)
	tw.parallel().tween_property(e, "modulate:a", 0.0, 0.5).set_delay(1.0)
	tw.parallel().tween_property(e, "outline_modulate:a", 0.0, 0.5).set_delay(1.0)
	tw.tween_callback(e.queue_free)


## Le roi regarde quelque part.
func fouiller(ou: String) -> void:
	if _fini:
		return
	_ouvrir(ou, false)
	logis.joueur.call("geste", "fouiller", 0.7)
	if ou in restants:
		restants.erase(ou)
		_depuis = 0.0
		_prochain = 3.2
		_s_envoler(ou)
		_compter()
	else:
		Sons.jouer("papier", -8.0)
	for r in soiree.texte["pigeons"]:
		if r["ou"] == ou:
			_dire(r)
	if restants.is_empty():
		_rappeler()


func _dire(r: Dictionary) -> void:
	var nom: String = logis.rumeur.cerveaux[r["q"]].nom()
	logis.histoire.annoncer("%s : « %s »" % [nom, r["t"]], 4.5, [[nom, r["t"], r["q"]]])
	for m in Perso.parleurs(nom):
		Perso.emotion(m, String(r.get("h", "gaie")), 3.5)


## Découvert : il jaillit, traverse la pièce au-dessus des têtes et rentre dans son casier.
func _s_envoler(ou: String) -> void:
	var p: MeshInstance3D = _oiseaux[ou]
	_oiseaux.erase(ou)
	if p.has_meta("va"):
		(p.get_meta("va") as Tween).kill()
	var pigeonnier: Pigeonnier = logis.objet("lucien", "pigeonnier")
	var rang: int = _places.pop_front()
	var de := _sortie(ou)
	var vers := pigeonnier.place(rang)
	var haut := Vector3(lerpf(de.x, vers.x, 0.4), 2.15, lerpf(de.z, vers.z, 0.4))
	var ailes := _donner_des_ailes(p)
	p.visible = true
	Sons.jouer_ici("logis_envol", piece.global_position + de, 2.0, 6.0)
	var suivre := func(t: float) -> void:
		var ici := de.lerp(haut, t).lerp(haut.lerp(vers, t), t)
		var cap := (haut - de).lerp(vers - haut, t)
		p.position = ici
		p.rotation = Vector3(clampf(atan2(cap.y, Vector2(cap.x, cap.z).length()), -0.6, 0.6), atan2(-cap.x, -cap.z), 0)
		for k in 2:
			(ailes[k] as Node3D).rotation.z = (1 - 2 * k) * (0.35 + 0.9 * sin(t * VOL * TAU * 6.5))
	var tw := p.create_tween()
	tw.tween_method(suivre, 0.0, 1.0, VOL).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_callback(func() -> void:
		pigeonnier.rentrer(rang)
		p.queue_free())


## Le pigeon des casiers a les ailes repliées. Celui qui vole en a deux de plus, le temps du voyage.
func _donner_des_ailes(p: Node3D) -> Array:
	var l := []
	for cote in [1.0, -1.0]:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var bord := [Vector2(0.0, -0.05), Vector2(0.10, -0.075), Vector2(0.20, -0.05), Vector2(0.27, 0.02), Vector2(0.17, 0.05), Vector2(0.0, 0.07)]
		for k in range(1, bord.size() - 1):
			for q in [bord[0], bord[k], bord[k + 1]]:
				st.set_color(Color("c9d0de").lerp(Color("5a6276"), smoothstep(0.10, 0.27, q.x)))
				st.add_vertex(Vector3(q.x * cote, 0.0, q.y))
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.vertex_color_use_as_albedo = true
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		st.set_material(m)
		var aile := MeshInstance3D.new()
		aile.mesh = st.commit()
		aile.position = Vector3(0.045 * cote, 0.135, 0.02)
		aile.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		p.add_child(aile)
		l.append(aile)
	return l


## Tout le monde est rentré, sauf un. Lucien reprend l'appel.
func _rappeler() -> void:
	_fini = true
	await get_tree().create_timer(maxf(Sons.reste_a_dire() + 0.4, 2.8)).timeout
	while logis.histoire.occupe():               # le roi lit son livre : on l'attend
		await get_tree().process_frame
	logis.joueur.set("bloque", true)
	await logis.interieurs._fondu(1.0, "")
	_ranger()
	soiree._placer("debout")
	logis.interieurs._fondu(0.0, "")
	fini.emit(2)


func _ranger() -> void:
	logis.interieurs.verrou = ""
	for ou in ENDROITS:
		_ouvrir(ou, false)
	if is_instance_valid(_obstacles):
		_obstacles.queue_free()


## On a coupé court (une autre partie, l'écran-titre) : la porte se rouvre et les cachettes se vident.
func _exit_tree() -> void:
	_ranger()
	for p in _oiseaux.values():
		if is_instance_valid(p):
			p.queue_free()
