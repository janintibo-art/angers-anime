extends Node3D
## Les quartiers au sud du centre, jusqu'à Mûrs-Érigné (donnees/sud.bin, fabriqué par
## outils/fabriquer_sud.py) : 336 carrés de 320 m, bien trop pour tenir d'un coup dans un téléphone.
## Les carrés proches du joueur sont bâtis en détail, dans un fil à part, puis entrent dans la scène
## un morceau par image. Plus loin, chaque bâtiment n'est qu'une boîte et un toit : l'horizon n'est
## jamais vide. Ce qu'on laisse derrière soi est retiré.
##
## Le centre (donnees/angers_centre.json) reste toujours en place : rien n'y change.

const Constructeur := preload("res://scripts/constructeur_ville.gd")
const Tas := preload("res://scripts/maillage.gd")
const FICHIER := "res://donnees/sud.bin"
## Un carré qu'on quitte reste en place sur cette distance : on ne le rebâtit pas à chaque demi-tour.
const SURSIS := 150.0
## Au-dessus de cette altitude, le joueur est dans une salle : la ville attend.
const ALTITUDE_SALLES := 60.0
## Secondes entre deux coups d'œil quand il n'y a plus rien à bâtir autour du joueur.
const REPOS := 0.3

## Un carré vient d'entrer dans la scène en entier, ou va en sortir.
signal pose(cle: Vector2i, donnees: Dictionary)
signal retire(cle: Vector2i, donnees: Dictionary)

var reglages: Dictionary
var joueur: Node3D
var modele: Constructeur
var table := {}
var cote := 320.0
var coin := Vector2.ZERO
var carres := {}          # case -> Carre en place, ou en train d'entrer
var portee := 400.0       # distance des quartiers détaillés
var portee_loin := 2400.0
## Un lieu bâti d'avance : on le garde le temps que le roi y soit posé.
var _promis := Vector2.ZERO
var _promesse := 0.0
var _repos := 0.0

var _octets := PackedByteArray()
var _corps := 0
var _loin := {}           # case -> silhouette
var _tache := -1
var _commande: Carre = null
var _entrants: Array[Carre] = []
var _sortants: Array[Node] = []
var _mat_loin: ShaderMaterial


class Carre:
	var case := Vector2i.ZERO
	var lointain := false
	var noeud: Node3D = null        # dans la scène
	var fabrique: Node3D = null     # ce que le fil a bâti : ses enfants passent un à un dans `noeud`
	var donnees := {}
	var entier := false


func preparer(p_reglages: Dictionary, p_modele: Constructeur) -> bool:
	reglages = p_reglages
	modele = p_modele
	portee = float(reglages.get("distance_quartiers", 400.0))
	portee_loin = float(reglages.get("distance_horizon", 2400.0))
	_octets = FileAccess.get_file_as_bytes(FICHIER)
	if _octets.size() < 8:
		push_warning("Quartiers du sud introuvables : " + FICHIER)
		return false
	var tete := _octets.decode_u32(0)
	var lue: Variant = JSON.parse_string(_octets.slice(4, 4 + tete).get_string_from_utf8())
	if not lue is Dictionary:
		push_error("Quartiers du sud illisibles : " + FICHIER)
		return false
	table = lue
	_corps = 4 + tete
	cote = float(table["cote"])
	coin = Vector2(table["x0"], table["z0"])
	modele.preparer_modeles()
	_mat_loin = modele.mat_sol
	_murs_du_bord()
	return true


## Le bout du monde : des murs invisibles autour de la région.
func _murs_du_bord() -> void:
	var corps := StaticBody3D.new()
	corps.name = "Bords"
	corps.collision_layer = 1
	for b in table.get("bords", []):
		var forme := BoxShape3D.new()
		forme.size = Vector3(float(b[2]) - float(b[0]), 62.0, float(b[3]) - float(b[1]))
		Constructeur.ajouter_forme(corps, forme, Transform3D(Basis(), Vector3((float(b[0]) + float(b[2])) * 0.5, 30.0, (float(b[1]) + float(b[3])) * 0.5)))
	add_child(corps)


## La région couverte par les quartiers détaillés.
func region() -> Rect2:
	return Rect2(coin, Vector2(float(table.get("colonnes", 0)), float(table.get("rangs", 0))) * cote)


func case_de(p: Vector3) -> Vector2i:
	return Vector2i(floori((p.x - coin.x) / cote), floori((p.z - coin.y) / cote))


func _distance(case: Vector2i, ici: Vector2) -> float:
	var a := coin + Vector2(case) * cote
	return ici.distance_to(ici.clamp(a, a + Vector2(cote, cote)))


func _lire(rubrique: String, case: Vector2i) -> Dictionary:
	var place: Array = (table[rubrique] as Dictionary)["%d_%d" % [case.x, case.y]]
	var debut := _corps + int(place[0])
	var brut := _octets.slice(debut, debut + int(place[1])).decompress(int(place[2]), FileAccess.COMPRESSION_ZSTD)
	var d: Variant = JSON.parse_string(brut.get_string_from_utf8())
	return d if d is Dictionary else {}


# --- Choisir ce qu'il faut bâtir ----------------------------------------------------

## D'où l'on regarde : la caméra libre si elle vole, sinon le joueur.
func _ici() -> Vector3:
	if joueur == null:
		return Vector3.ZERO
	if joueur.get("camera_libre"):
		return (joueur.get("cam_libre") as Node3D).global_position
	return joueur.global_position


func _process(delta: float) -> void:
	if table.is_empty():
		return
	_promesse -= delta
	_faire_entrer()
	_faire_sortir()
	if _tache >= 0:
		if not WorkerThreadPool.is_task_completed(_tache):
			return
		_recevoir()
	# Quand tout est en place, un coup d'œil de temps en temps suffit.
	_repos -= delta
	if _repos > 0.0:
		return
	var p := _ici()
	if p.y > ALTITUDE_SALLES and not (joueur and joueur.get("camera_libre")):
		return
	var ici := Vector2(p.x, p.z)
	_ecarter(ici)
	var suivant := _choisir(ici)
	if suivant:
		_lancer(suivant)
	else:
		_repos = REPOS


## Le carré qui manque le plus : d'abord les quartiers détaillés, du plus proche au plus lointain,
## puis les silhouettes.
func _choisir(ici: Vector2) -> Carre:
	var mieux := INF
	var case := Vector2i.ZERO
	var lointain := false
	var c := Vector2i(floori((ici.x - coin.x) / cote), floori((ici.y - coin.y) / cote))
	var r := ceili(portee / cote)
	for i in range(c.x - r, c.x + r + 1):
		for j in range(c.y - r, c.y + r + 1):
			var k := Vector2i(i, j)
			if carres.has(k) or not (table["carres"] as Dictionary).has("%d_%d" % [i, j]):
				continue
			var d := _distance(k, ici)
			if d < portee and d < mieux:
				mieux = d
				case = k
	if mieux == INF:
		lointain = true
		r = ceili(portee_loin / cote)
		for i in range(c.x - r, c.x + r + 1):
			for j in range(c.y - r, c.y + r + 1):
				var k := Vector2i(i, j)
				if _loin.has(k) or not (table["loin"] as Dictionary).has("%d_%d" % [i, j]):
					continue
				var d := _distance(k, ici)
				if d < portee_loin and d < mieux:
					mieux = d
					case = k
	if mieux == INF:
		return null
	var nouveau := Carre.new()
	nouveau.case = case
	nouveau.lointain = lointain
	return nouveau


func _lancer(c: Carre) -> void:
	_commande = c
	if c.lointain:
		_loin[c.case] = c
		_tache = WorkerThreadPool.add_task(_fabriquer_silhouette.bind(c), false, "Horizon")
	else:
		carres[c.case] = c
		_tache = WorkerThreadPool.add_task(_fabriquer.bind(c), false, "Quartier")


func _recevoir() -> void:
	WorkerThreadPool.wait_for_task_completion(_tache)
	_tache = -1
	var c := _commande
	_commande = null
	if c.lointain:
		if c.fabrique:
			c.noeud = c.fabrique
			c.fabrique = null
			c.noeud.visible = not (carres.has(c.case) and (carres[c.case] as Carre).entier)
			add_child(c.noeud)
	else:
		c.noeud = Node3D.new()
		c.noeud.name = "Carre_%d_%d" % [c.case.x, c.case.y]
		add_child(c.noeud)
		_entrants.append(c)


# --- Faire entrer, faire sortir ---------------------------------------------------------

## Un morceau par image : ni le dessin ni la physique ne marquent d'arrêt.
func _faire_entrer() -> void:
	if _entrants.is_empty():
		return
	var c := _entrants[0]
	if c.fabrique.get_child_count() > 0:
		var n := c.fabrique.get_child(0)
		c.fabrique.remove_child(n)
		c.noeud.add_child(n)
		return
	c.fabrique.free()
	c.fabrique = null
	c.entier = true
	_entrants.pop_front()
	if _loin.has(c.case) and (_loin[c.case] as Carre).noeud:
		(_loin[c.case] as Carre).noeud.visible = false
	pose.emit(c.case, c.donnees)


func _faire_sortir() -> void:
	if _sortants.is_empty():
		return
	var n: Node = _sortants[0]
	if n.get_child_count() > 0:
		n.get_child(n.get_child_count() - 1).free()
	else:
		n.free()
		_sortants.pop_front()


func _ecarter(ici: Vector2) -> void:
	for case in carres.keys():
		var c: Carre = carres[case]
		if c.noeud == null or _distance(case, ici) <= portee + SURSIS:
			continue
		if _promesse > 0.0 and _distance(case, _promis) <= portee:
			continue
		if c.entier:
			retire.emit(case, c.donnees)
			if _loin.has(case) and (_loin[case] as Carre).noeud:
				(_loin[case] as Carre).noeud.visible = true
		else:
			# Il n'avait pas fini d'entrer.
			_entrants.erase(c)
			_sortants.append(c.fabrique)
			c.fabrique = null
		# Caché tout de suite : le démontage, morceau par morceau, dure plusieurs secondes.
		c.noeud.visible = false
		_sortants.append(c.noeud)
		carres.erase(case)
	for case in _loin.keys():
		var c: Carre = _loin[case]
		if c.noeud and _distance(case, ici) > portee_loin + SURSIS:
			c.noeud.visible = false
			_sortants.append(c.noeud)
			_loin.erase(case)


## Tout ce qui se trouve à moins de `rayon` mètres de ce point est-il bâti ?
func pret(p: Vector3, rayon := 60.0) -> bool:
	if table.is_empty():
		return true
	var ici := Vector2(p.x, p.z)
	var c := case_de(p)
	var r := ceili(rayon / cote)
	for i in range(c.x - r, c.x + r + 1):
		for j in range(c.y - r, c.y + r + 1):
			var k := Vector2i(i, j)
			if (table["carres"] as Dictionary).has("%d_%d" % [i, j]) and _distance(k, ici) < rayon and not (carres.has(k) and (carres[k] as Carre).entier):
				return false
	return true


## Hauteur de la colline à cet endroit du plan (la Roche de Mûrs) ; 0 partout ailleurs, la ville est plate.
static func relief(monde: World3D, p: Vector3) -> float:
	var rayon := PhysicsRayQueryParameters3D.create(Vector3(p.x, 80, p.z), Vector3(p.x, 0, p.z), 1)
	var touche := monde.direct_space_state.intersect_ray(rayon)
	return touche.position.y if not touche.is_empty() and (touche.collider as Node).is_in_group("relief") else 0.0


## Bâtit sur-le-champ ce qui entoure ce point, sans rendre la main (essais, arrivée d'un trajet
## qu'on a dormi) : l'image s'arrête le temps qu'il faut.
func batir(p: Vector3, rayon := 60.0, rayon_loin := 0.0) -> void:
	if table.is_empty():
		return
	var ici := Vector2(p.x, p.z)
	_promis = ici
	_promesse = 1.0
	if _tache >= 0:
		_recevoir()
	while not _entrants.is_empty():
		_faire_entrer()
	for lointain in [false, true]:
		var jusque := rayon_loin if lointain else rayon
		var places: Dictionary = table["loin" if lointain else "carres"]
		var c := case_de(p)
		var r := ceili(jusque / cote)
		for i in range(c.x - r, c.x + r + 1):
			for j in range(c.y - r, c.y + r + 1):
				var k := Vector2i(i, j)
				if (_loin if lointain else carres).has(k) or not places.has("%d_%d" % [i, j]) or _distance(k, ici) >= jusque:
					continue
				var nouveau := Carre.new()
				nouveau.case = k
				nouveau.lointain = lointain
				_lancer(nouveau)
				_recevoir()
				while not _entrants.is_empty():
					_faire_entrer()


## Données des carrés en place autour d'un point (le mobilier, les arbres, les passages).
func autour(p: Vector3, rayon := 60.0) -> Array[Dictionary]:
	var res: Array[Dictionary] = []
	var ici := Vector2(p.x, p.z)
	for case in carres:
		if (carres[case] as Carre).entier and _distance(case, ici) < rayon:
			res.append((carres[case] as Carre).donnees)
	return res


# --- Dans le fil à part -------------------------------------------------------------------

func _fabriquer(c: Carre) -> void:
	c.donnees = _lire("carres", c.case)
	c.fabrique = Constructeur.new(reglages, modele).construire_carre(c.donnees, coin + Vector2(c.case) * cote)
	# Une fois les murs bâtis, il ne reste à retenir que ce avec quoi l'on joue.
	for cle in ["prismes", "toits", "toitures", "fleches", "cheminees"]:
		c.donnees.erase(cle)


func _fabriquer_silhouette(c: Carre) -> void:
	var d := _lire("loin", c.case)
	var o := coin + Vector2(c.case) * cote
	var t := Tas.new()
	var z := Vector3.UP
	for s in d.get("s", []):
		var col := Constructeur.couleur(int(s[0]))
		var haut := float(s[1])
		var pts := PackedVector3Array()
		for anneau in s[2]:
			var n: int = anneau.size() / 2
			for i in n:
				pts.append(Vector3(anneau[i * 2], haut, anneau[i * 2 + 1]))
			if haut > 0.0:
				# La masse d'un bois : sa lisière, puis les cimes.
				var ombre := col.darkened(0.25)
				for i in n:
					var a := pts[pts.size() - n + i]
					var b := pts[pts.size() - n + (i + 1) % n]
					var dehors := Vector3(b.z - a.z, 0.0, a.x - b.x).normalized()
					var bas := Vector3(0, -haut, 0)
					t.triangle(a + bas, b + bas, b, dehors, ombre, z, z, z)
					t.triangle(a + bas, b, a, dehors, ombre, z, z, z)
		var tris: Array = s[3]
		for i in range(0, tris.size(), 3):
			t.triangle(pts[tris[i]], pts[tris[i + 1]], pts[tris[i + 2]], Vector3.UP, col, z, z, z)
	for b in d.get("b", []):
		var centre := Vector2(o.x + float(b[0]) * 0.1, o.y + float(b[1]) * 0.1)
		var angle := deg_to_rad(float(b[4]))
		var u := Vector2(cos(angle), sin(angle)) * float(b[2]) * 0.1
		var v := Vector2(-sin(angle), cos(angle)) * float(b[3]) * 0.1
		var h := float(b[5]) * 0.1
		var toit := float(b[6]) * 0.1
		var mur := Constructeur.couleur(int(b[7]))
		var tuile := Constructeur.couleur(int(b[8]))
		var coins := [centre - u - v, centre + u - v, centre + u + v, centre - u + v]
		# Les murs portent la trace de leurs fenêtres (toon.gdshader) : la nuit, l'horizon s'allume.
		var graine := absi(int(centre.x * 7.0 + centre.y * 13.0)) % 500
		var code := float(1 + 256 * ((3 if toit < 0.3 else 0) + 32 * graine))
		for k in 4:
			var p: Vector2 = coins[k]
			var q: Vector2 = coins[(k + 1) % 4]
			var dehors := ((p + q) * 0.5 - centre).normalized()
			var nn := Vector3(dehors.x, 0, dehors.y)
			var u2 := Vector2(code, p.distance_to(q))
			var ua := Vector2(0, h)
			var ub := Vector2(u2.y, h)
			t.triangle(Vector3(p.x, 0, p.y), Vector3(q.x, 0, q.y), Vector3(q.x, h, q.y), nn, mur, z, z, z, ua, ub, ub, u2)
			t.triangle(Vector3(p.x, 0, p.y), Vector3(q.x, h, q.y), Vector3(p.x, h, p.y), nn, mur, z, z, z, ua, ub, ua, u2)
		var s: Array[Vector3] = []
		for p in coins:
			s.append(Vector3(p.x, h, p.y))
		if toit < 0.3:
			t.triangle(s[0], s[1], s[2], Vector3.UP, tuile, z, z, z)
			t.triangle(s[0], s[2], s[3], Vector3.UP, tuile, z, z, z)
			continue
		var faite := u * maxf(1.0 - v.length() / maxf(u.length(), 0.1), 0.0)
		var f0 := Vector3(centre.x - faite.x, h + toit, centre.y - faite.y)
		var f1 := Vector3(centre.x + faite.x, h + toit, centre.y + faite.y)
		for pan in [[s[0], s[1], f1, f0], [s[2], s[3], f0, f1], [s[1], s[2], f1], [s[3], s[0], f0]]:
			var nrm := ((pan[1] - pan[0]) as Vector3).cross(pan[2] - pan[0]).normalized()
			if nrm.y < 0.0:
				nrm = -nrm
			t.triangle(pan[0], pan[1], pan[2], nrm, tuile, z, z, z)
			if pan.size() == 4 and faite.length() > 0.05:
				t.triangle(pan[0], pan[2], pan[3], nrm, tuile, z, z, z)
	if t.vide():
		return
	var mi := MeshInstance3D.new()
	mi.name = "Loin_%d_%d" % [c.case.x, c.case.y]
	mi.mesh = t.maillage(false)
	mi.material_override = _mat_loin
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	c.fabrique = mi


func _exit_tree() -> void:
	if _tache >= 0:
		WorkerThreadPool.wait_for_task_completion(_tache)
		_tache = -1
	if _commande and _commande.fabrique:
		_commande.fabrique.free()
	for c in _entrants:
		if c.fabrique:
			c.fabrique.free()
	_entrants.clear()
