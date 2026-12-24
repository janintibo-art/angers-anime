extends Node
## René grimpe. Devant un mur, « Sauter » devient « Grimper » : il franchit ce qui lui arrive à la taille,
## se hisse sur ce qu'il touche du bout des doigts, et monte à la force des bras tout ce qui est plus haut,
## façade, tour ou falaise. Arrivé en haut, il est debout sur le toit.
##
## Nœud du joueur (scripts/joueur.gd l'interroge à chaque pas de la physique). Trois états : rien, un geste
## (un bond ou un rétablissement, le long d'une courbe) et le mur. Sur le mur, le corps suit la surface à
## bout de bras : on ne demande rien aux données de la ville, seulement aux murs solides. Ce qui bouge, les
## gens et les murs invisibles du bord de la carte (groupe « insaisissable ») ne se grimpent pas.
##
## Le souffle descend quand il grimpe et revient au sol ; à zéro, il lâche. On ne se blesse pas en tombant :
## on y laisse un peu d'énergie, et de dignité.

const Relief := preload("res://scripts/relief.gd")
const Casque := preload("res://scripts/casque.gd")
const Perso := preload("res://scripts/personnage.gd")
const Sons := preload("res://scripts/sons.gd")

## Du milieu du corps au mur : au plus pour l'attraper, et pendant l'escalade.
const PORTEE := 0.85
const ECART := 0.42
## Le plus haut obstacle franchi d'un bond, le plus haut rebord attrapé depuis le sol, et la marche que
## l'on monte sans y penser, en marchant.
const BOND := 1.35
const REBORD := 2.45
const MARCHE := 0.62
## Vitesses sur le mur (m/s), et ce qu'elles coûtent de souffle (par seconde, sur 100).
const MONTE := 1.6
const COTE := 1.25
const PRESSE := 1.55
const COUT := 3.6
const COUT_REPOS := 0.7
const REPRISE := 26.0
## Composante verticale de la normale au-dessous de laquelle on ne tient plus debout : terrain, puis toits.
const RAIDE_SOL := 0.70
const RAIDE_TOIT := 0.50
## Une chute compte au-delà de cette hauteur (m).
const HAUTE_CHUTE := 5.0

enum { RIEN, GESTE, MUR }

var joueur: CharacterBody3D
var etat := RIEN
var souffle := 100.0
## Le plein de souffle : il augmente avec les sommets gravis (scripts/sommets.gd).
var capacite := 100.0
## Avec les semelles de corde des ardoisières, il monte un quart plus vite, sans se fatiguer davantage (scripts/fonds.gd).
var adresse := 1.0
## Ce que ferait « Sauter » maintenant : « grimper », « lâcher », ou rien.
var propose := ""
## La plus haute altitude depuis que les pieds ont quitté le sol.
var sommet := -INF
## Hauteur de la dernière chute (m), pour l'histoire et les essais.
var derniere_chute := 0.0
## Appelés quand il arrive sur un toit, tombe de haut ou n'a plus de souffle (scripts/histoire.gd).
signal perche(hauteur: float)
signal tombe(hauteur: float)
signal epuise
signal accroche

var _n := Vector3.BACK          # la normale du mur, vers l'extérieur
var _de := Vector3.ZERO         # le geste en cours : départ, arrivée, passage au large, durée
var _vers := Vector3.ZERO
var _large := 0.0
var _bosse := 0.0
var _t := 0.0
var _duree := 0.0
var _ensuite := RIEN
var _pousse := 0.0              # temps passé à pousser contre une marche
var _cadrer := 0.0              # la caméra revient derrière lui pendant ce temps
var _dans := 0.0
var _en_l_air := 0.0
var _cale := false              # il ne tombe plus, sans avoir de sol sous les pieds
var _depuis := 0.0              # ce qu'il a monté ou descendu depuis moins d'une demi-seconde
var _au_plus_bas := 0.0
var _au_plus_haut := 0.0
var _perche := false
var _anneau: Control
var _affiche := 0.0
var _capsule := CapsuleShape3D.new()


func _ready() -> void:
	joueur = get_parent()
	_capsule.radius = 0.28
	_capsule.height = 1.65
	var calque := CanvasLayer.new()
	calque.layer = 4
	add_child(calque)
	_anneau = Control.new()
	_anneau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_anneau.visible = false
	_anneau.draw.connect(_dessiner)
	calque.add_child(_anneau)


func actif() -> bool:
	return etat != RIEN


## Debout, ou coincé entre deux toits trop raides : il ne tombe plus, il peut donc sauter, et grimper.
func pose() -> bool:
	return joueur.is_on_floor() or _cale


## Peut-on grimper ici ? Dans la ville seulement : dans une salle, on sortirait du décor.
func permis() -> bool:
	return Relief.dehors(joueur.global_position) and not joueur.assis and not joueur.passager and not joueur.camera_libre and not joueur.bloque


# --- Ce qu'il y a devant ---------------------------------------------------------------------

func rayon(de: Vector3, a: Vector3) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(de, a, 1, [joueur.get_rid()])
	var t := joueur.get_world_3d().direct_space_state.intersect_ray(q)
	if not t.is_empty() and (t["normal"] as Vector3).dot(a - de) > 0.0:
		t["normal"] = -(t["normal"] as Vector3)     # une face vue de dos
	return t


static func _saisissable(corps: Object) -> bool:
	return corps is StaticBody3D and not corps is AnimatableBody3D and not (corps as Node).is_in_group("insaisissable")


## Trop raide pour y tenir debout : c'est un mur, ou un toit pointu.
static func _raide(corps: Object, n: Vector3) -> bool:
	return n.y < (RAIDE_SOL if (corps as Node).is_in_group("relief") else RAIDE_TOIT)


## La place du roi debout, un peu plus mince que lui : `pieds` est le bas de la capsule.
func _debout(pieds: Vector3) -> PhysicsShapeQueryParameters3D:
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = _capsule
	q.transform = Transform3D(Basis(), pieds + Vector3(0, 0.825, 0))
	q.collision_mask = 1
	q.exclude = [joueur.get_rid()]
	return q


## Pose le roi à cet endroit, sur une pente de normale `n` : la hauteur de ses pieds, ou -INF s'il n'a pas la
## place. Le dessus d'un muret est rarement plat : au besoin, il descend dessus jusqu'à le toucher.
func _se_poser(ou: Vector3, n: Vector3) -> float:
	var espace := joueur.get_world_3d().direct_space_state
	var pieds := ou + Vector3(0, 0.04 + _appui(n), 0)
	if espace.intersect_shape(_debout(pieds), 1).is_empty():
		return pieds.y - 0.02
	for plus in [0.35, 0.8]:
		var q := _debout(pieds + Vector3(0, plus, 0))
		if espace.intersect_shape(q, 1).is_empty():
			q.motion = Vector3(0, -plus, 0)
			return pieds.y + plus * (1.0 - espace.cast_motion(q)[0]) + 0.01
	return -INF


## Sur une pente, le bas de la capsule est un peu au-dessus du sol.
static func _appui(n: Vector3) -> float:
	return 0.28 * (1.0 / maxf(n.y, 0.4) - 1.0)


## Le mur devant lui, à portée de main : {ou, n, haut, corps} ; `haut` : jusqu'où il a été touché.
func _mur_devant(face: Vector3, portee := PORTEE) -> Dictionary:
	var res := {}
	for h in [0.35, 0.8, 1.25, 1.65]:
		var o: Vector3 = joueur.global_position + Vector3(0, h, 0)
		var t := rayon(o, o + face * portee)
		if t.is_empty() or not _saisissable(t["collider"]) or not _raide(t["collider"], t["normal"]):
			continue
		var plat := Vector3(t["normal"].x, 0, t["normal"].z)
		if plat.length() < 0.2 or -plat.normalized().dot(face) < 0.45:
			continue
		if res.is_empty() or o.distance_to(t["position"]) < res["loin"] - 0.12:
			res = {"ou": t["position"], "n": t["normal"], "loin": o.distance_to(t["position"]), "corps": t["collider"], "haut": h}
		else:
			res["haut"] = h
	return res


## Le dessus de ce qu'il y a derrière ce mur, ou de ce qui avance au-dessus de lui : {ou, n, h, large, corps}
## s'il peut s'y tenir, `bas` à `haut` mètres au-dessus de ses pieds. `ou` : là où ses pieds se posent ;
## `large` : l'écart à prendre au passage.
func _dessus(mur: Vector3, n: Vector3, haut: float, bas := 0.25) -> Dictionary:
	var plat := Vector3(n.x, 0, n.z).normalized()
	var travers := Vector3.UP.cross(plat)
	var pieds := joueur.global_position
	for cote in [0.0, 0.35, -0.35]:
		for fond in [0.30, 0.55, 0.85, 0.15, -0.25, -0.65]:
			var c: Vector3 = mur - plat * fond + travers * cote
			var t := rayon(Vector3(c.x, pieds.y + haut + 0.45, c.z), Vector3(c.x, pieds.y + bas, c.z))
			if t.is_empty() or not _saisissable(t["collider"]):
				continue
			var pente: Vector3 = t["normal"]
			if t["position"].y - pieds.y > haut or pente.y < 0.30:
				continue
			var y := _se_poser(t["position"], pente)
			if y == -INF or y - pieds.y > haut + 0.45:
				continue
			var large := _ecart(pieds, plat, y, c)
			if large >= 0.0:
				return {"ou": Vector3(c.x, y, c.z), "n": pente, "h": y - pieds.y, "large": large, "corps": t["collider"]}
	return {}


## De combien s'écarter du mur pour monter là sans rien traverser : 0 en le longeant, plus s'il y a un
## balcon ou un bord de toit à contourner. -1 : il n'y a pas de chemin (un toit qui entre dans une tour).
func _ecart(pieds: Vector3, plat: Vector3, y: float, but: Vector3) -> float:
	var ventre := pieds + Vector3(0, 1.0, 0)
	for large in [0.0, 0.55, 0.95, 1.35]:
		var par: Vector3 = ventre + plat * large
		if large > 0.0 and not rayon(ventre, par + plat * 0.3).is_empty():
			return -1.0
		if not rayon(par, Vector3(par.x, maxf(y + 1.5, pieds.y + 1.8), par.z)).is_empty():
			continue
		var passe := true
		for h in [0.5, 1.45]:
			passe = passe and rayon(Vector3(par.x, y + h, par.z), Vector3(but.x, y + h, but.z)).is_empty()
		if passe:
			return large
	return -1.0


## Une grille, une palissade : trop mince pour s'y tenir, il passe de l'autre côté. Même réponse que
## _dessus, avec `bosse` : ce qu'il faut monter avant de redescendre.
func _par_dessus(mur: Vector3, n: Vector3, haut: float) -> Dictionary:
	var plat := Vector3(n.x, 0, n.z).normalized()
	var pieds := joueur.global_position
	var faite := {}
	for fond in [0.03, 0.08]:
		var c: Vector3 = mur - plat * fond
		faite = rayon(Vector3(c.x, pieds.y + haut + 0.45, c.z), Vector3(c.x, pieds.y - 0.3, c.z))
		if not faite.is_empty() and _saisissable(faite["collider"]):
			break
	if faite.is_empty() or not _saisissable(faite["collider"]) or faite["position"].y - pieds.y > haut:
		return {}
	var h: float = faite["position"].y - pieds.y
	var la: Vector3 = mur - plat * 0.62
	var large := _ecart(pieds, plat, pieds.y + h, la)
	if large < 0.0:
		return {}
	var sol := rayon(Vector3(la.x, pieds.y + h + 0.3, la.z), Vector3(la.x, pieds.y + h - 3.5, la.z))
	var bas: float = sol["position"].y if not sol.is_empty() else -INF
	# Plus de deux mètres plus bas, il se laisse tomber.
	var ou := Vector3(la.x, maxf(bas + 0.04, pieds.y + h - 2.0), la.z)
	if not joueur.get_world_3d().direct_space_state.intersect_shape(_debout(ou), 1).is_empty():
		return {}
	return {"ou": ou, "n": Vector3.UP, "h": h, "large": large, "corps": faite["collider"], "bosse": h + 0.12}


## Ce que « Sauter » ferait devant ce mur : {geste, mur, dessus}, ou rien.
func chercher(portee := PORTEE) -> Dictionary:
	if etat != RIEN or not permis():
		return {}
	var face: Vector3 = -joueur.corps_visuel.global_basis.z
	face = Vector3(face.x, 0, face.z).normalized()
	var mur := _mur_devant(face, portee)
	if mur.is_empty():
		return {}
	var dessus := _dessus(mur["ou"], mur["n"], REBORD)
	if dessus.is_empty():
		dessus = _par_dessus(mur["ou"], mur["n"], REBORD)
	if not dessus.is_empty():
		return {"geste": "franchir" if dessus["h"] <= BOND else "hisser", "mur": mur, "dessus": dessus}
	# Plus haut que les bras : il faut un vrai mur, à hauteur de poitrine. Un talus trop raide suffit aussi.
	if (mur["haut"] >= 1.2 or (mur["corps"] as Node).is_in_group("relief")) and souffle > 8.0:
		return {"geste": "grimper", "mur": mur}
	return {}


# --- Commencer, finir ------------------------------------------------------------------------

## « Sauter » vient d'être pressé. Vrai si l'escalade s'en charge.
func saisir() -> bool:
	if etat == MUR:
		lacher(true)
		return true
	if etat == GESTE:
		return true
	var p := chercher()
	if p.is_empty():
		return false
	_n = p["mur"]["n"]
	if p["geste"] == "grimper":
		_coller(p["mur"])
	else:
		_monter_sur(p["dessus"], String(p["geste"]))
	return true


func _coller(mur: Dictionary) -> void:
	var plat := Vector3(_n.x, 0, _n.z).normalized()
	var but: Vector3 = mur["ou"] + plat * ECART
	but.y = joueur.global_position.y + 0.35
	# Au bout d'un mur, il se décale pour avoir les deux mains dessus.
	var cote := Vector3.UP.cross(plat)
	for s in [-1.0, 1.0]:
		var o: Vector3 = but + Vector3(0, 0.9, 0) + cote * 0.24 * s
		if rayon(o, o - plat * (ECART + 0.4)).is_empty():
			but -= cote * 0.24 * s
	_geste(but, 0.28, 0.0, MUR)
	Perso.tenir(joueur.corps_visuel, "suspendu", 0.18)
	Sons.jouer("prise", -5.0)
	_cadrer = 0.9
	accroche.emit()


func _monter_sur(dessus: Dictionary, geste: String) -> void:
	var pente: Vector3 = dessus["n"]
	var but: Vector3 = dessus["ou"]
	var raide := _raide(dessus["corps"], pente)
	if raide:
		_n = pente
	_geste(but, clampf(0.34 + 0.24 * absf(dessus["h"]), 0.45, 0.95), dessus["large"], MUR if raide else RIEN)
	_bosse = dessus.get("bosse", 0.0)
	Perso.jouer(joueur.corps_visuel, geste, 0.1)
	var anim := joueur.corps_visuel.get_meta("anim", null) as AnimationPlayer
	if anim and anim.has_animation(geste):
		anim.speed_scale = anim.get_animation(geste).length / (_duree + 0.12)
	Sons.jouer("prise" if geste == "franchir" else "hisse", -5.0)


func _geste(but: Vector3, duree: float, large: float, ensuite: int) -> void:
	etat = GESTE
	_bosse = 0.0
	_de = joueur.global_position
	_vers = but
	_large = large
	_t = 0.0
	_duree = duree
	_ensuite = ensuite
	joueur.velocity = Vector3.ZERO
	joueur.forme_active(false)


## Lâche prise ; `bond` : en se repoussant du mur.
func lacher(bond := false) -> void:
	if etat == RIEN:
		return
	etat = RIEN
	joueur.forme_active(true)
	var plat := Vector3(_n.x, 0, _n.z).normalized()
	joueur.velocity = plat * 2.2 + Vector3(0, 1.6, 0) if bond else plat * 0.4
	_redresser()
	sommet = joueur.global_position.y
	Perso.tenir(joueur.corps_visuel, "en_l_air", 0.15)


func _redresser() -> void:
	joueur.corps_visuel.rotation.x = 0.0
	joueur.corps_visuel.position = Vector3.ZERO


# --- À chaque pas de la physique ---------------------------------------------------------------

## Vrai si l'escalade mène le roi : le joueur n'a alors rien d'autre à faire.
func avancer(delta: float) -> bool:
	if etat != RIEN and (joueur.assis or joueur.passager or joueur.camera_libre or not Relief.dehors(joueur.global_position)):
		etat = RIEN
		_redresser()
		if not joueur.assis and not joueur.passager:
			joueur.forme_active(true)
		return false
	# Il mène encore pendant le pas où il lâche : sinon, le même appui sur « Sauter » le raccrocherait.
	var menait := etat != RIEN
	if etat == GESTE:
		_suivre_le_geste(delta)
	elif etat == MUR:
		_sur_le_mur(delta)
	else:
		_au_sol(delta)
	_nommer(delta)
	return menait or etat != RIEN


func _suivre_le_geste(delta: float) -> void:
	_t = minf(_t + delta / _duree, 1.0)
	var monte := smoothstep(0.0, 0.72, _t)
	var avance := smoothstep(0.38 if _vers.y > _de.y + 0.5 else 0.0, 1.0, _t)
	var plat := Vector3(_n.x, 0, _n.z).normalized()
	var p := _de.lerp(_vers, avance)
	p.y = lerpf(_de.y, _vers.y, monte) + (0.18 * sin(PI * _t) if _ensuite != MUR else 0.0)
	if _bosse > 0.0:                            # par-dessus une grille : il monte, passe, redescend
		p.y = lerpf(_de.y, _de.y + _bosse, smoothstep(0.0, 0.45, _t)) if _t < 0.62 else lerpf(_de.y + _bosse, _vers.y, smoothstep(0.62, 1.0, _t))
	joueur.global_position = p + plat * _large * sin(PI * minf(_t / 0.75, 1.0))
	_tourner_le_corps(delta, _ensuite == MUR)
	if _t < 1.0:
		return
	etat = _ensuite
	joueur.velocity = Vector3.ZERO
	joueur.forme_active(true)
	sommet = joueur.global_position.y
	if etat == RIEN:
		_redresser()
		var h := joueur.global_position.y - Relief.hauteur(joueur.global_position.x, joueur.global_position.z)
		if h > 2.4:
			perche.emit(h)


func _sur_le_mur(delta: float) -> void:
	_repos -= delta
	if joueur.saut_demande() or (Input.is_action_just_pressed(&"descendre") and not joueur.bloque):
		lacher(true)
		return
	var e: Vector2 = Vector2.ZERO if joueur.bloque else joueur._entree()
	if e.length() < 0.15:
		e = Vector2.ZERO
	var vite := PRESSE if Input.is_action_pressed(&"courir") and not joueur.essouffle else 1.0
	if joueur.bloque:                           # il lit son journal, accroché d'une main
		return
	souffle -= delta * (COUT * vite * vite * e.length() * (1.0 if e.y < 0.3 else 0.4) + COUT_REPOS) * (1.6 if joueur.essouffle else 1.0)
	if souffle <= 0.0:
		souffle = 0.0
		epuise.emit()
		lacher()
		return
	var avant := joueur.global_position
	var droite := Vector3.UP.cross(_n).normalized()
	var haut := (Vector3.UP - _n * _n.y).normalized()
	var voulu := (haut * -e.y * MONTE + droite * e.x * COTE) * vite * adresse
	var choc := joueur.move_and_collide(voulu * delta) if e != Vector2.ZERO else null
	if choc:
		var m := choc.get_normal()
		if m.y < -0.25:
			if e.y < -0.2 and (_au_dessus() or _repos == 0.1 and _passer_le_surplomb()):      # une avancée de toit, un balcon
				return
		elif _saisissable(choc.get_collider()) and _raide(choc.get_collider(), m) and m.dot(voulu.normalized()) < -0.35:
			_n = m                              # un angle rentrant, ou la falaise qui se redresse
			_cadrer = 0.6
		elif m.y >= RAIDE_SOL and e.y > 0.2:
			_poser_les_pieds()
			return
	if not _rester_colle(delta):
		if e.y < -0.2 and _au_dessus():
			return
		if absf(e.x) > 0.2 and _tourner_le_coin(droite * signf(e.x)):
			return
		joueur.global_position = avant          # plus rien sous les mains : il ne va pas plus loin
		if not _rester_colle(delta):
			lacher()
			return
	elif e.y < -0.2 and rayon(joueur.global_position + Vector3(0, 1.75, 0), joueur.global_position + Vector3(0, 1.75, 0) - Vector3(_n.x, 0, _n.z).normalized() * 1.1).is_empty():
		if _au_dessus():
			return
	if e.y > 0.2:
		var sous := rayon(joueur.global_position + Vector3(0, 0.5, 0), joueur.global_position + Vector3(0, -0.12, 0))
		if not sous.is_empty() and not _raide(sous["collider"], sous["normal"]):
			_poser_les_pieds()
			return
	_tourner_le_corps(delta, true)
	var anim := joueur.corps_visuel.get_meta("anim", null) as AnimationPlayer
	if e == Vector2.ZERO:
		Perso.tenir(joueur.corps_visuel, "suspendu", 0.25)
	else:
		Perso.tenir(joueur.corps_visuel, "grimper", 0.15)
		if anim:
			anim.speed_scale = (1.0 if -e.y >= -absf(e.x) else -1.0) * maxf(e.length(), 0.5) * vite * adresse * MONTE / 0.86
			var phase := fmod(anim.current_animation_position / maxf(anim.current_animation_length, 0.01) * 2.0, 1.0)
			if anim.current_animation == "grimper" and phase < _phase_main:
				Sons.jouer("prise", -13.0, randf_range(0.88, 1.12))
			_phase_main = phase


var _phase_main := 0.0
var _repos := 0.0               # avant de rechercher un dessus

## Garde le corps à bout de bras du mur ; faux s'il n'y a plus de mur devant.
func _rester_colle(delta: float) -> bool:
	var trouve := {}
	var plus_pres := INF
	var mains := false
	for h in [0.45, 1.15, 2.0]:                 # le dernier voit venir les corniches
		var o: Vector3 = joueur.global_position + Vector3(0, h, 0)
		var t := rayon(o, o - _n * (1.15 if h < 1.5 else ECART))
		if t.is_empty() or not _saisissable(t["collider"]) or not _raide(t["collider"], t["normal"]):
			continue
		var d := o.distance_to(t["position"])
		if d < plus_pres:
			plus_pres = d
			trouve = t
		if h < 1.5:
			mains = true
	if not mains:
		return false
	var m: Vector3 = trouve["normal"]
	if m.dot(_n) > 0.2:
		_n = _n.slerp(m, 1.0 - exp(-14.0 * delta)).normalized()
	var manque := clampf(ECART - plus_pres, -2.5 * delta, 4.0 * delta)
	if absf(manque) > 0.001:
		joueur.move_and_collide(_n * manque)
	return true


## Se hisse sur le toit, ou passe le rebord. Faux s'il n'y a pas la place.
func _au_dessus() -> bool:
	if _repos > 0.0:
		return false
	_repos = 0.1
	var plat := Vector3(_n.x, 0, _n.z).normalized()
	var t := rayon(joueur.global_position + Vector3(0, 0.45, 0), joueur.global_position + Vector3(0, 0.45, 0) - _n * 1.15)
	var mur: Vector3 = t["position"] if not t.is_empty() else joueur.global_position - plat * ECART
	var dessus := _dessus(mur, _n, 2.9, 0.4)
	if dessus.is_empty():
		dessus = _dessus(mur, _n, 1.0, -0.6)    # le faîte lui arrive déjà aux genoux
	if dessus.is_empty():
		dessus = _par_dessus(mur, _n, 2.9)
	if dessus.is_empty():
		return false
	_monter_sur(dessus, "hisser" if dessus["h"] > 0.9 else "franchir")
	return true


## Une avancée sans place pour s'y tenir (la base d'une flèche, une grosse corniche) : il se balance au large
## et se raccroche au-dessus.
func _passer_le_surplomb() -> bool:
	var plat := Vector3(_n.x, 0, _n.z).normalized()
	var ici := joueur.global_position
	for large in [0.3, 0.55, 0.8, 1.05, 1.3]:
		var o: Vector3 = ici + plat * large
		if not rayon(ici + Vector3(0, 0.9, 0), o + Vector3(0, 0.9, 0) + plat * 0.3).is_empty():
			return false                        # quelque chose derrière lui
		if not rayon(o + Vector3(0, 0.9, 0), o + Vector3(0, 3.8, 0)).is_empty():
			continue                            # l'avancée va plus loin
		for h in [1.0, 1.4, 1.8, 2.2]:
			var p: Vector3 = o + Vector3(0, h + 0.9, 0)
			var t := rayon(p, p - plat * (large + 0.9))
			if t.is_empty() or not _saisissable(t["collider"]) or not _raide(t["collider"], t["normal"]):
				continue
			var m: Vector3 = t["normal"]
			var but: Vector3 = t["position"] + Vector3(m.x, 0, m.z).normalized() * (ECART + 0.04) - Vector3(0, 0.9, 0)
			if not joueur.get_world_3d().direct_space_state.intersect_shape(_debout(but), 1).is_empty():
				continue
			_n = m
			_geste(but, 0.6, large + 0.15, MUR)
			Sons.jouer("hisse", -7.0)
			return true
	return false


## Passe sur le mur d'à côté, au coin de la maison.
func _tourner_le_coin(cote: Vector3) -> bool:
	var ici := joueur.global_position + Vector3(0, 0.9, 0)
	var large := ici + cote * 0.7
	var o := large - _n * (ECART + 0.30)
	if not rayon(ici, large).is_empty() or not rayon(large, o).is_empty():
		return false                            # la maison d'à côté est collée à celle-ci
	var t := rayon(o, o - cote * 1.5)
	if t.is_empty() or not _saisissable(t["collider"]) or not _raide(t["collider"], t["normal"]) or (t["normal"] as Vector3).dot(cote) < 0.4:
		return false
	var m: Vector3 = t["normal"]
	var but: Vector3 = t["position"] + m * ECART - Vector3(0, 0.9, 0)
	if not joueur.get_world_3d().direct_space_state.intersect_shape(_debout(but), 1).is_empty():
		return false
	_n = m
	_cadrer = 0.7
	_geste(but, 0.32, 0.12, MUR)
	return true


func _poser_les_pieds() -> void:
	etat = RIEN
	joueur.velocity = Vector3.ZERO
	sommet = joueur.global_position.y
	_redresser()
	Perso.animer(joueur.corps_visuel, 0.0)


## Le roi fait face au mur, penché comme lui, et la caméra revient derrière.
func _tourner_le_corps(delta: float, au_mur: bool) -> void:
	var cap := atan2(_n.x, _n.z)
	var corps: Node3D = joueur.corps_visuel
	var k := 1.0 - exp(-12.0 * delta)
	corps.rotation.y = lerp_angle(corps.rotation.y, cap, k)
	corps.rotation.x = lerpf(corps.rotation.x, -asin(clampf(_n.y, -0.3, 0.9)) if au_mur else 0.0, k)
	corps.position = corps.position.lerp(-Vector3(_n.x, 0, _n.z).normalized() * 0.07 if au_mur else Vector3.ZERO, k)
	if _cadrer > 0.0:
		_cadrer -= delta
		if not Casque.en_ville():     # la tête du joueur, elle, est déjà tournée où il veut
			joueur.lacet = lerp_angle(joueur.lacet, cap, 1.0 - exp(-6.0 * delta))


# --- Au sol et en l'air --------------------------------------------------------------------------

func _au_sol(delta: float) -> void:
	var ici := joueur.global_position
	_regarder_s_il_tombe(ici.y, delta)
	if pose():
		if _en_l_air > 0.25 and sommet - ici.y > HAUTE_CHUTE:
			_tomber(sommet - ici.y)
		sommet = ici.y
		_en_l_air = 0.0
		souffle = minf(souffle + REPRISE * (0.5 if joueur.essouffle else 1.0) * delta, capacite)
		_monter_la_marche(delta)
	else:
		sommet = maxf(sommet, ici.y)
		_en_l_air += delta
	# Sur un toit, les bottes tiennent mieux que sur l'herbe.
	var haut := ici.y - Relief.hauteur(ici.x, ici.z) if Relief.dehors(ici) else 0.0
	joueur.floor_max_angle = deg_to_rad(61.0 if haut > 2.0 else 46.0)
	if _perche and haut < 1.0:
		_perche = false


## Au creux de deux toits, il tremble sur place : douze centimètres au plus en presque une demi-seconde. Au sommet
## d'un saut, la même durée en fait bien davantage.
func _regarder_s_il_tombe(y: float, delta: float) -> void:
	_au_plus_bas = minf(_au_plus_bas, y)
	_au_plus_haut = maxf(_au_plus_haut, y)
	_depuis += delta
	if _depuis > 0.4:
		_cale = _au_plus_haut - _au_plus_bas < 0.12
		_depuis = 0.0
		_au_plus_bas = y
		_au_plus_haut = y
	if joueur.velocity.y > 1.0:
		_cale = false


func _tomber(h: float) -> void:
	derniere_chute = h
	if Relief.dehors(joueur.global_position):
		joueur.geste("atterrir", 0.55)
		Sons.jouer("chute", 2.0 if h > 9.0 else -3.0)
		tombe.emit(h)


## Un muret, une bordure, un perron : en poussant contre, il monte dessus tout seul.
func _monter_la_marche(delta: float) -> void:
	var vite := Vector2(joueur.velocity.x, joueur.velocity.z).length()
	var veut: Vector3 = joueur.voulu
	if veut.length() < 0.5 or vite > 1.6 or not joueur.is_on_wall() or not permis():
		_pousse = 0.0
		return
	_pousse += delta
	if _pousse < 0.12:
		return
	_pousse = 0.0
	var mur := _mur_devant(veut.normalized(), 0.7)
	if mur.is_empty():
		return
	var dessus := _dessus(mur["ou"], mur["n"], MARCHE, 0.12)
	if not dessus.is_empty() and not _raide(dessus["corps"], dessus["n"]):
		_n = mur["n"]
		_monter_sur(dessus, "franchir")


# --- Ce qu'on voit ---------------------------------------------------------------------------------

## Le bouton « Sauter » dit ce qu'il ferait ; l'anneau de souffle suit le roi.
func _nommer(delta: float) -> void:
	_dans -= delta
	if _dans <= 0.0:
		_dans = 0.12
		propose = "lâcher" if etat == MUR else ("grimper" if etat == RIEN and joueur.fardeau >= 1.0 and pose() and not chercher().is_empty() else "")
		if joueur.tactile and joueur.tactile.has_method("nommer_saut"):
			joueur.tactile.nommer_saut(propose)
	_affiche = move_toward(_affiche, 1.0 if etat != RIEN and _ensuite == MUR or etat == MUR or souffle < capacite - 1.0 else 0.0, delta * 3.0)
	_anneau.visible = _affiche > 0.01 and not joueur.passager and joueur.corps_visuel.visible
	if _anneau.visible and Casque.en_ville():
		_anneau.position = Vector2(640.0, 588.0)
		_anneau.queue_redraw()
	elif _anneau.visible:
		var camera := joueur.get_viewport().get_camera_3d()
		var ou := joueur.global_position + Vector3(0, 1.5, 0)
		if camera == null or camera.is_position_behind(ou):
			_anneau.visible = false
			return
		_anneau.position = camera.unproject_position(ou + camera.global_basis.x * 0.62)
		_anneau.queue_redraw()


func _dessiner() -> void:
	var part := clampf(souffle / capacite, 0.0, 1.0)
	var c := Color(0.55, 0.92, 0.42) if part > 0.5 else (Color(1.0, 0.80, 0.25) if part > 0.22 else Color(1.0, 0.35, 0.28))
	var fond := Color(0.09, 0.06, 0.17, 0.72 * _affiche)
	_anneau.draw_arc(Vector2.ZERO, 21.0, 0.0, TAU, 40, fond, 12.0, true)
	c.a = _affiche
	if part > 0.004:
		_anneau.draw_arc(Vector2.ZERO, 21.0, -PI / 2.0, -PI / 2.0 + TAU * part, maxi(int(40 * part), 3), c, 7.0, true)
