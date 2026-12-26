extends "res://scripts/cinematique.gd"
## La maison se souvient (fin de la quête 5) : devant le roi, elle se défait, puis se rebâtit poutre après poutre, brodée d'or
## (shaders/souvenir.gdshader). 1491, Adam et Ève au coin, la Révolution, le pignon coupé puis rendu. Moins d'une minute, qu'on
## peut passer. Une autre caméra que celle du roi : dans le casque, la scène se regarde au petit théâtre, comme le prologue.

signal finie

const MaisonAdam := preload("res://scripts/maison_adam.gd")
## Ce que la ville a mis à part, et qui s'efface pendant la scène.
const A_CACHER := ["Maison_Adam", "Maison_Adam_details", "Maison_Adam_figures", "Maison_Adam_lanternes"]
## Ce qu'elle raconte, et quand. Les dates viennent du dossier de l'Inventaire (outils/monuments/SOURCES.md).
const RECIT := [
	[1.2, "La Maison : « 1491. On a mis à bas la vieille maison du coin, et l'on a coupé des chênes. »"],
	[8.4, "La Maison : « Un étage. Puis un autre, un peu plus large. Puis un autre encore. »"],
	[14.0, "La Maison : « En bas, il n'y avait plus de place. Ils l'ont prise en haut. »"],
	[19.4, "La Maison : « Il restait du bois. Ils ont sculpté les voisins. »"],
	[23.6, "La Maison : « Adam et Ève gardaient le coin. La Révolution les a décrochés. Elle a laissé les pommes. »"],
	[32.6, "La Maison : « On m'a coupé le pignon. On me l'a rendu cent quarante ans plus tard. Je n'étais pas pressée. »"],
	[41.4, "La Maison : « Personne ne vous a attendu, Sire. Et personne ne vous a oublié. »"],
]
const CHANTIER := Vector2(6.4, 22.0)
const ADAM_ET_EVE := Vector2(23.2, 28.4)       # ils se brodent, ils s'en vont
const SANS_PIGNON := Vector2(33.4, 37.2)
const ECLAT := 46.0
const FIN_DU_SOUVENIR := 48.9

var air := "airs/souvenir"
var maison: Node3D
var _matiere: ShaderMaterial
var _croupe: MeshInstance3D
var _ancienne: MeshInstance3D
var _couple: Array[MeshInstance3D] = []
var _figures: Array[Node3D] = []
var _caches: Array[Node] = []
var _coups := 0.0
var _travelling: Tween


func _jouer() -> void:
	Sons.taire()
	_effacer_le_present()
	maison = Node3D.new()
	add_child(maison)
	_remonter(MaisonAdam.batir())
	_vieille_maison()
	_adam_et_eve()
	acteur.global_position = Relief.au_sol(_devant(-0.6, 12.4))
	acteur.rotation.y = atan2(MaisonAdam.VERS_PLACE.x, MaisonAdam.VERS_PLACE.y)
	acteur.visible = false
	_jouer_anim("repos")
	var calme := not Qualite.option("effets")
	_matiere.set_shader_parameter("envol", 0.0 if calme else 1.0)
	carte.text = "1491"
	_filmer(_devant(-4.6, 13.0) + Vector3(0, 1.7, 0), _devant(0.4, 0.0) + Vector3(0, 4.6, 0), 60.0, _devant(-4.0, 13.4) + Vector3(0, 1.8, 0), 6.0)
	for k in RECIT.size():
		if not await _a(RECIT[k][0]):
			return
		_dire(RECIT[k][1])
		match k:
			0:
				create_tween().tween_property(carte, "modulate:a", 0.0, 1.0).set_delay(1.0)
				_fondu(0.0, 1.4)
				Fils.mener(_ancienne, "defait", 3.6, 1.4)
				if not await _a(CHANTIER.x):
					return
				_ancienne.hide()
				# On recule et on lève les yeux à mesure qu'elle monte.
				_filmer(camera.global_position, regard, 60.0, _devant(1.5, 17.4) + Vector3(0, 2.6, 0), 13.0, _devant(0.1, 0.0) + Vector3(0, 9.4, 0))
				var tw := create_tween()
				tw.tween_method(_batir, 0.0, 1.0, CHANTIER.y - CHANTIER.x)
				Sons.jouer("tissage", -6.0)
			3:
				for f in _figures:
					f.visible = true
				Sons.jouer("planche_craque", -5.0)
			4:
				_matiere.set_shader_parameter("vitres", 0.22)
				_filmer(_coin(3.9, 0.55) + Vector3(0, 1.35, 0), _coin(0.2, 0.0) + Vector3(0, 1.75, 0), 50.0, _coin(4.5, -0.25) + Vector3(0, 1.55, 0), 9.0)
				for f in _couple:
					Fils.mener(f, "tisse", 2.0)
				Sons.jouer("tissage", -9.0)
				if not await _a(ADAM_ET_EVE.y):
					return
				for f in _couple:
					Fils.mener(f, "defait", 1.8)
				Sons.jouer("fil", -8.0)
			5:
				_matiere.set_shader_parameter("vitres", 1.0)
				_filmer(_devant(3.6, 17.5) + Vector3(0, 7.2, 0), _devant(0.0, 0.0) + Vector3(0, 13.6, 0), 46.0, _devant(1.2, 16.4) + Vector3(0, 8.4, 0), 9.0)
				if not await _a(SANS_PIGNON.x):
					return
				Sons.jouer("planche_tombe", -4.0)
				_mener_le_pignon(0.0, 1.0)
				if not await _a(SANS_PIGNON.y):
					return
				Sons.jouer("meuble_leve", -4.0)
				_mener_le_pignon(1.0, 1.6)
			6:
				acteur.visible = true
				_filmer(_devant(-0.1, 17.0) + Vector3(0, 1.8, 0), _devant(0.3, 0.0) + Vector3(0, 6.6, 0), 64.0, _devant(-0.3, 18.2) + Vector3(0, 2.1, 0), 7.0)
	if not await _a(ECLAT):
		return
	Sons.jouer("etoiles", -10.0)
	create_tween().tween_method(func(k: float) -> void: _matiere.set_shader_parameter("eclat", k), 0.0, 1.0, 1.5)
	if not await _a(ECLAT + 1.6):
		return
	_fondu(1.0, 1.2)
	if await _a(FIN_DU_SOUVENIR):
		terminer()


## Le présent s'en va : la vraie maison, l'interface, les personnages de bois, Pixel.
func _effacer_le_present() -> void:
	var ville: Node3D = principal.get("ville")
	for nom in A_CACHER:
		_cacher(ville.get_node_or_null(nom))
	for n in ville.find_children("Masure_adam", "MeshInstance3D", true, false):
		_cacher(n)
	_cacher(principal.get_node_or_null("Halos/MaisonAdam"))
	for nom in ["Vie", "Acteurs"]:        # la place se vide : ils ne sont pas encore nés
		_cacher(principal.get_node_or_null(nom))
	for n in principal.find_children("*", "CanvasLayer", true, false):
		if n != couche:
			_cacher(n)
	var h: Node3D = principal.get("histoire")
	if h:
		for id in h.pnj:
			if (h.pnj[id] as Node3D).global_position.distance_to(MaisonAdam.au_sol(MaisonAdam.COIN)) < 40.0:
				_cacher(h.pnj[id])
	for groupe in ["reperes", "maison_adam"]:
		for n in get_tree().get_nodes_in_group(groupe):
			_cacher(n)


func _cacher(n: Node) -> void:
	if n and n.get("visible") == true:
		_caches.append(n)
		n.set("visible", false)


# --- Le chantier ------------------------------------------------------------------------------------------------------

## Range les triangles par pièces de bois, et donne à chacune son tour et l'endroit d'où elle arrive.
func _remonter(m: RefCounted) -> void:
	_matiere = ShaderMaterial.new()
	_matiere.shader = preload("res://shaders/souvenir.gdshader")
	var place := Vector3(MaisonAdam.VERS_PLACE.x, 0, MaisonAdam.VERS_PLACE.y)
	var rue := Vector3(MaisonAdam.VERS_RUE.x, 0, MaisonAdam.VERS_RUE.y)
	for k in 2:
		var tas: RefCounted = m.t if k == 0 else m.fin
		var v: PackedVector3Array = tas.v
		var combien := v.size()
		var milieux := PackedFloat32Array()
		var venues := PackedFloat32Array()
		var uv := PackedVector2Array()
		milieux.resize(combien * 4)
		venues.resize(combien * 4)
		uv.resize(combien)
		var quoi := PackedByteArray()        # 1 : du grand pignon ; 2 : un grand versant
		quoi.resize(combien)
		for plage: Vector2i in m.du_pignon[k]:
			for j in range(plage.x, plage.y):
				quoi[j] = 1
		for plage: Vector2i in (m.des_versants if k == 0 else []):
			for j in range(plage.x, plage.y):
				quoi[j] = 2
		var debut := 0
		var coins := {}
		for i in range(0, combien + 3, 3):
			if i < combien and (i == debut or coins.has(v[i]) or coins.has(v[i + 1]) or coins.has(v[i + 2])):
				coins[v[i]] = true
				coins[v[i + 1]] = true
				coins[v[i + 2]] = true
				continue
			# Une pièce est finie : de `debut` à `i`.
			var milieu := Vector3.ZERO
			for j in range(debut, i):
				milieu += v[j]
			milieu /= maxi(i - debut, 1)
			var alea := fposmod(sin(milieu.dot(Vector3(12.9898, 78.233, 37.719))) * 43758.5453, 1.0)
			var autre := fposmod(alea * 91.7, 1.0)
			var haut := clampf((milieu.y - MaisonAdam.BASE) / 23.5, 0.0, 1.0)
			var tour := clampf(haut * 0.90 + alea * 0.055 + (0.045 if k == 1 else 0.0), 0.0, 1.0)
			var d_ou := (place if autre > 0.4 else rue) * (3.0 + 7.0 * alea) + Vector3((autre - 0.5) * 9.0, 1.5 + 5.5 * autre, (alea - 0.5) * 9.0)
			var tourne := (autre - 0.5) * 7.0
			for j in range(debut, i):
				var q := j * 4
				milieux[q] = milieu.x
				milieux[q + 1] = milieu.y
				milieux[q + 2] = milieu.z
				milieux[q + 3] = tour
				venues[q] = d_ou.x
				venues[q + 1] = d_ou.y
				venues[q + 2] = d_ou.z
				venues[q + 3] = tourne
				uv[j] = Vector2(quoi[j], 0.0)
			debut = i
			coins.clear()
			if i < combien:
				coins[v[i]] = true
				coins[v[i + 1]] = true
				coins[v[i + 2]] = true
		var tableaux := []
		tableaux.resize(Mesh.ARRAY_MAX)
		tableaux[Mesh.ARRAY_VERTEX] = v
		tableaux[Mesh.ARRAY_NORMAL] = tas.n
		tableaux[Mesh.ARRAY_COLOR] = tas.c
		tableaux[Mesh.ARRAY_TEX_UV] = uv
		tableaux[Mesh.ARRAY_TEX_UV2] = tas.uv2
		tableaux[Mesh.ARRAY_CUSTOM0] = milieux
		tableaux[Mesh.ARRAY_CUSTOM1] = venues
		var maille := ArrayMesh.new()
		maille.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, tableaux, [], {},
				Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
		var mi := MeshInstance3D.new()
		mi.mesh = maille
		mi.material_override = _matiere
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.extra_cull_margin = 12.0
		maison.add_child(mi)
	# Ce qu'on mit à la place du pignon : un simple pan d'ardoise.
	var pan := MaisonAdam.Tas.new()
	var g := _devant(-4.6, 0.5) + Vector3(0, MaisonAdam.COMBLE - 0.1, 0)
	var d := _devant(4.5, 0.5) + Vector3(0, MaisonAdam.COMBLE - 0.1, 0)
	var h := _devant(0.0, -3.4) + Vector3(0, MaisonAdam.FAITE, 0)
	var face := (d - g).cross(h - g).normalized()
	face *= signf(face.dot(place))
	pan.triangle(g, d, h, face, MaisonAdam.ARDOISE.lightened(0.06), place, place, Vector3.UP)
	_matiere.set_shader_parameter("croupe", Vector4(face.x, face.y, face.z, face.dot(g)))
	_croupe = MeshInstance3D.new()
	_croupe.mesh = pan.maillage(false)
	var ardoise := _matiere.duplicate() as ShaderMaterial
	ardoise.set_shader_parameter("chantier", 1.0)
	_croupe.material_override = ardoise
	_croupe.visible = false
	maison.add_child(_croupe)
	# Le sol de la parcelle, et les figures, qui viennent en dernier.
	var figures := load(MaisonAdam.FIGURES) as PackedScene if ResourceLoader.exists(MaisonAdam.FIGURES) else null
	if figures:
		var f := figures.instantiate() as Node3D
		maison.add_child(f)
		f.position = MaisonAdam.au_sol(MaisonAdam.COIN)
		_figures.append(f)
	for nom in MaisonAdam.BAVARDS:
		var modele := "adam_tricouillard" if nom == "tricouillard" else String(nom)
		if Perso.existe(modele):
			var b := Perso.creer(modele)
			maison.add_child(b)
			var ou := MaisonAdam.place(nom)
			b.position = ou[0]
			b.rotation.y = ou[1]
			_figures.append(b)
	var bois := ardoise.duplicate() as ShaderMaterial
	bois.set_shader_parameter("de_blender", true)
	for f in _figures:
		f.visible = false
		for mi: MeshInstance3D in f.find_children("*", "MeshInstance3D", true, false):
			mi.material_override = bois


func _batir(k: float) -> void:
	_matiere.set_shader_parameter("chantier", k)
	# Un coup de maillet, puis un autre : le chantier va bon train, puis se calme en approchant du faîte.
	if temps > _coups:
		_coups = temps + randf_range(0.16, 0.34) * (1.0 + k)
		Sons.jouer(["pas_bois", "meuble_pose", "planche_craque"].pick_random(), randf_range(-17.0, -10.0), randf_range(0.8, 1.25))


func _mener_le_pignon(vers: float, duree: float) -> void:
	_croupe.visible = true
	var tw := create_tween()
	tw.tween_property(_matiere, "shader_parameter/pignon", vers, duree).from(1.0 - vers)
	if vers > 0.5:
		tw.tween_callback(_croupe.hide)


# --- Ce qu'on brode par-dessus ----------------------------------------------------------------------------------------------

## La maison d'avant, dont on ne sait rien : une masure au fil d'or, qui se défait quand elle en parle.
func _vieille_maison() -> void:
	var e := Fils.Echeveau.new()
	var ligne := func(points: Array, teinte: Color, rang: float, large := 0.075) -> void:
		var trace := PackedVector3Array()
		for k in points.size() - 1:
			var a: Vector2 = points[k]
			var b: Vector2 = points[k + 1]
			var pas := maxi(int(a.distance_to(b) / 0.4), 2)
			for i in pas:
				var q := a.lerp(b, float(i) / pas)
				trace.append(Vector3(q.x, q.y + sin(q.x * 3.1 + rang * 9.0) * 0.03, 0.0))
		trace.append(Vector3(points[-1].x, points[-1].y, 0.0))
		e.fil(trace, teinte, large, rang)
	ligne.call([Vector2(-3.9, 0), Vector2(-3.8, 3.6), Vector2(-4.7, 3.3), Vector2(-0.2, 7.9), Vector2(4.6, 3.2), Vector2(3.7, 3.6), Vector2(3.9, 0), Vector2(-3.9, 0)], Fils.OR, 0.0, 0.10)
	ligne.call([Vector2(-3.8, 3.6), Vector2(3.7, 3.6)], Fils.OR, 0.1)
	for k in 9:        # le chaume
		var x := -3.3 + 0.8 * k
		var y := 7.4 - absf(x + 0.2) * 0.98
		ligne.call([Vector2(x, y), Vector2(x - 0.12, y - 0.75)], Fils.OR_PALE, 0.55 + 0.04 * k, 0.05)
	ligne.call([Vector2(-0.6, 0), Vector2(-0.6, 1.7), Vector2(0.0, 2.25), Vector2(0.6, 1.7), Vector2(0.6, 0)], Fils.ROUGE, 0.3)
	for cote in [-1.0, 1.0]:
		ligne.call([Vector2(cote * 2.3 - 0.5, 1.2), Vector2(cote * 2.3 - 0.5, 2.3), Vector2(cote * 2.3 + 0.5, 2.3), Vector2(cote * 2.3 + 0.5, 1.2), Vector2(cote * 2.3 - 0.5, 1.2)], Fils.BLEU.lightened(0.35), 0.35)
		ligne.call([Vector2(cote * 2.3, 1.2), Vector2(cote * 2.3, 2.3)], Fils.BLEU.lightened(0.35), 0.45, 0.05)
	ligne.call([Vector2(1.7, 5.9), Vector2(1.7, 7.8), Vector2(2.4, 7.8), Vector2(2.4, 5.3)], Fils.OR, 0.4)
	var fumee := []
	for k in 26:
		var a := k * 0.55
		fumee.append(Vector2(2.05 + 0.12 * k * 0.5 + sin(a) * (0.12 + 0.02 * k), 7.9 + 0.11 * k + cos(a) * 0.12))
	ligne.call(fumee, Fils.OR_PALE, 0.75, 0.045)
	_ancienne = Fils.objet(e, 0.02)
	maison.add_child(_ancienne)
	_ancienne.position = _devant(0.0, 0.7)
	_ancienne.rotation.y = atan2(MaisonAdam.VERS_PLACE.x, MaisonAdam.VERS_PLACE.y)


## Adam et Ève : deux silhouettes vêtues de feuilles, de part et d'autre du pommier, d'un trait de broderie.
func _adam_et_eve() -> void:
	for qui in 2:
		var cote := -1.0 if qui == 0 else 1.0
		var e := Fils.Echeveau.new()
		var trait_ := func(points: Array, teinte: Color, rang: float, large := 0.034) -> void:
			var c := Curve3D.new()
			for q: Vector2 in points:
				c.add_point(Vector3(q.x * cote, q.y, 0.0))
			var trace := PackedVector3Array()
			for i in c.point_count:
				var avant := c.get_point_position(maxi(i - 1, 0))
				var apres := c.get_point_position(mini(i + 1, c.point_count - 1))
				c.set_point_in(i, (avant - apres) / 6.0)
				c.set_point_out(i, (apres - avant) / 6.0)
			for q in c.tessellate(4, 3.0):
				trace.append(q)
			e.fil(trace, teinte, large, rang)
		var tete := []
		for i in 13:
			var a := TAU * i / 12.0
			tete.append(Vector2(sin(a) * 0.105, 1.60 + cos(a) * 0.135))
		trait_.call(tete, Fils.OR, 0.0)
		# Les cheveux : courts pour lui, longs pour elle.
		for i in (3 if qui == 0 else 6):
			var l := 0.10 if qui == 0 else 0.52
			trait_.call([Vector2(-0.09 + 0.02 * i, 1.70), Vector2(0.115 + 0.012 * i, 1.62), Vector2(0.13 + 0.014 * i, 1.62 - l)], Fils.OR_PALE if qui else Fils.ROUGE, 0.1 + 0.05 * i, 0.024)
		# Une robe de feuilles, des épaules aux genoux, puis les jambes.
		trait_.call([Vector2(-0.06, 1.46), Vector2(-0.24, 1.36), Vector2(-0.22, 1.00), Vector2(-0.31, 0.62), Vector2(0.0, 0.56), Vector2(0.31, 0.62), Vector2(0.22, 1.00), Vector2(0.24, 1.36), Vector2(0.06, 1.46)], Fils.VERT, 0.2)
		for rang in 5:
			for i in 5:
				var x := -0.18 + 0.09 * i + (0.045 if rang % 2 else 0.0)
				var y := 1.34 - 0.155 * rang
				trait_.call([Vector2(x, y), Vector2(x + 0.05, y - 0.07), Vector2(x, y - 0.15), Vector2(x - 0.05, y - 0.07), Vector2(x, y)], Fils.VERT, 0.3 + 0.1 * rang, 0.020)
		for x in [-0.11, 0.11]:
			trait_.call([Vector2(x, 0.58), Vector2(x * 1.05, 0.30), Vector2(x, 0.04), Vector2(x - 0.09, 0.0)], Fils.OR, 0.8)
		# Un bras vers l'arbre et sa pomme, l'autre sur la hanche.
		trait_.call([Vector2(-0.22, 1.34), Vector2(-0.42, 1.40), Vector2(-0.56, 1.62)], Fils.OR, 0.6)
		trait_.call([Vector2(0.23, 1.34), Vector2(0.38, 1.08), Vector2(0.21, 0.94)], Fils.OR, 0.65)
		if qui:
			var pomme := []
			for i in 11:
				var a := TAU * i / 10.0
				pomme.append(Vector2(-0.60 + sin(a) * 0.055, 1.69 + cos(a) * 0.055))
			trait_.call(pomme, Fils.ROUGE, 0.9, 0.045)
		var mi := Fils.objet(e, 0.004)
		(mi.material_override as ShaderMaterial).set_shader_parameter("tisse", 0.0)
		maison.add_child(mi)
		var mur := MaisonAdam.VERS_RUE if qui == 0 else MaisonAdam.VERS_PLACE
		var le_long: Vector2 = (MaisonAdam.NORD - MaisonAdam.COIN if qui == 0 else MaisonAdam.EST - MaisonAdam.COIN).normalized()
		mi.position = MaisonAdam.au_sol(MaisonAdam.COIN + le_long * 1.05 + mur * 0.62, 0.42)
		mi.rotation.y = atan2(mur.x, mur.y)
		mi.scale = Vector3.ONE * 1.12
		_couple.append(mi)


# --- La caméra -----------------------------------------------------------------------------------------------------------------

## Un point devant la façade de la place : `x` vers sa droite, `z` vers la place, au niveau du sol de la maison.
func _devant(x: float, z: float) -> Vector3:
	var droite := Vector2(MaisonAdam.VERS_PLACE.y, -MaisonAdam.VERS_PLACE.x)
	return MaisonAdam.au_sol((MaisonAdam.COIN + MaisonAdam.EST) * 0.5 + droite * x + MaisonAdam.VERS_PLACE * z)


## Un point dans l'angle, à `loin` mètres de l'arbre ; `cote` : plus vers la place, ou plus vers la rue.
func _coin(loin: float, cote: float) -> Vector3:
	var d := (MaisonAdam.VERS_PLACE + MaisonAdam.VERS_RUE).normalized()
	return MaisonAdam.au_sol(MaisonAdam.COIN + d * loin + Vector2(d.y, -d.x) * cote)


## De `de` à `vers` en `duree` secondes, l'œil sur `cible` (puis sur `ensuite`, s'il y en a un). En effets réduits, la caméra est
## tout de suite à l'arrivée et n'en bouge plus.
func _filmer(de: Vector3, cible: Vector3, champ: float, vers: Vector3, duree: float, ensuite := Vector3.INF) -> void:
	if _travelling:
		_travelling.kill()
	if not ensuite.is_finite():
		ensuite = cible
	camera.fov = champ
	if not Qualite.option("effets"):
		camera.global_position = vers
		regard = ensuite
		return
	camera.global_position = de
	regard = cible
	_travelling = create_tween().set_parallel().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_travelling.tween_property(camera, "global_position", vers, duree)
	_travelling.tween_property(self, "regard", ensuite, duree)


func terminer() -> void:
	if fini:
		return
	fini = true
	if temps < FIN_DU_SOUVENIR - 0.5:
		Sons.taire()
	for n in _caches:
		if is_instance_valid(n):
			n.set("visible", true)
	joueur.velocity = Vector3.ZERO
	joueur.visible = true
	joueur.process_mode = Node.PROCESS_MODE_INHERIT
	(joueur.get("camera") as Camera3D).current = true
	principal.montrer_interface(true)
	name = "Cinematique_finie"        # la ville reprend tout de suite
	finie.emit()
	queue_free()
