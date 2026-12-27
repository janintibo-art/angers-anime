extends Node3D
## La quête 7, « Le tram qui refuse de travailler » : Mina et son composteur à la station du Ralliement, la rame fantôme qui vient s'y
## arrêter la nuit (tram_z.gd), sa cabine (salle « tram_z »), son pupitre (pupitre_z.gd) et le voyage aux fenêtres (voyage_z.gd).
## Tout se déduit de l'étape en cours : une partie reprise au milieu retrouve la rame là où elle en était. L'affaire finie, elle revient
## toutes les nuits, et l'on y choisit son siècle. Les répliques des scènes sont dans donnees/histoire.json.

const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Relief := preload("res://scripts/relief.gd")
const Modeles := preload("res://scripts/modeles.gd")
const Equipement := preload("res://scripts/equipement.gd")
const TramZ := preload("res://scripts/tram_z.gd")
const Pupitre := preload("res://scripts/pupitre_z.gd")
const Voyage := preload("res://scripts/voyage_z.gd")
const QUETE := "Q07"
const SALLE := "tram_z"
## La rame s'arrête ici, au bord du quai du Ralliement : un point de la voie, la direction des rails et le côté du quai.
const RAILS := Vector2(331.89, -74.30)
const LE_LONG := Vector2(0.571, 0.821)
const QUAI := Vector2(0.821, -0.571)
## Sur le quai : tant de mètres le long de la rame, tant de mètres depuis les rails.
const PORTE := Vector2(3.2, 1.45)
const COMPOSTEUR := Vector2(5.6, 3.5)
const MINA := Vector2(7.9, 3.6)
const CAISSE := Vector2(8.6, 4.7)
## La porte de la salle, pour interieurs.gd : elle n'a pas de façade, puisque la rame n'est pas toujours là.
const PORTES := [{"id": SALLE, "nom": "Tram Z", "x": 334.907, "z": -72.501, "nx": 0.821, "nz": -0.571, "sans_porte": true,
	"regard": [0.817, 0.649]}]
## Les étapes où la rame attend à quai, et celles qui se passent à bord.
const A_BORD := ["negocier", "console_validee", "voyage", "terminus", "descendre"]
const DEVANT_LE_PUPITRE := Vector3(12.05, 0, 1.8)
const DEVANT_LA_VITRE := Vector3(10.2, 0, 2.0)
const PRES := 45.0
const DIRES := {
	"nuit": "Mina Moteur : « La nuit est là. Et lui aussi. »",
	"arrive": "Mina Moteur : « Le voilà ! Il freine ! Il ne freine jamais, d'habitude ! »",
	"composte": "Mina Moteur : « Validé ! Il ne peut plus te refuser. C'est dans le règlement. »",
	"sans_billet": "Tram Z : « Titre de transport, s'il vous plaît. Je suis en grève, pas en faillite. »",
	"depart": "Tram Z : « Attention au départ. Attention aussi à l'arrivée. »",
	"1949": "Tram Z : « Prochain arrêt : 1949. Un autobus est arrêté sur la voie. Nous ne le saluerons pas. »",
	"1896": "Tram Z : « 1896. Merci de patienter pendant que je me fais applaudir. »",
	"1789": "Tram Z : « 1789. En raison d'un mouvement social, un vrai, les rois sont priés de se baisser. »",
	"1472": "Tram Z : « Prochain arrêt : 1472. Correspondance avec votre crise existentielle. »",
	"1456": "Tram Z : « 1456. Terminus. Assurez-vous de n'avoir rien oublié, surtout pas qui vous êtes. »",
	"2026": "Tram Z : « 2026. Tout le monde descend. Les siècles perdus sont à réclamer au guichet. »",
	"adieu": "Tram Z : « La grève est finie. La râlerie continue. »",
}
## Quand on touche au composteur sans en avoir besoin, et quand on remonte à bord : jamais deux fois de suite la même chose.
const BIS := ["Le composteur : KLONG. Il a composté votre manche.", "Le composteur : DING. Billet valable jusqu'en 1896.", "Le composteur : KA-CHONK. Il a surtout besoin d'attention.",
		"Le composteur : TCHAC. Il rend la monnaie en sous."]
const REMONTER := ["Mina Moteur : « Encore toi ? Essuie tes bottes, elles datent. »", "Tram Z : « Bienvenue à bord. Les retardataires sont à l'heure de quelqu'un. »",
		"Tram Z : « Ligne Z, trafic normal. Enfin, normal pour moi. »", "Mina Moteur : « Il a fait briller ses lampes. Pour toi. Ne le dis à personne. »"]

var histoire: Node3D
var joueur: CharacterBody3D
var pupitre: Pupitre
var voyage: Voyage                  # les fenêtres ; bâties quand on entre
var piece: Node3D
var _rame: TramZ
var _air: AudioStreamPlayer
var _quai: Node3D
var _tour := 0.0
var _tait := false
var _apres := ""                    # ce qui commence quand le dialogue se ferme
var _promene := false               # l'affaire est finie, on se promène
var _essais := 0.0


func preparer(p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	histoire = p_histoire
	joueur = p_joueur
	pupitre = Pupitre.new()
	add_child(pupitre)
	pupitre.finie.connect(_apres_le_pupitre)
	pupitre.promenade.connect(_se_promener)
	_air = AudioStreamPlayer.new()
	_air.bus = "Musique"
	add_child(_air)
	histoire.interieurs.entre.connect(_en_entrant)
	histoire.interieurs.sorti.connect(_en_sortant)


## Où se tiennent Mina, le composteur et la porte ; après les autres lieux, juste avant que l'histoire pose ses personnages.
func placer() -> void:
	for quoi: Array in [["composteur_z", COMPOSTEUR + Vector2(0, 0.55)], ["mina", MINA], ["porte_tram_z", PORTE + Vector2(0, 0.6)]]:
		histoire.lieux[quoi[0]] = au_quai(quoi[1])
	histoire.orientations["mina"] = atan2(QUAI.x, QUAI.y) + 0.5


## Un point du quai, au sol.
static func au_quai(p: Vector2) -> Vector3:
	var ici := RAILS + LE_LONG * p.x + QUAI * p.y
	return Relief.au_sol(Vector3(ici.x, 0, ici.y))


func dans() -> bool:
	return String(histoire.interieurs.dedans) == SALLE


func heure() -> int:
	return int(histoire.principal.ambiance)


func finie() -> bool:
	return String(histoire.quetes.get(QUETE, "")) == "finie"


func occupe() -> bool:
	return pupitre != null and pupitre.ouverte


func fermer() -> void:
	pupitre.fermer(false)


func _etape() -> String:
	return String(histoire.objectif_courant(QUETE).get("id", ""))


## La quête est commencée, ou finie : avant cela, la station est comme toutes les stations.
func ouverte() -> bool:
	return histoire.quetes.has(QUETE)


func _voir(id: String, oui: bool) -> void:
	if histoire.pnj.has(id):
		histoire.pnj[id].visible = oui


func _scene() -> bool:
	return histoire.principal.has_node("Cinematique")


func _loin() -> float:
	return Vector2(joueur.global_position.x - RAILS.x, joueur.global_position.z - RAILS.y).length()


# --- Le quai -------------------------------------------------------------------------------------------------------------------------------

func _installer_le_quai() -> void:
	_quai = Node3D.new()
	_quai.name = "QuaiZ"
	histoire.principal.ville.add_child(_quai)
	for quoi: Array in [["quai_z_composteur", COMPOSTEUR, 0.0, Vector3(0.4, 1.5, 0.4)], ["quai_z_caisse", CAISSE, 0.35, Vector3(0.7, 0.5, 0.45)]]:
		var corps := StaticBody3D.new()
		var mi := MeshInstance3D.new()
		mi.mesh = Modeles.maillage(quoi[0])
		mi.material_override = Equipement.matiere()
		corps.add_child(mi)
		var forme := CollisionShape3D.new()
		var boite := BoxShape3D.new()
		boite.size = quoi[3]
		forme.shape = boite
		forme.position.y = boite.size.y * 0.5
		corps.add_child(forme)
		_quai.add_child(corps)
		corps.position = au_quai(quoi[1])
		corps.rotation.y = atan2(QUAI.x, QUAI.y) + float(quoi[2])


func _process(delta: float) -> void:
	if histoire == null or not histoire.pret:
		return
	_musique(delta)
	_essais -= delta
	_tour -= delta
	if _tour > 0.0:
		return
	_tour = 0.4
	if _rame == null:
		_rame = histoire.principal.get_node_or_null("TramZ")
		if _rame:
			_rame.arrivee.connect(_a_quai)
	regler()


## Qui est là, et si la rame doit venir, attendre ou s'en aller.
func regler() -> void:
	var etape := _etape()
	var ouvre := ouverte()
	if ouvre and _quai == null:
		_installer_le_quai()
	_voir("mina", ouvre)
	_voir("composteur_z", ouvre)
	if _rame == null or histoire.interieurs.dedans != "" or _scene():
		return
	_rame.reservee = ouvre and not finie()
	if etape == "descendre" and not histoire.occupe():      # partie reprise sur le quai : on est déjà descendu
		histoire.accomplir(QUETE, "descendre")
		return
	var voulue := ouvre and (etape in ["attendre", "composter", "monter"] or etape in A_BORD or finie())
	var la := _loin()
	if voulue and heure() < 2 and la < 14.0 and etape != "attendre" and not finie() and not histoire.occupe():
		histoire.maison.changer_l_heure(2)             # la nuit du tram ne se laisse pas oublier
		histoire.annoncer(DIRES["nuit"], 4.0)
	if voulue and heure() == 2 and not _rame.a_quai and is_nan(_rame._but) and la < PRES and _essais <= 0.0 and not histoire.occupe():
		_essais = 2.0
		if etape in A_BORD:
			_rame.attendre_ici(_point_d_arret())
		else:
			_rame.venir(_point_d_arret())
	elif _rame.a_quai and la > PRES + 40.0:
		_rame.effacer()
	_voir("porte_tram_z", _rame.a_quai and _rame.visible)


func _point_d_arret() -> Vector3:
	return Vector3(RAILS.x, 0, RAILS.y)


func _a_quai() -> void:
	Sons.jouer_ici("tram_z_frein", au_quai(Vector2(6, 0)), -2.0, 14.0)
	Sons.jouer_ici("tram_z_porte", au_quai(PORTE), 0.0, 9.0)
	if _etape() == "attendre":
		histoire.accomplir(QUETE, "attendre")
		histoire.annoncer(DIRES["arrive"], 5.0)
	_tour = 0.0


func heure_changee() -> void:
	_tour = 0.0


# --- Ce que font les choses ------------------------------------------------------------------------------------------------------------------

## Vrai si c'était à la quête de répondre.
func agir(id: String) -> bool:
	match id:
		"mina", "mina_bord":
			histoire._tourner_vers(histoire.pnj[id], joueur.global_position)      # elle lâche son moteur, et le dialogue suit
			return false
		"composteur_z":
			_composter()
		"porte_tram_z":
			_monter()
		"pupitre_z":
			_ouvrir_le_pupitre()
		_:
			return false
	return true


## Quand il n'y a plus de scène à jouer, Mina puise dans ses histoires ; quand elle n'en a plus, elle se remet au travail.
func bavarder(id: String) -> bool:
	if not id in ["mina", "mina_bord"] or not finie():
		return false
	if histoire.entendus.has("mina_apres" if id == "mina" else "mina_bord_fin") and not histoire.maison.puiser("mina"):
		histoire.annoncer(Repliques.tirer("ligne_z/occupee", OCCUPEE), 4.0)
		return true
	return histoire.entendus.has("mina_apres" if id == "mina" else "mina_bord_fin")


const OCCUPEE := ["Mina a la tête dans un moteur. Il ne dépasse que les bottes.", "Mina compte des boulons à voix basse. Il en manque un. Il en manque toujours un.",
		"Mina parle au tram. Le tram lui répond. Vous dérangez."]


func _composter() -> void:
	Sons.jouer_ici("composteur", au_quai(COMPOSTEUR), 0.0, 9.0)
	if _etape() == "composter":
		histoire.accomplir(QUETE, "composter")
		histoire.annoncer(DIRES["composte"], 5.0)
	else:
		histoire.annoncer(Repliques.tirer("ligne_z/composteur", BIS, true), 4.0)
	_tour = 0.0


func _monter() -> void:
	var etape := _etape()
	if etape == "composter":
		Sons.jouer("tram_z_bougon", -8.0)
		histoire.annoncer(DIRES["sans_billet"], 5.0)
		return
	Sons.jouer("tram_z_porte", -4.0)
	if etape == "monter":
		histoire.accomplir(QUETE, "monter")
	histoire.interieurs.entrer(SALLE, "Attention à la marche.\nDu siècle.", 0.5)


# --- À bord ----------------------------------------------------------------------------------------------------------------------------------

func _en_entrant(id: String) -> void:
	if id != SALLE:
		return
	piece = histoire.interieurs.pieces[SALLE]
	if voyage == null or not is_instance_valid(voyage):
		voyage = Voyage.new()
		voyage.name = "Voyage"
		piece.add_child(voyage)
		voyage.arrive_a.connect(func(annee: String) -> void: histoire.annoncer(DIRES[annee], 6.5))
		voyage.fini.connect(_au_terminus)
	_promene = false
	_apres = ""
	var etape := _etape()
	voyage.poser(Voyage.EPOQUES.size() - 1 if etape == "terminus" else 0)
	if etape == "voyage":
		_apres = "voyage"
	elif finie():
		histoire.annoncer(Repliques.tirer("ligne_z/remonter", REMONTER, true), 5.0)


func _en_sortant(id: String) -> void:
	if id != SALLE:
		return
	_air.stop()
	_promene = false
	if _rame:
		_rame.attendre_ici(_point_d_arret())
	Sons.jouer("tram_z_porte", -6.0)
	if _etape() == "descendre":
		histoire.accomplir(QUETE, "descendre")
		histoire.annoncer(DIRES["adieu"], 5.0)
		get_tree().create_timer(6.0).timeout.connect(func() -> void:
			if _rame and _loin() < PRES * 2.0:
				_essais = 90.0          # elle fait un tour, puis revient
				_rame.repartir())
	_tour = 0.0


func _ouvrir_le_pupitre() -> void:
	var etape := _etape()
	if voyage.en_route or not (etape == "console_validee" or finie()):
		Sons.jouer("tram_z_bougon", -9.0)
		histoire.annoncer(Repliques.tirer("ligne_z/pas_touche", PAS_TOUCHE, true), 4.0)
		return
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	histoire.invite.visible = false
	histoire.bouton_parler.visible = false
	histoire._alleger(true)
	if not Casque.en_ville():
		joueur.global_position = piece.to_global(DEVANT_LE_PUPITRE) + Vector3(0, 0.05, 0)
		joueur.set("lacet", -PI / 2)
		(joueur.get("corps_visuel") as Node3D).rotation.y = -PI / 2
	pupitre.ouvrir(histoire.drapeaux, finie())


const PAS_TOUCHE := ["Tram Z : « Merci de ne pas tripoter le conducteur. »", "Mina Moteur : « Pas les doigts ! »", "Tram Z : « Ce bouton ne fait rien. Je préfère vous le dire. »"]


func _apres_le_pupitre(reussie: bool) -> void:
	histoire.rendre_la_main()
	if reussie:
		Sons.jouer("jingle_quete", -4.0)
		histoire.accomplir(QUETE, "console_validee")
		_apres = "voyage"
	histoire.sauvegarder()


func _se_promener(k: int) -> void:
	if k == voyage.epoque:
		histoire.annoncer("Tram Z : « Vous y êtes. C'était mon trajet le plus réussi. »", 4.0)
		return
	_promene = true
	voyage.partir([k])
	histoire.annoncer(DIRES["depart"], 4.0)


## Le grand départ : la musique et les siècles partent à la même seconde.
func _partir() -> void:
	voyage.poser(0)
	voyage.partir(range(1, Voyage.EPOQUES.size()))
	histoire.annoncer(DIRES["depart"], 3.6)
	_air.stream = load("res://sons/airs/z_voyage.ogg")
	_air.volume_db = 0.0
	_air.play()


func _au_terminus() -> void:
	Sons.jouer("tram_z_frein", -8.0)
	if _promene:
		_promene = false
	elif _etape() == "voyage":
		histoire.accomplir(QUETE, "voyage")
	histoire.sauvegarder()


## « tram:… » dans donnees/histoire.json.
func effet(quoi: String) -> void:
	match quoi:
		"presser":
			if voyage:
				voyage.presse = true
		"retour":
			_apres = "retour"


func apres_dialogue() -> void:
	_tour = 0.0


func _musique(delta: float) -> void:
	if dans() and not histoire.occupe() and not histoire.interieurs.occupe and _apres != "":
		var quoi := _apres
		_apres = ""
		if quoi == "voyage":
			_partir()
		else:
			_promene = true
			voyage.partir([0])
	if _air.playing:
		var vise := -60.0 if voyage == null or voyage.presse or not dans() else (-8.0 if Sons.parle() or histoire.dialogue.ouvert else 0.0)
		Sons.doser(_air, move_toward(_air.volume_db, vise, delta * 26.0))
		if _air.volume_db <= -59.0:
			_air.stop()
	var taire: bool = dans() and (occupe() or _air.playing) and not _scene()
	if taire != _tait:
		_tait = taire
		Sons.se_taire_en_musique(taire)
