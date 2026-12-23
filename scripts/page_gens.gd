extends "res://scripts/page.gd"
## Les gens : à gauche, les têtes connues, ou ce qui se dit du roi ; à droite, la toile qui relie toute la ville (toile.gd),
## ou la fiche de quelqu'un : qui il connaît, ce qu'il a raconté, ce que le roi lui a répondu et offert. Rien ne s'y lit
## que le roi n'ait appris lui-même. « Me guider » mène à la personne, où qu'elle marche.

const Cerveau := preload("res://scripts/cerveau.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Medaillons := preload("res://scripts/medaillons.gd")
const Toile := preload("res://scripts/toile.gd")
const ONGLETS := {"gens": ["Têtes connues", "gens"], "dit": ["Ce qui se dit", "oreille"]}
const LEGENDE := "Un fil d'or, ils s'aiment bien. Un fil rouge, ils se boudent. Une ombre, quelqu'un que vous n'avez pas rencontré."
const NOEUD := " Un nœud, c'est vous qui les avez raccommodés."

## La personne dont on lit la fiche ; vide, on regarde la toile.
var choisi := ""
var nouvelle := ""           # celle dont on suit le trajet
var onglet := "gens"
var rumeur: Rumeur
var _dessous: Label
var _onglets := {}
var _liste: VBoxContainer
var _ville: VBoxContainer
var _toile: Toile
var _legende: Label
var _fiche: VBoxContainer


func batir() -> void:
	rumeur = histoire.rumeur
	var h := Papeterie.rangee(16)
	Papeterie.remplir(self, h)
	var gauche := Papeterie.colonne(10)
	gauche.custom_minimum_size.x = 390 if etroit() else 430
	h.add_child(gauche)
	var tete := en_tete("gens", "Les gens", "")
	_dessous = tete.find_child("Dessous", true, false)
	gauche.add_child(tete)
	var o := Papeterie.rangee(8)
	gauche.add_child(o)
	for cle in ONGLETS:
		var b := Papeterie.large(Papeterie.bouton(ONGLETS[cle][0], _tourner_vers.bind(cle), ONGLETS[cle][1], "Reponse")) as Button
		b.add_theme_font_size_override("font_size", 19)
		o.add_child(b)
		_onglets[cle] = b
	_liste = Papeterie.colonne(8)
	gauche.add_child(Papeterie.defile(_liste))
	var f := Papeterie.plein(Papeterie.fiche(Vector2(18, 14))) as PanelContainer
	h.add_child(f)
	_ville = Papeterie.colonne(4)
	f.add_child(_ville)
	_toile = Toile.new()
	_toile.preparer(rumeur)
	_toile.choisi.connect(montrer)
	_ville.add_child(Papeterie.plein(_toile))
	_legende = Papeterie.texte(LEGENDE, 17, Papeterie.SEPIA)
	_legende.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_ville.add_child(_legende)
	_fiche = Papeterie.colonne(8)
	f.add_child(_fiche)


## On retrouve la toile, et la dernière rumeur suivie est oubliée.
func entrer() -> void:
	choisi = ""
	nouvelle = ""
	_toile.suivre("")
	rafraichir()


func ranger() -> void:
	Medaillons.ranger()


func reculer() -> bool:
	if choisi == "" and nouvelle == "":
		return false
	if choisi != "":
		choisi = ""
	else:
		nouvelle = ""
		_toile.suivre("")
	rafraichir()
	return true


func _tourner_vers(cle: String) -> void:
	onglet = cle
	rafraichir()


func montrer(id: String) -> void:
	choisi = id
	Sons.jouer("papier", -12.0, 1.3)
	rafraichir()


func rafraichir() -> void:
	var amis: int = rumeur.connus.keys().filter(func(id: String) -> bool: return rumeur.ami(id)).size()
	_dessous.text = "%s sur %d%s" % [_tetes(rumeur.connus.size()), rumeur.cerveaux.size(), "" if amis == 0 else (", dont un ami" if amis == 1 else ", dont %d amis" % amis)]
	for cle in _onglets:
		Papeterie.choisir(_onglets[cle], cle == onglet)
	Papeterie.vider(_liste)
	if onglet == "gens":
		_lister_les_gens()
	else:
		_lister_les_nouvelles()
	_ville.visible = choisi == ""
	_fiche.visible = choisi != ""
	if choisi != "":
		_ecrire_la_fiche(rumeur.cerveaux[choisi])
	else:
		_toile.relier()
		_legende.text = LEGENDE + ("" if rumeur.renoues.is_empty() else NOEUD) if nouvelle == "" else _bilan(nouvelle)


static func _tetes(n: int) -> String:
	return "Aucune tête connue" if n == 0 else ("Une tête connue" if n == 1 else "%d têtes connues" % n)


# --- Les têtes connues -------------------------------------------------------------------------------------------

func _lister_les_gens() -> void:
	if rumeur.connus.is_empty():
		_liste.add_child(Papeterie.texte("Personne, pour l'instant. Parlez à ceux qui ont l'air de quelqu'un : un chapeau, un tuba, une valise.", 20))
	for maison in histoire.logis.attendu():
		_liste.add_child(_invitation(maison))
	var gens := rumeur.connus.keys()
	var note := func(id: String) -> float: return (rumeur.cerveaux[id] as Cerveau).lien + (1000.0 if _presse(id) else 0.0)
	gens.sort_custom(func(a: String, b: String) -> bool: return note.call(a) > note.call(b))
	for id in gens:
		var c: Cerveau = rumeur.cerveaux[id]
		var mot := c.en_un_mot()
		if not rumeur.messages_pour(id).is_empty():
			mot = "Vous avez un mot pour %s" % _lui(c)
		elif _presse(id):
			mot = "Attend une réponse"
		var b := _carton(id, id == choisi, String(c.nom()), mot)
		if _presse(id):
			b.get_child(0).add_child(Apparence.vignette_objet("message", 40))
		else:
			b.find_child("Dessous", true, false).add_child(_coeurs(c, 19.0, true))
		b.pressed.connect(montrer.bind(id))
		_liste.add_child(b)
	var ombres := rumeur.cerveaux.size() - rumeur.connus.size()
	if ombres > 0:
		_liste.add_child(Papeterie.texte("Encore %d ombre%s sur la toile. Touchez-en une pour savoir où la croiser." % [ombres, "s" if ombres > 1 else ""], 18, Papeterie.SEPIA))


## Un carton d'invitation rangé là : on le touche, il ressort, avec le chemin pour y aller.
func _invitation(maison: String) -> Button:
	var b := Papeterie.carton(true)
	b.custom_minimum_size.y = 72.0
	b.pressed.connect(func() -> void:
		menu.fermer()
		histoire.logis.montrer_le_carton(maison))
	var h := Papeterie.rangee(11)
	Papeterie.remplir(b, h, 8.0)
	h.add_child(Apparence.vignette_objet("invitation", 58))
	var v := Papeterie.large(Papeterie.colonne(-3)) as VBoxContainer
	v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(v)
	v.add_child(Papeterie.court(Papeterie.titre("On vous attend", 21, Apparence.BORDEAUX, false)))
	v.add_child(Papeterie.court(Papeterie.texte(Repliques.majuscule(String(histoire.logis.textes()[maison]["chez"])), 17, Papeterie.SEPIA, false)))
	return b


## Quelque chose à lui remettre, ou à lui rapporter.
func _presse(id: String) -> bool:
	return not rumeur.messages_pour(id).is_empty() or not rumeur.reponses_pour(id).is_empty()


static func _lui(c: Cerveau) -> String:
	return "elle" if c.femme() else "lui"


## Une carte de la liste : un portrait, un nom, une ligne dessous.
func _carton(id: String, choisie: bool, nom: String, detail: String) -> Button:
	var c: Cerveau = rumeur.cerveaux[id]
	var connu := rumeur.connus.has(id)
	var b := Papeterie.carton(choisie)
	b.custom_minimum_size.y = 72.0
	var h := Papeterie.rangee(11)
	Papeterie.remplir(b, h, 8.0)
	h.add_child(Medaillons.Rond.new(id, 58.0, connu, Medaillons.cadre(c, connu)))
	var v := Papeterie.large(Papeterie.colonne(-3)) as VBoxContainer
	v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(v)
	v.add_child(Papeterie.court(Papeterie.titre(nom, 21, Apparence.ENCRE, false)))
	var l := Papeterie.rangee(6)
	l.name = "Dessous"
	v.add_child(l)
	l.add_child(Papeterie.large(Papeterie.court(Papeterie.texte(detail, 17, Papeterie.SEPIA, false))))
	return b


## Où en est l'amitié, en cœurs : quatre au plus, et un cœur brisé pour une brouille.
func _coeurs(c: Cerveau, cote: float, serre := false) -> HBoxContainer:
	var h := Papeterie.rangee(-2 if serre else 2)
	h.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var n := c.degre() - Cerveau.INCONNU
	if c.degre() == Cerveau.FACHE:
		h.add_child(Apparence.vignette_objet("coeur_brise", cote * 1.3))
		return h
	for k in 4:
		if k < n or not serre:
			h.add_child(Apparence.vignette_objet("coeur" if k < n else "coeur_vide", cote))
	return h


# --- Ce qui se dit --------------------------------------------------------------------------------------------------

func _lister_les_nouvelles() -> void:
	if rumeur.nouvelles.is_empty():
		_liste.add_child(Papeterie.texte("Rien, encore. La ville vous regarde, et elle attend.", 20))
		return
	var l := rumeur.nouvelles.keys()
	l.sort_custom(func(a: String, b: String) -> bool: return float(rumeur.nouvelles[a]["a"]) > float(rumeur.nouvelles[b]["a"]))
	for n in l:
		var savent := _qui_sait(n).size()
		var b := Papeterie.carton(n == nouvelle)
		b.pressed.connect(_suivre.bind(n))
		var h := Papeterie.rangee(10)
		Papeterie.remplir(b, h, 10.0)
		h.offset_left = 18.0
		var t := Papeterie.large(Papeterie.texte(String(rumeur.textes["nouvelles"][n]["dit"]), 19)) as Label
		t.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		h.add_child(t)
		var v := Papeterie.colonne(-4)
		v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		v.add_child(Apparence.vignette_objet("oreille", 36))
		var m := Papeterie.titre(str(savent), 20, Apparence.BORDEAUX, false)
		m.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(m)
		h.add_child(v)
		b.custom_minimum_size.y = 80.0
		t.resized.connect(func() -> void: b.custom_minimum_size.y = maxf(t.get_minimum_size().y + 24.0, 80.0))
		_liste.add_child(b)
	_liste.add_child(Papeterie.texte("Touchez une rumeur pour voir par quelles bouches elle est passée.", 18, Papeterie.SEPIA))


func _qui_sait(n: String) -> Array:
	return rumeur.cerveaux.values().filter(func(c: Cerveau) -> bool: return c.sait.has(n))


func _suivre(n: String) -> void:
	nouvelle = "" if n == nouvelle and choisi == "" else n
	choisi = ""
	_toile.suivre(nouvelle)
	rafraichir()


func _bilan(n: String) -> String:
	var savent := _qui_sait(n)
	var vu := savent.filter(func(c: Cerveau) -> bool: return String(c.sait[n][0]) in ["", "*"]).size()
	var suite := savent.size() - vu
	if savent.is_empty():
		return "Personne n'en parle encore. Cela ne durera pas."
	return "%s, et %s. Chaque fil rouge est une conversation." % ["Une personne l'a vu" if vu == 1 else "%d personnes l'ont vu" % vu, "personne d'autre ne le sait" if suite == 0 else ("une autre l'a appris" if suite == 1 else "%d autres l'ont appris" % suite)]


# --- La fiche de quelqu'un ----------------------------------------------------------------------------------------------

func _ecrire_la_fiche(c: Cerveau) -> void:
	Papeterie.vider(_fiche)
	var connu := rumeur.connus.has(c.id)
	var h := Papeterie.rangee(14)
	_fiche.add_child(h)
	var t := Papeterie.large(Papeterie.colonne(-2)) as VBoxContainer
	h.add_child(t)
	t.add_child(Papeterie.titre(c.nom() if connu else Repliques.majuscule(String(c.fiche["allure"])), 30))
	t.add_child(Papeterie.texte(String(c.fiche["bio"]) if connu else "Vous ne connaissez pas encore son nom. Il suffit de demander.", 18, Papeterie.SEPIA))
	if connu:
		var d := Papeterie.colonne(0)
		d.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(d)
		var r := _coeurs(c, 30.0)
		r.alignment = BoxContainer.ALIGNMENT_CENTER
		d.add_child(r)
		var m := Papeterie.texte(c.en_un_mot(), 17, Apparence.BORDEAUX if c.degre() < Cerveau.INCONNU else Apparence.VERT, false)
		m.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		d.add_child(m)
	var notes := Papeterie.colonne(9)
	_ecrire_les_notes(c, notes, connu)
	var corps: BoxContainer = Papeterie.colonne(14) if etroit() else Papeterie.rangee(18)
	var eventail := Papeterie.large(_eventail(c, connu), 1.5)
	eventail.size_flags_vertical = Control.SIZE_SHRINK_BEGIN      # de longues notes ne le font pas descendre
	corps.add_child(eventail)
	corps.add_child(Papeterie.large(notes))
	_fiche.add_child(Papeterie.defile(corps))
	var pied := Papeterie.rangee(8)
	_fiche.add_child(pied)
	pied.add_child(Papeterie.bouton("La toile", reculer, "gens", "Reponse"))
	pied.add_child(Papeterie.large(Control.new()))
	var maison: String = histoire.logis.maison_de(c.id)
	if maison != "":
		pied.add_child(Papeterie.bouton("Aller chez %s" % _lui(c), func() -> void:
			histoire.guide.suivre(histoire.logis.but(maison))
			menu.fermer(), "maison_amie", "Reponse"))
	var ou: Dictionary = histoire.habitants.ou_est(c.id)
	if not ou.is_empty():
		pied.add_child(Papeterie.bouton("Voir sur la carte", func() -> void:
			menu.montrer("carte")
			menu._pages["carte"].montrer_quelqu_un(c.id), "carte", "Reponse"))
		pied.add_child(Papeterie.bouton("Me guider", func() -> void:
			histoire.guide.suivre(histoire.habitants.but(c.id))
			menu.fermer(), "pelote"))


## Son portrait, et les fils qui partent de lui vers ceux qu'il connaît.
func _eventail(c: Cerveau, connu: bool) -> Control:
	var e := Eventail.new()
	e.rond = Medaillons.Rond.new(c.id, 124.0 if etroit() else 118.0, connu, Medaillons.cadre(c, connu))
	e.add_child(e.rond)
	var v := Papeterie.large(Papeterie.colonne(4)) as VBoxContainer
	v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	e.add_child(v)
	var liens: Dictionary = c.fiche["liens"]
	var autres := liens.keys()
	autres.sort_custom(func(a: String, b: String) -> bool: return float(liens[a][0]) > float(liens[b][0]))
	for id in autres:
		var a: Cerveau = rumeur.cerveaux[id]
		var la := rumeur.connus.has(id)
		# D'un inconnu, on ne sait que ce qui se voit : pas ce qui le lie aux autres.
		var b := _carton(id, false, a.nom() if la else Repliques.majuscule(String(a.fiche["allure"])), "")
		b.pressed.connect(montrer.bind(id))
		b.custom_minimum_size.y = 72.0
		var ligne := b.find_child("Dessous", true, false)
		var mots := ligne.get_parent() as VBoxContainer
		mots.remove_child(ligne)
		ligne.queue_free()
		var allure := mots.get_child(0) as Label
		allure.add_theme_font_size_override("font_size", 20)
		if connu:
			var l := Papeterie.texte(Repliques.majuscule(String(liens[id][1])), 17, Papeterie.SEPIA)
			mots.add_child(l)
			l.resized.connect(func() -> void: b.custom_minimum_size.y = maxf(mots.get_minimum_size().y + 23.0, 72.0))
		else:                                                         # « La dame à la boule de cristal » tient sur deux lignes
			allure.clip_text = false
			allure.text_overrun_behavior = TextServer.OVERRUN_NO_TRIMMING
			allure.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			allure.add_theme_constant_override("line_spacing", -5)
		v.add_child(b)
		e.fils.append([b, Medaillons.fil(float(liens[id][0]))])
	return e


func _ecrire_les_notes(c: Cerveau, l: VBoxContainer, connu: bool) -> void:
	var elle := "elle" if c.femme() else "il"
	for m in rumeur.messages_pour(c.id):
		_note(l, "message", "Vous avez un mot pour %s, de la part de %s." % [_lui(c), _nom(m[0])], Apparence.BORDEAUX)
	for cle in rumeur.messages:
		if String(cle).get_slice(">", 0) == c.id:
			var pour := _nom(String(cle).get_slice(">", 1))
			match int(rumeur.messages[cle]):
				1: _note(l, "message", "Vous portez un mot de sa part à %s." % pour)
				2: _note(l, "message", "%s attend de savoir ce qu'en a dit %s." % [Repliques.majuscule(elle), pour], Apparence.BORDEAUX)
	var maison: String = histoire.logis.maison_de(c.id)
	if maison != "" and histoire.logis.faites.has(maison):
		_note(l, "maison_amie", "Sa porte vous est ouverte. On y mange, on y dort, on y laisse ses affaires.", Apparence.VERT)
	elif maison != "":
		_note(l, "invitation", "%s vous attend : « %s »." % [Repliques.majuscule(elle), histoire.logis.textes()[maison]["titre"]], Apparence.BORDEAUX)
	if c.notes.has("faute"):
		_note(l, "coeur_brise", "Vous lui devez des excuses. Un cadeau qui lui plaît aide beaucoup.", Apparence.BORDEAUX)
	if connu:
		var su := 0
		var histoires: Array = c.dit["episodes"]
		for e in histoires:
			if c.deja_dit(e["dit"][0]):
				_note(l, "lys", String(e["note"]))
				su += 1
		if c.deja_dit(c.dit["secret"]["dit"][0]):
			_note(l, "sceau_parole", "Son secret : %s" % _petite(String(c.dit["secret"]["note"])))
		elif su == histoires.size() and c.degre() >= Cerveau.AMI:
			_note(l, "inconnu", "%s a encore quelque chose sur le cœur. Demandez-lui." % Repliques.majuscule(elle), Apparence.VERT)
		elif su == histoires.size():
			_note(l, "inconnu", "%s garde quelque chose pour %s. Il faut être de ses amis." % [Repliques.majuscule(elle), _lui(c)], Papeterie.SEPIA)
		else:
			_note(l, "inconnu", "%s n'a pas tout raconté." % Repliques.majuscule(elle), Papeterie.SEPIA)
		for q in ["question", "question2"]:
			for r in (c.dit.get(q, {}) as Dictionary).get("r", []):
				if c.reponses.get(q) == r["cle"]:
					_note(l, "parler", "« %s » Vous avez répondu : « %s »" % [_nu(c.dit[q]["q"][-1]), _nu(r["roi"])])
		for g in [["aime", "A aimé"], ["bof", "A dit merci pour"], ["deteste", "N'a pas aimé"]]:
			var noms := c.recus.keys().filter(func(a: String) -> bool: return _gout(c, a) == g[0]).map(func(a: String) -> String: return String(histoire.survie.article(a).get("nom", a)).to_lower())
			if not noms.is_empty():
				_note(l, "bouquet", "%s : %s." % [g[1], ", ".join(PackedStringArray(noms))])
		for n in c.sait:
			if c.sait[n][3] and rumeur.textes["nouvelles"].has(n):
				var par := String(c.sait[n][0])
				_note(l, "oreille", "%s %s" % [String(rumeur.textes["nouvelles"][n]["dit"]), ("%s le sait par %s." % [Repliques.majuscule(elle), _nom(par)]) if rumeur.cerveaux.has(par) else ("%s l'a vu." % Repliques.majuscule(elle) if par == "" else "%s l'a entendu dire." % Repliques.majuscule(elle))], Papeterie.SEPIA)
	_note(l, "cible", _ou_croiser(c), Papeterie.SEPIA)


static func _gout(c: Cerveau, a: String) -> String:
	return "aime" if a in c.fiche["aime"] else ("deteste" if a in c.fiche["deteste"] else "bof")


func _nom(id: String) -> String:
	return rumeur.nom_de(rumeur.cerveaux[id])


static func _petite(t: String) -> String:
	return t.left(1).to_lower() + t.substr(1)


static func _nu(t: String) -> String:
	return t.trim_prefix("« ").trim_suffix(" »")


func _note(l: VBoxContainer, dessin: String, texte: String, teinte := Apparence.ENCRE) -> void:
	var h := Papeterie.rangee(10)
	var v := Apparence.vignette_objet(dessin, 30)
	v.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	h.add_child(v)
	h.add_child(Papeterie.large(Papeterie.texte(texte, 19, teinte)))
	l.add_child(h)


## Les rues où l'on a le plus de chances de tomber sur cette personne.
func _ou_croiser(c: Cerveau) -> String:
	var lieux: Array = c.fiche["lieux"]
	if lieux.is_empty():
		var ou: Dictionary = histoire.habitants.ou_est(c.id)
		if ou.is_empty():
			return "L'histoire vous mènera à %s, un jour ou l'autre." % _lui(c)
		return "Toujours au même endroit : %s." % _petite_place(histoire.guide.nom_du_lieu(ou["ou"]))
	var noms := []
	for l in lieux:
		var n := _petite_place(histoire.guide.nom_du_lieu(Vector3(l[0], 0, l[1])))
		if not n in noms:
			noms.append(n)
	return "On %s croise ici : %s.%s" % ["la" if c.femme() else "le", ", ".join(PackedStringArray(noms)), {"nuit": " La nuit seulement.", "jour": " Jamais la nuit."}.get(String(c.fiche["heures"]), "")]


static func _petite_place(t: String) -> String:
	return t.trim_prefix("Pas loin de : ")


## Un portrait, et des fils tendus vers les cartes d'à côté.
class Eventail extends HBoxContainer:
	const Encre := preload("res://scripts/apparence.gd")
	var rond: Control
	var fils := []              # [carte, couleur]

	func _init() -> void:
		add_theme_constant_override("separation", 44)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		sort_children.connect(queue_redraw)

	func _draw() -> void:
		var de := rond.position + rond.size * 0.5
		for f in fils:
			var b := f[0] as Control
			var a := (b.get_parent() as Control).position + b.position + Vector2(4, b.size.y * 0.5)
			var pts := PackedVector2Array()
			for k in 17:
				var t := k / 16.0
				pts.append(de.bezier_interpolate(Vector2(a.x - 18.0, de.y), Vector2(de.x + 56.0, a.y), a, t))
			draw_polyline(pts, Color(Encre.ENCRE, 0.35), 6.0, true)
			draw_polyline(pts, f[1], 3.6, true)
