extends Node3D
## Les vrais souvenirs du roi. Vingt-cinq aiguilles d'or, piquées dans la ville là où c'est arrivé, ou au plus près : le roi s'arrête,
## et il raconte. Pendant qu'il parle, la scène se brode en haut de l'image (broderie.gd) ; on peut marcher en l'écoutant. À la fin, un
## tampon dit si c'est vrai, si c'est une légende, ou si l'on en discute encore. Le livre du roi garde tout (page_quetes.gd).
##
## Les textes, les places et les sources sont dans donnees/souvenirs.json ; ce qui est vrai, dans outils/souvenirs/SOURCES.md. Un
## souvenir retrouvé est un fait de l'histoire (« souvenir.dijon ») : il se sauvegarde avec elle. Le dernier n'apparaît que lorsque
## tous les autres sont retrouvés, et la tapisserie se déroule alors en entier.

const Fils := preload("res://scripts/fils.gd")
const Tas := preload("res://scripts/maillage.gd")
const Relief := preload("res://scripts/relief.gd")
const Sons := preload("res://scripts/sons.gd")
const Phares := preload("res://scripts/phares.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Broderie := preload("res://scripts/broderie.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const DONNEES := "res://donnees/souvenirs.json"
## À cette distance de l'aiguille, le roi peut se souvenir. Quand c'est le joueur qui marche pour de bon (promenade.gd), le GPS
## n'est jamais si précis.
const PRES := 2.6
const PRES_EN_VRAI := 16.0
## D'où l'on voit l'aiguille, et d'où l'on voit ce qu'elle coud par terre.
const VUE := 78.0
const VUE_DU_ROND := 38.0
const OR := Color("e8a81f")
## Le rond de points qu'elle coud sur le pavé : son rayon, et combien de points.
const ROND := 0.62
const POINTS := 14
## De quoi lire une phrase tranquillement, sans la voix : lettres par seconde.
const LECTURE := 15.0
## Le temps de regarder l'ouvrage fini, sous son tampon.
const REGARDER := 4.6
## À ce souvenir-là, la ville commence à parler du roi qui raconte sa vie (donnees/causeries.json, « conteur »).
const CONTEUR := 5

var histoire: Node3D
var joueur: CharacterBody3D
var fiches := {}
var ordre: Array = []            # par année
var dernier := ""
var dits := {}
var bande: Broderie
var en_cours := ""               # le souvenir que le roi raconte

var _etape := ""                 # « ouvre », « raconte », « tampon »
var _nouveau := false
var _rang := 0
var _phrase := ""
var _duree := 0.0
var _ecoule := 0.0
var _coupe := false
var _plus_tard: Array = []       # ce que Pixel aura à en dire, dès que tout est calme
var _souffle := 0.0
var _aiguilles := {}             # souvenir -> son aiguille, tant que le roi n'est pas loin
var _tour := 0.0
var _temps := 0.0

static var _aiguille: ArrayMesh
static var _or: ShaderMaterial


func preparer(p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	histoire = p_histoire
	joueur = p_joueur
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))
	if not (lu is Dictionary):
		push_warning("Souvenirs : donnees/souvenirs.json illisible.")
		return
	fiches = lu["souvenirs"]
	ordre = lu["ordre"]
	dernier = lu["dernier"]
	dits = lu["dits"]


# --- Ce qui est retrouvé, ce qui reste ------------------------------------------------------------------------------

func trouve(id: String) -> bool:
	return (histoire.faits as Dictionary).has("souvenir." + id)


## Combien il en a retrouvé, sans compter le dernier, et sur combien.
func combien() -> int:
	return ordre.filter(func(id: String) -> bool: return id != dernier and trouve(id)).size()


func total() -> int:
	return ordre.size() - 1


## Le dernier se cache jusqu'à ce que tous les autres soient là.
func a_trouver() -> Array:
	var reste := ordre.filter(func(id: String) -> bool: return id != dernier and not trouve(id))
	return reste if not reste.is_empty() else ([] if trouve(dernier) else [dernier])


## Le roi ne se souvient de rien avant d'avoir compris où il est.
func ouverts() -> bool:
	return String(histoire.quetes.get("Q01", "")) == "finie"


func place(id: String) -> Vector3:
	return Relief.au_sol(Vector3(fiches[id]["place"][0], 0.0, fiches[id]["place"][1]))


## Où il attend, au milieu d'une phrase : « rue des Lices ».
func ou_dit(id: String) -> String:
	var ou := String(fiches[id]["ou"])
	return ou.left(1).to_lower() + ou.substr(1)


## Pour la pelote du guide et pour la carte.
func but(id: String) -> Dictionary:
	return {"cle": "souvenir_" + id, "nom": "Un souvenir du roi, " + ou_dit(id), "ou": place(id), "icone": "fleche", "porte": false}


## [place, souvenir] à portée du roi, ou rien.
func proche(ici: Vector3) -> Array:
	var portee: float = PRES_EN_VRAI if histoire.promenade.prive() else PRES
	for id: String in _aiguilles:
		var p: Vector3 = _aiguilles[id].position
		if absf(p.y - ici.y) < 2.5 and Vector2(p.x - ici.x, p.z - ici.z).length() < portee:
			return [p, id]
	return []


# --- Raconter ---------------------------------------------------------------------------------------------------------

func raconte() -> bool:
	return en_cours != ""


## Le roi se souvient. Trouvé une fois, le souvenir est à lui, même s'il s'interrompt.
func commencer(id: String) -> bool:
	if not fiches.has(id) or histoire.couche == null:
		return false
	if raconte():
		taire()
	_nouveau = not trouve(id)
	if _nouveau:
		histoire.faits["souvenir." + id] = true
		Sons.jouer("jingle_objet", -9.0)
		_s_envoler(id)
	en_cours = id
	_etape = "ouvre"
	_ecoule = 0.0
	_coupe = false
	if bande == null:
		bande = Broderie.new()
		histoire.couche.add_child(bande)
		histoire.couche.move_child(bande, 0)
	histoire.call("_alleger", true)
	bande.ouvrir(id, "%s  ·  %s" % [fiches[id]["titre"], fiches[id]["quand"]])
	if id == dernier:
		bande.derouler_la_frise(ordre)
	var vers := Vector2(fiches[id]["regard"][0] - joueur.global_position.x, fiches[id]["regard"][1] - joueur.global_position.z)
	if vers.length() > 0.3 and joueur.velocity.length() < 0.5:
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-vers.x, -vers.y)
	joueur.call("geste", "expliquer")
	histoire.sauvegarder()
	return true


## « La suite » : comme dans une conversation, on n'attend pas la fin d'une phrase déjà lue.
func suite() -> bool:
	match _etape:
		"ouvre":
			_dire(0)
		"raconte":
			_dire(_rang + 1)
		"tampon":
			_finir()
	return true


## Il s'interrompt : quelqu'un lui parle, une porte s'ouvre, le Guet arrive.
func taire() -> void:
	if not raconte():
		return
	var ailleurs: bool = histoire.occupe()
	if not ailleurs and histoire.bandeau.text == _phrase:
		Sons.taire()
	histoire.effacer(_phrase)
	if ailleurs:
		bande.couper()
	else:
		bande.fermer()
	_ranger()


func _dire(k: int) -> void:
	var recit: Array = fiches[en_cours]["recit"]
	if k >= recit.size():
		_tamponner()
		return
	_etape = "raconte"
	_rang = k
	_coupe = false
	_ecoule = 0.0
	_phrase = "René : « %s »" % recit[k]
	# Elle reste jusqu'à la suivante : pour tous les autres, le roi a la parole.
	histoire.annoncer(_phrase, 600.0)
	_duree = maxf(Sons.reste_a_dire() + 0.55, _phrase.length() / LECTURE + 1.2)


func _tamponner() -> void:
	_etape = "tampon"
	_ecoule = 0.0
	Sons.taire()
	histoire.effacer(_phrase)
	bande.part = 1.0
	bande.tamponner(fiches[en_cours]["verite"], "Le dernier souvenir" if en_cours == dernier else "Souvenir %d sur %d" % [combien(), total()])


func _finir() -> void:
	bande.fermer()
	if _nouveau:
		if en_cours == dernier:
			_plus_tard.append("fin")
		elif combien() == 1:
			_plus_tard.append_array(["premier", "premier_roi"])
		elif dits.has(str(combien())):
			_plus_tard.append(str(combien()))
		if combien() == CONTEUR:
			Rumeur.fait("conteur")
	_souffle = 1.2
	_ranger()


func _ranger() -> void:
	en_cours = ""
	_etape = ""
	_phrase = ""
	if not histoire.occupe():
		histoire.call("_alleger", false)


## Ce qui fait taire un roi.
func _derange() -> bool:
	return histoire.occupe() or histoire.principal.has_node("Cinematique") or String(histoire.interieurs.get("dedans")) != "" or histoire.interieurs.get("occupe") \
			or histoire.survie.malaise or histoire.survie.bagarre.a_terre or histoire.survie.guet.poursuite()


func _process(delta: float) -> void:
	if histoire == null or not histoire.pret or fiches.is_empty():
		return
	_temps += delta
	_tour -= delta
	if _tour <= 0.0:
		_tour = 0.2
		_semer()
	_coudre(delta)
	if raconte():
		_poursuivre(delta)
	elif not _plus_tard.is_empty():
		_commenter(delta)


func _poursuivre(delta: float) -> void:
	if _derange():
		taire()
		return
	_ecoule += delta
	match _etape:
		"ouvre":
			if bande.deroulee() or _ecoule > 2.5:
				_dire(0)
		"raconte":
			if histoire.bandeau.text != _phrase:
				# Une annonce l'a coupé : il attend qu'elle passe, et reprend sa phrase s'il n'en était qu'au début.
				if not _coupe:
					_coupe = true
					_ecoule = _duree if _ecoule > _duree * 0.6 else 0.0
				_ecoule -= delta
				if histoire.bandeau.modulate.a < 0.05:
					_dire(_rang + 1 if _ecoule > 0.0 else _rang)
				return
			if _ecoule >= _duree:
				_dire(_rang + 1)
				return
			_faire_avancer()
		"tampon":
			if _ecoule > REGARDER:
				_finir()


## L'ouvrage suit la voix, et se finit un peu avant elle : on le regarde entier pendant la dernière phrase.
func _faire_avancer() -> void:
	var n: int = fiches[en_cours]["recit"].size()
	var fait := (_rang + clampf(_ecoule / _duree, 0.0, 1.0)) / (n - 0.5)
	if en_cours != dernier:
		bande.part = clampf(fait, 0.0, 1.0)
		return
	# La frise entière : chaque scène s'arrête un instant au milieu, puis cède la place.
	bande.part = 1.0
	var x := clampf(fait, 0.0, 1.0) * (ordre.size() - 1)
	bande.defile = floorf(x) + smoothstep(0.30, 1.0, x - floorf(x))


## Ce que Pixel en pense : au premier, puis tous les huit. Quand la rue s'est tue.
func _commenter(delta: float) -> void:
	if histoire.occupe() or histoire.bandeau.modulate.a > 0.05 or Sons.parle() or histoire.a_bord != null or _derange() or bande.ouverte():
		_souffle = maxf(_souffle, 0.6)
		return
	_souffle -= delta
	if _souffle > 0.0:
		return
	var d: Array = dits[_plus_tard.pop_front()]
	histoire.annoncer("%s : « %s »" % d, String(d[1]).length() / LECTURE + 1.8)
	_souffle = 0.6


# --- Les aiguilles d'or ------------------------------------------------------------------------------------------------

## Seules celles du quartier existent.
func _semer() -> void:
	var ici := joueur.global_position
	var libres := a_trouver() if ouverts() and Relief.dehors(ici) else []
	for id: String in _aiguilles.keys():
		if not id in libres or (_aiguilles[id] as Node3D).position.distance_to(ici) > VUE + 12.0:
			_aiguilles[id].queue_free()
			_aiguilles.erase(id)
	for id: String in libres:
		if not _aiguilles.has(id) and place(id).distance_to(ici) < VUE:
			_planter(id)


func _planter(id: String) -> void:
	var n := Node3D.new()
	add_child(n)
	n.position = _poser(place(id))
	_aiguilles[id] = n
	# Les points qu'elle a déjà cousus, sur le pavé.
	var rond := Fils.Echeveau.new()
	for k in POINTS:
		var trace := PackedVector3Array()
		for i in 5:
			var a := TAU * (k + 0.62 * i / 4.0) / POINTS
			trace.append(_poser(n.position + Vector3(cos(a), 0.0, sin(a)) * ROND) - n.position + Vector3(0.0, 0.035 + 0.02 * sin(PI * i / 4.0), 0.0))
		rond.fil(trace, [Fils.OR, Fils.ROUGE, Fils.OR, Fils.BLEU][k % 4], 0.055, float(k) / POINTS)
	var points := Fils.objet(rond, 0.0)
	points.name = "Rond"
	(points.material_override as ShaderMaterial).set_shader_parameter("perle", 0.0)
	points.visibility_range_end = VUE_DU_ROND
	n.add_child(points)
	# L'aiguille, et son fil qui la suit en tournant.
	var tour := Node3D.new()
	tour.name = "Tour"
	n.add_child(tour)
	tour.rotation.y = hash(id) % 628 * 0.01
	var fer := MeshInstance3D.new()
	fer.name = "Fer"
	fer.mesh = _forger()
	fer.material_override = _matiere()
	fer.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	tour.add_child(fer)
	fer.position = Vector3(0.34, 1.30, 0.0)
	fer.rotation.x = -0.48
	Phares.luire(fer, OR, 1.7, 0.85)
	var chas := fer.position + fer.basis * Vector3(0.0, 0.40, 0.0)
	var brin := Fils.Echeveau.new()
	var trace := PackedVector3Array()
	var depart := atan2(chas.z, chas.x)
	for i in 61:
		var t := i / 60.0
		var a := depart + TAU * 1.35 * t
		var r := lerpf(Vector2(chas.x, chas.z).length(), ROND, smoothstep(0.0, 1.0, t))
		trace.append(Vector3(cos(a) * r, lerpf(chas.y, 0.05, pow(t, 0.85)) + 0.05 * sin(t * 17.0) * (1.0 - t), sin(a) * r))
	brin.fil(trace, Fils.ROUGE, 0.036, 0.0)
	var fil := Fils.objet(brin, 0.022)
	fil.name = "Fil"
	(fil.material_override as ShaderMaterial).set_shader_parameter("mince", 0.0040)
	(fil.material_override as ShaderMaterial).set_shader_parameter("perle", 0.75)
	tour.add_child(fil)


## Sur ce qu'il y a pour de bon sous ce point : le pavé, une marche, une cour.
func _poser(p: Vector3) -> Vector3:
	var t := joueur.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3(0, 1.6, 0), p - Vector3(0, 1.6, 0), 1))
	return t["position"] if not t.is_empty() and (t["normal"] as Vector3).y > 0.5 and t["collider"] is StaticBody3D else p


## Une aiguille de tapissière, longue comme le bras : la pointe, le corps, le chas.
static func _forger() -> ArrayMesh:
	if _aiguille:
		return _aiguille
	var t := Tas.new()
	# Une opacité de 0,60 : cette couleur-là brille dans le noir (toon.gdshaderinc).
	var or_ := Color(Tas.couleur(0xF0BE3C), 0.6)
	var clair := Color(Tas.couleur(0xFBE08A), 0.6)
	var y := -0.46
	for s in [[0.10, 0.013], [0.16, 0.024], [0.24, 0.033], [0.24, 0.038]]:
		t.barre(Vector3(0.0, y, 0.0), Vector3(0.0, y + s[0], 0.0), s[1], or_ if s[1] < 0.033 else clair, 8)
		y += s[0]
	var avant := Vector3.INF
	for k in 13:
		var a := TAU * k / 12.0
		var p := Vector3(sin(a) * 0.046, 0.370 - cos(a) * 0.100, 0.0)
		if avant != Vector3.INF:
			t.barre(avant, p, 0.019, or_, 6)
		avant = p
	_aiguille = t.maillage(true)
	return _aiguille


## De l'or, cerné d'encre comme tout ce qui se remarque dans cette ville.
static func _matiere() -> ShaderMaterial:
	if _or == null:
		_or = ShaderMaterial.new()
		_or.shader = preload("res://shaders/toon_objet.gdshader")
		_or.set_shader_parameter("couleurs_de_blender", true)
		var encre := ShaderMaterial.new()
		encre.shader = preload("res://shaders/contour.gdshader")
		encre.set_shader_parameter("epaisseur", 0.0011)
		encre.set_shader_parameter("epaisseur_min", 0.007)
		_or.next_pass = encre
	return _or


func _coudre(delta: float) -> void:
	var bouge := Qualite.option("effets")
	var ici := joueur.global_position
	for id: String in _aiguilles:
		var n: Node3D = _aiguilles[id]
		var tour := n.get_node("Tour") as Node3D
		var loin := n.position.distance_to(ici)
		# De loin, elle grandit : à cinquante mètres, une vraie aiguille ne serait qu'un trait.
		var taille := clampf(loin / 13.0, 1.0, 2.7) * smoothstep(VUE, VUE - 10.0, loin)
		tour.visible = taille > 0.02
		tour.scale = Vector3.ONE * maxf(taille, 0.02)
		if bouge:
			tour.rotation.y += delta * 0.55
			# Un point, une petite pause, un point.
			tour.position.y = 0.07 * absf(sin(_temps * 1.3 + tour.get_instance_id() % 7))


## Elle a trouvé à qui parler : elle s'en va dans la tapisserie, et son fil se défait derrière elle.
func _s_envoler(id: String) -> void:
	if not _aiguilles.has(id):
		return
	var n: Node3D = _aiguilles[id]
	_aiguilles.erase(id)
	var tour := n.get_node("Tour") as Node3D
	Fils.mener(tour.get_node("Fil"), "defait", 0.8)
	Fils.mener(n.get_node("Rond"), "defait", 1.6)
	var fer := tour.get_node("Fer") as Node3D
	var tw := n.create_tween()
	tw.tween_property(fer, "position", fer.position + Vector3(-0.34, 2.1, 0.0), 0.9).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	if Qualite.option("effets"):
		tw.parallel().tween_property(tour, "rotation:y", tour.rotation.y + 5.0, 0.9).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.parallel().tween_property(fer, "scale", Vector3.ONE * 0.05, 0.35).set_delay(0.6)
	tw.tween_callback(fer.hide)
	tw.tween_interval(0.9)
	tw.tween_callback(n.queue_free)
