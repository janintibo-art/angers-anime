extends RefCounted
## Les suites d'un règne : ce qui permet de continuer la même partie sur plusieurs appareils sans jamais rien écraser.
##
## Chaque règne porte un nom secret et une horloge : combien de pages chaque appareil y a écrites. L'heure du jour n'y est
## pour rien, elle n'est pas la même partout. Une copie qui a toutes les pages de l'autre, et davantage, est plus avancée.
## Si chacune a des pages que l'autre n'a pas, ce sont deux suites différentes : coffre.gd garde les deux.

enum { PAREIL, DEVANT, DERRIERE, AILLEURS }

## Chaque réinstallation sur un téléphone compte pour un nouvel appareil.
const MAX_APPAREILS := 200


static func nom_secret(octets := 8) -> String:
	return Crypto.new().generate_random_bytes(octets).hex_encode()


static func est_un_nom(v: Variant, octets := 8) -> bool:
	return v is String and (v as String).length() == octets * 2 and (v as String).is_valid_hex_number()


## Un règne qui commence sur cet appareil.
static func neuve(qui: String) -> Dictionary:
	return {"id": nom_secret(), "horloge": {qui: 1}}


## La même suite, avec une page de plus écrite par cet appareil.
static func avancer(p: Dictionary, qui: String) -> Dictionary:
	var q := p.duplicate()
	q["horloge"] = (p["horloge"] as Dictionary).duplicate()
	q["horloge"][qui] = int(q["horloge"].get(qui, 0)) + 1
	return q


## Ce qu'on a lu dans un fichier ou reçu d'un ami, avec de vrais nombres entiers ; vide si cela ne ressemble à rien.
## « de » : le règne dont celui-ci est une autre suite, s'il y en a un.
static func propre(p: Variant) -> Dictionary:
	if not (p is Dictionary) or not est_un_nom(p.get("id")) or not (p.get("horloge") is Dictionary):
		return {}
	var h := {}
	for q in p["horloge"]:
		var n: Variant = p["horloge"][q]
		if not (est_un_nom(q, 6) and (n is float or n is int) and int(n) > 0):
			return {}
		h[q] = int(n)
	if h.is_empty() or h.size() > MAX_APPAREILS:
		return {}
	return {"id": p["id"], "horloge": h, "de": p["de"]} if est_un_nom(p.get("de")) else {"id": p["id"], "horloge": h}


## Où en est la première horloge par rapport à la seconde.
static func comparer(a: Dictionary, b: Dictionary) -> int:
	var plus := a.keys().any(func(q: String) -> bool: return int(a[q]) > int(b.get(q, 0)))
	var moins := b.keys().any(func(q: String) -> bool: return int(b[q]) > int(a.get(q, 0)))
	if plus and moins:
		return AILLEURS
	return DEVANT if plus else (DERRIERE if moins else PAREIL)


## Toutes les pages de l'une et de l'autre.
static func fondre(a: Dictionary, b: Dictionary) -> Dictionary:
	var h := a.duplicate()
	for q in b:
		h[q] = maxi(int(h.get(q, 0)), int(b[q]))
	return h


## De deux suites différentes, laquelle garde sa place : celle où il s'est passé quelque chose (« vide » : on n'y a fait que
## marcher), puis celle où l'on a régné le plus longtemps, puis la dernière jouée. Les deux appareils font le calcul chacun
## de son côté, et doivent trouver la même.
static func l_emporte(a: Dictionary, b: Dictionary) -> bool:
	if bool(a.get("vide", false)) != bool(b.get("vide", false)):
		return bool(b.get("vide", false))
	for cle in ["duree", "date"]:
		if int(a[cle]) != int(b[cle]):
			return int(a[cle]) > int(b[cle])
	return JSON.stringify(a["horloge"]) > JSON.stringify(b["horloge"])


## Le nom que prend l'autre suite en devenant un règne à part : le même, quel que soit l'appareil qui la range.
static func nom_de_branche(p: Dictionary) -> String:
	return (String(p["id"]) + JSON.stringify(p["horloge"])).sha256_text().left(16)
