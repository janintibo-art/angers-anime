# Angers Anime

Angers (49000) en 3D, style anime japonais, sous Godot 4.8, du centre à Mûrs-Érigné, avec son relief.
Le jeu : « René, ça déraille ! », le roi René lâché dans la ville d'aujourd'hui.

## Ce qu'il y a dans la ville

- Les rues, les places et la Maine viennent d'OpenStreetMap (données récupérées via Overture Maps, licence ODbL).
- Les bâtiments, leurs hauteurs et la forme de leurs toits, les arbres, les murs et les haies des jardins, les champs
  et les bois viennent de l'IGN : plan BD TOPO, relevé laser LiDAR HD et photo aérienne (`outils/ign/`).
- Zone : environ 1,6 km sur 1,5 km autour du château et de la cathédrale, avec la Doutre de l'autre
  côté de la Maine et le quartier de la gare ; puis, au sud, La Roseraie, la Madeleine, Les Ponts-de-Cé
  et Mûrs-Érigné, dont les quartiers se bâtissent autour du roi.
- Château d'Angers avec ses tours rayées schiste et tuffeau, cathédrale Saint-Maurice
  avec ses deux flèches, place du Ralliement, Grand Théâtre, tour Saint-Aubin.
- Street View sert seulement de référence visuelle : aucune image n'est copiée.
- Le relief est le vrai, relevé au laser par l'IGN (RGE ALTI, via Mapterhorn) : le château à 31 m
  au-dessus de la Maine, la cathédrale à 28 m, la Roche de Mûrs à 39 m. Les rues, les maisons, les murets,
  les quais, les ponts et les véhicules suivent la pente.
- Au-delà de la carte, la ville, la Maine et la Loire continuent en silhouette jusqu'à l'horizon ; clochers, châteaux
  d'eau, antennes et pylônes se voient de loin (`scripts/grands_reperes.gd`).

## Le style anime

- `shaders/toon.gdshaderinc` : tout le dessin de la ville, en aplats (lumière franche, ombre bleutée). Quatre petits
  shaders s'en servent, chacun avec ses morceaux : `toon` (murs), `toon_sol`, `toon_arbre`, `toon_objet`.
- `shaders/contour.gdshader` : le trait d'encre autour des bâtiments et des personnages, plus fin au loin.
- `shaders/eau.gdshaderinc` : la Maine, ses rives, ses rides, le reflet des quais (et un vrai miroir sur PC).
- `shaders/ciel.gdshader` : un panorama de cumulus peint par `outils/ciel/peindre_nuages.py`.
- `shaders/toon_perso.gdshader` : les personnages, ombre au trait net, visage dessiné (yeux, paupières, sourcils,
  bouche qui suit la voix, larmes, veine de colère) d'après `donnees/visages.json`. Le roi René est le seul
  personnage réaliste, exprès.
- `shaders/salle.gdshader` : les quatorze salles, modelées sous Blender (`outils/blender/`), avec leur lumière cuite
  dans une image ; le jour baisse aux fenêtres, les lampes prennent le relais.
- Pluie, flaques et reflets, cases de manga, signes au-dessus des têtes, fils d'or, et un tram qui n'est sur aucun
  plan, la nuit.

## Les niveaux de qualité

| Version | Niveau | Ce qui change |
|---|---|---|
| Quest 3 | Basse | rendu Compatibility, pas d'ombres, détails proches (70 m), 18 passants |
| Android | Moyenne | ombres simples, détails à 140 m, 40 passants |
| PCVR | Haute | rendu Forward+, ombres 4K, lueur, détails à 260 m, 90 passants |
| PC | Ultra | ombres 8K en 4 zones, occlusion ambiante, brume volumétrique, détails à 450 m, 160 passants, 36 voitures |

Le niveau n'est qu'un départ : le menu « Réglages » (Échap sur PC, Menu puis Réglages sur le téléphone) change une à
une dix options : finesse, lissage, ombres, effets de lumière, traits d'encre, façades, distance de vue, passants,
verdure, eau. On y trouve aussi l'heure et le temps, le confort (sans vertiges ni éclats, sans cases de manga, sans
repères), la caméra et la liste des touches. Sur PC, F2 passe au niveau suivant (retenu pour la prochaine fois).
Pour tester un niveau : `godot -- --qualite=basse` (basse, moyenne, haute, ultra), et `--option=foule:0` pour une option.

## Les détails de la ville

- Façades dessinées par le shader : fenêtres creusées dans le mur avec une pièce derrière la vitre, petits bois,
  volets, linteaux, corniches, balcons en fer forgé, lierre sur quelques vieux murs, lucarnes dans les combles en
  ardoise, vitraux des églises, rangs d'ardoises, dallages, bordures de trottoir et caniveaux.
- Trois mille boutiques, chacune du même métier que la vraie, sur la bonne façade : le disquaire vend des vinyles, le
  coiffeur coiffe (`outils/commerces/`, `scripts/vitrines.gd`, `shaders/vitrines.gdshaderinc`). Soixante-dix-sept
  vitrines dessinées, bandeaux, stores, enseignes pendues, néons et rideaux de fer la nuit. Tous les noms sont inventés
  et comparés à ceux des vraies boutiques. Les huit boutiques où l'on entre ont leur propre devanture
  (`scripts/devantures.gd`).
- Des terrasses devant les vrais cafés et restaurants, parasols ou guéridons selon la place ; les passants contournent
  les tables.
- Monuments sculptés (`scripts/monuments.gd`) : cathédrale, Grand Théâtre, château, Maison d'Adam.
- 4 137 plaques de rue lisibles, avec les vrais noms d'OpenStreetMap (`scripts/plaques.gd`).
- Tilleuls, platanes, chênes, peupliers, sapins, cèdres et quelques cerisiers (`scripts/arbres.gd`) ; herbe, pâquerettes et feuilles
  qui tombent autour du roi (`scripts/herbe.gd`).
- Mobilier aux vrais emplacements OpenStreetMap : lampadaires, bancs, poubelles,
  arceaux vélo, bornes incendie, potelets, feux, abribus, poteaux du tram, statues,
  fontaines, boîtes aux lettres, passages piétons, marquages au sol.
- Cheminées sur les toits, buissons, massifs de fleurs, haies taillées et grilles de fer.
- La gare Saint-Laud : façade, quais, train, taxis, gare routière, distributeurs de tickets.
- La vie : le tram roule sur ses vraies voies et s'arrête aux stations, un bus fait sa ligne
  avec 17 arrêts, des taxis attendent à 7 stations, des voitures circulent, des passants marchent sur les trottoirs et les places, les arbres bougent
  dans le vent, des pigeons tournent au-dessus du château, de la cathédrale et du Ralliement.
  Le tram, les voitures et les passants sont solides.

## Les collisions

- Chaque bâtiment, mur, haie, grille et tronc d'arbre est solide.
- L'eau est bloquée par un mur invisible, sauf sur les ponts.
- Un mur invisible fait le tour de la carte.
- `tests/test_auto.tscn` fait courir le personnage 80 fois contre les murs
  (8 directions autour de 10 lieux) et vérifie qu'il ne traverse rien.
  GitHub Actions lance ce test avant chaque export : si un mur est traversé,
  la compilation échoue.

## Grimper

René grimpe presque partout : murets, voitures, abribus, arbres, lampadaires, statues, façades, toits,
murailles et falaises. Devant un mur, Espace (« Grimper » sur le téléphone) ; ensuite avancer monte, reculer
descend, les côtés contournent, Espace (« Lâcher ») saute du mur. L'anneau à côté de lui montre son souffle :
quand il est vide, il tombe. Une chute de plus de cinq mètres coûte de l'énergie. Dix sommets, du socle de sa
statue aux flèches de la cathédrale, donnent chacun un peu plus de souffle. Pas d'escalade en VR.

## Les commandes

PC : ZQSD (ou flèches) marcher, Maj courir, Espace sauter ou grimper, souris regarder,
F caméra libre (vol à travers tout, pour visiter), 1 à 9 aller à un lieu,
Échap (ou O) les réglages, F1 la liste des touches, P le mode photo, F3 l'heure et le temps, molette la distance de
la caméra. En caméra libre : Espace monter, C descendre.

Pendant l'histoire : E parler, prendre, fouiller, se cacher, I le sac, B acheter ou vendre, G tendre la main,
R lever les poings ou dégainer, clic gauche frapper, clic droit parer, G devant un passant poings levés
pour lever l'impôt, J le journal, N cacher les noms et les repères, M couper le son.

Mode photo : le temps s'arrête, l'interface s'en va. Glisser pour regarder, ZQSD, Espace et C pour se déplacer, molette
pour la focale, Entrée pour la photo (dossier Images, « Angers Anime »), Échap pour sortir. On y choisit la pose du
roi, l'inclinaison, l'heure et le temps, et sur PC le flou de l'arrière-plan. Au téléphone : un doigt regarde, deux
doigts déplacent.

Tram, bus et taxis : E devant un poteau ou un distributeur ouvre la fiche de l'arrêt (prochains
passages, tickets, « Attendre »), E à la porte monte, E à bord demande l'arrêt puis descend, B ferme
les yeux jusqu'à l'arrêt suivant. Sans ticket, gare à la contrôleuse. Le taxi se prend en parlant à
Josiane Compteur, à n'importe quelle station.

Manette : stick gauche marcher, stick droit regarder, A sauter, Y caméra libre,
RB lieu suivant, Start les réglages.

Android : pouce gauche = joystick (à fond pour courir), glisser ailleurs = regarder. Sous le pouce
droit, « Sauter » (« Grimper » devant un mur, « Lâcher » une fois accroché) et « Action », qui s'allume et dit ce qu'on peut faire (« Parler », « Monter »…).
Poings levés, « Action » devient « Frapper » et « Parer » apparaît. En haut à droite : se battre, sac,
journal, et « Menu » (réglages, photo, lieu suivant, caméra libre, heure et temps, noms des lieux, son). Dans un dialogue,
toucher l'écran fait avancer. Le bouton Retour du téléphone referme ce qui est ouvert, et deux
Retours de suite quittent le jeu.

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

Chaque APK est signé avec une clé neuve, créée pendant l'export et jamais publiée :
avant d'installer une nouvelle version, il faut désinstaller l'ancienne (la partie
sauvegardée est perdue). Aucune clé ne doit être ajoutée à ce dépôt, qui est public.
Le numéro de version est dans `project.godot` (`config/version`). On le lit dans le
Menu du téléphone, et à la page « Crédits » des réglages.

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

Ces outils font une ville à plat. `outils/relief/` la pose ensuite sur le terrain : `lire_ign.py` télécharge les
altitudes, `fabriquer_terrain.py` en fait un sol praticable, `poser_ville.py` écrit `donnees/relief.bin`,
`angers_centre.json` et `sud.bin`. Les données livrées dans `donnees/` sont déjà posées.

Entre les deux, `outils/ign/` remet les bâtiments, les arbres et les jardins au plus près du réel, et
`outils/commerces/` y pose les boutiques et les terrasses. L'ordre des étapes est écrit en tête de chaque outil.

## Organisation

```
project.godot          réglages (Forward+ sur PC, Compatibility sur Android et Quest, Jolt, OpenXR)
export_presets.cfg     les 4 préréglages d'export
scenes/principal.tscn  scène de départ
scripts/principal.gd   ciel, soleil, choix VR ou écran, commandes
scripts/constructeur_ville.gd  fabrique la ville et ses collisions
scripts/relief.gd      la hauteur du sol partout, le terrain solide et l'horizon (donnees/relief.bin)
scripts/secteurs.gd    les quartiers du sud, bâtis autour du roi (donnees/sud.bin)
scripts/maillage.gd    outils de fabrication des formes (boîtes, boules, cylindres)
scripts/mobilier.gd    mobilier urbain, cheminées, buissons, fleurs
scripts/vie.gd         tram, voitures, passants, pigeons
scripts/qualite.gd     les 4 niveaux de qualité, les options une à une, le confort
scripts/options.gd     le menu « Réglages » ; scripts/photo.gd : le mode photo
scripts/apparence.gd   l'habit de l'interface (parchemin, plaques, icônes) ; interface/theme.tres et ses images
scripts/joueur.gd      le roi : marcher, sauter, caméra libre (PC, Android)
scripts/escalade.gd    grimper, se hisser, franchir, tourner un coin, tomber ; le souffle
scripts/sommets.gd     les dix sommets (textes dans donnees/histoire.json) ; scripts/domaine.gd : les lieux du sud
scripts/histoire.gd    quêtes, dialogues, touche E ; textes dans donnees/histoire.json
scripts/survie.gd      faim, énergie, bourse, sac, boutiques ; réglages dans donnees/survie.json
scripts/larcin.gd      vols et fouille des voitures ; scripts/equipement.gd : épée et katana
scripts/guet.gd        la police : rondes, poursuite, cachettes, arrestation
scripts/bagarre.gd     le combat, l'impôt levé sur les passants, les Écorcheurs
scripts/trafic.gd      les livraisons de Tonton Griotte
scripts/transports.gd  attendre, monter, payer, frauder, descendre ; taxis ; textes et prix dans donnees/transports.json
scripts/reseau.gd      trajets et arrêts du tram, du bus et des taxis (donnees/reseau.json)
scripts/gare.gd        la gare Saint-Laud : bâtiment, quais, train, gare routière
scripts/phares.gd      phares et feux des véhicules, la nuit
scripts/portrait.gd    décor derrière les personnages qui parlent à bord
scripts/combattant.gd  un agent ou un loubard : marcher, frapper, encaisser
scripts/personnage.gd  crée un personnage : modèle, gestes, visage, allures
scripts/acteurs.gd     ce que font les personnages quand ils parlent ou qu'ils attendent ; qui regarde le roi
scripts/interieurs.gd  les quatorze salles (salles/) ; scripts/spectacle.gd : le public du théâtre
scripts/cinematique.gd le prologue ; scripts/fils.gd : fils d'or, cocon, portail, colonnes de repère
scripts/effets.gd      signes au-dessus des têtes, contrat, sceau de cire ; scripts/case_manga.gd : les cases
scripts/decors_quetes.gd  le guichet des anomalies et le studio de Clovis
scripts/pluie.gd       la pluie ; scripts/parapluie.gd : ceux des passants ; scripts/tram_z.gd : le tram fantôme
scripts/plan.gd        chemins à pied dans la ville (donnees/plan_pietons.json)
scripts/sons.gd        musique, bruitages et voix
scripts/joueur_vr.gd   joueur VR (Quest 3, PCVR)
scripts/commandes_tactiles.gd  joystick et boutons du téléphone
scripts/monuments.gd   cathédrale, théâtre, château, Maison d'Adam ; scripts/devantures.gd : les portes où l'on entre
scripts/vitrines.gd    les devantures des boutiques, une par vrai commerce (planches textures/enseignes.png, etalages.png)
scripts/arbres.gd      arbres et buissons ; scripts/herbe.gd : herbe et feuilles ; scripts/plaques.gd : noms des rues
scripts/lampes.gd      la nuit, les réverbères proches éclairent vraiment (PC) ; scripts/ombres.gd : ombres peintes (Quest)
shaders/               toon et ses variantes, personnages, salles, véhicules, contours, eau, ciel, pluie, halos, fils
salles/                les quatorze salles : forme, lumière peinte et fiche (outils/blender puis outils/salles)
donnees/angers_centre.json     la ville (générée depuis OpenStreetMap et l'IGN)
donnees/*.bin          relief, quartiers du sud, rives, arbres, pelouses, plaques (lus par scripts/paquet.gd)
outils/                téléchargement et conversion des données, export
outils/plan/           plan des piétons : à refaire si des murs changent
outils/blender/        personnages, gestes, véhicules, salles, meubles et décors de quête, tous fabriqués par programme
outils/interface/      dessine les images de l'interface, les icônes, les signes et le sceau
outils/voix/           fabrication des voix, puis écoute automatique pour vérifier qu'on les comprend
outils/relief/         le terrain, puis la ville posée dessus
outils/ign/            plan, relevé laser et photo de l'IGN : bâtiments, toits, arbres, murs et haies, champs
outils/commerces/      les vrais commerces, leur métier, leur façade, leurs noms inventés, les étalages, les terrasses
outils/eau/, arbres/, plaques/, enseignes/, ciel/   ce qui fabrique rives, arbres et pelouses, plaques, enseignes, nuages
outils/ajouter_secteur.py  ajoute un quartier à la ville ; outils/transports/ : lignes et arrêts
tests/                 tests automatiques : collisions (--murs-seuls, --interieurs-seuls), histoire
                       (--histoire-seule), délits (--delits-seuls), transports (--transports-seuls),
                       téléphone (--tactile-seul : tout le jeu au doigt), quartiers du sud (--sud-seul),
                       escalade (--escalade-seule), réglages, photo, pluie et effets (--image-seule) ; outils/exporter.sh les lance sur GitHub avant l'export
```

Données © contributeurs OpenStreetMap, licence ODbL. Bâtiments, arbres, champs et relief : IGN (BD TOPO, LiDAR HD, BD ORTHO,
RPG, RGE ALTI), Licence Ouverte 2.0, altitudes par les tuiles Mapterhorn. Adresses : Base Adresse Nationale, Licence
Ouverte 2.0. Emplacement et métier des commerces : Overture Maps Foundation, Places (CDLA-Permissive 2.0 et
Apache 2.0) ; aucun nom n'en est repris. Polices : voir `polices/CREDITS.txt` et `interface/*-OFL.txt`. Sons et voix : voir `sons/CREDITS.txt`. Godot © Juan Linietsky,
Ariel Manzur et contributeurs, licence MIT.
