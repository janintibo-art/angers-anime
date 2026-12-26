extends RefCounted
## Tests du livre du roi, des règnes et du guide (v40).
## Appelé par test_auto.gd avec --menus-seuls ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=pages,manette,habits,carte,regnes,quetes,mots,fil,trajets : seulement celles-là.

const Parties := preload("res://scripts/parties.gd")
const Chronique := preload("res://scripts/chronique.gd")
const Chemin := preload("res://scripts/chemin.gd")
const Relief := preload("res://scripts/relief.gd")
const Sons := preload("res://scripts/sons.gd")
const Perso := preload("res://scripts/personnage.gd")
const Transports := preload("res://tests/test_transports.gd")
const ECRANS := [Vector2i(1560, 720), Vector2i(1280, 720), Vector2i(1024, 768), Vector2i(1720, 720)]

var t: Node             # test_auto.gd
var h: Node3D           # l'histoire
var s: CanvasLayer      # la survie
var tr_: CanvasLayer    # les transports
var vie: Node3D
var livre: CanvasLayer  # menu_roi.gd
var guide: Node3D
var joueur: CharacterBody3D
var aides: RefCounted   # les gestes des essais de transports


func lancer(p_test: Node, p_histoire: Node) -> void:
	t = p_test
	h = p_histoire
	s = h.survie
	tr_ = s.transports
	joueur = h.joueur
	guide = h.guide
	livre = t.principal.menu
	vie = t.principal.get_node("Vie")
	aides = Transports.new()
	for cle in ["t", "h", "s", "tr_", "vie", "joueur"]:
		aides.set(cle, get(cle))
	h.drapeaux["guet_explique"] = true
	t.get_window().size = ECRANS[0]
	for f in 900:
		if Chemin.pret():
			break
		await t.get_tree().process_frame
	t._verifier(Chemin.pret(), "les rues à pied ne se chargent pas")
	var parties := {"pages": _pages, "manette": _manette, "habits": _habits, "carte": _carte, "regnes": _regnes, "quetes": _quetes, "mots": _mots, "fil": _fil, "trajets": _trajets}
	var voulues := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parties="):
			voulues = a.trim_prefix("--parties=").split(",")
	for nom in parties:
		if voulues.is_empty() or nom in voulues:
			await aides._table_rase()
			await (parties[nom] as Callable).call()
			if livre.ouvert:
				livre.fermer()
			print("menus : %s teste" % nom)


# --- Aides ----------------------------------------------------------------------------------

func _images(n: int) -> void:
	for f in n:
		await t.get_tree().process_frame


func _ouvrir(page: String) -> Control:
	var ferme: bool = not livre.ouvert
	livre.ouvrir(page)
	await _images(18 if ferme else 3)      # le livre monte à l'écran en un quart de seconde
	t._verifier(livre.ouvert and livre.page == page, "le livre ne s'ouvre pas à la page « %s »" % page)
	return livre._pages[page]


## Le bouton ou le carton qui porte ces mots.
func _bouton(dans: Node, mots: String) -> Button:
	for b in dans.find_children("*", "Button", true, false):
		if not b.is_visible_in_tree():
			continue
		if b.text.begins_with(mots):
			return b
		for l in b.find_children("*", "Label", true, false):
			if l.text.begins_with(mots):
				return b
	return null


func _presser(dans: Node, mots: String) -> void:
	var b := _bouton(dans, mots)
	t._verifier(b != null, "pas de bouton « %s »" % mots)
	if b:
		b.pressed.emit()
		await _images(3)


func _lu(page: Node) -> String:
	var l := PackedStringArray()
	for c in page.find_children("*", "Label", true, false) + page.find_children("*", "Button", true, false):
		if c.is_visible_in_tree() and c.text != "":
			l.append(c.text)
	return "\n".join(l)


## Une partie bien avancée : de quoi remplir chaque page.
func _vecu() -> void:
	for q in ["Q01", "Q02", "Q03"]:
		h.quetes[q] = "finie"
		for o in h.donnees["quetes"][q]["objectifs"]:
			h.faits["%s.%s" % [q, o["id"]]] = true
	h.quetes["Q04"] = "active"
	for id in h.donnees["objets"]:
		h.objets[id] = true
	for id in s.donnees["articles"]:
		s.sac[id] = 2
	for id in ["casquette", "echarpe", "bouee", "cabas", "nez_rouge", "lunettes"]:
		s.mettre(id)
	var lieux: Dictionary = h.domaine.fiche["lieux"]
	for nom in lieux.keys().slice(0, 4):
		h.faits["domaine." + nom] = true
	for nom in (h.couchant.fiche["lieux"] as Dictionary).keys().slice(0, 5):
		h.faits["couchant." + nom] = true
	for c in h.donnees["curiosites"].keys().slice(0, 9):
		h.vus[c] = true
	s.larcin.delits = 2
	s.larcin.dettes["griotte"] = 1250
	_connaitre_du_monde()
	Chronique.compte = {"duree": 7300.0, "metres": 14210.0, "repas": 7.0, "aumones": 3.0, "bavardages": 21.0, "trajets": 4.0, "victoires": 1.0, "defaites": 1.0,
		"fouilles": 5.0, "chutes": 2.0, "assis": 190.0}


## Des amis, une brouille, des messages en poche, et des rumeurs qui courent.
func _connaitre_du_monde() -> void:
	var r: Node = h.rumeur
	var liens := {"ginette": 58.0, "achille": 84.0, "norbert": 31.0, "boulangere": 35.0, "sifflet": -31.0, "pixel": 52.0, "karim": 4.0, "tampon": -12.0, "clotilde": 22.0, "chef_gare": 12.0}
	for id in liens:
		r.connus[id] = true
		var c: RefCounted = r.cerveaux[id]
		c.lien = liens[id]
		c.rencontres = 3
		for e in c.dit["episodes"]:
			c.retenir(e["dit"][0])
		if c.dit.has("question"):
			c.reponses["question"] = c.dit["question"]["r"][0]["cle"]
	r.cerveaux["achille"].retenir(r.cerveaux["achille"].dit["secret"]["dit"][0])
	r.cerveaux["ginette"].recus = {"pain": 200.0, "echarpe": 220.0, "canette": 230.0}
	r.cerveaux["sifflet"].noter("faute")
	r.messages = {"ginette>paulette": 1, "clotilde>achille": 2}
	for n in ["grimpe", "vol", "evasion"]:
		r._arrive(n, "")
		# Soixante tours au moins. Avec un seul témoin, dans une ville de 165 habitants, la nouvelle peut dormir un moment :
		# on lui laisse alors le temps de faire son chemin, puisque c'est ce chemin que la page doit montrer.
		var tours := 0
		while tours < 60 or (tours < 900 and r.cerveaux.values().filter(func(c: RefCounted) -> bool: return c.sait.has(n)).size() < 6):
			Chronique.compte["duree"] = Chronique.valeur("duree") + 6.0
			r.tour()
			tours += 1


# --- Les pages, sur tous les écrans ---------------------------------------------------------

## Tout ce qui ne défile pas est entier sur le livre, et aucun bouton n'en cache un autre.
func _tenir(ou: String) -> void:
	var ecran := t.get_viewport().get_visible_rect()
	var feuille: Rect2 = livre._livre.get_global_rect()
	t._verifier(ecran.encloses(feuille), "%s : le livre sort de l'écran (%s)" % [ou, feuille])
	var vus := []
	for c in livre._dedans.find_children("*", "Control", true, false):
		if not c.is_visible_in_tree() or not (c is Button or c is Label or c is TextureRect or c is LineEdit) or _defile(c):
			continue
		var r: Rect2 = c.get_global_rect()
		if r.size.x < 1.0 or r.size.y < 1.0:
			continue
		t._verifier(feuille.grow(2.0).encloses(r), "%s : %s « %s » dépasse du livre (%s dans %s)" % [ou, c.get_class(), c.get("text"), r, feuille])
		if c is Button:
			for v in vus:
				t._verifier(not r.grow(-2.0).intersects(v[0]), "%s : « %s » et « %s » se chevauchent" % [ou, _nom(c), v[1]])
			vus.append([r, _nom(c)])


func _nom(b: Control) -> String:
	if b.text != "":
		return b.text
	var l := b.find_children("*", "Label", true, false)
	return l[0].text if not l.is_empty() else b.tooltip_text


func _defile(c: Node) -> bool:
	while c != livre._dedans:
		# La carte aussi coupe ce qui dépasse : ses noms glissent avec elle.
		if c is ScrollContainer or (c is Control and c.clip_contents):
			return true
		c = c.get_parent()
	return false


func _pages() -> void:
	for moment in ["au réveil", "bien plus tard"]:
		if moment != "au réveil":
			_vecu()
		for ecran in ECRANS:
			t.get_window().size = ecran
			await _images(2)
			for page in livre.PAGES:
				var p := await _ouvrir(page)
				var ou := "%s, %s, %s" % [moment, ecran, page]
				_tenir(ou)
				match page:
					"sac":
						if moment != "au réveil":
							for id in ["guignolet", "bouquet", "epee", "couronne_fleurs", "ecu"]:
								p.choisir(id)
								await _images(2)
								_tenir(ou + ", " + id)
					"quetes":
						for cle in ["Q01", "sceaux", "domaine", "couchant", "sommets", "curiosites"]:
							p.montrer(cle)
							await _images(2)
							_tenir(ou + ", " + cle)
					"gens":
						for id in ["ginette", "achille", "sifflet", "pixel", "mireille", "clovis"]:
							p.montrer(id)
							await _images(3)
							_tenir(ou + ", " + id)
						t._verifier(p.reculer() and p.choisi == "" and not p._fiche.visible, ou + " : Retour ne ramène pas à la toile")
						p._tourner_vers("dit")
						if moment != "au réveil":
							p._suivre("vol")
							t._verifier(p._toile._ordre.size() > 3, ou + " : la rumeur n'a pas de trajet (%d le savent)" % p._toile._ordre.size())
						await _images(3)
						_tenir(ou + ", les rumeurs")
						p._tourner_vers("gens")
					"regne":
						for cle in ["flaner", "grimoire", ""]:
							p._aller(cle)
							await _images(2)
							_tenir(ou + ", panneau " + cle)
					"carte":
						p.montrer_un_lieu("domaine", "La Roche de Mûrs")
						await _images(3)
						_tenir(ou + ", une fiche")
						p.reculer()
						await _images(2)
						p._aller(p._recherche)
						await _images(3)
						_tenir(ou + ", la recherche")
						p.reculer()
						await _images(2)
				livre.fermer()
				await _images(1)
	t.get_window().size = ECRANS[0]
	t._verifier(not t.get_tree().paused and not t.get_viewport().disable_3d, "le livre refermé laisse le jeu en pause")
	# Les touches : I, M, J, L, Échap ; la même referme, une autre tourne la page.
	for x in [[KEY_I, "sac"], [KEY_M, "carte"], [KEY_J, "quetes"], [KEY_L, "gens"], [KEY_ESCAPE, "regne"]]:
		await _touche(x[0])
		t._verifier(livre.ouvert and livre.page == x[1], "la touche %s n'ouvre pas « %s »" % [OS.get_keycode_string(x[0]), x[1]])
		await _touche(x[0])
		t._verifier(not livre.ouvert, "la touche %s ne referme pas le livre" % OS.get_keycode_string(x[0]))
	await _touche(KEY_I)
	await _touche(KEY_M)
	t._verifier(livre.ouvert and livre.page == "carte", "M ne passe pas du sac à la carte")
	await _touche(KEY_ESCAPE)
	t._verifier(not livre.ouvert, "Échap ne referme pas la carte")


## Sans souris ni doigt : ouvrir, tourner les pages, choisir, et ne jamais perdre la main.
func _manette() -> void:
	_vecu()
	await _bouton_de_manette(JOY_BUTTON_START)
	await _images(18)
	t._verifier(livre.ouvert and livre.page == "regne", "Start n'ouvre pas le règne")
	for page in ["sac", "carte", "quetes", "gens", "regne"]:
		await _bouton_de_manette(JOY_BUTTON_RIGHT_SHOULDER)
		t._verifier(livre.page == page, "la gâchette n'arrive pas à la page « %s »" % page)
		var vus := {}
		for b in [JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_UP]:
			await _bouton_de_manette(b)
			var f := t.get_viewport().gui_get_focus_owner()
			t._verifier(f != null and livre._livre.is_ancestor_of(f), "%s : à la manette, plus rien n'est choisi" % page)
			vus[[f, f.get("_vise")]] = true      # sur la toile, la croix va de portrait en portrait
		t._verifier(vus.size() >= 3, "%s : la croix ne choisit que %d boutons" % [page, vus.size()])
	# Un marque-page se pose et s'ouvre : son bouton disparaît, la croix en retrouve un tout près.
	var place: int = Parties.place
	var fichier: String = h.get_script().fichier
	Parties.preparer()
	Parties.place = 5
	h.get_script().fichier = Parties.fichier(5)
	h.sauvegarder()
	var p := await _ouvrir("regne")
	_bouton(p, "Marque-page I, libre").grab_focus()
	await _bouton_de_manette(JOY_BUTTON_A)
	t._verifier(not Parties.fiche(5, 1).is_empty(), "A ne pose pas le marque-page")
	await _bouton_de_manette(JOY_BUTTON_DPAD_DOWN)
	var ici := t.get_viewport().gui_get_focus_owner()
	t._verifier(ici != null and p._droite.is_ancestor_of(ici), "le marque-page posé, la croix repart de l'autre côté du livre")
	await _bouton_de_manette(JOY_BUTTON_B)
	t._verifier(not livre.ouvert, "B ne referme pas le livre")
	Parties.effacer(5)
	Parties.place = place
	h.get_script().fichier = fichier


func _bouton_de_manette(b: JoyButton) -> void:
	for pose in [true, false]:
		var e := InputEventJoypadButton.new()
		e.button_index = b
		e.pressed = pose
		e.pressure = 1.0 if pose else 0.0
		Input.parse_input_event(e)
		await _images(2)


func _touche(k: Key) -> void:
	for pose in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = k
		e.keycode = k
		e.pressed = pose
		Input.parse_input_event(e)
		await _images(2)


# --- Le sac et les habits -------------------------------------------------------------------

func _habits() -> void:
	var corps: Node3D = joueur.corps_visuel
	var places := {}
	for id in s.donnees["articles"]:
		var a: Dictionary = s.donnees["articles"][id]
		if a["categorie"] != "habit":
			continue
		places[a["place"]] = true
		t._verifier(s.ajouter(id), "l'habit « %s » n'entre pas dans le sac" % id)
		s.mettre(id)
		t._verifier(s.tenue.get(a["place"], "") == id, "« %s » ne se porte pas" % id)
		var vu := corps.find_children("*", "BoneAttachment3D", true, false).filter(func(a3: Node) -> bool: return a3.get_meta("habit", "") == id)
		t._verifier(vu.size() == 1 and not vu[0].find_children("*", "MeshInstance3D", true, false).is_empty(), "« %s » ne se voit pas sur le roi" % id)
		s.oter(a["place"])
		s.retirer(id)
	t._verifier(places.size() >= 6, "des habits pour %d places seulement" % places.size())
	# Les effets se comptent, et partent avec l'habit.
	var charge: float = s.poids_max()
	s.ajouter("cabas")
	s.mettre("cabas")
	t._verifier(is_equal_approx(s.poids_max(), charge + 6.0), "le cabas n'agrandit pas le sac")
	s.ajouter("moustache")
	s.mettre("moustache")
	t._verifier(is_equal_approx(s.effet_habits("guet"), 0.65), "la moustache ne trompe pas le guet")
	s.retirer("moustache")
	t._verifier(not s.tenue.values().has("moustache"), "un habit perdu reste sur le roi")
	# Ce qu'on porte voyage dans la sauvegarde.
	var e: Dictionary = JSON.parse_string(JSON.stringify(s.etat()))
	s.charger({})
	t._verifier(s.tenue.is_empty(), "une partie neuve commence habillée")
	s.charger(e)
	t._verifier(s.tenue.get("bras", "") == "cabas" and is_equal_approx(s.poids_max(), charge + 6.0), "la tenue ne se retrouve pas après une sauvegarde")
	# Dans le livre : choisir, porter, manger, jeter.
	s.faim = 40.0
	s.ajouter("pain")
	s.ajouter("casquette")
	var p := await _ouvrir("sac")
	p.choisir("casquette")
	await _images(2)
	await _presser(p, "Porter")
	t._verifier(s.tenue.get("tete", "") == "casquette", "« Porter » n'habille pas le roi")
	p.choisir("pain")
	await _images(2)
	await _presser(p, "Manger")
	t._verifier(s.faim > 60.0 and not s.sac.has("pain"), "« Manger » ne nourrit pas")
	livre.fermer()


# --- La carte -------------------------------------------------------------------------------

func _carte() -> void:
	await aides._poser_le_roi(Relief.au_sol(Vector3(300.5, 0, -80.5), 0.1))
	var p := await _ouvrir("carte")
	var c: Control = p.carte
	c.souple = false
	c.attendre()
	await _images(4)
	t._verifier(c.centre.distance_to(Vector2(300.5, -80.5)) < 80.0, "la carte ne s'ouvre pas sur le roi (%s)" % c.centre)
	t._verifier(_lu(p).contains("Place du Ralliement"), "la carte ne dit pas où est le roi")
	# Un point touché rend le bon lieu, où que soit la vue, même au bord et sur une pente.
	for milieu in [Vector2(-228.0, 90.0), Vector2(1200.0, 3600.0), Vector2(760.0, 7430.0)]:
		c.viser(milieu, 700.0, true)
		await _images(3)
		for d in [Vector2.ZERO, Vector2(-320, -180), Vector2(330, -120), Vector2(-250, 200), Vector2(280, 170)]:
			var q: Vector2 = milieu + d
			var la: Vector3 = c.lieu_sous(c.a_l_ecran(Vector3(q.x, c.haut(q), q.y)))
			t._verifier(Vector2(la.x, la.z).distance_to(q) < 4.0, "la carte se trompe de lieu : %s au lieu de %s" % [la, q])
	# Chercher : un métier, une rue, un mot qui n'existe pas.
	for x in [["vinyle", "Disquaire"], ["boulangerie", "Boulangerie"], ["rue toussaint", "Rue Toussaint"], ["coiffeur", "Coiffeur"]]:
		p._aller(p._recherche)
		await _images(2)
		p._cherche = x[0]
		p._recherche()
		await _images(3)
		t._verifier(_lu(p).contains(x[1]), "chercher « %s » donne « %s »" % [x[0], _lu(p).replace("\n", ", ").left(300)])
		p.reculer()
		await _images(2)
	t._verifier(p._boutiques.size() > 2500, "la carte ne connaît que %d boutiques" % p._boutiques.size())
	# À l'ouest comme au sud : à pied par les rues, ou avec Josiane.
	p.montrer_un_lieu("domaine", "Lac de Maine")
	await _images(3)
	var moyens: Array = p._moyens.map(func(m: Dictionary) -> String: return String(m["moyen"]))
	t._verifier("pied" in moyens and "taxi" in moyens and p._moyens[0]["metres"] > 2500.0 and p._moyens[0]["metres"] < 7000.0, "aller au lac de Maine : %s" % [p._moyens])
	# Une fiche, un trajet, une bannière.
	p.montrer_un_lieu("domaine", "La Roche de Mûrs")
	await _images(3)
	t._verifier(p._moyens.size() >= 2 and p._moyens[0]["moyen"] == "pied" and p._moyens[0]["metres"] > 7000.0, "aller à la Roche : %s" % [p._moyens])
	await _presser(p, "Me guider")
	t._verifier(not livre.ouvert and guide.guide() and guide.vise["nom"] == "La Roche de Mûrs", "« Me guider » ne lance pas la pelote")
	t._verifier(c._images() == 0 and c._volumes.is_empty() and c._vue.size.x < 10, "livre refermé, la carte garde sa mémoire")
	p = await _ouvrir("carte")
	t._verifier(_lu(p).contains("La Roche de Mûrs"), "la carte ne dit pas où mène la pelote")
	c.souple = false
	c.attendre()
	t._verifier(c._images() > 0 and Vector2(c._vue.size).distance_to(c.size) < 3.0, "livre rouvert, la carte reste vide (%s, %s)" % [c._vue.size, c.size])
	guide.cesser()
	var champ := Relief.au_sol(Vector3(420.0, 0, 20.0))
	p.montrer({"sorte": "point", "place": champ, "nom": "Ici", "texture": null, "cote": 40.0}, false)
	await _images(2)
	await _presser(p, "Planter")
	t._verifier(guide.banniere.distance_to(champ) < 1.0, "la bannière ne se plante pas (%s)" % guide.banniere)
	await _presser(p, "Me guider")
	t._verifier(guide.vise.get("cle", "") == "banniere", "la pelote ne mène pas à la bannière")
	var garde: Dictionary = JSON.parse_string(JSON.stringify(guide.etat()))
	guide.retirer_banniere()
	t._verifier(not guide.guide() and guide.etat().is_empty(), "la bannière retirée guide encore")
	guide.charger(garde)
	t._verifier(guide.guide() and guide.banniere.distance_to(champ) < 1.0, "la bannière ne se retrouve pas après une sauvegarde")
	guide.retirer_banniere()


# --- Les règnes -----------------------------------------------------------------------------

func _regnes() -> void:
	var fichier: String = h.get_script().fichier
	for n in range(1, Parties.PLACES + 1):
		Parties.effacer(n)
	# Une partie d'avant la version 40 devient le règne I.
	s.argent = 4321
	h.sauvegarder()
	var ancienne := FileAccess.get_file_as_string(fichier)
	var f := FileAccess.open(Parties.ANCIENNE, FileAccess.WRITE)
	f.store_string(ancienne)
	f.close()
	DirAccess.remove_absolute(Parties.DOSSIER)
	Parties.preparer()
	t._verifier(Parties.fiche(1).get("argent", 0) == 4321, "l'ancienne partie ne devient pas le règne I (%s)" % Parties.fiche(1))
	Parties.preparer()
	t._verifier(Parties.lister().size() == 1, "l'ancienne partie se range deux fois")
	DirAccess.remove_absolute(Parties.ANCIENNE)
	# Deux règnes ne se mélangent pas.
	Parties.place = 1
	h.get_script().fichier = Parties.fichier(1)
	s.argent = 1111
	h.sauvegarder()
	t._verifier(Parties.libre() == 2, "la première place libre est la %d" % Parties.libre())
	Parties.nouveau(2, true)
	t._verifier(bool(Parties.lire(Parties.fichier(2)).get("survie", {}).get("tranquille", false)), "« En pantoufles » ne se retient pas")
	t._verifier(int(Parties.lire(Parties.fichier(1))["survie"]["argent"]) == 1111, "un nouveau règne abîme le premier")
	# Marquer, dépenser, revenir.
	var p := await _ouvrir("regne")
	await _presser(p, "Marque-page I, libre")
	t._verifier(not Parties.fiche(1, 1).is_empty(), "le marque-page ne s'écrit pas")
	livre.fermer()
	s.argent = 5
	h.sauvegarder()
	t._verifier(int(Parties.lire(Parties.fichier(1))["survie"]["argent"]) == 5, "le règne ne s'enregistre plus après un marque-page")
	t._verifier(Parties.revenir(1, 1) and int(Parties.lire(Parties.fichier(1))["survie"]["argent"]) == 1111, "le marque-page ne ramène pas en arrière")
	t._verifier(not Parties.revenir(1, 3), "on revient à un marque-page vide")
	# Le grimoire : il se copie, se colle ailleurs, et refuse les faux.
	var texte := Parties.en_texte(1)
	t._verifier(texte.begins_with(Parties.EN_TETE) and texte.length() < 20000, "le grimoire fait %d signes" % texte.length())
	var n := Parties.rapatrier("  " + texte.insert(200, "\n") + "\n")
	t._verifier(n == 3 and int(Parties.lire(Parties.fichier(3))["survie"]["argent"]) == 1111, "le grimoire collé donne la place %d" % n)
	for rubrique in Parties.lire(Parties.fichier(1)):
		t._verifier(Parties.lire(Parties.fichier(3)).has(rubrique), "le grimoire perd « %s » en route" % rubrique)
	t._verifier(Parties.nom_secret(3) != "" and Parties.nom_secret(3) != Parties.nom_secret(1), "deux règnes portent le même nom secret")
	for faux in ["", "bonjour", Parties.EN_TETE, Parties.EN_TETE + "AAAA", texte.substr(0, texte.length() / 2), texte.replace("RENE1", "RENE9")]:
		t._verifier(Parties.rapatrier(faux) == 0, "un faux grimoire est accepté : « %s »" % faux.left(30))
	for k in 3:
		Parties.rapatrier(texte)
	t._verifier(Parties.libre() == 0 and Parties.rapatrier(texte) == 0 and Parties.lister().size() == 6, "une septième partie se glisse dans les archives")
	Parties.effacer(1)
	t._verifier(Parties.fiche(1).is_empty() and Parties.fiche(1, 1).is_empty() and Parties.libre() == 1, "un règne effacé laisse des traces")
	for k in range(1, Parties.PLACES + 1):
		Parties.effacer(k)
	Parties.place = 0
	h.get_script().fichier = fichier
	h.sauvegarder()


# --- Les quêtes -----------------------------------------------------------------------------

## À chaque étape de l'histoire : un but écrit, un conseil de Pixel et sa voix, un endroit où aller.
func _quetes() -> void:
	var quetes: Dictionary = h.quetes.duplicate()
	var faits: Dictionary = h.faits.duplicate()
	for q in h.donnees["quetes"]:
		h.quetes.clear()
		h.faits.clear()
		h.quetes[q] = "active"
		for o in h.donnees["quetes"][q]["objectifs"]:
			var conseil: String = guide.conseil("%s.%s" % [q, o["id"]])
			t._verifier(conseil != "", "Pixel n'a pas de conseil pour %s.%s" % [q, o["id"]])
			t._verifier(_voix("Pixel", conseil), "pas de voix pour le conseil de %s.%s" % [q, o["id"]])
			t._verifier(not h.cibles().is_empty(), "%s.%s ne mène nulle part" % [q, o["id"]])
			var p := await _ouvrir("quetes")
			p.montrer(q)
			await _images(2)
			t._verifier(_lu(p).contains(o["texte"]) and _lu(p).contains(conseil), "le livre n'explique pas %s.%s" % [q, o["id"]])
			livre.fermer()
			h.faits["%s.%s" % [q, o["id"]]] = true
	h.quetes.assign(quetes)
	h.faits.assign(faits)


func _voix(qui: String, texte: String) -> bool:
	return ResourceLoader.exists("res://sons/voix/%s.ogg" % Sons.empreinte(qui, texte))


## Tout ce que le menu fait dire a sa voix, et chaque saynète un geste qui existe.
func _mots() -> void:
	var a: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://donnees/accueil.json"))
	var dites := []
	for scene in a["saynetes"]:
		for r in scene:
			dites.append([r[0], r[1]])
			t._verifier(r.size() < 3 or r[2] == "" or Perso.lecteur(joueur.corps_visuel).has_animation(r[2]), "saynète : le roi ne connaît pas le geste « %s »" % r[2])
	for cle in a["boutons"]:
		dites.append(["René", a["boutons"][cle]])
	for cle in guide.donnees["recueils"]:
		dites.append(["Pixel", guide.donnees["recueils"][cle]])
	for x in dites:
		t._verifier(_voix(x[0], x[1]), "pas de voix : %s, « %s »" % x)
	for nom in ["musique_titre", "trompette", "mouton", "vache", "logo", "tampon", "bouton", "dechirer"]:
		t._verifier(ResourceLoader.exists("res://sons/%s.ogg" % nom), "le son « %s » manque" % nom)
	for sorte in guide.donnees["devinettes"]:
		t._verifier(h.donnees["curiosites"].has(sorte), "une devinette pour rien : %s" % sorte)


# --- La pelote ------------------------------------------------------------------------------

## Le roi court le long du fil, sans rien savoir d'autre, et arrive.
func _suivre_la_pelote(de: Vector3, vers: Vector3, quoi: String) -> void:
	await aides._poser_le_roi(Relief.au_sol(de, 0.1))
	guide.suivre({"cle": "lieu", "nom": quoi, "ou": Relief.au_sol(vers), "icone": "fleche", "porte": false})
	t._verifier(await aides._jusqu_a(func() -> bool: return not guide.chemin.is_empty() and guide._pelote.visible, 2.0), "%s : la pelote ne part pas" % quoi)
	if guide.chemin.is_empty():
		return
	var metres: float = guide.chemin.size()
	var loin := 0.0
	Input.action_press(&"avant")
	Input.action_press(&"courir")
	var f := 0
	var limite := int(metres / 3.0 * 60.0) + 900
	var fige := 0
	var ecarte := 0
	var bute := 0
	var sens := 1.0
	var avant := joueur.global_position
	while f < limite and guide.guide():
		f += 1
		var d: Vector3 = guide._pelote.global_position - joueur.global_position
		loin = maxf(loin, Vector2(d.x, d.z).length())
		if not guide.chemin.is_empty():
			d = guide._point(guide._projeter(joueur.global_position)[0] + 2.0) - joueur.global_position
		for k in joueur.get_slide_collision_count():
			if joueur.get_slide_collision(k).get_collider() is AnimatableBody3D:
				ecarte = 25
		# Un passant l'a poussé derrière un arbre : il en fait le tour, d'un côté puis de l'autre.
		bute = bute + 1 if Vector2(joueur.velocity.x, joueur.velocity.z).length() < 0.5 else 0
		if bute > 20:
			ecarte = 30
			bute = 0
			sens = -sens
		ecarte -= 1
		joueur.lacet = atan2(-d.x, -d.z) + (sens if ecarte > 0 else 0.0)
		s.energie = 90.0
		await t.get_tree().physics_frame
		if f % 60 == 0:
			fige = fige + 1 if joueur.global_position.distance_to(avant) < 0.4 else 0
			avant = joueur.global_position
			if fige >= 5:
				break
	var contre := []
	for k in joueur.get_slide_collision_count():
		var heurt := joueur.get_slide_collision(k)
		if absf(heurt.get_normal().y) < 0.6:
			contre.append("%s en %s" % [(heurt.get_collider() as Node).get_path().get_concatenated_names().right(60), heurt.get_position().snapped(Vector3.ONE * 0.1)])
	Input.action_release(&"avant")
	Input.action_release(&"courir")
	var arrive: bool = not guide.guide() and Vector2(joueur.global_position.x - vers.x, joueur.global_position.z - vers.z).length() < 6.0
	t._verifier(arrive, "%s : le roi s'arrête en %s, à %.0f m du but et %.1f m du fil, contre %s (pelote en %s)" % [quoi, joueur.global_position.snapped(Vector3.ONE * 0.1),
			joueur.global_position.distance_to(vers), guide._projeter(joueur.global_position)[1] if not guide.chemin.is_empty() else 0.0, contre, guide._pelote.global_position.snapped(Vector3.ONE * 0.1)])
	t._verifier(loin < 34.0, "%s : la pelote sème le roi (%.0f m)" % [quoi, loin])
	t._verifier(not arrive or h.bandeau.text.begins_with(quoi), "%s : l'arrivée ne s'annonce pas (« %s »)" % [quoi, h.bandeau.text])
	print("  %s : %.0f m en %.0f s, pelote à %.0f m au plus" % [quoi, metres, f / 60.0, loin])
	guide.cesser()


func _fil() -> void:
	h.drapeaux.erase("fil.depart")
	for x in [[Vector3(300.5, 0, -80.5), Vector3(-190.0, 0, 60.0), "Au château"], [Vector3(-60.0, 0, 150.0), Vector3(420.0, 0, -330.0), "Vers le nord"],
			[Vector3(-560.0, 0, -120.0), Vector3(-262.0, 0, -300.0), "Dans la Doutre"]]:
		var a := _sur_une_rue(x[0])
		var b := _sur_une_rue(x[1])
		await _suivre_la_pelote(a, b, x[2])
	t._verifier(h.drapeaux.has("fil.depart"), "le roi ne remarque pas la pelote")
	# Il prend une autre rue : la pelote change d'avis.
	var but := _sur_une_rue(Vector3(-190.0, 0, 60.0))
	await aides._poser_le_roi(Relief.au_sol(_sur_une_rue(Vector3(300.5, 0, -80.5)), 0.1))
	guide.suivre({"cle": "lieu", "nom": "Au château", "ou": Relief.au_sol(but), "icone": "fleche", "porte": false})
	await aides._attendre(1.0)
	var ailleurs := _sur_une_rue(Vector3(420.0, 0, -200.0))
	joueur.global_position = Relief.au_sol(ailleurs, 0.1)
	await aides._attendre(3.0)
	t._verifier(not guide.chemin.is_empty() and guide.chemin[0].distance_to(joueur.global_position) < 25.0, "la pelote ne revient pas chercher le roi égaré")
	# Dans une salle, elle attend dehors ; en caméra libre aussi.
	h.interieurs.entrer_direct("commerce_1")
	await aides._attendre(0.8)
	t._verifier(not guide._pelote.visible and guide.guide(), "la pelote suit le roi dans la boutique")
	h.interieurs.sortir_direct(true)
	await aides._attendre(1.0)
	t._verifier(guide._pelote.visible, "la pelote ne revient pas à la sortie")
	guide.cesser()
	t._verifier(not guide._pelote.visible and not guide._fil.visible, "le fil reste au sol quand on ne le veut plus")
	# La quête en cours : elle change de but avec elle.
	h.quetes.clear()
	h.quetes["Q01"] = "active"
	h.faits.clear()
	await aides._poser_le_roi(Relief.au_sol(_sur_une_rue(Vector3(120.0, 0, 60.0)), 0.1))
	guide.suivre(guide.but_de_la_quete())
	await aides._attendre(0.6)
	var premier: Vector3 = guide.vise["ou"]
	t._verifier(premier.distance_to(h.lieux["pixel"]) < 3.0 if h.lieux.has("pixel") else true, "la quête ne commence pas chez Pixel")
	h.faits["Q01.parler_pixel"] = true
	h.faits["Q01.reperes"] = true
	await aides._attendre(0.8)
	t._verifier(guide.guide() and (guide.vise["ou"] as Vector3).distance_to(premier) > 3.0, "la pelote reste au premier but de la quête")
	guide.cesser()


## Le point de rue le plus proche : on part d'un trottoir, pas d'un salon.
func _sur_une_rue(p: Vector3) -> Vector3:
	var c := Chemin.trouver(Relief.au_sol(p), Relief.au_sol(p + Vector3(30, 0, 30)))
	return c[mini(1, c.size() - 1)] if c.size() > 1 else p


# --- Tram, bus, taxi ------------------------------------------------------------------------

func _trajets() -> void:
	var loin := {}
	for i in joueur.reperes.size():
		loin[joueur.reperes[i][0]] = Vector3(joueur.reperes[i][1], 0, joueur.reperes[i][2])
	await aides._poser_le_roi(Relief.au_sol(Vector3(300.5, 0, -80.5), 0.1))
	var but := Relief.au_sol(loin["La Roche de Mûrs"])
	var l: Array = guide.itineraires(but)
	var moyens := l.map(func(x: Dictionary) -> String: return x["moyen"])
	t._verifier(moyens[0] == "pied" and "taxi" in moyens and ("bus" in moyens or "tram" in moyens), "pour la Roche : %s" % [moyens])
	t._verifier(l.all(func(x: Dictionary) -> bool: return x["secondes"] <= l[0]["secondes"]), "un trajet plus long qu'à pied est proposé")
	t._verifier(guide.itineraires(Relief.au_sol(Vector3(420.0, 0, -80.5))).size() == 1, "un tram est proposé pour cent mètres")
	# La ligne : la pelote mène à l'arrêt, dit quoi prendre, puis où descendre, et reprend de là.
	var par: Dictionary = l.filter(func(x: Dictionary) -> bool: return x["moyen"] in ["bus", "tram"])[0]
	print("  %s %s, de « %s » à « %s », direction « %s »" % [par["moyen"], par["ligne"], par["de"], par["vers"], par["direction"]])
	guide.suivre({"cle": "lieu", "nom": "La Roche de Mûrs", "ou": but, "icone": "banniere", "porte": false}, par)
	await aides._attendre(0.6)
	t._verifier(not guide.chemin.is_empty() and guide.chemin[guide.chemin.size() - 1].distance_to(par["ou"]) < 12.0, "la pelote ne mène pas à l'arrêt")
	await aides._poser_le_roi(aides._a_cote(par["ou"]))
	t._verifier(await aides._jusqu_a(func() -> bool: return h.bandeau.text.contains(String(par["de"])) and h.bandeau.text.contains(String(par["ligne"])), 3.0), "à l'arrêt, on lit « %s »" % h.bandeau.text)
	var m: Object = null
	for x in vie.mobiles:
		if x.sorte == par["moyen"] and x.ligne == par["ligne"] and (x.sorte == "bus" or vie.destination(x) == par["direction"] or x.noms[x.noms.size() - 1] == par["direction"]):
			m = x
	t._verifier(m != null, "aucun %s de la ligne %s" % [par["moyen"], par["ligne"]])
	if m == null:
		return
	var n: int = m.noms.find(par["de"])
	m.sens = 1.0 if m.noms.find(par["vers"]) > n or m.sorte == "bus" else -1.0
	await aides._a_l_arret(m, n, 4.0)
	t._verifier(tr_.monter(m), "on ne monte pas à l'arrêt indiqué")
	await aides._attendre(0.5)
	t._verifier(guide.chemin.is_empty() and guide.guide(), "à bord, la pelote court toujours")
	# On avance jusqu'à l'arrêt d'avant.
	var j: int = m.noms.find(par["vers"])
	var d: float = float(m.arrets[j]) - 130.0 * m.sens
	m.d = fposmod(d, m.chemin.longueur) if m.sorte == "bus" else clampf(d, 0.0, m.chemin.longueur)
	m.arret = j - int(m.sens)
	m.pause = 0.0
	m.allure = 8.0
	h.bandeau.text = ""
	t._verifier(await aides._jusqu_a(func() -> bool: return h.bandeau.text.contains("prochain arrêt") and h.bandeau.text.contains(String(par["vers"]).trim_suffix(", retour")), 14.0), "personne ne dit où descendre (« %s »)" % h.bandeau.text)
	t._verifier(await aides._jusqu_a(func() -> bool: return m.pause > 0.0, 30.0), "le %s ne s'arrête pas" % par["moyen"])
	tr_.descendre()
	await aides._attendre(1.5)
	t._verifier(h.a_bord == null and guide.trajet.is_empty() and not guide.chemin.is_empty(), "à la descente, la pelote ne reprend pas")
	if not guide.chemin.is_empty():
		t._verifier(guide.chemin[guide.chemin.size() - 1].distance_to(but) < 25.0, "à la descente, elle mène ailleurs")
	guide.cesser()
	# Le taxi : la pelote mène à Josiane.
	await aides._poser_le_roi(Relief.au_sol(Vector3(300.5, 0, -80.5), 0.1))
	var taxi: Dictionary = l.filter(func(x: Dictionary) -> bool: return x["moyen"] == "taxi")[0]
	guide.suivre({"cle": "lieu", "nom": "La Roche de Mûrs", "ou": but, "icone": "banniere", "porte": false}, taxi)
	await aides._poser_le_roi(aides._a_cote(taxi["ou"], 2.0))
	t._verifier(await aides._jusqu_a(func() -> bool: return h.bandeau.text.contains("Josiane"), 3.0), "à la station, on lit « %s »" % h.bandeau.text)
	guide.cesser()
