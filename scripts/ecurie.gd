extends Node3D
## La section équestre de la « Caserne du Génie Incompris » (inventée), au rond-point de la Baumette : un manège de sable
## entre ses lices, six chevaux qui s'y promènent, un planton qui dort. Le roi peut en voler un : il saute en selle
## (joueur.gd), va au pas, au trot, au galop, saute les lices, met pied à terre où il veut. Le cheval reste où on le
## laisse, voyage dans la sauvegarde, et redevient un cheval du Génie si on le ramène au manège.
## La caserne réagit sans faire de mal à personne : le planton siffle, court soixante-dix mètres, puis remplit un
## formulaire. Le guet ne sort pas du centre : il reçoit le rapport, et attend le roi là-bas.
## Les chevaux viennent de cheval.gd (un modèle, six robes), les décors de coins.gd (outils/blender/manege.py), et tout
## ce qui se règle de donnees/chevaux.json.

const Cheval := preload("res://scripts/cheval.gd")
const Perso := preload("res://scripts/personnage.gd")
const Coins := preload("res://scripts/coins.gd")
const Tas := preload("res://scripts/maillage.gd")
const Relief := preload("res://scripts/relief.gd")
const Sons := preload("res://scripts/sons.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Casque := preload("res://scripts/casque.gd")
const Chronique := preload("res://scripts/chronique.gd")
const TITRE := preload("res://interface/Almendra-Bold.ttf")
const DONNEES := "res://donnees/chevaux.json"
## Les lices : un poteau tous les deux mètres et demi au plus, deux planches, et le sable cinq centimètres au-dessus du sol.
const ENTRE_POTEAUX := 2.5
const HAUT_LICE := 1.20
const SUR_LE_SOL := 0.05
const BLANC := 0xF4F1E8
const BLEU := 0x2F4E8A
const SABLE := 0xE4CB95
## Un cheval qui flâne ne frôle ni la lice ni ses voisins ; et il s'arrête quand le roi vient à lui.
const MARGE := 1.6
const ENTRE_EUX := 2.7
const POLI := 2.8
## Le planton : endormi, réveillé en sursaut, à la poursuite, à bout de souffle, ramenant un cheval, rentrant à sa chaise,
## et enfin celui qui ne se lève même plus.
enum { DORT, SURSAUTE, POURSUIT, SOUFFLE, RAMENE, RENTRE, BLASE }
const VOIX_PORTE := 260.0

## Un cheval de la caserne. Sa place et son cap sont ceux de son modèle.
class Bete:
	var id := ""
	var nom := ""
	var fiche := {}
	var modele: Node3D
	var corps: StaticBody3D
	var forme: CollisionShape3D
	var taille := 1.0
	var chez_lui := true           # au manège
	var vole := false              # le roi l'a pris : le remonter n'est plus un vol
	var sorti := false             # il a quitté le manège sous le roi : le délit est compté
	var but := Vector2.INF         # où il va, quand il flâne
	var pause := 0.0               # ce qu'il lui reste à brouter ou à rêver avant de repartir
	var mene := false              # le planton le ramène
	var entre := false             # il repasse le portail
	var sabots := {}               # où en était sa foulée (Cheval.sabots_poses)
	var pose := Vector3.INF        # où son corps solide a été mis

var histoire: Node3D
var joueur: CharacterBody3D
var donnees := {}
var textes := {}
var pret := false
var betes: Array[Bete] = []
## Le manège : son contour (x, z), son milieu, et ses lices bout par bout, sans le portail ni la façade de l'écurie.
var manege := PackedVector2Array()
var centre := Vector2.ZERO
var lices: Array = []
## Combien de chevaux le roi a volés, et ce qu'il sait déjà (le portrait de chacun, le lieu) : cela voyage dans la sauvegarde.
var vols := 0
var connus := {}
## Le planton : son nœud, son modèle, où il en est.
var planton: Node3D
var planton_etat := DORT

var _monte: Bete = null
var _proche: Bete = null
var _portail := Vector2.ZERO
var _le_long := Vector2.RIGHT
var _vers_dehors := Vector2.UP
var _demi_portail := 2.3
var _genes: Array = []           # [milieu (x, z), rayon] : ce que les chevaux contournent
var _rateliers: Array = []       # où l'on mange : (x, z)
var _coins_dehors: Array = []    # par où le planton fait le tour du manège
var _murs: Array = []            # ce qu'il ne traverse pas : les lices et l'écurie
var _a_remonter := ""            # la partie reprise l'avait laissé en selle
var _cap_repris := 0.0
var _dernier_bon := Vector3.INF  # où le cheval monté avait les sabots au sol, dehors
var _en_l_air := false
var _temps := 0.0
var _a_dire: Array = []          # [dans combien de secondes, clé de la phrase]
var _apres_le_poste := ""        # ce que le roi apprend en sortant du poste
var _depuis_selle := 0.0
var _montes := 0
var _prochain_bruit := 12.0
var _matiere: ShaderMaterial
# Le planton.
var _garde: Node3D               # son modèle
var _chaise := Vector3.ZERO
var _face_chaise := 0.0
var _garde_t := 0.0
var _garde_bete: Bete = null
var _garde_prise := 0.0
var _garde_dit := false
var _garde_trajet := 0.0
var _zzz: Label3D
var _alea := RandomNumberGenerator.new()


func preparer(p_histoire: Node3D) -> void:
	histoire = p_histoire
	joueur = histoire.joueur
	var lu: Variant = JSON.parse_string(FileAccess.get_file_as_string(DONNEES))
	if not (lu is Dictionary) or not Cheval.existe():
		push_warning("Écurie : donnees/chevaux.json ou modeles/cheval.glb manque.")
		return
	donnees = lu
	textes = donnees["dits"]
	_alea.seed = 1409
	_tracer()
	_sabler()
	_poser_les_lices()
	_meubler()
	_peupler()
	_poster()
	pret = true


# --- Ce que l'histoire lui demande ---------------------------------------------------------------------------------------

func en_selle() -> bool:
	return _monte != null


## Ce que ferait la touche E : « voler Pioche », « monter sur Pioche », « descendre de Pioche » ; vide s'il n'y a rien.
func action() -> String:
	if _monte != null:
		return "descendre de " + _monte.nom
	if _proche != null:
		return ("monter sur " if _proche.vole else "voler ") + _proche.nom
	return ""


func agir() -> bool:
	if _monte != null:
		return _descendre()
	if _proche != null:
		return _monter(_proche)
	return false


## Les premières fois, la ligne du bas rappelle ce que le cheval sait faire. Au doigt, les boutons le disent déjà.
func aide() -> String:
	if _monte == null or _montes > 3 or _depuis_selle > 25.0 or Tactile.actif():
		return ""
	return "     " + Casque.dire(String(donnees["consignes"]["clavier"]))


## Pour la carte du livre : la caserne, une fois qu'on l'a vue, et chaque cheval que le roi a laissé quelque part.
## Chacun : son nom, où il est, ce qu'on en dit en une ligne, et ce qu'on en sait de plus.
func sur_la_carte() -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	if not pret:
		return l
	if connus.has("_lieu") or vols > 0:
		var la := betes.filter(func(b: Bete) -> bool: return b.chez_lui).size()
		var details := ["Chevaux au manège : %d sur %d." % [la, betes.size()]]
		if vols > 0:
			details.append("Chevaux que vous y avez pris : %d." % vols)
		details.append("Le planton dort. La barrière est en panne depuis 1987.")
		l.append({"nom": String(donnees["lieu"]["nom"]), "ou": Relief.au_sol(Vector3(centre.x, 0.0, centre.y)), "caserne": true,
			"dit": "Section équestre. Chevaux de fonction.", "details": details})
	for b in betes:
		if not b.chez_lui and b != _monte and not b.mene and not b.entre:
			# Pioche, Truelle, Brouette et Bétonnière sont des juments : la carte s'accorde.
			var elle := bool(b.fiche.get("elle", false))
			l.append({"nom": b.nom, "ou": b.modele.global_position, "caserne": false, "dit": "Vous attend là où vous l'avez laissé" + ("e" if elle else ""),
				"details": [String(b.fiche["portrait"]), ("Ramenée au manège, elle" if elle else "Ramené au manège, il") + " redevient un cheval du Génie, et la caserne vous en sait gré."]})
	return l


func etat() -> Dictionary:
	var dehors := {}
	for b in betes:
		if not b.chez_lui:
			var p := joueur.global_position if b == _monte else b.modele.global_position
			var cap := float(joueur.get("_cap")) if b == _monte else b.modele.rotation.y
			dehors[b.id] = [snappedf(p.x, 0.01), snappedf(p.y, 0.01), snappedf(p.z, 0.01), snappedf(cap, 0.01), 1 if b.sorti else 0]
	return {"vols": vols, "connus": connus.keys(), "dehors": dehors, "monte": _monte.id if _monte != null else "", "montes": _montes}


func charger(s: Dictionary) -> void:
	if not pret:
		return
	if _monte != null:
		var b := _monte
		joueur.demonter(true, true)
		_reprendre_le_modele(b)
	_monte = null
	_proche = null
	_a_dire.clear()
	_apres_le_poste = ""
	_a_remonter = ""
	vols = maxi(int(s.get("vols", 0)), 0)
	_montes = maxi(int(s.get("montes", 0)), 0)
	connus = {}
	for c in s.get("connus", []) if s.get("connus") is Array else []:
		connus[String(c)] = true
	var dehors: Dictionary = s.get("dehors", {}) if s.get("dehors") is Dictionary else {}
	for b in betes:
		b.mene = false
		b.entre = false
		b.but = Vector2.INF
		b.pause = _alea.randf_range(1.0, 9.0)
		var d: Variant = dehors.get(b.id)
		if d is Array and (d as Array).size() >= 4 and (d as Array).slice(0, 4).all(func(x: Variant) -> bool: return x is float or x is int):
			b.chez_lui = false
			b.vole = true
			b.sorti = (d as Array).size() < 5 or int(d[4]) == 1
			b.modele.global_position = Vector3(d[0], d[1], d[2])
			b.modele.rotation.y = float(d[3])
		else:
			b.chez_lui = true
			b.vole = false
			b.sorti = false
			var p: Array = b.fiche["place"]
			b.modele.global_position = Relief.au_sol(Vector3(p[0], 0.0, p[1]))
			b.modele.rotation.y = float(p[2])
		Cheval.tenir(b.modele, "repos", 1.0, 0.0)
		_suivre_le_corps(b)
	# En selle au moment de la sauvegarde : il y sera de nouveau, si ce cheval-là est bien dehors.
	var monte := String(s.get("monte", ""))
	for b in betes:
		if b.id == monte and not b.chez_lui:
			_a_remonter = monte
			_cap_repris = b.modele.rotation.y
	_rasseoir_le_planton()


## Le guet arrête le roi : s'il est en selle, il en descend d'abord.
func pied_a_terre() -> void:
	if _monte != null:
		var b := _monte
		joueur.demonter(true)
		_poser(b)


## Le guet l'emmène : les chevaux volés qui traînent autour de lui rentrent à la caserne, et il l'apprendra en sortant.
func saisir() -> void:
	pied_a_terre()
	var rendus := PackedStringArray()
	for b in betes:
		if not b.chez_lui and b.modele.global_position.distance_to(joueur.global_position) < 60.0:
			_renvoyer(b)
			rendus.append(b.nom)
	if not rendus.is_empty():
		_apres_le_poste = _mot("saisi", {"nom": " et ".join(rendus)})


func dans_le_manege(p: Vector3) -> bool:
	return Geometry2D.is_point_in_polygon(Vector2(p.x, p.z), manege)


# --- Le lieu -----------------------------------------------------------------------------------------------------------

## Le contour, le portail, et les lices bout par bout.
func _tracer() -> void:
	var lieu: Dictionary = donnees["lieu"]
	for p in lieu["manege"]:
		manege.append(Vector2(p[0], p[1]))
		centre += Vector2(p[0], p[1]) / float((lieu["manege"] as Array).size())
	var po: Dictionary = lieu["portail"]
	var cote := int(po["cote"])
	var a := manege[cote]
	var b := manege[(cote + 1) % manege.size()]
	_portail = a.lerp(b, float(po["ou"]))
	_le_long = (b - a).normalized()
	_vers_dehors = Vector2(_le_long.y, -_le_long.x)
	if (centre - _portail).dot(_vers_dehors) > 0.0:
		_vers_dehors = -_vers_dehors
	_demi_portail = float(po["large"]) * 0.5
	var e: Dictionary = lieu["ecurie"]
	var milieu := Vector2(e["x"], e["z"])
	var demi := float(e["long"]) * 0.5
	for i in manege.size():
		var p := manege[i]
		var q := manege[(i + 1) % manege.size()]
		var u := (q - p).normalized()
		var long := p.distance_to(q)
		# Les trous de ce côté-là : le portail, et la façade de l'écurie, qui fait le mur à elle seule.
		var trous := []
		if i == cote:
			trous.append([(_portail - p).dot(u) - _demi_portail, (_portail - p).dot(u) + _demi_portail])
		var ecart := absf((milieu - p).dot(Vector2(u.y, -u.x)))
		if ecart < float(e["profond"]) and (milieu - p).dot(u) > 0.0 and (milieu - p).dot(u) < long:
			trous.append([(milieu - p).dot(u) - demi, (milieu - p).dot(u) + demi])
			# L'écurie, pour le planton : trois murs de plus à contourner.
			var dehors := Vector2(u.y, -u.x) * (-1.0 if (centre - p).dot(Vector2(u.y, -u.x)) > 0.0 else 1.0)
			var c0 := p + u * ((milieu - p).dot(u) - demi)
			var c1 := p + u * ((milieu - p).dot(u) + demi)
			var fond := dehors * (float(e["profond"]) + 0.4)
			_murs.append([c0, c0 + fond])
			_murs.append([c0 + fond, c1 + fond])
			_murs.append([c1 + fond, c1])
			_murs.append([c0, c1])
			_coins_dehors.append(c0 + fond + (dehors - u) * 1.3)
			_coins_dehors.append(c1 + fond + (dehors + u) * 1.3)
		trous.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
		var depuis := 0.0
		for t in trous:
			if float(t[0]) - depuis > 0.3:
				lices.append([p + u * depuis, p + u * float(t[0])])
			depuis = float(t[1])
		if long - depuis > 0.3:
			lices.append([p + u * depuis, q])
		# Un coin du manège, vu de dehors : par là passe qui en fait le tour.
		_coins_dehors.append(p + (p - centre).normalized() * 1.9)
	for l in lices:
		_murs.append(l)


## Le sable : drapé sur le sol, triangle par triangle, il ne passe jamais dessous.
func _sabler() -> void:
	var zone := Rect2(manege[0], Vector2.ZERO)
	for p in manege:
		zone = zone.expand(p)
	var t := Tas.new()
	var col := Tas.couleur(SABLE)
	var fonce := Tas.couleur(SABLE).darkened(0.07)
	var contour := manege if not Geometry2D.is_polygon_clockwise(manege) else _a_l_envers(manege)
	# La piste, le long des lices, est d'un ton plus sombre : c'est là que les sabots tournent.
	var dedans := Geometry2D.offset_polygon(contour, -2.6)
	var piste: PackedVector2Array = dedans[0] if not dedans.is_empty() else contour
	for maille in Relief.mailles(zone):
		var m := maille if not Geometry2D.is_polygon_clockwise(maille) else _a_l_envers(maille)
		for morceau in Geometry2D.intersect_polygons(m, contour):
			for interieur in Geometry2D.intersect_polygons(morceau, piste):
				_etaler(t, interieur, col)
			for bord in Geometry2D.clip_polygons(morceau, piste):
				_etaler(t, bord, fonce)
	if t.vide():
		return
	var mi := MeshInstance3D.new()
	mi.name = "Sable"
	mi.mesh = t.maillage(false)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/toon_objet.gdshader")
	mat.set_shader_parameter("couleurs_de_blender", true)
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 900.0
	add_child(mi)


func _a_l_envers(p: PackedVector2Array) -> PackedVector2Array:
	var q := p.duplicate()
	q.reverse()
	return q


## Un morceau de sol plat : en éventail s'il est bombé de partout, sinon découpé comme il faut.
func _etaler(t: Tas, contour: PackedVector2Array, col: Color) -> void:
	if contour.size() < 3:
		return
	var tri := Geometry2D.triangulate_polygon(contour)
	for k in range(0, tri.size() - 2, 3):
		var p: Array[Vector3] = []
		for i in 3:
			var c := contour[tri[k + i]]
			p.append(Vector3(c.x, Relief.hauteur(c.x, c.y) + SUR_LE_SOL, c.y))
		if (p[1] - p[0]).cross(p[2] - p[0]).length() > 0.0004:
			t.triangle(p[0], p[1], p[2], Vector3.UP, col, Vector3.UP, Vector3.UP, Vector3.UP)


## Les lices : des poteaux blancs coiffés de bleu, deux planches, et de quoi arrêter un roi à pied. À cheval, on les saute.
func _poser_les_lices() -> void:
	var t := Tas.new()
	var blanc := Tas.couleur(BLANC)
	var bleu := Tas.couleur(BLEU)
	var corps := StaticBody3D.new()
	corps.name = "Lices"
	corps.collision_layer = 1
	add_child(corps)
	for l in lices:
		var a: Vector2 = l[0]
		var b: Vector2 = l[1]
		var n := maxi(int(ceil(a.distance_to(b) / ENTRE_POTEAUX)), 1)
		var angle := atan2(b.x - a.x, b.y - a.y)
		var avant := Vector3.ZERO
		for k in n + 1:
			var p := a.lerp(b, float(k) / n)
			var pied := Vector3(p.x, Relief.hauteur(p.x, p.y), p.y)
			t.boite(pied + Vector3(0, HAUT_LICE * 0.5 - 0.1, 0), Vector3(0.13, HAUT_LICE + 0.2, 0.13), blanc, angle)
			t.boite(pied + Vector3(0, HAUT_LICE + 0.035, 0), Vector3(0.17, 0.07, 0.17), bleu, angle)
			if k > 0:
				for haut in [HAUT_LICE - 0.14, HAUT_LICE - 0.62]:
					_planche(t, avant + Vector3(0, haut, 0), pied + Vector3(0, haut, 0), 0.15, 0.045, blanc)
				# Solide du sol au haut de la planche : une boîte par travée, à la pente du terrain.
				var milieu := (avant + pied) * 0.5
				var forme := BoxShape3D.new()
				forme.size = Vector3(0.14, HAUT_LICE + 0.5, Vector2(avant.x - pied.x, avant.z - pied.z).length())
				var proprietaire := corps.create_shape_owner(corps)
				corps.shape_owner_set_transform(proprietaire, Transform3D(Basis(Vector3.UP, angle), milieu + Vector3(0, HAUT_LICE * 0.5 - 0.25, 0)))
				corps.shape_owner_add_shape(proprietaire, forme)
			avant = pied
	# Les deux poteaux du portail, plus hauts, avec leur boule jaune.
	for sens in [-1.0, 1.0]:
		var p: Vector2 = _portail + _le_long * _demi_portail * sens
		var pied := Vector3(p.x, Relief.hauteur(p.x, p.y), p.y)
		t.boite(pied + Vector3(0, 0.95, 0), Vector3(0.22, 1.9, 0.22), blanc, atan2(_le_long.x, _le_long.y))
		t.boule(pied + Vector3(0, 2.0, 0), Vector3(0.15, 0.15, 0.15), Tas.couleur(0xE9C46A), 8, 5)
	var mi := MeshInstance3D.new()
	mi.name = "LicesVues"
	mi.mesh = t.maillage(true)
	mi.material_override = _peinture()
	mi.visibility_range_end = 420.0
	add_child(mi)


## Une planche entre deux points : `haut` de haut, `epais` d'épaisseur.
func _planche(t: Tas, a: Vector3, b: Vector3, haut: float, epais: float, col: Color) -> void:
	var axe := (b - a).normalized()
	var cote := axe.cross(Vector3.UP).normalized() * epais * 0.5
	var h := Vector3.UP * haut * 0.5
	var faces := [[cote, h], [-cote, h], [h, cote], [-h, cote]]
	for f in faces:
		var n: Vector3 = (f[0] as Vector3).normalized()
		var e: Vector3 = f[1]
		var c0: Vector3 = f[0]
		t.triangle(a + c0 - e, a + c0 + e, b + c0 + e, n, col, n, n, n)
		t.triangle(a + c0 - e, b + c0 + e, b + c0 - e, n, col, n, n, n)


func _peinture() -> ShaderMaterial:
	if _matiere == null:
		_matiere = ShaderMaterial.new()
		_matiere.shader = preload("res://shaders/toon_objet.gdshader")
		_matiere.set_shader_parameter("couleurs_de_blender", true)
		var encre := ShaderMaterial.new()
		encre.shader = preload("res://shaders/contour.gdshader")
		encre.set_shader_parameter("epaisseur_min", 0.008)
		_matiere.next_pass = encre
	return _matiere


## Pose un décor sur le sol : `ou` (x, z), `angle` comme pour un habitant. `pente` : il se couche sur la pente, mesurée
## sur ce rayon.
func _mettre(nom: String, ou: Vector2, angle: float, enfonce := 0.02, pente := 0.0) -> Node3D:
	var n := Coins.objet(nom)
	add_child(n)
	n.position = Vector3(ou.x, Relief.hauteur(ou.x, ou.y) - enfonce, ou.y)
	if pente > 0.0:
		n.basis = Relief.assiette(Basis(Vector3.UP, angle), ou.x, ou.y, pente)
	else:
		n.rotation.y = angle
	return n


func _ecrire(sur: Node3D, texte: String, taille: int, ou: Vector3, couleur: Color, bord: Color, police: Font = null, portee := 60.0, tourne := 0.0) -> Label3D:
	var e := Label3D.new()
	e.text = texte
	e.font_size = taille
	e.outline_size = 8 if taille >= 30 else 3
	e.pixel_size = 0.005
	e.modulate = couleur
	e.outline_modulate = bord
	e.position = ou
	e.rotation.y = tourne
	e.double_sided = false
	e.visibility_range_end = portee
	if police:
		e.font = police
	sur.add_child(e)
	return e


## L'écurie, le panneau, la barrière en panne, la guérite, les obstacles, l'abreuvoir, le foin et la réserve stratégique.
func _meubler() -> void:
	var lieu: Dictionary = donnees["lieu"]
	var mots: Dictionary = donnees["ecriteaux"]
	var encre := Color(0.13, 0.20, 0.38)
	var papier := Color(1.0, 0.95, 0.78)
	var e: Dictionary = lieu["ecurie"]
	var ecurie := _mettre("ecurie", Vector2(e["x"], e["z"]), float(e["angle"]), 0.0, 10.0)
	var boxes: Array = donnees["chevaux"]
	for k in boxes.size():
		_ecrire(ecurie, String(boxes[k]["nom"]).to_upper(), 30, Vector3(-10.0 + 4.0 * k, 2.52, 2.66), papier, encre, TITRE, 45.0)
	var pa: Dictionary = lieu["panneau"]
	var panneau := _mettre("panneau_caserne", Vector2(pa["x"], pa["z"]), float(pa["angle"]))
	_ecrire(panneau, String(mots["panneau"][0]), 60, Vector3(0, 2.92, 0.07), papier, encre, TITRE, 140.0)
	_ecrire(panneau, String(mots["panneau"][1]), 44, Vector3(0, 2.50, 0.07), papier, encre, TITRE, 90.0)
	_ecrire(panneau, String(mots["panneau"][2]), 22, Vector3(0, 2.14, 0.07), papier, encre, null, 30.0)
	# La barrière : son coffre tient le poteau nord du portail, son bras est resté en l'air.
	var face := atan2(_vers_dehors.x, _vers_dehors.y)
	var bp := _portail + _le_long * (_demi_portail + 0.55) + _vers_dehors * 0.15
	var barriere := _mettre("barriere_panne", bp, face)
	_ecrire(barriere, String(mots["barriere"]), 15, Vector3(0, 1.42, 0.215), Color(0.12, 0.12, 0.14), Color(1.0, 0.86, 0.30), null, 16.0)
	# La guérite et la chaise du planton, côté rue.
	var pl: Dictionary = lieu["planton"]
	var assise := _portail + _le_long * float(pl["le_long"]) + _vers_dehors * float(pl["dehors"])
	var guerite := _mettre("guerite", assise + _le_long * 1.55 + _vers_dehors * 0.1, face)
	_ecrire(guerite, String(mots["guerite"][0]), 26, Vector3(0, 2.18, 0.62), papier, encre, TITRE, 40.0)
	_ecrire(guerite, String(mots["guerite"][1]), 11, Vector3(0, 1.84, 0.615), encre, papier, null, 9.0)
	# La chaise regarde la rue ; le planton, assis dessus, aussi (un personnage regarde vers -Z, un meuble vers +Z).
	_mettre("chaise_verte", assise, face)
	_chaise = Vector3(assise.x, Relief.hauteur(assise.x, assise.y), assise.y)
	_face_chaise = face + PI
	for o in lieu["obstacles"]:
		_mettre("obstacle_" + String(o[3]), Vector2(o[0], o[1]), float(o[2]))
		_genes.append([Vector2(o[0], o[1]), 2.7])
	var ab: Array = lieu["abreuvoir"]
	var abreuvoir := _mettre("abreuvoir", Vector2(ab[0], ab[1]), float(ab[2]))
	_ecrire(abreuvoir, String(mots["abreuvoir"]), 11, Vector3(0, 0.36, 0.335), encre, papier, null, 8.0)
	_genes.append([Vector2(ab[0], ab[1]), 1.7])
	_rateliers.append(Vector2(ab[0], ab[1]) + Vector2(-1.9, 0.0))
	for f in lieu["foin"]:
		_mettre("foin", Vector2(f[0], f[1]), float(f[2]))
		_genes.append([Vector2(f[0], f[1]), 1.35])
		var vers_le_milieu := (centre - Vector2(f[0], f[1])).normalized()
		_rateliers.append(Vector2(f[0], f[1]) + vers_le_milieu * 2.0)
	var fu: Array = lieu["fumier"]
	var fumier := _mettre("fumier", Vector2(fu[0], fu[1]), float(fu[2]))
	_ecrire(fumier, String(mots["fumier"]), 15, Vector3(-0.95, 1.02, 0.525), Color(0.12, 0.12, 0.14), Color(1.0, 0.86, 0.30), null, 14.0)
	_genes.append([Vector2(fu[0], fu[1]), 2.0])
	# Les lettres du manège, sur leurs petits poteaux, tournées vers la piste : elles n'épellent rien d'utile.
	for l in lieu["lettres"]:
		var a := manege[int(l[0])]
		var b := manege[(int(l[0]) + 1) % manege.size()]
		var p := a.lerp(b, float(l[1]))
		var vers := (centre - p).normalized()
		var poteau := _mettre("lettre_manege", p + vers * 0.55, atan2(vers.x, vers.y))
		_ecrire(poteau, String(l[2]), 54, Vector3(0, 0.68, 0.04), encre, papier, TITRE, 60.0)


# --- Les chevaux ---------------------------------------------------------------------------------------------------------

func _peupler() -> void:
	for f in donnees["chevaux"]:
		var k: Array = f["taille"]
		var m := Cheval.creer(f["robe"], Vector3(k[0], k[1], k[2]))
		if m == null:
			continue
		var b := Bete.new()
		b.id = String(f["id"])
		b.nom = String(f["nom"])
		b.fiche = f
		b.modele = m
		b.taille = float(k[1])
		m.name = b.nom
		add_child(m)
		var place: Array = f["place"]
		m.position = Relief.au_sol(Vector3(place[0], 0.0, place[1]))
		m.rotation.y = float(place[2])
		for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
			mi.visibility_range_end = float(donnees.get("vue", 240.0))
		# Son corps solide : on ne traverse pas un cheval, et l'on n'y grimpe pas comme à un mur.
		b.corps = StaticBody3D.new()
		b.corps.name = "Corps" + b.nom
		b.corps.collision_layer = 1
		b.corps.add_to_group("insaisissable")
		var boite := BoxShape3D.new()
		boite.size = Vector3(0.62 * float(k[0]), 1.5 * float(k[1]), 2.25 * float(k[2]))
		b.forme = CollisionShape3D.new()
		b.forme.shape = boite
		b.forme.position.y = 0.78 * float(k[1])
		b.corps.add_child(b.forme)
		add_child(b.corps)
		b.pause = _alea.randf_range(1.0, 9.0)
		betes.append(b)
		_suivre_le_corps(b)


func _suivre_le_corps(b: Bete) -> void:
	var p := b.modele.global_position
	if b.pose.distance_squared_to(p) > 0.0004 or absf(angle_difference(b.corps.rotation.y, b.modele.rotation.y)) > 0.02:
		b.pose = p
		b.corps.global_transform = Transform3D(Basis(Vector3.UP, b.modele.rotation.y), p)


func _harnais(b: Bete) -> Dictionary:
	return {"pas": float(b.fiche["pas"]), "trot": float(b.fiche["trot"]), "galop": float(b.fiche["galop"]), "saut": float(b.fiche["saut"]), "taille": b.taille}


func _mot(cle: String, mots := {}) -> String:
	return Repliques.tirer("chevaux/" + cle, textes[cle]).format(mots)


## Le roi a-t-il les mains et les pieds libres pour sauter en selle ?
func _disponible() -> bool:
	return histoire.a_bord == null and not joueur.assis and not joueur.passager and not joueur.camera_libre and not joueur.grimpe \
		and joueur.is_on_floor() and joueur.meneur == null and String(histoire.interieurs.get("dedans")) == "" \
		and not histoire.portage.porte() and not histoire.promenade.prive() and not histoire.survie.larcin.en_cours()


func _chercher() -> void:
	_proche = null
	if _monte != null or not _disponible():
		return
	var mieux := INF
	for b in betes:
		if b.mene or not b.modele.visible:
			continue
		var d := b.modele.global_position - joueur.global_position
		var a_plat := Vector2(d.x, d.z).length()
		if absf(d.y) < 1.6 and a_plat < minf(float(donnees.get("portee", 2.3)) * maxf(b.taille, 0.85), mieux):
			mieux = a_plat
			_proche = b


func _monter(b: Bete, d_un_bond := true) -> bool:
	b.forme.disabled = true
	if not joueur.monter(b.modele, _harnais(b)):
		b.forme.disabled = false
		return false
	_monte = b
	_proche = null
	b.but = Vector2.INF
	b.mene = false
	b.entre = false
	b.sabots.clear()
	_depuis_selle = 0.0
	_dernier_bon = joueur.global_position
	_en_l_air = false
	if not d_un_bond:
		joueur.set("_en_selle", 1.0)
		joueur.tourner_le_cheval(_cap_repris)
		return true
	_montes += 1
	if not b.vole:
		_voler(b)
	elif not connus.has(b.id):
		_presenter(b)
	else:
		Sons.jouer_ici("cheval/ebroue", joueur.global_position + Vector3(0, 1.6, 0), -6.0, 8.0)
	return true


## Un cheval du Génie change de cavalier. Le délit ne sera compté que s'il quitte le manège.
func _voler(b: Bete) -> void:
	vols += 1
	b.vole = true
	b.chez_lui = false
	b.sorti = false
	Chronique.noter("chevaux")
	if vols == 1 or bool(b.fiche.get("nerveuse", false)):
		joueur.faire_le_beau("cabre")
	_hennir(b, 0.0, 16.0)
	if vols == 1 or vols % 3 == 0:
		histoire.annoncer(_mot("vol"), 5.0)
	elif not connus.has(b.id):
		_presenter(b)
	_alerter(b)


func _presenter(b: Bete) -> void:
	connus[b.id] = true
	histoire.annoncer(String(b.fiche["portrait"]), 6.0)


func _descendre() -> bool:
	var b := _monte
	if not joueur.is_on_floor():
		histoire.survie.dire(_mot("en_l_air"))
		return true
	if not joueur.demonter():
		histoire.survie.dire(_mot("coince"))
		return true
	_poser(b)
	return true


## Le cheval que le roi vient de quitter : il reste là, solide, à brouter. Dans le manège, il est rendu.
func _poser(b: Bete) -> void:
	_monte = null
	_reprendre_le_modele(b)
	b.pause = _alea.randf_range(5.0, 12.0)
	Cheval.tenir(b.modele, "repos", 1.0, 0.3)
	if dans_le_manege(b.modele.global_position):
		_rentrer(b)


func _reprendre_le_modele(b: Bete) -> void:
	var m := b.modele
	if m.get_parent() != self:
		var ici := m.global_transform
		if m.get_parent():
			m.get_parent().remove_child(m)
		add_child(m)
		m.global_transform = ici
	b.forme.disabled = false
	b.pose = Vector3.INF
	_suivre_le_corps(b)


## De retour au manège : un cheval du Génie comme les autres. Le roi qui le ramène y regagne un peu d'estime.
func _rentrer(b: Bete) -> void:
	var etait_sorti := b.sorti
	b.chez_lui = true
	b.vole = false
	b.sorti = false
	b.mene = false
	b.but = Vector2.INF
	if etait_sorti:
		histoire.reputation += 1
		_dire_dans(2.5, "rendu")


## Le guet l'a raccompagné : il est de nouveau au manège, là où il y a de la place.
func _renvoyer(b: Bete) -> void:
	var p: Array = b.fiche["place"]
	b.modele.global_position = Relief.au_sol(Vector3(p[0], 0.0, p[1]))
	b.modele.rotation.y = float(p[2])
	b.chez_lui = true
	b.vole = false
	b.sorti = false
	b.mene = false
	b.entre = false
	b.but = Vector2.INF
	_suivre_le_corps(b)


## Le cheval volé vient de passer la lice : c'est un délit, et le planton l'écrira au guet.
func _sortir(b: Bete) -> void:
	b.sorti = true
	histoire.survie.larcin.delits += 1
	histoire.reputation -= 1
	histoire.survie.guet.prevenir(1)


func _process(delta: float) -> void:
	if not pret or not histoire.get("pret"):
		return
	_temps += delta
	_reprendre()
	_surveiller(delta)
	_chercher()
	var loin := Vector2(joueur.global_position.x - centre.x, joueur.global_position.z - centre.y).length()
	for b in betes:
		if b != _monte:
			_vivre(b, delta)
	if loin < float(donnees.get("vue", 240.0)) or planton_etat != DORT:
		_garder(delta)
	if loin < 34.0 and _monte == null and not connus.has("_lieu") and not histoire.occupe() and dans_la_rue():
		connus["_lieu"] = true
		histoire.annoncer(_mot("decouverte"), 7.0)
	_dire_ce_qui_attend(delta, loin)
	_bruits(delta, loin)


func dans_la_rue() -> bool:
	return String(histoire.interieurs.get("dedans")) == "" and not histoire.dessous.dedans() and Relief.dehors(joueur.global_position)


## La partie reprise l'avait laissé en selle : il y est de nouveau, sans cérémonie.
func _reprendre() -> void:
	if _a_remonter == "" or not joueur.is_on_floor() or not dans_la_rue():
		return
	var id := _a_remonter
	_a_remonter = ""
	for b in betes:
		if b.id == id:
			b.modele.global_position = joueur.global_position
			b.modele.rotation.y = _cap_repris
			_monter(b, false)


## En selle, tout ce qui emmène le roi ailleurs sans son cheval (un malaise, une porte, le guet) le fait d'abord descendre,
## et le cheval attend là où il avait encore les sabots au sol.
func _surveiller(delta: float) -> void:
	if _monte == null:
		return
	var b := _monte
	if joueur.cheval == null:          # il en est descendu sans nous : un tram, un taxi
		_poser(b)
		return
	_depuis_selle += delta
	var gene: bool = histoire.survie.malaise or histoire.survie.bagarre.a_terre or not dans_la_rue() or histoire.a_bord != null
	if gene:
		joueur.demonter(true, true)
		_poser(b)
		if _dernier_bon != Vector3.INF:
			b.modele.global_position = _dernier_bon
			_suivre_le_corps(b)
			if dans_le_manege(_dernier_bon):
				_rentrer(b)
		return
	if joueur.is_on_floor():
		_dernier_bon = joueur.global_position
	if b.vole and not b.sorti and not dans_le_manege(joueur.global_position):
		_sortir(b)


## Un cheval sans cavalier : au manège il flâne, ailleurs il attend, et derrière le planton il rentre.
func _vivre(b: Bete, delta: float) -> void:
	var m := b.modele
	var d := m.global_position.distance_to(joueur.global_position)
	var vu := d < float(donnees.get("vue", 240.0)) and histoire.visible
	var anim := Cheval.lecteur(m)
	if anim and anim.active != vu:
		anim.active = vu
	if not vu:
		return
	if b.mene:
		_suivre_le_planton(b, delta)
	elif b.entre:
		_repasser_le_portail(b, delta)
	elif b.chez_lui:
		_flaner(b, delta, d)
	else:
		_attendre(b, delta)
	_suivre_le_corps(b)


func _attendre(b: Bete, delta: float) -> void:
	b.pause -= delta
	if b.pause <= 0.0:
		b.pause = _alea.randf_range(6.0, 16.0)
		var broute := _alea.randf() < (0.8 if b.fiche.get("gourmande", false) else 0.45)
		Cheval.tenir(b.modele, "broute" if broute else "repos", 1.0, 0.6)


func _flaner(b: Bete, delta: float, au_roi: float) -> void:
	var m := b.modele
	var ici := Vector2(m.position.x, m.position.z)
	if b.pause > 0.0:
		b.pause -= delta
		return
	if au_roi < POLI:
		# Le roi vient à lui : il s'arrête, et se laisse approcher.
		Cheval.tenir(m, "repos", 1.0, 0.4)
		b.pause = 1.2
		return
	if b.but == Vector2.INF:
		b.but = _nouveau_but(b)
		if b.but == Vector2.INF:
			b.pause = 3.0
			return
	var vers := b.but - ici
	if vers.length() < 0.5:
		# Arrivé : au râtelier il mange, ailleurs il rêve, et parfois il le fait savoir.
		var mange := _rateliers.has(b.but) or _alea.randf() < (0.7 if b.fiche.get("gourmande", false) else 0.3)
		b.pause = _alea.randf_range(7.0, 22.0) * (1.5 if b.fiche.get("gourmande", false) else 1.0)
		b.but = Vector2.INF
		if not mange and _alea.randf() < 0.22 and au_roi < 70.0:
			b.pause = Cheval.jouer(m, "hennit") + 2.0
			_hennir(b, -5.0, 14.0)
		else:
			Cheval.tenir(m, "broute" if mange else "repos", 1.0, 0.6)
		return
	var cap := rotate_toward(m.rotation.y, atan2(-vers.x, -vers.y), 1.5 * delta)
	var devant := Vector2(-sin(cap), -cos(cap))
	var allure := float(Cheval.VITESSES["pas"]) * b.taille
	var ensuite := ici + devant * allure * delta
	if not _passe(ensuite + devant * 0.9, b):
		b.but = Vector2.INF
		b.pause = _alea.randf_range(0.8, 2.5)
		Cheval.tenir(m, "repos", 1.0, 0.4)
		return
	m.rotation.y = cap
	m.position = Vector3(ensuite.x, Relief.hauteur(ensuite.x, ensuite.y), ensuite.y)
	Cheval.tenir(m, "pas", 1.0, 0.4)


## Ce point du manège est-il libre pour ce cheval : loin des lices, des obstacles et des autres ?
func _passe(p: Vector2, b: Bete, au_large := 0.0) -> bool:
	if not Geometry2D.is_point_in_polygon(p, manege):
		return false
	for i in manege.size():
		if Geometry2D.get_closest_point_to_segment(p, manege[i], manege[(i + 1) % manege.size()]).distance_to(p) < MARGE + au_large:
			return false
	for g in _genes:
		if (g[0] as Vector2).distance_to(p) < float(g[1]) + au_large:
			return false
	for autre in betes:
		if autre != b and autre != _monte and autre.chez_lui:
			var q := autre.modele.position
			if Vector2(q.x, q.z).distance_to(p) < ENTRE_EUX + au_large:
				return false
	return true


func _nouveau_but(b: Bete) -> Vector2:
	var m := b.modele
	var ici := Vector2(m.position.x, m.position.z)
	var zone := Rect2(manege[0], Vector2.ZERO)
	for p in manege:
		zone = zone.expand(p)
	for essai in 24:
		var p := Vector2(_alea.randf_range(zone.position.x, zone.end.x), _alea.randf_range(zone.position.y, zone.end.y))
		if essai < 6 and not _rateliers.is_empty() and _alea.randf() < (0.6 if b.fiche.get("gourmande", false) else 0.3):
			p = _rateliers[_alea.randi() % _rateliers.size()]
		if p.distance_to(ici) < 4.0 or not _passe(p, b, 0.4):
			continue
		# Le chemin tout droit doit être libre lui aussi.
		var libre := true
		for k in range(1, 6):
			if not _passe(ici.lerp(p, k / 6.0), b):
				libre = false
				break
		if libre:
			return p
	return Vector2.INF


## Derrière le planton, à la longe : il le suit jusqu'au portail.
func _suivre_le_planton(b: Bete, delta: float) -> void:
	var m := b.modele
	var vers := planton.global_position - m.global_position
	var a_plat := Vector2(vers.x, vers.z)
	if planton_etat != RAMENE:
		b.mene = false
		b.entre = true
		return
	_marcher(b, Vector2(planton.global_position.x, planton.global_position.z), clampf((a_plat.length() - 2.2) * 1.5, 0.0, 3.2), delta)


## Le planton l'a lâché devant le portail : il rentre tout seul, et le voilà rendu.
func _repasser_le_portail(b: Bete, delta: float) -> void:
	var dedans := _portail - _vers_dehors * 5.0
	var ici := Vector2(b.modele.position.x, b.modele.position.z)
	var but := _portail if (ici - _portail).dot(_vers_dehors) > 0.8 and ici.distance_to(_portail) > 0.8 else dedans
	_marcher(b, but, 1.8, delta)
	if ici.distance_to(dedans) < 0.9:
		b.entre = false
		b.sorti = false
		_rentrer(b)
		b.pause = 2.0


func _marcher(b: Bete, vers: Vector2, vitesse: float, delta: float) -> void:
	var m := b.modele
	var ici := Vector2(m.position.x, m.position.z)
	var d := vers - ici
	if vitesse < 0.15 or d.length() < 0.2:
		Cheval.tenir(m, "repos", 1.0, 0.4)
		return
	m.rotation.y = rotate_toward(m.rotation.y, atan2(-d.x, -d.y), 2.6 * delta)
	var devant := Vector2(-sin(m.rotation.y), -cos(m.rotation.y))
	var ensuite := ici + devant * vitesse * delta
	m.position = Vector3(ensuite.x, Relief.hauteur(ensuite.x, ensuite.y), ensuite.y)
	var foulee := Cheval.allure(vitesse)
	Cheval.tenir(m, foulee, vitesse / (float(Cheval.VITESSES[foulee]) * b.taille), 0.3)


# --- Le planton ----------------------------------------------------------------------------------------------------------

func _poster() -> void:
	var f: Dictionary = donnees["planton"]
	planton = Node3D.new()
	planton.name = "Planton"
	add_child(planton)
	_garde = Perso.creer(String(f["modele"]))
	if _garde == null:
		_garde = Perso.creer("guet_a")
	if _garde == null:
		planton.queue_free()
		planton = null
		return
	planton.add_child(_garde)
	Perso.nommer(_garde, String(f["nom"]), true)
	_zzz = Label3D.new()
	_zzz.text = "z Z z"
	_zzz.font = TITRE
	_zzz.font_size = 64
	_zzz.pixel_size = 0.004
	_zzz.outline_size = 10
	_zzz.modulate = Color(0.80, 0.90, 1.0)
	_zzz.outline_modulate = Color(0.13, 0.20, 0.38)
	_zzz.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_zzz.visibility_range_end = 45.0
	planton.add_child(_zzz)
	_rasseoir_le_planton()


func _rasseoir_le_planton() -> void:
	if planton == null:
		return
	planton_etat = DORT
	_garde_bete = null
	_garde_prise = 0.0
	planton.global_position = _chaise
	planton.rotation.y = _face_chaise
	_garde.position.y = -0.02
	_garde.set_meta("repos", "assis")
	Perso.tenir(_garde, "assis", 0.0)
	Perso.expression(_garde, "sonne")
	_zzz.visible = true


## Un cheval vient d'être volé. Les deux premières fois, il court ; ensuite il ne se lève plus qu'une fois sur quatre.
func _alerter(b: Bete) -> void:
	if planton == null or planton_etat == RAMENE:
		return
	var f: Dictionary = donnees["planton"]
	_garde_bete = b
	_garde_t = 0.0
	_garde_dit = false
	_garde_prise = 0.0
	_garde_trajet = 0.0
	if vols >= int(f["blase"]) and vols % 4 != 0 and planton_etat == DORT:
		planton_etat = BLASE
		_zzz.visible = false
		Perso.expression(_garde, "las")
		return
	if planton_etat in [POURSUIT, SOUFFLE, RENTRE]:
		planton_etat = POURSUIT
		_garde_dit = true          # il l'a déjà dit, et il n'a plus de souffle pour le redire
		return
	planton_etat = SURSAUTE
	_zzz.visible = false
	_garde.position.y = 0.0
	_garde.set_meta("repos", "repos")
	Perso.jouer(_garde, "surpris")
	Perso.expression(_garde, "surprise")
	_exclamer()
	Sons.jouer_ici("sifflet", planton.global_position + Vector3(0, 1.6, 0), -3.0, 22.0)


## Un point d'exclamation au-dessus du képi, le temps d'un sursaut.
func _exclamer() -> void:
	var e := Label3D.new()
	e.text = "!"
	e.font = TITRE
	e.font_size = 150
	e.pixel_size = 0.005
	e.outline_size = 14
	e.modulate = Color(1.0, 0.84, 0.25)
	e.outline_modulate = Color(0.42, 0.08, 0.10)
	e.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	e.position = Vector3(0, 2.15, 0)
	planton.add_child(e)
	var tw := create_tween()
	tw.tween_property(e, "position:y", 2.55, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(0.7)
	tw.tween_property(e, "modulate:a", 0.0, 0.3)
	tw.tween_callback(e.queue_free)


func _garder(delta: float) -> void:
	if planton == null:
		return
	var f: Dictionary = donnees["planton"]
	_garde_t += delta
	var ici := Vector2(planton.global_position.x, planton.global_position.z)
	var roi := Vector2(joueur.global_position.x, joueur.global_position.z)
	var poste := Vector2(_chaise.x, _chaise.z)
	match planton_etat:
		DORT:
			_zzz.position = Vector3(0.25 + 0.05 * sin(_temps * 0.9), 1.55 + 0.06 * sin(_temps * 1.7), 0.0)
			_zzz.modulate.a = 0.55 + 0.45 * sin(_temps * 1.7)
		BLASE:
			if _garde_t > 3.4 and not _garde_dit:
				_garde_dit = true
				Perso.jouer(_garde, Perso.geste_assis(_garde, "hausser"))
				if roi.distance_to(poste) < VOIX_PORTE:
					histoire.annoncer(_mot("blase"), 5.5)
			if _garde_t > 9.0:
				if vols % 3 == 0:
					_dire_dans(1.0, "avis")
				_rasseoir_le_planton()
		SURSAUTE:
			if _garde_t > 0.9:
				planton_etat = POURSUIT
				_garde_t = 0.0
		POURSUIT:
			var b := _garde_bete
			if b == null or b.chez_lui:
				# Le cheval est déjà rendu : il n'a plus qu'à retourner s'asseoir.
				planton_etat = RENTRE
				Perso.jouer(_garde, "hausser")
				_garde_t = 0.0
				return
			var cible := roi if b == _monte else Vector2(b.modele.global_position.x, b.modele.global_position.z)
			if _garde_t > 3.6 and not _garde_dit:
				_garde_dit = true
				histoire.annoncer(_mot("halte"), 4.5)
			if ici.distance_to(cible) > 1.5:
				_courir(_chemin(ici, cible), float(f["course"]), delta)
			else:
				Perso.animer(_garde, 0.0)
			# Il le tient s'il reste à portée de main assez longtemps : un cheval à l'arrêt, ou laissé là.
			var a_portee := ici.distance_to(cible) < 2.1
			_garde_prise = _garde_prise + delta if a_portee else maxf(_garde_prise - delta * 0.5, 0.0)
			if _garde_prise >= float(f["prise"]):
				_reprendre_le_cheval(b)
			elif _garde_t > float(f["souffle"]) or ici.distance_to(poste) > float(f["laisse"]) or ici.distance_to(cible) > 55.0:
				planton_etat = SOUFFLE
				_garde_t = 0.0
				Perso.jouer(_garde, "mains_hanches")
				Perso.expression(_garde, "las")
				if roi.distance_to(ici) < VOIX_PORTE:
					histoire.annoncer(_mot("renonce"), 5.5)
				_dire_dans(11.0, "plus_un" if betes.all(func(x: Bete) -> bool: return not x.chez_lui) else "avis")
		SOUFFLE:
			if _garde_t > 3.4:
				planton_etat = RENTRE
				_garde_t = 0.0
		RAMENE:
			var devant_le_portail := _portail + _vers_dehors * 2.4
			if ici.distance_to(devant_le_portail) > 0.6:
				_courir(_chemin(ici, devant_le_portail), 1.9, delta)
			else:
				planton_etat = RENTRE
				_garde_t = 0.0
		RENTRE:
			if ici.distance_to(poste) > 0.35:
				_courir(_chemin(ici, poste), 1.7, delta)
			else:
				_rasseoir_le_planton()


## Le planton a rattrapé le cheval : le roi met pied à terre s'il était dessus, et le cheval rentre à la longe.
func _reprendre_le_cheval(b: Bete) -> void:
	var en_selle := b == _monte
	if en_selle:
		joueur.demonter(true)
		_poser(b)
	Perso.jouer(_garde, "pointer")
	histoire.annoncer(_mot("attrape" if en_selle else "reprise"), 5.5)
	_garde_t = 0.0
	if b.chez_lui:
		# Repris dans le manège même : le cheval y est déjà, il n'y a personne à ramener.
		planton_etat = RENTRE
		return
	b.mene = true
	b.vole = false
	planton_etat = RAMENE


func _courir(vers: Vector2, vitesse: float, delta: float) -> void:
	var ici := Vector2(planton.global_position.x, planton.global_position.z)
	var d := vers - ici
	if d.length() < 0.05:
		return
	var pas := d.normalized() * minf(vitesse * delta, d.length())
	_garde_trajet += pas.length()
	var p := ici + pas
	planton.global_position = Vector3(p.x, Relief.hauteur(p.x, p.y), p.y)
	planton.rotation.y = lerp_angle(planton.rotation.y, atan2(-d.x, -d.y), minf(10.0 * delta, 1.0))
	Perso.animer(_garde, vitesse)


## Par où passer pour aller de `de` à `vers` sans traverser une lice ni l'écurie : tout droit si rien ne gêne, sinon par
## le portail ou par un coin du manège. Rend le prochain point à viser.
func _chemin(de: Vector2, vers: Vector2) -> Vector2:
	if _voit(de, vers):
		return vers
	var points: Array[Vector2] = [de, vers, _portail + _vers_dehors * 1.6, _portail - _vers_dehors * 1.6]
	for c in _coins_dehors:
		points.append(c)
	# Le plus court, de proche en proche : une dizaine de points, pas davantage.
	var n := points.size()
	var cout := PackedFloat32Array()
	cout.resize(n)
	cout.fill(INF)
	var par := PackedInt32Array()
	par.resize(n)
	par.fill(-1)
	var fait := PackedByteArray()
	fait.resize(n)
	cout[0] = 0.0
	for tour in n:
		var k := -1
		for i in n:
			if fait[i] == 0 and cout[i] < INF and (k < 0 or cout[i] < cout[k]):
				k = i
		if k < 0 or k == 1:
			break
		fait[k] = 1
		for i in n:
			if fait[i] == 0 and cout[k] + points[k].distance_to(points[i]) < cout[i] and _voit(points[k], points[i]):
				cout[i] = cout[k] + points[k].distance_to(points[i])
				par[i] = k
	if par[1] < 0:
		return vers                # aucun chemin : tant pis pour la lice
	var k := 1
	while par[k] > 0:
		k = par[k]
	return points[k]


func _voit(a: Vector2, b: Vector2) -> bool:
	for m in _murs:
		if Geometry2D.segment_intersects_segment(a, b, m[0], m[1]) != null:
			return false
	return true


# --- Ce qui se dit et ce qui s'entend ------------------------------------------------------------------------------------

func _dire_dans(secondes: float, cle: String) -> void:
	_a_dire.append([secondes, cle])


## Le haut-parleur de la caserne ne s'entend que de près ; et ce que le guet a fait du cheval s'apprend à la sortie du poste.
func _dire_ce_qui_attend(delta: float, loin: float) -> void:
	if _apres_le_poste != "" and dans_la_rue() and not histoire.occupe() and not histoire.survie.malaise:
		histoire.annoncer(_apres_le_poste, 7.0)
		_apres_le_poste = ""
	for k in range(_a_dire.size() - 1, -1, -1):
		_a_dire[k][0] = float(_a_dire[k][0]) - delta
		if float(_a_dire[k][0]) <= 0.0 and not histoire.occupe() and not Sons.parle():
			var cle := String(_a_dire[k][1])
			_a_dire.remove_at(k)
			# Un avis de recherche n'a plus de sens si le cheval est rentré entre-temps ; et l'on recompte ceux qui manquent.
			if cle in ["avis", "plus_un"]:
				var manquants := betes.filter(func(b: Bete) -> bool: return not b.chez_lui).size()
				if manquants == 0:
					continue
				cle = "plus_un" if manquants == betes.size() else "avis"
			if loin < VOIX_PORTE and dans_la_rue():
				histoire.annoncer(_mot(cle), 6.0)


## Les sabots du cheval monté tombent juste, sur le dur ou sur le mou ; ceux du manège s'entendent de près ; et de temps
## en temps l'un d'eux s'ébroue.
func _bruits(delta: float, loin: float) -> void:
	if _monte != null and joueur.cheval != null:
		var b := _monte
		var au_sol := joueur.is_on_floor()
		if _en_l_air and au_sol:
			Sons.jouer(_sabot(), 0.0)
			Sons.jouer(_sabot(), -2.0)
		_en_l_air = not au_sol
		var n := Cheval.sabots_poses(b.modele, b.sabots) if au_sol else 0
		if n > 0:
			var vite := clampf(float(joueur.train) / float(b.fiche["galop"]), 0.0, 1.0)
			var grave := 0.86 if b.fiche.get("lourde", false) else (1.18 if b.taille < 0.85 else 1.0)
			for k in n:
				Sons.jouer(_sabot(), lerpf(-6.0, -1.0, vite) + (2.0 if b.fiche.get("lourde", false) else 0.0), grave * _alea.randf_range(0.94, 1.06))
	if loin > 90.0 or not histoire.visible:
		return
	for b in betes:
		if b != _monte and b.modele.visible and Cheval.sabots_poses(b.modele, b.sabots) > 0:
			Sons.jouer_ici("cheval/terre", b.modele.global_position, -12.0, 5.0)
	_prochain_bruit -= delta
	if _prochain_bruit <= 0.0:
		_prochain_bruit = _alea.randf_range(14.0, 34.0)
		var b: Bete = betes[_alea.randi() % betes.size()]
		if b != _monte and b.modele.global_position.distance_to(joueur.global_position) < 60.0:
			# Celui qui broute mâche, les autres s'ébrouent.
			var anim := Cheval.lecteur(b.modele)
			var broute := anim != null and anim.current_animation == "broute"
			Sons.jouer_ici("cheval/mache" if broute else "cheval/ebroue", b.modele.global_position + Vector3(0, 0.5 if broute else 1.4, 0) * b.taille, -6.0, 6.0 if broute else 9.0)


## Un cheval hennit ; le poney, lui, réclame.
func _hennir(b: Bete, volume: float, portee: float) -> void:
	var ou := (joueur.global_position if b == _monte else b.modele.global_position) + Vector3(0, 1.7 * b.taille, 0)
	Sons.jouer_ici("cheval/hennit_poney" if b.taille < 0.85 else "cheval/hennit", ou, volume, portee)


## Le bruit d'un sabot, selon ce qu'il frappe : le sable du manège, l'herbe et le gravier sont mous.
func _sabot() -> String:
	if dans_le_manege(joueur.global_position):
		return "cheval/terre"
	var paysage: Object = Sons.instance.get("paysage") if Sons.instance else null
	var sol := String(paysage.call("sol", "", [])) if paysage != null and paysage.has_method("sol") else "pierre"
	return "cheval/terre" if sol in ["herbe", "gravier"] else "cheval/sabot"
