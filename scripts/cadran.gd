extends VBoxContainer
## Sous les jauges, le temps d'une promenade : ce qu'on cherche, si l'on chauffe, et ce que dit le ciel. Trois lignes et pas une
## de plus : le trottoir compte plus que l'écran.

const Apparence := preload("res://scripts/apparence.gd")
const Satellite := preload("res://scripts/satellite.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
## Du plus froid au plus chaud.
const TEINTES := [Color("6fa3d8"), Color("7fb9c4"), Color("a9c08a"), Color("e8c25a"), Color("ef9444"), Color("e2563f")]
const RYTHME := 0.2

var _dans := 0.0
var _dessin: TextureRect
var _quoi: Label
var _chaleur: HBoxContainer
var _barre: ProgressBar
var _mot: Label
var _ciel: Label


func _init() -> void:
	visible = false
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 2)
	var h := _rangee()
	_dessin = Apparence.vignette_objet("tresor", 34)
	h.add_child(_dessin)
	_quoi = _ecrire(h, 21)
	_chaleur = _rangee()
	_barre = Apparence.barre(Vector2(132, 18), TEINTES[0])
	_chaleur.add_child(_barre)
	_mot = _ecrire(_chaleur, 20)
	_ciel = _ecrire(self, 17)


func _rangee() -> HBoxContainer:
	var h := HBoxContainer.new()
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_theme_constant_override("separation", 9)
	add_child(h)
	return h


func _ecrire(dans: Control, taille: int) -> Label:
	var l := Label.new()
	Apparence.sur_l_image(l, taille)
	l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	dans.add_child(l)
	return l


func montrer(tresors: Node3D, oui: bool) -> void:
	visible = oui
	_dans -= get_process_delta_time()
	if not oui or _dans > 0.0:
		return
	_dans = RYTHME
	var p: Node = tresors.promenade
	var but: Dictionary = tresors.but()
	if tresors.chasse != "":
		_quoi.text = "Étape %d sur %d" % [tresors.rang(tresors.chasse) + 1, tresors.chasses[tresors.chasse]["etapes"].size()]
	else:
		var jour: Array = tresors.du_jour()
		_quoi.text = "Trésors du jour : %d sur %d" % [jour.size() - tresors.reste_du_jour().size(), jour.size()]
	_chaleur.visible = p.en_route() and not but.is_empty()
	if _chaleur.visible:
		var t: Array = tresors.temperature(tresors.loin_de(but))
		_barre.value = 100.0 * t[1]
		Apparence.teindre(_barre, TEINTES[clampi(int(t[1] * TEINTES.size()), 0, TEINTES.size() - 1)])
		_mot.text = "Creusez !" if tresors.action() != "" else t[0]
	_ciel.text = _dit_du_ciel(p)


## Où en est le téléphone, en quatre mots.
static func _dit_du_ciel(p: Node) -> String:
	if p.facon == "dehors":
		match p.satellite.etat:
			Satellite.DEMANDE:
				return "Le téléphone vous pose une question"
			Satellite.REFUSE:
				return "Position refusée : touchez « Où ? »"
			Satellite.COUPE:
				return "Localisation éteinte"
		if p.roule:
			return "On roule : le roi se repose"
		if p.hors > 0.0:
			return "Hors de la carte"
		if not p.parti:
			return "On cherche le ciel…"
		if p.precision > 60.0:
			return "Ciel flou, à %d m près" % roundi(p.precision)
	elif p.podometre.sourd:
		return "Ce téléphone ne sent pas les pas"
	return "%s à pied" % Chronique.distance(p.metres)
