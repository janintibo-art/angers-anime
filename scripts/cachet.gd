extends RefCounted
## Le cachet de cire : ce qui ferme une lettre entre deux appareils amis. Sans la clé qu'ils partagent, elle ne se lit pas,
## ne se change pas, et ne s'envoie pas deux fois. Rien d'inventé : AES pour l'enveloppe, HMAC-SHA256 pour la cire.

const BLOC := 16
const CIRE := 32

var _fermer: Array       # [clé de l'enveloppe, clé de la cire] pour ce qu'on écrit
var _ouvrir: Array       # et pour ce qu'on reçoit
var _ecrites := 0
var _lues := 0


## `hasards` : ce que les deux côtés ont tiré au sort pour cette conversation ; `premier` : c'est nous qui avons appelé.
func _init(cle: PackedByteArray, hasards: PackedByteArray, premier: bool) -> void:
	var du_jour := signer(cle, "lettres".to_utf8_buffer() + hasards)
	var aller := [signer(du_jour, "aller, enveloppe".to_utf8_buffer()), signer(du_jour, "aller, cire".to_utf8_buffer())]
	var retour := [signer(du_jour, "retour, enveloppe".to_utf8_buffer()), signer(du_jour, "retour, cire".to_utf8_buffer())]
	_fermer = aller if premier else retour
	_ouvrir = retour if premier else aller


static func signer(cle: PackedByteArray, texte: PackedByteArray) -> PackedByteArray:
	return Crypto.new().hmac_digest(HashingContext.HASH_SHA256, cle, texte)


static func pareil(attendu: PackedByteArray, recu: PackedByteArray) -> bool:
	return attendu.size() == recu.size() and Crypto.new().constant_time_compare(attendu, recu)


func fermer(clair: PackedByteArray) -> PackedByteArray:
	var plein := clair.duplicate()
	var reste := BLOC - clair.size() % BLOC
	for i in reste:
		plein.append(reste)
	var sel := Crypto.new().generate_random_bytes(BLOC)
	var lettre := sel + _aes(AESContext.MODE_CBC_ENCRYPT, _fermer[0], sel, plein)
	_ecrites += 1
	return lettre + signer(_fermer[1], _numero(_ecrites) + lettre)


## Ce que dit la lettre ; rien si le cachet est faux, ou si ce n'est pas celle qu'on attendait après la précédente.
func ouvrir(recu: PackedByteArray) -> PackedByteArray:
	var n := recu.size() - CIRE
	if n < BLOC * 2 or n % BLOC != 0:
		return PackedByteArray()
	var lettre := recu.slice(0, n)
	if not pareil(signer(_ouvrir[1], _numero(_lues + 1) + lettre), recu.slice(n)):
		return PackedByteArray()
	_lues += 1
	var plein := _aes(AESContext.MODE_CBC_DECRYPT, _ouvrir[0], lettre.slice(0, BLOC), lettre.slice(BLOC))
	return plein.slice(0, plein.size() - clampi(plein[-1], 1, BLOC))


static func _aes(sens: AESContext.Mode, cle: PackedByteArray, sel: PackedByteArray, octets: PackedByteArray) -> PackedByteArray:
	var aes := AESContext.new()
	aes.start(sens, cle, sel)
	var r := aes.update(octets)
	aes.finish()
	return r


static func _numero(n: int) -> PackedByteArray:
	var b := PackedByteArray()
	b.resize(8)
	b.encode_u64(0, n)
	return b
