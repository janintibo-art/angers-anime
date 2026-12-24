extends "res://scripts/troupe.gd"
## Ceux des ardoisières : Bielle et sa draisine, Honorine et sa grande ardoise, Séraphin, Blondine, les sabots d'Edmond, l'Écho dans
## sa paroi, Mémé Asaphe au vieux fond, sept chats qui n'ont pas de profil, et des mineurs qu'on ne voit que de loin.
## Ce qu'ils disent et ce qui leur arrive : fonds.gd.

const Asaphe := preload("res://scripts/asaphe.gd")
const Visage := preload("res://scripts/visage_echo.gd")
const Compte := preload("res://scripts/compte.gd")
const Draisine := preload("res://scripts/draisine.gd")
const CHAMBRE := "s_chambre"
## Dans le repère d'une salle : x vers le fond, y en haut, z à droite (outils/blender/ardoisieres.py).
const LAC := -42.0
const PLAGE := -41.2
const VOIE := Vector3(7.6, 0.0, 1.55)
const BARQUE := {"quai": Vector3(21.3, LAC, 2.0), "rive": Vector3(57.3, LAC, 2.0)}
const POTENCE := Vector3(16.3, 3.30, 8.4)
## La caisse du bassicot pend à trois mètres sous son crochet.
const CROCHET := 3.02
const PUITS := Vector3(56.0, 54.75, 0.0)
const VISAGE := Vector3(38.8, -2.6, 15.9)
## Quand tout le monde vient voir : où l'on se tient devant la grande ardoise, et vers où l'on regarde.
const DEVANT := {"seraphin": [Vector3(3.3, 0, -7.0), Vector3(1.0, 0, -0.75)], "blondine": [Vector3(6.9, 0, -11.2), Vector3(-0.55, 0, 1.0)]}
## Les sept chats : leur salle, leur place, et vers où ils montrent leur bon côté.
const CHATS := {1: ["halte", Vector3(14.75, 0.34, -2.6), Vector3(-1, 0, 0.5)], 2: ["chambre", Vector3(7.35, 0, 14.5), Vector3(0.2, 0, -1)], 3: ["g_fond", Vector3(26.0, 0, 1.25), Vector3.ZERO],
	4: ["chambre", Vector3(35.2, 0, -15.75), Vector3(-1, 0, 0.35)], 5: ["chambre", Vector3(48.1, 2.86, -2.02), Vector3(-1, 0, -0.35)], 6: ["chambre", Vector3(15.6, PLAGE, -3.0), Vector3(0.4, 0, 1)],
	7: ["asaphe", Vector3(5.3, 2.10, 4.35), Vector3(-0.2, 0, -1)]}


func _init() -> void:
	pres = 150.0
	loin = 170.0


## Une place dans une salle, et vers où l'on y regarde.
func dans(salle: String, ou: Vector3, vers := Vector3.BACK) -> Transform3D:
	return dessous.repere_de(salle) * Transform3D(Basis(Vector3.UP, atan2(vers.x, vers.z)), ou)


# --- Qui se tient où ---------------------------------------------------------------------------------------------------------

func _distribution() -> Dictionary:
	var l := {}
	if recit.etape != "inconnu":
		l["bielle"] = [7, "Bielle", place_de_la_draisine() * Transform3D(Basis(), Draisine.PERCHOIR), 2.4]
	l["honorine"] = ["gens_honorine", "Honorine Créance", repere(CHAMBRE, "honorine"), 3.1]
	for q in [["seraphin", "gens_seraphin", "Séraphin Fendard", 2.2], ["blondine", "gens_blondine", "Blondine Filin", 2.0]]:
		l[q[0]] = [q[1], q[2], dans("chambre", DEVANT[q[0]][0], DEVANT[q[0]][1]) if recit.on_se_rassemble() else repere(CHAMBRE, q[0]), q[3]]
	l["edmond"] = ["", "Edmond", repere(CHAMBRE, "edmond"), 1.9]
	l["echo"] = ["", "L'Écho", dans("chambre", VISAGE, Vector3(0, 0, -1)), 0.0]
	l["asaphe"] = ["", "Mémé Asaphe", repere("s_asaphe", "asaphe"), 3.6]
	return l


## Elle attend sur la voie, le nez vers le tunnel, dans l'une ou l'autre de ses deux gares.
func place_de_la_draisine() -> Transform3D:
	return dans(recit.draisine, VOIE, Vector3(-1, 0, 0))


func place_de_la_barque() -> Transform3D:
	return dans("chambre", BARQUE[recit.barque], Vector3(-1.0 if recit.barque == "quai" else 1.0, 0, 0))


## `bas` : de combien elle est descendue, en mètres.
func place_du_bassicot(bas: float) -> Transform3D:
	return dans("chambre", Vector3(POTENCE.x, -bas, POTENCE.z), Vector3(-1, 0, 0))


# --- Arriver, partir -----------------------------------------------------------------------------------------------------------

func _appeler(id: String, f: Array) -> void:
	if f[0] is int or f[0] != "":
		super(id, f)
		return
	var n := Node3D.new()
	n.name = id.to_pascal_case()
	add_child(n)
	n.global_transform = f[2]
	var modele := n
	var haut := 0.0
	match id:
		"edmond":
			for m in [-1.0, 1.0]:
				var s := Objets.objet("edmond_g" if m < 0.0 else "edmond_d")
				s.position = Vector3(0.15 * m, 0.10, 0.0)
				s.rotation.y = 0.16 * m
				n.add_child(s)
			haut = 0.30
			n.set_meta("bulle", 0.45)
		"echo":
			modele = Visage.new()
			modele.dessous = dessous
			n.add_child(modele)
		"asaphe":
			modele = Asaphe.new()
			n.add_child(modele)
			modele.batir(f[1])
			modele.cible = dessous.principal.acteurs._yeux
			haut = modele.yeux()
			n.set_meta("bulle", haut + 0.35)
			_corps(n, 0.95, 2.4)
	n.set_meta("modele", modele)
	gens[id] = {"id": id, "nom": f[1], "noeud": n, "modele": modele, "rat": false, "haut": haut, "portee": f[3], "place": (f[2] as Transform3D).origin}


func _solide(id: String) -> bool:
	return id != "bielle"


# --- Les choses -------------------------------------------------------------------------------------------------------------------

func _voulues() -> Dictionary:
	var a: Array = Morceaux.fiches()[CHAMBRE]["ardoise"]
	var mur: Transform3D = dessous.repere_de("chambre")
	var l := {"draisine": place_de_la_draisine(), "barque": place_de_la_barque(), "bassicot": place_du_bassicot(recit.caisse),
		"marmite": dans("chambre", Vector3(12.3, 0, -1.45)), "au_loin": mur,
		"compte": Transform3D(mur.basis * Basis(Vector3.UP, PI * 0.5), Morceaux.origine(CHAMBRE) + Vector3(a[0], a[1], a[2]) + mur.basis.x * 0.012)}
	if recit.etape != "fini":
		l["bouchon"] = dans("chambre", PUITS)
	for k: int in CHATS:
		l["chat_%d" % k] = place_du_chat(k)
	return l


func place_du_chat(k: int) -> Transform3D:
	var c: Array = CHATS[k]
	if c[0] != "g_fond":
		return dans(c[0], c[1], c[2])
	var q: Array = dessous.au_long(c[0], (c[1] as Vector3).x)
	var axe := (q[1] as Vector3) * Vector3(1, 0, 1)
	var mur := axe.normalized().cross(Vector3.UP)
	return Transform3D(Basis(Vector3.UP, atan2(-mur.x - axe.x * 0.9, -mur.z - axe.z * 0.9)), q[0] + mur * (c[1] as Vector3).z)


func suivre(ici: Vector3) -> void:
	super(ici)
	# La draisine, la barque et la caisse ne restent pas en place comme le reste : elles sont où il les a laissées.
	var l := _voulues()
	for id in ["draisine", "barque", "bassicot"]:
		if choses.has(id):
			(choses[id] as Node3D).global_transform = l[id]
			(choses[id] as Node3D).visible = true
	if choses.has("bassicot"):
		tendre_la_corde()
	if choses.has("compte"):
		(choses["compte"].get_child(0) as Compte).ecrire(recit.corvees_faites(), recit.etape == "fini")


## La corde du bassicot, de la poulie au crochet, où que soit la caisse.
func tendre_la_corde() -> void:
	var n: Node3D = choses["bassicot"]
	var corde := n.get_node("Corde") as MeshInstance3D
	var haut: float = dessous.repere_de("chambre").origin.y + POTENCE.y
	var long := maxf(haut - n.global_position.y - CROCHET, 0.02)
	corde.scale = Vector3(1, long, 1)
	corde.position = Vector3(0, CROCHET + long * 0.5, 0)


func _monter(id: String, n: Node3D) -> void:
	match id:
		"draisine":
			Draisine.monter(n)
			_mur(n, Vector3(1.0, 1.0, 2.4), COUCHE)
		"bassicot":
			n.add_child(Objets.objet("bassicot"))
			var c := CylinderMesh.new()
			c.top_radius = 0.022
			c.bottom_radius = 0.022
			c.height = 1.0
			c.radial_segments = 6
			c.rings = 1
			var corde := MeshInstance3D.new()
			corde.name = "Corde"
			corde.mesh = c
			var m := StandardMaterial3D.new()
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			m.albedo_color = Color("8a7452")
			corde.material_override = m
			corde.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			n.add_child(corde)
			tendre_la_corde.call_deferred()
		"compte":
			var a: Array = Morceaux.fiches()[CHAMBRE]["ardoise"]
			var c := Compte.new()
			n.add_child(c)
			c.preparer(float(a[3]), float(a[4]))
			c.ecrire(recit.corvees_faites(), recit.etape == "fini")
		"au_loin":
			n.add_child(AuLoin.new())
		"marmite":
			super(id, n)
			(n.get_child(0) as Node3D).scale = Vector3.ONE * 1.15
		_:
			super(id, n)


## Treize mineurs pendus à leur corde, de l'autre côté du vide. Ils piquent la paroi depuis toujours, chacun à son rythme.
class AuLoin extends Node3D:
	const EPAULE := Vector3(-0.16, 0.75, 0.0)
	var _places: Array[Transform3D] = []
	var _bras: MultiMesh
	var _temps := 0.0

	func _ready() -> void:
		name = "AuLoin"
		global_transform = Transform3D()
		var o := Morceaux.origine(CHAMBRE)
		for b: Array in Morceaux.fiches()[CHAMBRE]["balcons"]:
			# À côté du balcon, contre la pierre, et le nez dessus.
			var r := Transform3D(Basis(Vector3.UP, float(b[3])), o + Vector3(b[0], b[1], b[2]))
			var cote := 1.0 if _places.size() % 2 == 0 else -1.0
			_places.append(r * Transform3D(Basis(Vector3.UP, PI).scaled(Vector3.ONE * 1.15), Vector3(3.1 * cote, -0.9, 0.15)))
		_semer("mineur_loin", _places)
		_bras = _semer("mineur_bras", _places)

	func _semer(objet: String, l: Array[Transform3D]) -> MultiMesh:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = Objets.maille(objet)
		mm.instance_count = l.size()
		for k in l.size():
			mm.set_instance_transform(k, l[k])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = Objets.matiere()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		return mm

	func _process(delta: float) -> void:
		_temps += delta
		for k in _places.size():
			var u := fposmod(_temps / (1.5 + 0.13 * (k % 5)) + 0.37 * k, 1.0)
			var leve := smoothstep(0.0, 0.72, u) * (1.0 - smoothstep(0.76, 0.86, u))
			_bras.set_instance_transform(k, _places[k] * Transform3D(Basis(Vector3.RIGHT, 0.25 - 1.25 * leve), EPAULE))


# --- À portée de voix --------------------------------------------------------------------------------------------------------------

## Le chat qu'il a sous la main, ou 0. Celui du toit se voit d'en bas : on ne regarde pas trop la hauteur.
func chat_proche(ici: Vector3, portee: float) -> int:
	for k: int in CHATS:
		if choses.has("chat_%d" % k):
			var p: Vector3 = (choses["chat_%d" % k] as Node3D).global_position
			if Vector2(p.x - ici.x, p.z - ici.z).length() < portee and absf(p.y - ici.y) < 3.2:
				return k
	return 0
