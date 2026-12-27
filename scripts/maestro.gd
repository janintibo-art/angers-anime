extends RefCounted
## Le maître de musique : quel air jouer, où, et quand se taire. Les airs viennent d'outils/musique/airs.py, tous dans l'esprit
## de la cinématique. Chacun se joue une fois, du début à la fin ; ensuite la ville a la parole un moment. On ne réentend pas le
## même avant d'avoir fait le tour des autres, même d'un jour à l'autre (user://airs.cfg). Entrer quelque part met l'air de la
## rue de côté : en ressortant, il reprend où il en était.

const DOSSIER := "airs/"
## Les airs de chaque lieu ou de chaque moment, le plus attendu d'abord.
const REPERTOIRES := {
	"jour": ["promenade", "estampie", "toits", "tram", "marche", "retour"],
	"doree": ["doree", "retour", "toits", "promenade"],
	"nuit": ["nuit", "guet", "retour"],
	"pluie": ["pluie", "toits", "tram"],
	"loire": ["loire", "levee", "retour", "estampie"],
	"hauteurs": ["hauteurs", "toits"],
	"piste": ["piste", "marche", "estampie", "promenade", "levee", "toits", "retour", "tram"],
	"cour": ["cour", "ancienne", "veillee"],
	"chapelle": ["chapelle", "ancienne"],
	"orgue": ["accord", "chapelle", "ancienne"],      # la cathédrale, une fois l'orgue accordé (orgue.gd)
	"tenture": ["tenture", "chapelle"],
	"theatre": ["theatre", "branle", "estampie"],
	"comptoir": ["comptoir", "marche", "cabinet"],
	"cabinet": ["cabinet", "comptoir", "toits"],
	"poste": ["guet", "marche"],
	"amis": ["amis", "branle", "veillee"],
	"radio": ["radio", "estampie", "comptoir", "tram", "branle", "marche", "cabinet"],
}
## Comment ils s'appellent, dans les réglages et sur les pochettes de Barnabé.
const TITRES := {
	"promenade": "Promenade du roi", "estampie": "Estampie pour semelles plates", "toits": "Par-dessus les toits", "tram": "Le Tram de dix heures dix", "marche": "Jour de marché",
	"retour": "Rentrer par les quais", "doree": "L'Heure des terrasses", "nuit": "Les Pavés, la nuit", "guet": "La Ronde du guet", "pluie": "Crachin d'Anjou", "loire": "Au fil de la Loire",
	"levee": "À vélo sur la levée", "hauteurs": "Vu d'en haut", "piste": "Sur la piste", "cour": "Basse danse à la cour", "ancienne": "Le Guignolet de Gaspard", "chapelle": "Sous la voûte",
	"tenture": "Cent mètres de tenture", "comptoir": "Un café, un roi", "cabinet": "Le Cabinet des curiosités", "accord": "Trois siècles d'accord", "veillee": "La Veillée", "branle": "Branle du palier", "amis": "La Valse du palier",
	"theatre": "Au théâtre, ce soir", "radio": "Sur les ondes", "poursuite": "Le Guet aux trousses", "rixe": "Rixe en ré mineur", "cinematique": "Six siècles plus tard",
}
## Ceux d'avant, qui ont gardé leur nom : l'air du premier prologue se joue maintenant au château.
const ANCIENS := {"ancienne": "musique_cinematique", "amis": "musique_amis", "theatre": "musique_theatre", "radio": "musique_radio"}
## Ceux-là n'ont pas de fin écrite : ils font tant de tours, puis s'éteignent doucement.
const TOURS := {"ancienne": 2, "theatre": 2, "amis": 1, "radio": 1}
## Dehors, l'air en cours finit toujours sa phrase, même s'il se met à pleuvoir.
const DEHORS := ["jour", "doree", "nuit", "pluie", "loire", "hauteurs", "piste"]
## Le silence entre deux airs, en secondes : le temps d'entendre la ville.
const SILENCES := {"rue": Vector2(34.0, 78.0), "amis": Vector2(6.0, 14.0), "radio": Vector2(1.5, 3.0)}
const SILENCE := Vector2(24.0, 50.0)
## Un air mis de côté attend son tour un moment, puis on l'oublie.
const PATIENCE := 600.0
const MEMOIRE := "user://airs.cfg"
## Le temps qu'il faut pour aller chercher un air sur le disque sans que rien ne saute.
const AVANCE := 5.0

var lieu := ""
var air := ""                 # ce qui se joue, sans son dossier ; rien pendant un silence
var reprise := 0.0            # où le prendre, en secondes
var silence := 4.0            # ce qu'il reste à attendre
var a_venir := ""             # l'air suivant, choisi un peu d'avance
var d_abord := ""             # celui qu'on veut entendre en premier, dehors
var alea := RandomNumberGenerator.new()
var _a_venir_a := 0.0
var _de_cote := {}            # famille -> [air, seconde, quand]
var _passages := {}           # air -> le numéro de son dernier passage
var _temps := 0.0


func _init() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(MEMOIRE) == OK:
		for a in cfg.get_section_keys("passages") if cfg.has_section("passages") else PackedStringArray():
			_passages[a] = int(cfg.get_value("passages", a, 0))


static func famille(ou: String) -> String:
	return "rue" if ou in DEHORS else ou


## Le son qui porte cet air, dans sons/.
static func fichier(nom: String) -> String:
	return "" if nom == "" else ANCIENS.get(nom, DOSSIER + nom)


## Combien de tours il fait avant de s'éteindre ; zéro s'il a sa propre fin.
static func tours(nom: String) -> int:
	return TOURS.get(nom, 0)


## À chaque image : l'air à jouer dans ce lieu (« » : pas d'air d'ici, quelqu'un d'autre s'occupe de la musique).
## `fini` : celui en cours est allé au bout ; `position` : où il en est.
func conduire(ou: String, delta: float, fini := false, position := 0.0) -> String:
	_temps += delta
	if fini and air != "":
		air = ""
		silence = _pause()
	if ou != lieu:
		_changer(ou, position)
	if lieu == "" or air != "":
		return air
	silence -= delta
	if a_venir == "" and silence < AVANCE:
		_prevoir()
	if silence <= 0.0:
		air = a_venir
		reprise = _a_venir_a
		a_venir = ""
		_noter()
	return air


func _pause() -> float:
	var s: Vector2 = SILENCES.get(famille(lieu), SILENCE)
	return alea.randf_range(s.x, s.y)


func _changer(ou: String, position: float) -> void:
	var avant := famille(lieu)
	lieu = ou
	a_venir = ""
	if famille(ou) == avant:
		silence = minf(silence, 9.0)      # le soir tombe, il pleut : l'air de saison ne se fait pas attendre
		return
	if avant != "":
		_de_cote[avant] = [air, position, _temps, silence]
	air = ""
	silence = 1.2
	if ou == "":
		return
	var garde: Array = _de_cote.get(famille(ou), [])
	_de_cote.erase(famille(ou))
	if garde.is_empty() or _temps - float(garde[2]) > PATIENCE:
		silence = 2.5
	elif garde[0] == "":
		silence = maxf(float(garde[3]) - (_temps - float(garde[2])), 2.5)      # la rue se taisait : elle finit de se taire
	else:
		a_venir = garde[0]
		_a_venir_a = maxf(float(garde[1]) - 1.5, 0.0)


## Le moins entendu du répertoire ; à égalité, le premier de la liste.
func _prevoir() -> void:
	_a_venir_a = 0.0
	if d_abord != "" and lieu in DEHORS:
		a_venir = d_abord
		d_abord = ""
		return
	var dernier := ""
	for a in _passages:
		if dernier == "" or _passages[a] > _passages[dernier]:
			dernier = a
	var choix := ""
	for a: String in REPERTOIRES[lieu]:
		if a == dernier and REPERTOIRES[lieu].size() > 1:
			continue
		if choix == "" or int(_passages.get(a, 0)) < int(_passages.get(choix, 0)):
			choix = a
	a_venir = choix


func _noter() -> void:
	var n := 0
	for a in _passages:
		n = maxi(n, _passages[a])
	_passages[air] = n + 1
	var cfg := ConfigFile.new()
	for a in _passages:
		cfg.set_value("passages", a, _passages[a])
	cfg.save(MEMOIRE)


## L'air qui se joue, ou celui qui vient.
func titre() -> String:
	var a := air if air != "" else a_venir
	return "« %s »" % TITRES[a] if a != "" else "La ville"


## Passe tout de suite à l'air suivant de ce lieu, ou au précédent.
func changer(sens: int) -> void:
	var tous: Array = REPERTOIRES.get(lieu, [])
	if tous.is_empty():
		return
	var rang := tous.find(air if air != "" else a_venir)
	air = tous[posmod(rang + sens, tous.size()) if rang >= 0 else (0 if sens > 0 else -1)]
	reprise = 0.0
	a_venir = ""
	_noter()


## Combien de temps la musique va encore se taire : un voisin peut travailler sa flûte.
func calme() -> float:
	return silence if air == "" and lieu != "" else 0.0


## Après le prologue : la ville se présente, puis vient le thème du roi.
func apres_le_prologue() -> void:
	lieu = "jour"
	air = ""
	silence = 9.0
	a_venir = ""
	d_abord = "promenade"
