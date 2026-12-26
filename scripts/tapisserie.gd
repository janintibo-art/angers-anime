extends RefCounted
## La tapisserie des souvenirs, dans le livre du roi (page_quetes.gd) : une bande de lin par souvenir, dans l'ordre des années. Celles
## qu'il a retrouvées sont brodées et tamponnées ; les autres sont nues, avec l'endroit où l'aiguille attend. Une bande s'ouvre en
## grand : tout ce que le roi en a dit, ce qu'on en sait pour de bon, et d'où on le tient.

const Apparence := preload("res://scripts/apparence.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
const Broderie := preload("res://scripts/broderie.gd")
const BORD := Vector2(0.012, 0.030)


## Une bande à plat, avec ses franges. L'image ne se charge que lorsqu'on la voit, et se rend quand elle est loin : vingt-cinq
## tapisseries d'un coup, c'est beaucoup pour un téléphone.
class Bande extends TextureRect:
	static var _matiere: ShaderMaterial
	var id := ""             # rien : le lin nu
	var _montre := ""
	var _attend := false

	func _init(p_id: String, p_verite := "", en_grand := false) -> void:
		id = p_id
		if _matiere == null:
			_matiere = ShaderMaterial.new()
			_matiere.shader = Broderie.TOILE
			_matiere.set_shader_parameter("ondule", 0.0)
			_matiere.set_shader_parameter("marge", BORD)
			_matiere.set_shader_parameter("lin", Broderie.image("lin"))
		material = _matiere
		texture = Broderie.image("lin")
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		stretch_mode = TextureRect.STRETCH_SCALE
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		resized.connect(func() -> void: custom_minimum_size.y = roundf(size.x * (1.0 - 2.0 * BORD.x) / Broderie.FORME / (1.0 - 2.0 * BORD.y)))
		if p_verite != "":
			var c := Broderie.Cachet.new()
			c.verite = p_verite
			c.part = 1.0
			c.anchor_left = 0.79 if en_grand else 0.70
			c.anchor_right = 0.985
			c.anchor_top = 0.80 if en_grand else 0.73
			c.anchor_bottom = 0.955 if en_grand else 0.945
			add_child(c)

	func _process(_delta: float) -> void:
		if id == "":
			set_process(false)
			return
		var chemin := Broderie.DOSSIER % id
		var vue := get_viewport_rect().grow(300.0).intersects(get_global_rect())
		if _attend:
			if ResourceLoader.load_threaded_get_status(chemin) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				_attend = false
				_montre = id
				texture = ResourceLoader.load_threaded_get(chemin)
		elif vue and _montre == "":
			_attend = ResourceLoader.load_threaded_request(chemin) == OK
		elif not vue and _montre != "":
			_montre = ""
			texture = Broderie.image("lin")


## Une carte de l'album. `ou` : pour un souvenir encore à trouver, l'endroit et la distance.
static func carte(f: Dictionary, id: String, retrouve: bool, ou: String, action: Callable) -> Button:
	var b := Papeterie.large(Papeterie.carton()) as Button
	b.pressed.connect(action)
	var c := Papeterie.colonne(1)
	Papeterie.remplir(b, c, 9.0)
	var bande := Bande.new(id if retrouve else "", String(f["verite"]) if retrouve else "")
	if not retrouve:
		bande.modulate = Color(0.90, 0.88, 0.92, 0.80)
	c.add_child(bande)
	var h := Papeterie.rangee(8)
	c.add_child(h)
	var nom := Papeterie.court(Papeterie.titre(f["titre"] if retrouve else f["ou"], 19, Apparence.ENCRE if retrouve else Papeterie.SEPIA, false))
	h.add_child(Papeterie.large(nom))
	h.add_child(Papeterie.texte(str(int(f["an"])) if retrouve and int(f["an"]) < 2000 else ou, 17, Papeterie.SEPIA, false))
	c.resized.connect(func() -> void: b.custom_minimum_size.y = c.get_combined_minimum_size().y + 18.0)
	bande.minimum_size_changed.connect(func() -> void: b.custom_minimum_size.y = c.get_combined_minimum_size().y + 18.0)
	return b


## Le souvenir ouvert : la bande, le récit, et ce qu'on en sait.
static func ouvrir(dedans: VBoxContainer, f: Dictionary, id: String) -> void:
	dedans.add_child(Bande.new(id, f["verite"], true))
	for phrase: String in f["recit"]:
		dedans.add_child(Papeterie.texte("« %s »" % phrase, 20))
	dedans.add_child(Apparence.filet())
	dedans.add_child(Papeterie.titre("Ce qu'on en sait", 22))
	dedans.add_child(Papeterie.texte(f["note"], 19))
	dedans.add_child(Papeterie.texte("D'après : %s." % f["source"], 17, Papeterie.SEPIA))
