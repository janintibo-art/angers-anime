extends "res://scripts/recit.gd"
## L'ardoise du roi : une facture de 1455 au mur d'une gare oubliée, six kilomètres de draisine, et la plus grande chambre des
## ardoisières. Le roi doit dix-huit mille ardoises et cinq siècles d'intérêts. Il paie en corvées, il cherche un reçu, et il
## finit par effacer le mur. À côté : sept chats qui n'ont pas de profil, un fil, un lac où l'on dit « plouf ».
##
## Les textes : outils/dessous/textes_fonds.py. Les gens se tiennent où mineurs.gd les met. Ce qui est vrai : SOURCES.md.

const Mineurs := preload("res://scripts/mineurs.gd")
const Draisine := preload("res://scripts/draisine.gd")
const Fendre := preload("res://scripts/jeu_ardoise.gd")
const Fil := preload("res://scripts/jeu_fil.gd")
const Barque := preload("res://scripts/barque.gd")
const Bassicot := preload("res://scripts/bassicot.gd")
const Finale := preload("res://scripts/finale.gd")

const ETAPES := ["inconnu", "facture", "comptes", "corvees", "traversee", "quittance", "fini"]
## Tout ce qui est à elle sous la terre ; le reste est au royaume des rats.
const LIEUX := ["halte", "recette", "chambre", "asaphe", "g_halte", "g_fond", "g_vieux"]
const CHAMBRE := "s_chambre"
const CORVEES := ["fendre", "soupe", "echo"]
## Ce que la chambre reçoit du jour tant que des planches bouchent le puits.
const PENOMBRE := 0.07
## Et quand elles n'y sont plus : bien plus que l'atelier n'en a cuit. Les parois se renvoient le soleil jusqu'à la corniche.
const PLEIN_JOUR := 2.6
## À partir d'ici, vers l'est, on est au bout de la ligne : la ville s'arrête bien avant.
const AU_LOIN := 3000.0
## Un bloc fendu en quatre, c'est assez pour une croix.
const ASSEZ := 4
## À combien de pas un chat se laisse approcher : assez pour celui du toit, que l'on attrape de côté.
const MIAOU := 2.0
## De plus haut que cela, ce n'est plus une baignade.
const HAUT := 20.0
## Les salles où l'on n'arrive que par la Ligne du Fond, et ce que dure le trajet, en secondes.
const AU_BOUT := ["recette", "chambre", "asaphe"]
const TRAJET := 55.0
## La carte du livre s'arrête deux kilomètres avant les ardoisières : on recolle le bout de la ligne au bord de la feuille.
const RECOLLE := Vector3(-2760.0, 0.0, 0.0)
const AVEC_LES_SEMELLES := 1.25
## Où Blondine repose le roi, une fois repêché.
const TREMPE := Vector3(10.95, 0.0, -1.55)
## Un peu plus haut que le milieu de la facture, à partir du quai de la halte.
const FACTURE := 1.27
## Là-bas, le pavé est à trente-huit mètres au-dessus de la mer : la carte du relief ne va pas jusque-là.
const PAVE := 38.0

var draisine := "halte"        # dans quelle gare elle attend
var barque := "quai"           # et de quel côté de l'eau
var caisse := 0.0              # de combien le bassicot est descendu
var grand_jour := false        # la voûte vient de s'ouvrir : il fait jour quelle que soit l'heure en ville
var petit_jeu: Node = null     # celui qu'on est en train de jouer, pour la musique (sons.gd)

## Sauvegardé, avec l'étape et les faits.
var chats := {}                # numéro -> vrai
var ardoises := 0
var records := {"fendre": 0, "soupe": 0}
var ploufs := 0

var _haut := -INF              # d'où il tombe
var _siffle := false
var _soupe := 0                # ce qu'il en restait, pour cent


func _troupe() -> Troupe:
	return Mineurs.new()


func rang_de(e: String) -> int:
	return ETAPES.find(e)


func mots_des_etapes() -> Dictionary:
	return dessous.textes()["fonds"]["etapes"]


func _etape_changee() -> void:
	if dessous and dessous.morceaux:
		dessous.morceaux.parts[CHAMBRE] = PLEIN_JOUR if etape == "fini" else PENOMBRE


## Ce qu'il entre de soleil dans la chambre à cette heure-ci, de 0 à 1.
func soleil() -> float:
	var entre := clampf((float(dessous.morceaux.parts.get(CHAMBRE, PENOMBRE)) - 1.0) / (PLEIN_JOUR - 1.0), 0.0, 1.0)
	return entre * clampf(dessous.morceaux.force_jour.length() / sqrt(3.0), 0.0, 1.0)


func etat() -> Dictionary:
	return {"etape": etape, "faits": faits, "chats": chats.keys(), "ardoises": ardoises, "records": records, "ploufs": ploufs}


func charger(e: Dictionary) -> void:
	etape = String(e.get("etape", "inconnu"))
	if not etape in ETAPES:
		etape = "inconnu"
	chats = {}
	for k in e.get("chats", []):
		if Mineurs.CHATS.has(int(k)):
			chats[int(k)] = true
	ardoises = int(e.get("ardoises", 0))
	for k: String in records:
		records[k] = int((e.get("records", {}) as Dictionary).get(k, 0))
	ploufs = int(e.get("ploufs", 0))
	_relire_les_faits(e)
	_remettre_en_place()
	_chausser()


## La draisine rentre à la halte, la barque au quai, la caisse en haut.
func _remettre_en_place() -> void:
	draisine = "halte"
	barque = "quai"
	caisse = 0.0
	grand_jour = false


## Les semelles de corde que Séraphin a tressées en riant.
func _chausser() -> void:
	joueur.escalade.adresse = AVEC_LES_SEMELLES if faits.has("titre") else 1.0


# --- Ce que la troupe demande (mineurs.gd) ----------------------------------------------------------------------------------------

func corvees_faites() -> Array:
	return CORVEES.filter(func(c: String) -> bool: return faits.has("corvee/" + c))


## Il revient avec la quittance : tout le monde est devant la grande ardoise.
func on_se_rassemble() -> bool:
	return etape == "quittance"


# --- Où il est ---------------------------------------------------------------------------------------------------------------------

## Est-ce au bout de la ligne ?
static func au_loin(ou: Vector3) -> bool:
	return ou.x > AU_LOIN and ou.y > 400.0


## Le même point sur la carte du livre.
static func sur_la_carte(ou: Vector3) -> Vector3:
	return ou + RECOLLE if au_loin(ou) else ou


## Le roi connaît la ligne : il y est allé, ou il est sur le point d'y aller.
func ligne_connue() -> bool:
	return rang() >= rang_de("comptes")


## La mine en morceaux, que l'on relie par une machine : 0 la ville et la halte, 1 la corniche, 2 le quai, 3 l'autre rive, 4 le
## pilier d'Edmond ; et 5, l'escalier de la paroi, d'où l'on va sur ses pieds à la corniche comme au quai.
func _zone(ou: Vector3) -> int:
	if not au_loin(ou):
		return 0
	var q: Vector3 = dessous.repere_de("chambre").affine_inverse() * ou
	if q.x > 58.0:
		return 3
	if q.x > 13.5 and q.z > 12.9 and q.y < -0.6 and q.y > -40.6:
		return 5
	if q.y < -20.0 and q.x > 0.0:
		return 2
	return 4 if q.x > 43.0 and absf(q.z + 2.0) < 4.5 and q.y > -4.0 else 1


## Où aller d'abord quand le but est de l'autre côté d'une machine : {"lieu", "place"}, ou rien si l'on peut y aller à pied.
func relais(ici: Vector3, but: Vector3) -> Dictionary:
	var de := _zone(ici)
	var a := _zone(but)
	if de == a or (de == 5 and a in [1, 2]) or (a == 5 and de in [1, 2]):
		return {}
	var porte := ["chambre", "bassicot"]
	match de:
		0: porte = ["halte", "draisine"]
		1, 5:
			if a == 0:
				porte = ["recette", "draisine"]
			elif a == 4:
				porte = ["chambre", "fil"]
			elif de == 5:
				porte = ["chambre", "barque"]
		2: porte = ["chambre", "barque" if a == 3 else "bassicot_bas"]
		3: porte = ["chambre", "barque_retour"]
		4: porte = ["chambre", "fil_retour"]
	return {"lieu": porte[0], "place": Mineurs.repere("s_" + porte[0], porte[1]).origin}


## Où l'histoire attend le roi, pour le fil d'or (guide.gd) ; rien quand elle est finie. Des corvées, la plus proche.
func but() -> Dictionary:
	var l: Array = {"inconnu": ["halte", "facture"], "facture": ["halte", "draisine"], "comptes": ["chambre", "honorine"], "traversee": ["asaphe", "devant"], "quittance": ["chambre", "honorine"]}.get(etape, [])
	if etape == "corvees":
		var d := INF
		for c: Array in [["fendre", "seraphin"], ["soupe", "blondine"], ["echo", "chaire"]]:
			var e := Mineurs.repere(CHAMBRE, c[1]).origin.distance_to(joueur.global_position)
			if not faits.has("corvee/" + c[0]) and e < d:
				d = e
				l = ["chambre", c[1]]
		if l.is_empty():
			l = ["chambre", "honorine"]
	if l.is_empty():
		return {}
	var place := Mineurs.repere("s_" + l[0], l[1]).origin
	return {"cle": "fonds", "nom": objectif(), "ou": dessous.tampons.ou(dessous.PREMIERE), "icone": "fleche", "porte": false, "lieu": l[0], "place": place}


## Ce qu'il reste à faire, en une ligne.
func objectif() -> String:
	if etape == "corvees" and corvees_faites().size() == CORVEES.size():
		return String(_effets("fonds_corvees_faites")[0])
	return String(mots_des_etapes()[etape]["objectif"])


# --- À chaque instant ----------------------------------------------------------------------------------------------------------------

func regarder(place: Dictionary) -> void:
	if _affaire:
		return
	cour.suivre(joueur.global_position)
	if occupe() or histoire.occupe() or place.is_empty() or not joueur.is_on_floor():
		return
	match String(place["nom"]):
		"halte":
			if etape == "inconnu" and _pres_du_point("halte", "facture", 2.3):
				_lire_la_facture()
		"chambre":
			if not faits.has("vue"):
				_la_grande_vue()
			elif etape in ["comptes", "quittance"] and _pres_de("honorine", 3.6) and _scene_due("honorine") != "":
				parler("honorine")


func _pres_du_point(lieu: String, point: String, portee: float) -> bool:
	return Mineurs.repere("s_" + lieu, point).origin.distance_to(joueur.global_position) < portee


func changer_de_lieu(place: Dictionary) -> void:
	if place["nom"] == "chambre" and etape == "fini" and not faits.has("soleil"):
		faits["soleil"] = 1
		_dire("fonds_soleil")


## Le roi s'en va : chaque machine retourne à sa place.
func partir() -> void:
	cour.vider()
	_remettre_en_place()
	_siffle = false


func _process(delta: float) -> void:
	if _affaire or dessous == null or not dessous.dedans() or not cour.choses.has("bassicot"):
		return
	# Le bassicot attend toujours du côté où est le roi.
	var zone := _zone(joueur.global_position)
	var voulu := caisse if zone == 5 else (-Mineurs.PLAGE if zone == 2 else 0.0)
	if caisse != voulu:
		caisse = move_toward(caisse, voulu, delta * 9.0)
		(cour.choses["bassicot"] as Node3D).global_transform = cour.place_du_bassicot(caisse)
		cour.tendre_la_corde()


func _dire(cle: String) -> bool:
	var phrase := Repliques.tirer("fonds/" + cle, _effets(cle), true)
	_annoncer(phrase)
	return phrase != ""


func _a_encore(cle: String) -> bool:
	return not Repliques.epuisee("fonds/" + cle, _effets(cle))


# --- La première fois qu'il voit la chambre ----------------------------------------------------------------------------------------------

func _la_grande_vue() -> void:
	faits["vue"] = 1
	_prendre_la_main()
	var r: Transform3D = dessous.repere_de("chambre")
	_oeil.far = 240.0
	_oeil.fov = 64.0
	_oeil.global_position = (joueur.get("camera") as Camera3D).global_position
	_oeil.look_at(r * Vector3(56, 3, 0))
	_oeil.current = true
	_tourner_le_roi(r * Vector3(50, 0, 0))
	joueur.call("geste", "regarder")
	# On passe par-dessus son épaule, et l'on avance jusqu'au bord. Le noir a des étoiles.
	_annoncer(String(_effets("fonds_grande_vue")[0]))
	_parole = true
	var de := _oeil.global_position
	var tw := create_tween()
	tw.tween_method(func(u: float) -> void:
		_oeil.global_position = de.lerp(r * Vector3(11.4, 3.3, 3.4), smoothstep(0.0, 1.0, u))
		_oeil.look_at(r * Vector3(56, lerpf(3.0, -3.0, u), 0)), 0.0, 1.0, 5.4)
	await tw.finished
	await get_tree().create_timer(0.7).timeout
	# D'en bas, au ras du lac : la petite lumière, tout là-haut, c'est lui.
	_mettre_le_roi(r * Vector3(12.7, 0, 1.6), r.basis.x)
	joueur.call("geste", "vertige", 0.5)
	_annoncer(String(_effets("fonds_vertige")[0]))
	tw = create_tween()
	tw.tween_method(func(u: float) -> void:
		_oeil.global_position = r * Vector3(35.0 - 3.0 * u, -40.9, 6.5)
		_oeil.look_at(r * Vector3(14.0, lerpf(-39.0, -4.0, smoothstep(0.0, 0.8, u)), 1.6)), 0.0, 1.0, 6.0)
	await tw.finished
	await get_tree().create_timer(0.4).timeout
	_rendre_la_main()


# --- Se parler ---------------------------------------------------------------------------------------------------------------------------

func _scene_due(id: String) -> String:
	var l := []
	match id:
		"bielle":
			if etape == "facture":
				l = ["bielle_rencontre"]
		"honorine":
			l = {"comptes": ["honorine_rencontre"], "corvees": ["", "honorine_une", "honorine_deux", "honorine_compte"].slice(corvees_faites().size(), corvees_faites().size() + 1), "traversee": ["honorine_traversee"], "quittance": ["honorine_quittance"], "fini": ["honorine_fini"]}.get(etape, [])
		"seraphin", "blondine":
			if rang() >= rang_de("corvees"):
				l = [id + "_rencontre"]
				if faits.has("corvee/" + ("fendre" if id == "seraphin" else "soupe")):
					l.append(id + "_apres")
				if id == "seraphin" and chats.size() == Mineurs.CHATS.size():
					l.append("chats_fin")
		"edmond":
			l = ["edmond_rencontre"]
		"asaphe":
			if etape == "traversee":
				l = ["asaphe_rencontre"]
	for s: String in l:
		if s != "" and not faits.has("scene/" + s):
			return s
	return ""


## Tant que l'ardoise n'est pas effacée, on garde pour plus tard ce qui parle du soleil.
func _peut_causer(id: String, n: int) -> bool:
	return super(id, n) and rang() >= rang_de("corvees") and (etape == "fini" or n < int({"honorine": 0, "seraphin": 3, "blondine": 2, "edmond": 2}.get(id, 99)))


## Personne ne lui parle avant qu'Honorine lui ait dit ce qu'il doit ; sauf Bielle, qui n'attend jamais.
func a_dire(id: String) -> bool:
	if _scene_due(id) == "" and rang() < rang_de("corvees"):
		return false
	return super(id)


func _se_tourne(id: String) -> bool:
	return not id in ["edmond", "echo", "asaphe"]


func effet(nom: String) -> void:
	match nom:
		"facture", "corvees", "traversee", "quittance":
			_suites.append(passer_a.bind(nom))
		"draisine":
			_suites.append(_premier_trajet)
		"fendre":
			_suites.append(_fendre)
		"fil":
			_suites.append(_marcher_sur_le_fil.bind(true))
		"edmond":
			_suites.append(_poser_la_soupe)
		"echo_bien":
			Sons.jouer("jingle_bon", -9.0)
		"echo_fini":
			_suites.append(_faire_une_croix.bind("echo"))
		"finale":
			_suites.append(_effacer)
		"titre":
			faits["titre"] = 1
			histoire.objets["semelles"] = true
			_chausser()
			Sons.jouer("jingle_objet", -3.0)
		"chats":
			faits["chats"] = 1
			Sons.jouer("jingle_bon", -4.0)
		_:
			super(nom)


func _lire_la_facture() -> void:
	var p := Mineurs.repere("s_halte", "facture")
	_mettre_le_roi(p.origin, p.basis.z)
	_recit("facture")


## L'Écho ne parle pas à n'importe qui : une rencontre, trois questions, un accord, tout cela sans quitter la chaire.
func _appeler_l_echo() -> void:
	var l := []
	for s in ["echo_rencontre", "echo_question_1", "echo_question_2", "echo_question_3", "echo_accord"]:
		faits["scene/" + s] = 1
		l.append(dessous.textes()["scenes"][s])
	_ouvrir("echo", enchainer(l))


## Une corvée de faite : à l'autre bout de la corniche, une craie grince.
func _faire_une_croix(corvee: String) -> void:
	if faits.has("corvee/" + corvee):
		return
	faits["corvee/" + corvee] = 1
	_vus.erase("honorine")
	histoire.sauvegarder()
	await get_tree().create_timer(1.0).timeout
	Sons.jouer("jingle_quete", -4.0)
	_annoncer(String(_effets("fonds_croix")[corvees_faites().size() - 1]), 1.0)


# --- La caméra des conversations -----------------------------------------------------------------------------------------------------------

func _filmer(qui: String, noeud: Dictionary) -> void:
	if _scene == "echo" and qui == "L'Écho" and cour.gens.has("echo"):
		(cour.gens["echo"]["modele"] as Mineurs.Visage).mine(String(noeud.get("humeur", "")))
	if _scene == "" or joueur.get("camera_libre") or histoire.camera_dialogue == null or Casque.en_ville():
		return
	var c: Camera3D = histoire.camera_dialogue
	if _scene == "echo" and qui in ["L'Écho", ""] and cour.gens.has("echo"):
		# Trente mètres de vide entre eux : par-dessus l'épaule du roi, un mur qui a une bouche.
		var corps := joueur.get("corps_visuel") as Node3D
		var visage: Vector3 = (cour.gens["echo"]["noeud"] as Node3D).global_position
		var vers := (visage - joueur.global_position) * Vector3(1, 0, 1)
		vers = vers.normalized()
		c.fov = 40.0
		c.look_at_from_position(corps.global_position - vers * 2.1 + vers.cross(Vector3.UP) * 0.95 + Vector3(0, 2.05, 0), visage + Vector3(0, -3.2, 0))
		c.current = true
	elif _scene == "edmond" and qui in ["Edmond", ""]:
		var n: Node3D = cour.gens["edmond"]["noeud"]
		c.fov = 46.0
		c.look_at_from_position(n.global_transform * Vector3(1.30, 0.62, 1.20), n.global_transform * Vector3(0.0, 0.16, 0.0))
		c.current = true
	elif qui == "Mémé Asaphe":
		var n: Node3D = cour.gens["asaphe"]["noeud"]
		_cote = -_cote
		Cadreur.filmer(c, n.global_position + Vector3(0, float(cour.gens["asaphe"]["haut"]) - 0.2, 0), n.global_basis.z, 3.3, -0.25, 46.0, _cote, [[joueur.global_position, joueur.global_position + Vector3(0, 1.75, 0), 0.30]])
	elif _scene == "René" and etape == "inconnu" and (qui == "" or String(noeud.get("texte", "")).begins_with("«")):
		# Il lit : on lit avec lui, par-dessus son épaule droite.
		var p := Mineurs.repere("s_halte", "facture")
		Cadreur.filmer(c, p.origin + p.basis.z * 0.96 + Vector3(0, FACTURE, 0), -p.basis.z, 1.22, 0.10, 46.0, 1.0, [[joueur.global_position, joueur.global_position + Vector3(0, 1.75, 0), 0.30]])
	else:
		super(qui, noeud)


# --- Ce qu'il a sous la main ----------------------------------------------------------------------------------------------------------------

## Quelqu'un, ou un chat : le plus près des deux.
func proche(ici: Vector3) -> Array:
	var id := cour.proche(ici, a_dire)
	var k: int = cour.chat_proche(ici, MIAOU)
	var chat := ["chat", k] if k > 0 and (not chats.has(k) or _a_encore("chat_encore")) else []
	if id == "" or (not chat.is_empty() and loin_de(chat, ici) < loin_de(["gens", id], ici)):
		return chat
	return ["gens", id]


func _noeud_de(quoi: Array) -> Node3D:
	return cour.choses["chat_%d" % quoi[1]] if quoi[0] == "chat" else super(quoi)


func verbe_de(quoi: Array) -> String:
	match String(quoi[0]):
		"gens":
			return "parler " + _a_qui(cour.gens[quoi[1]]["nom"]) if cour.gens.has(quoi[1]) else ""
		"chat":
			return "caresser le chat"
	return ""


func aborder(quoi: Array) -> bool:
	match String(quoi[0]):
		"gens":
			return parler(quoi[1])
		"chat":
			_caresser(quoi[1])
			return true
	return false


func _caresser(k: int) -> void:
	var n: Node3D = cour.choses["chat_%d" % k]
	_tourner_le_roi(n.global_position)
	joueur.call("geste", "fouiller", 0.8)
	Sons.jouer("chat_plat", -4.0, randf_range(0.94, 1.08))
	var ronron := Sons.attacher("ronron", n, 3.0)
	if ronron:
		ronron.play()
		var tw := ronron.create_tween()        # il s'en va avec le chat, si le roi part avant
		tw.tween_interval(6.0)
		tw.tween_callback(ronron.queue_free)
	if chats.has(k):
		_dire("chat_encore")
		return
	chats[k] = true
	Sons.jouer("jingle_objet", -6.0)
	_annoncer(String(_effets("chat_%d" % k)[0]))
	if chats.size() == Mineurs.CHATS.size():
		_vus.erase("seraphin")
	histoire.sauvegarder()


func permis(lieu: String, point: String) -> bool:
	match point:
		"facture":
			return etape == "inconnu" or _reste(lieu, point)
		"draisine":
			return draisine == lieu if etape != "inconnu" else _a_encore("fonds_draisine_seule")
		"ardoise":
			return etape != "fini" and _reste(lieu, point)
		"billot", "fil":
			return rang() >= rang_de("corvees")
		"chaire":
			return rang() >= rang_de("corvees") and (not faits.has("corvee/echo") or _a_encore("echo_joue") or _a_encore("echo_las"))
		"barque":
			return barque == "quai" and (rang() >= rang_de("traversee") or _a_encore("fonds_barque_non"))
		"barque_retour":
			return barque == "rive"
		"banc", "bassicot", "bassicot_bas", "fil_retour":
			return true
	return _reste(lieu, point)


func examiner(lieu: String, point: String, ou: Vector3, angle: float) -> bool:
	var vers := Vector3(sin(angle), 0, cos(angle))
	if point == "banc":
		return _s_asseoir(ou, vers, "fonds_banc")
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-vers.x, -vers.z)
	match point:
		"facture":
			if etape == "inconnu":
				_lire_la_facture()
			else:
				_dire_du_lieu(lieu, point)
		"draisine":
			if etape == "inconnu":
				_dire("fonds_draisine_seule")
			elif etape == "facture":
				return parler("bielle")
			else:
				_prendre_la_draisine()
		"billot":
			if faits.has("scene/seraphin_rencontre"):
				_fendre()
			else:
				return parler("seraphin")
		"fil":
			if faits.has("scene/blondine_rencontre"):
				_marcher_sur_le_fil(true)
			else:
				return parler("blondine")
		"fil_retour":
			_marcher_sur_le_fil(false)
		"chaire":
			if not cour.gens.has("echo"):
				return false
			if not faits.has("corvee/echo"):
				_mettre_le_roi(ou, vers)
				_appeler_l_echo()
			elif _a_encore("echo_joue"):
				(cour.gens["echo"]["modele"] as Mineurs.Visage).mine("malice")
				joueur.call("geste", "regarder")
				_dire("echo_joue")
			else:
				_dire("echo_las")
		"bassicot", "bassicot_bas":
			_prendre_le_bassicot(point == "bassicot")
		"barque", "barque_retour":
			if rang() < rang_de("traversee"):
				joueur.call("geste", "fouiller", 1.0)
				_dire("fonds_barque_non")
			else:
				_traverser()
		_:
			_dire_du_lieu(lieu, point)
	return true


# --- Les petits jeux ----------------------------------------------------------------------------------------------------------------------------

## Le voile tombe, le jeu commence, il finit, le voile retombe. À l'appelant de remettre le roi quelque part et de relever le voile.
func _jouer_a(jeu: Node) -> int:
	_prendre_la_main()
	await dessous.interieurs._fondu(1.0, "")
	petit_jeu = jeu
	jeu.dessous = dessous
	add_child(jeu)
	jeu.preparer(histoire.logis, null)
	await dessous.interieurs._fondu(0.0, "")
	var r: int = await jeu.fini
	await dessous.interieurs._fondu(1.0, "")
	jeu.ranger()
	jeu.queue_free()
	petit_jeu = null
	return r


## Le roi est à ce point, et il est de nouveau à lui.
func _reprendre(lieu: String, point: String, demi_tour := false) -> void:
	var p := Mineurs.repere("s_" + lieu, point)
	await _revenir(p.origin, p.basis.z * (-1.0 if demi_tour else 1.0))


func _revenir(ou: Vector3, vers: Vector3) -> void:
	dessous.arriver_a(ou, vers)
	cour.suivre(joueur.global_position)
	_rendre_la_main()
	await dessous.interieurs._fondu(0.0, "")


func _premier_trajet() -> void:
	await _jouer_a(Draisine.new())
	draisine = "recette"
	etape = "comptes"
	_vus.clear()
	await _descendre_de_draisine()


## On descend du côté du quai, et l'on regarde vers la sortie.
func _descendre_de_draisine() -> void:
	var p := Mineurs.repere("s_" + draisine, "draisine")
	var sortie: Vector3 = dessous.ligne("g_fond" if draisine == "recette" else "g_halte")[0][0 if draisine == "recette" else -1]
	await _revenir(p.origin, (sortie - p.origin) * Vector3(1, 0, 1))


## Les fois d'après, Bielle connaît le chemin : un fondu, et l'on y est.
func _prendre_la_draisine() -> void:
	_prendre_la_main()
	var cle := "fonds_retour" if draisine == "recette" else "fonds_aller"
	var mot := Repliques.tirer("fonds/" + cle, _effets(cle), true)
	Sons.jouer("pompe", -4.0)
	Sons.dire_annonce(mot)
	await dessous.interieurs._fondu(1.0, mot)
	draisine = "halte" if draisine == "recette" else "recette"
	await get_tree().create_timer(0.8 + mot.length() / 24.0).timeout
	_descendre_de_draisine()


func _fendre() -> void:
	var jeu := Fendre.new()
	jeu.aide = mini(int(faits.get("graviers", 0)), 3)
	var n: int = await _jouer_a(jeu)
	ardoises += n if n > 1 else 0
	if n < ASSEZ:
		faits["graviers"] = int(faits.get("graviers", 0)) + 1
	var mieux: bool = n > int(records["fendre"])
	var premiere: bool = int(records["fendre"]) == 0
	records["fendre"] = maxi(n, records["fendre"])
	await _reprendre("chambre", "billot")
	var cle := "fendre_32" if n == 32 else ("fendre_16" if n == 16 else ("fendre_8" if n >= ASSEZ else "fendre_1"))
	if not _dire(cle):
		if mieux and not premiere:
			_annoncer(String(_effets("fendre_record")[0]) % n)
			Sons.jouer("jingle_bon", -5.0)
		else:
			var phrase := Repliques.tirer("fonds/fendre_encore", _effets("fendre_encore"), true)
			_annoncer(phrase % n if phrase != "" else "")
	histoire.sauvegarder()
	if n >= ASSEZ and not faits.has("corvee/fendre"):
		await get_tree().create_timer(5.5).timeout
		_faire_une_croix("fendre")


## `aller` : la soupe sur la tête, vers le pilier ; sinon, il rentre.
func _marcher_sur_le_fil(aller: bool) -> void:
	var jeu := Fil.new()
	jeu.aller = aller
	jeu.aide = mini(int(faits.get("chutes_du_fil", 0)), 5)
	_soupe = await _jouer_a(jeu)
	if _soupe < 0:
		faits["chutes_du_fil"] = int(faits.get("chutes_du_fil", 0)) + 1
		_compter_un_plouf()
		var ou: Vector3 = dessous.repere_de("chambre") * TREMPE
		await _revenir(ou, Mineurs.repere(CHAMBRE, "blondine").origin - ou)
		_dire("plouf")
		return
	if not aller:
		await _reprendre("chambre", "fil", true)
		return
	await _reprendre("chambre", "cabane")
	if _scene_due("edmond") != "":
		parler("edmond")
	elif _soupe > int(records["soupe"]):
		records["soupe"] = _soupe
		_annoncer(String(_effets("soupe_record")[0]) % _soupe)
		Sons.jouer("jingle_bon", -5.0)
	else:
		_dire("soupe_encore")


## La marmite est arrivée près du sabot gauche : une main sort, et goûte.
func _poser_la_soupe() -> void:
	records["soupe"] = maxi(_soupe, records["soupe"])
	Sons.jouer("soupe", -4.0)
	_dire("soupe_pleine" if _soupe >= 70 else ("soupe_moyenne" if _soupe >= 25 else "soupe_vide"))
	await get_tree().create_timer(5.5).timeout
	_faire_une_croix("soupe")


func _prendre_le_bassicot(descend: bool) -> void:
	var jeu := Bassicot.new()
	jeu.descend = descend
	jeu.parole = Repliques.tirer("fonds/bassicot", _effets("bassicot"), true)
	caisse = 0.0 if descend else -Mineurs.PLAGE
	await _jouer_a(jeu)
	caisse = -Mineurs.PLAGE if descend else 0.0
	_reprendre("chambre", "quai" if descend else "bassicot", not descend)


func _traverser() -> void:
	var jeu := Barque.new()
	jeu.aller = barque == "quai"
	jeu.soleil = etape == "fini"
	if not faits.has("lac") and not jeu.soleil:
		faits["lac"] = 1
		jeu.paroles = _effets("lac_aller")
	elif jeu.soleil and not faits.has("lac_soleil"):
		faits["lac_soleil"] = 1
		jeu.paroles = _effets("lac_soleil")
	elif _a_encore("lac_encore"):
		jeu.paroles = [Repliques.tirer("fonds/lac_encore", _effets("lac_encore"), true)]
	await _jouer_a(jeu)
	barque = "rive" if barque == "quai" else "quai"
	_reprendre("chambre", "barque_retour" if barque == "rive" else "barque", true)


# --- Plouf ------------------------------------------------------------------------------------------------------------------------------------------

func _compter_un_plouf() -> void:
	ploufs += 1
	Chronique.noter("ploufs")


## Quarante-deux mètres de vide, et de l'eau au bout : le roi ne se fait jamais mal, il se mouille.
func _physics_process(_delta: float) -> void:
	if _affaire or dessous == null or String(dessous.place.get("nom", "")) != "chambre" or not dessous.dedans():
		return
	var lac: Node3D = dessous.morceaux.lac(CHAMBRE)
	if lac == null:
		return
	var y := joueur.global_position.y
	if joueur.is_on_floor():
		if _siffle and _haut - y > HAUT:
			joueur.call("geste", "atterrir", 0.55)
			Sons.jouer("chute", 2.0)
			_dire("fonds_planches")
		_siffle = false
		_haut = y
		return
	_haut = maxf(_haut, y)
	if joueur.velocity.y < -11.0 and not _siffle:
		_siffle = true
		Sons.jouer("plongeon", -3.0)
	if y < lac.niveau - 0.35:
		_plonger(lac, _haut - lac.niveau)


func _plonger(lac: Node3D, chute: float) -> void:
	_siffle = false
	_prendre_la_main()
	joueur.set_physics_process(false)
	var ou := joueur.global_position
	var corps := joueur.get("corps_visuel") as Node3D
	corps.visible = false
	lac.eclabousser(ou, clampf(chute / 26.0, 0.30, 1.0))
	Sons.jouer("plouf", lerpf(-12.0, 0.0, clampf(chute / HAUT, 0.0, 1.0)))
	# La caméra ne plonge pas avec lui : elle reste au-dessus, à regarder les ronds.
	_oeil.far = 240.0
	_oeil.fov = 58.0
	var recul := ((joueur.get("camera") as Camera3D).global_position - ou) * Vector3(1, 0, 1)
	recul = recul.normalized() if recul.length() > 0.1 else Vector3.BACK
	_oeil.look_at_from_position(Vector3(ou.x, lac.niveau, ou.z) + recul * 5.5 + Vector3(0, 3.4, 0), Vector3(ou.x, lac.niveau + 0.6, ou.z))
	_oeil.current = true
	await get_tree().create_timer(1.9).timeout
	await dessous.interieurs._fondu(1.0, "")
	corps.visible = true
	joueur.set_physics_process(true)
	barque = "quai"
	_haut = -INF
	if chute > HAUT:
		_compter_un_plouf()
	await _reprendre("chambre", "quai")
	_dire("plouf" if chute > HAUT else "fonds_nage")


# --- L'ardoise effacée -----------------------------------------------------------------------------------------------------------------------------

func _effacer() -> void:
	await _jouer_a(Finale.new())
	etape = "fini"
	_vus.clear()
	Chronique.noter("dettes")
	cour.vider()
	var r: Transform3D = dessous.repere_de("chambre")
	dessous.arriver_a(r * Finale.ROI_AU_BORD, r.basis.x)
	cour.suivre(joueur.global_position)
	dessous.eclairer()
	_rendre_la_main()
	await dessous.interieurs._fondu(0.0, "")
	Sons.jouer("jingle_quete", -3.0)
	_annoncer(String(mots_des_etapes()["fini"]["histoire"]), 1.5)
