extends "res://scripts/jeu_des_fonds.gd"
## Le bassicot : une caisse, une corde, quarante et un mètres. On y remontait la pierre ; elle remonte aussi les rois. Appuyer
## fait tourner le treuil plus vite. C'est tout, et c'est déjà beaucoup.

const Mineurs := preload("res://scripts/mineurs.gd")
const PIEDS := Vector3(0, 0.08, 0.02)
const LENT := 3.3
const VITE := 6.4

## Vers le lac ; sinon, vers la corniche.
var descend := true
var parole := ""
var _bas := 0.0
var _v := 0.0
var _elan := 0.0
var _caisse: Node3D
var _plan := -1
var _bruit: AudioStreamPlayer3D
var _balance := 0.0
var _fin := -1.0
var _course := -Mineurs.PLAGE


func batir() -> void:
	oeil.far = 240.0
	_caisse = dessous.fonds.cour.choses["bassicot"]
	_bas = 0.0 if descend else _course
	_bruit = Sons.attacher("bassicot", _caisse, 8.0)


func commencer() -> void:
	consigne("E ou clic : tourner le treuil plus vite", "Touchez l'écran pour tourner le treuil plus vite")
	emmener_le_roi()
	dessous.lanterne.confier(_caisse, Vector3(0.45, 1.55, -0.45))
	_placer()
	_filmer(1.0)
	if _bruit:
		_bruit.play()


func appuye() -> void:
	_elan = minf(_elan + 0.34, 1.0)
	_balance += 0.012 * (1.0 if randf() < 0.5 else -1.0)


func jouer(delta: float) -> void:
	_elan = maxf(_elan - delta * 0.55, 0.0)
	var reste := _course - _bas if descend else _bas
	var voulu := lerpf(LENT, VITE, _elan) * smoothstep(0.0, 1.2, temps)
	if reste < 3.0:
		voulu = minf(voulu, 0.25 + reste * 1.25)
	_v = move_toward(_v, voulu if _fin < 0.0 else 0.0, delta * 6.0)
	_bas = clampf(_bas + _v * delta * (1.0 if descend else -1.0), 0.0, _course)
	if _fin < 0.0 and reste < 0.03:
		_fin = 0.0
		Sons.jouer("logis_choc", -10.0, 0.65)
	elif _fin >= 0.0:
		_fin += delta
		if _fin > 0.7:
			finir(0)
	if parole != "" and temps > 2.2:
		_crier(parole)
		parole = ""
	if temps > 4.5 and _consigne.text != "":
		consigne("", "")
	_balance *= 1.0 - minf(delta * 0.5, 1.0)
	_placer()
	_filmer(1.0 - exp(-5.0 * delta))
	if _bruit:
		_bruit.pitch_scale = 0.75 + 0.07 * _v
		_bruit.volume_db = lerpf(-22.0, -4.0, clampf(_v / 5.0, 0.0, 1.0))


func _placer() -> void:
	# Au bout de sa corde, elle tourne un peu sur elle-même.
	var libre := smoothstep(0.0, 6.0, _bas) * smoothstep(0.0, 4.0, _course - _bas)
	var t: Transform3D = dessous.fonds.cour.place_du_bassicot(_bas)
	t.basis = t.basis * Basis(Vector3.UP, 0.22 * libre * sin(temps * 0.55)) * Basis(Vector3.RIGHT, libre * (0.022 * sin(temps * 1.1) + _balance)) * Basis(Vector3.BACK, 0.018 * libre * sin(temps * 0.83))
	_caisse.global_transform = t
	dessous.fonds.cour.tendre_la_corde()
	poser_le_roi(t * Transform3D(Basis(Vector3.UP, 0.35), PIEDS))
	Perso.tenir(corps(), "repos", 0.2)
	if prises:
		# Une main sur chaque corde de devant : un roi se tient droit, mais il se tient.
		for m in [-1.0, 1.0]:
			var ou := corps().global_transform.affine_inverse() * (t * Vector3(0.47 * m, 1.40, -0.47))
			prises.tenir("Left" if m < 0.0 else "Right", ou, Vector3(-0.15 * m, 0.75, -0.6), Vector3(-0.35 * m, -0.4, -0.85), Vector3(0.8 * m, -0.6, 0.2))
	dessous.lanterne.eclairer_d_ici()


## D'en haut, on la voit partir ; à côté d'elle, on voit le trou ; d'en bas, on la voit arriver.
func _filmer(vite: float) -> void:
	var r: Transform3D = dessous.repere_de("chambre")
	var p: Vector3 = _caisse.global_position + Vector3(0, 1.15, 0)
	var k := 0 if _bas < 7.0 else (1 if _bas < _course - 6.5 else 2)
	var neuf := k != _plan
	_plan = k
	var ici: Vector3
	match k:
		0:
			ici = r * Vector3(12.2, 2.5, 11.4)
			oeil.fov = 58.0
		1:
			var a := 0.75 + 0.028 * (_bas - 7.0)
			ici = p + r.basis * Vector3(3.3 * cos(a), 0.55, 3.3 * sin(a) - 1.2)
			oeil.fov = 62.0
		2:
			ici = r * Vector3(17.9, Mineurs.PLAGE + 0.9, 12.6)
			oeil.fov = 60.0
	oeil.global_position = ici if neuf or k != 1 else oeil.global_position.lerp(ici, vite)
	oeil.look_at(p)
