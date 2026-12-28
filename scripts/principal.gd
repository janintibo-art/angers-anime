extends Node3D
## Scène principale : ciel, soleil, ville d'Angers et joueur. La version VR (étiquette d'export « vr ») la fait tourner telle quelle
## derrière l'écran du casque (casque.gd, monture.gd).

const DONNEES := "res://donnees/angers_centre.json"
const Constructeur := preload("res://scripts/constructeur_ville.gd")
const Joueur := preload("res://scripts/joueur.gd")
const Barbotage := preload("res://scripts/barbotage.gd")
const Casque := preload("res://scripts/casque.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Secteurs := preload("res://scripts/secteurs.gd")
const Relief := preload("res://scripts/relief.gd")
const Eau := preload("res://scripts/eau.gd")
const Vie := preload("res://scripts/vie.gd")
const TramZ := preload("res://scripts/tram_z.gd")
const Acteurs := preload("res://scripts/acteurs.gd")
const Phares := preload("res://scripts/phares.gd")
const Lampes := preload("res://scripts/lampes.gd")
const Herbe := preload("res://scripts/herbe.gd")
const Plaques := preload("res://scripts/plaques.gd")
const GrandsReperes := preload("res://scripts/grands_reperes.gd")
const Gare := preload("res://scripts/gare.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
const Logis := preload("res://scripts/logis.gd")
const Pluie := preload("res://scripts/pluie.gd")
const Options := preload("res://scripts/options.gd")
const Photo := preload("res://scripts/photo.gd")
const MenuRoi := preload("res://scripts/menu_roi.gd")
const Parties := preload("res://scripts/parties.gd")
const Accueil := preload("res://scripts/accueil.gd")
const Colombier := preload("res://scripts/colombier.gd")
const PagePigeonnier := preload("res://scripts/page_pigeonnier.gd")
const Veille := preload("res://scripts/veille.gd")
const Chargement := preload("res://scripts/chargement.gd")
## Façade du Grand Théâtre côté place du Ralliement (relevée sur le contour OpenStreetMap du bâtiment).
const PORTE_THEATRE := {"id": "theatre", "nom": "Grand Théâtre", "x": 287.0, "z": -54.1, "nx": 0.68, "nz": -0.74}
## Les deux boutiques (inventées) où trouver une arme, à une minute à pied du Ralliement. Portes
## choisies comme les autres commerces : mur droit, rue piétonne dégagée, loin du mobilier.
const PORTES_ARMES := [
	{"id": "commerce_jeux", "nom": "Jeux Les Dés Pipés", "type": "jeux", "x": 256.99, "z": -83.26, "nx": 0.72, "nz": 0.69},
	{"id": "commerce_mangas", "nom": "Mangas Au Sabre d'Encre", "type": "mangas", "x": 365.84, "z": -58.78, "nx": -0.73, "nz": -0.69},
]
## Le poste du guet (institution inventée), à l'ouest de la place du Ralliement.
const PORTE_GUET := {"id": "commerce_guet", "nom": "Poste du Guet", "type": "guet", "x": 282.83, "z": -110.38, "nx": 0.72, "nz": 0.69}
const Cinematique := preload("res://scripts/cinematique.gd")
const Histoire := preload("res://scripts/histoire.gd")
const Squats := preload("res://scripts/squats.gd")
const Visites := preload("res://scripts/visites.gd")
const LigneZ := preload("res://scripts/ligne_z.gd")
const Sons := preload("res://scripts/sons.gd")
## Les heures et le temps qu'il fait, dans l'ordre de F3 et du menu : [nom, heure (0 jour, 1 heure dorée, 2 nuit), pluie].
## Pour partir de l'une d'elles, lancer avec `-- --ambiance=doree` (les clés de CIELS).
const AMBIANCES := {"jour": ["Jour", 0, false], "doree": ["Heure dorée", 1, false], "nuit": ["Nuit", 2, false],
	"pluie": ["Jour de pluie", 0, true], "nuit_pluie": ["Nuit de pluie", 2, true]}
## Ce que chacune change. Les couples de forces : sur PC, puis sur téléphone et Quest, dont le rendu montre les couleurs
## sans les convertir. « ombres » : la couleur que prend tout ce qui est à l'ombre, bleue le jour, mauve au couchant,
## profonde la nuit ; sous la pluie, elle est presque celle du reste, car la lumière vient de tout le ciel.
## « ciel » : le haut, l'horizon, le bas, les nuages au soleil puis dessous, les étoiles, l'astre, et ce que les voiles couvrent.
const CIELS := {
	"jour": {"nuit": 0.0, "soleil": Vector3(-48, -35, 0), "lumiere": Color(1.0, 0.97, 0.9), "force": [0.95, 0.72], "fond": Color(0.78, 0.82, 0.95), "force_fond": [0.3, 0.2],
		"brume": Color(0.76, 0.86, 0.97), "epaisseur": 0.0007, "ombres": Color(0.66, 0.68, 0.90),
		"ciel": [Color(0.20, 0.47, 0.92), Color(0.70, 0.86, 0.98), Color(0.78, 0.84, 0.90), Color(1, 1, 1), Color(0.74, 0.80, 0.94), 0.0, Color(1.0, 0.95, 0.85), 0.48]},
	"doree": {"nuit": 0.25, "soleil": Vector3(-15, -62, 0), "lumiere": Color(1.0, 0.72, 0.45), "force": [1.0, 0.78], "fond": Color(0.86, 0.70, 0.74), "force_fond": [0.36, 0.26],
		"brume": Color(1.0, 0.80, 0.64), "epaisseur": 0.0011, "ombres": Color(0.64, 0.53, 0.78),
		"ciel": [Color(0.24, 0.36, 0.74), Color(1.0, 0.72, 0.45), Color(0.85, 0.66, 0.56), Color(1.0, 0.86, 0.70), Color(0.80, 0.56, 0.64), 0.0, Color(1.0, 0.85, 0.6), 0.48]},
	"nuit": {"nuit": 1.0, "soleil": Vector3(-52, 40, 0), "lumiere": Color(0.55, 0.65, 1.0), "force": [0.34, 0.27], "fond": Color(0.30, 0.36, 0.64), "force_fond": [0.55, 0.42],
		"brume": Color(0.10, 0.13, 0.27), "epaisseur": 0.0009, "ombres": Color(0.58, 0.64, 0.95),
		"ciel": [Color(0.02, 0.04, 0.12), Color(0.10, 0.15, 0.32), Color(0.05, 0.06, 0.12), Color(0.24, 0.29, 0.48), Color(0.08, 0.11, 0.24), 1.0, Color(0.95, 0.97, 1.0), 0.48]},
	"pluie": {"nuit": 0.35, "soleil": Vector3(-62, -35, 0), "lumiere": Color(0.90, 0.95, 1.0), "force": [0.62, 0.50], "fond": Color(0.80, 0.86, 0.97), "force_fond": [0.34, 0.22],
		"brume": Color(0.72, 0.77, 0.83), "epaisseur": 0.0026, "ombres": Color(0.80, 0.83, 0.94),
		"ciel": [Color(0.52, 0.59, 0.68), Color(0.80, 0.84, 0.88), Color(0.66, 0.70, 0.75), Color(0.86, 0.89, 0.93), Color(0.60, 0.66, 0.75), 0.0, Color(0, 0, 0), 1.0]},
	"nuit_pluie": {"nuit": 1.0, "soleil": Vector3(-62, 40, 0), "lumiere": Color(0.60, 0.68, 0.95), "force": [0.26, 0.21], "fond": Color(0.34, 0.39, 0.62), "force_fond": [0.52, 0.40],
		"brume": Color(0.12, 0.15, 0.26), "epaisseur": 0.0024, "ombres": Color(0.72, 0.76, 0.98),
		"ciel": [Color(0.05, 0.07, 0.14), Color(0.17, 0.19, 0.30), Color(0.07, 0.08, 0.13), Color(0.24, 0.27, 0.40), Color(0.11, 0.13, 0.22), 0.0, Color(0, 0, 0), 1.0]},
}

var en_vr := false
var ville: Node3D
var secteurs: Node3D
var gare: Node3D
var soleil: DirectionalLight3D
var reglages: Dictionary
var env: Environment
var mat_ciel: ShaderMaterial
var mat_eau: ShaderMaterial
var halos: Node3D
var lampes: Lampes
var herbe: Herbe
var plaques: Plaques
var grands_reperes: GrandsReperes
var _lueurs: Array[Mesh] = []
var averse: Pluie               # les gouttes autour de l'œil
var options: Options            # le menu « Réglages »
var photo: Photo
var menu: MenuRoi               # le livre : sac, carte, quêtes, règne
var accueil: Accueil            # l'écran-titre, le temps de choisir un règne
var _dernier_retour := -100000
var _reveil := -100000               # quand Android nous a rendu l'écran
var _retard_dit := ""                # le règne dont Pixel a déjà dit qu'il continue ailleurs
var tactile: CanvasLayer
var statues: Array = []
var voitures_garees: Array = []
var objets_ville: Dictionary = {}
var arbres: Array = []
var vegetation: Array = []
var porte_chateau: Array = []
var histoire: Node3D
var acteurs: Acteurs            # les mines, les gestes et les regards des personnages

## L'heure (0 jour, 1 heure dorée, 2 nuit) et la pluie : gardées quand la ville se rebâtit.
static var ambiance := -1
static var pluie := false
## La ville se rebâtit au milieu d'une partie : on reprend sans repasser par l'écran-titre.
static var _reprise := false
var _ecran: Chargement           # l'écran de chargement ; rien dans les essais, qui bâtissent d'une traite


func _ready() -> void:
	if Casque.enfiler(self):
		return                           # la monture relance le jeu derrière son écran
	get_tree().quit_on_go_back = false   # voir _retour
	_commandes()
	en_vr = Casque.actif()
	if _en_vrai():
		_ecran = Chargement.new()
		add_child(_ecran)
		Parties.preparer()
		brancher(Colombier.eveiller(get_tree()))      # pendant que la ville se bâtit, Pixel cherche déjà les amis
	await _souffler(0.0)
	reglages = Qualite.reglages()
	if en_vr:
		reglages["distance_horizon"] = minf(reglages["distance_horizon"], Casque.LOIN - 100.0)
	print("Qualité : %s (rendu %s)" % [Qualite.NOMS[Qualite.actuel()], RenderingServer.get_current_rendering_method()])
	_environnement()
	var debut := Time.get_ticks_msec()
	var donnees := Constructeur.lire_donnees(DONNEES)
	await _souffler(0.12)
	var constructeur := Constructeur.new(reglages)
	donnees["entrees"] = PORTES_ARMES + [PORTE_GUET] + Logis.PORTES + Visites.PORTES
	if _ecran:
		constructeur.entre_deux = func(part: float) -> void: await _souffler(lerpf(0.12, 0.66, part))
	ville = await constructeur.construire(donnees)
	mat_eau = constructeur.mat_eau
	add_child(ville)
	await _souffler(0.70)
	# Les quartiers du sud, jusqu'à Mûrs-Érigné, se bâtissent autour du joueur à mesure qu'il avance.
	secteurs = Secteurs.new()
	secteurs.name = "Secteurs"
	add_child(secteurs)
	if secteurs.preparer(reglages, constructeur):
		secteurs.pose.connect(_quartier_pose)
		secteurs.retire.connect(_quartier_retire)
	await _souffler(0.76)
	var vie := Vie.new(reglages)
	vie.name = "Vie"
	add_child(vie)
	var depart: Array = donnees.get("depart", [0, 0])
	vie.centre_vie = Relief.au_sol(Vector3(depart[0], 0.0, depart[1]))
	vie.peupler(ville.get_meta("lignes", {}), ville.get_meta("reperes", []))
	await _souffler(0.82)
	if donnees.has("gare"):
		gare = Gare.new(reglages)
		ville.add_child(gare)
		gare.construire(donnees["gare"])
	print("Ville construite en %d ms" % (Time.get_ticks_msec() - debut))
	await _souffler(0.88)
	if int(reglages.get("lampes", 0)) > 0:
		lampes = Lampes.new()
		lampes.name = "Lampes"
		add_child(lampes)
		lampes.preparer(int(reglages["lampes"]))
	herbe = Herbe.new()
	herbe.name = "Herbe"
	add_child(herbe)
	herbe.preparer(float(reglages.get("herbe", 20.0)), float(reglages.get("herbe_maille", 1.1)))
	plaques = Plaques.new()
	plaques.name = "Plaques"
	add_child(plaques)
	plaques.preparer(constructeur.mat_objet)
	grands_reperes = GrandsReperes.new()
	grands_reperes.name = "GrandsReperes"
	add_child(grands_reperes)
	grands_reperes.preparer(constructeur.mat_bati, constructeur.mat_objet, float(reglages.get("distance_horizon", 2000.0)))
	averse = Pluie.new()
	averse.name = "Pluie"
	add_child(averse)
	averse.preparer(int(Qualite.actuel()))
	_halos(donnees.get("objets", {}).get("lampadaire", []))
	_allumer(preload("res://scripts/maison_adam.gd").flammes(), "MaisonAdam")
	statues = donnees.get("objets", {}).get("statue", [])
	voitures_garees = donnees.get("objets", {}).get("voiture_garee", [])
	objets_ville = donnees.get("objets", {})
	arbres = donnees.get("arbres", [])
	vegetation = donnees.get("vegetation", [])
	porte_chateau = donnees.get("porte_chateau", [])
	if ambiance < 0:
		ambiance = 0
		for a in OS.get_cmdline_user_args():
			if a.begins_with("--ambiance=") and AMBIANCES.has(a.trim_prefix("--ambiance=").to_lower()):
				var voulue: Array = AMBIANCES[a.trim_prefix("--ambiance=").to_lower()]
				ambiance = voulue[1]
				pluie = voulue[2]
	appliquer_ambiance()
	await _souffler(0.94)
	_placer_joueur()
	secteurs.joueur = get_node("Joueur")
	if lampes:
		lampes.joueur = get_node("Joueur")
	averse.joueur = get_node("Joueur")
	vie.joueur = get_node("Joueur")
	get_node("Joueur").add_child(Barbotage.new(get_node("Joueur")))
	acteurs = Acteurs.new()
	acteurs.name = "Acteurs"
	add_child(acteurs)
	acteurs.preparer(vie.joueur, vie)
	var tram_z := TramZ.new()
	tram_z.name = "TramZ"
	add_child(tram_z)
	tram_z.preparer(self, vie.joueur, vie)
	if gare:
		gare.joueur = vie.joueur
	var interieurs := Interieurs.new()
	interieurs.name = "Interieurs"
	add_child(interieurs)
	# La porte du Grand Théâtre (salle inventée), sur la façade qui donne sur le Ralliement,
	# et les deux boutiques d'armes de collection.
	var portes_interieurs: Array = (donnees.get("interieurs", []) as Array).duplicate()
	portes_interieurs.append(PORTE_THEATRE)
	portes_interieurs.append_array(PORTES_ARMES)
	portes_interieurs.append(PORTE_GUET)
	portes_interieurs.append_array(Logis.PORTES)
	portes_interieurs.append_array(Squats.portes())
	portes_interieurs.append_array(Visites.PORTES)                  # les monuments que l'on visite (v53 à v55)
	portes_interieurs.append_array(LigneZ.PORTES)                   # le Tram Z (quête 7) : une porte sans façade
	interieurs.preparer(self, get_node("Joueur"), portes_interieurs)
	# Musique, ambiances et bruitages (libres de droits : sons/CREDITS.txt).
	var sons := Sons.new()
	sons.name = "Sons"
	add_child(sons)
	sons.preparer(self, get_node("Joueur"))
	sons.process_mode = Node.PROCESS_MODE_ALWAYS   # la musique continue pendant les réglages et les photos
	# Avant l'histoire : ainsi, un étal ou une épreuve voient Échap les premiers et se referment, sans ouvrir ces menus.
	options = Options.new()
	options.name = "Options"
	add_child(options)
	options.preparer(self)
	photo = Photo.new()
	photo.name = "Photo"
	add_child(photo)
	photo.preparer(self)
	menu = MenuRoi.new()
	menu.name = "MenuDuRoi"
	add_child(menu)
	menu.preparer(self)
	if tactile:
		tactile.menu_demande.connect(menu.ouvrir)
	await _souffler(1.0)
	# L'histoire (quêtes, dialogues) et sa cinématique d'ouverture.
	if Histoire.desactive:
		if Cinematique.voulue():
			_cinematique(interieurs)
		# Pas de roi à loger, mais les maisons condamnées sont là quand même.
		var squats := Squats.new()
		squats.name = "Squats"
		add_child(squats)
		squats.preparer(self)
		return
	if _accueil_voulu():
		accueil = Accueil.new()
		accueil.name = "Accueil"
		add_child(accueil)
		accueil.preparer(self)
	else:
		_choisir_le_regne()
		regner()


## Laisse l'écran de chargement avancer jusqu'à `part` ; à 1, il s'efface.
func _souffler(part: float) -> void:
	if _ecran:
		await _ecran.avancer(part)


## Vrai quand on joue pour de bon ; faux dans les essais, qui bâtissent la ville eux-mêmes.
func _en_vrai() -> bool:
	return Casque.porte.en_vrai() if Casque.actif() else get_tree().current_scene == self


## Vrai quand un règne est ouvert et que le roi peut marcher : ni chargement, ni écran-titre, ni veille.
func en_partie() -> bool:
	return accueil == null and not has_node("Veille") and (histoire.pret if histoire else Histoire.desactive and has_node("Squats"))


func _accueil_voulu() -> bool:
	var ordres := OS.get_cmdline_user_args()
	return _en_vrai() and not _reprise and not ordres.has("--sans-accueil") and not ordres.has("--sans-intro") and not ordres.has("--nouvelle-partie")


## Sans écran-titre : le règne le plus récent, ou un nouveau. Les essais ont leur propre fichier.
func _choisir_le_regne() -> void:
	var suite := _reprise
	_reprise = false
	if Histoire.fichier != "" and (suite or Parties.place == 0):
		return
	Parties.preparer()
	if OS.get_cmdline_user_args().has("--nouvelle-partie") or Parties.lister().is_empty():
		var libre := Parties.libre()
		Parties.place = libre if libre > 0 else int(Parties.lister()[-1]["place"])
		Parties.nouveau(Parties.place, false)
	elif Parties.place == 0:
		Parties.place = int(Parties.lister()[0]["place"])
	Histoire.fichier = Parties.fichier(Parties.place)


## Le rideau se lève sur le règne choisi (parties.gd) : la cinématique s'il commence, la ville sinon.
func regner() -> void:
	accueil = null
	var interieurs := get_node("Interieurs") as Node3D
	if Cinematique.voulue() and not Histoire.sauvegarde_a("intro_vue"):
		_cinematique(interieurs)
	histoire = Histoire.new()
	histoire.name = "Histoire"
	add_child(histoire)
	histoire.preparer(self, get_node("Joueur"), interieurs)
	Colombier.on_joue(Parties.place)
	if Colombier.instance:
		_regarder_les_amis()


func _cinematique(interieurs: Node3D) -> void:
	var cine := Cinematique.new()
	cine.name = "Cinematique"
	add_child(cine)
	cine.lancer(self, get_node("Joueur"), interieurs)


## Ce que le téléphone nous dit : Retour, départ vers une autre application, fermeture.
func _notification(quoi: int) -> void:
	match quoi:
		NOTIFICATION_WM_GO_BACK_REQUEST:
			_retour()
		NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_CLOSE_REQUEST:
			if histoire:
				histoire.sauvegarder()   # Android peut fermer le jeu sans prévenir davantage
			Colombier.s_absenter()
		NOTIFICATION_APPLICATION_RESUMED:
			_reveil = Time.get_ticks_msec()
		NOTIFICATION_APPLICATION_FOCUS_OUT:
			if tactile:
				tactile.relacher()


## Le bouton Retour d'Android passe la cinématique ou referme ce qui est ouvert ; sinon, il faut
## deux appuis pour quitter (Godot quittait au premier, en pleine partie).
func _retour() -> void:
	if has_node("Veille"):
		get_node("Veille").reculer()
		return
	if histoire and histoire.promenade and histoire.promenade.poche.visible:
		histoire.promenade.poche.rappeler()      # au fond d'une poche, on touche à tout
		return
	if photo and photo.actif:
		photo.quitter()
		return
	if options and options.ouvert:
		options.fermer()
		return
	if menu and menu.ouvert:
		menu.reculer()
		return
	if accueil:
		accueil.reculer()
		return
	if has_node("Cinematique"):
		get_node("Cinematique").terminer()
		return
	if histoire and histoire.fermer_panneau():
		return
	if Time.get_ticks_msec() - _dernier_retour < 2500:
		if histoire:
			histoire.sauvegarder()
		get_tree().quit()
		return
	_dernier_retour = Time.get_ticks_msec()
	if histoire:
		histoire.annoncer("Encore une fois Retour pour quitter. La partie est sauvegardée.", 2.4)


## Les noms écrits au-dessus de la ville et les boutons du téléphone : ils s'effacent pour l'écran-titre et les scènes.
func montrer_interface(oui: bool) -> void:
	for n in ville.find_children("*", "Label3D", true, false):
		if not n.is_in_group("ecriteaux"):   # ceux-là sont peints sur un mur
			(n as Label3D).visible = oui
	if tactile:
		tactile.montrer(oui)


## Vrai quand un menu, l'écran-titre ou l'appareil photo occupe l'écran.
func ecran_pris() -> bool:
	return accueil != null or (options != null and options.ouvert) or (menu != null and menu.ouvert) or (photo != null and photo.actif)


## Vrai quand ce n'est pas le moment d'ouvrir un menu : une scène, un dialogue, un mini-jeu, un autre écran.
func occupe() -> bool:
	return ecran_pris() or has_node("Cinematique") or bool(get_node("Interieurs").get("occupe")) or (histoire != null and histoire.occupe())


func sauver() -> void:
	if histoire:
		histoire.sauvegarder()


## Rebâtit la ville avec les nouveaux réglages ; la partie reprend où le roi se tenait.
func recharger() -> void:
	sauver()
	_reprise = accueil == null
	_rebatir()


## Ce règne change de contenu (un marque-page) ou de roi : ce qui se joue en ce moment ne doit plus s'enregistrer.
func reprendre(place: int) -> void:
	_deposer()
	Parties.place = place
	Histoire.fichier = Parties.fichier(place)
	_reprise = true
	_rebatir()


func vers_l_accueil() -> void:
	sauver()
	_deposer()
	Parties.place = 0
	Histoire.fichier = ""
	_reprise = false
	_rebatir()


func _deposer() -> void:
	if histoire:
		histoire.pret = false
	Colombier.on_joue(0)


# --- Sur un autre appareil (colombier.gd) ---------------------------------------------------------------

func brancher(colombier: Node) -> void:
	if colombier and not colombier.main_demandee.is_connected(_s_endormir):
		colombier.main_demandee.connect(_s_endormir)
		colombier.change.connect(_regarder_les_amis)
		if histoire and histoire.pret:
			Colombier.on_joue(Parties.place)          # il s'éveille en pleine partie, par le livre


## Le règne ouvert ici a-t-il continué ailleurs ? C'est le téléphone qui ressort de la poche après une soirée sur le PC. Si
## personne n'y a encore touché, le jeu se met à la page tout seul ; sinon Pixel le dit, une fois, et le joueur choisit.
func _regarder_les_amis() -> void:
	if histoire == null or not histoire.pret or has_node("Veille") or has_node("Cinematique"):
		return
	var id: String = Colombier.instance.coffre.en_jeu
	for fil in Colombier.instance.presents():
		if id == "" or not Colombier.instance.en_retard(fil, id):
			continue
		if Colombier.instance.sans_perte(fil, id) and (not histoire.a_joue() or Time.get_ticks_msec() - _reveil < 8000):
			histoire.pret = false          # rien à enregistrer : la page de l'ami contient tout
			if fil.joue == id:
				_s_endormir(fil, id)
			else:
				prendre_la_suite(id)
		elif _retard_dit != id:
			_retard_dit = id
			var mot := PagePigeonnier.phrase("retard")
			histoire.annoncer("%s : « %s »" % mot, 8.0, [mot])
		return


## Un ami a mené ce règne plus loin : on prend sa suite, et la ville se rebâtit là où il en est.
func prendre_la_suite(id: String) -> void:
	sauver()
	_deposer()
	var rideau := CanvasLayer.new()
	rideau.layer = 60
	add_child(rideau)
	var nuit := ColorRect.new()
	nuit.color = Color("1d1830")
	nuit.add_to_group("rideaux")
	nuit.set_anchors_preset(Control.PRESET_FULL_RECT)
	rideau.add_child(nuit)
	PagePigeonnier.patienter(nuit)
	await Colombier.instance.prendre_la_main(id)
	var place: int = Colombier.instance.coffre.place_de(id)
	if place > 0:
		reprendre(place)
	else:
		vers_l_accueil()


## Un ami ouvre chez lui le règne qui se joue ici : on l'enregistre, le colombier l'envoie, et l'on s'endort.
func _s_endormir(fil: RefCounted, _id: String) -> void:
	if histoire == null or has_node("Veille") or has_node("Cinematique"):
		return
	if photo.actif:
		photo.quitter()
	if options.ouvert:
		options.fermer(false)
	if menu.ouvert:
		menu.fermer()
	sauver()
	_deposer()
	var v := Veille.new()
	v.name = "Veille"
	add_child(v)
	v.preparer(self, fil.qui)


func _rebatir() -> void:
	get_tree().paused = false
	if Casque.actif():
		Casque.porte.rebatir()
	else:
		get_viewport().disable_3d = false
		get_tree().reload_current_scene()


## Un choix de confort vient de changer (scripts/options.gd).
func confort_change(cle: String) -> void:
	if histoire and cle in ["noms", "reperes"]:
		histoire.confort_change()


func _cle_ambiance() -> String:
	for cle in AMBIANCES:
		if AMBIANCES[cle][1] == ambiance and AMBIANCES[cle][2] == pluie:
			return cle
	return "jour"


func nom_ambiance() -> String:
	return AMBIANCES[_cle_ambiance()][0]


func ambiance_suivante(sens := 1) -> void:
	var cles := AMBIANCES.keys()
	var voulue: Array = AMBIANCES[cles[posmod(cles.find(_cle_ambiance()) + sens, cles.size())]]
	ambiance = voulue[1]
	pluie = voulue[2]
	appliquer_ambiance()
	var interieurs := get_node_or_null("Interieurs")
	if interieurs:
		interieurs.heure_changee()
	if histoire:
		histoire.heure_changee()


## Règle le soleil (ou la lune), le ciel, la brume et l'éclairage des fenêtres.
func appliquer_ambiance() -> void:
	var c: Dictionary = CIELS[_cle_ambiance()]
	var pc := 0 if RenderingServer.get_current_rendering_method() == "forward_plus" else 1
	var nuit: float = c["nuit"]
	soleil.rotation_degrees = c["soleil"]
	soleil.light_color = c["lumiere"]
	soleil.light_energy = c["force"][pc]
	env.ambient_light_color = c["fond"]
	env.ambient_light_energy = c["force_fond"][pc]
	env.fog_light_color = c["brume"]
	env.fog_density = c["epaisseur"]
	var noms := ["haut", "horizon", "bas", "nuage_clair", "nuage_ombre", "etoiles", "couleur_astre", "couverture"]
	for k in noms.size():
		mat_ciel.set_shader_parameter(noms[k], c["ciel"][k])
	env.volumetric_fog_albedo = env.fog_light_color.lightened(0.2)
	env.glow_intensity = lerpf(0.35, 0.9, nuit)
	env.glow_hdr_threshold = lerpf(1.05, 0.9, nuit)
	RenderingServer.global_shader_parameter_set("nuit", nuit)
	RenderingServer.global_shader_parameter_set("pluie", 1.0 if pluie else 0.0)
	RenderingServer.global_shader_parameter_set("teinte_ombre", c["ombres"])
	Eau.regler(mat_eau, ambiance, soleil, pluie)
	preload("res://scripts/personnage.gd").eclairer_realistes(nuit)
	averse.visible = pluie
	get_tree().set_group("trainees", "visible", pluie)
	if halos:
		halos.visible = nuit > 0.0
	if lampes:
		lampes.allumees = nuit > 0.5
	Phares.regler(get_tree(), nuit > 0.0)
	(get_node("Vie") as Vie).sortir_les_parapluies(pluie)


## Un quartier du sud vient d'être bâti autour du joueur : ses lampadaires, et ce qu'on y touche.
func _quartier_pose(case: Vector2i, d: Dictionary) -> void:
	_halos((d.get("objets", {}) as Dictionary).get("lampadaire", []), "Halos_%d_%d" % [case.x, case.y])
	(get_node("Vie") as Vie).ranger_quartier(case, d)
	if histoire:
		histoire.ranger_quartier(case, d)


func _quartier_retire(case: Vector2i, _d: Dictionary) -> void:
	var h := halos.get_node_or_null("Halos_%d_%d" % [case.x, case.y]) if halos else null
	if h:
		h.queue_free()
	if lampes:
		lampes.retirer("Halos_%d_%d" % [case.x, case.y])
	(get_node("Vie") as Vie).oublier_quartier(case)
	if histoire:
		histoire.oublier_quartier(case)


## Vrai dans les quartiers du sud et de l'ouest, bâtis à mesure (scripts/secteurs.gd).
func dans_le_sud(p: Vector3) -> bool:
	return secteurs != null and Relief.dehors(p) and secteurs.couvre(p)


func _batir_un_lieu(p: Vector3) -> bool:
	if secteurs.pret(p, 120.0):
		return false
	secteurs.batir(p, 120.0)
	return true


## Le joueur vient d'arriver d'un coup quelque part (taxi, somme à bord, partie reprise) : le quartier se
## bâtit sans attendre et la rue se peuple. À appeler pendant un écran noir.
func arriver() -> void:
	var p := (get_node("Joueur") as Node3D).global_position
	if Relief.dehors(p):
		secteurs.batir(p, minf(secteurs.portee, 170.0))
		(get_node("Vie") as Vie).repeupler()


## Halos des lampadaires : une flaque de lumière au sol, une lueur autour de chaque lanterne et, sous la pluie, son
## reflet étiré dans la rue mouillée.
func _halos(lampadaires: Array, nom := "Centre") -> void:
	var tetes := PackedVector3Array()
	for l in lampadaires:
		var tete := Basis(Vector3.UP, float(l[2])) * Vector3(0.7, 0.0, 0.0)
		tetes.append(Vector3(l[0], Relief.hauteur(l[0], l[1]) + 3.5, l[1]) + tete)
	_allumer(tetes, nom)


## Des lumières à ces endroits : le halo, la flaque, le reflet, et une vraie lampe quand le roi passe tout près.
func _allumer(tetes: PackedVector3Array, nom: String) -> void:
	if tetes.is_empty():
		return
	if halos == null:
		halos = Node3D.new()
		halos.name = "Halos"
		halos.visible = float(CIELS[_cle_ambiance()]["nuit"]) > 0.0
		add_child(halos)
		var shader_halo := preload("res://shaders/halo.gdshader")
		for sorte in 3:
			var mat := ShaderMaterial.new()
			mat.shader = shader_halo
			mat.set_shader_parameter("face_camera", sorte == 1)
			mat.set_shader_parameter("trainee", sorte == 2)
			mat.set_shader_parameter("force", [0.42, 0.9, 0.55][sorte])
			var mesh: Mesh
			if sorte == 0:
				var plan := PlaneMesh.new()
				plan.size = Vector2(11, 11)
				mesh = plan
			else:
				var carre := QuadMesh.new()
				carre.size = Vector2(1.7, 1.7)
				mesh = carre
			mesh.surface_set_material(0, mat)
			_lueurs.append(mesh)
		averse.trainees = _lueurs[2].surface_get_material(0)
	var groupe := Node3D.new()
	groupe.name = nom
	halos.add_child(groupe)
	# Un lot par carré de 240 m : seuls ceux qu'on regarde sont dessinés.
	var carres := {}
	for p in tetes:
		var cle := Vector2i(floori(p.x / 240.0), floori(p.z / 240.0))
		if not carres.has(cle):
			carres[cle] = [[] as Array[Transform3D], [] as Array[Transform3D]]
		# La flaque se couche sur la rue.
		carres[cle][0].append(Transform3D(Relief.assiette(Basis(), p.x, p.z, 4.0), Vector3(p.x, Relief.hauteur(p.x, p.z) + 0.18, p.z)))
		carres[cle][1].append(Transform3D(Basis(), p))
	for cle in carres:
		for sorte in 3:
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = Constructeur.Mobilier.lot(_lueurs[sorte], carres[cle][mini(sorte, 1)], [] as Array[Color])
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mmi.visibility_range_end = [420.0, 900.0, 260.0][sorte]
			if sorte == 2:
				mmi.extra_cull_margin = 40.0     # le reflet vient bien plus près que la lampe
				mmi.visible = pluie
				mmi.add_to_group("trainees")
			groupe.add_child(mmi)
	if lampes:
		lampes.ajouter(nom, tetes)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F2:
		Qualite.changer()
		recharger()
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F3:
		ambiance_suivante()


## Touches définies par position physique : ZQSD sur AZERTY = WASD sur QWERTY.
func _commandes() -> void:
	var touches := {
		&"avant": [KEY_W, KEY_UP], &"arriere": [KEY_S, KEY_DOWN],
		&"gauche": [KEY_A, KEY_LEFT], &"droite": [KEY_D, KEY_RIGHT],
		&"sauter": [KEY_SPACE], &"courir": [KEY_SHIFT], &"descendre": [KEY_C, KEY_CTRL],
		&"interagir": [KEY_E], &"journal": [KEY_J],
		&"garde": [KEY_R], &"frapper": [], &"parer": [],
	}
	for action in touches:
		if not InputMap.has_action(action):
			InputMap.add_action(action, 0.2)
		for k in touches[action]:
			var e := InputEventKey.new()
			e.physical_keycode = k
			InputMap.action_add_event(action, e)
	var axes := {
		&"gauche": [JOY_AXIS_LEFT_X, -1.0], &"droite": [JOY_AXIS_LEFT_X, 1.0],
		&"avant": [JOY_AXIS_LEFT_Y, -1.0], &"arriere": [JOY_AXIS_LEFT_Y, 1.0],
		&"regard_gauche": [JOY_AXIS_RIGHT_X, -1.0], &"regard_droite": [JOY_AXIS_RIGHT_X, 1.0],
		&"regard_haut": [JOY_AXIS_RIGHT_Y, -1.0], &"regard_bas": [JOY_AXIS_RIGHT_Y, 1.0],
	}
	for action in axes:
		if not InputMap.has_action(action):
			InputMap.add_action(action, 0.2)
		var m := InputEventJoypadMotion.new()
		m.axis = axes[action][0]
		m.axis_value = axes[action][1]
		InputMap.action_add_event(action, m)
	# Le combat : la souris (clic gauche, clic droit) ou les gâchettes de la manette.
	for c in [[&"frapper", MOUSE_BUTTON_LEFT, JOY_AXIS_TRIGGER_RIGHT], [&"parer", MOUSE_BUTTON_RIGHT, JOY_AXIS_TRIGGER_LEFT]]:
		var clic := InputEventMouseButton.new()
		clic.button_index = c[1]
		InputMap.action_add_event(c[0], clic)
		var gachette := InputEventJoypadMotion.new()
		gachette.axis = c[2]
		gachette.axis_value = 1.0
		InputMap.action_add_event(c[0], gachette)
	var boutons := {&"garde": JOY_BUTTON_DPAD_UP, &"sauter": JOY_BUTTON_A, &"courir": JOY_BUTTON_LEFT_STICK, &"descendre": JOY_BUTTON_B,
		&"interagir": JOY_BUTTON_X,
		# Dans les menus, Godot ne connaît que la croix et le stick : il faut lui apprendre « oui » et « non ».
		&"ui_accept": JOY_BUTTON_A, &"ui_cancel": JOY_BUTTON_B}
	for action in boutons:
		var b := InputEventJoypadButton.new()
		b.button_index = boutons[action]
		if not InputMap.action_has_event(action, b):
			InputMap.action_add_event(action, b)


var _monde: WorldEnvironment
var _flou: CameraAttributesPractical


func _environnement() -> void:
	var forward_plus := RenderingServer.get_current_rendering_method() == "forward_plus"
	var ciel := Sky.new()
	mat_ciel = ShaderMaterial.new()
	mat_ciel.shader = preload("res://shaders/ciel.gdshader")
	mat_ciel.set_shader_parameter("nuages", preload("res://textures/nuages.png"))
	ciel.sky_material = mat_ciel
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = ciel
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.fog_enabled = true
	env.fog_sky_affect = 0.0
	# Dans un casque sans ordinateur, chaque passe de plus sur l'image coûte trop cher.
	env.adjustment_enabled = forward_plus or not en_vr
	# Sur PC, couleurs plus franches : sans cela l'image Forward+ paraît délavée au soleil.
	env.adjustment_saturation = 1.3 if forward_plus else 1.12
	env.adjustment_contrast = 1.1 if forward_plus else 1.04
	env.glow_bloom = 0.04
	env.ssao_radius = 1.6
	env.ssao_intensity = 1.6
	env.ssao_light_affect = 0.15
	# Lumière qui rebondit (le soleil sur un mur clair éclaire un peu la rue).
	env.ssil_radius = 6.0
	env.ssil_intensity = 0.9
	env.volumetric_fog_density = 0.0003
	env.volumetric_fog_length = 400.0
	env.volumetric_fog_sky_affect = 0.0
	# Lointain légèrement flou, comme les décors peints des films d'animation (le rendu du téléphone ne sait pas faire).
	if forward_plus:
		_flou = CameraAttributesPractical.new()
		_flou.dof_blur_far_enabled = true
		_flou.dof_blur_far_distance = 260.0
		_flou.dof_blur_far_transition = 200.0
		_flou.dof_blur_amount = 0.05
	_monde = WorldEnvironment.new()
	_monde.environment = env
	add_child(_monde)
	soleil = DirectionalLight3D.new()
	add_child(soleil)
	regler_image()


## Ce qui se règle sans rebâtir la ville : la finesse de l'image, le lissage, les ombres, les effets de lumière et les
## traits d'encre. Au départ, puis à chaque changement dans le menu « Réglages ».
func regler_image() -> void:
	reglages.merge(Qualite.a_chaud(), true)
	var rendu := RenderingServer.get_current_rendering_method()
	for vue in Casque.vues(self):
		vue.msaa_3d = reglages["msaa"]
		# Anticrénelage de l'image (SMAA) en plus du MSAA : il lisse aussi les détails dessinés par
		# le shader (joints, cadres de fenêtres, contours), que le MSAA ne touche pas.
		vue.screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA if reglages["smaa"] and rendu != "gl_compatibility" else Viewport.SCREEN_SPACE_AA_DISABLED
	get_viewport().scaling_3d_scale = reglages["echelle"] * Casque.part_du_decor()      # pas les yeux du casque : leur finesse se règle avant de démarrer
	soleil.shadow_enabled = reglages["ombres"]
	RenderingServer.directional_shadow_atlas_set_size(int(reglages["taille_ombres"]), true)
	var portee: float = reglages["portee_ombres"]
	soleil.directional_shadow_max_distance = portee
	soleil.shadow_blur = 1.0
	RenderingServer.directional_soft_shadow_filter_set_quality(_ombres_du_projet())
	if portee >= 400.0:
		RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
		soleil.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
		soleil.shadow_blur = 1.5
	elif portee >= 200.0:
		soleil.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	else:
		soleil.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	var pc := rendu == "forward_plus"
	var luxe := pc and not en_vr         # deux yeux, quatre-vingts fois par seconde : pas de brume épaisse ni de flou
	env.glow_enabled = reglages["lueur"] and (pc or not en_vr)
	env.ssao_enabled = pc and reglages["ssao"]
	env.ssil_enabled = luxe and reglages["ssil"]
	_monde.camera_attributes = _flou if luxe and reglages["flou_lointain"] else null
	var interieurs := get_node_or_null("Interieurs")
	if interieurs == null or not interieurs.brume_volume(luxe and reglages["brume_volumetrique"]):
		env.volumetric_fog_enabled = luxe and reglages["brume_volumetrique"]
	RenderingServer.global_shader_parameter_set("trait", reglages["trait"])


## Le filtre des ombres écrit dans project.godot (celui du téléphone est plus léger).
static func _ombres_du_projet() -> int:
	return int(ProjectSettings.get_setting_with_override("rendering/lights_and_shadows/directional_shadow/soft_shadow_filter_quality"))


func _placer_joueur() -> void:
	var depart: Array = ville.get_meta("depart", [0, 0])
	var reperes: Array = ville.get_meta("reperes", [])
	var j := Joueur.new()
	j.name = "Joueur"
	j.reperes = reperes
	j.batir = _batir_un_lieu
	add_child(j)
	j.global_position = Relief.au_sol(Vector3(depart[0], 0.0, depart[1]), 0.1)
	if Tactile.actif():
		var t := Tactile.new()
		add_child(t)
		tactile = t
		j.tactile = t
