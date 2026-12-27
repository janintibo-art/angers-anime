extends Node3D
## La quête 6, « L'orgue du dernier avertissement », dans la cathédrale : les vitraux qui chantent, la nuit où le grand orgue mêle trois
## siècles, le petit orgue de Sœur Octave (console_orgue.gd), les réclames de Clovis (reclames.gd), les trois touches de lumière, et celle
## qui brode (brodeuse.gd, scene_brodeuse.gd). Tout se déduit de l'étape en cours : une partie reprise au milieu retrouve la salle dans
## l'état où elle était. Les répliques sont dans donnees/histoire.json ; ici, seulement ce qui se crie d'un bout à l'autre de la nef.

const Sons := preload("res://scripts/sons.gd")
const Fils := preload("res://scripts/fils.gd")
const Perso := preload("res://scripts/personnage.gd")
const Casque := preload("res://scripts/casque.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Verrieres := preload("res://scripts/verrieres.gd")
const Console := preload("res://scripts/console_orgue.gd")
const Portee := preload("res://scripts/portee_orgue.gd")
const Reclames := preload("res://scripts/reclames.gd")
const Brodeuse := preload("res://scripts/brodeuse.gd")
const Scene := preload("res://scripts/scene_brodeuse.gd")
const DecorsQuetes := preload("res://scripts/decors_quetes.gd")
const QUETE := "Q06"
const SALLE := "cathedrale"
## Du plus vieux siècle au plus jeune : l'air, le vitrail qui le chante (son nom dans la fiche de la salle), sa touche, sa couleur.
const AIRS := ["enfance", "rose", "roi"]
const VERRES := {"enfance": "enfance", "rose": "rose_sud", "roi": "roi_rene"}
const TOUCHES := ["touche_etoile", "touche_fiole", "touche_couronne"]
const TEINTES := [Color("6fb2ff"), Color("ffc85a"), Color("ff6a86")]
## Où le roi se met pour écouter, dans la couleur, et de combien la caméra recule. On s'y tient dans l'allée, pas entre les chaises.
const DEVANT := {"enfance": [Vector3(10.4, 0, 18.7), 2.7], "rose": [Vector3(58.2, 0, 30.6), 3.2], "roi": [Vector3(23.6, 0, 21.25), 2.3]}
## Le soleil n'entre jamais par le mur du nord : le plus vieux vitrail éclaire le dallage tout seul.
const LUEUR_DU_NORD := Vector3(0.05, -1.0, 0.62)
## La rose du nord, elle, se pose tout entière sur les dalles du transept, à l'endroit où le roi lève la tête.
const LUEUR_DE_LA_ROSE := Vector3(0.0, -1.0, 0.85)
## Ce qui se joue la nuit.
const NOCTURNES := ["melodie_associee", "reclames", "tempete", "touches", "brodeuse_rencontree"]
## Cette nuit-là, les lampes baissent : ce sont les vitraux qui éclairent.
const PENOMBRE := Vector3(0.40, 0.36, 0.40)
const LE_CLAVIER := Vector3(55.8, 0, 4.75)
const DEVANT_ELLE := Vector3(55.8, 0, 9.2)
const TUYAU_DE_FA := Vector3(56.63, 3.72, 2.95)
## Le grand orgue, sur sa tribune, au-dessus de la porte.
const TRIBUNE := Vector3(3.0, 12.0, 20.0)
const SILENCE_DE_L_ORGUE := 24.0
const DIRES := {
	"trois": "Sœur Octave : « Les trois ! Maintenant, il me faut la nuit : c'est l'heure où l'orgue s'emmêle. »",
	"nuit": "Pixel : « J'ai remis la nuit. Mon ami commence à compter ses heures. »",
	"reclame_1": "Sœur Octave : « Fermée ! … Ah. Il y en a deux de plus. »",
	"reclame_2": "Pixel : « Elles repoussent ! J'en ai une sur l'aile ! »",
	"reclame_3": "Sœur Octave : « ASSEZ ! Le registre rouge, à gauche du clavier ! Tempête ! TIREZ ! »",
	"clovis": "Clovis Click : « Nooon ! Mon taux de conversiooon ! »",
	"tempete": "Sœur Octave : « L'effet d'orage. Au dix-neuvième siècle, les organistes s'en servaient pour réveiller le premier rang. Je n'avais jamais osé. »",
	"etoile": "Sœur Octave : « L'étoile ! Le chantre se lève. Au suivant, il attend depuis 1452. »",
	"fiole": "Sœur Octave : « Les rois entrent… et en mesure ! Ne respirez plus. Il manque le petit dernier. »",
	"faux_1": "René : « L'orgue hoquette. Trois siècles se marchent sur les pieds. »",
	"faux_2": "Sœur Octave : « Du plus vieux au plus jeune : l'étoile n'a pas attendu la couronne. »",
}
## L'affaire finie, elle a encore un mot quand on touche à son orgue : jamais deux fois le même.
const BIS := ["Sœur Octave : « Trois siècles d'accord, et personne n'a voté. »", "Sœur Octave : « Encore ? Vous avez de la chance, ils sont en forme. »",
		"Sœur Octave : « Si l'évêque descend, c'est vous. »", "Pixel : « Je préférais quand ça hurlait. Il tombait des miettes. »"]
const ORAGES := ["Sœur Octave : « Le premier rang n'est plus au premier rang. »", "Sœur Octave : « C'était pour l'acoustique, bien sûr. »",
		"Pixel : « Tu veux que je t'apprenne à voler, ou tu fais exprès ? »", "Sœur Octave : « Il y a des cantiques jusque dans la rue Saint-Aubin. »"]

var histoire: Node3D
var joueur: CharacterBody3D
var console: Console
var reclames: Reclames
var brodeuse: Brodeuse
var piece: Node3D
var _decor: Node3D                 # ce que la quête ajoute à la salle
var _touches: Array[ShaderMaterial] = []
var _fils_joues: Array[MeshInstance3D] = []
var _registre: Node3D
var _email: ShaderMaterial
var _colonnes := {}                # celui ou ce que l'étape demande -> ses fils d'or
var _eveils := {}                  # ce qu'on a demandé à chaque vitrail
var _lecteur: AudioStreamPlayer
var _chantent: Array = []          # les airs que l'on entend
var _emmele: AudioStreamPlayer3D
var _avant_l_orgue := 1.5
var _bande: Control
var _voile: CanvasLayer
var _tait := false
var _tour := 0.0
var _faux := 0
var orage := false                 # le registre rouge est tiré : on ne parle à personne
var _orage := 0.0                  # sa force, pour l'image qui bouge
var _direct: MeshInstance3D        # le rayon qui porte Clovis
var _penombre := false
var _ecoute := false               # le roi est devant un vitrail : la partition se déroule en haut de l'écran


func preparer(p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	histoire = p_histoire
	joueur = p_joueur
	console = Console.new()
	add_child(console)
	console.finie.connect(_apres_la_console)
	_voile = CanvasLayer.new()
	_voile.layer = 3
	add_child(_voile)
	_bande = Portee.new()
	_bande.anchor_left = 0.17
	_bande.anchor_right = 0.83
	_bande.offset_top = 16.0
	_bande.offset_bottom = 132.0
	_bande.modulate.a = 0.0
	_bande.visible = false
	_voile.add_child(_bande)
	_lecteur = AudioStreamPlayer.new()
	_lecteur.bus = "Musique"
	add_child(_lecteur)
	histoire.interieurs.entre.connect(func(_id: String) -> void: heure_changee())
	histoire.interieurs.sorti.connect(_en_sortant)


func dans() -> bool:
	return String(histoire.interieurs.dedans) == SALLE


func heure() -> int:
	return int(histoire.principal.ambiance)


func finie() -> bool:
	return String(histoire.quetes.get(QUETE, "")) == "finie"


## Un écran de la quête prend toute la place ; l'histoire, les menus et les jauges attendent.
func occupe() -> bool:
	return console != null and console.ouverte


func fermer() -> void:
	console.fermer(false)


func _etape() -> String:
	return String(histoire.objectif_courant(QUETE).get("id", ""))


func _fait(objectif: String, cle: String) -> bool:
	return histoire.faits.has("%s.%s.%s" % [QUETE, objectif, cle])


func _scene() -> bool:
	return histoire.principal.has_node("Cinematique")


# --- Ce que la quête ajoute à la salle -------------------------------------------------------------------------------------------

func _installer() -> void:
	piece = histoire.interieurs.pieces[SALLE]
	_decor = Node3D.new()
	_decor.name = "Orgue"
	piece.add_child(_decor)
	Verrieres.jeter_vers(piece, VERRES["enfance"], LUEUR_DU_NORD, histoire.interieurs.COUCHE)
	Verrieres.jeter_vers(piece, "rose_nord", LUEUR_DE_LA_ROSE, histoire.interieurs.COUCHE)
	for air in AIRS:
		var verre := Verrieres.trouver(piece, VERRES[air])
		if verre and histoire.pnj.has("vitrail_" + air):
			histoire.pnj["vitrail_" + air].set_meta("regard", {"place": piece.to_global(DEVANT[air][0]), "vers": piece.to_global(verre.get_meta("milieu")),
					"recul": DEVANT[air][1]})
	_poser_les_touches()
	_poser_le_registre()
	reclames = Reclames.new()
	reclames.name = "Reclames"
	_decor.add_child(reclames)
	brodeuse = Brodeuse.new()
	brodeuse.name = "Brodeuse"
	_decor.add_child(brodeuse)
	histoire.principal.acteurs.inscrire(brodeuse, "brodeuse", "La Brodeuse")
	if histoire.pnj.has("brodeuse"):
		histoire.pnj["brodeuse"].set_meta("regard", {"place": piece.to_global(DEVANT_ELLE), "vers": piece.to_global(Brodeuse.VISAGE), "recul": 2.5,
				"champ": 48.0, "haut": 0.9, "cote": 1.0, "bas": 0.24})
	_emmele = AudioStreamPlayer3D.new()
	_emmele.stream = load("res://sons/airs/orgue_emmele.ogg")
	_emmele.bus = "Musique"
	_emmele.unit_size = 34.0
	_emmele.attenuation_filter_cutoff_hz = 20500.0
	_decor.add_child(_emmele)
	_emmele.position = TRIBUNE
	if histoire.pnj.has("clovis_reclame"):
		_allumer_le_direct(histoire.pnj["clovis_reclame"])


## Trois ronds de lumière dans les logements du pupitre, inclinés comme lui (outils/blender/cathedrale_meubles.py, petit_orgue).
func _poser_les_touches() -> void:
	var penche := Basis(Vector3.RIGHT, -0.45)
	for k in 3:
		var mi := MeshInstance3D.new()
		var q := QuadMesh.new()
		q.size = Vector2(0.50, 0.50)
		mi.mesh = q
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/touche_orgue.gdshader")
		m.set_shader_parameter("signes", Console.SIGNES)
		m.set_shader_parameter("rang", float(k))
		m.set_shader_parameter("teinte", Vector3(TEINTES[k].r, TEINTES[k].g, TEINTES[k].b))
		m.set_shader_parameter("force", 0.0)
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.name = String(TOUCHES[k]).capitalize().replace(" ", "")
		_decor.add_child(mi)
		mi.transform = Transform3D(penche, Vector3(54.8 + k, 1.44, 3.10) + penche.z * 0.062)
		_touches.append(m)


## Le registre rouge : une tige, un bouton d'émail, une étiquette de porcelaine.
func _poser_le_registre() -> void:
	var penche := Basis(Vector3.RIGHT, -0.45)
	_registre = Node3D.new()
	_registre.name = "RegistreRouge"
	_decor.add_child(_registre)
	_registre.transform = Transform3D(penche, Vector3(54.42, 1.47, 3.10) + penche.z * 0.05)
	_email = ShaderMaterial.new()
	_email.shader = preload("res://shaders/email.gdshader")
	var laiton := _email.duplicate() as ShaderMaterial
	laiton.set_shader_parameter("teinte", Vector3(0.83, 0.64, 0.30))
	var ivoire := _email.duplicate() as ShaderMaterial
	ivoire.set_shader_parameter("teinte", Vector3(0.95, 0.92, 0.84))
	var piece_de := func(maille: Mesh, matiere: ShaderMaterial, ou: Vector3, base := Basis.IDENTITY) -> void:
		var mi := MeshInstance3D.new()
		mi.mesh = maille
		mi.material_override = matiere
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.transform = Transform3D(base, ou)
		_registre.add_child(mi)
	var couche := Basis(Vector3.RIGHT, PI / 2)
	var tige := CylinderMesh.new()
	tige.top_radius = 0.018
	tige.bottom_radius = 0.018
	tige.height = 0.30
	piece_de.call(tige, laiton, Vector3(0, 0, -0.09), couche)
	var bouton := SphereMesh.new()
	bouton.radius = 0.062
	bouton.height = 0.094
	piece_de.call(bouton, _email, Vector3(0, 0, 0.085), couche)
	var col := CylinderMesh.new()
	col.top_radius = 0.050
	col.bottom_radius = 0.030
	col.height = 0.036
	piece_de.call(col, laiton, Vector3(0, 0, 0.050), couche)
	var plaque := BoxMesh.new()
	plaque.size = Vector3(0.236, 0.062, 0.012)
	var fixe := Node3D.new()                  # l'étiquette reste au mur quand on tire le bouton
	_decor.add_child(fixe)
	fixe.transform = Transform3D(penche, Vector3(54.42, 1.47, 3.10) + penche.y * 0.150 + penche.z * 0.052)
	var mp := MeshInstance3D.new()
	mp.mesh = plaque
	mp.material_override = ivoire
	fixe.add_child(mp)
	var mot := Label3D.new()
	mot.text = "TEMPÊTE"
	mot.font = preload("res://polices/titres.ttf")
	mot.font_size = 48
	mot.pixel_size = 0.00088
	mot.outline_size = 0
	mot.modulate = Color(0.55, 0.08, 0.10)
	mot.double_sided = false
	mot.position.z = 0.008
	mot.visibility_range_end = 12.0
	fixe.add_child(mot)


## Clovis n'est pas là : un rayon le dessine, qui sort de l'orgue.
func _allumer_le_direct(n: Node3D) -> void:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/hologramme.gdshader")
	if n.has_meta("modele"):
		for mi: MeshInstance3D in (n.get_meta("modele") as Node3D).find_children("*", "MeshInstance3D", true, false):
			mi.material_overlay = m
	_direct = MeshInstance3D.new()
	var cone := CylinderMesh.new()
	cone.top_radius = 0.62
	cone.bottom_radius = 0.10
	cone.height = 1.35
	cone.cap_top = false
	cone.cap_bottom = false
	_direct.mesh = cone
	_direct.material_override = m
	_direct.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.add_child(_direct)
	_direct.position = Vector3(0, -0.02, 0)
	_direct.position.y = -cone.height * 0.5 + 0.35


# --- Ce qui change avec l'heure et l'étape ---------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if histoire == null or not histoire.pret:
		return
	_ecouter(delta)
	_suivre_les_colonnes()
	_trembler(delta)
	_tour -= delta
	if _tour > 0.0:
		return
	_tour = 0.4
	if not dans():
		return
	if _decor == null and histoire.pnj.has("petit_orgue"):
		_installer()
	if _decor == null or _scene():
		return
	_tenir_l_heure()
	regler()


## Le jour ou la nuit suffisent parfois à avancer ; et la nuit de l'orgue ne se laisse pas oublier quand on revient plus tard.
func _tenir_l_heure() -> void:
	if histoire.occupe() or histoire.interieurs.occupe:
		return
	var etape := _etape()
	if etape == "soleil" and heure() < 2:
		histoire.accomplir(QUETE, "soleil")
	elif etape == "nuit" and heure() == 2:
		histoire.accomplir(QUETE, "nuit")
	elif etape in NOCTURNES and heure() < 2:
		histoire.maison.changer_l_heure(2)
		histoire.annoncer(DIRES["nuit"], 5.0)
	elif etape == "reclames" and not histoire.entendus.has("clovis_reclame"):
		_inviter_clovis()


## La salle vient de reprendre la lumière de la ville.
func heure_changee() -> void:
	_penombre = false
	_tour = 0.0
	regler()


## Pendant la grande scène, il fait encore un peu plus nuit.
func tamiser(part: float) -> void:
	histoire.interieurs.regler_heure(SALLE, null, PENOMBRE * part)


func regler() -> void:
	if _decor == null or not dans():
		return
	var etape := _etape()
	var fini := finie()
	var sombre := heure() == 2 and (etape in NOCTURNES or etape == "billet")
	if sombre != _penombre:
		_penombre = sombre
		histoire.interieurs.regler_heure(SALLE, null, PENOMBRE if sombre else null)
	_voir("pixel_orgue", etape != "" or fini)
	for air in AIRS:
		_voir("vitrail_" + air, etape in ["soleil", "vitraux", "nuit"] or fini)
	_voir("petit_orgue", etape == "melodie_associee" or fini)
	_voir("registre_tempete", (etape == "tempete" or fini) and not orage)
	if etape in ["reclames", "tempete"] and reclames.combien() == 0 and not orage and histoire.entendus.has("clovis_reclame") and not histoire.dialogue.ouvert:
		reclames.ouvrir(range(3).filter(func(k: int) -> bool: return _fait("reclames", "reclame_%d" % (k + 1))))
	elif not etape in ["reclames", "tempete"] and not orage and reclames.combien() > 0:
		reclames.vider()
	for k in 3:
		_voir("reclame_%d" % (k + 1), etape == "reclames" and reclames.combien() > 0 and not _fait("reclames", "reclame_%d" % (k + 1)))
		var jouee := _fait("touches", TOUCHES[k]) or etape in ["brodeuse_rencontree", "billet"] or fini and k < _chantent.size()
		_voir(TOUCHES[k], etape == "touches" and not jouee)
		_touches[k].set_shader_parameter("force", 1.0 if etape == "touches" or jouee else (0.16 if fini else 0.0))
		_touches[k].set_shader_parameter("jouee", 1.0 if jouee else 0.0)
	_email.set_shader_parameter("appel", 1.0 if etape == "tempete" and not orage else 0.0)
	_email.set_shader_parameter("clarte", [1.0, 0.85, 0.55][heure()])
	if not orage:
		_voir("clovis_reclame", etape in ["reclames", "tempete"])
	_voir("brodeuse", etape == "brodeuse_rencontree")
	brodeuse.presence(etape == "brodeuse_rencontree")
	_allumer_les_vitraux(etape)
	_marquer(etape)


func _voir(id: String, oui: bool) -> void:
	if histoire.pnj.has(id):
		histoire.pnj[id].visible = oui


## Le jour, les trois qui chantent appellent un peu, même sous la pluie ; la nuit, ils se rallument l'un après l'autre.
func _allumer_les_vitraux(etape: String) -> void:
	var vises := {"enfance": 0.0, "rose_sud": 0.0, "roi_rene": 0.0, "rose_nord": 0.0}
	for k in 3:
		var nom: String = VERRES[AIRS[k]]
		if etape == "vitraux" and heure() < 2:
			vises[nom] = 0.26 if _fait("vitraux", "vitrail_" + AIRS[k]) else 0.52
		if _fait("touches", TOUCHES[k]) and not finie() or AIRS[k] in _chantent:
			vises[nom] = 1.0
	if etape in ["brodeuse_rencontree", "billet"] or _chantent.size() == 3:
		vises["rose_nord"] = 1.0
	for nom in vises:
		if _eveils.get(nom, -1.0) != vises[nom]:
			_eveils[nom] = vises[nom]
			Verrieres.eveiller(Verrieres.trouver(piece, nom), vises[nom], 1.6)


## Ce que l'étape demande, sous quelques fils d'or : dans une nef de quatre-vingt-dix mètres, on ne cherche pas à tâtons.
func _marquer(etape: String) -> void:
	var vises := {}
	match etape:
		"octave", "billet":
			vises["soeur_octave"] = 2.35
		"soleil", "nuit":
			vises["pixel_orgue"] = 0.75
		"vitraux":
			for air in AIRS:
				if not _fait("vitraux", "vitrail_" + air):
					vises["vitrail_" + air] = 0.0
		"melodie_associee":
			vises["petit_orgue"] = 0.0
	for id in _colonnes.keys():
		if not vises.has(id):
			(_colonnes[id] as Node).queue_free()
			_colonnes.erase(id)
	for id in vises:
		if not _colonnes.has(id) and histoire.pnj.has(id):
			var c := Fils.colonne(5.2)
			c.add_to_group("reperes")
			_decor.add_child(c)
			c.position = _decor.to_local((histoire.pnj[id] as Node3D).global_position) + Vector3(0, vises[id], 0)
			_colonnes[id] = c


func _suivre_les_colonnes() -> void:
	for id in _colonnes:
		var c := _colonnes[id] as MeshInstance3D
		var d := Vector2(c.global_position.x - joueur.global_position.x, c.global_position.z - joueur.global_position.z).length()
		var reste := smoothstep(2.4, 9.0, d)
		c.visible = Qualite.option("reperes") and reste > 0.0 and not histoire.dialogue.ouvert and not occupe() and not _scene()
		(c.material_override as ShaderMaterial).set_shader_parameter("tisse", reste)


func _en_sortant(id: String) -> void:
	if id != SALLE:
		return
	_se_taire(0.4)
	_avant_l_orgue = 1.5
	if _emmele:
		_emmele.stop()


# --- La musique ----------------------------------------------------------------------------------------------------------------------

## Les vitraux chantent : un seul, ou plusieurs siècles à la fois, à la même seconde.
func chanter(airs: Array) -> void:
	_chantent = airs.duplicate()
	if airs.size() == 1:
		_lecteur.stream = load("res://sons/airs/orgue_%s.ogg" % airs[0])
	else:
		var ensemble := AudioStreamSynchronized.new()
		ensemble.stream_count = airs.size()
		for k in airs.size():
			ensemble.set_sync_stream(k, load("res://sons/airs/orgue_%s.ogg" % airs[k]))
			ensemble.set_sync_stream_volume(k, -2.5 * (airs.size() - 1))
		_lecteur.stream = ensemble
	_lecteur.volume_db = 0.0
	_lecteur.play()
	_duree = 0.0
	for air in airs:
		_duree = maxf(_duree, (load("res://sons/airs/orgue_%s.ogg" % air) as AudioStream).get_length())
	_joue = 0.0
	if piece:
		_allumer_les_vitraux(_etape())


var _duree := 0.0
var _joue := 0.0
var _fondu: Tween


func _se_taire(duree := 1.2) -> void:
	if _chantent.is_empty():
		return
	_chantent = []
	if _fondu:
		_fondu.kill()
	_fondu = create_tween()
	_fondu.tween_property(_lecteur, "volume_db", -50.0, duree)
	_fondu.tween_callback(_lecteur.stop)


func _ecouter(delta: float) -> void:
	# L'air finit de lui-même ; ses vitraux se rendorment avec lui.
	if not _chantent.is_empty():
		_joue += delta
		Sons.doser(_lecteur, move_toward(_lecteur.volume_db, -7.0 if Sons.parle() else 0.0, delta * 26.0))
		if _joue > _duree - 0.3:
			_chantent = []
			_tour = 0.0
	# La bande suit la note, tant que le roi écoute.
	var montrer: bool = _ecoute and _chantent.size() == 1
	_bande.modulate.a = move_toward(_bande.modulate.a, 1.0 if montrer else 0.0, delta * 3.0)
	_bande.visible = _bande.modulate.a > 0.0
	if _bande.visible:
		_bande.position_ = _joue if not _chantent.is_empty() else -1.0
	_grand_orgue(delta)
	# Pas de musique de fond quand l'orgue parle.
	var taire: bool = dans() and (occupe() or not _chantent.is_empty() or _hante()) and not _scene()
	if taire != _tait:
		_tait = taire
		Sons.se_taire_en_musique(taire)


## La nuit, tant qu'on ne l'a pas accordé, le grand orgue joue tout seul : trois airs de trois siècles à la fois.
func _hante() -> bool:
	return heure() == 2 and _etape() in ["octave", "soleil", "vitraux", "nuit", "melodie_associee"]


func _grand_orgue(delta: float) -> void:
	if _emmele == null:
		return
	var parle := dans() and _hante() and not occupe() and not _scene()
	if not parle:
		if _emmele.playing:
			_emmele.volume_db = move_toward(_emmele.volume_db, -60.0, delta * 70.0)
			if _emmele.volume_db <= -59.0:
				_emmele.stop()
				_avant_l_orgue = 9.0
		return
	if _emmele.playing:
		_emmele.volume_db = move_toward(_emmele.volume_db, -11.0 if histoire.dialogue.ouvert else 0.0, delta * 24.0)
		return
	_avant_l_orgue -= delta
	if _avant_l_orgue <= 0.0:
		_avant_l_orgue = SILENCE_DE_L_ORGUE
		_emmele.volume_db = 0.0
		_emmele.play()


# --- Ce que demandent les dialogues ----------------------------------------------------------------------------------------------

## « orgue:… » dans donnees/histoire.json.
func effet(quoi: String) -> void:
	var m := quoi.split(".", true, 1)
	match m[0]:
		"ecouter":
			_bande.air = m[1]
			_ecoute = true
			chanter([m[1]])
			_tour = 0.0
		"sceaux", "sceaux_gagnes", "sceaux_perdus":
			if brodeuse:
				brodeuse.sceaux({"sceaux": 0, "sceaux_gagnes": 3, "sceaux_perdus": 5}[m[0]])
		"adieu":
			if brodeuse:
				brodeuse.adieu()
		"billet":
			_tousser()


func apres_dialogue() -> void:
	_ecoute = false
	if not dans() or _decor == null:
		return
	if _etape() == "nuit" and heure() < 2 and histoire.faits.has(QUETE + ".vitraux") and not histoire.drapeaux.has("trois_vitraux"):
		histoire.drapeaux["trois_vitraux"] = true
		histoire.annoncer(DIRES["trois"], 6.0)
	_tour = 0.0
	_tenir_l_heure()
	regler()


## Qui fait quoi quand le roi tend la main. Vrai si c'était à la quête de répondre.
func agir(id: String) -> bool:
	if _decor == null:
		return false
	if id == "petit_orgue":
		if finie():
			chanter(AIRS)
			_dire_une_fois("orgue/bis", BIS)
		else:
			_ouvrir_la_console()
	elif id == "registre_tempete":
		tirer()
	elif id in TOUCHES:
		toucher(TOUCHES.find(id))
	elif id.begins_with("reclame_"):
		_fermer_une_reclame(int(id.trim_prefix("reclame_")))
	else:
		if id.begins_with("vitrail_"):
			_se_taire(0.3)              # l'autre siècle laisse la parole
		return false
	return true


func _dire_une_fois(cle: String, liste: Array) -> void:
	histoire.annoncer(Repliques.tirer(cle, liste, true), 4.5)


## Hors de la quête, Sœur Octave a toujours une histoire de plus ; le jour où elle n'en a plus, elle remet son casque.
func bavarder(id: String) -> bool:
	if id != "soeur_octave":
		return false
	if finie() and histoire.maison.puiser(id):
		return true
	if finie() or _etape() == "" and histoire.entendus.has("octave_occupee"):
		histoire.annoncer(Repliques.tirer("orgue/occupee", OCCUPEE), 4.0)
		return true
	return false


const OCCUPEE := ["Sœur Octave lève un doigt. Elle compte les temps.", "Sœur Octave a remonté son casque. Elle n'est là pour personne, sauf pour les basses.",
		"Sœur Octave bat la mesure du bout de la basket."]


# --- La console -------------------------------------------------------------------------------------------------------------------------

func _ouvrir_la_console() -> void:
	joueur.set("bloque", true)
	joueur.velocity = Vector3.ZERO
	histoire.invite.visible = false
	histoire.bouton_parler.visible = false
	histoire._alleger(true)
	if not Casque.en_ville():
		joueur.global_position = piece.to_global(LE_CLAVIER) + Vector3(0, 0.05, 0)
		joueur.set("lacet", 0.0)
		(joueur.get("corps_visuel") as Node3D).rotation.y = 0.0
	console.ouvrir(histoire.drapeaux)


func _apres_la_console(reussie: bool) -> void:
	histoire.rendre_la_main()
	if reussie:
		Sons.jouer("jingle_quete", -4.0)
		histoire.accomplir(QUETE, "melodie_associee")
	histoire.sauvegarder()
	_tour = 0.7                # le temps de reposer les mains ; puis Clovis s'invite


# --- Clovis -------------------------------------------------------------------------------------------------------------------------------

func _inviter_clovis() -> void:
	var n: Node3D = histoire.pnj.get("clovis_reclame")
	if n == null or joueur.global_position.distance_to(n.global_position) > 14.0:
		return
	histoire.entendus["clovis_reclame"] = true
	n.visible = true
	histoire._tourner_vers(n, joueur.global_position)
	Sons.jouer("reclame_jingle", -3.0)
	var modele: Node3D = n.get_meta("modele")
	var grand := modele.scale
	modele.scale = Vector3(grand.x, 0.02, grand.z)
	modele.create_tween().tween_property(modele, "scale", grand, 0.5).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	histoire._ouvrir(n, float(histoire.donnees["pnj"]["clovis_reclame"]["hauteur"]), histoire.donnees["dialogues"]["clovis_reclame"])


func _fermer_une_reclame(k: int) -> void:
	var deja: int = histoire._compte(QUETE, histoire.objectif_courant(QUETE))
	if not histoire.accomplir(QUETE, "reclames", "reclame_%d" % k):
		return
	reclames.fermer(k - 1, deja)
	histoire.annoncer(DIRES["reclame_%d" % (deja + 1)], 5.0)
	regler()


## Le registre rouge : l'effet d'orage des orgues d'autrefois. Un courant d'air, et la nef se vide.
func tirer() -> void:
	if orage:
		return
	orage = true
	var etape := _etape()
	regler()
	Sons.jouer("bouton", -2.0)
	Sons.jouer("orgue_tempete", 0.0)
	var ferme := _registre.position
	var tw := create_tween()
	tw.tween_property(_registre, "position", ferme + _registre.basis.z * 0.10, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(5.4)
	tw.tween_property(_registre, "position", ferme, 0.6)
	reclames.souffler()
	_rugir()
	_faire_octave("surpris")
	var clovis: Node3D = histoire.pnj.get("clovis_reclame")
	if etape == "tempete" and clovis:
		await get_tree().create_timer(1.1).timeout
		if not is_inside_tree():
			return
		histoire.annoncer(DIRES["clovis"], 3.6)
		_emporter(clovis)
	await get_tree().create_timer(4.9 if etape == "tempete" else 5.6).timeout
	if not is_inside_tree():
		return
	orage = false
	if etape == "tempete":
		histoire.accomplir(QUETE, "tempete")
		histoire.annoncer(DIRES["tempete"], 8.0)
	else:
		_dire_une_fois("orgue/orage", ORAGES)
	_tour = 0.0


## Le bruit, écrit en grand comme dans un manga, qui sort des tuyaux et que le vent emporte.
func _rugir() -> void:
	var e := DecorsQuetes.ecriteau("VRRRAOUOUM !", 128, Vector3(54.9, 3.7, 5.0), Color("ffe08a"), Color(0.32, 0.05, 0.16))
	e.outline_size = 34
	e.font = preload("res://polices/titres.ttf")
	e.rotation.z = 0.12
	_decor.add_child(e)
	e.scale = Vector3.ONE * 0.2
	var tw := e.create_tween()
	tw.tween_property(e, "scale", Vector3.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(1.5)
	tw.tween_property(e, "position", e.position + Vector3(-18.0, 3.0, 2.0), 1.5).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.parallel().tween_property(e, "rotation:z", 1.1, 1.5)
	tw.tween_callback(e.queue_free)


## L'image bouge de deux centimètres, sans jamais pencher ; et pas du tout si l'on a coupé les effets.
func _trembler(delta: float) -> void:
	var avant := _orage
	_orage = move_toward(_orage, 1.0 if orage else 0.0, delta * (2.5 if orage else 0.9))
	var camera := joueur.get("camera") as Camera3D
	if camera == null or (avant <= 0.0 and _orage <= 0.0):
		return
	var f := 0.024 * _orage if Qualite.option("effets") and not Casque.en_ville() else 0.0
	var t := Time.get_ticks_msec() * 0.001
	camera.h_offset += 0.6 * f * sin(t * 47.0)           # le joueur y met son « par-dessus l'épaule » et l'y ramène
	camera.v_offset = f * (sin(t * 53.0 + 2.0) + 0.6 * sin(t * 83.0))


## Il s'en va comme il est venu : couché par le vent, puis plus rien.
func _emporter(n: Node3D) -> void:
	var ici := n.position
	var angle := n.rotation
	Perso.expression(n.get_meta("modele"), "peur")
	Perso.jouer(n.get_meta("modele"), "surpris")
	var tw := n.create_tween().set_parallel()
	tw.tween_property(n, "position", ici + Vector3(-34.0, 7.0, 2.0), 2.6).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_property(n, "rotation", angle + Vector3(0.6, 5.0, 1.3), 2.6).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_property(n, "scale", Vector3(0.7, 1.5, 0.7), 2.6)
	tw.chain().tween_callback(func() -> void:
		n.visible = false
		n.position = ici
		n.rotation = angle
		n.scale = Vector3.ONE)


func _faire_octave(geste: String) -> void:
	var n: Node3D = histoire.pnj.get("soeur_octave")
	if n and n.has_meta("modele"):
		Perso.jouer(n.get_meta("modele"), geste)


# --- Les trois touches ------------------------------------------------------------------------------------------------------------------

func toucher(k: int) -> void:
	var deja: int = histoire._compte(QUETE, histoire.objectif_courant(QUETE))
	if k != deja:
		_faux += 1
		Sons.jouer("orgue_faux", -3.0)
		histoire.annoncer(DIRES["faux_1" if _faux % 2 == 1 else "faux_2"], 5.0)
		return
	Sons.jouer("vitrail_eveil", -7.0)
	_tendre_un_fil(k)
	histoire.accomplir(QUETE, "touches", TOUCHES[k])
	if k < 2:
		chanter(AIRS.slice(0, k + 1))
		histoire.annoncer(DIRES[["etoile", "fiole"][k]], 5.0)
		regler()
	else:
		_lancer_la_scene()


## De la touche au vitrail, un fil d'or par-dessus la nef.
func _tendre_un_fil(k: int) -> void:
	var verre := Verrieres.trouver(piece, VERRES[AIRS[k]])
	if verre == null:
		return
	var depuis := Vector3(54.8 + k, 1.50, 3.22)
	var vers: Vector3 = (verre.get_meta("milieu") as Vector3) + (verre.get_meta("normale") as Vector3) * 0.3
	var haut := maxf(vers.y, 15.0) + 2.5
	var e := Fils.Echeveau.new()
	for j in 3:
		var trace := PackedVector3Array()
		for i in 97:
			var t := i / 96.0
			var u := 1.0 - t
			var p1 := Vector3(lerpf(depuis.x, vers.x, 0.10), haut * 0.75, lerpf(depuis.z, vers.z, 0.45) + 3.0)
			var p2 := Vector3(lerpf(depuis.x, vers.x, 0.80), haut, lerpf(depuis.z, vers.z, 0.75))
			var large := 0.10 * sin(PI * t)
			trace.append(depuis * u * u * u + p1 * 3.0 * u * u * t + p2 * 3.0 * u * t * t + vers * t * t * t
					+ Vector3(sin(i * 0.33 + j * 2.1), cos(i * 0.29 + j * 1.4), sin(i * 0.21 + j)) * large)
		e.fil(trace, [Fils.OR, Fils.OR_PALE, TEINTES[k]][j], 0.032, j / 6.0)
	var mi := Fils.objet(e, 0.02)
	(mi.material_override as ShaderMaterial).set_shader_parameter("mince", 0.0014)
	mi.extra_cull_margin = 2.0
	_decor.add_child(mi)
	_fils_joues.append(mi)
	Sons.jouer("tissage", -9.0)
	Fils.mener(mi, "tisse", 2.4)


func defaire_les_fils(duree := 2.6) -> void:
	for mi in _fils_joues:
		if is_instance_valid(mi):
			Fils.mener(mi, "defait", duree).tween_callback(mi.queue_free)
	_fils_joues.clear()


# --- La Brodeuse -----------------------------------------------------------------------------------------------------------------------

func _lancer_la_scene() -> void:
	_chantent = []
	_lecteur.stop()
	joueur.velocity = Vector3.ZERO
	var s := Scene.new()
	s.name = "Cinematique"             # la ville, les menus et les touches attendent comme pendant le prologue
	s.orgue = self
	s.finie.connect(_apres_la_scene, CONNECT_ONE_SHOT)
	histoire.principal.add_child(s)
	s.lancer(histoire.principal, joueur, histoire.interieurs)


func _apres_la_scene() -> void:
	_eveils.clear()
	joueur.global_position = piece.to_global(DEVANT_ELLE) + Vector3(0, 0.05, 0)
	joueur.set("lacet", 0.0)
	(joueur.get("corps_visuel") as Node3D).rotation.y = 0.0
	regler()
	await get_tree().process_frame
	if is_inside_tree() and dans():
		histoire.parler("brodeuse")


## Quelque chose dans le tuyau de fa : l'orgue tousse, et un billet s'en va vers Sœur Octave en planant.
func _tousser() -> void:
	Sons.jouer_ici("orgue_tousse", piece.to_global(TUYAU_DE_FA), 2.0, 14.0)
	var billet := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(0.36, 0.36)
	billet.mesh = q
	var dessin := Apparence.objet("ticket_vierge")
	var planche := dessin.atlas.get_size()
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_texture = dessin.atlas
	m.uv1_scale = Vector3(dessin.region.size.x / planche.x, dessin.region.size.y / planche.y, 1.0)
	m.uv1_offset = Vector3(dessin.region.position.x / planche.x, dessin.region.position.y / planche.y, 0.0)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.alpha_scissor_threshold = 0.4
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	billet.material_override = m
	_decor.add_child(billet)
	billet.position = TUYAU_DE_FA
	var octave: Node3D = histoire.pnj.get("soeur_octave")
	var vers := _decor.to_local(octave.global_position) + Vector3(0.45, 1.15, 0.45) if octave else Vector3(51.7, 1.2, 5.2)
	var tw := billet.create_tween()
	tw.tween_method(func(t: float) -> void:
		var p := TUYAU_DE_FA.lerp(vers, t)
		p.y = lerpf(TUYAU_DE_FA.y, vers.y, 1.0 - (1.0 - t) * (1.0 - t)) + 0.5 * sin(PI * minf(t * 5.0, 1.0)) + 0.10 * sin(t * 19.0) * (1.0 - t)
		p.z += 2.4 * sin(PI * t)
		billet.position = p
		billet.rotation = Vector3(0.35 * sin(t * 17.0), 1.1 * sin(t * 9.0), 0.6 * cos(t * 13.0)), 0.0, 1.0, 3.4)
	tw.tween_callback(billet.queue_free)
