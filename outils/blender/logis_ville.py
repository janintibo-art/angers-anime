"""Les logis des amis du roi, suite : les jumelles Doublure, Violette, Achille et Barnabé. Mêmes règles que logis.py."""
import math

import numpy as np

from atelier import *  # noqa: F401,F403
from boutiques import mannequin
from demeures import assiette, coffre
from logis import place, porte_maison, vers
from meubles import *  # noqa: F401,F403


def drap(s, x, z, l, p, h, coul=0xF6F3EC, graine=0, bosse=None):
    """Un drap jeté sur un meuble : le dessus épouse la forme, le bas fait des plis."""
    def f(a, b):
        t = a * math.tau
        c, si = math.cos(t), math.sin(t)
        carre = lambda v: math.copysign(abs(v) ** 0.38, v)
        dessus = min(1.0, b / 0.42)
        chute = max(0.0, (b - 0.42) / 0.58)
        pli = 0.035 * chute * math.sin(t * 11 + graine) + 0.025 * chute * math.sin(t * 5 + graine * 2)
        r = dessus * (1.0 + 0.05 * chute) + pli
        y = h * (1.0 - chute) + 0.015 * chute + (bosse(c * dessus, si * dessus) if bosse else 0.0) * (1.0 - chute)
        return np.array([x + carre(c) * r * l / 2, y - 0.03 * dessus ** 6 * (1 - chute), z + carre(si) * r * p / 2])
    s.nappe(f, 56, 12, coul, TISSU, carte=False)


def canape(s, x, z, l, angle, coul, bois=NOYER, dossier=True):
    """Un divan ; il regarde vers +z quand angle = 0."""
    with s.ici((x, 0, z), angle):
        for a in (-1, 1):
            for b in (-1, 1):
                s.tour((a * (l / 2 - 0.10), 0, b * 0.28), [(0.018, 0.0), (0.028, 0.07), (0.034, 0.16)], bois, 7, BOIS)
        s.coussin((0, 0.27, 0), (l, 0.24, 0.78), fonce(coul, 0.14), n=7.0, nu=26)
        s.coussin((0, 0.42, 0.04), (l - 0.22, 0.16, 0.70), clair(coul, 0.04), n=6.0, nu=26)
        if dossier:
            s.coussin((0, 0.66, -0.32), (l - 0.10, 0.56, 0.18), coul, n=5.0, nu=26, base=rot((1, 0, 0), -0.12))
        s.coussin((-l / 2 + 0.10, 0.52, 0), (0.18, 0.36, 0.74), coul, n=3.2)
        s.coussin((l / 2 - 0.10, 0.48, 0), (0.18, 0.26, 0.74), coul, n=3.2)
        s.coussin((-l / 2 + 0.36, 0.60, 0.02), (0.36, 0.26, 0.20), clair(coul, 0.3), n=3.0, base=rot((0, 0, 1), 0.5))
    s.solide((x, 0.32, z), (l, 0.64, 0.80), angle)


def machine_a_coudre(s, x, y, z, angle, coul=0x26262E):
    """Une vieille machine à main, noire et dorée ; l'aiguille est du côté de +x."""
    with s.ici((x, y, z), angle):
        s.boite((0, 0.025, 0), (0.46, 0.05, 0.20), CHENE, style=BOIS)
        s.boite((-0.02, 0.058, 0), (0.40, 0.016, 0.16), coul, style=METAL)
        s.tube([(-0.17, 0.065, 0), (-0.17, 0.20, 0), (-0.15, 0.285, 0), (-0.08, 0.31, 0), (0.08, 0.30, 0), (0.14, 0.285, 0), (0.155, 0.22, 0)], [0.050, 0.040, 0.042, 0.038, 0.034, 0.036, 0.030], coul, 9, METAL)
        s.tube([(0.155, 0.23, 0), (0.155, 0.075, 0)], 0.007, ACIER, 5, METAL)
        s.tour((-0.215, 0.23, 0), [(0.085, -0.010), (0.092, 0.0), (0.085, 0.010)], ACIER, 14, METAL, base=rot((0, 0, 1), math.pi / 2))
        s.boite((-0.02, 0.305, 0.035), (0.13, 0.022, 0.006), LAITON, style=OR, biseau=0.0)
        s.tour((0.02, 0.33, 0), [(0.018, 0.0), (0.012, 0.01), (0.012, 0.045), (0.018, 0.055)], 0xC8483E, 8)


def rouleaux(s, ici, ys, l, teintes, graine=0):
    """Des rouleaux de tissu, bout à bout sur les rayons."""
    with ici():
        for n, y in enumerate(ys[:-1]):
            x = -l / 2 + 0.10
            k = graine + n * 17
            while x < l / 2 - 0.08:
                r = 0.052 + 0.022 * alea(k)
                c = teintes[int(alea(k * 1.7) * len(teintes))]
                s.tube([(x, y + r + 0.002, -0.14), (x, y + r + 0.002, 0.17)], r, c, 9, RAYURES if alea(k + 2) > 0.75 else TISSU)
                s.tour((x, y + r + 0.002, 0.171), [(r * 0.35, 0.0), (r * 0.30, 0.006), (0.0, 0.006)], 0xE3D2AE, 7, base=rot((1, 0, 0), math.pi / 2))
                if alea(k + 5) > 0.6 and n < len(ys) - 2:
                    s.tube([(x + r, y + 3 * r, -0.14), (x + r, y + 3 * r, 0.17)], r * 0.95, clair(c, 0.18), 9, TISSU)
                x += 2 * r + 0.012
                k += 1


# --- Les sœurs Doublure : un atelier coupé en deux par un trait de craie ----------------------------------------------------

VIOLET, VERT_ = 0x8E6FB0, 0x6F9E6E


def doublure(s):
    L, P, h, milieu = 10.0, 7.0, 3.4, 3.5
    contour = [(0, 0), (L, 0), (L, P), (0, P)]
    mur_v, mur_g = 0xC9B6DE, 0xBBD3B0
    fen = [(1.75, 0.95, 2.65, 1.55), (5.25, 0.95, 2.65, 1.55)]
    coque(s, contour, h, [mur_v, mur_v, mur_g, mur_v], 0xC09468, 0xF6F0E2, PAPIER, CHEVRON, murs_a_part=(1, 3))
    s.fiche.update(milieu=milieu, soleil=[-0.55, -0.70, 0.28], toujours_allume=True)
    s.soleil((-0.62, -0.62, 0.20), 3.4, 0xFFE4B4)
    for m, bouts in ((1, ((0.0, 3.5, mur_v), (3.5, 7.0, mur_g))), (3, ((0.0, 3.5, mur_g), (3.5, 7.0, mur_v)))):
        with sur_mur(s, contour, m):
            for a, b, c in bouts:
                trous = [baie_contour(x, y0, y1, l) for x, y0, y1, l in fen if a < x < b] if m == 1 else []
                s.poly([(a, 0), (b, 0), (b, h), (a, h)], (0, 0, 0), (1, 0, 0), (0, 1, 0), c, PAPIER, trous)
    with sur_mur(s, contour, 1):
        for k, (x, y0, y1, l) in enumerate(fen):
            fenetre(s, x, y0, y1, l, 0, 0.24, CREME, 0xF6F0E2, (3, 3), True, 85.0, 0xE4EEF8, decale=2.0 + 1.1 * k)
            for c in (0, 1):
                a = x - l / 2 - 0.26 if c == 0 else x + l / 2 - 0.16
                rideau(s, (a, 0.10), (a + 0.42, 0.10), 0.30, 2.92, (VIOLET, VERT_)[k], 4, 0.045, TISSU, embrasse=(1.15, c, 0.55), nv=9)
            s.tube([(x - l / 2 - 0.34, 2.95, 0.12), (x + l / 2 + 0.34, 2.95, 0.12)], 0.016, LAITON, 6, OR)
        for x, k in ((3.05, 0), (3.95, 1)):       # deux pendules : midi, et midi quatre
            with s.ici((x, 1.95, 0.0)):
                horloge(s, 0.21, (0x6B4A8E, 0x4A7A52)[k])
        s.dessin("devise", (2.80, 2.38, 0.015), (1.40, 0, 0), (0, 0.42, 0))
    for m, d, a, c in ((0, 0.0, L, VIOLET), (2, 0.0, L, VERT_), (1, 0.0, 3.5, VIOLET), (1, 3.5, P, VERT_), (3, 0.0, 2.62, VERT_), (3, 4.38, P, VIOLET)):
        with sur_mur(s, contour, m):
            lambris(s, d, a, 0.82, fonce(c, 0.08), 0.7)
    corniche(s, contour, h, 0.16, 0xFBF7EE)
    # La porte à deux battants : un violet, un vert.
    with s.ici((0, 0, milieu), math.pi / 2):              # x le long du mur (vers -z), z vers la salle
        for c, coul in ((1, 0x7A55A0), (-1, 0x4E8A58)):
            s.boite((c * 0.425, 1.10, 0.03), (0.83, 2.20, 0.06), coul, style=BOIS)
            for b, ht in ((0.16, 0.72), (1.02, 1.02)):
                s.cadre((c * 0.425 - 0.30, b, 0.062), (0.60, 0, 0), (0, ht, 0), 0.05, clair(coul, 0.14), 0.02, BOIS)
            s.boule((c * 0.10, 1.0, 0.105), 0.030, LAITON, 9, 6, OR)
        s.moulure([(-0.86, 0, 0.002), (-0.86, 2.21, 0.002), (0.86, 2.21, 0.002), (0.86, 0, 0.002)], [(0.0, 0.04), (0.0, 0.075), (-0.05, 0.10), (-0.10, 0.075), (-0.12, 0.0)], CREME, UNI, -1.0, (0, 0, 1), carte=False)
    # Le côté violet : il vit, il déborde.
    teintes = (0x8E6FB0, 0xC24A6E, 0xE0A92E, 0x35567C, 0xE8C8D8, 0xC96A44, 0x5A3E7E, 0xF0E2C8)
    ici, ys, l = rayonnage(s, 3.30, 0.24, 3.6, True, 1, 2.35, 0.40, 6, 0x8A5E3A)
    rouleaux(s, ici, ys, l, teintes, 3)
    table_bois(s, (3.05, 0, 1.65), (1.9, 0.86, 0.90), 0x9A6E46, "droits", True, 0.05)
    s.solide((3.05, 0.43, 1.65), (1.9, 0.86, 0.90))
    s.nappe(lambda a, b: np.array([2.25 + 1.15 * a, 0.878 + 0.008 * math.sin(9 * a) * math.sin(7 * b) - 1.6 * max(0.0, b - 0.80), 1.35 + 0.955 * min(b, 0.80) / 0.8 * 0.80 + 0.06 * max(0.0, b - 0.8)]), 14, 15, 0xC24A6E, TISSU, carte=False, envers=True)
    s.boite((3.62, 0.872, 1.55), (0.05, 0.010, 0.62), 0xF2C83A, angle=0.35, biseau=0.0)                     # la règle, les ciseaux, le mètre
    for c in (-1, 1):
        s.tube([(3.78, 0.872, 1.86), (3.78 + 0.05 * c, 0.874, 2.02)], 0.007, ACIER, 5, METAL)
        s.tube([(3.78 - 0.02 * c + 0.03 * math.cos(a), 0.872, 1.82 - 0.03 + 0.03 * math.sin(a)) for a in np.linspace(0, math.tau, 11)[:-1]], 0.006, 0xC8483E, 5, UNI, True)
    for k in range(7):
        s.tour((3.45 + 0.06 * (k % 4), 0.862, 1.30 + 0.07 * (k // 4)), [(0.018, 0.0), (0.011, 0.008), (0.011, 0.040), (0.018, 0.048), (0.0, 0.048)], teintes[k], 8)
    table_bois(s, (8.95, 0, 1.75), (0.62, 0.74, 1.25), 0x7A5232, "droits", False, 0.04)
    s.solide((8.95, 0.37, 1.75), (0.62, 0.74, 1.25))
    machine_a_coudre(s, 8.93, 0.74, 1.72, -math.pi / 2)
    s.nappe(lambda a, b: np.array([8.78 - 0.55 * a, 0.80 - 0.62 * max(0.0, a - 0.25) ** 1.2 + 0.02 * math.sin(11 * b), 1.42 + 0.50 * b]), 10, 9, 0x8E6FB0, TISSU, carte=False, envers=True)
    chaise_bistrot(s, 8.25, 1.75, math.pi, 0x5A3E7E, 0xE8C8D8)
    mannequin(s, 5.15, 1.05, 0.25, 0x8E6FB0, 0xC24A6E, "robe")
    mannequin(s, 6.05, 0.72, -0.35, 0x35567C, 0x35567C, "veste")
    canape(s, 7.75, 0.50, 1.75, 0.0, 0x9A6FA8)
    with sur_mur(s, contour, 0):
        s.dessin("croquis_v", (5.42, 1.25, 0.02), (1.05, 0, 0), (0, 0.80, 0))
        s.cadre((9.02, 0.92, 0.0), (0.62, 0, 0), (0, 1.55, 0), 0.07, LAITON, 0.05, OR)
        s.rect((9.06, 0.96, 0.03), (0.54, 0, 0), (0, 1.47, 0), 0xF4F8FA, GLACE)
    for k in range(3):                                     # les corbeilles de pelotes
        x, z = ((1.15, 2.05), (5.35, 1.95), (1.05, 0.62))[k]
        s.tour((x, 0, z), [(0.0, 0.01), (0.13, 0.0), (0.18, 0.20), (0.17, 0.21), (0.12, 0.03), (0.0, 0.03)], 0xC79A62, 14, TISSU)
        for i in range(6):
            s.boule((x + 0.085 * math.cos(i * 1.05), 0.17 + 0.05 * (i % 2), z + 0.085 * math.sin(i * 1.05)), 0.060, teintes[(i + k) % 8], 9, 6, TISSU)
    tapis(s, 3.2, 2.75, 2.3, 1.0, 0x7A55A0, 0xE3C98E)
    # Le côté vert : il attend sous les draps depuis onze ans (doublure_draps). Dessous, tout est resté en place.
    table_bois(s, (8.95, 0, 5.25), (0.62, 0.74, 1.25), 0x7A5232, "droits", False, 0.04)
    s.solide((8.95, 0.37, 5.25), (0.62, 0.74, 1.25))
    machine_a_coudre(s, 8.93, 0.74, 5.28, -math.pi / 2, 0x2E4A3A)
    s.nappe(lambda a, b: np.array([8.78 - 0.42 * a, 0.80 - 0.50 * max(0.0, a - 0.3) ** 1.2 + 0.02 * math.sin(9 * b), 4.96 + 0.46 * b]), 9, 8, 0xF2E4C0, RAYURES, carte=False, envers=True)
    chaise_bistrot(s, 8.25, 5.25, math.pi, 0x3E6A46, 0xCFE0C4)
    ici, ys, l = rayonnage(s, 3.30, P - 0.24, 3.6, True, -1, 2.35, 0.40, 6, 0x8A5E3A)
    rouleaux(s, ici, ys, l, (0x6F9E6E, 0x3E6A46, 0xE3D27A, 0xD9785A, 0xCFE0C4, 0x4A7A8E, 0xF0E2C8), 41)
    table_bois(s, (3.05, 0, 5.35), (1.9, 0.86, 0.90), 0x9A6E46, "droits", True, 0.05)
    s.solide((3.05, 0.43, 5.35), (1.9, 0.86, 0.90))
    for k in range(3):
        s.coussin((2.55 + 0.42 * k, 0.90, 5.35), (0.34, 0.08, 0.30), (0x6F9E6E, 0xE3D27A, 0xD9785A)[k], 0.0, TISSU, 5.0)
    mannequin(s, 5.20, 5.95, math.pi - 0.25, 0x6F9E6E, 0x3E6A46, "robe")
    canape(s, 7.35, P - 0.52, 1.75, math.pi, 0x7FAE86)
    with sur_mur(s, contour, 2):
        s.dessin("croquis_g", (L - 6.42, 1.25, 0.02), (1.05, 0, 0), (0, 0.80, 0))
    coffre(s, 0.62, 5.95, 1.15, 0.56, 0.60, math.pi / 2, 0x6A5236)
    # La table, à cheval sur le trait. Deux gratins, un juge.
    tx, tz = 6.35, 3.5
    table_bois(s, (tx, 0, tz), (1.10, 0.75, 2.40), 0x8A5E3A, "tournes", True, 0.05)
    s.solide((tx, 0.38, tz), (1.10, 0.76, 2.40))
    for c, coul in ((-1, 0xD9C6EC), (1, 0xCFE4C6)):        # deux nappes qui ne se touchent pas
        nappe_table(s, tx, 0.757, tz + c * 0.63, 1.10, 1.14, 0.20, coul, DAMIER)
        zz = tz + c * 0.55
        s.tour((tx, 0.760, zz), [(0.0, 0.0), (0.16, 0.0), (0.20, 0.075), (0.21, 0.080), (0.19, 0.070), (0.0, 0.055)], (0x7A5A9A, 0x4E8A58)[c > 0], 20, POTERIE, base=np.diag([1.0, 1.0, 1.25]))
        s.nappe(lambda a, b, c=c, zz=zz: np.array([tx + 0.183 * b * math.cos(a * math.tau), 0.822 + 0.012 * (1 - b * b) + 0.004 * math.sin(9 * a * math.tau + 7 * b), zz + 1.25 * 0.183 * b * math.sin(a * math.tau)]), 26, 5, (0xE9C98C, 0xE09A34)[c > 0], PAIN, carte=False)
        for k in range(12 if c > 0 else 0):                # celui de Paulette a du comté, et il fait des bulles
            a = 2.4 * k
            s.boule((tx + 0.045 * math.sqrt(k) * math.cos(a), 0.834, zz + 0.055 * math.sqrt(k) * math.sin(a)), (0.018, 0.007, 0.018), (0xB86A1E, 0xF2B84A)[k % 2], 7, 4)
        s.tube([(tx + 0.10, 0.83, zz), (tx + 0.30, 0.95, zz + 0.10)], 0.009, ACIER, 5, METAL)
    places = [(tx, tz - 1.62, "ginette"), (tx, tz + 1.62, "paulette"), (tx - 0.92, tz, "roi"), (tx - 0.92, tz - 0.86, "cornelius"), (tx + 0.92, tz + 0.52, "epicier"), (tx + 0.92, tz - 0.52, "boulangere")]
    for x, z, qui in places:
        a = {"ginette": math.pi / 2, "paulette": -math.pi / 2}.get(qui, math.pi if x < tx else 0.0)
        chaise_bistrot(s, x, z, a, (0x5A3E7E, 0x3E6A46)[z > tz] if z != tz else 0x5A3A28, 0xE9D9B8)
        dx, dz = tx - x, tz - z
        ax = x + (0.52 if dx > 0.1 else (-0.52 if dx < -0.1 else 0.0))
        az = z + (0.58 * (1 if dz > 0 else -1) if abs(dx) < 0.1 else 0.0)
        assiette(s, ax, 0.760, az, 0.12, 0xFBF6EA, POTERIE)
        for c in (-1, 1):
            u, v = (0.0, 0.16 * c) if abs(dx) > 0.1 else (0.16 * c, 0.0)
            s.boite((ax + u, 0.764, az + v), (0.17, 0.005, 0.014) if abs(dx) > 0.1 else (0.014, 0.005, 0.17), ACIER, style=METAL, biseau=0.0)
        s.tour((ax + (0.16 if dx > 0 else -0.16) if abs(dx) > 0.1 else ax + 0.16, 0.758, az + (0.10 if abs(dx) > 0.1 else 0.0)), [(0.0, 0.0), (0.028, 0.0), (0.034, 0.09), (0.030, 0.09), (0.0, 0.01)], 0xB9D4D8, 9)
    s.tour((tx, 0.757, tz), [(0.0, 0.0), (0.05, 0.0), (0.075, 0.07), (0.045, 0.17), (0.058, 0.21), (0.048, 0.21), (0.0, 0.05)], 0xF2EDE0, 14, POTERIE)
    for z, c in ((1.9, 0x8E6FB0), (5.1, 0x6F9E6E)):
        suspension(s, 4.1, 2.35, z, h, c, 0.26, 20.0, "email", 0.4)
    for c, coul in ((-1, 0x8E6FB0), (1, 0x6F9E6E)):
        suspension(s, tx, 2.02, tz + c * 0.55, h, coul, 0.24, 20.0, "email", 0.45)
    s.fiche["postes"] = {q: place(x + (0.05 if x < tx - 0.1 else 0.0), z, tx if abs(z - tz) > 1.5 else (tx + (1 if x < tx else -1)), tz if abs(z - tz) > 1.5 else z) for x, z, q in places}
    s.fiche["postes"].update({"ginette@craie": place(4.55, 3.10, 4.55, 4.0, 0), "paulette@craie": place(4.55, 3.95, 4.55, 3.0, 0), "paulette@porte": place(1.35, 3.85, 6.0, 3.6, 0), "roi@craie": place(3.35, 3.5, 5.0, 3.5, 0),
                              "ginette@draps": place(7.55, 4.62, 8.9, 5.2, 0), "paulette@draps": place(7.62, 5.95, 8.9, 5.2, 0)})
    s.fiche["gestes"] = {"manger": [tx - 0.55, 0.8, tz], "dormir": [7.75, 0.5, 0.95], "coffre": [0.95, 0.5, 5.95], "service": [8.4, 0.8, 1.75]}
    s.fiche["ami"] = [3.05, 0.0, 2.45, vers(3.05, 2.45, 3.0, 4.2), 0]


def doublure_trait(s):
    """Le trait de craie : il traverse le sol, saute sur la table, et monte jusqu'au plafond."""
    def trait(p0, p1, u, n, k0, pas=0.34):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        long = np.linalg.norm(p1 - p0)
        d = (p1 - p0) / long
        for k in range(int(long / pas)):
            a, b = k * pas, min(long, (k + 1) * pas - 0.02 * alea(k + k0))
            la, lb = (0.020 + 0.012 * alea(k * 3 + k0 + j) for j in (0, 1))
            da, db = (0.010 * (alea(k + j + k0) - 0.5) for j in (0, 1))
            q = [p0 + d * a + u * (da - la), p0 + d * b + u * (db - lb), p0 + d * b + u * (db + lb), p0 + d * a + u * (da + la)]
            t = [[0, 1, 2], [0, 2, 3]] if np.dot(np.cross(q[1] - q[0], q[3] - q[0]), n) > 0 else [[2, 1, 0], [3, 2, 0]]
            s.lot(q, np.tile(n, (4, 1)), t, 0xFBFAF4, None, UNI)
    z = np.array([0.0, 0.0, 1.0])
    haut = np.array([0.0, 1.0, 0.0])
    trait((0.30, 0.012, 3.5), (9.98, 0.012, 3.5), z, haut, 0)
    trait((5.81, 0.7615, 3.5), (6.89, 0.7615, 3.5), z, haut, 50)
    trait((9.985, 0.0, 3.5), (9.985, 2.34, 3.5), z, np.array([-1.0, 0.0, 0.0]), 80)
    s.ciel((5.0, 3.0, 3.5), (0, -1, 0), 8.0, 3.0, 400.0)
    s.lampe((5.0, 2.4, 3.5), 200.0, 0xFFE2B8, 0.4)


def doublure_draps(s):
    P = 7.0
    drap(s, 8.60, 5.25, 1.62, 1.52, 1.12, graine=1, bosse=lambda a, b: 0.10 * math.exp(-6 * ((a - 0.4) ** 2 + (b - 0.1) ** 2)) - 0.12 * max(0.0, -a) ** 2)
    drap(s, 3.05, 5.35, 2.05, 1.05, 0.99, graine=2, bosse=lambda a, b: 0.04 * math.sin(5 * a) * math.cos(3 * b))
    drap(s, 5.20, 5.95, 0.80, 0.70, 1.62, graine=3, bosse=lambda a, b: 0.16 * math.exp(-9 * (a * a + b * b)))
    drap(s, 7.35, P - 0.50, 1.90, 0.95, 0.92, graine=4, bosse=lambda a, b: -0.30 * max(0.0, -b + 0.15) ** 0.7)
    drap(s, 0.62, 5.95, 0.74, 1.30, 0.62, graine=5)
    rideau(s, (5.12, P - 0.50), (1.48, P - 0.50), 0.05, 2.46, 0xF6F3EC, 17, 0.030, TISSU, nv=6)              # le drap de la grande étagère
    s.nappe(lambda a, b: np.array([5.14 - 3.68 * a, 2.44 + 0.02 * math.sin(9 * a), P - 0.46 + 0.45 * b]), 12, 2, 0xF6F3EC, TISSU, carte=False, envers=True)
    s.ciel((9.8, 1.8, 5.2), (-1, 0, 0), 1.5, 1.6, 120.0)
    s.ciel((5.0, 3.3, 5.4), (0, -1, 0), 8.0, 2.4, 120.0)
    s.lampe((6.3, 2.0, 4.0), 60.0, 0xFFE2B8, 0.2)
    s.lampe((4.1, 2.3, 5.1), 40.0, 0xFFE2B8, 0.2)


# --- Violette : bleu nuit devant, rose derrière le rideau -------------------------------------------------------------------

def etoile(s, x, y, z, r, coul=0xE8C96A, vers=-1):
    """Une petite étoile dorée, collée au plafond (vers = -1) ou couchée par terre."""
    pts = [(r * (1.0 if k % 2 == 0 else 0.42) * math.sin(math.tau * k / 10), r * (1.0 if k % 2 == 0 else 0.42) * math.cos(math.tau * k / 10)) for k in range(10)]
    s.poly(pts, (x, y, z), (1, 0, 0), (0, 0, 1 if vers < 0 else -1), coul, OR, carte=False)


def machine_a_ecrire(s, x, y, z, angle, coul=0x2A2A34):
    """Une machine à écrire et sa feuille ; les touches regardent vers +z quand angle = 0."""
    with s.ici((x, y, z), angle):
        s.extruder([(-0.17, 0.0), (0.17, 0.0), (0.17, 0.035), (-0.02, 0.11), (-0.17, 0.12)], (0.17, 0, 0), (0, 0, 1), (0, 1, 0), 0.34, coul, METAL, dos=True, carte=False)
        s.tube([(-0.20, 0.145, -0.08), (0.20, 0.145, -0.08)], 0.026, 0x1C1C22, 10)
        for c in (-1, 1):
            s.tour((c * 0.215, 0.145, -0.08), [(0.022, -0.012), (0.026, 0.0), (0.022, 0.012)], ACIER, 10, METAL, base=rot((0, 0, 1), math.pi / 2))
        for i in range(3):
            for j in range(9):
                s.tour((-0.128 + 0.032 * j, 0.058 + 0.022 * (2 - i), 0.135 - 0.044 * (2 - i)), [(0.0115, 0.0), (0.0115, 0.006), (0.0, 0.008)], IVOIRE, 7, UNI)
        s.nappe(lambda a, b: np.array([0.105 - 0.21 * a, 0.16 + 0.24 * b, -0.105 - 0.045 * b * b]), 2, 4, 0xFBF6EA, UNI, carte=False)
        s.nappe(lambda a, b: np.array([-0.105 + 0.21 * a, 0.16 + 0.24 * b, -0.103 - 0.045 * b * b]), 2, 4, 0xFBF6EA, UNI, carte=False)
        s.dessin("vers", (-0.095, 0.19, -0.099), (0.19, 0, 0), (0, 0.19, -0.036))


def violette(s):
    L, P, h, milieu = 7.8, 6.2, 3.05, 2.1
    contour = [(0, 0), (L, 0), (L, P), (0, P)]
    nuit, sombre, bois = 0x3C4A82, 0x2C3464, 0x4A2E3A
    rx, rz = 5.75, 3.75                                    # le coin rose commence là
    baies = [(0, 2.7, 0.55, 2.55, 1.35, 1), (1, 1.75, 0.85, 2.35, 0.95, 1)]
    coque(s, contour, h, [nuit, nuit, nuit, nuit], 0x6E4A3A, None, PAPIER, PARQUET, baies=baies)
    s.fiche.update(milieu=milieu, soleil=[0.20, -0.62, 0.76], toujours_allume=True)
    s.poly([(0, 0), (L, 0), (L, P), (0, P)], (0, h, 0), (1, 0, 0), (0, 0, 1), sombre, UNI)
    for k in range(46):                                    # le ciel est collé au plafond
        x, z = 0.3 + (L - 0.6) * alea(k * 3.1), 0.3 + (P - 0.6) * alea(k * 7.7 + 2)
        if not (x > rx - 0.1 and z > rz - 0.1):
            etoile(s, x, h - 0.006, z, 0.035 + 0.045 * alea(k + 5))
    plinthe(s, contour, 0.18, bois, (3, P - milieu - 0.60, P - milieu + 0.60))
    corniche(s, contour, h, 0.14, 0x55608E)
    for m, x, d in ((0, 2.7, 1.3), (1, 1.75, 2.4)):
        with sur_mur(s, contour, m):
            haut_, l = (2.55, 1.35) if m == 0 else (2.35, 0.95)
            fenetre(s, x, 0.55 if m == 0 else 0.85, haut_, l, 1, 0.24, bois, 0x8C92B4, (2, 3), True, 34.0, 0xB8C8F0, decale=d)
            for c in (0, 1):
                a = x - l / 2 - 0.38 if c == 0 else x + l / 2 - 0.14
                rideau(s, (a, 0.10), (a + 0.52, 0.10), 0.04, 2.82, 0x4E2A5E, 5, 0.055, VELOURS, embrasse=(1.05, c, 0.50), ourlet=0xC9A24A, nv=10)
            s.tube([(x - l / 2 - 0.46, 2.86, 0.13), (x + l / 2 + 0.46, 2.86, 0.13)], 0.020, 0xC9A24A, 7, OR)
    porte_maison(s, milieu, 0x4E2A5E, 2.12, 0.92, 0x55608E)
    # La table ronde, sa nappe jusqu'au sol, ses bougies ; et six chaises, pour six souffrances.
    tx, tz = 3.35, 3.65
    r = 0.80
    s.nappe(lambda a, b: np.array([tx + (r * min(1.0, b / 0.5) + (0.06 + 0.045 * math.sin(a * math.tau * 9)) * max(0.0, (b - 0.5) / 0.5)) * math.cos(a * math.tau), 0.755 - 0.735 * max(0.0, (b - 0.5) / 0.5) ** 1.05, tz + (r * min(1.0, b / 0.5) + (0.06 + 0.045 * math.sin(a * math.tau * 9)) * max(0.0, (b - 0.5) / 0.5)) * math.sin(a * math.tau)]), 54, 12, 0x3A2450, VELOURS, carte=False)
    s.tube([(tx + (r + 0.004) * math.cos(a), 0.752, tz + (r + 0.004) * math.sin(a)) for a in np.linspace(0, math.tau, 41)[:-1]], 0.008, 0xC9A24A, 5, OR, True)
    s.colonne_solide(tx, 0.0, tz, r, 0.76)
    places = ("violette", "souffleur", "fleuriste", "roi", "theodule", "igor")
    s.fiche["postes"] = {}
    for k, q in enumerate(places):
        a = math.tau * k / 6 + 0.12
        d = r + 0.34
        x, z = tx + d * math.cos(a), tz + d * math.sin(a)
        chaise_bistrot(s, x, z, -a, 0x3A2430, 0x6E4A8E)
        s.fiche["postes"][q] = place(tx + (d - 0.04) * math.cos(a), tz + (d - 0.04) * math.sin(a), tx, tz)
        ax, az = tx + 0.56 * math.cos(a + 0.12), tz + 0.56 * math.sin(a + 0.12)
        s.rect((ax - 0.07, 0.760, az + 0.05), (0.14, 0, 0.03), (0.02, 0, -0.10), 0xF6F1E4, TISSU, carte=False)          # un mouchoir brodé, chacun le sien
        s.tour((tx + 0.60 * math.cos(a - 0.22), 0.757, tz + 0.60 * math.sin(a - 0.22)), [(0.028, 0.0), (0.006, 0.006), (0.005, 0.07), (0.030, 0.095), (0.034, 0.14), (0.029, 0.14), (0.0, 0.095)], 0xA8B8D8, 9)
    for k in range(5):
        a = math.tau * k / 5
        bougeoir(s, tx + (0.17 if k else 0.0) * math.cos(a), 0.757, tz + (0.17 if k else 0.0) * math.sin(a), 0.10 + 0.05 * (k % 2), 0.16 + 0.05 * ((k * 2) % 3), 3.0)
    s.lampe((tx, 1.30, tz), 20.0, 0xFFB45E, 0.18, perso=0.7, portee=5.0)
    with s.ici((tx + 0.30, 0.757, tz - 0.30), 0.5):                                       # le crâne, avec une rose
        s.boule((0, 0.075, 0), (0.060, 0.062, 0.075), 0xEFE6D2, 11, 8)
        s.boule((0, 0.030, 0.045), (0.038, 0.028, 0.036), 0xEFE6D2, 9, 6)
        for c in (-1, 1):
            s.boule((c * 0.024, 0.072, 0.064), (0.017, 0.017, 0.012), 0x2A2430, 7, 5)
        s.boite((0, 0.045, 0.074), (0.010, 0.014, 0.010), 0x2A2430, biseau=0.0)
        for k in range(5):
            s.boite((-0.020 + 0.010 * k, 0.018, 0.080), (0.008, 0.012, 0.004), 0xFBF6EA, biseau=0.0)
        s.boule((0.035, 0.135, 0.0), 0.024, 0xC8344E, 8, 6, TISSU)
    # Les poèmes, pendus au plafond : des feuilles qui n'ont pas séché.
    for k in range(13):
        x, z = (1.35, 2.05, 2.7, 3.5, 4.35, 5.0, 1.7, 2.45, 4.9, 5.3, 1.2, 3.9, 6.4)[k], (3.2, 4.9, 2.2, 5.35, 2.35, 4.65, 1.05, 5.6, 1.25, 3.3, 5.3, 1.05, 2.9)[k]
        y = 2.02 + 0.32 * alea(k + 3)
        with s.ici((x, y, z), 2.6 * alea(k * 1.9)):
            s.tube([(0, 0.27, 0), (0, h - y, 0)], 0.0025, 0xE8DCC0, 3, bouts=False)
            for e in (1, -1):
                s.nappe(lambda a, b, e=e: np.array([0.095 * (2 * a - 1) * e, 0.27 * b, 0.022 * math.sin(math.pi * b) + 0.0012 * e]), 2, 3, 0xF6EFDC, UNI, carte=False)
            s.dessin("poeme_%d" % (k % 6), (-0.088, 0.012, 0.026), (0.176, 0, 0), (0, 0.246, 0))
    # Le secrétaire, la machine, l'encrier, une plume de paon ; le miroir voilé ; les roses noires, en tissu.
    table_bois(s, (6.95, 0, 0.62), (1.30, 0.76, 0.66), bois, "tournes", False, 0.045)
    s.solide((6.95, 0.38, 0.62), (1.30, 0.76, 0.66))
    machine_a_ecrire(s, 6.95, 0.76, 0.55, 0.0)
    for k in range(3):
        s.boite((6.48, 0.765 + 0.012 * k, 0.62), (0.22, 0.012, 0.30), 0xF6EFDC, angle=0.1 * k, biseau=0.0)
    s.tour((7.38, 0.76, 0.50), [(0.0, 0.0), (0.035, 0.0), (0.038, 0.03), (0.018, 0.045), (0.018, 0.055), (0.0, 0.055)], 0x35408A, 10)
    feuille(s, (7.38, 0.80, 0.50), (0.25, 1.0, -0.15), 0.34, 0.065, 0x2E8A8E, 0.4)
    bougeoir(s, 7.42, 0.76, 0.78, 0.12, 0.20, 3.0)
    s.lampe((7.2, 1.35, 0.9), 9.0, 0xFFB45E, 0.12, perso=0.35, portee=3.5)
    chaise_bistrot(s, 6.95, 1.22, -math.pi / 2, 0x3A2430, 0x6E4A8E)
    canape(s, 0.62, 4.75, 1.85, math.pi / 2, 0x6A3E7E, bois)
    with sur_mur(s, contour, 2):                           # x = L - x
        s.cadre((L - 3.95, 0.75, 0.0), (0.95, 0, 0), (0, 1.75, 0), 0.08, 0xC9A24A, 0.05, OR)
        s.nappe(lambda a, b: np.array([L - 3.99 + 1.03 * a, 0.62 + 1.93 * b, 0.065 + 0.018 * math.sin(a * 21) * (1 - 0.6 * b)]), 26, 5, 0x24243A, TISSU, carte=False)
        s.dessin("amour", (L - 2.35, 1.25, 0.02), (0.72, 0, 0), (0, 0.92, 0))
        s.cadre((L - 2.35, 1.25, 0.0), (0.72, 0, 0), (0, 0.92, 0), 0.06, 0xC9A24A, 0.045, OR)
    s.boite((1.75, 0.50, P - 0.24), (0.42, 1.0, 0.36), bois, style=BOIS, biseau=0.02)
    s.solide((1.75, 0.5, P - 0.24), (0.42, 1.0, 0.36))
    s.tour((1.75, 1.0, P - 0.24), [(0.0, 0.0), (0.055, 0.0), (0.085, 0.10), (0.045, 0.22), (0.055, 0.25), (0.0, 0.10)], 0x2A2A3A, 12, POTERIE)
    for k in range(7):
        a = 2.4 * k
        q = np.array([1.75 + 0.13 * math.cos(a) * (0.4 + 0.1 * k), 1.45 + 0.05 * (k % 3), P - 0.24 + 0.10 * math.sin(a) * (0.4 + 0.1 * k)])
        s.tube([(1.75, 1.20, P - 0.24), q], 0.005, 0x2E4A3A, 4)
        for j in range(5):
            b = math.tau * j / 5 + k
            s.boule(q + [0.020 * math.cos(b), 0.008 * (j % 2), 0.020 * math.sin(b)], (0.024, 0.026, 0.024), (0x33233A, 0x452A46)[j % 2], 7, 5, TISSU)
    coffre(s, 0.52, 0.75, 1.0, 0.56, 0.58, math.pi / 2, 0x4A2E3A)
    for k, (x, z) in enumerate(((0.52, 0.42), (0.55, 1.08), (4.95, 0.35), (5.25, 0.62), (0.45, 3.35), (2.6, P - 0.35))):
        bougeoir(s, x, 0.60 if k < 2 else 0.0, z, 0.10 + 0.28 * (k > 1), 0.16 + 0.06 * (k % 2), 2.4)
    for x, z in ((0.6, 0.9), (5.1, 0.6), (0.6, 3.4)):
        s.lampe((x, 0.95, z), 7.0, 0xFFAE58, 0.12, perso=0.25, portee=2.6)
    tapis(s, tx, tz, 3.7, 3.1, 0x4E2A5E, 0xC9A24A, franges=False)
    # Derrière le rideau : tout rose, une nappe à pois, un gaufrier, et la photo d'un chien en bonnet.
    rose, creme = 0xF6A8BE, 0xFFF1EC
    s.boite(((rx + L) / 2, h / 2, rz - 0.04), (L - rx, h, 0.08), nuit, style=PAPIER, sans="yYX", biseau=0.0, carte=True)
    s.solide(((rx + L) / 2, h / 2, rz - 0.04), (L - rx, h, 0.10))
    s.rect((L - 0.004, 0, rz), (0, 0, P - rz), (0, h, 0), rose, RAYURES)
    s.lots[-1]["n"][:] = (-1, 0, 0)
    s.lots[-1]["t"] = s.lots[-1]["t"][:, ::-1] if np.cross(s.lots[-1]["p"][1] - s.lots[-1]["p"][0], s.lots[-1]["p"][2] - s.lots[-1]["p"][0]) @ [-1, 0, 0] < 0 else s.lots[-1]["t"]
    s.rect((L, 0, P - 0.004), (-(L - rx), 0, 0), (0, h, 0), rose, RAYURES)
    s.rect((rx, 0, rz + 0.004), (L - rx, 0, 0), (0, h, 0), rose, RAYURES)
    s.rect((rx, h - 0.004, rz), (L - rx, 0, 0), (0, 0, P - rz), creme, UNI)
    s.rect((rx, 0.004, P), (L - rx, 0, 0), (0, 0, -(P - rz)), 0xF9DCE2, DAMIER)
    gx, gz = 6.95, 5.05
    s.nappe(lambda a, b: np.array([gx + (0.42 * min(1.0, b / 0.55) + (0.05 + 0.028 * math.sin(a * math.tau * 8)) * max(0.0, (b - 0.55) / 0.45)) * math.cos(a * math.tau), 0.735 - 0.34 * max(0.0, (b - 0.55) / 0.45), gz + (0.42 * min(1.0, b / 0.55) + (0.05 + 0.028 * math.sin(a * math.tau * 8)) * max(0.0, (b - 0.55) / 0.45)) * math.sin(a * math.tau)]), 44, 10, 0xFFFFFF, TISSU, carte=False)
    for k in range(30):                                    # les pois
        a, d = 2.4 * k, 0.40 * math.sqrt((k + 0.5) / 30)
        s.tour((gx + d * math.cos(a), 0.7355, gz + d * math.sin(a)), [(0.026, 0.0), (0.0, 0.0015)], 0xE8506E, 9)
    for k in range(22):
        a = math.tau * k / 22
        d = 0.446 + 0.028 * math.sin(a * 8) * 0.6
        s.tour((gx + d * math.cos(a), 0.56 + 0.07 * (k % 2), gz + d * math.sin(a)), [(0.025, 0.0), (0.0, 0.012)], 0xE8506E, 8, base=rot_y(-a) @ rot((0, 0, 1), -math.pi / 2 - 0.12))
    s.tube([(gx, 0.02, gz), (gx, 0.72, gz)], 0.035, creme, 8)
    s.colonne_solide(gx, 0.0, gz, 0.42, 0.74)
    with s.ici((gx - 0.08, 0.738, gz - 0.10), -0.7):       # le gaufrier, ouvert et fautif
        s.tour((0, 0, 0), [(0.0, 0.0), (0.12, 0.0), (0.13, 0.03), (0.125, 0.045), (0.0, 0.045)], 0x2E2E38, 18, METAL)
        s.tour((0, 0.085, -0.135), [(0.0, 0.0), (0.125, 0.0), (0.13, 0.03), (0.11, 0.045), (0.0, 0.05)], 0xE8506E, 18, METAL, base=rot((1, 0, 0), -1.15))
        for k in range(5):
            a = math.tau * k / 5
            s.boule((0.052 * math.cos(a), 0.050, 0.052 * math.sin(a)), (0.040, 0.014, 0.040), 0xE0A04A, 9, 5, PAIN)
        s.boule((0, 0.056, 0), (0.026, 0.014, 0.026), 0xF0C070, 8, 5, PAIN)
        s.boite((0, 0.03, 0.165), (0.045, 0.022, 0.09), 0x2E2E38)
    s.tour((gx + 0.20, 0.738, gz + 0.16), [(0.0, 0.0), (0.09, 0.0), (0.12, 0.014), (0.0, 0.012)], 0xBFE2DC, 16, POTERIE)
    for i in range(3):
        for k in range(5):
            a = math.tau * k / 5 + i * 0.5
            s.boule((gx + 0.20 + 0.040 * math.cos(a), 0.760 + 0.022 * i, gz + 0.16 + 0.040 * math.sin(a)), (0.032, 0.012, 0.032), (0xE0A04A, 0xD9943E)[i % 2], 8, 4, PAIN)
    bocal(s, gx + 0.02, 0.738, gz + 0.27, 0xB02A4A, 0.85, 0xE8506E)
    bocal(s, gx - 0.24, 0.738, gz + 0.14, 0xD98A2E, 0.8, 0xBFE2DC)
    for k in range(6):                                     # une guirlande de fanions
        x = rx + 0.30 + (L - rx - 0.45) * k / 5
        s.poly([(-0.10, 0.0), (0.0, -0.20), (0.10, 0.0)], (L - x + rx, 2.45 - 0.10 * math.sin(math.pi * k / 5), P - 0.05), (-1, 0, 0), (0, 1, 0), (0xFFF1EC, 0xE8506E, 0xBFE2DC, 0xF6D77A)[k % 4], TISSU, carte=False)
    s.tube([(rx + 0.15 + (L - rx - 0.2) * t, 2.46 - 0.10 * math.sin(math.pi * t), P - 0.04) for t in np.linspace(0, 1, 9)], 0.006, 0xE8506E, 4)
    with s.ici((L, 0, 0), -math.pi / 2):                   # x = le long du mur du fond (vers +z), z vers la salle
        s.dessin("chien", (gz - 0.32, 1.28, 0.022), (0.64, 0, 0), (0, 0.80, 0))
        s.cadre((gz - 0.32, 1.28, 0.004), (0.64, 0, 0), (0, 0.80, 0), 0.07, 0xF6D77A, 0.05, OR)
    s.coussin((6.15, 0.18, 5.75), (0.55, 0.36, 0.50), 0xE8506E, 0.0, TISSU, 3.0)
    s.lampe((6.75, 2.35, 4.85), 26.0, 0xFFE0D0, 0.14, perso=0.5, portee=3.2)
    s.boule((6.75, 2.52, 4.85), (0.16, 0.13, 0.16), 0xFFE9E0, 12, 8, LUMIERE)
    s.lots[-1]["vitre"] = True
    s.tube([(6.75, 2.62, 4.85), (6.75, h, 4.85)], 0.006, 0xE8506E, 4)
    for c in ("violette",):
        s.fiche["postes"][c + "@rideau"] = s.fiche["postes"][c + "@gaufres"] = place(5.35, 4.55, 3.0, 3.7, 0)
    s.fiche["gestes"] = {"manger": [gx - 0.4, 0.8, gz], "dormir": [1.05, 0.5, 4.75], "coffre": [0.95, 0.5, 0.75], "service": [6.95, 0.8, 1.0]}
    s.fiche["ami"] = [5.55, 0.0, 1.85, vers(5.55, 1.85, 3.0, 2.1), 0]
    s.fiche["postes"]["theodule@rideau"] = place(2.0, 2.55, 5.9, 4.7, 0)


def violette_rideau(s):
    """Le rideau très fermé, sa tringle, et ce qu'il cache mal."""
    rideau(s, (5.72, 3.76), (5.72, 6.18), 0.03, 2.88, 0x4E2A5E, 13, 0.055, VELOURS, ourlet=0xC9A24A, nv=9)
    s.tube([(5.68, 2.91, 3.74), (5.68, 2.91, 6.18)], 0.022, 0xC9A24A, 8, OR)
    for z in (3.76, 6.16):
        s.boule((5.68, 2.91, z), 0.036, 0xC9A24A, 9, 6, OR)
    s.lampe((3.35, 1.5, 3.65), 40.0, 0xFFB45E, 0.2)
    s.ciel((2.0, 1.8, 1.2), (0.7, 0, 0.7), 1.4, 1.6, 60.0)


# --- Achille : des livres du sol au plafond, et une chaise d'enfant au milieu -------------------------------------------------

def echelle(s, x, z, h, angle, bois=0x8A5E3A):
    """Une échelle de bibliothèque, appuyée en haut vers -z quand angle = 0."""
    with s.ici((x, 0, z), angle):
        for c in (-1, 1):
            s.tube([(0.22 * c, 0.02, 0.55), (0.20 * c, h, 0.0)], 0.026, bois, 7, BOIS)
        nb = int(h / 0.30)
        for k in range(1, nb):
            t = k / nb
            s.boite((0, h * t, 0.55 * (1 - t)), (0.42, 0.028, 0.09), clair(bois, 0.1), style=BOIS)
        for c in (-1, 1):
            s.tour((0.22 * c, 0.035, 0.55), [(0.035, -0.012), (0.035, 0.012), (0.0, 0.012)], 0x26262C, 10, base=rot((0, 0, 1), math.pi / 2))


def pile_de_livres(s, x, z, nb, graine=0, y=0.0):
    k = graine * 31
    for i in range(nb):
        y = livre(s, x + 0.03 * (alea(k + i) - 0.5), y, z + 0.03 * (alea(k + i + 9) - 0.5), 0.7 * (alea(k + i * 3) - 0.5), (0x7E2B33, 0x35567C, 0x3F6A54, 0xB9924C, 0x5C4268, 0x8A5A34)[int(alea(k + i * 7) * 6)], (0.17 + 0.05 * alea(k + i), 0.030 + 0.030 * alea(k + i * 2), 0.24 + 0.05 * alea(k + i * 5)))
    return y


def achille(s):
    L, P, h, milieu = 8.2, 6.6, 3.6, 2.3
    contour = [(0, 0), (L, 0), (L, P), (0, P)]
    mur, bois = 0x5E7A6E, 0x7A4E30
    coque(s, contour, h, mur, 0xA67446, 0xEFE4CC, PAPIER, CHEVRON, baies=[(2, L - 5.55, 0.95, 2.75, 1.10, 0)])
    s.fiche.update(milieu=milieu, soleil=[0.38, -0.66, -0.62], toujours_allume=True)
    s.soleil((0.30, -0.60, -0.66), 3.6, 0xFFE0AE)
    corniche(s, contour, h, 0.18, 0xE3D2AE)
    porte_maison(s, milieu, 0x3E6A54, 2.15, 0.95, clair(bois, 0.2))
    # Les livres : trois murs, sept rayons, et pas un titre en double.
    for x, z, l, le_long, v, g in ((2.45, 0.21, 4.5, True, 1, 1), (6.60, 0.21, 2.9, True, 1, 2), (2.55, P - 0.21, 4.2, True, -1, 3), (7.20, P - 0.21, 1.9, True, -1, 4), (0.21, 5.05, 2.7, False, 1, 5)):
        ici, ys, l2 = rayonnage(s, x, z, l, le_long, v, 3.30, 0.36, 8, bois)
        with ici():
            for n, y in enumerate(ys[:-1]):
                nb = max(1, int(round(l / 1.15)))
                for k in range(nb):
                    a = -l / 2 + 0.05 + (l - 0.06) * k / nb
                    rang_livres(s, a + 0.02, a + (l - 0.06) / nb - 0.05, y, ys[1] - ys[0] - 0.05, 0.22, 0.02, g * 40 + n * 7 + k * 3)
    with sur_mur(s, contour, 2):
        fenetre(s, L - 5.55, 0.95, 2.75, 1.10, 0, 0.26, 0x3E6A54, 0xE9DCC0, (2, 3), True, 80.0, 0xE4EEF8, decale=0.6)
        pile_de_livres(s, L - 5.35, 0.14, 4, 9, 0.95)
    echelle(s, 3.55, 0.92, 3.05, math.pi, 0x9A6E46)
    # Au mur du fond : le tableau noir, l'horloge, et le portrait, dont on a mesuré le nez. Trois fois.
    with sur_mur(s, contour, 1):
        s.rect((2.05, 1.05, 0.024), (2.30, 0, 0), (0, 1.30, 0), 0x2E4038, UNI)
        s.cadre((1.99, 0.99, 0.0), (2.42, 0, 0), (0, 1.42, 0), 0.07, 0x9A6E46, 0.05, BOIS)
        s.dessin("tableau", (2.05, 1.05, 0.030), (2.30, 0, 0), (0, 1.30, 0))
        s.boite((3.20, 0.965, 0.09), (2.2, 0.03, 0.12), 0x9A6E46, style=BOIS)
        for k in range(4):
            s.tube([(2.45 + 0.12 * k, 0.99, 0.10), (2.52 + 0.12 * k, 0.99, 0.11)], 0.008, (0xFBFAF4, 0xF6E3A8, 0xE8A0A8, 0xFBFAF4)[k], 5)
        s.boite((3.85, 1.0, 0.09), (0.16, 0.05, 0.07), 0x6A4A34, style=TISSU)
        s.dessin("portrait", (0.62, 1.12, 0.024), (0.92, 0, 0), (0, 1.22, 0))
        s.cadre((0.62, 1.12, 0.0), (0.92, 0, 0), (0, 1.22, 0), 0.10, 0xD9A94A, 0.07, OR)
        with s.ici((5.35, 2.35, 0.0)):
            horloge(s, 0.22, bois)
        s.dessin("frise", (4.62, 1.18, 0.02), (1.50, 0, 0), (0, 0.66, 0))
        s.cadre((4.62, 1.18, 0.0), (1.50, 0, 0), (0, 0.66, 0), 0.045, bois, 0.035, BOIS)
    # Le bureau du jury, sa lampe verte, les copies.
    bx, bz = 6.35, 3.30
    s.boite((bx, 0.735, bz), (0.85, 0.05, 2.60), 0x8A5230, style=BOIS, biseau=0.014)
    s.rect((bx - 0.33, 0.7625, bz + 1.0), (0.66, 0, 0), (0, 0, -2.0), 0x3E6A54, TISSU, carte=False)
    for c in (-1, 1):
        s.boite((bx, 0.355, bz + c * 0.95), (0.74, 0.71, 0.55), 0x7A4628, style=BOIS)
        for k in range(3):
            s.boite((bx + 0.378, 0.16 + 0.21 * k, bz + c * 0.95), (0.02, 0.18, 0.48), 0x8A5230, style=BOIS)
            s.boule((bx + 0.395, 0.16 + 0.21 * k, bz + c * 0.95), 0.016, LAITON, 7, 5, OR)
    s.boite((bx - 0.35, 0.40, bz), (0.03, 0.62, 1.40), 0x7A4628, style=BOIS)
    s.solide((bx, 0.38, bz), (0.85, 0.76, 2.60))
    s.tour((bx + 0.05, 0.763, bz - 0.95), [(0.0, 0.0), (0.075, 0.0), (0.07, 0.018), (0.014, 0.035), (0.012, 0.24), (0.0, 0.25)], LAITON, 14, OR)
    s.nappe(lambda a, b: np.array([bx + 0.05 + 0.075 * math.cos(math.pi * b), 1.00 + 0.075 * math.sin(math.pi * b), bz - 0.95 + 0.15 * (1 - 2 * a)]), 6, 8, 0x3E9A6A, UNI, carte=False)
    s.nappe(lambda a, b: np.array([bx + 0.05 + 0.070 * math.cos(math.pi * b), 0.998 + 0.070 * math.sin(math.pi * b), bz - 0.95 + 0.15 * (2 * a - 1)]), 6, 8, 0xFFF3CF, LUMIERE, carte=False, vitre=True)
    s.lampe((bx + 0.05, 0.98, bz - 0.95), 12.0, 0xFFE0A0, 0.07, perso=0.4, portee=3.0)
    for k in range(4):
        s.boite((bx - 0.08, 0.768 + 0.004 * k, bz + 0.02 * k), (0.21, 0.004, 0.30), 0xFBF6EA, angle=0.15 * (alea(k) - 0.5) + math.pi / 2, biseau=0.0)
    s.tour((bx + 0.12, 0.763, bz + 0.55), [(0.0, 0.0), (0.10, 0.0), (0.13, 0.012), (0.0, 0.010)], 0xF2EDE0, 16, POTERIE)     # les gâteaux de Monsieur Vélin
    for k in range(7):
        a = 2.4 * k
        s.tour((bx + 0.12 + 0.026 * math.sqrt(k) * math.cos(a), 0.776 + 0.014 * (k % 2), bz + 0.55 + 0.026 * math.sqrt(k) * math.sin(a)), [(0.0, 0.0), (0.028, 0.0), (0.028, 0.012), (0.0, 0.014)], (0xD9A25A, 0xB9763A)[k % 2], 9, PAIN)
    pile_de_livres(s, bx + 0.10, bz + 1.02, 5, 3, 0.763)
    for z in (bz - 0.85, bz, bz + 0.85):
        chaise_bistrot(s, bx + 0.82, z, 0.0, 0x5A3426, 0x3E6A54)
    # Au milieu : une chaise d'enfant.
    cx, cz = 3.75, 3.30
    for a in (-1, 1):
        for b in (-1, 1):
            s.boite((cx + 0.125 * a, 0.13, cz + 0.125 * b), (0.032, 0.26, 0.032), 0xD8574A, style=BOIS)
        s.boite((cx - 0.135, 0.40, cz + 0.125 * a), (0.030, 0.30, 0.030), 0xD8574A, style=BOIS)
    s.boite((cx, 0.265, cz), (0.31, 0.026, 0.31), 0xF2C83A, style=BOIS)
    s.boite((cx - 0.135, 0.50, cz), (0.022, 0.11, 0.28), 0xF2C83A, style=BOIS)
    # Le grand fauteuil, derrière lequel on délibère ; la mappemonde ; le trou, pour les livres du bas.
    fauteuil(s, 6.95, 5.35, math.pi + 0.75, 0x7E2B33, NOYER, 1.35)
    with s.ici((4.55, 0, 5.62)):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.20, 0.0), (0.18, 0.03), (0.03, 0.06), (0.025, 0.42), (0.0, 0.44)], bois, 14, BOIS)
        s.boule((0, 0.72, 0), 0.26, 0x6FA8C4, 20, 12)
        for k in range(9):
            e, a = 0.9 * (alea(k) - 0.45), 6.28 * alea(k + 4)
            d = np.array([math.cos(e) * math.cos(a), math.sin(e), math.cos(e) * math.sin(a)])
            s.boule(np.array([0, 0.72, 0]) + d * 0.245, 0.045 + 0.05 * alea(k + 8), 0xC9A05A, 9, 6)
        s.tube([(0.29 * math.cos(a), 0.72 + 0.29 * math.sin(a), 0) for a in np.linspace(-1.45, 1.45, 15)], 0.013, LAITON, 6, OR)
    s.colonne_solide(4.55, 0.0, 5.62, 0.27, 0.95)
    hx, hz = 1.55, 1.62
    s.boite((hx, 0.012, hz), (0.86, 0.024, 0.86), 0x2A1E1E, biseau=0.0)
    for a, b, l, p in ((0, -0.44, 0.96, 0.08), (0, 0.44, 0.96, 0.08), (-0.44, 0, 0.08, 0.80), (0.44, 0, 0.08, 0.80)):
        s.boite((hx + a, 0.022, hz + b), (l, 0.044, p), 0x9A6E46, style=BOIS)
    for k in range(9):
        s.boite((hx - 0.28 + 0.28 * (k % 3), 0.030 + 0.012 * alea(k), hz - 0.27 + 0.27 * (k // 3)), (0.23, 0.05, 0.17), (0x7E2B33, 0x35567C, 0x3F6A54, 0xB9924C, 0x5C4268)[k % 5], angle=0.5 * (alea(k + 2) - 0.5), biseau=0.0)
    for k, (x, z, n) in enumerate(((0.62, 3.45, 9), (2.45, 1.05, 6), (5.25, 1.05, 11), (5.55, 0.98, 5), (7.75, 1.30, 13), (3.55, 5.75, 7), (5.75, 5.95, 8), (2.75, 4.75, 4))):
        pile_de_livres(s, x, z, n, k + 20)
    # Le quinzième siècle, et le divan que l'on a rangé derrière.
    ici, ys, l2 = rayonnage(s, 2.05, 4.30, 2.0, True, -1, 1.55, 0.34, 4, 0x8A5E3A)
    with ici():
        for n, y in enumerate(ys[:-1]):
            rang_livres(s, -0.94, 0.94, y, 0.30, 0.22, 0.0, 300 + n)
        s.dessin("siecle", (-0.52, 1.585, 0.12), (1.04, 0, 0), (0, 0.16, 0))
        s.boite((0, 1.665, 0.112), (1.08, 0.18, 0.012), LAITON, style=OR)
    canape(s, 1.75, 5.05, 1.85, 0.0, 0x5C4268, NOYER)
    tapis(s, 3.75, 3.30, 2.6, 1.9, 0x8C3036, 0xE3C98E)
    for x, z in ((2.6, 2.2), (5.0, 4.4)):
        suspension(s, x, 2.62, z, h, 0x3E6A54, 0.27, 26.0, "globe", 0.45)
    s.fiche["postes"] = {
        "roi": [cx, 0.0, cz, vers(cx, cz, 6.0, cz), 1], "achille": place(bx + 0.78, bz, 0, bz), "clotilde": place(bx + 0.78, bz - 0.85, 3.5, 3.0), "libraire": place(bx + 0.78, bz + 0.85, 3.5, 3.3),
        "perrine": place(5.05, 4.95, 3.8, 3.4, 0), "achille@accueil": place(4.65, 2.35, 3.0, 2.3, 0), "perrine@aveu": place(5.55, 1.95, 7.0, 3.2, 0), "achille@aveu": place(5.05, 2.75, 5.4, 2.0, 0),
        "perrine@echelle": place(5.55, 1.95, 7.0, 3.2, 0), "achille@echelle": place(5.05, 2.75, 5.4, 2.0, 0),
        "roi@echelle": place(3.55, 1.45, 3.55, 0.0, 0), "clotilde@echelle": place(3.05, 1.75, 3.5, 0.0, 0), "libraire@echelle": place(4.05, 1.80, 3.6, 0.0, 0)}
    s.fiche["gestes"] = {"manger": [bx - 0.5, 0.8, bz + 0.6], "dormir": [1.75, 0.5, 5.35], "coffre": [hx, 0.2, hz], "service": [3.55, 1.0, 0.55]}
    s.fiche["ami"] = [5.35, 0.0, 2.35, vers(5.35, 2.35, 3.0, 2.3), 0]


# --- Barnabé : des matelas aux murs, des boîtes à œufs au plafond, et Marcelle dans le meilleur fauteuil ------------------------

def barnabe(s):
    L, P, h, milieu = 8.4, 6.0, 3.0, 2.0
    contour = [(0, 0), (L, 0), (L, P), (0, P)]
    fx = 5.35
    coque(s, contour, h, 0xD9C6A8, 0xB07E50, 0xB9B4C6, UNI, PARQUET, baies=[(2, L - fx, 0.90, 2.45, 1.50, 0)])
    s.fiche.update(milieu=milieu, soleil=[0.25, -0.60, -0.72], toujours_allume=True)
    s.soleil((0.22, -0.55, -0.78), 3.6, 0xFFE2B4)
    porte_maison(s, milieu, 0x3F6A9A, 2.10, 0.92, 0xF0E6D2)
    # Les matelas, debout, ficelés, un peu mous. Aucun ne vient du même lit.
    raies = (0x8FA8C8, 0xD9A0A0, 0xA8C09A, 0xE0C89A, 0xB8A4C8)
    k = 0
    for m, liste in ((0, [(0.62, 1.05), (1.72, 1.05), (2.82, 1.05), (3.92, 1.05), (5.02, 1.05), (6.12, 1.05), (7.28, 1.15)]), (1, [(0.62, 1.05), (1.72, 1.05), (2.86, 1.10), (4.02, 1.10), (5.22, 1.15)]),
                     (2, [(0.62, 1.05), (1.70, 1.0), (4.75, 1.05), (5.85, 1.05), (7.20, 1.20)]), (3, [(0.75, 1.20), (2.02, 1.15), (4.05, 0), (5.10, 1.15)])):
        with sur_mur(s, contour, m):
            for x, l in liste:
                if l <= 0:
                    continue
                k += 1
                c = raies[k % 5]
                s.coussin((x, 1.22 + 0.03 * alea(k), 0.10), (l, 2.10 + 0.08 * alea(k + 3), 0.20), c, n=9.0, nu=20, nv=10, style=RAYURES, base=rot((0, 0, 1), 0.02 * (alea(k + 5) - 0.5)))
                for y in (0.75, 1.70):
                    s.boite((x, y, 0.198), (l * 0.98, 0.030, 0.012), 0x8A5A34, style=TISSU, biseau=0.0)
                s.solide((x, 1.2, 0.09), (l, 2.3, 0.20))
    # Les boîtes à œufs : un plafond de bosses.
    s.nappe(lambda a, b: np.array([L * a, h - 0.035 - 0.030 * (math.sin(a * L / 0.42 * math.pi) * math.sin(b * P / 0.42 * math.pi)), P * b]), 80, 58, 0xC4BCC8, UNI, carte=False)
    # La fenêtre, et celle de Clotilde en face.
    with sur_mur(s, contour, 2):
        fenetre(s, L - fx, 0.90, 2.45, 1.50, 0, 0.24, 0xF0E6D2, 0xE9DCC0, (2, 1), True, 90.0, 0xE4EEF8, decale=300.0)
        for c in (0, 1):
            a = L - fx - 1.04 if c == 0 else L - fx + 0.62
            rideau(s, (a, 0.22), (a + 0.42, 0.22), 0.30, 2.66, 0xE9B84A, 4, 0.05, TISSU, embrasse=(1.2, c, 0.6), nv=9)
        s.tube([(L - fx - 1.12, 2.70, 0.24), (L - fx + 1.12, 2.70, 0.24)], 0.018, LAITON, 7, OR)
        pot_fleuri(s, L - fx + 0.42, 0.90, 0.08, "boule", 0xE86A8A, 0.8, graine=3)
    # Le meilleur fauteuil : un coussin, un plaid, et personne n'a le droit de s'y asseoir (barnabe_marcelle).
    mx, mz = 6.95, 1.35
    fauteuil(s, mx, mz, -0.75, 0xC8483E, NOYER, 1.18)
    s.fiche["marcelle"] = [mx, 0.0, mz, -0.75]
    s.nappe(lambda a, b: np.array([mx - 0.62 + 0.36 * a, 0.80 - 0.46 * abs(2 * a - 1) ** 1.5, mz + 0.05 + 0.52 * b + 0.10 * a]), 10, 6, 0x4A7A8E, DAMIER, carte=False, envers=True)
    # Les pupitres, la grosse caisse du palier, le gramophone, les disques.
    for k, (x, z, a) in enumerate(((3.35, 2.95, 2.5), (4.75, 3.55, 3.4), (5.75, 2.75, -2.1))):
        with s.ici((x, 0, z), a):
            for i in range(3):
                b = math.tau * i / 3 + 0.5
                s.tube([(0, 0.30, 0), (0.26 * math.cos(b), 0.01, 0.26 * math.sin(b))], 0.010, 0x2C2E36, 5, METAL)
            s.tube([(0, 0.25, 0), (0, 1.05, 0)], 0.011, 0x2C2E36, 6, METAL)
            b = rot((1, 0, 0), -0.42)
            s.boite((0, 1.16, 0), (0.46, 0.30, 0.010), 0x2C2E36, style=METAL, base=b, biseau=0.0)
            s.boite((0, 1.012, 0.085), (0.46, 0.012, 0.05), 0x2C2E36, style=METAL, biseau=0.0)
            for c in (-1, 1):
                s.boite((0.105 * c, 1.168, 0.010), (0.20, 0.27, 0.003), 0xFBF6EA, base=b, biseau=0.0)
            with s.ici((0, 1.168, 0.013), base=b):
                s.dessin("valse", (-0.205, -0.133, 0.002), (0.41, 0, 0), (0, 0.266, 0))
    with s.ici((1.15, 0, 4.95), 2.2):                      # la grosse caisse
        b = rot((1, 0, 0), math.pi / 2)
        s.tour((0, 0.42, -0.19), [(0.40, 0.0), (0.40, 0.38)], 0xC8483E, 26, BOIS, base=b)
        for y in (0.0, 0.38):
            s.tour((0, 0.42, -0.19 + y), [(0.405, -0.012), (0.420, 0.0), (0.405, 0.012)], LAITON, 26, OR, base=b)
        s.tour((0, 0.42, 0.192), [(0.40, 0.0), (0.0, 0.006)], 0xF6EFE0, 26, base=b)
        s.dessin("palier", (-0.26, 0.24, 0.200), (0.52, 0, 0), (0, 0.36, 0))
        for c in (-1, 1):
            s.boite((0.26 * c, 0.05, 0), (0.05, 0.10, 0.34), 0x6A4026, style=BOIS)
    s.colonne_solide(1.15, 0.0, 4.95, 0.40, 0.82)
    table_bois(s, (7.75, 0, 3.55), (0.62, 0.70, 0.95), 0x7A4E30, "tournes", True, 0.04)
    s.solide((7.75, 0.35, 3.55), (0.62, 0.70, 0.95))
    with s.ici((7.75, 0.70, 3.50), -math.pi / 2 - 0.4):    # le gramophone
        s.boite((0, 0.07, 0), (0.36, 0.14, 0.36), 0x8A5230, style=BOIS, biseau=0.014)
        s.tour((0, 0.14, 0), [(0.0, 0.0), (0.145, 0.0), (0.150, 0.010), (0.0, 0.012)], 0x26262C, 22)
        s.tour((0, 0.153, 0), [(0.045, 0.0), (0.0, 0.002)], 0xC8483E, 14)
        s.tube([(-0.02, 0.17, 0.05), (-0.10, 0.20, -0.02), (-0.15, 0.24, -0.10), (-0.13, 0.36, -0.17), (-0.05, 0.46, -0.14)], [0.012, 0.014, 0.018, 0.024, 0.034], LAITON, 9, OR)
        haut_ = _unit_(np.array([0.35, 0.50, 0.62]))
        s.tour((-0.05, 0.45, -0.14), [(0.034, 0.0), (0.050, 0.10), (0.090, 0.20), (0.165, 0.29), (0.235, 0.33)], LAITON, 18, OR, base=_dresser(haut_))
        s.tour((-0.05, 0.45, -0.14), [(0.230, 0.328), (0.160, 0.285), (0.085, 0.196), (0.045, 0.096), (0.0, 0.03)], fonce(LAITON, 0.25), 18, OR, base=_dresser(haut_))
    ici, ys, l = rayonnage(s, 7.98, 5.05, 1.35, False, -1, 1.05, 0.36, 2, 0x7A4E30)
    with ici():
        for n, y in enumerate(ys[:-1]):
            for i in range(34):
                a = -l / 2 + 0.03 + (l - 0.06) * i / 33
                s.boite((a, y + 0.16, 0.0), (0.024, 0.30, 0.30), (0xC8483E, 0x35567C, 0xE0B455, 0x3F6A54, 0x5C4268, 0xF0E2C8)[int(alea(i + n * 40) * 6)], biseau=0.0, sans="yz")
        s.dessin("neuvieme", (-0.30, 1.06, 0.02), (0.44, 0, 0), (0, 0.44, 0))
        s.boite((-0.08, 1.28, 0.012), (0.44, 0.44, 0.010), 0xF0E2C8, biseau=0.0)
    # Des chaises, le triangle sur son pied, une assiette de chips, le canapé où l'on dort mal.
    for x, z, a in ((4.05, 4.45, math.pi * 0.62), (3.05, 4.15, math.pi * 0.80)):
        chaise_bistrot(s, x, z, a, 0x5A3A28, 0xE0B455)
    canape(s, 1.55, 0.78, 1.85, 0.0, 0x4A7A8E, NOYER)
    gueridon(s, 2.95, 0.92, 0.28, 0.58, 0x9A6E46, 0x2C2E36, BOIS)
    s.tour((2.95, 0.583, 0.92), [(0.0, 0.0), (0.08, 0.0), (0.135, 0.05), (0.128, 0.055), (0.0, 0.02)], 0x5A8FA8, 16, POTERIE)
    for k in range(20):
        a = 2.4 * k
        s.boite((2.95 + 0.022 * math.sqrt(k) * math.cos(a), 0.625 + 0.008 * (k % 4), 0.92 + 0.022 * math.sqrt(k) * math.sin(a)), (0.045, 0.004, 0.038), (0xF2C860, 0xE9B848)[k % 2], base=rot((1, 0.4, 0.2), 0.7 * (alea(k) - 0.5)) @ rot_y(k), biseau=0.0)
    with s.ici((4.35, 0, 1.55), 0.0):                      # la potence du triangle (barnabe_triangle)
        s.tour((0, 0, 0), [(0.0, 0.0), (0.16, 0.0), (0.15, 0.02), (0.02, 0.04), (0.014, 0.06), (0.012, 1.35), (0.0, 1.36)], 0x2C2E36, 12, METAL)
        s.tube([(0, 1.34, 0), (0.06, 1.40, 0), (0.20, 1.40, 0)], 0.010, 0x2C2E36, 6, METAL)
    s.fiche["triangle"] = [4.55, 1.40, 1.55]
    with sur_mur(s, contour, 0):
        s.dessin("affiche", (2.98, 1.05, 0.215), (0.80, 0, 0), (0, 1.10, 0))
        s.rect((2.96, 1.03, 0.211), (0.84, 0, 0), (0, 1.14, 0), 0xF6EFE0, UNI, carte=False)
    with sur_mur(s, contour, 1):
        s.dessin("plaintes", (3.62, 1.02, 0.215), (0.78, 0, 0), (0, 1.06, 0))
        s.rect((3.60, 1.00, 0.211), (0.82, 0, 0), (0, 1.10, 0), 0xE9D5A6, UNI, carte=False)
    tapis(s, 4.35, 3.15, 3.4, 2.4, 0x8C3036, 0xE3C98E)
    tapis(s, 2.15, 1.95, 1.9, 1.0, 0x35567C, 0xE3C98E, 0.004)
    for x, z in ((2.7, 3.1), (5.9, 3.4)):
        suspension(s, x, 2.10, z, h - 0.06, 0xE0B455, 0.26, 26.0, "email", 0.5)
    s.boite((0.42, 0.24, 3.30), (0.50, 0.46, 0.90), 0x3A2A24, style=UNI, biseau=0.03)                     # l'étui de Marcelle : il sert de coffre
    for z in (3.02, 3.58):
        s.boite((0.675, 0.30, z), (0.012, 0.09, 0.06), LAITON, style=OR, biseau=0.0)
    s.solide((0.42, 0.25, 3.30), (0.52, 0.5, 0.92))
    s.fiche["postes"] = {
        "barnabe": place(5.55, 1.95, 3.6, 2.6, 0), "roi": place(4.05, 2.30, 5.2, 2.2, 0), "edith": place(3.05, 4.15, 5.0, 2.2), "igor": place(4.05, 4.45, 5.0, 2.2),
        "clotilde": place(fx + 0.85, 5.30, 4.6, 2.6, 0), "barnabe@pres": place(5.35, 3.35, 5.75, 5.1, 0), "clotilde@pres": place(5.75, 4.45, 5.3, 3.0, 0), "roi@pres": place(4.05, 2.30, 5.5, 3.9, 0)}
    s.fiche["gestes"] = {"manger": [2.95, 0.7, 1.15], "dormir": [1.55, 0.5, 1.15], "coffre": [0.72, 0.5, 3.30], "service": [7.35, 0.9, 3.5]}
    s.fiche["ami"] = [5.65, 0.0, 2.05, vers(5.65, 2.05, 3.0, 2.0), 0]


def _unit_(v):
    return v / np.linalg.norm(v)


def _dresser(d):
    """Le repère d'une pièce tournée dont l'axe (y) pointe vers `d`."""
    y = _unit_(np.asarray(d, float))
    x = _unit_(np.cross(y, [0.0, 0.0, 1.0] if abs(y[2]) < 0.9 else [1.0, 0.0, 0.0]))
    return np.stack([x, y, np.cross(x, y)], 1)


def barnabe_marcelle(s):
    """Marcelle, tuba. L'origine est au pied du fauteuil ; elle regarde vers +z, comme lui. Son coussin est à elle."""
    cuivre = 0xE8B040
    s.coussin((0.0, 0.62, 0.10), (0.50, 0.12, 0.46), 0xE86A8A, 0.0, TISSU, 3.0)
    o = np.array([0.02, 0.68, 0.06])
    axe = _dresser([0.10, 1.0, -0.22])
    s.tour(o + axe @ [0, 0.06, 0], [(0.05, 0.0), (0.085, 0.12), (0.105, 0.28), (0.125, 0.40), (0.175, 0.50), (0.255, 0.57), (0.275, 0.575), (0.262, 0.568)], cuivre, 24, OR, base=axe)
    s.tour(o + axe @ [0, 0.06, 0], [(0.255, 0.572), (0.170, 0.500), (0.115, 0.395), (0.0, 0.30)], fonce(cuivre, 0.35), 24, OR, base=axe)
    s.tube([o + axe @ np.array(q) for q in ((0.0, 0.10, 0.0), (0.0, 0.0, 0.0), (0.07, -0.02, 0.0), (0.16, 0.05, 0.0), (0.19, 0.20, 0.0), (0.18, 0.36, 0.0), (0.10, 0.42, 0.02), (0.02, 0.38, 0.10))], [0.056, 0.062, 0.058, 0.050, 0.044, 0.038, 0.032, 0.026], cuivre, 11, OR)
    s.tube([o + axe @ np.array(q) for q in ((0.02, 0.38, 0.10), (-0.06, 0.30, 0.13), (-0.08, 0.16, 0.13), (-0.02, 0.09, 0.12), (0.06, 0.12, 0.12), (0.08, 0.24, 0.13), (0.03, 0.32, 0.17), (-0.02, 0.36, 0.24))], [0.024, 0.022, 0.021, 0.020, 0.018, 0.016, 0.013, 0.011], cuivre, 9, OR)
    s.tour(o + axe @ [-0.02, 0.36, 0.24], [(0.010, 0.0), (0.014, 0.02), (0.026, 0.035), (0.020, 0.036), (0.0, 0.02)], ACIER, 10, METAL, base=_dresser(axe @ [-0.3, 0.25, 1.0]))
    for k in range(4):
        q = o + axe @ np.array([-0.045 + 0.034 * k, 0.13, 0.135])
        s.tube([q, q + axe @ [0, 0.17, 0]], 0.015, clair(cuivre, 0.15), 9, OR)
        s.tube([q + axe @ [0, 0.17, 0], q + axe @ [0, 0.215, 0]], 0.006, ACIER, 6, METAL)
        s.tour(q + axe @ [0, 0.212, 0], [(0.0, 0.0), (0.014, 0.0), (0.014, 0.008), (0.0, 0.010)], 0xF6EFE0, 9, base=axe)
    s.boule(o + axe @ [0.165, 0.45, 0.165], (0.050, 0.030, 0.018), 0xE86A8A, 9, 6, TISSU, base=axe)            # un nœud, parce que c'est Marcelle
    s.boule(o + axe @ [0.215, 0.47, 0.150], (0.034, 0.024, 0.016), 0xE86A8A, 8, 5, TISSU, base=axe @ rot((0, 0, 1), 0.7))
    s.lampe((-1.0, 1.6, 1.8), 40.0, 0xFFD9A0, 0.3)
    s.ciel((0.6, 1.6, 2.6), (0, -0.2, -1), 1.6, 1.4, 60.0)


def barnabe_triangle(s):
    """Le triangle, pendu à son fil : il tourne autour de l'origine."""
    s.tube([(0, 0, 0), (0, -0.10, 0)], 0.003, 0xE86A8A, 4)
    chemin = [(-0.012, -0.112), (-0.060, -0.200), (-0.120, -0.305), (-0.105, -0.322), (0.0, -0.322), (0.105, -0.322), (0.120, -0.305), (0.060, -0.200), (0.004, -0.098)]
    s.tube([(x, y, 0) for x, y in chemin], 0.0095, ACIER, 8, METAL)
    s.ciel((0.0, 0.4, 1.0), (0, -0.4, -1), 0.8, 0.8, 10.0)
    s.lampe((0.5, 0.3, 0.5), 4.0, 0xFFD9A0, 0.1)
