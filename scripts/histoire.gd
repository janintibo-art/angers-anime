extends Node3D
## L'histoire du jeu, « René, ça déraille ! » : quêtes, personnages à qui parler, repères à
## atteindre et sauvegarde. Les textes sont dans donnees/histoire.json.
##
## E (ou X à la manette, bouton « Parler » sur téléphone) : parler au personnage proche.
## Où en sont les quêtes et comment y aller : guide.gd, et les pages du menu du roi (menu_roi.gd).
##
## Les touches 1 à 9 (visite libre) ne valident rien : seuls la marche jusqu'à une colonne de fils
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
const Apparence := preload("res://scripts/apparence.gd")
const Invite := preload("res://scripts/invite.gd")
const Repere := preload("res://scripts/repere.gd")
const CaseManga := preload("res://scripts/case_manga.gd")
const Effets := preload("res://scripts/effets.gd")
const Fils := preload("res://scripts/fils.gd")
const DecorsQuetes := preload("res://scripts/decors_quetes.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Casque := preload("res://scripts/casque.gd")
const Parties := preload("res://scripts/parties.gd")
const Colombier := preload("res://scripts/colombier.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Chemin := preload("res://scripts/chemin.gd")
const Guide := preload("res://scripts/guide.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Causerie := preload("res://scripts/causerie.gd")
const Habitants := preload("res://scripts/habitants.gd")
const Logis := preload("res://scripts/logis.gd")
const Trouvailles := preload("res://scripts/trouvailles.gd")
const Portage := preload("res://scripts/portage.gd")
const Squats := preload("res://scripts/squats.gd")
const Dessous := preload("res://scripts/dessous.gd")
const Promenade := preload("res://scripts/promenade.gd")
const Tresors := preload("res://scripts/tresors.gd")
const Coins := preload("res://scripts/coins.gd")
const Peche := preload("res://scripts/peche.gd")
const Ecurie := preload("res://scripts/ecurie.gd")
const Visites := preload("res://scripts/visites.gd")
const MaisonBavarde := preload("res://scripts/maison_bavarde.gd")
const Souvenirs := preload("res://scripts/souvenirs.gd")
const Orgue := preload("res://scripts/orgue.gd")
const LigneZ := preload("res://scripts/ligne_z.gd")
const Piquet := preload("res://scripts/piquet.gd")
const PORTEE := 3.2
const RAYON_REPERE := 6.0
const CASE_LIGNES := 40.0
## Tonton Griotte tient boutique entre deux murs, au fond d'une cour au nord du Ralliement.
## Son bric-à-brac est posé par trafic.gd.
const IMPASSE := Vector3(317.2, 0.0, -190.6)
const ENTREE_IMPASSE := Vector3(311.5, 0.0, -196.0)
## Plus petit massif (échelle du modèle) où un roi tient accroupi.
const MASSIF_ASSEZ_GRAND := 0.72
## On appelle quelqu'un d'un peu plus loin que l'on n'examine une borne.
const PORTEE_HABITANT := 3.0
## Le Clovis du théâtre est celui de la place : la même tête, donc la même mémoire.
const CERVEAU_DE := {"clovis_theatre": "clovis"}
## Ces scènes se jouent aussitôt, même déjà vues : une arrestation, une dette, une prime n'attendent pas la causette.
const SANS_DETOUR := ["sifflet_arrestation", "sifflet_recidive", "griotte_prime", "griotte_dette", "josiane_dette"]
## Ces étapes de l'histoire font parler toute la ville (donnees/causeries.json, « nouvelles »).
const NOUVELLES := {"Q02.recevoir_carte": "papiers", "Q04.demasquer": "clovis", "Q04.salut": "theatre", "Q05.rendre": "grelot", "Q06.billet": "orgue", "Q07.descendre": "tram_z", "Q08.traverser": "syndicat"}
## Ce que dit le roi (donnees/causeries.json) à ceux chez qui il revient pour affaires ; aux autres, « quete ».
const AFFAIRES := {"griotte": "affaires", "josiane": "taxi", "sifflet": "dossier"}

## Mis à vrai par le test des collisions, qui n'a pas besoin de l'histoire.
static var desactive := false
## Le fichier du règne en cours (parties.gd) ; les tests automatiques en utilisent un autre.
static var fichier := ""

var principal: Node3D
var joueur: CharacterBody3D
var interieurs: Node3D
var donnees := {}
var dialogue: Dialogue
var epreuve: Epreuve
var survie: Survie
var domaine: Domaine              # le tour du sud
var couchant: Domaine             # le tour de l'ouest
var sommets: Sommets
var guide: Guide
var rumeur: Rumeur
var habitants: Habitants
var logis: Logis
var trouvailles: Trouvailles
var portage: Portage
var squats: Squats
var dessous: Dessous
var promenade: Promenade
var tresors: Tresors
var coins: Coins
var peche: Peche
var ecurie: Ecurie
var visites: Visites
var maison: MaisonBavarde         # la Maison d'Adam, le soir
var souvenirs: Souvenirs          # ce que le roi raconte de sa vraie vie
var orgue: Orgue                  # la nuit de la cathédrale
var ligne_z: LigneZ               # le Tram Z, son quai et sa cabine
var piquet: Piquet                # le pont de Verdun occupé par les pigeons
var pret := false

# État sauvegardé.
var quetes := {}      # id -> "active" ou "finie"
var faits := {}       # "Q01.parler_pixel" -> vrai, "Q01.reperes.statue" -> vrai
var drapeaux := {}
var objets := {}
var vus := {}        # sortes de curiosités déjà examinées
var entendus := {}   # dialogues déjà joués : la fois d'après, on discute (causerie.gd)
var _causerie: Causerie       # la conversation en cours, si c'en est une
var _causeur: Object          # le passant qui parle, dans la rue

var pnj := {}         # id -> Node3D
var lieux := {}       # id -> Vector3 (repères et cibles des objectifs)
var balises := {}     # id -> colonne de fils (fils.gd)
var case: CaseManga
var _contrat: MultiMeshInstance3D     # la feuille que projette la tablette de Clovis
var _interlocuteur: Node3D
var proche := ""
var orientations := {}  # id -> angle (personnages qui ne se tournent pas vers le joueur)
var grille := {}         # case de 8 m -> liste de [sorte, position, angle]
var quartiers := {}      # quartiers du sud en place : case -> ce qu'on y a rangé dans la grille
var _notes: Variant = null      # ce qu'on range pour un quartier, afin de pouvoir l'oublier
var _segments := {}      # sorte de ligne -> {case de 40 m -> [[début, fin]]}
var curiosite := []   # [sorte, position, passant ou null] à portée, ou vide
var _salues := {}     # passant salué -> [combien de fois, quand, qui il était] : vie.gd fait resservir les passants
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
var _ou_sauve := Vector3.ZERO      # où se tenait le roi à la dernière page, et ce qu'elle disait
var _fond := ""

var couche: CanvasLayer
var panneau_objectif: RichTextLabel
var invite: Invite
var bandeau: Label
var _fond_bandeau: Panel
var bouton_parler: Button
var doigts: CanvasLayer    # les commandes tactiles, ou rien sur PC
var _action := ""          # ce que ferait la touche E ici
var _pas_avant := 0.0      # sur un téléphone, un appui de trop à la fin d'un dialogue ne le relance pas
var marques := {}     # id -> Repere
var camera_dialogue: Camera3D
## La touche N cache d'un coup les noms des lieux et les repères ; les réglages, l'un ou l'autre.
var noms_caches: bool:
	get: return not Qualite.option("noms") and not Qualite.option("reperes")


## Vrai si la sauvegarde contient ce drapeau (lu avant même de créer l'histoire).
static func sauvegarde_a(drapeau: String) -> bool:
	var s := _lire_sauvegarde()
	return (s.get("drapeaux", {}) as Dictionary).has(drapeau)


static func _lire_sauvegarde() -> Dictionary:
	return Parties.lire(fichier)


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
	dialogue.replique.connect(principal.acteurs.replique)
	case = CaseManga.new()
	add_child(case)
	dialogue.replique.connect(_mettre_en_case)
	epreuve = Epreuve.new()
	add_child(epreuve)
	epreuve.finie.connect(_fin_epreuve)
	survie = Survie.new()
	add_child(survie)
	survie.preparer(self, joueur)
	domaine = Domaine.new()
	domaine.name = "Domaine"
	add_child(domaine)
	domaine.preparer(self, joueur, "domaine")
	couchant = Domaine.new()
	couchant.name = "Couchant"
	add_child(couchant)
	couchant.preparer(self, joueur, "couchant")
	sommets = Sommets.new()
	sommets.name = "Sommets"
	add_child(sommets)
	sommets.preparer(self, joueur)
	rumeur = Rumeur.new()
	rumeur.name = "Rumeur"
	rumeur.histoire = self
	add_child(rumeur)
	rumeur.avis_change.connect(_avis_change)
	rumeur.rencontre.connect(_rencontre)
	habitants = Habitants.new()
	habitants.name = "Habitants"
	add_child(habitants)
	habitants.preparer(self, joueur, rumeur)
	logis = Logis.new()
	logis.name = "Logis"
	add_child(logis)
	logis.preparer(self)
	trouvailles = Trouvailles.new()
	trouvailles.name = "Trouvailles"
	add_child(trouvailles)
	trouvailles.preparer(self)
	portage = Portage.new()
	portage.name = "Portage"
	add_child(portage)
	portage.preparer(self)
	squats = Squats.new()
	squats.name = "Squats"
	add_child(squats)
	squats.preparer(principal, self)
	dessous = Dessous.new()
	dessous.name = "Dessous"
	principal.add_child(dessous)
	dessous.preparer(self)
	guide = Guide.new()
	guide.name = "Guide"
	principal.add_child(guide)            # et non ici : sous la ville, tout ce qui est à l'histoire se cache
	guide.preparer(self, joueur)
	promenade = Promenade.new()
	promenade.name = "Promenade"
	add_child(promenade)
	promenade.preparer(self)
	tresors = Tresors.new()
	tresors.name = "Tresors"
	add_child(tresors)
	tresors.preparer(self)
	coins = Coins.new()
	coins.name = "Coins"
	add_child(coins)
	coins.preparer(self)
	peche = Peche.new()
	peche.name = "Peche"
	add_child(peche)
	peche.preparer(self)
	ecurie = Ecurie.new()
	ecurie.name = "Ecurie"
	add_child(ecurie)
	ecurie.preparer(self)
	visites = Visites.new()
	visites.name = "Visites"
	add_child(visites)
	visites.preparer(self)
	maison = MaisonBavarde.new()
	maison.name = "Maison"
	add_child(maison)
	maison.preparer(self, joueur)
	souvenirs = Souvenirs.new()
	souvenirs.name = "Souvenirs"
	add_child(souvenirs)
	souvenirs.preparer(self, joueur)
	orgue = Orgue.new()
	orgue.name = "Orgue"
	add_child(orgue)
	orgue.preparer(self, joueur)
	ligne_z = LigneZ.new()
	ligne_z.name = "LigneZ"
	add_child(ligne_z)
	ligne_z.preparer(self, joueur)
	piquet = Piquet.new()
	piquet.name = "Piquet"
	add_child(piquet)
	piquet.preparer(self, joueur)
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
	maison.placer()
	var s := _lire_sauvegarde()
	quetes = s.get("quetes", {})
	faits = s.get("faits", {})
	drapeaux = s.get("drapeaux", {})
	objets = s.get("objets", {})
	vus = s.get("curiosites", {})
	reputation = int(s.get("reputation", 0))
	Chronique.compte = (s.get("chronique", {}) as Dictionary).duplicate()
	survie.charger(s.get("survie", {}))
	entendus = s.get("entendus", {})
	Repliques.charger(s.get("repliques", {}))
	rumeur.charger(s.get("gens", {}))
	logis.charger(s.get("logis", {}))
	squats.charger(s.get("squats", {}))
	dessous.charger(s.get("dessous", {}))
	guide.charger(s.get("guide", {}))
	tresors.charger(s.get("tresors", {}))
	peche.charger(s.get("peche", {}) if s.get("peche") is Dictionary else {})
	ecurie.charger(s.get("chevaux", {}) if s.get("chevaux") is Dictionary else {})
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
	ligne_z.placer()
	piquet.placer()
	_creer_pnj()
	maison.installer()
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
	Parties.geste = false
	_ou_sauve = joueur.global_position
	_fond = Parties.fond(_etat())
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
	# Devant chaque porte d'intérieur : là où mène la colonne de fils quand le personnage cherché est dedans.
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
	var guichet := DecorsQuetes.guichet()
	add_child(guichet)
	guichet.position = site
	guichet.rotation.y = angle
	if principal.lampes:
		principal.lampes.ajouter("Guichet", PackedVector3Array([site + base * Vector3(0, 2.3, 1.2)]))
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
	papiers.position = DecorsQuetes.IMPRIMANTE + Vector3(0, 0.95, 0.5)
	papiers.emitting = false
	guichet.add_child(papiers)
	_site_guichet = site
	lieux["bap"] = Relief.au_sol(site + base * Vector3(0, 0, 4.0))
	lieux["tampon"] = site + base * Vector3(0, 0.1, -0.85)
	lieux["imprimante"] = Relief.au_sol(site + base * (DecorsQuetes.IMPRIMANTE + Vector3(0, 0, 0.9)))
	for k in DecorsQuetes.PILES.size():
		lieux["pile_%d" % (k + 1)] = Relief.au_sol(site + base * (DecorsQuetes.PILES[k][0] + Vector3(0, 0, 0.55)))
	orientations["tampon"] = angle + PI


# --- Le studio de Clovis Click (Q03) -------------------------------------------------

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
	var studio := DecorsQuetes.studio()
	add_child(studio)
	studio.position = site
	studio.rotation.y = angle
	# Le texte de l'écran géant change avec la quête.
	ecran_studio = DecorsQuetes.ecriteau("", 52, Vector3(0, 3.5, -1.50), Color(0.55, 1.0, 0.95), Color(0.05, 0.1, 0.3))
	studio.add_child(ecran_studio)
	for k in DecorsQuetes.PUBS.size():
		lieux["pub_%d" % (k + 1)] = Relief.au_sol(site + base * (DecorsQuetes.PUBS[k] + Vector3(0, 0, 0.6)))
		orientations["pub_%d" % (k + 1)] = angle
	lieux["clovis"] = site + base * Vector3(0.3, 0.21, -0.2)
	orientations["clovis"] = angle + PI
	lieux["anneau"] = Relief.au_sol(site + base * Vector3(DecorsQuetes.ANNEAU.x, 0, DecorsQuetes.ANNEAU.z + 0.7))
	lieux["camera_clovis"] = Relief.au_sol(site + base * (DecorsQuetes.CAMERA + Vector3(0, 0, 0.6)))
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
			var e := DecorsQuetes.ecriteau("♥ %d,%d k" % [1 + (n * 37) % 90, (n * 7) % 10], 34, Vector3(0, 2.25, 0), Color(1.0, 0.5, 0.85), Color(0.15, 0.05, 0.2))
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
	if nom.begins_with("contrat"):
		_montrer_le_contrat(nom == "contrat")
		return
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
			_public(["HA HA HA !", "Hi hi !", "Ho ho !", "MDR"], Color(1.0, 0.9, 0.4), "rire")
			Sons.jouer("applaudissements", -12.0, 1.3)
		"public_bravo", "vrai_bravo":
			_public(["BRAVO !", "Clap clap !", "Encore !", "Vive le roi !"], Color(1.0, 0.95, 0.75), "bravo")
			Sons.jouer("applaudissements", -2.0)
			if nom == "vrai_bravo":
				drapeaux["faux_coupe"] = true
		"public_choc":
			_public(["!!", "Oh !", "Quoi ?!", "Scandale !"], Color(0.6, 0.9, 1.0), "choc")
		"public_larmes":
			_public(["Snif…", "Bouhouhou", "C'est si beau", "Snif !"], Color(0.6, 0.8, 1.0), "larmes")
			_larmes(salle)
		"faux_bravo":
			drapeaux["faux_bravo"] = true
			_prochain_faux = _temps


## La tablette de Clovis projette son contrat ; une fiente de pigeon plus tard, il tombe en pixels.
func _montrer_le_contrat(oui: bool) -> void:
	if not oui:
		if is_instance_valid(_contrat):
			Effets.effriter(_contrat)
		_contrat = null
	elif pnj.has("clovis") and not is_instance_valid(_contrat):
		_contrat = Effets.contrat()
		add_child(_contrat)
		# À côté de Clovis, face à la caméra, du côté que le roi ne cache pas.
		var lui: Vector3 = (pnj["clovis"] as Node3D).global_position
		var face := (get_viewport().get_camera_3d().global_position - lui) * Vector3(1, 0, 1)
		var droite := Vector3.UP.cross(face.normalized())
		var cote := -1.0 if droite.dot(joueur.global_position - lui) > 0.0 else 1.0
		_contrat.global_position = lui + droite * cote * 0.70 + Vector3(0, 1.32, 0)
		_contrat.rotation.y = atan2(face.x, face.z)
		Effets.deplier(_contrat)


## Un gag marqué « case » dans le fichier de textes : la case de manga s'affiche avec la réplique.
func _mettre_en_case(qui: String, r: Dictionary) -> void:
	case.fermer()
	if not r.has("case"):
		return
	for m: Node3D in Perso.parleurs(qui):
		if m.has_meta("fiche"):
			case.montrer(String(m.get_meta("fiche")), String(r["case"]), String(r.get("humeur", "joie")), String(r.get("geste", "")))
			return


## Des bulles s'élèvent au-dessus d'une douzaine de spectateurs pris au hasard.
func _public(mots: Array, couleur: Color, reaction := "") -> void:
	var salle := _theatre()
	if reaction != "" and salle.has_node("Public"):
		salle.get_node("Public").call("reagir", reaction)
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
	var e := DecorsQuetes.ecriteau(texte, 44, ou, couleur, Color(0.15, 0.08, 0.2))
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
		principal.acteurs.inscrire(modele, String(fiche["modele"]), String(fiche.get("nom", id)))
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
	logis.pnj_pose(id)
	if orientations.has(id):
		n.rotation.y = orientations[id]
	else:
		_tourner_vers(n, joueur.global_position)


## Caméra de dialogue : par-dessus l'épaule du roi, le personnage dans la moitié haute de
## l'image, au-dessus de la boîte de texte. Le roi se tourne vers celui qui lui parle. Dans le casque, pas de caméra : le joueur
## est le roi, et c'est lui qu'on tourne.
func _cadrer(n: Node3D, hauteur_tete: float) -> void:
	if joueur.get("camera_libre"):
		return
	if n.has_meta("regard"):
		_cadrer_au_loin(n.get_meta("regard"))
		return
	if Casque.en_ville():
		_tourner_vers(joueur.get("corps_visuel"), n.global_position)
		Casque.porte.faire_face(n.global_position + Vector3(0, hauteur_tete, 0))
		return
	_preparer_la_camera()
	var ici := joueur.global_position
	var dir := n.global_position - ici
	dir.y = 0
	if dir.length() < 0.2:
		return
	dir = dir.normalized()
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-dir.x, -dir.z)
	var cote := dir.cross(Vector3.UP)
	var tete := n.global_position + Vector3(0, hauteur_tete, 0)
	# On essaie l'épaule droite puis la gauche, et on se rapproche si un mur gêne. Le dos au mur, on les prend tous deux de profil :
	# sinon la caméra resterait dans la tête du roi.
	var espace := get_world_3d().direct_space_state
	var choix := ici + Vector3(0, 1.75, 0)
	for essai in [[1.2, 2.3], [-1.2, 2.3], [0.8, 1.4], [-0.8, 1.4],
			[2.3, 0.5], [-2.3, 0.5], [1.5, 0.6], [-1.5, 0.6]]:
		var p: Vector3 = ici - dir * float(essai[1]) + cote * float(essai[0]) + Vector3(0, 1.75, 0)
		var rayon := PhysicsRayQueryParameters3D.create(ici + Vector3(0, 1.5, 0), p, 1)
		if espace.intersect_ray(rayon).is_empty():
			choix = p
			break
	camera_dialogue.global_position = choix
	# « champ » : quelqu'un de tout petit, perché sur sa façade, se filme de plus près.
	camera_dialogue.fov = n.get_meta("champ", 52.0)
	if n.has_meta("champ"):
		camera_dialogue.look_at(tete - Vector3(0, hauteur_tete * 0.5 + 0.38, 0))
	else:
		camera_dialogue.look_at(tete.lerp(ici + Vector3(0, 1.0, 0), 0.35) - Vector3(0, 0.75, 0))
	camera_dialogue.current = true


func _preparer_la_camera() -> void:
	if camera_dialogue == null:
		camera_dialogue = Camera3D.new()
		camera_dialogue.near = 0.1
		camera_dialogue.far = 2500.0
		add_child(camera_dialogue)


## Un vitrail, une dame de six mètres : ce que l'on regarde est loin et haut. Le roi se met à la bonne place (« place ») et lève la tête
## vers « vers » ; la caméra recule derrière lui, au ras du sol, et les garde tous les deux dans l'image. Il reste tourné de ce côté.
func _cadrer_au_loin(r: Dictionary) -> void:
	var but: Vector3 = r["vers"]
	if Casque.en_ville():
		_tourner_vers(joueur.get("corps_visuel"), but)
		Casque.porte.faire_face(but)
		return
	_preparer_la_camera()
	var ici: Vector3 = r["place"]
	joueur.global_position = ici + Vector3(0, 0.05, 0)
	var dir := Vector3(but.x - ici.x, 0, but.z - ici.z).normalized()
	var lacet := atan2(-dir.x, -dir.z)
	joueur.set("lacet", lacet)
	(joueur.get("corps_visuel") as Node3D).rotation.y = lacet
	var champ := deg_to_rad(float(r.get("champ", 66.0)))
	var oeil := ici - dir * float(r.get("recul", 2.7)) + dir.cross(Vector3.UP) * float(r.get("cote", 0.55)) + Vector3(0, float(r.get("haut", 0.45)), 0)
	var tete := ici + Vector3(0, 1.75, 0) - oeil
	var elevation := atan2(tete.y, Vector2(tete.x, tete.z).length()) + atan(float(r.get("bas", 0.30)) * tan(champ * 0.5))
	var plat := Vector3(but.x - oeil.x, 0, but.z - oeil.z).normalized()
	camera_dialogue.global_position = oeil
	camera_dialogue.fov = rad_to_deg(champ)
	camera_dialogue.look_at(oeil + plat * cos(elevation) + Vector3.UP * sin(elevation))
	camera_dialogue.current = true


## Pendant un dialogue ou le livre du roi : on cache l'objectif et les noms de lieux qui flottent.
func _alleger(oui: bool) -> void:
	for n in (principal.get("ville") as Node3D).find_children("*", "Label3D", true, false):
		if not n.is_in_group("ecriteaux"):   # ceux-là sont peints sur un mur
			(n as Label3D).visible = not oui and (Qualite.option("noms") or not n.is_in_group("noms_lieux"))
	panneau_objectif.visible = not oui and panneau_objectif.text != "" and not tresors.en_tete()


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
	Rumeur.fait(NOUVELLES.get("%s.%s" % [id_quete, id_objectif], ""))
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
## epreuve:nom, reputation:+N, heure:jour, heure:soir ou heure:nuit, maison:… (maison_bavarde.gd), orgue:… (orgue.gd), tram:… (ligne_z.gd), piquet:… (piquet.gd), guet:amende ou guet:corvee (au poste), trafic:prendre, prime ou payer,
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
				if morceaux[1] in donnees.get("sceaux", []) and is_instance_valid(_interlocuteur):
					Effets.sceau(self, _interlocuteur.global_position.lerp(joueur.global_position, 0.45) + Vector3(0, 1.45, 0))
			objets[morceaux[1]] = true
		"retirer":
			objets.erase(morceaux[1])
		"guet", "trafic", "transport":
			survie.effet(e)
		"royaume":
			dessous.royaume.effet(morceaux[1])
		"fonds":
			dessous.fonds.effet(morceaux[1])
		"tresor":
			tresors.effet(morceaux[1])
		"peche":
			peche.effet(morceaux[1])
		"maison":
			maison.effet(morceaux[1])
		"orgue":
			orgue.effet(morceaux[1])
		"tram":
			ligne_z.effet(morceaux[1])
		"piquet":
			piquet.effet(morceaux[1])
		"heure":
			maison.heure(morceaux[1])
		"epreuve":
			if (donnees.get("epreuves", {}) as Dictionary).has(morceaux[1]):
				_epreuve_voulue = morceaux[1]


var _en_attente: Array = []


## Le roi retrouve ses jambes, et le joueur sa caméra.
func rendre_la_main() -> void:
	joueur.set("bloque", false)
	_pas_avant = _temps + 0.45
	_alleger(false)
	if not joueur.get("camera_libre"):
		(joueur.get("camera") as Camera3D).current = true


func _fin_dialogue() -> void:
	principal.acteurs.se_taire()
	case.fermer()
	if logis.soiree:
		logis.soiree.boite_fermee()        # la soirée continue
		return
	if is_instance_valid(_contrat):
		_contrat.queue_free()
	rendre_la_main()
	if _causerie != null:
		_finir_la_causerie()
	# Les objectifs gagnés dans le dialogue sont validés à la fin, pour ne pas couper la parole.
	for cible in _en_attente:
		accomplir(String(cible[0]), String(cible[1]), String(cible[2]) if cible.size() > 2 else "")
	_en_attente.clear()
	survie.apres_dialogue()
	tresors.apres_dialogue()
	peche.apres_dialogue()
	sauvegarder()
	maison.apres_dialogue()
	orgue.apres_dialogue()
	ligne_z.apres_dialogue()
	piquet.apres_dialogue()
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


## Vrai quand un dialogue, une épreuve, une boutique ou un menu occupe l'écran.
func occupe() -> bool:
	return dialogue.ouvert or epreuve.ouverte or survie.ouvert or survie.transports.occupe or logis.occupe() or squats.occupe() or dessous.occupe() or tresors.occupe() or peche.occupe() or orgue.occupe() or ligne_z.occupe() or piquet.occupe() or principal.ecran_pris()


## L'heure ou le temps ont changé : ce qui attend sur les trottoirs et ce que porte le roi changent de lumière.
func heure_changee() -> void:
	trouvailles.heure_changee()
	if pret:
		maison.regler()
		orgue.heure_changee()
		ligne_z.heure_changee()
	if String(interieurs.get("dedans")) == "":
		portage.eclairer()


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
		"heure":
			return int(principal.ambiance) == 2 if m[1] == "nuit" else maison.soir() == (m[1] == "soir")
	return false


## Engage la conversation avec un personnage (le plus proche si `id` est vide). Une scène écrite se joue une fois ; la
## fois d'après, la personne puise dans sa mémoire (causerie.gd), et le roi peut encore demander où en est sa quête.
func parler(id := "") -> bool:
	if not pret or dialogue.ouvert or epreuve.ouverte or survie.ouvert or survie.transports.occupe or logis.occupe() or squats.occupe() or dessous.occupe() or tresors.occupe() or peche.occupe() or orgue.occupe() or ligne_z.occupe() or piquet.occupe():
		return false
	if id == "":
		id = proche
	if not pnj.has(id):
		return false
	if logis.agir(id) or maison.bavarder(id) or orgue.agir(id) or orgue.bavarder(id) or ligne_z.agir(id) or ligne_z.bavarder(id) \
			or piquet.agir(id) or piquet.bavarder(id):
		return true
	var fiche: Dictionary = (donnees.get("pnj", {}) as Dictionary).get(id, {})
	var scenes: Array = (fiche.get("dialogues", []) as Array).filter(func(d: Dictionary) -> bool: return _condition(d.get("si", "")))
	if scenes.is_empty():
		return false
	var nom := String(scenes[0].get("dialogue", ""))
	var contenu: Dictionary = (donnees.get("dialogues", {}) as Dictionary).get(nom, {})
	if contenu.is_empty():
		return false
	if not orientations.has(id) and not fiche.get("objet", false):
		_tourner_vers(pnj[id], joueur.global_position)
	var hauteur := float(fiche.get("hauteur", 1.6))
	var deja := entendus.has(nom)
	entendus[nom] = true
	var c: Cerveau = rumeur.cerveaux.get(cerveau_de(id))
	if c == null:
		# Une chose déjà examinée : le même écriteau, mais le narrateur ne le relit pas à voix haute. Quelqu'un à qui l'on demande où en
		# est la quête, lui, le redit.
		var marque := "redite" if not fiche.get("objet", false) and str(scenes[0].get("si", "")).contains("objectif:") else "muet"
		_ouvrir(pnj[id], hauteur, _avec(contenu, marque) if deja else contenu)
	elif deja and not nom in SANS_DETOUR:
		var retour := _de_quoi_revenir(id, contenu, str(scenes[0].get("si", "")))
		return _causer(c, pnj[id], hauteur, null, retour.get("noeuds", {}), retour.get("debut", ""))
	else:
		rumeur.connaitre(c.id)
		if not deja:
			c.rencontres += 1
			rumeur.aimer(c, 2.0)
		c.noter("scene")
		_ouvrir(pnj[id], hauteur, contenu)
	return true


## Qui est ce personnage, pour La Rumeur : le Clovis du théâtre, Raymonde chez elle et dans la rue ont une seule tête.
func cerveau_de(id: String) -> String:
	return String((donnees["pnj"].get(id, {}) as Dictionary).get("cerveau", CERVEAU_DE.get(id, id)))


func _ouvrir(n: Node3D, hauteur: float, contenu: Dictionary) -> void:
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	invite.visible = false
	bouton_parler.visible = false
	_interlocuteur = n
	_cadrer(n, hauteur)
	_alleger(true)
	dialogue.ouvrir(contenu)


## Les répliques d'une scène, toutes marquées de la même façon (voir dialogue.gd).
func _avec(contenu: Dictionary, marque: String) -> Dictionary:
	var noeuds := {}
	for cle in contenu["noeuds"]:
		noeuds[cle] = (contenu["noeuds"][cle] as Dictionary).merged({marque: true})
	return {"debut": contenu["debut"], "noeuds": noeuds}


## La scène du moment, déjà vue : fait-elle encore avancer quelque chose ? Alors le roi pourra y revenir pendant la
## conversation. Un simple rappel de la quête est redit mot pour mot, puisqu'il l'a demandé.
func _de_quoi_revenir(id: String, contenu: Dictionary, regle: String) -> Dictionary:
	if (contenu["noeuds"] as Dictionary).values().any(func(n: Dictionary) -> bool: return n.has("effets")):
		return contenu
	return _avec(contenu, "redite") if regle.contains("objectif:") else {}


## Une conversation avec quelqu'un qui a de la mémoire. `m` : le passant, s'il est dans la rue. `ecrits`, `debut` : la
## scène à laquelle le roi peut revenir.
func _causer(c: Cerveau, n: Node3D, hauteur: float, m: Object = null, ecrits := {}, debut := "", sujet := "") -> bool:
	var causerie := Causerie.new(c, rumeur, self)
	if debut != "":
		causerie.extras = [{"sujet": sujet if sujet != "" else AFFAIRES.get(c.id, "quete"), "vers": debut}]
	var modele: Node3D = m.modele if m else n.get_meta("modele")
	Perso.nommer(modele, c.nom())
	if not causerie.commencer():
		annoncer(Causerie.silence(rumeur, rumeur.nom_de(c), m != null and m.immobile), 5.0)
		principal.acteurs.faire_un_signe(modele, m)
		return true
	_causerie = causerie
	_causeur = m
	if m:
		m.parle_au_roi = true
		m.geste = ""
		m.vers = Vector3.INF if m.immobile and not habitants.se_tourne(m) else joueur.global_position
		habitants.montrer_le_nom(m, false)
	_ouvrir(n, hauteur, {"debut": "causerie", "noeuds": ecrits.duplicate(), "source": causerie.noeud})
	return true


func _finir_la_causerie() -> void:
	var lignes := _causerie.bilan
	var chez := _causerie.invitation
	if _causeur:
		_causeur.parle_au_roi = false
		_causeur.pause = 1.2
		habitants.montrer_le_nom(_causeur, true)
	_causerie = null
	_causeur = null
	annoncer("\n".join(lignes), 5.0)
	if chez != "":
		logis.montrer_le_carton(chez)


## Quelqu'un change d'avis sur le roi en lui parlant. Ce que les autres en pensent dans son dos, il l'apprendra bien assez tôt.
func _avis_change(c: Cerveau, avant: int) -> void:
	if _causerie == null or _causerie.c != c:
		return
	var cle := ""
	if c.degre() == Cerveau.FACHE:
		cle = "fache"
	elif avant == Cerveau.FACHE:
		cle = "reconcilie"
	elif c.degre() > avant and c.degre() >= Cerveau.AMI:
		cle = "frere" if c.degre() == Cerveau.FRERE else "ami"
	if cle != "":
		_causerie.bilan.append(String(rumeur.textes["annonces"][cle]).format({"nom": c.nom()}))
		Sons.jouer("jingle_bon" if cle != "fache" else "jingle_objet", -4.0)


func _rencontre(c: Cerveau) -> void:
	if _causerie != null and _causerie.c == c:
		_causerie.bilan.append(String(rumeur.textes["annonces"]["rencontre"]).format({"nom": c.nom()}))


## Les gens d'Angers assez près du roi pour le voir faire, sans mur entre eux et lui.
func presents(rayon: float) -> Array:
	var l := habitants.pres(rayon).filter(func(id: String) -> bool: return _se_voient(habitants.en_ville[id].noeud))
	for id in pnj:
		var c := cerveau_de(id)
		var n: Node3D = pnj[id]
		if rumeur.cerveaux.has(c) and not c in l and n.is_visible_in_tree() and n.global_position.distance_to(joueur.global_position) < rayon and _se_voient(n):
			l.append(c)
	return l


func _se_voient(n: Node3D) -> bool:
	var a := joueur.global_position + Vector3(0, 1.6, 0)
	var b := n.global_position + Vector3(0, 1.9, 0)       # par-dessus son propre corps, qui est solide
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1, [joueur.get_rid()])).is_empty()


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


## Les objets de cette sorte à moins de `rayon` mètres d'un point : [[place, angle]…].
func objets_pres(sorte: String, centre: Vector3, rayon: float) -> Array:
	var l := []
	for x in range(floori((centre.x - rayon) / 8.0), floori((centre.x + rayon) / 8.0) + 1):
		for z in range(floori((centre.z - rayon) / 8.0), floori((centre.z + rayon) / 8.0) + 1):
			for c in grille.get(Vector2i(x, z), []):
				if c[0] == sorte and Vector2(c[1].x - centre.x, c[1].z - centre.z).length() < rayon:
					l.append([c[1], c[2]])
	return l


## La curiosité à portée la plus proche : [sorte, position, passant ou null, angle], ou un tableau vide.
func _curiosite_proche() -> Array:
	if souvenirs.raconte():
		return []             # il raconte : ni sonnette, ni lampadaire, ni passant à saluer ne lui coupe la parole
	var sortes: Dictionary = donnees.get("curiosites", {})
	var ici := joueur.global_position
	var choix := []
	var mieux := INF
	# Le joueur se tient pour de bon devant cette porte ou au bord de cette rue : ni sonnette, ni égout, ni bus, ni voiture.
	var vraie_rue := promenade.prive()
	var seuil := logis.porte_proche(ici) if not vraie_rue else []
	if not seuil.is_empty():
		mieux = 0.25          # la porte de quelqu'un : seul un habitant tout près compte davantage
		choix = ["porte_ami", seuil[0], null, 0.0, seuil[1]]
	var charge := portage.mains_prises()       # les bras pris, on peut rentrer chez soi, parler, attendre le bus, et c'est tout
	seuil = squats.porte_proche(ici) if not vraie_rue else []
	if not seuil.is_empty():
		mieux = 0.25
		choix = ["porte_squat", seuil[0], null, 0.0, seuil[1]]
	seuil = dessous.plaque_proche(ici) if not vraie_rue else []
	if not seuil.is_empty() and not charge:
		mieux = 0.25
		choix = ["plaque", seuil[0], null, 0.0, seuil[1]]
	seuil = souvenirs.proche(ici)        # se souvenir se fait partout, même les bras pris, même dans la vraie rue
	if not seuil.is_empty():
		mieux = 0.2
		choix = ["souvenir", seuil[0], null, 0.0, seuil[1]]
	if not charge:
		var t := trouvailles.proche(ici)
		if not t.is_empty() and 0.12 + 0.6 * float(t["pres"]) / Trouvailles.PORTEE < mieux:
			mieux = 0.12 + 0.6 * float(t["pres"]) / Trouvailles.PORTEE
			choix = ["trouvaille", t["ou"], null, 0.0, t]
	var case := Vector2i(floori(ici.x / 8.0), floori(ici.z / 8.0))
	for dx in [-1, 0, 1]:
		for dz in [-1, 0, 1]:
			for c in grille.get(case + Vector2i(dx, dz), []):
				if absf(c[1].y - ici.y) > 3.0:
					continue       # il est sur le toit d'à côté
				var d := Vector2(c[1].x - ici.x, c[1].z - ici.z).length()
				# On compare la distance rapportée au rayon : un petit objet tout proche passe avant un grand.
				var fiche: Dictionary = sortes[c[0]]
				var geste := String(fiche.get("action", ""))
				if charge and geste != "arret" or vraie_rue and geste == "arret" or Promenade.treve and geste == "fouiller":
					continue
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
		var cherche: String = habitants.voulu() if habitants else ""
		if vie:
			for m in vie.get("mobiles"):
				if m.modele == null or m.rame_blender or not (m.noeud as Node3D).visible:
					continue
				var d := (m.noeud as Node3D).global_position.distance_to(ici) / rayon
				if m.habitant != "":
					# Quelqu'un à qui parler vaut mieux qu'une borne ou qu'un inconnu.
					d *= rayon / PORTEE_HABITANT
					var poids := 0.05 if m.habitant == cherche else 0.4        # et celui qu'on est venu voir, mieux que tout
					if d < 1.0 and d * poids < mieux:
						mieux = d * poids
						choix = ["habitant", (m.noeud as Node3D).global_position, m, 0.0]
					continue
				if m.enfant or charge:
					continue
				# Un client de Griotte passe avant tout le reste.
				if d < 1.0 and survie.trafic.est_client(m):
					return ["client", (m.noeud as Node3D).global_position, m, 0.0]
				if d < 1.0 and d < mieux:
					mieux = d
					choix = ["passant", (m.noeud as Node3D).global_position, m, 0.0]
	if sortes.has("agent_guet") and not charge:
		var rayon := float((sortes["agent_guet"] as Dictionary).get("rayon", 2.8))
		for a in survie.guet.en_patrouille():
			var d: float = a.c.global_position.distance_to(ici) / rayon
			if d < 1.0 and d < mieux:
				mieux = d
				choix = ["agent_guet", a.c.global_position, a.c, 0.0]
	# Le train est long et il bouge : on cherche son flanc, pas son milieu.
	if sortes.has("train") and principal.get("gare") and mieux > 0.6 and not charge and not vraie_rue:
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
	if ecurie.action() != "":
		return ecurie.agir()
	if tresors.action() != "":
		tresors.creuser()
		return true
	if peche.au_port():
		return peche.commencer()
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
	if squats.chambre.id != "":
		return squats.servir()
	if dessous.dedans():
		return dessous.servir()
	if curiosite.is_empty() and souvenirs.raconte():
		return souvenirs.suite()
	if curiosite.is_empty() and peche.au_bord() and not portage.porte() and not promenade.prive():
		return peche.commencer()
	if curiosite.is_empty():
		return portage.porte() and String(interieurs.get("dedans")) == "" and not promenade.prive() and portage.poser_dehors()
	var sorte := String(curiosite[0])
	var fiche: Dictionary = (donnees.get("curiosites", {}) as Dictionary).get(sorte, {})
	if sorte == "porte_ami":
		return logis.sonner(curiosite[4])
	if sorte == "porte_squat":
		return squats.agir(curiosite[4])
	if sorte == "plaque":
		return dessous.soulever(curiosite[4])
	if sorte == "souvenir":
		return souvenirs.commencer(curiosite[4])
	if sorte == "trouvaille":
		portage.ramasser(curiosite[4])
		return true
	if _cachette_proche():
		return survie.guet.se_cacher(sorte, curiosite[1], float(curiosite[3]))
	if sorte == "client":
		return survie.trafic.livrer(curiosite[2])
	if sorte == "habitant":
		var h: Object = curiosite[2]
		var affaire: Dictionary = peche.affaire(h.habitant)
		return _causer(rumeur.cerveaux[h.habitant], h.noeud, habitants.yeux(h), h, affaire.get("noeuds", {}), affaire.get("debut", ""), affaire.get("sujet", ""))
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
	var phrase := ""
	match sorte:
		"passant":
			phrase = _salut_de(curiosite[2], fiche)
		"agent_guet":
			var nom := String(curiosite[2].nom)
			phrase = Repliques.tirer("curiosites/" + nom, Repliques.de(nom, repliques))
		"poubelle":
			phrase = survie.fouiller(curiosite[1])
		_:
			phrase = Repliques.tirer("curiosites/" + sorte, repliques)
	if sorte == "fontaine":
		survie.desalterer(curiosite[1])
	if curiosite[2] != null:
		# Le passant s'arrête un instant pour répondre.
		curiosite[2].pause = maxf(curiosite[2].pause, 5.0)
		if sorte == "agent_guet":
			curiosite[2].regarder(joueur.global_position)
		else:
			if phrase.begins_with("Passant"):
				curiosite[2].geste = "parler"
			curiosite[2].vers = joueur.global_position
	annoncer(phrase, 5.5)
	var cible: Vector3 = curiosite[1]
	var d := cible - joueur.global_position
	if Vector2(d.x, d.z).length() > 0.3:
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-d.x, -d.z)
	if fiche.has("geste"):
		joueur.call("geste", String(fiche["geste"]))
	_examinee(sorte)
	return true


## Ce qu'un inconnu répond au salut du roi : ce qu'il a entendu dire de lui, un mot du temps qu'il fait, ou ce qui lui
## passe par la tête. Salué deux fois, il s'en étonne ; ensuite, il n'a plus qu'un geste.
func _salut_de(m: Object, fiche: Dictionary) -> String:
	var nom := "Passante" if String(m.fiche) in survie.bagarre.PASSANTES else "Passant"
	Perso.nommer(m.modele, nom, true)      # « Passante » pour une femme : c'est sa bouche à elle qui bougera
	var h := Cerveau.heure()
	var deja: Array = _salues.get(m.get_instance_id(), [0, 0.0, ""])
	var fois := int(deja[0]) if h - float(deja[1]) < 90.0 and deja[2] == m.fiche else 0
	_salues[m.get_instance_id()] = [fois + 1, h, m.fiche]
	var mot := ""
	if fois == 1:
		mot = Repliques.tirer("passant/encore/" + nom, Repliques.de(nom, fiche.get("encore", [])), true)
	elif fois == 0:
		if randf() < 0.5:
			mot = _bruit_qui_court(nom, fiche.get("nouvelles", {}))
		var temps: String = "pluie" if principal.pluie else ["", "dore", "nuit"][int(principal.ambiance)]
		if mot == "" and fiche.has(temps) and randf() < 0.35:
			mot = Repliques.tirer("passant/%s/%s" % [temps, nom], Repliques.de(nom, fiche[temps]), true)
		if mot == "":
			var siennes := Repliques.de(nom, fiche["repliques"])
			mot = Repliques.tirer("passant/" + nom, siennes, true)
			if mot == "" and randf() < 0.15:      # tout a servi : le plus souvent, il ne reste qu'un geste
				mot = Repliques.la_plus_ancienne("passant/" + nom, siennes)
	if mot == "":
		principal.acteurs.faire_un_signe(m.modele, m)
		mot = Causerie.silence(rumeur, "l'inconnu" if nom == "Passant" else "l'inconnue")
	return mot


## Ce qui se raconte en ville sur le roi, du plus frais au plus ancien : chaque nouvelle a le temps de faire le tour des
## trottoirs, puis elle s'use.
func _bruit_qui_court(nom: String, mots: Dictionary) -> String:
	var h := Cerveau.heure()
	var frais := rumeur.nouvelles.keys().filter(func(n: String) -> bool:
		var age: float = h - float(rumeur.nouvelles[n]["a"])
		return mots.has(n) and age > 15.0 and age < 1500.0)
	frais.sort_custom(func(a: String, b: String) -> bool: return rumeur.nouvelles[a]["a"] > rumeur.nouvelles[b]["a"])
	for n in frais:
		var mot := Repliques.tirer("passant/%s/%s" % [n, nom], Repliques.de(nom, mots[n]), true)
		if mot != "":
			return mot
	return ""


## Première fois qu'on examine cette sorte de chose : la page des quêtes les compte.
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
		annoncer(Repliques.tirer("curiosites/banc", repliques), 5.5)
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
		if not reste.is_empty() or not o.has("dans"):
			return reste
	var cible := String(o.get("cible", ""))
	if lieux.has(cible):
		return [cible]
	# Le personnage attend dans un bâtiment, ou toute l'étape s'y passe (« dans ») : dehors, on montre la porte.
	var piece := String(o.get("dans", (((donnees.get("pnj", {}) as Dictionary).get(cible, {})) as Dictionary).get("piece", "")))
	if piece != "" and lieux.has("porte_" + piece) and String(interieurs.get("dedans")) == "":
		_via_porte["porte_" + piece] = true
		return ["porte_" + piece]
	return []


func _balise(id: String) -> MeshInstance3D:
	if not balises.has(id):
		var b := Fils.colonne()
		b.position = lieux[id]
		b.visibility_range_end = 260.0
		b.add_to_group("reperes")
		add_child(b)
		balises[id] = b
	return balises[id]


func _process(delta: float) -> void:
	if not pret:
		return
	_temps += delta
	_tenir_la_chronique(delta)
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
	var libre: bool = not dialogue.ouvert and not epreuve.ouverte and not logis.occupe() and not squats.occupe() and not dessous.occupe() and not tresors.occupe() and not peche.occupe() and not orgue.occupe() and not ligne_z.occupe() and not piquet.occupe() and principal.get_node_or_null("Cinematique") == null and not interieurs.get("occupe")
	visible = dehors
	bandeau.visible = not occupe() or squats.raconte() or dessous.raconte() or tresors.occupe() or peche.occupe()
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
	var mieux := INF
	var grimpe: bool = joueur.get("grimpe") == true      # les deux mains prises
	var en_selle := ecurie.en_selle()                    # à cheval, E ne sert qu'à en descendre
	if libre and a_bord == null and not grimpe and not logis.a_table and not en_selle and not orgue.orage:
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
	vehicule_proche = survie.transports.a_quai() if a_pied and proche == "" and not joueur.get("assis") and not promenade.prive() and not en_selle else null
	curiosite = _curiosite_proche() if a_pied and proche == "" and vehicule_proche == null and not en_selle else []
	var tactile := Tactile.actif()
	var action := ""
	if a_bord != null:
		action = survie.transports.verbe()
	elif ecurie.action() != "" and (libre or en_selle):
		action = ecurie.action()
	elif tresors.action() != "":
		action = tresors.action()
	elif peche.au_port():
		action = "pêcher"
	elif survie.larcin.en_cours():
		action = survie.larcin.verbe_arret()
	elif proche != "":
		var fiche_p: Dictionary = (donnees.get("pnj", {}) as Dictionary).get(proche, {})
		action = "%s %s" % [String(fiche_p.get("verbe", "parler à")), String(fiche_p.get("nom", proche))]
	elif joueur.get("assis"):
		action = "sortir de sa cachette" if String(joueur.get("cachette")) != "" else "se lever"
	elif vehicule_proche != null:
		action = "monter dans %s" % survie.transports.nom_du(vehicule_proche)
	elif squats.chambre.id != "":
		action = squats.action()
	elif dessous.dedans():
		action = dessous.action()
	elif not curiosite.is_empty() and curiosite[0] == "porte_ami":
		action = logis.verbe(curiosite[4])
	elif not curiosite.is_empty() and curiosite[0] == "porte_squat":
		action = squats.verbe(curiosite[4])
	elif not curiosite.is_empty() and curiosite[0] == "plaque":
		action = dessous.verbe(curiosite[4])
	elif not curiosite.is_empty() and curiosite[0] == "souvenir":
		action = "se souvenir"
	elif not curiosite.is_empty() and curiosite[0] == "trouvaille":
		action = "ramasser " + String(Trouvailles.fiche(curiosite[4]["nom"])["nom"])
	elif _cachette_proche():
		action = "se cacher dans le massif" if curiosite[0] == "massif" else "se cacher derrière un journal"
	elif not curiosite.is_empty():
		var fiche_c: Dictionary = (donnees.get("curiosites", {}) as Dictionary).get(curiosite[0], {})
		action = "%s %s" % [String(fiche_c.get("verbe", "examiner")), String(fiche_c.get("nom", curiosite[0]))]
		if curiosite[0] == "habitant":
			action = "parler " + habitants.a_qui(curiosite[2].habitant)
	elif souvenirs.raconte() and a_pied:
		action = "écouter la suite"
	elif peche.au_bord() and a_pied and not portage.porte() and not promenade.prive():
		action = "pêcher"
	elif portage.porte() and a_pied and not promenade.prive():
		action = "poser " + portage.le()
	if occupe():
		action = ""
	invite.dire("E : %s%s" % [action, ecurie.aide()] if action != "" and not tactile else "")
	bouton_parler.visible = action != "" and tactile and not tresors.en_fete()
	if action != "":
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
	# Colonnes de fils d'or et repères à l'écran.
	for id in balises:
		(balises[id] as MeshInstance3D).visible = id in actives
	for id in marques:
		(marques[id] as Repere).visible = false
	var camera := get_viewport().get_camera_3d()
	if camera == null or not dehors or occupe():
		return
	var ecran := get_viewport().get_visible_rect().size
	for cle in actives:
		# Une colonne dorée marque un lieu ; un personnage n'a que le repère au-dessus de lui.
		if not pnj.has(cle):
			# La colonne se défait par le haut à mesure qu'on arrive dessus.
			var reste := smoothstep(3.0, 13.0, (lieux[cle] as Vector3).distance_to(joueur.global_position))
			_balise(cle).visible = Qualite.option("reperes") and reste > 0.0
			(_balise(cle).material_override as ShaderMaterial).set_shader_parameter("tisse", reste)
		var p: Vector3 = (lieux[cle] as Vector3) + Vector3(0, 2.4, 0)
		if pnj.has(cle):
			p.y = (lieux[cle] as Vector3).y + float((((donnees.get("pnj", {}) as Dictionary).get(cle, {})) as Dictionary).get("hauteur", 1.6)) + 0.75
		var m := _marque(cle)
		# Le roi suit la pelote vers autre chose : la quête attend, sauf si elle est juste là.
		var ailleurs: bool = (guide.guide() and guide.vise["cle"] != "quete" or tresors.en_tete()) and (lieux[cle] as Vector3).distance_to(joueur.global_position) > 60.0
		m.visible = Qualite.option("reperes") and not ailleurs
		m.icone = "parler" if pnj.has(cle) and (lieux[cle] as Vector3).distance_to(joueur.global_position) < Repere.PRES else "lys"
		m.viser(camera, p, (lieux[cle] as Vector3).distance_to(joueur.global_position), ecran, Tactile.cadre())
	if _temps - _derniere_sauvegarde > 20.0:
		sauvegarder()


func _marque(id: String) -> Repere:
	if not marques.has(id):
		marques[id] = Repere.new()
		couche.add_child(marques[id])
		couche.move_child(marques[id], 0)
	return marques[id]


func _unhandled_input(event: InputEvent) -> void:
	if not pret or dialogue.ouvert or epreuve.ouverte:
		return
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_N:
		basculer_noms()
	elif event.is_action_pressed(&"interagir"):
		get_viewport().set_input_as_handled()
		agir()


## La feuille des touches (F1, scripts/options.gd) a été ouverte : plus besoin de le rappeler sous l'objectif.
func touches_vues() -> void:
	if not drapeaux.has("aide_vue"):
		drapeaux["aide_vue"] = true
		_rafraichir()


## Les noms des lieux suivent les réglages de confort ; les repères le font à chaque image.
func confort_change() -> void:
	_alleger(false)


func basculer_noms() -> void:
	var montrer := noms_caches
	Qualite.regler_confort("noms", montrer)
	Qualite.regler_confort("reperes", montrer)
	_alleger(false)
	annoncer("Noms des lieux et repères : %s%s" % ["affichés" if montrer else "cachés", "" if Tactile.actif() else " (touche N)"], 2.5)


## Écarte les jauges, l'objectif et le bandeau du trou de la caméra.
func _ecarter(gauche: float, droite: float) -> void:
	survie.ecarter(gauche)
	panneau_objectif.offset_right = -droite
	panneau_objectif.offset_left = -640.0 - droite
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
	elif epreuve.ouverte:
		epreuve.fermer(false)
	elif orgue.occupe():
		orgue.fermer()
	elif ligne_z.occupe():
		ligne_z.fermer()
	elif piquet.occupe():
		piquet.fermer()
	elif squats.amenager.ouvert:
		squats.amenager.fermer()
	else:
		return dialogue.ouvert   # une conversation se termine en parlant
	return true


# --- Interface --------------------------------------------------------------------

func _interface() -> void:
	couche = CanvasLayer.new()
	couche.layer = 20
	add_child(couche)
	doigts = principal.get("tactile") as CanvasLayer
	var tactile := Tactile.actif()
	panneau_objectif = RichTextLabel.new()
	panneau_objectif.bbcode_enabled = true
	panneau_objectif.fit_content = true
	panneau_objectif.scroll_active = false
	panneau_objectif.anchor_left = 1.0
	panneau_objectif.anchor_right = 1.0
	panneau_objectif.offset_left = -640
	panneau_objectif.offset_right = 0
	panneau_objectif.offset_top = 0 if tactile else 4
	panneau_objectif.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panneau_objectif.add_theme_stylebox_override("normal", Apparence.voile("droit", Vector2(20, 9), 0.55))
	panneau_objectif.add_theme_color_override("default_color", Apparence.CREME)
	panneau_objectif.add_theme_color_override("font_outline_color", Color(Apparence.ENCRE, 0.9))
	panneau_objectif.add_theme_constant_override("outline_size", 6)
	panneau_objectif.add_theme_constant_override("line_separation", -2)
	couche.add_child(panneau_objectif)
	invite = Invite.new()
	invite.anchor_top = 0.735
	invite.anchor_bottom = 0.735
	couche.add_child(invite)
	bandeau = Label.new()
	Apparence.sur_l_image(bandeau, 25)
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
	couche.add_child(bandeau)
	# Un voile sombre, juste derrière les mots.
	_fond_bandeau = Panel.new()
	_fond_bandeau.show_behind_parent = true
	_fond_bandeau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fond_bandeau.add_theme_stylebox_override("panel", Apparence.voile("centre", Vector2.ZERO, 0.72))
	bandeau.add_child(_fond_bandeau)
	bandeau.resized.connect(_border_bandeau)
	bouton_parler = survie.bouton_tactile("etiquette", "", agir_au_doigt)
	if doigts:
		doigts.action_demandee.connect(agir_au_doigt)
		doigts.marges_changees.connect(_ecarter)
		_ecarter(doigts.zone.offset_left, -doigts.zone.offset_right)


func _rafraichir() -> void:
	var id := quete_active()
	var o := objectif_courant(id)
	var titre := String(_quete(id).get("titre", ""))
	var lignes := PackedStringArray()
	if id != "" and o.is_empty():
		lignes.append("À suivre dans une prochaine version")
	elif id != "":
		var ligne := String(o.get("texte", ""))
		if int(o.get("compte", 1)) > 1:
			ligne += " (%d/%d)" % [_compte(id, o), int(o["compte"])]
		lignes.append(ligne)
	# Les touches sont sur une feuille à part (F1). On le rappelle tant qu'elle n'a pas été ouverte.
	if not _agite and not Tactile.actif() and not drapeaux.has("aide_vue"):
		lignes.append("[color=#c8c2d8]%s[/color]" % Casque.dire("F1 : les touches"))
	panneau_objectif.text = ""
	if titre != "" or not lignes.is_empty():
		panneau_objectif.text = "[right]%s %s\n%s[/right]" % [Apparence.dessin("lys", 26), _en_titre(titre, 25, Apparence.OR_CLAIR), "\n".join(lignes)]
	panneau_objectif.visible = panneau_objectif.text != "" and not occupe() and not (tresors and tresors.en_tete()) and not (souvenirs and souvenirs.raconte())
	_maj_studio()


static func _en_titre(texte: String, taille: int, couleur: Color) -> String:
	return "[font=res://interface/Almendra-Bold.ttf][font_size=%d][color=#%s]%s[/color][/font_size][/font]" % [taille, couleur.to_html(false), texte]


var _tween_bandeau: Tween


## Le voile du bandeau, à la mesure de ce qui y est écrit.
func _border_bandeau() -> void:
	var t := bandeau.get_theme_font("font").get_multiline_string_size(bandeau.text, HORIZONTAL_ALIGNMENT_CENTER, bandeau.size.x, bandeau.get_theme_font_size("font_size"))
	var place := Vector2(t.x + 150.0, t.y + 34.0)
	_fond_bandeau.position = (bandeau.size - place) * 0.5
	_fond_bandeau.size = place


## Phrase qui s'affiche quelques secondes en bas de l'écran. `voix` : qui la dit, quand ce sont des habitants qui parlent
## entre eux (voir dire_a_la_suite dans sons.gd).
func annoncer(phrase: String, duree := 4.0, voix: Array = []) -> void:
	if phrase == "":
		return
	bandeau.text = phrase
	_border_bandeau()
	if voix.is_empty():
		Sons.dire_annonce(phrase)
	else:
		Sons.dire_a_la_suite(voix)
	# Une nouvelle phrase remplace la précédente : sans cela, la fin de l'ancienne effaçait la nouvelle.
	if _tween_bandeau:
		_tween_bandeau.kill()
	_tween_bandeau = create_tween()
	var tw := _tween_bandeau
	tw.tween_property(bandeau, "modulate:a", 1.0, 0.25)
	tw.tween_interval(duree)
	tw.tween_property(bandeau, "modulate:a", 0.0, 0.6)


## Efface cette phrase-là avant son heure ; si une autre l'a remplacée, on n'y touche pas.
func effacer(phrase: String) -> void:
	if bandeau.text != phrase or _tween_bandeau == null:
		return
	_tween_bandeau.kill()
	_tween_bandeau = create_tween()
	_tween_bandeau.tween_property(bandeau, "modulate:a", 0.0, 0.4)


# --- Chronique et sauvegarde ----------------------------------------------------------

var _ici := Vector3.INF
var _bavarde := false


## Le temps qui passe, le chemin parcouru, les conversations : ce que la chronique du règne compte à chaque instant.
func _tenir_la_chronique(delta: float) -> void:
	Chronique.noter("duree", delta)
	var p := joueur.global_position
	var pas := Vector2(p.x - _ici.x, p.z - _ici.z).length() if _ici != Vector3.INF else 0.0
	_ici = p
	if joueur.get("assis"):
		Chronique.noter("assis", delta)
	elif a_bord == null and pas > 0.001 and pas < 1.0 and not joueur.get("camera_libre"):     # plus d'un mètre en une image : il a été déplacé
		Chronique.noter("a_cheval" if ecurie.en_selle() else "metres", pas)
	if dialogue.ouvert != _bavarde:
		_bavarde = dialogue.ouvert
		if _bavarde:
			Chronique.noter("bavardages")


## Ce que la chronique ne compte pas elle-même.
func etat_du_regne() -> Dictionary:
	var e := {"delits": survie.larcin.delits, "sommets": sommets.combien(), "curiosites": vus.size(), "domaine": domaine.combien() + couchant.combien(), "souvenirs": souvenirs.combien(), "sceaux": sceaux().size(),
		"riche": survie.argent / 10000.0, "fauche": 1.0 if survie.argent < 100 and Chronique.valeur("duree") > 900.0 else 0.0}
	if tresors.metres > 0.0:
		e["a_pied"] = tresors.metres
	if quetes.has("Q03"):
		e["reputation"] = _mot_reputation()
	var doit := 0
	for chez in survie.larcin.dettes:
		doit += int(survie.larcin.dettes[chez])
	if doit > 0:
		e["ardoise"] = survie.euros(doit)
	return e


## Les sceaux temporels déjà gagnés.
func sceaux() -> Array:
	return (donnees.get("sceaux", []) as Array).filter(func(cle: String) -> bool: return objets.has(cle))


## Où se tient le roi, en toutes lettres : une salle, un tram, une rue.
func ou_est_il() -> String:
	if promenade.prive():
		return "En promenade"
	var dedans := String(interieurs.get("dedans"))
	if dessous.dedans():
		return dessous.nom_du_lieu()
	if dedans != "":
		return String((interieurs.get("portes") as Dictionary).get(dedans, {}).get("nom", ""))
	if a_bord != null:
		return "À bord, " + survie.transports.nom_du(a_bord)
	return guide.nom_du_lieu(joueur.global_position)


## La fiche du règne, pour le menu et l'écran-titre (parties.gd).
func fiche() -> Dictionary:
	var id := quete_active()
	var o := objectif_courant(id)
	return {"date": int(Time.get_unix_time_from_system()), "duree": roundi(Chronique.valeur("duree")), "surnom": Chronique.surnom(etat_du_regne())[0],
		"lieu": ou_est_il(), "quete": String(_quete(id).get("titre", "")), "objectif": String(o.get("texte", "")), "argent": survie.argent,
		"sceaux": sceaux().size(), "tranquille": survie.tranquille, "version": str(ProjectSettings.get_setting("application/config/version", ""))}


## Le joueur a-t-il fait quelque chose ici depuis la dernière page ? Trois pas, un achat, une conversation ; ouvrir un menu
## n'est rien, et un jeu oublié sur une table non plus : il ferait une autre suite de celle qu'on joue ailleurs.
func a_joue(etat := {}) -> bool:
	return Parties.geste and (joueur.global_position.distance_to(_ou_sauve) > 2.0 or Parties.fond(etat if not etat.is_empty() else _etat()) != _fond)


func _etat() -> Dictionary:
	return {"schema": Parties.SCHEMA, "fiche": fiche(), "quetes": quetes, "faits": faits, "drapeaux": drapeaux, "objets": objets, "curiosites": vus, "reputation": reputation,
		"survie": survie.etat(), "chronique": Chronique.compte, "guide": guide.etat(), "gens": rumeur.etat(), "logis": logis.etat(), "squats": squats.etat(), "dessous": dessous.etat(), "tresors": tresors.etat(), "peche": peche.etat(), "chevaux": ecurie.etat(),
		"repliques": Repliques.etat(), "entendus": entendus}


func sauvegarder() -> void:
	if not pret or fichier == "":
		return
	_derniere_sauvegarde = _temps
	var ancien := _lire_sauvegarde()
	var etat := _etat()
	var joue := a_joue(etat) or not ancien.has("pigeon")
	etat["pigeon"] = Parties.suite(ancien, joue)
	if joue:
		Parties.geste = false
		_ou_sauve = joueur.global_position
		_fond = Parties.fond(etat)
	# La position n'est gardée que dehors, les pieds au sol : on ne reprend jamais dans un mur. Et jamais celle du joueur.
	if promenade.prive():
		var avant: Array = promenade.ou_il_etait()
		etat["position"] = [snappedf(avant[0].x, 0.01), snappedf(avant[0].y + 0.1, 0.01), snappedf(avant[0].z, 0.01)]
		etat["lacet"] = avant[1]
	elif String(interieurs.get("dedans")) == "" and joueur.is_on_floor() and Relief.dehors(joueur.global_position) and a_bord == null and not joueur.get("assis"):
		var p := joueur.global_position
		etat["position"] = [snappedf(p.x, 0.01), snappedf(p.y + 0.1, 0.01), snappedf(p.z, 0.01)]
		etat["lacet"] = float(joueur.get("lacet"))
	elif dessous.dedans():
		var p := dessous.au_dessus()
		etat["position"] = [snappedf(p.x, 0.01), snappedf(p.y + 0.1, 0.01), snappedf(p.z, 0.01)]
		etat["lacet"] = float(joueur.get("lacet"))
	elif ancien.has("position"):
		etat["position"] = ancien["position"]
		etat["lacet"] = ancien.get("lacet", 0.0)
	if Parties.ecrire(fichier, etat) and fichier == Parties.fichier(Parties.place):
		Colombier.page_ecrite(Parties.place, etat)
