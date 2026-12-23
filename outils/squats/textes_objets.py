"""Ce qui se ramasse sur les trottoirs d'Angers, et ce que le roi en pense (outils/squats/squats.py).

Une fiche par objet ; le modèle est dans outils/blender/trouvailles.py (« t_<nom> »).
    nom, le     avec l'article qu'il faut : « un matelas rayé », « le matelas »
    pose        sol, tapis (sous les meubles), table (par terre ou sur un meuble), mur, plafond
    dessus      ce qui peut le recevoir, s'il est de la sorte « table » : la hauteur du plateau, sa demi-largeur, sa demi-profondeur
    porte       tete, chapeau (sans les mains), bras, dos (ce qui s'accroche au mur : son image regarde derrière le roi), crosse
                (à la verticale, dans la main droite), ou pousse (il a des roues)
    charge      comment il tient : tour (en degrés), appui (la hauteur de l'objet qui repose sur la tête), couche (de tout son
                long, dans le sens de la marche), envers (les pieds en l'air), taille
    dehors      comment il attend sur le trottoir : debout, appuye, roule, boule ; sinon, tel quel
    rare        1 partout, 2 de temps en temps, 3 un jour de chance
    genre       couchage, siege, table, rangement, lumiere, decor, loisir, foyer : le confort préfère la variété
    confort     ce qu'il apporte
    usage       dormir, asseoir, coffre, allumer, regarder, ecouter, chauffer, cuire, baigner, pedaler, jouer, admirer
    verbe       ce que dit la touche E, quand les mots de l'usage ne vont pas (scripts/chambre.gd, VERBES)
    ou          pour dormir : hauteur du matelas ; pour s'asseoir : hauteur de l'assise, avancée, geste
    lampe       x, y, z, force, couleur, portée : ce qu'il éclaire une fois allumé
    trouve      ce que dit René la première fois (avec sa voix)
    mots        ce qui se passe quand on s'en sert (le narrateur, sans voix) : tiré sans remise, au moins trois
"""

OBJETS = {
    # --- Où dormir --------------------------------------------------------------------------------------------------
    "matelas": {
        "nom": "un matelas rayé", "le": "le matelas", "pose": "sol", "porte": "tete", "charge": {"tour": 90}, "dehors": "debout", "genre": "couchage", "confort": 8,
        "usage": "dormir", "ou": [0.36],
        "trouve": "Un lit sans bois, sans rideaux et sans laquais. Il ne reste que l'essentiel : le milieu.",
        "mots": ["Le ressort s'est écarté au dernier moment. C'est un geste.",
                 "Vous avez dormi en travers. Personne n'était là pour vous dire où était le long.",
                 "Le matelas a gardé votre forme. Il la rendra à qui la demande.",
                 "Au matin, le ressort et vous avez conclu une trêve. Elle tiendra jusqu'à ce soir."],
    },
    "lit_cage": {
        "nom": "un lit-cage", "le": "le lit-cage", "pose": "sol", "porte": "tete", "charge": {"tour": 90, "appui": 0.27}, "rare": 2, "genre": "couchage", "confort": 11,
        "usage": "dormir", "verbe": "dormir dans %s", "ou": [0.55],
        "trouve": "Un lit qui se referme sur le dormeur. Chez moi, on appelait cela une oubliette.",
        "mots": ["Le lit a essayé de se replier vers trois heures. Vous aviez posté un genou.",
                 "Il grince en do, puis en fa. Vous avez dormi entre les deux.",
                 "Les barreaux vous rappellent un cachot de Dijon. Le cachot de Dijon était mieux chauffé.",
                 "Vous vous réveillez à l'endroit. Avec ce lit-là, ce n'était pas acquis."],
    },
    "canape": {
        "nom": "un canapé à fleurs", "le": "le canapé", "pose": "sol", "porte": "tete", "charge": {"tour": 90, "appui": 0.17}, "rare": 2, "genre": "siege", "confort": 10,
        "usage": "dormir", "ou": [0.50],
        "trouve": "Un trône pour trois personnes qui n'ont pas peur les unes des autres. Je le prends quand même.",
        "mots": ["Le canapé est trop court d'un pied. C'est vous qui avez cédé.",
                 "Vous avez retrouvé entre deux coussins une pièce, un peigne et une époque.",
                 "Les fleurs du dossier ont déteint sur votre joue. Le printemps vous va bien.",
                 "Vous avez dormi avec les pieds sur l'accoudoir. Quelque part, un architecte d'intérieur s'est réveillé en sueur."],
    },
    # --- Où s'asseoir ---------------------------------------------------------------------------------------------------
    "transat": {
        "nom": "un transat", "le": "le transat", "pose": "sol", "porte": "tete", "charge": {"appui": 0.3}, "genre": "siege", "confort": 5,
        "usage": "asseoir", "verbe": "s'allonger dans %s", "ou": [0.30, 0.10, "assis"],
        "trouve": "Une civière pour les gens en bonne santé. Quelle époque prévoyante.",
        "mots": ["Vous voici au bord de la mer. Il ne manque que la mer, le bord et le soleil.",
                 "Le transat vous a accepté au troisième essai. Les deux premiers ne regardent personne.",
                 "Un craquement. Vous ne bougez plus. Lui non plus. Vous êtes désormais très liés.",
                 "La toile vous tient comme un hamac tient une ancre."],
    },
    "crapaud": {
        "nom": "un fauteuil crapaud", "le": "le fauteuil", "pose": "sol", "porte": "tete", "charge": {"appui": 0.17}, "genre": "siege", "confort": 8,
        "usage": "asseoir", "verbe": "s'asseoir dans %s", "ou": [0.46, 0.06, "assis"],
        "trouve": "On l'appelle un crapaud. Je l'ai embrassé, par acquit de conscience. Il est resté fauteuil.",
        "mots": ["Vous vous enfoncez. Vous continuez. Vous y êtes presque.",
                 "Le fauteuil soupire à votre place. Voilà un bon serviteur.",
                 "Un ressort vous rappelle à vos devoirs. Vous changez de fesse et de politique.",
                 "De ce fauteuil, tout paraît négociable."],
    },
    "chaise_ecole": {
        "nom": "une chaise d'école", "le": "la chaise d'école", "pose": "sol", "porte": "tete", "charge": {"envers": 1, "appui": 0.46}, "genre": "siege", "confort": 3,
        "usage": "asseoir", "ou": [0.44, 0.02, "assis"],
        "trouve": "Une chaise d'écolier. On y a gravé une insulte, et on l'a signée. Ce peuple a du courage.",
        "mots": ["Vous vous balancez sur deux pieds. Une voix, dans votre tête, vous l'interdit déjà.",
                 "Il y a un chewing-gum dessous. Il date d'avant la monnaie unique.",
                 "Vous levez le doigt. Personne ne vous interroge. Vous saviez, pourtant.",
                 "Assis là, on se sent toujours un peu en retard."],
    },
    "siege_auto": {
        "nom": "un siège d'automobile", "le": "le siège", "pose": "sol", "porte": "tete", "charge": {"appui": 0.05}, "genre": "siege", "confort": 6,
        "usage": "asseoir", "ou": [0.44, 0.08, "assis"],
        "trouve": "Le trône d'un carrosse, arraché à son carrosse. Il a encore sa ceinture, par pudeur.",
        "mots": ["Vous bouclez la ceinture. La pièce ne démarre pas. C'est plus prudent.",
                 "Vous vérifiez vos angles morts. À votre âge, ils sont nombreux.",
                 "Vous doublez la commode par la gauche. Elle ne vous a pas vu venir.",
                 "Ni volant, ni roues, ni bouchons. L'automobile, enfin réussie."],
    },
    "pouf": {
        "nom": "un pouf en pneu", "le": "le pouf", "pose": "sol", "porte": "tete", "genre": "siege", "confort": 4,
        "usage": "asseoir", "ou": [0.36, 0.0, "assis"],
        "trouve": "Une roue qui a renoncé à voyager, avec un coussin pour la consoler.",
        "mots": ["Pouf. Il porte bien son nom.",
                 "Vous rebondissez une fois. Vous regardez autour de vous. Vous rebondissez une deuxième fois.",
                 "Quarante mille lieues sur les routes, pour finir sous un roi. Belle carrière.",
                 "Assis si bas, on voit le monde comme un chat : par les chevilles."],
    },
    "trone": {
        "nom": "un trône en porcelaine", "le": "le trône", "pose": "sol", "porte": "tete", "rare": 2, "genre": "siege", "confort": 9,
        "usage": "asseoir", "verbe": "siéger sur %s", "ou": [0.42, 0.06, "assis"],
        "trouve": "Enfin un trône ! En porcelaine, avec un couvercle, et une petite chaîne pour appeler les gens.",
        "mots": ["Vous siégez. Le royaume attend derrière la porte, comme toujours.",
                 "Vous tirez la chaîne. Personne ne vient. Quelque chose est parti, en revanche.",
                 "C'est le seul trône où l'on règne vraiment seul.",
                 "Vous rendez trois jugements et un soupir."],
    },
    # --- Où poser ses affaires ----------------------------------------------------------------------------------------------
    "palette": {
        "nom": "une palette", "le": "la palette", "pose": "sol", "porte": "tete", "charge": {"tour": 90}, "genre": "table", "confort": 3, "dessus": [0.285, 0.58, 0.36],
        "usage": "admirer",
        "trouve": "Un radeau de planches. J'ai connu des flottes qui flottaient moins bien.",
        "mots": ["Table basse, sommier, estrade : elle passe tous les concours, elle n'est reçue nulle part.",
                 "Une écharde vous serre la main.",
                 "Le bois est marqué d'un tampon. Elle a donc fait des études."],
    },
    "touret": {
        "nom": "un touret de chantier", "le": "le touret", "pose": "sol", "porte": "tete", "genre": "table", "confort": 5, "dessus": [0.635, 0.36, 0.36],
        "usage": "admirer",
        "trouve": "Une bobine de fil, à la taille d'une couturière que je n'ose pas imaginer.",
        "mots": ["Une table ronde. Il vous manque onze chevaliers et des sous-verres.",
                 "Il a roulé un peu, tout seul. Il voulait voir l'autre mur.",
                 "On devait y enrouler un câble. Le câble est parti faire sa vie."],
    },
    "formica": {
        "nom": "une table en formica", "le": "la table", "pose": "sol", "porte": "tete", "charge": {"tour": 90, "appui": 0.7}, "genre": "table", "confort": 6, "dessus": [0.755, 0.44, 0.29],
        "usage": "admirer",
        "trouve": "Une table bleue comme rien n'est bleu dans la nature. Elle doit être très chère, ou très gratuite.",
        "mots": ["Le tiroir contient un bouchon, une ficelle et la clé d'autre chose.",
                 "Vous passez l'éponge. L'éponge abandonne avant vous.",
                 "Cette table a entendu des repas de famille. Elle ne dira rien."],
    },
    "caisse": {
        "nom": "une caisse de pommes", "le": "la caisse", "pose": "sol", "porte": "bras", "genre": "table", "confort": 2, "dessus": [0.345, 0.23, 0.14],
        "usage": "admirer", "verbe": "renifler %s",
        "trouve": "Une caisse de pommes, sans les pommes. On m'a fait le plus dur.",
        "mots": ["Elle sent encore octobre.",
                 "Une guêpe à la retraite habite entre deux planches. Elle paie un loyer symbolique.",
                 "Retournée, c'est un meuble. À l'endroit, c'est une caisse. L'ébénisterie est un point de vue."],
    },
    "commode": {
        "nom": "une commode", "le": "la commode", "pose": "sol", "porte": "tete", "charge": {"tour": 90, "appui": 0.14}, "genre": "rangement", "confort": 7, "dessus": [0.865, 0.42, 0.18],
        "usage": "coffre",
        "trouve": "Une commode. Je l'ai soulevée. On s'est moqué de moi.",
        "mots": ["Le tiroir du haut ouvre celui du bas. Il faut le savoir.",
                 "Une chaussette dépasse. Vous la rentrez. Elle ressort. C'est chez elle, ici.",
                 "Vous rangez, vous fermez, vous poussez du genou. La commode a gagné, mais de peu."],
    },
    "casier": {
        "nom": "un casier de vestiaire", "le": "le casier", "pose": "sol", "porte": "tete", "charge": {"couche": 1}, "genre": "rangement", "confort": 6,
        "usage": "coffre",
        "trouve": "Une petite prison de fer, avec un numéro. On y enfermait des chaussures. Qu'avaient-elles fait ?",
        "mots": ["Le numéro 42 vous ouvre sa porte. Elle ne ferme plus. La confiance, donc.",
                 "Une odeur de vestiaire vous salue. Elle vous tutoie.",
                 "Au fond, quelqu'un a collé l'emploi du temps de 1994. Vous avez piscine."],
    },
    "malle": {
        "nom": "une malle de voyage", "le": "la malle", "pose": "sol", "porte": "tete", "charge": {"tour": 90}, "genre": "rangement", "confort": 7, "dessus": [0.475, 0.44, 0.22],
        "usage": "coffre",
        "trouve": "Une malle de voyage. Elle a vu plus de pays que moi, et elle en a perdu moins.",
        "mots": ["Il y a un double fond. Dedans, un triple fond. Vous vous arrêtez là.",
                 "Étiquettes de Lisbonne, de Trieste et de Cholet. La vie est faite de contrastes.",
                 "Le couvercle se referme comme une mâchoire. Vos doigts comptent encore jusqu'à dix."],
    },
    "echelle": {
        "nom": "une étagère-échelle", "le": "l'étagère", "pose": "sol", "porte": "tete", "charge": {"couche": 1}, "genre": "rangement", "confort": 5,
        "usage": "admirer", "verbe": "feuilleter les livres",
        "trouve": "Une échelle qui a pris des planches pour ne plus tomber. J'en connais qui ont fait pareil avec des titres.",
        "mots": ["Neuf livres, dont un roman policier auquel il manque la fin. Le coupable court toujours.",
                 "Vous rangez les livres par taille. C'est idiot, et c'est très beau.",
                 "La boîte du bas est vide. Quelqu'un a écrit dessus : « important »."],
    },
    # --- De quoi voir clair ----------------------------------------------------------------------------------------------------
    "lampadaire": {
        "nom": "un lampadaire à franges", "le": "le lampadaire", "pose": "sol", "porte": "crosse", "genre": "lumiere", "confort": 7,
        "usage": "allumer", "lampe": [0.0, 1.30, 0.0, 1.5, "ffc98a", 5.2],
        "trouve": "Un abat-jour. On abat le jour, à présent ! De mon temps, on attendait poliment qu'il tombe.",
        "mots": ["Clic. La pièce rosit. Elle ne s'attendait pas à être regardée.",
                 "Clic. Vous voilà dans le salon d'une grand-tante. Vous cherchez les bonbons.",
                 "Clic. Un papillon arrive aussitôt, comme s'il attendait dehors avec un dossier."],
    },
    "champignon": {
        "nom": "une lampe champignon", "le": "la lampe champignon", "pose": "table", "porte": "bras", "genre": "lumiere", "confort": 5,
        "usage": "allumer", "lampe": [0.0, 0.26, 0.0, 0.95, "ff9a5c", 3.6],
        "trouve": "Un champignon qui s'allume. À la cour, le premier qui en aurait mangé aurait parlé latin.",
        "mots": ["Clic. Une lumière orange, comme dans une forêt qui aurait l'électricité.",
                 "Clic. Il éclaire surtout son pied. C'est un modeste.",
                 "Clic. Un lutin vient de perdre son logement."],
    },
    "chandelier": {
        "nom": "un chandelier", "le": "le chandelier", "pose": "table", "porte": "bras", "genre": "lumiere", "confort": 5,
        "usage": "allumer", "lampe": [0.0, 0.42, 0.0, 1.05, "ffb45e", 4.0],
        "trouve": "Un chandelier à trois branches ! Enfin quelqu'un de mon siècle.",
        "mots": ["Trois flammes, trois avis. On les laisse discuter.",
                 "La cire coule sans se presser. Voilà une matière bien élevée.",
                 "Votre ombre fait quatre mètres. Vous vous tenez plus droit."],
    },
    "feu_chantier": {
        "nom": "un feu de chantier", "le": "le feu de chantier", "pose": "table", "porte": "bras", "genre": "lumiere", "confort": 4,
        "usage": "allumer", "lampe": [0.0, 0.30, 0.0, 1.1, "ff9226", 3.8],
        "trouve": "Une lanterne qui cligne pour dire : attention, un trou. Mes conseillers n'ont jamais été aussi clairs.",
        "mots": ["Orange. Noir. Orange. Noir. C'est un débat.",
                 "Votre salon est désormais en travaux. Durée prévue : indéterminée.",
                 "Un chat s'arrête devant et attend une déviation."],
    },
    "guirlande": {
        "nom": "une guirlande", "le": "la guirlande", "pose": "mur", "porte": "dos", "charge": {"taille": 0.62}, "dehors": "appuye", "genre": "lumiere", "confort": 6,
        "usage": "allumer", "lampe": [0.0, -0.20, 0.35, 0.85, "ffd0a0", 3.8],
        "trouve": "Des lucioles de toutes les couleurs, attachées à un fil. Elles n'ont pas l'air de se plaindre.",
        "mots": ["Tout s'allume, sauf la troisième. C'est toujours la troisième.",
                 "C'est Noël. Vérification faite, non. Mais elle, elle y croit.",
                 "Onze ampoules, onze couleurs, un seul avis : la fête."],
    },
    "facettes": {
        "nom": "une boule à facettes", "le": "la boule à facettes", "pose": "plafond", "porte": "bras", "dehors": "boule", "rare": 2, "genre": "lumiere", "confort": 6,
        "usage": "allumer", "lampe": [0.0, -0.60, 0.0, 0.8, "e8e0ff", 4.6],
        "trouve": "Un soleil en mille morceaux, recollé par quelqu'un de très patient.",
        "mots": ["La pièce tourne. Vous, non. Vérifiez quand même.",
                 "Des petits carrés de lumière courent sur les murs, comme des souris de bonne famille.",
                 "Il manque un miroir, là, derrière. Il éclaire quelqu'un d'autre."],
    },
    # --- Pour le plaisir des yeux ------------------------------------------------------------------------------------------------
    "miroir": {
        "nom": "un miroir doré", "le": "le miroir", "pose": "mur", "porte": "dos", "dehors": "appuye", "genre": "decor", "confort": 6,
        "usage": "admirer", "verbe": "se regarder dans %s",
        "trouve": "Un miroir fendu. Il me donne deux profils à la fois : il a compris à qui il parlait.",
        "mots": ["Sept ans de malheur, dit-on. Vous en avez pris pour quarante, en Italie, sans rien casser.",
                 "Vous rentrez le ventre. Le miroir fait semblant de n'avoir rien vu.",
                 "La fêlure passe juste au milieu du roi. Votre fils aîné trouverait cela ressemblant."],
    },
    "portrait": {
        "nom": "un portrait d'inconnu", "le": "le portrait", "pose": "mur", "porte": "dos", "dehors": "appuye", "genre": "decor", "confort": 6,
        "usage": "admirer", "verbe": "dévisager %s",
        "trouve": "Un portrait. Ses deux yeux ne regardent pas la même chose. Le peintre non plus, sans doute.",
        "mots": ["Il désapprouve. On ne sait pas quoi. Tout, probablement.",
                 "Vous le fixez. Il vous fixe. Il a l'avantage de la cravate.",
                 "Au dos du cadre : « Oncle Fernand, avant ». Avant quoi ?",
                 "Où que vous alliez dans la pièce, il regarde l'autre coin."],
    },
    "tapis": {
        "nom": "un tapis d'Orient", "le": "le tapis", "pose": "tapis", "porte": "tete", "charge": {"tour": 90}, "dehors": "roule", "genre": "decor", "confort": 6,
        "usage": "admirer", "verbe": "inspecter %s",
        "trouve": "Un tapis d'Orient. On l'a battu, puis jeté. Je connais des barons à qui c'est arrivé.",
        "mots": ["Il y a une tache. Elle a la forme de la Sicile. Vous posez un meuble dessus, par principe.",
                 "Vous attendez qu'il s'envole. Il vous fait comprendre que non.",
                 "Quelqu'un a compté les nœuds et a perdu la raison. Du beau travail."],
    },
    "nain": {
        "nom": "un nain de jardin", "le": "le nain", "pose": "table", "porte": "bras", "genre": "decor", "confort": 4,
        "usage": "admirer", "verbe": "saluer %s",
        "trouve": "Un homme bref, armé d'une pelle, et qui ne cille jamais. Je l'engage.",
        "mots": ["Il n'a pas bougé. C'est exactement ce que dirait un nain qui a bougé.",
                 "Vous lui confiez la garde de la pièce. Il a l'air de l'avoir déjà.",
                 "Vous le nommez chambellan. Il accepte d'un silence.",
                 "Il lève la main. Une question, peut-être. Vous faites celui qui n'a rien vu."],
    },
    "yucca": {
        "nom": "un yucca fatigué", "le": "le yucca", "pose": "sol", "porte": "bras", "genre": "decor", "confort": 5,
        "usage": "admirer", "verbe": "arroser %s",
        "trouve": "Une plante qui a survécu à un bureau. On devrait la décorer. D'ailleurs, elle décore.",
        "mots": ["Vous l'arrosez. Elle vous regarde comme si c'était la première fois.",
                 "Une feuille tombe. Elle a attendu que vous soyez là, pour que ce soit votre faute.",
                 "Vous lui parlez de Provence. Une feuille se redresse."],
    },
    "flamant": {
        "nom": "un flamant de plastique", "le": "le flamant", "pose": "sol", "porte": "bras", "genre": "decor", "confort": 4,
        "usage": "admirer", "verbe": "interroger %s",
        "trouve": "Un héron tout rose. Il a mangé trop d'écrevisses, ou alors il a honte de quelque chose.",
        "mots": ["Il regarde vers le sud. Il n'a pas eu le cœur de partir.",
                 "En Camargue, vous en aviez des milliers. Ils étaient moins calmes, et ils sentaient.",
                 "Vous lui demandez l'heure. Il tient sur ses deux pattes, et sur sa position."],
    },
    "aquarium": {
        "nom": "un aquarium", "le": "l'aquarium", "pose": "table", "porte": "bras", "genre": "decor", "confort": 6,
        "usage": "allumer", "lampe": [0.0, 0.30, 0.0, 0.7, "7fd8d0", 3.2],
        "trouve": "Une fenêtre sur la mer, avec un chevalier au fond. Le malheureux n'a pas enlevé son casque.",
        "mots": ["Les bulles montent. Le scaphandrier reste. C'est un fonctionnaire.",
                 "Pas un poisson. Le scaphandrier jure qu'il n'y est pour rien.",
                 "On regarde cinq minutes, et l'on en ressort plus calme de vingt."],
    },
    "cone": {
        "nom": "un cône de chantier", "le": "le cône", "pose": "table", "porte": "chapeau", "charge": {"appui": 0.16}, "genre": "decor", "confort": 2,
        "usage": "admirer", "verbe": "parler dans %s",
        "trouve": "Un chapeau de fée, pour une fée très large d'esprit.",
        "mots": ["Vous le contournez. Vous ne savez pas pourquoi. Tout le monde le fait.",
                 "Posé là, il interdit quelque chose. À vous de trouver quoi.",
                 "Vous parlez dedans. Votre voix sort plus large, et légèrement municipale."],
    },
    "sens_interdit": {
        "nom": "un sens interdit", "le": "le sens interdit", "pose": "mur", "porte": "dos", "dehors": "appuye", "genre": "decor", "confort": 3,
        "usage": "admirer", "verbe": "respecter %s",
        "trouve": "Un écu rouge à la barre d'argent. Je ne connais pas cette maison, mais elle n'aime pas les visites.",
        "mots": ["Le mur est désormais en sens unique.",
                 "Vous reculez d'un pas, pour être en règle.",
                 "Quelque part, une rue s'est mise à rouler dans les deux sens, et elle est heureuse."],
    },
    # --- Pour passer le temps -----------------------------------------------------------------------------------------------------
    "television": {
        "nom": "une télévision", "le": "la télévision", "pose": "sol", "porte": "tete", "charge": {"appui": 0.36}, "genre": "loisir", "confort": 7,
        "usage": "regarder", "verbe": "regarder %s", "lampe": [0.0, 0.75, 0.30, 0.8, "a9d4ff", 3.4],
        "trouve": "Une boîte où des gens se disputent dès qu'on les allume. J'avais la même. Cela s'appelait un conseil.",
        "mots": ["De la neige. Vous regardez jusqu'au bout. La fin est ouverte.",
                 "Un homme essaie de vous vendre des couteaux. Vous sortez les vôtres. Il change de sujet.",
                 "C'est un jeu : il faut deviner le prix des choses. Vous proposez deux bœufs. C'était un grille-pain.",
                 "La météo annonce du soleil sur Naples. Vous éteignez.",
                 "Un film de cape et d'épée. Vous corrigez les costumes à voix haute, pendant une heure."],
    },
    "transistor": {
        "nom": "un transistor", "le": "le transistor", "pose": "table", "porte": "bras", "genre": "loisir", "confort": 5,
        "usage": "ecouter",
        "trouve": "Un coffret qui parle tout seul, et qui grésille quand on le contredit.",
        "mots": ["Une dame lit les petites annonces. Quelqu'un cherche un canapé. Vous baissez le son.",
                 "Un accordéon, puis un général, puis de nouveau l'accordéon. L'accordéon a gagné.",
                 "Entre deux stations, on entend une troisième, qui parle latin. Vous répondez.",
                 "On annonce un bouchon sur la rocade. Vous pensez à une bouteille. La rocade aussi, sans doute."],
    },
    "tourne_disque": {
        "nom": "un tourne-disque", "le": "le tourne-disque", "pose": "table", "porte": "bras", "rare": 2, "genre": "loisir", "confort": 8,
        "usage": "ecouter", "verbe": "mettre un disque",
        "trouve": "Une assiette qui chante quand on la gratte. Il fallait y penser. Il fallait surtout gratter.",
        "mots": ["Le disque craque comme un feu. Puis quelqu'un se met à être triste, très bien.",
                 "Trente-trois tours. Vous en comptez trente-quatre. Vous remettez au début.",
                 "Vous dansez, un peu, d'une épaule. L'autre épaule fait celle qui n'est pas au courant.",
                 "La face B est meilleure. C'est vrai des disques et de deux de vos cousins."],
    },
    "velo_appart": {
        "nom": "un vélo d'appartement", "le": "le vélo", "pose": "sol", "porte": "tete", "charge": {"appui": 0.1}, "genre": "loisir", "confort": 5,
        "usage": "pedaler", "verbe": "pédaler sur %s", "ou": [0.80, -0.16, "assis"],
        "trouve": "Un cheval de fer qui galope sans avancer. J'ai eu une armée comme cela.",
        "mots": ["Vous roulez jusqu'à Saumur. Vous êtes toujours là. Saumur aussi.",
                 "Trois lieues, sans un paysan pour applaudir.",
                 "Vous attaquez le col. Le col gagne. Vous descendez en roue libre, sur place.",
                 "Le compteur indique douze mille kilomètres. Il a commencé avant vous."],
    },
    "piano": {
        "nom": "un piano droit", "le": "le piano", "pose": "sol", "porte": "tete", "charge": {"tour": 90, "appui": 0.02}, "rare": 3, "genre": "loisir", "confort": 14, "dessus": [1.225, 0.62, 0.14],
        "usage": "jouer", "verbe": "jouer du piano",
        "trouve": "Un clavecin qui a mangé. On l'abandonne sur le trottoir, et c'est moi qu'on traite de barbare.",
        "mots": ["Vous jouez la basse danse de vos vingt ans. Les murs ferment les yeux.",
                 "Une touche ne répond plus. Vous composez autour, comme dans la vie.",
                 "Un air de Provence. Quelque part au-dessus, quelqu'un cesse de tousser pour écouter.",
                 "Vous cherchez la note juste. Elle était sous votre petit doigt depuis le début.",
                 "Trois accords, un silence, et le silence demande un rappel."],
    },
    # --- De quoi se réchauffer ------------------------------------------------------------------------------------------------------
    "poele": {
        "nom": "un poêle à bois", "le": "le poêle", "pose": "sol", "porte": "tete", "charge": {"couche": 1}, "rare": 2, "genre": "foyer", "confort": 12,
        "usage": "chauffer", "lampe": [0.0, 0.45, 0.35, 1.25, "ff8a3c", 4.4],
        "trouve": "Le feu, en prison ! Enfin un criminel au bon endroit.",
        "mots": ["Le poêle ronfle. C'est le premier ronflement qui fasse plaisir à tout le monde.",
                 "Vos chausses fument un peu. Vous aussi, de contentement.",
                 "Une bûche soupire et s'affaisse. Elle a eu une belle vie d'arbre, puis de bûche.",
                 "Vous tendez les mains. Les murs font pareil, à leur façon."],
    },
    "rechaud": {
        "nom": "un réchaud et sa casserole", "le": "le réchaud", "pose": "table", "porte": "bras", "genre": "foyer", "confort": 6,
        "usage": "cuire", "lampe": [0.0, 0.16, 0.12, 0.35, "8fb8ff", 1.8],
        "trouve": "Une flamme bleue, dans une boîte bleue. Les alchimistes ont donc réussi, et personne ne m'a prévenu.",
        "mots": ["Soupe de la veille, d'une veille indéterminée. Elle a du caractère.",
                 "Vous remuez dans le sens des aiguilles d'une montre. Votre cuisinier aurait pleuré, puis il aurait repris de la soupe.",
                 "Il y avait un oignon. Il n'y a plus d'oignon. Il y a des larmes.",
                 "Une carotte, deux idées, trois louches."],
    },
    "baignoire": {
        "nom": "une baignoire à pattes", "le": "la baignoire", "pose": "sol", "porte": "tete", "charge": {"tour": 90, "envers": 1, "appui": 0.3}, "rare": 2, "genre": "foyer", "confort": 10,
        "usage": "baigner", "verbe": "prendre un bain", "ou": [0.36, 0.0, "assis"],
        "trouve": "Une barque de fonte, avec des pattes de lion. Elle ne va pas sur l'eau : c'est l'eau qui vient chez elle.",
        "mots": ["Un bain, le deuxième du siècle. Vous n'en abusez pas.",
                 "L'eau est froide, puis tiède, puis grise. Vous, c'est l'inverse.",
                 "Les pattes de lion n'ont pas bougé. Vous les avez surveillées tout du long.",
                 "Vous chantez. Personne ne frappe au mur. Vous chantez plus fort."],
    },
    # --- Et de quoi rouler ----------------------------------------------------------------------------------------------------------
    "caddie": {
        "nom": "un chariot de magasin", "le": "le chariot", "pose": "sol", "porte": "pousse", "genre": "rangement", "confort": 3,
        "usage": "coffre", "verbe": "ranger dans %s",
        "trouve": "Un carrosse en fil de fer, sans cocher, avec une roue qui a son avis sur tout.",
        "mots": ["Il reste une liste au fond : « lait, piles, courage ».",
                 "La petite roue tremble. Elle a vu des promotions que vous ne verrez jamais.",
                 "Vous y rangez votre fortune. On voit tout à travers. C'est la transparence dont tout le monde parle."],
    },
}

# Ce qui est écrit au feutre sur le bout de carton, à côté de ce que les gens laissent dehors.
CARTONS = [
    "À DONNER", "SERVEZ-VOUS", "GRATUIT", "MARCHE (PRESQUE)", "PRENEZ-LE, PAR PITIÉ", "TROP GRAND POUR NOUS", "ELLE ME QUITTE, PRENEZ TOUT",
    "NE MORD PLUS", "À QUI VOUDRA", "HÉRITAGE, AIDEZ-NOUS", "BON POUR LE SERVICE", "LE CHAT N'EN VEUT PLUS", "PAS CASSÉ, JUSTE MOCHE", "CHERCHE FAMILLE",
    "NE PAS RAPPORTER", "DÉMÉNAGE", "OFFERT PAR LE 3e ÉTAGE", "C'EST À VOUS", "SOUVENIR DE VACANCES", "TÉMOIN GÊNANT", "FONCTIONNE LE JEUDI",
    "IL EST GENTIL", "PORTEZ-LE AVEC LES GENOUX", "DERNIÈRE CHANCE", "NE POSEZ PAS DE QUESTIONS",
]
