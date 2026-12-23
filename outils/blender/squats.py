"""Dix maisons abandonnées, vues du dedans : vides, un peu cassées, et chacune se souvient de ses anciens (donnees/squats.json).

Le roi les meuble lui-même (scripts/squats.gd, amenager.gd) : le milieu reste donc libre. La fiche dit au jeu où sont les
baies (« baies » : mur, début, fin, bas, haut, le long du mur), celles que des planches bouchent encore (« condamnees »),
et la curiosité de la maison (« curio » : où l'on se tient, vers où l'on regarde).
Le jour vient des fenêtres ; la nuit, il n'y a qu'un bout de bougie près de la porte : le reste, c'est au roi de le trouver."""
import math

import numpy as np

from atelier import *  # noqa: F401,F403
from demeures import feu, plafond_a_solives  # noqa: F401
from logis import porte_maison
from logis_ville import echelle  # noqa: F401
from meubles import *  # noqa: F401,F403

MUR_X0 = 3                                      # le mur de la rue : il va de z = P à z = 0


def maison(s, contour, h, mur, sol, plafond, style_mur, style_sol, porte_z, coul_porte, baies=(), dehors=(), style_plafond=UNI, bois=0xB9A888, force=70.0, soleil=(0.62, -0.55, 0.30), h_porte=2.15, creux=0.26, lampe=2.4, champs=False, **suite):
    """La coque, la porte, les fenêtres. `baies` : (mur, milieu, bas, haut, large, cintre, petits bois) ; celles de la rue
    ont des planches. `dehors` : les indices de celles que rien ne bouche."""
    P = max(z for _, z in contour)
    coque(s, contour, h, mur, sol, plafond, style_mur, style_sol, style_plafond, [b[:6] for b in baies], **suite)
    s.fiche.update(milieu=porte_z, soleil=[soleil[0], soleil[1], soleil[2]], toujours_allume=True)
    if h_porte:
        porte_maison(s, porte_z, coul_porte, h_porte, 0.95, clair(coul_porte, 0.25))
    s.fiche["baies"] = [[MUR_X0, round(P - porte_z - 0.62, 3), round(P - porte_z + 0.62, 3), 0.0, h_porte or 2.4]]
    s.fiche["condamnees"] = []
    for k, (m, milieu, bas, haut, large, cintre, petits) in enumerate(baies):
        with sur_mur(s, contour, m):
            fenetre(s, milieu, bas, haut, large, cintre, creux, bois, 0xDCD2BE, petits, bas > 0.2, force * large * (haut - bas) / 1.6, 0xE4ECF8, decale=(100.0 if champs else 0.6) + 0.77 * k)
        s.fiche["baies"].append([m, round(milieu - large / 2, 3), round(milieu + large / 2, 3), bas, haut])
        if m == MUR_X0 and k not in dehors:
            s.fiche["condamnees"].append([round(P - milieu, 3), bas, haut, large, creux])
    s.soleil(soleil, 3.4, 0xFFE2B4)
    # Le bout de bougie des anciens, dans une soucoupe, au pied du mur de la porte.
    z = porte_z + (0.95 if porte_z < P / 2 else -0.95)
    s.tour((0.24, 0.0, z), [(0.0, 0.0), (0.050, 0.0), (0.085, 0.014), (0.080, 0.018), (0.0, 0.008)], 0xDDE4E8, 14, POTERIE)
    s.tour((0.24, 0.008, z), [(0.030, 0.0), (0.026, 0.06), (0.022, 0.075), (0.0, 0.072)], 0xF6EEDC, 9)
    s.flamme((0.24, 0.11, z), 0.055)
    s.lampe((0.42, 0.34, z), lampe * 9.0, 0xFFC27A, 0.05, portee=9.0)
    s.lampe((contour[1][0] * 0.55, h * 0.72, P * 0.5), lampe * 3.2, 0x9AA8E0, 0.6, portee=10.0)      # la nuit bleue, qui passe par les fentes


def curio(s, x, z, cx, cz, y=1.2):
    """Où se tenir pour s'intéresser à la curiosité de la maison, et ce que l'on regarde."""
    s.fiche["curio"] = [round(x, 3), round(z, 3), round(cx, 3), round(y, 3), round(cz, 3)]


def tache(s, x, y, r, coul, style=UNI, graine=0, k=1.0, z=0.004):
    """Une plaque irrégulière à plat sur un mur (sur_mur) ou au sol (s.ici) : enduit tombé, humidité, lumière d'autrefois."""
    pts = []
    for i in range(15):
        a = math.tau * i / 15
        rr = r * (0.72 + 0.42 * alea(graine + i * 1.7))
        pts.append((x + rr * k * math.cos(a), y + rr * math.sin(a)))
    s.poly(pts, (0, 0, z), (1, 0, 0), (0, 1, 0), coul, style)
    s.colle()


def au_sol(s, x, z):
    """Le repère à plat par terre : x vers la droite, y vers -z, la face vers le haut."""
    return s.ici((x, 0, z), base=np.stack([[1, 0, 0], [0, 0, -1], [0, 1, 0]], 1))


def fissure(s, x, y, long, sens=-1.0, graine=0, coul=0x5A4A48):
    pts = [(x, y, 0.002)]
    for k in range(9):
        pts.append((pts[-1][0] + (0.35 + 0.65 * alea(graine + k)) * long * 0.085 * (1 if (k + graine) % 2 else -1), pts[-1][1] + sens * long / 9 * (0.6 + 0.8 * alea(graine + k + 30)), 0.002))
    s.tube(pts, [0.0050, 0.0055, 0.0045, 0.0050, 0.0040, 0.0040, 0.0030, 0.0025, 0.0020, 0.0010], coul, 3)


def fantome(s, x, y, l, h, coul):
    """Là où un cadre est resté trente ans : le papier est comme neuf, et il reste le clou."""
    s.rect((x - l / 2, y - h / 2, 0.003), (l, 0, 0), (0, h, 0), coul, PAPIER)
    s.colle()
    s.boule((x, y + h / 2 + 0.05, 0.010), (0.008, 0.008, 0.014), FER, 6, 4, METAL)


def papier_decolle(s, x, y, l, long, coul, envers=0xE9E0CC):
    """Un lé qui a pris sa liberté."""
    f = lambda a, b: np.array([x + l * a, y - long * b * (0.75 + 0.25 * math.cos(b * 2.4)), 0.006 + 0.26 * long * math.sin(b * 2.3) ** 1.5 * (0.7 + 0.3 * a)])
    s.nappe(f, 2, 9, envers, UNI, carte=False)
    s.nappe(lambda a, b: f(a, b) + [0, 0, -0.004], 2, 9, coul, PAPIER, carte=False, envers=True)


def gravats(s, x, z, r, nb=16, coul=0xD8CCB8, graine=0):
    for k in range(nb):
        a, d = alea(graine + k) * math.tau, r * math.sqrt(alea(graine + k + 40))
        t = 0.03 + 0.09 * alea(graine + k + 80) * (1.2 - d / r)
        s.boite((x + d * math.cos(a), t * 0.42, z + d * math.sin(a)), (t * 1.3, t * 0.8, t), (coul, 0xB4694A, fonce(coul, 0.14))[k % 3], base=rot_y(a * 3) @ rot((1, 0, 0), 0.4 * alea(k)), biseau=0.0)


def toile_d_araignee(s, coin, u, v, r=0.55):
    """Dans un angle, au plafond : quelqu'un habite ici depuis plus longtemps que le roi."""
    c, u, v = np.asarray(coin, float), np.asarray(u, float), np.asarray(v, float)
    p = lambda a, d: c + (u * math.cos(a) + v * math.sin(a)) * d + np.array([0, -0.32, 0]) * d
    for k in range(6):
        a = math.pi / 2 * k / 5
        s.tube([p(a, 0.02), p(a, r)], 0.0016, 0xF2F2F6, 3)
    for j in range(1, 5):
        d = r * j / 4.6
        s.tube([p(math.pi / 2 * k / 5, d * (1.0 if k % 2 == 0 else 0.93)) for k in range(6)], 0.0013, 0xF2F2F6, 3)


def fils_nus(s, x, y, z, k=1.0):
    """Le lustre est parti ; ses fils attendent."""
    s.tour((x, y, z), [(0.0, -0.030), (0.060, -0.022), (0.065, 0.0)], CREME, 14)
    for c, coul in ((-1, 0xC8483E), (1, 0x3E6A8C)):
        s.tube([(x + 0.012 * c, y - 0.02, z), (x + 0.020 * c, y - 0.16 * k, z + 0.01 * c), (x + 0.055 * c, y - 0.24 * k, z + 0.03)], 0.005, coul, 5)
        s.tube([(x + 0.055 * c, y - 0.24 * k, z + 0.03), (x + 0.072 * c, y - 0.262 * k, z + 0.035)], 0.003, 0xD98A3E, 4, METAL)


def rosace(s, x, y, z, r=0.62, coul=CREME):
    s.tour((x, y, z), [(0.0, -0.060), (r * 0.16, -0.050), (r * 0.24, -0.020), (r * 0.42, -0.034), (r * 0.50, -0.012), (r * 0.80, -0.022), (r * 0.92, -0.026), (r, 0.0)], coul, 28)
    for k in range(12):
        a = math.tau * k / 12
        s.boule((x + r * 0.65 * math.cos(a), y - 0.012, z + r * 0.65 * math.sin(a)), (0.10 * r / 0.62, 0.022, 0.05 * r / 0.62), clair(coul, 0.1), 8, 5, base=rot_y(-a))


def radiateur(s, x, z, l, angle=0.0, coul=0xE6E0D0, h=0.72):
    """Un vieux radiateur en fonte ; il regarde vers +z."""
    nb = int(l / 0.085)
    with s.ici((x, 0, z), angle):
        for k in range(nb):
            xx = -l / 2 + (k + 0.5) * l / nb
            s.coussin((xx, h / 2 + 0.07, 0.09), (l / nb * 0.86, h, 0.13), coul, 0.0, METAL, 5.0, 8, 6)
        for y in (0.16, h - 0.02):
            s.tube([(-l / 2, y, 0.09), (l / 2 + 0.10, y, 0.09)], 0.018, coul, 6, METAL)
        s.tube([(l / 2 + 0.10, h - 0.02, 0.09), (l / 2 + 0.10, 0.0, 0.09)], 0.014, coul, 6, METAL)
        s.solide((0, h / 2, 0.09), (l, h, 0.20))


def feuilles_mortes(s, x, z, r, nb=14, graine=0):
    for k in range(nb):
        a, d = alea(graine + k) * math.tau, r * alea(graine + k + 20)
        feuille(s, (x + d * math.cos(a), 0.012, z + d * math.sin(a)), (math.cos(a * 5), 0.18, math.sin(a * 5)), 0.10, 0.055, (0xC8843A, 0xA85A30, 0xD9B04A)[k % 3], 0.3)


# --- La Montée du château : un appartement bourgeois ----------------------------------------------------------------------

def montee(s):
    L, P, h = 7.6, 6.4, 3.35
    c = [(0, 0), (L, 0), (L, P), (0, P)]
    papier, neuf, marbre = 0xC4A8A0, 0xE6CFC2, 0xE4DDD8
    maison(s, c, h, papier, 0xA5764A, 0xF0E9DC, PAPIER, CHEVRON, 3.2, 0x7E8C88, [(3, 1.35, 0.42, 2.72, 1.20, 0, (2, 3)), (3, P - 1.35, 0.42, 2.72, 1.20, 0, (2, 3))], bois=0xE8E0D0)
    corniche(s, c, h, 0.24, 0xF2EBDD)
    plinthe(s, c, 0.20, 0xE8DECB, (3, P - 3.2 - 0.62, P - 3.2 + 0.62))
    rosace(s, 3.8, h, 3.2, 0.68, 0xF4EEE2)
    fils_nus(s, 3.8, h - 0.06, 3.2)
    s.poly([(L * 0.72 + 0.9 * math.cos(a) * (0.7 + 0.4 * alea(int(a * 9))), 1.3 + 0.7 * math.sin(a) * (0.8 + 0.3 * alea(int(a * 7)))) for a in np.linspace(0, math.tau, 17)[:-1]], (0, h - 0.004, 0), (1, 0, 0), (0, 0, 1), 0xDCC9A8, UNI)
    s.colle()                                    # le voisin du dessus et sa baignoire
    with sur_mur(s, c, 0):                       # trois tableaux partis, un lé qui s'en va, un trou dans l'enduit
        fantome(s, 1.55, 1.75, 0.72, 0.96, neuf)
        fantome(s, 3.05, 1.95, 1.05, 0.70, neuf)
        fantome(s, 4.35, 1.62, 0.50, 0.62, neuf)
        papier_decolle(s, 5.35, 3.05, 0.52, 1.35, papier)
        s.rect((5.35, 1.8, 0.002), (0.52, 0, 0), (0, 1.26, 0), 0xE4DACA, UNI)
        s.colle()
        tache(s, 6.75, 0.62, 0.42, 0xB4694A, BRIQUE, 3)
        fissure(s, 6.55, 1.0, 1.5, 1.0, 5)
    with sur_mur(s, c, 1):
        for a, l in ((0.35, 1.25), (1.85, 2.70), (4.80, 1.25)):
            s.cadre((a, 0.55, 0.002), (l, 0, 0), (0, 2.30, 0), 0.05, 0xE8DECB, 0.022, UNI)
        s.rect((2.45, 0.95, 0.004), (1.5, 0, 0), (0, 1.62, 0), neuf, PAPIER)
        s.colle()                                # une armoire est restée là un siècle
        fissure(s, 5.95, 3.2, 1.3, -1.0, 9)
    # La cheminée de marbre, son trumeau aveugle, et la suie de trois générations.
    cx = 4.3
    with sur_mur(s, c, 2):
        x = L - cx
        s.boite((x, 1.95, 0.02), (1.34, 1.55, 0.05), 0xE8DECB, style=UNI)
        s.cadre((x - 0.55, 1.28, 0.046), (1.10, 0, 0), (0, 1.32, 0), 0.07, 0xD9B45E, 0.035, OR)
        s.rect((x - 0.53, 1.30, 0.047), (1.06, 0, 0), (0, 1.28, 0), 0x9A8E86, UNI)
        for d in (-1, 1):
            s.boite((x + d * 0.66, 0.50, 0.14), (0.20, 1.00, 0.28), marbre, style=MARBRE)
            s.tour((x + d * 0.66, 0.78, 0.29), [(0.055, 0.0), (0.040, 0.03), (0.050, 0.14), (0.070, 0.18)], marbre, 10, MARBRE)
        s.boite((x, 0.93, 0.13), (1.14, 0.20, 0.24), marbre, style=MARBRE)
        s.boite((x, 1.075, 0.17), (1.68, 0.055, 0.38), clair(marbre, 0.2), style=MARBRE, biseau=0.012)
        s.rect((x - 0.56, 0.0, 0.012), (1.12, 0, 0), (0, 0.84, 0), 0x2A2226, UNI)
        s.boite((x, 0.02, 0.42), (1.62, 0.04, 0.42), 0x4A4A52, style=MARBRE)
        s.solide((x, 0.55, 0.16), (1.60, 1.10, 0.34))
        for k in range(3):                       # une bûche, et de vieux journaux
            s.tube([(x - 0.34 + 0.05 * k, 0.09 + 0.07 * (k == 2), 0.10 + 0.07 * (k % 2)), (x + 0.32, 0.09 + 0.08 * (k == 2), 0.09 + 0.07 * (k % 2))], 0.048, (0x5A3E2C, 0x6E4C34, 0x4A3426)[k], 8, BOIS)
    s.fiche["foyer"] = [round(cx, 3), 0.12, round(P - 0.10, 3), 0.55]
    radiateur(s, 6.55, 0.02, 0.95)
    toile_d_araignee(s, (L - 0.02, h - 0.20, 0.02), (-1, 0, 0), (0, 0, 1), 0.7)
    gravats(s, 6.75, 0.55, 0.30, 12, graine=2)
    curio(s, cx, P - 1.15, cx, P, 0.6)


# --- Saint-Serge : le local des Rillauds Électriques -----------------------------------------------------------------------

def nord(s):
    L, P, h = 7.0, 5.8, 2.75
    c = [(0, 0), (L, 0), (L, P), (0, P)]
    beton, oeufs = 0x8E8C96, (0xC9B48E, 0xBCA680, 0xD3C09A)
    maison(s, c, h, beton, 0x7A7682, 0x8A8892, UNI, UNI, 1.7, 0xB8443A, [(3, P - 3.95, 1.05, 2.20, 1.70, 0, (3, 1)), (1, 4.4, 1.75, 2.40, 1.30, 0, (2, 1))], bois=0x5A5E6A, force=85.0)

    def plaque(x, y, t, k, cote=0.60, n=6):      # une plaque de boîtes à œufs : n × n bosses
        p, nn, tri = [], [], []
        pas, coul = cote / n, oeufs[k % 3]
        for i in range(n):
            for j in range(n):
                x0, y0 = x + i * pas, y + j * pas
                haut_ = 0.045 if (i + j) % 2 else 0.018
                q = np.array([(x0, y0, 0.012), (x0 + pas, y0, 0.012), (x0 + pas, y0 + pas, 0.012), (x0, y0 + pas, 0.012), (x0 + pas / 2, y0 + pas / 2, 0.012 + haut_)])
                for a in range(4):
                    b = (a + 1) % 4
                    nrm = np.cross(q[b] - q[a], q[4] - q[a])
                    b0 = len(p)
                    p += [q[a], q[b], q[4]]
                    nn += [nrm] * 3
                    tri.append([b0, b0 + 1, b0 + 2])
        s.lot(p, nn, tri, coul, None, UNI)
    with sur_mur(s, c, 0):
        for i in range(11):
            for j in range(4):
                if (i, j) in ((2, 3), (7, 0), (8, 0), (10, 2)):
                    continue
                plaque(0.20 + 0.605 * i, 0.16 + 0.605 * j, 0, i * 3 + j)
        with s.ici((4.72, 0.30, 0.10), base=rot((0, 0, 1), 0.22) @ rot((1, 0, 0), -0.3)):      # celle-ci a démissionné
            plaque(-0.3, -0.3, 0, 1)
    with sur_mur(s, c, 1):
        for i in range(9):
            for j in range(2 if i > 5 else 4):
                if (i, j) != (1, 3) and not (i in (6, 7, 8) and j > 1):
                    plaque(0.18 + 0.605 * i, 0.16 + 0.605 * j, 0, i * 5 + j)
    # Le coin de la batterie : un tapis qui a tout entendu, la grosse caisse crevée, une cymbale tordue.
    tapis(s, 5.55, 4.45, 2.1, 1.9, 0x5A3A6A, 0xD9A84A)
    with s.ici((5.75, 0.36, 4.65), base=rot_y(-0.75) @ rot((1, 0, 0), math.pi / 2)):
        s.tour((0, -0.20, 0), [(0.33, 0.0), (0.345, 0.0), (0.345, 0.40), (0.33, 0.40)], 0xC8443A, 26, OR)
        s.tour((0, 0.18, 0), [(0.33, 0.0), (0.12, 0.004), (0.09, -0.02)], 0xF2ECDC, 26)
        s.tour((0, 0.16, 0), [(0.13, 0.0), (0.0, 0.0)], 0x2A2028, 16)
        s.tour((0, -0.19, 0), [(0.0, 0.0), (0.33, 0.0)], 0xE6DCC4, 26)
        for y in (-0.19, 0.17):
            s.tour((0, y, 0), [(0.345, 0.0), (0.36, 0.004), (0.36, 0.034), (0.345, 0.038)], CHENE, 26, BOIS)
    s.colonne_solide(5.75, 0, 4.65, 0.42, 0.75)
    for (x, z, hh, a) in ((5.05, 5.15, 1.15, 0.35), (6.35, 3.95, 0.95, -0.5)):
        for k in range(3):
            b = k * math.tau / 3 + x
            s.tube([(x, 0.34, z), (x + 0.24 * math.cos(b), 0.012, z + 0.24 * math.sin(b))], 0.009, ACIER, 5, METAL)
        s.tube([(x, 0.30, z), (x, hh, z)], 0.011, ACIER, 6, METAL)
        s.tour((x, hh, z), [(0.0, 0.028), (0.05, 0.020), (0.20, 0.0), (0.0, 0.010)], 0xD9B04A, 20, OR, base=rot((1, 0, 0), a))
        s.colonne_solide(x, 0, z, 0.14, hh)
    with s.ici((6.62, 0, 1.75), -math.pi / 2):    # l'ampli, qui a rendu l'âme au troisième rappel
        s.boite((0, 0.36, 0), (0.78, 0.70, 0.36), 0x2A2A32, biseau=0.02, solide=True)
        s.boite((0, 0.29, 0.182), (0.68, 0.46, 0.012), 0x5A5148, style=TISSU, biseau=0.004)
        s.boite((0, 0.61, 0.184), (0.68, 0.09, 0.012), 0xC9B48E, biseau=0.004)
        for k in range(6):
            s.tour((-0.26 + 0.09 * k, 0.61, 0.190), [(0.020, 0.0), (0.018, 0.016), (0.0, 0.018)], 0x2A2A32, 10, base=rot((1, 0, 0), math.pi / 2))
        s.ecriteau("RIP", (0.27, 0.61, 0.194), 0.0, 9, 0xB8443A)
    s.tube([(6.4, 0.02, 2.2), (5.6, 0.015, 2.6), (5.1, 0.015, 1.9), (4.3, 0.015, 2.3), (4.5, 0.015, 3.1), (5.2, 0.015, 3.5)], 0.010, 0x2A2A32, 5)      # le câble de trop
    with sur_mur(s, c, 2):                       # l'affiche de la tournée : une date, barrée
        s.boite((3.2, 1.55, 0.006), (0.74, 1.04, 0.006), 0xF2C94C, biseau=0.0)
        s.boite((3.2, 1.36, 0.010), (0.62, 0.42, 0.004), 0xB8443A, biseau=0.0)
        s.ecriteau("LES RILLAUDS\nÉLECTRIQUES", (3.2, 1.86, 0.014), 0.0, 17, 0x2A2028)
        s.ecriteau("tournée mondiale\nSaint-Serge", (3.2, 1.36, 0.016), 0.0, 12, 0xF6EEDC)
        s.boite((3.2, 1.33, 0.018), (0.66, 0.020, 0.004), 0x2A2028, base=rot((0, 0, 1), 0.12), biseau=0.0)
        tache(s, 5.6, 1.9, 0.5, 0x7C7A84, UNI, 4)
        fissure(s, 1.2, 2.6, 1.5, -1.0, 21, 0x5A5862)
    for k in range(3):                           # les gaines du plafond
        s.tube([(0.0, h - 0.10, 0.9 + 0.13 * k), (L, h - 0.10, 0.9 + 0.13 * k)], 0.035 - 0.008 * k, (0xB4B8C2, 0xC8744A, 0x9AA0AC)[k], 8, METAL)
    curio(s, 4.85, 3.85, 5.75, 4.65, 0.5)


# --- Place du Lycée : l'horloger -------------------------------------------------------------------------------------------

def place(s):
    L, P, h = 6.8, 5.4, 3.05
    c = [(0, 0), (L, 0), (L, P), (0, P)]
    mur, rond, bois = 0x5E8086, 0x84A8AC, 0x6E4630
    maison(s, c, h, mur, 0xE2DACA, 0xEDE6D6, UNI, DAMIER, 1.35, bois, [(3, P - 3.55, 0.75, 2.45, 2.30, 0, (3, 2))], bois=0xD9CDB4, force=80.0)
    corniche(s, c, h, 0.16, 0xE8DFCB)
    plinthe(s, c, 0.16, bois, (3, P - 1.35 - 0.62, P - 1.35 + 0.62))
    k = 0
    for m, long in ((0, L), (1, P), (2, L)):     # une pendule après l'autre : elles ont laissé leur ombre claire
        with sur_mur(s, c, m):
            x = 0.62
            while x < long - 0.45:
                for y in (1.32, 2.02, 2.58):
                    r = 0.15 + 0.13 * alea(k * 3.3)
                    if alea(k * 7.1) > 0.26 and not (m == 1 and 1.9 < x < 3.5):
                        s.poly([(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, math.tau, 25)[:-1]], (x + 0.10 * alea(k), y + 0.08 * alea(k + 5), 0.003), (1, 0, 0), (0, 1, 0), rond, UNI, carte=False)
                        s.colle()
                        s.boule((x + 0.10 * alea(k), y + 0.08 * alea(k + 5) + r + 0.03, 0.010), (0.007, 0.007, 0.014), LAITON, 6, 4, OR)
                    k += 1
                x += 0.62 + 0.12 * alea(k)
    with sur_mur(s, c, 1):                       # la dernière, et son grand balancier : elle a toujours raison deux fois par jour
        x = 2.7
        s.boite((x, 1.06, 0.13), (0.56, 1.60, 0.26), bois, style=BOIS)
        s.boite((x, 0.10, 0.14), (0.66, 0.20, 0.30), fonce(bois, 0.15), style=BOIS)
        s.boite((x, 2.12, 0.14), (0.64, 0.56, 0.30), bois, style=BOIS)
        s.extruder([(-0.36, 0.0), (0.36, 0.0), (0.30, 0.10), (0.10, 0.14), (0.0, 0.24), (-0.10, 0.14), (-0.30, 0.10)], (x, 2.40, 0.02), (1, 0, 0), (0, 1, 0), 0.26, fonce(bois, 0.1), BOIS, carte=False)
        with s.ici((x, 2.12, 0.292), base=rot((1, 0, 0), math.pi / 2)):
            s.tour((0, 0, 0), [(0.225, 0.004), (0.0, 0.004)], 0xF6F0DE, 30, UNI)
            s.tour((0, 0, 0), [(0.250, 0.0), (0.246, 0.020), (0.230, 0.024), (0.215, 0.004)], LAITON, 30, OR)
        for i in range(12):
            a = math.tau * i / 12
            s.boite((x + 0.175 * math.sin(a), 2.12 + 0.175 * math.cos(a), 0.299), (0.012, 0.034, 0.004), 0x2A2430, base=rot((0, 0, 1), -a), biseau=0.0)
        s.rect((x - 0.17, 0.42, 0.262), (0.34, 0, 0), (0, 1.25, 0), 0x2E2022, UNI)
        s.cadre((x - 0.17, 0.42, 0.262), (0.34, 0, 0), (0, 1.25, 0), 0.03, LAITON, 0.014, OR)
        s.solide((x, 1.2, 0.16), (0.68, 2.4, 0.34))
        s.fiche["pendule"] = [round(L - 0.302, 3), 2.12, round(x, 3), 0.75, 0.10]       # le cadran, et le balancier : le jeu les anime
    # L'établi, sous la vitrine : une loupe, des rouages, un réveil éventré.
    s.boite((0.42, 0.40, 4.75), (0.62, 0.80, 0.95), bois, style=BOIS, solide=True)
    s.boite((0.42, 0.825, 4.75), (0.70, 0.045, 1.03), clair(bois, 0.12), style=BOIS)
    for i in range(9):
        r = 0.022 + 0.035 * alea(i)
        s.tour((0.25 + 0.36 * alea(i + 3), 0.848, 4.38 + 0.74 * alea(i + 11)), [(0.0, 0.0), (r * 0.8, 0.0), (r, 0.002), (r, 0.007), (r * 0.8, 0.008), (0.0, 0.008)], (LAITON, ACIER, 0xC8744A)[i % 3], 12, OR if i % 3 == 0 else METAL)
    for i in range(12):                          # et le reste, par terre : une seconde perdue, dix de retrouvées
        a, r = alea(i + 60) * math.tau, 0.03 + 0.05 * alea(i + 90)
        s.tour((1.15 + 0.55 * math.cos(a) * alea(i + 5), 0.003, 4.5 + 0.55 * math.sin(a) * alea(i + 9)), [(0.0, 0.0), (r * 0.85, 0.0), (r, 0.002), (r, 0.006), (0.0, 0.007)], (LAITON, ACIER, 0xC8744A)[i % 3], 12, OR if i % 3 == 0 else METAL)
    with sur_mur(s, c, 2):
        tache(s, 1.4, 0.75, 0.40, 0xD2C2A6, UNI, 12)
        fissure(s, 4.9, 0.4, 1.0, 1.0, 14)
    fils_nus(s, 3.6, h, 2.8)
    toile_d_araignee(s, (L - 0.02, h - 0.12, P - 0.02), (-1, 0, 0), (0, 0, -1), 0.6)
    curio(s, L - 1.20, 2.7, L, 2.7, 1.7)


# --- La Doutre : la voyante -----------------------------------------------------------------------------------------------

def doutre(s):
    L, P, h = 6.4, 5.6, 2.95
    c = [(0, 0), (L - 1.1, 0), (L, 1.1), (L, P), (0, P)]
    violet, nuit_, or_ = 0x6A4A78, 0x2C2F62, 0xE8C25A
    coque_mur = 4                                # cinq côtés : celui de la rue est le dernier
    global MUR_X0
    MUR_X0, garde = coque_mur, MUR_X0
    maison(s, c, h, violet, 0x6A4E46, nuit_, PAPIER, PARQUET, 1.6, 0x3E4C7A, [(4, P - 4.0, 0.95, 2.25, 1.35, 0, (2, 2))], bois=0xC9A85A, force=95.0, lampe=3.0)
    MUR_X0 = garde
    for k in range(46):                          # le ciel qu'elle consultait
        x, z = 0.3 + (L - 0.6) * alea(k * 1.9 + 1), 0.3 + (P - 0.6) * alea(k * 2.7 + 5)
        if x - (L - 1.1) > z - 0.1:
            continue
        r = 0.022 + 0.05 * alea(k * 5.1) ** 2
        s.poly([(r * (1.0 if i % 2 == 0 else 0.40) * math.sin(math.pi * i / 5), r * (1.0 if i % 2 == 0 else 0.40) * math.cos(math.pi * i / 5)) for i in range(10)], (x, h - 0.004, z), (1, 0, 0), (0, 0, 1), or_, OR if k % 3 == 0 else LUMIERE, carte=False)
        s.colle()
    s.poly([(0.42 * math.cos(a), 0.42 * math.sin(a)) for a in np.linspace(-1.95, 1.95, 20)] + [(-0.155 + 0.415 * math.cos(a) + 0.17, 0.415 * math.sin(a)) for a in np.linspace(1.55, -1.55, 18)], (4.35, h - 0.005, 1.75), (1, 0, 0), (0, 0, 1), 0xF2DFA0, OR, carte=False)
    s.colle()
    corniche(s, c, h, 0.10, or_)
    plinthe(s, c, 0.14, 0x3A2630, (4, P - 1.6 - 0.62, P - 1.6 + 0.62))
    # Les tentures, à moitié décrochées : le grand rideau est tombé, la magie aussi.
    rideau(s, (2.0, 0.10), (3.7, 0.10), 0.05, 2.62, 0x8C2E4E, 8, 0.05, VELOURS, embrasse=None, ourlet=or_)
    rideau(s, (4.9, P - 0.10), (3.7, P - 0.10), 0.05, 2.62, 0x8C2E4E, 6, 0.05, VELOURS, embrasse=None, ourlet=or_)
    s.tube([(1.6, 2.66, 0.12), (4.1, 2.66, 0.12)], 0.018, or_, 7, OR)
    s.tube([(5.3, 2.66, P - 0.12), (2.6, 2.60, P - 0.12), (1.5, 2.12, P - 0.16)], 0.018, or_, 7, OR)
    s.nappe(lambda a, b: np.array([1.55 + 1.05 * a, 0.02 + 0.13 * math.sin(math.pi * b) ** 0.7 * (0.7 + 0.5 * math.sin(a * 11)), P - 0.10 - 0.52 * b]), 14, 6, 0x8C2E4E, VELOURS, carte=False)
    with sur_mur(s, c, 0):                       # une main ouverte, avec ses lignes : de vie, de chance, de tram
        with s.ici((0.98, 1.62, 0.004)):
            s.poly([(-0.26, -0.42), (0.26, -0.42), (0.30, 0.42), (-0.30, 0.42)], (0, 0, 0), (1, 0, 0), (0, 1, 0), 0xF0E0BC, UNI)
            s.poly([(-0.11, -0.30), (0.10, -0.30), (0.13, -0.05), (0.21, 0.02), (0.18, 0.07), (0.10, 0.02), (0.115, 0.22), (0.07, 0.23), (0.05, 0.05), (0.035, 0.29), (-0.015, 0.29), (-0.015, 0.05), (-0.055, 0.25), (-0.10, 0.24), (-0.075, 0.03), (-0.13, 0.16), (-0.165, 0.14), (-0.13, -0.08)], (0, 0, 0.003), (1, 0, 0), (0, 1, 0), 0x8C2E4E, UNI, carte=False)
            for pts in ([(-0.10, -0.02), (0.0, -0.06), (0.09, -0.02)], [(-0.10, -0.09), (0.02, -0.12), (0.09, -0.09)], [(-0.02, -0.04), (-0.05, -0.16), (-0.02, -0.28)]):
                s.tube([(a, b, 0.006) for a, b in pts], 0.004, 0xF0E0BC, 3)
    # Le guéridon et la boule. Éteinte. Elle l'avait prévu.
    bx, bz = L - 1.05, 2.95
    s.tour((bx, 0, bz), [(0.42, 0.0), (0.44, 0.02), (0.40, 0.30), (0.385, 0.68), (0.40, 0.72), (0.0, 0.735)], 0x4A3A7A, 26, VELOURS)
    s.tube([(bx + 0.425 * math.cos(a) * (1 + 0.02 * math.sin(9 * a)), 0.045, bz + 0.425 * math.sin(a) * (1 + 0.02 * math.sin(9 * a))) for a in np.linspace(0, math.tau, 41)[:-1]], 0.012, or_, 5, OR, True)
    s.tour((bx, 0.735, bz), [(0.0, 0.0), (0.095, 0.0), (0.10, 0.02), (0.065, 0.055), (0.075, 0.075)], or_, 16, OR)
    s.boule((bx, 0.915, bz), 0.135, 0x9AA4C8, 18, 11, GLACE)
    s.fiche["boule"] = [round(bx, 3), 0.915, round(bz, 3), 0.137]
    s.colonne_solide(bx, 0, bz, 0.43, 1.0)
    for k, (dx, dz, a) in enumerate(((0.22, 0.20, 0.4), (0.27, 0.05, -0.3), (0.10, 0.30, 1.1))):       # trois cartes : le Pendu, le Bus, le Retard
        s.boite((bx - dx, 0.742, bz + dz), (0.075, 0.003, 0.12), (0xF6EEDC, 0xE8C25A, 0xF6EEDC)[k], a, biseau=0.0)
        s.boite((bx - dx, 0.7445, bz + dz), (0.050, 0.002, 0.09), (0x8C2E4E, 0x2C2F62, 0x3E7A5A)[k], a, biseau=0.0)
    with s.ici((L - 0.55, 0, 0.55), -math.pi / 4):          # le rideau de perles de la petite pièce, au coin
        for k in range(17):
            x = -0.64 + 0.08 * k
            bas_ = 0.35 + 0.9 * alea(k * 3.7) if k % 4 == 1 else 0.10 + 0.05 * alea(k)
            nb = int((2.3 - bas_) / 0.115)
            for i in range(nb):
                s.boule((x + 0.006 * math.sin(i), 2.3 - 0.115 * (i + 0.5), 0.05), (0.014, 0.036, 0.014), (0xD9843A, 0x4AA8A0, 0xE8C25A, 0xC8507A)[(k + i // 4) % 4], 5, 3)
        s.tube([(-0.74, 2.33, 0.05), (0.74, 2.33, 0.05)], 0.018, or_, 6, OR)
        s.rect((-0.70, 0.02, 0.004), (1.40, 0, 0), (0, 2.30, 0), 0x1E1828, UNI)
    curio(s, bx - 1.05, bz, bx, bz, 0.9)


# --- Saint-Laud : le jardin d'hiver ----------------------------------------------------------------------------------------

def gare(s):
    L, P, h = 8.4, 6.6, 4.1
    c = [(0, 0), (L, 0), (L, P), (0, P)]
    vert, brique = 0x4E8A74, 0xE8E0D0
    maison(s, c, h, brique, 0xC98A62, None, BRIQUE, DAMIER, 3.3, vert, [(3, 1.45, 0.55, 2.75, 1.50, 2, (2, 3)), (3, P - 1.45, 0.55, 2.75, 1.50, 2, (2, 3)), (1, 1.6, 0.70, 3.00, 1.80, 2, (3, 3)), (1, P - 1.6, 0.70, 3.00, 1.80, 2, (3, 3)), (0, 5.9, 0.70, 3.00, 1.80, 2, (3, 3)), (2, L - 5.9, 0.70, 3.00, 1.80, 2, (3, 3))],
           bois=vert, force=52.0, soleil=(0.45, -0.80, 0.38), lampe=3.4)
    # La verrière : des fermes de fer, des vitres (presque toutes), et le ciel.
    s.poly(np.array(c), (0, h, 0), (1, 0, 0), (0, 0, 1), 0xCFE4F2, LUMIERE, carte=False)
    s.lots[-1]["ombre"] = False
    for k in range(8):
        x = L * k / 7
        s.boite((min(max(x, 0.05), L - 0.05), h - 0.06, P / 2), (0.07, 0.12, P), vert, style=METAL, biseau=0.0)
    for k in range(6):
        z = P * k / 5
        s.boite((L / 2, h - 0.04, min(max(z, 0.04), P - 0.04)), (L, 0.07, 0.05), vert, style=METAL, biseau=0.0)
    for x in (2.4, 4.8, 7.2):                    # les arcs
        s.tube([(x, h - 0.62 * abs(math.cos(math.pi * t)) ** 3 - 0.10, 0.03 + (P - 0.06) * t) for t in np.linspace(0, 1, 19)], 0.030, vert, 7, METAL)
        for z, d in ((0.05, 1), (P - 0.05, -1)):
            s.tube([(x, h - 0.75, z), (x, h - 0.45, z + 0.16 * d), (x, h - 0.30, z + 0.36 * d), (x, h - 0.42, z + 0.42 * d), (x, h - 0.46, z + 0.32 * d)], 0.013, vert, 6, METAL)
    s.ciel((L / 2, h - 0.16, P / 2), (0, -1, 0), L * 0.92, P * 0.92, 330.0, 0xDDEBFA)
    s.ciel((L / 2, h - 0.16, P / 2), (0, -1, 0), L * 0.92, P * 0.92, 5.0, 0x8C9CE0, LAMPES)
    with sur_mur(s, c, 0):
        tache(s, 2.2, 1.0, 0.7, 0xC27A56, BRIQUE, 8)
        tache(s, 3.7, 2.6, 0.5, 0xC27A56, BRIQUE, 31)
    with sur_mur(s, c, 2):
        tache(s, 6.4, 1.5, 0.65, 0xC27A56, BRIQUE, 18)
    # Le figuier : personne ne l'a planté, personne n'a osé le lui dire.
    fx, fz = 5.75, 3.30
    s.tour((fx, 0, fz), [(0.62, 0.0), (0.50, 0.030), (0.0, 0.035)], 0x8A6A4C, 16)
    for k in range(9):                           # les carreaux qu'il a soulevés
        a = math.tau * k / 9 + 0.2
        s.boite((fx + 0.70 * math.cos(a), 0.05, fz + 0.70 * math.sin(a)), (0.24, 0.022, 0.22), (0xC98A62, 0xE8DCC6)[k % 2], base=rot_y(-a) @ rot((0, 0, 1), 0.30 + 0.2 * alea(k)), biseau=0.0)
    tronc = [(fx, 0.0, fz), (fx - 0.06, 0.6, fz + 0.05), (fx + 0.04, 1.25, fz - 0.04), (fx, 1.75, fz)]
    s.tube(tronc, [0.19, 0.125, 0.105, 0.10], 0x9A8A76, 10, BOIS)
    tetes = []
    for k in range(7):
        a, e = k * 2.399, 0.62 + 0.42 * alea(k * 3)
        bout = np.array([fx + 1.25 * e * math.cos(a), 2.35 + 0.75 * alea(k * 7), fz + 1.25 * e * math.sin(a)])
        s.tube([(fx, 1.60 + 0.03 * k, fz), (fx + 0.45 * e * math.cos(a), 2.05, fz + 0.45 * e * math.sin(a)), bout], [0.075, 0.050, 0.022], 0x9A8A76, 7, BOIS)
        tetes.append(bout)
    for k in range(230):
        t = tetes[k % 7]
        u = np.array([alea(k * 1.3) - 0.5, (alea(k * 2.9) - 0.42) * 0.8, alea(k * 4.7) - 0.5]) * 1.35
        p = t + u
        p[1] = min(p[1], h - 0.35)
        d = u + [0, -0.25, 0]
        feuille(s, p, d, 0.26 + 0.12 * alea(k), 0.21, (0x4E8A3E, 0x629E48, 0x3E7638, 0x7AB450)[k % 4], 0.35)
    for k in range(9):
        t = tetes[k % 7] + np.array([0.5 * (alea(k + 3) - 0.5), -0.42, 0.5 * (alea(k + 8) - 0.5)])
        s.boule(t, (0.034, 0.042, 0.034), 0x6A3E6E, 8, 6)
    s.colonne_solide(fx, 0, fz, 0.24, 2.0)
    for k in range(48):                          # l'herbe, entre les carreaux
        x, z = 0.4 + (L - 0.8) * alea(k * 5 + 2), 0.4 + (P - 0.8) * alea(k * 3 + 1)
        x = round(x / 0.60) * 0.60 + 0.02
        if abs(z - 3.3) < 0.7 and x < 3.6:
            continue
        for i in range(4):
            feuille(s, (x, 0.0, z), (0.5 * (alea(i + k) - 0.5), 1.0, 0.5 * (alea(i + k + 7) - 0.5)), 0.13 + 0.09 * alea(k + i), 0.018, (0x6EA64A, 0x86BA58)[i % 2], 0.4)
    feuilles_mortes(s, 6.9, 1.0, 0.7, 14, 4)
    with s.ici((L - 0.30, 0, P / 2), -math.pi / 2):   # la jardinière de fonte, où ne poussent que des arrosoirs
        s.boite((0, 0.26, 0), (1.30, 0.44, 0.40), 0x5A8A7C, style=METAL, solide=True)
        s.boite((0, 0.47, 0), (1.18, 0.03, 0.30), 0x4A3428)
        s.tour((-0.32, 0.48, 0), [(0.0, 0.0), (0.085, 0.0), (0.085, 0.17), (0.075, 0.18), (0.0, 0.18)], 0x7E98A8, 14, METAL)
        s.tube([(-0.24, 0.52, 0), (-0.06, 0.64, 0)], [0.018, 0.012], 0x7E98A8, 7, METAL)
        s.tube([(-0.40, 0.64, 0), (-0.47, 0.60, 0), (-0.40, 0.51, 0)], 0.009, 0x7E98A8, 6, METAL)
    curio(s, fx - 1.15, fz, fx, fz, 1.8)


# --- La Madeleine : le salon de coiffure ------------------------------------------------------------------------------------

def madeleine(s):
    L, P, h = 7.2, 5.2, 2.85
    c = [(0, 0), (L, 0), (L, P), (0, P)]
    rose, creme_, menthe = 0xEBC4C0, 0xF4ECE0, 0x9CC8B8
    maison(s, c, h, creme_, 0xE8DCD4, 0xF4EEE6, UNI, DAMIER, 3.75, 0xD88A8E, [(3, P - 1.75, 0.70, 2.40, 2.40, 0, (2, 1))], bois=0xE8E4DE, force=70.0)
    for m, long in ((0, L), (2, L), (1, P)):     # la faïence rose jusqu'à la taille, il en manque
        with sur_mur(s, c, m):
            s.boite((long / 2, 0.60, 0.010), (long, 1.20, 0.020), rose, style=FAIENCE, biseau=0.0)
            s.boite((long / 2, 1.215, 0.014), (long, 0.035, 0.030), menthe, biseau=0.004)
            tache(s, long * (0.82, 0.20, 0.45)[m], 0.42, 0.26, 0xCFC4B4, UNI, 6 + m, z=0.0215)
    with sur_mur(s, c, 0):                       # trois miroirs, trois tablettes : trois clientes par heure, jadis
        for k in range(3):
            x = 2.35 + 1.45 * k
            s.poly([(0.44 * math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a)), 0.60 * math.copysign(abs(math.sin(a)) ** 0.6, math.sin(a))) for a in np.linspace(0, math.tau, 33)[:-1]], (x, 1.75, 0.026), (1, 0, 0), (0, 1, 0), 0xDCE6EC, GLACE)
            s.tube([(x + 0.44 * math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a)), 1.75 + 0.60 * math.copysign(abs(math.sin(a)) ** 0.6, math.sin(a)), 0.026) for a in np.linspace(0, math.tau, 33)[:-1]], 0.022, menthe, 7, UNI, True)
            s.boite((x, 1.02, 0.12), (0.92, 0.035, 0.24), 0xF6F2EC, style=MARBRE)
            for i in range(3):
                s.boule((x - 0.30 + 0.30 * i, 2.44, 0.035), 0.030, 0xFFE8B8 if (k, i) not in ((1, 1), (2, 0)) else 0x5A5450, 9, 6)
        s.tube([(3.55, 1.45, 0.030), (3.72, 1.72, 0.030), (3.62, 1.95, 0.030), (3.90, 2.30, 0.030)], 0.003, 0xF8FCFF, 3)      # sept ans de malheur, dont six de passés
        s.tour((2.10, 1.04, 0.12), [(0.030, 0.0), (0.034, 0.02), (0.030, 0.13), (0.012, 0.16), (0.012, 0.19), (0.0, 0.20)], 0xD86A8A, 11)
        s.tour((5.35, 1.04, 0.13), [(0.045, 0.0), (0.045, 0.11), (0.0, 0.11)], 0x8CC0D8, 12, UNI)
        for k in range(4):
            s.tube([(5.33 + 0.012 * k, 1.10, 0.13), (5.30 + 0.03 * k, 1.28, 0.12 + 0.01 * k)], 0.005, (0x2A2A32, 0xE8743A, 0xF2ECDC, 0x4A8AC0)[k], 4)
        s.solide((3.80, 0.9, 0.12), (3.9, 0.5, 0.26))
    for k in range(2):                           # les casques : deux coiffées pour l'éternité
        x, z = 6.55, 2.05 + 1.25 * k
        for i in range(4):
            a = math.tau * i / 4 + 0.6
            s.tube([(x, 0.09, z), (x + 0.26 * math.cos(a), 0.04, z + 0.26 * math.sin(a))], 0.014, 0xD8DDE4, 6, METAL)
            s.boule((x + 0.27 * math.cos(a), 0.025, z + 0.27 * math.sin(a)), 0.024, 0x2A2A32, 7, 5)
        s.tube([(x, 0.08, z), (x, 1.48, z)], 0.020, 0xD8DDE4, 8, METAL)
        s.tube([(x, 1.44, z), (x - 0.10, 1.58, z), (x - 0.24, 1.60, z)], 0.017, 0xD8DDE4, 7, METAL)
        t = 0.0 if k == 0 else 0.35
        s.tour((x - 0.30, 1.28 - 0.05 * k, z), [(0.215, 0.0), (0.225, 0.02), (0.215, 0.16), (0.150, 0.29), (0.050, 0.34), (0.0, 0.345)], (rose, menthe)[k], 22, POTERIE, base=rot((0, 0, 1), t))
        s.tour((x - 0.30, 1.28 - 0.05 * k, z), [(0.0, 0.26), (0.13, 0.24), (0.195, 0.14), (0.205, 0.0)], 0x5A5450, 22, UNI, base=rot((0, 0, 1), t))
        s.colonne_solide(x, 0, z, 0.24, 1.6)
    with s.ici((L - 0.40, 0, 4.55), -math.pi / 2):   # le bac à shampooing
        s.boite((0, 0.40, 0), (0.64, 0.80, 0.56), 0xF6F4F0, style=POTERIE, solide=True)
        s.nappe(lambda a, b: np.array([(0.24 - 0.10 * b) * math.cos(a * math.tau), 0.815 - 0.10 * math.sin(b * 1.5), (0.20 - 0.08 * b) * math.sin(a * math.tau)]), 20, 4, 0xDCE6EA, POTERIE, carte=False, envers=True)
        s.poly([(0.145 * math.cos(a), 0.125 * math.sin(a)) for a in np.linspace(0, math.tau, 19)[:-1]], (0, 0.812, 0), (0, 0, 1), (1, 0, 0), 0xC2D0D6, POTERIE, carte=False)
        s.tube([(0.0, 0.80, -0.24), (0.0, 1.02, -0.24), (0.0, 1.04, -0.14), (0.0, 0.99, -0.10)], 0.013, ACIER, 7, METAL)
    with sur_mur(s, c, 2):                       # la coupe du mois. De quel mois, c'est une autre question.
        s.boite((3.4, 1.85, 0.008), (0.66, 0.86, 0.008), 0xF2C8B8, biseau=0.0)
        s.boule((3.4, 1.80, 0.014), (0.115, 0.150, 0.006), 0xF0C8A4, 14, 6)
        for a, b, r in ((-0.15, 0.10, 0.13), (0.15, 0.10, 0.13), (0.0, 0.20, 0.17), (-0.20, -0.04, 0.09), (0.20, -0.04, 0.09), (-0.10, 0.24, 0.10), (0.11, 0.25, 0.10)):
            s.boule((3.4 + a, 1.80 + b, 0.018), (r, r * 0.9, 0.008), 0x8C4A2A, 11, 5)
        for d in (-1, 1):
            s.boule((3.4 + 0.045 * d, 1.80, 0.026), (0.016, 0.010, 0.003), 0x2A2430, 7, 4)
        s.boule((3.4, 1.725, 0.026), (0.030, 0.010, 0.003), 0xC8443A, 8, 4)
        s.ecriteau("LE CASQUE D'OR", (3.4, 1.50, 0.020), 0.0, 14, 0x8C2E4E)
        fissure(s, 5.6, 2.8, 1.2, -1.0, 40, 0xB4A89C)
    fils_nus(s, 3.7, h, 2.6)
    curio(s, 3.80, 1.05, 3.80, 0.0, 1.7)


# --- La Pyramide : le garage ------------------------------------------------------------------------------------------------

def pyramide(s):
    L, P, h = 9.4, 7.2, 4.0
    c = [(0, 0), (L, 0), (L, P), (0, P)]
    mur, ocre = 0xC9C6BC, 0xD9A23C
    maison(s, c, h, mur, 0x9A98A0, 0xB4B2AE, UNI, UNI, 1.35, 0x4E7A9A, [(3, P - 4.6, 0.0, 2.95, 3.20, 0, (4, 1)), (1, 1.6, 2.35, 3.35, 2.20, 0, (3, 1)), (1, P - 1.6, 2.35, 3.35, 2.20, 0, (3, 1))], bois=0x6E7480, force=48.0, lampe=4.0, champs=True)
    for m, long in ((0, L), (2, L), (1, P)):
        with sur_mur(s, c, m):
            s.rect((0, 0.0, 0.003), (long, 0, 0), (0, 1.15, 0), 0x7E98A8, UNI)
            s.rect((0, 1.15, 0.004), (long, 0, 0), (0, 0.07, 0), ocre, UNI)
            s.colle(-2)
    for k in range(4):                           # les poutrelles du toit
        x = 1.2 + 2.35 * k
        s.boite((x, h - 0.05, P / 2), (0.20, 0.03, P), 0xB8583E, style=METAL, biseau=0.0)
        s.boite((x, h - 0.16, P / 2), (0.03, 0.22, P), 0xB8583E, style=METAL, biseau=0.0)
        s.boite((x, h - 0.27, P / 2), (0.20, 0.03, P), 0xB8583E, style=METAL, biseau=0.0)
    for k in range(1, 4):                        # les joints de la dalle
        s.rect((L * k / 4 - 0.012, 0.002, P), (0.024, 0, 0), (0, 0, -P), 0x6E6C76, UNI)
        s.colle()
    s.rect((0, 0.002, P / 2 + 0.012), (L, 0, 0), (0, 0, -0.024), 0x6E6C76, UNI)
    s.colle()
    # La fosse, avec ses madriers dessus : un trou de vidange, pas une oubliette. Quoique.
    fx, fz, fl, fp = 6.35, 5.35, 2.9, 0.95
    for d in (-1, 1):
        s.boite((fx, 0.006, fz + d * (fp / 2 + 0.05)), (fl + 0.20, 0.012, 0.10), ocre, biseau=0.0)
        s.boite((fx + d * (fl / 2 + 0.05), 0.006, fz), (0.10, 0.012, fp + 0.2), ocre, biseau=0.0)
    s.rect((fx - fl / 2, 0.004, fz + fp / 2), (fl, 0, 0), (0, 0, -fp), 0x1E1C24, UNI)
    for k in range(9):
        if k == 6:
            continue
        s.boite((fx - fl / 2 + 0.17 + 0.32 * k, 0.026, fz), (0.27, 0.040, fp + 0.10), (0xB08A5A, 0xA07A4C, 0xBE9862)[k % 3], 0.02 * (alea(k) - 0.5), BOIS)
    for (x, z, r, g) in ((2.9, 4.9, 0.55, 2), (3.9, 3.0, 0.35, 9), (4.5, 6.4, 0.42, 15)):         # les taches d'huile
        with au_sol(s, x, z):
            tache(s, 0, 0, r, 0x4E4A54, UNI, g, 1.3)
    with sur_mur(s, c, 0):                       # le tableau d'outils : il ne reste que leurs contours
        s.boite((5.2, 1.85, 0.015), (2.5, 1.10, 0.03), 0xD8C49A, style=BOIS)
        ombre = 0x5A4A40
        for k in range(5):                       # cinq clés, de la plus grande à la perdue
            x, t = 4.25 + 0.20 * k, 1.0 - 0.12 * k
            s.extruder([(-0.022 * t, -0.26 * t), (0.022 * t, -0.26 * t), (0.022 * t, 0.16 * t), (0.055 * t, 0.20 * t), (0.050 * t, 0.29 * t), (0.020 * t, 0.23 * t), (-0.020 * t, 0.23 * t), (-0.050 * t, 0.29 * t), (-0.055 * t, 0.20 * t), (-0.022 * t, 0.16 * t)], (x, 1.85, 0.030), (1, 0, 0), (0, 1, 0), 0.002, ombre, carte=False)
        s.extruder([(-0.02, -0.32), (0.02, -0.32), (0.02, 0.18), (0.16, 0.18), (0.16, 0.27), (-0.12, 0.27), (-0.16, 0.22), (-0.10, 0.18), (-0.02, 0.18)], (5.48, 1.82, 0.030), (1, 0, 0), (0, 1, 0), 0.002, ombre, carte=False)
        s.extruder([(0.0, 0.0), (0.44, 0.06), (0.52, 0.02), (0.58, 0.10), (0.52, 0.20), (0.44, 0.16), (0.0, 0.12)], (5.80, 1.95, 0.030), (1, 0, 0), (0, 1, 0), 0.002, ombre, carte=False)
        s.extruder([(0.0, 0.0), (0.10, -0.06), (0.16, 0.02), (0.13, 0.13), (0.0, 0.16), (-0.12, 0.10), (-0.13, 0.0)], (6.02, 1.58, 0.030), (1, 0, 0), (0, 1, 0), 0.002, 0xB8443A, carte=False)      # la silhouette du sandwich du chef
        s.boite((5.2, 0.44, 0.33), (2.5, 0.88, 0.62), 0x5E7C94, style=METAL)
        s.boite((5.2, 0.905, 0.34), (2.62, 0.07, 0.70), 0x8A6242, style=BOIS)
        for k in range(4):
            s.boite((4.26 + 0.62 * k, 0.70, 0.648), (0.56, 0.20, 0.02), 0x7494AC, style=METAL)
            s.boite((4.26 + 0.62 * k, 0.70, 0.668), (0.18, 0.022, 0.022), ACIER, style=METAL)
        s.boite((6.25, 1.01, 0.34), (0.20, 0.14, 0.16), 0x4A6E8C, style=METAL)
        s.boite((6.25, 1.05, 0.47), (0.17, 0.09, 0.05), 0x4A6E8C, style=METAL)
        s.tube([(6.25, 1.0, 0.42), (6.25, 0.98, 0.60)], 0.012, ACIER, 6, METAL)
        s.solide((5.2, 0.46, 0.34), (2.6, 0.94, 0.70))
    for (x, z, nb) in ((8.75, 0.62, 5), (8.72, 1.38, 3)):          # les pneus : le dernier n'est jamais le dernier
        for k in range(nb):
            r = 0.33
            s.tour((x + 0.03 * (alea(k) - 0.5), 0.21 * k, z + 0.03 * (alea(k + 4) - 0.5)), [(0.19, 0.02), (0.27, 0.0), (r, 0.035), (r, 0.165), (0.27, 0.20), (0.19, 0.18), (0.18, 0.10), (0.19, 0.02)], 0x34343C, 22)
        s.colonne_solide(x, 0, z, 0.35, 0.21 * nb)
    with sur_mur(s, c, 2):
        s.boite((L - 7.9, 1.95, 0.02), (0.86, 1.12, 0.03), 0xF2ECDC, biseau=0.0)
        s.ecriteau("RÉPARATIONS\nRAPIDES : non\nBIEN FAITES : non\nPAS CHÈRES : non\n(choisir deux)", (L - 7.9, 1.95, 0.042), 0.0, 15, 0x3A3440)
        tache(s, 5.9, 2.6, 0.5, 0xAFACA4, UNI, 24)
    for k in range(2):                           # les néons, l'un éteint, l'autre qui n'en pense pas moins
        s.boite((3.4 + 3.2 * k, h - 0.46, 3.6), (1.30, 0.06, 0.16), 0xDDE0E4, style=METAL)
        s.tube([(2.82 + 3.2 * k, h - 0.52, 3.6), (3.98 + 3.2 * k, h - 0.52, 3.6)], 0.018, 0xE8EEF2, 7)
        for d in (-0.5, 0.5):
            s.tube([(3.4 + 3.2 * k + d, h - 0.44, 3.6), (3.4 + 3.2 * k + d, h - 0.03, 3.6)], 0.005, ACIER, 4, METAL)
    curio(s, 6.35, 4.20, 6.35, 5.35, 0.1)


# --- Marceau : la guinguette --------------------------------------------------------------------------------------------------

def marceau(s):
    L, P, h = 9.2, 7.0, 3.35
    c = [(0, 0), (L, 0), (L, P), (0, P)]
    vert, creme_, bois = 0x6E9E8C, 0xF2E6C8, 0x8A5E3A
    maison(s, c, h, creme_, 0xA87C4E, 0xEAE0CC, UNI, PARQUET, 3.5, 0x3E7A6A, [(3, 1.30, 0.80, 2.35, 1.45, 0, (3, 2)), (3, P - 1.30, 0.80, 2.35, 1.45, 0, (3, 2)), (0, 2.4, 0.95, 2.30, 1.40, 0, (2, 2))], bois=0x3E7A6A, force=72.0, lampe=3.6, champs=True)
    for m, long in ((0, L), (2, L), (1, P)):
        with sur_mur(s, c, m):
            nb = int(long / 0.115)
            s.rect((0, 0.0, 0.010), (long, 0, 0), (0, 1.0, 0), vert, UNI)
            for k in range(nb):
                s.boite(((k + 0.5) * long / nb, 0.50, 0.014), (0.010, 1.0, 0.010), fonce(vert, 0.22), biseau=0.0, sans="xXyYz")
            s.boite((long / 2, 1.02, 0.025), (long, 0.05, 0.05), fonce(vert, 0.1), style=BOIS)
    # La piste : une étoile de parquet usée par quarante ans de java.
    px, pz = 4.25, 3.5
    s.tour((px, 0.0, pz), [(1.72, 0.006), (0.0, 0.0065)], 0xC49A62, 40, PARQUET, carte=True)
    s.tour((px, 0.0, pz), [(1.86, 0.004), (1.70, 0.0075)], 0x6E4630, 40, BOIS)
    for k in range(8):
        a = math.tau * k / 8
        s.poly([(0.0, 0.0), (0.42, 0.16), (1.50, 0.0), (0.42, -0.16)], (px, 0.0085, pz), (math.cos(a), 0, -math.sin(a)), (-math.sin(a), 0, -math.cos(a)), (0x8A5230, 0xE0BC82)[k % 2], BOIS, carte=False)
    # Le comptoir, sec comme son nom.
    comptoir(s, 7.75, 3.5, 3.6, 0x3E7A6A, 0xC49A62, BOIS, BOIS, 1.06, 0.62, True, -1)
    with sur_mur(s, c, 1):
        for y in (1.50, 2.00):
            s.boite((P / 2, y, 0.13), (3.3, 0.04, 0.24), bois, style=BOIS)
            for d in (-1.45, 0.0, 1.45):
                s.boite((P / 2 + d, y - 0.08, 0.10), (0.04, 0.13, 0.16), fonce(bois, 0.15), style=BOIS)
        for k in range(9):                       # onze bouteilles, onze déceptions
            x = P / 2 - 1.45 + 0.36 * k
            if k in (3, 7):
                continue
            bouteille(s, x, 1.52 if k % 2 else 2.02, 0.13, (0x6E8C6A, 0x8CA8B4, 0xB4946A)[k % 3], 0.95)
        s.boite((P / 2, 2.62, 0.03), (2.3, 0.46, 0.05), 0x3E7A6A, style=BOIS)
        s.ecriteau("ICI ON DANSE\n(on dansait)", (P / 2, 2.62, 0.062), 0.0, 20, 0xF2E6C8)
        s.solide((P / 2, 1.75, 0.12), (3.3, 0.9, 0.26))
    with sur_mur(s, c, 2):                       # la Loire, peinte par un client qui n'avait pas de quoi payer
        x0, y0, lx, ly = 2.3, 1.18, 4.6, 1.55
        debut = len(s.lots)
        s.rect((x0, y0, 0.004), (lx, 0, 0), (0, ly, 0), 0xA8D0DC, UNI)
        s.poly([(0, 0.62)] + [(lx * t, 0.70 + 0.10 * math.sin(t * 9) + 0.05 * math.sin(t * 23)) for t in np.linspace(0, 1, 26)] + [(lx, 0.45), (0, 0.45)], (x0, y0, 0.006), (1, 0, 0), (0, 1, 0), 0x7AA06A, UNI)
        s.poly([(0, 0.0), (lx, 0.0), (lx, 0.50)] + [(lx * t, 0.50 + 0.03 * math.sin(t * 17)) for t in np.linspace(1, 0, 22)], (x0, y0, 0.008), (1, 0, 0), (0, 1, 0), 0x5E9AB4, UNI)
        s.poly([(0.6, 0.12), (1.5, 0.05), (2.6, 0.10), (2.2, 0.20), (1.1, 0.22)], (x0, y0, 0.010), (1, 0, 0), (0, 1, 0), 0xE8D49A, UNI, carte=False)
        for (x, k) in ((3.3, 1.0), (1.1, 0.62)):
            with s.ici((x0 + x, y0 + 0.30, 0.012)):
                s.poly([(-0.42 * k, 0.06 * k), (-0.34 * k, -0.05 * k), (0.34 * k, -0.05 * k), (0.46 * k, 0.09 * k)], (0, 0, 0), (1, 0, 0), (0, 1, 0), 0x5A3A2A, UNI, carte=False)
                s.poly([(-0.02 * k, 0.12 * k), (0.34 * k, 0.16 * k), (0.32 * k, 0.70 * k), (0.02 * k, 0.76 * k)], (0, 0, 0.002), (1, 0, 0), (0, 1, 0), 0xF6EEDC, UNI, carte=False)
                s.rect((-0.008, 0.04 * k, 0.003), (0.016, 0, 0), (0, 0.76 * k, 0), 0x5A3A2A, UNI, carte=False)
        s.poly([(0.16 * math.cos(a), 0.16 * math.sin(a)) for a in np.linspace(0, math.tau, 25)[:-1]], (x0 + 4.1, y0 + 1.22, 0.005), (1, 0, 0), (0, 1, 0), 0xF6D060, UNI, carte=False)
        s.colle(debut)
        s.cadre((x0, y0, 0.004), (lx, 0, 0), (0, ly, 0), 0.07, 0x3E7A6A, 0.03, BOIS)
        tache(s, x0 + 0.45, y0 + 1.25, 0.24, creme_, UNI, 50, z=0.012)
    for d in range(3):                           # les lampions d'un quatorze juillet lointain
        z0, z1 = 0.6 + 0.4 * d, P - 0.6 - 0.5 * d
        x = 2.2 + 1.9 * d
        f = lambda t: np.array([x, h - 0.12 - 0.42 * math.sin(math.pi * t), z0 + (z1 - z0) * t])
        s.tube([f(t) for t in np.linspace(0, 1, 17)], 0.006, 0x3A4440, 4)
        for k in range(8):
            p = f((k + 0.5) / 8)
            coul = (0xD8503E, 0xF2C94C, 0x5A9AC0, 0xF2ECDC, 0x7AB46A)[(k + d) % 5]
            if (k + d * 3) % 7 == 5:
                continue
            s.tour(p - [0, 0.24, 0], [(0.035, 0.0), (0.075, 0.03), (0.092, 0.09), (0.075, 0.15), (0.035, 0.18), (0.0, 0.182)], coul, 12, TISSU)
    s.boite((8.55, 0.10, 6.05), (1.30, 0.20, 1.70), bois, style=BOIS, solide=True)               # l'estrade de l'orchestre, qui tenait à deux
    curio(s, px - 0.2, pz, px + 1.0, pz, 0.2)


# --- Le quai des Ponts-de-Cé : la maison du marinier -------------------------------------------------------------------------

def quai(s):
    L, P, h = 7.8, 5.8, 3.45
    c = [(0, 0), (L, 0), (L, P), (0, P)]
    bleu, blanc, bois = 0x6E9AB4, 0xEDEBE0, 0x8A6242
    maison(s, c, h, blanc, 0xA88C68, 0xB8946A, UNI, PARQUET, 4.3, 0x2E5E8C, [(3, P - 1.75, 0.90, 2.20, 1.45, 0, (2, 2)), (1, 1.35, 1.35, 2.25, 0.90, 3, (1, 1))], style_plafond=BOIS, bois=0x2E5E8C, force=92.0, tourne=True, lampe=3.0, champs=True)
    for m, long in ((0, L), (2, L), (1, P)):     # des lames de bateau, peintes en bleu jusqu'à la dernière crue
        with sur_mur(s, c, m):
            for k in range(6):
                if m == 1 and k == 5:
                    continue
                s.boite((long / 2, 0.115 + 0.225 * k, 0.012), (long, 0.215, 0.024), mele(bleu, 0x8CB4C8, alea(k + m * 7)), style=BOIS, biseau=0.006, sans="xXz")
    with sur_mur(s, c, 0):                       # le mur des crues : la rivière signait à chaque visite
        for y, an in ((2.30, "1856"), (2.02, "1910"), (1.72, "1982"), (1.50, "1995")):
            s.tube([(2.55, y, 0.006), (3.0, y + 0.010, 0.006), (3.75, y - 0.006, 0.006)], 0.007, 0x2E5E8C, 4)
            s.ecriteau(an, (4.06, y + 0.01, 0.010), 0.0, 34, 0x2E5E8C)
        s.tube([(2.55, 0.62, 0.030), (3.75, 0.62, 0.030)], 0.006, 0xC8443A, 4)
        s.ecriteau("ce matin", (4.20, 0.62, 0.032), 0.0, 26, 0xC8443A)
        tache(s, 6.4, 2.2, 0.62, 0xD9CDB0, UNI, 61)
        tache(s, 6.2, 2.0, 0.30, 0xB4694A, BRIQUE, 62, z=0.006)
    # La barque au plafond : elle attend l'eau ; vu les traits, elle n'est pas folle.
    bx, bz, by = 4.4, 2.35, h - 0.30

    def coque_(a, b, e=0.0):                      # a : de la proue à la poupe ; b : d'un bord à l'autre
        t = 2 * a - 1
        larg = 0.52 * (1 - abs(t) ** 2.6) ** 0.7 + 0.02
        u = 2 * b - 1
        return np.array([bx + 1.95 * t, by - (0.40 + e) * (1 - abs(u) ** 2.4) * (0.55 + 0.45 * (1 - t * t)) - 0.05 + 0.10 * abs(t) ** 3 * -1, bz + (larg + e) * u])
    s.nappe(lambda a, b: coque_(a, b), 22, 10, 0x3E7A8C, BOIS, envers=False)
    s.tube([coque_(t, 0.0) for t in np.linspace(0, 1, 21)], 0.024, 0xF2ECDC, 6)
    s.tube([coque_(t, 1.0) for t in np.linspace(0, 1, 21)], 0.024, 0xF2ECDC, 6)
    s.tube([coque_(t, 0.5) - [0, 0.012, 0] for t in np.linspace(0, 1, 21)], 0.020, 0xC8443A, 6)
    s.ecriteau("Jeanne", (bx - 1.05, by - 0.17, bz + 0.52), 0.12, 24, 0xF2ECDC)
    for x in (bx - 1.2, bx + 1.2):
        s.tube([(x, h, bz - 0.55), (x, by - 0.10, bz - 0.50), (x, by - 0.42, bz - 0.20), (x, by - 0.44, bz + 0.20), (x, by - 0.10, bz + 0.50), (x, h, bz + 0.55)], 0.014, 0xD8C49A, 5)
    for k in range(5):
        s.boite((L * (k + 0.5) / 5, h - 0.07, P / 2), (0.14, 0.14, P), 0x7A5638, style=BOIS, biseau=0.01)
    with sur_mur(s, c, 2):                       # les bordes, croisées, et la bouée d'un bateau qui n'en avait pas
        x = L - 5.2
        for d in (-1, 1):
            with s.ici((x, 2.05, 0.05 + 0.02 * d), base=rot((0, 0, 1), d * 1.05)):
                s.tube([(0, -1.05, 0), (0, 0.62, 0)], 0.020, bois, 7, BOIS)
                s.extruder([(-0.045, 0.0), (0.045, 0.0), (0.085, 0.42), (0.0, 0.50), (-0.085, 0.42)], (0, 0.60, -0.010), (1, 0, 0), (0, 1, 0), 0.020, 0xC8443A, BOIS, carte=False, dos=True)
        s.tube([(x + 0.30 * math.cos(a), 2.05 + 0.30 * math.sin(a), 0.11) for a in np.linspace(0, math.tau, 29)[:-1]], 0.075, 0xF6F2E6, 9, UNI, True)
        for k in range(4):
            a = math.tau * (k + 0.5) / 4
            s.tube([(x + 0.30 * math.cos(a + e), 2.05 + 0.30 * math.sin(a + e), 0.11) for e in np.linspace(-0.28, 0.28, 6)], 0.079, 0xC8443A, 9)
        fissure(s, 5.9, 2.9, 0.9, -1.0, 71)
    with s.ici((L - 0.45, 0, 4.85), -0.7):         # l'ancre, et une glène de cordage
        s.tube([(0, 0.10, 0), (0, 1.02, -0.18)], 0.030, 0x4A4E5A, 8, METAL)
        s.tube([(-0.34, 0.34, -0.02), (-0.20, 0.12, 0.0), (0, 0.06, 0.02), (0.20, 0.12, 0.0), (0.34, 0.34, -0.02)], [0.010, 0.030, 0.036, 0.030, 0.010], 0x4A4E5A, 8, METAL)
        s.tube([(-0.24, 0.92, -0.16), (0.24, 0.92, -0.16)], 0.024, 0x7A5638, 7, BOIS)
        s.tube([(0.07 * math.cos(a), 1.09 + 0.07 * math.sin(a), -0.19) for a in np.linspace(0, math.tau, 13)[:-1]], 0.012, 0x4A4E5A, 6, METAL, True)
        s.colonne_solide(0, 0, 0, 0.30, 1.1)
    for k in range(4):
        r = 0.26 - 0.012 * k
        s.tube([(6.75 + r * math.cos(a), 0.030 + 0.045 * k, 0.65 + r * math.sin(a)) for a in np.linspace(0, math.tau, 21)[:-1]], 0.026, (0xD8C49A, 0xC9B284)[k % 2], 7, TISSU, True)
    s.colonne_solide(6.75, 0, 0.65, 0.29, 0.20)
    curio(s, 3.30, 1.10, 3.30, 0.0, 1.8)


# --- Mûrs-Érigné : la cuisine de ferme ---------------------------------------------------------------------------------------

def cholet(s):
    L, P, h = 8.0, 6.4, 3.05
    c = [(0, 0), (L, 0), (L, P), (0, P)]
    pierre_, chaux, bois = 0xC9BCA4, 0xE9DFCB, 0x6A4630
    trou = [(4.55, 1.55), (4.95, 1.35), (5.40, 1.50), (5.62, 1.95), (5.50, 2.45), (5.05, 2.62), (4.62, 2.40), (4.42, 1.95)]
    maison(s, c, h, [chaux, pierre_, chaux, chaux], 0xB4694A, None, [UNI, PIERRE, UNI, UNI], TOMETTES, 2.2, 0x7A9A6A, [(3, P - 4.6, 0.95, 2.05, 1.20, 0, (2, 2)), (3, P - 0.75, 1.20, 1.90, 0.60, 0, (1, 1))], bois=0x7A9A6A, force=95.0, lampe=3.2, murs_a_part=(0,), champs=True)
    plafond_a_solives(s, 0, L, 0, P, h, 2.65, bois=bois)
    with sur_mur(s, c, 0):                       # le trou : les courants d'air ont leur entrée à eux
        s.poly([(0, 0), (L, 0), (L, h), (0, h)], (0, 0, 0), (1, 0, 0), (0, 1, 0), chaux, UNI, [trou])
        nb = len(trou)
        for k in range(nb):
            a, b = trou[k], trou[(k + 1) % nb]
            s.rect((a[0], a[1], 0), (b[0] - a[0], b[1] - a[1], 0), (0, 0, -0.34), 0xB4A48A, PIERRE, carte=False)
        s.poly(trou, (0, 0, -0.33), (1, 0, 0), (0, 1, 0), 0xBFE0F6, LUMIERE, carte=False, ombre=False)
        s.poly([(4.30, 1.20), (5.80, 1.20), (5.80, 1.62), (5.45, 1.72), (5.10, 1.58), (4.80, 1.76), (4.45, 1.60)], (0, 0, -0.30), (1, 0, 0), (0, 1, 0), 0x8ABA68, LUMIERE, carte=False, ombre=False)
        s.ciel((5.02, 1.98, -0.16), (0, -0.1, 1), 0.95, 1.0, 90.0, 0xE8F2FF)
        for k in range(8):                       # les pierres qui tiennent encore, et celles qui ont fini
            a = trou[k]
            s.boite((a[0], a[1], -0.03), (0.20 + 0.08 * alea(k), 0.15, 0.16), (0xC9BCA4, 0xB8A88C)[k % 2], base=rot((0, 0, 1), alea(k) - 0.5), style=PIERRE, biseau=0.02)
        s.fiche["baies"].append([0, 4.35, 5.70, 1.30, 2.70])
        s.fiche["trou"] = [5.02, 1.98, 0.0, 0.62]
        tache(s, 1.6, 0.9, 0.55, pierre_, PIERRE, 81)
        tache(s, 7.2, 0.7, 0.45, pierre_, PIERRE, 83)
        for k in range(4):                       # le lierre est entré par là, sans frapper
            pts = [np.array([4.6 + 0.22 * k, 1.42 + 0.05 * k, 0.02])]
            for i in range(8):
                pts.append(pts[-1] + [0.13 * (alea(i + k * 9) - 0.42 - 0.12 * k), -0.11 * (1 if k % 2 else -0.4) - 0.02, 0.002])
            s.tube(pts, 0.006, 0x5E6A3A, 4)
            for i in range(26):
                q = pts[1 + i % (len(pts) - 1)] + np.array([0.10 * (alea(i * 3 + k) - 0.5), 0.12 * (alea(i * 5 + k) - 0.5), 0.0])
                a = alea(i * 7 + k * 3) * math.tau
                feuille(s, q, (0.8 * math.cos(a), 0.8 * math.sin(a) - 0.5, 0.35 + 0.5 * alea(i)), 0.060 + 0.045 * alea(i + k), 0.070, (0x5E9A4A, 0x74B058, 0x4E8440, 0x8ABF62)[(i + k) % 4], 0.2)
    # La grande cheminée et son four à pain.
    fz = 3.35
    with s.ici((L, 0, fz), -math.pi / 2):          # x le long du mur du fond, z vers la salle
        for d in (-1, 1):
            s.boite((d * 1.18, 0.80, 0.36), (0.34, 1.60, 0.72), pierre_, style=PIERRE, solide=True)
        s.boite((0, 1.74, 0.38), (2.90, 0.30, 0.80), bois, style=BOIS, biseau=0.02)
        s.extruder([(-1.36, 0.0), (1.36, 0.0), (1.02, 1.16), (-1.02, 1.16)], (0, 1.89, 0.0), (1, 0, 0), (0, 1, 0), 0.62, chaux, UNI)
        s.rect((-1.01, 0.0, 0.014), (2.02, 0, 0), (0, 1.60, 0), 0x3A302E, PIERRE)
        s.boite((0, 0.04, 0.42), (2.02, 0.08, 0.84), 0x8C8074, style=PIERRE)
        r = 0.33
        s.poly([(-r, 0.72)] + [(r, 0.72)] + [(r * math.cos(a), 0.98 + r * 0.9 * math.sin(a)) for a in np.linspace(0, math.pi, 13)], (0.42, 0, 0.018), (1, 0, 0), (0, 1, 0), 0x181216, UNI, carte=False)
        s.tube([(0.42 + (r + 0.05) * math.cos(a), 0.98 + (r + 0.05) * 0.9 * math.sin(a), 0.03) for a in np.linspace(0, math.pi, 13)], 0.055, 0xB4694A, 6, BRIQUE)
        s.boite((0.42, 0.68, 0.10), (0.86, 0.07, 0.24), 0xB8A88C, style=PIERRE)
        s.tube([(-0.55, 1.58, 0.30), (-0.55, 0.92, 0.30)], 0.010, FER, 5, METAL)
        s.tour((-0.55, 0.52, 0.30), [(0.0, 0.0), (0.15, 0.02), (0.20, 0.10), (0.20, 0.26), (0.215, 0.29), (0.19, 0.29), (0.0, 0.24)], 0x2E2C34, 16, METAL)
        s.tube([(-0.55 + 0.20 * math.cos(a), 0.80 + 0.17 * math.sin(a), 0.30) for a in np.linspace(0, math.pi, 11)], 0.008, FER, 5, METAL)
        for k in range(3):
            pot = (-0.95, 0.10, 0.92)[k]
            s.tour((pot, 1.89, 0.52), [(0.0, 0.0), (0.055, 0.0), (0.075, 0.08), (0.050, 0.15), (0.058, 0.17), (0.0, 0.165)], (0x5A8FA8, 0xD9A84A, 0x9A5E3E)[k], 13, POTERIE)
        s.solide((0, 0.9, 0.12), (2.7, 1.8, 0.24))
        s.solide((0, 2.35, 0.36), (2.8, 1.2, 0.76))
    s.fiche["foyer"] = [round(L - 0.42, 3), 0.10, round(fz + 0.42, 3), 0.50]
    with sur_mur(s, c, 2):                       # l'évier de pierre, creusé par six générations de vaisselle
        x = L - 1.55
        s.boite((x, 0.78, 0.26), (1.25, 0.18, 0.52), 0xB8A88C, style=PIERRE, solide=True)
        s.rect((x - 0.50, 0.876, 0.46), (0.78, 0, 0), (0, 0, -0.36), 0x8C7E68, PIERRE)
        for d in (-1, 1):
            s.boite((x + d * 0.46, 0.35, 0.24), (0.22, 0.70, 0.42), pierre_, style=PIERRE)
        s.solide((x, 0.44, 0.26), (1.25, 0.88, 0.52))
        s.tour((x + 0.42, 0.87, 0.24), [(0.0, 0.0), (0.09, 0.0), (0.12, 0.12), (0.08, 0.22), (0.09, 0.25), (0.0, 0.24)], 0xD9CDB0, 14, POTERIE)
        fissure(s, 5.2, 2.5, 1.5, -1.0, 88)
        for k in range(5):                       # les patères : il reste un tablier
            s.tube([(4.1 + 0.26 * k, 1.75, 0.0), (4.1 + 0.26 * k, 1.75, 0.07), (4.1 + 0.26 * k, 1.79, 0.09)], 0.010, FER, 5, METAL)
        s.boite((4.62, 1.78, 0.010), (1.35, 0.10, 0.020), bois, style=BOIS)
        s.nappe(lambda a, b: np.array([4.36 + (0.09 + 0.20 * b ** 0.6) * (2 * a - 1), 1.72 - 0.78 * b, 0.075 + 0.030 * math.sin(a * 14) * b]), 12, 6, 0x5E7EA8, RAYURES, carte=False, envers=True)
    gravats(s, 5.05, 0.52, 0.50, 22, 0xC9BCA4, 33)
    feuilles_mortes(s, 4.6, 0.9, 0.7, 12, 12)
    toile_d_araignee(s, (0.02, h - 0.55, P - 0.02), (1, 0, 0), (0, 0, -1), 0.6)
    curio(s, L - 1.65, fz + 0.40, L, fz + 0.42, 0.9)


SALLES = {"squat_" + nom: (f, densite, dict(cible=cible, cible_lampes=lampes, ao_portee=1.2)) for nom, f, densite, cible, lampes in (
    ("montee", montee, 9.0, 0.44, 0.24), ("nord", nord, 10.0, 0.46, 0.24), ("place", place, 10.0, 0.44, 0.24), ("doutre", doutre, 10.0, 0.50, 0.30), ("gare", gare, 8.0, 0.56, 0.26),
    ("madeleine", madeleine, 10.0, 0.48, 0.24), ("pyramide", pyramide, 7.5, 0.42, 0.24), ("marceau", marceau, 8.0, 0.44, 0.24), ("quai", quai, 9.0, 0.44, 0.24), ("cholet", cholet, 9.0, 0.46, 0.24))}
