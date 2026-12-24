extends RefCounted
## Les fils de tapisserie, qui relient les siècles : de longs rubans qui se tissent et se défont (shaders/fils.gdshader).
## Un portail en ogive, un cocon autour du roi, la colonne d'or qui marque un lieu. Rien ne clignote, rien ne bouge la
## caméra : en « effets réduits », ils apparaissent et s'effacent simplement.

const Qualite := preload("res://scripts/qualite.gd")
const Sons := preload("res://scripts/sons.gd")
const OR := Color("eac25c")
const OR_PALE := Color("f7e2a0")
const ROUGE := Color("b8323f")
const BLEU := Color("33589e")
const VERT := Color("5f8f58")
const CYAN := Color("5ad2da")
const MAGENTA := Color("dc5aa2")


## Des fils rassemblés en un seul maillage.
class Echeveau:
	var _v := PackedVector3Array()
	var _n := PackedVector3Array()
	var _uv := PackedVector2Array()
	var _uv2 := PackedVector2Array()
	var _c := PackedColorArray()
	var _i := PackedInt32Array()

	## `depart` : de 0 (se tisse en premier) à 1 (en dernier).
	func fil(trace: PackedVector3Array, teinte: Color, largeur: float, depart: float) -> void:
		var n := trace.size()
		var base := _v.size()
		for k in n:
			var sens := (trace[mini(k + 1, n - 1)] - trace[maxi(k - 1, 0)]).normalized()
			for cote in 2:
				_v.append(trace[k])
				_n.append(sens)
				_uv.append(Vector2(float(k) / (n - 1), cote))
				_uv2.append(Vector2(largeur, depart))
				_c.append(teinte)
			if k < n - 1:
				var a := base + k * 2
				_i.append_array([a, a + 1, a + 2, a + 1, a + 3, a + 2])

	func maillage() -> ArrayMesh:
		var t := []
		t.resize(Mesh.ARRAY_MAX)
		t[Mesh.ARRAY_VERTEX] = _v
		t[Mesh.ARRAY_NORMAL] = _n
		t[Mesh.ARRAY_TEX_UV] = _uv
		t[Mesh.ARRAY_TEX_UV2] = _uv2
		t[Mesh.ARRAY_COLOR] = _c
		t[Mesh.ARRAY_INDEX] = _i
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, t)
		return m


static func objet(e: Echeveau, souffle := 0.015) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = e.maillage()
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/fils.gdshader")
	m.set_shader_parameter("souffle", souffle)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = 0.3
	return mi


## Tisse (`tisse` de 0 à 1) ou défait (`defait` de 0 à 1) en `duree` secondes.
static func mener(mi: MeshInstance3D, reglage: String, duree: float, attente := 0.0) -> Tween:
	var mat := mi.material_override as ShaderMaterial
	mat.set_shader_parameter(reglage, 0.0)
	var tw := mi.create_tween()
	if attente > 0.0:
		tw.tween_interval(attente)
	tw.tween_property(mat, "shader_parameter/" + reglage, 1.0, duree).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	return tw


# --- La colonne qui marque un lieu -------------------------------------------------------------------

## Six fils d'or, de rouge et de bleu qui montent en s'enroulant.
static func colonne(haut := 13.0) -> MeshInstance3D:
	var e := Echeveau.new()
	for k in 6:
		var trace := PackedVector3Array()
		for i in 61:
			var t := i / 60.0
			var a := TAU * (k / 6.0 + t * 2.2)
			var r := lerpf(0.62, 0.16, smoothstep(0.0, 1.0, t)) + 0.05 * sin(t * 19.0 + k)
			trace.append(Vector3(cos(a) * r, t * haut + 0.05, sin(a) * r))
		e.fil(trace, [OR, ROUGE, OR, OR_PALE, BLEU, OR][k], 0.075, k / 6.0)
	var mi := objet(e, 0.03)
	var m := mi.material_override as ShaderMaterial
	m.set_shader_parameter("pointe", 1.0)
	m.set_shader_parameter("perle", 0.9)
	m.set_shader_parameter("mince", 0.0024)
	return mi


# --- Le cocon : les fils sortent des tentures et enveloppent quelqu'un -------------------------------------

## `sources` : d'où partent les fils ; `pied` : les pieds de celui qu'ils entourent. Tout est dans le même repère.
static func cocon(sources: PackedVector3Array, pied: Vector3, haut := 1.95) -> MeshInstance3D:
	var e := Echeveau.new()
	var alea := RandomNumberGenerator.new()
	alea.seed = 1456
	var teintes := [OR, ROUGE, OR, BLEU, CYAN, OR, MAGENTA, OR_PALE]
	for k in sources.size():
		var depuis := sources[k]
		var h := haut * (0.06 + 0.90 * fposmod(k * 0.382, 1.0))
		var vers := depuis - pied
		var a0 := atan2(vers.z, vers.x) + alea.randf_range(-0.5, 0.5)
		var r := alea.randf_range(0.46, 0.60)
		var arrivee := pied + Vector3(cos(a0) * r, h, sin(a0) * r)
		var tangente := Vector3(-sin(a0), 0, cos(a0))
		var trace := PackedVector3Array()
		# Un grand arc depuis la tenture…
		var p1 := depuis + (arrivee - depuis) * 0.35 + Vector3(0, alea.randf_range(0.2, 0.9), 0)
		var p2 := arrivee - tangente * alea.randf_range(0.8, 1.6) + Vector3(0, alea.randf_range(-0.2, 0.3), 0)
		for i in 30:
			var t := i / 30.0
			var u := 1.0 - t
			trace.append(depuis * u * u * u + p1 * 3.0 * u * u * t + p2 * 3.0 * u * t * t + arrivee * t * t * t)
		# … puis deux tours et demi autour de lui.
		for i in 51:
			var t := i / 50.0
			var a := a0 + TAU * 2.5 * t
			var rayon := r * (1.0 - 0.18 * t)
			trace.append(pied + Vector3(cos(a) * rayon, clampf(h + 0.34 * t * (1.0 if k % 2 == 0 else -1.0), 0.05, haut), sin(a) * rayon))
		e.fil(trace, teintes[k % teintes.size()], alea.randf_range(0.022, 0.038), float(k) / sources.size())
	return objet(e, 0.02)


# --- Des fils qui retiennent quelqu'un --------------------------------------------------------------------------

## Noués d'un côté à un point du décor, de l'autre à un os de celui qui s'en va : ils se tendent, puis lâchent l'un après l'autre.
class Amarres extends Node3D:
	var _fils: Array[Dictionary] = []

	func nouer(ici: Vector3, squelette: Skeleton3D, os: String, teinte: Color) -> void:
		var trace := PackedVector3Array()
		for i in 9:
			trace.append(Vector3(0, 0, -i / 8.0))
		var e := Echeveau.new()
		e.fil(trace, teinte, 0.032, 0.0)
		var mi: MeshInstance3D = load("res://scripts/fils.gd").objet(e, 0.004)
		add_child(mi)
		var f := {"fil": mi, "ici": ici, "squelette": squelette, "os": squelette.find_bone(os), "part": 1.0}
		_fils.append(f)
		_tendre(f)

	func _process(_delta: float) -> void:
		for f in _fils:
			_tendre(f)

	func _tendre(f: Dictionary) -> void:
		var squelette: Skeleton3D = f["squelette"]
		var bout := squelette.global_transform * squelette.get_bone_global_pose(maxi(f["os"], 0)).origin
		var d: Vector3 = (bout - f["ici"]) * float(f["part"])
		var mi: MeshInstance3D = f["fil"]
		mi.visible = d.length() > 0.05
		if mi.visible:
			mi.global_transform = Transform3D(Basis.looking_at(d) * Basis.from_scale(Vector3(1, 1, d.length())), f["ici"])

	## Le plus ancien claque, et rentre d'où il vient.
	func lacher() -> void:
		var tenus := _fils.filter(func(f: Dictionary) -> bool: return not f.has("lache"))
		if tenus.is_empty():
			return
		var f: Dictionary = tenus[0]
		f["lache"] = true
		Sons.jouer_ici("fil_lache", f["ici"], -3.0, 5.0)
		var tw := create_tween()
		tw.tween_method(func(k: float) -> void: f["part"] = k, 1.0, 0.0, 0.24).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.tween_callback(func() -> void:
			_fils.erase(f)
			(f["fil"] as Node).queue_free())


# --- Le portail ---------------------------------------------------------------------------------------------

## Un point de l'arc brisé, du pied (0) à la pointe (1), côté gauche ; `cote` -1 ou 1.
static func _ogive(u: float, large: float, haut: float, cote: float) -> Vector3:
	var droit := maxf(haut - large * 0.866, 0.2)
	var s := u * (droit + large * PI / 3.0)
	if s < droit:
		return Vector3(cote * large * 0.5, s, 0)
	var a := (s - droit) / large
	return Vector3(cote * (cos(a) - 0.5) * large, droit + sin(a) * large, 0)


## La hauteur de l'arc au-dessus d'un point du sol.
static func _voute(x: float, large: float, haut: float) -> float:
	var c := absf(x) / large + 0.5
	return maxf(haut - large * 0.866, 0.2) + large * sqrt(maxf(1.0 - c * c, 0.0))


class Portail extends Node3D:
	const LARGE := 1.75
	const HAUT := 2.75
	var _arc: MeshInstance3D
	var _pans: Array[MeshInstance3D] = []
	var _fond: MeshInstance3D

	func _init() -> void:
		var Fils := load("res://scripts/fils.gd")
		var e := Echeveau.new()
		# L'arc : des fils tressés, du sol à la pointe.
		var teintes := [OR, ROUGE, OR, BLEU, OR_PALE, OR, MAGENTA, OR, CYAN]
		for cote in [-1.0, 1.0]:
			for k in teintes.size():
				var trace := PackedVector3Array()
				for i in 57:
					var u := i / 56.0
					var p: Vector3 = Fils._ogive(u, LARGE + 0.16, HAUT + 0.10, cote)
					var a: float = TAU * k / teintes.size() + u * 11.0 * cote
					var dehors := Vector3(p.x, p.y - 0.9, 0).normalized()
					trace.append(p + dehors * cos(a) * 0.085 + Vector3(0, 0, sin(a) * 0.085))
				e.fil(trace, teintes[k], 0.052, k * 0.08)
			# Des bouts libres qui s'échappent en volutes.
			for k in 5:
				var u0 := 0.30 + 0.15 * k
				var p: Vector3 = Fils._ogive(u0, LARGE + 0.16, HAUT + 0.10, cote)
				var trace := PackedVector3Array()
				for i in 25:
					var t := i / 24.0
					var a: float = t * 5.0
					trace.append(p + Vector3(cote * (0.10 + 0.42 * t + 0.10 * sin(a)), 0.30 * t + 0.10 * cos(a) - 0.10, 0.06 * sin(a * 1.3)))
				e.fil(trace, [OR, CYAN, ROUGE, OR_PALE, MAGENTA][k], 0.030, 0.5 + 0.1 * k)
		_arc = Fils.objet(e, 0.010)
		add_child(_arc)
		# La toile tendue dans l'arc, en deux pans qui s'écartent comme un rideau.
		for cote in [-1.0, 1.0]:
			var t := Echeveau.new()
			for k in 13:
				var x := (k + 0.5) / 13.0 * LARGE * 0.5
				var h: float = Fils._voute(x, LARGE, HAUT)
				var trace := PackedVector3Array()
				for i in 13:
					trace.append(Vector3((x - LARGE * 0.5) * cote, h * (1.0 - i / 12.0) + 0.02, 0.012 * (k % 2)))
				t.fil(trace, [BLEU, BLEU, ROUGE, BLEU, OR, BLEU, ROUGE][k % 7], 0.064, fposmod(k * 0.382, 0.6))
			for k in 25:
				var y := (k + 0.5) / 25.0 * HAUT
				var bout := LARGE * 0.5
				while bout > 0.02 and Fils._voute(bout, LARGE, HAUT) < y:
					bout -= 0.02
				if bout < 0.05:
					continue
				var trace := PackedVector3Array()
				for i in 9:
					trace.append(Vector3((bout * i / 8.0 - LARGE * 0.5) * cote, y, 0.02 + 0.010 * (i % 2)))
				t.fil(trace, [ROUGE, BLEU, OR, BLEU, VERT][k % 5], 0.050, 0.3 + fposmod(k * 0.382, 0.6))
			var pan: MeshInstance3D = Fils.objet(t, 0.006)
			pan.position.x = cote * LARGE * 0.5
			add_child(pan)
			_pans.append(pan)
		_fond = MeshInstance3D.new()
		_fond.mesh = _ouverture(Fils)
		_fond.material_override = ShaderMaterial.new()
		(_fond.material_override as ShaderMaterial).shader = preload("res://shaders/portail.gdshader")
		_fond.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_fond.position.z = -0.03
		add_child(_fond)
		_fond.visible = false

	func _ouverture(fils: GDScript) -> ArrayMesh:
		var v := PackedVector3Array()
		var uv := PackedVector2Array()
		var ix := PackedInt32Array()
		for i in 33:
			var x := (i / 32.0 - 0.5) * LARGE
			for y in [0.02, fils._voute(x, LARGE, HAUT)]:
				v.append(Vector3(x, y, 0))
				uv.append(Vector2(x, y))
			if i < 32:
				ix.append_array([i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2])
		var t := []
		t.resize(Mesh.ARRAY_MAX)
		t[Mesh.ARRAY_VERTEX] = v
		t[Mesh.ARRAY_TEX_UV] = uv
		t[Mesh.ARRAY_INDEX] = ix
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, t)
		return m

	func _ecarter(k: float) -> void:
		# Tirée sur le côté, la toile retombe : elle ne dépasse pas la naissance de l'arc.
		for pan in _pans:
			pan.scale = Vector3(lerpf(1.0, 0.10, k), lerpf(1.0, 0.45, k), 1.0)
		_fond.visible = k > 0.02
		(_fond.material_override as ShaderMaterial).set_shader_parameter("ouvert", k)

	## Déjà ouvert, sans rien jouer.
	func ouvrir_tout_de_suite() -> void:
		_ecarter(1.0)

	## Les fils tressent l'arc, tissent la toile, puis elle s'écarte.
	func ouvrir(duree := 2.6) -> void:
		Sons.jouer_ici("tissage", global_position, -2.0, 14.0)
		_ecarter(0.0)
		if not Qualite.option("effets"):
			_ecarter(1.0)
			return
		var Fils := load("res://scripts/fils.gd")
		Fils.mener(_arc, "tisse", duree * 0.55)
		for pan in _pans:
			Fils.mener(pan, "tisse", duree * 0.50, duree * 0.18)
		var tw := create_tween()
		tw.tween_interval(duree * 0.72)
		tw.tween_method(_ecarter, 0.0, 1.0, duree * 0.28).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
		await tw.finished

	## La toile se referme, tout se défait, et il ne reste rien.
	func fermer(duree := 2.0) -> void:
		if not Qualite.option("effets"):
			queue_free()
			return
		Sons.jouer_ici("tissage", global_position, -4.0, 14.0)
		var Fils := load("res://scripts/fils.gd")
		var tw := create_tween()
		tw.tween_method(_ecarter, 1.0, 0.0, duree * 0.35).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
		await tw.finished
		for pan in _pans:
			Fils.mener(pan, "defait", duree * 0.45)
		await (Fils.mener(_arc, "defait", duree * 0.60, duree * 0.05) as Tween).finished
		queue_free()
