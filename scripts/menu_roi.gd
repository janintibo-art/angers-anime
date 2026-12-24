extends CanvasLayer
## Le menu du roi : un grand livre à cinq signets, le sac, la carte, les quêtes, les gens et le règne (page_*.gd). Le jeu
## s'arrête pendant qu'on le lit, et des bêtes se promènent sur sa tranche (drolerie.gd).
##
## I : le sac. M : la carte. J : les quêtes. L : les gens. Échap (Start à la manette) : le règne. Tab (Select) : la dernière
## page lue.
## Sur un téléphone, les dessins en haut à droite. La touche qui a ouvert une page la referme.

const Apparence := preload("res://scripts/apparence.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Drolerie := preload("res://scripts/drolerie.gd")
const Page := preload("res://scripts/page.gd")
const Parties := preload("res://scripts/parties.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Casque := preload("res://scripts/casque.gd")
const Sons := preload("res://scripts/sons.gd")
const PAGES := {
	"sac": {"nom": "Sac", "dessin": "besace", "teinte": Color("8a4a2a"), "script": "res://scripts/page_sac.gd"},
	"carte": {"nom": "Carte", "dessin": "carte", "teinte": Color("3f6b3a"), "script": "res://scripts/page_carte.gd"},
	"quetes": {"nom": "Quêtes", "dessin": "quetes", "teinte": Color("33589e"), "script": "res://scripts/page_quetes.gd"},
	"gens": {"nom": "Gens", "dessin": "gens", "teinte": Color("6a4a86"), "script": "res://scripts/page_gens.gd"},
	"regne": {"nom": "Règne", "dessin": "trone", "teinte": Color("7d2533"), "script": "res://scripts/page_regne.gd"},
}
## La place des signets à gauche, et celle de la promenade au-dessus du livre.
const SIGNETS := 106.0
const MARGE := 46.0

var principal: Node3D
var histoire: Node3D
var ouvert := false
var page := "sac"
## Ce qui répond aux gestes : « Mangé. », « Le sac est trop lourd. »
var _mot: Label
var _pages := {}
var _signets := {}
var _livre: PanelContainer
var _etroit := false
var _dedans: Control
var _fond: TextureRect
var _caches: Array[CanvasLayer] = []
var _souris := Input.MOUSE_MODE_CAPTURED
var _dit: Tween


func preparer(p_principal: Node3D) -> void:
	principal = p_principal
	layer = 34
	visible = false
	process_mode = Node.PROCESS_MODE_ALWAYS


## Bâti au premier usage : la ville est déjà longue à charger.
func _batir() -> void:
	_fond = TextureRect.new()
	_fond.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fond.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_fond.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_fond.modulate = Color(0.42, 0.38, 0.50)
	add_child(_fond)
	var nuit := ColorRect.new()      # sans image (essais), un fond uni
	nuit.color = Color("1d1830")
	nuit.show_behind_parent = true
	Papeterie.remplir(_fond, nuit)
	_livre = PanelContainer.new()
	_livre.add_theme_stylebox_override("panel", Apparence.parchemin(Vector2(30, 24)))
	_livre.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_livre)
	var colonne := Papeterie.colonne(6)
	_livre.add_child(colonne)
	_dedans = Control.new()
	Papeterie.plein(_dedans)
	colonne.add_child(_dedans)
	_mot = Papeterie.texte("", 21, Apparence.VERT)
	_mot.visible = false
	colonne.add_child(_mot)
	var y := MARGE + 12.0
	for cle in PAGES:
		var s := Signet.new()
		s.nommer(PAGES[cle]["nom"], PAGES[cle]["dessin"], PAGES[cle]["teinte"])
		s.pressed.connect(montrer.bind(cle))
		s.position.y = y
		add_child(s)
		_signets[cle] = s
		y += s.size.y + 8.0
	var f := Signet.new()
	f.nommer("Fermer", "croix", Color("4a4150"))
	f.pressed.connect(fermer)
	add_child(f)
	_signets[""] = f
	var promenade := Drolerie.new()
	promenade.name = "Promenade"
	add_child(promenade)
	get_viewport().size_changed.connect(_placer)
	get_viewport().gui_focus_changed.connect(func(c: Control) -> void:
		if _livre.is_ancestor_of(c):
			_ou_etait = c.get_global_rect().get_center())
	_placer()


## Le livre laisse la place des signets, de la promenade, et du trou de la caméra.
func _placer() -> void:
	var m := Tactile.marges()
	var vue := get_viewport().get_visible_rect().size
	_livre.offset_left = m.x + SIGNETS
	_livre.offset_right = -m.y - 14.0
	_livre.offset_top = MARGE
	_livre.offset_bottom = -10.0
	for cle in _signets:
		(_signets[cle] as Signet).position.x = m.x + 8.0
	(_signets[""] as Signet).position.y = vue.y - 104.0
	var p := get_node("Promenade") as Control
	p.position = Vector2(m.x + SIGNETS + 20.0, 0.0)
	p.size = Vector2(vue.x - m.x - m.y - SIGNETS - 54.0, MARGE + 9.0)
	# Une fenêtre bien plus large ou plus étroite : les pages se refont à ses mesures.
	if _etroit != Page.est_etroit(vue):
		_etroit = not _etroit
		for cle in _pages:
			(_pages[cle] as Control).queue_free()
		_pages.clear()
		if ouvert:
			montrer(page)


# --- Ouvrir et fermer ------------------------------------------------------------------------------------

func _pret() -> bool:
	histoire = principal.histoire
	return histoire != null and histoire.pret and not histoire.survie.malaise and not principal.occupe()


## Ouvre le livre à cette page, ou à la dernière lue.
func ouvrir(ou := "") -> void:
	if ouvert:
		montrer(ou if ou != "" else page)
		return
	if not _pret():
		return
	ouvert = true
	histoire.sauvegarder()
	for n in principal.find_children("*", "CanvasLayer", true, false):
		if n != self and (n as CanvasLayer).visible:
			(n as CanvasLayer).visible = false
			_caches.append(n)
	get_tree().paused = true
	if _livre == null:
		_batir()
	if DisplayServer.get_name() != "headless":
		await _figer()
	if not ouvert:
		return
	visible = true
	if not OS.has_feature("mobile"):
		_souris = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	montrer(ou if ou != "" else page)
	if Qualite.option("effets"):
		_livre.position.y += 46.0
		_livre.modulate.a = 0.0
		var tw := create_tween().set_parallel()
		tw.tween_property(_livre, "position:y", _livre.position.y - 46.0, 0.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_property(_livre, "modulate:a", 1.0, 0.12)


## L'image du jeu, sans jauges ni boutons : elle reste derrière le livre, et devient celle du règne.
func _figer() -> void:
	Casque.poser(true)
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var im := get_viewport().get_texture().get_image()
	Casque.poser(false)
	_fond.visible = not Casque.en_ville()        # le livre flotte dans la rue : pas besoin d'en montrer l'image
	if im == null or im.is_empty():
		return
	if not histoire.promenade.prive():          # l'image du règne ne montre pas dans quelle rue se tient le joueur
		Parties.ranger_image(Parties.recadrer(im), Parties.place)
	im.resize(960, maxi(960 * im.get_height() / im.get_width(), 1), Image.INTERPOLATE_BILINEAR)
	_fond.texture = ImageTexture.create_from_image(im)
	get_viewport().disable_3d = true


func fermer() -> void:
	if not ouvert:
		return
	ouvert = false
	visible = false
	if _pages.has(page):
		_pages[page].quitter()
	for cle in _pages:
		_pages[cle].ranger()
	get_viewport().disable_3d = Casque.en_ville()
	get_tree().paused = false
	for n in _caches:
		if is_instance_valid(n):
			n.visible = true
	_caches.clear()
	if not OS.has_feature("mobile"):
		Input.mouse_mode = _souris
	Sons.taire()
	Sons.jouer("papier", -8.0, 0.85)
	histoire.sauvegarder()


func montrer(p: String) -> void:
	if _pages.has(page) and page != p:
		_pages[page].quitter()
	page = p
	_mot.visible = false
	for cle in _signets:
		(_signets[cle] as Signet).choisir(cle == p)
	for cle in _pages:
		(_pages[cle] as Control).visible = cle == p
	if not _pages.has(p):
		var neuve: Control = load(PAGES[p]["script"]).new()
		neuve.menu = self
		neuve.principal = principal
		neuve.histoire = histoire
		_pages[p] = neuve
		Papeterie.remplir(_dedans, neuve)
		neuve.batir()
	_pages[p].entrer()
	Sons.jouer("papier", -4.0)
	_ou_etait = Vector2.INF
	if _manette:
		_pages[p].viser_un_bouton()


func rafraichir() -> void:
	if ouvert:
		_pages[page].rafraichir()


## Une phrase au bas du livre, quelques secondes.
func dire(phrase: String) -> void:
	_mot.text = phrase
	_mot.visible = phrase != ""
	if _dit:
		_dit.kill()
	_dit = create_tween()
	_dit.tween_interval(6.0)
	_dit.tween_callback(func() -> void: _mot.visible = false)


# --- Les touches ---------------------------------------------------------------------------------------------

var _manette := false
var _ou_etait := Vector2.INF      # le dernier bouton choisi aux flèches ou à la manette


func _input(e: InputEvent) -> void:
	if e.is_pressed():
		Parties.geste = true          # ici plutôt que dans l'histoire, qui dort pendant qu'on lit
	if e is InputEventJoypadButton or (e is InputEventJoypadMotion and absf(e.axis_value) > 0.5):
		_manette = true
	elif e is InputEventMouse or e is InputEventScreenTouch:
		_manette = false
	# Le bouton choisi a disparu avec sa page, ou il n'y en avait pas : les flèches en retrouvent un.
	if ouvert and not principal.options.ouvert and e.is_pressed() and get_viewport().gui_get_focus_owner() == null \
			and [&"ui_up", &"ui_down", &"ui_left", &"ui_right"].any(func(a: StringName) -> bool: return e.is_action(a)):
		_pages[page].viser_un_bouton(_ou_etait)
		get_viewport().set_input_as_handled()


func _unhandled_input(e: InputEvent) -> void:
	if principal == null or principal.photo.actif or principal.options.ouvert or not e.is_pressed() or e.is_echo():
		return
	var voulue := ""
	if e.is_action(&"journal"):
		voulue = "quetes"
	elif e is InputEventKey:
		# M change de place entre AZERTY et QWERTY : pour elle, c'est la lettre qui compte.
		voulue = "carte" if e.keycode == KEY_M else {KEY_I: "sac", KEY_L: "gens", KEY_TAB: "derniere", KEY_ESCAPE: "sortir"}.get(e.physical_keycode, "")
	elif e is InputEventJoypadButton:
		voulue = {JOY_BUTTON_START: "sortir", JOY_BUTTON_BACK: "derniere"}.get(e.button_index, "")
		if ouvert:
			voulue = {JOY_BUTTON_B: "sortir", JOY_BUTTON_LEFT_SHOULDER: "avant", JOY_BUTTON_RIGHT_SHOULDER: "apres"}.get(e.button_index, voulue)
	if voulue == "":
		return
	if not ouvert:
		if voulue in ["avant", "apres"] or not _pret():
			return
		ouvrir({"derniere": "", "sortir": "regne"}.get(voulue, voulue))
	elif voulue in ["sortir", "derniere"] or voulue == page:
		if voulue != "sortir" or not _pages[page].reculer():
			fermer()
	elif voulue in ["avant", "apres"]:
		var cles := PAGES.keys()
		montrer(cles[posmod(cles.find(page) + (1 if voulue == "apres" else -1), cles.size())])
	else:
		montrer(voulue)
	get_viewport().set_input_as_handled()


## Le bouton Retour d'Android : referme d'abord ce que la page a ouvert, puis le livre.
func reculer() -> void:
	if not _pages[page].reculer():
		fermer()


## Un signet de tissu qui dépasse du livre : son dessin, son nom ; choisi, il sort davantage.
class Signet extends Button:
	const Dessins := preload("res://scripts/apparence.gd")
	var teinte := Color.WHITE
	var dessin: Texture2D
	var _mot := ""
	var _sorti := false

	func _init() -> void:
		size = Vector2(118, 100)
		for cas in ["normal", "hover", "pressed", "focus", "disabled"]:
			add_theme_stylebox_override(cas, StyleBoxEmpty.new())
		focus_mode = Control.FOCUS_NONE
		mouse_entered.connect(queue_redraw)
		mouse_exited.connect(queue_redraw)

	func nommer(mot: String, nom: String, p_teinte: Color) -> void:
		_mot = mot
		dessin = Dessins.objet(nom)
		teinte = p_teinte

	func choisir(oui: bool) -> void:
		_sorti = oui
		queue_redraw()

	func _draw() -> void:
		var x := 0.0 if _sorti else 14.0
		var c := teinte.lightened(0.12) if is_hovered() and not _sorti else teinte
		var bout := 104.0
		# Le ruban, fendu au bout, et son ombre.
		var forme := func(d: Vector2, g: float) -> PackedVector2Array:
			return PackedVector2Array([d + Vector2(bout, 2 - g), d + Vector2(x + 2 - g, 2 - g), d + Vector2(x + 15 - g, 50), d + Vector2(x + 2 - g, 98 + g), d + Vector2(bout, 98 + g)])
		draw_colored_polygon(forme.call(Vector2(3, 5), 0.0), Color(0.05, 0.03, 0.08, 0.35))
		draw_colored_polygon(forme.call(Vector2.ZERO, 2.0), Dessins.ENCRE)
		draw_colored_polygon(forme.call(Vector2.ZERO, 0.0), c)
		# Deux coutures d'or.
		for y in [8.0, 92.0]:
			var a := x + 12.0
			while a < bout - 4.0:
				draw_line(Vector2(a, y), Vector2(minf(a + 6.0, bout), y), Dessins.OR_CLAIR if _sorti else Color(Dessins.OR, 0.8), 1.6)
				a += 10.0
		var milieu := (x + 14.0 + bout) * 0.5
		var cote := 58.0 if _sorti else 52.0
		draw_circle(Vector2(milieu, 40), cote * 0.55, Color(0.98, 0.94, 0.82, 0.92 if _sorti else 0.78), true, -1.0, true)
		draw_texture_rect(dessin, Rect2(milieu - cote * 0.5, 40 - cote * 0.5, cote, cote), false)
		var police := Dessins.TITRE
		var large := police.get_string_size(_mot, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x
		var p := Vector2(milieu - large * 0.5, 86)
		draw_string_outline(police, p, _mot, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, 5, Color(Dessins.ENCRE, 0.85))
		draw_string(police, p, _mot, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Dessins.OR_CLAIR if _sorti else Dessins.CREME)
