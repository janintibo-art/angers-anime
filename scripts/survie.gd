extends CanvasLayer
## Survie urbaine : faim, énergie, argent, sac, petits achats, revente et manche.
## Les articles, les prix et les répliques sont dans donnees/survie.json. L'état est gardé
## dans la sauvegarde de l'histoire (rubrique « survie »).
##
## I : ouvrir le sac. B : acheter ou vendre près d'un commerçant. G : tendre la main à un passant.
## L'arme portée est gérée par equipement.gd (R, clic gauche), les vols par larcin.gd (E),
## la police par guet.gd, les bagarres et l'impôt par bagarre.gd, les livraisons par trafic.gd,
## les bus, trams et taxis par transports.gd.
## Le mode tranquille (dans le sac) arrête la faim et la fatigue pour profiter de l'histoire.

const DONNEES := "res://donnees/survie.json"
const Sons := preload("res://scripts/sons.gd")
const Equipement := preload("res://scripts/equipement.gd")
const Larcin := preload("res://scripts/larcin.gd")
const Guet := preload("res://scripts/guet.gd")
const Bagarre := preload("res://scripts/bagarre.gd")
const Trafic := preload("res://scripts/trafic.gd")
const Transports := preload("res://scripts/transports.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
## Points perdus par seconde : environ 35 minutes de jeu pour un ventre vide.
const FAIM_PAR_S := 0.048
const FATIGUE_PAR_S := 0.022
const FATIGUE_COURSE := 0.20
const REPOS_DEBOUT := 0.15
const REPOS_BANC := 2.5
## Secondes avant qu'une poubelle se remplisse ou qu'un passant accepte de redonner.
const DELAI_POUBELLE := 420.0
const DELAI_MANCHE := 180.0
const DELAI_FONTAINE := 60.0
const PORTEE_MAIN := 2.4

var histoire: Node3D
var joueur: CharacterBody3D
var donnees := {}
var equipement: Equipement
var larcin: Larcin
var guet: Guet
var bagarre: Bagarre
var trafic: Trafic
var transports: Transports

# État sauvegardé. L'argent est compté en centimes.
var faim := 80.0
var energie := 90.0
var argent := 0
var sac := {}
var ecus_vendus := 0
var tranquille := false

var ouvert := false
var boutique := ""   # personnage chez qui l'on achète, ou vide pour le sac
var alea := RandomNumberGenerator.new()
var _temps := 0.0
var _poubelles := {}
var _passants := {}
var _fontaines := {}
var _passant: Object = null   # le passant à portée de main
var _prochaine_recherche := 0.0
var _alerte_faim := false
var _alerte_energie := false
var malaise := false      # évanoui ou menotté : plus aucune commande ne répond
var _a_annoncer := ""
var _jauge_faim: ProgressBar
var _jauge_energie: ProgressBar
var _bourse: Label
var _etat: VBoxContainer
var _aide: Label
var _bouton_sac: Button
var _bouton_action: Button
var _panneau: PanelContainer
var _titre: Label
var _liste: VBoxContainer
var _retour: Label
var _remplisseur := Callable()   # écrit le contenu du panneau ouvert
var _mode: Button
var _voile: ColorRect
var _etiquette: Label3D   # le nom du commerçant, caché pendant l'achat


func preparer(p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	histoire = p_histoire
	joueur = p_joueur
	layer = 21
	alea.randomize()
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))
	if lu is Dictionary:
		donnees = lu
	_interface()
	larcin = Larcin.new()
	add_child(larcin)
	larcin.preparer(self, histoire, joueur)
	equipement = Equipement.new()
	add_child(equipement)
	equipement.preparer(self, histoire, joueur)
	guet = Guet.new()
	add_child(guet)
	guet.preparer(self, histoire, joueur)
	bagarre = Bagarre.new()
	add_child(bagarre)
	bagarre.preparer(self, histoire, joueur)
	trafic = Trafic.new()
	add_child(trafic)
	trafic.preparer(self, histoire, joueur)
	transports = Transports.new()
	add_child(transports)
	transports.preparer(self, histoire, joueur)
	visible = false


# --- État et sauvegarde ---------------------------------------------------------

func etat() -> Dictionary:
	return {"faim": snappedf(faim, 0.1), "energie": snappedf(energie, 0.1), "argent": argent,
		"sac": sac, "ecus_vendus": ecus_vendus, "tranquille": tranquille,
		"arme": equipement.portee, "pris": larcin.pris, "dettes": larcin.dettes, "delits": larcin.delits,
		"trafic": trafic.etat_sauvegarde(), "transports": transports.etat_sauvegarde()}


## Une sauvegarde d'avant la v29 n'a pas cette rubrique : le roi reçoit alors sa bourse de départ.
func charger(s: Dictionary) -> void:
	faim = clampf(float(s.get("faim", 80.0)), 0.0, 100.0)
	energie = clampf(float(s.get("energie", 90.0)), 0.0, 100.0)
	argent = maxi(int(s.get("argent", 0)), 0)
	ecus_vendus = int(s.get("ecus_vendus", 0))
	tranquille = bool(s.get("tranquille", false))
	sac = {}
	var lu: Dictionary = s.get("sac", donnees.get("depart", {}))
	for id in lu:
		if not article(id).is_empty() and int(lu[id]) > 0:
			sac[id] = int(lu[id])
	larcin.pris = {}
	for id in (s.get("pris", {}) as Dictionary):
		larcin.pris[id] = String(s["pris"][id])
	larcin.dettes = {}
	for qui in (s.get("dettes", {}) as Dictionary):
		larcin.dettes[qui] = int(s["dettes"][qui])
	larcin.delits = maxi(int(s.get("delits", 0)), 0)
	trafic.charger(s["trafic"] if s.get("trafic") is Dictionary else {})
	transports.charger(s["transports"] if s.get("transports") is Dictionary else {})
	var arme := String(s.get("arme", ""))
	equipement.porter(arme if sac.has(arme) else "")


func article(id: String) -> Dictionary:
	return (donnees.get("articles", {}) as Dictionary).get(id, {})


static func euros(centimes: int) -> String:
	return "%d,%02d €" % [centimes / 100, centimes % 100]


func poids() -> float:
	var total := 0.0
	for id in sac:
		total += float(article(id).get("poids", 0.0)) * int(sac[id])
	return total


## Met un article dans le sac ; faux s'il est trop lourd.
func ajouter(id: String) -> bool:
	if poids() + float(article(id).get("poids", 0.0)) > float(donnees.get("poids_max", 12.0)):
		return false
	sac[id] = int(sac.get(id, 0)) + 1
	return true


func retirer(id: String) -> bool:
	if int(sac.get(id, 0)) <= 0:
		return false
	sac[id] = int(sac[id]) - 1
	if int(sac[id]) == 0:
		sac.erase(id)
	return true


## Première partie avec la survie : le roi découvre sa bourse.
func bienvenue() -> String:
	return String((donnees.get("alertes", {}) as Dictionary).get("bienvenue", "")) + ("" if _tactile() else "   (I : ouvrir le sac)")


# --- Actions ----------------------------------------------------------------------

func consommer(id: String) -> bool:
	var a := article(id)
	if String(a.get("categorie", "")) != "manger" or not retirer(id):
		return false
	faim = minf(faim + float(a.get("faim", 0.0)), 100.0)
	energie = minf(energie + float(a.get("energie", 0.0)), 100.0)
	Sons.jouer("boire" if id in ["eau", "cafe"] else "manger", -4.0)
	return true


func acheter(id: String) -> bool:
	var prix := int(article(id).get("prix", 0))
	if prix <= 0 or larcin.pris.has(id):
		return false
	if argent < prix:
		dire("Il manque %s." % euros(prix - argent))
		return false
	if not ajouter(id):
		dire("Le sac est trop lourd.")
		return false
	argent -= prix
	Sons.jouer("pieces", -8.0)
	if String(article(id).get("categorie", "")) == "arme":
		larcin.retirer_de_la_vitrine(id, "achat")
	return true


## Le collectionneur paie de moins en moins cher : le dixième écu d'un même roi intrigue moins.
func prix_revente(id: String) -> int:
	var valeur := int(article(id).get("valeur", 0))
	if id == "ecu":
		return maxi(int(valeur * pow(0.93, ecus_vendus)), 1500)
	return valeur


func vendre(id: String) -> bool:
	var prix := prix_revente(id)
	if prix <= 0 or not retirer(id):
		return false
	argent += prix
	if id == "ecu":
		ecus_vendus += 1
	Sons.jouer("pieces", -5.0)
	return true


## Fouille une poubelle : renvoie la phrase à afficher.
func fouiller(ou: Vector3) -> String:
	var f: Dictionary = donnees.get("poubelle", {})
	var cle := Vector2i(roundi(ou.x * 10.0), roundi(ou.z * 10.0))
	if _temps < float(_poubelles.get(cle, -1.0)):
		return String(f.get("deja", ""))
	_poubelles[cle] = _temps + DELAI_POUBELLE
	var choix: Array = f.get("trouve", [])
	var id := String(choix[alea.randi() % choix.size()]) if not choix.is_empty() else ""
	if id == "":
		return String(f.get("rien", ""))
	if not ajouter(id):
		return "Le sac est trop lourd pour : %s." % String(article(id)["nom"])
	return "%s\nTrouvé : %s." % [String(f.get("texte", "")), String(article(id)["nom"])]


## L'eau des fontaines est gratuite et redonne un peu d'énergie.
func desalterer(ou: Vector3) -> void:
	var cle := Vector2i(roundi(ou.x), roundi(ou.z))
	if _temps < float(_fontaines.get(cle, -1.0)):
		return
	_fontaines[cle] = _temps + DELAI_FONTAINE
	energie = minf(energie + 10.0, 100.0)


## Tend la main à un passant (objet Mobile de vie.gd). La réputation de Q03 aide un peu.
func mendier(passant: Object) -> bool:
	var f: Dictionary = donnees.get("manche", {})
	if passant == null:
		return false
	var cle := passant.get_instance_id()
	if _temps < float(_passants.get(cle, -1.0)):
		histoire.annoncer(String(f.get("deja", "")), 3.0)
		return false
	_passants[cle] = _temps + DELAI_MANCHE
	passant.pause = maxf(passant.pause, 4.0)
	var chance := clampf(0.5 + 0.03 * int(histoire.get("reputation")), 0.25, 0.8)
	var donne := alea.randf() < chance
	var phrases: Array = f.get("donne" if donne else "refuse", [])
	var phrase := String(phrases[alea.randi() % phrases.size()]) if not phrases.is_empty() else ""
	if donne:
		var don: int = [20, 50, 50, 100, 100, 200][alea.randi() % 6]
		argent += don
		phrase += "\n+ %s" % euros(don)
		Sons.jouer("pieces", -6.0)
	histoire.annoncer(phrase, 4.0)
	return donne


## Du temps passe d'un coup (attendre le bus, dormir dans le tram) : le ventre se creuse, les jambes
## se reposent, mais on ne s'évanouit pas pendant ce temps-là.
func laisser_passer(secondes: float) -> void:
	if tranquille:
		return
	faim = maxf(faim - FAIM_PAR_S * secondes, minf(faim, 5.0))
	energie = minf(energie + REPOS_DEBOUT * secondes, 100.0)


## Ventre vide et jambes coupées : l'écran s'assombrit, et le roi se réveille près de sa statue.
func _s_evanouir() -> void:
	malaise = true
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	var noir := create_tween()
	noir.tween_property(_voile, "color:a", 1.0, 0.9)
	await noir.finished
	guet.oublier(false)
	guet.vider()
	bagarre.disperser()
	argent -= argent / 4
	faim = maxf(faim, 30.0)
	energie = 45.0
	ajouter("quignon")
	# Au sud du centre, le Ralliement est trop loin : un passant l'assoit au prochain arrêt.
	var arret: String = await transports.secourir() if histoire.principal.dans_le_sud(joueur.global_position) else ""
	if arret == "":
		histoire.call("_au_reveil")
	joueur.velocity = Vector3.ZERO
	var alertes: Dictionary = donnees.get("alertes", {})
	histoire.annoncer(String(alertes.get("malaise", "")) if arret == "" else String(alertes.get("malaise_sud", "%s")) % arret, 7.0)
	var jour := create_tween()
	jour.tween_interval(0.6)
	jour.tween_property(_voile, "color:a", 0.0, 1.2)
	await jour.finished
	joueur.set("bloque", false)
	malaise = false
	histoire.sauvegarder()


func _process(delta: float) -> void:
	if histoire == null or not histoire.get("pret"):
		visible = false
		return
	var dialogue_ouvert: bool = histoire.dialogue.ouvert or histoire.epreuve.ouverte or histoire.journal.visible
	visible = not dialogue_ouvert
	_temps += delta
	if _temps >= _prochaine_recherche:
		_prochaine_recherche = _temps + 0.15
		_chercher_passant()
	if not dialogue_ouvert and not ouvert and not tranquille and not malaise and not joueur.get("camera_libre"):
		_depenser(delta)
	# Le ventre vide ou les jambes coupées, le roi ne court plus.
	joueur.set("essouffle", not tranquille and (faim <= 0.0 or energie < 10.0))
	_afficher()


func _depenser(delta: float) -> void:
	faim = maxf(faim - FAIM_PAR_S * delta, 0.0)
	var allure := Vector2(joueur.velocity.x, joueur.velocity.z).length()
	if joueur.get("assis"):
		energie = minf(energie + REPOS_BANC * delta, 100.0)
	elif joueur.get("passager"):
		pass
	elif allure < 0.3:
		energie = minf(energie + REPOS_DEBOUT * delta, 100.0) if faim > 0.0 else maxf(energie - FATIGUE_PAR_S * delta, 0.0)
	else:
		var perte := FATIGUE_COURSE if allure > 6.0 else FATIGUE_PAR_S
		energie = maxf(energie - perte * (2.0 if faim <= 0.0 else 1.0) * delta, 0.0)
	var alertes: Dictionary = donnees.get("alertes", {})
	if faim < 20.0 and not _alerte_faim:
		histoire.annoncer(String(alertes.get("faim", "")), 7.0)
	if energie < 20.0 and not _alerte_energie:
		histoire.annoncer(String(alertes.get("energie", "")), 5.0)
	_alerte_faim = faim < 20.0
	_alerte_energie = energie < 20.0
	# Le malaise n'arrive que dehors et à pied : jamais au milieu d'une scène du théâtre.
	if energie <= 0.0 and faim <= 0.0 and String(histoire.interieurs.get("dedans")) == "" and histoire.get("a_bord") == null:
		_s_evanouir()


# --- Interface --------------------------------------------------------------------

func _commercant() -> String:
	var id := String(histoire.get("proche"))
	return id if (donnees.get("boutiques", {}) as Dictionary).has(id) else ""


## Cherche le passant le plus proche, même si un banc ou une terrasse est plus près que lui.
func _chercher_passant() -> void:
	_passant = null
	var vie: Node = histoire.principal.get_node_or_null("Vie")
	if vie == null or String(histoire.interieurs.get("dedans")) != "" or histoire.get("a_bord") != null or joueur.get("camera_libre"):
		return
	var mieux := PORTEE_MAIN
	for m in vie.get("mobiles"):
		if m.sorte != "passant" or not (m.noeud as Node3D).visible:
			continue
		var d: float = (m.noeud as Node3D).global_position.distance_to(joueur.global_position)
		if d < mieux:
			mieux = d
			_passant = m


func _passant_proche() -> Object:
	return _passant


func _afficher() -> void:
	# L'aide (F1) occupe le même coin de l'écran.
	_etat.visible = not ouvert and not histoire.get("aide_voulue")
	_jauge_faim.value = faim
	_jauge_energie.value = energie
	_jauge_faim.modulate = Color(1.0, 0.45, 0.35) if faim < 20.0 else Color(1.0, 0.82, 0.45)
	_jauge_energie.modulate = Color(1.0, 0.45, 0.35) if energie < 20.0 else Color(0.55, 0.9, 0.6)
	_jauge_faim.get_parent().visible = not tranquille
	_jauge_energie.get_parent().visible = not tranquille
	_bourse.text = euros(argent)
	var action := ""
	if not ouvert and not malaise:
		if bagarre.proposition() != "":
			action = "G : " + bagarre.proposition()
		elif _commercant() != "":
			action = "B : acheter ou vendre"
		elif _passant_proche() != null and not bagarre.menacant():
			action = "G : tendre la main"
		elif transports.proposition() != "":
			action = "B : " + transports.proposition()
	var tactile := _tactile()
	_aide.visible = action != "" and not tactile
	_aide.text = action
	_bouton_action.visible = action != "" and tactile and not histoire.occupe()
	_bouton_action.text = action.substr(4, 1).to_upper() + action.substr(5) if action != "" else ""
	_bouton_sac.visible = tactile and not ouvert


func _tactile() -> bool:
	return Tactile.actif()


## Un bouton pour le téléphone, posé par les commandes tactiles : « rond » (diamètre, milieu depuis
## le coin en bas à droite), « barre » (la rangée du haut, rang depuis la droite) ou « etiquette ».
## Sur PC il reste caché et ne sert pas.
func bouton_tactile(sorte: String, texte: String, action: Callable, place: Variant = null) -> Button:
	var doigts := (histoire.get("principal") as Node).get("tactile") as CanvasLayer
	var b: Button
	if doigts == null:
		b = Button.new()
		b.text = texte
		b.pressed.connect(action)
		add_child(b)
	elif sorte == "rond":
		b = doigts.call("bouton_rond", texte, place[0], place[1], action)
	elif sorte == "barre":
		b = doigts.call("bouton_barre", texte, action, place)
	else:
		b = doigts.call("bouton_etiquette", action)
	b.visible = false
	return b


## Pose un cadre sous les jauges (la girouette du bus).
func sous_les_jauges(cadre: Control) -> void:
	_etat.add_child(cadre)


func ecarter(gauche: float) -> void:
	_etat.position.x = 16.0 + gauche


## Ce que ferait la touche G ou B ici, en minuscules ; vide s'il n'y a rien.
func seconde_action() -> String:
	return _aide.text.substr(4) if _aide.text != "" else ""


func _agir() -> void:
	if bagarre.accepter():
		return
	if _commercant() != "":
		ouvrir(_commercant())
	elif _passant_proche() != null and not bagarre.menacant():
		mendier(_passant_proche())
	else:
		transports.choisir_le_reveil()


## Ouvre le sac, ou la boutique d'un commerçant.
func ouvrir(chez := "") -> void:
	ouvrir_panneau(_remplir, chez)


## Ouvre le panneau de parchemin ; `remplir` y écrit avec titrer(), section() et ligne(), et sera
## rappelé par rafraichir() après chaque achat. Faux si l'écran est déjà pris.
func ouvrir_panneau(remplir: Callable, chez := "") -> bool:
	if ouvert or histoire.occupe() or not histoire.get("pret") or malaise:
		return false
	ouvert = true
	boutique = chez
	_remplisseur = remplir
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	_retour.text = ""
	_panneau.visible = true
	# Chez un commerçant, on le voit à gauche et son étal prend la droite de l'écran.
	_panneau.anchor_left = 0.40 if chez != "" else 0.2
	_panneau.anchor_right = 0.97 if chez != "" else 0.8
	histoire.call("_alleger", true)
	if chez != "":
		_cadrer_marchand(chez)
	Sons.jouer("papier", -4.0)
	if not OS.has_feature("mobile"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	rafraichir()
	return true


## Le commerçant de face, à gauche de l'écran. La caméra se place devant son comptoir,
## où que soit le roi (il disparaît le temps de l'achat pour ne pas boucher la vue).
func _cadrer_marchand(id: String) -> void:
	var n := histoire.pnj[id] as Node3D
	var fiche: Dictionary = histoire.donnees["pnj"][id]
	var haut := float(fiche.get("hauteur", 1.6))
	histoire.call("_cadrer", n, haut)
	var cam := histoire.get("camera_dialogue") as Camera3D
	if cam == null or not cam.current:
		return
	var angle := float(fiche.get("angle", 0.0))
	var devant := Vector3(-sin(angle), 0.0, -cos(angle))
	cam.global_position = n.global_position + devant * 2.3 + Vector3(0, haut * 1.12, 0)
	histoire.call("_tourner_vers", n, cam.global_position)
	cam.look_at(n.global_position + Vector3(0, haut * 0.88, 0))
	cam.global_rotate(Vector3.UP, -deg_to_rad(23.0))
	(joueur.get("corps_visuel") as Node3D).visible = false
	# Son nom est déjà en tête de l'étal ; au-dessus de lui, le panneau le couperait en deux.
	_etiquette = n.get_meta("etiquette") as Label3D
	_etiquette.visible = false


func fermer() -> void:
	if not ouvert:
		return
	ouvert = false
	boutique = ""
	_panneau.visible = false
	histoire.call("_alleger", false)
	(joueur.get("corps_visuel") as Node3D).visible = true
	if is_instance_valid(_etiquette):
		_etiquette.visible = true
	_etiquette = null
	var cam := histoire.get("camera_dialogue") as Camera3D
	if cam and cam.current:
		(joueur.get("camera") as Camera3D).current = true
	joueur.set("bloque", false)
	if not OS.has_feature("mobile"):
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	histoire.sauvegarder()


func dire(phrase: String) -> void:
	_retour.text = phrase
	Sons.dire_annonce(phrase)


func _vider_liste() -> void:
	for n in _liste.get_children():
		_liste.remove_child(n)
		n.queue_free()


## Réécrit le contenu du panneau ouvert.
func rafraichir() -> void:
	_vider_liste()
	_mode.visible = false
	_remplisseur.call()


func titrer(texte: String) -> void:
	_titre.text = texte


func _remplir() -> void:
	_mode.text = "Mode tranquille : %s" % ("oui" if tranquille else "non")
	_mode.visible = boutique == ""
	if boutique != "":
		var b: Dictionary = (donnees.get("boutiques", {}) as Dictionary).get(boutique, {})
		_titre.text = "%s\nBourse : %s" % [String(b.get("titre", "")), euros(argent)]
		if larcin.dettes.has(boutique):
			section("%s ne vous sert plus : l'arme n'a pas été payée." % String(histoire.donnees["pnj"][boutique]["nom"]))
			ligne("Dette", "Payer %s" % euros(int(larcin.dettes[boutique])), _payer_ici)
			return
		var vend: Array = (b.get("vend", []) as Array).filter(func(id): return not larcin.pris.has(id))
		if not vend.is_empty():
			section("À vendre")
		for id in vend:
			ligne("%s  %s" % [String(article(id)["nom"]), _effets(id)], "Acheter %s" % euros(int(article(id)["prix"])), _acheter_ici.bind(id))
		var achete: Array = b.get("achete", [])
		if not achete.is_empty():
			section("Vous pouvez y vendre")
			if b.has("mot"):
				ligne(String(b["mot"]), "", Callable())
			var rien := true
			for id in achete:
				if int(sac.get(id, 0)) > 0:
					rien = false
					ligne("%s  × %d" % [String(article(id)["nom"]), int(sac[id])], "Vendre %s" % euros(prix_revente(id)), _vendre_ici.bind(id))
			if rien:
				section("Rien dans votre sac ne l'intéresse.")
		return
	_titre.text = "Le sac du roi   %s / %.0f kg\nBourse : %s" % [("%.1f" % poids()).replace(".", ","), float(donnees.get("poids_max", 12.0)), euros(argent)]
	var categories: Dictionary = donnees.get("categories", {})
	for cat in categories:
		var ids := sac.keys().filter(func(id): return String(article(id).get("categorie", "")) == cat)
		if ids.is_empty():
			continue
		section(String(categories[cat]))
		for id in ids:
			var nom := "%s  × %d" % [String(article(id)["nom"]), int(sac[id])]
			if cat == "manger":
				ligne("%s  %s" % [nom, _effets(id)], "Consommer", _consommer_ici.bind(id))
			elif cat == "arme":
				var portee: bool = equipement.portee == id
				ligne("%s%s\n     %s" % [String(article(id)["nom"]), "  (à la ceinture)" if portee else "", String(article(id).get("texte", ""))],
						"Ranger" if portee else "Porter", _porter_ici.bind("" if portee else id))
			else:
				var ou := _acheteurs(id)
				var usage := String(article(id).get("usage", ""))
				ligne(nom + ("" if ou == "" else "\n     se revend chez %s" % ou), "Jeter" if usage == "" else usage,
						_jeter_ici.bind(id) if usage == "" else _utiliser_ici.bind(id))
	# Les objets de l'histoire ne pèsent rien et ne se jettent pas.
	var noms: Dictionary = histoire.donnees.get("objets", {})
	var quete := noms.keys().filter(func(cle): return histoire.objets.has(cle))
	if not quete.is_empty():
		section("Objets de l'histoire")
		for cle in quete:
			ligne(String(noms[cle]), "", Callable())
	if _liste.get_child_count() == 0:
		section("Le sac est vide.")


## Les commerçants qui rachètent cet article, pour savoir où aller.
func _acheteurs(id: String) -> String:
	var noms := PackedStringArray()
	var boutiques: Dictionary = donnees.get("boutiques", {})
	for qui in boutiques:
		if id in (boutiques[qui] as Dictionary).get("achete", []):
			var fiche: Dictionary = (histoire.donnees.get("pnj", {}) as Dictionary).get(qui, {})
			noms.append("%s (%s)" % [String(fiche.get("nom", qui)), String((boutiques[qui] as Dictionary).get("lieu", ""))])
	return " ou ".join(noms)


func _effets(id: String) -> String:
	var a := article(id)
	if a.has("faim"):
		return "(faim +%d, énergie +%d)" % [int(a["faim"]), int(a.get("energie", 0))]
	return "" if not a.has("texte") else "\n     %s" % String(a["texte"])


func section(texte: String) -> void:
	var l := Label.new()
	l.text = texte
	l.add_theme_font_size_override("font_size", 21)
	l.add_theme_color_override("font_color", Color(0.62, 0.22, 0.16))
	_liste.add_child(l)


func ligne(texte: String, bouton: String, action: Callable) -> void:
	var h := HBoxContainer.new()
	var l := Label.new()
	l.text = texte
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.add_theme_font_size_override("font_size", 21)
	l.add_theme_color_override("font_color", Color(0.20, 0.13, 0.10))
	h.add_child(l)
	if bouton != "":
		var b := Button.new()
		b.text = bouton
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(190, 60 if _tactile() else 46)
		b.add_theme_font_size_override("font_size", 19)
		b.pressed.connect(action)
		h.add_child(b)
	_liste.add_child(h)


func _acheter_ici(id: String) -> void:
	if acheter(id):
		dire("Acheté : %s." % String(article(id)["nom"]))
		if String(article(id).get("categorie", "")) == "arme" and equipement.portee == "":
			_porter_ici(id)
	rafraichir()


## Effets des dialogues qui touchent à la survie : « guet:… », « trafic:… » et « transport:… ». La
## phrase qui en sort attend la fin de la conversation (le bas de l'écran est caché pendant qu'on parle).
func effet(e: String) -> void:
	var m := e.split(":", true, 1)
	var phrase := ""
	match m[0]:
		"guet":
			phrase = guet.solder(m[1])
		"trafic":
			phrase = trafic.effet(m[1])
		"transport":
			transports.effet(m[1])
	if phrase != "":
		_a_annoncer = phrase


func apres_dialogue() -> void:
	transports.apres_dialogue()
	if _a_annoncer != "":
		histoire.annoncer(_a_annoncer, 6.0)
		_a_annoncer = ""


## Conditions « survie:… » des dialogues.
func condition(nom: String) -> bool:
	match nom:
		"solvable":
			return argent >= guet.amende()
		"insolvable":
			return argent < guet.amende()
		"casier":
			return larcin.delits > 0
		"livraison", "prime":
			return trafic.etat == nom
		"prime_entiere":
			return trafic.etat == "prime" and trafic.perdues == 0
		"dette_griotte":
			return larcin.dettes.has("griotte")
		"griotte_payable":
			return larcin.dettes.has("griotte") and argent >= int(larcin.dettes["griotte"])
	return transports.condition(nom)


func _payer_ici() -> void:
	if larcin.payer(boutique):
		dire(larcin.call("_phrase", boutique, "paye"))
	else:
		dire("Il manque %s." % euros(int(larcin.dettes.get(boutique, 0)) - argent))
	rafraichir()


func _porter_ici(id: String) -> void:
	equipement.porter(id)
	Sons.jouer("rengainer", -8.0)
	if id == "":
		dire("L'arme est rangée dans le sac.")
	else:
		dire("À la ceinture : %s.%s" % [String(article(id)["nom"]), "" if _tactile() else "  R : dégainer.  Clic gauche : frapper."])
	histoire.call("_rafraichir")
	rafraichir()


## Les objets qui ne servent à rien, sauf à faire parler le roi : lire un manga, lancer un dé.
func _utiliser_ici(id: String) -> void:
	var a := article(id)
	if a.has("gorgee"):
		# La marchandise de Griotte : goûtée, elle n'est plus à vendre.
		if retirer(id):
			energie = minf(energie + float(a["gorgee"]), 100.0)
			trafic.perdre(1)
			Sons.jouer("boire", -4.0)
			dire(String((a["pages"] as Array)[alea.randi() % (a["pages"] as Array).size()]))
		rafraichir()
		return
	if a.has("jets"):
		# Échec critique, mauvais jet, bon jet, réussite critique.
		var n := alea.randi_range(1, 20)
		var rang := 0 if n == 1 else (3 if n == 20 else (1 if n <= 10 else 2))
		var titre: String = ["1. Échec critique !", str(n) + ".", str(n) + ".", "20. Réussite critique !"][rang]
		Sons.jouer("de", -6.0)
		dire("%s\n%s" % [titre, String((a["jets"] as Array)[rang])])
		return
	var pages: Array = a.get("pages", [""])
	Sons.jouer("papier", -4.0)
	dire(String(pages[alea.randi() % pages.size()]))


func _vendre_ici(id: String) -> void:
	var prix := prix_revente(id)
	if vendre(id):
		dire("Vendu %s." % euros(prix))
	rafraichir()


func _consommer_ici(id: String) -> void:
	if consommer(id):
		var mots: Array = donnees.get("repas", [""])
		dire(String(mots[alea.randi() % mots.size()]))
	rafraichir()


func _jeter_ici(id: String) -> void:
	if retirer(id):
		dire("Jeté : %s." % String(article(id)["nom"]))
	rafraichir()


func _changer_mode() -> void:
	tranquille = not tranquille
	dire("La faim et la fatigue sont arrêtées." if tranquille else "La faim et la fatigue comptent à nouveau.")
	rafraichir()


func _input(event: InputEvent) -> void:
	if histoire == null or not histoire.get("pret") or not (event is InputEventKey) or not event.pressed or event.echo:
		return
	var touche: int = event.physical_keycode
	if ouvert:
		if touche in [KEY_I, KEY_B, KEY_ESCAPE]:
			fermer()
			get_viewport().set_input_as_handled()
		return
	if histoire.occupe():
		return
	if touche == KEY_I:
		ouvrir()
	elif touche == KEY_B and _commercant() != "":
		ouvrir(_commercant())
	elif touche == KEY_B:
		transports.choisir_le_reveil()
	elif touche == KEY_G and not malaise:
		if not bagarre.accepter() and _passant_proche() != null and not bagarre.menacant():
			mendier(_passant_proche())


func _jauge(nom: String) -> ProgressBar:
	var h := HBoxContainer.new()
	var l := Label.new()
	l.text = nom
	l.custom_minimum_size.x = 86
	_ecrire(l, 18)
	h.add_child(l)
	var p := ProgressBar.new()
	p.custom_minimum_size = Vector2(170, 16)
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_habiller_barre(p)
	h.add_child(p)
	_etat.add_child(h)
	return p


## Barre arrondie sur fond sombre ; sa couleur se règle avec `modulate`.
func _habiller_barre(p: ProgressBar) -> void:
	p.show_percentage = false
	var fond := StyleBoxFlat.new()
	fond.bg_color = Color(0.08, 0.06, 0.14, 0.6)
	fond.set_corner_radius_all(7)
	var plein := StyleBoxFlat.new()
	plein.bg_color = Color.WHITE
	plein.set_corner_radius_all(7)
	p.add_theme_stylebox_override("background", fond)
	p.add_theme_stylebox_override("fill", plein)


func _ecrire(l: Label, taille: int) -> void:
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_outline_color", Color(0.1, 0.08, 0.2))
	l.add_theme_constant_override("outline_size", 7)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE


## Boutons couleur cuir, assortis au parchemin du sac et du journal.
static func theme_boutons() -> Theme:
	var t := Theme.new()
	for cas in [["normal", Color(0.45, 0.29, 0.17)], ["hover", Color(0.58, 0.38, 0.21)], ["pressed", Color(0.33, 0.20, 0.12)]]:
		var s := StyleBoxFlat.new()
		s.bg_color = cas[1]
		s.set_corner_radius_all(8)
		s.content_margin_left = 14
		s.content_margin_right = 14
		t.set_stylebox(cas[0], "Button", s)
	for c in ["font_color", "font_hover_color", "font_pressed_color"]:
		t.set_color(c, "Button", Color(1.0, 0.95, 0.84))
	return t


func _interface() -> void:
	var tactile := _tactile()
	_voile = ColorRect.new()
	_voile.color = Color(0.03, 0.02, 0.06, 0.0)
	_voile.set_anchors_preset(Control.PRESET_FULL_RECT)
	_voile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_voile)
	# Jauges et bourse en haut à gauche, sans fond, pour rester discrètes.
	_etat = VBoxContainer.new()
	_etat.position = Vector2(16, 12)
	_etat.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_etat)
	_jauge_faim = _jauge("Ventre")
	_jauge_energie = _jauge("Énergie")
	_bourse = Label.new()
	_ecrire(_bourse, 20)
	_etat.add_child(_bourse)
	_aide = Label.new()
	_ecrire(_aide, 22)
	_aide.anchor_right = 1.0
	_aide.anchor_top = 0.69
	_aide.anchor_bottom = 0.74
	_aide.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_aide)
	_bouton_action = bouton_tactile("etiquette", "", _agir)
	_bouton_sac = bouton_tactile("barre", "Sac", ouvrir, 2)
	_panneau = PanelContainer.new()
	_panneau.anchor_left = 0.2
	_panneau.anchor_right = 0.8
	_panneau.anchor_top = 0.08
	_panneau.anchor_bottom = 0.92
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.97, 0.93, 0.82)
	style.border_color = Color(0.40, 0.26, 0.16)
	style.set_border_width_all(5)
	style.set_corner_radius_all(10)
	style.set_content_margin_all(24)
	_panneau.add_theme_stylebox_override("panel", style)
	_panneau.theme = theme_boutons()
	_panneau.visible = false
	add_child(_panneau)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 10)
	_panneau.add_child(colonne)
	_titre = Label.new()
	_titre.add_theme_font_size_override("font_size", 26)
	_titre.add_theme_color_override("font_color", Color(0.20, 0.13, 0.10))
	colonne.add_child(_titre)
	var defile := ScrollContainer.new()
	defile.size_flags_vertical = Control.SIZE_EXPAND_FILL
	defile.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	colonne.add_child(defile)
	_liste = VBoxContainer.new()
	_liste.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_liste.add_theme_constant_override("separation", 8)
	defile.add_child(_liste)
	_retour = Label.new()
	_retour.add_theme_font_size_override("font_size", 20)
	_retour.add_theme_color_override("font_color", Color(0.25, 0.40, 0.25))
	colonne.add_child(_retour)
	var bas := HBoxContainer.new()
	bas.alignment = BoxContainer.ALIGNMENT_END
	bas.add_theme_constant_override("separation", 14)
	colonne.add_child(bas)
	_mode = Button.new()
	_mode.focus_mode = Control.FOCUS_NONE
	_mode.add_theme_font_size_override("font_size", 20)
	_mode.pressed.connect(_changer_mode)
	_mode.custom_minimum_size = Vector2(0, 60 if tactile else 46)
	bas.add_child(_mode)
	var b := Button.new()
	b.text = "Fermer"
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 20)
	b.custom_minimum_size = Vector2(130, 60 if tactile else 46)
	b.pressed.connect(fermer)
	bas.add_child(b)
