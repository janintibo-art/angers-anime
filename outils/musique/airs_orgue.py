"""La musique de la quête 6, « L'orgue du dernier avertissement » : trois airs, un par siècle, écrits sur la même trame de huit
mesures à 6/8, en ré dorien. Seul, chacun a sa façon ; ensemble, ils n'en font plus qu'un.

  orgue_enfance   vers 1170 : deux voix d'hommes, l'une tient le chant, l'autre se promène au-dessus (quintes, quartes, octaves)
  orgue_rose      vers 1452 : une danse à trois, flûte, luth et vielle, qui finit comme on finissait alors (do si | ré)
  orgue_roi       notre temps : poum, tchac, ding
  orgue_emmele    les trois à la fois, chacun à son allure et dans son ton : ce que l'orgue joue la nuit
  orgue_brodeuse  la scène : chaque vitrail répond, quinze notes pour quinze pétales, le seizième, puis le thème du roi
  accord          ce qu'on entend dans la cathédrale une fois l'orgue accordé, et chez Barnabé : chacun son tour, puis tous

`partition()` donne au jeu ce qu'il dessine sur la bande (donnees/airs_orgue.json), pour qu'on puisse se passer du son :

    python3 outils/musique/airs_orgue.py donnees/airs_orgue.json
"""
import json
import sys

import numpy as np

from solfege import Note, broder, controler, decaler, forcer, frapper, garder, gonfler, grille, lire, plaquer, transposer
from studio import SR, Morceau, finir

ALLURE, MESURE = 108, 3.0                 # la noire ; une mesure à 6/8 vaut trois noires
TOUR = 8 * MESURE                         # huit mesures
DUREE = TOUR * 60.0 / ALLURE              # 13,33 secondes
TRAME = "Dm . | C . | F . | G . | Am . | Am G | Em C | Dm . |"

TENEUR = "d2. | c2. | f2. | g2. | a2. | a4. g4. | e2. | d2. |"
DESSUS = "a4 b8 a4 g8 | g4 a8 g4 e8 | c'4 d'8 c'4 a8 | d'4 e'8 d'4 b8 | a4 c'8 e'4 d'8 | e'4 c'8 d'4 b8 | b4 a8 c'4 b8 | d'2. |"

DANSE = "a4 d'8 f'4 d'8 | e'4 d'8 c'4 g8 | a4 c'8 f' g' a' | g'4 d'8 b c' d' | e'4 a8 c' d' e' | c' d' c' b a g | g4 b8 c'4 b8 | d'2. |"
CONTRE = "f8 a d' a d' a | e g c' g c' g | f a c' a c' a | g b d' b d' b | e a c' a c' a | e a c' d g b | e g b e g c' | d a d' d'4. |"
BASSE = "d4. d4 a,8 | c4. e4 c8 | f4. f4 c8 | g4. g4 d8 | a4. a,4. | a,4. g,4. | e4. c4. | d2. |"

RECLAME = "d'8 r a d' r f' | e'4. c'4 g8 | a8 r f a r c' | d'4. b4 d'8 | e'8 r c' e' r a' | g' e' c' d' b g | b r b c' r c' | d' d' d' d'4 r8 |"
RONDE = "d4. d4 a,8 | c4. c4 g,8 | f4. f4 c8 | g4. g4 d8 | a4. a4 e8 | a4. g4. | e4. c4. | d4. d4. |"
CONTRETEMPS = "r8 <f a> <f a> r <f a> r | r <e g> <e g> r <e g> r | r <a c'> <a c'> r <a c'> r | r <g b> <g b> r <g b> r | " \
              "r <a c'> <a c'> r <a c'> r | r <a c'> <a c'> r <g b> r | r <g b> <g b> r <g c'> r | r <f a> <f a> <f a>4 r8 |"

# Le thème du roi, passé à 6/8.
ROI = "d'4. e4 f8 | b4 a8 a4. | a4 b8 c'4 a8 | f4. d'4. | a4. d'4 c'8 | b4 a8 g4 e8 | f4 g8 f e c | d2. |"
ROI_G = "Dm . | G Dm | F Am | F Dm | Dm F | G C | Dm Am | Dm . |"


def enfance(m, ou=0.0, fort=1.0, de=0.0, a=TOUR):
    """Le chant, tenu ; et la voix du dessus."""
    bas, haut = lire(TENEUR, 3, MESURE, 0.52), lire(DESSUS, 3, MESURE, 0.56)
    m.jouer("voix", decaler(garder(bas, de, a), ou - de), 0.92 * fort, -0.22, 0.50, 1.0)
    m.jouer("voix", decaler(garder(haut, de, a), ou - de), 0.98 * fort, 0.22, 0.50, 1.0)
    # Une vielle à peine posée dessous donne la note à ceux qui l'ont perdue.
    m.jouer("violoncelle", decaler(garder(forcer(bas, 0.55), de, a), ou - de), 0.34 * fort, -0.05, 0.45, 1.0)


def rose(m, ou=0.0, fort=1.0, de=0.0, a=TOUR):
    chant, luth, basse = lire(DANSE, 4, MESURE, 0.56), lire(CONTRE, 3, MESURE, 0.44), lire(BASSE, 3, MESURE, 0.50)
    m.jouer("flute_soprano", decaler(garder(chant, de, a), ou - de), 0.76 * fort, 0.20, 0.36)
    m.jouer("luth", decaler(garder(luth, de, a), ou - de), 0.66 * fort, -0.32, 0.26)
    m.jouer("viole", decaler(garder(basse, de, a), ou - de), 0.46 * fort, 0.05, 0.36)
    m.jouer("tambour", decaler(garder(frapper("D..t.d", 8, 0.5, 0.42), de, a), ou - de), 0.26 * fort, 0.0, 0.22)
    m.jouer("tambourin", decaler(garder(frapper("..t..t", 8, 0.5, 0.34), de, a), ou - de), 0.10 * fort, 0.38, 0.28)


def roi(m, ou=0.0, fort=1.0, de=0.0, a=TOUR):
    chant, basse = lire(RECLAME, 4, MESURE, 0.60), lire(RONDE, 2, MESURE, 0.62)
    m.jouer("puce", decaler(garder(chant, de, a), ou - de), 0.30 * fort, 0.12, 0.16, 0.72)
    m.jouer("puce", decaler(garder(transposer(chant, 12), de, a), ou - de), 0.11 * fort, -0.20, 0.16, 0.72)
    m.jouer("contrebasse_pizz", decaler(garder(basse, de, a), ou - de), 0.86 * fort, 0.0, 0.08)
    m.jouer("clavecin", decaler(garder(lire(CONTRETEMPS, 4, MESURE, 0.44), de, a), ou - de), 0.26 * fort, -0.36, 0.14, 0.5)
    m.jouer("boum", decaler(garder(frapper("D..d..|D..d.t", 4, 0.5, 0.62), de, a), ou - de), 0.62 * fort, 0.0, 0.05)
    m.jouer("mains", decaler(garder(frapper("...D..", 8, 0.5, 0.52), de, a), ou - de), 0.42 * fort, 0.06, 0.16)
    m.jouer("triangle", decaler(garder(frapper(".....D", 8, 0.5, 0.40), de, a), ou - de), 0.10 * fort, 0.42, 0.20)


def _seul(faire, salle, cible, graine):
    def air(a):
        m = Morceau(a, ALLURE, MESURE, salle, graine)
        faire(m)
        return finir(m.rendre(3.2, pile=True), cible)
    return air


def orgue_roi(a):
    """Poum, tchac, ding ; et la caisse qui s'ouvre."""
    m = Morceau(a, ALLURE, MESURE, "cour", 73)
    roi(m)
    m.jouer("glock", [Note(TOUR - 0.5, 1.5, 86, 0.55), Note(TOUR - 0.5, 1.5, 93, 0.45)], 0.42, 0.15, 0.3)
    m.jouer("grelots", [Note(TOUR - 0.4, 0.5, 60, 0.6, "d")], 0.12, 0.2, 0.2)
    return finir(m.rendre(2.2, pile=True), -18.0)


def orgue_emmele(a):
    """Les trois à la fois. Personne n'a tort, et c'est affreux. À la fin, le soufflet se fatigue."""
    couches = []
    for faire, allure, ton, retard in ((enfance, 84, 0.0, 0.0), (rose, 122, 1.0, 1.1), (roi, 101, -1.35, 2.3)):
        m = Morceau(a, allure, MESURE, "nef", 81)
        faire(m, 0.0, 1.0, 0.0, 7 * MESURE)
        # Tout passe dans les tuyaux du grand orgue, sauf les tambours.
        m.pistes = [("orgue" if p[0] in ("voix", "violoncelle", "viole", "contrebasse_pizz") else "orgue_plein", [Note(n.t, n.d, n.h + ton, n.f, "") for n in p[1]],
                     0.5 * p[2] ** 0.5, p[3], 0.62) + p[5:] for p in m.pistes if p[0] not in ("tambour", "tambourin", "boum", "mains", "triangle", "clavecin")]
        y = m.rendre(2.0, pile=True)
        couches.append(np.concatenate([np.zeros((int(retard * SR), 2)), y]))
    n = int(14.5 * SR)
    y = np.zeros((n, 2))
    for c in couches:
        c = c / max(float(np.sqrt(np.mean(c ** 2))), 1e-6) * 0.1
        y[:len(c[:n])] += c[:n]
    # Le vent manque : la hauteur s'affaisse, puis plus rien.
    lent = np.ones(n)
    debut = int(11.2 * SR)
    lent[debut:] = np.linspace(1.0, 0.45, n - debut) ** 1.3
    ou = np.cumsum(lent)
    ou = ou[ou < n - 1]
    y = np.stack([np.interp(ou, np.arange(n), y[:, c]) for c in (0, 1)], axis=1)
    m = int(1.6 * SR)
    y[-m:] *= np.linspace(1.0, 0.0, m)[:, None]
    return finir(y, -22.0, fondu=0.8)


# Quand commence chaque plan, en secondes ; scripts/scene_brodeuse.gd a les mêmes.
SCENE = {"enfance": 0.0, "rose": 3.33, "roi": 6.67, "accord": 10.0, "petales": 13.55, "seizieme": 19.6, "fil": 21.4, "fenetre": 24.9, "yeux": 31.8, "fin": 35.4}
PETALE = 0.34                             # un pétale, une note


def orgue_brodeuse(a):
    """Vingt et une secondes pour réveiller la rose, quatorze pour la suivre."""
    m = Morceau(a, ALLURE, MESURE, "nef", 91)
    pas = 60.0 / ALLURE
    # Deux mesures pour chacun, et chacun reste quand le suivant arrive.
    enfance(m, 0.0, 1.0)
    rose(m, 6.0, 0.9, 6.0)
    roi(m, 12.0, 0.75, 12.0)
    g = grille(TRAME, MESURE)
    m.jouer("orgue", garder(plaquer(g, 50, 3, 0.40, 1.02), 18.0, 24.0), 0.40, 0.0, 0.5, 1.0)
    m.jouer("orgue_plein", [Note(18, 3.0, 40, 0.36), Note(21, 3.4, 38, 0.42), Note(21, 3.4, 26, 0.36)], 0.34, 0.0, 0.5, 1.0)
    m.jouer("cloches", [Note(21, 6, 50, 0.44), Note(21, 6, 62, 0.34)], 0.30, 0.2, 0.7)
    # Quinze signes, quinze notes : deux octaves, comme les comptaient les savants d'alors.
    depart = SCENE["petales"] / pas
    marche = PETALE / pas
    blanches = [50, 52, 53, 55, 57, 59, 60, 62, 64, 65, 67, 69, 71, 72, 74]
    for k, h in enumerate(blanches):
        t = depart + k * marche
        m.jouer("clochettes", [Note(t, 3.0, h + 24, 0.34 + 0.012 * k)], 0.34, -0.5 + k / 14.0, 0.62)
        m.jouer("harpe", [Note(t, 2.6, h + 12, 0.40 + 0.014 * k)], 0.54, -0.4 + 0.8 * k / 14.0, 0.45)
        m.jouer("orgue", [Note(t, (15.5 - k) * marche, h, 0.24 + 0.006 * k)], 0.10, 0.0, 0.55, 1.0)
    m.jouer("tremolo_grave", gonfler([Note(depart, 15.2 * marche, 38, 0.30), Note(depart, 15.2 * marche, 45, 0.26)], 0.5, 1.5), 0.30, 0.0, 0.45, 1.0)
    # Le seizième pétale : une voix toute seule, une note plus haut que ce qui était prévu.
    seize = SCENE["seizieme"] / pas
    m.jouer("voix", gonfler([Note(seize, 3.4, 76, 0.36)], 0.7, 1.3), 0.62, 0.0, 0.62, 1.0)
    m.jouer("verres", [Note(seize, 4.0, 76, 0.40), Note(seize + 0.6, 3.6, 83, 0.24)], 0.26, 0.15, 0.7, 1.0)
    # Le fil descend, puis tisse : le thème du roi, pour tout le monde à la fois.
    fil = SCENE["fil"] / pas
    m.sauter(fil, 104)
    h_ = [(t + fil, d, x) for t, d, x in grille(ROI_G, MESURE)]
    theme = lire(ROI, 4, MESURE, 0.52)
    controler("orgue_brodeuse", theme, grille(ROI_G, MESURE))
    m.jouer("harpe", gonfler(broder(h_, "0 2 3 4 5 4", 45, 0.5, 0.40, 3.0), 0.8, 1.3), 0.56, -0.34, 0.45)
    m.jouer("voix", gonfler(decaler(theme, fil), 0.8, 1.25), 0.72, 0.0, 0.52, 1.0)
    m.jouer("violons", gonfler(decaler(garder(theme, 6, 24), fil), 0.7, 1.2), 0.44, 0.22, 0.45, 1.0, haut=12)
    m.jouer("violoncelles", gonfler(plaquer(h_, 45, 3, 0.36, 1.0), 0.7, 1.35), 0.46, 0.0, 0.45, 1.0)
    m.jouer("contrebasse", [Note(t, d * 1.02, x.grave(36), 0.36) for t, d, x in h_], 0.42, 0.0, 0.4, 1.0)
    m.jouer("flute_soprano", gonfler(decaler(garder(theme, 12, 24), fil), 0.8, 1.1), 0.46, 0.35, 0.5, haut=12)
    m.jouer("orgue", gonfler([n for n in plaquer(h_, 57, 3, 0.36, 1.02) if n.t >= fil + 11.9], 0.6, 1.5), 0.34, 0.0, 0.5, 1.0)
    m.jouer("tambour", decaler(frapper("D..d..|D..d.t", 2, 0.5, 0.36), fil + 12), 0.26, 0.0, 0.3)
    m.jouer("clochettes", [n for n in broder(h_, "3 5 4 6 5 7", 69, 0.5, 0.20, 1.4) if n.t >= fil + 6], 0.16, 0.4, 0.6)
    # Elle ouvre les yeux.
    fin = fil + TOUR
    m.jouer("orgue_plein", [Note(fin - 3, 7.0, h, 0.34) for h in (38, 50, 57, 62)], 0.34, 0.0, 0.55, 1.0)
    m.jouer("voix", [Note(fin, 4.4, h, 0.36) for h in (50, 57, 62, 65)], 0.50, 0.0, 0.6, 1.0)
    m.jouer("harpe", [Note(fin + 0.09 * i, 4, h, 0.40) for i, h in enumerate((38, 45, 50, 57, 62, 65, 69, 74, 77, 81, 86))], 0.54, 0.1, 0.5)
    m.jouer("cloches", [Note(fin, 7, 62, 0.42), Note(fin + 1.5, 6, 69, 0.28), Note(fin + 3.0, 6, 50, 0.34)], 0.28, 0.2, 0.75)
    m.jouer("glock", [Note(fin + 0.5, 2, 86, 0.30), Note(fin + 1.0, 2, 93, 0.26)], 0.20, 0.4, 0.7)
    return finir(m.rendre(4.0, pile=True), -18.0)


def accord(a):
    """« Trois siècles d'accord » : l'orgue seul, puis chaque siècle à son tour, posément, puis les trois ; et le roi pour finir."""
    m = Morceau(a, 92, MESURE, "nef", 95)
    g = grille(TRAME, MESURE)
    chant, dessus = lire(TENEUR, 3, MESURE, 0.44), lire(DESSUS, 3, MESURE, 0.48)
    # Quatre mesures d'orgue, de loin.
    m.jouer("orgue", garder(chant, 0, 12), 0.40, -0.1, 0.6, 1.0, haut=12)
    m.jouer("orgue", [Note(0, 12.3, 50, 0.30), Note(0, 12.3, 38, 0.26)], 0.32, 0.0, 0.55, 1.0)
    # Vers 1170 : deux voix, et l'orgue qui les rejoint à mi-chemin.
    ici = 12
    m.jouer("voix", decaler(chant, ici), 0.80, -0.22, 0.55, 1.0)
    m.jouer("voix", decaler(dessus, ici), 0.88, 0.22, 0.55, 1.0)
    m.jouer("orgue", gonfler(decaler(garder(plaquer(g, 50, 3, 0.30, 1.02), 12, 24), ici), 0.6, 1.1), 0.30, 0.0, 0.55, 1.0)
    m.jouer("harpe", [Note(ici + 23.0 + 0.16 * i, 3, h, 0.36) for i, h in enumerate((50, 57, 62, 69, 74))], 0.46, -0.3, 0.5)
    # Vers 1452 : la flûte prend la danse au pas, le luth la suit, l'orgue garde le vieux chant dessous.
    ici = 36
    m.jouer("flute_soprano", decaler(lire(DANSE, 4, MESURE, 0.50), ici), 0.66, 0.22, 0.45)
    m.jouer("luth", decaler(lire(CONTRE, 3, MESURE, 0.40), ici), 0.58, -0.32, 0.36)
    m.jouer("viole", decaler(lire(BASSE, 3, MESURE, 0.44), ici), 0.42, 0.05, 0.45)
    m.jouer("orgue", decaler(chant, ici), 0.26, 0.0, 0.55, 1.0)
    m.jouer("tambour", decaler(garder(frapper("D..t.d", 8, 0.5, 0.34), 12, 24), ici), 0.20, 0.0, 0.35)
    # Notre temps : la réclame, jouée comme si elle avait toujours été belle.
    ici = 60
    m.jouer("orgue", decaler(lire(RECLAME, 4, MESURE, 0.46), ici), 0.46, 0.12, 0.45, 1.0)
    m.jouer("contrebasse_pizz", decaler(lire(RONDE, 2, MESURE, 0.52), ici), 0.62, 0.0, 0.25)
    m.jouer("harpe", decaler(lire(CONTRETEMPS, 4, MESURE, 0.36), ici), 0.42, -0.36, 0.4)
    m.jouer("violoncelle", decaler(chant, ici), 0.32, -0.1, 0.45, 1.0)
    m.jouer("triangle", decaler(garder(frapper(".....D", 8, 0.5, 0.34), 12, 24), ici), 0.08, 0.42, 0.35)
    # Les trois ensemble, et tout le monde y tient.
    ici = 84
    m.jouer("orgue_plein", decaler(plaquer(g, 50, 3, 0.34, 1.02), ici), 0.24, 0.0, 0.5, 1.0)
    m.jouer("voix", decaler(chant, ici), 0.70, -0.25, 0.55, 1.0)
    m.jouer("voix", decaler(dessus, ici), 0.66, 0.25, 0.55, 1.0)
    m.jouer("flute_soprano", decaler(lire(DANSE, 4, MESURE, 0.50), ici), 0.54, 0.30, 0.45)
    m.jouer("violons", decaler(lire(DANSE, 4, MESURE, 0.42), ici), 0.30, 0.18, 0.45)
    m.jouer("orgue", decaler(lire(RECLAME, 4, MESURE, 0.44), ici), 0.34, -0.12, 0.45, 1.0)
    m.jouer("luth", decaler(lire(CONTRE, 3, MESURE, 0.40), ici), 0.46, -0.35, 0.36)
    m.jouer("violoncelles", decaler(lire(RONDE, 2, MESURE, 0.44), ici), 0.44, 0.0, 0.4, 1.0)
    m.jouer("contrebasse_pizz", decaler(lire(RONDE, 2, MESURE, 0.48), ici), 0.46, 0.0, 0.25)
    m.jouer("tambour", decaler(frapper("D..t.d", 8, 0.5, 0.38), ici), 0.24, 0.0, 0.35)
    m.jouer("cloches", [Note(ici, 6, 62, 0.34)], 0.20, 0.2, 0.75)
    # Le thème du roi, et la dernière tierce, majeure : on finissait ainsi quand on était content.
    ici = 108
    h_ = [(t + ici, d, x) for t, d, x in grille(ROI_G, MESURE)]
    theme = decaler(lire(ROI, 4, MESURE, 0.48), ici)
    m.allure(ici + 14, 92)
    m.allure(ici + 24, 74)
    m.jouer("violons", gonfler(theme, 1.0, 0.8), 0.40, 0.2, 0.5, 1.0)
    m.jouer("orgue", theme, 0.40, 0.0, 0.5, 1.0)
    m.jouer("orgue", plaquer(h_, 50, 3, 0.34, 1.02), 0.32, 0.0, 0.55, 1.0)
    m.jouer("harpe", broder(h_, "0 2 3 4 5 4", 45, 0.5, 0.34, 3.0), 0.44, -0.34, 0.45)
    m.jouer("violoncelles", plaquer(h_, 38, 2, 0.34, 1.0), 0.38, 0.0, 0.45, 1.0)
    fin = ici + TOUR
    m.jouer("orgue_plein", [Note(fin, 5.6, h, 0.34) for h in (38, 50, 57, 62, 66)], 0.26, 0.0, 0.6, 1.0)
    m.jouer("voix", [Note(fin, 5.0, h, 0.36) for h in (50, 57, 62, 66)], 0.46, 0.0, 0.6, 1.0)
    m.jouer("cloches", [Note(fin, 7, 62, 0.34), Note(fin + 2, 6, 50, 0.28)], 0.22, 0.2, 0.75)
    return finir(m.rendre(4.0, pile=True), -21.0)


AIRS = {
    "accord": accord,
    "orgue_enfance": _seul(enfance, "nef", -19.0, 71),
    "orgue_rose": _seul(rose, "cour", -19.0, 72),
    "orgue_roi": orgue_roi,
    "orgue_emmele": orgue_emmele,
    "orgue_brodeuse": orgue_brodeuse,
}


def partition():
    """Ce que la bande dessine : [seconde, durée, hauteur (en degrés de la gamme, 0 au plus bas), voix] pour chaque note."""
    blanches = [0, 2, 4, 5, 7, 9, 11]
    pas = 60.0 / ALLURE

    def degres(voix):
        toutes = [[round(n.t * pas, 3), round(n.d * pas, 3), (int(n.h) // 12) * 7 + blanches.index(int(n.h) % 12), k] for k, v in enumerate(voix) for n in v]
        bas = min(n[2] for n in toutes)
        return sorted([n[0], n[1], n[2] - bas, n[3]] for n in toutes)
    return {
        "duree": round(DUREE, 3),
        "enfance": {"ecriture": "carres", "notes": degres([lire(TENEUR, 3, MESURE), lire(DESSUS, 3, MESURE)])},
        "rose": {"ecriture": "losanges", "notes": degres([lire(BASSE, 3, MESURE), transposer(lire(CONTRE, 3, MESURE), 0), lire(DANSE, 4, MESURE)])},
        "roi": {"ecriture": "barres", "notes": degres([lire(RECLAME, 4, MESURE), lire(RONDE, 3, MESURE)])},
    }


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(partition(), f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(sys.argv[1], ", ".join("%s %d notes" % (k, len(v["notes"])) for k, v in partition().items() if isinstance(v, dict)))
