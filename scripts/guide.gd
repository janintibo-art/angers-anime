extends Node3D
## Le guide : où aller, par quel moyen, et par quelles rues. Quand le roi demande « Me guider », une pelote de fil d'or roule
## devant lui et laisse son fil au sol ; elle l'attend, s'impatiente, et change d'avis s'il prend une autre rue. Sans
## demande, rien ne s'affiche. Les conseils de Pixel et les phrases sont dans donnees/guide.json, les rues dans chemin.gd ;
## sous la ville, la pelote suit les galeries (sentiers.gd) et mène d'elle-même à la bonne échelle, ou à la bonne plaque.

const Chemin := preload("res://scripts/chemin.gd")
const Sentiers := preload("res://scripts/sentiers.gd")
const Relief := preload("res://scripts/relief.gd")
const Fils := preload("res://scripts/fils.gd")
const Tas := preload("res://scripts/maillage.gd")
const Sons := preload("res://scripts/sons.gd")
const Repere := preload("res://scripts/repere.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Phares := preload("res://scripts/phares.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const DONNEES := "res://donnees/guide.json"
const RAYON := 0.23
## De combien la pelote devance le roi à l'arrêt : assez pour se voir au-dessus de sa couronne. Et le fil tendu d'avance.
const DEVANT := 15.0
## Sous une voûte, l'oeil est trop bas pour la voir de si loin : elle roule plus près, un peu sur le côté.
const DEVANT_DESSOUS := 8.0
const TENDU := 56.0
const ARRIVE := 5.0
## Plus loin que cela du chemin, le roi a choisi une autre rue.
const EGARE := 13.0
## Allure du roi pour estimer un trajet : un peu de course, un peu de marche.
const ALLURE := 5.6
## Le fil passe au-dessus des dalles, qui dépassent un peu du sol.
const AU_SOL := 0.13
const OR := Color("e8a81f")
## De combien il s'écarte pour contourner une borne, un banc, une table (mètres).
const ECARTS := [0.4, 0.75, 1.1, 1.6, 2.2]

var histoire: Node3D
var joueur: CharacterBody3D
var donnees := {}
## Où l'on va : {cle, nom, ou, icone, porte}. La clé « quete » suit l'objectif en cours, quel qu'il soit ; « dessous », celui
## du royaume des rats ; « fonds », celui des ardoisières. Un lieu sous la ville a en plus « lieu », son nom sur le plan, et
## parfois « place », dedans.
var vise := {}
## Le tram, le bus ou le taxi à prendre d'abord : une des réponses d'itineraires().
var trajet := {}
var banniere := Vector3.INF
## Le chemin d'ici au but, un point par mètre ; vide si le roi n'est pas guidé à pied.
var chemin := PackedVector3Array()

var _but := Vector3.INF
var _s := 0.0                # où en est le roi sur ce chemin
var _p := 0.0                # où en est la pelote
var _v := 0.0
var _roule := Basis()
var _saut := 0.0
var _attend := 0.0
var _hors := 0.0
var _dans := 0.0
var _fil_debut := 0.0
var _vus := 0                # jusqu'où le chemin contourne déjà le mobilier
var _place := PhysicsShapeQueryParameters3D.new()
var _fil: MeshInstance3D
var _pelote: MeshInstance3D
var _marque: Repere
var _lignes := []
var _prevenu := false
var _transporte := false
var _sous := false           # le chemin tracé suit les galeries, pas les rues
var _etage := ""             # la plaque ou l'échelle par où il faut passer d'abord
var _relais := {}            # ou, dans les ardoisières, la machine à prendre d'abord : {"lieu", "place"} (fonds.gd)


func preparer(p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	histoire = p_histoire
	joueur = p_joueur
	donnees = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))
	_place.shape = SphereShape3D.new()
	(_place.shape as SphereShape3D).radius = 0.5
	_place.collision_mask = 1
	Chemin.preparer()


func etat() -> Dictionary:
	var e := {}
	if banniere != Vector3.INF:
		e["banniere"] = [snappedf(banniere.x, 0.1), snappedf(banniere.z, 0.1)]
	if not vise.is_empty() and vise["cle"] != "tresor":          # une chasse se reprend depuis sa page (tresors.gd)
		e["vise"] = vise.duplicate()
		e["vise"].erase("place")
		e["vise"]["ou"] = [snappedf(vise["ou"].x, 0.1), snappedf(vise["ou"].z, 0.1)]
	return e


func charger(s: Dictionary) -> void:
	cesser()
	banniere = _lire_place(s.get("banniere"))
	var v: Dictionary = s["vise"] if s.get("vise") is Dictionary else {}
	if v.has("cle") and v["cle"] != "tresor" and _lire_place(v.get("ou")) != Vector3.INF:
		vise = {"cle": String(v["cle"]), "nom": String(v.get("nom", "")), "ou": _lire_place(v["ou"]), "icone": String(v.get("icone", "fleche")), "porte": v.get("porte") == true}
		if histoire.dessous.plan()["regards"].has(v.get("lieu", "")) or histoire.dessous.plan()["salles"].has(v.get("lieu", "")):
			vise["lieu"] = String(v["lieu"])


static func _lire_place(p: Variant) -> Vector3:
	return Relief.au_sol(Vector3(p[0], 0, p[1])) if p is Array and p.size() == 2 and p[0] is float and p[1] is float else Vector3.INF


# --- Où est-on, où va-t-on ---------------------------------------------------------------------------------

## La place ou la rue où l'on se tient.
func nom_du_lieu(p: Vector3) -> String:
	var proche := ""
	var mieux := INF
	for r in ((histoire.principal.get("ville") as Node3D).get_meta("reperes", []) as Array):
		var d := Vector2(r[1] - p.x, r[2] - p.z).length()
		if d < mieux:
			mieux = d
			proche = String(r[0])
	if mieux < 45.0:
		return proche
	var rue := Chemin.rue(p) if Chemin.pret() else ""
	return rue if rue != "" else "Pas loin de : " + proche if mieux < 600.0 else "Au milieu des champs"


## D'où part le roi : de ses pieds, ou de la porte du bâtiment où il se trouve.
func depart() -> Vector3:
	var dedans := String(histoire.interieurs.get("dedans"))
	return histoire.lieux.get("porte_" + dedans, joueur.global_position) if dedans != "" else joueur.global_position


## Le but de la quête en cours, le plus proche s'il y en a plusieurs. Vide s'il est dans cette pièce, ou s'il n'y en a pas.
func but_de_la_quete() -> Dictionary:
	var res := {}
	var mieux := INF
	for cle in histoire.cibles():
		var d := (histoire.lieux[cle] as Vector3).distance_to(depart())
		if d < mieux:
			mieux = d
			res = {"cle": "quete", "nom": String(histoire.objectif_courant(histoire.quete_active()).get("texte", "")), "ou": histoire.lieux[cle], "icone": "lys", "porte": String(cle).begins_with("porte_")}
	return res


## Ce que Pixel dit de l'étape en cours (ou d'un recueil : domaine, sommets…).
func conseil(cle: String) -> String:
	return String((donnees["conseils"] as Dictionary).get(cle, (donnees["recueils"] as Dictionary).get(cle, "")))


func planter(p: Vector3) -> void:
	banniere = Relief.au_sol(p)


func retirer_banniere() -> void:
	banniere = Vector3.INF
	if vise.get("cle") == "banniere":
		cesser()


# --- Par quel moyen ----------------------------------------------------------------------------------------

## Les façons d'y aller : à pied d'abord, puis les lignes et le taxi quand ils font gagner du temps.
## [{moyen, secondes, metres, …}] ; pour un tram ou un bus : ligne, de, ou, vers, direction, reste (les derniers mètres).
## `lieu` : un endroit sous la ville. S'il y est, ou s'il y va, c'est à pied : {par} dit quelle plaque ou quelle échelle, et
## {draisine} s'il faut prendre la Ligne du Fond.
func itineraires(vers: Vector3, lieu := "") -> Array:
	var de := depart()
	if lieu != "" or histoire.dessous.dedans():
		var m := 0.0
		var par := ""
		var bouts := _bouts(de, lieu)
		for b: Array in bouts:
			if b[2] != "" and b[1]:
				m += Sentiers.metres(b[0], b[2])
			else:
				var e: Array = Sentiers.par_ou_descendre(histoire.dessous.ouvertes, b[0], b[2]) if b[2] != "" else Sentiers.par_ou_remonter(b[0], vers)
				par = e[0]
				m += e[1]
		var attente: float = histoire.dessous.fonds.TRAJET * (bouts.size() - 1)
		return [{"moyen": "dessous", "metres": m, "secondes": m / ALLURE + attente, "par": par, "draisine": bouts.size() > 1}] if m < INF else []
	var metres := Chemin.longueur(Chemin.trouver(de, vers))
	if metres == 0.0:
		metres = de.distance_to(vers) * 1.35
	var res := [{"moyen": "pied", "metres": metres, "secondes": metres / ALLURE}]
	if metres < 700.0:
		return res
	var mieux := {}
	for l in _reseau():
		var t := _par_la_ligne(l, de, vers)
		if not t.is_empty() and (mieux.is_empty() or t["secondes"] < mieux["secondes"]):
			mieux = t
	if not mieux.is_empty() and mieux["secondes"] < res[0]["secondes"] * 0.95:
		res.append(mieux)
	var stations: Array = histoire.survie.transports.stations
	if stations.size() > 1:
		var ou := func(a: Dictionary, b: Dictionary, p: Vector3) -> bool: return (a["josiane"] as Vector3).distance_squared_to(p) < (b["josiane"] as Vector3).distance_squared_to(p)
		var ici: Dictionary = stations.reduce(func(a: Dictionary, b: Dictionary) -> Dictionary: return b if ou.call(b, a, de) else a)
		var la: Dictionary = stations.reduce(func(a: Dictionary, b: Dictionary) -> Dictionary: return b if ou.call(b, a, vers) else a)
		var route: float = (ici["josiane"] as Vector3).distance_to(la["josiane"]) * 1.35
		var pas: float = _a_pied(de, ici["josiane"]) + _a_pied(la["josiane"], vers)
		if ici != la and pas < metres * 0.7:
			res.append({"moyen": "taxi", "secondes": pas / ALLURE + route / 11.0 + 20.0, "metres": pas, "ou": ici["josiane"], "de": ici["nom"], "vers": la["nom"], "reste": _a_pied(la["josiane"], vers)})
	return res


static func _a_pied(a: Vector3, b: Vector3) -> float:
	return a.distance_to(b) * 1.3


## Chaque ligne une fois : ses arrêts dans l'ordre, là où l'on attend.
func _reseau() -> Array:
	if not _lignes.is_empty():
		return _lignes
	var vues := {}
	for m in histoire.survie.transports.vie.mobiles:
		if not m.sorte in ["tram", "bus"] or m.noms.is_empty() or vues.has(m.chemin):
			continue
		vues[m.chemin] = true
		var places := []
		for n in m.noms.size():
			var voie: Vector3 = m.chemin.a(m.arrets[n])[0]
			var quai := voie
			for a in histoire.survie.transports.arrets:
				if a["sorte"] == m.sorte and a["nom"] == m.noms[n] and (a["ou"] as Vector3).distance_to(voie) < 40.0:
					quai = a["ou"]
			places.append(quai)
		_lignes.append({"sorte": m.sorte, "ligne": m.ligne, "noms": m.noms, "places": places, "d": m.arrets, "longueur": m.chemin.longueur, "terminus": m.terminus, "bouts": m.bouts})
	return _lignes


func _par_la_ligne(l: Dictionary, de: Vector3, vers: Vector3) -> Dictionary:
	var n: int = l["noms"].size()
	var res := {}
	var mieux := INF
	for i in n:
		var aller := _a_pied(de, l["places"][i])
		for j in n:
			if i == j:
				continue
			var reste := _a_pied(l["places"][j], vers)
			var route := absf(l["d"][j] - l["d"][i]) if l["sorte"] == "tram" else fposmod(l["d"][j] - l["d"][i], l["longueur"])
			var haltes := absi(j - i) if l["sorte"] == "tram" else posmod(j - i, n)
			var t := (aller + reste) / ALLURE + 45.0 + route / 9.0 + 9.0 * haltes
			if t < mieux and route > 250.0:
				mieux = t
				var bout := ""
				if l["sorte"] == "tram":
					bout = l["noms"][n - 1 if j > i else 0]
				elif l["terminus"] >= 0:
					bout = l["bouts"][0 if i < l["terminus"] else 1]
				res = {"moyen": l["sorte"], "ligne": l["ligne"], "de": l["noms"][i], "ou": l["places"][i], "vers": l["noms"][j], "direction": bout, "secondes": t, "metres": aller + reste, "reste": reste}
	return res


## « 40 s », « 6 min ».
static func duree(secondes: float) -> String:
	return "%d s" % (ceili(secondes / 10.0) * 10) if secondes < 55.0 else "%d min" % maxi(roundi(secondes / 60.0), 1)


## Entre la ville et les ardoisières, il y a la Ligne du Fond : on va d'abord à la draisine, puis on repart de l'autre gare.
## [[d'où, est-ce sous terre, vers quel lieu], …] ; un lieu vide : la ville.
func _bouts(de: Vector3, lieu: String) -> Array:
	var f: Node3D = histoire.dessous.fonds
	var sous: bool = histoire.dessous.dedans()
	var au_bout: bool = lieu in f.AU_BOUT
	if au_bout == (sous and f.au_loin(de)):
		return [[de, sous, lieu]]
	var gares := ["halte", "recette"] if au_bout else ["recette", "halte"]
	return [[de, sous, gares[0]], [f.Mineurs.repere("s_" + gares[1], "draisine").origin, true, lieu]]


## Le chemin en entier, pour la carte : par les rues, par les galeries, ou par les unes puis les autres.
func tout_le_chemin(vers: Vector3, lieu := "") -> PackedVector3Array:
	var res := PackedVector3Array()
	for b: Array in _bouts(depart(), lieu):
		var t := _un_bout(b[0], b[1], vers, b[2])
		if t.is_empty():
			return t
		res.append_array(t)
	return res


func _un_bout(de: Vector3, sous: bool, vers: Vector3, lieu: String) -> PackedVector3Array:
	if lieu == "" and not sous:
		return Chemin.trouver(de, vers)
	if lieu != "" and sous:
		return Sentiers.trouver(de, lieu)
	var par := String((Sentiers.par_ou_descendre(histoire.dessous.ouvertes, de, lieu) if lieu != "" else Sentiers.par_ou_remonter(de, vers))[0])
	if par == "":
		return PackedVector3Array()
	var plaque: Vector3 = histoire.dessous.tampons.ou(par)
	if lieu != "":
		return Chemin.trouver(de, plaque) + Sentiers.trouver(histoire.dessous.pied(par), lieu)
	return Sentiers.trouver(de, par) + Chemin.trouver(plaque, vers)


# --- Suivre le fil ------------------------------------------------------------------------------------------

## « Me guider ». `quoi` : {cle, nom, ou, icone, porte} ; `par` : le tram, le bus ou le taxi à prendre d'abord.
func suivre(quoi: Dictionary, par := {}) -> void:
	vise = quoi
	trajet = par if String(par.get("moyen", "pied")) != "pied" else {}
	_oublier_le_chemin()
	_prevenu = false
	_dans = 0.0
	_dire_une_fois("depart")


func guide() -> bool:
	return not vise.is_empty()


func cesser() -> void:
	vise = {}
	trajet = {}
	_oublier_le_chemin()
	if _marque:
		_marque.visible = false


func _oublier_le_chemin() -> void:
	chemin.clear()
	_but = Vector3.INF
	_etage = ""
	if _pelote:
		_pelote.visible = false
		_fil.visible = false


func _process(delta: float) -> void:
	if histoire == null or not histoire.pret or vise.is_empty():
		return
	_dans -= delta
	if _dans <= 0.0:
		_dans = 0.25
		_reflechir()
		if vise.is_empty():
			return
	if not chemin.is_empty():
		_rouler(delta)
	_montrer_le_but()


## Le but de l'instant : l'objectif en cours, l'arrêt où prendre le tram, ou la destination.
func _reflechir() -> void:
	if vise["cle"] == "quete":
		var q := but_de_la_quete()
		if q.is_empty():
			_oublier_le_chemin()
			return
		vise = q
	elif vise["cle"] in ["dessous", "fonds"]:
		var b: Dictionary = (histoire.dessous.fonds if vise["cle"] == "fonds" else histoire.dessous.royaume).but()
		if b.is_empty():
			cesser()
			return
		if b["lieu"] != vise.get("lieu", ""):
			_oublier_le_chemin()          # une étape de plus : la suite est ailleurs
		vise = b
		if _etage != "" and not _sous:
			vise["ou"] = histoire.dessous.tampons.ou(_etage)
	elif histoire.habitants.voulu() != "" and not _suivre_quelqu_un(histoire.habitants.voulu()):
		cesser()
		return
	if histoire.a_bord != null:
		_transporte = true
		_oublier_le_chemin()
		_dire_quand_descendre()
		return
	if _transporte:
		_transporte = false
		trajet = {}
		_prevenu = false
	var sous: bool = histoire.dessous.dedans()
	if (String(histoire.interieurs.get("dedans")) != "" and not sous) or not Chemin.pret() or joueur.get("camera_libre") or histoire.dessous.pris():
		_oublier_le_chemin()
		return
	if sous != _sous:
		_sous = sous
		_oublier_le_chemin()
	var ici := joueur.global_position
	var but := _but_a_cet_etage(ici)
	if but == Vector3.INF:
		return
	var reste := Vector2(but.x - ici.x, but.z - ici.z).length()
	if reste < ARRIVE and absf(but.y - ici.y) < 4.0 and _etage == "" and _relais.is_empty() and _arriver(but):
		return
	if chemin.is_empty() or but.distance_to(_but) > 1.0:
		_tracer(but)
		return
	var trouve := _projeter(ici)
	_s = trouve[0]
	_hors = _hors + 0.25 if trouve[1] > (EGARE if not sous else EGARE * 0.5) and joueur.is_on_floor() else 0.0
	if _hors > 1.2:
		if _etage != "":
			_etage = ""                   # il a pris un autre chemin : une autre échelle est peut-être plus près
			but = _but_a_cet_etage(ici)
		_tracer(but)
		if reste > 60.0:
			_dire_une_fois("egare")


## Où mène le fil à cet instant : au but, ou d'abord à la plaque ou à l'échelle qui y conduit (`_etage`), ou à la draisine, à la
## barque, au fil (`_relais`).
func _but_a_cet_etage(ici: Vector3) -> Vector3:
	var lieu := String(vise.get("lieu", ""))
	var d: Node3D = histoire.dessous
	_relais = {}
	if not _sous and lieu == "":
		return trajet.get("ou", vise["ou"])
	if _sous:
		var la: Vector3 = vise["ou"]
		if lieu != "":
			la = vise["place"] if vise.has("place") else (d.pied(lieu) if d.plan()["regards"].has(lieu) else d.repere_de(lieu).origin)
		_relais = d.fonds.relais(ici, la)
		if not _relais.is_empty():
			return _relais["place"]
	if _sous and lieu != "":
		if vise.has("place"):
			return vise["place"]
		var fil := Sentiers.trouver(ici, lieu) if _but == Vector3.INF else PackedVector3Array([_but])
		return fil[-1] if not fil.is_empty() else d.pied(lieu) if d.plan()["regards"].has(lieu) else d.repere_de(lieu).origin
	if _etage == "":
		_etage = String((Sentiers.par_ou_remonter(ici, vise["ou"]) if _sous else Sentiers.par_ou_descendre(d.ouvertes, ici, "halte" if lieu in d.fonds.AU_BOUT else lieu))[0])
	if _etage == "":
		return Vector3.INF
	return d.pied(_etage) if _sous else d.tampons.ou(_etage)


## Celui que l'on cherche marche, lui aussi. Le fil ne se retend que s'il s'est vraiment éloigné.
func _suivre_quelqu_un(id: String) -> bool:
	var o: Dictionary = histoire.habitants.ou_est(id)
	if o.is_empty():
		return false
	var loin := (o["ou"] as Vector3).distance_to(joueur.global_position)
	if (o["ou"] as Vector3).distance_to(vise["ou"]) > clampf(loin * 0.25, 3.0, 30.0):
		vise["ou"] = o["ou"]
	vise["la"] = o["la"]
	return true


## Rend vrai si le guide a fini.
func _arriver(but: Vector3) -> bool:
	var mots: Dictionary = donnees["affaire"]
	if not trajet.is_empty():
		if _prevenu:
			return false
		_prevenu = true
		var de := String(trajet["de"]).trim_suffix(", retour")
		if trajet["moyen"] == "taxi":
			histoire.annoncer(String(mots["taxi"]) % String(trajet["vers"]), 6.0)
		elif trajet["direction"] == "":
			histoire.annoncer(String(mots["arret_boucle"]) % [de, "%s %s" % [trajet["moyen"], trajet["ligne"]]], 6.0)
		else:
			histoire.annoncer(String(mots["arret"]) % [de, "%s %s" % [trajet["moyen"], trajet["ligne"]], trajet["direction"]], 6.0)
		return false
	if vise["cle"] in ["quete", "dessous", "fonds", "tresor"] or not vise.get("la", true):
		return false       # la suite de la quête relancera la pelote ; ou bien celui qu'on cherche n'est pas encore là
	if not _sous:          # dans un lieu du dessous, le narrateur a mieux à dire
		histoire.annoncer(String(mots["porte" if vise.get("porte") else ("personne" if vise.has("la") else "arrivee")]) % String(vise["nom"]), 5.0)
	Sons.jouer("jingle_bon", -10.0)
	if vise["cle"] == "banniere":
		banniere = Vector3.INF
	if but.distance_to(_but) < 1.0:
		_defaire()
	cesser()
	return true


## À bord du bon tram, l'arrêt où descendre vient d'être annoncé.
func _dire_quand_descendre() -> void:
	var m: Object = histoire.a_bord
	if trajet.is_empty() or trajet["moyen"] != m.sorte or trajet.has("dit") or m.sorte == "taxi":
		return
	if m.ligne == trajet["ligne"] and m.pause <= 0.0 and histoire.survie.transports.vie.prochain_nom(m) == trajet["vers"]:
		trajet["dit"] = true
		histoire.annoncer(String(donnees["affaire"]["descendre"]) % String(trajet["vers"]).trim_suffix(", retour"), 7.0)
		Sons.jouer("arret_demande", -10.0, 1.2)


## Une remarque du roi sur la pelote ne se dit qu'une fois par règne : après, elle travaille en silence.
func _dire_une_fois(quoi: String) -> void:
	var cle := "fil." + quoi
	if not (histoire.drapeaux as Dictionary).has(cle):
		histoire.drapeaux[cle] = true
		histoire.annoncer(String(donnees["fil"][quoi]), 5.0)


func _tracer(but: Vector3) -> void:
	_but = but
	_hors = 0.0
	var t := PackedVector3Array()
	if _sous:
		t = Sentiers.trouver(joueur.global_position, _relais.get("lieu", _etage if _etage != "" else String(vise.get("lieu", ""))), but)
	else:
		t = Chemin.trouver(joueur.global_position, but, joueur.get_world_3d().direct_space_state)
	if t.is_empty():
		t = PackedVector3Array([joueur.global_position, but])
	chemin = _arrondir(t)
	_vus = 3
	_s = 0.0
	_p = 1.2
	_v = 0.0
	_attend = 0.0
	if chemin.size() > 1600:
		_dire_une_fois("loin")
	if _pelote == null:
		_pelote = MeshInstance3D.new()
		_pelote.mesh = _faire_la_pelote()
		_pelote.material_override = ShaderMaterial.new()
		(_pelote.material_override as ShaderMaterial).shader = preload("res://shaders/toon_objet.gdshader")
		(_pelote.material_override as ShaderMaterial).set_shader_parameter("couleurs_de_blender", true)
		add_child(_pelote)
		Phares.luire(_pelote, OR, RAYON * 7.0, 0.9)
	_tendre()


## Un point par mètre, les angles adoucis : un fil ne tourne pas à angle droit.
static func _arrondir(t: PackedVector3Array) -> PackedVector3Array:
	var pts := PackedVector3Array([t[0]])
	var reste := 1.0
	for k in t.size() - 1:
		var l := t[k].distance_to(t[k + 1])
		while reste <= l and l > 0.0:
			pts.append(t[k].lerp(t[k + 1], reste / l))
			reste += 1.0
		reste -= l
	pts.append(t[t.size() - 1])
	var res := pts.duplicate()
	for k in range(1, pts.size() - 1):
		var somme := Vector3.ZERO
		var n := 0
		for j in range(maxi(k - 2, 0), mini(k + 2, pts.size() - 1) + 1):
			somme += pts[j]
			n += 1
		res[k] = Vector3(somme.x / n, pts[k].y, somme.z / n)
	return res


## Sous la ville, le fil se pose sur les vraies dalles, à mesure que les galeries se construisent devant le roi.
func _poser_au_sol(jusqu_a: int) -> void:
	var espace := joueur.get_world_3d().direct_space_state
	for k in range(maxi(_vus - 3, 0), mini(jusqu_a, chemin.size())):
		var t := espace.intersect_ray(PhysicsRayQueryParameters3D.create(chemin[k] + Vector3(0, 1.1, 0), chemin[k] - Vector3(0, 1.2, 0), 1))
		if not t.is_empty() and t["normal"].y > 0.5 and absf(t["position"].y - chemin[k].y) < 0.6:
			chemin[k].y = t["position"].y
	_vus = maxi(jusqu_a - 12, 3)          # les derniers mètres n'étaient peut-être pas encore bâtis


## Le plan des rues ne connaît que les murs : ce qui se dresse sur le trottoir se contourne en approchant.
func _contourner(jusqu_a: int) -> void:
	if _sous:
		_poser_au_sol(jusqu_a)
		return
	var fin := mini(jusqu_a, chemin.size() - 3)
	if fin <= _vus:
		return
	var ecarts := PackedFloat32Array()
	var cotes := PackedVector3Array()
	var dernier := 0.0
	for k in range(_vus, fin):
		var v := chemin[k + 1] - chemin[k - 1]
		var cote := Vector3(v.z, 0, -v.x).normalized()
		cotes.append(cote)
		var e := 0.0
		if not _libre(chemin[k], chemin[k]):
			var sens := -1.0 if dernier < 0.0 else 1.0      # deux bornes de suite se passent du même côté
			for x in ECARTS:
				if _libre(chemin[k], chemin[k] + cote * x * sens):
					e = x * sens
				elif _libre(chemin[k], chemin[k] - cote * x * sens):
					e = -x * sens
				if e != 0.0:
					break
		dernier = e if e != 0.0 else dernier * 0.8
		ecarts.append(e)
	for k in ecarts.size():
		var e := ecarts[k]
		for x in [[1, 0.9], [2, 0.65], [3, 0.3]]:
			for j in [k - x[0], k + x[0]]:
				if j >= 0 and j < ecarts.size() and absf(ecarts[j] * x[1]) > absf(e):
					e = ecarts[j] * x[1]
		if e != 0.0:
			var ici := chemin[_vus + k]
			var la := ici + cotes[k] * e
			la.y += Relief.hauteur(la.x, la.z) - Relief.hauteur(ici.x, ici.z)
			chemin[_vus + k] = la
	_vus = fin


## Le roi tient ici, et aucun mur ne sépare ce point du fil. Ce qui roule ne compte pas : ce sera parti.
func _libre(fil: Vector3, p: Vector3) -> bool:
	var espace := joueur.get_world_3d().direct_space_state
	_place.transform.origin = p + Vector3(0, 0.95, 0)
	if not espace.intersect_shape(_place, 4).all(func(t: Dictionary) -> bool: return t["collider"] is AnimatableBody3D):
		return false
	if fil == p:
		return true
	var mur := espace.intersect_ray(PhysicsRayQueryParameters3D.create(fil + Vector3(0, 0.6, 0), p + Vector3(0, 0.6, 0), 1))
	return mur.is_empty() or String((mur["collider"] as Node).name) in Chemin.PETITS


## Où est le roi le long du chemin, et à quelle distance de lui.
func _projeter(p: Vector3) -> Array:
	var s := _s
	var mieux := INF
	for k in range(maxi(int(_s) - 20, 0), mini(int(_s) + 60, chemin.size())):
		var d := Vector2(chemin[k].x - p.x, chemin[k].z - p.z).length() + maxf(absf(chemin[k].y - p.y) - 2.0, 0.0)
		if d < mieux:
			mieux = d
			s = k
	return [s, mieux]


func _point(s: float) -> Vector3:
	var k := clampi(int(s), 0, chemin.size() - 2)
	return chemin[k].lerp(chemin[k + 1], clampf(s - k, 0.0, 1.0))


# --- La pelote et son fil --------------------------------------------------------------------------------------

func _rouler(delta: float) -> void:
	if not _pelote.visible:
		_pelote.visible = true
		_fil.visible = true
	# Sous terre, il fait nuit à toute heure : elle luit de son or.
	var halo := _pelote.get_child(0) as MeshInstance3D
	halo.visible = _sous or Phares.allumes
	(halo.material_override as ShaderMaterial).set_shader_parameter("toujours", 0.45 if _sous else 0.0)
	(_pelote.material_override as ShaderMaterial).set_shader_parameter("toujours_allume", 1.0 if _sous else 0.0)
	var allure := Vector2(joueur.velocity.x, joueur.velocity.z).length()
	var fin := chemin.size() - 1.0
	var voulu := minf(_s + (DEVANT_DESSOUS if _sous else DEVANT) + allure * 0.9, maxf(fin - 0.6, 0.0))
	_v = move_toward(_v, clampf((voulu - _p) * 2.4, -7.0, 17.0), 26.0 * delta)
	_p = clampf(_p + _v * delta, 0.0, fin)
	var ici := _point(_p)
	var sens := _point(_p + 0.5) - _point(maxf(_p - 0.5, 0.0))
	sens.y = 0.0
	# Elle grossit en s'éloignant : à vingt mètres, une vraie pelote ne serait qu'un point.
	var camera := get_viewport().get_camera_3d()
	var taille := clampf(camera.global_position.distance_to(ici) / 11.0, 1.0, 2.0) if camera else 1.0
	if sens.length() > 0.01 and absf(_v) > 0.01:
		_roule = (Basis(Vector3.UP.cross(sens.normalized()), _v * delta / RAYON / taille) * _roule).orthonormalized()
	_pelote.basis = _roule.scaled(Vector3.ONE * taille)
	# Il traîne ? Elle sautille sur place.
	_attend = _attend + delta if absf(_v) < 0.4 else 0.0
	_saut = fmod(_attend - 2.0, 2.6) if _attend > 2.0 else -1.0
	var haut := 0.0
	if _saut >= 0.0 and _saut < 0.9 and Qualite.option("effets"):
		haut = absf(sin(_saut / 0.45 * PI)) * (0.34 if _saut < 0.45 else 0.16)
	_pelote.position = ici + Vector3(0, RAYON * taille + AU_SOL * 0.6 + haut, 0)
	if _p > _fil_debut + TENDU - 3.0 or _s < _fil_debut or _s > _fil_debut + 26.0:
		_tendre()
	var mat := _fil.material_override as ShaderMaterial
	mat.set_shader_parameter("defait", clampf((_s + 0.7 - _fil_debut) / TENDU, 0.0, 1.0) / 1.4)
	mat.set_shader_parameter("tisse", clampf((_p - _fil_debut) / TENDU, 0.0, 1.0) / 1.4)


## Le fil des prochains mètres : l'or, et un brin rouge qui s'enroule autour.
func _tendre() -> void:
	_fil_debut = maxf(floorf(_s) - 3.0, 0.0)
	_contourner(int(_fil_debut + TENDU) + 3)
	var o := _point(_fil_debut)
	var or_ := PackedVector3Array()
	var rouge := PackedVector3Array()
	var n := int(TENDU * 3.0)
	for i in n + 1:
		var s := _fil_debut + TENDU * i / n
		var p := _point(minf(s, chemin.size() - 1.0)) - o
		var v := _point(minf(s + 0.5, chemin.size() - 1.0)) - _point(maxf(minf(s, chemin.size() - 1.0) - 0.5, 0.0))
		var cote := Vector3(v.z, 0, -v.x).normalized()
		# Posé, pas tendu : il ondule un peu d'un pavé à l'autre.
		p += cote * (sin(s * 0.85) * 0.10 + sin(s * 0.31) * 0.14) + Vector3(0, AU_SOL, 0)
		or_.append(p)
		rouge.append(p + cote * cos(s * 3.4) * 0.055 + Vector3(0, sin(s * 3.4) * 0.045, 0))
	var e := Fils.Echeveau.new()
	e.fil(or_, OR, 0.085, 0.0)
	e.fil(rouge, Fils.ROUGE, 0.034, 0.0)
	if _fil == null:
		_fil = Fils.objet(e, 0.012)
		(_fil.material_override as ShaderMaterial).set_shader_parameter("mince", 0.0028)
		(_fil.material_override as ShaderMaterial).set_shader_parameter("perle", 0.8)
		(_fil.material_override as ShaderMaterial).set_shader_parameter("lueur", 0.01)
		add_child(_fil)
	else:
		_fil.mesh = e.maillage()
	_fil.position = o


## Au but, la pelote saute et le fil se défait derrière elle.
func _defaire() -> void:
	var pelote := _pelote.duplicate() as MeshInstance3D
	var fil := _fil.duplicate() as MeshInstance3D
	fil.material_override = _fil.material_override.duplicate()
	add_child(pelote)
	add_child(fil)
	var tw := create_tween()
	tw.tween_property(pelote, "position:y", pelote.position.y + 0.9, 0.35).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	tw.parallel().tween_property(fil.material_override, "shader_parameter/defait", 1.0, 0.7)
	tw.tween_property(pelote, "scale", Vector3.ONE * 0.01, 0.25)
	tw.tween_callback(pelote.queue_free)
	tw.tween_callback(fil.queue_free)


## Une boule d'or, trois nappes de fil enroulées dans trois sens.
static func _faire_la_pelote() -> ArrayMesh:
	var t := Tas.new()
	# Une opacité de 0,60 : cette couleur-là brille dans le noir (toon.gdshaderinc).
	t.boule(Vector3.ZERO, Vector3.ONE * RAYON * 0.955, Color(Tas.couleur(0xC9922A), 0.6), 20, 12)
	var teintes := [Tas.couleur(0xF0C04A), Tas.couleur(0xE3AC36), Tas.couleur(0xF7D777)].map(func(c: Color) -> Color: return Color(c, 0.6))
	for k in 3:
		var axe: Vector3 = [Vector3(0.25, 1.0, 0.15), Vector3(1.0, 0.2, -0.45), Vector3(-0.35, 0.3, 1.0)][k].normalized()
		var u := axe.cross(Vector3(0.3, 0.1, 0.9)).normalized()
		var w := axe.cross(u)
		for i in 6:
			var h := (i - 2.5) * 0.22 * RAYON
			var r := sqrt(RAYON * RAYON - h * h)
			var avant := Vector3.INF
			for a in 23:
				var b := TAU * a / 22.0
				var p := axe * h + (u * cos(b) + w * sin(b)) * r
				if avant != Vector3.INF:
					t.barre(avant, p, 0.0135, teintes[k], 4)
				avant = p
	return t.maillage(false)


# --- Le repère à l'écran -----------------------------------------------------------------------------------------

## La quête a déjà ses fleurs de lys ; les autres buts ont le leur, avec la distance.
func _montrer_le_but() -> void:
	var camera := get_viewport().get_camera_3d()
	var montre: bool = vise["cle"] != "quete" or not trajet.is_empty()
	montre = montre and camera != null and Qualite.option("reperes") and not histoire.occupe() and String(histoire.interieurs.get("dedans")) == "" and histoire.a_bord == null
	if _marque == null:
		if not montre:
			return
		_marque = Repere.new()
		_marque.teinte = Color("e8883a")
		histoire.couche.add_child(_marque)
		histoire.couche.move_child(_marque, 0)
	_marque.visible = montre
	if montre:
		var ou: Vector3 = trajet.get("ou", vise["ou"])
		_marque.icone = "tram" if not trajet.is_empty() else String(vise.get("icone", "fleche"))
		_marque.viser(camera, ou + Vector3(0, 2.6, 0), ou.distance_to(joueur.global_position), get_viewport().get_visible_rect().size, Tactile.cadre())
