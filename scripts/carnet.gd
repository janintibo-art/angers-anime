extends RefCounted
## Le carnet du pigeonnier : le nom de cet appareil, ses amis avec la clé partagée, et les règnes effacés ici, qu'un ami ne
## doit pas ramener de lui-même. Il reste sur l'appareil : le perdre oblige seulement à refaire connaissance.

const Suites := preload("res://scripts/suites.gd")
const CHEMIN := "user://pigeonnier.json"
const EFFACES := 60

static var _le_notre: RefCounted

var moi := ""
var amis := {}             # nom de l'appareil -> {sorte, modele, cle, vu, adresse, port, socles}
var effaces := {}          # nom du règne -> quand
var _chemin := ""


func _init(chemin := CHEMIN) -> void:
	_chemin = chemin
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(chemin)) if FileAccess.file_exists(chemin) else null
	if lu is Dictionary and Suites.est_un_nom(lu.get("moi"), 6):
		moi = lu["moi"]
		amis = lu["amis"] if lu.get("amis") is Dictionary else {}
		effaces = lu["effaces"] if lu.get("effaces") is Dictionary else {}
	else:
		moi = Suites.nom_secret(6)
		ranger()


## Celui de cet appareil.
static func du_jeu() -> RefCounted:
	if _le_notre == null:
		_le_notre = new()
	return _le_notre


func ranger() -> void:
	var f := FileAccess.open(_chemin + ".tmp", FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify({"moi": moi, "amis": amis, "effaces": effaces}, "\t"))
		f.close()
		DirAccess.rename_absolute(_chemin + ".tmp", _chemin)


## Un nouvel ami. Un téléphone réinstallé a perdu son nom : il prend la place de celui qu'il était, s'il n'est pas là aussi.
func ajouter(id: String, ami: Dictionary, presents: Array) -> void:
	for autre in amis.keys():
		if autre != id and not presents.has(autre) and amis[autre]["sorte"] == ami["sorte"] and amis[autre]["modele"] == ami["modele"]:
			amis.erase(autre)
	amis[id] = ami
	ranger()


func oublier(id: String) -> void:
	amis.erase(id)
	ranger()


## Le dernier fond (parties.gd) que cet ami et nous avons eu en commun, pour ce règne.
func socle(ami: String, regne: String) -> String:
	var l: Variant = amis[ami].get("socles") if amis.has(ami) else null
	return str(l.get(regne, "")) if l is Dictionary else ""


func poser_le_socle(ami: String, regne: String, fond: String) -> void:
	if not amis.has(ami) or socle(ami, regne) == fond:
		return
	var l: Dictionary = amis[ami]["socles"] if amis[ami].get("socles") is Dictionary else {}
	l.erase(regne)
	l[regne] = fond
	while l.size() > EFFACES:
		l.erase(l.keys()[0])
	amis[ami]["socles"] = l
	ranger()


func cle(id: String) -> PackedByteArray:
	return Marshalls.base64_to_raw(String(amis[id].get("cle", ""))) if amis.has(id) else PackedByteArray()


func effacer(regne: String) -> void:
	effaces[regne] = int(Time.get_unix_time_from_system())
	while effaces.size() > EFFACES:
		effaces.erase(effaces.keys()[0])
	ranger()


## Ce règne a le droit de revenir.
func rappeler(regne: String) -> void:
	if effaces.erase(regne):
		ranger()
