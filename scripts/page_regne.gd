extends "res://scripts/page.gd"
## Le règne : son image et son surnom, la chronique de ce que le roi a fait sans y penser, trois marque-pages où revenir,
## et tout ce qui ne va pas ailleurs : pigeonnier, promenade pour de vrai, réglages, photo, grimoire, écran-titre, sortie.

const Archives := preload("res://scripts/archives.gd")
const Parties := preload("res://scripts/parties.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Colombier := preload("res://scripts/colombier.gd")
const PagePigeonnier := preload("res://scripts/page_pigeonnier.gd")
const PagePromenade := preload("res://scripts/page_promenade.gd")
const Qualite := preload("res://scripts/qualite.gd")
## Les deux façons de régner : le dessin, le nom, ce que cela change.
const ALLURES := {false: ["quignon", "À la dure", "La faim et la fatigue comptent"], true: ["pantoufles", "En pantoufles", "Ni faim ni fatigue"]}

var _colonnes: HBoxContainer
var _pigeonnier: PagePigeonnier
var _promenade: PagePromenade
var _grande: Control           # l'un ou l'autre : il prend toute la page, à la place des colonnes
var _portrait: VBoxContainer
var _pages: VBoxContainer
var _droite: VBoxContainer
var _panneau := ""             # ce que montre la colonne de droite : "", "flaner", "grimoire"
var _marque := 0               # le marque-page touché
var _sortir := false


func batir() -> void:
	var h := Papeterie.rangee(18)
	_colonnes = h
	Papeterie.remplir(self, h)
	_portrait = Papeterie.colonne(5)
	_portrait.custom_minimum_size.x = 284 if etroit() else 320
	h.add_child(_portrait)
	var milieu := Papeterie.plein(Papeterie.colonne(8)) as VBoxContainer
	h.add_child(milieu)
	milieu.add_child(en_tete("couronne", "La chronique", "Écrite au jour le jour, par quelqu'un qui n'a rien d'autre à faire."))
	_pages = Papeterie.colonne(1)
	milieu.add_child(Papeterie.defile(_pages))
	_droite = Papeterie.colonne(8)
	_droite.custom_minimum_size.x = 372 if etroit() else 400
	h.add_child(_droite)


func entrer() -> void:
	_panneau = ""
	_marque = 0
	_sortir = false
	_fermer_la_grande()
	rafraichir()


func quitter() -> void:
	_fermer_la_grande()


func reculer() -> bool:
	if _grande:
		if not _grande.reculer():
			_fermer_la_grande()
		return true
	if _panneau == "" and _marque == 0:
		return false
	_aller("")
	return true


func rafraichir() -> void:
	_ecrire_le_portrait()
	_ecrire_la_chronique()
	_ecrire_a_droite()


func _aller(ou: String) -> void:
	_panneau = ou
	_marque = 0
	_sortir = false
	_ecrire_a_droite()


# --- À gauche : le roi du moment ------------------------------------------------------------------------------

func _ecrire_le_portrait() -> void:
	Papeterie.vider(_portrait)
	var s: Array = Chronique.surnom(histoire.etat_du_regne())
	var vue := Archives.vue(Parties.place, 0, _portrait.custom_minimum_size.x - 12.0)
	_portrait.add_child(vue)
	var n := Papeterie.texte("Règne %s" % Parties.ROMAINS[Parties.place] if Parties.place > 0 else "Un règne d'essai", 19, Papeterie.SEPIA, false)
	var titre := Papeterie.titre("René, dit %s" % s[0], 28)
	var raison := Papeterie.texte(Papeterie.phrase(String(s[1])) + ".", 19)
	for l in [n, titre, raison]:
		(l as Label).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_portrait.add_child(l)
	_portrait.add_child(Papeterie.plein(Control.new()))
	var tranquille: bool = histoire.survie.tranquille
	_portrait.add_child(_carton(ALLURES[tranquille][0], ALLURES[tranquille][1], ALLURES[tranquille][2], func() -> void:
		histoire.survie.changer_mode()
		Sons.jouer("bouton", -6.0)
		_ecrire_le_portrait()))
	var bas := Papeterie.texte("Touchez pour régner autrement", 16, Papeterie.SEPIA, false)
	bas.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_portrait.add_child(bas)


## Un dessin, un nom, une ligne dessous, le tout à toucher.
func _carton(dessin: String, nom: String, detail: String, action: Callable, choisi := false) -> Button:
	var b := Papeterie.carton(choisi)
	b.custom_minimum_size.y = 64.0
	b.pressed.connect(action)
	var h := Papeterie.rangee(11)
	Papeterie.remplir(b, h, 7.0)
	h.add_child(Apparence.vignette_objet(dessin, 48))
	var c := Papeterie.large(Papeterie.colonne(-3)) as VBoxContainer
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(c)
	c.add_child(Papeterie.court(Papeterie.titre(nom, 22, Apparence.ENCRE, false)))
	c.add_child(Papeterie.court(Papeterie.texte(detail, 17, Papeterie.SEPIA, false)))
	return b


# --- Au milieu : la chronique ------------------------------------------------------------------------------------

func _ecrire_la_chronique() -> void:
	Papeterie.vider(_pages)
	for p in Chronique.pages(histoire.etat_du_regne()):
		var h := Papeterie.rangee(10)
		h.custom_minimum_size.y = 45
		h.add_child(Apparence.vignette(p[0], 34) if Apparence.RANGS.has(p[0]) else Apparence.vignette_objet(p[0], 34))
		var c := Papeterie.large(Papeterie.colonne(-3)) as VBoxContainer
		c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		c.add_child(Papeterie.court(Papeterie.texte(p[1], 20, Apparence.ENCRE, false)))
		c.add_child(Papeterie.court(Papeterie.texte(p[3], 16, Papeterie.SEPIA, false)))
		h.add_child(c)
		var v := Papeterie.titre(p[2], 23, Apparence.BORDEAUX, false)
		v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(v)
		_pages.add_child(h)


# --- À droite : ce qu'on peut faire -----------------------------------------------------------------------------------

func _ecrire_a_droite() -> void:
	Papeterie.vider(_droite)
	match _panneau:
		"flaner":
			_flaner()
		"grimoire":
			_grimoire()
		_:
			_marque_pages()
			if _marque == 0:
				_droite.add_child(_carton("pigeonnier", "Le pigeonnier", _ou_sont_les_amis(), _ouvrir_le_pigeonnier))
				_droite.add_child(_carton("marche", "Marcher en vrai", _ou_en_sont_les_pas(), marcher, histoire.promenade.en_cours()))
			var g := _deux_colonnes([["Réglages", principal.options.ouvrir.bind("image"), "reglages"], ["Mode photo", _photographier, "photo"],
				["Flâner…", _aller.bind("flaner"), "fleche"], ["Grimoire…", _aller.bind("grimoire"), "grimoire"],
				["Écran-titre", principal.vers_l_accueil, "chateau"], ["Pour de bon ?" if _sortir else "Quitter", _quitter, "croix"]])
			_droite.add_child(Papeterie.plein(Control.new()))
			_droite.add_child(g)
			var l := Papeterie.texte("René, ça déraille !, version %s" % ProjectSettings.get_setting("application/config/version", "?"), 16, Papeterie.SEPIA, false)
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			_droite.add_child(l)


func _deux_colonnes(boutons: Array) -> GridContainer:
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 8)
	g.add_theme_constant_override("v_separation", 8)
	for q in boutons:
		var b := Papeterie.large(Papeterie.bouton(q[0], q[1], q[2], "Reponse")) as Button
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.add_theme_font_size_override("font_size", 20)
		g.add_child(b)
	return g


func _marque_pages() -> void:
	_droite.add_child(Papeterie.titre("Trois marque-pages", 26, Apparence.BORDEAUX, false))
	for m in range(1, Parties.MARQUES + 1):
		var f := Parties.fiche(Parties.place, m)
		if f.is_empty():
			_droite.add_child(_carton("marque_page", "Marque-page %s, libre" % Parties.ROMAINS[m], "Toucher pour marquer cet instant", _marquer.bind(m)))
			continue
		var b := _carton("marque_page", String(f["lieu"]) if String(f["lieu"]) != "" else "Quelque part", Papeterie.phrase(Parties.quand(float(f["date"]))), func() -> void:
			_marque = 0 if _marque == m else m
			_ecrire_a_droite(), _marque == m)
		_droite.add_child(b)
		# Son image, si elle existe, à la place du dessin.
		var im := Parties.vignette(Parties.place, m)
		if im:
			var t := b.get_child(0).get_child(0) as TextureRect
			t.texture = im
			t.custom_minimum_size = Vector2(92, 52)
		if _marque == m:
			var h := Papeterie.rangee(8)
			h.add_child(Papeterie.large(Papeterie.bouton("Y revenir", _revenir.bind(m))))
			h.add_child(Papeterie.large(Papeterie.bouton("Remplacer", _marquer.bind(m), "", "Reponse")))
			_droite.add_child(h)
			_droite.add_child(Papeterie.texte("Y revenir oublie tout ce qui s'est passé depuis.", 17, Papeterie.SEPIA))


func _marquer(m: int) -> void:
	if Parties.place == 0:
		return
	histoire.sauvegarder()
	Parties.marquer(Parties.place, m)
	Colombier.archives_changees()
	_marque = 0
	Sons.jouer("papier", -3.0, 1.2)
	menu.dire("Page marquée. On pourra dire que cela ne s'est jamais produit.")
	_ecrire_a_droite()


func _revenir(m: int) -> void:
	if Parties.revenir(Parties.place, m):
		Colombier.archives_changees()
		principal.reprendre(Parties.place)


func _photographier() -> void:
	menu.fermer()
	principal.photo.entrer()


## Une seconde pression confirme. La partie est enregistrée avant de sortir.
func _quitter() -> void:
	if not _sortir:
		_sortir = true
		_ecrire_a_droite()
		return
	histoire.sauvegarder()
	get_tree().quit()


# --- Sur un autre appareil ------------------------------------------------------------------------------------------

func _ou_sont_les_amis() -> String:
	var c: Node = Colombier.instance
	if c == null or c.carnet.amis.is_empty():
		return "Continuer sur un autre appareil"
	var la: Array = c.presents().map(func(l: RefCounted) -> String: return "Le %s est là" % c.nom(l.qui))
	return ". ".join(la) if not la.is_empty() else "Personne de réveillé, à part vous"


func _ouvrir_le_pigeonnier() -> void:
	_pigeonnier = PagePigeonnier.new()
	_pigeonnier.prendre.connect(principal.prendre_la_suite)
	_ouvrir_en_grand(_pigeonnier)


func _ou_en_sont_les_pas() -> String:
	if histoire.promenade.en_cours():
		return "En promenade, %s à pied" % Chronique.distance(histoire.promenade.metres)
	var n: int = histoire.tresors.coffres()
	return "Dehors, vos pas mènent le roi" if n == 0 else "Trésors rapportés : %d sur %d" % [n, histoire.tresors.chasses.size()]


## « Marcher en vrai » : la page des promenades et des chasses au trésor. La page des quêtes y mène aussi.
func marcher() -> void:
	_fermer_la_grande()
	_promenade = PagePromenade.new()
	_ouvrir_en_grand(_promenade)


func _ouvrir_en_grand(p: Control) -> void:
	_colonnes.visible = false
	_grande = p
	p.menu = menu
	p.principal = principal
	p.histoire = histoire
	Papeterie.remplir(self, p)
	p.batir()
	p.pied(_fermer_la_grande)
	p.bavarder.connect(func(qui: String, texte: String) -> void:
		if texte != "":
			Sons.dire(qui, texte)
		menu.dire(texte))
	p.entrer()
	Sons.jouer("papier", -4.0)


func _fermer_la_grande() -> void:
	if _grande:
		_grande.quitter()
		remove_child(_grande)
		_grande.queue_free()
		_grande = null
		_pigeonnier = null
		_promenade = null
		_colonnes.visible = true
		_ecrire_a_droite()


## De quoi visiter sans jouer.
func _flaner() -> void:
	_droite.add_child(Papeterie.titre("Flâner", 26, Apparence.BORDEAUX, false))
	_droite.add_child(Papeterie.texte("Pour voir du pays sans demander la permission au scénario.", 19))
	var joueur: Node3D = principal.get_node("Joueur")
	_droite.add_child(_carton("sablier", "L'heure et le temps", principal.nom_ambiance(), func() -> void:
		principal.ambiance_suivante()
		_ecrire_a_droite()))
	var suivant := _carton("gare", "Le lieu suivant", "En promenade, c'est vous qui choisissez" if joueur.meneur else "Le roi s'y retrouve d'un coup", func() -> void:
		menu.fermer()
		joueur.lieu_suivant())
	suivant.disabled = joueur.meneur != null
	_droite.add_child(suivant)
	_droite.add_child(_carton("oeil", "Reprendre le roi" if joueur.camera_libre else "La caméra libre", "Elle est restée en l'air" if joueur.camera_libre else "Voler comme Pixel, sans les miettes", func() -> void:
		menu.fermer()
		joueur.basculer_camera_libre()))
	var oui: bool = Qualite.option("noms")
	_droite.add_child(_carton("cible", "Noms et repères sur la ville", "Affichés" if oui else "Cachés", func() -> void:
		histoire.basculer_noms()
		_ecrire_a_droite()))
	_droite.add_child(Papeterie.plein(Control.new()))
	_droite.add_child(Papeterie.bouton("Retour", _aller.bind(""), "", "Reponse"))


## Tout le règne en un long texte : la seule valise qui survit au remplacement du jeu.
func _grimoire() -> void:
	_droite.add_child(Papeterie.titre("Le grimoire", 26, Apparence.BORDEAUX, false))
	var h := Papeterie.rangee(12)
	h.add_child(Apparence.vignette_objet("grimoire", 96))
	h.add_child(Papeterie.large(Papeterie.texte("Tout ce règne tient dans un long texte sans queue ni tête, comme beaucoup de traités.", 20)))
	_droite.add_child(h)
	_droite.add_child(Papeterie.texte("Copiez-le et gardez-le dans un message ou une note. Pour le rouvrir : écran-titre, Archives royales, « Coller un grimoire ».", 19))
	_droite.add_child(Papeterie.texte("À faire avant d'installer une nouvelle version sur un téléphone : l'installation efface les archives.", 19, Apparence.BORDEAUX))
	_droite.add_child(Papeterie.bouton("Copier ce règne", func() -> void:
		histoire.sauvegarder()
		DisplayServer.clipboard_set(Parties.en_texte(Parties.place))
		Sons.jouer("tampon", -6.0)
		menu.dire("Copié. Collez-le quelque part avant de l'oublier, comme on oublie les rois."), "grimoire"))
	_droite.add_child(Papeterie.plein(Control.new()))
	_droite.add_child(Papeterie.bouton("Retour", _aller.bind(""), "", "Reponse"))
