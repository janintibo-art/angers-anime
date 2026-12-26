extends Node3D
## Les quartiers autour du centre : au sud jusqu'à Mûrs-Érigné (donnees/sud.bin), à l'ouest jusqu'à la Baumette
## (donnees/ouest.bin), fabriqués par outils/fabriquer_sud.py : 423 carrés de 320 m, bien trop pour tenir d'un coup
## dans un téléphone.
## Les carrés proches du joueur sont bâtis en détail, dans un fil à part, puis entrent dans la scène
## un morceau par image. Plus loin, chaque bâtiment n'est qu'une boîte et un toit : l'horizon n'est
## jamais vide. Ce qu'on laisse derrière soi est retiré.
##
## Le centre (donnees/angers_centre.json) reste toujours en place : rien n'y change.

const Constructeur := preload("res://scripts/constructeur_ville.gd")
const Tas := preload("res://scripts/maillage.gd")
const Relief := preload("res://scripts/relief.gd")
const Paquet := preload("res://scripts/paquet.gd")
const Eau := preload("res://scripts/eau.gd")
const Emprises := preload("res://scripts/emprises.gd")
## Tous sur la même grille. Quand deux fichiers connaissent un même carré, le dernier l'emporte : ouest.bin refait les
## silhouettes de sud.bin là où l'horizon est devenu un quartier.
const FICHIERS := ["res://donnees/sud.bin", "res://donnees/ouest.bin"]
## Le centre, qui reste toujours en place : ses bords, en mètres (outils/etendue.py).
const CENTRE := Rect2(-790.12, -610.22, 1580.24, 1460.22)
## Un carré qu'on quitte reste en place sur cette distance : on ne le rebâtit pas à chaque demi-tour.
const SURSIS := 150.0
## Au-dessus de cette altitude, le joueur est dans une salle : la ville attend.
## Secondes entre deux coups d'œil quand il n'y a plus rien à bâtir autour du joueur.
const REPOS := 0.3
## Ce qu'une image accorde au menu décor qui entre ou qui sort, en millionièmes de seconde.
const POIGNEE := 600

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

var _ou := {"carres": {}, "loin": {}}       # carré « i_j » -> le Paquet où il est rangé
var _loin := {}           # case -> silhouette
var _tache := -1
var _commande: Carre = null
var _entrants: Array[Carre] = []
var _sortants: Array[Node] = []
var _mat_loin: ShaderMaterial
## Là où le jeu a bâti ce que la carte ne connaît pas (emprises.gd) : les contours, et le rectangle qui les contient tous.
var _reserves: Array[PackedVector2Array] = []
var _cadre_reserve := Rect2()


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
	table = {"carres": {}, "loin": {}}
	for f in FICHIERS:
		var p := Paquet.new()
		if not p.ouvrir(f):
			table = {}
			return false
		for cle in ["cote", "x0", "z0", "bords"]:
			table[cle] = p.table[cle]
		for rubrique in _ou:
			for cle in (p.table[rubrique] as Dictionary):
				_ou[rubrique][cle] = p
				table[rubrique][cle] = true
	cote = float(table["cote"])
	coin = Vector2(table["x0"], table["z0"])
	modele.preparer_modeles()
	_mat_loin = modele.mat_sol
	_murs_du_bord()
	_reserves = Emprises.lire()
	for contour in _reserves:
		_cadre_reserve = Emprises.cadre(contour) if _cadre_reserve.size == Vector2.ZERO else _cadre_reserve.merge(Emprises.cadre(contour))
	return true


## Le bout du monde : des murs invisibles autour de la carte entière, tels que le dernier fichier les donne.
func _murs_du_bord() -> void:
	var corps := StaticBody3D.new()
	corps.name = "Bords"
	corps.add_to_group("insaisissable")
	corps.collision_layer = 1
	for b in table.get("bords", []):
		var forme := BoxShape3D.new()
		forme.size = Vector3(float(b[2]) - float(b[0]), 100.0, float(b[3]) - float(b[1]))
		Constructeur.ajouter_forme(corps, forme, Transform3D(Basis(), Vector3((float(b[0]) + float(b[2])) * 0.5, 45.0, (float(b[1]) + float(b[3])) * 0.5)))
	add_child(corps)


## Y a-t-il un quartier détaillé en ce point ? Contre le bord du centre, trois carrés de l'ouest n'ont que dix mètres de large.
func couvre(p: Vector3) -> bool:
	var c := case_de(p)
	return not table.is_empty() and not CENTRE.has_point(Vector2(p.x, p.z)) and (table["carres"] as Dictionary).has("%d_%d" % [c.x, c.y])


func case_de(p: Vector3) -> Vector2i:
	return Vector2i(floori((p.x - coin.x) / cote), floori((p.z - coin.y) / cote))


func _distance(case: Vector2i, ici: Vector2) -> float:
	var a := coin + Vector2(case) * cote
	return ici.distance_to(ici.clamp(a, a + Vector2(cote, cote)))


func _lire(rubrique: String, case: Vector2i) -> Dictionary:
	var cle := "%d_%d" % [case.x, case.y]
	return (_ou[rubrique][cle] as Paquet).json(rubrique, cle)


func _octets(rubrique: String, sorte: String, case: Vector2i) -> PackedByteArray:
	var cle := "%d_%d" % [case.x, case.y]
	return (_ou[rubrique][cle] as Paquet).octets(sorte, cle)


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
	if not Relief.dehors(p) and not (joueur and joueur.get("camera_libre")):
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

## Un gros morceau par image, ou une poignée d'arbres, de massifs et de bancs : ni le dessin ni la physique ne
## marquent d'arrêt.
func _faire_entrer() -> void:
	if _entrants.is_empty():
		return
	var c := _entrants[0]
	if c.fabrique.get_child_count() > 0:
		var fin := Time.get_ticks_usec() + POIGNEE
		while c.fabrique.get_child_count() > 0:
			var n := c.fabrique.get_child(0)
			c.fabrique.remove_child(n)
			c.noeud.add_child(n)
			if not n is MultiMeshInstance3D or Time.get_ticks_usec() > fin:
				break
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
	if n.get_child_count() == 0:
		n.free()
		_sortants.pop_front()
		return
	var fin := Time.get_ticks_usec() + POIGNEE
	while n.get_child_count() > 0:
		var dernier := n.get_child(n.get_child_count() - 1)
		var leger := dernier is MultiMeshInstance3D
		dernier.free()
		if not leger or Time.get_ticks_usec() > fin:
			break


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
	# Ni buisson ni arbre de la carte dans une emprise réservée : presque aucun quartier n'en touche une.
	if not _reserves.is_empty() and Rect2(coin + Vector2(c.case) * cote, Vector2(cote, cote)).grow(4.0).intersects(_cadre_reserve):
		for cle in ["vegetation", "arbres"]:
			if c.donnees.has(cle):
				c.donnees[cle] = Emprises.degager(c.donnees[cle], _reserves)
	var sols := _octets("carres", "sols", c.case)
	c.fabrique = Constructeur.new(reglages, modele).construire_carre(c.donnees, coin + Vector2(c.case) * cote, sols)
	# Une fois les murs bâtis, il ne reste à retenir que ce avec quoi l'on joue.
	for cle in ["prismes", "toits", "toitures", "fleches", "cheminees"]:
		c.donnees.erase(cle)


func _fabriquer_silhouette(c: Carre) -> void:
	var d := _lire("loin", c.case)
	var o := coin + Vector2(c.case) * cote
	var t := Tas.new()
	var z := Vector3.UP
	for b in d.get("b", []):
		var centre := Vector2(o.x + float(b[0]) * 0.1, o.y + float(b[1]) * 0.1)
		var angle := deg_to_rad(float(b[4]))
		var u := Vector2(cos(angle), sin(angle)) * float(b[2]) * 0.1
		var v := Vector2(-sin(angle), cos(angle)) * float(b[3]) * 0.1
		var pied := float(b[9]) * 0.1
		var h := pied + float(b[5]) * 0.1
		var bas := pied - 3.0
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
			t.triangle(Vector3(p.x, bas, p.y), Vector3(q.x, bas, q.y), Vector3(q.x, h, q.y), nn, mur, z, z, z, ua, ub, ub, u2)
			t.triangle(Vector3(p.x, bas, p.y), Vector3(q.x, h, q.y), Vector3(p.x, h, p.y), nn, mur, z, z, z, ua, ub, ua, u2)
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
	# Le terrain, les bois et l'eau vus de loin arrivent déjà drapés.
	var maillages: Array = [t.maillage(false)] if not t.vide() else []
	var eau: Mesh = null
	var sols := _octets("loin", "sols_loin", c.case)
	if not sols.is_empty():
		var nappe: Array = Paquet.nappe(sols, 0, false, Tas.couleur(Eau.REPERE))
		maillages.append(nappe[0])
		eau = nappe[2]
		maillages.append(eau)
	var racine := Node3D.new()
	racine.name = "Loin_%d_%d" % [c.case.x, c.case.y]
	for m in maillages:
		if m == null:
			continue
		var mi := MeshInstance3D.new()
		mi.mesh = m
		mi.material_override = modele.mat_eau if m == eau else _mat_loin
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		racine.add_child(mi)
	c.fabrique = racine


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
