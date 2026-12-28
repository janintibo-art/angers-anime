extends RefCounted
## Les arbres, les buissons et les massifs de fleurs. Leurs modèles viennent de donnees/arbres.bin
## (outils/arbres/fabriquer_arbres.py) : trois finesses, une à trois formes par espèce, puis des silhouettes ;
## shaders/toon_arbre.gdshader tourne leurs bouquets de feuilles vers l'œil.

const Paquet := preload("res://scripts/paquet.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Tas := preload("res://scripts/maillage.gd")
const ESPECES := ["tilleul", "platane", "conifere", "chene", "peuplier"]
## Combien de formes a chaque espèce ; la troisième des conifères est le cèdre.
const FORMES := [3, 3, 3, 2, 1]
## Par espèce, comparés au tilleul : la grosseur du tronc, la largeur de l'ombre, la hauteur d'où tombent les feuilles.
const TRONCS := [1.0, 1.5, 1.0, 1.7, 1.1]
const OMBRAGES := [1.0, 1.5, 1.0, 2.0, 0.95]
const CHUTES := [1.0, 1.7, 1.0, 1.8, 2.2]
## Un carré de ville dont le milieu est plus loin que cela montre ses arbres légers, puis de simples silhouettes :
## sur ordinateur, puis sur téléphone et dans le Quest.
const RELAIS := [175.0, 350.0, 620.0]
const RELAIS_LEGERS := [150.0, 280.0, 460.0]
## Et au niveau le plus bas (le Quest) : deux yeux à dessiner, soixante-douze fois par seconde.
const RELAIS_DU_CASQUE := [95.0, 190.0, 380.0]
## Au-delà, plus aucun arbre d'un carré n'est à portée des ombres du téléphone.
const FIN_DES_OMBRES := 265.0
## Les verts, par quartier : francs, dorés, profonds. Puis les conifères, et les cerisiers en fleurs.
const VERTS := [[0x6DB452, 0x5DA547, 0x7DBE5A, 0x69AC57], [0x86B94F, 0x93C257, 0x78AE49, 0xA3C660], [0x4E9A55, 0x5BA65A, 0x478E4E, 0x6BAF66]]
const SOMBRES := [0x3E8A55, 0x2F7A4A, 0x4B8F4C]
## Le peuplier, d'un vert un peu gris.
const ARGENTES := [0x8FBE62, 0x7FB25C, 0x9CC96E]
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
			for nom in ["buisson", "massif"]:
				modele(nom, f, v)
	for niveau in etages():
		for e in ESPECES.size():
			for v in FORMES[e]:
				petit("%s_%s_%d" % [ESPECES[e], niveau, v])


## Du plus près au plus loin : les finesses qui se relaient. La dernière, « ombre », ne se voit pas : sur téléphone, elle
## porte l'ombre des arbres proches à la place de leurs modèles, cinq fois plus lourds.
static func etages() -> Array:
	return ["2", "1", "0", "loin"] if finesse() == 2 else ["1", "0", "loin", "horizon", "ombre"]


static func modele(nom: String, fin: int, variante := 0) -> Mesh:
	return petit("%s_%d_%d" % [nom, fin, variante])


static func petit(cle: String) -> Mesh:
	if not _prets.has(cle):
		var o: PackedByteArray = _paquet.octets("maillages", cle)
		_prets[cle] = null if o.is_empty() else Paquet.nappe(o, 0, true)[0]
	return _prets[cle]


static func _hasard(x: float, z: float, sel: int) -> int:
	return absi((int(floorf(x * 4.0)) * 73856093) ^ (int(floorf(z * 4.0)) * 19349663) ^ (sel * 83492791)) >> 3


## La forme d'un arbre. Le cèdre (troisième forme des conifères) reste rare.
static func forme(espece: int, x: float, z: float) -> int:
	var h := _hasard(x, z, 1)
	return (2 if h % 5 == 0 else h % 2) if espece == 2 else h % int(FORMES[espece])


## La couleur du feuillage : un accord par quartier de 260 m, quelques arbres à part, un tilleul sur trente en fleurs.
static func teinte(espece: int, x: float, z: float, sorte: int) -> Color:
	var h := _hasard(x, z, 2)
	if espece == 2:
		return Tas.couleur(SOMBRES[h % 3])
	if espece == 4:
		return Tas.couleur(ARGENTES[h % 3])
	if espece == 0 and h % 31 == 0:
		return Tas.couleur(ROSES[h % 3])
	var accord := _hasard(floorf(x / 260.0), floorf(z / 260.0), 3) % 3 if h % 5 else h % 3
	if espece == 3 and accord == 1:
		accord = 0                               # un chêne n'a pas de vert doré
	return Tas.couleur(VERTS[accord][sorte % 4])


## Plante les arbres d'un carré de ville : de près des modèles fins, plus loin des légers, à l'horizon des silhouettes.
## `arbres` : [[position du pied, échelle, espèce, sorte, largeur], …].
static func planter(racine: Node3D, nom: String, arbres: Array, lot: Callable) -> void:
	var boite := AABB(arbres[0][0], Vector3.ZERO)
	var niveaux := etages()
	var peu: bool = Qualite.reglages().get("peu_d_arbres", false)
	var relais: Array = RELAIS if finesse() == 2 else RELAIS_DU_CASQUE if peu else RELAIS_LEGERS
	var lots: Array[Dictionary] = []
	for n in niveaux:
		lots.append({})
	var cases := {}
	var cime := 0.0
	for a in arbres:
		var p: Vector3 = a[0]
		boite = boite.expand(p)
		var v := forme(a[2], p.x, p.z)
		var e: float = a[1]
		cime = maxf(cime, e)
		var tour := float(_hasard(p.x, p.z, 4) % 628) * 0.01
		var pose := Transform3D(Basis(Vector3.UP, tour).scaled(Vector3(e * a[4], e, e * a[4])), p)
		var couleur := teinte(a[2], p.x, p.z, a[3])
		var case_ := Vector2i(floori(p.x / 20.0), floori(p.z / 20.0))
		if not cases.has(case_):
			cases[case_] = []
		cases[case_].append([p, e, a[2], couleur])
		for n in niveaux.size():
			# Seuls les modèles fins ont plusieurs formes ; le cèdre garde la sienne jusqu'au bout.
			var cle := Vector2i(a[2], v if niveaux[n] in ["1", "2", "ombre"] and not peu else (2 if a[2] == 2 and v == 2 else 0))
			if not lots[n].has(cle):
				lots[n][cle] = [[] as Array[Transform3D], [] as Array[Color], PackedColorArray()]
			var place: Array = lots[n][cle]
			place[0].append(pose)
			place[1].append(Color.WHITE)
			place[2].append(couleur)
	_verrou.lock()
	_cases.merge(cases, true)                    # un quartier rebâti remplace les siens
	_verrou.unlock()
	# Une même boîte pour tous les lots du carré : ils se relaient exactement à la même distance.
	boite = boite.grow(3.0 + 3.0 * cime)
	boite.size.y += 9.0 * cime
	for n in niveaux.size():
		for cle in lots[n]:
			var mmi := MultiMeshInstance3D.new()
			mmi.name = "%s_%d_%d_%d" % [nom, n, cle.x, cle.y]
			# Couleurs et données ensemble : sur téléphone, sans couleur d'instance, tout deviendrait noir.
			mmi.multimesh = lot.call(petit("%s_%s_%d" % [ESPECES[cle.x], niveaux[n], cle.y]), lots[n][cle][0], lots[n][cle][1], lots[n][cle][2])
			mmi.material_override = matiere
			mmi.custom_aabb = boite
			if niveaux[n] == "ombre":
				mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
				mmi.visibility_range_end = FIN_DES_OMBRES
				racine.add_child(mmi)
				continue
			if niveaux.has("ombre"):
				mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if n > 0:
				mmi.visibility_range_begin = relais[n - 1]
			if n < relais.size():
				mmi.visibility_range_end = relais[n]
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
