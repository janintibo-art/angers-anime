extends "res://scripts/petit_jeu.gd"
## La chasse royale : du Ralliement au Port-Ligny, quatre cent quatre-vingts mètres de collecteurs dans une baignoire de 1909,
## sur l'eau de trois vannes ouvertes ensemble. On penche à gauche, on penche à droite, on ramasse les canards, et l'on pousse
## le Gras devant soi. On ne peut pas perdre. Rejouée, elle ne sert qu'à battre son record.
##
## Tout se calcule le long d'une seule ligne, les galeries bout à bout : `s`, les mètres depuis le départ, et `x`, l'écart au
## milieu (à droite, c'est plus). Aucune physique : l'eau et la baignoire vont où la ligne les mène.

const Objets := preload("res://scripts/objets_dessous.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
## Les galeries, dans l'ordre, et le sens où l'on y passe.
const TRAJET := [["g_chaussee", -1], ["g_baudriere", 1], ["g_baudriere_bas", 1], ["g_ligny", 1]]
const DEMI := {"collecteur": 1.75}
## La place qu'elle prend de chaque côté du milieu.
const FLANC := 0.62
const ALLURE := 8.6
const DE_COTE := 3.6
const NERF := 11.0
const NIVEAU := 0.34
## Combien de canards, et combien de dorés parmi eux. Un doré vaut cinq.
const CANARDS := 38
const DORE := 5
## Où le roi est assis, dans la baignoire, et de combien son modèle descend.
const SIEGE := Vector3(0, 0.20, 0.30)
const BAISSE := 0.33
## À quelle distance devant lui le Gras fuit, une fois décollé.
const FUITE := 6.4

signal passee_devant_la_cour

var dessous: Node3D
## Le bouchon est encore là : la première fois seulement.
var avec_le_gras := true
var pris := 0
var _axe := PackedVector3Array()
var _cumul := PackedFloat32Array()
var _virages := PackedFloat32Array()
var _echelles := []            # [s, écart de l'échelle, demi-longueur du détour]
var _s := 2.4
var _x := 0.0
var _vx := 0.0
var _v := 0.0
var _penche := 0.0
var _bosse := 0.0
var _oeil_x := 0.0
var _boite: Node3D
var _eau: ShaderMaterial
var _gras: Node3D
var _gras_s := -1.0            # où l'attend le Gras ; après le choc, où il est
var _gras_x := 0.0
var _gras_parti := false
var _prochain := 0.0
var _troupe := []              # les canards et ce qui tombe du Gras : [noeud, s, x, sorte, phase]
var _a_bord := []
var _compte: Label
var _dit := {}
var _bruit: AudioStreamPlayer3D
var _fin := -1.0
var _cour := INF
var _saut := 0.0
var _front := 7.5              # où commence l'eau, devant lui
var _pousse := 0.0             # combien de temps il a penché : après deux secondes, il a compris


## La ligne : les galeries bout à bout, adoucies là où elles se croisent.
func _tracer() -> void:
	var brut := PackedVector3Array()
	for t: Array in TRAJET:
		var long: float = dessous.longueur(t[0])
		var n := int(long)
		for k in n:
			var s := long * float(k) / n
			brut.append(dessous.au_long(t[0], s if t[1] > 0 else long - s)[0])
		if t[0] == "g_baudriere":
			_cour = brut.size()
		if t[0] == "g_baudriere_bas" and avec_le_gras:
			_gras_s = brut.size() - long + 25.0
	brut.append(dessous.au_long("g_ligny", dessous.longueur("g_ligny"))[0])
	for tour in 14:
		var avant := brut.duplicate()
		for k in range(1, brut.size() - 1):
			brut[k] = avant[k - 1] * 0.25 + avant[k] * 0.5 + avant[k + 1] * 0.25
	_axe = brut
	var s := 0.0
	for k in _axe.size():
		if k > 0:
			s += _axe[k].distance_to(_axe[k - 1])
		_cumul.append(s)
	for k in _axe.size():
		var a := _axe[maxi(k - 2, 0)]
		var b := _axe[mini(k + 2, _axe.size() - 1)]
		var u := Vector2(_axe[k].x - a.x, _axe[k].z - a.z)
		var v := Vector2(b.x - _axe[k].x, b.z - _axe[k].z)
		_virages.append(0.0 if u.length() < 0.1 or v.length() < 0.1 else u.angle_to(v) / maxf((u.length() + v.length()) * 0.5, 0.5))
	# L'échelle de fer, au milieu de chaque regard : on passe à côté.
	for id in ["ralliement", "oisellerie", "baudriere", "poissonnerie", "port"]:
		var e: Vector3 = dessous.pied(id)
		var mieux := 0
		for k in _axe.size():
			if Vector2(_axe[k].x - e.x, _axe[k].z - e.z).length() < Vector2(_axe[mieux].x - e.x, _axe[mieux].z - e.z).length():
				mieux = k
		_echelles.append([_cumul[mieux], (e - _axe[mieux]).dot(_droite(_cumul[mieux]))])


## Le point de la ligne à `s`, et sa direction à plat.
func _ou(s: float) -> Vector3:
	var k := clampi(_cumul.bsearch(s) - 1, 0, _axe.size() - 2)
	return _axe[k].lerp(_axe[k + 1], clampf((s - _cumul[k]) / maxf(_cumul[k + 1] - _cumul[k], 0.001), 0.0, 1.0))


func _vers(s: float) -> Vector3:
	var d := _ou(minf(s + 0.8, _cumul[-1])) - _ou(maxf(s - 0.8, 0.0))
	d.y = 0.0
	return d.normalized()


func _droite(s: float) -> Vector3:
	return _vers(s).cross(Vector3.UP).normalized()


func _virage(s: float) -> float:
	return _virages[clampi(_cumul.bsearch(s) - 1, 0, _virages.size() - 1)]


## Jusqu'où l'on peut s'écarter à gauche et à droite : les murs, et l'échelle des regards.
func _bornes(s: float, flanc := FLANC) -> Vector2:
	var l := Vector2(-1.75 + flanc, 1.75 - flanc)
	for e: Array in _echelles:
		var pres := 1.0 - smoothstep(1.6, 5.0, absf(s - float(e[0])))
		if pres <= 0.0:
			continue
		if float(e[1]) >= 0.0:
			l.y = lerpf(l.y, minf(l.y, float(e[1]) - 0.42 - flanc), pres)
			l.x = lerpf(l.x, minf(l.x, l.y - 0.5), pres)
		else:
			l.x = lerpf(l.x, maxf(l.x, float(e[1]) + 0.42 + flanc), pres)
			l.y = lerpf(l.y, maxf(l.y, l.x + 0.5), pres)
	return l


func batir() -> void:
	_tracer()
	oeil.far = 160.0
	_boite = Node3D.new()
	_boite.name = "Nacelle"
	piece.add_child(_boite)
	_boite.add_child(Objets.objet("nacelle"))
	_eau = ShaderMaterial.new()
	_eau.shader = preload("res://shaders/crue.gdshader")
	_eau.set_shader_parameter("niveau", NIVEAU)
	var ruban := MeshInstance3D.new()
	ruban.name = "Crue"
	ruban.mesh = _ruban()
	ruban.material_override = _eau
	ruban.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ruban.extra_cull_margin = 1.0
	_boite.add_sibling(ruban)
	ruban.global_transform = Transform3D()
	if avec_le_gras:
		_gras = Node3D.new()
		_gras.add_child(Objets.objet("gras"))
		_gras.add_child(Objets.objet("gras_dort"))
		_gras.add_child(Objets.objet("gras_eveil"))
		(_gras.get_child(2) as Node3D).visible = false
		_boite.add_sibling(_gras)
	_semer()
	_bruit = Sons.attacher("crue", _boite, 9.0)
	var cadre := HBoxContainer.new()
	cadre.add_theme_constant_override("separation", 10)
	var d := Canard.new()
	d.custom_minimum_size = Vector2(56, 48)
	cadre.add_child(d)
	_compte = Label.new()
	Apparence.sur_l_image(_compte, 34)
	_compte.text = "0"
	cadre.add_child(_compte)
	var m := Tactile.marges()
	cadre.position = Vector2(34.0 + m.x, 24.0)
	add_child(cadre)
	if Tactile.actif():
		for sens in [-1.0, 1.0]:
			var f := Fleche.new()
			f.sens = sens
			f.jeu = self
			f.anchor_left = 0.0 if sens < 0.0 else 1.0
			f.anchor_right = f.anchor_left
			f.anchor_top = 1.0
			f.anchor_bottom = 1.0
			f.position = Vector2(76.0 + m.x if sens < 0.0 else -76.0 - m.y, -150.0)
			add_child(f)


## Le ruban d'eau : une bande de sept points de large, qui s'élargit dans les regards.
func _ruban() -> ArrayMesh:
	var sommets := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var normales := PackedVector3Array()
	var tris := PackedInt32Array()
	var n := int(_cumul[-1] / 0.7)
	const L := 7
	for i in n + 1:
		var s := _cumul[-1] * float(i) / n
		var o := _ou(s)
		var r := _droite(s)
		var demi := 1.78
		for id in ["ralliement", "oisellerie", "baudriere", "poissonnerie", "port"]:
			var f: Dictionary = dessous.plan()["regards"][id]
			var loin := Vector2(o.x - float(f["x"]), o.z - float(f["z"])).length()
			if loin < float(f["rayon"]):
				demi = maxf(demi, sqrt(float(f["rayon"]) * float(f["rayon"]) - loin * loin))
		for j in L:
			var u := lerpf(-demi, demi, float(j) / (L - 1))
			sommets.append(o + r * u)
			uv.append(Vector2(u, s))
			uv2.append(Vector2(demi, 0))
			normales.append(Vector3.UP)
		if i > 0:
			for j in L - 1:
				var a := (i - 1) * L + j
				tris.append_array([a, a + 1, a + L + 1, a, a + L + 1, a + L])
	var t := []
	t.resize(Mesh.ARRAY_MAX)
	t[Mesh.ARRAY_VERTEX] = sommets
	t[Mesh.ARRAY_NORMAL] = normales
	t[Mesh.ARRAY_TEX_UV] = uv
	t[Mesh.ARRAY_TEX_UV2] = uv2
	t[Mesh.ARRAY_INDEX] = tris
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, t)
	return am


## Les canards vont par petites familles, en ligne ou en biais ; de loin en loin, un doré.
func _semer() -> void:
	var s := 20.0
	var i := 0
	var alea := RandomNumberGenerator.new()
	alea.randomize()
	while i < CANARDS and s < _cumul[-1] - 12.0:
		var file := alea.randi_range(2, 4)
		var x := alea.randf_range(-1.0, 1.0)
		var biais := alea.randf_range(-0.42, 0.42)
		for k in file:
			if i >= CANARDS:
				break
			var roi := i % 9 == 7
			_poser_un_canard(s + 2.3 * k, x + biais * k, roi)
			i += 1
		s += 2.3 * file + (_cumul[-1] - 40.0 - CANARDS * 2.3) / (CANARDS / 3.0) * alea.randf_range(0.85, 1.12)


func _poser_un_canard(s: float, x: float, roi: bool) -> void:
	if avec_le_gras and absf(s - _gras_s) < 6.0:
		s += 12.0
	var b := _bornes(s, 0.34)
	var n := Objets.objet("canard_roi" if roi else "canard")
	n.scale = Vector3.ONE * 1.35
	piece.add_child(n)
	_troupe.append([n, s, clampf(x, b.x, b.y), "roi" if roi else "canard", randf() * TAU])


func commencer() -> void:
	consigne("Q et D, ou les flèches : pencher la baignoire", "Appuyez à gauche ou à droite pour pencher")
	joueur().call("asseoir", _ou(_s), 0.0, joueur().global_position, "assis", BAISSE)
	dessous.lanterne.confier(_boite, Vector3(0.15, 1.66, 0.30))
	_placer(0.0)
	_cadrer(1.0)
	_repliques = [{"a": 0.8, "l": "depart"}]
	if _bruit:
		_bruit.play()


func joueur() -> CharacterBody3D:
	return logis.joueur


## Une phrase criée en route : « Nom : « … » », ou le narrateur.
func dire(r: Dictionary) -> void:
	_crier(Repliques.tirer("nacelle/" + String(r["l"]), dessous.textes()["nacelle"][r["l"]]))


func _crier(phrase: String) -> void:
	if phrase == "":
		return
	_mots.text = phrase
	_voile.size = Vector2(_mots.get_theme_font("font").get_string_size(phrase, HORIZONTAL_ALIGNMENT_LEFT, -1, _mots.get_theme_font_size("font_size")).x + 150.0, 62.0)
	_voile.position = (_mots.size - _voile.size) * 0.5
	_voile.show()
	_reste = 1.8 + phrase.length() / 18.0
	Sons.dire_annonce(phrase)


func _une_fois(cle: String) -> void:
	if not _dit.has(cle):
		_dit[cle] = true
		dire({"l": cle})


# --- La descente --------------------------------------------------------------------------------------------------------------

func jouer(delta: float) -> void:
	if _fin >= 0.0:
		_fin += delta
		if _fin > 1.0:
			finir(pris)
		_v = move_toward(_v, 0.0, delta * 7.0)
	else:
		var pente := (_ou(_s).y - _ou(minf(_s + 6.0, _cumul[-1])).y) / 6.0
		_v = move_toward(_v, ALLURE * smoothstep(0.0, 2.6, temps) * (1.0 + clampf(pente * 2.2, -0.1, 0.35)), delta * 5.0)
	_s = minf(_s + _v * delta, _cumul[-1])
	# Les virages la jettent dehors ; le roi penche dedans.
	var b := _bornes(_s)
	_vx = move_toward(_vx, penche() * DE_COTE + _virage(_s) * _v * _v * -0.16, NERF * delta)
	_x += _vx * delta
	if _x < b.x or _x > b.y:
		var choc := absf(_vx)
		_x = clampf(_x, b.x, b.y)
		if choc > 1.6 and _bosse <= 0.0:
			_bosse = 0.5
			_v *= 0.82
			Sons.jouer("logis_choc", -8.0, randf_range(1.2, 1.5))
		_vx *= -0.25
	_bosse = maxf(_bosse - delta, 0.0)
	_saut = maxf(_saut - delta, 0.0)
	_penche = lerpf(_penche, clampf(_vx / DE_COTE, -1.0, 1.0), 1.0 - exp(-7.0 * delta))
	# L'eau court devant, et le Gras la retient tant qu'il n'a pas cédé.
	var loin := 7.5 + 19.0 * smoothstep(0.0, 2.6, temps) + 1.2 * sin(temps * 1.7)
	var barre := _gras_s - 0.9 - _s if _gras and not _gras_parti else INF
	_front = _s + (minf(loin, maxf(barre, 1.0)) if barre < loin else move_toward(_front - _s + _v * delta * float(_gras_parti), loin, delta * 14.0))
	_eau.set_shader_parameter("front", _front)
	_eau.set_shader_parameter("repli", _s - 14.0)
	_pousse += delta * absf(penche())
	if _pousse > 2.0 and _consigne.text != "":
		consigne("", "")
	_placer(delta)
	_cadrer(1.0 - exp(-6.0 * delta))
	_ramasser()
	_le_gras(delta)
	if _bruit:
		_bruit.pitch_scale = 0.86 + 0.02 * _v
	if _s > _cour - 16.0 and not _dit.has("cour"):
		_une_fois("cour")
		passee_devant_la_cour.emit()
	if _s >= _cumul[-1] - 3.2 and _fin < 0.0:
		_fin = 0.0
		consigne("", "")
		Sons.jouer("logis_vague", -2.0, 0.8)


func _placer(delta: float) -> void:
	var vers := _vers(_s)
	var lacet := atan2(-vers.x, -vers.z) - _vx * 0.10
	var avant := _ou(minf(_s + 1.2, _cumul[-1])).y
	var arriere := _ou(maxf(_s - 1.2, 0.0)).y
	var tangage := atan2(avant - arriere, 2.4) + 0.035 * sin(temps * 4.3) * minf(_v / 4.0, 1.0)
	var o := _ou(_s) + _droite(_s) * _x
	o.y += NIVEAU - 0.16 + 0.035 * sin(temps * 5.1) + 0.30 * sin(PI * _saut / 0.45) * float(_saut > 0.0)
	_boite.global_transform = Transform3D(Basis(Vector3.UP, lacet) * Basis(Vector3.RIGHT, tangage) * Basis(Vector3.FORWARD, _penche * 0.24 + 0.03 * sin(temps * 3.1)), o)
	var j := joueur()
	j.global_position = o
	(j.get("corps_visuel") as Node3D).global_transform = _boite.global_transform * Transform3D(Basis(Vector3.FORWARD, _penche * 0.16), SIEGE - Vector3(0, BAISSE, 0))
	for k in _troupe.size():
		var c: Array = _troupe[k]
		var n: Node3D = c[0]
		var loin: float = float(c[1]) - _s
		n.visible = loin > -3.0 and loin < 48.0
		if not n.visible:
			continue
		var d := _vers(c[1])
		n.global_position = _ou(c[1]) + _droite(c[1]) * float(c[2]) + Vector3(0, (NIVEAU - 0.06 + 0.05 * sin(temps * 4.0 + float(c[4]))) * smoothstep(-0.2, 2.2, _front - float(c[1])), 0)
		n.global_basis = (Basis(Vector3.UP, atan2(-d.x, -d.z) + 0.6 * sin(temps * 0.9 + float(c[4]))) * Basis(Vector3.FORWARD, 0.16 * sin(temps * 3.3 + float(c[4])))).scaled(n.scale)
	for k in _a_bord.size():
		(_a_bord[k] as Node3D).rotation.z = 0.10 * sin(temps * 6.0 + k * 1.7)
	if delta > 0.0:
		dessous.lanterne.eclairer_d_ici()


## Derrière lui, un peu au-dessus, sous la voûte. Elle glisse de côté avec lui et ne se couche jamais dans les virages.
func _cadrer(vite: float) -> void:
	var recul := 4.1
	var sc := maxf(_s - recul, 0.0)
	var b := _bornes(sc, 0.45)
	_oeil_x = lerpf(_oeil_x, clampf(_x * 0.72, b.x, b.y), vite)
	var ici := _ou(sc) + _droite(sc) * _oeil_x + Vector3(0, 2.10, 0) - _vers(sc) * maxf(recul - _s, 0.0)
	var la := _ou(minf(_s + 4.0, _cumul[-1])) + _droite(minf(_s + 4.0, _cumul[-1])) * _x * 0.45 + Vector3(0, 1.02, 0)
	oeil.fov = 64.0 + 0.8 * _v
	oeil.look_at_from_position(ici, la)


# --- Ce que l'on attrape --------------------------------------------------------------------------------------------------------

func _ramasser() -> void:
	for c: Array in _troupe.duplicate():
		if absf(float(c[1]) - _s) > 0.95 or absf(float(c[2]) - _x) > (0.78 if c[3] != "reste" else 0.62):
			continue
		_troupe.erase(c)
		var n: Node3D = c[0]
		if c[3] == "reste":
			n.queue_free()
			_v *= 0.55
			_saut = 0.45
			Sons.jouer("glop", -3.0, randf_range(1.1, 1.4))
			_perdre_un_canard()
			continue
		pris += DORE if c[3] == "roi" else 1
		_compte.text = str(pris)
		_faire_sauter(_compte)
		Sons.jouer("canard", -3.0, randf_range(0.92, 1.12) if c[3] != "roi" else 0.78)
		if c[3] == "roi":
			Sons.jouer("jingle_objet", -8.0)
			_une_fois("canard_roi")
		_monter_a_bord(n)


## Les canards ramassés s'assoient sur le bord de la baignoire. Il y a seize places ; les autres suivent à la nage, on suppose.
func _monter_a_bord(n: Node3D) -> void:
	var k := _a_bord.size()
	if k >= 16:
		n.queue_free()
		return
	n.reparent(_boite)
	var a := TAU * (float((k * 7) % 16) + 0.5) / 16.0
	var place := Vector3(0.40 * sin(a), 0.545, 0.88 * cos(a) + 0.02)
	n.rotation = Vector3(0, a + PI, 0)
	n.scale = Vector3.ONE * 0.92
	var tw := n.create_tween()
	tw.tween_property(n, "position", place + Vector3(0, 0.45, 0), 0.13)
	tw.tween_property(n, "position", place, 0.12)
	_a_bord.append(n)


func _perdre_un_canard() -> void:
	if pris <= 0:
		return
	pris -= 1
	_compte.text = str(pris)
	if not _a_bord.is_empty():
		(_a_bord.pop_back() as Node3D).queue_free()


func _faire_sauter(l: Control) -> void:
	l.pivot_offset = l.size * 0.5
	l.scale = Vector2.ONE * 1.45
	l.create_tween().tween_property(l, "scale", Vector2.ONE, 0.22)


# --- Le Gras ---------------------------------------------------------------------------------------------------------------------

func _le_gras(delta: float) -> void:
	if _gras == null:
		return
	var loin := _gras_s - _s
	if not _gras_parti:
		_gras.visible = loin < 60.0
		if loin < 34.0:
			(_gras.get_child(1) as Node3D).visible = false
			(_gras.get_child(2) as Node3D).visible = true
			_une_fois("bouchon")
		if loin < 1.7:
			_gras_parti = true
			_v *= 0.35
			_saut = 0.45
			_mots.text = ""
			_une_fois("choc")
			_repliques.append({"a": temps + 2.2, "l": "pousse"})
			Sons.jouer("gras", 0.0)
			_prochain = temps + 3.0
	else:
		# Il fuit devant, il cogne d'un mur à l'autre, et il en laisse un peu partout.
		_gras_s = move_toward(_gras_s, minf(_s + FUITE, _cumul[-1] - 1.0), delta * (_v + 3.5))
		_gras_x = 0.55 * sin(temps * 1.9)
		if temps > _prochain and _s < _cumul[-1] - 26.0:
			_prochain = temps + randf_range(1.7, 2.6)
			var b := _bornes(_gras_s, 0.4)
			var n := Objets.objet("gras")
			n.scale = Vector3.ONE * 0.24
			piece.add_child(n)
			_troupe.append([n, _gras_s, clampf(_gras_x * 1.8, b.x, b.y), "reste", randf() * TAU])
	var fait := clampf((_gras_s - _cour) / 200.0, 0.0, 1.0) if _gras_parti else 0.0
	var k := lerpf(0.74, 0.52, fait) if _gras_parti else 1.0
	var mou := 0.07 * sin(temps * 8.0) if _gras_parti else 0.015 * sin(temps * 1.6)
	var d := -_vers(_gras_s)
	var o := _ou(_gras_s) + _droite(_gras_s) * _gras_x + Vector3(0, 0.12 * absf(sin(temps * 4.0)) if _gras_parti else 0.0, 0)
	_gras.global_transform = Transform3D((Basis(Vector3.UP, atan2(d.x, d.z) + (0.35 * sin(temps * 2.7) if _gras_parti else 0.0)) * Basis(Vector3.FORWARD, 0.16 * sin(temps * 3.8) if _gras_parti else 0.0)).scaled_local(Vector3(k * (1.0 + mou), k * (1.0 - mou), k * (1.0 + mou))), o)


## Le voile est tombé : on range tout, et le roi retrouve ses jambes.
func ranger() -> void:
	for c: Array in _troupe:
		(c[0] as Node3D).queue_free()
	_troupe.clear()
	for n in [_boite, _boite.get_parent().get_node_or_null("Crue"), _gras]:
		if n:
			(n as Node3D).queue_free()
	var j := joueur()
	(j.get("corps_visuel") as Node3D).transform = Transform3D()
	j.call("se_lever", false)
	dessous.lanterne.reprendre()


## Un canard, en quatre coups de pinceau, à côté du compte.
class Canard extends Control:
	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var encre := Color("2a2040")
		for e in [[encre, 3.0], [Color("f8d232"), 0.0]]:
			var g: float = e[1]
			draw_circle(Vector2(26, 31), 14.0 + g, e[0])
			draw_circle(Vector2(14, 29), 9.0 + g, e[0])
			draw_circle(Vector2(38, 15), 10.0 + g, e[0])
		draw_colored_polygon(PackedVector2Array([Vector2(46, 13), Vector2(56, 16), Vector2(46, 20)]), Color("f08a2e"))
		draw_circle(Vector2(40, 13), 2.2, encre)


## La flèche sous le pouce, sur un téléphone.
class Fleche extends Control:
	var sens := 1.0
	var jeu: CanvasLayer

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _process(_delta: float) -> void:
		queue_redraw()

	func _draw() -> void:
		var pris: float = maxf(jeu.penche() * sens, 0.0)
		draw_circle(Vector2.ZERO, 56.0, Color(0.10, 0.07, 0.18, 0.30 + 0.25 * pris))
		var p := PackedVector2Array([Vector2(26, 0) * sens, Vector2(-16 * sens, -26), Vector2(-6 * sens, 0), Vector2(-16 * sens, 26)])
		draw_colored_polygon(p, Color(1, 0.96, 0.86, 0.55 + 0.45 * pris))
