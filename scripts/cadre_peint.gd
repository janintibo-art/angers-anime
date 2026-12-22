extends StyleBox
## Un cadre peint à la main (interface/*.png, dessinés par outils/interface/fabriquer_interface.py) autour
## d'un panneau ou d'un bouton. L'image est au double de sa taille à l'écran : elle reste nette sur un
## téléphone comme sur un grand écran, ce que StyleBoxTexture ne sait pas faire.

@export var image: Texture2D
## Épaisseur du bord, à l'écran : ce qui ne se déforme pas. Zéro : toute l'image s'étire (un dégradé).
@export var bord := 48.0
## De combien l'image sort du rectangle, pour l'ombre et les bords déchirés.
@export var deborde := 0.0
## Le milieu se répète (papier) au lieu de s'étirer (dégradé).
@export var repete := false
@export var teinte := Color.WHITE

const DENSITE := 2.0


func _draw(dessin: RID, r: Rect2) -> void:
	if image == null:
		return
	r = r.grow(deborde)
	var marge := Vector2.ONE * minf(bord, minf(r.size.x, r.size.y) * 0.5) * DENSITE
	var pose := RenderingServer.NINE_PATCH_TILE_FIT if repete else RenderingServer.NINE_PATCH_STRETCH
	RenderingServer.canvas_item_add_set_transform(dessin, Transform2D(0.0, Vector2.ONE / DENSITE, 0.0, r.position))
	RenderingServer.canvas_item_add_nine_patch(dessin, Rect2(Vector2.ZERO, r.size * DENSITE), Rect2(Vector2.ZERO, image.get_size()),
		image.get_rid(), marge, marge, pose, pose, true, teinte)
	RenderingServer.canvas_item_add_set_transform(dessin, Transform2D())


func _get_draw_rect(r: Rect2) -> Rect2:
	return r.grow(deborde)
