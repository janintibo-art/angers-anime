extends Node3D
## La quête 8, « La traversée des pigeons syndiqués » : le pont de Verdun occupé. La barricade, la tribune, les trois délégués, la table
## (table_syndicat.gd), l'estrade (roucoulade.gd), le tribunal au pied de la statue, la haie d'honneur (nuee.gd) et l'éclaireuse.
## Tout se déduit de l'étape en cours. Pendant la grève, les voitures font le tour par les autres ponts ; l'affaire finie, elles reviennent
## quand le roi a le dos tourné, et le pont garde ce qu'il a choisi : les écuelles ou le parapet, la nappe ou les moineaux, le banc.
## Les répliques des scènes sont dans donnees/histoire.json.

const Sons := preload("res://scripts/sons.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Relief := preload("res://scripts/relief.gd")
const Modeles := preload("res://scripts/modeles.gd")
const Equipement := preload("res://scripts/equipement.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Reseau := preload("res://scripts/reseau.gd")
const Casque := preload("res://scripts/casque.gd")
const Nuee := preload("res://scripts/nuee.gd")
const Table := preload("res://scripts/table_syndicat.gd")
const Roucoulade := preload("res://scripts/roucoulade.gd")
const QUETE := "Q08"
## L'axe du pont, de la rive du centre vers la Doutre. Un point du pont : tant de mètres le long, tant de mètres à droite.
const ORIGINE := Vector2(-133.97, -257.68)
const LE_LONG := Vector2(-0.71837, -0.69566)
const A_DROITE := Vector2(0.69566, -0.71837)
const MILIEU := 64.0
## Les morceaux de rue du pont (donnees/reseau.json, numérotés à partir de 1).
const RUES := [480, 481, 482, 483]
const BARRIERE := Vector2(20.0, 111.0)
## Ce qui est posé là : le modèle, sa place, vers où il regarde (0 vers le centre, 1 la chaussée depuis la droite, 2 vers la Doutre,
## 3 la chaussée depuis la gauche), sa boîte solide (rien : on passe au travers), et s'il part avec la grève.
const DECOR := [
	["greve_barrage_0", Vector2(26.0, -4.6), 0, Vector3(2.4, 0.8, 0.6), true], ["greve_barrage_2", Vector2(26.5, -2.35), 0, Vector3(2.2, 0.45, 0.6), true],
	["greve_barrage_1", Vector2(26.0, 3.2), 0, Vector3(2.5, 0.65, 0.6), true], ["greve_barrage_0", Vector2(104.0, 4.6), 2, Vector3(2.4, 0.8, 0.6), true],
	["greve_barrage_2", Vector2(103.5, 2.35), 2, Vector3(2.2, 0.45, 0.6), true], ["greve_barrage_1", Vector2(104.0, -3.1), 2, Vector3(2.5, 0.65, 0.6), true],
	["greve_tribune", Vector2(34.6, 6.1), 1, Vector3(1.4, 0.6, 0.62), false], ["greve_table", Vector2(65.0, 6.3), 1, Vector3(1.1, 0.75, 1.1), true],
	["greve_pupitre", Vector2(65.0, -4.5), 3, Vector3(0.9, 0.63, 0.6), false], ["greve_barre", Vector2(65.0, -2.5), 3, Vector3(1.3, 0.66, 0.12), true],
	["mobilier_banc", Vector2(82.4, 6.9), 1, Vector3(1.7, 0.5, 0.5), false], ["greve_micro", Vector2(94.0, -6.3), 3, Vector3(1.4, 0.17, 1.4), false],
]
const PANCARTES := [
	[Vector2(24.8, -5.2), 0, "PONT\nOCCUPÉ"], [Vector2(24.8, 4.9), 0, "KLAXONNEZ :\nON ROUCOULE"], [Vector2(31.4, -5.0), 0, "DU PAIN\nPOUR TOUS !"], [Vector2(36.6, 4.9), 0, "MIE\nSOLIDAIRES"],
	[Vector2(43.0, -4.9), 0, "PIGEONS,\nPAS DINDONS"], [Vector2(47.6, 4.9), 0, "ZÉRO\nMIETTE !"], [Vector2(56.0, -5.0), 0, "NI CHAT\nNI MAÎTRE"], [Vector2(58.0, 4.9), 0, "RETRAITE\nÀ 3 ANS"],
	[Vector2(73.0, -4.8), 0, "LES STATUES\nSONT À NOUS"], [Vector2(79.6, 4.9), 0, "UN BANC,\nPAS UN RANG"], [Vector2(88.0, -4.7), 0, "MOINS\nDE VENT"],
	[Vector2(90.0, 5.0), 0, "CROÛTE\nQUE COÛTE"], [Vector2(105.8, -4.6), 2, "PONT\nOCCUPÉ"], [Vector2(105.8, 5.2), 2, "FAITES LE TOUR,\nC'EST JOLI"],
]
## Les draps tendus en travers du pont.
const DRAPS := [[Vector2(28.2, 0.0), 0, "ROU UNIS, JAMAIS VAINCUS !"], [Vector2(101.6, 0.0), 2, "SYNDICAT DES PIGEONS AFFAMÉS"]]
## Qui est où, à quelle hauteur, et vers où il regarde.
const GENS := {
	"pixel_pont": [Vector2(10.8, 3.9), 0.0, 0], "jabot": [Vector2(34.6, 6.0), 0.62, 1], "ventre_creux": [Vector2(34.4, -6.3), 0.0, 3], "plumeau": [Vector2(50.0, 4.3), 0.0, 1],
	"table_greve": [Vector2(65.0, 4.9), 0.0, 1], "goutte_d_or": [Vector2(81.95, 6.9), 0.48, 1], "roucoulante": [Vector2(94.0, -6.35), 0.18, 3], "hulotte": [Vector2(65.0, -4.55), 0.70, 3],
	"ricane": [Vector2(62.7, -3.9), 0.0, 3], "rafale": [Vector2(108.2, 6.4), 0.0, 1], "bout_du_pont": [Vector2(112.0, 0.0), 0.0, 0],
}
const FIN_DU_PONT := 111.0
const FOULE := [34, 58, 90, 120]
const RESTENT := [8, 12, 18, 24]
const LOIN := 330.0
const DESSINES := 70.0
const CRIS := ["DU PAIN !", "ZÉRO MIETTE !", "UN BANC !", "ROU LIBRE !", "ROU ! ROU ! ROU !", "TOUS EN MIE !", "ON VOLERA PLUS !", "CROÛTONS AU BOUT !", "MÊME LES MOINEAUX !",
		"QUI A PRIS MA PANCARTE ?", "J'AI PAS ENTENDU LE DÉBUT !", "ILS NOUS PIGEONNENT !", "PLUS DE GRAINS !", "ON EST PERCHÉS !"]
const DIRES := {
	"table": "Dame Plumeau : « Asseyez-vous, et ne touchez pas à la miche : elle préside. »",
	"accord_table": "Ventre-Creux : « Il a écouté. Un grand. Avec une épée. Il a écouté. »",
	"accord_concours": "La Roucoulante : « Il chante faux avec une sincérité… Signez-lui son papier, camarades ! »",
	"accord_juge": "Maître Ricane : « Jugé ! Sans appel ! Enfin… on peut m'appeler. »",
	"perdu_concours": "La Roucoulante : « Repos, trésor. La voix, ça se respecte. »",
	"haie": "Président Jabot : « Camarades ! Pour le roi ! À trois ! … Deux ! … Envolez-vous ! »",
	"bravo": "La Roucoulante : « Encore ! Encore ! On vous entend jusqu'à Mûrs-Érigné ! »",
}
const PLUS_RIEN := ["{nom} roucoule tout bas. Pour l'instant, c'est tout.", "{nom} compte les bateaux. Il ne faut pas déranger.", "{nom} vous salue d'un petit coup de tête.",
		"{nom} a déjà tout dit. Il faut laisser venir la suite."]
## Ce que Rafale rapporte : l'objet, et ce qu'elle en dit.
const COLIS := [["quignon", "Rafale : « Un quignon. Les camarades n'y ont pas touché. Enfin, presque. »"], ["pissenlit", "Rafale : « Un pissenlit. Il a poussé tout seul, sur un toit. Comme moi. »"],
	["livre", "Rafale : « Un livre. Il manque la fin. J'ai demandé aux camarades : le coupable, c'est le chat. »"], ["canette", "Rafale : « Une canette. Ça se rapporte, il paraît. Alors je vous la rapporte. »"],
	["pomme", "Rafale : « Une pomme. Elle était tombée. Avec un peu d'aide. »"], ["de20", "Rafale : « Un caillou à vingt faces. Il porte chance une fois sur vingt. »"],
	["grattage", "Rafale : « Un ticket à gratter. Nous, on n'a pas les ongles pour. »"], ["figurine", "Rafale : « Un petit bonhomme sans tête. On a cherché la tête. On cherche encore. »"],
	["clementine", "Rafale : « Une clémentine, livrée par trois camarades. Ça pèse, ces choses-là. »"]]
const ENTRE_DEUX_COLIS := 600.0
const RIEN_ENCORE := ["Rafale : « Pas encore de courrier. Les camarades sont en tournée. »", "Rafale : « Patience, Majesté. La ville perd des choses, mais pas à la demande. »"]
const SAC_PLEIN := "Rafale : « Votre sac déborde. Je garde le colis. Je ne promets pas de ne pas goûter. »"

var histoire: Node3D
var joueur: CharacterBody3D
var table: Table
var roucoulade: Roucoulade
var nuee: Nuee
var ferme := false                  # les voitures ne passent plus
var _lieu: Node3D                   # tout ce qui est posé sur le pont
var _de_greve: Node3D               # ce qui part avec la grève
var _pain: Node3D                   # ce que l'accord a laissé
var _moineaux: Array[Node3D] = []
var _plumes: CPUParticles3D
var _air: AudioStreamPlayer
var _tour := 0.0
var _cri := 6.0
var _t := 0.0
var _accord_pose := ""
var _voulue := ""                   # le jeu qui s'ouvre quand le dialogue se ferme
var _tait := false
var _colis := 0.0
var _haie := false


func preparer(p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	histoire = p_histoire
	joueur = p_joueur
	table = Table.new()
	add_child(table)
	table.finie.connect(_apres_la_table)
	roucoulade = Roucoulade.new()
	add_child(roucoulade)
	roucoulade.finie.connect(_apres_le_concours)
	roucoulade.bravo.connect(_acclamer)
	_air = AudioStreamPlayer.new()
	_air.bus = "Musique"
	add_child(_air)


## Un point du pont, au sol.
static func sur_le_pont(p: Vector2, haut := 0.0) -> Vector3:
	var q := ORIGINE + LE_LONG * p.x + A_DROITE * p.y
	return Relief.au_sol(Vector3(q.x, 0, q.y), haut)


## Où l'on est, compté sur le pont.
static func compte_sur_le_pont(p: Vector3) -> Vector2:
	var d := Vector2(p.x, p.z) - ORIGINE
	return Vector2(d.dot(LE_LONG), d.dot(A_DROITE))


## La direction d'un regard (voir DECOR).
static func _face(k: int) -> Vector2:
	return [-LE_LONG, -A_DROITE, LE_LONG, A_DROITE][k]


## Où se tient chacun ; avant que l'histoire pose ses personnages.
func placer() -> void:
	for id: String in GENS:
		var g: Array = GENS[id]
		histoire.lieux[id] = sur_le_pont(g[0], g[1])
		var f := _face(g[2])
		histoire.orientations[id] = atan2(-f.x, -f.y)


func finie() -> bool:
	return String(histoire.quetes.get(QUETE, "")) == "finie"


func ouverte() -> bool:
	return histoire.quetes.has(QUETE)


func en_greve() -> bool:
	return ouverte() and _etape() in ["pont", "president", "besoins", "accord_syndicat", "signer"]


func occupe() -> bool:
	return table != null and (table.ouverte or roucoulade.ouverte)


func fermer() -> void:
	table.fermer(false)
	roucoulade.fermer(false)


func _etape() -> String:
	return String(histoire.objectif_courant(QUETE).get("id", ""))


func _loin() -> float:
	var m := ORIGINE + LE_LONG * MILIEU
	return Vector2(joueur.global_position.x - m.x, joueur.global_position.z - m.y).length()


func _voir(id: String, oui: bool) -> void:
	if histoire.pnj.has(id):
		histoire.pnj[id].visible = oui


# --- Ce qui est posé sur le pont -----------------------------------------------------------------------------------------------------------

func _installer() -> void:
	_lieu = Node3D.new()
	_lieu.name = "PontOccupe"
	histoire.principal.ville.add_child(_lieu)
	_de_greve = Node3D.new()
	_lieu.add_child(_de_greve)
	for d: Array in DECOR:
		var n := _objet(d[0], _de_greve if d[4] else _lieu, d[1], d[2])
		if d[3] != Vector3.ZERO:
			_solide(n, d[3])
	for p: Array in PANCARTES:
		var k := absi(hash(p[2])) % 2
		var n := _objet("greve_pancarte_%d" % k, _de_greve, p[0], p[1])
		var e := Label3D.new()
		e.text = p[2]
		e.font = preload("res://polices/titres.ttf")
		e.font_size = 64
		e.line_spacing = -20.0
		var large := 0.0
		for l: String in String(p[2]).split("\n"):
			large = maxf(large, e.font.get_string_size(l, HORIZONTAL_ALIGNMENT_LEFT, -1, 64).x)
		e.pixel_size = minf(0.70 / maxf(large, 1.0), 0.0026)
		e.modulate = [Color(0.45, 0.08, 0.06), Color(0.14, 0.12, 0.30), Color(0.10, 0.28, 0.14)][absi(hash(p[2] + "x")) % 3]
		e.outline_size = 0
		e.double_sided = false
		e.position = Vector3(0.01, 0.96, 0.032)
		e.rotation.z = 0.05 if k == 1 else -0.04
		e.visibility_range_end = 45.0
		n.add_child(e)
	for d: Array in DRAPS:
		_ecrire_le_drap(_objet("greve_banderole", _de_greve, d[0], d[1]), d[2])
	var banc := Label3D.new()
	banc.name = "Ecriteau"
	banc.font = preload("res://polices/titres.ttf")
	banc.font_size = 48
	banc.pixel_size = 0.0016
	banc.outline_size = 0
	banc.modulate = Color(0.98, 0.94, 0.80)
	banc.double_sided = false
	banc.position = sur_le_pont(Vector2(82.4, 6.9), 0.75) + Vector3(-A_DROITE.x, 0, -A_DROITE.y) * -0.245
	banc.rotation.y = atan2(-A_DROITE.x, -A_DROITE.y)
	banc.visibility_range_end = 30.0
	_lieu.add_child(banc)
	# De loin, un délégué tient dans quelques points : on ne le dessine plus.
	for id: String in GENS:
		if histoire.pnj.has(id):
			for g: GeometryInstance3D in histoire.pnj[id].find_children("*", "GeometryInstance3D", true, false):
				g.visibility_range_end = minf(g.visibility_range_end, DESSINES) if g.visibility_range_end > 0.0 else DESSINES
	nuee = Nuee.new()
	nuee.roi = joueur
	_lieu.add_child(nuee)
	nuee.global_position = sur_le_pont(Vector2(MILIEU, 0))
	_plumes = _des_plumes()
	_lieu.add_child(_plumes)


## Le slogan du drap, lettre par lettre : il suit le creux du tissu (voir banderole() dans outils/blender/syndicat.py).
func _ecrire_le_drap(n: Node3D, texte: String) -> void:
	var police: Font = preload("res://polices/titres.ttf")
	var total := police.get_string_size(texte, HORIZONTAL_ALIGNMENT_LEFT, -1, 96).x
	var pas := minf(9.6 / total, 0.0066)
	var avant := 0.0
	for k in texte.length():
		var large := police.get_string_size(texte.substr(0, k + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 96).x
		var x := ((avant + large) * 0.5 - total * 0.5) * pas
		avant = large
		if texte[k] == " ":
			continue
		var l := Label3D.new()
		l.text = texte[k]
		l.font = police
		l.font_size = 96
		l.pixel_size = pas
		l.outline_size = 0
		l.modulate = Color(0.45, 0.08, 0.06)
		l.double_sided = false
		l.position = Vector3(x, 4.45 - 0.30 * (1.0 - (x / 5.3) * (x / 5.3)), 0.085)
		l.rotation.z = 2.0 * 0.30 * x / (5.3 * 5.3)
		l.visibility_range_end = 110.0
		n.add_child(l)


func _objet(nom: String, parent: Node3D, ou: Vector2, regarde: int, haut := 0.0) -> Node3D:
	var n := Node3D.new()
	var mi := MeshInstance3D.new()
	mi.mesh = Modeles.maillage(nom)
	mi.material_override = _matiere()
	mi.visibility_range_end = 170.0
	n.add_child(mi)
	parent.add_child(n)
	n.global_position = sur_le_pont(ou, haut)
	var f := _face(regarde)
	n.rotation.y = atan2(f.x, f.y)
	return n


static var _peinture: ShaderMaterial

static func _matiere() -> ShaderMaterial:
	if _peinture == null:
		_peinture = Equipement.matiere()
	return _peinture


func _solide(n: Node3D, taille: Vector3) -> void:
	var corps := StaticBody3D.new()
	var forme := CollisionShape3D.new()
	var boite := BoxShape3D.new()
	boite.size = taille
	forme.shape = boite
	forme.position.y = taille.y * 0.5
	corps.add_child(forme)
	n.add_child(corps)


func _des_plumes() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	var carre := QuadMesh.new()
	carre.size = Vector2(0.035, 0.11)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.vertex_color_use_as_albedo = true
	p.mesh = carre
	p.material_override = m
	p.amount = 46
	p.lifetime = 4.5
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(6, 0.5, 6)
	p.gravity = Vector3(0, -0.75, 0)
	p.initial_velocity_max = 0.7
	p.initial_velocity_min = 0.2
	p.spread = 180.0
	p.angular_velocity_max = 160.0
	p.angular_velocity_min = -160.0
	p.angle_max = 360.0
	p.damping_max = 0.4
	p.damping_min = 0.2
	p.color = Color(1.0, 0.99, 0.95)
	p.emitting = false
	return p


## Où les pigeons se posent : partout sauf dans le couloir du milieu, dans les meubles et sur les pieds des gens.
static func perchoirs(greve: bool) -> Array:
	var res := []
	var a := 29.0 if greve else 38.0
	while a < 102.0:
		var b := -5.0
		while b <= 5.0:
			var p := Vector2(a + 0.27 * sin(b * 5.3 + a), b + 0.24 * cos(a * 3.1 + b))
			var bon := absf(p.y) > 1.35 if greve else absf(p.y) > 4.15
			for d: Array in DECOR:
				if bon and (greve or not d[4]) and p.distance_to(d[1]) < 1.25:
					bon = false
			for g: Array in GENS.values():
				if bon and p.distance_to(g[0]) < 0.8:
					bon = false
			if bon:
				res.append(sur_le_pont(p) - sur_le_pont(Vector2(MILIEU, 0)))
			b += 0.72
		a += 0.78
	return res


# --- Qui est là, à chaque étape --------------------------------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if histoire == null or not histoire.pret:
		return
	_t += delta
	_colis -= delta
	_musique(delta)
	_crier(delta)
	for k in _moineaux.size():
		var m := _moineaux[k]
		if is_instance_valid(m) and _tour > 0.0:
			m.position.y = float(m.get_meta("sol")) + 0.07 * absf(sin(_t * 5.0 + k * 1.7)) * (1.0 if fposmod(_t * 0.4 + k * 0.37, 1.0) < 0.35 else 0.0)
	_tour -= delta
	if _tour > 0.0:
		return
	_tour = 0.4
	regler()


func regler() -> void:
	var la := ouverte()
	if la and _lieu == null and histoire.principal.ville != null:
		_installer()
	if _lieu == null:
		for id: String in GENS:
			_voir(id, false)
		return
	var etape := _etape()
	var greve := la and not finie()
	var pres: bool = _loin() < LOIN
	_lieu.visible = la and pres
	_voir("pixel_pont", greve)
	_voir("table_greve", etape == "accord_syndicat")
	_voir("bout_du_pont", etape == "traverser")
	for id in ["jabot", "ventre_creux", "plumeau", "goutte_d_or", "roucoulante", "hulotte", "ricane", "rafale"]:
		_voir(id, la)
	# La route : fermée pendant toute l'affaire, rouverte quand le roi est loin du pont.
	if greve and not ferme:
		_fermer_la_route(true)
	elif la and not greve and ferme and _loin() > 130.0:
		_fermer_la_route(false)
	if ferme:
		_detourner()
	_de_greve.visible = ferme
	_de_greve.process_mode = Node.PROCESS_MODE_INHERIT if ferme else Node.PROCESS_MODE_DISABLED
	_vider_les_solides(not ferme)
	var voulus: int = (FOULE if ferme else RESTENT)[clampi(Qualite.actuel(), 0, 3)]
	if pres and nuee.pigeons.size() != voulus and not _haie:
		nuee.peupler(perchoirs(ferme), voulus)
	_montrer_l_accord()
	_choisir_la_cible()
	if etape == "traverser" and not _scene():
		if not _haie:
			_commencer_la_haie()
		var ou := compte_sur_le_pont(joueur.global_position)
		if ou.x > FIN_DU_PONT and absf(ou.y) < 14.0 and not histoire.occupe():
			histoire.accomplir(QUETE, "traverser")
	elif _haie:
		_finir_la_haie()


func _scene() -> bool:
	return histoire.principal.has_node("Cinematique")


func _vider_les_solides(oui: bool) -> void:
	for f: CollisionShape3D in _de_greve.find_children("*", "CollisionShape3D", true, false):
		if f.disabled != oui:
			f.set_deferred("disabled", oui)


## Une fois sa voie choisie auprès du président, la carte ne montre plus que celle-là.
func _choisir_la_cible() -> void:
	for o: Dictionary in histoire._quete(QUETE).get("objectifs", []):
		if o["id"] == "accord_syndicat":
			var toutes := ["table_greve", "roucoulante", "hulotte"]
			var choisie := toutes.filter(func(v: String) -> bool: return histoire.drapeaux.has("voie_" + v))
			o["cibles"] = choisie if not choisie.is_empty() else toutes


# --- La rue ------------------------------------------------------------------------------------------------------------------------------------

func _fermer_la_route(oui: bool) -> void:
	ferme = oui
	var vie: Node3D = histoire.principal.get_node_or_null("Vie")
	if vie:
		vie.fermer_un_pont(RUES if oui else [], sur_le_pont(Vector2(MILIEU, 0)), 75.0)
	else:
		Reseau.fermer(RUES if oui else [])


## Les passants arrivent à la barricade, lisent les pancartes, et font demi-tour.
func _detourner() -> void:
	var vie: Node3D = histoire.principal.get_node_or_null("Vie")
	if vie == null:
		return
	for m in vie.mobiles:
		if m.sorte != "passant" or m.immobile:
			continue
		var ou := compte_sur_le_pont(m.noeud.global_position)
		if ou.x < BARRIERE.x or ou.x > BARRIERE.y or absf(ou.y) > 9.5:
			continue
		if ou.x > BARRIERE.x + 4.0 and ou.x < BARRIERE.y - 4.0:
			if m.habitant == "" and not vie._visible(m.noeud.global_position):
				vie._deplacer(m)
			continue
		var va: float = compte_sur_le_pont(m.noeud.global_position + (m.chemin.a(m.d)[1] as Vector3) * m.sens).x - ou.x
		if (ou.x < MILIEU) == (va > 0.0):
			m.sens = -m.sens


# --- L'accord ------------------------------------------------------------------------------------------------------------------------------------

func _conclure(pain: int, miettes: int, banc: int, dire: String) -> void:
	_noter_l_accord(pain, miettes, banc)
	Sons.jouer("jingle_quete", -4.0)
	histoire.accomplir(QUETE, "accord_syndicat")
	histoire.annoncer(DIRES[dire], 6.0)
	_acclamer()
	_tour = 0.0


func _noter_l_accord(pain: int, miettes: int, banc: int) -> void:
	for quoi: Array in [["accord_pain_", pain], ["accord_miettes_", miettes], ["accord_banc_", banc]]:
		for k in 3:
			histoire.drapeaux.erase(quoi[0] + str(k))
		histoire.drapeaux[quoi[0] + str(quoi[1])] = true
	histoire.sauvegarder()


func _accord(quoi: String) -> int:
	for k in 3:
		if histoire.drapeaux.has("accord_%s_%d" % [quoi, k]):
			return k
	return -1


## Ce que l'accord change au pont : cela reste pour toujours, ou jusqu'à la prochaine négociation.
func _montrer_l_accord() -> void:
	var signe := "%d%d%d" % [_accord("pain"), _accord("miettes"), _accord("banc")]
	if signe == _accord_pose:
		return
	_accord_pose = signe
	_moineaux.clear()
	if is_instance_valid(_pain):
		_pain.queue_free()
	_pain = Node3D.new()
	_lieu.add_child(_pain)
	var banc := _lieu.get_node("Ecriteau") as Label3D
	banc.text = {-1: "", 1: "UNE MOITIÉ CHACUN", 2: "PIGEONS LE MATIN, TOUS L'APRÈS-MIDI"}.get(_accord("banc"), "")
	banc.pixel_size = 0.0016 if _accord("banc") == 1 else 0.00115
	if _accord("pain") == 1:
		if _accord("miettes") == 1:
			_objet("greve_nappe", _pain, Vector2(34.4, -7.45), 3)
		for k in 5:
			_objet("greve_ecuelle", _pain, Vector2(33.76 + 0.32 * k, -7.45 + 0.06 * (k % 2)), 3, 0.015)
	elif _accord("pain") == 2:
		for k in 9:
			_objet("greve_miettes", _pain, Vector2(39.5 + 1.62 * k, 5.05), 1)
	if _accord("miettes") == 2:
		for k in 5:
			var ou := Vector2(47.6 + 1.05 * k, 4.9) if _accord("pain") == 2 else Vector2(35.5 + 0.55 * (k % 2), -7.6 + 0.42 * k)
			var m := _objet("syndicat_moineau", _pain, ou, k % 4)
			m.rotation.y += k * 1.1
			m.set_meta("sol", m.position.y)
			_moineaux.append(m)


# --- La haie d'honneur ------------------------------------------------------------------------------------------------------------------------------

func _commencer_la_haie() -> void:
	_haie = true
	if nuee.pigeons.is_empty():
		nuee.peupler(perchoirs(true), FOULE[clampi(Qualite.actuel(), 0, 3)])
	var centre := nuee.global_position
	var arches := []
	for k in 27:
		var a := 30.0 + 3.0 * k
		arches.append([sur_le_pont(Vector2(a, -5.6), 1.05) - centre, sur_le_pont(Vector2(a + 1.4 * sin(k * 2.3), 5.6), 1.05) - centre])
	nuee.arches = arches
	histoire.annoncer(DIRES["haie"], 5.0)
	_air.stream = load("res://sons/airs/syndicat_haie.ogg")
	_air.volume_db = 0.0
	_air.play()
	Sons.jouer("envol", -2.0)


func _finir_la_haie() -> void:
	_haie = false
	nuee.se_reposer()
	_plumes.emitting = false


## Les pigeons s'agitent, roucoulent, et quelques plumes tombent.
func _acclamer() -> void:
	for k in 3:
		Sons.jouer("pigeon_%d" % k, -6.0, randf_range(0.9, 1.15))
	if nuee and is_instance_valid(nuee):
		for p in nuee.pigeons:
			p.saut = 1.0
			p.prochain = randf_range(0.2, 0.9)


## La foule crie ses slogans, jamais deux fois de suite le même, et seulement quand le roi peut l'entendre.
func _crier(delta: float) -> void:
	if _lieu == null or nuee == null or nuee.pigeons.is_empty() or not _lieu.visible or not en_greve() or histoire.occupe() or histoire.interieurs.dedans != "":
		return
	_cri -= delta
	var ou := compte_sur_le_pont(joueur.global_position)
	if _cri > 0.0 or ou.x < -12.0 or ou.x > 125.0 or absf(ou.y) > 25.0:
		return
	_cri = randf_range(7.0, 13.0)
	var proches := nuee.pigeons.filter(func(p: Nuee.Pigeon) -> bool: return p.vol < 0.0 and nuee.to_global(p.ici).distance_to(joueur.global_position) < 26.0)
	if proches.is_empty():
		return
	var p: Nuee.Pigeon = proches.pick_random()
	var l := Label3D.new()
	l.text = Repliques.tirer("piquet/cris", CRIS)
	l.font = preload("res://polices/titres.ttf")
	l.font_size = 48
	l.outline_size = 14
	l.pixel_size = 0.0042
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.modulate = Color(1.0, 0.93, 0.62)
	l.outline_modulate = Color(0.30, 0.08, 0.10)
	_lieu.add_child(l)
	l.global_position = nuee.to_global(p.ici) + Vector3(0, 1.0, 0)
	p.saut = 1.0
	Sons.jouer_ici("pigeon_%d" % (randi() % 3), l.global_position, -5.0, 9.0)
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", l.position.y + 0.9, 2.2).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.5).set_delay(1.8)
	tw.parallel().tween_property(l, "outline_modulate:a", 0.0, 0.5).set_delay(1.8)
	tw.tween_callback(l.queue_free)


# --- Ce que font les gens et les choses ----------------------------------------------------------------------------------------------------------------

## Vrai si c'était à la quête de répondre.
func agir(id: String) -> bool:
	if id == "table_greve":
		_ouvrir_la_table()
		return true
	return false


## L'affaire finie, chacun puise dans ses histoires ; et l'éclaireuse a parfois un colis.
func bavarder(id: String) -> bool:
	if not GENS.has(id) or not finie() or id in ["pixel_pont", "table_greve", "bout_du_pont"]:
		return false
	if id == "rafale" and _colis <= 0.0 and histoire.entendus.has("rafale_apres"):
		return _donner_le_colis()
	var scene := {"goutte_d_or": "goutte_apres", "hulotte": "hulotte_dort"}.get(id, id + "_apres") as String
	if id == "roucoulante":
		if histoire.entendus.has("roucoulante_bis") and randi() % 2 == 0 and histoire.maison.puiser(id):
			return true
		histoire.entendus.erase("roucoulante_bis")       # la revanche se propose autant de fois qu'on veut
		histoire._ouvrir(histoire.pnj[id], 1.0, histoire.donnees["dialogues"]["roucoulante_bis"])
		histoire.entendus["roucoulante_bis"] = true
		return true
	if not histoire.entendus.has(scene):
		return false
	if not histoire.maison.puiser(id):
		histoire.annoncer(String(Repliques.tirer("piquet/plus_rien", PLUS_RIEN)).format({"nom": histoire.donnees["pnj"][id]["nom"]}), 4.0)
	return true


func _donner_le_colis() -> bool:
	var dires := COLIS.map(func(c: Array) -> String: return c[1])
	var dit := Repliques.tirer("piquet/colis", dires)
	var objet: String = COLIS[dires.find(dit)][0]
	if not histoire.survie.ajouter(objet):
		histoire.annoncer(SAC_PLEIN, 5.0)
		return true
	_colis = ENTRE_DEUX_COLIS
	Sons.jouer("jingle_objet", -5.0)
	histoire.annoncer(dit, 6.0)
	histoire.sauvegarder()
	return true


## « piquet:… » dans donnees/histoire.json.
func effet(quoi: String) -> void:
	var m := quoi.split(".", true, 1)
	match m[0]:
		"voie":
			for v in ["table_greve", "roucoulante", "hulotte"]:
				histoire.drapeaux.erase("voie_" + v)
			histoire.drapeaux["voie_" + m[1]] = true
		"concours":
			_voulue = "concours"
		"juge":
			_voulue = "juge"


func apres_dialogue() -> void:
	_tour = 0.0
	var quoi := _voulue
	_voulue = ""
	if quoi == "concours":
		_ouvrir_le_concours.call_deferred()
	elif quoi == "juge" and _etape() == "accord_syndicat":
		Sons.jouer("maillet", -2.0)
		_conclure(1, 2, 1, "accord_juge")


func _prendre_la_main() -> void:
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	histoire.invite.visible = false
	histoire.bouton_parler.visible = false
	histoire._alleger(true)


func _ouvrir_la_table() -> void:
	if _etape() != "accord_syndicat":
		return
	_prendre_la_main()
	histoire._cadrer(histoire.pnj["table_greve"], 1.0)
	table.ouvrir()
	Sons.dire_annonce(DIRES["table"])


func _apres_la_table(reussie: bool) -> void:
	histoire.rendre_la_main()
	if reussie and _etape() == "accord_syndicat":
		_conclure(table.choix[0], table.choix[1], table.choix[2], "accord_table")


func _ouvrir_le_concours() -> void:
	_prendre_la_main()
	histoire._cadrer(histoire.pnj["roucoulante"], 1.0)
	roucoulade.ouvrir(finie())


func _apres_le_concours(reussie: bool) -> void:
	histoire.rendre_la_main()
	if not reussie:
		histoire.annoncer(DIRES["perdu_concours"], 4.0)
	elif _etape() == "accord_syndicat":
		_conclure(2, 2, 2, "accord_concours")
	else:
		histoire.annoncer(DIRES["bravo"], 5.0)


func _musique(delta: float) -> void:
	if _haie and _plumes:
		_plumes.global_position = joueur.global_position + Vector3(0, 4.6, 0)
		_plumes.emitting = Qualite.option("effets") and compte_sur_le_pont(joueur.global_position).x > 26.0
	if _air.playing:
		var vise := 0.0 if _haie and _loin() < 130.0 else -60.0
		if vise == 0.0 and (Sons.parle() or histoire.dialogue.ouvert):
			vise = -8.0
		Sons.doser(_air, move_toward(_air.volume_db, vise, delta * 22.0))
		if _air.volume_db <= -59.0:
			_air.stop()
	var taire: bool = (_air.playing or roucoulade.ouverte) and not _scene()
	if taire != _tait:
		_tait = taire
		Sons.se_taire_en_musique(taire)
