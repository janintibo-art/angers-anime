extends Node3D
## La quête 5, « Le Tricouillard fait des siennes » : les cinq sculptures bavardes de la Maison d'Adam, Pixel qui connaît celui qui tient
## l'interrupteur du soleil, Narcisse et son musée au pied de l'arbre, et la maison qui se souvient (souvenir_maison.gd). Le jour, le bois
## dort et se regarde ; le soir, il se réveille et parle. Les répliques sont dans donnees/histoire.json (« bavardages » : ce qu'on
## se dit une fois l'affaire finie, jamais deux fois la même chose).

const MaisonAdam := preload("res://scripts/maison_adam.gd")
const Souvenir := preload("res://scripts/souvenir_maison.gd")
const Perso := preload("res://scripts/personnage.gd")
const Relief := preload("res://scripts/relief.gd")
const Sons := preload("res://scripts/sons.gd")
const Fils := preload("res://scripts/fils.gd")
const Repliques := preload("res://scripts/repliques.gd")
const QUETE := "Q05"
## Ce que le roi voit quand elles dorment.
const DE_BOIS := {"tricouillard": "la sculpture du coin", "adam_flute": "le joueur de flûte", "adam_cornemuse": "le joueur de cornemuse",
		"adam_couple": "les amoureux de bois"}
## Le témoin qui porte chaque indice, tant que le roi ne l'a pas trouvé.
const INDICES := {"adam_flute": "adam_flute", "adam_cornemuse": "adam_cornemuse", "adam_belle": "adam_couple"}
## L'arbre de la place, le côté où Narcisse tient son musée (la statue cache l'autre), et la tour où va le fil de la fin.
const ARBRE := Vector2(124.25, 40.75)
const VERS_LE_PUBLIC := Vector2(0.88, -0.48)
const TOUR := Vector3(51.9, 62.0, -36.0)
## De combien le galant se penche quand le roi le pousse.
const DEUX_CENTIMETRES := 0.085

var histoire: Node3D
var joueur: CharacterBody3D
var nid: Node3D
var grelot: Node3D
var galant: Node3D
var _modeles := {}                 # nom du modèle -> lui, et ce qui le fait vivre
var _tour := 0.0
var _a_montrer := false            # la maison va montrer son souvenir, dès que la bulle se ferme
var _heure_du_roi := 1


func preparer(p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	histoire = p_histoire
	joueur = p_joueur


## Où se tient chacun ; à faire avant que l'histoire ne pose ses personnages.
func placer() -> void:
	var lieux: Dictionary = histoire.lieux
	for id in DE_BOIS:
		var p := MaisonAdam.place("adam_belle" if id == "adam_couple" else id)
		lieux[id] = p[0]
		histoire.orientations[id] = p[1]
	var devant := func(x: float, z: float) -> Vector3:
		var droite := Vector2(MaisonAdam.VERS_PLACE.y, -MaisonAdam.VERS_PLACE.x)
		var q: Vector2 = (MaisonAdam.COIN + MaisonAdam.EST) * 0.5 + droite * x + MaisonAdam.VERS_PLACE * z
		return Relief.au_sol(Vector3(q.x, 0.0, q.y))
	lieux["maison_adam"] = devant.call(-1.0, 5.6)
	lieux["pixel_adam"] = devant.call(-5.6, 4.4)
	lieux["maison_main"] = devant.call(3.38, 0.35)
	var ou := ARBRE + VERS_LE_PUBLIC * 1.45 + Vector2(-VERS_LE_PUBLIC.y, VERS_LE_PUBLIC.x) * 0.90
	lieux["narcisse"] = Relief.au_sol(Vector3(ou.x, 0.0, ou.y))
	histoire.orientations["narcisse"] = atan2(-VERS_LE_PUBLIC.x, -VERS_LE_PUBLIC.y)


## Une fois les personnages posés : le second des amoureux, le musée, et chacun dans l'état où la partie l'a laissé.
func installer() -> void:
	for id in DE_BOIS:
		if histoire.pnj.has(id):
			var m: Node3D = histoire.pnj[id].get_meta("modele")
			_modeles["adam_belle" if id == "adam_couple" else id] = m
			histoire.pnj[id].set_meta("champ", 36.0)
			(histoire.pnj[id].get_meta("etiquette") as Label3D).position.z = -0.55       # devant la console, pas dedans
	if histoire.pnj.has("adam_couple"):
		var couple: Node3D = histoire.pnj["adam_couple"]
		galant = Perso.creer("adam_galant")
		if galant:
			couple.add_child(galant)
			galant.global_position = MaisonAdam.place("adam_galant")[0]
			_modeles["adam_galant"] = galant
			histoire.principal.acteurs.inscrire(galant, "adam_galant", "Copeau")
			if histoire.drapeaux.has("mains_jointes"):
				galant.position += _vers_elle()
	_ouvrir_le_musee()
	regler()


func _ouvrir_le_musee() -> void:
	var ou := ARBRE + VERS_LE_PUBLIC * 1.05
	nid = _poser("res://modeles/nid_narcisse.glb", Relief.au_sol(Vector3(ou.x, 0.0, ou.y)), histoire.orientations.get("narcisse", 0.0) + PI)
	if nid == null:
		return
	grelot = _poser("res://modeles/grelot.glb", nid.global_position + Vector3(0.0, 0.235, 0.0), 0.7)
	grelot.scale = Vector3.ONE * 1.25
	var ecriteau := Label3D.new()
	ecriteau.text = "MUSÉE\nPRIVÉ"
	ecriteau.font = preload("res://polices/titres.ttf")
	ecriteau.font_size = 48
	ecriteau.pixel_size = 0.00115
	ecriteau.line_spacing = -14.0
	ecriteau.modulate = Color(0.24, 0.12, 0.08)
	ecriteau.outline_size = 0
	ecriteau.double_sided = false
	ecriteau.position = Vector3(0.336, 0.340, 0.260)
	ecriteau.rotation.z = -0.06
	ecriteau.visibility_range_end = 14.0
	nid.add_child(ecriteau)
	var corps := StaticBody3D.new()
	corps.collision_layer = 1
	var forme := CollisionShape3D.new()
	var rond := CylinderShape3D.new()
	rond.radius = 0.50
	rond.height = 0.30
	forme.shape = rond
	forme.position.y = 0.15
	corps.add_child(forme)
	nid.add_child(corps)


func _poser(chemin: String, ou: Vector3, angle: float) -> Node3D:
	if not ResourceLoader.exists(chemin):
		return null
	var n := (load(chemin) as PackedScene).instantiate() as Node3D
	add_child(n)
	n.global_position = ou
	n.rotation.y = angle
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		mi.material_override = MaisonAdam.peinture()
		mi.visibility_range_end = 60.0
	return n


# --- Ce qui change avec l'heure et l'histoire --------------------------------------------------------------------

func soir() -> bool:
	return int(histoire.principal.ambiance) > 0


func finie() -> bool:
	return String(histoire.quetes.get(QUETE, "")) == "finie"


## Vrai quand les sculptures parlent.
func eveillees() -> bool:
	return soir() and histoire.quetes.has(QUETE)


func _etape() -> String:
	return String(histoire.objectif_courant(QUETE).get("id", ""))


func _process(delta: float) -> void:
	_tour -= delta
	if _tour > 0.0 or histoire == null or not histoire.pret or histoire.principal.has_node("Cinematique"):
		return
	_tour = 0.4
	# Le soir est tombé tout seul, ou le joueur l'a choisi dans les réglages.
	if soir() and _etape() == "soir" and not histoire.occupe():
		histoire.accomplir(QUETE, "soir")
	regler()


func regler() -> void:
	var en_cours := String(histoire.quetes.get(QUETE, "")) == "active"
	var debout := eveillees()
	for id in DE_BOIS:
		if not histoire.pnj.has(id):
			continue
		var fiche: Dictionary = histoire.donnees["pnj"][id]
		var nom: Label3D = histoire.pnj[id].get_meta("etiquette")
		fiche["verbe"] = ("parler au" if id == "tricouillard" else "parler à") if debout else "regarder"
		fiche["nom"] = nom.text if debout else DE_BOIS[id]
		if not debout:
			nom.visible = false
		elif not nom.visible and not histoire.dialogue.ouvert:
			nom.visible = true
	for nom in _modeles:
		var vie: Node = _modeles[nom].get_meta("pigeon", null)
		if vie:
			vie.set("reveillee", debout)
			if INDICES.has(nom):
				vie.call("montrer", "indice", en_cours and not histoire.faits.has("Q05.temoins." + INDICES[nom]) and not histoire.objets.has("grelot"))
	if _modeles.has("tricouillard"):
		_modeles["tricouillard"].get_meta("pigeon").call("montrer", "troisieme", histoire.drapeaux.has("grelot_rendu"))
	_montrer("pixel_adam", en_cours)
	_montrer("narcisse", en_cours or finie())
	_montrer("maison_main", _etape() == "memoire" or finie() and soir())
	if histoire.pnj.has("maison_main") and finie():
		var fiche: Dictionary = histoire.donnees["pnj"]["maison_main"]
		fiche["verbe"] = "revoir"
		fiche["nom"] = "le souvenir de la maison"
	if nid:
		nid.visible = en_cours or finie()
		grelot.visible = nid.visible and (not histoire.faits.has("Q05.nid") and not histoire.objets.has("grelot") or histoire.drapeaux.has("grelot_vrai"))


func _montrer(id: String, oui: bool) -> void:
	if histoire.pnj.has(id):
		histoire.pnj[id].visible = oui


# --- Ce que demandent les dialogues ---------------------------------------------------------------------------------

## « maison:… » dans donnees/histoire.json.
func effet(quoi: String) -> void:
	var m := quoi.split(".", true, 1)
	match m[0]:
		"indice":
			_modeles[m[1]].get_meta("pigeon").call("montrer", "indice", false)
			Sons.jouer("bouton", -6.0)
		"mains":
			_se_donner_la_main()
		"pris":
			if grelot:
				grelot.visible = false
			Sons.jouer("grelots", -8.0)
		"grelot":
			histoire.drapeaux["grelot_rendu"] = true
			histoire.objets.erase("grelot")
			_modeles["tricouillard"].get_meta("pigeon").call("montrer", "troisieme", true)
			Sons.jouer("grelots", -4.0)
		"rendu":
			histoire.drapeaux["narcisse_rendu"] = true
		"souvenir":
			_a_montrer = true
		"fil":
			_fil_vers_la_cathedrale()


## Il connaît quelqu'un qui tient l'interrupteur.
func heure(quoi: String) -> void:
	Sons.jouer("interrupteur", -2.0)
	changer_l_heure({"jour": 0, "soir": 1, "nuit": 2}.get(quoi, 0))


func changer_l_heure(ambiance: int) -> void:
	var principal: Node3D = histoire.principal
	principal.ambiance = ambiance
	principal.pluie = false
	principal.appliquer_ambiance()
	histoire.interieurs.heure_changee()
	histoire.heure_changee()
	regler()


## Le petit bout de chemin qui manquait depuis 1491, compté dans le repère du couple.
func _vers_elle() -> Vector3:
	var belle: Node3D = _modeles["adam_belle"]
	return (belle.position - galant.position).normalized() * DEUX_CENTIMETRES


func _se_donner_la_main() -> void:
	histoire.drapeaux["mains_jointes"] = true
	Sons.jouer_ici("planche_craque", galant.global_position, -4.0, 6.0)
	create_tween().tween_property(galant, "position", galant.position + _vers_elle(), 0.7).set_trans(Tween.TRANS_SINE)


# --- Une fois l'affaire finie -------------------------------------------------------------------------------------------

## Le soir, les sculptures ont toujours un mot à dire, et jamais deux fois le même. Vrai si c'est à elles de parler.
func bavarder(id: String) -> bool:
	if id == "maison_main" and finie():
		_lancer_le_souvenir()
		return true
	if not histoire.donnees.get("bavardages", {}).has(id) or histoire.donnees["pnj"][id].has("piece"):
		return false                   # ceux qui vivent dans une salle ne sont pas de la maison
	var a_dit: bool = histoire.faits.has("Q05.nid") if id == "narcisse" else eveillees() and (finie() or histoire.faits.has("Q05.temoins." + id))
	if a_dit and not puiser(id):
		histoire.annoncer(Repliques.tirer("bavardages/plus_rien", histoire.donnees["bavardages"]["plus_rien"]).format({"nom": histoire.donnees["pnj"][id]["nom"]}), 4.0)
	return a_dit


## Une histoire de plus, tirée de la réserve de quelqu'un. Faux quand elle est vide.
func puiser(id: String) -> bool:
	var possibles: Array = histoire.donnees["bavardages"][id].filter(func(b: Dictionary) -> bool: return histoire._condition(b.get("si", "")))
	var debuts := possibles.map(func(b: Dictionary) -> String: return String(b["lignes"][0][1]))
	var choix := Repliques.tirer("bavardages/" + id, debuts, true)
	if choix == "":
		return false
	var lignes: Array = possibles[debuts.find(choix)]["lignes"]
	var noeuds := {}
	for k in lignes.size():
		noeuds[str(k)] = {"qui": lignes[k][0], "texte": lignes[k][1], "suite": str(k + 1) if k + 1 < lignes.size() else ""}
		if lignes[k].size() > 2:
			noeuds[str(k)]["humeur"] = lignes[k][2]
	histoire._ouvrir(histoire.pnj[id], float(histoire.donnees["pnj"][id]["hauteur"]), {"debut": "0", "noeuds": noeuds})
	return true


# --- Le souvenir de la maison ---------------------------------------------------------------------------------------------

func apres_dialogue() -> void:
	if _a_montrer:
		_a_montrer = false
		_lancer_le_souvenir()


func _lancer_le_souvenir() -> void:
	_heure_du_roi = int(histoire.principal.ambiance)
	changer_l_heure(2)
	var s := Souvenir.new()
	s.name = "Cinematique"             # la ville, les menus et les touches attendent comme pendant le prologue
	s.finie.connect(_apres_le_souvenir, CONNECT_ONE_SHOT)
	histoire.principal.add_child(s)
	s.lancer(histoire.principal, joueur, histoire.interieurs)


func _apres_le_souvenir() -> void:
	changer_l_heure(maxi(_heure_du_roi, 1))
	if _etape() != "memoire":
		return
	await get_tree().process_frame
	histoire._ouvrir(histoire.pnj["maison_main"], 1.9, histoire.donnees["dialogues"]["maison_fin"])


## Un fil d'or part vers la cathédrale : la suite de l'histoire se voit de loin.
func _fil_vers_la_cathedrale() -> void:
	# De la porte, sous la main du roi, il grimpe le long du pignon, passe le faîte et s'en va par-dessus les toits.
	var droite := Vector2(MaisonAdam.VERS_PLACE.y, -MaisonAdam.VERS_PLACE.x)
	var devant := func(x: float, y: float, z: float) -> Vector3:
		return MaisonAdam.au_sol((MaisonAdam.COIN + MaisonAdam.EST) * 0.5 + droite * x + MaisonAdam.VERS_PLACE * z, y)
	var tour := TOUR + Vector3(0.0, Relief.hauteur(TOUR.x, TOUR.z), 0.0)
	var faite: Vector3 = devant.call(0.0, MaisonAdam.FAITE + 1.0, 1.0)
	var chemin := Curve3D.new()
	for p: Vector3 in [devant.call(3.38, 1.15, 0.55), devant.call(2.6, 3.6, 2.4), devant.call(-0.8, 9.0, 2.0), devant.call(1.2, 15.0, 1.7), faite,
			faite.lerp(tour, 0.35) + Vector3(0, 9, 0), faite.lerp(tour, 0.7) + Vector3(0, 7, 0), tour]:
		chemin.add_point(p)
	for i in chemin.point_count:
		var pente := (chemin.get_point_position(mini(i + 1, chemin.point_count - 1)) - chemin.get_point_position(maxi(i - 1, 0))) / 6.0
		var avant := chemin.get_point_position(i).distance_to(chemin.get_point_position(maxi(i - 1, 0)))
		var apres := chemin.get_point_position(i).distance_to(chemin.get_point_position(mini(i + 1, chemin.point_count - 1)))
		chemin.set_point_in(i, -pente.limit_length(avant * 0.35))
		chemin.set_point_out(i, pente.limit_length(apres * 0.35))
	var longueur := chemin.get_baked_length()
	var e := Fils.Echeveau.new()
	for k in 3:
		var trace := PackedVector3Array()
		for i in 161:
			# Un point tous les trente centimètres sur la façade, de plus en plus loin l'un de l'autre au-dessus de la ville.
			var t := pow(i / 160.0, 1.7)
			var large := 0.05 + 0.5 * minf(t * 2.0, 1.0) * sin(PI * minf(t + 0.02, 1.0))
			trace.append(chemin.sample_baked(longueur * t, true) + Vector3(sin(i * 0.31 + k * 2.1), cos(i * 0.27 + k * 1.3), sin(i * 0.23 + k)) * large)
		e.fil(trace, [Fils.OR, Fils.OR_PALE, Fils.OR][k], 0.05, k / 6.0)
	var mi := Fils.objet(e, 0.05)
	mi.extra_cull_margin = 4.0
	(mi.material_override as ShaderMaterial).set_shader_parameter("mince", 0.0016)
	histoire.principal.add_child(mi)
	Sons.jouer("tissage", -4.0)
	Fils.mener(mi, "tisse", 4.5)
	var tw := mi.create_tween()
	tw.tween_interval(24.0)
	tw.tween_callback(func() -> void: Fils.mener(mi, "defait", 4.0))
	tw.tween_interval(4.2)
	tw.tween_callback(mi.queue_free)
