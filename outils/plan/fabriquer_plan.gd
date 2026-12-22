extends SceneTree
## Fabrique donnees/plan_pietons.json : où un piéton tient debout, case par case (1 m), sur
## toute la carte. La police et les loubards s'en servent pour trouver leur chemin.
##
## Utilisation, depuis le dossier du projet :
##   godot --headless --path . --script outils/plan/fabriquer_plan.gd -- --qualite=haute --sans-intro
## (qualité haute : tous les massifs sont posés). À refaire quand la ville change : le test
## automatique compare le plan aux murs et prévient s'il n'est plus à jour.
##
## Une case est libre si une capsule du gabarit d'un piéton n'y touche rien, si le sol n'y est pas trop
## raide et s'il n'y a pas de toit au-dessus (les auvents ne comptent pas : on passe dessous). Sur les
## quais de la gare, le sol est plus haut que le terrain ; au bord, la case du bas est fermée, et l'on
## monte par les rampes. Les poches fermées de moins de 25 cases sont effacées. Format : une ligne de
## bits par mètre de z, compressée (deflate) puis écrite en base64.

const Relief := preload("res://scripts/relief.gd")
const SORTIE := "res://donnees/plan_pietons.json"
const RAYON := 0.42
## Au-delà, un piéton glisse (degrés).
const PENTE := 40.0
const POCHE := 25


func _initialize() -> void:
	_fabriquer.call_deferred()


func _fabriquer() -> void:
	var principal := (load("res://scenes/principal.tscn") as PackedScene).instantiate() as Node3D
	root.add_child(principal)
	for f in 240:
		await physics_frame
		if principal.get("histoire") and principal.get("histoire").get("pret"):
			break
	# Ce qui bouge n'est pas un mur.
	principal.get_node("Sons").free()
	principal.get_node("Vie").free()
	principal.get_node("Joueur").set("collision_layer", 0)
	for f in 4:
		await physics_frame
	var limites: Array = (principal.get("ville") as Node3D).get_meta("limites")
	var x0 := floori(float(limites[0]) / 8.0) * 8
	var z0 := floori(float(limites[1]))
	var largeur := ceili((float(limites[2]) - x0) / 8.0) * 8
	var hauteur := ceili(float(limites[3])) - z0
	var espace := principal.get_world_3d().direct_space_state
	var gare: Node3D = principal.get("gare")
	var train: Array[RID] = []
	if gare:
		train = gare.corps_du_train()
	var dessus: Array[RID] = train.duplicate()
	for a in get_nodes_in_group("auvents"):
		dessus.append((a as CollisionObject3D).get_rid())
	var q := PhysicsShapeQueryParameters3D.new()
	q.exclude = train
	var capsule := CapsuleShape3D.new()
	capsule.radius = RAYON
	capsule.height = 1.8
	q.shape = capsule
	q.collision_mask = 1
	var debut := Time.get_ticks_msec()
	var libre := PackedByteArray()
	libre.resize(largeur * hauteur)
	# Ce que les quais et leurs rampes ajoutent au terrain.
	var quais := PackedFloat32Array()
	quais.resize(largeur * hauteur)
	var raide := cos(deg_to_rad(PENTE))
	for z in hauteur:
		for x in largeur:
			var p := Vector3(x0 + x + 0.5, 0.0, z0 + z + 0.5)
			var terrain := Relief.hauteur(p.x, p.z)
			p.y = gare.hauteur_du_sol(p) if gare else terrain
			quais[z * largeur + x] = p.y - terrain
			var rayon := PhysicsRayQueryParameters3D.create(p + Vector3(0, 120, 0), p + Vector3(0, 2.2, 0), 1, dessus)
			if not espace.intersect_ray(rayon).is_empty():
				continue
			# Il faut aussi un sol, pas trop raide : la carte s'arrête au bord.
			rayon = PhysicsRayQueryParameters3D.create(p + Vector3(0, 1.0, 0), p + Vector3(0, -0.6, 0), 1, train)
			var sol := espace.intersect_ray(rayon)
			if sol.is_empty() or (sol["normal"] as Vector3).y < raide:
				continue
			q.transform = Transform3D(Basis(), p + Vector3(0, 1.08, 0))
			if espace.intersect_shape(q, 1).is_empty():
				libre[z * largeur + x] = 1
		if z % 200 == 0:
			print("  ligne %d sur %d" % [z, hauteur])
	_fermer_les_marches(libre, quais, largeur, hauteur)
	var total := libre.count(1)
	_effacer_poches(libre, largeur, hauteur)
	var garde := libre.count(1)
	var bits := PackedByteArray()
	bits.resize(largeur / 8 * hauteur)
	for i in libre.size():
		if libre[i] == 1:
			bits[i >> 3] |= 1 << (i & 7)
	var texte := JSON.stringify({"version": 1, "x0": x0, "z0": z0, "largeur": largeur, "hauteur": hauteur,
		"cases": Marshalls.raw_to_base64(bits.compress(FileAccess.COMPRESSION_DEFLATE))})
	var f := FileAccess.open(SORTIE, FileAccess.WRITE)
	f.store_string(texte)
	f.close()
	print("plan : %d x %d cases, %d libres (%d dans des poches), %d Ko, %d s" % [largeur, hauteur, garde, total - garde,
		texte.length() / 1024, (Time.get_ticks_msec() - debut) / 1000])
	quit()


## Le bord d'un quai ne se franchit pas à pied : la case du bas est fermée.
func _fermer_les_marches(libre: PackedByteArray, quais: PackedFloat32Array, largeur: int, hauteur: int) -> void:
	for z in range(1, hauteur - 1):
		for x in range(1, largeur - 1):
			var i := z * largeur + x
			if libre[i] == 0 or quais[i] < 0.25:
				continue
			for v in [-1, 1, -largeur, largeur, -largeur - 1, -largeur + 1, largeur - 1, largeur + 1]:
				if quais[i] - quais[i + v] > 0.25:
					libre[i + v] = 0


## Inondation, sans récursivité : chaque poche trop petite est rebouchée.
func _effacer_poches(libre: PackedByteArray, largeur: int, hauteur: int) -> void:
	var tailles := {}
	for depart in libre.size():
		if libre[depart] != 1:
			continue
		var pile := PackedInt32Array([depart])
		var membres := PackedInt32Array()
		libre[depart] = 2
		while not pile.is_empty():
			var i := pile[pile.size() - 1]
			pile.remove_at(pile.size() - 1)
			membres.append(i)
			var x := i % largeur
			for v in [i - 1 if x > 0 else -1, i + 1 if x < largeur - 1 else -1, i - largeur, i + largeur]:
				if v >= 0 and v < largeur * hauteur and libre[v] == 1:
					libre[v] = 2
					pile.append(v)
		if membres.size() < POCHE:
			for i in membres:
				libre[i] = 0
		else:
			tailles[membres.size()] = int(tailles.get(membres.size(), 0)) + 1
	for i in libre.size():
		if libre[i] == 2:
			libre[i] = 1
	var liste := tailles.keys()
	liste.sort()
	liste.reverse()
	print("  étendues d'un seul tenant : ", liste.slice(0, 12))
