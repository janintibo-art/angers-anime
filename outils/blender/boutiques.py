"""Les boutiques : 9 m sur 7, la porte au milieu du mur x = 0, une vitrine de chaque côté (voir salles.py).
Les places des marchands et des quêtes ne bougent pas : comptoirs, rayons et passages sont ceux du jeu."""
import math

from meubles import *  # noqa: F401,F403
from meubles import _unit

BOUTIQUE = [(0, 0), (9, 0), (9, 7), (0, 7)]
H = 3.3


def boutique(s, mur, sol, plafond=0xF6EFE0, style_mur=UNI, style_sol=PARQUET, bois=0x5E3B2A, soubassement=None, h_soub=0.95, style_soub=BOIS, poutres=None, soleil=1.0, plinthe_=None, tourne=False):
    """La coquille commune : murs, sol, plafond, porte et vitrines, le soleil du matin qui entre par la rue."""
    baies = [(3, 7 - 5.75, 0.62, 2.72, 1.95, 0), (3, 7 - 1.25, 0.62, 2.72, 1.95, 0)]
    coque(s, BOUTIQUE, H, mur, sol, plafond, style_mur, style_sol, baies=baies + [(3, 3.5, 0.0, 2.75, 1.9, 0)], tourne=tourne)
    with sur_mur(s, BOUTIQUE, 3):
        for k, (_, m, bas, haut, l, _c) in enumerate(baies):
            fenetre(s, m, bas, haut, l, creux=0.30, bois=clair(bois, 0.05), pierre=0xE8DEC8, petits=(3, 2), appui=False, ciel=150.0 * soleil, decale=0.35 + 1.1 * k)
            s.boite((m, bas - 0.02, 0.10), (l + 0.10, 0.05, 0.46), bois, style=BOIS)        # la tablette de la vitrine
    porte_boutique(s, 3.5, bois=bois, ciel=70.0 * soleil)
    s.soleil((0.82, -0.58, 0.30), 3.2 * soleil, angle=0.02)
    s.fiche["milieu"] = 3.5
    pl = plinthe_ or fonce(mur if not isinstance(mur, (list, tuple)) else mur[0], 0.35)
    if soubassement is not None:
        for i in range(3):
            with sur_mur(s, BOUTIQUE, i):
                l = 9.0 if i != 1 else 7.0
                if style_soub == FAIENCE:
                    s.rect((0, 0, 0.012), (l, 0, 0), (0, h_soub, 0), soubassement, FAIENCE)
                    s.moulure([(0, h_soub, 0), (l, h_soub, 0)], [(0.012, -0.05), (0.020, -0.045), (0.024, 0.0), (0.0, 0.012)], fonce(soubassement, 0.35), UNI, -1.0)
                else:
                    lambris(s, 0, l, h_soub, soubassement)
    plinthe(s, BOUTIQUE, 0.15, pl, (3, 2.45, 4.55))
    corniche(s, BOUTIQUE, H, 0.16, clair(plafond, 0.2))
    if poutres is not None:
        for k in range(5):
            s.boite((1.1 + 1.7 * k, H - 0.10, 3.5), (0.17, 0.20, 7.0), poutres, style=BOIS, sans="YzZ")
    s.fiche["soleil"] = [0.62, -0.72, 0.30]
    return s


def miche(s, x, y, z, k=1.0, coul=0xB97A3C, long=1.0):
    s.boule((x, y + 0.055 * k, z), (0.115 * k * long, 0.062 * k, 0.095 * k), coul, 9, 6, PAIN)
    for a in range(3):
        s.boite((x + (a - 1) * 0.055 * k * long, y + 0.112 * k, z), (0.013 * k, 0.010, 0.105 * k), 0xF0D8A4, 0.5, PAIN, biseau=0.0, sans="y")


def baguette_(s, p, d, long=0.62, coul=0xC58A44):
    p, d = np.asarray(p, float), _unit(d)
    t = np.linspace(0, 1, 7)
    s.tube([p + d * long * a for a in t], [0.010, 0.026, 0.031, 0.032, 0.031, 0.026, 0.010], coul, 7, PAIN)
    cote = _unit(np.cross(d, [0, 1, 0.01]))
    dessus = np.cross(cote, d)
    for a in range(5):
        q = p + d * long * (0.16 + 0.17 * a) + dessus * 0.029
        s.tube([q - cote * 0.012 - d * 0.03, q + cote * 0.012 + d * 0.03], 0.0055, 0xF3DDAA, 3, bouts=False)


def croissant(s, x, y, z, angle=0.0, k=1.0):
    with s.ici((x, y, z), angle):
        t = np.linspace(-1.25, 1.25, 9)
        r = [0.007, 0.019, 0.022, 0.032, 0.033, 0.032, 0.022, 0.019, 0.007]
        s.tube([(0.062 * k * math.cos(a) - 0.05 * k, 0.026 * k, 0.062 * k * math.sin(a)) for a in t], [q * k for q in r], 0xD08E3E, 7, PAIN)


def tarte(s, x, y, z, coul, r=0.13):
    s.tour((x, y, z), [(0.0, 0.0), (r * 0.86, 0.0), (r, 0.034), (r * 0.93, 0.036), (r * 0.90, 0.024), (0.0, 0.026)], lambda h: 0xD29A50 if h < 0.020 or h > 0.030 else coul, 16, PAIN)
    for k in range(9):
        a = 2.4 * k
        s.boule((x + r * 0.27 * math.sqrt(k) * math.cos(a), y + 0.030, z + r * 0.27 * math.sqrt(k) * math.sin(a)), (0.026, 0.014, 0.026), clair(coul, 0.12), 6, 4)


def vitrine_comptoir(s, x, z0, z1, y=1.045, prof=0.46, haut=0.34):
    """La cage de verre d'un comptoir : montants de laiton, tablette ; le verre lui-même est posé par le jeu."""
    for z in (z0, z1):
        for xx in (x - prof / 2, x + prof / 2):
            s.tube([(xx, y, z), (xx, y + haut, z)], 0.008, LAITON, 5, OR)
    for xx in (x - prof / 2, x + prof / 2):
        s.tube([(xx, y + haut, z0), (xx, y + haut, z1)], 0.008, LAITON, 5, OR)
    for z in (z0, z1):
        s.tube([(x - prof / 2, y + haut, z), (x + prof / 2, y + haut, z)], 0.008, LAITON, 5, OR)
    s.fiche.setdefault("verres", []).append([round(v, 3) for v in (x, y + haut / 2, (z0 + z1) / 2, prof, haut, z1 - z0)])


def boulangerie(s):
    boutique(s, 0xF4E3BC, 0xAC775C, 0xFBF3E2, UNI, TOMETTES, 0x7B4A2E, 0xF3F1E8, 1.15, FAIENCE, 0xB98A58)
    # Le comptoir de marbre, sa cage de verre et ses gourmandises.
    comptoir(s, 6.2, 3.5, 4.6, 0x8A5A36, 0xF1ECE4)
    vitrine_comptoir(s, 6.14, 1.35, 4.65)
    fruits = (0xC8323A, 0xF2B33C, 0x7B2F4E, 0xE86A3A)
    for k in range(3):
        for a in range(2):
            tarte(s, 6.05 + 0.20 * a, 1.05, 1.58 + 0.28 * k, fruits[(k + 2 * a) % 4], 0.115)
    s.boite((6.14, 1.056, 2.95), (0.40, 0.012, 0.80), 0xD9DDE0, style=METAL)
    for a in range(3):
        for b in range(6):
            croissant(s, 6.02 + 0.125 * a, 1.062, 2.62 + 0.13 * b, 0.3 * (alea(a * 7 + b) - 0.5) + math.pi, 0.95)
    for a in range(3):
        for b in range(8):                               # éclairs et religieuses
            c = (0x5A3426, 0xE9C48A, 0xC75B6C)[a]
            s.coussin((6.02 + 0.125 * a, 1.072, 3.58 + 0.125 * b), (0.105, 0.045, 0.040), 0xD9A35A, 0.15, PAIN, 2.4, 8, 5)
            s.coussin((6.02 + 0.125 * a, 1.090, 3.58 + 0.125 * b), (0.090, 0.018, 0.030), c, 0.15, UNI, 2.4, 8, 4)
    caisse(s, 6.22, 1.045, 5.35)
    # La balance de laiton.
    s.tour((6.2, 1.045, 5.0), [(0.07, 0.0), (0.075, 0.015), (0.02, 0.04), (0.014, 0.20), (0.0, 0.21)], LAITON, 10, OR)
    s.tube([(6.2, 1.25, 4.84), (6.2, 1.27, 5.0), (6.2, 1.25, 5.16)], 0.007, LAITON, 5, OR)
    for z in (4.84, 5.16):
        s.tour((6.2, 1.10, z), [(0.0, 0.0), (0.05, 0.004), (0.065, 0.02)], LAITON, 10, OR)
        s.tube([(6.2, 1.25, z), (6.2, 1.12, z)], 0.0025, LAITON, 3, OR)
    # Le grand rayon du fond : les pains, rang par rang.
    ici, ys, l = rayonnage(s, 8.74, 3.5, 6.0, False, -1, 2.35, 0.42, 4, 0xA8733F)
    with ici():
        for n, y in enumerate(ys[:-1]):
            nb = (11, 13, 15, 16)[n]
            for k in range(nb):
                a = alea(k * 3.3 + n * 17)
                x = -l / 2 + 0.16 + (l - 0.32) * k / (nb - 1)
                c = (0xB97A3C, 0xA9652E, 0xCB9450, 0x8E5328)[int(a * 4)]
                if n == 0 or a < 0.45:
                    miche(s, x, y, 0.04, (1.35, 1.2, 1.1, 1.0)[n], c, 1.0 + 0.35 * a)
                elif a < 0.75:
                    for e in range(3):
                        s.coussin((x, y + 0.035 + 0.05 * (e == 2), 0.04 + 0.055 * (e - 0.5) * (e < 2)), (0.24, 0.07, 0.085), c, 0.0, PAIN, 2.3, 8, 5)
                else:
                    s.coussin((x, y + 0.065, 0.04), (0.17, 0.13, 0.26), c, 0.0, PAIN, 3.2, 8, 6)       # pain de mie
    # Les baguettes debout dans leur huche.
    s.boite((8.2, 0.42, 0.80), (0.56, 0.84, 0.86), 0x9A6A3E, style=BOIS, sans="yY")
    s.rect((7.94, 0.70, 0.39), (0, 0, 0.82), (0.52, 0, 0), 0x3E2A1C, BOIS)
    s.moulure([(7.92, 0.84, 0.37), (7.92, 0.84, 1.23), (8.48, 0.84, 1.23), (8.48, 0.84, 0.37)], [(0.0, -0.04), (-0.02, -0.02), (-0.02, 0.02), (0.05, 0.02), (0.05, -0.1)], 0xB07A48, BOIS, 1.0, ferme=True)
    s.solide((8.2, 0.5, 0.8), (0.6, 1.0, 0.9))
    for k in range(15):
        a = alea(k * 5.1)
        baguette_(s, (8.02 + 0.09 * (k % 5), 0.70, 0.55 + 0.20 * (k // 5) + 0.05 * a), (0.10 * (a - 0.3), 1.0, 0.16 * (alea(k + 0.4) - 0.5)), 0.66 + 0.06 * a)
    # Confitures et biscuits, contre le mur sud.
    ici, ys, l = rayonnage(s, 3.5, 6.74, 3.6, True, -1, 1.62, 0.40, 3, 0xA8733F)
    with ici():
        for n, y in enumerate(ys[:-1]):
            k = 0
            x = -l / 2 + 0.08
            while x < l / 2 - 0.08:
                a = alea(k * 2.9 + n * 31)
                k += 1
                if n == 0:
                    s.boite((x + 0.10, y + 0.11, 0.02), (0.20, 0.22, 0.20), (0xC9503E, 0x3F6E8C, 0xE4B24A, 0x7A9A5A)[int(a * 4)], biseau=0.015)
                    s.boite((x + 0.10, y + 0.12, 0.122), (0.13, 0.09, 0.004), IVOIRE, biseau=0.0, sans="z")
                    x += 0.235
                else:
                    for p in range(2):
                        bocal(s, x + 0.055, y, 0.09 - 0.12 * p, (0xA8283A, 0xE59A2E, 0x5C2348, 0xC9572C, 0x8F3D2A)[int(alea(k + p * 0.1 + n) * 5)], 1.12, (0xC8483E, 0xF0E4C8, 0x5A8A6A)[int(a * 3)])
                    x += 0.125
        with s.ici((0, 1.66, 0)):                          # paniers et moulin sur le dessus
            for x in (-1.35, 1.2):
                s.tour((x, 0.0, 0), [(0.0, 0.0), (0.13, 0.0), (0.18, 0.13), (0.19, 0.14), (0.175, 0.145), (0.13, 0.03), (0.0, 0.03)], 0xB58850, 14, BOIS)
                s.tube([(x - 0.18, 0.13, 0), (x - 0.12, 0.30, 0), (x, 0.36, 0), (x + 0.12, 0.30, 0), (x + 0.18, 0.13, 0)], 0.010, 0xA5773F, 5, BOIS)
                for e in range(4):
                    s.boule((x + 0.07 * math.cos(1.6 * e), 0.13, 0.07 * math.sin(1.6 * e)), (0.07, 0.05, 0.07), 0xC98F48, 7, 5, PAIN)
            s.boite((0.0, 0.08, 0), (0.18, 0.16, 0.18), 0x7A4A2C, style=BOIS)
            s.tour((0.0, 0.16, 0), [(0.075, 0.0), (0.085, 0.05), (0.03, 0.09), (0.0, 0.10)], LAITON, 12, OR)
            s.tube([(0.0, 0.25, 0), (0.0, 0.29, 0), (0.13, 0.30, 0), (0.13, 0.34, 0)], 0.007, FER, 5, METAL)
    # Les ardoises des prix derrière le comptoir, l'horloge, et les suspensions.
    with sur_mur(s, BOUTIQUE, 1):
        for k in range(2):
            with s.ici((2.0 + 1.62 * k, 2.52, 0)):
                tableau_noir(s, 1.36, 0.52, [(0.10, 0.40 - 0.085 * i, 0.55 + 0.2 * alea(i + k * 5), 0.028, 0xF2EEDC) for i in range(4)] + [(1.02, 0.40 - 0.085 * i, 0.18, 0.028, 0xF2C66A) for i in range(4)])
    with sur_mur(s, BOUTIQUE, 0):
        with s.ici((5.2, 2.35, 0)):
            horloge(s, 0.22)
        for k, x in enumerate((1.4, 2.7)):                   # affiches de blé
            s.rect((x, 1.55, 0.012), (0.80, 0, 0), (0, 1.05, 0), (0xF3E4B8, 0xCFE0D8)[k], UNI, carte=False)
            s.cadre((x - 0.04, 1.51, 0.0), (0.88, 0, 0), (0, 1.13, 0), 0.045, 0x8A5A36, 0.03, BOIS)
            for e in range(5):
                a = -0.5 + 0.25 * e
                p0 = np.array([x + 0.40, 1.62, 0.018])
                p1 = p0 + np.array([math.sin(a) * 0.62, math.cos(a) * 0.72, 0.0])
                s.tube([p0, p1], 0.006, 0xC9963E, 3, bouts=False)
                for j in range(6):
                    q = p0 + (p1 - p0) * (0.62 + 0.07 * j)
                    for c in (-1, 1):
                        s.boule(q + np.array([c * 0.022 * math.cos(a), -c * 0.022 * math.sin(a), 0.004]), (0.014, 0.024, 0.006), 0xE0AE48, 5, 4)
    for x in (2.8, 6.2):
        suspension(s, x, 2.38, 3.5, H, 0x9C3B34, 0.25, 30.0)
    # Une petite table de dégustation près de l'entrée.
    gueridon(s, 1.75, 1.05, 0.36, 0.78)
    s.tour((1.75, 0.785, 1.05), [(0.0, 0.0), (0.16, 0.0), (0.21, 0.05), (0.205, 0.055), (0.15, 0.012), (0.0, 0.012)], 0xC99A5C, 14, BOIS)
    for k in range(6):
        croissant(s, 1.75 + 0.085 * math.cos(k), 0.80 + 0.035 * (k > 3), 1.05 + 0.085 * math.sin(k), k * 1.1, 0.95)


def librairie(s):
    vert = 0x4C6B5C
    boutique(s, vert, 0x9A6B42, 0xF3EAD6, PAPIER, CHEVRON, 0x4A3226, 0x5E4030, 0.95, BOIS)
    # Trois murs de livres, sous leur corniche.
    for (x, z, l, long_x, vers, g) in ((5.2, 0.27, 7.0, True, 1, 1), (5.2, 6.73, 7.0, True, -1, 2), (8.73, 3.5, 5.4, False, -1, 3)):
        ici, ys, large = rayonnage(s, x, z, l, long_x, vers, 2.72, 0.42, 6, 0x7A4E30)
        with ici():
            nb = max(1, int(round(l / 1.15)))
            pas = (l - 0.045) / nb
            for n, y in enumerate(ys[:-1]):
                for m in range(nb):
                    x0 = -l / 2 + 0.05 + pas * m
                    if (n * 5 + m * 3 + g) % 13 == 0:        # une niche : un buste, un globe, un vase
                        s.tour((x0 + pas / 2, y, 0.04), [(0.0, 0.0), (0.07, 0.0), (0.05, 0.03), (0.03, 0.06), (0.085, 0.15), (0.07, 0.21), (0.03, 0.26), (0.045, 0.30), (0.0, 0.30)], (0xE9E2D2, 0x3E6E86, 0xB8683F)[(n + m) % 3], 12, POTERIE)
                        rang_livres(s, x0, x0 + pas * 0.30, y, ys[1] - ys[0] - 0.05, graine=g * 91 + n * 7 + m)
                        continue
                    rang_livres(s, x0, x0 + pas - 0.05, y, ys[1] - ys[0] - 0.05, graine=g * 91 + n * 7 + m)
    # L'échelle sur son rail.
    s.tube([(1.9, 2.42, 0.52), (8.4, 2.42, 0.52)], 0.012, LAITON, 6, OR)
    for c in (-0.21, 0.21):
        s.tube([(3.4 + c, 0.03, 1.02), (3.4 + c, 2.46, 0.52)], 0.024, 0x8A5A36, 6, BOIS)
    for k in range(7):
        t = (k + 0.6) / 7.2
        s.tube([(3.19, 0.03 + 2.43 * t, 1.02 - 0.50 * t), (3.61, 0.03 + 2.43 * t, 1.02 - 0.50 * t)], 0.017, 0x9A6A3E, 6, BOIS)
    s.solide((3.4, 1.0, 0.85), (0.5, 2.0, 0.40))
    # La grande table, ses piles et son globe.
    table_bois(s, (5.6, 0, 3.5), (2.2, 0.78, 1.3), 0x7A4E30)
    s.solide((5.6, 0.4, 3.5), (2.2, 0.8, 1.3))
    teintes = (0x9A3B34, 0x35567C, 0x3F7458, 0xC79A44, 0x6A4676, 0xE6DCC2)
    for k in range(9):
        x, z = 4.78 + (k % 5) * 0.41, 3.10 + (k // 5) * 0.75 + 0.06 * alea(k)
        y = 0.78
        for e in range(1 + int(4 * alea(k + 3.1))):
            y = livre(s, x, y, z, 0.35 * (alea(k * 3 + e) - 0.5), teintes[int(alea(k * 1.9 + e * 2.3) * 6)], (0.17, 0.026 + 0.018 * alea(k + e), 0.24))
    with s.ici((5.62, 0.78, 3.88), 0.25):                   # un livre ouvert
        for c in (-1, 1):
            s.nappe(lambda a, b, c=c: np.array([c * (0.005 + 0.16 * a), 0.012 + 0.022 * math.sin(a * 2.6), 0.115 - 0.23 * b]), 5, 1, 0xF6EEDC, UNI, carte=False, envers=c < 0)
            for i in range(6):
                s.rect((c * 0.085 - 0.055, 0.0375, 0.085 - 0.028 * i), (0.11, 0, 0), (0, 0, -0.006), 0x8A7F74, UNI, carte=False, coupe=9)
    s.tour((6.45, 0.78, 3.85), [(0.0, 0.0), (0.085, 0.0), (0.08, 0.02), (0.02, 0.04), (0.018, 0.09)], NOYER, 12, BOIS)
    s.boule((6.45, 1.02, 3.85), 0.135, lambda a, b: 0x5C93AE if alea(int(a * 9) * 3.1 + int(b * 6) * 1.7) > 0.42 else 0xC9B27A, 16, 10, UNI)
    s.tube([(6.45 + 0.155 * math.cos(a), 1.02 + 0.155 * math.sin(a), 3.85) for a in np.linspace(-1.9, 1.5, 12)], 0.008, LAITON, 5, OR)
    # Le comptoir du libraire, son registre, sa lampe verte.
    comptoir(s, 2.2, 5.6, 1.8, 0x5E3C28, 0x8A5A36, BOIS, BOIS, devant=1)
    with s.ici((2.12, 1.045, 5.55), math.pi):
        s.boite((0, 0.02, 0), (0.30, 0.04, 0.42), 0x7E2B33, biseau=0.006)
        s.boite((0, 0.042, 0), (0.27, 0.010, 0.39), 0xF6EEDC, biseau=0.0)
    s.tour((2.25, 1.045, 6.2), [(0.0, 0.0), (0.075, 0.0), (0.07, 0.02), (0.012, 0.035), (0.010, 0.26), (0.0, 0.26)], LAITON, 10, OR)
    s.tour((2.25, 1.285, 6.2), [(0.12, 0.0), (0.11, 0.045), (0.06, 0.085), (0.0, 0.09)], 0x2E7A5A, 14, UNI)
    s.lampe((2.25, 1.27, 6.2), 9.0, 0xFFD9A0, 0.06, perso=0.35, portee=4.0)
    s.solide((2.25, 1.2, 6.2), (0.2, 0.3, 0.2))
    # Le coin lecture : fauteuil, guéridon, lampadaire, tapis.
    tapis(s, 7.35, 1.75, 2.1, 1.7, 0x8C3036)
    fauteuil(s, 7.62, 1.35, -0.55, 0x8E3238, k=0.95)
    gueridon(s, 6.72, 1.25, 0.24, 0.56, 0x7A4E30, style=BOIS)
    livre(s, 6.72, 0.56, 1.25, 0.4, 0x35567C)
    s.tour((8.28, 0, 0.95), [(0.0, 0.0), (0.14, 0.0), (0.13, 0.02), (0.02, 0.05), (0.012, 0.10), (0.012, 1.42), (0.0, 1.42)], LAITON, 10, OR)
    s.tour((8.28, 1.38, 0.95), [(0.21, 0.0), (0.12, 0.27)], 0xF3E2B8, 16, LUMIERE)
    s.lots[-1]["vitre"] = True
    s.lampe((8.28, 1.50, 0.95), 16.0, 0xFFD49A, 0.10, perso=0.45, portee=5.0)
    for x in (2.8, 6.2):
        suspension(s, x, 2.42, 3.5, H, 0x35564A, 0.24, 26.0, "boule")
    with sur_mur(s, BOUTIQUE, 0):
        with s.ici((0.95, 2.10, 0)):
            horloge(s, 0.18)


def cafe(s):
    boutique(s, 0xE2C49C, 0xE4D9C6, 0xEFE3CC, UNI, CABOCHON, 0x3C2A24, 0x5A3426, 1.10, BOIS)
    bois = 0x5E3626
    comptoir(s, 7.2, 3.5, 5.0, bois, 0xD9DDE0, BOIS, METAL, panneaux=True)
    s.tube([(6.72, 0.20, 1.05), (6.72, 0.20, 5.95)], 0.020, LAITON, 7, OR)           # la barre où poser le pied
    for z in (1.2, 2.7, 4.3, 5.8):
        s.tube([(6.72, 0.20, z), (6.84, 0.17, z)], 0.012, LAITON, 5, OR)
    # Le fond : miroir, étagères de verre et bouteilles, sous un fronton.
    ici, ys, l = rayonnage(s, 8.74, 3.5, 5.6, False, -1, 2.62, 0.40, 4, bois, fond=0xE4ECEE, montants=3, style=BOIS, style_fond=GLACE)
    with ici():
        for n, y in enumerate(ys[:-1]):
            k = 0
            x = -l / 2 + 0.10
            while x < l / 2 - 0.08:
                a = alea(k * 2.3 + n * 41)
                k += 1
                if n == 0:
                    s.tour((x + 0.06, y, 0.04), [(0.0, 0.0), (0.055, 0.0), (0.075, 0.05), (0.07, 0.12), (0.05, 0.13), (0.05, 0.17), (0.0, 0.17)], (0xE8E2D4, 0x9C3B34, 0x3E6E86)[int(a * 3)], 10, POTERIE)
                    x += 0.21
                elif n == 3 and a < 0.6:                                         # tasses empilées
                    for e in range(3):
                        s.tour((x + 0.05, y + 0.055 * e, 0.04), [(0.0, 0.0), (0.022, 0.0), (0.040, 0.03), (0.044, 0.055), (0.038, 0.055), (0.0, 0.02)], IVOIRE, 10, UNI)
                    x += 0.13
                else:
                    c = (0x3C5A40, 0x7A3A1E, 0xC9A24A, 0x5C1F2C, 0x2F4E6A, 0xB8D2C4)[int(a * 6)]
                    bouteille(s, x + 0.045, y, 0.05, c, 1.18 if n != 2 else 1.08, (0xF0E6CC, 0xE4C060, 0xD8E4DC)[int(alea(k * 7.7) * 3)], 9, ("vin", "ronde", "haute")[int(alea(k * 3.1) * 3)])
                    x += 0.115 + 0.03 * a
    # La machine à café, nickel et laiton.
    with s.ici((7.24, 1.045, 2.0), -math.pi / 2):
        s.boite((0, 0.20, 0), (0.78, 0.20, 0.42), 0xD6DBE0, style=METAL, biseau=0.03)
        s.boite((0, 0.035, 0.02), (0.80, 0.07, 0.46), 0x8E959E, style=METAL, biseau=0.015)
        for x in (-0.36, 0.36):
            s.boite((x, 0.10, -0.12), (0.05, 0.10, 0.12), 0x8E959E, style=METAL)
        s.boite((0, 0.10, -0.15), (0.70, 0.12, 0.05), 0x9C3B34)
        s.boite((0, 0.325, 0), (0.70, 0.05, 0.36), LAITON, style=OR, biseau=0.015)
        for x in (-0.18, 0.18):
            s.tour((x, 0.055, 0.16), [(0.030, 0.0), (0.034, 0.045), (0.0, 0.045)], 0x4A4E58, 9, METAL)
            s.tube([(x, 0.085, 0.18), (x, 0.075, 0.32)], [0.012, 0.017], 0x2A2024, 6)
        for e in range(8):
            s.tour((-0.27 + 0.18 * (e % 4), 0.35, -0.08 + 0.16 * (e // 4)), [(0.0, 0.0), (0.022, 0.0), (0.040, 0.03), (0.044, 0.055), (0.038, 0.055), (0.0, 0.02)], IVOIRE, 9, UNI)
        s.boule((0, 0.44, 0), 0.055, LAITON, 10, 6, OR)
    s.solide((7.24, 1.28, 2.0), (0.46, 0.46, 0.80))
    # Sur le zinc : tireuse, verres, tasses, une part de gâteau sous cloche.
    s.tour((7.15, 1.045, 3.4), [(0.0, 0.0), (0.07, 0.0), (0.06, 0.02), (0.03, 0.05), (0.03, 0.30), (0.05, 0.33), (0.0, 0.36)], LAITON, 12, OR)
    for z in (3.28, 3.40, 3.52):
        s.tube([(7.15, 1.32, z), (7.02, 1.33, z), (6.99, 1.28, z)], 0.011, LAITON, 5, OR)
        s.tube([(7.12, 1.35, z), (7.12, 1.47, z)], [0.010, 0.016], (0x9C3B34, 0x2F4E6A, 0x2E6A4A)[int((z - 3.28) / 0.119)], 6)
    for k in range(5):
        s.tour((7.05 + 0.10 * (k % 2), 1.045, 4.1 + 0.12 * k), [(0.0, 0.0), (0.028, 0.0), (0.034, 0.11), (0.031, 0.11), (0.0, 0.01)], 0xCFE0E4, 9, UNI)
    s.tour((7.2, 1.045, 5.1), [(0.0, 0.0), (0.05, 0.0), (0.015, 0.02), (0.015, 0.09), (0.15, 0.10), (0.15, 0.112), (0.0, 0.112)], IVOIRE, 16, UNI)
    s.tour((7.2, 1.157, 5.1), [(0.0, 0.0), (0.11, 0.0), (0.11, 0.07), (0.0, 0.07)], lambda h: 0x5A3426 if h > 0.05 or 0.02 < h < 0.03 else 0xE9C48A, 16, UNI, a=5.2)
    caisse(s, 7.25, 1.045, 5.62)
    for k in range(4):
        tabouret(s, 6.38, 1.8 + k * 1.1, 0.78, 0x8C2B30)
    # Les quatre tables de bistrot.
    for i, (x, z) in enumerate(((2.4, 1.3), (4.6, 1.3), (2.4, 5.7), (4.6, 5.7))):
        gueridon(s, x, z, 0.40, 0.74)
        chaise_bistrot(s, x + 0.72, z + 0.02, 0.10 * (i - 1.5))
        chaise_bistrot(s, x - 0.72, z - 0.02, math.pi + 0.12 * (i - 1.5))
        s.tour((x + 0.12, 0.74, z + 0.08), [(0.0, 0.0), (0.062, 0.006), (0.064, 0.010), (0.0, 0.008)], IVOIRE, 12, UNI)
        s.tour((x + 0.12, 0.748, z + 0.08), [(0.0, 0.0), (0.022, 0.0), (0.040, 0.03), (0.044, 0.055), (0.038, 0.055), (0.036, 0.045), (0.0, 0.045)], lambda h: 0x4A2A1C if 0.0449 < h < 0.0451 else IVOIRE, 10, UNI)
        s.tour((x - 0.10, 0.74, z - 0.12), [(0.0, 0.0), (0.030, 0.0), (0.036, 0.05), (0.018, 0.075), (0.022, 0.095)], (0x9C3B34, 0x3E6E86, 0xE2B14A, 0x4F8A4C)[i], 9, POTERIE)
        bouquet(s, x - 0.10, 0.83, z - 0.12, "marguerite", (0xF2C84B, 0xFBF4E4, 0xE8788A, 0xF29A4B)[i], 0.42, i)
    # L'ardoise du jour, les affiches, les globes.
    with sur_mur(s, BOUTIQUE, 0):
        with s.ici((2.5, 1.45, 0)):
            tableau_noir(s, 2.0, 1.05, [(0.55, 0.88, 0.90, 0.06, 0xF4E9C8)] + [(0.16, 0.70 - 0.13 * k, 0.75 + 0.35 * alea(k * 3.3), 0.032, 0xF2EEDC) for k in range(5)] + [(1.58, 0.70 - 0.13 * k, 0.22, 0.032, 0xF2C66A) for k in range(5)])
        for k, (x, c1, c2) in enumerate(((5.35, 0xC8483E, 0xF4E4B4), (0.95, 0x35567C, 0xF2C66A))):
            s.rect((x, 1.45, 0.012), (0.70, 0, 0), (0, 1.02, 0), c1, UNI, carte=False)
            s.cadre((x - 0.04, 1.41, 0.0), (0.78, 0, 0), (0, 1.10, 0), 0.04, EBENE, 0.03, BOIS)
            s.tour((x + 0.35, 1.95, 0.014), [(0.24, 0.0), (0.0, 0.001)], c2, 20, UNI, base=rot((1, 0, 0), math.pi / 2))
            s.tour((x + 0.35, 1.72, 0.016), [(0.0, 0.0), (0.04, 0.0), (0.10, 0.10), (0.11, 0.20), (0.0, 0.20)], clair(c1, 0.75), 12, UNI, base=np.diag([1.0, 1.0, 0.05]))
    with sur_mur(s, BOUTIQUE, 2):
        s.rect((3.1, 1.40, 0.035), (2.6, 0, 0), (0, 0.92, 0), 0xF4F8FA, GLACE)
        s.cadre((3.08, 1.38, 0.0), (2.64, 0, 0), (0, 0.96, 0), 0.07, LAITON, 0.05, OR)
    for k, (x, z) in enumerate(((2.4, 1.6), (4.6, 1.6), (2.4, 5.4), (4.6, 5.4), (7.0, 2.4), (7.0, 4.6))):
        suspension(s, x, 2.52, z, H, LAITON, 0.13, 13.0, "globe", perso=0.35 if k % 2 == 0 else 0.0)


def fleuriste(s):
    boutique(s, 0xDDE8D6, 0x86A894, 0xF7F5EC, UNI, CIMENT, 0x4F7058, 0xF1F0E6, 1.0, FAIENCE)
    planche = 0xC3A07A
    genres = ("boule", "tulipe", "marguerite", "lavande", "fougere", "orchidee", "succulente")
    fleurs = (0xE4566A, 0xF6C445, 0x9A6AC0, 0xFBF6EC, 0xF08A3C, 0xF08FAE, 0x6E86CC)
    pots = (0xB8683F, 0xD9D2C4, 0x4F7A8A, 0xC88A5A, 0x7A8A5A)
    for cote in range(2):
        x0, x1 = (2.0, 8.0) if cote == 0 else (2.0, 6.9)
        for m in range(3):
            z = (0.42 + m * 0.44) if cote == 0 else (6.58 - m * 0.44)
            y = 0.92 - m * 0.30
            s.boite(((x0 + x1) / 2, y - 0.02, z), (x1 - x0, 0.04, 0.44), planche, style=BOIS)
            dv = 0.21 if cote == 0 else -0.21
            for k in range(3):
                s.boite(((x0 + x1) / 2, (y - 0.04) * (0.18 + 0.32 * k), z + dv), (x1 - x0 - 0.04, (y - 0.04) * 0.28, 0.018), clair(planche, 0.12), style=BOIS, biseau=0.0)
            for x in (x0 + 0.03, x1 - 0.03):
                s.boite((x, (y - 0.04) / 2, z), (0.05, y - 0.04, 0.42), fonce(planche, 0.15), style=BOIS, sans="yY")
            nb = int((x1 - x0) / 0.43)
            for k in range(nb):
                g = k * 7 + m * 31 + cote * 101
                a = alea(g)
                pot_fleuri(s, x0 + 0.24 + (x1 - x0 - 0.48) * k / (nb - 1), y, z + 0.03 * (alea(g + 0.2) - 0.5), genres[int(alea(g + 0.7) * 7)], fleurs[int(a * 7)], 1.08 + 0.22 * alea(g + 0.5), pots[int(alea(g * 1.7) * 5)], g)
            s.solide(((x0 + x1) / 2, y / 2, z), (x1 - x0, y, 0.44))
    comptoir(s, 7.6, 3.5, 2.4, 0x6E9078, 0xC9A57C, UNI, BOIS)
    # Sur le comptoir : papier, ficelle, ciseaux, un bouquet à moitié fait.
    s.tube([(7.45, 1.10, 2.45), (7.45, 1.10, 3.05)], 0.050, 0xD9B98A, 12, UNI)
    s.rect((7.32, 1.0465, 3.75), (0.52, 0, 0), (0, 0, -0.62), 0xE8D2AC, UNI, carte=False)
    s.tour((7.80, 1.045, 2.62), [(0.0, 0.0), (0.045, 0.0), (0.045, 0.07), (0.0, 0.07)], 0xEDE2C6, 12, TISSU)
    for k in range(9):
        a = 0.5 * (alea(k) - 0.5)
        p0 = np.array([7.62, 1.065 + 0.006 * k, 3.72])
        d = _unit(np.array([math.sin(a) * 0.9, 0.12 + 0.03 * k, -math.cos(a)]))
        s.tube([p0, p0 + d * 0.42], 0.004, 0x5E9A4F, 3, bouts=False)
        s.boule(p0 + d * 0.44, 0.036, fleurs[k % 6], 8, 5)
        feuille(s, p0 + d * 0.26, d + [0.3 * (alea(k + 5) - 0.5), 0.3, 0], 0.13, 0.05, 0x5E9A4F)
    caisse(s, 7.6, 1.045, 4.36)
    # Les seaux de fleurs coupées au fond.
    for k in range(3):
        x, z = 8.55, 1.75 + k * 1.75
        s.tour((x, 0.0, z), [(0.0, 0.0), (0.17, 0.0), (0.22, 0.44), (0.235, 0.45), (0.21, 0.45), (0.20, 0.40), (0.0, 0.40)], 0x8FA0A8, 14, METAL)
        s.solide((x, 0.35, z), (0.42, 0.7, 0.42))
        for j in range(16):
            a, r = 2.4 * j, 0.05 * math.sqrt(j)
            h = 0.36 + 0.16 * alea(j + k * 9)
            p1 = np.array([x + 1.35 * r * math.cos(a), 0.42 + h, z + 1.35 * r * math.sin(a)])
            s.tube([(x + 0.7 * r * math.cos(a), 0.38, z + 0.7 * r * math.sin(a)), p1], 0.005, 0x4F8A4C, 3, bouts=False)
            c = fleurs[(k * 2 + (j % 3 == 0)) % 7]
            s.boule(p1, (0.048, 0.040, 0.048), c, 8, 5)
            s.boule(p1 + [0, 0.022, 0], 0.024, clair(c, 0.3), 6, 4)
            if j % 2:
                feuille(s, p1 - [0, 0.12, 0], (math.cos(a), 0.5, math.sin(a)), 0.16, 0.06, 0x5E9A4F)
    # Des paniers suspendus, une couronne, des étagères de vases.
    for k, (x, z) in enumerate(((2.3, 2.3), (4.6, 4.9), (4.3, 2.0), (6.4, 5.0))):
        s.tour((x, 2.30, z), [(0.0, 0.0), (0.10, 0.02), (0.17, 0.12), (0.18, 0.13), (0.0, 0.125)], 0x9A7048, 12, TISSU)
        for j in range(3):
            a = math.tau * j / 3
            s.tube([(x + 0.17 * math.cos(a), 2.42, z + 0.17 * math.sin(a)), (x, H - 0.02, z)], 0.004, 0x6E5A44, 3)
        for j in range(18):
            a, e = 2.4 * j, 0.7 - 0.09 * (j % 12)
            feuille(s, (x + 0.12 * math.cos(a), 2.44, z + 0.12 * math.sin(a)), (math.cos(a) * math.cos(e), math.sin(e) - 0.25 * (j % 3), math.sin(a) * math.cos(e)), 0.24 + 0.14 * alea(j), 0.07, (0x4F8A4C, 0x6FA552, 0x5E9A4F)[j % 3], 0.8)
    with sur_mur(s, BOUTIQUE, 1):
        for k in range(2):
            y = 1.55 + 0.52 * k
            s.boite((3.5, y, 0.14), (3.6, 0.035, 0.26), planche, style=BOIS)
            for x in (1.95, 5.05):
                s.extruder([(0, 0), (0.22, 0), (0.05, -0.05), (0, -0.20)], (x - 0.012, y - 0.018, 0), (0, 0, 1), (0, 1, 0), -0.024, FER, METAL, dos=True)
            for j in range(9):
                r = 0.05 + 0.035 * alea(j + k * 11)
                h = 0.16 + 0.16 * alea(j * 3 + k)
                s.tour((1.95 + 0.39 * j, y + 0.018, 0.14), [(0.0, 0.0), (r * 0.6, 0.0), (r * 1.2, h * 0.35), (r * 1.0, h * 0.65), (r * 0.45, h * 0.85), (r * 0.65, h), (r * 0.5, h), (0.0, h * 0.8)], (0xE9E2D2, 0x5E8FA0, 0xC88A5A, 0x8AA88A, 0x9A6AC0)[(j * 3 + k) % 5], 12, POTERIE)
    with sur_mur(s, BOUTIQUE, 0):
        for j in range(34):                                    # la couronne
            a = math.tau * j / 34
            c = np.array([5.0 + 0.36 * math.cos(a), 2.15 + 0.36 * math.sin(a), 0.05])
            feuille(s, c, (-math.sin(a) + 0.5 * math.cos(a) * (1 if j % 2 else -1), math.cos(a) + 0.5 * math.sin(a) * (1 if j % 2 else -1), 0.35), 0.17, 0.07, (0x4F8A4C, 0x3F7A4C, 0x6FA552)[j % 3], 0.3, (0, 0, 1))
            if j % 4 == 0:
                s.boule(c + [0, 0, 0.05], 0.036, fleurs[(j // 4) % 6], 8, 5)
    for x in (2.8, 6.2):
        suspension(s, x, 2.44, 3.5, H, 0x4F7058, 0.25, 26.0)


def epicerie(s):
    boutique(s, 0xEED9AE, 0xB98A5E, 0xF6ECD4, UNI, PARQUET, 0x3F5E4A, None, poutres=0x8A6240)
    vert = 0x4A6B54
    produits = (0xC8483E, 0xE9B53E, 0x3E6E98, 0x5A9A5C, 0xEDE4CE, 0xE0823A, 0x7A4A6E)
    for (x, z, l, long_x, vers, h, niv, g) in ((5.4, 0.26, 6.6, True, 1, 2.35, 5, 1), (8.74, 3.5, 5.6, False, -1, 2.35, 5, 2), (5.6, 5.0, 3.4, True, -1, 1.5, 3, 3)):
        ici, ys, large = rayonnage(s, x, z, l, long_x, vers, h, 0.42, niv, vert, style=UNI, fond=fonce(vert, 0.25))
        if g == 3:                                               # l'îlot se voit aussi de dos
            with ici():
                s.rect((l / 2, 0.02, -0.195), (-l, 0, 0), (0, h, 0), vert, UNI)
        with ici():
            for n, y in enumerate(ys[:-1]):
                x0 = -large / 2 + 0.02
                k = 0
                while x0 < large / 2 - 0.12:
                    a, b = alea(k * 3.7 + n * 19 + g * 57), alea(k * 1.3 + n * 7 + g * 23)
                    c = produits[int(b * 7)]
                    k += 1
                    nb = 2 + int(3 * alea(k + 0.4))
                    if a < 0.30:
                        for e in range(nb):
                            conserve(s, x0 + 0.05 + 0.092 * e, y, 0.08, c, 1.05)
                            conserve(s, x0 + 0.05 + 0.092 * e, y + 0.117, 0.08, c, 1.05) if n < niv - 1 and e % 2 == 0 else None
                        x0 += 0.092 * nb + 0.03
                    elif a < 0.55:
                        for e in range(nb):
                            bocal(s, x0 + 0.055 + 0.104 * e, y, 0.08, c, 1.10, (0xC8483E, 0xE8DCC0, 0x3F5E4A)[int(b * 3)])
                        x0 += 0.104 * nb + 0.03
                    elif a < 0.78:
                        hh = 0.20 + 0.09 * alea(k + 0.8)
                        for e in range(nb):
                            s.boite((x0 + 0.075 + 0.145 * e, y + hh / 2, 0.06), (0.135, hh, 0.12), c, biseau=0.0, sans="yz")
                            s.boite((x0 + 0.075 + 0.145 * e, y + hh * 0.60, 0.122), (0.095, hh * 0.34, 0.004), clair(c, 0.72), biseau=0.0, sans="z")
                            s.boite((x0 + 0.075 + 0.145 * e, y + hh * 0.22, 0.122), (0.06, hh * 0.18, 0.004), produits[(int(b * 7) + 3) % 7], biseau=0.0, sans="z")
                        x0 += 0.145 * nb + 0.03
                    else:
                        for e in range(nb):
                            bouteille(s, x0 + 0.05 + 0.092 * e, y, 0.08, (0x3C5A40, 0xD9A83A, 0x7A3A1E, 0xBBD2CC)[int(b * 4)], 1.0, clair(c, 0.5), 8, ("vin", "haute")[int(b * 2)])
                        x0 += 0.092 * nb + 0.03
    comptoir(s, 2.2, 5.7, 1.8, 0x4A6B54, 0xA87B4E, UNI, BOIS, devant=1)
    caisse(s, 2.15, 1.045, 6.25, math.pi)
    s.tour((2.2, 1.045, 5.25), [(0.0, 0.0), (0.09, 0.0), (0.08, 0.10), (0.05, 0.13), (0.0, 0.13)], 0xC8483E, 12, UNI)   # la balance
    s.tour((2.2, 1.175, 5.25), [(0.0, 0.0), (0.11, 0.004), (0.135, 0.03), (0.128, 0.03), (0.0, 0.01)], LAITON, 14, OR)
    # Cagettes de fruits et légumes, inclinées vers le client.
    fruits = ((0xF08A2C, 0.055), (0xC8302E, 0.050), (0x8DB84A, 0.050), (0xF2C63C, 0.052), (0x7A3A5C, 0.030), (0xE9622E, 0.036), (0xA8C46A, 0.060), (0xB98A4E, 0.045))
    for k in range(4):
        x = 4.4 + k * 0.95
        s.boite((x, 0.30, 6.52), (0.90, 0.60, 0.62), 0x9A7048, style=BOIS, sans="yYZ")
        s.solide((x, 0.40, 6.45), (0.92, 0.8, 0.74))
        b = rot((1, 0, 0), -0.32)
        for m in range(2):
            c, r = fruits[(k * 2 + m) % 8]
            o = np.array([x - 0.225 + 0.45 * m, 0.62, 6.42])
            cagette(s, *o, (0.43, 0.14, 0.56), 0xCDA672, base=b)
            nx, nz = int(0.37 / (2 * r)), int(0.48 / (2 * r))
            for i in range(nx):
                for j in range(nz):
                    q = np.array([-0.185 + r + (0.37 - 2 * r) * i / max(nx - 1, 1), 0.085 + 0.012 * alea(i * 3 + j + k), -0.24 + r + (0.48 - 2 * r) * j / max(nz - 1, 1)])
                    s.boule(o + b @ q, (r, r * 0.94, r), c if alea(i + j * 1.7 + k) > 0.25 else clair(c, 0.14), 7, 4, UNI)
            s.boite(o + b @ np.array([0.0, 0.20, -0.26]), (0.20, 0.12, 0.012), 0x2A3A36, base=b)
            s.boite(o + b @ np.array([0.0, 0.205, -0.268]), (0.12, 0.03, 0.004), 0xF2EEDC, base=b, biseau=0.0)
    # Ail, saucissons, jambons pendus à une barre ; tonneau, sacs de grain.
    s.tube([(3.0, 2.62, 1.9), (7.6, 2.62, 1.9)], 0.016, FER, 6, METAL)
    for k in range(11):
        x = 3.2 + 0.42 * k
        s.tube([(x, 2.62, 1.9), (x, 2.44, 1.9)], 0.004, 0xD9C9A0, 3)
        if k % 3 == 0:
            s.tour((x, 2.02, 1.9), [(0.0, 0.0), (0.05, 0.02), (0.11, 0.14), (0.09, 0.28), (0.035, 0.38), (0.025, 0.43)], lambda y: 0xD8B48A if y < 0.05 else (0x8E4C3C if y < 0.32 else 0xC79A72), 10, UNI)
        elif k % 3 == 1:
            s.tube([(x, 2.45, 1.9), (x + 0.015, 2.28, 1.9), (x, 2.08, 1.9)], [0.018, 0.034, 0.020], 0x6E3630, 8, UNI)
        else:
            for e in range(5):
                s.boule((x + 0.028 * (-1) ** e, 2.44 - 0.055 * e, 1.9 + 0.022 * (e % 3 - 1)), (0.032, 0.030, 0.032), 0xF1E8DA, 7, 5)
    s.tour((1.05, 0.0, 1.75), [(0.0, 0.0), (0.21, 0.0), (0.27, 0.20), (0.285, 0.38), (0.27, 0.56), (0.21, 0.76), (0.185, 0.76), (0.185, 0.72), (0.0, 0.72)], 0x9A6A3E, 14, BOIS)
    for y, r in ((0.12, 0.250), (0.24, 0.277), (0.52, 0.277), (0.64, 0.250)):
        s.tour((1.05, y, 1.75), [(r, 0.0), (r, 0.035)], FER, 14, METAL)
    s.colonne_solide(1.05, 0.0, 1.75, 0.28, 0.8)
    for k in range(3):
        x, z = 1.75 + 0.42 * k, 0.55 + 0.06 * (k % 2)
        s.tour((x, 0.0, z), [(0.0, 0.0), (0.16, 0.0), (0.20, 0.10), (0.19, 0.34), (0.205, 0.40), (0.18, 0.42), (0.165, 0.38), (0.0, 0.40)], lambda h, k=k: (0xE0B46A, 0xB5552E, 0x6E8A4A)[k] if 0.379 < h < 0.401 else 0xCDB48A, 12, TISSU)
        s.colonne_solide(x, 0.0, z, 0.19, 0.42) if x < 2.0 else None
    with sur_mur(s, BOUTIQUE, 2):
        with s.ici((6.0, 1.75, 0)):
            tableau_noir(s, 1.3, 0.80, [(0.12, 0.64 - 0.125 * i, 0.5 + 0.3 * alea(i * 1.7), 0.032, 0xF2EEDC) for i in range(5)] + [(0.98, 0.64 - 0.125 * i, 0.2, 0.032, 0xF2C66A) for i in range(5)])
    for x in (2.8, 6.2):
        suspension(s, x, 2.32, 3.4, H - 0.2, 0x3F5E4A, 0.27, 30.0)


def habit(s, x, y, z, coul, genre, epais=0.05, graine=0):
    """Un vêtement sur son cintre, vu de profil : il pend le long de z."""
    s.tube([(x, y + 0.045, z), (x + 0.0, y + 0.075, z + 0.012), (x, y + 0.095, z), (x, y + 0.075, z - 0.014)], 0.004, ACIER, 4, METAL)
    long = {"veste": 0.72, "robe": 1.05, "chemise": 0.66, "manteau": 1.0}[genre]
    ep = {"veste": 0.21, "robe": 0.17, "chemise": 0.20, "manteau": 0.23}[genre]
    bas = {"veste": 0.21, "robe": 0.30, "chemise": 0.20, "manteau": 0.27}[genre]
    prof = [(-ep, 0.0), (-ep * 0.35, 0.045), (ep * 0.35, 0.045), (ep, 0.0), (ep * 1.04, -0.20), (bas * 0.92, -long * 0.6), (bas, -long), (-bas, -long), (-bas * 0.92, -long * 0.6), (-ep * 1.04, -0.20)]
    s.extruder([(a, b) for a, b in prof], (x - epais / 2, y, z), (0, 0, -1), (0, 1, 0), epais, coul, TISSU, dos=True, carte=False)
    if genre in ("veste", "manteau"):
        s.tube([(x + 0.01, y - 0.03, z + ep * 1.02), (x + 0.012, y - 0.30, z + ep * 1.22), (x + 0.008, y - 0.58, z + ep * 1.15)], [0.050, 0.044, 0.036], fonce(coul, 0.08), 7, TISSU)


def mannequin(s, x, z, angle, haut, bas, genre):
    """Un buste de couture sur son pied, habillé."""
    with s.ici((x, 0, z), angle):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.20, 0.0), (0.19, 0.025), (0.04, 0.05), (0.018, 0.08), (0.016, 0.92)], NOYER, 14, BOIS)
        corps = [(0.0, 0.84), (0.125, 0.86), (0.150, 0.94), (0.135, 1.06), (0.112, 1.18), (0.135, 1.32), (0.150, 1.42), (0.105, 1.52), (0.050, 1.56), (0.045, 1.63), (0.0, 1.66)]
        aplat = np.diag([1.18, 1.0, 0.80])
        s.tour((0, 0, 0), corps, 0xEADBC2, 16, TISSU, base=aplat)
        s.tour((0, 1.655, 0), [(0.046, 0.0), (0.030, 0.02), (0.012, 0.05), (0.0, 0.07)], NOYER, 10, BOIS)
        s.tour((0, 0, 0), [(0.142, 1.02), (0.120, 1.17), (0.145, 1.32), (0.160, 1.42), (0.112, 1.525), (0.070, 1.55)], haut, 16, TISSU, base=aplat)
        if genre == "robe":
            s.nappe(lambda a, b: np.array([math.cos(-a * math.tau) * (0.36 - 0.21 * b ** 0.55 + 0.022 * math.sin(a * math.tau * 11) * (1 - b)), 0.42 + 0.76 * b, math.sin(-a * math.tau) * (0.33 - 0.22 * b ** 0.55 + 0.022 * math.sin(a * math.tau * 11) * (1 - b))]), 44, 5, bas, TISSU, carte=False)
        else:
            s.tour((0, 0, 0), [(0.185, 0.72), (0.172, 0.90), (0.150, 1.02), (0.128, 1.16)], haut, 16, TISSU, base=aplat)
        for c in (-1, 1):
            s.tube([(c * 0.165, 1.46, 0), (c * 0.225, 1.34, 0.01), (c * 0.225, 1.20, 0.03)], [0.050, 0.046, 0.040], haut, 8, TISSU)
        s.tour((0, 0, 0), [(0.137, 1.150), (0.131, 1.185)], 0x3A2A28 if genre == "robe" else NOYER, 16, TISSU, base=aplat)
    s.colonne_solide(x, 0.0, z, 0.20, 1.6)


def boutique_habits(s):
    boutique(s, 0xE9D9DA, 0xC39B70, 0xFAF6F0, RAYURES, CHEVRON, 0x5C4038, 0xF4EEE6, 0.95, UNI)
    teintes = (0x35507E, 0xC04A54, 0xEDE2CC, 0x4F8A76, 0xE2B14A, 0x3A3744, 0x8A5A8C, 0xD98A5A)
    genres = ("veste", "robe", "chemise", "manteau")
    for cote, z in ((0, 0.52), (1, 6.48)):
        for x in (2.5, 7.5):
            s.tour((x, 0, z), [(0.0, 0.0), (0.16, 0.0), (0.15, 0.02), (0.02, 0.04), (0.016, 1.76), (0.03, 1.79), (0.0, 1.82)], LAITON, 10, OR)
        s.tube([(2.5, 1.74, z), (7.5, 1.74, z)], 0.014, LAITON, 7, OR)
        for k in range(22):
            a = alea(k * 2.1 + cote * 50)
            habit(s, 2.72 + k * 0.215 + 0.03 * a, 1.65, z, teintes[int(alea(k * 1.3 + cote * 9) * 8)], genres[int(a * 4)], 0.045 + 0.02 * a, k)
        s.solide((5.0, 0.9, z), (5.1, 1.8, 0.46))
        for k in range(7):                                             # les souliers dessous
            for c in (-1, 1):
                x = 2.9 + 0.66 * k + 0.055 * c
                s.coussin((x, 0.045, z + (0.10 if cote == 0 else -0.10)), (0.085, 0.09, 0.25), (0x5A3426, 0x2A2430, 0x9C3B34, 0xC9A06A)[k % 4], 0.0, UNI, 2.4, 9, 5)
    ici, ys, l = rayonnage(s, 8.74, 3.5, 4.0, False, -1, 2.35, 0.42, 5, 0xF2ECE2, style=UNI, fond=0xE2D2CC)
    with ici():
        for n, y in enumerate(ys[:-1]):
            for k in range(9):
                a = alea(k * 1.9 + n * 13)
                x = -l / 2 + 0.24 + (l - 0.48) * k / 8
                if n == 4 or a > 0.82:                                # chapeaux et boîtes
                    c = teintes[int(alea(k + n * 3) * 8)]
                    if k % 2:
                        s.tour((x, y, 0.04), [(0.0, 0.0), (0.155, 0.004), (0.160, 0.010), (0.095, 0.022), (0.088, 0.10), (0.06, 0.125), (0.0, 0.115)], c, 14, TISSU)
                        s.tour((x, y, 0.04), [(0.0965, 0.024), (0.0935, 0.050)], fonce(c, 0.5), 14, TISSU)
                    else:
                        s.tour((x, y, 0.04), [(0.0, 0.0), (0.125, 0.0), (0.125, 0.14), (0.131, 0.14), (0.131, 0.18), (0.0, 0.185)], clair(c, 0.35), 14, UNI)
                else:
                    yy = y
                    for e in range(2 + int(4 * a)):                    # piles de pulls pliés
                        s.coussin((x, yy + 0.028, 0.03), (0.30, 0.060, 0.28), teintes[int(alea(k * 3 + e * 1.7 + n) * 8)], 0.0, TISSU, 5.0, 10, 5)
                        yy += 0.054
    comptoir(s, 7.0, 3.5, 2.0, 0xF2ECE2, 0x5C4038, UNI, BOIS)
    caisse(s, 7.02, 1.045, 4.1)
    s.tour((7.0, 1.045, 2.85), [(0.0, 0.0), (0.08, 0.0), (0.012, 0.02), (0.012, 0.24)], LAITON, 10, OR)               # un présentoir à foulards
    for k in range(4):
        a = math.tau * k / 4 + 0.4
        s.tube([(7.0, 1.27, 2.85), (7.0 + 0.10 * math.cos(a), 1.29, 2.85 + 0.10 * math.sin(a))], 0.006, LAITON, 4, OR)
        rideau(s, (7.0 + 0.10 * math.cos(a) - 0.04, 2.85 + 0.10 * math.sin(a)), (7.0 + 0.10 * math.cos(a) + 0.04, 2.85 + 0.10 * math.sin(a)), 1.07, 1.285, teintes[k + 1], 2, 0.010, TISSU, nv=3)
    mannequin(s, 3.6, 2.0, -1.35, 0xC04A54, 0xC04A54, "robe")
    mannequin(s, 3.6, 5.0, -1.75, 0x35507E, 0x35507E, "veste")
    tapis(s, 4.6, 3.5, 3.0, 1.7, 0x6E3E52, 0xE3C98E)
    # La cabine d'essayage dans l'angle, son rideau, le miroir en pied.
    with sur_mur(s, BOUTIQUE, 2):
        s.rect((7.54, 0.275, 0.045), (0.82, 0, 0), (0, 1.95, 0), 0xF4F8FA, GLACE)
        s.cadre((7.50, 0.24, 0.02), (0.90, 0, 0), (0, 2.02, 0), 0.09, LAITON, 0.055, OR)
    with sur_mur(s, BOUTIQUE, 0):
        s.rect((0.63, 0.625, 0.045), (0.70, 0, 0), (0, 1.55, 0), 0xF4F8FA, GLACE)
        s.cadre((0.60, 0.60, 0.02), (0.76, 0, 0), (0, 1.60, 0), 0.07, LAITON, 0.05, OR)
    s.tube([(8.98, 2.42, 5.70), (7.72, 2.42, 5.70), (7.72, 2.42, 6.98)], 0.014, LAITON, 6, OR)
    rideau(s, (7.74, 5.72), (8.94, 5.72), 0.06, 2.42, 0x7E3A4C, 8, 0.05, embrasse=(1.1, 1, 0.62), nv=8)
    for x in (2.8, 6.2):
        suspension(s, x, 2.62, 3.5, H, LAITON, 0.20, 24.0, "boule")


# --- Les trois échoppes du mode survie : leurs objets ont été relevés dans le jeu (notes_echoppes.json) ---------------

def rejouer(s, nom, garder=lambda n: True):
    """Repose les boîtes, boules et tuiles relevées, avec des arêtes cassées et du vrai bois."""
    import json
    import os
    notes = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "notes_echoppes.json")))[nom]
    for n in notes:
        if not garder(n):
            continue
        if n[0] == "comptoir":
            comptoir(s, n[1], n[2], n[3], int(n[4], 16), int(n[5], 16), UNI, BOIS if nom != "mangas" else UNI)
            caisse(s, n[1] + 0.02, 1.045, n[2] + n[3] / 2 - 0.42)
        elif n[0] == "b":
            c = int(n[7], 16)
            r, v, b = rvb(c)
            t = [abs(k) for k in n[4:7]]
            bois = r > v > b and 0.18 < r < 0.62 and r - b > 0.08 and r - v > 0.04
            fin = max(t) < 0.36
            s.boite(n[1:4], t, c, n[8], BOIS if bois else UNI, biseau=0.0 if fin else None, sans="y" if fin else "")
        elif n[0] in "co":
            segs, an = int(n[8]), int(n[9])
            gros = max(n[4:7]) > 0.12
            if n[0] == "c":
                r = np.array(n[4:7])
                s.tour(n[1:4], [(1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], int(n[7], 16), max(segs, 14 if gros else 8) if segs != 6 or r[0] < 0.08 else 6, UNI, base=np.diag([r[0], r[1], r[2]]), angle_vif=0.75)
            else:
                s.boule(n[1:4], n[4:7], int(n[7], 16), max(segs, 16 if gros else 9), max(an, 10 if gros else 6))
        elif n[0] == "t":
            p = np.array(n[1:10]).reshape(3, 3)
            nn = np.array(n[10:13])
            t = [0, 1, 2] if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), nn) > 0 else [0, 2, 1]
            s.lot(p, np.tile(nn, (3, 1)), [t], int(n[13], 16))


def jeux(s):
    boutique(s, 0x6FA0A0, 0x9A6B45, 0xEFE8DA, UNI, PARQUET, 0x4A2E40, 0x5C3F33, 0.95, BOIS, 0x5C3F33)
    rejouer(s, "jeux")
    for x, z, l, long_x in ((1.95, 0.26, 2.0, True), (7.35, 0.26, 2.6, True), (8.74, 4.1, 5.0, False), (3.2, 6.74, 4.6, True)):
        s.solide((x, 1.15, z), (l, 2.3, 0.42) if long_x else (0.42, 2.3, l))
    s.solide((3.5, 0.38, 4.75), (1.75, 0.78, 1.10))
    for a, b in ((-0.55, 0.92), (0.45, 0.92), (-1.22, 0.0), (1.22, 0.0)):
        s.colonne_solide(3.5 + a, 0.0, 4.75 + b, 0.19, 0.5)
    s.solide((0.75, 0.47, 6.1), (0.7, 0.95, 1.3))
    s.fiche.setdefault("verres", []).append([0.75, 1.10, 6.1, 0.66, 0.36, 1.26])
    for c in (-1, 1):
        s.flamme((4.55 + c * 1.22, 1.82, 0.17), 0.12)
        s.lampe((4.55 + c * 1.22, 1.98, 0.30), 9.0, 0xFFB45E, 0.08, perso=0.3, portee=3.5)
    suspension(s, 3.5, 2.02, 4.75, H - 0.2, 0x9C3B34, 0.30, 30.0)
    suspension(s, 6.9, 2.30, 3.3, H - 0.2, 0x2F5E6A, 0.24, 24.0)
    s.ecriteau("NE PAS TOUCHER\n(jet de Volonté requis)", (4.55, 2.50, 0.085), 0.0, 28)
    s.ecriteau("LES DÉS PIPÉS", (8.90, 2.84, 5.4), -math.pi / 2, 76, 0xFFDB80)
    s.ecriteau("parties perdues, amitiés testées", (8.90, 2.58, 5.4), -math.pi / 2, 32, 0xFFF2D1)


def mangas(s):
    boutique(s, 0xF6DDE0, 0xD9B48A, 0xFBF7F2, UNI, PARQUET, 0x2E2A3C, None)
    rejouer(s, "mangas")
    for x, z, l, long_x in ((4.6, 0.18, 6.6, True), (8.82, 2.9, 5.2, False), (1.75, 6.82, 1.9, True), (7.5, 6.82, 2.4, True)):
        s.solide((x, 1.1, z), (l, 2.2, 0.30) if long_x else (0.30, 2.2, l))
    s.solide((4.6, 0.32, 6.55), (2.1, 0.65, 0.70))
    s.solide((5.1, 0.38, 3.6), (1.62, 0.77, 1.62))
    for k in range(2):
        s.solide((0.62, 0.64, 0.55 + 0.62 * k), (0.54, 1.27, 0.54))
        s.fiche.setdefault("verres", []).append([0.62, 1.03, 0.55 + 0.62 * k, 0.50, 0.36, 0.50])
    for x, z in ((1.25, 5.60), (2.25, 5.75)):
        s.colonne_solide(x, 0.0, z, 0.36, 0.42)
    for p in ((2.0, 2.85, 2.2), (5.2, 2.85, 5.0), (7.6, 2.85, 4.4), (3.15, 2.05, 6.55), (6.05, 2.05, 6.55)):
        s.lampe((p[0], p[1] - 0.28, p[2]), 13.0, 0xFFD2A6, 0.16, perso=0.35)
    for x, texte, coul in ((2.3, "ZAC !", 0xE03D42), (3.9, "TOME 47\nenfin !", 0xFAF2E6), (5.5, "BOUM", 0x4D3D6B), (7.1, "LE ROI\nSANS WIFI", 0x66E0C7)):
        s.ecriteau(texte, (x, 2.72, 0.085), 0.0, 52 if len(texte) < 7 else 36, coul, 8)
    s.ecriteau("AU SABRE D'ENCRE", (8.90, 2.79, 1.7), -math.pi / 2, 66, 0xFF9EB3)
    s.ecriteau("on lit debout, on achète assis", (8.90, 2.52, 1.7), -math.pi / 2, 32, 0xFAF2EB)


def guet(s):
    boutique(s, 0xD5DEE4, 0x9FB0BC, 0xF2F4F4, UNI, DAMIER, 0x2E3560, None)
    # Le damier du sol est dans la matière : on ne repose pas ses dalles.
    rejouer(s, "guet", lambda n: not (n[0] == "b" and n[2] < 0.006))
    s.solide((7.1, 1.4, 4.75), (3.8, 2.8, 0.08))
    s.solide((5.2, 1.4, 4.93), (0.08, 2.8, 0.42))
    s.solide((5.2, 1.4, 6.52), (0.08, 2.8, 0.96))
    s.solide((4.83, 1.1, 5.31), (0.84, 2.2, 0.08), -0.478)
    s.solide((7.3, 0.25, 6.68), (2.9, 0.5, 0.52))
    s.colonne_solide(8.6, 0.0, 5.2, 0.16, 0.32)
    s.solide((1.55, 0.5, 0.16), (1.5, 1.0, 0.30))
    for k in range(3):
        s.solide((1.35 + 0.62 * k, 0.48, 6.62), (0.48, 0.96, 0.50))
    s.colonne_solide(3.62, 0.0, 6.55, 0.20, 0.8)
    s.solide((4.35, 0.7, 6.70), (0.36, 1.4, 0.36))
    for x, z in ((2.8, 3.5), (6.3, 2.5)):
        s.boite((x, H - 0.05, z), (1.5, 0.07, 0.30), 0xE8ECEE, style=UNI)
        s.boite((x, H - 0.09, z), (1.38, 0.02, 0.20), 0xF4FAFF, style=LUMIERE, biseau=0.0)
        s.lots[-1]["vitre"] = True
        s.lampe((x, H - 0.22, z), 34.0, 0xE8F0FF, 0.35, perso=0.5)
    s.lampe((7.3, 2.6, 6.0), 9.0, 0xFFD9A0, 0.15)
    nuit, craie, brique = 0x333B80, 0x6B758A, 0x9E1F24
    s.ecriteau("GUET MUNICIPAL", (8.90, 2.82, 2.5), -math.pi / 2, 72, 0xFFEDBD)
    s.ecriteau("on veille, on siffle, on range", (8.90, 2.57, 2.5), -math.pi / 2, 32, 0xFACC9E)
    s.ecriteau("René fut ici, contre son gré", (7.95, 1.92, 6.945), math.pi, 26, craie)
    s.ecriteau("RECHERCHÉ", (3.20, 2.31, 0.096), 0.0, 36, brique)
    s.ecriteau("« Roi », sans papiers\nBrille au soleil\nRécompense :\n1 ticket restaurant", (3.20, 1.50, 0.096), 0.0, 20)
    s.ecriteau("LES ÉCORCHEURS", (4.18, 2.31, 0.096), 0.0, 27, brique)
    s.ecriteau("Armés de baguettes\nrassises. Prévenir\nle boulanger.", (4.18, 1.60, 0.096), 0.0, 20)
    s.ecriteau("PERDU\n\nun pigeon\ntrès bavard", (5.02, 2.04, 0.096), 0.0, 24, 0x2E4D80)
    s.ecriteau("MATÉRIEL DE COMBAT\n(100 % mousse)", (1.55, 2.05, 0.03), 0.0, 30, nuit)
    s.ecriteau("PATIENCE.\nLe guet aussi attend.", (1.97, 1.62, 6.94), math.pi, 30, nuit)
    for k in range(5):                                               # les matraques en mousse, à leur râtelier
        s.modele("frite", (1.0 + 0.27 * k, 0.62, 0.17), 0.7 * k)
