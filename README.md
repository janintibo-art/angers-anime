# Angers Anime

Le centre-ville d'Angers (49000) en 3D, style anime japonais, sous Godot 4.8.
Étape 1 : la ville seule, avec un personnage de test. Le jeu viendra ensuite.

## Ce qu'il y a dans la ville

- Le plan réel vient d'OpenStreetMap (données récupérées via Overture Maps, licence ODbL) :
  7 500 bâtiments, rues, places, la Maine, ponts, parcs, 2 400 arbres, murs et haies.
- Zone : environ 1,6 km sur 1,2 km autour du château et de la cathédrale,
  avec la Doutre de l'autre côté de la Maine.
- Château d'Angers avec ses tours rayées schiste et tuffeau, cathédrale Saint-Maurice
  avec ses deux flèches, place du Ralliement, Grand Théâtre, tour Saint-Aubin.
- Street View sert seulement de référence visuelle : aucune image n'est copiée.
- Le terrain est plat pour l'instant (le relief viendra plus tard, avec l'IGN).

## Le style anime

- `shaders/toon.gdshader` : ombrage en aplats (lumière franche, ombre bleutée).
- `shaders/contour.gdshader` : contours noirs autour des bâtiments, des arbres et du personnage.
- `shaders/eau.gdshader` : la Maine avec des reflets dessinés.
- `shaders/ciel.gdshader` : ciel bleu avec nuages façon dessin animé.

## Les collisions

- Chaque bâtiment, mur, haie, grille et tronc d'arbre est solide.
- L'eau est bloquée par un mur invisible, sauf sur les ponts.
- Un mur invisible de 60 m fait le tour de la carte.
- `tests/test_auto.tscn` fait courir le personnage 80 fois contre les murs
  (8 directions autour de 10 lieux) et vérifie qu'il ne traverse rien.
  GitHub Actions lance ce test avant chaque export : si un mur est traversé,
  la compilation échoue.

## Les commandes

PC : ZQSD (ou flèches) marcher, Maj courir, Espace sauter, souris regarder,
F caméra libre (vol à travers tout, pour visiter), 1 à 9 aller à un lieu,
Échap libérer la souris. En caméra libre : Espace monter, C descendre.

Manette : stick gauche marcher, stick droit regarder, A sauter, Y caméra libre,
RB lieu suivant.

Android : pouce gauche = joystick, glisser à droite = regarder,
boutons Sauter / Caméra libre / Lieu suivant.

VR (Quest 3 et PCVR) : stick gauche avancer (clic du stick = courir),
stick droit tourner par crans de 30°, B ou Y = lieu suivant.
Si on marche physiquement dans un mur, le monde est repoussé : la tête ne passe pas.

## Les 4 versions

| Version | Fichier | Préréglage d'export |
|---|---|---|
| PC | `AngersAnime.exe` | `PC` |
| PCVR | `AngersAnimeVR.exe` | `PCVR` (étiquette `vr`, OpenXR) |
| Android | `AngersAnime.apk` | `Android` |
| Quest 3 | `AngersAnimeQuest.apk` | `Quest 3` (étiquette `vr`, OpenXR + plugin Meta) |

L'étiquette `vr` active OpenXR (`xr/openxr/enabled.vr=true` dans `project.godot`).
Sans casque, la version PCVR démarre quand même en mode écran.

Les 4 fichiers sont compilés par GitHub Actions à chaque envoi sur `main`
(`.github/workflows/exports.yml` puis `outils/exporter.sh`). On les récupère
dans l'onglet Releases du dépôt, version « derniere-version ».

## Tester sur un PC Windows

1. Télécharger Godot 4.8 (version standard, pas .NET) sur godotengine.org.
2. Ouvrir Godot, « Importer », choisir le fichier `project.godot` de ce dossier.
3. Appuyer sur F5 pour lancer la ville.
4. Pour le test des collisions : ouvrir `tests/test_auto.tscn` et appuyer sur F6.
   Le résultat s'affiche dans la console en bas (« echecs = 0 »).
   Les captures d'écran sont enregistrées dans le dossier utilisateur de Godot
   (menu Projet > Ouvrir le dossier de données utilisateur > captures).

## Mettre à jour les données de la ville

```
pip install pyarrow shapely mapbox_earcut numpy
python3 outils/telecharger_overture.py brut
python3 outils/construire_ville.py brut donnees/angers_centre.json
```

## Organisation

```
project.godot          réglages (renderer Compatibility, Jolt, OpenXR)
export_presets.cfg     les 4 préréglages d'export
scenes/principal.tscn  scène de départ
scripts/principal.gd   ciel, soleil, choix VR ou écran, commandes
scripts/constructeur_ville.gd  fabrique la ville et ses collisions
scripts/joueur.gd      personnage de test + caméra libre (PC, Android)
scripts/joueur_vr.gd   joueur VR (Quest 3, PCVR)
scripts/commandes_tactiles.gd  joystick et boutons Android
shaders/               toon, contours, eau, ciel
donnees/angers_centre.json     la ville (générée depuis OpenStreetMap)
outils/                téléchargement et conversion des données, export
tests/                 test automatique des collisions et captures
```

Données © contributeurs OpenStreetMap, licence ODbL. Godot © Juan Linietsky,
Ariel Manzur et contributeurs, licence MIT.
