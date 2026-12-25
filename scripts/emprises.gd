extends RefCounted
## Les emprises réservées : là où le jeu a bâti ce que la carte ne connaît pas, et où elle ne doit donc planter ni buisson
## ni arbre. Pour l'instant : le manège de la caserne et son écurie (donnees/chevaux.json).
## secteurs.gd lit ces contours une fois, puis s'en sert dans son fil à part pour chaque quartier du sud qui entre.

const CHEVAUX := "res://donnees/chevaux.json"
## De combien l'on déborde du contour : un buisson fait un bon mètre de large, et il ne doit pas traverser la lice.
const MARGE := 2.2


## Les contours (x, z), déjà élargis de la marge.
static func lire() -> Array[PackedVector2Array]:
	var contours: Array[PackedVector2Array] = []
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(CHEVAUX))
	if not (lu is Dictionary) or not (lu as Dictionary).has("lieu"):
		return contours
	var lieu: Dictionary = lu["lieu"]
	var manege := PackedVector2Array()
	for p in lieu["manege"]:
		manege.append(Vector2(p[0], p[1]))
	_ajouter(contours, manege)
	# L'écurie : un rectangle, long sur son axe X, profond sur son axe Z (ceux du modèle, tournés de son angle).
	var e: Dictionary = lieu["ecurie"]
	var milieu := Vector2(e["x"], e["z"])
	var angle := float(e["angle"])
	var en_long := Vector2(cos(angle), -sin(angle)) * float(e["long"]) * 0.5
	var en_travers := Vector2(sin(angle), cos(angle)) * float(e["profond"]) * 0.5
	_ajouter(contours, PackedVector2Array([milieu - en_long - en_travers, milieu + en_long - en_travers, milieu + en_long + en_travers, milieu - en_long + en_travers]))
	return contours


static func _ajouter(contours: Array[PackedVector2Array], contour: PackedVector2Array) -> void:
	# offset_polygon grossit un contour dans le sens direct, et creuserait l'autre.
	if Geometry2D.is_polygon_clockwise(contour):
		contour.reverse()
	for g in Geometry2D.offset_polygon(contour, MARGE):
		contours.append(g)


## Le rectangle qui contient un contour.
static func cadre(contour: PackedVector2Array) -> Rect2:
	var r := Rect2(contour[0], Vector2.ZERO)
	for p in contour:
		r = r.expand(p)
	return r


## Retire de la liste (des [x, z, …]) ce qui tombe dans un des contours. Rend la liste telle quelle si rien n'y tombe.
static func degager(liste: Array, contours: Array[PackedVector2Array]) -> Array:
	var garde := liste.filter(func(v: Variant) -> bool:
		var p := Vector2(v[0], v[1])
		for contour in contours:
			if Geometry2D.is_point_in_polygon(p, contour):
				return false
		return true)
	return garde if garde.size() != liste.size() else liste
