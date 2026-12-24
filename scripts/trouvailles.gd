extends Node3D
## Ce que les gens laissent sur les trottoirs d'Angers : un matelas contre un mur, un fauteuil, une lampe, un nain de jardin,
## parfois un piano. À chaque tournée des encombrants, la ville en ressort d'autres, ailleurs. Le roi ramasse (portage.gd) et
## meuble ses squats (squats.gd). Rien ne clignote et rien n'est écrit au-dessus : on voit, on s'approche, on prend.
##
## Le catalogue est dans donnees/squats.json (outils/squats/textes_objets.py), les modèles dans salles/ (« t_<nom> »).

const Interieurs := preload("res://scripts/interieurs.gd")
const Masures := preload("res://scripts/masures.gd")
const Chemin := preload("res://scripts/chemin.gd")
const Relief := preload("res://scripts/relief.gd")
const Tas := preload("res://scripts/maillage.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const Qualite := preload("res://scripts/qualite.gd")
const TRAIT := preload("res://shaders/contour.gdshader")
const OMBRE := preload("res://shaders/ombre_meuble.gdshader")
## La ville est découpée en cases ; on garnit celles qui sont proches, on oublie celles qui sont loin.
const COTE := 120.0
const VUE := 125.0
const OUBLI := 230.0
## Une tournée des encombrants, en secondes de jeu : ensuite, les trottoirs changent.
const TOURNEE := 900.0
## À moins de cette distance d'une maison condamnée, il y a toujours de quoi commencer.
const PRES_D_UN_SQUAT := 150.0
## Ce que le roi pose dehors y reste, jusqu'à ce nombre.
const LAISSES := 12
const PORTEE := 1.7
## Combien d'objets de chaque rareté.
const CHANCES := [0, 10, 5, 2]
## Ce que voit un objet cuit dans la rue : la lumière du jour, l'heure dorée, la nuit ; puis ce qu'en laisse la pluie.
const RUE := [Vector3(1.0, 0.99, 0.97), Vector3(0.98, 0.74, 0.58), Vector3(0.17, 0.21, 0.38)]
const PLUIE := Vector3(0.66, 0.70, 0.76)

static var _boites := {}

var histoire: Node3D
var joueur: CharacterBody3D
## Sauvegardés : ce que le roi a déjà trouvé (nom -> combien de fois), ce qu'il a pris pendant cette tournée, ce qu'il a posé dehors.
var connus := {}
var pris := {}
## Ce qu'il a pris en promenade, là où le joueur se tient pour de bon : à ne pas reprendre, mais à n'écrire nulle part.
var _pris_dehors := {}
var laisses := []

var _cases := {}          # case -> {"tour": tournée, "objets": [trouvaille]}
var _vue_a := Vector3.ZERO
var _tour := -1
var _dans := 1.0
var _place := PhysicsShapeQueryParameters3D.new()
var _debout := PhysicsShapeQueryParameters3D.new()


# --- Le catalogue ---------------------------------------------------------------------------------------------------

static func fiches() -> Dictionary:
	return Masures.donnees()["objets"]


static func fiche(nom: String) -> Dictionary:
	return fiches()[nom]


## La place que prend un objet, dans son propre repère : l'origine est au sol, au mur ou au plafond, il regarde vers +z.
static func boite(modele: String) -> AABB:
	if not _boites.has(modele):
		_boites[modele] = (load(Interieurs.DOSSIER + "t_%s.res" % modele) as Mesh).get_aabb()
	return _boites[modele]


## Le modèle d'un objet, avec sa lumière. `trait` : le contour d'encre des choses de la rue ; dans une pièce, rien n'en a.
static func maille(modele: String, avec_trait := false) -> MeshInstance3D:
	var mi := Interieurs.objet("t_" + modele, 0.42 if Qualite.reglages()["ombres"] else 0.0)
	if avec_trait:
		var encre := ShaderMaterial.new()
		encre.shader = TRAIT
		encre.set_shader_parameter("normales_lissees", false)
		encre.set_shader_parameter("epaisseur", 0.0012)
		encre.set_shader_parameter("epaisseur_min", 0.004)
		encre.set_shader_parameter("epaisseur_max", 0.05)
		(mi.material_override as ShaderMaterial).next_pass = encre
	return mi


static func eclairer(mi: MeshInstance3D, jour: Vector3, lampes := Vector3.ZERO) -> void:
	(mi.material_override as ShaderMaterial).set_shader_parameter("force_jour", jour)
	(mi.material_override as ShaderMaterial).set_shader_parameter("force_lampes", lampes)


## L'ombre sous un objet posé : un rectangle fondu, à l'emprise `b`.
static func ombre(b: AABB, force := 0.5) -> MeshInstance3D:
	var large := Vector2(b.size.x, b.size.z) * 0.5 + Vector2(0.09, 0.09)
	var plan := PlaneMesh.new()
	plan.size = (large + Vector2(0.16, 0.16)) * 2.0
	var m := ShaderMaterial.new()
	m.shader = OMBRE
	m.set_shader_parameter("demi", large)
	m.set_shader_parameter("force", force)
	var mi := MeshInstance3D.new()
	mi.name = "Ombre"
	mi.mesh = plan
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = Vector3(b.get_center().x, 0.012, b.get_center().z)
	return mi


## Comment un objet attend dehors : son modèle, et la rotation qui le met debout, penché contre le mur ou roulé. Posé par le
## roi au milieu du trottoir (`pose`), rien ne le retient : un cadre est couché sur le dos, un matelas est à plat.
static func dehors(nom: String, pose := false) -> Array:
	if pose and fiche(nom).get("dehors", "") != "roule":
		return [nom, Basis(Vector3.RIGHT, -PI / 2.0) if fiche(nom)["pose"] == "mur" else Basis()]
	match String(fiche(nom).get("dehors", "")):
		"debout":
			return [nom, Basis(Vector3.RIGHT, PI / 2.0 - 0.20)]
		"appuye":
			return [nom, Basis(Vector3.RIGHT, -0.17)]
		"roule":
			return [nom + "_roule", Basis()]
	return [nom, Basis()]


## La place que prend un objet posé là par le roi.
static func a_plat(nom: String) -> AABB:
	var d := dehors(nom, true)
	return Transform3D(d[1], Vector3.ZERO) * boite(d[0])


## L'objet tel qu'il attend sur le trottoir, posé au sol, le dos au mur : [nœud, emprise]. L'origine est au milieu de l'emprise.
static func dresser(nom: String, pose := false) -> Array:
	var d := dehors(nom, pose)
	var b: AABB = Transform3D(d[1], Vector3.ZERO) * boite(d[0])
	var n := Node3D.new()
	n.name = "Trouvaille"
	var mi := maille(d[0], true)
	mi.name = "Objet"
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	mi.transform = Transform3D(d[1], -Vector3(b.get_center().x, b.position.y, b.get_center().z))
	mi.visibility_range_end = 95.0
	mi.visibility_range_end_margin = 8.0
	n.add_child(mi)
	var emprise := AABB(Vector3(-b.size.x * 0.5, 0.0, -b.size.z * 0.5), b.size)
	var o := ombre(emprise, 0.42)
	o.position.y = 0.03
	o.visibility_range_end = 40.0
	n.add_child(o)
	return [n, emprise]


# --- État --------------------------------------------------------------------------------------------------------------

func preparer(p_histoire: Node3D) -> void:
	histoire = p_histoire
	joueur = histoire.joueur
	_place.collision_mask = 1
	_debout.collision_mask = 1
	var roi := CapsuleShape3D.new()
	roi.radius = 0.45
	roi.height = 1.9
	_debout.shape = roi
	Chemin.preparer()


func etat() -> Dictionary:
	return {"connus": connus, "pris": pris, "laisses": laisses.map(func(t: Dictionary) -> Array:
		return [t["nom"], snappedf(t["ou"].x, 0.01), snappedf(t["ou"].z, 0.01), snappedf(t["angle"], 0.01)])}


func charger(e: Dictionary) -> void:
	for case in _cases.keys():
		_vider(case)
	for t in laisses:
		if is_instance_valid(t.get("noeud")):
			t["noeud"].queue_free()
	connus = {}
	for nom in e.get("connus", {}):
		if fiches().has(nom):
			connus[nom] = int(e["connus"][nom])
	pris = {}
	for cle in e.get("pris", {}):
		pris[cle] = int(e["pris"][cle])
	laisses = []
	for l in e.get("laisses", []):
		if fiches().has(l[0]):
			laisses.append({"nom": l[0], "ou": Relief.au_sol(Vector3(l[1], 0, l[2])), "angle": float(l[3]), "cle": ""})
	_tour = -1


## La tournée en cours. Elle suit l'heure du jeu : dormir la fait avancer.
static func tournee() -> int:
	return floori(Cerveau.heure() / TOURNEE)


# --- Garnir les rues -------------------------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if histoire == null or not histoire.get("pret") or not is_visible_in_tree():
		return
	_dans -= delta
	if _dans > 0.0 or not Chemin.pret():
		return
	_dans = 0.3
	if lumiere() != _vue_a:          # le soir tombe, la pluie arrive
		_vue_a = lumiere()
		heure_changee()
	var ici := joueur.global_position
	if not Relief.dehors(ici):
		return
	if _tour != tournee():
		_tour = tournee()
		for cle in pris.keys():
			if int(pris[cle]) < _tour - 1:
				pris.erase(cle)
	_laisser_voir(ici)
	_garnir_autour(ici)


## Une case à la fois, la plus proche d'abord. Une case déjà garnie ne change pas sous les yeux du roi.
func _garnir_autour(ici: Vector3) -> void:
	var ici2 := Vector2(ici.x, ici.z)
	for case: Vector2i in _cases.keys():
		var loin := _distance(case, ici2)
		if loin > OUBLI or (loin > VUE * 0.8 and int(_cases[case]["tour"]) != _tour):
			_vider(case)
	var milieu := Vector2i(floori(ici.x / COTE), floori(ici.z / COTE))
	var mieux := VUE
	var choix = null
	for x in range(-2, 3):
		for z in range(-2, 3):
			var case := milieu + Vector2i(x, z)
			var d := _distance(case, ici2)
			if d < mieux and not _cases.has(case) and _batie(case):
				mieux = d
				choix = case
	if choix != null:
		_garnir(choix)


static func _distance(case: Vector2i, ici: Vector2) -> float:
	var r := Rect2(Vector2(case) * COTE, Vector2.ONE * COTE)
	return ici.distance_to(ici.clamp(r.position, r.end))


## Les murs de cette case sont-ils là ? Au sud, les quartiers se bâtissent à mesure qu'on avance (secteurs.gd).
func _batie(case: Vector2i) -> bool:
	var secteurs: Node = histoire.principal.secteurs
	if secteurs == null or secteurs.table.is_empty():
		return true
	var milieu := (Vector2(case) + Vector2(0.5, 0.5)) * COTE
	return secteurs.pret(Vector3(milieu.x, 0, milieu.y), COTE * 0.5)


func _vider(case: Vector2i) -> void:
	for t in _cases[case]["objets"]:
		if is_instance_valid(t.get("noeud")):
			t["noeud"].queue_free()
	_cases.erase(case)


func _garnir(case: Vector2i) -> void:
	var l := []
	_cases[case] = {"tour": _tour, "objets": l}
	var a := RandomNumberGenerator.new()
	a.seed = hash([case.x * 7919 + case.y, _tour, 43])
	var combien: int = [0, 1, 1, 1, 2, 2][a.randi() % 6]
	for id in Masures.fiches():
		var p := Vector2(Masures.fiches()[id]["x"], Masures.fiches()[id]["z"])
		if _distance(case, p) < PRES_D_UN_SQUAT * 0.5:
			combien = maxi(combien, 2 + a.randi() % 2)
	var rues := Chemin.morceaux(Rect2(Vector2(case) * COTE, Vector2.ONE * COTE)) if combien > 0 else []
	if rues.is_empty():
		return
	var espace := get_world_3d().direct_space_state
	var essais := 26
	for k in combien:
		var nom := _tirer(a)
		while essais > 0:
			essais -= 1
			var ou := _contre_un_mur(nom, rues[a.randi() % rues.size()], a, espace)
			if ou.is_empty() or l.any(func(t: Dictionary) -> bool: return t["ou"].distance_to(ou[0]) < 14.0):
				continue
			var cle := "%d,%d,%d" % [case.x, case.y, k]
			if maxi(int(pris.get(cle, -9)), int(_pris_dehors.get(cle, -9))) != _tour:
				var t := {"nom": nom, "ou": ou[0], "angle": ou[1], "cle": cle}
				_montrer(t, a)
				l.append(t)
			break


## Quel objet : les plus courants d'abord, et une fois sur deux quelque chose que le roi n'a jamais trouvé.
func _tirer(a: RandomNumberGenerator) -> String:
	var noms := fiches().keys()
	var neufs := noms.filter(func(n: String) -> bool: return not connus.has(n))
	if not neufs.is_empty() and a.randf() < 0.5:
		noms = neufs
	var total := 0
	for n in noms:
		total += CHANCES[int(fiche(n).get("rare", 1))]
	var x := a.randi() % total
	for n in noms:
		x -= CHANCES[int(fiche(n).get("rare", 1))]
		if x < 0:
			return n
	return noms[0]


## Une place le long d'une rue, le dos à un vrai mur : [où, angle], ou rien. Le sol y est plat, personne n'y a sa porte.
func _contre_un_mur(nom: String, rue: Array, a: RandomNumberGenerator, espace: PhysicsDirectSpaceState3D) -> Array:
	var p: Vector3 = (rue[0] as Vector3).lerp(rue[1], a.randf())
	p.y = Relief.hauteur(p.x, p.z)
	var le_long: Vector3 = rue[1] - rue[0]
	le_long.y = 0.0
	if le_long.length() < 0.5:
		return []
	var vers := le_long.normalized().cross(Vector3.UP) * (1.0 if a.randf() < 0.5 else -1.0)
	var touche := _rayon(espace, p + Vector3(0, 1.2, 0), vers, 15.0)
	if touche.is_empty() or absf(touche["normal"].y) > 0.1:
		return []
	var n: Vector3 = Vector3(touche["normal"].x, 0, touche["normal"].z).normalized()
	var pied: Vector3 = touche["position"]
	# Un vrai mur est droit et haut : on le touche encore un peu plus loin et bien au-dessus.
	var b: AABB = Transform3D(dehors(nom)[1], Vector3.ZERO) * boite(dehors(nom)[0])
	var cote := n.cross(Vector3.UP)
	var demi := maxf(b.size.x * 0.5, 0.35)
	for d: Vector3 in [cote * demi, -cote * demi, Vector3(0, 1.4, 0)]:
		var autre := _rayon(espace, pied + d + n * 0.6, -n, 0.9)
		if autre.is_empty() or absf(autre["position"].distance_to(pied + d)) > 0.12:
			return []
	var ou := pied + n * (b.size.z * 0.5 + 0.10)
	ou.y = Relief.hauteur(ou.x, ou.z)
	if absf(ou.y - p.y) > 1.6 or absf(Relief.hauteur(ou.x + cote.x * demi, ou.z + cote.z * demi) - Relief.hauteur(ou.x - cote.x * demi, ou.z - cote.z * demi)) > 0.10 + 0.10 * demi:
		return []
	if not _loin_des_portes(ou):
		return []
	var angle := atan2(n.x, n.z)
	var forme := BoxShape3D.new()
	forme.size = Vector3(b.size.x + 0.5, 1.3, b.size.z + 0.02)
	_place.shape = forme
	_place.transform = Transform3D(Basis(Vector3.UP, angle), ou + Vector3(0, 0.95, 0) + n * 0.02)
	if not espace.intersect_shape(_place, 1).is_empty():
		return []
	# Et de quoi se tenir devant.
	_debout.transform = Transform3D(Basis(), Relief.au_sol(ou + n * (b.size.z * 0.5 + 0.62), 1.10))
	if not espace.intersect_shape(_debout, 1).is_empty():
		return []
	return [ou, angle + (0.0 if fiche(nom).has("dehors") else a.randf_range(-0.10, 0.10))]


func _rayon(espace: PhysicsDirectSpaceState3D, de: Vector3, vers: Vector3, long: float) -> Dictionary:
	return espace.intersect_ray(PhysicsRayQueryParameters3D.create(de, de + vers * long, 1))


func _loin_des_portes(ou: Vector3) -> bool:
	var portes: Dictionary = histoire.interieurs.portes
	for id in portes:
		if absf(float(portes[id]["x"]) - ou.x) < 3.2 and absf(float(portes[id]["z"]) - ou.z) < 3.2:
			return false
	for id in Masures.fiches():
		if absf(float(Masures.fiches()[id]["x"]) - ou.x) < 8.0 and absf(float(Masures.fiches()[id]["z"]) - ou.z) < 8.0:
			return false
	for cle in histoire.lieux:
		if (histoire.lieux[cle] as Vector3).distance_to(ou) < 3.0:
			return false
	return true


# --- Montrer ------------------------------------------------------------------------------------------------------------------

## Met l'objet dans la rue, solide, éclairé comme elle, avec son bout de carton une fois sur deux.
func _montrer(t: Dictionary, a: RandomNumberGenerator = null) -> void:
	var d := dresser(t["nom"], t["cle"] == "")
	var n: Node3D = d[0]
	n.position = t["ou"]
	n.rotation.y = t["angle"]
	n.basis = Relief.assiette(n.basis, t["ou"].x, t["ou"].z)
	t["emprise"] = d[1]
	t["noeud"] = n
	var corps := StaticBody3D.new()
	corps.name = "Solide"
	corps.add_to_group("insaisissable")
	corps.collision_layer = 1
	var forme := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = Vector3((d[1] as AABB).size.x, clampf((d[1] as AABB).size.y, 0.25, 1.9), (d[1] as AABB).size.z)
	forme.shape = b
	forme.position.y = b.size.y * 0.5
	corps.add_child(forme)
	n.add_child(corps)
	if a != null and a.randf() < 0.55:
		_carton(n, d[1], a)
	add_child(n)
	_eclairer(n)


## Un bout de carton, quelques mots au feutre, contre l'objet.
func _carton(n: Node3D, emprise: AABB, a: RandomNumberGenerator) -> void:
	var mots: Array = Masures.donnees()["cartons"]
	var texte: String = mots[a.randi() % mots.size()]
	Masures.preparer_la_matiere()
	var m := Masures.new()
	m.t = Tas.new()
	m.fin = Tas.new()
	m.repere(Vector3.ZERO, Vector2(0, 1))
	var large := clampf(0.22 + texte.length() * 0.020, 0.34, 0.62)
	m.bloc(m.fin, 0.0, 0.0, large, 0.27, -0.006, 0.006, Masures.ton(Color(0.76, 0.60, 0.42)))
	m.ecrit(texte, 0.0, 0.140, 0.008, large - 0.06, 0.115, Color(0.16, 0.13, 0.20), true).visibility_range_end = 26.0
	var racine := Node3D.new()
	racine.name = "Carton"
	m._rendre(racine, "Mot", Masures._matiere, 60.0)
	racine.position = Vector3(emprise.end.x * a.randf_range(-0.5, 0.5), 0.0, emprise.end.z + 0.06)
	racine.basis = Basis(Vector3.UP, a.randf_range(-0.22, 0.22)) * Basis(Vector3.RIGHT, -0.24)
	n.add_child(racine)


## La lumière de la rue, à l'heure qu'il est.
func lumiere() -> Vector3:
	return RUE[clampi(int(histoire.principal.ambiance), 0, 2)] * (PLUIE if bool(histoire.principal.pluie) else Vector3.ONE)


func _eclairer(n: Node3D) -> void:
	eclairer(n.get_node("Objet") as MeshInstance3D, lumiere())


## L'heure ou le temps ont changé (squats.gd).
func heure_changee() -> void:
	for case in _cases:
		for t in _cases[case]["objets"]:
			_eclairer(t["noeud"])
	for t in laisses:
		if is_instance_valid(t.get("noeud")):
			_eclairer(t["noeud"])


# --- Prendre et poser -----------------------------------------------------------------------------------------------------------

## La trouvaille à portée de main, ou rien.
func proche(ici: Vector3) -> Dictionary:
	var mieux := PORTEE
	var choix := {}
	var pres := laisses.duplicate()
	var milieu := Vector2i(floori(ici.x / COTE), floori(ici.z / COTE))
	for x in range(-1, 2):
		for z in range(-1, 2):
			if _cases.has(milieu + Vector2i(x, z)):
				pres.append_array(_cases[milieu + Vector2i(x, z)]["objets"])
	for t in pres:
		if not is_instance_valid(t.get("noeud")) or absf(t["ou"].y - ici.y) > 2.0 or t["ou"].distance_to(ici) > 4.0:
			continue
		var d := loin_de(t["emprise"], (t["noeud"] as Node3D).global_transform.affine_inverse() * ici)
		if d < mieux:
			mieux = d
			choix = t
			t["pres"] = d
	return choix


## De ce point au bord d'une emprise, à plat.
static func loin_de(b: AABB, p: Vector3) -> float:
	var dx := maxf(maxf(b.position.x - p.x, p.x - b.end.x), 0.0)
	var dz := maxf(maxf(b.position.z - p.z, p.z - b.end.z), 0.0)
	return sqrt(dx * dx + dz * dz)


## Retire une trouvaille de la rue. Vrai si c'est la première fois que le roi trouve cet objet.
func prendre(t: Dictionary) -> bool:
	if is_instance_valid(t.get("noeud")):
		t["noeud"].queue_free()
	if t["cle"] == "":
		laisses.erase(t)
		return false
	(_pris_dehors if histoire.promenade.prive() else pris)[t["cle"]] = _tour
	for case in _cases:
		(_cases[case]["objets"] as Array).erase(t)
	connus[t["nom"]] = int(connus.get(t["nom"], 0)) + 1
	return int(connus[t["nom"]]) == 1


## Pose un objet dehors, là où il est : il y restera, et la partie s'en souvient.
func laisser(nom: String, ou: Vector3, angle: float) -> Dictionary:
	var t := {"nom": nom, "ou": Relief.au_sol(ou), "angle": angle, "cle": ""}
	laisses.append(t)
	while laisses.size() > LAISSES:         # la ville finit toujours par passer ramasser
		var vieux: Dictionary = laisses.pop_front()
		if is_instance_valid(vieux.get("noeud")):
			vieux["noeud"].queue_free()
	_montrer(t)
	return t


## Ce que le roi a laissé dehors ne se montre que s'il est dans les parages.
func _laisser_voir(ici: Vector3) -> void:
	for t in laisses:
		var pres: bool = (t["ou"] as Vector3).distance_to(ici) < VUE
		var la: bool = is_instance_valid(t.get("noeud"))
		if pres and not la:
			_montrer(t)
		elif la and not pres:
			t["noeud"].queue_free()
			t.erase("noeud")
