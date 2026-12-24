extends Node3D
## Les gens d'un coin du dessous et leurs affaires. On ne les fabrique qu'à l'approche du roi, on les range quand il est loin.
## Qui se tient où, et avec quoi : cour.gd pour les rats de Grignote, mineurs.gd pour les ardoisières. Ce qu'ils disent et ce
## qui leur arrive : recit.gd et ses deux histoires.

const Perso := preload("res://scripts/personnage.gd")
const Rat := preload("res://scripts/rat.gd")
const Objets := preload("res://scripts/objets_dessous.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
const Effets := preload("res://scripts/effets.gd")
const Sons := preload("res://scripts/sons.gd")
## Leur corps arrête le roi, pas la caméra (joueur.gd).
const COUCHE := 4

## On ne les voit pas arriver, ni partir : dans la grande chambre, c'est de plus loin (mineurs.gd).
var pres := 40.0
var loin := 50.0
var dessous: Node3D
## L'histoire dont ils sont : royaume.gd ou fonds.gd.
var recit: Node3D
## Ceux qui sont là : id -> {"id", "nom", "noeud", "modele", "rat", "haut" (celle de son visage), "portee"}.
var gens := {}
## Et les choses : id -> son nœud.
var choses := {}


func preparer(p_dessous: Node3D, p_recit: Node3D) -> void:
	dessous = p_dessous
	recit = p_recit


# --- Qui se tient où ---------------------------------------------------------------------------------------------------------

## Le repère d'un point nommé d'un morceau : z vers où il regarde, y en haut.
static func repere(morceau: String, point: String) -> Transform3D:
	var p: Array = Morceaux.fiches()[morceau]["points"][point]
	return Transform3D(Basis(Vector3.UP, float(p[3])), Morceaux.origine(morceau) + Vector3(p[0], p[1], p[2]))


## Le même, déplacé et tourné dans son propre repère.
static func a_cote(r: Transform3D, decalage: Vector3, tourne := 0.0) -> Transform3D:
	return r * Transform3D(Basis(Vector3.UP, tourne), decalage)


## Qui devrait être là en ce moment : id -> [modèle (0 à 6 : un rat), nom, repère, portée].
func _distribution() -> Dictionary:
	return {}


# --- Arriver, partir -----------------------------------------------------------------------------------------------------------

## À chaque instant ou presque : ceux qui approchent arrivent, ceux qu'on laisse loin s'en vont.
func suivre(ici: Vector3) -> void:
	var l := _distribution()
	for id in gens.keys():
		var g: Dictionary = gens[id]
		if not l.has(id) or (g["noeud"] as Node3D).global_position.distance_to(ici) > loin or (l[id][2] as Transform3D).origin.distance_to(g["place"]) > 0.05:
			_renvoyer(id)
	for id: String in l:
		if not gens.has(id) and (l[id][2] as Transform3D).origin.distance_to(ici) < pres:
			_appeler(id, l[id])
	_ranger_les_choses(ici)


func _appeler(id: String, f: Array) -> void:
	var r: Transform3D = f[2]
	var n := Node3D.new()
	n.name = id.to_pascal_case()
	add_child(n)
	n.global_transform = r
	var rat: bool = f[0] is int
	var modele: Node3D
	var haut := 1.5
	if rat:
		modele = Rat.new()
		n.add_child(modele)
		modele.batir(f[0], f[1])
		modele.cible = dessous.principal.acteurs._yeux
		haut = modele.yeux()
	else:
		modele = Perso.creer(f[0])
		n.add_child(modele)
		modele.rotation.y = PI           # les gens regardent vers -z, les points vers +z
		dessous.principal.acteurs.inscrire(modele, f[0], f[1])
		haut = _visage(modele)
		n.set_meta("bulle", haut)
	n.set_meta("modele", modele)
	gens[id] = {"id": id, "nom": f[1], "noeud": n, "modele": modele, "rat": rat, "haut": haut, "portee": f[3], "place": r.origin}
	if _solide(id):
		_corps(n, 0.17 if rat else 0.26, 1.4)


## Celui-ci arrête-t-il le roi ?
func _solide(_id: String) -> bool:
	return true


## À quelle hauteur est son visage, sans compter le chapeau.
func _visage(modele: Node3D) -> float:
	var l := modele.find_children("*", "Skeleton3D", true, false)
	if l.is_empty():
		return Effets.hauteur(modele) - 0.19
	var sk := l[0] as Skeleton3D
	return (sk.global_transform * sk.get_bone_global_rest(sk.find_bone("tete"))).origin.y - modele.global_position.y + 0.13


## Un cylindre invisible : on ne marche pas sur les gens.
func _corps(n: Node3D, rayon: float, haut: float) -> void:
	var c := StaticBody3D.new()
	c.collision_layer = COUCHE
	c.collision_mask = 0
	var f := CollisionShape3D.new()
	var s := CylinderShape3D.new()
	s.radius = rayon
	s.height = haut
	f.shape = s
	f.position.y = haut * 0.5
	c.add_child(f)
	n.add_child(c)


func _renvoyer(id: String) -> void:
	(gens[id]["noeud"] as Node).queue_free()
	gens.erase(id)
	recit.adieu(id)


func vider() -> void:
	for id in gens.keys():
		_renvoyer(id)
	for id in choses:
		(choses[id] as Node).queue_free()
	choses.clear()


# --- Les choses -------------------------------------------------------------------------------------------------------------------

## Ce qui devrait être posé en ce moment : id -> son repère.
func _voulues() -> Dictionary:
	return {}


## De quoi est faite cette chose, une fois son nœud à sa place.
func _monter(id: String, n: Node3D) -> void:
	n.add_child(Objets.objet(id))


func _ranger_les_choses(ici: Vector3) -> void:
	var l := _voulues()
	for id in choses.keys():
		if not l.has(id) or (choses[id] as Node3D).global_position.distance_to(ici) > loin:
			(choses[id] as Node).queue_free()
			choses.erase(id)
	for id: String in l:
		if choses.has(id) or (l[id] as Transform3D).origin.distance_to(ici) > pres:
			continue
		var n := Node3D.new()
		n.name = id.to_pascal_case()
		add_child(n)
		n.global_transform = l[id]
		choses[id] = n
		_monter(id, n)


func _mur(n: Node3D, taille: Vector3, couche := 1) -> void:
	var c := StaticBody3D.new()
	c.collision_layer = couche
	c.collision_mask = 0
	var f := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = taille
	f.shape = b
	f.position.y = taille.y * 0.5
	c.add_child(f)
	n.add_child(c)


# --- À portée de voix --------------------------------------------------------------------------------------------------------------

## Celui à qui l'on parlerait : son id, ou rien.
func proche(ici: Vector3, permis: Callable) -> String:
	var mieux := ""
	var d := INF
	for id: String in gens:
		var g: Dictionary = gens[id]
		var p: Vector3 = (g["noeud"] as Node3D).global_position
		var e := Vector2(p.x - ici.x, p.z - ici.z).length()
		if e < minf(d, float(g["portee"])) and absf(p.y - ici.y) < 2.0 and permis.call(id):
			d = e
			mieux = id
	return mieux


func chose_proche(id: String, ici: Vector3, portee: float) -> bool:
	if not choses.has(id):
		return false
	var p: Vector3 = (choses[id] as Node3D).global_position
	return Vector2(p.x - ici.x, p.z - ici.z).length() < portee and absf(p.y - ici.y) < 2.0
