extends RefCounted
## Niveaux de qualité graphique selon la version :
## Quest 3 = BASSE, Android = MOYENNE, PCVR = HAUTE, PC = ULTRA.
## Sur PC, F2 change le niveau (il est retenu pour la prochaine fois).
## Pour tester : lancer avec `-- --qualite=basse` (basse, moyenne, haute, ultra) et `--option=foule:0`.
##
## Le niveau ne donne que la valeur de départ de chaque option. Le menu « Réglages » (scripts/options.gd) peut les
## changer une à une : un téléphone puissant peut avoir les ombres d'un PC, un PC modeste se passer de la foule.

enum { BASSE, MOYENNE, HAUTE, ULTRA }

const Casque := preload("res://scripts/casque.gd")
const NOMS := ["Basse", "Moyenne", "Haute", "Ultra"]
const FICHIER := "user://qualite.cfg"
## Le même ordinateur joue sur son écran et dans un casque : chacun garde ses réglages.
const FICHIER_DU_CASQUE := "user://qualite_casque.cfg"

## « auto » : le rang choisi par chaque niveau. « chaud » : s'applique tout de suite ; sinon, la ville se rebâtit.
## « effets » : ce que chaque rang met dans reglages().
const OPTIONS := {
	"finesse": {"nom": "Finesse de l'image", "valeurs": ["50 %", "65 %", "80 %", "100 %"], "auto": [3, 3, 3, 3], "chaud": true,
		"effets": [{"echelle": 0.5}, {"echelle": 0.65}, {"echelle": 0.8}, {"echelle": 1.0}]},
	"lissage": {"nom": "Lissage des bords", "valeurs": ["Aucun", "Léger", "Fort", "Très fort"], "auto": [2, 1, 3, 3], "chaud": true,
		"effets": [{"msaa": Viewport.MSAA_DISABLED, "smaa": false}, {"msaa": Viewport.MSAA_2X, "smaa": false},
			{"msaa": Viewport.MSAA_4X, "smaa": false}, {"msaa": Viewport.MSAA_4X, "smaa": true}]},
	"ombres": {"nom": "Ombres", "valeurs": ["Aucune", "Proches", "Moyennes", "Lointaines"], "auto": [0, 1, 2, 3], "chaud": true,
		"effets": [{"ombres": false, "taille_ombres": 1024, "portee_ombres": 140.0}, {"ombres": true, "taille_ombres": 2048, "portee_ombres": 140.0},
			{"ombres": true, "taille_ombres": 4096, "portee_ombres": 260.0}, {"ombres": true, "taille_ombres": 8192, "portee_ombres": 450.0}]},
	"lumiere": {"nom": "Effets de lumière", "valeurs": ["Aucun", "Lueurs", "Tous"], "auto": [0, 0, 1, 2], "chaud": true, "pc": true,
		"effets": [{"lueur": false, "ssao": false, "ssil": false, "brume_volumetrique": false, "flou_lointain": false},
			{"lueur": true, "ssao": false, "ssil": false, "brume_volumetrique": false, "flou_lointain": false},
			{"lueur": true, "ssao": true, "ssil": true, "brume_volumetrique": true, "flou_lointain": true}]},
	"traits": {"nom": "Traits d'encre", "valeurs": ["Aucun", "Fins", "Normaux", "Épais"], "auto": [2, 2, 2, 2], "chaud": true,
		"effets": [{"trait": 0.0}, {"trait": 0.55}, {"trait": 1.0}, {"trait": 1.6}]},
	"facades": {"nom": "Détails des façades", "valeurs": ["Simples", "Soignés", "Riches", "Complets"], "auto": [0, 1, 2, 3],
		"effets": [{"volets": false, "balcons": false, "cheminees": false, "distance_details": 70.0, "matiere": 0.0},
			{"volets": true, "balcons": false, "cheminees": true, "distance_details": 140.0, "profondeur": 45.0},
			{"volets": true, "balcons": true, "cheminees": true, "distance_details": 260.0, "profondeur": 90.0},
			{"volets": true, "balcons": true, "cheminees": true, "distance_details": 450.0, "profondeur": 140.0}]},
	"vue": {"nom": "Distance de vue", "valeurs": ["Courte", "Moyenne", "Longue", "Très longue"], "auto": [0, 1, 2, 3],
		"effets": [{"distance_objets": 110.0, "distance_vie": 90.0, "distance_quartiers": 260.0, "distance_horizon": 1300.0},
			{"distance_objets": 200.0, "distance_vie": 160.0, "distance_quartiers": 400.0, "distance_horizon": 2000.0},
			{"distance_objets": 320.0, "distance_vie": 260.0, "distance_quartiers": 560.0, "distance_horizon": 2400.0},
			{"distance_objets": 600.0, "distance_vie": 450.0, "distance_quartiers": 800.0, "distance_horizon": 2500.0}]},
	"foule": {"nom": "Passants et circulation", "valeurs": ["Dimanche matin", "Jour de semaine", "Samedi", "Jour de fête"], "auto": [0, 1, 2, 3],
		"effets": [{"passants": 18, "voitures": 6, "trams": 2, "bus": 1, "oiseaux": 1}, {"passants": 40, "voitures": 12, "trams": 2, "bus": 1, "oiseaux": 2},
			{"passants": 90, "voitures": 22, "trams": 3, "bus": 2, "oiseaux": 3}, {"passants": 160, "voitures": 36, "trams": 3, "bus": 2, "oiseaux": 4}]},
	"verdure": {"nom": "Herbe et buissons", "valeurs": ["Rares", "Clairs", "Fournis", "Touffus"], "auto": [0, 1, 2, 3],
		"effets": [{"vegetation": 0.25, "herbe": 11.0, "herbe_maille": 1.25}, {"vegetation": 0.5, "herbe": 20.0, "herbe_maille": 0.95},
			{"vegetation": 1.0, "herbe": 28.0, "herbe_maille": 0.8}, {"vegetation": 1.0, "herbe": 38.0, "herbe_maille": 0.7}]},
	"eau": {"nom": "La Maine", "valeurs": ["Peinte", "Reflets et remous"], "auto": [0, 0, 1, 1], "effets": [{"eau": 1}, {"eau": 2}]},
}

## Ce que le niveau décide seul.
const RESTE := [
	{"arbres_detailles": false, "peu_d_arbres": true, "portee_traits": 170.0},
	{"arbres_detailles": false},
	{"roi_hd": true, "lampes": 5},
	{"roi_hd": true, "lampes": 10},
]

## Les choix de confort, qui ne dépendent pas de la machine.
const CONFORT := {
	"reperes": {"nom": "Repères de quête", "defaut": true},
	"noms": {"nom": "Noms des lieux", "defaut": true},
	"cases": {"nom": "Cases de manga", "defaut": true},
	"effets": {"nom": "Vertiges, éclats et secousses", "defaut": true},
}

static var niveau := -1
static var choix := {}           # option -> rang choisi à la main
static var confort := {}         # confort -> vrai ou faux
static var camera := {"distance": 4.5, "epaule": 0}
## Dans le casque. « tourner » : par crans de 30 ou 45 degrés, ou en douceur ; « oeilleres » : aucune, légères, serrées, pendant qu'on
## avance ; « hauteur » : celle des yeux du roi, ou la sienne ; « gestes » : on se bat aussi avec les bras ; « net » : dans le Quest,
## l'écran est confié au casque, qui l'affiche à sa pleine finesse ; « compteur » : les images par seconde, dans un coin.
static var casque := {"tourner": 0, "oeilleres": 1, "hauteur": 0, "gestes": true, "net": true, "compteur": false}
## La force de chaque sorte de son, de 0 à 10 (sons.gd).
static var sons := {"Musique": 10, "Bruits": 10, "Voix": 10}
static var _lu := false


static func actuel() -> int:
	_lire()
	return niveau


static func defaut() -> int:
	if OS.has_feature("android"):
		return BASSE if OS.has_feature("vr") else MOYENNE
	return HAUTE if OS.has_feature("vr") else ULTRA


static func _lire() -> void:
	if _lu:
		return
	_lu = true
	if niveau < 0:
		niveau = defaut()
	var impose := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--qualite="):
			impose = true
			niveau = maxi(NOMS.map(func(n: String) -> String: return n.to_lower()).find(a.trim_prefix("--qualite=").to_lower()), 0)
		elif a.begins_with("--option="):
			var m := a.trim_prefix("--option=").split(":")
			if OPTIONS.has(m[0]):
				choix[m[0]] = clampi(int(m[1]), 0, rangs(m[0]) - 1)
			elif CONFORT.has(m[0]):
				confort[m[0]] = m[1] != "0"
	var cfg := ConfigFile.new()
	if cfg.load(_fichier()) != OK:
		return
	# Ce que dit la ligne de commande passe avant. Les options choisies à la main vont avec le niveau où on les a choisies.
	var note := clampi(int(cfg.get_value("graphisme", "niveau", niveau)), BASSE, ULTRA)
	if not impose:
		niveau = note
	for cle in OPTIONS:
		if note == niveau and cfg.has_section_key("options", cle) and not choix.has(cle):
			choix[cle] = clampi(int(cfg.get_value("options", cle)), 0, rangs(cle) - 1)
	for cle in CONFORT:
		if cfg.has_section_key("confort", cle) and not confort.has(cle):
			confort[cle] = bool(cfg.get_value("confort", cle))
	camera["distance"] = clampf(float(cfg.get_value("camera", "distance", 4.5)), 2.5, 5.5)
	camera["epaule"] = clampi(int(cfg.get_value("camera", "epaule", 0)), -1, 1)
	casque["tourner"] = clampi(int(cfg.get_value("casque", "tourner", 0)), 0, 2)
	casque["oeilleres"] = clampi(int(cfg.get_value("casque", "oeilleres", 1)), 0, 2)
	casque["hauteur"] = clampi(int(cfg.get_value("casque", "hauteur", 0)), 0, 1)
	for cle in ["gestes", "net", "compteur"]:
		casque[cle] = bool(cfg.get_value("casque", cle, casque[cle]))
	for cle in sons:
		sons[cle] = clampi(int(cfg.get_value("sons", cle, 10)), 0, 10)


static func enregistrer() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("graphisme", "niveau", actuel())
	for cle in choix:
		cfg.set_value("options", cle, choix[cle])
	for cle in confort:
		cfg.set_value("confort", cle, confort[cle])
	for cle in camera:
		cfg.set_value("camera", cle, camera[cle])
	for cle in casque:
		cfg.set_value("casque", cle, casque[cle])
	for cle in sons:
		cfg.set_value("sons", cle, sons[cle])
	cfg.save(_fichier())


static func _fichier() -> String:
	return FICHIER_DU_CASQUE if Casque.voulu() else FICHIER


static func changer() -> void:
	prendre_niveau((actuel() + 1) % NOMS.size())


## Un autre niveau : toutes les options graphiques reprennent la valeur qu'il leur donne.
static func prendre_niveau(n: int) -> void:
	_lire()
	niveau = n
	choix.clear()
	enregistrer()


## Nombre de valeurs proposées ici : le lissage « Très fort » n'existe pas sur téléphone.
static func rangs(cle: String) -> int:
	var n: int = OPTIONS[cle]["valeurs"].size()
	return n - 1 if cle == "lissage" and RenderingServer.get_current_rendering_method() == "gl_compatibility" else n


static func rang(cle: String) -> int:
	return mini(int(choix.get(cle, OPTIONS[cle]["auto"][actuel()])), rangs(cle) - 1)


static func choisir(cle: String, r: int) -> void:
	_lire()
	choix[cle] = r
	if r == OPTIONS[cle]["auto"][niveau]:
		choix.erase(cle)
	enregistrer()


## Un choix de confort. Dans le casque, les effets qui font bouger l'image ne se voient jamais par les yeux du roi.
static func option(cle: String) -> bool:
	return choisie(cle) and not (cle == "effets" and Casque.en_ville())


## Ce choix, tel que le joueur l'a fait dans les réglages. Dans le casque, ces effets-là sont coupés tant qu'il ne les demande pas.
static func choisie(cle: String) -> bool:
	_lire()
	return bool(confort.get(cle, CONFORT[cle]["defaut"] and not (cle == "effets" and Casque.actif())))


static func basculer(cle: String) -> void:
	regler_confort(cle, not choisie(cle))


static func regler_confort(cle: String, oui: bool) -> void:
	confort[cle] = oui
	enregistrer()


## Les réglages du moment : ceux du niveau, corrigés par les options choisies à la main.
static func reglages() -> Dictionary:
	var r: Dictionary = RESTE[actuel()].duplicate()
	for cle in OPTIONS:
		r.merge(OPTIONS[cle]["effets"][rang(cle)], true)
	return r


## Ce qui s'applique sans rebâtir la ville (principal.gd, `regler_image`).
static func a_chaud() -> Dictionary:
	var r := {}
	for cle in OPTIONS:
		if OPTIONS[cle].get("chaud", false):
			r.merge(OPTIONS[cle]["effets"][rang(cle)], true)
	return r
