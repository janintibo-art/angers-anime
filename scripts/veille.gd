extends CanvasLayer
## La veille : le règne qui se jouait ici continue sur un autre appareil. La ville s'arrête sur sa dernière image, le son se
## tait, et une feuille dit par où le roi est sorti. Les pages qu'il écrit là-bas arrivent toujours (colombier.gd) : on le
## rappelle ici quand on veut.

const Apparence := preload("res://scripts/apparence.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
const Archives := preload("res://scripts/archives.gd")
const Colombier := preload("res://scripts/colombier.gd")
const Parties := preload("res://scripts/parties.gd")
const Sons := preload("res://scripts/sons.gd")
const Casque := preload("res://scripts/casque.gd")
const PagePigeonnier := preload("res://scripts/page_pigeonnier.gd")
const SOURDINES := ["Musique", "Bruits"]       # la voix reste, le temps d'un adieu

var principal: Node3D
var _id := ""                  # le règne parti
var _qui := ""                 # l'appareil où il se joue
var _recue := 0.0              # quand la dernière page est arrivée
var _cadre: HBoxContainer
var _nouvelles: Label
var _rappel: Button
var _tour := 0.0
var _allure := 0               # les images par seconde d'avant


func preparer(p_principal: Node3D, qui: String) -> void:
	principal = p_principal
	_qui = qui
	_id = Parties.nom_secret(Parties.place)
	_recue = Time.get_unix_time_from_system()
	layer = 40
	process_mode = Node.PROCESS_MODE_ALWAYS
	for n in principal.find_children("*", "CanvasLayer", true, false):
		if n != self:
			(n as CanvasLayer).visible = false
	get_tree().paused = true
	for nom in SOURDINES:
		AudioServer.set_bus_mute(AudioServer.get_bus_index(nom), true)
	var adieu := PagePigeonnier.phrase("veille")
	Sons.dire(adieu[0], adieu[1])
	var nuit := ColorRect.new()
	nuit.color = Color("1d1830")
	nuit.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(nuit)
	var fond := TextureRect.new()
	fond.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	fond.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	fond.modulate = Color(0.42, 0.38, 0.50)
	fond.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(fond)
	visible = false
	if DisplayServer.get_name() != "headless":
		Casque.poser(true)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var im := get_viewport().get_texture().get_image()
		Casque.poser(false)
		if im and not im.is_empty():
			im.resize(960, maxi(960 * im.get_height() / im.get_width(), 1), Image.INTERPOLATE_BILINEAR)
			fond.texture = ImageTexture.create_from_image(im)
	visible = true
	get_viewport().disable_3d = true      # plus rien ne bouge dehors : la machine se repose
	_allure = Engine.max_fps
	if not Casque.actif():                # la tête, elle, bouge toujours
		Engine.max_fps = 20
	if not OS.has_feature("mobile"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_feuille()
	if Colombier.instance:
		Colombier.instance.arrivee.connect(_page_recue)


func _exit_tree() -> void:
	Engine.max_fps = _allure
	get_viewport().disable_3d = false
	Sons.regler_les_volumes()


func _feuille() -> void:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Apparence.parchemin(Vector2(38, 30)))
	p.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BOTH
	p.custom_minimum_size.x = 860
	add_child(p)
	var c := Papeterie.colonne(14)
	p.add_child(c)
	var h := Papeterie.rangee(22)
	c.add_child(h)
	h.add_child(Apparence.vignette_objet("voyageur", 150))
	var mots := Papeterie.large(Papeterie.colonne(4)) as VBoxContainer
	mots.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(mots)
	mots.add_child(Papeterie.titre("Sa Majesté est sortie", 40))
	mots.add_child(Papeterie.texte("Le règne %s se joue maintenant sur le %s. Ici, on garde le trône au chaud et l'on recopie chaque page." % [Parties.ROMAINS[Parties.place], _nom()], 22))
	_cadre = Papeterie.rangee(16)
	c.add_child(_cadre)
	_cadre.add_child(Archives.vue(Parties.place, 0, 200.0))
	_nouvelles = Papeterie.texte("", 20, Papeterie.SEPIA)
	_nouvelles.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_cadre.add_child(Papeterie.large(_nouvelles))
	var bas := Papeterie.rangee(12)
	c.add_child(bas)
	bas.add_child(Papeterie.large(Papeterie.bouton("Écran-titre", reculer, "chateau", "Reponse")))
	_rappel = Papeterie.bouton("Le rappeler ici", _rappeler, "couronne") as Button
	bas.add_child(Papeterie.large(_rappel, 1.4))
	_rappel.grab_focus()
	_ecrire()


func _nom() -> String:
	return Colombier.instance.nom(_qui) if Colombier.instance else "téléphone"


func _process(delta: float) -> void:
	_tour -= delta
	if _tour <= 0.0 and _nouvelles:
		_tour = 1.0
		_ecrire()


func _ecrire() -> void:
	var present: bool = Colombier.instance != null and Colombier.instance.fil_de(_qui) != null
	var n := int((Time.get_unix_time_from_system() - _recue) / 60.0)
	var quand := "à l'instant" if n < 1 else ("il y a une minute" if n == 1 else ("il y a %d minutes" % n if n < 60 else Parties.quand(_recue)))
	_nouvelles.text = "Dernière page reçue %s.%s" % [quand, "" if present else "\nLe %s ne répond plus : il dort, ou il a changé de Wi-Fi." % _nom()]


## Une page de plus : l'image du règne suit.
func _page_recue(quoi: Dictionary) -> void:
	if quoi["id"] != _id or not quoi["avis"] in ["neuf", "avance"] or _cadre == null:
		return
	_recue = Time.get_unix_time_from_system()
	var ancienne := _cadre.get_child(0)
	_cadre.remove_child(ancienne)
	ancienne.queue_free()
	_cadre.add_child(Archives.vue(quoi["place"], 0, 200.0))
	_cadre.move_child(_cadre.get_child(-1), 0)
	_ecrire()


func _rappeler() -> void:
	if _rappel.disabled:
		return
	_rappel.disabled = true
	_rappel.text = "Pixel s'envole…"
	var place := Parties.place
	if Colombier.instance:
		await Colombier.instance.prendre_la_main(_id)
		place = Colombier.instance.coffre.place_de(_id)
	if place > 0:
		principal.reprendre(place)
	else:
		reculer()


## « Écran-titre », ou le bouton Retour d'Android.
func reculer() -> void:
	principal.vers_l_accueil()
