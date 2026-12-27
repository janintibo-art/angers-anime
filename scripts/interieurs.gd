extends Node3D
## Intérieurs visitables. Une porte dans la ville mène à une pièce construite à part,
## très haut au-dessus de la carte. Pendant la visite, tout ce qui ne se voit pas est
## caché : la ville entière, la vie des rues, le soleil et les halos. Un court écran de
## chargement couvre le passage, et la pièce n'est construite qu'à la première visite.

const Tas := preload("res://scripts/maillage.gd")
const Echoppes := preload("res://scripts/echoppes.gd")
const Relief := preload("res://scripts/relief.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Devantures := preload("res://scripts/devantures.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Modeles := preload("res://scripts/modeles.gd")
const Equipement := preload("res://scripts/equipement.gd")
const Spectacle := preload("res://scripts/spectacle.gd")
const Seuils := preload("res://scripts/seuils.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
const Goutte := preload("res://scripts/goutte.gd")
const Casque := preload("res://scripts/casque.gd")
const Verrieres := preload("res://scripts/verrieres.gd")
const ALTITUDE := 500.0
const ESTRADE := 0.325             # une large marche jusqu'à cette hauteur se monte ; plus haut, c'est un meuble
# Ce qui se lit dans le noir quand on ressort : tiré sans remise.
const DEHORS := ["Retour dans la ville…", "Et revoilà la rue…", "Dehors, rien n'a bougé. Ou presque…", "La porte se referme. La ville, non…", "Un peu d'air, et beaucoup de pavés…",
	"On vous rend à la foule…", "Angers vous attendait…", "Le ciel est toujours là. C'est vérifié…", "La ville reprend son bruit…", "Une marche, un trottoir, et l'aventure…"]
## Les portes du château, sous un arc de tuffeau (devantures.gd).
const EN_PIERRE := ["chapelle", "logis", "apocalypse", "ronde"]

## Mis à vrai par le test automatique des murs, pour que les portes ne téléportent pas.
static var desactive := false

## Le roi vient de passer une porte, l'écran est encore noir (logis.gd en profite pour mettre la table).
signal entre(id: String)
signal sorti(id: String)
## La lumière d'une pièce vient de changer (chambre.gd : les meubles la suivent).
signal eclairee(id: String)

## Pourquoi l'on ne sort pas maintenant : une rubrique des phrases du narrateur (logis.gd) ; vide : la porte s'ouvre.
var verrou := ""
var principal: Node3D
var joueur: CharacterBody3D
var portes := {}
var pieces := {}
var dedans := ""
var retour := Vector3.ZERO
var occupe := false
var voile: ColorRect
var texte: Label
var _brume := true
var _brume_volume := false


func preparer(p_principal: Node3D, p_joueur: CharacterBody3D, liste: Array) -> void:
	principal = p_principal
	joueur = p_joueur
	_creer_voile()
	_creer_lecture()
	for d in liste:
		portes[d["id"]] = d
		_porte_exterieure(d)


func _creer_voile() -> void:
	var couche := CanvasLayer.new()
	couche.layer = 50
	add_child(couche)
	voile = ColorRect.new()
	voile.color = Color(0.05, 0.04, 0.09, 0.0)
	voile.add_to_group("rideaux")
	voile.set_anchors_preset(Control.PRESET_FULL_RECT)
	voile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(voile)
	texte = Label.new()
	texte.set_anchors_preset(Control.PRESET_FULL_RECT)
	texte.offset_left = 120.0
	texte.offset_right = -120.0
	texte.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	texte.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	texte.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	Apparence.en_titre(texte, 40, Color("f2e6c7"))
	texte.modulate.a = 0.0
	texte.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(texte)


## Porte visible dans la ville, avec sa zone d'entrée et son panneau.
func _porte_exterieure(d: Dictionary) -> void:
	var n := Vector3(d["nx"], 0, d["nz"]).normalized()
	var angle := atan2(-n.z, n.x)
	var base := Vector3(d["x"], Relief.hauteur(d["x"] + n.x * 0.7, d["z"] + n.z * 0.7), d["z"])
	if d.has("ami"):
		# Chez quelqu'un, on n'entre pas en passant devant : on sonne (logis.gd).
		Seuils.dresser(principal.ville, d, base, Vector2(n.x, n.z))
		return
	if d.has("sans_porte"):
		return          # une rame qui n'est là que la nuit (ligne_z.gd)
	if d.has("squat"):
		return          # des planches, qu'il faut arracher (masures.gd, squats.gd)
	var type := String(d.get("type", ""))
	var boutique := Devantures.METIERS.has(type)
	var t := Tas.new()
	if boutique or type == "guet" or EN_PIERRE.has(d["id"]) or d.has("pierre"):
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
	var ecriteau := ecriteau_de_porte("" if boutique or type == "guet" else String(d["nom"]))
	panneau.text = ecriteau[0]
	panneau.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	panneau.font_size = TAILLE_ECRITEAU
	panneau.outline_size = 10
	panneau.pixel_size = POINT_ECRITEAU
	panneau.modulate.a = 0.85
	panneau.visibility_range_end = 45.0
	panneau.visibility_range_end_margin = 10.0
	panneau.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	panneau.modulate = Color(1.0, 0.95, 0.8, 0.85)
	panneau.outline_modulate = Color(0.15, 0.1, 0.25)
	# Tourné vers la caméra, un écriteau large s'enfonce dans la façade dès qu'on arrive de biais, et son début disparaît :
	# il se tient donc devant le mur à plus de sa demi-largeur. Une ligne de plus le remonte, pour que son bas ne descende pas.
	panneau.position = base + Vector3(0, 4.1 + 0.12 * maxi(int(ecriteau[2]) - 2, 0), 0) + n * maxf(1.4 if d.has("grand") else 0.5, float(ecriteau[1]) + 0.1)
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
		if corps == joueur and not joueur.get("grimpe") and not joueur.get("mene"):      # il passe au-dessus de la porte, ou devant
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
## L'écriteau d'une porte : la taille de ses lettres, celle d'un point (en mètres), la largeur au-delà de laquelle un nom se plie,
## et les petits mots sur lesquels une ligne ne finit pas.
const TAILLE_ECRITEAU := 40
const POINT_ECRITEAU := 0.006
const PLI_ECRITEAU := 1.7
const PETITS_MOTS := ["de", "des", "du", "la", "le", "les", "à", "au", "aux", "et", "en", "sur", "sous"]


## L'écriteau d'une porte : « Entrer », puis le nom du lieu s'il en porte un. Rend [le texte, sa demi-largeur en mètres, ses lignes].
## Un nom large se plie en deux lignes, les plus égales possible, sans finir la première sur un petit mot
## (« Château / des Ponts-de-Cé », pas « Château des / Ponts-de-Cé »).
static func ecriteau_de_porte(nom: String) -> Array:
	var police := ThemeDB.get_project_theme().default_font if ThemeDB.get_project_theme() != null else ThemeDB.fallback_font
	var lignes := PackedStringArray(["Entrer"])
	if nom != "":
		var mots := nom.split(" ", false)
		var mieux := nom
		if _large_d_ecriteau(police, nom) > PLI_ECRITEAU and mots.size() > 1:
			var cout := INF
			for k in range(1, mots.size()):
				var haut := " ".join(mots.slice(0, k))
				var bas := " ".join(mots.slice(k))
				var c := maxf(_large_d_ecriteau(police, haut), _large_d_ecriteau(police, bas)) + (0.8 if PETITS_MOTS.has(mots[k - 1].to_lower()) else 0.0)
				if c < cout:
					cout = c
					mieux = haut + "\n" + bas
		lignes.append_array(mieux.split("\n"))
	var demi := 0.0
	for ligne in lignes:
		demi = maxf(demi, _large_d_ecriteau(police, ligne) * 0.5)
	return ["\n".join(lignes), demi, lignes.size()]


static func _large_d_ecriteau(police: Font, ecrit: String) -> float:
	return police.get_string_size(ecrit, HORIZONTAL_ALIGNMENT_LEFT, -1, TAILLE_ECRITEAU).x * POINT_ECRITEAU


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
		if corps == joueur and not joueur.get("grimpe") and not joueur.get("mene"):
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


## `message` : ce qui se lit dans le noir, à la place du nom du lieu ; `pause` : le temps de le lire.
func entrer(id: String, message := "", pause := 0.3) -> void:
	if occupe or desactive or dedans != "" or not portes.has(id):
		return
	if portes[id].has("haut"):
		passage(portes[id], true)
		return
	occupe = true
	await _fondu(1.0, message if message != "" else "Chargement…\n%s" % portes[id]["nom"])
	entrer_direct(id)
	await get_tree().create_timer(pause).timeout
	await _fondu(0.0, "")
	occupe = false


func sortir() -> void:
	if occupe or desactive or dedans == "":
		return
	if verrou != "":
		principal.histoire.logis.retenir(verrou)
		return
	occupe = true
	await _fondu(1.0, Repliques.d_abord("interieurs/dehors", DEHORS))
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
	ne_garder_que(id)
	dedans = id
	joueur.set("plafond", 1.84 if float((pieces[id].get_meta("fiche") as Dictionary)["hauteur"]) < 2.6 else INF)
	_clarte_de_la_salle()
	joueur.velocity = Vector3.ZERO
	joueur.global_position = (pieces[id] as Node3D).position + Vector3(3.0, 0.3, (pieces[id] as Node3D).get_meta("milieu"))
	_regarder(Vector3.RIGHT)
	regler_heure(id)
	entre.emit(id)


func sortir_direct(teleporter: bool) -> void:
	if dedans == "dessous":
		principal.histoire.dessous.sortir_direct()
		return
	ne_garder_que("")
	var ou := dedans
	dedans = ""
	joueur.set("plafond", INF)
	_montrer_ville(true)
	if teleporter:
		joueur.velocity = Vector3.ZERO
		joueur.global_position = retour
		# Une porte sans mur derrière (celle d'un tram) dit elle-même où regarder : la caméra se logerait dans la voiture.
		var vers: Array = portes[ou].get("regard", [portes[ou]["nx"], portes[ou]["nz"]])
		_regarder(Vector3(vers[0], 0, vers[1]))
	sorti.emit(ou)


## Une seule salle à la fois : les autres sont cachées et mises en sommeil. Leurs murs, leurs meubles et leur porte de sortie
## ne comptent plus. Toutes les salles sont bâties à la même altitude, chacune à l'aplomb de sa porte : celles de deux
## monuments voisins (la Trinité et le Ronceray) se recouvrent là-haut, et l'une barrait l'autre de murs qu'on ne voyait pas.
func ne_garder_que(id: String) -> void:
	for cle in pieces:
		var piece := pieces[cle] as Node3D
		piece.visible = cle == id
		if piece.has_meta("fiche"):          # une salle bâtie ici ; le dessous de la ville s'occupe de lui-même
			piece.process_mode = Node.PROCESS_MODE_INHERIT if cle == id else Node.PROCESS_MODE_DISABLED


## La porte est dans le dos du roi : on voit la pièce où il entre, ou la rue qu'il retrouve.
func _regarder(vers: Vector3) -> void:
	joueur.set("lacet", atan2(-vers.x, -vers.z))
	var corps := joueur.get("corps_visuel") as Node3D
	if corps:
		corps.rotation.y = atan2(-vers.x, -vers.z)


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
		principal.appliquer_ambiance()
	else:
		_brume = env.fog_enabled
		_brume_volume = env.volumetric_fog_enabled
		env.fog_enabled = false
		env.volumetric_fog_enabled = false
		env.ambient_light_color = Color(0.92, 0.86, 0.78)
		env.ambient_light_energy = 0.62
		if principal.halos:
			principal.halos.visible = false


## L'heure ou le temps changent alors que le roi est dans une salle : la ville, dehors, a repris sa brume et sa lumière.
func heure_changee() -> void:
	if dedans != "":
		_montrer_ville(false)
		_clarte_de_la_salle()
		regler_heure(dedans)
	if dedans == "dessous":
		principal.histoire.dessous.eclairer()


func _clarte_de_la_salle() -> void:
	if (pieces[dedans] as Node3D).has_meta("clarte"):
		(principal.env as Environment).ambient_light_energy = (pieces[dedans] as Node3D).get_meta("clarte")


## La brume épaisse des PC se règle dans le menu, même d'ici ; elle n'entre pas dans les salles. Vrai si on est dedans.
func brume_volume(oui: bool) -> bool:
	_brume_volume = oui
	return dedans != ""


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


# --- Lire un cartel --------------------------------------------------------------

## Sur sa plaque, un cartel se lit de tout près. Dans le casque, on se penche ; à l'écran, la caméra reste derrière le roi
## et les lettres sont trop petites. Quand le roi s'arrête devant un cartel, tourné vers lui, le texte s'affiche donc
## en grand, en haut de l'image. Il s'efface dès que le roi se détourne ou s'en va.
const LIRE_DE := 1.75        # du roi à la plaque, en mètres, pour que le texte vienne
const LACHER_A := 2.2        # et pour qu'il s'en aille

var _lecture: PanelContainer
var _lu := -1                # le rang, dans la fiche de la salle, du cartel affiché ; -1 : aucun


func _creer_lecture() -> void:
	var couche := CanvasLayer.new()
	couche.layer = 2             # par-dessus les jauges, sous les dialogues et les menus
	add_child(couche)
	_lecture = PanelContainer.new()
	_lecture.add_theme_stylebox_override("panel", Apparence.parchemin(Vector2(40, 24)))
	_lecture.anchor_left = 0.5
	_lecture.anchor_right = 0.5
	_lecture.offset_top = 104.0
	_lecture.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_lecture.custom_minimum_size.x = 380.0
	_lecture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_lecture.modulate.a = 0.0
	_lecture.visible = false
	couche.add_child(_lecture)
	var colonne := Papeterie.colonne(4)
	_lecture.add_child(colonne)
	for k in 2:
		var l := Papeterie.titre("", 32, Apparence.BORDEAUX, false) if k == 0 else Papeterie.texte("", 25, Apparence.ENCRE, false)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		colonne.add_child(l)
		if k == 0:
			colonne.add_child(Apparence.filet())


## Le titre du cartel que le roi a sous les yeux, ou rien.
func cartel_lu() -> String:
	var piece := pieces.get(dedans) as Node3D
	return String(piece.get_meta("fiche")["cartels"][_lu][4]) if _lu >= 0 and piece != null else ""


## Choisit le cartel à lire : le plus proche de ceux dont le roi est du bon côté, à portée et tourné vers la plaque.
## Celui qu'il lit déjà se garde un peu plus longtemps, pour que le texte ne clignote pas à la limite.
func _lire(delta: float) -> void:
	var rang := -1
	var piece := pieces.get(dedans) as Node3D
	var cartels: Array = (piece.get_meta("fiche") as Dictionary).get("cartels", []) if piece != null and piece.has_meta("fiche") else []
	if not cartels.is_empty() and not occupe and not Casque.actif() and not (principal.get("histoire") != null and principal.histoire.occupe()):
		var corps := joueur.get("corps_visuel") as Node3D
		var cap := corps.rotation.y if corps else float(joueur.get("lacet"))
		var devant := Vector2(-sin(cap), -cos(cap))
		var ici := joueur.global_position - piece.position
		var mieux := INF
		for i in cartels.size():
			var c: Array = cartels[i]
			if absf(float(c[1]) - 0.95 - ici.y) > 1.6:          # il est à un autre étage
				continue
			var vers := Vector2(float(c[0]) - ici.x, float(c[2]) - ici.z)
			var d := vers.length()
			var tenu := i == _lu
			if d < mieux and d < (LACHER_A if tenu else LIRE_DE) and vers.dot(Vector2(sin(float(c[3])), cos(float(c[3])))) < -0.25 * d \
					and devant.dot(vers) > (0.1 if tenu else 0.5) * d:
				mieux = d
				rang = i
	if rang >= 0 and rang != _lu:
		var colonne := _lecture.get_child(0)
		(colonne.get_child(0) as Label).text = String(cartels[rang][4])
		(colonne.get_child(2) as Label).text = String(cartels[rang][5])
	_lu = rang
	_lecture.modulate.a = move_toward(_lecture.modulate.a, 1.0 if _lu >= 0 else 0.0, delta * 5.0)
	_lecture.visible = _lecture.modulate.a > 0.01


# --- Construction des pièces ---------------------------------------------------

## Les salles sortent de l'atelier (outils/blender/salles.py) : un maillage, une image de lumière et une fiche chacune.
const DOSSIER := "res://salles/"
## Les salles ne reçoivent pas les lampes : leur lumière est déjà peinte. Elles vivent sur leur propre couche.
const COUCHE := 1 << 18
## Force de la lumière du jour et de celle des lampes, selon l'heure dans la ville.
const JOUR := [Vector3(1.0, 1.0, 1.0), Vector3(0.80, 0.55, 0.44), Vector3(0.05, 0.07, 0.14)]
const LAMPES := [Vector3(0.55, 0.55, 0.55), Vector3(0.95, 0.95, 0.95), Vector3(1.0, 1.0, 1.0)]
const LAMPES_AMIES := [Vector3(0.40, 0.40, 0.40), Vector3(0.85, 0.85, 0.85), Vector3(1.0, 1.0, 1.0)]
## L'éclat d'un visage : jamais au-delà, sinon la peau devient du papier. Chez les amis, la caméra est tout près.
const ECLAT := 1.12
const ECLAT_AMI := 0.64
## Ce qui reste du jour aux fenêtres quand il pleut.
const PLUVIEUX := Vector3(0.62, 0.68, 0.78)

static var _fiches := {}


static func fiches() -> Dictionary:
	if _fiches.is_empty():
		_fiches = JSON.parse_string(FileAccess.get_file_as_string(DOSSIER + "salles.json"))
	return _fiches


## Le nom de la salle dans l'atelier : une boutique porte le nom de son métier.
func _salle_de(id: String) -> String:
	return String(portes[id].get("type", "boutique")) if id.begins_with("commerce") else id


## Un objet de l'atelier, avec sa lumière : une salle entière, un pan de rideau, le guéridon du prologue.
static func objet(nom: String, part_ombre := 0.0) -> MeshInstance3D:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/salle.gdshader")
	if ResourceLoader.exists(DOSSIER + nom + ".png"):       # un petit objet a toute sa lumière aux sommets
		m.set_shader_parameter("lumiere", load(DOSSIER + nom + ".png"))
	m.set_shader_parameter("part_ombre", part_ombre)
	m.set_shader_parameter("finesse", 1.0 if Qualite.actuel() != Qualite.BASSE else 0.0)
	var mi := MeshInstance3D.new()
	mi.mesh = load(DOSSIER + nom + ".res")
	mi.material_override = m
	mi.layers = COUCHE
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


func _construire(id: String) -> Node3D:
	var nom := _salle_de(id)
	var fiche: Dictionary = fiches()[nom]
	var piece := Node3D.new()
	piece.name = "Interieur_%s" % id
	var milieu := float(fiche["milieu"])
	piece.set_meta("milieu", milieu)
	piece.set_meta("fiche", fiche)
	var ombres: bool = Qualite.reglages()["ombres"]
	var mi := objet(nom, 0.42 if ombres else 0.0)
	mi.name = "Salle"
	piece.set_meta("matiere", mi.material_override)
	piece.add_child(mi)
	piece.add_child(_murs_solides(fiche))
	_eclairage(piece, fiche, ombres)
	if fiche.has("flammes"):
		piece.add_child(_flammes(fiche["flammes"]))
	for v in fiche.get("verres", []):
		piece.add_child(_verre(v))
	Verrieres.poser(piece, fiche.get("verrieres", []), COUCHE, fiche.get("soleil", []))
	for g in fiche.get("gouttes", []):
		piece.add_child(Goutte.new(Vector3(g[0], g[1], g[2]), float(g[3]), float(g[4])))
	_ecrits(piece, fiche)
	dessins(piece)
	for o in fiche.get("modeles", []):
		var modele := MeshInstance3D.new()
		modele.mesh = Modeles.maillage(String(o[0]))
		modele.material_override = Equipement.matiere()
		modele.position = Vector3(o[1], o[2], o[3])
		modele.rotation.y = float(o[4])
		piece.add_child(modele)
	if id == "theatre":
		Spectacle.new().installer(piece, fiche, get_script())
	_porte_de_sortie(piece, milieu)
	return piece


## Ce qu'on lit dans la salle : les écriteaux peints aux murs, et les cartels du musée sur leur pupitre incliné.
func _ecrits(piece: Node3D, fiche: Dictionary) -> void:
	for e in fiche.get("ecriteaux", []):
		_teinter(Echoppes.ecriteau(piece, String(e[7]), Vector3(e[0], e[1], e[2]), float(e[3]), int(e[4]), Color(String(e[5])), int(e[6])))
	for c in fiche.get("cartels", []):
		var base := Basis(Vector3.UP, float(c[3])) * Basis(Vector3.RIGHT, -0.85)
		var page := page_de_cartel(String(c[4]), String(c[5]))
		var bas_du_titre: float = HAUT_CARTEL - maxf(80.0, page["titre"][0] * page["titre"][1]) * POINT_CARTEL
		for k in 2:
			var bloc: Array = page[["titre", "corps"][k]]
			var l := Echoppes.ecriteau(piece, String(bloc[2]), Vector3.ZERO, 0.0, 40, [Color(0.42, 0.12, 0.16), Color(0.20, 0.17, 0.26)][k])
			l.font = ThemeDB.get_project_theme().default_font       # la police même qui a servi à mesurer la page
			l.font_size = bloc[0]
			l.pixel_size = POINT_CARTEL
			l.vertical_alignment = VERTICAL_ALIGNMENT_TOP if k == 1 else VERTICAL_ALIGNMENT_BOTTOM
			l.transform = Transform3D(base, Vector3(c[0], c[1], c[2]) + base * Vector3(0, bas_du_titre - (0.02 if k == 1 else 0.0), 0.003))
			_teinter(l)


## La plaque d'un cartel fait 60 cm sur 38. On y écrit en points de 1,05 mm, sur 520 points de large au plus ;
## le haut du titre est à 17,6 cm au-dessus du milieu de la plaque, le bas du texte à 17,6 cm au-dessous.
const POINT_CARTEL := 0.00105
const LARGE_CARTEL := 520.0
const HAUT_CARTEL := 0.176
const TITRES_CARTEL := [80, 72, 64, 58]
## Les essais pour le texte, du plus beau au moins beau : [taille, coulé ou non]. Non coulé : avec ses retours à la ligne.
const CORPS_CARTEL := [[50, false], [46, false], [50, true], [46, true], [42, false], [42, true]]


## Met un cartel en page. Renvoie { "titre": bloc, "corps": bloc, "tient": oui ou non },
## où un bloc est [taille des lettres, nombre de lignes, texte à écrire, coupé en lignes].
## Le titre tient sur une ligne, en plus petit s'il est long ; trop long, il se plie en lignes égales.
## Le texte garde ses retours à la ligne si chaque ligne tient ; sinon il coule en un pavé (`_pave_de_cartel`).
## Les lettres rapetissent jusqu'à ce que tout tienne sur la plaque.
static func page_de_cartel(titre: String, texte: String) -> Dictionary:
	var police: Font = ThemeDB.get_project_theme().default_font
	var page := {"titre": _pave_de_cartel(police, titre, TITRES_CARTEL[-1]), "tient": false}
	for t: int in TITRES_CARTEL:
		if police.get_string_size(titre, HORIZONTAL_ALIGNMENT_LEFT, -1, t).x <= LARGE_CARTEL:
			page["titre"] = [t, 1, titre]
			break
	var place: float = 2.0 * HAUT_CARTEL / POINT_CARTEL - maxf(80.0, page["titre"][0] * page["titre"][1]) - 19.0   # ce qui reste au texte
	var lignes := texte.split("\n")
	var coule := " ".join(lignes)
	for essai: Array in CORPS_CARTEL:
		var t: int = essai[0]
		var bloc := [t, lignes.size(), texte]
		if essai[1]:
			bloc = _pave_de_cartel(police, coule, t)
		elif Array(lignes).any(func(l: String) -> bool: return police.get_string_size(l, HORIZONTAL_ALIGNMENT_LEFT, -1, t).x > LARGE_CARTEL):
			continue                                                     # une ligne est trop longue pour être gardée telle quelle
		if bloc[0] * bloc[1] <= place:
			page["corps"] = bloc
			page["tient"] = page["titre"][1] <= 2
			return page
	page["corps"] = _pave_de_cartel(police, coule, CORPS_CARTEL[-1][0])
	return page


## Un texte coulé en pavé : aussi peu de lignes que la plaque le permet, puis les coupes les plus heureuses pour ce nombre
## de lignes (`_cout_de_ligne`). On ne coupe qu'aux espaces : jamais à un trait d'union, ni devant un deux-points, un point
## d'interrogation ou un guillemet fermant, ni après un guillemet ouvrant. Renvoie un bloc.
static func _pave_de_cartel(police: Font, ecrit: String, taille: int) -> Array:
	var mots := PackedStringArray()
	var colle := false
	for mot: String in ecrit.split(" ", false):
		if mots.size() > 0 and (colle or mot in [":", ";", "?", "!", "»"]):
			mots[-1] += " " + mot
		else:
			mots.append(mot)
		colle = mot == "«"
	var m := mots.size()
	if m == 0:
		return [taille, 1, ""]
	var larges: Array[float] = []
	for mot: String in mots:
		larges.append(police.get_string_size(mot, HORIZONTAL_ALIGNMENT_LEFT, -1, taille).x)
	var blanc := police.get_string_size(" ", HORIZONTAL_ALIGNMENT_LEFT, -1, taille).x
	# Le plus petit nombre de lignes : on remplit chacune tant que le mot suivant tient.
	var n := 1
	var large := 0.0
	for i in m:
		if large > 0.0 and large + blanc + larges[i] > LARGE_CARTEL:
			n += 1
			large = larges[i]
		else:
			large += (blanc if large > 0.0 else 0.0) + larges[i]
	# Puis les meilleures coupes pour ce nombre de lignes.
	# cout[k][j] : le mieux qu'on sache faire des j premiers mots en k lignes ; coupe[k][j] : où commence alors la dernière.
	var cout := []
	var coupe := []
	for k in n + 1:
		var c := []
		c.resize(m + 1)
		c.fill(INF)
		cout.append(c)
		coupe.append(c.duplicate())
	cout[0][0] = 0.0
	for k in range(1, n + 1):
		for j in range(k, m + 1):
			large = -blanc
			for i in range(j - 1, k - 2, -1):
				large += blanc + larges[i]
				if large > LARGE_CARTEL and i < j - 1:
					break
				var c: float = cout[k - 1][i] + _cout_de_ligne(mots, i, j, large)
				if c < cout[k][j]:
					cout[k][j] = c
					coupe[k][j] = i
	var lignes := PackedStringArray()
	var fin := m
	for k in range(n, 0, -1):
		var debut := int(coupe[k][fin])
		lignes.append(" ".join(mots.slice(debut, fin)))
		fin = debut
	lignes.reverse()
	return [taille, n, "\n".join(lignes)]


## Ce que coûte une ligne faite des mots i à j - 1, large de `large` points : le vide qu'elle laisse (au carré : des lignes
## égales valent mieux qu'une pleine et une creuse), moins un rien si elle finit sur une ponctuation, plus cher si elle
## finit sur un petit mot (« de », « Xe »), bien plus cher si elle laisse un début de phrase seul au bout,
## ou une fin de phrase seule au début.
static func _cout_de_ligne(mots: PackedStringArray, i: int, j: int, large: float) -> float:
	var c := 4.0                                                     # un mot plus large que la plaque : faute de mieux
	if large <= LARGE_CARTEL:
		c = (1.0 - large / LARGE_CARTEL) * (1.0 - large / LARGE_CARTEL)
	if j < mots.size():
		var dernier := mots[j - 1]
		if dernier.right(1) in [".", ",", ":", ";", "!", "?", "»"]:
			c -= 0.02
		elif dernier.length() <= 2:
			c += 0.04
		if j - 2 >= i and mots[j - 2].right(1) in [".", "!", "?"]:
			c += 0.15
	if i > 0 and j - i > 1 and mots[i].right(1) in [".", "!", "?"]:
		c += 0.10
	return c


## Ce qui est dessiné à la main et accroché aux murs chez les amis du roi : cartes, poèmes, portraits, partitions
## (outils/logis/dessins.py). Un seul maillage par salle. `a_la_place` : { un dessin : celui qui le remplace }.
func dessins(piece: Node3D, a_la_place := {}) -> void:
	var fiche: Dictionary = piece.get_meta("fiche")
	if not fiche.has("dessins"):
		return
	var nom := _salle_de(String(piece.name).trim_prefix("Interieur_"))
	var ou: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DOSSIER + "dessins.json"))[nom]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for d in fiche["dessins"]:
		var r: Array = ou[a_la_place.get(d[0], d[0])]
		var o := Vector3(d[1], d[2], d[3])
		var u := Vector3(d[4], d[5], d[6])
		var v := Vector3(d[7], d[8], d[9])
		var coins := [[o, Vector2(r[0], r[3])], [o + u, Vector2(r[2], r[3])], [o + u + v, Vector2(r[2], r[1])], [o + v, Vector2(r[0], r[1])]]
		for k in [0, 1, 2, 0, 2, 3]:
			st.set_uv(coins[k][1])
			st.add_vertex(coins[k][0])
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m.albedo_texture = load(DOSSIER + "dessins_%s.png" % nom)
	var mi: MeshInstance3D = piece.get_node_or_null("Dessins")
	if mi == null:
		mi = MeshInstance3D.new()
		mi.name = "Dessins"
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		piece.add_child(mi)
	mi.mesh = st.commit()
	mi.material_override = m


func _teinter(l: Label3D) -> void:
	l.set_meta("teinte", l.modulate)


## Les murs, le sol, le plafond et les meubles, en formes simples : on ne traverse rien, et rien n'accroche.
func _murs_solides(fiche: Dictionary) -> StaticBody3D:
	var corps := StaticBody3D.new()
	corps.collision_layer = 1
	var contour: Array = fiche["contour"]
	var h := float(fiche["hauteur"])
	var bas := Vector2(INF, INF)
	var haut := Vector2(-INF, -INF)
	var coins := PackedVector2Array()
	for p in contour:
		coins.append(Vector2(p[0], p[1]))
	for i in coins.size():
		var a := coins[i]
		var b := coins[(i + 1) % coins.size()]
		bas = bas.min(a)
		haut = haut.max(a)
		var d := (b - a).normalized()
		var dehors := Vector2(d.y, -d.x)          # le contour tourne de +x vers +z
		# Dans un angle rentrant, un mur dépasse de 50 cm pour bien fermer le coin ; à un angle saillant (le bord d'un passage),
		# il s'arrête net, sinon il barrerait la salle d'un bout de mur qu'on ne voit pas.
		var avant := 0.5 if (a - coins[i - 1]).cross(b - a) > 0.0 else 0.0
		var apres := 0.5 if (b - a).cross(coins[(i + 2) % coins.size()] - b) > 0.0 else 0.0
		var c := (a + b) * 0.5 + dehors * 0.25 + d * (apres - avant) * 0.5
		_bloc(corps, Vector3(c.x, h * 0.5, c.y), Vector3(a.distance_to(b) + avant + apres, h + 1.0, 0.5), atan2(-d.y, d.x))
	var milieu := (bas + haut) * 0.5
	var taille := haut - bas
	_bloc(corps, Vector3(milieu.x, -0.25, milieu.y), Vector3(taille.x + 1.0, 0.5, taille.y + 1.0), 0.0)
	_bloc(corps, Vector3(milieu.x, h + 0.25, milieu.y), Vector3(taille.x + 1.0, 0.5, taille.y + 1.0), 0.0)
	for s in fiche.get("solides", []):
		if se_monte(s, fiche["solides"]):
			_estrade(corps, Vector3(s[0], s[1], s[2]), Vector3(s[3], s[4], s[5]), float(s[6]))
			continue
		_bloc(corps, Vector3(s[0], s[1], s[2]), Vector3(s[3], s[4], s[5]), float(s[6]))
	for r in fiche.get("rampants", []):          # sous un toit en pente, la caméra ne passe pas entre les ardoises
		_bloc(corps, Vector3(r[0], r[1], r[2]), Vector3(r[3], r[4], r[5]), 0.0).rotation.x = float(r[6])
	for r in fiche.get("rampes", []):            # un escalier : une planche en pente, on le monte à pied
		var pied := Vector3(r[0], r[1], r[2])
		var tete := Vector3(r[3], r[4], r[5])
		var le_long := (tete - pied).normalized()
		var travers := Vector3.UP.cross(le_long).normalized()
		var dessus := le_long.cross(travers)
		_bloc(corps, (pied + tete) * 0.5 - dessus * 0.2, Vector3(r[6], 0.4, pied.distance_to(tete)), 0.0).basis = Basis(travers, dessus, le_long)
	for v in fiche.get("vis", []):               # un escalier à vis : sa pente tourne autour du noyau
		_vis(corps, v)
	for c in fiche.get("colonnes", []):
		var forme := CollisionShape3D.new()
		var rond := CylinderShape3D.new()
		rond.radius = c[3]
		rond.height = c[4]
		forme.shape = rond
		forme.position = Vector3(c[0], float(c[1]) + float(c[4]) * 0.5, c[2])
		corps.add_child(forme)
	return corps


## Un escalier à vis : une rampe sans marches, une tranche tous les six degrés, solide dessus comme dessous.
## `v` : l'axe (x, z), les deux rayons, les deux angles, les deux hauteurs (voir atelier.vis).
## La rampe est aussi coupée en anneaux étroits : d'un seul tenant, la moitié de ses facettes serait trop raide pour le roi.
func _vis(corps: StaticBody3D, v: Array) -> void:
	var tranches := maxi(2, ceili(absf(float(v[5]) - float(v[4])) / deg_to_rad(6.0)))
	var anneaux := maxi(1, ceili((float(v[3]) - float(v[2])) / 0.2))
	var place := func(i: int, k: int) -> Vector3:
		var t := float(i) / tranches
		var a := lerpf(v[4], v[5], t)
		var r := lerpf(v[2], v[3], float(k) / anneaux)
		return Vector3(float(v[0]) + cos(a) * r, lerpf(v[6], v[7], t), float(v[1]) + sin(a) * r)
	var faces := PackedVector3Array()
	for i in tranches:
		for k in anneaux:
			var a: Vector3 = place.call(i, k)
			var b: Vector3 = place.call(i, k + 1)
			var c: Vector3 = place.call(i + 1, k + 1)
			var d: Vector3 = place.call(i + 1, k)
			faces.append_array([a, b, c, a, c, d])
	var surface := ConcavePolygonShape3D.new()
	surface.backface_collision = true
	surface.set_faces(faces)
	var forme := CollisionShape3D.new()
	forme.shape = surface
	corps.add_child(forme)


## Une large marche basse, posée par terre ou sur une autre : le roi y monte à pied.
static func se_monte(s: Array, solides: Array) -> bool:
	if float(s[4]) > ESTRADE or minf(s[3], s[5]) < 2.0:
		return false
	var bas := float(s[1]) - float(s[4]) * 0.5
	if bas + float(s[4]) <= ESTRADE:
		return true
	for o: Array in solides:
		var dessous := absf(float(o[1]) + float(o[4]) * 0.5 - bas) < 0.03 and minf(o[3], o[5]) >= minf(s[3], s[5])
		if dessous and bas <= ESTRADE and Vector2(o[0], o[2]).distance_to(Vector2(s[0], s[2])) < maxf(o[3], o[5]) * 0.5:
			return true
	return false


## L'estrade d'un chœur : ses bords descendent en pente douce, le roi y monte au lieu de buter sur la marche.
func _estrade(corps: StaticBody3D, centre: Vector3, taille: Vector3, angle: float) -> void:
	var dessus := centre.y + taille.y * 0.5
	var bas := maxf(centre.y - taille.y * 0.5, 0.0)
	var pente := (dessus - bas) * 4.0
	var coins := PackedVector3Array()
	for sx in [-0.5, 0.5]:
		for sz in [-0.5, 0.5]:
			coins.append(Vector3(sx * taille.x, dessus, sz * taille.z))
			coins.append(Vector3(sx * (taille.x + pente), bas - 0.02, sz * (taille.z + pente)))
	var forme := CollisionShape3D.new()
	var socle := ConvexPolygonShape3D.new()
	socle.points = coins
	forme.shape = socle
	forme.position = Vector3(centre.x, 0.0, centre.z)
	forme.rotation.y = angle
	corps.add_child(forme)


func _bloc(corps: StaticBody3D, centre: Vector3, taille: Vector3, angle: float) -> CollisionShape3D:
	var forme := CollisionShape3D.new()
	var boite := BoxShape3D.new()
	boite.size = taille
	forme.shape = boite
	forme.position = centre
	forme.rotation.y = angle
	corps.add_child(forme)
	return forme


## Ce qui éclaire les personnages : une lumière d'ensemble, la seule à faire de l'ombre, et les lampes toutes proches.
func _eclairage(piece: Node3D, fiche: Dictionary, ombres: bool) -> void:
	var jour := DirectionalLight3D.new()
	jour.name = "Jour"
	var vers: Array = fiche.get("soleil", [0.5, -0.8, 0.25])
	jour.look_at_from_position(Vector3.ZERO, Vector3(vers[0], vers[1], vers[2]), Vector3.UP if absf(float(vers[1])) < 0.95 else Vector3.RIGHT)
	jour.shadow_enabled = ombres
	jour.shadow_bias = 0.03
	jour.shadow_normal_bias = 0.6
	jour.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	jour.directional_shadow_max_distance = 22.0
	jour.light_energy = 0.7
	if not ombres:
		jour.light_cull_mask = 0xFFFFF & ~COUCHE
	piece.add_child(jour)
	for l in fiche.get("lampes", []):
		var o := OmniLight3D.new()
		o.position = Vector3(l[0], l[1], l[2])
		o.omni_range = l[4]
		o.light_energy = l[3]
		o.light_color = Color(String(l[5]))
		o.light_cull_mask = 0xFFFFF & ~COUCHE
		o.set_meta("groupe", l[6])
		piece.add_child(o)


## Les flammes des bougies et du feu : une petite image tournée vers l'œil, stable, à peine vivante.
func _flammes(liste: Array) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var q := QuadMesh.new()
	q.size = Vector2(1.0, 2.0)
	q.center_offset = Vector3(0, 0.8, 0)
	mm.mesh = q
	mm.instance_count = liste.size()
	for i in liste.size():
		var f: Array = liste[i]
		mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ONE * float(f[3])), Vector3(f[0], f[1], f[2])))
		mm.set_instance_color(i, Color(fposmod(i * 0.37, 1.0), 0, 0))
	var mi := MultiMeshInstance3D.new()
	mi.name = "Flammes"
	mi.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/flamme.gdshader")
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


## Une vitrine de verre : presque rien, un voile clair et deux reflets en biais.
func _verre(v: Array) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = Vector3(v[3], v[4], v[5])
	mi.mesh = b
	mi.position = Vector3(v[0], v[1], v[2])
	mi.material_override = preload("res://shaders/verre_salle.tres")
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


func _porte_de_sortie(piece: Node3D, milieu: float) -> void:
	var panneau := Label3D.new()
	panneau.text = "Sortir"
	panneau.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	panneau.font_size = 40
	panneau.outline_size = 10
	panneau.pixel_size = 0.004
	panneau.modulate = Color(1.0, 0.95, 0.8, 0.9)
	panneau.outline_modulate = Color(0.15, 0.1, 0.25)
	panneau.position = Vector3(0.45, 2.35, milieu)
	panneau.name = "Sortie"
	panneau.visibility_range_begin = 1.6      # la caméra passe parfois juste dessous
	panneau.add_to_group("ecriteaux")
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
		if c == joueur and not _pris():
			sortir())


## Vrai quand le roi ne marche pas de lui-même : à table, au lit ou en pleine soirée, il ne sort pas en frôlant la porte.
func _pris() -> bool:
	var h = principal.get("histoire")
	return h != null and h.get("logis") != null and (h.logis.occupe() or h.squats.occupe() or h.dessous.occupe())


## L'heure de la salle : le jour baisse aux fenêtres, les lampes prennent le relais. `jour` et `lampes` : la force de
## chacune (Vector3), pour une scène particulière ; sans eux, l'heure de la ville.
func regler_heure(id: String, jour = null, lampes = null) -> void:
	var piece: Node3D = pieces.get(id)
	if piece == null or not piece.has_meta("matiere"):
		return
	var heure := clampi(int(principal.ambiance), 0, 2)
	var fiche: Dictionary = piece.get_meta("fiche")
	var j: Vector3 = JOUR[heure] * (PLUVIEUX if bool(principal.pluie) else Vector3.ONE)
	var l: Vector3 = Vector3.ONE if fiche.get("toujours_allume", false) else LAMPES[heure]
	if fiche.has("ami"):                    # chez les amis, on voit les gens de près : les lampes baissent quand il fait jour
		l = LAMPES_AMIES[heure]
	if fiche.has("forces"):                 # sans fenêtre, ou réglée comme un spectacle : toujours la même lumière
		j = Vector3(fiche["forces"][0][0], fiche["forces"][0][1], fiche["forces"][0][2])
		l = Vector3(fiche["forces"][1][0], fiche["forces"][1][1], fiche["forces"][1][2])
	# Des planches aux fenêtres : le jour entre moins (squats.gd).
	j = j * float(piece.get_meta("voile_jour", 1.0)) if jour == null else jour
	l = l if lampes == null else lampes
	var m: ShaderMaterial = piece.get_meta("matiere")
	m.set_shader_parameter("force_jour", j)
	m.set_shader_parameter("force_lampes", l)
	piece.set_meta("force_jour", j)
	piece.set_meta("force_lampes", l)
	# L'encre n'éclaire pas : les écrits baissent avec la salle.
	var clarte := clampf(0.35 + 0.65 * sqrt(maxf(j.y, l.y)), 0.35, 1.0)
	for o in piece.get_children():
		if o is OmniLight3D and o.has_meta("groupe"):
			var k := j if String(o.get_meta("groupe")) == "jour" else l
			if not o.has_meta("force"):
				o.set_meta("force", o.light_energy)
			o.light_energy = float(o.get_meta("force")) * k.x
		elif o is Label3D and o.has_meta("teinte"):
			var t: Color = o.get_meta("teinte")
			o.modulate = Color(t.r * clarte, t.g * clarte, t.b * clarte, t.a)
		elif o is MeshInstance3D and o.name.begins_with("Rideau"):
			(o.material_override as ShaderMaterial).set_shader_parameter("force_jour", j)
			(o.material_override as ShaderMaterial).set_shader_parameter("force_lampes", l)
		elif o.name == &"Dessins":
			((o as MeshInstance3D).material_override as StandardMaterial3D).albedo_color = Color(clarte, clarte, clarte)
		elif o is Spectacle:
			o.eclairer(j, l)
	# Le rideau de Violette, les pigeons de Lucien : posés à part, ils prennent la même lumière (logis.gd).
	for o in get_tree().get_nodes_in_group("cuits"):
		((o as GeometryInstance3D).material_override as ShaderMaterial).set_shader_parameter("force_jour", j)
		((o as GeometryInstance3D).material_override as ShaderMaterial).set_shader_parameter("force_lampes", l)
	if fiche.has("verrieres"):
		Verrieres.regler(piece, j, bool(principal.pluie))
	_eclairer_personnages(1.0)
	eclairee.emit(id)


## La lumière au sol, là où se tient le roi, éclaire tous les personnages : ils s'assombrissent loin des fenêtres.
func _eclairer_personnages(vite: float) -> void:
	var piece: Node3D = pieces.get(dedans)
	if piece == null or not piece.has_meta("matiere"):
		return
	var g: Dictionary = (piece.get_meta("fiche") as Dictionary).get("clarte", {})
	if g.is_empty():
		return
	var j: Vector3 = piece.get_meta("force_jour", Vector3.ONE)
	var l: Vector3 = piece.get_meta("force_lampes", Vector3.ONE)
	var oeil: Vector3 = joueur.global_position - piece.global_position
	for etage: Dictionary in (piece.get_meta("fiche") as Dictionary).get("etages", []):
		if oeil.y > float(etage["y"]) - 0.8:
			g = etage["clarte"]
	var lum := Vector3.ZERO
	var nx := int(g["nx"])
	var nz := int(g["nz"])
	var fx := clampf(oeil.x - float(g["x"]) - 0.5, 0.0, nx - 1.001)
	var fz := clampf(oeil.z - float(g["z"]) - 0.5, 0.0, nz - 1.001)
	for a in 2:
		for b in 2:
			var poids := (fx - floorf(fx) if a else 1.0 - fx + floorf(fx)) * (fz - floorf(fz) if b else 1.0 - fz + floorf(fz))
			var i := (mini(int(fz) + b, nz - 1) * nx + mini(int(fx) + a, nx - 1)) * 3
			var tj: Array = g["jour"]
			var tl: Array = g["lampes"]
			lum += poids * (Vector3(tj[i], tj[i + 1], tj[i + 2]) * j + Vector3(tl[i], tl[i + 1], tl[i + 2]) * l)
	# Un personnage reste lisible dans le coin le plus sombre, et ne brûle pas au soleil.
	var force := clampf(sqrt(lum.dot(Vector3(0.3, 0.6, 0.1))), 0.34, float((piece.get_meta("fiche") as Dictionary).get("eclat", ECLAT_AMI if (piece.get_meta("fiche") as Dictionary).has("ami") else ECLAT)))
	var teinte := lum / maxf(maxf(lum.x, lum.y), maxf(lum.z, 0.01))
	teinte = Vector3.ONE.lerp(teinte, 0.45)
	if vite < 1.0 and piece.has_meta("force_perso"):
		force = lerpf(float(piece.get_meta("force_perso")), force, vite)
		teinte = (piece.get_meta("teinte_perso") as Vector3).lerp(teinte, vite)
	piece.set_meta("force_perso", force)
	piece.set_meta("teinte_perso", teinte)
	var fp := RenderingServer.get_current_rendering_method() == "forward_plus"
	var env: Environment = principal.env
	env.ambient_light_color = Color(teinte.x * 0.94, teinte.y * 0.93, teinte.z * 1.04)
	env.ambient_light_energy = force * (0.40 if fp else 0.30)
	var jour := piece.get_node("Jour") as DirectionalLight3D
	jour.light_color = Color(teinte.x, teinte.y, teinte.z)
	jour.light_energy = force * (0.92 if fp else 0.70)


func _process(delta: float) -> void:
	if dedans != "":
		_eclairer_personnages(clampf(delta * 5.0, 0.0, 1.0))
	_lire(delta)
