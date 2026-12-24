extends Node3D
## Le dessous d'Angers : trois kilomètres de galeries sous les vraies rues, quatorze regards pour y descendre et en remonter,
## dix-sept lieux qu'on ne voit pas d'en haut. Le roi soulève une plaque marquée d'une couronne à la craie, prend sa lanterne,
## et marche d'un seul tenant du château à la gare, ou jusqu'à la Doutre en passant sous la Maine. Une draisine mène plus loin,
## au fond des ardoisières.
##
## Ici : les plaques dans la ville, descendre, remonter, savoir où l'on est et de quoi l'on peut se servir. Les murs :
## morceaux.gd. La lanterne : lanterne.gd. Les gens et ce qui leur arrive : royaume.gd et fonds.gd. Les textes : outils/dessous/.

const Morceaux := preload("res://scripts/morceaux.gd")
const Lanterne := preload("res://scripts/lanterne.gd")
const Royaume := preload("res://scripts/royaume.gd")
const Fonds := preload("res://scripts/fonds.gd")
const Recit := preload("res://scripts/recit.gd")
const Tampons := preload("res://scripts/tampons.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Relief := preload("res://scripts/relief.gd")
const Sons := preload("res://scripts/sons.gd")
const Chronique := preload("res://scripts/chronique.gd")
const PLAN := "res://donnees/dessous_plan.json"
const TEXTES := "res://donnees/dessous.json"
## Le nom de cette « pièce » pour tout ce qui demande si le roi est dedans (interieurs.gd).
const ID := "dessous"
## La plaque de Régine, près de la statue : celle-là est ouverte depuis le début.
const PREMIERE := "roi"
const ALTITUDE := Morceaux.ALTITUDE
## On pose un morceau avant qu'il ne se voie, on le range quand il est loin derrière.
const PRES := 58.0
const LOIN := 84.0
const PORTEE := 1.7
const PORTEE_ECHELLE := 1.35
## Les gens passent avant les choses, sauf celle que le roi a sous le nez.
const SOUS_LE_NEZ := 0.7
## Le plan se dessine par tranches de galerie de cette longueur.
const TRANCHE := 8.0
## La demi-largeur de la rigole, là où il y en a une (outils/dessous/reseau.py, SORTES).
const RIGOLES := {"collecteur": 0.52, "mousse": 0.45}
## La pénombre : sa couleur, et à quelle vitesse on s'y perd ; dans la grande chambre, on doit voir le fond.
const PENOMBRE := Vector4(0.05, 0.10, 0.13, 0.022)
const AU_LARGE := {"chambre": 0.006, "g_fond": 0.013, "g_vieux": 0.013}
## Au bout de combien de secondes de chute on le rattrape : du haut de la corniche au lac, il en faut trois.
const RATTRAPE := 2.6
const RATTRAPE_AU_LARGE := 4.8
## Ce que l'air renvoie de lumière sur un visage, loin de toute lampe.
const FOND := Color(0.62, 0.70, 0.82)
const FORCE_DU_FOND := 0.30
## Ce qui s'y ajoute sur les gens de la grande chambre, une fois la voûte ouverte et en plein midi.
const AU_SOLEIL := 0.34

static var _plan := {}
static var _textes := {}
static var _lignes := {}      # galerie -> [points, longueurs cumulées, coin bas, coin haut]

var principal: Node3D
var histoire: Node3D
var joueur: CharacterBody3D
var interieurs: Node3D
var morceaux: Morceaux
var lanterne: Lanterne
var royaume: Royaume
var fonds: Fonds
var tampons: Tampons
## Sauvegardé. Les plaques qui s'ouvrent aussi d'en haut ; les tranches de galerie où l'on est passé ; les lieux vus ; ce
## qu'on a déjà fait, et combien de fois.
var ouvertes := {PREMIERE: true}
var chemins := {}
var vus := {}
var notes := {}
## Où est le roi : {"sorte": « regard », « salle » ou « galerie », "nom", "s" (mètres depuis le début de la galerie)}.
var place := {}
var _quoi := []               # ce qu'il a sous la main : [sorte, nom, place]
var _dans := 0.0
var _affaire := false
var _sur := Vector3.ZERO      # le dernier endroit où il avait les pieds sur le sol
var _tombe := 0.0
var _fond_avant := 0
var _brume := PENOMBRE.w


static func plan() -> Dictionary:
	if _plan.is_empty():
		_plan = JSON.parse_string(FileAccess.get_file_as_string(PLAN))
	return _plan


static func textes() -> Dictionary:
	if _textes.is_empty():
		_textes = JSON.parse_string(FileAccess.get_file_as_string(TEXTES))
	return _textes


static func communs(cle: String) -> Array:
	return textes()["communs"].get(cle, [])


## Le chemin d'une galerie : [points dans le monde, distance de chacun au départ, coin bas, coin haut].
static func ligne(nom: String) -> Array:
	if not _lignes.has(nom):
		var p := PackedVector3Array()
		var s := PackedFloat32Array()
		var bas := Vector3.INF
		var haut := -Vector3.INF
		for q: Array in plan()["galeries"][nom]["points"]:
			var v := Vector3(q[0], float(q[1]) + ALTITUDE, q[2])
			s.append(0.0 if p.is_empty() else s[-1] + p[-1].distance_to(v))
			p.append(v)
			bas = bas.min(v)
			haut = haut.max(v)
		_lignes[nom] = [p, s, bas, haut]
	return _lignes[nom]


static func longueur(nom: String) -> float:
	return (ligne(nom)[1] as PackedFloat32Array)[-1]


## Le point d'une galerie à `s` mètres de son départ, et la direction qu'elle prend là.
static func au_long(nom: String, s: float) -> Array:
	var l := ligne(nom)
	var p: PackedVector3Array = l[0]
	var c: PackedFloat32Array = l[1]
	var k := clampi(c.bsearch(s) - 1, 0, p.size() - 2)
	return [p[k].lerp(p[k + 1], clampf((s - c[k]) / maxf(c[k + 1] - c[k], 0.001), 0.0, 1.0)), (p[k + 1] - p[k]).normalized()]


## Le repère d'une salle : x vers le fond, y en haut, z à droite, l'entrée à l'origine.
static func repere_de(salle: String) -> Transform3D:
	var s: Dictionary = plan()["salles"][salle]
	var a := Vector2(s["axe"][0], s["axe"][1]).normalized()
	return Transform3D(Basis(Vector3(a.x, 0, a.y), Vector3.UP, Vector3(-a.y, 0, a.x)), Morceaux.origine("s_" + salle))


## La galerie la plus proche d'un point : [nom, distance, mètres depuis son départ].
static func galerie_proche(ou: Vector3, a_moins_de := 6.0) -> Array:
	var mieux := ["", a_moins_de, 0.0]
	for nom: String in plan()["galeries"]:
		var l := ligne(nom)
		var d: float = mieux[1]
		if ou.x < l[2].x - d or ou.x > l[3].x + d or ou.z < l[2].z - d or ou.z > l[3].z + d or ou.y < l[2].y - 6.0 or ou.y > l[3].y + 6.0:
			continue
		var p: PackedVector3Array = l[0]
		for k in p.size() - 1:
			var q := Geometry3D.get_closest_point_to_segment(ou, p[k], p[k + 1])
			var loin := Vector2(ou.x - q.x, ou.z - q.z).length() + maxf(absf(ou.y - q.y) - 3.5, 0.0) * 4.0
			if loin < mieux[1]:
				mieux = [nom, loin, float(l[1][k]) + p[k].distance_to(q)]
	return mieux


## Le roi marche-t-il dans la rigole ?
func dans_l_eau(ou: Vector3) -> bool:
	if place.get("sorte", "") != "galerie":
		return false
	return galerie_proche(ou)[1] < float(RIGOLES.get(plan()["galeries"][place["nom"]]["sorte"], 0.0))


## Regard, salle ou galerie : où tombe ce point du monde ; vide s'il est dans la terre.
static func situer(ou: Vector3) -> Dictionary:
	for n: String in plan()["regards"]:
		var r: Dictionary = plan()["regards"][n]
		var y := ou.y - ALTITUDE - float(r["y"])
		if y > -3.0 and y < 7.5 and Vector2(ou.x - float(r["x"]), ou.z - float(r["z"])).length() < float(r["rayon"]) + 0.2:
			return {"sorte": "regard", "nom": n, "s": 0.0}
	for n: String in plan()["salles"]:
		if Morceaux.distance("s_" + n, ou) > 0.6:
			continue
		var contour := PackedVector2Array()
		for q: Array in plan()["salles"][n]["contour"]:
			contour.append(Vector2(q[0], q[1]))
		if Geometry2D.is_point_in_polygon(Vector2(ou.x, ou.z), contour):
			# Les parois de la grande chambre penchent : au ras de l'eau, une galerie commence déjà dessous.
			var sous := galerie_proche(ou, 2.6) if plan()["salles"][n].has("toile") else [""]
			if sous[0] == "" or sous[2] < 1.0 or sous[2] > longueur(sous[0]) - 1.0:
				return {"sorte": "salle", "nom": n, "s": 0.0}
	var g := galerie_proche(ou)
	return {} if g[0] == "" else {"sorte": "galerie", "nom": g[0], "s": g[2]}


# --- Mise en place --------------------------------------------------------------------------------------------------------

func preparer(p_histoire: Node3D) -> void:
	histoire = p_histoire
	principal = histoire.principal
	joueur = histoire.joueur
	interieurs = histoire.interieurs
	morceaux = Morceaux.new()
	morceaux.name = "Morceaux"
	morceaux.visible = false
	add_child(morceaux)
	lanterne = Lanterne.new()
	lanterne.name = "Lanterne"
	add_child(lanterne)
	lanterne.preparer(self)
	tampons = Tampons.new()
	tampons.name = "Tampons"
	add_child(tampons)
	tampons.preparer(self)
	royaume = Royaume.new()
	royaume.name = "Royaume"
	add_child(royaume)
	royaume.preparer(self)
	fonds = Fonds.new()
	fonds.name = "Fonds"
	add_child(fonds)
	fonds.preparer(self)
	fonds.charger({})


## L'histoire à qui appartient l'endroit où il se trouve.
func recit() -> Recit:
	return fonds if dedans() and String(place.get("nom", "")) in Fonds.LIEUX else royaume


func etat() -> Dictionary:
	# Quitté sous terre, un règne reprend en haut, à côté de la plaque la plus proche : elle reste ouverte.
	var l := ouvertes.duplicate()
	if dedans():
		l[regard_proche(joueur.global_position)] = true
	return {"ouvertes": l.keys(), "chemins": chemins, "vus": vus.keys(), "notes": notes, "royaume": royaume.etat(), "fonds": fonds.etat()}


func charger(e: Dictionary) -> void:
	ouvertes = {PREMIERE: true}
	for n in e.get("ouvertes", []):
		if plan()["regards"].has(n):
			ouvertes[n] = true
	chemins = {}
	for g in e.get("chemins", {}):
		if plan()["galeries"].has(g):
			chemins[g] = String(e["chemins"][g])
	vus = {}
	for n in e.get("vus", []):
		vus[n] = true
	notes = {}
	for cle in e.get("notes", {}):
		notes[cle] = int(e["notes"][cle])
	royaume.charger(e.get("royaume", {}))
	fonds.charger(e.get("fonds", {}))
	tampons.montrer()


func dedans() -> bool:
	return String(interieurs.get("dedans")) == ID


## Une scène, une descente en baignoire, un passage par l'échelle : rien d'autre ne répond.
func occupe() -> bool:
	return _affaire or royaume.occupe() or fonds.occupe()


## Le roi n'est plus à lui : le fil d'or se range (guide.gd).
func pris() -> bool:
	return _affaire or royaume.pris() or fonds.pris()


## L'écran est pris, mais le narrateur a la parole.
func raconte() -> bool:
	return royaume.raconte() or fonds.raconte()


# --- Descendre, remonter -----------------------------------------------------------------------------------------------------

## Le pied de l'échelle d'un regard, dans le monde.
func pied(id: String) -> Vector3:
	var e: Array = Morceaux.fiches()["r_" + id]["echelle"]
	return Morceaux.origine("r_" + id) + Vector3(e[0], e[1], e[2])


## La touche E sur une plaque.
func soulever(id: String) -> bool:
	if occupe() or interieurs.occupe or interieurs.desactive:
		return false
	if id == "regine":
		return royaume.parler(id)
	if id == PREMIERE and royaume.etape == "inconnu" and royaume.parler("regine"):
		return true                       # on ne passe pas devant Régine sans lui parler
	if not ouvertes.has(id):
		joueur.call("geste", "fouiller", 1.2)
		Sons.jouer("plaque_coincee", -4.0)
		histoire.annoncer(Repliques.tirer("dessous/coincee", communs("coincee")), 5.0)
		return true
	_passer(id, true)
	return true


func _passer(id: String, descendre: bool) -> void:
	_affaire = true
	interieurs.occupe = true
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	Sons.jouer("plaque", -3.0)
	if not descendre and not ouvertes.has(id):
		var premier := Repliques.d_abord("dessous/ouvrir", communs("ouvrir"))
		await interieurs._fondu(1.0, premier)
		remonter_direct(id)
		await get_tree().create_timer(0.5 + 0.028 * premier.length()).timeout
	else:
		var mot := Repliques.d_abord("dessous/" + ("descendre" if descendre else "remonter"), communs("descendre" if descendre else "remonter"))
		await interieurs._fondu(1.0, mot)
		if descendre:
			entrer(id)
		else:
			remonter_direct(id)
		await get_tree().create_timer(0.3 + 0.022 * mot.length()).timeout
	joueur.set("bloque", false)
	await interieurs._fondu(0.0, "")
	interieurs.occupe = false
	_affaire = false
	histoire.sauvegarder()


## Bascule tout de suite dans un regard (sous le voile noir) : la ville se cache, les galeries d'alentour sont là.
func entrer(id: String) -> void:
	var r: Dictionary = plan()["regards"][id]
	var bas := pied(id)
	var centre := Vector3(r["x"], bas.y, r["z"])
	# Il se tient entre l'échelle et le milieu, et regarde la plus large des galeries.
	var vers := _vue_du_regard(id)
	arriver_a(bas + (centre - bas).normalized() * 0.2 + vers * 0.75, vers)
	ouvertes[id] = true
	Chronique.noter("descentes")


func _vue_du_regard(id: String) -> Vector3:
	var l: Array = plan()["regards"][id]["portes"]
	var a := deg_to_rad(float(l[0][0])) if not l.is_empty() else 0.0
	return Vector3(cos(a), 0, sin(a))


## Pose le roi n'importe où dans le dessous.
func arriver_a(ou: Vector3, vers: Vector3) -> void:
	if not dedans():
		interieurs._montrer_ville(false)
		for cle in interieurs.pieces:
			(interieurs.pieces[cle] as Node3D).visible = false
		interieurs.pieces[ID] = morceaux
		interieurs.dedans = ID
		morceaux.visible = true
		_faire_noir()
		lanterne.prendre()
		interieurs.entre.emit(ID)
	morceaux.poser(morceaux.autour(ou, 24.0))
	joueur.velocity = Vector3.ZERO
	joueur.global_position = ou + Vector3(0, 0.05, 0)
	interieurs._regarder(vers)
	_sur = joueur.global_position
	_tombe = 0.0
	_quoi = []                            # ce qu'il avait sous la main est resté là-bas
	_situer()


## Plus de ciel : la pénombre d'un bout à l'autre.
func _faire_noir() -> void:
	_fond_avant = principal.env.background_mode
	principal.env.background_mode = Environment.BG_COLOR
	principal.env.background_color = Color(PENOMBRE.x, PENOMBRE.y, PENOMBRE.z) * 0.55
	eclairer()


## Le périscope : le temps d'un regard, c'est la ville que l'on voit, et plus les murs. `ou` : autour de quoi elle s'anime.
func voir_dehors(oui: bool, ou := Vector3.ZERO) -> void:
	morceaux.visible = not oui
	interieurs._montrer_ville(oui)
	if oui:
		principal.env.background_mode = _fond_avant
		principal.get_node("Vie").repeupler(ou)
	else:
		_faire_noir()


func remonter_direct(id: String) -> void:
	ouvertes[id] = true
	lanterne.ranger()
	royaume.partir()
	fonds.partir()
	morceaux.vider()
	morceaux.visible = false
	interieurs.pieces.erase(ID)
	interieurs.dedans = ""
	place = {}
	_quoi = []
	principal.env.background_mode = _fond_avant
	joueur.set("plafond", INF)
	joueur.set("a_l_etroit", false)
	interieurs._montrer_ville(true)
	tampons.montrer()
	joueur.velocity = Vector3.ZERO
	joueur.global_position = tampons.a_cote(id)
	principal.arriver()
	interieurs._regarder(Vector3(cos(0.7), 0, sin(0.7)))
	interieurs.sorti.emit(ID)


## Où reprendre un règne quitté sous terre (histoire.gd, sauvegarder).
func au_dessus() -> Vector3:
	return tampons.a_cote(regard_proche(joueur.global_position))


## Un essai, un plantage évité, la touche d'un lieu : le roi quitte le dessous par le regard le plus proche.
func sortir_direct() -> void:
	remonter_direct(regard_proche(joueur.global_position))


func regard_proche(ou: Vector3) -> String:
	if Fonds.au_loin(ou):
		return PREMIERE                   # au bout de la ligne, le seul chemin du jour, c'est la draisine
	var mieux := ""
	var d := INF
	for n: String in plan()["regards"]:
		var r: Dictionary = plan()["regards"][n]
		var e := Vector2(ou.x - float(r["x"]), ou.z - float(r["z"])).length()
		if e < d:
			d = e
			mieux = n
	return mieux


## Le peu de lumière qui traîne, et le jour qui tombe des grilles selon l'heure de la ville.
func eclairer() -> void:
	var env: Environment = principal.env
	env.ambient_light_color = FOND
	env.ambient_light_energy = FORCE_DU_FOND
	RenderingServer.global_shader_parameter_set("penombre", Vector4(PENOMBRE.x, PENOMBRE.y, PENOMBRE.z, _brume))
	if fonds.grand_jour:
		RenderingServer.global_shader_parameter_set("nuit", 0.0)
	morceaux.regler_le_jour(Vector3.ONE if fonds.grand_jour else interieurs.JOUR[clampi(int(principal.ambiance), 0, 2)] * (interieurs.PLUVIEUX if bool(principal.pluie) else Vector3.ONE))


# --- À chaque instant -------------------------------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if histoire == null or not histoire.pret:
		return
	if not dedans():
		tampons.suivre(delta)
		return
	var ici := joueur.global_position
	morceaux.suivre(ici, PRES, LOIN)
	var brume: float = AU_LARGE.get(place.get("nom", ""), PENOMBRE.w)
	if _brume != brume:
		_brume = move_toward(_brume, brume, delta * 0.012)
		RenderingServer.global_shader_parameter_set("penombre", Vector4(PENOMBRE.x, PENOMBRE.y, PENOMBRE.z, _brume))
	var clair := FORCE_DU_FOND + (AU_SOLEIL * fonds.soleil() if place.get("nom", "") == "chambre" else 0.0)
	principal.env.ambient_light_energy = move_toward(principal.env.ambient_light_energy, clair, delta * 0.25)
	_dans -= delta
	if _dans > 0.0:
		return
	_dans = 0.15
	_situer()
	morceaux.eclairer(ici)
	_quoi = _sous_la_main(ici) if not occupe() and not joueur.get("assis") else []
	recit().regarder(place)


func _physics_process(delta: float) -> void:
	if not dedans() or occupe() or joueur.get("assis"):
		return
	# Un filet : il ne tombe pas sous la ville. S'il chute trop longtemps, il se retrouve là où il avait pied.
	if joueur.is_on_floor():
		_tombe = 0.0
		if Engine.get_physics_frames() % 30 == 0:
			_sur = joueur.global_position
	else:
		_tombe += delta
		if _tombe > (RATTRAPE_AU_LARGE if place.get("nom", "") == "chambre" else RATTRAPE):
			_tombe = 0.0
			joueur.velocity = Vector3.ZERO
			joueur.global_position = _sur + Vector3(0, 0.1, 0)


func _situer() -> void:
	var p := situer(joueur.global_position)
	if p.is_empty():
		return
	var avant := place
	var ancien := recit()
	place = p
	# Dans une galerie basse, la caméra reste sous la voûte ; dans une salle ou un regard, elle prend de la hauteur.
	joueur.set("a_l_etroit", p["sorte"] == "galerie")
	joueur.set("plafond", 2.42 if p["sorte"] == "galerie" else (float(textes()["lieux"].get(p["nom"], {}).get("plafond", INF)) if p["sorte"] == "salle" else INF))
	if p["sorte"] == "galerie":
		var n := maxi(ceili(longueur(p["nom"]) / TRANCHE), 1)
		var fait := String(chemins.get(p["nom"], "")).rpad(n, "0").substr(0, n)
		var k := clampi(int(p["s"] / TRANCHE), 0, n - 1)
		if fait[k] == "0":
			fait[k] = "1"
			chemins[p["nom"]] = fait
	elif not vus.has(p["nom"]) and not occupe():
		vus[p["nom"]] = true
		recit().decouvrir(p)
	if avant.get("nom", "") != p["nom"]:
		if p["sorte"] != "galerie":
			_entrevoir(p["nom"])
		if recit() != ancien:
			ancien.partir()
		recit().changer_de_lieu(p)


## D'un regard ou d'une salle, on voit le début de chaque galerie qui en part.
func _entrevoir(nom: String) -> void:
	for g: String in plan()["galeries"]:
		var f: Dictionary = plan()["galeries"][g]
		if f["de"] == nom or f["vers"] == nom:
			var n := maxi(ceili(longueur(g) / TRANCHE), 1)
			var fait := String(chemins.get(g, "")).rpad(n, "0").substr(0, n)
			fait[0 if f["de"] == nom else n - 1] = "1"
			chemins[g] = fait


## Combien de galeries on connaît, de 0 à 1.
func part_du_plan() -> float:
	var fait := 0
	var tout := 0
	for g: String in plan()["galeries"]:
		tout += maxi(ceili(longueur(g) / TRANCHE), 1)
		fait += String(chemins.get(g, "")).count("1")
	return float(fait) / tout


## Où se tient le roi, en toutes lettres.
func nom_du_lieu() -> String:
	if place.is_empty():
		return "Sous la ville"
	match String(place["sorte"]):
		"regard": return String(plan()["regards"][place["nom"]]["nom"])
		"salle": return String(textes()["lieux"][place["nom"]]["nom"])
	var rue := String(plan()["galeries"][place["nom"]]["rue"])
	return rue if rue.begins_with("Sous ") or rue.begins_with("Ligne ") else "Dessous, " + rue


# --- Ce qu'il a sous la main --------------------------------------------------------------------------------------------------------

func _sous_la_main(ici: Vector3) -> Array:
	var quelquun: Array = recit().proche(ici)
	if place.is_empty() or place["sorte"] == "galerie":
		return quelquun
	var nom := ("r_" if place["sorte"] == "regard" else "s_") + String(place["nom"])
	var mieux := []
	var d := PORTEE
	if place["sorte"] == "regard":
		var bas := pied(place["nom"])
		var e := Vector2(bas.x - ici.x, bas.z - ici.z).length()
		if e < PORTEE_ECHELLE:
			d = e
			mieux = ["echelle", place["nom"], bas]
	var o := Morceaux.origine(nom)
	var points: Dictionary = Morceaux.fiches()[nom].get("points", {})
	var ecrits: Dictionary = textes()["lieux"].get(place["nom"], {}).get("points", {})
	for cle: String in points:
		if not ecrits.has(cle) or not recit().permis(place["nom"], cle):
			continue
		var p: Array = points[cle]
		var q := o + Vector3(p[0], p[1], p[2])
		var e := Vector2(q.x - ici.x, q.z - ici.z).length() + absf(q.y - ici.y) * 0.5
		if e < minf(d, float(ecrits[cle].get("portee", PORTEE))):
			d = e
			mieux = ["point", cle, q, float(p[3])]
	if quelquun.is_empty() or (not mieux.is_empty() and d < SOUS_LE_NEZ and d < recit().loin_de(quelquun, ici) - 0.3):
		return mieux
	return quelquun


## Ce que ferait la touche E.
func action() -> String:
	if _quoi.is_empty():
		return ""
	match String(_quoi[0]):
		"echelle":
			return "remonter" if ouvertes.has(_quoi[1]) else "pousser la plaque"
		"point":
			return recit().verbe(place["nom"], _quoi[1], textes()["lieux"][place["nom"]]["points"][_quoi[1]])
	return recit().verbe_de(_quoi)


func servir() -> bool:
	if occupe() or _quoi.is_empty():
		return false
	match String(_quoi[0]):
		"echelle":
			_passer(_quoi[1], false)
			return true
		"point":
			return recit().examiner(place["nom"], _quoi[1], _quoi[2], _quoi[3])
	return recit().aborder(_quoi)


## La plaque à portée, en ville : [où, regard], ou rien.
func plaque_proche(ici: Vector3) -> Array:
	return tampons.proche(ici)


func verbe(id: String) -> String:
	if id == "regine":
		return royaume.verbe_de(["gens", id])
	return "descendre sous la ville" if ouvertes.has(id) else "soulever la plaque"


## Combien de fois ceci a été fait ; `en_plus` : une de plus, à partir de maintenant.
func note(cle: String, en_plus := false) -> int:
	if en_plus:
		notes[cle] = int(notes.get(cle, 0)) + 1
	return int(notes.get(cle, 0))
