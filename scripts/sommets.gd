extends Node
## Les toits du royaume : dix sommets à gravir à la force des bras. Chacun donne un mot de René et un peu
## plus de souffle pour le suivant ; un couvreur paie le devis quand tout est fait. C'est aussi ici que René
## commente ses prises, ses chutes et ses bras qui fatiguent.
## Les places et les phrases sont dans donnees/histoire.json (rubriques « sommets » et « escalade »). Un
## sommet atteint est un fait de l'histoire (« sommets.La gare Saint-Laud ») : il se sauvegarde avec elle.

const Sons := preload("res://scripts/sons.gd")
const Relief := preload("res://scripts/relief.gd")
const Escalade := preload("res://scripts/escalade.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
## Souffle gagné à chaque sommet, sur les 100 du départ.
const PAR_SOMMET := 8.0
## Ce que coûte une chute : un peu d'énergie par mètre, jamais jusqu'au malaise.
const PAR_METRE := 0.9
const CHUTE_AU_PLUS := 20.0
## Au-dessus de cette hauteur (m), René parle de la chute autrement.
const TRES_HAUT := 16.0

var histoire: Node3D
var joueur: CharacterBody3D
var escalade: Escalade
var fiche := {}
var mots := {}
var _dans := 1.0
var _a_bras := false        # monté à la force des bras depuis qu'il a quitté la rue
var _file := []             # phrases à dire dès que l'écran est libre
var _silence := 0.0
var _devant := 0.0          # temps passé devant un mur à grimper


func preparer(p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	histoire = p_histoire
	joueur = p_joueur
	fiche = (histoire.donnees as Dictionary).get("sommets", {})
	mots = (histoire.donnees as Dictionary).get("escalade", {})
	escalade = joueur.get("escalade")
	if escalade == null:        # en réalité virtuelle, on ne grimpe pas
		set_process(false)
		return
	escalade.accroche.connect(_accroche)
	escalade.perche.connect(func(_haut: float) -> void: _a_bras = true)
	escalade.tombe.connect(_tombe)
	escalade.epuise.connect(func() -> void: _dire("epuise"))


func liste() -> Dictionary:
	return fiche.get("liste", {})


func atteint(nom: String) -> bool:
	return (histoire.faits as Dictionary).has("sommets." + nom)


func combien() -> int:
	return liste().keys().filter(atteint).size()


## Ce que le journal en dit. Rien tant que le roi cherche encore où il est (Q01) et n'a rien gravi.
func journal() -> String:
	var n := combien()
	if escalade == null or liste().is_empty() or n == 0 and String((histoire.quetes as Dictionary).get("Q01", "")) != "finie":
		return ""
	var t := "\n%s : %d sommet%s sur %d\n" % [String(fiche.get("titre", "")), n, "s" if n > 1 else "", liste().size()]
	var reste := PackedStringArray(liste().keys().filter(func(nom: String) -> bool: return not atteint(nom)))
	if reste.is_empty():
		return t
	return t + "    Reste à gravir : %s.\n    %s\n" % [", ".join(reste), String(fiche.get("indice", ""))]


func _process(delta: float) -> void:
	_silence -= delta
	_dans -= delta
	if _dans > 0.0 or histoire == null or not histoire.get("pret"):
		return
	_dans = 0.25
	escalade.capacite = 100.0 + PAR_SOMMET * combien()
	if not Relief.dehors(joueur.global_position) or histoire.a_bord != null:
		_a_bras = false
		_file.clear()
		return
	var ici := joueur.global_position
	var haut := ici.y - Relief.hauteur(ici.x, ici.z)
	if haut < 0.8 and joueur.is_on_floor() and not escalade.actif():
		_a_bras = false
	# Un sommet n'attend pas la fin de la phrase affichée : on n'y reste parfois qu'un instant.
	if _a_bras and (joueur.is_on_floor() or escalade.etat == Escalade.MUR) and not histoire.occupe() and not joueur.get("camera_libre"):
		for nom in liste():
			var s: Dictionary = liste()[nom]
			if ici.y >= float(s["haut"]) and Vector2(ici.x - float(s["ou"][0]), ici.z - float(s["ou"][1])).length() < float(s["rayon"]) and not atteint(nom):
				_gravir(nom)
				return
	if not _au_calme():
		return
	if not _file.is_empty():
		var f: Array = _file.pop_front()
		histoire.annoncer(f[0], f[1])
		return
	if _a_bras:
		if haut > 2.9 and joueur.is_on_floor():
			_premiere_fois("colonne" if _sur_une_colonne() else "toit")
	# Devant un mur, la première fois, le jeu dit que cela se grimpe.
	_devant = _devant + 0.25 if escalade.propose == "grimper" else 0.0
	if _devant > 0.8 and not (histoire.drapeaux as Dictionary).has("escalade.propose"):
		histoire.drapeaux["escalade.propose"] = true
		histoire.annoncer(_aide("propose"), 4.0)


## Personne ne parle, et l'écran est libre.
func _au_calme() -> bool:
	return not histoire.occupe() and not joueur.get("camera_libre") and not histoire.survie.malaise and histoire.bandeau.modulate.a < 0.05


func _gravir(nom: String) -> void:
	histoire.faits["sommets." + nom] = true
	escalade.capacite = 100.0 + PAR_SOMMET * combien()
	escalade.souffle = escalade.capacite
	Sons.jouer("jingle_objet", -5.0)
	histoire.annoncer("%s, sommet %d sur %d : un peu plus de souffle\n%s" % [nom, combien(), liste().size(), String(liste()[nom]["mot"])], 8.0)
	if combien() == liste().size() and not (histoire.drapeaux as Dictionary).has("sommets_finis"):
		histoire.drapeaux["sommets_finis"] = true
		histoire.survie.argent += int(fiche.get("prime", 0))
		_file.append([String(fiche.get("fin", "%s")) % histoire.survie.euros(int(fiche.get("prime", 0))), 9.0])
	histoire.call("_rafraichir")
	histoire.sauvegarder()


# --- Les commentaires du roi ---------------------------------------------------------------------

func _accroche() -> void:
	_a_bras = true
	if not (histoire.drapeaux as Dictionary).has("escalade.prise"):
		histoire.drapeaux["escalade.prise"] = true
		histoire.drapeaux["escalade.propose"] = true
		histoire.annoncer("%s\n%s" % [String(mots.get("prise", "")), _aide("aide")], 7.0)


func _tombe(haut: float) -> void:
	_a_bras = false
	if not histoire.survie.tranquille:
		var perte := clampf((haut - Escalade.HAUTE_CHUTE) * PAR_METRE + 2.0, 2.0, CHUTE_AU_PLUS)
		histoire.survie.energie = maxf(histoire.survie.energie - perte, minf(histoire.survie.energie, 5.0))
	_dire("chute_haute" if haut > TRES_HAUT else "chute")


## Une des phrases de cette sorte, à tour de rôle, sans couper la parole ni lasser.
func _dire(sorte: String) -> void:
	var l: Array = mots.get(sorte, [])
	if l.is_empty() or _silence > 0.0 or not _au_calme():
		return
	_silence = 12.0
	var rang := int((histoire.drapeaux as Dictionary).get("escalade." + sorte, 0))
	histoire.drapeaux["escalade." + sorte] = rang + 1
	histoire.annoncer(String(l[rang % l.size()]), 4.5)


func _premiere_fois(sorte: String) -> void:
	if (histoire.drapeaux as Dictionary).has("escalade." + sorte):
		return
	histoire.drapeaux["escalade." + sorte] = true
	histoire.annoncer(String(mots.get(sorte, "")), 5.5)


## Debout sur un lampadaire, un feu, un arbre : l'appui est plus étroit que le roi.
func _sur_une_colonne() -> bool:
	var ici := joueur.global_position
	var t := escalade.rayon(ici + Vector3(0, 0.4, 0), ici + Vector3(0, -0.6, 0))
	return not t.is_empty() and String((t["collider"] as Node).name) in ["MobilierCollision", "ArbresCollision"]


## La même aide, dite avec les mots du téléphone ou ceux du clavier.
func _aide(sorte: String) -> String:
	return String(mots.get(sorte + ("_doigt" if Tactile.actif() else "_clavier"), ""))
