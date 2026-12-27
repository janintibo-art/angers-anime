"""La musique de la quête 7, « Le tram qui refuse de travailler » : une ritournelle de quatre mesures, en mi bémol, comme le dit le billet.

  z_1 à z_4      ses quatre morceaux, un par un : ce qu'on entend en touchant une pièce du pupitre
  z_ritournelle  les quatre dans l'ordre, avec un vrai petit orchestre de quai
  z_depart       quatre coups de baguette, puis la ritournelle deux fois : de quoi battre la mesure (un coup tous les deux temps)
  z_voyage       cinq siècles et demi à reculons : deux mesures pour démarrer, puis quatre mesures par siècle. L'allure et la longueur
                 des siècles sont celles de scripts/voyage_z.gd (HALTE = quatre mesures) : la musique change avec la fenêtre
"""
from solfege import Note, broder, decaler, forcer, frapper, garder, gonfler, grille, lire, plaquer, piquer, transposer
from studio import Morceau, finir

ALLURE, MESURE = 112, 4.0
MORCEAUX = ["e-4 b-8 e- g4 b-", "a-4 f8 a- g2", "f4 d8 f b-4 a-", "g8 f d4 e-2"]
ACCORDS = "E- . | F B- | B- . | B- E- |"
# Les basses, à la main : une noire sur deux, comme un train.
BASSE = "e-4 b-, g, b-, | f b-, e- b-, | b-, f d f | b-, b-, e- e-, |"
CONTRE = "r8 <g b-> r <g b-> r <g b-> r <g b-> | r <a- c'> r <a- d'> r <g b-> r <g b-> | r <a- d'> r <a- d'> r <a- d'> r <a- d'> | r <a- d'> r <a- d'> r <g b-> <g b->4 |"


def chant(octave=5, force=0.6, de=0, a=4):
    return garder(lire(" | ".join(MORCEAUX) + " |", octave, MESURE, force), de * MESURE, a * MESURE)


def morceau(k):
    def air(a):
        m = Morceau(a, ALLURE, MESURE, "salle", 200 + k)
        n = decaler(chant(5, 0.62, k, k + 1), -k * MESURE)
        m.jouer("glock", n, 0.50, 0.1, 0.25)
        m.jouer("flute_soprano", forcer(transposer(n, 0), 0.9), 0.62, -0.1, 0.25)
        m.jouer("contrebasse_pizz", decaler(garder(lire(BASSE, 2, MESURE, 0.5), k * MESURE, (k + 1) * MESURE), -k * MESURE), 0.5, 0.0, 0.1)
        return finir(m.rendre(0.9, pile=True), -18.0)
    return air


def quai(m, ou, fort=1.0):
    """L'orchestre du quai : la flûte et le glockenspiel, une pompe de clavecin, la contrebasse, et des rails pour batterie."""
    m.jouer("glock", decaler(chant(5, 0.5), ou), 0.36 * fort, 0.15, 0.28)
    m.jouer("flute_soprano", decaler(chant(5, 0.62), ou), 0.66 * fort, -0.12, 0.28)
    m.jouer("clavecin", decaler(piquer(lire(CONTRE, 3, MESURE, 0.42)), ou), 0.30 * fort, -0.35, 0.2)
    m.jouer("contrebasse_pizz", decaler(lire(BASSE, 2, MESURE, 0.56), ou), 0.80 * fort, 0.0, 0.1)
    m.jouer("tambourin", decaler(frapper("..t...tt", 4, 0.5, 0.30), ou), 0.13 * fort, 0.35, 0.2)


def ritournelle(a):
    m = Morceau(a, ALLURE, MESURE, "salle", 210)
    quai(m, 0.0)
    m.jouer("glock", [Note(15, 2, 87, 0.5), Note(15, 2, 94, 0.4)], 0.40, 0.2, 0.3)
    return finir(m.rendre(1.8, pile=True), -17.0)


def depart(a):
    m = Morceau(a, ALLURE, MESURE, "salle", 211)
    m.jouer("mains", frapper("D", 4, 1.0, 0.6), 0.55, 0.0, 0.1)
    quai(m, 4.0)
    quai(m, 20.0)
    return finir(m.rendre(1.6, pile=True), -17.0)


def voyage(a):
    m = Morceau(a, ALLURE, MESURE, "cour", 212)
    g = grille(ACCORDS, MESURE)
    bas = lambda ou, f=0.5, o=2: decaler(lire(BASSE, o, MESURE, f), ou)
    pompe = lambda ou, f=0.4: decaler(piquer(lire(CONTRE, 3, MESURE, f)), ou)
    acc = lambda ou, plancher, f=0.34, voix=3: decaler(plaquer(g, plancher, voix, f, 1.02), ou)
    # Les rails, d'un bout à l'autre : tougoudoum, tougoudoum.
    m.jouer("tambour", gonfler(frapper("d.t.d.t.", 23, 0.5, 0.26), 0.5, 1.1), 0.17, 0.0, 0.2)
    m.jouer("contrebasse_pizz", gonfler(garder(bas(0.0), 0, 8), 0.4, 1.0), 0.70, 0.0, 0.12)
    m.jouer("puce", gonfler(garder(chant(5, 0.4), 0, 8), 0.5, 1.0), 0.16, 0.1, 0.25, 0.8)
    # 1949 : une clarinette de bal, un luth qui se prend pour une guitare.
    t = 8.0
    m.jouer("luth", pompe(t, 0.5), 0.46, -0.34, 0.18)
    m.jouer("contrebasse_pizz", bas(t, 0.56), 0.86, 0.0, 0.12)
    m.jouer("clarinette", decaler(chant(5, 0.52), t), 0.56, 0.25, 0.3)
    m.jouer("mains", decaler(frapper("..t...t.", 4, 0.5, 0.36), t), 0.16, 0.1, 0.2)
    # 1896 : l'orgue de la fête foraine, tambourin compris.
    t = 24.0
    m.jouer("orgue_plein", decaler(chant(5, 0.5), t), 0.36, 0.1, 0.3)
    m.jouer("orgue", pompe(t, 0.5), 0.34, -0.3, 0.25)
    m.jouer("orgue", bas(t, 0.5), 0.32, 0.0, 0.2)
    m.jouer("glock", decaler(chant(6, 0.4), t), 0.20, 0.35, 0.3)
    m.jouer("tambourin", decaler(frapper("D.ttD.tt", 4, 0.5, 0.4), t), 0.15, 0.35, 0.2)
    # 1789 : un fifre et deux tambours, dans la rue.
    t = 40.0
    m.jouer("flute_soprano", decaler(chant(6, 0.60), t), 0.56, 0.2, 0.3)
    m.jouer("flute_alto", decaler(transposer(chant(5, 0.5), 0), t), 0.44, -0.2, 0.3)
    m.jouer("tambour", decaler(frapper("D..dD.dd|D.ddD.D.", 2, 0.5, 0.58), t), 0.46, 0.0, 0.25)
    m.jouer("viole", bas(t, 0.44, 2), 0.40, -0.1, 0.25)
    # 1472 : une vielle, un luth, une flûte ; la pluie n'est pas loin.
    t = 56.0
    m.jouer("violoncelle", decaler(chant(4, 0.5), t), 0.50, -0.15, 0.35, 1.0)
    m.jouer("harpe", decaler(broder(g, "0 2 3 4 5 4 3 2", 51, 0.5, 0.38, 2.0), t), 0.50, 0.3, 0.35)
    m.jouer("viole", acc(t, 44, 0.30), 0.30, 0.0, 0.35, 1.0)
    m.jouer("tambour", decaler(frapper("D...t.d.", 4, 0.5, 0.36), t), 0.22, 0.0, 0.3)
    # 1456 : le banquet au loin, puis le frein. La ritournelle ralentit, et reste ouverte : elle attend la suite.
    t = 72.0
    m.jouer("flute_soprano", decaler(chant(5, 0.54), t), 0.60, 0.22, 0.4)
    m.jouer("luth", decaler(broder(g, "0 3 4 5 4 3 5 4", 51, 0.5, 0.42, 1.6), t), 0.60, -0.3, 0.3)
    m.jouer("viole", bas(t, 0.46, 3), 0.44, 0.05, 0.35)
    m.jouer("violons", acc(t, 63, 0.26), 0.24, 0.1, 0.45, 1.0)
    m.jouer("tambourin", decaler(frapper("D.t.D.tt", 4, 0.5, 0.36), t), 0.12, 0.35, 0.3)
    t = 88.0
    m.sauter(t, 84)
    m.jouer("flute_soprano", gonfler(decaler(chant(5, 0.46, 0, 2), t), 1.0, 0.6), 0.55, 0.2, 0.5)
    m.jouer("harpe", decaler(broder(grille("E- . | F B- |", MESURE), "0 2 3 4 5 4 3 2", 51, 0.5, 0.36, 3.0), t), 0.52, -0.3, 0.45)
    m.jouer("violons", gonfler([Note(t, 8.2, h, 0.30) for h in (63, 67, 70)] + [Note(t + 8, 6.0, h, 0.32) for h in (63, 68, 70, 75)], 1.0, 0.8), 0.30, 0.0, 0.5, 1.0)
    m.jouer("cloches", [Note(t + 8, 6, 63, 0.34)], 0.24, 0.1, 0.6)
    return finir(m.rendre(3.5, pile=True), -18.0)


AIRS = {**{"z_%d" % (k + 1): morceau(k) for k in range(4)}, "z_ritournelle": ritournelle, "z_depart": depart, "z_voyage": voyage}
