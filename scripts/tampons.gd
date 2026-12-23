extends Node3D
## Les quatorze plaques d'égout que le roi peut soulever, posées sur les trottoirs au-dessus de leur regard, avec une couronne
## à la craie dessus. Rien ne clignote : on les reconnaît en regardant ses pieds. La première attend près de la statue.

const Objets := preload("res://scripts/objets_dessous.gd")
const Relief := preload("res://scripts/relief.gd")
const VUE := 90.0
const PORTEE := 1.45
## Au bord du trou, c'est le trou qui répond ; un pas en arrière, c'est Régine.
const AU_BORD := 1.1
## La première, sous la statue : un parasol, deux barrières, un tabouret, et Régine derrière le trou.
const CHANTIER := "roi"
const REGINE := Vector3(-0.66, 0, -0.52)
const BARRIERES := [[Vector3(0, 0.5, -1.22), Vector3(1.4, 1.0, 0.44)], [Vector3(-1.55, 0.5, 0), Vector3(0.44, 1.0, 1.4)], [Vector3(-1.12, 0.3, 0.62), Vector3(0.34, 0.6, 0.34)]]
## Ce qui arrête le roi, mais pas la caméra (joueur.gd).
const COUCHE := 4

var dessous: Node3D
var _noeuds := {}
var _camp: Node3D
var _dans := 0.0


func preparer(p_dessous: Node3D) -> void:
	dessous = p_dessous


## Où est la plaque de ce regard, dans la ville.
func ou(id: String) -> Vector3:
	var r: Dictionary = dessous.plan()["regards"][id]
	var t: Array = r["tampon"]
	return Relief.au_sol(Vector3(t[0], 0, t[1]), t[2])


## Le camp de Régine, tourné vers la statue. Son coin ouvert est entre x et z.
func repere_du_camp() -> Transform3D:
	var p := ou(CHANTIER)
	var vers: Array = dessous.plan()["regards"][CHANTIER]["vers"]
	return Transform3D(Basis(Vector3.UP, atan2(vers[0], vers[1]) - PI * 0.25), p)


## Où elle se tient, et vers où elle regarde (z).
func place_de_regine() -> Transform3D:
	var r := repere_du_camp()
	var p := Relief.au_sol(r * REGINE)
	return Transform3D(r.basis * Basis(Vector3.UP, PI * 0.25), p)


func _monter_le_camp() -> void:
	_camp = Node3D.new()
	_camp.name = "CampDeRegine"
	add_child(_camp)
	_camp.global_transform = repere_du_camp()
	_camp.add_child(Objets.objet("chantier", false))
	var c := StaticBody3D.new()
	c.collision_layer = COUCHE
	c.collision_mask = 0
	for b in BARRIERES:
		var f := CollisionShape3D.new()
		var s := BoxShape3D.new()
		s.size = b[1]
		f.shape = s
		f.position = b[0]
		c.add_child(f)
	_camp.add_child(c)


func suivre(delta: float) -> void:
	_dans -= delta
	if _dans > 0.0:
		return
	_dans = 0.4
	var ici: Vector3 = dessous.joueur.global_position
	for id: String in dessous.plan()["regards"]:
		var p := ou(id)
		var pres := Vector2(p.x - ici.x, p.z - ici.z).length() < VUE
		if pres and not _noeuds.has(id):
			_poser(id, p)
		elif not pres and _noeuds.has(id):
			(_noeuds[id] as Node3D).queue_free()
			_noeuds.erase(id)
	if _noeuds.has(CHANTIER) and _camp == null:
		_monter_le_camp()
	elif not _noeuds.has(CHANTIER) and _camp != null:
		_camp.queue_free()
		_camp = null


func _poser(id: String, p: Vector3) -> void:
	var n := Objets.objet("plaque_ouverte" if dessous.ouvertes.has(id) else "plaque", false)
	n.name = "Plaque_" + id
	var haut := Relief.normale(p.x, p.z, 0.6)
	var le_long := haut.cross(Vector3(0, 0, 1)).normalized()
	n.transform = Transform3D(Basis(le_long, haut, le_long.cross(haut)), p + haut * 0.008)
	add_child(n)
	_noeuds[id] = n


## Les plaques ont changé (l'une s'est ouverte) : on les refait.
func montrer() -> void:
	for id in _noeuds:
		(_noeuds[id] as Node3D).queue_free()
	_noeuds = {}
	_dans = 0.0


## La plaque qu'il a sous les pieds, ou Régine si elle a quelque chose à dire : [où, qui ou lequel], ou rien. La première
## fois, elle parle avant qu'on descende.
func proche(ici: Vector3) -> Array:
	var plaque := []
	var loin := INF
	for id: String in _noeuds:
		var p: Vector3 = (_noeuds[id] as Node3D).position
		var e := Vector2(p.x - ici.x, p.z - ici.z).length()
		if absf(p.y - ici.y) < 1.6 and e < minf(PORTEE, loin):
			loin = e
			plaque = [p, id]
	var r: Node3D = dessous.royaume
	if (loin > AU_BORD or r.etape == "inconnu") and r.cour.gens.has("regine") and r.cour.proche(ici, r.a_dire) == "regine":
		return [(r.cour.gens["regine"]["noeud"] as Node3D).global_position, "regine"]
	return plaque


## Un pas à côté de la plaque, là où il y a de la place.
func a_cote(id: String) -> Vector3:
	var p := ou(id)
	var debut := 0.7
	if id == CHANTIER:
		var v: Vector3 = place_de_regine().basis.z      # du côté où il n'y a pas de barrière
		debut = atan2(v.z, v.x)
	for d in [0.95, 1.3]:
		for k in 8:
			var a := debut + TAU * ceilf(k / 2.0) / 8.0 * (1.0 if k % 2 == 0 else -1.0)
			var q := Relief.au_sol(p + Vector3(cos(a), 0, sin(a)) * float(d))
			if absf(q.y - p.y) < 0.5 and dessous.joueur.call("_place_libre", q):
				return q + Vector3(0, 0.08, 0)
	return p + Vector3(0, 0.08, 0)
