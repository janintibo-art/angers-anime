extends RefCounted
## Mobilier urbain placé aux vrais emplacements OpenStreetMap (lampadaires,
## bancs, poubelles, bornes, feux, abribus, poteaux du tram, statues...),
## cheminées sur les toits, buissons et fleurs dans les parcs.
## Tout est en MultiMesh par morceau de ville, avec une distance d'affichage
## qui dépend du niveau de qualité. Les objets solides ont une collision.

const Modeles := preload("res://scripts/modeles.gd")
const Tas := preload("res://scripts/maillage.gd")
const Relief := preload("res://scripts/relief.gd")
const Ombres := preload("res://scripts/ombres.gd")
const Arbres := preload("res://scripts/arbres.gd")
const TAILLE_MORCEAU := 160.0
## Le mobilier est posé sur le trottoir dessiné, un doigt au-dessus du sol solide.
const PIED := 0.03
## Poteaux d'arrêt, distributeurs et bornes ont leur modèle à eux, aux couleurs de la compagnie.
const TRANSPORTS := {"poteau_bus": "transport_poteau_bus", "distributeur": "transport_distributeur", "borne_taxi": "transport_borne_taxi"}
const COULEUR_BUS := 0x2F6F8F
const VOITURES := ["voiture_citadine", "voiture_berline", "voiture_utilitaire"]
## Les terrasses des cafés : la couleur du parasol et celle des chaises. Le quatrième nombre d'une terrasse choisit les
## siennes ; à partir de dix, c'est un guéridon contre la façade (outils/commerces/poser_terrasses.py).
const TOILES := [[0xD94F4F, 0x3A6B8C], [0x2F6B4F, 0xB8743C], [0x2E4F8C, 0xD9A441], [0xD98A2B, 0x5A3A2A], [0x7A2F4A, 0x8A8F7A]]
const GUERIDON := 10

var mat: ShaderMaterial
var _mat_voitures: ShaderMaterial
var reglages: Dictionary
## Modèles prêts, partagés par tous les quartiers : sorte -> [maillage, forme(s), hauteur du centre].
var _prets := {}
var _cheminee: Mesh


func _init(p_mat: ShaderMaterial, p_reglages: Dictionary) -> void:
	mat = p_mat
	_mat_voitures = ShaderMaterial.new()
	_mat_voitures.shader = preload("res://shaders/vehicule.gdshader")
	_mat_voitures.next_pass = mat.next_pass
	reglages = p_reglages


static func c(hex: int) -> Color:
	return Tas.couleur(hex)


## Chaque modèle : maillage + forme de collision (ou liste de [forme, centre]) + hauteur du centre de la forme.
func _modeles() -> Dictionary:
	var m := {}
	var vert_fonce := c(0x2F4A3F)
	var t := Tas.new()
	t.boule(Vector3.ZERO, Vector3(0.09, 3.9, 0.09), vert_fonce, 8, 1, true)
	t.boule(Vector3(0, 0, 0), Vector3(0.16, 0.5, 0.16), vert_fonce, 8, 1, true)
	t.boite(Vector3(0.35, 3.85, 0), Vector3(0.8, 0.07, 0.07), vert_fonce)
	t.boite(Vector3(0.7, 3.62, 0), Vector3(0.34, 0.42, 0.34), c(0xFFF1BE))
	t.boite(Vector3(0.7, 3.86, 0), Vector3(0.46, 0.08, 0.46), vert_fonce)
	m["lampadaire"] = [t, _cylindre(0.15, 4.0), 2.0]
	t = Tas.new()
	var bois := c(0xB07A4E)
	var fer := c(0x2E2F38)
	t.boite(Vector3(0, 0.45, 0), Vector3(1.7, 0.07, 0.48), bois)
	t.boite(Vector3(0, 0.78, -0.22), Vector3(1.7, 0.3, 0.06), bois)
	for x in [-0.7, 0.7]:
		t.boite(Vector3(x, 0.22, 0), Vector3(0.07, 0.45, 0.45), fer)
		t.boite(Vector3(x, 0.62, -0.22), Vector3(0.06, 0.45, 0.06), fer)
	m["banc"] = [t, _boite(Vector3(1.7, 0.9, 0.5)), 0.45]
	t = Tas.new()
	t.boule(Vector3.ZERO, Vector3(0.24, 0.9, 0.24), c(0x2F5A47), 10, 1, true)
	t.boule(Vector3(0, 0.9, 0), Vector3(0.27, 0.06, 0.27), c(0x23443A), 10, 1, true)
	m["poubelle"] = [t, _cylindre(0.27, 1.0), 0.5]
	t = Tas.new()
	var gris := c(0x8B909C)
	t.boite(Vector3(-0.35, 0.4, 0), Vector3(0.06, 0.8, 0.06), gris)
	t.boite(Vector3(0.35, 0.4, 0), Vector3(0.06, 0.8, 0.06), gris)
	t.boite(Vector3(0, 0.8, 0), Vector3(0.76, 0.06, 0.06), gris)
	m["arceau"] = [t, _boite(Vector3(0.8, 0.85, 0.1)), 0.42]
	t = Tas.new()
	t.boule(Vector3.ZERO, Vector3(0.14, 0.65, 0.14), c(0xD8342E), 10, 1, true)
	t.boule(Vector3(0, 0.65, 0), Vector3(0.17, 0.12, 0.17), c(0xB52A25), 10, 4)
	t.boite(Vector3(0, 0.45, 0), Vector3(0.4, 0.08, 0.08), c(0xB52A25))
	m["borne_incendie"] = [t, _cylindre(0.2, 0.8), 0.4]
	t = Tas.new()
	t.boule(Vector3.ZERO, Vector3(0.08, 0.9, 0.08), c(0x4A3A35), 8, 1, true)
	t.boule(Vector3(0, 0.75, 0), Vector3(0.09, 0.05, 0.09), c(0xD9B45A), 8, 1, true)
	m["potelet"] = [t, _cylindre(0.1, 0.95), 0.47]
	t = Tas.new()
	t.boule(Vector3.ZERO, Vector3(0.07, 3.0, 0.07), c(0x3A3D46), 8, 1, true)
	t.boite(Vector3(0, 2.8, 0.1), Vector3(0.32, 0.9, 0.22), c(0x2A2C33))
	t.boite(Vector3(0, 3.1, 0.22), Vector3(0.16, 0.16, 0.04), c(0xE2423C))
	t.boite(Vector3(0, 2.84, 0.22), Vector3(0.16, 0.16, 0.04), c(0xF2B436))
	t.boite(Vector3(0, 2.58, 0.22), Vector3(0.16, 0.16, 0.04), c(0x4CC46A))
	m["feu"] = [t, _cylindre(0.12, 3.0), 1.5]
	t = Tas.new()
	var cadre := c(0x3C4F6B)
	t.boite(Vector3(0, 2.5, 0), Vector3(3.4, 0.12, 1.6), cadre)
	t.boite(Vector3(0, 1.3, -0.7), Vector3(3.2, 2.2, 0.05), c(0xBFDDF0))
	t.boite(Vector3(-1.62, 1.25, 0), Vector3(0.05, 2.5, 1.4), c(0xBFDDF0))
	for x in [-1.65, 1.65]:
		t.boite(Vector3(x, 1.25, -0.72), Vector3(0.09, 2.5, 0.09), cadre)
	t.boite(Vector3(0, 0.45, -0.5), Vector3(2.4, 0.08, 0.35), c(0xB07A4E))
	t.boite(Vector3(1.2, 1.6, 0.6), Vector3(0.6, 0.6, 0.05), c(0xF2C14E))
	# On s'abrite dessous : seuls le fond, les deux côtés, le banc et le poteau arrêtent.
	m["abribus"] = [t, [
		[_boite(Vector3(3.4, 2.5, 0.12)), Vector3(0, 1.25, -0.72)], [_boite(Vector3(0.10, 2.5, 1.44)), Vector3(-1.65, 1.25, 0)],
		[_boite(Vector3(0.12, 2.5, 1.44)), Vector3(1.66, 1.25, 0)], [_boite(Vector3(2.4, 0.5, 0.40)), Vector3(-0.2, 0.25, -0.50)]], 0.0]
	t = Tas.new()
	t.boule(Vector3.ZERO, Vector3(0.13, 7.2, 0.13), c(0x9AA0AB), 8, 1, true)
	t.boite(Vector3(1.4, 6.6, 0), Vector3(2.8, 0.08, 0.08), c(0x9AA0AB))
	m["poteau_tram"] = [t, _cylindre(0.2, 7.2), 3.6]
	t = Tas.new()
	var pierre := c(0xE3DACA)
	var bronze := c(0x6E8466)
	t.boite(Vector3(0, 0.8, 0), Vector3(1.3, 1.6, 1.3), pierre)
	t.boite(Vector3(0, 1.65, 0), Vector3(1.5, 0.12, 1.5), pierre)
	t.boule(Vector3(0, 1.72, 0), Vector3(0.3, 1.1, 0.3), bronze, 8, 1, true)
	t.boule(Vector3(0, 2.75, 0), Vector3(0.36, 0.42, 0.3), bronze, 8, 5)
	t.boule(Vector3(0, 3.35, 0), Vector3(0.2, 0.22, 0.2), bronze, 8, 5)
	t.boite(Vector3(0.38, 2.9, 0.1), Vector3(0.12, 0.8, 0.12), bronze, 0.4)
	# Le socle, puis le personnage : René peut monter sur sa propre tête.
	m["statue"] = [t, [[_boite(Vector3(1.5, 1.71, 1.5)), Vector3(0, 0.855, 0)], [_boite(Vector3(0.5, 1.86, 0.45)), Vector3(0, 2.64, 0)]], 0.0]
	t = Tas.new()
	t.boule(Vector3.ZERO, Vector3(0.18, 1.1, 0.18), c(0x2F4A3F), 10, 1, true)
	t.boule(Vector3(0, 1.1, 0), Vector3(0.22, 0.2, 0.22), c(0x2F4A3F), 10, 4)
	m["fontaine"] = [t, _cylindre(0.22, 1.3), 0.65]
	t = Tas.new()
	t.boule(Vector3.ZERO, Vector3(0.06, 0.9, 0.06), c(0x5B5E66), 6, 1, true)
	t.boite(Vector3(0, 1.15, 0), Vector3(0.5, 0.5, 0.35), c(0xF2C930))
	m["boite_lettres"] = [t, _boite(Vector3(0.5, 1.4, 0.4)), 0.7]
	# Terrasse de café : table ronde, chaises et parasol.
	t = Tas.new()
	var nappe := c(0xF4F1EA)
	var parasol := c(0xD94F4F)
	for k in 2:
		var cx := -0.9 + k * 1.8
		t.boule(Vector3(cx, 0, 0), Vector3(0.05, 0.72, 0.05), fer, 6, 1, true)
		t.boule(Vector3(cx, 0.72, 0), Vector3(0.42, 0.04, 0.42), nappe, 10, 1, true)
		for s2 in [-1.0, 1.0]:
			t.boite(Vector3(cx + s2 * 0.62, 0.45, 0), Vector3(0.4, 0.05, 0.4), c(0x3A6B8C))
			t.boite(Vector3(cx + s2 * 0.8, 0.7, 0), Vector3(0.05, 0.5, 0.4), c(0x3A6B8C))
			t.boite(Vector3(cx + s2 * 0.62, 0.22, 0), Vector3(0.36, 0.44, 0.04), fer)
	t.boule(Vector3(0, 0, 0), Vector3(0.04, 2.3, 0.04), c(0xEDE6D8), 6, 1, true)
	for k in 8:
		var a0 := TAU * k / 8.0
		var a1 := TAU * (k + 1) / 8.0
		var sommet := Vector3(0, 2.6, 0)
		var pa := Vector3(cos(a0) * 1.6, 2.1, sin(a0) * 1.6)
		var pb := Vector3(cos(a1) * 1.6, 2.1, sin(a1) * 1.6)
		var couleur_pan := parasol if k % 2 == 0 else nappe
		var nrm := (pb - pa).cross(sommet - pa).normalized()
		if nrm.y < 0:
			nrm = -nrm
		var z0 := Vector3.ZERO
		t.triangle(pa, pb, sommet, nrm, couleur_pan, z0, z0, z0)
		t.triangle(pa + Vector3(0, -0.02, 0), sommet + Vector3(0, -0.02, 0), pb + Vector3(0, -0.02, 0), -nrm, couleur_pan * 0.85, z0, z0, z0)
	m["terrasse"] = [t, _boite(Vector3(3.2, 1.0, 1.0)), 0.5]
	# Voiture garée (la couleur vient de chaque instance).
	t = Tas.new()
	var blanc := Color(1, 1, 1)
	var vitre := c(0x2B3A52)
	var noir := c(0x1E1F26)
	t.boite(Vector3(0, 0.30, 0), Vector3(3.9, 0.22, 1.66), noir)
	t.boite(Vector3(0, 0.66, 0), Vector3(4.05, 0.52, 1.74), blanc)
	t.boite(Vector3(1.35, 0.95, 0), Vector3(1.2, 0.1, 1.6), blanc)
	t.boite(Vector3(-0.25, 1.17, 0), Vector3(2.15, 0.5, 1.5), vitre)
	t.boite(Vector3(-0.25, 1.44, 0), Vector3(1.95, 0.07, 1.46), blanc)
	for x in [-1.3, -0.3, 0.8]:
		t.boite(Vector3(x, 1.17, 0), Vector3(0.09, 0.5, 1.54), blanc)
	t.boite(Vector3(2.04, 0.74, 0.55), Vector3(0.05, 0.14, 0.36), c(0xFFF8DC))
	t.boite(Vector3(2.04, 0.74, -0.55), Vector3(0.05, 0.14, 0.36), c(0xFFF8DC))
	t.boite(Vector3(-2.04, 0.76, 0.6), Vector3(0.05, 0.14, 0.3), c(0xC8302C))
	t.boite(Vector3(-2.04, 0.76, -0.6), Vector3(0.05, 0.14, 0.3), c(0xC8302C))
	t.boite(Vector3(2.05, 0.46, 0), Vector3(0.08, 0.16, 1.7), noir)
	t.boite(Vector3(-2.05, 0.46, 0), Vector3(0.08, 0.16, 1.7), noir)
	for x in [-1.3, 1.3]:
		for z in [-0.78, 0.78]:
			t.boule(Vector3(x, 0.33, z), Vector3(0.34, 0.34, 0.13), noir, 10, 5)
			t.boule(Vector3(x, 0.33, z + 0.05 * signf(z)), Vector3(0.18, 0.18, 0.1), c(0xB8BCC6), 8, 4)
	m["voiture_garee"] = [t, _boite(Vector3(4.1, 1.45, 1.8)), 0.72]
	t = Tas.new()
	t.boule(Vector3.ZERO, Vector3(0.04, 2.9, 0.04), gris, 8, 1, true)
	t.boite(Vector3(0, 2.7, 0), Vector3(0.6, 0.6, 0.08), c(COULEUR_BUS))
	m["poteau_bus"] = [t, _cylindre(0.17, 3.0), 1.5]
	t = Tas.new()
	t.boite(Vector3(0, 0.9, 0), Vector3(0.84, 1.8, 0.62), c(0x2F5D8C))
	m["distributeur"] = [t, _boite(Vector3(0.9, 1.9, 0.68)), 0.95]
	t = Tas.new()
	t.boule(Vector3.ZERO, Vector3(0.05, 2.9, 0.05), gris, 8, 1, true)
	t.boite(Vector3(0, 2.78, 0), Vector3(0.92, 0.34, 0.18), c(0xF2B632))
	m["borne_taxi"] = [t, _cylindre(0.19, 3.0), 1.5]
	# Panneau d'entrée de ville : blanc bordé de rouge. Le nom est écrit par transports.gd.
	t = Tas.new()
	for x in [-0.85, 0.85]:
		t.boule(Vector3(x, -0.1, 0.05), Vector3(0.045, 2.1, 0.045), gris, 8, 1, true)
	t.boite(Vector3(0, 1.82, 0), Vector3(2.42, 0.62, 0.05), c(0xC8302C))
	t.boite(Vector3(0, 1.82, -0.02), Vector3(2.26, 0.46, 0.05), c(0xF7F5EE))
	t.boite(Vector3(0, 1.82, 0.03), Vector3(2.42, 0.62, 0.02), c(0x9AA0AE))      # le dos, gris
	m["panneau_ville"] = [t, _boite(Vector3(2.4, 2.2, 0.16)), 1.1]
	return m


static func _cylindre(r: float, h: float) -> Shape3D:
	var s := CylinderShape3D.new()
	s.radius = r
	s.height = h
	return s


static func _boite(taille: Vector3) -> Shape3D:
	var s := BoxShape3D.new()
	s.size = taille
	return s


## Fabrique une fois pour toutes les modèles du mobilier. À appeler dans le fil principal.
func preparer() -> void:
	if not _prets.is_empty():
		return
	var modeles := _modeles()
	for type_ in modeles:
		var modele: Array = modeles[type_]
		# Le modèle Blender (modeles/mobilier_<type>.glb) remplace la forme simple quand il existe.
		var maillage: Mesh = null
		if reglages.get("modeles_blender", true):
			maillage = Modeles.maillage(TRANSPORTS[type_], {Modeles.MAGENTA: c(COULEUR_BUS)}) if TRANSPORTS.has(type_) else Modeles.maillage("mobilier_" + type_)
		if maillage == null:
			maillage = (modele[0] as Tas).maillage(true)
		_prets[type_] = [maillage, modele[1], modele[2]]
	for k in TOILES.size():
		var toile := c(TOILES[k][0])
		var teintes := {c(TOILES[0][0]): toile, _ombre(c(TOILES[0][0])): _ombre(toile), c(TOILES[0][1]): c(TOILES[k][1])}
		for genre in [["terrasse", 0, Vector3(3.2, 1.0, 1.0)], ["gueridon", GUERIDON, Vector3(1.4, 0.8, 0.6)]]:
			var maillage: Mesh = Modeles.maillage("mobilier_" + String(genre[0]), teintes) if reglages.get("modeles_blender", true) else null
			_prets["terrasse_%d" % (k + int(genre[1]))] = [maillage if maillage else _prets["terrasse"][0], _boite(genre[2]), (genre[2] as Vector3).y * 0.5]
	if Modeles.existe("voiture_citadine"):
		for genre in VOITURES:
			_prets[genre] = [Modeles.vehicule(genre)]
	var t := Tas.new()
	t.boite(Vector3(0, 0.75, 0), Vector3(0.8, 1.5, 0.55), Color(1, 1, 1))
	t.boite(Vector3(0, 1.55, 0), Vector3(0.95, 0.12, 0.7), Color(0.85, 0.85, 0.85))
	t.boule(Vector3(-0.18, 1.6, 0), Vector3(0.1, 0.35, 0.1), c(0xB8643F), 6, 1, true)
	t.boule(Vector3(0.18, 1.6, 0), Vector3(0.1, 0.35, 0.1), c(0xB8643F), 6, 1, true)
	_cheminee = t.maillage(true)
	Arbres.preparer()


## Le dessous d'une toile, à l'ombre (outils/blender/mobilier.py).
static func _ombre(couleur: Color) -> Color:
	return Color(couleur.r * 0.8, couleur.g * 0.8, couleur.b * 0.8, couleur.a)


## Une sorte de terrasse par couleur de toile.
static func _par_toile(objets: Dictionary) -> Dictionary:
	if not objets.has("terrasse"):
		return objets
	var res := objets.duplicate()
	res.erase("terrasse")
	for o in objets["terrasse"]:
		var sorte := "terrasse_%d" % (int(o[3]) if (o as Array).size() > 3 else 0)
		if not res.has(sorte):
			res[sorte] = []
		(res[sorte] as Array).append(o)
	return res


var _toit_abribus := _boite(Vector3(3.4, 0.12, 1.6))


## `coin` : le coin de la grille des lots (celui du carré, pour un quartier du sud).
func poser(racine: Node3D, donnees: Dictionary, coin := Vector2.ZERO) -> void:
	preparer()
	var distance: float = reglages.get("distance_objets", 300.0)
	var objets := _par_toile(donnees.get("objets", {}))
	var corps := StaticBody3D.new()
	corps.name = "MobilierCollision"
	corps.collision_layer = 1
	# Les toits des abribus portent René, mais on passe dessous : comme les autres auvents.
	var toits := StaticBody3D.new()
	toits.name = "ToitsAbribus"
	toits.collision_layer = 1
	toits.add_to_group("auvents")
	for type_ in objets:
		if not _prets.has(type_):
			continue
		var modele: Array = _prets[type_]
		var liste: Array = objets[type_]
		var transfos: Array[Transform3D] = []
		var teintes: Array[Color] = []
		var couleurs_voitures := [c(0xF4F4F2), c(0xC9CED6), c(0x6E7480), c(0x3A3D48), c(0x2F4A78), c(0xB8443E), c(0xE8E0CC), c(0x9FB7CC), c(0x3F6B58), c(0xF4F4F2), c(0xA8ADB8), c(0xD9A441)]
		for o in liste:
			if type_ == "voiture_garee":
				teintes.append(couleurs_voitures[absi(int(o[0] * 7.0 + o[1] * 3.0)) % couleurs_voitures.size()])
			var angle: float = o[2]
			# Bancs et abribus tournés vers la rue ; le reste parallèle à la rue.
			var b := Basis(Vector3.UP, -angle)
			var sol := Relief.hauteur(o[0], o[1])
			if type_ == "voiture_garee":
				# Les quatre roues sur la chaussée, même en côte.
				b = Relief.assiette(b, o[0], o[1])
			elif type_ == "abribus" or (type_ as String).begins_with("terrasse"):
				sol = Relief.sous(o[0], o[1], 1.2)
			var t := Transform3D(b, Vector3(o[0], sol + PIED, o[1]))
			transfos.append(t)
			# Une forme, ou plusieurs avec leur place dans le modèle.
			for f in (modele[1] if modele[1] is Array else [[modele[1], Vector3(0, modele[2], 0)]]):
				_forme(corps, f[0], Transform3D(b, Vector3(o[0], sol, o[1]) + b * (f[1] as Vector3)))
			if type_ == "abribus":
				_forme(toits, _toit_abribus, Transform3D(b, Vector3(o[0], sol + 2.5, o[1])))
		if type_ == "voiture_garee" and _prets.has(VOITURES[0]):
			# Trois carrosseries modelées dans Blender, réparties selon la place de stationnement.
			var par_genre := [[], [], []]
			for i in liste.size():
				var h := absi(int(liste[i][0] * 13.0 + liste[i][1] * 29.0)) % 10
				par_genre[0 if h < 5 else (1 if h < 8 else 2)].append(i)
			for g in 3:
				var tr: Array[Transform3D] = []
				var te: Array[Color] = []
				for i in par_genre[g]:
					tr.append(transfos[i] * Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3.ZERO))
					te.append(teintes[i])
				if not tr.is_empty():
					_multimesh_par_morceau(racine, "Mobilier_" + VOITURES[g], _prets[VOITURES[g]][0], tr, te, _mat_voitures, distance, coin)
			continue
		_multimesh_par_morceau(racine, "Mobilier_" + type_, modele[0], transfos, teintes, mat, distance, coin)
	if reglages.get("cheminees", true):
		_cheminees(racine, donnees.get("cheminees", []), distance, coin)
	_vegetation(racine, corps, donnees.get("vegetation", []), distance, coin)
	racine.add_child(corps)
	if toits.get_shape_owners().is_empty():
		toits.free()
	else:
		racine.add_child(toits)


static func _forme(corps: CollisionObject3D, forme: Shape3D, place: Transform3D) -> void:
	var proprietaire := corps.create_shape_owner(corps)
	corps.shape_owner_set_transform(proprietaire, place)
	corps.shape_owner_add_shape(proprietaire, forme)


func _cheminees(racine: Node3D, liste: Array, distance: float, coin: Vector2) -> void:
	if liste.is_empty():
		return
	var couleurs := [c(0xE8DCC3), c(0xC97A55), c(0xD9CDB5)]
	var transfos: Array[Transform3D] = []
	var teintes: Array[Color] = []
	for i in liste.size():
		var ch: Array = liste[i]
		transfos.append(Transform3D(Basis(Vector3.UP, ch[3]), Vector3(ch[0], ch[2] - 0.6, ch[1])))
		teintes.append(couleurs[i % couleurs.size()])
	_multimesh_par_morceau(racine, "Cheminees", _cheminee, transfos, teintes, mat, distance, coin)


func _vegetation(racine: Node3D, corps: StaticBody3D, liste: Array, distance: float, coin: Vector2) -> void:
	var part: float = reglages.get("vegetation", 1.0)
	if liste.is_empty() or part <= 0.0:
		return
	var verts := [c(0x6CAE50), c(0x7CBC59), c(0x5E9F4C)]
	var couleurs_fleurs := [c(0xF28BB0), c(0xF5D547), c(0xFFFFFF), c(0xE6534B), c(0xB88AE6)]
	var pas := maxi(1, int(round(1.0 / part)))
	var forme := _cylindre(0.55, 1.0)
	# Par carré de ville : les buissons, puis les fleurs ; chacun avec ses poses et ses teintes.
	var carres := {}
	for i in range(0, liste.size(), pas):
		var v: Array = liste[i]
		var e: float = v[2]
		var sol := Relief.hauteur(v[0], v[1])
		var fleur := int(v[3]) >= 3
		var cle := Vector3i(floori((v[0] - coin.x) / TAILLE_MORCEAU), floori((v[1] - coin.y) / TAILLE_MORCEAU), int(fleur))
		if not carres.has(cle):
			carres[cle] = [[] as Array[Transform3D], [] as Array[Color]]
		carres[cle][0].append(Transform3D(Basis(Vector3.UP, float(i) * 2.3).scaled(Vector3(e, e, e)), Vector3(v[0], sol - 0.04, v[1])))
		carres[cle][1].append(couleurs_fleurs[i % couleurs_fleurs.size()] if fleur else verts[int(v[3]) % 3])
		if not fleur:
			_forme(corps, forme, Transform3D(Basis(), Vector3(v[0], sol + 0.5, v[1])))
	for cle in carres:
		var fleur: bool = cle.z == 1
		var nom := "%s_%d_%d" % ["Fleurs" if fleur else "Buissons", cle.x, cle.y]
		Arbres.semer(racine, nom, "massif" if fleur else "buisson", carres[cle][0], carres[cle][1], distance * (0.6 if fleur else 1.0), lot)
		if not fleur and Ombres.voulues():
			ombrer(racine, "Ombres_" + nom, carres[cle][0], AABB(Vector3(-0.8, 0, -0.7), Vector3(1.6, 1, 1.4)), minf(distance, 70.0))


func _multimesh_par_morceau(racine: Node3D, nom: String, maillage: Mesh, transfos: Array[Transform3D],
		teintes: Array[Color], materiau: Material, distance: float, coin: Vector2, ombre := true) -> void:
	var groupes := {}
	for i in transfos.size():
		var p := transfos[i].origin
		var cle := Vector2i(floori((p.x - coin.x) / TAILLE_MORCEAU), floori((p.z - coin.y) / TAILLE_MORCEAU))
		if not groupes.has(cle):
			groupes[cle] = []
		groupes[cle].append(i)
	for cle in groupes:
		var indices: Array = groupes[cle]
		var poses: Array[Transform3D] = []
		var couleurs: Array[Color] = []
		for k in indices:
			poses.append(transfos[k])
			if not teintes.is_empty():
				couleurs.append(teintes[k])
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "%s_%d_%d" % [nom, cle.x, cle.y]
		mmi.multimesh = lot(maillage, poses, couleurs)
		mmi.material_override = materiau
		mmi.visibility_range_end = distance
		mmi.visibility_range_end_margin = 20.0
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if ombre else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		racine.add_child(mmi)
		if ombre and nom != "Cheminees" and Ombres.voulues():
			ombrer(racine, "Ombres_" + mmi.name, poses, maillage.get_aabb(), minf(distance, 70.0))


## L'ombre de contact peinte sous chaque objet d'un lot (Quest).
static func ombrer(racine: Node3D, nom: String, poses: Array[Transform3D], boite: AABB, portee: float) -> void:
	var mmi := MultiMeshInstance3D.new()
	mmi.name = nom
	mmi.multimesh = lot(Ombres.tache(), Ombres.sous_un_lot(poses, boite), [] as Array[Color])
	mmi.visibility_range_end = portee
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	racine.add_child(mmi)


## Un lot d'objets identiques, rempli d'un seul coup : bien plus rapide qu'un appel par objet, surtout
## depuis un autre fil. `donnees` : une valeur de plus par objet, lue par le shader (teinte des arbres).
static func lot(maillage: Mesh, poses: Array[Transform3D], teintes: Array[Color], donnees := PackedColorArray()) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = not teintes.is_empty()
	mm.use_custom_data = not donnees.is_empty()
	mm.mesh = maillage
	mm.instance_count = poses.size()
	var plein := PackedFloat32Array()
	for k in poses.size():
		var b := poses[k].basis
		var p := poses[k].origin
		plein.append_array([b.x.x, b.y.x, b.z.x, p.x, b.x.y, b.y.y, b.z.y, p.y, b.x.z, b.y.z, b.z.z, p.z])
		if not teintes.is_empty():
			var t := teintes[k]
			plein.append_array([t.r, t.g, t.b, t.a])
		if not donnees.is_empty():
			var d := donnees[k]
			plein.append_array([d.r, d.g, d.b, d.a])
	mm.buffer = plein
	return mm
