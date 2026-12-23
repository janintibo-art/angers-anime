extends RefCounted
## Filmer quelqu'un de tout petit, ou un roi vu par quelqu'un de tout petit. On essaie des places autour du visage et l'on
## garde la première d'où on le voit sans mur au milieu. La boîte de dialogue couvre le bas de l'image : le visage va en haut.

## De côté, en radians, à partir de là où il regarde : de la meilleure place à la moins bonne.
const COTES := [0.45, -0.45, 0.75, -0.75, 0.18, -0.18, 1.1, -1.1]
## À quelle hauteur de l'image va le visage : 0 au milieu, 1 tout en haut.
const PLACE := 0.40


## `visage` : le milieu de la figure. `face` : vers où elle regarde. `recul`, `haut` : la caméra, à partir de là. `cote` : le
## côté que l'on préfère, 1 (sa gauche) ou -1. `genes` : ce qui ne doit pas passer devant, [d'ici, à là, largeur].
static func filmer(camera: Camera3D, visage: Vector3, face: Vector3, recul: float, haut: float, champ: float, cote := 1.0, genes := []) -> void:
	var espace := camera.get_world_3d().direct_space_state
	var f := Vector3(face.x, 0.0, face.z).normalized()
	var ou := visage + f * recul * 0.5 + Vector3(0, haut * 0.5, 0)
	var trouve := false
	for part: float in [1.0, 0.78, 0.58]:
		for a: float in COTES:
			var p := visage + f.rotated(Vector3.UP, a * cote) * recul * part + Vector3(0, haut * part, 0)
			var au_dela := p + (p - visage).normalized() * 0.18
			if _degage(p, visage, genes) and espace.intersect_ray(PhysicsRayQueryParameters3D.create(visage + (p - visage) * 0.08, au_dela, 1)).is_empty():
				ou = p
				trouve = true
				break
		if trouve:
			break
	camera.fov = champ
	camera.look_at_from_position(ou, visage)
	camera.rotate_object_local(Vector3.RIGHT, -deg_to_rad(champ * 0.5) * PLACE)
	camera.current = true


static func _degage(p: Vector3, visage: Vector3, genes: Array) -> bool:
	for g: Array in genes:
		var q := Geometry3D.get_closest_points_between_segments(p, visage, g[0], g[1])
		if q[0].distance_to(q[1]) < float(g[2]) or Geometry3D.get_closest_point_to_segment(p, g[0], g[1]).distance_to(p) < float(g[2]) + 0.22:
			return false
	return true
