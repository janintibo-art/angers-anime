"""La musique de la quête 8, « La traversée des pigeons syndiqués » : une marche de fanfare, en ré majeur, pour une haie d'honneur.

Un basson qui marche en canard, une clarinette qui se rengorge, des cuivres pour les grands jours, et deux notes de basson qui font
« rou, rou » à chaque fin de phrase. Le thème du roi passe au milieu, en majeur : pour une fois, on lui ouvre le chemin.
"""
from solfege import Note, broder, decaler, frapper, gonfler, grille, lire, plaquer, piquer
from studio import Morceau, finir

ALLURE, MESURE = 104, 4.0
MARCHE = "a4 a8. a16 d'4 a | b8. c#'16 d'8 b a2 | g4 g8. b16 a4 f# | e8. f#16 g8 e a,2 | a4 a8. a16 d'4 f#' | e'8. d'16 c#'8 b a2 | b8 d' c#' b a g f# e | d4 f#8. e16 d4 r |"
MARCHE_G = "D . | G D | G D | A . | D . | A . | G A | D . |"
ROI = "d'2 e4 f# | b4. a8 a2 | a4 b c#' a | f#2 d'2 | a2 d'4. c#'8 | b4 a g e | f#4 g8 f# e4 c# | d1 |"
ROI_G = "D . | G D | A . | D . | D . | G . | D A | D . |"


def haie(a):
    m = Morceau(a, ALLURE, MESURE, "cour", 230)
    pas = lambda ou, fois, f=0.5: decaler(frapper("D.t.D.tt", fois, 0.5, f), ou)
    basse = lambda g, f=0.55: decaler(broder(g[0], "0 2 0 2", 38, 1.0, f, 0.55), g[1])
    # Quatre coups de tambour, tout seuls : on se met en rang.
    m.jouer("tabor", gonfler(frapper("D.ttDdDd", 1, 0.5, 0.55), 0.6, 1.0), 0.40, 0.0, 0.2)
    # La marche, une première fois : basson, clarinette, contrebasse. Sérieux comme un ministre.
    t = 4.0
    g = grille(MARCHE_G, MESURE)
    m.jouer("clarinette", decaler(lire(MARCHE, 4, MESURE, 0.58), t), 0.62, 0.18, 0.28)
    m.jouer("basson", decaler(piquer(lire(MARCHE, 2, MESURE, 0.55), 0.7), t), 0.50, -0.22, 0.25)
    m.jouer("contrebasse_pizz", basse((g, t)), 0.80, 0.0, 0.12)
    m.jouer("tabor", pas(t, 8, 0.42), 0.26, 0.05, 0.2)
    m.jouer("cor", decaler(plaquer(g, 50, 2, 0.32, 0.9), t), 0.24, -0.35, 0.35)
    for mesure in (1, 3, 5):                                        # « rou, rou »
        m.jouer("basson", [Note(t + mesure * 4 + 2.0, 0.6, 50, 0.6), Note(t + mesure * 4 + 3.0, 0.9, 47, 0.6)], 0.62, -0.3, 0.25)
    # Le roi passe : les cuivres prennent son thème, la clarinette voltige au-dessus.
    t = 36.0
    r = grille(ROI_G, MESURE)
    m.jouer("cor", decaler(lire(ROI, 3, MESURE, 0.62), t), 0.52, -0.18, 0.35)
    m.jouer("saqueboute", decaler(lire(ROI, 2, MESURE, 0.55), t), 0.40, 0.22, 0.3)
    m.jouer("violons", decaler(lire(ROI, 4, MESURE, 0.42), t), 0.34, 0.1, 0.4, 1.0)
    m.jouer("flute_soprano", decaler(broder(r, "0 2 3 4 3 2 4 3", 74, 0.5, 0.40, 0.7), t), 0.30, 0.35, 0.3)
    m.jouer("contrebasse_pizz", basse((r, t), 0.6), 0.86, 0.0, 0.12)
    m.jouer("tabor", pas(t, 8, 0.5), 0.32, 0.05, 0.2)
    m.jouer("cymbalettes", [Note(t + 8 * k, 1, 60, 0.4, "d") for k in range(4)], 0.16, 0.3, 0.4)
    # Tout le monde, la marche encore : la fanfare entière, le glockenspiel en plus.
    t = 68.0
    m.jouer("trompette", decaler(lire(MARCHE, 4, MESURE, 0.55), t), 0.34, 0.14, 0.32)
    m.jouer("clarinette", decaler(lire(MARCHE, 4, MESURE, 0.55), t), 0.44, 0.24, 0.28)
    m.jouer("glock", decaler(lire(MARCHE, 5, MESURE, 0.42), t), 0.22, 0.36, 0.3)
    m.jouer("basson", decaler(piquer(lire(MARCHE, 2, MESURE, 0.6), 0.7), t), 0.48, -0.24, 0.25)
    m.jouer("cor", decaler(plaquer(g, 50, 3, 0.42, 0.9), t), 0.32, -0.35, 0.35)
    m.jouer("violons", decaler(plaquer(g, 66, 3, 0.36, 1.0), t), 0.26, 0.0, 0.4, 1.0)
    m.jouer("contrebasse_pizz", basse((g, t), 0.62), 0.86, 0.0, 0.12)
    m.jouer("tabor", pas(t, 8, 0.55), 0.34, 0.05, 0.2)
    m.jouer("mains", decaler(frapper("..t...t.", 8, 0.5, 0.42), t), 0.18, -0.1, 0.2)
    # « Rou, rou. » Et le point final.
    t = 100.0
    m.jouer("basson", [Note(t, 0.8, 50, 0.6), Note(t + 1, 0.8, 47, 0.6)], 0.66, -0.25, 0.3)
    m.jouer("clarinette", [Note(t, 0.8, 62, 0.5), Note(t + 1, 0.8, 59, 0.5)], 0.46, 0.2, 0.3)
    for nom, hauteurs, fort in (("cor", (50, 57, 62), 0.42), ("violons", (66, 69, 74), 0.34), ("contrebasse_pizz", (38,), 0.9), ("glock", (86,), 0.28)):
        m.jouer(nom, [Note(t + 2, 2.4, h, 0.62) for h in hauteurs], fort, 0.0, 0.4)
    m.jouer("tabor", [Note(t + 2, 1, 60, 0.8, "d")], 0.42, 0.0, 0.3)
    return finir(m.rendre(2.4, pile=True), -17.5)


AIRS = {"syndicat_haie": haie}
