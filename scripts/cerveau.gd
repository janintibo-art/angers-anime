extends RefCounted
## Le cerveau d'une personne d'Angers. Chacun a le sien : ce qu'il pense du roi, ce qu'il sait de lui et par qui, ce que le
## roi lui a répondu, offert ou fait, et tout ce qu'il a déjà dit, pour ne jamais se répéter.
## Un cerveau ne voit rien et ne parle à personne : La Rumeur (rumeur.gd) lui apporte les nouvelles, la conversation
## (causerie.gd) y puise. Ce que chacun peut dire vient de donnees/gens.json, écrit par outils/gens/compiler.py.
##
## Les heures sont celles du règne (chronique.gd), en secondes : le temps ne passe que quand on joue.

const Chronique := preload("res://scripts/chronique.gd")
const Repliques := preload("res://scripts/repliques.gd")
const FICHES := "res://donnees/gens.json"
enum {FACHE, MEFIANT, INCONNU, CONNAISSANCE, COPAIN, AMI, FRERE}
## À partir de quel lien commence chaque degré, après le premier.
const SEUILS := [-25.0, -5.0, 10.0, 28.0, 50.0, 80.0]
## Comment on le dit, pour une femme puis pour un homme.
const MOTS := [["Fâchée avec vous", "Fâché avec vous"], ["Se méfie de vous", "Se méfie de vous"], ["Vous connaît à peine", "Vous connaît à peine"], ["Une connaissance", "Une connaissance"],
	["Une copine", "Un copain"], ["Une amie", "Un ami"], ["Une amie, à la vie, à la mort", "Un ami, à la vie, à la mort"]]
const JAMAIS := -99999.0

static var _fiches := {}

var id := ""
var fiche := {}
## Tout ce que cette personne sait dire, rangé par occasion (rubrique « dit » de sa fiche).
var dit := {}
## De -100 (il ne vous parle plus) à 100 (il cacherait vos fautes au Guet).
var lien := 0.0
var rencontres := 0
var vue := JAMAIS            # heure de la dernière conversation
var reponses := {}           # « question », « question2 » -> ce que le roi a répondu
var sait := {}               # nouvelle -> [qui la lui a apprise ("" : vue de ses yeux, "*" : la rue), heure, bouches, déjà commentée]
var recus := {}              # article offert -> heure
var notes := {}              # ce dont il se souvient d'autre, avec l'heure (tort, secret confié, service rendu…)
var _dites := {}


static func fiches() -> Dictionary:
	if _fiches.is_empty() and FileAccess.file_exists(FICHES):
		var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(FICHES))
		if lu is Dictionary:
			_fiches = lu["gens"]
	return _fiches


static func heure() -> float:
	return Chronique.valeur("duree")


func _init(p_id: String) -> void:
	id = p_id
	fiche = (fiches()[id] as Dictionary).duplicate()
	fiche["liens"] = (fiche["liens"] as Dictionary).duplicate(true)       # ils peuvent changer (rumeur.gd, renouer)
	dit = fiche["dit"]


func nom() -> String:
	return fiche["nom"]


func femme() -> bool:
	return fiche["genre"] == "F"


## Bavard, rancune, coeur, mefiance, humour : de 0 à 10.
func caractere(quoi: String) -> float:
	return float((fiche["traits"] as Dictionary).get(quoi, 5))


# --- Ce qu'il pense du roi -----------------------------------------------------------------------

func degre() -> int:
	var d := 0
	for s in SEUILS:
		if lien >= s:
			d += 1
	return d


func en_un_mot() -> String:
	return MOTS[degre()][0 if femme() else 1]


## Le lien se resserre ou se défait, à sa façon à lui : un rancunier encaisse mal, un grand cœur s'attache vite.
func aimer(combien: float) -> void:
	lien = clampf(lien + combien * (0.6 + 0.09 * caractere("rancune") if combien < 0.0 else 0.75 + 0.05 * caractere("coeur")), -100.0, 100.0)


# --- Ce qu'il a déjà dit -------------------------------------------------------------------------

func deja_dit(texte: String) -> bool:
	return _dites.has(Repliques.marque(texte))


func retenir(texte: String) -> void:
	_dites[Repliques.marque(texte)] = true


## Des bulles qui se suivent : encore jamais dites ?
func inedit(bulles: Variant) -> bool:
	return bulles is Array and not (bulles as Array).is_empty() and not deja_dit(bulles[0])


## Une des variantes d'un bonjour ou d'un au revoir, prise parmi celles qui n'ont pas servi ; vide s'il n'y en a plus.
func variante(cle: String) -> String:
	var l := (dit.get(cle, []) as Array).filter(func(t: String) -> bool: return not deja_dit(t))
	return "" if l.is_empty() else String(l.pick_random())


# --- Ce qu'il sait ---------------------------------------------------------------------------------

func apprendre(nouvelle: String, de: String, bouches: int) -> void:
	sait[nouvelle] = [de, heure(), bouches, false]


## Ce qu'il aurait à dire d'une nouvelle. Après trois bouches, elle a pris du volume.
func commentaire(nouvelle: String) -> Array:
	if not sait.has(nouvelle) or sait[nouvelle][3]:
		return []
	var enfle: Array = (dit["exagere"] as Dictionary).get(nouvelle, [])
	if int(sait[nouvelle][2]) >= 3 and inedit(enfle):
		return enfle
	var simple: Array = (dit["faits"] as Dictionary).get(nouvelle, [])
	return simple if inedit(simple) else []


func depuis(note: String) -> float:
	return heure() - float(notes[note]) if notes.has(note) else INF


func noter(note: String) -> void:
	notes[note] = snappedf(heure(), 0.1)


# --- Sauvegarde ------------------------------------------------------------------------------------

## Rien à garder de quelqu'un qui n'a jamais entendu parler du roi.
func vierge() -> bool:
	return rencontres == 0 and sait.is_empty() and notes.is_empty() and is_zero_approx(lien)


func etat() -> Dictionary:
	var s := {}
	for n in sait:
		s[n] = [sait[n][0], int(sait[n][1]), sait[n][2], 1 if sait[n][3] else 0]
	return {"lien": snappedf(lien, 0.1), "fois": rencontres, "vue": int(vue), "reponses": reponses, "sait": s, "recus": recus, "notes": notes, "dites": "".join(_dites.keys())}


func charger(e: Dictionary) -> void:
	lien = float(e.get("lien", 0.0))
	rencontres = int(e.get("fois", 0))
	vue = float(e.get("vue", JAMAIS))
	reponses = e.get("reponses", {})
	recus = e.get("recus", {})
	notes = e.get("notes", {})
	sait = {}
	for n in e.get("sait", {}):
		var v: Array = e["sait"][n]
		sait[n] = [String(v[0]), float(v[1]), int(v[2]), int(v[3]) == 1]
	_dites = {}
	var marques := String(e.get("dites", ""))
	for k in range(0, marques.length() - 4, 5):
		_dites[marques.substr(k, 5)] = true
