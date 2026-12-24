extends "res://scripts/page.gd"
## « Marcher en vrai » : d'où l'on part pour une promenade ou une chasse au trésor (promenade.gd, tresors.gd). On y choisit sa
## façon, dehors ou n'importe où, et sa chasse. La première fois, cinq règles d'abord. La page « Règne » du livre l'ouvre.

const Chronique := preload("res://scripts/chronique.gd")
const Promenade := preload("res://scripts/promenade.gd")
const Satellite := preload("res://scripts/satellite.gd")
const Trouvailles := preload("res://scripts/trouvailles.gd")
## Le dessin, le nom, ce que cela demande.
const FACONS := {"dehors": ["marche", "Dehors", "Le GPS du téléphone, et de bonnes chaussures"], "partout": ["pantoufles", "N'importe où", "Il compte vos pas, même dans le couloir"]}
## Pas à pas, en regardant les façades : trois kilomètres à l'heure, et deux minutes par coffret.
const ALLURE := 50.0
const PAR_COFFRET := 2.0

signal bavarder(qui: String, texte: String)

var tresors: Node3D
var promenade: Node
var facon := ""
var choisie := ""
var _corps: VBoxContainer
var _bas: HBoxContainer
var _etat: Label


func batir() -> void:
	tresors = histoire.tresors
	promenade = histoire.promenade
	var c := Papeterie.colonne(8)
	Papeterie.remplir(self, c)
	c.add_child(en_tete("marche", "Marcher en vrai", "Vos pas mènent le roi, et les trésors sont dans la vraie ville."))
	_corps = Papeterie.plein(Papeterie.colonne(8)) as VBoxContainer
	c.add_child(_corps)
	_bas = Papeterie.rangee(10)
	c.add_child(_bas)
	_etat = Papeterie.court(Papeterie.texte("", 17, Papeterie.SEPIA, false))
	_etat.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_bas.add_child(Papeterie.large(_etat))


func pied(action: Callable) -> void:
	_bas.add_child(Papeterie.bouton("Retour", action, "", "Reponse"))


func entrer() -> void:
	facon = promenade.facon if promenade.en_cours() else ("dehors" if Promenade.possible("dehors") or not Promenade.possible("partout") else "partout")
	choisie = tresors.chasse
	rafraichir()


func rafraichir() -> void:
	if _corps == null:
		return
	Papeterie.vider(_corps)
	if tresors.faits.has("regles") or not _marcheur():
		_choisir()
	else:
		_regles()
	_etat.text = "Il faut un téléphone pour marcher : le pigeonnier y emmène ce règne." if not _marcheur() else ("%s à pied dans ce règne, pour de vrai." % Chronique.distance(tresors.metres) if tresors.metres > 1.0 else "")


func _marcheur() -> bool:
	return Promenade.possible("dehors") or Promenade.possible("partout")


# --- La première fois ----------------------------------------------------------------------------------------

func _regles() -> void:
	var l := Papeterie.colonne(10)
	_corps.add_child(Papeterie.defile(l))
	var k := 0
	for r: Array in tresors.textes["regles"]:
		k += 1
		var h := Papeterie.rangee(14)
		l.add_child(h)
		var n := Papeterie.titre("%d." % k, 32, Apparence.BORDEAUX, false)
		n.custom_minimum_size.x = 38
		h.add_child(n)
		var c := Papeterie.large(Papeterie.colonne(-2)) as VBoxContainer
		c.add_child(Papeterie.titre(r[0], 25, Apparence.ENCRE, false))
		c.add_child(Papeterie.texte(r[1], 20))
		h.add_child(c)
	_corps.add_child(Papeterie.bouton("C'est promis", func() -> void:
		tresors.faits["regles"] = true
		Sons.jouer("tampon", -6.0)
		rafraichir(), "coche"))


# --- Choisir ---------------------------------------------------------------------------------------------------

func _choisir() -> void:
	var h := Papeterie.plein(Papeterie.rangee(18)) as HBoxContainer
	_corps.add_child(h)
	var gauche := Papeterie.colonne(8)
	gauche.custom_minimum_size.x = 400 if etroit() else 450
	h.add_child(gauche)
	if promenade.en_cours():
		_en_chemin(gauche)
	else:
		for f: String in FACONS:
			var b := _carton(FACONS[f][0], FACONS[f][1], FACONS[f][2], func() -> void:
				facon = f
				rafraichir(), f == facon)
			if not Promenade.possible(f):
				b.disabled = true
				b.modulate.a = 0.6
			gauche.add_child(b)
	_les_petits(gauche)
	var droite := Papeterie.plein(Papeterie.colonne(8)) as VBoxContainer
	h.add_child(droite)
	droite.add_child(Papeterie.titre("Les chasses au trésor : %d sur %d" % [tresors.coffres(), tresors.chasses.size()], 25, Apparence.BORDEAUX, false))
	var l := Papeterie.colonne(7)
	droite.add_child(Papeterie.defile(l))
	for id: String in tresors.chasses:
		l.add_child(_chasse(id))
		if id == choisie:
			l.add_child(_detail(id))


## Un dessin, un nom, une ligne dessous, à toucher.
func _carton(dessin: String, nom: String, detail: String, action: Callable, choisi := false, planche := "objets") -> Button:
	var b := Papeterie.carton(choisi)
	b.custom_minimum_size.y = 70.0
	b.pressed.connect(action)
	var h := Papeterie.rangee(11)
	Papeterie.remplir(b, h, 9.0)
	var v := Papeterie.image(Apparence.objet(dessin, planche), 52)
	v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(v)
	var c := Papeterie.large(Papeterie.colonne(-3)) as VBoxContainer
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(c)
	c.add_child(Papeterie.court(Papeterie.titre(nom, 22, Apparence.ENCRE, false)))
	c.add_child(Papeterie.court(Papeterie.texte(detail, 17, Papeterie.SEPIA, false)))
	return b


func _en_chemin(dans: VBoxContainer) -> void:
	var f: Array = FACONS[promenade.facon]
	dans.add_child(_carton(f[0], "En promenade", "%s à pied, pour l'instant" % Chronique.distance(promenade.metres), func() -> void: menu.fermer(), true))
	if promenade.facon == "dehors" and promenade.satellite.etat in [Satellite.REFUSE, Satellite.COUPE]:
		dans.add_child(Papeterie.bouton("Montrer sa position au jeu", promenade.satellite.ouvrir_les_reglages))
	dans.add_child(Papeterie.bouton("Arrêter la promenade", func() -> void:
		menu.fermer()
		tresors.arreter(), "", "Reponse"))


func _les_petits(dans: VBoxContainer) -> void:
	var jour: Array = tresors.du_jour()
	dans.add_child(Papeterie.titre("Les petits trésors du jour", 23, Apparence.BORDEAUX, false))
	for k: int in jour:
		var pris: bool = k in tresors.petits["pris"]
		var h := Papeterie.rangee(8)
		var v := Apparence.vignette("coche", 24) if pris else Papeterie.image(Apparence.objet("cible"), 26)
		v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(v)
		h.add_child(Papeterie.large(Papeterie.court(Papeterie.texte(tresors.textes["petits"][k]["nom"], 19, Papeterie.SEPIA if pris else Apparence.ENCRE, false))))
		dans.add_child(h)
	dans.add_child(Papeterie.texte("Trois par jour, les mêmes pour tout le monde. Quelques pièces, sans question.", 17, Papeterie.SEPIA))
	dans.add_child(Papeterie.plein(Control.new()))
	if not promenade.en_cours() and _marcheur():
		dans.add_child(Papeterie.bouton("Se promener", _partir.bind(""), "fleche"))


func _chasse(id: String) -> Button:
	var c: Dictionary = tresors.chasses[id]
	var n: int = c["etapes"].size()
	var fait: int = tresors.rang(id)
	var detail := "%s, %d étapes, %s" % [c["ou"], n, Chronique.distance(float(c["metres"]))]
	if fait > 0:
		detail = "%s, étape %d sur %d" % [c["ou"], fait + 1, n]
	var finie: int = tresors.finies.get(id, 0)
	var b := _carton(c["objet"] if finie > 0 else "tresor", c["nom"], detail, func() -> void:
		choisie = "" if choisie == id else id
		rafraichir(), id == choisie, "trouvailles" if finie > 0 else "objets")
	if finie > 0:
		var v := Papeterie.image(Apparence.objet("medaille"), 44) if finie == 2 else Apparence.vignette("coche", 32)
		v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		(b.get_child(0) as Control).add_child(v)
	return b


## Sous la chasse choisie : ce qui attend le marcheur, et le départ.
func _detail(id: String) -> Control:
	var c: Dictionary = tresors.chasses[id]
	var h := Papeterie.rangee(14)
	var mots := PackedStringArray()
	var metres := float(c["metres"])
	mots.append("Environ %d minutes de marche et de curiosité." % (roundi((metres / ALLURE + PAR_COFFRET * c["etapes"].size()) / 5.0) * 5))
	if c.get("jour", false):
		mots.append("À faire de jour." if not c.has("horaires") else "De jour, aux heures du jardin.")
	var finie: int = tresors.finies.get(id, 0)
	if finie == 1:
		mots.append("Déjà ouverte de chez vous. Sur place, il y a une médaille.")
	elif finie == 2:
		mots.append("Trouvée sur place.")
	h.add_child(Papeterie.large(Papeterie.texte(" ".join(mots), 18, Papeterie.SEPIA)))
	var mot := "Continuer" if tresors.chasse == id and promenade.en_cours() else ("Reprendre" if tresors.rang(id) > 0 else ("Refaire" if finie > 0 else "Partir"))
	var b := Papeterie.bouton(mot, _partir.bind(id), "fleche")
	b.disabled = not _marcheur()
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(b)
	return h


func _dire(annonce: String) -> void:
	bavarder.emit(annonce.get_slice(" : « ", 0), annonce.get_slice(" : « ", 1).trim_suffix(" »"))


## On ferme le livre et l'on part ; ou l'on dit pourquoi pas.
func _partir(id: String) -> void:
	if promenade.en_cours() and tresors.chasse == id:
		menu.fermer()
		return
	var comment: String = promenade.facon if promenade.en_cours() else facon
	if id != "" and tresors.refus(id, comment) != "":
		_dire(tresors.phrase(tresors.refus(id, comment)))
		return
	var gene: String = "" if promenade.en_cours() else promenade.empechement()
	if gene != "":
		menu.dire(gene)
		return
	menu.fermer()
	if id == "":
		promenade.commencer(comment)
	else:
		tresors.partir(id, comment)
