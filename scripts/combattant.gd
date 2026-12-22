extends CharacterBody3D
## Quelqu'un qui peut courir après le roi et se battre pour de rire : agent du guet, loubard ou
## passant en colère. Il sait aller quelque part à pied (plan.gd), lever son arme en mousse,
## l'abattre, encaisser et voir des étoiles. Ce qu'il veut est décidé ailleurs : guet.gd pour la
## police, bagarre.gd pour les autres. Personne n'est jamais blessé.

const Plan := preload("res://scripts/plan.gd")
const Perso := preload("res://scripts/personnage.gd")
const Modeles := preload("res://scripts/modeles.gd")
const Equipement := preload("res://scripts/equipement.gd")
const Tas := preload("res://scripts/maillage.gd")
const Relief := preload("res://scripts/relief.gd")

## Couche physique des combattants : le roi les bouscule, sa caméra passe à travers.
const COUCHE := 4
enum Etat { LIBRE, ELAN, RECUPERE, ETOURDI, ASSOMME }
## Ce que devient un coup reçu.
enum Effet { TOUCHE, PARE, ASSOMME }
## L'arme s'abat à cet instant du geste « frapper » : le temps de reculer ou de parer.
const ELAN := 0.55
const RECUPERATION := 0.45
## L'arme fait cet angle avec l'avant-bras (radians) : dressée d'habitude, tendue au moment du coup.
const ANGLE_ARME := 1.05
const ANGLE_COUP := 0.35
const MAIN := Vector3(0.247, 0.745, -0.03)

signal coup_porte(qui: Node3D)
signal etat_change(qui: Node3D)

var plan: Plan
var camp := "guet"
## Le nom qui s'affiche quand il parle ; sa bouche suivra.
var nom := "":
	set(v):
		nom = v
		if modele:
			Perso.nommer(modele, v)
var modele: Node3D
var vie := 3.0          # ce qu'il encaisse avant de voir des étoiles
var vie_max := 3.0
var force := 10.0       # points de dignité que coûte un de ses coups
var adresse := 0.0      # chances sur 1 de parer un coup ordinaire quand il est sur ses gardes
var etat := Etat.LIBRE
var duree_etoiles := 18.0
## Mêmes noms que dans vie.gd (Mobile) : l'histoire peut le saluer comme un passant.
var pause := 0.0
var noeud: Node3D
var but := Vector3.INF
var allure := 0.0
var regarde := Vector3.INF
var prochaine_attaque := 0.0
## Geste tenu à l'arrêt à la place du repos (« garde », « mains », « telephone »…).
var posture := ""

var _temps := 0.0
var _reste := 0.0
var _recul := Vector3.ZERO
var _chemin := PackedVector3Array()
var _rang := 0
var _but_calcule := Vector3.INF
var _prochain_calcul := 0.0
var _echecs := 0
var _ecart := 0.0        # temps restant d'un pas de côté
var _sens_ecart := 1.0
var _controle := 0.0
var _ancienne := Vector3.ZERO
var _geste := 0.0
var _arme: Node3D
var _etoiles: Node3D
var _signe: Label3D
static var _maillage_etoile: ArrayMesh


## `modele_nom` : fichier de modeles/ ; `arme_nom` : objet tenu dans la main droite, ou vide.
func preparer(p_plan: Plan, modele_nom: String, arme_nom := "", contour := true) -> void:
	plan = p_plan
	noeud = self
	collision_layer = COUCHE
	collision_mask = 1 | 2 | COUCHE
	floor_max_angle = deg_to_rad(46)
	floor_snap_length = 0.4
	var forme := CapsuleShape3D.new()
	forme.radius = 0.30
	forme.height = 1.7
	var cs := CollisionShape3D.new()
	cs.shape = forme
	cs.position.y = 0.85
	add_child(cs)
	modele = Perso.creer(modele_nom, contour)
	if modele:
		add_child(modele)
		if arme_nom != "":
			_armer(arme_nom)
	_signe = Label3D.new()
	_signe.text = "!"
	_signe.font_size = 130
	_signe.outline_size = 28
	_signe.pixel_size = 0.006
	_signe.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_signe.modulate = Color(1.0, 0.30, 0.22)
	_signe.outline_modulate = Color(1, 1, 1)
	_signe.position.y = 2.25
	_signe.visible = false
	add_child(_signe)
	_prochain_calcul = randf() * 0.4


## L'arme suit l'avant-bras droit ; son inclinaison change pendant le coup.
func _armer(objet: String) -> void:
	var squelettes := modele.find_children("*", "Skeleton3D", true, false)
	if squelettes.is_empty():
		return
	var sk := squelettes[0] as Skeleton3D
	var os := sk.find_bone("avant_bras_G")
	var mesh := Modeles.maillage(objet)
	if os < 0 or mesh == null:
		return
	var attache := BoneAttachment3D.new()
	attache.bone_name = "avant_bras_G"
	sk.add_child(attache)
	var prise := Node3D.new()
	prise.transform = sk.get_bone_global_rest(os).affine_inverse() * Transform3D(Basis(), MAIN)
	attache.add_child(prise)
	_arme = Node3D.new()
	prise.add_child(_arme)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = Equipement.matiere()
	_arme.add_child(mi)
	_incliner(ANGLE_ARME)


## 0 : dans le prolongement de l'avant-bras ; PI / 2 : à angle droit, vers l'avant.
func _incliner(angle: float) -> void:
	if _arme:
		_arme.rotation = Vector3(-(PI - angle), 0, 0)


# --- Ordres -------------------------------------------------------------------------------

func aller(vers: Vector3, vitesse: float) -> void:
	but = vers
	allure = vitesse


func arreter() -> void:
	but = Vector3.INF
	_chemin.clear()


func arrive(marge := 0.8) -> bool:
	return but == Vector3.INF or Vector2(but.x - global_position.x, but.z - global_position.z).length() < marge


func regarder(p: Vector3) -> void:
	regarde = p


## Vrai s'il n'y a pas de route pour aller où il veut (cour fermée, autre rive…).
func perdu() -> bool:
	return _echecs >= 3


func disponible() -> bool:
	return etat == Etat.LIBRE and _geste <= 0.0


func debout() -> bool:
	return etat != Etat.ASSOMME


func _changer(vers: Etat, duree := 0.0) -> void:
	etat = vers
	_reste = duree
	_signe.visible = vers == Etat.ELAN
	etat_change.emit(self)


## Lève son arme ; elle s'abat après ELAN secondes (signal coup_porte).
func attaquer() -> void:
	if not disponible():
		return
	arreter()
	jouer("frapper", ELAN + RECUPERATION)
	_changer(Etat.ELAN, ELAN)


## Reçoit un coup : `d_ou` donne le sens du recul. Un coup `fort` passe à travers la garde et
## coupe l'élan ; un coup ordinaire peut être paré, et n'arrête pas une arme déjà levée.
func recevoir(coup: float, d_ou: Vector3, poussee := 3.5, fort := true) -> Effet:
	if etat == Etat.ASSOMME:
		return Effet.PARE
	var loin := global_position - d_ou
	loin.y = 0
	loin = loin.normalized()
	if not fort and etat == Etat.LIBRE and posture == "garde" and randf() < adresse:
		_recul = loin * 1.2
		return Effet.PARE
	vie -= coup
	if vie <= 0.0:
		_recul = loin * poussee
		assommer(duree_etoiles)
		return Effet.ASSOMME
	if fort or etat != Etat.ELAN:
		_recul = loin * poussee
		_incliner(ANGLE_ARME)
		jouer("touche", 0.42)
		_changer(Etat.ETOURDI, 0.42)
	return Effet.TOUCHE


## Parade parfaite : il titube, sans défense.
func etourdir(duree: float) -> void:
	if etat == Etat.ASSOMME:
		return
	jouer("touche", 0.42)
	_changer(Etat.ETOURDI, duree)
	_montrer_etoiles(true)


func assommer(duree: float) -> void:
	arreter()
	vie = 0.0
	_geste = 0.0
	collision_layer = 0
	_changer(Etat.ASSOMME, duree)
	_montrer_etoiles(true)
	if modele:
		Perso.tenir(modele, "assomme")


func reveiller() -> void:
	vie = vie_max * 0.7
	collision_layer = COUCHE
	_montrer_etoiles(false)
	_changer(Etat.LIBRE)


## Joue un geste une fois ; il reste sur place pendant `duree` secondes.
func jouer(geste: String, duree: float) -> void:
	if modele:
		Perso.jouer(modele, geste)
	_geste = duree


# --- Déroulement -----------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	_temps += delta
	pause = maxf(pause - delta, 0.0)
	_geste = maxf(_geste - delta, 0.0)
	if etat != Etat.LIBRE:
		_reste -= delta
		if etat == Etat.ELAN or etat == Etat.RECUPERE:
			var t := clampf(1.0 - _reste / ELAN, 0.0, 1.0) if etat == Etat.ELAN else 1.0
			_incliner(lerpf(ANGLE_ARME, ANGLE_COUP, smoothstep(0.82, 1.0, t)) if etat == Etat.ELAN else lerpf(ANGLE_ARME, ANGLE_COUP, clampf(_reste / RECUPERATION, 0.0, 1.0)))
		if _reste <= 0.0:
			match etat:
				Etat.ELAN:
					_changer(Etat.RECUPERE, RECUPERATION)
					coup_porte.emit(self)
				Etat.ASSOMME:
					reveiller()
				_:
					_montrer_etoiles(false)
					_incliner(ANGLE_ARME)
					_changer(Etat.LIBRE)
	var voulue := Vector3.ZERO
	if etat == Etat.LIBRE and _geste <= 0.0 and pause <= 0.0:
		voulue = _suivre_chemin(delta)
	var vitesse := Vector2(velocity.x, velocity.z)
	vitesse = vitesse.move_toward(Vector2(voulue.x, voulue.z), 26.0 * delta)
	velocity.x = vitesse.x + _recul.x
	velocity.z = vitesse.y + _recul.z
	velocity.y = velocity.y - 9.8 * delta if not is_on_floor() else -0.1
	move_and_slide()
	if _recul != Vector3.ZERO:
		# Le recul s'ajoute à la marche sans la dérégler, même contre un mur.
		velocity = Vector3(vitesse.x, velocity.y, vitesse.y)
		_recul = _recul.move_toward(Vector3.ZERO, 16.0 * delta)
	# Filet de sécurité : on ne tombe pas sous la ville.
	if Relief.dehors(global_position) and global_position.y < Relief.hauteur(global_position.x, global_position.z) - 3.0:
		global_position = Relief.au_sol(global_position, 0.5)
		velocity = Vector3.ZERO
	_tourner(delta, voulue)
	_animer()
	if _etoiles and _etoiles.visible:
		_etoiles.rotate_y(delta * 4.5)


func _suivre_chemin(delta: float) -> Vector3:
	if but == Vector3.INF:
		return Vector3.ZERO
	var ici := global_position
	if _temps >= _prochain_calcul and (_chemin.is_empty() or _but_calcule.distance_to(but) > clampf(ici.distance_to(but) * 0.12, 0.6, 4.0)):
		_calculer(ici)
	while _rang < _chemin.size() and Vector2(_chemin[_rang].x - ici.x, _chemin[_rang].z - ici.z).length() < 0.55:
		_rang += 1
	var vers := _chemin[_rang] if _rang < _chemin.size() else but
	if _chemin.is_empty():
		# Pas encore de chemin : tout droit seulement si rien ne gêne.
		if not Plan.ligne_libre(Vector2(ici.x, ici.z), Vector2(but.x, but.z)):
			return Vector3.ZERO
	var d := Vector3(vers.x - ici.x, 0, vers.z - ici.z)
	var reste := Vector2(but.x - ici.x, but.z - ici.z).length()
	if d.length() < 0.12 or reste < 0.25:
		return Vector3.ZERO
	d = d.normalized()
	# Coincé contre une voiture, un passant ou un collègue : un pas de côté, puis nouveau calcul.
	_controle += delta
	if _controle > 0.45:
		var fait := Vector2(ici.x - _ancienne.x, ici.z - _ancienne.z).length()
		if fait < allure * _controle * 0.22 and _ecart <= 0.0 and reste > 1.2:
			_ecart = 0.45
			_sens_ecart = -_sens_ecart if randf() < 0.7 else _sens_ecart
			_prochain_calcul = 0.0
			_but_calcule = Vector3.INF
		_ancienne = ici
		_controle = 0.0
	if _ecart > 0.0:
		_ecart -= delta
		d = d.rotated(Vector3.UP, 1.15 * _sens_ecart)
	# On ralentit à l'arrivée.
	return d * minf(allure, 1.2 + reste * 3.0)


func _calculer(ici: Vector3) -> void:
	_but_calcule = but
	_rang = 0
	if Plan.ligne_libre(Vector2(ici.x, ici.z), Vector2(but.x, but.z)):
		_chemin = PackedVector3Array([but])
		_echecs = 0
		_prochain_calcul = _temps + 0.25
		return
	_chemin = plan.chemin(ici, but) if plan else PackedVector3Array()
	if _chemin.is_empty():
		_echecs += 1
		_prochain_calcul = _temps + 1.5 + randf()
	else:
		_echecs = 0
		_prochain_calcul = _temps + 0.45 + randf() * 0.2


func _tourner(delta: float, voulue: Vector3) -> void:
	if modele == null or etat == Etat.ASSOMME:
		return
	var vers := Vector3.ZERO
	if regarde != Vector3.INF and (voulue.length() < 0.4 or etat != Etat.LIBRE):
		vers = regarde - global_position
	elif voulue.length() > 0.3:
		vers = voulue
	if Vector2(vers.x, vers.z).length() > 0.1:
		rotation.y = lerp_angle(rotation.y, atan2(-vers.x, -vers.z), 1.0 - exp(-11.0 * delta))


func _animer() -> void:
	if modele == null or etat == Etat.ASSOMME or _geste > 0.0:
		return
	var v := Vector2(velocity.x, velocity.z).length()
	if v < 0.35 and posture != "":
		Perso.tenir(modele, posture)
	else:
		Perso.animer(modele, v, 2.8)


# --- Étoiles ------------------------------------------------------------------------------------

func _montrer_etoiles(oui: bool) -> void:
	if _etoiles == null:
		if not oui:
			return
		_etoiles = etoiles()
		add_child(_etoiles)
	_etoiles.visible = oui
	_etoiles.position.y = 1.30 if etat == Etat.ASSOMME else 1.98


## Une couronne de petites étoiles jaunes, comme dans les dessins animés.
static func etoiles() -> Node3D:
	var n := Node3D.new()
	if _maillage_etoile == null:
		var t := Tas.new()
		var jaune := Color(1.0, 0.86, 0.22)
		for face in [1.0, -1.0]:
			for k in 10:
				var a := TAU * k / 10.0
				var b := TAU * (k + 1) / 10.0
				var ra := 0.085 if k % 2 == 0 else 0.036
				var rb := 0.036 if k % 2 == 0 else 0.085
				var nrm := Vector3(0, 0, face)
				t.triangle(Vector3(0, 0, 0.018 * face), Vector3(sin(a) * ra, cos(a) * ra, 0), Vector3(sin(b) * rb, cos(b) * rb, 0), nrm, jaune, nrm, nrm, nrm)
		_maillage_etoile = t.maillage(false)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1.0, 0.86, 0.22)
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for k in 4:
		var mi := MeshInstance3D.new()
		mi.mesh = _maillage_etoile
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var a := TAU * k / 4.0
		mi.position = Vector3(cos(a) * 0.34, 0.05 * (k % 2), sin(a) * 0.34)
		mi.rotation.y = -a + PI / 2.0
		n.add_child(mi)
	return n
