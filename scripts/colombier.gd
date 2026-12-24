extends Node
## Le colombier : comment deux appareils de la maison se trouvent, et gardent les mêmes règnes. Tout passe d'un appareil à
## l'autre par le Wi-Fi : ni compte, ni serveur, rien ne sort sur internet.
##
## 1. On s'appelle. Un petit message lancé à tout le réseau (UDP) dit « je suis là ». Un ami répond toujours ; un inconnu,
##    seulement si les deux pigeonniers sont ouverts à l'écran. Si l'appel se perd (certains téléphones ne les entendent
##    pas), on frappe à chaque porte du réseau, une par une.
## 2. On tend un fil (TCP, lien.gd). Chacun essaie de joindre l'autre : le pare-feu d'un PC ferme souvent un des deux sens.
## 3. Chacun dit ce que contient son coffre (coffre.gd), et le plus avancé envoie à l'autre ce qui lui manque. Une partie
##    qui se joue part toutes les quinze secondes, et une dernière fois quand le jeu se ferme.
## 4. Le règne ne se joue que d'un côté : celui qui l'ouvre demande la main, l'autre enregistre, envoie, et s'endort.
##
## Il vit à la racine, hors de la scène : la ville se rebâtit sans couper le fil. Sans ami au carnet, il n'existe pas.

const Lien := preload("res://scripts/lien.gd")
const Coffre := preload("res://scripts/coffre.gd")
const Carnet := preload("res://scripts/carnet.gd")
const Suites := preload("res://scripts/suites.gd")
const Parties := preload("res://scripts/parties.gd")

## Les trente-deux dessins qui servent à se reconnaître (interface/objets.png), tous différents au premier coup d'oeil.
const DESSINS := [["croissant_beurre", "le croissant"], ["guignolet", "la bouteille"], ["canard", "le canard"], ["parapluie", "le parapluie"],
	["tram", "le tram"], ["chateau", "la tour"], ["soupe", "la soupe"], ["epee", "l'épée"], ["moustache", "la moustache"], ["pantoufles", "les pantoufles"],
	["pelote", "la pelote"], ["sablier", "le sablier"], ["cerises", "les cerises"], ["draisine", "la draisine"], ["rat", "le rat"], ["nez_rouge", "le nez rouge"],
	["bouquet", "le bouquet"], ["echelle", "l'échelle"], ["loupe", "la loupe"], ["casquette", "la casquette"], ["coeur", "le coeur"], ["pomme", "la pomme"],
	["lunettes", "les lunettes"], ["trone", "le trône"], ["ecu", "les écus"], ["pissenlit", "le pissenlit"], ["oreille", "l'oreille"], ["chat_ardoise", "le chat"],
	["vanne", "la vanne"], ["triangle", "le triangle"], ["taxi", "le taxi"], ["cathedrale", "la cathédrale"]]
const NOMS := {"pc": "PC", "telephone": "téléphone", "casque": "casque"}
## Ces fils-là mènent hors de la maison : le réseau du téléphone, un tunnel. On n'y appelle personne.
const AILLEURS := ["rmnet", "ccmni", "pdp", "wwan", "tun", "tap", "ppp", "vpn", "wireguard", "tailscale", "zerotier"]
const RYTHME := 15.0            # secondes entre deux envois du règne qui se joue
const FRAIS := 40.0             # au-delà, une adresse entendue ne vaut plus rien
const JOURNAL := 12

signal change                   # un ami, une rencontre, un règne : ce qui les montre se réécrit
signal arrivee(quoi: Dictionary)          # Pixel a quelque chose à dire d'un règne : {id, place, qui, avis}, avis « neuf » ou « avance » (il
                                # est entré), « part » (deux suites, rangées à part), « version » (écrit par un jeu plus récent)
signal ami_fait(id: String)     # on vient de faire connaissance
signal main_demandee(fil: RefCounted, id: String)    # un ami ouvre chez lui le règne qui se joue ici

static var instance: Node
## Les portes où l'on écoute. Les essais ont les leurs (test_auto.gd) : plusieurs tournent ensemble sur la même machine, et
## s'entendraient.
static var ports := [49000, 49100, 49200]

var carnet: Carnet
var coffre: Coffre
var sorte := "pc"
var modele := ""
var porte := false              # la page est ouverte : un inconnu peut frapper
var rencontre: Lien             # la connaissance qu'on est en train de faire
var liens: Array[Lien] = []
var journal := []               # [heure, phrase] : ce que Pixel a fait, en clair
var cle_secrete: CryptoKey
var cle_publique := ""
var debut := 0.0                # quand la recherche a commencé
var _cherche := 0.0             # depuis combien de temps on cherche vraiment, sans compter les secondes où la ville se bâtit
var essai := false              # deux colombiers dans le même programme : on ne s'appelle qu'à travers la même machine

var _udp: PacketPeerUDP
var _tcp: TCPServer
var _port := 0
var _croises := {}              # nom -> {adresse, port, sorte, porte, vu, depuis, tente}
var _ecartes := {}              # les inconnus refusés, jusqu'à ce qu'on rouvre la porte
var _oublieux := {}             # les amis qui ne nous reconnaissent plus
var _appel := 0.0
var _appels := 0
var _tournee := 0.0
var _portes := []               # les adresses où il reste à frapper
var _visite := 0.0
var _fabrique := -1
var _verrou: Object             # Android : sans lui, le Wi-Fi du téléphone n'entend pas les appels


func _init(p_carnet: Carnet = null, p_coffre: Coffre = null) -> void:
	carnet = p_carnet if p_carnet else Carnet.du_jeu()
	coffre = p_coffre if p_coffre else Coffre.new(carnet, Coffre.du_jeu())
	process_mode = Node.PROCESS_MODE_ALWAYS
	if OS.has_feature("vr"):
		sorte = "casque"
	elif OS.has_feature("mobile"):
		sorte = "telephone"
	modele = OS.get_model_name() if OS.has_feature("mobile") else OS.get_environment("COMPUTERNAME")
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--sorte="):
			sorte = a.trim_prefix("--sorte=")


# --- Ce que le reste du jeu lui dit ------------------------------------------------------------------

## Le colombier du jeu. Il s'éveille avec lui s'il a des amis, ou quand la page s'ouvre (`d_office`).
static func eveiller(arbre: SceneTree, d_office := false) -> Node:
	if instance == null and (d_office or not Carnet.du_jeu().amis.is_empty()):
		instance = new()
		instance.name = "Colombier"
		arbre.root.add_child.call_deferred(instance)
	return instance


## Le règne ouvert à cette place, ou 0 : personne n'y touche d'ici, et un ami qui l'ouvre demandera la main.
static func on_joue(place: int) -> void:
	if instance:
		instance.jouer(Parties.nom_secret(place))


## Ce règne vient de s'enregistrer. `etat` évite de le relire.
static func page_ecrite(place: int, etat: Dictionary) -> void:
	if instance and place > 0:
		instance.coffre.relire_la_place(place, etat)


## Un règne vient d'être effacé, commencé, collé ou ramené en arrière.
static func archives_changees() -> void:
	if instance:
		instance.coffre.relire()
		instance.tout_redire()


## Le jeu se ferme, ou Android va l'endormir : la dernière page part maintenant.
static func s_absenter() -> void:
	if instance:
		instance.arreter()


# --- Ouvrir et fermer ---------------------------------------------------------------------------------

func _ready() -> void:
	demarrer()


func _exit_tree() -> void:
	arreter()
	if _fabrique >= 0:
		WorkerThreadPool.wait_for_task_completion(_fabrique)
		_fabrique = -1
	if instance == self:
		instance = null


func _notification(quoi: int) -> void:
	if quoi == NOTIFICATION_APPLICATION_RESUMED and _udp == null:
		demarrer()


func demarrer() -> void:
	if _udp:
		return
	_udp = PacketPeerUDP.new()
	for p in ports:
		if _udp.bind(p, "0.0.0.0") == OK:
			break
	_udp.set_broadcast_enabled(true)
	_tcp = TCPServer.new()
	for p in ports + [0]:
		if _tcp.listen(p, "0.0.0.0") == OK:
			break
	_port = _tcp.get_local_port()
	_ecouter_les_appels()
	coffre.relire()
	chercher()


func arreter() -> void:
	if _udp == null:
		return
	for l in presents():
		_accorder(l)
		l.partir("absent", {"t": "adieu"})
		_noter_la_visite(l)
	for l in liens:
		l.couper("absent")
	liens.clear()
	rencontre = null
	_udp.close()
	_tcp.stop()
	_udp = null
	if _verrou:
		_verrou.release()
		_verrou = null


## La recherche reprend du début, plus pressée.
func chercher() -> void:
	debut = Lien.maintenant()
	_cherche = 0.0
	_appel = debut
	_appels = 0
	_tournee = debut + 3.0
	_visite = debut + 0.5
	_portes.clear()


func ouvrir_la_porte() -> void:
	porte = true
	_ecartes.clear()
	_preparer_la_cle()
	chercher()


## Qui a dit oui peut refermer la page et aller le dire sur l'autre appareil.
func fermer_la_porte() -> void:
	porte = false
	if rencontre and not rencontre.oui_ici:
		rencontre.refuser()


## La paire de clés d'une rencontre demande une seconde ou deux à un téléphone : elle se fabrique à côté.
func _preparer_la_cle() -> void:
	if cle_secrete == null and _fabrique < 0:
		_fabrique = WorkerThreadPool.add_task(func() -> void:
			var cle := Crypto.new().generate_rsa(2048)
			(func() -> void:
				cle_publique = cle.save_to_string(true)
				cle_secrete = cle).call_deferred())


func cle_prete() -> bool:
	return cle_secrete != null


## Sur Android, le Wi-Fi jette les messages lancés à tout le monde pour économiser la batterie, sauf si on lui demande.
func _ecouter_les_appels() -> void:
	if OS.get_name() != "Android" or not Engine.has_singleton("AndroidRuntime"):
		return
	var contexte: Variant = Engine.get_singleton("AndroidRuntime").getApplicationContext()
	var wifi: Variant = contexte.getSystemService("wifi") if contexte else null
	_verrou = wifi.createMulticastLock("pigeonnier") if wifi else null
	if _verrou:
		_verrou.acquire()


# --- Le temps qui passe ---------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if _udp == null:
		return
	_cherche += minf(delta, 0.1)
	var t := Lien.maintenant()
	_entendre(t)
	_accueillir()
	if porte or not _absents().is_empty():
		_lancer_les_appels(t)
		_joindre(t)
	for l in liens.duplicate():
		l.avancer()
		if l.etat == Lien.AMI and t - l.pousse > RYTHME:
			_accorder(l)
		elif l.etat == Lien.FINI:
			_ranger_le_fil(l)


func presents() -> Array[Lien]:
	return liens.filter(func(l: Lien) -> bool: return l.etat == Lien.AMI)


func _absents() -> Array:
	return carnet.amis.keys().filter(func(id: String) -> bool: return fil_de(id) == null)


func fil_de(id: String) -> Lien:
	for l in liens:
		if l.qui == id and l.etat == Lien.AMI:
			return l
	return null


func _ranger_le_fil(l: Lien) -> void:
	liens.erase(l)
	if l == rencontre:
		rencontre = null
		if l.fin == "refus":
			_ecartes[l.qui] = true
		noter("On ne s'est pas reconnus." if l.fin == "refus" else "La rencontre s'est coupée.")
		change.emit()
	elif l.fut_ami and fil_de(l.qui) == null:
		_noter_la_visite(l)
		noter("Le %s est parti." % nom(l.qui))
		chercher()
		change.emit()


func _noter_la_visite(l: Lien) -> void:
	if carnet.amis.has(l.qui):
		carnet.amis[l.qui]["vu"] = int(Time.get_unix_time_from_system())
		carnet.ranger()


func noter(phrase: String) -> void:
	var h := Time.get_time_dict_from_system()
	if not journal.is_empty() and journal[-1][1] == phrase:
		journal.pop_back()
	journal.append(["%d h %02d" % [h["hour"], h["minute"]], phrase])
	if journal.size() > JOURNAL:
		journal.pop_front()


## « PC », « téléphone », et son modèle s'il y en a deux pareils ; à faire précéder de « le », « du » ou « au ».
func nom(id: String) -> String:
	var ami: Dictionary = carnet.amis.get(id, {"sorte": "", "modele": ""})
	var pareils := carnet.amis.values().filter(func(a: Dictionary) -> bool: return a["sorte"] == ami["sorte"])
	var n: String = NOMS.get(ami["sorte"], "autre appareil")
	return "%s (%s)" % [n, ami["modele"]] if pareils.size() > 1 and String(ami["modele"]) != "" else n


# --- S'appeler ------------------------------------------------------------------------------------------

func _carte(question: bool) -> PackedByteArray:
	return JSON.stringify({"rene": 1, "id": carnet.moi, "q": 1 if question else 0, "p": _port, "s": sorte, "o": 1 if porte else 0}).to_utf8_buffer()


func _poster(o: PackedByteArray, adresse: String, port: int) -> void:
	if _udp.set_dest_address(adresse, port) == OK:
		_udp.put_packet(o)


## Les débuts d'adresse des réseaux de la maison : « 192.168.1. ». Une box donne presque toujours les 254 derniers numéros.
static func reseaux() -> Array:
	var l := []
	for i in IP.get_local_interfaces():
		var fil := (String(i["name"]) + " " + String(i["friendly"])).to_lower()
		if AILLEURS.any(func(m: String) -> bool: return fil.contains(m)):
			continue
		for a: String in i["addresses"]:
			if de_la_maison(a) and not a.begins_with("127.") and not l.has(_quartier(a)):
				l.append(_quartier(a))
	return l


static func _quartier(adresse: String) -> String:
	return adresse.substr(0, adresse.rfind(".") + 1)


## Où l'on appelle. La page ouverte : sur tous les réseaux de l'appareil. Sinon, seulement là où l'on a déjà vu un ami : au
## café ou chez des gens, le jeu se tait.
func chez_nous() -> Array:
	return reseaux().filter(func(r: String) -> bool: return porte or carnet.amis.values().any(func(a: Dictionary) -> bool: return _quartier(str(a.get("adresse", ""))) == r))


## Les adresses qui n'existent que derrière une box. On ne parle à aucune autre.
static func de_la_maison(a: String) -> bool:
	var n := a.split(".")
	return n.size() == 4 and (n[0] in ["10", "127"] or a.begins_with("192.168.") or a.begins_with("169.254.") or (n[0] == "172" and int(n[1]) in range(16, 32)))


func _lancer_les_appels(t: float) -> void:
	if t >= _appel:
		_appels += 1
		var carte := _carte(true)
		for p in ports:
			_poster(carte, "127.0.0.1", p)
		var ici := chez_nous() if not essai else []
		for p in ports:
			for r in ici:
				_poster(carte, r + "255", p)
			if not ici.is_empty() or (porte and not essai):
				_poster(carte, "255.255.255.255", p)
		# Pressé au début, ou tant que la page est ouverte ; un ami absent depuis longtemps n'est appelé que de loin en loin.
		_appel = t + (1.5 if porte or _appels < 5 else (10.0 if t - debut < 180.0 else 30.0))
	if t >= _tournee and not essai:
		_tournee = t + (15.0 if porte else 60.0)
		if porte or t - debut < 180.0:
			for r in chez_nous():
				for k in range(1, 255):
					_portes.append(r + str(k))
	if not _portes.is_empty():
		var carte := _carte(true)
		for k in mini(4, _portes.size()):
			var a: String = _portes.pop_front()
			_poster(carte, a, ports[0])
			_poster(carte, a, ports[1])
	if t >= _visite:
		# Là où l'ami se trouvait la dernière fois.
		_visite = t + 15.0
		var ici := chez_nous() + ["127.0.0."]
		for id in _absents():
			var adresse := str(carnet.amis[id].get("adresse", ""))
			if not _croises.has(id) and not _a_un_fil(id) and _quartier(adresse) in ici:
				_tendre(id, adresse, int(carnet.amis[id].get("port", ports[0])))


func _entendre(t: float) -> void:
	for tour in 40:
		if _udp.get_available_packet_count() == 0:
			return
		var o := _udp.get_packet()
		var a := _udp.get_packet_ip()
		var port := _udp.get_packet_port()
		if o.size() > 300 or not de_la_maison(a):
			continue
		var j := JSON.new()
		if j.parse(o.get_string_from_utf8()) != OK or not (j.data is Dictionary):
			continue
		var d: Dictionary = j.data
		var id: Variant = d.get("id")
		if not d.has("rene") or not Suites.est_un_nom(id, 6) or id == carnet.moi or not (d.get("p") is float):
			continue
		var ouverte := bool(d.get("o") is float and d["o"] == 1.0)
		if not carnet.amis.has(id) and not (porte and ouverte and not _ecartes.has(id)):
			continue
		if not _croises.has(id) or t - float(_croises[id]["vu"]) > FRAIS:
			_croises[id] = {"depuis": t, "tente": -100.0}
			noter("J'entends un %s à l'adresse %s." % [NOMS.get(str(d.get("s")), "appareil"), a])
		(_croises[id] as Dictionary).merge({"adresse": a, "port": int(d["p"]), "sorte": str(d.get("s")), "porte": ouverte, "vu": t}, true)
		if d.get("q") == 1.0:
			_poster(_carte(false), a, port)


# --- Tendre un fil ----------------------------------------------------------------------------------------

func _a_un_fil(id: String) -> bool:
	return liens.any(func(l: Lien) -> bool: return l.qui == id and l.etat != Lien.FINI)


## Le plus petit nom appelle le premier ; l'autre lui laisse trois secondes, puis essaie à son tour : un pare-feu ferme
## souvent un des deux sens.
func _joindre(t: float) -> void:
	for id in _croises:
		var c: Dictionary = _croises[id]
		var notre_tour: bool = carnet.moi < id or t - float(c["depuis"]) > 3.0
		if not notre_tour or t - float(c["vu"]) > FRAIS or t - float(c["tente"]) < 4.0 or _a_un_fil(id):
			continue
		if carnet.amis.has(id) or (porte and c["porte"] and rencontre == null and not _ecartes.has(id)):
			c["tente"] = t
			_tendre(id, c["adresse"], c["port"])


func _tendre(id: String, adresse: String, port: int) -> void:
	var l: Lien = Lien.appeler(self, adresse, port, id)
	if l:
		liens.append(l)


func _accueillir() -> void:
	while _tcp.is_connection_available():
		var f := _tcp.take_connection()
		var inconnus := liens.filter(func(l: Lien) -> bool: return l.etat != Lien.AMI)
		if f and de_la_maison(f.get_connected_host()) and inconnus.size() < 6:
			liens.append(Lien.new(self, f, false, f.get_connected_host()))
		elif f:
			f.disconnect_from_host()


## Quelqu'un frappe pour faire connaissance. Une à la fois ; et si nous frappions chez lui au même moment, le fil du plus
## petit nom reste.
func laisser_entrer(l: Lien, id: String) -> bool:
	for autre in liens:
		if autre == l or autre.etat == Lien.FINI or autre.etat == Lien.AMI:
			continue
		if autre.qui == id and (autre.etat == Lien.APPEL or id < carnet.moi):
			autre.couper("croise")
		elif autre.qui == id or autre.etat == Lien.RENCONTRE:
			return false
	return not _ecartes.has(id)


func rencontre_prete(l: Lien) -> void:
	rencontre = l
	noter("Un %s montre ses trois dessins." % NOMS.get(l.sorte, "appareil"))
	change.emit()


func accepter() -> void:
	if rencontre:
		rencontre.accepter()
		change.emit()


func refuser() -> void:
	if rencontre:
		_ecartes[rencontre.qui] = true
		rencontre.refuser()


func nouvel_ami(l: Lien, cle: String) -> void:
	carnet.ajouter(l.qui, {"sorte": l.sorte, "modele": l.modele, "cle": cle, "vu": int(Time.get_unix_time_from_system()), "adresse": "", "port": ports[0]},
		presents().map(func(a: Lien) -> String: return a.qui))
	if rencontre == l:
		rencontre = null
	ami_fait.emit(l.qui)


func oublie_par(id: String) -> void:
	if carnet.amis.has(id) and not _oublieux.has(id):
		_oublieux[id] = true
		noter("Le %s ne nous reconnaît plus." % nom(id))
		change.emit()


func oublier(id: String) -> void:
	var l := fil_de(id)
	if l:
		l.partir("oublie", {"t": "adieu"})
	carnet.oublier(id)
	change.emit()


func a_oublie(id: String) -> bool:
	return _oublieux.has(id)


# --- Entre amis ---------------------------------------------------------------------------------------------

func ami_arrive(l: Lien) -> void:
	for autre in presents():
		if autre != l and autre.qui == l.qui:
			# Deux fils avec le même ami : chacun de son côté garde celui qu'a tendu le plus petit nom.
			if autre.premier == l.premier or l.premier == (carnet.moi < l.qui):
				autre.couper("double")
			else:
				l.couper("double")
				return
	_oublieux.erase(l.qui)
	var ami: Dictionary = carnet.amis[l.qui]
	var port := int(_croises.get(l.qui, {}).get("port", ami.get("port", ports[0])))
	if ami.get("adresse", "") != l.adresse or int(ami.get("port", 0)) != port:
		ami["adresse"] = l.adresse
		ami["port"] = port
		carnet.ranger()
	noter("Le %s est là." % nom(l.qui))
	_dire_ma_liste(l)
	change.emit()


func _dire_ma_liste(l: Lien) -> void:
	l.ecrire({"t": "liste", "regnes": coffre.entrees.values().map(_pour.bind(l)), "effaces": carnet.effaces.keys(), "joue": coffre.en_jeu, "version": coffre.version})


## Ce qu'on dit à cet ami d'un de nos règnes. « vide » : depuis la dernière page qu'il a eue, on n'y a fait que marcher.
func _pour(e: Dictionary, l: Lien) -> Dictionary:
	return e.merged({"vide": carnet.socle(l.qui, e["id"]) == e["fond"]}, true)


## Les archives ont changé, ou l'on vient d'ouvrir ou de fermer un règne : les amis refont leurs comptes.
func tout_redire() -> void:
	for l in presents():
		_dire_ma_liste(l)
		_accorder(l)


func jouer(id: String) -> void:
	if coffre.en_jeu != id:
		coffre.en_jeu = id
		tout_redire()


## Une lettre d'un ami.
func lettre(l: Lien, d: Dictionary, octets: PackedByteArray) -> void:
	match d["t"]:
		"liste":
			l.liste.clear()
			for r in (d["regnes"] if d.get("regnes") is Array else []):
				var e := Coffre.lire_etiquette(r) if r is Dictionary else {}
				if not e.is_empty():
					l.liste[e["id"]] = e
			l.effaces = d["effaces"] if d.get("effaces") is Array else []
			l.joue = str(d.get("joue", ""))
			l.version = int(d["version"]) if d.get("version") is float else 0
			l.a_dit_sa_liste = true
			l.envoyes.clear()
			l.refus.clear()
			_accorder(l)
			change.emit()
		"suite":
			_recevoir(l, d, octets)
		"recu":
			_noter_le_recu(l, d)
		"absorbe":
			var p := Suites.propre(d)
			var n := coffre.place_de(p["id"]) if not p.is_empty() else 0
			# Si les deux se sont effacés en même temps, un seul revient sur ses pas.
			if n > 0 and not (l.mis_a_part.get(p["id"], {}) == coffre.entrees[n]["horloge"] and carnet.moi < l.qui):
				coffre.absorber(p["id"], p["horloge"])
				_accorder(l)
				change.emit()
		"main":
			# Celui qui écoute enregistre et cesse de jouer sur-le-champ ; s'il ne le fait pas, la demande reste sans réponse.
			if coffre.en_jeu != "" and coffre.en_jeu == str(d.get("id")):
				main_demandee.emit(l, coffre.en_jeu)
			if coffre.en_jeu != str(d.get("id")):
				ceder(l, str(d.get("id")))
		"main_ok":
			l.joue = ""
			_accorder(l)
		"demande":
			var n := coffre.place_de(str(d.get("id")))
			if n > 0:
				_envoyer(l, n, true)
		"adieu":
			l.couper("absent")


## Notre part : tout ce que cet ami n'a pas encore, et qu'il peut prendre.
func _accorder(l: Lien) -> void:
	if l.etat != Lien.AMI or not l.a_dit_sa_liste:
		return
	l.pousse = Lien.maintenant()
	for n in coffre.entrees.keys():
		var e: Dictionary = coffre.entrees[n]
		var la_bas: Dictionary = l.envoyes.get(e["id"], l.liste.get(e["id"], {}))
		if la_bas.is_empty():
			if not l.effaces.has(e["id"]) and int(e["version"]) <= l.version:
				_envoyer(l, n)
			continue
		match Suites.comparer(e["horloge"], la_bas["horloge"]):
			Suites.PAREIL:
				if not l.envoyes.has(e["id"]):
					carnet.poser_le_socle(l.qui, e["id"], e["fond"])
			Suites.DEVANT:
				if l.joue != e["id"] and int(e["version"]) <= l.version:
					_envoyer(l, n)
			Suites.AILLEURS:
				if l.joue != e["id"] and coffre.en_jeu != e["id"]:
					_departager(l, n, la_bas)


## Deux suites du même règne. Les deux appareils font le même calcul ; celui qui a la moins longue la met à part, et le dit
## à l'autre, qui peut alors lui envoyer la sienne. Une suite où l'on n'a fait que marcher s'oublie sans bruit.
func _departager(l: Lien, n: int, la_bas: Dictionary) -> void:
	var e := _pour(coffre.entrees[n], l)
	if Suites.l_emporte(e, la_bas) or l.mis_a_part.get(e["id"], {}) == e["horloge"]:
		return
	if e["vide"]:
		l.mis_a_part[e["id"]] = e["horloge"]
		l.ecrire({"t": "absorbe", "id": e["id"], "horloge": e["horloge"]})
		return
	var deja := coffre.place_de(Suites.nom_de_branche(e)) > 0
	var place := coffre.mettre_a_part(n)
	if place == 0:
		l.refus[e["id"]] = "plein"
		return
	l.mis_a_part[e["id"]] = e["horloge"]
	l.ecrire({"t": "absorbe", "id": e["id"], "horloge": e["horloge"]})
	if not deja:
		noter("Deux suites du règne %s : j'en range une au %s." % [Parties.ROMAINS[n], Parties.ROMAINS[place]])
		arrivee.emit({"id": coffre.entrees[place]["id"], "place": place, "qui": l.qui, "avis": "part", "de": n})
	for autre in presents():
		_accorder(autre)


func _envoyer(l: Lien, n: int, voulu := false) -> void:
	var id: String = coffre.entrees[n]["id"]
	var colis := coffre.emballer(n, (l.liste.get(id, {}) as Dictionary).get("pieces", {}))
	l.envoyes[id] = (coffre.entrees[n] as Dictionary).duplicate(true)
	var etiquette := _pour(colis[0], l)
	etiquette["t"] = "suite"
	etiquette["voulu"] = voulu
	l.ecrire(etiquette, colis[1])


func _recevoir(l: Lien, d: Dictionary, octets: PackedByteArray) -> void:
	var avis := coffre.ranger(d, octets, d.get("voulu") == true)
	var e := Coffre.lire_etiquette(d)
	if e.is_empty():
		return
	l.liste[e["id"]] = e
	l.ecrire({"t": "recu", "id": e["id"], "avis": avis})
	if avis in ["neuf", "avance"]:
		var place := coffre.place_de(e["id"])
		carnet.poser_le_socle(l.qui, e["id"], coffre.entrees[place]["fond"])
		noter("Règne %s : la dernière page vient du %s." % [Parties.ROMAINS[place], nom(l.qui)])
		arrivee.emit({"id": e["id"], "place": place, "qui": l.qui, "avis": avis})
		for autre in presents():
			if autre != l:
				_accorder(autre)
	elif avis == "ailleurs":
		_accorder(l)
	elif avis in ["version", "plein", "joue"]:
		l.refus[e["id"]] = avis
		if avis == "version":
			arrivee.emit({"id": e["id"], "place": 0, "qui": l.qui, "avis": avis})
	change.emit()


func _noter_le_recu(l: Lien, d: Dictionary) -> void:
	var id := str(d.get("id"))
	var parti: Dictionary = l.envoyes.get(id, {})
	if parti.is_empty():
		return
	match str(d.get("avis")):
		"neuf", "avance", "pareil":
			l.liste[id] = parti
			l.envoyes.erase(id)
			carnet.poser_le_socle(l.qui, id, parti["fond"])
			_accorder(l)
		"incomplet":
			if l.liste.has(id) and not (l.liste[id]["pieces"] as Dictionary).is_empty():
				l.liste[id]["pieces"] = {}
				l.envoyes.erase(id)
				_accorder(l)
	change.emit()


# --- Passer la main -----------------------------------------------------------------------------------------

## Prend la suite de ce règne : l'ami qui le joue l'enregistre, l'envoie et s'endort. Au plus tard au bout de `patience`
## secondes, on commence avec ce qu'on a. Si le jeu vient de s'ouvrir, on laisse d'abord aux amis le temps de répondre.
func prendre_la_main(id: String, patience := 6.0) -> void:
	var depart := Lien.maintenant()
	var demandes := []
	while Lien.maintenant() - depart < patience:
		for l in presents():
			if l.a_dit_sa_liste and l.joue == id and not demandes.has(l):
				demandes.append(l)
				l.ecrire({"t": "main", "id": id})
		if not _attendre_encore(id):
			return
		await get_tree().process_frame


func _attendre_encore(id: String) -> bool:
	if not _absents().is_empty() and _cherche < 3.0:
		return true
	return presents().any(func(l: Lien) -> bool: return not l.a_dit_sa_liste or l.joue == id or en_retard(l, id))


## Cet ami a-t-il, de ce règne, des pages que nous n'avons pas et que nous pouvons lire ?
func en_retard(l: Lien, id: String) -> bool:
	var n := coffre.place_de(id)
	var la_bas: Dictionary = l.liste.get(id, {})
	if n == 0 or la_bas.is_empty() or l.refus.get(id, "") in ["version", "plein"]:
		return false
	return Suites.comparer(coffre.entrees[n]["horloge"], la_bas["horloge"]) in [Suites.DERRIERE, Suites.AILLEURS]


## Peut-on prendre la suite de cet ami sans rien laisser derrière soi ?
func sans_perte(l: Lien, id: String) -> bool:
	var e := _pour(coffre.entrees[coffre.place_de(id)], l)
	return Suites.comparer(e["horloge"], l.liste[id]["horloge"]) == Suites.DERRIERE or (e["vide"] and not Suites.l_emporte(e, l.liste[id]))


## Le règne est enregistré, il ne se joue plus ici : à l'ami.
func ceder(l: Lien, id: String) -> void:
	_accorder(l)
	l.ecrire({"t": "main_ok", "id": id})


# --- Ce que l'écran montre --------------------------------------------------------------------------------------

## Les règnes que des amis ont et pas nous, avec la raison : « efface », « plein » ou « version ».
func dorment_ailleurs() -> Array:
	var l := []
	for fil in presents():
		for id in fil.liste:
			if coffre.place_de(id) == 0 and not l.any(func(r: Dictionary) -> bool: return r["id"] == id):
				var avis := coffre.jauger(fil.liste[id])
				if avis in ["efface", "plein", "version"]:
					l.append((fil.liste[id] as Dictionary).merged({"qui": fil.qui, "avis": avis}))
	return l


func faire_venir(id: String) -> void:
	for fil in presents():
		if fil.liste.has(id):
			fil.ecrire({"t": "demande", "id": id})
			return


## Une phrase pour la fiche d'un ami présent.
func ou_en_est(l: Lien) -> String:
	if not l.a_dit_sa_liste:
		return "Il ouvre son sac."
	if l.joue != "":
		var n := coffre.place_de(l.joue)
		return "On y joue le règne %s." % Parties.ROMAINS[n] if n > 0 else "On y joue un règne inconnu ici."
	for n in coffre.entrees:
		var e: Dictionary = coffre.entrees[n]
		if l.envoyes.has(e["id"]) and l.refus.get(e["id"], "") == "":
			return "Pixel est en route."
		if l.refus.get(e["id"], "") == "plein":
			return "Deux suites du règne %s, et plus une place : effacez un règne." % Parties.ROMAINS[n]
	return "Vos règnes sont à jour."
