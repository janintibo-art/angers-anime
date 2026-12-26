extends Node
## Ce qu'on entend de la ville. Une carte (donnees/paysage.bin, outils/sons/fabriquer_paysage.py) dit pour chaque carré de vingt
## mètres combien il y a de circulation, de feuillage, d'eau, de monde aux terrasses, de murs et de campagne. Des fonds montent
## et descendent selon l'endroit, l'heure, la pluie et la hauteur ; par-dessus, des bruits isolés, posés du bon côté : un merle
## vient des arbres, une tasse vient de la terrasse. Chacun a son rythme, et jamais deux fois de suite la même prise (sons.gd).

const Paquet := preload("res://scripts/paquet.gd")
const Relief := preload("res://scripts/relief.gd")
const Reseau := preload("res://scripts/reseau.gd")
const Barbotage := preload("res://scripts/barbotage.gd")
const Demeures := preload("res://scripts/demeures.gd")
const CARTE := "res://donnees/paysage.bin"
enum {ROUTE, FEUILLES, EAU, MONDE, MURS, CHAMPS}
const RIEN := -60.0
## Les fonds de la rue, et leur force quand il n'y a que ça.
const FONDS := {"ambiance_ville": -8.0, "ville/lit_rue": 1.0, "ville/lit_feuilles": -1.0, "ville/lit_monde": 2.5, "ville/lit_eau": -4.0, "ville/lit_champs": 0.0, "ville/lit_nuit": -2.0,
	"ville/lit_vent": 0.0, "ambiance_pluie": 2.0}
## Et ceux des salles.
const SALLES := {"ville/salle_pierre": -5.0, "ville/salle_boutique": -6.0, "ville/salle_maison": -6.0, "ville/salle_squat": -3.0, "ambiance_salle": -8.0, "ambiance_dessous": -3.0, "ambiance_fonds": -3.0}
const CHATEAU := ["logis", "chapelle", "apocalypse", "ronde", "cathedrale", "collegiale", "toussaint", "trinite", "ronceray", "tour_aubin", "pince",
	"aubin_pdc", "chateau_pdc", "maurille", "erigne", "venant",
	"eveche", "museum", "esviere", "madeleine", "leonard", "gemmes",
	"belligan", "baumette", "chanze"]
## Pendant un air, les fonds se font plus petits.
const SOUS_LA_MUSIQUE := -3.0
## Combien de bruits isolés à la fois, et le temps qu'on laisse entre deux.
const ENSEMBLE := 4
const ECART := 1.1
## Les bruits isolés : [d'où ils viennent, le jour, l'heure dorée, la nuit, sous la pluie, un tous les tant de secondes, force,
## de tant à tant de mètres, de tant à tant de haut, portée]. Les forces sont calculées pour qu'à sa distance habituelle chacun
## arrive à l'oreille entre -28 et -32 LUFS : juste au-dessus des fonds, sous la musique.
const ECLATS := {
	"pigeon": [MURS, 1.0, 0.8, 0.0, 0.2, 20.0, -11.0, 6, 16, 2, 6, 7.0],
	"merle": [FEUILLES, 0.9, 1.5, 0.0, 0.2, 24.0, 0.0, 12, 32, 4, 9, 9.0],
	"mesange": [FEUILLES, 1.0, 0.6, 0.0, 0.2, 32.0, 1.0, 10, 26, 3, 8, 8.0],
	"moineau": [MURS, 1.0, 0.8, 0.0, 0.3, 30.0, -1.0, 8, 22, 2, 7, 7.0],
	"martinet": [MURS, 0.8, 1.4, 0.0, 0.0, 48.0, 0.0, 18, 42, 14, 24, 13.0],
	"tourterelle": [FEUILLES, 1.0, 0.8, 0.0, 0.3, 58.0, 0.0, 18, 38, 6, 11, 10.0],
	"mouette": [EAU, 1.0, 1.0, 0.0, 0.8, 34.0, 1.0, 15, 45, 8, 18, 12.0],
	"corneille": [CHAMPS, 1.0, 0.9, 0.0, 0.7, 42.0, 3.0, 25, 55, 8, 14, 14.0],
	"chouette": [FEUILLES, 0.0, 0.1, 1.0, 0.4, 66.0, 2.0, 25, 48, 5, 10, 14.0],
	"rossignol": [EAU, 0.0, 0.3, 1.0, 0.0, 44.0, 3.0, 15, 34, 3, 6, 9.0],
	"alouette": [CHAMPS, 1.0, 0.5, 0.0, 0.0, 46.0, -1.0, 20, 42, 20, 34, 16.0],
	"coucou": [CHAMPS, 1.0, 0.4, 0.0, 0.0, 150.0, 2.0, 50, 85, 6, 10, 22.0],
	"coq": [CHAMPS, 1.0, 0.2, 0.0, 0.5, 170.0, 2.0, 50, 85, 1, 3, 22.0],
	"grenouille": [EAU, 0.0, 0.5, 1.0, 1.3, 32.0, 0.0, 15, 34, 0, 1, 10.0],
	"chien": [MURS, 0.7, 0.9, 0.8, 0.4, 120.0, 2.0, 30, 60, 1, 2, 16.0],
	"chat": [MURS, 0.1, 0.4, 1.0, 0.2, 130.0, 1.0, 12, 28, 0, 4, 9.0],
	"velo": [MURS, 1.0, 0.9, 0.3, 0.3, 70.0, -1.0, 10, 24, 1, 1, 8.0],
	"volet": [MURS, 0.8, 1.0, 0.5, 0.9, 95.0, 5.0, 12, 25, 5, 10, 8.0],
	"fenetre": [MURS, 1.0, 0.8, 0.3, 0.2, 90.0, 1.0, 10, 22, 5, 9, 8.0],
	"talons": [MONDE, 0.8, 1.0, 0.9, 0.6, 60.0, 7.0, 8, 18, 0, 0, 7.0],
	"valise": [MONDE, 1.0, 0.7, 0.3, 0.8, 90.0, 2.0, 12, 24, 0, 0, 8.0],
	"balai": [MONDE, 0.7, 0.6, 0.0, 0.0, 80.0, -3.0, 10, 20, 0, 0, 7.0],
	"terrasse": [MONDE, 1.0, 1.2, 0.8, 0.15, 8.0, 4.0, 8, 22, 1, 1, 6.0],
	"chaise": [MONDE, 1.0, 1.0, 0.6, 0.2, 40.0, -1.0, 8, 20, 0, 0, 7.0],
	"mobylette": [ROUTE, 0.8, 1.0, 0.7, 0.5, 110.0, -3.0, 45, 80, 1, 1, 25.0],
	"klaxon_loin": [ROUTE, 1.0, 0.8, 0.3, 1.0, 80.0, 0.0, 40, 80, 1, 1, 25.0],
	"marteau": [MURS, 0.8, 0.1, 0.0, 0.0, 140.0, 3.0, 40, 70, 2, 15, 20.0],
	"a_la_fenetre": [MURS, 0.9, 1.0, 0.2, 0.5, 160.0, -1.0, 14, 26, 5, 8, 9.0],
	"clapot": [EAU, 1.0, 1.0, 1.0, 1.0, 8.0, -2.0, 5, 16, 0, 0, 6.0],
	"poisson": [EAU, 0.6, 1.2, 0.8, 0.6, 46.0, 5.0, 10, 22, 0, 0, 8.0],
	"amarre": [EAU, 1.0, 1.0, 1.0, 1.0, 42.0, 1.0, 8, 20, 0, 0, 7.0],
	"corne": [EAU, 1.0, 0.7, 0.3, 0.8, 420.0, 3.0, 100, 160, 3, 3, 60.0],
	"rafale": [FEUILLES, 1.0, 1.0, 1.0, 1.5, 28.0, -5.0, 8, 20, 5, 9, 9.0],
}
## Au pied des tours et sur les remparts, ils sont chez eux.
const DES_TOURS := {"choucas": [26.0, 1.0, 13.0], "banniere": [38.0, 2.0, 11.0]}
## Ceux-là sont restés dans sons/, avec les bruits de tous les jours.
const DE_LA_MAISON := ["pigeon"]
const TOURS := ["Château d'Angers", "Tour Saint-Aubin", "Cathédrale Saint-Maurice", "Château des Ponts-de-Cé"]
const PRES_D_UNE_TOUR := 150.0
## Les cloches : la première après un moment, puis de loin en loin. Elles viennent du vrai clocher le plus proche.
const CLOCHES := Vector2(260.0, 520.0)
const PORTEE_DES_CLOCHES := 950.0

var sons: Node
var principal: Node3D
var joueur: Node3D
var ici := PackedFloat32Array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0])      # ce qu'il y a autour du roi, adouci
var altitude := 0.0                                               # à combien au-dessus du sol
var alea := RandomNumberGenerator.new()
var _carte := PackedByteArray()
var _x0 := 0.0
var _z0 := 0.0
var _pas := 20.0
var _nx := 0
var _nz := 0
var _lits := {}                      # fond -> son lecteur
var _voulu := {}                     # fond -> la force où il va
var _quand := {}                     # éclat -> ce qu'il reste avant le prochain
var _en_l_air: Array[AudioStreamPlayer3D] = []
var _depuis := 0.0                   # depuis le dernier bruit isolé
var _battue := 0.0
var _coup_d_oeil := 0.0
var _cloche := 70.0
var _heure := -1
var _clochers: Array = []            # [où, laquelle]
var _tours: Array[Vector3] = []
var _vent := 0.6
var _vent_va := 0.6


func preparer(p_sons: Node, p_principal: Node3D, p_joueur: Node3D) -> void:
	sons = p_sons
	principal = p_principal
	joueur = p_joueur
	var p := Paquet.new()
	if p.ouvrir(CARTE):
		_carte = p.octets("carte")
		_x0 = float(p.table["x0"])
		_z0 = float(p.table["z0"])
		_pas = float(p.table["pas"])
		_nx = int(p.table["colonnes"])
		_nz = int(p.table["rangs"])
	for nom: String in ECLATS:
		_quand[nom] = float(ECLATS[nom][5]) * alea.randf_range(0.15, 1.1)
	for nom: String in DES_TOURS:
		_quand[nom] = float(DES_TOURS[nom][0]) * alea.randf_range(0.2, 1.0)
	for r: Array in (principal.get("ville") as Node3D).get_meta("reperes", []):
		var ou := Vector3(float(r[1]), 0, float(r[2]))
		if r[0] in TOURS:
			_tours.append(Relief.au_sol(ou, 22.0))
		if String(r[0]).begins_with("Cathédrale"):
			_clochers.append([Relief.au_sol(ou, 55.0), "cathedrale"])
		elif String(r[0]).begins_with("Église"):
			_clochers.append([Relief.au_sol(ou, 30.0), "ville/cloche_village_%d" % (_clochers.size() % 3)])


# --- La carte -------------------------------------------------------------------------------------------

## Ce qu'il y a à cet endroit, entre 0 et 1.
func lire(piste: int, x: float, z: float) -> float:
	if _carte.is_empty():
		return 0.0
	var u := clampf((x - _x0) / _pas, 0.0, _nx - 1.001)
	var v := clampf((z - _z0) / _pas, 0.0, _nz - 1.001)
	var i := int(u)
	var j := int(v)
	u -= i
	v -= j
	var k := piste * _nx * _nz + j * _nx + i
	return lerpf(lerpf(_carte[k], _carte[k + 1], u), lerpf(_carte[k + _nx], _carte[k + _nx + 1], u), v) / 255.0


# --- Chaque image -----------------------------------------------------------------------------------------

## `dedans` : la salle où se trouve le roi ; `musique` : un air se joue ; `calme` : combien de secondes elle se taira encore ;
## `parole` : quelqu'un parle ; `voute` : ce qui résonne, sous la ville.
func ecouter(delta: float, dedans: String, musique: bool, calme: float, parole: bool, voute: String) -> void:
	_coup_d_oeil -= delta
	if _coup_d_oeil <= 0.0:
		_coup_d_oeil = 0.25
		_regler(dedans, musique, parole, voute)
	for nom: String in _voulu:
		_mener(nom, _voulu[nom], delta)
	_vent = move_toward(_vent, _vent_va, delta * 0.12)
	if is_equal_approx(_vent, _vent_va):
		_vent_va = alea.randf_range(0.35, 1.0)
	_depuis += delta
	_battue += delta
	if _battue > 0.2:
		if dedans == "" and not _a_l_ecran():
			_semer(_battue, calme)
			_sonner(_battue)
		_battue = 0.0


## L'écran-titre ou le prologue : la ville est là, mais personne n'y siffle encore.
func _a_l_ecran() -> bool:
	return principal.get("accueil") != null or principal.get_node_or_null("Cinematique") != null


func _regler(dedans: String, musique: bool, parole: bool, voute: String) -> void:
	var p := joueur.global_position
	var heure := int(principal.get("ambiance"))
	var pluie := bool(principal.get("pluie"))
	if dedans == "" and Relief.dehors(p):
		altitude = maxf(p.y - Relief.hauteur(p.x, p.z), 0.0)
		for k in 6:
			ici[k] = lerpf(ici[k], lire(k, p.x, p.z), 0.35)
	var moins := (SOUS_LA_MUSIQUE if musique else 0.0) + (-3.0 if parole else 0.0)
	for nom: String in FONDS:
		_voulu[nom] = RIEN
	for nom: String in SALLES:
		_voulu[nom] = RIEN
	if dedans != "":
		var salle := fond_de(dedans, voute)
		_voulu[salle] = float(SALLES[salle]) + (moins if salle.begins_with("ville/") else 0.0)
		if pluie and dedans != "dessous":
			_voulu["ambiance_pluie"] = -14.0 + moins
		return
	var a_bord := principal.get_node_or_null("Histoire") != null and principal.get_node("Histoire").get("a_bord") != null
	if a_bord:
		moins -= 7.0
	var haut := smoothstep(7.0, 45.0, altitude)
	var en_bas := 1.0 - 0.6 * haut
	var de_jour := [1.0, 0.8, 0.0][heure] as float
	var parts := {
		"ambiance_ville": 1.0,
		"ville/lit_rue": pow(ici[ROUTE], 1.4) * ([1.0, 0.85, 0.4][heure] as float) * en_bas,
		"ville/lit_feuilles": ici[FEUILLES] * _vent * (1.0 - haut),
		"ville/lit_monde": ici[MONDE] * ([0.85, 1.0, 0.6][heure] as float) * (0.25 if pluie else 1.0) * en_bas,
		"ville/lit_eau": ici[EAU] * ici[EAU] * en_bas,
		"ville/lit_champs": ici[CHAMPS] * de_jour * (0.2 if pluie else 1.0),
		"ville/lit_nuit": (1.0 if heure == 2 else 0.0) * (1.0 - 0.6 * ici[ROUTE]) * (0.3 if pluie else 1.0),
		"ville/lit_vent": haut * lerpf(0.7, 1.0, _vent),
		"ambiance_pluie": 1.0 if pluie else 0.0,
	}
	for nom: String in parts:
		if parts[nom] > 0.03:
			_voulu[nom] = float(FONDS[nom]) + linear_to_db(parts[nom]) + moins


## Le fond d'une salle : la pierre du château, le frigo d'une boutique, l'horloge d'un ami, les courants d'air d'un squat.
static func fond_de(dedans: String, voute := "") -> String:
	if dedans == "dessous":
		return "ambiance_fonds" if voute == "chambre" else "ambiance_dessous"
	if dedans in CHATEAU:
		return "ville/salle_pierre"
	if dedans.begins_with("squat_"):
		return "ville/salle_squat"
	if dedans.begins_with("chez_"):
		return "ville/salle_maison"
	return "ambiance_salle" if dedans == "theatre" else "ville/salle_boutique"


func _mener(nom: String, force: float, delta: float) -> void:
	var l: AudioStreamPlayer = _lits.get(nom)
	if l == null:
		if force <= RIEN + 1.0:
			return
		l = AudioStreamPlayer.new()
		l.bus = "Bruits"
		l.volume_db = -50.0
		l.stream = sons._son(nom, true)
		add_child(l)
		_lits[nom] = l
	if force > RIEN + 1.0 and not l.playing and l.stream:
		l.play(alea.randf() * l.stream.get_length() * 0.9)      # jamais par le même bout
	# En décibels, un son qui part de rien met trop longtemps à s'entendre : il monte vite, puis doucement.
	sons.doser(l, move_toward(l.volume_db, force, delta * (40.0 if l.volume_db < -30.0 else 12.0)))
	if l.playing and l.volume_db <= RIEN + 1.0:
		l.stop()


# --- Les bruits isolés ---------------------------------------------------------------------------------------

func _semer(delta: float, calme: float) -> void:
	_en_l_air = _en_l_air.filter(func(p: Variant) -> bool: return is_instance_valid(p))
	var heure := int(principal.get("ambiance"))
	var pluie := bool(principal.get("pluie"))
	var libre := _en_l_air.size() < ENSEMBLE and _depuis > ECART
	for nom: String in ECLATS:
		var e: Array = ECLATS[nom]
		var part := ici[e[0]] * float(e[1 + heure]) * (float(e[4]) if pluie else 1.0)
		if part < 0.06 or (nom == "a_la_fenetre" and calme < 24.0):
			continue
		_quand[nom] -= delta * part
		if _quand[nom] <= 0.0 and libre:
			_quand[nom] = float(e[5]) * alea.randf_range(0.55, 1.6)
			var ou := _d_ou(e[0], float(e[7]), float(e[8]))
			_lancer(nom, Vector3(ou.x, ou.y + alea.randf_range(float(e[9]), float(e[10])) + (0.0 if altitude < 6.0 else altitude * 0.4), ou.z), float(e[6]), float(e[11]))
			libre = false
	for nom: String in DES_TOURS:
		var tour := _tour_proche()
		if tour == Vector3.INF or heure == 2 and nom == "choucas":
			continue
		_quand[nom] -= delta * (1.0 - tour.distance_to(joueur.global_position) / PRES_D_UNE_TOUR)
		if _quand[nom] <= 0.0 and libre:
			_quand[nom] = float(DES_TOURS[nom][0]) * alea.randf_range(0.55, 1.6)
			var vers := (tour - joueur.global_position).limit_length(34.0)
			_lancer(nom, joueur.global_position + vers + Vector3(alea.randf_range(-9, 9), alea.randf_range(4, 10), alea.randf_range(-9, 9)), float(DES_TOURS[nom][1]), float(DES_TOURS[nom][2]))
			libre = false


func _tour_proche() -> Vector3:
	var mieux := Vector3.INF
	for t in _tours:
		if t.distance_to(joueur.global_position) < minf(PRES_D_UNE_TOUR, mieux.distance_to(joueur.global_position)):
			mieux = t
	return mieux


## Du bon côté : là où il y a le plus d'arbres pour un merle, le plus d'eau pour une mouette.
func _d_ou(piste: int, pres: float, loin: float) -> Vector3:
	var p := joueur.global_position
	var mieux := Vector3.ZERO
	var note := -1.0
	for k in 8:
		var a := alea.randf() * TAU
		var d := alea.randf_range(pres, loin)
		var ou := p + Vector3(cos(a) * d, 0, sin(a) * d)
		var n := lire(piste, ou.x, ou.z) + alea.randf() * 0.25
		if n > note:
			note = n
			mieux = ou
	return Relief.au_sol(mieux)


func _lancer(nom: String, ou: Vector3, force: float, portee: float) -> void:
	var s: AudioStream = sons._son(sons._prise(nom if nom in DE_LA_MAISON else "ville/" + nom))
	if s == null:
		return
	_depuis = 0.0
	var l := AudioStreamPlayer3D.new()
	l.stream = s
	l.bus = "Bruits"
	l.volume_db = force + alea.randf_range(-2.0, 1.0)
	l.pitch_scale = 1.0 if nom == "a_la_fenetre" else alea.randf_range(0.96, 1.04)
	l.unit_size = portee
	l.max_distance = maxf(portee * 12.0, 120.0)
	add_child(l)
	l.global_position = ou
	l.finished.connect(l.queue_free)
	l.play()
	_en_l_air.append(l)


# --- Les cloches ------------------------------------------------------------------------------------------------

## Le clocher le plus proche se fait entendre de loin en loin, et quand la lumière change : volée au jour, angélus à l'heure
## dorée, trois coups graves à la nuit.
func _sonner(delta: float) -> void:
	var heure := int(principal.get("ambiance"))
	if heure != _heure:
		if _heure >= 0:
			_cloche = 3.0
		_heure = heure
	_cloche -= delta
	if _cloche > 0.0:
		return
	_cloche = alea.randf_range(CLOCHES.x, CLOCHES.y)
	var mieux: Array = []
	for c: Array in _clochers:
		if mieux.is_empty() or (c[0] as Vector3).distance_to(joueur.global_position) < (mieux[0] as Vector3).distance_to(joueur.global_position):
			mieux = c
	if mieux.is_empty() or (mieux[0] as Vector3).distance_to(joueur.global_position) > PORTEE_DES_CLOCHES:
		return
	var nom: String = mieux[1]
	var coups := 1
	if nom == "cathedrale":
		nom = ["ville/volee", "ville/angelus", "ville/bourdon"][heure]
		coups = 3 if heure == 2 else 1
	for k in coups:
		if k > 0:
			await get_tree().create_timer(2.9).timeout
			if not is_inside_tree():
				return
		sons._jouer_ici(nom, mieux[0], -3.0, 80.0, 1500.0)


# --- Sous les pieds du roi ------------------------------------------------------------------------------------------

## Sur quoi il marche : pas_<ce nom>_0, 1, 2…
func sol(dedans: String, planchers: Array) -> String:
	if dedans != "":
		return "bois" if dedans == "theatre" or dedans.begins_with("commerce") or dedans.begins_with("chez_") or dedans in planchers else "pierre"
	var p := joueur.global_position
	var j := joueur as CharacterBody3D
	if Barbotage.dans_l_eau(p):
		return "eau"
	if altitude < 0.6 and Demeures.sur_les_planches(p):
		return "bois"
	if altitude > 3.0:
		# Un pan de toit, c'est de l'ardoise ; un pont, un quai, une terrasse, c'est du dur.
		return "ardoise" if j and j.is_on_floor() and j.get_floor_normal().y < 0.985 else ("mouille" if bool(principal.get("pluie")) else "pierre")
	var herbe: Object = principal.get("herbe")
	if altitude < 0.6 and herbe and herbe._sur_herbe(p.x, p.z):
		return "herbe"
	if (ici[FEUILLES] > 0.5 or ici[CHAMPS] > 0.55) and ici[MURS] < 0.75 and not Reseau.sur_la_chaussee(Vector2(p.x, p.z), 1.8):
		return "gravier"
	return "mouille" if bool(principal.get("pluie")) else "pierre"
