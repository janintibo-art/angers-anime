extends "res://scripts/page.gd"
## La carte du royaume (carte.gd) et, à droite, de quoi s'en servir : ce qu'on veut y voir, un lieu ou une boutique à
## chercher, et la fiche de ce qu'on a touché, avec les façons d'y aller. « Me guider » lance la pelote (guide.gd).

const Carte := preload("res://scripts/carte.gd")
const Chemin := preload("res://scripts/chemin.gd")
const Guide := preload("res://scripts/guide.gd")
const Relief := preload("res://scripts/relief.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Medaillons := preload("res://scripts/medaillons.gd")
const Album := preload("res://scripts/album.gd")
const Dessous := preload("res://scripts/dessous.gd")
const Fonds := preload("res://scripts/fonds.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Clavier := preload("res://scripts/clavier_casque.gd")
## Ce qu'on peut montrer sur la carte : le nom, le dessin.
const FILTRES := {"marchands": ["Marchands", "ecu"], "visites": ["À visiter", "chateau"], "domaine": ["Le domaine", "banniere"], "sommets": ["Les toits", "sommet"],
	"arrets": ["Trams et bus", "tram"], "taxis": ["Taxis", "taxi"], "gens": ["Les gens", "gens"], "dessous": ["Le dessous", "plaque"], "souvenirs": ["Souvenirs", "souvenir"]}
const ENSEIGNES := {"boulangere": "croissant_beurre", "libraire": "livre", "cafetier": "cafe", "fleuriste": "bouquet", "epicier": "pomme", "vendeuse": "casquette",
	"dede": "de20", "maud": "manga", "griotte": "guignolet", "fromagere": "fromage", "boucher": "rillettes", "poissonniere": "friture", "barbier": "barbe",
	"opticienne": "lunettes", "cordonnier": "semelles", "fripiere": "bob", "caviste": "rose", "glacier": "glace", "friturier": "frites", "kiosquiere": "gazette",
	"zephirine": "conserve_air", "pharmacienne": "pastilles", "patissiere": "cremet", "crepiere": "crepe", "kebabier": "kebab", "buraliste": "grattage",
	"merciere": "echarpe", "luthier": "mirliton", "quincaillier": "niveau", "selim": "clementine", "lulu": "poulet_roti", "basile": "tomate", "suzon": "limonade",
	"justin": "marrons"}
const SALLES := {"logis": "trone", "chapelle": "cathedrale", "apocalypse": "peste", "ronde": "chateau", "cathedrale": "cathedrale", "theatre": "theatre", "commerce_guet": "guet",
	"collegiale": "collegiale", "toussaint": "toussaint", "trinite": "trinite", "ronceray": "ronceray", "tour_aubin": "tour_aubin", "pince": "pince",
	"aubin_pdc": "aubin_pdc", "chateau_pdc": "chateau_pdc", "maurille": "maurille", "erigne": "erigne", "venant": "venant",
	"eveche": "eveche", "museum": "museum", "esviere": "esviere", "madeleine": "madeleine", "leonard": "leonard", "gemmes": "gemmes",
	"belligan": "belligan", "baumette": "baumette", "chanze": "chanze"}
const MOYENS := {"pied": ["fleche", "À pied"], "tram": ["tram", "Tram"], "bus": ["bus", "Bus"], "taxi": ["taxi", "Taxi"], "dessous": ["echelle", "Par en dessous"]}
const TROP := 14                 # au-delà, une liste ne se lit plus

static var filtres := {"marchands": true, "visites": true, "domaine": false, "sommets": false, "arrets": false, "taxis": false, "gens": false, "dessous": false, "souvenirs": false}

var carte: Carte
var _jamais_vue := true
var _guide: Guide
var _panneau: VBoxContainer
var _ici := Callable()                 # ce que montre le panneau, et d'où l'on vient : « Retour » y remonte
var _retours: Array[Callable] = []
var _boutiques := []
var _metiers := PackedStringArray()
var _vues: Array[Dictionary] = []      # repères d'une recherche, à la place des filtres
var _choisi := {}
var _moyens := []
var _moyen := 0
var _cherche := ""
var _attend_les_rues := false


func batir() -> void:
	_guide = histoire.guide
	_metiers = PackedStringArray(_guide.donnees["metiers"])
	var h := Papeterie.rangee(14)
	Papeterie.remplir(self, h)
	var cadre := Papeterie.plein(Papeterie.fiche(Vector2(6, 6))) as PanelContainer
	h.add_child(cadre)
	carte = Carte.new()
	cadre.add_child(carte)
	if not carte.preparer():
		cadre.add_child(Papeterie.texte("La carte a pris l'eau : il manque donnees/carte.bin.", 24))
		carte.visible = false
	carte.touche_en.connect(_toucher)
	_boutiques = carte.boutiques()
	var boutons := Papeterie.colonne(8)
	boutons.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	boutons.size_flags_vertical = Control.SIZE_SHRINK_END
	cadre.add_child(boutons)
	for b in [["plus", carte.grossir.bind(0.6), "Plus près"], ["moins", carte.grossir.bind(1.0 / 0.6), "Plus loin"], ["cible", _aller_au_roi, "Où suis-je ?"]]:
		var q := Papeterie.bouton("", b[1], b[0], "Reponse")
		q.tooltip_text = b[2]
		Papeterie.choisir(q, false)
		q.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		boutons.add_child(q)
	var f := Papeterie.fiche(Vector2(16, 14))
	f.custom_minimum_size.x = 360 if etroit() else 384
	_panneau = Papeterie.colonne(8)
	f.add_child(_panneau)
	h.add_child(f)


func entrer() -> void:
	carte.deplier()
	var ou := Fonds.sur_la_carte(_guide.depart())
	carte.placer_le_roi(ou, float(joueur().get("lacet")))
	filtres["dessous"] = histoire.dessous.dedans()        # sous la ville, c'est le plan du dessous qu'on veut voir
	_descendre()
	carte.viser(Vector2(ou.x, ou.z), 560.0 if _jamais_vue or carte.champ > 3000.0 else 0.0, true)
	_jamais_vue = false
	_vues.clear()
	_choisir({})
	_accueil()


func ranger() -> void:
	carte.ranger()
	Album.ranger()


## La carte s'éteint, et les galeries que le roi connaît s'allument : une tranche par endroit où il est passé.
func _descendre() -> void:
	var d: Node3D = histoire.dessous
	var galeries := []
	var salles := []
	if filtres["dessous"]:
		for g: String in d.chemins:
			var faites := String(d.chemins[g])
			var long := Dessous.longueur(g)
			var debut := -1
			for k in faites.length() + 1:
				var vue := k < faites.length() and faites[k] == "1"
				if vue and debut < 0:
					debut = k
				elif not vue and debut >= 0:
					galeries.append(_troncon(g, debut * Dessous.TRANCHE, minf(k * Dessous.TRANCHE, long)))
					debut = -1
		for n: String in Dessous.plan()["salles"]:
			if d.vus.has(n):
				var c := PackedVector2Array()
				var bord: Vector3 = Fonds.RECOLLE if n in Fonds.AU_BOUT else Vector3.ZERO
				for q: Array in Dessous.plan()["salles"][n]["contour"]:
					c.append(Vector2(q[0] + bord.x, q[1] + bord.z))
				salles.append(c)
	carte.descendre(filtres["dessous"], galeries, salles, _ligne_du_fond() if filtres["dessous"] and d.fonds.ligne_connue() else PackedVector3Array())


## Six kilomètres sous les champs : personne n'en a gardé le tracé, le livre se contente d'une courbe.
static func _ligne_du_fond() -> PackedVector3Array:
	var t := PackedVector3Array()
	var de: Vector3 = Fonds.Mineurs.repere("s_halte", "draisine").origin
	var a := Fonds.sur_la_carte(Fonds.Mineurs.repere("s_recette", "draisine").origin)
	var cote := (a - de).cross(Vector3.UP).normalized() * de.distance_to(a)
	for k in 61:
		var u := k / 60.0
		t.append(de.lerp(a, u) + cote * (0.07 * sin(PI * u) + 0.018 * sin(TAU * 1.5 * u) * sin(PI * u)))
	return t


static func _troncon(galerie: String, de: float, a: float) -> PackedVector3Array:
	var t := PackedVector3Array()
	var n := maxi(ceili((a - de) / 3.0), 1)
	for k in n + 1:
		t.append(Fonds.sur_la_carte(Dessous.au_long(galerie, lerpf(de, a, float(k) / n))[0]))
	return t


func joueur() -> Node3D:
	return principal.get_node("Joueur")


func rafraichir() -> void:
	_poser_les_reperes()


func reculer() -> bool:
	if _retours.is_empty():
		return false
	_ici = _retours.pop_back()
	_ici.call()
	return true


## Un autre panneau, d'où l'on pourra revenir. D'une fiche à l'autre, on n'empile pas.
func _aller(vers: Callable) -> void:
	if _ici.is_valid() and _ici.get_method() != &"_ouvrir_la_fiche":
		_retours.append(_ici)
	_ici = vers
	vers.call()


func _aller_au_roi() -> void:
	var ou := Fonds.sur_la_carte(_guide.depart())
	carte.viser(Vector2(ou.x, ou.z), 700.0)


# --- Les repères ------------------------------------------------------------------------------------------

func _poser_les_reperes() -> void:
	var l: Array[Dictionary] = []
	var q := _guide.but_de_la_quete()
	if not q.is_empty():
		l.append({"sorte": "quete", "place": q["ou"], "nom": "But de la quête", "texture": Apparence.icone("lys"), "cote": 50.0, "toujours": true, "but": q})
	if _guide.banniere != Vector3.INF:
		l.append({"sorte": "banniere", "place": _guide.banniere, "nom": "Votre bannière", "texture": Apparence.objet("banniere"), "cote": 54.0, "toujours": true})
	for maison in histoire.logis.invites:
		l.append(_repere_d_ami(maison))
	for id in histoire.squats.decouvertes():
		l.append(_repere_de_maison(id))
	# La caserne, quand on l'a vue, et chaque cheval que le roi a laissé quelque part (ecurie.gd).
	for c in histoire.ecurie.sur_la_carte():
		l.append({"sorte": "cheval", "place": c["ou"], "nom": c["nom"], "texture": Apparence.objet("cheval"), "cote": 50.0 if c["caserne"] else 44.0, "toujours": true,
			"ecrit": true, "ecrit_sous": 2600.0 if c["caserne"] else 5200.0, "dit": c["dit"], "details": c["details"]})
	if _vues.is_empty():
		for cle in FILTRES:
			# Le plan du dessous se lit seul : la ville d'en haut attend qu'il se referme.
			if filtres[cle] and (cle == "dessous" or not filtres["dessous"]):
				l.append_array(call("_" + cle))
	else:
		l.append_array(_vues)
	# Celui qu'on a choisi reste choisi : c'est le même lieu, redessiné.
	if not _choisi.is_empty():
		var meme := l.filter(func(r: Dictionary) -> bool: return r["place"] == _choisi["place"] and r["nom"] == _choisi["nom"])
		if meme.is_empty():
			l.push_front(_choisi)
		else:
			_choisi = meme[0]
	carte.noms.reperes = l
	carte.noms.choisi = _choisi
	carte.noms.queue_redraw()


func _marchands(seulement := []) -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	for id in histoire.survie.donnees["boutiques"]:
		if not seulement.is_empty() and not id in seulement:
			continue
		var b: Dictionary = histoire.survie.donnees["boutiques"][id]
		var piece := String(((histoire.donnees["pnj"] as Dictionary).get(id, {}) as Dictionary).get("piece", ""))
		var ou: Variant = histoire.lieux.get("porte_" + piece if piece != "" else id)
		if ou == null and id in histoire.habitants.postes:
			ou = histoire.habitants.place_de(id)       # un habitant devant sa boutique, dans sa baraque, dans son kiosque
		if ou != null:
			l.append({"sorte": "marchand", "place": ou, "nom": String(b.get("titre", "")), "texture": Apparence.objet(ENSEIGNES.get(id, "boutique")), "cote": 44.0, "ecrit": true, "ecrit_sous": 700.0,
				"jusque": 5200.0 if seulement.is_empty() else 1.0e9, "id": id, "porte": piece != ""})
	return l


func _visites() -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	for id in SALLES:
		if histoire.lieux.has("porte_" + id):
			l.append({"sorte": "visite", "place": histoire.lieux["porte_" + id], "nom": String((histoire.interieurs.get("portes") as Dictionary)[id]["nom"]), "texture": Apparence.objet(SALLES[id]), "cote": 44.0,
				"ecrit": true, "ecrit_sous": 620.0, "porte": true})
	return l


func _domaine() -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	for tour: Node in [histoire.domaine, histoire.couchant]:
		for nom in tour.lieux:
			l.append(_lieu_du_tour(tour, nom))
	return l


## Un lieu du tour du domaine (au sud) ou du tour du couchant (à l'ouest).
func _lieu_du_tour(tour: Node, nom: String) -> Dictionary:
	var vu: bool = tour.vu(nom)
	return {"sorte": "domaine", "tour": tour.rubrique, "place": tour.lieux[nom], "nom": nom, "texture": Apparence.objet("chateau" if nom.begins_with("Château") else "banniere"), "cote": 46.0, "ecrit": true, "ecrit_sous": 5200.0,
			"teinte": Color.WHITE if vu else Color(0.62, 0.62, 0.70, 0.85), "fait": vu}


func _sommets() -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	var liste: Dictionary = histoire.sommets.liste()
	for nom in liste:
		var fait: bool = histoire.sommets.atteint(nom)
		l.append({"sorte": "sommet", "place": Relief.au_sol(Vector3(liste[nom]["ou"][0], 0, liste[nom]["ou"][1])), "nom": nom, "texture": Apparence.objet("sommet"), "cote": 46.0, "ecrit": true, "ecrit_sous": 1500.0,
			"teinte": Color.WHITE if fait else Color(0.62, 0.62, 0.70, 0.85), "fait": fait, "haut": liste[nom]["haut"]})
	return l


func _arrets() -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	for a in histoire.survie.transports.arrets:
		l.append({"sorte": String(a["sorte"]), "place": a["ou"], "nom": String(a["nom"]).trim_suffix(", retour"), "texture": Apparence.objet(String(a["sorte"])), "cote": 34.0, "ecrit": true, "ecrit_sous": 1100.0, "jusque": 6500.0})
	return l


func _taxis() -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	for s in histoire.survie.transports.stations:
		l.append({"sorte": "taxi", "place": s["josiane"], "nom": "Taxi : " + String(s["nom"]), "texture": Apparence.objet("taxi"), "cote": 40.0, "ecrit": true, "ecrit_sous": 1500.0})
	return l


## Une porte qui s'ouvre pour le roi : son carton tant qu'il n'y est pas allé, une maison ensuite.
func _repere_d_ami(maison: String) -> Dictionary:
	var but: Dictionary = histoire.logis.but(maison)
	var venu: bool = histoire.logis.faites.has(maison)
	return {"sorte": "ami", "maison": maison, "place": but["ou"], "porte": but["porte"], "nom": but["nom"], "texture": Apparence.objet("maison_amie" if venu else "invitation"), "cote": 48.0,
		"toujours": not venu, "ecrit": true, "ecrit_sous": 1500.0}


## Une maison condamnée : grise tant qu'elle a ses planches.
func _repere_de_maison(id: String) -> Dictionary:
	var but: Dictionary = histoire.squats.but(id)
	var ouverte: bool = histoire.squats.ouvert(id)
	return {"sorte": "squat", "maison": id, "place": but["ou"], "porte": true, "nom": histoire.squats.nom_dit(id), "texture": Apparence.icone("squat"), "cote": 48.0, "ecrit": true, "ecrit_sous": 1500.0,
		"teinte": Color.WHITE if ouverte else Color(0.62, 0.62, 0.70, 0.85)}


## Un souvenir du roi : grisé tant que l'aiguille attend.
func _repere_de_souvenir(id: String) -> Dictionary:
	var f: Dictionary = histoire.souvenirs.fiches[id]
	var eu: bool = histoire.souvenirs.trouve(id)
	return {"sorte": "souvenir", "id": id, "place": histoire.souvenirs.place(id), "nom": String(f["titre"] if eu else f["ou"]), "texture": Apparence.objet("souvenir"), "cote": 44.0, "ecrit": true, "ecrit_sous": 1500.0,
		"teinte": Color.WHITE if eu else Color(0.62, 0.62, 0.70, 0.85), "fait": eu}


func montrer_un_souvenir(id: String) -> void:
	filtres["souvenirs"] = true
	montrer(_repere_de_souvenir(id))


func _souvenirs() -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	if histoire.souvenirs.ouverts():
		for id: String in histoire.souvenirs.ordre:
			if histoire.souvenirs.trouve(id) or id in histoire.souvenirs.a_trouver():
				l.append(_repere_de_souvenir(id))
	return l


## Depuis la page des quêtes : même une maison que le roi n'a pas encore vue.
func montrer_une_maison(id: String) -> void:
	montrer(_repere_de_maison(id))


## Ceux que le roi connaît, là où ils sont, ou là où ils traînent d'habitude.
func _gens() -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	for id in histoire.rumeur.connus:
		if not histoire.habitants.ou_est(id).is_empty():
			l.append(_repere_de(id))
	return l


## Les plaques et les lieux du dessous que le roi connaît ; et tant que l'histoire l'y attend, l'endroit où elle l'attend.
func _dessous() -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	var d: Node3D = histoire.dessous
	var r: Node3D = d.royaume
	if r.etape == "vannes":
		for v: String in r.VANNES:
			if not r.vannes.has(v):
				l.append(_repere_du_but(v, "Une vanne à ouvrir", "vanne", r))
	else:
		var but: Dictionary = r.but()
		if not but.is_empty() and but["lieu"] != "":
			l.append(_repere_du_but(but["lieu"], but["nom"], "rat", r))
	var suite: Dictionary = d.fonds.but()
	if not suite.is_empty() and not l.any(func(q: Dictionary) -> bool: return q["lieu"] == suite["lieu"]):
		l.append(_repere_du_but(suite["lieu"], "L'ardoise du roi", "ardoise", d.fonds))
	for n: String in d.vus.keys() + d.ouvertes.keys().filter(func(k: String) -> bool: return not d.vus.has(k)):
		if not l.any(func(q: Dictionary) -> bool: return q["lieu"] == n):
			l.append(_repere_du_dessous(n))
	return l


func _repere_du_dessous(n: String) -> Dictionary:
	var d: Node3D = histoire.dessous
	var regard: bool = Dessous.plan()["regards"].has(n)
	var ouvert: bool = not regard or d.ouvertes.has(n)
	return {"sorte": "dessous", "lieu": n, "place": d.tampons.ou(n) if regard else Relief.au_sol(_milieu(n)), "nom": String(Dessous.textes()["lieux"][n]["nom"]),
		"texture": Album.rond(n) if n in Album.LIEUX else Apparence.objet("plaque"), "cote": 52.0 if n in Album.LIEUX else 38.0, "ecrit": true, "ecrit_sous": 1900.0 if n in Album.LIEUX else 800.0,
		"teinte": Color.WHITE if ouvert else Color(0.62, 0.62, 0.70, 0.85)}


## `recit` : l'histoire qui l'y attend (royaume.gd, fonds.gd).
func _repere_du_but(n: String, nom: String, dessin: String, recit: Node3D) -> Dictionary:
	var r := _repere_du_dessous(n)
	r["nom"] = nom
	r["texture"] = Apparence.objet(dessin)
	r["cote"] = 54.0
	r["toujours"] = true
	r["teinte"] = Color.WHITE
	r["but"] = recit
	return r


static func _milieu(salle: String) -> Vector3:
	var s: Vector3 = Fonds.RECOLLE if salle in Fonds.AU_BOUT else Vector3.ZERO
	var c: Array = Dessous.plan()["salles"][salle]["contour"]
	for q: Array in c:
		s += Vector3(q[0], 0, q[1]) / c.size()
	return s


## Depuis le journal : le plan du dessous, autour du roi s'il y est, sinon en entier.
func montrer_le_plan() -> void:
	filtres["dessous"] = true
	_descendre()
	_accueil()
	if not histoire.dessous.dedans():
		carte.viser(Vector2(-110.0, 60.0), 1500.0)


func montrer_un_dessous(n: String) -> void:
	filtres["dessous"] = true
	_descendre()
	montrer(_repere_du_dessous(n))


func _repere_de(id: String) -> Dictionary:
	var ou: Dictionary = histoire.habitants.ou_est(id)
	var connu: bool = histoire.rumeur.connus.has(id)
	return {"sorte": "gens", "id": id, "place": ou["ou"], "porte": ou["porte"], "nom": Repliques.majuscule(histoire.rumeur.nom_de(histoire.rumeur.cerveaux[id])), "la": ou["la"],
		"texture": Medaillons.image(id) if connu else Apparence.objet("gens"), "cote": 54.0, "ecrit": true, "ecrit_sous": 1300.0}


## Depuis la page « Gens » : où est cette personne.
func montrer_quelqu_un(id: String) -> void:
	montrer(_repere_de(id))


func _repere_de_boutique(b: Array) -> Dictionary:
	return {"sorte": "boutique", "place": Relief.au_sol(Vector3(b[0], 0, b[1])), "nom": String(b[3]), "texture": Apparence.objet("boutique"), "cote": 40.0, "ecrit": true, "ecrit_sous": 900.0, "metier": int(b[2])}


# --- Toucher la carte ---------------------------------------------------------------------------------------

func _toucher(place: Vector3, pixel: Vector2) -> void:
	var r: Dictionary = carte.noms.sous_le_doigt(pixel)
	if r.is_empty() and carte.champ < 900.0:
		# Rien de marqué là, mais peut-être la devanture d'une boutique.
		var mieux := carte.champ * 0.035
		for b in _boutiques:
			var d := Vector2(b[0] - place.x, b[1] - place.z).length()
			if d < mieux:
				mieux = d
				r = _repere_de_boutique(b)
	if r.is_empty():
		place = Relief.au_sol(place)
		r = {"sorte": "point", "place": place, "nom": Papeterie.phrase(_guide.nom_du_lieu(place)), "texture": Apparence.objet("cible"), "cote": 40.0, "toujours": true}
	montrer(r, false)


## Choisit un repère : sa fiche s'ouvre, et la carte s'en approche s'il le faut.
func montrer(r: Dictionary, approcher := true) -> void:
	_aller(_ouvrir_la_fiche.bind(r))
	if approcher:
		var p := Vector2(r["place"].x, r["place"].z)
		carte.viser(p, 650.0 if carte.champ > 1300.0 else 0.0)


func _choisir(r: Dictionary) -> void:
	_choisi = r
	_moyen = 0
	_moyens = []
	_poser_les_reperes()
	_tracer()


## Le fil d'or sur la carte : vers ce qu'on a choisi, sinon le chemin que suit la pelote.
func _tracer() -> void:
	var t := _guide.chemin
	if not _choisi.is_empty() and Chemin.pret():
		var vers: Vector3 = _choisi["place"]
		if _moyen > 0 and _moyen < _moyens.size():
			vers = _moyens[_moyen]["ou"]
		t = _guide.tout_le_chemin(vers, String(_choisi.get("lieu", "")))
	if histoire.dessous.fonds.ligne_connue():
		t = PackedVector3Array(Array(t).map(Fonds.sur_la_carte))
	carte.noms.chemin = t
	carte.noms.queue_redraw()


func _process(_delta: float) -> void:
	if _attend_les_rues and is_visible_in_tree() and Chemin.pret():
		_attend_les_rues = false
		if not _choisi.is_empty():
			_fiche()
	if is_visible_in_tree() and menu.get("_manette"):
		_a_la_manette(_delta)


## Le stick droit fait glisser la carte, les gâchettes l'approchent et l'éloignent.
func _a_la_manette(delta: float) -> void:
	var v := Input.get_vector(&"regard_gauche", &"regard_droite", &"regard_haut", &"regard_bas")
	if v.length() > 0.2:
		carte.viser(carte.centre + v * carte.champ * delta * 1.6)
	var z := Input.get_joy_axis(0, JOY_AXIS_TRIGGER_LEFT) - Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT)
	if absf(z) > 0.2:
		carte.grossir(pow(2.6, z * delta))


# --- Le panneau de droite --------------------------------------------------------------------------------------

func _nouveau(titre: String, dessous: String, dessin: String) -> void:
	Papeterie.vider(_panneau)
	var h := Papeterie.rangee(10)
	_panneau.add_child(h)
	h.add_child(Apparence.vignette_objet(dessin, 58))
	var c := Papeterie.large(Papeterie.colonne(-2)) as VBoxContainer
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(c)
	c.add_child(Papeterie.titre(titre, 25))
	if dessous != "":
		c.add_child(Papeterie.texte(dessous, 17, Papeterie.SEPIA))


func _pied_retour() -> void:
	_panneau.add_child(Papeterie.bouton("Retour", reculer, "", "Reponse"))


## Rien de choisi : où l'on est, et ce qu'on veut voir.
func _accueil() -> void:
	_retours.clear()
	_ici = _accueil
	_vues.clear()
	_choisir({})
	_nouveau("La carte", "Vous êtes ici : %s" % histoire.ou_est_il(), "carte")
	if _guide.guide():
		var p := Papeterie.fiche(Vector2(12, 10), "reponse_choisie")
		_panneau.add_child(p)
		var l := Papeterie.rangee(8)
		p.add_child(l)
		l.add_child(Apparence.vignette_objet("pelote", 44))
		l.add_child(Papeterie.large(Papeterie.texte("La pelote vous mène ici : %s" % _guide.vise["nom"], 18)))
		var b := Papeterie.bouton("Arrêter", func() -> void:
			_guide.cesser()
			_accueil())
		b.add_theme_font_size_override("font_size", 18)
		l.add_child(b)
	var but := _guide.but_de_la_quete()
	if not but.is_empty():
		_panneau.add_child(_ligne(Apparence.icone("lys"), "But de la quête", String(but["nom"]), montrer_la_quete))
	var attendu: Array = histoire.logis.attendu()
	if not attendu.is_empty():
		var r := _repere_d_ami(attendu[-1])
		_panneau.add_child(_ligne(r["texture"], "On vous attend", r["nom"], montrer.bind(r)))
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 8)
	g.add_theme_constant_override("v_separation", 8)
	for cle in FILTRES:
		var b := Papeterie.bouton(FILTRES[cle][0], _basculer.bind(cle), FILTRES[cle][1], "Reponse")
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.add_theme_font_size_override("font_size", 19)
		b.add_theme_constant_override("icon_max_width", 36)
		b.set_meta("filtre", cle)
		g.add_child(Papeterie.large(b))
	_panneau.add_child(Papeterie.defile(Papeterie.large(g)))      # sur un téléphone, quand la pelote et une invitation prennent leur place
	_montrer_les_filtres()
	_panneau.add_child(Papeterie.bouton("Chercher une boutique…", _aller.bind(_recherche), "loupe", "Reponse"))


func _basculer(cle: String) -> void:
	var sous: bool = filtres["dessous"]
	if sous and cle != "dessous":
		filtres["dessous"] = false           # il veut revoir la ville
		filtres[cle] = true
	else:
		filtres[cle] = not filtres[cle]
	_montrer_les_filtres()
	_poser_les_reperes()
	if sous != filtres["dessous"]:
		_descendre()
		if filtres[cle] and cle == "dessous" and carte.champ > 2200.0:
			carte.viser(Vector2(-110.0, 60.0), 1500.0)
	# Le domaine s'étend loin au sud et à l'ouest : autant le voir.
	if filtres[cle] and cle == "domaine" and carte.champ < 5000.0:
		carte.viser(Vector2(-200, 4000), 9500.0)


func _montrer_les_filtres() -> void:
	for b in _panneau.find_children("*", "Button", true, false):
		var cle := String(b.get_meta("filtre", ""))
		if cle != "":
			Papeterie.choisir(b, filtres[cle] and (cle == "dessous" or not filtres["dessous"]))


## Une ligne qu'on peut toucher : un dessin, un nom, un détail dessous.
func _ligne(dessin: Texture2D, nom: String, detail: String, action: Callable, choisie := false) -> Button:
	var b := Papeterie.carton(choisie)
	b.custom_minimum_size.y = maxf(Papeterie.haut(), 58.0)
	b.pressed.connect(action)
	var h := Papeterie.rangee(9)
	Papeterie.remplir(b, h, 8.0)
	h.add_child(Papeterie.image(dessin, 38))
	var c := Papeterie.large(Papeterie.colonne(-3)) as VBoxContainer
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(c)
	for t in [[nom, 19, Apparence.ENCRE], [detail, 16, Papeterie.SEPIA]]:
		if t[0] == "":
			continue
		c.add_child(Papeterie.court(Papeterie.texte(t[0], t[1], t[2], false)))
	return b


# --- La fiche d'un lieu ---------------------------------------------------------------------------------------------

func _ouvrir_la_fiche(r: Dictionary) -> void:
	_choisir(r)
	_fiche()


func _fiche() -> void:
	var r := _choisi
	_nouveau(r["nom"], _sorte(r), _dessin(r))
	var dedans := Papeterie.colonne(8)
	_panneau.add_child(Papeterie.defile(dedans))
	if r["sorte"] == "dessous" and r["lieu"] in Album.LIEUX and histoire.dessous.vus.has(r["lieu"]):
		var im := Papeterie.image(Album.photo(r["lieu"]), 10.0)
		im.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		im.custom_minimum_size = Vector2(0, 190)
		dedans.add_child(im)
	for t in _details(r):
		dedans.add_child(Papeterie.texte(t, 19))
	if not Chemin.pret():
		_attend_les_rues = true
		dedans.add_child(Papeterie.texte("La pelote démêle ses fils…", 18, Papeterie.SEPIA))
	else:
		if _moyens.is_empty():
			_moyens = _guide.itineraires(r["place"], String(r.get("lieu", "")))
		for i in _moyens.size():
			dedans.add_child(_ligne_de_trajet(_moyens[i], i))
	if r["sorte"] == "point":
		_panneau.add_child(Papeterie.bouton("Planter une bannière", _planter, "banniere", "Reponse"))
	elif r["sorte"] == "banniere":
		_panneau.add_child(Papeterie.bouton("Retirer la bannière", func() -> void:
			_guide.retirer_banniere()
			_accueil(), "", "Reponse"))
	var h := Papeterie.rangee(8)
	_panneau.add_child(h)
	h.add_child(Papeterie.bouton("Retour", reculer, "", "Reponse"))
	h.add_child(Papeterie.large(Papeterie.bouton("Me guider", _guider, "pelote")))


func _dessin(r: Dictionary) -> String:
	match r["sorte"]:
		"quete": return "quetes"
		"marchand": return ENSEIGNES.get(r["id"], "boutique")
		"visite": return "chateau"
		"domaine", "banniere": return "banniere"
		"point": return "cible"
		"gens": return "gens"
		"ami": return "maison_amie" if histoire.logis.faites.has(r["maison"]) else "invitation"
		"squat": return "squat"
		"cheval": return "cheval"
		"souvenir": return "souvenir"
		"dessous":
			if r.get("but") == histoire.dessous.fonds or r["lieu"] in Fonds.LIEUX:
				return "ardoise" if r.has("but") else "draisine"
			return "vanne" if r.has("but") and histoire.dessous.royaume.etape == "vannes" else ("rat" if r.has("but") or not Dessous.plan()["regards"].has(r["lieu"]) else "plaque")
		_: return String(r["sorte"]) if r["sorte"] in ["sommet", "tram", "bus", "taxi", "boutique"] else "inconnu"


func _sorte(r: Dictionary) -> String:
	match r["sorte"]:
		"quete": return String(histoire._quete(histoire.quete_active()).get("titre", ""))
		"marchand": return "%s, qui vend et qui achète" % String(histoire.donnees["pnj"][r["id"]]["nom"]).get_slice(",", 0)
		"visite": return "On peut entrer"
		"domaine": return "Le tour du %s : %s" % [r["tour"], "déjà vu" if r["fait"] else "à découvrir"]
		"sommet": return "Les toits du royaume : %s" % ("déjà gravi" if r["fait"] else "à gravir")
		"tram": return "Arrêt de tram"
		"bus": return "Arrêt de bus"
		"taxi": return "Josiane y attend. Josiane attend partout."
		"boutique": return _metiers[r["metier"]].get_slice("|", 0)
		"gens": return "Le fil d'or mène à %s" % ("sa porte" if r["porte"] else ("sa personne" if r["la"] else "son quartier"))
		"banniere": return "Près de : %s" % _guide.nom_du_lieu(r["place"])
		"ami": return "Cette porte vous est ouverte" if histoire.logis.faites.has(r["maison"]) else "On vous y attend"
		"squat": return histoire.squats.etat_dit(r["maison"])
		"cheval": return String(r["dit"])
		"souvenir": return "Un souvenir du roi, retrouvé" if r["fait"] else "Une aiguille d'or y attend le roi"
		"dessous": return _profondeur(r["lieu"])
	return "Un endroit comme un autre, donc très bien"


func _profondeur(n: String) -> String:
	var f: Dictionary = Dessous.plan()["regards"].get(n, Dessous.plan()["salles"].get(n, {}))
	var pave: float = Fonds.PAVE if n in Fonds.AU_BOUT else Relief.hauteur(f["x"], f["z"])
	return "À %d mètres sous le pavé" % maxi(roundi(pave - float(f["y"])), 2)


func _details(r: Dictionary) -> PackedStringArray:
	var l := PackedStringArray()
	match r["sorte"]:
		"dessous":
			if r.has("but"):
				l.append(String(Dessous.textes()["lieux"][r["lieu"]]["nom"]) + ".")
			if r.get("but") == histoire.dessous.fonds:
				l.append(histoire.dessous.fonds.objectif())
			if r["lieu"] in Fonds.AU_BOUT:
				l.append("La feuille s'arrêtait avant : ce bout-là est recollé. En vrai, il est près de trois kilomètres plus loin.")
			if Dessous.plan()["regards"].has(r["lieu"]):
				l.append("La plaque s'ouvre d'en haut comme d'en bas." if histoire.dessous.ouvertes.has(r["lieu"]) else "La plaque est coincée : on la pousse d'en dessous, une fois, et elle s'ouvre.")
		"cheval":
			l.append_array(PackedStringArray(r["details"]))
		"souvenir":
			if r["fait"]:
				var f: Dictionary = histoire.souvenirs.fiches[r["id"]]
				l.append("%s. %s" % [f["quand"], f["note"]])
		"quete":
			l.append(String(r["but"]["nom"]))
		"marchand":
			var b: Dictionary = histoire.survie.donnees["boutiques"][r["id"]]
			for q in [["vend", "Vend"], ["achete", "Achète"]]:
				var noms := (b.get(q[0], []) as Array).map(func(id: String) -> String: return String(histoire.survie.article(id).get("nom", id)))
				if not noms.is_empty():
					l.append("%s : %s." % [q[1], ", ".join(PackedStringArray(noms))])
		"gens":
			if histoire.rumeur.connus.has(r["id"]):
				l.append(String(histoire.rumeur.cerveaux[r["id"]].fiche["bio"]))
		"ami":
			l.append(String(histoire.logis.textes()[r["maison"]]["adresse"]))
			if histoire.logis.faites.has(r["maison"]):
				l.append("On y mange, on y dort, on y laisse ses affaires.")
		"squat":
			l.append(histoire.squats.idee_dite(r["maison"]))
		"sommet":
			l.append("Le toit est à %d mètres au-dessus de la rue." % roundi(float(r["haut"]) - Relief.hauteur(r["place"].x, r["place"].z)))
		"tram", "bus":
			var lignes := {}
			for m in histoire.survie.transports.vie.mobiles:
				if m.sorte == r["sorte"] and not m.noms.is_empty() and (m.noms as Array).any(func(n: String) -> bool: return n.trim_suffix(", retour") == r["nom"]):
					lignes["%s %s" % [String(m.sorte).capitalize(), m.ligne]] = true
			if not lignes.is_empty():
				l.append("Passe ici : %s." % ", ".join(PackedStringArray(lignes.keys())))
	return l


func _ligne_de_trajet(t: Dictionary, i: int) -> Button:
	var m: Array = MOYENS[t["moyen"]]
	var nom := "%s : %s" % [m[1], Guide.duree(t["secondes"])]
	var detail := Chronique.distance(t["metres"])
	if t["moyen"] in ["tram", "bus"]:
		nom = "%s %s : %s" % [m[1], t["ligne"], Guide.duree(t["secondes"])]
		detail = "%s, puis %s" % [String(t["de"]).trim_suffix(", retour"), String(t["vers"]).trim_suffix(", retour")]
	elif t["moyen"] == "taxi":
		detail = "%s, puis %s" % [t["de"], t["vers"]]
	elif t["moyen"] == "dessous" and t["par"] != "":
		var n := String(Dessous.plan()["regards"][t["par"]]["nom"])
		detail += ", par " + ("le " if n.begins_with("Regard") else "") + n[0].to_lower() + n.substr(1)
	if t.get("draisine", false):
		detail += ", avec la draisine"
	return _ligne(Apparence.objet(m[0]), nom, detail, func() -> void:
		_moyen = i
		_fiche()
		_tracer(), i == _moyen)


func _planter() -> void:
	_guide.planter(_choisi["place"])
	Sons.jouer("feuillage", -6.0)
	montrer({"sorte": "banniere", "place": _guide.banniere, "nom": "Votre bannière", "texture": Apparence.objet("banniere"), "cote": 54.0, "toujours": true}, false)


func _guider() -> void:
	var r := _choisi
	var but := {"cle": "lieu", "nom": r["nom"], "ou": r["place"], "icone": "fleche", "porte": r.get("porte", false)}
	if r["sorte"] == "quete":
		but = r["but"]
	elif r["sorte"] == "banniere":
		but["cle"] = "banniere"
	elif r["sorte"] == "gens":
		but = histoire.habitants.but(r["id"])
	elif r["sorte"] == "ami":
		but = histoire.logis.but(r["maison"])
	elif r["sorte"] == "squat":
		but = histoire.squats.but(r["maison"])
		but["nom"] = r["nom"]
	elif r["sorte"] == "souvenir" and not r["fait"]:
		but = histoire.souvenirs.but(r["id"])
	elif r["sorte"] == "dessous":
		var recit: Node3D = r.get("but")
		but = recit.but() if recit and recit.etape != "vannes" else {"cle": "sous", "lieu": r["lieu"], "nom": r["nom"], "ou": r["place"], "icone": "fleche", "porte": false}
	_guide.suivre(but, _moyens[_moyen] if _moyen < _moyens.size() else {})
	menu.fermer()


# --- Chercher -----------------------------------------------------------------------------------------------------------

func _recherche() -> void:
	_vues.clear()
	_choisir({})
	_nouveau("Chercher", "%d boutiques, et toutes les rues" % _boutiques.size(), "loupe")
	var champ := LineEdit.new()
	champ.text = _cherche
	champ.placeholder_text = "vinyle, coiffeur, rue Toussaint…"
	champ.custom_minimum_size.y = Papeterie.haut()
	champ.add_theme_font_size_override("font_size", 21)
	champ.clear_button_enabled = true
	_panneau.add_child(champ)
	var dedans := Papeterie.colonne(6)
	_panneau.add_child(Papeterie.defile(dedans))
	champ.text_changed.connect(func(t: String) -> void:
		_cherche = t
		_resultats(dedans, t))
	_resultats(dedans, _cherche)
	_pied_retour()
	Clavier.poser(champ, carte.get_parent())
	if not Tactile.actif():
		champ.grab_focus.call_deferred()


static func _simple(t: String) -> String:
	t = t.to_lower()
	for p in ["àâä|a", "éèêë|e", "îï|i", "ôö|o", "ùûü|u", "ç|c", "œ|oe", "'’-|   "]:
		for k in p.get_slice("|", 0).length():
			t = t.replace(p[k], p.get_slice("|", 1) if p.get_slice("|", 1).length() < 3 else " ")
	return t


func _combien(metier: int) -> int:
	return _boutiques.filter(func(b: Array) -> bool: return int(b[2]) == metier).size()


## Sans rien écrire : tous les métiers. Dès deux lettres : métiers, boutiques, rues et lieux qui s'y accordent.
func _resultats(dans: VBoxContainer, cherche: String) -> void:
	Papeterie.vider(dans)
	var q := _simple(cherche.strip_edges())
	if q.length() < 2:
		var tous := range(_metiers.size())
		tous.sort_custom(func(a: int, b: int) -> bool: return _simple(_metiers[a]) < _simple(_metiers[b]))
		for m in tous:
			dans.add_child(_ligne(Apparence.objet("boutique"), _metiers[m].get_slice("|", 0), "", _aller.bind(_montrer_le_metier.bind(m))))
		return
	for m in _metiers.size():
		if _simple(_metiers[m]).split(" ").has(q) or (" " + _simple(_metiers[m].replace("|", " "))).contains(" " + q):
			dans.add_child(_ligne(Apparence.objet("boutique"), _metiers[m].get_slice("|", 0), "%d dans la ville" % _combien(m), _aller.bind(_montrer_le_metier.bind(m))))
	var trouves := []
	for l in carte.noms.lieux:
		if _simple(l[0]).contains(q):
			trouves.append([l[0], "Lieu", l[1], l[2], {"sorte": "point"}])
	for l in carte.noms.rues:
		if _simple(l[0]).contains(q) and not trouves.any(func(t: Array) -> bool: return t[0] == l[0]):
			trouves.append([l[0], "Rue", l[1], l[2], {"sorte": "point"}])
	for b in _boutiques:
		if _simple(b[3]).contains(q):
			trouves.append([b[3], _metiers[int(b[2])].get_slice("|", 0), b[0], b[1], _repere_de_boutique(b)])
	_ajouter_les_proches(dans, trouves)
	if dans.get_child_count() == 0:
		dans.add_child(Papeterie.texte("Personne ne connaît. Même Pixel a haussé une aile.", 20, Papeterie.SEPIA))


## Les plus proches d'abord : [nom, sorte, x, z, repère].
func _ajouter_les_proches(dans: VBoxContainer, l: Array) -> void:
	var ici := _guide.depart()
	for t in l:
		t.append(Vector2(t[2] - ici.x, t[3] - ici.z).length())
	l.sort_custom(func(a: Array, b: Array) -> bool: return a[5] < b[5])
	for t in l.slice(0, TROP):
		var r: Dictionary = t[4]
		if r["sorte"] == "point":
			r = {"sorte": "point", "place": Relief.au_sol(Vector3(t[2], 0, t[3])), "nom": t[0], "texture": Apparence.objet("cible"), "cote": 40.0, "toujours": true}
		# Dans une liste d'un seul métier, c'est la rue qui les distingue.
		var quoi: String = t[1]
		if quoi == "" and Chemin.pret():
			quoi = Chemin.rue(r["place"], 40.0)
		dans.add_child(_ligne(r["texture"], t[0], ("%s, à %s" if quoi != "" else "%sÀ %s") % [quoi, Chronique.distance(t[5])], montrer.bind(r)))


func _montrer_le_metier(m: int) -> void:
	var nom := _metiers[m].get_slice("|", 0)
	var l := []
	_vues.clear()
	for b in _boutiques:
		if int(b[2]) == m:
			var r := _repere_de_boutique(b)
			_vues.append(r)
			l.append([b[3], "", b[0], b[1], r])
	_liste(nom, "%d dans la ville, les plus proches d'abord" % l.size(), "boutique", l)


## Ceux qui achètent un article (page du sac).
func montrer_les_marchands(qui: Array, titre: String) -> void:
	_aller(_lister_les_marchands.bind(qui, titre))


func _lister_les_marchands(qui: Array, titre: String) -> void:
	_vues = _marchands(qui)
	var l := []
	for r in _vues:
		l.append([r["nom"], histoire.survie.marchand(r["id"]).get_slice(",", 0), r["place"].x, r["place"].z, r])
	_liste(titre, "Tonton Griotte n'est pas sur la carte. C'est voulu." if l.is_empty() else "Les plus proches d'abord", "ecu", l)


func _liste(titre: String, dessous: String, dessin: String, l: Array) -> void:
	_choisir({})
	_nouveau(titre, dessous, dessin)
	var dedans := Papeterie.colonne(6)
	_panneau.add_child(Papeterie.defile(dedans))
	_ajouter_les_proches(dedans, l)
	_pied_retour()
	if l.is_empty():
		return
	# De quoi voir le roi et les plus proches d'un seul coup d'œil.
	var ici := _guide.depart()
	var r := Rect2(ici.x, ici.z, 0, 0)
	for t in l.slice(0, 4):
		r = r.expand(Vector2(t[2], t[3]))
	carte.viser(r.get_center(), maxf(maxf(r.size.y * 1.5, r.size.x * 1.1), 420.0))


# --- Demandes venues d'ailleurs ---------------------------------------------------------------------------------------------

func montrer_la_quete() -> void:
	var l: Array = carte.noms.reperes.filter(func(r: Dictionary) -> bool: return r["sorte"] == "quete")
	if not l.is_empty():
		montrer(l[0])


## Un lieu du domaine ou un sommet, depuis la page des quêtes.
func montrer_un_lieu(sorte: String, nom: String) -> void:
	filtres[sorte] = true
	for r in call("_" + sorte):
		if r["nom"] == nom:
			montrer(r)
			return
