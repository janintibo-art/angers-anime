extends Node3D
## Intérieurs visitables. Une porte dans la ville mène à une pièce construite à part,
## très haut au-dessus de la carte. Pendant la visite, tout ce qui ne se voit pas est
## caché : la ville entière, la vie des rues, le soleil et les halos. Un court écran de
## chargement couvre le passage, et la pièce n'est construite qu'à la première visite.

const Tas := preload("res://scripts/maillage.gd")
const Echoppes := preload("res://scripts/echoppes.gd")
const Relief := preload("res://scripts/relief.gd")
const Devantures := preload("res://scripts/devantures.gd")
const ALTITUDE := 500.0
## Les portes du château, sous un arc de tuffeau (devantures.gd).
const EN_PIERRE := ["chapelle", "logis", "apocalypse", "ronde"]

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
	mat.set_shader_parameter("matiere", 1.0)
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
	var base := Vector3(d["x"], Relief.hauteur(d["x"] + n.x * 0.7, d["z"] + n.z * 0.7), d["z"])
	var type := String(d.get("type", ""))
	var boutique := Devantures.METIERS.has(type)
	var t := Tas.new()
	if boutique or type == "guet" or EN_PIERRE.has(d["id"]):
		Devantures.batir(principal.ville, d, base, Vector2(n.x, n.z))
	else:
		t.boite(base + Vector3(0, 1.7, 0) + n * 0.1, Vector3(0.36, 3.4, 2.5), Color(0.93, 0.89, 0.78), angle)
		t.boite(base + Vector3(0, 1.45, 0) + n * 0.24, Vector3(0.14, 2.9, 1.9), Color(0.42, 0.25, 0.16), angle)
		t.boite(base + Vector3(0, 1.45, 0) + n * 0.32, Vector3(0.04, 2.9, 0.06), Color(0.16, 0.12, 0.12), angle)
		if not d.has("grand"):
			t.boite(base + Vector3(0, -0.12, 0) + n * 0.7, Vector3(1.2, 0.36, 2.6), Color(0.80, 0.76, 0.68), angle)
	if d.has("grand"):
		# Grand portail : les deux vantaux. La pierre sculptée tout autour est dans monuments.gd.
		var le_long := Vector3(-n.z, 0, n.x)
		for cote in [-1.0, 1.0]:
			t.boite(base + le_long * (cote * 1.42) + Vector3(0, 2.2, 0) + n * 0.26, Vector3(0.16, 4.4, 2.6), Color(0.42, 0.25, 0.16), angle)
			for y in [0.7, 2.2, 3.7]:
				t.boite(base + le_long * (cote * 1.42) + Vector3(0, y, 0) + n * 0.36, Vector3(0.05, 0.14, 2.4), Color(0.16, 0.12, 0.12), angle)
	if not t.vide():
		var mi := MeshInstance3D.new()
		mi.mesh = t.maillage(false)
		mi.material_override = mat_exterieur()
		principal.ville.add_child(mi)
	var panneau := Label3D.new()
	# Le nom d'une boutique est déjà sur sa devanture.
	panneau.text = "Entrer" if boutique or type == "guet" else "Entrer\n%s" % d["nom"]
	panneau.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	panneau.font_size = 40
	panneau.outline_size = 10
	panneau.pixel_size = 0.006
	panneau.modulate.a = 0.85
	panneau.visibility_range_end = 45.0
	panneau.visibility_range_end_margin = 10.0
	panneau.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	panneau.modulate = Color(1.0, 0.95, 0.8, 0.85)
	panneau.outline_modulate = Color(0.15, 0.1, 0.25)
	panneau.position = base + Vector3(0, 4.1, 0) + n * (1.4 if d.has("grand") else 0.5)
	principal.ville.add_child(panneau)
	if type == "guet":
		_facade_du_guet(base, n, angle)
		panneau.position.y = 4.85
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
		if corps == joueur and not joueur.get("grimpe"):      # il passe au-dessus de la porte
			entrer(d["id"]))
	if d.has("haut"):
		panneau.text = "Monter\n%s" % d["nom"]
		_porte_du_haut(d)


## Le poste du guet se reconnaît de loin : bandeau bleu et orange, deux lanternes bleues.
func _facade_du_guet(base: Vector3, n: Vector3, angle: float) -> void:
	var le_long := Vector3(-n.z, 0, n.x)
	var nuit := Color(0.20, 0.23, 0.50)
	var t := Tas.new()
	t.boite(base + Vector3(0, 3.92, 0) + n * 0.22, Vector3(0.16, 0.72, 4.2), nuit, angle)
	t.boite(base + Vector3(0, 3.50, 0) + n * 0.24, Vector3(0.20, 0.12, 4.2), Color(0.93, 0.44, 0.22), angle)
	for cote in [-1.0, 1.0]:
		var pied: Vector3 = base + le_long * (cote * 1.75) + Vector3(0, 2.75, 0)
		t.boite(pied + n * 0.22, Vector3(0.44, 0.06, 0.06), nuit, angle)
		t.boite(pied + n * 0.42 + Vector3(0, 0.44, 0), Vector3(0.34, 0.06, 0.34), nuit, angle)
		t.boite(pied + n * 0.42 + Vector3(0, 0.02, 0), Vector3(0.30, 0.05, 0.30), nuit, angle)
		var verre := MeshInstance3D.new()
		var globe := SphereMesh.new()
		globe.radius = 0.15
		globe.height = 0.38
		globe.radial_segments = 14
		globe.rings = 7
		verre.mesh = globe
		var bleu := StandardMaterial3D.new()
		bleu.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		bleu.albedo_color = Color(0.42, 0.62, 1.0)
		verre.material_override = bleu
		verre.position = pied + n * 0.42 + Vector3(0, 0.23, 0)
		verre.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		principal.ville.add_child(verre)
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(false)
	mi.material_override = mat_exterieur()
	principal.ville.add_child(mi)
	Echoppes.ecriteau(principal.ville, "GUET MUNICIPAL", base + Vector3(0, 3.95, 0) + n * 0.32, atan2(n.x, n.z), 118, Color(1.0, 0.93, 0.74))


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
		if corps == joueur and not joueur.get("grimpe"):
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
		joueur.global_position = Relief.au_sol(Vector3(d["x"], 0, d["z"]) + n * 3.2, 0.1)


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
	retour = Relief.au_sol(Vector3(d["x"], 0, d["z"]) + n * 3.2, 0.1)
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
	elif id.begins_with("commerce"):
		milieu = 3.5
		_commerce(t, lampes, String(portes[id].get("type", "boutique")), piece)
	elif id == "cathedrale":
		milieu = 20.0
		_cathedrale(t, lampes)
	elif id == "theatre":
		milieu = 11.0
		_theatre(t, lampes, piece)
	else:
		milieu = 5.5
		_chapelle(t, lampes)
	piece.set_meta("milieu", milieu)
	piece.set_meta("clarte", 0.30 if id == "apocalypse" else (0.42 if id == "logis" else 0.55))
	var grande := id == "cathedrale"
	if grande:
		piece.set_meta("clarte", 0.28)
	var petite := id.begins_with("commerce")
	if petite:
		piece.set_meta("clarte", 0.42)
	if id == "theatre":
		piece.set_meta("clarte", 0.40)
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
		l.omni_range = 34.0 if grande else 17.0
		l.light_energy = 1.5 if grande else (0.6 if petite else 2.2)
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


## Grand Théâtre (salle inventée, à l'italienne) : parterre de fauteuils rouges face à la scène,
## spectateurs dessinés, balcons dorés, lustre, trou du souffleur, régie au fond.
## Le rideau et la poursuite sont des nœuds à part, pour que l'histoire puisse les animer.
func _theatre(t: Tas, lampes: Array[Vector3], piece: Node3D) -> void:
	var h := 12.0
	var rouge := Color(0.58, 0.12, 0.15)
	var or_ := Color(0.88, 0.70, 0.30)
	var bois := Color(0.42, 0.26, 0.18)
	var contour := PackedVector2Array([Vector2(0, 0), Vector2(30, 0), Vector2(30, 22), Vector2(0, 22)])
	_salle(t, contour, h, rouge, Color(0.36, 0.22, 0.16), Color(0.90, 0.80, 0.56))
	# Moulures dorées sur les murs.
	for y in [3.6, 7.8]:
		t.boite(Vector3(15, y, 0.05), Vector3(30, 0.18, 0.1), or_)
		t.boite(Vector3(15, y, 21.95), Vector3(30, 0.18, 0.1), or_)
	# La scène : plateau, cadre de scène doré, décor de carton au fond, trou du souffleur.
	t.boite(Vector3(25.5, 0.55, 11), Vector3(9.0, 1.1, 22.0), bois)
	t.boite(Vector3(21.05, 0.55, 11), Vector3(0.1, 1.1, 20.0), or_)
	for z in [0.5, 21.5]:
		t.boite(Vector3(21.2, h / 2.0, z), Vector3(0.8, h, 1.0), or_.darkened(0.1))
	t.boite(Vector3(21.2, 10.2, 11), Vector3(0.8, 3.6, 22.0), or_.darkened(0.1))
	t.boite(Vector3(21.0, 8.6, 11), Vector3(0.3, 0.5, 20.0), rouge.darkened(0.2))
	t.boule(Vector3(21.5, 1.1, 11), Vector3(0.7, 0.55, 0.8), or_.darkened(0.2), 10, 4)
	# Décor peint : un château de carton, deux arbres plats, un trône pour la pièce.
	t.boite(Vector3(29.7, 4.0, 11), Vector3(0.1, 6.0, 18.0), Color(0.52, 0.70, 0.88))
	for z in [6.0, 16.0]:
		t.boite(Vector3(29.5, 3.6, z), Vector3(0.12, 5.0, 2.2), Color(0.80, 0.76, 0.66))
		t.boite(Vector3(29.5, 6.4, z), Vector3(0.12, 0.6, 2.6), Color(0.70, 0.66, 0.58))
	t.boite(Vector3(29.5, 3.0, 11), Vector3(0.12, 3.8, 7.6), Color(0.85, 0.80, 0.70))
	for z in [3.0, 19.0]:
		t.boite(Vector3(28.6, 2.6, z), Vector3(0.1, 3.0, 0.3), Color(0.45, 0.30, 0.20))
		t.boule(Vector3(28.6, 4.6, z), Vector3(0.1, 1.4, 1.4), Color(0.30, 0.62, 0.34), 10, 6)
	t.boite(Vector3(27.0, 1.6, 11), Vector3(0.9, 1.0, 1.0), Color(0.80, 0.18, 0.20))
	t.boite(Vector3(27.4, 2.5, 11), Vector3(0.15, 2.4, 1.1), or_)
	t.boule(Vector3(27.4, 3.8, 11), Vector3(0.1, 0.3, 0.3), or_, 8, 4)
	# Escalier qui monte sur la scène, côté jardin.
	for k in 4:
		t.boite(Vector3(19.55 + k * 0.42, (0.28 + k * 0.275) / 2.0, 1.55), Vector3(0.42, 0.28 + k * 0.275, 0.9), bois.lightened(0.1))
	# Le parterre : deux blocs de fauteuils séparés par l'allée centrale.
	var teintes := [Color(0.95, 0.45, 0.40), Color(0.45, 0.70, 0.95), Color(0.98, 0.82, 0.35), Color(0.55, 0.85, 0.55), Color(0.80, 0.55, 0.85), Color(0.30, 0.30, 0.36)]
	var cheveux := [Color(0.16, 0.12, 0.14), Color(0.55, 0.35, 0.20), Color(0.85, 0.75, 0.45), Color(0.80, 0.80, 0.84), Color(0.25, 0.30, 0.55)]
	var peaux := [Color(1.0, 0.88, 0.78), Color(0.95, 0.78, 0.65), Color(0.79, 0.59, 0.45), Color(0.56, 0.37, 0.24)]
	var spectateurs: Array = []
	for rang in 10:
		var x := 5.2 + rang * 1.3
		for k in 11:
			for z in [2.4 + k * 0.6, 19.6 - k * 0.6]:
				t.boite(Vector3(x, 0.24, z), Vector3(0.5, 0.48, 0.52), rouge.lightened(0.08))
				t.boite(Vector3(x - 0.27, 0.62, z), Vector3(0.1, 1.0, 0.54), rouge)
				var a := _alea(rang * 31 + k * 7 + int(z))
				if a % 100 < 38 and not (rang == 4 and k == 10):
					var corps := Vector3(x - 0.02, 0.78, z)
					t.boite(corps, Vector3(0.34, 0.6, 0.4), teintes[a % teintes.size()])
					t.boule(corps + Vector3(0, 0.5, 0), Vector3(0.16, 0.17, 0.16), peaux[(a / 7) % peaux.size()], 8, 5)
					t.boule(corps + Vector3(-0.04, 0.58, 0), Vector3(0.17, 0.12, 0.17), cheveux[(a / 3) % cheveux.size()], 8, 4)
					spectateurs.append(corps + Vector3(0, 0.6, 0))
	piece.set_meta("spectateurs", spectateurs)
	# Balcons dorés sur trois côtés.
	for z in [0.9, 21.1]:
		t.boite(Vector3(11, 4.6, z), Vector3(16.0, 0.35, 1.8), rouge.darkened(0.3))
		t.boite(Vector3(11, 5.2, z + (0.9 if z < 11 else -0.9)), Vector3(16.0, 0.9, 0.12), or_)
	t.boite(Vector3(0.9, 4.6, 11), Vector3(1.8, 0.35, 18.4), rouge.darkened(0.3))
	t.boite(Vector3(1.8, 5.2, 11), Vector3(0.12, 0.9, 18.4), or_)
	# La régie de Clovis au fond, et le projecteur de poursuite côté cour.
	t.boite(Vector3(2.6, 0.45, 4.0), Vector3(1.2, 0.9, 2.0), Color(0.18, 0.18, 0.22))
	t.boite(Vector3(2.6, 0.95, 3.6), Vector3(0.5, 0.05, 0.4), Color(0.85, 0.85, 0.9))
	t.boite(Vector3(2.4, 1.2, 3.6), Vector3(0.05, 0.4, 0.5), Color(0.24, 0.90, 0.78))
	t.boite(Vector3(2.6, 0.5, 5.4), Vector3(0.6, 1.0, 0.6), Color(0.12, 0.12, 0.14))
	t.boule(Vector3(2.92, 0.7, 5.4), Vector3(0.02, 0.2, 0.2), Color(0.95, 0.42, 0.82), 10, 3, true)
	t.boite(Vector3(4.0, 0.75, 1.0), Vector3(0.08, 1.5, 0.08), Color(0.15, 0.15, 0.17))
	t.boite(Vector3(4.0, 1.65, 1.0), Vector3(0.7, 0.35, 0.35), Color(0.15, 0.15, 0.17))
	# Un haut-parleur caché sous un fauteuil vide, au bord de l'allée.
	t.boite(Vector3(10.4, 0.62, 8.4), Vector3(0.36, 0.26, 0.3), Color(0.12, 0.12, 0.14))
	t.boule(Vector3(10.6, 0.62, 8.4), Vector3(0.02, 0.1, 0.1), Color(0.95, 0.42, 0.82), 8, 3, true)
	# Le lustre.
	t.boule(Vector3(11, 9.6, 11), Vector3(1.4, 0.8, 1.4), or_.lightened(0.2), 12, 6)
	t.boite(Vector3(11, 10.9, 11), Vector3(0.06, 2.2, 0.06), or_)
	for p in [Vector3(11, 8.6, 11), Vector3(6, 7.0, 4), Vector3(6, 7.0, 18), Vector3(16, 7.0, 4), Vector3(16, 7.0, 18)]:
		lampes.append(p)
	# Le rideau : deux pans rouges, ouverts au départ (repliés contre le cadre).
	for cote in [-1.0, 1.0]:
		var pan := MeshInstance3D.new()
		var b := BoxMesh.new()
		b.size = Vector3(0.25, 7.4, 10.0)
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(0.70, 0.10, 0.14)
		b.material = m
		pan.mesh = b
		pan.name = "Rideau_G" if cote < 0 else "Rideau_D"
		pan.set_meta("ferme", Vector3(21.7, 1.1 + 3.7, 11 + cote * 5.0))
		pan.set_meta("ouvert", Vector3(21.7, 1.1 + 3.7, 11 + cote * 9.0))
		pan.position = pan.get_meta("ouvert")
		pan.scale.z = 0.2
		piece.add_child(pan)
	# La poursuite : un projecteur qui éclaire le milieu de la scène.
	var spot := SpotLight3D.new()
	spot.name = "Poursuite"
	spot.position = Vector3(4.3, 1.65, 1.0)
	spot.light_energy = 6.0
	spot.spot_range = 30.0
	spot.spot_angle = 9.0
	spot.light_color = Color(1.0, 0.92, 0.75)
	piece.add_child(spot)
	spot.look_at_from_position(spot.position, Vector3(25.5, 2.2, 11.0))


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


## Arc brisé entre deux appuis a et b (même hauteur), en ruban épais : sert aux
## arcs doubleaux et aux ogives des voûtes.
func _arc(t: Tas, a: Vector3, b: Vector3, sommet: float, largeur: float, couleur: Color) -> void:
	var portee := Vector2(b.x - a.x, b.z - a.z).length()
	var axe := Vector3(b.x - a.x, 0, b.z - a.z) / portee
	var travers := Vector3(-axe.z, 0, axe.x) * (largeur * 0.5)
	var k := (sommet - a.y) / (0.866 * portee)
	var pts: Array[Vector3] = []
	var nb := 7
	for i in nb + 1:
		var ang := deg_to_rad(60.0) * i / nb
		pts.append(a + axe * (portee - portee * cos(ang)) + Vector3(0, k * portee * sin(ang), 0))
	for i in range(nb - 1, -1, -1):
		var ang := deg_to_rad(60.0) * i / nb
		pts.append(a + axe * (portee * cos(ang)) + Vector3(0, k * portee * sin(ang), 0))
	var ep := Vector3(0, 0.55, 0)
	for i in pts.size() - 1:
		var p := pts[i]
		var q := pts[i + 1]
		var bas := Vector3.DOWN
		t.triangle(p - travers, q - travers, q + travers, bas, couleur, bas, bas, bas)
		t.triangle(p - travers, q + travers, p + travers, bas, couleur, bas, bas, bas)
		for sens in [-1.0, 1.0]:
			var nrm: Vector3 = travers.normalized() * sens
			var d: Vector3 = travers * sens
			var teinte := couleur.darkened(0.08)
			t.triangle(p + d, q + d, q + d + ep, nrm, teinte, nrm, nrm, nrm)
			t.triangle(p + d, q + d + ep, p + d + ep, nrm, teinte, nrm, nrm, nrm)


## Colonne engagée avec base et chapiteau.
func _colonne(t: Tas, x: float, z: float, h: float, rayon: float, couleur: Color) -> void:
	t.boite(Vector3(x, 0.3, z), Vector3(rayon * 2.8, 0.6, rayon * 2.8), couleur.darkened(0.1))
	t.boule(Vector3(x, h * 0.5, z), Vector3(rayon, h * 0.5, rayon), couleur, 8, 1, true)
	t.boite(Vector3(x, h - 0.25, z), Vector3(rayon * 2.9, 0.5, rayon * 2.9), couleur.lightened(0.06))


## Cathédrale Saint-Maurice : grande nef unique à voûtes bombées (gothique angevin),
## transept, chœur à abside, orgue en tribune, baldaquin du maître-autel.
## Reconstitution d'après la disposition connue de l'édifice, pas un relevé mesuré.
func _cathedrale(t: Tas, lampes: Array[Vector3]) -> void:
	var h := 25.0
	var contour := PackedVector2Array([Vector2(0, 12), Vector2(48, 12), Vector2(48, 2), Vector2(62, 2), Vector2(62, 12),
			Vector2(78, 12), Vector2(83, 14.5), Vector2(86, 20), Vector2(83, 25.5), Vector2(78, 28), Vector2(62, 28),
			Vector2(62, 38), Vector2(48, 38), Vector2(48, 28), Vector2(0, 28)])
	_salle(t, contour, h, Color(0.84, 0.79, 0.70), Color(0.60, 0.55, 0.50), Color(0.72, 0.68, 0.62), 4, 3)
	var pierre := Color(0.88, 0.85, 0.78)
	var nervure := Color(0.80, 0.76, 0.68)
	var bois := Color(0.36, 0.24, 0.17)
	var bois_clair := Color(0.52, 0.36, 0.24)
	var or_ := Color(0.90, 0.74, 0.32)
	var appui := 11.0
	# Colonnes engagées et arcs doubleaux de la nef, de la croisée et du chœur.
	var travees := [0.7, 16.0, 32.0, 48.0, 62.0, 78.0]
	for x in travees:
		for z in [12.6, 27.4]:
			_colonne(t, x, z, appui, 0.6, pierre)
		if x > 1.0:
			_arc(t, Vector3(x, appui, 12.6), Vector3(x, appui, 27.4), 22.6, 0.9, nervure)
	# Ogives : deux nervures croisées par travée, plus hautes au centre (voûte bombée).
	for i in travees.size() - 1:
		var x0: float = travees[i]
		var x1: float = travees[i + 1]
		_arc(t, Vector3(x0, appui, 12.6), Vector3(x1, appui, 27.4), 24.5, 0.45, nervure)
		_arc(t, Vector3(x0, appui, 27.4), Vector3(x1, appui, 12.6), 24.5, 0.45, nervure)
		t.boule(Vector3((x0 + x1) * 0.5, 24.45, 20), Vector3(0.6, 0.3, 0.6), or_, 8, 3)
	# Bras du transept : arcs d'entrée et ogives.
	for z in [12.0, 28.0]:
		_arc(t, Vector3(48.0, appui, z), Vector3(62.0, appui, z), 22.0, 0.9, nervure)
	for bras in [[2.4, 12.0], [28.0, 37.6]]:
		_arc(t, Vector3(48.4, appui, bras[0]), Vector3(61.6, appui, bras[1]), 24.0, 0.45, nervure)
		_arc(t, Vector3(48.4, appui, bras[1]), Vector3(61.6, appui, bras[0]), 24.0, 0.45, nervure)
	for z in [2.5, 37.5]:
		for x in [48.6, 61.4]:
			_colonne(t, x, z, appui, 0.5, pierre)
	# Nervures de l'abside, rayonnant depuis la clé.
	for p in [Vector2(83, 14.5), Vector2(86, 20), Vector2(83, 25.5)]:
		_arc(t, Vector3(78.0, appui, 40.0 - p.y), Vector3(p.x - 0.3, appui, p.y), 23.5, 0.4, nervure)
	# Coursière à mi-hauteur le long de la nef.
	for z in [12.25, 27.75]:
		t.boite(Vector3(24.0, appui + 0.2, z), Vector3(48.0, 0.3, 0.5), pierre.darkened(0.06))
		t.boite(Vector3(70.0, appui + 0.2, z), Vector3(16.0, 0.3, 0.5), pierre.darkened(0.06))
	# Tribune et grand orgue au-dessus de l'entrée.
	t.boite(Vector3(2.6, 8.6, 20), Vector3(5.2, 0.5, 15.0), bois)
	t.boite(Vector3(5.1, 9.4, 20), Vector3(0.2, 1.2, 15.0), bois_clair)
	for z in [14.5, 17.2, 22.8, 25.5]:
		_colonne(t, 4.6, z, 8.4, 0.38, pierre.darkened(0.05))
	t.boite(Vector3(1.6, 13.2, 20), Vector3(2.4, 8.6, 9.0), bois)
	t.boite(Vector3(1.6, 17.8, 20), Vector3(2.8, 0.5, 9.6), bois_clair)
	for cote in [-1.0, 1.0]:
		t.boite(Vector3(1.6, 15.0, 20 + cote * 5.6), Vector3(2.2, 12.0, 2.0), bois)
		t.boite(Vector3(1.6, 21.2, 20 + cote * 5.6), Vector3(2.6, 0.5, 2.4), bois_clair)
		t.boule(Vector3(1.6, 22.0, 20 + cote * 5.6), Vector3(0.5, 0.7, 0.5), or_, 6, 3)
	for k in 17:
		var z := 16.0 + k * 0.5
		var haut := 4.0 + 2.6 * (1.0 - absf(k - 8.0) / 8.0)
		t.boule(Vector3(2.95, 10.2 + haut * 0.5, z), Vector3(0.17, haut * 0.5, 0.17), Color(0.80, 0.80, 0.78), 6, 1, true)
	for cote in [-1.0, 1.0]:
		for k in 3:
			var z2: float = 20 + cote * (5.0 + k * 0.6)
			t.boule(Vector3(2.85, 13.2, z2), Vector3(0.22, 4.0, 0.22), Color(0.80, 0.80, 0.78), 6, 1, true)
	# Bénitiers près de l'entrée.
	for z in [16.2, 23.8]:
		t.boule(Vector3(7.5, 0.5, z), Vector3(0.22, 0.5, 0.22), pierre, 8, 1, true)
		t.boule(Vector3(7.5, 1.05, z), Vector3(0.55, 0.2, 0.55), pierre.lightened(0.05), 8, 3)
	# Rangées de bancs de part et d'autre de l'allée centrale.
	for rang in 20:
		var x := 11.0 + rang * 1.7
		for zc in [16.0, 24.0]:
			t.boite(Vector3(x, 0.45, zc), Vector3(0.5, 0.08, 4.6), bois_clair)
			t.boite(Vector3(x - 0.26, 0.72, zc), Vector3(0.07, 0.8, 4.6), bois)
			t.boite(Vector3(x, 0.22, zc - 2.25), Vector3(0.5, 0.44, 0.08), bois)
			t.boite(Vector3(x, 0.22, zc + 2.25), Vector3(0.5, 0.44, 0.08), bois)
	# Chaire contre le mur nord de la nef.
	t.boule(Vector3(40.0, 1.0, 13.3), Vector3(0.3, 1.0, 0.3), bois, 6, 1, true)
	t.boite(Vector3(40.0, 2.5, 13.3), Vector3(1.7, 1.1, 1.7), bois)
	t.boite(Vector3(40.0, 3.1, 13.3), Vector3(1.9, 0.12, 1.9), or_)
	t.boite(Vector3(40.0, 5.6, 12.9), Vector3(2.1, 0.2, 1.6), bois)
	t.boite(Vector3(40.0, 4.2, 12.2), Vector3(1.6, 3.0, 0.15), bois)
	# Croisée : estrade et autel de célébration.
	t.boite(Vector3(55.0, 0.12, 20), Vector3(9.0, 0.24, 10.0), pierre)
	t.boite(Vector3(55.5, 0.36, 20), Vector3(6.5, 0.24, 7.6), pierre.lightened(0.04))
	t.boite(Vector3(56.0, 1.0, 20), Vector3(1.3, 1.05, 3.0), Color(0.95, 0.93, 0.88))
	t.boite(Vector3(56.0, 1.56, 20), Vector3(1.5, 0.08, 3.3), Color(0.98, 0.97, 0.94))
	for z in [17.6, 22.4]:
		t.boule(Vector3(57.4, 1.0, z), Vector3(0.07, 0.55, 0.07), or_, 6, 1, true)
		t.boite(Vector3(57.4, 1.65, z), Vector3(0.1, 0.22, 0.1), Color(1.0, 0.93, 0.75))
	t.boite(Vector3(52.6, 1.1, 24.0), Vector3(0.6, 1.3, 0.7), bois_clair)
	# Chœur : stalles le long des murs.
	for z in [13.5, 26.5]:
		var vers := 1.0 if z < 20.0 else -1.0
		t.boite(Vector3(69.5, 0.5, z), Vector3(11.0, 1.0, 1.1), bois)
		t.boite(Vector3(69.5, 1.9, z - vers * 0.45), Vector3(11.0, 2.8, 0.2), bois)
		t.boite(Vector3(69.5, 3.4, z - vers * 0.2), Vector3(11.2, 0.15, 0.8), bois_clair)
		for k in 8:
			t.boite(Vector3(64.6 + k * 1.4, 1.25, z), Vector3(0.1, 0.6, 1.0), bois_clair)
	# Maître-autel sous son baldaquin : six colonnes de marbre rouge et couronne dorée.
	var bx := 76.0
	t.boite(Vector3(bx, 0.15, 20), Vector3(7.0, 0.3, 8.0), pierre)
	t.boite(Vector3(bx, 0.45, 20), Vector3(5.6, 0.3, 6.6), Color(0.72, 0.60, 0.56))
	t.boite(Vector3(bx + 0.4, 1.2, 20), Vector3(1.4, 1.2, 3.4), Color(0.93, 0.90, 0.84))
	t.boite(Vector3(bx + 0.4, 1.86, 20), Vector3(1.6, 0.1, 3.7), or_)
	t.boite(Vector3(bx + 0.8, 2.7, 20), Vector3(0.1, 1.5, 0.14), or_)
	t.boite(Vector3(bx + 0.8, 3.0, 20), Vector3(0.1, 0.14, 0.8), or_)
	for k in 6:
		var ang := TAU * (k + 0.5) / 6.0
		var px := bx + cos(ang) * 2.3
		var pz := 20.0 + sin(ang) * 2.7
		t.boite(Vector3(px, 1.0, pz), Vector3(0.7, 0.8, 0.7), Color(0.90, 0.88, 0.84))
		t.boule(Vector3(px, 4.4, pz), Vector3(0.24, 3.0, 0.24), Color(0.60, 0.22, 0.20), 8, 1, true)
		t.boite(Vector3(px, 7.55, pz), Vector3(0.62, 0.3, 0.62), or_)
		t.boite(Vector3(bx + cos(ang) * 1.5, 8.7 + 0.25, 20.0 + sin(ang) * 1.8), Vector3(0.22, 2.0, 0.22), or_, -ang)
	t.boule(Vector3(bx, 7.9, 20), Vector3(2.9, 0.3, 3.3), or_.darkened(0.08), 12, 2, true)
	t.boule(Vector3(bx, 10.1, 20), Vector3(1.1, 0.5, 1.1), or_, 8, 3)
	t.boite(Vector3(bx, 11.1, 20), Vector3(0.12, 1.3, 0.12), or_)
	t.boite(Vector3(bx, 11.3, 20), Vector3(0.12, 0.12, 0.7), or_)
	# Autels secondaires au fond des bras du transept.
	for z in [3.0, 37.0]:
		t.boite(Vector3(55.0, 0.15, z), Vector3(5.0, 0.3, 2.4), pierre)
		t.boite(Vector3(55.0, 0.9, z + (-0.3 if z < 20.0 else 0.3)), Vector3(2.6, 1.1, 1.0), Color(0.93, 0.90, 0.84))
		t.boite(Vector3(55.0, 3.2, z + (-0.75 if z < 20.0 else 0.75)), Vector3(2.2, 3.2, 0.12), Color(0.24, 0.30, 0.52))
		t.boite(Vector3(55.0, 3.2, z + (-0.66 if z < 20.0 else 0.66)), Vector3(2.5, 3.5, 0.06), or_)
	lampes.append(Vector3(10.0, 14.0, 20))
	lampes.append(Vector3(26.0, 14.0, 20))
	lampes.append(Vector3(42.0, 14.0, 20))
	lampes.append(Vector3(55.0, 15.0, 20))
	lampes.append(Vector3(55.0, 12.0, 8))
	lampes.append(Vector3(55.0, 12.0, 32))
	lampes.append(Vector3(70.0, 13.0, 20))
	lampes.append(Vector3(80.0, 9.0, 20))


# --- Commerces (intérieurs inventés) --------------------------------------------

func _alea(k: int) -> int:
	return absi((k * 7919 + 104729) * 31 % 9973)


## Étagère murale garnie d'articles colorés. `le_long_x` : étagère parallèle à l'axe X.
func _etagere(t: Tas, centre: Vector3, longueur: float, le_long_x: bool, teintes: Array, graine: int, hauteur := 2.2) -> void:
	var bois := Color(0.55, 0.40, 0.27)
	var prof := 0.4
	var taille := Vector3(longueur, hauteur, prof) if le_long_x else Vector3(prof, hauteur, longueur)
	t.boite(centre + Vector3(0, hauteur * 0.5, 0), taille * Vector3(1, 1, 0.15) if le_long_x else taille * Vector3(0.15, 1, 1), bois.darkened(0.15))
	var niveaux := int(hauteur / 0.5)
	for n in niveaux + 1:
		var y := 0.12 + n * (hauteur - 0.2) / niveaux
		t.boite(centre + Vector3(0, y, 0), Vector3(longueur, 0.05, prof) if le_long_x else Vector3(prof, 0.05, longueur), bois)
		if n == niveaux:
			break
		var nb := int(longueur / 0.34)
		for k in nb:
			var a := _alea(graine * 131 + n * 17 + k)
			if a % 7 == 0:
				continue
			var col: Color = teintes[a % teintes.size()]
			var hh := 0.20 + 0.03 * (a % 5)
			var d := -longueur * 0.5 + 0.2 + k * (longueur - 0.4) / maxf(nb - 1, 1)
			var p := centre + (Vector3(d, y + 0.03 + hh * 0.5, 0) if le_long_x else Vector3(0, y + 0.03 + hh * 0.5, d))
			t.boite(p, Vector3(0.26, hh, 0.26), col.darkened(0.05 * (a % 3)))


## Comptoir avec caisse, parallèle à l'axe Z.
func _comptoir(t: Tas, centre: Vector3, longueur: float, couleur: Color, dessus: Color) -> void:
	t.boite(centre + Vector3(0, 0.5, 0), Vector3(0.7, 1.0, longueur), couleur)
	t.boite(centre + Vector3(0, 1.03, 0), Vector3(0.8, 0.06, longueur + 0.1), dessus)
	t.boite(centre + Vector3(0.05, 1.2, longueur * 0.5 - 0.45), Vector3(0.35, 0.28, 0.4), Color(0.22, 0.22, 0.26))
	t.boite(centre + Vector3(-0.08, 1.38, longueur * 0.5 - 0.45), Vector3(0.05, 0.2, 0.3), Color(0.55, 0.75, 0.85))


func _table_ronde(t: Tas, x: float, z: float, bois: Color) -> void:
	t.boule(Vector3(x, 0.37, z), Vector3(0.05, 0.37, 0.05), Color(0.2, 0.2, 0.22), 6, 1, true)
	t.boule(Vector3(x, 0.76, z), Vector3(0.45, 0.03, 0.45), bois, 10, 1, true)
	for k in 2:
		var cx := x + (0.75 if k == 0 else -0.75)
		t.boite(Vector3(cx, 0.44, z), Vector3(0.38, 0.05, 0.38), bois.darkened(0.2))
		t.boite(Vector3(cx + (0.17 if k == 0 else -0.17), 0.7, z), Vector3(0.04, 0.5, 0.38), bois.darkened(0.2))
		for coin in [Vector2(-0.15, -0.15), Vector2(0.15, -0.15), Vector2(-0.15, 0.15), Vector2(0.15, 0.15)]:
			t.boite(Vector3(cx + coin.x, 0.21, z + coin.y), Vector3(0.04, 0.42, 0.04), Color(0.2, 0.2, 0.22))


## Petit commerce de 9 m sur 7 : vitrine côté rue, comptoir, rayons selon le métier.
func _commerce(t: Tas, lampes: Array[Vector3], type: String, piece: Node3D) -> void:
	var h := 3.3
	var murs := {"boulangerie": Color(0.96, 0.90, 0.74), "librairie": Color(0.80, 0.84, 0.76), "cafe": Color(0.86, 0.72, 0.58),
			"fleuriste": Color(0.90, 0.94, 0.88), "epicerie": Color(0.94, 0.88, 0.76), "boutique": Color(0.92, 0.90, 0.92)}
	var sols := {"boulangerie": Color(0.72, 0.60, 0.50), "librairie": Color(0.55, 0.40, 0.28), "cafe": Color(0.42, 0.32, 0.26),
			"fleuriste": Color(0.62, 0.64, 0.62), "epicerie": Color(0.70, 0.62, 0.52), "boutique": Color(0.66, 0.60, 0.56)}
	murs.merge(Echoppes.MURS)
	sols.merge(Echoppes.SOLS)
	var mur: Color = murs.get(type, Color(0.92, 0.90, 0.86))
	var contour := PackedVector2Array([Vector2(0, 0), Vector2(9, 0), Vector2(9, 7), Vector2(0, 7)])
	_salle(t, contour, h, mur, sols.get(type, Color(0.6, 0.55, 0.5)), Color(0.95, 0.94, 0.90))
	# Vitrines de part et d'autre de la porte, plinthes et luminaires.
	for z in [1.25, 5.75]:
		_fenetre(t, Vector3(0, 1.75, z), Vector3(1, 0, 0), 1.9, 2.0, int(z * 4.0))
	t.boite(Vector3(4.5, 0.08, 0.04), Vector3(9, 0.16, 0.08), mur.darkened(0.25))
	t.boite(Vector3(4.5, 0.08, 6.96), Vector3(9, 0.16, 0.08), mur.darkened(0.25))
	t.boite(Vector3(8.96, 0.08, 3.5), Vector3(0.08, 0.16, 7), mur.darkened(0.25))
	for x in [2.8, 6.4]:
		t.boite(Vector3(x, h - 0.25, 3.5), Vector3(0.04, 0.5, 0.04), Color(0.2, 0.2, 0.22))
		t.boule(Vector3(x, h - 0.6, 3.5), Vector3(0.28, 0.16, 0.28), Color(1.0, 0.93, 0.72), 8, 3)
		lampes.append(Vector3(x, h - 0.9, 3.5))
	var bois := Color(0.55, 0.40, 0.27)
	var blanc := Color(0.96, 0.95, 0.92)
	if type == "jeux":
		Echoppes.jeux(self, t, piece)
	elif type == "mangas":
		Echoppes.mangas(self, t, piece)
	elif type == "guet":
		Echoppes.guet(self, t, piece)
	elif type == "boulangerie":
		var pains := [Color(0.80, 0.56, 0.28), Color(0.72, 0.46, 0.22), Color(0.88, 0.68, 0.36), Color(0.62, 0.38, 0.20)]
		_comptoir(t, Vector3(6.2, 0, 3.5), 4.6, Color(0.86, 0.78, 0.62), Color(0.75, 0.88, 0.92))
		for k in 9:
			t.boite(Vector3(6.2, 1.12, 1.6 + k * 0.42), Vector3(0.5, 0.12, 0.3), pains[_alea(k) % 4])
		_etagere(t, Vector3(8.72, 0, 3.5), 6.0, false, pains, 3, 2.4)
		for k in 7:
			t.boite(Vector3(8.2, 1.5, 0.5 + k * 0.1), Vector3(0.09, 1.0, 0.09), pains[k % 4])
		t.boite(Vector3(8.2, 0.5, 0.8), Vector3(0.6, 1.0, 0.9), bois)
		_etagere(t, Vector3(3.5, 0, 6.72), 3.6, true, [Color(0.95, 0.80, 0.55), Color(0.90, 0.55, 0.60), Color(0.98, 0.92, 0.80)], 5, 1.6)
		t.boite(Vector3(8.9, 2.75, 3.5), Vector3(0.06, 0.5, 2.6), Color(0.25, 0.22, 0.24))
	elif type == "librairie":
		var livres := [Color(0.70, 0.20, 0.22), Color(0.20, 0.36, 0.62), Color(0.22, 0.52, 0.38), Color(0.88, 0.72, 0.30), Color(0.50, 0.30, 0.56), Color(0.92, 0.90, 0.84)]
		_etagere(t, Vector3(5.2, 0, 0.28), 7.0, true, livres, 1, 2.6)
		_etagere(t, Vector3(5.2, 0, 6.72), 7.0, true, livres, 2, 2.6)
		_etagere(t, Vector3(8.72, 0, 3.5), 5.4, false, livres, 3, 2.6)
		t.boite(Vector3(5.6, 0.4, 3.5), Vector3(2.2, 0.8, 1.3), bois)
		for k in 8:
			var a := _alea(k + 40)
			t.boite(Vector3(4.8 + (k % 4) * 0.52, 0.86 + 0.04 * (a % 3), 3.15 + (k / 4) * 0.7), Vector3(0.36, 0.12 + 0.04 * (a % 3), 0.5), livres[a % 6])
		_comptoir(t, Vector3(2.2, 0, 5.6), 1.8, bois.darkened(0.15), bois.lightened(0.1))
		t.boite(Vector3(7.6, 0.25, 1.5), Vector3(0.7, 0.5, 0.7), Color(0.62, 0.22, 0.24))
		t.boite(Vector3(7.9, 0.65, 1.5), Vector3(0.14, 0.9, 0.7), Color(0.62, 0.22, 0.24))
	elif type == "cafe":
		var bouteilles := [Color(0.30, 0.50, 0.32), Color(0.65, 0.35, 0.18), Color(0.85, 0.80, 0.60), Color(0.55, 0.16, 0.20)]
		_comptoir(t, Vector3(7.2, 0, 3.5), 5.0, Color(0.36, 0.24, 0.18), Color(0.80, 0.62, 0.40))
		_etagere(t, Vector3(8.72, 0, 3.5), 5.6, false, bouteilles, 4, 2.5)
		t.boite(Vector3(7.2, 1.3, 2.0), Vector3(0.45, 0.5, 0.5), Color(0.75, 0.76, 0.78))
		for k in 4:
			t.boule(Vector3(6.4, 0.38, 1.8 + k * 1.1), Vector3(0.04, 0.38, 0.04), Color(0.2, 0.2, 0.22), 6, 1, true)
			t.boule(Vector3(6.4, 0.78, 1.8 + k * 1.1), Vector3(0.2, 0.04, 0.2), Color(0.55, 0.16, 0.18), 8, 1, true)
		for p in [Vector2(2.4, 1.3), Vector2(4.6, 1.3), Vector2(2.4, 5.7), Vector2(4.6, 5.7)]:
			_table_ronde(t, p.x, p.y, Color(0.62, 0.44, 0.30))
		t.boite(Vector3(3.5, 1.9, 0.04), Vector3(2.0, 1.0, 0.05), Color(0.16, 0.20, 0.18))
		t.boite(Vector3(3.5, 1.9, 0.08), Vector3(1.6, 0.06, 0.03), blanc)
		t.boite(Vector3(3.5, 2.1, 0.08), Vector3(1.2, 0.06, 0.03), blanc)
	elif type == "fleuriste":
		var fleurs := [Color(0.92, 0.30, 0.38), Color(0.98, 0.78, 0.25), Color(0.80, 0.48, 0.85), Color(0.98, 0.96, 0.92), Color(0.98, 0.55, 0.25), Color(0.95, 0.55, 0.70)]
		for cote in [0.0, 1.0]:
			for marche in 3:
				var z := (0.5 + marche * 0.45) if cote == 0.0 else (6.5 - marche * 0.45)
				var y := 0.9 - marche * 0.3
				t.boite(Vector3(5.0, y * 0.5, z), Vector3(6.0, y, 0.45), bois.lightened(0.1))
				for k in 9:
					var a := _alea(k + marche * 20 + int(cote) * 70)
					var x := 2.3 + k * 0.67
					t.boule(Vector3(x, y + 0.14, z), Vector3(0.14, 0.14, 0.14), Color(0.70, 0.42, 0.30), 6, 1, true)
					t.boule(Vector3(x, y + 0.42, z), Vector3(0.2, 0.2, 0.2), Color(0.30, 0.58, 0.32), 6, 3)
					t.boule(Vector3(x, y + 0.62, z), Vector3(0.17, 0.13, 0.17), fleurs[a % 6], 6, 3)
		_comptoir(t, Vector3(7.6, 0, 3.5), 2.4, Color(0.60, 0.72, 0.62), bois.lightened(0.15))
		for k in 3:
			t.boule(Vector3(8.5, 0.35, 1.4 + k * 2.1), Vector3(0.28, 0.35, 0.28), Color(0.45, 0.50, 0.55), 8, 1, true)
			for j in 5:
				var a2 := _alea(k * 9 + j)
				t.boule(Vector3(8.5 + 0.12 * cos(j * 1.3), 0.95 + 0.06 * (j % 3), 1.4 + k * 2.1 + 0.14 * sin(j * 1.3)), Vector3(0.14, 0.12, 0.14), fleurs[a2 % 6], 6, 3)
			t.boule(Vector3(8.5, 0.78, 1.4 + k * 2.1), Vector3(0.24, 0.16, 0.24), Color(0.30, 0.58, 0.32), 6, 3)
	elif type == "epicerie":
		var produits := [Color(0.85, 0.25, 0.22), Color(0.95, 0.80, 0.25), Color(0.25, 0.50, 0.72), Color(0.35, 0.62, 0.36), Color(0.92, 0.90, 0.84), Color(0.90, 0.55, 0.20)]
		_etagere(t, Vector3(5.4, 0, 0.28), 6.6, true, produits, 6, 2.2)
		_etagere(t, Vector3(8.72, 0, 3.5), 5.6, false, produits, 7, 2.2)
		_etagere(t, Vector3(5.6, 0, 5.0), 3.4, true, produits, 8, 1.5)
		_comptoir(t, Vector3(2.2, 0, 5.7), 1.8, Color(0.42, 0.52, 0.40), bois.lightened(0.1))
		var fruits := [Color(0.95, 0.55, 0.15), Color(0.85, 0.20, 0.18), Color(0.55, 0.75, 0.25), Color(0.98, 0.85, 0.30)]
		for k in 4:
			var x := 4.4 + k * 0.95
			t.boite(Vector3(x, 0.35, 6.45), Vector3(0.85, 0.7, 0.7), bois)
			t.boite(Vector3(x, 0.72, 6.45), Vector3(0.8, 0.06, 0.65), bois.darkened(0.2))
			for j in 9:
				t.boule(Vector3(x - 0.26 + (j % 3) * 0.26, 0.84, 6.25 + (j / 3) * 0.2), Vector3(0.11, 0.1, 0.11), fruits[k], 6, 3)
	else:
		var habits := [Color(0.20, 0.30, 0.50), Color(0.80, 0.30, 0.35), Color(0.92, 0.88, 0.80), Color(0.30, 0.52, 0.45), Color(0.90, 0.72, 0.35), Color(0.25, 0.24, 0.28)]
		for z in [0.5, 6.5]:
			t.boite(Vector3(5.0, 1.7, z), Vector3(5.0, 0.05, 0.05), Color(0.75, 0.76, 0.78))
			for x in [2.5, 7.5]:
				t.boite(Vector3(x, 0.85, z), Vector3(0.05, 1.7, 0.05), Color(0.75, 0.76, 0.78))
			for k in 14:
				var a := _alea(k + int(z) * 30)
				t.boite(Vector3(2.8 + k * 0.33, 1.15 - 0.05 * (a % 3), z), Vector3(0.08, 1.0 - 0.1 * (a % 3), 0.5), habits[a % 6])
		_etagere(t, Vector3(8.72, 0, 3.5), 4.0, false, habits, 9, 2.2)
		_comptoir(t, Vector3(7.0, 0, 3.5), 2.0, blanc, Color(0.25, 0.24, 0.28))
		for z in [2.0, 5.0]:
			t.boite(Vector3(3.6, 0.06, z), Vector3(0.5, 0.12, 0.5), Color(0.25, 0.24, 0.28))
			t.boule(Vector3(3.6, 0.95, z), Vector3(0.2, 0.55, 0.14), habits[int(z) % 6], 8, 3)
			t.boule(Vector3(3.6, 0.3, z), Vector3(0.04, 0.3, 0.04), Color(0.75, 0.76, 0.78), 6, 1, true)
			t.boule(Vector3(3.6, 1.62, z), Vector3(0.11, 0.13, 0.11), Color(0.92, 0.88, 0.82), 8, 3)
		t.boite(Vector3(5.5, 1.3, 6.95), Vector3(0.9, 1.9, 0.05), Color(0.75, 0.86, 0.92))
		t.boite(Vector3(5.5, 1.3, 6.97), Vector3(1.0, 2.0, 0.04), Color(0.85, 0.70, 0.35))
