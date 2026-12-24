extends CanvasLayer
## Les transports de la ville : attendre à un arrêt, monter, composter ou frauder, descendre ; et les
## taxis de Josiane Compteur, qui se trouve à toutes les stations à la fois.
##
## Les véhicules roulent dans vie.gd et leurs trajets viennent de reseau.gd ; prix, annonces et
## bavardages sont dans donnees/transports.json, les conversations dans donnees/histoire.json.
##
## Près d'un poteau ou d'un distributeur, E ouvre la fiche de l'arrêt : prochains passages, tickets.
## « Attendre » passe le temps d'un écran noir jusqu'à ce que le véhicule soit là. À bord, E demande
## l'arrêt puis descend, et B ferme les yeux jusqu'à l'arrêt qu'on choisit.
##
## Le bus 1480 et le tram R vont maintenant jusqu'à Mûrs-Érigné et La Roseraie : leur tour dure plus
## d'une demi-heure. Personne n'attend autant : quand le prochain passage est trop loin, vie.gd avance
## un véhicule hors de vue.

const Reseau := preload("res://scripts/reseau.gd")
const Relief := preload("res://scripts/relief.gd")
const Modeles := preload("res://scripts/modeles.gd")
const Phares := preload("res://scripts/phares.gd")
const Mobilier := preload("res://scripts/mobilier.gd")
const Tas := preload("res://scripts/maillage.gd")
const Sons := preload("res://scripts/sons.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const DONNEES := "res://donnees/transports.json"

const JAUNE_TAXI := 0xF2B632
const AMBRE := Color(1.0, 0.74, 0.28)
## Longueur du bras de la caméra et hauteur du roi au-dessus du sol, pour chaque sorte de véhicule.
const VUES := {"bus": [11.0, 2.4], "tram": [9.0, 2.2], "taxi": [6.8, 0.7]}
## Au-delà de cette attente (secondes), un véhicule plus proche prend le service.
const PATIENCE := 240.0
## Quand on ferme les yeux, combien d'arrêts d'avance on peut choisir.
const REVEILS := 14

var survie: CanvasLayer
var histoire: Node3D
var joueur: CharacterBody3D
var vie: Node3D
var donnees := {}

## Le véhicule où voyage le roi, ou null.
var a_bord: Object = null
var arret_demande := false
## Le voyage en cours : ticket composté, passage de la contrôleuse, micro confié au roi, fuite promise.
var valide := false
var controle := false
var annonceur := false
var fuite := false
## Vrai pendant un écran noir : plus aucune commande ne répond.
var occupe := false
## [{sorte, nom, ou}] : poteaux de bus et distributeurs du tram.
var arrets := []
## [{id, nom, bout, ou, angle, noeud, forme, josiane}] : les stations de taxis.
var stations := []

# Sauvegardé.
var dette := 0            # une course jamais payée à Josiane
var courses := 0
var voyages := 0          # montées dans un bus ou un tram
var fraudes := 0          # fois où la contrôleuse n'a pas trouvé de ticket

var alea := RandomNumberGenerator.new()
var _attendu: Object = null       # le véhicule que l'on a attendu : on y monte même de l'autre quai
var _cap := 0.0
var _temps := 0.0
var _roulait := false
var _controle_dans := -1.0
var _bavarde_dans := 8.0
var _annonce_gare := 12.0
var _humeur_du_train := "quai"
var _tours := {}                  # sorte de phrase -> numéro de la prochaine
var _paroles := 0
var _suite := ""                  # ce que la fin de la conversation déclenche
var _ici := -1                    # station la plus proche
var _course := {}                 # {prix, station, vers}
var _prochaine_ronde := 0.0
var _faction := 0
var _voile: ColorRect
var _phrase: Label
var _girouette: PanelContainer
var _texte: Label


func preparer(p_survie: CanvasLayer, p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	survie = p_survie
	histoire = p_histoire
	joueur = p_joueur
	layer = 28               # le noir couvre tout, sauf les conversations
	alea.randomize()
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))
	if lu is Dictionary:
		donnees = lu
	_interface()


func _rubrique(nom: String) -> Dictionary:
	return donnees.get(nom, {})


# --- Arrêts, stations, voyageurs --------------------------------------------------------------

## Pose ce qui n'est pas du simple mobilier : noms des arrêts, taxis garés, gens qui attendent.
## Appelé par histoire.gd quand les murs existent et avant que les personnages n'arrivent.
func installer() -> void:
	vie = histoire.principal.get_node_or_null("Vie")
	var ville: Node3D = histoire.principal.ville
	for p in Reseau.donnees().get("poteaux", []):
		var ou := Relief.au_sol(Vector3(p[2], 0, p[3]))
		arrets.append({"sorte": String(p[0]), "nom": String(p[1]), "ou": ou})
		_plaque(ville, _nom_affiche(String(p[1])), ou, float(p[4]), p[0] == "bus")
	# Moteur coupé : seule la lanterne du toit reste allumée la nuit.
	var mesh: ArrayMesh = Modeles.vehicule("transport_taxi", {Modeles.BLANC: Tas.couleur(JAUNE_TAXI)}, Modeles.lumieres([Modeles.LANTERNE]))
	for t in Reseau.donnees().get("taxis", []):
		var rang := 0
		for g in t[4]:
			var ou := Relief.au_sol(Vector3(g[0], 0, g[1]))
			var gare := _garer_un_taxi(ville, mesh, ou, -float(g[2]))
			if rang == 0:
				# Au sud, les murs ne sont pas encore bâtis : l'outil a cherché lui-même où elle tient debout.
				var place := Relief.au_sol(Vector3(t[6][0], 0, t[6][1])) if (t as Array).size() > 6 else _place_de_josiane(ou, -float(g[2]), Relief.au_sol(Vector3(t[5][0], 0, t[5][1])))
				stations.append({"id": String(t[0]), "nom": String(t[1]), "bout": [int(t[2]), float(t[3])], "ou": ou,
					"noeud": gare[0], "forme": gare[1], "josiane": place})
			rang += 1
	if not stations.is_empty():
		_ici = _station_proche()
		histoire.lieux["josiane"] = stations[_ici]["josiane"]
	for p in Reseau.donnees().get("panneaux", []):
		_nom_de_ville(ville, String(p[0]), Relief.au_sol(Vector3(p[1], 0, p[2])), float(p[3]))
	var gare: Node3D = histoire.principal.gare
	if gare:
		histoire.lieux["chef_gare"] = gare.poste_du_chef
		_voyageurs(gare)


static func _nom_affiche(nom: String) -> String:
	return nom.trim_suffix(", retour")


## Le nom de l'arrêt, sur la petite plaque blanche du poteau ou au-dessus du distributeur.
func _plaque(ville: Node3D, nom: String, ou: Vector3, angle: float, poteau: bool) -> void:
	# Les noms longs sont écrits plus petit, pour tenir dans la plaque.
	var long := maxf(ThemeDB.fallback_font.get_string_size(nom, HORIZONTAL_ALIGNMENT_LEFT, -1, 64).x, 1.0)
	for face in [0.0, PI]:
		var l := Label3D.new()
		l.text = nom
		l.font_size = 64
		l.outline_size = 0
		l.pixel_size = minf(0.0021, 0.72 / long) if poteau else minf(0.0030, 0.68 / long)
		l.modulate = Color(0.10, 0.12, 0.20) if poteau else Color(0.12, 0.10, 0.04)
		l.position = ou + Vector3(0, (2.28 if poteau else 1.62) + Mobilier.PIED, 0)
		l.rotation.y = -angle + PI + face
		l.visibility_range_end = 26.0
		l.add_to_group("ecriteaux")
		ville.add_child(l)
		l.translate_object_local(Vector3(0, 0, 0.052 if poteau else 0.335))
		if not poteau:
			break


## Le nom d'une commune sur son panneau d'entrée (le panneau lui-même est du mobilier).
func _nom_de_ville(ville: Node3D, nom: String, ou: Vector3, angle: float) -> void:
	var l := Label3D.new()
	l.text = nom
	l.font_size = 96
	l.outline_size = 0
	l.pixel_size = minf(0.0034, 2.05 / maxf(ThemeDB.fallback_font.get_string_size(nom, HORIZONTAL_ALIGNMENT_LEFT, -1, 96).x, 1.0))
	l.modulate = Color(0.08, 0.08, 0.10)
	l.position = ou + Vector3(0, 1.82 + Mobilier.PIED, 0)
	l.rotation.y = -angle + PI
	l.double_sided = false
	l.visibility_range_end = 90.0
	l.add_to_group("ecriteaux")
	ville.add_child(l)
	l.translate_object_local(Vector3(0, 0, 0.055))


func _garer_un_taxi(ville: Node3D, mesh: ArrayMesh, ou: Vector3, angle: float) -> Array:
	var n := Node3D.new()
	n.transform = Transform3D(Relief.assiette(Basis(Vector3.UP, angle), ou.x, ou.z), ou)
	ville.add_child(n)
	if mesh:
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = vie.mat_vehicule if vie else null
		mi.visibility_range_end = float(histoire.principal.reglages.get("distance_objets", 300.0))
		n.add_child(mi)
		Phares.poser(n, [[Vector3(0, 1.48, 0.28), Phares.AMBRE, 1.3]], 0.0, 160.0)
	var corps := StaticBody3D.new()
	corps.collision_layer = 1
	var forme := CollisionShape3D.new()
	var boite := BoxShape3D.new()
	boite.size = Vector3(1.8, 1.45, 4.4)
	forme.shape = boite
	forme.position.y = 0.72
	corps.add_child(forme)
	n.add_child(corps)
	return [n, forme]


## Josiane attend debout, côté trottoir (celui de la borne), assez loin de la borne pour qu'on la voie.
func _place_de_josiane(ou: Vector3, angle: float, borne: Vector3) -> Vector3:
	var b := Basis(Vector3.UP, angle)
	var cote := signf((borne - ou).dot(b.x))
	for essai in [[1.55, 0.4], [1.55, 1.4], [1.7, 2.3], [1.55, -1.0], [2.4, 0.0], [2.6, 1.6], [-1.6, 0.0], [-1.6, 1.4]]:
		var p := Relief.au_sol(ou + b.x * cote * float(essai[0]) + b.z * float(essai[1]))
		if p.distance_to(borne) > 0.8 and _place_au_sol(p):
			return p
	return Relief.au_sol(ou + b.x * cote * 1.6)


## Quelqu'un tient-il debout ici ? Un auvent au-dessus ne gêne pas, une marche de quai non plus.
func _place_au_sol(p: Vector3) -> bool:
	var q := PhysicsShapeQueryParameters3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.32
	capsule.height = 1.7
	q.shape = capsule
	q.transform = Transform3D(Basis(), p + Vector3(0, 1.0, 0))
	q.collision_mask = 1
	return joueur.get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()


## Des voyageurs sur les quais et le parvis : ils font trois pas, téléphonent, et attendent.
func _voyageurs(gare: Node3D) -> void:
	if vie == null:
		return
	var nombre := clampi(int(histoire.principal.reglages.get("passants", 30)) / 7, 2, 12)
	for place in gare.places_d_attente():
		if nombre <= 0:
			break
		var de: Vector3 = place[0]
		var vers: Vector3 = place[1]
		if not _place_au_sol(de + Vector3(0, 0.05, 0)) or not _place_au_sol(vers + Vector3(0, 0.05, 0)):
			continue
		vie.figurant(de, vers, PackedStringArray(["telephone", "bras_croises", "regarder_autour", "", "mains_hanches", "telephone", ""]))
		nombre -= 1


func _station_proche() -> int:
	var mieux := INF
	var rang := -1
	for i in stations.size():
		var d: float = (stations[i]["ou"] as Vector3).distance_squared_to(joueur.global_position)
		if d < mieux:
			mieux = d
			rang = i
	return rang


## Montre ou cache le taxi garé d'une station (il est en course).
func _garer(rang: int, present: bool) -> void:
	if rang < 0 or rang >= stations.size():
		return
	(stations[rang]["noeud"] as Node3D).visible = present
	(stations[rang]["forme"] as CollisionShape3D).set_deferred("disabled", not present)


# --- La fiche de l'arrêt : prochains passages et tickets ----------------------------------------

func _arret_proche(ou: Vector3) -> Dictionary:
	var mieux := 16.0
	var res := {}
	for a in arrets:
		var d: float = (a["ou"] as Vector3).distance_squared_to(ou)
		if d < mieux:
			mieux = d
			res = a
	return res


## Les prochains passages : [{ligne, vers, sorte, attente, choix: [[véhicule, rang de l'arrêt, sens]]}].
func passages(arret: Dictionary) -> Array:
	var res := {}
	if vie == null:
		return []
	for m in vie.mobiles:
		if m.sorte != arret["sorte"]:
			continue
		var n: int = m.noms.find(String(arret["nom"]))
		# Deux lignes ont parfois un arrêt du même nom, chacune dans sa rue.
		if n < 0 or (m.chemin.a(m.arrets[n])[0] as Vector3).distance_to(arret["ou"]) > 30.0:
			continue
		for sens in ([0.0] if m.sorte == "bus" else [1.0, -1.0]):
			if sens != 0.0 and n == (m.noms.size() - 1 if sens > 0.0 else 0):
				continue        # c'est le terminus : personne ne monte pour là-bas
			var vers: String = vie.destination(m, n) if sens == 0.0 else String(m.noms[m.noms.size() - 1 if sens > 0.0 else 0])
			var cle := "%s|%s" % [m.ligne, vers]
			if not res.has(cle):
				res[cle] = {"ligne": m.ligne, "vers": vers, "sorte": m.sorte, "attente": INF, "choix": []}
			(res[cle]["choix"] as Array).append([m, n, sens])
			res[cle]["attente"] = minf(res[cle]["attente"], vie.attente(m, n, sens))
	_presser(res.values())
	return res.values()


## Le prochain passage est trop loin : le premier véhicule libre de la ligne prend le service, hors de vue.
## Celui qui dessert déjà bientôt l'autre direction reste où il est. On n'attend jamais plus de PATIENCE.
func _presser(liste: Array) -> void:
	var pris := []
	liste.sort_custom(func(a, b): return a["attente"] < b["attente"])
	for p in liste:
		var choix: Array = (p["choix"] as Array).duplicate()
		choix.sort_custom(func(a, b): return vie.attente(a[0], a[1], a[2]) < vie.attente(b[0], b[1], b[2]))
		if p["attente"] <= PATIENCE or p["vers"] == "":
			pris.append(choix[0][0])
			continue
		for c in choix:
			if c[0] != _attendu and not c[0] in pris and vie.rapprocher(c[0], c[1], c[2]):
				pris.append(c[0])
				p["attente"] = minf(p["attente"], vie.attente(c[0], c[1], c[2]))
				break
		if p["attente"] > PATIENCE:
			# Tous sont en vue : celui-ci fera demi-tour pendant l'écran noir (attendre).
			p["attente"] = PATIENCE
			p["detour"] = choix[-1]


static func duree(secondes: float) -> String:
	if secondes < 20.0:
		return "un instant"
	if secondes < 75.0:
		return "une minute"
	return "%d minutes" % maxi(roundi(secondes / 60.0), 2)


func ouvrir_arret(ou: Vector3) -> bool:
	return survie.ouvrir_panneau(_fiche.bind(_arret_proche(ou)))


## `arret` est vide devant les distributeurs du parvis de la gare : ils ne font que vendre.
func _fiche(arret: Dictionary) -> void:
	var r := _rubrique("reseau")
	var tickets := int(survie.sac.get("ticket", 0))
	survie.titrer("%s\n%s" % ["Arrêt « %s »" % _nom_affiche(arret["nom"]) if arret.has("nom") else "Distributeur de tickets",
		"Aucun ticket en poche" if tickets == 0 else "%d ticket%s en poche" % [tickets, "s" if tickets > 1 else ""]], "tram")
	if arret.has("nom"):
		survie.section("Prochains passages")
		var liste := passages(arret)
		for p in liste:
			var nom := "Bus %s, la grande boucle" % p["ligne"] if p["vers"] == "" else "%s %s, direction %s" % ["Bus" if p["sorte"] == "bus" else "Tram", p["ligne"], p["vers"]]
			survie.ligne("%s\n%s" % [nom, _escales(p)], "Attendre %s" % duree(p["attente"]) if p["attente"] > 0.0 else "Il est là", attendre.bind(p))
		if liste.is_empty():
			survie.ligne("Plus rien ne passe. Le conducteur non plus.", "", Callable())
	survie.section("Billetterie du %s" % String(r.get("nom", "")))
	survie.ligne("%s, bus et tram\n     %s" % [String(survie.article("ticket")["nom"]), String(survie.article("ticket")["texte"])],
		"Acheter %s" % survie.euros(int(r.get("ticket", 160))), _acheter_un_ticket)
	survie.ligne("%s. « %s »" % [String(r.get("sens", "")), String(r.get("devise", ""))], "", Callable())


## Les arrêts suivants de la ligne, pour savoir où l'on va.
func _escales(p: Dictionary) -> String:
	var m: Object = p["choix"][0][0]
	var n: int = p["choix"][0][1]
	var pas := -1 if p["choix"][0][2] < 0.0 else 1
	var noms := PackedStringArray()
	for k in range(1, 6 if p["sorte"] == "bus" else 9):
		var i := n + pas * k
		if p["sorte"] == "bus":
			i = posmod(i, m.noms.size())
		elif i < 0 or i >= m.noms.size():
			break
		noms.append(_nom_affiche(m.noms[i]))
	return ", ".join(noms) + ("…" if p["sorte"] == "bus" else ".")


func _acheter_un_ticket() -> void:
	if survie.acheter("ticket"):
		Sons.jouer("ticket", -6.0)
		survie.dire("Un ticket tombe dans le bac. Il est encore chaud.")
	survie.rafraichir()


## Le véhicule attendu est-il là, portes ouvertes, dans la bonne direction ?
func _servi(p: Dictionary) -> Object:
	for c in p["choix"]:
		if vie.dessert(c[0], c[1], c[2]):
			return c[0]
	return null


## Passe le temps jusqu'à l'arrivée du véhicule choisi : les trams et les bus roulent pour de vrai.
func attendre(p: Dictionary) -> void:
	survie.fermer()
	if survie.guet.recherche() or not survie.bagarre.adversaires.is_empty():
		histoire.annoncer(String(_rubrique("phrases").get("recherche", "")), 4.0)
		return
	var passe := {"t": 0.0}
	if _servi(p) == null:
		await _ellipse(Repliques.tirer("transports/attente", _rubrique("phrases").get("attente", [])) % duree(p["attente"]), func() -> bool:
			if p.has("detour"):
				passe.t += PATIENCE * 0.5
				vie.rapprocher(p["detour"][0], p["detour"][1], p["detour"][2], true)
				p.erase("detour")
			passe.t += vie.avancer_le_temps(30.0, func() -> bool: return _servi(p) != null)
			return _servi(p) != null or passe.t > 1800.0)
	_attendu = _servi(p)
	if _attendu:
		_attendu.pause = maxf(_attendu.pause, 18.0)
		Sons.jouer("tram_cloche" if p["sorte"] == "tram" else "portes", -4.0)
	survie.laisser_passer(passe.t)


# --- Monter, voyager, descendre -------------------------------------------------------------------

## Le bus ou le tram arrêté devant le roi, ou null. Celui qu'on a attendu se rejoint même de l'autre
## côté des rails.
func a_quai() -> Object:
	if vie == null or occupe:
		return null
	var choix: Object = null
	var mieux := INF
	# Au pied du distributeur, on peut aussi rejoindre la rame arrêtée sur l'autre voie.
	var au_quai: bool = String(_arret_proche(joueur.global_position).get("sorte", "")) == "tram"
	for m in vie.mobiles:
		if (m.sorte != "tram" and m.sorte != "bus") or m.pause < 0.8:
			continue
		for w in m.wagons:
			var p: Vector3 = (w[0] as Node3D).global_transform.affine_inverse() * joueur.global_position
			# Le trottoir du bus est à sa droite ; un tram s'aborde des deux côtés.
			var portee := (8.6 if au_quai else 5.0) if m.sorte == "tram" else (6.4 if p.x > 0.0 else 2.6)
			var d := absf(p.x)
			if d < (9.5 if m == _attendu else portee) and absf(p.z) < 5.8 and absf(p.y) < 2.0:
				if m == _attendu:
					return m
				if d < mieux:
					mieux = d
					choix = m
	return choix


## « le tram R, direction Le Quai », « le bus 1409 », « le bus 1480, direction Mûrs-Érigné », « le taxi de Josiane ».
func nom_du(m: Object) -> String:
	if m.noms.is_empty():
		return "le taxi de Josiane"
	if m.sorte == "bus":
		return "le bus %s" % m.ligne if m.terminus < 0 else "le bus %s, direction %s" % [m.ligne, vie.destination(m)]
	return "le tram %s, direction %s" % [m.ligne, m.noms[m.noms.size() - 1 if m.sens > 0.0 else 0]]


func monter(m: Object) -> bool:
	if m == null or a_bord != null or occupe:
		return false
	_embarquer(m)
	voyages += 1
	Sons.jouer("tram_cloche" if m.sorte == "tram" else "portes", -4.0)
	var phrases := _rubrique("phrases")
	var billet := String(phrases.get("sans_ticket", ""))
	valide = survie.retirer("ticket")
	if valide:
		Sons.jouer("ticket", -3.0)
		var reste := int(survie.sac.get("ticket", 0))
		billet = String(phrases.get("dernier", "")) if reste == 0 else String(phrases.get("composte", "%d")) % reste
	var mot: String = histoire.portage.mot_du_voyage()
	if mot == "":
		mot = Repliques.tirer("transports/montee_" + m.sorte, _rubrique(m.sorte).get("montee", []))
	histoire.annoncer("%s\n%s" % [mot, billet], 6.5)
	return true


func _embarquer(m: Object) -> void:
	a_bord = m
	vie.a_bord = m
	Chronique.noter("trajets")
	_attendu = null
	arret_demande = false
	valide = false
	controle = false
	annonceur = false
	fuite = false
	_controle_dans = -1.0
	_roulait = m.pause <= 0.0
	joueur.call("embarquer", true)
	(joueur.get("bras") as SpringArm3D).spring_length = VUES[m.sorte][0]
	_suivre(0.0)
	if not histoire.vus.has(m.sorte):
		histoire.vus[m.sorte] = true
		histoire.call("_rafraichir")


## La voiture où se tient le roi : celle du milieu pour un tram.
func _voiture() -> Node3D:
	return a_bord.wagons[a_bord.wagons.size() / 2][0]


## Le roi suit le véhicule ; la caméra reste derrière lui dans les virages, et le joueur garde la
## main pour regarder ailleurs (son écart par rapport au cap est conservé).
func _suivre(delta: float) -> void:
	joueur.global_position = _voiture().global_position + Vector3(0, VUES[a_bord.sorte][1], 0)
	joueur.velocity = Vector3.ZERO
	var sens: Vector3 = (a_bord.chemin.a(a_bord.d)[1] as Vector3) * float(a_bord.sens)
	var cap := atan2(-sens.x, -sens.z)
	if delta <= 0.0:
		_cap = cap
		joueur.set("lacet", cap)
		joueur.set("tangage", -0.32)
		return
	var ecart := float(joueur.get("lacet")) - _cap
	_cap = lerp_angle(_cap, cap, minf(1.0, (2.6 if a_bord.sorte == "taxi" else 1.6) * delta))
	joueur.set("lacet", _cap + ecart)


## Ce que propose la touche E à bord.
func verbe() -> String:
	if a_bord == null or occupe:
		return ""
	if a_bord.sorte == "taxi":
		return "" if a_bord.arrive or a_bord.halte < INF else "descendre ici"
	if a_bord.pause > 0.0:
		return "descendre du %s" % a_bord.sorte
	return "(arrêt demandé)" if arret_demande else "demander l'arrêt"


## La touche E à bord : demander l'arrêt, ou descendre.
func agir() -> bool:
	if a_bord == null or occupe:
		return false
	if a_bord.sorte == "taxi":
		if verbe() == "":
			return false
		a_bord.halte = a_bord.d + a_bord.allure * a_bord.allure / 3.0 + 4.0
		return true
	if a_bord.pause > 0.0:
		return descendre()
	if not arret_demande:
		arret_demande = true
		Sons.jouer("arret_demande", -3.0)
	histoire.annoncer(String(_rubrique("phrases").get("arret", "%s")) % _nom_affiche(vie.prochain_nom(a_bord)), 4.0)
	return true


## Le roi s'est évanoui loin du centre : on l'a assis à l'arrêt le plus proche. Rend le nom de l'arrêt.
func secourir() -> String:
	var mieux := {}
	for a in arrets:
		if mieux.is_empty() or (a["ou"] as Vector3).distance_squared_to(joueur.global_position) < (mieux["ou"] as Vector3).distance_squared_to(joueur.global_position):
			mieux = a
	if mieux.is_empty():
		return ""
	joueur.global_position = mieux["ou"] + Vector3(0, 0.1, 0)
	histoire.principal.arriver()
	await get_tree().physics_frame       # les murs tout neufs ne comptent qu'au prochain pas de la physique
	await get_tree().physics_frame
	for rayon in [1.0, 1.4, 2.0, 3.0]:
		for p in _autour(mieux["ou"], rayon):
			if joueur.call("_place_libre", p) and not Reseau.sur_la_chaussee(Vector2(p.x, p.z)):
				joueur.global_position = p + Vector3(0, 0.1, 0)
				return _nom_affiche(mieux["nom"])
	return _nom_affiche(mieux["nom"])


## Pose le roi sur un trottoir libre à côté du véhicule : jamais sur les rails, et hors de la
## chaussée si possible.
func descendre() -> bool:
	if a_bord == null:
		return false
	var m := a_bord
	var ou := _trottoir()
	if ou == Vector3.INF:
		histoire.annoncer(String(_rubrique("phrases").get("impossible", "")), 4.0)
		return false
	var de := _voiture().global_position
	a_bord = null
	vie.a_bord = null
	arret_demande = false
	joueur.call("embarquer", false)
	joueur.global_position = ou + Vector3(0, 0.1, 0)
	joueur.set("lacet", atan2(ou.x - de.x, ou.z - de.z))
	if m.sorte != "taxi":
		Sons.jouer("portes", -6.0)
		if annonceur:
			histoire.annoncer(String(_rubrique("phrases").get("applaudi", "")), 5.0)
		else:
			histoire.annoncer(Repliques.tirer("transports/descente_" + m.sorte, _rubrique(m.sorte).get("descente", [])), 5.0)
	if fuite:
		fuite = false
		survie.larcin.denoncer(1, null, true)
	histoire.sauvegarder()
	return true


static func _autour(ou: Vector3, rayon: float) -> Array:
	var res := []
	for k in 8:
		res.append(Relief.au_sol(ou + Vector3(cos(k * TAU / 8.0), 0, sin(k * TAU / 8.0)) * rayon))
	return res


func _trottoir() -> Vector3:
	var w := _voiture()
	var essais := []
	if a_bord.sorte == "bus" and a_bord.arret >= 0:
		# Le trottoir de l'arrêt lui-même, relevé par l'outil qui a tracé la ligne.
		var t: Vector3 = Reseau.arrets_du_bus(a_bord.chemin)[a_bord.arret]["trottoir"]
		if t.distance_to(w.global_position) < 14.0:
			for long in [0.0, 1.5, -1.5, 3.0, -3.0]:
				essais.append(t - w.global_basis.z * float(long))
	elif a_bord.sorte == "tram" and a_bord.arret >= 0:
		# Le quai, autour du distributeur : l'outil l'a posé là où l'on tient sans gêner personne.
		for a in arrets:
			if a["sorte"] == "tram" and a["nom"] == a_bord.noms[a_bord.arret] and (a["ou"] as Vector3).distance_to(w.global_position) < 24.0:
				essais = _autour(a["ou"], 1.2)
	elif a_bord.sorte == "taxi" and _course.get("station", -1) >= 0:
		var s: Dictionary = stations[_course["station"]]
		if (s["ou"] as Vector3).distance_to(w.global_position) < 30.0:
			essais = _autour(s["josiane"], 1.8)
	# Quais et trottoirs mordent parfois sur la largeur officielle de la rue : on y consent en second.
	for marge in [0.3, -1.6]:
		for p in essais:
			var plan := Vector2(p.x, p.z)
			if histoire.call("_distance_lignes", plan, "tram") >= 2.2 and not Reseau.sur_la_chaussee(plan, marge) and joueur.call("_place_libre", Relief.au_sol(p)):
				return Relief.au_sol(p)
	# Sinon : à droite d'abord (les portes du bus et du taxi), de plus en plus loin.
	for strict in [true, false]:
		for lateral in [2.4, 3.0, 3.8, 4.8, 6.0, 7.5, 9.0]:
			for long in [0.0, 4.0, -4.0, 8.0, -8.0, 12.0, -12.0]:
				for s in [1.0, -1.0]:
					var p := Relief.au_sol(w.global_position + w.global_basis.x * s * lateral + w.global_basis.z * long)
					var plan := Vector2(p.x, p.z)
					if histoire.call("_distance_lignes", plan, "tram") < 2.2 or (strict and Reseau.sur_la_chaussee(plan)):
						continue
					if joueur.call("_place_libre", p):
						return p
	return Vector3.INF


# --- La touche B : fermer les yeux ------------------------------------------------------------------

## Ce que propose la seconde touche (B) : elle abrège le voyage.
func proposition() -> String:
	if a_bord == null or occupe or fuite or histoire.occupe():
		return ""
	if a_bord.sorte == "taxi" and (a_bord.arrive or a_bord.halte < INF):
		return ""
	return "fermer les yeux" + (" jusqu'à l'arrivée" if a_bord.sorte == "taxi" and not Tactile.actif() else "")


## La touche B à bord : dormir jusqu'où ? En taxi, jusqu'au bout.
func choisir_le_reveil() -> void:
	if proposition() == "":
		return
	if a_bord.sorte == "taxi":
		fermer_les_yeux()
		return
	survie.ouvrir_panneau(func() -> void:
		survie.titrer(String(_rubrique("phrases").get("reveil", "")), "tram")
		var passe := {}
		var d := 0.0
		for n in _prochains(a_bord):
			d += vie.attente(a_bord, n) if passe.is_empty() else _entre(a_bord, passe["n"], n)
			passe["n"] = n
			survie.ligne("%s\n%s" % [_nom_affiche(a_bord.noms[n]), duree(d)], "Me réveiller là", _dormir_jusqu_a.bind(n)))


func _dormir_jusqu_a(n: int) -> void:
	survie.fermer()
	fermer_les_yeux(n)


## Les arrêts à venir, jusqu'au terminus de la ligne ou au bout du tour.
func _prochains(m: Object) -> Array:
	var res := []
	var n: int = vie._prochain_arret(m)
	while n >= 0 and res.size() < mini(REVEILS, m.arrets.size() - 1):
		res.append(n)
		if m.sorte == "tram":
			n += int(m.sens)
			if n >= m.arrets.size():
				break
		else:
			n = (n + 1) % m.arrets.size()
	return res


## Secondes de trajet d'un arrêt au suivant, celle de l'arrêt comprise.
func _entre(m: Object, de: int, vers: int) -> float:
	var metres := absf(m.arrets[vers] - m.arrets[de]) if m.sorte == "tram" else fposmod(m.arrets[vers] - m.arrets[de], m.chemin.longueur)
	return metres / 9.0 + 9.0


## Dort jusqu'à l'arrêt `jusque` (par défaut, le prochain), ou jusqu'à la fin de la course.
func fermer_les_yeux(jusque := -1) -> void:
	if proposition() == "" or a_bord.sorte != "taxi" and jusque < 0 and a_bord.pause > 0.0:
		return
	var m := a_bord
	var phrase := Repliques.tirer("transports/sommeil", _rubrique("phrases").get("sommeil", []))
	if m.sorte == "taxi":
		await _ellipse(phrase, func() -> bool:
			m.pause = 0.0
			m.d = maxf(m.d, m.chemin.longueur - 9.0)
			m.allure = 3.0
			return true)
		return
	var passe := {"t": 0.0}
	var reveil := func() -> bool: return m.pause > 0.0 and (jusque < 0 or m.arret == jusque)
	await _ellipse(phrase, func() -> bool:
		passe.t += vie.avancer_le_temps(30.0, reveil)
		return reveil.call() or passe.t > 3000.0)
	survie.laisser_passer(passe.t)
	m.pause = maxf(m.pause, 7.0)
	_roulait = false
	# La contrôleuse aime beaucoup les gens qui dorment.
	if _controle_dans > 0.0 and not arret_demande:
		_controler()


## Écran noir, une phrase, et `faire` qu'on rappelle jusqu'à ce qu'il ait fini.
func _ellipse(phrase: String, faire: Callable) -> void:
	occupe = true
	joueur.set("bloque", true)
	joueur.velocity = Vector3(0, joueur.velocity.y, 0)
	_phrase.text = phrase
	_voile.visible = true
	await _noircir(1.0)
	while is_inside_tree() and not faire.call():
		await get_tree().process_frame
	if a_bord != null:
		_suivre(0.0)
	histoire.principal.arriver()       # le quartier où l'on se réveille n'est peut-être pas bâti
	if phrase != "" and is_inside_tree():
		await get_tree().create_timer(1.6).timeout
	await _noircir(0.0)
	_voile.visible = false
	occupe = false
	if not histoire.occupe():
		joueur.set("bloque", false)


func _noircir(force: float) -> void:
	var tw := create_tween()
	tw.tween_property(_voile, "modulate:a", force, 0.35)
	await tw.finished


# --- Madame Poinçon, contrôleuse ----------------------------------------------------------------------

## Le véhicule vient de repartir : annonce de l'arrêt, et la contrôleuse est peut-être montée.
func _au_depart() -> void:
	var r := _rubrique("reseau")
	var nom := _nom_affiche(vie.prochain_nom(a_bord))
	if annonceur:
		histoire.annoncer("René : « %s »" % (String(r.get("annonce_roi", "%s")) % nom), 5.0)
	elif not Sons.parle():
		Sons.jouer("arret_demande", -12.0, 0.8)
		Sons.dire_annonce("Voix du tram : « %s »" % (String(r.get("annonce", "%s")) % nom))
	# Le premier voyage est toujours tranquille : on apprend d'abord à prendre le bus.
	var chance := float(r.get("chance_controle", 0.35)) * (0.4 if valide else 1.0)
	if not controle and not fuite and voyages > 1 and not survie.tranquille and alea.randf() < chance:
		_controle_dans = alea.randf_range(4.0, 7.0)


func _controler() -> void:
	_controle_dans = -1.0
	if a_bord == null or a_bord.sorte == "taxi" or controle:
		return
	controle = true
	if survie.effet_habits("controle") == 0.0:
		# La casquette d'Hector : entre gens de transport, on se salue.
		histoire.annoncer(Repliques.tirer("logis/casquette", histoire.logis.communs("casquette")), 6.0)
		return
	if valide:
		_converser("controle_valide_%d" % (int(_tours.get("controle", 0)) % 3), "controleuse")
		_tours["controle"] = int(_tours.get("controle", 0)) + 1
	else:
		Rumeur.fait("fraude")
		_converser("controle_fraude", "controleuse", fraudes)
		fraudes += 1


## Une conversation à bord : la personne n'est pas devant le roi, son portrait s'affiche à côté du texte.
## `fois` : combien de fois elle a déjà eu lieu ; elle commence autrement ensuite (« encore », dans le texte).
func _converser(nom: String, visage: String, fois := 0) -> void:
	var contenu: Dictionary = (histoire.donnees.get("dialogues", {}) as Dictionary).get(nom, {})
	if contenu.is_empty():
		return
	var encore: Array = contenu.get("encore", [])
	if fois > 0 and not encore.is_empty():
		contenu = contenu.duplicate()
		contenu["debut"] = encore[mini(fois, encore.size()) - 1]
	joueur.set("bloque", true)
	histoire.call("_alleger", true)
	histoire.dialogue.ouvrir(contenu, visage)


# --- Josiane Compteur, taxi ------------------------------------------------------------------------------

func prix(metres: float) -> int:
	var t := _rubrique("taxi")
	return roundi((float(t.get("prise", 300)) + float(t.get("kilometre", 160)) * metres / 1000.0) / 10.0) * 10


## Où Josiane peut aller d'ici : les autres stations, et le but de la quête s'il est loin.
func destinations() -> Array:
	var res := []
	if _ici < 0:
		return res
	var depart: Array = stations[_ici]["bout"]
	for cle in histoire.cibles():
		var but: Vector3 = histoire.lieux[cle]
		var r := Reseau.rue_proche(Vector2(but.x, but.z))
		if r.is_empty() or but.distance_to(joueur.global_position) < 120.0 or not Relief.dehors(but):
			continue
		var l := Reseau.longueur_de_la_course(depart, r)
		if l > 60.0:
			res.append({"nom": String(_rubrique("taxi").get("quete", "")), "bout": r, "longueur": l, "station": -1, "prix": prix(l)})
		break
	var autres := []
	for i in stations.size():
		if i != _ici:
			var l := Reseau.longueur_de_la_course(depart, stations[i]["bout"])
			autres.append({"nom": String(stations[i]["nom"]), "bout": stations[i]["bout"], "longueur": l, "station": i, "prix": prix(l)})
	autres.sort_custom(func(a, b): return a["longueur"] < b["longueur"])
	return res + autres


func _choisir_la_course() -> void:
	if a_bord != null or occupe or _ici < 0:
		return
	var liste := destinations()
	survie.ouvrir_panneau(func() -> void:
		survie.titrer("%s\nOn paie à l'arrivée" % String(_rubrique("taxi").get("titre", "")), "tram")
		survie.section("Emmenez-moi à…")
		for d in liste:
			var nom := String(d["nom"])
			survie.ligne("%s\n%s" % [nom[0].to_upper() + nom.substr(1), distance(d["longueur"])],
				"Partir %s" % survie.euros(d["prix"]), partir.bind(d))
		survie.ligne(String(_rubrique("phrases").get("loin", "")), "", Callable()))


static func distance(metres: float) -> String:
	return "%d m" % (roundi(metres / 10.0) * 10) if metres < 1000.0 else ("%.1f km" % (metres / 1000.0)).replace(".", ",")


func partir(d: Dictionary) -> void:
	survie.fermer()
	if survie.guet.recherche():
		histoire.annoncer(String(_rubrique("phrases").get("recherche", "")), 4.0)
		return
	_course = {"prix": d["prix"], "station": d["station"], "de": _ici, "vers": d["nom"], "longueur": d["longueur"]}
	await _ellipse("", func() -> bool:
		var trajet := Reseau.course(stations[_ici]["bout"], d["bout"])
		_course["longueur"] = trajet.longueur
		_garer(_ici, false)
		_garer(d["station"], false)
		_josiane_visible(false)
		var m: Object = vie.taxi(trajet)
		Sons.suivre(m)
		_embarquer(m)
		valide = true
		return true)
	Sons.jouer("portiere", -4.0)
	_bavarde_dans = 5.0


func _josiane_visible(oui: bool) -> void:
	if histoire.pnj.has("josiane"):
		(histoire.pnj["josiane"] as Node3D).visible = oui


## Le taxi s'est arrêté : Josiane tend la main.
func _arriver() -> void:
	_course["fini"] = true
	if a_bord.halte < INF:
		# Déposé en route : on ne paie que le chemin fait.
		_course["prix"] = mini(prix(a_bord.d), int(_course["prix"]))
		_course["station"] = -1
	courses += 1
	_converser("taxi_arrivee", "chauffeuse")


func _fin_de_course() -> void:
	var filer: bool = _course.get("filer", false)
	await _ellipse("", func() -> bool:
		if a_bord != null and not descendre():
			# Nulle part où poser le roi : on le rend à la station de départ.
			_course["station"] = _course["de"]
			a_bord.noeud.global_position = stations[_course["de"]]["ou"]
			descendre()
		vie.ranger_taxi()
		_garer(_course["de"], true)
		if int(_course["station"]) >= 0:
			_garer(_course["station"], true)
		_ici = _station_proche()
		_placer_josiane()
		return true)
	Sons.jouer("portiere", -6.0)
	if filer:
		survie.larcin.denoncer(1, null, true)
	_course = {}


## Josiane attend toujours à la station la plus proche du roi.
func _placer_josiane() -> void:
	if _ici < 0:
		return
	var p: Vector3 = stations[_ici]["josiane"]
	histoire.lieux["josiane"] = p
	if histoire.pnj.has("josiane"):
		var n := histoire.pnj["josiane"] as Node3D
		n.global_position = p
		n.visible = true
		histoire.call("_tourner_vers", n, p + (p - (stations[_ici]["ou"] as Vector3)))   # dos à sa voiture


# --- Dialogues : conditions, effets, montants --------------------------------------------------------------

## Conditions « survie:… » des dialogues, quand c'est une affaire de transports.
func condition(nom: String) -> bool:
	match nom:
		"dette_josiane":
			return dette > 0
		"dette_payable":
			return dette > 0 and survie.argent >= dette
		"course_payable":
			return survie.argent >= int(_course.get("prix", 0))
		"amende_payable":
			return survie.argent >= int(_rubrique("reseau").get("amende", 800))
		"ubiquite":
			return courses >= 2
		"tour_1", "tour_2":
			return _paroles % 3 == int(nom.right(1))
	return false


## Les montants qu'une réponse peut citer : {course}, {dette}, {amende}.
func montants(texte: String) -> String:
	if not texte.contains("{"):
		return texte
	return texte.format({"course": survie.euros(int(_course.get("prix", 0))), "dette": survie.euros(dette),
		"amende": survie.euros(int(_rubrique("reseau").get("amende", 800)))})


## Effets « transport:… ». L'argent change de main tout de suite ; le reste attend la fin de la conversation.
func effet(nom: String) -> void:
	match nom:
		"ticket":
			survie.sac["ticket"] = int(survie.sac.get("ticket", 0)) + 1
			Sons.jouer("ticket", -4.0)
		"grace":
			valide = true
		"amende":
			_regler(int(_rubrique("reseau").get("amende", 800)))
			valide = true
		"micro":
			annonceur = true
			valide = true
		"fuite":
			fuite = true
			arret_demande = true
		"payer":
			_regler(int(_course.get("prix", 0)))
		"rembourser":
			_regler(dette)
			dette = 0
		"ardoise":
			dette += int(_course.get("prix", 0))
		"grivelerie":
			_course["filer"] = true
		"taxi":
			_suite = "taxi"


func _regler(somme: int) -> void:
	survie.argent = maxi(survie.argent - somme, 0)
	Sons.jouer("pieces", -6.0)


func apres_dialogue() -> void:
	_paroles += 1
	if _course.get("fini", false) and a_bord != null:
		_fin_de_course.call_deferred()
	elif _suite == "taxi":
		_choisir_la_course.call_deferred()
	_suite = ""


# --- Sauvegarde ----------------------------------------------------------------------------------------------

func etat_sauvegarde() -> Dictionary:
	return {"dette": dette, "courses": courses, "voyages": voyages, "fraudes": fraudes}


func charger(s: Dictionary) -> void:
	dette = maxi(int(s.get("dette", 0)), 0)
	courses = int(s.get("courses", 0))
	voyages = int(s.get("voyages", 0))
	fraudes = int(s.get("fraudes", 0))


# --- Déroulement -----------------------------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	if a_bord == null or occupe:
		return
	_suivre(delta)
	if arret_demande and a_bord.sorte != "taxi" and a_bord.pause > 0.0 and not histoire.occupe():
		if not descendre():
			arret_demande = false


func _process(delta: float) -> void:
	if histoire == null or not histoire.get("pret"):
		return
	_temps += delta
	_afficher()
	if occupe:
		return
	if a_bord != null:
		_vivre_a_bord(delta)
		return
	if _temps >= _prochaine_ronde:
		_prochaine_ronde = _temps + 0.5
		if _attendu != null and _attendu.pause <= 0.0:
			_attendu = null
		var ici := _station_proche()
		if ici != _ici and not histoire.occupe():
			_ici = ici
			_placer_josiane()
		# Même sans lire la fiche, celui qui patiente à un arrêt finit par voir venir quelque chose.
		_faction += 1
		if _faction % 16 == 0:
			for a in arrets:
				if (a["ou"] as Vector3).distance_to(joueur.global_position) < 25.0:
					passages(a)
					break
	_annoncer_en_gare(delta)


func _vivre_a_bord(delta: float) -> void:
	if histoire.occupe():
		return
	if a_bord.sorte == "taxi":
		if a_bord.arrive:
			if not _course.get("fini", false):
				_arriver()
			return
		_bavarde_dans -= delta
		if _bavarde_dans <= 0.0:
			_bavarde_dans = alea.randf_range(13.0, 18.0)
			histoire.annoncer(Repliques.tirer("transports/bavardages", _rubrique("taxi").get("bavardages", [])), 6.0)
		return
	var roule: bool = a_bord.pause <= 0.0
	if roule and not _roulait:
		_au_depart()
	_roulait = roule
	if _controle_dans > 0.0 and roule:
		_controle_dans -= delta
		if _controle_dans <= 0.0:
			_controler()


## Les haut-parleurs de la gare, quand on est à portée d'oreille.
func _annoncer_en_gare(delta: float) -> void:
	var gare: Node3D = histoire.principal.gare
	if gare == null or histoire.occupe() or gare.distance_au_quai(joueur.global_position) > 55.0 \
			or String(histoire.interieurs.get("dedans")) != "" or survie.guet.recherche():
		return
	_annonce_gare -= delta
	var bouge: bool = gare.humeur != _humeur_du_train
	# On ne coupe la parole à personne : l'annonce attend son tour, sans être tirée d'avance.
	if not (bouge or _annonce_gare <= 0.0) or Sons.parle() or histoire.bandeau.modulate.a > 0.0:
		return
	var r := _rubrique("gare")
	var phrase := ""
	if bouge:
		_humeur_du_train = gare.humeur
		phrase = Repliques.phrase("transports/train_" + gare.humeur, (r.get("train", {}) as Dictionary).get(gare.humeur, ""))
	else:
		phrase = Repliques.tirer("transports/gare", r.get("annonces", []))
	if phrase == "":
		return
	_annonce_gare = alea.randf_range(38.0, 60.0)
	Sons.jouer("carillon_gare", -6.0)
	await get_tree().create_timer(1.7).timeout
	if is_inside_tree() and not histoire.occupe() and a_bord == null:
		histoire.annoncer(phrase, 7.0)


# --- Interface ---------------------------------------------------------------------------------------------------

func _interface() -> void:
	_voile = ColorRect.new()
	_voile.color = Color(0.03, 0.02, 0.06)
	_voile.modulate.a = 0.0
	_voile.visible = false
	_voile.add_to_group("rideaux")
	_voile.set_anchors_preset(Control.PRESET_FULL_RECT)
	_voile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_voile)
	_phrase = Label.new()
	_phrase.set_anchors_preset(Control.PRESET_FULL_RECT)
	_phrase.offset_left = 140
	_phrase.offset_right = -140
	_phrase.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_phrase.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_phrase.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	Apparence.en_titre(_phrase, 36, Color("f2e6c7"))
	_voile.add_child(_phrase)
	# La girouette : lettres ambrées sur fond noir, comme au-dessus du pare-brise.
	_girouette = PanelContainer.new()
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.05, 0.05, 0.08, 0.88)
	s.border_color = Color(0.25, 0.27, 0.33)
	s.set_border_width_all(2)
	s.set_corner_radius_all(6)
	s.content_margin_left = 14
	s.content_margin_right = 14
	s.content_margin_top = 6
	s.content_margin_bottom = 8
	_girouette.add_theme_stylebox_override("panel", s)
	_girouette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_girouette.visible = false
	_texte = Label.new()
	_texte.add_theme_font_size_override("font_size", 20)
	_texte.add_theme_color_override("font_color", AMBRE)
	_girouette.add_child(_texte)
	survie.sous_les_jauges(_girouette)


func _afficher() -> void:
	_girouette.visible = a_bord != null
	if a_bord == null:
		return
	if a_bord.sorte == "taxi":
		var fait := clampf(a_bord.d / maxf(float(_course.get("longueur", 1.0)), 1.0), 0.0, 1.0)
		_texte.text = "TAXI COMPTEUR\nVers %s : %s\nCompteur : %s" % [String(_course.get("vers", "")).to_lower() if int(_course.get("station", -1)) < 0 else String(_course.get("vers", "")),
			distance(maxf(float(_course.get("longueur", 0.0)) - a_bord.d, 0.0)), survie.euros(mini(prix(a_bord.d), int(_course.get("prix", 0))) if fait < 1.0 else int(_course.get("prix", 0)))]
		return
	var entete := "BUS %s" % a_bord.ligne if a_bord.sorte == "bus" else "TRAM %s" % a_bord.ligne
	if a_bord.sorte == "tram":
		entete += "  vers %s" % String(a_bord.noms[a_bord.noms.size() - 1 if a_bord.sens > 0.0 else 0])
	elif a_bord.terminus >= 0:
		entete += "  vers %s" % vie.destination(a_bord)
	var corps: String
	if a_bord.pause > 0.0 and a_bord.arret >= 0:
		corps = "Arrêt : %s" % _nom_affiche(a_bord.noms[a_bord.arret])
	else:
		corps = "Prochain arrêt : %s" % _nom_affiche(vie.prochain_nom(a_bord))
	_texte.text = "%s\n%s%s\n%s" % [entete, corps, "   (demandé)" if arret_demande else "", "Ticket composté" if valide else "Sans ticket"]
