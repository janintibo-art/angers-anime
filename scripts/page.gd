extends Control
## Une page du menu du roi (menu_roi.gd). Chacune redéfinit ce qu'il lui faut.

const Apparence := preload("res://scripts/apparence.gd")
const Papeterie := preload("res://scripts/papeterie.gd")
const Tactile := preload("res://scripts/commandes_tactiles.gd")
const Sons := preload("res://scripts/sons.gd")

var menu: CanvasLayer
var principal: Node3D
var histoire: Node3D


## Une seule fois, quand la page se montre pour la première fois.
func batir() -> void:
	pass


## À chaque fois qu'on l'ouvre.
func entrer() -> void:
	rafraichir()


func quitter() -> void:
	pass


## Le livre se referme : ce qui pèse lourd en mémoire se range.
func ranger() -> void:
	pass


## Le jeu a changé quelque chose : tout se réécrit.
func rafraichir() -> void:
	pass


## Retour, ou Échap : vrai si la page a refermé quelque chose à elle, faux pour refermer le livre.
func reculer() -> bool:
	return false


## À la manette, il faut bien commencer quelque part : au premier bouton, ou au plus près de celui qui vient de disparaître.
func viser_un_bouton(pres_de := Vector2.INF) -> void:
	var l := find_children("*", "BaseButton", true, false).filter(func(b: BaseButton) -> bool:
		return b.is_visible_in_tree() and b.focus_mode == Control.FOCUS_ALL and not b.disabled)
	if l.is_empty():
		return
	if pres_de != Vector2.INF:
		l.sort_custom(func(a: Control, b: Control) -> bool:
			return a.get_global_rect().get_center().distance_squared_to(pres_de) < b.get_global_rect().get_center().distance_squared_to(pres_de))
	(l[0] as Control).grab_focus()


## Un écran d'ordinateur (16:9) est moins large qu'un téléphone tenu couché : les colonnes s'y serrent.
func etroit() -> bool:
	return est_etroit(get_viewport().get_visible_rect().size)


static func est_etroit(vue: Vector2) -> bool:
	return vue.x < 1420.0


## Le titre d'une page : son dessin, son nom, et une ligne dessous.
func en_tete(dessin: String, nom: String, dessous: String) -> HBoxContainer:
	var h := Papeterie.rangee(12)
	h.add_child(Apparence.vignette_objet(dessin, 50))
	var c := Papeterie.large(Papeterie.colonne(-5)) as VBoxContainer
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(c)
	c.add_child(Papeterie.titre(nom, 32, Apparence.BORDEAUX, false))
	var l := Papeterie.court(Papeterie.texte(dessous, 19, Papeterie.SEPIA, false))
	l.name = "Dessous"
	c.add_child(l)
	return h
