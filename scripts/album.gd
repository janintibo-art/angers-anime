extends RefCounted
## L'album du dessous : une photo de chacun de ses dix-neuf vrais lieux, pour le livre du roi (outils/dessous/photos.py les
## range sur deux planches : rectangles pour les pages, ronds pour la carte). Les regards, eux, se ressemblent trop.

const LIEUX := ["baudriere", "port", "caveau", "crypte", "abri", "casemate", "cairn", "puits", "hublot", "ronceray", "caves", "thermes", "mithra", "necropole", "tunnel", "halte", "recette", "chambre", "asaphe"]
const PHOTOS := "res://interface/dessous_photos.webp"
const RONDS := "res://interface/dessous_ronds.png"
const TAILLE := Vector2(320, 200)
const ROND := 128.0
const PAR_RANG := 5

static var _photos: Texture2D
static var _ronds: Texture2D


static func photo(nom: String) -> AtlasTexture:
	if _photos == null:
		_photos = load(PHOTOS)
	return _case(_photos, nom, TAILLE)


static func rond(nom: String) -> AtlasTexture:
	if _ronds == null:
		_ronds = load(RONDS)
	return _case(_ronds, nom, Vector2(ROND, ROND))


static func _case(planche: Texture2D, nom: String, taille: Vector2) -> AtlasTexture:
	var i := LIEUX.find(nom)
	var a := AtlasTexture.new()
	a.atlas = planche
	a.region = Rect2(Vector2(i % PAR_RANG, i / PAR_RANG) * taille, taille)
	a.filter_clip = true
	return a


## Livre refermé, les planches rendent leur mémoire.
static func ranger() -> void:
	_photos = null
	_ronds = null
