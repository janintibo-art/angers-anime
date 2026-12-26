extends "res://scripts/page.gd"
## Les quêtes : à gauche, les chapitres de l'histoire et les collections du roi ; à droite, ce qu'on a choisi, étape par
## étape, avec l'avis de Pixel (donnees/guide.json). « Me guider » lance la pelote de fil d'or (guide.gd).

const Guide := preload("res://scripts/guide.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Album := preload("res://scripts/album.gd")
const Tapisserie := preload("res://scripts/tapisserie.gd")
const ROMAINS := ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
## Le dessin de chaque chapitre ; un chapitre pas encore atteint n'en a pas.
const DESSINS := {"Q01": "chateau", "Q02": "carte_identite", "Q03": "micro", "Q04": "theatre", "Q05": "maison_adam", "Q06": "sceau_vide"}
## Les collections : leur nom, leur dessin, comment on dit « fait ».
const RECUEILS := {
	"sceaux": ["Les sceaux du retour", "sceau_identite", "Gagné"],
	"souvenirs": ["Les souvenirs du roi", "souvenir", "Retrouvé"],
	"dessous": ["Le dessous", "plaque", "Trouvé"],
	"fonds": ["L'ardoise du roi", "ardoise", "Rendu"],
	"squats": ["Les maisons du roi", "squat", "Ouverte"],
	"tresors": ["Les chasses au trésor", "tresor", "Déterré"],
	"peche": ["Le carnet de pêche", "canne", "Pris"],
	"domaine": ["Le tour du domaine", "chateau", "Déjà vu"],
	"couchant": ["Le tour du couchant", "baumette", "Déjà vu"],
	"sommets": ["Les toits du royaume", "sommet", "Déjà gravi"],
	"curiosites": ["Le bonjour aux choses", "curiosite", "Salué"],
	"affaires": ["Les affaires de Griotte", "cerises", ""],
}

var choisi := ""
var _guide: Guide
var _liste: VBoxContainer
var _fiche: VBoxContainer
var _dessous: Label
var _souvenir := ""               # le souvenir ouvert en grand
var _ecoute := false              # le roi le raconte, dans le livre


func batir() -> void:
	_guide = histoire.guide
	var h := Papeterie.rangee(16)
	Papeterie.remplir(self, h)
	var gauche := Papeterie.colonne(10)
	gauche.custom_minimum_size.x = 390 if etroit() else 430
	h.add_child(gauche)
	var tete := en_tete("quetes", "Les quêtes", "")
	_dessous = tete.find_child("Dessous", true, false)
	gauche.add_child(tete)
	_liste = Papeterie.colonne(8)
	gauche.add_child(Papeterie.defile(_liste))
	var f := Papeterie.plein(Papeterie.fiche(Vector2(22, 16))) as PanelContainer
	_fiche = Papeterie.colonne(10)
	f.add_child(_fiche)
	h.add_child(f)


## On retrouve toujours la quête en cours.
func entrer() -> void:
	var id: String = histoire.quete_active()
	choisi = id if id != "" else "sceaux"
	_souvenir = ""
	rafraichir()


func ranger() -> void:
	_se_taire()
	Papeterie.vider(_fiche)
	Album.ranger()


## D'un souvenir ouvert, on revient d'abord à la tapisserie.
func reculer() -> bool:
	if _souvenir == "":
		return false
	_ouvrir_le_souvenir("")
	return true


func rafraichir() -> void:
	var finies: int = histoire.quetes.values().count("finie")
	_dessous.text = "Aucun chapitre fini. C'est un bon début de livre." if finies == 0 else "%d chapitre%s fini%s, et le livre tient encore." % [finies, "s" if finies > 1 else "", "s" if finies > 1 else ""]
	Papeterie.vider(_liste)
	var n := 0
	for id in histoire.donnees["quetes"]:
		_liste.add_child(_chapitre(id, n))
		n += 1
		if not histoire.quetes.has(id):
			break          # un seul chapitre à venir : on ne compte pas ceux qui restent
	_liste.add_child(Papeterie.titre("Et entre deux chapitres", 23, Apparence.BORDEAUX, false))
	for cle in RECUEILS:
		if (cle != "affaires" or _griotte_connue()) and (cle != "souvenirs" or histoire.souvenirs.ouverts()):
			_liste.add_child(_recueil(cle))
	_ecrire_la_fiche()


func montrer(cle: String) -> void:
	choisi = cle
	_souvenir = ""
	_se_taire()
	rafraichir()


# --- La liste -----------------------------------------------------------------------------------------------

## Une carte de la liste : un dessin, un nom, une ligne dessous, et ce qu'on veut à droite.
func _carte(cle: String, dessin: String, nom: String, detail: String, a_droite: Control) -> Button:
	var b := Papeterie.carton(cle == choisi)
	b.custom_minimum_size.y = 74.0
	b.pressed.connect(montrer.bind(cle))
	var h := Papeterie.rangee(11)
	Papeterie.remplir(b, h, 9.0)
	h.add_child(Apparence.vignette_objet(dessin, 54))
	var c := Papeterie.large(Papeterie.colonne(-3)) as VBoxContainer
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(c)
	c.add_child(Papeterie.court(Papeterie.titre(nom, 21, Apparence.ENCRE, false)))
	c.add_child(Papeterie.court(Papeterie.texte(detail, 17, Papeterie.SEPIA, false)))
	if a_droite:
		a_droite.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(a_droite)
	return b


func _chapitre(id: String, n: int) -> Button:
	var q: Dictionary = histoire.donnees["quetes"][id]
	match String(histoire.quetes.get(id, "")):
		"finie":
			return _carte(id, DESSINS.get(id, "quetes"), q["titre"], "Chapitre %s, fini" % ROMAINS[n], Apparence.vignette("coche", 30))
		"active":
			return _carte(id, DESSINS.get(id, "quetes"), q["titre"], "Chapitre %s, en cours" % ROMAINS[n], Apparence.vignette("lys", 32))
	var b := _carte(id, "inconnu", "Chapitre %s" % ROMAINS[n], "L'encre n'est pas sèche", null)
	b.disabled = true
	b.focus_mode = Control.FOCUS_NONE
	b.modulate = Color(1, 1, 1, 0.55)
	return b


## [combien, sur combien] d'une collection.
func _compte(cle: String) -> Array:
	match cle:
		"sceaux": return [histoire.sceaux().size(), histoire.donnees["sceaux"].size()]
		"souvenirs": return [histoire.souvenirs.combien() + int(histoire.souvenirs.trouve(histoire.souvenirs.dernier)), histoire.souvenirs.total() + int(histoire.souvenirs.combien() == histoire.souvenirs.total())]
		"dessous": return [Album.LIEUX.filter(func(l: String) -> bool: return histoire.dessous.vus.has(l)).size(), Album.LIEUX.size()]
		"fonds": return [histoire.dessous.fonds.rang(), histoire.dessous.fonds.ETAPES.size() - 1]
		"squats": return [histoire.squats.ouvertes().size(), histoire.squats.maisons.size()]
		"tresors": return [histoire.tresors.coffres(), histoire.tresors.chasses.size()]
		"peche": return [histoire.peche.especes(), (histoire.peche.textes["prises"] as Dictionary).size()]
		"domaine": return [histoire.domaine.combien(), histoire.domaine.lieux.size()]
		"couchant": return [histoire.couchant.combien(), histoire.couchant.lieux.size()]
		"sommets": return [histoire.sommets.combien(), histoire.sommets.liste().size()]
		"curiosites": return [_guide.donnees["devinettes"].keys().filter(func(k: String) -> bool: return histoire.vus.has(k)).size(), _guide.donnees["devinettes"].size()]
	return [histoire.survie.trafic.livrees if histoire.survie.trafic.etat == "livraison" else 0, histoire.survie.trafic.BOUTEILLES]


func _recueil(cle: String) -> Button:
	var n := _compte(cle)
	if cle == "affaires":
		var mots := {"": "Rien en ce moment. Officiellement.", "livraison": "Livraison en cours", "prime": "Griotte attend vos comptes"}
		return _carte(cle, "cerises", RECUEILS[cle][0], mots.get(histoire.survie.trafic.etat, ""), null)
	var c := Papeterie.colonne(1)
	var l := Papeterie.titre("%d / %d" % n, 20, Apparence.VERT if n[0] == n[1] else Apparence.ENCRE, false)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	c.add_child(l)
	var b := Apparence.barre(Vector2(84, 14), Color("86c98a") if n[0] == n[1] else Color("f0b35c"))
	b.value = 100.0 * n[0] / maxi(n[1], 1)
	c.add_child(b)
	var detail := "Complet !" if n[0] == n[1] else ("À commencer" if n[0] == 0 else "Encore %d" % (n[1] - n[0]))
	if cle == "fonds" and n[0] > 0:
		detail = "Effacée !" if n[0] == n[1] else "Une dette de 1455, plus les intérêts"
	return _carte(cle, RECUEILS[cle][1], RECUEILS[cle][0], detail, c)


func _griotte_connue() -> bool:
	return histoire.survie.trafic.etat != "" or histoire.survie.trafic.tournees > 0


# --- La fiche -------------------------------------------------------------------------------------------------

func _ecrire_la_fiche() -> void:
	Papeterie.vider(_fiche)
	var dedans := Papeterie.colonne(9)
	if (histoire.donnees["quetes"] as Dictionary).has(choisi):
		_ecrire_un_chapitre(dedans)
	elif _souvenir != "":
		_ecrire_un_souvenir(dedans)
	else:
		_titrer(RECUEILS[choisi][1], RECUEILS[choisi][0], {"affaires": "On n'en parle pas trop fort", "fonds": "Au bout de la Ligne du Fond"}.get(choisi, "%d sur %d" % _compte(choisi)))
		_fiche.add_child(Papeterie.defile(dedans))
		call("_ecrire_" + choisi, dedans)
		_pixel(choisi)
		if choisi in ["dessous", "fonds"]:
			_aller_dessous(histoire.dessous.fonds if choisi == "fonds" else histoire.dessous.royaume)
		elif choisi == "tresors":
			_fiche.add_child(Papeterie.bouton("Marcher en vrai", func() -> void:
				menu.montrer("regne")
				menu._pages["regne"].marcher(), "fleche"))
		elif choisi == "peche" and histoire.peche.quete < 3:
			# Tant que le slip n'est pas au mât, tout se passe au port : la pelote y mène, et Pierre y attend.
			var h := Papeterie.rangee(10)
			h.alignment = BoxContainer.ALIGNMENT_END
			_fiche.add_child(h)
			h.add_child(Papeterie.bouton("Me guider", func() -> void:
				_guide.suivre(histoire.habitants.but("pierre"))
				menu.fermer(), "pelote"))


func _titrer(dessin: String, nom: String, dessous: String) -> void:
	var h := Papeterie.rangee(16)
	_fiche.add_child(h)
	h.add_child(Apparence.vignette_objet(dessin, 92))
	var c := Papeterie.large(Papeterie.colonne(0)) as VBoxContainer
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(c)
	c.add_child(Papeterie.texte(dessous, 19, Papeterie.SEPIA, false))
	c.add_child(Papeterie.titre(nom, 30))


func _ecrire_un_chapitre(dedans: VBoxContainer) -> void:
	var id := choisi
	var q: Dictionary = histoire.donnees["quetes"][id]
	var active := String(histoire.quetes.get(id, "")) == "active"
	var etapes: Array = q.get("objectifs", [])
	_titrer(DESSINS.get(id, "quetes"), q["titre"], "Chapitre %s%s" % [ROMAINS[(histoire.donnees["quetes"] as Dictionary).keys().find(id)], "" if active else ", fini"])
	_fiche.add_child(Papeterie.defile(dedans))
	dedans.add_child(Papeterie.texte(String(q.get("resume", "")), 21))
	var courant: Dictionary = histoire.objectif_courant(id)
	var reste := 0
	for o in etapes:
		if not active or histoire.faits.has("%s.%s" % [id, o["id"]]):
			dedans.add_child(_etape("coche", String(o["texte"]), Papeterie.SEPIA, 19))
		elif o == courant:
			var n := int(o.get("compte", 1))
			dedans.add_child(_etape("lys", String(o["texte"]) + (" (%d sur %d)" % [histoire._compte(id, o), n] if n > 1 else ""), Apparence.BORDEAUX, 22))
		else:
			reste += 1
	if reste > 0:
		dedans.add_child(Papeterie.texte("Et après ? %s Le livre ne raconte pas la fin au milieu." % ("Encore une étape." if reste == 1 else "Encore %d étapes." % reste), 18, Papeterie.SEPIA))
	if q.get("a_suivre", false):
		dedans.add_child(_etape("journal", "La suite est en train de se broder. Elle arrivera dans une prochaine version.", Papeterie.SEPIA, 20))
	if not active:
		return
	_pixel("%s.%s" % [id, courant["id"]] if not courant.is_empty() else id)
	var but := _guide.but_de_la_quete()
	if but.is_empty():
		if not courant.is_empty():
			_fiche.add_child(Papeterie.texte("C'est ici même, à portée de couronne. Ouvrez l'œil.", 20, Apparence.VERT))
		return
	var ici := Vector2(but["ou"].x - _guide.depart().x, but["ou"].z - _guide.depart().z).length()
	var h := Papeterie.rangee(10)
	_fiche.add_child(h)
	h.add_child(Papeterie.large(Papeterie.texte("À %s d'ici" % Chronique.distance(ici) if ici > 25.0 else "À deux pas d'ici", 19, Papeterie.SEPIA, false)))
	h.add_child(Papeterie.bouton("Voir sur la carte", func() -> void:
		menu.montrer("carte")
		menu._pages["carte"].montrer_la_quete(), "carte", "Reponse"))
	h.add_child(Papeterie.bouton("Me guider", func() -> void:
		_guide.suivre(but)
		menu.fermer(), "pelote"))


func _etape(dessin: String, texte: String, teinte: Color, taille: int) -> Control:
	var h := Papeterie.rangee(10)
	var v := Apparence.vignette(dessin, 28)
	v.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	h.add_child(v)
	h.add_child(Papeterie.large(Papeterie.texte(texte, taille, teinte)))
	return h


## L'avis de Pixel, à lire ou à entendre : on le touche, il le dit.
func _pixel(cle: String) -> void:
	var mots := _guide.conseil(cle)
	if mots == "":
		return
	var b := Papeterie.carton()
	b.tooltip_text = "Écouter Pixel"
	var h := Papeterie.rangee(12)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var p := Control.new()
	p.custom_minimum_size = Vector2(66, 66)
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pigeon := Papeterie.image(Apparence.objet("pigeon", "droleries"), 66)
	pigeon.size = Vector2(66, 66)
	p.add_child(pigeon)
	h.add_child(p)
	var l := Papeterie.large(Papeterie.texte("Pixel : « %s »" % mots, 19)) as Label
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	h.add_child(l)
	Papeterie.remplir(b, h, 10.0)
	_fiche.add_child(b)
	# Un bouton ne prend pas de lui-même la hauteur de ce qu'il contient.
	b.custom_minimum_size.y = 88.0
	l.resized.connect(func() -> void: b.custom_minimum_size.y = maxf(l.get_minimum_size().y, 66.0) + 22.0)
	b.pressed.connect(func() -> void:
		Sons.dire("Pixel", mots)
		var tw := pigeon.create_tween()
		for k in 3:
			tw.tween_property(pigeon, "position:y", -9.0, 0.09).set_ease(Tween.EASE_OUT)
			tw.tween_property(pigeon, "position:y", 0.0, 0.10).set_ease(Tween.EASE_IN))


# --- Les collections --------------------------------------------------------------------------------------------

func _ecrire_sceaux(dedans: VBoxContainer) -> void:
	var h := HFlowContainer.new()
	h.add_theme_constant_override("h_separation", 14)
	h.add_theme_constant_override("v_separation", 10)
	h.alignment = FlowContainer.ALIGNMENT_CENTER
	dedans.add_child(h)
	for id in histoire.donnees["sceaux"]:
		var a: bool = histoire.objets.has(id)
		var c := Papeterie.colonne(2)
		c.custom_minimum_size.x = 140
		c.add_child(Apparence.vignette_objet(id if a else "sceau_vide", 120))
		c.get_child(0).size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		var nom := Papeterie.phrase(String((histoire.donnees["objets"] as Dictionary).get(id, "")).trim_prefix("le ").to_lower())
		var l := Papeterie.texte(nom if a else "Pas encore", 19, Apparence.ENCRE if a else Papeterie.SEPIA)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		c.add_child(l)
		h.add_child(c)
	dedans.add_child(Papeterie.texte("Réunis, ils ouvrent un passage vers 1480. Séparés, ils font de très beaux dessous de verre.", 20))


## La tapisserie de sa vie : une bande par souvenir, dans l'ordre des années. Une bande nue dit où l'aiguille attend.
func _ecrire_souvenirs(dedans: VBoxContainer) -> void:
	var s: Node3D = histoire.souvenirs
	dedans.add_child(Papeterie.texte("Des aiguilles d'or, piquées là où c'est arrivé, ou au plus près. Le roi s'y arrête, et il raconte sa vraie vie. Le tampon dit si c'est vrai, si c'est une légende, ou si l'on en discute encore.", 20))
	var ici := _guide.depart()
	var loin := func(id: String) -> float: return Vector2(s.place(id).x - ici.x, s.place(id).z - ici.z).length()
	var reste: Array = s.a_trouver()
	if not reste.is_empty():
		var pres: String = reste.reduce(func(a: String, b: String) -> String: return b if loin.call(b) < loin.call(a) else a)
		var h := Papeterie.rangee(10)
		h.add_child(Apparence.vignette("lys", 28))
		h.add_child(Papeterie.large(Papeterie.texte("%s : %s, à %s." % ["Le dernier" if pres == s.dernier else "Le plus proche", s.ou_dit(pres), Chronique.distance(loin.call(pres))], 21, Apparence.BORDEAUX)))
		h.add_child(Papeterie.bouton("Me guider", func() -> void:
			_guide.suivre(s.but(pres))
			menu.fermer(), "pelote"))
		dedans.add_child(h)
	var g := _grille()
	dedans.add_child(g)
	for id: String in s.ordre:
		var eu: bool = s.trouve(id)
		if eu or id != s.dernier or id in reste:
			g.add_child(Tapisserie.carte(s.fiches[id], id, eu, "à " + Chronique.distance(loin.call(id)), _ouvrir_le_souvenir.bind(id) if eu else _sur_la_carte.bind(id)))


func _ouvrir_le_souvenir(id: String) -> void:
	_se_taire()
	_souvenir = id
	_ecrire_la_fiche()
	Sons.jouer("papier", -8.0)


func _sur_la_carte(id: String) -> void:
	_se_taire()
	menu.montrer("carte")
	menu._pages["carte"].montrer_un_souvenir(id)


func _ecrire_un_souvenir(dedans: VBoxContainer) -> void:
	var s: Node3D = histoire.souvenirs
	var f: Dictionary = s.fiches[_souvenir]
	var id := _souvenir
	_titrer("souvenir", f["titre"], "%s  ·  %s" % [f["quand"], f["ou"]])
	_fiche.add_child(Papeterie.defile(dedans))
	Tapisserie.ouvrir(dedans, f, id)
	var h := Papeterie.rangee(10)
	_fiche.add_child(h)
	h.add_child(Papeterie.bouton("Retour", _ouvrir_le_souvenir.bind(""), "", "Reponse"))
	h.add_child(Papeterie.large(Control.new()))
	h.add_child(Papeterie.bouton("Voir sur la carte", _sur_la_carte.bind(id), "carte", "Reponse"))
	h.add_child(Papeterie.bouton("Écouter le roi", func() -> void:
		_ecoute = true
		Sons.dire_a_la_suite((f["recit"] as Array).map(func(p: String) -> Array: return ["René", p])), "parler"))


func _se_taire() -> void:
	if _ecoute:
		_ecoute = false
		Sons.taire()


func _ecrire_domaine(dedans: VBoxContainer) -> void:
	_ecrire_un_tour(dedans, histoire.domaine)


func _ecrire_couchant(dedans: VBoxContainer) -> void:
	_ecrire_un_tour(dedans, histoire.couchant)


func _ecrire_un_tour(dedans: VBoxContainer, tour: Node) -> void:
	var d: Dictionary = tour.fiche
	_lieux(dedans, "domaine", tour.lieux, tour.vu, String(d.get("indice", "")), int(d.get("prime", 0)))


func _ecrire_sommets(dedans: VBoxContainer) -> void:
	var d: Dictionary = histoire.sommets.fiche
	var ou := {}
	for nom in histoire.sommets.liste():
		var p: Array = histoire.sommets.liste()[nom]["ou"]
		ou[nom] = Vector3(p[0], 0, p[1])
	_lieux(dedans, "sommets", ou, histoire.sommets.atteint, String(d.get("indice", "")), int(d.get("prime", 0)))


## Dix lieux à cocher ; les plus proches d'abord, et ceux qui sont faits en dernier. Toucher un lieu le montre sur la carte.
func _lieux(dedans: VBoxContainer, sorte: String, ou: Dictionary, fait: Callable, indice: String, prime: int) -> void:
	dedans.add_child(Papeterie.texte(indice, 20))
	if not ou.keys().all(fait):
		dedans.add_child(_etape("bourse", "Prime quand tout est fait : %s." % histoire.survie.euros(prime), Apparence.VERT, 19))
	var ici := _guide.depart()
	var loin := func(nom: String) -> float: return Vector2(ou[nom].x - ici.x, ou[nom].z - ici.z).length() + (1.0e6 if fait.call(nom) else 0.0)
	var noms := ou.keys()
	noms.sort_custom(func(a: String, b: String) -> bool: return loin.call(a) < loin.call(b))
	var g := _grille()
	dedans.add_child(g)
	for nom in noms:
		var oui: bool = fait.call(nom)
		var b := Papeterie.large(Papeterie.carton()) as Button
		b.custom_minimum_size = Vector2(0, 62)
		b.pressed.connect(func() -> void:
			menu.montrer("carte")
			menu._pages["carte"].montrer_un_lieu(sorte, nom))
		var h := Papeterie.rangee(8)
		Papeterie.remplir(b, h, 8.0)
		h.add_child(Apparence.vignette("coche", 30) if oui else Apparence.vignette_objet("cible", 34))
		var c := Papeterie.large(Papeterie.colonne(-2)) as VBoxContainer
		c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		c.add_child(Papeterie.court(Papeterie.texte(nom, 19, Papeterie.SEPIA if oui else Apparence.ENCRE, false)))
		c.add_child(Papeterie.court(Papeterie.texte(RECUEILS[sorte][2] if oui else "À %s" % Chronique.distance(loin.call(nom)), 16, Papeterie.SEPIA, false)))
		h.add_child(c)
		g.add_child(b)


## Les maisons condamnées, et ce qu'il y a mis ; puis tout ce que la rue lui a donné. Celles qu'il n'a pas vues sont là
## aussi, avec leur rue : la ville est grande.
func _ecrire_squats(dedans: VBoxContainer) -> void:
	var q: Node = histoire.squats
	dedans.add_child(Papeterie.texte("Des planches aux fenêtres, une couronne à la craie sur la porte : trois planches à arracher, et c'est chez vous. Ce que la ville laisse sur ses trottoirs fera les meubles.", 20))
	var ici := _guide.depart()
	var loin := func(id: String) -> float:
		var ou: Vector3 = q.but(id)["ou"]
		return Vector2(ou.x - ici.x, ou.z - ici.z).length()
	var rang := func(id: String) -> float: return loin.call(id) + (0.0 if q.ouvert(id) else (1.0e5 if id in q.decouvertes() else 2.0e5))
	var ids: Array = q.maisons.keys()
	ids.sort_custom(func(a: String, b: String) -> bool: return rang.call(a) < rang.call(b))
	var g := _grille()
	dedans.add_child(g)
	for id: String in ids:
		var b := Papeterie.large(Papeterie.carton()) as Button
		b.custom_minimum_size = Vector2(0, 62)
		b.pressed.connect(func() -> void:
			menu.montrer("carte")
			menu._pages["carte"].montrer_une_maison(id))
		var h := Papeterie.rangee(8)
		Papeterie.remplir(b, h, 8.0)
		var dessin := Apparence.vignette("squat", 40)
		if not q.ouvert(id):
			dessin.modulate = Color(0.62, 0.62, 0.70, 0.85)
		h.add_child(dessin)
		var c := Papeterie.large(Papeterie.colonne(-2)) as VBoxContainer
		c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		c.add_child(Papeterie.court(Papeterie.texte(q.nom_dit(id), 19, Apparence.ENCRE, false)))
		var ou_est := "%s, à %s" % [_guide.nom_du_lieu(q.but(id)["ou"]), Chronique.distance(loin.call(id))]
		c.add_child(Papeterie.court(Papeterie.texte(q.etat_dit(id) if q.ouvert(id) else ou_est, 16, Papeterie.SEPIA, false)))
		h.add_child(c)
		g.add_child(b)
	var sortes: Array = q.objets()
	var eus := sortes.filter(func(n: String) -> bool: return histoire.trouvailles.connus.has(n)).size()
	dedans.add_child(Papeterie.titre("Donné par la rue : %d sur %d" % [eus, sortes.size()], 22))
	var tas := HFlowContainer.new()
	tas.add_theme_constant_override("h_separation", 4)
	tas.add_theme_constant_override("v_separation", 4)
	tas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dedans.add_child(tas)
	for nom: String in sortes:
		var im := Papeterie.image(Apparence.objet(nom, "trouvailles"), 58)
		if not histoire.trouvailles.connus.has(nom):
			im.modulate = Color(0.10, 0.08, 0.16, 0.20)          # une ombre : il sait qu'il manque quelque chose
		tas.add_child(im)


## Les huit chasses, et ce qu'elles ont rapporté ; un trésor encore en terre n'est qu'un coffret.
func _ecrire_tresors(dedans: VBoxContainer) -> void:
	var t: Node3D = histoire.tresors
	dedans.add_child(Papeterie.texte("Le roi a semé ses affaires dans la vraie ville. Une énigme mène à un vrai lieu, on y creuse d'un bouton, et la réponse est sous vos yeux. Il faut un téléphone, et des jambes.", 20))
	if t.chasse != "":
		dedans.add_child(_etape("lys", "%s : étape %d sur %d." % [t.chasses[t.chasse]["nom"], t.rang(t.chasse) + 1, t.chasses[t.chasse]["etapes"].size()], Apparence.BORDEAUX, 21))
	var g := _grille()
	dedans.add_child(g)
	for id: String in t.chasses:
		var c: Dictionary = t.chasses[id]
		var finie: int = t.finies.get(id, 0)
		var h := Papeterie.large(Papeterie.rangee(9)) as HBoxContainer
		h.custom_minimum_size.y = 62
		h.add_child(Papeterie.image(Apparence.objet(c["objet"], "trouvailles") if finie > 0 else Apparence.objet("tresor"), 52))
		var l := Papeterie.large(Papeterie.colonne(-2)) as VBoxContainer
		l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		l.add_child(Papeterie.court(Papeterie.texte(c["nom"], 19, Apparence.ENCRE, false)))
		var rang: int = t.rang(id)
		var etat: String = "Étape %d sur %d" % [rang + 1, c["etapes"].size()] if rang > 0 else ["", "Déterré de loin", "Déterré, sur place"][finie]
		if etat == "":
			etat = "%s, %s" % [c["ou"], Chronique.distance(float(c["metres"]))]
		l.add_child(Papeterie.court(Papeterie.texte(etat, 16, Papeterie.SEPIA, false)))
		h.add_child(l)
		g.add_child(h)
	if t.metres >= 100.0:
		dedans.add_child(_ligne_d_objet("marche", "Marchés pour de vrai : %s." % Chronique.distance(t.metres)))


## Le carnet de pêche : où en est le slip de Pierre, puis ce que le roi a sorti de l'eau. Une prise jamais vue n'a qu'un
## indice, sans nom ni dessin.
func _ecrire_peche(dedans: VBoxContainer) -> void:
	var p: Node3D = histoire.peche
	var carnet: Dictionary = p.textes["carnet"]
	dedans.add_child(Papeterie.texte(String(carnet["intro"]), 20))
	dedans.add_child(_etape("lys", String(carnet["etapes"][p.quete]), Apparence.BORDEAUX, 21))
	var g := _grille()
	dedans.add_child(g)
	for id: String in p.textes["prises"]:
		var n := int(p.prises.get(id, 0))
		var h := Papeterie.large(Papeterie.rangee(9)) as HBoxContainer
		h.custom_minimum_size.y = 62
		h.add_child(Papeterie.image(Apparence.objet(id if n > 0 else "inconnu"), 52))
		var l := Papeterie.large(Papeterie.colonne(-2)) as VBoxContainer
		l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var nom: String = p.nom_de(id)
		l.add_child(Papeterie.court(Papeterie.texte(nom.left(1).to_upper() + nom.substr(1) if n > 0 else String(carnet["inconnue"]), 19, Apparence.ENCRE if n > 0 else Papeterie.SEPIA, false)))
		var dessous := String(carnet["indices"][id])
		if n > 0:
			dessous = String((carnet["pris"] as Dictionary).get(id, String(carnet["fois"][mini(n, 2) - 1]).format({"n": n})))
		l.add_child(Papeterie.court(Papeterie.texte(dessous, 16, Papeterie.SEPIA, false)))
		h.add_child(l)
		g.add_child(h)


## Le royaume des rats : où l'on en est, puis l'album des lieux ; un lieu pas encore trouvé n'a qu'un indice.
func _ecrire_dessous(dedans: VBoxContainer) -> void:
	var d: Node3D = histoire.dessous
	var r: Node3D = d.royaume
	var etapes: Dictionary = d.textes()["etapes"]
	var recit := PackedStringArray()
	for k in r.rang() + 1:
		recit.append(String(etapes[r.ETAPES[k]]["histoire"]))
	dedans.add_child(Papeterie.texte(" ".join(recit), 20))
	var reste := String(etapes[r.etape]["objectif"])
	if reste != "":
		dedans.add_child(_etape("lys", reste + (" (%d sur 3)" % r.vannes.size() if r.etape == "vannes" else ""), Apparence.BORDEAUX, 21))
	var g := _grille(3)
	dedans.add_child(g)
	for lieu: String in Album.LIEUX:
		g.add_child(_photo(lieu, d.vus.has(lieu), d.textes()["lieux"][lieu]))
	if d.vus.size() > 0:
		var plaques: int = d.plan()["regards"].size()
		dedans.add_child(_etape("coche", "Plaques ouvertes : %d sur %d. Galeries parcourues : %d %%." % [d.ouvertes.size(), plaques, roundi(d.part_du_plan() * 100.0)], Papeterie.SEPIA, 19))
	if r.jetons.size() > 0 or r.faits.has("scene/taurin_rencontre"):
		_grades(dedans, r)
	if r.faits.has("confrerie"):
		dedans.add_child(_ligne_d_objet("tastevin", "Membre de la Confrérie du Goulot sec. La carte est un tastevin, et il est lourd."))
	if r.record > 0:
		dedans.add_child(_ligne_d_objet("canard", "Record de la baignoire : %d canards rattrapés." % r.record))
	if r.adresse >= 0:
		dedans.add_child(_ligne_d_objet("cible", "Boule de fort : %s." % ("tout contre le maître" if r.adresse == 0 else "à %d cm du maître, au mieux" % r.adresse)))


## L'ardoise du roi : où en est la dette, les corvées, les sept chats, ce qu'il a fait de mieux, et les mots du métier.
func _ecrire_fonds(dedans: VBoxContainer) -> void:
	var f: Node3D = histoire.dessous.fonds
	var textes: Dictionary = histoire.dessous.textes()
	var mots: Dictionary = textes["fonds"]
	var recit := PackedStringArray()
	for k in f.rang() + 1:
		recit.append(String(mots["etapes"][f.ETAPES[k]]["histoire"]))
	dedans.add_child(Papeterie.texte(" ".join(recit), 20))
	if f.objectif() != "":
		dedans.add_child(_etape("lys", f.objectif(), Apparence.BORDEAUX, 21))
	if f.etape == "fini" and not f.faits.has("titre"):
		dedans.add_child(_etape("lys", "Honorine a retrouvé une ligne. Une toute petite.", Apparence.BORDEAUX, 21))
	if f.etape == "corvees":
		for c: String in f.CORVEES:
			var faite: bool = f.faits.has("corvee/" + c)
			dedans.add_child(_etape("coche" if faite else "lys", {"fendre": "Un bloc à fendre, au moins en quatre.", "soupe": "La soupe d'Edmond, à porter sur le fil.", "echo": "L'Écho, à ramener à la raison."}[c], Papeterie.SEPIA if faite else Apparence.ENCRE, 19))
	if f.rang() >= f.rang_de("corvees") or not f.chats.is_empty():
		_chats(dedans, f, textes["effets"])
	if f.records["fendre"] > 0:
		dedans.add_child(_ligne_d_objet("ardoise", "Meilleur bloc : %d ardoises. En tout, %d de rendues, sur quatre milliards." % [f.records["fendre"], f.ardoises]))
	if f.records["soupe"] > 0:
		dedans.add_child(_ligne_d_objet("soupe", "Soupe arrivée à bon port : %d %%, au mieux." % f.records["soupe"]))
	if f.ploufs > 0:
		dedans.add_child(_ligne_d_objet("plouf", "Plongeon%s dans le lac : %d. Le roi maintient que c'était voulu." % ["s" if f.ploufs > 1 else "", f.ploufs]))
	if f.faits.has("titre"):
		dedans.add_child(_ligne_d_objet("semelles", "Semelles de corde aux pieds : il grimpe un quart plus vite."))
	if f.ligne_connue():
		dedans.add_child(Papeterie.titre("Les mots d'en bas", 22))
		for m: Array in mots["lexique"]:
			dedans.add_child(Papeterie.texte("%s : %s." % [Papeterie.phrase(m[0]), m[1]], 18, Papeterie.SEPIA))
		dedans.add_child(Papeterie.texte(mots["verite"], 18))


## Les sept chats d'ardoise ; celui qu'on n'a pas trouvé n'est qu'une ombre.
func _chats(dedans: VBoxContainer, f: Node3D, phrases: Dictionary) -> void:
	dedans.add_child(Papeterie.titre("Les chats d'ardoise : %d sur %d" % [f.chats.size(), f.Mineurs.CHATS.size()], 22))
	var h := HFlowContainer.new()
	h.add_theme_constant_override("h_separation", 4)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dedans.add_child(h)
	for k: int in f.Mineurs.CHATS:
		var vu: bool = f.chats.has(k)
		var c := Papeterie.colonne(0)
		c.custom_minimum_size.x = 80
		var im := Papeterie.image(Apparence.objet("chat_ardoise"), 60)
		im.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		if not vu:
			im.modulate = Color(0.10, 0.08, 0.16, 0.22)
		c.add_child(im)
		# Son nom est le premier mot de la phrase qui le présente.
		var l := Papeterie.texte(String(phrases["chat_%d" % k][0]).get_slice(".", 0) if vu else "?", 15, Apparence.ENCRE if vu else Papeterie.SEPIA)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		c.add_child(l)
		h.add_child(c)


func _photo(lieu: String, vu: bool, fiche: Dictionary) -> Control:
	var b := Papeterie.large(Papeterie.carton()) as Button
	b.custom_minimum_size = Vector2(0, 172)
	b.disabled = not vu
	b.pressed.connect(func() -> void:
		menu.montrer("carte")
		menu._pages["carte"].montrer_un_dessous(lieu))
	var c := Papeterie.colonne(4)
	Papeterie.remplir(b, c, 11.0)
	var im := TextureRect.new()
	im.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	im.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	im.mouse_filter = Control.MOUSE_FILTER_IGNORE
	im.clip_contents = true
	Papeterie.plein(im)
	if vu:
		im.texture = Album.photo(lieu)
		c.add_child(im)
		var l := Papeterie.court(Papeterie.texte(String(fiche["nom"]), 17, Apparence.ENCRE, false))
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		c.add_child(l)
	else:
		b.focus_mode = Control.FOCUS_NONE
		var l := Papeterie.texte(String(fiche["indice"]), 17, Papeterie.SEPIA)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		c.add_child(Papeterie.plein(l))
	return b


## Les sept grades de Mithra. Un jeton trouvé brille ; Taurin veut le voir pour y croire.
func _grades(dedans: VBoxContainer, r: Node3D) -> void:
	dedans.add_child(Papeterie.titre("Les sept grades de Mithra : %d sur 7" % r.jetons.size(), 22))
	var h := HFlowContainer.new()
	h.add_theme_constant_override("h_separation", 6)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dedans.add_child(h)
	for k in range(1, 8):
		var c := Papeterie.colonne(0)
		c.custom_minimum_size.x = 92
		var im := Papeterie.image(Apparence.objet("jeton" if r.jetons.has(k) else "jeton_vide"), 64)
		im.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		c.add_child(im)
		var l := Papeterie.texte(Papeterie.phrase(String(histoire.dessous.textes()["grades"][str(k)])), 15, Apparence.ENCRE if r.jetons.has(k) else Papeterie.SEPIA)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		c.add_child(l)
		h.add_child(c)
	if not r._a_rendre().is_empty() and r.faits.has("scene/taurin_rencontre"):
		dedans.add_child(Papeterie.texte("Taurin, au temple, veut les voir pour y croire.", 18, Papeterie.SEPIA))


func _ligne_d_objet(dessin: String, texte: String) -> Control:
	var h := Papeterie.rangee(10)
	h.add_child(Apparence.vignette_objet(dessin, 40))
	var l := Papeterie.large(Papeterie.texte(texte, 19)) as Label
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	h.add_child(l)
	return h


func _aller_dessous(recit: Node3D) -> void:
	var but: Dictionary = recit.but()
	var h := Papeterie.rangee(10)
	h.alignment = BoxContainer.ALIGNMENT_END
	_fiche.add_child(h)
	h.add_child(Papeterie.bouton("Voir le plan", func() -> void:
		menu.montrer("carte")
		menu._pages["carte"].montrer_le_plan(), "carte", "Reponse"))
	if not but.is_empty():
		h.add_child(Papeterie.bouton("Me guider", func() -> void:
			_guide.suivre(but)
			menu.fermer(), "pelote"))


func _grille(colonnes := 2) -> GridContainer:
	var g := GridContainer.new()
	g.columns = colonnes
	g.add_theme_constant_override("h_separation", 8)
	g.add_theme_constant_override("v_separation", 8)
	g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return Papeterie.large(g)


## Ce qu'il a salué porte son nom ; le reste, une devinette.
func _ecrire_curiosites(dedans: VBoxContainer) -> void:
	var g := _grille()
	dedans.add_child(g)
	var d: Dictionary = _guide.donnees["devinettes"]
	var sortes := d.keys()
	sortes.sort_custom(func(a: String, b: String) -> bool: return not histoire.vus.has(a) and histoire.vus.has(b))
	for s in sortes:
		var vu: bool = histoire.vus.has(s)
		var nom := Papeterie.phrase(String(histoire.donnees["curiosites"][s]["nom"]))
		var h := Papeterie.large(Papeterie.rangee(8)) as HBoxContainer
		h.custom_minimum_size.y = 46
		h.add_child(Apparence.vignette("coche", 26) if vu else Apparence.vignette_objet("inconnu", 32))
		var l := Papeterie.large(Papeterie.texte(nom if vu else String(d[s]), 18, Apparence.ENCRE if vu else Papeterie.SEPIA)) as Label
		l.custom_minimum_size.x = 100
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		h.add_child(l)
		g.add_child(h)


func _ecrire_affaires(dedans: VBoxContainer) -> void:
	var t: CanvasLayer = histoire.survie.trafic
	match t.etat:
		"livraison":
			dedans.add_child(Papeterie.texte("Trois bouteilles de guignolet à livrer à trois passants du centre. Une cerise flotte au-dessus de leur tête, par discrétion.", 21))
			dedans.add_child(_etape("lys", "Livrées : %d sur %d" % [t.livrees, t.BOUTEILLES], Apparence.BORDEAUX, 22))
			if t.perdues > 0:
				dedans.add_child(_etape("exclamation", "Perdues en route : %d. Griotte sait compter jusque-là." % t.perdues, Apparence.BORDEAUX, 20))
		"prime":
			dedans.add_child(Papeterie.texte("Tout est livré. Tonton Griotte vous attend avec la prime, ou avec ses questions.", 21))
		_:
			dedans.add_child(Papeterie.texte("Le guignolet se repose. Repassez voir Griotte : une bouteille de liqueur ne se livre jamais seule.", 21))
	if t.tournees > 0:
		dedans.add_child(_etape("coche", "Tournées menées à bien : %d" % t.tournees, Papeterie.SEPIA, 19))
