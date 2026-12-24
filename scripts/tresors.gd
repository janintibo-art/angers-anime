extends Node3D
## Les chasses au trésor. Le roi a semé ses affaires dans la ville, le joueur va les chercher à pied, pour de bon
## (promenade.gd). À chaque étape, une énigme de René mène à un vrai lieu ; là, on creuse, La Serrure pose sa question, dont la
## réponse est sous les yeux de qui s'est déplacé, et le coffret rend l'énigme suivante. Trois petits trésors par jour en plus,
## les mêmes pour tout le monde : ils ne disent donc rien de l'endroit où l'on est.
##
## Les textes sont dans donnees/tresors.json (outils/tresors/textes.py), ce qui est vrai dans outils/tresors/SOURCES.md.

const Promenade := preload("res://scripts/promenade.gd")
const Satellite := preload("res://scripts/satellite.gd")
const Trouvailles := preload("res://scripts/trouvailles.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Relief := preload("res://scripts/relief.gd")
const Chemin := preload("res://scripts/chemin.gd")
const Reseau := preload("res://scripts/reseau.gd")
const Sons := preload("res://scripts/sons.gd")
const Effets := preload("res://scripts/effets.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Perso := preload("res://scripts/personnage.gd")
const Casque := preload("res://scripts/casque.gd")
const Cadran := preload("res://scripts/cadran.gd")
## Les petits trésors d'un jour : deux au centre, un plus loin ; et ce qu'il y a dedans, en centimes.
const AU_CENTRE := 2
const AILLEURS := 1
const CENTRE := 1100.0
const PETITES_PIECES := [180, 460]
## De la main du roi au trou. Au-delà de LOIN, la terre se remue plus près de lui.
const PORTEE := 2.6
const LOIN := 4.0
const RECUL := 1.3
## Sur la chaussée, on ne fait pas signe au joueur : on attend qu'il ait traversé. Passé ce délai, c'est la carte qui se trompe.
const TRAVERSER := 14.0
## L'épaule gauche du roi, pour un pigeon.
const EPAULE := Vector3(-0.21, 1.53, 0.0)
## De combien le carton d'un trésor monte, pour laisser le bas de l'écran au bandeau.
const HAUSSE := 104.0
## Chez soi, on ne fait pas tout Angers à pied avant la première étape.
const TROP_LOIN := 400.0
const PAS_LOIN := 120.0
## On laisse Pixel finir sa phrase avant l'énigme, mais pas plus de tant de secondes.
const POLITESSE := 6.0

var histoire: Node3D
var joueur: CharacterBody3D
var promenade: Promenade
var textes := {}
var chasses := {}             # id -> sa fiche
var cadran: Cadran

# État sauvegardé. Aucune position : ce que le joueur a fait, jamais où il se tient.
var chasse := ""              # celle qu'on suit
var franchies := {}           # id -> une lettre par étape : d, sur place ; p, de chez soi ; x, par dérogation
var finies := {}              # id -> 1, ou 2 si le joueur y est vraiment allé
var petits := {"jour": "", "pris": []}
var metres := 0.0             # marchés pour de bon depuis le début du règne
var faits := {}               # regles, rencontre, adieu

var _annoncee := false        # l'énigme en cours a été dite
var _patience := 0.0
var _ordre := [0, 1, 2]       # celui des réponses, battu comme des cartes à chaque question
var _tires := []              # les petits trésors de ce jour-là
var _tires_le := ""
var _deroge := false
var _indices := 0
var _guide := false           # le joueur a donné sa langue au chat
var _trou := {}               # {cle, noeud, ou, petit} : la terre remuée devant le roi
var _coffret: Node3D
var _pixel: Node3D
var _couvercle: Node3D
var _ouvert := false
var _angle := 0.0
var _parle := false
var _scene := ""              # le dialogue en cours, si c'en est un à nous
var _affaire := false
var _dedans := 0.0
var _seul := 0.0
var _temps := 0.0
var _bat := 0.0
var _pres := INF
var _dits := {}               # ce qui a déjà été dit pour cette étape
var _comptes := 0.0
var _adieu := INF
var _fete := 0.0            # jusqu'à quand le trésor tient le haut de l'écran
var _bouton_ou: Button
var _bouton_poche: Button

# Pixel dit où tourner.
var _souffle := 0.0
var _fil_dit := Vector3.INF
var _virage := -100
var _pas_vu := Vector2.INF
var _sens := Vector2.ZERO


func preparer(p_histoire: Node3D) -> void:
	histoire = p_histoire
	joueur = histoire.joueur
	promenade = histoire.promenade
	textes = JSON.parse_string(FileAccess.get_file_as_string(Promenade.DONNEES))
	for c: Dictionary in textes["chasses"]:
		chasses[c["id"]] = c
	promenade.change.connect(_promenade_changee)
	histoire.dialogue.replique.connect(_replique)
	cadran = Cadran.new()
	histoire.survie.sous_les_jauges(cadran)
	_bouton_ou = histoire.survie.bouton_tactile("barre", "Où ?", ouvrir_le_panneau, [4, "tresor"])
	_bouton_poche = histoire.survie.bouton_tactile("barre", "Poche", promenade.en_poche, [5, "poche"])


func etat() -> Dictionary:
	return {"chasse": chasse, "franchies": franchies, "finies": finies, "petits": petits, "metres": roundf(metres), "faits": faits}


## Un règne peut venir d'un autre jeu, d'un grimoire, ou de travers : on ne garde que ce qu'on comprend.
func charger(s: Dictionary) -> void:
	franchies = {}
	finies = {}
	for id: String in chasses:
		var l := String(s.get("franchies", {}).get(id, "")) if s.get("franchies") is Dictionary else ""
		var n: int = chasses[id]["etapes"].size()
		if l != "" and l.length() < n and l.lstrip("dpx") == "":
			franchies[id] = l
		var f: Variant = s["finies"].get(id) if s.get("finies") is Dictionary else null
		if f is float or f is int:
			finies[id] = clampi(int(f), 1, 2)
	chasse = String(s.get("chasse", "")) if chasses.has(s.get("chasse", "")) else ""
	var p: Dictionary = s["petits"] if s.get("petits") is Dictionary else {}
	petits = {"jour": str(p.get("jour", "")), "pris": []}
	for x: Variant in p.get("pris") if p.get("pris") is Array else []:
		if x is float or x is int:
			petits["pris"].append(int(x))
	metres = float(s["metres"]) if s.get("metres") is float or s.get("metres") is int else 0.0
	faits = s["faits"].duplicate() if s.get("faits") is Dictionary else {}
	_nouvelle_etape()
	_annoncee = false


# --- Où en est-on ------------------------------------------------------------------------------------------------

## L'étape en cours, ou rien.
func etape() -> Dictionary:
	return chasses[chasse]["etapes"][rang(chasse)] if chasse != "" else {}


## Une chasse en cours passe devant la grande quête, qui se tait, sauf si elle est à deux pas (histoire.gd).
func en_tete() -> bool:
	return chasse != "" and promenade.en_cours()


## Le trésor tient le haut de l'écran : ce qui n'est pas urgent s'efface.
func en_fete() -> bool:
	return _temps < _fete


## Combien d'étapes franchies dans cette chasse.
func rang(id: String) -> int:
	return String(franchies.get(id, "")).length()


func coffres() -> int:
	return finies.size()


func complet() -> bool:
	return finies.size() == chasses.size()


## Les rangs des petits trésors d'aujourd'hui, tirés d'après la date seulement.
static func tirage(jour: String, places: Array) -> Array:
	var a := RandomNumberGenerator.new()
	a.seed = jour.hash()
	var res := []
	for sac: Array in [[AU_CENTRE, true], [AILLEURS, false]]:
		var l := range(places.size()).filter(func(k: int) -> bool: return (Vector2(places[k]["ou"][0], places[k]["ou"][1]).length() < CENTRE) == sac[1])
		for k in sac[0]:
			res.append(l.pop_at(a.randi() % l.size()))
	return res


func du_jour() -> Array:
	var jour := Time.get_date_string_from_system()
	if petits["jour"] != jour:
		petits = {"jour": jour, "pris": []}
	if _tires_le != jour:
		_tires_le = jour
		_tires = tirage(jour, textes["petits"])
	return _tires


func reste_du_jour() -> Array:
	return du_jour().filter(func(k: int) -> bool: return not k in petits["pris"])


static func place(lieu: Dictionary) -> Vector2:
	return Vector2(lieu["ou"][0], lieu["ou"][1])


## À combien de mètres du bord d'un lieu ; zéro, on y est. Dehors, on pardonne au GPS ses quelques mètres.
func loin_de(lieu: Dictionary) -> float:
	var p: Vector3 = promenade.ici()
	var flou := clampf(promenade.precision * 0.5, 0.0, 10.0) if promenade.facon == "dehors" else 0.0
	return maxf(Vector2(p.x, p.z).distance_to(place(lieu)) - float(lieu["rayon"]) - flou, 0.0)


## Ce que l'on cherche en ce moment : l'étape de la chasse, sinon le petit trésor le plus proche.
func but() -> Dictionary:
	var e := etape()
	if not e.is_empty():
		return e
	var l := reste_du_jour().map(func(k: int) -> Dictionary: return textes["petits"][k])
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return loin_de(a) < loin_de(b))
	return l[0] if not l.is_empty() else {}


## [le mot, la force de zéro à un] du thermomètre à cette distance.
func temperature(loin: float) -> Array:
	var mot := ""
	for t: Array in textes["temperatures"]:
		mot = t[0]
		if loin >= float(t[1]):
			break
	return [mot, 1.0 - clampf(log(maxf(loin, 12.0) / 12.0) / log(100.0), 0.0, 0.94)]


## Pourquoi cette chasse n'est pas pour tout de suite : « jour », « ferme », ou rien. Un parc se visite de jour.
func refus(id: String, comment: String) -> String:
	var c: Dictionary = chasses[id]
	if comment != "dehors" or not c.get("jour", false):
		return ""
	if Promenade.il_fait_nuit():
		return "jour"
	var t := Time.get_datetime_dict_from_system()
	var h := float(t["hour"]) + float(t["minute"]) / 60.0
	var de := 0.0
	var a := 24.0
	for p: Array in c.get("horaires", []):
		if int(t["month"]) * 100 + int(t["day"]) >= int(p[0]) * 100 + int(p[1]):
			de = p[2]
			a = p[3]
	return "ferme" if h < de or h > a - 0.75 else ""


func phrase(cle: String) -> String:
	return Repliques.tirer("promenade/" + cle, textes["promenade"][cle])


# --- Partir ---------------------------------------------------------------------------------------------------------

## Suit cette chasse, et sort s'il le faut. Une chasse déjà finie se refait, pour la promenade.
func partir(id: String, comment: String) -> bool:
	if refus(id, comment) != "" or promenade.en_cours() and promenade.facon != comment:
		return false
	if not promenade.en_cours() and not promenade.commencer(comment):
		return false
	_reboucher()
	chasse = id
	_nouvelle_etape()
	_annoncee = false
	histoire._rafraichir()
	return true


func abandonner() -> void:
	chasse = ""
	_nouvelle_etape()
	histoire._rafraichir()


func _nouvelle_etape() -> void:
	_indices = 0
	_pres = INF
	_dits.clear()
	_virage = -100
	if _guide:
		_guide = false
		_lacher_le_fil()


func _promenade_changee() -> void:
	if not promenade.en_cours():
		_reboucher()
		if _guide:
			_guide = false
			_lacher_le_fil()
		_annoncee = false
	_comptes = promenade.metres
	if histoire.pret:
		histoire._rafraichir()


func _lacher_le_fil() -> void:
	if histoire.guide.vise.get("cle") == "tresor":
		histoire.guide.cesser()


# --- Le temps qui passe --------------------------------------------------------------------------------------------------

func occupe() -> bool:
	return _affaire


func _process(delta: float) -> void:
	if histoire == null or not histoire.pret:
		return
	_temps += delta
	var dehors: bool = promenade.en_cours()
	var libre: bool = dehors and not histoire.occupe()
	_bouton_ou.visible = libre and Tactile.actif() and not en_fete()
	_bouton_poche.visible = _bouton_ou.visible and promenade.en_route() and not promenade.suspendue()
	cadran.montrer(self, dehors)
	_animer(delta)
	if not dehors:
		return
	var fait: float = promenade.metres - _comptes
	if fait > 0.0:
		metres += fait
		_comptes = promenade.metres
	if not libre or not promenade.en_route() or promenade.suspendue():
		return
	if complet() and not faits.has("adieu"):
		_adieu = minf(_adieu, _temps + 7.0)
		if _temps > _adieu and _trou.is_empty() and not promenade.poche.visible and not Sons.parle():
			_faire_ses_adieux()
			return
	if chasse != "" and not _annoncee:
		_patience += delta
		if not Sons.parle() or _patience > POLITESSE:
			_patience = 0.0
			_annoncer_l_etape()
		return
	_chercher(delta)
	if _guide and promenade.facon == "dehors":
		_souffler(delta)


## « Pixel : « … » » : le texte seul.
static func paroles(annonce: String) -> String:
	return annonce.get_slice(" : « ", 1).trim_suffix(" »")


## L'énigme de l'étape : dans la bulle du roi, ou à l'oreille si le téléphone est dans la poche.
func _annoncer_l_etape() -> void:
	var c: Dictionary = chasses[chasse]
	var e := etape()
	if promenade.facon == "partout":
		_affaire = true
		await _s_en_approcher(e)
		_affaire = false
		if chasse == "" or not promenade.en_cours():
			return
	_annoncee = true
	var debut: bool = rang(chasse) == 0
	if promenade.poche.visible:
		histoire.annoncer((String(c["ouverture"]) + "\n" if debut else "") + String(e["enigme"]), 9.0)
		return
	var noeuds := {"enigme": {"qui": "René", "texte": paroles(e["enigme"]), "redite": true}}
	if debut:
		noeuds["ouverture"] = {"qui": "Pixel", "texte": paroles(c["ouverture"]), "redite": true, "suite": "enigme"}
	_jouer("depart", joueur, 1.6, {"debut": "ouverture" if debut else "enigme", "noeuds": noeuds})
	_cadrer_le_roi()


func _jouer(sorte: String, qui: Node3D, hauteur: float, contenu: Dictionary) -> void:
	_scene = sorte
	histoire._ouvrir(qui, hauteur, contenu)


## René récite son énigme de face, Pixel sur l'épaule. Un mur devant lui, et il se tourne.
func _cadrer_le_roi() -> void:
	var cam: Camera3D = histoire.camera_dialogue
	if Casque.en_ville() or cam == null:
		return
	var moi := joueur.global_position
	var corps := joueur.get("corps_visuel") as Node3D
	var espace := get_world_3d().direct_space_state
	for tour: float in [0.0, 0.7, -0.7, 1.4, -1.4, 2.2, -2.2, PI]:
		var devant := Vector3(-sin(corps.rotation.y + tour), 0, -cos(corps.rotation.y + tour))
		var p := moi + devant * 1.85 + devant.cross(Vector3.UP) * 0.38 + Vector3(0, 1.62, 0)
		if espace.intersect_ray(PhysicsRayQueryParameters3D.create(moi + Vector3(0, 1.5, 0), p + devant * 0.4, 1, [joueur.get_rid()])).is_empty():
			corps.rotation.y += tour
			cam.global_position = p
			cam.look_at(moi + Vector3(0, 1.32, 0))
			cam.current = true
			_percher(corps)
			return


func _percher(corps: Node3D) -> void:
	if is_instance_valid(_pixel) or Vector2(histoire.lieux["pixel"].x - corps.global_position.x, histoire.lieux["pixel"].z - corps.global_position.z).length() < 30.0:
		return
	_pixel = Node3D.new()              # il sautille sur place (pigeon.gd) : c'est ce noeud-ci qu'on pose
	var oiseau := Perso.creer("pixel")
	_pixel.add_child(oiseau)
	oiseau.scale *= 0.8
	corps.add_child(_pixel)
	_pixel.position = EPAULE
	_pixel.rotation.y = -0.35
	Perso.nommer(oiseau, "Pixel")


## Il s'envole : il a dit qu'il planerait au-dessus.
func _s_envoler() -> void:
	if not is_instance_valid(_pixel):
		return
	var p := _pixel
	_pixel = null
	p.reparent(self)
	Perso.emotion(p.get_child(0), "surprise")          # les ailes ouvertes
	var devant := -p.global_basis.z.normalized()
	var tw := p.create_tween().set_parallel()
	tw.tween_property(p, "global_position", p.global_position + devant * 5.0 + Vector3(0, 6.5, 0), 1.5).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_SINE)
	tw.tween_property(p, "scale", Vector3.ONE * 0.5, 1.5)
	tw.chain().tween_callback(p.queue_free)
	Sons.jouer("logis_envol", -8.0)


## De chez soi, le roi commence à deux pas de l'étape, dans une rue qui y mène ; dehors, c'est au joueur d'y aller.
func _s_en_approcher(e: Dictionary) -> void:
	var la := place(e)
	var ici := joueur.global_position
	if Vector2(ici.x, ici.z).distance_to(la) < TROP_LOIN:
		return
	var t := Chemin.trouver(ici, Relief.au_sol(Vector3(la.x, 0, la.y)))
	var reste := 0.0
	var ou := Vector3(la.x, 0, la.y)
	for k in range(t.size() - 1, 0, -1):
		reste += t[k].distance_to(t[k - 1])
		ou = t[k - 1]
		if reste > PAS_LOIN:
			break
	await promenade.deposer(ou, "Un petit coup de pouce, et nous voilà dans le quartier.")


## Quand le dialogue est fini (histoire.gd).
func apres_dialogue() -> void:
	var s := _scene
	_scene = ""
	_s_envoler()
	match s:
		"depart":
			if promenade.facon == "partout" and not _guide:
				se_faire_guider()
		"etape":
			if _ouvert:
				_franchir("d" if promenade.facon == "dehors" else "p")
				if chasse != "" and promenade.facon == "partout":
					se_faire_guider()
		"adieu":
			faits["adieu"] = true
			_ranger("coffre_serrure")
			_feter("La Serrure", "Elle vous attend dans la remise d'un squat. Elle a déjà trouvé à redire.", "coffre_serrure")
			_reboucher(1.5)
			_dire_plus_tard(phrase("tout_ouvert"))


## « tresor:juste » : la réponse est la bonne (histoire.gd, _effet).
func effet(quoi: String) -> void:
	if quoi == "juste":
		_ouvrir_le_couvercle()


# --- Chercher -----------------------------------------------------------------------------------------------------------------

func _chercher(delta: float) -> void:
	var quoi := {}
	var e := etape()
	if promenade.precision < 60.0 or promenade.facon == "partout":
		if not e.is_empty() and loin_de(e) == 0.0 and refus(chasse, promenade.facon) == "":
			quoi = {"cle": "%s/%d" % [chasse, rang(chasse)]}
		else:
			for k: int in reste_du_jour():
				if loin_de(textes["petits"][k]) == 0.0:
					quoi = {"cle": "petit/%d" % k, "petit": k}
	if quoi.is_empty():
		_dedans = 0.0
		if not _trou.is_empty() and loin_de(_trou["lieu"]) > 25.0:
			_reboucher()
	else:
		_dedans += delta
		if _dedans > 1.2 and _trou.get("cle", "") != quoi["cle"] and (_dedans > TRAVERSER or not _expose(promenade.ici())):
			quoi["lieu"] = textes["petits"][quoi["petit"]] if quoi.has("petit") else e
			_remuer_la_terre(quoi)
	if not _trou.is_empty():
		_suivre_le_roi(delta)
		return
	_chauffer(delta)


## Des voitures ou un tram peuvent-ils passer là ?
func _expose(p: Vector3) -> bool:
	var ici := Vector2(p.x, p.z)
	return Reseau.sur_la_chaussee(ici, 0.6) or histoire._distance_lignes(ici, "tram") < 2.6


## Plus près, plus chaud : Pixel le dit de loin en loin, et le téléphone bat plus vite, comme un coeur de pigeon.
func _chauffer(delta: float) -> void:
	var b := but()
	if b.is_empty():
		return
	var loin := loin_de(b)
	if chasse != "" and refus(chasse, promenade.facon) != "" and loin < 200.0:
		promenade.prevenir(refus(chasse, promenade.facon), 600.0)
		return
	if promenade.facon == "dehors" and loin < 60.0 and promenade.en_marche():
		_bat -= delta
		if _bat <= 0.0:
			_bat = lerpf(0.7, 3.2, loin / 60.0)
			promenade.vibrer(1)
	if _guide or Sons.parle():
		return
	if loin < 90.0 and not _dits.has("chaud"):
		_dits["chaud"] = true
		_pres = loin
		promenade.prevenir("chaud", 60.0)
	elif loin > _pres + 80.0 and loin < 900.0 and promenade.facon == "dehors":
		_pres = loin
		_dits.erase("chaud")
		promenade.prevenir("froid", 90.0)
	_pres = minf(_pres, loin)


# --- Ouvrir le panneau « Où ? » ------------------------------------------------------------------------------------------------

func ouvrir_le_panneau() -> void:
	if promenade.en_cours():
		histoire.survie.ouvrir_panneau(_remplir)


func _remplir() -> void:
	var s: CanvasLayer = histoire.survie
	var c: Dictionary = chasses.get(chasse, {})
	var e := etape()
	var dehors: bool = promenade.facon == "dehors"
	var allure := "Vos vrais pas mènent le roi, dehors." if dehors else "Vos vrais pas mènent le roi, où que vous soyez."
	s.titrer("%s\n%s" % [c.get("nom", "En promenade"), "Étape %d sur %d" % [rang(chasse) + 1, c["etapes"].size()] if not c.is_empty() else allure], "tresor")
	if not e.is_empty():
		s.ligne("« %s »" % paroles(e["enigme"]), "Réécouter", func() -> void: Sons.dire("René", paroles(e["enigme"])))
		for k in _indices:
			s.ligne("Pixel : %s" % paroles(e["indices"][k]), "", Callable())
		if _indices < e["indices"].size():
			s.ligne("Un indice\nPixel en a %s sous l'aile." % ("deux" if _indices == 0 else "encore un"), "Écouter", _un_indice)
		if not _guide:
			s.ligne("Donner sa langue au chat\nUn fil d'or vous y mène%s." % (", et Pixel dit où tourner" if dehors else ""), "Me guider", func() -> void:
				s.fermer()
				se_faire_guider())
		s.ligne("On ne peut pas y aller\nFermé, en travaux, trop de monde ? La Serrure ouvre par dérogation.", "Passer", func() -> void:
			s.fermer()
			_deroger())
	s.section("Les petits trésors du jour")
	for k: int in du_jour():
		var p: Dictionary = textes["petits"][k]
		if k in petits["pris"]:
			s.ligne("%s\nDéterré." % p["nom"], "", Callable())
		else:
			s.ligne("%s\n%s" % [p["nom"], "Vous y êtes : creusez." if loin_de(p) == 0.0 else "À %s à vol de pigeon" % Chronique.distance(loin_de(p))], "Me guider", func() -> void:
				s.fermer()
				_mener_a(p))
	s.section("La promenade")
	if promenade.en_route():
		s.ligne("Dans la poche\nL'écran s'éteint, Pixel continue de parler, le téléphone vibre.", "Ranger", func() -> void:
			s.fermer()
			promenade.en_poche())
	if dehors and promenade.satellite.etat in [Satellite.REFUSE, Satellite.COUPE]:
		s.ligne("Le téléphone cache votre position", "Réglages", promenade.satellite.ouvrir_les_reglages)
	if chasse != "":
		s.ligne("Laisser cette chasse\nElle vous attendra là où elle en est.", "Laisser", func() -> void:
			abandonner()
			s.rafraichir())
	s.ligne("Rentrer\n%s aujourd'hui, à pied, pour de vrai." % Chronique.distance(promenade.metres), "Arrêter", func() -> void:
		s.fermer()
		arreter())
	if dehors:
		s.ligne("[font_size=16]%s[/font_size]" % promenade.satellite.diagnostic(), "", Callable())


func _un_indice() -> void:
	_indices += 1
	histoire.survie.rafraichir()
	Sons.dire("Pixel", paroles(etape()["indices"][_indices - 1]))


## Le fil d'or jusqu'à l'étape.
func se_faire_guider() -> void:
	_guide = true
	_mener_a(etape())


func _mener_a(lieu: Dictionary) -> void:
	if lieu.is_empty():
		return
	_guide = true
	_virage = -100
	_dits.erase("presque")
	histoire.guide.suivre({"cle": "tresor", "nom": lieu["nom"], "ou": Relief.au_sol(Vector3(place(lieu).x, 0, place(lieu).y)), "icone": "couronne"})


## L'étape est fermée, en travaux, noire de monde : La Serrure comprend, et l'on passe à la suivante.
func _deroger() -> void:
	var e := etape()
	if e.is_empty() or _deroge:
		return
	_deroge = true
	_reboucher()
	histoire.annoncer("La Serrure : « %s »\nPixel : « %s »" % [_dit_par_la_serrure("derogation"), e["vrai"]], 11.0)
	await _fin_de_la_voix(12.0)
	_deroge = false
	if etape() == e:
		_franchir("x")
		_annoncee = false


## La fin de la promenade : le roi rentre où il était.
func arreter() -> void:
	promenade.prevenir("fin", 0.0)
	_reboucher()
	promenade.finir()


# --- Creuser --------------------------------------------------------------------------------------------------------------------------

## Ce que propose la touche E ; vide si rien ne dépasse du sol.
func action() -> String:
	return "creuser" if not _affaire and not _trou.is_empty() and not _trou.has("fini") and joueur.global_position.distance_to(_trou["ou"]) < PORTEE else ""


func _remuer_la_terre(quoi: Dictionary) -> void:
	_reboucher()
	_trou = quoi
	_poser_la_butte()
	_lacher_le_fil()
	promenade.vibrer(3)
	promenade.prevenir("la", 4.0)
	Sons.jouer("fouille", -9.0, 0.8)


## Une place devant le roi, au sol, sans mur entre les deux ; sinon, à ses pieds.
func _devant_lui() -> Vector3:
	var moi := joueur.global_position
	var face: float = (joueur.get("corps_visuel") as Node3D).rotation.y
	var espace := joueur.get_world_3d().direct_space_state
	var faute_de_mieux := Vector3.INF
	for loin: float in [1.35, 1.1, 1.7]:
		for tour: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.7, -1.7, 2.6]:
			var p := moi + Vector3(-sin(face + tour), 0, -cos(face + tour)) * loin
			var sol: Vector3 = promenade.sol(p)
			if absf(sol.y - moi.y) < 0.4 and joueur._place_libre(sol) and Chemin._se_voient(moi, sol, espace):
				if not _expose(sol):
					return sol
				if faute_de_mieux == Vector3.INF:
					faute_de_mieux = sol
	if faute_de_mieux != Vector3.INF:
		return faute_de_mieux
	return promenade.sol(moi + Vector3(-sin(face), 0, -cos(face)) * 0.9)


func _poser_la_butte() -> void:
	var n := Node3D.new()
	n.name = "Terre"
	add_child(n)
	var ou := _devant_lui()
	n.global_position = ou
	var d := joueur.global_position - ou
	n.basis = Relief.assiette(Basis(Vector3.UP, atan2(d.x, d.z)), ou.x, ou.z, 0.9)
	var butte := Trouvailles.maille("butte", true)
	butte.name = "Butte"
	n.add_child(butte)
	Trouvailles.eclairer(butte, histoire.trouvailles.lumiere())
	_trou["noeud"] = n
	_trou["ou"] = ou
	butte.scale = Vector3(0.2, 0.05, 0.2)
	create_tween().tween_property(butte, "scale", Vector3.ONE, 0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_gerbe(ou + Vector3(0, 0.1, 0), Color("7a5236"), 14)


## Le GPS a bougé, ou le roi : la terre se remue de nouveau à ses pieds.
func _suivre_le_roi(delta: float) -> void:
	var loin := joueur.global_position.distance_to(_trou["ou"])
	_seul = _seul + delta if loin > LOIN and Vector2(joueur.velocity.x, joueur.velocity.z).length() < 0.4 else 0.0
	if _seul > 1.0:
		_seul = 0.0
		_trou["noeud"].queue_free()
		_poser_la_butte()


## La terre se referme, et le coffret avec elle.
func _reboucher(attente := 0.0) -> void:
	if _trou.is_empty():
		return
	var n: Node3D = _trou["noeud"]
	_trou = {}
	_dedans = 0.0
	if not is_instance_valid(n):
		return
	var tw := n.create_tween()
	tw.tween_interval(attente)
	tw.tween_property(n, "position:y", n.position.y - 0.75, 0.6).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tw.tween_callback(n.queue_free)


func creuser() -> bool:
	if action() == "":
		return false
	_affaire = true
	joueur.se_lever()
	joueur.bloque = true
	joueur.velocity = Vector3.ZERO
	await _prendre_sa_place()
	joueur.tenir("fouiller")
	histoire.annoncer(Repliques.tirer("tresors/creuser", textes["creuser"]), 4.0)
	var butte := (_trou["noeud"] as Node3D).get_node("Butte") as Node3D
	for k in 4:
		Sons.jouer("fouille", -5.0, 0.86 + 0.07 * k)
		_gerbe(_trou["ou"] + Vector3(0, 0.12, 0), Color("7a5236"), 20)
		create_tween().tween_property(butte, "scale", Vector3(1.0 + 0.05 * k, 0.86 - 0.17 * k, 1.0 + 0.05 * k), 0.3)
		await get_tree().create_timer(0.62).timeout
	joueur.lacher()
	await _sortir_le_coffret()
	await _fin_de_la_voix(4.0)
	if _trou.has("petit"):
		await _un_petit()
		_affaire = false
		joueur.bloque = false
	else:
		_affaire = false
		_jouer("etape", _coffret, 0.62, _question(etape()))
		_cadrer_le_coffret()
	return true


## Un pas en arrière, ou en avant : le coffret doit pouvoir sortir de terre, et le roi se pencher dessus.
func _prendre_sa_place() -> void:
	var ou: Vector3 = _trou["ou"]
	var d := joueur.global_position - ou
	d.y = 0.0
	if d.length() < 0.05:
		d = (joueur.get("corps_visuel") as Node3D).global_basis.z
	var vers: Vector3 = promenade.sol(ou + d.normalized() * RECUL)
	if absf(d.length() - RECUL) > 0.15 and absf(vers.y - joueur.global_position.y) < 0.5 and joueur._place_libre(vers):
		var tw := create_tween()
		tw.tween_property(joueur, "global_position", vers, 0.3)
		await tw.finished
	histoire._tourner_vers(joueur.get("corps_visuel"), ou)


func _fin_de_la_voix(au_plus: float) -> void:
	var t := 0.0
	while Sons.parle() and t < au_plus:
		t += get_process_delta_time()
		await get_tree().process_frame


func _sortir_le_coffret() -> void:
	var n: Node3D = _trou["noeud"]
	_coffret = Node3D.new()
	_coffret.name = "Coffret"
	_coffret.set_meta("bulle", 0.62)
	n.add_child(_coffret)
	var lui := n.to_local(joueur.global_position)
	_coffret.rotation.y = atan2(lui.x, lui.z)
	var corps := Trouvailles.maille("coffret", true)
	_coffret.add_child(corps)
	_couvercle = Trouvailles.maille("couvercle", true)
	_couvercle.position = Vector3(0, 0.27, -0.20)
	_coffret.add_child(_couvercle)
	for mi: MeshInstance3D in [corps, _couvercle]:
		Trouvailles.eclairer(mi, histoire.trouvailles.lumiere())
	_ouvert = false
	_angle = 0.0
	_coffret.position.y = -0.62
	Sons.jouer("meuble_leve", -4.0)
	var tw := create_tween()
	tw.tween_property(_coffret, "position:y", 0.10, 0.55).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	await tw.finished
	Sons.jouer("meuble_pose", -8.0, 1.2)


## Une poignée de terre, ou d'or.
func _gerbe(ou: Vector3, teinte: Color, combien: int) -> void:
	var p := CPUParticles3D.new()
	var m := SphereMesh.new()
	m.radius = 0.028
	m.height = 0.045
	m.radial_segments = 5
	m.rings = 2
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var l: Vector3 = histoire.trouvailles.lumiere()
	mat.albedo_color = Color(teinte.r * l.x, teinte.g * l.y, teinte.b * l.z)
	m.material = mat
	p.mesh = m
	p.amount = combien
	p.lifetime = 0.85
	p.one_shot = true
	p.explosiveness = 0.92
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = 0.22
	p.direction = Vector3.UP
	p.spread = 48.0
	p.initial_velocity_min = 1.1
	p.initial_velocity_max = 2.7
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.5
	p.gravity = Vector3(0, -7.0, 0)
	add_child(p)
	p.global_position = ou
	p.emitting = true
	p.finished.connect(p.queue_free)


## Le couvercle claque quand La Serrure parle, et s'ouvre en grand quand elle a son compte.
func _animer(delta: float) -> void:
	if not is_instance_valid(_couvercle):
		return
	var vise := 0.0
	if _ouvert:
		vise = 1.32
	elif _parle and Sons.parle() and histoire.dialogue.ouvert:
		vise = 0.03 + 0.24 * absf(sin(_temps * 11.0)) * (0.55 + 0.45 * sin(_temps * 4.3))
	_angle = lerpf(_angle, vise, 1.0 - exp(-(6.0 if _ouvert else 24.0) * delta))
	_couvercle.rotation.x = -_angle


func _replique(qui: Variant, _noeud: Dictionary) -> void:
	_parle = str(qui) == "La Serrure"
	if _parle and is_instance_valid(_coffret):
		histoire.dialogue._parleur = _coffret


func _ouvrir_le_couvercle() -> void:
	_ouvert = true
	Sons.jouer("planche_grince", -6.0, 1.15)
	Sons.jouer("jingle_bon", -5.0)
	if is_instance_valid(_coffret):
		Effets.aura(_coffret, 2.2)
		_gerbe(_coffret.global_position + Vector3(0, 0.35, 0), Color("f3c64a"), 26)


## La caméra par-dessus l'épaule du roi, assez basse pour regarder La Serrure dans les yeux.
func _cadrer_le_coffret() -> void:
	var cam: Camera3D = histoire.camera_dialogue
	if Casque.en_ville() or cam == null or not cam.current:
		return
	var c := _coffret.global_position
	var dir := joueur.global_position - c
	dir.y = 0.0
	dir = dir.normalized()
	var cote := dir.cross(Vector3.UP)
	var espace := get_world_3d().direct_space_state
	for essai: Array in [[2.15, 1.05], [2.15, -1.05], [1.6, 0.8], [1.6, -0.8]]:
		var p: Vector3 = c + dir * float(essai[0]) + cote * float(essai[1]) + Vector3(0, 1.22, 0)
		if espace.intersect_ray(PhysicsRayQueryParameters3D.create(c + Vector3(0, 0.6, 0), p, 1, [joueur.get_rid()])).is_empty():
			cam.global_position = p
			break
	cam.look_at(c + dir * 0.10 - Vector3(0, 0.16, 0))


# --- La question de La Serrure --------------------------------------------------------------------------------------------------------

func _dit_par_la_serrure(sorte: String) -> String:
	return Repliques.tirer("tresors/" + sorte, textes["serrure"][sorte])


## La scène de l'étape : elle salue, elle demande ; chaque erreur retire une réponse, et la bonne ouvre le coffret.
func _question(e: Dictionary) -> Dictionary:
	var noeuds := {"vrai": _nd("Pixel", e["vrai"])}
	var debut := "salut"
	if not faits.has("rencontre"):
		faits["rencontre"] = true
		debut = _a_la_file(noeuds, textes["serrure"]["rencontre"], "question")
	var c: Dictionary = chasses[chasse]
	if rang(chasse) + 1 < c["etapes"].size():
		noeuds["vrai"]["suite"] = "enigme"
		noeuds["enigme"] = _nd("René", paroles(c["etapes"][rang(chasse) + 1]["enigme"]))
	_ordre.shuffle()
	return {"debut": debut, "noeuds": noeuds, "source": _suite.bind(e)}


## Le reste s'écrit à mesure, selon ce que répond le joueur : « question12 », c'est la question sans les réponses 1 et 2.
func _suite(id: String, e: Dictionary) -> Dictionary:
	var sans := id.lstrip("abcdefghijklmnopqrstuvwxyz")
	var n := {}
	match id.trim_suffix(sans):
		"salut":
			n = _nd("La Serrure", _dit_par_la_serrure("salut"), "question")
		"question":
			n = _nd("La Serrure", e["question"])
			n["muet"] = sans != ""
			n["choix"] = []
			for i: int in _ordre:
				if not str(i) in sans:
					n["choix"].append({"texte": e["reponses"][i][0], "vers": "juste" if i == 0 else "faux%s%d" % [sans, i]})
		"faux":
			n = _nd("La Serrure", e["reponses"][int(sans.right(1))][1], "encore" + sans)
		"encore":
			n = _nd("La Serrure", _dit_par_la_serrure("derniere" if sans.length() > 1 else "encore"), "question" + sans)
		"juste":
			n = _nd("La Serrure", _dit_par_la_serrure("juste"), "vrai")
			n["effets"] = ["tresor:juste"]
	return n


static func _nd(qui: String, texte: String, suite := "") -> Dictionary:
	return {"qui": qui, "texte": texte, "redite": true, "suite": suite}


## Des répliques l'une après l'autre ; rend la première.
static func _a_la_file(noeuds: Dictionary, lignes: Array, ensuite := "") -> String:
	for k in lignes.size():
		noeuds["ligne%d" % k] = _nd(lignes[k][0], lignes[k][1], "ligne%d" % (k + 1) if k < lignes.size() - 1 else ensuite)
	return "ligne0"


# --- Ce qu'on y gagne ------------------------------------------------------------------------------------------------------------------

func _franchir(lettre: String) -> void:
	franchies[chasse] = String(franchies.get(chasse, "")) + lettre
	Chronique.noter("coffres")
	_nouvelle_etape()
	_reboucher(1.2)
	if rang(chasse) >= chasses[chasse]["etapes"].size():
		_finir_la_chasse()
	histoire.sauvegarder()


func _finir_la_chasse() -> void:
	var id := chasse
	var c: Dictionary = chasses[id]
	var lettres := String(franchies[id])
	var premiere := not finies.has(id)
	var sur_place := lettres.count("d") >= lettres.length() - 1
	finies[id] = maxi(int(finies.get(id, 1)), 2 if sur_place else 1)
	franchies.erase(id)
	chasse = ""
	histoire._rafraichir()
	var pieces := int(c["pieces"]) if premiere else int(c["pieces"]) / 3
	histoire.survie.argent += pieces
	if premiere:
		_ranger(c["objet"])
	Sons.jouer("jingle_quete")
	Sons.jouer("pieces", -3.0)
	var gain := "%s, et %s dans la remise." % [histoire.survie.euros(pieces), Trouvailles.fiche(c["objet"])["le"]] if premiere else "%s, et le plaisir de marcher." % histoire.survie.euros(pieces)
	_feter(c["nom"], gain + (" Trouvé sur place, avec de vraies jambes." if sur_place else ""), c["objet"])
	histoire.annoncer(String(c["fin"]) if premiere else phrase("fin"), 7.5)
	_adieu = INF


## Une récompense va dans la remise : on la pose dans un squat, comme tout ce que la rue donne.
func _ranger(nom: String) -> void:
	histoire.squats.remise[nom] = int(histoire.squats.remise.get(nom, 0)) + 1


## Un petit trésor : pas de question, quelques pièces, et une remarque.
func _un_petit() -> void:
	_ouvrir_le_couvercle()
	petits["pris"].append(int(_trou["petit"]))
	Chronique.noter("coffres")
	var pieces := int(randf_range(PETITES_PIECES[0], PETITES_PIECES[1]) / 10.0) * 10
	await get_tree().create_timer(0.5).timeout
	histoire.survie.argent += pieces
	Sons.jouer("pieces", -2.0)
	histoire.annoncer("%s\n%s" % [histoire.survie.euros(pieces), Repliques.tirer("tresors/petites", textes["petites"])], 6.0)
	await get_tree().create_timer(1.6).timeout
	_trou["fini"] = true
	_reboucher(1.4)
	if _guide and chasse == "":
		_guide = false
	histoire.sauvegarder()
	if reste_du_jour().is_empty():
		_dire_plus_tard(Repliques.tirer("tresors/petites_finies", textes["petites_finies"]))


func _dire_plus_tard(mots: String) -> void:
	await _fin_de_la_voix(8.0)
	await get_tree().create_timer(1.0).timeout
	histoire.annoncer(mots, 6.0)


## Le nom du trésor en grand, son dessin, et ce qu'il rapporte. Le roi garde ses jambes pendant ce temps.
func _feter(nom: String, idee: String, objet: String) -> void:
	var carton: CanvasLayer = histoire.squats._carton(nom, idee)
	var tout := carton.get_child(0) as Control
	tout.offset_top = -HAUSSE          # la place du bandeau, où quelqu'un a sûrement quelque chose à dire
	tout.offset_bottom = -HAUSSE
	var gloire := Control.new()
	gloire.anchor_left = 0.5
	gloire.anchor_right = 0.5
	gloire.anchor_top = 0.62
	gloire.anchor_bottom = 0.62
	gloire.offset_top = -112.0
	gloire.offset_bottom = -112.0
	gloire.mouse_filter = Control.MOUSE_FILTER_IGNORE
	gloire.draw.connect(_rayonner.bind(gloire))
	tout.add_child(gloire)
	var im := Apparence.vignette("lys", 210)
	im.texture = Apparence.objet(objet, "trouvailles")
	im.position = Vector2(-105, -105)
	im.pivot_offset = Vector2(105, 105)
	gloire.add_child(im)
	im.scale = Vector2.ONE * 0.6
	_fete = _temps + 6.9
	var tw := create_tween()
	tw.tween_property(tout, "modulate:a", 1.0, 0.45)
	tw.parallel().tween_property(im, "scale", Vector2.ONE, 0.6).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(5.2)
	tw.tween_property(tout, "modulate:a", 0.0, 0.7)
	tw.tween_callback(carton.queue_free)


## Derrière le trésor, un soleil de vitrail, immobile.
func _rayonner(g: Control) -> void:
	for k in 5:
		g.draw_circle(Vector2.ZERO, 128.0 - 14.0 * k, Color(0.11, 0.09, 0.19, 0.16))
	for k in 16:
		var a := TAU * k / 16.0
		var long := 148.0 if k % 2 == 0 else 126.0
		g.draw_colored_polygon(PackedVector2Array([Vector2.from_angle(a - 0.075) * 74.0, Vector2.from_angle(a) * long, Vector2.from_angle(a + 0.075) * 74.0]), Color(Apparence.OR_CLAIR, 0.62))
	g.draw_circle(Vector2.ZERO, 96.0, Color(Apparence.OR_CLAIR, 0.30))
	g.draw_arc(Vector2.ZERO, 96.0, 0.0, TAU, 64, Color(Apparence.OR_CLAIR, 0.85), 3.0, true)


## Huit coffres sur huit : La Serrure n'a plus rien à garder.
func _faire_ses_adieux() -> void:
	_affaire = true
	_trou = {"cle": "adieu", "lieu": {"ou": [joueur.global_position.x, joueur.global_position.z], "rayon": 400.0}}
	_poser_la_butte()
	await get_tree().create_timer(0.7).timeout
	await _sortir_le_coffret()
	_affaire = false
	var noeuds := {}
	_jouer("adieu", _coffret, 0.62, {"debut": _a_la_file(noeuds, textes["serrure"]["adieu"]), "noeuds": noeuds})
	_cadrer_le_coffret()


# --- Pixel dit où tourner ------------------------------------------------------------------------------------------------------------------

## Le prochain coin du chemin (un point par mètre) à partir de `de`, dans les `sur` mètres : [où, angle], positif à droite.
static func coin(chemin: PackedVector3Array, de: int, sur: int) -> Array:
	var mieux := 0.0
	var ou := -1
	for k in range(maxi(de, 6), mini(de + sur, chemin.size() - 7)):
		var a := chemin[k] - chemin[k - 6]
		var b := chemin[k + 6] - chemin[k]
		var angle := Vector2(a.x, a.z).angle_to(Vector2(b.x, b.z))        # x à l'est, z au sud : tourner à droite augmente l'angle
		if absf(angle) > absf(mieux):
			mieux = angle
			ou = k
		elif ou >= 0 and absf(mieux) > 0.66 and k > ou + 8:
			break
	return [ou, mieux] if absf(mieux) > 0.66 else []


## Dehors, on ne marche pas les yeux sur l'écran : la route se dit, chaque coin une seule fois.
func _souffler(delta: float) -> void:
	_souffle -= delta
	if _souffle > 0.0 or Sons.parle():
		return
	_souffle = 0.35
	var fil: Node3D = histoire.guide
	if fil.vise.get("cle") != "tresor" or fil.chemin.size() < 3:
		return
	if fil._but != _fil_dit or _virage > fil.chemin.size():
		_fil_dit = fil._but
		_virage = -100
	var ici: Vector2 = promenade.vrai
	if _pas_vu == Vector2.INF:
		_pas_vu = ici
	elif ici.distance_to(_pas_vu) > 8.0:
		_sens = ici - _pas_vu
		_pas_vu = ici
	var s := int(fil._s)
	var bout: int = fil.chemin.size() - 1
	if bout - s < 26 and not _dits.has("presque"):
		_dits["presque"] = true
		promenade.prevenir("presque", 20.0)
		return
	var devant: Vector3 = fil.chemin[mini(s + 8, bout)] - fil.chemin[s]
	if promenade.en_marche() and _sens.length() > 6.0 and devant.length() > 4.0 and absf(_sens.angle_to(Vector2(devant.x, devant.z))) > 2.2:
		promenade.prevenir("demi_tour", 30.0)
		_sens = Vector2.ZERO
		return
	var c := coin(fil.chemin, s + 1, 34)
	if not c.is_empty() and int(c[0]) - s < 17 and absi(int(c[0]) - _virage) > 9:
		_virage = c[0]
		_dits.erase("tout_droit")
		promenade.prevenir("droite" if c[1] > 0.0 else "gauche", 1.0)
	elif c.is_empty() and not _dits.has("tout_droit") and s > _virage + 6 and coin(fil.chemin, s + 1, 75).is_empty() and bout - s > 80:
		_dits["tout_droit"] = true
		promenade.prevenir("tout_droit", 25.0)
