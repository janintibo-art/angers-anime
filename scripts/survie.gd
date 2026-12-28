extends CanvasLayer
## Survie urbaine : faim, énergie, argent, sac, habits, petits achats, revente et manche.
## Les articles, les prix et les répliques sont dans donnees/survie.json. L'état est gardé
## dans la sauvegarde de l'histoire (rubrique « survie »).
##
## Le sac s'ouvre dans le menu du roi (page_sac.gd). B : acheter ou vendre près d'un commerçant. G : tendre la main à un passant.
## L'arme portée est gérée par equipement.gd (R, clic gauche), les vols par larcin.gd (E),
## la police par guet.gd, les bagarres et l'impôt par bagarre.gd, les livraisons par trafic.gd,
## les bus, trams et taxis par transports.gd.
## Le mode tranquille (dans le menu du roi, page « Règne ») arrête la faim et la fatigue pour profiter de l'histoire.

const DONNEES := "res://donnees/survie.json"
const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const Equipement := preload("res://scripts/equipement.gd")
const Larcin := preload("res://scripts/larcin.gd")
const Guet := preload("res://scripts/guet.gd")
const Bagarre := preload("res://scripts/bagarre.gd")
const Trafic := preload("res://scripts/trafic.gd")
const Transports := preload("res://scripts/transports.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Invite := preload("res://scripts/invite.gd")
const Chronique := preload("res://scripts/chronique.gd")
const GardeRobe := preload("res://scripts/garde_robe.gd")
const Promenade := preload("res://scripts/promenade.gd")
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
## Une jauge presque vide.
const ROUGE := Color("e0604f")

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
var entames := {}    # ce qui se mange en plusieurs fois : article -> parts déjà prises
var tranquille := false
var tenue := {}      # ce que le roi porte sur lui : place (garde_robe.gd) -> article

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
var _invite: Invite
var _action := ""        # « G : tendre la main » : ce que propose la seconde touche ici
var _bouton_action: Button
var _panneau: PanelContainer
var _titre: Label
var _dessous: Label      # ce qui se lit sous le titre
var _dessin: TextureRect
var _caisse: Label       # la bourse, en tête du panneau
var _liste: VBoxContainer
var _retour: Label
var _remplisseur := Callable()   # écrit le contenu du panneau ouvert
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
		"arme": equipement.portee, "tenue": tenue, "pris": larcin.pris, "dettes": larcin.dettes, "delits": larcin.delits,
		"trafic": trafic.etat_sauvegarde(), "transports": transports.etat_sauvegarde(), "entames": entames}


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
	entames = {}
	for id in (s.get("entames", {}) as Dictionary):
		entames[id] = int(s["entames"][id])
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
	tenue = {}
	var habits: Dictionary = s["tenue"] if s.get("tenue") is Dictionary else {}
	for place in habits:
		if sac.has(habits[place]) and String(article(habits[place]).get("place", "")) == place:
			tenue[place] = String(habits[place])
	_habiller()


func article(id: String) -> Dictionary:
	return (donnees.get("articles", {}) as Dictionary).get(id, {})


static func euros(centimes: int) -> String:
	return "%d,%02d €" % [centimes / 100, centimes % 100]


func poids() -> float:
	var total := 0.0
	for id in sac:
		total += float(article(id).get("poids", 0.0)) * int(sac[id])
	return total


## Ce que le sac supporte, cabas compris.
func poids_max() -> float:
	return float(donnees.get("poids_max", 12.0)) + effet_habits("charge", 0.0)


## Met un article dans le sac ; faux s'il est trop lourd.
func ajouter(id: String) -> bool:
	if poids() + float(article(id).get("poids", 0.0)) > poids_max():
		return false
	sac[id] = int(sac.get(id, 0)) + 1
	return true


func retirer(id: String) -> bool:
	if int(sac.get(id, 0)) <= 0:
		return false
	sac[id] = int(sac[id]) - 1
	if int(sac[id]) == 0:
		sac.erase(id)
		# Vendu, jeté ou confisqué : on ne le porte plus.
		if tenue.values().has(id):
			oter(String(article(id)["place"]))
	return true


# --- Les habits -------------------------------------------------------------------

## Met un habit à sa place ; ce qui s'y trouvait retourne dans le sac.
func mettre(id: String) -> void:
	var place := String(article(id).get("place", ""))
	if place != "" and sac.has(id):
		tenue[place] = id
		_habiller()
		Rumeur.fait("deguisement")


func oter(place: String) -> void:
	tenue.erase(place)
	_habiller()


func _habiller() -> void:
	GardeRobe.habiller(joueur.get("corps_visuel") as Node3D, tenue.values())


## Ce que changent les habits portés : un multiplicateur (« guet », « faim », « fatigue », « don »), ou une somme
## quand on part de zéro (« aumone », « charge »).
func effet_habits(quoi: String, depart := 1.0) -> float:
	var v := depart
	for id in tenue.values():
		var e: Dictionary = article(id).get("effets", {})
		if e.has(quoi):
			v = v + float(e[quoi]) if depart == 0.0 else v * float(e[quoi])
	return v


## Ce que changent les choses que l'on a simplement sur soi : « prix », « cadeau » (rubrique « poche » de l'article).
func effet_poche(quoi: String, depart := 1.0) -> float:
	var v := depart
	for id in sac:
		var e: Dictionary = article(id).get("poche", {})
		if e.has(quoi):
			v = v + float(e[quoi]) if depart == 0.0 else v * float(e[quoi])
	return v


## Ce que le roi paie, tarif étudiant compris, aux dix centimes près.
func prix_achat(id: String) -> int:
	var prix := int(article(id).get("prix", 0))
	var part := effet_poche("prix")
	return prix if part == 1.0 else maxi(int(prix * part / 10.0) * 10, 10)


## Première partie avec la survie : le roi découvre sa bourse.
func bienvenue() -> String:
	return String((donnees.get("alertes", {}) as Dictionary).get("bienvenue", "")) + ("" if _tactile() else "   (%s)" % Casque.dire("I : le sac, M : la carte"))


# --- Actions ----------------------------------------------------------------------

func consommer(id: String) -> bool:
	var a := article(id)
	if String(a.get("categorie", "")) != "manger" or int(sac.get(id, 0)) <= 0:
		return false
	# Le panier de Raymonde se mange en plusieurs fois.
	entames[id] = int(entames.get(id, 0)) + 1
	if int(entames[id]) >= int(a.get("parts", 1)):
		entames.erase(id)
		retirer(id)
	faim = minf(faim + float(a.get("faim", 0.0)), 100.0)
	energie = minf(energie + float(a.get("energie", 0.0)), 100.0)
	Chronique.noter("repas")
	Sons.jouer("boire" if id in ["eau", "cafe", "limonade"] else "manger", -4.0)
	return true


func acheter(id: String) -> bool:
	var prix := prix_achat(id)
	if int(article(id).get("prix", 0)) <= 0 or larcin.pris.has(id):
		return false
	if argent < prix:
		dire("Il manque %s." % euros(prix - argent))
		return false
	if not ajouter(id):
		dire("Le sac est trop lourd.")
		return false
	argent -= prix
	Chronique.noter("achats")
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
	Chronique.noter("ventes")
	if id == "ecu":
		ecus_vendus += 1
	Sons.jouer("pieces", -5.0)
	return true


## Fouille une poubelle : renvoie la phrase à afficher.
func fouiller(ou: Vector3) -> String:
	var f: Dictionary = donnees.get("poubelle", {})
	var cle := Vector2i(roundi(ou.x * 10.0), roundi(ou.z * 10.0))
	if _temps < float(_poubelles.get(cle, -1.0)):
		return Repliques.phrase("poubelle/deja", f.get("deja", ""))
	_poubelles[cle] = _temps + DELAI_POUBELLE
	Chronique.noter("fouilles")
	Rumeur.fait("poubelle")
	var choix: Array = f.get("trouve", [])
	var id := String(choix[alea.randi() % choix.size()]) if not choix.is_empty() else ""
	if id == "":
		return Repliques.phrase("poubelle/rien", f.get("rien", ""))
	if not ajouter(id):
		return "Le sac est trop lourd pour : %s." % String(article(id)["nom"])
	return "%s\nTrouvé : %s." % [Repliques.phrase("poubelle/texte", f.get("texte", "")), String(article(id)["nom"])]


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
		histoire.annoncer(Repliques.phrase("manche/deja", f.get("deja", "")), 3.0)
		return false
	_passants[cle] = _temps + DELAI_MANCHE
	Rumeur.fait("aumone")
	passant.pause = maxf(passant.pause, 4.0)
	var chance := clampf(0.5 + 0.03 * int(histoire.get("reputation")), 0.25, 0.8) + effet_habits("aumone", 0.0)
	var donne := alea.randf() < chance
	var phrase: String = bagarre.phrase_de(passant, "donne" if donne else "refuse", "manche")
	if donne:
		var don := int([20, 50, 50, 100, 100, 200][alea.randi() % 6] * effet_habits("don") / 10.0) * 10
		Chronique.noter("aumones")
		argent += don
		phrase += "\n+ %s" % euros(don)
		Sons.jouer("pieces", -6.0)
	histoire.annoncer(phrase, 4.0)
	return donne


## Du temps passe d'un coup (attendre le bus, dormir dans le tram) : le ventre se creuse, les jambes
## se reposent, mais on ne s'évanouit pas pendant ce temps-là.
func laisser_passer(secondes: float) -> void:
	histoire.rumeur.laisser_passer(secondes)
	if tranquille:
		return
	faim = maxf(faim - FAIM_PAR_S * secondes, minf(faim, 5.0))
	energie = minf(energie + REPOS_DEBOUT * secondes, 100.0)


## Ventre vide et jambes coupées : l'écran s'assombrit, et le roi se réveille près de sa statue.
func _s_evanouir() -> void:
	malaise = true
	Chronique.noter("malaises")
	Rumeur.fait("malaise")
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
	var dialogue_ouvert: bool = histoire.dialogue.ouvert or histoire.epreuve.ouverte or histoire.orgue.occupe() or histoire.ligne_z.occupe() or histoire.piquet.occupe() or histoire.principal.has_node("Cinematique")
	visible = not dialogue_ouvert
	_temps += delta
	if _temps >= _prochaine_recherche:
		_prochaine_recherche = _temps + 0.15
		_chercher_passant()
	if not dialogue_ouvert and not ouvert and not tranquille and not malaise and not joueur.get("camera_libre") and not _on_amenage() and not Promenade.treve:
		_depenser(delta)
	# Le ventre vide ou les jambes coupées, le roi ne court plus.
	joueur.set("essouffle", not tranquille and not Promenade.treve and (faim <= 0.0 or energie < 10.0))
	_afficher()


func _depenser(delta: float) -> void:
	faim = maxf(faim - FAIM_PAR_S * effet_habits("faim") * delta, 0.0)
	var allure := Vector2(joueur.velocity.x, joueur.velocity.z).length()
	if joueur.get("assis"):
		energie = minf(energie + REPOS_BANC * delta, 100.0)
	elif joueur.get("passager") or joueur.get("cheval") != null:
		pass                   # à cheval, ce n'est pas lui qui court
	elif allure < 0.3:
		energie = minf(energie + REPOS_DEBOUT * delta, 100.0) if faim > 0.0 else maxf(energie - FATIGUE_PAR_S * delta, 0.0)
	else:
		var perte := (FATIGUE_COURSE if allure > 6.0 else FATIGUE_PAR_S) * effet_habits("fatigue")
		energie = maxf(energie - perte * (2.0 if faim <= 0.0 else 1.0) * delta, 0.0)
	var alertes: Dictionary = donnees.get("alertes", {})
	if faim < 20.0 and not _alerte_faim:
		histoire.annoncer(Repliques.d_abord("alertes/faim", alertes.get("faim", "")), 7.0)
	if energie < 20.0 and not _alerte_energie:
		histoire.annoncer(Repliques.d_abord("alertes/energie", alertes.get("energie", "")), 5.0)
	_alerte_faim = faim < 20.0
	_alerte_energie = energie < 20.0
	# Le malaise n'arrive que dehors et à pied : jamais au milieu d'une scène du théâtre.
	if energie <= 0.0 and faim <= 0.0 and String(histoire.interieurs.get("dedans")) == "" and histoire.get("a_bord") == null:
		_s_evanouir()


# --- Interface --------------------------------------------------------------------

func _commercant() -> String:
	var id := String(histoire.get("proche"))
	var chose: Array = histoire.get("curiosite")
	if id == "" and not chose.is_empty() and String(chose[0]) == "habitant" and not (histoire.donnees["pnj"] as Dictionary).has(chose[2].habitant):
		id = String(chose[2].habitant)        # ceux des rues tiennent boutique aussi : la fromagère, Momo, Mado
	return id if (donnees.get("boutiques", {}) as Dictionary).has(id) else ""


## Le nom de celui qui tient cette boutique : un personnage de l'histoire, ou un habitant.
func marchand(id: String) -> String:
	var pnj: Dictionary = histoire.donnees["pnj"]
	if pnj.has(id):
		return String(pnj[id]["nom"])
	var c: Object = histoire.rumeur.cerveaux.get(id)
	return String(c.nom()) if c else id


## Cherche le passant le plus proche, même si un banc ou une terrasse est plus près que lui. On ne tend pas la main à
## quelqu'un dont on peut faire un ami ; lui lever l'impôt, en revanche, reste possible. Il ne l'oubliera pas.
func _chercher_passant() -> void:
	_passant = null
	var vie: Node = histoire.principal.get_node_or_null("Vie")
	if vie == null or String(histoire.interieurs.get("dedans")) != "" or histoire.get("a_bord") != null or joueur.get("camera_libre") or histoire.portage.mains_prises():
		return
	var mieux := PORTEE_MAIN
	for m in vie.get("mobiles"):
		if m.sorte != "passant" or m.enfant or not (m.noeud as Node3D).visible or (m.habitant != "" and not bagarre.menacant()):
			continue
		var d: float = (m.noeud as Node3D).global_position.distance_to(joueur.global_position)
		if d < mieux:
			mieux = d
			_passant = m


func _passant_proche() -> Object:
	return _passant


## On déménage ses meubles, vu d'en haut : ni faim ni jauges pendant ce temps-là (amenager.gd).
func _on_amenage() -> bool:
	return histoire.squats and histoire.squats.amenager and histoire.squats.amenager.ouvert


func _afficher() -> void:
	_etat.visible = not ouvert and not _on_amenage() and not (histoire.dessous and histoire.dessous.occupe())
	_jauge_faim.value = faim
	_jauge_energie.value = energie
	Apparence.teindre(_jauge_faim, ROUGE if faim < 20.0 else Color("f0b35c"))
	Apparence.teindre(_jauge_energie, ROUGE if energie < 20.0 else Color("86c98a"))
	_jauge_faim.get_parent().visible = not tranquille and not Promenade.treve
	_jauge_energie.get_parent().visible = not tranquille and not Promenade.treve
	_bourse.text = euros(argent)
	_action = ""
	if not ouvert and not malaise:
		if bagarre.proposition() != "":
			_action = "G : " + bagarre.proposition()
		elif histoire.squats and histoire.squats.seconde_action() != "":
			_action = "G : " + histoire.squats.seconde_action()
		elif _commercant() != "":
			_action = "B : acheter ou vendre"
		elif _passant_proche() != null and not bagarre.menacant():
			_action = "G : tendre la main"
		elif transports.proposition() != "":
			_action = "B : " + transports.proposition()
	var tactile := _tactile()
	_invite.dire("" if tactile else _action)
	_bouton_action.visible = _action != "" and tactile and not histoire.occupe()
	_bouton_action.text = _action.substr(4, 1).to_upper() + _action.substr(5) if _action != "" else ""


func _tactile() -> bool:
	return Tactile.actif()


## Un bouton pour le téléphone, posé par les commandes tactiles : « rond » (diamètre, milieu depuis
## le coin en bas à droite), « barre » (la rangée du haut : rang depuis la droite, dessin) ou « etiquette ».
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
		b = doigts.call("bouton_barre", texte, action, place[0], place[1])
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
	return _action.substr(4)


func _agir() -> void:
	if bagarre.accepter() or histoire.squats.amenager.ouvrir():
		return
	if _commercant() != "":
		ouvrir(_commercant())
	elif _passant_proche() != null and not bagarre.menacant():
		mendier(_passant_proche())
	else:
		transports.choisir_le_reveil()


## Ouvre la boutique d'un commerçant, ou le sac (dans le menu du roi).
func ouvrir(chez := "") -> void:
	if chez != "":
		ouvrir_panneau(_remplir, chez)
	elif histoire.principal.menu:
		histoire.principal.menu.ouvrir("sac")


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
	var n: Node3D
	var haut := 1.6
	var angle := 0.0
	# Un habitant qui tient boutique reste comme il est, face à la rue ; un personnage de l'histoire se tourne vers nous.
	var habitant: Object = null if (histoire.pnj as Dictionary).has(id) else histoire.habitants.en_ville.get(id)
	if habitant:
		n = habitant.noeud
		haut = float(histoire.habitants.yeux(habitant)) + 0.12
		angle = n.rotation.y
	elif (histoire.pnj as Dictionary).has(id):
		n = histoire.pnj[id] as Node3D
		var fiche: Dictionary = histoire.donnees["pnj"][id]
		haut = float(fiche.get("hauteur", 1.6))
		angle = float(fiche.get("angle", 0.0))
	else:
		return
	histoire.call("_cadrer", n, haut)
	var cam := histoire.get("camera_dialogue") as Camera3D
	if cam == null or not cam.current:
		return
	var devant := Vector3(-sin(angle), 0.0, -cos(angle))
	cam.global_position = n.global_position + devant * 2.3 + Vector3(0, haut * 1.12, 0)
	if habitant == null:
		histoire.call("_tourner_vers", n, cam.global_position)
	cam.look_at(n.global_position + Vector3(0, haut * 0.88, 0))
	cam.global_rotate(Vector3.UP, -deg_to_rad(23.0))
	(joueur.get("corps_visuel") as Node3D).visible = false
	# Son nom est déjà en tête de l'étal ; au-dessus de lui, le panneau le couperait en deux.
	_etiquette = (habitant.modele.get_node_or_null("Nom") if habitant else n.get_meta("etiquette")) as Label3D
	if _etiquette:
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


## Ce que répond le jeu à ce qu'on vient de faire : au bas du panneau, ou au bas du menu du roi.
func dire(phrase: String) -> void:
	if histoire.principal.menu and histoire.principal.menu.ouvert:
		histoire.principal.menu.dire(phrase)
	else:
		_retour.text = phrase
	Sons.dire_annonce(phrase)


func _vider_liste() -> void:
	for n in _liste.get_children():
		_liste.remove_child(n)
		n.queue_free()


## Réécrit le contenu du panneau ouvert, ou la page du menu.
func rafraichir() -> void:
	if ouvert:
		_vider_liste()
		_remplisseur.call()
	elif histoire.principal.menu:
		histoire.principal.menu.rafraichir()


## Le titre ; après un retour à la ligne, ce qui s'écrit plus petit dessous.
func titrer(texte: String, dessin := "sac") -> void:
	var m := texte.split("\n", true, 1)
	_titre.text = m[0]
	_dessous.text = m[1] if m.size() > 1 else ""
	_dessous.visible = _dessous.text != ""
	_dessin.texture = Apparence.icone(dessin) if Apparence.RANGS.has(dessin) else Apparence.objet(dessin)
	_caisse.text = euros(argent)


## L'étal d'un commerçant.
func _remplir() -> void:
	var b: Dictionary = (donnees.get("boutiques", {}) as Dictionary).get(boutique, {})
	var qui := marchand(boutique)
	titrer("%s\n%s" % [String(b.get("titre", "")), qui], "bourse")
	if larcin.dettes.has(boutique):
		ligne("%s ne vous sert plus : l'arme n'a pas été payée." % qui, "", Callable())
		ligne("Dette", "Payer %s" % euros(int(larcin.dettes[boutique])), _payer_ici)
		return
	var vend: Array = (b.get("vend", []) as Array).filter(func(id): return not larcin.pris.has(id))
	if not vend.is_empty():
		section("À vendre")
	for id in vend:
		ligne("%s%s" % [String(article(id)["nom"]), effets(id)], "Acheter %s" % euros(prix_achat(id)), _acheter_ici.bind(id), id)
	var achete: Array = b.get("achete", [])
	if achete.is_empty():
		return
	section("Vous pouvez y vendre")
	if b.has("mot"):
		ligne(String(b["mot"]), "", Callable())
	var rien := true
	for id in achete:
		if int(sac.get(id, 0)) > 0:
			rien = false
			ligne("%s  × %d" % [String(article(id)["nom"]), int(sac[id])], "Vendre %s" % euros(prix_revente(id)), _vendre_ici.bind(id), id)
	if rien:
		ligne("Rien dans votre sac ne l'intéresse.", "", Callable())


## Les commerçants qui rachètent cet article, pour savoir où aller.
func acheteurs(id: String) -> Array:
	var boutiques: Dictionary = donnees.get("boutiques", {})
	return boutiques.keys().filter(func(qui: String) -> bool: return id in (boutiques[qui] as Dictionary).get("achete", []))


## Ce que l'article apporte, à écrire sous son nom.
func effets(id: String) -> String:
	var a := article(id)
	if a.has("faim"):
		return "\n%s +%d    %s +%d" % [Apparence.dessin("pain", 21), int(a["faim"]), Apparence.dessin("energie", 21), int(a.get("energie", 0))]
	return "" if not (a.has("note") or a.has("texte")) else "\n%s" % String(a.get("note", a.get("texte", "")))


func section(texte: String) -> void:
	var l := Label.new()
	l.text = texte
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	Apparence.en_titre(l, 27)
	_liste.add_child(l)


## Une ligne du panneau : un nom, ce qui le précise dessous (après un retour à la ligne), un bouton, et le dessin de l'article.
func ligne(texte: String, bouton: String, action: Callable, dessin := "") -> void:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 18)
	if dessin != "":
		h.add_child(Apparence.vignette_objet(dessin, 64))
	var mots := VBoxContainer.new()
	mots.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mots.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	mots.add_theme_constant_override("separation", -1)
	h.add_child(mots)
	var m := texte.split("\n", true, 1)
	for i in m.size():
		var l := RichTextLabel.new()
		l.bbcode_enabled = true
		l.fit_content = true
		l.scroll_active = false
		l.clip_contents = false          # l'accent des capitales dépasse un peu
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		l.add_theme_font_size_override("bold_font_size", 23)
		l.add_theme_font_size_override("normal_font_size", 20)
		l.add_theme_color_override("default_color", Apparence.ENCRE if i == 0 else Color("6b5a52"))
		var mot := m[i].strip_edges()
		l.text = "[b]%s[/b]" % (mot[0].to_upper() + mot.substr(1)) if i == 0 and bouton != "" else mot
		mots.add_child(l)
	if bouton != "":
		var b := Button.new()
		b.text = bouton
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(196, 60 if _tactile() else 46)
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		b.add_theme_font_size_override("font_size", 20)
		b.pressed.connect(action)
		h.add_child(b)
	_liste.add_child(h)


func _acheter_ici(id: String) -> void:
	if acheter(id):
		dire("Acheté : %s." % String(article(id)["nom"]))
		if String(article(id).get("categorie", "")) == "arme" and equipement.portee == "":
			porter(id)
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


## Passe une arme à la ceinture ; un nom vide la range.
func porter(id: String) -> void:
	equipement.porter(id)
	Sons.jouer("rengainer", -8.0)
	if id == "":
		dire("L'arme est rangée dans le sac.")
	else:
		dire("À la ceinture : %s.%s" % [String(article(id)["nom"]), "" if _tactile() else Casque.dire("  R : dégainer.  Clic gauche : frapper.")])
	histoire.call("_rafraichir")
	rafraichir()


## Les objets qui ne servent à rien, sauf à faire parler le roi : lire un manga, lancer un dé.
func utiliser(id: String) -> void:
	var a := article(id)
	if id == "canne":
		histoire.peche.depuis_le_sac()
		return
	if a.has("gorgee"):
		# La marchandise de Griotte : goûtée, elle n'est plus à vendre.
		if retirer(id):
			energie = minf(energie + float(a["gorgee"]), 100.0)
			trafic.perdre(1)
			Sons.jouer("boire", -4.0)
			dire(Repliques.phrase("article/" + id, a["pages"]))
		rafraichir()
		return
	if a.has("jets"):
		# Échec critique, mauvais jet, bon jet, réussite critique. Le dé de Dédé ne descend jamais bien bas.
		var n := alea.randi_range(int(a.get("minimum", 1)), 20)
		var rang := 0 if n == 1 else (3 if n == 20 else (1 if n <= 10 else 2))
		var titre: String = ["1. Échec critique !", str(n) + ".", str(n) + ".", "20. Réussite critique !"][rang]
		Sons.jouer("de", -6.0)
		dire("%s\n%s" % [titre, Repliques.phrase("article/%s/%d" % [id, rang], (a["jets"] as Array)[rang])])
		return
	if histoire.logis.presents.sert(id):
		histoire.logis.presents.utiliser(id)
		return
	Sons.jouer("papier", -4.0)
	dire(Repliques.phrase("article/" + id, a.get("pages", "")))


func _vendre_ici(id: String) -> void:
	var prix := prix_revente(id)
	if vendre(id):
		dire("Vendu %s." % euros(prix))
	rafraichir()


func manger(id: String) -> void:
	if consommer(id):
		dire(Repliques.phrase("repas", donnees.get("repas", "")))
	rafraichir()


func jeter(id: String) -> void:
	if retirer(id):
		dire("Jeté : %s." % String(article(id)["nom"]))
	rafraichir()


func changer_mode() -> void:
	tranquille = not tranquille
	dire("La faim et la fatigue sont arrêtées." if tranquille else "La faim et la fatigue comptent à nouveau.")
	rafraichir()


func _input(event: InputEvent) -> void:
	if ouvert and event is InputEventJoypadButton and event.pressed and event.button_index == JOY_BUTTON_B:
		fermer()
		get_viewport().set_input_as_handled()
		return
	if histoire == null or not histoire.get("pret") or not (event is InputEventKey) or not event.pressed or event.echo:
		return
	var touche: int = event.physical_keycode
	if ouvert:
		if touche in [KEY_B, KEY_ESCAPE]:
			fermer()
			get_viewport().set_input_as_handled()
		return
	if histoire.occupe():
		return
	if touche == KEY_B and _commercant() != "":
		ouvrir(_commercant())
	elif touche == KEY_B:
		transports.choisir_le_reveil()
	elif touche == KEY_G and not malaise:
		if not bagarre.accepter() and not histoire.squats.amenager.ouvrir() and _passant_proche() != null and not bagarre.menacant():
			mendier(_passant_proche())


## Une jauge en haut à gauche : son dessin et sa barre.
func ajouter_jauge(dessin: String, teinte: Color) -> ProgressBar:
	var h := _rangee(dessin)
	var p := Apparence.barre(Vector2(176, 20), teinte)
	h.add_child(p)
	return p


func _rangee(dessin: String) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 9)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(Apparence.vignette(dessin, 34))
	_etat.add_child(h)
	return h


func _interface() -> void:
	var tactile := _tactile()
	_voile = ColorRect.new()
	_voile.color = Color(0.03, 0.02, 0.06, 0.0)
	_voile.add_to_group("rideaux")
	_voile.set_anchors_preset(Control.PRESET_FULL_RECT)
	_voile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_voile)
	# Jauges et bourse en haut à gauche, sans fond, pour rester discrètes.
	_etat = VBoxContainer.new()
	_etat.position = Vector2(16, 12)
	_etat.add_theme_constant_override("separation", 3)
	_etat.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_etat)
	_jauge_faim = ajouter_jauge("pain", Color("f0b35c"))
	_jauge_energie = ajouter_jauge("energie", Color("86c98a"))
	_bourse = Label.new()
	Apparence.sur_l_image(_bourse, 24)
	_rangee("bourse").add_child(_bourse)
	_invite = Invite.new()
	_invite.anchor_top = 0.665
	_invite.anchor_bottom = 0.665
	add_child(_invite)
	_bouton_action = bouton_tactile("etiquette", "", _agir)
	_panneau = PanelContainer.new()
	_panneau.anchor_top = 0.05
	_panneau.anchor_bottom = 0.95
	_panneau.visible = false
	add_child(_panneau)
	var colonne := VBoxContainer.new()
	colonne.add_theme_constant_override("separation", 7)
	_panneau.add_child(colonne)
	# En tête : un dessin, le titre, et la bourse à droite.
	var tete := HBoxContainer.new()
	tete.add_theme_constant_override("separation", 14)
	colonne.add_child(tete)
	_dessin = Apparence.vignette("sac", 54)
	tete.add_child(_dessin)
	var titres := VBoxContainer.new()
	titres.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	titres.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	titres.add_theme_constant_override("separation", -4)
	tete.add_child(titres)
	_titre = Label.new()
	_titre.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	Apparence.en_titre(_titre, 34)
	titres.add_child(_titre)
	_dessous = Label.new()
	_dessous.theme_type_variation = "Encre"
	_dessous.add_theme_font_size_override("font_size", 20)
	titres.add_child(_dessous)
	tete.add_child(Apparence.vignette("bourse", 36))
	_caisse = Label.new()
	_caisse.theme_type_variation = "Encre"
	_caisse.add_theme_font_size_override("font_size", 27)
	tete.add_child(_caisse)
	colonne.add_child(Apparence.filet())
	var defile := ScrollContainer.new()
	defile.size_flags_vertical = Control.SIZE_EXPAND_FILL
	defile.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	colonne.add_child(defile)
	_liste = VBoxContainer.new()
	_liste.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_liste.add_theme_constant_override("separation", 9)
	defile.add_child(_liste)
	_retour = Label.new()
	_retour.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_retour.add_theme_font_size_override("font_size", 21)
	_retour.add_theme_color_override("font_color", Apparence.VERT)
	colonne.add_child(_retour)
	var bas := HBoxContainer.new()
	bas.alignment = BoxContainer.ALIGNMENT_END
	bas.add_theme_constant_override("separation", 14)
	colonne.add_child(bas)
	var b := Button.new()
	b.text = "Fermer"
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(150, 60 if tactile else 46)
	b.pressed.connect(fermer)
	bas.add_child(b)
