extends Node3D
## La vie dans la ville : tram sur ses vraies lignes, voitures dans les rues,
## passants sur les trottoirs et places, pigeons qui tournent au-dessus des lieux.
## Le tram, les voitures et les passants sont solides (le joueur ne les traverse pas).
## Le nombre de chacun dépend du niveau de qualité.

const Tas := preload("res://scripts/maillage.gd")
const Perso := preload("res://scripts/personnage.gd")
const Modeles := preload("res://scripts/modeles.gd")
const SHADER_TOON := preload("res://shaders/toon.gdshader")
const SHADER_CONTOUR := preload("res://shaders/contour.gdshader")

## Temps passé par le tram à chaque arrêt, portes ouvertes (secondes).
const DUREE_ARRET := 9.0

var reglages: Dictionary
var mat: ShaderMaterial
var alea := RandomNumberGenerator.new()
var mobiles: Array = []
var oiseaux: Array = []


class Chemin:
	var points: PackedVector3Array
	var cumul: PackedFloat32Array
	var longueur := 0.0

	func _init(plat: Array) -> void:
		for i in range(0, plat.size(), 2):
			points.append(Vector3(plat[i], 0, plat[i + 1]))
		cumul.append(0.0)
		for i in range(1, points.size()):
			longueur += points[i].distance_to(points[i - 1])
			cumul.append(longueur)

	## Position et direction à la distance d (0..longueur).
	func a(d: float) -> Array:
		d = clampf(d, 0.0, longueur)
		var i := cumul.bsearch(d)
		i = clampi(i, 1, points.size() - 1)
		var seg := cumul[i] - cumul[i - 1]
		var t := (d - cumul[i - 1]) / seg if seg > 0.0 else 0.0
		var p := points[i - 1].lerp(points[i], t)
		var dir := (points[i] - points[i - 1]).normalized()
		return [p, dir]


class Mobile:
	## "tram", "voiture" ou "passant" : la sorte décide du mouvement, pas les pièces du modèle.
	var sorte := ""
	var noeud: Node3D
	var corps: AnimatableBody3D
	var chemin: Chemin
	var d := 0.0
	var sens := 1.0
	var vitesse := 1.0
	var decalage := 0.0
	var pause := 0.0
	var wagons: Array = []
	var jambes: Array = []
	var modele: Node3D = null
	var fiche := ""      # nom du modèle d'un passant
	var geste := ""      # geste tenu par un passant tant que dure sa pause (« assomme », « telephone »…)
	var rame_blender := false
	## Arrêts du tram : distances le long de la ligne où la rame marque une pause.
	var arrets: PackedFloat32Array = []
	var phase := 0.0


func _init(p_reglages: Dictionary) -> void:
	reglages = p_reglages
	name = "Vie"
	alea.seed = 49000
	var contour := ShaderMaterial.new()
	contour.shader = SHADER_CONTOUR
	contour.set_shader_parameter("epaisseur_min", 0.012)
	mat = ShaderMaterial.new()
	mat.shader = SHADER_TOON
	mat.next_pass = contour


static func c(hex: int) -> Color:
	return Tas.couleur(hex)


func peupler(lignes: Dictionary, reperes: Array) -> void:
	var trams := _chemins(lignes.get("tram", []), 80.0)
	var routes := _chemins(lignes.get("route", []), 80.0)
	var pietons := _chemins(lignes.get("pieton", []), 40.0)
	trams.sort_custom(func(x, y): return x.longueur > y.longueur)
	for i in mini(int(reglages.get("trams", 2)), trams.size()):
		_tram(trams[i], i)
	if not routes.is_empty():
		for i in int(reglages.get("voitures", 10)):
			_voiture(routes[alea.randi() % routes.size()])
	if not pietons.is_empty():
		for i in int(reglages.get("passants", 30)):
			_passant(pietons[alea.randi() % pietons.size()])
	var lieux := []
	for r in reperes:
		if String(r[0]).begins_with("Château") or String(r[0]).begins_with("Cathédrale") or String(r[0]).begins_with("Place") or String(r[0]).begins_with("Grand"):
			lieux.append(Vector3(r[1], 0, r[2]))
	if lieux.is_empty():
		lieux.append(Vector3.ZERO)
	for i in int(reglages.get("oiseaux", 2)):
		_volee(lieux[i % lieux.size()], 8)


func _chemins(liste: Array, minimum: float) -> Array:
	var res := []
	for plat in liste:
		var ch := Chemin.new(plat)
		if ch.longueur >= minimum:
			res.append(ch)
	return res


func _instance(mesh: Mesh, parent: Node3D) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.visibility_range_end = reglages.get("distance_vie", 300.0)
	parent.add_child(mi)
	return mi


func _corps(forme: Shape3D, hauteur: float) -> AnimatableBody3D:
	var b := AnimatableBody3D.new()
	b.collision_layer = 1
	b.collision_mask = 0
	b.sync_to_physics = false
	var cs := CollisionShape3D.new()
	cs.shape = forme
	cs.position.y = hauteur
	b.add_child(cs)
	add_child(b)
	return b


# --- Tram ------------------------------------------------------------------

func _tram(chemin: Chemin, i: int) -> void:
	var m := Mobile.new()
	m.sorte = "tram"
	m.chemin = chemin
	m.vitesse = 9.0
	m.d = chemin.longueur * (0.3 + 0.4 * i)
	m.sens = 1.0 if i % 2 == 0 else -1.0
	# Un arrêt tous les 300 m environ, entre les deux terminus.
	var nb := maxi(1, roundi(chemin.longueur / 300.0))
	for k in range(1, nb):
		m.arrets.append(chemin.longueur * k / nb)
	var t := Tas.new()
	var blanc := c(0xF4F4F2)
	var couleur_ligne := c(0x3FA7A0) if i % 2 == 0 else c(0xE0567A)
	t.boite(Vector3(0, 1.75, 0), Vector3(2.4, 2.9, 10.0), blanc)
	t.boite(Vector3(0, 2.15, 0), Vector3(2.44, 1.0, 9.4), c(0x2C3E58))
	t.boite(Vector3(0, 0.75, 0), Vector3(2.44, 0.35, 10.04), couleur_ligne)
	t.boite(Vector3(0, 3.3, 0), Vector3(1.6, 0.25, 6.0), c(0xB9BEC8))
	t.boite(Vector3(0, 3.65, 0), Vector3(0.1, 0.5, 1.4), c(0x50545C))
	var mesh := t.maillage(true)
	var teinte_ligne := {Modeles.MAGENTA: couleur_ligne}
	var mesh_tete: ArrayMesh = Modeles.maillage("tram_tete", teinte_ligne)
	var mesh_milieu: ArrayMesh = Modeles.maillage("tram_milieu", teinte_ligne)
	var forme := BoxShape3D.new()
	forme.size = Vector3(2.4, 3.2, 10.0)
	for k in 3:
		var w := Node3D.new()
		add_child(w)
		var retourne := false
		if mesh_tete and mesh_milieu:
			# Deux motrices à nez arrondi encadrent la rame du milieu ; la seconde est retournée.
			var mi_w := _instance(mesh_milieu if k == 1 else mesh_tete, w)
			mi_w.position.y = -0.15
			retourne = k == 2
			m.rame_blender = true
		else:
			_instance(mesh, w)
		var corps := _corps(forme, 1.7)
		m.wagons.append([w, corps, retourne])
	mobiles.append(m)


func _bouger_tram(m: Mobile, delta: float) -> void:
	if m.pause > 0.0:
		m.pause -= delta
	else:
		var avant := m.d
		m.d += m.sens * m.vitesse * delta
		for a in m.arrets:
			# La rame s'arrête pile sur l'arrêt qu'elle vient de franchir.
			if (m.sens > 0.0 and avant < a and m.d >= a) or (m.sens < 0.0 and avant > a and m.d <= a):
				m.d = a
				m.pause = DUREE_ARRET
		if m.d > m.chemin.longueur - 16.0 or m.d < 16.0:
			m.d = clampf(m.d, 16.0, m.chemin.longueur - 16.0)
			m.sens = -m.sens
			m.pause = DUREE_ARRET
	for k in m.wagons.size():
		var dk := m.d - m.sens * k * 10.4
		var r: Array = m.chemin.a(dk)
		var p: Vector3 = r[0]
		var dir: Vector3 = r[1]
		var t := Transform3D(Basis.looking_at(dir, Vector3.UP), p + Vector3(0, 0.15, 0))
		if m.rame_blender:
			var vers: Vector3 = dir * m.sens * (-1.0 if m.wagons[k][2] else 1.0)
			(m.wagons[k][0] as Node3D).global_transform = Transform3D(Basis.looking_at(vers, Vector3.UP), p + Vector3(0, 0.15, 0))
			(m.wagons[k][1] as AnimatableBody3D).global_transform = t
			continue
		(m.wagons[k][0] as Node3D).global_transform = t
		(m.wagons[k][1] as AnimatableBody3D).global_transform = t


# --- Voitures --------------------------------------------------------------

func _voiture(chemin: Chemin) -> void:
	var m := Mobile.new()
	m.sorte = "voiture"
	m.chemin = chemin
	m.vitesse = alea.randf_range(6.5, 9.5)
	m.d = alea.randf_range(5.0, chemin.longueur - 5.0)
	m.sens = 1.0 if alea.randf() < 0.5 else -1.0
	m.decalage = 1.7
	var couleurs := [0xF4F4F2, 0xC9CED6, 0x6E7480, 0x3A3D48, 0x2F4A78, 0xB8443E, 0xE8E0CC, 0x9FB7CC, 0x3F6B58, 0xD9A441]
	var t := Tas.new()
	var carrosserie := c(couleurs[alea.randi() % couleurs.size()])
	var vitre := c(0x2B3A52)
	var noir := c(0x1E1F26)
	t.boite(Vector3(0, 0.30, 0), Vector3(1.66, 0.22, 3.9), noir)
	t.boite(Vector3(0, 0.66, 0), Vector3(1.74, 0.52, 4.05), carrosserie)
	t.boite(Vector3(0, 0.95, -1.35), Vector3(1.6, 0.1, 1.2), carrosserie)
	t.boite(Vector3(0, 1.17, 0.25), Vector3(1.5, 0.5, 2.15), vitre)
	t.boite(Vector3(0, 1.44, 0.25), Vector3(1.46, 0.07, 1.95), carrosserie)
	for z in [-0.8, 0.3, 1.3]:
		t.boite(Vector3(0, 1.17, z), Vector3(1.54, 0.5, 0.09), carrosserie)
	for x in [-0.55, 0.55]:
		t.boite(Vector3(x, 0.74, -2.04), Vector3(0.36, 0.14, 0.05), c(0xFFF8DC))
		t.boite(Vector3(x * 1.1, 0.76, 2.04), Vector3(0.3, 0.14, 0.05), c(0xC8302C))
	t.boite(Vector3(0, 0.46, -2.05), Vector3(1.7, 0.16, 0.08), noir)
	t.boite(Vector3(0, 0.46, 2.05), Vector3(1.7, 0.16, 0.08), noir)
	for x in [-0.78, 0.78]:
		for z in [-1.3, 1.3]:
			t.boule(Vector3(x, 0.33, z), Vector3(0.13, 0.34, 0.34), noir, 10, 5)
			t.boule(Vector3(x + 0.05 * signf(x), 0.33, z), Vector3(0.1, 0.18, 0.18), c(0xB8BCC6), 8, 4)
	m.noeud = Node3D.new()
	add_child(m.noeud)
	var genre: String = ["voiture_citadine", "voiture_berline", "voiture_citadine", "voiture_utilitaire", "voiture_berline"][alea.randi() % 5]
	var mesh_blender: ArrayMesh = Modeles.maillage(genre, {Modeles.BLANC: carrosserie})
	_instance(mesh_blender if mesh_blender else t.maillage(true), m.noeud)
	var forme := BoxShape3D.new()
	forme.size = Vector3(1.8, 1.4, 4.2)
	m.corps = _corps(forme, 0.7)
	mobiles.append(m)


func _bouger_voiture(m: Mobile, delta: float) -> void:
	m.d += m.sens * m.vitesse * delta
	if m.d > m.chemin.longueur - 3.0 or m.d < 3.0:
		m.d = clampf(m.d, 3.0, m.chemin.longueur - 3.0)
		m.sens = -m.sens
	var r: Array = m.chemin.a(m.d)
	var dir: Vector3 = r[1] * m.sens
	var droite := dir.cross(Vector3.UP)
	var p: Vector3 = r[0] + droite * m.decalage + Vector3(0, 0.12, 0)
	var t := Transform3D(Basis.looking_at(dir, Vector3.UP), p)
	m.noeud.global_transform = m.noeud.global_transform.interpolate_with(t, minf(1.0, delta * 8.0))
	m.corps.global_transform = m.noeud.global_transform


# --- Passants --------------------------------------------------------------

func _passant(chemin: Chemin) -> void:
	var m := Mobile.new()
	m.sorte = "passant"
	m.chemin = chemin
	m.vitesse = alea.randf_range(1.0, 1.6)
	m.d = alea.randf_range(0.0, chemin.longueur)
	m.sens = 1.0 if alea.randf() < 0.5 else -1.0
	m.decalage = alea.randf_range(-1.0, 1.0)
	m.phase = alea.randf() * TAU
	var hauts := [0xE45B5B, 0x5B8FE4, 0xF2F2F2, 0xF2C94C, 0x4FB389, 0xF29BC0, 0x9B7BD8, 0xF08A4B]
	var bas := [0x2D3550, 0x4A4E58, 0x6B4F3A, 0x26303F, 0xD9CDB5]
	var cheveux := [0x2A1E2E, 0x5A3A2A, 0xD8B35A, 0x8A3B2E, 0x3A4E9A, 0xE7A0C0]
	var peaux := [0xFFE0C8, 0xF2C9A5, 0xC99773, 0x8E5E3E]
	var echelle := alea.randf_range(0.88, 1.06)
	var nom_modele := "passant_%d" % (alea.randi() % 8)
	if bool(reglages.get("passants_modeles", true)) and Perso.existe(nom_modele):
		m.noeud = Node3D.new()
		m.noeud.scale = Vector3.ONE * echelle
		add_child(m.noeud)
		m.modele = Perso.creer(nom_modele, bool(reglages.get("contours_passants", true)))
		m.noeud.add_child(m.modele)
		m.fiche = nom_modele
		var anim_p := m.modele.get_meta("anim", null) as AnimationPlayer
		if anim_p:
			anim_p.seek(alea.randf(), true)
		var forme_m := CapsuleShape3D.new()
		forme_m.radius = 0.28
		forme_m.height = 1.7
		m.corps = _corps(forme_m, 0.85)
		mobiles.append(m)
		return
	var t := Tas.new()
	var peau := c(peaux[alea.randi() % peaux.size()])
	t.boule(Vector3(0, 0.95, 0), Vector3(0.26, 0.42, 0.2), c(hauts[alea.randi() % hauts.size()]), 10, 6)
	t.boule(Vector3(0, 1.5, 0), Vector3(0.21, 0.23, 0.21), peau, 10, 7)
	t.boule(Vector3(0, 1.58, 0.03), Vector3(0.235, 0.2, 0.235), c(cheveux[alea.randi() % cheveux.size()]), 10, 6)
	t.boule(Vector3(0.075, 1.5, -0.19), Vector3(0.04, 0.06, 0.02), c(0x1C1A2A), 6, 4)
	t.boule(Vector3(-0.075, 1.5, -0.19), Vector3(0.04, 0.06, 0.02), c(0x1C1A2A), 6, 4)
	var corps_mesh := t.maillage(true)
	var jambe := Tas.new()
	var couleur_bas := c(bas[alea.randi() % bas.size()])
	jambe.boite(Vector3(0, -0.3, 0), Vector3(0.13, 0.6, 0.14), couleur_bas)
	jambe.boite(Vector3(0, -0.62, -0.04), Vector3(0.13, 0.08, 0.22), c(0x2A2A30))
	var jambe_mesh := jambe.maillage(true)
	m.noeud = Node3D.new()
	m.noeud.scale = Vector3.ONE * echelle
	add_child(m.noeud)
	_instance(corps_mesh, m.noeud)
	for x in [-0.09, 0.09]:
		var pivot := Node3D.new()
		pivot.position = Vector3(x, 0.66, 0)
		m.noeud.add_child(pivot)
		_instance(jambe_mesh, pivot)
		m.jambes.append(pivot)
	var forme := CapsuleShape3D.new()
	forme.radius = 0.28
	forme.height = 1.7
	m.corps = _corps(forme, 0.85)
	mobiles.append(m)


func _bouger_passant(m: Mobile, delta: float) -> void:
	if m.pause > 0.0:
		m.pause -= delta
		for j in m.jambes:
			j.rotation.x = 0.0
		if m.modele and m.geste != "":
			Perso.tenir(m.modele, m.geste)
		elif m.modele:
			Perso.animer(m.modele, 0.0)
		return
	m.geste = ""
	m.d += m.sens * m.vitesse * delta
	if m.d > m.chemin.longueur - 0.5 or m.d < 0.5:
		m.d = clampf(m.d, 0.5, m.chemin.longueur - 0.5)
		m.sens = -m.sens
		m.pause = alea.randf_range(1.0, 5.0)
	m.phase += delta * m.vitesse * 5.5
	var r: Array = m.chemin.a(m.d)
	var dir: Vector3 = r[1] * m.sens
	var droite := dir.cross(Vector3.UP)
	var p: Vector3 = r[0] + droite * m.decalage + Vector3(0, 0.16 + absf(sin(m.phase)) * 0.04, 0)
	if m.modele:
		p.y = r[0].y + 0.16
		Perso.animer(m.modele, m.vitesse, 99.0, 1.25)
	var t := Transform3D(Basis.looking_at(dir, Vector3.UP).scaled(m.noeud.scale), p)
	m.noeud.global_transform = t
	if m.modele:
		m.corps.global_position = p
		return
	m.jambes[0].rotation.x = sin(m.phase) * 0.5
	m.jambes[1].rotation.x = -sin(m.phase) * 0.5
	m.corps.global_position = p


# --- Pigeons ---------------------------------------------------------------

func _volee(centre: Vector3, nombre: int) -> void:
	var corps := Tas.new()
	corps.boule(Vector3.ZERO, Vector3(0.12, 0.1, 0.22), c(0x9EA3B5), 6, 4)
	corps.boule(Vector3(0, 0.05, -0.2), Vector3(0.07, 0.07, 0.07), c(0x7C8194), 6, 4)
	var aile := Tas.new()
	aile.boite(Vector3(0.22, 0, 0), Vector3(0.42, 0.02, 0.18), c(0xB8BCCB))
	var m_corps := corps.maillage(true)
	var m_aile := aile.maillage(true)
	for i in nombre:
		var oiseau := Node3D.new()
		add_child(oiseau)
		_instance(m_corps, oiseau)
		var ailes := []
		for s in [-1.0, 1.0]:
			var pivot := Node3D.new()
			pivot.scale.x = s
			oiseau.add_child(pivot)
			_instance(m_aile, pivot)
			ailes.append(pivot)
		oiseaux.append({
			"noeud": oiseau, "ailes": ailes, "centre": centre,
			"rayon": alea.randf_range(18.0, 34.0), "hauteur": alea.randf_range(16.0, 30.0),
			"angle": alea.randf() * TAU, "vitesse": alea.randf_range(0.35, 0.55), "phase": alea.randf() * TAU,
		})


func _bouger_oiseaux(delta: float) -> void:
	for o in oiseaux:
		o.angle += o.vitesse * delta
		o.phase += delta * 14.0
		var c3: Vector3 = o.centre
		var p := c3 + Vector3(cos(o.angle) * o.rayon, o.hauteur + sin(o.angle * 2.0) * 2.0, sin(o.angle) * o.rayon)
		var dir := Vector3(-sin(o.angle), 0, cos(o.angle))
		var n: Node3D = o.noeud
		n.global_transform = Transform3D(Basis.looking_at(dir, Vector3.UP), p)
		var battement := sin(o.phase) * 0.7
		o.ailes[0].rotation.z = battement
		o.ailes[1].rotation.z = battement


func _physics_process(delta: float) -> void:
	for m in mobiles:
		# Les passants modelés dans Blender n'ont pas de jambes séparées : avant la v28, ils
		# étaient pris pour des voitures (ni animation de marche, ni pauses).
		match m.sorte:
			"tram":
				_bouger_tram(m, delta)
			"passant":
				_bouger_passant(m, delta)
			_:
				_bouger_voiture(m, delta)


func _process(delta: float) -> void:
	_bouger_oiseaux(delta)
