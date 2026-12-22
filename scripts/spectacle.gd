extends Node3D
## Ce qui vit au Grand Théâtre : les deux pans du rideau, la poursuite et le public. La salle elle-même sort de
## l'atelier (outils/blender/grandes_salles.py) ; sa fiche dit qui est assis où.
## Au bord de l'allée, de vrais personnages ; ailleurs, un public simplifié que son shader anime.

const Perso := preload("res://scripts/personnage.gd")
const Qualite := preload("res://scripts/qualite.gd")
const Effets := preload("res://scripts/effets.gd")
## Les réactions gagnent la salle par vagues, comme pour de vrai.
const VAGUE := 0.45

var vrais: Array[Node3D] = []
var _public: ShaderMaterial
var _elan: Tween
var _tour := 0


## Pose le tout dans la salle. Le rideau et la poursuite sont ses enfants directs : l'histoire les cherche par leur nom.
func installer(salle: Node3D, fiche: Dictionary, interieurs: GDScript) -> void:
	name = "Public"
	salle.add_child(self)
	for cote in [-1.0, 1.0]:
		var pan: MeshInstance3D = interieurs.objet("rideau_theatre")
		pan.name = "Rideau_G" if cote < 0 else "Rideau_D"
		pan.set_meta("ferme", Vector3(21.7, 1.1 + 3.7, 11 + cote * 5.0))
		pan.set_meta("ouvert", Vector3(21.7, 1.1 + 3.7, 11 + cote * 9.0))
		pan.position = pan.get_meta("ouvert")
		pan.scale.z = 0.2
		salle.add_child(pan)
	var spot := SpotLight3D.new()
	spot.name = "Poursuite"
	spot.light_energy = 6.0
	spot.spot_range = 30.0
	spot.spot_angle = 7.0
	spot.light_color = Color(1.0, 0.92, 0.75)
	salle.add_child(spot)
	spot.look_at_from_position(Vector3(4.3, 1.65, 1.0), Vector3(25.5, 2.2, 11.0))
	var tetes: Array = []
	_asseoir(fiche.get("public", []), tetes, interieurs)
	for v in fiche.get("vrais", []):
		tetes.append(Vector3(float(v[0]) - 0.02, 1.38, float(v[1])))
	salle.set_meta("spectateurs", tetes)
	_vrais(fiche.get("vrais", []))


## Le public simplifié : une poignée de modèles répétés, un seul dessin chacun.
func _asseoir(places: Array, tetes: Array, interieurs: GDScript) -> void:
	_public = ShaderMaterial.new()
	_public.shader = preload("res://shaders/public.gdshader")
	_public.set_shader_parameter("finesse", 1.0 if Qualite.actuel() != Qualite.BASSE else 0.0)
	var par_modele := {}
	for p in places:
		if not par_modele.has(int(p[2])):
			par_modele[int(p[2])] = []
		par_modele[int(p[2])].append(Vector3(p[0], 0.0, p[1]))
		tetes.append(Vector3(float(p[0]) - 0.02, 1.38, float(p[1])))
	for g in par_modele:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = load("%spublic_%d.res" % [interieurs.DOSSIER, g])
		mm.instance_count = par_modele[g].size()
		for i in par_modele[g].size():
			var ou: Vector3 = par_modele[g][i]
			# Personne ne se tient tout à fait pareil : un peu plus grand, un peu tourné.
			var k := fposmod(ou.x * 3.7 + ou.z * 5.3, 1.0)
			mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, (k - 0.5) * 0.5).scaled(Vector3.ONE * (0.95 + 0.10 * k)), ou))
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = _public
		mi.layers = interieurs.COUCHE
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)


func _vrais(places: Array) -> void:
	var alea := RandomNumberGenerator.new()
	alea.seed = 1456
	for v in places:
		var nom := String(v[2])
		if not Perso.existe(nom):
			continue
		var m := Perso.creer(nom)
		Perso.varier(m, nom, alea)
		add_child(m)
		m.position = Vector3(float(v[0]) + 0.02, -0.045, float(v[1]))
		m.rotation.y = -PI / 2.0
		Perso.tenir(m, "assis")
		vrais.append(m)


## L'heure de la salle et celle du spectacle (voir regler_heure dans interieurs.gd).
func eclairer(jour: Vector3, lampes: Vector3) -> void:
	_public.set_shader_parameter("force_jour", jour)
	_public.set_shader_parameter("force_lampes", lampes)


## Toute la salle réagit : « rire », « bravo », « choc » ou « larmes ».
func reagir(quoi: String) -> void:
	_tour += 1
	var tour := _tour
	var reglage: String = {"rire": "rire", "bravo": "bravo", "choc": "sursaut"}.get(quoi, "")
	if _elan:
		_elan.kill()
	for r in ["rire", "bravo", "sursaut"]:
		if r != reglage:
			_public.set_shader_parameter(r, 0.0)
	if reglage != "":
		_elan = create_tween()
		_elan.tween_method(func(x: float) -> void: _public.set_shader_parameter(reglage, x), 0.0, 1.0, 0.12 if quoi == "choc" else 0.5)
		_elan.tween_interval(0.7 if quoi == "choc" else 3.4)
		_elan.tween_method(func(x: float) -> void: _public.set_shader_parameter(reglage, x), 1.0, 0.0, 0.7)
	var humeur: String = {"rire": "joie", "bravo": "joie", "choc": "surprise", "larmes": "tristesse"}.get(quoi, "neutre")
	for i in vrais.size():
		get_tree().create_timer(VAGUE * (i % 3) + 0.06 * i).timeout.connect(func() -> void:
			if tour != _tour or not is_instance_valid(vrais[i]):
				return
			Perso.emotion(vrais[i], humeur, 4.0)
			if quoi == "choc" or quoi == "larmes":
				Effets.signe(vrais[i], "exclamation" if quoi == "choc" else "goutte")
			if quoi == "bravo":
				Perso.tenir(vrais[i], "assis_applaudir"))
	if quoi == "bravo":
		get_tree().create_timer(4.6).timeout.connect(func() -> void:
			if tour == _tour:
				for m in vrais:
					Perso.tenir(m, "assis"))
