extends Node
## Les présents des amis du roi, quand il s'en sert : le sifflet de Lucien appelle quarante pigeons sur le dos du Guet, le
## triangle de Barnabé fait sortir les pièces des poches, et le poème de Violette remet d'aplomb. Les autres agissent tout
## seuls : ce sont des habits (« effets », garde_robe.gd) ou des porte-bonheur (« poche », survie.gd).

const Repliques := preload("res://scripts/repliques.gd")
const Cerveau := preload("res://scripts/cerveau.gd")
const Perso := preload("res://scripts/personnage.gd")
const Sons := preload("res://scripts/sons.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Ardoise := preload("res://scripts/ardoise.gd")
const Interieurs := preload("res://scripts/interieurs.gd")

## Entre deux usages, en secondes de jeu.
const REPIT := {"sifflet_pigeons": 300.0, "triangle": 75.0, "poeme": 240.0}
## Jusqu'où un « ding » s'entend, et combien de passants au plus mettent la main à la poche.
const OUIE := 13.0
const GENEREUX := 3
const PIECES := [10, 20, 20, 50, 50, 100]
## Le nuage de pigeons : combien, et combien de temps ils volent.
const NUEE := 40
const VOL := 5.5

var logis: Node3D
var histoire: Node3D
var survie: CanvasLayer
var _ardoise: Ardoise
var _nuee: MultiMeshInstance3D
var _vol := 0.0
var _departs: Array[Vector4] = []


func preparer(p_logis: Node3D) -> void:
	logis = p_logis
	histoire = logis.histoire
	survie = histoire.survie


func sert(id: String) -> bool:
	return REPIT.has(id)


## On s'en sert dehors, le livre refermé.
func utiliser(id: String) -> void:
	var livre: CanvasLayer = histoire.principal.menu
	if livre and livre.ouvert:
		livre.fermer()
		while livre.ouvert or livre.visible or get_tree().paused:
			await get_tree().process_frame
	survie.fermer()
	if histoire.occupe():
		return
	var repose: bool = Cerveau.heure() - float(logis.rendus.get(id, -99999.0)) >= REPIT[id]
	match id:
		"sifflet_pigeons":
			_siffler(repose)
		"triangle":
			_tinter(repose)
		"poeme":
			_relire(repose)


func _dire(cle: String, suite := "") -> void:
	histoire.annoncer(Repliques.tirer("logis/" + cle, logis.communs(cle)) + suite, 5.5)


func _noter(id: String) -> void:
	logis.rendus[id] = snappedf(Cerveau.heure(), 1.0)


# --- Le sifflet -------------------------------------------------------------------------------------------------

func _siffler(repose: bool) -> void:
	Sons.jouer("logis_sifflet", -5.0)
	histoire.joueur.call("geste", "boire", 0.8)
	if not repose:
		_dire("sifflet_attend")
	elif not survie.guet.recherche() or histoire.interieurs.dedans != "":
		_dire("sifflet_rien")
	else:
		_noter("sifflet_pigeons")
		_lacher_les_pigeons()
		await get_tree().create_timer(1.4).timeout
		survie.guet.oublier(false)
		Rumeur.fait("evasion")
		_dire("sifflet")


## Un nuage de pigeons part de derrière le roi, tourne autour des képis, et s'en va par-dessus les toits.
func _lacher_les_pigeons() -> void:
	if _nuee == null:
		var modele: MeshInstance3D = Interieurs.objet("lucien_pigeon")
		_nuee = MultiMeshInstance3D.new()
		_nuee.multimesh = MultiMesh.new()
		_nuee.multimesh.transform_format = MultiMesh.TRANSFORM_3D
		_nuee.multimesh.use_colors = false
		_nuee.multimesh.mesh = modele.mesh
		_nuee.multimesh.instance_count = NUEE
		_nuee.material_override = modele.material_override
		_nuee.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_nuee.extra_cull_margin = 30.0
		add_child(_nuee)
		modele.free()
	_departs.clear()
	for i in NUEE:
		_departs.append(Vector4(randf(), randf_range(2.2, 7.5), randf_range(1.6, 4.6), randf_range(0.8, 1.35)))
	_nuee.global_position = histoire.joueur.global_position
	_nuee.visible = true
	_vol = VOL
	for k in 3:
		Sons.jouer("pigeon_%d" % k, -5.0, randf_range(0.9, 1.15))


func _process(delta: float) -> void:
	if _vol <= 0.0:
		return
	_vol -= delta
	if _vol <= 0.0:
		_nuee.visible = false
		return
	var t := (VOL - _vol) / VOL
	for i in NUEE:
		var d := _departs[i]
		var tour := (d.x + t * d.w * 1.7) * TAU
		var loin := d.y * smoothstep(0.0, 0.25, t) + 26.0 * pow(t, 3.0)
		var p := Vector3(cos(tour) * loin, d.z * smoothstep(0.0, 0.3, t) + 14.0 * pow(t, 2.6), sin(tour) * loin)
		var bat := sin((t * 60.0 + d.x * 9.0) * d.w)
		_nuee.multimesh.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(-0.35, -tour - PI, 0.55 + 0.25 * bat)).scaled(Vector3(1.25, 1.0 + 0.25 * bat, 1.25)), p))


# --- Le triangle --------------------------------------------------------------------------------------------------

func _tinter(repose: bool) -> void:
	var joueur: CharacterBody3D = histoire.joueur
	joueur.call("geste", "ding", 0.54)
	Sons.jouer("ding", -2.0)
	if histoire.interieurs.dedans != "":
		return
	var public := []
	for m in histoire.principal.get_node("Vie").mobiles:
		if m.sorte == "passant" and m.modele != null and m.noeud.visible and m.noeud.global_position.distance_to(joueur.global_position) < OUIE:
			public.append(m)
	public.sort_custom(func(a: Object, b: Object) -> bool:
		return a.noeud.global_position.distance_to(joueur.global_position) < b.noeud.global_position.distance_to(joueur.global_position))
	for m in public:
		m.pause = maxf(m.pause, 3.0)
		Perso.regarder(m.modele, logis.tete_du_roi())
		Perso.emotion(m.modele, "joie", 3.0)
	if public.is_empty():
		_dire("triangle_seul")
	elif not repose:
		_dire("triangle_attend")
	else:
		_noter("triangle")
		var don := 0
		for k in mini(public.size(), GENEREUX):
			don += int(PIECES.pick_random() * survie.effet_habits("don") / 10.0) * 10
		survie.argent += don
		Sons.jouer("pieces", -7.0)
		_dire("triangle", "\n+ %s" % survie.euros(don))


# --- Le poème -------------------------------------------------------------------------------------------------------

## Les quatre vers que le roi a choisis ce soir-là, tels quels.
func _relire(repose: bool) -> void:
	var tous: Dictionary = logis.textes()["violette"]["vers"]
	var vers: Array = (logis.faites.get("violette", {}).get("vers", []) as Array).map(func(v: String) -> String: return tous.get(v, ""))
	if _ardoise:
		_ardoise.queue_free()
	_ardoise = Ardoise.new()
	add_child(_ardoise)
	_ardoise.relire(vers)
	if repose:
		_noter("poeme")
		survie.energie = minf(survie.energie + 20.0, 100.0)
		survie.bagarre.dignite = minf(survie.bagarre.dignite + 30.0, 100.0)
		_dire("poeme")
	else:
		_dire("poeme_attend")
	var a := _ardoise
	await get_tree().create_timer(12.0).timeout
	if is_instance_valid(a):
		a.queue_free()
		if _ardoise == a:
			_ardoise = null
