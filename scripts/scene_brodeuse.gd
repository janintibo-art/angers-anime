extends "res://scripts/cinematique.gd"
## La grande scène de la quête 6 : les trois siècles s'accordent, la rose du nord s'allume pétale par pétale, une note pour chacun, et du
## seizième, resté vide, descend un fil d'or qui se met à broder. Les secondes sont celles de la musique (outils/musique/airs_orgue.py,
## SCENE) : elle est écrite sur ces images. On peut la passer. Dans le casque, elle se regarde au petit théâtre, comme le prologue.

signal finie

const Verrieres := preload("res://scripts/verrieres.gd")
const TEMPS := {"enfance": 0.0, "rose": 3.33, "roi": 6.67, "accord": 10.0, "petales": 13.55, "seizieme": 19.6, "fil": 21.4, "fenetre": 24.9, "yeux": 31.8}
const PETALE := 0.34
const DERNIERE := 36.0
## Ce qui se dit, et quand.
const RECIT := [
	[0.5, "Sœur Octave : « 1170. Il respire encore. »"],
	[3.6, "Sœur Octave : « 1452. Les rois battent la mesure. »"],
	[6.9, "Sœur Octave : « 1957. Il fait ce qu'il peut, il est jeune. »"],
	[10.3, "Sœur Octave : « Ils sont d'accord. C'est la première fois. »"],
	[13.9, "Sœur Octave : « La rose du nord ! Quinze signes, quinze notes… »"],
	[19.7, "Sœur Octave : « Et le seizième pétale. Il a toujours été vide. »"],
	[32.5, "La Brodeuse : « Vous en avez mis, du temps. »"],
]
const ROSE := Vector3(55.8, 17.0, -5.15)
const SEIZIEME := Vector3(54.45, 20.35, -4.9)

var air := "airs/orgue_brodeuse"
var orgue: Node3D
var piece: Node3D
var _caches: Array[Node] = []
var _travelling: Tween
var _fil: MeshInstance3D
var _dit := 0
var _silence := INF                # quand le sous-titre s'efface


func _jouer() -> void:
	Sons.taire()
	piece = orgue.piece
	origine = piece.global_position
	_effacer()
	acteur.global_position = origine + Vector3(55.8, 0.0, 4.75)
	acteur.rotation.y = 0.0
	_jouer_anim("repos")
	carte.text = ""
	orgue.tamiser(0.55)
	for nom in ["enfance", "rose_sud", "roi_rene", "rose_nord"]:
		Verrieres.eveiller(Verrieres.trouver(piece, nom), 0.0, 0.0)
	_petales(0.0)
	_reveiller("enfance")
	_filmer(Vector3(14.6, 2.0, 22.4), Vector3(10.0, 14.2, 10.3), 54.0, Vector3(13.4, 2.6, 21.2), 3.6)
	_fondu(0.0, 0.5)
	if not await _a(TEMPS["rose"]):
		return
	_reveiller("rose_sud")
	_filmer(Vector3(57.6, 2.2, 23.0), Vector3(55.8, 16.2, 45.7), 50.0, Vector3(57.0, 3.0, 25.4), 3.6)
	if not await _a(TEMPS["roi"]):
		return
	_reveiller("roi_rene")
	_filmer(Vector3(26.4, 2.2, 17.4), Vector3(22.0, 14.2, 29.7), 54.0, Vector3(25.4, 2.8, 18.4), 3.6)
	if not await _a(TEMPS["accord"]):
		return
	# Le roi au clavier, trois fils d'or qui partent au-dessus de lui, et Sœur Octave qui n'en croit pas son casque.
	_filmer(Vector3(61.2, 1.5, 10.6), Vector3(54.9, 2.5, 3.2), 58.0, Vector3(59.4, 2.3, 9.4), 3.7)
	orgue._faire_octave("surpris")
	if not await _a(TEMPS["petales"] - 1.7):
		return
	orgue.defaire_les_fils(1.5)
	if not await _a(TEMPS["petales"]):
		return
	Verrieres.eveiller(Verrieres.trouver(piece, "rose_nord"), 1.0, 0.0)
	_filmer(Vector3(55.8, 3.0, 17.0), ROSE + Vector3(0, -0.4, 0), 50.0, Vector3(55.8, 4.4, 13.4), 6.2)
	for k in 15:
		if not await _a(TEMPS["petales"] + PETALE * k):
			return
		create_tween().tween_method(_petales, float(k), float(k + 1), PETALE)
	if not await _a(TEMPS["seizieme"]):
		return
	_filmer(Vector3(55.0, 9.0, 9.5), SEIZIEME, 40.0, Vector3(54.7, 10.6, 7.4), 2.2)
	create_tween().tween_method(_petales, 15.0, 17.0, 1.2)
	create_tween().tween_method(_aiguille, 1.0, 0.0, 1.6)
	Sons.jouer("vitrail_eveil", -8.0)
	if not await _a(TEMPS["fil"]):
		return
	_descendre()
	_filmer(camera.global_position, SEIZIEME, 44.0, Vector3(56.9, 4.6, 12.0), 3.5, Vector3(55.8, 7.0, 0.8))
	if not await _a(TEMPS["fenetre"]):
		return
	orgue.brodeuse.paraitre(5.6)
	Sons.jouer("tissage", -9.0)
	_filmer(camera.global_position, regard, 46.0, Vector3(55.8, 2.6, 13.4), 6.2, Vector3(55.8, 6.9, 0.8))
	if not await _a(TEMPS["yeux"]):
		return
	orgue.brodeuse.ouvrir_les_yeux()
	_filmer(Vector3(55.6, 7.0, 8.2), Vector3(55.8, 8.1, 0.8), 44.0, Vector3(55.8, 7.5, 6.9), 4.2)
	if not await _a(DERNIERE - 0.5):
		return
	_fondu(1.0, 0.45)
	if await _a(DERNIERE):
		terminer()


## Les sous-titres suivent leur propre horloge : l'image n'attend pas les mots.
func _process(delta: float) -> void:
	super(delta)
	if temps > _silence:
		sous_titre.text = ""
		_silence = INF
	if fini or _dit >= RECIT.size() or temps < RECIT[_dit][0]:
		return
	_dire(RECIT[_dit][1])
	_silence = temps + maxf(2.8, String(RECIT[_dit][1]).length() * 0.075)
	_dit += 1


func _reveiller(nom: String) -> void:
	Verrieres.eveiller(Verrieres.trouver(piece, nom), 1.0, 1.1)


func _petales(k: float) -> void:
	Verrieres.petales(Verrieres.trouver(piece, "rose_nord"), k)


func _aiguille(k: float) -> void:
	var rose := Verrieres.trouver(piece, "rose_nord")
	if rose:
		(rose.material_override as ShaderMaterial).set_shader_parameter("cachee", k)


## Du seizième pétale, le fil descend en grandes boucles jusqu'au-dessus de l'orgue.
func _descendre() -> void:
	var e := Fils.Echeveau.new()
	var bas := Vector3(54.0, 4.7, 0.9)
	for j in 3:
		var trace := PackedVector3Array()
		for i in 129:
			var t := i / 128.0
			var p := SEIZIEME.lerp(bas, t)
			var large := 2.1 * sin(PI * t) * (1.0 - 0.35 * t)
			var a := TAU * 2.0 * t + 0.6
			p += Vector3(sin(a) * large, 0.5 * sin(a * 2.0) * sin(PI * t), 1.6 * sin(PI * t) + cos(a) * large * 0.55)
			trace.append(p + Vector3(sin(i * 0.4 + j * 2.1), cos(i * 0.33 + j), sin(i * 0.27 + j * 1.7)) * 0.045)
		e.fil(trace, [Fils.OR, Fils.OR_PALE, Fils.OR][j], 0.055, j * 0.10)
	_fil = Fils.objet(e, 0.02)
	_fil.extra_cull_margin = 3.0
	(_fil.material_override as ShaderMaterial).set_shader_parameter("mince", 0.0018)
	orgue._decor.add_child(_fil)
	Fils.mener(_fil, "tisse", 3.4)


func _effacer() -> void:
	for n in principal.find_children("*", "CanvasLayer", true, false):
		if n != couche:
			_cacher(n)
	for n in get_tree().get_nodes_in_group("reperes"):
		_cacher(n)


func _cacher(n: Node) -> void:
	if n and n.get("visible") == true:
		_caches.append(n)
		n.set("visible", false)


## Dans les mesures de la salle : de `de` à `vers` en `duree` secondes, l'œil sur `cible` (puis sur `ensuite`, s'il y en a un). En effets
## réduits, la caméra est tout de suite à l'arrivée et n'en bouge plus.
func _filmer(de: Vector3, cible: Vector3, champ: float, vers: Vector3, duree: float, ensuite := Vector3.INF) -> void:
	if _travelling:
		_travelling.kill()
	if not ensuite.is_finite():
		ensuite = cible
	# Ce qui vient de la caméra elle-même est déjà dans les mesures du monde.
	if de != camera.global_position:
		de += origine
	if cible != regard:
		cible += origine
	if ensuite != regard:
		ensuite += origine
	camera.fov = champ
	if not Qualite.option("effets"):
		camera.global_position = origine + vers
		regard = ensuite
		return
	camera.global_position = de
	regard = cible
	_travelling = create_tween().set_parallel().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_travelling.tween_property(camera, "global_position", origine + vers, duree)
	_travelling.tween_property(self, "regard", ensuite, duree)


## Vue jusqu'au bout ou passée, la salle est dans le même état : tout est allumé, et elle est là.
func terminer() -> void:
	if fini:
		return
	fini = true
	if temps < DERNIERE - 0.5:
		Sons.taire()
	for nom in ["enfance", "rose_sud", "roi_rene", "rose_nord"]:
		Verrieres.eveiller(Verrieres.trouver(piece, nom), 1.0, 0.0)
	_petales(-1.0)
	_aiguille(0.0)
	orgue.tamiser(1.0)
	orgue.defaire_les_fils(0.6)
	orgue.brodeuse.presence(true)
	orgue.brodeuse.ouvrir_les_yeux()
	if is_instance_valid(_fil):
		Fils.mener(_fil, "defait", 2.4).tween_callback(_fil.queue_free)
	for n in _caches:
		if is_instance_valid(n):
			n.set("visible", true)
	joueur.velocity = Vector3.ZERO
	joueur.visible = true
	joueur.process_mode = Node.PROCESS_MODE_INHERIT
	(joueur.get("camera") as Camera3D).current = true
	principal.montrer_interface(true)
	name = "Cinematique_finie"        # le jeu reprend tout de suite
	finie.emit()
	queue_free()
