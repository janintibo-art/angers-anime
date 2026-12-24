extends RefCounted
## Tests de la musique et des bruits (v49). Appelé par test_auto.gd avec --sons-seuls, sans écran.
## --parties=fichiers,prises,maestro,paysage,sols,portes,prologue : seulement celles-là.

const Maestro := preload("res://scripts/maestro.gd")
const Paysage := preload("res://scripts/paysage.gd")
const Sons := preload("res://scripts/sons.gd")
const Relief := preload("res://scripts/relief.gd")
const Reseau := preload("res://scripts/reseau.gd")
const Cinematique := preload("res://scripts/cinematique.gd")

var t: Node             # test_auto.gd
var h: Node             # l'histoire
var joueur: CharacterBody3D
var sons: Node


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	joueur = h.joueur
	sons = Sons.instance
	var parties := {"fichiers": _fichiers, "prises": _prises, "maestro": _maestro, "paysage": _paysage, "sols": _sols, "portes": _portes, "prologue": _prologue}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await (parties[nom] as Callable).call()
			print("sons : %s teste" % nom)


func _verifier(bon: bool, quoi: String) -> void:
	t._verifier(bon, quoi)


func _attendre(secondes: float) -> void:
	for f in int(secondes * 60.0):
		await t.get_tree().physics_frame


func _existe(nom: String) -> bool:
	return ResourceLoader.exists(Sons.DOSSIER + nom + ".ogg")


# --- Tout ce qu'on nomme existe ------------------------------------------------------------------------------------

func _fichiers() -> void:
	for lieu in Maestro.REPERTOIRES:
		for air in Maestro.REPERTOIRES[lieu]:
			_verifier(_existe(Maestro.fichier(air)) and Maestro.TITRES.has(air), "l'air « %s » (%s) n'a pas de son, ou pas de titre" % [air, lieu])
	for air in Sons.TOUJOURS_PRETS + [Sons.AIR_DU_PROLOGUE, "musique_titre"]:
		_verifier(_existe(air), "il manque l'air %s" % air)
	for lieu in Sons.LIEUX.values() + Maestro.DEHORS + ["amis", "comptoir", "radio"]:
		_verifier(Maestro.REPERTOIRES.has(lieu), "pas de répertoire pour « %s »" % lieu)
	for fond in Paysage.FONDS.keys() + Paysage.SALLES.keys():
		_verifier(_existe(fond), "il manque le fond %s" % fond)
	for nom in Paysage.ECLATS.keys() + Paysage.DES_TOURS.keys():
		var chemin: String = nom if nom in Paysage.DE_LA_MAISON else "ville/" + nom
		sons._prise(chemin)
		_verifier((sons._prises[chemin] as Array).size() >= (1 if nom == "corne" else 2), "« %s » n'a pas assez de prises : %s" % [nom, sons._prises[chemin]])
	for sol in Sons.PAS:
		sons._prise("pas_" + sol)
		_verifier((sons._prises["pas_" + sol] as Array).size() >= 6, "pas assez de pas sur %s" % sol)
	for porte in Sons.PORTES.values():
		sons._prise(porte[0])
		_verifier((sons._prises[porte[0]] as Array).size() >= 2, "la porte %s claque toujours pareil" % porte[0])
	for k in 7:
		_verifier(_existe("ville/clochette_%d" % k), "il manque la clochette %d" % k)
	for nom in ["ville/volee", "ville/cloche_village", "grelots", "fil_lache", "boire", "jingle_bon", "jingle_objet", "jingle_quete", "jingle_faux", "porte"]:
		sons._prise(nom)
		_verifier((sons._prises[nom] as Array).size() >= 2, "« %s » n'a qu'une prise" % nom)
	for nom in ["ville/angelus", "ville/bourdon", "verse", "froisse", "siecles", "tissage", "feu"]:
		_verifier(_existe(nom), "il manque %s" % nom)


# --- Plusieurs prises : jamais deux fois de suite la même ----------------------------------------------------------------

func _prises() -> void:
	for nom in ["porte", "jingle_bon", "pas_herbe", "ville/merle", "ville/corne", "verse"]:
		var toutes := {}
		var avant := ""
		var redites := 0
		for k in 300:
			var p: String = sons._prise(nom)
			redites += int(p == avant)
			toutes[p] = int(toutes.get(p, 0)) + 1
			avant = p
		var n: int = (sons._prises[nom] as Array).size()
		_verifier(toutes.size() == n and (redites == 0 or n == 1), "« %s » : %d prises entendues sur %d, %d redites" % [nom, toutes.size(), n, redites])
		_verifier(toutes.values().max() - toutes.values().min() <= 2, "« %s » : une prise revient plus souvent (%s)" % [nom, toutes])
	_verifier(sons._hauteur("jingle_bon") == 1.0, "une petite phrase change de ton")


# --- Le maître de musique ------------------------------------------------------------------------------------------------

func _maestro() -> void:
	if FileAccess.file_exists(Maestro.MEMOIRE):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(Maestro.MEMOIRE))
	var m := Maestro.new()
	m.alea.seed = 49
	# Trois heures dans la rue, l'heure et le temps qu'il fait changent.
	var joues: Array[String] = []
	var silences: Array[float] = []
	var depuis := 0.0
	var tu := 0.0
	var dernier := ""
	var lieux := ["jour", "jour", "jour", "doree", "nuit", "nuit", "pluie", "jour", "loire", "hauteurs", "piste"]
	for s in 3 * 3600 * 2:
		var lieu: String = lieux[(s / 1400) % lieux.size()]
		var fini := dernier != "" and depuis > 105.0
		var air := m.conduire(lieu, 0.5, fini, depuis)
		if air != dernier:
			if air != "":
				joues.append(air)
				if joues.size() > 1:
					silences.append(tu)
				_verifier(air in Maestro.REPERTOIRES[lieu], "« %s » se joue quand il fait %s" % [air, lieu])
			depuis = 0.0
			tu = 0.0
			dernier = air
		depuis += 0.5
		tu += 0.5 if air == "" else 0.0
	var redites := 0
	for k in range(1, joues.size()):
		redites += int(joues[k] == joues[k - 1])
	var differents := {}
	for a in joues:
		differents[a] = true
	silences.sort()
	print("  trois heures dehors : %d airs, %d différents, silences de %d à %d s" % [joues.size(), differents.size(), silences[0], silences[-1]])
	_verifier(redites == 0, "%d airs joués deux fois de suite" % redites)
	_verifier(differents.size() >= 12, "seulement %d airs différents en trois heures" % differents.size())
	_verifier(silences[0] >= 8.0 and silences[-1] <= Maestro.SILENCES["rue"].y + 1.0, "silences de %.0f à %.0f s" % [silences[0], silences[-1]])
	# Dans un même lieu, on fait le tour du répertoire avant de réentendre un air.
	for lieu in Maestro.REPERTOIRES:
		var rep: Array = Maestro.REPERTOIRES[lieu]
		m = Maestro.new()
		var suite: Array[String] = []
		var avant := ""
		for s in 40000:
			var air := m.conduire(lieu, 0.5, avant != "", 100.0)
			if air != "" and air != avant:
				suite.append(air)
			avant = air
			if suite.size() >= rep.size() * 3:
				break
		var mauvais := 0
		for k in range(rep.size(), suite.size()):
			mauvais += int(suite.slice(k - rep.size() + 1, k).has(suite[k]))
		_verifier(suite.size() >= rep.size() * 3 and mauvais == 0, "%s : un air revient avant la fin du tour (%s)" % [lieu, suite])
	# D'une partie à l'autre, le maître se souvient : la première fois qu'on revient, un autre air ouvre la promenade.
	m = Maestro.new()
	var hier := _premier(m, "jour")
	_verifier(_premier(Maestro.new(), "jour") != hier, "deux parties de suite s'ouvrent sur « %s »" % hier)
	# La boutique : l'air de la rue attend dehors, et reprend où il en était.
	m = Maestro.new()
	var rue := _premier(m, "jour")
	m.conduire("comptoir", 0.1, false, 42.0)
	_verifier(m.air == "", "l'air de la rue entre dans la boutique")
	var dedans := _premier(m, "comptoir")
	_verifier(dedans in Maestro.REPERTOIRES["comptoir"], "« %s » dans la boutique" % dedans)
	var revenu := _premier(m, "doree")
	_verifier(revenu == rue and absf(m.reprise - 40.5) < 0.1, "en sortant, « %s » à %.1f s au lieu de « %s » à 40,5 s" % [revenu, m.reprise, rue])
	# Passé dix minutes, on ne reprend pas un air au milieu.
	m.conduire("comptoir", 0.1, false, 50.0)
	m.conduire("comptoir", 700.0, false, 0.0)
	_premier(m, "jour")
	_verifier(m.reprise == 0.0, "un air oublié depuis dix minutes reprend au milieu")
	# La pluie qui tombe ne coupe pas l'air en cours.
	var avant_la_pluie := m.air
	_verifier(m.conduire("pluie", 0.1, false, 10.0) == avant_la_pluie, "la pluie coupe la musique")
	# Le guet aux trousses : le maître se tait, puis reprend.
	m.conduire("", 0.1, false, 20.0)
	_verifier(m.air == "" and m.calme() == 0.0, "le maître joue pendant la poursuite")
	_verifier(_premier(m, "pluie") == avant_la_pluie, "après la poursuite, l'air ne reprend pas")
	# Un air ne plaît pas : on passe au suivant, tout de suite.
	var tous: Array = Maestro.REPERTOIRES["pluie"]
	m.changer(1)
	_verifier(m.air == tous[posmod(tous.find(avant_la_pluie) + 1, tous.size())] and m.conduire("pluie", 0.1) == m.air, "« %s » ne laisse pas sa place" % avant_la_pluie)
	m.changer(-1)
	_verifier(tous.find(avant_la_pluie) < 0 or m.air == avant_la_pluie, "on ne revient pas à l'air d'avant")
	# Après le prologue, le thème du roi.
	m.apres_le_prologue()
	var attente := 0.0
	while m.conduire("doree", 0.1) == "" and attente < 60.0:
		attente += 0.1
	_verifier(m.air == "promenade" and attente > 7.0 and attente < 12.0, "après le prologue : « %s » au bout de %.0f s" % [m.air, attente])


func _premier(m: Maestro, lieu: String) -> String:
	for s in 4000:
		if m.conduire(lieu, 0.1) != "":
			return m.air
	return ""


# --- Ce qu'on entend, selon l'endroit -----------------------------------------------------------------------------------

func _aller(x: float, z: float, haut := 0.0) -> void:
	joueur.global_position = Relief.au_sol(Vector3(x, 0, z), 0.3 + haut)
	joueur.velocity = Vector3.ZERO


## Les fonds qui s'entendent, du plus fort au plus faible.
func _fonds() -> Dictionary:
	var d := {}
	for nom in sons.paysage._lits:
		var l: AudioStreamPlayer = sons.paysage._lits[nom]
		if l.playing and l.volume_db > -40.0:
			d[nom.get_file()] = snappedf(l.volume_db, 0.1)
	return d


func _paysage() -> void:
	var p: Paysage = sons.paysage
	_verifier(p._carte.size() == p._nx * p._nz * 6, "la carte sonore a %d octets" % p._carte.size())
	_verifier(p._clochers.size() == 7 and p._tours.size() == 4, "%d clochers, %d tours" % [p._clochers.size(), p._tours.size()])
	h.principal.pluie = false
	h.principal.ambiance = 0
	joueur.process_mode = Node.PROCESS_MODE_DISABLED
	# [où, x, z, à quelle hauteur, l'heure, la pluie, ce qu'on doit entendre, ce qu'on ne doit pas entendre]
	var lieux := [
		["place du Ralliement", 322.0, -48.0, 0.0, 0, false, ["ambiance_ville", "lit_monde"], ["lit_eau", "lit_nuit", "ambiance_pluie", "lit_champs", "lit_vent"]],
		["au bord de la Maine", -300.0, -150.0, 0.0, 0, false, ["lit_eau", "lit_rue"], ["lit_nuit", "lit_vent", "lit_champs"]],
		["la même, la nuit sous la pluie", -300.0, -150.0, 0.0, 2, true, ["lit_eau", "ambiance_pluie"], ["lit_champs"]],
		["la Roche de Mûrs", 781.0, 7413.0, 0.0, 0, false, ["lit_champs", "lit_feuilles", "lit_eau"], ["lit_monde", "lit_rue", "lit_vent"]],
		["la tour Saint-Aubin, tout en haut", 176.5, 169.9, 48.0, 0, false, ["lit_vent"], ["lit_nuit", "ambiance_pluie"]],
		["place du Ralliement, la nuit", 322.0, -48.0, 0.0, 2, false, ["ambiance_ville", "lit_nuit"], ["lit_champs", "ambiance_pluie"]],
	]
	for l: Array in lieux:
		_aller(l[1], l[2], l[3])
		h.principal.ambiance = l[4]
		h.principal.pluie = l[5]
		await _attendre(7.0)
		var la := _fonds()
		print("  %s : %s" % [l[0], la])
		for nom in l[6]:
			_verifier(la.has(nom), "%s : on n'entend pas %s" % [l[0], nom])
		for nom in l[7]:
			_verifier(not la.has(nom), "%s : on entend %s" % [l[0], nom])
	h.principal.ambiance = 0
	h.principal.pluie = false
	# Les bruits isolés : trois minutes à chaque endroit, on note qui se fait entendre, et jamais plus de quatre à la fois.
	for l: Array in [["ville", 322.0, -48.0, 0], ["bord de l'eau", -300.0, -150.0, 0], ["campagne", 781.0, 7413.0, 0], ["nuit", -300.0, -150.0, 2]]:
		_aller(l[1], l[2])
		h.principal.ambiance = l[3]
		var vus := {}
		var tenus := {}
		var trop := 0
		for f in 180 * 5:
			p.ecouter(0.2, "", false, 60.0, false, "")
			for b in p._en_l_air:
				if is_instance_valid(b) and not tenus.has(b.get_instance_id()):
					tenus[b.get_instance_id()] = true
					var nom := String(b.stream.resource_path.get_file().get_basename())
					vus[nom.rstrip("0123456789").trim_suffix("_")] = int(vus.get(nom.rstrip("0123456789").trim_suffix("_"), 0)) + 1
			trop = maxi(trop, p._en_l_air.size())
			# Trois minutes passent en un instant : on fait taire à la main ceux qui auraient fini.
			if f % 12 == 11:
				for b in p._en_l_air:
					if is_instance_valid(b):
						b.queue_free()
				await t.get_tree().process_frame
		print("  trois minutes, %s : %s" % [l[0], vus])
		_verifier(vus.size() >= 5, "%s : seulement %s" % [l[0], vus])
		_verifier(trop <= Paysage.ENSEMBLE, "%d bruits à la fois" % trop)
		if l[3] == 2:
			_verifier(not (vus.has("merle") or vus.has("martinet") or vus.has("alouette") or vus.has("pigeon")), "des oiseaux du jour chantent la nuit : %s" % vus)
	h.principal.ambiance = 0
	joueur.process_mode = Node.PROCESS_MODE_INHERIT


# --- Sous les pieds -------------------------------------------------------------------------------------------------------

func _sols() -> void:
	var p: Paysage = sons.paysage
	joueur.process_mode = Node.PROCESS_MODE_DISABLED
	h.principal.pluie = false
	_verifier(p.sol("commerce_2", []) == "bois" and p.sol("chez_lucien", []) == "bois" and p.sol("logis", []) == "pierre", "le sol des salles")
	_verifier(p.sol("squat_quai", Sons.PLANCHERS) == "bois" and p.sol("squat_place", Sons.PLANCHERS) == "pierre", "le sol des squats")
	# Partout dans la ville : la chaussée n'est ni de l'herbe ni du gravier, une pelouse est de l'herbe.
	var alea := RandomNumberGenerator.new()
	alea.seed = 7
	var compte := {}
	for k in 400:
		var ou := Vector2(alea.randf_range(-700, 900), alea.randf_range(-600, 700))
		_aller(ou.x, ou.y, -0.3)
		p.altitude = 0.0
		for i in 6:
			p.ici[i] = p.lire(i, ou.x, ou.y)
		var sol := p.sol("", [])
		compte[sol] = int(compte.get(sol, 0)) + 1
		_verifier(sol in ["pierre", "herbe", "gravier"], "au sol, on marche sur « %s »" % sol)
		var pelouse: bool = h.principal.herbe._sur_herbe(ou.x, ou.y)
		_verifier((sol == "herbe") == pelouse, "en %s : « %s », pelouse %s" % [ou, sol, pelouse])
		if Reseau.sur_la_chaussee(ou, 0.0) and not pelouse:
			_verifier(sol == "pierre", "en %s, la chaussée est en « %s »" % [ou, sol])
	print("  quatre cents endroits : %s" % compte)
	_verifier(compte.get("herbe", 0) >= 10 and compte.get("gravier", 0) >= 10 and compte.get("pierre", 0) >= 200, "la part de chaque sol : %s" % compte)
	h.principal.pluie = true
	_aller(322.0, -48.0)
	p.altitude = 0.0
	_verifier(p.sol("", []) == "mouille", "sous la pluie, la place est sèche")
	h.principal.pluie = false
	joueur.process_mode = Node.PROCESS_MODE_INHERIT
	# Pour de vrai : il marche, et on entend ses pas.
	_aller(322.0, -48.0)
	await _attendre(0.6)
	Input.action_press(&"avant")
	var pas := {}
	for f in 180:
		await t.get_tree().physics_frame
		for b in sons._bruits:
			if b.playing and b.stream and "pas_" in b.stream.resource_path:
				pas[b.stream.resource_path.get_file()] = true
	Input.action_release(&"avant")
	print("  trois secondes de marche : %s" % [pas.keys()])
	_verifier(pas.size() >= 3 and pas.keys().all(func(n: String) -> bool: return n.begins_with("pas_pierre") or n.begins_with("pas_gravier") or n.begins_with("pas_herbe")), "ses pas sur la place : %s" % [pas.keys()])


# --- Les portes, et la musique qui change de pièce ------------------------------------------------------------------------------

func _entendus() -> Array:
	var l := []
	for b in sons._bruits:
		if b.playing and b.stream:
			l.append(b.stream.resource_path.get_file().get_basename())
	return l


func _portes() -> void:
	var interieurs: Node = h.interieurs
	# [la salle, ce qu'on doit entendre en y entrant, le fond, le répertoire]
	for l: Array in [["commerce_2", ["porte_boutique", "clochette"], "salle_boutique", "comptoir"], ["logis", ["porte_lourde"], "salle_pierre", "cour"], ["theatre", ["porte"], "ambiance_salle", "theatre"]]:
		if not interieurs.portes.has(l[0]):
			_verifier(false, "pas de porte pour %s" % l[0])
			continue
		for b in sons._bruits:
			b.stop()
		interieurs.entrer_direct(l[0])
		await t.get_tree().process_frame
		await t.get_tree().process_frame
		var la := _entendus()
		for nom in l[1]:
			_verifier(la.any(func(n: String) -> bool: return n.begins_with(nom)), "%s : on entend %s, pas « %s »" % [l[0], la, nom])
		await _attendre(6.0)
		var fonds := _fonds()
		_verifier(fonds.size() == 1 and fonds.has(l[2]), "%s : le fond est %s" % [l[0], fonds])
		_verifier(sons.maestro.lieu == l[3] and sons.maestro.air in Maestro.REPERTOIRES[l[3]], "%s : le maître joue « %s » (%s)" % [l[0], sons.maestro.air, sons.maestro.lieu])
		_verifier(sons._musiques[sons._musique_active].stream != null and sons._piste == Maestro.fichier(sons.maestro.air), "%s : la piste est « %s »" % [l[0], sons._piste])
		interieurs.sortir_direct(false)
		await _attendre(4.0)
		_verifier(not _fonds().has(l[2]), "dehors, on entend encore %s" % l[2])
	_verifier(sons._cache.size() < 400, "%d sons gardés en mémoire" % sons._cache.size())
	var lourds := 0
	for cle in sons._cache:
		lourds += int(String(cle).begins_with(Maestro.DOSSIER))
	_verifier(lourds <= 5, "%d airs gardés en mémoire" % lourds)


# --- Le prologue ----------------------------------------------------------------------------------------------------------------

func _prologue() -> void:
	var principal: Node3D = h.principal
	var place := joueur.global_position
	# Passé à toutes les secondes : le roi finit toujours debout près de sa statue, et tout est rendu.
	for quand: float in [0.0, 0.3, 2.0, 9.0, 17.2, 20.0, 24.5, 26.0, 28.3, 29.9, 30.6, 31.5, 33.0, 36.0]:
		Cinematique.desactive = false
		principal._cinematique(h.interieurs)
		var c: Node = principal.get_node("Cinematique")
		if quand > 0.0:
			await c._a(quand)
			_verifier(sons._piste == Sons.AIR_DU_PROLOGUE, "à %.1f s, on entend « %s »" % [quand, sons._piste])
		c.terminer()
		await t.get_tree().process_frame
		await t.get_tree().process_frame
		_verifier(joueur.visible and h.interieurs.dedans == "" and joueur.process_mode == Node.PROCESS_MODE_INHERIT, "prologue passé à %.1f s : le roi n'est pas rendu" % quand)
		_verifier(joueur.global_position.distance_to(place) < 200.0 and Relief.dehors(joueur.global_position), "prologue passé à %.1f s : le roi est en %s" % [quand, joueur.global_position])
		_verifier(principal.get_node_or_null("Cinematique") == null, "prologue passé à %.1f s : la scène reste" % quand)
		_verifier(sons._piste != Sons.AIR_DU_PROLOGUE, "prologue passé à %.1f s : sa musique continue" % quand)
	# En entier, sur ses rendez-vous.
	Cinematique.desactive = false
	principal._cinematique(h.interieurs)
	var c: Node = principal.get_node("Cinematique")
	await c._a(17.9)
	_verifier(c.anim.current_animation == "boire", "à 17,9 s, le roi ne boit pas (%s)" % c.anim.current_animation)
	await c._a(29.0)
	_verifier(is_instance_valid(c.portail) and c.portail.visible and not c.acteur.visible, "à 29 s, la porte se tisse et le roi n'est pas encore là")
	await c._a(29.9)
	var derriere: float = (c.acteur.global_position - c.portail.global_position).dot(c.acteur.global_basis.z)
	_verifier(c.acteur.visible and derriere > 0.0, "à 29,9 s, il devrait être derrière la toile (%.2f m)" % derriere)
	await c._a(30.5)
	derriere = (c.acteur.global_position - c.portail.global_position).dot(c.acteur.global_basis.z)
	_verifier(c.anim.current_animation == "marche" and derriere < -0.3, "à 30,5 s, il devrait marcher devant (%.2f m, %s)" % [derriere, c.anim.current_animation])
	await c._a(32.0)
	_verifier(c.acteur.global_position.distance_to(c.depart) < 0.35, "à 32 s, il n'est pas à sa place")
	var fin := 0.0
	while principal.get_node_or_null("Cinematique") != null and fin < 20.0:
		await t.get_tree().process_frame
		fin += 1.0 / 60.0
	_verifier(absf(32.0 + fin - Cinematique.FIN) < 0.3, "le prologue dure %.1f s" % (32.0 + fin))
	_verifier(joueur.visible and sons._queue_du_prologue, "sa musique ne finit pas sa phrase")
	sons._fini = true
	await _attendre(0.2)
	_verifier(not sons._queue_du_prologue and sons.maestro.d_abord == "promenade", "le thème du roi n'attend pas son tour")
	Cinematique.desactive = true
