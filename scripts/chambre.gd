extends Node3D
## L'intérieur d'un squat : ce que le roi y a posé, la lumière qu'il y fait, et tout ce qu'on peut faire d'un canapé, d'un
## poêle ou d'une boule à facettes. squats.gd l'ouvre et la referme ; amenager.gd y déplace les meubles.
##
## Les meubles sont dans le repère de la pièce : la porte est dans le mur x = 0, x va vers le fond, z sur le côté.

const Interieurs := preload("res://scripts/interieurs.gd")
const Trouvailles := preload("res://scripts/trouvailles.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Sons := preload("res://scripts/sons.gd")
const Nuit := preload("res://scripts/nuit.gd")
const Tas := preload("res://scripts/maillage.gd")
const Facettes := preload("res://scripts/facettes.gd")
## À quelle distance on se sert d'un meuble.
const PORTEE := 0.95
## Devant la porte, on ne pose rien : [jusqu'où vers le fond, de part et d'autre]. De quoi arriver sans ressortir aussitôt.
const PASSAGE := Vector2(2.15, 0.62)
## Les places se comptent au dixième de millimètre : ce qu'on sauve est exactement ce qu'on a vérifié.
const FIN := 0.0001
## Autant de lampes éclairent vraiment la pièce ; les suivantes brillent, sans plus.
const LAMPES := 6
## Combien de planches restent à chaque fenêtre, vues du dedans, selon le confort ; et ce qu'elles laissent entrer de jour.
const PLANCHES := [5, 4, 2, 1, 0, 0]
const JOUR := [0.42, 0.55, 0.75, 0.88, 1.0, 1.0]
## Ce que dit la touche E devant chaque sorte d'objet, à moins que l'objet n'ait son propre verbe.
const VERBES := {"dormir": "dormir sur %s", "asseoir": "s'asseoir sur %s", "coffre": "ouvrir %s", "allumer": "allumer %s", "regarder": "allumer %s", "ecouter": "écouter %s", "chauffer": "allumer %s",
	"cuire": "cuisiner sur %s", "baigner": "prendre un bain dans %s", "pedaler": "pédaler sur %s", "jouer": "jouer sur %s", "admirer": "admirer %s"}
const S_ALLUME := ["allumer", "regarder", "ecouter", "chauffer"]
## La hauteur d'assise pour laquelle le geste « assis » est dessiné, et de combien le modèle descend alors (joueur.gd).
const ASSISE := 0.45
const BAISSE := 0.33
const NUIT := 420.0

var squats: Node
var histoire: Node3D
var joueur: CharacterBody3D
var interieurs: Node3D
## La maison où l'on est ; vide : dehors.
var id := ""
var piece: Node3D
var fiche := {}
## Ce qui est posé ici : {"nom", "ou", "angle", "allume", "sur" (le meuble qui le porte, ou null), "noeud"}.
var meubles: Array[Dictionary] = []
var _objets: Node3D
var _planches: Node3D
var _feu: Node3D
var _balancier: Node3D
var _temps := 0.0
var _affaire := false
var _tete: Node3D


func preparer(p_squats: Node) -> void:
	squats = p_squats
	histoire = squats.histoire
	joueur = histoire.joueur
	interieurs = histoire.interieurs
	interieurs.eclairee.connect(func(quoi: String) -> void:
		if id != "" and quoi == "squat_" + id:
			eclairer())


## Vrai pendant qu'il dort ou qu'il prend son bain : rien d'autre ne répond.
func occupee() -> bool:
	return _affaire


# --- Entrer, sortir ------------------------------------------------------------------------------------------------------

func ouvrir(maison: String) -> void:
	id = maison
	piece = interieurs.pieces["squat_" + maison]
	fiche = piece.get_meta("fiche")
	meubles = []
	_objets = Node3D.new()
	_objets.name = "Meubles"
	piece.add_child(_objets)
	var l: Array = squats.maisons[maison].get("meubles", [])
	for m: Array in l:
		if Trouvailles.fiches().has(m[0]):
			meubles.append({"nom": m[0], "ou": Vector3(m[1], m[2], m[3]), "angle": float(m[4]), "allume": int(m[5]) == 1, "sur": null})
	var k := 0
	for m: Array in l:
		if Trouvailles.fiches().has(m[0]):
			if int(m[6]) >= 0 and int(m[6]) < meubles.size():
				meubles[k]["sur"] = meubles[int(m[6])]
				lier(meubles[k])
			k += 1
	for m in meubles:
		_monter(m)
	_barrer_les_fenetres()
	allumer_le_feu(bool(squats.maisons[maison].get("feu", false)))
	_monter_la_pendule()
	eclairer()


func fermer() -> void:
	if id == "":
		return
	ranger()
	for n in [_objets, _planches, _feu, _balancier]:
		if is_instance_valid(n):
			n.queue_free()
	meubles = []
	id = ""


## Écrit les meubles dans l'état de la maison (squats.gd, sauvegarde).
func ranger() -> void:
	if id == "":
		return
	squats.maisons[id]["meubles"] = meubles.map(func(m: Dictionary) -> Array:
		return [m["nom"], snappedf(m["ou"].x, FIN), snappedf(m["ou"].y, FIN), snappedf(m["ou"].z, FIN), snappedf(m["angle"], FIN), 1 if m["allume"] else 0, meubles.find(m["sur"]) if m["sur"] != null else -1])


# --- Les meubles --------------------------------------------------------------------------------------------------------------

func _monter(m: Dictionary) -> void:
	var f := Trouvailles.fiche(m["nom"])
	var b := Trouvailles.boite(m["nom"])
	var n := Node3D.new()
	n.name = "Meuble"
	var mi := Trouvailles.maille(m["nom"])
	mi.name = "Objet"
	if Qualite.reglages()["ombres"] and f["pose"] != "tapis":
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	n.add_child(mi)
	if f["pose"] in ["sol", "table"]:
		n.add_child(Trouvailles.ombre(b, 0.40))
	if f["pose"] == "sol" or (f["pose"] == "table" and b.size.y > 0.3):
		var corps := StaticBody3D.new()
		corps.name = "Solide"
		corps.collision_layer = 1
		corps.add_to_group("insaisissable")
		var forme := CollisionShape3D.new()
		var boite := BoxShape3D.new()
		boite.size = Vector3(maxf(b.size.x - 0.04, 0.1), b.size.y, maxf(b.size.z - 0.04, 0.1))
		forme.shape = boite
		forme.position = b.get_center()
		corps.add_child(forme)
		n.add_child(corps)
	m["noeud"] = n
	_objets.add_child(n)
	replacer(m)
	if m["allume"]:
		_eclat(m)


## Remet le modèle à la place que dit la fiche du meuble, et ce qu'il porte avec lui.
func replacer(m: Dictionary) -> void:
	var n: Node3D = m["noeud"]
	n.position = m["ou"]
	n.rotation.y = m["angle"]


func ajouter(nom: String, ou: Vector3, angle: float, sur = null) -> Dictionary:
	var m := {"nom": nom, "ou": net(ou), "angle": snappedf(angle, FIN), "allume": false, "sur": sur}
	lier(m)
	meubles.append(m)
	_monter(m)
	eclairer()
	return m


## Retire un meuble ; ce qu'il portait descend avec lui. Rend les noms de tout ce qui est parti.
func oter(m: Dictionary) -> Array:
	var partis := [m["nom"]]
	for autre in meubles.duplicate():
		if autre["sur"] != null and is_same(autre["sur"], m):
			partis.append_array(oter(autre))
	_taire(m)
	m["noeud"].queue_free()
	for i in meubles.size():
		if is_same(meubles[i], m):
			meubles.remove_at(i)
			break
	return partis


## Ce que porte ce meuble.
func poses_sur(m: Dictionary) -> Array:
	return meubles.filter(func(x: Dictionary) -> bool: return x["sur"] != null and is_same(x["sur"], m))


static func repere(m: Dictionary) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, m["angle"]), m["ou"])


## Retient comment un objet est posé sur le meuble qui le porte.
static func lier(m: Dictionary) -> void:
	if m["sur"] != null:
		m["lien"] = repere(m["sur"]).affine_inverse() * repere(m)


## Ce que porte un meuble le suit.
func emmener(m: Dictionary) -> void:
	for x in poses_sur(m):
		var t: Transform3D = repere(m) * (x["lien"] as Transform3D)
		x["ou"] = net(t.origin)
		x["angle"] = snappedf(t.basis.get_euler().y, FIN)
		replacer(x)


# --- La place ----------------------------------------------------------------------------------------------------------------------

## L'emprise au sol d'un objet : ses quatre coins, à plat.
static func coins(b: AABB, ou: Vector3, angle: float, marge := 0.0) -> PackedVector2Array:
	var t := Transform2D(-angle, Vector2(ou.x, ou.z))
	var a := Vector2(b.position.x - marge, b.position.z - marge)
	var c := Vector2(b.end.x + marge, b.end.z + marge)
	return PackedVector2Array([t * a, t * Vector2(c.x, a.y), t * c, t * Vector2(a.x, c.y)])


## Deux rectangles se mordent-ils ?
static func se_mordent(p: PackedVector2Array, q: PackedVector2Array) -> bool:
	for poly: PackedVector2Array in [p, q]:
		for k in 2:
			var axe := (poly[k + 1] - poly[k]).orthogonal().normalized()
			var a := Vector2(INF, -INF)
			var b := Vector2(INF, -INF)
			for i in 4:
				a = Vector2(minf(a.x, axe.dot(p[i])), maxf(a.y, axe.dot(p[i])))
				b = Vector2(minf(b.x, axe.dot(q[i])), maxf(b.y, axe.dot(q[i])))
			if a.y <= b.x + 0.004 or b.y <= a.x + 0.004:
				return false
	return true


func contour() -> PackedVector2Array:
	var l := PackedVector2Array()
	for c in fiche["contour"]:
		l.append(Vector2(c[0], c[1]))
	return l


## Cet objet tient-il là ? `sauf` : le meuble qu'on est en train de déplacer (et ce qu'il porte).
func tient(nom: String, ou: Vector3, angle: float, sur = null, sauf := {}) -> bool:
	ou = net(ou)
	angle = snappedf(angle, FIN)
	if not _tient_seul(nom, ou, angle, sur, sauf):
		return false
	if not sauf.is_empty():
		for x in poses_sur(sauf):
			var t: Transform3D = Transform3D(Basis(Vector3.UP, angle), ou) * (x["lien"] as Transform3D)
			if not _tient_seul(x["nom"], t.origin, t.basis.get_euler().y, null, sauf, false):
				return false
	return true


static func net(p: Vector3) -> Vector3:
	return Vector3(snappedf(p.x, FIN), snappedf(p.y, FIN), snappedf(p.z, FIN))


## `au_sol` : faux pour ce qui voyage sur un autre meuble. Il peut dépasser un peu dans le passage de la porte, comme quand on l'y a posé.
func _tient_seul(nom: String, ou: Vector3, angle: float, sur, sauf: Dictionary, au_sol := true) -> bool:
	ou = net(ou)
	angle = snappedf(angle, FIN)
	var f := Trouvailles.fiche(nom)
	var b := Trouvailles.boite(nom)
	var q := coins(b, ou, angle)
	var bas := ou.y + b.position.y
	var haut := ou.y + b.end.y
	var murs := contour()
	var au_mur: bool = f["pose"] == "mur"
	if not au_mur:
		for c in q:
			if not Geometry2D.is_point_in_polygon(c, murs):
				return false
	if au_sol and f["pose"] in ["sol", "table"] and sur == null:
		var porte := Vector2(0, float(fiche["milieu"]))
		if se_mordent(q, PackedVector2Array([porte + Vector2(0, -PASSAGE.y), porte + Vector2(PASSAGE.x, -PASSAGE.y), porte + PASSAGE, porte + Vector2(0, PASSAGE.y)])):
			return false
	if sur != null:
		var d: Array = Trouvailles.fiche(sur["nom"])["dessus"]
		var ici := Transform2D(-float(sur["angle"]), Vector2(sur["ou"].x, sur["ou"].z)).affine_inverse() * Vector2(ou.x, ou.z)
		if absf(ici.x) > float(d[1]) + 0.01 or absf(ici.y) > float(d[2]) + 0.01:
			return false
	for s in fiche.get("solides", []):
		if bas < float(s[1]) + float(s[4]) * 0.5 - 0.02 and haut > float(s[1]) - float(s[4]) * 0.5 + 0.02:
			var t := AABB(Vector3(-s[3], 0, -s[5]) * 0.5, Vector3(s[3], 1, s[5]))
			if se_mordent(q, coins(t, Vector3(s[0], 0, s[2]), s[6])):
				return false
	for c in fiche.get("colonnes", []):
		if bas < float(c[1]) + float(c[4]) - 0.02 and haut > float(c[1]) + 0.02:
			var r := float(c[3]) * 0.9
			if se_mordent(q, coins(AABB(Vector3(-r, 0, -r), Vector3(2.0 * r, 1, 2.0 * r)), Vector3(c[0], 0, c[2]), angle)):
				return false
	if f["pose"] == "tapis":
		return true
	for m in meubles:
		if is_same(m, sauf) or (m["sur"] != null and is_same(m["sur"], sauf)) or (sur != null and is_same(m, sur)) or Trouvailles.fiche(m["nom"])["pose"] == "tapis":
			continue
		var bm := Trouvailles.boite(m["nom"])
		if bas > m["ou"].y + bm.end.y - 0.02 or haut < m["ou"].y + bm.position.y + 0.02:
			continue
		if se_mordent(q, coins(bm, m["ou"], m["angle"])):
			return false
	return true


## Les murs de la pièce : [début, fin, vers dedans, longueur].
func murs() -> Array:
	var l := []
	var c := contour()
	for i in c.size():
		var a := c[i]
		var b := c[(i + 1) % c.size()]
		var d := (b - a).normalized()
		l.append([a, b, Vector2(-d.y, d.x), a.distance_to(b)])
	return l


## Accrocher un objet au mur `i`, à la distance `s` de son début et à la hauteur `y` : [où, angle], ou rien s'il gêne une baie.
func accrocher(nom: String, i: int, s: float, y: float, sauf := {}) -> Array:
	var mur: Array = murs()[i]
	var b := Trouvailles.boite(nom)
	var large := b.size.x * 0.5
	if large * 2.0 + 0.04 > float(mur[3]):
		return []
	s = clampf(s, large + 0.03, float(mur[3]) - large - 0.03)
	y = clampf(y, 0.12 - b.position.y, float(fiche["hauteur"]) - 0.06 - b.end.y)
	for t in fiche.get("baies", []):
		if int(t[0]) == i and s + large > float(t[1]) - 0.04 and s - large < float(t[2]) + 0.04 and y + b.end.y > float(t[3]) - 0.04 and y + b.position.y < float(t[4]) + 0.04:
			return []
	var ici: Vector2 = (mur[0] as Vector2).lerp(mur[1], s / float(mur[3])) + (mur[2] as Vector2) * 0.012
	var ou := Vector3(ici.x, y, ici.y)
	var angle := atan2(mur[2].x, mur[2].y)
	return [ou, angle] if tient(nom, ou, angle, null, sauf) else []


## Le meuble dont le plateau est à cet endroit, ou rien.
func plateau_sous(ici: Vector2, sauf := {}) -> Dictionary:
	for m in meubles:
		var d: Array = Trouvailles.fiche(m["nom"]).get("dessus", [])
		if d.is_empty() or is_same(m, sauf) or m["sur"] != null:
			continue
		var p := Transform2D(-float(m["angle"]), Vector2(m["ou"].x, m["ou"].z)).affine_inverse() * ici
		if absf(p.x) < float(d[1]) and absf(p.y) < float(d[2]):
			return m
	return {}


## La place libre la plus proche de l'endroit voulu : {"ou", "angle", "sur"}, ou rien si la pièce est pleine.
func trouver_place(nom: String, voulu: Vector3, angle: float, sauf := {}) -> Dictionary:
	var f := Trouvailles.fiche(nom)
	match String(f["pose"]):
		"mur":
			var mieux := INF
			var choix := {}
			var l := murs()
			var y := voulu.y if voulu.y > 0.3 else (2.25 if Trouvailles.boite(nom).size.x > 1.4 else 1.62)
			for i in l.size():
				var s := ((Vector2(voulu.x, voulu.z) - (l[i][0] as Vector2)).dot(((l[i][1] as Vector2) - (l[i][0] as Vector2)).normalized()))
				for k in 24:
					var essai := s + 0.18 * ceili(k * 0.5) * (1.0 if k % 2 else -1.0)
					var ici := accrocher(nom, i, essai, y, sauf)
					if not ici.is_empty():
						var d: float = Vector2(ici[0].x - voulu.x, ici[0].z - voulu.z).length()
						if d < mieux:
							mieux = d
							choix = {"ou": ici[0], "angle": ici[1], "sur": null}
						break
			return choix
		"plafond":
			voulu.y = float(fiche["hauteur"])
		"tapis":
			voulu.y = 0.004 + 0.003 * meubles.filter(func(m: Dictionary) -> bool: return Trouvailles.fiche(m["nom"])["pose"] == "tapis" and not is_same(m, sauf)).size()
		"table":
			var sur := plateau_sous(Vector2(voulu.x, voulu.z), sauf)
			if not sur.is_empty():
				var dessus: Array = Trouvailles.fiche(sur["nom"])["dessus"]
				for r: float in [0.0, 0.08, 0.16, 0.24, 0.32, 0.45, 0.6]:
					for k in (1 if r == 0.0 else 8):
						var ici := voulu + Vector3(cos(TAU * k / 8.0), 0, sin(TAU * k / 8.0)) * r
						ici.y = sur["ou"].y + float(dessus[0])
						if tient(nom, ici, angle, sur, sauf):
							return {"ou": ici, "angle": angle, "sur": sur}
			voulu.y = 0.0
		_:
			voulu.y = 0.0
	for r: float in [0.0, 0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0, 1.3, 1.6, 2.0, 2.5, 3.0, 3.6, 4.4]:
		for k in (1 if r == 0.0 else 12):
			var ici := voulu + Vector3(cos(TAU * k / 12.0), 0, sin(TAU * k / 12.0)) * r
			for tour: float in [0.0, PI / 2.0]:
				if tient(nom, ici, angle + tour, null, sauf):
					return {"ou": ici, "angle": angle + tour, "sur": null}
	return {}


# --- La lumière --------------------------------------------------------------------------------------------------------------------------

## La clarté de la pièce à cet endroit : [le jour, les bougies], comme pour les personnages (interieurs.gd).
func _clarte(ou: Vector3) -> Array:
	var g: Dictionary = fiche.get("clarte", {})
	if g.is_empty():
		return [Vector3.ONE, Vector3.ZERO]
	var nx := int(g["nx"])
	var nz := int(g["nz"])
	var fx := clampf(ou.x - float(g["x"]) - 0.5, 0.0, nx - 1.001)
	var fz := clampf(ou.z - float(g["z"]) - 0.5, 0.0, nz - 1.001)
	var jour := Vector3.ZERO
	var lampes := Vector3.ZERO
	for a in 2:
		for b in 2:
			var poids := (fx - floorf(fx) if a else 1.0 - fx + floorf(fx)) * (fz - floorf(fz) if b else 1.0 - fz + floorf(fz))
			var i := (mini(int(fz) + b, nz - 1) * nx + mini(int(fx) + a, nx - 1)) * 3
			jour += poids * Vector3(g["jour"][i], g["jour"][i + 1], g["jour"][i + 2])
			lampes += poids * Vector3(g["lampes"][i], g["lampes"][i + 1], g["lampes"][i + 2])
	return [jour, lampes]


## Chaque meuble prend la lumière de l'endroit où il est ; celui qui est allumé garde la sienne.
func eclairer() -> void:
	if id == "" or not piece.has_meta("force_jour"):
		return
	var j: Vector3 = piece.get_meta("force_jour")
	var l: Vector3 = piece.get_meta("force_lampes")
	for m in meubles:
		var c := _clarte(m["ou"])
		var ici: Vector3 = (c[0] as Vector3) * j + (c[1] as Vector3) * l
		Trouvailles.eclairer((m["noeud"] as Node3D).get_node("Objet"), ici, Vector3.ONE if m["allume"] else Vector3.ZERO)
	if is_instance_valid(_planches):
		var bois := clampf(0.10 + 0.22 * j.y, 0.05, 0.32)
		((_planches.get_child(0) as MeshInstance3D).material_override as StandardMaterial3D).albedo_color = Color(bois * 1.0, bois * 0.78, bois * 0.62)
	if histoire.portage and histoire.portage.objet != "":
		var c := _clarte(joueur.global_position - piece.global_position)
		histoire.portage.eclairer((c[0] as Vector3) * j + (c[1] as Vector3) * l)


## Les planches des fenêtres, vues du dedans : on en retire à mesure que la maison revit.
func _barrer_les_fenetres() -> void:
	if is_instance_valid(_planches):
		_planches.queue_free()
	_planches = Node3D.new()
	_planches.name = "Fenetres"
	var t := Tas.new()
	var a := RandomNumberGenerator.new()
	a.seed = hash(id)
	var reste: int = PLANCHES[squats.niveau(id)]
	for c in fiche.get("condamnees", []):
		var haut: float = float(c[2]) - float(c[1])
		for k in reste:
			var y := float(c[1]) + haut * (k + 0.55) / maxf(reste, 1.0) + a.randf_range(-0.05, 0.05)
			var penche := a.randf_range(-0.10, 0.10)
			var large := float(c[3]) + 0.10
			var o := Vector3(-float(c[4]) - 0.02, y, float(c[0]))
			var u := Vector3(0, sin(penche), cos(penche)) * large * 0.5
			var h := Vector3(0, cos(penche), -sin(penche)) * minf(0.10, haut / maxf(reste, 1.0) * 0.42)
			var zero := Vector3.ZERO
			t.triangle(o - u - h, o + u - h, o + u + h, Vector3.RIGHT, Color.WHITE, zero, zero, zero)
			t.triangle(o - u - h, o + u + h, o - u + h, Vector3.RIGHT, Color.WHITE, zero, zero, zero)
	if t.vide():
		_planches.queue_free()
		_planches = null
		return
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(false)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_planches.add_child(mi)
	piece.add_child(_planches)


## Le confort a changé pendant qu'on était là.
func changer_de_niveau() -> void:
	piece.set_meta("voile_jour", JOUR[squats.niveau(id)])
	_barrer_les_fenetres()
	interieurs.regler_heure("squat_" + id)


## L'éclat d'un objet allumé : sa petite lampe, et ce qui bouge avec elle.
func _eclat(m: Dictionary) -> void:
	var n: Node3D = m["noeud"]
	var l: Array = Trouvailles.fiche(m["nom"]).get("lampe", [])
	if l.is_empty() or n.has_node("Lampe"):
		return
	if meubles.filter(func(x: Dictionary) -> bool: return x["allume"] and not is_same(x, m) and is_instance_valid(x.get("noeud")) and (x["noeud"] as Node3D).has_node("Lampe")).size() < LAMPES:
		var o := OmniLight3D.new()
		o.name = "Lampe"
		o.position = Vector3(l[0], l[1], l[2])
		o.light_energy = float(l[3])
		o.light_color = Color(String(l[4]))
		o.omni_range = float(l[5])
		o.light_cull_mask = 0xFFFFF
		o.set_meta("force", float(l[3]))
		n.add_child(o)
	if m["nom"] == "facettes":
		var f := Facettes.new()
		f.name = "Facettes"
		n.add_child(f)
		f.preparer(contour(), float(fiche["hauteur"]), m["ou"] + Vector3(0, -0.56, 0))


func _taire(m: Dictionary) -> void:
	var n: Node3D = m["noeud"]
	for quoi: String in ["Lampe", "Facettes", "Bruit"]:
		if n.has_node(quoi):
			var parti := n.get_node(quoi)
			n.remove_child(parti)
			parti.queue_free()


## Le balancier de l'horloger, derrière sa vitre. Il ne bouge que si on l'a remonté.
func _monter_la_pendule() -> void:
	_balancier = null
	if not fiche.has("pendule"):
		return
	var p: Array = fiche["pendule"]
	_balancier = Node3D.new()
	_balancier.name = "Balancier"
	_balancier.position = Vector3(p[0], p[1], p[2])
	var t := Tas.new()
	t.barre(Vector3.ZERO, Vector3(0, -float(p[3]), 0), 0.008, Color(0.45, 0.33, 0.16), 5)
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(false)
	var encre := StandardMaterial3D.new()
	encre.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	encre.albedo_color = Color(0.38, 0.28, 0.13)
	mi.material_override = encre
	_balancier.add_child(mi)
	for r: Array in [[1.0, 0.010, Color(0.52, 0.38, 0.16)], [0.82, 0.016, Color(0.86, 0.68, 0.32)]]:
		var disque := MeshInstance3D.new()
		var c := CylinderMesh.new()
		c.top_radius = float(p[4]) * float(r[0])
		c.bottom_radius = c.top_radius
		c.height = r[1]
		c.radial_segments = 24
		disque.mesh = c
		var laiton := StandardMaterial3D.new()
		laiton.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		laiton.albedo_color = r[2]
		disque.material_override = laiton
		disque.rotation.z = PI / 2.0
		disque.position.y = -float(p[3])
		_balancier.add_child(disque)
	piece.add_child(_balancier)
	if bool(squats.maisons[id].get("feu", false)):
		remonter_la_pendule()


func remonter_la_pendule() -> void:
	if is_instance_valid(_balancier) and not _balancier.has_meta("tic"):
		var bruit := Sons.attacher("tic_tac", _balancier, 1.6)
		_balancier.set_meta("tic", true)
		_temps = 0.0                 # le balancier passe au milieu quand on entend tic
		if bruit:
			bruit.play()


func allumer_le_feu(oui: bool) -> void:
	if is_instance_valid(_feu):
		_feu.queue_free()
		_feu = null
	if not oui or not fiche.has("foyer"):
		return
	var ou: Array = fiche["foyer"]
	_feu = Node3D.new()
	_feu.name = "Feu"
	var liste := []
	for k in 5:
		liste.append([float(ou[0]) + 0.13 * (k - 2) * (0.0 if id == "cholet" else 1.0), float(ou[1]), float(ou[2]) + 0.13 * (k - 2) * (1.0 if id == "cholet" else 0.0), float(ou[3]) * [0.55, 0.85, 1.0, 0.75, 0.6][k]])
	_feu.add_child(interieurs._flammes(liste))
	var o := OmniLight3D.new()
	o.name = "Lampe"
	var vers := Vector3(-0.5, 0.35, 0) if id == "cholet" else Vector3(0, 0.35, -0.5)
	o.position = Vector3(ou[0], ou[1], ou[2]) + vers
	o.light_color = Color(1.0, 0.56, 0.24)
	o.light_energy = 1.5
	o.omni_range = 5.0
	o.light_cull_mask = 0xFFFFF
	o.set_meta("force", 1.5)
	_feu.add_child(o)
	piece.add_child(_feu)
	var bruit := Sons.attacher("feu", o, 2.4)
	if bruit:
		bruit.play()


func _process(delta: float) -> void:
	if id == "":
		return
	_temps += delta
	# En plein jour, une lampe allumée se voit à peine ; la nuit, elle fait la pièce.
	var part: float = [0.35, 0.7, 1.0][clampi(int(histoire.principal.ambiance), 0, 2)]
	# Le feu et l'écran respirent, doucement : jamais d'éclair.
	for m in meubles:
		if not m["allume"]:
			continue
		var lampe := (m["noeud"] as Node3D).get_node_or_null("Lampe") as OmniLight3D
		if lampe:
			var souffle := 1.0 + 0.10 * sin(_temps * 5.1 + m["ou"].x) + 0.06 * sin(_temps * 8.7) if m["nom"] in ["poele", "chandelier", "television", "rechaud"] else 1.0
			lampe.light_energy = float(lampe.get_meta("force")) * part * souffle
	if is_instance_valid(_feu):
		var l := _feu.get_node("Lampe") as OmniLight3D
		l.light_energy = float(l.get_meta("force")) * part * (1.0 + 0.10 * sin(_temps * 4.3) + 0.06 * sin(_temps * 7.9))
	if is_instance_valid(_balancier) and _balancier.has_meta("tic"):
		_balancier.rotation.x = 0.13 * sin(_temps * PI)
	if histoire.portage and histoire.portage.objet != "" and fmod(_temps, 0.25) < delta:
		eclairer()


# --- S'en servir ------------------------------------------------------------------------------------------------------------------------------

## Le meuble dont on se sert ici, la curiosité de la maison (« curio »), ou rien.
func proche() -> Variant:
	if id == "" or _affaire:
		return null
	var ici := joueur.global_position - piece.global_position
	var devant := -(joueur.get("corps_visuel") as Node3D).global_basis.z
	var mieux := PORTEE
	var choix = null
	for m in meubles:
		var f := Trouvailles.fiche(m["nom"])
		var n: Node3D = m["noeud"]
		var p := n.transform.affine_inverse() * ici
		var portee := 0.0
		if f["pose"] in ["mur", "plafond"]:
			portee = -0.35
		elif m["sur"] != null:
			portee = -0.25
		elif f["pose"] == "tapis":
			portee = 0.75        # on marche dessus : tout le reste passe avant
		var vers: Vector3 = (m["ou"] as Vector3) - ici
		vers.y = 0.0
		var d := maxf(Trouvailles.loin_de(Trouvailles.boite(m["nom"]), p), 0.0) + portee - 0.30 * devant.dot(vers.normalized())
		if d < mieux:
			mieux = d
			choix = m
	var c: Array = fiche.get("curio", [])
	if not c.is_empty():
		var d := Vector2(float(c[0]) - ici.x, float(c[1]) - ici.z).length()
		if d < 1.15 and d * 0.7 < mieux + 0.3 and squats.curio.possible(id):
			return "curio"
	return choix


func verbe(quoi: Variant) -> String:
	if quoi is String:
		var f: Dictionary = squats.Masures.fiches()[id]
		if id == "montee" and bool(squats.maisons[id].get("feu", false)):
			return "laisser mourir le feu"
		return "%s %s" % [f["verbe"], f["nom_curio"]]
	var m: Dictionary = quoi
	var f := Trouvailles.fiche(m["nom"])
	var usage := String(f["usage"])
	var mot := String(f.get("verbe", VERBES[usage]))
	if usage in S_ALLUME and m["allume"]:
		mot = "faire taire %s" if usage == "ecouter" else "éteindre %s"
	return mot % f["le"] if "%s" in mot else mot


## Une phrase de l'objet, si elle n'a jamais servi : après quoi il se tait.
func _dire(cle: String, liste: Array) -> void:
	var mot := Repliques.tirer("squats/" + cle, liste, true)
	if mot != "":
		histoire.annoncer(mot, 5.5)


func servir(quoi: Variant) -> bool:
	if quoi is String:
		squats.curio.jouer(id)
		return true
	var m: Dictionary = quoi
	var f := Trouvailles.fiche(m["nom"])
	match String(f["usage"]):
		"dormir":
			_dormir(m)
		"asseoir":
			_s_asseoir(m)
			_dire(m["nom"], f["mots"])
		"coffre":
			histoire.survie.ouvrir_panneau(_ouvrir_le_coffre.bind(m))
		"allumer", "regarder", "ecouter", "chauffer":
			basculer(m)
		"cuire":
			_cuisiner(m)
		"baigner":
			_se_baigner(m)
		"pedaler":
			_s_asseoir(m)
			Sons.jouer("velo", -6.0)
			histoire.survie.faim = maxf(histoire.survie.faim - 3.0, 0.0)
			_dire(m["nom"], f["mots"])
		"jouer":
			_tourner_vers(m)
			joueur.call("geste", "fouiller", 2.2)
			Sons.jouer(String(f.get("son", "piano_%d" % (randi() % 3))), -3.0)
			_dire(m["nom"], f["mots"])
		_:
			_tourner_vers(m)
			joueur.call("geste", "regarder")
			_dire(m["nom"], f["mots"])
	return true


func _tourner_vers(m: Dictionary) -> void:
	var d: Vector3 = (m["noeud"] as Node3D).global_position - joueur.global_position
	if Vector2(d.x, d.z).length() > 0.2:
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-d.x, -d.z)


## Allume ou éteint.
func basculer(m: Dictionary) -> void:
	var f := Trouvailles.fiche(m["nom"])
	if m["allume"]:
		_taire(m)
		m["allume"] = false
	else:
		if f["usage"] == "ecouter":           # une seule musique à la fois
			for autre in meubles:
				if autre["allume"] and Trouvailles.fiche(autre["nom"])["usage"] == "ecouter":
					_taire(autre)
					autre["allume"] = false
		m["allume"] = true
		_eclat(m)
		_dire(m["nom"], f["mots"])
	_tourner_vers(m)
	joueur.call("geste", "tendre", 0.4)
	Sons.jouer("feu_prend" if f["usage"] == "chauffer" and m["allume"] else "interrupteur", -4.0)
	eclairer()
	squats.sauver()


## Le premier air qui tourne ici, pour la musique de la pièce (sons.gd).
func musique() -> String:
	for m in meubles:
		if m["allume"] and Trouvailles.fiche(m["nom"])["usage"] == "ecouter":
			return "musique_radio" if m["nom"] == "transistor" else "valse_du_palier"
	return ""


## Une place où se relever, à côté du meuble : devant, sinon sur un côté.
func _a_cote(m: Dictionary) -> Vector3:
	var b := Trouvailles.boite(m["nom"])
	var n: Node3D = m["noeud"]
	for p: Vector3 in [Vector3(0, 0, b.end.z + 0.45), Vector3(b.end.x + 0.45, 0, 0), Vector3(b.position.x - 0.45, 0, 0), Vector3(0, 0, b.position.z - 0.45)]:
		var ici := n.transform * p
		if libre(Vector3(ici.x, 0, ici.z)):
			return Vector3(ici.x, 0, ici.z)
	var entree := arrivee()
	return entree


## Le roi peut-il se tenir debout ici ? (repère de la pièce)
func libre(ici: Vector3) -> bool:
	if not Geometry2D.is_point_in_polygon(Vector2(ici.x, ici.z), contour()):
		return false
	var q := PhysicsShapeQueryParameters3D.new()
	var forme := CapsuleShape3D.new()
	forme.radius = 0.33
	forme.height = 1.7
	q.shape = forme
	q.transform = Transform3D(Basis(), piece.global_position + Vector3(ici.x, 0.95, ici.z))
	q.collision_mask = 1
	return joueur.get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()


## Où le roi arrive en passant la porte : au milieu du passage, un peu plus loin si c'est libre.
func arrivee() -> Vector3:
	var z := float(fiche["milieu"])
	for x: float in [3.0, 2.6, 2.2, 1.9]:
		if libre(Vector3(x, 0, z)):
			return Vector3(x, 0, z)
	return Vector3(1.78, 0, z)


func _s_asseoir(m: Dictionary) -> void:
	var ou: Array = Trouvailles.fiche(m["nom"])["ou"]
	var n: Node3D = m["noeud"]
	var face := n.global_basis.z
	var siege := n.global_position + face * float(ou[1])
	siege.y = piece.global_position.y
	joueur.call("asseoir", siege, atan2(-face.x, -face.z), piece.global_position + _a_cote(m) + Vector3(0, 0.05, 0), ou[2], BAISSE + ASSISE - float(ou[0]))


# --- Dormir ------------------------------------------------------------------------------------------------------------------------------------------

## Comme chez les amis (logis.gd) : il se couche, il rêve, il fait jour.
func _dormir(m: Dictionary) -> void:
	_affaire = true
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	await interieurs._fondu(1.0, "")
	var n: Node3D = m["noeud"]
	var tete := n.transform.basis * Vector3.LEFT
	var ou: Vector3 = m["ou"]
	var oeil := _oeil_sur(m, tete)
	var nuit := Nuit.new()
	add_child(nuit)
	interieurs.regler_heure("squat_" + id, Interieurs.JOUR[2], Vector3.ONE * 0.5)
	nuit.coucher(self, id, [ou.x, float(Trouvailles.fiche(m["nom"])["ou"][0]), ou.z, atan2(tete.x, tete.z)], oeil)
	await interieurs._fondu(0.0, "")
	await nuit.rever(Repliques.tirer("logis/reves", histoire.logis.communs("reves")))
	var k: int = squats.niveau(id)
	var matin := "mal" if k < 2 else ("bien" if k < 5 else "royal")
	var mot := Repliques.tirer("squats/" + matin, squats.communs(matin))
	await interieurs._fondu(1.0, mot)
	await get_tree().create_timer(0.8 + mot.length() * 0.028).timeout
	joueur.call("se_lever", false)
	nuit.lever()
	nuit.queue_free()
	histoire.survie.laisser_passer(NUIT)
	# Un bon lit, une pièce tenue : on se lève roi. Un matelas entre quatre murs nus : on se lève.
	histoire.survie.energie = maxf(histoire.survie.energie, minf(62.0 + 8.0 * k + 0.8 * float(Trouvailles.fiche(m["nom"])["confort"]), 100.0))
	histoire.survie.bagarre.dignite = maxf(histoire.survie.bagarre.dignite, minf(40.0 + 14.0 * k, 100.0))
	histoire.survie.guet.oublier(false)
	histoire.principal.ambiance = 0
	histoire.principal.pluie = false
	histoire.principal.appliquer_ambiance()
	interieurs.heure_changee()
	joueur.set("bloque", false)
	joueur.global_position = piece.global_position + _a_cote(m) + Vector3(0, 0.05, 0)
	joueur.velocity = Vector3.ZERO
	await interieurs._fondu(0.0, "")
	_affaire = false
	squats.nuits += 1
	_dire(m["nom"], Trouvailles.fiche(m["nom"])["mots"])
	squats.sauver()


## D'où l'on regarde le roi dormir : du côté du large, sans comptoir ni armoire entre la caméra et lui.
func _oeil_sur(m: Dictionary, tete: Vector3) -> Vector3:
	var ou: Vector3 = m["ou"]
	var cote := (m["noeud"] as Node3D).transform.basis * Vector3.BACK
	if (Vector3(contour_milieu().x, 0, contour_milieu().y) - ou).dot(cote) < 0.0:
		cote = -cote
	var haut := float(fiche["hauteur"]) - 0.30
	var couche := float(Trouvailles.fiche(m["nom"])["ou"][0]) + 0.22
	var monde := joueur.get_world_3d().direct_space_state
	for essai: Array in [[cote, 1.65, 1.75], [-cote, 1.65, 1.75], [cote, 1.35, 2.3], [-cote, 1.35, 2.3], [cote, 0.95, 2.9], [-cote, 0.95, 2.9], [-tete, 1.9, 2.1]]:
		var oeil := ou + (essai[0] as Vector3) * float(essai[1]) - tete * 0.35 + Vector3(0, minf(essai[2], haut), 0)
		if not Geometry2D.is_point_in_polygon(Vector2(oeil.x, oeil.z), contour()):
			continue
		var vu := true
		for long: float in [0.75, 0.0, -0.75]:
			var q := PhysicsRayQueryParameters3D.create(piece.global_position + oeil, piece.global_position + ou + tete * long + Vector3(0, couche, 0), 1)
			vu = vu and monde.intersect_ray(q).is_empty()
		if vu:
			return oeil
	return ou + cote * 0.7 + Vector3(0, haut, 0)


func contour_milieu() -> Vector2:
	var s := Vector2.ZERO
	for c in contour():
		s += c
	return s / contour().size()


## Pour nuit.gd, qui couche aussi le roi chez ses amis (logis.gd) : `p` est [x, y, z, angle, 2].
func asseoir_le_roi(_maison: String, p: Array, geste := "", _debout := Vector3.INF) -> void:
	if joueur.get("camera_libre"):
		joueur.call("basculer_camera_libre")
	if joueur.get("assis"):
		joueur.call("se_lever", false)
	joueur.call("asseoir", piece.global_position + Vector3(p[0], p[1], p[2]), float(p[3]), piece.global_position + arrivee(), geste, 0.0)
	var anim := (joueur.get("corps_visuel") as Node3D).get_meta("anim", null) as AnimationPlayer
	if anim:
		anim.advance(0.4)


# --- Le coffre, la cuisine, le bain ---------------------------------------------------------------------------------------------------------------------------

## Le même coffre que chez les amis : ce qu'on y met à Mûrs-Érigné se retrouve place du Ralliement, et personne ne demande comment.
func _ouvrir_le_coffre(m: Dictionary) -> void:
	var f := Trouvailles.fiche(m["nom"])
	if not m.has("mot"):
		m["mot"] = Repliques.tirer("squats/" + m["nom"], f["mots"], true)
	histoire.survie.titrer(Repliques.majuscule(String(f["le"])) + ("\n" + String(m["mot"]) if m["mot"] != "" else ""), "sac")
	histoire.logis.lister_le_coffre()


func _cuisiner(m: Dictionary) -> void:
	_tourner_vers(m)
	joueur.call("geste", "fouiller", 1.6)
	if not squats.une_fois_par_jour("cuisine"):
		histoire.annoncer(Repliques.tirer("squats/casserole", squats.communs("casserole")), 4.0)
		return
	m["allume"] = true
	_eclat(m)
	eclairer()
	Sons.jouer("feu_prend", -8.0)
	await get_tree().create_timer(1.8).timeout
	if id == "" or not is_instance_valid(m.get("noeud")):
		return
	Sons.jouer("manger", -6.0)
	histoire.survie.faim = minf(histoire.survie.faim + 32.0, 100.0)
	_dire(m["nom"], Trouvailles.fiche(m["nom"])["mots"])
	_taire(m)
	m["allume"] = false
	eclairer()


func _se_baigner(m: Dictionary) -> void:
	_s_asseoir(m)
	Sons.jouer("bain", -4.0)
	histoire.survie.bagarre.dignite = 100.0
	_dire(m["nom"], Trouvailles.fiche(m["nom"])["mots"])


# --- Poser ce que l'on porte ---------------------------------------------------------------------------------------------------------------------------------------

## Pose l'objet devant le roi, tourné vers lui ; faux si la pièce est pleine.
func poser_devant(nom: String) -> Dictionary:
	var corps := joueur.get("corps_visuel") as Node3D
	var devant := -corps.global_basis.z
	var ici := joueur.global_position - piece.global_position
	var b := Trouvailles.boite(nom)
	var loin := 0.48 + maxf(b.end.z, -b.position.z)
	var angle := snappedf(corps.rotation.y, PI / 12.0)
	var voulu := Vector3(ici.x, 0, ici.z) + devant * loin
	if Trouvailles.fiche(nom)["pose"] == "mur":
		voulu = Vector3(ici.x, 0, ici.z) + devant * 1.2
	var place := trouver_place(nom, voulu, angle)
	if place.is_empty():
		return {}
	return ajouter(nom, place["ou"], place["angle"], place["sur"])
