"""Ce que se disent ceux du dessous (outils/dessous/textes.py en fait donnees/dessous.json).

Une scène : des répliques à la suite, [qui, texte, options]. Options : `nom` (pour y venir d'un choix), `choix`
([(réponse, nom), …]), `suite` (sinon la réplique suivante, "" pour finir), `humeur`, `effets`. « René » avec des choix et
un texte vide : on ne montre que les réponses."""

R, RG, GR, CH, GA, PI, TA, CE, NA = "René", "Régine", "Grignote Ier", "Le chambellan", "Garde à la fourchette", "Le pilote", "Taurin", "Célestin Goulot", ""

SCENES = {
    # --- Près de la statue, sous un parasol ------------------------------------------------------------------------------
    "regine_rencontre": [
        [RG, "Halte là ! On ne descend pas. C'est interdit, c'est dangereux, et je viens de laver.", dict(humeur="severe")],
        [R, "", dict(choix=[("« Je suis le roi René. Ce trou est à moi. »", "roi"), ("« Que fait une dame sous un parasol, au bord d'un trou ? »", "dame"), ("« Je cherche les commodités. »", "wc")])],
        [RG, "Le dessus, peut-être. Le dessous, c'est la Régie des Profondeurs. Régine Siphon, égoutière. Régine, de la Régie. Ma mère avait de l'humour.", dict(nom="roi", suite="plaques")],
        [RG, "Elle surveille. Un trou sans personne autour, ça attire du monde. Régine Siphon, de la Régie des Profondeurs.", dict(nom="dame", suite="plaques")],
        [RG, "Vous êtes juste au-dessus, Majesté. En plein dedans, même, si on se penche. Régine Siphon, Régie des Profondeurs.", dict(nom="wc", suite="plaques", humeur="gaie")],
        [RG, "J'ai un souci, là-dessous. Quelqu'un dessine des couronnes à la craie sur mes plaques. Quatorze plaques. Quatorze couronnes.", dict(nom="plaques", humeur="inquiet")],
        [R, "Des couronnes ? Le peuple d'en bas m'attendait donc."],
        [RG, "C'est ce que je me suis dit en vous voyant passer. D'habitude, personne ne descend. Mais un roi, c'est une visite officielle. J'ai un formulaire."],
        [RG, "Prenez ma lanterne. Elle marche à piles. Elle fait semblant de brûler. Un peu comme vous.", dict(humeur="malice")],
        [RG, "Suivez la rue Toussaint par en dessous, puis la place Freppel, puis l'Oisellerie. La craie vient de la rue Baudrière. Moi, je n'y vais plus : on m'a demandé un laissez-passer."],
        [R, "Qui donc a osé ?"],
        [RG, "Quelqu'un de petit. Avec une fourchette.", dict(humeur="inquiet")],
        [RG, "Et vous, derrière l'écran : dans la vraie vie, une plaque d'égout, on n'y touche pas. Il y a du gaz, de l'eau qui monte d'un coup, et aucun orchestre.", dict(humeur="severe", effets=["royaume:descente"])],
    ],
    "regine_descente": [
        [RG, "Rue Toussaint, place Freppel, l'Oisellerie, rue Baudrière. Tout est écrit au-dessus des arches. Si vous lisez « sortie », c'est moi qui l'ai mis. Il y en a quatorze."],
    ],
    "regine_vannes": [
        [RG, "Alors, qui dessine ?"],
        [R, "Un roi. Un autre. Il a des moustaches et une brosse à dents."],
        [RG, "Un rat, quoi. Ça me rassure, j'avais peur que ce soit la mairie.", dict(humeur="gaie")],
        [R, "Il me faut une chasse royale. Trois vannes, toute l'eau d'un coup."],
        [RG, "Une chasse ! La dernière date de 1909. On y avait perdu une baignoire. On l'a retrouvée depuis, elle est au Ralliement. Personne ne l'a réclamée.", dict(humeur="surprise")],
        [RG, "Freppel, Académie, et le puits du Bout-du-Monde. Tournez à gauche. L'autre gauche. Celle qui grince."],
    ],
    "regine_baignoire": [
        [RG, "Les trois vannes ? À la main ? Moi, il me faut deux collègues, un formulaire et un café.", dict(humeur="surprise")],
        [RG, "La baignoire est au Ralliement, sous la place. Tenez-vous aux robinets. Et ne tirez pas sur la chaîne : c'est une décoration, mais je ne sais plus de quoi."],
    ],
    "regine_fini": [
        [RG, "J'ai encadré le traité. Il est dans la camionnette, entre le désinfectant et le saucisson."],
        [R, "Et les lingettes ?"],
        [RG, "On en a retrouvé deux. Avec un mot d'excuse. C'est un début.", dict(humeur="gaie")],
    ],
    # --- Le premier sujet de Grignote --------------------------------------------------------------------------------------
    "garde": [
        [GA, "Qui va là ? Le mot de passe !", dict(humeur="severe")],
        [R, "", dict(choix=[("« Fromage. »", "fromage"), ("« Je suis le roi. »", "roi"), ("(Le regarder de très haut.)", "haut")])],
        [GA, "Trop facile. On l'a changé hier, à cause des souris. Mais c'est dit avec le coeur : passez.", dict(nom="fromage", suite="fin")],
        [GA, "Lequel ? On en a déjà un. Il est moins haut, mais il est plus large.", dict(nom="roi", suite="fin")],
        [GA, "Personne ne m'avait encore regardé d'aussi loin. C'est très intimidant. Passez.", dict(nom="haut", suite="fin")],
        [GA, "Sa Majesté Grignote Ier reçoit rue Baudrière, tout droit, puis à gauche, puis ça sent la cour. Salissez-vous les pieds avant d'entrer.", dict(nom="fin", effets=["royaume:garde"])],
    ],
    # --- L'audience -----------------------------------------------------------------------------------------------------------
    "audience": [
        [CH, "Silence dans les tuyaux ! Sa Majesté Grignote Ier, roi des rats, prince des croûtes, duc du dessous !"],
        [GR, "Qu'est-ce que c'est que ce grand machin ? On dirait une photo.", dict(humeur="surprise")],
        [R, "", dict(choix=[("« René, duc d'Anjou, roi de Naples, de Sicile et de Jérusalem. »", "titres"), ("« Un roi ne s'incline pas devant un rat. »", "incline"), ("« Jolie couronne. Des capsules ? »", "capsules")])],
        [GR, "Naples, la Sicile, Jérusalem. Et vous y habitez ? Non ? Moi, mon royaume, je dors dedans.", dict(nom="titres", suite="craie", humeur="malice")],
        [GR, "Et un rat ne s'incline pas devant un roi. Nous voilà quittes, et nos deux dos nous remercient.", dict(nom="incline", suite="craie", humeur="malice")],
        [GR, "Limonade, cidre, eau de source. J'ai fait ouvrir les plus belles bouteilles du pays. Par d'autres.", dict(nom="capsules", suite="craie", humeur="gaie")],
        [R, "Ces couronnes à la craie, sur les plaques, c'est donc vous ?", dict(nom="craie")],
        [GR, "Quatorze plaques, quatorze couronnes. C'est pourtant clair : ici commence chez moi."],
        [R, "J'avais cru qu'elles étaient pour moi."],
        [GR, "C'est le métier qui veut ça.", dict(humeur="malice")],
        [GR, "Mais vous tombez bien, mon grand cousin. J'ai un ennemi. Il est gros, il est mou, il ronfle, et il bouche la rue Baudrière.", dict(humeur="severe")],
        [CH, "Le Gras, Majesté."],
        [GR, "Le Gras ! Ceux d'en haut jettent leur huile de friture, leurs lingettes et leurs cotons-tiges. En bas, tout ça se retrouve. Ça se plaît. Et un matin, ça ouvre un oeil."],
        [R, "", dict(choix=[("« J'ai tenu des sièges. Un bouchon ne me fait pas peur. »", "siege"), ("« Et si on lui demandait poliment ? »", "poli")])],
        [GR, "Un siège ! Justement, c'est de là qu'il vient.", dict(nom="siege", suite="plan", humeur="malice")],
        [GR, "On a envoyé un ambassadeur. Il a fait « blorp ». Pas l'ambassadeur, le Gras. L'ambassadeur, il est resté collé trois jours.", dict(nom="poli", suite="plan", humeur="las")],
        [GR, "Il faut une chasse royale. Trois vannes ouvertes ensemble : place Freppel, à l'Académie, et au puits du Bout-du-Monde. Toute l'eau d'un coup, et bonsoir.", dict(nom="plan")],
        [GR, "Mes sujets n'ont pas les bras qu'il faut. Vous, vous avez des bras ridicules, mais longs."],
        [R, "Et que gagne le roi René, dans cette affaire de plomberie ?"],
        [GR, "Un traité. Entre rois. Vous gardez le dessus, je garde le dessous, et toutes mes plaques s'ouvriront sous vos pas. C'est mieux que Naples : vous y serez déjà.", dict(humeur="gaie")],
        [R, "Soit. Que l'on prépare la musique. Je vais tirer la chasse.", dict(effets=["royaume:vannes"])],
    ],
    "grignote_vannes": [
        [GR, "Freppel, l'Académie, le Bout-du-Monde. Je le redis lentement : je sais que chez vous, là-haut, l'air est rare."],
    ],
    "grignote_vannes_2": [
        [CH, "Sa Majesté compte sur ses doigts, et il lui reste des vannes."],
        [GR, "J'ai huit doigts, trois vannes et zéro patience. Tournez, mon cousin, tournez."],
    ],
    "grignote_baignoire": [
        [GR, "Vous entendez ? Ça gargouille jusque dans mon trône. L'eau est prête. Elle vous attend au Ralliement, avec un bateau.", dict(humeur="surprise")],
        [R, "On m'a parlé d'une baignoire."],
        [GR, "Un bateau qui a renoncé. Ne lui en parlez pas, elle est sensible."],
    ],
    # --- La baignoire ------------------------------------------------------------------------------------------------------------
    "pilote": [
        [PI, "Modèle 1909. Deux robinets, une pomme de douche, un canard à la proue. Elle n'a coulé qu'une fois. En même temps, c'est une baignoire."],
        [PI, "Vous penchez à gauche, vous penchez à droite, vous attrapez les canards : ce sont nos taxes. Si vous voyez le Gras, ne freinez pas. De toute façon, il n'y a pas de frein.", dict(humeur="malice")],
        [R, "", dict(choix=[("« Larguez les amarres ! »", "oui"), ("« Un instant. J'ai oublié d'avoir peur. »", "non")])],
        [PI, "Hop là ! Musique !", dict(nom="oui", suite="", humeur="gaie", effets=["royaume:embarquer"])],
        [PI, "Prenez votre temps. Elle part toutes les heures, ou quand ça déborde.", dict(nom="non", suite="")],
    ],
    "pilote_encore": [
        [PI, "Encore un tour ? L'eau est bonne. Enfin, elle est là.", dict(autres=["La baignoire est rincée, les canards sont relâchés. On vous attend.", "Le dernier passager a voulu garder un robinet. On fouille à l'arrivée.", "Ils ont remis des canards. Des jaunes, et un qui se prend pour vous."])],
        [R, "", dict(choix=[("« Larguez les amarres ! »", "oui"), ("« Une autre fois. »", "non")])],
        [NA, "", dict(nom="oui", suite="", effets=["royaume:embarquer"])],
        [NA, "", dict(nom="non", suite="")],
    ],
    # --- Le traité, au Port-Ligny d'en dessous -------------------------------------------------------------------------------------------
    "traite": [
        [RG, "J'ai entendu « blorp » jusqu'à la gare. C'était vous ?", dict(humeur="surprise")],
        [R, "C'était lui. C'est fini."],
        [GR, "Le Gras n'est plus. Le silure de la Maine n'aura pas faim avant 2031. C'est un jour de fête, et de courants d'air.", dict(humeur="gaie")],
        [CH, "Lecture du traité des Deux Rois. Article premier. Le dessus est à René, le dessous est à Grignote."],
        [RG, "Et le milieu ?", dict(humeur="severe")],
        [R, "", dict(choix=[("« Le milieu est à la Régie. »", "regie"), ("« Le milieu est à moi aussi. »", "moi"), ("« Quel milieu ? »", "quel")])],
        [RG, "Enfin un roi qui lit les plans.", dict(nom="regie", suite="deux", humeur="gaie")],
        [RG, "Parfait. Je vous envoie la facture des pompes. C'est quatre millions.", dict(nom="moi", humeur="malice")],
        [R, "Le milieu est à la Régie.", dict(suite="deux")],
        [RG, "Celui où passent l'eau, le gaz, le courant et mes genoux.", dict(nom="quel")],
        [R, "Je vous le laisse. Vos genoux l'ont mérité.", dict(suite="deux")],
        [CH, "Article deux. On ne jette plus de lingettes. Même celles où il est écrit qu'on peut.", dict(nom="deux")],
        [GR, "Article trois. Toutes mes plaques s'ouvriront sous les pas de mon cousin René, dans les deux sens. Signez là, là, et sur le fromage."],
        [R, "C'est le premier traité que je signe sans perdre une province."],
        [GR, "Gardez aussi la baignoire. Un roi sans marine, c'est triste.", dict(humeur="gaie", effets=["royaume:fini"])],
    ],
    # --- Le dernier fidèle ----------------------------------------------------------------------------------------------------------------
    "taurin_rencontre": [
        [TA, "Enfin ! Vous êtes en retard. De seize siècles, à la louche.", dict(humeur="surprise")],
        [R, "", dict(choix=[("« Personne ne m'attendait. »", "non"), ("« Qui es-tu, vieil homme au bonnet mou ? »", "qui")])],
        [TA, "Moi non plus, ce n'est pas vous que j'attendais. J'attends les autres.", dict(nom="non", suite="dejeuner")],
        [TA, "Taurin, gardien du Soleil Invaincu. Je suis invaincu aussi. Personne n'est venu essayer.", dict(nom="qui", suite="dejeuner")],
        [TA, "Ils ont dit qu'ils revenaient après le déjeuner. C'était sous l'empereur Théodose. C'est un long déjeuner.", dict(nom="dejeuner")],
        [R, "Et depuis ce déjeuner ?"],
        [TA, "Depuis, je remplis la lampe et je secoue les coussins. Mais j'ai perdu les sept grades : sept jetons de bronze. Ça roule, le bronze, quand on a le temps.", dict(humeur="las")],
        [TA, "Le Corbeau, l'Époux, le Soldat, le Lion, le Perse, le Messager du Soleil, le Père. S'il y en a un sous vos pieds, rapportez-le-moi."],
        [TA, "Sans eux, la cérémonie ne vaut rien. Avec eux, elle ne vaut pas grand-chose, mais elle est jolie.", dict(humeur="gaie", effets=["royaume:grades"])],
    ],
    "taurin_grade_1": [[TA, "Le Corbeau ! C'est par lui qu'on commence. On lui fait porter les plats.", dict(humeur="surprise")]],
    "taurin_grade_2": [[TA, "L'Époux ! Il portait un voile et une lampe. On n'a jamais su avec qui il était marié.", dict(humeur="gaie")]],
    "taurin_grade_3": [[TA, "Le Soldat ! On lui tendait une couronne, et il devait la refuser. Vous, vous auriez raté l'examen.", dict(humeur="malice")]],
    "taurin_grade_4": [[TA, "Le Lion ! On lui versait du miel sur les mains. Il n'a plus jamais lâché une poignée de porte.", dict(humeur="gaie")]],
    "taurin_grade_5": [[TA, "Le Perse ! Gardien des fruits. Il a tout mangé.", dict(humeur="las")]],
    "taurin_grade_6": [[TA, "Le Messager du Soleil ! Il courait devant. Très loin devant. On ne l'a pas revu.", dict(humeur="surprise")]],
    "taurin_grade_7": [[TA, "Le Père ! C'est le plus haut grade. Il a droit au coussin qui n'est pas troué.", dict(humeur="gaie")]],
    "taurin_fin": [
        [TA, "Sept. Ils y sont tous. Fermez la porte. Il n'y a pas de porte ? Fermez les yeux, alors.", dict(humeur="surprise")],
        [TA, "Par le Corbeau, par le Lion, par le bonnet qui penche : vous voilà Père, Messager, et responsable de la lampe."],
        [R, "J'ai déjà beaucoup de titres, brave homme."],
        [TA, "Celui-ci éclaire.", dict(humeur="malice", effets=["royaume:lumiere"])],
        [TA, "Votre lanterne portera plus loin, maintenant. Et si vous croisez les autres, dites-leur que j'ai gardé du pain. Il est un peu ferme.", dict(humeur="gaie")],
    ],
    # --- La Confrérie ------------------------------------------------------------------------------------------------------------------------
    "celestin_rencontre": [
        [CE, "Entrez, entrez ! Sur la pointe des pieds : il y en a qui vieillissent."],
        [R, "", dict(choix=[("« Qui donc ? »", "qui"), ("« Je viens goûter. »", "gouter")])],
        [CE, "Le vin, Majesté. Et moi. Mais moi, ça ne fait pas monter le prix.", dict(nom="qui", suite="maitre", humeur="malice")],
        [CE, "Goûter ! Il a dit le mot ! On n'avait pas eu de vocation depuis 1998.", dict(nom="gouter", suite="maitre", humeur="gaie")],
        [CE, "Célestin Goulot, grand maître de la Confrérie du Goulot Sec. Nous sommes trois. Les deux autres sont au régime.", dict(nom="maitre")],
        [CE, "Pour entrer, c'est trois verres, les yeux bandés. On goûte, on recrache, on dit ce que c'est. Si vous trouvez, vous êtes des nôtres. Si vous ne trouvez pas, aussi, mais on aura ri."],
        [R, "", dict(choix=[("« Bandez-moi les yeux. »", "un"), ("« Plus tard. J'ai un royaume sur le feu. »", "non")])],
        [CE, "Le vin attend très bien. C'est même son métier.", dict(nom="non", suite="")],
        [CE, "Premier verre. Blanc, sec, avec un caillou au fond de la voix.", dict(nom="un")],
        [R, "", dict(choix=[("« Un savennières. »", "un_oui"), ("« De l'eau de Maine. »", "un_non"), ("« Du caillou. »", "un_caillou")])],
        [CE, "Savennières ! Ça pousse sur du schiste, ça a le caractère d'un escalier. Bravo.", dict(nom="un_oui", suite="deux", humeur="surprise", effets=["royaume:verre"])],
        [CE, "Un savennières, Majesté. L'eau de Maine, c'est le verre d'à côté. Il sert à rincer.", dict(nom="un_non", suite="deux", humeur="las")],
        [CE, "Presque ! C'est un savennières : du caillou, mais qui a fait des études.", dict(nom="un_caillou", suite="deux", humeur="malice")],
        [CE, "Deuxième verre. Doré, doux, il a dormi tard sur les coteaux.", dict(nom="deux")],
        [R, "", dict(choix=[("« Du sirop pour la toux. »", "deux_sirop"), ("« Un coteaux-du-layon. »", "deux_oui"), ("« Un dimanche. »", "deux_dimanche")])],
        [CE, "Il soigne aussi, mais il ne faut pas le dire : c'est un layon.", dict(nom="deux_sirop", suite="trois", humeur="malice")],
        [CE, "Un layon ! Le raisin attend le brouillard pour devenir parfait. J'ai essayé, ça ne marche que sur le raisin.", dict(nom="deux_oui", suite="trois", humeur="gaie", effets=["royaume:verre"])],
        [CE, "C'est un layon, mais je note « dimanche » dans le grand livre. C'est mieux.", dict(nom="deux_dimanche", suite="trois", humeur="surprise")],
        [CE, "Dernier verre. Attention, il est traître. Rouge, il sent la fraise et le cartable.", dict(nom="trois")],
        [R, "", dict(choix=[("« De l'encre. »", "trois_encre"), ("« Un devoir de vacances. »", "trois_devoir"), ("« Un anjou rouge. »", "trois_oui")])],
        [CE, "Pas loin ! C'est un anjou rouge. Avec l'encre, on a signé l'étiquette.", dict(nom="trois_encre", suite="fin", humeur="malice")],
        [CE, "C'est un anjou rouge, rendu en retard, mais très bien rédigé.", dict(nom="trois_devoir", suite="fin", humeur="gaie")],
        [CE, "Anjou rouge ! Du cabernet franc, comme moi : franc, et un peu bouchonné.", dict(nom="trois_oui", suite="fin", humeur="surprise", effets=["royaume:verre"])],
        [CE, "Levez la main droite. Non, l'autre, celle qui tient le mur. René, vous êtes chevalier du Goulot Sec. Voici le tastevin. Il ne sert à rien, il est donc officiel.", dict(nom="fin", humeur="gaie", effets=["royaume:confrerie"])],
        [CE, "Et maintenant, on boit de l'eau. C'est la règle numéro deux. La règle numéro un, personne ne s'en souvient."],
    ],
    "celestin_retour": [
        [CE, "Revoilà le roi ! On s'y met ?"],
        [R, "", dict(choix=[("« Bandez-moi les yeux. »", "@celestin_rencontre.un"), ("« Pas encore. »", "non")])],
        [CE, "Je rebouche. Je suis très bon pour reboucher.", dict(nom="non", suite="")],
    ],
    # --- Sa tombe ------------------------------------------------------------------------------------------------------------------------------
    "tombe": [
        [R, "Tiens. C'est moi."],
        [R, "J'y suis avec Isabelle. Elle m'y attendait depuis vingt-huit ans. Je n'ai jamais été très ponctuel."],
        [R, "Pas un nom, pas une fleur de lys. Des stalles posées dessus, du carrelage, et des visiteurs qui cherchent la sortie."],
        [R, "En 1895, quelqu'un a soulevé la dalle. Il a regardé, il a pris des notes, il a refermé. C'est la visite la plus polie qu'on m'ait faite."],
        [R, "", dict(choix=[("« Bonjour, moi. Vous avez maigri. »", "maigri"), ("« Isabelle, je suis en retard. Je vous expliquerai. »", "isabelle"), ("(Se taire.)", "taire")])],
        [R, "Et toujours cette manie de rester couché quand on vous parle.", dict(nom="maigri", suite="fin")],
        [R, "Il y a eu une potion, un pigeon et un tramway. Vous auriez ri. Vous riiez toujours avant moi.", dict(nom="isabelle", suite="fin")],
        [NA, "Le roi se tait. Celui d'en dessous aussi. Ils se comprennent très bien.", dict(nom="taire", suite="fin")],
        [R, "Allons. On ne règne pas longtemps en regardant ses pieds. Surtout ceux-là.", dict(nom="fin", effets=["royaume:tombe"])],
    ],
    "livre_d_or": [
        [NA, "Un livre d'or, une plume, une page blanche. Personne n'a encore osé."],
        [R, "", dict(choix=[("Écrire : « Très bien situé. Un peu calme. »", "a"), ("Écrire : « Il manque une fenêtre. »", "b"), ("Écrire : « Je reviendrai. Forcément. »", "c")])],
        [NA, "La plume gratte. L'encre sèche. C'est signé : « l'occupant ».", dict(nom="a", suite="", effets=["royaume:signe_1"])],
        [NA, "La plume gratte. L'encre sèche. Le roi ajoute « côté sud », et souligne.", dict(nom="b", suite="", effets=["royaume:signe_2"])],
        [NA, "La plume gratte. L'encre sèche. Quelque part, une bougie a eu un frisson.", dict(nom="c", suite="", effets=["royaume:signe_3"])],
    ],
}

# Ce que chacun dit quand il n'a plus rien d'urgent : une petite scène à chaque visite, jamais deux fois la même, puis plus
# rien (il fait autre chose : `silence`, dit par le narrateur, sans remise).
CAUSERIES = {
    "grignote": [
        [[GR, "Racontez-moi le dessus, mon cousin. Est-ce vrai que le ciel ne tient à rien ?"], [R, "", dict(choix=[("« À rien. On s'y fait. »", "a"), ("« Il tient aux clochers. »", "b")])],
         [GR, "Quelle horreur. Et vous dormez là-dessous ? Vous êtes très brave, ou très mal logé.", dict(nom="a", suite="")],
         [GR, "Voilà. C'est ce que je dis à mes enfants : ne touchez pas aux clochers.", dict(nom="b", suite="")]],
        [[GR, "J'ai quatre-vingts kilomètres de couloirs, et pas un placard. Vous avez des placards, vous ?"], [R, "J'ai eu des oubliettes."], [GR, "C'est un placard pour les gens. Je note l'idée, je n'en suis pas fier.", dict(humeur="malice")]],
        [[CH, "Sa Majesté a inventé un impôt sur les miettes."], [GR, "Une miette sur dix. La neuvième, je la rends : j'ai un coeur.", dict(humeur="gaie")], [R, "Moi, c'était le sel."], [GR, "Le sel ! Et on vous a laissé mourir dans votre lit ?", dict(humeur="surprise")]],
        [[GR, "On m'a dit que vous écriviez des livres. Sur les tournois. Je les ai lus."], [R, "Vous savez lire ?"], [GR, "Je les ai lus avec les dents. Le chapitre trois est un peu sec.", dict(humeur="malice")]],
        [[GR, "Mon trésorier prétend que je suis riche. J'ai deux cents pièces d'un centime et une montre qui a raison deux fois par jour."], [R, "Mon trésorier disait la même chose. Il est parti avec la montre."]],
        [[GR, "Dites-moi, entre rois. La couronne, le soir, vous la posez où ?"], [R, "", dict(choix=[("« Sur l'oreiller. »", "a"), ("« Je ne l'enlève pas. »", "b")])],
         [GR, "Moi aussi. Et le matin, on a la marque. C'est à ça qu'on se reconnaît.", dict(nom="a", suite="")],
         [GR, "Prudent. Moi, on me l'a échangée une fois contre un bouchon de shampoing. Personne n'a rien vu.", dict(nom="b", suite="", humeur="las")]],
    ],
    "taurin": [
        [[TA, "Vous n'auriez pas croisé un déjeuner ? Il est parti par là, avec tout le monde."]],
        [[TA, "Ce taureau, sur le mur, il n'a jamais bougé. Je le surveille depuis Théodose. Il finira par craquer.", dict(humeur="malice")]],
        [[TA, "J'ai entendu passer un dragon, là-haut."], [R, "C'est le tramway."], [TA, "Un dragon qui s'arrête à toutes les stations. C'est bien le dragon qu'on mérite.", dict(humeur="las")]],
        [[TA, "Il y avait des clous dans la première salle. Un architecte les a comptés, et il est reparti content. Depuis, je compte aussi."]],
        [[TA, "Les banquettes, c'est pour manger couché. On a inventé l'indigestion, et la conversation."], [R, "On m'a fait roi pour moins que ça."]],
    ],
    "celestin": [
        [[CE, "Chaque bouteille a son petit nom. Celle-là, c'est Yvette. On ne boira jamais Yvette.", dict(humeur="gaie")]],
        [[CE, "Le secret d'une bonne cave, c'est le noir, le frais et le silence. Ma femme dit que c'est aussi le secret d'un bon mari."]],
        [[CE, "Vous jouez à la boule de fort ? Le terrain est creux, la boule est de travers, et on y va en chaussons. C'est le seul sport où je suis favori.", dict(humeur="malice")]],
        [[CE, "J'ai reçu un inspecteur, l'an dernier. Il est entré par la grande porte, il est ressorti par le tonneau."], [R, "Vivant ?"], [CE, "Souple.", dict(humeur="gaie")]],
        [[CE, "Une goutte s'est échappée du foudre, ce matin. Je l'ai rattrapée. À la langue. C'est mon métier, Majesté.", dict(humeur="gaie")]],
    ],
    "garde": [
        [[GA, "Rien à signaler. J'ai signalé qu'il n'y avait rien, et on m'a dit de ne pas le signaler."]],
        [[GA, "Une fourchette, c'est quatre lances pour le prix d'une. Les croisés n'y avaient pas pensé."]],
        [[GA, "Un chat ! … Ah non. C'est votre cape.", dict(humeur="surprise")]],
    ],
}
SILENCES = {
    "grignote": ["Sa Majesté Grignote Ier fait la sieste. Un page tient sa couronne à deux mains.", "Le roi des rats compte ses boutons. On ne dérange pas un roi qui compte.", "Grignote Ier salue d'un doigt, et retourne à son fromage."],
    "taurin": ["Taurin secoue un coussin. Il en sort un peu d'Empire romain.", "Taurin écoute l'escalier. Personne. Il hausse les épaules, et recommence.", "Taurin a mis le couvert pour douze, comme tous les jours."],
    "celestin": ["Célestin colle son oreille contre un tonneau et fait signe de se taire. Le tonneau a la parole.", "Célestin étiquette une bouteille, relit, et rit tout seul.", "Célestin Goulot goûte, recrache, note. Il manque de cible, pas de talent."],
    "garde": ["Le garde regarde droit devant lui. C'est-à-dire vos genoux.", "Le garde présente la fourchette. Une olive est restée dessus."],
    "regine": ["Régine Siphon mange un sandwich au bord du trou, les jambes dans le vide. Elle fait signe que tout va bien.", "Régine note l'heure, le temps et l'odeur. Les trois sont moyens.", "Régine a repris son parasol, son tabouret et sa bouteille isotherme. L'administration veille."],
}
CAUSERIES["regine"] = [
    [[RG, "J'ai retrouvé un dentier, hier. Il souriait. Je l'ai remis là où il était.", dict(humeur="gaie")]],
    [[RG, "Les gens croient que tout disparaît. Rien ne disparaît, Majesté. Ça vient me voir."], [R, "Vous parlez comme un confesseur."], [RG, "Même métier. Moi, j'ai des bottes.", dict(humeur="malice")]],
    [[RG, "Quand il pleut sur la place, ici ça monte en dix minutes. C'est pour ça qu'on ne descend jamais seule, et jamais sans avoir regardé le ciel.", dict(humeur="severe")]],
    [[RG, "Vous avez vu mon parasol ? On m'a demandé si je vendais des glaces. J'ai dit oui. J'ai été très déçue de moi."]],
]

# Les courtisans : on leur parle une fois ou deux. Dans l'ordre des rats de la cour (rat_1…).
COURTISANS = {
    "rat_1": ["Garde de la cour", ["Garde de la cour : « On ne touche pas aux chaussettes. Elles sont classées. »", "Garde de la cour : « Vous êtes trop grand pour le protocole. On va plier le protocole. »"]],
    "rat_2": ["Dame Rillette", ["Dame Rillette : « Cette robe ? Un mouchoir de bonne famille. Il a pleuré à deux mariages. »", "Dame Rillette : « On dit que là-haut, vous portez les chaussettes par deux. Quel gâchis. »"]],
    "rat_3": ["Bourgeois Croûton", ["Bourgeois Croûton : « J'ai un trois pièces dans une botte. Vue sur le lacet. »", "Bourgeois Croûton : « Le quartier change. Avant, on avait du beurre. Maintenant, tout est allégé. »"]],
    "rat_7": ["Le batteur", ["Le batteur : « On joue tout à l'oreille. Surtout la mienne, elle est percée. »"]],
    "rat_8": ["Le percussionniste", ["Le percussionniste : « La boîte de sardines, c'est un la. La boîte de thon, on n'est pas d'accord. »"]],
    "rat_9": ["Le chambellan", ["Le chambellan : « Vos titres tiennent sur une page. Ceux de Sa Majesté tiennent sur le rouleau entier. »", "Le chambellan : « J'annonce, je désannonce, et entre les deux, j'essuie. »"]],
}
