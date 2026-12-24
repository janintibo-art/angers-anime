extends Node3D
## L'écran-titre : le vrai roi, dans la vraie ville, au pied de sa statue. Il attend, il pose, il commente, et l'on choisit
## un règne (parties.gd). Ce qu'il dit vient de donnees/accueil.json : une saynète ne revient pas avant que toutes les
## autres aient été jouées, même d'un lancement à l'autre.

const Apparence := preload("res://scripts/apparence.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Perso := preload("res://scripts/personnage.gd")
const GardeRobe := preload("res://scripts/garde_robe.gd")
const Relief := preload("res://scripts/relief.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Sons := preload("res://scripts/sons.gd")
const Logo := preload("res://scripts/logo.gd")
const Parties := preload("res://scripts/parties.gd")
const Histoire := preload("res://scripts/histoire.gd")
const Archives := preload("res://scripts/archives.gd")
const Colombier := preload("res://scripts/colombier.gd")
const PagePigeonnier := preload("res://scripts/page_pigeonnier.gd")

const TEXTES := "res://donnees/accueil.json"
const VUES := "user://accueil.cfg"
## Le roi, l'œil de la caméra et ce qu'elle vise (y : la hauteur au-dessus du sol), devant la statue et le château.
const ROI := Vector3(-163.58, 0.0, 149.79)
const OEIL := Vector3(-160.62, 1.0, 151.99)
const VISE := Vector3(-173.08, 1.9, 147.95)
const CHAMP := 38.0

var principal: Node3D
var joueur: CharacterBody3D
var camera: Camera3D
var roi: Node3D
var pixel: Node3D
var _textes: Dictionary
var _couche: CanvasLayer
var _tout: Control               # le titre et les boutons ; se cache quand un panneau s'ouvre
var _logo: Logo
var _accroche: Label
var _boutons: VBoxContainer
var _panneau: PanelContainer
var _page: Control
var _bulle: PanelContainer
var _mots: Label
var _queue: Control
var _rideau: ColorRect
var _presence: HBoxContainer      # en haut à droite : les appareils amis qui sont là
var _livraison := -100.0          # la dernière fois que Pixel a annoncé un règne
var _qui_parle := ""
var _saynete := []
var _attente := 2.6
var _reste := 0.0
var _file := []
var _t := 0.0
var _accroches := []
var _tour := 0.0
var _parti := false
var _commentes := {}
var _abdique := -10.0
var _ou := Vector3.ZERO           # où se tenait le joueur, avant qu'on le range derrière le décor
var _heure := []                  # l'heure et le temps de la partie : ici, c'est toujours l'heure dorée


func preparer(p_principal: Node3D) -> void:
	principal = p_principal
	process_mode = Node.PROCESS_MODE_ALWAYS    # le roi bouge encore derrière les réglages
	joueur = principal.get_node("Joueur")
	_textes = JSON.parse_string(FileAccess.get_file_as_string(TEXTES))
	Parties.preparer()
	_ou = joueur.global_position
	joueur.global_position = _pose(ROI)
	joueur.process_mode = Node.PROCESS_MODE_DISABLED
	joueur.visible = false
	principal.montrer_interface(false)
	_heure = [principal.ambiance, principal.pluie]
	_eclairer(1, false)
	_scene()
	_ecran()
	_rafraichir()
	_ecouter_pixel()
	if not OS.has_feature("mobile"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	create_tween().tween_property(_rideau, "color:a", 0.0, 0.9)


## Un écran moins large qu'un téléphone montre moins à droite : la caméra se tourne un peu, pour garder le pigeon entier.
func _cadrer(souffle: Vector2) -> void:
	camera.look_at_from_position(_pose(OEIL) + camera.global_basis.x * souffle.x + Vector3.UP * souffle.y, _pose(VISE))
	var vue := get_viewport().get_visible_rect().size
	camera.rotate_y(-deg_to_rad(clampf((2.167 - vue.x / vue.y) * 10.0, 0.0, 8.0)))


func _eclairer(heure: int, pluie: bool) -> void:
	principal.ambiance = heure
	principal.pluie = pluie
	principal.appliquer_ambiance()


static func _pose(p: Vector3) -> Vector3:
	return Vector3(p.x, Relief.hauteur(p.x, p.z) + p.y, p.z)


# --- La scène -------------------------------------------------------------------------------------

func _scene() -> void:
	camera = Camera3D.new()
	camera.near = 0.1
	camera.far = 2500.0
	camera.fov = CHAMP
	add_child(camera)
	_cadrer(Vector2.ZERO)
	camera.current = true
	roi = Perso.creer("roi_rene")
	if roi:
		add_child(roi)
		roi.global_position = _pose(ROI)
		roi.rotation.y = atan2(ROI.x - OEIL.x, ROI.z - OEIL.z) + 0.10
		Perso.jouer(roi, "repos", 0.0)
	var oiseau := Perso.creer("pixel")
	if oiseau:
		pixel = Node3D.new()             # il sautille sur place (pigeon.gd) : c'est ce nœud-ci qu'on pose
		add_child(pixel)
		pixel.add_child(oiseau)
		oiseau.scale *= 1.7              # sa taille dans l'histoire
		var droite := camera.global_basis.x
		pixel.global_position = _pose(ROI + Vector3(droite.x, 0.0, droite.z) * 0.86)
		pixel.rotation.y = atan2(pixel.global_position.x - OEIL.x, pixel.global_position.z - OEIL.z) - 0.35
		Perso.nommer(oiseau, "Pixel")


## Le geste, puis la pose. Rien s'il n'existe pas.
func _geste(nom: String) -> void:
	var a := Perso.lecteur(roi) if roi else null
	if a and a.has_animation(nom):
		Perso.jouer(roi, nom, 0.25)
		if nom in Perso.UNE_FOIS:
			a.clear_queue()
			a.queue("repos")


# --- L'écran --------------------------------------------------------------------------------------

func _ecran() -> void:
	_couche = CanvasLayer.new()
	_couche.layer = 33
	add_child(_couche)
	_tout = Control.new()
	Papeterie.remplir(_couche_plein(), _tout)
	var m := Tactile.marges()
	# Un voile de soir à gauche : le titre se lit, le roi reste au soleil.
	var voile := TextureRect.new()
	var d := GradientTexture2D.new()
	d.gradient = Gradient.new()
	d.gradient.colors = [Color(0.07, 0.05, 0.13, 0.72), Color(0.07, 0.05, 0.13, 0.42), Color(0.07, 0.05, 0.13, 0.0)]
	d.gradient.offsets = [0.0, 0.32, 0.62]
	d.width = 128
	d.height = 2
	voile.texture = d
	voile.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	Papeterie.remplir(_tout, voile)
	_logo = Logo.new(112.0)
	_logo.bruyant = true
	_logo.position = Vector2(m.x + 26.0, 12.0)
	_tout.add_child(_logo)
	_accroche = Label.new()
	Apparence.sur_l_image(_accroche, 23, Apparence.OR_CLAIR)
	_accroche.position = Vector2(m.x + 44.0, 304.0)
	_tout.add_child(_accroche)
	_boutons = Papeterie.colonne(10)
	_boutons.anchor_top = 1.0
	_boutons.anchor_bottom = 1.0
	_boutons.offset_left = m.x + 40.0
	_boutons.offset_right = m.x + 40.0 + 590.0
	_boutons.offset_bottom = -26.0
	_boutons.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_tout.add_child(_boutons)
	var version := Label.new()
	Apparence.sur_l_image(version, 16)
	version.text = "Version %s" % ProjectSettings.get_setting("application/config/version", "")
	version.modulate.a = 0.7
	version.anchor_left = 1.0
	version.anchor_right = 1.0
	version.anchor_top = 1.0
	version.anchor_bottom = 1.0
	version.offset_right = -m.y - 16.0
	version.offset_bottom = -8.0
	version.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	version.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_tout.add_child(version)
	_presence = Papeterie.rangee(7)
	_presence.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_presence.offset_right = -m.y - 16.0
	_presence.offset_top = 12.0
	_presence.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_tout.add_child(_presence)
	_panneau = PanelContainer.new()
	_panneau.add_theme_stylebox_override("panel", Apparence.parchemin(Vector2(30, 24)))
	_panneau.anchor_bottom = 1.0
	_panneau.anchor_right = 0.655
	_panneau.offset_left = m.x + 16.0
	_panneau.offset_top = 14.0
	_panneau.offset_bottom = -14.0
	_panneau.visible = false
	_couche_plein().add_child(_panneau)
	# Ce qui se dit : une bulle près de celui qui parle.
	_queue = Control.new()
	_queue.draw.connect(_dessiner_la_queue)
	_queue.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bulle = PanelContainer.new()
	_bulle.add_theme_stylebox_override("panel", Apparence.bulle(Vector2(26, 16)))
	_bulle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mots = Papeterie.texte("", 23)
	_mots.custom_minimum_size.x = 330.0
	_bulle.add_child(_mots)
	_couche_plein().add_child(_bulle)
	_couche_plein().add_child(_queue)
	_bulle.visible = false
	_queue.visible = false
	_rideau = ColorRect.new()
	_rideau.color = Color("1d1830")
	_rideau.add_to_group("rideaux")
	_rideau.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rideau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_couche_plein().add_child(_rideau)


## La racine de l'écran : tout s'y accroche, dans l'ordre où cela se dessine.
func _couche_plein() -> Control:
	if _couche.get_child_count() == 0:
		var r := Control.new()
		r.set_anchors_preset(Control.PRESET_FULL_RECT)
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_couche.add_child(r)
	return _couche.get_child(0)


## Les boutons du titre. « Reprendre » montre où en est le dernier règne.
func _rafraichir() -> void:
	Papeterie.vider(_boutons)
	var l := Parties.lister()
	var haut := maxf(Papeterie.haut(), 54.0)
	if l.is_empty():
		var b := _bouton("nouveau", "Commencer le règne", _choisir_l_allure, "couronne", "")
		b.custom_minimum_size.y = 92
		b.add_theme_font_size_override("font_size", 30)
		b.add_theme_constant_override("icon_max_width", 68)
		_boutons.add_child(b)
	else:
		_boutons.add_child(_reprendre(l[0]))
		if roi:
			var habits: Variant = (Parties.lire(Parties.fichier(int(l[0]["place"]))).get("survie", {}) as Dictionary).get("tenue", {})
			GardeRobe.habiller(roi, (habits as Dictionary).values() if habits is Dictionary else [])
	var h := Papeterie.rangee(10)
	_boutons.add_child(h)
	if not l.is_empty():
		h.add_child(Papeterie.large(_bouton("nouveau", "Nouveau règne", _choisir_l_allure, "couronne")))
	h.add_child(Papeterie.large(_bouton("archives", "Archives", _ouvrir_les_archives, "sablier")))
	h.add_child(Papeterie.large(_bouton("pigeonnier", "Pigeonnier", _ouvrir_le_pigeonnier, "pigeonnier")))
	h = Papeterie.rangee(10)
	_boutons.add_child(h)
	for b in [["reglages", "Réglages", _regler.bind("")], ["credits", "Crédits", _regler.bind("credits")], ["abdiquer", "Abdiquer", _abdiquer]]:
		h.add_child(Papeterie.large(_bouton(b[0], b[1], b[2])))
	for b in _boutons.find_children("*", "Button", true, false):
		(b as Button).custom_minimum_size.y = maxf((b as Button).custom_minimum_size.y, haut)


func _bouton(cle: String, texte: String, action: Callable, dessin := "", sorte := "Reponse") -> Button:
	var b := Papeterie.bouton(texte, action, dessin, sorte)
	b.add_theme_font_size_override("font_size", 23)
	_ecouter(b, cle)
	return b


## Le roi a son mot à dire sur chaque bouton, la première fois qu'on s'en approche.
func _ecouter(b: Button, cle: String) -> void:
	b.mouse_entered.connect(_commenter.bind(cle))
	b.focus_entered.connect(_commenter.bind(cle))


func _reprendre(f: Dictionary) -> Button:
	var b := Papeterie.bouton("", _partir.bind(int(f["place"])))
	b.custom_minimum_size.y = 108
	_ecouter(b, "reprendre")
	var h := Papeterie.rangee(16)
	Papeterie.remplir(b, h, 11.0)
	h.add_child(Archives.vue(int(f["place"]), 0, 142.0))
	var c := Papeterie.large(Papeterie.colonne(-3)) as VBoxContainer
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(c)
	c.add_child(Papeterie.titre("Reprendre le règne", 31, Apparence.OR_CLAIR, false))
	c.add_child(Papeterie.texte(Archives.titre_de(f), 20, Apparence.CREME, false))
	var ou := Papeterie.texte(Papeterie.enfilade([String(f["lieu"]), Parties.quand(float(f["date"]))].filter(func(m: String) -> bool: return m != "")), 17, Color(Apparence.CREME, 0.78), false)
	ou.clip_text = true
	ou.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	c.add_child(ou)
	return b


# --- Les panneaux ----------------------------------------------------------------------------------

func _ouvrir(page: Control) -> void:
	_fermer()
	_page = page
	_panneau.add_child(page)
	_panneau.visible = true
	_tout.visible = false
	Sons.jouer("papier", -4.0)


func _fermer() -> void:
	if _page:
		_panneau.remove_child(_page)
		_page.queue_free()
		_page = null
	_panneau.visible = false
	_tout.visible = true


func _pied(c: VBoxContainer) -> void:
	var h := Papeterie.rangee(10)
	c.add_child(h)
	h.add_child(Papeterie.large(Control.new()))
	h.add_child(Papeterie.bouton("Retour", _refermer))


func _refermer() -> void:
	_fermer()
	_rafraichir()
	Sons.jouer("papier", -8.0, 0.85)


func _ouvrir_les_archives() -> void:
	_commenter("archives", true)
	var c := Papeterie.colonne(8)
	var a := Archives.new()
	a.principal = principal
	Papeterie.plein(a)
	c.add_child(a)
	_pied(c)
	_ouvrir(c)
	a.batir()
	a.entrer()
	a.choisi.connect(_partir)


# --- Le pigeonnier : les autres appareils ----------------------------------------------------------------

func _ouvrir_le_pigeonnier() -> void:
	var c := Papeterie.colonne(8)
	var p := PagePigeonnier.new()
	p.principal = principal
	Papeterie.plein(p)
	c.add_child(p)
	_ouvrir(c)
	p.batir()
	p.pied(_refermer)
	p.bavarder.connect(_repondre_a_pixel)
	p.entrer()
	_ecouter_pixel()
	var mot := PagePigeonnier.phrase("page")
	_repondre_a_pixel(mot[0], mot[1])


func _repondre_a_pixel(qui: String, texte: String) -> void:
	if _parti:
		return
	_saynete.clear()
	if texte == "":
		_se_taire()
	else:
		_dire(qui, texte, "")


func _ecouter_pixel() -> void:
	var c: Node = Colombier.instance
	if c and not c.arrivee.is_connected(_courrier):
		c.arrivee.connect(_courrier)
		c.change.connect(_ecrire_les_presents)
	_ecrire_les_presents()


## Un règne vient d'entrer aux archives : « Reprendre » le montre, et Pixel réclame sa miette. Une fois par livraison.
## Une page ouverte se débrouille seule.
func _courrier(quoi: Dictionary) -> void:
	if _parti or _page:
		return
	_rafraichir()
	if _t - _livraison > 25.0 or quoi["avis"] == "part":
		_livraison = _t
		var mot := PagePigeonnier.phrase({"part": "part", "version": "version"}.get(quoi["avis"], "arrivee"))
		_repondre_a_pixel(mot[0], mot[1])


func _ecrire_les_presents() -> void:
	Papeterie.vider(_presence)
	var c: Node = Colombier.instance
	if c == null:
		return
	for l in c.presents():
		var mot := Label.new()
		Apparence.sur_l_image(mot, 19)
		mot.text = "Le %s est là" % c.nom(l.qui)
		_presence.add_child(mot)
		_presence.add_child(Apparence.vignette_objet(PagePigeonnier.MACHINES.get(l.sorte, "inconnu"), 40))


## Un nouveau règne : à la dure, ou en pantoufles.
func _choisir_l_allure() -> void:
	if Parties.libre() == 0:
		_ouvrir_les_archives()
		(_page.get_child(0) as Archives).dire("Les six places sont prises. Effacez un règne pour en commencer un autre.")
		return
	_commenter("nouveau", true)
	var c := Papeterie.colonne(14)
	var h := Papeterie.rangee(12)
	c.add_child(h)
	h.add_child(Apparence.vignette_objet("couronne", 56))
	var mots := Papeterie.large(Papeterie.colonne(-4)) as VBoxContainer
	h.add_child(mots)
	mots.add_child(Papeterie.titre("Règne %s" % Parties.ROMAINS[Parties.libre()], 34))
	mots.add_child(Papeterie.texte("Comment Sa Majesté voyage-t-elle ? On peut changer d'avis en route, à la page « Règne ».", 20, Papeterie.SEPIA))
	for choix in [[false, "quignon", "À la dure", "Il faut manger, dormir et se débrouiller sans un sou. Un roi, mais avec un estomac."],
		[true, "pantoufles", "En pantoufles", "L'histoire, la ville et les bêtises, sans faim ni fatigue. Le guignolet reste servi."]]:
		var b := Papeterie.bouton("", _commencer.bind(choix[0]), "", "Reponse")
		Papeterie.plein(b)
		c.add_child(b)
		var l := Papeterie.rangee(20)
		Papeterie.remplir(b, l, 18.0)
		l.add_child(Apparence.vignette_objet(choix[1], 170))
		var t := Papeterie.large(Papeterie.colonne(4)) as VBoxContainer
		t.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		l.add_child(t)
		t.add_child(Papeterie.titre(choix[2], 40))
		t.add_child(Papeterie.texte(choix[3], 25))
	_pied(c)
	_ouvrir(c)


func _commencer(tranquille: bool) -> void:
	var n := Parties.libre()
	if n > 0:
		Parties.nouveau(n, tranquille)
		Colombier.archives_changees()
		_partir(n)


func _regler(page: String) -> void:
	_commenter("reglages" if page == "" else page, true)
	principal.options.ouvrir(page)


## Une première fois pour rire, une deuxième pour de bon.
func _abdiquer() -> void:
	if _t - _abdique < 6.0:
		get_tree().quit()
		return
	_abdique = _t
	_commenter("abdiquer", true)
	for b in _boutons.find_children("*", "Button", true, false):
		if (b as Button).text == "Abdiquer":
			(b as Button).text = "Pour de bon ?"


## Le bouton Retour d'Android.
func reculer() -> void:
	if _page:
		_refermer()
	else:
		_abdiquer()


# --- Lever de rideau --------------------------------------------------------------------------------

func _partir(place: int) -> void:
	if _parti:
		return
	_parti = true
	Sons.taire()
	Sons.jouer("trompette", -6.0)
	_bulle.visible = false
	_queue.visible = false
	_rideau.mouse_filter = Control.MOUSE_FILTER_STOP
	var tw := create_tween()
	tw.tween_property(_rideau, "color:a", 1.0, 0.45)
	await tw.finished
	await _attendre_pixel(place)
	_couche.move_child(_couche_plein(), 0)
	for n in [_tout, _panneau]:
		(n as Control).visible = false
	if roi:
		roi.queue_free()
	if pixel:
		pixel.queue_free()
	_eclairer(_heure[0], _heure[1])
	joueur.visible = true
	joueur.process_mode = Node.PROCESS_MODE_INHERIT
	joueur.global_position = _ou
	(joueur.get("camera") as Camera3D).current = true
	principal.montrer_interface(true)
	if not OS.has_feature("mobile"):
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	Parties.place = place
	Histoire.fichier = Parties.fichier(place)
	principal.regner()
	while principal.histoire and not principal.histoire.pret and not principal.has_node("Cinematique"):
		await get_tree().process_frame
	for i in 3:
		await get_tree().process_frame
	_rideau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tw = create_tween()
	tw.tween_property(_rideau, "color:a", 0.0, 0.6)
	tw.tween_callback(queue_free)


## Un appareil ami joue peut-être ce règne, ou l'a mené plus loin : on lui prend la main avant d'ouvrir. Sans ami, rien.
func _attendre_pixel(place: int) -> void:
	if Colombier.instance == null:
		return
	var mot := PagePigeonnier.patienter(_rideau)
	await Colombier.instance.prendre_la_main(Parties.nom_secret(place))
	mot.queue_free()


# --- Le roi s'occupe ---------------------------------------------------------------------------------

func _process(delta: float) -> void:
	_t += delta
	if _parti:
		return
	_cadrer(Vector2(sin(_t * 0.23) * 0.10, sin(_t * 0.31) * 0.035) if Qualite.option("effets") else Vector2.ZERO)
	_tour -= delta
	if _tour <= 0.0:
		_tour = 9.0
		if _accroches.is_empty():
			_accroches = (_textes["accroches"] as Array).duplicate()
			_accroches.shuffle()
		_accroche.text = _accroches.pop_back()
		_accroche.modulate.a = 0.0
		create_tween().tween_property(_accroche, "modulate:a", 1.0, 0.5)
	_tout.visible = _page == null and not principal.options.ouvert
	if principal.options.ouvert:
		_se_taire()
		return
	if _reste > 0.0:
		_reste -= delta
		_placer_la_bulle()
		if _reste <= 0.0 and not Sons.parle():
			_se_taire()
			_attente = 0.35 if not _saynete.is_empty() else randf_range(5.0, 9.0)
		return
	_attente -= delta
	if _attente > 0.0:
		return
	if _saynete.is_empty():
		if _page:
			_attente = 2.0       # on lit : il se tait
			return
		_saynete = _prochaine()
	var l: Array = _saynete.pop_front()
	_dire(l[0], l[1], l[2])


## La saynète suivante. Celles déjà vues sont notées, pour en jouer d'autres au prochain lancement.
func _prochaine() -> Array:
	var toutes: Array = _textes["saynetes"]
	var cfg := ConfigFile.new()
	cfg.load(VUES)
	var vues: Array = cfg.get_value("accueil", "vues", [])
	var neuves := range(toutes.size()).filter(func(i: int) -> bool: return not i in vues)
	if neuves.is_empty():
		vues = []
		neuves = range(toutes.size())
	var i: int = neuves.pick_random()
	vues.append(i)
	cfg.set_value("accueil", "vues", vues)
	cfg.save(VUES)
	return (toutes[i] as Array).duplicate()


func _commenter(cle: String, d_office := false) -> void:
	if _parti or _commentes.has(cle) or (_page and not d_office):
		return
	_commentes[cle] = true
	_saynete.clear()
	_dire("René", _textes["boutons"][cle], "")


func _dire(qui: String, texte: String, geste: String) -> void:
	_qui_parle = qui
	_mots.text = texte
	_bulle.visible = true
	_queue.visible = true
	_bulle.reset_size()
	_reste = 1.4 + texte.length() * 0.058
	Sons.dire(qui, texte)
	if geste != "":
		_geste(geste)
	_placer_la_bulle()


func _se_taire() -> void:
	_bulle.visible = false
	_queue.visible = false
	_reste = 0.0


func _bouche() -> Vector2:
	var n: Node3D = pixel if _qui_parle == "Pixel" and pixel else roi
	if n == null:
		return get_viewport().get_visible_rect().size * Vector2(0.7, 0.4)
	return camera.unproject_position(n.global_position + Vector3.UP * (0.52 if n == pixel else 1.66))


## La bulle se pose à gauche de celui qui parle, sans sortir de l'écran ; plus haute que large si le titre est tout près.
func _placer_la_bulle() -> void:
	var vue := get_viewport().get_visible_rect().size
	var etroit := vue.x < 1420.0 and _page == null
	var large := 250.0 if etroit else 330.0
	if _mots.custom_minimum_size.x != large:
		_mots.custom_minimum_size.x = large
		_bulle.reset_size()
	var b := _bouche()
	var t := _bulle.size
	var p := b + Vector2(-t.x - (60.0 if etroit else 90.0), -t.y * 0.5 - 46.0)
	if _page:
		# Le livre prend toute la gauche : la bulle passe à droite, sinon dessous, et au-dessus du pigeon.
		p = b + Vector2(66.0, -t.y * 0.5 - 20.0)
		if p.x + t.x > vue.x - 16.0:
			p = Vector2(vue.x - t.x - 16.0, b.y - t.y - 74.0 if b.y > vue.y * 0.5 else b.y + 64.0)
	_bulle.position = p.clamp(Vector2(20.0, 18.0), vue - t - Vector2(16.0, 18.0))
	_queue.queue_redraw()


func _dessiner_la_queue() -> void:
	var b := _bouche()
	var r := Rect2(_bulle.position, _bulle.size)
	# Elle part du bord de la bulle qui regarde la bouche.
	var d := Vector2(r.end.x - 6.0 if b.x > r.end.x else r.position.x + 6.0, clampf(b.y - 20.0, r.position.y + 30.0, r.end.y - 30.0))
	var dehors := Vector2.RIGHT if b.x > r.end.x else Vector2.LEFT
	if b.x > r.position.x and b.x < r.end.x:
		d = Vector2(clampf(b.x, r.position.x + 44.0, r.end.x - 44.0), r.end.y - 6.0 if b.y > r.end.y else r.position.y + 6.0)
		dehors = Vector2.DOWN if b.y > r.end.y else Vector2.UP
	var bout := d + (b - d).limit_length(74.0)
	var cote := dehors.orthogonal()
	_queue.draw_colored_polygon(PackedVector2Array([d - cote * 17.0, bout, d + cote * 17.0]), Apparence.ENCRE)
	_queue.draw_colored_polygon(PackedVector2Array([d - dehors * 5.0 - cote * 12.0, bout - (bout - d).normalized() * 7.0, d - dehors * 5.0 + cote * 12.0]), Color("fbf3de"))


func _input(e: InputEvent) -> void:
	if not _parti and not principal.options.ouvert and (e is InputEventKey or e is InputEventJoypadButton) and e.is_pressed() and get_viewport().gui_get_focus_owner() == null:
		var dans: Control = _page if _page else _boutons
		for b in dans.find_children("*", "BaseButton", true, false):
			if (b as Control).focus_mode == Control.FOCUS_ALL and (b as Control).is_visible_in_tree():
				(b as Control).grab_focus()
				if not e.is_action(&"ui_cancel"):
					get_viewport().set_input_as_handled()
				return


func _unhandled_input(e: InputEvent) -> void:
	if not _parti and e.is_action_pressed(&"ui_cancel") and not principal.options.ouvert:
		get_viewport().set_input_as_handled()
		reculer()
