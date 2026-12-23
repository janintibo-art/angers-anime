extends Control
## Les drôleries des marges : des bêtes peintes qui se promènent sur le bord du livre, comme dans les vieux manuscrits.
## Elles avancent par petits sauts, comme du papier découpé. On peut les toucher : elles ont leur avis.

const Apparence := preload("res://scripts/apparence.gd")
const Sons := preload("res://scripts/sons.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
## Chacune : son allure (pixels par seconde, négative si elle regarde à gauche), sa façon de bouger, et ce qu'elle dit.
const BETES := {
	"escargot": [16.0, "rampe", ["J'attaque à l'aube. Laquelle, je verrai.", "Ne me poussez pas, je charge.", "Mon cheval, c'est moi."]],
	"lapin": [-52.0, "saute", ["Pouêt. C'était l'hymne.", "Je sonne l'alerte depuis 1456. Personne ne vient.", "On m'a promis une carotte par note."]],
	"silure": [-30.0, "nage", ["La Loire ? Fraîche. Le vin aussi.", "J'ai vu passer trois ponts et aucun péage.", "Quatre moustaches, et toujours pas de barbier."]],
	"gabare": [24.0, "nage", ["À tribord, le Moyen Âge. À bâbord, un parking.", "On coule ? Non, on visite.", "Tuffeau à livrer, signez là."]],
	"dragon": [0.0, "dort", ["Rrrr… revenez en 1457…", "Zzz… pas touche au trésor… zzz…", "Encore cinq siècles, maman…"]],
	"tram": [34.0, "rampe", ["Prochain arrêt : on verra.", "Le Tram Z est à l'heure. Laquelle, c'est autre chose.", "Tenez-vous bien, je n'ai pas de rails."]],
	"mouton": [-86.0, "roule", ["Je ne freine pas ! Je bêle !", "La laine, c'est contre les bosses.", "Béééé… prioritaire !"]],
	"pigeon": [46.0, "saute", ["Courrier pour le roi. J'ai mangé l'enveloppe.", "Je connais Pixel. Il me doit deux miettes.", "Rou-rou. En recommandé."]],
	"vache": [-12.0, "rampe", ["J'étais là avant les pages.", "On m'a dit : reste dans la marge. J'y broute.", "Le parchemin ? C'était ma cousine."]],
}

var _file := []                # les bêtes à venir, mélangées : chacune passe avant qu'une autre ne revienne
var _dites := {}
var _t := 0.0
var _dans := 0.6
var _bulle: PanelContainer
var _mots: Label


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bulle = PanelContainer.new()
	_bulle.add_theme_stylebox_override("panel", Apparence.bulle(Vector2(20, 9)))
	_bulle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bulle.visible = false
	_bulle.z_index = 5
	add_child(_bulle)
	_mots = Papeterie.texte("", 20, Apparence.ENCRE, false)
	_bulle.add_child(_mots)


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_t += delta
	_dans -= delta
	if _dans <= 0.0:
		_dans = randf_range(7.0, 13.0)
		if _betes().size() < 3:
			_entrer()
	for b in _betes():
		_avancer(b, delta)


func _betes() -> Array:
	return get_children().filter(func(n: Node) -> bool: return n is TextureButton and not n.is_queued_for_deletion())


func _entrer() -> void:
	if _file.is_empty():
		_file = BETES.keys()
		_file.shuffle()
	var nom: String = _file.pop_back()
	if nom == "dragon" and _betes().any(func(n: Node) -> bool: return n.name == "dragon"):
		return
	var cote := size.y + 12.0
	var b := TextureButton.new()
	b.name = nom
	b.texture_normal = Apparence.objet(nom, "droleries")
	b.ignore_texture_size = true
	b.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
	b.size = Vector2(cote, cote)
	b.pivot_offset = Vector2(cote * 0.5, cote * 0.92)
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(_toucher.bind(b))
	var allure: float = BETES[nom][0]
	b.set_meta("x", -cote if allure > 0.0 else (size.x if allure < 0.0 else size.x * randf_range(0.15, 0.8)))
	b.set_meta("depuis", _t)
	b.set_meta("saut", -10.0)
	if allure == 0.0:
		b.modulate.a = 0.0
		b.create_tween().tween_property(b, "modulate:a", 1.0, 0.8)
	add_child(b)
	_avancer(b, 0.0)


func _avancer(b: TextureButton, delta: float) -> void:
	var fiche: Array = BETES[String(b.name)]
	var age := _t - float(b.get_meta("depuis"))
	var x := float(b.get_meta("x"))
	var y := 0.0
	var penche := 0.0
	var forme := Vector2.ONE
	match fiche[1]:
		"saute":
			var pas := fmod(age * 1.5, 1.0)
			x += fiche[0] * delta * (1.9 if pas < 0.55 else 0.0)
			y = -sin(clampf(pas / 0.55, 0.0, 1.0) * PI) * 9.0
			penche = sin(clampf(pas / 0.55, 0.0, 1.0) * TAU) * -0.10 * signf(fiche[0])
		"rampe":
			x += fiche[0] * delta
			forme = Vector2(1.0 + sin(age * 4.0) * 0.03, 1.0 - sin(age * 4.0) * 0.03)
		"nage":
			x += fiche[0] * delta
			y = sin(age * 1.8) * 3.0
			penche = cos(age * 1.8) * 0.07
		"roule":
			x += fiche[0] * delta
			y = -absf(sin(age * 13.0)) * 1.6
			penche = sin(age * 5.0) * 0.04
		"dort":
			forme = Vector2(1.0 - sin(age * 1.7) * 0.015, 1.0 + sin(age * 1.7) * 0.04)
			if age > 26.0 and b.modulate.a >= 1.0:
				var tw := b.create_tween()
				tw.tween_property(b, "modulate:a", 0.0, 0.8)
				tw.tween_callback(b.queue_free)
	# Touchée, elle bondit.
	var saut := _t - float(b.get_meta("saut"))
	if saut < 0.5 and Qualite.option("effets"):
		y -= sin(saut / 0.5 * PI) * 22.0
		penche += sin(saut / 0.5 * TAU) * 0.2
	b.set_meta("x", x)
	b.position = Vector2(x, size.y - b.size.y * 0.93 + y)
	b.rotation = penche
	b.scale = forme
	if x < -b.size.x - 4.0 or x > size.x + 4.0:
		b.queue_free()


## Elle dit une de ses phrases ; la même ne revient que lorsque toutes ont servi.
func _toucher(b: TextureButton) -> void:
	var nom := String(b.name)
	b.set_meta("saut", _t)
	var reste: Array = _dites.get(nom, [])
	if reste.is_empty():
		reste = (BETES[nom][2] as Array).duplicate()
		reste.shuffle()
	_mots.text = reste.pop_back()
	_dites[nom] = reste
	Sons.jouer({"lapin": "trompette", "mouton": "mouton", "vache": "vache", "pigeon": "pigeon_1"}.get(nom, "papier"), -6.0)
	_bulle.visible = true
	_bulle.modulate.a = 1.0
	_bulle.reset_size()
	_bulle.position = Vector2(clampf(float(b.get_meta("x")) + b.size.x * 0.5 - _bulle.size.x * 0.5, 4.0, maxf(size.x - _bulle.size.x - 4.0, 4.0)), size.y + 4.0)
	var tw := create_tween()
	tw.tween_interval(2.6)
	tw.tween_property(_bulle, "modulate:a", 0.0, 0.4)
