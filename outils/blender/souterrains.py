"""Les salles du dessous d'Angers : ce que l'on trouve au bout des galeries (le plan : outils/dessous/reseau.py).

Repère d'une salle : x vers le fond, y vers le haut, z vers la droite ; l'entrée est en (0, 0, 0). Ce qui est relevé et ce qui
est inventé est dit dans outils/dessous/SOURCES.md."""
import math

import numpy as np

from atelier import *  # noqa: F401,F403
from atelier import _grille, _unit
from meubles import *  # noqa: F401,F403
from galeries import *  # noqa: F401,F403
import reseau

BLEU_ROI, OR_ROI, POURPRE, HERMINE, OS, PLOMB = 0x2B3A7C, 0xE8B84A, 0x8E2A3E, 0xF3ECDC, 0xEADFC4, 0x7F8A9A


# --- De quoi bâtir ---------------------------------------------------------------------------------------------------------------------------

class durs:
    """Tout ce que l'on pose dedans se heurte : le sol, les murs, la voûte, les gros blocs."""

    def __init__(self, at):
        self.at = at

    def __enter__(self):
        self.n = len(self.at.lots)

    def __exit__(self, *_):
        for l in self.at.lots[self.n:]:
            l["dur"] = True


def bouche(sorte, milieu=0.0, nb=14):
    """Le contour d'une galerie, vu de face : [(z, y), …], de gauche à droite."""
    d, h1, h2, _, _ = reseau.SORTES[sorte]
    return [(milieu - d, 0.0)] + [(milieu + z, y) for z, y in arc(d, h1, h2, nb)] + [(milieu + d, 0.0)]


def mur_de_bout(at, x, sens, haut, portes, coul, style, pierre=C_TUFFEAU, uv0=(0.0, 0.0)):
    """Un mur en travers, à cette abscisse ; `sens` : +1 s'il regarde vers le fond. `haut` : son contour [(z, y), …] de gauche à
    droite, pieds compris. `portes` : [(milieu, sorte), …], de gauche à droite."""
    pts = list(haut)
    for m, sorte in reversed(portes):
        pts += bouche(sorte, m)[::-1]
    with durs(at):
        at.poly([(-sens * z, y) for z, y in pts], (x, 0, 0), (0, 0, -sens), (0, 1, 0), coul, style, uv0=uv0)
    for m, sorte in portes:
        claveaux(at, x, m, sorte, sens, pierre)


def claveaux(at, x, milieu, sorte, sens, pierre):
    """Le tour de pierre d'une bouche de galerie, sur un mur plat."""
    d, h1, h2, _, _ = reseau.SORTES[sorte]
    n = 4
    pts = np.array([(-d, h1 * k / n) for k in range(n)] + arc(d, h1, h2, 14) + [(d, h1 * (n - 1 - k) / n) for k in range(n)])
    tg = _unit(np.gradient(pts, axis=0))
    dehors = np.stack([-tg[:, 1], tg[:, 0]], 1)
    e = 0.055 * sens
    for k in range(len(pts) - 1):
        jambe = pts[k][1] < h1 - 0.01 or pts[k + 1][1] < h1 - 0.01
        large = (0.40 if k % 2 else 0.27) if jambe else (0.42 if k == len(pts) // 2 - 1 else 0.30)
        d0, d1 = (dehors[k], dehors[k + 1]) if not jambe else ((dehors[k] + dehors[k + 1]) / 2,) * 2
        a0, a1, b0, b1 = pts[k], pts[k + 1], pts[k] + d0 * large, pts[k + 1] + d1 * large
        teinte = mele(pierre, fonce(pierre, 0.16), alea(k * 2.7 + x))
        sur = lambda q, ee: (x + ee, q[1], milieu + q[0])
        for p, vers in (([sur(a0, e), sur(a1, e), sur(b1, e), sur(b0, e)], (sens, 0, 0)),
                        ([sur(a0, 0), sur(a1, 0), sur(a1, e), sur(a0, e)], (0, -dehors[k][1], -dehors[k][0])),
                        ([sur(b0, 0), sur(b1, 0), sur(b1, e), sur(b0, e)], (0, dehors[k][1], dehors[k][0]))):
            p, vers = np.array(p), np.array(vers, float)
            t = [[0, 1, 2], [0, 2, 3]]
            if np.cross(p[1] - p[0], p[2] - p[0]) @ vers < 0:
                t = [z[::-1] for z in t]
            at.lot(p, np.tile(vers, (4, 1)), t, teinte, [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], UNI)


def murs_droits(at, x0, x1, z0, z1, h, coul, style, sol=None, gauche=True, droite=True):
    with durs(at):
        if gauche:
            at.rect((x0, 0, z0), (x1 - x0, 0, 0), (0, h, 0), coul, style)
        if droite:
            at.rect((x1, 0, z1), (x0 - x1, 0, 0), (0, h, 0), coul, style)
        if sol:
            at.rect((x0, 0, z0), (0, 0, z1 - z0), (x1 - x0, 0, 0), *sol, carte=True)


def berceau(at, x0, x1, z0, z1, h1, h2, coul, style, nb=16):
    zc, d = (z0 + z1) / 2, (z1 - z0) / 2
    long = math.pi * math.sqrt((d * d + (h2 - h1) ** 2) / 2)
    with durs(at):
        at.nappe(lambda s, t: (x0 + (x1 - x0) * t, h1 + (h2 - h1) * math.sin(math.pi * s), zc - d * math.cos(math.pi * s)), nb, 1, coul, style, envers=True,
                 taille=(long, x1 - x0), uv=lambda s, t: (x0 + (x1 - x0) * t, h1 + long * s), carte=True)


def profil_voute(z0, z1, h1, h2, nb=16):
    zc, d = (z0 + z1) / 2, (z1 - z0) / 2
    return [(z0, 0.0)] + [(zc + a, b) for a, b in arc(d, h1, h2, nb)] + [(z1, 0.0)]


def salle_voutee(at, l, z0, z1, h1, h2, mur, sol, voute=None, avant=(), fond=(), pierre=C_TUFFEAU, bouts=True):
    """Une salle toute simple : un berceau sur deux murs droits, et ses portes aux deux bouts."""
    murs_droits(at, 0, l, z0, z1, h1, *mur, sol=sol)
    berceau(at, 0, l, z0, z1, h1, h2, *(voute or mur))
    if bouts:
        mur_de_bout(at, 0, 1, profil_voute(z0, z1, h1, h2), avant, *mur, pierre=pierre)
        mur_de_bout(at, l, -1, profil_voute(z0, z1, h1, h2), fond, *mur, pierre=pierre)


def voutes_d_aretes(at, xs, zs, h1, fleche, coul, style, nb=10):
    """Des voûtes d'arêtes, une par travée : deux berceaux qui se croisent, et leurs arêtes bien vives."""
    cr = lambda v: h1 + fleche * math.sqrt(max(0.0, 1.0 - v * v))
    with durs(at):
        for xa, xb in zip(xs[:-1], xs[1:]):
            for za, zb in zip(zs[:-1], zs[1:]):
                cx, cz, a, b = (xa + xb) / 2, (za + zb) / 2, (xb - xa) / 2, (zb - za) / 2
                for m in (-1, 1):
                    def f(s, t):
                        v = -math.cos(math.pi * s)
                        u = abs(v) + (1 - abs(v)) * t
                        return cx + m * a * u, cr(v), cz + b * v

                    def g(s, t):
                        u = -math.cos(math.pi * s)
                        v = abs(u) + (1 - abs(u)) * t
                        return cx + a * u, cr(u), cz + m * b * v
                    at.nappe(f, nb, 2, coul, style, envers=m > 0, taille=(2 * b * 1.4, a), carte=True, uv=lambda s, t: (cx + m * a * t, h1 + b * math.pi * s))
                    at.nappe(g, nb, 2, coul, style, envers=m < 0, taille=(2 * a * 1.4, b), carte=True, uv=lambda s, t: (cz + m * b * t, h1 + a * math.pi * s))


def haut_d_arcades(bords, h1, fleche, nb=10):
    """Le contour d'un mur sous des voûtes d'arêtes : une lunette par travée."""
    pts = [(bords[0], 0.0)]
    for a, b in zip(bords[:-1], bords[1:]):
        pts += [((a + b) / 2 - (b - a) / 2 * math.cos(math.pi * k / nb), h1 + fleche * math.sin(math.pi * k / nb)) for k in range(nb + 1)]
    pts.append((bords[-1], 0.0))
    return [p for k, p in enumerate(pts) if k == 0 or math.dist(p, pts[k - 1]) > 1e-6]


def mur_en_long(at, z, sens, haut, coul, style):
    """Un mur le long de x, au contour quelconque ; `sens` : +1 s'il regarde vers la droite."""
    with durs(at):
        at.poly([(sens * x, y) for x, y in haut], (0, 0, z), (sens, 0, 0), (0, 1, 0), coul, style)


def colonne(at, x, z, r, h, coul, genre=0, large=None):
    """Une colonne romane : la base, le fût, et un chapiteau qui passe du rond au carré."""
    c = large or r * 1.75
    at.tour((x, 0, z), [(r * 1.55, 0.0), (r * 1.55, 0.06), (r * 1.42, 0.10), (r * 1.20, 0.13), (r * 1.30, 0.17), (r * 1.22, 0.21), (r, 0.23), (r * 0.98, h - 0.52), (r * 1.10, h - 0.50), (r * 1.10, h - 0.46), (r, h - 0.44)], coul, 16, PIERRE)
    at.boite((x, 0.015, z), (r * 3.4, 0.10, r * 3.4), fonce(coul, 0.08), style=PIERRE)

    def f(s, t):
        a = math.tau * s
        ca, sa = math.cos(a), math.sin(a)
        k = c / max(abs(ca), abs(sa))
        q = t * t
        return x + (r * (1 - q) + k * q) * ca, h - 0.46 + 0.34 * t, z + (r * (1 - q) + k * q) * sa
    at.nappe(f, 24, 4, clair(coul, 0.06), PIERRE, envers=True, carte=False)
    at.boite((x, h - 0.06, z), (c * 2.12, 0.12, c * 2.12), clair(coul, 0.10), style=UNI)
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        ca, sa = math.cos(a), math.sin(a)
        if genre == 0:                    # des volutes aux quatre angles
            at.boule((x + ca * c * 1.12, h - 0.19, z + sa * c * 1.12), 0.058, fonce(coul, 0.06), 8, 5)
        elif genre == 1:                  # quatre têtes qui font la grimace
            p = np.array([x + ca * c * 1.02, h - 0.24, z + sa * c * 1.02])
            at.boule(p, (0.085, 0.10, 0.085), fonce(coul, 0.04), 10, 6)
            for m in (-1, 1):
                at.boule(p + np.array([ca * 0.074 - sa * 0.034 * m, 0.020, sa * 0.074 + ca * 0.034 * m]), 0.016, 0x4A4038, 6, 4)
            at.boule(p + np.array([ca * 0.080, -0.040, sa * 0.080]), (0.024, 0.014, 0.024), 0x4A4038, 6, 4)
        else:                             # des feuilles
            for m in (-0.30, 0.0, 0.30):
                b = a + m
                feuille(at, (x + math.cos(b) * r, h - 0.44, z + math.sin(b) * r), (math.cos(b) * 0.7, 0.8, math.sin(b) * 0.7), 0.30, 0.13, clair(coul, 0.04), 0.5)
    at.colonne_solide(x, 0, z, r * 1.3, h)


def culot(at, x, h, z, vers, coul):
    """La petite console d'où part un arc, contre un mur ; `vers` : (dx, dz) vers la salle."""
    d = np.array([vers[0], 0, vers[1]], float)
    b = np.stack([np.cross((0, 1, 0), d), (0, 1, 0), d], 1).astype(float)
    with at.ici((x, h, z), base=b):
        at.boite((0, -0.05, 0.13), (0.42, 0.10, 0.26), clair(coul, 0.10), style=UNI, sans="z")
        at.boite((0, -0.17, 0.09), (0.32, 0.14, 0.18), coul, style=UNI, sans="z")
        at.boite((0, -0.30, 0.05), (0.20, 0.12, 0.10), fonce(coul, 0.06), style=UNI, sans="z")


def bloc(at, x, y, z, taille, coul, k=0, style=UNI, dur=False):
    """Une pierre tombée là."""
    a = alea(k * 1.7) * math.tau
    at.boite((x, y, z), taille, mele(coul, fonce(coul, 0.18), alea(k * 3.1)), base=rot_y(a) @ rot((1, 0, 0), 0.22 * (alea(k * 5.3) - 0.5)) @ rot((0, 0, 1), 0.22 * (alea(k * 7.9) - 0.5)), style=style, biseau=0.02)
    if dur:
        at.solide((x, y, z), taille, a)


def rai(at, x, y, z, r, h, force=30.0, coul=0xD4E4FF):
    """Un trou dans la voûte : le jour y tombe tout droit."""
    at.poly([(r * math.cos(k * math.tau / 14), r * math.sin(k * math.tau / 14)) for k in range(14)], (x, y - 0.012, z), (1, 0, 0), (0, 0, 1), 0xFFFFFF, GRILLE_JOUR, carte=False, ombre=False)
    at.ciel((x, y - 0.05, z), (0, -1, 0), r * 1.8, r * 1.8, force, coul)
    if not at.fantome:
        b, o = at.repere
        q = b @ np.array([x, y - 0.03, z]) + o
        at.fiche.setdefault("rais", []).append([round(float(k), 2) for k in (*q, r, h)])


class Fresque:
    """De quoi peindre sur un mur : des aplats posés l'un sur l'autre. u va vers la droite, v vers le haut, k est l'échelle."""

    def __init__(self, at, o, u, v=(0, 1, 0), k=1.0, saut=0.0005):
        self.at, self.o, self.u, self.v, self.k, self.saut = at, np.asarray(o, float), _unit(u), _unit(v), k, saut
        self.n = np.cross(self.u, self.v)
        self.rang = 1

    def cote_a_cote(self, dessins):
        """Des dessins qui ne se recouvrent pas : ils commencent tous au même niveau."""
        base = haut = self.rang
        for d in dessins:
            self.rang = base
            d()
            haut = max(haut, self.rang)
        self.rang = haut

    def aplat(self, pts, coul, style=UNI):
        self.rang += 1
        self.at.poly([(a * self.k, b * self.k) for a, b in pts], self.o + self.n * self.saut * self.rang, self.u, self.v, coul, style, carte=False, ombre=False)
        self.at.colle()

    def rond(self, x, y, rx, ry=None, coul=0, segs=20, de=0.0, a=math.tau, penche=0.0):
        ry = rx if ry is None else ry
        n = segs + (0 if abs(a - de - math.tau) < 1e-6 else 1)
        c, s = math.cos(penche), math.sin(penche)
        q = [(rx * math.cos(de + (a - de) * k / segs), ry * math.sin(de + (a - de) * k / segs)) for k in range(n)]
        self.aplat([(x + p * c - r * s, y + p * s + r * c) for p, r in q], coul)

    def trait(self, pts, large, coul):
        p = np.asarray(pts, float)
        d = _unit(np.gradient(p, axis=0))
        n = np.stack([-d[:, 1], d[:, 0]], 1) * large / 2
        self.aplat([tuple(q) for q in p + n] + [tuple(q) for q in (p - n)[::-1]], coul)

    def texte(self, quoi, x, y, taille=30, coul=0x2A2230):
        q = self.o + self.u * x * self.k + self.v * y * self.k + self.n * (self.saut * self.rang + 0.006)
        self.at.ecriteau(quoi, q, math.atan2(self.n[0], self.n[2]), taille, coul)


def lys(f, x, y, t, coul=OR_ROI):
    """Une fleur de lys, en trois coups de pinceau."""
    f.aplat([(x, y + 1.0 * t), (x - 0.24 * t, y + 0.45 * t), (x - 0.10 * t, y - 0.1 * t), (x - 0.16 * t, y - 0.7 * t), (x, y - 0.55 * t), (x + 0.16 * t, y - 0.7 * t), (x + 0.10 * t, y - 0.1 * t), (x + 0.24 * t, y + 0.45 * t)], coul)
    for m in (-1, 1):
        f.aplat([(x + m * 0.12 * t, y - 0.12 * t), (x + m * 0.42 * t, y + 0.42 * t), (x + m * 0.74 * t, y + 0.34 * t), (x + m * 0.72 * t, y - 0.02 * t), (x + m * 0.56 * t, y + 0.12 * t), (x + m * 0.44 * t, y - 0.02 * t), (x + m * 0.40 * t, y - 0.20 * t)][::m], coul)
    f.aplat([(x - 0.42 * t, y - 0.10 * t), (x + 0.42 * t, y - 0.10 * t), (x + 0.42 * t, y - 0.24 * t), (x - 0.42 * t, y - 0.24 * t)], coul)


def couronne_de_roi(at, x, y, z, r=0.115, coul=OR_ROI, base=None, pierres=True):
    """Une couronne à fleurons, avec ses pierres."""
    b = np.eye(3) if base is None else base
    with at.ici((x, y, z), base=b):
        at.tour((0, 0, 0), [(r * 0.94, 0.0), (r, 0.004), (r, 0.052), (r * 0.94, 0.056), (r * 0.94, 0.0)], coul, 20, OR)
        for k in range(8):
            a = math.tau * k / 8
            with at.ici((r * 0.97 * math.cos(a), 0.05, r * 0.97 * math.sin(a)), base=np.stack([[-math.sin(a), 0, math.cos(a)], [0, 1, 0], [-math.cos(a), 0, -math.sin(a)]], 1)):
                h = 0.085 if k % 2 == 0 else 0.045
                c = [(-0.016, 0), (-0.012, h * 0.45), (-0.034, h * 0.62), (-0.014, h * 0.74), (0, h), (0.014, h * 0.74), (0.034, h * 0.62), (0.012, h * 0.45), (0.016, 0)] if k % 2 == 0 else [(-0.010, 0), (-0.014, h * 0.7), (0, h), (0.014, h * 0.7), (0.010, 0)]
                at.extruder(c, (0, 0, -0.003), (1, 0, 0), (0, 1, 0), 0.006, coul, OR, dos=True)
            if pierres:
                at.boule((r * 1.01 * math.cos(a + 0.39), 0.027, r * 1.01 * math.sin(a + 0.39)), 0.011, (0xC8324A, 0x3E6ED0, 0x49A86A, 0xF3ECDC)[k % 4], 7, 4)


def cierges(at, x, y, z, nb=5, etale=0.22, graine=0, force=0.0, perso=0.0):
    """Une touffe de cierges posés à même la pierre."""
    for k in range(nb):
        a, r = alea(graine + k * 2.3) * math.tau, etale * math.sqrt(alea(graine * 1.3 + k * 4.1))
        bougie(at, x + r * math.cos(a), y, z + r * math.sin(a), 0.07 + 0.17 * alea(graine + k * 6.7), 0.020 + 0.008 * alea(k), lumiere=False)
    if force:
        at.lampe((x, y + 0.42, z), force, 0xFFBE74, 0.09, perso=perso, portee=6.5)


# --- Sous la cathédrale : le caveau du roi ---------------------------------------------------------------------------------------------------

def roi_mort(at, o, u, k=1.0):
    """Le « Roi mort » qui était peint au fond du vrai tombeau, détruit en 1793 : refait de mémoire, façon affiche."""
    f = Fresque(at, o, u, k=k)
    arche = [(-1.30, 0.0), (-1.30, 1.20)] + [(-1.30 * math.cos(math.pi * i / 16), 1.20 + 1.05 * math.sin(math.pi * i / 16)) for i in range(1, 16)] + [(1.30, 1.20), (1.30, 0.0)]
    f.aplat(arche, 0xD9A53C)
    f.aplat([(a * 0.955, 0.04 + b * 0.955) for a, b in arche], BLEU_ROI)
    semis = [(-1.05 + 0.35 * i + 0.175 * (j % 2), 0.42 + 0.44 * j) for i in range(7) for j in range(4)]
    f.cote_a_cote([lambda x=x, y=y: lys(f, x, y, 0.105) for x, y in semis if abs(x) > 0.70 and (x / 1.12) ** 2 + max(0.0, (y - 1.2) / 0.85) ** 2 < 0.92])
    f.aplat([(-1.24, 0.04), (1.24, 0.04), (1.24, 0.17), (-1.24, 0.17)], 0x6E2A3A)
    # Le trône, haut comme une porte d'église.
    for m in (-1, 1):
        f.aplat([(m * 0.60, 0.17), (m * 0.60, 1.62), (m * 0.545, 1.86), (m * 0.49, 1.62), (m * 0.49, 0.17)][::m], 0xC98F35)
        f.rond(m * 0.545, 1.90, 0.045, coul=0xF0C860)
    f.aplat([(-0.49, 0.17), (-0.49, 1.52), (0.0, 1.98), (0.49, 1.52), (0.49, 0.17)], 0x9C3B34)
    f.aplat([(-0.42, 0.5), (-0.42, 1.47), (0.0, 1.86), (0.42, 1.47), (0.42, 0.5)], 0xB84A3C)
    # La robe, l'hermine, et ce qu'il en reste dedans.
    f.aplat([(-0.30, 1.20), (-0.50, 0.92), (-0.66, 0.30), (-0.74, 0.12), (0.70, 0.12), (0.62, 0.32), (0.46, 0.92), (0.26, 1.20)], 0x3F5BB0)
    f.aplat([(-0.10, 1.10), (-0.16, 0.60), (-0.22, 0.12), (0.18, 0.12), (0.14, 0.60), (0.10, 1.10)], 0x2E428C)
    f.aplat([(-0.33, 1.23), (-0.46, 0.98), (-0.20, 0.90), (0.0, 0.86), (0.22, 0.90), (0.42, 0.98), (0.29, 1.23), (0.0, 1.14)], HERMINE)
    for i, (a, b) in enumerate(((-0.33, 1.06), (-0.20, 0.99), (-0.05, 0.95), (0.12, 0.96), (0.27, 1.01), (0.30, 1.13), (-0.26, 1.15))):
        f.aplat([(a, b + 0.035), (a - 0.014, b - 0.02), (a + 0.014, b - 0.02)], 0x2A2433)
    # Le crâne penche, la couronne glisse.
    p = 0.24
    f.rond(-0.05, 1.42, 0.165, 0.185, OS, penche=p)
    f.aplat([(-0.125, 1.33), (-0.07, 1.20), (0.06, 1.20), (0.10, 1.34)], OS)
    for m, a, b in ((-1, -0.115, 1.41), (1, 0.03, 1.45)):
        f.rond(a, b, 0.046, 0.054, 0x33263C, penche=p)
        f.rond(a + 0.008, b + 0.012, 0.012, coul=0xF0C860)
    f.aplat([(-0.045, 1.385), (-0.065, 1.33), (-0.02, 1.335)], 0x33263C)
    for i in range(5):
        a = -0.085 + 0.034 * i
        f.aplat([(a, 1.285 + 0.004 * i), (a + 0.028, 1.288 + 0.004 * i), (a + 0.026, 1.24 + 0.003 * i), (a + 0.002, 1.238 + 0.003 * i)], 0xFBF6E8)
    c, s = math.cos(0.42), math.sin(0.42)
    cour = [(-0.20, 0.0), (-0.235, 0.17), (-0.13, 0.085), (-0.075, 0.20), (0.0, 0.09), (0.075, 0.20), (0.13, 0.085), (0.235, 0.17), (0.20, 0.0)]
    f.aplat([(0.05 + a * c - b * s, 1.565 + a * s + b * c) for a, b in cour], 0xF0C04A)
    f.aplat([(0.05 + a * c - b * s, 1.565 + a * s + b * c) for a, b in ((-0.20, 0.0), (0.20, 0.0), (0.206, 0.045), (-0.206, 0.045))], 0xC8862C)
    # Les mains d'os, le sceptre qui tombe, le globe qui a roulé.
    f.trait([(-0.42, 0.86), (-0.52, 0.66), (-0.44, 0.50)], 0.045, OS)
    f.trait([(0.40, 0.86), (0.50, 0.68), (0.46, 0.54)], 0.045, OS)
    for i in range(4):
        f.trait([(-0.44, 0.50), (-0.50 + 0.045 * i, 0.38)], 0.020, OS)
        f.trait([(0.46, 0.54), (0.40 + 0.045 * i, 0.42)], 0.020, OS)
    f.trait([(0.62, 1.04), (1.02, 0.24)], 0.035, 0xF0C04A)
    lys(f, 0.60, 1.10, 0.10, 0xF7D878)
    f.rond(-0.90, 0.25, 0.085, coul=0xF0C04A)
    f.trait([(-0.982, 0.26), (-0.90, 0.235), (-0.82, 0.26)], 0.018, 0xB87A28)
    f.trait([(-0.90, 0.33), (-0.90, 0.43)], 0.018, 0xF0C04A)
    f.trait([(-0.935, 0.39), (-0.865, 0.39)], 0.018, 0xF0C04A)
    f.aplat([(-0.98, 0.045), (-0.90, 0.10), (-0.90, 0.155), (0.90, 0.155), (0.90, 0.10), (0.98, 0.045), (0.80, 0.055), (-0.80, 0.055)], 0xF4E9CE)
    f.texte("CE QUE TU ES, JE LE FUS", 0.0, 0.108, 24, 0x5A2A30)


def cercueil(at, x, y, z, l=2.0, coul=PLOMB):
    """Un cercueil de plomb, comme on les a vus en 1895 : large aux épaules, un couvercle en toit."""
    prof = [(-l / 2, 0.24), (-l * 0.22, 0.33), (l / 2, 0.21)]
    h, f = 0.34, 0.13
    bas = [(a, -b) for a, b in prof] + [(a, b) for a, b in prof[::-1]]
    at.extruder([(b, a) for a, b in bas], (x, y, z), (0, 0, 1), (1, 0, 0), h, coul, METAL)
    # Le toit : deux pans et deux croupes.
    faite = [(-l / 2 + 0.20, 0.0), (l / 2 - 0.20, 0.0)]
    pt = lambda q, hh: np.array([x + q[0], y + hh, z + q[1]])
    for m in (-1, 1):
        cote = [(a, m * (b + 0.02)) for a, b in prof]
        p = [pt(cote[0], h), pt(cote[1], h), pt(cote[2], h), pt(faite[1], h + f), pt(faite[0], h + f)]
        t = np.array([[0, 1, 4], [1, 3, 4], [1, 2, 3]])
        n = np.cross(p[1] - p[0], p[4] - p[0])
        if n[1] < 0:
            t, n = t[:, ::-1], -n
        at.lot(p, np.tile(n, (5, 1)), t, clair(coul, 0.07), [(q[0], q[2]) for q in p], METAL)
    for k, e in ((0, -1), (2, 1)):
        a, b = prof[k]
        p = [pt((a, -b - 0.02), h), pt((a, b + 0.02), h), pt(faite[k // 2], h + f)]
        t, n = [[0, 1, 2]], np.cross(p[1] - p[0], p[2] - p[0])
        if n[0] * e < 0:
            t, n = [[0, 2, 1]], -n
        at.lot(p, np.tile(n, (3, 1)), t, coul, [(0, 0), (0.4, 0), (0.2, 0.2)], METAL)
    at.tube([pt(faite[0], h + f), pt(faite[1], h + f)], 0.012, clair(coul, 0.18), 6, METAL)
    for u in (-0.55, 0.0, 0.55):
        w = float(np.interp(u, [a for a, _ in prof], [b for _, b in prof])) + 0.022
        k = 1.0 if abs(u) < l / 2 - 0.2 else 0.8
        at.tube([(x + u, y + h - 0.02, z - w), (x + u, y + h + 0.004, z - w), (x + u, y + h + f * k + 0.008, z), (x + u, y + h + 0.004, z + w), (x + u, y + h - 0.02, z + w)], 0.011, clair(coul, 0.18), 5, METAL)


def caveau(at):
    l, z0, z1, h1, h2 = 6.8, -2.75, 2.75, 1.75, 3.35
    salle_voutee(at, l, z0, z1, h1, h2, (C_TUFFEAU, TUFFEAU), (0xAFA28C, DALLES), avant=[(0.0, "tuffeau")])
    for x in (1.7, 3.4, 5.1):
        with at.ici((x, 0, 0)):
            arc_libre(at, z1, h1, h2, 0.30, 0.10, clair(C_TUFFEAU, 0.08), TUFFEAU, 14, 0.0, x)
    roi_mort(at, (l - 0.004, 0.62, 0), (0, 0, 1), 1.12)
    # La marche du fond, et les deux tombeaux : le roi à gauche, la reine Isabelle à droite.
    with durs(at):
        at.boite((l - 0.28, 0.08, 0), (0.56, 0.16, z1 - z0), 0xC4B79C, style=DALLES, biseau=0.01, sans="X")
    for m in (-1, 1):
        x, z = 4.15, m * 1.10
        at.boite((x, 0.27, z), (2.30, 0.54, 0.92), 0xD2C5A8, style=UNI, sans="y")
        at.boite((x, 0.58, z), (2.46, 0.10, 1.08), 0xEDE3CB, style=MARBRE)
        at.boite((x, 0.05, z), (2.42, 0.10, 1.04), 0xB8AB90, style=UNI, sans="y")
        at.solide((x, 0.40, z), (2.46, 0.80, 1.08))
        for i in range(5):                # de petites arcades, et un pleurant dans chacune
            for c in (-1, 1):
                a = x - 0.86 + 0.43 * i
                niche = [(-0.16, 0.0), (-0.16, 0.20)] + [(-0.16 * math.cos(math.pi * j / 8), 0.20 + 0.14 * math.sin(math.pi * j / 8)) for j in range(1, 8)] + [(0.16, 0.20), (0.16, 0.0)]
                at.poly(niche, (a, 0.13, z + c * 0.4615), (c, 0, 0), (0, 1, 0), 0x6A5E58, UNI, carte=False)
                at.tour((a, 0.13, z + c * 0.468), [(0.060, 0.0), (0.050, 0.09), (0.058, 0.15), (0.040, 0.19), (0.030, 0.22), (0.036, 0.25), (0.0, 0.29)], mele(0xE4D8BC, 0xCBBEA2, alea(i * 1.9 + c + m)), 8)
        cercueil(at, x, 0.63, z)
        at.boite((x + 0.62, 0.63 + 0.475, z), (0.30, 0.05, 0.30), POURPRE if m < 0 else 0x3E6A5A, style=VELOURS, biseau=0.02)
        couronne_de_roi(at, x + 0.62, 0.63 + 0.50, z, 0.115 if m < 0 else 0.095, 0xC98A4A if m < 0 else 0xE8C878)
    # Au roi, le sceptre et le globe de cuivre ; à la reine, un bouquet que personne ne se rappelle avoir posé.
    at.tube([(3.55, 1.125, -1.02), (4.45, 1.125, -1.16)], 0.014, 0xC98A4A, 7, OR)
    at.boule((3.50, 1.125, -1.012), 0.034, 0xE8B84A, 8, 5, OR)
    at.boule((4.24, 1.15, -0.86), 0.060, 0xC98A4A, 12, 8, OR)
    at.boite((4.24, 1.235, -0.86), (0.012, 0.07, 0.012), 0xE8B84A, style=OR)
    at.boite((4.24, 1.245, -0.86), (0.045, 0.012, 0.012), 0xE8B84A, style=OR)
    for i in range(7):
        a = 0.35 * (i - 3)
        p = (3.75 + 0.10 * math.cos(a * 2), 1.12 + 0.012 * i, 1.10 + 0.05 * (i - 3))
        at.tube([p, (p[0] + 0.32, p[1] - 0.01, 1.10 + 0.012 * (i - 3))], 0.006, 0x5E7A48, 4, bouts=False)
        at.boule(p, 0.036, (0xE8748A, 0xF2C0C8, 0xD8506A)[i % 3], 8, 5)
    # Les plaques, au mur, au-dessus de chacun.
    for m, haut, bas in ((-1, "RENÉ", "1409 - 1480"), (1, "ISABELLE", "1400 - 1453")):
        with at.ici((4.15, 1.62, m * 2.72), base=np.stack([[-m, 0, 0], [0, 1, 0], [0, 0, -m]], 1)):
            at.boite((0, 0, 0.0), (0.98, 0.42, 0.05), 0x3A3644, style=MARBRE)
            at.ecriteau(haut, (0, 0.055, 0.032), 0.0, 60, 0xF0D080)
            at.ecriteau(bas, (0, -0.105, 0.032), 0.0, 34, 0xE4DCC8)
    # Les cierges, et le mur que l'on avait refermé en 1895.
    for i, (x, z, n) in enumerate(((2.55, -2.2, 6), (2.55, 2.2, 5), (6.1, -2.1, 7), (6.1, 2.1, 6), (5.75, 0.0, 5))):
        cierges(at, x, 0.0, z, n, 0.22, i * 3.7, 5.5, 0.7)
    for i in range(15):
        m = -1 if i % 2 else 1
        bloc(at, 0.30 + 0.75 * alea(i * 1.3), 0.11 + (0.20 if i > 9 else 0.0), m * (1.62 + 0.55 * alea(i * 2.9)), (0.44, 0.22, 0.28), C_TUFFEAU, i, dur=i < 10)
    # Le livre d'or, sur son lutrin : tout le monde n'a pas signé.
    with at.ici((1.75, 0, 2.05), 2.6):
        at.tour((0, 0, 0), [(0.17, 0.0), (0.16, 0.03), (0.035, 0.07), (0.030, 0.92), (0.05, 0.98)], 0x6E4A32, 10, BOIS)
        at.boite((0, 1.03, 0), (0.50, 0.035, 0.38), 0x7A5238, style=BOIS, base=rot((1, 0, 0), 0.42))
        with at.ici((0, 1.055, 0.005), base=rot((1, 0, 0), 0.42)):
            for m in (-1, 1):
                at.boite((m * 0.105, 0.012, 0), (0.205, 0.022, 0.29), 0xF6EEDA, biseau=0.004)
                for j in range(6):
                    at.boite((m * 0.105, 0.0236, -0.10 + 0.036 * j), (0.15 - 0.05 * alea(j + m), 0.0012, 0.006), 0x5A5070, biseau=0.0)
        at.solide((0, 0.55, 0), (0.44, 1.1, 0.40))
    rai(at, 3.40, 3.24, 0.0, 0.17, 3.2, 9.0)
    point(at, "tombe", (2.55, 0, -1.10), (1, 0, 0))
    point(at, "livre_d_or", (1.95, 0, 1.55), (-0.3, 0, 1))
    point(at, "devant", (2.3, 0, 0.0), (1, 0, 0))


# --- Sous le Ralliement : la crypte aux quatre salles, et les deux fosses de saint René -----------------------------------------------------------

def sarcophage(at, x, z, angle=0.0, coul=0xB9AE98, ouvert=0.0, l=1.95):
    """Un sarcophage de pierre, plus large à la tête, et son couvercle en bâtière."""
    with at.ici((x, 0, z), angle):
        c = [(-0.40, -l / 2), (0.40, -l / 2), (0.29, l / 2), (-0.29, l / 2)]
        d = [(-0.31, -l / 2 + 0.09), (0.31, -l / 2 + 0.09), (0.21, l / 2 - 0.09), (-0.21, l / 2 - 0.09)]
        at.extruder(c, (0, 0, 0), (0, 0, 1), (1, 0, 0), 0.50, coul, PIERRE, trous=[d] if ouvert else ())
        if ouvert:
            at.poly(d, (0, 0.12, 0), (0, 0, 1), (1, 0, 0), 0x3E3A44, UNI, carte=False)
        with at.ici((0.10 * ouvert, 0.50, 0.46 * ouvert), 0.16 * ouvert):
            for m in (-1, 1):
                p = np.array([(-l / 2, 0.05, m * 0.42), (l / 2, 0.05, m * 0.31), (l / 2 - 0.12, 0.26, 0), (-l / 2 + 0.12, 0.26, 0)])
                n = np.cross(p[1] - p[0], p[3] - p[0])
                t = np.array([[0, 1, 2], [0, 2, 3]])
                if n[1] < 0:
                    n, t = -n, t[:, ::-1]
                at.lot(p, np.tile(n, (4, 1)), t, clair(coul, 0.05), p[:, [0, 2]], PIERRE)
                at.boite((0, 0.025, m * 0.365), (l * 0.995, 0.05, 0.10), coul, base=rot_y(m * 0.056), style=UNI, sans="y")
            for m, w in ((-1, 0.42), (1, 0.31)):
                p = np.array([(m * l / 2, 0.05, -w), (m * l / 2, 0.05, w), (m * (l / 2 - 0.12), 0.26, 0)])
                n = np.cross(p[1] - p[0], p[2] - p[0])
                t = [[0, 1, 2]] if n[0] * m > 0 else [[0, 2, 1]]
                at.lot(p, np.tile(n * (1 if n[0] * m > 0 else -1), (3, 1)), t, coul, [(0, 0), (0.6, 0), (0.3, 0.2)], PIERRE)
        at.solide((0, 0.34, 0), (l, 0.68, 0.74))


def crypte(at):
    pierre, mur = 0xCFC2A6, 0xC9BB9E
    xs, zs, h1, fl = [0.0, 3.0, 6.0, 9.0], [-3.9, -1.3, 1.3, 3.9], 1.95, 1.25
    voutes_d_aretes(at, xs, zs, h1, fl, mur, PIERRE)
    lx, lz = haut_d_arcades(xs, h1, fl), haut_d_arcades(zs, h1, fl)
    mur_en_long(at, zs[0], 1, lx, mur, PIERRE)
    mur_en_long(at, zs[-1], -1, lx, mur, PIERRE)
    mur_de_bout(at, 0.0, 1, lz, [(0.0, "tuffeau")], mur, PIERRE, pierre)
    # Au fond, une abside, et son autel.
    r = 1.05
    q = [p for p in lz]
    notch = [(r, 0.0), (r, 1.65)] + [(r * math.cos(math.pi * k / 12), 1.65 + 1.0 * math.sin(math.pi * k / 12)) for k in range(1, 12)] + [(-r, 1.65), (-r, 0.0)]
    with durs(at):
        at.poly([(z, y) for z, y in q + notch], (9.0, 0, 0), (0, 0, 1), (0, 1, 0), mur, PIERRE)
        at.nappe(lambda s, t: (9.0 + r * math.sin(math.pi * s), 1.65 * t, -r * math.cos(math.pi * s)), 16, 1, mur, PIERRE, taille=(r * math.pi, 1.65), carte=True)
        at.nappe(lambda s, t: (9.0 + r * math.sin(math.pi * s) * math.cos(t * math.pi / 2), 1.65 + 1.0 * math.sin(t * math.pi / 2), -r * math.cos(math.pi * s) * math.cos(t * math.pi / 2)), 16, 6, 0x3E5A9A, UNI, taille=(r * math.pi, 1.5), carte=True)
        at.poly([(-3.9, 0.0), (3.9, 0.0), (3.9, 9.0)] + [(r * math.cos(math.pi * k / 12), 9.0 + r * math.sin(math.pi * k / 12)) for k in range(13)] + [(-3.9, 9.0)], (0, 0, 0), (0, 0, 1), (1, 0, 0), 0xB2A48C, DALLES,
                trous=[[(-2.95, 3.35), (-2.25, 3.35), (-2.25, 4.75), (-2.95, 4.75)], [(-2.95, 5.35), (-2.25, 5.35), (-2.25, 6.75), (-2.95, 6.75)]])
    for i in range(9):                    # des étoiles d'or dans la petite voûte bleue
        a, b = math.pi * (0.16 + 0.085 * i), (0.35, 0.75, 1.05)[i % 3]
        p = np.array([9.0 + r * math.sin(a) * math.cos(b), 1.65 + math.sin(b), -r * math.cos(a) * math.cos(b)])
        n = _unit(np.array([9.0, 1.65, 0]) - p)
        u = _unit(np.cross((0, 1, 0), n))
        at.poly([((0.055 if k % 2 == 0 else 0.022) * math.sin(math.tau * k / 10), (0.055 if k % 2 == 0 else 0.022) * math.cos(math.tau * k / 10)) for k in range(10)], p + n * 0.03, u, np.cross(n, u), 0xF0C860, OR, carte=False)
    for i, x in enumerate((3.0, 6.0)):
        for j, z in enumerate((-1.3, 1.3)):
            colonne(at, x, z, 0.20, h1, pierre, (0, 1, 2, 1)[i * 2 + j])
    for x in (3.0, 6.0):
        for z in (-2.6, 0.0, 2.6):
            with at.ici((x, 0, z)):
                arc_libre(at, 1.3, h1, h1 + fl, 0.30, 0.09, pierre, PIERRE, 12, None, x + z)
        for m in (-1, 1):
            culot(at, x, h1, m * 3.9, (0, -m), pierre)
    at.boite((8.95, 0.45, 0), (0.62, 0.90, 1.10), 0xD8CCB2, style=PIERRE, sans="y")
    at.boite((8.95, 0.94, 0), (0.78, 0.09, 1.30), 0xEDE3CB, style=MARBRE)
    at.solide((8.95, 0.5, 0), (0.78, 1.0, 1.30))
    for z in (-0.45, 0.45):
        bougeoir(at, 8.95, 0.985, z, 0.16, 0.22, 3.0, perso=0.5)
    # Les deux fosses : saint René, né deux fois. Un cordon rouge, et l'explication du bedeau.
    for k, (x, titre, dessous) in enumerate(((4.05, "FOSSE N° 1", "où il fut mis"), (6.05, "FOSSE N° 2", "d'où il est ressorti"))):
        for o, u, v in (((x - 0.70, -0.75, -2.95), (1.4, 0, 0), (0, 0.75, 0)), ((x + 0.70, -0.75, -2.25), (-1.4, 0, 0), (0, 0.75, 0)), ((x - 0.70, -0.75, -2.25), (0, 0, -0.70), (0, 0.75, 0)), ((x + 0.70, -0.75, -2.95), (0, 0, 0.70), (0, 0.75, 0))):
            at.rect(o, u, v, 0x9A8C76, PIERRE)
        at.rect((x - 0.70, -0.75, -2.95), (0, 0, 0.70), (1.4, 0, 0), 0x6E5E4E, TERRE)
        at.solide((x, 0.42, -2.60), (1.62, 0.84, 0.92))
        for a in (-0.80, 0.80):
            for b in (-3.05, -2.15):
                at.tour((x + a, 0, b), [(0.10, 0.0), (0.09, 0.02), (0.018, 0.04), (0.016, 0.78), (0.032, 0.80), (0.032, 0.84), (0.0, 0.87)], LAITON, 10, OR)
        coins = [(x - 0.80, -2.15), (x + 0.80, -2.15), (x + 0.80, -3.05), (x - 0.80, -3.05), (x - 0.80, -2.15)]
        for (a, b), (c, d) in zip(coins[:-1], coins[1:]):
            at.tube([(a + (c - a) * t / 8, 0.76 - 0.13 * math.sin(math.pi * t / 8), b + (d - b) * t / 8) for t in range(9)], 0.018, 0xB03A48, 6, VELOURS, bouts=False)
        with at.ici((x, 0.60, -2.02), base=rot((1, 0, 0), -0.12)):
            at.boite((0, 0, 0), (0.66, 0.30, 0.02), 0xF6EEDA, biseau=0.004)
            at.ecriteau(titre, (0, 0.055, 0.013), 0.0, 40, 0x8E2A3E)
            at.ecriteau(dessous, (0, -0.065, 0.013), 0.0, 28, 0x3A3040)
    sarcophage(at, 1.45, 3.05, 0.0)
    sarcophage(at, 4.4, 2.95, 0.0, 0xC2B49A, 0.55)
    sarcophage(at, 7.3, 3.05, 0.0, 0xB2A48E)
    # Au mur, l'histoire du saint en trois images : il meurt, on revient sept ans après, il se lève.
    f = Fresque(at, (1.5, 0.95, -3.896), (1, 0, 0), k=0.92)
    f.aplat([(-1.10, 0.0), (1.10, 0.0), (1.10, 0.98), (-1.10, 0.98)], 0xC98A3C)

    def image(i, fond):
        a = -1.06 + 0.72 * i
        f.aplat([(a, 0.04), (a + 0.68, 0.04), (a + 0.68, 0.94), (a, 0.94)], fond)
        f.aplat([(a, 0.04), (a + 0.68, 0.04), (a + 0.68, 0.20), (a, 0.20)], 0x6E5A46)
        c = a + 0.34
        if i == 0:
            f.aplat([(c - 0.24, 0.20), (c + 0.24, 0.20), (c + 0.21, 0.33), (c - 0.21, 0.33)], HERMINE)
            f.rond(c - 0.17, 0.35, 0.055, coul=0xF0C8A0)
        else:
            f.aplat([(c - 0.27, 0.20), (c - 0.05, 0.20), (c - 0.09, 0.62), (c - 0.21, 0.62)], 0x8E2A3E)
            f.rond(c - 0.15, 0.70, 0.065, coul=0xF0C8A0)
            f.aplat([(c - 0.215, 0.74), (c - 0.085, 0.74), (c - 0.15, 0.92)], HERMINE)
            f.trait([(c - 0.05, 0.20), (c - 0.03, 0.80)], 0.018, 0x7A4E2C)
            if i == 1:
                f.aplat([(c + 0.02, 0.20), (c + 0.28, 0.20), (c + 0.26, 0.29), (c + 0.04, 0.29)], 0x4A3A30)
            else:
                f.aplat([(c + 0.06, 0.24), (c + 0.24, 0.24), (c + 0.20, 0.56), (c + 0.10, 0.56)], HERMINE)
                f.rond(c + 0.15, 0.63, 0.060, coul=0xF0C8A0)
                f.trait([(c + 0.09, 0.50), (c + 0.01, 0.70)], 0.030, 0xF0C8A0)
                f.trait([(c + 0.21, 0.50), (c + 0.28, 0.70)], 0.030, 0xF0C8A0)
                for j in range(7):
                    b = math.pi * j / 6
                    f.trait([(c + 0.15 + 0.10 * math.cos(b), 0.64 + 0.10 * math.sin(b)), (c + 0.15 + 0.16 * math.cos(b), 0.64 + 0.16 * math.sin(b))], 0.012, 0xF7DC78)
    f.cote_a_cote([lambda i=i, fond=fond: image(i, fond) for i, fond in enumerate((0x7E9AC8, 0xE2B45A, 0x9CC49A))])
    for i, (x, z) in enumerate(((0.55, -3.3), (0.55, 3.4), (3.0, 3.35), (6.0, -3.45), (6.0, 3.45), (8.4, -3.2), (8.4, 3.2))):
        cierges(at, x, 0.0, z, 5, 0.18, i * 5.1, 5.0, 0.7)
    rai(at, 1.5, h1 + fl - 0.02, 0.0, 0.20, 3.1, 8.0)
    point(at, "fosses", (5.05, 0, -1.55), (0, 0, -1))
    point(at, "autel", (8.0, 0, 0.0), (1, 0, 0))
    point(at, "sarcophage", (4.4, 0, 1.95), (0, 0, 1))
    point(at, "devant", (1.8, 0, 0), (1, 0, 0))


# --- L'abri de 1943, sous la rue Baudrière ------------------------------------------------------------------------------------------------------

def lampe_tempete(at, x, y, z, force=7.0, pend=0.0, coul=0xFFC878):
    """Une lampe tempête, posée ou pendue à son clou."""
    at.tour((x, y, z), [(0.075, 0.0), (0.080, 0.012), (0.078, 0.055), (0.045, 0.070)], 0x4A6A5A, 12, METAL)
    at.tour((x, y, z), [(0.046, 0.070), (0.062, 0.115), (0.050, 0.185), (0.036, 0.205)], mele(coul, 0xFFFFFF, 0.4), 12, LUMIERE, vitre=True)
    at.tour((x, y, z), [(0.052, 0.205), (0.058, 0.215), (0.030, 0.255), (0.034, 0.275), (0.0, 0.290)], 0x4A6A5A, 12, METAL)
    for m in (-1, 1):
        at.tube([(x + m * 0.075, y + 0.02, z), (x + m * 0.082, y + 0.13, z), (x + m * 0.045, y + 0.24, z)], 0.006, 0x3A5648, 5, METAL, bouts=False)
    at.tube([(x - 0.06, y + 0.22, z), (x - 0.05, y + 0.34, z), (x, y + 0.385, z), (x + 0.05, y + 0.34, z), (x + 0.06, y + 0.22, z)], 0.005, 0x3A3F48, 4, METAL, bouts=False)
    if pend:
        at.tube([(x, y + 0.385, z), (x, y + 0.385 + pend, z)], 0.006, 0x3A3F48, 4, METAL, bouts=False)
    at.lampe((x, y + 0.14, z), force, coul, 0.05, perso=0.75, portee=7.0)


def couchette(at, x, z, l=1.95, p=0.72, couv=0x7A8466):
    """Des lits à deux étages, en bois de caisse."""
    for a in (-1, 1):
        for b in (-1, 1):
            at.boite((x + a * (l / 2 - 0.04), 0.92, z + b * (p / 2 - 0.04)), (0.07, 1.84, 0.07), 0x9A7650, style=BOIS, biseau=0.0, sans="y")
    for i, y in enumerate((0.42, 1.30)):
        at.boite((x, y, z), (l, 0.06, p), 0x8A6846, style=BOIS)
        at.coussin((x, y + 0.10, z), (l - 0.10, 0.15, p - 0.06), 0xD8CDB4, style=TISSU, n=5.0, nu=12, nv=6)
        c = couv if i == 0 else 0x8C5A50
        at.nappe(lambda s, t: (x - l * 0.20 + (l * 0.66) * s, y + 0.185 - 0.17 * max(0.0, abs(2 * t - 1) - 0.88) / 0.12 + 0.012 * math.sin(s * 21 + t * 5), z + (p / 2 + 0.005) * (2 * t - 1) * -1), 14, 14, c, TISSU, carte=False)
        at.coussin((x - l / 2 + 0.24, y + 0.21, z), (0.34, 0.11, p - 0.22), 0xF1ECDD, style=TISSU, n=3.0)
    at.solide((x, 0.92, z), (l, 1.84, p))


def abri(at):
    l, z0, z1, h1, h2 = 9.2, -2.5, 2.5, 1.70, 2.95
    chaux, sol = 0xDCD8C6, 0x9C968A
    salle_voutee(at, l, z0, z1, h1, h2, (chaux, PIERRE), (sol, DALLES), avant=[(0.0, "tuffeau")], pierre=0xCFC6B0)
    for x in (2.3, 4.6, 6.9):                  # on avait étayé la voûte, au cas où
        etai_droit(at, x, 2.12, 2.14, 2.62)
    # Les bancs le long des murs, polis par l'attente.
    for m in (-1, 1):
        for x0, x1 in ((0.8, 2.1), (2.5, 4.4)) if m < 0 else ((0.8, 2.1), (2.5, 4.4), (4.8, 6.7)):
            at.boite(((x0 + x1) / 2, 0.44, m * (z1 - 0.24)), (x1 - x0, 0.05, 0.36), 0x9A7850, style=BOIS)
            for x in (x0 + 0.15, x1 - 0.15):
                at.boite((x, 0.21, m * (z1 - 0.24)), (0.06, 0.42, 0.30), 0x7E6040, style=BOIS, biseau=0.0)
            at.solide(((x0 + x1) / 2, 0.23, m * (z1 - 0.22)), (x1 - x0, 0.46, 0.44))
    couchette(at, 7.95, -2.05)
    couchette(at, 7.95, 2.05, couv=0x6E7E94)
    # La table, la TSF, le jeu de l'oie, deux tasses.
    table_bois(at, (5.55, 0, -1.55), (1.45, 0.74, 0.80), 0x8A6444, pieds="droits")
    at.solide((5.55, 0.37, -1.55), (1.45, 0.74, 0.80))
    with at.ici((5.10, 0.74, -1.72), -0.25):
        at.boite((0, 0.16, 0), (0.46, 0.32, 0.22), 0x7A4A2E, style=BOIS, biseau=0.03)
        at.poly([(0.085 * math.cos(math.tau * k / 18), 0.085 * math.sin(math.tau * k / 18)) for k in range(18)], (-0.10, 0.17, 0.112), (1, 0, 0), (0, 1, 0), 0xC9A870, TISSU, carte=False)
        at.boite((0.11, 0.20, 0.112), (0.17, 0.09, 0.006), 0xF7E2A8, style=LUMIERE, biseau=0.0)
        at.boite((0.13, 0.20, 0.117), (0.006, 0.08, 0.004), 0xB03A30, biseau=0.0)
        for u in (0.06, 0.16):
            at.tour((u, 0.085, 0.110), [(0.0, 0.0), (0.024, 0.0), (0.021, 0.022), (0.0, 0.024)][::1], 0xF2E8D0, 10, base=rot((1, 0, 0), math.pi / 2))
    at.boite((5.85, 0.748, -1.45), (0.52, 0.012, 0.40), 0xE8DDB8, biseau=0.0)
    f = 0
    for k in range(20):
        a = 0.62 * k
        r = 0.16 - 0.006 * k
        at.boite((5.85 + r * 1.25 * math.cos(a), 0.757, -1.45 + r * math.sin(a)), (0.040, 0.004, 0.030), (0xD0604A, 0x5E8CC0, 0xE8B84A, 0x7AA86A)[k % 4], angle=-a, biseau=0.0)
    for x, z in ((5.62, -1.22), (6.12, -1.76)):
        at.tour((x, 0.74, z), [(0.030, 0.0), (0.040, 0.005), (0.042, 0.075), (0.038, 0.075), (0.036, 0.012), (0.0, 0.012)], 0xE6E2D6, 12)
    for x, z, a in ((5.1, -0.92, 0.2), (6.05, -0.95, -0.3)):
        with at.ici((x, 0, z), a):
            at.boite((0, 0.44, 0), (0.36, 0.04, 0.30), 0x8A6444, style=BOIS)
            for i in (-1, 1):
                for j in (-1, 1):
                    at.tube([(i * 0.14, 0.42, j * 0.11), (i * 0.17, 0.0, j * 0.14)], 0.018, 0x6E4E34, 5, BOIS)
            at.solide((0, 0.23, 0), (0.36, 0.46, 0.30))
    # Des sacs de sable à l'entrée, deux seaux, une pelle.
    for i in range(12):
        m = -1 if i % 2 else 1
        rang = i // 4
        at.coussin((0.34 + 0.05 * (rang % 2), 0.10 + 0.17 * rang, m * (1.62 + 0.42 * ((i // 2) % 2))), (0.36, 0.20, 0.56), mele(0xB8A47C, 0x9E8C66, alea(i * 3.3)), rang * 0.1, TISSU, n=3.4, nu=10, nv=6)
    for m in (-1, 1):
        at.solide((0.35, 0.35, m * 1.85), (0.42, 0.7, 1.0))
    for x, c in ((1.25, 0xC0453A), (1.62, 0xC0453A)):
        at.tour((x, 0, 1.75), [(0.10, 0.0), (0.105, 0.01), (0.135, 0.27), (0.142, 0.275), (0.128, 0.268), (0.12, 0.20), (0.0, 0.20)], c, 14, METAL)
    # Ce que les enfants ont dessiné, ce que la craie a retenu.
    fr = Fresque(at, (2.55, 0.86, -2.4955), (1, 0, 0), k=1.0)
    papiers = [(0.0, 0.05, 0xF4EEDC), (0.52, 0.0, 0xF7F0DE), (1.05, 0.06, 0xEFE8D4)]

    def feuillet(i):
        a, b, c = papiers[i]
        fr.aplat([(a, b), (a + 0.42, b + 0.015), (a + 0.41, b + 0.32), (a + 0.01, b + 0.31)], c)
        if i == 0:                                 # le château, avec dix-sept tours et un soleil qui sourit
            for k in range(5):
                fr.aplat([(a + 0.05 + 0.062 * k, b + 0.05), (a + 0.09 + 0.062 * k, b + 0.05), (a + 0.09 + 0.062 * k, b + 0.19 - 0.02 * (k % 2)), (a + 0.05 + 0.062 * k, b + 0.19 - 0.02 * (k % 2))], 0x5E6E9A if k % 2 else 0x7A88B0)
            fr.rond(a + 0.34, b + 0.25, 0.035, coul=0xF0B43C)
        elif i == 1:                               # une maison, une cheminée, toute la famille
            fr.aplat([(a + 0.05, b + 0.05), (a + 0.19, b + 0.05), (a + 0.19, b + 0.16), (a + 0.05, b + 0.16)], 0xE08A5A)
            fr.aplat([(a + 0.03, b + 0.16), (a + 0.21, b + 0.16), (a + 0.12, b + 0.26)], 0xB0453C)
            for k, (h, coul) in enumerate(((0.13, 0x3E6EA8), (0.115, 0xC8506A), (0.08, 0x5A9A5A), (0.06, 0xE8A83C))):
                x = a + 0.24 + 0.045 * k
                fr.aplat([(x - 0.014, b + 0.05), (x + 0.014, b + 0.05), (x + 0.006, b + 0.05 + h * 0.75), (x - 0.006, b + 0.05 + h * 0.75)], coul)
                fr.rond(x, b + 0.05 + h * 0.88, 0.014, coul=0xF0C8A0)
        else:                                      # un chat, très gros
            fr.rond(a + 0.20, b + 0.12, 0.11, 0.075, 0xE0924A)
            fr.rond(a + 0.30, b + 0.20, 0.055, coul=0xE0924A)
            for m in (-1, 1):
                fr.aplat([(a + 0.30 + m * 0.045, b + 0.225), (a + 0.30 + m * 0.012, b + 0.250), (a + 0.30 + m * 0.040, b + 0.285)][::m], 0xE0924A)
                fr.rond(a + 0.30 + m * 0.018, b + 0.205, 0.007, coul=0x2A2230)
            fr.trait([(a + 0.10, b + 0.13), (a + 0.04, b + 0.20), (a + 0.07, b + 0.27)], 0.020, 0xE0924A)
    fr.cote_a_cote([lambda i=i: feuillet(i) for i in range(3)])
    with at.ici((l - 0.015, 1.72, 0), base=np.stack([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], 1)):
        tableau_noir(at, 1.50, 0.78, cadre=0x8A6444)
        at.ecriteau("On chante", (-0.02, 0.18, 0.030), 0.0, 60, 0xF4F1E4)
        at.ecriteau("à huit heures.", (0.04, 0.02, 0.030), 0.0, 46, 0xF4F1E4)
        at.ecriteau("Apportez vos voix.", (0.0, -0.20, 0.030), 0.0, 34, 0xE8D88C)
    with at.ici((3.45, 2.02, 2.17), base=rot((1, 0, 0), 0.60) @ rot_y(math.pi)):
        at.boite((0, 0, 0), (1.10, 0.26, 0.02), 0xE8E0C8, biseau=0.004)
        at.ecriteau("ABRI  60 PERSONNES", (0, 0, 0.014), 0.0, 40, 0x2E2A34)
    # La marelle, tracée au sol pour passer le temps.
    m = Fresque(at, (2.5, 0.0, 0.42), (1, 0, 0), (0, 0, -1), k=1.0)
    for i, (a, b) in enumerate(((0.0, 0.21), (0.42, 0.21), (0.84, 0.0), (0.84, 0.42), (1.26, 0.21), (1.68, 0.0), (1.68, 0.42), (2.10, 0.21))):
        for p, q in (((a, b), (a + 0.42, b)), ((a + 0.42, b), (a + 0.42, b + 0.42)), ((a + 0.42, b + 0.42), (a, b + 0.42)), ((a, b + 0.42), (a, b))):
            m.rang = 1
            m.trait([p, q], 0.020, 0xF3F0E6)
    m.rang = 3
    m.trait([(2.52 + 0.30 * math.sin(math.pi * k / 10), 0.42 - 0.42 * math.cos(math.pi * k / 10)) for k in range(11)], 0.020, 0xF3F0E6)
    # Une étagère de conserves, un accordéon qui attend.
    rayon_de_bocaux(at, 6.4, 1.35, -2.33)
    accordeon(at, 7.0, 0.46, 2.22)
    for x, z, y in ((1.2, 0.0, 2.25), (5.75, 0.0, 2.25)):
        lampe_tempete(at, x, y, z, 7.0, 0.30)
    lampe_tempete(at, 6.05, 0.74, -1.30, 6.0)
    point(at, "tsf", (5.85, 0, -0.70), (-0.3, 0, -1))
    point(at, "tableau", (8.0, 0, 0.0), (1, 0, 0))
    point(at, "accordeon", (6.9, 0, 1.35), (0.1, 0, 1))
    point(at, "dessins", (3.3, 0, -1.55), (0, 0, -1))
    point(at, "devant", (1.6, 0, 0), (1, 0, 0))


def etai_droit(at, x, d, h, haut):
    """Deux poteaux de bois et leur traverse, serrés par des coins."""
    for m in (-1, 1):
        at.boite((x, h / 2, m * d), (0.16, h, 0.16), 0x9A7650, style=BOIS, fil=1, sans="y")
        at.boite((x, h - 0.28, m * (d - 0.30)), (0.09, 0.72, 0.09), 0x8A6846, style=BOIS, base=rot((1, 0, 0), m * 0.85), fil=1)
        at.solide((x, h / 2, m * d), (0.18, h, 0.18))
    at.boite((x, h + 0.09, 0), (0.18, 0.18, d * 2 + 0.16), 0xA5815A, style=BOIS, fil=2)


def rayon_de_bocaux(at, x, y, z, l=1.3):
    at.boite((x, y, z + 0.10), (l, 0.035, 0.24), 0x8A6444, style=BOIS)
    for m in (-1, 1):
        at.boite((x + m * (l / 2 - 0.12), y - 0.09, z + 0.06), (0.035, 0.15, 0.15), 0x6E4E34, style=BOIS, biseau=0.0)
    for k in range(7):
        a = x - l / 2 + 0.12 + 0.175 * k
        if k % 3 == 2:
            conserve(at, a, y + 0.018, z + 0.10, (0x4A78A8, 0xC8603C)[k % 2], 1.1)
        else:
            bocal(at, a, y + 0.018, z + 0.10, (0xC04A3A, 0xE0A040, 0x7A9A4A, 0x8E3A5A)[k % 4], 1.15)


def accordeon(at, x, y, z):
    with at.ici((x, y, z), 0.25):
        for m in (-1, 1):
            at.boite((m * 0.17, 0.17, 0), (0.10, 0.32, 0.17), 0xB03A40, biseau=0.015)
            for k in range(5):
                at.boule((m * 0.17 - 0.02, 0.06 + 0.055 * k, 0.088), 0.010, 0xF4EEDC, 6, 4)
        for k in range(8):
            at.boite((-0.105 + 0.030 * k, 0.17, 0), (0.017, 0.30 - 0.012 * (k % 2), 0.155), 0xEDE2C8 if k % 2 else 0x3A3040, biseau=0.0)


# --- Sous le château : la casemate du seizième siècle, devenue cachot ---------------------------------------------------------------------------------

def chaine(at, p0, p1, mou=0.12, n=11, coul=0x5A5E68):
    """Une chaîne de fer, maillon après maillon."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    pts = [p0 + (p1 - p0) * k / n + np.array([0, -mou * 4 * (k / n) * (1 - k / n), 0]) for k in range(n + 1)]
    for k, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        d = _unit(b - a)
        c = _unit(np.cross(d, (0.3, 1, 0.2) if k % 2 else (1, 0.1, 0.4)))
        m, h = (a + b) / 2, np.linalg.norm(b - a) * 0.66
        at.tube([m + d * h * math.cos(t) + c * 0.018 * math.sin(t) for t in np.linspace(0, math.tau, 9)[:-1]], 0.0065, coul, 4, METAL, True)


def canon(at, x, z, angle):
    """Un vieux canon de bronze sur son affût de bois."""
    with at.ici((x, 0, z), angle):
        b = np.stack([[0, 1, 0], [1, 0, 0], [0, 0, -1]], 1).astype(float)
        with at.ici((0, 0.72, 0), base=rot((0, 0, 1), 0.05)):
            at.tour((0, 0, 0), [(0.0, -0.92), (0.045, -0.91), (0.050, -0.86), (0.028, -0.82), (0.17, -0.78), (0.175, -0.70), (0.155, -0.68), (0.150, -0.30), (0.162, -0.28), (0.162, -0.22), (0.140, -0.20), (0.115, 0.82), (0.135, 0.86), (0.140, 0.94), (0.115, 0.98), (0.060, 0.98), (0.055, 0.70), (0.0, 0.70)], 0x6E8A78, 16, METAL, base=b)
            at.tube([(-0.05, -0.02, -0.26), (-0.05, -0.02, 0.26)], 0.045, 0x5E7868, 10, METAL)
        for m in (-1, 1):
            at.extruder([(-0.95, 0.12), (0.52, 0.30), (0.52, 0.62), (0.10, 0.74), (-0.30, 0.66), (-0.95, 0.40)], (0, 0, m * 0.20 - 0.035), (1, 0, 0), (0, 1, 0), 0.07, 0x7A5438, BOIS, dos=True)
            for xx, r in ((0.28, 0.30), (-0.62, 0.22)):
                roue = np.stack([[1, 0, 0], [0, 0, -1], [0, 1, 0]], 1).astype(float)
                at.tour((xx, r, m * 0.30), [(0.0, -0.045), (r, -0.045), (r, 0.045), (0.0, 0.045)], 0x6A4830, 18, BOIS, base=roue)
                at.tour((xx, r, m * 0.30), [(r + 0.012, -0.050), (r + 0.012, 0.050)], 0x4A4E58, 18, METAL, base=roue)
                at.boule((xx, r, m * 0.35), 0.045, 0x4A4E58, 8, 5, METAL)
        at.solide((-0.10, 0.5, 0), (1.8, 1.0, 0.75))


def casemate(at):
    l, z0, z1, h1, h2 = 8.4, -3.1, 3.5, 1.85, 3.75
    pierre, mur = 0xBDB4A2, 0x8A8E98
    murs_droits(at, 0, l, z0, z1, h1, mur, SCHISTE, sol=(0x8C867E, DALLES), gauche=False)
    berceau(at, 0, l, z0, z1, h1, h2, mur, SCHISTE)
    haut = profil_voute(z0, z1, h1, h2)
    mur_de_bout(at, 0, 1, haut, [(0.0, "schiste")], mur, SCHISTE, pierre)
    mur_de_bout(at, l, -1, haut, [(1.6, "schiste")], mur, SCHISTE, pierre)
    # Le mur du dehors et son embrasure : large dedans, une fente au bout. Le jour, et rien d'autre.
    xe, prof = 4.3, 1.5
    with durs(at):
        at.poly([(0, 0), (l, 0), (l, h1), (0, h1)], (0, 0, z0), (1, 0, 0), (0, 1, 0), mur, SCHISTE, trous=[[(xe - 0.85, 0.75), (xe + 0.85, 0.75), (xe + 0.85, 1.65), (xe - 0.85, 1.65)]])
    a, b = np.array([[-0.85, 0.75], [0.85, 0.75], [0.85, 1.65], [-0.85, 1.65]]), np.array([[-0.30, 0.98], [0.30, 0.98], [0.30, 1.48], [-0.30, 1.48]])
    for k in range(4):
        p = [(xe + a[k][0], a[k][1], z0), (xe + a[(k + 1) % 4][0], a[(k + 1) % 4][1], z0), (xe + b[(k + 1) % 4][0], b[(k + 1) % 4][1], z0 - prof), (xe + b[k][0], b[k][1], z0 - prof)]
        p = np.array(p)
        n = np.cross(p[1] - p[0], p[3] - p[0])
        t = np.array([[0, 1, 2], [0, 2, 3]])
        if n @ (np.array([xe, 1.2, z0 - prof / 2]) - p.mean(0)) < 0:
            n, t = -n, t[:, ::-1]
        at.lot(p, np.tile(n, (4, 1)), t, pierre, [(0, 0), (1.5, 0), (1.2, 1.5), (0.3, 1.5)], PIERRE, (1.5, 1.5, np.array([(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5)], float)))
    at.rect((xe - 0.31, 0.97, z0 - prof + 0.02), (0.62, 0, 0), (0, 0.52, 0), 0xFFFFFF, VITRE, carte=False, vitre=True)
    for x in (-0.12, 0.12):
        at.tube([(xe + x, 0.96, z0 - prof + 0.10), (xe + x, 1.50, z0 - prof + 0.10)], 0.016, 0x3A3E48, 6, METAL)
    at.ciel((xe, 1.23, z0 - prof + 0.18), (0, -0.05, 1), 0.55, 0.46, 60.0, 0xDCE8FF)
    at.projecteur((xe - 0.6, 2.6, z0 - prof - 2.4), (xe + 0.35, 0.0, 0.8), 900.0, 0xFFE6BC, 0.45, 0.2, 0.08, JOUR)
    for x in (2.1, 6.4):
        with at.ici((x, 0, 0.2)):
            arc_libre(at, 3.3, h1, h2, 0.42, 0.14, pierre, PIERRE, 16, 0.0, x)
    canon(at, xe, -1.75, math.pi / 2)
    # Des boulets bien rangés, que personne n'a jamais tirés.
    for k, (x, y, z) in enumerate([(5.55 + 0.21 * i, 0.10, -2.75 + 0.21 * j) for i in range(3) for j in range(3)] + [(5.655 + 0.21 * i, 0.255, -2.645 + 0.21 * j) for i in range(2) for j in range(2)] + [(5.76, 0.41, -2.54)]):
        at.boule((x, y, z), 0.105, mele(0x4A4E5A, 0x5E5A5A, alea(k)), 10, 7, METAL)
    at.solide((5.76, 0.25, -2.54), (0.66, 0.5, 0.66))
    # Les chaînes du mur du fond, et la paille du dernier locataire.
    for z in (-1.9, -1.2, -0.5):
        at.boite((l - 0.03, 1.32, z), (0.06, 0.16, 0.16), 0x4A4E58, style=METAL)
        at.tube([(l - 0.07 - 0.05 * math.sin(t), 1.32 + 0.065 * math.cos(t), z) for t in np.linspace(0, math.tau, 13)[:-1]], 0.012, 0x5A5E68, 5, METAL, True)
        chaine(at, (l - 0.10, 1.26, z), (l - 0.28 - 0.1 * alea(z), 0.35 + 0.22 * alea(z * 3), z + 0.18), 0.05, 12)
        at.tube([(l - 0.30 - 0.1 * alea(z) + 0.055 * math.cos(t), 0.30 + 0.22 * alea(z * 3), z + 0.18 + 0.055 * math.sin(t)) for t in np.linspace(0, math.tau, 12)[:-1]], 0.013, 0x5A5E68, 5, METAL, True)
    for i in range(70):
        a, r = alea(i * 1.31) * math.tau, math.sqrt(alea(i * 2.7))
        p = np.array([7.35 + 0.85 * r * math.cos(a), 0.03 + 0.05 * alea(i * 5.1), -2.25 + 0.62 * r * math.sin(a)])
        b = alea(i * 7.7) * math.tau
        d = np.array([math.cos(b), 0.12 * (alea(i) - 0.5), math.sin(b)]) * 0.20
        at.tube([p - d, p + d], 0.010, mele(0xE0BE68, 0xB8923E, alea(i * 3.9)), 3, UNI, bouts=False)
    # Les graffitis : des bateaux de marins anglais, des bâtons pour compter, un cœur, un cadran.
    f = Fresque(at, (6.74, 0.75, z0 + 0.004), (1, 0, 0), k=0.92)
    g = 0xD4D2CC

    def compte():
        for i in range(17):
            if i % 5 == 4:
                f.trait([(0.02 + 0.05 * (i - 4.4), 0.06), (0.02 + 0.05 * (i - 0.4), 0.22)], 0.012, g)
            else:
                f.trait([(0.05 * i, 0.05), (0.05 * i + 0.006, 0.23)], 0.010, g)

    def bateau():
        o = np.array([1.12, 0.10])
        q = lambda *k: [tuple(o + np.array(p) * 0.9) for p in k]
        f.trait(q((-0.30, 0.16), (-0.22, 0.02), (0.22, 0.02), (0.32, 0.18), (-0.30, 0.16)), 0.012, g)
        for m, h in ((-0.12, 0.62), (0.12, 0.54)):
            f.trait(q((m, 0.10), (m, h)), 0.011, g)
            f.trait(q((m - 0.12, h * 0.55), (m + 0.12, h * 0.55), (m + 0.08, h * 0.92), (m - 0.08, h * 0.92), (m - 0.12, h * 0.55)), 0.009, g)
        f.trait(q((0.32, 0.18), (0.50, 0.30)), 0.010, g)
    f.cote_a_cote([compte, bateau])
    f.texte("GOD SAVE MY SOUP", 0.60, 0.42, 34, g)
    f.texte("J'ai compté 1 243 cailloux. René W.", 0.62, 0.82, 24, g)
    for x in (1.0, 4.3, 7.4):
        with at.ici((x, 0, 0)):
            torche_murale(at, 1.60, 3.44, 1, 13.0)
    point(at, "canon", (4.3, 0, -0.45), (0, 0, -1))
    point(at, "graffitis", (6.9, 0, -2.15), (0, 0, -1))
    point(at, "chaines", (7.4, 0, -1.2), (1, 0, 0))
    point(at, "devant", (2.4, 0, 0.6), (1, 0, 0))


# --- Des salles rondes ------------------------------------------------------------------------------------------------------------------------

class Bouche:
    """Les mesures d'une galerie, pour `encadrer` (galeries.py)."""

    def __init__(self, sorte):
        self.demi, self.h1, self.h2, _, _ = reseau.SORTES[sorte]


def mur_rond(at, R, haut, portes, mur, pierre, nb=56, bas=0.0):
    """Un mur circulaire autour du repère, percé de galeries : `portes` = [(angle, sorte), …]."""
    portes = sorted((a % math.tau, s) for a, s in portes)
    b = [Bouche(s) for _, s in portes]
    dm = [math.asin(k.demi / R) for k in b]
    with durs(at):
        for i in range(len(portes)):
            j = (i + 1) % len(portes)
            a0, a1 = portes[i][0] + dm[i], portes[j][0] - dm[j]
            while a1 < a0:
                a1 += math.tau
            couronne(at, R, [(0.0, bas), (0.0, haut)], mur[0], mur[1], a0, a1, nb)
        for (a, _), l, d in zip(portes, b, dm):
            def seuil(s):
                u = math.sin((2 * s - 1) * d) * R
                return l.h1 + (l.h2 - l.h1) * math.sqrt(max(0.0, 1.0 - (u / l.demi) ** 2))
            at.nappe(lambda s, t: (R * math.cos(a + (2 * s - 1) * d), seuil(s) + (haut - seuil(s)) * t, R * math.sin(a + (2 * s - 1) * d)), 16, 2, mur[0], mur[1],
                     taille=(2 * d * R, haut - l.h1), uv=lambda s, t: ((a + (2 * s - 1) * d) * R, seuil(s) + (haut - seuil(s)) * t))
    for (a, s), l in zip(portes, b):
        encadrer(at, a, l, R, pierre, s)


# --- Sous le logis du château : le tombeau de pierres sèches, six mille ans d'âge ------------------------------------------------------------------

OCRE, OCRE_CLAIR = 0xB4552E, 0xE0A060


def dalle_dressee(at, x, z, angle, l, h, e=0.26, coul=0x8C8E92, k=0, y=0.0, gravure=None):
    """Une grande pierre plantée ; `angle` : la face gravée regarde par là."""
    with at.ici((x, y, z), angle):
        j = lambda i: 0.10 * (alea(k * 3.7 + i * 1.9) - 0.5)
        c = [(-l / 2, 0.0), (l / 2, 0.0), (l / 2 + j(1), h * 0.45), (l / 2 - 0.05 + j(2), h * 0.86), (l * 0.22 + j(3), h + j(4)), (-l * 0.25 + j(5), h - 0.05 + j(6)), (-l / 2 + 0.06 + j(7), h * 0.80), (-l / 2 + j(8), h * 0.40)]
        at.extruder(c, (0, 0, -e / 2), (1, 0, 0), (0, 1, 0), e, mele(coul, 0x6E7486, alea(k * 1.3)), TERRE, dos=True)
        at.solide((0, h / 2, 0), (l, h, e))
        if gravure:
            f = Fresque(at, (0, 0, e / 2 + 0.002), (1, 0, 0))
            f.at = _Direct(at)
            gravure(f, l, h)


class _Direct:
    """Peindre sur une pierre qui n'a pas d'image de lumière à elle : l'aplat garde sa propre lumière."""

    def __init__(self, at):
        self.at = at

    def poly(self, *a, **k):
        self.at.poly(*a, **k)

    def colle(self):
        pass

    def ecriteau(self, *a):
        self.at.ecriteau(*a)


def spirale(f, x, y, r, tours=2.6, large=0.035, coul=OCRE, sens=1):
    n = int(tours * 14)
    f.trait([(x + sens * r * (0.10 + 0.90 * k / n) * math.cos(tours * math.tau * k / n), y + r * (0.10 + 0.90 * k / n) * math.sin(tours * math.tau * k / n)) for k in range(n + 1)], large, coul)


def g_spirales(f, l, h):
    spirale(f, -l * 0.12, h * 0.60, l * 0.30)
    spirale(f, l * 0.22, h * 0.30, l * 0.20, 2.0, 0.028, OCRE_CLAIR, -1)


def g_crosses(f, l, h):
    for k in range(3):
        x = -l * 0.30 + l * 0.28 * k
        f.trait([(x, h * 0.22), (x, h * 0.62)] + [(x + 0.09 - 0.09 * math.cos(math.pi * j / 8), h * 0.62 + 0.09 * math.sin(math.pi * j / 8)) for j in range(1, 11)], 0.032, OCRE if k % 2 == 0 else OCRE_CLAIR)


def g_vagues(f, l, h):
    for k in range(6):
        y = h * (0.20 + 0.105 * k)
        f.trait([(-l * 0.34 + l * 0.68 * j / 12, y + 0.045 * (1 if j % 2 else -1)) for j in range(13)], 0.024, OCRE if k % 2 else OCRE_CLAIR)


def g_soleil(f, l, h):
    f.rond(0, h * 0.56, 0.16, coul=OCRE)
    f.rond(0, h * 0.56, 0.10, coul=OCRE_CLAIR)
    for k in range(12):
        a = math.tau * k / 12
        f.trait([(0.20 * math.cos(a), h * 0.56 + 0.20 * math.sin(a)), (0.32 * math.cos(a), h * 0.56 + 0.32 * math.sin(a))], 0.026, OCRE)
    for k in range(3):
        f.trait([(-0.22 + 0.22 * k, h * 0.12), (-0.22 + 0.22 * k, h * 0.22), (-0.16 + 0.22 * k, h * 0.26)], 0.024, OCRE_CLAIR)


def cairn(at):
    R, H, xc = 4.5, 2.95, 6.8
    pierre, mur = 0x9A9CA2, 0x7C8494
    # Les deux couloirs, couverts de grandes dalles.
    for x0, x1, sens in ((0.0, xc - R + 0.42, 1), (13.6, xc + R - 0.42, -1)):
        a, b = min(x0, x1), max(x0, x1)
        murs_droits(at, a, b, -1.46, 1.46, 2.90, mur, SCHISTE, sol=(0x8E8270, TERRE))
        with durs(at):
            at.rect((a, 2.90, 1.46), (0, 0, -2.92), (b - a, 0, 0), 0x6E7482, TERRE, carte=True)
        for k in range(3):
            x = a + (b - a) * (k + 0.5) / 3
            at.boite((x, 2.82, 0), ((b - a) / 3 - 0.08, 0.20, 2.92), mele(pierre, 0x6E7486, alea(k + a)), style=TERRE, biseau=0.03, sans="Y")
        mur_de_bout(at, x0, sens, [(-1.46, 0.0), (-1.46, 2.90), (1.46, 2.90), (1.46, 0.0)], [(0.0, "schiste")], mur, SCHISTE, pierre)
    with at.ici((xc, 0, 0)):
        cellules = [math.radians(d) for d in (58, 122, -58, -122)]
        dm = math.asin(1.46 / R)
        bords = sorted([(0.0, dm), (math.pi, dm)] + [(a % math.tau, 0.165) for a in cellules])
        with durs(at):
            for i, (a, d) in enumerate(bords):
                b, e = bords[(i + 1) % len(bords)]
                a0, a1 = a + d, b - e
                while a1 < a0:
                    a1 += math.tau
                couronne(at, R, [(0.0, 0.0), (0.0, H)], mur, SCHISTE, a0, a1, 60)
            at.poly([(R * 1.01 * math.sin(k * math.tau / 40), R * 1.01 * math.cos(k * math.tau / 40)) for k in range(40)], (0, 0, 0), (0, 0, 1), (1, 0, 0), 0x94866E, TERRE)
            # Au-dessus des bouches : la grande dalle qui porte tout.
            for a, d in bords:
                bas = 2.88 if d == dm else 1.72
                couronne(at, R, [(0.0, bas), (0.0, H)], mur, SCHISTE, a - d, a + d, 60)
        for a, d in bords:
            f, r = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
            b = np.stack([r, (0, 1, 0), np.cross(r, (0, 1, 0))], 1)
            w, bas = math.sin(d) * R, 2.88 if d == dm else 1.72
            with at.ici(f * (R * math.cos(d) - 0.10), base=b):
                at.boite((0, bas + 0.16, 0), (w * 2 + 0.70, 0.34, 0.34), 0x9EA0A6, style=TERRE, biseau=0.04)
                for m in (-1, 1):
                    at.boite((m * (w + 0.14), bas / 2, 0), (0.28, bas, 0.30), mele(0x9EA0A6, 0x7E8698, alea(a + m)), style=TERRE, biseau=0.03, fil=1)
                    at.solide((m * (w + 0.14), bas / 2, 0), (0.28, bas, 0.30))
        # La coupole en encorbellement : chaque assise avance un peu sur celle d'en dessous.
        n, y, e = 9, H, 0.0
        prof = [(0.0, H)]
        for k in range(n):
            de = (R - 0.62) * (math.sin(math.pi / 2 * (k + 1) / n) ** 1.6 - math.sin(math.pi / 2 * k / n) ** 1.6)
            prof += [(e + de, y), (e + de, y + 0.235)]
            e, y = e + de, y + 0.235
        with durs(at):
            for p, q in zip(prof[:-1], prof[1:]):
                couronne(at, R, [p, q], mur if p[0] == q[0] else fonce(mur, 0.25), SCHISTE if p[0] == q[0] else UNI, nb=40, v0=p[1])
        couronne(at, 0.62, [(0.0, y - 0.01), (0.0, y + 0.9)], mur, SCHISTE, nb=16)
        rai(at, 0, y + 0.88, 0, 0.55, y + 0.88, 85.0, 0xFFE9C4)
        # Quatre petites chambres, derrière leur porte de pierre.
        for i, a in enumerate(cellules):
            f, r = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
            b = np.stack([r, (0, 1, 0), -f], 1) if np.linalg.det(np.stack([r, (0, 1, 0), -f], 1)) > 0 else np.stack([-r, (0, 1, 0), -f], 1)
            w, l = 0.74, 1.75
            with at.ici(f * (R - 0.02), base=b):          # z regarde vers le centre
                with durs(at):
                    at.rect((-w, 0, -l), (2 * w, 0, 0), (0, 1.74, 0), 0x6E7688, SCHISTE)
                    at.rect((-w, 0, 0), (0, 0, -l), (0, 1.74, 0), 0x6E7688, SCHISTE)
                    at.rect((w, 0, -l), (0, 0, l), (0, 1.74, 0), 0x6E7688, SCHISTE)
                    at.rect((-w, 1.74, -l), (2 * w, 0, 0), (0, 0, l), 0x5E6678, TERRE)
                    at.rect((-w, 0.0, 0), (2 * w, 0, 0), (0, 0, -l), 0x8A7C68, TERRE)
                jarre(at, -0.34, 0, -1.30, 0.9, i)
                if i % 2:
                    jarre(at, 0.30, 0, -1.10, 0.62, i + 5)
                lampe_de_pierre(at, 0.28 if i % 2 == 0 else 0.0, 0, -0.75, 3.2)
                point(at, "chambre_%d" % (i + 1), (0, 0, 0.75), (0, 0, -1))
        # Les pierres gravées, entre les bouches, et la grande, debout au milieu.
        for i, (deg, g) in enumerate(((30, g_spirales), (90, g_vagues), (150, g_crosses), (-30, g_crosses), (-90, g_spirales), (-150, g_vagues))):
            a = math.radians(deg)
            dalle_dressee(at, (R - 0.20) * math.cos(a), (R - 0.20) * math.sin(a), math.atan2(-math.cos(a), -math.sin(a)), 1.05, 2.15 + 0.3 * alea(i), 0.30, k=i, gravure=g)
        dalle_dressee(at, 0.0, -1.0, 0.0, 0.92, 2.05, 0.30, 0xB4B0A6, 11, gravure=g_soleil)
        for k in range(9):
            a = math.tau * k / 9
            bloc(at, 0.62 * math.cos(a), 0.07, 0.55 + 0.62 * math.sin(a), (0.24, 0.18, 0.18), 0x8C8E92, k, TERRE)
        for k in range(5):
            at.boule((0.16 * math.cos(k * 1.3), 0.05, 0.55 + 0.16 * math.sin(k * 1.3)), 0.075, (0xF0803A, 0x4A3A3A, 0xE8602E, 0x3A3036, 0xF7B050)[k], 8, 5, LUMIERE if k % 2 == 0 else UNI)
        at.lampe((0, 0.22, 0.55), 9.0, 0xFF9A50, 0.16, perso=0.8, portee=6.0)
        # Une hache polie, un collier de perles vertes : posés là, et qu'on y laisse.
        at.extruder([(-0.05, 0.0), (0.05, 0.0), (0.065, 0.15), (0.045, 0.22), (-0.045, 0.22), (-0.065, 0.15)], (0.55, 0.02, -0.90), (1, 0, 0), (0, 0, 1), 0.035, 0x5E8A6E, MARBRE)
        for k in range(14):
            a = math.tau * k / 14
            at.boule((-0.62 + 0.13 * math.cos(a), 0.018, -0.82 + 0.10 * math.sin(a)), 0.016, 0x6EB89A, 6, 4)
        point(at, "pierre", (0.0, 0, 0.0), (0, 0, -1))
    point(at, "devant", (3.6, 0, 0.2), (1, 0, 0))


def jarre(at, x, y, z, k=1.0, graine=0, coul=None):
    coul = coul or (0xA86A4A, 0x8E5A44, 0xB87A54)[graine % 3]
    at.tour((x, y, z), [(0.0, 0.0), (0.07 * k, 0.0), (0.17 * k, 0.12 * k), (0.21 * k, 0.26 * k), (0.17 * k, 0.40 * k), (0.105 * k, 0.47 * k), (0.115 * k, 0.53 * k), (0.095 * k, 0.53 * k), (0.085 * k, 0.45 * k), (0.0, 0.42 * k)], coul, 16, POTERIE)
    at.tour((x, y, z), [(0.2115 * k, 0.24 * k), (0.2125 * k, 0.27 * k), (0.2080 * k, 0.30 * k)], clair(coul, 0.30), 16, UNI)


def lampe_de_pierre(at, x, y, z, force=5.0):
    """Une pierre creusée, un peu de graisse, une mèche : la plus vieille lampe du monde."""
    at.tour((x, y, z), [(0.09, 0.0), (0.13, 0.03), (0.12, 0.065), (0.07, 0.055), (0.0, 0.045)], 0x9A968C, 12, PIERRE)
    at.flamme((x, y + 0.055, z), 0.07)
    at.lampe((x, y + 0.24, z), force, 0xFFB45E, 0.05, perso=0.6, portee=5.0)


# --- Le Bout du Monde : un puits de vingt-trois mètres, et le tour qui descend -------------------------------------------------------------------------

def puits(at):
    R, H, r0 = 5.40, 23.4, 3.90
    pierre, mur, haut_du_mur = 0xCFC4A8, 0x7C869C, 27.2
    phi_a, phi_b = math.atan2(5.4, -0.8), math.atan2(-3.78, 3.86)
    # Le mur, en trois étages : celui du bas et celui du haut ont chacun leur galerie.
    mur_rond(at, R, 3.4, [(phi_b, "schiste")], (mur, SCHISTE), pierre, bas=-0.9)
    with durs(at):
        for y0, y1 in ((3.4, 8.4), (8.4, 13.4), (13.4, 18.4), (18.4, 23.4)):
            couronne(at, R, [(0.0, y0), (0.0, y1)], mur, SCHISTE, nb=56, v0=y0)
    with at.ici((0, H, 0)):
        mur_rond(at, R, haut_du_mur - H, [(phi_a, "schiste")], (mur, SCHISTE), pierre)
    for y in (8.4, 13.4, 18.4, haut_du_mur - 0.2):
        couronne(at, R, [(0.0, y - 0.22), (0.10, y - 0.12), (0.10, y + 0.10), (0.0, y + 0.16)], pierre, UNI, nb=56, lisse=False)
    # Le ciel, derrière sa grille.
    rc = 2.7
    with durs(at):
        couronne(at, R, [((R - rc) * (1 - math.cos(k * math.pi / 14)) / (1 - math.cos(math.pi / 2)), haut_du_mur + 1.7 * math.sin(k * math.pi / 14)) for k in range(8)], pierre, PIERRE, nb=48, v0=haut_du_mur)
    y = haut_du_mur + 1.7
    couronne(at, rc, [(0.0, y - 0.02), (0.0, y + 0.8)], pierre, PIERRE, nb=32)
    at.poly([(rc * math.cos(k * math.tau / 32), rc * math.sin(k * math.tau / 32)) for k in range(32)], (0, y + 0.8, 0), (1, 0, 0), (0, 0, 1), 0xFFFFFF, VITRE, carte=False, ombre=False)
    for k in range(7):
        u = -rc + 2 * rc * (k + 0.5) / 7
        w = math.sqrt(rc * rc - u * u)
        at.boite((u, y + 0.5, 0), (0.07, 0.10, 2 * w), 0x3E4650, style=METAL, biseau=0.0)
        at.boite((0, y + 0.5, u), (2 * w, 0.08, 0.06), 0x3E4650, style=METAL, biseau=0.0)
    at.ciel((0, y + 0.40, 0), (0, -1, 0), rc * 1.7, rc * 1.7, 1500.0, 0xDCE9FF)
    if not at.fantome:
        b, o = at.repere
        q = b @ np.array([0, y + 0.4, 0]) + o
        at.fiche.setdefault("rais", []).append([round(float(k), 2) for k in (*q, 2.0, y + 0.4)])
    # L'escalier : deux tours et demi le long du mur, un palier en haut, un en bas.
    palier = 0.36
    p0, tot = phi_a + palier, (phi_b - phi_a) % math.tau + 2 * math.tau - 2 * palier
    nb = 132
    ang = lambda k: p0 + tot * k / nb
    hau = lambda k: H * (1 - k / nb)
    pt = lambda r, a, yy: np.array([r * math.cos(a), yy, r * math.sin(a)])
    for k in range(nb):
        a0, a1, yy, yb = ang(k), ang(k + 1), hau(k + 1), hau(k)
        teinte = mele(0xC2B69A, 0xA89C82, alea(k * 1.7))
        p = np.array([pt(r0, a0, yy), pt(R, a0, yy), pt(R, a1, yy), pt(r0, a1, yy)])
        at.lot(p, np.tile((0, 1, 0), (4, 1)), [[0, 2, 1], [0, 3, 2]], teinte, [(0, k * 0.5), (1.5, k * 0.5), (1.5, k * 0.5 + 0.4), (0, k * 0.5 + 0.4)], PIERRE)
        n = np.array([-math.sin(a0), 0, math.cos(a0)])
        p = np.array([pt(r0, a0, yy), pt(R, a0, yy), pt(R, a0, yb), pt(r0, a0, yb)])
        t = [[0, 1, 2], [0, 2, 3]] if np.cross(p[1] - p[0], p[3] - p[0]) @ n > 0 else [[0, 2, 1], [0, 3, 2]]
        at.lot(p, np.tile(n, (4, 1)), t, clair(teinte, 0.12), [(0, 0), (1.5, 0), (1.5, 0.17), (0, 0.17)], UNI)
    lisse = lambda s: (p0 + tot * s, H * (1 - s))
    lg = tot * (r0 + R) / 2
    at.nappe(lambda s, t: pt(r0 - 0.12 + (R - r0 + 0.12) * t, lisse(s)[0], lisse(s)[1] - 0.42), 132, 1, 0x8E8878, PIERRE, taille=(lg, R - r0), carte=True, envers=True)
    # La rampe pour les pieds, et le parapet : un petit mur continu, que l'on ne saute pas.
    sol = lambda r, s, dy=0.0: pt(r, lisse(s)[0], lisse(s)[1] + dy)

    def tri(*p):
        b, o = at.repere
        if not at.fantome:
            at.sol.append(np.array(p, float).reshape(-1, 3) @ b.T + o)
    for k in range(nb):
        a, b = k / nb, (k + 1) / nb
        for q in ((sol(r0 - 0.1, a), sol(R + 0.05, a), sol(R + 0.05, b)), (sol(r0 - 0.1, a), sol(R + 0.05, b), sol(r0 - 0.1, b)),
                  (sol(r0, a, -0.4), sol(r0, b, -0.4), sol(r0, b, 1.5)), (sol(r0, a, -0.4), sol(r0, b, 1.5), sol(r0, a, 1.5)),
                  (sol(r0 - 0.1, a, -0.42), sol(R, b, -0.42), sol(R, a, -0.42)), (sol(r0 - 0.1, a, -0.42), sol(r0 - 0.1, b, -0.42), sol(R, b, -0.42))):
            tri(*q)
    for r, env, c in ((r0 + 0.02, True, pierre), (r0 - 0.20, False, pierre)):
        at.nappe(lambda s, t: sol(r, s, -0.30 + 1.22 * t if env else -0.42 + 1.34 * t), 132, 1, c, PIERRE, taille=(lg, 1.3), carte=True, envers=env)
    at.nappe(lambda s, t: sol(r0 + 0.07 - 0.32 * t, s, 0.98), 132, 1, clair(pierre, 0.12), UNI, taille=(lg, 0.32), carte=True, envers=True)
    for r, env in ((r0 + 0.07, True), (r0 - 0.25, False)):
        at.nappe(lambda s, t: sol(r, s, 0.90 + 0.08 * t), 132, 1, clair(pierre, 0.05), UNI, envers=env, carte=False)
    # Les deux paliers.
    for a0, a1, yy in ((phi_a - palier - 0.12, phi_a + palier, H),):
        n = 10
        c = [(r0 - 0.2, a0 + (a1 - a0) * k / n) for k in range(n + 1)] + [(R + 0.02, a1 - (a1 - a0) * k / n) for k in range(n + 1)]
        with durs(at):
            at.poly([(r * math.sin(a), r * math.cos(a)) for r, a in c], (0, yy, 0), (0, 0, 1), (1, 0, 0), 0xB4A88E, DALLES)
            at.poly([(r * math.cos(a), r * math.sin(a)) for r, a in c], (0, yy - 0.42, 0), (1, 0, 0), (0, 0, 1), 0x8E8878, PIERRE)
            at.nappe(lambda s, t: pt(r0 + 0.02, a0 + (a1 - a0) * s, yy + 0.98 * t), 10, 1, pierre, PIERRE, carte=False, envers=True)
            at.nappe(lambda s, t: pt(r0 - 0.20, a0 + (a1 - a0) * s, yy - 0.42 + 1.40 * t), 10, 1, pierre, PIERRE, carte=False, envers=False)
            at.nappe(lambda s, t: pt(r0 + 0.07 - 0.32 * t, a0 + (a1 - a0) * s, yy + 0.98), 10, 1, clair(pierre, 0.12), UNI, carte=False, envers=True)
            p = np.array([pt(r0 - 0.2, a0, yy - 0.42), pt(R, a0, yy - 0.42), pt(R, a0, yy + 1.5), pt(r0 - 0.2, a0, yy + 1.5)])
            m = np.array([-math.sin(a0), 0, math.cos(a0)])
            for v in (m, -m):
                t = [[0, 1, 2], [0, 2, 3]] if np.cross(p[1] - p[0], p[3] - p[0]) @ v > 0 else [[0, 2, 1], [0, 3, 2]]
                at.lot(p + v * 0.06, np.tile(v, (4, 1)), t, pierre, [(0, 0), (1.5, 0), (1.5, 1.9), (0, 1.9)], PIERRE)
    # En bas : l'eau noire, sa margelle, un seau qui pend depuis toujours.
    bassin = 2.45
    with durs(at):
        at.poly([(R * 1.01 * math.sin(k * math.tau / 48), R * 1.01 * math.cos(k * math.tau / 48)) for k in range(48)], (0, 0, 0), (0, 0, 1), (1, 0, 0), 0x9C9484, DALLES,
                trous=[[(bassin * math.sin(k * math.tau / 32), bassin * math.cos(k * math.tau / 32)) for k in range(32)]])
        couronne(at, bassin, [(0.0, -0.9), (0.0, 0.52)], 0x8A8A86, PIERRE, nb=32)
        at.tour((0, 0, 0), [(bassin + 0.34, 0.0), (bassin + 0.34, 0.44), (bassin + 0.40, 0.46), (bassin + 0.40, 0.56), (bassin - 0.04, 0.56), (bassin - 0.04, 0.50)], pierre, 32, PIERRE)
    at.poly([(z, x) for x, z in [(bassin * math.cos(k * math.tau / 32), bassin * math.sin(k * math.tau / 32)) for k in range(32)]], (0, -0.12, 0), (0, 0, 1), (1, 0, 0), 0x2E5A66, EAU)
    at.lots[-1]["uv"] = at.lots[-1]["uv"] * [0.25, 1.0 / bassin]
    b, o = at.repere
    if not at.fantome:                          # on ne tombe pas dans l'eau
        for k in range(20):
            a0, a1 = math.tau * k / 20, math.tau * (k + 1) / 20
            tri(pt(bassin, a0, 0.4), pt(bassin, a1, 0.4), pt(bassin, a1, 1.9))
            tri(pt(bassin, a0, 0.4), pt(bassin, a1, 1.9), pt(bassin, a0, 1.9))
    at.tube([(0, 2.55, 0), (0, y + 0.5, 0)], 0.022, 0x4A4E58, 5, METAL, bouts=False)
    at.tour((0, 1.55, 0), [(0.0, 0.0), (0.30, 0.0), (0.36, 0.62), (0.33, 0.62), (0.29, 0.06), (0.0, 0.06)], 0x8A6040, 18, BOIS)
    for h in (0.10, 0.50):
        at.tour((0, 1.55, 0), [(0.312 + 0.06 * h / 0.62, h - 0.03), (0.318 + 0.06 * h / 0.62, h + 0.03)], 0x4A4E58, 18, METAL)
    at.tube([(0.35 * math.cos(t), 2.15 + 0.42 * math.sin(t), 0) for t in np.linspace(0, math.pi, 11)], 0.014, 0x4A4E58, 5, METAL)
    # Les torches, de loin en loin.
    for k in range(9):
        a, yy = lisse((k + 0.5) / 9)
        with at.ici(pt(R - 0.02, a, yy), base=np.stack([[-math.sin(a), 0, math.cos(a)], [0, 1, 0], [-math.cos(a), 0, -math.sin(a)]], 1)):
            torche_murale(at, 1.75, 0.0, -1, 26.0)
    # Au bout du monde, il y a un banc, un écriteau, et la fin de l'écriteau.
    a = phi_b + 1.65
    with at.ici(pt(R - 0.50, a, 0), base=np.stack([[-math.sin(a), 0, math.cos(a)], [0, 1, 0], [-math.cos(a), 0, -math.sin(a)]], 1)):
        at.boite((0, 0.44, 0), (1.60, 0.06, 0.40), 0x9A7650, style=BOIS)
        for m in (-1, 1):
            at.boite((m * 0.60, 0.21, 0), (0.10, 0.42, 0.34), 0x8E8A80, style=PIERRE)
        at.solide((0, 0.23, 0), (1.60, 0.46, 0.40))
        with at.ici((0, 1.95, -0.40)):
            at.boite((0, 0, 0), (1.70, 0.62, 0.05), 0x7A5438, style=BOIS)
            at.ecriteau("LE BOUT DU MONDE", (0, 0.10, 0.032), 0.0, 66, 0xF6E8C4)
            at.ecriteau("Demi-tour conseillé", (0, -0.15, 0.032), 0.0, 42, 0xE8C888)
        point(at, "banc", (0, 0, 0.85), (0, 0, -1))
    a = phi_b + 2.62
    with at.ici(pt(R - 0.02, a, 0), base=np.stack([[-math.sin(a), 0, math.cos(a)], [0, 1, 0], [-math.cos(a), 0, -math.sin(a)]], 1)):
        vanne(at, 3)
    point(at, "eau", (3.4, 0, 0.6), (-1, 0, 0))
    q = pt(4.6, phi_b + 0.30, 0)
    point(at, "devant", q, (-1, 0, 0.6))


# --- Sous la Maine : le salon aux hublots -------------------------------------------------------------------------------------------------------------

def scaphandre(at, x, z, angle):
    """Un scaphandre d'autrefois, debout dans son coin. Il est vide. On a vérifié deux fois."""
    toile, cuivre = 0xB89A6A, 0xC98A4A
    with at.ici((x, 0, z), angle):
        for m in (-1, 1):
            at.boite((m * 0.13, 0.05, 0.05), (0.16, 0.10, 0.34), 0x5A5048, style=METAL, biseau=0.02)
            at.tube([(m * 0.13, 0.08, 0), (m * 0.135, 0.45, 0.01), (m * 0.11, 0.86, 0)], [0.085, 0.105, 0.125], toile, 10, TISSU)
            at.tube([(m * 0.26, 1.34, 0), (m * 0.36, 1.08, 0.04), (m * 0.34, 0.82, 0.12)], [0.085, 0.075, 0.062], toile, 9, TISSU)
            at.boule((m * 0.34, 0.76, 0.14), 0.065, 0x8A5A3A, 8, 6)
        at.tour((0, 0.80, 0), [(0.19, 0.0), (0.24, 0.16), (0.25, 0.40), (0.23, 0.56), (0.15, 0.62)], toile, 14, TISSU)
        at.tour((0, 1.36, 0), [(0.27, 0.0), (0.26, 0.05), (0.18, 0.10), (0.17, 0.13)], cuivre, 16, OR)
        at.tour((0, 1.47, 0), [(0.165, 0.0), (0.205, 0.10), (0.205, 0.20), (0.15, 0.32), (0.07, 0.375), (0.0, 0.385)], cuivre, 18, OR)
        for a, y, r in ((0.0, 1.60, 0.085), (1.35, 1.60, 0.065), (-1.35, 1.60, 0.065)):
            d = np.array([math.sin(a), 0, math.cos(a)])
            b = np.stack([(math.cos(a), 0, -math.sin(a)), d, (0, 1, 0)], 1).astype(float)
            at.tour(d * 0.185 + (0, y, 0), [(r, 0.0), (r, 0.035), (r * 0.78, 0.040), (r * 0.76, 0.022), (0.0, 0.022)], cuivre, 14, OR, base=b)
            at.poly([(r * 0.76 * math.cos(math.tau * k / 14), r * 0.76 * math.sin(math.tau * k / 14)) for k in range(14)], d * 0.2085 + (0, y, 0), (math.cos(a), 0, -math.sin(a)), (0, 1, 0), 0x2E5A62, METAL, carte=False)
        at.solide((0, 0.9, 0), (0.6, 1.8, 0.5))


def hublot_de_salon(at, x, z, m, r=0.74, y=1.62, epais=0.34):
    """Une ouverture ronde dans la coque, cerclée de laiton, et la rivière derrière."""
    c = -m
    fond = z + m * epais
    n = 28
    at.nappe(lambda s, t: (x + r * math.cos(s * math.tau), y + r * math.sin(s * math.tau), z + m * epais * t), n, 1, 0x4A6A6C, UNI, carte=False, envers=m > 0)
    b = np.stack([(1, 0, 0), (0, 0, c), (0, -c, 0)], 1).astype(float)
    at.tour((x, y, z), [(r + 0.17, -0.01), (r + 0.17, 0.035), (r + 0.10, 0.055), (r + 0.02, 0.055), (r - 0.03, 0.02), (r - 0.03, -0.06)], LAITON, n, OR, base=b)
    for k in range(12):
        a = math.tau * (k + 0.5) / 12
        at.boule((x + (r + 0.115) * math.cos(a), y + (r + 0.115) * math.sin(a), z + c * 0.052), (0.026, 0.026, 0.018), clair(LAITON, 0.2), 7, 4, OR)
    at.ciel((x, y, z + m * 0.05), (0, 0, c), r * 1.5, r * 1.5, 13.0, 0x7FE0D0, LAMPES)


def hublot(at):
    l, z0, z1, h1, h2 = 11.0, -2.6, 2.6, 2.45, 3.55
    coque, r, y = 0x47706E, 0.74, 1.55
    xs = (2.45, 5.5, 8.55)
    trous = lambda sens: [[(sens * x + r * math.cos(math.tau * k / 28), y + r * math.sin(math.tau * k / 28)) for k in range(28)] for x in xs]
    with durs(at):
        for z, sens in ((z0, 1), (z1, -1)):
            at.poly([(0, 0), (sens * l, 0), (sens * l, h1), (0, h1)], (0, 0, z), (sens, 0, 0), (0, 1, 0), coque, FONTE, trous=trous(sens))
        at.rect((0, 0, z0), (0, 0, z1 - z0), (l, 0, 0), 0x8A5E3C, PARQUET, carte=True)
    berceau(at, 0, l, z0, z1, h1, h2, coque, FONTE)
    for x, sens in ((0.0, 1), (l, -1)):
        mur_de_bout(at, x, sens, profil_voute(z0, z1, h1, h2), [(0.0, "cuvelage")], coque, FONTE, 0x5E8280)
    for x in (0.55, 4.0, 7.0, 10.45):
        with at.ici((x, 0, 0)):
            arc_libre(at, z1, h1, h2, 0.16, 0.13, 0x5E8886, METAL, 16, 0.0, x)
    # Dehors, la Maine : une boîte d'eau autour du salon, où passe ce qui doit passer.
    for m, z in ((-1, z0), (1, z1)):
        for x in xs:
            hublot_de_salon(at, x, z, m, r, y)
        g, zz = 4.6, z + m * 0.36
        s = -m
        at.rect((l / 2 - s * 30.0, -9.0, z + m * (0.36 + g)), (s * 60.0, 0, 0), (0, 22.0, 0), 0x2E7A74, RIVIERE, carte=False, vitre=True, ombre=False, coupe=30.0)
        at.lots[-1]["uv"] = at.lots[-1]["uv"] + [0.0, -9.0]
        for k in range(26):                    # des herbes, tout près de la vitre, et des galets
            x = l * (k + 0.5) / 26 + 0.3 * (alea(k + m) - 0.5)
            h = 0.5 + 1.1 * alea(k * 3.1 + m)
            zp = z + m * (0.75 + 1.4 * alea(k * 1.7 + m))
            q = [np.array([x + 0.10 * math.sin(j * 1.1 + k), -0.6 + h * j / 5, zp]) for j in range(6)]
            for a, b in zip(q[:-1], q[1:]):
                j = (a[1] + 0.6) / h
                w = 0.055 * (1 - 0.8 * j)
                p = np.array([a + (-w, 0, 0), a + (w, 0, 0), b + (w * 0.8, 0, 0), b + (-w * 0.8, 0, 0)])
                at.lot(p, np.tile((0, 0, -m), (4, 1)), [[0, 1, 2], [0, 2, 3]] if m < 0 else [[0, 2, 1], [0, 3, 2]], mele(0x2E8A62, 0x58B070, j), None, LUEUR, None, True, False)
        at.nappe(lambda s_, t: (l / 2 - 20.0 + 40.0 * s_, -0.62 + 0.18 * bruit3([s_ * 30, t * 4 + m, 1.0]), zz + m * g * t), 40, 5, 0x5E7A58, LUEUR, carte=False, envers=m < 0, ombre=False)
        for k in range(16):
            at.boule((l * alea(k * 2.3 + m), -0.55, z + m * (0.7 + 1.6 * alea(k * 4.1))), (0.10 + 0.14 * alea(k), 0.09, 0.10 + 0.10 * alea(k * 3)), mele(0x7A8A78, 0x4E6A60, alea(k * 5.7)), 8, 5, LUEUR)
    # Le mobilier du capitaine : une banquette, une table de cartes, une longue-vue, le scaphandre.
    for x0, x1 in ((1.35, 3.55), (7.45, 9.65)):
        x, w = (x0 + x1) / 2, x1 - x0
        at.boite((x, 0.20, -2.20), (w, 0.40, 0.56), 0x6A4430, style=BOIS, sans="yz")
        at.coussin((x, 0.45, -2.18), (w - 0.04, 0.16, 0.56), 0x9A2E40, style=VELOURS, n=5.0, nu=16, nv=6)
        at.solide((x, 0.26, -2.22), (w, 0.52, 0.60))
    table_bois(at, (5.5, 0, 1.62), (1.70, 0.80, 0.86), 0x7A4E34)
    at.solide((5.5, 0.4, 1.62), (1.70, 0.80, 0.86))
    at.boite((5.42, 0.806, 1.60), (1.10, 0.012, 0.66), 0xEFE2BE, biseau=0.0)
    f = Fresque(_Direct(at), (5.42, 0.813, 1.60), (1, 0, 0), (0, 0, -1))
    f.aplat([(-0.55, -0.10), (-0.30, -0.02), (0.0, -0.06), (0.28, 0.06), (0.55, 0.02), (0.55, 0.13), (0.28, 0.17), (0.0, 0.05), (-0.30, 0.09), (-0.55, 0.01)], 0x6EB0C0)
    f.trait([(-0.20, 0.20), (-0.17, -0.20)], 0.008, 0xC0504A)
    f.rond(0.10, 0.02, 0.022, coul=0xC0504A)
    with at.ici((6.05, 0.80, 1.42), 0.5):
        at.tube([(-0.16, 0.035, 0), (0.02, 0.035, 0), (0.02, 0.035, 0), (0.17, 0.035, 0)], [0.022, 0.024, 0.030, 0.032], LAITON, 10, OR)
    lampe_tempete(at, 4.86, 0.80, 1.86, 5.0, coul=0xFFC080)
    scaphandre(at, 0.85, 2.02, math.pi - 0.5)
    # Le périscope, au milieu du salon, et sa plaque.
    x = 5.5
    at.tour((x, 0, -0.95), [(0.20, 0.0), (0.20, 0.03), (0.075, 0.06), (0.060, 1.30), (0.085, 1.33), (0.085, 1.62), (0.060, 1.66), (0.055, h2 - 0.18), (0.14, h2 - 0.14), (0.14, h2)], LAITON, 16, OR)
    at.tube([(x - 0.26, 1.42, -0.95), (x + 0.26, 1.42, -0.95)], 0.020, 0x3A3036, 8, UNI)
    at.boite((x, 1.52, -0.83), (0.15, 0.10, 0.10), 0x3A3036, biseau=0.02)
    at.colonne_solide(x, 0, -0.95, 0.16, 2.0)
    affiche_des_poissons(at, 10.0, 1.62, z1 - 0.012)
    for x in (2.45, 8.55):
        at.tube([(x, h2 - 0.02, 0), (x, h2 - 0.42, 0)], 0.012, LAITON, 6, OR)
        at.tour((x, h2 - 0.62, 0), [(0.0, -0.03), (0.09, 0.0), (0.13, 0.08), (0.10, 0.18), (0.05, 0.21)], 0xFFE6B8, 14, LUMIERE, vitre=True)
        at.lampe((x, h2 - 0.70, 0), 13.0, 0xFFCB8A, 0.10, perso=0.8, portee=7.0)
    point(at, "vitre", (5.5, 0, 0.75), (0, 0, 1))
    point(at, "periscope", (5.5, 0, -0.35), (0, 0, -1))
    point(at, "scaphandre", (1.35, 0, 1.45), (-0.6, 0, 0.7))
    point(at, "banquette", (2.45, 0, -1.55), (0, 0, -1))
    point(at, "devant", (2.0, 0, 0), (1, 0, 0))


def affiche_des_poissons(at, x, y, z):
    """Une planche d'école : les poissons de la Maine, et celui dont on ne dit pas la taille."""
    f = Fresque(at, (x, y - 0.55, z), (-1, 0, 0))
    f.aplat([(-0.42, 0.0), (0.42, 0.0), (0.42, 1.06), (-0.42, 1.06)], 0xF2E8CC)
    f.aplat([(-0.38, 0.04), (0.38, 0.04), (0.38, 0.92), (-0.38, 0.92)], 0xBFE0DC)

    def poisson(cx, cy, k, c1, c2):
        def dessin():
            f.aplat([(cx + 0.09 * k, cy), (cx + 0.15 * k, cy + 0.045 * k), (cx + 0.15 * k, cy - 0.045 * k)], c2)
            f.rond(cx, cy, 0.105 * k, 0.045 * k, c1)
            f.aplat([(cx - 0.02 * k, cy + 0.038 * k), (cx + 0.05 * k, cy + 0.038 * k), (cx + 0.03 * k, cy + 0.070 * k)], c2)
            f.rond(cx - 0.065 * k, cy + 0.010 * k, 0.010 * k, coul=0x22202C, segs=8)
        return dessin
    f.cote_a_cote([poisson(-0.18, 0.80, 1.0, 0x8AA060, 0x5E7A40), poisson(0.18, 0.80, 1.0, 0xE8943C, 0xC0602A), poisson(-0.18, 0.60, 1.0, 0x9AA8B8, 0x5E7088), poisson(0.18, 0.60, 1.0, 0xC8B45A, 0x8E7A34), poisson(-0.05, 0.26, 2.6, 0x4E5A5E, 0x2E3A44)])
    f.texte("LES POISSONS DE LA MAINE", 0.0, 0.985, 26, 0x2E3A4A)
    for a, b, t in ((-0.18, 0.715, "brochet"), (0.18, 0.715, "carpe"), (-0.18, 0.515, "sandre"), (0.18, 0.515, "tanche"), (0.0, 0.09, "LUI")):
        f.texte(t, a, b, 20 if t != "LUI" else 34, 0x2E3A4A)


# --- Sous l'abbaye du Ronceray : trois absidioles, et des ronces -----------------------------------------------------------------------------------------

def ronce(at, pts, r=0.030, graine=0, feuilles=True, fleurs=0.35, coul=0x5E4A34, brins=3):
    """Une ronce : des tiges qui serpentent ensemble, des épines, des feuilles, des mûres et quelques roses."""
    p = np.asarray(pts, float)
    for j in range(1, brins):                      # les plus jeunes s'enroulent autour de la grosse
        e = np.array([[0.16 * math.sin(k * 1.9 + j * 2.1 + graine), 0.10 * math.cos(k * 1.3 + j), 0.16 * math.cos(k * 1.7 + j * 1.3 + graine)] for k in range(len(p))]) * np.linspace(0.3, 1.5, len(p))[:, None]
        q = p + e
        q[:, 1] = np.maximum(q[:, 1], 0.05)
        ronce(at, q, r * (0.62 - 0.12 * j), graine + 31.7 * j, feuilles, fleurs, clair(coul, 0.10 * j), 1)
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(6, int(long[-1] / 0.16))
    u = np.linspace(0, long[-1], n)
    q = np.stack([np.interp(u, long, p[:, k]) for k in range(3)], 1)
    for k in range(1, n - 1):
        q[k] += [0.05 * math.sin(k * 0.9 + graine), 0.045 * math.sin(k * 1.3 + graine * 2), 0.05 * math.cos(k * 1.1 + graine)]
    ray = r * (1.0 - 0.75 * np.linspace(0, 1, n))
    at.tube(q, list(ray), coul, 6, BOIS, bouts=False)
    for k in range(1, n - 1):
        d = _unit(q[k + 1] - q[k - 1])
        a = alea(k * 3.3 + graine) * math.tau
        c = _unit(np.cross(d, (0.31, 0.9, 0.2)))
        e = c * math.cos(a) + np.cross(d, c) * math.sin(a)
        at.tube([q[k], q[k] + e * (ray[k] + 0.030)], [ray[k] * 0.42, 0.001], 0x8E5A44, 4, UNI, bouts=False)
        if feuilles and (k % 2 == 0 or r < 0.028):
            for m in (-1, 1):
                feuille(at, q[k], _unit(e * m + d * 0.4 + np.array([0, 0.2, 0])), 0.13 + 0.07 * alea(k + m + graine), 0.085, mele(0x4E8A46, 0x8AAE4E, alea(k * 1.9 + graine + m)), 0.3)
        if alea(k * 7.1 + graine) < fleurs * 0.35:
            rose(at, q[k] + e * (ray[k] + 0.045), e, 0.050, (0xF0A0B0, 0xF7E6E0, 0xD85A78)[k % 3])
        elif alea(k * 5.3 + graine) < fleurs * 0.4:
            b = q[k] + e * (ray[k] + 0.035)
            for j in range(5):
                at.boule(b + 0.014 * np.array([math.cos(j * 1.26), 0.6 * (j % 2), math.sin(j * 1.26)]), 0.014, 0x3E2650, 6, 4)


def rose(at, p, d, r, coul):
    d = _unit(d)
    c = _unit(np.cross(d, (0.2, 0.9, 0.3)))
    e = np.cross(d, c)
    for rang, (k, h) in enumerate(((1.0, 0.0), (0.68, 0.25), (0.38, 0.42))):
        n = 5
        for j in range(n):
            a = math.tau * (j + 0.5 * rang) / n
            u = c * math.cos(a) + e * math.sin(a)
            v = np.cross(d, u)
            pts = np.array([p + d * h * r, p + u * k * r * 0.7 - v * k * r * 0.42 + d * (h + 0.22) * r, p + u * k * r * 1.05 + d * (h + 0.34) * r, p + u * k * r * 0.7 + v * k * r * 0.42 + d * (h + 0.22) * r])
            at.lot(pts, np.tile(_unit(d + u * 0.3), (4, 1)), [[0, 1, 2], [0, 2, 3]], mele(coul, 0xFFFFFF, 0.10 * rang), None, UNI)
            at.lot(pts, np.tile(-_unit(d + u * 0.3), (4, 1)), [[0, 2, 1], [0, 3, 2]], fonce(coul, 0.1), None, UNI)


def ronceray(at):
    pierre, mur = 0xD2C8B0, 0xC2B8A2
    xs, zs, h1, fl = [0.0, 3.0, 6.0], [-4.5, -1.5, 1.5, 4.5], 1.95, 1.35
    voutes_d_aretes(at, xs, zs, h1, fl, mur, PIERRE)
    lx, lz = haut_d_arcades(xs, h1, fl), haut_d_arcades(zs, h1, fl)
    mur_en_long(at, zs[0], 1, lx, mur, PIERRE)
    mur_en_long(at, zs[-1], -1, lx, mur, PIERRE)
    mur_de_bout(at, 0.0, 1, lz, [(0.0, "tuffeau")], mur, PIERRE, pierre)
    # Les trois absidioles, chacune sa petite fenêtre bleue.
    q, sol = list(lz), [(-4.5, 0.0), (4.5, 0.0), (4.5, 6.0)]
    for z, r in ((3.0, 0.95), (0.0, 1.20), (-3.0, 0.95)):
        q += [(z + r, 0.0), (z + r, 1.70)] + [(z + r * math.cos(math.pi * k / 12), 1.70 + (h1 + fl - 0.42 - 1.70) * math.sin(math.pi * k / 12)) for k in range(1, 12)] + [(z - r, 1.70), (z - r, 0.0)]
        sol += [(z + r * math.cos(math.pi * k / 12), 6.0 + r * math.sin(math.pi * k / 12)) for k in range(13)]
    sol.append((-4.5, 6.0))
    with durs(at):
        at.poly([(z, y) for z, y in q], (6.0, 0, 0), (0, 0, 1), (0, 1, 0), mur, PIERRE)
        at.poly(sol, (0, 0, 0), (0, 0, 1), (1, 0, 0), 0xA89E8C, DALLES)
        for z, r in ((3.0, 0.95), (0.0, 1.20), (-3.0, 0.95)):
            h = h1 + fl - 0.42 - 1.70
            at.nappe(lambda s, t: (6.0 + r * math.sin(math.pi * s), 1.70 * t, z - r * math.cos(math.pi * s)), 16, 1, pierre, PIERRE, taille=(r * math.pi, 1.70), carte=True)
            at.nappe(lambda s, t: (6.0 + r * math.sin(math.pi * s) * math.cos(t * math.pi / 2), 1.70 + h * math.sin(t * math.pi / 2), z - r * math.cos(math.pi * s) * math.cos(t * math.pi / 2)), 16, 6, 0xC9BFA8, UNI, taille=(r * math.pi, 1.5), carte=True)
    for z, r in ((3.0, 0.95), (-3.0, 0.95)):
        at.boite((6.0 + r - 0.03, 1.35, z), (0.10, 0.92, 0.42), pierre, style=UNI)
        at.poly([(-0.14, -0.36), (0.14, -0.36), (0.14, 0.22)] + [(0.14 * math.cos(math.pi * k / 8), 0.22 + 0.14 * math.sin(math.pi * k / 8)) for k in range(1, 8)] + [(-0.14, 0.22)], (6.0 + r - 0.088, 1.35, z), (0, 0, 1), (0, 1, 0), 0x7EB4F0, LUMIERE, carte=False)
        at.ciel((6.0 + r - 0.12, 1.35, z), (-1, -0.1, 0), 0.26, 0.60, 6.0, 0x9CC4FF)
    for i, z in enumerate((-1.5, 1.5)):
        colonne(at, 3.0, z, 0.21, h1, pierre, 2 if i else 1)
    for z in (-1.5, 1.5):                         # les colonnes jumelles, devant l'absidiole du milieu
        colonne(at, 5.72, z * 0.98, 0.15, h1, pierre, 0, 0.24)
    for z in (-3.0, 0.0, 3.0):
        with at.ici((3.0, 0, z)):
            arc_libre(at, 1.5, h1, h1 + fl, 0.30, 0.09, pierre, PIERRE, 12, None, z)
    for m in (-1, 1):
        culot(at, 3.0, h1, m * 4.5, (0, -m), pierre)
    # La Vierge du Ronceray : on l'aurait trouvée, dit la légende, dans une crypte sous les ronces.
    with at.ici((6.55, 0, 0)):
        at.boite((0, 0.42, 0), (0.62, 0.84, 0.62), pierre, style=PIERRE, sans="y")
        at.boite((0, 0.87, 0), (0.74, 0.07, 0.74), clair(pierre, 0.2), style=UNI)
        at.solide((0, 0.5, 0), (0.74, 1.0, 0.74))
        bois = 0x8A6A4A
        at.tour((0, 0.905, 0), [(0.21, 0.0), (0.20, 0.10), (0.165, 0.34), (0.150, 0.52), (0.165, 0.64), (0.10, 0.74), (0.055, 0.76)], 0x3F5FA8, 14, TISSU)
        at.tour((-0.035, 0.915, 0), [(0.185, 0.0), (0.165, 0.12), (0.135, 0.36), (0.125, 0.52), (0.10, 0.66)], 0xB0483E, 14, TISSU)
        at.boule((-0.02, 1.735, 0), (0.072, 0.088, 0.072), 0xE8C4A0, 12, 8)
        at.nappe(lambda s, t: (0.012 + 0.095 * math.cos(math.pi * (0.40 + 1.20 * s) + math.pi) * (1 + 0.45 * t), 1.845 - 0.26 * t ** 1.3, 0.095 * math.sin(math.pi * (0.40 + 1.20 * s) + math.pi) * (1 + 0.55 * t)), 14, 5, 0xF0EAD8, TISSU, carte=False, envers=True)
        at.tour((-0.135, 1.36, 0.07), [(0.065, 0.0), (0.055, 0.11), (0.040, 0.16)], 0xE8D8A8, 10, TISSU)
        at.boule((-0.145, 1.565, 0.07), 0.045, 0xE8C4A0, 10, 7)
        at.tube([(-0.08, 1.50, -0.13), (-0.17, 1.38, -0.05), (-0.16, 1.36, 0.06)], 0.026, 0x3F5FA8, 7, TISSU)
        for k in range(12):
            a = math.tau * k / 12
            at.boite((0.075, 1.75 + 0.17 * math.sin(a), 0.17 * math.cos(a)), (0.008, 0.022, 0.022), OR_ROI, style=OR, base=rot((1, 0, 0), a), biseau=0.0)
    for z in (-0.62, 0.62):
        cierges(at, 6.25, 0.0, z, 6, 0.15, z * 7, 5.5, 0.7)
    # Les ronces sont entrées par la voûte. Elles n'ont pas demandé.
    ronce(at, [(1.5, h1 + fl + 0.05, -3.0), (1.7, 2.6, -2.7), (2.5, 2.2, -2.0), (2.75, 1.2, -1.75), (3.05, 0.25, -1.95), (3.6, 0.10, -2.8)], 0.050, 1)
    ronce(at, [(1.5, h1 + fl + 0.05, -3.0), (1.1, 2.4, -3.6), (0.9, 1.4, -4.2), (1.6, 0.5, -4.3), (2.6, 0.12, -3.9)], 0.045, 4)
    ronce(at, [(1.5, h1 + fl + 0.05, -3.0), (2.6, 2.9, -3.7), (4.0, 2.7, -4.0), (5.2, 2.0, -4.25), (5.6, 0.9, -3.95), (5.9, 0.25, -3.3)], 0.045, 7)
    ronce(at, [(4.5, 3.15, 0.0), (5.3, 2.75, -0.5), (5.85, 2.2, -1.0), (6.1, 1.3, -1.02), (6.35, 0.35, -0.85), (6.7, 0.12, -0.6)], 0.035, 9, fleurs=0.9)
    ronce(at, [(4.5, 3.15, 0.0), (5.2, 2.85, 0.6), (5.80, 2.3, 1.05), (6.15, 1.5, 1.0), (6.5, 0.5, 0.86), (6.8, 0.10, 0.5)], 0.035, 13, fleurs=0.9)
    ronce(at, [(4.5, 3.2, 3.0), (4.1, 2.5, 3.6), (3.4, 1.7, 4.3), (2.4, 1.0, 4.35), (1.4, 0.35, 4.2), (0.7, 0.10, 3.7)], 0.045, 17)
    ronce(at, [(4.5, 3.2, 3.0), (3.6, 2.6, 2.3), (3.05, 1.8, 1.78), (2.8, 0.8, 1.62), (2.5, 0.15, 2.1)], 0.040, 21)
    for x, y, z, r in ((1.5, h1 + fl - 0.03, -3.0, 0.30), (4.5, h1 + fl - 0.03, 3.0, 0.22)):
        rai(at, x, y, z, r, 3.2, 13.0 if r > 0.25 else 8.0, 0xDCEBFF)
    for i, (x, z) in enumerate(((0.5, 1.9), (4.4, -1.0), (0.6, -1.8))):
        cierges(at, x, 0.0, z, 4, 0.14, i * 9.1, 4.0, 0.6)
    point(at, "statue", (5.1, 0, 0.0), (1, 0, 0))
    point(at, "ronces", (2.6, 0, -2.5), (0, 0, -1))
    point(at, "chapiteau", (2.3, 0, 0.9), (0.6, 0, 0.6))
    point(at, "devant", (1.6, 0, 0), (1, 0, 0))


# --- Les caves de la confrérie ------------------------------------------------------------------------------------------------------------------------------

def pressoir(at, x, z):
    """Un vieux pressoir : la vis, la cage, et deux siècles de courbatures."""
    b = 0x8A6040
    at.boite((x, 0.22, z), (1.70, 0.30, 1.70), fonce(b, 0.1), style=BOIS)
    at.tour((x, 0.37, z), [(0.86, 0.0), (0.86, 0.10), (0.80, 0.10), (0.80, 0.04)], b, 20, BOIS)
    for k in range(26):
        a = math.tau * k / 26
        at.boite((x + 0.62 * math.cos(a), 0.82, z + 0.62 * math.sin(a)), (0.045, 0.80, 0.115), mele(b, 0xA87C50, alea(k)), angle=-a, style=BOIS, biseau=0.0, fil=1)
    for y in (0.60, 1.04):
        at.tour((x, y, z), [(0.65, -0.025), (0.66, -0.025), (0.66, 0.025), (0.65, 0.025)], 0x4A4E58, 26, METAL)
    at.boite((x, 1.32, z), (1.02, 0.14, 0.30), fonce(b, 0.05), style=BOIS)
    at.tour((x, 1.30, z), [(0.085 if k % 2 else 0.068, 0.045 * k) for k in range(30)], 0x5A5E68, 12, METAL, angle_vif=-1.0)
    at.boite((x, 2.52, z), (1.96, 0.26, 0.34), b, style=BOIS)
    for m in (-1, 1):
        at.boite((x + m * 0.88, 1.32, z), (0.20, 2.30, 0.26), fonce(b, 0.08), style=BOIS, fil=1)
    at.tube([(x - 0.85, 1.66, z - 0.40), (x + 0.85, 1.66, z + 0.40)], 0.035, 0x9A7650, 8, BOIS)
    at.solide((x, 1.0, z), (1.9, 2.0, 1.5))


def foudre(at, x, z, r, l, cote, etiquette, k=0):
    """Un très gros tonneau, couché, sa face ronde vers l'allée ; un robinet et une ardoise."""
    b = mele(0x8E5E38, 0x7A4E30, alea(k))
    y = r + 0.24
    base = np.stack([[1, 0, 0], [0, 0, cote], [0, -cote, 0]], 1).astype(float)
    at.tour((x, y, z), [(0.0, l / 2 - 0.06), (r * 0.84, l / 2 - 0.06), (r * 0.84, l / 2), (r * 0.90, l / 2), (r, 0.0), (r * 0.90, -l / 2)][::-1], b, 26, BOIS, base=base)
    for q in (-0.42, -0.24, 0.24, 0.42):
        rr = r * (1.0 - 0.41 * q * q) + 0.004
        at.tour((x, y, z), [(rr, l * q - 0.035), (rr + 0.010, l * q - 0.030), (rr + 0.010, l * q + 0.030), (rr, l * q + 0.035)], 0x4A4E58, 26, METAL, base=base)
    f = z + cote * (l / 2 - 0.045)
    for u in (-0.5, 0.0, 0.5):
        h = math.sqrt(max(0, (r * 0.84) ** 2 - (u * r) ** 2))
        at.boite((x + u * r, y, f), (0.008, 2 * h, 0.012), fonce(b, 0.35), biseau=0.0)
    at.boite((x, y - r * 0.12, f + cote * 0.02), (r * 1.62, 0.13, 0.06), clair(b, 0.08), style=BOIS)
    at.tube([(x, y - r * 0.60, f), (x, y - r * 0.60, f + cote * 0.14), (x, y - r * 0.60 - 0.08, f + cote * 0.16)], 0.020, LAITON, 8, OR)
    at.boite((x, y - r * 0.60 + 0.05, f + cote * 0.09), (0.10, 0.018, 0.02), LAITON, style=OR, biseau=0.0)
    with at.ici((x, y + r * 0.34, f + cote * 0.02), 0.0 if cote > 0 else math.pi):
        at.boite((0, 0, 0), (0.62, 0.26, 0.03), 0x2A3A36, biseau=0.004)
        for i, t in enumerate(etiquette):
            at.ecriteau(t, (0, 0.05 - 0.10 * i if len(etiquette) > 1 else 0.0, 0.018), 0.0, 34 if i == 0 else 24, 0xF4F1E4)
    for u in (-0.62, 0.62):
        at.boite((x + u * r, 0.14, z), (0.20, 0.30, l * 0.86), 0x6A4C34, style=BOIS)
    at.solide((x, r + 0.2, z), (r * 1.9, 2 * r + 0.4, l))


def boule_de_fort(at, x, y, z, a=0.0, coul=0x7A4A2E):
    """La boule de fort : un côté faible, un côté fort, un cerclage de fer. Elle ne va jamais droit, et c'est voulu."""
    b = rot_y(a) @ rot((0, 0, 1), 0.25)
    at.boule((x, y + 0.105, z), (0.105, 0.105, 0.085), coul, 16, 10, BOIS, base=b)
    at.tour((x, y + 0.105, z), [(0.1045, -0.040), (0.1090, -0.035), (0.1090, 0.035), (0.1045, 0.040)], 0x8A929C, 18, METAL, base=b @ np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float))


def caves(at):
    l, z0, z1, h1, h2 = 17.0, -4.0, 3.6, 1.60, 4.20
    roche, sol = 0xDCCBA6, 0xB8A88A
    murs_droits(at, 0, l, z0, z1, h1, roche, TERRE, sol=(sol, DALLES))
    berceau(at, 0, l, z0, z1, h1, h2, roche, TERRE)
    haut = profil_voute(z0, z1, h1, h2)
    mur_de_bout(at, 0, 1, haut, [(0.0, "vigneron")], roche, TERRE)
    mur_de_bout(at, l, -1, haut, [], roche, TERRE)
    for x in (4.2, 8.5, 12.8):
        with at.ici((x, 0, (z0 + z1) / 2)):
            arc_libre(at, (z1 - z0) / 2, h1, h2, 0.50, 0.16, clair(C_TUFFEAU, 0.1), TUFFEAU, 18, 0.0, x)
    # Les foudres, le long du mur : chacun son nom de cru, à la craie.
    for k, t in enumerate((("LE PETIT", "vif, bavard"), ("LE GRAND", "se prend pour un duc"), ("1480", "ne pas réveiller"), ("L'OUBLIÉ", "on ne sait plus"), ("L'EAU", "pour les invités"))):
        foudre(at, 2.4 + 2.15 * k + (0.0 if k < 1 else 0.35), -3.05, 0.88, 1.55, 1, t, k)
    # Le comptoir de la confrérie, ses étagères, ses verres.
    x = 5.9
    at.boite((x, 0.52, 1.72), (3.10, 1.04, 0.52), 0x7A5238, style=BOIS, sans="y")
    at.boite((x, 1.07, 1.70), (3.34, 0.07, 0.74), 0x9A6A44, style=BOIS)
    for k in range(5):
        at.boite((x - 1.24 + 0.62 * k, 0.54, 1.452), (0.50, 0.74, 0.03), 0x8A5E40, style=BOIS)
    at.solide((x, 0.55, 1.72), (3.34, 1.10, 0.74))
    for k in range(6):
        g = x - 1.2 + 0.23 * k
        at.tour((g, 1.105, 1.60 + 0.05 * (k % 2)), [(0.030, 0.0), (0.030, 0.004), (0.005, 0.010), (0.005, 0.070), (0.030, 0.090), (0.036, 0.130), (0.030, 0.160)], (0xE8D890, 0xE8B0A0, 0xCFE4E0)[k % 3], 10, UNI)
    for k, c in enumerate((0x3C5A40, 0x6A3A34, 0xC8B86A)):
        bouteille(at, x + 0.65 + 0.20 * k, 1.105, 1.78, c)
    rayonnage(at, x, z1 - 0.24, 3.0, True, -1, h=1.95, prof=0.34, niveaux=4)
    for j in range(4):
        for k in range(12):
            if alea(j * 5 + k) > 0.14:
                bouteille(at, x - 1.32 + 0.24 * k, 0.17 + 0.455 * j, z1 - 0.26, (0x3C5A40, 0x54402E, 0x2E4A48, 0xB8A85A)[(j + k) % 4], 1.0, 0xF0E6CC if k % 3 else 0xD8604A)
    # La grande table, ses bancs, des bougies dans des goulots.
    table_bois(at, (11.2, 0, 1.15), (3.4, 0.76, 0.92), 0x8A5E3C)
    at.solide((11.2, 0.38, 1.15), (3.4, 0.76, 0.92))
    for m in (-1, 1):
        at.boite((11.2, 0.45, 1.15 + m * 0.78), (3.2, 0.055, 0.30), 0x9A7650, style=BOIS)
        for u in (-1.3, 1.3):
            at.boite((11.2 + u, 0.21, 1.15 + m * 0.78), (0.07, 0.42, 0.26), 0x7A5A3E, style=BOIS, biseau=0.0)
        at.solide((11.2, 0.24, 1.15 + m * 0.78), (3.2, 0.48, 0.30))
    for k, u in enumerate((-1.1, 0.1, 1.2)):
        bouteille(at, 11.2 + u, 0.76, 1.15 + 0.10 * (k - 1), 0x3C5A40, 1.0, None)
        bougie(at, 11.2 + u, 1.055, 1.15 + 0.10 * (k - 1), 0.12, 0.013, 4.5, perso=0.55)
        at.tour((11.2 + u + 0.35, 0.76, 1.0 + 0.2 * (k % 2)), [(0.030, 0.0), (0.005, 0.010), (0.005, 0.070), (0.030, 0.090), (0.036, 0.130), (0.030, 0.160)], (0xE8D890, 0xC85A6A)[k % 2], 10, UNI)
    at.boite((11.3, 0.775, 0.95), (0.50, 0.03, 0.28), 0xB08050, style=BOIS)
    at.tour((11.22, 0.79, 0.95), [(0.0, 0.0), (0.095, 0.0), (0.10, 0.02), (0.10, 0.055), (0.0, 0.058)], 0xF4E2A8, 16, UNI, de=0.5, a=math.tau - 0.2)
    at.coussin((11.46, 0.83, 0.96), (0.20, 0.09, 0.11), 0xC98A48, style=PAIN)
    pressoir(at, 15.3, -1.6)
    # Le jeu de boule de fort, en travaux depuis un moment.
    with at.ici((14.9, 0, 2.55)):
        at.boite((0, 0.34, 0.45), (1.50, 0.05, 0.30), 0x8A6040, style=BOIS)
        for u in (-0.6, 0.6):
            at.boite((u, 0.17, 0.45), (0.06, 0.34, 0.26), 0x6A4830, style=BOIS, biseau=0.0)
        for k in range(5):
            boule_de_fort(at, -0.56 + 0.28 * k, 0.365, 0.45, k * 0.9, (0x7A4A2E, 0x5E3A2A, 0x8E5A34)[k % 3])
        with at.ici((0, 1.28, 0.90), math.pi):
            at.boite((0, 0, 0), (1.30, 0.44, 0.04), 0xE8DCB8, biseau=0.006)
            at.ecriteau("JEU DE BOULE DE FORT", (0, 0.07, 0.024), 0.0, 44, 0x6E2A3A)
            at.ecriteau("en travaux depuis 1907", (0, -0.09, 0.024), 0.0, 30, 0x3A3040)
    with at.ici((x, 2.52, z1 - 0.72), math.pi, ):
        at.boite((0, 0, 0), (2.60, 0.50, 0.05), 0x6E2A3A, style=BOIS)
        at.ecriteau("CONFRÉRIE DU GOULOT SEC", (0, 0.06, 0.03), 0.0, 52, 0xF0CC70)
        at.ecriteau("fondée un soir, on ne sait plus lequel", (0, -0.13, 0.03), 0.0, 32, 0xF4E8D0)
        for u in (-1.1, 1.1):
            at.tube([(u, 0.24, 0), (u, 0.75, 0.25)], 0.010, 0x4A4E58, 5, METAL)
    # Deux lustres faits de cercles de tonneau.
    for x in (4.6, 11.2):
        lustre_couronne(at, x, 2.62, -0.35, h2 - 0.05, 0.60, 9, 2.2, 0x4A4038, METAL, perso=0.8)
    for x in (2.4, 14.6):
        lampe_tempete(at, x, 2.35, -0.6, 7.0, 1.2)
    point(at, "gontran", (5.9, 0, 2.45), (0, 0, -1))
    point(at, "comptoir", (5.9, 0, 0.75), (0, 0, 1))
    point(at, "foudre", (9.2, 0, -1.4), (0, 0, -1))
    point(at, "boules", (14.9, 0, 1.75), (0, 0, 1))
    point(at, "pressoir", (13.7, 0, -1.6), (1, 0, 0))
    point(at, "table", (11.2, 0, -0.35), (0, 0, 1))
    point(at, "devant", (2.0, 0, 0), (1, 0, 0))


# --- Sous l'allée du Mithraeum : les thermes, puis le temple --------------------------------------------------------------------------------------------------

def colonne_antique(at, x, z, r, h, coul=0xEDE3CE, y=0.0):
    """Une colonne toscane, un peu galbée, en stuc rouge jusqu'à hauteur d'épaule."""
    at.boite((x, y + 0.05, z), (r * 3.0, 0.10, r * 3.0), coul, style=UNI)
    at.tour((x, y, z), [(r * 1.42, 0.10), (r * 1.42, 0.15), (r * 1.15, 0.20), (r * 1.06, 0.22), (r * 1.05, 1.05)], 0xB4483A, 18, UNI)
    at.tour((x, y, z), [(r * 1.05, 1.05), (r * 1.02, h * 0.55), (r * 0.88, h - 0.30), (r * 0.98, h - 0.28), (r * 0.98, h - 0.24), (r * 0.88, h - 0.22), (r * 1.25, h - 0.10)], coul, 18, UNI)
    at.boite((x, y + h - 0.05, z), (r * 2.8, 0.10, r * 2.8), coul, style=UNI)
    at.colonne_solide(x, y, z, r * 1.2, h)


def panneau_romain(at, x0, x1, y0, y1, z, sens, fond, motif=0):
    """Un panneau peint à la mode de Pompéi : un filet, un cadre, une petite scène au milieu."""
    f = Fresque(at, ((x0 + x1) / 2, y0, z + sens * 0.003), (sens, 0, 0))
    w, h = (x1 - x0) / 2, y1 - y0
    f.aplat([(-w, 0), (w, 0), (w, h), (-w, h)], 0x3A2E3A)
    f.aplat([(-w + 0.05, 0.05), (w - 0.05, 0.05), (w - 0.05, h - 0.05), (-w + 0.05, h - 0.05)], fond)
    for a, b in (((-w + 0.12, 0.12), (w - 0.12, 0.12)), ((w - 0.12, 0.12), (w - 0.12, h - 0.12)), ((w - 0.12, h - 0.12), (-w + 0.12, h - 0.12)), ((-w + 0.12, h - 0.12), (-w + 0.12, 0.12))):
        f.trait([a, b], 0.014, 0xF0D48A)
    m = h / 2
    if motif == 0:                     # un dauphin
        f.aplat([(-0.30, m), (-0.16, m + 0.13), (0.06, m + 0.14), (0.22, m + 0.02), (0.34, m - 0.02), (0.22, m - 0.05), (0.04, m - 0.03), (-0.12, m - 0.02)], 0x7EB0C8)
        f.aplat([(-0.30, m), (-0.42, m + 0.10), (-0.36, m - 0.01), (-0.44, m - 0.10)], 0x5E8EAA)
        f.aplat([(-0.02, m + 0.13), (-0.06, m + 0.24), (0.08, m + 0.13)], 0x5E8EAA)
        f.rond(0.20, m + 0.035, 0.014, coul=0x22202C, segs=8)
    elif motif == 1:                   # une amphore et du raisin
        f.aplat([(-0.10, m - 0.24), (0.10, m - 0.24), (0.17, m + 0.02), (0.07, m + 0.20), (0.09, m + 0.27), (-0.09, m + 0.27), (-0.07, m + 0.20), (-0.17, m + 0.02)], 0xE0B060)
        for i in range(8):
            f.rond(0.30 + 0.05 * (i % 3) - 0.025 * (i // 3), m + 0.06 - 0.05 * (i // 3), 0.028, coul=0x6A3A6A, segs=10)
    else:                              # un monsieur avec sa serviette
        f.aplat([(-0.12, m - 0.10), (0.12, m - 0.10), (0.09, m - 0.32), (-0.09, m - 0.32)], 0xF4EEDC)
        f.aplat([(-0.13, m - 0.10), (0.13, m - 0.10), (0.11, m + 0.14), (-0.11, m + 0.14)], 0xE0A880)
        f.rond(0, m + 0.22, 0.065, coul=0xE0A880)
        f.rond(0, m + 0.27, 0.060, 0.030, 0x5A3A2A)
        f.trait([(0.11, m + 0.10), (0.24, m + 0.24)], 0.035, 0xE0A880)
        f.trait([(-0.11, m + 0.10), (-0.20, m - 0.06)], 0.035, 0xE0A880)


def thermes(at):
    l, z0, z1, h1, h2 = 11.0, -3.6, 3.2, 1.85, 3.80
    mur = 0xC9BC9E
    # Le bassin, dans le sol : trois marches, et l'eau qui n'a jamais refroidi.
    bx0, bx1, bz0, bz1, fond = 3.3, 8.2, -2.9, -0.5, -0.95
    murs_droits(at, 0, l, z0, z1, h1, mur, OPUS)
    berceau(at, 0, l, z0, z1, h1, h2, 0xD8CDB4, OPUS)
    haut = profil_voute(z0, z1, h1, h2)
    mur_de_bout(at, 0, 1, haut, [(0.0, "romaine")], mur, OPUS, 0xB9664A)
    mur_de_bout(at, l, -1, haut, [(1.4, "romaine")], mur, OPUS, 0xB9664A)
    with durs(at):
        at.poly([(z0, 0), (z1, 0), (z1, l), (z0, l)], (0, 0, 0), (0, 0, 1), (1, 0, 0), 0xEDE2CC, MOSAIQUE, trous=[[(bz0, bx0), (bz1, bx0), (bz1, bx1), (bz0, bx1)]])
        for o, u in (((bx0, fond, bz0), (bx1 - bx0, 0, 0)), ((bx1, fond, bz1), (bx0 - bx1, 0, 0)), ((bx0, fond, bz1), (0, 0, bz0 - bz1)), ((bx1, fond, bz0), (0, 0, bz1 - bz0))):
            at.rect(o, u, (0, -fond, 0), 0x5E9AA8, MOSAIQUE)
        at.rect((bx0, fond, bz0), (0, 0, bz1 - bz0), (bx1 - bx0, 0, 0), 0x6EAAB4, MOSAIQUE)
    at.rect((bx0, -0.22, bz0), (0, 0, bz1 - bz0), (bx1 - bx0, 0, 0), 0x4E9EA2, EAU, carte=True)
    q = at.lots[-1]
    q["uv"] = np.stack([q["uv"][:, 1] * 0.25, (q["uv"][:, 0] / (bz1 - bz0) * 2 - 1) * 0.8], 1)
    for k in range(3):
        at.boite((bx1 - 0.16 - 0.30 * k, -0.16 - 0.24 * k - 0.12, (bz0 + bz1) / 2), (0.34, 0.24, 1.3), 0xEDE2CC, style=MARBRE)
    for a, b, c, d in ((bx0 - 0.09, bz0 - 0.09, bx1 + 0.09, bz0 - 0.09), (bx0 - 0.09, bz1 + 0.09, bx1 + 0.09, bz1 + 0.09), (bx0 - 0.09, bz0, bx0 - 0.09, bz1), (bx1 + 0.09, bz0, bx1 + 0.09, bz1)):
        at.boite(((a + c) / 2, 0.03, (b + d) / 2), (abs(c - a) + 0.18, 0.06, abs(d - b) + 0.18), 0xF1E8D6, style=MARBRE)
    b, o = at.repere                                 # on ne se baigne pas tout habillé : le bord se heurte
    if not at.fantome:
        at.solide(((bx0 + bx1) / 2, 0.30, bz1 + 0.02), (bx1 - bx0, 0.75, 0.10))
        at.solide(((bx0 + bx1) / 2, 0.30, bz0 - 0.02), (bx1 - bx0, 0.75, 0.10))
        at.solide((bx0 - 0.02, 0.30, (bz0 + bz1) / 2), (0.10, 0.75, bz1 - bz0))
        at.solide((bx1 + 0.02, 0.30, (bz0 + bz1) / 2), (0.10, 0.75, bz1 - bz0))
    for x in (3.0, 8.5):
        for z in (-0.18,):
            colonne_antique(at, x, z, 0.17, 2.90)
    at.boite((5.75, 2.98, -0.18), (6.2, 0.20, 0.34), 0xEDE3CE, style=UNI)
    for k in range(9):
        at.boite((3.05 + 0.68 * k, 2.98, 0.0), (0.12, 0.14, 0.03), 0xB4483A, style=UNI, biseau=0.0)
    # Les murs peints, les bancs de pierre, les serviettes.
    for k, (a, c) in enumerate(((0.6, 0xA83E32), (3.2, 0x2E5A6A), (5.8, 0xC98A34), (8.4, 0xA83E32))):
        panneau_romain(at, a, a + 2.0, 0.42, 1.66, z1, -1, c, k % 3)
    for a in (1.0, 6.2):
        at.boite((a + 1.0, 0.42, z1 - 0.24), (2.2, 0.08, 0.46), 0xEDE3CE, style=MARBRE)
        for u in (0.15, 1.85):
            at.boite((a + u, 0.20, z1 - 0.24), (0.14, 0.40, 0.38), 0xD8CDB4, style=UNI)
        at.solide((a + 1.0, 0.24, z1 - 0.24), (2.2, 0.48, 0.46))
    for k in range(3):
        at.coussin((1.3 + 0.45 * k, 0.51, z1 - 0.24), (0.36, 0.10, 0.26), (0xF4EEDC, 0xD8604A, 0x5E8EC0)[k], style=TISSU, n=4.0)
    # Le canard de bain en bronze : l'archéologue n'a pas voulu l'inscrire au catalogue.
    with at.ici((5.1, -0.20, -1.45), 0.7):
        at.boule((0, 0.075, 0), (0.15, 0.10, 0.105), 0xC9963E, 14, 9, OR)
        at.boule((0.105, 0.215, 0), 0.072, 0xC9963E, 12, 8, OR)
        at.boule((0.185, 0.205, 0), (0.045, 0.016, 0.036), 0xD8703A, 9, 5)
        for m in (-1, 1):
            at.boule((0.148, 0.235, m * 0.046), 0.011, 0x22202C, 6, 4)
        at.boule((-0.15, 0.125, 0), (0.055, 0.040, 0.040), 0xC9963E, 8, 5, OR)
    jarre(at, 9.6, 0, -2.9, 1.5, 1)
    jarre(at, 10.3, 0, -2.6, 1.1, 2)
    with at.ici((1.6, 0, -2.9)):                    # le sol crevé : dessous, les petites piles où passait la fumée
        at.boite((0, 0.03, 0), (1.9, 0.06, 1.05), 0x8A7A68, style=OPUS)
        for i in range(4):
            for j in range(2):
                for k in range(5):
                    at.boite((-0.66 + 0.44 * i, 0.10 + 0.065 * k, -0.24 + 0.48 * j), (0.20, 0.055, 0.20), mele(0xB9664A, 0xA0543C, alea(i * 3 + j + k)), style=UNI)
        at.boite((-0.30, 0.45, 0.0), (1.05, 0.08, 0.92), 0xEDE2CC, style=MOSAIQUE)
        at.solide((0, 0.25, 0), (1.9, 0.5, 1.05))
    for i, (x, z, m) in enumerate(((1.6, z1 - 0.02, 1), (5.4, z1 - 0.02, 1), (10.3, z1 - 0.02, 1), (3.0, z0 + 0.02, -1), (6.0, z0 + 0.02, -1), (9.0, z0 + 0.02, -1))):
        with at.ici((x, 0, 0)):
            lampe_a_huile(at, 0, 1.78, z, m)
    at.lampe((5.75, 0.25, -1.7), 9.0, 0x8AE4DC, 0.5, perso=0.4, portee=5.0)
    rai(at, 5.75, h2 - 0.05, -0.2, 0.24, 3.8, 12.0)
    point(at, "bassin", (5.75, 0, 0.45), (0, 0, -1))
    point(at, "banc", (2.0, 0, 2.2), (0, 0, 1))
    point(at, "hypocauste", (1.7, 0, -1.6), (0, 0, -1))
    point(at, "devant", (1.6, 0, 0.6), (1, 0, 0))


class Relief_(Fresque):
    """Comme une fresque, mais sculptée : chaque morceau a son épaisseur, et prend l'ombre."""

    def __init__(self, at, o, u, v=(0, 1, 0), k=1.0, epais=0.030):
        super().__init__(at, o, u, v, k)
        self.e, self.fond = epais, 0.0

    def aplat(self, pts, coul, style=UNI):
        p = [(a * self.k, b * self.k) for a, b in pts]
        aire = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
        self.at.extruder(p if aire > 0 else p[::-1], self.o + self.n * self.fond, self.u, self.v, self.e, coul, style)


def tauroctonie(at, o, u, k=1.0):
    """Mithra et le taureau. Ici personne ne saigne : il l'a attrapé, c'est tout, et ils n'en reviennent ni l'un ni l'autre."""
    r = Relief_(at, o, u, k=k)
    arche = [(-1.62, 0.0)] + [(-1.62 * math.cos(math.pi * i / 18), 0.75 + 1.42 * math.sin(math.pi * i / 18) ** 0.8) for i in range(19)] + [(1.62, 0.0)]
    r.e = 0.05
    r.aplat([(a * 1.07, b * 1.05 - (0.0 if b == 0 else -0.02)) for a, b in arche], 0xD8CDB6)
    r.fond = 0.045
    r.e = 0.012
    r.aplat(arche, 0x4A5578)
    r.fond, r.e = 0.055, 0.03
    # Le Soleil et la Lune regardent par-dessus.
    for i in range(12):
        a = math.tau * i / 12
        c, s = math.cos(a), math.sin(a)
        r.aplat([(-0.98 + 0.17 * c - 0.035 * s, 1.60 + 0.17 * s + 0.035 * c), (-0.98 + 0.30 * c, 1.60 + 0.30 * s), (-0.98 + 0.17 * c + 0.035 * s, 1.60 + 0.17 * s - 0.035 * c)], 0xF0C04A, OR)
    r.rond(-0.98, 1.60, 0.185, coul=0xF7D878)
    r.aplat([(1.06 + 0.19 * math.cos(a), 1.60 + 0.19 * math.sin(a)) for a in np.linspace(0.6, 5.7, 18)] + [(1.13 + 0.135 * math.cos(a), 1.60 + 0.135 * math.sin(a)) for a in np.linspace(5.35, 0.95, 14)], 0xDCE4EE, METAL)
    # Les deux porteurs de torche : l'une levée, l'autre baissée.
    for m, haut in ((-1, True), (1, False)):
        x = m * 1.27
        r.aplat([(x - 0.13, 0.42), (x + 0.13, 0.42), (x + 0.10, 0.86), (x - 0.10, 0.86)], 0xD8903A)
        for d in (-0.06, 0.06):
            r.aplat([(x + d - 0.04, 0.05), (x + d + 0.04, 0.05), (x + d + 0.045, 0.43), (x + d - 0.045, 0.43)], 0x5E7AA8)
        r.rond(x, 0.96, 0.085, coul=0xE8BE94)
        r.aplat([(x - 0.095, 0.98), (x + 0.095, 0.98), (x + 0.07, 1.10), (x + 0.10, 1.17), (x - 0.02, 1.15), (x - 0.08, 1.07)], 0xC0403A)
        y0, y1 = (0.72, 1.16) if haut else (0.76, 0.34)
        r.fond += 0.02
        r.trait([(x - m * 0.17, y0), (x - m * 0.17, y1)], 0.036, 0x8A5E3A)
        f = 1 if haut else -1
        r.aplat([(x - m * 0.17 - 0.05, y1), (x - m * 0.17 + 0.05, y1), (x - m * 0.17 + 0.03, y1 + f * 0.09), (x - m * 0.17, y1 + f * 0.17), (x - m * 0.17 - 0.035, y1 + f * 0.08)], 0xF7A63C)
        r.fond -= 0.02
    # La cape au vent, doublée d'étoiles.
    r.aplat([(0.06, 1.34), (-0.20, 1.60), (-0.62, 1.70), (-0.86, 1.52), (-0.70, 1.42), (-0.74, 1.22), (-0.46, 1.24), (-0.30, 1.02), (-0.06, 1.08)], 0xC23A3C)
    r.fond += 0.028
    r.e = 0.006
    r.aplat([(0.02, 1.32), (-0.22, 1.52), (-0.56, 1.60), (-0.72, 1.50), (-0.56, 1.40), (-0.58, 1.28), (-0.38, 1.28), (-0.24, 1.10), (-0.06, 1.14)], 0x34508E)
    for a, b in ((-0.50, 1.50), (-0.30, 1.42), (-0.16, 1.30), (-0.44, 1.35), (-0.62, 1.47)):
        r.aplat([(a + (0.034 if i % 2 == 0 else 0.013) * math.sin(math.tau * i / 10), b + (0.034 if i % 2 == 0 else 0.013) * math.cos(math.tau * i / 10) + 0.0) for i in range(10)], 0xF7D878, OR)
    r.fond -= 0.028
    r.e = 0.05
    # Le taureau, blanc, qui se demande ce qu'on lui veut.
    r.aplat([(-0.66, 0.46), (-0.58, 0.76), (-0.20, 0.82), (0.22, 0.82), (0.46, 0.98), (0.52, 1.18), (0.66, 1.24), (0.80, 1.16), (0.94, 1.00), (0.88, 0.90), (0.74, 0.90), (0.66, 0.70), (0.58, 0.44), (0.76, 0.30), (0.72, 0.18), (0.50, 0.20), (0.34, 0.34), (0.0, 0.30), (-0.30, 0.28), (-0.38, 0.12), (-0.24, 0.06), (-0.26, 0.0), (-0.54, 0.0), (-0.60, 0.24)], 0xF0E6D2)
    r.fond += 0.05
    r.e = 0.012
    r.aplat([(0.68, 1.02), (0.92, 1.00), (0.88, 0.90), (0.74, 0.90)], 0xE0A898)
    r.rond(0.68, 1.12, 0.030, 0.034, 0x2A2430)
    r.rond(0.686, 1.128, 0.010, coul=0xFFFFFF, segs=8)
    r.trait([(0.76, 0.935), (0.86, 0.935)], 0.014, 0x6E4A48)
    r.fond -= 0.05
    r.e = 0.045
    r.aplat([(0.50, 1.20), (0.46, 1.34), (0.54, 1.44), (0.55, 1.33), (0.60, 1.25)], 0xD8C48A)
    r.aplat([(0.66, 1.24), (0.70, 1.36), (0.80, 1.42), (0.78, 1.30), (0.74, 1.21)], 0xD8C48A)
    r.trait([(-0.62, 0.70), (-0.78, 0.86), (-0.82, 1.06)], 0.045, 0xF0E6D2)
    for d in (-0.10, 0.0, 0.10):
        r.aplat([(-0.82 + d * 0.4, 1.04), (-0.80 + d, 1.16), (-0.82 + d * 1.5, 1.28), (-0.86 + d, 1.16)], 0xF0C04A)
    # Mithra : un genou sur le dos, un bonnet rouge, et la tête tournée, parce qu'il a entendu du bruit.
    r.fond += 0.045
    r.trait([(-0.02, 0.86), (-0.26, 0.62), (-0.46, 0.20)], 0.135, 0x4A74B8)
    r.aplat([(-0.58, 0.10), (-0.38, 0.10), (-0.40, 0.22), (-0.52, 0.22)], 0x7A4A34)
    r.trait([(0.02, 0.86), (0.26, 0.98), (0.22, 0.74)], 0.135, 0x4A74B8)
    r.fond += 0.025
    r.aplat([(-0.16, 0.78), (0.20, 0.82), (0.17, 1.02), (0.20, 1.34), (-0.06, 1.38), (-0.12, 1.06)], 0xE0A03C)
    r.trait([(-0.13, 1.03), (0.17, 1.02)], 0.05, 0x8E3A34)
    r.fond += 0.02
    r.trait([(0.14, 1.28), (0.40, 1.20), (0.64, 1.36)], 0.085, 0xE8BE94)
    r.trait([(-0.02, 1.30), (0.10, 1.10), (0.34, 1.02)], 0.085, 0xE8BE94)
    r.rond(0.05, 1.52, 0.125, 0.14, 0xE8BE94)
    r.fond += 0.028
    r.e = 0.02
    r.aplat([(-0.09, 1.55), (0.18, 1.55), (0.17, 1.66), (0.06, 1.72), (0.10, 1.83), (-0.06, 1.80), (-0.12, 1.68)], 0xC0403A)
    for i in range(7):
        r.rond(-0.075 + 0.040 * i, 1.55, 0.026, coul=0x5A3826, segs=9)
    r.e = 0.008
    for a in (0.005, 0.085):
        r.rond(a, 1.495, 0.013, 0.018, 0x2A2430, segs=9)
    r.rond(0.045, 1.435, 0.020, 0.013, 0x8E3A34, segs=9)
    r.fond -= 0.118
    r.e = 0.04
    # Le corbeau, le chien, le serpent, le scorpion : la famille.
    r.aplat([(-0.46, 1.74), (-0.30, 1.72), (-0.18, 1.82), (-0.10, 1.80), (-0.18, 1.88), (-0.28, 1.86), (-0.42, 1.92), (-0.56, 1.84)], 0x2E2E44)
    r.aplat([(0.86, 0.06), (0.92, 0.06), (0.94, 0.26), (1.06, 0.26), (1.06, 0.06), (1.12, 0.06), (1.12, 0.38), (1.20, 0.50), (1.10, 0.46), (0.98, 0.42), (0.90, 0.48), (0.90, 0.60), (0.78, 0.56), (0.70, 0.50), (0.82, 0.46), (0.86, 0.34)], 0xB4744A)
    r.trait([(-1.02, 0.10), (-0.80, 0.16), (-0.62, 0.07), (-0.10, 0.10), (0.10, 0.17), (0.32, 0.08), (0.52, 0.10), (0.64, 0.06)], 0.045, 0x6E9A5A)
    r.aplat([(-0.10, 0.18), (0.02, 0.18), (0.06, 0.24), (-0.02, 0.27), (-0.12, 0.24)], 0x8E4A3A)


def mithra(at):
    l, z0, z1, h1, h2 = 10.4, -2.9, 2.9, 2.15, 3.70
    mur, stuc = 0xC4B08E, 0xB4483A
    murs_droits(at, 0, l, z0, z1, h1, mur, OPUS)
    berceau(at, 0, l, z0, z1, h1, h2, 0x27356E, ETOILES)
    haut = profil_voute(z0, z1, h1, h2)
    mur_de_bout(at, 0, 1, haut, [(0.0, "romaine")], mur, OPUS, 0xB9664A)
    mur_de_bout(at, l, -1, haut, [], stuc, UNI)
    with durs(at):
        at.rect((0, 0, z0), (0, 0, z1 - z0), (l, 0, 0), 0xE6DAC2, MOSAIQUE, carte=True)
    # Les banquettes où l'on dînait couché, de part et d'autre de l'allée.
    for m in (-1, 1):
        x0, x1, b = 1.9, 8.6, 1.32
        with durs(at):
            at.boite(((x0 + x1) / 2, 0.29, m * (b + (z1 - b) / 2)), (x1 - x0, 0.58, z1 - b), stuc, style=UNI, sans="y")
        at.boite(((x0 + x1) / 2, 0.60, m * (b + 0.16)), (x1 - x0, 0.06, 0.34), 0xEDE3CE, style=MARBRE)
        for k in range(8):
            x = x0 + 0.45 + 0.82 * k
            at.poly([(-0.28, 0.10), (0.28, 0.10), (0.28, 0.44), (-0.28, 0.44)], (x, 0, m * (b - 0.003)), (-m, 0, 0) if m > 0 else (1, 0, 0), (0, 1, 0), 0xE0B45A if k % 2 else 0x2E5A7A, UNI, carte=False)
        for k in range(5):
            at.coussin((x0 + 0.8 + 1.30 * k, 0.66, m * 2.28), (0.74, 0.14, 0.72), (0x8E2A3E, 0x34508E, 0x6E8A4A, 0xC98A34, 0x6A3A6A)[k], style=VELOURS, n=4.0)
            at.coussin((x0 + 0.8 + 1.30 * k, 0.80, m * 2.62), (0.56, 0.30, 0.20), clair((0x8E2A3E, 0x34508E, 0x6E8A4A, 0xC98A34, 0x6A3A6A)[k], 0.12), style=VELOURS, n=3.0)
        with at.ici((x0 - 0.22, 0, m * 2.1)):              # deux marches pour y monter
            at.boite((0, 0.14, 0), (0.44, 0.28, 0.9), 0xD8CDB4, style=UNI, sans="y")
            at.solide((0, 0.14, 0), (0.44, 0.28, 0.9))
        for k, x in enumerate((3.3, 5.3, 7.2)):
            at.boite((x, 0.655, m * 1.52), (0.34, 0.03, 0.22), 0x9A6A44, style=BOIS)
            if (k + (m > 0)) % 2:
                at.coussin((x, 0.71, m * 1.52), (0.20, 0.09, 0.12), 0xC98A48, style=PAIN)
            else:
                for j in range(7):
                    at.boule((x - 0.05 + 0.04 * (j % 3), 0.69 + 0.03 * (j // 3), m * 1.52 + 0.025 * (j % 2)), 0.024, 0x6A3A6A, 7, 5)
    # Sept médaillons au sol, un par grade : corbeau, époux, soldat, lion, perse, messager du soleil, père.
    f = Fresque(at, (0, 0, 0), (0, 0, 1), (1, 0, 0))
    fonds = (0x3A3A4E, 0xE8C860, 0xB4483A, 0xE09A3A, 0x5E7AA8, 0xF0D488, 0x8E2A3E)

    def medaillon(i):
        c = 1.55 + 1.12 * i
        f.rond(0, c, 0.42, coul=0x2A2A3A, segs=28)
        f.rond(0, c, 0.385, coul=0xF4ECD8, segs=28)
        f.rond(0, c, 0.34, coul=fonds[i], segs=28)
        k = 0xF7F0E0
        if i == 0:
            f.aplat([(-0.20, c), (-0.06, c + 0.10), (0.08, c + 0.10), (0.14, c + 0.17), (0.24, c + 0.13), (0.16, c + 0.09), (0.12, c - 0.02), (0.0, c - 0.10), (-0.22, c - 0.14)], k)
        elif i == 1:
            f.aplat([(-0.16, c - 0.02), (0.12, c - 0.02), (0.22, c + 0.05), (0.10, c + 0.06), (-0.10, c + 0.06), (-0.18, c + 0.04)], 0xB4483A)
            f.aplat([(0.18, c + 0.06), (0.25, c + 0.06), (0.215, c + 0.18)], 0xF7A63C)
        elif i == 2:
            f.trait([(-0.18, c - 0.20), (0.16, c + 0.18)], 0.030, k)
            f.aplat([(0.10, c + 0.17), (0.22, c + 0.25), (0.18, c + 0.10)], k)
            f.rond(-0.05, c + 0.06, 0.10, 0.12, 0x8A929C)
        elif i == 3:
            f.rond(0, c, 0.21, coul=0xB4602A)
            f.rond(0, c - 0.01, 0.13, coul=0xF0C878)
            for m in (-1, 1):
                f.rond(m * 0.05, c + 0.025, 0.018, coul=0x2A2430, segs=8)
            f.aplat([(-0.035, c - 0.03), (0.035, c - 0.03), (0.0, c - 0.07)], 0x6A3A2A)
        elif i == 4:
            f.aplat([(0.21 * math.cos(a), c + 0.21 * math.sin(a)) for a in np.linspace(0.7, 5.6, 16)] + [(0.07 + 0.15 * math.cos(a), c + 0.15 * math.sin(a)) for a in np.linspace(5.2, 1.1, 12)], k)
        elif i == 5:
            for j in range(9):
                a = math.tau * j / 9
                f.trait([(0.10 * math.cos(a), c + 0.10 * math.sin(a)), (0.25 * math.cos(a), c + 0.25 * math.sin(a))], 0.028, 0xD8803A)
            f.rond(0, c, 0.11, coul=0xD8803A)
        else:
            f.aplat([(-0.15, c - 0.13), (0.15, c - 0.13), (0.15, c + 0.02), (0.05, c + 0.14), (0.14, c + 0.21), (-0.05, c + 0.21), (-0.14, c + 0.08)], k)
    f.cote_a_cote([lambda i=i: medaillon(i) for i in range(7)])
    for i in range(7):
        point(at, "grade_%d" % (i + 1), (1.55 + 1.12 * i, 0, 0), (1, 0, 0))
    # Au fond, le relief, l'autel, et les cinq lampes.
    tauroctonie(at, (l - 0.01, 0.92, 0), (0, 0, 1), 1.06)
    with durs(at):
        at.boite((l - 0.55, 0.16, 0), (1.10, 0.32, 3.7), 0xD8CDB4, style=UNI, sans="yX")
    at.boite((l - 1.0, 0.62, 0), (0.46, 0.62, 0.56), 0xEDE3CE, style=UNI)
    at.boite((l - 1.0, 0.95, 0), (0.60, 0.08, 0.70), 0xF7F0E0, style=MARBRE)
    at.solide((l - 1.0, 0.6, 0), (0.60, 0.9, 0.70))
    at.ecriteau("PYLADES", (l - 1.236, 0.70, 0), -math.pi / 2, 34, 0x8E2A3E)
    at.ecriteau("À L'INVINCIBLE", (l - 1.236, 0.58, 0), -math.pi / 2, 28, 0x8E2A3E)
    vase_au_cerf(at, l - 1.0, 0.99, 0)
    for z in (-1.6, -0.8, 0.8, 1.6):
        at.tour((l - 0.62, 0.32, z), [(0.10, 0.0), (0.09, 0.02), (0.022, 0.05), (0.020, 0.62), (0.06, 0.66), (0.0, 0.66)], LAITON, 10, OR)
        with at.ici((l - 0.62, 0.98, z)):
            lampe_a_huile(at, 0, 0.015, 0.10, 1, False)
    # Le lustre de bronze, à quinze becs : le vrai a été retrouvé, et il en avait bien quinze.
    x, y = 5.2, 2.55
    at.tour((x, y, 0), [(0.0, -0.05), (0.30, -0.04), (0.42, 0.02), (0.40, 0.07), (0.0, 0.05)], 0xB98A3C, 30, OR)
    for k in range(15):
        a = math.tau * k / 15
        c, s = math.cos(a), math.sin(a)
        at.tube([(x + 0.38 * c, y + 0.02, 0.38 * s), (x + 0.52 * c, y + 0.05, 0.52 * s)], [0.032, 0.018], 0xB98A3C, 6, OR)
        at.flamme((x + 0.52 * c, y + 0.065, 0.52 * s), 0.050)
    for k in range(3):
        a = math.tau * k / 3
        at.tube([(x + 0.32 * math.cos(a), y + 0.04, 0.32 * math.sin(a)), (x, y + 0.62, 0), (x, h2, 0)], 0.007, 0xB98A3C, 5, OR)
    at.lampe((x, y + 0.10, 0), 30.0, 0xFFC27A, 0.40, perso=0.9, portee=8.0)
    for m in (-1, 1):
        for xx in (2.4, 8.0):
            with at.ici((xx, 0, 0)):
                lampe_a_huile(at, 0, 1.66, m * z1, m)
    point(at, "taurin", (l - 1.9, 0, 0.85), (-1, 0, -0.2))
    point(at, "autel", (l - 1.95, 0, 0), (1, 0, 0))
    point(at, "relief", (l - 2.6, 0, -0.5), (1, 0, 0))
    point(at, "devant", (1.2, 0, 0), (1, 0, 0))


def vase_au_cerf(at, x, y, z):
    """Le vase en forme de cerf que l'on a vraiment trouvé là : le corps est la panse, on verse par les bois."""
    c = 0xC77A50
    at.boule((x, y + 0.15, z), (0.075, 0.075, 0.13), c, 14, 9, POTERIE)
    for a in (-0.045, 0.045):
        for b in (-0.08, 0.08):
            at.tube([(x + a, y, z + b), (x + a * 0.8, y + 0.11, z + b * 0.9)], [0.014, 0.022], c, 6, POTERIE)
    at.tube([(x, y + 0.17, z - 0.10), (x, y + 0.27, z - 0.16)], [0.040, 0.030], c, 8, POTERIE)
    at.boule((x, y + 0.29, z - 0.185), (0.030, 0.032, 0.050), c, 10, 6, POTERIE)
    for m in (-1, 1):
        at.tube([(x + m * 0.018, y + 0.31, z - 0.165), (x + m * 0.055, y + 0.40, z - 0.15), (x + m * 0.050, y + 0.48, z - 0.17)], [0.010, 0.008, 0.004], 0xE0B088, 5, POTERIE)
        at.tube([(x + m * 0.052, y + 0.39, z - 0.15), (x + m * 0.095, y + 0.44, z - 0.155)], [0.007, 0.003], 0xE0B088, 5, POTERIE)


# --- Le tunnel du Petit Anjou, et la nécropole sous la gare -----------------------------------------------------------------------------------------------------

def rat_plat(f, x, y, k, coul=0x3A2E3A, sens=1, chapeau=0):
    """La silhouette d'un rat attablé, derrière un rideau."""
    q = lambda *p: [(x + sens * a * k, y + b * k) for a, b in p]
    f.aplat(q((-0.10, 0.0), (0.09, 0.0), (0.10, 0.12), (0.05, 0.22), (-0.06, 0.22), (-0.11, 0.12)), coul)
    f.aplat(q((-0.05, 0.20), (0.06, 0.19), (0.17, 0.255), (0.07, 0.33), (-0.03, 0.33)), coul)
    f.rond(x - sens * 0.02 * k, y + 0.345 * k, 0.045 * k, coul=coul, segs=10)
    if chapeau == 1:
        f.aplat(q((-0.07, 0.37), (0.09, 0.37), (0.09, 0.39), (0.05, 0.39), (0.05, 0.48), (-0.03, 0.48), (-0.03, 0.39), (-0.07, 0.39)), coul)
    elif chapeau == 2:
        f.aplat(q((-0.06, 0.36), (0.08, 0.36), (0.02, 0.46)), coul)


def voiture(at, x0, x1, zc):
    """Une voiture du Petit Anjou, à plateformes ouvertes : vert, crème, un filet rouge. Quelqu'un y dîne."""
    vert, creme, noir, w = 0x3E6E56, 0xF0E6CC, 0x2E3038, 1.05
    a, b, y0, y1, y2 = x0 + 0.95, x1 - 0.95, 0.92, 1.72, 2.62
    l = b - a
    at.boite(((x0 + x1) / 2, 0.80, zc), (x1 - x0, 0.20, 1.86), noir, style=METAL)
    for x in (x0 + 1.3, x0 + 2.5, x1 - 2.5, x1 - 1.3):
        for m in (-1, 1):
            base = np.stack([[1, 0, 0], [0, 0, m], [0, -m, 0]], 1).astype(float)
            at.tour((x, 0.50, zc + m * 0.50), [(0.0, 0.05), (0.06, 0.05), (0.06, 0.02), (0.30, 0.02), (0.31, 0.055), (0.36, 0.055), (0.36, -0.03)][::-1], 0x4A4E58, 18, METAL, base=base)
        at.boite((x, 0.62, zc), (0.36, 0.16, 1.35), noir, style=METAL)
    nb = 6
    for m in (-1, 1):
        z = zc + m * w
        s = m
        o = a if m > 0 else b
        at.rect((o, y0, z), (s * l, 0, 0), (0, y1 - y0, 0), vert, BOIS, carte=True)
        # Le haut, percé de fenêtres.
        pas = l / nb
        f = [[(s * (a + pas * (k + 0.5)) - pas * 0.36, y1 + 0.10), (s * (a + pas * (k + 0.5)) + pas * 0.36, y1 + 0.10), (s * (a + pas * (k + 0.5)) + pas * 0.36, y2 - 0.12), (s * (a + pas * (k + 0.5)) - pas * 0.36, y2 - 0.12)] for k in range(nb)]
        at.poly([(s * a, y1), (s * b, y1), (s * b, y2), (s * a, y2)], (0, 0, z), (s, 0, 0), (0, 1, 0), creme, UNI, trous=f)
        at.boite(((a + b) / 2, y1, z + m * 0.012), (l, 0.035, 0.03), 0xB8403A, biseau=0.0)
        for k in range(nb + 1):
            at.boite((a + pas * k, (y0 + y1) / 2, z + m * 0.008), (0.05, y1 - y0, 0.02), fonce(vert, 0.12), biseau=0.0)
        g = Fresque(_Direct(at), (0, 0, z - m * 0.05), (s, 0, 0))
        for k in range(nb):
            c = s * (a + pas * (k + 0.5))
            q = [(c - pas * 0.38, y1 + 0.06), (c + pas * 0.38, y1 + 0.06), (c + pas * 0.38, y2 - 0.08), (c - pas * 0.38, y2 - 0.08)]
            at.poly(q, (0, 0, z - m * 0.05), (s, 0, 0), (0, 1, 0), 0xFFDFA0, LUMIERE, carte=False, ombre=False)
            g.rang = 2
            for e in (-1, 1):
                g.aplat([(c + e * pas * 0.36, y1 + 0.08), (c + e * pas * 0.18, y2 - 0.10), (c + e * pas * 0.36, y2 - 0.10)], 0xC0504A)
            if m > 0 and k in (1, 2, 4):
                rat_plat(g, c - 0.14, y1 + 0.09, 1.05, sens=1, chapeau=k % 3)
                if k != 4:
                    rat_plat(g, c + 0.22, y1 + 0.09, 1.0, sens=-1, chapeau=(k + 1) % 3)
                g.aplat([(c - 0.26, y1 + 0.09), (c + 0.30, y1 + 0.09), (c + 0.30, y1 + 0.13), (c - 0.26, y1 + 0.13)], 0x3A2E3A)
        if m > 0:
            at.ecriteau("PETIT  ANJOU", ((a + b) / 2, (y0 + y1) / 2 + 0.03, z + 0.018), 0.0, 92, 0xF0CC70)
            at.ecriteau("VOITURE-RESTAURANT", ((a + b) / 2, y2 - 0.055, z + 0.012), 0.0, 32, 0xB8403A)
    for x, s in ((a, -1), (b, 1)):
        at.rect((x, y0, zc - w), (0, 0, 2 * w), (0, y2 - y0, 0), creme, UNI, carte=False)
        at.rect((x, y0, zc + w), (0, 0, -2 * w), (0, y2 - y0, 0), creme, UNI, carte=False)
        at.boite((x + s * 0.015, 1.72, zc), (0.03, 1.60, 0.70), fonce(vert, 0.05), style=BOIS)
        at.boite((x + s * 0.034, 2.10, zc), (0.012, 0.56, 0.44), 0xFFDFA0, style=LUMIERE, biseau=0.0)
        e = x + s * 0.86
        for m in (-1, 1):
            at.tube([(e, 0.90, zc + m * 0.95), (e, 2.66, zc + m * 0.95)], 0.022, noir, 6, METAL)
            at.tube([(x, 1.75, zc + m * 0.95), (e, 1.75, zc + m * 0.95), (e, 1.75, zc + m * 0.32)], 0.018, LAITON, 6, OR)
            for k in range(4):
                at.tube([(x + s * (0.2 + 0.2 * k), 0.92, zc + m * 0.95), (x + s * (0.2 + 0.2 * k), 1.75, zc + m * 0.95)], 0.009, noir, 4, METAL, bouts=False)
        for k in range(2):
            at.boite((e + s * 0.05 + s * 0.10 * k, 0.62 - 0.26 * k, zc), (0.26, 0.05, 0.60), 0x6A4C34, style=BOIS)
        lampe_tempete(at, x + s * 0.55, 2.10, zc, 6.0, 0.12, 0xFFC070)
    at.nappe(lambda s, t: (x0 - 0.05 + (x1 - x0 + 0.10) * t, y2 + 0.02 + 0.34 * math.sin(math.pi * s) ** 0.75, zc - (w + 0.12) * math.cos(math.pi * s)), 14, 1, 0x5E6670, METAL, envers=True, taille=(2.6, x1 - x0), carte=True)
    at.rect((x0 - 0.05, y2 + 0.02, zc - w - 0.12), (x1 - x0 + 0.10, 0, 0), (0, 0, 2 * w + 0.24), 0x8A7A5E, BOIS, carte=True)
    for x, s in ((x0 - 0.05, -1), (x1 + 0.05, 1)):
        at.poly([(s * -(w + 0.12) * math.cos(math.pi * k / 14), y2 + 0.02 + 0.34 * math.sin(math.pi * k / 14) ** 0.75) for k in range(15)], (x, 0, zc), (0, 0, -s), (0, 1, 0), 0x5E6670, UNI, carte=False)
    at.solide(((x0 + x1) / 2, 1.6, zc), (x1 - x0, 3.2, 2 * w))


def tunnel(at):
    l, d, h1, h2 = 44.0, 2.35, 1.90, 4.60
    pierre, zv = 0xA8A296, -0.80
    murs_droits(at, 0, l, -d, d, h1, 0x8E8C8A, PIERRE, sol=(0x7E776E, TERRE))
    berceau(at, 0, l, -d, d, h1, h2, 0x8E5646, VIEILLE_BRIQUE)
    haut = profil_voute(-d, d, h1, h2)
    mur_de_bout(at, 0, 1, haut, [(0.0, "romaine")], 0x9A5C48, VIEILLE_BRIQUE, pierre)
    mur_de_bout(at, l, -1, haut, [], 0x9A5C48, VIEILLE_BRIQUE, pierre)
    for x in (1.0, 11.8, 26.6, 38.0):
        with at.ici((x, 0, 0)):
            arc_libre(at, d, h1, h2, 0.60, 0.12, pierre, PIERRE, 18, 0.0, x)
    # La voie : un mètre d'un rail à l'autre, pas un de plus.
    for k in range(int((l - 2.6) / 0.78)):
        at.boite((1.6 + 0.78 * k, 0.03, zv), (0.24, 0.12, 1.75), mele(0x6E5440, 0x564434, alea(k)), style=BOIS, biseau=0.0, sans="y", fil=2)
    for m in (-1, 1):
        at.boite(((1.2 + l - 2.4) / 2, 0.145, zv + m * 0.50), (l - 3.6, 0.10, 0.030), 0x7E5A48, style=ROUILLE, biseau=0.0, sans="y")
        at.boite(((1.2 + l - 2.4) / 2, 0.20, zv + m * 0.50), (l - 3.6, 0.028, 0.062), 0xA8AEB6, style=METAL, biseau=0.0, sans="y")
    for k in range(60):
        r = 0.05 + 0.05 * alea(k * 3.3)
        z = (zv + 0.95 + 0.35 * alea(k)) if k % 2 else (zv - 1.0 - 0.3 * alea(k))
        at.boite((1.5 + (l - 3) * alea(k * 1.7), r * 0.4, z), (r * 1.6, r, r * 1.3), mele(0x8A8680, 0x6A6660, alea(k * 5.1)), base=rot_y(k * 1.1), style=UNI, biseau=0.0)
    voiture(at, 14.0, 24.6, zv)
    # Le heurtoir, son fanal, et le mur derrière lequel passent les vrais trains.
    x = l - 2.6
    for m in (-1, 1):
        at.boite((x, 0.55, zv + m * 0.55), (0.24, 1.10, 0.24), 0x6E5440, style=BOIS, fil=1)
        at.boite((x + 0.55, 0.42, zv + m * 0.55), (1.35, 0.20, 0.20), 0x6E5440, style=BOIS, base=rot((0, 0, 1), -0.62), fil=0)
        at.tour((x - 0.16, 0.95, zv + m * 0.55), [(0.0, 0.0), (0.14, 0.0), (0.16, 0.05), (0.06, 0.08), (0.06, 0.16)], 0x3E434C, 14, METAL, base=np.stack([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], 1).astype(float))
    at.boite((x, 0.95, zv), (0.28, 0.34, 1.70), 0xC0403A, style=BOIS, fil=2)
    at.solide((x + 0.4, 0.7, zv), (1.2, 1.4, 1.8))
    at.tour((x, 1.12, zv), [(0.07, 0.0), (0.085, 0.02), (0.085, 0.17), (0.05, 0.22), (0.0, 0.24)], 0x3E434C, 12, METAL)
    at.boule((x - 0.085, 1.22, zv), (0.022, 0.052, 0.052), 0xFF6A5A, 10, 6, LUMIERE)
    at.lampe((x - 0.30, 1.24, zv), 4.0, 0xFF7A66, 0.05, perso=0.5, portee=5.0)
    at.poly([(-0.55, 0), (0.55, 0), (0.55, 0.55), (-0.55, 0.55)], (l - 0.012, 2.55, 0.55), (0, 0, 1), (0, 1, 0), 0xFFFFFF, GRILLE_JOUR, carte=False)
    at.ciel((l - 0.10, 2.82, 0.55), (-1, -0.25, 0), 1.0, 0.45, 9.0, 0xCFE0FF)
    with at.ici((l - 0.03, 1.75, 1.0), base=np.stack([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], 1)):
        at.boite((0, 0, 0), (1.9, 0.52, 0.05), 0x2A4F9A, biseau=0.01)
        at.ecriteau("TERMINUS", (0, 0.07, 0.03), 0.0, 84, 0xFFFFFF)
        at.ecriteau("tout le monde est descendu en 1948", (0, -0.15, 0.03), 0.0, 28, 0xF0E6CC)
    # Le quai : un banc, une horloge arrêtée, des bagages que personne n'a réclamés, le levier du signal.
    xb = 30.0
    for h, p in ((0.46, 0.0), (0.80, 0.18), (0.98, 0.21)):
        at.boite((xb, h, d - 0.42 + p), (1.80, 0.04 if h < 0.5 else 0.13, 0.42 if h < 0.5 else 0.035), 0x9A6A3E, style=BOIS)
    for u in (-0.75, 0.75):
        at.boite((xb + u, 0.23, d - 0.40), (0.06, 0.46, 0.36), 0x3E434C, style=METAL)
    at.solide((xb, 0.5, d - 0.32), (1.80, 1.0, 0.50))
    with at.ici((xb, 2.12, d - 0.10), math.pi):
        horloge(at, 0.24, 0x3A3C46)
    for k, (x, z, t, c, a) in enumerate(((27.6, 1.95, (0.80, 0.44, 0.46), 0x7A4A32, 0.1), (27.75, 1.92, (0.56, 0.24, 0.36), 0x3E6A7A, -0.15), (28.5, 1.98, (0.42, 0.56, 0.24), 0x8E3A3E, 0.25))):
        y = t[1] / 2 + (0.44 if k == 1 else 0.0)
        at.boite((x, y, z), t, c, angle=a, biseau=0.02)
        for u in (-0.28, 0.28):
            at.boite((x + u * t[0], y, z), (0.035, t[1] + 0.012, t[2] + 0.012), 0xC9A468, angle=a, biseau=0.0)
        at.boite((x, y + t[1] / 2 + 0.03, z), (0.14, 0.03, 0.03), 0x3A2E28, angle=a)
        if k != 1:
            at.solide((x, y, z), t, a)
    xl = 34.4
    at.boite((xl, 0.12, d - 0.55), (0.62, 0.24, 0.36), 0x3E434C, style=METAL)
    at.tube([(xl, 0.20, d - 0.55), (xl - 0.22, 1.12, d - 0.55)], 0.022, 0xB0B6BE, 8, METAL)
    at.tube([(xl - 0.22, 1.10, d - 0.55), (xl - 0.27, 1.30, d - 0.55)], 0.030, 0xC0403A, 8, UNI)
    at.solide((xl, 0.5, d - 0.5), (0.62, 1.0, 0.44))
    with at.ici((xl, 1.72, d - 0.03), math.pi):
        at.boite((0, 0, 0), (0.80, 0.26, 0.03), 0xF4EEDC, biseau=0.004)
        at.ecriteau("SIGNAL", (0, 0.045, 0.018), 0.0, 42, 0xB8403A)
        at.ecriteau("ne pas toucher", (0, -0.065, 0.018), 0.0, 28, 0x3A3040)
    at.tube([(xl + 1.2, 0, d - 0.35), (xl + 1.2, 2.75, d - 0.35)], 0.045, 0x3E434C, 8, METAL)
    at.boite((xl + 1.2, 2.55, d - 0.42), (0.30, 0.62, 0.16), 0x2E3038, style=METAL)
    for k, c in enumerate((0xFF6A5A, 0x5A4A3A)):
        at.boule((xl + 1.05 - 0.01, 2.70 - 0.28 * k, d - 0.42), (0.02, 0.085, 0.085), c, 12, 7, LUMIERE if k == 0 else UNI)
    at.lampe((xl + 0.85, 2.70, d - 0.45), 3.0, 0xFF7A66, 0.05, portee=5.0)
    for x, m in ((6.0, 1), (12.6, 1), (28.4, -1), (33.0, 1), (39.5, -1)):
        with at.ici((x, 0, 0)):
            hublot_mural(at, 2.45, m * d * math.sqrt(1 - ((2.45 - h1) / (h2 - h1)) ** 2), m, 0xFFD29A, 13.0)
    point(at, "banc", (xb, 0, d - 1.05), (0, 0, 1))
    point(at, "levier", (xl - 0.1, 0, d - 1.15), (0, 0, 1))
    point(at, "voiture", (19.3, 0, 0.95), (0, 0, -1))
    point(at, "bagages", (27.9, 0, 1.15), (0, 0, 1))
    point(at, "devant", (3.0, 0, 0.8), (1, 0, 0))


def projecteur_de_chantier(at, x, y, z, angle, force=22.0, vers=(0, -0.9, 1)):
    with at.ici((x, y, z), angle):
        for k in range(3):
            a = math.tau * k / 3 + 0.5
            at.tube([(0.36 * math.cos(a), 0.0, 0.36 * math.sin(a)), (0, 0.95, 0)], 0.014, 0xE8B83C, 5, METAL)
        at.tube([(0, 0.80, 0), (0, 1.55, 0)], 0.018, 0xE8B83C, 6, METAL)
        with at.ici((0, 1.62, 0.02), base=rot((1, 0, 0), 0.55)):
            at.boite((0, 0, 0), (0.34, 0.24, 0.10), 0x3E434C, style=METAL)
            at.boite((0, 0, 0.052), (0.28, 0.18, 0.012), 0xFFF2D0, style=LUMIERE, biseau=0.0)
        at.projecteur((0, 1.62, 0.16), vers, force * 9.0, 0xFFF0D2, 1.35, 0.7, 0.10)
        if not at.fantome:
            b, o = at.repere
            p = b @ np.array([0, 1.3, 0.8]) + o
            at.fiche.setdefault("lampes", []).append([round(float(k), 2) for k in p] + [0.9, 7.0, "fff0d2", LAMPES])


def necropole(at):
    l, w, bas, h = 15.0, 4.3, -0.62, 3.15
    terre, planche_ = 0x9A7A58, 0xA5815A
    with durs(at):
        for m in (-1, 1):
            z = m * w
            at.rect((0 if m < 0 else l, bas, z), (l if m < 0 else -l, 0, 0), (0, h - bas, 0), terre, TERRE)
            at.rect((0, bas, m * 1.0 if m > 0 else -w), (0, 0, w - 1.0), (l, 0, 0), fonce(terre, 0.12), TERRE, carte=True)
            at.rect((0 if m > 0 else l, bas, m * 1.0), (l if m > 0 else -l, 0, 0), (0, -bas, 0), fonce(terre, 0.05), TERRE)
        at.rect((0, 0, -1.0), (0, 0, 2.0), (l, 0, 0), 0x8A7458, TERRE, carte=True)
        at.rect((0, h, w), (0, 0, -2 * w), (l, 0, 0), 0xA8AEB2, BETON, carte=True)
    haut = [(-w, bas), (-w, h), (w, h), (w, bas)]
    for x, sens in ((0.0, 1), (l, -1)):
        d, a1, a2, _, _ = reseau.SORTES["romaine"]
        pts = haut + [(1.4, bas), (1.4, 0.0)] + bouche("romaine")[::-1] + [(-1.4, 0.0), (-1.4, bas)]
        with durs(at):
            at.poly([(-sens * z, y) for z, y in pts], (x, 0, 0), (0, 0, -sens), (0, 1, 0), terre, TERRE)
        claveaux(at, x, 0.0, "romaine", sens, 0xB9664A)
    for k in range(6):                       # les poutres de la gare, au-dessus
        at.boite((1.25 + 2.5 * k, h - 0.16, 0), (0.34, 0.32, 2 * w), 0x969CA2, style=BETON, biseau=0.0)
    # La passerelle des fouilleurs.
    for k in range(int(l / 0.30)):
        at.boite((0.15 + 0.30 * k, 0.018, 0.02 * (alea(k) - 0.5)), (0.27, 0.036, 1.86), mele(planche_, 0x8A6846, alea(k * 1.7)), style=BOIS, biseau=0.0, sans="y", fil=2)
    for m in (-1, 1):
        for k in range(6):
            x = 0.7 + 2.72 * k
            at.boite((x, 0.45, m * 0.96), (0.06, 0.90, 0.06), 0x8A6846, style=BOIS, biseau=0.0, sans="y")
        for y in (0.50, 0.86):
            at.tube([(0.7 + 13.6 * t / 30, y - 0.06 * abs(math.sin(math.pi * t / 6)), m * 0.96) for t in range(31)], 0.012, 0xE8D8B0, 5, TISSU, bouts=False)
        at.solide((l / 2, 0.6, m * 1.0), (l, 1.2, 0.10))
    # Les tombes, propres et numérotées ; on a posé un drap dessus, on ne dérange personne.
    nums = iter((12, 27, 41, 58, 73, 96, 112, 140, 163, 176))
    for m in (-1, 1):
        for k in range(5):
            x, z = 1.75 + 2.85 * k, m * (2.60 + 0.35 * (k % 2))
            a = 0.10 * (alea(k * 3 + m) - 0.5)
            with at.ici((x, bas, z), a):
                if (k + (m > 0)) % 3 == 0:      # un cercueil de plomb
                    at.boite((0, 0.17, 0), (1.95, 0.34, 0.56), PLOMB, style=METAL)
                    at.boite((0, 0.355, 0), (2.02, 0.05, 0.63), clair(PLOMB, 0.10), style=METAL)
                    for u in (-0.6, 0.0, 0.6):
                        at.tube([(x_, 0.384, z_) for x_, z_ in ((u - 0.18, -0.24), (u + 0.18, 0.24))], 0.009, clair(PLOMB, 0.25), 4, METAL)
                        at.tube([(x_, 0.384, z_) for x_, z_ in ((u - 0.18, 0.24), (u + 0.18, -0.24))], 0.009, clair(PLOMB, 0.25), 4, METAL)
                else:                            # un coffre de tuiles, et son drap
                    for j in range(5):
                        for c in (-1, 1):
                            at.boite((-0.80 + 0.40 * j, 0.15, c * 0.33), (0.37, 0.34, 0.045), mele(0xC27048, 0xA85A3C, alea(j + k * 2 + c)), base=rot((1, 0, 0), -c * 0.12), style=UNI)
                    for c in (-1, 1):
                        at.boite((c * 1.0, 0.15, 0), (0.045, 0.32, 0.56), 0xB4643F, style=UNI)
                    at.nappe(lambda s, t: (-0.92 + 1.84 * s, 0.20 + 0.055 * math.sin(math.pi * t) + 0.016 * math.sin(s * 23 + 3 * k) * math.sin(math.pi * t), (0.27 - 0.54 * t)), 16, 6, 0xF1ECDF, TISSU, carte=False)
                at.boite((1.16, 0.16, 0.40), (0.02, 0.32, 0.02), 0xE8E2D0, biseau=0.0)
                at.boite((1.16, 0.34, 0.41 if m < 0 else 0.39), (0.20, 0.11, 0.012), 0xF7F2E4, biseau=0.0)
                at.ecriteau("T. %d" % next(nums), (1.16, 0.34, 0.419 if m < 0 else 0.381), 0.0 if m < 0 else math.pi, 28, 0x2E3A4A)
                if k % 2:
                    jarre(at, -1.22, 0.0, 0.30, 0.75, k)
                    at.tour((-1.10, 0.0, -0.22), [(0.0, 0.0), (0.05, 0.0), (0.09, 0.05), (0.075, 0.055), (0.0, 0.02)], 0xB8543C, 12, POTERIE)
    for x, z, a in ((3.4, -3.6, 0.3), (9.4, 3.6, math.pi - 0.3), (13.0, -3.5, -0.2)):
        projecteur_de_chantier(at, x, bas, z, a, 26.0)
    for x, z, c in ((4.7, 1.6, 0x3E6EA8), (5.05, 1.75, 0xE0803A), (10.8, -1.7, 0x3E6EA8)):
        at.tour((x, bas, z), [(0.0, 0.0), (0.11, 0.0), (0.145, 0.26), (0.150, 0.265), (0.135, 0.255), (0.10, 0.05), (0.0, 0.05)], c, 14, UNI)
    # Le panneau : la dame aux fibules d'argent, arrivée de très loin.
    with at.ici((7.5, 0, -0.72)):
        for m in (-1, 1):
            at.boite((m * 0.62, 0.62, -0.02), (0.05, 1.24, 0.05), 0x8A6846, style=BOIS, biseau=0.0)
        with at.ici((0, 1.28, 0)):
            at.boite((0, 0, 0), (1.50, 0.86, 0.04), 0xF4EEDC, biseau=0.006)
            f = Fresque(_Direct(at), (-0.44, -0.40, 0.021), (1, 0, 0))
            f.aplat([(-0.26, 0.03), (0.26, 0.03), (0.26, 0.77), (-0.26, 0.77)], 0x9CC0C8)
            f.aplat([(-0.20, 0.03), (0.20, 0.03), (0.17, 0.30), (0.09, 0.40), (-0.09, 0.40), (-0.17, 0.30)], 0x7A3E5A)
            f.aplat([(-0.115, 0.30), (0.115, 0.30), (0.13, 0.52), (0.09, 0.66), (0.0, 0.70), (-0.09, 0.66), (-0.13, 0.52)], 0xB4743A)
            f.rond(0, 0.51, 0.078, 0.10, 0xF0C8A4)
            f.aplat([(-0.085, 0.55), (0.0, 0.60), (0.085, 0.55), (0.075, 0.63), (0.0, 0.66), (-0.075, 0.63)], 0xB4743A)
            for m in (-1, 1):
                f.rond(m * 0.032, 0.515, 0.011, 0.016, 0x3A5E7A, segs=9)
                f.rond(m * 0.115, 0.335, 0.040, 0.026, 0xE4EAF0, segs=12)
                f.rond(m * 0.115, 0.335, 0.018, coul=0xB03A48, segs=10)
            f.trait([(-0.022, 0.455), (0.0, 0.448), (0.022, 0.455)], 0.008, 0xA8504A)
            for t, y, k in (("176 TOMBES", 0.28, 46), ("du IIe au Ve siècle", 0.18, 28), ("Certaines dames venaient", 0.04, 24), ("de la mer Noire.", -0.03, 24), ("Leurs broches d'argent", -0.13, 24), ("aussi.", -0.20, 24)):
                at.ecriteau(t, (0.27, y, 0.024), 0.0, k, 0x3A3040 if k < 40 else 0x8E2A3E)
        at.solide((0, 0.7, -0.05), (1.5, 1.4, 0.24))
    point(at, "panneau", (7.5, 0, 0.35), (0, 0, -1))
    point(at, "tombes", (4.6, 0, 0.5), (0, 0, 1))
    point(at, "devant", (1.8, 0, 0), (1, 0, 0))


# --- Sous la rue Baudrière : la cour de Grignote Ier, roi des rats ---------------------------------------------------------------------------------------------------

def au_mur(at, R, a, y=0.0, avance=0.0):
    """Le repère d'un point du mur rond : x le long du mur, y en haut, z vers le milieu de la chambre."""
    r = R - avance
    return at.ici((r * math.cos(a), y, r * math.sin(a)), base=np.stack([[-math.sin(a), 0, math.cos(a)], [0, 1, 0], [-math.cos(a), 0, -math.sin(a)]], 1))


def cour_des_rats(at, R, pans, portes):
    g0, g1 = max(pans, key=lambda p: p[1] - p[0])
    milieu = (g0 + g1) / 2
    bois = 0x9A7248
    # Les étages de leur ville : des corniches de planches, des portes de bouchon, des fenêtres allumées.
    for i, (y, m) in enumerate(((0.98, 0.12), (1.72, 0.16), (2.44, 0.22), (3.12, 0.34))):
        a0, a1 = g0 + m, g1 - m
        n = int((a1 - a0) * R / 0.62)
        for k in range(n):
            a = a0 + (a1 - a0) * (k + 0.5) / n
            if i < 2 and abs(a - milieu) < 0.30:
                continue
            with au_mur(at, R, a):
                at.boite((0, y, 0.13), ((a1 - a0) * R / n - 0.02, 0.035, 0.28), mele(bois, 0x7E5C3C, alea(k * 1.9 + i)), style=BOIS, biseau=0.0)
                if k % 2:
                    at.boite((0, y - 0.09, 0.07), (0.04, 0.15, 0.15), fonce(bois, 0.2), style=BOIS, biseau=0.0)
        nb = int((a1 - a0) * R / 0.44)
        for k in range(nb):
            a = a0 + (a1 - a0) * (k + 0.3 + 0.4 * alea(k * 3.1 + i)) / nb
            if i < 2 and abs(a - milieu) < 0.36:
                continue
            q = alea(k * 7.7 + i * 2.3)
            with au_mur(at, R, a, y + 0.02):
                if q < 0.36:                    # une porte
                    c = (0xC0504A, 0x3E7A8A, 0xD8963A, 0x5E8A4A)[k % 4]
                    at.poly([(-0.07, 0), (0.07, 0), (0.07, 0.16)] + [(0.07 * math.cos(math.pi * j / 8), 0.16 + 0.07 * math.sin(math.pi * j / 8)) for j in range(1, 8)] + [(-0.07, 0.16)], (0, 0, 0.012), (1, 0, 0), (0, 1, 0), c, BOIS, carte=False)
                    at.tube([(-0.08, 0, 0.012), (-0.08, 0.16, 0.012)] + [(-0.08 * math.cos(math.pi * j / 8), 0.16 + 0.08 * math.sin(math.pi * j / 8), 0.012) for j in range(1, 8)] + [(0.08, 0.16, 0.012), (0.08, 0, 0.012)], 0.012, 0xE6D9BC, 5, UNI)
                    at.boule((0.042, 0.10, 0.018), 0.008, LAITON, 6, 4, OR)
                elif q < 0.86:                  # une fenêtre allumée, ses volets
                    h = 0.20 + 0.06 * alea(k)
                    at.boite((0, h, 0.010), (0.13, 0.15, 0.012), 0xFFD890, style=LUMIERE, biseau=0.0)
                    for u in (0.0,):
                        at.boite((u, h, 0.020), (0.010, 0.15, 0.008), 0x6A4830, biseau=0.0)
                        at.boite((0, h, 0.020), (0.13, 0.010, 0.008), 0x6A4830, biseau=0.0)
                    for m_ in (-1, 1):
                        at.boite((m_ * 0.105, h, 0.022), (0.060, 0.16, 0.012), (0x4E7A8E, 0xB4584A, 0x6E8A4E)[k % 3], biseau=0.0)
                    if q > 0.70:                # un pot de fleurs dans un dé à coudre
                        at.tour((0, h - 0.085, 0.045), [(0.018, -0.030), (0.024, 0.0), (0.0, 0.0)], 0xB4BAC2, 8, METAL)
                        at.boule((0, h - 0.066, 0.045), (0.034, 0.022, 0.024), (0xE8748A, 0xF0C04A)[k % 2], 7, 4)
                else:                           # une cheminée en dé, un fil à linge
                    at.tube([(0, 0.05, 0.04), (0, 0.30, 0.04), (0.05, 0.34, 0.06)], 0.020, 0x8A929C, 7, METAL)
    # Les fils à linge : des chaussettes dépareillées. On sait enfin où elles vont.
    for i, (a, b, y) in enumerate(((g0 + 0.35, g0 + 0.85, 2.30), (milieu + 0.42, milieu + 0.95, 2.36), (g1 - 1.0, g1 - 0.45, 1.62), (milieu - 1.0, milieu - 0.45, 3.02))):
        p, q = (np.array([(R - 0.36) * math.cos(t), y, (R - 0.36) * math.sin(t)]) for t in (a, b))
        n = 10
        fil = [p + (q - p) * k / n - np.array([0, 0.10 * 4 * (k / n) * (1 - k / n), 0]) for k in range(n + 1)]
        at.tube(fil, 0.005, 0xE8DCC0, 4, bouts=False)
        d = _unit(q - p)
        vers = _unit(np.cross(d, (0, 1, 0)))
        vers = vers if vers @ -(p + q) > 0 else -vers
        for k in range(1, n):
            c = (0xD8604A, 0x5E8EC0, 0xE8C04A, 0x7AA86A, 0xC070A0, 0xF0E8D8)[(k * 5 + i) % 6]
            e = [(-0.030, 0), (0.030, 0), (0.030, -0.12), (0.075, -0.165), (0.060, -0.20), (0.0, -0.185), (-0.030, -0.14)]
            for s in (1, -1):
                at.poly([(x * s, z) for x, z in e], fil[k] + vers * 0.004 * s, d * s, (0, 1, 0), c, TISSU, carte=False)
    # Le trône : une caisse de pommes, un coussin d'opéra, et un soleil de couverts.
    with au_mur(at, R, milieu, 0.0, 0.62):
        at.boite((0, 0.10, 0.28), (2.10, 0.20, 1.30), 0x8A6040, style=BOIS)
        at.solide((0, 0.10, 0.28), (2.10, 0.20, 1.30))
        at.boite((0, 0.44, 0.05), (0.78, 0.48, 0.56), 0xB08050, style=BOIS)
        for j in range(3):
            at.boite((0, 0.28 + 0.16 * j, 0.336), (0.80, 0.11, 0.02), 0xC09060, style=BOIS, biseau=0.0)
        at.ecriteau("POMMES D'ANJOU", (0, 0.44, 0.349), 0.0, 25, 0x8E2A3E)
        at.coussin((0, 0.74, 0.05), (0.72, 0.16, 0.52), 0x9A2440, style=VELOURS, n=3.6)
        for m in (-1, 1):
            for n_ in (-1, 1):
                at.boule((m * 0.34, 0.74, 0.05 + n_ * 0.24), 0.035, OR_ROI, 8, 5, OR)
        at.solide((0, 0.5, 0.05), (0.80, 1.0, 0.56))
        for k in range(13):
            a = math.pi * (k + 0.5) / 13
            d = np.array([math.cos(a), math.sin(a), 0])
            c = np.array([0, 1.02, -0.26])
            e = 0.56 + 0.10 * (k % 2)
            at.tube([c + d * 0.16, c + d * e], [0.012, 0.009], 0xC8CED6, 5, METAL)
            t = np.array([-d[1], d[0], 0])
            if k % 2:                            # une fourchette
                at.tube([c + d * e - t * 0.030, c + d * (e + 0.03) - t * 0.034, c + d * (e + 0.03) + t * 0.034, c + d * e + t * 0.030], 0.009, 0xC8CED6, 4, METAL)
                for j in (-1, 0, 1):
                    at.tube([c + d * (e + 0.03) + t * 0.030 * j, c + d * (e + 0.13) + t * 0.030 * j], 0.006, 0xC8CED6, 4, METAL)
            else:                                # une cuillère
                at.boule(c + d * (e + 0.06), (0.040, 0.040, 0.012), 0xD8DEE6, 9, 5, METAL, base=np.stack([t, d, (0, 0, 1)], 1))
        at.boule((0, 1.02, -0.26), (0.20, 0.20, 0.05), 0xB4483A, 16, 6, VELOURS)
        at.tour((0, 1.02, -0.225), [(0.0, 0.03), (0.10, 0.026), (0.115, 0.0)][::-1], 0xE8B84A, 16, OR, base=np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float))
        at.ecriteau("G I", (0, 1.02, -0.185), 0.0, 40, 0x6E2A3A)
        # Le trésor : du fromage, des boutons, une montre, et beaucoup de pièces d'un centime.
        for m, k0 in ((-1, 0), (1, 40)):
            for k in range(26):
                r, t = 0.32 * math.sqrt(alea(k0 + k)), alea(k0 + k * 2.1) * math.tau
                h = 0.20 + max(0.0, 0.22 - 0.6 * r) * alea(k * 1.3 + k0)
                at.tour((m * 0.78 + r * math.cos(t), h, 0.42 + r * math.sin(t) * 0.8), [(0.0, 0.0), (0.040, 0.0), (0.040, 0.008), (0.0, 0.008)], (0xD8903A, 0xE8C04A, 0xC8CED6, 0xB0603A)[k % 4], 9, OR, base=rot((1, 0, 0), 0.5 * (alea(k * 3.3) - 0.5)))
        for x, z, a in ((-0.92, 0.02, 0.4), (0.95, 0.05, -0.7)):
            pts = [(0.0, 0.0), (0.34, -0.10), (0.34, 0.10)]
            with at.ici((x, 0.20, z), a):
                at.extruder([(p, q) for p, q in pts], (0, 0, 0), (1, 0, 0), (0, 0, -1), 0.17, 0xF2CC58, UNI)
                for j in range(4):
                    at.boule((0.14 + 0.06 * j, 0.05 + 0.03 * (j % 2), 0.045 + 0.018 * j), (0.022, 0.020, 0.008), 0xC89A30, 7, 4)
        lampe_tempete(at, -1.0, 0.20, 0.72, 4.5)
        point(at, "grignote", (0, 0.82, 0.10), (0, 0, 1))
        point(at, "audience", (0, 0, 2.35), (0, 0, -1))
    # Le tapis rouge, une écharpe de supporter très usée.
    f = np.array([math.cos(milieu), 0, math.sin(milieu)])
    r = np.array([-math.sin(milieu), 0, math.cos(milieu)])
    at.rect(f * (R - 0.95) + r * 0.36 + [0, 0.012, 0], -f * (R - 0.95 - 1.52), -r * 0.72, 0xA82A3C, TISSU, carte=True)
    for m in (-1, 1):
        at.rect(f * (R - 0.95) + r * (0.36 if m < 0 else -0.30) + [0, 0.015, 0], -f * (R - 0.95 - 1.52), -r * 0.06, 0xE8C060, TISSU, carte=False)
    # L'orchestre : une boîte de sardines, deux boîtes de conserve, un peigne.
    with au_mur(at, R, milieu + 0.62, 0.0, 0.85):
        for k, (x, h, c) in enumerate(((-0.22, 0.20, 0xC8583A), (0.02, 0.26, 0x4E7AA0), (0.24, 0.17, 0xD8A83A))):
            conserve(at, x, 0.0, 0.0, c, h / 0.11, 14)
        with at.ici((0.62, 0.0, 0.05), -0.4):
            at.boite((0, 0.05, 0), (0.46, 0.09, 0.30), 0xC8CED6, style=METAL, biseau=0.02)
            for j in range(4):
                at.tube([(-0.20, 0.10, -0.06 + 0.04 * j), (0.20, 0.10, -0.06 + 0.04 * j)], 0.003, 0x3A3C46, 3, METAL)
        at.solide((0.1, 0.13, 0), (1.0, 0.26, 0.5))
        point(at, "orchestre", (0.0, 0, 0.55), (0, 0, 1))
    with au_mur(at, R, milieu, 3.42, 0.21):
        at.boite((0, 0.10, 0.02), (2.7, 0.44, 0.04), 0x6E2A3A, style=BOIS)
        at.ecriteau("SA MAJESTÉ GRIGNOTE Ier", (0, 0.17, 0.045), 0.0, 60, 0xF0CC70)
        at.ecriteau("roi des rats, prince des croûtes, duc du dessous", (0, 0.0, 0.045), 0.0, 32, 0xF4E8D0)
    for k, a in enumerate((g0 + 0.55, milieu - 0.72, milieu + 1.05, g1 - 0.5)):
        with au_mur(at, R, a, 2.62):
            at.tour((0, -0.16, 0.30), [(0.0, 0.0), (0.05, 0.02), (0.06, 0.08), (0.04, 0.13)], 0xFFD890, 10, LUMIERE, vitre=True)
            at.tube([(0, -0.03, 0.30), (0, 0.06, 0.24), (0, 0.10, 0.0)], 0.008, 0x3A3F48, 5, METAL)
            at.lampe((0, -0.10, 0.34), 5.0, 0xFFC87A, 0.05, perso=0.55, portee=6.0)
    for k in range(9):
        a = g0 + 0.35 + (g1 - g0 - 0.7) * k / 8
        if abs(a - milieu) > 0.30:
            r = R - 1.15 - 0.55 * alea(k * 3.7)
            point(at, "rat_%d" % (k + 1), (r * math.cos(a), 0, r * math.sin(a)), (f * (R - 1.4) - np.array([r * math.cos(a), 0, r * math.sin(a)])))


def vanne(s, numero):
    """Le gros robinet d'une conduite, contre un mur (z = 0 ; la chambre est vers +z). Le volant, lui, tourne : c'est un objet du
    jeu (objets_dessous.py), posé au point « axe »."""
    bleu, clair_, boulon = 0x3E6E86, 0x5E8EA4, 0xB8C0C8
    couche = np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float)
    s.tube([(0, 0.0, 0.32), (0, 1.86, 0.32), (0, 1.99, 0.29), (0, 2.06, 0.20), (0, 2.08, 0.08), (0, 2.08, -0.05)], 0.150, bleu, 18, METAL, bouts=False)
    for y in (0.05, 0.74, 1.56, 1.84):
        s.tour((0, y - 0.03, 0.32), [(0.150, 0.0), (0.215, 0.0), (0.215, 0.06), (0.150, 0.06)], clair_, 20, METAL)
        for k in range(8):
            a = math.tau * (k + 0.5) / 8
            s.boule((0.184 * math.cos(a), y + 0.034, 0.32 + 0.184 * math.sin(a)), (0.017, 0.012, 0.017), boulon, 6, 3, METAL)
    s.tour((0, 0.78, 0.32), [(0.150, 0.0), (0.215, 0.10), (0.235, 0.36), (0.215, 0.62), (0.150, 0.74)], bleu, 20, METAL)
    # Le chapeau de la vanne et sa tige, vers celui qui tourne.
    s.tour((0, 1.15, 0.46), [(0.150, 0.0), (0.150, 0.10), (0.190, 0.10), (0.190, 0.15), (0.085, 0.17), (0.070, 0.27), (0.0, 0.27)], bleu, 18, METAL, base=couche)
    s.tube([(0, 1.15, 0.70), (0, 1.15, 0.86)], 0.022, 0xC8CED6, 9, METAL)
    for m in (-1, 1):
        s.tube([(m * 0.10, 1.15, 0.60), (m * 0.075, 1.15, 0.76), (0, 1.15, 0.79)], 0.016, bleu, 7, METAL)
    s.solide((0, 1.0, 0.36), (0.48, 2.0, 0.72))
    # Un suintement, une flaque, et le cadran qui dit « 1909 ».
    s.tour((0.0, 1.62, 0.44), [(0.0, 0.0), (0.085, 0.0), (0.085, 0.035), (0.070, 0.040), (0.0, 0.032)], LAITON, 16, OR, base=couche)
    s.tour((0.0, 1.62, 0.477), [(0.068, 0.0), (0.0, 0.002)], 0xF6EEDA, 16, base=couche)
    s.tube([(0, 1.62, 0.484), (-0.040, 1.645, 0.484)], 0.005, 0xB8323A, 4)
    with s.ici((0, 0, 0.09)):                   # le mur est rond : à plat, elles s'y enfonceraient
        plaque_a_plat(s, "Vanne n° %d" % numero, 2.62)
        s.ecriteau("modèle 1909, sens unique", (0, 2.40, 0.02), 0.0, 30, 0xF4E8D0)
    hublot_mural(s, 2.95, 0.0, -1, CHAUD, 13.0)
    point(s, "vanne", (0, 0, 1.46), (0, 0, -1))
    point(s, "axe", (0, 1.15, 0.88), (0, 0, 1))


def embarcadere(s):
    """Au Ralliement, on prend la baignoire : un panneau, un quai de deux planches, une corde, une sonnette de vélo."""
    for x in (-0.95, 0.95):
        s.tube([(x, 0.0, 0.18), (x, 2.42, 0.18)], 0.030, 0x7A5438, 7, BOIS)
        s.boule((x, 2.45, 0.18), 0.048, OR_ROI, 9, 6, OR)
    s.boite((0, 2.02, 0.20), (2.10, 0.62, 0.05), 0x2E4A7A, style=BOIS)
    s.ecriteau("EMBARCADÈRE", (0, 2.17, 0.229), 0.0, 78, 0xF8E8B8)
    s.ecriteau("Grands Collecteurs, ligne 1 (la seule)", (0, 1.99, 0.229), 0.0, 37, 0xF4ECDC)
    s.ecriteau("Départ : quand ça déborde", (0, 1.85, 0.229), 0.0, 37, 0xF0C060)
    s.boite((0, 0.05, 0.46), (2.0, 0.10, 0.62), 0x9A7248, style=PLANCHE)
    s.solide((0, 0.05, 0.46), (2.0, 0.10, 0.62))
    for x in (-0.72, 0.72):
        s.tour((x, 0.10, 0.60), [(0.075, 0.0), (0.060, 0.05), (0.060, 0.20), (0.095, 0.25), (0.080, 0.31), (0.0, 0.32)], 0x4A4E58, 14, METAL)
    s.tube([(-0.72 + 1.44 * k / 12, 0.30 - 0.5 * (k / 12) * (1 - k / 12) + 0.02, 0.60 + 0.07 * math.sin(k)) for k in range(13)], 0.020, 0xD8C49A, 7, TISSU)
    s.tour((0.95, 1.22, 0.225), [(0.050, 0.0), (0.050, 0.014), (0.034, 0.038), (0.0, 0.046)], 0xE4E8EE, 14, METAL, base=np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float))
    for k in range(3):                          # trois canards qui attendent d'être rejoués
        with s.ici((-0.42 + 0.30 * k, 0.10, 0.36), 0.4 - 0.5 * k):
            s.boule((0, 0.045, 0), (0.060, 0.045, 0.080), 0xF8D232, 12, 7)
            s.boule((0, 0.115, 0.040), 0.040, 0xF8D232, 10, 7)
            s.boule((0, 0.108, 0.084), (0.022, 0.009, 0.020), 0xF08A2E, 7, 4)
    lampe_tempete(s, 0.72, 0.415, 0.60, 5.0)
    point(s, "pilote", (-0.72, 0.10, 1.05), (0.15, 0, 1))


def terminus(s):
    """Au Port-Ligny d'en dessous : une caisse pour signer, une bouée, et la fin de la ligne 1."""
    s.boite((0, 2.05, 0.15), (1.70, 0.50, 0.05), 0x2E4A7A, style=BOIS)
    s.ecriteau("TERMINUS", (0, 2.13, 0.179), 0.0, 84, 0xF8E8B8)
    s.ecriteau("Tout le monde descend. Surtout l'eau.", (0, 1.93, 0.179), 0.0, 33, 0xF4ECDC)
    with s.ici((-1.45, 1.45, 0.24), 0.32):
        s.tube([(0.27 * math.cos(a), 0.27 * math.sin(a), 0.05) for a in np.linspace(0, math.tau, 25)[:-1]], 0.062, 0xE8E0D0, 10, UNI, True)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            s.tube([(0.27 * math.cos(a + d), 0.27 * math.sin(a + d), 0.05) for d in (-0.22, 0.0, 0.22)], 0.066, 0xC8443A, 10)
    s.boite((0, 0.30, 0.95), (0.86, 0.60, 0.50), 0xA87C4E, style=BOIS)
    for y in (0.12, 0.30, 0.48):
        s.boite((0, y, 1.206), (0.88, 0.13, 0.02), 0xB88C5C, style=BOIS, biseau=0.0)
    s.ecriteau("SARDINES, NANTES", (0, 0.30, 1.219), 0.0, 30, 0x2E4A7A)
    s.boite((0, 0.605, 0.95), (0.70, 0.012, 0.42), 0x9A2440, style=VELOURS, biseau=0.0)
    s.solide((0, 0.30, 0.95), (0.88, 0.60, 0.52))
    s.tour((0.27, 0.61, 1.02), [(0.0, 0.0), (0.040, 0.0), (0.044, 0.05), (0.020, 0.058), (0.020, 0.068), (0.0, 0.068)], 0x2A3A6A, 11, METAL)
    lampe_tempete(s, -0.28, 0.61, 0.86, 5.0)
    point(s, "table", (0, 0.612, 0.98), (0, 0, 1))
    point(s, "signer", (0, 0, 1.80), (0, 0, -1))


DECORS["baudriere"] = cour_des_rats
AJOUTS.update(freppel=lambda s: vanne(s, 1), academie=lambda s: vanne(s, 2), ralliement=embarcadere, port=terminus)
SALLES = {"caveau": caveau, "crypte": crypte, "abri": abri, "casemate": casemate, "cairn": cairn, "puits": puits, "hublot": hublot, "ronceray": ronceray,
          "caves": caves, "thermes": thermes, "mithra": mithra, "tunnel": tunnel, "necropole": necropole}
