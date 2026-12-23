extends Node3D
## La caméra des soirées. Des gros plans pour ceux qui parlent, un plan large quand le narrateur raconte. Personne ne lui
## dit où se mettre : elle essaie des places autour de chaque visage et garde celles d'où on le voit vraiment, sans
## lampe, sans étagère et sans voisin de table au milieu. Le même visage n'est pas filmé deux fois de suite du même côté.
##
## La boîte de dialogue couvre le bas de l'image : tout se cadre dans la moitié haute.

const Qualite := preload("res://scripts/qualite.gd")
const FOV_VISAGE := 40.0
const FOV_LARGE := 58.0
## Un écran de téléphone est très large : au-delà, les gens au bord de l'image s'étirent. Tangente du demi-angle.
const LARGEUR := 0.98
## Où l'on essaie de se mettre : côtés (degrés, à partir du regard), distances et hauteurs, de la meilleure à la pire.
const COTES := [28.0, -28.0, 42.0, -42.0, 16.0, -16.0, 58.0, -58.0, 72.0, -72.0]
const DISTANCES := [1.55, 1.9, 1.4, 2.3, 2.8]
const HAUTEURS := [0.04, 0.22, -0.08, 0.42]
## Du haut du cou au milieu du visage.
const VISAGE := 0.13
## La tête suit le roi des yeux, mais le cou a ses limites.
const COU := deg_to_rad(55.0)
## Largeur que prend un voisin de table entre la caméra et celui qu'elle vise.
const EPAULES := 0.29
## La caméra avance un peu pendant qu'on parle, en mètres par seconde, et jusqu'où.
const AVANCE := Vector2(0.022, 0.13)

## Les autres sont dessinés : on les lit même dans l'ombre. Le roi, lui, est peint comme un vrai, et son visage s'y perd. Une
## petite lampe suit la caméra, un peu de côté, et n'éclaire que lui. Sa force dépend de la pièce (logis.gd).
const COUCHE_DU_ROI := 1 << 17
const LAMPE := Vector3(-0.62, 0.42, 0.0)

var camera: Camera3D
var lampe := 0.85
var _lampe: OmniLight3D
var _piece: Node3D
var _contour := PackedVector2Array()
var _plafond := 3.0
var _mailles: Array[TriangleMesh] = []
var _flammes: Array[Vector3] = []      # les bougies : elles bougent, elles ne sont pas dans les murs
var _visages := {}            # « qui, où » -> les bonnes places pour le filmer
var _larges := []
var _tour := {}               # « qui, où » -> la dernière place prise
var _depart := Vector3.ZERO
var _vers := Vector3.ZERO     # ce que l'on regarde
var _baisse := 0.0            # la vue descend quand les réponses montent
var _baisse_voulue := 0.0
var _age := 0.0
var _large := false
var _roulis := 0.0
var _roulis_voulu := 0.0
var _choc := 0.0
var _temps := 0.0


func preparer(piece: Node3D, objets: Array) -> void:
	_piece = piece
	var fiche: Dictionary = piece.get_meta("fiche")
	for p in fiche["contour"]:
		_contour.append(Vector2(p[0], p[1]))
	_plafond = float(fiche["hauteur"])
	for mi in [piece.get_node("Salle")] + objets:
		_mailles.append((mi as MeshInstance3D).mesh.generate_triangle_mesh())
	for f in fiche.get("flammes", []):
		_flammes.append(Vector3(f[0], f[1], f[2]))
	camera = Camera3D.new()
	camera.near = 0.06
	camera.far = 60.0
	add_child(camera)
	if piece.has_meta("roi"):
		for mi: MeshInstance3D in (piece.get_meta("roi") as Node3D).find_children("*", "MeshInstance3D", true, false):
			mi.layers |= COUCHE_DU_ROI
	_lampe = OmniLight3D.new()
	_lampe.light_cull_mask = COUCHE_DU_ROI
	_lampe.omni_range = 7.0
	_lampe.omni_attenuation = 0.35
	_lampe.light_specular = 0.3
	piece.add_child(_lampe)      # avec les autres lampes : ce qui dépend de la ville est caché pendant qu'on est dedans


## Du monde a changé de place : les vieux plans ne valent plus rien.
func oublier() -> void:
	_visages.clear()
	_larges.clear()


func reprendre() -> void:
	camera.current = true


## Le balancement du bateau, en degrés. Il se coupe avec les autres effets de trouble.
func roulis(degres: float) -> void:
	_roulis_voulu = degres


func secouer() -> void:
	_choc = 1.0


## Les réponses du roi prennent de la place : le visage remonte.
func descendre(oui: bool) -> void:
	_baisse_voulue = 1.0 if oui else 0.0


# --- Celui qui parle -----------------------------------------------------------------------------------

## `autres` : ceux qui pourraient passer devant.
func visage(qui: String, tete: Node3D, corps: Node3D, autres: Array) -> void:
	var cle := "%s %s" % [qui, corps.global_position.snappedf(0.1)]
	var milieu := _ou_est(tete) + Vector3(0, VISAGE, 0)
	if not _visages.has(cle):
		_visages[cle] = _chercher(milieu, corps, autres)
	var l: Array = _visages[cle]
	if l.is_empty():
		large()
		return
	_tour[cle] = (int(_tour.get(cle, -1)) + 1) % l.size()
	_large = false
	camera.fov = FOV_VISAGE
	_filmer(l[_tour[cle]], milieu)


## Où se trouve cette tête maintenant : quand on vient de s'asseoir, ce qui y est accroché n'a pas encore suivi.
func _ou_est(tete: Node3D) -> Vector3:
	var a := tete as BoneAttachment3D
	var sk := a.get_parent() as Skeleton3D if a else null
	return (sk.global_transform * sk.get_bone_global_pose(sk.find_bone(a.bone_name))).origin if sk else tete.global_position


func _filmer(d_ou: Vector3, vers: Vector3) -> void:
	_depart = d_ou
	_vers = vers
	_age = 0.0
	_baisse = _baisse_voulue
	camera.current = true
	_cadrer()


## Les meilleures places pour voir ce visage, deux ou trois, de côtés différents.
func _chercher(visage_: Vector3, corps: Node3D, autres: Array) -> Array:
	var face := -corps.global_basis.z
	var regard := Vector2(face.x, face.z).normalized()
	var roi: Node3D = _piece.get_meta("roi") if _piece.has_meta("roi") else null
	if roi and corps != roi:
		var d := roi.global_position - corps.global_position
		var angle := regard.angle_to(Vector2(d.x, d.z))
		regard = regard.rotated(clampf(angle, -COU, COU))
	var notes := []
	for i in COTES.size():
		var cote := regard.rotated(deg_to_rad(COTES[i]))
		for j in DISTANCES.size():
			for k in HAUTEURS.size():
				var p := visage_ + Vector3(cote.x, 0, cote.y) * float(DISTANCES[j]) + Vector3(0, HAUTEURS[k], 0)
				var gene := _gene(p, visage_, autres)
				if gene < 1.0:
					notes.append([i * 0.10 + j * 0.22 + k * 0.25 + gene * 1.2 + randf() * 0.15, p, signf(COTES[i])])
	notes.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var choisis := []
	for sens in [1.0, -1.0, 1.0]:
		for n in notes:
			if n[2] == sens and choisis.all(func(c: Vector3) -> bool: return c.distance_to(n[1]) > 0.45):
				choisis.append(n[1])
				break
	# Un côté bien plus mauvais que l'autre ne vaut pas la peine d'y aller.
	if choisis.size() < 2 and not notes.is_empty():
		choisis = [notes[0][1]]
	return choisis


## Ce qui empêche de bien voir : de 0 (rien) à 1 (on ne voit pas).
func _gene(p: Vector3, visage_: Vector3, autres: Array) -> float:
	if not _dedans(p) or not _degage(p):
		return 1.0
	var droite := (visage_ - p).cross(Vector3.UP).normalized() * 0.16
	for q in [p, p + droite, p - droite, p + Vector3(0, 0.10, 0), p - Vector3(0, 0.10, 0)]:
		if not _libre(q, visage_.lerp(q, 0.12)):
			return 1.0
	var gene := 0.0
	for f in _flammes:
		var ou := _piece.global_position + f
		var pres := Geometry3D.get_closest_points_between_segments(p, visage_, ou - Vector3(0, 0.22, 0), ou + Vector3(0, 0.12, 0))
		var d := pres[0].distance_to(pres[1]) / maxf(p.distance_to(pres[0]), 0.1)
		if d < 0.075:
			return 1.0
		gene = maxf(gene, clampf(1.0 - (d - 0.075) / 0.12, 0.0, 1.0) * 0.6)
	for a in autres:
		var pied: Vector3 = (a as Node3D).global_position
		var haut := pied + Vector3(0, 1.45 if pied.y - _piece.global_position.y < 0.3 else 0.3, 0)
		var pres := Geometry3D.get_closest_points_between_segments(p, visage_, pied, haut)
		var d := pres[0].distance_to(pres[1])
		if d < EPAULES or Geometry3D.get_closest_point_to_segment(p, pied, haut).distance_to(p) < 0.55:
			return 1.0
		gene = maxf(gene, clampf(1.0 - (d - EPAULES) / 0.35, 0.0, 1.0) * 0.8)
	return gene


func _dedans(p: Vector3) -> bool:
	var q := p - _piece.global_position
	return q.y > 0.25 and q.y < _plafond - 0.12 and Geometry2D.is_point_in_polygon(Vector2(q.x, q.z), _contour)


## De la place autour de l'objectif : sinon, un coin d'armoire mange l'image.
func _degage(p: Vector3) -> bool:
	for v in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.FORWARD, Vector3.BACK]:
		if not _libre(p - v * 0.02, p + v * 0.17):
			return false
	return true


func _libre(a: Vector3, b: Vector3) -> bool:
	var o := _piece.global_position
	for m in _mailles:
		if not m.intersect_segment(a - o, b - o).is_empty():
			return false
	return true


# --- La pièce -----------------------------------------------------------------------------------------------

## Un plan de toute la tablée ; chaque fois un autre, tant qu'il y en a.
func large() -> void:
	if _larges.is_empty():
		_larges = _chercher_large()
	if _larges.is_empty():
		return
	var l: Array = _larges.pop_front()
	_larges.append(l)
	_large = true
	camera.fov = _fov_large()
	_filmer(l[0], l[1])


func _fov_large() -> float:
	var ecran := camera.get_viewport().get_visible_rect().size
	return rad_to_deg(2.0 * atan(minf(tan(deg_to_rad(FOV_LARGE * 0.5)), LARGEUR * ecran.y / ecran.x)))


func _chercher_large() -> Array:
	var tetes: Array[Vector3] = []
	for n in _piece.find_children("Convive_*", "Node3D", true, false):
		if not n.is_queued_for_deletion():
			tetes.append((n as Node3D).global_position + Vector3(0, 1.1 if n.global_position.y - _piece.global_position.y < 0.3 else 0.2, 0))
	var roi: Node3D = _piece.get_meta("roi") if _piece.has_meta("roi") else null
	if roi:
		tetes.append(roi.global_position + Vector3(0, 1.2, 0))
	if tetes.is_empty():
		return []
	var centre := Vector3.ZERO
	for t in tetes:
		centre += t / tetes.size()
	var o := _piece.global_position
	var ecran := camera.get_viewport().get_visible_rect().size
	var haut := tan(deg_to_rad(_fov_large() * 0.5))
	var demi := Vector2(haut * ecran.x / ecran.y, haut)
	var notes := []
	for q in _tour_de_salle():
		for h in [minf(_plafond - 0.4, 2.35), 1.65]:
			var p := o + Vector3(q.x, h, q.y)
			if not _degage(p):
				continue
			var vise := centre - Vector3(0, 0.30 + 0.06 * p.distance_to(centre), 0)
			var repere := Transform3D(Basis.looking_at(vise - p), p).affine_inverse()
			var vus := 0.0
			for t in tetes:
				var v := repere * t
				if v.z > -0.8 or absf(v.x / v.z) > demi.x * 0.88 or v.y / -v.z > demi.y * 0.90 or v.y / -v.z < -demi.y * 0.30:
					continue
				vus += 1.0 if _libre(p, t) else 0.25
			# Personne au ras de l'objectif : on ne verrait que son chapeau.
			var au_ras := 0.0
			for t in tetes:
				au_ras = maxf(au_ras, 1.9 - Vector2(t.x - p.x, t.z - p.z).length())
			# Ni armoire ni étagère qui mange un quart de l'image.
			var mange := 0.0
			for coin in [Vector2(-0.75, 0.0), Vector2(0.75, 0.0), Vector2(-0.45, -0.4), Vector2(0.45, -0.4), Vector2(-0.6, 0.6), Vector2(0.6, 0.6)]:
				var vers := (repere.affine_inverse().basis * Vector3(coin.x * demi.x, coin.y * demi.y, -1.0)).normalized()
				if not _libre(p, p + vers * 1.25):
					mange += 0.35
			notes.append([-vus + p.distance_to(centre) * 0.10 + (0.25 if h < 2.0 else 0.0) + au_ras * 1.4 + mange, p, vise])
	notes.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var choisis := []
	for n in notes:
		if choisis.size() < 3 and n[0] < notes[0][0] + 1.3 and choisis.all(func(c: Array) -> bool: return (c[0] as Vector3).distance_to(n[1]) > 1.8):
			choisis.append([n[1], n[2]])
	return choisis


## Des points le long des murs, à une épaule du bord.
func _tour_de_salle() -> Array[Vector2]:
	var l: Array[Vector2] = []
	var milieu := Vector2.ZERO
	for p in _contour:
		milieu += p / _contour.size()
	for i in _contour.size():
		var a := _contour[i]
		var b := _contour[(i + 1) % _contour.size()]
		var n := maxi(int(a.distance_to(b) / 0.8), 1)
		for k in n:
			var q := a.lerp(b, (k + 0.5) / n)
			l.append(q.move_toward(milieu, 0.55))
	return l


# --- L'image -------------------------------------------------------------------------------------------------

func _exit_tree() -> void:
	if is_instance_valid(_lampe):
		_lampe.queue_free()


func _process(delta: float) -> void:
	if camera == null or not camera.current:
		return
	_temps += delta
	_age += delta
	_baisse = lerpf(_baisse, _baisse_voulue, 1.0 - exp(-7.0 * delta))
	_roulis = lerpf(_roulis, _roulis_voulu, 1.0 - exp(-1.2 * delta))
	_choc = maxf(_choc - delta * 1.6, 0.0)
	_cadrer()
	var teinte: Vector3 = _piece.get_meta("teinte_perso", Vector3.ONE)
	_lampe.light_color = Color(teinte.x, teinte.y, teinte.z)
	_lampe.light_energy = lampe


func _cadrer() -> void:
	var loin := _depart.distance_to(_vers)
	var p := _depart.move_toward(_vers, minf(_age * AVANCE.x, AVANCE.y) * (2.0 if _large else 1.0))
	# Le visage vise le tiers haut de l'image, un peu plus haut encore au-dessus des réponses.
	var bas := (0.0 if _large else 0.125) + (0.02 if _large else 0.075) * _baisse
	camera.look_at_from_position(p, _vers - Vector3(0, loin * bas, 0))
	_lampe.global_position = camera.global_transform * LAMPE
	if Qualite.option("effets"):
		camera.rotation.z += deg_to_rad(_roulis) * sin(_temps * 0.85) + 0.018 * _choc * sin(_temps * 24.0)
		camera.position.y += 0.02 * _choc * sin(_temps * 19.0)
