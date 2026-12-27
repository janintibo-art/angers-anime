extends Node
## Musique, ambiances, bruitages et voix.
## Les airs sont écrits pour le jeu (outils/musique) et joués sur de vrais instruments ; les bruits viennent d'enregistrements ou
## de calculs (outils/sons). Tout est libre de droits, et chacun est cité dans sons/CREDITS.txt.
## Le choix des airs est l'affaire du maître de musique (maestro.gd), les bruits de la ville celle du paysage (paysage.gd).
## Les voix enregistrées, quand elles existent, sont dans sons/voix/<empreinte>.ogg, où l'empreinte
## vient du nom du personnage et de sa réplique (voir empreinte()). Sinon le personnage « babille ».
## Les habitants, eux, ont trop à dire pour un fichier par phrase : chacun a sa bande, sons/gens/<habitant>.ogg, et
## sons/gens/index.json dit où commence chaque réplique (outils/voix/fabriquer_gens.py).
## Touche F4 : couper ou remettre le son. La force de chaque sorte de son se règle dans le menu « Réglages ».

const Relief := preload("res://scripts/relief.gd")
const Perso := preload("res://scripts/personnage.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Maestro := preload("res://scripts/maestro.gd")
const Paysage := preload("res://scripts/paysage.gd")
const DOSSIER := "res://sons/"
const INDEX_DES_BANDES := "res://sons/gens/index.json"
## Combien de bandes on garde en mémoire : elles pèsent un mégaoctet chacune.
const BANDES_GARDEES := 3
const BUS := {"Musique": -5.0, "Bruits": -5.0, "Voix": -1.0}
## Les airs qui sortent du rang : plus forts que les autres dans leur fichier, ou plus en vue.
const FORCES := {"musique_theatre": -5.0, "musique_cinematique": -3.0, "musique_descente": -3.0, "airs/cinematique": 1.0}
## Voix de babil (grave, moyen, aigu, tres_aigu) et hauteur pour chaque personnage.
const TIMBRES := {
	"René": ["grave", 1.0], "Gaspard": ["moyen", 1.12], "Clovis Click": ["moyen", 1.18],
	"Madame Tampon": ["aigu", 0.92], "Monsieur Rideau": ["grave", 1.12], "Madame Ardoise": ["aigu", 0.86],
	"Agent d'accueil": ["moyen", 0.95], "Madame Fouace": ["aigu", 1.0], "Hippolyte": ["moyen", 1.05],
	"Zoé": ["tres_aigu", 0.95], "Monsieur Vélin": ["grave", 1.2], "Ludo": ["moyen", 1.0],
	"Capucine": ["aigu", 1.08], "Inès": ["aigu", 1.12], "Firmin, le souffleur": ["grave", 1.3],
	"Monsieur Rillaud": ["grave", 1.08], "L'imprimante": ["tres_aigu", 0.7],
	"Dédé": ["grave", 1.15], "Maud": ["aigu", 1.15],
	"Brigadière Sifflet": ["aigu", 0.95], "Agent du guet": ["moyen", 0.98], "Agente du guet": ["aigu", 1.05],
	"Tonton Griotte": ["grave", 1.02], "Loubard": ["moyen", 0.88],
	"Josiane Compteur": ["aigu", 0.90], "Madame Poinçon": ["aigu", 1.02], "Anselme Retard": ["grave", 1.18],
	"Régine": ["aigu", 0.90], "Célestin Goulot": ["grave", 1.04], "Taurin": ["grave", 0.96],
	"Grignote Ier": ["tres_aigu", 1.25], "Le chambellan": ["tres_aigu", 1.10], "Garde à la fourchette": ["tres_aigu", 1.18], "Le pilote": ["tres_aigu", 1.05],
}
## Bruit de roulement de chaque véhicule, et la distance où il s'entend encore bien.
const ROULEMENTS := {"tram": ["tram_roulement", 9.0], "bus": ["moteur_bus", 7.0], "taxi": ["moteur_taxi", 5.0]}
## Ce qu'on joue dans chaque salle (maestro.gd) ; dans les autres boutiques, l'air du comptoir.
const LIEUX := {"logis": "cour", "ronde": "cour", "chapelle": "chapelle", "cathedrale": "chapelle", "apocalypse": "tenture", "theatre": "theatre", "commerce_1": "cabinet", "commerce_5": "cabinet",
	"commerce_jeux": "cabinet", "commerce_guet": "poste",
	"collegiale": "chapelle", "trinite": "chapelle", "toussaint": "tenture", "ronceray": "tenture", "tour_aubin": "cour", "pince": "cabinet",
	"aubin_pdc": "chapelle", "chateau_pdc": "cour", "maurille": "tenture", "erigne": "chapelle", "venant": "tenture",
	"eveche": "cour", "museum": "cabinet", "esviere": "chapelle", "madeleine": "tenture", "leonard": "chapelle", "gemmes": "tenture",
	"belligan": "cabinet", "baumette": "chapelle", "chanze": "cour", "tram_z": "cabinet"}
const AIR_DU_PROLOGUE := "airs/cinematique"
## Ceux-là doivent partir sans attendre : on ne fait pas patienter le guet.
const TOUJOURS_PRETS := ["airs/poursuite", "airs/rixe"]
## Au-delà de cette hauteur, pendant ce temps-là, le roi est perché ; il ne l'est plus en repassant sous l'autre.
const PERCHE := Vector3(9.0, 4.0, 4.0)
## Les maisons des amis du roi (logis.gd).
const CHEZ_UN_AMI := "chez_"
## Et ses squats (squats.gd).
const CHEZ_LE_ROI := "squat_"

## Les égouts, les caves et les cryptes (dessous.gd).
const SOUS_LA_VILLE := "dessous"
## L'air des galeries passe une fois (80 s), puis laisse la place aux gouttes, et revient : on ne se promène pas dans un disque rayé.
const AIR_DES_GALERIES := Vector3(5.0, 85.0, 150.0)
## Au bout de la ligne, on n'entend que les gouttes ; la musique ne commence qu'en entrant dans la grande chambre, elle passe une
## fois, et elle attend ce temps-là avant de revenir.
const LA_MINE := ["chambre", "recette", "asaphe", "g_fond", "g_vieux"]
const SILENCE_DES_FONDS := 210.0
## Ce qu'on entend revenir des murs : [la sorte de son, sa force, la taille de la salle, le retard en millisecondes].
const RESONANCES := {
	"galerie": [["Bruits", 0.24, 0.74, 30.0], ["Voix", 0.09, 0.55, 30.0]],
	"chambre": [["Bruits", 0.36, 0.97, 170.0], ["Voix", 0.17, 0.95, 210.0]],
}

## Les squats où il y a du parquet.
const PLANCHERS := ["squat_montee", "squat_doutre", "squat_marceau", "squat_quai"]
## La force d'un pas, selon ce qu'il y a dessous.
const PAS := {"pierre": 0.0, "mouille": -3.0, "herbe": -2.0, "gravier": -1.0, "ardoise": 0.0, "bois": -5.0, "eau": -1.0}
## Les portes : [le bruit, sa force].
const PORTES := {"commerce": ["ville/porte_boutique", 5.0], "chateau": ["ville/porte_lourde", 3.0], "squat": ["ville/porte_squat", 0.0]}

static var instance: Node = null

var principal: Node3D
var joueur: Node3D
var _musiques: Array[AudioStreamPlayer] = []
var _musique_active := 0
var _noms: Array[String] = ["", ""]
var _piste := ""
var maestro := Maestro.new()
var paysage: Paysage
var _boucle := true                 # l'air en cours tourne-t-il en rond ?
var _fini := false                  # il est allé au bout
var _joue := 0.0                    # depuis quand il se joue
var _s_eteint := INF                # et au bout de combien de temps il s'éteint, s'il n'a pas de fin à lui
var _en_route := ""                 # l'air qu'on va chercher d'avance
var _queue_du_prologue := false     # le prologue est fini, sa musique pas encore
var _perche := 0.0
var _lieu_dit := ""                 # où l'on est, d'après la musique
var _lieu_depuis := 0.0
var _bruits: Array[AudioStreamPlayer] = []
var _voix: AudioStreamPlayer
var _babil_reste := 0.0
var _babil_timbre := ""
var _babil_hauteur := 1.0
var _cache := {}
var _prises := {}                   # un bruit et toutes ses prises
var _sacs := {}                     # celles qu'on n'a pas encore entendues à ce tour
var _entendue := {}                 # et la dernière qui est sortie du sac
var _vehicules: Array = []         # [véhicule, son de roulement, à l'arrêt]
var _train: AudioStreamPlayer3D    # le train de la gare, qui roule de temps en temps
var _humeur_du_train := ""
var _pas := 0.0
var _au_sol := true
var _vitesse_y := 0.0
var _dedans := ""
var _parole := false
var _a_dire := []                                          # répliques d'une annonce, à dire à la suite
var _index := {}                                           # habitant -> { marque : [début, durée(, bande)] }, en centièmes de seconde
var _bandes := {}                                          # habitant (ou habitant_2…) -> sa bande, la dernière servie à la fin
var _disque := ""                                           # celui que le roi a choisi chez Barnabé
var _sans_musique := false
var _sous_terre := 0.0                                      # depuis combien de temps on est dessous
var _air_des_fonds := INF                                   # et depuis combien de temps la grande chambre a commencé son air
var _voute := ""                                            # ce qui résonne autour du roi
var _tablee: Array = []                                     # les convives d'une soirée : leurs bandes restent chargées
var _jusqu_a := 0.0                                        # où s'arrête, sur la bande, la réplique en cours
var _replique := RegEx.create_from_string("^([^«»:]+) : « (.+) »")   # la même que dans fabriquer_voix.py
var _qui := ""                          # celui qui parle en ce moment
var _bouche := Vector2.ZERO             # son ouverture et sa rondeur
var _parleur := ""                      # celui dont la bouche bouge
var _spectre: AudioEffectSpectrumAnalyzerInstance
var alea := RandomNumberGenerator.new()


func _init() -> void:
	instance = self


func _exit_tree() -> void:
	if instance == self:
		instance = null


func preparer(p_principal: Node3D, p_joueur: Node3D) -> void:
	principal = p_principal
	joueur = p_joueur
	for nom in BUS:
		if AudioServer.get_bus_index(nom) < 0:
			AudioServer.add_bus()
			var i := AudioServer.bus_count - 1
			AudioServer.set_bus_name(i, nom)
			AudioServer.set_bus_send(i, "Master")
	regler_les_volumes()
	if AudioServer.get_bus_effect_count(0) == 0:
		# Quand tout sonne à la fois, on retient les pointes au lieu de les écraser.
		var garde_fou := AudioEffectHardLimiter.new()
		garde_fou.ceiling_db = -0.5
		AudioServer.add_bus_effect(0, garde_fou)
	var bus_voix := AudioServer.get_bus_index("Voix")
	if AudioServer.get_bus_effect_count(bus_voix) == 0:
		AudioServer.add_bus_effect(bus_voix, AudioEffectSpectrumAnalyzer.new())
	_spectre = AudioServer.get_bus_effect_instance(bus_voix, 0) as AudioEffectSpectrumAnalyzerInstance
	_batir_l_echo()
	for i in 2:
		var m := AudioStreamPlayer.new()
		m.bus = "Musique"
		m.volume_db = -60.0
		m.finished.connect(func() -> void: _fini = _fini or i == _musique_active)
		add_child(m)
		_musiques.append(m)
	for air: String in TOUJOURS_PRETS:
		_son(air, true)
	paysage = Paysage.new()
	paysage.name = "Paysage"
	add_child(paysage)
	paysage.preparer(self, principal, joueur)
	for i in 8:
		var b := AudioStreamPlayer.new()
		b.bus = "Bruits"
		add_child(b)
		_bruits.append(b)
	_voix = AudioStreamPlayer.new()
	_voix.bus = "Voix"
	_voix.finished.connect(_ligne_suivante)
	add_child(_voix)
	_sources_fixes()


## À zéro, la sorte se tait pour de bon.
static func regler_les_volumes() -> void:
	Qualite.actuel()      # lit les réglages, si ce n'est pas déjà fait
	for nom in BUS:
		var i := AudioServer.get_bus_index(nom)
		if i >= 0:
			var force := int(Qualite.sons[nom]) / 10.0
			AudioServer.set_bus_mute(i, force <= 0.0)
			AudioServer.set_bus_volume_db(i, BUS[nom] + linear_to_db(maxf(force * force, 0.001)))


## L'écho du dessous, sur les bruits et un peu sur les voix ; il ne sert que sous la ville.
func _batir_l_echo() -> void:
	for e: Array in RESONANCES["galerie"]:
		var bus := AudioServer.get_bus_index(e[0])
		for k in AudioServer.get_bus_effect_count(bus):
			if AudioServer.get_bus_effect(bus, k) is AudioEffectReverb:
				bus = -1
				break
		if bus < 0:
			continue
		var r := AudioEffectReverb.new()
		r.dry = 1.0
		r.damping = 0.55
		r.predelay_feedback = 0.2
		r.hipass = 0.10
		AudioServer.add_bus_effect(bus, r)
	_resonner("")


## `voute` : ce que le roi a au-dessus de la tête, dans RESONANCES ; rien à l'air libre.
func _resonner(voute: String) -> void:
	_voute = voute
	for e: Array in RESONANCES["galerie" if voute == "" else voute]:
		var bus := AudioServer.get_bus_index(e[0])
		for k in AudioServer.get_bus_effect_count(bus):
			var r := AudioServer.get_bus_effect(bus, k) as AudioEffectReverb
			if r:
				r.wet = e[1]
				r.room_size = e[2]
				r.predelay_msec = e[3]
				AudioServer.set_bus_effect_enabled(bus, k, voute != "")


## Le roulement du tram suit chaque rame ; les fontaines clapotent là où la carte en place.
func _sources_fixes() -> void:
	var vie := principal.get_node_or_null("Vie")
	if vie:
		for m in vie.get("mobiles"):
			_suivre(m)
	var gare: Node3D = principal.get("gare")
	if gare and gare.milieu_du_train() != Vector3.INF:
		_train = AudioStreamPlayer3D.new()
		_train.stream = _son("train_roulement", true)
		_train.bus = "Bruits"
		_train.unit_size = 14.0
		_train.max_distance = 160.0
		_train.volume_db = -60.0
		add_child(_train)
		_humeur_du_train = gare.humeur
	for f in (principal.get("objets_ville") as Dictionary).get("fontaine", []):
		var p := AudioStreamPlayer3D.new()
		p.stream = _son("fontaine", true)
		p.bus = "Bruits"
		p.unit_size = 3.0
		p.max_distance = 28.0
		p.volume_db = -4.0
		add_child(p)
		p.global_position = Relief.au_sol(Vector3(float(f[0]), 0, float(f[1])), 0.8)
		p.play(alea.randf() * 4.0)


## Un son en boucle attaché à un objet ; à lui de le lancer et de le régler. Rien si le jeu tourne sans sons.
static func attacher(nom: String, objet: Node3D, portee: float) -> AudioStreamPlayer3D:
	if instance == null:
		return null
	var p := AudioStreamPlayer3D.new()
	p.stream = instance._son(nom, true)
	p.bus = "Bruits"
	p.unit_size = portee
	p.max_distance = 110.0
	objet.add_child(p)
	return p


## Le bruit de roulement d'un tram, d'un bus ou d'un taxi, attaché au véhicule.
static func suivre(m: Object) -> void:
	if instance:
		instance._suivre(m)


func _suivre(m: Object) -> void:
	if m.wagons.is_empty() or _vehicules.any(func(v: Array) -> bool: return v[0] == m):
		return
	var bruit: Array = ROULEMENTS.get(m.sorte, ROULEMENTS["tram"])
	var p := AudioStreamPlayer3D.new()
	p.stream = _son(bruit[0], true)
	p.bus = "Bruits"
	p.unit_size = bruit[1]
	p.max_distance = 90.0
	p.volume_db = -40.0
	(m.wagons[m.wagons.size() / 2][0] as Node3D).add_child(p)
	p.play(alea.randf() * 3.0)
	_vehicules.append([m, p, m.pause > 0.0])


## Un son, gardé en mémoire. Celui qui tourne en rond est un double : le même air peut aussi ne passer qu'une fois, ailleurs.
func _son(nom: String, boucle := false) -> AudioStream:
	var cle := nom + "*" if boucle else nom
	if _cache.has(cle):
		return _cache[cle]
	var chemin := DOSSIER + nom + ".ogg"
	var s: AudioStream = null
	if nom == _en_route:
		s = ResourceLoader.load_threaded_get(chemin)
		_en_route = ""
	elif ResourceLoader.exists(chemin):
		s = load(chemin)
	if boucle and s is AudioStreamOggVorbis:
		s = s.duplicate()
		(s as AudioStreamOggVorbis).loop = true
	_cache[cle] = s
	return s


## Va chercher un air pendant qu'on se tait encore : rien ne saute au moment de le jouer.
func _aller_chercher(nom: String) -> void:
	if nom == _en_route or _cache.has(nom) or _cache.has(nom + "*"):
		return
	if _en_route != "":
		ResourceLoader.load_threaded_get(DOSSIER + _en_route + ".ogg")
		_en_route = ""
	if nom != "" and ResourceLoader.exists(DOSSIER + nom + ".ogg") and ResourceLoader.load_threaded_request(DOSSIER + nom + ".ogg") == OK:
		_en_route = nom


## Une porte ne claque jamais deux fois pareil : un bruit peut avoir plusieurs prises, porte, porte_1, porte_2, ou merle_0,
## merle_1… On les pioche dans un sac sans les y remettre, et jamais deux fois de suite la même.
func _prise(nom: String) -> String:
	if not _prises.has(nom):
		var l: Array[String] = []
		if ResourceLoader.exists(DOSSIER + nom + ".ogg"):
			l.append(nom)
		var k := l.size()
		while ResourceLoader.exists(DOSSIER + "%s_%d.ogg" % [nom, k]):
			l.append("%s_%d" % [nom, k])
			k += 1
		_prises[nom] = l
	var toutes: Array[String] = _prises[nom]
	if toutes.size() < 2:
		return nom if toutes.is_empty() else toutes[0]
	var sac: Array = _sacs.get_or_add(nom, [])
	if sac.is_empty():
		sac.append_array(toutes)
		sac.shuffle()
		if sac.back() == _entendue.get(nom, ""):
			sac.push_front(sac.pop_back())
	_entendue[nom] = sac.pop_back()
	return _entendue[nom]


## Joue un bruitage une fois (jingle_quete, porte, applaudissements…). La hauteur par défaut laisse varier les bruits à plusieurs
## prises ; en donner une l'impose.
static func jouer(nom: String, volume := 0.0, hauteur := 1.0) -> void:
	if instance:
		instance._jouer(nom, volume, hauteur)


func _jouer(nom: String, volume: float, hauteur: float) -> void:
	var s := _son(_prise(nom))
	if s == null:
		return
	if hauteur == 1.0:
		hauteur = _hauteur(nom)
	var libre: AudioStreamPlayer = _bruits[0]
	for b in _bruits:
		if not b.playing:
			libre = b
			break
	libre.stream = s
	libre.volume_db = volume
	libre.pitch_scale = hauteur
	libre.play()


## Les bruits qui ont plusieurs prises varient aussi un peu de hauteur ; les petites phrases de musique, jamais.
func _hauteur(nom: String) -> float:
	return 1.0 if nom.begins_with("jingle") or (_prises[nom] as Array).size() < 2 else alea.randf_range(0.97, 1.03)


## Bruitage placé dans l'espace (le haut-parleur du théâtre…).
## `portee` : distance où le bruit garde toute sa force ; un klaxon porte plus loin qu'un pas.
static func jouer_ici(nom: String, ou: Vector3, volume := 0.0, portee := 6.0) -> void:
	if instance:
		instance._jouer_ici(nom, ou, volume, portee)


## `jusqu_a` : au-delà, on n'entend plus rien ; sans lui, le bruit s'éteint tout seul avec la distance.
func _jouer_ici(nom: String, ou: Vector3, volume: float, portee: float, jusqu_a := 0.0) -> void:
	var s := _son(_prise(nom))
	if s == null:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = s
	p.bus = "Bruits"
	p.volume_db = volume
	p.pitch_scale = _hauteur(nom)
	p.unit_size = portee
	p.max_distance = jusqu_a
	add_child(p)
	p.global_position = ou
	p.finished.connect(p.queue_free)
	p.play()


static func empreinte(qui: String, texte: String) -> String:
	return (qui + "|" + texte).md5_text().substr(0, 16)


## Une réplique commence : sa voix enregistrée si elle existe, sinon un babil au timbre du personnage.
## `babil` faux pour la voix off : rien plutôt qu'un babil. `bande` : l'habitant qui parle, s'il a la sienne.
static func dire(qui: String, texte: String, babil := true, bande := "") -> void:
	if instance:
		instance._a_dire.clear()
		instance._dire(qui, texte, babil, bande)


## Plusieurs répliques, l'une après l'autre : [[nom, texte, bande]…].
static func dire_a_la_suite(lignes: Array) -> void:
	if instance:
		instance._a_dire = lignes
		instance._ligne_suivante()


## Une voix se fait-elle entendre ?
static func parle() -> bool:
	return instance != null and (instance._voix.playing or not instance._a_dire.is_empty())


static func taire() -> void:
	if instance:
		instance._a_dire.clear()
		instance._voix.stop()
		instance._jusqu_a = 0.0
		instance._babil_reste = 0.0


## Une phrase affichée en bas de l'écran : chaque ligne « Nom : « réplique » » est dite par la
## voix de ce personnage, l'une après l'autre. Pas de babil : sans voix enregistrée, on se tait.
static func dire_annonce(phrase: String) -> void:
	if instance:
		instance._dire_annonce(phrase)


func _dire_annonce(phrase: String) -> void:
	var lignes := []
	for ligne in phrase.split("\n"):
		var m := _replique.search(ligne)
		if m:
			lignes.append([m.get_string(1), m.get_string(2)])
	if lignes.is_empty():
		return
	_a_dire = lignes
	_ligne_suivante()


func _ligne_suivante() -> void:
	if not _a_dire.is_empty():
		var l: Array = _a_dire.pop_front()
		_dire(l[0], l[1], false, l[2] if l.size() > 2 else "")


## Un habitant a-t-il cette phrase sur sa bande ? Si oui, il la dit.
func _dire_sur_bande(qui: String, texte: String) -> bool:
	if _index.is_empty():
		var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(INDEX_DES_BANDES)) if FileAccess.file_exists(INDEX_DES_BANDES) else null
		_index = lu if lu is Dictionary else {"": {}}
	var ou: Variant = (_index.get(qui, {}) as Dictionary).get(Repliques.marque(texte))
	if ou == null:
		return false
	# Ce qu'un habitant a appris à dire depuis sa première bande est sur une bande de plus : <habitant>_2.ogg, puis _3…
	var nom := qui if (ou as Array).size() < 3 else "%s_%d" % [qui, int(ou[2])]
	var bande: AudioStream = _bandes.get(nom)
	_bandes.erase(nom)
	if bande == null:
		bande = load("res://sons/gens/%s.ogg" % nom) as AudioStream
		if bande == null:
			return false
		_oublier_une_bande()
	_bandes[nom] = bande
	_voix.stream = bande
	_voix.pitch_scale = 1.0
	_voix.volume_db = 0.0
	_voix.play(float(ou[0]) / 100.0)
	_jusqu_a = float(ou[0] + ou[1]) / 100.0
	return true


## Combien de secondes la réplique en cours durera encore.
static func reste_a_dire() -> float:
	if instance == null or not instance._voix.playing or instance._voix.stream == null:
		return 0.0
	var fin: float = instance._jusqu_a if instance._jusqu_a > 0.0 else instance._voix.stream.get_length()
	return maxf(fin - instance._voix.get_playback_position(), 0.0)


## Où en est ce morceau, en secondes, si c'est bien lui que l'on entend ; sinon, moins que rien. La draisine bat la mesure avec.
static func position_de(morceau: String) -> float:
	if instance == null or instance._piste != morceau:
		return -1.0
	var m: AudioStreamPlayer = instance._musiques[instance._musique_active]
	return maxf(m.get_playback_position() + AudioServer.get_time_since_last_mix() - AudioServer.get_output_latency(), 0.0) if m.playing else -1.0


## La musique de fond s'efface : quelqu'un joue pour de vrai (jeu_rythme.gd).
static func se_taire_en_musique(oui: bool) -> void:
	if instance:
		instance._sans_musique = oui


## Le nom de l'air qui se joue, pour les réglages ; rien si ce n'est pas au maître de musique d'en choisir un.
static func air_du_moment() -> String:
	return instance.maestro.titre() if instance and instance.maestro.lieu != "" else ""


static func changer_d_air(sens: int) -> void:
	if instance:
		instance.maestro.changer(sens)


## Le roi pose un disque sur la platine de Barnabé (services.gd).
static func mettre(morceau: String) -> void:
	if instance:
		instance._disque = morceau


func _oublier_une_bande() -> void:
	for id in _bandes.keys():
		if _bandes.size() < BANDES_GARDEES + _tablee.size():
			return
		if not id in _tablee:
			_bandes.erase(id)


## Ceux qui vont parler ce soir, chez un ami du roi (soiree.gd) : leurs voix se chargent d'avance, pendant que l'écran est
## noir, pour qu'aucune réplique n'arrive en retard. Une liste vide les rend.
static func garder_les_voix(ids: Array) -> void:
	if instance:
		instance._garder_les_voix(ids)


func _garder_les_voix(ids: Array) -> void:
	_tablee = ids
	for id in ids:
		if not _bandes.has(id):
			var bande := load("res://sons/gens/%s.ogg" % id) as AudioStream
			if bande:
				_bandes[id] = bande
	_oublier_une_bande()


func _dire(qui: String, texte: String, babil: bool, bande := "") -> void:
	# Une ligne vide (choix de réponse, sous-titre effacé) laisse finir la phrase en cours.
	if texte.strip_edges() == "" or texte == "…":
		return
	_voix.stop()
	_jusqu_a = 0.0
	_babil_reste = 0.0
	_qui = qui
	if bande != "" and _dire_sur_bande(bande, texte):
		if bande == "pixel":
			_jouer("pigeon_%d" % alea.randi_range(0, 2), -12.0, 1.1)
		return
	var enregistree := _son("voix/" + empreinte(qui, texte))
	if enregistree:
		_voix.stream = enregistree
		_voix.pitch_scale = 1.0
		_voix.volume_db = 0.0
		_voix.play()
		if qui == "Pixel":
			_jouer("pigeon_%d" % alea.randi_range(0, 2), -12.0, 1.1)
		return
	if not babil:
		return
	if qui == "Pixel":
		_babil_timbre = "pigeon"
		_babil_hauteur = 1.25
	else:
		var t: Array = TIMBRES.get(qui, ["moyen" if hash(qui) % 2 == 0 else "aigu", 0.9 + float(hash(qui) % 5) * 0.05])
		_babil_timbre = "babil_" + String(t[0])
		_babil_hauteur = float(t[1])
	# Le babil dure à peu près le temps d'écrire la réplique, sans dépasser quelques secondes.
	_babil_reste = clampf(texte.length() / 45.0, 0.4, 3.2)


func _babiller() -> void:
	if _babil_reste <= 0.0 or _voix.playing:
		return
	var s := _son("%s_%d" % [_babil_timbre, alea.randi_range(0, 2)])
	if s == null:
		_babil_reste = 0.0
		return
	_voix.stream = s
	_voix.pitch_scale = _babil_hauteur * alea.randf_range(0.94, 1.06)
	_voix.volume_db = -6.0 if _babil_timbre == "pigeon" else -3.0
	_voix.play()
	_babil_reste -= s.get_length() / _voix.pitch_scale


## La bouche de celui qui parle suit sa voix : ouverte quand elle porte, ronde sur les sons graves (o, ou), étirée sur
## les aigus (i, é). Seuls bougent les personnages que l'on voit (Perso.nommer).
func _articuler(delta: float) -> void:
	var qui := _qui if _voix.playing else ""
	if qui != _parleur:
		for m in Perso.parleurs(_parleur):
			Perso.parler(m, 0.0, 0.0)
		_parleur = qui
		_bouche = Vector2.ZERO
	if qui == "" or qui == "René" or _spectre == null:
		return
	var grave := _spectre.get_magnitude_for_frequency_range(180.0, 700.0).length()
	var aigu := _spectre.get_magnitude_for_frequency_range(1300.0, 3400.0).length()
	var force := grave + 1.6 * aigu
	var ouverture := pow(clampf((linear_to_db(maxf(force, 0.00001)) + 48.0) / 36.0, 0.0, 1.0), 1.3)
	var rondeur := clampf(1.35 - 5.5 * aigu / maxf(grave, 0.0001), 0.0, 1.0)
	_bouche = _bouche.lerp(Vector2(ouverture, rondeur), 1.0 - exp(-delta * 24.0))
	for m in Perso.parleurs(qui):
		Perso.parler(m, _bouche.x, _bouche.y)


# --- Choix de la musique ----------------------------------------------------------------

## Les airs qui ne se discutent pas : l'écran-titre, le prologue, le guet aux trousses, un disque choisi. « ? » : au maître de
## musique de voir.
func _piste_imposee(histoire: Node) -> String:
	_boucle = true
	if _sans_musique:
		return ""
	if principal.get("accueil") != null:
		return "musique_titre"
	var cine := principal.get_node_or_null("Cinematique")
	if cine and not cine.get("fini"):
		_boucle = false
		return cine.get("air") if cine.get("air") else AIR_DU_PROLOGUE
	if _queue_du_prologue:
		if not _fini and _dedans == "":
			_boucle = false
			return AIR_DU_PROLOGUE
		_queue_du_prologue = false
		maestro.apres_le_prologue()
	if _dedans == "chez_barnabe" and _disque != "":
		return _disque
	if _dedans.begins_with(CHEZ_LE_ROI):
		# Le poste ou le tourne-disque, s'il y en a un qui tourne ; sinon, le silence d'une maison vide.
		var tourne: String = _disque if _disque != "" else (histoire.squats.chambre.musique() if histoire else "")
		return "?" if tourne == "musique_radio" else tourne
	if _dedans == SOUS_LA_VILLE:
		return _air_du_dessous(histoire.dessous) if histoire else ""
	if histoire and _dedans == "" and histoire.get("pret"):
		if histoire.survie.guet.poursuite():
			return "airs/poursuite"
		if not histoire.survie.bagarre.adversaires.is_empty():
			return "airs/rixe"
	return "?"


## Où l'on est, pour le maître de musique (maestro.gd). Dehors, l'endroit et l'heure comptent ; il faut y rester un peu pour
## que la musique s'en aperçoive.
func _lieu(histoire: Node, delta: float) -> String:
	if _dedans.begins_with(CHEZ_LE_ROI):
		return "radio"
	if _dedans.begins_with(CHEZ_UN_AMI) or (_dedans != "" and histoire and histoire.get("logis") and histoire.logis.soiree):
		return "amis"      # la partie du jeudi, dans la boutique de jeux, en est une aussi
	if _dedans == "cathedrale" and histoire and histoire.get("orgue") and histoire.orgue.finie():
		return "orgue"
	if _dedans != "":
		return LIEUX.get(_dedans, "comptoir")
	_perche = clampf(_perche + (delta if paysage.altitude > PERCHE.x else (-delta if paysage.altitude < PERCHE.y else 0.0)), 0.0, PERCHE.z * 1.5)
	var heure := int(principal.get("ambiance"))
	var ici := "jour"
	if histoire and histoire.get("tresors") and histoire.tresors.chasse != "":
		ici = "piste"
	elif _perche > PERCHE.z:
		ici = "hauteurs"
	elif heure == 2:
		ici = "nuit"
	elif bool(principal.get("pluie")):
		ici = "pluie"
	elif paysage.ici[Paysage.EAU] > 0.5 or paysage.ici[Paysage.CHAMPS] > 0.6:
		ici = "loire"
	elif heure == 1:
		ici = "doree"
	_lieu_depuis = _lieu_depuis + delta if ici != _lieu_dit else 0.0
	if _lieu_depuis > 3.0 or not _lieu_dit in Maestro.DEHORS:
		_lieu_dit = ici
	return _lieu_dit


## Le prologue est fini. Vu jusqu'au bout, sa musique termine sa phrase pendant que le joueur fait ses premiers pas ; passé,
## elle s'efface.
static func apres_le_prologue(passe: bool) -> void:
	if instance:
		instance._queue_du_prologue = not passe
		if passe:
			instance.maestro.apres_le_prologue()


## La baignoire a son galop, le caveau l'air du château ; à la cour, l'orchestre des rats joue pour de vrai. Le reste du temps,
## une promenade sur la pointe des pieds, puis plus rien que l'eau.
func _air_du_dessous(dessous: Node3D) -> String:
	var lieu := String(dessous.place.get("nom", ""))
	if dessous.royaume.nacelle != null:
		return "musique_descente"
	if dessous.fonds.petit_jeu != null and dessous.fonds.petit_jeu.air != "?":
		var air: String = dessous.fonds.petit_jeu.air
		if air != _piste:
			_air_des_fonds = 0.0
		return air
	if lieu in LA_MINE:
		return _air_de_la_mine(lieu, "musique_fonds_jour" if dessous.fonds.etape == "fini" else "musique_fonds")
	if lieu == "caveau":
		return "musique_cinematique"
	if dessous.royaume.cour.on_joue(joueur.global_position) or lieu in ["mithra", "necropole"]:
		return ""
	var ou := fmod(_sous_terre, AIR_DES_GALERIES.z)
	return "musique_dessous" if ou > AIR_DES_GALERIES.x and ou < AIR_DES_GALERIES.y else ""


func _air_de_la_mine(lieu: String, air: String) -> String:
	var duree := _son(air, true).get_length()
	if lieu == "chambre" and _air_des_fonds > duree + SILENCE_DES_FONDS:
		_air_des_fonds = 0.0
	return air if _air_des_fonds < duree else ""


## Le moteur recopie tout à chaque réglage, même s'il ne change rien : on ne le dérange que pour quelque chose.
static func doser(lecteur: AudioStreamPlayer, force: float) -> void:
	if lecteur.volume_db != force:
		lecteur.volume_db = force


## Fondu enchaîné d'un air à l'autre ; la musique se fait plus discrète pendant qu'on parle.
func _fondre(delta: float, histoire: Node) -> void:
	_joue += delta
	_fini = _fini or _joue > _s_eteint
	var voulue := _piste_imposee(histoire)
	var depart := 0.0
	var tours := 0
	if voulue == "?":
		voulue = Maestro.fichier(maestro.conduire(_lieu(histoire, delta), delta, _fini, _joue))
		depart = maestro.reprise
		tours = Maestro.tours(maestro.air)
		_boucle = tours > 0
		_aller_chercher(Maestro.fichier(maestro.a_venir))
	else:
		maestro.conduire("", delta, _fini, _joue)
	var fort: float = FORCES.get(voulue, 0.0) - (6.0 if _voix.playing or _babil_reste > 0.0 or _parole else 0.0)
	if voulue != _piste:
		_piste = voulue
		_fini = false
		_musique_active = 1 - _musique_active
		var m := _musiques[_musique_active]
		m.stream = _son(voulue, _boucle) if voulue != "" else null
		_noms[_musique_active] = voulue
		# Un air pris à son début a déjà son attaque ; on ne monte doucement que dans celui qu'on reprend en route.
		m.volume_db = -40.0 if depart > 0.0 else fort
		_joue = depart
		_s_eteint = m.stream.get_length() * tours - 2.5 if m.stream and tours > 0 else INF
		if m.stream:
			m.play(fmod(depart, m.stream.get_length()))
	for i in 2:
		doser(_musiques[i], move_toward(_musiques[i].volume_db, fort if i == _musique_active else -60.0, delta * 25.0))
		if i != _musique_active and _musiques[i].volume_db <= -59.0 and _musiques[i].stream:
			_musiques[i].stop()
			_musiques[i].stream = null
			# Un air pèse plus d'un mégaoctet : une fois éteint, on le rend.
			if _noms[i].begins_with(Maestro.DOSSIER) and _noms[i] != _noms[1 - i] and not _noms[i] in TOUJOURS_PRETS:
				_cache.erase(_noms[i])
				_cache.erase(_noms[i] + "*")


func _process(delta: float) -> void:
	if principal == null:
		return
	var interieurs := principal.get_node_or_null("Interieurs")
	var dedans := String(interieurs.get("dedans")) if interieurs else ""
	if dedans != _dedans:
		_pousser_la_porte(dedans if dedans != "" else _dedans, dedans != "")
		_sous_terre = 0.0
		_dedans = dedans
	_sous_terre += delta
	_air_des_fonds += delta
	var histoire := principal.get_node_or_null("Histoire")
	var voute := ""
	if _dedans == SOUS_LA_VILLE:
		voute = "chambre" if histoire and histoire.dessous.place.get("nom", "") == "chambre" else "galerie"
	if voute != _voute:
		_resonner(voute)
	_parole = histoire != null and histoire.get("dialogue") != null and bool(histoire.get("dialogue").get("ouvert"))
	_fondre(delta, histoire)
	paysage.ecouter(delta, _dedans, _piste != "" and not _fini, maestro.calme(), _voix.playing or _parole, _voute)
	if _jusqu_a > 0.0 and (not _voix.playing or _voix.get_playback_position() >= _jusqu_a):
		_jusqu_a = 0.0       # la bande continue avec une autre phrase : on coupe dans le silence entre les deux
		_voix.stop()
		_ligne_suivante()
	_babiller()
	_articuler(delta)
	_pas_du_roi(delta)
	for t in _vehicules:
		var m: Object = t[0]
		var arrete: bool = m.pause > 0.0 or m.arrive
		var p: AudioStreamPlayer3D = t[1]
		if m.sorte == "tram":
			p.volume_db = move_toward(p.volume_db, -40.0 if arrete else 0.0, delta * 30.0)
		else:
			# Un moteur tourne au ralenti à l'arrêt, et monte avec l'allure ; un taxi rangé se tait.
			var garee: bool = m.sorte == "taxi" and not m.noeud.visible
			p.volume_db = move_toward(p.volume_db, -60.0 if garee else (-14.0 if arrete else -6.0), delta * 30.0)
			p.pitch_scale = move_toward(p.pitch_scale, 0.72 + 0.05 * float(m.allure), delta * 0.6)
		if t[2] and not arrete and m.sorte != "taxi":
			# Départ : un coup de cloche pour la rame, les portes pour le bus.
			var c := AudioStreamPlayer3D.new()
			c.stream = _son("tram_cloche" if m.sorte == "tram" else "portes")
			c.bus = "Bruits"
			c.unit_size = 10.0
			p.get_parent().add_child(c)
			c.finished.connect(c.queue_free)
			c.play()
		t[2] = arrete
	_entendre_le_train(delta)


## Chaque boutique a sa clochette, le château et la cathédrale leurs gonds, et les squats une porte qui racle. Sous la ville, on
## passe par une plaque : elle a son bruit. Le prologue, lui, ne passe par aucune porte, sauf la sienne.
func _pousser_la_porte(salle: String, on_entre: bool) -> void:
	if SOUS_LA_VILLE in [salle, _dedans] or principal.get_node_or_null("Cinematique"):
		return
	var sorte := "commerce" if salle.begins_with("commerce") else ("squat" if salle.begins_with(CHEZ_LE_ROI) else ("chateau" if salle in Paysage.CHATEAU else ""))
	var porte: Array = PORTES.get(sorte, ["porte", -2.0])
	_jouer(porte[0], porte[1], 1.0)
	if sorte == "commerce":
		_jouer("ville/clochette_%d" % (absi(hash(salle)) % 7), -7.0 if on_entre else -10.0, 1.0)


## Le train de la gare : deux notes d'avertisseur quand il se décide, puis les bogies sur les joints.
func _entendre_le_train(delta: float) -> void:
	if _train == null:
		return
	var gare: Node3D = principal.get("gare")
	var allure: float = gare.allure
	var roule := allure > 0.2
	if roule:
		_train.global_position = gare.milieu_du_train() + Vector3(0, 1.0, 0)
		_train.pitch_scale = 0.62 + 0.04 * allure
		if not _train.playing:
			_train.play()
	elif _train.volume_db < -55.0 and _train.playing:
		_train.stop()
	_train.volume_db = move_toward(_train.volume_db, -2.0 if roule else -60.0, delta * 24.0)
	if gare.humeur != _humeur_du_train:
		_humeur_du_train = gare.humeur
		if _humeur_du_train in ["part", "revient"]:
			_jouer_ici("train_depart", gare.milieu_du_train() + Vector3(0, 2.0, 0), -2.0, 16.0)


## Le pas du roi : la pierre, l'herbe, le gravier des allées, l'ardoise d'un toit, le bois d'une boutique (paysage.gd).
func _pas_du_roi(delta: float) -> void:
	if not joueur is CharacterBody3D or not joueur.visible:
		return
	var j := joueur as CharacterBody3D
	if j.get("passager") or j.get("assis") or j.get("camera_libre") or j.get("cheval") != null:
		_au_sol = true
		return
	var sol := j.is_on_floor()
	if _au_sol and not sol and j.velocity.y > 2.0:
		_jouer("saut", -6.0, alea.randf_range(0.95, 1.05))
	if not _au_sol and sol and _vitesse_y < -4.0:
		_jouer("atterrissage", -4.0, 1.0)
	_au_sol = sol
	_vitesse_y = j.velocity.y
	var allure := Vector2(j.velocity.x, j.velocity.z).length()
	if not sol or allure < 0.8:
		_pas = 0.15
		return
	var anim: AnimationPlayer = Perso.lecteur(j.get("corps_visuel")) if j.get("corps_visuel") else null
	if anim and anim.current_animation in Perso.ALLURES_DU_ROI:
		# Le bruit tombe à l'instant où le pied se pose.
		var u := fposmod(anim.current_animation_position / anim.current_animation_length - Perso.POSE_DU_PIED, 0.5)
		if u < _pas:
			_bruit_de_pas(allure)
		_pas = u
		return
	_pas -= delta
	if _pas <= 0.0:
		_pas = clampf(2.1 / allure, 0.28, 0.62)
		_bruit_de_pas(allure)


func _bruit_de_pas(allure: float) -> void:
	var sol := paysage.sol(_dedans, PLANCHERS)
	if _dedans == SOUS_LA_VILLE:
		var dessous: Node3D = principal.get_node("Histoire").dessous
		sol = "eau" if dessous.dans_l_eau(joueur.global_position) else ("ardoise" if dessous.place.get("nom", "") in LA_MINE else "pierre")
	_jouer("pas_" + sol, PAS[sol] + (0.0 if allure < 6.0 else 3.0), alea.randf_range(0.92, 1.08))


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F4 and not event.alt_pressed:
		basculer_son()


## Coupe ou remet tout le son (F4, ou le menu « Réglages »).
func basculer_son() -> void:
	var coupe := not AudioServer.is_bus_mute(0)
	AudioServer.set_bus_mute(0, coupe)
	var histoire := principal.get_node_or_null("Histoire") if principal else null
	if histoire and histoire.has_method("annoncer"):
		histoire.annoncer("Son %s%s" % ["coupé" if coupe else "remis", "" if principal.get("tactile") else " (touche F4)"], 2.0)
