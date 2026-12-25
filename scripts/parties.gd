extends RefCounted
## Les règnes : six parties au plus. Chacune a son fichier, sa copie de secours, son image, et trois marque-pages où
## revenir. La partie unique d'avant la v40 devient le premier règne. Un règne peut aussi sortir du jeu en un long
## texte à copier (le « grimoire ») et y revenir : chaque nouvel APK installé par-dessus l'ancien vide les archives.
##
## Rien ici ne connaît l'histoire : histoire.gd dit ce qu'il faut garder, l'écran-titre et le menu du roi choisissent.
## La rubrique « pigeon » dit d'où vient cette copie (suites.gd) : c'est par elle que le pigeonnier (colombier.gd) sait
## laquelle de deux copies est la plus avancée.

const Suites := preload("res://scripts/suites.gd")
const Carnet := preload("res://scripts/carnet.gd")
const DOSSIER := "user://parties"
const ANCIENNE := "user://sauvegarde.json"
const SCHEMA := 1
const PLACES := 6
const MARQUES := 3
const IMAGE := Vector2i(480, 270)
const ROMAINS := ["", "I", "II", "III", "IV", "V", "VI"]
const MOIS := ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
## Ce qu'une partie venue d'ailleurs a le droit de contenir : tout ce qu'histoire.gd enregistre, et rien d'autre.
const RUBRIQUES := {"quetes": TYPE_DICTIONARY, "faits": TYPE_DICTIONARY, "drapeaux": TYPE_DICTIONARY, "objets": TYPE_DICTIONARY, "curiosites": TYPE_DICTIONARY,
	"survie": TYPE_DICTIONARY, "chronique": TYPE_DICTIONARY, "guide": TYPE_DICTIONARY, "gens": TYPE_DICTIONARY, "logis": TYPE_DICTIONARY, "squats": TYPE_DICTIONARY,
	"dessous": TYPE_DICTIONARY, "tresors": TYPE_DICTIONARY, "peche": TYPE_DICTIONARY, "chevaux": TYPE_DICTIONARY, "repliques": TYPE_DICTIONARY, "entendus": TYPE_DICTIONARY, "pigeon": TYPE_DICTIONARY,
	"fiche": TYPE_DICTIONARY, "position": TYPE_ARRAY, "lacet": TYPE_FLOAT, "reputation": TYPE_FLOAT}
const EN_TETE := "RENE1:"

static var place := 0          # le règne en cours, de 1 à 6 ; 0 tant qu'aucun n'est choisi
static var geste := false      # le joueur a-t-il touché à quelque chose depuis la dernière page ? (menu_roi.gd)


static func fichier(n: int, marque := 0, ou := DOSSIER) -> String:
	return "%s/regne_%d%s.json" % [ou, n, "" if marque == 0 else "_m%d" % marque]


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
	f["pigeon"] = Suites.propre(e.get("pigeon"))
	return f


## Les règnes entamés, du plus récent au plus ancien. « autre_suite » : la place du règne dont celui-ci est une autre suite
## (il s'est joué sur deux appareils à la fois), ou -1 si ce règne-là n'est plus ici.
static func lister() -> Array:
	var l := []
	var places := {}
	for n in range(1, PLACES + 1):
		var f := fiche(n)
		if not f.is_empty():
			l.append(f)
			places[f["pigeon"].get("id", "")] = n
	for f in l:
		f["autre_suite"] = int(places.get(f["pigeon"]["de"], -1)) if f["pigeon"].has("de") else 0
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
	ecrire(fichier(n), {"schema": SCHEMA, "survie": {"tranquille": tranquille}, "pigeon": Suites.neuve(Carnet.du_jeu().moi),
		"fiche": {"date": int(Time.get_unix_time_from_system()), "surnom": "le Fraîchement Réveillé", "lieu": "Au pied de sa statue", "tranquille": tranquille}})


static func effacer(n: int, marque := -1) -> void:
	if marque < 0:
		var p := Suites.propre(lire(fichier(n)).get("pigeon"))
		if not p.is_empty():
			Carnet.du_jeu().effacer(p["id"])      # un ami qui l'a encore ne le ramènera pas tout seul
	for m in range(0, MARQUES + 1):
		if marque < 0 or m == marque:
			effacer_fichier(fichier(n, m))


## `apres` : la partie dont cette copie prend la suite.
static func _copier(de: String, vers: String, apres := {}) -> bool:
	var e := lire(de)
	if e.is_empty():
		return false
	if not apres.is_empty():
		e["pigeon"] = suite(apres, true)
	if not ecrire(vers, e):
		return false
	var im := de.get_basename() + ".jpg"
	if FileAccess.file_exists(im):
		DirAccess.copy_absolute(im, vers.get_basename() + ".jpg")
	return true


## Pose un marque-page à l'endroit où en est ce règne.
static func marquer(n: int, marque: int) -> bool:
	if not _copier(fichier(n), fichier(n, marque)):
		return false
	var e := lire(fichier(n))
	e["pigeon"] = suite(e, true)
	return ecrire(fichier(n), e)


## Le règne reprend à ce marque-page. La partie quittée reste dans la copie de secours. Revenir en arrière est aussi une
## façon d'avancer : pour les autres appareils, c'est la page d'après.
static func revenir(n: int, marque: int) -> bool:
	return _copier(fichier(n, marque), fichier(n), lire(fichier(n)))


## Ce qu'il faut écrire dans la rubrique « pigeon » : la même suite, avec une page de plus si l'on y a joué.
static func suite(avant: Dictionary, joue: bool) -> Dictionary:
	var moi: String = Carnet.du_jeu().moi
	var p := Suites.propre(avant.get("pigeon"))
	if p.is_empty():
		return Suites.neuve(moi)
	return Suites.avancer(p, moi) if joue else p


## Ce que contient une partie, en seize lettres, sans le temps qui passe : ni les pas, ni la faim, ni les conseils déjà lus.
## Deux pages de même fond se valent ; si un appareil n'a fait que flâner, sa suite ne vaut pas d'être mise à part.
const POIDS := ["quetes", "faits", "objets", "curiosites", "reputation", "survie", "chronique", "logis", "squats", "dessous", "tresors"]
const PLUMES := {"survie": ["faim", "energie"], "chronique": ["duree", "metres", "a_cheval", "assis", "chutes"], "logis": ["repas"], "tresors": ["metres", "petits"]}


static func fond(e: Dictionary) -> String:
	var f := {}
	for r in POIDS:
		f[r] = e.get(r)
	f = JSON.parse_string(JSON.stringify(f))      # une copie, avec les nombres qu'aurait une partie relue
	for r in PLUMES:
		if f[r] is Dictionary:
			for q in PLUMES[r]:
				(f[r] as Dictionary).erase(q)
	var maisons: Variant = (f["squats"] as Dictionary).get("maisons") if f["squats"] is Dictionary else null
	if maisons is Dictionary:
		for id in (maisons as Dictionary).keys():             # passer devant une maison ne compte pas
			if maisons[id] is Dictionary:
				(maisons[id] as Dictionary).erase("vu")
				if (maisons[id] as Dictionary).values().all(func(v: Variant) -> bool: return not v):
					maisons.erase(id)
	return JSON.stringify(f, "", true).sha256_text().left(16)


## Le nom secret du règne rangé à cette place.
static func nom_secret(n: int) -> String:
	return String(Suites.propre(lire(fichier(n)).get("pigeon")).get("id", "")) if n > 0 else ""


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


## Ce que contient un grimoire ; rien si ce n'en est pas un.
static func dechiffrer(texte: String) -> Dictionary:
	var t := texte.strip_edges().replace("\n", "").replace("\r", "").replace(" ", "")
	if not t.begins_with(EN_TETE) or t.length() > 200000:
		return {}
	var octets := Marshalls.base64_to_raw(t.substr(EN_TETE.length()))
	if octets.is_empty():
		return {}
	var brut := octets.decompress_dynamic(1 << 20, FileAccess.COMPRESSION_DEFLATE)
	return filtrer(JSON.parse_string(brut.get_string_from_utf8()) if not brut.is_empty() else null)


## Une partie venue d'ailleurs : seules les rubriques connues passent. Vide si ce n'est pas une partie.
static func filtrer(lu: Variant) -> Dictionary:
	if not (lu is Dictionary) or not (lu.get("schema") is float) or int(lu["schema"]) != SCHEMA:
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
	# Le même règne est déjà ici ? Alors c'en est une copie, qui vivra sa propre vie.
	var p := Suites.propre(e.get("pigeon"))
	if p.is_empty() or range(1, PLACES + 1).any(func(k: int) -> bool: return nom_secret(k) == p["id"]):
		p = Suites.neuve(Carnet.du_jeu().moi)
	e["pigeon"] = p
	Carnet.du_jeu().rappeler(p["id"])
	return n if ecrire(fichier(n), e) else 0


# --- Les mots -------------------------------------------------------------------------------------

## « aujourd'hui, 4 h 05 », « hier, 22 h 14 », « 21 décembre, 9 h 30 ».
static func quand(date: float) -> String:
	var decalage := int(Time.get_time_zone_from_system()["bias"]) * 60
	var d := Time.get_datetime_dict_from_unix_time(int(date) + decalage)
	var jours := int((Time.get_unix_time_from_system() + decalage) / 86400.0) - int((date + decalage) / 86400.0)
	var jour: String = ["aujourd'hui", "hier"][jours] if jours in [0, 1] else "%s %s" % ["1er" if d["day"] == 1 else str(d["day"]), MOIS[d["month"] - 1]]
	return "%s, %d h %02d" % [jour, d["hour"], d["minute"]]
