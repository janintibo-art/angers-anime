extends RefCounted
## La chronique du règne : ce que le roi fait sans y penser, compté en silence, et le surnom que cela lui vaut.
## Elle voyage dans la sauvegarde (rubrique « chronique »). Le menu du roi et l'écran-titre la lisent.

## Ce qui vaut un surnom : [acte, à partir de combien, le surnom, ce qu'en dit le chroniqueur].
## C'est l'acte le plus largement dépassé qui l'emporte : le surnom suit donc la manière de jouer. Un exploit qui ne se fait
## qu'une fois compte double ou triple : son seuil est plus petit que un.
const SURNOMS := [
	["malaises", 1, "l'Affamé", "tombé dans les pommes, faute d'en avoir mangé"],
	["arrestations", 1, "l'Embastillé", "a visité le poste du Guet par la porte de derrière"],
	["delits", 2, "le Recherché", "connu de nos services, et de leurs voisins"],
	["aumones", 5, "le Mendiant Magnifique", "tend la main comme on bénit une foule"],
	["metres", 12000, "le Marcheur", "use ses semelles au lieu de la patience des chauffeurs"],
	["trajets", 5, "le Ferroviaire", "composte tout ce qui passe"],
	["repas", 12, "le Gourmand", "mange pour deux siècles"],
	["victoires", 2, "le Cogneur", "dialogue, mais avec les poings"],
	["defaites", 2, "le Cogné", "très ouvert à la discussion, surtout à l'arcade"],
	["chutes", 4, "le Mal Atterri", "confond balcon et marchepied"],
	["bavardages", 30, "le Bavard", "tient salon sur tous les trottoirs"],
	["fouilles", 8, "le Fouineur", "connaît chaque poubelle par son prénom"],
	["ventes", 8, "le Brocanteur", "a tout vendu, sauf la couronne"],
	["bouteilles", 3, "le Contrebandier", "livre à domicile, sans facture"],
	["assis", 300, "l'Assis", "a jugé les bancs de la ville, un par un"],
	["sommets", 5, "le Chamois", "règne enfin de haut"],
	["curiosites", 16, "le Curieux", "met le nez partout, y compris dans les fleurs"],
	["domaine", 5, "le Propriétaire", "vérifie qu'on n'a rien déplacé depuis 1480"],
	["sceaux", 3, "le Chancelier", "tamponne plus vite que Madame Tampon"],
	["descentes", 8, "le Souterrain", "connaît la ville par en dessous, et la salue de là"],
	["traites", 0.5, "l'Allié des Rats", "a signé la paix avec un roi de douze centimètres"],
	["ploufs", 3, "le Plongeur", "vérifie la profondeur du lac, souvent, et tout habillé"],
	["coffres", 8, "le Déterreur", "avait bien rangé ses affaires, mais pas noté où"],
	["a_pied", 4000, "le Pèlerin", "marche pour de bon, et le fait savoir"],
	["chevaux", 2, "le Cavalier", "emprunte les chevaux du Génie, et les rend quand il y pense"],
	["monuments", 6, "le Touriste", "a visité sa propre ville, et trouvé qu'on l'avait bien tenue"],
	["souvenirs", 10, "le Mémorable", "se souvient de tout, sauf de l'endroit où il a posé ses gants"],
	["dettes", 0.34, "le Quitte", "a effacé cinq siècles d'ardoise, à l'éponge"],
	["riche", 1, "le Riche", "a retrouvé le chemin du trésor"],
	["fauche", 1, "sans Terre", "et sans monnaie"],
]

## Combien de monuments se visitent : autant que de portes dans visites.gd (l'essai des monuments le vérifie).
const MONUMENTS := 20
## Combien de souvenirs le roi peut retrouver, sans le dernier (donnees/souvenirs.json ; l'essai des souvenirs le vérifie).
const SOUVENIRS := 24

static var compte := {}


static func noter(quoi: String, combien := 1.0) -> void:
	compte[quoi] = float(compte.get(quoi, 0.0)) + combien


static func valeur(quoi: String) -> float:
	return float(compte.get(quoi, 0.0))


## La durée du règne en toutes lettres : « 12 min », « 2 h 05 ».
static func duree(secondes: float) -> String:
	var m := int(secondes / 60.0)
	return "%d min" % m if m < 60 else "%d h %02d" % [m / 60, m % 60]


static func distance(metres: float) -> String:
	return "%d m" % (roundi(metres / 10.0) * 10) if metres < 1000.0 else ("%.1f km" % (metres / 1000.0)).replace(".", ",")


## Le surnom et sa raison. `etat` complète la chronique avec ce que le jeu sait déjà (argent, sommets…).
static func surnom(etat: Dictionary) -> Array:
	var tout := compte.duplicate()
	tout.merge(etat, true)
	var mieux := 1.0
	var trouve := ["le Bon", "comme dans les livres d'histoire, pour l'instant"]
	if float(tout.get("duree", 0.0)) < 420.0:
		trouve = ["le Fraîchement Réveillé", "cinq siècles de sieste, et déjà en retard"]
	for s in SURNOMS:
		var part := float(tout.get(s[0], 0.0)) / float(s[1])
		if part >= mieux:
			mieux = part + 0.001
			trouve = [s[2], s[3]]
	return trouve


## Les pages de la chronique : [dessin, ce qu'on compte, combien, ce qu'en dit le chroniqueur].
static func pages(etat: Dictionary) -> Array:
	var tout := compte.duplicate()
	tout.merge(etat, true)
	var n := func(quoi: String) -> int: return int(tout.get(quoi, 0))
	# Ce que la ville pense de lui, ce qu'elle lui reproche et ce qu'il lui doit : seulement s'il y a lieu.
	var ville := []
	if tout.has("reputation"):
		ville.append(["micro", "Réputation sur la place", String(tout["reputation"]), "sondage mené sur trois passants"])
	if n.call("delits") > 0:
		ville.append(["guet", "Délits signalés", str(n.call("delits")), "« un vieux droit coutumier »"])
	if tout.has("ardoise"):
		ville.append(["bourse", "Ardoises en ville", String(tout["ardoise"]), "il préfère dire « mécénat »"])
	if n.call("descentes") > 0:
		ville.append(["plaque", "Descentes sous la ville", str(n.call("descentes")), "par la plaque, et par curiosité"])
	if n.call("ploufs") > 0:
		ville.append(["plouf", "Plongeons au fond d'une mine", str(n.call("ploufs")), "quarante-deux mètres, sans maillot"])
	if n.call("coffres") > 0:
		ville.append(["tresor", "Coffres déterrés", str(n.call("coffres")), "« exactement où je les avais laissés »"])
	if n.call("a_pied") >= 100:
		ville.append(["marche", "Marché pour de vrai", distance(float(tout["a_pied"])), "vos jambes, sa gloire"])
	if n.call("chevaux") > 0:
		ville.append(["couronne", "Chevaux pris au Génie", str(n.call("chevaux")), "« réquisitionnés », rectifie-t-il"])
	if n.call("monuments") > 0:
		ville.append(["cathedrale", "Monuments visités", "%d sur %d" % [n.call("monuments"), MONUMENTS], "il a tout reconnu, sauf les cartels"])
	if n.call("souvenirs") > 0:
		ville.append(["souvenir", "Souvenirs retrouvés", "%d sur %d" % [n.call("souvenirs"), SOUVENIRS], "vérifiés un par un, au grand regret du roi"])
	if n.call("a_cheval") >= 100:
		ville.append(["fleche", "Chevauchées", distance(float(tout["a_cheval"])), "sur un cheval qui n'était pas le sien"])
	return ville + [
		["couronne", "Durée du règne", duree(float(tout.get("duree", 0.0))), "sieste de cinq siècles non comprise"],
		["fleche", "Chemin parcouru", distance(float(tout.get("metres", 0.0))), "en souliers pointus"],
		["pain", "Repas", str(n.call("repas")), "aucun n'était un banquet"],
		["main", "Aumônes reçues", str(n.call("aumones")), "il appelle cela l'impôt volontaire"],
		["parler", "Conversations", str(n.call("bavardages")), "dont une bonne part avec un pigeon"],
		["tram", "Trams, bus et taxis", str(n.call("trajets")), "toujours plus rapide que le Tram Z"],
		["epee", "Bagarres", "%d gagnée%s, %d perdue%s" % [n.call("victoires"), "s" if n.call("victoires") > 1 else "", n.call("defaites"), "s" if n.call("defaites") > 1 else ""], "il parle de « joutes »"],
		["oeil", "Arrestations", str(n.call("arrestations")), "« des invitations », dit-il"],
		["sac", "Poubelles explorées", str(n.call("fouilles")), "des coffres, d'après lui"],
		["exclamation", "Chutes", str(n.call("chutes")), "le sol a toujours eu tort"],
		["energie", "Malaises", str(n.call("malaises")), "des « pauses »"],
		["maison", "Temps passé assis", duree(float(tout.get("assis", 0.0))), "le trône manque"],
	]
