extends RefCounted
## Un fil entre deux appareils : la connexion, la poignée de main, puis des lettres fermées au cachet (cachet.gd). Une lettre
## a un en-tête et, parfois, des octets. Le fil ne sait rien des règnes : c'est colombier.gd qui lit et qui répond.
##
## Deux amis se saluent : chacun prouve qu'il a la clé, sans la dire. Deux inconnus font connaissance, si les deux pigeonniers
## sont ouverts : chacun envoie une moitié de clé que l'autre seul peut lire (RSA), et les deux écrans montrent trois dessins
## tirés de tout ce qui vient de se dire. Si quelqu'un s'est glissé au milieu, les dessins diffèrent ; le gage, donné avant
## de connaître le hasard de l'autre, l'empêche d'en essayer jusqu'à tomber juste.

const Cachet := preload("res://scripts/cachet.gd")
const Suites := preload("res://scripts/suites.gd")

enum { APPEL, SALUT, RENCONTRE, AMI, FINI }

const LANGUE := 1               # la version de ces échanges
const PATIENCE := 8.0           # secondes, pour se joindre et se reconnaître
const REFLEXION := 180.0        # pour comparer les trois dessins
const SILENCE := 45.0           # un ami qui ne dit plus rien pendant ce temps est parti (charger la ville prend du temps)
const CLAIR_MAX := 4096         # avant de se connaître, on n'écoute pas de longs discours
const FERME_MAX := 8 << 20

var colombier: Node
var premier := false            # c'est nous qui avons appelé
var adresse := ""
var etat := APPEL
var qui := ""                   # le nom de l'autre appareil
var sorte := ""                 # « pc », « telephone », « casque »
var modele := ""
var fin := ""                   # pourquoi le fil s'est coupé
var dessins := []               # pendant une rencontre : les trois rangs à comparer (colombier.gd, DESSINS)
var oui_ici := false
var oui_la_bas := false
# Ce que le colombier sait de cet ami.
var liste := {}                 # nom du règne -> ce que l'ami en a
var a_dit_sa_liste := false
var effaces := []               # les règnes qu'il a effacés
var envoyes := {}               # nom du règne -> ce qu'on vient de lui envoyer
var refus := {}                 # nom du règne -> pourquoi il ne l'a pas pris
var mis_a_part := {}            # nom du règne -> l'horloge de la suite qu'on lui a dit avoir mise à l'abri
var joue := ""                  # le règne ouvert chez lui en ce moment
var version := 0                # celle de son jeu
var fut_ami := false
var pousse := 0.0               # quand on lui a envoyé une page pour la dernière fois

var _flux: StreamPeerTCP
var _cachet: Cachet
var _entrant := PackedByteArray()
var _sortant := PackedByteArray()
var _debut := 0.0
var _ecoute := 0.0
var _parle := 0.0
var _attend := []               # les messages permis à cet instant de la poignée de main
var _mien := PackedByteArray()  # notre hasard, et le sien
var _sien := PackedByteArray()
var _gage := ""
var _sa_cle := ""
var _moitie := PackedByteArray()
var _cle := PackedByteArray()
var _remis := {}                # un message en attendant que notre clé soit prête


func _init(p_colombier: Node, flux: StreamPeerTCP, p_premier: bool, p_adresse: String, p_qui := "") -> void:
	colombier = p_colombier
	_flux = flux
	premier = p_premier
	adresse = p_adresse
	qui = p_qui
	_debut = maintenant()
	_ecoute = _debut
	_parle = _debut


static func maintenant() -> float:
	return Time.get_ticks_msec() * 0.001


static func appeler(p_colombier: Node, p_adresse: String, port: int, p_qui: String) -> RefCounted:
	var f := StreamPeerTCP.new()
	return new(p_colombier, f, true, p_adresse, p_qui) if f.connect_to_host(p_adresse, port) == OK else null


# --- Le fil --------------------------------------------------------------------------------------

func avancer() -> void:
	if etat == FINI:
		return
	_flux.poll()
	var t := maintenant()
	match _flux.get_status():
		StreamPeerTCP.STATUS_CONNECTING:
			if t - _debut > PATIENCE:
				couper("personne")
			return
		StreamPeerTCP.STATUS_CONNECTED:
			pass
		_:
			couper("coupe")
			return
	if etat == APPEL:
		_flux.set_no_delay(true)
		etat = SALUT
		_attend = [] if premier else ["salut", "rencontre"]
		if premier:
			_saluer()
	if not _remis.is_empty() and colombier.cle_prete():
		var d := _remis
		_remis = {}
		_se_presenter(d)
	_lire()
	if etat == FINI:
		return
	if etat == AMI:
		if t - _ecoute > SILENCE:
			couper("silence")
			return
		if t - _parle > SILENCE / 3.0:
			ecrire({"t": "vivant"})
	elif t - _debut > (REFLEXION if etat == RENCONTRE else PATIENCE):
		couper("trop long")
		return
	_ecrire()


func couper(pourquoi: String) -> void:
	if etat == FINI:
		return
	etat = FINI
	fin = pourquoi
	_flux.disconnect_from_host()


## Une dernière lettre, puis on raccroche.
func partir(pourquoi: String, d := {}) -> void:
	if etat != FINI and _flux.get_status() == StreamPeerTCP.STATUS_CONNECTED:
		if not d.is_empty():
			if _cachet:
				ecrire(d)
			else:
				_dire(d)
		vider(200)
	couper(pourquoi)


func _lire() -> void:
	for tour in 32:
		var n := _flux.get_available_bytes()
		var r: Array = _flux.get_partial_data(mini(n, 1 << 16)) if n > 0 else [FAILED, PackedByteArray()]
		if r[0] != OK or (r[1] as PackedByteArray).is_empty():
			break
		_entrant.append_array(r[1])
	while etat != FINI and _entrant.size() >= 4:
		var n := _entrant.decode_u32(0)
		if n > (FERME_MAX if _cachet else CLAIR_MAX):
			couper("trop gros")
			return
		if _entrant.size() < 4 + n:
			return
		var l := _entrant.slice(4, 4 + n)
		_entrant = _entrant.slice(4 + n)
		_ecoute = maintenant()
		_recevoir(l)


func _recevoir(l: PackedByteArray) -> void:
	if _cachet == null:
		var d := _dictionnaire(l)
		if d.get("t") is String and _attend.has(d["t"]):
			_se_presenter(d)
		else:
			couper("charabia")
		return
	var clair := _cachet.ouvrir(l)
	var n := clair.decode_u32(0) if clair.size() >= 4 else 0
	var entete := _dictionnaire(clair.slice(4, 4 + n)) if n > 0 and clair.size() >= 4 + n else {}
	if not (entete.get("t") is String):
		couper("cachet brise")
	elif etat == RENCONTRE:
		_repondre(entete)
	else:
		colombier.lettre(self, entete, clair.slice(4 + n))


static func _dictionnaire(l: PackedByteArray) -> Dictionary:
	var j := JSON.new()
	return j.data if j.parse(l.get_string_from_utf8()) == OK and j.data is Dictionary else {}


## Une lettre fermée : à un ami, ou à celui qui va le devenir.
func ecrire(entete: Dictionary, octets := PackedByteArray()) -> void:
	if etat == FINI or _cachet == null:
		return
	var e := JSON.stringify(entete).to_utf8_buffer()
	_poster(_cachet.fermer(_longueur(e.size()) + e + octets))


## Un mot en clair, avant de se connaître.
func _dire(d: Dictionary) -> void:
	_poster(JSON.stringify(d).to_utf8_buffer())


func _poster(o: PackedByteArray) -> void:
	_sortant.append_array(_longueur(o.size()))
	_sortant.append_array(o)
	_parle = maintenant()


static func _longueur(n: int) -> PackedByteArray:
	var b := PackedByteArray()
	b.resize(4)
	b.encode_u32(0, n)
	return b


func _ecrire() -> void:
	while not _sortant.is_empty() and etat != FINI:
		var bout := _sortant.slice(0, 1 << 16)
		var r := _flux.put_partial_data(bout)
		if r[0] != OK:
			couper("coupe")
			return
		if int(r[1]) > 0:
			_sortant = _sortant.slice(int(r[1]))
		if int(r[1]) < bout.size():
			return


## Tout ce qui attend part maintenant : le jeu se ferme, ou Android va l'endormir. `patience` en millisecondes.
func vider(patience: int) -> void:
	var jusqu_a := Time.get_ticks_msec() + patience
	_ecrire()
	while not _sortant.is_empty() and etat != FINI and Time.get_ticks_msec() < jusqu_a:
		OS.delay_msec(4)
		_flux.poll()
		_ecrire()


# --- Se reconnaître --------------------------------------------------------------------------------

func _saluer() -> void:
	if colombier.carnet.amis.has(qui):
		_mien = Crypto.new().generate_random_bytes(16)
		_dire({"t": "salut", "v": LANGUE, "id": colombier.carnet.moi, "n": _mien.hex_encode()})
		_attend = ["salut", "inconnu"]
	else:
		_proposer()


## Ce que seul un ami peut écrire : les deux noms et les deux hasards du jour, signés de la clé partagée.
func _preuve(role: String) -> PackedByteArray:
	var moi: String = colombier.carnet.moi
	var noms := role + (moi + qui if premier else qui + moi)
	return Cachet.signer(colombier.carnet.cle(qui), noms.to_utf8_buffer() + (_mien + _sien if premier else _sien + _mien))


func _se_presenter(d: Dictionary) -> void:
	match d["t"]:
		"salut":
			if d.get("id") == colombier.carnet.moi:
				couper("moi")            # la box nous a donné l'ancienne adresse d'un ami : on s'appelle soi-même
				return
			if not Suites.est_un_nom(d.get("id"), 6) or not Suites.est_un_nom(d.get("n"), 16) or (premier and d["id"] != qui):
				couper("charabia")
				return
			qui = d["id"]
			_sien = (d["n"] as String).hex_decode()
			if premier:
				if Cachet.pareil(_preuve("hote"), _hexa(d.get("preuve"))):
					_dire({"t": "preuve", "preuve": _preuve("visiteur").hex_encode()})
					_entre_amis()
				else:
					_plus_connu()
			elif colombier.carnet.amis.has(qui):
				_mien = Crypto.new().generate_random_bytes(16)
				_dire({"t": "salut", "id": colombier.carnet.moi, "n": _mien.hex_encode(), "preuve": _preuve("hote").hex_encode()})
				_attend = ["preuve", "rencontre"]
			elif colombier.porte:
				_dire({"t": "inconnu", "id": colombier.carnet.moi})
				_attend = ["rencontre"]
			else:
				partir("inconnu", {"t": "inconnu", "id": colombier.carnet.moi})
		"preuve":
			if Cachet.pareil(_preuve("visiteur"), _hexa(d.get("preuve"))):
				_entre_amis()
			else:
				couper("fausse preuve")
		"inconnu":
			if d.get("id") == qui:
				_plus_connu()
			else:
				couper("quelqu'un d'autre")          # il habite maintenant à l'ancienne adresse de notre ami
		_:
			_faire_connaissance(d)


## Cet ami ne nous reconnaît plus : il a été réinstallé, ou son carnet nous a oubliés.
func _plus_connu() -> void:
	colombier.oublie_par(qui)
	_proposer()


static func _hexa(v: Variant) -> PackedByteArray:
	return (v as String).hex_decode() if v is String and (v as String).is_valid_hex_number() and (v as String).length() % 2 == 0 else PackedByteArray()


func _entre_amis() -> void:
	var ami: Dictionary = colombier.carnet.amis[qui]
	sorte = ami["sorte"]
	modele = ami["modele"]
	_cachet = Cachet.new(colombier.carnet.cle(qui), _mien + _sien if premier else _sien + _mien, premier)
	_devenir_ami()


# --- Faire connaissance ----------------------------------------------------------------------------

func _proposer() -> void:
	if not colombier.porte:
		couper("porte fermee")
		return
	_attend = []
	if not colombier.cle_prete():
		_remis = {"t": "moi"}
		return
	_mien = Crypto.new().generate_random_bytes(32)
	_dire({"t": "rencontre", "v": LANGUE, "id": colombier.carnet.moi, "s": colombier.sorte, "cle": colombier.cle_publique, "gage": _empreinte(_mien).hex_encode()})
	_attend = ["rencontre"]


func _faire_connaissance(d: Dictionary) -> void:
	match d["t"]:
		"moi":
			_proposer()
		"rencontre":
			if not Suites.est_un_nom(d.get("id"), 6) or not (d.get("cle") is String) or not (d.get("s") is String) or (premier and qui != "" and d["id"] != qui):
				couper("charabia")
			elif not colombier.porte or (not premier and not colombier.laisser_entrer(self, d["id"])):
				couper("porte fermee")
			elif not colombier.cle_prete():
				_remis = d
			elif premier:
				qui = d["id"]
				sorte = d["s"]
				_sa_cle = d["cle"]
				_sien = _hexa(d.get("n"))
				_dire({"t": "hasard", "n": _mien.hex_encode(), "moitie": _envoyer_la_moitie()})
				_attend = ["moitie"]
			else:
				qui = d["id"]
				sorte = d["s"]
				_sa_cle = d["cle"]
				_gage = str(d.get("gage"))
				_mien = Crypto.new().generate_random_bytes(32)
				_dire({"t": "rencontre", "id": colombier.carnet.moi, "s": colombier.sorte, "cle": colombier.cle_publique, "n": _mien.hex_encode()})
				_attend = ["hasard"]
		"hasard":
			_sien = _hexa(d.get("n"))
			if _sien.size() != 32 or _empreinte(_sien).hex_encode() != _gage:
				couper("faux gage")
				return
			_dire({"t": "moitie", "moitie": _envoyer_la_moitie()})
			_conclure(d)
		"moitie":
			_conclure(d)


func _envoyer_la_moitie() -> String:
	_moitie = Crypto.new().generate_random_bytes(32)
	var cle := CryptoKey.new()
	if cle.load_from_string(_sa_cle, true) != OK:
		return ""
	return Marshalls.raw_to_base64(Crypto.new().encrypt(cle, _moitie))


## Les deux moitiés sont là : la clé, et les trois dessins que les deux écrans doivent montrer.
func _conclure(d: Dictionary) -> void:
	var leur: PackedByteArray = Crypto.new().decrypt(colombier.cle_secrete, Marshalls.base64_to_raw(str(d.get("moitie", ""))))
	if leur.size() != 32 or _sien.size() != 32:
		couper("charabia")
		return
	var moi: Array = [colombier.carnet.moi, colombier.sorte, colombier.cle_publique, _mien.hex_encode()]
	var lui: Array = [qui, sorte, _sa_cle, _sien.hex_encode()]
	var dit := _empreinte(JSON.stringify([LANGUE, moi, lui] if premier else [LANGUE, lui, moi]).to_utf8_buffer())
	_cle = Cachet.signer(_moitie + leur if premier else leur + _moitie, "amis".to_utf8_buffer() + dit)
	var tirage := _empreinte("dessins".to_utf8_buffer() + dit)
	dessins = range(3).map(func(k: int) -> int: return tirage.decode_u16(k * 2) % colombier.DESSINS.size())
	_cachet = Cachet.new(_cle, _mien + _sien if premier else _sien + _mien, premier)
	etat = RENCONTRE
	_debut = maintenant()
	colombier.rencontre_prete(self)


static func _empreinte(o: PackedByteArray) -> PackedByteArray:
	var h := HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	h.update(o)
	return h.finish()


## Le joueur a comparé : ce sont les mêmes.
func accepter() -> void:
	if etat == RENCONTRE and not oui_ici:
		oui_ici = true
		ecrire({"t": "oui", "modele": colombier.modele})
		_si_les_deux()


func refuser() -> void:
	partir("refus", {"t": "non"} if _cachet else {})


func _repondre(d: Dictionary) -> void:
	if d["t"] == "oui":
		oui_la_bas = true
		modele = str(d.get("modele", "")).left(40)
		_si_les_deux()
	else:
		couper("refus")


func _si_les_deux() -> void:
	if oui_ici and oui_la_bas:
		colombier.nouvel_ami(self, Marshalls.raw_to_base64(_cle))
		_devenir_ami()


func _devenir_ami() -> void:
	etat = AMI
	fut_ami = true
	colombier.ami_arrive(self)
