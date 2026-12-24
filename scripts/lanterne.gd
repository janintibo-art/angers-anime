extends Node
## La lanterne du roi : à bout de bras, la main gauche levée. Sa flamme est fausse, sa lumière est vraie. Les murs la reçoivent
## par le shader (« torche ») ; les visages, par une vraie lampe qui la suit.

const Mains := preload("res://scripts/mains.gd")
const Poignee := preload("res://scripts/poignee.gd")
const Objets := preload("res://scripts/objets_dessous.gd")
const Garde := preload("res://scripts/garde_robe.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Casque := preload("res://scripts/casque.gd")
const P := "mixamorig_"
## Le creux de la main, dans le repère du corps : x à sa droite, y en haut, il regarde vers -z.
const PRISE := {"Left": {"ou": Vector3(-0.36, 1.30, -0.40), "doigts": Vector3(-0.15, 0.10, -1.0), "paume": Vector3(1.0, -0.15, -0.1), "coude": Vector3(-0.6, -0.8, 0.1)}}
## De la main à la flamme.
const FLAMME := -0.30
const COULEUR := Color(1.0, 0.76, 0.48)

var dessous: Node3D
## La force de la lanterne ; Taurin l'augmente (royaume.gd).
var force := 1.0
## 0 : rangée ; 1 : au bout du bras. Baissée pendant qu'il se sert de ses mains.
var levee := 0.0
var active := false
var ou := Vector3.ZERO

var _mains: Mains
var _poing: Poignee
var _attache: BoneAttachment3D
var _pendu: Node3D
var _lampe: OmniLight3D
var _temps := 0.0
var _porteur: Node3D           # la baignoire, le temps d'une descente : la lumière tombe de sa pomme de douche
var _decalage := Vector3.ZERO


func preparer(p_dessous: Node3D) -> void:
	dessous = p_dessous
	_lampe = OmniLight3D.new()
	_lampe.name = "Lueur"
	_lampe.light_color = COULEUR
	_lampe.omni_range = 9.0
	_lampe.omni_attenuation = 1.2
	_lampe.light_cull_mask = 0xFFFFF & ~Morceaux.COUCHE
	_lampe.shadow_enabled = false
	_lampe.visible = false
	add_child(_lampe)
	var corps := dessous.joueur.get("corps_visuel") as Node3D
	var os := corps.find_children("*", "Skeleton3D", true, false) if corps else []
	if os.is_empty():
		return
	var sk := os[0] as Skeleton3D
	_mains = Mains.new()
	_mains.name = "MainDeLanterne"
	_poing = Poignee.new()
	_poing.name = "PoingDeLanterne"
	if not _mains.installer(sk, corps) or not _poing.installer(sk, "Left"):
		_mains.free()
		_poing.free()
		_mains = null
		return
	sk.add_child(_mains)
	sk.add_child(_poing)
	_mains.buts = PRISE
	_attache = BoneAttachment3D.new()
	_attache.bone_name = P + "LeftHand"
	sk.add_child(_attache)
	_pendu = Garde.Pendu.new()
	_attache.add_child(_pendu)
	var objet := Objets.objet("lanterne")
	objet.position.y = -0.02
	_pendu.add_child(objet)
	_attache.visible = false


func prendre() -> void:
	active = true
	levee = 1.0
	_montrer()


func ranger() -> void:
	active = false
	levee = 0.0
	_montrer()
	RenderingServer.global_shader_parameter_set("torche", Vector4(0, -1000, 0, 0))


func _montrer() -> void:
	_lampe.visible = active
	if _mains:
		_attache.visible = active
		_mains.prise = levee
		_poing.prise = levee


## La lumière change de main, et la lanterne disparaît de la sienne.
func confier(porteur: Node3D, decalage: Vector3) -> void:
	_porteur = porteur
	_decalage = decalage
	if _attache:
		_attache.visible = false
	eclairer_d_ici()


func reprendre() -> void:
	_porteur = null
	_montrer()


func eclairer_d_ici() -> void:
	if is_instance_valid(_porteur):
		ou = _porteur.global_transform * _decalage
		RenderingServer.global_shader_parameter_set("torche", Vector4(ou.x, ou.y, ou.z, force * 1.25))
		_lampe.global_position = ou + _porteur.global_basis * Vector3(-0.2, 0.25, -0.7)
		_lampe.light_energy = 1.0 * force


## Il a besoin de ses deux mains, ou il est assis : la lanterne descend le long de sa jambe.
func _baissee() -> bool:
	var j: CharacterBody3D = dessous.joueur
	return bool(j.get("assis")) or bool(j.get("grimpe")) or dessous.histoire.portage.mains_prises() or float(j.get("_geste")) > 0.0 or dessous.histoire.survie.equipement.degainee


func _process(delta: float) -> void:
	if not active or _porteur != null:
		return
	_temps += delta
	levee = move_toward(levee, 0.0 if _baissee() else 1.0, delta * 3.5)
	if _mains:
		_mains.prise = smoothstep(0.0, 1.0, levee)
		_poing.prise = 1.0
		ou = (Casque.porte.paume(0) if Casque.en_ville() else _pendu.global_position) + Vector3(0, FLAMME, 0)
	else:
		ou = dessous.joueur.global_position + Vector3(0, 1.2, 0)
	if not is_finite(ou.x) or ou.distance_squared_to(dessous.joueur.global_position) > 9.0:
		ou = dessous.joueur.global_position + Vector3(0, 1.1, 0)
	# Elle fait semblant de trembler, comme une vraie : à peine, et jamais d'un coup.
	var vie := 1.0 + 0.035 * sin(_temps * 7.3) + 0.025 * sin(_temps * 12.1 + 1.0)
	RenderingServer.global_shader_parameter_set("torche", Vector4(ou.x, ou.y, ou.z, force * vie))
	# Un peu devant lui et au-dessus : le visage du roi n'est pas éclairé d'en dessous comme dans un film d'horreur.
	var devant := -(dessous.joueur.get("corps_visuel") as Node3D).global_basis.z if not Casque.en_ville() else Basis(Vector3.UP, float(dessous.joueur.get("lacet"))) * Vector3.FORWARD
	_lampe.global_position = ou + Vector3(0, 0.45, 0) + devant * 0.35
	_lampe.light_energy = 0.85 * force * vie
