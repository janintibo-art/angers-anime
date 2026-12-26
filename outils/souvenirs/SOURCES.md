# Les vrais souvenirs du roi René : d'où ils viennent

Le roi raconte des épisodes de sa vraie vie, à l'endroit où ils se sont passés (`donnees/souvenirs.json`, `scripts/souvenirs.gd`).
Trois mentions, et pas une de plus :

- **Vrai** : l'épisode est écrit dans un document d'époque, ou établi par des historiens cités ici.
- **Légende** : on le raconte depuis longtemps, rien ne le prouve. Le roi le dit, et le jeu l'écrit.
- **On en discute** : les historiens ne sont pas d'accord.

Le ton est celui du roi du jeu : les faits, les dates, les noms et les sommes sont vrais ; ses réflexions sont inventées. Les broderies
(`souvenirs/*.webp`) sont dessinées par `outils/souvenirs/broder.py` : elles ne reprennent aucune image existante.

Les places : quand l'endroit exact existe dans le jeu (la cour du château, la cathédrale, la Baumette, Chanzé, la rue des Lices, les
Cordeliers), l'aiguille y est. Sinon elle est au plus près, ou à un endroit qui y fait penser : la tour Saint-Aubin pour la prison de
Dijon, la rue de la Poissonnerie et ses plaques pour l'aqueduc de Naples, la place Molière pour le mystère de 1456, l'hôtel de ville pour
Louis XI, le boulevard du Général-de-Gaulle pour la croix de Lorraine.

## Les documents

| Nom court | Document |
| --- | --- |
| Comptes | A. Lecoy de la Marche, *Extraits des comptes et mémoriaux du roi René*, 1873 (domaine public) : https://resources.warburg.sas.ac.uk/pdf/cbh210b2212031.pdf |
| Lettre des Sables | Lettre du 29 novembre [1456], corpus Actes princiers : https://actesprinciers.huma-num.fr/pdf/Anjou/latex/anj_re_i_1456_11_29a.pdf |
| Lettre d'Albe | Lettre du 14 janvier 1454, même corpus : https://actesprinciers.huma-num.fr/pdf/Anjou/latex/anj_re_i_1454_01_14a.pdf |
| Ville | Ville d'Angers, « Laissez-vous conter le roi René (1409-1480) » : https://www.angers.fr/vivre-a-angers/culture/patrimoine/angers-patrimoine/ressources/fiches-patrimoine/laissez-vous-conter-le-roi-rene-1409-1480/index.html |
| Reculée | Ville d'Angers, carnet « Reculée » : https://www.angers.fr/fileadmin/user_upload/carnet-reculee-web-pp.pdf |
| Archives | Archives patrimoniales d'Angers, almanach 1401-1500 : https://archives.angers.fr/aide-memoire/angers-en-dates/almanach-d-angers/1401-1500/index.html |
| Département | Archives de Maine-et-Loire, fiche « Le roi René » : https://archives.maine-et-loire.fr/fileadmin/decouvrir_apprendre/offre_pedagogique/fiches_pedagogiques/13_Roi_Rene.pdf |
| Exposition 2009 | Collégiale Saint-Martin, livret de l'exposition du roi René : https://www.collegiale-saint-martin.fr/fileadmin/Expo-evenements/Roi_Rene/Expo-Rene-2009_Collegiale_Livret-visiteur.pdf |
| Cordeliers | Inventaire du patrimoine, couvent des Cordeliers : https://gertrude.paysdelaloire.fr/dossier/pdf/8c32f5ab-865f-4652-bd75-ddb3e59ba87a/couvent-des-cordeliers.pdf |
| Croissant | Hargrett Library, « René d'Anjou and the Order of the Crescent » : https://ctlsites.uga.edu/hargretthoursproject/for-honor-rene-danjou-and-the-order-of-the-crescent ; Inventaire du patrimoine, maison dite du Croissant |
| Haug | H. Haug, « Le Mystère de la Résurrection », *Romania*, 2013 : https://research.dial.uclouvain.be/bitstreams/5488047b-40d7-416d-b399-e970be076cdc/download |
| Naples | https://ilregno2s.blogspot.com/2015/06/this-day-in-history-alfonso-v-of-aragon.html ; https://www.strategypage.com/cic/docs/cic314b.asp |
| Tombes | https://www.tombes-sepultures.com/crbst_1955.html ; https://fr.wikipedia.org/wiki/Jeanne_de_Laval_(1433-1498) ; M. Gaude-Ferragu, 2011, cité par l'article « René d'Anjou » |
| Apocalypse | https://en.wikipedia.org/wiki/Apocalypse_Tapestry ; Département de Maine-et-Loire, « Tapisseries de la cathédrale » |
| Renatus | https://en.wikipedia.org/wiki/Saint_Renatus ; Archives patrimoniales d'Angers, place du Ralliement |
| Tournois | *Le Livre des tournois*, texte et traduction d'E. Bennett, Princeton : https://www.princeton.edu/~ezb/rene/renebook.html et https://www.princeton.edu/~ezb/rene/renenote.html |
| Cœur épris | https://www.universalis.fr/encyclopedie/barthelemy-d-eyck/3-le-coeur-d-amour-epris/ ; https://utpictura18.univ-amu.fr/en/notice/9331-rene-dreams-that-amour-gives-his-heart-to-desir-l-coeur-damour-epris-b-deyck |
| Laval | https://en.wikipedia.org/wiki/Jeanne_de_Laval ; https://en.wikipedia.org/wiki/Calisson |
| Lorraine | https://en.wikipedia.org/wiki/Cross_of_Lorraine ; https://fr.aleteia.org/2020/06/18/des-patriarches-orientaux-a-la-france-libre-la-veritable-histoire-de-la-croix-de-lorraine/ |
| Eau | Archives patrimoniales d'Angers, « L'eau à Angers » : https://archives.angers.fr/fileadmin/user_upload/page_histoire_2025_03_09.pdf |
| Tour de Bar | https://wikiwand.com/en/Palace_of_the_Dukes_of_Burgundy |

## Les vingt-cinq épisodes

| Souvenir | Ce qui est établi | Document |
| --- | --- | --- |
| Né deux fois | **Légende** : l'enfant ressuscité par l'évêque Maurille, les clés retrouvées dans un poisson. L'histoire n'est écrite qu'en 905. L'église Saint-Pierre, elle, a existé : la place du Ralliement a pris sa place | Renatus |
| Les lions | 20 novembre 1450 : deux lions et une lionne ; le boucher Colas Babin fournit un mouton par jour. 11 janvier 1453, mort de Martin. Le lion Dauphin, malade depuis Pâques 1454, est soigné par des barbiers, des chirurgiens et le médecin Séguin, et meurt en juillet. 3 janvier 1461 : Marsault est enterré dans la cour des lions. D'autres lions et des léopards suivent, jusqu'en 1476 | Comptes |
| Guillaume Sebille | Le gardien des lions, étranglé par un léopard le 3 avril 1463, soir des Rameaux ; enterré à Saint-Aignan d'Angers | Comptes |
| La duchesse | Un oiseau en cage, appelé ainsi, mange un demi-quartier de mouton par jour ; mort le 3 juin 1474. Autruches, singes et porc-épic gardés par Gosmes (janvier 1471) | Comptes |
| L'armure | 21 novembre 1459 : de la toile cirée sur seize vitrages de la galerie, parce que l'armure du roi rouillait | Comptes |
| Les fontaines | 1451-1453 : les frères Nicolas, 1 200 écus, une source tarie, une trop faible, une trop basse ; les tuyaux qui restent, contre 100 livres pour réparer les Ponts-de-Cé. L'eau de la Loire coule aux fontaines d'Angers en mars 1856 | Comptes, Ville, Eau |
| Le roi des gardons | Le manoir de Reculée (1466), et le nom que lui donnent les pêcheurs. 16 décembre 1466 : de Reculée, il réclame l'horloge de la Chambre des comptes ; elle part le jour même. **Légende**, et le jeu le dit : la platée d'ablettes du 1er mai | Reculée, Comptes |
| Le retour en tonneau | Mort à Aix le 10 juillet 1480 ; corps enlevé de nuit un an après, par un subterfuge de Jeanne de Laval, dans un tonneau ; arrivé le 18 août 1481, enterré à la cathédrale le 1er octobre | Ville, Tombes |
| Le Roi mort | Au-dessus de son tombeau, pensé dès 1444, un tableau : le roi en squelette. Le caveau, ouvert à la fin du XIXe siècle, n'avait jamais été pillé | Département, Exposition 2009 |
| Le cœur | Son cœur est porté aux Cordeliers, chapelle Saint-Bernardin (1453) ; un morceau du chevet se voit encore | Cordeliers, Ville |
| Le Croissant | Ordre fondé à Angers le 11 août 1448, cinquante chevaliers au plus, devise « Los en croissant ». La maison dite du Croissant, 7 rue des Filles-Dieu, bâtie en 1459-1460 | Croissant |
| Le tournoi | Vers 1460, il écrit et fait peindre le *Livre des tournois* : masses pesées et marquées au fer, menteur et usurier sur leur selle posée sur la barrière, voile de la « Merci des dames ». Rien ne prouve que ce tournoi ait eu lieu | Tournois |
| Mon roman | 1457 : *Le Livre du Cœur d'Amour épris*. Amour prend le cœur du roi endormi ; Cœur part avec Désir vers Douce Merci, par la forêt de Longue Attente. Le manuscrit de Vienne est peint par Barthélemy d'Eyck | Cœur épris |
| Les petits gâteaux du mariage | Vrai : le mariage avec Jeanne de Laval, abbaye Saint-Nicolas d'Angers, 10 septembre 1454. **Légende** : le calisson inventé pour la dérider ; le mot se lit en Italie dès le treizième siècle | Laval |
| Le mystère de 1456 | La Résurrection jouée à Angers les 29, 30 et 31 mai 1456 ; dix écus d'or à Pierre de Hurion pour habiller les personnages | Haug |
| Triboulet | Vrai fou du roi, attesté de 1448 à 1479, habillé « comme un prince ». **On en discute** : il aurait écrit la Farce de maître Pathelin | Haug |
| Naples | Assiégé, il perd la ville dans la nuit du 1er au 2 juin 1442 : environ deux cents soldats entrent par l'aqueduc et sortent d'un puits | Naples |
| La prison de Dijon | Pris à Bulgnéville le 2 juillet 1431, captif jusqu'en 1437 ; libéré sur parole en 1432 contre ses deux fils en otages, rappelé, il y retourne. Il logeait dans la tour de Bar, toujours debout | Ville, Tour de Bar, https://en.wikipedia.org/wiki/Ren%C3%A9_of_Anjou |
| Louis XI | 1474 : son neveu confisque le duché, le rend en 1476 et garde la mairie. Il ne revient pas : parti en 1471 | Ville |
| La tapisserie | Commandée par son grand-père Louis Ier d'Anjou ; léguée à la cathédrale (testament du 22 juillet 1474) ; 1782, mise en vente sans preneur ; paillassons, orangers, écuries ; rachetée 300 francs par l'évêque, monseigneur Angebault | Apocalypse |
| Yolande | Sa fille n'était pas aveugle, malgré l'opéra *Iolanta* de Tchaïkovski (18 décembre 1892), tiré d'une pièce danoise de 1845. Elle hérite de la Lorraine en 1473 et la cède à son fils | https://en.wikipedia.org/wiki/Yolande,_Duchess_of_Lorraine ; https://en.wikipedia.org/wiki/Iolanta |
| La croix à deux étages | La croix d'Anjou, portée par les ducs depuis le quatorzième siècle ; René II de Lorraine, son petit-fils, la met sur son drapeau en 1477 ; un officier de marine la propose au général de Gaulle en 1940 | Lorraine |
| Le bon roi René | Né au château d'Angers le 16 janvier 1409. Le « bon roi René » vient de Jean de Bourdigné, 1529. **On en discute** : un prince lettré, et très dépensier. Shakespeare se moque de sa pauvreté dans *Henri VI* | Ville |
| La Baumette | Première pierre le 25 octobre 1452, à l'image de la Sainte-Baume de Provence | Archives |
| Les treilles d'Albe | D'Albe, en Italie, il écrit de soigner les treilles et les jardins du château, de Chanzé et du Pont-de-Cé | Lettre d'Albe |

## Écarté, faute de preuve

L'enlèvement de Yolande, la Baillée des filles, Jeanne d'Arc réclamant René, la perdrix peinte, les calissons : on les lit partout, aucun
document consulté ne les confirme. Le jeu n'en parle pas, ou les donne pour des légendes.

Vrai aussi, et gardé pour une autre fois : les nattes réclamées des Sables-d'Olonne pour Noël (Lettre des Sables), le renard blanc de 1454,
les trois lions envoyés par Florence en 1455, les sangliers des fossés partis pour Bellepoule en 1464, le dromadaire, le Pas de Saumur en
1446 (Comptes), les chiens de Marguerite d'Anjou en 1482.

## La Maison d'Adam

Dossier de l'Inventaire IA49001041 : https://www.angers.fr/ressources_opendata/merimee/IA49001041.html. Bois abattus en 1491, pour un
apothicaire ; Adam et Ève décrochés à la Révolution, l'arbre est resté ; façade remaniée vers 1814, pignon rendu en 1951-1954 ; restauration
en 2022. Le roi René était mort depuis onze ans quand on a coupé les chênes.
