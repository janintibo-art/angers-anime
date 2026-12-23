"""Les sons des maisons abandonnées (v43) : les planches qu'on arrache, les meubles qu'on pose, le feu qui reprend, la pendule
qu'on remonte, un piano que personne n'a accordé, et la seule station que le transistor attrape. Tout est fabriqué par
synthèse, comme le reste (fabriquer_sons.py, qui l'appelle).

    python3 outils/sons/fabriquer_sons.py sons planche_grince musique_radio      (seulement ces sons-là)
"""
import numpy as np

from fabriquer_sons import (SR, accordeon, ajouter, babil, boucle_douce, bruit_rose, caisse, cliquetis, cloche, enveloppe,
                            flute, grosse, note_hz, partiels, passe_bas, passe_haut, poser, t_)
from sons_des_amis import _bois, _silence, _souffle, pince

DEUX_PI = 2 * np.pi


# --- Les planches ----------------------------------------------------------------------------------------------------------

def _grincement(duree, cadence, corps, graine, force=1.0):
    """Le bois qui frotte : il colle, il lâche, il colle. `cadence` : combien de fois par seconde, au début et à la fin ;
    `corps` : les notes du morceau de bois."""
    r = np.random.default_rng(graine)
    s = _silence(duree + 0.2)
    ici = 0.02
    while ici < duree:
        u = ici / duree
        coup = partiels([f * (1 + 0.10 * u + 0.015 * r.normal()) for f in corps], 0.05, 70, int(r.integers(1 << 20)))
        ajouter(s, coup * np.sin(np.pi * min(u * 1.15, 1.0)) ** 0.6 * (0.6 + 0.4 * r.random()) * force, ici)
        ici += (1.0 + 0.22 * r.normal()) / np.interp(u, [0, 1], cadence)
    return s


def planche_grince():
    """Le clou ne veut pas."""
    s = _grincement(0.42, (34, 88), (430, 910, 1720, 2650), 4301)
    t = t_(0.34)
    ph = DEUX_PI * np.cumsum(2150 + 900 * t / 0.34 + 50 * np.sin(DEUX_PI * 43 * t)) / SR
    clou = np.sin(ph) * (0.55 + 0.45 * np.sin(DEUX_PI * 57 * t)) * np.sin(np.pi * t / 0.34) ** 1.5
    ajouter(s, clou * 0.16, 0.06)
    return passe_bas(s, 5200)


def planche_craque():
    """Il lâche : trois fibres, puis tout le reste."""
    r = np.random.default_rng(4302)
    s = _silence(0.75)
    for k, (ou, force) in enumerate(((0.01, 0.35), (0.045, 0.5), (0.085, 1.0), (0.12, 0.45), (0.17, 0.25), (0.26, 0.12))):
        n = int(0.05 * SR)
        fend = passe_haut(r.normal(0, 1, n), 900) * enveloppe(n, 0.0006, 0.010, 0, 0.01)
        ajouter(s, passe_bas(fend, 7000) * force, ou)
        ajouter(s, partiels([520 + 90 * k, 1240 + 130 * k, 2380], 0.12, 48, 4303 + k) * 0.55 * force, ou)
    ajouter(s, grosse(92, 0.22, 0.85), 0.085)
    ajouter(s, _grincement(0.16, (90, 40), (610, 1500, 2300), 4310, 0.30), 0.12)
    return s


def planche_tombe():
    """À plat sur le pavé, un bout après l'autre."""
    s = _silence(1.0)
    for ou, force, haut in ((0.01, 1.0, 1.0), (0.13, 0.75, 1.12), (0.215, 0.40, 1.06), (0.275, 0.22, 1.18), (0.315, 0.12, 1.1)):
        ajouter(s, partiels([196 * haut, 540 * haut, 1058 * haut, 1750 * haut], 0.30, 17, int(4320 + ou * 100)) * force, ou)
        ajouter(s, caisse(0.03, 0.8 * force, int(4330 + ou * 100), 4200), ou)
        ajouter(s, grosse(78, 0.14, 0.5 * force), ou)
    return s


# --- Les meubles -------------------------------------------------------------------------------------------------------------

def meuble_leve():
    """Quatre pieds quittent le sol, l'un après l'autre et de mauvaise grâce."""
    r = np.random.default_rng(4340)
    s = _silence(0.55)
    n = int(0.24 * SR)
    racle = passe_bas(passe_haut(r.normal(0, 1, n), 240), 1500)
    saccade = passe_bas((r.random(n) > 0.992).astype(float), 60)
    ajouter(s, racle * (0.25 + saccade / (saccade.max() or 1.0)) * np.sin(np.pi * np.arange(n) / n) ** 0.7 * 0.55, 0.01)
    ajouter(s, _grincement(0.20, (26, 58), (240, 610, 1130), 4341, 0.8), 0.10)
    ajouter(s, _bois(150, 0.45, 4342, 34), 0.25)
    return s


def meuble_pose():
    """Le poids, puis ce qu'il y avait dans les tiroirs."""
    s = _silence(0.62)
    ajouter(s, grosse(64, 0.26, 1.0), 0.01)
    ajouter(s, _bois(132, 0.8, 4350, 24), 0.01)
    ajouter(s, _bois(171, 0.42, 4351, 30), 0.055)
    ajouter(s, partiels([870, 1430, 2210], 0.10, 44, 4352) * 0.13, 0.09)
    ajouter(s, partiels([1010, 1690, 2540], 0.08, 52, 4353) * 0.09, 0.135)
    return passe_bas(s, 4600)


def chariot():
    """Un chariot de magasin sur du pavé : ça tremble de partout, et une roue a quelque chose à dire (boucle de 2 s)."""
    r = np.random.default_rng(4360)
    n = 3 * SR
    t = np.arange(n) / SR
    roule = passe_bas(passe_haut(bruit_rose(n, 4361), 90), 620) * 2.2
    s = roule * (0.72 + 0.28 * np.sin(DEUX_PI * 9 * t))
    for _ in range(150):
        ou = r.uniform(0, 2.9)
        f = r.uniform(1500, 3900)
        ajouter(s, partiels([f, f * 1.47, f * 2.09], 0.07, 46, int(r.integers(1 << 20))) * r.uniform(0.03, 0.13), ou)
    for k in range(6):                                 # la roue voilée, deux fois par seconde
        d = t_(0.13)
        ph = DEUX_PI * np.cumsum(1180 + 260 * np.sin(np.pi * d / 0.13)) / SR
        ajouter(s, np.sin(ph) * np.sin(np.pi * d / 0.13) ** 2 * 0.17, 0.11 + 0.5 * k)
    return boucle_douce(s)


# --- La maison ---------------------------------------------------------------------------------------------------------------

def interrupteur():
    s = _silence(0.10)
    ajouter(s, partiels([1650, 2900, 4300], 0.05, 110, 4370) * 0.55, 0.003)
    ajouter(s, partiels([1150, 2150, 3600], 0.06, 90, 4371), 0.021)
    return s


def _crepitement(duree, graine, combien, force=1.0):
    """Des bulles de sève qui sautent."""
    r = np.random.default_rng(graine)
    s = _silence(duree)
    for _ in range(int(combien * duree)):
        d = r.uniform(0.002, 0.012)
        n = max(8, int(d * SR))
        pop = r.normal(0, 1, n) * np.exp(-np.arange(n) / (n * 0.22))
        ajouter(s, pop * r.random() ** 3 * force, r.uniform(0, duree - 0.05))
    return s


def feu():
    """Un feu qui a trouvé une maison (boucle de 7 s)."""
    duree = 8.0
    n = int(duree * SR)
    t = np.arange(n) / SR
    souffle = passe_bas(bruit_rose(n, 4380), 260) * (0.75 + 0.25 * np.sin(DEUX_PI * 0.5 * t) * np.sin(DEUX_PI * 0.875 * t))
    s = souffle * 5.0 + passe_haut(passe_bas(bruit_rose(n, 4381), 2600), 700) * 0.55
    s += np.tanh(passe_bas(_crepitement(duree, 4382, 16, 1.0), 6500) * 3.0) * 0.40
    s += np.tanh(passe_bas(_crepitement(duree, 4383, 3, 1.0), 2400) * 4.0) * 0.50
    return boucle_douce(s)


def feu_prend():
    """Une allumette, une gazette, et la cheminée qui se souvient."""
    r = np.random.default_rng(4390)
    s = _silence(1.9)
    n = int(0.22 * SR)
    gratte = passe_haut(r.normal(0, 1, n), 2600) * np.linspace(0.25, 1, n) * (0.5 + 0.5 * (r.random(n) > 0.4))
    ajouter(s, gratte * 0.42, 0.02)
    n = int(1.5 * SR)
    x = np.arange(n) / n
    flambe = passe_bas(r.normal(0, 1, n), 700) * np.minimum(1, x * 9) * np.exp(-x * 3.1)
    ajouter(s, flambe * 2.6, 0.22)
    ajouter(s, passe_haut(r.normal(0, 1, n), 3000) * np.minimum(1, x * 22) * np.exp(-x * 9) * 0.30, 0.22)
    ajouter(s, passe_bas(_crepitement(1.3, 4391, 24, 1.0), 6000) * 0.8, 0.5)
    return s * np.minimum(1.0, (len(s) - np.arange(len(s))) / (0.35 * SR))


def voisin():
    """En face, une fenêtre s'ouvre ; quelqu'un donne son avis ; la fenêtre se referme."""
    s = _silence(2.3)
    ajouter(s, partiels([610, 1330, 2240], 0.12, 40, 4400) * 0.45, 0.02)
    ajouter(s, _grincement(0.34, (30, 62), (520, 1180, 1950), 4401, 0.42), 0.10)
    ajouter(s, passe_bas(babil(142, 4402, 6), 1900) * 0.42, 0.62)
    ajouter(s, _grincement(0.20, (58, 36), (540, 1210, 1990), 4403, 0.34), 1.45)
    ajouter(s, _bois(205, 0.7, 4404, 26), 1.70)
    ajouter(s, partiels([1480, 2300, 3650], 0.25, 20, 4405) * 0.10, 1.71)        # la vitre tremble encore
    return s


def _tique(haut, graine, force=1.0):
    s = _silence(0.16)
    ajouter(s, partiels([1720 * haut, 2810 * haut, 4160 * haut], 0.05, 95, graine) * 0.8, 0.002)
    ajouter(s, partiels([395 * haut, 880 * haut], 0.13, 42, graine + 1) * 0.6, 0.004)
    return s * force


def tic_tac():
    """Le balancier passe au milieu une fois par seconde (chambre.gd) : tic, puis tac (boucle de 2 s, sans couture)."""
    s = _silence(2.0)
    ajouter(s, _tique(1.06, 4410), 0.0)
    ajouter(s, _tique(0.92, 4412, 0.9), 1.0)
    return s


def pendule():
    """Trois tours de clé, et l'heure qu'il n'est pas."""
    r = np.random.default_rng(4420)
    s = _silence(4.6)
    for tour in range(3):
        for cran in range(7):
            f = 1250 + 40 * cran + 60 * tour
            ajouter(s, partiels([f, f * 1.9, f * 3.1], 0.05, 80, int(r.integers(1 << 20))) * (0.36 + 0.03 * cran), 0.04 + tour * 0.52 + cran * 0.043)
    for f, a, d in ((262, 1.0, 1.5), (525, 0.55, 1.9), (786, 0.42, 2.4), (1049, 0.22, 3.2), (1420, 0.16, 4.2), (2093, 0.08, 6.0)):
        t = t_(2.8)
        ajouter(s, a * 0.42 * np.sin(DEUX_PI * f * t) * np.exp(-t * d) * np.minimum(1, t / 0.002), 1.72)
    ajouter(s, _bois(320, 0.3, 4421, 50), 1.72)
    return s * np.minimum(1.0, (len(s) - np.arange(len(s))) / (0.5 * SR))


def grosse_caisse():
    """Boum. Les boîtes à œufs en gardent la moitié."""
    s = _silence(1.1)
    ajouter(s, grosse(44, 0.75, 1.3), 0.004)
    ajouter(s, partiels([58, 93, 139, 187], 0.5, 9, 4430) * 0.45, 0.004)
    ajouter(s, passe_bas(caisse(0.05, 0.9, 4431, 1700), 1700), 0.002)
    return s


def velo():
    """Un vélo qui n'ira nulle part : la courroie ronfle, la pédale couine à chaque tour."""
    duree = 2.6
    n = int(duree * SR)
    t = np.arange(n) / SR
    elan = np.interp(t, [0, 0.5, 1.9, duree], [0.3, 1.0, 1.0, 0.25])
    ph = np.cumsum(118 * elan) / SR
    s = passe_bas(sum(np.sin(DEUX_PI * h * ph + h) / h for h in range(1, 9)), 1300) * 0.30 * elan
    s += passe_bas(passe_haut(np.random.default_rng(4440).normal(0, 1, n), 350), 1500) * 0.16 * elan
    for k in range(7):
        ou = 0.18 + k * 0.34
        d = t_(0.10)
        couine = np.sin(DEUX_PI * np.cumsum((1500 if k % 2 else 1320) + 380 * d / 0.10) / SR) * np.sin(np.pi * d / 0.10) ** 2
        ajouter(s, couine * 0.22, ou)
        ajouter(s, partiels([720, 1500, 2600], 0.05, 70, 4441 + k) * 0.16, ou + 0.05)
    return s * np.minimum(1.0, (n - np.arange(n)) / (0.3 * SR))


def bain():
    """Un roi entre dans l'eau, l'eau en sort, et quelques bulles discutent."""
    r = np.random.default_rng(4450)
    s = _silence(3.4)
    n = int(1.1 * SR)
    x = np.arange(n) / n
    gerbe = passe_bas(passe_haut(r.normal(0, 1, n), 420), 4800) * np.minimum(1, x * 12) * np.exp(-x * 4.2)
    ajouter(s, gerbe * 0.85, 0.05)
    ajouter(s, grosse(70, 0.3, 0.8), 0.05)
    for _ in range(60):
        ou = 0.25 + 2.7 * r.random() ** 1.6
        d = t_(r.uniform(0.03, 0.09))
        f = r.uniform(240, 780)
        ajouter(s, np.sin(DEUX_PI * np.cumsum(f * (1 + 5 * d)) / SR) * np.sin(np.pi * d / d[-1]) * r.uniform(0.10, 0.38), ou)
    clapot = passe_bas(bruit_rose(len(s), 4451), 900) * (0.5 + 0.5 * np.sin(DEUX_PI * 1.3 * np.arange(len(s)) / SR)) * 0.5
    s += clapot * np.interp(np.arange(len(s)) / SR, [0, 0.4, 2.6, 3.4], [0, 1, 0.6, 0])
    return s


# --- Le piano ----------------------------------------------------------------------------------------------------------------

_notes = {}


def piano_droit(n, duree, force=1.0):
    """Un piano droit resté dehors une saison : trois cordes par note, et aucune n'est d'accord avec les deux autres."""
    cle = (n, round(duree, 2))
    if cle not in _notes:
        r = np.random.default_rng(4500 + n)
        f = note_hz(n + r.uniform(-0.17, 0.17))
        t = t_(duree + 0.35)
        s = np.zeros_like(t)
        for ecart in (-0.11, 0.0, 0.13):
            f1 = f * 2 ** ((ecart + 0.03 * r.normal()) / 12)
            for h in range(1, 13):
                fh = f1 * h * np.sqrt(1 + 0.0007 * h * h)
                if fh > SR * 0.45:
                    break
                s += np.sin(DEUX_PI * fh * t + r.uniform(0, 6)) * np.exp(-t * (1.1 + 0.55 * h + f / 700)) / h ** (1.05 + 0.25 * (h % 7 == 0))
        ajouter(s, caisse(0.02, 0.8, 4600 + n, 2400), 0.0)
        ajouter(s, partiels([210, 470], 0.06, 60, 4700 + n) * 0.5, 0.0)
        etouffe = np.where(t < duree, 1.0, np.exp(-(t - duree) * 14))
        _notes[cle] = s * etouffe * np.minimum(1, t / 0.002) * 0.3
    return _notes[cle] * force


def _jouer(partition, temps, duree):
    """`partition` : [temps, durée, notes, force]."""
    s = _silence(duree)
    for ou, d, notes, force in partition:
        for k, n in enumerate(notes):
            ajouter(s, piano_droit(n, d * temps, force), ou * temps + 0.012 * k)
    return s * np.minimum(1.0, (len(s) - np.arange(len(s))) / (0.6 * SR))


def piano_0():
    """Une berceuse, qui trébuche sur l'avant-dernière marche."""
    p = [(0, 3, (-24, -17), 0.55), (0, 1, (0,), 0.8), (1, 1, (3,), 0.7), (2, 1, (8,), 0.85), (3, 3, (-19, -12), 0.5), (3, 2, (7,), 0.8), (5, 1, (5,), 0.7),
         (6, 3, (-22, -14), 0.5), (6, 1, (3,), 0.75), (7, 0.5, (1,), 0.6), (7.7, 0.4, (2,), 0.65), (8.2, 1, (-2,), 0.7), (9.4, 3, (-24, -12, -4, 0), 0.7)]
    return _jouer(p, 0.36, 5.2)


def piano_1():
    """Un grand malheur en quatre accords. Le quatrième n'était pas prévu."""
    p = [(0, 1.8, (-33, -21, -12, -9, -6), 1.0), (2, 1.8, (-34, -22, -11, -7, -4), 0.95), (4, 0.9, (-29, -17, -12, -5, 0), 0.9), (5, 0.4, (3,), 0.7), (5.4, 0.4, (7,), 0.75),
         (6, 3, (-28, -16, -8, -5, 1, 4), 1.0)]
    return _jouer(p, 0.42, 4.9)


def piano_2():
    """Un boogie : la main gauche sait, la droite fait semblant."""
    p = []
    basse = (-21, -17, -14, -12, -11, -12, -14, -17)
    for m in range(2):
        for k, n in enumerate(basse):
            p.append((m * 4 + k * 0.5 + (0.16 if k % 2 else 0.0), 0.42, (n,), 0.72))
    for ou, notes in ((0, (3, 7, 10)), (0.66, (3, 7, 10)), (1.5, (4, 7, 13)), (2.66, (3, 7, 10)), (3.5, (5, 8, 12)), (4.66, (3, 7, 10)), (5.33, (6, 10)), (5.66, (7, 10)), (6.66, (4, 8)), (7.2, (3, 7))):
        p.append((ou, 0.4, notes, 0.62))
    p.append((8, 2.5, (-33, -21, -9, -5, 1, 3, 7), 0.9))
    return _jouer(p, 0.40, 5.0)


# --- La radio ----------------------------------------------------------------------------------------------------------------

# Un petit air de guinguette, en fa, qui balance. [demi-tons depuis le la 440, temps].
_L, _C = 0.67, 0.33
COUPLET = [[(0, 1), (3, _L), (5, _C), (3, 1), (0, 1)], [(-4, 1), (0, _L), (3, _C), (5, 2)], [(1, 1), (5, _L), (8, _C), (5, 1), (1, 1)], [(3, 1), (2, _L), (3, _C), (7, 1), (None, 1)],
           [(8, 1), (7, _L), (5, _C), (3, 1), (0, 1)], [(5, _L), (3, _C), (0, 1), (-4, 1), (None, 1)], [(-2, 1), (1, _L), (5, _C), (3, 1), (-5, 1)], [(-4, 2), (None, 2)]]
REPONSE = COUPLET[:7] + [[(-4, 1), (0, _L), (3, _C), (8, 1), (None, 1)]]
PONT = [[(7, _L), (7, _C), (4, 1), (0, 1), (4, 1)], [(7, 2), (10, 1), (7, 1)], [(8, _L), (8, _C), (5, 1), (0, 1), (5, 1)], [(8, 2), (12, 1), (8, 1)],
        [(10, _L), (8, _C), (5, 1), (2, 1), (5, 1)], [(8, 2), (5, 1), (2, 1)], [(3, 1), (7, 1), (10, 1), (13, 1)], [(12, _L), (10, _C), (7, 1), (3, 1), (None, 1)]]
FA, RE, SOL, DO = (-28, -24, -21, -16), (-31, -28, -24, -19), (-26, -23, -19, -14), (-33, -29, -26, -21)
LA7, SOL7 = (-24, -20, -17, -12), (-26, -22, -19, -14)
SOUS_COUPLET = [FA, RE, SOL, DO, FA, RE, SOL, FA]
SOUS_PONT = [LA7, LA7, RE, RE, SOL7, SOL7, DO, DO]


def musique_radio():
    """Ce qu'attrape le transistor, toujours la même station : un orchestre de bal, serré dans une boîte (boucle de 55 s)."""
    v = 0.432
    r = np.random.default_rng(1956)
    gratte = lambda fr, d, a: pince(fr, max(d, 0.5), a, 0.60, graine=3)
    parties = [(COUPLET, SOUS_COUPLET, gratte, 0.50), (REPONSE, SOUS_COUPLET, flute, 0.30), (PONT, SOUS_PONT, accordeon, 0.24), (REPONSE, SOUS_COUPLET, None, 0.0)]
    m = sum(len(p[0]) for p in parties)
    long = int(m * 4 * v * SR)
    s = np.zeros(long + 3 * SR)
    mesure = 0
    for chant, sous, voix, force in parties:
        for i, ligne in enumerate(chant):
            t0 = mesure * 4 * v
            a = sous[i]
            for k, n in enumerate((a[0], a[1], a[2], a[3] if i % 2 else a[1])):             # la contrebasse marche
                ajouter(s, pince(note_hz(n), 0.75, 0.62, 0.22, graine=1), t0 + k * v)
            for k in (1, 3):                                                                # la guitare et le balai, à contretemps
                for j, n in enumerate(a[1:]):
                    ajouter(s, pince(note_hz(n + 12), 0.16, 0.24, 0.55, graine=4) * np.linspace(1, 0, int(0.16 * SR)) ** 0.5, t0 + k * v + 0.006 * j)
                ajouter(s, caisse(0.11, 0.17, 1956 + k, 5200), t0 + k * v)
            for k in range(4):
                ajouter(s, passe_haut(caisse(0.05, 0.10, 1960 + k, 9000), 2500), t0 + (k + _L) * v)
            ici = 0.0
            for n, d in ligne:
                if n is not None:
                    quand = t0 + ici * v + 0.006 * r.normal()
                    if voix is not None:
                        ajouter(s, voix(note_hz(n), d * v * 0.94, force), max(quand, 0.0))
                    else:                                                                     # tous ensemble pour finir
                        ajouter(s, accordeon(note_hz(n), d * v * 0.92, 0.17), max(quand, 0.0))
                        ajouter(s, flute(note_hz(n + 12), d * v * 0.90, 0.13), max(quand, 0.0))
                        ajouter(s, gratte(note_hz(n), d * v, 0.26), max(quand, 0.0))
                ici += d
            if ligne[-1][0] is None and i % 4 == 3:                                          # une clochette répond aux silences
                ajouter(s, cloche(note_hz(15), 0.6, 0.10), t0 + 3 * v)
                ajouter(s, cloche(note_hz(20), 0.7, 0.10), t0 + 3.5 * v)
            mesure += 1
    boucle = s[:long]
    boucle[: 3 * SR] += s[long:]
    # Le haut-parleur : ni grave, ni aigu, un peu de gorge, et le souffle du soir.
    boucle = passe_bas(passe_haut(boucle, 330), 3300)
    boucle = np.tanh(boucle / np.std(boucle) * 0.62)
    souffle = passe_bas(passe_haut(r.normal(0, 1, long), 900), 3600)
    return boucle + souffle * 0.022


def liste():
    """[nom, fabrique, stéréo, filtres], comme dans fabriquer_sons.py."""
    piece = "aecho=0.8:0.55:38|74:0.22|0.12,volume=1.7"
    rue = "aecho=0.8:0.6:95|170:0.26|0.14,volume=1.9"
    return [("planche_grince", planche_grince, False, None), ("planche_craque", planche_craque, False, rue), ("planche_tombe", planche_tombe, False, rue), ("voisin", voisin, False, rue),
            ("meuble_leve", meuble_leve, False, None), ("meuble_pose", meuble_pose, False, piece), ("chariot", chariot, False, None), ("interrupteur", interrupteur, False, None),
            ("feu", feu, False, None), ("feu_prend", feu_prend, False, piece), ("tic_tac", tic_tac, False, None), ("pendule", pendule, False, piece), ("grosse_caisse", grosse_caisse, False, None),
            ("velo", velo, False, None), ("bain", bain, False, piece), ("piano_0", piano_0, False, piece), ("piano_1", piano_1, False, piece), ("piano_2", piano_2, False, piece),
            ("musique_radio", musique_radio, False, "volume=0.24")]
