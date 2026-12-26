extends "res://tests/test_sud.gd"
## Tests des quartiers de l'ouest (v56) : le parc Balzac, le lac de Maine, la Baumette et Belligan.
## On y va à pied depuis le centre et depuis le sud, on n'en tombe pas, on s'y baigne jusqu'aux genoux, on passe le vieux pont
## de fer, on fait le tour du couchant, Josiane y mène, et il y a du monde dans les rues.
## Appelé par test_auto.gd avec --ouest-seul ; à lancer avec « --headless --fixed-fps 60 ».
## --parties=coutures,bords,murs,plages,pont,couchant,taxi,vie : seulement celles-là. --part=0/2 : « murs » ne prend qu'un lieu sur deux.

const Chemin := preload("res://scripts/chemin.gd")

## Les rues qui passent d'un morceau de la carte à l'autre : d'où, vers où.
const COUTURES := {
	"le quai Tabarly": [Vector2(-752, 38), Vector2(-832, 98)],
	"le boulevard du Bon Pasteur": [Vector2(-770, 18), Vector2(-812, 48)],
	"le parc Balzac": [Vector2(-722, 372), Vector2(-808, 419)],
	"la promenade de la Baumette": [Vector2(-1405, 1793), Vector2(-1498, 1801)],
	"le pont des Gaubourgs": [Vector2(-1334, 2375), Vector2(-1449, 2316)],
	"la route de Bouchemaine": [Vector2(-1439, 2652), Vector2(-1455, 2679)],
	"le chemin des Trois Échelles": [Vector2(-1378, 3341), Vector2(-1499, 3499)]}
## Le bout du monde, à l'ouest : un point tout près, et de quel côté est le vide.
const BORDS := [[Vector3(-3354, 0, 2146), Vector3.LEFT], [Vector3(-3352, 0, 621), Vector3.LEFT], [Vector3(-2544, 0, -104), Vector3.FORWARD],
	[Vector3(-1371, 0, -103), Vector3.FORWARD], [Vector3(-2300, 0, 4043), Vector3.BACK], [Vector3(-1434, 0, 4900), Vector3.LEFT]]
const PLAGES := {"la grande plage": Vector3(-2845, 0, 1345), "la plage du nord": Vector3(-2682, 0, 1043)}
## Le vieux pont du Petit Anjou, d'une rive à l'autre.
const PONT := [Vector2(-3106.0, 2878.4), Vector2(-2951.0, 2944.8)]


func _init() -> void:
	pays = "ouest"


func _parties() -> Dictionary:
	return {"coutures": _coutures, "bords": _bords, "murs": _murs, "plages": _plages, "pont": _pont, "couchant": _couchant, "taxi": _taxi, "vie": _vie}


func _du_pays(p: Vector3) -> bool:
	return t.principal.dans_le_sud(p) and (p.x < -1440.0 or p.z < 850.0)


func _la(p: Vector2) -> Vector3:
	return Relief.au_sol(Vector3(p.x, 0, p.y))


## Le roi va d'un point à un autre par le chemin que « Me guider » lui montrerait. Vrai s'il arrive.
func _a_pied(de: Vector2, vers: Vector2, quoi: String) -> bool:
	await _aller(_la(de))
	secteurs.batir(_la(vers), PORTEE_A_PIED)
	await aides._attendre(0.1)
	var chemin := Chemin.trouver(joueur.global_position, _la(vers), joueur.get_world_3d().direct_space_state)
	t._verifier(chemin.size() >= 2 and Chemin.longueur(chemin) < de.distance_to(vers) * 1.6 + 30.0, "%s : pas de chemin, ou un grand détour (%.0f m)" % [quoi, Chemin.longueur(chemin)])
	return chemin.size() >= 2 and await _suivre(Array(chemin).map(func(p: Vector3) -> Vector2: return Vector2(p.x, p.z)), quoi)


# --- Les essais ---------------------------------------------------------------------------------------------------------

## L'ancien bord de la carte ne se sent plus : on le passe à pied, dans les deux sens.
func _coutures() -> void:
	for nom: String in COUTURES:
		for sens in 2:
			await _a_pied(COUTURES[nom][sens], COUTURES[nom][1 - sens], nom + ("" if sens == 0 else ", au retour"))


## On ne sort pas de la carte par l'ouest.
func _bords() -> void:
	for b: Array in BORDS:
		await aides._batir(b[0])
		var bord := Relief.au_sol(b[0])
		await aides._poser_le_roi(bord if joueur._place_libre(bord) else aides._a_cote(bord, 3.0))
		joueur.lacet = atan2(-b[1].x, -b[1].z)
		await t._courir(3.0)
		var p := joueur.global_position
		t._verifier(secteurs.couvre(p) and _au_dessus_du_sol() > -0.5, "le roi sort de la carte en %s" % p)
		t._verifier((p - bord).dot(b[1]) > 0.0, "il n'atteint pas le bord en %s (parti de %s)" % [p, bord])


## Le roi entre dans le lac jusqu'aux genoux, pas plus loin, et il en ressort.
func _plages() -> void:
	for nom: String in PLAGES:
		await _aller(PLAGES[nom])
		var ici := joueur.global_position
		# L'eau est du côté où le sol descend sous zéro le plus tôt.
		var vers := Vector3.ZERO
		for r in range(4, 60, 2):
			for k in 24:
				var d := Vector3(cos(TAU * k / 24.0), 0, sin(TAU * k / 24.0))
				if vers == Vector3.ZERO and Relief.hauteur(ici.x + d.x * r, ici.z + d.z * r) < -0.25:
					vers = d
		t._verifier(vers != Vector3.ZERO, "%s : pas d'eau en vue" % nom)
		joueur.lacet = atan2(-vers.x, -vers.z)
		await t._courir(12.0)
		var y := joueur.global_position.y
		t._verifier(y < -0.12 and y > -0.75 and joueur.is_on_floor(), "%s : le roi a de l'eau jusqu'à %.2f m (en %s)" % [nom, -y, joueur.global_position])
		joueur.lacet += PI
		await t._courir(4.0)
		t._verifier(joueur.global_position.y > 0.05 and joueur.is_on_floor(), "%s : le roi ne ressort pas de l'eau (%s)" % [nom, joueur.global_position])


## Le pont de fer se passe à pied, dans les deux sens, et son garde-corps retient.
func _pont() -> void:
	for sens in 2:
		if not await _a_pied(PONT[sens], PONT[1 - sens], "le pont de Pruniers"):
			return
	var axe: Vector2 = (PONT[1] - PONT[0]).normalized()
	var milieu: Vector2 = (PONT[0] + PONT[1]) * 0.5
	for cote in [-1.0, 1.0]:
		await aides._poser_le_roi(_la(milieu))
		var haut := joueur.global_position.y
		joueur.lacet = atan2(-axe.orthogonal().x * cote, -axe.orthogonal().y * cote)
		await t._courir(2.0)
		var p := Vector2(joueur.global_position.x, joueur.global_position.z)
		t._verifier(absf(joueur.global_position.y - haut) < 0.4 and (p - milieu).dot(axe.orthogonal()) * cote < 4.0, "le roi passe à travers le garde-corps du pont (%s)" % joueur.global_position)


## Le tour du couchant : un mot de René dans chacun des huit lieux, le livre qui compte, et le pêcheur.
func _couchant() -> void:
	var tour: Node = h.couchant
	t._verifier(tour.lieux.size() == 8 and (tour.fiche["lieux"] as Dictionary).size() == 8, "le couchant compte %d lieux" % tour.lieux.size())
	for nom in tour.lieux:
		h.faits.erase("couchant." + nom)
	h.drapeaux.erase("couchant_vu")
	h.quetes["Q01"] = "finie"
	t._verifier((await t.lire_le_livre("quetes", "couchant")).contains("0 / 8"), "le livre ne parle pas du couchant")
	var n := 0
	for nom: String in tour.lieux:
		var la := Vector2(tour.lieux[nom].x, tour.lieux[nom].z)
		if tour.fiche["hauteurs"].has(nom):
			# Un rocher se découvre d'en haut : au pied, René le fait remarquer, puis il monte.
			await _aller(_la(_au_pied(la, float(tour.fiche["hauteurs"][nom]))))
			t._verifier(await aides._jusqu_a(func(): return h.bandeau.text == tour.fiche["en_bas"], 20.0), "au pied du rocher, on lit « %s »" % h.bandeau.text)
			t._verifier(not tour.vu(nom), "le rocher se découvre d'en bas")
			await _a_pied(Vector2(joueur.global_position.x, joueur.global_position.z), la, "la montée du rocher")
		else:
			await _aller(_la(la))
		n += 1
		t._verifier(await aides._jusqu_a(func(): return tour.vu(nom), 14.0), "%s : le roi n'a rien à dire" % nom)
		t._verifier(h.bandeau.text.begins_with("%s, %d sur 8\nRené : « " % [nom, n]), "%s : on lit « %s »" % [nom, h.bandeau.text])
	t._verifier((await t.lire_le_livre("quetes", "couchant")).contains("8 / 8"), "le livre ne compte pas les huit lieux")
	var avant: int = s.argent
	t._verifier(await aides._jusqu_a(func(): return h.drapeaux.has("couchant_vu"), 16.0), "le tour du couchant ne finit pas")
	t._verifier(s.argent == avant + int(tour.fiche["prime"]) and h.bandeau.text.contains("20,00 €"), "le pêcheur ne donne rien : %s" % h.bandeau.text)
	await aides._attendre(12.0)
	t._verifier(s.argent == avant + int(tour.fiche["prime"]), "le tour se paie deux fois")


## Un point du sentier, à portée du rocher, d'où l'on n'est pas encore assez haut.
func _au_pied(la: Vector2, haut: float) -> Vector2:
	var chemin := Chemin.trouver(_la(la + Vector2(400, 0)), _la(la))
	for k in range(chemin.size() - 1, -1, -1):
		if chemin[k].y < haut - 6.0 and Vector2(chemin[k].x, chemin[k].z).distance_to(la) < 125.0:
			return Vector2(chemin[k].x, chemin[k].z)
	return la + Vector2(100, 0)


## Du Ralliement à la Baumette en taxi, et les quatre stations de l'ouest au tarif de Josiane.
func _taxi() -> void:
	await _aller(tr_.stations[_station("Ralliement")]["josiane"])
	t._verifier(await aides._prendre_josiane(_station("Ralliement")), "Josiane n'est pas au Ralliement")
	await aides._repondre(0)
	t._verifier(await aides._jusqu_a(func(): return s.ouvert, 1.0), "la liste des destinations ne s'ouvre pas")
	var vers := {}
	for nom in ["Balzac", "lac de Maine", "Baumette", "Belligan"]:
		var l: Array = tr_.destinations().filter(func(d): return d["station"] == _station(nom))
		t._verifier(l.size() == 1 and l[0]["longueur"] > 500.0 and l[0]["prix"] > 0 and l[0]["prix"] <= 3000, "taxi vers « %s » : %s" % [nom, l])
		if l.size() == 1:
			vers = l[0] if nom == "Baumette" else vers
			print("ouest, taxi : %s, %.0f m, %s" % [nom, l[0]["longueur"], s.euros(l[0]["prix"])])
	await tr_.partir(vers)
	await aides._attendre(3.0)
	t._verifier(h.a_bord != null and h.a_bord.d > 5.0, "le taxi ne part pas")
	await tr_.fermer_les_yeux()
	t._verifier(await aides._jusqu_a(func(): return h.dialogue.ouvert, 12.0), "Josiane n'arrive pas")
	await aides._repondre(0)
	await aides._jusqu_a(func(): return h.a_bord == null and not tr_.occupe, 4.0)
	t._verifier(_du_pays(joueur.global_position) and s.argent == 3000 - vers["prix"], "la course ne mène pas à la Baumette, ou coûte %d" % (3000 - s.argent))
	await _verifier_le_quartier("la Baumette")
	await aides._au_sec("la Baumette")


## Il y a du monde partout où le roi arrive, et les voitures roulent.
func _vie() -> void:
	for nom in ["Balzac", "lac de Maine", "Baumette", "Belligan"]:
		await _aller(tr_.stations[_station(nom)]["josiane"])
		await aides._attendre(1.0)
		var ici := joueur.global_position
		var pres: int = vie.mobiles.filter(func(m): return m.sorte == "passant" and m.noeud.global_position.distance_to(ici) < 260.0).size()
		var autos: Array = vie.mobiles.filter(func(m): return m.sorte == "voiture" and m.noeud.global_position.distance_to(ici) < 330.0)
		var total: int = vie.mobiles.filter(func(m): return m.sorte == "passant" and m.tics.is_empty()).size()
		t._verifier(pres >= total / 2, "%s : %d passants sur %d" % [nom, pres, total])
		t._verifier(autos.size() >= 3, "%s : %d voitures" % [nom, autos.size()])
		await _verifier_le_quartier(nom)
		print("ouest, vie : %s, %d passants, %d voitures" % [nom, pres, autos.size()])
