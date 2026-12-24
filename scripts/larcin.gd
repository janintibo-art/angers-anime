extends CanvasLayer
## Prendre sans se faire prendre : l'arme exposée quand le vendeur a le dos tourné, la voiture
## garée quand personne ne regarde. E commence, bouger ou rappuyer sur E arrête.
## Un œil en haut de l'écran dit si l'on est vu. Textes, prix et chances : rubriques « larcin »
## et « voiture » de donnees/survie.json. C'est une farce : ni outil ni méthode d'effraction.

const Equipement := preload("res://scripts/equipement.gd")
const Modeles := preload("res://scripts/modeles.gd")
const Sons := preload("res://scripts/sons.gd")
const Apparence := preload("res://scripts/apparence.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Rumeur := preload("res://scripts/rumeur.gd")
const Promenade := preload("res://scripts/promenade.gd")

enum Regard { LIBRE, BIENTOT, VU }

## Secondes pendant lesquelles un vendeur surveille sa boutique, puis range ses rayons.
const FACE := Vector2(4.5, 7.0)
const DOS := Vector2(5.0, 7.5)
const SIGNE := 0.9        # avant de se retourner il s'arrête : l'œil passe à l'orange
const MEFIANCE := 25.0    # après une tentative, il ne quitte plus le roi des yeux
const DELAI_VOITURE := 900.0
const DUREE_VOITURE := 2.6
const VUE_PASSANT := 13.0
const VUE_ALARME := 28.0
const TOLERANCE := 0.6    # secondes sous le regard d'un passant avant qu'il proteste

var survie: CanvasLayer
var histoire: Node3D
var joueur: CharacterBody3D

# État sauvegardé (par survie.gd).
var pris := {}      # article -> "achat" ou "vol"
var dettes := {}    # vendeur -> centimes
var delits := 0     # délits vus par quelqu'un : l'amende au poste en dépend (guet.gd)

var regard := Regard.LIBRE
var alea := RandomNumberGenerator.new()
var _cible := {}         # ce que le roi est en train de prendre
var _faits := {}         # clé -> secondes déjà passées dessus
var _depart := Vector3.ZERO
var _vu := 0.0
var _vendeurs := {}
var _voitures := {}
var _temoin: Object = null
var _temps := 0.0
var _prochain_regard := 0.0
var _prochaine_rumeur := 0.0
var _oeil_utile := false
var _panneau: PanelContainer
var _oeil: Oeil
var _mot: Label
var _barre: ProgressBar


## L'œil : fermé quand personne ne regarde, grand ouvert quand on est vu.
class Oeil:
	extends Control
	var ouverture := 0.0
	var teinte := Color.WHITE

	func _draw() -> void:
		var c := size * 0.5
		var large := size.x * 0.46
		var h := size.y * 0.44 * ouverture
		var haut := PackedVector2Array()
		var bas := PackedVector2Array()
		for k in 17:
			var t := k / 8.0 - 1.0
			haut.append(c + Vector2(t * large, -h * (1.0 - t * t)))
			bas.append(c + Vector2(t * large, maxf(h, size.y * 0.10) * (1.0 - t * t)))
		var encre := Color(0.10, 0.08, 0.20)
		if ouverture > 0.15:
			var blanc := haut.duplicate()
			for k in range(bas.size() - 2, 0, -1):
				blanc.append(bas[k])
			draw_colored_polygon(blanc, Color(1.0, 0.99, 0.95))
			var r := minf(size.y * 0.27, h * 0.92)
			draw_circle(c, r, teinte)
			draw_circle(c, r * 0.5, encre)
			draw_circle(c + Vector2(r * 0.35, -r * 0.35), r * 0.22, Color.WHITE)
			draw_polyline(haut, encre, 7.0, true)
			draw_polyline(haut, teinte, 3.5, true)
		else:
			# Paupière close et cils.
			for k in [2, 5, 8, 11, 14]:
				var p := bas[k]
				var d := Vector2((p.x - c.x) * 0.30, size.y * 0.20)
				draw_line(p, p + d, encre, 6.0, true)
				draw_line(p, p + d, teinte, 3.0, true)
		draw_polyline(bas, encre, 7.0, true)
		draw_polyline(bas, teinte, 3.5, true)


func preparer(p_survie: CanvasLayer, p_histoire: Node3D, p_joueur: CharacterBody3D) -> void:
	survie = p_survie
	histoire = p_histoire
	joueur = p_joueur
	layer = 21
	alea.randomize()
	_interface()


func _donnees(rubrique: String) -> Dictionary:
	return survie.donnees.get(rubrique, {})


func _fiche_pnj(id: String) -> Dictionary:
	return (histoire.donnees.get("pnj", {}) as Dictionary).get(id, {})


func _vitrines() -> Dictionary:
	return _donnees("larcin").get("vitrines", {})


## Une des phrases d'un vendeur (rubrique larcin.vendeurs).
func _phrase(vendeur: String, cas: String) -> String:
	var v: Variant = ((_donnees("larcin").get("vendeurs", {}) as Dictionary).get(vendeur, {}) as Dictionary).get(cas, "")
	return Repliques.phrase("larcin/%s/%s" % [vendeur, cas], v)


func en_cours() -> bool:
	return not _cible.is_empty()


## Ce que dit l'invite « E : … » pendant qu'on se sert.
func verbe_arret() -> String:
	return "reposer l'arme" if String(_cible.get("sorte", "")) == "vitrine" else "arrêter de fouiller"


# --- Les boutiques --------------------------------------------------------------------------

## À l'entrée dans une boutique : expose l'arme si elle est encore là, et le vendeur reconnaît
## la sienne à la ceinture du roi.
func garnir(piece: String) -> void:
	arreter()
	_vendeurs.clear()
	_faits.clear()
	for id in _vitrines():
		var v: Dictionary = _vitrines()[id]
		var n := histoire.pnj.get(id) as Node3D
		if n == null or String(_fiche_pnj(id).get("piece", "")) != piece:
			continue
		if not n.has_meta("garni"):
			n.set_meta("garni", true)
			_exposer(n, v)
		n.visible = not pris.has(v["article"])


## Non loin des boutiques, un passant parle une fois de l'arme exposée.
func _ecouter_la_rue() -> void:
	if String(histoire.interieurs.get("dedans")) != "" or histoire.a_bord != null or histoire.occupe() or histoire.bandeau.modulate.a > 0.0:
		return
	var rumeurs: Dictionary = _donnees("larcin").get("indices", {})
	for piece in rumeurs:
		if histoire.drapeaux.has("rumeur_" + piece) or not histoire.lieux.has("porte_" + piece):
			continue
		if (histoire.lieux["porte_" + piece] as Vector3).distance_to(joueur.global_position) < 50.0 \
				and not (survie.equipement.call("_passants_a", 14.0) as Array).is_empty():
			histoire.drapeaux["rumeur_" + piece] = true
			histoire.annoncer(String(rumeurs[piece]), 6.0)
			return


## Accroche l'arme et son fourreau au mur (ou au présentoir), avec l'étiquette du prix.
func _exposer(n: Node3D, v: Dictionary) -> void:
	var article: Dictionary = survie.call("article", v["article"])
	var modele := String(article.get("modele", ""))
	var mat := Equipement.matiere()
	# Lame à l'horizontale vers +X ; `fil` : 1 tranchant vers le haut, -1 vers le bas.
	var fil := Vector3(0, float(v.get("fil", -1)), 0)
	var base := Basis(fil, Vector3.RIGHT, fil.cross(Vector3.RIGHT))
	for paire in [["", v["arme"]], ["_fourreau", v["fourreau"]]]:
		var mi := MeshInstance3D.new()
		mi.mesh = Modeles.maillage(modele + String(paire[0]))
		mi.material_override = mat
		var p: Array = paire[1]
		mi.transform = Transform3D(base, Vector3(p[0], p[1], p[2]) - n.position)
		n.add_child(mi)
	var prix := Label3D.new()
	prix.text = String(survie.call("euros", int(article.get("prix", 0))))
	prix.font_size = 52
	prix.outline_size = 0
	prix.pixel_size = 0.002
	prix.modulate = Color(0.55, 0.10, 0.14)
	var q: Array = v["etiquette"]
	prix.position = Vector3(q[0], q[1], q[2]) - n.position
	prix.rotation.y = float(q[3])
	n.add_child(prix)


## L'article a quitté sa vitrine : acheté au comptoir, ou pris.
func retirer_de_la_vitrine(article: String, comment: String) -> void:
	pris[article] = comment
	histoire.drapeaux[("achat_" if comment == "achat" else "vol_") + article] = true
	for id in _vitrines():
		if String(_vitrines()[id]["article"]) == article and histoire.pnj.has(id):
			(histoire.pnj[id] as Node3D).visible = false


## E devant l'arme exposée.
func decrocher(id: String) -> bool:
	if en_cours():
		arreter()
		return true
	var v: Dictionary = _vitrines().get(id, {})
	if v.is_empty() or pris.has(v["article"]):
		return false
	if Promenade.treve:
		histoire.annoncer("En promenade, on ne vole rien : il faudrait courir pour de bon.", 4.0)
		return true
	_regarder()
	var qui := String(v["vendeur"])
	if regard == Regard.VU:
		histoire.annoncer("%s\n(Attendez que son dos soit tourné, ou payez au comptoir.)" % _phrase(qui, "surpris"), 4.5)
		return true
	_commencer({"sorte": "vitrine", "id": id, "cle": id, "vendeur": qui, "duree": float(v.get("duree", 3.2))})
	return true


## Le vendeur alterne entre la salle et ses rayons ; il ne tourne jamais le dos à un client proche.
func _faire_vendeurs(delta: float) -> void:
	var piece := String(histoire.interieurs.get("dedans"))
	if not piece.begins_with("commerce"):
		return
	for id in (_donnees("larcin").get("vendeurs", {}) as Dictionary):
		var n := histoire.pnj.get(id) as Node3D
		if n == null or String(_fiche_pnj(id).get("piece", "")) != piece:
			continue
		if not _vendeurs.has(id):
			_vendeurs[id] = {"dos": false, "reste": alea.randf_range(2.0, 3.5), "mefiance": 0.0, "prises": 0, "depuis": 1.0}
		var e: Dictionary = _vendeurs[id]
		e["depuis"] += delta
		e["mefiance"] = maxf(float(e["mefiance"]) - delta, 0.0)
		var pres := joueur.global_position.distance_to(n.global_position) < 3.4
		if pres or histoire.occupe() or float(e["mefiance"]) > 0.0:
			if e["dos"]:
				e["dos"] = false
				e["depuis"] = 0.0
			e["reste"] = maxf(float(e["reste"]), 1.5)
		else:
			e["reste"] -= delta
			if float(e["reste"]) <= 0.0:
				e["dos"] = not e["dos"]
				e["depuis"] = 0.0
				var bornes: Vector2 = DOS if e["dos"] else FACE
				e["reste"] = alea.randf_range(bornes.x, bornes.y)
		# Au comptoir ouvert, il regarde la caméra ; sinon, le client qui s'approche ou lui parle.
		var angle := float(_fiche_pnj(id).get("angle", 0.0))
		if pres and not survie.ouvert:
			var d := joueur.global_position - n.global_position
			angle = atan2(-d.x, -d.z)
		n.rotation.y = lerp_angle(n.rotation.y, angle + (PI if e["dos"] else 0.0), 1.0 - exp(-7.0 * delta))
		if not e["dos"] and float(e["depuis"]) > 0.7 and not histoire.occupe():
			_constater(id)


## Le vendeur regarde la salle : son mur est vide et le voleur est encore là, ou bien le roi
## porte l'arme volée à la ceinture.
func _constater(vendeur: String) -> void:
	if dettes.has(vendeur):
		return
	for id in _vitrines():
		var v: Dictionary = _vitrines()[id]
		var article := String(v["article"])
		if String(v["vendeur"]) != vendeur or String(pris.get(article, "")) != "vol":
			continue
		var portee: bool = String(survie.equipement.portee) == article
		if not portee and String(_vendeurs[vendeur].get("vole", "")) != article:
			continue
		dettes[vendeur] = int((survie.call("article", article) as Dictionary).get("prix", 0))
		histoire.drapeaux["dette_" + vendeur] = true
		Rumeur.fait("vol", vendeur)
		denoncer()
		survie.equipement.exclamer(histoire.pnj[vendeur], "!!", 2.0)
		histoire.annoncer("%s\n(Il faudra le payer au comptoir, ou filer.)" % _phrase(vendeur, "reconnu" if portee else "vole"), 6.0)
		histoire.sauvegarder()
		return


## Règle la dette d'un vol : l'arme est payée, le vendeur passe l'éponge.
func payer(vendeur: String) -> bool:
	var somme := int(dettes.get(vendeur, 0))
	if somme <= 0 or int(survie.argent) < somme:
		return false
	survie.argent -= somme
	dettes.erase(vendeur)
	histoire.drapeaux.erase("dette_" + vendeur)
	for id in _vitrines():
		var article := String(_vitrines()[id]["article"])
		if String(_vitrines()[id]["vendeur"]) == vendeur and String(pris.get(article, "")) == "vol":
			histoire.drapeaux.erase("vol_" + article)
			retirer_de_la_vitrine(article, "achat")
	delits = maxi(delits - 1, 0)
	histoire.reputation += 1
	histoire.rumeur.reparer(vendeur)
	Sons.jouer("pieces", -4.0)
	return true


## Au poste : les armes volées retournent dans leur vitrine, et la dette avec elles.
func confisquer() -> void:
	for id in _vitrines():
		var v: Dictionary = _vitrines()[id]
		var article := String(v["article"])
		if String(pris.get(article, "")) != "vol":
			continue
		pris.erase(article)
		histoire.drapeaux.erase("vol_" + article)
		dettes.erase(String(v["vendeur"]))
		histoire.drapeaux.erase("dette_" + String(v["vendeur"]))
		if survie.equipement.portee == article:
			survie.equipement.porter("")
		survie.call("retirer", article)
		if histoire.pnj.has(id):
			(histoire.pnj[id] as Node3D).visible = true


# --- Les voitures garées -----------------------------------------------------------------------

## E contre une voiture : la portière est fermée, ou s'ouvre sur un butin. Chaque voiture garde
## son caractère (fermée, ouverte, à alarme) d'une partie à l'autre.
func essayer_voiture(ou: Vector3) -> void:
	if en_cours():
		arreter()
		return
	var f := _donnees("voiture")
	var cle := Vector2i(roundi(ou.x * 10.0), roundi(ou.z * 10.0))
	if not _voitures.has(cle):
		_voitures[cle] = {"essais": 0, "libre_a": -1.0}
	var e: Dictionary = _voitures[cle]
	if _temps < float(e["libre_a"]):
		histoire.annoncer(Repliques.phrase("voiture/deja", f.get("deja", "")), 4.0)
		return
	if fermee(ou):
		e["essais"] += 1
		Sons.jouer("poignee", -3.0)
		if int(e["essais"]) >= 3:
			_alarme(ou, e)
		else:
			histoire.annoncer(Repliques.phrase("voiture/fermee", f.get("fermee", "")), 4.0)
		return
	Sons.jouer("portiere", -4.0)
	histoire.annoncer(Repliques.phrase("voiture/ouverte", f.get("ouverte", "")), 3.0)
	_commencer({"sorte": "voiture", "cle": cle, "ou": ou, "duree": DUREE_VOITURE, "alarme": _caractere(ou, 1) < int(f.get("alarmes", 14))})


func fermee(ou: Vector3) -> bool:
	return _caractere(ou, 0) < int(_donnees("voiture").get("fermees", 45))


## Nombre de 0 à 99 propre à chaque voiture.
func _caractere(ou: Vector3, rang: int) -> int:
	var n := roundi(ou.x * 10.0) * 73856093 ^ roundi(ou.z * 10.0) * 19349663 ^ (rang + 1) * 83492791
	n = (n ^ (n >> 13)) * 1274126177
	return absi(n ^ (n >> 16)) % 100


func _au_hasard(liste: Array) -> String:
	return String(liste[alea.randi() % liste.size()]) if not liste.is_empty() else ""


func _alarme(ou: Vector3, e: Dictionary) -> void:
	arreter()
	e["libre_a"] = _temps + DELAI_VOITURE
	e["essais"] = 0
	Sons.jouer_ici("alarme", ou + Vector3(0, 1.0, 0), 4.0)
	joueur.call("geste", "regarder")
	var vu: Object = null
	for m in survie.equipement.call("_passants_a", VUE_ALARME):
		_se_tourner(m)
		survie.equipement.exclamer(m.noeud, "?!")
		if not histoire.rumeur.ami(m.habitant):
			vu = m
	if vu != null or survie.guet.temoin_du_guet(VUE_ALARME):
		denoncer(1, vu, survie.guet.temoin_du_guet(VUE_ALARME))
	Rumeur.fait("voiture")
	histoire.annoncer(Repliques.phrase("voiture/alarme", _donnees("voiture").get("alarme", "")), 5.0)


func _butin(ou: Vector3) -> void:
	var f := _donnees("voiture")
	(_voitures[_cible["cle"]] as Dictionary)["libre_a"] = _temps + DELAI_VOITURE
	var id := _au_hasard(f.get("trouve", []))
	if id == "monnaie":
		var pieces: int = [50, 80, 100, 150, 200, 300][alea.randi() % 6]
		survie.argent += pieces
		Sons.jouer("pieces", -5.0)
		histoire.annoncer("%s\n+ %s" % [Repliques.phrase("voiture/monnaie", f.get("monnaie", "")), survie.call("euros", pieces)], 4.5)
	elif id == "":
		histoire.annoncer(Repliques.phrase("voiture/rien", f.get("rien", "")), 4.5)
	else:
		var a: Dictionary = survie.call("article", id)
		if not survie.call("ajouter", id):
			histoire.annoncer("Le sac est trop lourd pour : %s." % String(a["nom"]), 4.0)
			return
		Sons.jouer("jingle_objet", -6.0)
		histoire.annoncer("Trouvé : %s.\n%s" % [String(a["nom"]), String(a.get("texte", ""))], 5.0)


# --- Se servir ------------------------------------------------------------------------------------

func _commencer(quoi: Dictionary) -> void:
	_cible = quoi
	_vu = 0.0
	_depart = joueur.global_position
	joueur.velocity = Vector3.ZERO
	var vers: Vector3 = quoi["ou"] if quoi.has("ou") else (histoire.pnj[quoi["id"]] as Node3D).global_position
	var d := vers - joueur.global_position
	if Vector2(d.x, d.z).length() > 0.2:
		(joueur.get("corps_visuel") as Node3D).rotation.y = atan2(-d.x, -d.z)
	joueur.call("tenir", "fouiller")
	_prochain_regard = 0.0


func arreter() -> void:
	if _cible.is_empty():
		return
	_cible = {}
	joueur.call("lacher")


func _avancer(delta: float) -> void:
	if _cible.is_empty():
		return
	if histoire.occupe() or survie.malaise or joueur.velocity.length() > 0.8 or joueur.global_position.distance_to(_depart) > 0.6:
		arreter()
		return
	var vitrine: bool = _cible["sorte"] == "vitrine"
	if regard == Regard.VU:
		_vu += delta
		if vitrine:
			_surprendre(String(_cible["vendeur"]))
			return
		if _vu > TOLERANCE:
			_protester()
			return
	var cle: Variant = _cible["cle"]
	var avant := float(_faits.get(cle, 0.0))
	_faits[cle] = avant + delta
	if fmod(avant, 0.75) > fmod(avant + delta, 0.75) or avant == 0.0:
		Sons.jouer("fouille", -9.0, alea.randf_range(0.9, 1.1))
	if _cible.get("alarme", false) and float(_faits[cle]) > float(_cible["duree"]) * 0.45:
		_faits.erase(cle)
		_alarme(_cible["ou"], _voitures[cle])
		return
	if float(_faits[cle]) < float(_cible["duree"]):
		return
	_faits.erase(cle)
	if vitrine:
		_emporter()
	else:
		_butin(_cible["ou"])
	arreter()
	histoire.sauvegarder()


func _emporter() -> void:
	var article := String(_vitrines()[_cible["id"]]["article"])
	if not survie.call("ajouter", article):
		histoire.annoncer("Le sac est trop lourd.", 3.0)
		return
	var vendeur := String(_cible["vendeur"])
	retirer_de_la_vitrine(article, "vol")
	if _vendeurs.has(vendeur):
		_vendeurs[vendeur]["vole"] = article
	Sons.jouer("jingle_objet", -4.0)
	histoire.annoncer("%s\n(Dans le sac. Mieux vaut sortir avant qu'on se retourne.)" % _phrase(vendeur, "prise"), 5.0)


## Pris la main sur l'arme : un avertissement, puis la porte.
func _surprendre(vendeur: String) -> void:
	arreter()
	_faits.clear()
	var e: Dictionary = _vendeurs[vendeur]
	e["prises"] += 1
	e["mefiance"] = MEFIANCE
	Sons.jouer("guet", -4.0)
	survie.equipement.exclamer(histoire.pnj[vendeur], "!", 2.0)
	if int(e["prises"]) < 2:
		histoire.annoncer(_phrase(vendeur, "surpris"), 4.5)
		return
	denoncer()
	histoire.annoncer(_phrase(vendeur, "dehors"), 5.0)
	histoire.interieurs.call("sortir")
	histoire.sauvegarder()


## Un passant a tout vu.
func _protester() -> void:
	var m := _temoin
	var cle: Variant = _cible["cle"]
	arreter()
	_faits.erase(cle)
	(_voitures[cle] as Dictionary)["libre_a"] = _temps + DELAI_VOITURE
	Sons.jouer("guet", -4.0)
	if m != null:
		_se_tourner(m)
		survie.equipement.exclamer(m.noeud, "Hé !")
	denoncer(1, m, m == null)
	Rumeur.fait("voiture")
	if m != null:
		histoire.annoncer(survie.bagarre.phrase_de(m, "temoin", "voiture"), 5.0)
	histoire.sauvegarder()


## Un délit est connu de quelqu'un : le casier s'alourdit et le guet s'en mêle.
## `gravite`, `temoin`, `immediat` : voir signaler() dans guet.gd.
func denoncer(gravite := 1, temoin: Object = null, immediat := false) -> void:
	delits += 1
	histoire.reputation -= 1
	survie.guet.signaler(gravite, temoin, immediat)


func _se_tourner(m: Object) -> void:
	m.pause = maxf(m.pause, 4.5)
	histoire.call("_tourner_vers", m.noeud, joueur.global_position)


# --- Qui regarde ? ------------------------------------------------------------------------------------

func _regarder() -> void:
	_oeil_utile = false
	regard = Regard.LIBRE
	var piece := String(histoire.interieurs.get("dedans"))
	if piece != "":
		for id in _vitrines():
			var v: Dictionary = _vitrines()[id]
			var n := histoire.pnj.get(id) as Node3D
			if n == null or String(_fiche_pnj(id).get("piece", "")) != piece:
				continue
			var e: Dictionary = _vendeurs.get(v["vendeur"], {})
			# L'œil reste affiché tant que le vol n'est pas découvert : c'est le moment de filer.
			var a_filer: bool = e.has("vole") and not dettes.has(v["vendeur"])
			if not n.visible and not a_filer:
				continue
			_oeil_utile = en_cours() or a_filer or n.global_position.distance_to(joueur.global_position) < 3.2
			if e.is_empty() or not e["dos"] or float(e["depuis"]) < 0.35:
				regard = Regard.VU
			elif float(e["reste"]) < SIGNE:
				regard = Regard.BIENTOT
		return
	var devant_voiture: bool = not (histoire.curiosite as Array).is_empty() and histoire.curiosite[0] == "voiture_garee"
	if en_cours() or devant_voiture:
		_oeil_utile = true
		_temoin = _chercher_temoin()
		if _temoin != null or survie.guet.temoin_du_guet():
			regard = Regard.VU


## Le premier passant qui a le roi sous les yeux : assez près, tourné vers lui, sans mur entre eux.
## `sauf` : la victime, qui a autre chose à faire.
func _chercher_temoin(sauf: Object = null) -> Object:
	var espace := joueur.get_world_3d().direct_space_state
	var cible := joueur.global_position + Vector3(0, 1.5, 0)
	for m in survie.equipement.call("_passants_a", VUE_PASSANT):
		if m == sauf or m.geste == "assomme" or not (m.noeud as Node3D).visible or histoire.rumeur.ami(m.habitant):
			continue             # un ami n'a rien vu
		var yeux: Vector3 = m.noeud.global_position + Vector3(0, 1.5, 0)
		var d := cible - yeux
		if d.length() > 2.0 and (-(m.noeud as Node3D).global_basis.z).normalized().dot(d.normalized()) < 0.3:
			continue
		var rayon := PhysicsRayQueryParameters3D.create(yeux, cible, 1, [joueur.get_rid(), (m.corps as CollisionObject3D).get_rid()])
		if espace.intersect_ray(rayon).is_empty():
			return m
	return null


func _process(delta: float) -> void:
	if histoire == null or not histoire.get("pret"):
		visible = false
		return
	_temps += delta
	if _temps >= _prochaine_rumeur:
		_prochaine_rumeur = _temps + 1.0
		_ecouter_la_rue()
	_faire_vendeurs(delta)
	if _temps >= _prochain_regard:
		_prochain_regard = _temps + 0.12
		_regarder()
	_avancer(delta)
	visible = _oeil_utile and not histoire.occupe()
	if not visible:
		return
	_panneau.offset_top = 6.0 + float(survie.guet.hauteur())
	var qui := "Personne ne regarde"
	if String(histoire.interieurs.get("dedans")) != "":
		var nom := ""
		for id in _vendeurs:
			nom = String(_fiche_pnj(id).get("nom", id)).get_slice(" ", 0)
		qui = [nom + " a le dos tourné", nom + " va se retourner", nom + " vous voit"][regard]
	elif regard == Regard.VU:
		qui = "On vous regarde"
	_mot.text = qui
	_oeil.teinte = [Color(0.55, 0.92, 0.60), Color(1.0, 0.74, 0.30), Color(1.0, 0.40, 0.34)][regard]
	_oeil.ouverture = move_toward(_oeil.ouverture, [0.0, 0.5, 1.0][regard], delta * 6.0)
	_oeil.queue_redraw()
	_mot.add_theme_color_override("font_color", _oeil.teinte)
	var cle: Variant = _cible.get("cle", null)
	_barre.visible = en_cours()
	if en_cours():
		_barre.value = 100.0 * float(_faits.get(cle, 0.0)) / float(_cible["duree"])


func _interface() -> void:
	_panneau = Apparence.en_haut(6.0)
	add_child(_panneau)
	var colonne := _panneau.get_child(0) as VBoxContainer
	_oeil = Oeil.new()
	_oeil.custom_minimum_size = Vector2(92, 50)
	_oeil.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_oeil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	colonne.add_child(_oeil)
	_mot = Label.new()
	_mot.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Apparence.sur_l_image(_mot, 23)
	colonne.add_child(_mot)
	_barre = Apparence.barre(Vector2(240, 18), Color("f0c04a"))
	_barre.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	colonne.add_child(_barre)
	visible = false
