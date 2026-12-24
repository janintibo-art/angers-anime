extends RefCounted
## Compte les pas d'après les secousses du téléphone, sans aucune autorisation. Un pas est une bosse : la force ressentie
## monte au-dessus de sa moyenne, puis redescend. Une secousse isolée (le téléphone qu'on pose) n'en est pas un : les premiers
## pas ne comptent que s'ils se suivent.

## Une foulée d'adulte qui se promène.
const FOULEE := 0.72
const AU_PLUS_VITE := 0.27        # secondes entre deux pas
const AU_PLUS_LENT := 1.4
const D_AFFILEE := 4

var total := 0
## Secondes depuis le dernier pas.
var repos := INF
## Pas de capteur dans ce téléphone, ou pas encore de nouvelles.
var sourd := true
var _moyenne := 9.81
var _lisse := 9.81
var _bosse := 1.4                 # la hauteur habituelle d'un pas, selon qu'on tient le téléphone ou qu'il est en poche
var _haut := false
var _sommet := 0.0
var _suite := 0
var _depuis := 10.0


## À chaque image. Rend le nombre de pas qui viennent d'être faits.
func ecouter(force: Vector3, delta: float) -> int:
	_depuis += delta
	repos += delta
	if _depuis > AU_PLUS_LENT:
		_suite = 0
	if force == Vector3.ZERO:
		return 0
	sourd = false
	var f := force.length()
	_moyenne = lerpf(_moyenne, f, 1.0 - exp(-delta / 1.2))
	_lisse = lerpf(_lisse, f, 1.0 - exp(-delta / 0.05))
	var ecart := _lisse - _moyenne
	if _haut:
		_sommet = maxf(_sommet, ecart)
		if ecart < 0.15:
			_haut = false
			_bosse = clampf(lerpf(_bosse, _sommet, 0.25), 0.7, 5.0)
		return 0
	if ecart < maxf(_bosse * 0.45, 0.55) or _depuis < AU_PLUS_VITE:
		return 0
	_haut = true
	_sommet = ecart
	_depuis = 0.0
	_suite += 1
	if _suite < D_AFFILEE:
		return 0
	repos = 0.0
	var pas := D_AFFILEE if _suite == D_AFFILEE else 1
	total += pas
	return pas


func marche() -> bool:
	return repos < 1.8
