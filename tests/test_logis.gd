extends RefCounted
## Tests des invitations (v42) : les huit soirées jouées de bout en bout, la vie chez les amis du roi, et les petits jeux.
## Appelé par test_auto.gd avec --logis-seuls ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=donnees,portes,invitation,soirees,vivre,jeux,sauvegarde --maisons=raymonde,hector… : seulement celles-là.

const Cerveau := preload("res://scripts/cerveau.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Causerie := preload("res://scripts/causerie.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Logis := preload("res://scripts/logis.gd")
const Services := preload("res://scripts/services.gd")
const Interieurs := preload("res://scripts/interieurs.gd")
const Sons := preload("res://scripts/sons.gd")
const Relief := preload("res://scripts/relief.gd")
const JeuBarre := preload("res://scripts/jeu_barre.gd")
const JeuRythme := preload("res://scripts/jeu_rythme.gd")
const JeuDe := preload("res://scripts/jeu_de.gd")
const JeuPigeons := preload("res://scripts/jeu_pigeons.gd")
## Le temps qu'il faut à quelqu'un pour réagir à ce qu'il voit.
const REFLEXE := 0.25
const JEUX := ["barre", "rythme", "de", "pigeons"]
## « place table » : tout le monde retrouve sa place ordinaire.
const CHACUN_CHEZ_SOI := ["table", "jury", "equipage"]

var t: Node             # test_auto.gd
var h: Node3D           # l'histoire
var l: Logis
var r: Rumeur
var s: CanvasLayer      # la survie
var joueur: CharacterBody3D
var maisons := []
var dites := {}


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	l = h.logis
	r = h.rumeur
	s = h.survie
	joueur = h.joueur
	seed(1456)
	Interieurs.desactive = false
	maisons = Logis.textes().keys()
	var parties := {"donnees": _donnees, "portes": _portes, "invitation": _invitation, "soirees": _soirees, "vivre": _vivre, "jeux": _jeux, "sauvegarde": _sauvegarde}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
		if a.begins_with("--maisons="):
			maisons = Array(a.trim_prefix("--maisons=").split(","))
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await (parties[nom] as Callable).call()
			print("logis : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

func _verifier(vrai: bool, mot: String) -> void:
	t._verifier(vrai, mot)


func _images(n: int) -> void:
	for f in n:
		await t.get_tree().process_frame


## Attend que ce soit vrai, `s` secondes de jeu au plus. Les modèles se chargent en vraies secondes.
func _jusqua(quoi: Callable, secondes := 20.0) -> bool:
	for f in int(secondes * 60.0):
		if quoi.call():
			return true
		if f % 4 == 0:
			OS.delay_msec(1)
		await t.get_tree().process_frame
	return false


var _vu := []               # ce que le joueur a vu, et quand : il réagit avec un temps de retard
var _presse := {}


## Joue une image du petit jeu en cours, à la place du joueur. `adresse` : 1, un bon joueur, avec ses réflexes ; 0, les
## mains dans les poches.
func _piloter(adresse := 1.0) -> void:
	var j: Node = l.services._jeu
	if j == null or adresse <= 0.0 and not (j is JeuDe or j is JeuPigeons):
		return
	if j is JeuDe:
		if (j as JeuDe).temps > 1.0:
			(j as JeuDe).appuye()
	elif j is JeuPigeons:
		for ou in JeuPigeons.ENDROITS:
			var id := "logis_lucien_" + String(ou)
			if (h.pnj[id] as Node3D).visible and not l.services._jeu._fini:
				l.agir(id)
				break
	elif j is JeuRythme:
		var p: Control = (j as JeuRythme)._portee
		for d in p.lumieres:
			if d["etat"] == 0 and not _presse.has(d["a"]):
				_presse[d["a"]] = float(d["a"]) + randfn(0.0, 0.05)
			if d["etat"] == 0 and p.temps >= float(_presse[d["a"]]):
				(j as JeuRythme).appuye()
				break
	elif j is JeuBarre:
		var c: Control = (j as JeuBarre)._carte
		var ici: float = c.fait + 80.0
		# Il vise le milieu de l'eau, et il sait que le bateau glisse encore un peu quand on relâche.
		_vu.append((c._bord(c._gauche, ici) + c._bord(c._droite, ici)) * 0.5 - c.x - 0.30 * float((j as JeuBarre)._vx))
		if _vu.size() > int(REFLEXE * 60.0):
			var ecart: float = _vu.pop_front()
			Input.action_release("gauche")
			Input.action_release("droite")
			if absf(ecart) > 9.0:                   # au clavier : tout ou rien
				Input.action_press("droite" if ecart > 0.0 else "gauche")


func _lacher_les_touches() -> void:
	_vu.clear()
	_presse.clear()
	Input.action_release("gauche")
	Input.action_release("droite")


func _passer(secondes: float) -> void:
	Chronique.compte["duree"] = Cerveau.heure() + secondes


func _table_rase() -> void:
	r.charger({})
	l.charger({})
	Repliques.charger({})
	h.entendus = {}
	s.sac = {}
	s.argent = 5000
	s.faim = 60.0
	s.energie = 60.0
	Chronique.compte["duree"] = 1000.0


func _sortir() -> void:
	if h.interieurs.dedans != "":
		h.interieurs.sortir()
		await _jusqua(func() -> bool: return h.interieurs.dedans == "" and not h.interieurs.occupe)


# --- Ce qui est écrit --------------------------------------------------------------------------

func _donnees() -> void:
	var bandes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Sons.INDEX_DES_BANDES))
	var pnj: Dictionary = h.donnees["pnj"]
	for maison in Logis.textes():
		var f: Dictionary = Logis.textes()[maison]
		var postes: Dictionary = Interieurs.fiches().get(f["salle"], {}).get("postes", Logis.POSTES.get(maison, {}))
		_verifier(not postes.is_empty(), "%s : pas de places marquées" % maison)
		_verifier(ResourceLoader.exists("res://interface/cartons/%s.png" % maison), "%s : pas de carton d'invitation" % maison)
		_verifier(ResourceLoader.exists("res://sons/sonnette_%s.ogg" % f["sonnette"]), "%s : pas de sonnette « %s »" % [maison, f["sonnette"]])
		for id in [f["hote"], "roi"] + f["invites"]:
			_verifier(postes.has(id), "%s : pas de place pour %s" % [maison, id])
			_verifier(id == "roi" or r.cerveaux.has(id), "%s : %s n'a pas de cerveau" % [maison, id])
		for cle in f["scene"]:
			for e in f["scene"][cle]:
				var ou := "%s, « %s »" % [maison, cle]
				if e.has("q") and not e["q"] in ["*", "rene", "cave"]:
					_verifier((bandes.get(e["q"], {}) as Dictionary).has(Repliques.marque(e["t"])), "%s : sans voix : %s" % [ou, e["t"]])
				if e.has("v") and not e.has("q"):
					_verifier(f["scene"].has(e["v"]), "%s : l'étiquette %s n'existe pas" % [ou, e["v"]])
				if e.has("e"):
					_verifier_un_ordre(maison, ou, e["e"], postes)
		for rubrique in ["porte", "retour", "repas", "matin"]:
			for e in f.get(rubrique, []):
				_verifier((bandes.get(e["q"], {}) as Dictionary).has(Repliques.marque(e["t"])), "%s, %s : sans voix : %s" % [maison, rubrique, e["t"]])
		for quoi in Services.MEUBLES[maison]:
			_verifier(pnj.has("logis_%s_%s" % [maison, quoi]), "%s : rien pour « %s »" % [maison, quoi])
	for d in Services.DISQUES + Services.arrivages():
		_verifier(ResourceLoader.exists("res://sons/%s.ogg" % d[1]), "disque introuvable : %s" % d[1])
	for a in Services.CAVE:
		_verifier(not s.article(a).is_empty(), "la cave : l'article %s n'existe pas" % a)


func _verifier_un_ordre(maison: String, ou: String, e: Array, postes: Dictionary) -> void:
	match String(e[0]):
		"place":
			var un: bool = String(e[1]) in CHACUN_CHEZ_SOI or postes.keys().any(func(k: String) -> bool: return k.ends_with("@" + String(e[1])))
			_verifier(un, "%s : personne ne bouge pour « place %s »" % [ou, e[1]])
		"son":
			_verifier(ResourceLoader.exists("res://sons/logis_%s.ogg" % e[1]), "%s : pas de son « %s »" % [ou, e[1]])
		"don":
			_verifier(not s.article(e[1]).is_empty(), "%s : le présent « %s » n'existe pas" % [ou, e[1]])
		"jeu":
			_verifier(e[1] in JEUX, "%s : jeu inconnu « %s »" % [ou, e[1]])
		"objet":
			_verifier(e[1] in Logis.OBJETS.get(maison, []), "%s : objet inconnu « %s »" % [ou, e[1]])
		"lien":
			_verifier(r.cerveaux.has(e[1]), "%s : inconnu « %s »" % [ou, e[1]])


# --- Les portes de la ville ------------------------------------------------------------------------

## Devant chaque porte : on la trouve, on y sonne, on nous répond à travers, puis plus personne.
func _portes() -> void:
	_table_rase()
	for d in Logis.PORTES:
		var maison: String = d["ami"]
		if not maison in maisons:
			continue
		var ou := l.devant(maison)
		_verifier(ou != Vector3.ZERO, "%s : pas de porte en ville" % maison)
		_verifier(Vector2(ou.x - float(d["x"]), ou.z - float(d["z"])).length() < 4.5, "%s : la pelote s'arrête loin de la porte" % maison)
		# De là où mène la pelote, on fait deux pas vers la porte.
		ou = Vector3(float(d["x"]) + float(d["nx"]) * 1.0, 0.0, float(d["z"]) + float(d["nz"]) * 1.0)
		joueur.global_position = Relief.au_sol(ou, 0.1)
		joueur.velocity = Vector3.ZERO
		await _jusqua(func() -> bool: return joueur.is_on_floor(), 4.0)
		_verifier(l.porte_proche(joueur.global_position) != [], "%s : on n'est pas devant la porte (%s)" % [maison, joueur.global_position])
		await _images(30)
		_verifier(String(h.get("_action")).begins_with("sonner") or String(h.get("_action")).begins_with("faire sonner"), "%s : l'action proposée est « %s »" % [maison, h.get("_action")])
		var vues := {}
		for k in 5:
			h.bandeau.text = ""
			l.sonner(maison)
			await _jusqua(func() -> bool: return h.bandeau.text != "", 4.0)
			_verifier(h.bandeau.text != "" and not vues.has(h.bandeau.text), "%s : coup de sonnette %d, « %s »" % [maison, k + 1, h.bandeau.text])
			vues[h.bandeau.text] = true
			await _images(90)
		print("logis : la porte de %s répond (%s)" % [maison, vues.keys()[0].replace("\n", " / ").left(90)])
	# Ce qui est peint sur une porte ou une pancarte reste écrit pendant que l'on cause devant.
	h.call("_alleger", true)
	var peints := {}
	for n in (h.principal.get("ville") as Node3D).find_children("*", "Label3D", true, false):
		if (n as Label3D).visible:
			peints[(n as Label3D).text] = true
	h.call("_alleger", false)
	for mot in ["La Belle Ligérienne", "Treille, vigneronne"]:
		_verifier(peints.has(mot), "« %s » s'efface pendant un dialogue" % mot)


# --- L'invitation -----------------------------------------------------------------------------------

## Chacun invite le roi au bon moment, dans une conversation, et une seule fois.
func _invitation() -> void:
	for maison in maisons:
		_table_rase()
		var f: Dictionary = Logis.textes()[maison]
		var c: Cerveau = r.cerveaux[f["hote"]]
		_verifier(l.a_inviter(c.id) == "", "%s invite un inconnu" % c.id)
		r.connaitre(c.id)
		if f["seuil"] is String:
			c.lien = 30.0
			Rumeur.fait("jumelles")
		else:
			c.lien = float(f["seuil"]) + 1.0
		_verifier(l.a_inviter(c.id) == maison, "%s n'invite pas le roi" % c.id)
		var invite := false
		for essai in 6:
			var k := Causerie.new(c, r, h)
			if not k.commencer():
				break
			var n: Dictionary = k.noeud("debut")
			for b in 60:
				if n.is_empty():
					break
				if n.has("choix"):
					n = k.noeud(n["choix"][mini(b % 3, n["choix"].size() - 1)]["vers"])
				else:
					n = k.noeud(n["suite"])
			invite = l.invites.has(maison)
			if invite:
				_verifier(k.invitation == maison, "%s : le carton n'est pas dans la conversation" % maison)
				print("logis : %s invite le roi à la conversation %d" % [c.id, essai + 1])
				break
			_passer(400.0)
		_verifier(invite, "%s : six conversations, et toujours pas d'invitation" % maison)
		_verifier(l.a_inviter(c.id) == "", "%s invite deux fois" % maison)
		joueur.global_position = l.devant("raymonde" if maison != "raymonde" else "hector")      # loin : sur place, il n'y a rien à guider
		l.montrer_le_carton(maison)
		await _images(4)
		_verifier(l.carton.visible and h.occupe(), "%s : le carton ne se montre pas" % maison)
		l.carton._guider()
		await _images(4)
		_verifier(not l.carton.visible and not joueur.get("bloque"), "%s : le carton ne se range pas" % maison)
		_verifier(h.guide.guide() and h.guide.vise["ou"] == l.devant(maison), "%s : « Me guider » ne guide pas" % maison)
		h.guide.cesser()
		await _dans_le_livre(maison)


## L'invitation se retrouve dans le livre du roi : le carton en tête des gens, la porte sur la carte.
func _dans_le_livre(maison: String) -> void:
	var livre: CanvasLayer = h.principal.menu
	livre.ouvrir("gens")
	await _images(18)
	var gens: Control = livre._pages["gens"]
	var cartons := gens.find_children("*", "Label", true, false).filter(func(x: Label) -> bool: return x.text == "On vous attend" and x.is_visible_in_tree())
	_verifier(cartons.size() == 1, "%s : %d invitations dans la page des gens" % [maison, cartons.size()])
	livre.montrer("carte")
	await _images(6)
	var reperes: Array = livre._pages["carte"].carte.noms.reperes.filter(func(x: Dictionary) -> bool: return x["sorte"] == "ami")
	var porte := l.devant(maison)
	_verifier(reperes.size() == 1 and Vector2(reperes[0]["place"].x - porte.x, reperes[0]["place"].z - porte.z).length() < 3.0, "%s : la porte n'est pas sur la carte (%d repères)" % [maison, reperes.size()])
	livre.fermer()
	await _images(18)
	_verifier(not livre.ouvert, "%s : le livre reste ouvert" % maison)


# --- Les soirées --------------------------------------------------------------------------------------

func _soirees() -> void:
	for maison in maisons:
		_table_rase()
		await _une_soiree(maison)
		await _sortir()


## On entre, on répond au hasard, et l'on repart avec l'amitié de tous.
func _une_soiree(maison: String) -> void:
	var f: Dictionary = Logis.textes()[maison]
	var c: Cerveau = r.cerveaux[f["hote"]]
	r.connaitre(c.id)
	c.lien = 40.0
	l.inviter(maison)
	dites = {}
	_verifier(l.attendu() == [maison], "%s : on n'est pas attendu" % maison)
	if maison == "dede":
		h.interieurs.entrer(f["salle"], "")
		await _jusqua(func() -> bool: return h.interieurs.dedans == f["salle"] and not h.interieurs.occupe)
		await _images(20)
		l.agir("dede")
	else:
		l.sonner(maison)
	_verifier(await _jusqua(func() -> bool: return l.soiree != null and l.soiree.en_cours), "%s : la soirée ne commence pas" % maison)
	if l.soiree == null:
		return
	var soiree := l.soiree
	_verifier(h.occupe() or h.dialogue.ouvert, "%s : le roi pourrait s'en aller" % maison)
	var bulles := 0
	var jeux := 0
	for tour in 400:
		if not await _jusqua(func() -> bool:
				_piloter()
				return h.dialogue.ouvert or l.soiree == null or not soiree.en_cours, 90.0):
			break
		if not l.services._jeu:
			_lacher_les_touches()
		if l.soiree == null or not is_instance_valid(soiree) or not soiree.en_cours:
			break
		if h.dialogue.ouvert:
			bulles += 1
			_noter_une_bulle(maison)
			await _images(2)
			if h.dialogue.a_des_choix():
				var n: int = h.dialogue._choix_de(h.dialogue.noeuds[h.dialogue.courant]).size()
				h.dialogue.choisir(randi() % n)
			else:
				h.dialogue.avancer(true)
	_verifier(await _jusqua(func() -> bool: return l.soiree == null and not l.occupe(), 20.0), "%s : la soirée ne finit pas" % maison)
	_verifier(l.faites.has(maison) and bulles > 40, "%s : soirée pas finie, %d bulles" % [maison, bulles])
	_verifier(not joueur.get("bloque") and not joueur.get("assis"), "%s : le roi reste assis" % maison)
	_verifier(joueur.get("camera").current, "%s : la caméra ne revient pas au roi" % maison)
	_verifier(h.interieurs.dedans == f["salle"], "%s : le roi n'est plus dans la maison" % maison)
	print("logis : %s, %d bulles, présents : %s, bandeau : %s" % [maison, bulles, ", ".join(PackedStringArray(s.sac.keys() + l.coffre.keys())), h.bandeau.text.replace("\n", " / ")])
	await _images(30)


func _noter_une_bulle(maison: String) -> void:
	var n: Dictionary = h.dialogue.noeuds[h.dialogue.courant]
	var texte := String(n["texte"])
	if texte != "…":
		_verifier(not dites.has(texte), "%s : redite « %s »" % [maison, texte])
		dites[texte] = true


# --- Vivre chez un ami ----------------------------------------------------------------------------------

## Le lendemain : on y mange, on y dort, on y range ses affaires, et l'hôte rend un service.
func _vivre() -> void:
	for maison in maisons:
		_table_rase()
		var f: Dictionary = Logis.textes()[maison]
		for id in [f["hote"]] + f["invites"]:
			r.connaitre(id)
		l.inviter(maison)
		l.faites[maison] = {"marques": [], "vers": [], "quand": 1000.0}
		s.faim = 30.0
		h.interieurs.entrer(f["salle"], "")
		_verifier(await _jusqua(func() -> bool: return h.interieurs.dedans == f["salle"] and not h.interieurs.occupe), "%s : on n'entre pas (dedans « %s », occupé %s)" % [maison, h.interieurs.dedans, h.interieurs.occupe])
		await _jusqua(func() -> bool: return h.pnj.has("logis_%s_coffre" % maison), 8.0)
		await _images(20)
		_verifier(l.soiree == null, "%s : la soirée recommence" % maison)
		var ids := l._hotes[maison] as Array
		for id in ids:
			var cache: bool = h.donnees["pnj"][id]["logis"][1] == "cachette"      # les cachettes ne servent que pendant l'appel des pigeons
			_verifier(h.pnj.has(id) and (h.pnj[id] as Node3D).visible != cache, "%s : %s %s" % [maison, id, "se voit encore" if cache else "n'est pas là"])
		# À table : la faim passe, une fois.
		l.agir("logis_%s_manger" % maison)
		await _jusqua(func() -> bool: return not l.occupe(), 10.0)
		_verifier(s.faim > 70.0, "%s : le repas ne nourrit pas (%.0f)" % [maison, s.faim])
		_verifier(joueur.get("assis"), "%s : le roi mange debout" % maison)
		await _images(60)
		_verifier(not joueur.get("camera").current and h._action == "se lever", "%s : à table, on propose de « %s »" % [maison, h._action])
		var chaise: Vector3 = joueur.global_position
		joueur.call("se_lever", true)
		await _images(10)
		_verifier(joueur.get("camera").current and joueur.global_position.distance_to(chaise) < 2.2, "%s : relevé à %.1f m de sa chaise" % [maison, joueur.global_position.distance_to(chaise)])
		print("logis : chez %s, le roi se relève à %.1f m de sa chaise" % [maison, joueur.global_position.distance_to(chaise)])
		# Le coffre, le même partout.
		s.ajouter("pain")
		l.agir("logis_%s_coffre" % maison)
		await _images(4)
		_verifier(s.ouvert, "%s : le coffre ne s'ouvre pas" % maison)
		l._ranger("pain")
		_verifier(int(l.coffre.get("pain", 0)) == 1 and not s.sac.has("pain"), "%s : le pain n'est pas dans le coffre" % maison)
		l._reprendre("pain")
		_verifier(not l.coffre.has("pain") and s.sac.has("pain"), "%s : le pain n'est pas revenu" % maison)
		s.fermer()
		await _images(4)
		# Le service de l'hôte.
		h.bandeau.text = ""
		l.agir("logis_%s_service" % maison)
		if maison == "barnabe":
			await _images(4)
			_verifier(s.ouvert, "barnabe : pas de disques")
			l.services._mettre("musique_amis")
		await _jusqua(func() -> bool:
			_piloter(1.0)      # la barre se tient, le dé se lance
			return not l.occupe() and h.bandeau.text != "", 90.0)
		_lacher_les_touches()
		_verifier(h.bandeau.text != "", "%s : le service ne dit rien" % maison)
		print("logis : service de %s : %s" % [maison, h.bandeau.text.replace("\n", " / ")])
		# Une nuit : on rêve, puis il fait jour.
		s.energie = 20.0
		h.bandeau.text = ""
		l.agir("logis_%s_dormir" % maison)
		var corps: Node3D = joueur.get("corps_visuel")
		await _jusqua(func() -> bool: return corps.rotation.x > 1.0, 10.0)
		await _images(20)
		_verifier(absf(l.tete_du_roi().global_position.y - corps.global_position.y) < 0.4, "%s : le roi dort debout" % maison)
		await _jusqua(func() -> bool: return not l.occupe(), 60.0)
		_verifier(corps.rotation.x == 0.0, "%s : le roi se réveille couché" % maison)
		_verifier(s.energie > 99.0 and l.nuits == 1, "%s : la nuit ne repose pas" % maison)
		_verifier(h.principal.ambiance == 0 and joueur.get("camera").current and not joueur.get("bloque") and not joueur.get("assis"), "%s : le roi se réveille mal" % maison)
		# On parle encore à son hôte.
		l.agir("logis_%s_hote" % maison if maison != "dede" else "dede")
		if maison != "dede":
			await _images(6)
			_verifier(h.dialogue.ouvert, "%s : l'hôte ne parle plus" % maison)
			for k in 60:
				if not h.dialogue.ouvert:
					break
				if h.dialogue.a_des_choix():
					h.dialogue.choisir(h.dialogue._choix_de(h.dialogue.noeuds[h.dialogue.courant]).size() - 1)
				else:
					h.dialogue.avancer(true)
				await _images(1)
			_verifier(not h.dialogue.ouvert, "%s : l'hôte ne finit pas" % maison)
		await _images(6)
		await _sortir()


# --- Les petits jeux ------------------------------------------------------------------------------------------

## Chacun se joue bien, et chacun finit quand même si l'on n'y touche pas.
func _jeux() -> void:
	for d in [["hector", "barre"], ["barnabe", "rythme"], ["dede", "de"]]:
		if not d[0] in maisons:
			continue
		_table_rase()
		l.faites[d[0]] = {"marques": [], "vers": [], "quand": 1000.0}
		var salle: String = Logis.textes()[d[0]]["salle"]
		h.interieurs.entrer(salle, "")
		await _jusqua(func() -> bool: return h.interieurs.dedans == salle and not h.interieurs.occupe)
		await _images(20)
		for adresse in [1.0, 0.0]:
			var rendu := [-1]
			var debut: int = Engine.get_process_frames()
			(func() -> void: rendu[0] = await l.jouer(d[1], null)).call()
			await _jusqua(func() -> bool:
				_piloter(adresse)
				return rendu[0] >= 0, 90.0)
			_lacher_les_touches()
			var duree := (Engine.get_process_frames() - debut) / 60.0
			print("logis : %s, %s : %d en %.0f s" % [d[1], "un bon joueur" if adresse > 0.0 else "sans y toucher", rendu[0], duree])
			await _images(2)
			_verifier(rendu[0] >= 0, "%s : le jeu ne finit pas (adresse %.0f)" % [d[1], adresse])
			if d[1] != "de":
				_verifier(rendu[0] >= 2 if adresse > 0.0 else rendu[0] == 1, "%s : résultat %d pour une adresse de %.0f" % [d[1], rendu[0], adresse])
			h.rendre_la_main()
			_verifier(joueur.get("camera").current and not joueur.get("bloque"), "%s : la caméra ne revient pas au roi" % d[1])
			await _images(10)
		await _sortir()


# --- La sauvegarde -----------------------------------------------------------------------------------------

func _sauvegarde() -> void:
	_table_rase()
	l.inviter("hector")
	l.inviter("violette")
	l.faites["hector"] = {"marques": ["coque"], "vers": [], "quand": 1234.0}
	l.coffre = {"pain": 2}
	l.nuits = 3
	l.rendus = {"raymonde": 900.0}
	var avant := JSON.stringify(l.etat())
	var relu: Dictionary = JSON.parse_string(avant)
	l.charger({})
	_verifier(l.invites.is_empty() and l.coffre.is_empty(), "la table n'est pas rase")
	l.charger(relu)
	_verifier(JSON.stringify(JSON.parse_string(JSON.stringify(l.etat()))) == JSON.stringify(JSON.parse_string(avant)), "la sauvegarde change les logis : %s" % JSON.stringify(l.etat()))
	_verifier(l.attendu() == ["violette"] and l.marque("hector", "coque"), "les invitations ne reviennent pas")
