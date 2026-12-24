extends "res://scripts/page.gd"
## Les archives royales : les six règnes, leur image, leurs marque-pages. On en reprend un, on revient en arrière, on en
## efface un, on fait entrer celui d'un autre téléphone. L'écran-titre les ouvre ; parties.gd les range.

const Parties := preload("res://scripts/parties.gd")
const Colombier := preload("res://scripts/colombier.gd")
const Chronique := preload("res://scripts/chronique.gd")

signal choisi(place: int)
signal change

var ouverte := 0               # la fiche dépliée
var _liste: VBoxContainer
var _mot: Label
var _a_confirmer := ""


func batir() -> void:
	var c := Papeterie.colonne(8)
	Papeterie.remplir(self, c)
	c.add_child(en_tete("sablier", "Les archives royales", "Six règnes au plus. Au-delà, cela s'appelle une foule."))
	_liste = Papeterie.colonne(8)
	c.add_child(Papeterie.defile(_liste))
	_mot = Papeterie.texte("", 19, Apparence.VERT)
	c.add_child(_mot)
	var bas := Papeterie.rangee(10)
	c.add_child(bas)
	var g := Papeterie.bouton("Coller un grimoire", _coller, "grimoire", "Reponse")
	bas.add_child(g)
	bas.add_child(Papeterie.large(Papeterie.texte("Un règne copié depuis un autre appareil revient ici.", 17, Papeterie.SEPIA)))
	if Colombier.instance:
		Colombier.instance.arrivee.connect(_un_regne_arrive)


## Pixel vient d'en déposer un : la liste le montre, sauf si l'on est en train de confirmer quelque chose.
func _un_regne_arrive(_quoi: Dictionary) -> void:
	if _a_confirmer == "":
		rafraichir()


func rafraichir() -> void:
	Papeterie.vider(_liste)
	var l := Parties.lister()
	if ouverte == 0 and not l.is_empty():
		ouverte = int(l[0]["place"])
	for f in l:
		_liste.add_child(_carte(f))
	if l.is_empty():
		_liste.add_child(Papeterie.texte("\nPas un seul règne. L'histoire de France attend.", 22, Papeterie.SEPIA))


func dire(phrase: String) -> void:
	_mot.text = phrase


static func titre_de(f: Dictionary) -> String:
	return "Règne %s : René, dit %s" % [Parties.ROMAINS[int(f["place"])], String(f["surnom"])]


static func resume_de(f: Dictionary) -> String:
	var m := PackedStringArray()
	if int(f.get("autre_suite", 0)) != 0:
		m.append("autre suite du règne %s" % Parties.ROMAINS[int(f["autre_suite"])] if int(f["autre_suite"]) > 0 else "autre suite d'un règne parti")
	if String(f["lieu"]) != "":
		m.append(String(f["lieu"]))
	m.append(Parties.quand(float(f["date"])))
	if float(f["duree"]) >= 60.0:
		m.append(Chronique.duree(float(f["duree"])) + " de règne")
	if int(f["sceaux"]) > 0:
		m.append("%d sceau%s" % [int(f["sceaux"]), "x" if int(f["sceaux"]) > 1 else ""])
	return Papeterie.enfilade(m)


## L'image d'un règne ou d'un marque-page, dans son cadre.
static func vue(place: int, marque: int, large: float) -> Control:
	var p := Papeterie.fiche(Vector2(5, 5))
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var im := Parties.vignette(place, marque)
	var t := Papeterie.image(im if im else Apparence.objet("chateau"), 10.0)
	t.custom_minimum_size = Vector2(large, large * 9.0 / 16.0)
	p.add_child(t)
	return p


func _carte(f: Dictionary) -> Control:
	var n := int(f["place"])
	var deplie := n == ouverte
	var p := Papeterie.fiche(Vector2(14, 10), "reponse_choisie" if deplie else "reponse")
	var c := Papeterie.colonne(8)
	p.add_child(c)
	var h := Papeterie.rangee(14)
	c.add_child(h)
	h.add_child(vue(n, 0, (120.0 if etroit() else 150.0) if deplie else 96.0))
	var mots := Papeterie.large(Papeterie.colonne(0)) as VBoxContainer
	mots.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(mots)
	mots.add_child(Papeterie.titre(titre_de(f), 21 if etroit() else 24))
	mots.add_child(Papeterie.texte(resume_de(f), 18, Papeterie.SEPIA))
	if deplie and String(f["quete"]) != "":
		mots.add_child(Papeterie.texte("%s : %s" % [f["quete"], f["objectif"]], 18))
	var b := Papeterie.bouton("Reprendre" if deplie else "Ouvrir", choisi.emit.bind(n) if deplie else _deplier.bind(n), "", "" if deplie else "Reponse")
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.custom_minimum_size.x = 140
	h.add_child(b)
	if not deplie:
		return p
	# Trois marque-pages, une copie et un adieu : sur un écran étroit, la rangée passe à la ligne.
	var bas := HFlowContainer.new()
	bas.alignment = FlowContainer.ALIGNMENT_END
	bas.add_theme_constant_override("h_separation", 8)
	bas.add_theme_constant_override("v_separation", 8)
	c.add_child(bas)
	for m in range(1, Parties.MARQUES + 1):
		var fm := Parties.fiche(n, m)
		if not fm.is_empty():
			var q := Papeterie.bouton("Marque-page %s\n%s" % [Parties.ROMAINS[m], Parties.quand(float(fm["date"]))], _revenir.bind(n, m), "marque_page", "Reponse")
			q.add_theme_font_size_override("font_size", 16)
			bas.add_child(q)
	bas.add_child(Papeterie.bouton("Copier en grimoire", _copier.bind(n), "", "Reponse"))
	bas.add_child(Papeterie.bouton("Effacer" if _a_confirmer != "effacer%d" % n else "Effacer pour de bon ?", _effacer.bind(n), "", "" if _a_confirmer == "effacer%d" % n else "Reponse"))
	return p


func _deplier(n: int) -> void:
	ouverte = n
	_a_confirmer = ""
	dire("")
	rafraichir()


func _effacer(n: int) -> void:
	if _a_confirmer != "effacer%d" % n:
		_a_confirmer = "effacer%d" % n
		dire("Un règne effacé ne revient pas, même en insistant.")
		rafraichir()
		return
	Parties.effacer(n)
	_a_confirmer = ""
	ouverte = 0
	dire("Le règne %s n'a jamais existé. Les historiens vont adorer.%s" % [Parties.ROMAINS[n], " Vos autres appareils, eux, s'en souviennent." if Colombier.instance else ""])
	Sons.jouer("dechirer", -6.0)
	Colombier.archives_changees()
	rafraichir()
	change.emit()


## Retour en arrière : une seconde pression confirme, puis le règne reprend là.
func _revenir(n: int, m: int) -> void:
	var cle := "revenir%d%d" % [n, m]
	if _a_confirmer != cle:
		_a_confirmer = cle
		dire("Revenir au marque-page %s ? Tout ce qui s'est passé depuis sera oublié. Touchez encore pour confirmer." % Parties.ROMAINS[m])
		return
	_a_confirmer = ""
	if Parties.revenir(n, m):
		Colombier.archives_changees()
		choisi.emit(n)


func _copier(n: int) -> void:
	DisplayServer.clipboard_set(Parties.en_texte(n))
	dire("Copié. Collez ce long texte dans un message ou une note : c'est tout le règne, en un seul mot.")


func _coller() -> void:
	var n := Parties.rapatrier(DisplayServer.clipboard_get())
	if n > 0:
		ouverte = n
		dire("Un règne est arrivé par la poste. Il occupe la place %s." % Parties.ROMAINS[n])
		Sons.jouer("jingle_objet", -8.0)
		Colombier.archives_changees()
		rafraichir()
		change.emit()
	elif Parties.libre() == 0:
		dire("Plus de place : effacez d'abord un règne.")
	else:
		dire("Rien à coller. Copiez d'abord le texte d'un grimoire : il commence par « %s »." % Parties.EN_TETE)
