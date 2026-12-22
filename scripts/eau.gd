extends RefCounted
## L'eau de la Maine, de la Loire et des étangs : sa matière (shaders/eau.gdshader), la carte de ce qu'elle
## reflète (donnees/rives.bin, fabriquée par outils/eau/fabriquer_rives.py) et ses couleurs du moment.

const Paquet := preload("res://scripts/paquet.gd")
const Tas := preload("res://scripts/maillage.gd")
const FICHIER := "res://donnees/rives.bin"
## La couleur que portent les nappes d'eau dans les données, par laquelle on les reconnaît.
const REPERE := 0x4FA6DC

## Jour, heure dorée, nuit, puis jour et nuit de pluie : le fond, l'eau des bords, le haut et le bas du ciel, les nuages, l'astre, et ce que
## les façades reçoivent de lumière.
const TEINTES := [
	[Color(0.20, 0.44, 0.60), Color(0.19, 0.36, 0.40), Color(0.30, 0.57, 0.92), Color(0.74, 0.88, 0.98), Color(0.97, 0.98, 1.0), Color(1.0, 0.96, 0.86), Color(1.0, 1.0, 1.0)],
	[Color(0.30, 0.30, 0.48), Color(0.26, 0.24, 0.34), Color(0.46, 0.44, 0.72), Color(1.0, 0.76, 0.52), Color(1.0, 0.82, 0.68), Color(1.0, 0.78, 0.44), Color(1.0, 0.84, 0.66)],
	[Color(0.05, 0.09, 0.20), Color(0.04, 0.06, 0.13), Color(0.05, 0.08, 0.20), Color(0.13, 0.19, 0.38), Color(0.24, 0.29, 0.46), Color(0.80, 0.86, 1.0), Color(0.42, 0.47, 0.66)],
	[Color(0.30, 0.42, 0.47), Color(0.25, 0.34, 0.36), Color(0.56, 0.63, 0.71), Color(0.80, 0.84, 0.88), Color(0.88, 0.91, 0.94), Color(0, 0, 0), Color(0.80, 0.84, 0.90)],
	[Color(0.07, 0.10, 0.18), Color(0.05, 0.07, 0.12), Color(0.08, 0.10, 0.18), Color(0.18, 0.20, 0.31), Color(0.24, 0.27, 0.38), Color(0, 0, 0), Color(0.40, 0.44, 0.60)],
]


static func matiere(finesse: int) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/eau_miroir.gdshader" if finesse > 1 else "res://shaders/eau.gdshader")
	var paquet := Paquet.new()
	if not paquet.ouvrir(FICHIER):
		return mat
	var t := paquet.table
	var large := int(t["colonnes"])
	var haut := int(t["rangs"])
	for nom in ["formes", "couleurs"]:
		var im := Image.create_from_data(large, haut, false, Image.FORMAT_RGBA8, paquet.octets(nom))
		mat.set_shader_parameter(nom, ImageTexture.create_from_image(im))
	var trame := Image.create_from_data(256, 256, false, Image.FORMAT_RGBA8, paquet.octets("ondes"))
	trame.generate_mipmaps()
	mat.set_shader_parameter("ondes", ImageTexture.create_from_image(trame))
	var pas := float(t["pas"])
	mat.set_shader_parameter("cadre", Vector4(float(t["x0"]) - pas * 0.5, float(t["z0"]) - pas * 0.5, 1.0 / (large * pas), 1.0 / (haut * pas)))
	return mat


static func regler(mat: ShaderMaterial, ambiance: int, soleil: DirectionalLight3D, pluie := false) -> void:
	var t: Array = TEINTES[ambiance if not pluie else (4 if ambiance == 2 else 3)]
	var noms := ["fond", "bord", "ciel_haut", "ciel_bas", "nuage", "astre", "jour"]
	for i in noms.size():
		mat.set_shader_parameter(noms[i], t[i])
	mat.set_shader_parameter("vers_astre", soleil.basis.z.normalized())
