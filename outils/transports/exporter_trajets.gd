extends SceneTree
## Écrit dans un fichier les trajets du bus et des taxis tels que le jeu les calcule, pour que
## degager_trajets.py retire ce qui les gêne.
##
## Utilisation : godot --headless --path . --script outils/transports/exporter_trajets.gd -- trajets.json

const Reseau := preload("res://scripts/reseau.gd")


func _initialize() -> void:
	var sortie := OS.get_cmdline_user_args()[0]
	var res := {"bus": [], "courses": []}
	var bus := Reseau.boucle_du_bus()
	for p in bus.points:
		res["bus"].append([snappedf(p.x, 0.01), snappedf(p.z, 0.01)])
	var temps := 0.0
	for v in bus.allure:
		temps += 1.0 / v
	print("bus : %.0f m, %.0f s sans les arrêts" % [bus.longueur, temps])
	for a in Reseau.arrets_du_bus(bus):
		print("  %5.0f m  %s, à %.1f m du trottoir" % [a["d"], a["nom"], a["ecart"]])
	var stations: Array = Reseau.donnees()["taxis"]
	var longueur := 0.0
	for x in stations:
		for y in stations:
			if x[0] == y[0]:
				continue
			var t := Reseau.course([x[2], x[3]], [y[2], y[3]])
			longueur += t.longueur
			var points := []
			for p in t.points:
				points.append([snappedf(p.x, 0.01), snappedf(p.z, 0.01)])
			res["courses"].append([x[0], y[0], points])
	print("taxis : %d trajets, %.0f m en moyenne" % [res["courses"].size(), longueur / res["courses"].size()])
	var f := FileAccess.open(sortie, FileAccess.WRITE)
	f.store_string(JSON.stringify(res))
	f.close()
	quit()
