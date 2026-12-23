extends Node
## La chose qui n'existe que dans une maison : la cheminée du Petit Tarascon, la grosse caisse du studio, la pendule de
## l'horloger, la boule de la voyante, le figuier du jardin d'hiver, les miroirs du coiffeur, la fosse du garage, la piste de
## la guinguette, l'échelle des crues, le four à pain. La touche E s'en sert (chambre.gd) ; les textes : outils/squats/.

const Repliques := preload("res://scripts/repliques.gd")
const Sons := preload("res://scripts/sons.gd")
## Celles qui donnent quelque chose ne le font qu'une fois par jour.
const GENEREUSES := ["gare", "pyramide", "cholet"]
## Le milieu de la piste de danse (outils/blender/squats.py).
const PISTE := Vector3(4.25, 0, 3.5)
const DANSE := 9.0

var squats: Node
var histoire: Node3D
var joueur: CharacterBody3D
var chambre: Node3D
var occupee := false
var _coups := 0


func preparer(p_squats: Node) -> void:
	squats = p_squats
	histoire = squats.histoire
	joueur = squats.joueur
	chambre = squats.chambre


func _fiche() -> Dictionary:
	return squats.Masures.fiches()[chambre.id]


## Reste-t-il quelque chose à en tirer ? Un figuier cueilli se tait une fois qu'il a dit tous ses refus.
func possible(id: String) -> bool:
	return not id in GENEREUSES or not squats.deja_fait("curio") or not Repliques.epuisee("squats/%s_rien" % id, _fiche()["rien"])


func jouer(id: String) -> void:
	if occupee:
		return
	occupee = true
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	await _se_placer()
	if id in GENEREUSES and not squats.une_fois_par_jour("curio"):
		joueur.call("geste", "regarder")
		_dire(id + "_rien", _fiche()["rien"], 5.0)
	else:
		match id:
			"montee":
				await _le_feu()
			"nord":
				await _le_tambour()
			"place":
				await _la_pendule()
			"doutre":
				await _la_boule()
			"gare":
				await _la_figue()
			"madeleine":
				await _le_miroir()
			"pyramide":
				await _la_fosse()
			"marceau":
				await _la_piste()
			"quai":
				await _les_crues()
			"cholet":
				await _le_four()
	joueur.set("bloque", false)
	occupee = false
	squats.sauver()


## La première phrase est celle qui explique ; ensuite, chacune une fois, puis plus rien : la chose parle d'elle-même.
func _dire(cle: String, liste: Array, duree := 6.5) -> void:
	var toutes := liste if Repliques.servies.has("squats/" + cle) or cle.ends_with("_rien") else [liste[0]]
	var mot := Repliques.tirer("squats/" + cle, toutes, true)
	if mot != "":
		histoire.annoncer(mot, duree)


func _attendre(secondes: float) -> void:
	await get_tree().create_timer(secondes).timeout


## Il va se mettre devant, s'il y a la place, et il la regarde.
func _se_placer() -> void:
	var c: Array = chambre.fiche["curio"]
	var ici: Vector3 = chambre.piece.global_position
	var place := Vector3(c[0], 0, c[1])
	var corps := joueur.get("corps_visuel") as Node3D
	var tw := create_tween().set_parallel(true)
	if chambre.libre(place):
		tw.tween_property(joueur, "global_position", ici + place + Vector3(0, 0.02, 0), 0.32)
	else:
		place = joueur.global_position - ici
	var face := atan2(-(float(c[2]) - place.x), -(float(c[4]) - place.z))
	corps.rotation.y = wrapf(corps.rotation.y, face - PI, face + PI)
	tw.tween_property(corps, "rotation:y", face, 0.30)
	await tw.finished


# --- Une par maison ------------------------------------------------------------------------------------------------------

func _le_feu() -> void:
	var m: Dictionary = squats.maisons["montee"]
	m["feu"] = not bool(m["feu"])
	joueur.call("tenir", "fouiller")
	await _attendre(0.9)
	if m["feu"]:
		Sons.jouer("feu_prend", -3.0)
	chambre.allumer_le_feu(m["feu"])
	joueur.call("lacher")
	if m["feu"]:
		_dire("montee", _fiche()["mots"])


func _le_tambour() -> void:
	_coups += 1
	for coup in (2 if _coups % 2 == 0 else 1):
		joueur.call("geste", "poing_g" if coup else "poing_d", 0.3)
		await _attendre(0.16)
		Sons.jouer("grosse_caisse", 0.0, 1.0 - 0.06 * coup)
		await _attendre(0.42)
	_dire("nord", _fiche()["mots"])
	if _coups >= 2:
		get_tree().create_timer(0.8).timeout.connect(func() -> void:
			if chambre.id == "nord":
				Sons.jouer("voisin", -6.0))


func _la_pendule() -> void:
	joueur.call("geste", "tendre", 0.5)
	await _attendre(0.45)
	Sons.jouer("pendule", -4.0)
	squats.maisons["place"]["feu"] = true
	chambre.remonter_la_pendule()
	await _attendre(0.8)
	_dire("place", _fiche()["mots"])


## La boule s'éclaire du dedans, puis s'éteint : une lueur, jamais un éclair.
func _la_boule() -> void:
	var b: Array = chambre.fiche["boule"]
	joueur.call("geste", "tendre", 0.5)
	var lueur := Node3D.new()
	lueur.position = Vector3(b[0], b[1], b[2])
	var o := OmniLight3D.new()
	o.light_color = Color(0.72, 0.62, 1.0)
	o.light_energy = 0.0
	o.omni_range = 4.2
	o.light_cull_mask = 0xFFFFF
	lueur.add_child(o)
	var mi := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = float(b[3]) * 1.015
	s.height = s.radius * 2.0
	mi.mesh = s
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.albedo_color = Color(0, 0, 0)
	m.rim_enabled = false
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lueur.add_child(mi)
	chambre.piece.add_child(lueur)
	Sons.jouer("etoiles", -8.0, 0.8)
	var tw := lueur.create_tween()
	tw.tween_method(func(u: float) -> void:
		var k := sin(u * PI)
		var teinte := Color(0.62, 0.52, 1.0).lerp(Color(0.40, 0.88, 0.86), u)
		o.light_energy = 1.5 * k
		o.light_color = teinte
		m.albedo_color = Color(teinte.r * k, teinte.g * k, teinte.b * k) * 0.75, 0.0, 1.0, 6.5)
	tw.tween_callback(lueur.queue_free)
	await _attendre(1.5)
	_dire("doutre", _fiche()["mots"], 7.0)


func _la_figue() -> void:
	joueur.call("geste", "tendre", 0.6)
	Sons.jouer("feuillage", -6.0)
	await _attendre(0.7)
	joueur.call("geste", "manger", 0.6)
	Sons.jouer("manger", -6.0)
	histoire.survie.faim = minf(histoire.survie.faim + 8.0, 100.0)
	_dire("gare", _fiche()["mots"])
	await _attendre(0.5)


func _le_miroir() -> void:
	joueur.call("geste", "regarder", 0.6)
	if squats.une_fois_par_jour("curio"):
		histoire.survie.bagarre.dignite = minf(histoire.survie.bagarre.dignite + 25.0, 100.0)
	await _attendre(0.8)
	_dire("madeleine", _fiche()["mots"])


func _la_fosse() -> void:
	var gain := 180 + 20 * (randi() % 13)
	var liste: Array = _fiche()["mots"]
	var mot := Repliques.tirer("squats/pyramide", liste if Repliques.servies.has("squats/pyramide") else [liste[0]], true)
	await squats.interieurs._fondu(1.0, mot if mot != "" else "La fosse.")
	Sons.jouer("fouille", -3.0)
	await _attendre(0.8 + mot.length() * 0.028)
	joueur.call("geste", "hisser" if randf() < 0.5 else "regarder")
	await squats.interieurs._fondu(0.0, "")
	histoire.survie.argent += gain
	Sons.jouer("pieces", -5.0)
	histoire.annoncer("Ferraille vendue : %s." % histoire.survie.euros(gain), 4.0)


## Une valse pour un : il tient une cavalière qui n'est pas là, et il tourne.
func _la_piste() -> void:
	var rayon := 0.0
	for r: float in [1.05, 0.8, 0.55, 0.3]:
		if range(8).all(func(k: int) -> bool: return chambre.libre(PISTE + Vector3(cos(TAU * k / 8.0), 0, sin(TAU * k / 8.0)) * r)):
			rayon = r
			break
	var portage: Node = histoire.portage
	var ici: Vector3 = chambre.piece.global_position
	var corps := joueur.get("corps_visuel") as Node3D
	var tenue: bool = portage.mains != null and not portage.porte()
	if tenue:
		portage.pretees = true
		portage.mains.buts = {"Left": {"ou": Vector3(-0.50, 1.42, -0.32), "doigts": Vector3(-0.5, 0.75, -0.4), "paume": Vector3(0.9, 0.3, -0.3), "coude": Vector3(-0.8, -0.8, 0.2)},
			"Right": {"ou": Vector3(0.16, 1.24, -0.44), "doigts": Vector3(-0.9, 0.1, -0.35), "paume": Vector3(-0.2, 0.0, 1.0), "coude": Vector3(1.0, -0.15, -0.1)}}
		create_tween().tween_property(portage.mains, "prise", 1.0, 0.4)
	var cam := Camera3D.new()
	cam.fov = 48.0
	cam.near = 0.1
	chambre.piece.add_child(cam)
	cam.position = Vector3(0.75, 2.15, 6.2)
	cam.look_at(ici + PISTE + Vector3(0, 0.95, 0))
	cam.current = true
	var disque: String = chambre.musique()
	if disque == "":
		Sons.mettre("valse_du_palier")
	joueur.call("tenir", "marche")
	_dire("marceau", _fiche()["mots"])
	var depart := joueur.global_position - ici
	var a0 := atan2(depart.z - PISTE.z, depart.x - PISTE.x)
	var tour0 := corps.rotation.y
	var t := 0.0
	while t < DANSE and chambre.id == "marceau":
		var delta := get_process_delta_time()
		t += delta
		var lance := smoothstep(0.0, 1.2, t) * (1.0 - smoothstep(DANSE - 1.0, DANSE, t))
		a0 += delta * 0.95 * lance
		tour0 -= delta * 2.35 * lance
		var but := PISTE + Vector3(cos(a0), 0, sin(a0)) * rayon
		depart = depart.lerp(but, 1.0 - exp(-3.0 * delta))
		# Un-deux-trois : le corps monte sur les deux temps faibles.
		joueur.global_position = ici + depart + Vector3(0, 0.02, 0)
		corps.position.y = 0.035 * (0.5 - 0.5 * cos(t * TAU / 1.08)) * lance
		corps.rotation.y = tour0
		await get_tree().process_frame
	corps.position.y = 0.0
	if disque == "":
		Sons.mettre("")
	if tenue:
		var tw := create_tween()
		tw.tween_property(portage.mains, "prise", 0.0, 0.35)
		tw.tween_callback(func() -> void: portage.pretees = false)
	joueur.call("lacher")
	(joueur.get("camera") as Camera3D).current = true
	cam.queue_free()
	histoire.survie.bagarre.dignite = minf(histoire.survie.bagarre.dignite + 15.0, 100.0)


## Dos au mur, la main à plat sur le crâne : un trait de craie de plus.
func _les_crues() -> void:
	var corps := joueur.get("corps_visuel") as Node3D
	joueur.call("geste", "regarder", 0.5)
	await _attendre(0.7)
	var tw := create_tween()
	tw.tween_property(corps, "rotation:y", corps.rotation.y + PI, 0.5).set_trans(Tween.TRANS_SINE)
	await tw.finished
	Sons.jouer("logis_craie", -3.0)
	await _attendre(0.5)
	_dire("quai", _fiche()["mots"], 7.0)


func _le_four() -> void:
	joueur.call("tenir", "fouiller")
	await _attendre(0.7)
	Sons.jouer("feu_prend", -3.0)
	chambre.allumer_le_feu(true)
	joueur.call("lacher")
	_dire("cholet", _fiche()["mots"], 7.0)
	await _attendre(2.6)
	joueur.call("geste", "manger", 0.6)
	Sons.jouer("manger", -5.0)
	histoire.survie.faim = minf(histoire.survie.faim + 35.0, 100.0)
	get_tree().create_timer(14.0).timeout.connect(func() -> void:
		if chambre.id == "cholet":
			chambre.allumer_le_feu(false))
