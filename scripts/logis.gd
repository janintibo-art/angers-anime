extends Node3D
## Chez les amis du roi. Quand quelqu'un l'aime assez, il l'invite au détour d'une conversation (causerie.gd) : le roi
## reçoit un carton, et une porte d'Angers à laquelle on pouvait seulement sonner s'ouvre enfin. La première visite est une
## soirée, avec ses invités (soiree.gd). Ensuite, la maison lui reste ouverte : il y mange, il y dort, il y laisse ses
## affaires, il s'y cache du Guet, et son hôte lui rend un service à lui (services.gd).
##
## Les textes sont dans donnees/logis.json, écrits par outils/gens/soirees.py. Les pièces sont celles d'interieurs.gd.

const Perso := preload("res://scripts/personnage.gd")
const Sons := preload("res://scripts/sons.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Relief := preload("res://scripts/relief.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
const Soiree := preload("res://scripts/soiree.gd")
const Services := preload("res://scripts/services.gd")
const JeuPigeons := preload("res://scripts/jeu_pigeons.gd")
const Presents := preload("res://scripts/presents.gd")
const Carton := preload("res://scripts/carton.gd")
const Pigeonnier := preload("res://scripts/pigeonnier.gd")
const Nuit := preload("res://scripts/nuit.gd")
const Plans := preload("res://scripts/plans.gd")
const TEXTES := "res://donnees/logis.json"

## Les portes de la ville derrière lesquelles quelqu'un connaît le roi, ou le connaîtra. « ami » : la maison (logis.json).
const PORTES := [
	{"id": "chez_raymonde", "ami": "raymonde", "nom": "Chez Raymonde", "x": 1427.4, "z": 7651.33, "nx": 0.852, "nz": 0.523},
	{"id": "chez_hector", "ami": "hector", "nom": "La Belle Ligérienne", "x": 2350.1, "z": 5333.4, "nx": -0.187, "nz": -0.982},
	{"id": "chez_lucien", "ami": "lucien", "nom": "Chez Lucien", "x": 240.07, "z": -65.26, "nx": 0.724, "nz": 0.69},
	{"id": "chez_doublure", "ami": "doublure", "nom": "Chez les sœurs Doublure", "x": 320.57, "z": 366.15, "nx": -0.735, "nz": -0.678},
	{"id": "chez_violette", "ami": "violette", "nom": "Chez Violette", "x": -408.3, "z": -494.34, "nx": 0.517, "nz": -0.856},
	{"id": "chez_achille", "ami": "achille", "nom": "Chez le professeur Parchemin", "x": -130.54, "z": 91.99, "nx": 0.372, "nz": -0.928},
	{"id": "chez_barnabe", "ami": "barnabe", "nom": "Chez Barnabé", "x": 90.67, "z": 353.75, "nx": -0.495, "nz": 0.869},
]
## Dédé reçoit dans sa boutique, dont la salle n'a pas de places marquées : elles sont ici, comme dans les autres fiches
## (x, y, z, angle, assis).
const POSTES := {"dede": {
	"dede": [3.5, 0.0, 3.82, PI, 0.0], "kevin": [2.95, 0.0, 5.67, 0.0, 1.0], "roi": [3.95, 0.0, 5.67, 0.0, 1.0],
	"yuki": [2.26, 0.0, 4.75, -PI / 2.0, 1.0], "maud": [4.74, 0.0, 4.75, PI / 2.0, 1.0], "ado": [5.1, 0.0, 5.72, 0.9, 0.0]}}
const GESTES := {"dede": {"manger": [3.95, 0.8, 5.5], "dormir": [8.15, 0.3, 4.6], "coffre": [8.0, 0.6, 2.4], "service": [3.5, 0.9, 4.75]}}
## Les objets qui bougent dans une pièce : à part du reste, dans salles/ (« doublure_trait »).
const OBJETS := {"doublure": ["trait", "draps"], "violette": ["rideau"], "barnabe": ["marcelle", "triangle"], "hector": ["barre"]}
## Comment le roi s'assoit : le geste, de combien il descend, et de combien il s'avance vers la table.
const A_TABLE := ["attable", 0.40, 0.07]
const ASSIS := {"achille": ["petite_chaise", 0.58, 0.0], "violette": ["assis", 0.36, 0.0]}
## Où l'on dort : [x, y, z du milieu du lit, de quel côté va la tête], puis d'où on regarde le roi dormir. Il est raide comme
## la pierre : sur un canapé, il tient sur les deux accoudoirs.
const LITS := {
	"raymonde": [[10.2, 0.89, 6.75, PI], Vector3(8.3, 1.85, 7.45)],
	"hector": [[1.62, 0.98, 3.92, -PI / 2.0], Vector3(3.0, 1.95, 2.3)],
	"lucien": [[6.4, 0.55, 4.85, PI / 2.0], Vector3(4.9, 1.75, 3.2)],
	"doublure": [[7.8, 0.68, 0.62, -PI / 2.0], Vector3(9.0, 1.85, 2.5)],
	"violette": [[0.66, 0.66, 4.8, 0.0], Vector3(2.4, 1.75, 3.4)],
	"achille": [[1.78, 0.68, 5.15, -PI / 2.0], Vector3(3.1, 1.8, 6.1)],
	"barnabe": [[1.58, 0.68, 0.78, -PI / 2.0], Vector3(2.9, 1.8, 2.6)],
	"dede": [[3.5, 0.02, 4.75, PI], Vector3(5.0, 1.25, 3.3)],
}
## L'heure qu'il est quand la soirée commence, puis quand elle finit (0 jour, 1 couchant, 2 nuit).
const HEURES := {"raymonde": [1, 2], "doublure": [0, 1]}
const SOIR := [2, 2]
## Entre deux repas, et entre deux nuits, en secondes.
const DIGERE := 240.0
const PORTEE_PORTE := 1.8
const PAS := 0.3
## La petite lampe du roi (plans.gd), le jour et le soir. Elle est faible où la vraie lumière tombe déjà sur son visage.
const LAMPES := {"raymonde": [0.15, 0.15], "doublure": [0.15, 0.15], "lucien": [0.55, 1.15]}
## Les casiers vides le soir de l'appel : quatre fugueurs, et Maurice, qui est sur la tête du roi.
const ABSENTS := [4, 17, 22, 38, 25]
## Ce que rend un repas, et combien de temps passe pendant une nuit.
const REPAS := Vector2(48.0, 12.0)
const NUIT := 420.0

static var _textes := {}

var histoire: Node3D
var joueur: CharacterBody3D
var interieurs: Node3D
var rumeur: Rumeur
var survie: CanvasLayer

# État sauvegardé.
var invites := {}        # maison -> heure de l'invitation
var faites := {}         # maison -> {"marques": [], "vers": [], "quand": heure}
var coffre := {}         # article -> combien
var repas := -9999.0
var nuits := 0
var rendus := {}         # service -> heure de la dernière fois

var a_table := false     # le roi mange : la caméra le regarde, il n'a plus qu'à se lever
var soiree: Soiree
var services: Services
var presents: Presents
var carton: Carton
var _objets := {}        # maison -> { objet : son maillage }
var _hotes := {}         # maison -> [id de pnj]
var _maurice: Node3D
var _tete: Node3D
var _affaire := false    # on mange, on dort : l'écran est pris


## Tout ce qui se dit et se passe chez les amis : { maison : sa fiche }.
static func textes() -> Dictionary:
	return _lire()["logis"]


## Les phrases qui ne sont à personne : le narrateur devant une porte close, les rêves, le coffre.
static func communs(cle: String) -> Array:
	return _lire()["communs"][cle]


static func _lire() -> Dictionary:
	if _textes.is_empty():
		_textes = JSON.parse_string(FileAccess.get_file_as_string(TEXTES))
	return _textes


func preparer(p_histoire: Node3D) -> void:
	histoire = p_histoire
	joueur = histoire.joueur
	interieurs = histoire.interieurs
	rumeur = histoire.rumeur
	survie = histoire.survie
	services = Services.new()
	add_child(services)
	services.preparer(self)
	presents = Presents.new()
	add_child(presents)
	presents.preparer(self)
	carton = Carton.new()
	add_child(carton)
	carton.guider.connect(func(maison: String) -> void: histoire.guide.suivre(but(maison)))
	carton.range.connect(func() -> void: joueur.set("bloque", false))
	interieurs.entre.connect(_entrer)
	interieurs.sorti.connect(_sortir)
	_declarer_les_hotes()


# --- Sauvegarde --------------------------------------------------------------------------------------------

func etat() -> Dictionary:
	return {"invites": invites, "faites": faites, "coffre": coffre, "repas": snappedf(repas, 1.0), "nuits": nuits, "rendus": rendus}


func charger(e: Dictionary) -> void:
	invites = e.get("invites", {})
	faites = e.get("faites", {})
	coffre = {}
	for a in e.get("coffre", {}):
		if not survie.article(a).is_empty():
			coffre[a] = int(e["coffre"][a])
	repas = float(e.get("repas", -9999.0))
	nuits = int(e.get("nuits", 0))
	rendus = e.get("rendus", {})
	_mettre_a_jour_les_hotes()
	amarrer()


## Devant chez eux, certaines choses changent après la soirée (seuils.gd) : le trait de craie s'efface, la pétition gagne
## deux lettres, et le bateau d'Hector est douze mètres plus loin.
func amarrer() -> void:
	get_tree().call_group("bateau_d_hector", "amarrer", marque("hector", "coque"))
	for quoi: Node3D in get_tree().get_nodes_in_group("apres_soiree"):
		quoi.visible = faites.has(quoi.get_meta("maison")) == quoi.get_meta("apres")


func marque(maison: String, quoi: String) -> bool:
	return faites.has(maison) and quoi in faites[maison]["marques"]


# --- L'invitation ----------------------------------------------------------------------------------------------

## La maison où cette personne peut inviter le roi maintenant, ou rien.
func a_inviter(id: String) -> String:
	for maison in textes():
		var t: Dictionary = textes()[maison]
		if t["hote"] != id or invites.has(maison):
			continue
		var c: Cerveau = rumeur.cerveaux[id]
		if c.notes.has("faute"):
			return ""
		# Les sœurs Doublure n'invitent qu'une fois leurs deux messages portés ; les autres, quand ils aiment assez le roi.
		if rumeur.nouvelles.has("jumelles") and c.lien > 0.0 if t["seuil"] is String else c.lien >= float(t["seuil"]):
			return maison
	return ""


func inviter(maison: String) -> void:
	invites[maison] = snappedf(Cerveau.heure(), 1.0)
	Sons.jouer("jingle_bon", -4.0)


## Le carton, dans la main du roi : juste après l'invitation, ou plus tard, depuis son livre.
func montrer_le_carton(maison: String) -> void:
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	carton.montrer(maison, textes()[maison]["adresse"])


## Le but de la pelote, « Me guider » (guide.gd).
func but(maison: String) -> Dictionary:
	var salle := String(textes()[maison]["salle"])
	return {"cle": "logis:" + maison, "nom": Repliques.majuscule(String(textes()[maison]["chez"])), "ou": devant(maison), "icone": "parler", "porte": salle != ""}


## Les maisons où le roi est attendu, et où il n'est pas encore allé.
func attendu() -> Array:
	return invites.keys().filter(func(m: String) -> bool: return not faites.has(m))


## La maison de quelqu'un, s'il y a déjà invité le roi.
func maison_de(id: String) -> String:
	for maison in invites:
		if textes()[maison]["hote"] == id or (maison == "doublure" and id == "paulette" and faites.has(maison)):
			return maison
	return ""


## Où l'on arrive : la porte de la maison, au bord de la rue.
func devant(maison: String) -> Vector3:
	return histoire.lieux.get("porte_" + String(textes()[maison]["salle"]), Vector3.ZERO)


# --- La porte ------------------------------------------------------------------------------------------------------

static func _porte(maison: String) -> Dictionary:
	for d in PORTES:
		if d["ami"] == maison:
			return d
	return {}


## La porte d'ami devant laquelle se tient le roi : [où, maison], ou rien.
func porte_proche(ici: Vector3) -> Array:
	for d in PORTES:
		if absf(float(d["x"]) - ici.x) > 4.0 or absf(float(d["z"]) - ici.z) > 4.0:
			continue
		var p := Vector2(float(d["x"]) + float(d["nx"]) * 0.8, float(d["z"]) + float(d["nz"]) * 0.8)
		if p.distance_to(Vector2(ici.x, ici.z)) < PORTEE_PORTE and absf(Relief.hauteur(p.x, p.y) - ici.y) < 2.5:
			return [Relief.au_sol(Vector3(p.x, 0, p.y)), d["ami"]]
	return []


## Ce que propose la touche E devant cette porte.
func verbe(maison: String) -> String:
	var t: Dictionary = textes()[maison]
	if not invites.has(maison):
		return "sonner " + String(t["chez"]) if rumeur.connus.has(t["hote"]) and maison != "hector" else ("faire sonner la corne" if maison == "hector" else "sonner à cette porte")
	if survie.guet.recherche():
		return "se réfugier " + String(t["chez"])
	return ("monter " if maison == "hector" else "entrer ") + String(t["chez"])


func sonner(maison: String) -> bool:
	var t: Dictionary = textes()[maison]
	var d := _porte(maison)
	var ou := Relief.au_sol(Vector3(d["x"], 0, d["z"])) + Vector3(0, 1.4, 0)
	if invites.has(maison):
		if survie.guet.recherche():
			survie.guet.oublier(false)
		Sons.jouer_ici("logis_porte", ou, -4.0, 5.0)
		interieurs.entrer(t["salle"], t["titre"] if not faites.has(maison) else t["chez"])
		return true
	Sons.jouer_ici("sonnette_" + String(t["sonnette"]), ou, 0.0, 7.0)
	var ouvre := Vector3(d["nx"], 0, d["nz"])
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(ouvre.x, ouvre.z)
	joueur.call("geste", "tendre", 0.8)
	_repondre_derriere_la_porte.call_deferred(maison)
	return true


## On n'ouvre pas à un inconnu. On lui parle à travers la porte, trois fois ; ensuite, c'est le narrateur.
func _repondre_derriere_la_porte(maison: String) -> void:
	await get_tree().create_timer(1.1).timeout
	if porte_proche(joueur.global_position).is_empty() or histoire.occupe():
		return
	var t: Dictionary = textes()[maison]
	for r in t["porte"]:
		var c: Cerveau = rumeur.cerveaux[r["q"]]
		if c.inedit([r["t"]]):
			c.retenir(r["t"])
			var qui: String = c.nom() + ", derrière la porte" if rumeur.connus.has(c.id) else "Derrière la porte"
			histoire.annoncer("%s : « %s »" % [qui, r["t"]], 6.5, [[c.nom(), r["t"], c.id]])
			return
	histoire.annoncer(Repliques.tirer("logis/portes", communs("portes")), 5.0)


# --- Entrer, sortir ---------------------------------------------------------------------------------------------------

func _maison_de_la_salle(salle: String) -> String:
	for maison in textes():
		if textes()[maison]["salle"] == salle:
			return maison
	return ""


## L'écran est encore noir : on installe la maison, et la soirée si c'est la première fois.
func _entrer(salle: String) -> void:
	var maison := _maison_de_la_salle(salle)
	if maison == "" or not histoire.get("pret"):
		return
	var piece: Node3D = interieurs.pieces[salle]
	piece.set_meta("roi", joueur.get("corps_visuel"))
	_garnir(maison, piece)
	if maison == "dede":
		return             # sa boutique est ouverte à tout le monde ; la soirée commence quand on lui parle
	if faites.has(maison):
		_accueillir(maison)
	else:
		_recevoir(maison)


func _sortir(_salle: String) -> void:
	percher_maurice(false)
	joueur.set("bloque", false)


## La première fois : une soirée.
func _recevoir(maison: String) -> void:
	_regler_l_heure(HEURES.get(maison, SOIR)[0])
	soiree = Soiree.new()
	soiree.name = "Soiree"
	add_child(soiree)
	soiree.finie.connect(_fin_de_soiree)
	joueur.set("bloque", true)
	soiree.installer(self, maison)
	if maison == "lucien":
		percher_maurice(true)          # depuis la rue Lenepveu. Personne ne dit rien.
	while interieurs.occupe:
		await get_tree().process_frame
	if soiree:
		soiree.commencer()


## Chez Dédé, la boutique ferme : tout le monde s'assoit.
func _fermer_boutique() -> void:
	_affaire = true
	joueur.set("bloque", true)
	await interieurs._fondu(1.0, String(textes()["dede"]["titre"]))
	(histoire.pnj["dede"] as Node3D).visible = false
	joueur.global_position = (interieurs.pieces["commerce_jeux"] as Node3D).position + Vector3(4.9, 0.1, 2.9)
	interieurs.occupe = true
	_affaire = false
	_recevoir("dede")
	await get_tree().create_timer(0.3).timeout
	await interieurs._fondu(0.0, "")
	interieurs.occupe = false


## Toute la ville saura que le roi dîne chez les gens. Ceux qui étaient à table n'ont rien à apprendre : ce sont eux qui le racontent.
func _ebruiter(maison: String) -> void:
	var t: Dictionary = textes()[maison]
	for id: String in [t["hote"]] + (t["invites"] as Array):
		var c: Cerveau = rumeur.cerveaux[id]
		if not c.sait.has("soiree"):
			c.sait["soiree"] = ["", Cerveau.heure(), 0, true]
	Rumeur.fait("soiree")


## Les invités sont partis, l'hôte débarrasse. Le roi est chez lui.
func _fin_de_soiree() -> void:
	var maison := soiree.nom
	faites[maison] = {"marques": soiree.marques.keys(), "vers": soiree.vers, "quand": snappedf(Cerveau.heure(), 1.0)}
	_ebruiter(maison)
	_affaire = true
	await interieurs._fondu(1.0, Repliques.d_abord("logis/plus_tard", communs("plus_tard")))
	var bilan := soiree.bilan
	soiree.ranger()
	soiree = null
	if joueur.get("assis"):
		joueur.call("se_lever", false)
	var piece: Node3D = interieurs.pieces[textes()[maison]["salle"]]
	_debout_a_l_entree(maison)
	percher_maurice(false)
	_regler_l_heure(HEURES.get(maison, SOIR)[1])
	_garnir(maison, piece)
	_mettre_a_jour_les_hotes()
	histoire._peupler(textes()[maison]["salle"])
	if maison == "dede":
		(histoire.pnj["dede"] as Node3D).visible = true
	amarrer()
	survie.laisser_passer(180.0)
	survie.faim = maxf(survie.faim, 85.0)
	repas = Cerveau.heure()
	histoire.rendre_la_main()
	await interieurs._fondu(0.0, "")
	_affaire = false
	bilan.append(Repliques.d_abord("logis/ouverte", communs("ouverte")))
	histoire.annoncer("\n".join(bilan), 8.0)
	histoire.sauvegarder()


## Où se tient le roi quand la soirée est finie : près de l'entrée, tourné vers la pièce.
func _arrivee(maison: String) -> Vector3:
	if maison == "dede":
		return Vector3(4.9, 0.1, 2.9)
	return Vector3(2.6, 0.1, float(Interieurs.fiches()[textes()[maison]["salle"]]["milieu"]))


func _debout_a_l_entree(maison: String) -> void:
	joueur.global_position = (interieurs.pieces[textes()[maison]["salle"]] as Node3D).position + _arrivee(maison)
	joueur.velocity = Vector3.ZERO
	interieurs._regarder(Vector3.RIGHT)


func _regler_l_heure(heure: int) -> void:
	histoire.principal.ambiance = heure
	histoire.principal.pluie = false
	histoire.principal.appliquer_ambiance()
	interieurs.heure_changee()


## Vrai quand une soirée, un repas, une nuit ou un carton prend l'écran.
func occupe() -> bool:
	return (soiree != null and not services.a_pied()) or _affaire or carton.visible or services.occupe()


# --- La pièce -----------------------------------------------------------------------------------------------------------

## Pose les objets qui ne font pas partie des murs, comme les soirées passées les ont laissés.
func _garnir(maison: String, piece: Node3D) -> void:
	if not _objets.has(maison):
		_objets[maison] = {}
		var fiche: Dictionary = piece.get_meta("fiche")
		for quoi in OBJETS.get(maison, []):
			var mi := Interieurs.objet("%s_%s" % [maison, quoi])
			mi.name = "Objet_" + quoi
			mi.add_to_group("cuits")
			piece.add_child(mi)
			var ou: Array = fiche.get(quoi, [0.0, 0.0, 0.0])
			mi.position = Vector3(ou[0], ou[1], ou[2])
			if ou.size() > 3:
				mi.rotation.y = float(ou[3])
			_objets[maison][quoi] = mi
		if maison == "lucien":
			_percher_les_pigeons(piece, fiche)
	var fini := faites.has(maison)
	for quoi in ["trait", "draps", "rideau"]:
		if _objets[maison].has(quoi):
			(_objets[maison][quoi] as Node3D).visible = not fini
			(_objets[maison][quoi] as Node3D).scale = Vector3.ONE
	if maison == "lucien":
		(objet("lucien", "pigeonnier") as Pigeonnier).absenter([] if fini else ABSENTS)
	if maison == "hector":
		interieurs.dessins(piece, {"depart": "depart_hier"} if marque(maison, "coque") else {})
	interieurs.regler_heure(piece.name.trim_prefix("Interieur_"))


## Les maillages de la maison qui gênent la vue (plans.gd).
func objets_de(maison: String) -> Array:
	return (_objets[maison] as Dictionary).values().filter(func(o: Node3D) -> bool: return o is MeshInstance3D and o.visible)


func objet(maison: String, quoi: String) -> Node3D:
	return (_objets.get(maison, {}) as Dictionary).get(quoi)


## Un objet disparaît sous nos yeux, à sa façon : le trait de craie s'efface, les draps s'envolent, le rideau s'écroule.
func bouger_objet(maison: String, quoi: String, present: bool) -> void:
	var o := objet(maison, quoi)
	if o == null or present:
		return
	var tw := create_tween()
	match quoi:
		"trait":
			tw.tween_property(o, "scale:x", 0.01, 1.3).set_trans(Tween.TRANS_SINE)
		"draps":
			tw.tween_property(o, "position:y", 1.6, 0.8).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
			tw.parallel().tween_property(o, "scale:y", 0.35, 0.8)
		"rideau":
			tw.tween_property(o, "scale:y", 0.05, 0.75).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
			tw.tween_interval(1.2)
	tw.tween_callback(func() -> void:
		o.visible = false
		o.scale = Vector3.ONE
		o.position.y = 0.0)


# --- Les gens -------------------------------------------------------------------------------------------------------------

## Le modèle d'un invité. Chez lui, Barnabé a posé Marcelle dans le fauteuil.
func modele_de(id: String) -> String:
	if id == "barnabe":
		return "gens_barnabe_libre"
	if Perso.existe("gens_" + id):
		return "gens_" + id
	return String((histoire.donnees["pnj"] as Dictionary).get(id, {}).get("modele", id))


## Pose quelqu'un à un poste [x, y, z, angle, assis].
func poser(modele: Node3D, p: Array) -> void:
	var porteur := modele.get_parent() as Node3D
	porteur.position = Vector3(p[0], float(p[1]) - (0.02 if float(p[4]) > 0.5 else 0.0), p[2])
	porteur.rotation.y = float(p[3])


## Le roi prend sa place : assis à table, debout à la barre, sur une chaise d'enfant… Une place finit par 1 quand on s'y
## assoit, par 2 quand on s'y couche.
func placer_le_roi(salle: Dictionary, situation: String, maison := "") -> void:
	if soiree:
		maison = soiree.nom
	var postes: Dictionary = salle.get("postes", POSTES.get(maison, {}))
	if situation == "accueil" and not postes.has("roi@accueil"):
		var hote: Array = postes.get(textes()[maison]["hote"] + "@accueil", postes[textes()[maison]["hote"]])
		var ou: Vector3 = joueur.global_position - (interieurs.pieces[interieurs.dedans] as Node3D).position
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(ou.x - float(hote[0]), ou.z - float(hote[2]))
		return
	asseoir_le_roi(maison, postes.get("roi@" + situation, postes["roi"]))


## `debout` : où il se relèvera, s'il se lève tout seul ; sinon, près de l'entrée.
func asseoir_le_roi(maison: String, p: Array, geste := "", debout := Vector3.INF) -> void:
	var o: Vector3 = (interieurs.pieces[interieurs.dedans] as Node3D).position
	if debout == Vector3.INF:
		debout = _arrivee(maison)
	if joueur.get("camera_libre"):
		joueur.call("basculer_camera_libre")
	if joueur.get("assis"):
		joueur.call("se_lever", false)
	var ou := o + Vector3(p[0], p[1], p[2])
	if float(p[4]) > 1.5:
		joueur.call("asseoir", ou, float(p[3]), o + debout, geste, 0.0)
		_poser_le_roi()
	elif float(p[4]) > 0.5:
		var pose: Array = ASSIS.get(maison, A_TABLE)
		var face := Vector3(-sin(float(p[3])), 0, -cos(float(p[3])))
		joueur.call("asseoir", ou + face * float(pose[2]), float(p[3]), o + debout, pose[0] if geste == "" else geste, pose[1])
		_poser_le_roi()
	else:
		joueur.global_position = ou + Vector3(0, 0.02, 0)
		joueur.velocity = Vector3.ZERO
		(joueur.get("corps_visuel") as Node3D).rotation.y = float(p[3])


## Le noir vient de se lever : le roi est déjà assis, il ne s'assoit pas devant nous.
func _poser_le_roi() -> void:
	var anim := (joueur.get("corps_visuel") as Node3D).get_meta("anim", null) as AnimationPlayer
	if anim:
		anim.advance(0.4)


## La tête du roi : ce que les autres regardent, et là où Maurice aime à se poser.
func tete_du_roi() -> Node3D:
	if _tete == null or not is_instance_valid(_tete):
		var sk: Array = (joueur.get("corps_visuel") as Node3D).find_children("*", "Skeleton3D", true, false)
		if sk.is_empty():
			_tete = Node3D.new()
			_tete.position.y = 1.62
			joueur.add_child(_tete)
		else:
			_tete = BoneAttachment3D.new()
			(_tete as BoneAttachment3D).bone_name = "mixamorig_Head"
			sk[0].add_child(_tete)
	return _tete


## Met un présent dans le sac du roi, ou dans le coffre s'il est trop chargé. Rend ce qu'on en dira.
func donner(article: String) -> String:
	var a: Dictionary = survie.article(article)
	var ou := ""
	if not survie.ajouter(article):
		coffre[article] = int(coffre.get(article, 0)) + 1
		ou = " (dans le coffre : votre sac est trop lourd)"
	Sons.jouer("jingle_objet", -3.0)
	if soiree:
		soiree.ardoise.montrer_un_present(article, Repliques.majuscule(String(a["nom"])), String(a.get("note", "")))
	return "Reçu : %s%s." % [String(a["nom"]), ou]


# --- Les pigeons de Lucien --------------------------------------------------------------------------------------------------

func _percher_les_pigeons(piece: Node3D, fiche: Dictionary) -> void:
	var p := Pigeonnier.new()
	p.name = "Pigeonnier"
	piece.add_child(p)
	p.garnir(fiche["casiers"])
	_objets["lucien"]["pigeonnier"] = p


func saluer_les_pigeons() -> void:
	var p := objet("lucien", "pigeonnier")
	if p:
		(p as Pigeonnier).saluer()


func percher_maurice(oui: bool) -> void:
	if _maurice and is_instance_valid(_maurice):
		_maurice.queue_free()
	_maurice = null
	if oui:
		_maurice = Interieurs.objet("lucien_pigeon")
		_maurice.add_to_group("cuits")
		tete_du_roi().add_child(_maurice)
		_maurice.global_transform = Transform3D((joueur.get("corps_visuel") as Node3D).global_basis.orthonormalized(), tete_du_roi().global_position + Vector3(0, 0.21, 0.02))
		interieurs.regler_heure(interieurs.dedans)


# --- Une fois la soirée passée ------------------------------------------------------------------------------------------------

## Les gens et les meubles à qui l'on a affaire chez un ami, ajoutés aux personnages de l'histoire (histoire.gd les pose).
func _declarer_les_hotes() -> void:
	var pnj: Dictionary = histoire.donnees["pnj"]
	for maison in textes():
		var t: Dictionary = textes()[maison]
		var fiche: Dictionary = Interieurs.fiches().get(t["salle"] if maison != "dede" else "jeux", {})
		_hotes[maison] = []
		if maison != "dede":
			_declarer(pnj, maison, "hote", {"nom": (rumeur.cerveaux[t["hote"]] as Cerveau).nom(), "modele": modele_de(t["hote"]), "cerveau": t["hote"], "place": fiche["ami"].slice(0, 3),
				"angle": fiche["ami"][3], "hauteur": 1.6, "portee": 2.6})
		if maison == "doublure":
			var p: Array = fiche["postes"]["paulette@draps"]
			_declarer(pnj, maison, "soeur", {"nom": "Paulette", "modele": "gens_paulette", "cerveau": "paulette", "place": p.slice(0, 3), "angle": p[3], "hauteur": 1.6, "portee": 2.4})
		var ou: Dictionary = fiche.get("gestes", GESTES.get(maison, {}))
		for quoi in ou:
			var mots: Array = Services.MEUBLES[maison][quoi]
			_declarer(pnj, maison, quoi, {"nom": mots[1], "verbe": mots[0], "place": ou[quoi], "objet": true, "hauteur": 1.0, "portee": 1.9})
		if maison == "lucien":
			for quoi in JeuPigeons.ENDROITS:
				var mots: Array = JeuPigeons.ENDROITS[quoi]
				var p: Array = fiche["cachettes"].get(quoi, JeuPigeons.VIDES.get(quoi))
				_declarer(pnj, maison, quoi, {"nom": mots[1], "verbe": mots[0], "place": [p[0], minf(p[1], 0.9), p[2]], "objet": true, "hauteur": 1.0, "portee": 1.7}, "cachette")


func _declarer(pnj: Dictionary, maison: String, quoi: String, fiche: Dictionary, sorte := "") -> void:
	var id := "logis_%s_%s" % [maison, quoi]
	fiche["piece"] = textes()[maison]["salle"]
	fiche["logis"] = [maison, quoi if sorte == "" else sorte]
	pnj[id] = fiche
	_hotes[maison].append(id)


## Avant la soirée, il n'y a personne à qui parler : tout le monde est à table.
func _mettre_a_jour_les_hotes() -> void:
	for maison in _hotes:
		for id in _hotes[maison]:
			if histoire.pnj.has(id):
				pnj_pose(id)


## Un personnage ou un meuble vient d'être posé dans une pièce (histoire.gd). Les cachettes des pigeons ne servent que
## pendant l'appel.
func pnj_pose(id: String) -> void:
	var l: Array = (histoire.donnees["pnj"][id] as Dictionary).get("logis", [])
	if not l.is_empty():
		(histoire.pnj[id] as Node3D).visible = faites.has(l[0]) and l[1] != "cachette"


## Le roi revient : un mot d'accueil, jamais le même.
func _accueillir(maison: String) -> void:
	while interieurs.occupe:
		await get_tree().process_frame
	if interieurs.dedans != textes()[maison]["salle"] or histoire.occupe():
		return
	var id := "logis_%s_hote" % maison
	if histoire.pnj.has(id):
		histoire.principal.acteurs.faire_un_signe((histoire.pnj[id] as Node3D).get_meta("modele"))
	dire_une_fois(maison, "retour")


## Une phrase de l'hôte, une seule fois dans toute la partie. Faux quand il a tout dit.
func dire_une_fois(maison: String, rubrique: String, duree := 6.0) -> bool:
	for r in textes()[maison][rubrique]:
		var c: Cerveau = rumeur.cerveaux[r["q"]]
		if c.inedit([r["t"]]):
			c.retenir(r["t"])
			histoire.annoncer("%s : « %s »" % [c.nom(), r["t"]], duree, [[c.nom(), r["t"], c.id]])
			for m in Perso.parleurs(c.nom()):
				Perso.emotion(m, String(r.get("h", "gaie")), 4.0)
			return true
	return false


## Parler à un hôte, ou se servir d'un meuble. Vrai si c'est à nous de répondre.
func agir(id: String) -> bool:
	if id == "dede" and invites.has("dede") and not faites.has("dede"):
		_fermer_boutique()
		return true
	var l: Array = (histoire.donnees["pnj"][id] as Dictionary).get("logis", [])
	if l.is_empty():
		return false
	match String(l[1]):
		"hote", "soeur":
			var c: Cerveau = rumeur.cerveaux[histoire.donnees["pnj"][id]["cerveau"]]
			histoire._causer(c, histoire.pnj[id], 1.6)
		"manger":
			_manger(l[0])
		"dormir":
			_dormir(l[0])
		"coffre":
			survie.ouvrir_panneau(_ouvrir_le_coffre.bind(l[0]))
		"service":
			services.rendre(l[0])
		"cachette":
			services.fouiller(id.trim_prefix("logis_lucien_"))
	return true


## À table. Une fois rassasié, on ne peut plus que regarder les autres manger. Tant qu'il reste assis, on le regarde manger de face.
func _manger(maison: String) -> void:
	if Cerveau.heure() - repas < DIGERE and survie.faim > 70.0:
		histoire.annoncer(Repliques.tirer("logis/repu", communs("repu")), 5.0)
		return
	repas = Cerveau.heure()
	_affaire = true
	var salle: Dictionary = Interieurs.fiches().get(textes()[maison]["salle"], {})
	var p: Array = salle.get("postes", POSTES.get(maison, {}))["roi"]
	await interieurs._fondu(1.0, "")
	var debout := _a_cote_de(maison, Vector3(p[0], p[1], p[2]))
	asseoir_le_roi(maison, [p[0], p[1], p[2], p[3], 1.0], "manger", debout)
	var plans := Plans.new()
	add_child(plans)
	plans.preparer(interieurs.pieces[interieurs.dedans], objets_de(maison))
	plans.lampe = lampe_du_roi(maison)
	plans.visage("roi", tete_du_roi(), joueur.get("corps_visuel"), _hotes_presents(maison))
	a_table = true
	await interieurs._fondu(0.0, "")
	_affaire = false
	_attendre_qu_il_se_leve(plans)
	Sons.jouer("manger", -4.0)
	if not dire_une_fois(maison, "repas", 7.0):
		histoire.annoncer(Repliques.tirer("logis/repas", communs("repas")), 5.0)
	survie.faim = minf(survie.faim + REPAS.x, 100.0)
	survie.energie = minf(survie.energie + REPAS.y, 100.0)
	survie.bagarre.dignite = minf(survie.bagarre.dignite + 15.0, 100.0)
	histoire.sauvegarder()


func _attendre_qu_il_se_leve(plans: Plans) -> void:
	var ecriteau := (interieurs.pieces[interieurs.dedans] as Node3D).get_node("Sortie") as Node3D
	ecriteau.visible = false
	while joueur.get("assis"):
		await get_tree().process_frame
	ecriteau.visible = true
	a_table = false
	(joueur.get("camera") as Camera3D).current = true
	plans.queue_free()


func lampe_du_roi(maison: String) -> float:
	return (LAMPES.get(maison, [0.85, 0.85]) as Array)[mini(histoire.principal.ambiance, 1)]


func _hotes_presents(maison: String) -> Array:
	return ["hote", "soeur"].map(func(q: String) -> Node3D: return histoire.pnj.get("logis_%s_%s" % [maison, q])).filter(func(n: Node3D) -> bool: return n != null and n.visible)


## Où se relever : la place libre la plus proche de la chaise, parmi celles d'où l'on peut revenir jusqu'à la porte.
func _a_cote_de(maison: String, siege: Vector3) -> Vector3:
	var o: Vector3 = (interieurs.pieces[interieurs.dedans] as Node3D).position
	var gabarit := CapsuleShape3D.new()
	gabarit.radius = 0.34
	gabarit.height = 1.6
	var essai := PhysicsShapeQueryParameters3D.new()
	essai.shape = gabarit
	essai.collision_mask = 1
	var espace := get_world_3d().direct_space_state
	var depart := _arrivee(maison)
	var vues := {Vector2i.ZERO: true}
	var a_voir: Array[Vector2i] = [Vector2i.ZERO]
	var mieux := depart
	while not a_voir.is_empty():
		var c: Vector2i = a_voir.pop_back()
		var ici := depart + Vector3(c.x, 0, c.y) * PAS
		if ici.distance_to(siege) < mieux.distance_to(siege):
			mieux = ici
		for d: Vector2i in [Vector2i.RIGHT, Vector2i.LEFT, Vector2i.UP, Vector2i.DOWN]:
			if vues.has(c + d):
				continue
			vues[c + d] = true
			var la := depart + Vector3(c.x + d.x, 0, c.y + d.y) * PAS
			essai.transform.origin = o + Vector3(la.x, 1.0, la.z)
			if la.x > 0.3 and la.distance_to(siege) < 14.0 and espace.intersect_shape(essai, 1).is_empty():
				a_voir.append(c + d)
	return mieux


## Une nuit chez un ami : le roi dort comme sur son tombeau, il rêve, et au matin il fait jour.
func _dormir(maison: String) -> void:
	_affaire = true
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	await interieurs._fondu(1.0, "")
	var nuit := Nuit.new()
	add_child(nuit)
	_regler_l_heure(2)
	nuit.coucher(self, maison, LITS[maison][0], LITS[maison][1])
	await interieurs._fondu(0.0, "")
	await nuit.rever(Repliques.tirer("logis/reves", communs("reves")))
	await interieurs._fondu(1.0, Repliques.d_abord("logis/lendemain", communs("lendemain")))
	joueur.call("se_lever", false)
	nuit.lever()
	nuit.queue_free()
	nuits += 1
	survie.laisser_passer(NUIT)
	survie.energie = 100.0
	survie.bagarre.dignite = 100.0
	survie.guet.oublier(false)
	_regler_l_heure(0)
	joueur.set("bloque", false)
	_debout_a_l_entree(maison)
	await interieurs._fondu(0.0, "")
	_affaire = false
	if not dire_une_fois(maison, "matin"):
		histoire.annoncer(Repliques.tirer("logis/matin", communs("matin")), 5.0)
	histoire.sauvegarder()


## Le même coffre chez tout le monde : il suit le roi, et personne ne pose de questions.
func _ouvrir_le_coffre(maison: String) -> void:
	survie.titrer("Le coffre du roi\n%s. %s" % [Repliques.majuscule(String(textes()[maison]["chez"])), Repliques.tirer("logis/coffre", communs("coffre"))], "sac")
	lister_le_coffre()


## Ce qu'il y a dedans, et ce qu'on peut y mettre : aussi pour la commode et la malle des squats (chambre.gd).
func lister_le_coffre() -> void:
	survie.section("Dedans" if not coffre.is_empty() else "Il est vide, et il en a l'air fier.")
	for a in coffre.keys():
		survie.ligne("%s  × %d" % [String(survie.article(a)["nom"]), int(coffre[a])], "Reprendre", _reprendre.bind(a), a)
	var ranger: Array = (survie.sac as Dictionary).keys().filter(func(a: String) -> bool: return a != survie.equipement.portee and not a in survie.tenue.values())
	if not ranger.is_empty():
		survie.section("Dans votre sac (%.1f kg sur %.0f)" % [survie.poids(), survie.poids_max()])
	for a in ranger:
		survie.ligne("%s  × %d" % [String(survie.article(a)["nom"]), int(survie.sac[a])], "Ranger", _ranger.bind(a), a)


func _ranger(a: String) -> void:
	if survie.retirer(a):
		coffre[a] = int(coffre.get(a, 0)) + 1
		Sons.jouer("fouille", -10.0)
	survie.rafraichir()


func _reprendre(a: String) -> void:
	if survie.ajouter(a):
		coffre[a] = int(coffre[a]) - 1
		if int(coffre[a]) <= 0:
			coffre.erase(a)
	else:
		survie.dire("Votre sac est trop lourd.")
	survie.rafraichir()


## On ne sort pas maintenant, et quelqu'un le fait savoir (interieurs.gd, quand la porte est verrouillée).
func retenir(pourquoi: String) -> void:
	histoire.annoncer(Repliques.tirer("logis/" + pourquoi, communs(pourquoi)), 4.0)


## Un petit jeu de la soirée ; rend son résultat, de 0 à 3.
func jouer(jeu: String, s: Soiree) -> int:
	return await services.jouer(jeu, s)
