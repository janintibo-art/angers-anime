extends Node3D
## L'herbe, les pâquerettes et les feuilles autour du roi : quelques centaines de touffes replantées à mesure qu'il
## avance, là où donnees/pelouses.bin dit qu'il y a de la pelouse (outils/arbres/fabriquer_pelouses.py). Chaque place
## dépend du lieu seulement : en revenant sur ses pas, on retrouve les mêmes. Le calcul se fait dans un fil à part.

const Paquet := preload("res://scripts/paquet.gd")
const Relief := preload("res://scripts/relief.gd")
const Arbres := preload("res://scripts/arbres.gd")
const Tas := preload("res://scripts/maillage.gd")
## On replante quand l'œil a fait ce chemin.
const PAS := 4.0
## Les sortes de touffes : trois herbes, deux fleurs des champs, les feuilles mortes, celles qui tombent.
const SORTES := ["herbe_0", "herbe_1", "herbe_2", "paquerette_0", "paquerette_1", "feuille_morte", "feuille_volante"]
const PELOUSE := -0.04            # la nappe des pelouses, sous le niveau des rues (COUCHES, poser_ville.py)
const VERTS := [0x7FC257, 0x74B950, 0x8CCB5F, 0x69AD4C]
const FANEES := [0xC98B3C, 0xB5702F, 0xD9A94A, 0x9A6A38, 0xA8A04A]
const FLEURETTES := [0xFFFFFF, 0xFFFFFF, 0xFFE169, 0xE8D4FF]

var portee := 20.0
var maille := 1.1

var _ou := Vector3.INF
var _tache := -1
var _lots: Array[MultiMeshInstance3D] = []
var _paquet: RefCounted
var _carres := {}                 # « i_j » -> 320 lignes de 40 octets
var _x0 := 0.0
var _z0 := 0.0
var _cote := 320
var _neuf := []
## Là où quelque chose couvre la pelouse (la dalle d'un jeu de boule, un plancher de guinguette) : [centre, grand axe,
## demi-longueur, demi-largeur]. Donné une fois, d'un bloc, par qui pose ces choses (coins.gd) : le fil qui plante ne
## fait que le lire.
static var dalles: Array = []


func preparer(p_portee: float, p_maille: float) -> void:
	portee = p_portee
	maille = p_maille
	Arbres.preparer()
	Arbres.matiere.set_shader_parameter("portee_herbe", portee)
	_paquet = Paquet.new()
	if not _paquet.ouvrir("res://donnees/pelouses.bin"):
		return
	_x0 = _paquet.table["x0"]
	_z0 = _paquet.table["z0"]
	_cote = int(_paquet.table["cote"])
	for nom in SORTES:
		var mmi := MultiMeshInstance3D.new()
		mmi.name = nom.to_pascal_case()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		mm.mesh = Arbres.petit(nom)
		mmi.multimesh = mm
		mmi.material_override = Arbres.matiere
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mmi)
		_lots.append(mmi)


func _process(_delta: float) -> void:
	if _tache >= 0:
		if WorkerThreadPool.is_task_completed(_tache):
			WorkerThreadPool.wait_for_task_completion(_tache)
			_tache = -1
			_poser()
		return
	var camera := get_viewport().get_camera_3d()
	if camera == null or _lots.is_empty():
		return
	var oeil := camera.global_position
	visible = oeil.y < 400.0                     # les salles sont loin au-dessus de la ville
	if visible and Vector2(oeil.x - _ou.x, oeil.z - _ou.z).length_squared() > PAS * PAS:
		_ou = oeil
		_tache = WorkerThreadPool.add_task(_planter.bind(oeil), false, "herbe")


## Tout planter sans attendre (photos, essais).
func tout_de_suite(oeil: Vector3) -> void:
	if _tache >= 0:
		WorkerThreadPool.wait_for_task_completion(_tache)
		_tache = -1
	_ou = oeil
	_planter(oeil)
	_poser()


func _exit_tree() -> void:
	if _tache >= 0:
		WorkerThreadPool.wait_for_task_completion(_tache)
		_tache = -1


func _poser() -> void:
	var boite := AABB(_ou - Vector3(portee + 20.0, 40.0, portee + 20.0), Vector3(portee * 2.0 + 40.0, 80.0, portee * 2.0 + 40.0))
	for k in _lots.size():
		var octets: PackedFloat32Array = _neuf[k]
		var mm := _lots[k].multimesh
		var nb := octets.size() / 20
		# La place ne fait que grandir : la refaire à chaque pas coûterait plus cher que les touffes.
		if nb > mm.instance_count:
			mm.instance_count = nb + 40
		if mm.instance_count > 0:
			octets.resize(mm.instance_count * 20)
			mm.buffer = octets
		mm.visible_instance_count = nb
		_lots[k].custom_aabb = boite
		_lots[k].visible = nb > 0


## Vrai si les quatre mètres carrés autour du point sont de l'herbe : jamais une touffe sur le bord d'une allée.
func _sur_herbe(x: float, z: float) -> bool:
	return _verte(floori(x - 0.5), floori(z - 0.5)) and _verte(floori(x + 0.5), floori(z + 0.5)) \
			and _verte(floori(x - 0.5), floori(z + 0.5)) and _verte(floori(x + 0.5), floori(z - 0.5))


func _verte(x: int, z: int) -> bool:
	var u := x - int(_x0)
	var v := z - int(_z0)
	var i := floori(float(u) / _cote)
	var j := floori(float(v) / _cote)
	var cle := Vector2i(i, j)
	if not _carres.has(cle):
		if _carres.size() > 12:
			_carres.clear()
		_carres[cle] = _paquet.octets("carres", "%d_%d" % [i, j])
	var o: PackedByteArray = _carres[cle]
	if o.is_empty():
		return false
	var a := u - i * _cote
	return (o[(v - j * _cote) * (_cote >> 3) + (a >> 3)] >> (a & 7)) & 1 == 1


## Vrai si ce point est sous une des dalles : pas de touffe à travers un plancher.
static func _sous_une_dalle(couvert: Array, x: float, z: float) -> bool:
	for c in couvert:
		var r := Vector2(x, z) - (c[0] as Vector2)
		var axe: Vector2 = c[1]
		if absf(r.dot(axe)) < float(c[2]) + 0.15 and absf(r.dot(Vector2(-axe.y, axe.x))) < float(c[3]) + 0.15:
			return true
	return false


static func _hasard(a: int, b: int) -> int:
	var h := (a * 73856093) ^ (b * 19349663)
	h = (h ^ (h >> 13)) * 1274126177
	return (h ^ (h >> 16)) & 0x7FFFFFFF


func _planter(oeil: Vector3) -> void:
	var sacs := []
	for s in SORTES:
		sacs.append(PackedFloat32Array())
	var loin := portee + PAS
	var couvert := dalles.filter(func(c: Array) -> bool:
		return (c[0] as Vector2).distance_to(Vector2(oeil.x, oeil.z)) < loin + float(c[2]) + float(c[3]))
	var x0 := floori((oeil.x - loin) / maille)
	var z0 := floori((oeil.z - loin) / maille)
	for i in range(x0, x0 + ceili(2.0 * loin / maille) + 1):
		for j in range(z0, z0 + ceili(2.0 * loin / maille) + 1):
			var h := _hasard(i, j)
			var x := (i + float(h & 255) / 255.0) * maille
			var z := (j + float((h >> 8) & 255) / 255.0) * maille
			var d := Vector2(x - oeil.x, z - oeil.z).length()
			# Serrée près de l'œil, puis une touffe sur deux.
			if d > loin or (d > portee * 0.55 + 4.0 and (h >> 16) & 1) or not _sur_herbe(x, z) or _sous_une_dalle(couvert, x, z):
				continue
			var sorte := (h >> 17) % 3
			# Les fleurs des champs poussent par plaques.
			var plaque := _hasard(floori(x / 7.0), floori(z / 7.0)) % 100
			if plaque < 34 and (h >> 20) % 100 < 26:
				sorte = 3 + (h >> 27) % 2
			var e := 0.75 + float((h >> 11) & 63) / 90.0
			var teinte := Tas.couleur(VERTS[(h >> 24) % 4] if sorte < 3 else FLEURETTES[_hasard(floori(x / 7.0), floori(z / 7.0)) % 4])
			_ajouter(sacs[sorte], Basis(Vector3.UP, float(h & 1023) * 0.00614).scaled(Vector3(e, e, e)), Vector3(x, Relief.hauteur(x, z) + PELOUSE, z), teinte, 2.0)
	# Sous les arbres : quelques feuilles à terre, et celles qui tombent.
	for a in Arbres.autour(oeil, portee + 12.0):
		var pied: Vector3 = a[0]
		var h := _hasard(int(pied.x * 10.0), int(pied.z * 10.0))
		if a[2] == 2:
			continue                               # les conifères gardent leurs aiguilles
		var rose: bool = (a[3] as Color).b > (a[3] as Color).g
		for k in 6:
			var g := _hasard(h, k + 5)
			var r := 0.5 + float(g & 255) / 255.0 * 2.6 * float(a[1])
			var tour := float((g >> 8) & 1023) * 0.00614
			var p := pied + Vector3(cos(tour) * r, 0, sin(tour) * r)
			p.y = Relief.hauteur(p.x, p.z) + 0.02
			var teinte: Color = a[3] if rose else Tas.couleur(FANEES[(g >> 18) % 5])
			if k < 4:
				_ajouter(sacs[5], Relief.assiette(Basis(Vector3.UP, tour * 3.0), p.x, p.z, 0.6), p, teinte, 2.0)
			elif k == 4 or rose:
				p.y = pied.y + 0.1
				_ajouter(sacs[6], Basis.from_scale(Vector3.ONE * float(Arbres.CHUTES[a[2]])), p, teinte, float(g & 1023) / 1024.0)
	_neuf = sacs


static func _ajouter(sac: PackedFloat32Array, b: Basis, p: Vector3, t: Color, a: float) -> void:
	sac.append_array([b.x.x, b.y.x, b.z.x, p.x, b.x.y, b.y.y, b.z.y, p.y, b.x.z, b.y.z, b.z.z, p.z, 1.0, 1.0, 1.0, 1.0, t.r, t.g, t.b, a])
