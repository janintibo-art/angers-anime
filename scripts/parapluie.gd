extends RefCounted
## Les parapluies des passants. Le bras droit tient le manche pendant que le reste du corps marche : les clips « marche »
## et « repos » sont copiés une fois par modèle, avec le bras de « garde », qui a la main à la bonne hauteur.

const Tas := preload("res://scripts/maillage.gd")
const NOM := "Parapluie"
const TEINTES := [0xC8424A, 0x2F4585, 0xF0BE48, 0xDCE9F2, 0x3E8268, 0xE58FB0, 0x35313F, 0x8FC4DE]
const BRAS := ["bras_D", "avant_bras_D"]
## La main qui tient, et le haut du manche, un peu penché vers l'arrière pour couvrir la tête (repère du modèle).
const MAIN := Vector3(-0.19, 1.12, -0.34)
const POINTE := Vector3(-0.04, 2.10, -0.06)
const RAYON := 0.56
const PANS := 8

static var _maillages := {}


static func ouvrir(modele: Node3D, teinte: int, contour: Material, mat: Material) -> void:
	if modele.has_meta("parapluie"):
		return
	var anim: AnimationPlayer = modele.get_meta("anim") if modele.has_meta("anim") else null
	if anim == null or not anim.has_animation("garde"):
		return
	_bras_leve(anim)
	var p := MeshInstance3D.new()
	p.name = NOM
	p.mesh = _maillage(teinte)
	p.material_override = mat
	p.material_overlay = contour
	var haut := (POINTE - MAIN).normalized()
	var cote := haut.cross(Vector3.BACK).normalized()
	p.transform = Transform3D(Basis(cote, haut, cote.cross(haut)), MAIN)
	modele.add_child(p)
	modele.set_meta("parapluie", p)


static func fermer(modele: Node3D) -> void:
	if modele.has_meta("parapluie"):
		(modele.get_meta("parapluie") as Node).queue_free()
		modele.remove_meta("parapluie")


## Les clips partagés par toutes les copies du modèle : une seule fois suffit.
static func _bras_leve(anim: AnimationPlayer) -> void:
	var biblio := anim.get_animation_library("")
	if biblio.has_animation("marche_couvert"):
		return
	var garde := anim.get_animation("garde")
	for nom in ["marche", "repos"]:
		var a := anim.get_animation(nom).duplicate() as Animation
		for t in a.get_track_count():
			var chemin := a.track_get_path(t)
			if not String(chemin.get_concatenated_subnames()) in BRAS or a.track_get_type(t) != Animation.TYPE_ROTATION_3D:
				continue
			var tourne := garde.rotation_track_interpolate(garde.find_track(chemin, Animation.TYPE_ROTATION_3D), garde.length * 0.5)
			while a.track_get_key_count(t) > 0:
				a.track_remove_key(t, 0)
			a.rotation_track_insert_key(t, 0.0, tourne)
		a.loop_mode = Animation.LOOP_LINEAR
		biblio.add_animation(nom + "_couvert", a)


## Huit pans tendus entre les baleines, le bord en feston, le manche et sa crosse. L'origine est dans la main.
static func _maillage(teinte: int) -> ArrayMesh:
	if _maillages.has(teinte):
		return _maillages[teinte]
	var t := Tas.new()
	var toile := Tas.couleur(teinte)
	var dessous := toile.darkened(0.35)
	var haut := (POINTE - MAIN).length()
	var profil := func(k: int, r: float) -> Vector3:
		# r : du centre (0) au bord (1). Entre deux baleines, la toile est tendue : un peu plus près de l'axe.
		var angle := TAU * k / (PANS * 2.0)
		var creux := 1.0 if k % 2 == 0 else 0.94 - 0.05 * r
		return Vector3(cos(angle) * RAYON * r * creux, haut - 0.03 - 0.25 * pow(r, 2.1) + (0.0 if k % 2 == 0 else 0.018 * r), sin(angle) * RAYON * r * creux)
	for k in PANS * 2:
		var bords := [0.0, 0.45, 0.8, 1.0]
		for i in 3:
			var a: Vector3 = profil.call(k, bords[i])
			var b: Vector3 = profil.call(k + 1, bords[i])
			var c: Vector3 = profil.call(k + 1, bords[i + 1])
			var d: Vector3 = profil.call(k, bords[i + 1])
			var pan := Vector3(cos(TAU * (floorf(k / 2.0) + 0.5) / PANS) * 0.55 * bords[i + 1], 1.0, sin(TAU * (floorf(k / 2.0) + 0.5) / PANS) * 0.55 * bords[i + 1]).normalized()
			# Un pan sur deux d'un ton plus clair : la toile se lit même à contre-jour.
			var col := toile if (k / 2) % 2 == 0 else toile.lightened(0.12)
			for tri in [[a, d, c], [a, c, b]]:
				if (tri[1] - tri[0]).cross(tri[2] - tri[0]).length() < 0.000001:
					continue
				t.triangle(tri[0], tri[1], tri[2], pan, col, pan, pan, pan)
				t.triangle(tri[0] - pan * 0.006, tri[1] - pan * 0.006, tri[2] - pan * 0.006, -pan, dessous, -pan, -pan, -pan)
	var metal := Tas.couleur(0x6E7384)
	t.barre(Vector3(0, -0.10, 0), Vector3(0, haut + 0.05, 0), 0.010, metal, 5)
	var crosse := Tas.couleur(0x6B4730)
	t.barre(Vector3(0, -0.16, 0), Vector3(0, 0.04, 0), 0.018, crosse, 6)
	t.barre(Vector3(0, -0.16, 0), Vector3(0.05, -0.20, 0), 0.016, crosse, 5)
	t.barre(Vector3(0.05, -0.20, 0), Vector3(0.09, -0.15, 0), 0.015, crosse, 5)
	_maillages[teinte] = t.maillage(true)
	return _maillages[teinte]
