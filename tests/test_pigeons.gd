extends RefCounted
## Tests du pigeonnier (v46) : la même partie sur plusieurs appareils. Deux ou trois appareils vivent ici dans le même
## programme, chacun avec son carnet et son coffre, et se parlent pour de vrai par le réseau de la machine (127.0.0.1).
## Appelé par test_auto.gd avec --pigeons-seuls. --parties=suites,coffre,rencontre,regles,flaner,main,ecran : seulement celles-là.

const Suites := preload("res://scripts/suites.gd")
const Carnet := preload("res://scripts/carnet.gd")
const Coffre := preload("res://scripts/coffre.gd")
const Cachet := preload("res://scripts/cachet.gd")
const Lien := preload("res://scripts/lien.gd")
const Colombier := preload("res://scripts/colombier.gd")
const Parties := preload("res://scripts/parties.gd")
const Menus := preload("res://tests/test_menus.gd")

var t: Node             # test_auto.gd
var h: Node3D           # l'histoire
var arbre: SceneTree
var _numero := 0


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	arbre = t.get_tree()
	seed(1409)
	var parties := {"suites": _suites, "coffre": _coffre, "rencontre": _rencontre, "regles": _regles, "flaner": _flaner, "main": _main, "ecran": _ecran}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await (parties[nom] as Callable).call()
			print("pigeons : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

func _verifier(vrai: bool, mot: String) -> void:
	t._verifier(vrai, mot)


## Attend que ce soit vrai, en vraies secondes : le réseau ne suit pas l'horloge des essais.
func _jusqua(quoi: Callable, secondes := 12.0) -> bool:
	var fin := Time.get_ticks_msec() + int(secondes * 1000.0)
	while Time.get_ticks_msec() < fin:
		if quoi.call():
			return true
		OS.delay_msec(2)
		await arbre.process_frame
	return false


func _pendant(secondes: float) -> void:
	await _jusqua(func() -> bool: return false, secondes)


## Un appareil tout neuf : son carnet, son coffre vide, son colombier.
class Appareil:
	var nom := ""
	var carnet: Carnet
	var coffre: Coffre
	var colombier: Colombier
	var arrivees := []
	var demandes := []

	func _init(p_nom: String, dossier: String, version := Coffre.du_jeu()) -> void:
		nom = p_nom
		DirAccess.make_dir_recursive_absolute(dossier)
		carnet = Carnet.new(dossier + "/pigeonnier.json")
		coffre = Coffre.new(carnet, version, dossier + "/parties")

	func ouvrir(ou: Node, sorte: String) -> void:
		colombier = Colombier.new(carnet, coffre)
		colombier.name = "Colombier_" + nom
		colombier.sorte = sorte
		colombier.modele = nom
		colombier.essai = true
		colombier.arrivee.connect(func(q: Dictionary) -> void: arrivees.append(q))
		colombier.main_demandee.connect(func(_l: RefCounted, id: String) -> void: demandes.append(id))
		ou.add_child(colombier)

	func fermer() -> void:
		if colombier:
			colombier.free()
			colombier = null

	## Un règne d'essai à cette place : tant d'écus, tant de secondes de règne.
	func commencer(n: int, argent: int, duree := 100, version := Coffre.du_jeu()) -> String:
		var p := Suites.neuve(carnet.moi)
		_ecrire(n, p, argent, duree, version)
		return p["id"]

	## Une page de plus.
	func continuer(n: int, argent: int, duree: int) -> void:
		_ecrire(n, Suites.avancer(coffre.entrees[n], carnet.moi), argent, duree, coffre.version)

	func _ecrire(n: int, p: Dictionary, argent: int, duree: int, version: int) -> void:
		Parties.ecrire(coffre._chemin(n), {"schema": Parties.SCHEMA, "pigeon": p, "survie": {"argent": argent}, "gens": {"tetes": {"yuki": argent}},
			"fiche": {"date": 1700000000 + duree, "duree": duree, "surnom": "le " + nom, "lieu": "Rue " + nom, "version": str(version)}})
		coffre.relire_la_place(n)

	func argent(n: int) -> int:
		return int((Parties.lire(coffre._chemin(n)).get("survie", {}) as Dictionary).get("argent", -1))

	func bourse(id: String) -> int:
		return argent(coffre.place_de(id)) if coffre.place_de(id) > 0 else -1

	func image(n: int, piece: String, teinte: Color) -> void:
		var im := Image.create(64, 36, false, Image.FORMAT_RGB8)
		im.fill(teinte)
		im.save_jpg(coffre._chemin(n, piece), 0.8)


func _appareil(nom: String, version := Coffre.du_jeu()) -> Appareil:
	_numero += 1
	var dossier := "user://essai_%d_%s" % [_numero, nom]
	_vider(dossier)
	return Appareil.new(nom, dossier, version)


## Ce qu'un essai d'avant a pu laisser là.
static func _vider(dossier: String) -> void:
	if DirAccess.dir_exists_absolute(dossier):
		for f in DirAccess.get_files_at(dossier):
			DirAccess.remove_absolute(dossier + "/" + f)
		for d in DirAccess.get_directories_at(dossier):
			_vider(dossier + "/" + d)


## Deux appareils déjà amis, comme après une rencontre.
func _amis(a: Appareil, b: Appareil) -> void:
	var cle := Marshalls.raw_to_base64(Crypto.new().generate_random_bytes(32))
	a.carnet.ajouter(b.carnet.moi, {"sorte": "telephone", "modele": b.nom, "cle": cle, "vu": 0, "adresse": "", "port": 0}, [])
	b.carnet.ajouter(a.carnet.moi, {"sorte": "pc", "modele": a.nom, "cle": cle, "vu": 0, "adresse": "", "port": 0}, [])


func _relies(a: Appareil, b: Appareil) -> bool:
	var x: Lien = a.colombier.fil_de(b.carnet.moi)
	var y: Lien = b.colombier.fil_de(a.carnet.moi)
	return x != null and y != null and x.a_dit_sa_liste and y.a_dit_sa_liste


## Chacun des deux a tout ce que l'autre a, à la même page.
func _d_accord(a: Appareil, b: Appareil) -> bool:
	return a.coffre.entrees.size() == b.coffre.entrees.size() and a.coffre.entrees.values().all(func(e: Dictionary) -> bool:
		var n := b.coffre.place_de(e["id"])
		return n > 0 and b.coffre.entrees[n]["horloge"] == e["horloge"])


func _etat(a: Appareil) -> String:
	return "%s %s" % [a.nom, a.coffre.entrees.values().map(func(e: Dictionary) -> String: return "%d:%s%s" % [e["place"], (e["id"] as String).left(4), e["horloge"].values()])]


# --- Comparer deux suites -------------------------------------------------------------------

func _suites() -> void:
	var a := Suites.nom_secret(6)
	var b := Suites.nom_secret(6)
	var p := Suites.neuve(a)
	var q := Suites.avancer(p, b)
	var r := Suites.avancer(p, a)
	_verifier(Suites.comparer(p["horloge"], p["horloge"]) == Suites.PAREIL, "une suite n'est pas pareille à elle-même")
	_verifier(Suites.comparer(q["horloge"], p["horloge"]) == Suites.DEVANT and Suites.comparer(p["horloge"], q["horloge"]) == Suites.DERRIERE, "une page de plus ne met pas devant")
	_verifier(Suites.comparer(q["horloge"], r["horloge"]) == Suites.AILLEURS, "deux suites différentes passent pour la même")
	var f := Suites.fondre(q["horloge"], r["horloge"])
	_verifier(Suites.comparer(f, q["horloge"]) == Suites.DEVANT and Suites.comparer(f, r["horloge"]) == Suites.DEVANT, "la fusion n'est pas devant les deux")
	_verifier(p["horloge"] == {a: 1}, "avancer abîme l'horloge d'avant")
	# Un aller-retour par un fichier : les nombres reviennent à virgule, l'horloge doit rester la même.
	var lu := Suites.propre(JSON.parse_string(JSON.stringify(q)))
	_verifier(lu == q and Suites.nom_de_branche(lu) == Suites.nom_de_branche(q), "une horloge relue change (%s, %s)" % [lu, q])
	for faux in [null, 3, {}, {"id": "abc", "horloge": {a: 1}}, {"id": p["id"], "horloge": {}}, {"id": p["id"], "horloge": {"x": 1}}, {"id": p["id"], "horloge": {a: -1}},
			{"id": p["id"], "horloge": {a: "2"}}, {"id": p["id"], "horloge": [1]}]:
		_verifier(Suites.propre(faux).is_empty(), "une fausse horloge passe : %s" % faux)
	var x := {"duree": 100, "date": 5, "horloge": q["horloge"]}
	var y := {"duree": 90, "date": 9, "horloge": r["horloge"]}
	_verifier(Suites.l_emporte(x, y) and not Suites.l_emporte(y, x), "la plus longue suite ne l'emporte pas")
	y["duree"] = 100
	_verifier(Suites.l_emporte(y, x) and not Suites.l_emporte(x, y), "à durée égale, la dernière jouée ne l'emporte pas")
	y["date"] = 5
	_verifier(Suites.l_emporte(y, x) != Suites.l_emporte(x, y), "deux suites jumelles : les deux appareils ne tombent pas d'accord")
	x["vide"] = true
	x["duree"] = 5000
	_verifier(Suites.l_emporte(y, x) and not Suites.l_emporte(x, y), "une suite où l'on n'a fait que marcher l'emporte sur l'autre")
	# Le fond d'une partie : ce qui compte, sans le temps qui passe, et le même une fois relue.
	var p1 := {"quetes": {"Q01": "active"}, "survie": {"argent": 3, "faim": 80.5, "sac": {"pomme": 2}}, "chronique": {"duree": 12.123456, "metres": 40.0, "repas": 1.0},
		"squats": {"maisons": {"rue": {"vu": 1, "arrachees": 0, "feu": false, "meubles": [], "jours": {}}}}, "gens": {"tetes": {}}}
	var p2 := p1.duplicate(true)
	p2["survie"]["faim"] = 12.0
	p2["chronique"].merge({"duree": 900.0, "metres": 4000.0, "assis": 3.0}, true)
	p2["squats"]["maisons"] = {}
	p2["drapeaux"] = {"escalade.propose": true}
	_verifier(Parties.fond(p1) == Parties.fond(p2) and Parties.fond(p1) == Parties.fond(JSON.parse_string(JSON.stringify(p1))), "le temps qui passe change le fond d'une partie")
	for change in [["survie", "argent", 4], ["quetes", "Q02", "active"], ["chronique", "repas", 2.0], ["survie", "sac", {"pomme": 1}], ["squats", "maisons", {"rue": {"vu": 1, "arrachees": 1}}]]:
		var p3 := p1.duplicate(true)
		p3[change[0]][change[1]] = change[2]
		_verifier(Parties.fond(p3) != Parties.fond(p1), "un vrai changement passe inaperçu : %s" % [change])
	_verifier(p1["squats"]["maisons"]["rue"].has("vu") and p1["survie"]["faim"] == 80.5 and Parties.fond({}).length() == 16, "calculer le fond abîme la partie")
	# Le cachet : il s'ouvre chez l'ami, et nulle part ailleurs.
	var cle := Crypto.new().generate_random_bytes(32)
	var sel := Crypto.new().generate_random_bytes(32)
	var un := Cachet.new(cle, sel, true)
	var deux := Cachet.new(cle, sel, false)
	for taille in [1, 15, 16, 17, 5000]:
		var clair := Crypto.new().generate_random_bytes(taille)
		_verifier(deux.ouvrir(un.fermer(clair)) == clair, "une lettre de %d octets ne se relit pas" % taille)
	var lettre := un.fermer("vive le roi".to_utf8_buffer())
	for k in [0, 20, lettre.size() - 1]:
		var fausse := lettre.duplicate()
		fausse[k] = fausse[k] ^ 1
		_verifier(deux.ouvrir(fausse).is_empty(), "une lettre changée à l'octet %d s'ouvre" % k)
	_verifier(deux.ouvrir(lettre.slice(0, 40)).is_empty() and deux.ouvrir(PackedByteArray()).is_empty(), "une lettre coupée s'ouvre")
	_verifier(deux.ouvrir(lettre).get_string_from_utf8() == "vive le roi", "la bonne lettre ne s'ouvre plus après les fausses")
	_verifier(deux.ouvrir(lettre).is_empty(), "la même lettre s'ouvre deux fois")
	_verifier(Cachet.new(Crypto.new().generate_random_bytes(32), sel, false).ouvrir(un.fermer("x".to_utf8_buffer())).is_empty(), "une autre clé ouvre la lettre")


# --- Emballer et ranger ---------------------------------------------------------------------

## L'étiquette passe par du texte, comme sur le réseau.
func _porter(a: Appareil, n: int, b: Appareil, la_bas := {}, voulu := false) -> String:
	var colis := a.coffre.emballer(n, la_bas)
	return b.coffre.ranger(JSON.parse_string(JSON.stringify(colis[0])), colis[1], voulu)


func _coffre() -> void:
	var a := _appareil("gauche")
	var b := _appareil("droite")
	var id := a.commencer(2, 100)
	a.image(2, "image", Color.RED)
	a.image(2, "i1", Color.GREEN)
	Parties.ecrire(a.coffre._chemin(2, "m1"), Parties.lire(a.coffre._chemin(2)))
	_verifier(_porter(a, 2, b) == "neuf" and b.coffre.place_de(id) == 2 and b.argent(2) == 100, "un règne neuf n'arrive pas (%s)" % _etat(b))
	_verifier(b.coffre.entrees[2]["pieces"].size() == 3 and not Parties.lire(b.coffre._chemin(2, "m1")).is_empty(), "l'image ou le marque-page se perd (%s)" % b.coffre.entrees[2]["pieces"])
	_verifier((Parties.lire(b.coffre._chemin(2)).get("gens", {}) as Dictionary).has("tetes"), "les gens se perdent en route")
	_verifier(_porter(a, 2, b) == "pareil", "le même règne arrive deux fois")
	# Une page de plus d'un côté, puis de l'autre.
	b.continuer(2, 150, 200)
	_verifier(_porter(a, 2, b) == "vieux" and b.argent(2) == 150, "une vieille page en écrase une récente")
	_verifier(_porter(b, 2, a, a.coffre.entrees[2]["pieces"]) == "avance" and a.argent(2) == 150, "la page suivante n'arrive pas")
	_verifier(a.coffre.entrees[2]["pieces"].size() == 3, "une pièce déjà là se perd")
	# Un marque-page retiré là-bas disparaît ici ; une pièce qu'on nous prête à tort est réclamée.
	Parties.effacer_fichier(b.coffre._chemin(2, "m1"))
	b.continuer(2, 160, 210)
	_verifier(_porter(b, 2, a, a.coffre.entrees[2]["pieces"]) == "avance" and a.coffre.entrees[2]["pieces"].keys() == ["image"], "un marque-page retiré reste (%s)" % a.coffre.entrees[2]["pieces"])
	b.image(2, "image", Color.BLUE)
	b.continuer(2, 170, 220)
	_verifier(_porter(b, 2, a, b.coffre._empreintes(2)) == "incomplet" and a.argent(2) == 160, "une pièce manquante passe")
	_verifier(_porter(b, 2, a) == "avance" and a.argent(2) == 170, "le colis complet n'arrive pas")
	# Le règne ouvert ici ne bouge pas.
	b.continuer(2, 180, 230)
	a.coffre.en_jeu = id
	_verifier(_porter(b, 2, a) == "joue" and a.argent(2) == 170, "le règne en cours est remplacé sous les pieds du roi")
	a.coffre.en_jeu = ""
	# Un jeu plus récent écrit des choses que celui-ci ne sait pas lire : il ne doit pas les perdre.
	b.coffre.version += 1
	b.continuer(2, 190, 240)
	_verifier(_porter(b, 2, a) == "version" and a.argent(2) == 170, "une partie d'un jeu plus récent entre dans un vieux")
	b.coffre.version -= 1
	# Deux suites : l'une se met à part, sous un nom que les deux appareils calculent pareil.
	a.continuer(2, 500, 300)
	_verifier(_porter(b, 2, a) in ["ailleurs", "version"], "deux suites se confondent")
	var part := a.coffre.mettre_a_part(2)
	_verifier(part == 1 and a.argent(1) == 500 and a.coffre.mettre_a_part(2) == 1, "la suite mise à part se perd ou se dédouble (%s)" % _etat(a))
	_verifier(a.coffre.entrees[1]["id"] != id and FileAccess.file_exists(a.coffre._chemin(1, "image")), "la suite mise à part n'a pas de nom ou d'image à elle")
	# Six places, pas une de plus.
	for n in [3, 4, 5, 6]:
		a.commencer(n, n)
	b.commencer(5, 555)
	_verifier(_porter(b, 5, a) == "plein" and a.coffre.entrees.size() == 6, "un septième règne se glisse")
	a.continuer(2, 510, 310)
	_verifier(a.coffre.mettre_a_part(2) == 0 and a.argent(2) == 510, "sans place, la mise à part casse quelque chose")
	# Effacé ici, il ne revient que si on le demande.
	var cinq: String = b.coffre.entrees[5]["id"]
	Parties.effacer_fichier(a.coffre._chemin(6))
	a.coffre.relire()
	a.carnet.effacer(cinq)
	_verifier(_porter(b, 5, a) == "efface", "un règne effacé revient tout seul")
	_verifier(_porter(b, 5, a, {}, true) == "neuf" and a.bourse(cinq) == 555 and not a.carnet.effaces.has(cinq), "un règne effacé ne revient pas quand on le demande")
	# Des colis abîmés n'entrent pas, et ne changent rien.
	b.continuer(5, 556, 400)
	var colis := b.coffre.emballer(5)
	var bon: Dictionary = JSON.parse_string(JSON.stringify(colis[0]))
	var avant := _etat(a)
	var o: PackedByteArray = colis[1]
	var casses := [[bon, o.slice(0, o.size() / 2)], [bon, PackedByteArray()], [{}, o], [bon.merged({"partie": "x"}, true), o], [bon.merged({"partie": 3.0}, true), o],
		[bon.merged({"pieces": {"../../x": ["0011223344556677", 4.0]}}, true), o], [bon.merged({"pieces": {"image": ["0011223344556677", 50.0]}}, true), o + o],
		[bon.merged({"horloge": {"zz": 1}}, true), o], [bon.merged({"id": "../../../truc"}, true), o]]
	for c in casses:
		_verifier(a.coffre.ranger(c[0], c[1]) in ["abime", "incomplet"], "un colis abîmé entre : %s" % str(c[0]).left(160))
	_verifier(_etat(a) == avant and a.bourse(cinq) == 555, "un colis abîmé a changé le coffre")
	_verifier(a.coffre.ranger(bon, o) == "avance" and a.bourse(cinq) == 556, "le bon colis n'entre plus après les mauvais")
	# Une partie d'avant la v46 reçoit un nom.
	var c := _appareil("ancien")
	Parties.ecrire(c.coffre._chemin(1), {"schema": Parties.SCHEMA, "survie": {"argent": 12.0}, "fiche": {}})
	c.coffre.relire()
	var nom: String = c.coffre.entrees[1]["id"]
	c.coffre.relire()
	_verifier(nom.length() == 16 and c.coffre.entrees[1]["id"] == nom and c.argent(1) == 12, "une ancienne partie ne reçoit pas de nom durable")


# --- Faire connaissance ---------------------------------------------------------------------

func _rencontre() -> void:
	var a := _appareil("gauche")
	var b := _appareil("droite")
	a.commencer(1, 11)
	b.commencer(1, 22)
	a.ouvrir(t, "pc")
	b.ouvrir(t, "telephone")
	a.colombier.ouvrir_la_porte()
	await _pendant(2.0)
	_verifier(a.colombier.liens.is_empty() and a.colombier._croises.is_empty(), "un pigeonnier fermé répond à un inconnu")
	b.colombier.ouvrir_la_porte()
	_verifier(await _jusqua(func() -> bool: return a.colombier.rencontre != null and b.colombier.rencontre != null), "deux pigeonniers ouverts ne se trouvent pas (%s, %s)" % [a.colombier.journal, b.colombier.journal])
	if a.colombier.rencontre == null or b.colombier.rencontre == null:
		return
	_verifier(a.colombier.rencontre.dessins == b.colombier.rencontre.dessins and a.colombier.rencontre.dessins.size() == 3, "les deux écrans ne montrent pas les mêmes dessins")
	_verifier(a.colombier.rencontre.sorte == "telephone" and b.colombier.rencontre.sorte == "pc", "on ne sait pas à qui l'on parle")
	# Un seul a dit oui : rien ne passe.
	a.colombier.accepter()
	await _pendant(0.5)
	_verifier(a.carnet.amis.is_empty() and b.carnet.amis.is_empty() and a.coffre.entrees.size() == 1, "un seul oui suffit pour devenir amis")
	b.colombier.accepter()
	_verifier(await _jusqua(func() -> bool: return _relies(a, b) and _d_accord(a, b)), "après deux oui, les règnes ne passent pas (%s ; %s)" % [_etat(a), _etat(b)])
	_verifier(a.coffre.entrees.size() == 2 and a.argent(2) == 22 and b.argent(2) == 11, "chacun n'a pas le règne de l'autre (%s ; %s)" % [_etat(a), _etat(b)])
	_verifier(a.colombier.nom(b.carnet.moi) == "téléphone" and a.arrivees.size() == 1 and a.arrivees[0]["avis"] == "neuf", "l'arrivée ne se dit pas (%s)" % [a.arrivees])
	# Les portes refermées, le jeu relancé : ils se retrouvent sans rien demander.
	a.colombier.fermer_la_porte()
	b.colombier.fermer_la_porte()
	a.fermer()
	_verifier(await _jusqua(func() -> bool: return b.colombier.presents().is_empty()), "un appareil éteint passe pour présent")
	b.continuer(1, 33, 500)
	a.carnet = Carnet.new(a.carnet._chemin)
	a.coffre = Coffre.new(a.carnet, Coffre.du_jeu(), a.coffre.dossier)
	a.ouvrir(t, "pc")
	_verifier(await _jusqua(func() -> bool: return _relies(a, b) and _d_accord(a, b)), "deux amis ne se retrouvent pas tout seuls (%s ; %s)" % [a.colombier.journal, b.colombier.journal])
	_verifier(a.bourse(b.coffre.entrees[1]["id"]) == 33, "la page écrite pendant l'absence n'arrive pas")
	# Un troisième, inconnu, qui frappe à une porte fermée.
	var c := _appareil("curieux")
	c.ouvrir(t, "telephone")
	c.colombier.ouvrir_la_porte()
	await _pendant(2.5)
	_verifier(c.colombier.rencontre == null and c.coffre.entrees.is_empty(), "un inconnu entre par une porte fermée")
	# Il se fait passer pour un ami dont il n'a pas la clé.
	c.carnet.moi = b.carnet.moi
	c.carnet.ajouter(a.carnet.moi, {"sorte": "pc", "modele": "", "cle": Marshalls.raw_to_base64(Crypto.new().generate_random_bytes(32)), "vu": 0, "adresse": "127.0.0.1", "port": a.colombier._port}, [])
	c.colombier.fermer_la_porte()
	c.colombier.chercher()
	_verifier(await _jusqua(func() -> bool: return c.colombier.a_oublie(a.carnet.moi)), "un imposteur n'est pas démasqué (%s)" % [c.colombier.journal])
	_verifier(c.colombier.presents().is_empty() and c.coffre.entrees.is_empty() and a.colombier.fil_de(b.carnet.moi) != null, "un imposteur passe pour un ami, ou le chasse")
	c.fermer()
	# On rouvre pour un nouvel appareil, et l'on refuse ses dessins.
	var d := _appareil("autre")
	d.commencer(1, 77)
	d.ouvrir(t, "casque")
	a.colombier.ouvrir_la_porte()
	d.colombier.ouvrir_la_porte()
	_verifier(await _jusqua(func() -> bool: return a.colombier.rencontre != null and d.colombier.rencontre != null), "un troisième appareil ne peut pas faire connaissance")
	d.colombier.accepter()
	a.colombier.refuser()
	await _pendant(2.0)
	_verifier(not a.carnet.amis.has(d.carnet.moi) and d.carnet.amis.is_empty() and a.colombier.rencontre == null and d.colombier.rencontre == null, "un refus n'arrête rien")
	_verifier(a.coffre.entrees.size() == 2 and d.coffre.entrees.size() == 1, "un règne est passé malgré le refus")
	# On rouvre la porte : cette fois, c'est oui.
	a.colombier.ouvrir_la_porte()
	d.colombier.ouvrir_la_porte()
	_verifier(await _jusqua(func() -> bool: return a.colombier.rencontre != null and d.colombier.rencontre != null), "après un refus, on ne peut plus recommencer")
	a.colombier.accepter()
	d.colombier.accepter()
	_verifier(await _jusqua(func() -> bool: return _d_accord(a, d) and _d_accord(a, b)), "à trois, les règnes ne font pas le tour (%s ; %s ; %s)" % [_etat(a), _etat(b), _etat(d)])
	# Oublier : l'autre ne peut plus rien prendre.
	a.colombier.fermer_la_porte()
	a.colombier.oublier(d.carnet.moi)
	a.commencer(4, 44)
	await _pendant(2.5)
	_verifier(a.colombier.fil_de(d.carnet.moi) == null and d.coffre.entrees.size() == 3, "un appareil oublié continue de recevoir")
	for x in [a, b, d]:
		x.fermer()


# --- Les règles -----------------------------------------------------------------------------

func _regles() -> void:
	var a := _appareil("pc")
	var b := _appareil("tel")
	_amis(a, b)
	var id := a.commencer(1, 100)
	a.ouvrir(t, "pc")
	b.ouvrir(t, "telephone")
	_verifier(await _jusqua(func() -> bool: return _relies(a, b) and _d_accord(a, b)), "deux amis ne s'accordent pas (%s ; %s)" % [_etat(a), _etat(b)])
	# Chacun continue de son côté, sans se voir.
	a.fermer()
	b.fermer()
	a.continuer(1, 200, 1000)
	b.continuer(1, 300, 5000)
	b.continuer(1, 301, 5010)
	a.ouvrir(t, "pc")
	b.ouvrir(t, "telephone")
	_verifier(await _jusqua(func() -> bool: return _d_accord(a, b) and a.coffre.entrees.size() == 2), "deux suites ne se gardent pas toutes les deux (%s ; %s)" % [_etat(a), _etat(b)])
	_verifier(a.bourse(id) == 301 and b.bourse(id) == 301, "la plus longue suite ne garde pas sa place (%d, %d)" % [a.bourse(id), b.bourse(id)])
	var autre: Array = a.coffre.entrees.values().filter(func(e: Dictionary) -> bool: return e["id"] != id)
	_verifier(autre.size() == 1 and a.bourse(autre[0]["id"]) == 200 and b.bourse(autre[0]["id"]) == 200, "l'autre suite se perd")
	_verifier(a.arrivees.any(func(q: Dictionary) -> bool: return q["avis"] == "part"), "personne ne dit que deux suites existent (%s)" % [a.arrivees])
	# Rien ne bouge plus ensuite : pas de branche de branche.
	await _pendant(1.5)
	_verifier(a.coffre.entrees.size() == 2 and b.coffre.entrees.size() == 2, "les suites se multiplient")
	# Le règne ouvert chez l'un n'est pas remplacé ; quand il le referme, tout s'arrange.
	a.colombier.jouer(id)
	a.continuer(a.coffre.place_de(id), 400, 5100)
	b.continuer(b.coffre.place_de(id), 500, 9000)
	b.colombier.tout_redire()
	await _pendant(1.5)
	_verifier(a.bourse(id) == 400 and a.coffre.entrees.size() == 2, "le règne en cours a bougé (%d)" % a.bourse(id))
	_verifier(a.colombier.en_retard(a.colombier.fil_de(b.carnet.moi), id), "on ne sait pas que l'autre a une autre suite")
	a.colombier.jouer("")
	_verifier(await _jusqua(func() -> bool: return _d_accord(a, b) and a.coffre.entrees.size() == 3), "le règne refermé, rien ne s'arrange (%s ; %s)" % [_etat(a), _etat(b)])
	_verifier(a.bourse(id) == 500, "la plus longue suite ne revient pas")
	# Effacer ici n'efface pas là-bas, et ne revient pas.
	var n := b.coffre.place_de(id)
	b.carnet.effacer(id)
	Parties.effacer_fichier(b.coffre._chemin(n))
	b.coffre.relire()
	b.colombier.tout_redire()
	a.continuer(a.coffre.place_de(id), 501, 9001)
	a.colombier.tout_redire()
	await _pendant(1.5)
	_verifier(b.coffre.place_de(id) == 0 and a.coffre.place_de(id) > 0, "un règne effacé d'un côté revient, ou disparaît de l'autre")
	var dorment: Array = b.colombier.dorment_ailleurs()
	_verifier(dorment.size() == 1 and dorment[0]["id"] == id and dorment[0]["avis"] == "efface", "l'écran ne propose pas de le faire revenir (%s)" % [dorment])
	b.colombier.faire_venir(id)
	_verifier(await _jusqua(func() -> bool: return b.bourse(id) == 501), "le règne demandé ne revient pas")
	# Six places d'un côté, un septième règne de l'autre : il attend, et entre quand une place se libère.
	for k in range(1, 7):
		if not a.coffre.entrees.has(k):
			a.commencer(k, k)
	a.colombier.tout_redire()
	_verifier(await _jusqua(func() -> bool: return _d_accord(a, b)), "six règnes ne passent pas")
	# Le septième naît hors de vue, pendant que l'autre est éteint.
	b.fermer()
	var libere := a.coffre.place_de(id)
	var perdu: String = a.coffre.entrees[libere]["id"]
	a.carnet.effacer(perdu)
	Parties.effacer_fichier(a.coffre._chemin(libere))
	a.coffre.relire()
	var sept := a.commencer(libere, 777)
	b.ouvrir(t, "telephone")
	_verifier(await _jusqua(func() -> bool: return _relies(a, b)), "les deux appareils ne se retrouvent pas")
	await _pendant(1.0)
	_verifier(b.coffre.place_de(sept) == 0 and b.coffre.entrees.size() == 6 and b.colombier.dorment_ailleurs().any(func(r: Dictionary) -> bool: return r["id"] == sept and r["avis"] == "plein"),
		"le septième règne n'attend pas (%s, %s)" % [_etat(b), b.colombier.dorment_ailleurs()])
	b.carnet.effacer(perdu)
	Parties.effacer_fichier(b.coffre._chemin(b.coffre.place_de(perdu)))
	b.coffre.relire()
	b.colombier.tout_redire()
	_verifier(await _jusqua(func() -> bool: return b.bourse(sept) == 777), "une place libérée ne sert pas (%s)" % _etat(b))
	# Un jeu plus récent d'un côté : le vieux lui donne ses règnes, mais ne prend pas les siens.
	b.fermer()
	b.coffre.version += 1
	b.continuer(b.coffre.place_de(sept), 778, 8000)
	b.ouvrir(t, "telephone")
	_verifier(await _jusqua(func() -> bool: return _relies(a, b)), "deux versions du jeu ne se parlent plus")
	await _pendant(1.0)
	_verifier(a.bourse(sept) == 777 and b.bourse(sept) == 778, "un vieux jeu prend une partie qu'il ne sait pas lire (%d)" % a.bourse(sept))
	for x in [a, b]:
		x.fermer()


## Un appareil oublié, où l'on n'a fait que trois pas en attendant de se rendre compte : pas de règne en double pour si peu.
func _flaner() -> void:
	var a := _appareil("pc")
	var b := _appareil("tel")
	var c := _appareil("casque")
	_amis(a, b)
	var id := a.commencer(1, 100)
	a.ouvrir(t, "pc")
	b.ouvrir(t, "telephone")
	_verifier(await _jusqua(func() -> bool: return _relies(a, b) and _d_accord(a, b)), "deux amis ne s'accordent pas")
	# L'accusé de réception arrive un instant après la page.
	var commun := func(x: Appareil, y: Appareil) -> bool: return x.carnet.socle(y.carnet.moi, id) == x.coffre.entrees[1]["fond"] and y.carnet.socle(x.carnet.moi, id) == x.coffre.entrees[1]["fond"]
	_verifier(await _jusqua(commun.bind(a, b), 3.0), "le fond commun ne se retient pas")
	# Le PC avance pour de bon ; le téléphone, sans lui, marche longtemps pour rien.
	a.fermer()
	b.fermer()
	a.continuer(1, 200, 1000)
	b.continuer(1, 100, 9000)
	b.continuer(1, 100, 9100)
	a.ouvrir(t, "pc")
	b.ouvrir(t, "telephone")
	_verifier(await _jusqua(func() -> bool: return _relies(a, b) and _d_accord(a, b)), "une suite vide bloque l'échange (%s ; %s)" % [_etat(a), _etat(b)])
	_verifier(a.argent(1) == 200 and b.argent(1) == 200 and a.coffre.entrees.size() == 1 and b.coffre.entrees.size() == 1, "quelques pas font un règne de trop (%s ; %s)" % [_etat(a), _etat(b)])
	_verifier(not (a.arrivees + b.arrivees).any(func(q: Dictionary) -> bool: return q["avis"] == "part"), "Pixel annonce deux suites pour quelques pas")
	# Tous les deux n'ont fait que marcher : la plus longue reste, sans bruit non plus.
	await _jusqua(commun.bind(a, b), 3.0)
	a.fermer()
	b.fermer()
	a.continuer(1, 200, 10000)
	b.continuer(1, 200, 11000)
	a.ouvrir(t, "pc")
	b.ouvrir(t, "telephone")
	_verifier(await _jusqua(func() -> bool: return _relies(a, b) and _d_accord(a, b)) and a.coffre.entrees.size() == 1 and a.coffre.entrees[1]["duree"] == 11000, "deux promenades font deux règnes (%s ; %s)" % [_etat(a), _etat(b)])
	# Un troisième appareil n'a pas ce que les deux premiers ont en commun : là, rien ne se jette.
	_amis(a, c)
	c.ouvrir(t, "casque")
	_verifier(await _jusqua(func() -> bool: return _relies(a, c) and _d_accord(a, c) and commun.call(a, c)), "le troisième appareil ne reçoit rien")
	for x in [a, b, c]:
		x.fermer()
	b.continuer(1, 300, 12000)          # le téléphone avance et ne le dit qu'au PC
	a.ouvrir(t, "pc")
	b.ouvrir(t, "telephone")
	await _jusqua(func() -> bool: return _relies(a, b) and _d_accord(a, b) and commun.call(a, b))
	b.fermer()
	c.continuer(1, 400, 20000)          # le casque avance de son côté
	c.ouvrir(t, "casque")
	_verifier(await _jusqua(func() -> bool: return _relies(a, c) and _d_accord(a, c) and a.coffre.entrees.size() == 2), "à trois, une suite se perd (%s ; %s)" % [_etat(a), _etat(c)])
	_verifier(a.bourse(id) == 400 and a.coffre.entrees.values().any(func(e: Dictionary) -> bool: return a.argent(e["place"]) == 300), "la suite du téléphone s'est perdue chez les deux autres")
	# Le règne est ouvert ici, l'ami l'a mené plus loin : prendre sa suite ne laisse rien derrière, sauf si l'on a vraiment joué.
	await _jusqua(commun.bind(a, c), 3.0)
	a.fermer()
	c.fermer()
	a.continuer(1, 400, 20500)
	c.continuer(1, 450, 20400)
	a.ouvrir(t, "pc")
	a.colombier.jouer(id)
	c.ouvrir(t, "casque")
	await _jusqua(func() -> bool: return _relies(a, c))
	var fil: Lien = a.colombier.fil_de(c.carnet.moi)
	_verifier(a.colombier.en_retard(fil, id) and a.colombier.sans_perte(fil, id), "le PC ne sait pas qu'il peut se mettre à la page")
	a.continuer(1, 410, 20600)
	_verifier(a.colombier.en_retard(fil, id) and not a.colombier.sans_perte(fil, id), "le PC jetterait une page où il s'est passé quelque chose")
	for x in [a, c]:
		x.fermer()


# --- Passer la main -------------------------------------------------------------------------

func _main() -> void:
	var a := _appareil("pc")
	var b := _appareil("tel")
	_amis(a, b)
	var id := a.commencer(1, 100)
	a.ouvrir(t, "pc")
	b.ouvrir(t, "telephone")
	await _jusqua(func() -> bool: return _relies(a, b) and _d_accord(a, b))
	# Le roi est sur le PC. Le téléphone ouvre le même règne : le PC enregistre, envoie, et s'endort.
	a.colombier.jouer(id)
	await _jusqua(func() -> bool: return b.colombier.fil_de(a.carnet.moi).joue == id)
	_verifier(b.colombier.ou_en_est(b.colombier.fil_de(a.carnet.moi)) == "On y joue le règne I.", "on ne voit pas que l'autre joue")
	a.colombier.main_demandee.connect(func(_l: RefCounted, _r: String) -> void:
		a.continuer(1, 150, 400)
		a.colombier.jouer(""))
	var depart := Time.get_ticks_msec()
	await b.colombier.prendre_la_main(id)
	_verifier(b.argent(1) == 150 and a.demandes == [id], "la dernière page du PC n'arrive pas avant de commencer (%d)" % b.argent(1))
	_verifier(Time.get_ticks_msec() - depart < 2500, "passer la main prend %d ms" % (Time.get_ticks_msec() - depart))
	# Le téléphone joue, le PC suit ; puis on revient.
	b.colombier.jouer(id)
	b.continuer(1, 170, 500)
	b.colombier.fil_de(a.carnet.moi).pousse = -100.0
	_verifier(await _jusqua(func() -> bool: return a.argent(1) == 170), "le PC endormi ne suit pas la partie")
	# Le téléphone s'éteint en pleine partie : sa dernière page est partie avant lui.
	b.continuer(1, 180, 520)
	b.fermer()
	_verifier(await _jusqua(func() -> bool: return a.argent(1) == 180), "la dernière page se perd quand le jeu se ferme (%d)" % a.argent(1))
	_verifier(await _jusqua(func() -> bool: return a.colombier.presents().is_empty(), 3.0), "le PC croit encore le téléphone là")
	# Personne en face : on commence sans attendre longtemps.
	depart = Time.get_ticks_msec()
	await a.colombier.prendre_la_main(id)
	_verifier(Time.get_ticks_msec() - depart < 4500, "sans ami, on attend %d ms" % (Time.get_ticks_msec() - depart))
	# Celui qui joue ne répond pas : on commence quand même.
	b.ouvrir(t, "telephone")
	await _jusqua(func() -> bool: return _relies(a, b))
	b.colombier.jouer(id)
	await _jusqua(func() -> bool: return a.colombier.fil_de(b.carnet.moi).joue == id)
	depart = Time.get_ticks_msec()
	await a.colombier.prendre_la_main(id, 2.0)
	_verifier(Time.get_ticks_msec() - depart < 2600, "un ami muet bloque le jeu")
	for x in [a, b]:
		x.fermer()


# --- Dans le jeu ----------------------------------------------------------------------------

func _argent(place: int) -> int:
	return int((Parties.lire(Parties.fichier(place)).get("survie", {}) as Dictionary).get("argent", -1))


## Le vrai jeu et son livre d'un côté, un téléphone de l'autre : la rencontre, le règne qui s'en va, celui qui revient.
func _ecran() -> void:
	var principal: Node3D = t.principal
	var aides := Menus.new()
	aides.t = t
	aides.h = h
	aides.livre = principal.menu
	var fichier: String = h.get_script().fichier
	Parties.preparer()
	for n in range(1, Parties.PLACES + 1):
		Parties.effacer(n)
	for ami in Carnet.du_jeu().amis.keys():
		Carnet.du_jeu().oublier(ami)
	Parties.place = 1
	h.get_script().fichier = Parties.fichier(1)
	h.survie.argent = 1234
	h.sauvegarder()
	var id := Parties.nom_secret(1)
	# Tout ce qui se dit au pigeonnier a sa voix.
	var mots: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://donnees/colombier.json"))
	for cle in mots:
		for mot in mots[cle]:
			_verifier(aides._voix(mot[0], mot[1]), "pas de voix : %s, « %s »" % mot)
	# Ce qui compte comme une page de plus.
	Parties.geste = false
	h.survie.argent = 1235
	_verifier(not h.a_joue(), "un jeu auquel personne ne touche écrit des pages")
	h.survie.argent = 1234
	Parties.geste = true
	_verifier(not h.a_joue(), "ouvrir un menu écrit une page")
	h.sauvegarder()
	_verifier(Parties.geste and Parties.nom_secret(1) == id, "un menu ouvert puis fermé fait oublier ce qu'on a touché")
	h.survie.argent = 1235
	_verifier(h.a_joue(), "un achat ne fait pas une page")
	var avant: Dictionary = Parties.lire(Parties.fichier(1))["pigeon"]["horloge"]
	h.sauvegarder()
	_verifier(Parties.lire(Parties.fichier(1))["pigeon"]["horloge"].values()[0] == avant.values()[0] + 1.0 and not h.a_joue(), "la page de plus ne se compte pas")
	# Le pigeonnier s'ouvre dans le livre.
	var jeu: Colombier = Colombier.eveiller(arbre, true)
	jeu.essai = true
	await arbre.process_frame
	Colombier.on_joue(1)
	var tel := _appareil("tel")
	tel.ouvrir(t, "telephone")
	var page: Control = await aides._ouvrir("regne")
	await aides._presser(page, "Le pigeonnier")
	_verifier(jeu.porte and aides._lu(page).contains("même Wi-Fi"), "le pigeonnier ne s'ouvre pas dans le livre")
	page._pigeonnier._depuis = 15.0
	await aides._images(3)
	_verifier(principal.menu._mot.visible and aides._lu(page).contains("Toujours personne"), "personne ne vient, et Pixel ne dit rien (%s)" % aides._lu(page))
	tel.colombier.ouvrir_la_porte()
	_verifier(await _jusqua(func() -> bool: return jeu.rencontre != null and tel.colombier.rencontre != null, 20.0), "le livre et le téléphone ne se trouvent pas (%s)" % [jeu.journal])
	if jeu.rencontre == null or tel.colombier.rencontre == null:
		return
	await aides._images(2)
	var lu: String = aides._lu(page)
	_verifier(tel.colombier.rencontre.dessins.all(func(k: int) -> bool: return lu.contains(Colombier.DESSINS[k][1])), "la page ne montre pas les trois dessins (%s)" % lu)
	_verifier(not principal.menu._mot.visible, "Pixel dit encore qu'il n'y a personne (%s)" % principal.menu._mot.text)
	await aides._presser(page, "Oui, les trois mêmes")
	tel.colombier.accepter()
	_verifier(await _jusqua(func() -> bool: return tel.bourse(id) == 1235 and jeu.fil_de(tel.carnet.moi) != null), "le règne du livre n'arrive pas au téléphone (%s)" % _etat(tel))
	await aides._images(3)
	_verifier(aides._lu(page).contains("Le téléphone"), "la page ne montre pas le nouvel ami (%s)" % aides._lu(page))
	await aides._presser(page, "Carnet de vol")
	_verifier(aides._lu(page).contains("Le téléphone est là"), "le carnet de vol est vide")
	principal.menu.reculer()
	principal.menu.reculer()
	await aides._images(2)
	_verifier(principal.menu.ouvert and not jeu.porte and aides._lu(page).contains("La chronique"), "Retour ne referme pas le pigeonnier (%s)" % aides._lu(page).left(80))
	principal.menu.fermer()
	await aides._images(20)
	# Le téléphone l'a mené plus loin pendant qu'on jouait ici : Pixel le dit, une fois.
	var la := tel.coffre.place_de(id)
	h.survie.argent = 1236
	Parties.geste = true
	h.sauvegarder()
	h.survie.argent = 1237
	Parties.geste = true
	tel.continuer(la, 2000, 500)
	tel.colombier.tout_redire()
	_verifier(await _jusqua(func() -> bool: return h.bandeau.text.contains("igeonnier")), "personne ne dit que le règne continue ailleurs (%s)" % h.bandeau.text)
	_verifier(_argent(1) == 1236 and h.pret and not principal.has_node("Veille"), "la partie en cours a bougé toute seule")
	# Le téléphone ouvre le règne, et le livre est resté ouvert ici, au pigeonnier : on enregistre et l'on s'endort.
	await aides._ouvrir("regne")
	await aides._presser(page, "Le pigeonnier")
	_verifier(aides._lu(page).contains("Il a mené ce règne plus loin") and aides._bouton(page, "Prendre sa suite") != null, "la page ne propose pas de prendre la suite (%s)" % aides._lu(page))
	tel.colombier.main_demandee.connect(func(_l: RefCounted, _r: String) -> void:
		tel.continuer(tel.coffre.place_de(id), 1450, 900000)
		tel.colombier.jouer(""))
	await tel.colombier.prendre_la_main(id)
	_verifier(principal.has_node("Veille") and arbre.paused and not h.pret and not principal.menu.ouvert, "le jeu ne s'endort pas quand le règne part")
	_verifier(await _jusqua(func() -> bool: return _d_accord_avec(jeu.coffre, tel.coffre)), "les deux ne s'accordent pas (%s ; %s)" % [jeu.coffre.entrees, _etat(tel)])
	_verifier(tel.coffre.entrees.values().any(func(e: Dictionary) -> bool: return tel.argent(e["place"]) == 1237), "ce qui venait de se jouer ici s'est perdu (%s)" % _etat(tel))
	# Il y joue : la page arrive ici, sous les yeux du dormeur.
	tel.colombier.jouer(id)
	await _jusqua(func() -> bool: return jeu.fil_de(tel.carnet.moi) != null and jeu.fil_de(tel.carnet.moi).joue == id)
	tel.continuer(tel.coffre.place_de(id), 1400, 800000)
	tel.colombier.tout_redire()
	var ici: int = jeu.coffre.place_de(id)
	_verifier(await _jusqua(func() -> bool: return _argent(ici) == 1400), "la page du téléphone n'arrive pas pendant la veille (%d)" % _argent(ici))
	await aides._images(3)
	var veille: Node = principal.get_node("Veille")
	_verifier(aides._lu(veille).contains("Sa Majesté est sortie") and aides._lu(veille).contains("à l'instant") and aides._lu(veille).contains("téléphone"), "l'écran de veille ne dit rien (%s)" % aides._lu(veille))
	await jeu.prendre_la_main(id)
	_verifier(_argent(ici) == 1450, "le règne rappelé n'a pas sa dernière page (%d)" % _argent(ici))
	veille.queue_free()
	arbre.paused = false
	tel.fermer()
	jeu.queue_free()
	for n in range(1, Parties.PLACES + 1):
		Parties.effacer(n)
	Parties.place = 0
	h.get_script().fichier = fichier
	h.pret = true
	await aides._images(3)


func _d_accord_avec(a: Coffre, b: Coffre) -> bool:
	return a.entrees.size() == b.entrees.size() and a.entrees.values().all(func(e: Dictionary) -> bool:
		var n := b.place_de(e["id"])
		return n > 0 and b.entrees[n]["horloge"] == e["horloge"])
