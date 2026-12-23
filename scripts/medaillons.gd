extends RefCounted
## Les portraits ronds des gens d'Angers, et la silhouette de ceux que le roi n'a pas encore rencontrés. Une planche pour
## tous, chargée quand une page la demande et rendue à la mémoire quand le livre se referme. Les têtes sont celles des
## modèles du jeu, photographiées au studio ; leur place sur la toile vient de outils/gens/tisser_toile.py.

const Apparence := preload("res://scripts/apparence.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const PLANCHE := "res://interface/visages"
const OMBRES := "res://interface/ombres.png"
## Le cadre dit où l'on en est avec cette personne, de la brouille à l'amitié (degrés de cerveau.gd).
const CADRES := [Color("b8392e"), Color("8a6f86"), Color("94826c"), Color("5b86a8"), Color("4f8a55"), Color("e0a52e"), Color("f3bf3f")]
const INCONNU := Color("7d6f63")
const FOND := Color("b7a78a")
const OMBRE := Color("40324f")
## Le fil entre deux personnes : elles se boudent, elles se connaissent, elles s'aiment bien.
const FILS := [Color("b8392e"), Color("9c8a70"), Color("d49a26")]

static var _plan := {}
static var _visages: Texture2D
static var _ombres: Texture2D


static func plan() -> Dictionary:
	if _plan.is_empty():
		_plan = JSON.parse_string(FileAccess.get_file_as_string(PLANCHE + ".json"))
	return _plan


## Où chacun se tient sur la toile, de 0 à 1 en largeur et en hauteur.
static func places() -> Dictionary:
	return plan()["places"]


static func ranger() -> void:
	_visages = null
	_ombres = null


static func _case(id: String, cote: float) -> Rect2:
	var i: int = (plan()["noms"] as Array).find(id)
	var n := int(plan()["colonnes"])
	return Rect2(Vector2(i % n, i / n) * cote, Vector2.ONE * cote)


static func image(id: String) -> AtlasTexture:
	if _visages == null:
		_visages = load(PLANCHE + ".webp")
	var a := AtlasTexture.new()
	a.atlas = _visages
	a.region = _case(id, float(plan()["case"]))
	return a


static func fil(note: float) -> Color:
	return FILS[0] if note < 0.0 else (FILS[2] if note >= 5.0 else FILS[1])


## Le portrait, son cadre et son ombre portée ; pour un inconnu, sa silhouette. `voile` : de combien il s'efface.
static func dessiner(sur: CanvasItem, id: String, ou: Vector2, rayon: float, connu: bool, cadre: Color, voile := 0.0) -> void:
	var a := 1.0 - voile
	sur.draw_circle(ou + Vector2(1.5, 3.0), rayon + 1.5, Color(0.12, 0.07, 0.10, 0.26 * a), true, -1.0, true)
	if connu:
		if _visages == null:
			_visages = load(PLANCHE + ".webp")
		sur.draw_texture_rect_region(_visages, Rect2(ou - Vector2.ONE * rayon, Vector2.ONE * rayon * 2.0), _case(id, float(plan()["case"])), Color(1, 1, 1, a))
	else:
		if _ombres == null:
			_ombres = load(OMBRES)
		sur.draw_circle(ou, rayon - 0.5, Color(FOND, a), true, -1.0, true)
		sur.draw_texture_rect_region(_ombres, Rect2(ou - Vector2.ONE * rayon, Vector2.ONE * rayon * 2.0), _case(id, float(plan()["case_des_ombres"])), Color(OMBRE, 0.86 * a))
	var large := clampf(rayon * 0.10, 2.0, 5.0)
	sur.draw_arc(ou, rayon, 0.0, TAU, 40, Color(cadre, a), large, true)
	sur.draw_arc(ou, rayon + large * 0.5 + 0.6, 0.0, TAU, 40, Color(Apparence.ENCRE, 0.85 * a), 1.3, true)


static func cadre(c: Cerveau, connu: bool) -> Color:
	return CADRES[c.degre()] if connu else INCONNU


## Le même portrait, à poser dans une page.
class Rond extends Control:
	const Moi := preload("res://scripts/medaillons.gd")
	var id := ""
	var connu := true
	var teinte := Color.WHITE

	func _init(p_id: String, cote: float, p_connu: bool, p_teinte: Color) -> void:
		id = p_id
		connu = p_connu
		teinte = p_teinte
		custom_minimum_size = Vector2.ONE * cote
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		var cote := minf(size.x, size.y)
		Moi.dessiner(self, id, size * 0.5, cote * 0.5 - 4.0, connu, teinte)
