extends "res://scripts/troupe.gd"
## La cour de Grignote Ier, le garde, le pilote et sa baignoire, Taurin et sa lampe, Célestin et ses tonneaux, Régine et son
## parasol. Ce qu'ils disent et ce qui leur arrive : royaume.gd.

const Sentiers := preload("res://scripts/sentiers.gd")
## Le métronome de l'orchestre : une croche de la marche des sardines (outils/sons/sons_du_dessous.py).
const CROCHE := 60.0 / 132.0
## Son air fait soixante-quatre temps. L'orchestre le joue deux fois, va voir s'il reste du fromage, et recommence.
const CONCERT := 128.0 * CROCHE
const ENTRACTE := 22.0
const MUSICIENS := ["rat_7", "rat_8"]

## Le traité est signé, mais personne ne disparaît sous le nez du roi : ils restent au port tant qu'il y est.
var au_port := false
var _fanfare: AudioStreamPlayer3D
var _concert := 0.0


# --- Qui se tient où ---------------------------------------------------------------------------------------------------------

func _distribution() -> Dictionary:
	var e: String = recit.etape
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
	super(ici)


func _appeler(id: String, f: Array) -> void:
	super(id, f)
	if not id in MUSICIENS:
		return
	var modele: Node3D = gens[id]["modele"]
	modele.mesure = CROCHE * 2.0
	modele.decale = 0.0 if id == "rat_7" else CROCHE
	if id == "rat_7":
		_fanfare = Sons.attacher("fanfare_des_rats", gens[id]["noeud"], 3.2)
		_concert = CONCERT + ENTRACTE


## On ne se cogne ni aux porteurs de la litière, ni à Sa Majesté dans la sienne.
func _solide(id: String) -> bool:
	return id != "grignote" and not id.begins_with("porteur")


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
	var e: String = recit.etape
	var l := {"nacelle": quai()}
	if recit.le_gras_est_la():
		l["gras"] = place_du_gras()
	for v in recit.VANNES:
		l["volant_" + v] = repere(recit.VANNES[v], "axe")
	if e == "traite" or au_port:
		l["traite"] = a_cote(repere("r_port", "table"), Vector3(-0.12, 0.27, -0.02), 0.0)
		var t: Transform3D = _distribution()["grignote"][2]
		l["litiere"] = Transform3D(t.basis, t.origin - Vector3(0, 0.30, 0))
	for k: int in recit.JETONS:
		if not recit.jetons.has(k):
			var s: String = recit.JETONS[k][0]
			l["jeton_%d" % k] = dessous.repere_de(s) * Transform3D(Basis(), recit.JETONS[k][1])
	return l


func _monter(id: String, n: Node3D) -> void:
	if id == "gras":
		for o in ["gras", "gras_dort", "gras_eveil"]:
			n.add_child(Objets.objet(o))
		(n.get_child(2) as Node3D).visible = false
		_mur(n, Vector3(3.5, 2.6, 1.7))
	elif id.begins_with("volant_"):
		n.add_child(Objets.objet("vanne_roue"))
		if recit.vannes.has(id.trim_prefix("volant_")):
			n.rotate_object_local(Vector3.BACK, 1.1)
	elif id.begins_with("jeton_"):
		var o := Objets.objet(id)
		n.add_child(o)
		poser_un_jeton(o)
	else:
		super(id, n)
		if id == "nacelle":
			_mur(n, Vector3(0.86, 0.9, 1.9), COUCHE)


## Un jeton ne se couche pas : appuyé, un peu de biais, on le voit de loin sans qu'il clignote.
func poser_un_jeton(o: Node3D) -> void:
	o.rotation = Vector3(-0.42, 0.5, 0.0)
	o.scale = Vector3.ONE * 1.6
