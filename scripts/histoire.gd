extends Node3D
## L'histoire du jeu, « René, ça déraille ! » : quêtes, personnages à qui parler, repères à
## atteindre, journal et sauvegarde. Les textes sont dans donnees/histoire.json.
##
## E (ou X à la manette, bouton « Parler » sur téléphone) : parler au personnage proche.
## J (ou Select à la manette, bouton « Journal ») : ouvrir le journal des quêtes.
## `-- --nouvelle-partie` : efface la sauvegarde au lancement.
##
## Les touches 1 à 9 (visite libre) ne valident rien : seuls la marche jusqu'à un losange
## doré et les dialogues font avancer une quête.

const DONNEES := "res://donnees/histoire.json"
const Perso := preload("res://scripts/personnage.gd")
const Dialogue := preload("res://scripts/dialogue.gd")
const Cinematique := preload("res://scripts/cinematique.gd")
const Epreuve := preload("res://scripts/epreuve.gd")
const Sons := preload("res://scripts/sons.gd")
const Survie := preload("res://scripts/survie.gd")
const Domaine := preload("res://scripts/domaine.gd")
const Sommets := preload("res://scripts/sommets.gd")
const Tas := preload("res://scripts/maillage.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Reseau := preload("res://scripts/reseau.gd")
const Relief := preload("res://scripts/relief.gd")
const SCHEMA := 1
const PORTEE := 3.2
const RAYON_REPERE := 6.0
const CASE_LIGNES := 40.0
## Tonton Griotte tient boutique entre deux murs, au fond d'une cour au nord du Ralliement.
## Son bric-à-brac est posé par trafic.gd.
const IMPASSE := Vector3(317.2, 0.0, -190.6)
const ENTREE_IMPASSE := Vector3(311.5, 0.0, -196.0)
## Plus petit massif (échelle du modèle) où un roi tient accroupi.
const MASSIF_ASSEZ_GRAND := 0.72

## Mis à vrai par le test des collisions, qui n'a pas besoin de l'histoire.
static var desactive := false
## Fichier de sauvegarde ; les tests automatiques en utilisent un autre.
static var fichier := "user://sauvegarde.json"

var principal: Node3D
var joueur: CharacterBody3D
var interieurs: Node3D
var donnees := {}
var dialogue: Dialogue
var epreuve: Epreuve
var survie: Survie
var domaine: Domaine
var sommets: Sommets
var pret := false

# État sauvegardé.
var quetes := {}      # id -> "active" ou "finie"
var faits := {}       # "Q01.parler_pixel" -> vrai, "Q01.reperes.statue" -> vrai
var drapeaux := {}
var objets := {}
var vus := {}        # sortes de curiosités déjà examinées

var pnj := {}         # id -> Node3D
var lieux := {}       # id -> Vector3 (repères et cibles des objectifs)
var balises := {}     # id -> MeshInstance3D
var proche := ""
var orientations := {}  # id -> angle (personnages qui ne se tournent pas vers le joueur)
var grille := {}         # case de 8 m -> liste de [sorte, position, angle]
var quartiers := {}      # quartiers du sud en place : case -> ce qu'on y a rangé dans la grille
var _notes: Variant = null      # ce qu'on range pour un quartier, afin de pouvoir l'oublier
var _segments := {}      # sorte de ligne -> {case de 40 m -> [[début, fin]]}
var curiosite := []   # [sorte, position, passant ou null] à portée, ou vide
var _tour := {}       # sorte -> numéro de la prochaine réplique
var papiers: CPUParticles3D
var reputation := 0  # Q03 : ce que la place pense du roi (sans effet bloquant)
var ecran_studio: Label3D
var _site_guichet := Vector3.INF
var _compteurs := {}  # passant (Mobile) -> Label3D de ses abonnés
var _via_porte := {}  # cibles montrées par la porte de leur bâtiment (le personnage est dedans)
var _prochain_faux := 0.0
var _epreuve_voulue := ""
## Le tram ou le bus arrêté à portée : on peut y monter (scripts/transports.gd).
var vehicule_proche: Object = null
## Le tram, le bus ou le taxi où voyage le roi, ou null.
var a_bord: Object:
	get:
		return survie.transports.a_bord if survie and survie.transports else null
var _piece_vue := ""
var _agite := false        # poursuite ou combat : le rappel des touches laisse la place
var _temps := 0.0
var _derniere_sauvegarde := 0.0

var couche: CanvasLayer
var panneau_objectif: Label
var invite: Label
var bandeau: Label
var journal: PanelContainer
var texte_journal: Label
var _defile_journal: ScrollContainer
var bouton_parler: Button
var doigts: CanvasLayer    # les commandes tactiles, ou rien sur PC
var _action := ""          # ce que ferait la touche E ici
var _pas_avant := 0.0      # sur un téléphone, un appui de trop à la fin d'un dialogue ne le relance pas
var bouton_nouvelle: Button
var losanges := {}    # id -> Label
var camera_dialogue: Camera3D
var aide_voulue := false
var noms_caches := false  # touche N : cacher les noms des lieux et les losanges


## Vrai si la sauvegarde contient ce drapeau (lu avant même de créer l'histoire).
static func sauvegarde_a(drapeau: String) -> bool:
	var s := _lire_sauvegarde()
	return (s.get("drapeaux", {}) as Dictionary).has(drapeau)


static func _lire_sauvegarde() -> Dictionary:
	for chemin in [fichier, fichier + ".bak"]:
		if not FileAccess.file_exists(chemin):
			continue
		var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(chemin))
		if lu is Dictionary and int((lu as Dictionary).get("schema", 0)) == SCHEMA:
			return lu
	return {}


static func effacer_sauvegarde() -> void:
	for chemin in [fichier, fichier + ".bak", fichier + ".tmp"]:
		if FileAccess.file_exists(chemin):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(chemin))


func preparer(p_principal: Node3D, p_joueur: CharacterBody3D, p_interieurs: Node3D) -> void:
	principal = p_principal
	joueur = p_joueur
	interieurs = p_interieurs
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))
	if not (lu is Dictionary):
		push_warning("Histoire : donnees/histoire.json illisible.")
		return
	donnees = lu
	dialogue = Dialogue.new()
	add_child(dialogue)
	dialogue.effet.connect(_effet)
	dialogue.condition = _condition
	dialogue.termine.connect(_fin_dialogue)
	epreuve = Epreuve.new()
	add_child(epreuve)
	epreuve.habiller(Survie.theme_boutons())
	epreuve.finie.connect(_fin_epreuve)
	survie = Survie.new()
	add_child(survie)
	survie.preparer(self, joueur)
	domaine = Domaine.new()
	domaine.name = "Domaine"
	add_child(domaine)
	domaine.preparer(self, joueur)
	sommets = Sommets.new()
	sommets.name = "Sommets"
	add_child(sommets)
	sommets.preparer(self, joueur)
	dialogue.montants = survie.transports.montants
	_interface()
	couche.visible = false
	_demarrer()


func _demarrer() -> void:
	# Deux images d'attente : les murs de la ville doivent exister pour chercher des places libres.
	await get_tree().physics_frame
	await get_tree().physics_frame
	if not is_inside_tree():
		return
	_placer_lieux()
	var s := _lire_sauvegarde()
	quetes = s.get("quetes", {})
	faits = s.get("faits", {})
	drapeaux = s.get("drapeaux", {})
	objets = s.get("objets", {})
	vus = s.get("curiosites", {})
	reputation = int(s.get("reputation", 0))
	survie.charger(s.get("survie", {}))
	survie.transports.installer()
	_ranger_curiosites()
	var cine := principal.get_node_or_null("Cinematique")
	if cine == null:
		var pos: Array = s.get("position", [])
		if pos.size() == 3:
			var ou := Vector3(pos[0], pos[1], pos[2])
			# Les parties d'avant la v36 se passaient dans une ville toute plate.
			joueur.global_position = Relief.au_sol(ou, maxf(ou.y - Relief.hauteur(ou.x, ou.z), 0.1))
			joueur.set("lacet", float(s.get("lacet", 0.0)))
			principal.arriver()
		else:
			_au_reveil()
		joueur.velocity = Vector3.ZERO
	else:
		await cine.tree_exited
		if not is_inside_tree():
			return
	drapeaux["intro_vue"] = true
	if quetes.is_empty():
		quetes["Q01"] = "active"
	_creer_pnj()
	pret = true
	print("Histoire prête : quête en cours %s" % quete_active())
	_alleger(false)
	couche.visible = true
	_rafraichir()
	if doigts and not drapeaux.has("tactile_vu"):
		drapeaux["tactile_vu"] = true
		doigts.montrer_aide()
	if not drapeaux.has("bourse_vue"):
		drapeaux["bourse_vue"] = true
		annoncer(survie.bienvenue(), 7.0)
	sauvegarder()


## Place le joueur au point de réveil, face à la statue.
func _au_reveil() -> void:
	if not lieux.has("reveil"):
		return
	var p: Vector3 = lieux["reveil"]
	joueur.global_position = p
	if lieux.has("statue_centre"):
		var c: Vector3 = lieux["statue_centre"]
		joueur.set("lacet", atan2(p.x - c.x, p.z - c.z))
		(joueur.get("corps_visuel") as Node3D).rotation.y = float(joueur.get("lacet"))


# --- Lieux et personnages --------------------------------------------------------

func _placer_lieux() -> void:
	var trouve: Array = Cinematique.pres_de_la_statue(joueur, principal.get("statues") as Array)
	if trouve.is_empty():
		return
	var reveil: Vector3 = trouve[0]
	var statue: Vector3 = trouve[1]
	lieux["reveil"] = reveil
	lieux["statue_centre"] = statue
	var vers_statue := (statue - reveil)
	vers_statue.y = 0
	vers_statue = vers_statue.normalized()
	var cote := vers_statue.cross(Vector3.UP)
	lieux["pixel"] = _libre(reveil + vers_statue * 2.6 + cote * 1.6, [0.0, 1.0, 2.0, 3.0], reveil)
	lieux["statue"] = _libre(statue + (reveil - statue).normalized() * 5.0, [0.0, 1.5, 3.0], reveil)
	# Le boulevard : la voiture garée la plus proche de la statue (à plus de 15 m).
	var garees: Array = (principal.get("voitures_garees") as Array)
	var mieux := INF
	for v in garees:
		var p := Relief.au_sol(Vector3(float(v[0]), 0, float(v[1])))
		var d := p.distance_to(statue)
		if d > 15.0 and d < mieux:
			mieux = d
			lieux["carrosses"] = p
	if lieux.has("carrosses"):
		lieux["carrosses"] = _libre(lieux["carrosses"], [2.5, 3.5, 5.0, 7.0], lieux["carrosses"])
	# La porte du château : l'entrée percée dans la muraille, vue du dehors.
	var porte: Array = principal.get("porte_chateau") as Array
	if porte.size() >= 2:
		var c := Relief.au_sol(Vector3(float(porte[0]), 0, float(porte[1])))
		var dehors := (statue - c)
		dehors.y = 0
		dehors = dehors.normalized()
		lieux["porte"] = _libre(c + dehors * 9.0, [0.0, 2.0, 4.0, 6.0], c)
		lieux["agent"] = _libre(c + dehors * 6.0 + dehors.cross(Vector3.UP) * 2.5, [0.0, 1.5, 3.0, 5.0], c)
	# Devant chaque porte d'intérieur : là où mène le losange quand le personnage cherché est dedans.
	var portes: Dictionary = interieurs.get("portes")
	for id in portes:
		var d: Dictionary = portes[id]
		var n := Vector3(float(d["nx"]), 0, float(d["nz"])).normalized()
		lieux["porte_" + String(id)] = Relief.au_sol(Vector3(float(d["x"]), 0, float(d["z"])) + n * 3.5)
	_construire_guichet()
	_construire_studio()
	lieux["griotte"] = Relief.au_sol(IMPASSE)


# --- Le guichet du BAP ---------------------------------------------------------------

## Distance d'un point aux lignes d'une sorte (« tram », « route », « pieton ») de la carte ; INF au-delà
## de quarante mètres.
func _distance_lignes(p: Vector2, sorte: String) -> float:
	if not _segments.has(sorte):
		_ranger_les_lignes(sorte)
	var mieux := INF
	var ici := Vector2i(floori(p.x / CASE_LIGNES), floori(p.y / CASE_LIGNES))
	for dx in [-1, 0, 1]:
		for dz in [-1, 0, 1]:
			for s in _segments[sorte].get(ici + Vector2i(dx, dz), []):
				mieux = minf(mieux, Geometry2D.get_closest_point_to_segment(p, s[0], s[1]).distance_squared_to(p))
	return sqrt(mieux) if mieux < CASE_LIGNES * CASE_LIGNES else INF


## Range les lignes par cases, une fois pour toutes. Les rails du sud ne sont que dans le réseau de transports.
func _ranger_les_lignes(sorte: String) -> void:
	var lignes: Array = (((principal.get("ville") as Node3D).get_meta("lignes", {}) as Dictionary).get(sorte, []) as Array).duplicate()
	if sorte == "tram":
		for l in Reseau.donnees().get("tram", []):
			lignes.append(l["points"])
	var cases := {}
	for l in lignes:
		for k in range(0, (l as Array).size() - 3, 2):
			var a := Vector2(float(l[k]), float(l[k + 1]))
			var b := Vector2(float(l[k + 2]), float(l[k + 3]))
			for x in range(floori(minf(a.x, b.x) / CASE_LIGNES), floori(maxf(a.x, b.x) / CASE_LIGNES) + 1):
				for z in range(floori(minf(a.y, b.y) / CASE_LIGNES), floori(maxf(a.y, b.y) / CASE_LIGNES) + 1):
					var case := Vector2i(x, z)
					if not cases.has(case):
						cases[case] = []
					(cases[case] as Array).append([a, b])
	_segments[sorte] = cases


## Cherche autour de `centre` (le Ralliement) un emplacement dégagé, loin des rails et des rues,
## tourné vers le centre. `coins` : points de l'emprise qui doivent être libres (repère local,
## l'avant vers +z) ; `zone` : rectangle local (x, z) sans arbre ni massif ; `eviter` : liste de
## [point, distance] à tenir à l'écart. Rend [site, angle] ou un tableau vide.
func _chercher_site(centre: Vector3, coins: Array, zone: Rect2, eviter: Array) -> Array:
	# D'abord là où la place est plate ; à défaut, là où elle penche un peu.
	for penche in [0.25, 0.8]:
		var trouve := _chercher_un_site(centre, coins, zone, eviter, penche)
		if not trouve.is_empty():
			return trouve
	return []


func _chercher_un_site(centre: Vector3, coins: Array, zone: Rect2, eviter: Array, penche: float) -> Array:
	for rayon in [10.0, 14.0, 18.0, 23.0, 28.0, 34.0, 40.0, 48.0]:
		for k in 16:
			var a := TAU * k / 16.0 + 0.2
			var p := Relief.au_sol(centre + Vector3(cos(a), 0, sin(a)) * float(rayon))
			var p2 := Vector2(p.x, p.z)
			var loin := true
			for e in eviter:
				if p.distance_to(e[0]) < float(e[1]):
					loin = false
			if not loin:
				continue
			if _distance_lignes(p2, "tram") < 9.0 or _distance_lignes(p2, "route") < 9.0 or _distance_lignes(p2, "pieton") < 4.5:
				continue
			# L'emplacement regarde vers le milieu de la place.
			var face := atan2(centre.x - p.x, centre.z - p.z)
			var base := Basis(Vector3.UP, face)
			var libre := true
			var bas := p.y
			var haut := p.y
			for coin in coins:
				var q := Relief.au_sol(p + base * (coin as Vector3))
				bas = minf(bas, q.y)
				haut = maxf(haut, q.y)
				if haut - bas > penche or not joueur.call("_place_libre", q):
					libre = false
					break
			# Ni arbre ni massif dans l'emprise et ses abords.
			if libre:
				var envers := base.inverse()
				var portee := maxf(zone.size.x, zone.size.y) + 2.0
				for liste in [principal.get("arbres") as Array, principal.get("vegetation") as Array]:
					for v in liste:
						var q := Vector3(float(v[0]) - p.x, 0, float(v[1]) - p.z)
						if absf(q.x) > portee or absf(q.z) > portee:
							continue
						var local := envers * q
						if zone.has_point(Vector2(local.x, local.z)):
							libre = false
							break
					if not libre:
						break
			if libre:
				p.y = (bas + haut) * 0.5
				return [p, face]
	return []


## Cherche sur la place du Ralliement un emplacement dégagé, loin des rails et des rues,
## puis y bâtit le guichet (fictif) du Bureau des Anomalies Personnelles.
func _construire_guichet() -> void:
	var depart: Array = (principal.get("ville") as Node3D).get_meta("depart", [0, 0])
	var centre := Relief.au_sol(Vector3(float(depart[0]), 0, float(depart[1])))
	var coins := [Vector3.ZERO, Vector3(4.2, 0, -2.0), Vector3(-4.2, 0, -2.0), Vector3(4.2, 0, 3.5), Vector3(-4.2, 0, 3.5), Vector3(0, 0, 3.5)]
	var trouve_site := _chercher_site(centre, coins, Rect2(-6.0, -4.0, 12.0, 9.5), [])
	var trouve := not trouve_site.is_empty()
	var site: Vector3 = trouve_site[0] if trouve else Vector3.ZERO
	var angle: float = trouve_site[1] if trouve else 0.0
	if not trouve:
		# À défaut, seul l'objectif garde un lieu : la quête restera « à suivre » sans guichet.
		lieux["bap"] = _libre(centre + Vector3(-14, 0, 10), [0.0, 3.0, 6.0, 10.0], centre)
		return
	var base := Basis(Vector3.UP, angle)
	var guichet := Node3D.new()
	guichet.name = "Guichet_BAP"
	add_child(guichet)
	guichet.position = site
	guichet.rotation.y = angle
	var t := Tas.new()
	var mur := Color(0.95, 0.91, 0.82)
	var violet := Color(0.48, 0.18, 0.54)
	var gris := Color(0.62, 0.64, 0.70)
	var papier := Color(0.96, 0.95, 0.90)
	# La guérite : dalle, trois murs, comptoir, bandeau et toit qui avance.
	t.boite(Vector3(0, -0.15, -0.9), Vector3(4.4, 0.5, 2.9), Color(0.55, 0.52, 0.56))
	t.boite(Vector3(0, 1.45, -2.2), Vector3(4.2, 2.9, 0.14), mur)
	t.boite(Vector3(-2.03, 1.45, -1.1), Vector3(0.14, 2.9, 2.2), mur)
	t.boite(Vector3(2.03, 1.45, -1.1), Vector3(0.14, 2.9, 2.2), mur)
	t.boite(Vector3(0, 0.52, -0.05), Vector3(4.2, 1.04, 0.5), violet.darkened(0.15))
	t.boite(Vector3(0, 1.07, 0.0), Vector3(4.3, 0.07, 0.7), gris.lightened(0.2))
	t.boite(Vector3(0, 2.62, 0.02), Vector3(4.3, 0.62, 0.16), violet)
	t.boite(Vector3(0, 2.98, -0.75), Vector3(4.8, 0.14, 3.6), violet.darkened(0.25))
	t.boite(Vector3(0, 1.6, -2.12), Vector3(3.2, 1.3, 0.04), Color(0.80, 0.84, 0.90))
	for k in 6:
		t.boite(Vector3(-1.3 + k * 0.52, 1.55 + 0.12 * (k % 3), -2.09), Vector3(0.4, 0.55, 0.03), papier.darkened(0.04 * (k % 2)))
	# Sur le comptoir : piles de papiers, sonnette, panneau « Prenez un ticket ».
	for k in 3:
		t.boite(Vector3(-1.5 + k * 0.5, 1.14 + 0.03 * k, 0.05), Vector3(0.3, 0.06 + 0.06 * k, 0.4), papier, 0.15 * k)
	t.boule(Vector3(1.2, 1.10, 0.1), Vector3(0.09, 0.07, 0.09), Color(0.86, 0.70, 0.28), 8, 4)
	t.boite(Vector3(1.7, 1.32, 0.05), Vector3(0.4, 0.45, 0.04), Color(0.98, 0.88, 0.35))
	# L'imprimante, à droite du guichet : grosse boîte grise, bac à papier, deux voyants en colère.
	var imp := Vector3(3.3, 0, 0.5)
	t.boite(imp + Vector3(0, 0.35, 0), Vector3(0.8, 0.7, 0.6), Color(0.36, 0.37, 0.42))
	t.boite(imp + Vector3(0, 0.95, 0), Vector3(1.0, 0.5, 0.75), gris)
	t.boite(imp + Vector3(0, 1.24, -0.05), Vector3(0.9, 0.08, 0.6), gris.darkened(0.3))
	t.boite(imp + Vector3(0, 0.84, 0.5), Vector3(0.7, 0.04, 0.4), gris.darkened(0.15))
	t.boite(imp + Vector3(0, 0.87, 0.5), Vector3(0.5, 0.02, 0.34), papier)
	for sx in [-1.0, 1.0]:
		t.boite(imp + Vector3(0.2 * sx, 1.06, 0.38), Vector3(0.14, 0.07, 0.02), Color(0.95, 0.20, 0.18), 0.0)
	for k in 3:
		t.boite(imp + Vector3(-0.36, 0.62 + 0.2 * k, 0.385), Vector3(0.2, 0.12, 0.02), [Color(0.95, 0.45, 0.40), Color(0.98, 0.82, 0.35), Color(0.45, 0.75, 0.95)][k])
	# Trois piles de formulaires autour du guichet.
	var piles := [Vector3(-3.3, 0, 0.7), Vector3(-3.1, 0, -1.5), Vector3(3.6, 0, -1.6)]
	for k in piles.size():
		var etages: int = [7, 10, 5][k]
		for e in etages:
			t.boite((piles[k] as Vector3) + Vector3(0.02 * sin(e * 2.1), 0.065 + e * 0.13, 0.02 * cos(e * 1.7)), Vector3(0.62, 0.13, 0.46), papier.darkened(0.05 * (e % 3)), 0.12 * sin(e * 1.3 + k))
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(true)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/toon_objet.gdshader")
	mi.material_override = mat
	guichet.add_child(mi)
	var corps := StaticBody3D.new()
	corps.collision_layer = 1
	var forme := CollisionShape3D.new()
	var maille := ConcavePolygonShape3D.new()
	maille.backface_collision = true
	maille.set_faces(t.v)
	forme.shape = maille
	corps.add_child(forme)
	guichet.add_child(corps)
	for ligne in [["BAP", 60, 2.70], ["Bureau des Anomalies Personnelles", 26, 2.44]]:
		var e := Label3D.new()
		e.text = String(ligne[0])
		e.font_size = int(ligne[1])
		e.outline_size = 8
		e.pixel_size = 0.005
		e.modulate = Color(1.0, 0.92, 0.6)
		e.outline_modulate = Color(0.2, 0.08, 0.25)
		e.position = Vector3(0, float(ligne[2]), 0.12)
		guichet.add_child(e)
	# Feuilles qui volent quand l'imprimante s'emballe.
	papiers = CPUParticles3D.new()
	var feuille := QuadMesh.new()
	feuille.size = Vector2(0.21, 0.30)
	var mat_feuille := StandardMaterial3D.new()
	mat_feuille.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat_feuille.albedo_color = Color(0.98, 0.97, 0.93)
	mat_feuille.cull_mode = BaseMaterial3D.CULL_DISABLED
	feuille.material = mat_feuille
	papiers.mesh = feuille
	papiers.amount = 28
	papiers.lifetime = 2.6
	papiers.direction = Vector3(0, 1, 0.5)
	papiers.spread = 35.0
	papiers.initial_velocity_min = 3.0
	papiers.initial_velocity_max = 5.5
	papiers.gravity = Vector3(0, -4.0, 0)
	papiers.angular_velocity_min = -220.0
	papiers.angular_velocity_max = 220.0
	papiers.angle_max = 360.0
	papiers.position = imp + Vector3(0, 0.95, 0.5)
	papiers.emitting = false
	guichet.add_child(papiers)
	_site_guichet = site
	lieux["bap"] = Relief.au_sol(site + base * Vector3(0, 0, 4.0))
	lieux["tampon"] = site + base * Vector3(0, 0.1, -0.85)
	lieux["imprimante"] = Relief.au_sol(site + base * (imp + Vector3(0, 0, 0.9)))
	for k in piles.size():
		lieux["pile_%d" % (k + 1)] = Relief.au_sol(site + base * ((piles[k] as Vector3) + Vector3(0, 0, 0.55)))
	orientations["tampon"] = angle + PI


# --- Le studio de Clovis Click (Q03) -------------------------------------------------

const SLOGANS := [
	"CLICK WATER\n100 % NATURELLE\n\nArôme fraise\nde synthèse",
	"L'APPLI CLICK\nGRATUITE*\n\n*Abonnement\n49,99 € par mois",
	"SOYEZ VOUS-MÊME\n\nFiltre « Visage\nparfait » inclus",
]


## Plateau de tournage (fictif) de l'influenceur sur la place du Ralliement : estrade,
## écran géant, anneau de lumière, caméra sur trépied et trois kakémonos publicitaires.
## Les trois passants interviewés attendent autour.
func _construire_studio() -> void:
	var depart: Array = (principal.get("ville") as Node3D).get_meta("depart", [0, 0])
	var centre := Relief.au_sol(Vector3(float(depart[0]), 0, float(depart[1])))
	var eviter := []
	if _site_guichet != Vector3.INF:
		eviter.append([_site_guichet, 17.0])
	elif lieux.has("bap"):
		eviter.append([lieux["bap"], 15.0])
	var coins := [Vector3.ZERO, Vector3(3.8, 0, -1.6), Vector3(-3.8, 0, -1.6), Vector3(3.8, 0, 2.6), Vector3(-3.8, 0, 2.6), Vector3(0, 0, 3.0)]
	var trouve := _chercher_site(centre, coins, Rect2(-5.0, -2.8, 10.0, 7.0), eviter)
	if trouve.is_empty():
		# À défaut de place nette, Clovis se tient seul près du milieu de la place.
		lieux["clovis"] = _libre(centre + Vector3(12, 0, -8), [0.0, 3.0, 6.0, 10.0], centre)
		for k in 3:
			var id: String = ["snob", "ado", "retraitee"][k]
			lieux[id] = _libre(lieux["clovis"] + Vector3(cos(k * 2.1), 0, sin(k * 2.1)) * 6.0, [0.0, 2.0, 4.0], centre)
		return
	var site: Vector3 = trouve[0]
	var angle: float = trouve[1]
	var base := Basis(Vector3.UP, angle)
	var studio := Node3D.new()
	studio.name = "Studio_Clovis"
	add_child(studio)
	studio.position = site
	studio.rotation.y = angle
	var t := Tas.new()
	var rose := Color(0.95, 0.42, 0.82)
	var turquoise := Color(0.24, 0.90, 0.78)
	var noir := Color(0.14, 0.14, 0.17)
	var blanc := Color(0.96, 0.96, 0.95)
	# Estrade à damier rose et turquoise.
	t.boite(Vector3(0, -0.1, 0), Vector3(4.6, 0.6, 2.6), noir)
	for i in 6:
		for j in 3:
			t.boite(Vector3(-1.92 + i * 0.77, 0.205, -0.86 + j * 0.86), Vector3(0.74, 0.02, 0.83), rose if (i + j) % 2 == 0 else turquoise)
	# Écran géant sur deux pieds, derrière l'estrade.
	for sx in [-1.0, 1.0]:
		t.boite(Vector3(2.0 * sx, 2.25, -1.55), Vector3(0.14, 4.5, 0.14), noir)
	t.boite(Vector3(0, 3.45, -1.6), Vector3(4.3, 2.1, 0.12), noir)
	t.boite(Vector3(0, 3.45, -1.53), Vector3(4.0, 1.8, 0.02), Color(0.10, 0.16, 0.36))
	# Anneau de lumière sur son pied, à gauche de l'estrade.
	var anneau := Vector3(-1.75, 1.75, 0.45)
	t.boite(Vector3(anneau.x, 0.95, anneau.z), Vector3(0.05, 1.5, 0.05), noir)
	t.boite(Vector3(anneau.x, 0.22, anneau.z), Vector3(0.6, 0.04, 0.6), noir)
	for k in 20:
		var a := TAU * k / 20.0
		t.boite(anneau + Vector3(cos(a) * 0.42, sin(a) * 0.42, 0), Vector3(0.15, 0.15, 0.06), blanc)
	# Caméra sur trépied, devant l'estrade, tournée vers elle.
	var cam := Vector3(0.6, 0, 3.2)
	for k in 3:
		var a := TAU * k / 3.0
		t.boite(cam + Vector3(cos(a) * 0.22, 0.7, sin(a) * 0.22), Vector3(0.04, 1.4, 0.04), noir)
	t.boite(cam + Vector3(0, 1.5, 0), Vector3(0.32, 0.26, 0.5), Color(0.22, 0.22, 0.26))
	t.boule(cam + Vector3(0, 1.5, -0.32), Vector3(0.1, 0.1, 0.1), Color(0.10, 0.10, 0.12), 10, 4, true)
	t.boite(cam + Vector3(0, 1.67, 0.1), Vector3(0.05, 0.08, 0.05), Color(0.95, 0.15, 0.15))
	# Trois kakémonos publicitaires.
	var pubs := [Vector3(-3.4, 0, 1.4), Vector3(3.4, 0, 1.4), Vector3(-2.3, 0, 3.4)]
	for k in pubs.size():
		var p: Vector3 = pubs[k]
		t.boite(p + Vector3(0, 0.05, 0), Vector3(0.95, 0.1, 0.35), noir)
		t.boite(p + Vector3(0, 1.15, 0), Vector3(0.9, 2.1, 0.03), [rose, turquoise, Color(0.98, 0.82, 0.35)][k])
		t.boite(p + Vector3(0, 1.15, 0.018), Vector3(0.8, 1.95, 0.01), blanc)
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(true)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/toon_objet.gdshader")
	mi.material_override = mat
	studio.add_child(mi)
	var corps := StaticBody3D.new()
	corps.collision_layer = 1
	var forme := CollisionShape3D.new()
	var maille := ConcavePolygonShape3D.new()
	maille.backface_collision = true
	maille.set_faces(t.v)
	forme.shape = maille
	corps.add_child(forme)
	studio.add_child(corps)
	# La lumière de l'anneau : un tore qui brille, sans calcul d'éclairage.
	var tore := MeshInstance3D.new()
	var m_tore := TorusMesh.new()
	m_tore.inner_radius = 0.36
	m_tore.outer_radius = 0.40
	m_tore.rings = 24
	m_tore.ring_segments = 6
	var lumiere := StandardMaterial3D.new()
	lumiere.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	lumiere.albedo_color = Color(1.0, 0.98, 0.9)
	m_tore.material = lumiere
	tore.mesh = m_tore
	tore.position = anneau + Vector3(0, 0, 0.05)
	tore.rotation.x = PI / 2
	tore.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	studio.add_child(tore)
	# Le texte de l'écran géant change avec la quête.
	ecran_studio = _ecriteau("", 52, Vector3(0, 3.5, -1.50), Color(0.55, 1.0, 0.95), Color(0.05, 0.1, 0.3))
	studio.add_child(ecran_studio)
	var enseigne := _ecriteau("CLOVIS CLICK  ★  LIVE", 40, Vector3(0, 4.75, -1.55), Color(1.0, 0.55, 0.9), Color(0.2, 0.05, 0.2))
	studio.add_child(enseigne)
	for k in pubs.size():
		var e := _ecriteau(SLOGANS[k], 22, (pubs[k] as Vector3) + Vector3(0, 1.25, 0.03), Color(0.15, 0.12, 0.2), Color(1, 1, 1))
		e.outline_size = 2
		studio.add_child(e)
		lieux["pub_%d" % (k + 1)] = Relief.au_sol(site + base * ((pubs[k] as Vector3) + Vector3(0, 0, 0.6)))
		orientations["pub_%d" % (k + 1)] = angle
	lieux["clovis"] = site + base * Vector3(0.3, 0.21, -0.2)
	orientations["clovis"] = angle + PI
	lieux["anneau"] = Relief.au_sol(site + base * Vector3(anneau.x, 0, anneau.z + 0.7))
	lieux["camera_clovis"] = Relief.au_sol(site + base * (cam + Vector3(0, 0, 0.6)))
	lieux["ecran_clovis"] = Relief.au_sol(site + base * Vector3(2.6, 0, -0.9))
	# Les trois passants que Clovis veut faire parler, un peu à l'écart.
	# Chacun a ses places préférées ; on garde la première où l'on tient debout, à l'écart du reste.
	var places := {
		"snob": [Vector3(-8.0, 0, 5.5), Vector3(-7.0, 0, 8.5), Vector3(-9.5, 0, 2.0), Vector3(-5.0, 0, 9.5)],
		"ado": [Vector3(8.0, 0, 5.0), Vector3(7.0, 0, 8.5), Vector3(9.5, 0, 1.5), Vector3(5.0, 0, 9.5)],
		"retraitee": [Vector3(2.5, 0, 10.0), Vector3(-1.5, 0, 11.0), Vector3(5.5, 0, 11.5), Vector3(0.0, 0, 13.5)],
	}
	var pris := [lieux["pub_1"], lieux["pub_2"], lieux["pub_3"], lieux["clovis"], lieux["anneau"], lieux["camera_clovis"], lieux["ecran_clovis"]]
	for id in places:
		var retenu := Vector3.INF
		for local in places[id]:
			var p := Relief.au_sol(site + base * (local as Vector3))
			if not joueur.call("_place_libre", p):
				continue
			var loin := true
			for q in pris:
				if Vector2(p.x - q.x, p.z - q.z).length() < 5.0:
					loin = false
			if loin:
				retenu = p
				break
		if retenu == Vector3.INF:
			retenu = _libre(site + base * (places[id][0] as Vector3), [1.5, 3.0, 4.5, 6.0], site + base * (places[id][0] as Vector3))
		lieux[id] = retenu
		pris.append(retenu)
	_maj_studio()


func _ecriteau(texte: String, taille: int, ou: Vector3, couleur: Color, bord: Color) -> Label3D:
	var e := Label3D.new()
	e.text = texte
	e.font_size = taille
	e.outline_size = 8
	e.pixel_size = 0.005
	e.modulate = couleur
	e.outline_modulate = bord
	e.position = ou
	e.visibility_range_end = 60.0
	return e


## L'écran géant suit la quête : la rumeur, le sondage, puis la panne.
func _maj_studio() -> void:
	if ecran_studio == null:
		return
	var texte := "RENÉ D'ANJOU\nFILTRE VIDÉO ?\n#vraiOUfiltre"
	if drapeaux.has("contrat_interrompu"):
		texte = "ERREUR 404\nROI NON MONÉTISABLE"
	elif faits.has("Q03.interviews"):
		texte = "SONDAGE EN DIRECT\nLe roi est %s" % _mot_reputation()
	elif String(quetes.get("Q03", "")) == "":
		texte = "BIENTÔT EN LIVE\n★ CLOVIS CLICK ★"
	ecran_studio.text = texte


func _mot_reputation() -> String:
	if reputation >= 5:
		return "admiré"
	if reputation >= 2:
		return "respecté"
	if reputation >= 0:
		return "intrigant"
	return "« un peu voyou »" if survie.larcin.delits > 0 else "« un peu vendu »"


## Au-dessus des passants proches du studio, des compteurs d'abonnés s'allument pendant Q03.
func _maj_compteurs() -> void:
	var allumer := String(quetes.get("Q03", "")) == "active" and lieux.has("clovis") and not drapeaux.has("contrat_interrompu")
	var vie := principal.get_node_or_null("Vie")
	if vie == null:
		return
	for m in vie.get("mobiles"):
		if m.modele == null or m.rame_blender:
			continue
		var pres: bool = allumer and (m.noeud as Node3D).global_position.distance_to(lieux["clovis"]) < 35.0
		if pres and not _compteurs.has(m):
			var n := _compteurs.size()
			var e := _ecriteau("♥ %d,%d k" % [1 + (n * 37) % 90, (n * 7) % 10], 34, Vector3(0, 2.25, 0), Color(1.0, 0.5, 0.85), Color(0.15, 0.05, 0.2))
			e.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			e.visibility_range_end = 30.0
			(m.noeud as Node3D).add_child(e)
			_compteurs[m] = e
		if _compteurs.has(m):
			(_compteurs[m] as Label3D).visible = pres


# --- Le Grand Théâtre (Q04) : rideau, poursuite, réactions du public -----------------

func _theatre() -> Node3D:
	var pieces: Dictionary = interieurs.get("pieces")
	return pieces.get("theatre", null)


## Effets de décor permis dans les textes : decor:rideau, rideau_ouvert, sur_scene,
## poursuite_rose / poursuite_bleue / poursuite_doree, public_rire, public_larmes, public_bravo,
## public_choc, faux_bravo (Clovis lance sa piste), vrai_bravo (on la coupe).
func _decor(nom: String) -> void:
	var salle := _theatre()
	if salle == null:
		return
	match nom:
		"rideau", "rideau_ouvert":
			var ouvrir: bool = nom == "rideau_ouvert" or float((salle.get_node("Rideau_G") as Node3D).scale.z) > 0.5
			for cote in ["Rideau_G", "Rideau_D"]:
				var pan := salle.get_node(cote) as Node3D
				var tw := create_tween().set_parallel(true)
				tw.tween_property(pan, "position", pan.get_meta("ouvert" if ouvrir else "ferme"), 1.4)
				tw.tween_property(pan, "scale:z", 0.2 if ouvrir else 1.0, 1.4)
			drapeaux["rideau_ferme"] = true
			if ouvrir:
				drapeaux.erase("rideau_ferme")
		"sur_scene":
			joueur.global_position = salle.global_position + Vector3(25.0, 1.25, 11.0)
			joueur.velocity = Vector3.ZERO
			joueur.set("lacet", PI / 2.0)
			(joueur.get("corps_visuel") as Node3D).rotation.y = PI / 2.0
		"poursuite_rose", "poursuite_bleue", "poursuite_doree":
			var couleurs := {"poursuite_rose": Color(1.0, 0.45, 0.80), "poursuite_bleue": Color(0.45, 0.65, 1.0), "poursuite_doree": Color(1.0, 0.85, 0.5)}
			(salle.get_node("Poursuite") as SpotLight3D).light_color = couleurs[nom]
		"public_rire":
			_public(["HA HA HA !", "Hi hi !", "Ho ho !", "MDR"], Color(1.0, 0.9, 0.4))
			Sons.jouer("applaudissements", -12.0, 1.3)
		"public_bravo", "vrai_bravo":
			_public(["BRAVO !", "Clap clap !", "Encore !", "Vive le roi !"], Color(1.0, 0.95, 0.75))
			Sons.jouer("applaudissements", -2.0)
			if nom == "vrai_bravo":
				drapeaux["faux_coupe"] = true
		"public_choc":
			_public(["!!", "Oh !", "Quoi ?!", "Scandale !"], Color(0.6, 0.9, 1.0))
		"public_larmes":
			_public(["Snif…", "Bouhouhou", "C'est si beau", "Snif !"], Color(0.6, 0.8, 1.0))
			_larmes(salle)
		"faux_bravo":
			drapeaux["faux_bravo"] = true
			_prochain_faux = _temps


## Des bulles s'élèvent au-dessus d'une douzaine de spectateurs pris au hasard.
func _public(mots: Array, couleur: Color) -> void:
	var salle := _theatre()
	var places: Array = salle.get_meta("spectateurs", [])
	if places.is_empty():
		return
	for k in mini(12, places.size()):
		var p: Vector3 = places[(k * 7 + int(_temps * 10.0)) % places.size()]
		_bulle(p + Vector3(0, 0.3, 0), String(mots[k % mots.size()]), couleur, k * 0.12)


func _bulle(ou: Vector3, texte: String, couleur: Color, attente := 0.0) -> void:
	var salle := _theatre()
	if salle == null:
		return
	var e := _ecriteau(texte, 44, ou, couleur, Color(0.15, 0.08, 0.2))
	e.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	e.modulate.a = 0.0
	salle.add_child(e)
	var tw := create_tween()
	tw.tween_interval(attente)
	tw.tween_property(e, "modulate:a", 1.0, 0.2)
	tw.parallel().tween_property(e, "position:y", ou.y + 1.2, 2.4)
	tw.tween_property(e, "modulate:a", 0.0, 0.5)
	tw.tween_callback(e.queue_free)


## Larmes géantes, façon anime : de grosses gouttes bleues jaillissent des spectateurs.
func _larmes(salle: Node3D) -> void:
	var places: Array = salle.get_meta("spectateurs", [])
	var gouttes := CPUParticles3D.new()
	var m := SphereMesh.new()
	m.radius = 0.07
	m.height = 0.18
	m.radial_segments = 6
	m.rings = 3
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(0.55, 0.80, 1.0)
	m.material = mat
	gouttes.mesh = m
	gouttes.emission_shape = CPUParticles3D.EMISSION_SHAPE_POINTS
	var points := PackedVector3Array()
	for k in mini(16, places.size()):
		points.append(places[(k * 5) % places.size()])
	gouttes.emission_points = points
	gouttes.amount = 64
	gouttes.lifetime = 1.2
	gouttes.direction = Vector3(0, 1, 0)
	gouttes.spread = 60.0
	gouttes.initial_velocity_min = 1.5
	gouttes.initial_velocity_max = 3.0
	gouttes.gravity = Vector3(0, -6.0, 0)
	gouttes.one_shot = false
	salle.add_child(gouttes)
	gouttes.emitting = true
	get_tree().create_timer(3.0).timeout.connect(func() -> void:
		gouttes.emitting = false
		get_tree().create_timer(1.5).timeout.connect(gouttes.queue_free))


## Point libre le plus proche de `centre` (le joueur peut s'y tenir), sinon `repli`.
func _libre(centre: Vector3, rayons: Array, repli: Vector3) -> Vector3:
	for rayon in rayons:
		for k in 12:
			var a := TAU * k / 12.0
			var p := Relief.au_sol(centre + Vector3(cos(a), 0, sin(a)) * float(rayon))
			if joueur.call("_place_libre", p):
				return p
			if float(rayon) == 0.0:
				break
	return Relief.au_sol(repli)


func _creer_pnj() -> void:
	var fiches: Dictionary = donnees.get("pnj", {})
	for id in fiches:
		if pnj.has(id) or not lieux.has(id):
			continue
		_poser_pnj(id, fiches[id], self, lieux[id])
	if pnj.has("griotte"):
		_tourner_vers(pnj["griotte"], ENTREE_IMPASSE)   # il surveille la rue


## Les commerçants attendent derrière leur comptoir : on les pose quand leur boutique est bâtie.
func _peupler(piece_id: String) -> void:
	var pieces: Dictionary = interieurs.get("pieces")
	if not pieces.has(piece_id):
		return
	var fiches: Dictionary = donnees.get("pnj", {})
	for id in fiches:
		var fiche: Dictionary = fiches[id]
		if pnj.has(id) or String(fiche.get("piece", "")) != piece_id:
			continue
		var place: Array = fiche.get("place", [4.5, 3.5])
		orientations[id] = float(fiche.get("angle", 0.0))
		# [x, z] au sol, ou [x, y, z] pour quelqu'un (ou quelque chose) sur une estrade.
		var p := Vector3(float(place[0]), 0, float(place[1])) if place.size() < 3 else Vector3(float(place[0]), float(place[1]), float(place[2]))
		_poser_pnj(id, fiche, pieces[piece_id], p)


func _poser_pnj(id: String, fiche: Dictionary, parent: Node3D, place: Vector3) -> void:
	var n := Node3D.new()
	n.name = "Pnj_%s" % id
	parent.add_child(n)
	n.position = place
	var modele: Node3D = null if fiche.get("objet", false) else Perso.creer(String(fiche.get("modele", "")))
	if modele:
		modele.scale *= float(fiche.get("echelle", 1.0))
		n.add_child(modele)
		n.set_meta("modele", modele)
	var nom := Label3D.new()
	nom.text = String(fiche.get("nom", id))
	nom.visible = not fiche.get("objet", false)
	nom.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	nom.font_size = 40
	nom.outline_size = 10
	nom.pixel_size = 0.004
	nom.modulate = Color(1.0, 0.95, 0.7)
	nom.outline_modulate = Color(0.18, 0.12, 0.3)
	nom.position.y = float(fiche.get("hauteur", 1.6)) + 0.45
	nom.visibility_range_end = 25.0
	n.add_child(nom)
	n.set_meta("etiquette", nom)
	pnj[id] = n
	if orientations.has(id):
		n.rotation.y = orientations[id]
	else:
		_tourner_vers(n, joueur.global_position)


## Caméra de dialogue : par-dessus l'épaule du roi, le personnage dans la moitié haute de
## l'image, au-dessus de la boîte de texte. Le roi se tourne vers celui qui lui parle.
func _cadrer(n: Node3D, hauteur_tete: float) -> void:
	if joueur.get("camera_libre"):
		return
	var ici := joueur.global_position
	var dir := n.global_position - ici
	dir.y = 0
	if dir.length() < 0.2:
		return
	dir = dir.normalized()
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-dir.x, -dir.z)
	if camera_dialogue == null:
		camera_dialogue = Camera3D.new()
		camera_dialogue.near = 0.1
		camera_dialogue.far = 2500.0
		camera_dialogue.fov = 52.0
		add_child(camera_dialogue)
	var cote := dir.cross(Vector3.UP)
	var tete := n.global_position + Vector3(0, hauteur_tete, 0)
	# On essaie l'épaule droite puis la gauche, et on se rapproche si un mur gêne.
	var espace := get_world_3d().direct_space_state
	var choix := ici + Vector3(0, 1.75, 0)
	for essai in [[1.2, 2.3], [-1.2, 2.3], [0.8, 1.4], [-0.8, 1.4]]:
		var p: Vector3 = ici - dir * float(essai[1]) + cote * float(essai[0]) + Vector3(0, 1.75, 0)
		var rayon := PhysicsRayQueryParameters3D.create(ici + Vector3(0, 1.5, 0), p, 1)
		if espace.intersect_ray(rayon).is_empty():
			choix = p
			break
	camera_dialogue.global_position = choix
	camera_dialogue.look_at(tete.lerp(ici + Vector3(0, 1.0, 0), 0.35) - Vector3(0, 0.75, 0))
	camera_dialogue.current = true


## Pendant un dialogue ou le journal : on cache l'aide et les noms de lieux qui flottent.
func _alleger(oui: bool) -> void:
	var aide: Variant = principal.get("aide")
	if aide is CanvasLayer:
		(aide as CanvasLayer).visible = aide_voulue and not oui
	for n in (principal.get("ville") as Node3D).find_children("*", "Label3D", true, false):
		if not n.is_in_group("ecriteaux"):   # ceux-là sont peints sur un mur
			(n as Label3D).visible = not oui and not (noms_caches and n.is_in_group("noms_lieux"))
	panneau_objectif.visible = not oui


func _tourner_vers(n: Node3D, cible: Vector3) -> void:
	var d := cible - n.global_position
	if Vector2(d.x, d.z).length() > 0.1:
		n.rotation.y = atan2(-d.x, -d.z)


# --- Quêtes ---------------------------------------------------------------------

func _quete(id: String) -> Dictionary:
	return (donnees.get("quetes", {}) as Dictionary).get(id, {})


## L'objectif en cours d'une quête active (dictionnaire vide s'il n'y en a pas).
func objectif_courant(id_quete: String) -> Dictionary:
	if String(quetes.get(id_quete, "")) != "active":
		return {}
	for o in _quete(id_quete).get("objectifs", []):
		if not faits.has("%s.%s" % [id_quete, o["id"]]):
			return o
	return {}


func quete_active() -> String:
	for id in quetes:
		if String(quetes[id]) == "active":
			return id
	return ""


func _compte(id_quete: String, o: Dictionary) -> int:
	var n := 0
	var prefixe := "%s.%s." % [id_quete, o["id"]]
	for cle in faits:
		if String(cle).begins_with(prefixe):
			n += 1
	return n


## Fait avancer l'objectif `id_objectif` de la quête, seulement si c'est l'objectif en cours.
## `cle` distingue les éléments d'un objectif à compter (les trois repères).
func accomplir(id_quete: String, id_objectif: String, cle := "") -> bool:
	var o := objectif_courant(id_quete)
	if o.is_empty() or String(o["id"]) != id_objectif:
		return false
	var besoin := int(o.get("compte", 1))
	if besoin > 1:
		if cle == "" or faits.has("%s.%s.%s" % [id_quete, id_objectif, cle]):
			return false
		faits["%s.%s.%s" % [id_quete, id_objectif, cle]] = true
		if _compte(id_quete, o) < besoin:
			_rafraichir()
			sauvegarder()
			return true
	faits["%s.%s" % [id_quete, id_objectif]] = true
	if objectif_courant(id_quete).is_empty():
		_finir_quete(id_quete)
	_rafraichir()
	sauvegarder()
	return true


func _finir_quete(id: String) -> void:
	var q := _quete(id)
	if q.get("a_suivre", false):
		# La suite n'est pas encore écrite dans le jeu : la quête reste ouverte.
		return
	quetes[id] = "finie"
	for o in q.get("objets", []):
		objets[String(o)] = true
	annoncer("Quête terminée : %s" % String(q.get("titre", id)))
	Sons.jouer("jingle_quete")
	var suite := String(q.get("suite", ""))
	if suite != "" and not quetes.has(suite) and not _quete(suite).is_empty():
		quetes[suite] = "active"


## Effets permis dans les dialogues : objectif:Q01.nom[.cle], drapeau:nom, objet:nom, retirer:nom,
## epreuve:nom, reputation:+N, guet:amende ou guet:corvee (au poste), trafic:prendre, prime ou payer,
## transport:… (voir transports.gd).
## Rien d'autre : le fichier de textes ne peut pas lancer de code.
func _effet(e: String) -> void:
	var morceaux := e.split(":", true, 1)
	if morceaux.size() < 2:
		return
	match morceaux[0]:
		"objectif":
			# objectif:Q01.nom, ou objectif:Q03.nom.cle pour un objectif à compter.
			var cible := morceaux[1].split(".", true, 2)
			if cible.size() >= 2:
				_en_attente.append(cible)
		"reputation":
			reputation += int(morceaux[1])
		"decor":
			_decor(morceaux[1])
		"drapeau":
			drapeaux[morceaux[1]] = true
		"objet":
			if not objets.has(morceaux[1]):
				Sons.jouer("jingle_objet", -3.0)
			objets[morceaux[1]] = true
		"retirer":
			objets.erase(morceaux[1])
		"guet", "trafic", "transport":
			survie.effet(e)
		"epreuve":
			if (donnees.get("epreuves", {}) as Dictionary).has(morceaux[1]):
				_epreuve_voulue = morceaux[1]


var _en_attente: Array = []


func _fin_dialogue() -> void:
	joueur.set("bloque", false)
	_pas_avant = _temps + 0.45
	_alleger(false)
	if camera_dialogue and camera_dialogue.current:
		(joueur.get("camera") as Camera3D).current = true
	# Les objectifs gagnés dans le dialogue sont validés à la fin, pour ne pas couper la parole.
	for cible in _en_attente:
		accomplir(String(cible[0]), String(cible[1]), String(cible[2]) if cible.size() > 2 else "")
	_en_attente.clear()
	survie.apres_dialogue()
	sauvegarder()
	if _epreuve_voulue != "":
		var nom := _epreuve_voulue
		_epreuve_voulue = ""
		joueur.set("bloque", true)
		_alleger(true)
		epreuve.ouvrir(nom, (donnees.get("epreuves", {}) as Dictionary).get(nom, {}))


## Fin d'une épreuve : réussie, elle laisse un drapeau, valide son objectif et rend la parole
## au personnage qui l'avait proposée. Remise à plus tard, elle ne change rien.
func _fin_epreuve(nom: String, reussie: bool) -> void:
	joueur.set("bloque", false)
	_alleger(false)
	if not reussie:
		return
	Sons.jouer("jingle_bon")
	var fiche: Dictionary = (donnees.get("epreuves", {}) as Dictionary).get(nom, {})
	drapeaux["epreuve_" + nom] = true
	var cible := String(fiche.get("objectif", "")).split(".", true, 1)
	if cible.size() == 2:
		accomplir(cible[0], cible[1])
	sauvegarder()
	var suite := String(fiche.get("ensuite", ""))
	if suite != "" and pnj.has(suite):
		parler.call_deferred(suite)


## Vrai quand un dialogue, une épreuve ou le journal occupe l'écran.
func occupe() -> bool:
	return dialogue.ouvert or epreuve.ouverte or journal.visible or survie.ouvert or survie.transports.occupe


## Condition d'un dialogue : une règle, ou une liste de règles qui doivent toutes être vraies.
func _condition(si: Variant) -> bool:
	if si is Array:
		for regle in si:
			if not _condition(regle):
				return false
		return true
	var texte := String(si)
	if texte == "":
		return true
	var m := texte.split(":", true, 1)
	if m.size() < 2:
		return false
	match m[0]:
		"objectif":
			var c := m[1].split(".", true, 1)
			return c.size() == 2 and String(objectif_courant(c[0]).get("id", "")) == c[1]
		"quete_active":
			return String(quetes.get(m[1], "")) == "active"
		"quete_finie":
			return String(quetes.get(m[1], "")) == "finie"
		"drapeau":
			return drapeaux.has(m[1])
		"pas_drapeau":
			return not drapeaux.has(m[1])
		"objet":
			return objets.has(m[1])
		"pas_objet":
			return not objets.has(m[1])
		"reputation_min":
			return reputation >= int(m[1])
		"fait":
			return faits.has(m[1])
		"pas_fait":
			return not faits.has(m[1])
		"survie":
			return survie.condition(m[1])
		"pas_survie":
			return not survie.condition(m[1])
	return false


## Engage la conversation avec un personnage (le plus proche si `id` est vide).
func parler(id := "") -> bool:
	if not pret or dialogue.ouvert or epreuve.ouverte or survie.ouvert or survie.transports.occupe:
		return false
	if id == "":
		id = proche
	if not pnj.has(id):
		return false
	var fiche: Dictionary = (donnees.get("pnj", {}) as Dictionary).get(id, {})
	for d in fiche.get("dialogues", []):
		if _condition(d.get("si", "")):
			var contenu: Dictionary = (donnees.get("dialogues", {}) as Dictionary).get(String(d.get("dialogue", "")), {})
			if contenu.is_empty():
				return false
			if not orientations.has(id) and not fiche.get("objet", false):
				_tourner_vers(pnj[id], joueur.global_position)
			joueur.set("bloque", true)
			joueur.velocity = Vector3.ZERO
			invite.visible = false
			bouton_parler.visible = false
			_cadrer(pnj[id], float(fiche.get("hauteur", 1.6)))
			_alleger(true)
			dialogue.ouvrir(contenu)
			return true
	return false


# --- Curiosités : tout ce qu'on peut examiner dans la ville --------------------------

## Range les objets de la carte dans une grille de cases de 8 m, pour trouver vite le plus proche.
func _ranger_curiosites() -> void:
	var sortes: Dictionary = donnees.get("curiosites", {})
	_ranger_objets(principal.get("objets_ville") as Dictionary, principal.get("vegetation") as Array, principal.get("arbres") as Array)
	# Ce que la gare construit elle-même : horloges, heurtoirs, bancs des quais, bus endormis.
	if principal.get("gare"):
		for c in principal.gare.curiosites:
			if sortes.has(c[0]):
				_noter(String(c[0]), c[1], float(c[2]))
	# Les quartiers du sud déjà bâtis, quand la partie commence là-bas.
	var secteurs: Node = principal.get("secteurs")
	for case in (secteurs.carres if secteurs else {}):
		if secteurs.carres[case].entier:
			ranger_quartier(case, secteurs.carres[case].donnees)


## Un quartier du sud entre dans la scène (scripts/secteurs.gd), ou en sort.
func ranger_quartier(case: Vector2i, d: Dictionary) -> void:
	if quartiers.has(case):
		return
	_notes = []
	_ranger_objets(d.get("objets", {}), d.get("vegetation", []), d.get("arbres", []))
	quartiers[case] = _notes
	_notes = null


func oublier_quartier(case: Vector2i) -> void:
	for n in quartiers.get(case, []):
		(grille[n[0]] as Array).erase(n[1])
	quartiers.erase(case)


func _ranger_objets(objets_ville: Dictionary, massifs: Array, arbres: Array) -> void:
	var sortes: Dictionary = donnees.get("curiosites", {})
	for sorte in objets_ville:
		if not sortes.has(sorte):
			continue
		for o in objets_ville[sorte]:
			_noter(String(sorte), Relief.au_sol(Vector3(float(o[0]), 0, float(o[1]))), float(o[2]) if (o as Array).size() > 2 else 0.0)
	if sortes.has("massif"):
		# En qualité légère, un massif sur deux ou trois seulement est planté (mobilier.gd).
		var part := float(principal.reglages.get("vegetation", 1.0))
		for i in range(0, massifs.size() if part > 0.0 else 0, maxi(1, int(round(1.0 / maxf(part, 0.01))))):
			var v: Array = massifs[i]
			# Quatrième valeur : la taille du buisson, 0 pour un parterre de fleurs (on ne s'y cache pas).
			_noter("massif", Relief.au_sol(Vector3(float(v[0]), 0, float(v[1]))), float(v[2]) if int(v[3]) < 3 else 0.0)
	if sortes.has("arbre"):
		for a in arbres:
			_noter("arbre", Relief.au_sol(Vector3(float(a[0]), 0, float(a[1]))))


func _noter(sorte: String, p: Vector3, angle := 0.0) -> void:
	var case := Vector2i(floori(p.x / 8.0), floori(p.z / 8.0))
	if not grille.has(case):
		grille[case] = []
	var note := [sorte, p, angle]
	(grille[case] as Array).append(note)
	if _notes != null:
		(_notes as Array).append([case, note])


## La curiosité à portée la plus proche : [sorte, position, passant ou null, angle], ou un tableau vide.
func _curiosite_proche() -> Array:
	var sortes: Dictionary = donnees.get("curiosites", {})
	var ici := joueur.global_position
	var choix := []
	var mieux := INF
	var case := Vector2i(floori(ici.x / 8.0), floori(ici.z / 8.0))
	for dx in [-1, 0, 1]:
		for dz in [-1, 0, 1]:
			for c in grille.get(case + Vector2i(dx, dz), []):
				if absf(c[1].y - ici.y) > 3.0:
					continue       # il est sur le toit d'à côté
				var d := Vector2(c[1].x - ici.x, c[1].z - ici.z).length()
				# On compare la distance rapportée au rayon : un petit objet tout proche passe avant un grand.
				var fiche: Dictionary = sortes[c[0]]
				var note := d / float(fiche.get("rayon", 2.2))
				if note < 1.0 and fiche.get("passe_avant", false):
					note *= 0.4        # un arrêt de bus sert plus que l'arbre d'à côté
				# Poursuivi, on cherche une cachette, pas un arbre à examiner.
				if note < 1.0 and _cachette_possible(c[0], c[2]):
					note *= 0.3
				if note < 1.0 and note < mieux:
					mieux = note
					choix = [c[0], c[1], null, c[2]]
	if sortes.has("passant"):
		var vie := principal.get_node_or_null("Vie")
		var rayon := float((sortes["passant"] as Dictionary).get("rayon", 2.4))
		if vie:
			for m in vie.get("mobiles"):
				if m.modele == null or m.rame_blender or not (m.noeud as Node3D).visible:
					continue
				var d := (m.noeud as Node3D).global_position.distance_to(ici) / rayon
				# Un client de Griotte passe avant tout le reste.
				if d < 1.0 and survie.trafic.est_client(m):
					return ["client", (m.noeud as Node3D).global_position, m, 0.0]
				if d < 1.0 and d < mieux:
					mieux = d
					choix = ["passant", (m.noeud as Node3D).global_position, m, 0.0]
	if sortes.has("agent_guet"):
		var rayon := float((sortes["agent_guet"] as Dictionary).get("rayon", 2.8))
		for a in survie.guet.en_patrouille():
			var d: float = a.c.global_position.distance_to(ici) / rayon
			if d < 1.0 and d < mieux:
				mieux = d
				choix = ["agent_guet", a.c.global_position, a.c, 0.0]
	# Le train est long et il bouge : on cherche son flanc, pas son milieu.
	if sortes.has("train") and principal.get("gare") and mieux > 0.6:
		var flanc: Vector3 = principal.gare.flanc_du_train(ici, float((sortes["train"] as Dictionary).get("rayon", 1.2)))
		if flanc != Vector3.INF:
			return ["train", flanc, null, 0.0]
	return choix


## Recherché, un banc ou un buisson assez grand devient une cachette.
func _cachette_proche() -> bool:
	return not curiosite.is_empty() and _cachette_possible(curiosite[0], curiosite[3])


## Poursuivi, une cachette à portée passe avant la conversation ; caché, E sert à en sortir.
func _se_cacher_d_abord() -> bool:
	if String(joueur.get("cachette")) != "":
		return true
	if not survie.guet.recherche():
		return false
	var c := _curiosite_proche()
	return not c.is_empty() and _cachette_possible(c[0], c[3])


func _cachette_possible(sorte: String, taille: float) -> bool:
	return survie.guet.recherche() and (sorte == "banc" or (sorte == "massif" and taille >= MASSIF_ASSEZ_GRAND))


## Touche E : parler au personnage proche, sinon examiner la curiosité proche.
func agir() -> bool:
	if not pret or occupe() or survie.malaise or survie.bagarre.a_terre:
		return false
	if a_bord != null:
		return survie.transports.agir()
	if survie.larcin.en_cours():
		survie.larcin.arreter()
		return true
	if proche != "":
		return survie.larcin.decrocher(proche) or parler()
	if joueur.get("assis"):
		joueur.call("se_lever")
		return true
	if vehicule_proche != null:
		return survie.transports.monter(vehicule_proche)
	if curiosite.is_empty():
		return false
	var sorte := String(curiosite[0])
	var fiche: Dictionary = (donnees.get("curiosites", {}) as Dictionary).get(sorte, {})
	if _cachette_proche():
		return survie.guet.se_cacher(sorte, curiosite[1], float(curiosite[3]))
	if sorte == "client":
		return survie.trafic.livrer(curiosite[2])
	if String(fiche.get("action", "")) == "asseoir":
		return _s_asseoir(fiche)
	if String(fiche.get("action", "")) == "fouiller":
		survie.larcin.essayer_voiture(curiosite[1])
		_examinee(sorte)
		return true
	if String(fiche.get("action", "")) == "arret":
		_examinee(sorte)
		return survie.transports.ouvrir_arret(curiosite[1])
	var repliques: Array = fiche.get("repliques", [])
	if repliques.is_empty():
		return false
	var n := int(_tour.get(sorte, 0))
	_tour[sorte] = n + 1
	var phrase := String(repliques[n % repliques.size()])
	if sorte == "poubelle":
		phrase = survie.fouiller(curiosite[1])
	elif sorte == "fontaine":
		survie.desalterer(curiosite[1])
	annoncer(phrase, 5.5)
	if curiosite[2] != null:
		# Le passant s'arrête un instant pour répondre.
		curiosite[2].pause = maxf(curiosite[2].pause, 5.0)
		if sorte == "agent_guet":
			curiosite[2].regarder(joueur.global_position)
	var cible: Vector3 = curiosite[1]
	var d := cible - joueur.global_position
	if Vector2(d.x, d.z).length() > 0.3:
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-d.x, -d.z)
	if fiche.has("geste"):
		joueur.call("geste", String(fiche["geste"]))
	_examinee(sorte)
	return true


## Première fois qu'on examine cette sorte de chose : le journal les compte.
func _examinee(sorte: String) -> void:
	if not vus.has(sorte):
		vus[sorte] = true
		_rafraichir()
		sauvegarder()


## S'assoit sur le banc proche, face à la rue. On se relève en bougeant ou en rappuyant sur E.
func _s_asseoir(fiche: Dictionary) -> bool:
	var banc: Vector3 = curiosite[1]
	var face: Vector3 = Basis(Vector3.UP, -float(curiosite[3])) * Vector3(0, 0, 1)
	var siege := banc + face * 0.2
	var debout := siege + face * 0.75
	debout.y = maxf(debout.y, Relief.hauteur(debout.x, debout.z))
	if not joueur.call("_place_libre", debout):
		debout = joueur.global_position
	joueur.call("asseoir", siege, atan2(-face.x, -face.z), debout)
	if not joueur.get("assis"):
		return false
	var repliques: Array = fiche.get("repliques", [])
	if not repliques.is_empty():
		var n := int(_tour.get("banc", 0))
		_tour["banc"] = n + 1
		annoncer(String(repliques[n % repliques.size()]), 5.5)
	_examinee("banc")
	return true


# --- Balises, repères à l'écran, déroulement ---------------------------------------

## Les lieux que l'objectif en cours demande d'atteindre ou de regarder.
func cibles() -> Array:
	var id := quete_active()
	var o := objectif_courant(id)
	if o.is_empty():
		return []
	if String(o["id"]) == "reperes":
		var liste := []
		for cle in ["statue", "carrosses", "porte"]:
			if lieux.has(cle) and not faits.has("%s.reperes.%s" % [id, cle]):
				liste.append(cle)
		return liste
	if o.has("cibles"):
		# Plusieurs personnes ou choses à voir, dans l'ordre qu'on veut.
		var reste := []
		for cle in o["cibles"]:
			if lieux.has(cle) and not faits.has("%s.%s.%s" % [id, o["id"], cle]):
				reste.append(cle)
		return reste
	var cible := String(o.get("cible", ""))
	if lieux.has(cible):
		return [cible]
	# Le personnage attend dans un bâtiment : dehors, on montre la porte.
	var piece := String((((donnees.get("pnj", {}) as Dictionary).get(cible, {})) as Dictionary).get("piece", ""))
	if piece != "" and lieux.has("porte_" + piece) and String(interieurs.get("dedans")) == "":
		_via_porte["porte_" + piece] = true
		return ["porte_" + piece]
	return []


func _balise(id: String) -> MeshInstance3D:
	if balises.has(id):
		return balises[id]
	var mi := MeshInstance3D.new()
	var m := CylinderMesh.new()
	m.top_radius = 0.35
	m.bottom_radius = 0.35
	m.height = 16.0
	m.radial_segments = 10
	m.cap_top = false
	m.cap_bottom = false
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(1.0, 0.84, 0.35, 0.14)
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.material = mat
	mi.mesh = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = (lieux[id] as Vector3) + Vector3(0, 8.0, 0)
	# La colonne s'efface quand on arrive dessus, et ne se voit pas de l'autre bout de la ville.
	mi.visibility_range_begin = 8.0
	mi.visibility_range_begin_margin = 4.0
	mi.visibility_range_end = 260.0
	mi.visibility_range_end_margin = 40.0
	mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	add_child(mi)
	balises[id] = mi
	return mi


func _process(delta: float) -> void:
	if not pret:
		return
	_temps += delta
	var piece := String(interieurs.get("dedans"))
	var dehors := piece == ""
	if piece != _piece_vue:
		_piece_vue = piece
		_peupler(piece)
		survie.larcin.garnir(piece)
		# Un objectif qui demande d'entrer quelque part.
		var q_id := quete_active()
		if piece != "" and String(objectif_courant(q_id).get("piece", "")) == piece:
			accomplir(q_id, String(objectif_courant(q_id)["id"]))
	if piece == "theatre" and drapeaux.has("faux_bravo") and not drapeaux.has("faux_coupe") and _temps > _prochain_faux:
		_prochain_faux = _temps + 3.5
		_bulle(Vector3(10.6, 1.4, 8.4), "CLAP CLAP CLAP\n(enregistré)", Color(0.95, 0.42, 0.82))
		Sons.jouer_ici("applaudissements_faux", _theatre().global_position + Vector3(10.4, 0.62, 8.4), 2.0)
	var libre: bool = not dialogue.ouvert and not epreuve.ouverte and principal.get_node_or_null("Cinematique") == null and not interieurs.get("occupe")
	visible = dehors
	bandeau.visible = not occupe()
	var agite: bool = survie.guet.visible or survie.bagarre.touches_affichees()
	if agite != _agite:
		_agite = agite
		_rafraichir()
	if papiers:
		papiers.emitting = String(objectif_courant("Q02").get("id", "")) == "imprimante"
	if fmod(_temps, 0.5) < delta:
		_maj_compteurs()
	# Personnage le plus proche, à portée de voix.
	proche = ""
	var mieux := PORTEE
	var grimpe: bool = joueur.get("grimpe") == true      # les deux mains prises
	if libre and a_bord == null and not grimpe:
		for id in pnj:
			if not (pnj[id] as Node3D).visible:
				continue   # l'arme n'est plus sur son mur
			var d := (pnj[id] as Node3D).global_position.distance_to(joueur.global_position)
			var fiche_i: Dictionary = (donnees["pnj"] as Dictionary).get(id, {})
			if d < minf(mieux, float(fiche_i.get("portee", PORTEE))):
				mieux = d
				proche = id
	var a_pied: bool = libre and dehors and a_bord == null and not joueur.get("camera_libre") and not grimpe
	if a_pied and proche != "" and _se_cacher_d_abord():
		proche = ""
	# À défaut de personnage : la chose du décor la plus proche (banc, fontaine, passant…).
	vehicule_proche = survie.transports.a_quai() if a_pied and proche == "" and not joueur.get("assis") else null
	curiosite = _curiosite_proche() if a_pied and proche == "" and vehicule_proche == null else []
	var tactile := Tactile.actif()
	var action := ""
	if a_bord != null:
		action = survie.transports.verbe()
	elif survie.larcin.en_cours():
		action = survie.larcin.verbe_arret()
	elif proche != "":
		var fiche_p: Dictionary = (donnees.get("pnj", {}) as Dictionary).get(proche, {})
		action = "%s %s" % [String(fiche_p.get("verbe", "parler à")), String(fiche_p.get("nom", proche))]
	elif joueur.get("assis"):
		action = "sortir de sa cachette" if String(joueur.get("cachette")) != "" else "se lever"
	elif vehicule_proche != null:
		action = "monter dans %s" % survie.transports.nom_du(vehicule_proche)
	elif _cachette_proche():
		action = "se cacher dans le massif" if curiosite[0] == "massif" else "se cacher derrière un journal"
	elif not curiosite.is_empty():
		var fiche_c: Dictionary = (donnees.get("curiosites", {}) as Dictionary).get(curiosite[0], {})
		action = "%s %s" % [String(fiche_c.get("verbe", "examiner")), String(fiche_c.get("nom", curiosite[0]))]
	if occupe():
		action = ""
	invite.visible = action != "" and not journal.visible and not tactile
	bouton_parler.visible = action != "" and not journal.visible and tactile
	if action != "":
		invite.text = "E : %s" % action
		bouton_parler.text = action[0].to_upper() + action.substr(1)
	_action = action
	if doigts:
		if bouton_parler.text == Tactile.verbe(action):
			bouton_parler.visible = false   # « Se lever » : le bouton rond le dit déjà
		if joueur.get("camera_libre"):
			_action = "revenir au roi"
		doigts.montrer(libre and not occupe())
		doigts.voyager(a_bord != null and not joueur.get("camera_libre"))
		doigts.proposer(_action if _action != "" else survie.seconde_action(), survie.equipement.frappe_au_doigt() and not joueur.get("camera_libre"))
	# Pixel sautille sur place.
	if pnj.has("pixel") and (pnj["pixel"] as Node3D).has_meta("modele"):
		((pnj["pixel"] as Node3D).get_meta("modele") as Node3D).position.y = absf(sin(_temps * 5.0)) * 0.04 if fmod(_temps, 3.0) < 1.2 else 0.0
	# Repères atteints à pied.
	var actives := cibles()
	if a_pied and not joueur.get("assis"):
		var id_q := quete_active()
		for cle in actives:
			if pnj.has(cle) or (_via_porte.has(cle) and cle != String(objectif_courant(id_q).get("cible", ""))):
				continue
			if (lieux[cle] as Vector3).distance_to(joueur.global_position) < RAYON_REPERE and joueur.is_on_floor():
				var fiche: Dictionary = (donnees.get("reperes", {}) as Dictionary).get(cle, {})
				var o := objectif_courant(id_q)
				if accomplir(id_q, String(o["id"]), cle):
					annoncer(String(fiche.get("texte", "")), 6.0)
				break
	# Colonnes dorées et losanges à l'écran.
	for id in balises:
		(balises[id] as MeshInstance3D).visible = id in actives
	for id in losanges:
		(losanges[id] as Label).visible = false
	var camera := get_viewport().get_camera_3d()
	if camera == null or not dehors or occupe():
		return
	var ecran := get_viewport().get_visible_rect().size
	for cle in actives:
		# Une colonne dorée marque un lieu ; un personnage n'a que le losange au-dessus de lui.
		if not pnj.has(cle):
			_balise(cle).visible = true
		var p: Vector3 = (lieux[cle] as Vector3) + Vector3(0, 2.4, 0)
		if pnj.has(cle):
			p.y = (lieux[cle] as Vector3).y + float((((donnees.get("pnj", {}) as Dictionary).get(cle, {})) as Dictionary).get("hauteur", 1.6)) + 0.9
		var l := _losange(cle)
		var distance := (lieux[cle] as Vector3).distance_to(joueur.global_position)
		var pos := camera.unproject_position(p)
		if camera.is_position_behind(p):
			pos = Vector2(ecran.x - pos.x, ecran.y * 0.9)
		pos = pos.clamp(Vector2(40, 110), ecran - Vector2(400 if tactile else 120, 150))
		l.position = pos - Vector2(40, 20)
		l.text = "◆ %d m" % int(distance)
		l.visible = distance > (PORTEE if pnj.has(cle) else RAYON_REPERE) and not noms_caches
	if _temps - _derniere_sauvegarde > 20.0:
		sauvegarder()


func _losange(id: String) -> Label:
	if losanges.has(id):
		return losanges[id]
	var l := _etiquette(22)
	l.add_theme_color_override("font_color", Color(1.0, 0.84, 0.35))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(l)
	losanges[id] = l
	return l


func _unhandled_input(event: InputEvent) -> void:
	if not pret or dialogue.ouvert or epreuve.ouverte:
		return
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_N:
		basculer_noms()
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F1:
		# L'aide de la visite libre (touches, lieux 1 à 9) est repliée pendant l'histoire.
		aide_voulue = not aide_voulue
		_alleger(journal.visible)
	elif event.is_action_pressed(&"journal"):
		basculer_journal()
	elif journal.visible and event is InputEventKey and event.pressed and event.physical_keycode == KEY_ESCAPE:
		basculer_journal()
	elif event.is_action_pressed(&"interagir") and not journal.visible:
		get_viewport().set_input_as_handled()
		agir()


func basculer_noms() -> void:
	noms_caches = not noms_caches
	_alleger(false)
	annoncer("Noms des lieux et repères : %s%s" % ["cachés" if noms_caches else "affichés", "" if Tactile.actif() else " (touche N)"], 2.5)


## Écarte les jauges, l'objectif et le bandeau du trou de la caméra.
func _ecarter(gauche: float, droite: float) -> void:
	survie.ecarter(gauche)
	panneau_objectif.offset_right = -16.0 - droite
	panneau_objectif.offset_left = -600.0 - droite
	bandeau.offset_left = 300.0 + gauche
	bandeau.offset_right = -380.0 - droite


## Le bouton « Action » du téléphone, ou l'étiquette au-dessus de lui.
func agir_au_doigt() -> void:
	if _temps < _pas_avant:
		return
	if joueur.get("camera_libre"):
		joueur.call("basculer_camera_libre")
	elif _action != "":
		agir()
	elif survie.seconde_action() != "":
		survie.call("_agir")
	else:
		annoncer("Rien à faire ici : approchez-vous d'un personnage ou d'un objet.", 2.5)


## Le bouton Retour d'Android : referme ce qui est ouvert. Faux s'il n'y avait rien à refermer.
func fermer_panneau() -> bool:
	if survie.ouvert:
		survie.fermer()
	elif journal.visible:
		basculer_journal()
	elif epreuve.ouverte:
		epreuve.fermer(false)
	else:
		return dialogue.ouvert   # une conversation se termine en parlant
	return true


# --- Interface --------------------------------------------------------------------

func _etiquette(taille: int) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_outline_color", Color(0.15, 0.1, 0.25))
	l.add_theme_constant_override("outline_size", 6)
	return l


func _interface() -> void:
	couche = CanvasLayer.new()
	couche.layer = 20
	add_child(couche)
	doigts = principal.get("tactile") as CanvasLayer
	var tactile := Tactile.actif()
	panneau_objectif = _etiquette(20 if tactile else 19)
	panneau_objectif.anchor_left = 1.0
	panneau_objectif.anchor_right = 1.0
	panneau_objectif.offset_left = -600
	panneau_objectif.offset_right = -16
	panneau_objectif.offset_top = 12
	panneau_objectif.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	panneau_objectif.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panneau_objectif.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(panneau_objectif)
	invite = _etiquette(24)
	invite.anchor_left = 0.0
	invite.anchor_right = 1.0
	invite.anchor_top = 0.74
	invite.anchor_bottom = 0.8
	invite.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	invite.visible = false
	invite.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(invite)
	bandeau = _etiquette(24)
	bandeau.anchor_left = 0.1
	bandeau.anchor_right = 0.9
	bandeau.anchor_top = 0.82
	bandeau.anchor_bottom = 0.95
	if tactile:   # entre le joystick et les boutons ronds
		bandeau.anchor_left = 0.0
		bandeau.anchor_right = 1.0
		bandeau.offset_left = 300
		bandeau.offset_right = -380
		bandeau.anchor_top = 1.0
		bandeau.anchor_bottom = 1.0
		bandeau.offset_top = -130
		bandeau.offset_bottom = -14
	bandeau.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	bandeau.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	bandeau.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	bandeau.grow_vertical = Control.GROW_DIRECTION_BEGIN   # un long message monte, il ne sort pas de l'écran
	bandeau.modulate.a = 0.0
	bandeau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	couche.add_child(bandeau)
	bouton_parler = survie.bouton_tactile("etiquette", "", agir_au_doigt)
	if doigts:
		survie.bouton_tactile("barre", "Journal", basculer_journal, 1).visible = true
		doigts.action_demandee.connect(agir_au_doigt)
		doigts.marges_changees.connect(_ecarter)
		_ecarter(doigts.zone.offset_left, -doigts.zone.offset_right)
		doigts.noms_demandes.connect(basculer_noms)
	# Le journal des quêtes.
	journal = PanelContainer.new()
	journal.anchor_left = 0.2
	journal.anchor_right = 0.8
	journal.anchor_top = 0.12
	journal.anchor_bottom = 0.88
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.97, 0.93, 0.82, 0.97)
	style.border_color = Color(0.40, 0.26, 0.16)
	style.set_border_width_all(5)
	style.set_corner_radius_all(10)
	style.set_content_margin_all(28)
	journal.add_theme_stylebox_override("panel", style)
	journal.theme = Survie.theme_boutons()
	journal.visible = false
	couche.add_child(journal)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 12)
	journal.add_child(colonne)
	texte_journal = Label.new()
	texte_journal.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	texte_journal.add_theme_font_size_override("font_size", 22)
	texte_journal.add_theme_color_override("font_color", Color(0.20, 0.13, 0.10))
	texte_journal.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	# Le journal s'allonge avec la partie : il défile, au doigt ou à la molette.
	_defile_journal = ScrollContainer.new()
	_defile_journal.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_defile_journal.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	colonne.add_child(_defile_journal)
	_defile_journal.add_child(texte_journal)
	var bas := HBoxContainer.new()
	bas.alignment = BoxContainer.ALIGNMENT_END
	bas.add_theme_constant_override("separation", 14)
	colonne.add_child(bas)
	bouton_nouvelle = Button.new()
	bouton_nouvelle.text = "Recommencer l'histoire"
	bouton_nouvelle.add_theme_font_size_override("font_size", 20)
	bouton_nouvelle.focus_mode = Control.FOCUS_NONE
	bouton_nouvelle.pressed.connect(_recommencer)
	bouton_nouvelle.custom_minimum_size = Vector2(0, 60 if tactile else 0)
	bas.add_child(bouton_nouvelle)
	var fermer := Button.new()
	fermer.text = "Fermer"
	fermer.add_theme_font_size_override("font_size", 20)
	fermer.focus_mode = Control.FOCUS_NONE
	fermer.pressed.connect(basculer_journal)
	fermer.custom_minimum_size = Vector2(150, 60) if tactile else Vector2.ZERO
	bas.add_child(fermer)


func _rafraichir() -> void:
	var id := quete_active()
	var o := objectif_courant(id)
	if id == "" or o.is_empty():
		panneau_objectif.text = "" if id == "" else "%s\nÀ suivre dans une prochaine version" % String(_quete(id).get("titre", ""))
	else:
		var ligne := String(o.get("texte", ""))
		if int(o.get("compte", 1)) > 1:
			ligne += " (%d/%d)" % [_compte(id, o), int(o["compte"])]
		panneau_objectif.text = "%s\n▸ %s" % [String(_quete(id).get("titre", "")), ligne]
	if not _agite and not Tactile.actif():
		if survie.equipement.portee != "":
			panneau_objectif.text += "\nR : dégainer, rengainer   Clic gauche : frapper"
		panneau_objectif.text += "\nI : sac   J : journal   N : noms des lieux   M : son   F1 : aide"
	texte_journal.text = _texte_journal()
	_maj_studio()


func _texte_journal() -> String:
	var t := "« Les Emmerdes Royales »\nJournal de René, roi sans papiers\n" if objets.has("journal") else "Journal\n"
	for id in (donnees.get("quetes", {}) as Dictionary):
		if not quetes.has(id):
			continue
		var q := _quete(id)
		var finie := String(quetes[id]) == "finie"
		t += "\n%s  %s\n" % ["✔" if finie else "▸", String(q.get("titre", id))]
		if finie:
			continue
		t += "%s\n" % String(q.get("resume", ""))
		var courant := objectif_courant(id)
		for o in q.get("objectifs", []):
			var fait := faits.has("%s.%s" % [id, o["id"]])
			if not fait and courant.get("id", "") != o["id"]:
				continue
			var ligne := String(o.get("texte", ""))
			if int(o.get("compte", 1)) > 1:
				ligne += " (%d/%d)" % [mini(_compte(id, o), int(o["compte"])), int(o["compte"])]
			t += "    %s %s\n" % ["☑" if fait else "☐", ligne]
		if q.get("a_suivre", false) and courant.is_empty():
			t += "    À suivre dans une prochaine version.\n"
	t += domaine.journal() + sommets.journal()
	var sceaux := 0
	for cle in donnees.get("sceaux", []):
		if objets.has(cle):
			sceaux += 1
	t += "\nSceaux temporels : %d sur %d\n" % [sceaux, (donnees.get("sceaux", []) as Array).size()]
	if quetes.has("Q03"):
		t += "Réputation sur la place : %s (%+d)\n" % [_mot_reputation(), reputation]
	if survie.larcin.delits > 0:
		t += "Casier de ce siècle : %d délit%s signalé%s\n" % [survie.larcin.delits, "s" if survie.larcin.delits > 1 else "", "s" if survie.larcin.delits > 1 else ""]
	if survie.trafic.etat == "livraison":
		t += "Guignolet de contrebande : %d bouteille%s à livrer (les passants à la cerise)\n" % [survie.trafic.restantes(), "s" if survie.trafic.restantes() > 1 else ""]
	elif survie.trafic.etat == "prime":
		t += "Tournée finie : Tonton Griotte vous attend dans son impasse\n"
	if survie.larcin.dettes.has("griotte"):
		t += "Ardoise chez Tonton Griotte : %s\n" % survie.euros(int(survie.larcin.dettes["griotte"]))
	var noms: Dictionary = donnees.get("objets", {})
	var liste := PackedStringArray()
	for cle in noms:
		if objets.has(cle):
			liste.append(String(noms[cle]))
	if not liste.is_empty():
		t += "Objets : %s.\n" % ", ".join(liste)
	# Livrer un client n'est pas une curiosité : il ne compte pas.
	t += "Curiosités de ce siècle examinées : %d sur %d" % [vus.size(), (donnees.get("curiosites", {}) as Dictionary).size() - 1]
	return t


func basculer_journal() -> void:
	if not pret or dialogue.ouvert or epreuve.ouverte or survie.ouvert:
		return
	journal.visible = not journal.visible
	_defile_journal.scroll_vertical = 0
	Sons.jouer("papier", -4.0)
	bouton_nouvelle.text = "Recommencer l'histoire"
	joueur.set("bloque", journal.visible)
	_alleger(journal.visible)
	if not OS.has_feature("mobile"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if journal.visible else Input.MOUSE_MODE_CAPTURED
	_rafraichir()


## Deux appuis pour éviter d'effacer la partie par erreur.
func _recommencer() -> void:
	if bouton_nouvelle.text != "Confirmer : tout effacer ?":
		bouton_nouvelle.text = "Confirmer : tout effacer ?"
		return
	effacer_sauvegarde()
	pret = false
	Cinematique.desactive = false
	get_tree().reload_current_scene()


var _tween_bandeau: Tween


## Phrase qui s'affiche quelques secondes en bas de l'écran.
func annoncer(phrase: String, duree := 4.0) -> void:
	if phrase == "":
		return
	bandeau.text = phrase
	Sons.dire_annonce(phrase)
	# Une nouvelle phrase remplace la précédente : sans cela, la fin de l'ancienne effaçait la nouvelle.
	if _tween_bandeau:
		_tween_bandeau.kill()
	_tween_bandeau = create_tween()
	var tw := _tween_bandeau
	tw.tween_property(bandeau, "modulate:a", 1.0, 0.25)
	tw.tween_interval(duree)
	tw.tween_property(bandeau, "modulate:a", 0.0, 0.6)


# --- Sauvegarde ---------------------------------------------------------------------

func sauvegarder() -> void:
	if not pret:
		return
	_derniere_sauvegarde = _temps
	var etat := {"schema": SCHEMA, "quetes": quetes, "faits": faits, "drapeaux": drapeaux, "objets": objets, "curiosites": vus, "reputation": reputation, "survie": survie.etat()}
	# La position n'est gardée que dehors, les pieds au sol : on ne reprend jamais dans un mur.
	var ancien := _lire_sauvegarde()
	if String(interieurs.get("dedans")) == "" and joueur.is_on_floor() and Relief.dehors(joueur.global_position) and a_bord == null and not joueur.get("assis"):
		var p := joueur.global_position
		etat["position"] = [snappedf(p.x, 0.01), snappedf(p.y + 0.1, 0.01), snappedf(p.z, 0.01)]
		etat["lacet"] = float(joueur.get("lacet"))
	elif ancien.has("position"):
		etat["position"] = ancien["position"]
		etat["lacet"] = ancien.get("lacet", 0.0)
	# Écriture dans un fichier provisoire, puis échange : une coupure ne casse pas la partie.
	var f := FileAccess.open(fichier + ".tmp", FileAccess.WRITE)
	if f == null:
		return
	f.store_string(JSON.stringify(etat, "\t"))
	f.close()
	var dossier := DirAccess.open("user://")
	if dossier == null:
		return
	var nom := fichier.get_file()
	if dossier.file_exists(nom):
		dossier.rename(nom, nom + ".bak")
	dossier.rename(nom + ".tmp", nom)
