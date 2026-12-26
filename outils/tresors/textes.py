"""Les chasses au trésor de la vraie ville : énigmes, indices, questions, et tout ce qui se dit en promenade.

Usage, depuis la racine du projet : python3 outils/tresors/textes.py        (écrit donnees/tresors.json)
Puis les voix : python3 outils/voix/fabriquer_voix.py <voix> .

Le joueur se rend pour de bon dans ces endroits. Avant d'ajouter ou de déplacer une étape, lire SOURCES.md : un lieu public,
à pied, loin des voitures, de l'eau et du vide, et rien qui ne soit vrai dans la bouche de Pixel quand il raconte.

Une étape :
    ou         x et z dans la carte du jeu (mètres ; +x : l'est, +z : le sud)
    rayon      à combien de mètres on est arrivé. Large quand le lieu est grand, ou quand une rue passe tout près : le trésor se
               trouve depuis le trottoir
    enigme     le parchemin, lu par René
    indices    deux, de plus en plus clairs, donnés par Pixel
    question   posée par La Serrure ; la première réponse est la bonne, les deux autres ont chacune leur moquerie
    vrai       ce que Pixel raconte du lieu ; chaque fait est dans SOURCES.md
Une chasse a de plus « jour » (seulement tant qu'il fait jour) et « horaires » (un lieu qui ferme).
"""
import json, math, os, re, sys

R, P, S = "René", "Pixel", "La Serrure"

CHASSES = [
    {
        "id": "mail", "nom": "Le maillet du roi", "ou": "Le jardin du Mail", "objet": "maillet", "pieces": 1500, "metres": 310,
        "ouverture": [P, "Trois étapes, trois cents mètres. Même toi, tu peux le faire sans escorte."],
        "fin": [R, "Mon maillet ! Avec lui, j'ai battu mon neveu le roi de France, et un canard. Le canard conteste encore."],
        "etapes": [
            {"id": "david", "nom": "Le sculpteur", "ou": [629, 50], "rayon": 18,
             "enigme": "Trouvez l'homme qui m'a sculpté. On l'a mis en statue à son tour, à deux pas d'un grand jardin. Il ne bouge plus non plus.",
             "indices": ["Il s'appelle David, et son nom de famille, c'est le nom de la ville. Il s'est pas foulé.",
                         "Place de Lorraine. Un monsieur tout en pierre, à l'entrée du jardin du Mail."],
             "question": "Ce monsieur David a fait la grande statue du roi René. Quel était donc son métier ?",
             "reponses": [["Sculpteur"],
                          ["Dompteur d'oies", "Aucune oie ne s'est plainte de lui. Ce n'était pas son métier."],
                          ["Loueur de parapluies", "Un parapluie tient trois hivers. Ses oeuvres à lui tiennent encore."]],
             "vrai": "Ta statue devant le château, c'est lui. Trois mètres vingt, quand même. Il t'a fait plus grand que nature, et t'as pas protesté."},
            {"id": "venus", "nom": "La dame du Midi", "ou": [755, -6], "rayon": 15,
             "enigme": "Une dame sans manteau prend l'air au milieu des fleurs. Elle vient de chez moi, du côté du soleil.",
             "indices": ["Chez toi, du côté du soleil, c'est la Provence. T'étais comte, là-bas. La dame, elle est dans le jardin du Mail.",
                         "Passe la grande fontaine et va vers l'autre bout du jardin. Elle est au milieu d'un massif tout rond."],
             "question": "Cette Vénus porte le nom d'une ville de votre Provence. Laquelle ?",
             "reponses": [["Arles"],
                          ["Bouchemaine", "Bouchemaine a bien des charmes, mais pas celui-là."],
                          ["Venise", "Vénus, Venise. Je vois le raisonnement. Je ne le partage pas."]],
             "vrai": "C'est une copie. La vraie, on l'a sortie de terre à Arles en 1651, sans ses bras. On lui en a refait une paire, et elle est au Louvre."},
            {"id": "kiosque", "nom": "Le palais sans murs", "ou": [777, 29], "rayon": 22,
             "enigme": "Un palais sans murs, où la musique entre et sort comme elle veut. J'y ai laissé mon jeu préféré.",
             "indices": ["Un palais sans murs avec de la musique dedans, moi j'appelle ça un kiosque.",
                         "Toujours dans le jardin du Mail, à deux pas de la dame. Un grand toit sur des poteaux, avec de la dentelle en fer."],
             "question": "Faites-en le tour et comptez les côtés de ce kiosque. Combien ?",
             "reponses": [["Douze"],
                          ["Six", "Vous avez fait la moitié du tour. Terminez."],
                          ["Aucun, il est rond", "Rond ? Et moi, je suis ovale, tant qu'on y est ? Comptez."]],
             "vrai": "Il est là depuis 1877. Et en 1617, ici, on a ouvert un terrain pour jouer au mail. Une boule, un maillet, et on tape. Le jardin a gardé le nom."},
        ],
    },
    {
        "id": "cite", "nom": "La couronne de voyage", "ou": "Autour du château et de la cathédrale", "objet": "couronne_pliante", "pieces": 3000, "metres": 1240,
        "ouverture": [P, "Cinq étapes dans le plus vieux quartier. Ça monte, ça descend, et c'est plein de pavés. Mets pas tes poulaines neuves."],
        "fin": [R, "Ma couronne de voyage ! Pliante, sans joyaux, garantie deux règnes. Je la cherchais depuis Aix."],
        "etapes": [
            {"id": "statue", "nom": "Un homme superbe", "ou": [-172, 146], "rayon": 20,
             "enigme": "Cherchez un homme superbe, bien plus grand que nature, devant un château. Ne cherchez pas plus loin : c'est moi.",
             "indices": ["Devant le château, au milieu de la place. Un grand type en bronze qui te ressemble, en moins fatigué.",
                         "Place Kennedy. Si tu vois dix-sept grosses tours, retourne-toi. T'es pas loin de toi."],
             "question": "Au pied de la statue, il y a du petit monde. Combien de petites figures de bronze ?",
             "reponses": [["Douze"],
                          ["Sept", "Sept, c'est dans un autre conte. Ils partaient travailler en sifflant."],
                          ["Quarante-deux", "Vous avez compté les touristes avec."]],
             "vrai": "Douze figures de l'histoire d'Anjou. Y'a même ta fille Marguerite, celle qui est devenue reine d'Angleterre. Elle te tourne le dos, ça c'est de famille."},
            {"id": "bout_du_monde", "nom": "La fin du monde", "ou": [-207, -4], "rayon": 18,
             "enigme": "Autrefois, le monde s'arrêtait là. Après, il y avait de l'eau, et des gens de la Doutre.",
             "indices": ["C'est une promenade avec un nom de catastrophe. Cherche Bout-du-Monde sur les plaques.",
                         "Remonte le long du château, jusqu'à la terrasse d'où on voit toute la rivière. Et tu restes derrière le muret."],
             "question": "Quelle est donc cette rivière qui empêchait tout le monde d'aller plus loin ?",
             "reponses": [["La Maine"],
                          ["La Loire", "La Loire est plus bas. Elle a pris la sortie suivante."],
                          ["Le Nil", "J'ai vérifié, il n'y a pas de crocodile. Du moins, pas de déclaré."]],
             "vrai": "Le nom est dans les vieux papiers depuis 1669. À la Révolution, ils ont voulu l'appeler place Boston. Ça a pas pris."},
            {"id": "parvis", "nom": "Les arches neuves", "ou": [35, -42], "rayon": 22,
             "enigme": "On m'avait fait là-dedans un tombeau magnifique. Cherchez la plus grande porte de la ville, sous son porche tout neuf.",
             "indices": ["Ton tombeau, il était à la cathédrale. Reste devant, c'est la porte qui compte.",
                         "Sur le parvis, côté grandes marches. On vient de poser une galerie en béton tout neuf devant l'entrée."],
             "question": "Un architecte venu du Japon a posé une galerie devant ce vieux portail. De face, combien d'arches ?",
             "reponses": [["Trois"],
                          ["Une seule", "Vous êtes trop près. Reculez, en regardant derrière vous."],
                          ["Autant que d'évêques", "Personne n'a jamais réussi à compter les évêques. Ils bougent."]],
             "vrai": "C'est Kengo Kuma qui l'a dessinée. Ça a ouvert en avril 2026, pour protéger les vieilles couleurs du portail. Il est plus jeune que mes plumes, ce porche."},
            {"id": "adam", "nom": "La maison qui se montre", "ou": [148, 14], "rayon": 18,
             "enigme": "Une maison de bois, avec plus de monde sur les murs que dedans. Certains se tiennent bien. Pas tous.",
             "indices": ["Derrière la cathédrale. C'est la plus vieille frimeuse du quartier, toute en poutres et en bonshommes.",
                         "Place Sainte-Croix, à l'angle. La maison d'Adam. Elle est toute en bois, et elle le sait."],
             "question": "À l'angle de la maison, taillé dans le bois, il reste un habitant du paradis. Lequel ?",
             "reponses": [["Un arbre"],
                          ["Un serpent", "Le serpent a filé. Il avait des rendez-vous."],
                          ["Un dentiste", "Il n'y a pas de dentiste au paradis. C'est même à cela qu'on le reconnaît."]],
             "vrai": "C'est l'arbre d'Adam et Ève. Eux deux, la Révolution les a décrochés. Et cherche bien : y'a un sculpté qui montre ses fesses à tout le quartier."},
            {"id": "saint_eloi", "nom": "Le visage cassé", "ou": [130, 140], "rayon": 15,
             "enigme": "Un géant a perdu la tête, et la tête a perdu le reste. Elle regarde la place sans rien voir.",
             "indices": ["C'est un visage en bronze, énorme, cassé exprès. Va voir du côté du musée des Beaux-Arts.",
                         "Place Saint-Éloi. Il est posé là, comme si quelqu'un allait repasser le prendre."],
             "question": "De ce grand visage, que reste-t-il ? Dévisagez-le sans gêne, il ne vous rendra pas la pareille.",
             "reponses": [["La bouche, le nez, un regard vide"],
                          ["Les deux oreilles", "Si c'étaient les oreilles, je parlerais moins fort."],
                          ["Un beau chapeau", "Vous confondez avec vous."]],
             "vrai": "Ça s'appelle Per Adriano. C'est Igor Mitoraj qui l'a fait, en 2004, déjà cassé. Nous, on casse un truc, on se fait gronder."},
        ],
    },
    {
        "id": "fontaines", "nom": "Le gobelet du roi", "ou": "Du port Ligny à la place du Pilori", "objet": "gobelet", "pieces": 3000, "metres": 950,
        "ouverture": [P, "Cinq étapes, des fontaines et du bronze. Prends une gourde. Les fontaines, des fois, ça fait semblant."],
        "fin": [R, "Mon gobelet ! J'y ai bu à toutes les fontaines du royaume. Plutôt du vin, mais l'intention y était."],
        "etapes": [
            {"id": "pied_boulet", "nom": "La fontaine à chapeau", "ou": [-43, -166], "rayon": 15,
             "enigme": "Les gens y jetaient leurs ordures, alors on lui a mis un chapeau de pierre. Depuis, elle se tient mieux que mes cousins.",
             "indices": ["Une vieille fontaine avec un dôme. Elle s'appelle Pied-Boulet. Un nom pour marcher lentement.",
                         "Tout en bas de la rue Baudrière. Elle est petite, toute en pierre, avec huit côtés et un dôme."],
             "question": "Levez la tête. Qu'y a-t-il, tout en haut du dôme ?",
             "reponses": [["Une boule et une croix"],
                          ["Un coq", "Le coq, c'est pour les clochers. Elle, elle est restée simple."],
                          ["Un paratonnerre en or", "En or ? On l'aurait volé avant la première foudre."]],
             "vrai": "Y'avait déjà un puits ici en 1227. Le dôme, c'est 1630. Et la boule et la croix, on les a remises en 1989. Elles étaient parties en vacances."},
            {"id": "wallace", "nom": "Les porteuses", "ou": [-81, -223], "rayon": 15,
             "enigme": "Des dames bien élevées portent un toit sur la tête et offrent à boire à tout le monde. Je n'ai jamais eu de cour aussi généreuse.",
             "indices": ["C'est une fontaine comme à Paris, toute en fonte, avec des dames qui se tournent le dos.",
                         "Du côté de la rivière, vers le port Ligny. Elle est bleue. Bleu électrique. Même toi, tu peux pas la rater."],
             "question": "Ces dames tiennent le toit sans se plaindre. Faites le tour : combien sont-elles ?",
             "reponses": [["Quatre"],
                          ["Deux", "À deux, le toit pencherait. Les autres sont derrière."],
                          ["Douze, avec les maris", "Les maris boivent ailleurs. Comptez les dames."]],
             "vrai": "C'est une fontaine Wallace. Elle est ici depuis 1981, et on l'a repeinte en bleu en 2019. Avant, elle était polie, mais discrète."},
            {"id": "trois_amies", "nom": "Les bavardes", "ou": [45, -428], "rayon": 22,
             "enigme": "Elles papotent depuis 1988, et aucune n'a encore fini sa phrase.",
             "indices": ["Des copines en bronze. Elles sont au bout de la rue Thiers, du côté de la rivière.",
                         "Au coin de la rue Thiers et du quai Gambetta. Tu restes sur le trottoir, le tram passe à côté."],
             "question": "Combien d'amies ? Comptez-les discrètement, elles n'aiment pas cela.",
             "reponses": [["Trois"],
                          ["Cinq", "Vous comptez celles qui n'ont pas pu venir."],
                          ["Une seule, qui parle toute seule", "Cela arrive à des gens très bien. Mais ici, non."]],
             "vrai": "Les Trois Amies, de Jean-Pierre Malausséna. On les a déménagées ici en 2011. Elles ont continué à parler pendant tout le trajet."},
            {"id": "dialogue", "nom": "Les perchés", "ou": [301, -265], "rayon": 15,
             "enigme": "Deux personnes ont pris de la hauteur pour être tranquilles. Depuis, personne ne les a contredites.",
             "indices": ["Lève le bec. Ils sont deux, tout en haut d'une colonne, sur une petite place.",
                         "Au bout de la rue Saint-Laud, place Louis-de-Romain."],
             "question": "Que font donc ces deux-là, là-haut, depuis plus de trente ans ?",
             "reponses": [["Ils causent"],
                          ["Ils attendent le tram", "L'arrêt n'est pas là-haut. Et ils auraient déjà écrit une lettre."],
                          ["Ils font la vaisselle", "Sur une colonne, sans évier ? Soyons sérieux."]],
             "vrai": "Ça s'appelle Le Dialogue. Gualtiero Busato, 1993. Deux qui causent en haut d'une colonne, et personne pour leur demander de descendre. Moi, on me chasse."},
            {"id": "pilori", "nom": "La place de la honte", "ou": [467, -297], "rayon": 15,
             "enigme": "Ici, on attachait les filous pour que tout le monde les regarde. Aujourd'hui, on y passe de son plein gré. Les temps changent.",
             "indices": ["Une place avec un nom qui fait mal au cou. Le pilori.",
                         "Place du Pilori. Y'a quelqu'un en bronze qui t'attend, et qui a rien fait de mal."],
             "question": "Les condamnés sont partis. Qui se tient là, maintenant, à leur place ?",
             "reponses": [["Une jeune fille en bronze"],
                          ["Un notaire", "On a dû en exposer un ou deux, remarquez. Mais pas en bronze."],
                          ["Le dernier condamné", "Il a été relâché. Il boude, mais ailleurs."]],
             "vrai": "La jeune fille en ville, de Léopold Kretz. Elle est là depuis 1992. Elle, elle peut partir quand elle veut. Enfin, presque."},
        ],
    },
    {
        "id": "doutre", "nom": "Le tonnelet d'en face", "ou": "La Doutre", "objet": "tonnelet", "pieces": 2000, "metres": 500,
        "ouverture": [P, "Quatre étapes de l'autre côté de l'eau. Doutre, ça veut dire d'outre-Maine. Ils se sont pas fatigués."],
        "fin": [R, "Mon tonnelet ! Il est vide. Je soupçonne tout le monde, et d'abord moi."],
        "etapes": [
            {"id": "pompe", "nom": "Le bras de fer", "ou": [-495, -398], "rayon": 15,
             "enigme": "Pour boire, ici, il fallait saluer longtemps. Cherchez la machine qui vous secouait le bras.",
             "indices": ["Un vieux truc en métal avec un grand levier. Tu montes, tu descends, et l'eau fait ce qu'elle veut.",
                         "Place Grégoire-Bordillon, dans la Doutre. À côté d'un monsieur qui s'arrête aux épaules."],
             "question": "Comment tirait-on l'eau, sur cette place ?",
             "reponses": [["Avec une pompe à bras"],
                          ["Avec une paille", "Une très longue paille, alors."],
                          ["En demandant gentiment", "L'eau de la Doutre n'a jamais été gentille."]],
             "vrai": "Le monsieur à côté, c'est Grégoire Bordillon. Son buste date de 1889, et il a fallu le refaire. Il a jamais aidé personne à pomper."},
            {"id": "tonneliers", "nom": "Les ventres ronds", "ou": [-470, -457], "rayon": 15,
             "enigme": "Des gens y vivaient au milieu de grands ventres ronds, cerclés de fer et souvent pleins. Non, pas mes conseillers.",
             "indices": ["Des ventres de bois, Sire. Cherche la rue des gens qui les fabriquaient.",
                         "Square des Tonneliers. Dans le temps, l'entrée de la rue faisait deux mètres de large. Fallait pas être deux."],
             "question": "Que fabriquait un tonnelier, les jours où il était réveillé ?",
             "reponses": [["Des tonneaux"],
                          ["Du tonnerre", "Pour le tonnerre, c'est l'étage au-dessus."],
                          ["Des tonnes de papiers", "Cela, c'est mon métier à moi."]],
             "vrai": "Au Moyen Âge, c'était la rue des Prêtres. Après, y'a eu les bouchers, et puis un marchand de peaux de lapins. Au nez, on devait pouvoir donner l'heure."},
            {"id": "laiterie", "nom": "La grosse tête", "ou": [-463, -528], "rayon": 18,
             "enigme": "Une place qui sent le lait par son nom, une fontaine, et une tête beaucoup trop grosse pour elle.",
             "indices": ["Du lait, une place. Place de la Laiterie. Je te mâche le travail, là.",
                         "Prends la rue Beaurepaire depuis le pont, jusqu'au bout. Y'a une fontaine, avec l'énorme tête posée dessus."],
             "question": "Cette énorme tête, sur la fontaine, à quel métier la doit-on ?",
             "reponses": [["Un docteur"],
                          ["Un fromager", "Le nom de la place vous égare."],
                          ["Un cracheur d'eau", "Il en a le coffre, mais pas le diplôme."]],
             "vrai": "C'est le docteur Garnier. David d'Angers l'a sculpté géant, comme toi. La fontaine est de 1844. Avant, pour trouver de l'eau propre ici, fallait se lever tôt."},
            {"id": "penitentes", "nom": "La maison des repenties", "ou": [-645, -551], "rayon": 25,
             "enigme": "On y enfermait des dames pour les punir de s'être amusées. La maison est ravissante, ce qui gâchait un peu la punition.",
             "indices": ["Des dames punies, ça s'appelait des pénitentes. Y'a un hôtel à leur nom dans la Doutre. Pas le genre avec petit déjeuner.",
                         "Du côté du boulevard Descazeaux. Cherche le vieux portail en pierre. On reste dehors, c'est pas un musée."],
             "question": "Deux soeurs toutes rondes gardent le portail, une de chaque côté. Que sont-elles ?",
             "reponses": [["Des tourelles"],
                          ["Des cuisinières", "Vous avez faim. Cela se voit."],
                          ["Des citrouilles", "Pas avant minuit. Et il faudrait des souris."]],
             "vrai": "On y a enfermé des femmes à partir de 1640. À la Révolution, la rue des Pénitentes, ils l'ont appelée rue de la Joie. Au moins, quelqu'un a eu de l'humour."},
        ],
    },
    {
        "id": "gare", "nom": "La malle du roi", "ou": "Autour de la gare", "objet": "malle_royale", "pieces": 3000, "metres": 1370,
        "ouverture": [P, "Quatre étapes autour de la gare. Des loups, ta fille, un guerrier et des chevaux. On dirait un de tes dimanches."],
        "fin": [R, "Ma malle ! Naples, Aix, Tarascon, Bar-le-Duc... Elle a plus voyagé que mes soldats, et elle s'est moins plainte."],
        "etapes": [
            {"id": "loups", "nom": "La meute", "ou": [-265, 807], "rayon": 18,
             "enigme": "Derrière la gare, une meute attend au pied d'un arbre. Elle ne vous demandera pas votre billet.",
             "indices": ["Des loups, Sire. En bronze. Enfin, j'espère.",
                         "Place Giffard-Langevin, derrière la gare. Ils sont à côté d'un érable. Et on traverse les rails par les ponts, jamais autrement."],
             "question": "Combien de loups ? Comptez de loin, si vous avez un doute.",
             "reponses": [["Quatre"],
                          ["Sept", "Sept loups, il faudrait aussi des chevreaux. Je n'en vois aucun. Mauvais signe."],
                          ["Zéro, ce sont des caniches", "Allez le leur dire en face."]],
             "vrai": "Ils sont de Roland Cognet, et ils sont là depuis 2021. La place porte le nom d'un monsieur Giffard, qui a légué ses sous à la ville pour faire des statues."},
            {"id": "marguerite", "nom": "La reine d'Angleterre", "ou": [-86, 441], "rayon": 34,
             "enigme": "Elle a régné sur l'Angleterre, et elle a mon nez. Je lui ai tout appris, sauf à gagner.",
             "indices": ["Ta fille, Marguerite. Elle a sa statue sur une place, entre le château et la gare.",
                         "Place de la Visitation. Elle est au milieu des voitures, alors on lui parle depuis le trottoir."],
             "question": "De qui cette reine est-elle la fille ? Réfléchissez, vous le connaissez.",
             "reponses": [["Du roi René"],
                          ["De Jeanne d'Arc", "Jeanne d'Arc n'avait pas que cela à faire."],
                          ["De personne", "C'est ce qu'elle répondait à table."]],
             "vrai": "La statue est de Paul Belmondo, en 1949. Oui, le père de l'acteur. Elle, par contre, elle faisait ses cascades sans doublure."},
            {"id": "guerrier", "nom": "Le géant", "ou": [33, 599], "rayon": 18,
             "enigme": "Un guerrier attend devant la gare, sans armure et sans cheval. Pour une fois, c'est moi qui ai baissé les yeux.",
             "indices": ["Il est en bronze, il est grand, et il vient de bien plus loin que nous.",
                         "Place Bernard-Anquetil, à côté de la gare. Fais gaffe au tram en traversant."],
             "question": "Comment ce guerrier se tient-il ? Prenez votre temps, il a tout le sien.",
             "reponses": [["Debout"],
                          ["Assis", "On le lui a proposé. Il a refusé."],
                          ["Sur les mains", "Ce serait spectaculaire. Et tout à fait inexact."]],
             "vrai": "C'est un Massaï d'Ousmane Sow, un immense sculpteur du Sénégal. Deux mètres quatre-vingts. Même nous, les pigeons, on lui dit pardon."},
            {"id": "haras", "nom": "L'odeur de cheval", "ou": [262, 578], "rayon": 35,
             "enigme": "De beaux messieurs à quatre pattes y vivaient mieux que moi. On leur brossait les cheveux tous les matins.",
             "indices": ["Des messieurs avec une crinière. Pas des chanteurs, des chevaux. Cherche un parc.",
                         "Le parc du Haras, à cinq minutes de la gare. T'es assez grand pour trouver de l'herbe."],
             "question": "Que gardait-on ici, dans ce haras, de 1797 à 1974 ?",
             "reponses": [["Des étalons"],
                          ["Des gens harassés", "Il y en avait. Ils brossaient les autres."],
                          ["Des otaries", "Elles auraient demandé un plus grand bassin."]],
             "vrai": "Napoléon y prenait des chevaux pour ses armées. En 1860, ça faisait soixante étalons en pleine ville. En 1974, ils sont partis au Lion-d'Angers. Ils voulaient un jardin."},
        ],
    },
    {
        "id": "arboretum", "nom": "Le filet à papillons", "ou": "L'arboretum Gaston-Allard", "objet": "filet_papillons", "pieces": 2000, "metres": 350, "jour": True,
        "horaires": [[1, 1, 8, 18], [2, 16, 8, 19], [4, 1, 8, 19.5], [5, 1, 7.5, 20], [9, 16, 8, 19.5], [10, 1, 8, 19], [10, 25, 8, 18]],
        "ouverture": [P, "Quatre étapes dans un jardin plein d'arbres venus de partout. Ça ferme le soir. J'ouvre pas les grilles, moi."],
        "fin": [R, "Un filet à papillons ! Le mien était en or. Les papillons aussi. Je les attrapais à tous les coups."],
        "etapes": [
            {"id": "allard", "nom": "Le planteur", "ou": [1027, 2200], "rayon": 12,
             "enigme": "Cherchez celui qui a planté tout cela. Il n'a gardé pour lui qu'une tête et deux épaules, ce qui est peu commode pour jardiner.",
             "indices": ["Gaston Allard. Tout le jardin porte son nom, et sa tête est dedans.",
                         "Dans l'arboretum, cherche un monsieur coupé aux épaules, avec son nom écrit dessous."],
             "question": "Avant de planter des arbres, ce monsieur courait la campagne avec un filet. Que chassait-il ?",
             "reponses": [["Les papillons"],
                          ["Les mammouths", "Avec un filet ? Il faudrait un très grand manche."],
                          ["Les clients", "Un jardinier ne chasse pas le client. Il l'arrose."]],
             "vrai": "À force de voyager pour ses papillons, il a rapporté des arbres. Deux mille sortes, en 1907. Les papillons, eux, sont repartis."},
            {"id": "danseuse", "nom": "Celle qui ne s'assoit pas", "ou": [996, 2244], "rayon": 14,
             "enigme": "Une dame de bronze répète le même pas depuis des années. Personne n'ose lui dire que le bal est fini.",
             "indices": ["Une danseuse. Une grande. Elle est quelque part entre les arbres.",
                         "À une cinquantaine de mètres du monsieur sans bras. C'est celle qui tient pas en place."],
             "question": "Que fait donc cette grande dame ?",
             "reponses": [["Elle danse"],
                          ["Elle attend le bus", "Avec cette grâce ? On voit que vous ne prenez pas le bus."],
                          ["Elle taille la haie", "Elle n'a pas de sécateur. J'ai regardé, je suis de nature inquiète."]],
             "vrai": "La Grande Danseuse, de François Cacheux. Il a donné vingt-deux bronzes à la ville, en 2000. Y'a presque plus de statues que de jardiniers."},
            {"id": "chef", "nom": "Le gamin à la baguette", "ou": [985, 2280], "rayon": 13,
             "enigme": "Un jeune homme bat la mesure pour les écureuils. Ils n'écoutent rien, comme tous les musiciens que j'ai payés.",
             "indices": ["Un chef d'orchestre. Tout jeune. Forcément, il est pas loin de la danseuse.",
                         "Une quarantaine de mètres après la danseuse. Un gamin qui lève les bras. S'il bouge pour de vrai, c'est pas lui."],
             "question": "Qui ce jeune homme dirige-t-il avec tant de sérieux ?",
             "reponses": [["Un orchestre"],
                          ["La circulation", "Au milieu des arbres ? Ce serait une carrière tranquille."],
                          ["Une entreprise de drainage", "Il a les mains beaucoup trop propres."]],
             "vrai": "Le Jeune Chef d'orchestre. Et son public, c'est sept hectares d'arbres, plantés entre 1863 et 1915. Ils ont eu le temps d'apprendre le morceau."},
            {"id": "musique", "nom": "L'invitée", "ou": [1023, 2268], "rayon": 14,
             "enigme": "Le chef est là, la danseuse est là. Il ne manque plus qu'elle, et l'on ne peut pas commencer sans.",
             "indices": ["Un chef, une danseuse, et pas un bruit. Qu'est-ce qu'il manque, à ton avis ?",
                         "La Musique, tiens. Elle a sa statue, à une quarantaine de mètres du chef d'orchestre."],
             "question": "Comment s'appelle cette statue, qui n'a pourtant jamais fait un bruit ?",
             "reponses": [["La Musique"],
                          ["La Concierge", "La concierge, c'est moi."],
                          ["Le Silence", "Bien tenté. C'est profond, mais c'est faux."]],
             "vrai": "Voilà, l'orchestre est au complet. Les arbres applaudissent que quand y'a du vent, mais ils restent jusqu'à la fin."},
        ],
    },
    {
        "id": "ponts_de_ce", "nom": "La coiffe d'Anjou", "ou": "Les Ponts-de-Cé", "objet": "coiffe", "pieces": 3500, "metres": 1540, "jour": True,
        "ouverture": [P, "Quatre étapes au bord de la Loire. On passe le pont par le trottoir, on reste loin de l'eau, et on fait pas les malins."],
        "fin": [R, "Une coiffe d'Anjou ! Elle ne va pas du tout avec ma couronne. Tant pis pour la couronne."],
        "etapes": [
            {"id": "saint_aubin", "nom": "La halte du roi", "ou": [2148, 4539], "rayon": 28,
             "enigme": "J'y suis passé en 1480, couché, et tout le monde s'est levé. Cherchez l'église où l'on m'a fait cet honneur.",
             "indices": ["T'étais mort, Sire. On ramenait ton corps à Angers, et on l'a posé là en chemin. C'est aux Ponts-de-Cé.",
                         "L'église Saint-Aubin. On reste devant. L'intérieur, tu connais déjà."],
             "question": "Que faisiez-vous donc, dans cette église, en 1480 ?",
             "reponses": [["J'étais exposé"],
                          ["Je cherchais les commodités", "Vous n'aviez plus ce genre de souci."],
                          ["Je vérifiais la charpente", "Sur le dos, les yeux fermés ? Très professionnel."]],
             "vrai": "L'église a été fondée au début du onzième siècle. T'étais pas son premier client, et t'as pas été le dernier."},
            {"id": "donjon", "nom": "Le donjon", "ou": [2282, 5029], "rayon": 28,
             "enigme": "J'ai fait bâtir un donjon pour surveiller le fleuve. Le fleuve n'a rien fait. Le donjon est toujours là.",
             "indices": ["C'est toi qui l'as construit, un peu avant 1450. Il est sur l'île, entre deux bras de la Loire.",
                         "Le château des Ponts-de-Cé. Reste dehors, le trésor est pas à la caisse."],
             "question": "Faites-en le tour des yeux. Combien de côtés a votre donjon ?",
             "reponses": [["Cinq"],
                          ["Quatre, comme tout le monde", "Comme tout le monde ? Vous ? Allons."],
                          ["Autant que de courants d'air", "Alors la réponse serait douze. Et ce n'est pas douze."]],
             "vrai": "Cinq côtés. T'avais sûrement une raison. Maintenant, dedans, y'a un musée avec plus de six cents coiffes. Ça fait beaucoup de têtes qui manquent."},
            {"id": "paume", "nom": "La balle", "ou": [2381, 5121], "rayon": 16,
             "enigme": "On y jouait à la balle avec une main, et l'on trichait avec l'autre. Il en reste un petit parc.",
             "indices": ["Le jeu de paume. L'ancêtre du tennis, sans la télévision. Y'a un parc qui porte ce nom.",
                         "Le parc du Jeu de Paume, tout près du château, vers la rue Georges-Gautier."],
             "question": "À la paume, tout au début, avec quoi tapait-on dans la balle ?",
             "reponses": [["Avec la main"],
                          ["Avec un jambon", "C'est arrivé une fois. On n'en parle plus."],
                          ["Avec le valet", "Le valet ramassait. Il avait sa dignité, et un casque."]],
             "vrai": "Paume, comme la paume de la main. La raquette, c'est venu après, quand les rois ont commencé à avoir mal aux doigts."},
            {"id": "douves", "nom": "Le fossé fleuri", "ou": [2060, 5110], "rayon": 30,
             "enigme": "Mon château avait un fossé pour décourager les visiteurs. On en a fait un jardin. C'est beaucoup moins efficace.",
             "indices": ["Le fossé d'un château, ça s'appelle une douve. Et celle-là, on s'y promène.",
                         "Le jardin des Douves, de l'autre côté du château, vers l'ouest. Tu restes dans le jardin, loin de la Loire."],
             "question": "À quoi servaient ces douves, autrefois ?",
             "reponses": [["À garder les gens dehors"],
                          ["À garder les canards dedans", "Les canards entrent et sortent comme ils veulent. C'est écrit nulle part, mais ils le savent."],
                          ["À rafraîchir le roi", "Un roi ne tombe pas à l'eau. Il l'inspecte."]],
             "vrai": "Un château sans fossé, c'est juste une grosse maison avec des gens inquiets. Maintenant, le fossé, c'est de l'herbe. On attaque plus que le pique-nique."},
        ],
    },
    {
        "id": "murs_erigne", "nom": "L'hippopotame", "ou": "Mûrs-Érigné", "objet": "hippopotame", "pieces": 2500, "metres": 430, "jour": True,
        "ouverture": [P, "Tout au bout de la carte, à Mûrs-Érigné. Trois étapes, et des bêtes qu'on voit pas souvent en Anjou."],
        "fin": [R, "Un hippopotame de bois ! J'ai eu des lions, dans mon château. Celui-ci mange moins, et il ne regarde pas mes invités."],
        "etapes": [
            {"id": "parc", "nom": "Derrière le rempart", "ou": [1483, 7858], "rayon": 30,
             "enigme": "Cette commune porte deux noms. Dans le premier, il y a de quoi se cacher derrière. Commencez par le parc d'un saint.",
             "indices": ["Le saint avec les clés, c'est Pierre. Et son parc, il est à Mûrs-Érigné.",
                         "Le parc Saint-Pierre, près de l'allée des Tilleuls. Des arbres, de l'herbe, et une bosse qui y était pas hier."],
             "question": "Mûrs vient du latin murus. Qu'est-ce que cela voulait dire ?",
             "reponses": [["Un rempart"],
                          ["Un fruit noir", "La mûre se mange. Le rempart, moins. Essayez, vous sentirez la différence."],
                          ["Un chat qui dort", "Un chat qui dort ne vient de nulle part. Il y était déjà."]],
             "vrai": "Mûrs et Érigné, c'était deux communes. Elles se sont mises ensemble en 1790, et elles ont pris le double nom qu'en 1953. Faut pas se précipiter."},
            {"id": "clocher", "nom": "Le collègue aux clés", "ou": [1637, 7807], "rayon": 32,
             "enigme": "Cherchez un clocher, un saint et un trousseau de clés. Ma serrure le tient pour un confrère.",
             "indices": ["Encore Pierre. Après le parc, il lui faut une église.",
                         "L'église Saint-Pierre d'Érigné, à deux cents mètres du parc. On reste devant, on parle doucement."],
             "question": "Ce saint Pierre est de la profession. Que lui voit-on toujours à la main ?",
             "reponses": [["Des clés"],
                          ["Une canne à pêche", "Avant, oui. Il a changé de métier."],
                          ["Un ticket de vestiaire", "Là-haut, on garde son manteau."]],
             "vrai": "Avant de garder les portes, il était pêcheur. Ici, avec la Loire à côté, il doit pas être trop dépaysé."},
            {"id": "jau", "nom": "La ménagerie", "ou": [1734, 7837], "rayon": 40,
             "enigme": "On a trouvé dans un arbre des bêtes plus grosses que l'arbre. Elles ne mangent rien, mais elles prennent leurs aises.",
             "indices": ["Des animaux en bois, dans un parc. Et pas des poules. Des gros.",
                         "Le parc du Jau, juste derrière l'église. Y'a une girafe. À Mûrs-Érigné. Normal."],
             "question": "Laquelle de ces créatures a été sculptée dans ce parc ?",
             "reponses": [["Un hippopotame"],
                          ["Un dahu", "Le terrain est trop plat pour lui."],
                          ["Un percepteur", "On l'entendrait respirer."]],
             "vrai": "Une girafe, un hippopotame, un éléphant, un rhinocéros. C'est Omar Oumarou Sekou, un sculpteur du Niger, qui les a taillés dans du séquoia."},
        ],
    },
]

# Trois par jour, au hasard, à portée de jambes. Des lieux publics où l'on a une bonne raison d'aller de toute façon.
PETITS = [
    ["La tour Saint-Aubin", 177, 174, 20], ["La statue Matin ou Mélancolie", 128, -97, 16], ["Les jeux d'eau du port Ligny", -117, -161, 22],
    ["Le parc Balzac", -1345, 170, 25], ["Le parc du Haras", 262, 578, 30], ["Le square Jean-de-l'Estoile", -425, -477, 18],
    ["Le square de la Petite-Fontaine", -529, -501, 18], ["La place des Justices", 2241, 1941, 25],
    ["Le jardin de la Roseraie", 177, 2264, 25], ["Le parc Claude-Debussy", 2481, 5648, 30], ["L'espace Saint-Maurille", 2249, 6131, 25],
    ["L'église Saint-Maurille", 2365, 6073, 28], ["Le centre Jean-Carmet", 1131, 7596, 28], ["La plage du lac de Maine", -2835, 1298, 25],
]

# --- La Serrure --------------------------------------------------------------------------------------------------------

SERRURE = {
    # La toute première fois ; ensuite, un salut.
    "rencontre": [[S, "Halte. Nom, prénom, siècle."], [R, "René d'Anjou, quinzième. Ouvrez."],
                  [S, "C'est ce qu'ils disent tous. Je garde vos coffres depuis 1471. À chaque chantier, on m'a déplacée. J'ai remis vos énigmes à jour, et personne n'a payé mes heures."],
                  [P, "Une serrure qui parle. À côté, je passe pour un pigeon normal."],
                  [S, "Le règlement est simple. Vous regardez autour de vous, vous répondez à ma question, j'ouvre. Ni pied-de-biche, ni larmes."]],
    "salut": ["Encore vous. J'allais fermer. Remarquez, je suis toujours fermée, c'est mon métier.",
              "Vous n'avez pas de ticket. Approchez quand même.",
              "Ne soufflez pas si près, vous me faites rouiller.",
              "Je vous ai entendu creuser. On aurait dit un sanglier avec de l'éducation.",
              "Enfin. J'ai failli m'ouvrir toute seule, d'ennui.",
              "Essuyez-vous les pieds. C'est un coffre, ici, pas un moulin.",
              "Vous avez marché ? Pour de bon ? Avec les jambes ? Je prends note.",
              "Dossier incomplet, mais visage connu. Passons à la question.",
              "On ne touche pas à la marchandise avant la question.",
              "Je reconnais cette couronne. Elle n'était pas plus droite en 1471.",
              "Bonjour. Je suis une serrure à secret, et je n'ai personne à qui le dire.",
              "Un peu de silence, je vous prie. Ici, c'est un guichet.",
              "Vous arrivez pendant ma pause. Elle dure depuis cinq siècles, elle attendra.",
              "Vous sentez la terre et la bonne volonté. Je préfère la terre."],
    "juste": ["Exact. Cela me fait un petit clic, là, à l'intérieur.",
              "C'est bon. J'ouvre, mais sans enthousiasme.",
              "Juste. Je l'inscris, avec regret.",
              "Bonne réponse. Reculez, ça grince.",
              "Accordé. Lu, tamponné, déverrouillé.",
              "C'est cela même. Vous avez des yeux, on ne l'aurait pas cru.",
              "Correct. Je m'ouvre à vous. N'y voyez rien de personnel.",
              "Oui. Ah, que c'est bon de tourner, après tout ce temps.",
              "Exact. Cinq siècles de suspense, et voilà, c'est fini.",
              "Réponse acceptée. La maison ne donne pas de reçu.",
              "Parfait. Attention au couvercle, il a du caractère.",
              "Bien vu. C'est agaçant, mais bien vu.",
              "Affirmatif. Mon ressort en tremble.",
              "Validé. Prenez votre bien, et laissez-moi le couvercle."],
    "encore": ["Une autre idée ?", "On recommence, avec les yeux cette fois.", "Je n'ai rien entendu. Reprenez.",
               "Il vous reste des réponses. Profitez-en.", "Je note cela dans la colonne des brouillons.", "Prenez l'air, regardez mieux, et revenez-moi."],
    "derniere": ["Il n'en reste qu'une. Faites au moins semblant d'hésiter.", "Une seule réponse encore. Le suspense est insoutenable.",
                 "Allez, la dernière. Dites-la avec conviction."],
    "derogation": ["En travaux ? Fermé ? Couvert de barrières ? Très bien, j'ouvre par dérogation. Ne le répétez pas.",
                   "Endroit inaccessible. Je comprends. Moi aussi, certains jours.",
                   "Force majeure. Je coche la case, et vous me devez une question."],
    # Les huit coffres ouverts : elle rend sa clé.
    "adieu": [[S, "Huit coffres sur huit. Le dossier est clos. Je n'ai plus rien à garder."], [R, "Vous voilà libre. Rouillez en paix."],
              [S, "Libre ? Quelle horreur. Vous n'auriez pas une porte ? Une petite boîte ? Un tiroir ?"],
              [P, "Prends-la chez toi, Sire. Elle ferme rien, mais elle a de la conversation."]],
}

# --- En promenade --------------------------------------------------------------------------------------------------------

PROMENADE = {
    "cherche": ["Je demande aux satellites où on est. Ils réfléchissent. C'est haut, un satellite.",
                "Attends, je cherche. Sors un peu de sous les toits, ça aide.",
                "Le ciel met du temps à répondre. Reste dehors, ça vient."],
    "refuse": ["Ton téléphone veut pas dire où t'es. Faut lui donner la permission, dans ses réglages.",
               "Sans ta position, je vole à l'aveugle. Dis oui au téléphone, ça restera entre nous."],
    "coupe": ["La localisation est éteinte. Rallume-la, je répéterai rien.",
              "Ton téléphone fait la sourde oreille. Faut rallumer la localisation, tout en haut de l'écran."],
    "roule": ["On roule, là. Profite du voyage, le roi se repose. On reprendra à pied.",
              "Trop rapide pour des jambes, ça. On fait une pause jusqu'à l'arrêt.",
              "Un tram, un vélo, un cheval ? Dans tous les cas, range-moi ce téléphone."],
    "a_pied": ["Ah, des vrais pas. On y retourne.",
               "Terminus, tout le monde descend. On reprend la marche.",
               "Voilà, sur tes deux pattes. C'est comme ça qu'on trouve des trésors."],
    "hors_zone": ["Là, on est sortis de la carte. Le royaume s'arrête avant. Reviens vers Angers, je te ferai signe.",
                  "Ma carte va d'Angers à Mûrs-Érigné, et on est plus dessus. Fais demi-tour quand tu veux."],
    "trouve": ["Ça y est, je te vois. Marche, le roi fait pareil.",
               "Trouvé. T'avances, il avance. C'est aussi bête que ça.",
               "C'est bon, on y est. À partir de là, c'est tes jambes qui règnent."],
    "interieur": ["Le roi est resté à l'intérieur. Fais-le sortir, sinon il va s'installer.",
                  "T'as oublié ton roi quelque part. Il est dans un bâtiment, et il touche à tout."],
    "nez": ["Lève le bec un peu. La vraie ville est au-dessus de l'écran.",
            "Regarde où tu mets les pieds. Moi je vole, j'ai pas ce problème.",
            "Range-moi si tu veux, avec le bouton Poche. Je parle aussi bien dans le noir.",
            "Y'a une façade superbe, là, en vrai. Je dis ça, je dis rien.",
            "Pense aux gens d'en face. Tu leur fonces dessus avec beaucoup de dignité.",
            "Un trottoir, ça se regarde. Surtout quand il s'arrête."],
    "laisse": ["Le roi va pas plus loin sans toi. Marche, il suivra.",
               "Il est au bout du fil. Avance d'abord, toi.",
               "Non non, faut marcher pour de bon. C'est tout le principe."],
    "laisse_pas": ["Le pouce, ça compte pas. Fais des pas, même sur place.",
                   "Il attend tes pas. Dans le couloir, autour de la table, il est pas difficile."],
    "mur": ["Il a le nez au mur. Tourne la vue avec le doigt, et repars.",
            "Un mur. Encore un. Change de direction, il osera jamais demander."],
    "poche": ["D'accord, je continue dans le noir. Je te dis où tourner, et ça vibre quand c'est là.",
              "Dans la poche, parfait. Écoute-moi, et regarde la rue.",
              "Éteins tout, garde une oreille. Je guide."],
    "hors_poche": ["Re-bonjour. T'as une mine superbe.", "Ah, la lumière. J'étais bien, moi."],
    "dehors": ["On sort pour de vrai. Mets des chaussures. La couronne, c'est facultatif.",
               "Allez, dehors. Le roi règne par la fenêtre depuis trop longtemps."],
    "partout": ["Je compte tes pas. Un pour toi, un pour lui.",
                "Marche où tu veux, le roi en fait autant. Même en chaussettes."],
    "nuit": ["Il fait nuit. On reste dans les rues éclairées, et on laisse les parcs aux chouettes.",
             "Il fait noir comme dans un coffre. Rues éclairées seulement, promis ?"],
    "jour": ["Celle-là, c'est dans des parcs. La nuit, c'est fermé, ou c'est noir. Reviens quand il fait jour.",
             "Des arbres, le soir, sans lumière ? Non. Même les écureuils sont rentrés."],
    "ferme": ["L'arboretum est fermé à cette heure-ci. Les arbres dorment debout, faut les laisser."],
    "fin": ["Fini pour aujourd'hui. Assieds-toi, t'as mérité une chaise.",
            "On rentre. Tes pieds ont bien travaillé, dis-leur.",
            "Belle balade. T'as vu, les rues, elles continuent même quand on joue pas."],
    # Le fil d'or, à la voix.
    "tout_droit": ["Tout droit.", "Continue tout droit.", "Toujours tout droit, comme un pigeon.", "Droit devant."],
    "gauche": ["À gauche.", "Prends à gauche.", "Là, tu tournes à gauche.", "À gauche, au prochain coin."],
    "droite": ["À droite.", "Prends à droite.", "Là, tu tournes à droite.", "À droite, au prochain coin."],
    "demi_tour": ["Demi-tour. C'est derrière.", "Fais demi-tour, on l'a dépassé.", "Non, dans l'autre sens."],
    "presque": ["Encore quelques mètres.", "On y est presque.", "C'est là, tout près. Ouvre l'oeil."],
    # Le thermomètre, quand il change franchement.
    "chaud": ["Ça chauffe. C'est dans le coin.", "Tu tiens le bon bout.", "Là, ça sent le trésor. Ou alors c'est moi."],
    "froid": ["Tu refroidis.", "On s'éloigne, là. C'était mieux avant.", "Froid. Très froid. J'ai les plumes qui gonflent."],
    # Il y a quelque chose sous les pieds du roi.
    "la": ["C'est là. Creuse. Dans le jeu, hein, pas dans les fleurs.",
           "Stop. La terre a une drôle de bosse, juste là.",
           "On y est. Appuie sur Creuser, et laisse le trottoir tranquille.",
           "Là, sous tes pieds. Enfin, sous les siens.",
           "Ça vibre, donc c'est là. Je suis un pigeon de haute technologie.",
           "Trouvé. Enfin, presque. Reste le trou à faire."],
    "tout_ouvert": ["Tu les as tous ouverts, Sire. Va falloir en enterrer d'autres."],
}

# Ce que René trouve à dire pendant qu'il creuse.
CREUSER = ["Un roi ne creuse pas. Il interroge le sol.", "J'ai des gens pour cela. Où sont mes gens ?",
           "Je sens du bois. Ou c'est mon genou.", "Mes mains n'avaient rien fait depuis 1480.",
           "On m'a déjà enterré une fois. Je connais le chemin.", "Encore un caillou. Ce royaume en est rempli.",
           "Si quelqu'un passe, je jardine.", "Plus profond. Je cachais bien, à l'époque."]

PETITES = [[R, "Trois pièces et un bouton. Le bouton est d'époque."],
           [P, "C'est pas le trésor du siècle, mais ça paie le goûter."],
           [R, "Une boîte, avec mon écriture dessus : ne pas ouvrir. Je n'ai jamais su m'obéir."],
           [P, "Quelqu'un a caché ça pour un roi. Ou pour un écureuil."],
           [R, "De la monnaie ! Mon peuple m'aime. Il le cache bien."],
           [P, "Tu l'avais planqué là y'a cinq cents ans. T'as une mémoire de poisson rouge, mais de poisson riche."],
           [R, "J'avais noté la somme dans le couvercle. Il en manque. Je me soupçonne."],
           [P, "Encore un. À ce rythme, t'achètes le quartier en l'an trois mille."],
           [R, "Il y a aussi un vieux noyau de cerise. Un souvenir, sans doute."],
           [P, "Des pièces ! Et moi qui trouve que des miettes."]]
PETITES_FINIES = ["Trois sur trois. Les prochains poussent pendant la nuit.", "T'as tout ramassé pour aujourd'hui. Laisse-en un peu aux moineaux."]

# Les règles, à lire avant la première sortie : un titre, une ligne.
REGLES = [["Le nez en l'air", "Le trottoir compte plus que l'écran. Pixel vous parle : écoutez-le, et rangez le téléphone."],
          ["Rien à creuser", "Le trésor n'est que dans le jeu. Dehors, on ne creuse pas, on ne grimpe pas, on n'entre chez personne."],
          ["La rue d'abord", "On traverse quand c'est vert. Aucun coffre ne se trouve sur la route, ni au bord de l'eau."],
          ["À plusieurs", "Les plus jeunes partent avec un adulte. Fermé, en travaux, trop de monde ? On passe, La Serrure comprendra."],
          ["Entre nous", "Votre position reste dans ce téléphone. Elle n'est ni enregistrée, ni envoyée. Le règne ne retient que vos trésors et vos exploits."]]

TEMPERATURES = [["Glacial", 700], ["Froid", 350], ["Frais", 180], ["Tiède", 90], ["Chaud", 45], ["Brûlant", 0]]


# --- Fabrication ------------------------------------------------------------------------------------------------------------

def dit(qui, texte):
    return "%s : « %s »" % (qui, texte)


def fabriquer():
    chasses = []
    for c in CHASSES:
        n = {k: v for k, v in c.items() if k != "etapes"}
        n["ouverture"] = dit(*c["ouverture"])
        n["fin"] = dit(*c["fin"])
        n["etapes"] = []
        for e in c["etapes"]:
            m = dict(e)
            m["enigme"] = dit(R, e["enigme"])
            m["indices"] = [dit(P, t) for t in e["indices"]]
            n["etapes"].append(m)
        chasses.append(n)
    return {"_": "Fabriqué par outils/tresors/textes.py : ne pas modifier à la main.",
            "chasses": chasses,
            "petits": [{"nom": n, "ou": [x, z], "rayon": r} for n, x, z, r in PETITS],
            "serrure": SERRURE,
            "promenade": {k: [dit(P, t) for t in v] for k, v in PROMENADE.items()},
            "creuser": [dit(R, t) for t in CREUSER],
            "petites": [dit(*t) for t in PETITES], "petites_finies": [dit(P, t) for t in PETITES_FINIES],
            "regles": REGLES, "temperatures": TEMPERATURES}


def toutes(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for k, v in o.items():
            if k not in ("id", "objet", "_"):
                yield from toutes(v)
    elif isinstance(o, (list, tuple)):
        for v in o:
            yield from toutes(v)


def verifier(d):
    faux = []
    vues = {}
    for t in toutes(d):
        for interdit in ("—", "–", "’", "œ", "Œ", "  ", "\u00a0", "..", "“", "”"):
            if interdit in t.replace("...", ""):
                faux.append("%r dans : %s" % (interdit, t))
        if len(t) > 235:
            faux.append("%d signes : %s" % (len(t), t))
        vues[t] = vues.get(t, 0) + 1
    # Une phrase ne se dit qu'à un seul endroit. Les noms des personnages et des lieux, eux, reviennent.
    faux += ["deux fois : " + t for t, n in vues.items() if n > 1 and " " in t and t not in (S,) and not any(t == p[0] for p in PETITS)]
    ids = set()
    for c in d["chasses"]:
        assert re.fullmatch(r"[a-z_]+", c["id"]) and c["id"] not in ids
        ids.add(c["id"])
        avant = None
        for e in c["etapes"]:
            if len(e["reponses"]) != 3 or [len(r) for r in e["reponses"]] != [1, 2, 2] or len(e["indices"]) != 2:
                faux.append("réponses ou indices : " + e["id"])
            if not 12 <= e["rayon"] <= 45:
                faux.append("rayon : " + e["id"])
            # On ne trouve pas l'étape suivante sans bouger.
            if avant and math.dist(avant["ou"], e["ou"]) < avant["rayon"] * 0.6 + e["rayon"] * 0.6:
                faux.append("trop près : %s et %s" % (avant["id"], e["id"]))
            avant = e
            if any(len(r[0]) > 34 for r in e["reponses"]):
                faux.append("réponse trop longue : " + e["id"])
    return faux


if __name__ == "__main__":
    projet = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
    d = fabriquer()
    faux = verifier(d)
    if faux:
        sys.exit("\n".join(faux))
    with open(os.path.join(projet, "donnees/tresors.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    n = sum(1 for t in toutes(d))
    print("%d chasses, %d étapes, %d petits trésors, %d phrases" % (len(d["chasses"]), sum(len(c["etapes"]) for c in d["chasses"]), len(d["petits"]), n))
