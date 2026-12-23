"""Ce qu'on lit et ce que dit le roi dans chaque lieu du dessous (outils/dessous/textes.py en fait donnees/dessous.json).

`nom` : pour le plan et la sauvegarde. `arrivee` : la première fois. `points` : [verbe, phrases]. Chaque phrase ne sert qu'une
fois ; quand tout est dit, la chose se tait, sauf si elle a un effet (scripts/royaume.gd, EFFETS). Une ligne « René : « … » »
est dite par sa voix. Les faits viennent des sources de SOURCES.md ; les bêtises, non."""

LIEUX = {
    # --- Les regards ------------------------------------------------------------------------------------------------------
    "roi": {"nom": "Regard du Roi-René", "arrivee": "Sous la statue, le même vent que dans une bouteille vide.\nRené : « Je suis donc sous moi-même. C'est une première. »"},
    "toussaint": {"nom": "Regard de la rue Toussaint", "arrivee": "Rue Toussaint, mais par en dessous. Les talons des passants font tic, tic, tic."},
    "freppel": {"nom": "Regard de la place Freppel", "arrivee": "Sous la place Freppel. Au-dessus, la cathédrale pèse de tout son poids et ne s'excuse pas.",
                "points": {"vanne": ["tourner la vanne", []]}},
    "oisellerie": {"nom": "Regard de l'Oisellerie", "arrivee": "L'Oisellerie. Pas un oiseau. Trois galeries, et un choix à faire."},
    "ralliement": {"nom": "Regard du Ralliement", "arrivee": "Sous le Ralliement, la ville bourdonne comme une ruche à qui l'on aurait donné un tramway."},
    "baudriere": {"nom": "La cour des rats", "arrivee": "Des portes de bouchon, des fenêtres allumées, des chaussettes qui sèchent. C'est une ville. Et elle s'est tue d'un seul coup."},
    "poissonnerie": {"nom": "Regard de la Poissonnerie", "arrivee": "La Poissonnerie. Le poisson est parti depuis longtemps. L'idée du poisson est restée."},
    "port": {"nom": "Le Port-Ligny d'en dessous", "arrivee": "Le Port-Ligny d'en dessous. Derrière la grille, la Maine respire."},
    "carmes": {"nom": "Regard des Carmes", "arrivee": "On est passé sous la rivière sans se mouiller les pieds.\nRené : « Moïse faisait plus de bruit pour le même résultat. »"},
    "beaurepaire": {"nom": "Regard de Beaurepaire", "arrivee": "Beaurepaire. Ici, même le silence a de la mousse."},
    "laiterie": {"nom": "Regard de la Laiterie", "arrivee": "Sous la place de la Laiterie. Quelqu'un, il y a longtemps, a compté les litres sur le mur."},
    "academie": {"nom": "Regard de l'Académie", "arrivee": "L'Académie. Les tuyaux sont rangés par taille. On sent que des élèves regardent.",
                 "points": {"vanne": ["tourner la vanne", []]}},
    "marceau": {"nom": "Regard de la rue Marceau", "arrivee": "Rue Marceau. À droite, la ville d'aujourd'hui. Derrière la brique, celle d'il y a dix-huit siècles."},
    "gare": {"nom": "Regard de la Gare", "arrivee": "La gare est juste au-dessus. On entend une valise à roulettes hésiter."},

    # --- Sous la cathédrale -------------------------------------------------------------------------------------------------------
    "caveau": {"nom": "Le caveau du roi", "arrivee": "Sous le choeur de la cathédrale. Pas un écriteau, pas un nom. Quelqu'un a pourtant laissé une couronne.",
               "points": {
                   "tombe": ["s'approcher de la tombe", ["La pierre est froide. Le roi pose la main dessus, puis l'enlève. On ne réveille pas quelqu'un qui dort si bien.", "La couronne de pierre n'a pas pris la poussière. Quelqu'un passe. Personne n'a jamais su qui."]],
                   "livre_d_or": ["ouvrir le livre d'or", []]}},
    # --- Sous le Ralliement --------------------------------------------------------------------------------------------------------
    "crypte": {"nom": "La crypte Saint-René", "arrivee": "Il y avait une église, ici, avant la place. On l'a rasée. On a oublié de prévenir la cave.",
               "points": {
                   "fosses": ["regarder les deux fosses", ["Deux fosses, côte à côte. Dans l'une, dit-on, l'enfant René est resté sept ans. Puis saint Maurille l'a réveillé, et il est devenu évêque.\nRené : « Sept ans seulement ? Amateur. »",
                                                           "René, « re-né » : né deux fois. C'est de là que vient le prénom.\nRené : « Moi, j'en suis à trois. Je commence à prendre le coup. »"]],
                   "autel": ["regarder l'autel", ["Un autel sans église. Il a gardé la pose.", "Quelqu'un y a posé un ticket de tramway. C'est peut-être une offrande. C'est peut-être un oubli."]],
                   "sarcophage": ["lire le sarcophage", ["Le couvercle est de travers. L'occupant est sorti par le haut, ou par le musée.", "Une inscription, usée. On lit « ICI ». La suite est partie avec le propriétaire."]]}},
    # --- L'abri -------------------------------------------------------------------------------------------------------------------------
    "abri": {"nom": "L'abri de 1943", "arrivee": "Un abri, creusé dans les caves en 1943. Les bancs sont encore en rang. On baisse la voix sans savoir pourquoi.",
             "points": {
                 "tableau": ["lire le tableau", ["« Gardez votre calme. Gardez votre place. Gardez vos enfants près de vous. »\nDessous, à la craie, d'une autre main : « Gardez-moi du gâteau. »"]],
                 "dessins": ["regarder les dessins", ["Des dessins d'enfants, sur le mur. Une maison, un soleil, un chat. Le soleil est très grand. On l'attendait.", "Un bonhomme se tient tout droit, une couronne sur la tête. Il a l'air de monter la garde.\nRené : « Bien. Très bien, petit. »"]],
                 "tsf": ["allumer le poste", []],
                 "accordeon": ["regarder l'accordéon", ["L'accordéon a gardé un peu d'air de l'époque. Le roi n'appuie pas. Cet air-là n'est pas à lui."]]}},
    # --- Le château -----------------------------------------------------------------------------------------------------------------------------
    "casemate": {"nom": "La casemate", "arrivee": "Deux casemates pour les canons, au seizième siècle. Le canon est resté. Les prisonniers aussi, un moment.",
                 "points": {
                     "canon": ["inspecter le canon", ["Le canon vise un mur. Le mur a l'air de s'y être fait.\nRené : « Il ne pleuvra jamais, sur celui-là. C'est le plus heureux des canons. »", "Dans la gueule du canon, un nid, et dans le nid, une chaussette. La cour de Grignote a des résidences secondaires."]],
                     "graffitis": ["lire les graffitis", ["Des bateaux, des croix, des bâtons par paquets de cinq. Un prisonnier a compté les jours, puis il a compté autre chose.", "« Jean fut ici, bien malgré lui. » C'est gravé très proprement. Il avait le temps.", "Un visage de profil, avec un gros nez. Dessous : « le geôlier ». On comprend qu'il soit resté longtemps."]],
                     "chaines": ["secouer les chaînes", ["Les chaînes sonnent. Quelque part, un rat applaudit.", "René : « Un duc m'a gardé en prison des années, à Dijon. J'y ai appris à peindre. Je ne recommande pas l'école. »"]]}},
    "cairn": {"nom": "Le grand cairn", "arrivee": "Sous la cour du château, un tombeau de pierres sèches. Il avait déjà trois mille ans quand Rome n'était qu'un troupeau.\nRené : « Et moi qui me croyais ancien. »",
              "points": {
                  "pierre": ["toucher la grande pierre", ["Le caillou est tiède d'un côté. Il se souvient peut-être du soleil. Il se souvient de tout, il a eu le temps.", "Des vagues, des crosses, des spirales. Personne ne sait plus lire ça. La pierre, elle, continue de le dire."]],
                  "chambre_1": ["entrer dans la première chambre", ["Une spirale. On la suit des yeux, on arrive au milieu, et l'on ne sait plus ce qu'on cherchait."]],
                  "chambre_2": ["entrer dans la deuxième chambre", ["Une jarre cassée en trois. Quelqu'un l'a recollée, il y a six mille ans, puis il est allé se laver les mains."]],
                  "chambre_3": ["entrer dans la troisième chambre", ["Un soleil d'ocre. L'artiste a laissé son pouce dans un rayon.\nRené : « On signe comme on peut. »"]],
                  "chambre_4": ["entrer dans la dernière chambre", ["Il fait très noir et très calme. C'était fait pour ça."]]}},
    "puits": {"nom": "Le puits du Bout-du-Monde", "arrivee": "Un escalier s'enroule autour d'un puits. En haut, un rond de ciel. En bas, le même, mais mouillé.",
              "points": {
                  "vanne": ["tourner la vanne", []],
                  "eau": ["crier dans le puits", []],
                  "banc": ["s'asseoir au bord de l'eau", []]}},
    # --- Sous la Maine -----------------------------------------------------------------------------------------------------------------------------
    "hublot": {"nom": "Le salon aux hublots", "arrivee": "Un salon de velours, sous la Maine. Six hublots, un périscope, et la rivière qui regarde.",
               "points": {
                   "vitre": ["toquer à la vitre", []],
                   "periscope": ["regarder dans le périscope", []],
                   "scaphandre": ["saluer le scaphandre", ["Le scaphandre tend la main. Le roi la serre. Elle reste dans la sienne un peu trop longtemps.", "René : « Une armure pour se battre contre l'eau. Et qui a gagné ? »", "Il y a une moule dans la botte gauche. Elle a payé son loyer jusqu'en 1931."]],
                   "banquette": ["s'asseoir", []]}},
    # --- La Doutre ---------------------------------------------------------------------------------------------------------------------------------------
    "ronceray": {"nom": "La crypte du Ronceray", "arrivee": "La crypte de l'abbaye. Une ronce est entrée par la fenêtre il y a mille ans. On l'a laissée faire.",
                 "points": {
                     "statue": ["saluer la statue", ["On raconte qu'on trouva la statue dans un buisson de ronces, et que les ronces revenaient chaque nuit. On a fini par donner leur nom à l'abbaye."]],
                     "ronces": ["toucher les ronces", ["La ronce s'accroche à la manche, juste assez pour qu'on se retourne.\nRené : « Pardon, madame. »", "Trois fleurs, en plein hiver, sous terre. La ronce n'a pas lu le calendrier."]],
                     "chapiteau": ["détailler un chapiteau", ["Un monstre avale un autre monstre, qui n'a pas l'air surpris. Mille ans que ça dure.", "Des feuilles, des oiseaux, et un petit bonhomme qui tient le plafond. Il n'a jamais demandé à être relevé."]]}},
    "caves": {"nom": "Les caves de la Confrérie", "arrivee": "Des voûtes, des foudres, une odeur de dimanche. Quelqu'un, au fond, parle à un tonneau.",
              "points": {
                  "foudre": ["écouter le foudre", ["On colle l'oreille. Ça chante, là-dedans. Une seule note, mais très longue."]],
                  "boules": ["lancer une boule de fort", []],
                  "pressoir": ["pousser le pressoir", ["Le pressoir fait un quart de tour, soupire, et rend une goutte. Il en était à la récolte de 1911."]],
                  "table": ["s'asseoir à la table", []]}},
    # --- Les Romains ------------------------------------------------------------------------------------------------------------------------------------------
    "thermes": {"nom": "Les thermes de Juliomagus", "arrivee": "Des colonnes, de la mosaïque, de l'eau tiède. Rome est partie en laissant le chauffage.",
                "points": {
                    "bassin": ["prendre un bain", []],
                    "hypocauste": ["regarder sous le sol", ["Des piles de briques, et de l'air chaud qui passe entre elles. Le chauffage par le sol, dix-huit siècles avant la réclame.\nRené : « J'ai eu froid toute ma vie dans mes châteaux. Personne ne m'a rien dit. »"]],
                    "banc": ["s'asseoir", []]}},
    "mithra": {"nom": "Le temple de Mithra", "arrivee": "Une petite salle enterrée, deux banquettes, un dieu qui tue un taureau. Et une lampe allumée. Il y a donc quelqu'un.",
               "points": {
                   "relief": ["regarder le relief", ["Le dieu, le taureau, le chien, le serpent, le scorpion. Tout le monde tire de son côté, et le corbeau regarde.", "On a retrouvé un temple comme celui-ci à Angers, sous un chantier. Il avait même gardé le nom d'un esclave qui remerciait : Pylades."]],
                   "autel": ["lire l'autel", ["« Au dieu invaincu Mithra. » Suivent un nom, un merci, et une faute d'orthographe. Elle a mille huit cents ans, elle est classée."]]}},
    # --- La gare --------------------------------------------------------------------------------------------------------------------------------------------------
    "necropole": {"nom": "La nécropole de la gare", "arrivee": "Sous les quais, une nécropole romaine. On marche sur la passerelle, sans courir. Même les trains ralentissent.",
                  "points": {
                      "panneau": ["lire le panneau", ["176 tombes, du deuxième au cinquième siècle. Des cercueils de plomb, et quatre femmes venues de très loin, avec leurs broches d'argent. On a pris le temps de les noter une par une."]],
                      "tombes": ["se recueillir", ["Le roi retire sa couronne, un instant. Entre morts, on se salue.", "Une pièce est restée dans une main, pour payer le passage. Le passeur n'est pas venu. Le train de 8 h 12, si."]]}},
    "tunnel": {"nom": "Le terminus oublié", "arrivee": "Un petit tunnel, une petite voie, une petite voiture. Le Petit Anjou s'est arrêté là, et n'a prévenu que les rats.",
               "points": {
                   "voiture": ["regarder dans la voiture", ["Voiture-restaurant. Six rats dînent aux chandelles. L'un d'eux tire le rideau.", "Au menu du jour, sur la vitre : « miettes, croûtes, ou miettes de croûtes »."]],
                   "bagages": ["regarder les bagages", ["Une malle, deux valises, une étiquette : « à faire suivre ». On n'a jamais dit où."]],
                   "banc": ["attendre le train", []],
                   "levier": ["abaisser le levier", []]}},
}

# Dans le journal, ce qu'on lit d'un lieu tant que le roi ne l'a pas trouvé.
INDICES = {
    "baudriere": "Une ville de portes en bouchon. On y porte la moustache longue.",
    "port": "Un port sans mer, au bout du plus long égout de la ville.",
    "caveau": "Un roi y dort. Vous le connaissez de très près.",
    "crypte": "Une église, dont une place a gardé la cave.",
    "abri": "On y attendait que les sirènes se taisent.",
    "casemate": "Un canon y surveille une fente depuis quatre siècles.",
    "cairn": "Plus vieux que le château, et mieux bâti.",
    "puits": "Le monde y finit. C'est écrit sur une planche.",
    "hublot": "Un salon avec vue, mais du mauvais côté de la rivière : dedans.",
    "ronceray": "Des ronces, une dame, et une abbaye au-dessus.",
    "caves": "On y boit beaucoup, et l'on n'y voit pas grand-chose.",
    "thermes": "L'eau y est tiède depuis seize siècles. Personne n'a fermé le robinet.",
    "mithra": "Un taureau y passe un mauvais quart d'heure, en pierre.",
    "necropole": "Cent soixante-seize voisins très calmes, sous un quai de gare.",
    "tunnel": "Un petit train y était attendu en 1948. Il n'a pas prévenu.",
}

# Un jeton de Mithra se ramasse : ce qu'on voit.
JETONS = {
    "1": "Un disque de bronze, un corbeau dessus. Il regarde ailleurs, l'air de n'avoir rien picoré.",
    "2": "Pris dans les ronces, un disque de bronze : une lampe allumée. Les épines ont mis du temps à le rendre.",
    "3": "Dans la poussière de la casemate, un glaive gros comme le pouce. C'est le plus petit soldat de la garnison.",
    "4": "Au fond du tombeau, un lion de bronze. Il gardait des pierres. Elles sont toutes là.",
    "5": "Entre deux bouteilles, une faucille et un épi. Quelqu'un l'avait pris pour une capsule.",
    "6": "Au bord de l'eau tiède, un soleil de bronze. Il chauffe le bassin depuis seize siècles sans se plaindre.",
    "7": "Contre la dalle du roi, un disque : un bonnet qui penche. Quelqu'un l'a posé là. On ne saura pas qui.",
}
NOMS_DES_GRADES = {"1": "le Corbeau", "2": "l'Époux", "3": "le Soldat", "4": "le Lion", "5": "le Perse", "6": "le Messager du Soleil", "7": "le Père"}

# Les choses qui ont un effet, et ce qui se dit autour. Le narrateur, sans remise ; après, l'effet suffit.
EFFETS = {
    "vanne_fermee": ["La vanne est rouillée jusqu'au coeur. Elle attend qu'un roi ait une bonne raison.", "Le roi pose la main sur la roue. Elle ne bouge pas. Elle n'a pas reçu d'ordre."],
    "vanne_1": ["La roue résiste, grince, puis se rappelle son métier. Et d'une."],
    "vanne_2": ["Deux tours, un cri de métal, et quelque chose de très lourd s'est mis à couler derrière le mur. Et de deux."],
    "vanne_3": ["Dernière vanne. Au loin, trois fois de suite, la ville a dégluti.\nRené : « Elle a soif. Moi aussi. »"],
    "vanne_ouverte": ["La vanne est ouverte. L'eau s'entraîne."],
    "echo": ["René : « Ohé ! »\nLe puits : « … aîné. »", "René : « Qui est le roi ? »\nLe puits : « … l'autre roi. »", "René : « Vive l'Anjou ! »\nLe puits : « … l'andouille ! »",
             "René : « Y a-t-il quelqu'un ? »\nLe puits : « … revenez demain. »", "René : « Je suis immortel ! »\nLe puits : « … motel ! »", "René : « Isabelle ? »\nLe puits ne répond pas. Puis, très doucement : « … elle est belle. »",
             "René : « Répète après moi ! »\nLe puits : « … après vous. »"],
    "vitre": ["Toc, toc. La rivière s'éclaircit. Puis elle s'assombrit d'un coup, sur six mètres de long.", "Un oeil jaune passe derrière la vitre. Il prend son temps. L'autre oeil suit, beaucoup plus tard.", "Sur l'affiche des poissons, le dernier n'a pas de nom. On a juste écrit « LUI ».\nRené : « Il a une tête de ministre. »"],
    "periscope": ["Dans le périscope, la ville, de très bas. Les ponts, les toits, le château. Tout y est, et tout a l'air plus grand que d'habitude."],
    "tsf": ["Le poste tousse, siffle, cherche. Puis une valse arrive de très loin, avec des années de retard."],
    "boules": ["La boule part à gauche, réfléchit, revient à droite, et s'arrête où elle veut. C'est le règlement.", "La boule de fort n'est pas ronde. C'est la première qui l'avoue.", "Le roi enfile les chaussons, vise, lance. La boule le regarde faire, puis fait autre chose.", "Un point ! Célestin applaudit d'une main, l'autre tient un verre."],
    "boules_mesure": [
        "La boule s'arrête à %d centimètres du maître.",
        "%d centimètres. On a déclaré des guerres pour moins que cela.",
        "À %d centimètres. Le maître n'a pas bronché.",
        "%d centimètres, au tire-bouchon. C'est l'unité officielle de la maison.",
        "Elle hésite, elle penche, elle dort : %d centimètres.",
        "%d centimètres. La boule plaide le vent, dans une cave.",
    ],
    "boules_mieux": [
        "%d centimètres : la meilleure du roi, et la boule n'y est pour rien.",
        "Mieux ! %d centimètres. Quelqu'un l'écrit sur un tonneau.",
        "%d centimètres. Le roi n'a jamais été aussi près de quelque chose.",
        "Record royal : %d centimètres.",
    ],
    "boules_touche": [
        "Elle embrasse le maître. On n'avait pas vu cela dans cette cave depuis 1907.",
        "Contre le maître, tout contre. Le roi salue la foule, qui est un tonneau.",
        "Elle touche. Le maître rougit, mais il est peint comme ça.",
    ],
    "bain": ["L'eau est tiède depuis l'empereur Hadrien. Le roi y laisse seize kilomètres de poussière et un peu de sa dignité, qu'il retrouve propre en sortant.", "On trempe, on flotte, on oublie. Même la couronne fait des ronds."],
    "levier": ["Le levier tombe. Un feu passe au vert, tout au fond. Le quai tremble. Quelque chose arrive. Quelque chose passe. Il n'y avait rien.", "Un sifflet, un souffle, l'odeur du charbon. Trois chapeaux s'envolent, et il n'y a personne dessous.", "Le train de 1948 est à l'heure. C'est bien la seule chose qu'on puisse lui reprocher."],
    "orchestre": ["Deux boîtes de thon, une boîte de sardines, quatre moustaches en mesure. Ils jouent bien. Ils jouent surtout fort."],
    "attente": ["Le roi attend le train. Le train n'attend personne. Ils sont faits pour s'entendre.", "Un courant d'air passe, avec sa valise."],
    "banc": ["Le roi s'assied. Une goutte tombe. Une autre réfléchit."],
    "gras": ["C'est gros, c'est tiède, et ça ronfle. Le doigt du roi s'enfonce. Il ressort seul, heureusement.", "René : « Monsieur, vous êtes dans le passage. »\nLe Gras : « Blorp. »", "Un oeil s'ouvre, fait le tour du roi, et se referme. Le Gras en a vu d'autres, surtout des lingettes.",
             "On distingue une friture, deux cotons-tiges et un ticket de caisse. C'est un autoportrait de la ville."],
}

COMMUNS = {
    "descendre": ["Le roi soulève la plaque, retrousse sa cape, et descend d'un pas de monarque dans quelque chose qui sent la vaisselle.",
                  "Douze barreaux. Au treizième, il n'y a plus de barreau.", "On descend. La ville continue au-dessus, comme si de rien n'était.", "La plaque se referme avec un bruit de casserole royale.",
                  "Un barreau pour la dignité, un barreau pour la cape, un barreau pour rien.", "L'échelle grince en la mineur.", "Il fait noir, il fait frais, il fait chut.", "Quelqu'un, en haut, a dit : « Maman, le monsieur est tombé dans la rue. »",
                  "On entre chez Grignote par le toit. C'est plus poli que par la fenêtre.", "Le ciel devient une pièce de monnaie, puis un point, puis un souvenir.", "Encore un roi qui descend dans l'estime de ses sujets.", "Le froid monte. Le roi descend. Ils se croisent vers le milieu."],
    "remonter": ["La lumière pique. L'air a un goût de tilleul et de pot d'échappement.", "Une tête couronnée sort de la chaussée. Un cycliste fait un détour, et ne pose pas de question.", "Le roi remonte, s'époussette, et salue comme si c'était prévu.",
                 "Douze barreaux dans l'autre sens. La cape arrive une minute plus tard.", "On ressort plus loin, plus sale, et de bien meilleure humeur.", "Le jour. Ou ce qui en tient lieu.", "La plaque se soulève. Un pigeon perd l'équilibre et sa dignité.", "Tiens, il y a toujours une ville.",
                 "Le roi sort de terre. Dans cette ville, c'est presque une habitude.", "Un dernier barreau, un dernier toc contre la plaque, et voilà les nuages."],
    "ouvrir": ["La plaque tenait depuis des années. Un coup d'épaule royal, un autre, et le ciel s'ouvre. Cette plaque-là, désormais, s'ouvrira aussi d'en haut.", "Ça coince, ça râle, ça cède. Une plaque de plus au royaume.", "La plaque saute. Dessous, un roi. Dessus, un vélo, très surpris.",
               "Un grand coup de couronne, et la rue s'ouvre.", "Quelqu'un avait garé un pot de fleurs dessus. Il fleurira un peu plus loin.", "La rouille abandonne. Elle en avait assez, elle aussi."],
    "coincee": ["Une couronne à la craie sur une plaque de fonte. Le roi tire. La plaque s'en moque. Elle ne s'ouvre que d'en dessous.", "Rien à faire. Ça se pousse, ça ne se tire pas.", "La plaque a l'air de réfléchir. Puis non.", "Il faudrait un levier, trois hommes, ou passer par en dessous."],
    "rat": ["Un rat s'arrête, salue, et repart. On a des manières, ici.", "Une petite ombre file au ras du mur, avec une croûte plus grosse qu'elle.", "Deux rats se croisent. L'un cède le passage. C'était l'autre qui avait tort."],
}

# La descente : ce qui se crie en route.
NACELLE = {
    "depart": ["René : « En avant, toute ! Ou en bas. Je ne sais plus. »", "René : « Hardi ! Et que personne n'ouvre l'eau chaude ! »", "René : « J'ai traversé la mer pour moins que ça. »", "René : « Le canard d'abord ! »"],
    "cour": ["Grignote Ier : « Vive moi ! Et un peu lui ! »", "Grignote Ier : « Plus vite, mon cousin, vous éclaboussez au ralenti ! »", "Le chambellan : « Sa Majesté René, par l'eau, de gauche à droite ! »"],
    "bouchon": ["René : « Un bouchon ! Droit devant ! »"],
    "choc": ["Le Gras : « Blorp ? »"],
    "pousse": ["René : « Place, place ! Je livre à domicile ! »"],
    "canard_roi": ["René : « Un des nôtres ! »", "René : « Couronne à couronne ! »", "René : « À moi, cousin ! »"],
    "arrivee": ["Terminus, tout le monde descend. La baignoire, surtout.", "La baignoire s'échoue avec la grâce d'un évier."],
    "gobe": ["Derrière la vitre du salon, sous la Maine, quelqu'un attendait depuis longtemps qu'on lui serve un dessert.", "LUI ferme la bouche. La rivière fait « glop ». Le royaume est débouché."],
    "record": ["%d canards. C'est un nouveau record du royaume.", "%d canards. Les rats lancent leurs chapeaux, et les ramassent aussitôt : ils n'en ont qu'un."],
    "compte": ["%d canards. Le pilote note ça sur une étiquette de camembert.", "%d canards à bord. Ils ont l'air de vouloir recommencer.", "%d canards. Le record tient bon, dans son cadre en capsules."],
}

# Le journal, page « Quêtes » : une ligne par étape.
ETAPES = {
    "inconnu": ["Un parasol rayé s'est ouvert près de la statue, au bord d'un trou.", "Aller voir la dame au parasol."],
    "descente": ["Quelqu'un dessine des couronnes sur les plaques d'égout.", "Descendre, et suivre la rue Toussaint par en dessous, jusqu'à la rue Baudrière."],
    "vannes": ["Le Gras bouche la rue Baudrière. Le roi des rats veut une chasse royale.", "Ouvrir les trois vannes : place Freppel, à l'Académie, au puits du Bout-du-Monde."],
    "baignoire": ["Les trois vannes sont ouvertes. L'eau attend un navire.", "Monter dans la baignoire, au regard du Ralliement."],
    "traite": ["Le Gras n'est plus. Restent les papiers.", "Signer le traité, au Port-Ligny d'en dessous."],
    "fini": ["Le dessus à René, le dessous à Grignote, le milieu à la Régie.", ""],
}
