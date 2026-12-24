extends Node
## Où se trouve vraiment le téléphone : le GPS d'Android, lu une fois par seconde, sans module à part. La position ne sort pas
## d'ici : elle n'est ni gardée, ni écrite dans un journal, ni envoyée. Elle pose le roi dans la rue, puis elle est oubliée.
##
## Android prévient ses écouteurs depuis un autre fil que le jeu. Le nôtre est donc muet : il tient seulement le GPS éveillé,
## et c'est le jeu qui va lire, sur son propre fil, la dernière position connue.

signal change              # l'état n'est plus le même
signal releve(position: Dictionary)      # une position toute neuve

enum { ETEINT, DEMANDE, REFUSE, COUPE, CHERCHE, LA }

## Les nombres de la carte (outils/carte) : la place Kennedy est à l'origine, x va vers l'est et z vers le sud.
const LONGITUDE := -0.5560
const LATITUDE := 47.4705
const PAR_LONGITUDE := 75245.6
const PAR_LATITUDE := 110950.0
const RYTHME := 1.0
## Du plus sûr au plus vague. Le deuxième n'existe que depuis Android 12, le dernier devine d'après les antennes.
const SOURCES := ["gps", "fused", "network"]
## Une position plus vieille que cela ne compte plus.
const PERIMEE := 12.0
## Au-delà, ce n'est pas une rue mais un quartier : le joueur n'a accordé que sa position approximative.
const VAGUE := 400.0
const PRECISE := "android.permission.ACCESS_FINE_LOCATION"
const VAGUEMENT := "android.permission.ACCESS_COARSE_LOCATION"

## Pour les essais : une fausse promenade, qui rend une position comme _relever().
static var faux := Callable()

var etat := ETEINT
## La dernière position : {"ou": Vector2(x, z), "precision": en mètres, "age": en secondes, "vitesse": en m/s ou -1, "source"}.
var position := {}
var _gestion: Variant          # le LocationManager
var _horloge: Variant
var _ecoutes := {}             # source -> son écouteur muet
var _dans := 0.0
var _ecran: Variant            # l'écran, pour savoir dans quel sens il est tourné
var _vue := -INF               # quand la dernière position a été prise


static func vers_le_jeu(latitude: float, longitude: float) -> Vector2:
	return Vector2((longitude - LONGITUDE) * PAR_LONGITUDE, (LATITUDE - latitude) * PAR_LATITUDE)


## Ce téléphone peut-il savoir où il est ? Ni un ordinateur, ni un casque.
static func possible() -> bool:
	return faux.is_valid() or OS.has_feature("telephone") and Engine.has_singleton("AndroidRuntime")


func _init() -> void:
	set_process(false)


func commencer() -> void:
	if etat != ETEINT and etat != REFUSE and etat != COUPE:
		return
	position = {}
	_vue = -INF
	_dans = 0.0
	set_process(true)
	if faux.is_valid():
		_passer(CHERCHE)
		return
	if not possible():
		return
	if not _permis(PRECISE):
		var arbre := get_tree()
		if not arbre.on_request_permissions_result.is_connected(_reponse):
			arbre.on_request_permissions_result.connect(_reponse, CONNECT_DEFERRED)      # Android répond depuis son propre fil
		_passer(DEMANDE)
		OS.request_permissions()
		return
	_ecouter()


func arreter() -> void:
	if etat == ETEINT:
		return
	_ne_plus_ecouter()
	position = {}
	set_process(false)
	_passer(ETEINT)


func _exit_tree() -> void:
	_ne_plus_ecouter()


static func _permis(lequel: String) -> bool:
	return lequel in OS.get_granted_permissions()


## Les deux autorisations sont demandées ensemble ; Android répond pour chacune. Sans la précise, le roi se tromperait de rue.
func _reponse(quoi: String, oui: bool) -> void:
	if quoi != PRECISE or not etat in [DEMANDE, REFUSE]:
		return
	if oui:
		_ecouter()
	else:
		_passer(REFUSE)


func _passer(nouvel_etat: int) -> void:
	if nouvel_etat != etat:
		etat = nouvel_etat
		change.emit()


# --- Android ------------------------------------------------------------------------------------------------

static func _activite() -> Variant:
	return Engine.get_singleton("AndroidRuntime").getActivity()


func _ecouter() -> void:
	_ne_plus_ecouter()
	var contexte: Variant = Engine.get_singleton("AndroidRuntime").getApplicationContext()
	_gestion = contexte.getSystemService("location") if contexte else null
	_horloge = JavaClassWrapper.wrap("android.os.SystemClock")
	if _gestion == null or _horloge == null:
		_passer(COUPE)
		return
	var fil: Variant = JavaClassWrapper.wrap("android.os.Looper").getMainLooper()
	# Godot range les classes de Java qu'il connaît dans un carnet que deux fils ne peuvent pas écrire ensemble. Celles dont on
	# aura besoin s'y inscrivent donc avant le premier appel d'Android.
	JavaClassWrapper.wrap("android.location.Location")
	haut_de_l_ecran()
	for source: String in SOURCES:
		if not _gestion.isProviderEnabled(source):
			continue
		var ecoute: Variant = JavaClassWrapper.create_proxy(self, PackedStringArray(["android.location.LocationListener"]))
		if ecoute:
			_gestion.requestLocationUpdates(source, int(RYTHME * 1000.0), 0.0, ecoute, fil)
			_ecoutes[source] = ecoute
	_passer(COUPE if _ecoutes.is_empty() else CHERCHE)


func _ne_plus_ecouter() -> void:
	for source: String in _ecoutes:
		_gestion.removeUpdates(_ecoutes[source])
	_ecoutes.clear()


## La meilleure des positions connues : la plus précise, en comptant qu'un marcheur fait trois mètres pendant qu'une autre vieillit.
func _relever() -> Dictionary:
	if faux.is_valid():
		return faux.call()
	var mieux := {}
	var note := INF
	for source: String in _ecoutes:
		var l: Variant = _gestion.getLastKnownLocation(source)
		if l == null:
			continue
		var age := float(_horloge.elapsedRealtimeNanos() - l.getElapsedRealtimeNanos()) / 1.0e9
		var precision := float(l.getAccuracy()) if l.hasAccuracy() else 50.0
		if age < PERIMEE and precision + 3.0 * age < note:
			note = precision + 3.0 * age
			mieux = {"ou": vers_le_jeu(l.getLatitude(), l.getLongitude()), "precision": precision, "age": age,
				"vitesse": float(l.getSpeed()) if l.hasSpeed() else -1.0, "source": source}
	return mieux


func _process(delta: float) -> void:
	_dans -= delta
	if _dans > 0.0 or etat == ETEINT:
		return
	_dans = RYTHME
	if etat in [DEMANDE, REFUSE, COUPE]:
		# On vient peut-être de dire oui, ou de rallumer la localisation.
		if not faux.is_valid() and _permis(PRECISE):
			_ecouter()
		return
	position = _relever()
	if not faux.is_valid() and position.is_empty() and not SOURCES.any(func(s: String) -> bool: return _gestion.isProviderEnabled(s)):
		_ne_plus_ecouter()
		_passer(COUPE)
		return
	_passer(CHERCHE if position.is_empty() or float(position["precision"]) > VAGUE else LA)
	# Sans nouvelles du ciel, Android rend toujours la même : elle ne compte qu'une fois.
	var prise := Time.get_ticks_msec() / 1000.0 - float(position.get("age", 0.0))
	if etat == LA and (faux.is_valid() or prise > _vue + 0.3):
		_vue = prise
		releve.emit(position)


## L'écran s'éteint, ou une autre application prend la place : le GPS se repose aussi.
func s_endormir() -> void:
	if etat != ETEINT and not faux.is_valid():
		_ne_plus_ecouter()


## Au retour, des réglages du téléphone peut-être.
func reprendre() -> void:
	if etat != ETEINT and not faux.is_valid() and possible() and _permis(PRECISE):
		_ecouter()


## Ouvre la bonne page des réglages d'Android : l'autorisation du jeu, ou l'interrupteur de la localisation.
func ouvrir_les_reglages() -> void:
	if faux.is_valid() or not possible():
		return
	var intention: Variant = JavaClassWrapper.wrap("android.content.Intent")
	var i: Variant
	if etat == REFUSE:
		i = intention.Intent("android.settings.APPLICATION_DETAILS_SETTINGS")
		i.setData(JavaClassWrapper.wrap("android.net.Uri").parse("package:" + String(_activite().getPackageName())))
	else:
		i = intention.Intent("android.settings.LOCATION_SOURCE_SETTINGS")
	_activite().startActivity(i)


## Le bord du téléphone qui est en haut, le jeu étant toujours en paysage : le droit ou le gauche.
func haut_de_l_ecran() -> Vector3:
	if faux.is_valid() or not possible():
		return Vector3.RIGHT
	if _ecran == null:
		_ecran = _activite().getSystemService("display").getDisplay(0)
	return Vector3.LEFT if _ecran and int(_ecran.getRotation()) == 3 else Vector3.RIGHT


## Pour comprendre une panne sur un vrai téléphone, sans rien dire de l'endroit.
func diagnostic() -> String:
	if faux.is_valid():
		return "Fausse promenade"
	if not possible():
		return "Pas de GPS sur cet appareil"
	var l := PackedStringArray(["autorisation " + ("précise" if _permis(PRECISE) else ("approximative" if _permis(VAGUEMENT) else "refusée"))])
	l.append("sources " + (", ".join(PackedStringArray(_ecoutes.keys())) if not _ecoutes.is_empty() else "aucune"))
	if not position.is_empty():
		l.append("%s, à %d m près, il y a %d s" % [position["source"], roundi(position["precision"]), roundi(position["age"])])
	return "GPS : " + " ; ".join(l)
