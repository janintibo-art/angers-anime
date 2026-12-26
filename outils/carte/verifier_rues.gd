extends SceneTree
## Parcourt toutes les rues à pied, dans le jeu, contre les vrais murs : ce que preparer_rues.py a découpé, et où le
## fil d'or conduira le roi. Une capsule avance le long de chaque tronçon, monte les marches, contourne les poteaux et les
## voitures garées ; si elle ne passe pas, le tronçon est fermé.
##
##   godot --headless --path . --script outils/carte/verifier_rues.gd -- --sans-intro --qualite=haute --rues=rues.json --sortie=trace.json --bande=0/3
##
## La carte se partage en bandes du nord au sud, pour en lancer plusieurs à la fois ; ranger_rues.py les réunit.
## Le centre est toujours en place ; les quartiers d'à côté (scripts/secteurs.gd) se posent carré par carré.

const Relief := preload("res://scripts/relief.gd")
const RAYON := 0.34
const PAS := 0.8
## La capsule passe au-dessus de ce qu'on enjambe en marchant.
const SEUIL := 0.46
const ECART := 3.6
## Les colonnes de carrés de 320 m, de l'ouest à l'est (outils/etendue.py), et le centre, à part.
const OUEST := -6
const COLONNES := 20
const CENTRE := Vector2i(OUEST - 1, 0)
const DETOURS := [0.0, 0.6, -0.6, 1.2, -1.2, 1.8, -1.8, 2.6, -2.6, 3.4, -3.4]

var principal: Node3D
var espace: PhysicsDirectSpaceState3D
var corps: CharacterBody3D
var essai := PhysicsTestMotionParameters3D.new()
var dedans := PhysicsShapeQueryParameters3D.new()
var noeuds: Array
var aretes: Array
var haut := {}           # nœud -> sa place vérifiée, ou null s'il est dans un mur
var traces := {}         # arête -> points parcourus
var fermees := {}
var exclus: Array[RID] = []


func _initialize() -> void:
	_verifier.call_deferred()


func _option(nom: String, defaut := "") -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--%s=" % nom):
			return a.trim_prefix("--%s=" % nom)
	return defaut


func _verifier() -> void:
	var debut := Time.get_ticks_msec()
	var lu: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(_option("rues")))
	noeuds = lu["noeuds"]
	aretes = lu["aretes"]
	principal = (load("res://scenes/principal.tscn") as PackedScene).instantiate() as Node3D
	root.add_child(principal)
	for f in 400:
		await physics_frame
		if principal.get("histoire") and principal.get("histoire").get("pret"):
			break
	# Ce qui bouge n'est pas un mur ; plus personne n'attend les quartiers.
	var secteurs = principal.get("secteurs")
	for s: Signal in [secteurs.pose, secteurs.retire]:
		for c in s.get_connections():
			s.disconnect(c["callable"])
	for nom in ["Sons", "Vie", "Vehicules", "Police", "TramZ"]:
		if principal.has_node(nom):
			principal.get_node(nom).free()
	principal.get_node("Joueur").process_mode = Node.PROCESS_MODE_DISABLED
	principal.get_node("Joueur").set("collision_layer", 0)
	var gare: Node3D = principal.get("gare")
	if gare:
		exclus = gare.corps_du_train()
	corps = CharacterBody3D.new()
	corps.collision_layer = 0
	corps.collision_mask = 1
	var forme := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = RAYON
	capsule.height = 1.25
	forme.shape = capsule
	corps.add_child(forme)
	principal.add_child(corps)
	essai.margin = 0.01
	essai.exclude_bodies = exclus
	dedans.shape = capsule
	dedans.collision_mask = 1
	dedans.exclude = exclus
	for f in 4:
		await physics_frame
	espace = principal.get_world_3d().direct_space_state

	# Les tronçons de cette bande, rangés par carré.
	var b := _option("bande", "0/1").split("/")
	var lots := {}
	for k in aretes.size():
		var p: Array = aretes[k][5]
		var m := Vector2((float(p[0]) + float(p[p.size() - 2])) * 0.5, (float(p[1]) + float(p[p.size() - 1])) * 0.5)
		var case := Vector2i(floori((m.x + 1440.0) / 320.0), floori((m.y - 850.0) / 320.0))
		if m.y < 850.0 and absf(m.x) < 790.1:
			case = CENTRE
		@warning_ignore("integer_division")
		var bande := maxi(case.x - OUEST, 0) * int(b[1]) / COLONNES
		if bande == int(b[0]):
			if not lots.has(case):
				lots[case] = []
			lots[case].append(k)
	var cases := lots.keys()
	cases.sort_custom(func(u: Vector2i, v: Vector2i) -> bool: return u.x < v.x or (u.x == v.x and (u.y < v.y if u.x % 2 == 0 else u.y > v.y)))
	var n := 0
	for case in cases:
		if case != CENTRE:
			var c := Vector3(-1440.0 + (case.x + 0.5) * 320.0, 0.0, 850.0 + (case.y + 0.5) * 320.0)
			secteurs.batir(c, 300.0)
			for f in 3:
				await physics_frame
		_parcourir(lots[case])
		n += 1
		if n % 10 == 0:
			print("carrés %d/%d, tronçons %d, fermés %d, %d s" % [n, cases.size(), traces.size(), fermees.size(), (Time.get_ticks_msec() - debut) / 1000])
	var res := {"noeuds": {}, "traces": {}, "fermees": fermees.keys()}
	for k in haut:
		if haut[k] != null:
			var p: Vector3 = haut[k]
			res["noeuds"][str(k)] = [snappedf(p.x, 0.01), snappedf(p.y, 0.01), snappedf(p.z, 0.01)]
	for k in traces:
		var t := []
		for p in traces[k]:
			t.append_array([snappedf(p.x, 0.01), snappedf(p.y, 0.01), snappedf(p.z, 0.01)])
		res["traces"][str(k)] = t
	FileAccess.open(_option("sortie"), FileAccess.WRITE).store_string(JSON.stringify(res))
	print("TERMINE ouverts %d fermés %d en %d s" % [traces.size(), fermees.size(), (Time.get_ticks_msec() - debut) / 1000])
	OS.kill(OS.get_process_id())


## D'abord les tronçons qui partent de la terre ferme, puis ce qu'ils ont permis d'atteindre : les ponts.
func _parcourir(lot: Array) -> void:
	var reste := lot.duplicate()
	while true:
		var suite := []
		for k in reste:
			var a: Array = aretes[k]
			var i := int(a[0])
			var j := int(a[1])
			_poser(i)
			_poser(j)
			if haut.get(i) == null and haut.get(j) == null:
				suite.append(k)
				continue
			var pts := PackedVector2Array()
			for q in range(0, a[5].size(), 2):
				pts.append(Vector2(a[5][q], a[5][q + 1]))
			var trace := PackedVector3Array()
			if haut.get(i) != null:
				trace = _marcher(haut[i], pts, haut.get(j))
				if trace.is_empty() and haut.get(j) != null:
					pts.reverse()
					trace = _marcher(haut[j], pts, haut[i])
					trace.reverse()
			else:
				pts.reverse()
				trace = _marcher(haut[j], pts, null)
				trace.reverse()
			if trace.is_empty():
				fermees[k] = true
				continue
			traces[k] = trace
			if haut.get(i) == null:
				haut[i] = trace[0]
			if haut.get(j) == null:
				haut[j] = trace[trace.size() - 1]
		if suite.size() == reste.size():
			for k in suite:
				fermees[k] = true
			return
		reste = suite


## La place d'un carrefour : le sol, et un pas de côté s'il tombe dans un poteau ou dans un mur.
func _poser(k: int) -> void:
	if haut.has(k) or int(noeuds[k][2]) == 0:
		return
	var x := float(noeuds[k][0])
	var z := float(noeuds[k][1])
	haut[k] = null
	for r in [0.0, 0.5, 1.0, 1.6, 2.3]:
		for d in (1 if r == 0.0 else 8):
			var p := Vector3(x + r * cos(d * TAU / 8.0), 0.0, z + r * sin(d * TAU / 8.0))
			var h := Relief.hauteur(p.x, p.z)
			var t := _sol(Vector3(p.x, h, p.z), 1.15, 1.0)
			if is_nan(t):
				continue
			p.y = t
			if _libre(p):
				haut[k] = p
				return


func _sol(p: Vector3, dessus: float, dessous: float) -> float:
	var r := espace.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3(0, dessus, 0), p - Vector3(0, dessous, 0), 1, exclus))
	if r.is_empty() or (r["normal"] as Vector3).y < 0.55:
		return NAN
	return (r["position"] as Vector3).y


func _libre(p: Vector3) -> bool:
	dedans.transform = Transform3D(Basis(), p + Vector3(0, SEUIL + 0.625, 0))
	return espace.intersect_shape(dedans, 1).is_empty()


func _peut_aller(a: Vector3, b: Vector3) -> bool:
	essai.from = Transform3D(Basis(), Vector3(a.x, maxf(a.y, b.y) + SEUIL + 0.625, a.z))
	essai.motion = Vector3(b.x - a.x, 0, b.z - a.z)
	return not PhysicsServer3D.body_test_motion(corps.get_rid(), essai)


## Marche d'un bout à l'autre. Rend les points foulés, ou rien si l'on ne passe pas.
func _marcher(depart: Vector3, pts: PackedVector2Array, arrivee: Variant) -> PackedVector3Array:
	var trace := PackedVector3Array([depart])
	var ici := depart
	var ecart := 0.0
	var total := 0.0
	for k in pts.size() - 1:
		total += pts[k].distance_to(pts[k + 1])
	var s := PAS
	var k := 0
	var fait := 0.0
	while s < total - 0.3:
		while k < pts.size() - 2 and fait + pts[k].distance_to(pts[k + 1]) < s:
			fait += pts[k].distance_to(pts[k + 1])
			k += 1
		var d := (pts[k + 1] - pts[k]).normalized()
		var c := pts[k] + d * (s - fait)
		var n := Vector2(-d.y, d.x)
		var trouve := false
		for t in DETOURS:
			var e: float = ecart * 0.6 + t if absf(ecart) > 0.05 else t
			if absf(e) > ECART:
				continue
			var q := c + n * e
			var y := _sol(Vector3(q.x, ici.y, q.y), 1.0, 1.35)
			if is_nan(y):
				continue
			var la := Vector3(q.x, y, q.y)
			var plat := Vector2(la.x - ici.x, la.z - ici.z).length()
			if absf(y - ici.y) > maxf(plat * 1.05, 0.30) or not _peut_aller(ici, la) or not _libre(la):
				continue
			ici = la
			ecart = e
			trace.append(la)
			trouve = true
			break
		if not trouve:
			return PackedVector3Array()
		s += PAS
	if arrivee != null:
		var but: Vector3 = arrivee
		if absf(but.y - ici.y) > maxf(Vector2(but.x - ici.x, but.z - ici.z).length() * 1.1, 0.45) or not _peut_aller(ici, but):
			return PackedVector3Array()
		trace.append(but)
	else:
		var f := pts[pts.size() - 1]
		var y := _sol(Vector3(f.x, ici.y, f.y), 1.0, 1.35)
		if not is_nan(y) and _peut_aller(ici, Vector3(f.x, y, f.y)):
			trace.append(Vector3(f.x, y, f.y))
	return trace
