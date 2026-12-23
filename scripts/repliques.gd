extends RefCounted
## Tirer une phrase dans une liste sans jamais redire la même avant d'avoir fait le tour de toutes les autres.
## Ce qui a servi voyage dans la sauvegarde : on ne réentend pas non plus la même chose en revenant le lendemain.

## Marques des phrases déjà servies, par liste : { clé : [marque, marque…] }, de la plus ancienne à la plus récente.
static var servies := {}


## Cinq signes suffisent à reconnaître une phrase. Les mêmes que dans outils/gens/compiler.py : ils servent aussi à
## retrouver sa voix (sons.gd).
static func marque(texte: String) -> String:
	return texte.md5_text().left(5)


static func majuscule(texte: String) -> String:
	return texte.left(1).to_upper() + texte.substr(1)


## Une phrase de `liste` qui n'a pas servi. Une fois le tour fait, on oublie la moitié la plus ancienne ; avec `une_fois`,
## on préfère se taire et l'on rend une chaîne vide.
static func tirer(cle: String, liste: Array, une_fois := false) -> String:
	if liste.is_empty():
		return ""
	var deja: Array = servies.get(cle, [])
	var reste := liste.filter(func(t: Variant) -> bool: return not marque(String(t)) in deja)
	if reste.is_empty():
		if une_fois:
			return ""
		deja = deja.slice(deja.size() - liste.size() / 2) if liste.size() > 1 else []
		reste = liste.filter(func(t: Variant) -> bool: return not marque(String(t)) in deja)
	var choix := String(reste.pick_random())
	deja.append(marque(choix))
	servies[cle] = deja
	return choix


## Quand tout a servi : la phrase entendue il y a le plus longtemps, c'est la moins lassante.
static func la_plus_ancienne(cle: String, liste: Array) -> String:
	var deja: Array = servies.get(cle, [])
	for vieille in deja:
		for t in liste:
			if marque(String(t)) == vieille:
				deja.erase(vieille)
				deja.append(vieille)
				return String(t)
	return ""


## Une phrase des données, qu'il y en ait une seule ou toute une réserve.
static func phrase(cle: String, valeur: Variant) -> String:
	return tirer(cle, valeur) if valeur is Array else String(valeur)


## Pareil, mais la première fois, c'est la première de la liste : celle qui explique.
static func d_abord(cle: String, valeur: Variant) -> String:
	if valeur is Array and not (valeur as Array).is_empty() and not servies.has(cle):
		return tirer(cle, [valeur[0]])
	return phrase(cle, valeur)


## Les phrases que ce nom-là peut dire : « Passante : … », ou n'importe laquelle s'il n'en a pas.
static func de(nom: String, liste: Array) -> Array:
	var siennes := liste.filter(func(t: Variant) -> bool: return String(t).begins_with(nom + " :"))
	return liste if siennes.is_empty() else siennes


## Reste-t-il quelque chose de neuf dans cette liste ?
static func epuisee(cle: String, liste: Array) -> bool:
	var deja: Array = servies.get(cle, [])
	return liste.all(func(t: Variant) -> bool: return marque(String(t)) in deja)


static func etat() -> Dictionary:
	var e := {}
	for cle in servies:
		e[cle] = "".join(servies[cle])
	return e


static func charger(e: Dictionary) -> void:
	servies = {}
	for cle in e:
		var l := []
		var s := String(e[cle])
		for k in range(0, s.length() - 4, 5):
			l.append(s.substr(k, 5))
		servies[cle] = l
