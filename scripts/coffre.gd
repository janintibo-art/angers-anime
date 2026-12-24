extends RefCounted
## Le coffre : les règnes d'un appareil, vus du pigeonnier. Il dit ce qu'il contient, emballe un règne pour un ami, et range
## ce qui arrive. Il ne connaît ni le réseau (colombier.gd) ni l'écran.
##
## Sa règle : ne jamais effacer une page que personne d'autre n'a. Un règne n'est remplacé que par une copie qui contient
## toutes ses pages. Deux suites du même règne se gardent toutes les deux, la seconde à une place libre ; s'il n'y en a
## plus, rien ne bouge. Et le règne ouvert en ce moment, on n'y touche pas.

const Parties := preload("res://scripts/parties.gd")
const Suites := preload("res://scripts/suites.gd")
const Carnet := preload("res://scripts/carnet.gd")

## Ce qui accompagne une partie : son image, ses trois marque-pages et les leurs.
const PIECES := {"image": [0, ".jpg"], "m1": [1, ".json"], "i1": [1, ".jpg"], "m2": [2, ".json"], "i2": [2, ".jpg"], "m3": [3, ".json"], "i3": [3, ".jpg"]}
const POIDS_IMAGE := 400000
const POIDS_PARTIE := 2 << 20

var dossier := Parties.DOSSIER
var carnet: Carnet
var version := 0               # celle du jeu
var entrees := {}              # place -> {place, id, horloge, duree, date, version, surnom, lieu, pieces, fond}
var en_jeu := ""               # le règne ouvert en ce moment sur cet appareil


## Le numéro de ce jeu-ci : il ne lit pas un règne écrit par un jeu plus récent.
static func du_jeu() -> int:
	return int(str(ProjectSettings.get_setting("application/config/version", "0")))


func _init(p_carnet: Carnet, p_version: int, p_dossier := Parties.DOSSIER) -> void:
	carnet = p_carnet
	version = p_version
	dossier = p_dossier
	DirAccess.make_dir_recursive_absolute(dossier)
	relire()


func _chemin(n: int, piece := "") -> String:
	var quoi: Array = PIECES.get(piece, [0, ".json"])
	return Parties.fichier(n, quoi[0], dossier).get_basename() + String(quoi[1])


# --- Ce qu'il contient ----------------------------------------------------------------------------

func relire() -> void:
	entrees.clear()
	for n in range(1, Parties.PLACES + 1):
		relire_la_place(n)


## `etat` : la partie, si on l'a sous la main ; sinon on la relit.
func relire_la_place(n: int, etat := {}) -> void:
	entrees.erase(n)
	var e := etat if not etat.is_empty() else Parties.lire(_chemin(n))
	if e.is_empty():
		return
	var p := Suites.propre(e.get("pigeon"))
	if p.is_empty() or place_de(p["id"]) > 0:
		# Une partie d'avant la v46, ou un fichier recopié à la main : il lui faut un nom à elle.
		p = Suites.neuve(carnet.moi)
		e["pigeon"] = p
		Parties.ecrire(_chemin(n), e)
	var f: Dictionary = e["fiche"] if e.get("fiche") is Dictionary else {}
	entrees[n] = _entree(p, f)
	entrees[n]["place"] = n
	entrees[n]["fond"] = Parties.fond(e)
	entrees[n]["pieces"] = _empreintes(n)


static func _entree(p: Dictionary, f: Dictionary) -> Dictionary:
	var e := p.duplicate()
	for cle in ["duree", "date", "version"]:
		var v: Variant = f.get(cle, 0)
		e[cle] = int(v) if v is float or v is int or v is String else 0
	for cle in ["surnom", "lieu"]:
		e[cle] = str(f.get(cle, "")).left(80)
	return e


func _empreintes(n: int) -> Dictionary:
	var d := {}
	for p in PIECES:
		var e := _empreinte(n, p)
		if e != "":
			d[p] = e
	return d


func _empreinte(n: int, piece: String) -> String:
	return FileAccess.get_sha256(_chemin(n, piece)).left(16) if FileAccess.file_exists(_chemin(n, piece)) else ""


func place_de(id: String) -> int:
	for n in entrees:
		if entrees[n]["id"] == id:
			return n
	return 0


## La place demandée si elle est libre, sinon la première qui l'est ; 0 s'il n'y en a plus.
func place_libre(voulue := 0) -> int:
	var libres := range(1, Parties.PLACES + 1).filter(func(n: int) -> bool: return not entrees.has(n))
	return 0 if libres.is_empty() else (voulue if libres.has(voulue) else int(libres[0]))


# --- Emballer -------------------------------------------------------------------------------------

## Un règne prêt à partir : [l'étiquette, les octets]. `la_bas` : les pièces que l'ami a déjà, qu'on ne porte pas deux fois.
func emballer(n: int, la_bas := {}) -> Array:
	entrees[n]["pieces"] = _empreintes(n)
	var etiquette: Dictionary = (entrees[n] as Dictionary).duplicate()
	if not FileAccess.file_exists(_chemin(n)):
		Parties.ecrire(_chemin(n), Parties.lire(_chemin(n)))      # il ne restait que la copie de secours
	var octets := FileAccess.get_file_as_bytes(_chemin(n)).compress(FileAccess.COMPRESSION_DEFLATE)
	etiquette["partie"] = octets.size()
	var pieces := {}
	for p in PIECES:                       # toujours dans cet ordre : les octets se suivent sans rien pour les séparer
		var empreinte: String = entrees[n]["pieces"].get(p, "")
		if empreinte == "":
			continue
		pieces[p] = [empreinte, 0]
		if la_bas.get(p, "") != empreinte:
			var o := FileAccess.get_file_as_bytes(_chemin(n, p))
			if PIECES[p][1] == ".json":
				o = o.compress(FileAccess.COMPRESSION_DEFLATE)
			pieces[p][1] = o.size()
			octets.append_array(o)
	etiquette["pieces"] = pieces
	return [etiquette, octets]


# --- Ranger ---------------------------------------------------------------------------------------

## Ce qu'on ferait d'un règne qui a cette étiquette : « neuf », « avance », « pareil », « vieux », « ailleurs » (deux suites),
## ou la raison de ne pas y toucher : « joue » (ouvert ici), « version » (écrit par un jeu plus récent), « efface », « plein ».
func jauger(e: Dictionary, voulu := false) -> String:
	var n := place_de(e["id"])
	if n > 0:
		match Suites.comparer(entrees[n]["horloge"], e["horloge"]):
			Suites.PAREIL:
				return "pareil"
			Suites.DEVANT:
				return "vieux"
			Suites.AILLEURS:
				return "ailleurs"
	if int(e["version"]) > version:
		return "version"
	if n > 0:
		return "joue" if e["id"] == en_jeu else "avance"
	if carnet.effaces.has(e["id"]) and not voulu:
		return "efface"
	return "neuf" if place_libre() > 0 else "plein"


## Range un règne arrivé d'un ami, tout ou rien ; rend ce que dit jauger(), « incomplet » si l'ami nous croyait une pièce
## que nous n'avons pas, ou « abime ».
func ranger(etiquette: Dictionary, octets: PackedByteArray, voulu := false) -> String:
	var e := lire_etiquette(etiquette)
	if e.is_empty() or not _est_un_nombre(etiquette.get("partie")):
		return "abime"
	var avis := jauger(e, voulu)
	if not avis in ["neuf", "avance"]:
		return avis
	var n := place_de(e["id"])
	if n == 0:
		n = place_libre(int(e["place"]))
	# D'abord tout ouvrir, sans rien écrire.
	var debut := int(etiquette["partie"])
	var partie := _ouvrir_partie(octets.slice(0, debut))
	if partie.is_empty():
		return "abime"
	partie["pigeon"] = Suites.propre(e)
	var neuves := {}
	for p in PIECES:
		if not e["pieces"].has(p):
			continue
		var taille := int(etiquette["pieces"][p][1])
		if taille == 0:
			if _empreinte(n, p) != e["pieces"][p]:
				return "incomplet"
			continue
		var o := octets.slice(debut, debut + taille)
		debut += taille
		neuves[p] = _ouvrir_partie(o) if PIECES[p][1] == ".json" else (o if _est_une_image(o) else null)
		if not neuves[p]:
			return "abime"
	# Puis les images et les marque-pages, et la partie en dernier : une coupure au milieu laisse l'ancienne.
	for p in PIECES:
		if not e["pieces"].has(p):
			_jeter(_chemin(n, p))
	for p in neuves:
		if neuves[p] is Dictionary:
			Parties.ecrire(_chemin(n, p), neuves[p])
		else:
			var f := FileAccess.open(_chemin(n, p), FileAccess.WRITE)
			if f:
				f.store_buffer(neuves[p])
	if not Parties.ecrire(_chemin(n), partie):
		return "abime"
	carnet.rappeler(e["id"])
	relire_la_place(n)
	return avis


## L'étiquette d'un ami, vérifiée point par point ; vide si elle ne tient pas debout.
static func lire_etiquette(e: Dictionary) -> Dictionary:
	var p := Suites.propre(e)
	if p.is_empty() or not (e.get("pieces") is Dictionary):
		return {}
	var propre := _entree(p, e)
	propre["place"] = clampi(int(e["place"]) if _est_un_nombre(e.get("place")) else 0, 0, Parties.PLACES)
	propre["vide"] = e.get("vide") is bool and e["vide"]
	propre["pieces"] = {}
	for q in e["pieces"]:
		var v: Variant = e["pieces"][q]
		if v is Array:                     # dans un colis : l'empreinte et la taille ; dans une liste : l'empreinte
			if v.size() != 2 or not _est_un_nombre(v[1]) or v[1] < 0 or v[1] > POIDS_PARTIE:
				return {}
			v = v[0]
		if not PIECES.has(q) or not Suites.est_un_nom(v):
			return {}
		propre["pieces"][q] = v
	return propre


static func _est_un_nombre(v: Variant) -> bool:
	return v is float or v is int


static func _ouvrir_partie(octets: PackedByteArray) -> Dictionary:
	var brut := octets.decompress_dynamic(POIDS_PARTIE, FileAccess.COMPRESSION_DEFLATE) if octets.size() > 0 else PackedByteArray()
	return Parties.filtrer(JSON.parse_string(brut.get_string_from_utf8()) if not brut.is_empty() else null)


static func _est_une_image(o: PackedByteArray) -> bool:
	if o.size() < 100 or o.size() > POIDS_IMAGE or o[0] != 0xFF or o[1] != 0xD8:
		return false
	var im := Image.new()
	return im.load_jpg_from_buffer(o) == OK and im.get_width() <= 1024 and im.get_height() <= 1024


static func _jeter(chemin: String) -> void:
	for c in [chemin, chemin + ".bak"]:
		if FileAccess.file_exists(c):
			DirAccess.remove_absolute(c)


# --- Deux suites du même règne ----------------------------------------------------------------------

## Met la suite rangée à cette place à l'abri, dans un règne à part ; rend la place prise, ou 0 s'il n'y en a plus.
## Recommencer ne fait pas deux copies : le nom de la branche se déduit de ce qu'elle contient.
func mettre_a_part(n: int) -> int:
	var id := Suites.nom_de_branche(entrees[n])
	var la := place_de(id)
	if la > 0:
		return la
	la = place_libre()
	if la == 0:
		return 0
	for p in PIECES:
		_jeter(_chemin(la, p))
		if FileAccess.file_exists(_chemin(n, p)):
			DirAccess.copy_absolute(_chemin(n, p), _chemin(la, p))
	var e := Parties.lire(_chemin(n))
	e["pigeon"] = {"id": id, "horloge": entrees[n]["horloge"], "de": entrees[n]["id"]}
	if not Parties.ecrire(_chemin(la), e):
		return 0
	relire_la_place(la)
	return la


## Un ami a mis l'autre suite à l'abri : la nôtre peut maintenant la remplacer chez lui.
func absorber(id: String, horloge: Dictionary) -> void:
	var n := place_de(id)
	if n == 0:
		return
	var e := Parties.lire(_chemin(n))
	e["pigeon"] = Suites.propre(entrees[n])
	e["pigeon"]["horloge"] = Suites.fondre(entrees[n]["horloge"], horloge)
	Parties.ecrire(_chemin(n), e)
	relire_la_place(n)
