extends Node
## Les squats du roi. Dix maisons d'Angers attendent quelqu'un derrière leurs planches (masures.gd) ; le roi arrache les trois
## de la porte, entre, et meuble l'endroit avec ce que la ville laisse sur ses trottoirs (trouvailles.gd, portage.gd). Plus
## c'est confortable, plus il y dort bien, et plus la maison revit : le jour entre, les fenêtres se rallument, une lanterne
## paraît à la porte.
##
## Dehors : squats.gd. Dedans : chambre.gd, et amenager.gd pour déplacer les meubles. Les textes : outils/squats/.

const Masures := preload("res://scripts/masures.gd")
const Trouvailles := preload("res://scripts/trouvailles.gd")
const Chambre := preload("res://scripts/chambre.gd")
const Amenager := preload("res://scripts/amenager.gd")
const Curio := preload("res://scripts/curio.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Relief := preload("res://scripts/relief.gd")
const Sons := preload("res://scripts/sons.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const PLANCHES := 3
## On bâtit la façade avant qu'elle ne se voie, on l'oublie quand elle est loin.
const VUE := 170.0
const OUBLI := 240.0
const PORTEE := 1.75
const APPROCHE := 15.0
## Le confort préfère la variété : le deuxième objet d'une même sorte compte moins que le premier, le troisième encore moins.
const PART := [1.0, 0.6, 0.35, 0.2, 0.1]
const PAR_SORTE := 3.0
## Combien de fenêtres se rallument, selon le confort.
const REVEIL := [0, 1, 2, 4, 7, 30]

var principal: Node3D
var histoire: Node3D
var joueur: CharacterBody3D
var interieurs: Node3D
var chambre: Chambre
var amenager: Amenager
var curio: Curio
## Sauvegardé, par maison : {"vu", "arrachees" (planches de la porte), "visite", "feu", "meubles", "jours"}.
var maisons := {}
## Ce qui attend sa place : un objet -> combien. La même remise partout, le roi n'est pas à un mystère près.
var remise := {}
var nuits := 0

var _facades := {}       # maison -> son relief, posé dans la ville
var _taches := {}        # maison -> [tâche, résultat]
var _dans := 0.0
var _affaire := false
var _planche: Node3D     # celle que ses mains tiennent
var _quoi = null         # ce dont il se servirait ici : un meuble, « curio », ou rien
var _passe := false
var _niveau_vu := 0


static func portes() -> Array:
	var l := []
	for id in Masures.fiches():
		var f: Dictionary = Masures.fiches()[id]
		l.append({"id": "squat_" + id, "squat": id, "nom": f["nom"], "x": f["x"], "z": f["z"], "nx": f["nx"], "nz": f["nz"]})
	return l


static func communs(cle: String) -> Array:
	return Masures.donnees()["communs"][cle]


static func niveaux() -> Array:
	return Masures.donnees()["niveaux"]


## Sans histoire (casque, essais des murs), les façades sont là, et c'est tout.
func preparer(p_principal: Node3D, p_histoire: Node3D = null) -> void:
	principal = p_principal
	histoire = p_histoire
	joueur = principal.get_node("Joueur")
	interieurs = principal.get_node("Interieurs")
	Masures.preparer_la_matiere()
	for id in Masures.fiches():
		maisons[id] = _neuve()
	if histoire == null:
		return
	chambre = Chambre.new()
	chambre.name = "Chambre"
	add_child(chambre)
	chambre.preparer(self)
	curio = Curio.new()
	curio.name = "Curio"
	add_child(curio)
	curio.preparer(self)
	amenager = Amenager.new()
	amenager.name = "Amenager"
	add_child(amenager)
	amenager.preparer(self)
	interieurs.entre.connect(_entre)
	interieurs.sorti.connect(_sorti)


static func _neuve() -> Dictionary:
	return {"vu": 0, "arrachees": 0, "visite": 0, "feu": false, "meubles": [], "jours": {}}


func etat() -> Dictionary:
	chambre.ranger()
	var l := {}
	for id in maisons:
		if maisons[id] != _neuve():
			l[id] = maisons[id]
	return {"maisons": l, "remise": remise, "nuits": nuits, "rue": histoire.trouvailles.etat(), "porte": histoire.portage.objet}


func charger(e: Dictionary) -> void:
	for id in maisons:
		maisons[id] = _neuve()
		(maisons[id] as Dictionary).merge((e.get("maisons", {}) as Dictionary).get(id, {}), true)
		maisons[id]["arrachees"] = clampi(int(maisons[id]["arrachees"]), 0, PLANCHES)
		_reveiller(id)
	remise = {}
	for nom in e.get("remise", {}):
		if Trouvailles.fiches().has(nom) and int(e["remise"][nom]) > 0:
			remise[nom] = int(e["remise"][nom])
	nuits = int(e.get("nuits", 0))
	histoire.trouvailles.charger(e.get("rue", {}))
	histoire.portage.charger(String(e.get("porte", "")) if Trouvailles.fiches().has(String(e.get("porte", ""))) else "")


func sauver() -> void:
	histoire.sauvegarder()


# --- Où en est chaque maison ---------------------------------------------------------------------------------------------

func ouvert(id: String) -> bool:
	return int(maisons[id]["arrachees"]) >= PLANCHES


func decouvertes() -> Array:
	return maisons.keys().filter(func(id: String) -> bool: return int(maisons[id]["vu"]) > 0)


func ouvertes() -> Array:
	return maisons.keys().filter(func(id: String) -> bool: return ouvert(id))


func _noms(id: String) -> Array:
	if chambre and chambre.id == id:
		return chambre.meubles.map(func(m: Dictionary) -> String: return m["nom"])
	return (maisons[id]["meubles"] as Array).map(func(m: Array) -> String: return m[0]).filter(func(n: String) -> bool: return Trouvailles.fiches().has(n))


## Le confort d'une maison, en points.
func points(id: String) -> int:
	var sortes := {}
	for nom in _noms(id):
		var f := Trouvailles.fiche(nom)
		(sortes.get_or_add(f["genre"], []) as Array).append(float(f["confort"]))
	var total := 0.0
	for s in sortes:
		var l: Array = sortes[s]
		l.sort()
		l.reverse()
		total += PAR_SORTE
		for i in l.size():
			total += l[i] * float(PART[mini(i, PART.size() - 1)])
	return roundi(total)


func niveau(id: String) -> int:
	var p := points(id)
	var k := 0
	for i in niveaux().size():
		if p >= int(niveaux()[i]["points"]):
			k = i
	return k


## Une figue, une fouace : c'est une fois par jour. Un jour, c'est une nuit de sommeil, ou un bon quart d'heure.
func deja_fait(quoi: String) -> bool:
	var d: Array = (maisons[chambre.id].get_or_add("jours", {}) as Dictionary).get(quoi, [])
	var h := Cerveau.heure()
	return not d.is_empty() and int(d[0]) == nuits + int(histoire.logis.nuits) and h - float(d[1]) < 900.0 and h >= float(d[1])


## Vrai si cela n'a pas encore été fait aujourd'hui ; c'est alors noté.
func une_fois_par_jour(quoi: String) -> bool:
	if deja_fait(quoi):
		return false
	maisons[chambre.id]["jours"][quoi] = [nuits + int(histoire.logis.nuits), roundi(Cerveau.heure())]
	return true


func occupe() -> bool:
	return _affaire or (histoire != null and (chambre.occupee() or curio.occupee or amenager.ouvert or histoire.portage.occupe))


## L'écran est pris, mais le narrateur a la parole.
func raconte() -> bool:
	return histoire != null and (curio.occupee or histoire.portage.occupe) and not amenager.ouvert


# --- Les façades ------------------------------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if _planche != null:
		_garder_les_mains()
	if chambre:
		_quoi = chambre.proche() if chambre.id != "" and not occupe() and not histoire.portage.mains_prises() and not joueur.get("assis") else null
	_dans -= delta
	if _dans > 0.0:
		return
	_dans = 0.35
	for id in _taches.keys():
		if WorkerThreadPool.is_task_completed(_taches[id][0]):
			WorkerThreadPool.wait_for_task_completion(_taches[id][0])
			_poser_la_facade(id, _taches[id][1]["n"])
			_taches.erase(id)
	var ici := joueur.global_position
	for id in maisons:
		var f: Dictionary = Masures.fiches()[id]
		var loin := Vector2(float(f["x"]) - ici.x, float(f["z"]) - ici.z).length()
		if loin > OUBLI and _facades.has(id):
			_facades[id].queue_free()
			_facades.erase(id)
		elif loin < VUE and not _affaire and not _taches.has(id) and (not _facades.has(id) or _facades[id].get_meta("etat") != _voulu(id)) and _batie(f):
			_batir(id)
		if loin < APPROCHE and int(maisons[id]["vu"]) == 0 and _facades.has(id) and _tranquille() and not histoire.promenade.prive():
			maisons[id]["vu"] = 1
			histoire.annoncer(Repliques.d_abord("squats/approche", communs("approche")), 6.5)
			Sons.jouer("logis_craie", -8.0)


## Rien d'autre ne se passe : on peut parler d'une maison.
func _tranquille() -> bool:
	return histoire != null and histoire.pret and interieurs.dedans == "" and not interieurs.occupe and not histoire.occupe() and histoire.a_bord == null and not histoire.survie.guet.recherche() \
		and principal.get_node_or_null("Cinematique") == null


func _batie(f: Dictionary) -> bool:
	return principal.secteurs == null or principal.secteurs.table.is_empty() or principal.secteurs.pret(Vector3(f["x"], 0, f["z"]), 12.0)


## Ce que la façade doit montrer : [ouverte, fenêtres rallumées, confort, planches parties].
func _voulu(id: String) -> Array:
	var k := niveau(id) if ouvert(id) else 0
	return [ouvert(id), int(REVEIL[k]) if ouvert(id) else 0, k, mini(int(maisons[id]["arrachees"]), PLANCHES)]


func _batir(id: String) -> void:
	var e := _voulu(id)
	var res := {}
	_taches[id] = [WorkerThreadPool.add_task(func() -> void: res["n"] = Masures.monter(id, e[0], e[1], e[2], e[3]), false, "Masure"), res]
	res["etat"] = e


func _poser_la_facade(id: String, n: Node3D) -> void:
	if _facades.has(id):
		_facades[id].queue_free()
	n.set_meta("etat", _taches[id][1]["etat"] if _taches.has(id) else _voulu(id))
	_facades[id] = n
	principal.ville.add_child(n)


## Tout de suite, sans attendre : l'écran est noir.
func rebatir(id: String) -> void:
	if _taches.has(id):
		WorkerThreadPool.wait_for_task_completion(_taches[id][0])
		_taches[id][1]["n"].free()
		_taches.erase(id)
	_poser_la_facade(id, Masures.monter.callv([id] + _voulu(id)))
	_reveiller(id)


func _reveiller(id: String) -> void:
	var e := _voulu(id)
	Masures.reveiller(id, e[1], e[2] / 5.0 if e[0] else 0.0)


func _exit_tree() -> void:
	for id in _taches:
		WorkerThreadPool.wait_for_task_completion(_taches[id][0])
		if is_instance_valid(_taches[id][1].get("n")):
			_taches[id][1]["n"].free()
	_taches = {}


# --- Devant la porte ------------------------------------------------------------------------------------------------------------

## La maison dont la porte est à portée : [où, maison], ou rien. Les mains prises, on ne peut qu'entrer.
func porte_proche(ici: Vector3) -> Array:
	for id in _facades:
		if histoire.portage.mains_prises() and not ouvert(id):
			continue
		var p := Masures.porte(id)
		if absf(p[0].y - ici.y) < 2.0 and Vector2(p[0].x - ici.x, p[0].z - ici.z).length() < PORTEE:
			return [p[0], id]
	return []


func verbe(id: String) -> String:
	if not ouvert(id):
		return ["arracher une planche", "arracher une autre planche", "arracher la dernière planche"][int(maisons[id]["arrachees"])]
	if histoire.survie.guet.recherche():
		return "vous réfugier chez vous"
	return "entrer" if int(maisons[id]["visite"]) == 0 else "rentrer chez vous"


func agir(id: String) -> bool:
	if occupe():
		return false
	if ouvert(id):
		if int(maisons[id]["visite"]) == 0:
			var mot := Repliques.tirer("squats/ouvert", communs("ouvert"))
			interieurs.entrer("squat_" + id, mot, 0.5 + 0.028 * mot.length())
		else:
			dire_apres("refuge" if histoire.survie.guet.recherche() else "retour", 1.4)
			interieurs.entrer("squat_" + id, String(Masures.fiches()[id]["nom"]))
	else:
		_arracher(id)
	return true


## Une planche de la porte : il l'empoigne, il tire trois fois, elle lâche, et elle passe par-dessus son épaule.
func _arracher(id: String) -> void:
	var i := int(maisons[id]["arrachees"])
	var planche := (_facades[id] as Node3D).get_node_or_null("Planche%d" % i) as Node3D
	if planche == null:
		return
	_affaire = true
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	histoire.survie.equipement._rengainer_vite()
	var corps := joueur.get("corps_visuel") as Node3D
	var n := planche.global_basis.z
	# À bout de bras : plus la planche est haute, ou basse, plus il s'approche.
	var hauteur := planche.global_position.y - Relief.hauteur(planche.global_position.x, planche.global_position.z)
	var bas := hauteur < 0.85
	var place := Relief.au_sol(planche.global_position + n * (0.40 if bas else sqrt(maxf(0.28 - pow(hauteur - 1.42, 2.0), 0.075))), 0.05)
	var face := atan2(n.x, n.z)
	corps.rotation.y = wrapf(corps.rotation.y, face - PI, face + PI)
	var marche := create_tween().set_parallel(true)
	marche.tween_property(joueur, "global_position", place, 0.28)
	marche.tween_property(corps, "rotation:y", face, 0.24)
	await marche.finished
	if bas:
		joueur.call("tenir", "fouiller")
		await get_tree().create_timer(0.22).timeout
	_planche = planche
	var mains: SkeletonModifier3D = histoire.portage.mains
	histoire.portage.pretees = true
	var prend := create_tween()
	if mains:
		prend.tween_property(mains, "prise", 1.0, 0.22)
	prend.tween_interval(0.05)
	await prend.finished
	# Trois fois : les clous d'abord ne veulent pas, puis hésitent.
	var depart := planche.position
	for coup in 3:
		Sons.jouer_ici("planche_grince", planche.global_position, -5.0 + 1.5 * coup, 7.0)
		var tire := create_tween().set_parallel(true)
		tire.tween_property(planche, "position", depart + n * (0.02 + 0.03 * coup), 0.13).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tire.tween_property(planche, "rotation:z", [0.03, -0.045, 0.07][coup], 0.13)
		tire.tween_property(corps, "rotation:x", 0.05 + 0.045 * coup, 0.13).set_ease(Tween.EASE_OUT)
		await tire.finished
		var souffle := create_tween()
		souffle.tween_property(corps, "rotation:x", 0.01, 0.12)
		await souffle.finished
	Sons.jouer_ici("planche_craque", planche.global_position, 1.0, 9.0)
	_poussiere(planche.global_position, n)
	var recul := create_tween().set_parallel(true)
	recul.tween_property(joueur, "global_position", Relief.au_sol(place + n * 0.42, 0.05), 0.16).set_ease(Tween.EASE_OUT)
	recul.tween_property(corps, "rotation:x", 0.16, 0.10)
	recul.tween_property(planche, "position", planche.position + n * 0.46 + Vector3(0, 0.10, 0), 0.16)
	await recul.finished
	# Il s'en débarrasse d'un geste, sur le côté.
	_planche = null
	if mains:
		var lache := create_tween()
		lache.tween_property(mains, "prise", 0.0, 0.25)
		lache.tween_callback(func() -> void:
			histoire.portage.pretees = false
			if histoire.portage.objet == "":
				mains.buts = {})
	joueur.call("lacher")
	create_tween().tween_property(corps, "rotation:x", 0.0, 0.25)
	planche.reparent(principal.ville)
	_jeter(planche, n, -1.0 if i % 2 else 1.0)
	maisons[id]["arrachees"] = i + 1
	Chronique.noter("planches")
	if not ouvert(id):
		_facades[id].set_meta("etat", _voulu(id))        # elle montre déjà une planche de moins
	if ouvert(id):
		_ouvrir(id)
	else:
		histoire.annoncer(Repliques.tirer("squats/planche", communs("planche")), 4.5)
	joueur.set("bloque", false)
	_affaire = false


## Ses mains suivent la planche.
func _garder_les_mains() -> void:
	var mains: SkeletonModifier3D = histoire.portage.mains
	if mains == null or not is_instance_valid(_planche):
		return
	var vers := (joueur.get("corps_visuel") as Node3D).global_transform.affine_inverse() * _planche.global_transform
	for s: float in [-1.0, 1.0]:
		# Les doigts passent par-dessus la planche, le pouce reste devant.
		mains.buts["Left" if s < 0.0 else "Right"] = {"ou": vers * Vector3(s * 0.27, 0.075, 0.035), "doigts": vers.basis * Vector3(-s * 0.15, -0.10, -1.0), "paume": vers.basis * Vector3(0, -1.0, -0.12), "coude": Vector3(s * 0.8, -0.8, 0.3)}


## La planche fait un tour en l'air, tombe au pied du mur, et finit par ne plus être là.
func _jeter(planche: Node3D, n: Vector3, cote: float) -> void:
	var de := planche.global_position
	var vers := Relief.au_sol(de + n * 0.9 + n.cross(Vector3.UP) * cote * 1.9, 0.03)
	var tourne := planche.global_basis
	var vol := create_tween()
	vol.tween_method(func(u: float) -> void:
		if is_instance_valid(planche):
			planche.global_position = de.lerp(vers, u) + Vector3(0, sin(u * PI) * 0.75, 0)
			planche.global_basis = Basis(n, cote * u * 3.4) * Basis(n.cross(Vector3.UP), u * (PI / 2.0 - 0.03)) * tourne, 0.0, 1.0, 0.52)
	vol.tween_callback(func() -> void: Sons.jouer_ici("planche_tombe", vers, -2.0, 8.0))
	vol.tween_interval(6.0)
	vol.tween_callback(func() -> void:
		if is_instance_valid(planche):
			planche.queue_free())


## Une bouffée de poussière, quelques échardes.
func _poussiere(ou: Vector3, n: Vector3) -> void:
	var p := CPUParticles3D.new()
	var m := SphereMesh.new()
	m.radius = 0.035
	m.height = 0.05
	m.radial_segments = 5
	m.rings = 2
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(0.80, 0.70, 0.56)
	m.material = mat
	p.mesh = m
	p.amount = 18
	p.lifetime = 0.9
	p.one_shot = true
	p.explosiveness = 0.95
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(0.5, 0.08, 0.5)
	p.direction = n + Vector3(0, 0.6, 0)
	p.spread = 40.0
	p.initial_velocity_min = 0.8
	p.initial_velocity_max = 2.2
	p.scale_amount_min = 0.4
	p.scale_amount_max = 1.1
	p.gravity = Vector3(0, -5.0, 0)
	principal.ville.add_child(p)
	p.global_position = ou
	p.emitting = true
	p.finished.connect(p.queue_free)


func _ouvrir(id: String) -> void:
	Sons.jouer("jingle_bon", -4.0)
	Rumeur.fait("squat")
	Chronique.noter("squats")
	histoire.annoncer(Repliques.tirer("squats/voisin", communs("voisin")), 5.5)
	get_tree().create_timer(1.1).timeout.connect(func() -> void: Sons.jouer_ici("voisin", _facade_d_en_face(id), -4.0, 12.0))
	sauver()


func _facade_d_en_face(id: String) -> Vector3:
	var p := Masures.porte(id)
	return p[0] + p[1] * 8.0 + Vector3(0, 4.0, 0)


# --- Entrer, sortir ----------------------------------------------------------------------------------------------------------------------

func _entre(ou: String) -> void:
	var portage: Node = histoire.portage
	if not ou.begins_with("squat_"):
		if portage.objet != "" and portage.mains_prises():
			portage.laisser_a_la_porte(true)
			dire_apres("boutique", 0.9)
		return
	var id := ou.trim_prefix("squat_")
	interieurs.pieces[ou].set_meta("voile_jour", Chambre.JOUR[niveau(id)])
	chambre.ouvrir(id)
	interieurs.regler_heure(ou)
	_niveau_vu = niveau(id)
	joueur.global_position = (interieurs.pieces[ou] as Node3D).position + chambre.arrivee() + Vector3(0, 0.05, 0)
	Chronique.noter("visites_squats")
	if int(maisons[id]["visite"]) == 0:
		_visiter(id)


func dire_apres(cle: String, attente: float) -> void:
	await get_tree().create_timer(attente).timeout
	var mot := Repliques.tirer("squats/" + cle, communs(cle), true)
	if mot != "" and is_inside_tree():
		histoire.annoncer(mot, 5.0)


func _sorti(ou: String) -> void:
	histoire.portage.laisser_a_la_porte(false)
	histoire.portage.eclairer()
	if not ou.begins_with("squat_"):
		return
	var id := chambre.id
	amenager.fermer()
	chambre.fermer()
	if id != "" and (not _facades.has(id) or _facades[id].get_meta("etat") != _voulu(id)):
		rebatir(id)


## La première fois : la caméra fait le tour du propriétaire, et René dit ce qu'il en pense.
func _visiter(id: String) -> void:
	_affaire = true
	maisons[id]["visite"] = 1
	joueur.set("bloque", true)
	var f: Dictionary = Masures.fiches()[id]
	var piece: Node3D = chambre.piece
	var c: Array = chambre.fiche["curio"]
	var haut := float(chambre.fiche["hauteur"])
	var milieu := chambre.contour_milieu()
	var but := Vector3(c[2], c[3], c[4])
	var cam := Camera3D.new()
	cam.fov = 62.0
	cam.near = 0.05
	piece.add_child(cam)
	# De la porte vers la curiosité, en longeant la pièce.
	var de := Vector3(0.45, minf(haut - 0.45, 2.05), clampf(float(chambre.fiche["milieu"]), 0.6, 99.0))
	var recul := (Vector3(c[0], 0, c[1]) - Vector3(but.x, 0, but.z))
	recul = recul.normalized() if recul.length() > 0.1 else Vector3.LEFT
	var a := Vector3(but.x, minf(haut - 0.6, 1.62), but.z) + recul * 2.5
	a = Vector3(clampf(a.x, 0.5, milieu.x * 2.0 - 0.5), a.y, clampf(a.z, 0.5, milieu.y * 2.0 - 0.5))
	var regard_de := Vector3(milieu.x * 1.25, haut * 0.42, milieu.y)
	cam.current = true
	(joueur.get("corps_visuel") as Node3D).visible = false
	var titre := _carton(String(f["nom"]), String(f["idee"]))
	_passe = false
	var duree := 7.0
	var t := 0.0
	var dit := false
	while t < duree and not _passe:
		t += get_process_delta_time()
		var u := smoothstep(0.06, 0.96, t / duree)
		cam.position = de.lerp(a, u)
		cam.look_at(piece.global_position + regard_de.lerp(but, smoothstep(0.15, 0.85, t / duree)))
		titre.get_child(0).modulate.a = smoothstep(0.6, 1.5, t) * (1.0 - smoothstep(duree - 0.8, duree - 0.1, t))
		if t > 1.4 and not dit:
			dit = true
			Sons.dire_annonce(String(f["visite"][0]))
		await get_tree().process_frame
	titre.queue_free()
	cam.queue_free()
	(joueur.get("corps_visuel") as Node3D).visible = true
	(joueur.get("camera") as Camera3D).current = true
	joueur.set("bloque", false)
	_affaire = false
	if not dit or _passe:
		Sons.taire()
	sauver()
	await get_tree().create_timer(0.7).timeout
	if chambre.id == id:
		histoire.annoncer(String(f["visite"][1]), 7.5)
		dire_apres("vide", 9.5)


## Le nom de la maison, comme au début d'un film ; dessous, ce que c'était, et ce que René en dit.
func _carton(nom: String, idee: String) -> CanvasLayer:
	var couche := CanvasLayer.new()
	couche.layer = 32
	add_child(couche)
	var tout := Control.new()
	tout.set_anchors_preset(Control.PRESET_FULL_RECT)
	tout.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tout.modulate.a = 0.0
	couche.add_child(tout)
	var fond := Panel.new()
	fond.add_theme_stylebox_override("panel", Apparence.voile("centre", Vector2.ZERO, 0.72))
	fond.anchor_right = 1.0
	fond.anchor_top = 0.62
	fond.anchor_bottom = 0.94
	fond.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tout.add_child(fond)
	for l: Array in [[nom, 58, Apparence.OR_CLAIR, 0.66, 0.80], [idee, 26, Color("efe8d8"), 0.80, 0.90]]:
		var e := Label.new()
		e.text = l[0]
		e.anchor_left = 0.08
		e.anchor_right = 0.92
		e.anchor_top = l[3]
		e.anchor_bottom = l[4]
		e.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		e.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		e.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		if l[1] > 40:
			Apparence.en_titre(e, l[1], l[2])
		else:
			e.add_theme_font_size_override("font_size", l[1])
			e.add_theme_color_override("font_color", l[2])
		e.mouse_filter = Control.MOUSE_FILTER_IGNORE
		tout.add_child(e)
	return couche


func _input(event: InputEvent) -> void:
	if _affaire and chambre and chambre.id != "":
		if event.is_action_pressed(&"interagir") or event.is_action_pressed(&"ui_accept") or (event is InputEventScreenTouch and event.pressed) or (event is InputEventMouseButton and event.pressed):
			_passe = true
			get_viewport().set_input_as_handled()


# --- Dedans -----------------------------------------------------------------------------------------------------------------------------------

## Ce que fait la touche E ici, en minuscules ; vide s'il n'y a rien.
func action() -> String:
	if chambre.id == "" or occupe():
		return ""
	if histoire.portage.mains_prises():
		return "poser " + histoire.portage.le()
	if _quoi != null:
		return chambre.verbe(_quoi)
	return "poser " + histoire.portage.le() if histoire.portage.porte() else ""


func servir() -> bool:
	if chambre.id == "" or occupe():
		return false
	if histoire.portage.mains_prises() or (_quoi == null and histoire.portage.porte()):
		return _poser_ici()
	return _quoi != null and chambre.servir(_quoi)


## Ce que fait la touche G ici.
func seconde_action() -> String:
	return "aménager" if chambre.id != "" and not occupe() and not joueur.get("assis") else ""


func _poser_ici() -> bool:
	var nom: String = histoire.portage.objet
	var m: Dictionary = chambre.poser_devant(nom)
	if m.is_empty():
		remise[nom] = int(remise.get(nom, 0)) + 1
		histoire.portage.decharger()
		histoire.annoncer(Repliques.tirer("squats/plein", communs("plein")), 5.0)
	else:
		_deposer(m, histoire.portage.decharger())
	confort_change()
	sauver()
	return true


## L'objet descend de la tête du roi jusqu'à sa place.
func _deposer(m: Dictionary, de: Transform3D) -> void:
	var n := (m["noeud"] as Node3D).get_node("Objet") as Node3D
	var arrivee := Transform3D(Basis(Vector3.UP, m["angle"]), chambre.piece.global_position + m["ou"])
	var tw := create_tween()
	tw.tween_method(func(u: float) -> void:
		if is_instance_valid(n):
			n.global_transform = de.orthonormalized().interpolate_with(arrivee, u)
			n.global_position.y += sin(u * PI) * 0.12, 0.0, 1.0, 0.34).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	tw.tween_callback(func() -> void:
		if is_instance_valid(n):
			n.transform = Transform3D()
			Sons.jouer("meuble_pose", -3.0, clampf(1.25 - Trouvailles.boite(m["nom"]).size.length() * 0.22, 0.75, 1.2)))


## Un meuble est venu, parti, ou a changé de place : la maison a peut-être changé de rang.
func confort_change() -> void:
	if chambre.id == "":
		return
	var k := niveau(chambre.id)
	if k == _niveau_vu:
		return
	var monte := k > _niveau_vu
	_niveau_vu = k
	_reveiller(chambre.id)
	chambre.changer_de_niveau()
	if monte and not amenager.ouvert:
		feter()


## Un rang de plus : la maison a un nouveau titre, et on le dit une fois.
func feter() -> void:
	var f: Dictionary = niveaux()[_niveau_vu]
	Sons.jouer("jingle_objet" if _niveau_vu < 5 else "jingle_quete", -3.0)
	var mot := Repliques.tirer("squats/niveau%d" % _niveau_vu, f["mots"], true)
	histoire.annoncer("%s. %s" % [f["nom"], mot] if mot != "" else String(f["nom"]) + ".", 6.0)


# --- La carte, la pelote --------------------------------------------------------------------------------------------------------------------------------

## Pour guide.gd : où mène le fil d'or quand on demande le chemin de cette maison.
func but(id: String) -> Dictionary:
	return {"cle": "squat_" + id, "nom": nom_dit(id), "ou": Masures.porte(id)[0], "icone": "squat", "porte": true}


## Ce que le livre du roi en écrit : une maison n'a son nom qu'une fois ouverte.
func nom_dit(id: String) -> String:
	if ouvert(id):
		return Masures.fiches()[id]["nom"]
	return "Une maison fermée" if int(maisons[id]["vu"]) > 0 else "Une maison qui dort"


func etat_dit(id: String) -> String:
	if ouvert(id):
		var n := _noms(id).size()
		return "%s, %s" % [niveaux()[niveau(id)]["nom"], "encore vide" if n == 0 else ("un seul meuble" if n == 1 else "%d meubles" % n)]
	if int(maisons[id]["arrachees"]) > 0:
		return "Encore %s à la porte" % ["une planche", "deux planches"][PLANCHES - 1 - int(maisons[id]["arrachees"])]
	return "Des planches à arracher" if int(maisons[id]["vu"]) > 0 else "Vous n'y êtes pas encore passé"


func idee_dite(id: String) -> String:
	if ouvert(id):
		var noms := []
		for nom in _noms(id):
			if not nom in noms:
				noms.append(nom)
		if noms.is_empty():
			return Masures.fiches()[id]["idee"]
		var dits := PackedStringArray(noms.slice(0, 5).map(func(n: String) -> String: return Trouvailles.fiche(n)["nom"]))
		var reste := noms.size() - dits.size()
		if reste > 0:
			dits.append("%s autre%s merveille%s" % ["une" if reste == 1 else str(reste), "" if reste == 1 else "s", "" if reste == 1 else "s"])
		return Repliques.majuscule(", ".join(dits.slice(0, dits.size() - 1)) + (" et " if dits.size() > 1 else "") + dits[dits.size() - 1]) + "."
	return "Trois planches à arracher, et c'est chez vous." if int(maisons[id]["vu"]) > 0 else "Cherchez des planches aux fenêtres, et une couronne à la craie sur la porte."


## Ce que la rue peut donner. Les trésors des chasses ne se trouvent qu'à pied (tresors.gd).
static func objets() -> Array:
	return Trouvailles.fiches().keys().filter(func(nom: String) -> bool: return int(Trouvailles.fiche(nom).get("rare", 1)) > 0)
