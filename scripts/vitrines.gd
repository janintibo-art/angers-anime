extends "res://scripts/monuments.gd"
## Les devantures des boutiques, une par vrai commerce (outils/commerces/poser_commerces.py), dressées devant le
## rez-de-chaussée nu des murs commerçants. La glace, la porte, l'étalage et la salle sont peints sur un panneau plat
## par shaders/vitrines.gdshaderinc ; le bandeau et son nom, les pilastres, le store et l'enseigne pendue sont en
## vrai relief. Rien n'est solide : tout tient à quinze centimètres du mur, ou passe au-dessus des têtes.
##
## Un panneau : [xa, za, xb, zb, genre, métier, teinte, lettres, porte, graine, bande du nom, bande d'après, bande
## du sous-titre]. Les métiers et les bandes sont rangés dans donnees/enseignes.json.

const Devantures := preload("res://scripts/devantures.gd")
const FICHE := "res://donnees/enseignes.json"
enum { EN_BOIS, EN_VERRE, EN_CAISSON, EN_PIERRE, IMMEUBLE, COCHERE, FENETRE }
enum { PEINTE, DECOUPEE, RAYEE, UNIE, SILHOUETTE, SPIRALE, LUMINEUSE, NEON }
const DEVANTURE := 48
const ENSEIGNE := 28
const BANDEAU := 7                      # la « porte » qui dit au shader : ceci est le bandeau
const PHARMACIE := 9
const TABAC := 30
const BARBIER := 47
const HOTEL := 68
const VACANT := 76
const SALLE_VIDE := 8
const MUR := 0.055                      # du mur au panneau
const FER := Color(0.12, 0.12, 0.16)
const NUIT := Color(0.13, 0.12, 0.18)
## Les six points de chaque face d'un coffre, dans l'ordre : devant, dessus, dessous, gauche, droite.
const FACES := [0, 3, 2, 0, 2, 1, 3, 7, 6, 3, 6, 2, 0, 5, 4, 0, 1, 5, 0, 4, 7, 0, 7, 3, 1, 6, 5, 1, 2, 6]

static var fiche := {}

var riche := true                       # corniches et pilastres en relief
var halos: Array[Transform3D] = []      # la nuit, la lueur de chaque vitrine sur le trottoir
var lueurs: Array[Color] = []
var _devant := 0.0                      # de combien les enseignes pendues s'écartent du mur
var _faces := PackedVector3Array()      # les normales d'un coffre, et par où son trait d'encre déborde
var _debords := PackedColorArray()


static func lire() -> void:
	if fiche.is_empty():
		fiche = JSON.parse_string(FileAccess.get_file_as_string(FICHE))


## Dresse un panneau. `base` : le niveau du rez-de-chaussée de l'immeuble ; `haut` : celui de sa corniche, compté
## depuis là ; `entrees` : les portes par où l'on entre, qui ont leur propre devanture ; `balcon` : un balcon court
## au-dessus de la boutique, et les enseignes se pendent à son garde-corps.
func dresser(v: Array, base: float, h_etage: float, haut: float, entrees: Array[Vector2], balcon := false) -> void:
	var a := Vector2(v[0], v[1])
	var b := Vector2(v[2], v[3])
	var large := a.distance_to(b)
	var dehors := Vector2(b.y - a.y, a.x - b.x) / large
	var milieu := (a + b) * 0.5
	for e in entrees:
		if e.distance_to(milieu) < large * 0.5 + 0.6:
			return
	var genre := int(v[4])
	# Le trottoir monte ou descend : la boutique est de niveau avec son point le plus haut, où s'ouvre alors sa porte.
	var sa := Relief.hauteur(a.x + dehors.x * 0.45, a.y + dehors.y * 0.45)
	var sb := Relief.hauteur(b.x + dehors.x * 0.45, b.y + dehors.y * 0.45)
	var sm := Relief.hauteur(milieu.x + dehors.x * 0.45, milieu.y + dehors.y * 0.45)
	var bas := minf(minf(sa, sb), sm)
	var sol := maxf(maxf(sa, sb), sm) if genre <= EN_PIERRE else sm
	var porte := int(v[8])
	if absf(sa - sb) > 0.25:
		porte = 4 if sa > sb else 0
	# Elle s'arrête sous les fenêtres du premier étage, ou sous le toit.
	var t0 := sol - base
	var rdc := floorf((bas - base) / h_etage + 0.8)
	var dispo := minf(maxf((rdc + 1.0) * h_etage - t0, 2.5), minf(haut - t0 - 0.06, 4.0))
	if dispo < 2.2:
		return
	repere(Vector3(b.x, sol, b.y), dehors)
	_faces.clear()
	for f in [n, Vector3.UP, Vector3.DOWN, -r, r]:
		for k in 6:
			_faces.append(f)
	var coins: Array[Vector3] = []
	for q in [[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1], [-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]]:
		coins.append((r * q[0] + Vector3.UP * q[1] + n * q[2]).normalized())
	_debords.clear()
	for k in FACES:
		_debords.append(Color(coins[k].x, coins[k].y, coins[k].z, t.niveau))
	var pied := sol - bas + 0.12
	var graine := int(v[9])
	var teinte: Color = Devantures.ton(Color.hex(int(v[6]) * 256 + 255))
	if genre >= IMMEUBLE:
		t.sol = Vector2(large, dispo - 0.12)
		_carre(0.0, large, 0.0, dispo, MUR, teinte, Rect2(0, 0, large, dispo), Vector2(DEVANTURE + 256 * genre, graine))
		return
	_devant = 0.76 if balcon else 0.0
	_boutique(v, genre, porte, large, dispo, pied, haut - t0, graine, teinte)
	var metier := int(v[5])
	if metier != VACANT and not _ferme(metier, graine):
		var couche := Relief.assiette(Basis(Vector3.UP, atan2(n.x, n.z)), milieu.x + n.x, milieu.y + n.z, 2.0)
		halos.append(Transform3D(couche * Basis.from_scale(Vector3(large + 1.6, 1.0, 6.4)), Vector3(milieu.x + n.x * 0.2, sm + 0.17, milieu.y + n.z * 0.2)))
		lueurs.append(Color(1.0, 0.92, 0.80).lerp(teinte.lightened(0.4), 0.35))


## Un tiers des commerces de jour baissent leur rideau de fer la nuit.
static func _ferme(metier: int, graine: int) -> bool:
	return graine % 3 == 1 and int(fiche["fermes"][metier]) == 1


func _boutique(v: Array, genre: int, porte: int, large: float, dispo: float, pied: float, corniche: float, graine: int, teinte: Color) -> void:
	var metier := int(v[5])
	var hb := 0.64 if dispo >= 3.0 else maxf(0.44, dispo - 2.34)
	var hg := minf(dispo - hb - 0.06, 2.95)
	var salle := SALLE_VIDE if metier == VACANT else int(fiche["salles"][metier])
	var code := Vector2(DEVANTURE + 256 * (genre + 8 * (metier + 128 * porte)),
			graine + 256 * (int(fiche["voisins"][metier]) + 128 * (salle + (16 if _ferme(metier, graine) else 0))))
	t.sol = Vector2(large, hg)
	_carre(0.0, large, -pied, hg, MUR, teinte, Rect2(0, -pied, large, hg + pied), code)
	if genre == EN_BOIS and riche:
		for x in [0.0, large - 0.24]:
			_coffre(x, x + 0.24, -pied, hg, 0.0, 0.13, teinte, code)
	var lettres := int(v[7])
	var place := large - 0.5
	var bandes: Array = [int(v[10])]
	if int(v[11]) >= 0:
		bandes.append(int(v[11]))
	var sous := int(v[12]) if graine % 10 < 7 and hb > 0.55 else -1
	var hasard := float((graine * 37 + metier * 11) % 100) / 100.0
	var store := hasard < float(fiche["stores"][metier]) and hg + hb > 2.98 and genre != EN_PIERRE
	var neon := int(fiche["neons"][metier]) == 1 and graine % 5 < 2 and genre != EN_PIERRE and not store
	# Le bandeau : une planche moulurée sous sa corniche, un panneau lisse, une boîte lumineuse, ou les lettres à même la pierre.
	var fond := NUIT if neon else teinte
	var devant := 0.16
	if genre == EN_PIERRE:
		_enseigne(bandes, sous, metier, large, hg + 0.10, hb, 0.07, place, teinte, int(v[6]), DECOUPEE, graine)
	else:
		if genre == EN_VERRE:
			devant = 0.09
		elif genre == EN_CAISSON:
			devant = 0.28
		var marge := 0.06 if genre == EN_CAISSON else 0.0
		if not neon:
			fond = Color(teinte.r * 0.86, teinte.g * 0.86, teinte.b * 0.86) if genre == EN_BOIS else teinte
		t.sol = Vector2(large - 2.0 * marge, hb)
		_coffre(marge, large - marge, hg, hg + hb, 0.0, devant, fond, Vector2(DEVANTURE + 256 * (genre + 8 * (metier + 128 * BANDEAU)), graine))
		if genre == EN_BOIS and riche:
			_coffre(-0.06, large + 0.06, hg + hb, hg + hb + 0.09, 0.0, 0.30, teinte.lightened(0.10))
		if genre == EN_CAISSON and not neon:
			_carre(marge + 0.03, large - marge - 0.03, hg + 0.03, hg + hb - 0.03, devant + 0.006, fond, Rect2(0, 0, 0, 0), Vector2(ENSEIGNE, LUMINEUSE))
		if not store:
			var facon := NEON if neon else (LUMINEUSE if genre == EN_CAISSON else PEINTE)
			_enseigne(bandes, sous, metier, large, hg, hb, devant + 0.013, place, fond, lettres, facon, graine)
	if store:
		_store(bandes, large, hg + hb, 1.0 + 0.12 * (graine % 5), teinte, lettres, graine)
	if metier == BARBIER:
		_poteau(0.12 if porte > 2 else large - 0.12)
	# L'enseigne pendue, au bout que la porte laisse libre, si le mur monte assez haut.
	var bout := large - 0.42 if porte < 2 or (porte == 2 and graine % 2) else 0.42
	var y := hg + hb + 0.62
	if y + 0.7 > corniche:
		return
	if metier == PHARMACIE:
		_croix(bout, y + 0.12)
	elif metier == TABAC:
		_silhouette(bout, y + 0.06, 0.95, metier, Color(Devantures.ton(Color(0.86, 0.14, 0.16)), 0.60))
	elif _devant > 0.0:
		return
	elif metier == HOTEL and corniche > 7.0:
		_verticale(bandes[0], bout, hg + hb + 0.35, teinte, lettres)
	elif metier != VACANT and graine % 20 < 11:
		if genre == EN_BOIS or genre == EN_PIERRE:
			var claire := teinte.get_luminance() > 0.30
			_silhouette(bout, y, 0.86, metier, teinte if claire else Devantures.ton(Color.hex(lettres * 256 + 255)))
		else:
			_boite_pendue(bout, y, 0.74, metier, teinte, lettres)


# --------------------------------------------------------------------------- Les morceaux ----

## Un coffre posé contre le mur, de x0 à x1, de y0 à y1, en saillie de z0 à z1. Sa face avant porte un code du shader,
## avec sa place en mètres. Pas de dos : on ne le voit jamais.
func _coffre(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, col: Color, code := Vector2.ZERO) -> void:
	var q := PackedVector3Array([p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1), p(x0, y0, z0), p(x1, y0, z0), p(x1, y1, z0), p(x0, y1, z0)])
	var points := PackedVector3Array()
	points.resize(30)
	for k in 30:
		points[k] = q[FACES[k]]
	t.v.append_array(points)
	t.n.append_array(_faces)
	t.o.append_array(_debords)
	_remplir(30, col)
	var us := PackedVector2Array()
	us.resize(30)
	var codes := us.duplicate()
	if code.x > 0.0:
		# Le bandeau compte depuis son bas ; un pilastre, depuis le pas de la porte.
		var y := y0 if int(code.x) >> 18 == BANDEAU else 0.0
		var x := x0 if y != 0.0 else 0.0
		for k in 6:
			var c: int = FACES[k]
			us[k] = Vector2((x1 if c == 1 or c == 2 else x0) - x, (y1 if c >= 2 else y0) - y)
			codes[k] = code
	t.uv.append_array(us)
	t.uv2.append_array(codes)


func _remplir(combien: int, col: Color) -> void:
	var cs := PackedColorArray()
	cs.resize(combien)
	cs.fill(col)
	t.c.append_array(cs)
	var ss := PackedVector2Array()
	ss.resize(combien)
	ss.fill(t.sol)
	t.sols.append_array(ss)


## Un carré dressé, de quatre coins donnés à partir du bas à gauche, qui montre `place` (y vers le bas pour une planche).
func _quatre(q: PackedVector3Array, sens: Vector3, col: Color, uvs: PackedVector2Array, code: Vector2) -> void:
	t.v.append_array(PackedVector3Array([q[0], q[3], q[2], q[0], q[2], q[1]]))
	t.n.append_array(PackedVector3Array([sens, sens, sens, sens, sens, sens]))
	var rien := Color(0, 0, 0, t.niveau)
	t.o.append_array(PackedColorArray([rien, rien, rien, rien, rien, rien]))
	_remplir(6, col)
	t.uv.append_array(PackedVector2Array([uvs[0], uvs[3], uvs[2], uvs[0], uvs[2], uvs[1]]))
	t.uv2.append_array(PackedVector2Array([code, code, code, code, code, code]))


## Un carré contre la façade. `place` : la place en mètres, ou dans la planche si elle est à l'envers (hauteur négative).
func _carre(x0: float, x1: float, y0: float, y1: float, z: float, col: Color, place: Rect2, code: Vector2) -> void:
	var g := place.position
	var d := g + place.size
	_quatre(PackedVector3Array([p(x0, y0, z), p(x1, y0, z), p(x1, y1, z), p(x0, y1, z)]), n, col,
			PackedVector2Array([g, Vector2(d.x, g.y), d, Vector2(g.x, d.y)]), code)


## Un carré perpendiculaire à la façade, vu de la droite (sens 1) ou de la gauche (sens -1).
func _volet(x: float, y0: float, y1: float, z0: float, z1: float, sens: float, col: Color, place: Rect2, code: Vector2, debout := false) -> void:
	var g := place.position
	var d := g + place.size
	var za := z1 if sens > 0.0 else z0
	var zb := z0 if sens > 0.0 else z1
	var uvs := PackedVector2Array([g, Vector2(d.x, g.y), d, Vector2(g.x, d.y)])
	if debout:
		# Le texte se lit de bas en haut.
		uvs = PackedVector2Array([Vector2(g.x, d.y), g, Vector2(d.x, g.y), d])
	_quatre(PackedVector3Array([p(x, y0, za), p(x, y0, zb), p(x, y1, zb), p(x, y1, za)]), r * sens, col, uvs, code)


## La façon d'une enseigne et la couleur de ses lettres, en un nombre (six bits par teinte).
static func _facon(facon: int, lettres: int) -> Vector2:
	return Vector2(ENSEIGNE, facon + 8 * (((lettres >> 18) & 63) * 4096 + ((lettres >> 10) & 63) * 64 + ((lettres >> 2) & 63)))


## La place d'une bande de texte, ou du petit dessin d'un métier, dans la planche : le bas d'abord.
static func _bande(no: int) -> Rect2:
	var q: Array = fiche["bandes"][no]
	var tout: Array = fiche["taille"]
	return Rect2(float(q[0]) / tout[0], float(q[1] + q[3]) / tout[1], float(q[2]) / tout[0], -float(q[3]) / tout[1])


static func _petit_dessin(metier: int) -> Rect2:
	var q: Array = fiche["dessins"][metier]
	var tout: Array = fiche["taille"]
	var cote: float = fiche["cote"]
	return Rect2(float(q[0]) / tout[0], (float(q[1]) + cote) / tout[1], cote / tout[0], -cote / tout[1])


## Des bandes bout à bout, centrées sur (x, y), aussi hautes qu'elles peuvent dans cette place. Rend leur taille.
func _ecrire(bandes: Array, x: float, y: float, z: float, place: float, haut: float, fond: Color, code: Vector2) -> Vector2:
	var tout := 0.0
	for no in bandes:
		tout += float(fiche["bandes"][no][2])
	var points := float(fiche["bandes"][bandes[0]][3])
	var e := minf(haut / points, place / tout)
	var g := x - tout * e * 0.5
	for no in bandes:
		var l := float(fiche["bandes"][no][2]) * e
		_carre(g, g + l, y - points * e * 0.5, y + points * e * 0.5, z, fond, _bande(no), code)
		g += l
	return Vector2(tout, points) * e


## Le nom sur le bandeau, son sous-titre, et parfois le dessin du métier de chaque côté.
func _enseigne(bandes: Array, sous: int, metier: int, large: float, y: float, hb: float, z: float, place: float, fond: Color, lettres: int, facon: int, graine: int) -> void:
	var code := _facon(facon, lettres)
	var tout := 0.0
	for no in bandes:
		tout += float(fiche["bandes"][no][2])
	# Un nom trop long pour sa façade prend toute la hauteur : pas de sous-titre.
	if sous >= 0 and place / tout * 42.0 < 0.27:
		sous = -1
	var haut := hb * (0.66 if sous >= 0 else 0.80)
	var l := _ecrire(bandes, large * 0.5, y + hb * (0.62 if sous >= 0 else 0.50), z, place, haut, fond, code)
	if sous >= 0:
		_ecrire([sous], large * 0.5, y + hb * 0.21, z, minf(place, l.x * 1.4 + 0.6), hb * 0.27, fond, code)
	var cote := hb * 0.80
	if place - l.x > 2.0 * cote + 0.5 and metier != VACANT and (graine >> 2) % 3 > 0:
		var ecart := minf(l.x * 0.5 + 0.30 + cote * 0.5, (place - cote) * 0.5)
		for s in [-1.0, 1.0]:
			var x: float = large * 0.5 + s * ecart
			_carre(x - cote * 0.5, x + cote * 0.5, y + (hb - cote) * 0.5, y + (hb + cote) * 0.5, z, fond, _petit_dessin(metier), code)


## Un store tendu, rayé ou uni, et son lambrequin qui porte le nom.
func _store(bandes: Array, large: float, haut: float, portee: float, teinte: Color, lettres: int, graine: int) -> void:
	var x0 := 0.10
	var x1 := large - 0.10
	var bord := maxf(haut - 0.62, 2.56)
	var bas := bord - 0.29
	var zero := Vector2.ZERO
	var dessous := teinte.darkened(0.45)
	var dessus := (n * 0.45 + Vector3.UP).normalized()
	var toile := Vector2(ENSEIGNE, UNIE if graine % 3 == 0 else RAYEE)
	var w0 := p(x0, haut - 0.02, 0.05)
	var w1 := p(x1, haut - 0.02, 0.05)
	var f0 := p(x0, bord, portee)
	var f1 := p(x1, bord, portee)
	var b0 := p(x0, bas, portee)
	var b1 := p(x1, bas, portee)
	var l := x1 - x0
	for sens in [1.0, -1.0]:
		# Deux faces dos à dos ; le trait d'encre de chacune déborde sur les côtés et de son côté à elle, pour ne pas couvrir l'autre.
		var haut_: Vector3 = dessus * sens
		var avant: Vector3 = n * sens
		var g := (haut_ - r).normalized()
		var d := (haut_ + r).normalized()
		var g2 := (avant - r).normalized()
		var d2 := (avant + r).normalized()
		var g3 := (avant - r - Vector3.UP).normalized()
		var d3 := (avant + r - Vector3.UP).normalized()
		var col := teinte if sens > 0.0 else dessous
		var code := toile if sens > 0.0 else zero
		t.triangle(w0, w1, f1, haut_, col, g, d, d, zero, Vector2(l, 0), Vector2(l, 1), code)
		t.triangle(w0, f1, f0, haut_, col, g, d, g, zero, Vector2(l, 1), Vector2(0, 1), code)
		t.triangle(f0, f1, b1, avant, col, g2, d2, d3)
		t.triangle(f0, b1, b0, avant, col, g2, d3, g3)
	_ecrire(bandes, large * 0.5, (bord + bas) * 0.5, portee + 0.012, l - 0.3, 0.25, teinte, _facon(PEINTE, lettres))


## Le dessin du métier découpé dans la tôle, pendu à sa potence.
func _silhouette(x: float, y: float, cote: float, metier: int, col: Color) -> void:
	var z := 0.24 + _devant
	for s in [-1.0, 1.0]:
		_volet(x + 0.008 * s, y - cote * 0.5, y + cote * 0.5, z, z + cote, s, col, _petit_dessin(metier), Vector2(ENSEIGNE, SILHOUETTE))
	_potence(x, y + cote * 0.5, z + cote * 0.94)


func _boite_pendue(x: float, y: float, cote: float, metier: int, teinte: Color, lettres: int) -> void:
	var z := 0.20
	_coffre(x - 0.05, x + 0.05, y - cote * 0.5, y + cote * 0.5, z, z + cote, teinte)
	for s in [-1.0, 1.0]:
		_volet(x + 0.058 * s, y - cote * 0.46, y + cote * 0.46, z + cote * 0.04, z + cote * 0.96, s, teinte, _petit_dessin(metier), _facon(LUMINEUSE, lettres))
	_potence(x, y + cote * 0.5, z + cote)


func _potence(x: float, y: float, z: float) -> void:
	_coffre(x - 0.018, x + 0.018, y, y + 0.036, _devant, z, FER)
	_coffre(x - 0.05, x + 0.05, y - 0.16, y + 0.16, _devant, _devant + 0.03, FER)


## La croix verte, allumée jour et nuit (une opacité de 0,60 brille la nuit de sa propre couleur).
func _croix(x: float, y: float) -> void:
	var vert := Color(Devantures.ton(Color(0.16, 0.74, 0.40)), 0.60)
	_coffre(x - 0.07, x + 0.07, y - 0.45, y + 0.45, _devant + 0.50, _devant + 0.80, vert)
	_coffre(x - 0.069, x + 0.069, y - 0.15, y + 0.15, _devant + 0.20, _devant + 1.10, vert)
	_potence(x, y, _devant + 0.22)


## L'enseigne d'un hôtel, dressée le long des étages.
func _verticale(bande: int, x: float, y: float, teinte: Color, lettres: int) -> void:
	var q: Array = fiche["bandes"][bande]
	var e := minf(0.46 / float(q[3]), 3.4 / float(q[2]))
	var l := float(q[2]) * e
	var h := float(q[3]) * e
	_coffre(x - 0.07, x + 0.07, y, y + l + 0.16, 0.22, 0.30 + h, teinte)
	for s in [-1.0, 1.0]:
		_volet(x + 0.078 * s, y + 0.08, y + 0.08 + l, 0.26, 0.26 + h, s, teinte, _bande(bande), _facon(LUMINEUSE, lettres), true)
	for k in [0.3, l - 0.2]:
		_coffre(x - 0.02, x + 0.02, y + k, y + k + 0.05, 0.0, 0.24, FER)


## Le poteau tournant du barbier.
func _poteau(x: float) -> void:
	var spirale := Vector2(ENSEIGNE, SPIRALE)
	_coffre(x - 0.08, x + 0.08, 1.42, 1.52, 0.10, 0.34, FER)
	_coffre(x - 0.08, x + 0.08, 2.14, 2.24, 0.10, 0.34, FER)
	_carre(x - 0.065, x + 0.065, 1.52, 2.14, 0.32, Color.WHITE, Rect2(0, 0, 0.13, 0.62), spirale)
	for s in [-1.0, 1.0]:
		_volet(x + 0.065 * s, 1.52, 2.14, 0.14, 0.32, s, Color.WHITE, Rect2(0, 0, 0.18, 0.62), spirale)
