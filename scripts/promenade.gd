extends Node
## Marcher en vrai : sur un téléphone, ce n'est plus le pouce qui mène le roi, ce sont les pas du joueur.
##
## « dehors » : le GPS (satellite.gd) dit où se tient le joueur, et le roi le rejoint par les rues du jeu, qui sont les vraies,
## à l'échelle. « partout » : le téléphone compte les pas (podometre.gd), sans aucune autorisation, et le roi en fait autant, au
## bout de son fil d'or. Dans les deux cas le joystick reste, au bout d'une laisse : de quoi s'approcher de quelqu'un.
##
## L'endroit où se trouve le joueur ne va nulle part : ni dans la sauvegarde, ni dans un journal, ni sur l'image du règne. Après
## une promenade dehors, le roi retourne là où il était avant de sortir. Les phrases sont dans donnees/tresors.json.

signal change                 # commencée, finie, suspendue, reprise

const Satellite := preload("res://scripts/satellite.gd")
const Boussole := preload("res://scripts/boussole.gd")
const Podometre := preload("res://scripts/podometre.gd")
const Poche := preload("res://scripts/poche.gd")
const Chemin := preload("res://scripts/chemin.gd")
const Relief := preload("res://scripts/relief.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Casque := preload("res://scripts/casque.gd")
const Sons := preload("res://scripts/sons.gd")
const DONNEES := "res://donnees/tresors.json"
## La laisse, en mètres.
const LAISSE := {"dehors": 25.0, "partout": 12.0}
## Plus loin que cela, il ne court pas après le joueur : il le rejoint derrière un écran noir.
const LOIN := 60.0
## Son retard sur le joueur, en secondes : de quoi marcher d'un pas égal d'une position à l'autre.
const RETARD := 2.0
## En m/s. Au-delà, c'est un tram ou un vélo ; en deçà, un piéton.
const TROP_VITE := 5.0
const A_PIED := 3.0
## À cette distance de toute rue, on est sorti de la carte.
const BORD := 180.0
## Le GPS met parfois une demi-minute à trouver ses satellites ; après, on prend ce qu'il donne.
const PATIENCE := 25.0
const SILENCE := 9.0
const NET := 40.0

## Pendant une promenade, ni guet, ni bande, ni faim, ni bagarre : on ne court pas pour de bon à cause d'un pixel.
static var treve := false
## Pour les essais : les secousses du téléphone.
static var faux_pas := Callable()

var histoire: Node3D
var principal: Node3D
var joueur: CharacterBody3D
var textes := {}
var facon := ""               # "dehors", "partout", ou rien
var satellite: Satellite
var podometre: Podometre
var poche: Poche
## Où se tient vraiment le joueur, dans le plan du jeu, et à combien de mètres près.
var vrai := Vector2.ZERO
var sait := false
var precision := INF
var parti := false            # le roi l'a rejoint
var roule := false            # trop vite pour un piéton
var hors := 0.0               # à combien de mètres de la carte ; 0 : dessus
var metres := 0.0             # marchés pour de bon depuis le départ
var porte := false            # ce sont les vrais pas qui portent le roi, en ce moment

var _route := PackedVector3Array()
var _allure := 0.0
var _cap := 0.0
var _main := false            # le joueur a pris le joystick
var _main_a := Vector2.ZERO
var _main_pas := 0
var _ancre := Vector2.ZERO    # où les pas l'ont mené (« partout »)
var _fixe := Vector2.INF      # où le joueur s'est arrêté
var _doute := 0.0
var _echos := 0
var _vitesse := 0.0
var _relevee := Vector2.INF
var _le := 0.0
var _vite := 0.0
var _lent := 0.0
var _borne := Vector2.INF     # le dernier point compté
var _du := 0.0                # mètres que ses pas doivent encore au roi
var _egare := 0
var _coince := 0.0
var _detour := Vector3.INF    # le pas de côté en cours
var _ecueil := Vector3.INF    # où il s'est cogné, et combien de fois
var _coups := 0
var _fantomes: Array[AnimatableBody3D] = []      # les gens et les voitures qu'il traverse, en ce moment
var _bond := -1.0
var _bond_de := Vector3.ZERO
var _bond_vers := Vector3.ZERO
var _en_transport := false
var _rentre := false          # fini, mais pas encore revenu où il était
var _avant := {}
var _ecart := 0.0             # ce que le doigt ajoute au regard
var _touche := INF
var _lacet := 0.0
var _dits := {}
var _temps := 0.0
var _nez := 0.0
var _noir: ColorRect
var _mot: Label


func preparer(p_histoire: Node3D) -> void:
	histoire = p_histoire
	principal = histoire.principal
	joueur = histoire.joueur
	textes = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))["promenade"]
	treve = false
	satellite = Satellite.new()
	satellite.name = "Satellite"
	add_child(satellite)
	satellite.releve.connect(_sur_releve)
	satellite.change.connect(_ciel_change)
	var rideau := CanvasLayer.new()
	rideau.layer = 34
	add_child(rideau)
	_noir = ColorRect.new()
	_noir.color = Color("1d1830")
	_noir.modulate.a = 0.0
	_noir.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_noir.set_anchors_preset(Control.PRESET_FULL_RECT)
	_noir.add_to_group("rideaux")
	rideau.add_child(_noir)
	_mot = Label.new()
	_mot.set_anchors_preset(Control.PRESET_FULL_RECT)
	_mot.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_mot.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	Apparence.en_titre(_mot, 34, Apparence.OR_CLAIR)
	_noir.add_child(_mot)
	poche = Poche.new()
	poche.name = "Poche"
	add_child(poche)
	poche.sortie.connect(_hors_de_la_poche)


func _exit_tree() -> void:
	treve = false
	if facon != "":
		Engine.max_fps = 0


# --- Commencer et finir ---------------------------------------------------------------------------------------

## Peut-on marcher en vrai sur cet appareil ? Un ordinateur marche mal, et un casque ne voit pas le trottoir.
static func possible(comment: String) -> bool:
	if Casque.actif():
		return false
	return Satellite.possible() if comment == "dehors" else OS.has_feature("telephone") or faux_pas.is_valid()


func en_cours() -> bool:
	return facon != ""


## Ce qui empêche de partir tout de suite, ou rien.
func empechement() -> String:
	if String(histoire.interieurs.get("dedans")) != "":
		return "Sortez d'abord : on ne se promène que dans la rue."
	if histoire.a_bord != null:
		return "Descendez d'abord."
	if histoire.ecurie != null and histoire.ecurie.en_selle():
		return "Mettez d'abord pied à terre : le cheval ne compte pas vos pas."
	if histoire.survie.guet.niveau > 0:
		return "Le guet vous cherche. Ce n'est pas le moment de flâner."
	return ""


func commencer(comment: String) -> bool:
	if facon != "" or _rentre or not possible(comment) or empechement() != "":
		return false
	facon = comment
	treve = true
	podometre = Podometre.new()
	parti = comment == "partout"
	sait = false
	roule = false
	hors = 0.0
	metres = 0.0
	precision = INF
	_main = false
	_fixe = Vector2.INF
	_borne = Vector2.INF
	_relevee = Vector2.INF
	_route.clear()
	_allure = 0.0
	_du = 0.0
	_vite = 0.0
	_temps = 0.0
	_nez = 0.0
	_dits.clear()
	_ancre = _plan(joueur.global_position)
	_lacet = joueur.lacet
	if joueur.camera_libre:
		joueur.basculer_camera_libre()
	joueur.se_lever()
	joueur.escalade.lacher()
	_avant = {"ou": joueur.global_position, "lacet": joueur.lacet, "ambiance": principal.ambiance, "pluie": principal.pluie}
	histoire.survie.bagarre.disperser()
	histoire.survie.guet.vider()
	if histoire.survie.equipement.degainee:
		histoire.survie.equipement.basculer()
	joueur.meneur = self
	Engine.max_fps = 30              # la batterie d'abord : on a encore du chemin
	if comment == "dehors":
		_mettre_a_l_heure()
		prevenir("nuit" if il_fait_nuit() else "dehors")
		satellite.commencer()
	else:
		prevenir("partout")
	change.emit()
	return true


func finir() -> void:
	if facon == "":
		return
	var dehors := facon == "dehors"
	poche.sortir()
	satellite.arreter()
	_poser_le_pied()
	_rendre_solides(true)
	facon = ""
	treve = false
	porte = false
	joueur.meneur = null
	Engine.max_fps = 0
	if dehors:
		_rentre = true
		while _en_transport:
			await get_tree().process_frame
		if parti:
			await _transporter(_avant["ou"], "Le roi rentre où il était.", false)
			joueur.lacet = _avant["lacet"]
		principal.ambiance = _avant["ambiance"]
		principal.pluie = _avant["pluie"]
		_nouvelle_heure()
		_rentre = false
	parti = false
	sait = false
	change.emit()
	histoire.sauvegarder()


## Le roi est-il là où se tient pour de bon le joueur ? Alors rien ne doit le dire : ni la sauvegarde, ni l'image du règne.
func prive() -> bool:
	return facon == "dehors" or _rentre


## La position à garder dans la sauvegarde : jamais celle du joueur.
func ou_il_etait() -> Array:
	return [_avant["ou"], _avant["lacet"]]


func _notification(quoi: int) -> void:
	if facon != "dehors":
		return
	if quoi == NOTIFICATION_APPLICATION_PAUSED:
		satellite.s_endormir()
	elif quoi == NOTIFICATION_APPLICATION_RESUMED:
		satellite.reprendre()
		_doute = 1.0e4               # on a pu aller loin, le téléphone éteint


# --- L'heure qu'il est ----------------------------------------------------------------------------------------

## La hauteur du soleil au-dessus d'Angers, en degrés.
static func soleil(unix: float) -> float:
	var j := unix / 86400.0 - 10957.5                     # jours depuis le 1er janvier 2000, à midi
	var g := deg_to_rad(fmod(357.529 + 0.98560028 * j, 360.0))
	var l := deg_to_rad(fmod(280.459 + 0.98564736 * j + 1.915 * sin(g) + 0.020 * sin(2.0 * g), 360.0))
	var penche := deg_to_rad(23.439)
	var declin := asin(sin(penche) * sin(l))
	var ascension := atan2(cos(penche) * sin(l), cos(l))
	var ici := deg_to_rad(fmod((18.697374558 + 24.06570982441908 * j) * 15.0 + Satellite.LONGITUDE, 360.0)) - ascension
	var haut := deg_to_rad(Satellite.LATITUDE)
	return rad_to_deg(asin(sin(haut) * sin(declin) + cos(haut) * cos(declin) * cos(ici)))


static func il_fait_nuit() -> bool:
	return soleil(Time.get_unix_time_from_system()) < -5.0


## Dans la vraie rue, il fait l'heure qu'il fait. Le temps, lui, ne se devine pas sans internet : le ciel est dégagé.
func _mettre_a_l_heure() -> void:
	var h := soleil(Time.get_unix_time_from_system())
	principal.ambiance = 0 if h > 5.0 else (1 if h > -5.0 else 2)
	principal.pluie = false
	_nouvelle_heure()


func _nouvelle_heure() -> void:
	principal.appliquer_ambiance()
	histoire.interieurs.heure_changee()
	histoire.heure_changee()


# --- Le temps qui passe ---------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if facon == "":
		return
	_temps += delta
	var pas := podometre.ecouter(faux_pas.call() if faux_pas.is_valid() else Input.get_accelerometer(), delta)
	if facon == "partout" and pas > 0 and not suspendue():
		_du = minf(_du + pas * Podometre.FOULEE, 12.0)
		metres += pas * Podometre.FOULEE
		_main = false
	if _main and facon == "dehors" and (en_marche() and vrai.distance_to(_main_a) > 8.0 or podometre.total - _main_pas > 10):
		_main = false            # le joueur est reparti : le roi aussi
		_fixe = Vector2.INF
	if joueur.assis and (facon == "partout" and _du > 2.0 or facon == "dehors" and sait and vrai.distance_to(_plan(joueur.global_position)) > 15.0):
		joueur.se_lever()
	if not _fantomes.is_empty():
		_rendre_solides()
	if poche.visible:
		_lacet = joueur.lacet
	else:
		_regarder(delta)
	_veiller(delta)


## Quand le jeu tient le roi ailleurs : une salle, un souterrain, un tram, une chute, un écran noir.
func suspendue() -> bool:
	return String(histoire.interieurs.get("dedans")) != "" or histoire.interieurs.get("occupe") or histoire.a_bord != null or histoire.survie.malaise or joueur.camera_libre or _en_transport


## Le joueur marche-t-il, en ce moment ? Le téléphone le sent mieux que les satellites.
func en_marche() -> bool:
	return podometre != null and podometre.marche() or _vitesse > 0.7


## Où compter les distances jusqu'à un trésor : là où est le joueur, ou, chez lui, là où ses pas ont mené le roi.
func ici() -> Vector3:
	return Vector3(vrai.x, joueur.global_position.y, vrai.y) if facon == "dehors" and sait else joueur.global_position


## Tout va bien : on sait où est le joueur, et le roi l'accompagne.
func en_route() -> bool:
	return facon != "" and parti and not roule and hors == 0.0


static func _plan(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)


## De temps en temps : lever le nez, et ne pas laisser son roi dans une boutique.
func _veiller(delta: float) -> void:
	if facon == "dehors" and not sait and not roule and satellite.etat == Satellite.CHERCHE and _temps > SILENCE and not Sons.parle():
		prevenir("cherche", 60.0)
	if not en_route():
		return
	if facon == "dehors" and suspendue() and not _en_transport and vrai.distance_to(_plan(histoire.guide.depart())) > 80.0:
		prevenir("interieur", 90.0)
	if facon == "dehors" and en_marche() and not poche.visible:
		_nez += delta
		if _nez > 240.0 and not Sons.parle() and not histoire.occupe():
			_nez = 0.0
			prevenir("nez")


## Une phrase de la promenade, au plus une fois toutes les `pause` secondes.
func prevenir(cle: String, pause := 25.0) -> void:
	if _temps < float(_dits.get(cle, -INF)) + pause:
		return
	_dits[cle] = _temps
	histoire.annoncer(Repliques.tirer("promenade/" + cle, textes[cle]), 6.0)


# --- Ce que dit le ciel ---------------------------------------------------------------------------------------

func _ciel_change() -> void:
	if facon != "dehors":
		return
	match satellite.etat:
		Satellite.REFUSE:
			prevenir("refuse")
		Satellite.COUPE:
			prevenir("coupe")
	change.emit()


func _sur_releve(m: Dictionary) -> void:
	if facon != "dehors":
		return
	var dt := clampf(_temps - _le, 0.2, 60.0)
	_le = _temps
	precision = float(m["precision"])
	_juger_l_allure(m, dt)
	if roule:
		return
	if not _corriger(m["ou"], dt):
		return
	if not parti:
		_rejoindre()
		return
	_compter_les_metres()
	_recaler()


## Un roi à pied ne suit pas un tram. On s'arrête, et l'on reprend quand le joueur a de nouveau les pieds par terre.
func _juger_l_allure(m: Dictionary, dt: float) -> void:
	var v := float(m["vitesse"])
	if v < 0.0:
		v = (m["ou"] as Vector2).distance_to(_relevee) / dt if _relevee != Vector2.INF and precision < 25.0 else 0.0
	_relevee = m["ou"]
	_vitesse = lerpf(_vitesse, v, 0.6)
	_vite = _vite + dt if v > TROP_VITE else maxf(_vite - dt, 0.0)
	_lent = _lent + dt if v < A_PIED else 0.0
	if not roule and _vite > 5.0:
		roule = true
		_route.clear()
		prevenir("roule", 60.0)
		change.emit()
	# Un tram s'arrête aux stations : on attend d'y sentir des pas.
	elif roule and (_lent > 40.0 or _lent > 4.0 and (podometre.sourd or podometre.marche())):
		roule = false
		sait = false
		parti = false
		_vite = 0.0
		prevenir("a_pied", 60.0)
		change.emit()


## Chaque position corrige un peu la précédente, d'autant plus qu'elle est précise. Un saut isolé est un écho contre un mur.
## Rend faux si celle-ci ne compte pas.
func _corriger(p: Vector2, dt: float) -> bool:
	var bruit := maxf(precision, 3.0)
	if not sait:
		if precision > NET and _temps < PATIENCE:
			return false
		vrai = p
		_doute = bruit * bruit
		sait = true
		return true
	_doute += (9.0 if en_marche() else 0.25) * dt
	if p.distance_to(vrai) > 25.0 + 3.0 * sqrt(_doute + bruit * bruit):
		_echos += 1
		if _echos < 4:
			return false
		vrai = p                    # quatre fois de suite, ce n'est plus un écho : il est bien là-bas
		_doute = bruit * bruit
		_echos = 0
		return true
	_echos = 0
	var part := _doute / (_doute + bruit * bruit)
	vrai = vrai.lerp(p, part)
	_doute *= 1.0 - part
	return true


## La première fois, ou après un trajet en tram : le roi apparaît là où se tient le joueur, s'il est sur la carte.
func _rejoindre() -> void:
	if _en_transport or not Chemin.pret() or histoire.occupe():
		return
	var la := Relief.au_sol(Vector3(vrai.x, 0, vrai.y))
	var loin := Chemin.a_cote_d_une_rue(la)
	var avant := hors
	hors = loin if loin > BORD else 0.0
	if hors > 0.0:
		prevenir("hors_zone", 120.0)
		if avant == 0.0:
			change.emit()
		return
	await _transporter(la, "Pixel a trouvé la bonne rue.")
	parti = facon == "dehors"
	_borne = vrai
	if parti:
		if not Sons.parle():
			prevenir("trouve", 40.0)
		change.emit()


## Les mètres marchés, par bonds de six : le GPS tremble, et ses tremblements ne sont pas des pas.
func _compter_les_metres() -> void:
	var d := vrai.distance_to(_borne) if _borne != Vector2.INF else 0.0
	if _borne == Vector2.INF or d > 60.0:
		_borne = vrai
	elif d > 6.0 and en_marche():
		metres += d
		_borne = vrai


# --- Le suivre dans les rues ------------------------------------------------------------------------------------

func _recaler() -> void:
	if suspendue() or _main or joueur.bloque:
		return
	var moi := joueur.global_position
	# Arrêté devant une vitrine, il ne danse pas d'un pied sur l'autre au gré des satellites.
	if not en_marche() and _fixe != Vector2.INF and _fixe.distance_to(vrai) < maxf(9.0, minf(precision, 30.0)):
		return
	_fixe = vrai
	var la := Vector3(vrai.x, moi.y, vrai.y)
	var loin := _plan(moi).distance_to(vrai)
	if loin > LOIN:
		_transporter(la)
		return
	var espace := joueur.get_world_3d().direct_space_state
	# Dans les rues, il suit la rue ; sur une place ou une pelouse, il va droit.
	var t := Chemin.recaler(moi, la, espace, 8.0 + 0.4 * minf(precision, 25.0))
	if t.is_empty() or _long(moi, t) > loin * 2.0 + 20.0:
		var pied := sol(la)
		if joueur._place_libre(pied) and Chemin._se_voient(moi, pied, espace):
			t = PackedVector3Array([pied])
		elif t.is_empty():
			t = Chemin.recaler(moi, la, espace)
	if t.is_empty() or _long(moi, t) > loin * 3.0 + 60.0:
		# Une porte cochère, un passage que le jeu ne connaît pas : s'il insiste, on l'y mène.
		_egare += 1
		if _egare > 5:
			_egare = 0
			_transporter(la)
		return
	_egare = 0
	_route = t


static func _long(de: Vector3, t: PackedVector3Array) -> float:
	return de.distance_to(t[0]) + Chemin.longueur(t) if not t.is_empty() else 0.0


## Le sol sous ce point : la chaussée d'un pont, plutôt que la rivière.
func sol(p: Vector3) -> Vector3:
	var t := joueur.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3(0, 2.2, 0), p - Vector3(0, 6.0, 0), 1, [joueur.get_rid()]))
	return t["position"] if not t.is_empty() else Relief.au_sol(p)


## Pose le roi dans la rue la plus proche de ce point, et attend qu'il y soit (tresors.gd).
func deposer(ou: Vector3, mot: String) -> void:
	await _transporter(ou, mot)


## Derrière un écran noir : le roi est posé dans la rue la plus proche, ses murs bâtis.
func _transporter(la: Vector3, mot := "", dans_la_rue := true) -> void:
	if _en_transport:
		return
	_en_transport = true
	_poser_le_pied()
	_route.clear()
	_mot.text = mot
	joueur.bloque = true
	joueur.velocity = Vector3.ZERO
	var tw := create_tween()
	tw.tween_property(_noir, "modulate:a", 1.0, 0.3)
	await tw.finished
	if joueur.batir.is_valid():
		joueur.batir.call(la)
	await get_tree().physics_frame
	await get_tree().physics_frame
	var ou := la
	if dans_la_rue:
		ou = Relief.au_sol(la)
		var rues := Chemin._voisins(ou) if Chemin.pret() else []
		if not rues.is_empty() and not joueur._place_libre(ou):
			ou = rues[0][3]
	joueur.global_position = ou + Vector3(0, 0.1, 0)
	joueur.velocity = Vector3.ZERO
	principal.arriver()
	_fixe = Vector2.INF
	_ancre = _plan(ou)
	if mot != "":
		await get_tree().create_timer(0.8).timeout
	tw = create_tween()
	tw.tween_property(_noir, "modulate:a", 0.0, 0.4)
	await tw.finished
	joueur.bloque = false
	_en_transport = false


# --- Ce que le roi en fait (joueur.gd) ----------------------------------------------------------------------------

## Le joystick, au bout de la laisse : on tourne autour du joueur, on ne s'en va pas sans lui.
func retenir(dir: Vector3) -> Vector3:
	if dir == Vector3.ZERO or suspendue() or facon == "dehors" and not parti:
		return dir
	if not _main:
		_main = true
		_main_a = vrai
		_main_pas = podometre.total
		_route.clear()
	_poser_le_pied()
	var de := vrai if facon == "dehors" else _ancre
	var vers := _plan(joueur.global_position) - de
	var bout: float = LAISSE[facon] + (minf(precision, 15.0) if facon == "dehors" else 0.0)
	if vers.length() < bout:
		return dir
	var fil := vers.normalized()
	var tire := fil.dot(_plan(dir))
	if tire <= 0.0:
		return dir
	if tire > 0.5:
		prevenir("laisse" if facon == "dehors" else "laisse_pas", 40.0)
	return dir - Vector3(fil.x, 0, fil.y) * tire


## Un point du chemin, à `d` mètres devant le roi ; rien s'il va où il regarde.
func _devant(d: float) -> Vector3:
	if facon == "partout":
		var fil: Node3D = histoire.guide
		return fil._point(fil._s + d) if fil.guide() and fil.chemin.size() > 1 else Vector3.INF
	var de := joueur.global_position
	for q in _route:
		var l := de.distance_to(q)
		if d <= l:
			return de.lerp(q, d / maxf(l, 0.01))
		d -= l
		de = q
	return de if not _route.is_empty() else Vector3.INF


## La vitesse que les pas du joueur donnent au roi, à plat.
func mener(delta: float) -> Vector3:
	if facon == "" or suspendue() or _main and _bond < 0.0:
		_allure = 0.0
		porte = false
		return Vector3.ZERO
	if _bond >= 0.0:
		_enjamber(delta)
		return Vector3.ZERO
	var v := _suivre(delta) if facon == "dehors" else _marcher_autant(delta)
	porte = v != Vector3.ZERO
	return _pousser(v, delta) if porte else v


func _suivre(delta: float) -> Vector3:
	var moi := joueur.global_position
	while not _route.is_empty() and _plan(moi).distance_to(_plan(_route[0])) < 0.6:
		_route.remove_at(0)
	var reste := 0.0 if _route.is_empty() else _plan(moi).distance_to(_plan(_route[0])) + Chemin.longueur(_route)
	_allure = lerpf(_allure, clampf(reste / RETARD, 0.0, joueur.VITESSE_COURSE) if reste > 0.7 else 0.0, 1.0 - exp(-1.2 * delta))
	if _route.is_empty() or _allure < 0.28:
		return Vector3.ZERO
	return _vers(_route[0]) * _allure


## Autant de mètres que le joueur en a fait : le long du fil d'or s'il y en a un, sinon là où il regarde.
func _marcher_autant(delta: float) -> Vector3:
	if _du < 0.05:
		_allure = move_toward(_allure, 0.0, 6.0 * delta)
		return Vector3.ZERO
	var fil: Node3D = histoire.guide
	var dir := Basis(Vector3.UP, joueur.lacet) * Vector3.FORWARD
	if fil.guide() and fil.chemin.size() > 1:
		dir = _vers(fil._point(fil._s + 1.8))
	_allure = lerpf(_allure, clampf(_du / 0.8, 0.8, 3.6), 1.0 - exp(-3.0 * delta))
	var reelle := joueur.get_real_velocity()
	_du = maxf(_du - maxf(Vector2(reelle.x, reelle.z).length(), 0.1) * delta, 0.0)
	_ancre = _plan(joueur.global_position)
	return dir * _allure


func _vers(p: Vector3) -> Vector3:
	var moi := joueur.global_position
	if _detour != Vector3.INF and _plan(moi).distance_to(_plan(_detour)) < 0.3:
		_detour = Vector3.INF
	var d := (_detour if _detour != Vector3.INF else p) - moi
	d.y = 0.0
	if d.length() < 0.01:
		return Vector3.ZERO
	if _detour == Vector3.INF:
		_cap = atan2(-d.x, -d.z)
	return d.normalized()


## Le jeu a des bornes et des bancs que la vraie rue n'a pas, et ses coins de rue sont plus serrés : coincé, il fait un pas de
## côté, puis il enjambe. Un mur, il ne l'enjambe pas.
func _pousser(v: Vector3, delta: float) -> Vector3:
	var reelle := joueur.get_real_velocity()
	_coince = _coince + delta if v.length() > 0.5 and Vector2(reelle.x, reelle.z).length() < v.length() * 0.3 else maxf(_coince - 2.0 * delta, 0.0)
	if _coince < 0.4:
		return v
	_coince = 0.0
	if _ecueil == Vector3.INF or _ecueil.distance_to(joueur.global_position) > 3.0:
		_ecueil = joueur.global_position
		_coups = 0
	_coups += 1
	if _traverser():
		return v
	_detour = _pas_de_cote() if _coups % 4 != 0 else Vector3.INF
	if _detour != Vector3.INF:
		return Vector3.ZERO
	var espace := joueur.get_world_3d().direct_space_state
	for d: float in [1.5, 2.2, 3.0, 4.0]:
		var p := sol(joueur.global_position + v.normalized() * d)
		if absf(p.y - joueur.global_position.y) < 1.3 and joueur._place_libre(p) and Chemin._se_voient(joueur.global_position, p, espace):
			_bond = 0.0
			_bond_de = joueur.global_position
			_bond_vers = p + Vector3(0, 0.05, 0)
			joueur.forme_active(false)
			return Vector3.ZERO
	if facon == "partout":
		_du = 0.0
		prevenir("mur", 45.0)
	else:
		_egare += 2
		_route.clear()
		_fixe = Vector2.INF
	return Vector3.ZERO


## Quelqu'un, ou une voiture qui l'attend, lui barre le chemin ; dans la vraie rue, il n'y a personne. Il passe au travers.
func _traverser() -> bool:
	var avant := _fantomes.size()
	for k in joueur.get_slide_collision_count():
		var corps := joueur.get_slide_collision(k).get_collider() as AnimatableBody3D
		if corps and not corps in _fantomes:
			_fantomes.append(corps)
			joueur.add_collision_exception_with(corps)
	return _fantomes.size() > avant


## Une fois de l'autre côté, ils redeviennent solides.
func _rendre_solides(tous := false) -> void:
	for corps in _fantomes.duplicate():
		if is_instance_valid(corps):
			var forme: Shape3D = (corps.get_child(0) as CollisionShape3D).shape
			var gros: float = (forme as BoxShape3D).size.length() * 0.5 if forme is BoxShape3D else 0.4
			if not tous and joueur.global_position.distance_to(corps.global_position) < gros + 0.8:
				continue
			joueur.remove_collision_exception_with(corps)
		_fantomes.erase(corps)


## Autour de lui, la place libre d'où l'on peut aller le plus loin sur le chemin ; rien s'il n'y en a pas.
func _pas_de_cote() -> Vector3:
	if _devant(2.0) == Vector3.INF:
		return Vector3.INF
	var moi := joueur.global_position + Vector3(0, 0.12, 0)
	var mieux := INF
	var choix := Vector3.INF
	for d: float in [0.8, 1.6, 2.6]:
		for k in 16:
			var q := sol(moi + Vector3(d, 0, 0).rotated(Vector3.UP, TAU * k / 16.0)) + Vector3(0, 0.12, 0)
			if absf(q.y - moi.y) > 0.8 or not joueur._place_libre(q) or not _passe(moi, q):
				continue
			for loin: float in [9.0, 7.0, 5.0, 3.0]:
				if _passe(q, _devant(loin) + Vector3(0, 0.12, 0)):
					if d - 5.0 * loin < mieux:
						mieux = d - 5.0 * loin
						choix = q
					break
	return choix


## Le roi peut-il aller tout droit de l'un à l'autre ?
func _passe(de: Vector3, vers: Vector3) -> bool:
	return not joueur.test_move(Transform3D(Basis(), de), vers - de)


func _enjamber(delta: float) -> void:
	porte = true
	_bond = minf(_bond + delta * 3.4 / maxf(_bond_de.distance_to(_bond_vers), 1.5), 1.0)
	joueur.velocity = Vector3.ZERO
	joueur.global_position = _bond_de.lerp(_bond_vers, _bond) + Vector3(0, 0.55 * sin(PI * _bond), 0)
	if _bond >= 1.0:
		_poser_le_pied()


func _poser_le_pied() -> void:
	if _bond >= 0.0:
		_bond = -1.0
		joueur.global_position = _bond_vers
		joueur.forme_active(true)


# --- Le regard ------------------------------------------------------------------------------------------------------

## En marche, la caméra regarde où l'on va ; à l'arrêt, elle tourne avec le joueur, comme une boussole. Le doigt garde la main
## un moment, puis le regard revient de lui-même.
func _regarder(delta: float) -> void:
	if joueur.bloque or suspendue():
		_lacet = joueur.lacet
		return
	var tourne := angle_difference(_lacet, joueur.lacet)
	if absf(tourne) > 0.0005:
		_ecart = wrapf(_ecart + tourne, -PI, PI)
		_touche = 0.0
	_touche += delta
	var vise := NAN
	if _allure > 0.4 and (facon == "dehors" and not _route.is_empty() or facon == "partout" and histoire.guide.guide()):
		vise = _cap
	elif facon == "dehors" and parti and Boussole.existe():
		vise = Boussole.lacet(satellite.haut_de_l_ecran())
	if is_nan(vise):
		_ecart = 0.0
	else:
		if _touche > 2.5:
			_ecart = lerp_angle(_ecart, 0.0, 1.0 - exp(-1.5 * delta))
		joueur.lacet = lerp_angle(joueur.lacet, vise + _ecart, 1.0 - exp(-2.4 * delta))
	_lacet = joueur.lacet


# --- La poche et les vibrations -----------------------------------------------------------------------------------------

func en_poche() -> void:
	if facon == "" or poche.visible or histoire.occupe():
		return
	poche.entrer()
	prevenir("poche", 0.0)


func _hors_de_la_poche() -> void:
	prevenir("hors_poche", 120.0)


## De petites secousses, `n` fois ; `longue` : une seule, plus lourde.
func vibrer(n: int, longue := false) -> void:
	if not OS.has_feature("mobile"):
		return
	for k in n:
		Input.vibrate_handheld(260 if longue else 70, 0.9 if longue else 0.6)
		if k < n - 1:
			await get_tree().create_timer(0.19).timeout
