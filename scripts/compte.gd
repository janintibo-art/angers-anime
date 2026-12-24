extends MeshInstance3D
## La grande ardoise d'Honorine : ce que doit le roi, à la craie. On l'écrit une fois dans une image et l'on pose l'image au mur ;
## l'éponge y passe ensuite, un trait après l'autre (finale.gd). Le lendemain, c'est un soleil que l'on y trouve.

const POLICE := preload("res://polices/main.ttf")
const TAILLE := Vector2(1536, 1024)
const CRAIE := Color(0.97, 0.97, 0.93)
## Dix-huit mille deux cent quarante ardoises en 1455, à 2,162 pour cent l'an.
const DETTE := [["1455", "18 240"], ["1500", "48 265"], ["1600", "419 500"], ["1700", "3 645 900"], ["1800", "31 688 000"], ["1900", "275 400 000"], ["2000", "2 393 600 000"], ["2026", "4 200 000 000"]]
const CORVEES := [["fendre", "Fendre"], ["soupe", "La soupe"], ["echo", "L'Écho"]]
## Où l'éponge est passée : un point tous les cinq centimètres, et ce qu'elle emporte autour d'elle.
const MAILLE := 0.05
const EPONGE := 0.44

var _mat: ShaderMaterial
var _faites := []
var _payee := false
var _taille := Vector2.ZERO
var _grille := Vector2i.ZERO
var _passee := PackedByteArray()
var _image: ImageTexture
var _essuyes := 0               # combien de points sont déjà propres
var _a_montrer := false


## `large`, `haut` : la place qu'il y a au mur ; l'origine est le coin en haut à gauche, pour qui lit.
func preparer(large: float, haut: float) -> void:
	name = "Compte"
	var q := QuadMesh.new()
	q.size = Vector2(large, haut)
	q.center_offset = Vector3(large * 0.5, -haut * 0.5, 0.0)
	mesh = q
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/craie.gdshader")
	_mat.set_shader_parameter("taille", Vector2(large, haut))
	material_override = _mat
	_taille = Vector2(large, haut)
	_grille = Vector2i(roundi(large / MAILLE), roundi(haut / MAILLE))
	propre()


## Rien n'a encore été effacé.
func propre() -> void:
	_passee.clear()
	_passee.resize(_grille.x * _grille.y)
	_essuyes = 0
	_image = null
	_mat.set_shader_parameter("passee", null)
	_mat.set_shader_parameter("sec", 0.0)


## Récrit l'ardoise si quelque chose a changé : les corvées faites, ou plus rien à payer.
func ecrire(faites: Array, payee: bool) -> void:
	if faites == _faites and payee == _payee and _mat.get_shader_parameter("ecrit") != null:
		return
	_faites = faites.duplicate()
	_payee = payee
	var vue := SubViewport.new()
	vue.size = Vector2i(TAILLE)
	vue.transparent_bg = true
	vue.disable_3d = true
	vue.render_target_update_mode = SubViewport.UPDATE_ONCE
	var feuille := Feuille.new()
	feuille.faites = _faites
	feuille.payee = payee
	feuille.size = TAILLE
	vue.add_child(feuille)
	add_child(vue)
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var image := vue.get_texture().get_image() if is_instance_valid(vue) else null
	if is_instance_valid(vue):
		vue.queue_free()
	if image == null or image.is_empty():
		return                                  # sans écran, il n'y a rien à lire
	image.generate_mipmaps()                    # de loin, la craie reste de la craie
	_mat.set_shader_parameter("ecrit", ImageTexture.create_from_image(image))


## L'éponge va d'ici à là, en mètres depuis le coin.
func essuyer(de: Vector2, a: Vector2, rayon := EPONGE) -> void:
	var pas := maxi(ceili(de.distance_to(a) / (rayon * 0.4)), 1)
	for k in range(1, pas + 1):
		_tamponner(de.lerp(a, float(k) / pas) / MAILLE, rayon / MAILLE)
	_a_montrer = true


func _tamponner(ou: Vector2, r: float) -> void:
	for y in range(maxi(int(ou.y - r), 0), mini(int(ou.y + r) + 1, _grille.y)):
		var dy := y + 0.5 - ou.y
		var demi := sqrt(maxf(r * r - dy * dy, 0.0))
		for x in range(maxi(int(ou.x - demi), 0), mini(int(ou.x + demi) + 1, _grille.x)):
			var k := y * _grille.x + x
			if _passee[k] == 0:
				_passee[k] = 255
				_essuyes += 1


## Ce qui est déjà propre, de 0 à 1.
func part_essuyee() -> float:
	return float(_essuyes) / _passee.size()


func _process(_delta: float) -> void:
	if not _a_montrer:
		return
	_a_montrer = false
	var image := Image.create_from_data(_grille.x, _grille.y, false, Image.FORMAT_L8, _passee)
	if _image == null:
		_image = ImageTexture.create_from_image(image)
		_mat.set_shader_parameter("passee", _image)
	else:
		_image.update(image)


## L'eau sèche : il ne reste qu'un mur.
func secher(part: float) -> void:
	_mat.set_shader_parameter("sec", part)


## Ce qui est écrit, à plat.
class Feuille extends Control:
	var faites := []
	var payee := false

	func _draw() -> void:
		if payee:
			_soleil()
			return
		_mot("Monsieur René, duc d'Anjou", Vector2(70, 118), 92)
		for k in 3:
			_trait(Vector2(78, 146 + 15 * k), Vector2(1010 - 34 * k, 140 + 16 * k), 5.0)
		_couronne(Vector2(1160, 96), 1.0)
		var y := 268.0
		for l: Array in DETTE:
			_mot(l[0], Vector2(96, y), 62)
			_mot(l[1], Vector2(300, y), 62, 560.0)
			y += 76.0
		_trait(Vector2(268, 212), Vector2(262, 812), 4.0)
		_mot("Et une.", Vector2(640, y + 4), 54)
		_trait(Vector2(420, 820), Vector2(890, 812), 6.0)
		_mot("Payé : rien", Vector2(96, 968), 60)
		_trait(Vector2(300, 984), Vector2(420, 978), 5.0)
		_mot("Corvées", Vector2(1000, 330), 70)
		for k in CORVEES.size():
			var o := Vector2(1010, 392 + 118 * k)
			for c in 4:
				var a := Vector2(74, 0).rotated(PI * 0.5 * c)
				var coin := o + Vector2(37, 37) - (a + a.rotated(PI * 0.5)) * 0.5
				_trait(coin, coin + a * 1.04, 5.0)
			_mot(CORVEES[k][1], o + Vector2(108, 58), 60)
			if CORVEES[k][0] in faites:
				_trait(o + Vector2(-8, -12), o + Vector2(80, 88), 11.0)
				_trait(o + Vector2(86, -16), o + Vector2(-4, 84), 11.0)
		_bonhomme(Vector2(1290, 850))

	func _mot(texte: String, ou: Vector2, taille: int, large := -1.0) -> void:
		var police: Font = POLICE
		var sens := HORIZONTAL_ALIGNMENT_LEFT if large < 0.0 else HORIZONTAL_ALIGNMENT_RIGHT
		for d in [Vector2.ZERO, Vector2(1.6, 0.8)]:
			draw_string(police, ou + d, texte, sens, large, taille, Color(CRAIE, 0.80))

	## Un trait de craie : deux passages, jamais au même endroit.
	func _trait(a: Vector2, b: Vector2, large: float) -> void:
		var d := (b - a).orthogonal().normalized() * large * 0.30
		draw_line(a, b, Color(CRAIE, 0.75), large, true)
		draw_line(a + d, b - d, Color(CRAIE, 0.75), large * 0.75, true)

	func _ligne(p: PackedVector2Array, large: float) -> void:
		draw_polyline(p, Color(CRAIE, 0.88), large, true)

	func _rond(c: Vector2, r: Vector2, large: float, de := 0.0, a := TAU) -> void:
		var p := PackedVector2Array()
		for k in 41:
			var t := lerpf(de, a, k / 40.0)
			p.append(c + Vector2(cos(t), sin(t)) * r * (1.0 + 0.012 * sin(t * 5.0)))
		_ligne(p, large)

	func _couronne(o: Vector2, g: float) -> void:
		var p := PackedVector2Array()
		for q in [Vector2(0, 60), Vector2(-12, -8), Vector2(22, 26), Vector2(42, -28), Vector2(64, 24), Vector2(98, -10), Vector2(86, 60), Vector2(0, 60)]:
			p.append(o + q * g)
		_ligne(p, 6.0)

	## Le débiteur, tel que le voit la comptabilité.
	func _bonhomme(o: Vector2) -> void:
		_rond(o, Vector2(52, 58), 6.0)
		_couronne(o + Vector2(-43, -112), 1.0)
		for m in [-1.0, 1.0]:
			draw_circle(o + Vector2(18 * m, -8), 6.0, CRAIE)
			_trait(o + Vector2(8 * m, -28), o + Vector2(32 * m, -34), 5.0)
			_trait(o + Vector2(0, 92), o + Vector2(66 * m, 66), 6.0)
		_rond(o + Vector2(0, 34), Vector2(20, 10), 5.0, PI, TAU)
		_trait(o + Vector2(0, 58), o + Vector2(0, 150), 6.0)

	func _soleil() -> void:
		var c := Vector2(1090, 470)
		_rond(c, Vector2(150, 150), 9.0)
		for k in 12:
			var v := Vector2.RIGHT.rotated(TAU * k / 12.0 + 0.1)
			_trait(c + v * 186.0, c + v * (262.0 if k % 2 == 0 else 232.0), 9.0)
		for m in [-1.0, 1.0]:
			_rond(c + Vector2(52 * m, -26), Vector2(22, 26), 8.0, PI, TAU)
		_rond(c + Vector2(0, 26), Vector2(66, 48), 8.0, 0.15, PI - 0.15)
		_mot("René.", Vector2(120, 330), 150)
		_mot("Payé. Un mardi.", Vector2(120, 500), 104)
		_mot("Reste dû : rien.", Vector2(120, 640), 84)
		_mot("Il fait beau.", Vector2(120, 780), 84)
