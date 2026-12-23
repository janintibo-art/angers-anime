extends "res://scripts/monuments.gd"
## Les portes par où l'on entre : une vraie devanture en relief pour chaque boutique visitable, avec son nom, son
## étalage et ses lampes ; une porte de vieille pierre pour le château. Les autres boutiques de la ville sont
## peintes par toon.gdshaderinc.

const Echoppes := preload("res://scripts/echoppes.gd")

## Par métier : la boiserie, les lettres, le fond de la vitrine, et ce qui s'écrit sous le nom.
const METIERS := {
	"boulangerie": [Color(0.64, 0.36, 0.17), Color(1.0, 0.90, 0.66), Color(0.82, 0.62, 0.40), "Boulangerie"],
	"librairie": [Color(0.15, 0.31, 0.38), Color(0.96, 0.84, 0.54), Color(0.62, 0.48, 0.34), "Librairie"],
	"cafe": [Color(0.17, 0.35, 0.26), Color(0.98, 0.88, 0.62), Color(0.60, 0.44, 0.30), "Café"],
	"fleuriste": [Color(0.72, 0.42, 0.56), Color(1.0, 0.97, 0.90), Color(0.66, 0.76, 0.60), "Fleuriste"],
	"epicerie": [Color(0.50, 0.15, 0.19), Color(0.96, 0.82, 0.50), Color(0.74, 0.58, 0.40), ""],
	"boutique": [Color(0.25, 0.28, 0.45), Color(0.95, 0.88, 0.72), Color(0.76, 0.70, 0.74), "Atelier de créateurs"],
	"jeux": [Color(0.42, 0.26, 0.50), Color(1.0, 0.86, 0.46), Color(0.50, 0.40, 0.56), "Jeux de société"],
	"mangas": [Color(0.80, 0.22, 0.19), Color(1.0, 0.97, 0.92), Color(0.96, 0.80, 0.78), "Mangas"],
}
## Où le nom commence dans « Boulangerie Au Bon Pain d'Anjou » ; l'épicerie garde le sien en entier.
const NOMS := {"epicerie": 0}
## La boutique de mangas est près d'un angle : sa devanture s'arrête avant.
const A_GAUCHE := {"mangas": 1.45}
const LARGE := 1.95
const HAUT := 2.5
const SAILLIE := 0.46
const OR := Color(0.86, 0.66, 0.28)
## L'opacité qui dit au dessin : cet article est sous les lampes de la vitrine, la nuit.
const EN_VITRINE := 0.74

static var _matiere: ShaderMaterial


## Les couleurs sont choisies à l'œil sur téléphone ; en Forward+, elles paraîtraient délavées (voir TON, toon.gdshaderinc).
static func ton(c: Color) -> Color:
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		return c
	return Color(pow(c.r, 1.5), pow(c.g, 1.5), pow(c.b, 1.5), c.a)


static func preparer_la_matiere() -> void:
	if _matiere == null:
		var trait_ := ShaderMaterial.new()
		trait_.shader = preload("res://shaders/contour.gdshader")
		trait_.set_shader_parameter("epaisseur_min", 0.012)
		_matiere = ShaderMaterial.new()
		_matiere.shader = preload("res://shaders/toon_objet.gdshader")
		_matiere.next_pass = trait_


## Bâtit la porte décrite par `d` (voir « interieurs » dans les données) au pied `base` de son mur.
static func batir(racine: Node3D, d: Dictionary, base: Vector3, dehors: Vector2) -> void:
	preparer_la_matiere()
	var m := new()
	m.t = Tas.new()
	m.fin = Tas.new()
	m.repere(base, dehors)
	var type := String(d.get("type", ""))
	if METIERS.has(type):
		m._boutique(d, type)
	elif type == "guet":
		m._guet()
	else:
		m._porte_de_pierre(String(d.get("id", "")))
	m._rendre(racine, "Porte_" + String(d.get("id", "")), _matiere, 70.0)
	var corps := racine.get_node_or_null("Porte_%s_solide" % d.get("id", ""))
	if corps:
		corps.add_to_group("insaisissable")


func _boutique(d: Dictionary, type: String) -> void:
	var metier: Array = METIERS[type]
	var bois := ton(metier[0])
	var clair := bois.lightened(0.14)
	var sombre := bois.darkened(0.22)
	var lettres := ton(metier[1])
	var x0 := -float(A_GAUCHE.get(type, LARGE))
	var x1 := LARGE
	var milieu := (x0 + x1) * 0.5
	var large := x1 - x0
	# De chaque côté de la porte, une vitrine en saillie : le soubassement, la tablette, le fond éclairé la nuit.
	var lueur := ton(metier[2])
	lueur.a = 0.68
	for v in [[x0, -0.60], [0.60, x1]]:
		var a: float = v[0]
		var b: float = v[1]
		var m := (a + b) * 0.5
		var l := b - a
		bloc(t, m, -0.3, l, 0.86, 0.0, SAILLIE, bois)
		bloc(fin, m, 0.12, l - 0.28, 0.32, SAILLIE, SAILLIE + 0.02, sombre)
		bloc(t, m, 0.56, l + 0.04, 0.06, 0.0, SAILLIE + 0.05, clair)
		plaque(t, a + 0.10, b - 0.10, 0.62, HAUT, 0.12, lueur)
		bloc(fin, m, 1.44, l - 0.2, 0.04, 0.12, 0.31, clair)
		for x in [a + 0.06, b - 0.06]:
			bloc(t, x, 0.62, 0.12, HAUT - 0.62, 0.0, SAILLIE, bois)
		bloc(fin, m, 2.12, l - 0.2, 0.05, SAILLIE - 0.05, SAILLIE - 0.01, clair)
		for k in 2:
			bloc(fin, a + l * (k + 1) / 3.0, 2.15, 0.04, HAUT - 2.15, SAILLIE - 0.05, SAILLIE - 0.01, clair)
		var avant := fin.c.size()
		_etalage(type, a + 0.16, b - 0.16)
		for k in range(avant, fin.c.size()):
			fin.c[k].a = EN_VITRINE
		_mur_solide([p(a, -0.3, 0.0), p(a, -0.3, SAILLIE), p(b, -0.3, SAILLIE), p(b, -0.3, 0.0)], HAUT + 0.3)
	# La porte vitrée, en retrait, sous son imposte.
	var verre := ton(Color(0.56, 0.72, 0.82))
	verre.a = 0.68
	bloc(t, 0.0, -0.3, 1.2, 0.36, 0.0, SAILLIE + 0.16, ton(Color(0.80, 0.76, 0.68)))
	bloc(t, 0.0, 0.06, 1.2, HAUT - 0.06, 0.0, 0.13, bois)
	for e in [[0.92, 2.02], [2.16, HAUT - 0.06]]:
		plaque(t, -0.38, 0.38, e[0], e[1], 0.15, verre)
	bloc(fin, 0.0, 0.20, 0.78, 0.58, 0.13, 0.16, sombre)
	for x in [-0.42, 0.42]:
		bloc(fin, x, 0.06, 0.08, 2.0, 0.13, 0.18, clair)
	for y in [0.86, 1.44, 2.03]:
		bloc(fin, 0.0, y, 0.84, 0.06, 0.13, 0.18, clair)
	bloc(fin, 0.0, 0.92, 0.04, 1.10, 0.13, 0.175, clair)
	bloc(fin, 0.33, 0.98, 0.035, 0.30, 0.18, 0.24, ton(OR))
	# Le bandeau, ses filets d'or, sa corniche, et le nom.
	bloc(t, milieu, HAUT, large + 0.06, 0.68, 0.0, SAILLIE + 0.05, bois)
	for y in [HAUT + 0.05, HAUT + 0.60]:
		bloc(fin, milieu, y, large - 0.14, 0.022, SAILLIE + 0.05, SAILLIE + 0.06, lettres)
	bloc(t, milieu, HAUT + 0.68, large + 0.26, 0.11, 0.0, SAILLIE + 0.18, clair)
	var nom := String(d["nom"])
	if not NOMS.has(type):
		nom = nom.substr(nom.find(" ") + 1)
	var sous := String(metier[3])
	_nom(nom, milieu, HAUT + (0.40 if sous else 0.34), minf(large - 0.5, 3.2), 0.30 if sous else 0.34, lettres)
	if sous:
		_nom(sous, milieu, HAUT + 0.16, large - 1.2, 0.12, lettres)
	# Deux cols de cygne, allumés la nuit.
	var fer := Color(0.10, 0.10, 0.13)
	for x in [x0 + 0.55, x1 - 0.55]:
		var pied := p(x, HAUT + 0.84, 0.10)
		var bout := p(x, HAUT + 1.02, SAILLIE + 0.34)
		fin.barre(pied, p(x, HAUT + 1.12, 0.32), 0.016, fer, 5)
		fin.barre(p(x, HAUT + 1.12, 0.32), bout, 0.016, fer, 5)
		fin.boule(bout + Vector3(0, -0.10, 0), Vector3(0.13, 0.10, 0.13), ton(metier[0]).darkened(0.3), 8, 1, true)
		fin.boule(bout + Vector3(0, -0.12, 0), Vector3(0.085, 0.07, 0.085), LUEUR, 8, 4)


## Un nom sur la devanture, aussi haut qu'il peut sans dépasser `place`.
func _nom(texte: String, x: float, y: float, place: float, haut: float, col: Color) -> void:
	var police: Font = preload("res://polices/titres.ttf")
	var long := police.get_string_size(texte, HORIZONTAL_ALIGNMENT_LEFT, -1, 72).x / 72.0
	ecrire(texte, x, y, SAILLIE + 0.062, minf(haut, place / maxf(long, 0.1)), col, 70.0)
	textes[-1].outline_size = 0


func _hasard(k: int) -> float:
	return fposmod(sin(k * 12.9898 + o.x) * 43758.5453, 1.0)


## Ce qui se vend, posé sur la tablette (0,62 m) et sur l'étagère (1,48 m), entre a et b.
func _etalage(type: String, a: float, b: float) -> void:
	var l := b - a
	var bas := 0.62
	var etagere := 1.48
	var no := 0 if a < 0.0 else 40
	match type:
		"boulangerie":
			var pains := [Color(0.80, 0.54, 0.26), Color(0.70, 0.43, 0.20), Color(0.89, 0.68, 0.36)]
			for k in 4:
				var x := a + l * (k + 0.5) / 4.0
				for j in 2:
					fin.boule(p(x, bas + 0.09, 0.32 - j * 0.16), Vector3(0.115, 0.09, 0.10), ton(pains[(k + j) % 3]), 8, 5)
			for k in 3:
				var x := a + 0.10 + k * 0.09
				fin.barre(p(x, bas + 0.05, 0.13), p(x + 0.05, bas + 0.68, 0.11), 0.032, ton(pains[k]), 6)
			for k in 5:
				var x := a + l * (k + 0.5) / 5.0
				fin.barre(p(x - 0.10, etagere + 0.045, 0.16), p(x + 0.10, etagere + 0.045, 0.20), 0.045, ton(pains[(k + 1) % 3]), 6)
				fin.boule(p(x, etagere + 0.08, 0.18), Vector3(0.05, 0.05, 0.05), ton(pains[k % 3]).lightened(0.1), 6, 4)
		"librairie", "mangas":
			var teintes: Array = Echoppes.TENDRES if type == "mangas" else [Color(0.66, 0.20, 0.22), Color(0.20, 0.36, 0.60),
					Color(0.22, 0.50, 0.38), Color(0.86, 0.70, 0.30), Color(0.48, 0.30, 0.54)]
			for k in 4:
				var x := a + l * (k + 0.5) / 4.0
				var h := 0.34 + 0.08 * _hasard(no + k)
				var col := ton(teintes[(k + no) % teintes.size()])
				bloc(fin, x, bas, 0.21, h, 0.28, 0.32, col)
				bloc(fin, x, bas + h * 0.58, 0.13, h * 0.22, 0.32, 0.325, ton(Color(0.97, 0.94, 0.86)))
			var x := a
			var k := 0
			while x < b - 0.05:
				var e := 0.035 + 0.03 * _hasard(no + 60 + k)
				bloc(fin, x + e * 0.5, etagere, e * 0.92, 0.24 + 0.08 * _hasard(no + 90 + k), 0.08, 0.24, ton(teintes[int(_hasard(no + 30 + k) * 97.0) % teintes.size()]))
				x += e
				k += 1
			if type == "mangas" and no:
				# Le chat qui porte chance.
				var ici := (a + b) * 0.5
				var blanc := ton(Color(0.98, 0.96, 0.92))
				fin.boule(p(ici, bas + 0.10, 0.16), Vector3(0.10, 0.12, 0.09), blanc, 8, 5)
				fin.boule(p(ici, bas + 0.27, 0.17), Vector3(0.09, 0.08, 0.08), blanc, 8, 5)
				for c in [-1.0, 1.0]:
					pyramide(fin, p(ici + c * 0.055, bas + 0.32, 0.17), 0.05, 0.07, blanc)
				fin.barre(p(ici + 0.08, bas + 0.14, 0.18), p(ici + 0.11, bas + 0.38, 0.20), 0.025, blanc, 6)
				bloc(fin, ici, bas + 0.18, 0.13, 0.025, 0.16, 0.265, ton(Color(0.80, 0.16, 0.16)))
		"cafe":
			for k in 4:
				var x := a + l * (k + 0.5) / 4.0
				fin.boule(p(x, bas, 0.30), Vector3(0.05, 0.075, 0.05), ton(Color(0.97, 0.95, 0.90)), 8, 1, true)
				fin.boule(p(x, bas, 0.30), Vector3(0.085, 0.012, 0.085), ton(Color(0.97, 0.95, 0.90)), 8, 1, true)
				fin.boule(p(x, bas + 0.07, 0.30), Vector3(0.042, 0.007, 0.042), ton(Color(0.30, 0.18, 0.11)), 8, 1, true)
				bloc(fin, x, bas, 0.16, 0.26, 0.10, 0.20, ton([Color(0.46, 0.28, 0.18), Color(0.72, 0.56, 0.36)][k % 2]))
			var verres := [Color(0.24, 0.46, 0.30), Color(0.62, 0.32, 0.16), Color(0.52, 0.14, 0.20), Color(0.80, 0.72, 0.46)]
			for k in 6:
				var x := a + l * (k + 0.5) / 6.0
				fin.boule(p(x, etagere, 0.16), Vector3(0.042, 0.20, 0.042), ton(verres[(k + no) % 4]), 7, 1, true)
				fin.boule(p(x, etagere + 0.19, 0.16), Vector3(0.017, 0.10, 0.017), ton(verres[(k + no) % 4]).darkened(0.15), 6, 1, true)
			if no:
				# L'ardoise du jour, sur le trottoir.
				var x := b - 0.10
				bloc(fin, x, 0.04, 0.56, 0.86, SAILLIE + 0.30, SAILLIE + 0.34, ton(Color(0.50, 0.33, 0.21)))
				bloc(fin, x, 0.12, 0.46, 0.70, SAILLIE + 0.34, SAILLIE + 0.35, Color(0.09, 0.11, 0.11))
				for i in 4:
					bloc(fin, x - 0.03 * (i % 2), 0.66 - i * 0.13, 0.34 - 0.07 * (i % 3), 0.028, SAILLIE + 0.35, SAILLIE + 0.355, Color(0.86, 0.86, 0.82))
		"fleuriste":
			var fleurs := [Color(0.90, 0.28, 0.36), Color(0.98, 0.78, 0.25), Color(0.74, 0.44, 0.82), Color(0.98, 0.95, 0.90), Color(0.98, 0.54, 0.26), Color(0.94, 0.52, 0.68)]
			for k in 8:
				var en_haut := k >= 4
				var x := a + l * (k % 4 + 0.5) / 4.0
				_bouquet(p(x, etagere if en_haut else bas, 0.17 if en_haut else 0.27), 0.70 if en_haut else 1.0, ton(fleurs[(k + no) % 6]), k)
			# Deux seaux de fleurs débordent sur le trottoir.
			for k in 2:
				_bouquet(p(a + l * (0.25 + 0.5 * k), 0.0, SAILLIE + 0.24), 1.55, ton(fleurs[(k * 2 + no / 8) % 6]), k + 20)
		"epicerie":
			var fruits := [Color(0.96, 0.55, 0.14), Color(0.84, 0.18, 0.17), Color(0.56, 0.74, 0.24), Color(0.97, 0.83, 0.28)]
			for k in 3:
				var x := a + l * (k + 0.5) / 3.0
				bloc(fin, x, bas, l / 3.0 - 0.04, 0.10, 0.10, 0.42, ton(Color(0.66, 0.47, 0.29)))
				for j in 6:
					fin.boule(p(x + (j % 3 - 1) * 0.105, bas + 0.13, 0.34 - (j / 3) * 0.12), Vector3(0.055, 0.055, 0.055), ton(fruits[(k + no) % 4]), 7, 4)
			for k in 6:
				var x := a + l * (k + 0.5) / 6.0
				fin.boule(p(x, etagere, 0.16), Vector3(0.055, 0.15, 0.055), ton(fruits[(k * 3 + no) % 4]).darkened(0.1), 7, 1, true)
				fin.boule(p(x, etagere + 0.15, 0.16), Vector3(0.058, 0.03, 0.058), ton(Color(0.96, 0.94, 0.88)), 7, 1, true)
		"boutique":
			var tissus := [Color(0.76, 0.24, 0.30), Color(0.24, 0.42, 0.62), Color(0.93, 0.80, 0.48), Color(0.36, 0.56, 0.46)]
			for k in 2:
				# Un buste de couture sur son pied.
				var x := a + l * (0.28 + 0.44 * k)
				var col := ton(tissus[(k + no / 20) % 4])
				fin.barre(p(x, bas, 0.26), p(x, bas + 0.22, 0.26), 0.016, Color(0.12, 0.11, 0.13), 5)
				fin.boule(p(x, bas + 0.40, 0.26), Vector3(0.115, 0.20, 0.09), col, 9, 5)
				fin.boule(p(x, bas + 0.56, 0.26), Vector3(0.145, 0.085, 0.09), col, 9, 5)
				fin.boule(p(x, bas + 0.66, 0.26), Vector3(0.035, 0.06, 0.035), ton(Color(0.92, 0.84, 0.72)), 7, 4)
			for k in 4:
				var x := a + l * (k + 0.5) / 4.0
				for j in 3:
					bloc(fin, x, etagere + j * 0.055, 0.20, 0.05, 0.08, 0.24, ton(tissus[(k + j) % 4]))
		"jeux":
			for k in 4:
				var x := a + l * (k + 0.5) / 4.0
				var y := bas
				for j in 3 - k % 2:
					var h := 0.07 + 0.05 * _hasard(no + k * 5 + j)
					bloc(fin, x, y, 0.23, h, 0.10, 0.38, ton(Echoppes.VIFS[(k * 3 + j + no / 8) % Echoppes.VIFS.size()]))
					y += h
			for k in 5:
				var x := a + l * (k + 0.5) / 5.0
				bloc(fin, x, etagere, 0.19, 0.24, 0.08, 0.13, ton(Echoppes.VIFS[(k * 5 + no / 8 + 1) % Echoppes.VIFS.size()]))
			Echoppes._de_vingt(fin, p(a + l * (0.38 if no else 0.62), bas + 0.40, 0.26), 0.12, ton(Color(0.84, 0.20, 0.18)))


func _bouquet(pied: Vector3, taille: float, col: Color, k: int) -> void:
	fin.boule(pied, Vector3(0.075, 0.13, 0.075) * taille, ton(Color(0.62, 0.66, 0.70)), 8, 1, true)
	fin.boule(pied + Vector3(0, 0.19 * taille, 0), Vector3(0.12, 0.09, 0.11) * taille, ton(Color(0.30, 0.54, 0.28)), 7, 4)
	for j in 5:
		var tour := TAU * j / 5.0 + k
		var ici := pied + Vector3(cos(tour) * 0.075, 0.25 + 0.03 * (j % 2), sin(tour) * 0.075) * taille
		fin.boule(ici, Vector3(0.05, 0.045, 0.05) * taille, col.lightened(0.10 * (j % 2)), 6, 3)


## Le poste du guet : deux vantaux bleus vitrés sous leur imposte, entre deux pilastres. Son bandeau et ses lanternes
## bleues sont posés par interieurs.gd.
func _guet() -> void:
	var pierre := ton(Color(0.90, 0.86, 0.76))
	var bleu := ton(Color(0.19, 0.27, 0.54))
	var verre := ton(Color(0.58, 0.74, 0.84))
	verre.a = 0.68
	for c in [-1.0, 1.0]:
		bloc(t, c * 1.12, -0.3, 0.32, 3.55, 0.0, 0.28, pierre)
		bloc(t, c * 1.12, -0.3, 0.42, 0.68, 0.0, 0.34, pierre.darkened(0.08))
		bloc(t, c * 1.12, 2.92, 0.42, 0.10, 0.0, 0.34, pierre.darkened(0.08))
		bloc(t, c * 0.48, 0.06, 0.94, 2.36, 0.0, 0.12, bleu)
		for x in [c * 0.27, c * 0.69]:
			bloc(fin, x, 0.22, 0.32, 0.66, 0.12, 0.145, bleu.darkened(0.2))
			plaque(fin, x - 0.16, x + 0.16, 1.10, 2.22, 0.13, verre)
			bloc(fin, x, 1.64, 0.32, 0.035, 0.13, 0.155, bleu.lightened(0.12))
		bloc(fin, c * 0.10, 0.98, 0.035, 0.32, 0.12, 0.20, ton(OR))
	bloc(fin, 0.0, 0.06, 0.03, 2.36, 0.12, 0.135, bleu.darkened(0.45))
	bloc(t, 0.0, 2.42, 1.94, 0.10, 0.0, 0.20, pierre)
	plaque(t, -0.96, 0.96, 2.52, 3.02, 0.12, verre)
	for k in 3:
		bloc(fin, -0.48 + 0.48 * k, 2.52, 0.045, 0.50, 0.12, 0.16, bleu)
	bloc(t, 0.0, 3.02, 2.60, 0.44, 0.0, 0.30, pierre)
	bloc(t, 0.0, -0.3, 2.5, 0.36, 0.0, 0.78, ton(Color(0.80, 0.76, 0.68)))


## La porte d'un vieux bâtiment : deux vantaux de chêne cloutés sous un arc brisé, dans un encadrement de tuffeau.
func _porte_de_pierre(id: String) -> void:
	var pierre := ton(Color(0.88, 0.81, 0.67))
	var claire := ton(Color(0.95, 0.89, 0.76))
	var chene := ton(Color(0.40, 0.25, 0.16))
	var fer := Color(0.10, 0.10, 0.13)
	var haut := 3.55
	var arc := arcade(1.70, 1.95, 3.05, true)
	# Le massif de pierre, percé de l'arc.
	for c in [-1.0, 1.0]:
		bloc(t, c * 1.05, -0.3, 0.40, haut + 0.3, 0.0, 0.30, pierre)
	ecoincons(t, 0.0, 0.0, arc, haut, 0.30, pierre)
	bloc(t, 0.0, haut, 2.62, 0.14, 0.0, 0.38, claire)
	moulure(t, 0.0, 0.0, arc, 0.11, 0.30, 0.38, claire)
	fond(t, 0.0, 0.0, arc, 0.10, chene)
	moulure(fin, 0.0, 0.0, arcade(1.52, 1.95, 2.92, true), 0.09, 0.10, 0.20, pierre.darkened(0.12))
	for k in 8:
		var x := -0.665 + 0.19 * k
		if absf(x) > 0.05:
			bloc(fin, x, 0.06, 0.018, 2.15 + 0.62 * (1.0 - absf(x) / 0.85), 0.10, 0.115, chene.darkened(0.35))
	bloc(fin, 0.0, 0.06, 0.05, 2.80, 0.10, 0.13, chene.darkened(0.45))
	for y in [0.55, 1.75]:
		for c in [-1.0, 1.0]:
			bloc(fin, c * 0.42, y, 0.66, 0.07, 0.11, 0.14, fer)
			for k in 4:
				fin.boule(p(c * (0.18 + 0.16 * k), y + 0.035, 0.145), Vector3(0.022, 0.022, 0.022), fer.lightened(0.18), 5, 3)
	for c in [-1.0, 1.0]:
		fin.boule(p(c * 0.13, 1.15, 0.16), Vector3(0.055, 0.055, 0.03), fer.lightened(0.1), 7, 4)
	bloc(t, 0.0, -0.3, 2.3, 0.36, 0.0, 0.72, ton(Color(0.80, 0.76, 0.68)))
	# Une lanterne à la clé de l'arc ; au Logis et à la chapelle, les lis d'Anjou.
	if id == "logis" or id == "chapelle":
		for x in [-0.72, 0.72]:
			lis(x, 3.10, 0.34, 0.22)
	for c in [-1.0, 1.0]:
		var ou := p(c * 1.05, 2.30, 0.46)
		fin.barre(p(c * 1.05, 2.52, 0.30), p(c * 1.05, 2.52, 0.48), 0.015, fer, 5)
		fin.boite(ou, Vector3(0.13, 0.20, 0.13), LUEUR, angle)
		fin.boite(ou + Vector3(0, 0.12, 0), Vector3(0.18, 0.04, 0.18), fer, angle)
		fin.boite(ou - Vector3(0, 0.12, 0), Vector3(0.16, 0.03, 0.16), fer, angle)
