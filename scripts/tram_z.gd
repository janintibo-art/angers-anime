extends Node3D
## Le Tram Z : la nuit, une rame qui n'est sur aucun plan se tisse au loin sur les rails, ralentit devant le roi, puis se
## défait. Sa girouette annonce des années. Lui seul la voit : elle ne dessert rien, ne heurte personne, et ne prend
## jamais la caméra. Dessin : shaders/tram_z.gdshader.
## Pendant la quête 7 (ligne_z.gd), elle vient s'arrêter à la station et y reste ; les vraies rames patientent.

signal arrivee

const Vie := preload("res://scripts/vie.gd")
const Modeles := preload("res://scripts/modeles.gd")
const Sons := preload("res://scripts/sons.gd")
const ANNEES := ["1409", "1434", "1456", "1472"]
## D'une voiture à l'autre, comme les vraies rames.
const ECART := 10.4
const TISSAGE := 1.7
## Elle ne vient que si des rails passent à moins de tant de mètres du roi ; elle se tisse et se défait à ces distances-là.
const PRES := 60.0
const AVANT := 130.0
const APRES := 110.0

var principal: Node3D
var joueur: Node3D
var vie: Vie
var en_route := false
var _voitures: Array[Node3D] = []
var _girouettes: Array[Label3D] = []
var _robe: ShaderMaterial
var _trait: ShaderMaterial
var _voix: AudioStreamPlayer3D
var _attente := 50.0
var _chemin: Vie.Chemin
var _sens := 1.0
var _d := 0.0
var _bout := 0.0
var _temps := 0.0
var _adieu := -1.0           # secondes depuis qu'elle se défait
var a_quai := false
var reservee := false        # la quête l'attend : elle ne passe plus au hasard
var _but := NAN              # où elle s'arrête, le long de ses rails
var _alea := RandomNumberGenerator.new()


func preparer(p_principal: Node3D, p_joueur: Node3D, p_vie: Vie) -> void:
	principal = p_principal
	joueur = p_joueur
	vie = p_vie
	_attente = _alea.randf_range(40.0, 70.0)


func _process(delta: float) -> void:
	if joueur == null:
		return
	var voulue := _nuit() and _dehors()
	if a_quai or not is_nan(_but) and en_route:
		_tenir_la_station(delta)
	elif en_route:
		if voulue:
			_rouler(delta)
		else:
			effacer()
	elif voulue and not reservee:
		_attente -= delta
		if _attente <= 0.0:
			_attente = _alea.randf_range(180.0, 300.0) if partir() else 8.0
	elif not _nuit():
		_attente = minf(_attente, _alea.randf_range(40.0, 70.0))


func _nuit() -> bool:
	return int(principal.get("ambiance")) == 2


func _dehors() -> bool:
	return joueur.visible and String((principal.get_node("Interieurs") as Node3D).get("dedans")) == "" and vie.a_bord == null and not bool(principal.call("occupe"))


## Cherche des rails près du roi et y tisse la rame, du côté où il regarde si possible. Faux s'il n'y a rien à faire.
func partir() -> bool:
	var ici := joueur.global_position
	var mieux := PRES
	_chemin = null
	for m: Vie.Mobile in vie.mobiles:
		if m.sorte == "tram" and m.chemin is Vie.Chemin:
			var c := m.chemin as Vie.Chemin
			for i in c.points.size() - 1:
				var p := Geometry3D.get_closest_point_to_segment(Vector3(ici.x, c.points[i].y, ici.z), c.points[i], c.points[i + 1])
				var loin := Vector2(p.x - ici.x, p.z - ici.z).length()
				if loin < mieux:
					mieux = loin
					_chemin = c
					_d = c.cumul[i] + p.distance_to(c.points[i])
	if _chemin == null:
		return false
	var devant := _d
	var regard := -(get_viewport().get_camera_3d().global_basis.z) if get_viewport().get_camera_3d() else Vector3.FORWARD
	_sens = 0.0
	var note := -2.0
	for s in [1.0, -1.0]:
		var depart: float = devant - s * AVANT
		var bout: float = devant + s * APRES
		if minf(depart, bout) < 18.0 or maxf(depart, bout) > _chemin.longueur - 18.0 or _occupe(depart, bout):
			continue
		var vers := ((_chemin.a(depart)[0] as Vector3) - ici).normalized()
		if vers.dot(regard) > note:
			note = vers.dot(regard)
			_sens = s
	if _sens == 0.0:
		return false
	_d = devant - _sens * AVANT
	_bout = devant + _sens * APRES
	if _voitures.is_empty():
		_batir()
	_temps = 0.0
	_adieu = -1.0
	en_route = true
	visible = true
	_poser()
	_regler()
	Sons.jouer_ici("tissage", _voitures[0].global_position, 4.0, 30.0)
	if _voix:
		_voix.play()
	return true


func effacer() -> void:
	en_route = false
	a_quai = false
	_but = NAN
	visible = false
	if _voix:
		_voix.stop()


# --- À la station (quête 7) ----------------------------------------------------------------------------------------------------------------

## Trouve les rails qui passent à ce point et le sens où l'on y roule. Rend [le point sur les rails, la direction], ou rien.
func voie(la: Vector3) -> Array:
	var mieux := 6.0
	_chemin = null
	for m: Vie.Mobile in vie.mobiles:
		if m.sorte == "tram" and m.chemin is Vie.Chemin:
			var c := m.chemin as Vie.Chemin
			for i in c.points.size() - 1:
				var p := Geometry3D.get_closest_point_to_segment(Vector3(la.x, c.points[i].y, la.z), c.points[i], c.points[i + 1])
				var loin := Vector2(p.x - la.x, p.z - la.z).length()
				if loin < mieux - 0.01:
					mieux = loin
					_chemin = c
					_d = c.cumul[i] + p.distance_to(c.points[i])
	return _chemin.a(_d) if _chemin else []


## Elle se tisse au loin et vient s'arrêter là. Faux si une vraie rame occupe les rails : on réessaie plus tard.
func venir(la: Vector3) -> bool:
	if voie(la).is_empty():
		return false
	_sens = 1.0 if _d > AVANT + 18.0 else -1.0
	var arret := _d
	if _occupe(arret - _sens * AVANT, arret):
		return false
	if _voitures.is_empty():
		_batir()
	_but = arret
	_d = arret - _sens * AVANT
	_bout = arret + _sens * APRES
	_temps = 0.0
	_adieu = -1.0
	a_quai = false
	en_route = true
	visible = true
	_poser()
	_regler()
	Sons.jouer_ici("tissage", _voitures[0].global_position, 4.0, 30.0)
	if _voix:
		_voix.play()
	return true


## Elle est là, comme si elle n'avait jamais bougé (une partie reprise, une sortie de la cabine).
func attendre_ici(la: Vector3) -> void:
	if a_quai or voie(la).is_empty():
		return
	if _voitures.is_empty():
		_batir()
	_sens = 1.0 if _d > AVANT + 18.0 else -1.0
	_but = _d
	_bout = _d + _sens * APRES
	_temps = TISSAGE
	_adieu = -1.0
	en_route = true
	a_quai = true
	visible = true
	_poser()
	_regler()
	if _voix and not _voix.playing:
		_voix.play()


## Elle s'en va se défaire plus loin.
func repartir() -> void:
	if a_quai:
		a_quai = false
		_but = NAN


func _tenir_la_station(delta: float) -> void:
	if not _nuit():
		effacer()
		return
	visible = String((principal.get_node("Interieurs") as Node3D).get("dedans")) == ""
	_temps += delta
	if not a_quai:
		var reste := (_but - _d) * _sens
		_d += _sens * minf(minf(11.0, sqrt(2.0 * 0.85 * maxf(reste, 0.0)) + 0.05) * minf(1.0, 0.25 + _temps * 0.3) * delta, maxf(reste, 0.0))
		_poser()
		if reste < 0.02:
			a_quai = true
			arrivee.emit()
	# Les vraies rames attendent leur tour, un peu plus loin ; personne à bord ne saura jamais pourquoi.
	for m: Vie.Mobile in vie.mobiles:
		if m.sorte == "tram" and m.chemin == _chemin and absf(m.d - _but) < 95.0 and m != vie.a_bord:
			m.pause = maxf(m.pause, 0.5)
	_regler()
	for g in _girouettes:
		g.text = "1456" if not a_quai or fmod(_temps, 6.0) > 2.4 else "EN GRÈVE" if reservee else "1456"


## Une vraie rame roule-t-elle sur ce bout de rails ?
func _occupe(a: float, b: float) -> bool:
	return vie.mobiles.any(func(m: Vie.Mobile) -> bool: return m.sorte == "tram" and m.chemin == _chemin and m.d > minf(a, b) - 60.0 and m.d < maxf(a, b) + 60.0)


func _rouler(delta: float) -> void:
	_temps += delta
	var loin := _voitures[1].global_position.distance_to(joueur.global_position)
	# Elle ralentit devant lui, comme si elle hésitait.
	_d += _sens * delta * lerpf(4.5, 11.0, smoothstep(10.0, 48.0, loin)) * minf(1.0, 0.25 + _temps * 0.3)
	_poser()
	if _adieu < 0.0 and ((_bout - _d) * _sens < 0.0 or _occupe(_d, _d)):
		_adieu = 0.0
		Sons.jouer_ici("tissage", _voitures[0].global_position, 2.0, 30.0)
	if _adieu >= 0.0:
		_adieu += delta
		if _adieu > TISSAGE:
			effacer()
			return
	_regler()
	var annee: String = "1456" if loin < 24.0 else ANNEES[int(_temps / 2.4) % ANNEES.size()]
	for g in _girouettes:
		g.text = annee
	if loin < 38.0:
		_etonner()


func _regler() -> void:
	for m: ShaderMaterial in [_robe, _trait]:
		m.set_shader_parameter("tisse", minf(_temps / TISSAGE, 1.0))
		m.set_shader_parameter("defait", clampf(_adieu / TISSAGE, 0.0, 1.0))
	for g in _girouettes:
		g.visible = _temps > TISSAGE and _adieu < 0.0
	if _voix:
		_voix.volume_db = linear_to_db(clampf(minf(_temps / 2.0, 1.0) * (1.0 if _adieu < 0.0 else 1.0 - _adieu / TISSAGE), 0.001, 1.0)) - 3.0


## La première fois, le roi en dit un mot.
func _etonner() -> void:
	var histoire: Node3D = principal.get("histoire")
	if histoire == null or not histoire.get("pret") or (histoire.get("drapeaux") as Dictionary).has("tram_z_vu"):
		return
	histoire.get("drapeaux")["tram_z_vu"] = true
	histoire.call("annoncer", String(histoire.get("survie").transports.donnees["tram_z"]), 6.0)


func _poser() -> void:
	for k in 3:
		var dk := _d - _sens * k * ECART
		# Sur deux bogies, comme les autres.
		var av: Vector3 = _chemin.a(dk + _sens * 3.4)[0]
		var ar: Vector3 = _chemin.a(dk - _sens * 3.4)[0]
		var dir := av - ar
		if k == 2:
			dir = -dir
		_voitures[k].global_transform = Transform3D(Basis.looking_at(dir, Vector3.UP), (av + ar) * 0.5 + Vector3(0, 0.03, 0))


func _batir() -> void:
	_robe = ShaderMaterial.new()
	_robe.shader = preload("res://shaders/tram_z.gdshader")
	_trait = ShaderMaterial.new()
	_trait.shader = preload("res://shaders/tram_z_trait.gdshader")
	_robe.next_pass = _trait
	var nappe := ShaderMaterial.new()
	nappe.shader = preload("res://shaders/halo.gdshader")
	nappe.set_shader_parameter("couleur", Color(0.80, 0.52, 0.95))
	nappe.set_shader_parameter("force", 0.55)
	var sol := PlaneMesh.new()
	sol.size = Vector2(7.5, 14.5)
	for k in 3:
		var w := Node3D.new()
		add_child(w)
		var mi := MeshInstance3D.new()
		mi.mesh = Modeles.vehicule("tram_milieu" if k == 1 else "tram_tete")
		mi.material_override = _robe
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.position.y = -0.15
		mi.set_instance_shader_parameter("voiture", Vector2(5.3 + k * ECART, -1.0 if k == 2 else 1.0))
		w.add_child(mi)
		var lueur := MeshInstance3D.new()
		lueur.mesh = sol
		lueur.material_override = nappe
		lueur.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		lueur.position.y = 0.16
		w.add_child(lueur)
		if k != 1:
			var g := vie._girouette(w, Vie.GIROUETTE_TRAM, Vie.PENTE_TRAM)
			g.modulate = Color(0.62, 0.97, 1.0)
			_girouettes.append(g)
		_voitures.append(w)
	_voix = Sons.attacher("tram_z", _voitures[1], 9.0)
