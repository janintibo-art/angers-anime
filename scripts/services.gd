extends Node
## Ce que chaque ami fait pour le roi une fois qu'il est chez lui : la cave de Raymonde, la barre d'Hector, le courrier de
## Lucien, l'aiguille des sœurs Doublure, la machine à écrire de Violette, les neuf cents pages d'Achille, les disques de
## Barnabé, le dé de Dédé. Et les petits jeux des soirées, qui servent aussi à cela.

const Repliques := preload("res://scripts/repliques.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const Sons := preload("res://scripts/sons.gd")
const Maestro := preload("res://scripts/maestro.gd")
const Ardoise := preload("res://scripts/ardoise.gd")
const JeuBarre := preload("res://scripts/jeu_barre.gd")
const JeuRythme := preload("res://scripts/jeu_rythme.gd")
const JeuDe := preload("res://scripts/jeu_de.gd")
const JeuPigeons := preload("res://scripts/jeu_pigeons.gd")

## Maison -> ce qu'on y fait -> [le verbe, ce qu'il vise] : « E : dormir dans la couchette ».
const MEUBLES := {
	"raymonde": {"manger": ["s'asseoir", "à la grande table"], "dormir": ["dormir", "dans le lit de la grand-mère"], "coffre": ["ouvrir", "le coffre"], "service": ["soulever", "la trappe de la cave"]},
	"hector": {"manger": ["s'asseoir", "au carré"], "dormir": ["dormir", "dans le hamac"], "coffre": ["ouvrir", "la malle"], "service": ["prendre", "la barre"]},
	"lucien": {"manger": ["s'asseoir", "à la petite table"], "dormir": ["dormir", "sous les toits"], "coffre": ["ouvrir", "la malle des postes"], "service": ["confier un message", "à un pigeon"]},
	"doublure": {"manger": ["s'asseoir", "devant les gratins"], "dormir": ["dormir", "entre deux coupons"], "coffre": ["ouvrir", "la malle"], "service": ["se faire recoudre", "par les deux sœurs"]},
	"violette": {"manger": ["chercher", "les gaufres"], "dormir": ["dormir", "sur le divan aux soupirs"], "coffre": ["ouvrir", "la malle"], "service": ["demander un poème", "à la machine"]},
	"achille": {"manger": ["s'asseoir", "à la table des sources"], "dormir": ["dormir", "derrière le quinzième siècle"], "coffre": ["ouvrir", "la caisse d'archives"], "service": ["ouvrir au hasard", "les neuf cents pages"]},
	"barnabe": {"manger": ["se servir", "sur la table basse"], "dormir": ["dormir", "sur le canapé insonorisé"], "coffre": ["ouvrir", "l'étui de Marcelle"], "service": ["choisir", "un disque"]},
	"dede": {"manger": ["piocher", "dans les chips"], "dormir": ["dormir", "sous la table de jeu"], "coffre": ["ouvrir", "la boîte du paladin"], "service": ["lancer", "le dé"]},
}
## Entre deux services du même ami, en secondes de jeu.
const REPIT := {"raymonde": 600.0, "lucien": 240.0, "doublure": 420.0, "violette": 90.0, "achille": 45.0, "dede": 180.0}
## Ce qui dort dans la cave de Raymonde.
const CAVE := ["guignolet", "pain", "sandwich", "pain", "limonade"]
## Les disques de Barnabé : [ce qui est écrit sur la pochette, le morceau].
const DISQUES := [["La Valse du palier", "musique_amis"], ["Angers, côté soleil", "musique_ville_jour"], ["Les Réverbères", "musique_ville_nuit"], ["Entrée du roi", "musique_titre"], ["Au théâtre, ce soir", "musique_theatre"],
	["Le Guet aux trousses, premier pressage", "musique_poursuite"]]

var logis: Node3D
var histoire: Node3D
var survie: CanvasLayer
var _jeu: Node            # celui qui tient l'écran


func preparer(p_logis: Node3D) -> void:
	logis = p_logis
	histoire = logis.histoire
	survie = histoire.survie


## Vrai quand un petit jeu tient l'écran.
func occupe() -> bool:
	return _jeu != null and not a_pied()


## Chercher des pigeons se fait à pied : l'écran reste au joueur, en pleine soirée.
func a_pied() -> bool:
	return _jeu is JeuPigeons


func fouiller(ou: String) -> void:
	if a_pied():
		(_jeu as JeuPigeons).fouiller(ou)


## Joue un petit jeu et rend son résultat : 0 raté comme jamais, 1 raté, 2 réussi, 3 parfait. `soiree` : rien quand on y
## rejoue pour le plaisir.
func jouer(nom: String, soiree: Node3D = null) -> int:
	match nom:
		"barre":
			_jeu = JeuBarre.new()
		"rythme":
			_jeu = JeuRythme.new()
		"de":
			_jeu = JeuDe.new()
		"pigeons":
			_jeu = JeuPigeons.new()
	add_child(_jeu)
	_jeu.preparer(logis, soiree)
	var r: int = await _jeu.fini
	_jeu.queue_free()
	_jeu = null
	return r


func rendre(maison: String) -> void:
	if REPIT.has(maison) and Cerveau.heure() - float(logis.rendus.get(maison, -99999.0)) < REPIT[maison]:
		_dire(maison + "_attend")
		return
	logis.rendus[maison] = snappedf(Cerveau.heure(), 1.0)
	match maison:
		"raymonde":
			_la_cave()
		"hector":
			_la_barre()
		"lucien":
			_le_courrier()
		"doublure":
			survie.bagarre.dignite = 100.0
			survie.energie = minf(survie.energie + 15.0, 100.0)
			Sons.jouer("logis_ciseaux", -6.0)
			_dire("doublure")
		"violette":
			_un_poeme()
		"achille":
			Sons.jouer("papier", -6.0)
			histoire.annoncer(Repliques.tirer("logis/pages", logis.communs("pages")), 11.0)
		"barnabe":
			survie.ouvrir_panneau(_choisir_un_disque)
		"dede":
			_un_lancer()


func _dire(cle: String, duree := 6.0) -> void:
	histoire.annoncer(Repliques.tirer("logis/" + cle, logis.communs(cle)), duree)


func _la_cave() -> void:
	Sons.jouer("logis_trappe", -4.0)
	# Le panier du dimanche est mangé : elle le remplit.
	var panier: bool = not survie.sac.has("panier_dimanche") and not logis.coffre.has("panier_dimanche")
	var quoi: String = "panier_dimanche" if panier and randf() < 0.5 else CAVE.pick_random()
	histoire.annoncer("%s\n%s" % [Repliques.tirer("logis/raymonde", logis.communs("raymonde")), logis.donner(quoi)], 7.0)


func _la_barre() -> void:
	var mieux := int(logis.rendus.get("record_barre", 0))
	var r := await jouer("barre")
	histoire.rendre_la_main()
	logis.rendus["record_barre"] = maxi(mieux, r)
	_dire("barre_%d" % clampi(r, 1, 3))


## Un message du roi part par la fenêtre, et arrive avant lui.
func _le_courrier() -> void:
	var l: Array = histoire.rumeur.messages.keys().filter(func(cle: String) -> bool: return int(histoire.rumeur.messages[cle]) == 1)
	if l.is_empty():
		logis.rendus.erase("lucien")
		_dire("lucien_rien")
		return
	var cle: String = l[0]
	histoire.rumeur.messages[cle] = 2
	histoire.rumeur.aimer(histoire.rumeur.cerveaux[cle.get_slice(">", 1)], 4.0)
	Sons.jouer("pigeon_1", -4.0)
	histoire.annoncer("%s\nLe message est chez %s." % [Repliques.tirer("logis/lucien", logis.communs("lucien")), (histoire.rumeur.cerveaux[cle.get_slice(">", 1)] as Cerveau).nom()], 7.0)


## Violette retape des vers de la veillée, dans un autre ordre : il y en a assez pour ne pas relire deux fois le même poème.
func _un_poeme() -> void:
	var vers: Dictionary = logis.textes()["violette"]["vers"]
	var choix := []
	for essai in 30:
		choix = ["a", "b", "c", "d"].map(func(k: String) -> String:
			return vers[(vers.keys() as Array).filter(func(v: String) -> bool: return v.begins_with(k)).pick_random()])
		if not Repliques.marque("".join(choix)) in Repliques.servies.get("logis/poemes", []):
			break
	Repliques.servies.get_or_add("logis/poemes", []).append(Repliques.marque("".join(choix)))
	var a := Ardoise.new()
	add_child(a)
	a.relire(choix)
	_dire("violette")
	await get_tree().create_timer(14.0).timeout
	a.queue_free()


func _choisir_un_disque() -> void:
	survie.titrer("Les disques de Barnabé\nIl les range par ordre de bruit.", "journal")
	survie.section("Sur la platine")
	for d in DISQUES:
		survie.ligne("« %s »" % d[0], "Écouter", _mettre.bind(d[1]))
	survie.section("Les arrivages : la ville, sans la ville autour")
	for d in arrivages():
		survie.ligne("« %s »" % d[0], "Écouter", _mettre.bind(d[1]))
	survie.section("Pour de vrai")
	survie.ligne("La Valse du palier, avec un tuba, un triangle et vous", "Jouer", _la_valse)


## Tous les airs du maître de musique que Barnabé n'avait pas déjà.
static func arrivages() -> Array:
	var l := []
	for a in Maestro.TITRES:
		if DISQUES.all(func(d: Array) -> bool: return d[1] != Maestro.fichier(a)):
			l.append([Maestro.TITRES[a], Maestro.fichier(a)])
	return l


func _mettre(morceau: String) -> void:
	Sons.mettre(morceau)
	survie.fermer()
	_dire("barnabe")


## Barnabé reprend Marcelle, le roi reprend le triangle, et l'immeuble reprend des bouchons d'oreilles.
func _la_valse() -> void:
	survie.fermer()
	var mieux := int(logis.rendus.get("record_valse", 0))
	var r := await jouer("rythme")
	histoire.rendre_la_main()
	logis.rendus["record_valse"] = maxi(mieux, r)
	_dire("valse_%d" % clampi(r, 1, 3))


## Le dé de Dédé décide de la suite. De presque rien, mais il décide.
func _un_lancer() -> void:
	var r := await jouer("de")
	histoire.rendre_la_main()
	if r == 3:
		survie.argent += 500
		Sons.jouer("pieces", -6.0)
	_dire("de_%d" % r)
