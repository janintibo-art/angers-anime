extends CanvasLayer
## Petits trafics (tout est inventé) : Tonton Griotte confie trois bouteilles de guignolet de
## contrebande, une liqueur de cerise sans vignette. Trois passants les attendent quelque part
## dans le centre : une cerise flotte au-dessus de leur tête. E pour livrer.
##
## Vu par un agent, ou livré à un client du guet en civil : flagrant délit. Bouteille perdue, bue
## ou confisquée : dette envers Griotte, et il connaît les Écorcheurs (bagarre.gd).
## Prix et répliques : rubrique « trafic » de donnees/survie.json.

const Modeles := preload("res://scripts/modeles.gd")
const Equipement := preload("res://scripts/equipement.gd")
const Sons := preload("res://scripts/sons.gd")
const Echoppes := preload("res://scripts/echoppes.gd")
const Tas := preload("res://scripts/maillage.gd")
const Relief := preload("res://scripts/relief.gd")

const BOUTEILLES := 3
const ARTICLE := "guignolet"

var survie: CanvasLayer
var histoire: Node3D
var joueur: CharacterBody3D

# État sauvegardé (par survie.gd). Les clients, eux, sont tirés au sort à chaque partie.
var etat := ""       # "", "livraison" ou "prime" (tout est livré, Griotte attend)
var perdues := 0     # bouteilles perdues depuis le départ
var livrees := 0
var tournees := 0    # tournées menées à bien

var clients: Array[Client] = []
var alea := RandomNumberGenerator.new()
var _temps := 0.0
var _prochaine_recherche := 0.0
var _retour: Label           # repère vers Griotte, une fois tout livré


class Client:
	var m: Object              # le passant (Mobile de vie.gd)
	var cerise: MeshInstance3D
	var repere: Label
	var civil := false         # un agent sans uniforme


func preparer(p_survie: CanvasLayer, p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	survie = p_survie
	histoire = p_histoire
	joueur = p_joueur
	layer = 19
	alea.randomize()
	_bric_a_brac()


## Le coin de Griotte : cageots de cerises, tonneau, lanterne et linge tendu entre les deux murs.
## `mur` : un point au pied du mur de droite ; `n` : vers la cour ; `le_long` : vers la rue.
func _bric_a_brac() -> void:
	var ville: Node3D = histoire.principal.ville
	var mur := Relief.au_sol(Vector3(318.72, 0, -191.0))
	var n := Vector3(-0.785, 0, 0.620)
	var le_long := Vector3(-0.620, 0, -0.785)
	var angle := atan2(-n.z, n.x)
	var bois := Color(0.72, 0.52, 0.33)
	var cerise := Color(0.80, 0.10, 0.16)
	var t := Tas.new()
	var corps := StaticBody3D.new()
	corps.name = "CoinDeGriotte"
	# [le long du mur, hauteur, tourné de] : deux cageots l'un sur l'autre, un troisième à côté.
	for k in 3:
		var c: Array = [[1.75, 0.0, 0.0], [1.70, 0.42, 0.14], [2.75, 0.0, -0.18]][k]
		var a: float = angle + float(c[2])
		var pied: Vector3 = mur + le_long * float(c[0]) + n * 0.46 + Vector3(0, float(c[1]), 0)
		var x := Vector3(cos(a), 0, -sin(a))
		var z := Vector3(sin(a), 0, cos(a))
		t.boite(pied + Vector3(0, 0.05, 0), Vector3(0.56, 0.06, 0.82), bois.darkened(0.25), a)
		for y in [0.13, 0.28]:
			for cote in [-1.0, 1.0]:
				t.boite(pied + x * (cote * 0.27) + Vector3(0, y, 0), Vector3(0.03, 0.11, 0.82), bois, a)
				t.boite(pied + z * (cote * 0.40) + Vector3(0, y, 0), Vector3(0.56, 0.11, 0.03), bois.lightened(0.08), a)
		for q in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
			t.boite(pied + x * (q.x * 0.25) + z * (q.y * 0.38) + Vector3(0, 0.20, 0), Vector3(0.05, 0.38, 0.05), bois.darkened(0.12), a)
		if k > 0:
			for i in 4:
				for j in 6:
					var r := 0.055 + 0.012 * ((i * 7 + j * 3) % 3)
					t.boule(pied + x * (-0.18 + 0.12 * i) + z * (-0.31 + 0.125 * j) + Vector3(0, 0.31 + 0.02 * ((i + j) % 3), 0), Vector3(r, r, r), cerise.lightened(0.10 * ((i + 2 * j) % 3)), 8, 5)
		if k != 1:
			_bloc(corps, pied + Vector3(0, 0.42 if k == 0 else 0.21, 0), Vector3(0.6, 0.84 if k == 0 else 0.42, 0.86), a)
	# Le tonneau, contre l'autre mur, avec deux verres.
	var tonneau := Relief.au_sol(Vector3(315.45, 0, -189.05))
	t.boule(tonneau, Vector3(0.30, 0.92, 0.30), Color(0.55, 0.36, 0.22), 14, 1, true)
	t.boule(tonneau + Vector3(0, 0.46, 0), Vector3(0.345, 0.40, 0.345), Color(0.60, 0.40, 0.25), 14, 6)
	for y in [0.10, 0.34, 0.58, 0.80]:
		var r := 0.315 if y in [0.10, 0.80] else 0.35
		t.boule(tonneau + Vector3(0, y, 0), Vector3(r, 0.05, r), Color(0.28, 0.28, 0.34), 14, 1, true)
	for q in [Vector2(-0.10, 0.08), Vector2(0.12, -0.05)]:
		t.boule(tonneau + Vector3(q.x, 0.92, q.y), Vector3(0.035, 0.08, 0.035), cerise.lightened(0.15), 8, 1, true)
	_bloc(corps, tonneau + Vector3(0, 0.46, 0), Vector3(0.66, 0.92, 0.66), 0.0)
	# Le linge qui sèche entre les deux maisons : trois chemises et une chaussette célibataire.
	var a0 := mur + le_long * 0.9 + n * 0.02 + Vector3(0, 3.35, 0)
	var a1 := Vector3(316.42, tonneau.y + 3.25, -189.30)
	var fil := a1 - a0
	var angle_fil := atan2(-fil.z, fil.x)
	t.boite((a0 + a1) * 0.5, Vector3(Vector2(fil.x, fil.z).length(), 0.02, 0.02), Color(0.25, 0.22, 0.30), angle_fil)
	var teintes := [Color(0.95, 0.93, 0.88), Color(0.40, 0.62, 0.80), Color(0.95, 0.72, 0.35)]
	for k in 3:
		var p := a0.lerp(a1, 0.20 + 0.25 * k)
		t.boite(p + Vector3(0, -0.36, 0), Vector3(0.36, 0.62, 0.05), teintes[k], angle_fil)
		t.boite(p + Vector3(0, -0.16, 0), Vector3(0.62, 0.20, 0.05), teintes[k].darkened(0.05), angle_fil)
	t.boite(a0.lerp(a1, 0.90) + Vector3(0, -0.20, 0), Vector3(0.10, 0.36, 0.05), cerise, angle_fil)
	# La lanterne au mur, et l'ardoise qui n'engage à rien.
	var lampe := mur + le_long * 2.1 + Vector3(0, 2.45, 0)
	t.boite(lampe + n * 0.14, Vector3(0.28, 0.05, 0.05), Color(0.22, 0.20, 0.28), angle)
	t.boite(lampe + n * 0.28 + Vector3(0, 0.03, 0), Vector3(0.24, 0.05, 0.24), Color(0.22, 0.20, 0.28), angle)
	var globe := SphereMesh.new()
	globe.radius = 0.09
	globe.height = 0.22
	globe.radial_segments = 12
	globe.rings = 6
	var lueur := StandardMaterial3D.new()
	lueur.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	lueur.albedo_color = Color(1.0, 0.80, 0.42)
	var verre := MeshInstance3D.new()
	verre.mesh = globe
	verre.material_override = lueur
	verre.position = lampe + n * 0.28 + Vector3(0, -0.11, 0)
	ville.add_child(verre)
	var ardoise := mur + le_long * 2.75 + Vector3(0, 1.30, 0)
	t.boite(ardoise + n * 0.03, Vector3(0.05, 0.62, 0.86), Color(0.50, 0.34, 0.23), angle)
	t.boite(ardoise + n * 0.055, Vector3(0.03, 0.54, 0.78), Color(0.16, 0.20, 0.20), angle)
	Echoppes.ecriteau(ville, "CERISES\nd'origine\ninconnue", ardoise + n * 0.08, atan2(n.x, n.z), 26, Color(0.96, 0.94, 0.88))
	var mi := MeshInstance3D.new()
	mi.mesh = t.maillage(false)
	mi.material_override = histoire.interieurs.call("mat_exterieur")
	ville.add_child(mi)
	ville.add_child(corps)


func _bloc(corps: StaticBody3D, centre: Vector3, taille: Vector3, angle: float) -> void:
	var forme := CollisionShape3D.new()
	var boite := BoxShape3D.new()
	boite.size = taille
	forme.shape = boite
	forme.position = centre
	forme.rotation.y = angle
	corps.add_child(forme)


func _donnees() -> Dictionary:
	return survie.donnees.get("trafic", {})


func _phrase(cas: String) -> String:
	var v: Variant = _donnees().get(cas, "")
	if v is Array:
		return String(v[alea.randi() % (v as Array).size()]) if not (v as Array).is_empty() else ""
	return String(v)


func etat_sauvegarde() -> Dictionary:
	return {"etat": etat, "perdues": perdues, "livrees": livrees, "tournees": tournees}


func charger(s: Dictionary) -> void:
	_congedier()
	etat = str(s.get("etat", ""))
	if not etat in ["livraison", "prime"]:
		etat = ""
	perdues = maxi(int(s.get("perdues", 0)), 0)
	livrees = maxi(int(s.get("livrees", 0)), 0)
	tournees = maxi(int(s.get("tournees", 0)), 0)


## Bouteilles encore dans le sac.
func restantes() -> int:
	return int(survie.sac.get(ARTICLE, 0))


## Effets « trafic:… » des dialogues de Griotte. Rend la phrase à afficher ensuite.
func effet(nom: String) -> String:
	match nom:
		"prendre":
			return commencer()
		"prime":
			return toucher_la_prime()
		"payer":
			return payer()
	return ""


func commencer() -> String:
	if etat != "":
		return ""
	var place := float(survie.donnees.get("poids_max", 12.0)) - float(survie.call("poids"))
	if place < BOUTEILLES * float((survie.call("article", ARTICLE) as Dictionary).get("poids", 0.8)):
		return _phrase("trop_lourd")
	for k in BOUTEILLES:
		survie.call("ajouter", ARTICLE)
	etat = "livraison"
	perdues = 0
	livrees = 0
	_prochaine_recherche = 0.0
	Sons.jouer("verre", -4.0)
	return _phrase("depart")


func toucher_la_prime() -> String:
	if etat != "prime":
		return ""
	etat = ""
	tournees += 1
	var prime := int(_donnees().get("prime", 600)) if perdues == 0 else 0
	survie.argent += prime
	if prime > 0:
		Sons.jouer("pieces", -4.0)
		return "Prime de Griotte : + %s" % survie.call("euros", prime)
	return ""


## Rembourse à Griotte les bouteilles perdues.
func payer() -> String:
	var somme := int(survie.larcin.dettes.get("griotte", 0))
	if somme <= 0:
		return ""
	if int(survie.argent) < somme:
		return "Il manque %s." % survie.call("euros", somme - int(survie.argent))
	survie.argent -= somme
	survie.larcin.dettes.erase("griotte")
	histoire.drapeaux.erase("dette_griotte")
	if etat == "prime":
		etat = ""   # tournée incomplète : ardoise effacée, mais pas de prime
	Sons.jouer("pieces", -4.0)
	return "Dette payée : %s" % survie.call("euros", somme)


## Des bouteilles s'en vont autrement qu'au client : Griotte les note sur son ardoise.
func perdre(n: int) -> void:
	if n <= 0:
		return
	perdues += n
	survie.larcin.dettes["griotte"] = int(survie.larcin.dettes.get("griotte", 0)) + n * int(_donnees().get("valeur", 500))
	histoire.drapeaux["dette_griotte"] = true
	if etat == "livraison" and restantes() == 0:
		_finir()


## Au poste, le sac est fouillé.
func confisquer() -> void:
	var n := restantes()
	for k in n:
		survie.call("retirer", ARTICLE)
	perdre(n)


func _finir() -> void:
	_congedier()
	etat = "prime" if livrees > 0 else ""


# --- Les clients ----------------------------------------------------------------------------------

func est_client(m: Object) -> bool:
	return client_de(m) != null


func client_de(m: Object) -> Client:
	for c in clients:
		if c.m == m:
			return c
	return null


## Autant de clients que de bouteilles, pris parmi les passants pas trop loin du roi.
func _chercher_des_clients() -> void:
	var vie: Node = histoire.principal.get_node_or_null("Vie")
	if vie == null:
		return
	var choix := []
	for m in vie.get("mobiles"):
		if m.sorte != "passant" or m.modele == null or est_client(m) or not (m.noeud as Node3D).visible:
			continue
		var d: float = (m.noeud as Node3D).global_position.distance_to(joueur.global_position)
		if d > 25.0:
			choix.append([d + alea.randf() * 60.0, m])
	choix.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
	var chance := int(_donnees().get("en_civil", 12))
	for paire in choix:
		if clients.size() >= restantes():
			return
		var c := Client.new()
		c.m = paire[1]
		c.civil = alea.randi_range(1, 100) <= chance
		c.cerise = MeshInstance3D.new()
		c.cerise.mesh = Modeles.maillage("cerise")
		c.cerise.material_override = Equipement.matiere()
		c.cerise.scale = Vector3.ONE * 1.6
		c.cerise.position.y = 2.15
		(c.m.noeud as Node3D).add_child(c.cerise)
		c.repere = _nouveau_repere()
		clients.append(c)


func _congedier() -> void:
	for c in clients.duplicate():
		_retirer(c)


func _retirer(c: Client) -> void:
	clients.erase(c)
	c.repere.queue_free()
	if is_instance_valid(c.cerise):
		c.cerise.queue_free()


## E devant un client : la bouteille change de main, discrètement si possible.
func livrer(m: Object) -> bool:
	var c := client_de(m)
	if c == null or not survie.call("retirer", ARTICLE):
		return false
	var d: Vector3 = (m.noeud as Node3D).global_position - joueur.global_position
	(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-d.x, -d.z)
	joueur.call("geste", "tendre", 0.8)
	histoire.call("_tourner_vers", m.noeud, joueur.global_position)
	m.pause = maxf(m.pause, 3.5)
	livrees += 1
	_retirer(c)
	Sons.jouer("verre", -6.0)
	var agent: bool = survie.guet.temoin_du_guet()
	if c.civil:
		histoire.annoncer(survie.bagarre.phrase_de(m, "civil", "trafic"), 5.5)
		survie.larcin.denoncer(2, m, true)
	else:
		var prix := int(_donnees().get("prix", 400))
		survie.argent += prix
		Sons.jouer("pieces", -6.0)
		var phrase := "%s\n+ %s" % [survie.bagarre.phrase_de(m, "vendu", "trafic"), survie.call("euros", prix)]
		if agent:
			phrase = _phrase("flagrant")
			survie.larcin.denoncer(2, null, true)
		elif restantes() == 0:
			phrase += "\n(Tout est livré : retournez voir Tonton Griotte.)"
		histoire.annoncer(phrase, 5.5)
	if restantes() == 0:
		_finir()
	histoire.sauvegarder()
	return true


# --- Déroulement ----------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if histoire == null or not histoire.get("pret"):
		visible = false
		return
	_temps += delta
	var dehors: bool = String(histoire.interieurs.get("dedans")) == ""
	visible = dehors and not histoire.occupe()
	_montrer_griotte()
	if etat != "livraison":
		return
	if clients.size() < restantes() and _temps >= _prochaine_recherche and dehors:
		_prochaine_recherche = _temps + 2.0
		_chercher_des_clients()
	for c in clients.duplicate():
		if not is_instance_valid(c.cerise) or c.cerise.is_queued_for_deletion():
			clients.erase(c)
			c.repere.queue_free()
			continue
		c.cerise.rotation.y = _temps * 2.0
		c.cerise.position.y = 2.15 + 0.07 * sin(_temps * 3.0)
		_placer(c.repere, c.cerise.global_position + Vector3(0, 0.25, 0), "●")


## Tout est livré : le chemin de la prime (ou de l'ardoise).
func _montrer_griotte() -> void:
	var griotte := histoire.pnj.get("griotte") as Node3D
	if etat != "prime" or griotte == null:
		if _retour:
			_retour.visible = false
		return
	if _retour == null:
		_retour = _nouveau_repere()
	_placer(_retour, griotte.global_position + Vector3(0, 2.4, 0), "Griotte,")


func _nouveau_repere() -> Label:
	var l: Label = histoire.call("_etiquette", 22)
	l.add_theme_color_override("font_color", Color(1.0, 0.45, 0.50))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l


## Repère à l'écran, comme les losanges de l'histoire : un mot et la distance.
func _placer(l: Label, p: Vector3, mot: String) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or not visible:
		return
	var ecran := get_viewport().get_visible_rect().size
	var pos := camera.unproject_position(p)
	if camera.is_position_behind(p):
		pos = Vector2(ecran.x - pos.x, ecran.y * 0.9)
	pos = pos.clamp(Vector2(40, 130), ecran - Vector2(400 if survie.call("_tactile") else 120, 150))
	var distance := p.distance_to(joueur.global_position)
	l.position = pos - Vector2(36, 30)
	l.text = "%s %d m" % [mot, int(distance)]
	l.visible = distance > 4.0 and not histoire.noms_caches
