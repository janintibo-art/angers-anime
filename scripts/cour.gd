extends Node3D
## Les gens du dessous et leurs affaires : la cour de Grignote Ier, le garde, le pilote et sa baignoire, Taurin et sa lampe,
## Célestin et ses tonneaux, Régine et son parasol. On ne les fabrique qu'à l'approche du roi, on les range quand il est loin.
## Ce qu'ils disent et ce qui leur arrive : royaume.gd.

const Perso := preload("res://scripts/personnage.gd")
const Rat := preload("res://scripts/rat.gd")
const Objets := preload("res://scripts/objets_dessous.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
const Sentiers := preload("res://scripts/sentiers.gd")
const Effets := preload("res://scripts/effets.gd")
const Sons := preload("res://scripts/sons.gd")
const PRES := 40.0
const LOIN := 50.0
## Leur corps arrête le roi, pas la caméra (joueur.gd).
const COUCHE := 4
## Le métronome de l'orchestre : une croche de la marche des sardines (outils/sons/sons_du_dessous.py).
const CROCHE := 60.0 / 132.0
## Son air fait soixante-quatre temps. L'orchestre le joue deux fois, va voir s'il reste du fromage, et recommence.
const CONCERT := 128.0 * CROCHE
const ENTRACTE := 22.0
const MUSICIENS := ["rat_7", "rat_8"]

var dessous: Node3D
var royaume: Node3D
## Ceux qui sont là : id -> {"id", "nom", "noeud", "modele", "rat", "haut" (celle de son visage), "portee"}.
var gens := {}
## Et les choses : id -> son nœud.
var choses := {}
## Le traité est signé, mais personne ne disparaît sous le nez du roi : ils restent au port tant qu'il y est.
var au_port := false
var _fanfare: AudioStreamPlayer3D
var _concert := 0.0


func preparer(p_dessous: Node3D, p_royaume: Node3D) -> void:
	dessous = p_dessous
	royaume = p_royaume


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
	var e: String = royaume.etape
	var l := {}
	if e == "traite" or au_port:
		var t := repere("r_port", "table")
		t.origin.y -= t.origin.y - Morceaux.origine("r_port").y
		l["regine"] = ["gens_regine", "Régine", a_cote(t, Vector3(1.40, 0, 0.92), -PI * 0.5), 1.9]
		l["grignote"] = [0, "Grignote Ier", a_cote(t, Vector3(-1.62, 0.30, 1.05), PI * 0.5 - 0.12), 2.4]
		l["porteur_1"] = [1, "", a_cote(t, Vector3(-1.62 + 0.64, 0, 1.05 + 0.08), PI * 0.5 - 0.12), 0.0]
		l["porteur_2"] = [5, "", a_cote(t, Vector3(-1.62 - 0.64, 0, 1.05 - 0.08), PI * 0.5 - 0.12), 0.0]
		l["rat_9"] = [3, "Le chambellan", a_cote(t, Vector3(0.24, 0.612, -0.02), 0.0), 1.9]
	else:
		l["regine"] = ["gens_regine", "Régine", dessous.tampons.place_de_regine(), 2.6]
		l["grignote"] = [0, "Grignote Ier", repere("r_baudriere", "grignote"), 2.9]
		l["rat_9"] = [3, "Le chambellan", repere("r_baudriere", "rat_9"), 1.7]
	for r in [["rat_1", 1], ["rat_2", 2], ["rat_3", 5], ["rat_7", 4], ["rat_8", 4]]:
		l[r[0]] = [r[1], String(dessous.textes()["courtisans"][r[0]]["nom"]), repere("r_baudriere", r[0]), 1.7]
	if e != "inconnu":
		l["garde"] = [1, "Garde à la fourchette", _place_du_garde(), 1.9]
	if e in ["baignoire", "traite", "fini"]:
		l["pilote"] = [6, "Le pilote", repere("r_ralliement", "pilote"), 2.0]
	l["taurin"] = ["gens_taurin", "Taurin", repere("s_mithra", "taurin"), 1.9]
	l["celestin"] = ["gens_celestin", "Célestin Goulot", repere("s_caves", "gontran"), 2.2]
	return l


## Rue Toussaint, au ras de l'arche qui mène à la place Freppel, sur le trottoir.
func _place_du_garde() -> Transform3D:
	var q: Array = dessous.au_long("g_freppel", 2.7)
	var axe: Vector3 = (q[1] as Vector3)
	axe.y = 0.0
	axe = axe.normalized()
	return Transform3D(Basis(Vector3.UP, atan2(-axe.x, -axe.z)), q[0] + axe.cross(Vector3.UP) * 1.0)


## Où la baignoire attend : le long du quai de l'embarcadère, son nez vers la galerie.
func quai() -> Transform3D:
	var p := repere("r_ralliement", "pilote")
	# Le pilote regarde un peu de côté : on reprend la direction du quai.
	return a_cote(Transform3D(p.basis * Basis(Vector3.UP, -0.149), p.origin), Vector3(1.30, -0.10, 0.24), -PI * 0.5)


# --- Arriver, partir -----------------------------------------------------------------------------------------------------------

func suivre(ici: Vector3) -> void:
	if au_port and Morceaux.origine("r_port").distance_to(ici) > 16.0:
		au_port = false
	var l := _distribution()
	for id in gens.keys():
		var g: Dictionary = gens[id]
		if not l.has(id) or (g["noeud"] as Node3D).global_position.distance_to(ici) > LOIN or (l[id][2] as Transform3D).origin.distance_to(g["place"]) > 0.05:
			_renvoyer(id)
	for id: String in l:
		if not gens.has(id) and (l[id][2] as Transform3D).origin.distance_to(ici) < PRES:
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
		if id in MUSICIENS:
			modele.mesure = CROCHE * 2.0
			modele.decale = 0.0 if id == "rat_7" else CROCHE
	else:
		modele = Perso.creer(f[0])
		n.add_child(modele)
		modele.rotation.y = PI           # les gens regardent vers -z, les points vers +z
		dessous.principal.acteurs.inscrire(modele, f[0], f[1])
		haut = _visage(modele)
		n.set_meta("bulle", haut)
	n.set_meta("modele", modele)
	gens[id] = {"id": id, "nom": f[1], "noeud": n, "modele": modele, "rat": rat, "haut": haut, "portee": f[3], "place": r.origin}
	if rat and not id.begins_with("porteur") and id != "grignote" or not rat:
		_corps(n, 0.17 if rat else 0.26, 1.4)
	if id == "rat_7":
		_fanfare = Sons.attacher("fanfare_des_rats", n, 3.2)
		_concert = CONCERT + ENTRACTE


## À quelle hauteur est son visage, sans compter le chapeau.
func _visage(modele: Node3D) -> float:
	var l := modele.find_children("*", "Skeleton3D", true, false)
	if l.is_empty():
		return Effets.hauteur(modele) - 0.19
	var sk := l[0] as Skeleton3D
	return (sk.global_transform * sk.get_bone_global_rest(sk.find_bone("tete"))).origin.y - modele.global_position.y + 0.13


## Un cylindre invisible : on ne marche pas sur la cour.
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
	royaume.adieu(id)


func vider() -> void:
	for id in gens.keys():
		_renvoyer(id)
	for id in choses:
		(choses[id] as Node).queue_free()
	choses.clear()


## Toute la cour applaudit, ou se remet à ce qu'elle faisait.
func applaudir(oui: bool) -> void:
	for id: String in gens:
		var m: Node3D = gens[id]["modele"]
		if gens[id]["rat"] and not id in MUSICIENS:
			m.attitude = "applaudit" if oui else "repos"


## Entend-on l'orchestre d'ici ? (La musique de fond se tait alors : sons.gd.)
func on_joue(ici: Vector3) -> bool:
	return is_instance_valid(_fanfare) and _concert < CONCERT and _fanfare.global_position.distance_to(ici) < 24.0


## Le concert, puis l'entracte. Quand quelqu'un parle, on joue en sourdine.
func _process(delta: float) -> void:
	if not is_instance_valid(_fanfare):
		return
	_concert += delta
	if _concert > CONCERT + ENTRACTE:
		_concert = 0.0
		_fanfare.play()
		_mettre_en_place("joue")
	elif _concert > CONCERT and _concert - delta <= CONCERT:
		_fanfare.stop()
		_mettre_en_place("repos")
	var bas: bool = Sons.parle() or dessous.occupe()
	_fanfare.volume_db = move_toward(_fanfare.volume_db, -13.0 if bas else -1.0, delta * 24.0)


func _mettre_en_place(attitude: String) -> void:
	for id in MUSICIENS:
		if gens.has(id):
			gens[id]["modele"].attitude = attitude
			gens[id]["modele"].reprendre_du_debut()


# --- Les choses -------------------------------------------------------------------------------------------------------------------

## Le milieu du bouchon, rue Baudrière, et le sens où il regarde.
func place_du_gras() -> Transform3D:
	var q: Array = dessous.au_long(Sentiers.GRAS[0], Sentiers.GRAS[1])
	var axe: Vector3 = q[1]
	return Transform3D(Basis(Vector3.UP, atan2(-axe.x, -axe.z)), q[0])


func _voulues() -> Dictionary:
	var e: String = royaume.etape
	var l := {"nacelle": quai()}
	if royaume.le_gras_est_la():
		l["gras"] = place_du_gras()
	for v in royaume.VANNES:
		l["volant_" + v] = repere(royaume.VANNES[v], "axe")
	if e == "traite" or au_port:
		l["traite"] = a_cote(repere("r_port", "table"), Vector3(-0.12, 0.27, -0.02), 0.0)
		var t: Transform3D = _distribution()["grignote"][2]
		l["litiere"] = Transform3D(t.basis, t.origin - Vector3(0, 0.30, 0))
	for k: int in royaume.JETONS:
		if not royaume.jetons.has(k):
			var s: String = royaume.JETONS[k][0]
			l["jeton_%d" % k] = dessous.repere_de(s) * Transform3D(Basis(), royaume.JETONS[k][1])
	return l


func _ranger_les_choses(ici: Vector3) -> void:
	var l := _voulues()
	for id in choses.keys():
		if not l.has(id) or (choses[id] as Node3D).global_position.distance_to(ici) > LOIN:
			(choses[id] as Node).queue_free()
			choses.erase(id)
	for id: String in l:
		if choses.has(id) or (l[id] as Transform3D).origin.distance_to(ici) > PRES:
			continue
		var n := Node3D.new()
		n.name = id.to_pascal_case()
		add_child(n)
		n.global_transform = l[id]
		choses[id] = n
		if id == "gras":
			for o in ["gras", "gras_dort", "gras_eveil"]:
				n.add_child(Objets.objet(o))
			(n.get_child(2) as Node3D).visible = false
			_mur(n, Vector3(3.5, 2.6, 1.7))
		elif id.begins_with("volant_"):
			n.add_child(Objets.objet("vanne_roue"))
			if royaume.vannes.has(id.trim_prefix("volant_")):
				n.rotate_object_local(Vector3.BACK, 1.1)
		elif id.begins_with("jeton_"):
			var o := Objets.objet(id)
			n.add_child(o)
			poser_un_jeton(o)
		else:
			n.add_child(Objets.objet(id))
			if id == "nacelle":
				_mur(n, Vector3(0.86, 0.9, 1.9), COUCHE)


## Un jeton ne se couche pas : appuyé, un peu de biais, on le voit de loin sans qu'il clignote.
func poser_un_jeton(o: Node3D) -> void:
	o.rotation = Vector3(-0.42, 0.5, 0.0)
	o.scale = Vector3.ONE * 1.6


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
