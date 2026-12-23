"""Ce que les gens laissent sur les trottoirs, et dont le roi meuble ses squats (scripts/trouvailles.gd, amenager.gd).

Chaque objet est posé à l'origine, au sol, et regarde vers +z ; les lits et le tapis sont longs le long de x, la tête en -x.
Ce qui s'accroche au mur a son dos en z = 0 et son milieu en y = 0 ; ce qui pend au plafond a son crochet en y = 0.
La lumière est celle d'un studio neutre, cuite aux sommets : le jeu la règle ensuite sur celle de la pièce ou de la rue."""
import math

import numpy as np

from atelier import *  # noqa: F401,F403
from logis_ville import canape as divan
from meubles import *  # noqa: F401,F403

ROUILLE, CHROME, PLASTIQUE = 0x9A5A3A, 0xC9CED6, 0xF2EFE6


def studio(s, h=1.0, r=1.4):
    """Un grand ciel doux au-dessus, un peu de jour de face, et une lampe chaude : l'objet se lit de partout."""
    s.ciel((0, h + 2.2, 0.2), (0, -1, 0), 3.4, 3.4, 90.0, 0xF2F4FF)
    s.ciel((0.4, h * 0.7 + 0.4, 2.6 + r), (0, -0.12, -1), 3.0, 2.0, 46.0, 0xFFF6E8)
    s.ciel((-2.4 - r, h * 0.7 + 0.3, 0), (1, -0.1, 0), 2.4, 1.8, 26.0, 0xDCE8FF)
    s.ciel((2.4 + r, h * 0.7 + 0.3, -0.4), (-1, -0.1, 0), 2.4, 1.8, 20.0, 0xE8ECFF)
    s.ciel((0, h * 0.7 + 0.3, -2.6 - r), (0, -0.1, 1), 2.4, 1.8, 18.0, 0xDCE4FF)
    s.lampe((0.7 + r * 0.6, h + 1.3, 1.3 + r * 0.4), 60.0, 0xFFE0B0, 0.30)
    s.ciel((-1.4 - r, h * 0.6 + 0.4, 1.4), (1, -0.1, -0.8), 1.8, 1.4, 14.0, 0xFFD9B0, LAMPES)


def ressort(s, x, y, z, h=0.16, r=0.030, tours=3, penche=0.3):
    """Le ressort qui a gagné."""
    s.tube([(x + penche * h * t + r * math.cos(t * tours * math.tau), y + h * t, z + r * math.sin(t * tours * math.tau)) for t in np.linspace(0, 1, tours * 8 + 1)], 0.0055, ACIER, 4, METAL)


def bourrelet(s, centre, taille, coul, style=TISSU, n=6.0, nu=28, nv=8):
    """Un coussin dont le tissu court droit : ses rayures ne tournent pas autour du milieu."""
    h, e = np.asarray(taille, float) * 0.5, 2.0 / n
    sg = lambda x, k: math.copysign(abs(x) ** k, x)

    def f(a, b):
        t, u = a * math.tau, (b - 0.5) * math.pi
        return np.asarray(centre, float) + [sg(math.cos(u), e) * sg(math.cos(t), e) * h[0], sg(math.sin(u), e) * h[1], sg(math.cos(u), e) * sg(math.sin(t), e) * h[2]]
    s.nappe(f, nu, nv, coul, style, carte=False, envers=True, uv=lambda a, b: (f(a, b)[0] * 1.6 + 5.0, f(a, b)[2] + f(a, b)[1] + 5.0))


def drape(s, x0, x1, y, haut, demi, coul, style=TISSU):
    """Une bande d'étoffe jetée en travers d'un matelas, d'un bord à l'autre."""
    sg = lambda v: math.copysign(abs(v) ** 0.30, v)

    def f(a, b):
        t = math.pi * (1.06 - 1.12 * b)
        return np.array([x0 + (x1 - x0) * a, y + haut * sg(math.sin(t)) + 0.005 * math.sin(9 * a + 5 * b), demi * sg(math.cos(t))])
    s.nappe(f, 3, 16, coul, style, carte=False, envers=True)


def chiffres(s, texte, x, y, z, h, coul):
    """Un nombre au pochoir, en petites barres : pas d'image à emporter pour deux chiffres."""
    barres = {"4": [(0, 2, 0, 1), (0, 1, 1, 1), (1, 2, 1, 0)], "2": [(0, 2, 1, 2), (1, 2, 1, 1), (1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)]}
    for k, c in enumerate(texte):
        for x0, y0, x1, y1 in barres[c]:
            a, b = np.array([x0 * 0.30, y0 * 0.5]) * h, np.array([x1 * 0.30, y1 * 0.5]) * h
            m, d = (a + b) / 2 + [x + k * h * 0.52, y], np.abs(b - a) + h * 0.09
            s.boite((m[0], m[1], z), (d[0], d[1], 0.003), coul, biseau=0.0)


# --- Se coucher --------------------------------------------------------------------------------------------------------

def matelas(s):
    bourrelet(s, (0, 0.135, 0), (1.90, 0.25, 0.92), 0xF2ECDC, RAYURES, 9.0, 32, 10)
    for a in range(6):
        for b in range(3):
            s.boule((-0.75 + 0.30 * a, 0.250, -0.27 + 0.27 * b), (0.017, 0.010, 0.017), 0x8C5A5A, 6, 3, TISSU)
    for y in (0.045, 0.225):
        s.tube([(0.93 * math.copysign(abs(math.cos(a)) ** 0.22, math.cos(a)), y, 0.44 * math.copysign(abs(math.sin(a)) ** 0.22, math.sin(a))) for a in np.linspace(0, math.tau, 41)[:-1]], 0.011, 0xA8705E, 4, TISSU, True)
    ressort(s, 0.52, 0.24, 0.12)
    s.coussin((-0.74, 0.315, 0.0), (0.34, 0.13, 0.62), 0xE9E2D2, 0.05, TISSU, 3.0, 12, 6)


def lit_cage(s):
    bleu = 0x4E6E8C
    for c in (-1, 1):
        x = 0.93 * c
        s.tube([(x, 0.05, -0.38), (x, 0.74, -0.38), (x, 0.80, -0.32), (x, 0.80, 0.32), (x, 0.74, 0.38), (x, 0.05, 0.38)], 0.017, bleu, 7, METAL)
        for k in range(5):
            s.tube([(x, 0.34, -0.24 + 0.12 * k), (x, 0.79, -0.24 + 0.12 * k)], 0.007, bleu, 5, METAL)
        for z in (-0.38, 0.38):
            s.tour((x, 0.0, z), [(0.0, 0.0), (0.030, 0.012), (0.030, 0.045), (0.0, 0.06)], 0x2A2A30, 9)
        s.tube([(0.93 * c, 0.34, 0.38 * d) for d in (-1, 1)], 0.014, bleu, 6, METAL)
    for z in (-0.38, 0.38):
        s.tube([(-0.93, 0.34, z), (0.93, 0.34, z)], 0.014, bleu, 6, METAL)
        s.tube([(0.0, 0.34, z), (0.10, 0.03, z)], 0.012, bleu, 6, METAL)
    for k in range(9):
        s.tube([(-0.80 + 0.20 * k, 0.335, -0.38), (-0.80 + 0.20 * k, 0.335, 0.38)], 0.004, ACIER, 4, METAL)
    bourrelet(s, (0, 0.415, 0), (1.80, 0.14, 0.74), 0xEDE4D0, RAYURES, 7.0, 24, 6)
    # La couverture : des bandes cousues l'une à l'autre, et un drap rabattu.
    x = -0.42
    for large, coul in ((0.16, 0xFBF6EA), (0.10, 0xB4533E), (0.08, 0xE9C46A), (0.14, 0xB4533E), (0.08, 0x3E6A7A), (0.14, 0xB4533E), (0.08, 0xE9C46A), (0.14, 0xB4533E), (0.08, 0x3E6A7A), (0.27, 0xB4533E)):
        drape(s, x, x + large, 0.430, 0.092 if coul == 0xFBF6EA else 0.086, 0.395, coul)
        x += large
    s.coussin((-0.68, 0.530, 0.0), (0.32, 0.12, 0.56), 0xFBF6EA, 0.0, TISSU, 3.0, 12, 6)


def transat(s):
    bois = 0xB98A52
    for c in (-1, 1):
        x = 0.29 * c
        s.tube([(x, 0.02, 0.56), (x, 0.88, -0.46)], 0.018, bois, 6, BOIS)
        s.tube([(x * 0.88, 0.02, -0.40), (x * 0.88, 0.42, 0.44)], 0.018, bois, 6, BOIS)
        s.tube([(x * 1.02, 0.40, 0.10), (x * 1.02, 0.36, -0.42)], 0.012, bois, 5, BOIS)
    for y, z in ((0.87, -0.45), (0.42, 0.44), (0.06, 0.51), (0.06, -0.38)):
        s.tube([(-0.30, y, z), (0.30, y, z)], 0.015, bois, 6, BOIS)

    def toile(a, b, e=0.0):
        t = 1 - b
        y = 0.42 + (0.87 - 0.42) * t - 0.30 * math.sin(math.pi * min(1.0, t * 1.12)) * (1.0 - 0.35 * t)
        z = 0.44 - 0.89 * t
        return np.array([0.255 * (2 * a - 1), y + e, z])
    teintes = (0xF2E9D6, 0xD8503E)
    for k in range(7):
        for e, envers in ((0.012, True), (-0.012, False)):
            s.nappe(lambda a, b, k=k, e=e: toile((k + a) / 7.0, b, e), 1, 14, teintes[k % 2], UNI, carte=False, envers=envers)


# --- S'asseoir ------------------------------------------------------------------------------------------------------------

def crapaud(s):
    fauteuil(s, 0, 0, 0.0, 0x5E8A4C, NOYER, 1.05)
    ressort(s, 0.10, 0.52, 0.16, 0.15)
    s.boite((-0.37, 0.655, 0.12), (0.13, 0.012, 0.15), 0xC85A44, 0.25, TISSU, 0.004)
    for k in range(21):
        x = -0.33 + 0.033 * k
        z = 0.366 - 0.10 * max(0.0, abs(x) - 0.26) ** 1.2 * 6.0
        s.tube([(x, 0.225, z), (x, 0.075, z - 0.006)], 0.0125, (0xD9B45E, 0xC9A04A)[k % 2], 5, UNI)
    s.tube([(-0.35, 0.225, 0.330), (-0.27, 0.225, 0.372), (0.27, 0.225, 0.372), (0.35, 0.225, 0.330)], 0.014, 0x8C3B3A, 6)


def canape(s):
    rose = 0xC98A7E
    divan(s, 0, 0, 1.72, 0.0, rose)
    for k in range(46):                          # des fleurs, comme on n'en fait plus, heureusement
        a, b, c = alea(k + 3), alea(k + 53), alea(k + 97)
        fleur = (0xF6E3C0, 0x8C3B4A, 0xE8B0A0)[k % 3]
        if k % 2:
            ou, r = (-0.72 + 1.44 * a, 0.504, -0.16 + 0.48 * b), (0.034, 0.006, 0.034)
        else:
            y = 0.52 + 0.36 * b
            ou, r = (-0.72 + 1.44 * a, y, -0.232 - 0.12 * (y - 0.66)), (0.034, 0.034, 0.008)
        s.boule(ou, r, fleur, 6, 3, TISSU)
    ressort(s, 0.46, 0.49, 0.18, 0.12)


def chaise_ecole(s):
    vert = 0x4E8070
    for c in (-1, 1):
        x = 0.18 * c
        s.tube([(x * 1.08, 0.015, 0.20), (x, 0.43, 0.17), (x, 0.45, 0.0), (x, 0.45, -0.16), (x, 0.80, -0.22)], 0.012, vert, 7, METAL)
        s.tube([(x * 1.08, 0.015, -0.24), (x, 0.44, -0.10)], 0.012, vert, 7, METAL)
        for z in (0.20, -0.24):
            s.tour((x * 1.08, 0.0, z), [(0.0, 0.0), (0.017, 0.004), (0.015, 0.03), (0.0, 0.032)], 0x26262C, 7)
    s.coussin((0, 0.468, 0.01), (0.40, 0.030, 0.38), 0xC99658, 0.0, BOIS, 6.0, 16, 4)
    s.nappe(lambda a, b: np.array([0.20 * (2 * a - 1), 0.64 + 0.17 * b, -0.205 - 0.030 * b - 0.030 * (1 - (2 * a - 1) ** 2)]), 8, 2, 0xC99658, BOIS, carte=False)
    s.nappe(lambda a, b: np.array([0.20 * (2 * a - 1), 0.64 + 0.17 * b, -0.219 - 0.030 * b - 0.030 * (1 - (2 * a - 1) ** 2)]), 8, 2, 0xA87A44, BOIS, carte=False, envers=True)
    s.boite((0.06, 0.486, 0.05), (0.11, 0.003, 0.010), 0x5A3A26, 0.5, biseau=0.0)      # gravé au compas : on ne saura pas qui


def siege_auto(s):
    gris, raye = 0x4A4E5C, 0xC8503C
    for c in (-1, 1):
        s.boite((0.18 * c, 0.035, 0.0), (0.045, 0.05, 0.62), ACIER, style=METAL)
    s.coussin((0, 0.20, 0.06), (0.56, 0.26, 0.58), gris, 0.0, TISSU, 4.4, 16, 8)
    dos = rot((1, 0, 0), -0.24)
    s.coussin((0, 0.60, -0.27), (0.54, 0.72, 0.20), gris, 0.0, TISSU, 4.0, 16, 8, base=dos)
    for c in (-1, 1):
        s.coussin((0.23 * c, 0.27, 0.07), (0.13, 0.20, 0.52), fonce(gris, 0.2), 0.0, VELOURS, 3.0, 10, 6)
        s.coussin((0.23 * c, 0.60, -0.20), (0.12, 0.58, 0.18), fonce(gris, 0.2), 0.0, VELOURS, 3.0, 10, 6, base=dos)
    for x in (-0.05, 0.05):
        s.boite((x, 0.334, 0.06), (0.035, 0.008, 0.46), raye, style=TISSU, biseau=0.0)
        s.boite((x, 0.62, -0.168), (0.035, 0.50, 0.008), raye, style=TISSU, biseau=0.0, base=dos)
    s.coussin((0, 1.03, -0.36), (0.28, 0.17, 0.12), fonce(gris, 0.1), 0.0, TISSU, 3.2, 10, 6, base=dos)
    s.tube([(-0.28, 0.84, -0.32), (-0.31, 0.5, -0.12), (-0.30, 0.24, 0.12), (-0.26, 0.05, 0.30), (-0.12, 0.012, 0.42)], 0.010, 0x26262C, 4, TISSU)
    s.boite((-0.09, 0.014, 0.43), (0.07, 0.012, 0.035), ACIER, 0.5, METAL, 0.0)


def pouf(s):
    noir = 0x33333C
    s.tour((0, 0, 0), [(0.20, 0.0), (0.33, 0.0), (0.385, 0.04), (0.40, 0.11), (0.385, 0.18), (0.33, 0.22), (0.20, 0.22)], noir, 26, UNI)
    for k in range(20):                          # les pavés de gomme
        a = math.tau * k / 20
        s.boite((0.392 * math.cos(a), 0.11, 0.392 * math.sin(a)), (0.030, 0.15, 0.075), fonce(noir, 0.25), -a, biseau=0.006)
    s.coussin((0, 0.275, 0), (0.70, 0.17, 0.70), 0xE0A63C, 0.0, VELOURS, 2.4, 22, 7)
    s.boule((0, 0.362, 0), (0.030, 0.016, 0.030), 0x8C3B3A, 9, 4)
    s.tube([(0.352 * math.cos(a), 0.272, 0.352 * math.sin(a)) for a in np.linspace(0, math.tau, 33)[:-1]], 0.014, 0x8C3B3A, 6, UNI, True)


def trone(s):
    blanc = 0xF6F6F2
    s.tour((0, 0, -0.02), [(0.15, 0.0), (0.155, 0.03), (0.115, 0.10), (0.105, 0.20), (0.15, 0.31), (0.195, 0.38)], blanc, 20, POTERIE)
    ovale = lambda r, y, k: [(r * math.cos(a), y, 0.04 + r * 1.26 * math.sin(a)) for a in np.linspace(0, math.tau, k + 1)[:-1]]
    s.nappe(lambda a, b: np.array([(0.11 + 0.085 * b) * math.cos(a * math.tau), 0.20 + 0.20 * b, 0.04 + (0.11 + 0.085 * b) * (1 + 0.26 * b) * math.sin(a * math.tau)]), 24, 4, blanc, POTERIE, carte=False, envers=True)
    s.nappe(lambda a, b: np.array([(0.05 + 0.115 * b) * math.cos(a * math.tau), 0.24 + 0.155 * b, 0.04 + (0.05 + 0.115 * b) * 1.24 * math.sin(a * math.tau)]), 24, 4, 0xE4ECEE, POTERIE, carte=False)
    s.poly([(0.11 * math.cos(a), 0.135 * math.sin(a)) for a in np.linspace(0, math.tau, 21)[:-1]], (0, 0.285, 0.04), (0, 0, 1), (1, 0, 0), 0x9CC4CE, UNI, carte=False)
    s.tube(ovale(0.180, 0.405, 30), 0.024, 0xB07C3C, 7, BOIS, True)
    with s.ici((0, 0.42, -0.205), base=rot((1, 0, 0), -0.10)):                      # l'abattant relevé : la couronne est peinte dessus
        s.extruder([(0.195 * math.cos(a), 0.235 + 0.235 * math.sin(a)) for a in np.linspace(0, math.tau, 27)[:-1]], (0, 0, -0.012), (1, 0, 0), (0, 1, 0), 0.024, 0xB07C3C, BOIS, dos=True, carte=False)
        s.extruder([(-0.09, 0.19), (0.09, 0.19), (0.105, 0.30), (0.05, 0.25), (0.0, 0.32), (-0.05, 0.25), (-0.105, 0.30)], (0, 0, 0.012), (1, 0, 0), (0, 1, 0), 0.006, 0xE8BE4A, OR, carte=False)
    s.boite((0, 0.350, -0.27), (0.30, 0.10, 0.28), blanc, style=POTERIE, biseau=0.03)
    s.boite((0, 0.585, -0.335), (0.42, 0.37, 0.17), blanc, style=POTERIE, biseau=0.03)
    s.boite((0, 0.785, -0.335), (0.45, 0.035, 0.19), blanc, style=POTERIE, biseau=0.012)
    s.tour((0, 0.802, -0.335), [(0.030, 0.0), (0.030, 0.015), (0.0, 0.02)], LAITON, 10, OR)
    s.tube([(0.21, 0.44, -0.36), (0.25, 0.42, -0.36), (0.25, 0.16, -0.36), (0.28, 0.10, -0.34)], 0.012, CHROME, 7, METAL)


# --- Poser, ranger ------------------------------------------------------------------------------------------------------------

def palette(s):
    for etage in (0.0, 0.148):
        d = 0.006 * (1 if etage else -1)
        for z in (-0.35, 0.0, 0.35):
            s.boite((d, etage + 0.011, z), (1.20, 0.020, 0.10), 0xB08A5A, style=BOIS, sans="y" if etage == 0 else "")
            for x in (-0.52, 0.0, 0.52):
                s.boite((x + d, etage + 0.062, z), (0.14, 0.082, 0.10), 0xC09A68, style=BOIS, sans="yY")
        for k in range(7):
            x = -0.54 + 0.18 * k
            c = (0xC9A26C, 0xB98E58, 0xD2AE7A)[int(alea(k + etage * 90) * 3)]
            s.boite((x + d, etage + 0.114, 0), (0.115 if k % 2 else 0.145, 0.022, 0.80), c, style=BOIS)
    for x, z in ((-0.54, 0.35), (0.18, -0.35), (0.54, 0.0)):
        for e in (-0.02, 0.02):
            s.boule((x + e, 0.274, z), (0.005, 0.003, 0.005), 0x5A5A62, 5, 3, METAL)


def touret(s):
    bois = 0xBE9358
    for y in (0.0, 0.575):
        s.tour((0, y, 0), [(0.0, 0.0), (0.46, 0.0), (0.465, 0.006), (0.465, 0.034), (0.46, 0.040), (0.0, 0.040)], bois, 30, BOIS, carte=False)
        for k in range(5):                       # les planches du plateau
            z = -0.32 + 0.16 * k
            l = math.sqrt(max(0.46 ** 2 - z ** 2, 0.0)) - 0.01
            s.boite((0, y + 0.0405, z), (2 * l, 0.0015, 0.006), 0x6E4C2A, biseau=0.0)
    s.tour((0, 0.04, 0), [(0.20, 0.0), (0.20, 0.535)], 0xA67C46, 18, BOIS)
    for k in range(10):
        a = math.tau * k / 10
        s.tube([(0.205 * math.cos(a), 0.05, 0.205 * math.sin(a)), (0.205 * math.cos(a), 0.57, 0.205 * math.sin(a))], 0.006, 0x6E4C2A, 4)
    s.tour((0, 0.615, 0), [(0.050, 0.002), (0.0, 0.003)], 0x2A2024, 14)
    for a in (0.5, 2.6, 4.7):
        s.tour((0.28 * math.cos(a), 0.614, 0.28 * math.sin(a)), [(0.0, 0.014), (0.012, 0.012), (0.024, 0.004), (0.026, 0.0)], ROUILLE, 8, METAL)


def formica(s):
    bleu = 0x8CC0CC
    s.boite((0, 0.735, 0), (0.98, 0.028, 0.66), bleu, biseau=0.006)
    for z in (-0.331, 0.331):
        s.boite((0, 0.735, z), (0.98, 0.032, 0.008), CHROME, style=METAL, biseau=0.0)
    for x in (-0.491, 0.491):
        s.boite((x, 0.735, 0), (0.008, 0.032, 0.66), CHROME, style=METAL, biseau=0.0)
    s.boite((0, 0.672, 0), (0.86, 0.09, 0.54), 0xEAE4D4, sans="Yy")
    s.boite((0, 0.672, 0.276), (0.36, 0.075, 0.012), 0xF6F1E4)
    s.boule((0, 0.672, 0.296), 0.016, CHROME, 8, 5, METAL)
    for a in (-1, 1):
        for b in (-1, 1):
            s.tube([(a * 0.40, 0.70, b * 0.24), (a * 0.445, 0.012, b * 0.275)], [0.017, 0.011], CHROME, 8, METAL)
    for k in range(14):
        s.boule((-0.42 + 0.84 * alea(k), 0.7495, -0.28 + 0.56 * alea(k + 31)), (0.010, 0.0012, 0.010), (0xF6F1E4, 0x5A98A8)[k % 2], 5, 3)


def caisse(s):
    l, p, h = 0.52, 0.34, 0.34
    for c in (-1, 1):
        for k in range(3):
            s.boite((0, 0.055 + 0.115 * k, c * (p / 2 - 0.008)), (l, 0.095, 0.014), (0xD2AA70, 0xC2965A)[(k + (c > 0)) % 2], style=BOIS)
        for k in range(3):
            s.boite((c * (l / 2 - 0.010), 0.055 + 0.115 * k, 0), (0.016, 0.100, p - 0.03), 0xC9A064, style=BOIS)
        for d in (-1, 1):
            s.boite((c * (l / 2 - 0.035), h / 2, d * (p / 2 - 0.030)), (0.030, h, 0.030), 0xA87C48, style=BOIS)
    for k in range(3):
        s.boite((0, h - 0.006, (k - 1) * 0.112), (l, 0.012, 0.100), (0xD2AA70, 0xC2965A, 0xCBA268)[k], style=BOIS)
    s.boule((0.0, 0.170, p / 2 + 0.001), (0.055, 0.050, 0.003), 0xC8463A, 12, 5)      # une pomme au pochoir
    s.boite((0.012, 0.226, p / 2 + 0.002), (0.030, 0.012, 0.003), 0x5E8A4C, base=rot((0, 0, 1), 0.6), biseau=0.0)


def commode(s):
    bois, l, p = 0x9A6844, 0.92, 0.44
    s.boite((0, 0.47, 0), (l, 0.72, p), bois, style=BOIS, sans="y")
    s.boite((0, 0.845, 0.01), (l + 0.06, 0.035, p + 0.06), clair(bois, 0.12), style=BOIS)
    for a in (-1, 1):
        for b in (-1, 1):
            s.tour((a * 0.40, 0, b * 0.17), [(0.016, 0.0), (0.026, 0.05), (0.034, 0.12)], fonce(bois, 0.3), 8, BOIS)
    z = p / 2
    for k in range(4):
        y = 0.20 + 0.165 * k
        if k == 2:                               # celui-là manque : il reste une chaussette
            s.rect((-l / 2 + 0.05, y - 0.066, z + 0.001), (l - 0.10, 0, 0), (0, 0.140, 0), 0x2A1C18, BOIS, carte=False)
            s.tube([(0.14, y + 0.0, z - 0.01), (0.15, y - 0.055, z + 0.03), (0.15, y - 0.15, z + 0.035), (0.20, y - 0.185, z + 0.038)], [0.030, 0.032, 0.030, 0.022], 0xD86A5A, 7, TISSU)
            s.tube([(0.150, y - 0.085, z + 0.034), (0.150, y - 0.105, z + 0.035)], 0.0335, 0xF2E6C8, 7, TISSU)
            continue
        dx = 0.10 if k == 3 else 0.0
        s.boite((0, y + 0.004, z + 0.010 + dx / 2), (l - 0.10, 0.142, 0.022 + dx), clair(bois, 0.06), style=BOIS)
        s.cadre((-l / 2 + 0.075, y - 0.050, z + 0.021 + dx), (l - 0.15, 0, 0), (0, 0.108, 0), 0.020, fonce(bois, 0.12), 0.008, BOIS)
        for c in (-1, 1):
            s.boule((0.24 * c, y + 0.004, z + 0.044 + dx), 0.017, LAITON, 8, 5, OR)


def casier(s):
    vert, h, l, p = 0x4E8A84, 1.62, 0.62, 0.42
    s.boite((0, h / 2 + 0.06, 0), (l, h, p), vert, style=METAL)
    for a in (-1, 1):
        for b in (-1, 1):
            s.boite((a * (l / 2 - 0.03), 0.03, b * (p / 2 - 0.03)), (0.035, 0.07, 0.035), fonce(vert, 0.35), style=METAL)
        x = a * l / 4
        z = p / 2
        ouvert = 0.0 if a < 0 else 0.32          # la porte de droite ne ferme plus
        with s.ici((x + a * (l / 4 - 0.02), h / 2 + 0.06, z + 0.004), -ouvert * a):
            u = -a * (l / 4 - 0.022)
            s.boite((u, 0, 0.008), (l / 2 - 0.04, h - 0.06, 0.018), clair(vert, 0.10), style=METAL)
            for k in range(4):
                for y in (0.60, -0.62):
                    s.boite((u, y + 0.035 * k, 0.019), (0.15, 0.010, 0.006), fonce(vert, 0.45), biseau=0.0)
            s.boite((u, 0.40, 0.020), (0.085, 0.055, 0.005), 0xF2ECDC, biseau=0.0)
            s.boite((u + a * -0.085, 0.02, 0.026), (0.018, 0.10, 0.018), CHROME, style=METAL)
        if a > 0:
            s.rect((0.01, 0.10, z + 0.0015), (l / 2 - 0.03, 0, 0), (0, h - 0.08, 0), 0x22343A, carte=False)
    chiffres(s, "42", -l / 4 + 0.012 - 0.022, h / 2 + 0.06 + 0.40 - 0.020, p / 2 + 0.0275, 0.040, 0x2A2430)
    s.boite((0.08, h + 0.075, 0.03), (0.30, 0.03, 0.22), 0xB8683F, 0.2, UNI)
    s.boite((0.09, h + 0.105, 0.03), (0.26, 0.03, 0.20), 0x5A6E9A, 0.05, UNI)


def malle(s):
    toile, l, p, h = 0x5E7A54, 0.92, 0.50, 0.46
    s.boite((0, h * 0.36, 0), (l, h * 0.70, p), toile, style=TISSU)
    s.boite((0, h * 0.85, 0), (l + 0.008, h * 0.27, p + 0.008), toile, style=TISSU, biseau=0.03)
    for x in (-l * 0.30, l * 0.30):
        s.boite((x, h * 0.50, 0), (0.055, h * 1.0, p + 0.018), 0xB08048, style=BOIS)
    for y in (0.012, h * 0.70, h * 0.985):
        s.boite((0, y, p / 2 + 0.003), (l + 0.012, 0.024, 0.010), 0x7A4E2E, style=BOIS, biseau=0.0)
        s.boite((0, y, -p / 2 - 0.003), (l + 0.012, 0.024, 0.010), 0x7A4E2E, style=BOIS, biseau=0.0)
    for a in (-1, 1):
        for b in (-1, 1):
            for y in (0.03, h * 0.955):
                s.boite((a * (l / 2 - 0.015), y, b * (p / 2 - 0.015)), (0.060, 0.055, 0.060), LAITON, style=OR, biseau=0.012)
        s.tube([(a * (l / 2 + 0.010), h * 0.44, -0.08), (a * (l / 2 + 0.040), h * 0.38, -0.05), (a * (l / 2 + 0.040), h * 0.38, 0.05), (a * (l / 2 + 0.010), h * 0.44, 0.08)], 0.011, 0x7A4E2E, 6, VELOURS)
    s.boite((0, h * 0.68, p / 2 + 0.012), (0.11, 0.10, 0.020), LAITON, style=OR)
    s.boite((0, h * 0.66, p / 2 + 0.024), (0.018, 0.030, 0.004), 0x2A2024, biseau=0.0)
    for x, y, c, a in ((-0.12, 0.16, 0xE8C060, 0.2), (0.13, 0.14, 0xD86A5A, -0.15), (0.40, 0.20, 0x8CB4CC, 0.1)):       # les étiquettes d'hôtels où elle est allée sans nous
        s.boite((x, y, p / 2 + 0.003), (0.10, 0.075, 0.004), c, base=rot((0, 0, 1), a), biseau=0.0)
        s.boite((x, y, p / 2 + 0.0055), (0.070, 0.010, 0.002), 0xFBF4E4, base=rot((0, 0, 1), a), biseau=0.0)


def echelle(s):
    bois = 0xA87C4C
    for c in (-1, 1):
        for d in (-1, 1):
            s.boite((c * 0.42, 0.74, d * 0.105), (0.034, 1.52, 0.050), bois, base=rot((1, 0, 0), -0.10 * d), style=BOIS)
        s.boule((c * 0.42, 1.48, 0.0), 0.024, ACIER, 8, 5, METAL)
    for k, y in enumerate((0.26, 0.66, 1.06)):
        prof = 0.42 - 0.085 * k
        s.boite((0, y, 0), (1.12, 0.024, prof), (0xD2AA70, 0x8CB0A8, 0xC2965A)[k], style=BOIS)
    s.boite((0, 1.42, 0), (0.86, 0.030, 0.16), bois, style=BOIS)
    for k in range(9):                           # des livres sans fin : la dernière page manque à tous
        h = 0.17 + 0.07 * alea(k)
        s.boite((-0.42 + 0.047 * k, 0.672 + h / 2, -0.01), (0.036, h, 0.15), (0x8C3B4A, 0x3E6A8C, 0xD9A84A, 0x5E8A4C, 0x7A5A8C)[k % 5], biseau=0.003)
    s.boite((0.06, 0.672 + 0.09, -0.01), (0.034, 0.21, 0.15), 0xC8683C, base=rot((0, 0, 1), 0.42), biseau=0.003)
    s.tour((0.34, 0.672, 0.0), [(0.0, 0.0), (0.055, 0.0), (0.075, 0.09), (0.045, 0.16), (0.050, 0.19), (0.0, 0.185)], 0x5A8FA8, 12, POTERIE)
    s.boite((0.18, 0.31, 0.0), (0.34, 0.08, 0.24), 0xB08A5A, 0.1, BOIS)
    s.tour((-0.28, 1.072, 0.0), [(0.0, 0.0), (0.05, 0.0), (0.05, 0.10), (0.0, 0.10)], 0xD8503E, 11, METAL)


# --- Éclairer -------------------------------------------------------------------------------------------------------------------

def lampadaire(s):
    s.tour((0, 0, 0), [(0.0, 0.0), (0.155, 0.0), (0.160, 0.015), (0.060, 0.045), (0.022, 0.09), (0.020, 0.35), (0.032, 0.40), (0.018, 0.46), (0.016, 1.26)], 0x8A5A34, 16, BOIS)
    s.tour((0, 1.24, 0), [(0.265, 0.0), (0.235, 0.09), (0.160, 0.27), (0.150, 0.30)], 0xE6A96A, 22, TISSU)
    s.tour((0, 1.24, 0), [(0.150, 0.298), (0.235, 0.088), (0.263, 0.001)], 0xFFE2A8, 22, LUMIERE, vitre=True)
    s.tube([(0.266 * math.cos(a), 1.243, 0.266 * math.sin(a)) for a in np.linspace(0, math.tau, 33)[:-1]], 0.010, 0x9A3E3A, 5, TISSU, True)
    for k in range(34):
        a = math.tau * k / 34
        if k in (7, 8, 21):                      # le chat est passé
            continue
        s.tube([(0.265 * math.cos(a), 1.238, 0.265 * math.sin(a)), (0.268 * math.cos(a), 1.150, 0.268 * math.sin(a))], 0.0062, 0x9A3E3A, 4, TISSU)
    s.boule((0, 1.36, 0), (0.045, 0.055, 0.045), 0xFFF2CC, 9, 6, LUMIERE)
    s.tube([(0.02, 1.22, 0.02), (0.05, 1.02, 0.04)], 0.003, 0xD9B45E, 4)
    s.boule((0.05, 1.01, 0.04), 0.011, 0xD9B45E, 6, 4, OR)


def champignon(s):
    s.tour((0, 0, 0), [(0.0, 0.0), (0.085, 0.0), (0.088, 0.010), (0.045, 0.050), (0.030, 0.13), (0.034, 0.19)], 0xF2E9D6, 16, POTERIE)
    s.tour((0, 0.15, 0), [(0.150, 0.0), (0.158, 0.020), (0.150, 0.055), (0.135, 0.085), (0.110, 0.110), (0.080, 0.130), (0.040, 0.142), (0.0, 0.145)], 0xE8743A, 40, POTERIE)
    s.tour((0, 0.15, 0), [(0.0, 0.060), (0.10, 0.045), (0.150, 0.002)], 0xFFE0A0, 20, LUMIERE, vitre=True)
    for a, r, y in ((0.4, 0.105, 0.110), (1.9, 0.125, 0.085), (3.1, 0.09, 0.120), (4.4, 0.125, 0.085), (5.5, 0.06, 0.135)):
        s.boule((r * math.cos(a), 0.152 + y, r * math.sin(a)), (0.021, 0.012, 0.021), 0xFFF0D0, 9, 5)


def chandelier(s):
    s.tour((0, 0, 0), [(0.0, 0.0), (0.075, 0.0), (0.078, 0.010), (0.030, 0.030), (0.014, 0.060), (0.022, 0.10), (0.012, 0.14), (0.012, 0.22), (0.024, 0.24), (0.026, 0.25)], LAITON, 14, OR)
    for c, teinte, h in ((-1, 0xF6EEDC, 0.075), (0, 0xD86A5A, 0.13), (1, 0x8CB4A8, 0.05)):
        x, y = 0.105 * c, 0.232 if c == 0 else 0.215
        if c:
            s.tube([(0, 0.15, 0), (0.05 * c, 0.135, 0), (0.10 * c, 0.155, 0), (x, y, 0)], 0.008, LAITON, 6, OR)
            s.tour((x, y, 0), [(0.0, 0.0), (0.024, 0.004), (0.026, 0.012), (0.016, 0.014), (0.016, 0.025)], LAITON, 10, OR)
        s.tour((x, y + 0.012, 0), [(0.012, 0.0), (0.0125, h), (0.0, h + 0.004)], teinte, 9)
        s.tube([(x + 0.012, y + h * 0.9, 0.004), (x + 0.0145, y + h * 0.45, 0.006)], [0.004, 0.0055], clair(teinte, 0.2), 4)
        s.boule((x, y + h + 0.040, 0), (0.0095, 0.026, 0.0095), 0xFFD070, 7, 5, LUMIERE)


def feu_chantier(s):
    s.boite((0, 0.115, 0), (0.22, 0.23, 0.14), 0xE8B62C, biseau=0.018)
    s.boite((0, 0.115, 0.072), (0.15, 0.05, 0.004), 0x2A2A30, biseau=0.0)
    s.tour((0, 0.23, 0), [(0.0, 0.0), (0.050, 0.0), (0.045, 0.030)], 0x2A2A30, 14)
    s.tour((0, 0.35, -0.032), [(0.0, 0.0), (0.090, 0.0), (0.098, 0.010), (0.098, 0.052), (0.090, 0.062), (0.0, 0.080)], 0xFF9A30, 20, LUMIERE, base=rot((1, 0, 0), math.pi / 2))
    s.tour((0, 0.35, -0.030), [(0.101, 0.018), (0.106, 0.022), (0.106, 0.040), (0.101, 0.044)], 0x2A2A30, 20, base=rot((1, 0, 0), math.pi / 2))
    s.tube([(-0.10, 0.235, 0), (-0.13, 0.36, 0), (-0.07, 0.47, 0), (0.07, 0.47, 0), (0.13, 0.36, 0), (0.10, 0.235, 0)], 0.008, 0x2A2A30, 6)


def guirlande(s):
    couleurs = (0xFF7A5A, 0xFFD060, 0x7AC8FF, 0xFF9AC0, 0x9AE08A)
    f = lambda t: np.array([-0.85 + 1.70 * t, 0.15 - 0.34 * math.sin(math.pi * t) + 0.02 * math.sin(9 * t), 0.030])
    s.tube([f(t) for t in np.linspace(0, 1, 29)], 0.0055, 0x26343A, 4)
    for c in (0.0, 1.0):
        s.boule(f(c), 0.016, ACIER, 7, 4, METAL)
    for k in range(11):
        p = f((k + 0.5) / 11)
        s.tour(p - [0, 0.030, 0], [(0.010, 0.0), (0.012, 0.026), (0.0, 0.030)], 0x26343A, 8)
        s.boule(p - [0, 0.058, 0], (0.024, 0.032, 0.024), couleurs[k % 5], 9, 6, LUMIERE if k != 6 else UNI)


# --- Décorer --------------------------------------------------------------------------------------------------------------------

def miroir(s):
    l, h = 0.66, 0.98
    s.rect((-l / 2, -h / 2, 0.012), (l, 0, 0), (0, h, 0), 0xD8E4EA, GLACE, carte=True)
    s.cadre((-l / 2, -h / 2, 0.0), (l, 0, 0), (0, h, 0), 0.085, 0xD9A84A, 0.045, OR)
    for a, b in (((0.12, 0.20), (-0.06, 0.02)), ((-0.06, 0.02), (0.02, -0.18)), ((-0.06, 0.02), (-0.24, 0.10)), ((-0.06, 0.02), (-0.20, -0.22)), ((0.12, 0.20), (0.29, 0.26))):
        s.tube([(a[0], a[1], 0.014), (b[0], b[1], 0.014)], 0.0022, 0xF6FAFF, 3)
    for c in (-1, 1):
        s.tube([(c * 0.05, h / 2 + 0.075, 0.03), (c * 0.13, h / 2 + 0.12, 0.03), (c * 0.20, h / 2 + 0.07, 0.03), (c * 0.15, h / 2 + 0.045, 0.03)], [0.020, 0.017, 0.013, 0.010], 0xD9A84A, 6, OR)
    s.boule((0, h / 2 + 0.10, 0.03), (0.045, 0.055, 0.025), 0xD9A84A, 9, 6, OR)


def portrait(s):
    l, h = 0.54, 0.68
    s.rect((-l / 2, -h / 2, 0.010), (l, 0, 0), (0, h, 0), 0x5E7264, UNI, carte=True)
    s.cadre((-l / 2, -h / 2, 0.0), (l, 0, 0), (0, h, 0), 0.070, 0x9A6A34, 0.040, BOIS)
    with s.ici((0, 0, 0.011)):                   # un notable. Personne ne sait lequel ; lui non plus, à voir sa tête.
        s.extruder([(-0.23, -0.34), (0.23, -0.34), (0.20, -0.15), (0.08, -0.09), (-0.08, -0.09), (-0.20, -0.15)], (0, 0, 0), (1, 0, 0), (0, 1, 0), 0.006, 0x2A2A38, carte=False)
        s.extruder([(-0.045, -0.20), (0.0, -0.28), (0.045, -0.20), (0.035, -0.08), (-0.035, -0.08)], (0, 0, 0.004), (1, 0, 0), (0, 1, 0), 0.006, 0xF2EDE0, carte=False)
        s.boule((0, 0.045, 0.010), (0.098, 0.125, 0.012), 0xE8BE9A, 16, 6)
        for c in (-1, 1):
            s.boule((c * 0.098, 0.045, 0.008), (0.020, 0.030, 0.008), 0xDCA888, 8, 4)
            s.boule((c * 0.038, 0.070, 0.020), (0.017, 0.011, 0.004), 0xFBF8F0, 8, 4)
            s.boule((c * 0.034 + 0.008, 0.069, 0.024), (0.007, 0.008, 0.003), 0x2A2430, 6, 4)
            s.boite((c * 0.040, 0.098, 0.022), (0.050, 0.010, 0.005), 0x5A4636, base=rot((0, 0, 1), c * 0.25), biseau=0.0)
            s.tube([(0.0, -0.012, 0.022), (c * 0.045, -0.022, 0.022), (c * 0.085, 0.004, 0.022), (c * 0.092, 0.028, 0.021)], [0.014, 0.016, 0.009, 0.003], 0x5A4636, 5)
            s.boule((c * 0.075, 0.145, 0.010), (0.038, 0.034, 0.008), 0x5A4636, 8, 4)
        s.boule((0.0, 0.035, 0.022), (0.016, 0.030, 0.008), 0xDCA888, 7, 4)
        s.boite((0.0, -0.046, 0.020), (0.045, 0.006, 0.004), 0xA85A4A, biseau=0.0)


def tapis_(s):
    tapis(s, 0, 0, 1.90, 1.25, 0x9A3A40, 0xE0BC74)
    for k in range(9):
        a, b = -0.60 + 0.15 * k, 0.0
        s.boite((a, 0.0150, b), (0.070, 0.002, 0.070), (0xE0BC74, 0x2E4A6E)[k % 2], math.pi / 4, TISSU, 0.0)
    s.poly([(0.10 * math.cos(a) * (1 + 0.2 * math.sin(3 * a)), 0.10 * math.sin(a)) for a in np.linspace(0, math.tau, 17)[:-1]], (0.55, 0.0158, 0.36), (0, 0, 1), (1, 0, 0), 0x6E2A34, TISSU, carte=False)


def tapis_roule(s):
    """Le même, comme on le trouve et comme on le porte : roulé, ficelé, un coin qui dépasse."""
    r, base = 0.105, rot((0, 0, 1), -math.pi / 2)
    s.tour((-0.625, r, 0), [(0.0, 0.0), (r, 0.0), (r, 0.05)], 0xE0BC74, 20, TISSU, base=base)
    s.tour((-0.575, r, 0), [(r, 0.0), (r, 0.05)], 0x2E4A6E, 20, TISSU, base=base)
    s.tour((-0.525, r, 0), [(r, 0.0), (r, 1.05)], 0x9A3A40, 20, TISSU, base=base)
    s.tour((0.525, r, 0), [(r, 0.0), (r, 0.05)], 0x2E4A6E, 20, TISSU, base=base)
    s.tour((0.575, r, 0), [(r, 0.0), (r, 0.05), (0.0, 0.05)], 0xE0BC74, 20, TISSU, base=base)
    for c in (-1, 1):
        s.tube([(0.627 * c, r + (0.012 + 0.0125 * t) * math.cos(t * math.tau), (0.012 + 0.0125 * t) * math.sin(t * math.tau)) for t in np.linspace(0, 6.6, 80)], 0.0032, 0x5E2430, 4, TISSU)
        s.tour((0.30 * c - 0.010, r, 0), [(r, 0.0), (r + 0.009, 0.004), (r + 0.009, 0.016), (r, 0.020)], 0xEADBB4, 20, TISSU, base=base)
        s.tube([(0.30 * c, 2 * r + 0.008, 0.0), (0.30 * c + 0.045, 2 * r + 0.030, 0.03), (0.30 * c + 0.012, 2 * r + 0.010, 0.005), (0.30 * c - 0.040, 2 * r + 0.032, -0.02), (0.30 * c, 2 * r + 0.008, 0.0)], 0.005, 0xEADBB4, 5, TISSU)
    s.boite((0, 0.010, r + 0.02), (1.25, 0.013, 0.16), 0x8A3239, style=TISSU, biseau=0.0)
    for k in range(16):
        s.tube([(-0.60 + 0.08 * k, 0.012, r + 0.10), (-0.60 + 0.08 * k + 0.012 * (k % 3 - 1), 0.006, r + 0.135)], 0.0035, 0xEFE4C6, 4, TISSU)


def nain(s):
    for c in (-1, 1):
        s.coussin((0.058 * c, 0.030, 0.030), (0.085, 0.060, 0.135), 0x4A3428, 0.0, UNI, 2.6, 10, 6)
        s.tube([(0.055 * c, 0.05, 0.0), (0.052 * c, 0.15, 0.0)], 0.040, 0x5A6E8C, 9)
    s.tour((0, 0.12, 0), [(0.108, 0.0), (0.122, 0.05), (0.115, 0.12), (0.075, 0.18), (0.050, 0.20)], 0x3E7A5A, 16)
    s.tour((0, 0.185, 0), [(0.123, 0.0), (0.126, 0.008), (0.126, 0.024), (0.122, 0.032)], 0x4A3428, 16)
    s.boite((0, 0.200, 0.123), (0.040, 0.032, 0.010), LAITON, style=OR)
    s.boule((0, 0.375, 0.0), (0.075, 0.075, 0.072), 0xF0BE9A, 12, 8)
    s.nappe(lambda a, b: np.array([0.088 * math.sin((a - 0.5) * 2.6) * (1 - b) ** 0.55, 0.375 - 0.195 * b, 0.030 + 0.062 * math.cos((a - 0.5) * 2.6) * (1 - 0.15 * b) + 0.040 * b]), 14, 7, 0xFBFAF4, UNI, carte=False, envers=True)
    s.boule((0, 0.380, 0.082), (0.022, 0.020, 0.020), 0xE8907A, 9, 6)
    for c in (-1, 1):
        s.boule((0.028 * c, 0.402, 0.064), (0.009, 0.012, 0.007), 0x2A2430, 7, 5)
        s.boule((0.050 * c, 0.375, 0.056), (0.018, 0.012, 0.012), 0xF0A08A, 7, 4)
        s.coussin((0.030 * c, 0.352, 0.078), (0.058, 0.024, 0.028), 0xFBFAF4, 0.0, UNI, 2.2, 9, 5)
    s.tour((0, 0.418, -0.004), [(0.086, 0.0), (0.080, 0.030), (0.052, 0.12), (0.022, 0.21), (0.0, 0.245)], 0xD0342E, 16, base=rot((1, 0, 0), -0.10))
    s.tube([(0.105, 0.27, 0.01), (0.160, 0.21, 0.04), (0.138, 0.20, 0.115)], [0.036, 0.034, 0.028], 0x3E7A5A, 8)
    s.tube([(-0.105, 0.27, 0.01), (-0.155, 0.31, 0.05), (-0.150, 0.39, 0.075)], [0.036, 0.034, 0.028], 0x3E7A5A, 8)
    s.boule((0.136, 0.200, 0.140), 0.025, 0xF0BE9A, 8, 5)
    s.boule((-0.150, 0.410, 0.080), 0.024, 0xF0BE9A, 8, 5)       # il salue. Personne ne lui a jamais répondu.
    s.tube([(0.112, 0.012, 0.160), (0.168, 0.44, 0.128)], 0.008, 0x9A6A3E, 6, BOIS)
    s.boite((0.174, 0.475, 0.125), (0.075, 0.085, 0.010), ACIER, base=rot((0, 0, 1), -0.13), style=METAL)


def yucca(s):
    s.tour((0, 0, 0), [(0.0, 0.0), (0.115, 0.0), (0.150, 0.24), (0.165, 0.25), (0.165, 0.285), (0.148, 0.285), (0.142, 0.255), (0.0, 0.255)], 0xB8683F, 18, POTERIE)
    s.tour((0, 0.252, 0), [(0.142, 0.0), (0.0, 0.010)], 0x4A3428, 14)
    tetes = [((0.0, 0.0), (0.02, 0.98), 0.030), ((0.05, 0.03), (0.17, 0.66), 0.022), ((-0.06, -0.02), (-0.15, 0.50), 0.020)]
    for k, ((x0, z0), (x1, y1), r) in enumerate(tetes):
        s.tube([(x0, 0.25, z0), ((x0 + x1) / 2 + 0.01, (0.25 + y1) / 2, z0), (x1, y1, z0)], [r * 1.15, r, r * 0.9], 0x9A7E5A, 8, BOIS)
        nb = (20, 14, 12)[k]
        for i in range(nb):
            a = i * 2.399 + k
            e = 0.25 + 0.75 * i / nb
            triste = 1 if i % 4 else -1
            d = (math.cos(a) * e, 0.85 - 0.95 * e, math.sin(a) * e)
            feuille(s, (x1, y1 - 0.02, z0), d, (0.44, 0.34, 0.30)[k] * (0.75 + 0.4 * alea(i + k * 9)), 0.040, (0x74A84A, 0x86B858, 0x629A48, 0xD0B858)[i % 4 if triste > 0 else 3], 0.42)


def flamant(s):
    rose = 0xF28AA0
    for c in (-1, 1):
        s.tube([(0.035 * c, 0.0, 0.0), (0.035 * c, 0.26, 0.010 * c), (0.030 * c, 0.50, 0.0)], 0.0075, ACIER, 6, METAL)
    s.tour((0, 0, 0), [(0.0, 0.0), (0.13, 0.0), (0.12, 0.014), (0.0, 0.020)], 0x7A8A5A, 14)
    s.boule((0, 0.58, -0.02), (0.110, 0.115, 0.190), rose, 16, 9, base=rot((1, 0, 0), 0.22))
    for c in (-1, 1):
        s.boule((0.085 * c, 0.60, -0.05), (0.035, 0.080, 0.150), fonce(rose, 0.10), 10, 6, base=rot((1, 0, 0), 0.30))
    s.boule((0, 0.555, -0.215), (0.045, 0.040, 0.075), fonce(rose, 0.14), 9, 5)
    s.tube([(0, 0.62, 0.13), (0, 0.72, 0.21), (0, 0.84, 0.17), (0, 0.93, 0.10), (0, 1.00, 0.12), (0, 1.01, 0.18)], [0.048, 0.036, 0.029, 0.027, 0.028, 0.030], rose, 9)
    s.boule((0, 1.005, 0.195), (0.036, 0.038, 0.048), rose, 10, 7)
    s.tube([(0, 0.997, 0.235), (0, 0.975, 0.285), (0, 0.930, 0.300)], [0.021, 0.018, 0.006], 0xF6E8D8, 8)
    s.tube([(0, 0.958, 0.294), (0, 0.925, 0.299)], [0.0155, 0.004], 0x2A2430, 8)
    for c in (-1, 1):
        s.boule((0.032 * c, 1.018, 0.205), (0.006, 0.009, 0.009), 0x2A2430, 6, 4)


def facettes(s):
    """La boule : son crochet est en y = 0, elle pend au plafond."""
    s.tour((0, -0.020, 0), [(0.0, -0.002), (0.045, 0.0), (0.040, 0.020), (0.0, 0.021)], CHROME, 12, METAL)
    s.tube([(0, -0.02, 0), (0, -0.36, 0)], 0.004, CHROME, 4, METAL)
    r, o = 0.205, np.array([0.0, -0.56, 0.0])
    s.boule(o, r * 0.985, 0x6A7484, 14, 9)
    for j in range(11):
        b0, b1 = -math.pi / 2 + math.pi * (j + 0.06) / 11, -math.pi / 2 + math.pi * (j + 0.94) / 11
        nb = max(4, int(20 * math.cos((b0 + b1) / 2)))
        for i in range(nb):
            a0, a1 = math.tau * (i + 0.05) / nb, math.tau * (i + 0.95) / nb
            q = lambda a, b: np.array([math.cos(b) * math.cos(a), math.sin(b), math.cos(b) * math.sin(a)]) * r
            p = [o + q(a0, b0), o + q(a1, b0), o + q(a1, b1), o + q(a0, b1)]
            n = q((a0 + a1) / 2, (b0 + b1) / 2) / r
            k = alea(i * 3.1 + j * 7.7)
            teinte = (0xDDE6F2, 0xF6FAFF, 0xB4C2D6, 0xF2D8E8, 0xD8F0F2)[int(k * 5)]
            s.lot(p, np.tile(n, (4, 1)), [[2, 1, 0], [3, 2, 0]], teinte, [(0, 0), (1, 0), (1, 1), (0, 1)], METAL)


def aquarium(s):
    l, p, h = 0.62, 0.30, 0.36
    s.boite((0, 0.012, 0), (l + 0.02, 0.024, p + 0.02), 0x2A2A32, biseau=0.004)
    s.boite((0, h, 0), (l + 0.02, 0.020, p + 0.02), 0x2A2A32, biseau=0.004, sans="yY")
    for a in (-1, 1):
        for b in (-1, 1):
            s.boite((a * l / 2, h / 2, b * p / 2), (0.012, h, 0.012), 0x2A2A32, biseau=0.0)
    s.rect((-l / 2, 0.02, -p / 2 + 0.004), (l, 0, 0), (0, h - 0.05, 0), 0x7CC4D0, UNI, carte=False, coupe=0.12)
    s.rect((l / 2, 0.02, -p / 2), (-l, 0, 0), (0, h - 0.05, 0), 0x5AA6B8, UNI, carte=False, coupe=0.12)
    for c in (-1, 1):
        s.rect((c * (l / 2 - 0.003), 0.02, c * -p / 2), (0, 0, c * p), (0, h - 0.05, 0), 0x6AB6C6, UNI, carte=False, coupe=0.12)
        s.rect((c * (l / 2 - 0.005), 0.02, c * p / 2), (0, 0, -c * p), (0, h - 0.05, 0), 0x8CD0DA, UNI, carte=False, coupe=0.12)
    s.nappe(lambda a, b: np.array([l * (a - 0.5) * 0.98, 0.045 + 0.018 * math.sin(a * 9 + b * 5), p * (0.5 - b) * 0.98]), 12, 4, 0xE0C48A, UNI, carte=False)
    for c in (-1, 1):
        s.nappe(lambda a, b, c=c: np.array([c * l * (a - 0.5) * 0.98, 0.022 + b * (0.023 + 0.018 * math.sin((0.5 + c * (a - 0.5)) * 9 + (0.0 if c > 0 else 5.0))), c * p * 0.489]), 12, 1, 0xCDB078, UNI, carte=False)
    for x, k in ((-0.22, 7), (0.24, 5)):
        for i in range(k):
            z0 = -0.05 + 0.02 * (i % 3)
            s.tube([(x + 0.018 * (i - k / 2), 0.05, z0), (x + 0.022 * (i - k / 2) + 0.015 * math.sin(i), 0.16, z0), (x + 0.03 * (i - k / 2) - 0.012 * math.sin(i), 0.24 + 0.04 * alea(i), z0)], [0.006, 0.008, 0.002], (0x4E9A5A, 0x7ABA5E)[i % 2], 4)
    with s.ici((0.02, 0.05, 0.01), 0.3):          # le scaphandrier. Il cherche les poissons depuis 1974.
        for c in (-1, 1):
            s.tube([(0.018 * c, 0.0, 0.0), (0.016 * c, 0.055, 0.0)], 0.014, 0xC9B07A, 7)
            s.boite((0.020 * c, 0.006, 0.008), (0.026, 0.014, 0.044), 0x4A4A52, biseau=0.003)
            s.tube([(0.034 * c, 0.105, 0.0), (0.056 * c, 0.080, 0.012), (0.058 * c, 0.055, 0.026)], 0.010, 0xC9B07A, 6)
        s.boule((0, 0.085, 0), (0.036, 0.042, 0.026), 0xC9B07A, 10, 6)
        s.boule((0, 0.150, 0), 0.034, LAITON, 12, 8, OR)
        s.boule((0, 0.150, 0.024), (0.018, 0.018, 0.014), 0x26343A, 9, 5)
        for k in range(5):
            s.boule((0.03 + 0.01 * (k % 2), 0.19 + 0.022 * k, 0.0), 0.0045 + 0.0012 * k, 0xF2FBFF, 6, 4)


def cone(s):
    s.boite((0, 0.014, 0), (0.34, 0.028, 0.34), 0x3A3A42, biseau=0.006)
    s.tour((0, 0.028, 0), [(0.125, 0.0), (0.108, 0.10)], 0xF26A28, 20)
    s.tour((0, 0.128, 0), [(0.109, 0.0), (0.088, 0.115)], 0xF8F6F0, 20)
    s.tour((0, 0.243, 0), [(0.087, 0.0), (0.066, 0.115)], 0xF26A28, 20)
    s.tour((0, 0.358, 0), [(0.067, 0.0), (0.050, 0.09)], 0xF8F6F0, 20)
    s.tour((0, 0.448, 0), [(0.049, 0.0), (0.034, 0.080), (0.026, 0.086), (0.022, 0.060)], 0xF26A28, 20)


def sens_interdit(s):
    r = 0.33
    s.tour((0, 0, 0.0), [(0.0, 0.0), (r, 0.0), (r, 0.012), (r - 0.012, 0.018), (0.0, 0.018)], 0xF6F4EE, 34, base=rot((1, 0, 0), math.pi / 2))
    s.poly([((r - 0.026) * math.cos(a), (r - 0.026) * math.sin(a)) for a in np.linspace(0, math.tau, 37)[:-1]], (0, 0, 0.0195), (1, 0, 0), (0, 1, 0), 0xD0282C, UNI, carte=False)
    s.boite((0, 0, 0.0215), (0.44, 0.105, 0.004), 0xF8F6F0, biseau=0.0)
    s.boule((-0.13, 0.155, 0.022), (0.034, 0.030, 0.004), 0xF2C94C, 9, 4)              # deux autocollants, un avis contraire
    s.boite((0.14, -0.17, 0.022), (0.085, 0.045, 0.003), 0x4E8AC8, base=rot((0, 0, 1), 0.3), biseau=0.0)
    s.boite((0, -r - 0.05, 0.006), (0.050, 0.22, 0.010), ACIER, style=METAL, biseau=0.0)


# --- Se servir -------------------------------------------------------------------------------------------------------------------

def television(s):
    bois, y0 = 0x8A5636, 0.36
    for a in (-1, 1):
        for b in (-1, 1):
            s.tube([(a * 0.22, y0 + 0.02, b * 0.13), (a * 0.28, 0.0, b * 0.18)], [0.017, 0.010], 0x5A3826, 7, BOIS)
    s.boite((0, y0 + 0.23, 0), (0.68, 0.46, 0.38), bois, style=BOIS, biseau=0.022)
    s.boite((0, y0 + 0.24, -0.24), (0.44, 0.32, 0.14), 0x3A3036, biseau=0.03)
    s.boite((-0.075, y0 + 0.235, 0.192), (0.47, 0.385, 0.014), 0x2A2630, biseau=0.012)
    s.nappe(lambda a, b: np.array([-0.075 + 0.215 * (2 * a - 1) * (1 - 0.04 * (2 * b - 1) ** 2), y0 + 0.235 + 0.170 * (2 * b - 1) * (1 - 0.05 * (2 * a - 1) ** 2), 0.202 + 0.022 * (1 - (2 * a - 1) ** 2) * (1 - (2 * b - 1) ** 2)]), 10, 8, 0x9CC8D8, LUMIERE, carte=False)
    for k, y in enumerate((0.36, 0.27)):
        s.tour((0.245, y0 + y, 0.188), [(0.030, 0.0), (0.030, 0.020), (0.0, 0.024)], (0xE8DCC0, 0xD9A84A)[k], 12, UNI, base=rot((1, 0, 0), math.pi / 2))
        s.boite((0.245, y0 + y, 0.214), (0.008, 0.044, 0.008), 0x2A2630, base=rot((0, 0, 1), 0.7 - k), biseau=0.0)
    for k in range(5):
        s.boite((0.245, y0 + 0.075 + 0.026 * k, 0.192), (0.10, 0.009, 0.006), 0x3A2A20, biseau=0.0)
    s.tour((0, y0 + 0.46, -0.03), [(0.0, 0.0), (0.050, 0.0), (0.040, 0.025), (0.0, 0.030)], 0x2A2630, 12)
    for c, h in ((-1, 0.34), (1, 0.26)):
        s.tube([(0.01 * c, y0 + 0.48, -0.03), (0.21 * c, y0 + 0.48 + h, -0.05)], 0.0045, CHROME, 5, METAL)
        s.boule((0.21 * c, y0 + 0.48 + h, -0.05), 0.010, CHROME, 6, 4, METAL)
    s.tube([(0.21, y0 + 0.74, -0.05), (0.25, y0 + 0.77, -0.05), (0.27, y0 + 0.73, -0.05), (0.23, y0 + 0.71, -0.05)], 0.003, CHROME, 4, METAL, True)       # un cintre : la troisième chaîne


def transistor(s):
    rouge = 0xC8443A
    s.boite((0, 0.105, 0), (0.30, 0.19, 0.085), rouge, biseau=0.020)
    s.boite((0.055, 0.105, 0.043), (0.165, 0.150, 0.006), 0xF2E9D6, biseau=0.004)
    for a in range(7):
        for b in range(6):
            s.boite((-0.012 + 0.022 * a, 0.048 + 0.022 * b, 0.0475), (0.009, 0.009, 0.003), 0x4A3430, biseau=0.0)
    s.tour((-0.090, 0.130, 0.042), [(0.038, 0.0), (0.036, 0.014), (0.0, 0.017)], 0xF2E9D6, 16, base=rot((1, 0, 0), math.pi / 2))
    s.boite((-0.090, 0.145, 0.060), (0.005, 0.028, 0.004), 0x2A2430, biseau=0.0)
    s.tour((-0.090, 0.055, 0.042), [(0.018, 0.0), (0.017, 0.012), (0.0, 0.014)], LAITON, 12, OR, base=rot((1, 0, 0), math.pi / 2))
    s.tube([(-0.125, 0.195, 0), (-0.120, 0.245, 0), (0.120, 0.245, 0), (0.125, 0.195, 0)], 0.008, 0x3A2A28, 6, VELOURS)
    s.tube([(0.125, 0.19, -0.03), (0.24, 0.44, -0.05)], 0.0038, CHROME, 5, METAL)
    s.boule((0.24, 0.44, -0.05), 0.007, CHROME, 6, 4, METAL)


def tourne_disque(s):
    bleu = 0x3E6A8C
    s.boite((0, 0.055, 0), (0.42, 0.11, 0.34), bleu, biseau=0.012)
    s.boite((0, 0.112, 0), (0.39, 0.006, 0.31), 0xF2E9D6, biseau=0.0)
    s.tour((-0.035, 0.114, 0.0), [(0.0, 0.0), (0.140, 0.0), (0.142, 0.010), (0.0, 0.012)], 0x24242A, 26)
    for r in (0.125, 0.105, 0.085):
        s.tube([(-0.035 + r * math.cos(a), 0.1265, r * math.sin(a)) for a in np.linspace(0, math.tau, 25)[:-1]], 0.0012, 0x5A5A66, 3, UNI, True)
    s.tour((-0.035, 0.1262, 0.0), [(0.046, 0.0), (0.0, 0.0015)], 0xE8743A, 18)
    s.boule((-0.035, 0.131, 0.0), 0.006, CHROME, 7, 4, METAL)
    s.tube([(0.160, 0.115, -0.10), (0.160, 0.150, -0.10), (0.150, 0.152, -0.02), (0.070, 0.140, 0.055)], 0.006, CHROME, 6, METAL)
    s.boite((0.062, 0.135, 0.062), (0.022, 0.012, 0.034), 0x2A2430, -0.8, biseau=0.002)
    for k in range(2):
        s.tour((0.160 - 0.045 * k, 0.114, 0.125), [(0.014, 0.0), (0.013, 0.014), (0.0, 0.016)], LAITON, 10, OR)
    with s.ici((0, 0.112, -0.170), base=rot((1, 0, 0), -0.22)):
        s.boite((0, 0.165, -0.020), (0.42, 0.33, 0.045), bleu, biseau=0.012)
        s.boite((0, 0.165, 0.004), (0.36, 0.27, 0.004), 0xD9C8A8, style=TISSU, biseau=0.0)


def poele(s):
    fonte = 0x3A3C46
    for a in (0.8, 2.35, 3.95, 5.5):
        s.tube([(0.17 * math.cos(a), 0.13, 0.17 * math.sin(a)), (0.21 * math.cos(a), 0.05, 0.21 * math.sin(a)), (0.235 * math.cos(a), 0.0, 0.235 * math.sin(a))], [0.022, 0.018, 0.022], fonte, 7, METAL)
    s.tour((0, 0.11, 0), [(0.0, 0.0), (0.205, 0.0), (0.225, 0.02), (0.225, 0.05), (0.200, 0.07), (0.205, 0.38), (0.195, 0.66), (0.225, 0.68), (0.225, 0.71), (0.195, 0.725), (0.060, 0.770), (0.060, 0.80), (0.0, 0.82)], fonte, 22, METAL)
    s.boule((0, 0.945, 0), 0.026, LAITON, 9, 6, OR)
    s.boite((0, 0.44, 0.195), (0.22, 0.24, 0.030), fonce(fonte, 0.15), style=METAL)
    s.boite((0, 0.45, 0.213), (0.15, 0.15, 0.004), 0xFF8A30, style=LUMIERE, biseau=0.0)
    for k in range(3):
        s.boite((-0.04 + 0.04 * k, 0.45, 0.217), (0.008, 0.155, 0.006), fonte, biseau=0.0)
    s.boite((0, 0.45, 0.217), (0.155, 0.008, 0.006), fonte, biseau=0.0)
    s.boule((0.085, 0.36, 0.222), 0.014, LAITON, 7, 5, OR)
    s.boite((0, 0.235, 0.205), (0.17, 0.09, 0.022), fonce(fonte, 0.1), style=METAL)
    s.boite((0, 0.175, 0.24), (0.28, 0.014, 0.12), fonte, style=METAL)
    s.tube([(0, 0.80, -0.115), (0, 1.60, -0.115), (0, 1.72, -0.16), (0, 1.74, -0.27)], 0.052, 0x4A4C56, 12, METAL)
    for y in (0.98, 1.36):
        s.tour((0, y, -0.115), [(0.053, 0.0), (0.058, 0.004), (0.058, 0.020), (0.053, 0.024)], 0x5A5C66, 12, METAL)
    s.tour((0, 1.74, -0.275), [(0.053, 0.0), (0.085, 0.004), (0.085, 0.012), (0.053, 0.016)], 0x5A5C66, 14, METAL, base=rot((1, 0, 0), math.pi / 2))


def rechaud(s):
    s.tour((0, 0, 0), [(0.0, 0.0), (0.085, 0.0), (0.090, 0.010), (0.090, 0.075), (0.070, 0.095), (0.022, 0.105), (0.018, 0.125)], 0x3E7AA8, 18, METAL)
    s.tour((0, 0.125, 0), [(0.0, 0.0), (0.040, 0.004), (0.044, 0.018), (0.0, 0.020)], ACIER, 14, METAL)
    for k in range(10):
        a = math.tau * k / 10
        s.boule((0.038 * math.cos(a), 0.153, 0.038 * math.sin(a)), (0.006, 0.012, 0.006), 0x6AB8FF, 5, 4, LUMIERE)
    for k in range(4):
        a = math.tau * k / 4 + 0.4
        s.tube([(0.030 * math.cos(a), 0.130, 0.030 * math.sin(a)), (0.085 * math.cos(a), 0.172, 0.085 * math.sin(a))], 0.0045, ACIER, 4, METAL)
    s.tour((0, 0.174, 0), [(0.0, 0.0), (0.095, 0.0), (0.105, 0.012), (0.108, 0.095), (0.112, 0.100), (0.100, 0.098), (0.097, 0.070), (0.0, 0.068)], 0xD8503E, 20, METAL)
    s.tour((0, 0.240, 0), [(0.098, 0.0), (0.0, 0.004)], 0xE8A850, 16)
    for k in range(5):
        s.boule((0.055 * math.cos(k * 2.3), 0.245, 0.055 * math.sin(k * 2.3)), (0.013, 0.007, 0.013), (0xF2C070, 0xE07A3A, 0x7AA04A)[k % 3], 7, 4)
    s.tube([(0.108, 0.262, 0), (0.19, 0.275, 0), (0.255, 0.285, 0)], [0.008, 0.010, 0.012], 0x2A2630, 7)
    s.tube([(0.06, 0.112, 0.055), (0.10, 0.116, 0.085)], 0.007, 0x2A2630, 6)


def baignoire(s):
    def cuve(r, h0, h1):
        def f(a, b):
            c, d = math.cos(a * math.tau), math.sin(a * math.tau)
            releve = 0.10 * max(0.0, -c) ** 2 * b           # le dossier, du côté de la tête
            return np.array([(0.80 - 0.10 * (1 - b) ** 2) * r * math.copysign(abs(c) ** 0.75, c), h0 + (h1 - h0) * b + releve, (0.37 - 0.08 * (1 - b) ** 2) * r * math.copysign(abs(d) ** 0.75, d)])
        return f
    s.nappe(cuve(1.0, 0.14, 0.60), 30, 6, 0xE8EEF0, POTERIE, carte=False, envers=True)
    s.nappe(cuve(0.94, 0.20, 0.60), 30, 5, 0xFBFBF8, POTERIE, carte=False)
    s.poly([(0.80 * 0.86 * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)), 0.29 * 0.98 * math.copysign(abs(math.sin(a)) ** 0.75, math.sin(a))) for a in np.linspace(0, math.tau, 27)[:-1]][::-1], (0, 0.205, 0), (1, 0, 0), (0, 0, 1), 0xF2F2EE, POTERIE, carte=False)
    bord = cuve(1.0, 0.14, 0.60)
    s.tube([bord(t, 1.0) * [1.0, 1.0, 1.0] + [0, 0.024, 0] for t in np.linspace(0, 1, 37)[:-1]], 0.026, 0xF6F6F2, 8, POTERIE, True)
    for a in (-1, 1):
        for b in (-1, 1):
            s.tube([(a * 0.50, 0.18, b * 0.20), (a * 0.56, 0.07, b * 0.25), (a * 0.60, 0.012, b * 0.28)], [0.036, 0.023, 0.032], LAITON, 7, OR)
            s.boule((a * 0.61, 0.016, b * 0.285), (0.034, 0.018, 0.030), LAITON, 8, 5, OR)
    s.tube([(0.76, 0.44, 0), (0.86, 0.46, 0), (0.86, 0.80, 0), (0.80, 0.86, 0), (0.68, 0.86, 0), (0.65, 0.80, 0)], 0.015, LAITON, 8, OR)
    for c in (-1, 1):
        s.tube([(0.86, 0.70, 0), (0.86, 0.72, 0.075 * c)], 0.010, LAITON, 6, OR)
        s.boule((0.86, 0.722, 0.085 * c), 0.018, 0xF6F6F2, 8, 5, POTERIE)
    s.boule((0.05, 0.255, 0.05), (0.062, 0.045, 0.048), 0xF6C83C, 11, 7)                    # le canard n'a jamais quitté le navire
    s.boule((-0.005, 0.315, 0.05), 0.032, 0xF6C83C, 10, 7)
    s.boule((-0.038, 0.312, 0.05), (0.018, 0.007, 0.014), 0xE8743A, 7, 4)
    for c in (-1, 1):
        s.boule((-0.022, 0.325, 0.05 + 0.020 * c), 0.0045, 0x1E1A24, 5, 4)


def velo_appart(s):
    bleu, noir = 0x4A8AC0, 0x2A2A32
    for z in (-0.40, 0.40):
        s.tube([(-0.24, 0.03, z), (0.24, 0.03, z)], 0.022, noir, 8)
    s.tube([(0, 0.05, -0.40), (0, 0.12, -0.10), (0, 0.24, 0.02), (0, 0.18, 0.30), (0, 0.05, 0.40)], 0.026, bleu, 8, METAL)
    s.tube([(0, 0.22, 0.0), (0, 0.80, -0.20)], 0.022, bleu, 8, METAL)
    s.tube([(0, 0.78, -0.195), (0, 0.86, -0.22)], 0.014, CHROME, 7, METAL)
    s.coussin((0, 0.89, -0.21), (0.19, 0.075, 0.27), noir, 0.0, VELOURS, 2.6, 12, 6)
    s.tube([(0, 0.20, 0.26), (0, 1.02, 0.34)], 0.022, bleu, 8, METAL)
    s.tube([(-0.23, 1.04, 0.16), (-0.23, 1.06, 0.30), (0, 1.02, 0.36), (0.23, 1.06, 0.30), (0.23, 1.04, 0.16)], 0.014, CHROME, 7, METAL)
    for c in (-1, 1):
        s.tube([(0.23 * c, 1.04, 0.15), (0.23 * c, 1.055, 0.26)], 0.020, noir, 7)
    s.tour((-0.020, 0.36, 0.27), [(0.0, 0.0), (0.25, 0.0), (0.262, 0.010), (0.262, 0.030), (0.25, 0.040), (0.0, 0.040)], 0x9AA4B4, 26, METAL, base=rot((0, 0, 1), -math.pi / 2))
    for c in (-1, 1):
        for k in range(6):
            a = math.tau * k / 6
            s.boite((0.024 * c, 0.36 + 0.12 * math.sin(a), 0.27 + 0.12 * math.cos(a)), (0.004, 0.030, 0.17), 0x5A6474, base=rot((1, 0, 0), -a), biseau=0.0)
        s.tube([(0.035 * c, 0.24, 0.02), (0.075 * c, 0.24 - 0.13 * c, 0.02 + 0.06 * c)], 0.011, CHROME, 6, METAL)
        s.boite((0.125 * c, 0.24 - 0.13 * c, 0.02 + 0.06 * c), (0.095, 0.022, 0.075), noir, biseau=0.005)
    s.boite((0, 1.10, 0.37), (0.15, 0.10, 0.035), 0x3A3A44, base=rot((1, 0, 0), -0.5), biseau=0.008)
    s.boite((0, 1.108, 0.350), (0.11, 0.055, 0.004), 0x9AD08A, base=rot((1, 0, 0), -0.5), biseau=0.0, style=LUMIERE)
    s.coussin((0.16, 1.03, 0.33), (0.05, 0.30, 0.10), 0xF2ECDC, 0.0, TISSU, 3.0, 9, 6)            # la serviette de quelqu'un qui voulait vraiment s'y mettre


def piano(s):
    bois, l = 0x5A3228, 1.36
    s.boite((0, 0.62, -0.10), (l, 1.12, 0.34), bois, style=BOIS, biseau=0.015)
    s.boite((0, 1.20, -0.09), (l + 0.06, 0.035, 0.40), clair(bois, 0.10), style=BOIS)
    s.boite((0, 0.045, -0.02), (l + 0.02, 0.09, 0.50), fonce(bois, 0.25), style=BOIS)
    s.boite((0, 0.655, 0.155), (l, 0.075, 0.26), bois, style=BOIS)
    for c in (-1, 1):
        s.boite((c * (l / 2 - 0.035), 0.735, 0.165), (0.07, 0.11, 0.25), bois, style=BOIS)
        s.tour((c * (l / 2 - 0.05), 0.09, 0.235), [(0.030, 0.0), (0.040, 0.04), (0.024, 0.12), (0.030, 0.34), (0.044, 0.46), (0.044, 0.53)], bois, 10, BOIS)
        s.tube([(c * 0.44, 0.98, 0.07), (c * 0.44, 0.97, 0.15), (c * 0.44, 1.03, 0.17)], 0.008, LAITON, 6, OR)
        s.tour((c * 0.44, 1.03, 0.17), [(0.0, 0.0), (0.026, 0.004), (0.026, 0.010), (0.011, 0.012), (0.011, 0.060 + 0.03 * c), (0.0, 0.064 + 0.03 * c)], 0xF6EEDC, 9)
    s.cadre((-0.32, 0.80, 0.072), (0.64, 0, 0), (0, 0.32, 0), 0.030, clair(bois, 0.16), 0.014, BOIS)
    nb = 30
    pas = (l - 0.16) / nb
    x0 = -l / 2 + 0.08
    for k in range(nb):                          # le contre-ut est parti vivre sa vie
        if k == 21:
            continue
        s.boite((x0 + pas * (k + 0.5), 0.706, 0.205), (pas * 0.90, 0.022, 0.150), 0xFBF8EE if k != 9 else 0xE8DCB0, biseau=0.002, sans="yz")
        if k % 7 not in (2, 6) and k + 1 != 21 and k != 21:
            s.boite((x0 + pas * (k + 1), 0.722, 0.175), (pas * 0.52, 0.024, 0.092), 0x24202A, biseau=0.002, sans="yz")
    s.rect((x0, 0.695, 0.28), (l - 0.16, 0, 0), (0, 0, -0.16), 0x2A1C1A, carte=False)
    for c in (-1, 1):
        s.boite((0.055 * c, 0.055, 0.245), (0.035, 0.012, 0.090), LAITON, style=OR)
    s.boite((0.02, 0.96, 0.095), (0.30, 0.22, 0.004), 0xFBF6E6, base=rot((1, 0, 0), -0.10), biseau=0.0)
    for k in range(4):
        s.boite((0.02, 0.89 + 0.045 * k, 0.092 - 0.0045 * k + 0.004), (0.25, 0.003, 0.002), 0x3A3440, base=rot((1, 0, 0), -0.10), biseau=0.0)


def caddie(s):
    """Le chariot : il roule vers -z, la poignée est en +z, du côté du roi."""
    fil = 0xD8DEE8
    haut = [(-0.27, 0.92, 0.42), (0.27, 0.92, 0.42), (0.21, 0.84, -0.44), (-0.21, 0.84, -0.44)]
    bas = [(-0.22, 0.46, 0.34), (0.22, 0.46, 0.34), (0.17, 0.46, -0.36), (-0.17, 0.46, -0.36)]
    H, B = np.array(haut), np.array(bas)
    s.tube([*haut, haut[0]], 0.012, fil, 6, METAL)
    s.tube([*bas, bas[0]], 0.009, fil, 6, METAL)
    for a, b, nb in ((0, 1, 8), (1, 2, 12), (2, 3, 7), (3, 0, 12)):
        for k in range(nb):
            t = (k + 0.5) / nb
            s.tube([H[a] + (H[b] - H[a]) * t, B[a] + (B[b] - B[a]) * t], 0.0040, fil, 4, METAL)
        for u in (0.35, 0.70):
            s.tube([H[a] + (B[a] - H[a]) * u, H[b] + (B[b] - H[b]) * u], 0.0045, fil, 4, METAL)
    for k in range(9):
        t = (k + 0.5) / 9
        s.tube([B[0] + (B[3] - B[0]) * t, B[1] + (B[2] - B[1]) * t], 0.0040, fil, 4, METAL)
    for c in (-1, 1):
        s.tube([(0.20 * c, 0.46, 0.32), (0.22 * c, 0.20, 0.40), (0.20 * c, 0.16, -0.36), (0.17 * c, 0.44, -0.34)], 0.013, fil, 7, METAL)
        s.tube([(0.22 * c, 0.20, 0.40), (0.24 * c, 0.60, 0.44), (0.25 * c, 1.00, 0.52)], 0.013, fil, 7, METAL)
        for z in (0.38, -0.34):
            x = 0.21 * c
            s.tube([(x, 0.18, z), (x, 0.10, z + 0.02)], 0.010, fil, 6, METAL)
            s.tour((x + 0.013, 0.052, z + 0.03), [(0.0, 0.0), (0.050, 0.0), (0.052, 0.006), (0.052, 0.020), (0.050, 0.026), (0.0, 0.026)], 0x2A2A32, 14, base=rot((0, 0, 1), math.pi / 2))
    s.tube([(-0.26, 1.00, 0.52), (0.26, 1.00, 0.52)], 0.017, 0xD8443A, 8)
    s.boite((0, 0.80, -0.448), (0.26, 0.09, 0.006), 0xF2C94C, base=rot((1, 0, 0), 0.20), biseau=0.0)


def planche_a_roulettes(s):
    s.nappe(lambda a, b: np.array([0.095 * (2 * b - 1), 0.105 + 0.06 * max(0.0, abs(2 * a - 1) - 0.72) ** 1.2 * 3.0, 0.39 * (2 * a - 1)]), 18, 4, 0xC8683C, BOIS, carte=False)


# nom : (fonction, hauteur, rayon) ; la hauteur et le rayon ne servent qu'à placer les lumières du studio.
OBJETS = {
    "matelas": (matelas, 0.4, 1.0), "lit_cage": (lit_cage, 0.8, 1.0), "transat": (transat, 0.9, 0.7),
    "crapaud": (crapaud, 1.0, 0.5), "canape": (canape, 0.9, 0.9), "chaise_ecole": (chaise_ecole, 0.8, 0.4), "siege_auto": (siege_auto, 1.1, 0.5), "pouf": (pouf, 0.4, 0.5), "trone": (trone, 0.9, 0.4),
    "palette": (palette, 0.4, 0.7), "touret": (touret, 0.7, 0.5), "formica": (formica, 0.8, 0.6), "caisse": (caisse, 0.4, 0.3), "commode": (commode, 0.9, 0.5), "casier": (casier, 1.7, 0.4), "malle": (malle, 0.5, 0.5), "echelle": (echelle, 1.5, 0.6),
    "lampadaire": (lampadaire, 1.6, 0.3), "champignon": (champignon, 0.4, 0.2), "chandelier": (chandelier, 0.4, 0.2), "feu_chantier": (feu_chantier, 0.5, 0.2), "guirlande": (guirlande, 0.3, 0.9),
    "miroir": (miroir, 0.6, 0.4), "portrait": (portrait, 0.4, 0.3), "tapis": (tapis_, 0.1, 1.0), "tapis_roule": (tapis_roule, 0.3, 0.7), "nain": (nain, 0.6, 0.2), "yucca": (yucca, 1.4, 0.5), "flamant": (flamant, 1.0, 0.2), "facettes": (facettes, 0.0, 0.3), "aquarium": (aquarium, 0.4, 0.3), "cone": (cone, 0.5, 0.2), "sens_interdit": (sens_interdit, 0.4, 0.4),
    "television": (television, 1.0, 0.4), "transistor": (transistor, 0.3, 0.2), "tourne_disque": (tourne_disque, 0.4, 0.3), "poele": (poele, 1.7, 0.3), "rechaud": (rechaud, 0.3, 0.2), "baignoire": (baignoire, 0.8, 0.8), "velo_appart": (velo_appart, 1.1, 0.5), "piano": (piano, 1.2, 0.7),
    "caddie": (caddie, 1.0, 0.5),
}


def fabrique(nom):
    fonction, h, r = OBJETS[nom]

    def f(s):
        s.seuil, s.coins = 0.05, True            # les grandes faces ont leur image de lumière, le reste est aux sommets
        fonction(s)
        studio(s, h, r)
    return f


SALLES = {"t_" + nom: (fabrique(nom), 34.0, dict(cible=0.60, cible_lampes=0.52, ao=0.62, ao_portee=0.35, teinte=0.25)) for nom in OBJETS}
