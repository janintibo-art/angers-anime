# Angers Anime

Angers (49000) en 3D, style anime japonais, sous Godot 4.8, du centre à Mûrs-Érigné, avec son relief.
Le jeu : « René, ça déraille ! », le roi René lâché dans la ville d'aujourd'hui.

## Ce qu'il y a dans la ville

- Les rues, les places et la Maine viennent d'OpenStreetMap (données récupérées via Overture Maps, licence ODbL).
- Les bâtiments, leurs hauteurs et la forme de leurs toits, les arbres, les murs et les haies des jardins, les champs
  et les bois viennent de l'IGN : plan BD TOPO, relevé laser LiDAR HD et photo aérienne (`outils/ign/`).
- Zone : environ 1,6 km sur 1,5 km autour du château et de la cathédrale, avec la Doutre de l'autre
  côté de la Maine et le quartier de la gare ; puis, au sud, La Roseraie, la Madeleine, Les Ponts-de-Cé
  et Mûrs-Érigné ; et à l'ouest, le parc Balzac, le lac de Maine, la Baumette et Belligan. Ces quartiers-là se bâtissent
  autour du roi. Au lac, deux plages : il y entre jusqu'aux genoux. En aval, le vieux pont de fer du Petit Anjou.
- Château d'Angers avec ses tours rayées schiste et tuffeau, cathédrale Saint-Maurice
  avec ses deux flèches, place du Ralliement, Grand Théâtre, tour Saint-Aubin.
- Street View sert seulement de référence visuelle : aucune image n'est copiée.
- Le relief est le vrai, relevé au laser par l'IGN (RGE ALTI, via Mapterhorn) : le château à 31 m
  au-dessus de la Maine, la cathédrale à 28 m, la Roche de Mûrs à 39 m. Les rues, les maisons, les murets,
  les quais, les ponts et les véhicules suivent la pente.
- Au-delà de la carte, la ville, la Maine et la Loire continuent en silhouette jusqu'à l'horizon ; clochers, châteaux
  d'eau, antennes et pylônes se voient de loin (`scripts/grands_reperes.gd`).

## L'écran-titre, les règnes et le livre du roi

- L'écran-titre (`scripts/accueil.gd`) est la vraie ville : le roi et Pixel devant la statue et le château, au soleil
  couchant. Le mot « déraille » déraille (`scripts/logo.gd`), et le roi commente : vingt-deux saynètes, aucune ne revient
  avant que les autres aient été jouées (`donnees/accueil.json`).
- Six parties, les « règnes » (`scripts/parties.gd`). Chacune a son image, son surnom, sa copie de secours et trois
  marque-pages où revenir. Le jeu enregistre tout seul. La partie d'avant la v40 devient le règne I.
- Le « grimoire » : un règne entier dans un texte à copier (Menu, « Grimoire… ») et à recoller dans les archives du titre.
  Utile sur téléphone, où l'on désinstalle le jeu avant chaque nouvelle version.
- Le livre du roi (`scripts/menu_roi.gd`) a cinq signets, et le jeu s'arrête pendant qu'on le lit :
  - le sac : le roi en pied, qu'on tourne du doigt et qu'on habille (dix habits), et tout ce qu'il transporte ;
  - la carte : la ville entière peinte sur parchemin, d'Angers à Mûrs-Érigné. On cherche un lieu, une rue ou l'une des
    3 053 boutiques, et on choisit d'y aller à pied, en tram, en bus ou en taxi ;
  - les quêtes : les chapitres, les étapes, les collections, et l'avis de Pixel (`donnees/guide.json`) ;
  - les gens : les portraits de tous ceux qu'on a rencontrés, reliés par des fils, et ce qui se raconte en ville ;
  - le règne : la chronique, le surnom, les marque-pages, les réglages, le mode photo, l'écran-titre.
- « Me guider » : une pelote de fil d'or roule devant le roi, par les vraies rues, et laisse son fil au sol. Elle ne sort
  du livre que si on le demande.
- Des bêtes peintes se promènent sur le bord du livre, comme dans les vieux manuscrits (`scripts/drolerie.gd`).

## Le même règne sur le PC, dans le casque et sur le téléphone

Pixel porte les parties d'un appareil à l'autre, par le Wi-Fi de la maison. Pas de compte, pas de serveur : rien ne sort
sur internet.

- Une seule fois : ouvrir le « Pigeonnier » sur les deux appareils (écran-titre, ou page « Règne » du livre). Trois dessins
  s'affichent ; s'ils sont pareils des deux côtés, on dit oui des deux côtés. Un appareil réinstallé refait connaissance.
- Ensuite, plus rien à faire. Dès que les deux jeux sont ouverts, les règnes se recopient avec leurs images et leurs
  marque-pages. Une partie en cours part toutes les quinze secondes, et une dernière fois quand le jeu se ferme.
- Un règne ne se joue que d'un côté à la fois : l'ouvrir ici l'endort là-bas (`scripts/veille.gd`), à la même place et avec
  la même bourse. Un téléphone qui ressort de la poche se met à la page tout seul.
- Joué des deux côtés sans se voir ? Les deux suites restent, la seconde dans une place à part. Une suite où l'on n'a fait
  que marcher s'oublie sans bruit. Effacer un règne ici ne l'efface pas là-bas.
- Comment ça marche : `scripts/colombier.gd` cherche, appelle et compare ; `lien.gd` tend le fil et vérifie qui parle ;
  `cachet.gd` chiffre chaque lettre ; `coffre.gd` emballe et range ; `suites.gd` dit quelle copie est la plus avancée ;
  `carnet.gd` retient les amis. Les ports sont 49000, 49100 et 49200 (UDP et TCP). Hors des réseaux où un ami a déjà été vu,
  le jeu n'appelle personne.
- Si rien ne vient : Windows demande parfois une autorisation (réseaux privés, « Autoriser l'accès »), et un Wi-Fi
  « invité » empêche les appareils de se parler. Le « Carnet de vol » de la page dit ce que Pixel a vu.
- Dans le casque : le PC et le PCVR partagent les mêmes règnes, sans rien faire. Le Quest fait connaissance au pigeonnier,
  comme un téléphone.

## Marcher en vrai, et les chasses au trésor

Sur le téléphone, page « Règne » du livre, « Marcher en vrai » : ce sont les pas du joueur qui mènent le roi. Les boutons
servent toujours à tout le reste, et le joystick à faire quelques pas autour de soi.

- « Dehors » : le GPS dit où l'on est, et le roi suit par les mêmes rues, à la même échelle, de jour comme de nuit selon
  l'heure qu'il est. « N'importe où » : le téléphone compte les pas, sans aucune autorisation, et le roi suit son fil d'or.
- Huit chasses, trente-deux étapes, de la cité jusqu'à Mûrs-Érigné. René dit une énigme, on trouve le lieu, on creuse d'un
  bouton, et La Serrure, un coffre très à cheval sur le règlement, pose une question dont la réponse est sous les yeux.
  Trois petits trésors par jour en plus, les mêmes pour tout le monde. Les récompenses se posent dans les squats.
- Le bouton « Où ? » : réécouter l'énigme, demander un indice, se faire guider (Pixel dit où tourner), passer une étape
  fermée ou en travaux, rentrer. « Poche » : l'écran s'éteint, la voix et les vibrations continuent.
- La position ne quitte pas le téléphone, et le jeu ne la garde pas : ni dans la sauvegarde, ni sur l'image du règne, ni au
  pigeonnier. Après une promenade, le roi retourne là où il était. Seuls restent les trésors et les mètres marchés.
- Dehors, ce qui ferait courir ou entrer chez les gens est en pause : guet, bagarres, vols, faim, sonnettes, squats, plaques
  d'égout, trams et bus. Pixel ne dit « c'est là » qu'une fois la rue traversée. Les parcs ne se cherchent que de jour.
- Comment ça marche : `scripts/promenade.gd` mène le roi ; `satellite.gd` lit le GPS d'Android sans module à part ;
  `podometre.gd` compte les pas ; `boussole.gd` tourne la caméra ; `poche.gd` ; `tresors.gd` fait les chasses,
  `cadran.gd` et `page_promenade.gd` les montrent. Textes : `outils/tresors/textes.py`, qui écrit `donnees/tresors.json` ;
  ce qui est vrai, et d'où ça vient : `outils/tresors/SOURCES.md`.
- Un doute sur le GPS ? La dernière ligne du panneau « Où ? » dit ce que voit le téléphone, sans dire où l'on est.

## Les gens, et ce dont ils se souviennent

Cent soixante-cinq habitants ont un nom, un caractère, des goûts, des amis et une mémoire : des commerçants, des gens des
marges, des gens de tous les jours, des excentriques, du centre jusqu'à Mûrs-Érigné. Tout se passe dans le jeu, sans
connexion et sans service extérieur.

- Une tête par personne (`scripts/cerveau.gd`) : ce qu'elle pense du roi, ce qu'elle sait de lui, ce qu'il lui a répondu,
  offert ou fait. On devient connaissance, ami, puis « frère d'armes » ; on se fâche, et l'on se fait pardonner.
- Une tête pour toute la ville (`scripts/rumeur.gd`) : ce que fait le roi devient une nouvelle. Ceux qui l'ont vu la
  racontent à ceux qu'ils connaissent, de proche en proche ; passée par trop de bouches, elle enfle. Deux amis comparent
  ce que le roi leur a répondu, et un secret répété revient à son propriétaire.
- Une conversation n'est écrite nulle part d'avance (`scripts/causerie.gd`) : elle se compose selon l'heure, le temps,
  l'habit du roi, les nouvelles et les souvenirs. Une réplique dite ne revient jamais ; quand tout est dit, il reste un geste.
- On les croise dans la rue (`scripts/habitants.gd`), chacun dans son quartier et à ses heures. Deux qui se connaissent
  s'arrêtent parfois pour bavarder, et le roi les entend en passant.
- Quarante-quatre ont leur place à eux (ligne « poste » de leur fiche) : le commerçant devant une vraie devanture de son
  métier, Momo dans sa baraque à frites, Mado dans son kiosque, Léandre devant sa tente. Vingt-six tiennent boutique dans
  la rue : on achète en leur parlant, et ils sont sur la carte du livre (`scripts/coins.gd`, `donnees/survie.json`).
- Des coins où l'on vit : la société de boule de fort de la Roche de Mûrs (Abel, Germaine, Gustave) et le chevalet de
  Camille, la guinguette de Suzon au bord de la Loire, où Léon valse seul, la planche de Basile aux Ponts-de-Cé, le marché
  de la Roseraie (Sélim, Lulu et sa rôtissoire, Momo), le trou de Bébert que Gilbert surveille, la couverture d'Arsène à
  la gare, le brasero de Justin aux Justices, la lunette de Céleste au bord de la Maine, la nuit
  (`outils/blender/placettes.py`, `scripts/coins.gd`).
- Qui tient un étal reçoit de la visite : un habitant qui a quelque chose à lui dire vient se planter devant lui pendant
  que le roi regarde ailleurs, et repart quand il a le dos tourné. Deux voisins se hèlent d'un étal à l'autre
  (« la visite », dans `scripts/habitants.gd`).
- Au port de la Fontenelle, à Mûrs-Érigné, Franky et Pierre pêchent. Pierre a perdu son slip de rechange : le roi le
  repêche, d'un seul bouton, et gagne une canne. Ensuite, on pêche partout où l'eau est à portée de lancer
  (`scripts/peche.gd`, `donnees/peche.json`). Le livre du roi tient le carnet de pêche, page « Quêtes ».
- Les 12 110 répliques sont dans `outils/gens/textes/` ; `outils/gens/compiler.py` en fait `donnees/gens.json` et
  vérifie qu'aucune n'est écrite deux fois. Le mode d'emploi est dans `outils/gens/LISEZ_MOI.txt`.
- Passants, agents du guet, loubards, marchands, bus, tram, taxi et décor puisent dans des réserves de phrases : aucune ne
  revient avant que toutes les autres aient servi (`scripts/repliques.gd`), d'une partie à la suivante.

## Le roi raconte sa vie

Le vrai René d'Anjou (1409-1480) a eu une vie à peine croyable, et le roi du jeu la raconte là où elle s'est passée : vingt-cinq
aiguilles d'or sont piquées dans la ville, du château à la Baumette et aux Ponts-de-Cé. Elles apparaissent une fois la première
quête finie.

- On s'approche, et il parle : ses lions et leur boucher, l'armure qui rouillait, sa prison de Dijon, le tournoi, le roman, le
  cœur qu'on enterre à part, le retour en tonneau. On peut marcher en l'écoutant ; s'il est interrompu, il reprend où il en était
  (`scripts/souvenirs.gd`, 122 phrases dans `donnees/souvenirs.json`).
- Pendant ce temps, la scène se brode en haut de l'image, point après point, sur une bande de lin (`scripts/broderie.gd`,
  `shaders/broderie.gdshader`). À la fin, un tampon dit ce que ça vaut : « C'est vrai » (vingt et une fois), « C'est une légende »
  (deux fois) ou « On en discute » (deux fois).
- Le livre du roi garde tout, page « Quêtes », rubrique « Les souvenirs du roi » (`scripts/tapisserie.gd`) : la bande en grand, ce que le
  roi en a dit, ce qu'on en sait, et d'où on le tient. La carte montre les aiguilles qui attendent.
- Le dernier souvenir ne vient que lorsque les vingt-quatre autres sont retrouvés : la tapisserie se déroule alors en entier.
- Au cinquième, la ville commence à en parler.
- Les dates, les noms et les sommes viennent de documents d'époque ou d'historiens ; les réflexions du roi sont inventées.
  `outils/souvenirs/SOURCES.md` donne le document de chaque épisode. Les broderies ne reprennent aucune image existante :
  `outils/souvenirs/broder.py` les dessine fil par fil (`fil.py`, `figures.py`).

## Les chevaux de la caserne

Au rond-point de la Baumette, la « Caserne du Génie Incompris » (inventée, comme toutes les institutions du jeu) a une
section équestre : un manège de sable entre ses lices, une écurie, six chevaux, une barrière en panne depuis 1987 et un
planton qui dort (`scripts/ecurie.gd`, `donnees/chevaux.json`).

- Le roi peut voler un cheval : il saute en selle, va au pas, au trot, au galop, saute les lices et met pied à terre où
  il veut. Chaque cheval a sa robe, son caractère et ses allures : Truelle est la plus rapide, Parpaing saute le plus
  haut, Bétonnière est large comme une table de banquet, Boulon est un poney.
- Le planton se réveille, siffle, court soixante-dix mètres, puis remplit un formulaire. S'il rattrape le cheval, il le
  ramène à la longe. Au troisième vol, il ne se lève même plus. Personne ne se fait mal.
- Le cheval reste où on le laisse, voyage dans la sauvegarde et se retrouve sur la carte du livre. Ramené au manège, il
  redevient un cheval du Génie. Le Guet, qui ne sort pas du centre, reçoit un rapport ; s'il arrête le roi en selle, il
  raccompagne le cheval à la caserne.
- En ville, les passants se rangent devant un cheval, et le cheval contourne de lui-même un réverbère, un banc, un arbre.
- Les chevaux viennent d'un seul modèle et de six robes (`scripts/cheval.gd`, `outils/blender/chevaux.py`), les décors du
  manège d'`outils/blender/manege.py`. Les hennissements et les sabots sont de vrais enregistrements du domaine public
  (`sons/CREDITS.txt`). Là où le jeu bâtit ce que la carte ne connaît pas, il retire les arbres et les buissons de la
  carte (`scripts/emprises.gd`).

## Les monuments que l'on visite

Six monuments d'Angers s'ouvrent, bâtis d'après les plans publiés par l'Inventaire du patrimoine des Pays de la Loire :
la disposition, les travées et les hauteurs viennent des relevés (`outils/monuments/SOURCES.md` donne les dossiers, les
cotes, ce qui est vrai et ce qui est inventé). Un plan sert de référence, il n'est jamais copié dans le jeu.

- La collégiale Saint-Martin : la nef aux grands arcs de brique et de tuffeau, la croisée, le chœur aux voûtes angevines.
- L'abbatiale Toussaint : des murs sans voûtes sous un toit de verre, et la « Galerie des Grands Plâtres ».
- L'église de la Trinité : une nef de quarante-huit mètres, sept niches de chaque côté, trois voûtes bombées, la coupole.
- L'abbatiale du Ronceray : neuf travées sous un berceau de pierre, puis le transept et le chœur en ruine, à ciel ouvert.
- La tour Saint-Aubin : la salle basse et sa voûte, la cloche descendue, l'escalier fermé.
- Le logis Pincé : le vestibule de la tour d'escalier, la grande salle, le cabinet, devenus le « Musée Pince-sans-rire ».

Les dates et les noms des cartels viennent des dossiers ; ce qui est exposé est inventé (grands hommes de plâtre,
œuvres d'art pour rire, armure de casseroles). Le roi a connu presque tous ces murs : à sa première visite il le dit,
de sa voix ; ensuite il lui revient parfois une réflexion, et quand il a tout dit il se tait (`scripts/visites.gd`,
`donnees/monuments.json`). Tous sont sur la carte du livre, chacun avec son dessin, et la page du règne compte les
visites. De ces six-là, les étages, les cryptes et les tribunes ne sont pas bâtis. Les salles sortent
d'`outils/blender/monuments.py`.

Cinq bâtiments du sud s'ouvrent aussi, des Ponts-de-Cé à Mûrs-Érigné. Pour eux, pas de plan d'architecte publié : le
tour des murs et les hauteurs viennent du relevé de l'IGN (celui de la carte du jeu), la disposition du dedans est
supposée (`outils/monuments/SOURCES.md` dit quoi). Les salles sortent d'`outils/blender/monuments_sud.py`.

- L'église Saint-Aubin des Ponts-de-Cé : la nef sous sa charpente neuve, le collatéral voûté, le chœur, les chapelles
  du sud.
- Le château des Ponts-de-Cé : la galerie, la salle à cheminée (le « Musée des Coiffes et des Bigoudis », inventé : le
  vrai musée montre de vraies coiffes) et la salle basse du donjon, avec ses graffitis de prisonniers.
- L'église Saint-Maurille : la nef, le transept, et le chœur tourné vers l'ouest avec ses stalles et son lutrin.
- L'église Saint-Pierre d'Érigné : la nef sous son berceau de bois, la chapelle sous le clocher, une barque pendue.
- L'église Saint-Venant de Mûrs : le clocher-porche, la nef entre ses deux bas-côtés, le chœur.

Six autres depuis la v55, au centre et sur la route du sud. Les deux premiers ont un plan complet, publié par la Ville
d'Angers, et l'on y monte à l'étage à pied (`outils/blender/monuments_palais.py`, `betes.py`). Les quatre églises sont
bâties sur le relevé de l'IGN, leur dedans est supposé (`outils/blender/monuments_faubourgs.py`).

- Le palais des évêques : la salle du commun sous ses dix voûtes, les écuries, le cachot, l'escalier de Rohan ; là-haut
  la salle synodale, ses trois arcades rouvertes, et la course aux mitres.
- L'ancien hôtel de ville, devenu le « Muséum des Bêtes approximatives » (inventé, rien ne vient du vrai Muséum) : le
  dahu, la licorne de Loire, l'escargot de course, le mammouth frileux ; à l'étage, la salle aux poutres peintes.
- La chapelle de l'Esvière, bâtie par la mère du roi : la reine au lapin, la petite Vierge, le chœur des religieuses.
- L'église de la Madeleine : le porche sous le clocher, la nef, le transept aux colonnes fines, le grand cœur.
- L'église Saint-Léonard : la nef, le dôme à huit pans, les chaînes des prisonniers libérés.
- L'église de Sainte-Gemmes-sur-Loire : trois vaisseaux, le vieux chœur Plantagenêt, l'échelle des crues.

Trois maisons du roi René, à l'ouest, depuis la v56. Toutes trois existent, et sont privées : leurs murs, leurs toits et
leurs façades suivent le relevé de l'IGN et les dossiers d'inventaire (`outils/monuments_ouest.py`, `scripts/demeures.gd`).

- Le manoir de Belligan : trois niveaux reliés par un escalier à vis où l'on monte à pied, devenus le « Musée du Gendre
  Idéal », en souvenir de celui du roi (`outils/blender/maisons_du_roi.py`).
- L'église de la Baumette, par la galerie de son cloître : la nef sous sa voûte de bois, les stalles, et une grotte de
  carton qui fuit (`outils/blender/baumette.py`).
- Le cellier de Chanzé : le pressoir de la reine Isabelle, les barriques, la « Cuvée du Lendemain » (`outils/blender/chanze.py`).

Une salle à étages a ses dalles, ses rampes d'escalier et une carte de lumière par plancher (`rampes`, `vis` et `etages` dans sa
fiche). Les marches des chœurs, dans toutes les églises, sont des estrades aux bords en pente que le roi monte à pied
(`_estrade`, dans `scripts/interieurs.gd`).

Les cartels. Sur sa plaque, un cartel est mis en page par le jeu (`page_de_cartel`, dans `scripts/interieurs.gd`) : le
titre tient sur une ligne, en plus petit s'il est long, ou se plie en deux ; le texte garde ses retours à la ligne s'ils
tiennent, sinon il coule en lignes égales, coupées aux espaces. À l'écran, la caméra reste derrière le roi et ces
lettres sont trop petites : quand le roi s'arrête devant un cartel, tourné vers lui, le texte s'affiche donc en grand
en haut de l'image, et s'efface dès qu'il s'en va (`_lire`). Dans le casque, on se penche sur la plaque.

Les écriteaux. Au-dessus d'une porte, « Entrer » et le nom du lieu regardent toujours la caméra. Un nom large se plie
en deux lignes, et l'écriteau se tient devant le mur à plus de sa demi-largeur (`ecriteau_de_porte`) : quand on arrive
de biais, il ne s'enfonce plus dans la façade et son début ne disparaît plus.

## La Maison d'Adam, et la quête 5

La plus célèbre des maisons à pans de bois d'Angers est au coin de la place Sainte-Croix et de la rue Montault, à sa vraie place,
avec ses trois étages de losanges qui avancent l'un sur l'autre, ses pignons, sa tourelle et son arbre de vie
(`scripts/maison_adam.gd`, `outils/ign/maison_adam.py`). Les mesures viennent du dossier de l'Inventaire
(`outils/monuments/SOURCES.md`) ; les figures de bois sont dessinées pour le jeu (`outils/blender/maison_adam.py`).

- « Le Tricouillard fait des siennes » : le jour, les sculptures dorment ; le soir, elles se réveillent et parlent
  (`scripts/bois_vivant.gd`). On a volé un grelot. Cinq bavards de chêne, un pigeon qui se prend pour un paon, et deux façons
  de rendre la justice (`scripts/maison_bavarde.gd`).
- À la fin, la maison se souvient : elle se défait et se rebâtit poutre après poutre, de 1491 à nos jours
  (`scripts/souvenir_maison.gd`, `shaders/souvenir.gdshader`). On peut passer la scène.
- Une fois l'affaire finie, les sculptures ont encore à dire, chaque soir, et jamais deux fois la même chose.

## La cathédrale, et la quête 6

La cathédrale Saint-Maurice est bâtie d'après son vrai plan : une nef de seize mètres de large sans un seul pilier, des voûtes qui
bombent, le transept et ses deux roses, le chœur, l'abside, le grand orgue porté par ses quatre atlantes, l'autel aux six colonnes
rouges. Quatorze cartels racontent ce qui est vrai ; `outils/monuments/SOURCES.md` dit d'où cela vient, et ce qui est simplifié ou
inventé. La salle sort d'`outils/blender/cathedrale.py` et `cathedrale_meubles.py`.

- Les vitraux prennent le soleil et posent leurs couleurs sur les dalles (`scripts/verrieres.gd`, `shaders/vitrail.gdshader`). Ce sont
  des dessins nouveaux, faits par programme (`outils/vitraux/`) : aucun n'est la copie d'un vrai.
- « L'orgue du dernier avertissement » : trois vitraux, trois siècles, trois airs, et une sœur au casque qui les entend tous les trois à
  la fois. On les écoute de jour, puis on revient la nuit accorder le petit orgue (`scripts/orgue.gd`, `console_orgue.gd`). La musique
  s'écrit sur une bande, comme on l'écrivait à chaque époque (`portee_orgue.gd`) : on peut répondre sans rien entendre. Une erreur ne
  coûte rien, elle donne un indice.
- Clovis Click s'invite avec ses réclames : on en ferme une, il en pousse deux (`scripts/reclames.gd`). Le registre rouge les chasse :
  c'est l'effet d'orage, un vrai jeu des orgues du dix-neuvième siècle.
- Puis tout s'accorde : les vitraux s'allument, la rose du nord aussi, pétale par pétale, et quelqu'un en descend, fil après fil
  (`scripts/scene_brodeuse.gd`, `brodeuse.gd`). On peut passer la scène ; dans le casque, elle se regarde au petit théâtre.
- L'affaire finie, la cathédrale garde son air, « Trois siècles d'accord », et Sœur Octave a encore à dire.

## Le Tram Z, et la quête 7

La nuit, un tram qui n'est sur aucun plan traverse le Ralliement. Il est en grève depuis le premier mai 1949, le jour où un autobus a
pris sa place.

- « Le tram qui refuse de travailler » : une mécanicienne sur le quai, un composteur de 1896, et une rame qui se négocie
  (`scripts/ligne_z.gd`, `tram_z.gd`). Pendant qu'elle est à quai, les vraies rames attendent leur tour.
- Le pupitre (`scripts/pupitre_z.gd`) : quatre morceaux de ritournelle qui s'emboîtent, un départ à donner en rythme ou, sans se presser,
  en reliant des formes, puis une année à régler. Tout se fait aussi sans le son.
- Le voyage (`scripts/voyage_z.gd`, `shaders/siecles.gdshader`) : 2026, 1949, 1896, 1789, 1472 et 1456 défilent aux fenêtres, une minute en
  tout, et la musique change de siècle avec eux. La cabine ne bouge pas : rien ne tourne ni ne clignote. On peut presser le mouvement.
- L'affaire finie, il repasse chaque nuit, et l'on choisit son siècle. Ce qui est vrai du vieux tramway d'Angers, et d'où cela vient :
  `outils/monuments/SOURCES.md`.

## Le pont occupé, et la quête 8

Pour passer dans la Doutre, il faut traverser le pont de Verdun. Le Syndicat des Pigeons Affamés le bloque : du pain pour tous, zéro miette, et
un banc réservé.

- « La traversée des pigeons syndiqués » (`scripts/piquet.gd`, foule dans `nuee.gd`) : une barricade, une tribune, trois délégués à écouter
  jusqu'au bout. Pendant la grève, voitures, bus et passants font le tour (`Reseau.fermer`, `Vie.fermer_un_pont`).
- Trois façons de s'entendre, au choix : la table des négociations (`table_syndicat.gd`, six arrangements conviennent sur vingt-sept), le concours
  de roucoulements (`roucoulade.gd`, qui se joue aussi sans le son), ou un procès devant une chouette endormie.
- Puis une haie d'honneur, d'un bout à l'autre du pont. L'accord signé reste sous les yeux : écuelles ou pain semé, nappe ou moineaux, banc partagé.
- L'affaire finie, chacun a encore à raconter, la Roucoulante offre une revanche, et Rafale rapporte ce que la ville a perdu.
  Ce qui est vrai du pont, et d'où cela vient : `outils/monuments/SOURCES.md`.

## Chez les amis, et chez soi

- Huit amis finissent par inviter le roi : une soirée jouée de bout en bout, un présent, un petit jeu, puis une maison
  qui reste ouverte, où l'on mange, dort et range ses affaires (`scripts/logis.gd`, `scripts/soiree.gd`).
- Dix maisons de la ville sont condamnées : planches aux fenêtres, carreaux cassés, une couronne à la craie sur la
  porte. Le roi arrache les planches, et la maison est à lui (`scripts/squats.gd`, `scripts/masures.gd`). Chacune a sa
  curiosité : une cheminée, une batterie, une pendule arrêtée, une piste de danse, un four à pain…
- Pour la meubler, la rue donne tout : quarante et un objets abandonnés sur les trottoirs, différents chaque jour, que le
  roi rapporte à bout de bras, sur la tête ou en les poussant (`scripts/trouvailles.gd`, `scripts/portage.gd`).
- « Aménager » montre la pièce d'en haut, sans son plafond : on glisse les meubles du doigt ou à la souris, on les
  tourne, on les range (`scripts/amenager.gd`). Mieux la maison est tenue, mieux on y dort, et plus sa façade revit.
- Dans le livre du roi, les maisons et les objets trouvés sont dans les quêtes, et la carte y mène. Le mode d'emploi
  est dans `outils/squats/LISEZ_MOI.txt`.

## Le dessous d'Angers

- Trois kilomètres de galeries sous le centre, de la rue Marceau à la Doutre, en passant sous la Maine. On y descend par
  une plaque d'égout, près de la statue du roi ; treize autres s'ouvrent d'en dessous (`scripts/dessous.gd`).
- Treize lieux, presque tous partis d'une vraie trouvaille : la crypte du Ralliement, le caveau du roi René, le temple de
  Mithra, la nécropole de la gare, le cairn et la casemate du château, la crypte du Ronceray, un tunnel du Petit Anjou…
  `outils/dessous/SOURCES.md` dit, lieu par lieu, ce qui est vrai et ce qui est inventé.
- Une histoire : Grignote Ier, roi des rats, sa cour, trois vannes à ouvrir, une descente en baignoire (`scripts/royaume.gd`,
  `scripts/nacelle.gd`). À côté : les sept jetons de Mithra, la boule de fort, un périscope, un silure, un train.
- La carte du livre a un second étage, et la pelote de fil d'or passe d'un étage à l'autre (`scripts/sentiers.gd`).
- Six kilomètres à l'est, au bout d'une draisine que l'on pompe à deux : les Fonds, une ardoisière à la taille des vraies
  (`scripts/fonds.gd`). Le roi y doit une facture de 1455, et la rembourse en corvées : fendre l'ardoise, porter la soupe sur
  un fil, faire rire un écho en grève. Après quoi il fait jour au fond (`scripts/finale.gd`).
- Le mode d'emploi est dans `outils/dessous/LISEZ_MOI.txt`. Les vrais souterrains, eux, ne se visitent pas.

## La musique et les bruits

- Vingt-sept airs dans l'esprit de celui du prologue : même gamme, mêmes instruments de cour. Ils changent avec le lieu,
  l'heure et le temps qu'il fait (`scripts/maestro.gd`). Chacun passe une fois, puis la ville reprend la parole ; il ne
  revient que lorsque tous les autres ont servi. On en change dans les réglages, page « Son », et Barnabé les a en disque.
- Entre deux airs, on entend où l'on est : merles et moineaux, terrasses, clapot de la Maine, grenouilles la nuit, choucas au
  pied des tours, cloches des vrais clochers (`scripts/paysage.gd`, d'après une carte des bruits, `donnees/paysage.bin`). Chaque
  bruit a plusieurs prises et vient du bon côté.
- Les pas changent avec le sol (pierre, herbe, gravier, parquet, ardoise, flaque, eau), et chaque boutique a sa clochette.
- Les airs sont écrits pour le jeu et joués par programme sur de vrais instruments, enregistrés note par note (VCSL et VSCO 2). Les
  oiseaux, les cloches, les pas, les portes et l'eau sont de vrais enregistrements (FSD50K). Tout est dans le domaine public
  (CC0), et chaque auteur est nommé dans `sons/CREDITS.txt`. Le mode d'emploi est dans `outils/musique/LISEZ_MOI.txt`.

## Le style anime

- `shaders/toon.gdshaderinc` : tout le dessin de la ville, en aplats (lumière franche, ombre bleutée). Quatre petits
  shaders s'en servent, chacun avec ses morceaux : `toon` (murs), `toon_sol`, `toon_arbre`, `toon_objet`.
- `shaders/contour.gdshader` : le trait d'encre autour des bâtiments et des personnages, plus fin au loin.
- `shaders/eau.gdshaderinc` : la Maine, ses rives, ses rides, le reflet des quais (et un vrai miroir sur PC).
- `shaders/ciel.gdshader` : un panorama de cumulus peint par `outils/ciel/peindre_nuages.py`.
- `shaders/toon_perso.gdshader` : les personnages, ombre au trait net, visage dessiné (yeux, paupières, sourcils,
  bouche qui suit la voix, larmes, veine de colère) d'après `donnees/visages.json`. Le roi René est le seul
  personnage réaliste, exprès.
- `shaders/salle.gdshader` : les cinquante et une salles, modelées sous Blender (`outils/blender/`), avec leur lumière cuite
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

Le niveau n'est qu'un départ : les « Réglages » (O sur PC, Menu puis Réglages sur le téléphone, ou l'écran-titre)
changent une à une dix options : finesse, lissage, ombres, effets de lumière, traits d'encre, façades, distance de vue,
passants, verdure, eau. On y trouve aussi le volume de la musique, des bruits et des voix, l'air du moment, l'heure et le temps, le
confort (sans vertiges ni éclats, sans cases de manga, sans repères), la caméra et la liste des touches. Sur PC, F2 passe
au niveau suivant (retenu pour la prochaine fois).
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
- Monuments sculptés : cathédrale, Grand Théâtre, château (`scripts/monuments.gd`), Maison d'Adam (`scripts/maison_adam.gd`).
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
statue aux flèches de la cathédrale, donnent chacun un peu plus de souffle.

## Dans le casque (Quest 3 et PCVR)

Tout le jeu s'y joue : l'histoire, le livre, les boutiques, les bagarres, l'escalade, les squats et le dessous de la ville.

- En ville, on est le roi : ses yeux, ses mains, sa lame, sa lanterne. Ce qui s'écrit (paroles, jauges, livre) se tient sur une
  vitre qui suit doucement le regard, et l'on pointe du doigt ce qu'on veut choisir.
- L'écran-titre, les scènes filmées, les voyages et les petits jeux se regardent au Petit Théâtre du Roi, assis devant une
  grande toile : l'image y bouge, pas le fauteuil. Pixel occupe le premier rang.
- Contre le mal de mer : on tourne par crans, des œillères se resserrent quand on marche, et l'on cligne des yeux à chaque
  changement de place. Tout se règle dans « Réglages », « Casque », avec la hauteur du roi et les coups donnés du bras.
- Un pas dans la pièce est un pas dans la rue. Contre un mur, c'est la rue qui recule : la tête ne passe pas au travers.
- Enlever le casque ou ouvrir son menu arrête le jeu et enregistre le règne.
- Comment ça marche : le jeu entier tourne derrière un écran que porte `scripts/monture.gd` ; c'est la caméra du jeu qui
  décide si l'on est en ville ou au spectacle. `tests/faux_casque.gd` remplace le casque pour les essais.

## Les commandes

PC : ZQSD (ou flèches) marcher, Maj courir, Espace sauter ou grimper, souris regarder,
F caméra libre (vol à travers tout, pour visiter), 1 à 9 aller à un lieu,
O les réglages, F1 la liste des touches, P le mode photo, F3 l'heure et le temps, F4 couper le son, molette la distance
de la caméra. En caméra libre : Espace monter, C descendre.

Le livre du roi : I le sac, M la carte, J les quêtes, L les gens, Échap le règne (marque-pages, réglages, quitter), Tab la
dernière page lue. Dans le livre : la même touche ou Échap referment, les flèches et Entrée suffisent sans souris.

Pendant l'histoire : E parler, prendre, fouiller, se cacher, B acheter ou vendre, G tendre la main,
R lever les poings ou dégainer, clic gauche frapper, clic droit parer, G devant un passant poings levés
pour lever l'impôt, N cacher les noms et les repères.

Mode photo : le temps s'arrête, l'interface s'en va. Glisser pour regarder, ZQSD, Espace et C pour se déplacer, molette
pour la focale, Entrée pour la photo (dossier Images, « Angers Anime »), Échap pour sortir. On y choisit la pose du
roi, l'inclinaison, l'heure et le temps, et sur PC le flou de l'arrière-plan. Au téléphone : un doigt regarde, deux
doigts déplacent.

À cheval : E près d'un cheval pour le voler (ou le remonter), E pour mettre pied à terre, Maj pour galoper, Espace
pour sauter. À la manette et dans le casque, ce sont les boutons de la marche : X monte et descend, le stick enfoncé
galope, A saute. Au téléphone : « Voler », « Descendre », « Sauter », et le joystick poussé à fond pour galoper.

Tram, bus et taxis : E devant un poteau ou un distributeur ouvre la fiche de l'arrêt (prochains
passages, tickets, « Attendre »), E à la porte monte, E à bord demande l'arrêt puis descend, B ferme
les yeux jusqu'à l'arrêt suivant. Sans ticket, gare à la contrôleuse. Le taxi se prend en parlant à
Josiane Compteur, à n'importe quelle station.

Manette : stick gauche marcher, stick droit regarder, A sauter, X parler ou prendre, Y caméra libre, croix vers le haut
se mettre en garde, gâchettes frapper et parer, RB lieu suivant, Select le livre du roi, Start le règne. Dans le titre et
dans le livre : la croix choisit, A valide, B referme, LB et RB tournent les pages.

Android : pouce gauche = joystick (à fond pour courir), glisser ailleurs = regarder. Sous le pouce
droit, « Sauter » (« Grimper » devant un mur, « Lâcher » une fois accroché) et « Action », qui s'allume et dit ce qu'on peut faire (« Parler », « Monter »…).
Poings levés, « Action » devient « Frapper » et « Parer » apparaît. En haut à droite, cinq dessins : se battre, le sac,
la carte, les quêtes, et le règne (marque-pages, réglages, photo, « Flâner… » pour visiter). Dans un dialogue,
toucher l'écran fait avancer. Le bouton Retour du téléphone referme ce qui est ouvert, et deux
Retours de suite quittent le jeu.

Casque : stick gauche marcher (enfoncé : courir), stick droit tourner (enfoncé : se recentrer), A sauter, grimper, valider,
B retour ou lâcher prise, X parler ou prendre, Y le livre du roi, bouton Menu le règne. Gâchette droite : ce que propose la rue,
ou frapper poings levés ; gâchette gauche : parer. Poignée droite : se mettre en garde ; poignée gauche : acheter, mendier,
fermer les yeux dans le tram. Devant un écran, la main pointe, la gâchette clique, le stick droit fait défiler et les poignées
tournent les pages. On se bat aussi pour de vrai : un grand geste du bras frappe, les deux mains devant le visage parent.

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
avant d'installer une nouvelle version, il faut désinstaller l'ancienne, ce qui efface les
règnes. S'ils sont aussi sur le PC, ils reviennent en refaisant connaissance au pigeonnier.
Sinon, pour en garder un : Menu, « Grimoire… », copier le texte, l'envoyer quelque part,
puis le recoller dans les archives de l'écran-titre. L'APK Android demande l'accès au réseau
pour le seul pigeonnier : il ne parle qu'aux appareils de la maison. Il ne demande la position qu'à qui choisit
de marcher « Dehors », et ne l'envoie nulle part. Aucune clé ne doit être ajoutée à ce dépôt, qui est public. Le numéro de version est dans `project.godot` (`config/version`).
On le lit en bas de l'écran-titre et du menu du règne.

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

La carte est faite de morceaux, décrits dans `outils/etendue.py` : le centre, le sud, et l'ouest depuis la v56. Un morceau
se fabrique avec les mêmes outils, en disant lequel (`ANGERS_ZONE=ouest python3 outils/fabriquer_sud.py …`), et s'ajoute
sans rien changer aux autres : `outils/relief/ouvrir_le_centre.py` et `coudre_les_sols.py` font le raccord.

Entre les deux, `outils/ign/` remet les bâtiments, les arbres et les jardins au plus près du réel, et
`outils/commerces/` y pose les boutiques et les terrasses. L'ordre des étapes est écrit en tête de chaque outil.

`outils/carte/` peint la carte du livre (`donnees/carte.bin`) et prépare les rues que suit la pelote
(`donnees/rues.bin`) ; `verifier_rues.gd` les parcourt dans le jeu contre les vrais murs.

## Organisation

```
project.godot          réglages (Forward+ sur PC, Compatibility sur Android et Quest, Jolt, OpenXR)
export_presets.cfg     les 4 préréglages d'export
scenes/principal.tscn  scène de départ
scripts/principal.gd   ciel, soleil, choix casque ou écran, commandes
scripts/constructeur_ville.gd  fabrique la ville et ses collisions
scripts/relief.gd      la hauteur du sol partout, le terrain solide et l'horizon (donnees/relief.bin)
scripts/secteurs.gd    les quartiers du sud et de l'ouest, bâtis autour du roi (donnees/sud.bin, ouest.bin)
scripts/maillage.gd    outils de fabrication des formes (boîtes, boules, cylindres)
scripts/mobilier.gd    mobilier urbain, cheminées, buissons, fleurs
scripts/vie.gd         tram, voitures, passants, pigeons
scripts/qualite.gd     les 4 niveaux de qualité, les options une à une, le confort
scripts/accueil.gd     l'écran-titre ; scripts/logo.gd : le titre qui déraille ; scripts/chargement.gd : l'attente
scripts/parties.gd     les six règnes, leurs marque-pages, le grimoire ; scripts/archives.gd : où on les choisit
scripts/colombier.gd   la même partie sur plusieurs appareils : lien.gd, cachet.gd (parler) ; coffre.gd, suites.gd, carnet.gd (ranger)
scripts/page_pigeonnier.gd  la page où l'on fait connaissance ; veille.gd : le règne est parti ailleurs ; textes dans donnees/colombier.json
scripts/menu_roi.gd    le livre du roi ; page_sac.gd, page_carte.gd, page_quetes.gd, page_gens.gd, page_regne.gd : ses pages
scripts/toile.gd       les portraits et leurs fils, dans la page des gens ; scripts/medaillons.gd : les portraits
scripts/carte.gd       la carte en relief ; scripts/carte_noms.gd : les noms et les repères écrits dessus
scripts/chemin.gd      aller à pied par les rues (donnees/rues.bin) ; scripts/guide.gd : la pelote de fil d'or
scripts/promenade.gd   les pas du joueur mènent le roi : satellite.gd (GPS), podometre.gd, boussole.gd, poche.gd ; page_promenade.gd
scripts/tresors.gd     les chasses au trésor et La Serrure ; scripts/cadran.gd : froid, tiède, brûlant ; textes dans donnees/tresors.json
scripts/garde_robe.gd  les habits du roi ; scripts/mannequin.gd : le roi en pied dans son livre
scripts/chronique.gd   ce que le roi fait sans y penser, compté en silence, et son surnom
scripts/drolerie.gd    les bêtes du bord des pages ; scripts/papeterie.gd : boutons, textes et colonnes du livre
scripts/options.gd     le menu « Réglages » ; scripts/photo.gd : le mode photo
scripts/apparence.gd   l'habit de l'interface (parchemin, plaques, icônes) ; interface/theme.tres et ses images
scripts/joueur.gd      le roi : marcher, sauter, caméra libre (PC, Android)
scripts/escalade.gd    grimper, se hisser, franchir, tourner un coin, tomber ; le souffle
scripts/sommets.gd     les dix sommets (textes dans donnees/histoire.json) ; scripts/domaine.gd : les deux tours à pied
scripts/histoire.gd    quêtes, dialogues, touche E ; textes dans donnees/histoire.json
scripts/cerveau.gd     la mémoire d'un habitant ; scripts/rumeur.gd : ce que la ville se raconte (donnees/causeries.json)
scripts/causerie.gd    une conversation, composée au fil des réponses ; scripts/habitants.gd : qui l'on croise, et où
scripts/repliques.gd   tirer une phrase sans jamais redire la même ; textes des habitants dans donnees/gens.json
scripts/coins.gd       le décor de ceux qui ont leur place : port, tente, baraque à frites, kiosque ; scripts/peche.gd : la pêche à la ligne
scripts/ecurie.gd      la section équestre de la caserne : manège, chevaux à voler, planton ; scripts/cheval.gd : un cheval ; réglages dans donnees/chevaux.json
scripts/emprises.gd    les terrains que le jeu bâtit lui-même : ni arbre ni buisson de la carte n'y pousse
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
scripts/interieurs.gd  les cinquante et une salles (salles/) ; scripts/spectacle.gd : le public du théâtre
scripts/visites.gd     les vingt monuments que l'on visite, et ce que le roi y dit ; textes dans donnees/monuments.json
scripts/logis.gd       les invitations ; scripts/soiree.gd : une soirée ; scripts/services.gd, petit_jeu.gd : ce qu'on y fait
scripts/squats.gd      les dix maisons à ouvrir ; masures.gd : leurs façades ; chambre.gd, amenager.gd, curio.gd : dedans
scripts/trouvailles.gd les objets laissés dans les rues ; scripts/portage.gd : le roi qui les porte ; textes dans donnees/squats.json
scripts/dessous.gd     le dessous de la ville ; tampons.gd : les plaques ; morceaux.gd : galeries et salles autour du roi
scripts/royaume.gd     l'histoire d'en dessous ; cour.gd : ses habitants ; nacelle.gd : la baignoire ; textes dans donnees/dessous.json
scripts/fonds.gd       les ardoisières : l'histoire ; mineurs.gd : les gens ; draisine.gd, bassicot.gd, barque.gd : s'y déplacer
scripts/jeu_ardoise.gd fendre ; jeu_fil.gd : la soupe sur le fil ; finale.gd : l'éponge et le soleil ; lac.gd : l'eau
scripts/sentiers.gd    les trajets sous terre ; periscope.gd, silure.gd, train_fantome.gd, jeu_boule.gd : ce qu'on y trouve
scripts/souvenirs.gd   les vrais souvenirs du roi, et leurs aiguilles d'or ; broderie.gd : la bande qui se brode ; tapisserie.gd : dans le livre
scripts/maison_adam.gd la Maison d'Adam ; bois_vivant.gd : une sculpture qui parle ; maison_bavarde.gd : la quête 5 ; souvenir_maison.gd : sa fin
scripts/orgue.gd       la quête 6 à la cathédrale ; console_orgue.gd et portee_orgue.gd : le petit orgue ; reclames.gd ; brodeuse.gd ; scene_brodeuse.gd
scripts/ligne_z.gd     la quête 7 et le Tram Z à quai ; pupitre_z.gd : son pupitre ; voyage_z.gd : les siècles aux fenêtres
scripts/piquet.gd      la quête 8 et le pont occupé ; nuee.gd : la foule des pigeons ; table_syndicat.gd, roucoulade.gd : ses deux jeux
scripts/verrieres.gd   les vitraux d'une salle, et leurs couleurs sur le sol
scripts/cinematique.gd le prologue ; scripts/fils.gd : fils d'or, cocon, portail et ce qui y tient encore, colonnes de repère
scripts/effets.gd      signes au-dessus des têtes, contrat, sceau de cire ; scripts/case_manga.gd : les cases
scripts/decors_quetes.gd  le guichet des anomalies et le studio de Clovis
scripts/pluie.gd       la pluie ; scripts/parapluie.gd : ceux des passants ; scripts/tram_z.gd : le tram fantôme
scripts/plan.gd        chemins de la police au centre (donnees/plan_pietons.json)
scripts/sons.gd        musique, bruitages, pas, portes et voix
scripts/maestro.gd     le maître de musique : quel air, où, quand, et quand se taire ; scripts/paysage.gd : ce qu'on entend de la ville
scripts/casque.gd      le casque vu du reste du jeu ; scripts/monture.gd : ce qui le porte (scenes/casque.tscn), les yeux et les mains
scripts/ecran_flottant.gd  la vitre et la toile où s'affiche le jeu ; scripts/boutons_casque.gd : les deux manettes ; gantelet.gd : les mains
scripts/petite_salle.gd    le Petit Théâtre du Roi ; scripts/joueur_vr.gd ne sert plus et peut être supprimé
scripts/commandes_tactiles.gd  joystick et boutons du téléphone
scripts/monuments.gd   cathédrale, théâtre, château ; scripts/devantures.gd : les portes où l'on entre
scripts/vitrines.gd    les devantures des boutiques, une par vrai commerce (planches textures/enseignes.png, etalages.png)
scripts/arbres.gd      arbres et buissons ; scripts/herbe.gd : herbe et feuilles ; scripts/plaques.gd : noms des rues
scripts/lampes.gd      la nuit, les réverbères proches éclairent vraiment (PC) ; scripts/ombres.gd : ombres peintes (Quest)
shaders/               toon et ses variantes, personnages, salles, véhicules, contours, eau, ciel, pluie, halos, fils
salles/                les cinquante et une salles, et les objets des squats : forme, lumière peinte et fiche (outils/blender puis outils/salles)
souvenirs/             les vingt-cinq broderies et la toile de lin (outils/souvenirs) ; textes, places et sources dans donnees/souvenirs.json
dessous/               galeries, regards et salles du dessous, avec leur lumière peinte, et leurs objets (outils/dessous)
donnees/angers_centre.json     la ville (générée depuis OpenStreetMap et l'IGN)
donnees/*.bin          relief, quartiers du sud et de l'ouest, rives, arbres, pelouses, plaques (lus par scripts/paquet.gd)
outils/                téléchargement et conversion des données, export
outils/plan/           plan des piétons : à refaire si des murs changent
outils/blender/        personnages, gestes, véhicules, salles, meubles et décors de quête, tous fabriqués par programme
outils/interface/      dessine les images de l'interface, les icônes, les objets du sac, les bêtes des marges, les signes et le sceau
outils/carte/          la carte peinte et le réseau des rues à pied ; à refaire si les rues ou les murs changent
outils/gens/           les habitants : leurs textes, leurs soirées, le compilateur, la toile des portraits
outils/squats/         les dix maisons, les quarante et un objets et les récompenses des chasses : textes, réglages, vignettes
outils/tresors/        les énigmes, les questions et les lieux des chasses au trésor, et leurs sources
outils/monuments/      les vingt monuments visités : d'où viennent leurs plans, leurs cotes, ce qui est vrai et ce qui est inventé
outils/souvenirs/      les broderies des souvenirs du roi, et la source de chaque épisode
outils/dessous/        le dessous : réseau, textes, plan, photos, et ses sources
outils/musique/        les airs : partitions, instruments, mélange ; outils/sons/ : les bruits, et la carte de ce qu'on entend
outils/voix/           fabrication des voix, puis écoute automatique pour vérifier qu'on les comprend
outils/relief/         le terrain, puis la ville posée dessus
outils/ign/            plan, relevé laser et photo de l'IGN : bâtiments, toits, arbres, murs et haies, champs
outils/commerces/      les vrais commerces, leur métier, leur façade, leurs noms inventés, les étalages, les terrasses
outils/eau/, arbres/, plaques/, enseignes/, ciel/   ce qui fabrique rives, arbres et pelouses, plaques, enseignes, nuages
outils/ajouter_secteur.py  ajoute un quartier à la ville ; outils/transports/ : lignes et arrêts
tests/                 tests automatiques : collisions (--murs-seuls, --interieurs-seuls), histoire
                       (--histoire-seule), délits (--delits-seuls), transports (--transports-seuls),
                       téléphone (--tactile-seul : tout le jeu au doigt), quartiers du sud (--sud-seul) et de l'ouest (--ouest-seul),
                       escalade (--escalade-seule), réglages, photo, pluie et effets (--image-seule), livre du roi,
                       règnes et pelote (--menus-seuls), pigeonnier (--pigeons-seuls), habitants et mémoire (--gens-seuls), pêche et boutiques des rues
                       (--peche-seule), chevaux de la caserne (--chevaux-seuls), monuments (--monuments-seuls), Maison d'Adam et quête 5
                       (--adam-seul), souvenirs du roi (--souvenirs-seuls), soirées (--logis-seuls),
                       squats (--squats-seuls), dessous (--dessous-seul), ardoisières (--fonds-seuls), casque (--casque-seul ;
                       --casque ajouté à un autre essai le joue dans un faux casque), promenade et trésors
                       (--promenade-seule : un faux GPS et de fausses secousses), musique et bruits (--sons-seuls) ; outils/exporter.sh
                       les lance sur GitHub avant l'export
```

Données © contributeurs OpenStreetMap, licence ODbL. Bâtiments, arbres, champs et relief : IGN (BD TOPO, LiDAR HD, BD ORTHO,
RPG, RGE ALTI), Licence Ouverte 2.0, altitudes par les tuiles Mapterhorn. Adresses : Base Adresse Nationale, Licence
Ouverte 2.0. Emplacement et métier des commerces : Overture Maps Foundation, Places (CDLA-Permissive 2.0 et
Apache 2.0) ; aucun nom n'en est repris. Polices : voir `polices/CREDITS.txt` et `interface/*-OFL.txt`. Sons et voix : voir `sons/CREDITS.txt`. Godot © Juan Linietsky,
Ariel Manzur et contributeurs, licence MIT.
