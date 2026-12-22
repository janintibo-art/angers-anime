extends RefCounted
## Niveaux de qualité graphique selon la version :
## Quest 3 = BASSE, Android = MOYENNE, PCVR = HAUTE, PC = ULTRA.
## Sur PC, F2 change le niveau (il est retenu pour la prochaine fois).
## Pour tester : lancer avec `-- --qualite=basse` (basse, moyenne, haute, ultra).

enum { BASSE, MOYENNE, HAUTE, ULTRA }

const NOMS := ["Basse", "Moyenne", "Haute", "Ultra"]
const FICHIER := "user://qualite.cfg"

static var niveau := -1


static func actuel() -> int:
	if niveau >= 0:
		return niveau
	niveau = defaut()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--qualite="):
			var nom := a.trim_prefix("--qualite=").to_lower()
			for i in NOMS.size():
				if NOMS[i].to_lower() == nom:
					niveau = i
			return niveau
	var cfg := ConfigFile.new()
	if not OS.has_feature("android") and cfg.load(FICHIER) == OK:
		niveau = clampi(int(cfg.get_value("graphisme", "niveau", niveau)), BASSE, ULTRA)
	return niveau


static func defaut() -> int:
	if OS.has_feature("android"):
		return BASSE if OS.has_feature("vr") else MOYENNE
	return HAUTE if OS.has_feature("vr") else ULTRA


static func changer() -> void:
	niveau = (actuel() + 1) % NOMS.size()
	var cfg := ConfigFile.new()
	cfg.set_value("graphisme", "niveau", niveau)
	cfg.save(FICHIER)


## Réglages de chaque niveau.
static func reglages() -> Dictionary:
	match actuel():
		BASSE:
			return {
				"ombres": false, "taille_ombres": 1024, "msaa": Viewport.MSAA_4X,
				"distance_details": 70.0, "distance_objets": 110.0, "distance_vie": 90.0,
				"vegetation": 0.25, "cheminees": false, "passants": 18, "voitures": 6,
				"distance_quartiers": 260.0, "distance_horizon": 1300.0,
				"trams": 2, "bus": 1, "oiseaux": 1, "ssao": false, "lueur": false, "brume_volumetrique": false,
				"volets": false, "balcons": false, "arbres_detailles": false, "matiere": 0.0,
				"herbe": 11.0, "herbe_maille": 1.25,
			}
		MOYENNE:
			return {
				"ombres": true, "taille_ombres": 2048, "msaa": Viewport.MSAA_2X,
				"distance_details": 140.0, "distance_objets": 200.0, "distance_vie": 160.0,
				"vegetation": 0.5, "cheminees": true, "passants": 40, "voitures": 12,
				"distance_quartiers": 400.0, "distance_horizon": 2000.0,
				"trams": 2, "bus": 1, "oiseaux": 2, "ssao": false, "lueur": false, "brume_volumetrique": false,
				"volets": true, "balcons": false, "arbres_detailles": false, "profondeur": 45.0,
				"herbe": 20.0, "herbe_maille": 0.95,
			}
		HAUTE:
			return {
				"ombres": true, "taille_ombres": 4096, "msaa": Viewport.MSAA_4X,
				"distance_details": 260.0, "distance_objets": 320.0, "distance_vie": 260.0,
				"vegetation": 1.0, "cheminees": true, "passants": 90, "voitures": 22,
				"distance_quartiers": 560.0, "distance_horizon": 2400.0,
				"trams": 3, "bus": 2, "oiseaux": 3, "ssao": false, "lueur": true, "brume_volumetrique": false,
				"volets": true, "balcons": true, "smaa": true, "roi_hd": true, "eau": 2, "profondeur": 90.0,
				"lampes": 5, "herbe": 28.0, "herbe_maille": 0.8,
			}
		_:
			return {
				"ombres": true, "taille_ombres": 8192, "msaa": Viewport.MSAA_4X,
				"distance_details": 450.0, "distance_objets": 600.0, "distance_vie": 450.0,
				"vegetation": 1.0, "cheminees": true, "passants": 160, "voitures": 36,
				"distance_quartiers": 800.0, "distance_horizon": 2500.0,
				"trams": 3, "bus": 2, "oiseaux": 4, "ssao": true, "lueur": true, "brume_volumetrique": true,
				"volets": true, "balcons": true, "smaa": true, "roi_hd": true, "eau": 2, "profondeur": 140.0, "ssil": true, "flou_lointain": true,
				"lampes": 10, "herbe": 38.0, "herbe_maille": 0.7,
			}
