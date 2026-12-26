extends RefCounted
## Tests de la promenade pour de vrai et des chasses au trésor (v48), avec un faux ciel et de faux pas : un marcheur suit les
## rues, son GPS se trompe de quelques mètres, et le roi doit marcher comme lui. Appelé par test_auto.gd avec
## --promenade-seule ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=textes,soleil,compter,suivre,sud,etapes,imprevus,chez_soi,chasse,petits,livre : seulement celles-là.
## --part=0/4 : le premier quart des balades et des étapes, pour en faire tourner plusieurs ensemble.

const Promenade := preload("res://scripts/promenade.gd")
const Satellite := preload("res://scripts/satellite.gd")
const Podometre := preload("res://scripts/podometre.gd")
const Boussole := preload("res://scripts/boussole.gd")
const Tresors := preload("res://scripts/tresors.gd")
const Trouvailles := preload("res://scripts/trouvailles.gd")
const Chemin := preload("res://scripts/chemin.gd")
const Relief := preload("res://scripts/relief.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Parties := preload("res://scripts/parties.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
const Menus := preload("res://tests/test_menus.gd")

var t: Node             # test_auto.gd
var h: Node3D           # l'histoire
var p: Promenade
var tr: Tresors
var joueur: CharacterBody3D
var m: Marcheur
var part := [0, 1]


## Quelqu'un qui marche dans la vraie ville, et ce qu'en dit son téléphone.
class Marcheur:
	var chemin := PackedVector3Array()
	var s := 0.0
	var allure := 1.35
	var bruit := 5.0             # l'erreur du GPS, en mètres
	var precision := 8.0
	var muet := false            # sous un pont : plus de satellites
	var fait := 0.0
	var _erreur := Vector2.ZERO
	var _phase := 0.0
	var _alea := RandomNumberGenerator.new()

	func _init() -> void:
		_alea.seed = 48

	func partir(t: PackedVector3Array) -> void:
		chemin = t
		s = 0.0

	func aller(ou: Vector2) -> void:
		chemin = PackedVector3Array([Vector3(ou.x, 0, ou.y), Vector3(ou.x + 0.01, 0, ou.y)])
		s = 0.0

	func arrive() -> bool:
		return s >= Chemin.longueur(chemin)

	func ou() -> Vector2:
		var reste := s
		for k in chemin.size() - 1:
			var l := chemin[k].distance_to(chemin[k + 1])
			if reste <= l and l > 0.0:
				var q := chemin[k].lerp(chemin[k + 1], reste / l)
				return Vector2(q.x, q.z)
			reste -= l
		return Vector2(chemin[-1].x, chemin[-1].z)

	func avancer(dt: float) -> void:
		if not arrive():
			s += allure * dt
			fait += allure * dt
		# L'erreur d'un GPS dérive lentement : elle ne saute pas d'un bord à l'autre à chaque seconde.
		_erreur += -_erreur * dt / 14.0 + Vector2(_alea.randfn(), _alea.randfn()) * bruit * 0.71 * sqrt(2.0 * dt / 14.0)

	func releve() -> Dictionary:
		if muet:
			return {}
		return {"ou": ou() + _erreur, "precision": precision, "age": 0.3, "vitesse": 0.0 if arrive() else allure, "source": "gps"}

	## Un pas soulève le téléphone, puis le laisse retomber.
	func secousse(dt: float) -> Vector3:
		if arrive() or allure > 3.0:
			_phase = 0.0
			return Vector3(0, 9.7, 0.9)
		_phase += dt * allure / Podometre.FOULEE
		return Vector3(0.4 * sin(_phase * PI), 9.7 + 2.6 * sin(_phase * TAU), 0.9)


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	p = h.promenade
	tr = h.tresors
	joueur = h.joueur
	seed(4800)
	Interieurs.desactive = false
	h.survie.tranquille = true
	var parties := {"textes": _textes, "soleil": _soleil, "compter": _compter, "suivre": _suivre, "sud": _sud, "etapes": _etapes, "imprevus": _imprevus,
		"chez_soi": _chez_soi, "chasse": _chasse, "petits": _petits, "livre": _livre}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
		elif a.begins_with("--part="):
			part = Array(a.trim_prefix("--part=").split("/")).map(func(x: String) -> int: return int(x))
	_verifier(await _jusqua(Chemin.pret, 15.0), "les rues à pied ne se chargent pas")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await _table_rase()
			await (parties[nom] as Callable).call()
			print("promenade : %s teste" % nom)
	await _table_rase()


# --- Aides ----------------------------------------------------------------------------------------------------

func _verifier(vrai: bool, mot: String) -> void:
	t._verifier(vrai, mot)


func _images(n: int) -> void:
	for f in n:
		await t.get_tree().process_frame


## Attend que ce soit vrai, `secondes` de jeu au plus ; le marcheur continue pendant ce temps.
func _jusqua(quoi: Callable, secondes := 20.0) -> bool:
	for f in int(secondes * 60.0):
		if quoi.call():
			return true
		if m:
			m.avancer(1.0 / 60.0)
		await t.get_tree().process_frame
	return false


func _table_rase() -> void:
	if p.en_cours():
		p.finir()
	await _jusqua(func() -> bool: return not p.en_cours() and not p.prive() and not p._en_transport, 6.0)
	await _finir_de_parler()
	if t.principal.menu.ouvert:
		t.principal.menu.fermer()
	m = null
	Satellite.faux = Callable()
	Promenade.faux_pas = Callable()
	Repliques.servies.clear()
	tr.charger({})
	h.guide.cesser()


func _finir_de_parler() -> void:
	for k in 60:
		if not h.dialogue.ouvert:
			return
		if h.dialogue._choix_de(h.dialogue.noeuds[h.dialogue.courant]).is_empty():
			h.dialogue.avancer()
		else:
			h.dialogue.choisir(0)
		await _images(4)


static func _au_sol(x: float, z: float) -> Vector3:
	return Relief.au_sol(Vector3(x, 0, z))


## Au milieu de la rue la plus proche.
static func _dans_la_rue(x: float, z: float) -> Vector3:
	return Chemin._voisins(_au_sol(x, z))[0][3]


## Sort marcher, avec un faux téléphone.
func _sortir(chemin: PackedVector3Array, bruit := 5.0, precision := 8.0) -> void:
	m = Marcheur.new()
	m.bruit = bruit
	m.precision = precision
	m.partir(chemin)
	Satellite.faux = m.releve
	Promenade.faux_pas = func() -> Vector3: return m.secousse(1.0 / 60.0)
	_verifier(p.commencer("dehors"), "on ne peut pas sortir (%s)" % p.empechement())
	Engine.max_fps = 0
	_verifier(Promenade.treve and p.prive(), "la promenade a commencé, et le jeu ne le sait pas")


func _loin() -> float:
	return Vector2(joueur.global_position.x, joueur.global_position.z).distance_to(m.ou())


# --- Les textes ---------------------------------------------------------------------------------------------------

## Chaque étape est au bord d'une rue du jeu, chaque phrase a sa voix, et les distances annoncées sont les vraies.
func _textes() -> void:
	_verifier(tr.chasses.size() == 8, "il y a %d chasses" % tr.chasses.size())
	var muettes := 0
	for qui_texte: Array in _toutes_les_phrases():
		if not FileAccess.file_exists("res://sons/voix/%s.ogg" % ("%s|%s" % qui_texte).md5_text().left(16)):
			muettes += 1
			print("sans voix : %s : %s" % qui_texte)
	_verifier(muettes == 0, "%d phrases sans voix" % muettes)
	for id: String in tr.chasses:
		var c: Dictionary = tr.chasses[id]
		var metres := 0.0
		for k: int in c["etapes"].size():
			var e: Dictionary = c["etapes"][k]
			var ici := _au_sol(e["ou"][0], e["ou"][1])
			var bord := Chemin.a_cote_d_une_rue(ici) - float(e["rayon"])
			_verifier(bord < 12.0, "%s/%s commence à %.0f m d'une rue" % [id, e["id"], bord])
			_verifier(_sur_la_carte(ici), "%s/%s est hors de la carte" % [id, e["id"]])
			_verifier(e["reponses"].size() == 3 and e["reponses"][0].size() == 1 and e["indices"].size() == 2, "%s/%s est mal écrite" % [id, e["id"]])
			if k > 0:
				var avant := _au_sol(c["etapes"][k - 1]["ou"][0], c["etapes"][k - 1]["ou"][1])
				var trajet := Chemin.trouver(avant, ici)
				_verifier(not trajet.is_empty(), "pas de chemin vers %s/%s" % [id, e["id"]])
				metres += Chemin.longueur(trajet)
		print("%s : %.0f m à pied, %.0f annoncés" % [id, metres, c["metres"]])
		_verifier(absf(metres - float(c["metres"])) < 60.0 + metres * 0.12, "%s : %.0f m à pied, %.0f annoncés" % [id, metres, c["metres"]])
		_verifier(not Trouvailles.fiche(c["objet"]).is_empty() and int(Trouvailles.fiche(c["objet"])["rare"]) == 0, "%s : la récompense est à la rue" % id)
	for e: Dictionary in tr.textes["petits"]:
		var ici := _au_sol(e["ou"][0], e["ou"][1])
		var bord := Chemin.a_cote_d_une_rue(ici) - float(e["rayon"])
		_verifier(bord < 12.0, "%s commence à %.0f m de toute rue" % [e["nom"], bord])
		_verifier(_sur_la_carte(ici), "%s est hors de la carte" % e["nom"])
	# Les petits trésors : trois par jour, différents, les mêmes pour tous, et pas toujours les mêmes.
	var vus := {}
	for j in 60:
		var jour := "2027-%02d-%02d" % [1 + j / 28, 1 + j % 28]
		var l := Tresors.tirage(jour, tr.textes["petits"])
		_verifier(l.size() == 3 and l == Tresors.tirage(jour, tr.textes["petits"]) and l[0] != l[1] and l[1] != l[2] and l[0] != l[2], "%s : petits trésors %s" % [jour, l])
		for k: int in l:
			vus[k] = true
	_verifier(vus.size() == tr.textes["petits"].size(), "des petits trésors ne sortent jamais (%d sur %d)" % [vus.size(), tr.textes["petits"].size()])


## Là où le roi peut aller : le centre, ou un quartier du sud ou de l'ouest.
func _sur_la_carte(p: Vector3) -> bool:
	var secteurs: Node = t.principal.secteurs
	return secteurs.CENTRE.has_point(Vector2(p.x, p.z)) or secteurs.couvre(p)


## [qui, texte] de tout ce qui se dit.
func _toutes_les_phrases() -> Array:
	var l := []
	var annonces := []
	for c: Dictionary in tr.chasses.values():
		annonces.append_array([c["ouverture"], c["fin"], Trouvailles.fiche(c["objet"])["trouve"]])
		for e: Dictionary in c["etapes"]:
			annonces.append_array([e["enigme"]] + e["indices"])
			l.append_array([["La Serrure", e["question"]], ["Pixel", e["vrai"]], ["La Serrure", e["reponses"][1][1]], ["La Serrure", e["reponses"][2][1]]])
	for cle: String in tr.textes["promenade"]:
		annonces.append_array(tr.textes["promenade"][cle])
	for sorte in ["creuser", "petites", "petites_finies"]:
		annonces.append_array(tr.textes[sorte])
	for sorte: String in tr.textes["serrure"]:
		for x: Variant in tr.textes["serrure"][sorte]:
			l.append(x if x is Array else ["La Serrure", x])
	var f: Dictionary = Trouvailles.fiche("coffre_serrure")
	annonces.append_array([f["trouve"]] + f["mots"])
	for a: String in annonces:
		for ligne in a.split("\n"):
			if ligne.contains(" : « "):
				l.append([ligne.get_slice(" : « ", 0), Tresors.paroles(ligne)])
	l.append(["Pixel", h.guide.conseil("tresors")])
	return l


# --- Le soleil, la boussole, le podomètre ------------------------------------------------------------------------------

func _soleil() -> void:
	# À midi solaire (vers 12 h 02 UTC à Angers), le soleil monte à 90 - 47,47 + sa déclinaison.
	for essai: Array in [["2026-06-21T12:04:00", 66.0], ["2026-12-21T12:00:00", 19.1], ["2027-03-20T12:10:00", 42.4]]:
		var haut := Promenade.soleil(Time.get_unix_time_from_datetime_string(essai[0]))
		_verifier(absf(haut - float(essai[1])) < 0.6, "le %s, le soleil est à %.1f degrés" % [essai[0], haut])
	# Le 24 décembre, il se couche à 17 h 20 à Angers, et le 21 juin à 22 h 03 (deux heures de décalage).
	for essai: String in ["2026-12-24T16:20:00", "2026-06-21T20:03:00", "2026-12-24T07:51:00"]:
		var haut := Promenade.soleil(Time.get_unix_time_from_datetime_string(essai))
		_verifier(absf(haut + 0.8) < 1.0, "le %s, le soleil devrait raser l'horizon : %.1f degrés" % [essai, haut])
	# À plat, le haut de l'image vers l'est ; puis droit, l'oeil derrière l'écran vers le nord.
	var plat := Boussole.lacet(Vector3.RIGHT, Quaternion.IDENTITY)
	_verifier(absf(angle_difference(plat, -PI / 2.0)) < 0.05, "à plat, la boussole dit %.2f" % plat)
	for cap: float in [0.0, 0.8, PI, -1.9]:
		# Le téléphone couché en paysage, le bord droit en haut, tenu droit devant soi : le dos de l'écran regarde vers `cap`.
		var devant := Vector3(-sin(cap), cos(cap), 0.0)
		var base := Basis(Vector3(0, 0, 1), -devant, Vector3.ZERO)
		base.z = base.x.cross(base.y)
		base = Basis(base.x, (-devant).cross(Vector3(0, 0, 1)), -devant)
		var q := base.orthonormalized().get_rotation_quaternion()
		_verifier(absf(angle_difference(Boussole.lacet(Vector3.RIGHT, q), cap)) < 0.06, "tenu droit vers %.1f, la boussole dit %.2f" % [cap, Boussole.lacet(Vector3.RIGHT, q)])
	# La carte et le ciel parlent de la même ville : la statue du roi René, et le château d'Angers.
	var statue := Satellite.vers_le_jeu(47.46918, -0.55829)
	_verifier(statue.distance_to(Vector2(-172, 146)) < 12.0, "la statue du roi René tombe en %s" % statue)


func _compter() -> void:
	var alea := RandomNumberGenerator.new()
	alea.seed = 7
	# [pas par seconde, force du pas, tremblement, images par seconde]
	for essai: Array in [[1.9, 2.4, 0.15, 60], [1.6, 1.3, 0.12, 60], [2.2, 4.5, 0.4, 30], [1.8, 6.0, 0.3, 60], [1.4, 1.6, 0.1, 30]]:
		var c := Podometre.new()
		var compte := 0
		var duree := 60.0
		var dt: float = 1.0 / essai[3]
		for f in int(duree / dt):
			var phase: float = f * dt * essai[0] * TAU
			compte += c.ecouter(Vector3(alea.randfn() * essai[2], 9.8 + essai[1] * (sin(phase) + 0.35 * sin(2.0 * phase + 0.7)) + alea.randfn() * essai[2], alea.randfn() * essai[2]), dt)
		var vrai: float = essai[0] * duree
		_verifier(absf(compte - vrai) < 4.0 + vrai * 0.05, "%d pas comptés sur %d (%s)" % [compte, vrai, essai])
		_verifier(c.marche(), "il marche, et le podomètre l'ignore")
	# Posé sur la table, puis bousculé deux fois : pas un pas.
	var c := Podometre.new()
	var compte := 0
	for f in 60 * 60:
		var coup := 7.0 if f in range(600, 608) or f in range(1500, 1506) else 0.0
		compte += c.ecouter(Vector3(0, 9.8 + coup + alea.randfn() * 0.05, alea.randfn() * 0.05), 1.0 / 60.0)
	_verifier(compte == 0 and not c.marche(), "%d pas comptés sur une table" % compte)
	var sourd := Podometre.new()
	sourd.ecouter(Vector3.ZERO, 0.016)
	_verifier(sourd.sourd, "un téléphone sans capteur devrait le dire")


# --- Suivre le joueur ----------------------------------------------------------------------------------------------

## Le roi suit un marcheur dans les vraies rues, avec un GPS plus ou moins bon.
func _suivre() -> void:
	await _balades([["de la cathédrale au pied de la statue", _dans_la_rue(35, -42), _dans_la_rue(-172, 146), 5.0, 8.0],
		["dans la vieille ville, entre deux hauts murs", _dans_la_rue(148, 14), _dans_la_rue(301, -265), 9.0, 16.0],
		["du château à la Doutre", _dans_la_rue(-190, 20), _dans_la_rue(-495, -398), 6.0, 10.0]])


func _sud() -> void:
	await _balades([["de l'église au donjon des Ponts-de-Cé", _dans_la_rue(2148, 4539), _dans_la_rue(2282, 5029), 6.0, 10.0],
		["du parc au clocher d'Érigné", _dans_la_rue(1483, 7858), _dans_la_rue(1637, 7807), 6.0, 10.0]])


## Ce qui arrête le roi sur son fil d'or, pour s'y retrouver quand l'essai échoue.
func _contre_quoi() -> String:
	var l := PackedStringArray()
	var de := joueur.global_position + Vector3(0, 0.12, 0)
	for loin: float in [1.8, 4.0, 9.0]:
		var vers: Vector3 = h.guide._point(h.guide._s + loin)
		var choc := KinematicCollision3D.new()
		if joueur.test_move(Transform3D(Basis(), de), vers + Vector3(0, 0.12, 0) - de, choc):
			var corps := choc.get_collider() as Node
			l.append("vers %s : %s %s à %.1f m, normale %s" % [vers, corps.get_path(), corps.get_child(0).get("shape") if corps.get_child_count() > 0 else "", choc.get_travel().length(), choc.get_normal()])
		else:
			l.append("vers %s : rien" % vers)
	return " ; ".join(l)


func _balades(l: Array) -> void:
	for k in l.size():
		if k % part[1] == part[0]:
			await _balade.callv(l[k])


## Chez soi, au bout du fil d'or, chaque étape et chaque petit trésor se trouve : le roi part de la rue d'à côté, et l'on creuse.
func _etapes() -> void:
	var l := []
	for id: String in tr.chasses:
		for k: int in tr.chasses[id]["etapes"].size():
			l.append([id, k])
	for k: int in tr.textes["petits"].size():
		l.append(["", k])
	for n in l.size():
		if n % part[1] != part[0]:
			continue
		var id: String = l[n][0]
		var e: Dictionary = tr.chasses[id]["etapes"][l[n][1]] if id != "" else tr.textes["petits"][l[n][1]]
		var nom: String = "%s/%s" % [id, e["id"]] if id != "" else String(e["nom"])
		if p.en_cours():
			p.finir()
		await _finir_de_parler()
		tr.charger({"chasse": id, "franchies": {id: "p".repeat(l[n][1])}} if id != "" else {})
		tr._annoncee = true
		if id == "":
			tr._tires_le = Time.get_date_string_from_system()
			tr._tires = [l[n][1]]
			tr.petits = {"jour": tr._tires_le, "pris": []}
		var but := _au_sol(e["ou"][0], e["ou"][1])
		# D'où l'on vient : une quarantaine de mètres avant le bord du lieu, sur le chemin du château.
		var trajet := Chemin.trouver(_dans_la_rue(-190, 20) if but.z < 900.0 else _dans_la_rue(but.x + 160.0, but.z - 160.0), but)
		_verifier(trajet.size() > 1, "%s : pas de chemin" % nom)
		var depart := trajet[0]
		for q in range(trajet.size() - 1, -1, -1):
			depart = trajet[q]
			if Vector2(depart.x - but.x, depart.z - but.z).length() > float(e["rayon"]) + 40.0:
				break
		joueur.global_position = Relief.au_sol(depart, 0.1)
		joueur.velocity = Vector3.ZERO
		t.principal.arriver()
		await _images(20)
		m = Marcheur.new()
		m.partir(PackedVector3Array([Vector3.ZERO, Vector3(4000, 0, 0)]))
		m.allure = 1.9
		Promenade.faux_pas = func() -> Vector3: return m.secousse(1.0 / 60.0)
		_verifier(p.commencer("partout"), "%s : on ne peut pas marcher (%s)" % [nom, p.empechement()])
		Engine.max_fps = 0
		h.guide.suivre({"cle": "tresor", "nom": nom, "ou": but, "icone": "couronne"})
		var au_debut := tr.loin_de(e)
		var la := await _jusqua(func() -> bool: return tr.action() == "creuser", 90.0)
		var trou: Vector3 = tr._trou["noeud"].global_position if not tr._trou.is_empty() else Vector3.INF
		print("%s : %s, parti à %.0f m, %.0f pas, le roi en %s, le trou en %s%s" % [nom, "trouvé" if la else "PERDU", au_debut, p.podometre.total, joueur.global_position, trou, ", sur la chaussée" if la and tr._expose(trou) else ""])
		_verifier(la, "%s : rien à creuser, à %.1f m du bord (roi en %s, fil %d sur %d, %s)" % [nom, tr.loin_de(e), joueur.global_position, int(h.guide._s), h.guide.chemin.size(), "" if la else _contre_quoi()])
		if la:
			_verifier(absf(trou.y - joueur.global_position.y) < 1.2, "%s : le trou est à %.1f m de haut" % [nom, trou.y - joueur.global_position.y])


func _balade(nom: String, de: Vector3, vers: Vector3, bruit: float, precision: float) -> void:
	var chez_lui := joueur.global_position
	var trajet := Chemin.trouver(de, vers)
	_verifier(trajet.size() > 2, "%s : pas de chemin" % nom)
	_sortir(trajet, bruit, precision)
	_verifier(await _jusqua(func() -> bool: return p.parti, 12.0), "%s : le roi ne rejoint pas le joueur" % nom)
	var ecarts := PackedFloat32Array()
	var noirs := 0
	var noir := false
	var fait := 0.0
	var avant := joueur.global_position
	var lent := 0.0
	var immobile := 0.0
	var dernier := joueur.global_position
	var depuis := 0
	while not m.arrive() and depuis < 60 * 900:
		depuis += 1
		m.avancer(1.0 / 60.0)
		var debut := Time.get_ticks_usec()
		await t.get_tree().process_frame
		lent = maxf(lent, (Time.get_ticks_usec() - debut) / 1000.0)
		if p._en_transport and not noir:
			noirs += 1
		noir = p._en_transport
		if depuis % 30 == 0:
			ecarts.append(_loin())
			var pas := Vector2(joueur.global_position.x - avant.x, joueur.global_position.z - avant.z).length()
			if not noir and pas < 15.0:
				fait += pas
			avant = joueur.global_position
			immobile = immobile + 0.5 if joueur.global_position.distance_to(dernier) < 1.5 else 0.0
			if immobile == 0.0:
				dernier = joueur.global_position
			_verifier(immobile < 25.0, "%s : le roi reste planté en %s, le joueur est en %s" % [nom, joueur.global_position, m.ou()])
			if immobile >= 25.0:
				break
	ecarts.sort()
	var milieu := ecarts[ecarts.size() / 2]
	var loin := ecarts[int(ecarts.size() * 0.95)]
	print("%s : %.0f m, écart %.1f m (95 %% sous %.1f), %d écran noir, le roi a fait %.0f m, compté %.0f m" % [nom, m.fait, milieu, loin, noirs, fait, p.metres])
	_verifier(milieu < 9.0 + bruit and loin < 22.0 + 2.0 * bruit, "%s : le roi est loin du joueur (%.0f m, %.0f au pire)" % [nom, milieu, loin])
	_verifier(noirs <= 1, "%s : %d écrans noirs" % [nom, noirs])
	_verifier(fait < m.fait * 1.5 + 30.0, "%s : le roi danse d'une rue à l'autre (%.0f m pour %.0f)" % [nom, fait, m.fait])
	_verifier(absf(p.metres - m.fait) < m.fait * 0.25 + 15.0, "%s : %.0f m comptés pour %.0f" % [nom, p.metres, m.fait])
	# Rien de tout cela n'est écrit.
	h.sauvegarder()
	var e := Parties.lire(h.fichier)
	var ou: Array = e.get("position", [0.0, 0.0, 0.0])
	_verifier(Vector2(ou[0], ou[2]).distance_to(Vector2(chez_lui.x, chez_lui.z)) < 1.0, "%s : la sauvegarde garde la place du joueur (%s)" % [nom, ou])
	_verifier(e["fiche"]["lieu"] == "En promenade", "la fiche dit où est le joueur : %s" % e["fiche"]["lieu"])
	p.finir()
	_verifier(await _jusqua(func() -> bool: return not p.prive(), 6.0), "%s : la promenade ne finit pas" % nom)
	_verifier(joueur.global_position.distance_to(chez_lui) < 3.0, "%s : le roi n'est pas rentré (%s au lieu de %s)" % [nom, joueur.global_position, chez_lui])
	_verifier(not Promenade.treve and joueur.meneur == null and not joueur.bloque, "%s : il reste quelque chose de la promenade" % nom)


## Le tram, l'arrêt, un écho, la sortie de la carte, le joystick, la poche.
func _imprevus() -> void:
	_sortir(Chemin.trouver(_dans_la_rue(35, -42), _dans_la_rue(-172, 146)))
	await _jusqua(func() -> bool: return p.parti, 12.0)
	await _jusqua(func() -> bool: return false, 20.0)
	# Arrêté devant une vitrine : le roi ne danse pas.
	m.partir(PackedVector3Array([Vector3(m.ou().x, 0, m.ou().y), Vector3(m.ou().x + 0.01, 0, m.ou().y)]))
	await _jusqua(func() -> bool: return false, 8.0)
	var pose := joueur.global_position
	await _jusqua(func() -> bool: return false, 25.0)
	_verifier(joueur.global_position.distance_to(pose) < 4.0, "à l'arrêt, le roi a fait %.1f m" % joueur.global_position.distance_to(pose))
	# Le joystick : il tourne autour du joueur, au bout de sa laisse.
	var depart := joueur.global_position
	Input.action_press(&"avant")
	await _jusqua(func() -> bool: return false, 14.0)
	Input.action_release(&"avant")
	_verifier(joueur.global_position.distance_to(depart) > 3.0, "en promenade, le joystick ne mène plus le roi")
	_verifier(_loin() < Promenade.LAISSE["dehors"] + 22.0, "le roi s'en va sans le joueur (%.0f m)" % _loin())
	# Un écho, une fois : on n'y croit pas.
	var ou := m.ou()
	m.aller(ou + Vector2(150, 0))
	await _jusqua(func() -> bool: return false, 1.2)
	m.aller(ou)
	await _jusqua(func() -> bool: return false, 4.0)
	_verifier(p.vrai.distance_to(ou) < 40.0, "un écho emmène le roi à %.0f m" % p.vrai.distance_to(ou))
	# Le tram : le roi se repose, puis repart d'où l'on descend.
	m.partir(PackedVector3Array([Vector3(ou.x, 0, ou.y), Vector3(ou.x, 0, ou.y + 420.0)]))
	m.allure = 9.0
	_verifier(await _jusqua(func() -> bool: return p.roule, 25.0), "à trente à l'heure, le roi court encore")
	await _jusqua(m.arrive, 60.0)
	m.allure = 1.3
	m.partir(Chemin.trouver(_au_sol(m.ou().x, m.ou().y), _au_sol(m.ou().x + 90.0, m.ou().y)))
	_verifier(await _jusqua(func() -> bool: return p.en_route(), 40.0), "descendu du tram, le roi ne revient pas")
	_verifier(_loin() < 60.0, "le roi est descendu au mauvais arrêt (%.0f m)" % _loin())
	# Plus de satellites : il attend. Puis loin de la carte : on le dit, et l'on attend aussi.
	m.muet = true
	await _jusqua(func() -> bool: return false, 6.0)
	_verifier(p.satellite.etat == Satellite.CHERCHE, "sans satellites, le téléphone croit savoir où il est")
	m.muet = false
	# La poche : l'écran est noir, la promenade continue, et l'on n'en sort pas d'une chiquenaude.
	p.en_poche()
	_verifier(p.poche.visible and t.get_viewport().disable_3d, "le téléphone n'est pas dans la poche")
	var doigt := InputEventScreenTouch.new()
	doigt.pressed = true
	doigt.position = Vector2(300, 300)
	p.poche._input(doigt)
	await _images(20)
	_verifier(p.poche.visible, "un effleurement sort le téléphone de la poche")
	t.principal._retour()
	_verifier(p.poche.visible, "le bouton Retour sort le téléphone de la poche")
	await _images(80)
	_verifier(not p.poche.visible and not t.get_viewport().disable_3d, "on n'arrive plus à sortir le téléphone de la poche")
	p.finir()
	await _jusqua(func() -> bool: return not p.prive(), 6.0)
	_sortir(PackedVector3Array([Vector3(-6000, 0, -3000), Vector3(-5900, 0, -3000)]))
	_verifier(await _jusqua(func() -> bool: return p.hors > 0.0, 15.0), "à six kilomètres de la carte, le roi part quand même")
	_verifier(not p.parti and not p.en_route(), "hors de la carte, la promenade se croit en route")
	# Ce qui se tait pendant ce temps : le guet, les vols, les armes, la faim.
	h.survie.tranquille = false
	var faim: float = h.survie.faim
	h.survie.guet.signaler(3)
	await _images(120)
	_verifier(h.survie.guet.niveau == 0 and h.survie.faim == faim and h.survie.equipement.interdit_ici() == "-", "la trêve ne tient pas")
	h.survie.tranquille = true


## « N'importe où » : le roi fait autant de pas que le joueur, le long du fil d'or, et s'arrête avec lui.
func _chez_soi() -> void:
	joueur.global_position = _dans_la_rue(35, -42) + Vector3(0, 0.1, 0)
	joueur.velocity = Vector3.ZERO
	t.principal.arriver()
	await _images(30)
	m = Marcheur.new()
	m.partir(PackedVector3Array([Vector3.ZERO, Vector3(1000, 0, 0)]))
	m.allure = 0.0001
	Promenade.faux_pas = func() -> Vector3: return Vector3(0, 9.8, 0)
	_verifier(p.commencer("partout"), "on ne peut pas marcher chez soi (%s)" % p.empechement())
	Engine.max_fps = 0
	_verifier(not p.prive() and p.en_route(), "chez soi, rien n'est à cacher et tout est prêt")
	h.guide.suivre({"cle": "tresor", "nom": "essai", "ou": _dans_la_rue(-172, 146), "icone": "couronne"})
	await _images(60)
	var depart := joueur.global_position
	await _jusqua(func() -> bool: return false, 3.0)
	_verifier(joueur.global_position.distance_to(depart) < 0.3, "sans un pas, le roi avance de %.1f m" % joueur.global_position.distance_to(depart))
	m.allure = 1.35
	Promenade.faux_pas = func() -> Vector3: return m.secousse(1.0 / 60.0)
	var long: int = h.guide.chemin.size()
	await _jusqua(func() -> bool: return false, 60.0)
	m.partir(PackedVector3Array([Vector3.ZERO, Vector3(0.001, 0, 0)]))
	await _jusqua(func() -> bool: return false, 3.0)
	var fait: float = long - (h.guide.chemin.size() - h.guide._s)
	print("chez soi : %.0f m comptés, %.0f m le long du fil, %d pas" % [p.metres, fait, p.podometre.total])
	_verifier(absf(p.metres - 81.0) < 9.0, "une minute de marche fait %.0f m" % p.metres)
	_verifier(absf(fait - p.metres) < 14.0, "le joueur a fait %.0f m, et le roi %.0f" % [p.metres, fait])
	var arret := joueur.global_position
	await _jusqua(func() -> bool: return false, 3.0)
	_verifier(joueur.global_position.distance_to(arret) < 0.3, "le joueur s'est arrêté, pas le roi")
	h.sauvegarder()
	var ou: Array = Parties.lire(h.fichier)["position"]
	_verifier(Vector2(ou[0], ou[2]).distance_to(Vector2(arret.x, arret.z)) < 1.0, "chez soi, la place du roi doit se garder")
	_verifier(not (Parties.lire(h.fichier)["guide"] as Dictionary).has("vise"), "le but d'une chasse ne se garde pas dans le guide")


# --- Les chasses -----------------------------------------------------------------------------------------------------

## La chasse du mail, dehors, de bout en bout : la rencontre, une erreur, la bonne réponse, la récompense, la sauvegarde.
func _chasse() -> void:
	tr.metres = 0.0
	tr.faits.erase("rencontre")
	var c: Dictionary = tr.chasses["mail"]
	var bourse: int = h.survie.argent
	var avant: Dictionary = h.squats.remise.duplicate()
	var debut := _place(c, 0) + Vector2(-60, 0)
	m = Marcheur.new()
	m.bruit = 3.0
	m.aller(debut)
	Satellite.faux = m.releve
	Promenade.faux_pas = func() -> Vector3: return m.secousse(1.0 / 60.0)
	_verifier(tr.partir("mail", "dehors"), "la chasse ne commence pas")
	Engine.max_fps = 0
	_verifier(await _jusqua(func() -> bool: return h.dialogue.ouvert, 25.0), "l'énigme ne se dit pas")
	_verifier(h.dialogue.noeuds.has("enigme") and h.dialogue.noeuds["ouverture"]["qui"] == "Pixel", "ce n'est pas l'énigme (%s)" % [h.dialogue.noeuds.keys()])
	await _finir_de_parler()
	_verifier(tr.action() == "" and tr._trou.is_empty(), "on creuse à soixante mètres du but")
	for k: int in c["etapes"].size():
		var e: Dictionary = c["etapes"][k]
		_verifier(tr.rang("mail") == k and tr.etape() == e, "étape %d : on en est à %d" % [k, tr.rang("mail")])
		m.partir(Chemin.trouver(_au_sol(m.ou().x, m.ou().y), _au_sol(e["ou"][0], e["ou"][1])))
		m.allure = 1.5
		_verifier(await _jusqua(func() -> bool: return tr.action() == "creuser", 420.0), "étape %d : rien à creuser, à %.0f m du but" % [k, tr.loin_de(e)])
		m.aller(m.ou())
		_verifier(h._action == "creuser" or await _jusqua(func() -> bool: return h._action == "creuser", 2.0), "le bouton ne propose pas de creuser (%s)" % h._action)
		_verifier(h.agir() and h.occupe(), "creuser ne fait rien")
		_verifier(await _jusqua(func() -> bool: return h.dialogue.ouvert, 15.0), "étape %d : La Serrure ne dit rien" % k)
		_verifier(is_instance_valid(tr._coffret) and tr._coffret.is_visible_in_tree(), "étape %d : pas de coffret" % k)
		await _repondre(k)
		_verifier(await _jusqua(func() -> bool: return tr.rang("mail") == k + 1 or tr.chasse == "", 6.0), "étape %d : elle ne se franchit pas" % k)
	_verifier(tr.finies.get("mail") == 2 and tr.coffres() == 1 and tr.chasse == "", "la chasse finie ne se note pas (%s)" % tr.finies)
	_verifier(h.survie.argent == bourse + 1500, "la bourse : %d au lieu de %d" % [h.survie.argent, bourse + 1500])
	_verifier(int(h.squats.remise.get("maillet", 0)) == int(avant.get("maillet", 0)) + 1, "le maillet n'est pas dans la remise")
	_verifier(tr.metres > 200.0, "%.0f m marchés dans la chasse" % tr.metres)
	# On sauvegarde, on relit : tout est là, sauf l'endroit où est le joueur.
	h.sauvegarder()
	var e := Parties.lire(h.fichier)
	var s: Dictionary = e["tresors"]
	_verifier(Parties.filtrer(e).has("tresors"), "les trésors ne passent pas d'un appareil à l'autre")
	tr.charger({})
	_verifier(tr.coffres() == 0, "un nouveau règne a déjà des trésors")
	tr.charger(s)
	_verifier(tr.finies == {"mail": 2} and absf(tr.metres - float(s["metres"])) < 1.0 and tr.faits.has("rencontre"), "la partie relue a perdu des trésors (%s)" % [tr.etat()])
	# Une partie venue d'ailleurs, écrite de travers.
	tr.charger({"chasse": 12, "franchies": {"cite": "dxp", "mail": "zzz", "gare": "ddddddd", "rien": "d"}, "finies": {"cite": "oui", "doutre": 9.0}, "petits": [], "metres": "loin", "faits": 3})
	_verifier(tr.franchies == {"cite": "dxp"} and tr.finies == {"doutre": 2} and tr.metres == 0.0 and tr.chasse == "", "une partie de travers passe (%s)" % [tr.etat()])
	# Par dérogation, puis de loin : la chasse avance, sans la médaille.
	tr.charger({})
	p.finir()
	await _jusqua(func() -> bool: return not p.prive(), 6.0)
	joueur.global_position = _dans_la_rue(35, -42) + Vector3(0, 0.1, 0)
	m.aller(Vector2.ZERO)
	_verifier(tr.partir("doutre", "partout"), "la chasse ne commence pas de chez soi")
	Engine.max_fps = 0
	_verifier(await _jusqua(func() -> bool: return h.dialogue.ouvert, 25.0), "de chez soi, l'énigme ne se dit pas")
	var la := _place(tr.chasses["doutre"], 0)
	var loin := Vector2(joueur.global_position.x, joueur.global_position.z).distance_to(la)
	_verifier(loin < 260.0 and loin > 25.0, "de chez soi, le roi commence à %.0f m de l'étape" % loin)
	await _finir_de_parler()
	_verifier(h.guide.vise.get("cle") == "tresor", "de chez soi, le fil d'or ne se tend pas (%s)" % h.guide.vise)
	tr._deroger()
	_verifier(await _jusqua(func() -> bool: return tr.rang("doutre") == 1, 20.0), "La Serrure ne déroge pas")
	_verifier(tr.franchies["doutre"] == "x", "une dérogation se note « %s »" % tr.franchies["doutre"])


func _place(c: Dictionary, k: int) -> Vector2:
	return Vector2(c["etapes"][k]["ou"][0], c["etapes"][k]["ou"][1])


## Se trompe autant de fois que possible à la première étape, une fois à la deuxième, jamais ensuite.
func _repondre(k: int) -> void:
	var erreurs := maxi(2 - k, 0)
	var d: CanvasLayer = h.dialogue
	var entendu := []
	for tour in 80:
		if not d.ouvert:
			break
		var n: Dictionary = d.noeuds[d.courant]
		var choix: Array = d._choix_de(n)
		entendu.append(d.courant)
		if choix.is_empty():
			d.avancer()
		else:
			_verifier(choix.size() == 3 - (maxi(2 - k, 0) - erreurs), "%d réponses proposées après %d erreurs" % [choix.size(), maxi(2 - k, 0) - erreurs])
			var i := 0
			for j in choix.size():
				if (choix[j]["vers"] == "juste") == (erreurs == 0):
					i = j
			erreurs -= 1 if erreurs > 0 else 0
			d.choisir(i)
		await _images(4)
	_verifier(entendu.has("juste") and entendu.has("vrai"), "la scène n'arrive pas au bout (%s)" % [entendu])
	_verifier(entendu.has("ligne0") == (k == 0), "la rencontre se joue mal à l'étape %d (%s)" % [k, entendu])


## Un petit trésor : on y va, on creuse, quelques pièces ; et le lendemain, trois autres.
func _petits() -> void:
	var l := tr.du_jour()
	_verifier(l.size() == 3 and tr.reste_du_jour() == l, "les petits trésors du jour : %s" % [l])
	var e: Dictionary = tr.textes["petits"][l[0]]
	var ici := Tresors.place(e)
	m = Marcheur.new()
	m.bruit = 2.0
	m.aller(ici)
	Satellite.faux = m.releve
	Promenade.faux_pas = func() -> Vector3: return m.secousse(1.0 / 60.0)
	_verifier(p.commencer("dehors"), "on ne sort pas")
	Engine.max_fps = 0
	_verifier(await _jusqua(func() -> bool: return tr.action() == "creuser", 30.0), "%s : rien à creuser (%s)" % [e["nom"], tr._trou])
	var bourse: int = h.survie.argent
	h.agir()
	_verifier(await _jusqua(func() -> bool: return l[0] in tr.petits["pris"] and not h.occupe(), 20.0), "%s : le petit trésor reste en terre" % e["nom"])
	_verifier(h.survie.argent > bourse + 100 and tr.reste_du_jour().size() == 2, "le petit trésor est vide")
	_verifier(await _jusqua(func() -> bool: return tr._trou.is_empty(), 6.0) and tr.action() == "", "le trou reste ouvert")
	tr.petits["jour"] = "2020-01-01"
	_verifier(tr.reste_du_jour().size() == 3, "le lendemain, il n'y a pas de nouveaux trésors")


# --- Le livre ------------------------------------------------------------------------------------------------------------

## La page « Marcher en vrai », dans toutes les tailles d'écran, et ses boutons.
func _livre() -> void:
	var aides := Menus.new()
	for cle in ["t", "h", "joueur"]:
		aides.set(cle, get(cle))
	aides.s = h.survie
	aides.livre = t.principal.menu
	aides.guide = h.guide
	m = Marcheur.new()
	m.aller(Vector2(35, -42))
	Satellite.faux = m.releve
	Promenade.faux_pas = func() -> Vector3: return m.secousse(1.0 / 60.0)
	for taille: Vector2i in Menus.ECRANS:
		t.get_window().size = taille
		tr.charger({})
		await _images(4)
		var page: Control = await aides._ouvrir("regne")
		_dans_la_page(page, "%s, le règne" % taille)
		await aides._presser(page, "Marcher en vrai")
		_verifier(page._promenade != null and aides._lu(page).contains("Le nez en l'air"), "%s : les règles ne se montrent pas" % taille)
		_dans_la_page(page, "%s, les règles" % taille)
		await aides._presser(page, "C'est promis")
		_dans_la_page(page, "%s, les chasses" % taille)
		var lu: String = aides._lu(page)
		for id: String in tr.chasses:
			_verifier(lu.contains(tr.chasses[id]["nom"]), "%s : « %s » manque" % [taille, tr.chasses[id]["nom"]])
		tr.charger({"finies": {"mail": 2, "cite": 1}, "franchies": {"doutre": "dd"}, "faits": {"regles": true}, "metres": 5230.0})
		page._promenade.choisie = "doutre"
		page._promenade.rafraichir()
		await _images(3)
		_dans_la_page(page, "%s, une chasse ouverte" % taille)
		lu = aides._lu(page)
		_verifier(lu.contains("étape 3 sur 4") and lu.contains("2 sur 8") and lu.contains("5,2 km") and lu.contains("Reprendre"), "%s : la page se trompe (%s)" % [taille, lu])
		t.principal.menu.fermer()
		await _images(30)
	# De la page des quêtes à celle-ci, puis dehors.
	var page: Control = await aides._ouvrir("quetes")
	page.montrer("tresors")
	await _images(3)
	_dans_la_page(page, "les chasses, dans les quêtes")
	await aides._presser(page, "Marcher en vrai")
	page = t.principal.menu._pages["regne"]
	_verifier(t.principal.menu.page == "regne" and page._promenade != null, "la page des quêtes ne mène pas à la promenade")
	page._promenade.choisie = "mail"
	page._promenade.rafraichir()
	await _images(3)
	await aides._presser(page, "Refaire")
	_verifier(not t.principal.menu.ouvert and p.en_cours() and p.facon == "dehors" and tr.chasse == "mail", "« Refaire » ne part pas (%s, %s)" % [p.facon, tr.chasse])
	Engine.max_fps = 0
	_verifier(await _jusqua(func() -> bool: return h.dialogue.ouvert, 25.0), "l'énigme ne se dit pas")
	await _finir_de_parler()
	# Le panneau « Où ? » et ses lignes.
	tr.ouvrir_le_panneau()
	await _images(4)
	_verifier(h.survie.ouvert, "le panneau « Où ? » ne s'ouvre pas")
	var panneau := ""
	for l: Node in h.survie.find_children("*", "", true, false):
		if l is RichTextLabel and l.is_visible_in_tree():
			panneau += l.get_parsed_text() + " | "
	panneau += aides._lu(h.survie)
	for mot in ["Un indice", "Donner sa langue au chat", "On ne peut pas y aller", "Les petits trésors du jour", "Dans la poche", "Rentrer"]:
		_verifier(panneau.contains(mot), "le panneau « Où ? » n'a pas « %s »" % mot)
	await aides._presser(h.survie, "Me guider")
	_verifier(not h.survie.ouvert and h.guide.vise.get("cle") == "tresor", "« Me guider » ne guide pas (%s)" % h.guide.vise)
	tr.ouvrir_le_panneau()
	await _images(4)
	await aides._presser(h.survie, "Arrêter")
	_verifier(await _jusqua(func() -> bool: return not p.en_cours() and not p.prive(), 8.0), "« Arrêter » n'arrête pas")
	_verifier(h.guide.vise.is_empty() and tr.chasse == "mail", "après la promenade, le fil reste, ou la chasse se perd")


## Rien ne sort de la page, et aucun mot n'est coupé.
func _dans_la_page(page: Control, quand: String) -> void:
	var cadre := page.get_global_rect().grow(2.0)
	for c: Control in page.find_children("*", "Control", true, false):
		if not c.is_visible_in_tree() or c.size.x < 1.0 or c.size.y < 1.0:
			continue
		var dans := false          # ce qui défile a le droit de dépasser
		var parent := c.get_parent()
		while parent != page and parent != null:
			dans = dans or parent is ScrollContainer
			parent = parent.get_parent()
		if dans:
			continue
		_verifier(cadre.encloses(c.get_global_rect()), "%s : « %s » sort de la page (%s, page %s)" % [quand, c.get("text") if c.get("text") else c.name, c.get_global_rect(), cadre])
