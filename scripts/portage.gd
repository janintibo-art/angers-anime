extends Node
## Le roi porte ce qu'il a ramassé dans la rue : un matelas sur la tête, un miroir dans le dos, un lampadaire en guise de
## crosse. Ses mains vont se poser sur l'objet (mains.gd), il marche moins vite, il ne grimpe plus et ne se bat pas ;
## un coup, un malaise ou une arrestation, et tout tombe. Un seul objet à la fois : c'est déjà beaucoup pour un roi.
##
## E : ramasser, puis reposer. Au fond d'un squat, l'objet va se ranger avec les autres (squats.gd).

const Trouvailles := preload("res://scripts/trouvailles.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
const Mains := preload("res://scripts/mains.gd")
const Sons := preload("res://scripts/sons.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Relief := preload("res://scripts/relief.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Tas := preload("res://scripts/maillage.gd")
## Ce que vaut son pas selon la façon de porter.
const PAS := {"tete": 0.74, "chapeau": 1.0, "bras": 0.86, "dos": 0.92, "crosse": 0.95, "pousse": 0.90}
## De l'os de la tête au sommet de la couronne.
const SOMMET := 0.255
const EPAULE := Vector2(0.17, 1.40)
const LEVEE := 0.75              # secondes, du trottoir à la tête

var histoire: Node3D
var joueur: CharacterBody3D
## Ce qu'il porte ; vide : rien.
var objet := ""
## Laissé à la porte d'une boutique ou d'un ami : l'objet attend dehors.
var attend := false

## Ses mains, et si un autre s'en sert (une planche à arracher, une valse) : elles ne retombent pas toutes seules.
var mains: Mains
var pretees := false
## Il se penche pour prendre ou pour poser.
var occupe := false

var _corps: Node3D
var _tient: Node3D               # l'objet et ses sangles, enfant du corps du roi
var _depart := Transform3D()     # d'où il l'a pris, dans le repère du corps
var _monte := 1.0                # 0 au sol, 1 en place
var _tete := Vector3(0, 1.55, 0)
var _penche := Vector3.ZERO      # le ballant de l'objet, en retard sur la marche
var _vitesse := Vector3.ZERO
var _pare_chocs: CollisionShape3D
var _regle := {}                 # la fiche de l'objet porté


func preparer(p_histoire: Node3D) -> void:
	histoire = p_histoire
	joueur = histoire.joueur
	installer(joueur.get("corps_visuel"))


func installer(corps: Node3D) -> void:
	_corps = corps
	var sk := corps.find_children("*", "Skeleton3D", true, false)
	if sk.is_empty():
		return
	mains = Mains.new()
	mains.name = "Mains"
	if not mains.installer(sk[0], corps):
		mains.free()
		mains = null
		return
	sk[0].add_child(mains)
	mains.avant = _suivre


func porte() -> bool:
	return objet != "" and not attend


## Ses deux mains sont-elles occupées ? Un cône de chantier se porte comme une couronne : il les laisse libres.
func mains_prises() -> bool:
	return porte() and _regle.get("porte") != "chapeau"


## Ce qu'il reste de sa vitesse.
func pas() -> float:
	return float(PAS[_regle["porte"]]) if porte() else 1.0


## « le matelas », pour dire ce qu'on en fait.
func le() -> String:
	return String(_regle.get("le", ""))


# --- Prendre, garder, lâcher ----------------------------------------------------------------------------------------

## Charge un objet. `depuis` : où il est dans le monde, pour qu'on le voie monter ; sans cela, il est déjà en place.
func charger(nom: String, depuis = null) -> void:
	_vider()
	objet = nom
	if nom == "":
		return
	_regle = Trouvailles.fiche(nom)
	_tient = Node3D.new()
	_tient.name = "Fardeau"
	var mi := Trouvailles.maille(_modele(), true)
	mi.name = "Objet"
	mi.layers = 1 | Interieurs.COUCHE
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_tient.add_child(mi)
	_corps.add_child(_tient)
	_monte = 1.0
	if depuis != null:
		_depart = _corps.global_transform.affine_inverse() * (depuis as Transform3D)
		_monte = 0.0
	_vitesse = Vector3.ZERO
	_penche = Vector3.ZERO
	var place := _place()
	if mains:
		mains.buts = _prises(place)
		mains.prise = 0.0 if depuis != null else 1.0
	if _regle["porte"] == "dos":
		_sangles()
	if _regle["porte"] == "pousse" and joueur != null:
		_pare_chocs = CollisionShape3D.new()
		var b := BoxShape3D.new()
		b.size = Vector3(0.52, 0.5, 0.92)
		_pare_chocs.shape = b
		joueur.add_child(_pare_chocs)
		_roule = Sons.attacher("chariot", _tient, 5.0)
	eclairer()
	_suivre()


func _vider() -> void:
	if is_instance_valid(_tient):
		_tient.queue_free()
	_tient = null
	_roule = null
	if is_instance_valid(_pare_chocs):
		_pare_chocs.queue_free()
	_pare_chocs = null
	if mains:
		mains.buts = {}
	objet = ""
	attend = false
	_regle = {}


## Le repose ; rend sa place dans le monde au moment où il quitte ses mains.
func decharger() -> Transform3D:
	var ici := (_tient.get_node("Objet") as Node3D).global_transform if is_instance_valid(_tient) else _corps.global_transform
	_vider()
	return ici


## Une boutique, une soirée : l'objet reste dehors, et il y est encore quand le roi ressort.
func laisser_a_la_porte(oui: bool) -> void:
	attend = oui and objet != ""
	if is_instance_valid(_tient):
		_tient.visible = not attend


func _modele() -> String:
	return "tapis_roule" if objet == "tapis" else objet


# --- Dans la rue ----------------------------------------------------------------------------------------------------------

## Le roi se penche, prend, et l'objet monte à sa place. La première fois, il dit ce qu'il en pense.
func ramasser(t: Dictionary) -> void:
	if occupe or mains_prises() or not is_instance_valid(t.get("noeud")):
		return
	occupe = true
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	histoire.survie.equipement._rengainer_vite()
	_se_tourner(t["ou"])
	joueur.call("tenir", "fouiller")
	await get_tree().create_timer(0.42).timeout
	if is_instance_valid(t.get("noeud")):
		var depuis := (t["noeud"].get_node("Objet") as Node3D).global_transform
		var ou: Vector3 = t["ou"]
		var angle: float = t["angle"]
		var neuf: bool = histoire.trouvailles.prendre(t)
		var vieux := objet           # ce qu'il avait sur la tête prend la place : on échange
		if vieux != "":
			decharger()
			histoire.trouvailles.laisser(vieux, ou, angle)
		charger(t["nom"], depuis)
		Sons.jouer("meuble_leve", -4.0, _voix_du_bois())
		if t["cle"] != "":
			Chronique.noter("trouvailles")
		if neuf:
			histoire.annoncer(String(_regle["trouve"]), 6.5)
			if histoire.squats.ouvertes().is_empty():
				histoire.squats.dire_apres("sans_toit", 8.5)
		elif randf() < 0.34:
			histoire.annoncer(Repliques.tirer("squats/encore", _communs("encore"), true), 4.5)
	joueur.call("lacher")
	await get_tree().create_timer(0.35).timeout
	joueur.set("bloque", false)
	occupe = false
	histoire.sauvegarder()


## Pose devant lui ce qu'il porte. Faux s'il n'y a pas la place.
func poser_dehors() -> bool:
	if occupe or not porte():
		return false
	var place := _place_au_sol(objet)
	if place.is_empty():
		histoire.annoncer(Repliques.tirer("squats/serre", _communs("serre")), 3.5)
		return false
	_deposer(place)
	return true


func _deposer(place: Array) -> void:
	occupe = true
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	_se_tourner(place[0])
	joueur.call("tenir", "fouiller")
	var grave := _voix_du_bois()
	await get_tree().create_timer(0.30).timeout
	if porte():
		var nom := objet
		var de := decharger()
		var t: Dictionary = histoire.trouvailles.laisser(nom, place[0], place[1])
		var n := t["noeud"].get_node("Objet") as Node3D
		var arrivee := n.global_transform
		var tw := create_tween()
		tw.tween_method(func(u: float) -> void:
			if is_instance_valid(n):
				n.global_transform = de.orthonormalized().interpolate_with(arrivee, u)
				n.global_position.y += sin(u * PI) * 0.10, 0.0, 1.0, 0.32).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
		await tw.finished
		Sons.jouer("meuble_pose", -3.0, grave)
	joueur.call("lacher")
	joueur.set("bloque", false)
	occupe = false
	histoire.sauvegarder()


## Un coup, un malaise, des menottes : tout tombe, là où il est. S'il n'y a pas la place, cela se retrouve dans la remise.
func lacher_tout() -> void:
	if not mains_prises():
		return
	var nom := objet
	var place := _place_au_sol(nom) if Relief.dehors(joueur.global_position) and not histoire.promenade.prive() else []
	decharger()
	if place.is_empty():
		histoire.squats.remise[nom] = int(histoire.squats.remise.get(nom, 0)) + 1
	else:
		histoire.trouvailles.laisser(nom, place[0], place[1])
	Sons.jouer("meuble_pose", 0.0, 0.9)
	if not histoire.survie.malaise:
		histoire.annoncer(Repliques.tirer("squats/lacher", _communs("lacher"), true), 4.0)


## Il monte dans un bus ou un tram avec son fardeau : on ne le lui refuse pas, on le regarde (transports.gd).
func mot_du_voyage() -> String:
	return Repliques.tirer("squats/voyage", _communs("voyage"), true) if mains_prises() else ""


static func _communs(cle: String) -> Array:
	return Trouvailles.Masures.donnees()["communs"][cle]


## Un gros meuble tombe plus bas qu'une petite lampe.
func _voix_du_bois() -> float:
	return clampf(1.25 - Trouvailles.boite(_modele()).size.length() * 0.22, 0.75, 1.2) if objet != "" else 1.0


func _se_tourner(vers: Vector3) -> void:
	var d := vers - joueur.global_position
	if Vector2(d.x, d.z).length() > 0.2:
		var face := atan2(-d.x, -d.z)
		_corps.rotation.y = wrapf(_corps.rotation.y, face - PI, face + PI)
		create_tween().tween_property(_corps, "rotation:y", face, 0.18)


## Devant le roi, ou un peu de côté : [où, angle], ou rien. Le sol y est plat et personne ne s'y tient.
func _place_au_sol(nom: String) -> Array:
	var b := Trouvailles.a_plat(nom)
	var espace := joueur.get_world_3d().direct_space_state
	var q := PhysicsShapeQueryParameters3D.new()
	var forme := BoxShape3D.new()
	forme.size = Vector3(b.size.x, maxf(minf(b.size.y, 1.7) - 0.25, 0.1), b.size.z)
	q.shape = forme
	q.collision_mask = 1 | 4
	for ecart: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.6, -1.6, 2.3, -2.3, PI]:
		for loin: float in [0.45, 0.85]:
			var face := _corps.rotation.y + ecart
			var vers := Vector3(-sin(face), 0, -cos(face))
			var ou := joueur.global_position + vers * (loin + 0.30 + b.size.z * 0.5)
			ou.y = joueur.global_position.y
			var sol := espace.intersect_ray(PhysicsRayQueryParameters3D.create(ou + Vector3(0, 0.8, 0), ou - Vector3(0, 0.9, 0), 1, [joueur.get_rid()]))
			if sol.is_empty() or sol["normal"].y < 0.94 or absf(sol["position"].y - Relief.hauteur(ou.x, ou.z)) > 0.12:
				continue
			ou.y = sol["position"].y
			q.transform = Transform3D(Basis(Vector3.UP, face), ou + Vector3(0, 0.22 + forme.size.y * 0.5, 0))
			if espace.intersect_shape(q, 1).is_empty():
				return [ou, face]
	return []


# --- La place de l'objet ----------------------------------------------------------------------------------------------

## Où va l'objet dans le repère du corps : x à la droite du roi, y en haut, il regarde vers -z.
func _place() -> Transform3D:
	var c: Dictionary = _regle.get("charge", {})
	var b := Trouvailles.boite(_modele())
	var base := Basis(Vector3.UP, deg_to_rad(float(c.get("tour", 0))))
	var appui := float(c.get("appui", 0.0))
	if c.has("envers"):
		base = base * Basis(Vector3.BACK, PI)
	if c.has("couche"):
		base = base * Basis(Vector3.RIGHT, -PI / 2.0)
	base = base.scaled(Vector3.ONE * float(c.get("taille", 1.0)))
	var e := Transform3D(base, Vector3.ZERO) * b
	var milieu := e.get_center()
	match String(_regle["porte"]):
		"tete", "chapeau":
			var pose := e.position.y + appui if c.has("couche") else (base * Vector3(0, appui, 0)).y
			var sur := _tete + Vector3(0, SOMMET, 0)
			var t := Transform3D(base, sur - Vector3(milieu.x, pose, milieu.z))
			# Un grand objet balance un peu, comme s'il hésitait à tomber.
			var pivot := Transform3D(Basis.from_euler(Vector3(_penche.z, 0, -_penche.x)), sur)
			return pivot * Transform3D(Basis(), -sur) * t
		"dos":
			return Transform3D(base, Vector3(-milieu.x, 1.20 - milieu.y, 0.21 - e.position.z) + Vector3(0, _tete.y - 1.55, 0))
		"crosse":
			return Transform3D(base, Vector3(0.40, 0.05 + maxf(_tete.y - 1.55, -0.03), -0.24))
		"pousse":
			return Transform3D(base, Vector3(0, 0, -0.36 - e.end.z))
	var bas := clampf(1.13 - e.size.y * 0.5, 0.84, 1.02)
	return Transform3D(base, Vector3(-milieu.x, bas - e.position.y + (_tete.y - 1.55) * 0.8, -0.17 - e.end.z))


## Où poser les mains : dessous quand l'objet est large, sinon sur ses flancs. On tâte le modèle, il n'y a rien à régler.
func _prises(place: Transform3D) -> Dictionary:
	var p := String(_regle["porte"])
	if p == "chapeau":
		return {}
	if p == "crosse":
		return {"Right": {"ou": Vector3(0.375, 1.16, -0.24), "doigts": Vector3(-0.35, 0.10, -1), "paume": Vector3(1, 0, -0.35), "coude": Vector3(0.5, -1, 0.5)}}
	if p == "pousse":
		var barre := (place * Trouvailles.boite(_modele())).end
		return _paire(Vector3(0.17, barre.y - 0.01, barre.z - 0.03), Vector3(0, -0.15, -1), Vector3(0, -1, 0), Vector3(0.7, -0.7, 0.4))
	if p == "dos":
		return _paire(Vector3(0.145, 1.27, -0.15), Vector3(-0.35, 1, 0.1), Vector3(-0.2, 0, 1), Vector3(0.9, -1, 0.1))
	var tm := (load(Interieurs.DOSSIER + "t_%s.res" % _modele()) as Mesh).generate_triangle_mesh()
	var vers := place.affine_inverse()
	var buts := {}
	for s: float in [-1.0, 1.0]:
		var trouve := {}
		if p == "tete":
			var haut := _tete.y + SOMMET
			for x: float in [0.40, 0.36, 0.32, 0.28, 0.24]:
				var t := _tater(tm, vers, place, Vector3(s * x, haut - 0.50, -0.03), Vector3.UP, 0.80)
				if not t.is_empty() and Vector2(x - EPAULE.x, t[0].y - EPAULE.y).length() < 0.60:
					trouve = {"ou": t[0] + Vector3(0, -0.015, 0), "doigts": Vector3(s * 0.75, 0.12, 0.55), "paume": Vector3(0, 1, 0), "coude": Vector3(s, -0.35, -0.35)}
					break
			if trouve.is_empty():
				for dy: float in [0.03, 0.08, -0.05, 0.14, -0.12, 0.20]:
					var t := _tater(tm, vers, place, Vector3(s * 0.9, haut + dy, -0.02), Vector3(-s, 0, 0), 0.8)
					if not t.is_empty() and absf(t[0].x) > 0.10 and absf(t[0].x) < 0.46:
						trouve = {"ou": t[0], "doigts": Vector3(0, 1, 0), "paume": Vector3(-s, 0, 0), "coude": Vector3(s, -0.3, -0.4)}
						break
			if trouve.is_empty():
				trouve = {"ou": Vector3(s * 0.22, haut + 0.02, -0.03), "doigts": Vector3(0, 1, 0), "paume": Vector3(-s, 0, 0), "coude": Vector3(s, -0.3, -0.4)}
		else:
			var e := place * Trouvailles.boite(_modele())
			var z := clampf(e.get_center().z, -0.42, -0.26)
			for dy: float in [0.10, 0.16, 0.05, 0.24, 0.34]:
				var t := _tater(tm, vers, place, Vector3(s * 0.8, e.position.y + dy, z), Vector3(-s, 0, 0), 0.8)
				if not t.is_empty() and absf(t[0].x) < 0.34:
					trouve = {"ou": t[0] + Vector3(0, -0.02, 0), "doigts": Vector3(-s * 0.25, -0.12, -1), "paume": Vector3(-s, 0.35, 0), "coude": Vector3(s * 0.7, -1, 0.35)}
					break
			if trouve.is_empty():
				trouve = {"ou": Vector3(s * 0.12, e.position.y, z), "doigts": Vector3(0, 0, -1), "paume": Vector3(0, 1, 0), "coude": Vector3(s * 0.7, -1, 0.35)}
		buts["Left" if s < 0.0 else "Right"] = trouve
	return buts


func _paire(ou: Vector3, doigts: Vector3, paume: Vector3, coude: Vector3) -> Dictionary:
	var g := Vector3(-1, 1, 1)
	return {"Right": {"ou": ou, "doigts": doigts, "paume": paume, "coude": coude},
		"Left": {"ou": ou * g, "doigts": doigts * g, "paume": paume * g, "coude": coude * g}}


## Un rayon vers l'objet, dans le repère du corps : [où il le touche], ou rien.
static func _tater(tm: TriangleMesh, vers: Transform3D, place: Transform3D, de: Vector3, dans: Vector3, long: float) -> Array:
	var r := tm.intersect_ray(vers * de, (vers.basis * dans).normalized())
	if r.is_empty():
		return []
	var ou: Vector3 = place * (r["position"] as Vector3)
	return [ou] if ou.distance_to(de) <= long else []


## Deux sangles par-dessus les épaules : ce qu'il a dans le dos ne tient pas par la foi.
func _sangles() -> void:
	var t := Tas.new()
	var haut := (_place() * Trouvailles.boite(_modele())).end.y
	for s: float in [-1.0, 1.0]:
		var points := [Vector3(s * 0.12, minf(haut, 1.5) - 0.04, 0.23), Vector3(s * 0.13, 1.49, 0.13), Vector3(s * 0.14, 1.52, 0.03), Vector3(s * 0.145, 1.47, -0.09), Vector3(s * 0.145, 1.35, -0.145),
			Vector3(s * 0.145, 1.20, -0.155), Vector3(s * 0.17, 1.02, -0.10), Vector3(s * 0.17, 0.98, 0.08), Vector3(s * 0.12, 1.02, 0.23)]
		for i in points.size() - 1:
			t.barre(points[i], points[i + 1], 0.011, Color(0.46, 0.30, 0.18), 5)
	var mi := MeshInstance3D.new()
	mi.name = "Sangles"
	mi.mesh = t.maillage(false)
	mi.material_override = ShaderMaterial.new()
	(mi.material_override as ShaderMaterial).shader = preload("res://shaders/toon_objet.gdshader")
	_tient.add_child(mi)


# --- À chaque image -----------------------------------------------------------------------------------------------------

## Appelé par mains.gd, une fois le squelette dans sa pose du moment : l'objet suit la tête, les mains suivent l'objet.
func _suivre() -> void:
	if not is_instance_valid(_tient):
		return
	if mains and mains.is_inside_tree():
		_tete = mains.tete()
	var place := _place()
	var o := _tient.get_node("Objet") as Node3D
	if _monte >= 1.0:
		o.transform = place
	else:
		var u := smoothstep(0.18, 1.0, _monte)
		o.transform = _depart.interpolate_with(place, u)
		o.position.y += sin(u * PI) * 0.16
		if _regle["porte"] == "tete" and u < 0.95:      # il passe devant lui, pas à travers lui
			o.position.z -= sin(u * PI) * 0.34
	if _regle["porte"] == "pousse" and joueur != null:
		_poser_les_roues(o, place)
	if mains and _regle["porte"] != "chapeau" and _regle["porte"] != "pousse":
		var decal := place.origin - (_repos_de_l_objet if _repos_de_l_objet != Vector3.INF else place.origin)
		if decal.length() > 0.001 and decal.length() < 0.5:
			for cote in mains.buts:
				mains.buts[cote]["ou"] += decal
	_repos_de_l_objet = place.origin


var _repos_de_l_objet := Vector3.INF
var _roule: AudioStreamPlayer3D


## Les roues du chariot suivent la pente et les trottoirs.
func _poser_les_roues(o: Node3D, place: Transform3D) -> void:
	var devant := _corps.global_transform * (place.origin + Vector3(0, 0, -0.40))
	var derriere := _corps.global_transform * (place.origin + Vector3(0, 0, 0.35))
	var y1 := _sol(devant)
	var y2 := _sol(derriere)
	o.transform = Transform3D(Basis(Vector3.RIGHT, atan2(y1 - y2, 0.75)), place.origin + Vector3(0, lerpf(y1, y2, 0.55) - _corps.global_position.y, 0))
	if is_instance_valid(_pare_chocs):
		_pare_chocs.transform = Transform3D(Basis(Vector3.UP, _corps.rotation.y), Basis(Vector3.UP, _corps.rotation.y) * (place.origin + Vector3(0, 0.75, 0.05)))


func _sol(ou: Vector3) -> float:
	var y := joueur.global_position.y
	var r := joueur.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(ou + Vector3(0, 0.6, 0), ou - Vector3(0, 0.8, 0), 1, [joueur.get_rid()]))
	return clampf(r["position"].y, y - 0.35, y + 0.35) if not r.is_empty() else y


func _process(delta: float) -> void:
	if joueur != null and histoire != null:
		joueur.set("fardeau", pas())
	if objet == "" or joueur == null:
		if mains and not pretees:
			mains.prise = 0.0
		return
	if histoire != null and mains_prises() and (histoire.survie.malaise or not histoire.survie.bagarre.adversaires.is_empty()):
		lacher_tout()
		return
	if _monte < 1.0:
		_monte = minf(_monte + delta / LEVEE, 1.0)
	if mains:
		mains.prise = move_toward(mains.prise, 1.0, delta * 3.2)
	# Le ballant : l'objet retarde sur le roi, et chaque pas le fait pencher un peu.
	var v := _corps.global_basis.inverse() * joueur.velocity
	var acc := (v - _vitesse) / maxf(delta, 0.001)
	_vitesse = _vitesse.lerp(v, 1.0 - exp(-7.0 * delta))
	var allure := Vector2(v.x, v.z).length()
	if _roule:
		_roule.volume_db = lerpf(_roule.volume_db, linear_to_db(clampf(allure / 5.0, 0.0001, 0.8)), 1.0 - exp(-9.0 * delta))
		_roule.pitch_scale = clampf(0.80 + allure * 0.045, 0.8, 1.2)
		if allure > 0.3 and not _roule.playing:
			_roule.play(randf() * 2.0)
		elif allure < 0.05 and _roule.playing and _roule.volume_db < -45.0:
			_roule.stop()
	var but := Vector3(clampf(-acc.x * 0.006, -0.10, 0.10), 0, clampf(acc.z * 0.006, -0.10, 0.10))
	but.x += sin(Time.get_ticks_msec() * 0.0062) * 0.012 * minf(allure, 4.0)
	_penche = _penche.lerp(but, 1.0 - exp(-5.0 * delta))


## La lumière de la rue, ou celle de la pièce (squats.gd la donne).
func eclairer(jour = null, lampes := Vector3.ZERO) -> void:
	if not is_instance_valid(_tient):
		return
	if jour == null and histoire != null:
		jour = histoire.trouvailles.lumiere()
	Trouvailles.eclairer(_tient.get_node("Objet"), Vector3.ONE if jour == null else jour, lampes)
