extends Node
## Musique, ambiances, bruitages et voix.
## Tous les sons sont fabriqués par outils/sons/fabriquer_sons.py (synthèse, donc libres de droits).
## Les voix enregistrées, quand elles existent, sont dans sons/voix/<empreinte>.ogg, où l'empreinte
## vient du nom du personnage et de sa réplique (voir empreinte()). Sinon le personnage « babille ».
## Les habitants, eux, ont trop à dire pour un fichier par phrase : chacun a sa bande, sons/gens/<habitant>.ogg, et
## sons/gens/index.json dit où commence chaque réplique (outils/voix/fabriquer_gens.py).
## Touche F4 : couper ou remettre le son. La force de chaque sorte de son se règle dans le menu « Réglages ».

const Relief := preload("res://scripts/relief.gd")
const Perso := preload("res://scripts/personnage.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Repliques := preload("res://scripts/repliques.gd")
const DOSSIER := "res://sons/"
const INDEX_DES_BANDES := "res://sons/gens/index.json"
## Combien de bandes on garde en mémoire : elles pèsent un mégaoctet chacune.
const BANDES_GARDEES := 3
const BUS := {"Musique": -11.0, "Bruits": -5.0, "Voix": -1.0}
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
## Salles du château et de la cathédrale : musique ancienne.
const SALLES_ANCIENNES := ["logis", "chapelle", "apocalypse", "ronde", "cathedrale"]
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

static var instance: Node = null

var principal: Node3D
var joueur: Node3D
var _musiques: Array[AudioStreamPlayer] = []
var _musique_active := 0
var _piste := ""
var _ambiance: AudioStreamPlayer
var _pluie: AudioStreamPlayer
var _ambiance_nom := ""
var _bruits: Array[AudioStreamPlayer] = []
var _voix: AudioStreamPlayer
var _babil_reste := 0.0
var _babil_timbre := ""
var _babil_hauteur := 1.0
var _cache := {}
var _vehicules: Array = []         # [véhicule, son de roulement, à l'arrêt]
var _train: AudioStreamPlayer3D    # le train de la gare, qui roule de temps en temps
var _humeur_du_train := ""
var _pas := 0.0
var _au_sol := true
var _vitesse_y := 0.0
var _dedans := ""
var _pigeon := 12.0
var _parole := false
var _a_dire := []                                          # répliques d'une annonce, à dire à la suite
var _index := {}                                           # habitant -> { marque : [début, durée] }, en centièmes de seconde
var _bandes := {}                                          # habitant -> sa bande, la dernière servie à la fin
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
	var bus_voix := AudioServer.get_bus_index("Voix")
	if AudioServer.get_bus_effect_count(bus_voix) == 0:
		AudioServer.add_bus_effect(bus_voix, AudioEffectSpectrumAnalyzer.new())
	_spectre = AudioServer.get_bus_effect_instance(bus_voix, 0) as AudioEffectSpectrumAnalyzerInstance
	_batir_l_echo()
	for i in 2:
		var m := AudioStreamPlayer.new()
		m.bus = "Musique"
		m.volume_db = -60.0
		add_child(m)
		_musiques.append(m)
	_ambiance = AudioStreamPlayer.new()
	_ambiance.bus = "Bruits"
	_ambiance.volume_db = -8.0
	add_child(_ambiance)
	_pluie = AudioStreamPlayer.new()
	_pluie.bus = "Bruits"
	_pluie.volume_db = -60.0
	add_child(_pluie)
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


func _son(nom: String, boucle := false) -> AudioStream:
	if _cache.has(nom):
		return _cache[nom]
	var chemin := DOSSIER + nom + ".ogg"
	var s: AudioStream = null
	if ResourceLoader.exists(chemin):
		s = load(chemin)
		if boucle and s is AudioStreamOggVorbis:
			(s as AudioStreamOggVorbis).loop = true
	_cache[nom] = s
	return s


## Joue un bruitage une fois (jingle_quete, porte, applaudissements…).
static func jouer(nom: String, volume := 0.0, hauteur := 1.0) -> void:
	if instance:
		instance._jouer(nom, volume, hauteur)


func _jouer(nom: String, volume: float, hauteur: float) -> void:
	var s := _son(nom)
	if s == null:
		return
	var libre: AudioStreamPlayer = _bruits[0]
	for b in _bruits:
		if not b.playing:
			libre = b
			break
	libre.stream = s
	libre.volume_db = volume
	libre.pitch_scale = hauteur
	libre.play()


## Bruitage placé dans l'espace (le haut-parleur du théâtre…).
## `portee` : distance où le bruit garde toute sa force ; un klaxon porte plus loin qu'un pas.
static func jouer_ici(nom: String, ou: Vector3, volume := 0.0, portee := 6.0) -> void:
	if instance:
		instance._jouer_ici(nom, ou, volume, portee)


func _jouer_ici(nom: String, ou: Vector3, volume: float, portee: float) -> void:
	var s := _son(nom)
	if s == null:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = s
	p.bus = "Bruits"
	p.volume_db = volume
	p.unit_size = portee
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
	var bande: AudioStream = _bandes.get(qui)
	_bandes.erase(qui)
	if bande == null:
		bande = load("res://sons/gens/%s.ogg" % qui) as AudioStream
		if bande == null:
			return false
		_oublier_une_bande()
	_bandes[qui] = bande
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


# --- Choix de la musique et de l'ambiance -------------------------------------------

func _piste_voulue() -> String:
	if _sans_musique:
		return ""
	if principal.get("accueil") != null:
		return "musique_titre"
	var cine := principal.get_node_or_null("Cinematique")
	if cine and not cine.get("fini"):
		return "musique_cinematique"
	if _dedans == "theatre":
		return "musique_theatre"
	if _dedans in SALLES_ANCIENNES:
		return "musique_cinematique"
	if _dedans.begins_with(CHEZ_UN_AMI):
		return _disque if _disque != "" and _dedans == "chez_barnabe" else "musique_amis"
	var histoire := principal.get_node_or_null("Histoire")
	if _dedans.begins_with(CHEZ_LE_ROI):
		# Le poste ou le tourne-disque, s'il y en a un qui tourne ; sinon, le silence d'une maison vide.
		return _disque if _disque != "" else (histoire.squats.chambre.musique() if histoire else "")
	if _dedans == SOUS_LA_VILLE:
		return _air_du_dessous(histoire.dessous) if histoire else ""
	if _dedans != "" and histoire and histoire.get("logis") and histoire.logis.soiree:
		return "musique_amis"      # la partie du jeudi, dans la boutique de jeux
	if histoire and _dedans == "" and histoire.get("pret") and (histoire.survie.guet.poursuite() or not histoire.survie.bagarre.adversaires.is_empty()):
		return "musique_poursuite"
	return "musique_ville_nuit" if int(principal.get("ambiance")) == 2 else "musique_ville_jour"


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


func _fondre(delta: float) -> void:
	var voulue := _piste_voulue()
	if voulue != _piste:
		_piste = voulue
		_musique_active = 1 - _musique_active
		var m := _musiques[_musique_active]
		m.stream = _son(voulue, true) if voulue != "" else null
		m.volume_db = -40.0
		if m.stream:
			m.play()
	# Fondu enchaîné ; la musique se fait plus discrète pendant qu'on parle.
	var parle := _voix.playing or _babil_reste > 0.0 or _parole
	for i in 2:
		var cible := (-6.0 if parle else 0.0) if i == _musique_active else -60.0
		_musiques[i].volume_db = move_toward(_musiques[i].volume_db, cible, delta * 25.0)
		if i != _musique_active and _musiques[i].volume_db <= -59.0:
			_musiques[i].stop()
	var amb := "ambiance_ville" if _dedans == "" else ("ambiance_salle" if _dedans != SOUS_LA_VILLE else ("ambiance_fonds" if _voute == "chambre" else "ambiance_dessous"))
	if amb != _ambiance_nom:
		_ambiance_nom = amb
		_ambiance.stream = _son(amb, true)
		if _ambiance.stream:
			_ambiance.play()
	_ambiance.volume_db = -14.0 if _dedans == "" and int(principal.get("ambiance")) == 2 else (-3.0 if _dedans == SOUS_LA_VILLE else -8.0)
	# L'averse, étouffée quand on l'entend du dedans.
	var averse := -60.0 if not bool(principal.get("pluie")) or _dedans == SOUS_LA_VILLE else (-9.0 if _dedans == "" else -25.0)
	if averse > -60.0 and not _pluie.playing:
		_pluie.stream = _son("ambiance_pluie", true)
		_pluie.play()
	_pluie.volume_db = move_toward(_pluie.volume_db, averse, delta * 40.0)
	if _pluie.playing and _pluie.volume_db <= -60.0:
		_pluie.stop()


func _process(delta: float) -> void:
	if principal == null:
		return
	var interieurs := principal.get_node_or_null("Interieurs")
	var dedans := String(interieurs.get("dedans")) if interieurs else ""
	if dedans != _dedans:
		if dedans != SOUS_LA_VILLE and _dedans != SOUS_LA_VILLE:       # sous la ville, on passe par une plaque : elle a son bruit
			_jouer("porte", -2.0, 1.0)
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
	_fondre(delta)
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
	_pigeon -= delta
	if _pigeon <= 0.0:
		_pigeon = alea.randf_range(14.0, 30.0)
		if _dedans == "" and int(principal.get("ambiance")) != 2 and not bool(principal.get("pluie")):
			_jouer("pigeon_%d" % alea.randi_range(0, 2), -16.0, alea.randf_range(0.9, 1.1))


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


## Pas sur la pierre dehors et dans le château, sur le bois au théâtre et dans les boutiques.
func _pas_du_roi(delta: float) -> void:
	if not joueur is CharacterBody3D or not joueur.visible:
		return
	var j := joueur as CharacterBody3D
	if j.get("passager") or j.get("assis") or j.get("camera_libre"):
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
	var sol := "bois" if _dedans == "theatre" or _dedans.begins_with("commerce") or _dedans in PLANCHERS else "pierre"
	if _dedans == SOUS_LA_VILLE and principal.get_node("Histoire").dessous.dans_l_eau(joueur.global_position):
		sol = "eau"
	_jouer("pas_%s_%d" % [sol, alea.randi_range(0, 3)], -10.0 if allure < 6.0 else -7.0, alea.randf_range(0.92, 1.08))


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
