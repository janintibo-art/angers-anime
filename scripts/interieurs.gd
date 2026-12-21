extends Node3D
## Intérieurs visitables. Une porte dans la ville mène à une pièce construite à part,
## très haut au-dessus de la carte. Pendant la visite, tout ce qui ne se voit pas est
## caché : la ville entière, la vie des rues, le soleil et les halos. Un court écran de
## chargement couvre le passage, et la pièce n'est construite qu'à la première visite.

const Tas := preload("res://scripts/maillage.gd")
const ALTITUDE := 500.0

## Mis à vrai par le test automatique des murs, pour que les portes ne téléportent pas.
static var desactive := false

var principal: Node3D
var joueur: CharacterBody3D
var portes := {}
var pieces := {}
var dedans := ""
var retour := Vector3.ZERO
var occupe := false
var voile: ColorRect
var texte: Label
var mat: ShaderMaterial
var _brume := true
var _brume_volume := false


func preparer(p_principal: Node3D, p_joueur: CharacterBody3D, liste: Array) -> void:
	principal = p_principal
	joueur = p_joueur
	mat = ShaderMaterial.new()
	mat.shader = preload("res://shaders/toon.gdshader")
	mat.set_shader_parameter("distance_details", 220.0)
	mat.set_shader_parameter("lueur_bord", 0.05)
	mat.set_shader_parameter("niveau_sol", ALTITUDE)
	_creer_voile()
	for d in liste:
		portes[d["id"]] = d
		_porte_exterieure(d)


func _creer_voile() -> void:
	var couche := CanvasLayer.new()
	couche.layer = 50
	add_child(couche)
	voile = ColorRect.new()
	voile.color = Color(0.05, 0.04, 0.09, 0.0)
	voile.set_anchors_preset(Control.PRESET_FULL_RECT)
	voile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(voile)
	texte = Label.new()
	texte.set_anchors_preset(Control.PRESET_FULL_RECT)
	texte.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	texte.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	texte.add_theme_font_size_override("font_size", 30)
	texte.modulate.a = 0.0
	texte.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(texte)


## Porte visible dans la ville, avec sa zone d'entrée et son panneau.
func _porte_exterieure(d: Dictionary) -> void:
	var n := Vector3(d["nx"], 0, d["nz"]).normalized()
	var angle := atan2(-n.z, n.x)
	var base := Vector3(d["x"], 0, d["z"])
	var t := Tas.new()
	t.boite(base + Vector3(0, 1.7, 0) + n * 0.1, Vector3(0.36, 3.4, 2.5), Color(0.93, 0.89, 0.78), angle)
	t.boite(base + Vector3(0, 1.45, 0) + n * 0.24, Vector3(0.14, 2.9, 1.9), Color(0.42, 0.25, 0.16), angle)
	t.boite(base + Vector3(0, 1.45, 0) + n * 0.32, Vector3(0.04, 2.9, 0.06), Color(0.16, 0.12, 0.12), angle)
	t.boite(base + Vector3(0, 0.08, 0) + n * 0.7, Vector3(1.2, 0.16, 2.6), Color(0.80, 0.76, 0.68), angle)
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(false)
	mi.material_override = mat_exterieur()
	principal.ville.add_child(mi)
	var panneau := Label3D.new()
	panneau.text = "Entrer\n%s" % d["nom"]
	panneau.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	panneau.font_size = 56
	panneau.outline_size = 14
	panneau.pixel_size = 0.006
	panneau.modulate = Color(1.0, 0.95, 0.8)
	panneau.outline_modulate = Color(0.15, 0.1, 0.25)
	panneau.position = base + Vector3(0, 4.1, 0) + n * 0.5
	principal.ville.add_child(panneau)
	var zone := Area3D.new()
	zone.collision_layer = 0
	zone.collision_mask = 2
	var forme := CollisionShape3D.new()
	var boite := BoxShape3D.new()
	boite.size = Vector3(1.3, 2.6, 2.0)
	forme.shape = boite
	zone.add_child(forme)
	zone.position = base + Vector3(0, 1.3, 0) + n * 1.0
	zone.rotation.y = angle
	principal.ville.add_child(zone)
	zone.body_entered.connect(func(corps: Node3D) -> void:
		if corps == joueur:
			entrer(d["id"]))
	if d.has("haut"):
		panneau.text = "Monter\n%s" % d["nom"]
		_porte_du_haut(d)


## En haut de la muraille : l'édicule de l'escalier et sa zone « Descendre ».
func _porte_du_haut(d: Dictionary) -> void:
	var haut: Array = d["haut"]
	var p := Vector3(d["descente"][0], haut[1], d["descente"][1])
	var t := Tas.new()
	t.boite(p + Vector3(0, 0.06, 0), Vector3(1.5, 0.12, 1.5), Color(0.30, 0.24, 0.20))
	t.boite(p + Vector3(0, 0.14, 0), Vector3(1.1, 0.06, 1.1), Color(0.10, 0.09, 0.10))
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(false)
	mi.material_override = mat_exterieur()
	principal.ville.add_child(mi)
	var panneau := Label3D.new()
	panneau.text = "Descendre"
	panneau.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	panneau.font_size = 48
	panneau.outline_size = 12
	panneau.pixel_size = 0.006
	panneau.modulate = Color(1.0, 0.95, 0.8)
	panneau.outline_modulate = Color(0.15, 0.1, 0.25)
	panneau.position = p + Vector3(0, 2.4, 0)
	principal.ville.add_child(panneau)
	var zone := Area3D.new()
	zone.collision_layer = 0
	zone.collision_mask = 2
	var forme := CollisionShape3D.new()
	var boite := BoxShape3D.new()
	boite.size = Vector3(1.1, 2.4, 1.1)
	forme.shape = boite
	zone.add_child(forme)
	zone.position = p + Vector3(0, 1.2, 0)
	principal.ville.add_child(zone)
	zone.body_entered.connect(func(corps: Node3D) -> void:
		if corps == joueur:
			passage(d, false))


## Passage à l'air libre (escalier de la muraille) : même écran de chargement, la ville reste affichée.
func passage(d: Dictionary, monter: bool) -> void:
	if occupe or desactive or dedans != "":
		return
	occupe = true
	await _fondu(1.0, ("Montée : %s" if monter else "Descente : %s") % d["nom"])
	passage_direct(d, monter)
	await get_tree().create_timer(0.2).timeout
	await _fondu(0.0, "")
	occupe = false


func passage_direct(d: Dictionary, monter: bool) -> void:
	joueur.velocity = Vector3.ZERO
	if monter:
		joueur.global_position = Vector3(d["haut"][0], d["haut"][1] + 0.3, d["haut"][2])
	else:
		var n := Vector3(d["nx"], 0, d["nz"]).normalized()
		joueur.global_position = Vector3(d["x"], 0.3, d["z"]) + n * 3.2


func mat_exterieur() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/toon.gdshader")
	return m


func entrer(id: String) -> void:
	if occupe or desactive or dedans != "" or not portes.has(id):
		return
	if portes[id].has("haut"):
		passage(portes[id], true)
		return
	occupe = true
	await _fondu(1.0, "Chargement…\n%s" % portes[id]["nom"])
	entrer_direct(id)
	await get_tree().create_timer(0.3).timeout
	await _fondu(0.0, "")
	occupe = false


func sortir() -> void:
	if occupe or desactive or dedans == "":
		return
	occupe = true
	await _fondu(1.0, "Retour dans la ville…")
	sortir_direct(true)
	await get_tree().create_timer(0.2).timeout
	await _fondu(0.0, "")
	occupe = false


## Bascule immédiate vers l'intérieur (sans fondu) : cache la ville, montre la pièce.
func entrer_direct(id: String) -> void:
	var d: Dictionary = portes[id]
	if not pieces.has(id):
		var piece := _construire(id)
		piece.position = Vector3(d["x"], ALTITUDE, d["z"])
		add_child(piece)
		pieces[id] = piece
	var n := Vector3(d["nx"], 0, d["nz"]).normalized()
	retour = Vector3(d["x"], 0.3, d["z"]) + n * 3.2
	_montrer_ville(false)
	for cle in pieces:
		(pieces[cle] as Node3D).visible = cle == id
	dedans = id
	(principal.env as Environment).ambient_light_energy = (pieces[id] as Node3D).get_meta("clarte", 0.5)
	joueur.velocity = Vector3.ZERO
	joueur.global_position = (pieces[id] as Node3D).position + Vector3(3.0, 0.3, (pieces[id] as Node3D).get_meta("milieu", 4.0))


func sortir_direct(teleporter: bool) -> void:
	for cle in pieces:
		(pieces[cle] as Node3D).visible = false
	dedans = ""
	_montrer_ville(true)
	if teleporter:
		joueur.velocity = Vector3.ZERO
		joueur.global_position = retour


## Cache ou montre tout ce qui appartient à l'extérieur.
func _montrer_ville(oui: bool) -> void:
	principal.ville.visible = oui
	var vie := principal.get_node_or_null("Vie")
	if vie:
		vie.visible = oui
		vie.process_mode = Node.PROCESS_MODE_INHERIT if oui else Node.PROCESS_MODE_DISABLED
	principal.soleil.visible = oui
	var env: Environment = principal.env
	if oui:
		env.fog_enabled = _brume
		env.volumetric_fog_enabled = _brume_volume
		principal._appliquer_ambiance()
	else:
		_brume = env.fog_enabled
		_brume_volume = env.volumetric_fog_enabled
		env.fog_enabled = false
		env.volumetric_fog_enabled = false
		env.ambient_light_color = Color(0.92, 0.86, 0.78)
		env.ambient_light_energy = 0.62
		if principal.halos:
			principal.halos.visible = false


func _physics_process(_delta: float) -> void:
	# Si le joueur quitte la pièce autrement que par la porte (touches 1 à 9), la ville revient.
	if dedans != "" and not occupe and joueur.global_position.y < ALTITUDE - 60.0:
		sortir_direct(false)


func _fondu(cible: float, message: String) -> void:
	if message != "":
		texte.text = message
	var tw := create_tween().set_parallel(true)
	tw.tween_property(voile, "color:a", cible, 0.3)
	tw.tween_property(texte, "modulate:a", cible, 0.3)
	await tw.finished


# --- Construction des pièces ---------------------------------------------------

func _construire(id: String) -> Node3D:
	var piece := Node3D.new()
	piece.name = "Interieur_%s" % id
	var t := Tas.new()
	var lampes: Array[Vector3] = []
	var milieu := 4.0
	if id == "apocalypse":
		milieu = 4.0
		_galerie_apocalypse(t, lampes)
	elif id == "logis":
		milieu = 4.5
		_logis_royal(t, lampes)
	else:
		milieu = 5.5
		_chapelle(t, lampes)
	piece.set_meta("milieu", milieu)
	piece.set_meta("clarte", 0.30 if id == "apocalypse" else (0.42 if id == "logis" else 0.55))
	# Porte de sortie sur le mur du fond, derrière le point d'arrivée.
	t.boite(Vector3(0.12, 1.45, milieu), Vector3(0.14, 2.9, 1.9), Color(0.42, 0.25, 0.16))
	t.boite(Vector3(0.06, 1.6, milieu), Vector3(0.1, 3.3, 2.4), Color(0.93, 0.89, 0.78))
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(false)
	mi.material_override = mat
	piece.add_child(mi)
	var corps := StaticBody3D.new()
	corps.collision_layer = 1
	var forme := CollisionShape3D.new()
	var trimesh := ConcavePolygonShape3D.new()
	trimesh.backface_collision = true
	trimesh.set_faces(t.v)
	forme.shape = trimesh
	corps.add_child(forme)
	piece.add_child(corps)
	for p in lampes:
		var l := OmniLight3D.new()
		l.position = p
		l.omni_range = 17.0
		l.light_energy = 2.2
		l.omni_attenuation = 1.0
		l.light_color = Color(1.0, 0.86, 0.66)
		l.shadow_enabled = false
		piece.add_child(l)
	var panneau := Label3D.new()
	panneau.text = "Sortir"
	panneau.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	panneau.font_size = 48
	panneau.outline_size = 12
	panneau.pixel_size = 0.006
	panneau.position = Vector3(0.5, 3.5, milieu)
	piece.add_child(panneau)
	var zone := Area3D.new()
	zone.collision_layer = 0
	zone.collision_mask = 2
	var fz := CollisionShape3D.new()
	var bz := BoxShape3D.new()
	bz.size = Vector3(1.0, 2.6, 2.0)
	fz.shape = bz
	zone.add_child(fz)
	zone.position = Vector3(0.75, 1.3, milieu)
	piece.add_child(zone)
	zone.body_entered.connect(func(c: Node3D) -> void:
		if c == joueur:
			sortir())
	return piece


## Salle fermée : sol, plafond et murs tournés vers l'intérieur, à partir d'un contour.
func _salle(t: Tas, contour: PackedVector2Array, h: float, mur: Color, sol: Color, plafond: Color,
		style_mur := 0, graine := 0) -> void:
	var indices := Geometry2D.triangulate_polygon(contour)
	var u_sol := Vector2(128, 0)
	for i in range(0, indices.size(), 3):
		var a := contour[indices[i]]
		var b := contour[indices[i + 1]]
		var c2 := contour[indices[i + 2]]
		t.triangle(Vector3(a.x, 0, a.y), Vector3(b.x, 0, b.y), Vector3(c2.x, 0, c2.y), Vector3.UP, sol,
				Vector3.UP, Vector3.UP, Vector3.UP, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, u_sol)
		t.triangle(Vector3(a.x, h, a.y), Vector3(b.x, h, b.y), Vector3(c2.x, h, c2.y), Vector3.DOWN, plafond,
				Vector3.DOWN, Vector3.DOWN, Vector3.DOWN)
	var centre := Vector2.ZERO
	for p in contour:
		centre += p
	centre /= contour.size()
	var sens := 1.0 if Geometry2D.is_polygon_clockwise(contour) else -1.0
	var code := float(style_mur + 8192 * graine) if style_mur != 0 else 0.0
	for i in contour.size():
		var a := contour[i]
		var b := contour[(i + 1) % contour.size()]
		var d := b - a
		var longueur := d.length()
		var nn := Vector2(d.y, -d.x).normalized() * sens
		# Vérification simple : la normale doit regarder vers l'intérieur du contour.
		if not Geometry2D.is_point_in_polygon((a + b) * 0.5 + nn * 0.05, contour):
			nn = -nn
		var nrm := Vector3(nn.x, 0, nn.y)
		var ba := Vector3(a.x, 0, a.y)
		var bb := Vector3(b.x, 0, b.y)
		var ha := Vector3(a.x, h, a.y)
		var hb := Vector3(b.x, h, b.y)
		var u2 := Vector2(code, longueur)
		t.triangle(ba, bb, hb, nrm, mur, nrm, nrm, nrm, Vector2(0, h), Vector2(longueur, h), Vector2(longueur, h), u2)
		t.triangle(ba, hb, ha, nrm, mur, nrm, nrm, nrm, Vector2(0, h), Vector2(longueur, h), Vector2(0, h), u2)


## Bande de tenture (style 20 du shader) posée devant un mur, de p0 à p1.
func _tenture(t: Tas, p0: Vector3, p1: Vector3, nrm: Vector3, bas: float, haut: float, rang: int) -> void:
	var longueur := p0.distance_to(p1)
	var nb := maxf(roundf(longueur / 2.6), 1.0)
	var u2 := Vector2(float(20 + 8192 * rang), 0)
	var a := p0 + nrm * 0.06 + Vector3(0, bas, 0)
	var b := p1 + nrm * 0.06 + Vector3(0, bas, 0)
	var h3 := Vector3(0, haut - bas, 0)
	var blanc := Color(1, 1, 1)
	t.triangle(a, b, b + h3, nrm, blanc, nrm, nrm, nrm, Vector2(0, 0), Vector2(nb, 0), Vector2(nb, 1), u2)
	t.triangle(a, b + h3, a + h3, nrm, blanc, nrm, nrm, nrm, Vector2(0, 0), Vector2(nb, 1), Vector2(0, 1), u2)


## Galerie de l'Apocalypse : longue galerie en équerre, sombre, où la tenture
## court sur deux registres le long des murs extérieurs, derrière une lisse.
func _galerie_apocalypse(t: Tas, lampes: Array[Vector3]) -> void:
	var contour := PackedVector2Array([Vector2(0, 0), Vector2(70, 0), Vector2(70, 48), Vector2(62, 48), Vector2(62, 8), Vector2(0, 8)])
	_salle(t, contour, 6.5, Color(0.17, 0.18, 0.25), Color(0.30, 0.23, 0.19), Color(0.11, 0.12, 0.17))
	for rang in 2:
		var bas := 0.9 + rang * 2.35
		_tenture(t, Vector3(4, 0, 0), Vector3(69.2, 0, 0), Vector3(0, 0, 1), bas, bas + 2.15, rang)
		_tenture(t, Vector3(70, 0, 1.0), Vector3(70, 0, 46), Vector3(-1, 0, 0), bas, bas + 2.15, rang)
	var bois := Color(0.36, 0.26, 0.20)
	t.boite(Vector3(35.5, 0.85, 1.5), Vector3(63.0, 0.07, 0.07), bois)
	t.boite(Vector3(68.5, 0.85, 24.5), Vector3(0.07, 0.07, 43.0), bois)
	for k in 13:
		t.boite(Vector3(4.5 + k * 5.2, 0.42, 1.5), Vector3(0.07, 0.85, 0.07), bois)
	for k in 9:
		t.boite(Vector3(68.5, 0.42, 3.5 + k * 5.2), Vector3(0.07, 0.85, 0.07), bois)
	for k in 5:
		t.boite(Vector3(12.0 + k * 11.0, 0.24, 5.6), Vector3(2.4, 0.48, 0.6), Color(0.24, 0.20, 0.22))
	for k in 3:
		t.boite(Vector3(64.2, 0.24, 14.0 + k * 11.0), Vector3(0.6, 0.48, 2.4), Color(0.24, 0.20, 0.22))
	for k in 5:
		lampes.append(Vector3(8.0 + k * 13.5, 5.6, 4.0))
	for k in 3:
		lampes.append(Vector3(66.0, 5.6, 16.0 + k * 13.0))


## Chapelle : nef unique en pierre claire, baies à vitraux, bancs, autel sur son emmarchement.
func _chapelle(t: Tas, lampes: Array[Vector3]) -> void:
	var contour := PackedVector2Array([Vector2(0, 0), Vector2(24, 0), Vector2(24, 11), Vector2(0, 11)])
	_salle(t, contour, 12.5, Color(0.91, 0.88, 0.81), Color(0.85, 0.81, 0.74), Color(0.86, 0.83, 0.77), 4, 7)
	var poutre := Color(0.45, 0.33, 0.24)
	for k in 5:
		t.boite(Vector3(2.4 + k * 4.8, 12.2, 5.5), Vector3(0.35, 0.5, 11.0), poutre)
	t.boite(Vector3(12, 12.3, 5.5), Vector3(24.0, 0.3, 0.3), poutre)
	var pierre := Color(0.88, 0.85, 0.78)
	t.boite(Vector3(21.0, 0.12, 5.5), Vector3(5.0, 0.24, 7.0), pierre)
	t.boite(Vector3(21.8, 0.36, 5.5), Vector3(3.2, 0.24, 5.0), pierre)
	t.boite(Vector3(22.3, 1.0, 5.5), Vector3(1.1, 1.05, 2.6), Color(0.95, 0.93, 0.88))
	t.boite(Vector3(22.3, 1.56, 5.5), Vector3(1.3, 0.08, 2.9), Color(0.98, 0.97, 0.94))
	t.boite(Vector3(22.75, 2.3, 5.5), Vector3(0.08, 1.4, 0.12), Color(0.85, 0.70, 0.35))
	t.boite(Vector3(22.75, 2.6, 5.5), Vector3(0.08, 0.12, 0.7), Color(0.85, 0.70, 0.35))
	var bois := Color(0.50, 0.34, 0.22)
	for rang in 6:
		for cote in [2.9, 8.1]:
			var x := 6.0 + rang * 1.9
			t.boite(Vector3(x, 0.42, cote), Vector3(0.5, 0.08, 3.6), bois)
			t.boite(Vector3(x - 0.24, 0.7, cote), Vector3(0.07, 0.75, 3.6), bois)
			t.boite(Vector3(x, 0.2, cote - 1.7), Vector3(0.5, 0.4, 0.08), bois)
			t.boite(Vector3(x, 0.2, cote + 1.7), Vector3(0.5, 0.4, 0.08), bois)
	for k in 3:
		lampes.append(Vector3(4.5 + k * 7.5, 8.5, 5.5))


## Fenêtre vue de l'intérieur : cadre clair et vitre à croisée (style 12 du shader).
func _fenetre(t: Tas, centre: Vector3, nrm: Vector3, largeur: float, hauteur: float, graine: int) -> void:
	var le_long := nrm.cross(Vector3.UP).normalized()
	var q0 := centre + nrm * 0.05 - le_long * (largeur * 0.5) - Vector3(0, hauteur * 0.5, 0)
	var q1 := q0 + le_long * largeur
	var h3 := Vector3(0, hauteur, 0)
	var u2 := Vector2(float(12 + 8192 * graine), 0)
	var blanc := Color(0.95, 0.94, 0.92)
	t.triangle(q0, q1, q1 + h3, nrm, blanc, nrm, nrm, nrm, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), u2)
	t.triangle(q0, q1 + h3, q0 + h3, nrm, blanc, nrm, nrm, nrm, Vector2(0, 0), Vector2(1, 1), Vector2(0, 1), u2)
	t.boite(centre - Vector3(0, hauteur * 0.5 + 0.08, 0) + nrm * 0.12, Vector3(largeur + 0.3, 0.12, 0.3) if absf(nrm.z) > 0.5 else Vector3(0.3, 0.12, largeur + 0.3), Color(0.86, 0.82, 0.74))


## Logis royal : grande salle à cheminée monumentale et plafond à poutres,
## puis la chambre du roi derrière une cloison, avec son lit à baldaquin.
func _logis_royal(t: Tas, lampes: Array[Vector3]) -> void:
	var h := 5.6
	var contour := PackedVector2Array([Vector2(0, 0), Vector2(31, 0), Vector2(31, 9), Vector2(0, 9)])
	_salle(t, contour, h, Color(0.90, 0.86, 0.77), Color(0.74, 0.66, 0.56), Color(0.80, 0.74, 0.64))
	var pierre := Color(0.86, 0.82, 0.73)
	var bois := Color(0.42, 0.29, 0.20)
	var bois_fonce := Color(0.30, 0.20, 0.15)
	# Soubassement de pierre et poutres du plafond.
	t.boite(Vector3(15.5, 0.5, 0.06), Vector3(31, 1.0, 0.1), pierre.darkened(0.12))
	t.boite(Vector3(15.5, 0.5, 8.94), Vector3(31, 1.0, 0.1), pierre.darkened(0.12))
	for k in 11:
		t.boite(Vector3(1.4 + k * 2.8, h - 0.22, 4.5), Vector3(0.3, 0.44, 9.0), bois_fonce)
	t.boite(Vector3(15.5, h - 0.5, 2.6), Vector3(31, 0.3, 0.32), bois)
	t.boite(Vector3(15.5, h - 0.5, 6.4), Vector3(31, 0.3, 0.32), bois)
	# Fenêtres à croisée côté cour, tentures entre elles côté opposé.
	for k in 5:
		_fenetre(t, Vector3(3.5 + k * 4.2, 2.9, 0), Vector3(0, 0, 1), 1.5, 2.6, k)
	for k in 2:
		_fenetre(t, Vector3(24.5 + k * 3.6, 2.9, 0), Vector3(0, 0, 1), 1.3, 2.4, k + 7)
	_tenture(t, Vector3(15.0, 0, 9), Vector3(4.6, 0, 9), Vector3(0, 0, -1), 1.3, 3.9, 0)
	# Cheminée monumentale au milieu du grand mur.
	var cx := 17.5
	t.boite(Vector3(cx - 1.5, 1.0, 8.55), Vector3(0.5, 2.0, 0.9), pierre)
	t.boite(Vector3(cx + 1.5, 1.0, 8.55), Vector3(0.5, 2.0, 0.9), pierre)
	t.boite(Vector3(cx, 2.2, 8.5), Vector3(3.9, 0.45, 1.0), pierre.lightened(0.08))
	t.boite(Vector3(cx, 3.3, 8.6), Vector3(3.2, 1.8, 0.8), pierre)
	t.boite(Vector3(cx, 4.8, 8.7), Vector3(2.6, 1.6, 0.6), pierre.darkened(0.05))
	t.boite(Vector3(cx, 1.0, 8.9), Vector3(2.5, 2.0, 0.12), Color(0.10, 0.08, 0.08))
	t.boite(Vector3(cx, 0.22, 8.55), Vector3(1.5, 0.22, 0.4), Color(0.25, 0.16, 0.12))
	t.boite(Vector3(cx - 0.2, 0.5, 8.6), Vector3(0.5, 0.4, 0.2), Color(1.0, 0.62, 0.20))
	t.boite(Vector3(cx + 0.3, 0.45, 8.6), Vector3(0.35, 0.3, 0.2), Color(1.0, 0.82, 0.30))
	t.boite(Vector3(cx, 3.4, 8.17), Vector3(1.0, 1.1, 0.06), Color(0.20, 0.28, 0.55))
	t.boite(Vector3(cx, 3.4, 8.13), Vector3(0.5, 0.6, 0.04), Color(0.90, 0.78, 0.35))
	# Grande table, bancs et siège d'honneur.
	t.boite(Vector3(10.5, 0.85, 4.5), Vector3(6.5, 0.12, 1.3), bois)
	for x in [8.0, 13.0]:
		t.boite(Vector3(x, 0.4, 4.5), Vector3(0.25, 0.8, 1.0), bois_fonce)
	for z in [3.3, 5.7]:
		t.boite(Vector3(10.5, 0.45, z), Vector3(6.0, 0.1, 0.4), bois)
		for x in [8.0, 13.0]:
			t.boite(Vector3(x, 0.2, z), Vector3(0.12, 0.4, 0.36), bois_fonce)
	t.boite(Vector3(14.6, 0.5, 4.5), Vector3(0.7, 0.14, 0.8), bois)
	t.boite(Vector3(14.95, 1.2, 4.5), Vector3(0.1, 1.5, 0.8), Color(0.55, 0.16, 0.16))
	for k in 3:
		t.boite(Vector3(8.5 + k * 2.0, 0.97, 4.5), Vector3(0.3, 0.1, 0.3), Color(0.82, 0.72, 0.40))
	# Coffres le long du mur.
	for k in 2:
		t.boite(Vector3(4.0 + k * 20.0 * 0.0 + k * 2.4, 0.35, 8.4), Vector3(1.5, 0.7, 0.7), bois_fonce)
		t.boite(Vector3(4.0 + k * 2.4, 0.72, 8.4), Vector3(1.56, 0.06, 0.76), Color(0.60, 0.50, 0.28))
	# Cloison de la chambre, avec son passage.
	t.boite(Vector3(22.0, h * 0.5, 1.6), Vector3(0.35, h, 3.2), pierre)
	t.boite(Vector3(22.0, h * 0.5, 7.2), Vector3(0.35, h, 3.6), pierre)
	t.boite(Vector3(22.0, h - 1.3, 4.3), Vector3(0.35, 2.6, 2.2), pierre)
	# Chambre : lit à baldaquin, tenture, coffre et prie-Dieu.
	t.boite(Vector3(28.6, 0.45, 5.5), Vector3(2.4, 0.5, 1.9), bois_fonce)
	t.boite(Vector3(28.6, 0.78, 5.5), Vector3(2.3, 0.2, 1.8), Color(0.93, 0.90, 0.82))
	t.boite(Vector3(29.5, 0.95, 5.5), Vector3(0.5, 0.16, 1.4), Color(0.98, 0.97, 0.94))
	t.boite(Vector3(27.9, 0.9, 5.5), Vector3(1.3, 0.06, 1.84), Color(0.62, 0.16, 0.18))
	for x in [27.45, 29.75]:
		for z in [4.6, 6.4]:
			t.boite(Vector3(x, 1.4, z), Vector3(0.1, 2.8, 0.1), bois_fonce)
	t.boite(Vector3(28.6, 2.85, 5.5), Vector3(2.5, 0.12, 2.0), Color(0.62, 0.16, 0.18))
	t.boite(Vector3(28.6, 2.6, 4.55), Vector3(2.5, 0.4, 0.05), Color(0.72, 0.22, 0.22))
	t.boite(Vector3(28.6, 2.6, 6.45), Vector3(2.5, 0.4, 0.05), Color(0.72, 0.22, 0.22))
	t.boite(Vector3(29.85, 1.8, 5.5), Vector3(0.05, 2.0, 1.9), Color(0.62, 0.16, 0.18))
	_tenture(t, Vector3(29.8, 0, 9), Vector3(24.6, 0, 9), Vector3(0, 0, -1), 1.2, 3.8, 1)
	t.boite(Vector3(24.0, 0.35, 8.3), Vector3(1.4, 0.7, 0.7), bois_fonce)
	t.boite(Vector3(30.3, 0.4, 1.5), Vector3(0.6, 0.8, 0.7), bois)
	t.boite(Vector3(30.5, 1.1, 1.5), Vector3(0.12, 0.6, 0.7), bois)
	lampes.append(Vector3(5.5, 4.2, 4.5))
	lampes.append(Vector3(12.5, 4.2, 4.5))
	lampes.append(Vector3(17.5, 1.6, 7.2))
	lampes.append(Vector3(27.0, 4.0, 4.0))
