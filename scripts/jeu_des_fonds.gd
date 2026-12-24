extends "res://scripts/petit_jeu.gd"
## Ce que les petits jeux des ardoisières ont en commun (draisine, jeu_ardoise, jeu_fil, barque, bassicot) : le roi va où le jeu
## le mène, ses deux mains lui sont prêtées, et l'on parle en route.

const Objets := preload("res://scripts/objets_dessous.gd")
const Repliques := preload("res://scripts/repliques.gd")
const Morceaux := preload("res://scripts/morceaux.gd")
const Prises := preload("res://scripts/prises.gd")

var dessous: Node3D
var prises: Prises
## Sa musique : un morceau, « » pour le silence, ou « ? » pour laisser celle de l'endroit (sons.gd).
var air := "?"
var _decor: Array[Node3D] = []       # ce que le jeu a posé dans le monde, et qu'il remporte


func joueur() -> CharacterBody3D:
	return logis.joueur


func corps() -> Node3D:
	return joueur().get("corps_visuel")


## Il ne marche plus : c'est le jeu qui le pose, image après image.
func emmener_le_roi(geste := "repos") -> void:
	joueur().call("asseoir", joueur().global_position, corps().rotation.y, joueur().global_position, geste, 0.0)
	prises = Prises.new()
	add_child(prises)
	prises.prendre(corps())


## Ses pieds là, et il regarde vers -z.
func poser_le_roi(t: Transform3D) -> void:
	joueur().global_position = t.origin
	corps().global_transform = t


## Un objet du dessous, posé dans le monde pour la durée du jeu.
func poser(objet: String, parent: Node3D = null) -> Node3D:
	var n := Objets.objet(objet)
	if parent:
		parent.add_child(n)
	else:
		piece.add_child(n)
		_decor.append(n)
	return n


## Une phrase de donnees/dessous.json, une seule fois dans la vie de ce règne.
func souffler(cle: String) -> void:
	_crier(Repliques.tirer("fonds/" + cle, dessous.textes()["effets"][cle], true))


## Le voile est tombé : on range tout, et le roi retrouve ses jambes et ses mains.
func ranger() -> void:
	for n in _decor:
		if is_instance_valid(n):
			n.queue_free()
	_decor.clear()
	if prises:
		prises.queue_free()
		prises = null
	corps().transform = Transform3D()
	joueur().call("se_lever", false)
	dessous.lanterne.reprendre()
