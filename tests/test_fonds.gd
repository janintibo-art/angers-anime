extends "res://tests/test_dessous.gd"
## Tests des ardoisières (v45) : chaque chose répond, chaque chat se laisse caresser, l'escalier descend jusqu'au lac, la pelote
## sait quelle machine prendre, et toute l'histoire se joue, de la facture au soleil. Appelé par test_auto.gd avec --fonds-seuls ;
## à lancer avec « --headless --fixed-fps 60 ». --parties=lieux,chats,machines,passages,fil,trajet,corvees,lac,plouf,livre
## Les trois galeries se courent dans test_dessous.gd, avec toutes les autres.

const Mineurs := preload("res://scripts/mineurs.gd")
const Album := preload("res://scripts/album.gd")

const SALLES := ["halte", "recette", "chambre", "asaphe"]
## Quelqu'un se tient à ces points-là : le roi se met devant, pas dessus. La voie est à la draisine.
const PRIS := ["honorine", "seraphin", "blondine", "edmond", "asaphe", "voie"]
## D'où l'on marche tout droit vers chaque chat, dans le repère de sa salle ; celui de la galerie se voit de six mètres.
const VERS_LES_CHATS := {1: Vector3(11.3, 0.34, -1.8), 2: Vector3(6.6, 0, 11.6), 4: Vector3(31.6, 0, -15.5), 5: Vector3(48.1, 0, -0.15), 6: Vector3(17.0, -41.2, 0.5), 7: Vector3(8.3, 0, 0.5)}
## Quelques endroits de la grande chambre, d'où l'on va à pied d'un à l'autre.
const LA_BAS := {"la porte": Vector3(0, 0, 0), "la grande ardoise": Vector3(4.9, 0, -7.9), "la chaire": Vector3(33.0, 0, -15.15), "le billot": Vector3(6.5, 0, 9.3), "le quai": Vector3(17.9, -41.2, 2.0),
	"le fil": Vector3(13.0, 0, -3.9), "la rive": Vector3(60.7, -41.2, 2.0), "le vieux fond": Vector3(66.0, -41.2, -4.0)}
## Où l'on arrive avec chaque machine (les régions de fonds.gd, `_zone`).
const MENE := {"halte/draisine": 1, "recette/draisine": 0, "chambre/fil": 4, "chambre/fil_retour": 1, "chambre/bassicot": 2, "chambre/bassicot_bas": 1, "chambre/barque": 3, "chambre/barque_retour": 2}

var f: Fonds


func lancer(p_test: Node, p_histoire: Node) -> void:
	_preparer(p_test, p_histoire)
	f = d.fonds
	await _jouer({"lieux": _lieux, "chats": _chats, "machines": _machines, "passages": _passages, "fil": _fil, "trajet": _trajet, "corvees": _corvees, "lac": _lac, "plouf": _plouf, "livre": _livre}, "fonds")


# --- Les gestes ------------------------------------------------------------------------------------------------------------------

## Une partie prise en route : cette étape, et ce qui est déjà fait.
func _reprendre(etape: String, faits := []) -> void:
	var l := {"vue": 1}
	for k: String in faits:
		l[k] = 1
	f.charger({"etape": etape, "faits": l})


func _point(salle: String, nom: String) -> Transform3D:
	return Mineurs.repere("s_" + salle, nom)


func _aller_a(salle: String, nom: String) -> void:
	var p := _point(salle, nom)
	d.arriver_a(p.origin, p.basis.z)
	await _images(30)


## Devant quelqu'un, à cette distance ; rend ce que ferait la touche E.
func _face_a(id: String, loin: float) -> String:
	var r: Transform3D = f.cour._distribution()[id][2]
	d.arriver_a(r.origin + r.basis.z * loin, -r.basis.z)
	await _images(30)
	return d.action()


## Tout est fini, et il a de nouveau les pieds sur le sol.
func _libre(secondes := 40.0) -> bool:
	var oui := await _attendre(func() -> bool: return not d.occupe() and not h.dialogue.ouvert, secondes)
	await _images(10)
	return oui


## Joue au petit jeu qui commence : `main` le regarde à chaque image, et dit s'il faut appuyer. Rend le temps qu'il a pris.
func _jouer_au_jeu(main: Callable, secondes: float) -> float:
	if not await _attendre(func() -> bool: return f.petit_jeu != null and f.petit_jeu.en_jeu, 8.0):
		return INF
	var jeu: Node = f.petit_jeu
	var temps := 0.0
	for k in int(secondes * 60.0):
		if not is_instance_valid(jeu) or not jeu.en_jeu:
			return temps
		temps = jeu.temps
		if main.is_valid() and main.call(jeu):
			jeu.appuye()
		await t.get_tree().process_frame
	return INF


## Il redresse le balancier avant de pencher, comme quelqu'un qui a déjà marché sur un mur.
func _tenir_l_equilibre(jeu: Node) -> bool:
	_lacher()
	var e: float = jeu._a * 1.8 + jeu._w * 0.9
	if absf(e) > 0.01:
		Input.action_press(&"droite" if e < 0.0 else &"gauche", clampf(absf(e) * 1.5, 0.05, 1.0))
	return false


func _lacher() -> void:
	for a in [&"gauche", &"droite", &"avant", &"arriere"]:
		Input.action_release(a)


func _ramer(jeu: Node) -> bool:
	return jeu._pousse > jeu.GESTE * 0.9


# --- Ce qu'il y a dans chaque salle ------------------------------------------------------------------------------------------------

func _lieux() -> void:
	_reprendre("corvees")
	for nom: String in SALLES:
		for cle: String in Morceaux.fiches()["s_" + nom]["points"]:
			if not cle in PRIS:
				await _se_tenir(nom, cle)
	# Devant une chose, c'est elle qui répond, à chaque étape où elle a quelque chose à dire.
	for etape: String in Fonds.ETAPES:
		_reprendre(etape, ["soleil", "scene/facture", "scene/honorine_rencontre", "scene/honorine_quittance"])
		var ne_disent_rien := 0
		for nom: String in SALLES:
			var ecrits: Dictionary = Dessous.textes()["lieux"][nom]["points"]
			for cle: String in ecrits:
				if etape == "inconnu" and nom == "halte" and cle in ["facture", "banc"]:
					continue                # à deux pas du mur, la facture se lit toute seule
				if cle == "draisine":
					f.draisine = nom
				f.barque = "rive" if cle == "barque_retour" else "quai"
				await _aller_a(nom, cle)
				if f.permis(nom, cle):
					_verifier(d.action() == f.verbe(nom, cle, ecrits[cle]), "%s, %s, a l'etape %s : « %s » a la place" % [nom, cle, etape, d.action()])
				else:
					ne_disent_rien += 1
		_verifier(ne_disent_rien < 9, "a l'etape %s, %d choses ne repondent pas" % [etape, ne_disent_rien])
	# Et devant quelqu'un, c'est lui.
	_reprendre("corvees")
	for q in [["honorine", "à Honorine Créance"], ["seraphin", "à Séraphin Fendard"], ["blondine", "à Blondine Filin"], ["edmond", "à Edmond"]]:
		var verbe := await _face_a(q[0], 1.3)
		_verifier(verbe == "parler " + q[1], "devant %s : « %s »" % [q[0], verbe])
	_reprendre("traversee")
	var verbe := await _face_a("asaphe", 2.4)
	_verifier(verbe == "parler à Mémé Asaphe", "devant Asaphe : « %s »" % verbe)
	# Sur le banc de la halte, il s'assied vraiment.
	await _aller_a("halte", "banc")
	_verifier(d.servir() and joueur.get("assis"), "le banc de la halte ne l'accueille pas")
	joueur.call("se_lever")
	await _images(20)


## Il aperçoit un chat, il marche droit dessus, et il le caresse : sans que personne ne réponde à sa place.
func _chats() -> void:
	for etape in ["corvees", "fini"]:
		_reprendre(etape, ["soleil"])
		for k: int in Mineurs.CHATS:
			if VERS_LES_CHATS.has(k):
				d.arriver_a(Dessous.repere_de(Mineurs.CHATS[k][0]) * (VERS_LES_CHATS[k] as Vector3), Vector3.RIGHT)
			else:
				var l := Dessous.au_long(Mineurs.CHATS[k][0], (Mineurs.CHATS[k][1] as Vector3).x - 6.0)
				d.arriver_a(l[0], l[1])
			await _images(30)
			_verifier(f.cour.choses.has("chat_%d" % k), "chat %d : il n'est pas la" % k)
			var ou: Vector3 = f.cour.place_du_chat(k).origin
			var vu := false
			var avant := INF
			for tour in 40:
				var loin := Vector2(ou.x - joueur.global_position.x, ou.z - joueur.global_position.z).length()
				if d.action() == "caresser le chat":
					vu = true
					break
				if loin < 0.5 or (tour > 4 and avant - loin < 0.02):
					break
				avant = loin
				_tourne_vers(ou)
				Input.action_press(&"avant")
				await _images(12)
				Input.action_release(&"avant")
				await _images(10)
			_verifier(vu, "chat %d, a l'etape %s : a %.1f m de lui, « %s »" % [k, etape, Vector2(ou.x - joueur.global_position.x, ou.z - joueur.global_position.z).length(), d.action()])
			if vu:
				_verifier(d.servir() and f.chats.has(k), "chat %d : il ne se laisse pas caresser" % k)
				await _images(10)
		_verifier(f.chats.size() == 7, "%d chats sur 7" % f.chats.size())
	# Les sept, et Séraphin le remarque.
	_reprendre("corvees", ["scene/seraphin_rencontre"])
	for k: int in Mineurs.CHATS:
		f.chats[k] = true
	_verifier(f._scene_due("seraphin") == "chats_fin", "sept chats, et Seraphin n'en dit rien (%s)" % f._scene_due("seraphin"))


# --- Aller d'un bout à l'autre ------------------------------------------------------------------------------------------------------

## D'où que l'on soit, et où que l'on aille, la pelote propose une machine après l'autre, et l'on finit par arriver.
func _machines() -> void:
	var palier := Dessous.repere_de("chambre") * Vector3(32.6, -10.25, 15.2)
	var places := {0: _point("halte", "guichet").origin, 1: _point("chambre", "honorine").origin, 2: _point("chambre", "quai").origin, 3: _point("asaphe", "devant").origin, 4: _point("chambre", "cabane").origin, 5: palier}
	places[6] = _point("recette", "banc").origin
	for a: int in places:
		_verifier(f._zone(places[a]) == (1 if a == 6 else a), "region %d prise pour %d" % [a, f._zone(places[a])])
		for b: int in places:
			var ou: Vector3 = places[a]
			var but := f._zone(places[b])
			var prises := PackedStringArray()
			while prises.size() < 7:
				var r := f.relais(ou, places[b])
				if r.is_empty():
					break
				for cle: String in MENE:
					if (r["place"] as Vector3).distance_to(_point(cle.get_slice("/", 0), cle.get_slice("/", 1)).origin) < 0.1:
						prises.append(cle)
						ou = places[MENE[cle]]
						break
			# Par l'escalier, on va sur ses pieds de la corniche au quai.
			var arrive := f._zone(ou)
			_verifier(arrive == but or [arrive, but] in [[5, 1], [5, 2], [1, 5], [2, 5]], "de %d vers %d : %s, et l'on n'y est pas" % [a, b, prises])


## La corniche, l'escalier de la paroi jusqu'au lac, l'autre rive, et les trois petites salles.
func _passages() -> void:
	_reprendre("fini", ["soleil"])            # plus rien ne l'arrête en chemin
	for n in ["halte", "recette", "asaphe"]:
		await _passer_par(n)
	var fil := Sentiers._fil("chambre")
	var r := Dessous.repere_de("chambre")
	for voyage in [["la porte", "la chaire", 30.0], ["la chaire", "la grande ardoise", 30.0], ["la grande ardoise", "le billot", 20.0], ["le billot", "le quai", 60.0], ["le quai", "le fil", 70.0], ["la rive", "le vieux fond", 15.0]]:
		var points := PackedVector3Array()
		var bouts: Array = voyage.slice(0, 2).map(func(q: String) -> int: return Sentiers._proche(fil, r * (LA_BAS[q] as Vector3)))
		for k in 2:
			_verifier(fil[bouts[k]].distance_to(r * (LA_BAS[voyage[k]] as Vector3)) < 0.1, "la toile ne passe pas par %s" % voyage[k])
		Sentiers._tranche(points, "chambre", bouts[0], bouts[1])
		await _aller_de(points, "chambre, de %s a %s" % [voyage[0], voyage[1]], voyage[2])
		print("  chambre, de %s a %s : %d points" % [voyage[0], voyage[1], points.size()])


## Le fil d'or mène au but de chaque étape, ou à la machine qui y conduit ; et l'on peut le suivre en courant.
func _fil() -> void:
	var g: Node3D = h.guide
	# Depuis la rue : la plaque de Régine.
	d.charger({"ouvertes": ["roi"]})
	d.royaume.etape = "descente"
	joueur.global_position = Relief.au_sol(Vector3(-185, 0, 160), 0.2)
	g.suivre(f.but())
	_verifier(await _attendre(func() -> bool: return not g.chemin.is_empty(), 6.0), "aucun fil vers la halte")
	_verifier(g._etage == "roi" and not g.chemin.is_empty() and g.chemin[-1].distance_to(d.tampons.ou("roi")) < 3.0, "le fil ne va pas a la plaque (%s)" % g._etage)
	d.entrer("roi")
	for etape in [["inconnu", "", "halte/facture"], ["facture", "halte/guichet", "halte/draisine"], ["comptes", "recette/banc", "chambre/honorine"], ["traversee", "chambre/honorine", "chambre/bassicot"], ["traversee", "chambre/quai", "chambre/barque"],
		["traversee", "chambre/barque_retour", "asaphe/devant"], ["quittance", "asaphe/devant", "chambre/barque_retour"], ["quittance", "chambre/quai", "chambre/bassicot_bas"], ["quittance", "chambre/bassicot", "chambre/honorine"]]:
		_reprendre(etape[0], ["scene/honorine_rencontre", "scene/honorine_quittance"])
		if etape[1] != "":
			await _aller_a(String(etape[1]).get_slice("/", 0), String(etape[1]).get_slice("/", 1))
		g.suivre(f.but())
		await _images(40)
		var titre := "%s, depuis %s" % [etape[0], etape[1] if etape[1] != "" else "la plaque"]
		var but := _point(String(etape[2]).get_slice("/", 0), String(etape[2]).get_slice("/", 1)).origin
		_verifier(g._sous and not g.chemin.is_empty() and g.chemin[-1].distance_to(but) < 0.6, "%s : le fil finit a %.1f m du but" % [titre, g.chemin[-1].distance_to(but) if not g.chemin.is_empty() else INF])
		if g.chemin.size() < 4:
			continue
		var pire := 0.0
		for k in g.chemin.size() - 1:
			var sol := joueur.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(g.chemin[k] + Vector3(0, 1.0, 0), g.chemin[k] - Vector3(0, 2, 0), 1))
			if not sol.is_empty():                      # les morceaux du bout arrivent en marchant
				pire = maxf(pire, absf((sol["position"] as Vector3).y - g.chemin[k].y))
		_verifier(pire < 0.35, "%s : le fil flotte a %.2f m du sol" % [titre, pire])
		var points := Array(g.chemin.duplicate())
		var ou := await _suivre(points.slice(0, points.size() - 1), points.size() / 4.0 + 8.0)
		_verifier(ou == Vector3.INF or h.dialogue.ouvert, "%s : coince en suivant le fil, en %s" % [titre, str((joueur.global_position - Vector3(0, 700, 0)).snappedf(0.01))])
		print("  %s : %d m de fil" % [titre, points.size()])
		if h.dialogue.ouvert:
			await _parler()
		_verifier(await _libre(), "%s : reste occupe" % titre)
	# Une fois l'ardoise effacée, il n'y a plus de but : la pelote se range.
	_reprendre("fini", ["soleil"])
	await _images(40)
	_verifier(f.but().is_empty() and g.vise.is_empty(), "l'histoire finie, la pelote roule encore")
	# Et de la rue, chaque salle du bout de la ligne se trouve.
	d.sortir_direct()
	await _images(20)
	for lieu: String in SALLES:
		_verifier(g.itineraires(Vector3.ZERO, lieu).size() == 1 and g.tout_le_chemin(Vector3.ZERO, lieu).size() > 3, "aucun trajet vers %s" % lieu)
	g.cesser()


# --- L'histoire, de la facture au soleil ---------------------------------------------------------------------------------------------

## La facture, Bielle, six kilomètres de draisine, la première vue de la chambre, et le compte d'Honorine.
func _trajet() -> void:
	d.charger({})
	d.royaume.etape = "descente"
	d.entrer("roi")
	_verifier(f.etape == "inconnu", "depart a l'etape %s" % f.etape)
	# Sans Bielle, la draisine ne part pas ; et la facture se lit toute seule.
	await _aller_a("halte", "draisine")
	_verifier(d.action() == "prendre la draisine" and d.servir() and f.etape == "inconnu" and not f.occupe(), "la draisine part sans personne")
	var p := _point("halte", "facture")
	d.arriver_a(p.origin + p.basis.x * 1.6, p.basis.z)
	_verifier(await _attendre(func() -> bool: return h.dialogue.ouvert, 3.0), "la facture ne se lit pas")
	var dit := await _parler()
	_verifier(dit.size() == 5 and f.etape == "facture", "la facture : %d repliques, etape %s" % [dit.size(), f.etape])
	await _images(40)
	_verifier(f.cour.gens.has("bielle"), "Bielle n'est pas arrivee")
	await _aller_a("halte", "draisine")
	_verifier(d.servir() and h.dialogue.ouvert, "Bielle ne dit rien")
	dit = await _parler()
	_verifier(dit.size() > 6, "Bielle : %d repliques" % dit.size())
	var bons := [0]
	var temps := await _jouer_au_jeu(func(jeu: Node) -> bool:
		bons[0] = jeu.bons
		return absf(jeu.ecart()) < 0.1, 90.0)
	print("  draisine : %.0f s, %d coups justes" % [temps, bons[0]])
	_verifier(temps < 60.0 and bons[0] > 20, "la draisine : %.0f s, %d coups justes" % [temps, bons[0]])
	_verifier(await _libre() and f.etape == "comptes" and d.place.get("nom", "") == "recette", "au bout de la ligne : etape %s, dans %s" % [f.etape, d.place])
	_verifier(f.draisine == "recette" and f.ligne_connue(), "la draisine est restee a la halte")
	# Par la galerie, en suivant le fil ; la chambre se découvre toute seule, une fois.
	var points := Sentiers.trouver(joueur.global_position, "chambre")
	await _suivre(Array(points), points.size() / 4.0 + 10.0)
	_verifier(await _attendre(func() -> bool: return f.faits.has("vue"), 4.0) and f.pris(), "la grande vue ne vient pas")
	_verifier(await _libre(30.0) and not joueur.get("bloque"), "la grande vue ne finit pas")
	_verifier(joueur.is_on_floor() and f._zone(joueur.global_position) == 1, "apres la grande vue, il n'est plus sur la corniche")
	# Personne ne parle avant Honorine ; elle, elle n'attend pas qu'on l'aborde.
	_verifier(not f.a_dire("seraphin") and not f.a_dire("blondine"), "ils parlent avant Honorine")
	await _face_a("honorine", 2.4)
	_verifier(h.dialogue.ouvert, "Honorine ne l'arrete pas")
	dit = await _parler(1)
	_verifier(dit.size() > 9 and f.etape == "corvees", "Honorine : %d repliques, etape %s" % [dit.size(), f.etape])
	_verifier(f.a_dire("seraphin") and f.a_dire("blondine") and f.a_dire("edmond"), "apres Honorine, ils n'ont rien a dire")
	# On peut rentrer chez soi, et revenir : Bielle connaît le chemin.
	await _aller_a("recette", "draisine")
	_verifier(d.servir() and await _libre(20.0) and d.place.get("nom", "") == "halte" and f.draisine == "halte", "la draisine ne le ramene pas")
	await _aller_a("halte", "draisine")
	_verifier(d.servir() and await _libre(20.0) and d.place.get("nom", "") == "recette", "la draisine ne le remmene pas")
	# Et si l'on s'en va, elle rentre avec lui.
	d.sortir_direct()
	await _images(20)
	_verifier(not d.dedans() and f.draisine == "halte" and f.cour.gens.is_empty(), "il est sorti, et la draisine est restee la-bas")
	_verifier(joueur.global_position.distance_to(d.tampons.ou("roi")) < 3.0, "du bout de la ligne, il ne ressort pas chez Regine")


## Fendre, porter la soupe, faire taire l'Écho : trois croix sur l'ardoise.
func _corvees() -> void:
	_reprendre("corvees", ["scene/honorine_rencontre"])
	await _aller_a("chambre", "billot")
	# Séraphin d'abord : le billot renvoie à lui tant qu'on ne le connaît pas.
	_verifier(d.servir() and h.dialogue.ouvert, "Seraphin ne dit rien")
	await _parler()
	var temps := await _jouer_au_jeu(func(jeu: Node) -> bool: return jeu._frappe < 0.0 and absf(jeu._u) < 0.08, 60.0)
	_verifier(temps < 40.0 and await _libre() and f.records["fendre"] == 32 and f.ardoises == 32, "le bloc : %.0f s, %d ardoises" % [temps, f.records["fendre"]])
	_verifier(await _attendre(func() -> bool: return f.faits.has("corvee/fendre"), 12.0), "pas de croix pour le bloc")
	# À côté du milieu, ce n'est que du gravier ; et cela n'efface pas le record.
	await _aller_a("chambre", "billot")
	_verifier(d.servir(), "le billot ne sert qu'une fois")
	temps = await _jouer_au_jeu(func(jeu: Node) -> bool: return jeu._frappe < 0.0 and absf(jeu._u) > 0.85, 60.0)
	_verifier(temps < 40.0 and await _libre() and f.records["fendre"] == 32 and f.faits.get("graviers", 0) == 1, "le gravier : record %d, graviers %s" % [f.records["fendre"], f.faits.get("graviers", 0)])
	# La soupe : une chute pour voir, puis jusqu'au bout.
	await _face_a("blondine", 1.4)
	_verifier(d.servir() and h.dialogue.ouvert, "Blondine ne dit rien")
	await _parler()
	temps = await _jouer_au_jeu(func(_jeu: Node) -> bool:
		Input.action_press(&"droite", 1.0)
		return false, 40.0)
	_lacher()
	_verifier(temps < 30.0 and await _libre() and f.ploufs == 1 and d.place.get("nom", "") == "chambre", "penche d'un cote, il ne tombe pas (%.0f s, %d ploufs)" % [temps, f.ploufs])
	_verifier(joueur.is_on_floor() and f._zone(joueur.global_position) == 1, "apres sa chute, il n'est pas chez Blondine")
	await _aller_a("chambre", "fil")
	_verifier(d.action() == "monter sur le fil" and d.servir(), "le fil ne se prend pas : « %s »" % d.action())
	temps = await _jouer_au_jeu(_tenir_l_equilibre, 60.0)
	_lacher()
	_verifier(await _attendre(func() -> bool: return h.dialogue.ouvert, 6.0), "au bout du fil, Edmond ne dit rien (%.0f s)" % temps)
	await _parler()
	_verifier(await _attendre(func() -> bool: return f.faits.has("corvee/soupe"), 14.0) and f.records["soupe"] > 20, "la soupe : %d %%" % f.records["soupe"])
	print("  soupe : %.0f s, %d %%" % [temps, f.records["soupe"]])
	_verifier(f._zone(joueur.global_position) == 4, "il n'est pas sur le pilier d'Edmond")
	await _aller_a("chambre", "fil_retour")
	_verifier(d.action() == "reprendre le fil" and d.servir(), "le fil ne se reprend pas : « %s »" % d.action())
	temps = await _jouer_au_jeu(_tenir_l_equilibre, 60.0)
	_lacher()
	_verifier(temps < 45.0 and await _libre() and f._zone(joueur.global_position) == 1, "il ne rentre pas du pilier")
	# L'Écho : la mauvaise réponse le relance, la bonne le désarme.
	await _aller_a("chambre", "chaire")
	_verifier(d.action() == "parler à l'Écho" and d.servir() and h.dialogue.ouvert, "l'Echo ne repond pas")
	var dit := await _repondre_a_l_echo()
	_verifier(await _libre() and await _attendre(func() -> bool: return f.faits.has("corvee/echo"), 8.0), "l'Echo : %d repliques, et pas de croix" % dit)
	print("  Echo : %d repliques" % dit)
	_verifier(f.corvees_faites().size() == 3 and f.objectif() == String(f._effets("fonds_corvees_faites")[0]), "trois corvees faites, et l'objectif est « %s »" % f.objectif())
	await _images(20)
	var compte: Node = f.cour.choses["compte"].get_child(0)
	_verifier(compte.is_visible_in_tree(), "la grande ardoise ne se voit pas")
	# Il joue encore avec sa voix, puis il se lasse ; il ne redit rien.
	await _aller_a("chambre", "chaire")
	var fois := 0
	while f.permis("chambre", "chaire") and fois < 20:
		f.examiner("chambre", "chaire", joueur.global_position, 0.0)
		fois += 1
		await _images(4)
	_verifier(fois == 10, "l'Echo repond %d fois au lieu de dix" % fois)
	# Le compte y est : Honorine envoie chercher le reçu.
	await _face_a("honorine", 1.4)
	_verifier(d.servir() and h.dialogue.ouvert, "Honorine ne fait pas le compte")
	await _parler()
	_verifier(f.etape == "traversee", "le compte fait, etape %s" % f.etape)


## À chaque question, une mauvaise réponse d'abord ; rend le nombre de répliques.
func _repondre_a_l_echo() -> int:
	var vues := {}
	var n := 0
	while h.dialogue.ouvert and n < 80:
		var noeud: Dictionary = h.dialogue.noeuds[h.dialogue.courant]
		if h.dialogue.a_des_choix():
			var l: Array = h.dialogue._choix_de(noeud)
			var juste := 0
			for k in l.size():
				if "fonds:echo_bien" in (h.dialogue.noeuds[l[k]["vers"]] as Dictionary).get("effets", []):
					juste = k
			var question := String(h.dialogue.courant)
			h.dialogue.choisir(juste if vues.has(question) else (juste + 1) % l.size())
			vues[question] = true
		else:
			h.dialogue.avancer(true)
		n += 1
		await _images(2)
	_verifier(vues.size() >= 3, "l'Echo n'a pose que %d questions" % vues.size())
	return n


## Le bassicot, la barque, Mémé Asaphe, la quittance ; puis l'éponge, et le jour.
func _lac() -> void:
	var faites := ["scene/honorine_rencontre", "scene/honorine_compte", "corvee/fendre", "corvee/soupe", "corvee/echo"]
	_reprendre("traversee", faites)
	await _aller_a("chambre", "bassicot")
	_verifier(d.servir(), "le bassicot ne descend pas : « %s »" % d.action())
	var temps := await _jouer_au_jeu(Callable(), 40.0)
	_verifier(temps < 25.0 and await _libre() and f._zone(joueur.global_position) == 2 and joueur.is_on_floor(), "le bassicot ne l'amene pas au quai")
	await _aller_a("chambre", "barque")
	_verifier(d.servir(), "la barque ne part pas : « %s »" % d.action())
	temps = await _jouer_au_jeu(_ramer, 60.0)
	print("  barque : %.0f s" % temps)
	_verifier(temps < 40.0 and await _libre() and f._zone(joueur.global_position) == 3 and f.barque == "rive" and joueur.is_on_floor(), "la barque ne l'amene pas en face")
	var dit := PackedStringArray()
	await _face_a("asaphe", 2.4)
	_verifier(d.servir() and h.dialogue.ouvert, "Asaphe ne dit rien")
	dit = await _parler()
	_verifier(dit.size() > 10 and f.etape == "quittance", "Asaphe : %d repliques, etape %s" % [dit.size(), f.etape])
	await _aller_a("chambre", "barque_retour")
	_verifier(d.servir(), "la barque ne revient pas : « %s »" % d.action())
	temps = await _jouer_au_jeu(_ramer, 60.0)
	_verifier(temps < 40.0 and await _libre() and f._zone(joueur.global_position) == 2, "la barque ne le ramene pas")
	await _aller_a("chambre", "bassicot_bas")
	_verifier(d.servir(), "le bassicot ne remonte pas : « %s »" % d.action())
	temps = await _jouer_au_jeu(Callable(), 40.0)
	_verifier(temps < 25.0 and await _libre() and f._zone(joueur.global_position) == 1, "le bassicot ne le remonte pas")
	# Tout le monde l'attend devant la grande ardoise ; il a le reçu.
	_verifier(f.on_se_rassemble(), "personne ne l'attend")
	await _face_a("honorine", 2.4)
	_verifier(await _attendre(func() -> bool: return h.dialogue.ouvert, 3.0), "Honorine ne lit pas la quittance")
	await _parler()
	_verifier(await _attendre(func() -> bool: return f.petit_jeu != null and f.petit_jeu.en_jeu, 8.0), "la fin ne commence pas")
	temps = await _jouer_au_jeu(func(jeu: Node) -> bool: return not jeu._essuie, 150.0)
	print("  l'eponge et le jour : %.0f s" % temps)
	_verifier(temps < 120.0 and await _libre() and f.etape == "fini", "la fin : %.0f s, etape %s" % [temps, f.etape])
	_verifier(joueur.is_on_floor() and not joueur.get("bloque") and f._zone(joueur.global_position) == 1, "apres la fin, il n'est pas au bord du vide")
	_verifier(is_equal_approx(float(d.morceaux.parts[Fonds.CHAMBRE]), Fonds.PLEIN_JOUR) and not f.cour.choses.has("bouchon"), "le puits est encore bouche")
	await _face_a("honorine", 1.4)
	_verifier(d.servir() and h.dialogue.ouvert, "Honorine n'a plus rien a dire")
	await _parler()
	_verifier(f.faits.has("titre") and h.objets.has("semelles") and joueur.escalade.adresse > 1.2, "pas de semelles de corde")
	# Ce que la sauvegarde retient, et ce qu'elle remet en place.
	f.chats = {2: true, 5: true}
	f.records["soupe"] = 61
	var e: Dictionary = JSON.parse_string(JSON.stringify(d.etat()))
	d.sortir_direct()
	await _images(5)
	d.charger({})
	_verifier(f.etape == "inconnu" and joueur.escalade.adresse == 1.0 and f.chats.is_empty(), "un regne neuf garde l'ardoise du precedent")
	d.charger(e)
	_verifier(f.etape == "fini" and f.chats.size() == 2 and f.records["soupe"] == 61 and joueur.escalade.adresse > 1.2 and f.barque == "quai", "la sauvegarde oublie les ardoisieres")
	_verifier(e["ouvertes"].has("roi"), "quitte au bout de la ligne, il ne retrouverait pas la plaque")


# --- Plouf ------------------------------------------------------------------------------------------------------------------------------

func _plouf() -> void:
	_reprendre("corvees", ["scene/honorine_rencontre"])
	var r := Dessous.repere_de("chambre")
	# De la corniche au lac : il se mouille, on le compte, il se retrouve au quai.
	await _aller_a("chambre", "chaire")
	d.arriver_a(r * Vector3(27.0, 0.6, 3.0), r.basis.x)
	_verifier(await _attendre(func() -> bool: return f.occupe(), 8.0), "il ne tombe pas dans le lac")
	_verifier(await _libre(12.0) and f.ploufs == 1 and joueur.is_on_floor() and f._zone(joueur.global_position) == 2, "apres le plongeon : %d ploufs, region %d" % [f.ploufs, f._zone(joueur.global_position)])
	_verifier((joueur.get("corps_visuel") as Node3D).visible and joueur.is_physics_processing() and not joueur.get("bloque"), "le lac a garde le roi")
	# Du bord du quai, ce n'est qu'une baignade : elle ne compte pas.
	d.arriver_a(r * Vector3(27.0, -40.2, 3.0), r.basis.x)
	_verifier(await _attendre(func() -> bool: return f.occupe(), 4.0) and await _libre(12.0) and f.ploufs == 1, "une baignade compte pour un plongeon")
	# Sur les planches, il s'assomme un peu, et rien de plus.
	d.arriver_a(r * Vector3(16.4, -10.0, 5.0), r.basis.x)
	_verifier(await _attendre(func() -> bool: return joueur.is_on_floor() and joueur.global_position.y < r.origin.y - 40.0, 8.0), "il n'arrive pas sur le quai")
	await _images(60)
	_verifier(not f.occupe() and f.ploufs == 1 and d.dedans(), "la chute sur les planches tourne mal")
	# Une chute dans une galerie ou une petite salle : le filet le remet où il avait pied.
	await _aller_a("recette", "banc")
	var avant := joueur.global_position
	joueur.global_position += Vector3(0, -30, 0)
	_verifier(await _attendre(func() -> bool: return joueur.global_position.distance_to(avant) < 1.5 and joueur.is_on_floor(), 6.0), "sous la recette, rien ne le rattrape")


# --- Le livre du roi ----------------------------------------------------------------------------------------------------------------------

## Tout ce qui est écrit dans ce morceau de page.
func _lu(page: Node) -> String:
	var l := PackedStringArray()
	for c in page.find_children("*", "Label", true, false) + page.find_children("*", "Button", true, false):
		if c.is_visible_in_tree() and c.text != "":
			l.append(c.text)
	return "\n".join(l)


## La page dit où l'on en est, la carte montre où aller, et « Me guider » tend le fil.
func _livre() -> void:
	var livre: CanvasLayer = t.principal.menu
	var g: Node3D = h.guide
	h.drapeaux["guet_explique"] = true
	d.charger({"ouvertes": ["roi"]})
	d.royaume.etape = "descente"
	d.sortir_direct()
	await _images(10)
	for etape: String in Fonds.ETAPES:
		_reprendre(etape, ["soleil", "corvee/fendre"] if f.rang_de(etape) >= f.rang_de("corvees") else [])
		f.chats = {3: true}
		livre.ouvrir("quetes")
		await _images(18)
		var page: Control = livre._pages["quetes"]
		page.montrer("fonds")
		await _images(4)
		var mots := _lu(page)
		_verifier(mots.contains("L'ardoise du roi") and (f.objectif() == "" or mots.contains(f.objectif())), "le livre, a l'etape %s, ne dit pas quoi faire" % etape)
		_verifier(mots.contains(String(f._effets("chat_3")[0]).get_slice(".", 0)), "le livre ne nomme pas le chat trouve")
		livre.montrer("carte")
		await _images(4)
		var carte: Control = livre._pages["carte"]
		carte.montrer_le_plan()
		await _images(4)
		var buts: Array = carte._dessous().filter(func(q: Dictionary) -> bool: return q.get("but") == f)
		_verifier(buts.size() == (0 if etape == "fini" else 1), "a l'etape %s, la carte montre %d buts" % [etape, buts.size()])
		if not buts.is_empty():
			_verifier(buts[0]["lieu"] == f.but()["lieu"] and Vector2(buts[0]["place"].x, buts[0]["place"].z).length() < 4200.0, "a l'etape %s, le but est hors de la feuille" % etape)
			g.cesser()
			g.suivre(f.but())
			livre.fermer()
			_verifier(await _attendre(func() -> bool: return not g.chemin.is_empty(), 6.0) and g._etage == "roi", "a l'etape %s, « Me guider » ne mene pas a la plaque (%s)" % [etape, g._etage])
			g.cesser()
		else:
			livre.fermer()
		await _images(12)
	# Les quatre salles ont leur portrait, et leur fiche s'ouvre.
	for n: String in SALLES:
		d.vus[n] = true
		_verifier(Album.photo(n) != null and Album.rond(n) != null, "%s n'a pas de portrait" % n)
	livre.ouvrir("carte")
	await _images(18)
	for n: String in SALLES:
		livre._pages["carte"].montrer_un_dessous(n)
		await _images(6)
		var nom := String(Dessous.textes()["lieux"][n]["nom"])
		_verifier(_lu(livre._pages["carte"]).contains(nom), "la carte n'ouvre pas la fiche de %s" % n)
	livre.fermer()
	await _images(12)
	d.charger({})
