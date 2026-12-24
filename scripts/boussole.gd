extends RefCounted
## Où le joueur est tourné, d'après le capteur d'orientation du téléphone. Godot en donne un quaternion : à plat, écran vers
## le ciel et haut du téléphone vers le nord, il est neutre ; il ne tient pas compte du sens de l'écran.

## Sans capteur, l'orientation reste neutre pour toujours.
static func existe() -> bool:
	return Input.get_device_orientation() != Quaternion.IDENTITY


## Le lacet du jeu (0 : vers le nord, un quart de tour à gauche : +PI/2). `haut` : le bord du téléphone qui est en haut de
## l'image. On additionne ce bord et le dos du téléphone : l'un donne la direction quand il est à plat, l'autre quand il est droit.
static func lacet(haut: Vector3, q := Input.get_device_orientation()) -> float:
	var vers := q * haut + q * Vector3.FORWARD
	return atan2(-vers.x, vers.y)
