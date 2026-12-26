extends Node
## Les monuments que l'on visite. Six à Angers, bâtis d'après leurs plans publiés (outils/blender/monuments.py) : la collégiale
## Saint-Martin, l'abbatiale Toussaint, l'église de la Trinité, l'abbatiale du Ronceray, la tour Saint-Aubin et le logis Pincé.
## Cinq au sud, bâtis d'après le relevé de l'IGN, faute de plan publié (outils/blender/monuments_sud.py) : l'église Saint-Aubin,
## le château et l'église Saint-Maurille des Ponts-de-Cé, l'église Saint-Pierre d'Érigné et l'église Saint-Venant de Mûrs.
## Les sources, les cotes, ce qui est vrai, supposé ou inventé : outils/monuments/SOURCES.md.
##
## Le roi les a presque tous connus : à sa première visite il le dit, de sa voix ; aux suivantes il lui revient parfois autre
## chose, et quand il a tout dit il se tait : on n'entend jamais deux fois la même phrase. La chronique compte ce qu'il a vu.
## Les textes sont dans donnees/monuments.json.

const Repliques := preload("res://scripts/repliques.gd")
const Chronique := preload("res://scripts/chronique.gd")
const TEXTES := "res://donnees/monuments.json"

## Les portes, posées sur de vraies façades (carte de l'IGN). « pierre » : des vantaux de chêne sous un arc de tuffeau
## (devantures.gd), comme au château.
const PORTES := [
	{"id": "collegiale", "nom": "Collégiale Saint-Martin", "x": 283.58, "z": 150.78, "nx": -0.723, "nz": -0.691, "pierre": 1},
	{"id": "toussaint", "nom": "Abbatiale Toussaint", "x": -6.03, "z": 137.19, "nx": -0.814, "nz": -0.581, "pierre": 1},
	{"id": "trinite", "nom": "Église de la Trinité", "x": -413.08, "z": -517.75, "nx": -0.724, "nz": -0.689, "pierre": 1},
	{"id": "ronceray", "nom": "Abbatiale du Ronceray", "x": -414.38, "z": -524.88, "nx": -0.756, "nz": -0.655, "pierre": 1},
	{"id": "tour_aubin", "nom": "Tour Saint-Aubin", "x": 184.85, "z": 173.36, "nx": 0.677, "nz": 0.736, "pierre": 1},
	{"id": "pince", "nom": "Logis Pincé", "x": 303.66, "z": -167.92, "nx": 0.762, "nz": -0.648, "pierre": 1},
	# Le sud, des Ponts-de-Cé à Mûrs-Érigné (v54).
	{"id": "aubin_pdc", "nom": "Église Saint-Aubin des Ponts-de-Cé", "x": 2129.34, "z": 4541.25, "nx": -0.988, "nz": 0.157, "pierre": 1},
	{"id": "chateau_pdc", "nom": "Château des Ponts-de-Cé", "x": 2272.86, "z": 5034.7, "nx": -0.962, "nz": 0.272, "pierre": 1},
	{"id": "maurille", "nom": "Église Saint-Maurille", "x": 2395.95, "z": 6065.31, "nx": 0.972, "nz": -0.236, "pierre": 1},
	{"id": "erigne", "nom": "Église Saint-Pierre d'Érigné", "x": 1627.51, "z": 7813.34, "nx": -0.071, "nz": 0.997, "pierre": 1},
	{"id": "venant", "nom": "Église Saint-Venant de Mûrs", "x": 162.5, "z": 8294.61, "nx": 0.289, "nz": 0.957, "pierre": 1},
]
## Une fois sur deux, le roi garde ses réflexions pour lui : on n'aime pas entendre parler à chaque porte.
const BAVARD := 0.5
const DRAPEAU := "monument_"
## Le temps que la porte se referme et que l'œil se fasse à la salle ; puis celui de laisser finir la première phrase.
const ATTENTE := 1.6
const SUITE := 10.0

var histoire: Node3D
var textes := {}
var pret := false
## Chaque entrée a son numéro : un roi qui ressort aussitôt et revient ne s'entend pas parler deux fois.
var _venue := 0


func preparer(p_histoire: Node3D) -> void:
	histoire = p_histoire
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(TEXTES))
	if not (lu is Dictionary):
		push_warning("Visites : donnees/monuments.json manque.")
		return
	textes = (lu as Dictionary)["dits"]
	(histoire.interieurs as Node).connect("entre", _entre)
	pret = true


## Combien de monuments le roi a déjà vus.
func vus() -> int:
	var n := 0
	for p: Dictionary in PORTES:
		if (histoire.drapeaux as Dictionary).has(DRAPEAU + String(p["id"])):
			n += 1
	return n


## Vrai pour l'une de ces salles.
func en_est(id: String) -> bool:
	return PORTES.any(func(p: Dictionary) -> bool: return String(p["id"]) == id)


## Ce que le roi dit en entrant : `premiere` à sa première visite, sinon une réflexion qu'il n'a encore jamais faite (ou rien).
func mot(id: String, premiere: bool, bavard := true) -> String:
	if not en_est(id) or not textes.has(id):
		return ""
	var d: Dictionary = textes[id]
	if premiere:
		return String(d["premiere"])
	return Repliques.tirer("monuments/" + id, d["retour"], true) if bavard else ""


func _entre(id: String) -> void:
	if not en_est(id) or not textes.has(id):
		return
	_venue += 1
	var venue := _venue
	await get_tree().create_timer(ATTENTE).timeout
	# Ressorti aussitôt : ce n'était pas une visite.
	if venue != _venue or String(histoire.interieurs.dedans) != id:
		return
	var drapeaux: Dictionary = histoire.drapeaux
	var premiere := not drapeaux.has(DRAPEAU + id)
	if premiere:
		drapeaux[DRAPEAU + id] = true
		Chronique.noter("monuments")
	var phrase := mot(id, premiere, randf() < BAVARD)
	if phrase != "":
		histoire.annoncer(phrase, 7.5)
	if premiere and vus() == PORTES.size():
		await get_tree().create_timer(SUITE).timeout
		histoire.annoncer(String(textes["tout_vu"]), 9.0)
