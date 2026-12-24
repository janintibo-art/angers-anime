extends "res://scripts/page.gd"
## Le pigeonnier : la page d'où la partie passe d'un appareil à l'autre. Elle montre les appareils amis et où ils en sont, en
## fait connaître un nouveau en comparant trois dessins, et rend un règne que l'autre a encore. Le reste se fait tout seul :
## c'est colombier.gd qui appelle, compare et porte. L'écran-titre et la page « Règne » du livre l'ouvrent.

const Colombier := preload("res://scripts/colombier.gd")
const Parties := preload("res://scripts/parties.gd")
const Suites := preload("res://scripts/suites.gd")
const Archives := preload("res://scripts/archives.gd")
const TEXTES := "res://donnees/colombier.json"
const VUES := "user://accueil.cfg"
const MACHINES := {"pc": "appareil_pc", "telephone": "appareil_telephone", "casque": "appareil_casque"}

signal prendre(id: String)       # reprendre ici ce règne, qu'un ami a mené plus loin
signal bavarder(qui: String, texte: String)        # un texte vide : qu'il se taise

var colombier: Node
var _corps: VBoxContainer
var _dernier: Label
var _oubli := ""                 # l'ami qu'on s'apprête à oublier
var _carnet_ouvert := false
var _points := 0.0
var _livraison := -100.0
var _depuis := 0.0               # depuis quand on cherche sans trouver
var _seul_dit := false
var _cherche: Label
var _bas: HBoxContainer
var _a_refaire := false


## Une phrase du pigeonnier, [qui, texte] ; aucune ne revient avant que toutes aient servi, même d'un lancement à l'autre.
static func phrase(cle: String) -> Array:
	var toutes: Array = JSON.parse_string(FileAccess.get_file_as_string(TEXTES))[cle]
	var cfg := ConfigFile.new()
	cfg.load(VUES)
	var dites: Array = cfg.get_value("pigeonnier", cle, [])
	var neuves := range(toutes.size()).filter(func(i: int) -> bool: return not i in dites)
	if neuves.is_empty():
		dites = []
		neuves = range(toutes.size())
	var i: int = neuves.pick_random()
	cfg.set_value("pigeonnier", cle, dites + [i])
	cfg.save(VUES)
	return toutes[i]


## Le mot qui s'écrit sur un rideau baissé, le temps que la dernière page arrive. Une attente brève ne le montre pas.
static func patienter(rideau: Control) -> Label:
	var mot := Papeterie.titre("Pixel rapporte la dernière page…", 30, Apparence.OR_CLAIR)
	mot.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	mot.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	mot.modulate.a = 0.0
	Papeterie.remplir(rideau, mot)
	var tw := mot.create_tween()
	tw.tween_interval(0.35)
	tw.tween_property(mot, "modulate:a", 1.0, 0.25)
	return mot


func batir() -> void:
	var c := Papeterie.colonne(10)
	Papeterie.remplir(self, c)
	c.add_child(en_tete("pigeonnier", "Le pigeonnier", "Le même règne sur tous vos appareils, par le Wi-Fi de la maison."))
	_corps = Papeterie.colonne(12)
	c.add_child(Papeterie.defile(_corps))
	_bas = Papeterie.rangee(10)
	c.add_child(_bas)
	_dernier = Papeterie.court(Papeterie.texte("", 17, Papeterie.SEPIA, false))
	_dernier.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_bas.add_child(Papeterie.large(_dernier))
	_bas.add_child(Papeterie.bouton("Carnet de vol", func() -> void:
		_carnet_ouvert = not _carnet_ouvert
		rafraichir(), "", "Reponse"))


## « Retour », pour qui n'a pas d'autre pied de page.
func pied(action: Callable) -> void:
	_bas.add_child(Papeterie.bouton("Retour", action))


func entrer() -> void:
	colombier = Colombier.eveiller(get_tree(), true)
	principal.brancher(colombier)
	colombier.ouvrir_la_porte()
	if not colombier.change.is_connected(_a_change):
		colombier.change.connect(_a_change)
		colombier.arrivee.connect(_arrivee)
		colombier.ami_fait.connect(_ami_fait)
	_depuis = 0.0
	_seul_dit = false
	_carnet_ouvert = false
	_oubli = ""
	rafraichir()


func quitter() -> void:
	if colombier and colombier.porte:
		colombier.fermer_la_porte()


func _exit_tree() -> void:
	quitter()


func reculer() -> bool:
	if _carnet_ouvert:
		_carnet_ouvert = false
		rafraichir()
		return true
	return false


func _a_change() -> void:
	_a_refaire = true


func _process(delta: float) -> void:
	if colombier == null or not is_visible_in_tree():
		return
	# Jamais sous un doigt posé sur un bouton : il disparaîtrait avant d'avoir servi.
	if _a_refaire and not _corps.find_children("*", "BaseButton", true, false).any(func(b: BaseButton) -> bool: return b.is_pressed()):
		_a_refaire = false
		rafraichir()
	_points += delta
	if _cherche:
		_cherche.text = "Pixel fait le tour du quartier" + ".".repeat(int(_points * 1.6) % 4)
		_depuis += delta
		if _depuis > 14.0 and not _seul_dit and colombier.carnet.amis.is_empty():
			_seul_dit = true
			_dire("seul")
			rafraichir()


func _ami_fait(_id: String) -> void:
	Sons.jouer("jingle_bon", -6.0)
	_dire("ami")


func _dire(cle: String) -> void:
	var p := phrase(cle)
	bavarder.emit(p[0], p[1])


## Une seule annonce pour toute une livraison ; mais deux suites d'un même règne, cela se dit toujours.
func _arrivee(quoi: Dictionary) -> void:
	if quoi["avis"] == "part" or _points - _livraison > 25.0:
		_livraison = _points
		_dire({"part": "part", "version": "version"}.get(quoi["avis"], "arrivee"))


# --- Ce qu'on voit ----------------------------------------------------------------------------------------

func rafraichir() -> void:
	if _corps == null:
		return
	Papeterie.vider(_corps)
	_cherche = null
	if _carnet_ouvert:
		_carnet_de_vol()
	elif colombier.rencontre:
		if _seul_dit:                    # il disait justement qu'il n'y avait personne
			_seul_dit = false
			_depuis = 0.0
			Sons.taire()
			bavarder.emit("", "")
		_rencontre()
	else:
		for id in colombier.carnet.amis:
			_corps.add_child(_ami(id))
		_dormeurs()
		if not colombier.carnet.amis.is_empty():
			_corps.add_child(Papeterie.texte("Avant de partir en ville, ouvrez les deux jeux ensemble quelques secondes : l'écran-titre suffit, et la partie est dans votre poche.", 20, Papeterie.SEPIA))
		_chercher()
	_dernier.text = "" if colombier.journal.is_empty() or _carnet_ouvert else ("%s : %s" % colombier.journal[-1]).get_slice(" à l'adresse", 0)


## Un appareil ami : son dessin, son nom, où il en est.
func _ami(id: String) -> Control:
	var ami: Dictionary = colombier.carnet.amis[id]
	var fil: RefCounted = colombier.fil_de(id)
	var p := Papeterie.fiche(Vector2(16, 12), "reponse_choisie" if fil else "reponse")
	var h := Papeterie.rangee(16)
	p.add_child(h)
	h.add_child(Apparence.vignette_objet(MACHINES.get(ami["sorte"], "inconnu"), 74))
	var mots := Papeterie.large(Papeterie.colonne(-2)) as VBoxContainer
	mots.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(mots)
	mots.add_child(Papeterie.titre("Le " + colombier.nom(id), 28))
	var en_jeu: String = colombier.coffre.en_jeu
	var devant: bool = fil != null and en_jeu != "" and colombier.en_retard(fil, en_jeu)
	var etat := ""
	if fil:
		etat = "Il a mené ce règne plus loin que vous." if devant else "Il est là. " + colombier.ou_en_est(fil)
	elif colombier.a_oublie(id):
		etat = "Il ne vous reconnaît plus. Ouvrez aussi son pigeonnier : il suffit de refaire connaissance."
	else:
		etat = "Il dort. Vu %s. Ouvrez le jeu là-bas, Pixel fait le reste." % Parties.quand(float(ami["vu"])) if int(ami["vu"]) > 0 else "Il dort."
	mots.add_child(Papeterie.texte(etat, 20, Papeterie.SEPIA))
	if devant:
		var b := Papeterie.bouton("Prendre sa suite", prendre.emit.bind(en_jeu), "couronne")
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(b)
	var o := Papeterie.bouton("Oublier" if _oubli != id else "L'oublier pour de bon ?", _oublier.bind(id), "", "Reponse" if _oubli != id else "")
	o.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(o)
	return p


func _oublier(id: String) -> void:
	if _oubli != id:
		_oubli = id
	else:
		_oubli = ""
		colombier.oublier(id)
	rafraichir()


## Les règnes que l'autre appareil a, et pas celui-ci.
func _dormeurs() -> void:
	for r in colombier.dorment_ailleurs():
		var h := Papeterie.rangee(12)
		h.add_child(Apparence.vignette_objet("sablier", 40))
		var qui: String = colombier.nom(r["qui"])
		var raison: String = {"efface": "effacé ici, encore au chaud sur le %s." % qui, "plein": "sur le %s. Il attend une place : effacez un règne." % qui,
			"version": "sur le %s, écrit par un jeu plus récent. Mettez celui-ci à jour." % qui}[r["avis"]]
		var mots := Papeterie.texte("René, dit %s : %s" % [r["surnom"], raison], 19)
		mots.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(Papeterie.large(mots))
		if r["avis"] == "efface" and colombier.coffre.place_libre() > 0:
			h.add_child(Papeterie.bouton("Le faire revenir", colombier.faire_venir.bind(r["id"]), "", "Reponse"))
		_corps.add_child(h)


## Ce qu'il faut faire pour qu'un nouvel appareil arrive.
func _chercher() -> void:
	_cherche = Papeterie.texte("Pixel fait le tour du quartier", 20, Apparence.VERT)
	if colombier.carnet.amis.is_empty():
		_premiere_fois()
		return
	var h := Papeterie.rangee(18)
	_corps.add_child(h)
	h.add_child(Apparence.vignette_objet("voyageur", 74))
	var c := Papeterie.large(Papeterie.colonne(6)) as VBoxContainer
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(c)
	c.add_child(Papeterie.texte("Un autre appareil ? Ouvrez aussi son pigeonnier, sur le même Wi-Fi.", 20))
	c.add_child(_cherche)


## D'ici à là-bas, à tire-d'aile, et la marche à suivre.
func _premiere_fois() -> void:
	var h := Papeterie.rangee(34)
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	_corps.add_child(h)
	for d in [MACHINES.get(colombier.sorte, "appareil_pc"), "voyageur", "appareil_pc" if colombier.sorte == "telephone" else "appareil_telephone"]:
		h.add_child(Apparence.vignette_objet(d, 146))
	var lignes := ["Mettez les deux appareils sur le même Wi-Fi. Un PC branché par câble à la même box convient aussi.", "Sur l'autre, ouvrez aussi le pigeonnier.", "Trois dessins s'affichent : s'ils sont pareils, dites oui des deux côtés."]
	for k in lignes.size():
		var ligne := Papeterie.rangee(12)
		_corps.add_child(ligne)
		var n := Papeterie.titre("%d." % (k + 1), 30, Apparence.BORDEAUX, false)
		n.custom_minimum_size.x = 34
		ligne.add_child(n)
		var mots := Papeterie.texte(lignes[k], 24)
		mots.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		ligne.add_child(Papeterie.large(mots))
	_corps.add_child(Papeterie.texte("Ensuite, plus rien à faire : dès que les deux jeux sont ouverts, Pixel recopie tout. Rien ne sort de la maison.", 20, Papeterie.SEPIA))
	_corps.add_child(_cherche)
	if _seul_dit:
		_corps.add_child(Papeterie.texte("Toujours personne ? Sur un PC, Windows demande parfois la permission : réseaux privés, « Autoriser l'accès ». Et un réseau « invité » ne laisse pas les appareils se parler.", 19, Papeterie.SEPIA))


## Les trois dessins, les mêmes sur les deux écrans.
func _rencontre() -> void:
	var fil: RefCounted = colombier.rencontre
	var qui: String = colombier.NOMS.get(fil.sorte, "appareil")
	_corps.add_child(Papeterie.titre("Un %s roucoule à la porte" % qui, 32))
	_corps.add_child(Papeterie.texte("Voyez-vous ces trois dessins, dans le même ordre, sur les deux écrans ?", 23))
	var h := Papeterie.rangee(16)
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	_corps.add_child(h)
	for k in fil.dessins:
		var p := Papeterie.fiche(Vector2(18, 12))
		var c := Papeterie.colonne(4)
		p.add_child(c)
		var v := Apparence.vignette_objet(colombier.DESSINS[k][0], 150)
		v.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		c.add_child(v)
		var l := Papeterie.titre(colombier.DESSINS[k][1], 25, Apparence.ENCRE, false)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.custom_minimum_size.x = 176
		c.add_child(l)
		h.add_child(p)
	if fil.oui_ici:
		var l := Papeterie.texte("Parfait. Dites oui sur l'autre écran aussi, et l'affaire est faite.", 22, Apparence.VERT)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_corps.add_child(l)
		return
	var bas := Papeterie.rangee(14)
	_corps.add_child(bas)
	bas.add_child(Papeterie.large(Papeterie.bouton("Oui, les trois mêmes", _accepter, "coche"), 1.5))
	bas.add_child(Papeterie.large(Papeterie.bouton("Non, rien à voir", colombier.refuser, "", "Reponse")))


func _accepter() -> void:
	Sons.jouer("tampon", -6.0)
	colombier.accepter()


## Ce que Pixel a fait : utile quand quelque chose ne marche pas.
func _carnet_de_vol() -> void:
	_corps.add_child(Papeterie.titre("Carnet de vol", 26))
	for l in colombier.journal:
		_corps.add_child(Papeterie.texte("%s : %s" % l, 19))
	var reseaux: Array = Colombier.reseaux()
	_corps.add_child(Papeterie.texte("Réseau de la maison : %s" % (", ".join(reseaux.map(func(r: String) -> String: return r + "x")) if not reseaux.is_empty() else "aucun. Le Wi-Fi est-il allumé ?"), 18, Papeterie.SEPIA))
