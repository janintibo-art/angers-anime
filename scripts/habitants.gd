extends Node
## Les habitants qui ont un nom, dans la rue. La Rumeur (rumeur.gd) dit qui a des raisons de croiser le roi par ici ;
## chacun prend alors la place d'un passant, hors de sa vue, et la rend quand le roi s'éloigne. Il n'y a donc jamais plus
## de monde qu'avant, et jamais deux fois la même personne.
## Certains ne marchent pas comme tout le monde : la statue vivante ne bouge pas, le voyageur reste sur son banc.
## D'autres ont leur place à eux (« poste » dans leur fiche) : le commerçant devant sa boutique, les deux pêcheurs du port.
## Ceux-là ne prennent la place de personne : ils y sont à leur heure, dès que le roi est dans le quartier.

const Rumeur := preload("res://scripts/rumeur.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Perso := preload("res://scripts/personnage.gd")
const Vie := preload("res://scripts/vie.gd")
const Relief := preload("res://scripts/relief.gd")
const Reseau := preload("res://scripts/reseau.gd")
const Effets := preload("res://scripts/effets.gd")
const Sons := preload("res://scripts/sons.gd")

## Part des passants qui sont quelqu'un, et combien au plus.
const PART := 0.4
const AU_PLUS := 24
## [vitesse, durée des pauses, gestes en attendant] de ceux qui ont leur allure à eux.
const ALLURES := {
	"bastien": [3.1, Vector2(1.5, 4.0), ["regarder_autour", "mains_hanches"]],
	"emile": [0.55, Vector2(25.0, 70.0), ["regarder_autour", "bras_croises"]],
	"achille": [0.85, Vector2(4.0, 12.0), ["expliquer", "regarder_autour"]],
	"theodule": [0.80, Vector2(4.0, 10.0), ["col", "regarder_autour"]],
	"hector": [0.90, Vector2(8.0, 25.0), ["mains_hanches", "regarder_autour", "pointer"]],
	"barnabe": [0.95, Vector2(10.0, 30.0), ["content", "regarder_autour"]],
	"clotilde": [1.0, Vector2(4.0, 12.0), ["regarder_autour"]],
	"ginette": [0.95, Vector2(5.0, 14.0), ["mains_hanches", "bras_croises", "regarder_autour"]],
	"paulette": [0.95, Vector2(5.0, 14.0), ["regarder_autour", "content"]],
	"mireille": [1.0, Vector2(8.0, 22.0), ["parler", "expliquer", "telephone"]],
	"ursule": [0.90, Vector2(8.0, 20.0), ["expliquer", "regarder_autour"]],
	"perrine": [1.25, Vector2(8.0, 18.0), ["pointer", "expliquer"]],
	"edith": [1.2, Vector2(6.0, 16.0), ["pointer", "bras_croises", "tamponner"]],
	"gontran": [1.1, Vector2(6.0, 16.0), ["saluer", "expliquer", "col"]],
	"rosalie": [1.15, Vector2(8.0, 20.0), ["selfie", "pointer", "regarder_autour"]],
	"balthazar": [1.1, Vector2(6.0, 16.0), ["pointer", "regarder_autour"]],
	"violette": [0.95, Vector2(8.0, 20.0), ["expliquer", "regarder_autour"]],
	"igor": [1.05, Vector2(8.0, 20.0), ["expliquer", "applaudir", "col"]],
	"aminata": [1.35, Vector2(3.0, 8.0), ["telephone", "regarder_autour"]],
	"karim": [1.6, Vector2(3.0, 8.0), ["telephone", "regarder_autour"]],
	"jeanne": [1.2, Vector2(6.0, 16.0), ["mains_hanches", "bras_croises"]],
	"kevin": [1.2, Vector2(5.0, 14.0), ["telephone", "content", "regarder_autour"]],
	"yuki": [1.2, Vector2(6.0, 16.0), ["selfie", "content", "regarder_autour"]],
	"leontine": [1.0, Vector2(6.0, 16.0), ["mains_hanches", "regarder_autour"]],
	"raymonde": [0.95, Vector2(8.0, 20.0), ["mains_hanches", "content", "servir"]],
	"felicie": [1.35, Vector2(6.0, 14.0), ["mains_hanches", "regarder_autour"]],
	"jeanloup": [1.05, Vector2(8.0, 20.0), ["mains_hanches", "regarder_autour", "bras_croises"]],
	"domitille": [0.95, Vector2(8.0, 20.0), ["regarder_autour", "servir"]],
	"lucien": [0.85, Vector2(12.0, 40.0), ["regarder_autour", "servir", "bras_croises"]],
	"cornelius": [1.15, Vector2(4.0, 10.0), ["col", "regarder_autour"]],
	# Ceux de la v50. Qui a sa place n'en bouge pas : seuls comptent ses gestes.
	"franky": [0.0, Vector2.ZERO, ["expliquer", "pointer", "content", "regarder_autour"]],
	"pierre": [0.0, Vector2.ZERO, ["regarder_autour", "hausser", "col"]],
	"fromagere": [0.0, Vector2.ZERO, ["servir", "mains_hanches", "saluer"]],
	"boucher": [0.0, Vector2.ZERO, ["bras_croises", "servir", "mains_hanches"]],
	"poissonniere": [0.0, Vector2.ZERO, ["servir", "saluer", "mains_hanches", "pointer"]],
	"barbier": [0.0, Vector2.ZERO, ["col", "bras_croises", "saluer"]],
	"opticienne": [0.0, Vector2.ZERO, ["regarder_autour", "pointer", "bras_croises"]],
	"cordonnier": [0.0, Vector2.ZERO, ["mains_hanches", "regarder_autour", "servir"]],
	"fripiere": [0.0, Vector2.ZERO, ["expliquer", "saluer", "content"]],
	"reparateur": [0.0, Vector2.ZERO, ["telephone", "bras_croises", "hausser"]],
	"friturier": [0.0, Vector2.ZERO, ["servir", "saluer", "mains_hanches"]],
	"caviste": [0.0, Vector2.ZERO, ["servir", "expliquer", "bras_croises"]],
	"glacier": [0.0, Vector2.ZERO, ["servir", "saluer", "content"]],
	"kiosquiere": [0.0, Vector2.ZERO, ["expliquer", "pointer", "regarder_autour"]],
	"leandre": [0.0, Vector2.ZERO, ["regarder_autour", "expliquer", "col"]],
	"bruno": [0.0, Vector2.ZERO, ["hausser", "regarder_autour", "telephone"]],
	"ziggy": [1.0, Vector2(8.0, 22.0), ["mains_hanches", "regarder_autour", "content"]],
	"zoran": [0.8, Vector2(14.0, 40.0), ["regarder_autour", "saluer"]],
	"lila": [1.45, Vector2(4.0, 10.0), ["regarder_autour", "telephone"]],
	"auguste": [0.8, Vector2(8.0, 20.0), ["regarder_autour", "col"]],
	"maite": [1.55, Vector2(3.0, 8.0), ["regarder_autour", "pointer", "mains_hanches"]],
	"flambard": [1.1, Vector2(10.0, 26.0), ["applaudir", "saluer", "content"]],
	"fernand": [0.9, Vector2(6.0, 16.0), ["bras_croises", "regarder_autour"]],
	"hortense": [0.75, Vector2(10.0, 26.0), ["regarder_autour", "servir"]],
	"louise": [0.7, Vector2(8.0, 20.0), ["pointer", "bras_croises", "expliquer"]],
	"gwenn": [1.15, Vector2(6.0, 16.0), ["mains_hanches", "regarder_autour"]],
	"rachid": [0.95, Vector2(8.0, 20.0), ["regarder_autour", "content", "pointer"]],
	"sandrine": [2.5, Vector2(2.0, 5.0), ["telephone", "regarder_autour"]],
	"margaux": [1.3, Vector2(4.0, 12.0), ["telephone", "regarder_autour", "col"]],
	"nadine": [1.0, Vector2(8.0, 22.0), ["regarder_autour", "bras_croises", "telephone"]],
	"enzo": [1.5, Vector2(4.0, 10.0), ["telephone", "content", "regarder_autour"]],
	"yvette": [0.85, Vector2(6.0, 16.0), ["content", "regarder_autour", "hausser"]],
	"prisca": [1.4, Vector2(4.0, 10.0), ["telephone", "pointer", "saluer"]],
	"jeanmi": [1.2, Vector2(4.0, 10.0), ["regarder_autour", "col", "pointer"]],
	"agnes": [1.15, Vector2(5.0, 14.0), ["pointer", "bras_croises", "expliquer"]],
	"roger": [0.75, Vector2(10.0, 30.0), ["bras_croises"]],
	"tonio": [0.95, Vector2(8.0, 20.0), ["regarder_autour", "mains_hanches", "pointer"]],
	"solene": [1.3, Vector2(4.0, 10.0), ["saluer", "regarder_autour"]],
	"georgette": [0.7, Vector2(6.0, 16.0), ["regarder_autour", "content"]],
	"jeanrene": [0.9, Vector2(6.0, 16.0), ["saluer", "reverence", "expliquer", "pointer"]],
	"bertille": [0.8, Vector2(8.0, 20.0), ["regarder_autour", "content", "expliquer"]],
	"honore": [0.9, Vector2(8.0, 20.0), ["reverence", "servir", "col"]],
	"silvere": [0.9, Vector2(6.0, 16.0), ["expliquer", "surpris", "hausser", "pointer"]],
	"octave": [0.9, Vector2(6.0, 16.0), ["regarder_autour", "col"]],
	"philomene": [0.75, Vector2(10.0, 26.0), ["regarder_autour", "content"]],
	"felix": [0.9, Vector2(8.0, 22.0), ["applaudir", "saluer", "content"]],
	"ulysse": [1.1, Vector2(5.0, 14.0), ["regarder_autour", "surpris", "pointer"]],
	"eusebe": [0.8, Vector2(8.0, 22.0), ["regarder_autour", "col"]],
	"zephirine": [0.9, Vector2(8.0, 22.0), ["servir", "saluer", "expliquer"]],
	"patricia": [0.7, Vector2(14.0, 40.0), ["regarder_autour", "content", "bras_croises"]],
	"civisme": [1.25, Vector2(5.0, 12.0), ["pointer", "mains_hanches", "siffler"]],
	"berengere": [0.85, Vector2(6.0, 16.0), ["regarder_autour", "col", "hausser"]],
	# Ceux de la v51 : d'abord ceux qui ont leur place, puis ceux qui marchent.
	"abel": [0.0, Vector2.ZERO, ["mains_dos", "saluer", "expliquer"]],
	"germaine": [0.0, Vector2.ZERO, ["hausser", "pointer", "regarder_autour"]],
	"gustave": [0.0, Vector2.ZERO, ["reverence", "hausser", "content"]],
	"camille": [0.0, Vector2.ZERO, ["regarder_autour", "hausser"]],
	"suzon": [0.0, Vector2.ZERO, ["servir", "saluer", "content", "applaudir"]],
	"leon": [0.0, Vector2.ZERO, ["reverence", "saluer"]],
	"basile": [0.0, Vector2.ZERO, ["mains_hanches", "saluer", "regarder_autour"]],
	"selim": [0.0, Vector2.ZERO, ["crier", "servir", "saluer", "pointer"]],
	"lulu": [0.0, Vector2.ZERO, ["servir", "mains_hanches", "saluer", "expliquer"]],
	"gilbert": [0.0, Vector2.ZERO, ["pointer", "hausser", "expliquer"]],
	"bebert": [0.0, Vector2.ZERO, ["pointer", "mains_hanches", "hausser", "expliquer"]],
	"arsene": [0.0, Vector2.ZERO, ["expliquer", "saluer", "pointer", "regarder_autour"]],
	"justin": [0.0, Vector2.ZERO, ["servir", "saluer", "mains_hanches"]],
	"celeste": [0.0, Vector2.ZERO, ["pointer", "regarder_autour", "bras_croises"]],
	"pharmacienne": [0.0, Vector2.ZERO, ["servir", "bras_croises", "expliquer"]],
	"coiffeuse": [0.0, Vector2.ZERO, ["mains_hanches", "saluer", "expliquer"]],
	"quincaillier": [0.0, Vector2.ZERO, ["bras_croises", "expliquer", "pointer"]],
	"patissiere": [0.0, Vector2.ZERO, ["servir", "saluer", "content"]],
	"crepiere": [0.0, Vector2.ZERO, ["servir", "mains_hanches", "saluer"]],
	"kebabier": [0.0, Vector2.ZERO, ["servir", "saluer", "crier"]],
	"buraliste": [0.0, Vector2.ZERO, ["bras_croises", "regarder_autour", "hausser"]],
	"horloger": [0.0, Vector2.ZERO, ["col", "regarder_autour", "expliquer"]],
	"merciere": [0.0, Vector2.ZERO, ["expliquer", "mains_hanches", "pointer"]],
	"tatoueuse": [0.0, Vector2.ZERO, ["bras_croises", "regarder_autour", "hausser"]],
	"luthier": [0.0, Vector2.ZERO, ["expliquer", "applaudir", "regarder_autour"]],
	"photographe": [0.0, Vector2.ZERO, ["pointer", "saluer", "expliquer"]],
	"velociste": [0.0, Vector2.ZERO, ["mains_hanches", "pointer", "hausser"]],
	"croquemort": [0.0, Vector2.ZERO, ["saluer", "reverence", "content"]],
	"jordan": [1.2, Vector2(5.0, 14.0), ["regarder_autour", "hausser", "telephone"]],
	"blanche": [0.8, Vector2(8.0, 22.0), ["regarder_autour", "mains_hanches"]],
	"mirabelle": [0.85, Vector2(8.0, 20.0), ["regarder_autour", "expliquer"]],
	"fulbert": [0.7, Vector2(6.0, 16.0), ["regarder_autour", "surpris", "pointer"]],
	"prosper": [0.9, Vector2(8.0, 20.0), ["regarder_autour", "content", "hausser"]],
	"anneke": [1.3, Vector2(4.0, 10.0), ["regarder_autour", "pointer", "saluer"]],
	"constant": [0.9, Vector2(8.0, 20.0), ["pointer", "expliquer", "col"]],
	"huguette": [0.8, Vector2(10.0, 26.0), ["regarder_autour", "pointer", "surpris"]],
	"gauvain": [1.0, Vector2(6.0, 16.0), ["reverence", "saluer", "mains_hanches"]],
	"clemence": [0.8, Vector2(10.0, 26.0), ["regarder_autour", "saluer", "mains_hanches"]],
	"marius": [0.85, Vector2(8.0, 22.0), ["content", "expliquer", "regarder_autour"]],
	"raoul": [0.9, Vector2(6.0, 16.0), ["mains_hanches", "pointer", "bras_croises"]],
	"fatou": [1.3, Vector2(4.0, 10.0), ["applaudir", "saluer", "pointer", "content"]],
	"thierry": [1.5, Vector2(4.0, 10.0), ["applaudir", "pointer", "mains_hanches"]],
	"inaya": [1.0, Vector2(10.0, 30.0), ["regarder_autour", "col"]],
	"gerard": [1.0, Vector2(6.0, 16.0), ["saluer", "regarder_autour", "hausser"]],
	"hubert": [1.1, Vector2(5.0, 14.0), ["pointer", "regarder_autour", "expliquer"]],
	"louna": [1.4, Vector2(3.0, 8.0), ["pointer", "surpris", "content"]],
	"preau": [1.0, Vector2(6.0, 16.0), ["pointer", "regarder_autour", "applaudir"]],
	"penelope": [0.8, Vector2(10.0, 26.0), ["expliquer", "regarder_autour"]],
	"come": [1.1, Vector2(6.0, 16.0), ["hausser", "regarder_autour", "pointer"]],
	"corentin": [1.25, Vector2(5.0, 14.0), ["regarder_autour", "telephone", "col"]],
	"tristan": [0.8, Vector2(6.0, 16.0), ["hausser", "telephone", "regarder_autour"]],
	"gedeon": [1.0, Vector2(6.0, 16.0), ["crier", "reverence", "saluer"]],
	"colombe": [0.75, Vector2(10.0, 26.0), ["expliquer", "parler", "saluer"]],
	"isidore": [0.9, Vector2(8.0, 20.0), ["regarder_autour", "hausser", "col"]],
	"lazare": [0.85, Vector2(8.0, 20.0), ["regarder_autour", "pointer", "surpris"]],
	"nicolas": [0.9, Vector2(6.0, 16.0), ["pointer", "expliquer", "content"]],
	"morphee": [0.55, Vector2(4.0, 12.0), ["hausser", "col"]],
	"ernestine": [1.0, Vector2(5.0, 14.0), ["pointer", "mains_hanches", "bras_croises"]],
	"casimir": [0.85, Vector2(8.0, 22.0), ["mains_dos", "tamponner", "pointer", "expliquer"]],
	"edgar": [0.8, Vector2(10.0, 28.0), ["regarder_autour", "col"]],
}
## Combien de temps on marche, en moyenne, avant de s'arrêter un peu (secondes).
const PROMENADE := 22.0
## Un seul instant d'un geste, tenu sans bouger : [geste, seconde].
const STATUES := {"placide": ["reverence", 0.62]}
const SUR_UN_BANC := ["norbert"]
## Ceux qui ont leur place : jusqu'où on les fait venir, et ceux qui y sont assis (coins.gd pose le pliant ou le cageot).
const PORTEE_POSTE := 170.0
const ASSIS := ["franky", "pierre", "bruno"]
## Ce que font, à leur place, ceux qui ne restent pas les bras ballants : Léon valse, Camille peint, Gilbert surveille.
const REPOS := {"leon": "valse", "camille": "peindre", "gilbert": "mains_dos"}
## Octave marche à reculons. Il dit que c'est le monde qui s'éloigne.
const A_RECULONS := ["octave"]
## Combien de temps celui qui reste à sa place attend, en moyenne, entre deux gestes (secondes).
const ATTENTE := 14.0
## Un ami salue le roi quand il le voit passer, mais pas à chaque pas.
const PORTEE_SALUT := 9.0
const DELAI_SALUT := 240.0
## Le but de la pelote quand le roi cherche quelqu'un : « gens:ginette ».
const CHERCHE := "gens:"
const JUMELLES := ["ginette", "paulette"]
## Celui qu'on cherche s'arrête et attend quand le roi arrive.
const PORTEE_ATTENTE := 38.0
## Assez près pour surprendre une conversation.
const PORTEE_DUO := 9.0
## Où se met celui qui vient voir quelqu'un à sa place, quand le décor commande : (devant, à droite, au-dessus du sol), en
## mètres, dans le repère de l'hôte. Devant le comptoir et pas dedans, derrière les pêcheurs et pas dans le Louet.
const VISITES := {
	"franky": Vector3(-1.5, 0.0, 0.0), "pierre": Vector3(-1.5, 0.0, 0.0), "friturier": Vector3(1.5, 0.5, 0.0), "kiosquiere": Vector3(1.35, 0.45, 0.0),
	"suzon": Vector3(1.55, -0.7, 0.0), "leon": Vector3(0.3, -1.15, 0.04), "selim": Vector3(2.05, 0.5, 0.0), "lulu": Vector3(2.2, -1.4, 0.0),
	"basile": Vector3(1.0, 1.65, 0.0), "gilbert": Vector3(-0.2, -1.2, 0.0), "camille": Vector3(0.1, -1.3, 0.0), "justin": Vector3(1.4, 0.45, 0.0),
	"arsene": Vector3(2.25, -0.35, 0.0), "abel": Vector3(1.5, 0.0, 0.0)}
## Ailleurs, on essaie dans cet ordre (devant, à droite) : en face, de biais, plus loin, sur le côté, puis tout contre la
## devanture, là où le trottoir est étroit.
const EN_FACE := [Vector2(1.3, 0.0), Vector2(1.2, 0.8), Vector2(1.2, -0.8), Vector2(1.9, 0.0), Vector2(0.5, 1.3), Vector2(0.5, -1.3), Vector2(0.0, 1.35),
	Vector2(0.0, -1.35), Vector2(2.4, 0.0)]
## Ceux qu'on ne dérange pas : sur le jeu de boule, on n'entre qu'en chaussons.
const SANS_VISITE := ["germaine", "gustave"]
## Jusqu'où deux qui ont leur place se parlent sans en bouger : de tout près, ou en se hélant d'un bout à l'autre de la placette.
const PORTEE_VOISINS := 45.0
const PORTEE_CHEZ_EUX := 70.0     # au-delà, on ne choisit pas ceux qui ont leur place : le roi ne les entendrait jamais
const SOUS_SON_NEZ := 28.0        # en deçà, pas de visite : le visiteur ne paraît qu'à plus de 25 m du roi (_recevoir)

var histoire: Node3D
var joueur: CharacterBody3D
var rumeur: Rumeur
var vie: Vie
var en_ville := {}           # habitant -> Mobile (vie.gd)
var postes: Array = []       # ceux qui ont une place à eux
var _modeles := {}           # habitant -> son modèle, demandé ou chargé
var _dans := 0.5
var _saluts := {}
var _duo: Array = []         # [celui qui commence, l'autre, ce qu'ils se disent]
var _attendus: Array = []    # les deux prochains, qu'on fait venir dans le quartier
var _patience := 0.0         # l'heure où l'on renonce à les réunir, ou à les faire entendre
var _prochain_duo := 40.0
var _visites := {}          # celui qui est venu voir quelqu'un à sa place -> celui qui le reçoit
var _derniers: Array = []   # les deux qui viennent de se parler : ils se regardent encore le temps de leurs gestes
var _revenants := {}        # ceux qui rentrent de visite et ont une place : ils la reprennent quand le roi ne la regarde pas
var _sans_trottoir := Vector3.INF      # là où deux passants n'ont pas pu se rejoindre : on y préfère les visites


func preparer(p_histoire: Node3D, p_joueur: CharacterBody3D, p_rumeur: Rumeur) -> void:
	histoire = p_histoire
	joueur = p_joueur
	rumeur = p_rumeur
	vie = histoire.principal.get_node_or_null("Vie")
	rumeur.rencontre.connect(func(c: Cerveau) -> void: _etiqueter(c.id))
	postes = rumeur.cerveaux.keys().filter(func(id: String) -> bool: return (rumeur.cerveaux[id] as Cerveau).fiche.has("poste"))


## Celui que le roi cherche : la pelote mène à lui, et la Rumeur fait en sorte qu'il soit dans son quartier.
func voulu() -> String:
	var cle := String(histoire.guide.vise.get("cle", ""))
	return cle.trim_prefix(CHERCHE) if cle.begins_with(CHERCHE) else ""


## Où trouver quelqu'un : {ou, porte, la}. « la » : c'est bien lui, et non le cœur de son quartier. Vide s'il est introuvable.
func ou_est(id: String) -> Dictionary:
	if en_ville.has(id):
		return {"ou": (en_ville[id] as Vie.Mobile).noeud.global_position, "porte": false, "la": true}
	var fiche: Dictionary = (rumeur.cerveaux[id] as Cerveau).fiche
	if fiche.has("poste"):
		return {"ou": _place(id), "porte": false, "la": true}
	var lieux: Array = fiche["lieux"]
	if lieux.is_empty():
		var porte := "porte_" + String(((histoire.donnees["pnj"] as Dictionary)[id] as Dictionary).get("piece", ""))
		if histoire.lieux.has(porte):
			return {"ou": histoire.lieux[porte], "porte": true, "la": true}
		return {"ou": (histoire.pnj[id] as Node3D).global_position, "porte": false, "la": true} if histoire.pnj.has(id) else {}
	var ici: Vector3 = histoire.guide.depart()
	var mieux := INF
	var res := {}
	for l in lieux:
		var p := Vector3(l[0], 0, l[1])
		var d := Vector2(p.x - ici.x, p.z - ici.z).length()
		if d < mieux:
			mieux = d
			# Au bord d'une rue, pas au milieu d'un pâté de maisons.
			var s := vie.sentier_pres(p)
			res = {"ou": Relief.au_sol(p) if s.is_empty() else s[0].a(s[1])[0], "porte": false, "la": false}
	return res


## De quoi lancer la pelote à sa recherche (guide.gd).
func but(id: String) -> Dictionary:
	var o := ou_est(id)
	return {"cle": CHERCHE + id, "nom": Repliques.majuscule(rumeur.nom_de(rumeur.cerveaux[id])), "ou": o["ou"], "icone": "parler", "porte": o["porte"]}


func combien() -> int:
	return mini(int(float(histoire.principal.reglages.get("passants", 0)) * PART), AU_PLUS)


## Les habitants à moins de `rayon` mètres du roi.
func pres(rayon: float) -> Array:
	return en_ville.keys().filter(func(id: String) -> bool:
		var m: Vie.Mobile = en_ville[id]
		return m.noeud.visible and m.noeud.global_position.distance_to(joueur.global_position) < rayon)


## À quelle hauteur sont ses yeux, pour le cadre de la conversation.
func yeux(m: Object) -> float:
	var haut := minf(Effets.hauteur(m.modele) * m.modele.scale.y, 1.75)
	return haut - (0.55 if m.habitant in SUR_UN_BANC or m.habitant in ASSIS else 0.12)


## « à Ginette », « au joueur de tuba ».
func a_qui(id: String) -> String:
	var c: Cerveau = rumeur.cerveaux[id]
	var qui := String(c.fiche["court" if rumeur.connus.has(id) else "allure"])
	return "au " + qui.substr(3) if qui.begins_with("le ") else "à " + qui


func _process(delta: float) -> void:
	if vie == null or not histoire.pret:
		return
	for id in A_RECULONS:
		if en_ville.has(id):
			# Il marche le dos devant, et se retourne pour parler : il est poli.
			var m: Vie.Mobile = en_ville[id]
			m.modele.rotation.y = lerp_angle(m.modele.rotation.y, 0.0 if m.pause > 0.0 or m.parle_au_roi or m.immobile else PI, 1.0 - exp(-delta * 6.0))
	_dans -= delta
	if _dans > 0.0:
		return
	_dans = 0.5
	if not Relief.dehors(joueur.global_position):
		return
	_relever()
	_flaner()
	if not histoire.occupe():
		_saluer()
		_ecouter()


# --- Qui est là ? -------------------------------------------------------------------------------------

func _relever() -> void:
	var portee: float = vie.call("_portee")
	for id in _visites.keys():
		# Sa visite faite, il s'en va dès que le roi a le dos tourné.
		if en_ville.has(id) and not _en_duo(id) and _loin_des_yeux(en_ville[id]):
			_partir(id)
	for id in en_ville.keys():
		var m: Vie.Mobile = en_ville[id]
		if not id in postes and not m.parle_au_roi and m.noeud.global_position.distance_to(joueur.global_position) > portee * 1.15 + 25.0:
			_partir(id)
	var nuit: bool = int(histoire.principal.ambiance) == 2
	_tenir_les_postes(nuit)
	var liste := rumeur.qui_croiser(joueur.global_position, nuit, portee * 0.9, combien(), en_ville.keys(), [voulu()] + _a_faire_venir())
	for id in en_ville.keys():
		var m: Vie.Mobile = en_ville[id]
		if not id in postes and not id in liste and not m.parle_au_roi and not _en_duo(id) and m.noeud.global_position.distance_to(joueur.global_position) > 45.0 and not vie.call("_visible", m.noeud.global_position):
			_partir(id)
	# Celui qui n'est plus de la liste reste tant qu'on le voit : sa place n'est pas encore libre.
	var pleine: bool = en_ville.keys().filter(func(id: String) -> bool: return not id in postes).size() >= combien()
	for id in liste:
		if en_ville.has(id) or not _modele_pret(id) or pleine and not (id == voulu() or id in _attendus):
			continue
		if _arriver(id):
			return           # un seul à la fois : la foule change sans qu'on le voie, et sans à-coup


## Les deux d'un aparté prévu, qu'on fait marcher jusqu'au quartier. Pour une visite, personne : celui qui a sa place y est
## déjà, et l'autre arrive tout droit devant lui (_recevoir).
func _a_faire_venir() -> Array:
	return [] if _attendus.size() > 3 and not (_attendus[3] as Array).is_empty() else _attendus.slice(0, 2)


## Le modèle se charge à côté du jeu ; vrai quand il est là.
func _modele_pret(id: String) -> bool:
	var chemin := Perso.DOSSIER + "gens_%s.glb" % id
	if not _modeles.has(id):
		_modeles[id] = null
		ResourceLoader.load_threaded_request(chemin)
	if _modeles[id] == null and ResourceLoader.load_threaded_get_status(chemin) == ResourceLoader.THREAD_LOAD_LOADED:
		_modeles[id] = ResourceLoader.load_threaded_get(chemin)
	return _modeles[id] != null


## Un passant que personne ne regarde devient cet habitant, dans un de ses quartiers.
func _arriver(id: String) -> bool:
	var m := _un_passant()
	if m == null:
		return false
	var place := _un_banc(id) if id in SUR_UN_BANC else _un_trottoir(id)
	if place.is_empty() or not _incarner(m, id):
		return false
	if id in SUR_UN_BANC:
		_asseoir(m, place)
		_etiqueter(id)
		return true
	_son_allure(m, id)
	vie.placer(m, place[0], place[1])
	if STATUES.has(id):
		_figer(m, id)
	_etiqueter(id)
	return true


## Ce passant prend le corps et le nom de cet habitant.
func _incarner(m: Vie.Mobile, id: String) -> bool:
	if not vie.incarner(m, id):
		return false
	m.enfant = id in rumeur.textes["mineurs"]
	en_ville[id] = m
	Perso.nommer(m.modele, (rumeur.cerveaux[id] as Cerveau).nom(), true)
	return true


## Son pas, ses pauses et ses manies.
func _son_allure(m: Vie.Mobile, id: String) -> void:
	var allure: Array = ALLURES.get(id, [1.1, Vector2(3.0, 9.0), []])
	m.vitesse = allure[0]
	m.repos = allure[1]
	m.tics = PackedStringArray(allure[2])
	m.decalage = randf_range(-0.9, 0.9)


func _partir(id: String) -> void:
	var m: Vie.Mobile = en_ville[id]
	en_ville.erase(id)
	_modeles.erase(id)
	if _visites.has(id) and id in postes:
		_revenants[id] = true
	_visites.erase(id)
	if _en_duo(id):
		_separer()
	if m.ordinaire.is_empty():
		vie.retirer(m)           # il avait sa place à lui : il n'était le passant de personne
	else:
		vie.redevenir_passant(m)
	# Celui qu'il recevait ne reste pas planté devant une place vide.
	for visiteur in _visites.keys():
		if _visites.get(visiteur, "") == id and en_ville.has(visiteur):
			_partir(visiteur)


# --- Ceux qui ont leur place ------------------------------------------------------------------------------

## La place de celui qui en a une (pour la carte du roi).
func place_de(id: String) -> Vector3:
	return _place(id)


func _place(id: String) -> Vector3:
	var p: Dictionary = (rumeur.cerveaux[id] as Cerveau).fiche["poste"]
	# « haut » : il est debout sur un plancher (la piste de danse, la dalle du jeu de boule), pas dans l'herbe.
	return Relief.au_sol(Vector3(float(p["x"]), 0, float(p["z"])), float(p.get("haut", 0.0)))


## Chacun est à sa place quand le roi est dans le quartier, à son heure ; celui qu'il cherche l'y attend à toute heure.
func _tenir_les_postes(nuit: bool) -> void:
	var cherche := voulu()
	for id in postes:
		var c: Cerveau = rumeur.cerveaux[id]
		var p: Dictionary = c.fiche["poste"]
		var loin := Vector2(float(p["x"]) - joueur.global_position.x, float(p["z"]) - joueur.global_position.z).length()
		var son_heure: bool = id == cherche or c.fiche["heures"] != ("jour" if nuit else "nuit")
		if _visites.has(id):
			continue         # il est allé voir quelqu'un : sa place l'attend
		if en_ville.has(id):
			var m: Vie.Mobile = en_ville[id]
			# L'heure passée, il attend que le roi ait le dos tourné pour plier boutique.
			if not m.parle_au_roi and (loin > PORTEE_POSTE + 40.0 or (not son_heure and loin > 45.0 and not vie.call("_visible", m.noeud.global_position))):
				_partir(id)
		elif son_heure and loin < PORTEE_POSTE and _modele_pret(id):
			if _revenants.has(id) and loin < 60.0 and not _cache(_place(id)):
				continue     # de retour de visite : il ne reparaît pas sous les yeux du roi
			_revenants.erase(id)
			_prendre_sa_place(id)
			return           # un seul à la fois, comme pour les autres


func _prendre_sa_place(id: String) -> void:
	var c: Cerveau = rumeur.cerveaux[id]
	var m := vie.poster(id, _place(id), float(c.fiche["poste"]["angle"]))
	if m == null:
		return
	m.enfant = id in rumeur.textes["mineurs"]
	en_ville[id] = m
	Perso.nommer(m.modele, c.nom(), true)
	var gestes: Array = (ALLURES.get(id, [0.0, Vector2.ZERO, []]) as Array)[2]
	if id in ASSIS:
		m.modele.set_meta("repos", "assis")
		Perso.tenir(m.modele, "assis", 0.0)
		gestes = gestes.map(func(g: String) -> String: return Perso.geste_assis(m.modele, g)).filter(func(g: String) -> bool: return g != "")
	elif REPOS.has(id):
		m.modele.set_meta("repos", REPOS[id])
		Perso.tenir(m.modele, REPOS[id], 0.0)
	m.tics = PackedStringArray(gestes)
	_etiqueter(id)


## Debout à sa place ou en visite, on se tourne vers qui vous parle ; assis, on reste comme on est.
func se_tourne(m: Object) -> bool:
	return (m.habitant in postes and not m.habitant in ASSIS) or _visites.has(m.habitant)


## Qui reste à sa place n'est pas de bois : un geste de temps en temps, puis il reprend sa pose et regarde de nouveau la rue.
## Pendant un aparté, il regarde celui à qui il parle ; et celui qui est venu le voir ne le quitte pas des yeux.
func _s_occuper(id: String, m: Vie.Mobile) -> void:
	if se_tourne(m):
		var autre := _vis_a_vis(id, m)
		if autre != null:
			m.vers = autre.noeud.position
		elif id in postes:
			var angle := float((rumeur.cerveaux[id] as Cerveau).fiche["poste"]["angle"])
			m.vers = m.noeud.position + Vector3(-sin(angle), 0, -cos(angle)) * 3.0
	if m.pause > 0.0:
		return
	if m.geste != "":
		m.geste = ""
		Perso.animer(m.modele, 0.0)
	elif not m.tics.is_empty() and randf() < 0.5 / ATTENTE:
		m.pause = randf_range(3.0, 6.0)
		m.geste = m.tics[randi() % m.tics.size()]


## Celui qu'il regarde : l'autre, pendant un aparté et tant qu'il en fait encore les gestes ; son hôte, s'il est en visite.
func _vis_a_vis(id: String, m: Vie.Mobile) -> Vie.Mobile:
	var paire: Array = _duo if _en_duo(id) else (_derniers if id in _derniers and m.pause > 0.0 else [])
	var autre: String = _visites.get(id, "")
	if not paire.is_empty():
		autre = paire[1] if paire[0] == id else paire[0]
	return en_ville.get(autre)


## Un passant sans histoire, loin des yeux du roi.
func _un_passant() -> Vie.Mobile:
	var choix: Vie.Mobile = null
	var mieux := 30.0
	for m: Vie.Mobile in vie.mobiles:
		if m.sorte != "passant" or m.modele == null or m.enfant or m.habitant != "" or not m.tics.is_empty() or not m.noeud.visible or m.geste == "assomme" or histoire.survie.trafic.est_client(m):
			continue
		var d := m.noeud.global_position.distance_to(joueur.global_position)
		if d > mieux and not vie.call("_visible", m.noeud.global_position):
			mieux = d
			choix = m
	return choix


## Un bout de trottoir dans un de ses quartiers, hors de la vue du roi : [chemin, distance], ou rien.
func _un_trottoir(id: String) -> Array:
	var lieux: Array = (rumeur.cerveaux[id] as Cerveau).fiche["lieux"]
	var portee: float = vie.call("_portee")
	for essai in 14:
		var l: Array = lieux.pick_random()
		var a := randf() * TAU
		var p := Vector3(l[0], 0, l[1]) + Vector3(cos(a), 0, sin(a)) * float(l[2]) * sqrt(randf())
		var s := vie.sentier_pres(p)
		if s.is_empty():
			continue
		var ou: Vector3 = s[0].a(s[1])[0]
		var d := ou.distance_to(joueur.global_position)
		if d > 18.0 and d < portee and not vie.call("_visible", ou):
			return s
	return []


# --- Ceux qui ne marchent pas -----------------------------------------------------------------------------

func _figer(m: Vie.Mobile, id: String) -> void:
	m.immobile = true
	m.vers = Vector3.INF
	var anim := Perso.lecteur(m.modele)
	var pose: Array = STATUES[id]
	if anim and anim.has_animation(pose[0]):
		anim.play(pose[0])
		anim.seek(pose[1], true)
		anim.pause()


## Un banc de son quartier, que personne ne regarde : [place, angle], ou rien.
func _un_banc(id: String) -> Array:
	var choix := []
	for l in (rumeur.cerveaux[id] as Cerveau).fiche["lieux"]:
		for b in histoire.objets_pres("banc", Vector3(l[0], 0, l[1]), float(l[2])):
			var d: float = (b[0] as Vector3).distance_to(joueur.global_position)
			if d > 18.0 and d < float(vie.call("_portee")) and not vie.call("_visible", b[0]):
				choix.append(b)
	return [] if choix.is_empty() else choix.pick_random()


func _asseoir(m: Vie.Mobile, banc: Array) -> void:
	var face := Basis(Vector3.UP, -float(banc[1])) * Vector3(0, 0, 1)
	m.immobile = true
	m.vers = Vector3.INF
	m.noeud.global_position = (banc[0] as Vector3) + face * 0.2
	m.noeud.rotation.y = atan2(-face.x, -face.z)
	m.corps.global_position = m.noeud.global_position
	m.modele.position.y = -ASSISE
	m.modele.set_meta("repos", "assis")
	Perso.tenir(m.modele, "assis", 0.0)


## De combien descend quelqu'un qui s'assoit sur un banc.
const ASSISE := 0.02


# --- Ce qu'on voit d'eux ----------------------------------------------------------------------------------

## Le nom de ceux que l'on connaît flotte au-dessus d'eux, comme pour les personnages de l'histoire.
func _etiqueter(id: String) -> void:
	if not en_ville.has(id) or not rumeur.connus.has(id):
		return
	var m: Vie.Mobile = en_ville[id]
	if m.modele.has_node("Nom"):
		return
	var l := Label3D.new()
	l.name = "Nom"
	l.text = (rumeur.cerveaux[id] as Cerveau).nom()
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.font_size = 40
	l.outline_size = 10
	l.pixel_size = 0.004
	l.modulate = Color(1.0, 0.95, 0.7)
	l.outline_modulate = Color(0.18, 0.12, 0.3)
	l.position.y = Effets.hauteur(m.modele) + 0.30
	l.visibility_range_end = 15.0
	l.visible = not m.parle_au_roi
	m.modele.add_child(l)


## Pendant la conversation, son nom est déjà sur la bulle.
func montrer_le_nom(m: Object, oui: bool) -> void:
	if m.modele.has_node("Nom"):
		(m.modele.get_node("Nom") as Label3D).visible = oui


## Chacun s'arrête de temps en temps, là où il est, et fait ce qu'il fait toujours. La statue, elle, reprend la pose.
func _flaner() -> void:
	var cherche := voulu()
	for id in en_ville:
		var m: Vie.Mobile = en_ville[id]
		if m.parle_au_roi:
			continue
		if id == cherche and not m.immobile and m.noeud.global_position.distance_to(joueur.global_position) < PORTEE_ATTENTE:
			m.pause = maxf(m.pause, 2.0)
			m.vers = joueur.global_position
			continue
		if id in postes or _visites.has(id):
			_s_occuper(id, m)
		elif m.immobile:
			if STATUES.has(id) and Perso.lecteur(m.modele).is_playing():
				_figer(m, id)
		elif m.pause <= 0.0 and not m.tics.is_empty() and randf() < 0.5 / PROMENADE:
			m.pause = randf_range(m.repos.x, m.repos.y)
			m.geste = m.tics[randi() % m.tics.size()]


## Un ami s'arrête et salue ; quelqu'un de fâché regarde ailleurs.
func _saluer() -> void:
	for id in pres(PORTEE_SALUT):
		var m: Vie.Mobile = en_ville[id]
		var c: Cerveau = rumeur.cerveaux[id]
		if m.pause > 0.0 or _en_duo(id) or Cerveau.heure() - maxf(float(_saluts.get(id, -INF)), c.vue) < DELAI_SALUT:
			continue
		if c.degre() >= Cerveau.COPAIN:
			_saluts[id] = Cerveau.heure()
			if id in postes or _visites.has(id):
				m.pause = 2.4
				m.geste = _son_geste(m, "saluer")
			elif not m.immobile:
				m.pause = 2.4
				m.geste = "saluer"
				m.vers = joueur.global_position
			Effets.signe(m.modele, "note", 1.6)
			Perso.emotion(m.modele, "joie", 3.0)
		elif c.degre() == Cerveau.FACHE:
			_saluts[id] = Cerveau.heure()
			Effets.signe(m.modele, "veine", 1.6)
			Perso.emotion(m.modele, "colere", 3.0)


# --- Les conversations des autres ----------------------------------------------------------------------------

func _en_duo(id: String) -> bool:
	return not _duo.is_empty() and id in [_duo[0], _duo[1]]


## Deux habitants qui se connaissent s'arrêtent l'un en face de l'autre. Le roi qui passe les entend.
func _ecouter() -> void:
	if _duo.is_empty():
		if Cerveau.heure() > _prochain_duo:
			_reunir()
		return
	var a: Vie.Mobile = en_ville.get(_duo[0])
	var b: Vie.Mobile = en_ville.get(_duo[1])
	if a == null or b == null:
		_separer()
		return
	# Deux voisins qui se hèlent d'un étal à l'autre : on les entend près de l'un comme près de l'autre.
	var d := minf(a.noeud.global_position.distance_to(joueur.global_position), b.noeud.global_position.distance_to(joueur.global_position))
	if d > 130.0 or (d > 30.0 and Cerveau.heure() > _patience and _cache(a.noeud.global_position)):
		_separer()
	elif d < PORTEE_DUO and not Sons.parle():
		var x: Dictionary = _duo[2]
		var ca: Cerveau = rumeur.cerveaux[_duo[0]]
		var cb: Cerveau = rumeur.cerveaux[_duo[1]]
		ca.retenir(x["soi"])
		cb.retenir(x["autre"])
		histoire.annoncer("%s : « %s »\n%s : « %s »" % [_nom(ca), x["soi"], _nom(cb), x["autre"]], 8.0, [[ca.nom(), x["soi"], ca.id], [cb.nom(), x["autre"], cb.id]])
		a.geste = _son_geste(a, "parler")
		b.geste = _son_geste(b, "expliquer")
		_separer(9.0)


func _nom(c: Cerveau) -> String:
	return Repliques.majuscule(rumeur.nom_de(c))


## On choisit d'abord deux personnes d'ici, on les fait venir, puis on les pose face à face sur le chemin du roi.
func _reunir() -> void:
	if _attendus.is_empty() or Cerveau.heure() > _patience:
		# Deux passants qu'on n'a pas su réunir, faute d'un trottoir à l'abri des regards (au bord de la Loire, dans un pré) :
		# dans ce coin-là, on pense d'abord à ceux qui ont leur place. Eux n'ont pas besoin de trottoir.
		if _attendus.size() > 3 and (_attendus[3] as Array).is_empty() and not _attendus[0] in postes:
			_sans_trottoir = joueur.global_position
		_attendus = _une_paire(_sans_trottoir.distance_to(joueur.global_position) < 80.0)
		_patience = Cerveau.heure() + 45.0
		if _attendus.is_empty():
			_prochain_duo = Cerveau.heure() + 30.0
		return
	var a: Vie.Mobile = en_ville.get(_attendus[0])
	var b: Vie.Mobile = en_ville.get(_attendus[1])
	var roles: Array = _attendus[3] if _attendus.size() > 3 else []
	if not roles.is_empty():
		_recevoir(roles[0], roles[1])
		return
	if a != null and b != null and _attendus[0] in postes:
		# Deux voisins : ils se parlent d'où ils sont, de tout près ou en se hélant.
		for m: Vie.Mobile in [a, b]:
			m.pause = 100000.0
		a.geste = _son_geste(a, "parler")
		b.geste = _son_geste(b, "regarder_autour")
		_duo = _attendus
		_attendus = []
		_patience = Cerveau.heure() + 90.0
		return
	if a == null or b == null or not _loin_des_yeux(a) or not _loin_des_yeux(b):
		return
	var s := _sur_son_chemin()
	if s.is_empty():
		return
	vie.placer(a, s[0], s[1])
	vie.placer(b, s[0], clampf(float(s[1]) + 1.15, 0.5, s[0].longueur - 0.5))
	for m: Vie.Mobile in [a, b]:
		m.pause = 100000.0
	a.geste = "parler"
	b.geste = "mains_hanches"
	b.noeud.global_position = a.noeud.global_position + (b.noeud.global_position - a.noeud.global_position).limit_length(1.15)
	b.corps.global_position = b.noeud.global_position
	a.vers = b.noeud.global_position
	b.vers = a.noeud.global_position
	_duo = _attendus
	_attendus = []
	_patience = Cerveau.heure() + 90.0


## Deux habitants de ce quartier qui ont encore quelque chose à se dire : [l'un, l'autre, leurs répliques], ou rien.
## `plutot_chez_lui` : de préférence une paire où l'un des deux a sa place (une visite, ou deux voisins).
func _une_paire(plutot_chez_lui := false) -> Array:
	var nuit: bool = int(histoire.principal.ambiance) == 2
	var ici := rumeur.cerveaux.keys().filter(func(id: String) -> bool:
		return not STATUES.has(id) and not id in SUR_UN_BANC and rumeur.loin_de(rumeur.cerveaux[id], joueur.global_position, nuit) < 60.0)
	var choix := []
	var mieux := 0.0
	for id in rumeur.cerveaux:
		var c: Cerveau = rumeur.cerveaux[id]
		for x in c.dit["apartes"]:
			var autre: String = x["avec"]
			if id in JUMELLES and autre in JUMELLES and rumeur.nouvelles.has("jumelles"):
				continue         # le roi les a réconciliées
			var roles := _roles(id, autre, ici)
			# Qui a sa place n'en bouge pas : trop loin, le roi ne passerait jamais par là. Et personne ne vient se planter
			# sous son nez : s'il est déjà devant l'étal, on attendrait pour rien qu'il s'en aille.
			if not roles.is_empty():
				var d := _jusque_chez(roles[0])
				if d > PORTEE_CHEZ_EUX or d < SOUS_SON_NEZ:
					continue
			elif maxf(_jusque_chez(id), _jusque_chez(autre)) > PORTEE_CHEZ_EUX:
				continue
			var possible: bool = _visite_possible(roles, ici, nuit) if not roles.is_empty() else (id in ici and autre in ici and _peuvent_se_parler(id, autre))
			if possible and c.inedit([x["soi"]]):
				# De préférence des gens déjà dans la rue.
				var note := randf() + (0.6 if en_ville.has(id) else 0.0) + (0.6 if en_ville.has(autre) else 0.0)
				if plutot_chez_lui and (not roles.is_empty() or id in postes):
					note += 2.0
				if note > mieux:
					mieux = note
					choix = [id, autre, x, roles]
	return choix


## La distance du roi à la place de celui-là. Zéro s'il n'en a pas : un passant vient où l'on veut.
func _jusque_chez(id: String) -> float:
	if not id in postes:
		return 0.0
	var p: Dictionary = (rumeur.cerveaux[id] as Cerveau).fiche["poste"]
	return Vector2(float(p["x"]) - joueur.global_position.x, float(p["z"]) - joueur.global_position.z).length()


## Deux passants se rejoignent où l'on veut ; deux qui ont leur place se parlent sans en bouger, s'ils sont voisins.
## Tout le reste est une visite (_roles, _visite_possible).
func _peuvent_se_parler(a: String, b: String) -> bool:
	if not a in postes and not b in postes:
		return true
	return a in postes and b in postes and _place(a).distance_to(_place(b)) < PORTEE_VOISINS


## Si a et b ne peuvent se parler qu'en visite : [celui qui reçoit, celui qui vient] ; sinon rien. Qui a sa place reçoit
## qui n'en a pas. Entre deux qui ont la leur, trop loin pour se héler, celui qui est à la sienne reçoit l'autre.
func _roles(a: String, b: String, ici: Array) -> Array:
	if a in postes and b in postes:
		if _place(a).distance_to(_place(b)) < PORTEE_VOISINS or (a in ici) == (b in ici):
			return []
		return [a, b] if a in ici else [b, a]
	if a in postes or b in postes:
		return [a, b] if a in postes else [b, a]
	return []


## Le second peut-il venir voir le premier ? L'hôte doit être à sa place, à son heure. Le visiteur, lui, vient de loin
## s'il le faut, et à toute heure s'il est grand ; mais pas s'il tient sa propre boutique en ce moment.
func _visite_possible(roles: Array, ici: Array, nuit: bool) -> bool:
	var hote: String = roles[0]
	var visiteur: String = roles[1]
	if not hote in ici or hote in SANS_VISITE or _visites.has(visiteur) or _visites.has(hote) or hote in _visites.values():
		return false
	var c: Cerveau = rumeur.cerveaux[visiteur]
	if (c.fiche["lieux"] as Array).is_empty() or STATUES.has(visiteur) or visiteur in ASSIS or (visiteur in postes and en_ville.has(visiteur)):
		return false         # ceux de l'histoire ne quittent pas leur comptoir, ni la statue son socle, ni Bruno son cageot
	return not visiteur in rumeur.textes["mineurs"] or c.fiche["heures"] != ("jour" if nuit else "nuit")


## Un passant vient voir celui qui a sa place : il se plante devant lui pendant que le roi regarde ailleurs, et y reste
## tant qu'on le voit (_relever le fait repartir).
func _recevoir(hote: String, visiteur: String) -> void:
	var h: Vie.Mobile = en_ville.get(hote)
	if h == null or h.parle_au_roi:
		return
	var ou := _ou_recevoir(hote)
	if not ou.is_finite():
		_attendus = []           # pas la place aujourd'hui : on pensera à d'autres
		return
	if ou.distance_to(joueur.global_position) < 25.0 or not _cache(ou):
		return
	var v: Vie.Mobile = en_ville.get(visiteur)
	if v != null and visiteur in postes:
		_attendus = []           # il a repris sa place entre-temps : il ne la quitte pas
		return
	if v != null and not _loin_des_yeux(v):
		return
	if v == null:
		if not _modele_pret(visiteur):
			return
		v = _un_passant()
		if v == null or not _incarner(v, visiteur):
			return
		_son_allure(v, visiteur)
		_etiqueter(visiteur)
	elif v.immobile:
		# Il était sur son banc : il s'est levé pour venir.
		v.modele.position.y = 0.0
		v.modele.remove_meta("repos")
	_visites[visiteur] = hote
	v.immobile = true
	v.ecart = 0.0
	v.noeud.global_position = ou + Vector3(0, Vie.PIED, 0)
	var vers_lui := h.noeud.global_position - ou
	v.noeud.rotation.y = atan2(-vers_lui.x, -vers_lui.z)
	v.corps.global_position = v.noeud.global_position
	v.vers = h.noeud.global_position
	for m: Vie.Mobile in [h, v]:
		m.pause = 100000.0
	var premier: Vie.Mobile = en_ville[_attendus[0]]
	var second: Vie.Mobile = en_ville[_attendus[1]]
	premier.geste = _son_geste(premier, "parler")
	second.geste = _son_geste(second, "mains_hanches")
	_duo = _attendus
	_attendus = []
	_patience = Cerveau.heure() + 90.0


## Là où se tient celui qui vient voir `hote` : en face de lui, les pieds au sec, hors de la chaussée et de tout ce qui est
## solide. Rien de fini quand il n'y a pas la place.
func _ou_recevoir(hote: String) -> Vector3:
	var p: Dictionary = (rumeur.cerveaux[hote] as Cerveau).fiche["poste"]
	var a := float(p["angle"])
	var ici := Vector3(float(p["x"]), 0, float(p["z"]))
	var devant := Vector3(-sin(a), 0, -cos(a))
	var droite := Vector3(cos(a), 0, -sin(a))
	if VISITES.has(hote):
		var v: Vector3 = VISITES[hote]
		return Relief.au_sol(ici + devant * v.x + droite * v.y, v.z)
	var sol := Relief.hauteur(ici.x, ici.z)
	for e: Vector2 in EN_FACE:
		var q := Relief.au_sol(ici + devant * e.x + droite * e.y)
		var plan := Vector2(q.x, q.z)
		# À côté de lui, on est sur le même trottoir que lui ; plus avant, il faut regarder où passent les voitures et le tram.
		var au_bord: bool = e.x > 0.1 and (Reseau.sur_la_chaussee(plan, 0.3, false) or float(histoire.call("_distance_lignes", plan, "tram")) < 2.6)
		if absf(q.y - sol) < 0.3 and not au_bord and float(histoire.peche.rive(q.x, q.z)) < -0.6 and joueur.call("_place_libre", q):
			return q
	return Vector3.INF


## Le geste de quelqu'un d'assis se fait assis. Le même, debout chez un autre, le fait comme tout le monde.
func _son_geste(m: Vie.Mobile, geste: String) -> String:
	return Perso.geste_assis(m.modele, geste) if String(m.modele.get_meta("repos", "")) == "assis" else geste


func _loin_des_yeux(m: Vie.Mobile) -> bool:
	return not m.parle_au_roi and m.noeud.global_position.distance_to(joueur.global_position) > 25.0 and _cache(m.noeud.global_position)


## Hors du cadre, ou derrière un mur.
func _cache(p: Vector3) -> bool:
	if not vie.call("_visible", p):
		return true
	var espace := joueur.get_world_3d().direct_space_state
	var oeil := get_viewport().get_camera_3d().global_position
	for haut in [0.4, 1.9]:
		var rayon := PhysicsRayQueryParameters3D.create(oeil, p + Vector3(0, haut, 0), 1, [joueur.get_rid()])
		var touche := espace.intersect_ray(rayon)
		if touche.is_empty() or (touche["position"] as Vector3).distance_to(p) < 3.0:
			return false
	return true


## Un bout de trottoir tout près, de préférence là où va le roi, et qu'il ne voit pas encore : [chemin, distance], ou rien.
func _sur_son_chemin() -> Array:
	var ici := joueur.global_position
	var cap := Vector3(joueur.velocity.x, 0, joueur.velocity.z)
	if cap.length() < 0.5:
		cap = -get_viewport().get_camera_3d().global_basis.z
	cap = Vector3(cap.x, 0, cap.z).normalized()
	var choix := []
	var mieux := -INF
	for essai in 16:
		var a := randf() * TAU
		var s := vie.sentier_pres(ici + Vector3(cos(a), 0, sin(a)) * randf_range(22.0, 60.0))
		if s.is_empty():
			continue
		var ou: Vector3 = s[0].a(s[1])[0]
		var d := ou.distance_to(ici)
		if d < 20.0 or d > 75.0:
			continue
		var note := (ou - ici).normalized().dot(cap) - d * 0.01
		if note > mieux and _cache(ou):
			mieux = note
			choix = s
	return choix


func _separer(dans := 0.0) -> void:
	for id in [_duo[0], _duo[1]]:
		if en_ville.has(id):
			en_ville[id].pause = dans
	_derniers = [_duo[0], _duo[1]] if dans > 0.0 else []
	_duo = []
	_prochain_duo = Cerveau.heure() + randf_range(70.0, 140.0)
