extends RefCounted
## Les règnes : six parties au plus. Chacune a son fichier, sa copie de secours, son image, et trois marque-pages où
## revenir. La partie unique d'avant la v40 devient le premier règne. Un règne peut aussi sortir du jeu en un long
## texte à copier (le « grimoire ») et y revenir : chaque nouvel APK installé par-dessus l'ancien vide les archives.
##
## Rien ici ne connaît l'histoire : histoire.gd dit ce qu'il faut garder, l'écran-titre et le menu du roi choisissent.

const DOSSIER := "user://parties"
const ANCIENNE := "user://sauvegarde.json"
const SCHEMA := 1
const PLACES := 6
const MARQUES := 3
const IMAGE := Vector2i(480, 270)
const ROMAINS := ["", "I", "II", "III", "IV", "V", "VI"]
const MOIS := ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
## Ce qu'une partie venue d'un grimoire a le droit de contenir.
const RUBRIQUES := {"quetes": TYPE_DICTIONARY, "faits": TYPE_DICTIONARY, "drapeaux": TYPE_DICTIONARY, "objets": TYPE_DICTIONARY, "curiosites": TYPE_DICTIONARY,
	"survie": TYPE_DICTIONARY, "chronique": TYPE_DICTIONARY, "guide": TYPE_DICTIONARY, "fiche": TYPE_DICTIONARY, "position": TYPE_ARRAY, "lacet": TYPE_FLOAT, "reputation": TYPE_FLOAT}
const EN_TETE := "RENE1:"

static var place := 0          # le règne en cours, de 1 à 6 ; 0 tant qu'aucun n'est choisi


static func fichier(n: int, marque := 0) -> String:
	return "%s/regne_%d%s.json" % [DOSSIER, n, "" if marque == 0 else "_m%d" % marque]


static func image(n: int, marque := 0) -> String:
	return fichier(n, marque).get_basename() + ".jpg"


## Range l'ancienne partie unique, si elle est encore à sa place d'avant.
static func preparer() -> void:
	if DirAccess.dir_exists_absolute(DOSSIER):
		return
	DirAccess.make_dir_recursive_absolute(DOSSIER)
	if not lire(ANCIENNE).is_empty():
		ecrire(fichier(1), lire(ANCIENNE))


# --- Lire et écrire -------------------------------------------------------------------------------

## Une partie, ou rien si elle est abîmée ou d'un autre format : on ne garde jamais une partie à moitié lue.
static func lire(chemin: String) -> Dictionary:
	for c in [chemin, chemin + ".bak"]:
		if FileAccess.file_exists(c):
			var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(c))
			if lu is Dictionary and int(lu.get("schema", 0)) == SCHEMA:
				return lu
	return {}


## Écrit dans un fichier provisoire, puis échange : une coupure ne casse pas la partie.
static func ecrire(chemin: String, etat: Dictionary) -> bool:
	var f := FileAccess.open(chemin + ".tmp", FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(JSON.stringify(etat, "\t"))
	f.close()
	if FileAccess.file_exists(chemin):
		DirAccess.rename_absolute(chemin, chemin + ".bak")
	return DirAccess.rename_absolute(chemin + ".tmp", chemin) == OK


static func effacer_fichier(chemin: String) -> void:
	for c in [chemin, chemin + ".bak", chemin + ".tmp", chemin.get_basename() + ".jpg"]:
		if FileAccess.file_exists(c):
			DirAccess.remove_absolute(c)


# --- Les règnes -----------------------------------------------------------------------------------

## Ce qu'on sait d'un règne sans l'ouvrir : date, durée, lieu, quête, bourse, sceaux, surnom. Vide si la place est libre.
static func fiche(n: int, marque := 0) -> Dictionary:
	var e := lire(fichier(n, marque))
	if e.is_empty():
		return {}
	var f: Dictionary = (e["fiche"] as Dictionary).duplicate() if e.get("fiche") is Dictionary else {}
	f.merge({"date": FileAccess.get_modified_time(fichier(n, marque)), "duree": 0.0, "surnom": "le Revenant", "lieu": "", "quete": "", "objectif": "", "sceaux": 0,
		"argent": int((e.get("survie", {}) as Dictionary).get("argent", 0)), "tranquille": bool((e.get("survie", {}) as Dictionary).get("tranquille", false))})
	f["place"] = n
	f["marque"] = marque
	return f


## Les règnes entamés, du plus récent au plus ancien.
static func lister() -> Array:
	var l := []
	for n in range(1, PLACES + 1):
		var f := fiche(n)
		if not f.is_empty():
			l.append(f)
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["date"]) > float(b["date"]))
	return l


static func libre() -> int:
	for n in range(1, PLACES + 1):
		if lire(fichier(n)).is_empty():
			return n
	return 0


## Ouvre un règne à cette place ; `tranquille` : sans faim ni fatigue. Ce qui s'y trouvait est effacé.
static func nouveau(n: int, tranquille: bool) -> void:
	effacer(n)
	ecrire(fichier(n), {"schema": SCHEMA, "survie": {"tranquille": tranquille},
		"fiche": {"date": int(Time.get_unix_time_from_system()), "surnom": "le Fraîchement Réveillé", "lieu": "Au pied de sa statue", "tranquille": tranquille}})


static func effacer(n: int, marque := -1) -> void:
	for m in range(0, MARQUES + 1):
		if marque < 0 or m == marque:
			effacer_fichier(fichier(n, m))


static func _copier(de: String, vers: String) -> bool:
	var e := lire(de)
	if e.is_empty() or not ecrire(vers, e):
		return false
	var im := de.get_basename() + ".jpg"
	if FileAccess.file_exists(im):
		DirAccess.copy_absolute(im, vers.get_basename() + ".jpg")
	return true


## Pose un marque-page à l'endroit où en est ce règne.
static func marquer(n: int, marque: int) -> bool:
	return _copier(fichier(n), fichier(n, marque))


## Le règne reprend à ce marque-page. La partie quittée reste dans la copie de secours.
static func revenir(n: int, marque: int) -> bool:
	return _copier(fichier(n, marque), fichier(n))


# --- Les images -----------------------------------------------------------------------------------

## Le milieu d'une image de l'écran, aux mesures d'une vignette.
static func recadrer(ecran: Image) -> Image:
	var large := mini(ecran.get_width(), ecran.get_height() * IMAGE.x / IMAGE.y)
	var haut := mini(ecran.get_height(), ecran.get_width() * IMAGE.y / IMAGE.x)
	var im := ecran.get_region(Rect2i((ecran.get_width() - large) / 2, (ecran.get_height() - haut) / 2, large, haut))
	im.convert(Image.FORMAT_RGB8)
	im.resize(IMAGE.x, IMAGE.y, Image.INTERPOLATE_LANCZOS if large > IMAGE.x * 2 else Image.INTERPOLATE_BILINEAR)
	return im


static func ranger_image(im: Image, n: int, marque := 0) -> void:
	if im and n > 0:
		im.save_jpg(image(n, marque), 0.84)


static func vignette(n: int, marque := 0) -> Texture2D:
	if not FileAccess.file_exists(image(n, marque)):
		return null
	var im := Image.load_from_file(image(n, marque))
	return ImageTexture.create_from_image(im) if im else null


# --- Le grimoire ----------------------------------------------------------------------------------

## Tout un règne en un texte, à coller dans un message ou une note.
static func en_texte(n: int) -> String:
	var e := lire(fichier(n))
	if e.is_empty():
		return ""
	return EN_TETE + Marshalls.raw_to_base64(JSON.stringify(e).to_utf8_buffer().compress(FileAccess.COMPRESSION_DEFLATE))


## Ce que contient un grimoire ; rien si ce n'en est pas un. Seules les rubriques connues passent.
static func dechiffrer(texte: String) -> Dictionary:
	var t := texte.strip_edges().replace("\n", "").replace("\r", "").replace(" ", "")
	if not t.begins_with(EN_TETE) or t.length() > 200000:
		return {}
	var octets := Marshalls.base64_to_raw(t.substr(EN_TETE.length()))
	if octets.is_empty():
		return {}
	var brut := octets.decompress_dynamic(1 << 20, FileAccess.COMPRESSION_DEFLATE)
	var lu: Variant = JSON.parse_string(brut.get_string_from_utf8()) if not brut.is_empty() else null
	if not (lu is Dictionary) or int(lu.get("schema", 0)) != SCHEMA:
		return {}
	var e := {"schema": SCHEMA}
	for r in RUBRIQUES:
		if (lu as Dictionary).has(r) and typeof(lu[r]) == RUBRIQUES[r]:
			e[r] = lu[r]
	if (e.get("position", []) as Array).any(func(v: Variant) -> bool: return typeof(v) != TYPE_FLOAT):
		e.erase("position")
	return e


## Range un grimoire à une place libre ; rend cette place, ou 0 s'il est illisible ou s'il n'y a plus de place.
static func rapatrier(texte: String) -> int:
	var e := dechiffrer(texte)
	var n := libre()
	if e.is_empty() or n == 0:
		return 0
	effacer(n)
	return n if ecrire(fichier(n), e) else 0


# --- Les mots -------------------------------------------------------------------------------------

## « aujourd'hui, 4 h 05 », « hier, 22 h 14 », « 21 décembre, 9 h 30 ».
static func quand(date: float) -> String:
	var decalage := int(Time.get_time_zone_from_system()["bias"]) * 60
	var d := Time.get_datetime_dict_from_unix_time(int(date) + decalage)
	var jours := int((Time.get_unix_time_from_system() + decalage) / 86400.0) - int((date + decalage) / 86400.0)
	var jour: String = ["aujourd'hui", "hier"][jours] if jours in [0, 1] else "%s %s" % ["1er" if d["day"] == 1 else str(d["day"]), MOIS[d["month"] - 1]]
	return "%s, %d h %02d" % [jour, d["hour"], d["minute"]]
