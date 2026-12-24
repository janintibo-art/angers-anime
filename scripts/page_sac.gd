extends "res://scripts/page.gd"
## Le sac : à gauche le roi et ce qu'il porte, au milieu tout ce qu'il traîne, à droite la fiche de ce qu'on a choisi.

const Mannequin := preload("res://scripts/mannequin.gd")
const GardeRobe := preload("res://scripts/garde_robe.gd")
const Chronique := preload("res://scripts/chronique.gd")
## Les rayons : ce qu'on y lit, son dessin, les catégories qu'on y range.
const RAYONS := {
	"tout": ["Tout", "besace", []],
	"manger": ["À manger", "pain", ["manger"]],
	"habits": ["Habits", "casquette", ["habit"]],
	"utile": ["Utile", "epee", ["arme", "papier", "contrebande"]],
	"vendre": ["À vendre", "ecu", ["tresor", "trouvaille"]],
	"souvenirs": ["Souvenirs", "sceau_identite", ["souvenir"]],
}
const RANG := ["arme", "habit", "manger", "papier", "contrebande", "tresor", "trouvaille", "souvenir"]
const MAISONS := {"tete": "couronne", "yeux": "oeil", "visage": "parler", "cou": "lys", "taille": "bourse", "bras": "main"}
## Le geste qui va avec ce qu'il enfile.
const ESSAYAGE := {"lunettes": "regarder", "moustache": "regarder", "nez_rouge": "vertige", "bouee": "moulinets", "pancarte": "tendre", "echarpe": "regarder", "cabas": "hisser", "casquette_second": "barre",
	"manteau_paix": "tendre"}
const VIDE := ["Rien ici. Même la poussière est partie voir ailleurs.", "Le néant, mais bien rangé.", "Ce rayon a été pillé par la vie."]

var survie: CanvasLayer
var rayon := "tout"
var choisi := ""
var _roi: Mannequin
var _places := {}
var _nom: Label
var _raison: Label
var _onglets := {}
var _grille: GridContainer
var _rien: Label
var _fiche: VBoxContainer
var _etat := {}
var _pris_par := {}


func batir() -> void:
	survie = histoire.survie
	var tout := Papeterie.colonne(10)
	Papeterie.remplir(self, tout)
	var tete := en_tete("besace", "Le sac du roi", "Douze kilos de patrimoine, poussière comprise.")
	tout.add_child(tete)
	for q in [["pain", "faim", Color("f0b35c")], ["energie", "energie", Color("86c98a")], ["sac", "poids", Color("a8845a")]]:
		var c := Papeterie.colonne(-3)
		c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var h := Papeterie.rangee(6)
		h.add_child(Apparence.vignette(q[0], 30))
		var b := Apparence.barre(Vector2(84 if etroit() else 118, 18), q[2])
		h.add_child(b)
		c.add_child(h)
		_etat[q[1]] = [c, b]
		tete.add_child(c)
	var poids := Papeterie.texte("", 18, Papeterie.SEPIA, false)
	tete.add_child(poids)
	_etat["kilos"] = poids
	tete.add_child(Apparence.vignette("bourse", 34))
	var bourse := Papeterie.texte("", 26, Apparence.ENCRE, false)
	tete.add_child(bourse)
	_etat["bourse"] = bourse
	var corps := Papeterie.plein(Papeterie.rangee(16)) as HBoxContainer
	tout.add_child(corps)
	corps.add_child(_le_roi())
	corps.add_child(_les_rayons())
	var f := Papeterie.fiche(Vector2(18, 14))
	f.custom_minimum_size.x = 306 if etroit() else 330
	_fiche = Papeterie.colonne(8)
	f.add_child(_fiche)
	corps.add_child(f)


## Le roi, six places pour s'habiller autour de lui, et son surnom du moment.
func _le_roi() -> Control:
	var c := Papeterie.colonne(2)
	c.custom_minimum_size.x = 268
	var cadre := Papeterie.plein(Control.new())
	c.add_child(cadre)
	_roi = Mannequin.new()
	_roi.set_anchors_preset(Control.PRESET_FULL_RECT)
	cadre.add_child(_roi)
	var cote := 58.0
	var k := 0
	for place in GardeRobe.PLACES:
		var b := Papeterie.carton()
		b.custom_minimum_size = Vector2(cote, cote)
		b.tooltip_text = GardeRobe.PLACES[place]
		b.set_anchors_preset(Control.PRESET_TOP_LEFT if k < 3 else Control.PRESET_TOP_RIGHT)
		b.offset_left = 0.0 if k < 3 else -cote
		b.offset_right = b.offset_left + cote
		b.offset_top = 6.0 + (k % 3) * (cote + 12.0)
		b.offset_bottom = b.offset_top + cote
		b.pressed.connect(_toucher_la_place.bind(place))
		cadre.add_child(b)
		_places[place] = b
		k += 1
	_nom = Papeterie.titre("", 25)
	_nom.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	c.add_child(_nom)
	_raison = Papeterie.texte("", 17, Papeterie.SEPIA)
	_raison.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	c.add_child(_raison)
	return c


func _les_rayons() -> Control:
	var c := Papeterie.plein(Papeterie.colonne(8)) as VBoxContainer
	var h := Papeterie.rangee(6)
	c.add_child(h)
	for cle in RAYONS:
		var b := Papeterie.bouton(RAYONS[cle][0], montrer_le_rayon.bind(cle), "" if etroit() else RAYONS[cle][1], "Reponse")
		b.add_theme_font_size_override("font_size", 18)
		b.add_theme_constant_override("icon_max_width", 30)
		b.expand_icon = true          # six rayons sur une ligne : le dessin cède la place au mot
		b.add_theme_constant_override("h_separation", 5)
		Papeterie.large(b)
		h.add_child(b)
		_onglets[cle] = b
	var dedans := Papeterie.colonne(8)
	_grille = GridContainer.new()
	_grille.add_theme_constant_override("h_separation", 8)
	_grille.add_theme_constant_override("v_separation", 8)
	_grille.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dedans.add_child(_grille)
	_rien = Papeterie.texte("", 22, Papeterie.SEPIA)
	_rien.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	dedans.add_child(_rien)
	var d := Papeterie.defile(dedans)
	d.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER      # sinon la grille retient la largeur d'avant
	c.add_child(d)
	d.resized.connect(func() -> void: _grille.columns = maxi(int((d.size.x + 4.0) / 106.0), 3))
	return c


func entrer() -> void:
	_roi.deplier()
	_raison_du_jour()
	rafraichir()


func ranger() -> void:
	_roi.ranger()


func _raison_du_jour() -> void:
	var s: Array = Chronique.surnom(histoire.etat_du_regne())
	_nom.text = "René, dit %s" % s[0]
	_raison.text = Papeterie.phrase(String(s[1]))


func montrer_le_rayon(cle: String) -> void:
	rayon = cle
	rafraichir()


# --- Ce qu'il y a dedans ----------------------------------------------------------------------------------------

## Un article du sac, ou un souvenir de l'histoire, sous la même forme.
func _chose(id: String) -> Dictionary:
	if not survie.article(id).is_empty():
		var a: Dictionary = survie.article(id)
		return {"nom": Papeterie.phrase(a["nom"]), "texte": String(a.get("texte", "")), "sorte": String(a["categorie"]), "combien": int(survie.sac.get(id, 0))}
	var o := String((histoire.donnees["objets"] as Dictionary).get(id, ""))
	return {"nom": Papeterie.phrase(o.split(" : ")[0]), "texte": Papeterie.phrase(o.split(" : ", true, 1)[1]) if o.contains(" : ") else "", "sorte": "souvenir", "combien": 1}


func _contenu() -> Array:
	var l: Array = survie.sac.keys()
	for id in (histoire.donnees["objets"] as Dictionary):
		if histoire.objets.has(id):
			l.append(id)
	var sortes: Array = RAYONS[rayon][2]
	l = l.filter(func(id: String) -> bool: return sortes.is_empty() or _chose(id)["sorte"] in sortes)
	l.sort_custom(func(a: String, b: String) -> bool:
		var ra := RANG.find(_chose(a)["sorte"])
		var rb := RANG.find(_chose(b)["sorte"])
		return ra < rb if ra != rb else a.naturalnocasecmp_to(b) < 0)
	return l


func rafraichir() -> void:
	var vise := _choisi_au_clavier()
	(_etat["bourse"] as Label).text = survie.euros(survie.argent)
	(_etat["kilos"] as Label).text = ("%.1f / %d kg" % [survie.poids(), int(survie.poids_max())]).replace(".", ",")
	(_etat["poids"][1] as ProgressBar).value = 100.0 * survie.poids() / survie.poids_max()
	for q in ["faim", "energie"]:
		(_etat[q][0] as Control).visible = not survie.tranquille
		(_etat[q][1] as ProgressBar).value = survie.get(q)
	Apparence.teindre(_etat["faim"][1], survie.ROUGE if survie.faim < 20.0 else Color("f0b35c"))
	Apparence.teindre(_etat["energie"][1], survie.ROUGE if survie.energie < 20.0 else Color("86c98a"))
	for cle in _onglets:
		Papeterie.choisir(_onglets[cle], cle == rayon)
	_roi.habiller(survie.tenue.values())
	for place in _places:
		_habiller_la_place(place)
	Papeterie.vider(_grille)
	var l := _contenu()
	if not choisi in l:
		choisi = String(l[0]) if not l.is_empty() else ""
	for id in l:
		_grille.add_child(_case(id))
	_rien.visible = l.is_empty()
	if l.is_empty():
		_rien.text = "\n" + VIDE[RAYONS.keys().find(rayon) % VIDE.size()]
	_ecrire_la_fiche()
	if vise:
		viser_un_bouton()


func _choisi_au_clavier() -> bool:
	var f := get_viewport().gui_get_focus_owner()
	return f != null and _grille.is_ancestor_of(f)


## Une place d'habit : ce qui s'y porte, ou un dessin pâle de ce qui pourrait s'y mettre.
func _habiller_la_place(place: String) -> void:
	var b: Button = _places[place]
	Papeterie.vider(b)
	var porte := String(survie.tenue.get(place, ""))
	Papeterie.choisir(b, porte != "" and porte == choisi)
	var t := Apparence.vignette_objet(porte, 44) if porte != "" else Apparence.vignette(MAISONS[place], 30)
	if porte == "":
		t.modulate = Color(1, 1, 1, 0.28)
	Papeterie.remplir(b, t, 6.0)


func _case(id: String) -> Button:
	var c := _chose(id)
	var b := Papeterie.carton(id == choisi)
	b.custom_minimum_size = Vector2(98, 98)
	b.set_meta("id", id)
	b.pressed.connect(choisir.bind(id))
	Papeterie.remplir(b, Apparence.vignette_objet(id, 80), 8.0)
	if c["combien"] > 1:
		var n := Papeterie.texte("×%d" % c["combien"], 20, Apparence.BORDEAUX, false)
		n.add_theme_color_override("font_outline_color", Color("fdf6e3"))
		n.add_theme_constant_override("outline_size", 8)
		n.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 7)
		n.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		n.grow_vertical = Control.GROW_DIRECTION_BEGIN
		b.add_child(n)
	if survie.tenue.values().has(id) or survie.equipement.portee == id:
		var s := Apparence.vignette("coche", 28)
		s.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT, Control.PRESET_MODE_MINSIZE, 5)
		b.add_child(s)
	return b


func choisir(id: String) -> void:
	choisi = id
	rafraichir()
	# La première fois qu'il regarde une chose, le roi en pense quelque chose tout haut.
	if not (histoire.drapeaux as Dictionary).has("vu." + id):
		histoire.drapeaux["vu." + id] = true
		Sons.dire_annonce(_chose(id)["texte"])


# --- La fiche ---------------------------------------------------------------------------------------------------------

func _ecrire_la_fiche() -> void:
	Papeterie.vider(_fiche)
	if choisi == "":
		_fiche.add_child(Papeterie.titre("Rien du tout", 27))
		_fiche.add_child(Papeterie.texte("Le modèle le plus léger. On le trouve partout.", 20, Papeterie.SEPIA))
		return
	var c := _chose(choisi)
	var a: Dictionary = survie.article(choisi)
	var h := Papeterie.rangee(8)
	_fiche.add_child(h)
	h.add_child(Apparence.vignette_objet(choisi, 124))
	var nom := Papeterie.large(Papeterie.colonne(2)) as VBoxContainer
	nom.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(nom)
	nom.add_child(Papeterie.titre(c["nom"], 25))
	if a.has("poids") and float(a["poids"]) > 0.0:
		nom.add_child(Papeterie.texte(("%.2f kg pièce" % float(a["poids"])).replace(".", ",").replace("0 kg", " kg").replace(", kg", " kg"), 17, Papeterie.SEPIA))
	var dedans := Papeterie.colonne(8)
	_fiche.add_child(Papeterie.defile(dedans))
	if c["texte"] != "":
		dedans.add_child(Papeterie.texte(c["texte"], 20))
	for e in _effets(a):
		var r := Papeterie.rangee(8)
		r.add_child(Apparence.vignette(e[0], 26))
		r.add_child(Papeterie.large(Papeterie.texte(e[1], 19, Apparence.VERT)))
		dedans.add_child(r)
	if choisi in (histoire.donnees["sceaux"] as Array):
		dedans.add_child(Papeterie.texte("Un des cinq sceaux du retour. On ne le vend pas, on ne le mange pas.", 19, Apparence.VERT))
	for g in _gestes(a):
		var b := Papeterie.bouton(g[0], g[1], "", g[2])
		_fiche.add_child(b)


## Ce que cela apporte : [dessin, texte].
func _effets(a: Dictionary) -> Array:
	var l := []
	if a.has("faim"):
		if int(a["faim"]) > 0:
			l.append(["pain", "Nourrit : +%d" % int(a["faim"])])
		if int(a.get("energie", 0)) > 0:
			l.append(["energie", "Réveille : +%d" % int(a["energie"])])
	if a.has("parts"):
		var reste := int(a["parts"]) - int(survie.entames.get(choisi, 0))
		l.append(["coche", "Il en reste pour %d repas." % reste if reste > 1 else "Il en reste pour un repas. Un petit."])
	if a.has("gorgee"):
		l.append(["energie", "Une gorgée : +%d" % int(a["gorgee"])])
	if a.has("note"):
		l.append(["coche", String(a["note"])])
	if a.has("ami"):
		var chez: Dictionary = histoire.logis.textes()
		l.append(["coeur", "Un présent reçu %s." % chez[a["ami"]]["chez"] if chez.has(a["ami"]) else "Un présent de %s." % survie.marchand(a["ami"])])
	if survie.prix_revente(choisi) > 0:
		l.append(["bourse", "Se revend %s" % survie.euros(survie.prix_revente(choisi))])
	return l


## Ce qu'on peut en faire : [bouton, action, habit du bouton].
func _gestes(a: Dictionary) -> Array:
	var l := []
	var id := choisi
	match String(a.get("categorie", "")):
		"manger":
			l.append(["Boire" if id in ["eau", "cafe", "limonade"] else "Manger", _manger.bind(id), ""])
		"habit":
			if survie.tenue.get(a["place"]) == id:
				l.append(["Retirer", _oter.bind(String(a["place"])), ""])
			else:
				l.append(["Porter", _mettre.bind(id), ""])
		"arme":
			var portee: bool = survie.equipement.portee == id
			l.append(["Ranger" if portee else "À la ceinture", survie.porter.bind("" if portee else id), ""])
	if a.has("usage"):
		l.append([String(a["usage"]), survie.utiliser.bind(id), ""])
	if not survie.acheteurs(id).is_empty():
		l.append(["Où le vendre ?", _ou_le_vendre.bind(id), "Reponse"])
	if not a.is_empty() and String(a["categorie"]) != "contrebande" and not a.has("ami") and not a.has("garde"):       # on ne jette pas le présent d'un ami
		l.append(["Jeter", _jeter.bind(id), "Reponse"])
	return l


func _manger(id: String) -> void:
	survie.manger(id)
	_roi.geste("boire")


func _mettre(id: String) -> void:
	survie.mettre(id)
	Sons.jouer("feuillage", -8.0)
	_roi.tourner_vers(0.0)
	_roi.geste(ESSAYAGE.get(id, "regarder"))
	rafraichir()


func _oter(place: String) -> void:
	survie.oter(place)
	Sons.jouer("feuillage", -10.0, 0.85)
	rafraichir()


func _jeter(id: String) -> void:
	survie.jeter(id)
	Sons.jouer("fouille", -10.0)


func _ou_le_vendre(id: String) -> void:
	menu.montrer("carte")
	menu._pages["carte"].montrer_les_marchands(survie.acheteurs(id), "Qui achète : %s" % String(survie.article(id)["nom"]))


## Une place vide montre les habits ; une place prise, la fiche de ce qu'on y porte.
func _toucher_la_place(place: String) -> void:
	var porte := String(survie.tenue.get(place, ""))
	if porte != "":
		if not porte in _contenu():
			rayon = "habits"
		choisir(porte)
	else:
		montrer_le_rayon("habits")
