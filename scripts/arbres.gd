extends RefCounted
## Les arbres, les buissons et les massifs de fleurs. Leurs modèles viennent de donnees/arbres.bin
## (outils/arbres/fabriquer_arbres.py) : trois finesses, trois formes par espèce ; shaders/toon_arbre.gdshader
## tourne leurs bouquets de feuilles vers l'œil.

const Paquet := preload("res://scripts/paquet.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Tas := preload("res://scripts/maillage.gd")
const ESPECES := ["tilleul", "platane", "conifere"]
## Un carré de ville dont le milieu est plus loin que cela montre ses arbres légers.
const LOIN := 235.0
## Les verts, par quartier : francs, dorés, profonds. Puis les conifères, et les cerisiers en fleurs.
const VERTS := [[0x6DB452, 0x5DA547, 0x7DBE5A, 0x69AC57], [0x86B94F, 0x93C257, 0x78AE49, 0xA3C660], [0x4E9A55, 0x5BA65A, 0x478E4E, 0x6BAF66]]
const SOMBRES := [0x3E8A55, 0x2F7A4A, 0x4B8F4C]
const ROSES := [0xF6B7CD, 0xF9CBDA, 0xEFA3C0]

static var matiere: ShaderMaterial
static var _paquet: RefCounted
static var _prets := {}
## Les arbres plantés, par cases de 20 m, pour les feuilles qui en tombent (scripts/herbe.gd, dans un autre fil).
static var _cases := {}
static var _verrou := Mutex.new()


static func finesse() -> int:
	return 2 if Qualite.reglages().get("arbres_detailles", true) else 1


## À appeler une fois dans le fil principal : ensuite, les quartiers lus à part ne font que se servir.
static func preparer() -> void:
	if matiere:
		return
	matiere = ShaderMaterial.new()
	matiere.shader = preload("res://shaders/toon_arbre.gdshader")
	matiere.set_shader_parameter("vent", 1.0)
	matiere.set_shader_parameter("feuillages", preload("res://textures/feuillages.png"))
	_paquet = Paquet.new()
	_paquet.ouvrir("res://donnees/arbres.bin")
	for f in [finesse(), finesse() - 1]:
		for v in 3:
			for nom in ESPECES + ["buisson", "massif"]:
				modele(nom, f, v)


static func modele(nom: String, fin: int, variante := 0) -> Mesh:
	return petit("%s_%d_%d" % [nom, fin, variante])


static func petit(cle: String) -> Mesh:
	if not _prets.has(cle):
		var o: PackedByteArray = _paquet.octets("maillages", cle)
		_prets[cle] = null if o.is_empty() else Paquet.nappe(o, 0, true)[0]
	return _prets[cle]


static func _hasard(x: float, z: float, sel: int) -> int:
	return absi((int(floorf(x * 4.0)) * 73856093) ^ (int(floorf(z * 4.0)) * 19349663) ^ (sel * 83492791)) >> 3


## La forme d'un arbre : 0, 1 ou 2. Le cèdre (troisième forme des conifères) reste rare.
static func forme(espece: int, x: float, z: float) -> int:
	var h := _hasard(x, z, 1)
	return h % 3 if espece < 2 else (2 if h % 5 == 0 else h % 2)


## La couleur du feuillage : un accord par quartier de 260 m, quelques arbres à part, un tilleul sur trente en fleurs.
static func teinte(espece: int, x: float, z: float, sorte: int) -> Color:
	var h := _hasard(x, z, 2)
	if espece == 2:
		return Tas.couleur(SOMBRES[h % 3])
	if espece == 0 and h % 31 == 0:
		return Tas.couleur(ROSES[h % 3])
	var accord := _hasard(floorf(x / 260.0), floorf(z / 260.0), 3) % 3 if h % 5 else h % 3
	return Tas.couleur(VERTS[accord][sorte % 4])


## Plante les arbres d'un carré de ville : de près des modèles fins, de loin des légers. `arbres` :
## [[position du pied, échelle, espèce, sorte], …].
static func planter(racine: Node3D, nom: String, arbres: Array, lot: Callable) -> void:
	var boite := AABB(arbres[0][0], Vector3.ZERO)
	var pres := {}
	var loin := {}
	var cases := {}
	for a in arbres:
		var p: Vector3 = a[0]
		boite = boite.expand(p)
		var v := forme(a[2], p.x, p.z)
		var e: float = a[1]
		var tour := float(_hasard(p.x, p.z, 4) % 628) * 0.01
		var pose := Transform3D(Basis(Vector3.UP, tour).scaled(Vector3(e, e, e)), p)
		var couleur := teinte(a[2], p.x, p.z, a[3])
		var case_ := Vector2i(floori(p.x / 20.0), floori(p.z / 20.0))
		if not cases.has(case_):
			cases[case_] = []
		cases[case_].append([p, e, a[2], couleur])
		for sac in [[pres, Vector2i(a[2], v)], [loin, Vector2i(a[2], 2 if a[2] == 2 and v == 2 else 0)]]:
			if not (sac[0] as Dictionary).has(sac[1]):
				sac[0][sac[1]] = [[] as Array[Transform3D], [] as Array[Color], PackedColorArray()]
			var place: Array = sac[0][sac[1]]
			place[0].append(pose)
			place[1].append(Color.WHITE)
			place[2].append(couleur)
	_verrou.lock()
	_cases.merge(cases, true)                    # un quartier rebâti remplace les siens
	_verrou.unlock()
	# Une même boîte pour tous les lots du carré : près et loin se relaient exactement à la même distance.
	boite = boite.grow(5.0)
	boite.size.y += 9.0
	for etage in 2:
		var lots: Dictionary = [pres, loin][etage]
		for cle in lots:
			var mmi := MultiMeshInstance3D.new()
			mmi.name = "%s_%d_%d_%d" % [nom, etage, cle.x, cle.y]
			# Couleurs et données ensemble : sur téléphone, sans couleur d'instance, tout deviendrait noir.
			mmi.multimesh = lot.call(modele(ESPECES[cle.x], finesse() - etage, cle.y), lots[cle][0], lots[cle][1], lots[cle][2])
			mmi.material_override = matiere
			mmi.custom_aabb = boite
			if etage == 0:
				mmi.visibility_range_end = LOIN
			else:
				mmi.visibility_range_begin = LOIN
			racine.add_child(mmi)


## Les arbres à moins de `rayon` mètres : [[pied, échelle, espèce, couleur], …]. Peut être appelé d'un autre fil.
static func autour(p: Vector3, rayon: float) -> Array:
	var res := []
	_verrou.lock()
	for i in range(floori((p.x - rayon) / 20.0), floori((p.x + rayon) / 20.0) + 1):
		for j in range(floori((p.z - rayon) / 20.0), floori((p.z + rayon) / 20.0) + 1):
			for a in _cases.get(Vector2i(i, j), []):
				if Vector2(a[0].x - p.x, a[0].z - p.z).length_squared() < rayon * rayon:
					res.append(a)
	_verrou.unlock()
	return res


## Des buissons ou des massifs, pour un carré de ville. Au-delà de `portee`, on ne les voit plus.
static func semer(racine: Node3D, nom: String, espece: String, poses: Array[Transform3D], teintes: Array[Color], portee: float, lot: Callable) -> void:
	var boite := AABB(poses[0].origin, Vector3.ZERO)
	var lots := {}
	for i in poses.size():
		var p := poses[i].origin
		boite = boite.expand(p)
		for cle in [Vector2i(0, _hasard(p.x, p.z, 1) % 3), Vector2i(1, 0)]:
			if not lots.has(cle):
				lots[cle] = [[] as Array[Transform3D], [] as Array[Color], PackedColorArray()]
			lots[cle][0].append(poses[i])
			lots[cle][1].append(Color.WHITE)
			lots[cle][2].append(teintes[i])
	boite = boite.grow(1.5)
	var relais := minf(portee * 0.6, 130.0)
	for cle in lots:
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "%s_%d_%d" % [nom, cle.x, cle.y]
		mmi.multimesh = lot.call(modele(espece, finesse() - cle.x, cle.y), lots[cle][0], lots[cle][1], lots[cle][2])
		mmi.material_override = matiere
		mmi.custom_aabb = boite
		mmi.visibility_range_begin = 0.0 if cle.x == 0 else relais
		mmi.visibility_range_end = relais if cle.x == 0 else portee
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if espece == "buisson" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		racine.add_child(mmi)
