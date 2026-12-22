extends Node
## Le tour du domaine : dix lieux à découvrir à pied, de La Roseraie à la Roche de Mûrs. René dit un mot
## dans chacun, le journal les compte, et un promeneur paie la visite quand tout est vu.
## Les répliques sont dans donnees/histoire.json (rubrique « domaine »), les places dans les repères de la
## carte. Un lieu vu est un fait de l'histoire (« domaine.La Roseraie ») : il se sauvegarde avec elle.

const Sons := preload("res://scripts/sons.gd")
const Relief := preload("res://scripts/relief.gd")
## À cette distance d'un lieu (mètres), on y est.
const PRES := 55.0
## Une colline est plus large, et ne se découvre que d'en haut (« hauteurs ») : d'en bas, René le fait remarquer.
const PRES_COLLINE := 140.0

var histoire: Node3D
var joueur: CharacterBody3D
var fiche := {}
var lieux := {}          # nom -> place
var _dans := 1.0
var _prevenu := false


func preparer(p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	histoire = p_histoire
	joueur = p_joueur
	fiche = (histoire.donnees as Dictionary).get("domaine", {})
	for r in ((histoire.principal.get("ville") as Node3D).get_meta("reperes", []) as Array):
		if (fiche.get("lieux", {}) as Dictionary).has(r[0]):
			lieux[r[0]] = Relief.au_sol(Vector3(r[1], 0, r[2]))


func vu(nom: String) -> bool:
	return (histoire.faits as Dictionary).has("domaine." + nom)


func combien() -> int:
	return lieux.keys().filter(vu).size()


## Ce que le journal en dit. Rien tant que le roi cherche encore où il est (Q01).
func journal() -> String:
	var n := combien()
	if lieux.is_empty() or n == 0 and String((histoire.quetes as Dictionary).get("Q01", "")) != "finie":
		return ""
	var t := "\n%s : %d lieu%s sur %d\n" % [String(fiche.get("titre", "")), n, "x" if n > 1 else "", lieux.size()]
	var reste := PackedStringArray(lieux.keys().filter(func(nom: String) -> bool: return not vu(nom)))
	if reste.is_empty():
		return t
	return t + "    Reste à voir : %s.\n    %s\n" % [", ".join(reste), String(fiche.get("indice", ""))]


func _process(delta: float) -> void:
	_dans -= delta
	if _dans > 0.0 or histoire == null or not histoire.get("pret"):
		return
	_dans = 0.5
	if not _au_calme():
		return
	var ici := joueur.global_position
	for nom in lieux:
		if vu(nom):
			continue
		var haut := float((fiche.get("hauteurs", {}) as Dictionary).get(nom, 0.0))
		if Vector2(lieux[nom].x - ici.x, lieux[nom].z - ici.z).length() > (PRES_COLLINE if haut > 0.0 else PRES):
			continue
		if haut == 0.0 or ici.y >= haut:
			_decouvrir(nom)
			return
		if not _prevenu:
			_prevenu = true
			histoire.annoncer(String(fiche.get("en_bas", "")), 6.0)
			return
	if combien() == lieux.size() and not lieux.is_empty() and not (histoire.drapeaux as Dictionary).has("domaine_vu"):
		histoire.drapeaux["domaine_vu"] = true
		histoire.survie.argent += int(fiche.get("prime", 0))
		Sons.jouer("pieces")
		histoire.annoncer(String(fiche.get("fin", "%s")) % histoire.survie.euros(int(fiche.get("prime", 0))), 9.0)
		histoire.sauvegarder()


## À pied, dehors, sans képis aux trousses, et personne n'est en train de parler.
func _au_calme() -> bool:
	return Relief.dehors(joueur.global_position) and histoire.a_bord == null and not histoire.occupe() and not joueur.get("camera_libre") \
			and not histoire.survie.malaise and not histoire.survie.guet.recherche() and histoire.bandeau.modulate.a < 0.05


func _decouvrir(nom: String) -> void:
	histoire.faits["domaine." + nom] = true
	Sons.jouer("jingle_objet", -6.0)
	histoire.annoncer("%s, %d sur %d\n%s" % [nom, combien(), lieux.size(), String(fiche["lieux"][nom])], 8.0)
	histoire.call("_rafraichir")
	histoire.sauvegarder()
