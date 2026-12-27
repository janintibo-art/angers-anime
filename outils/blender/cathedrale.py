"""La cathédrale Saint-Maurice (voir salles.py), rebâtie d'après le plan de 1983 et les coupes de 1852 que publie l'Inventaire
(dossier IA49000779) : ils donnent la disposition et les cotes, rien n'en est copié.

Une seule nef de trois travées carrées, une croisée, deux bras, un chœur d'une travée et une abside ronde. Les voûtes sont
bombées, à l'angevine : leurs clés montent trois mètres plus haut que les grands arcs. À dix mètres, une coursière court devant
les baies, en retrait du mur. X va du portail vers l'abside, Z du nord vers le sud, l'axe est à Z = 20. Les vitraux viennent de
outils/vitraux/. Vrai, supposé et inventé : outils/monuments/SOURCES.md, section v58."""
import math
import os
import sys

from meubles import *  # noqa: F401,F403
from meubles import _unit
from cathedrale_meubles import meubler
from demeures import OR_ANCIEN, tenture_murale
from monuments import HAUT, repere_mur

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vitraux"))
import roses  # noqa: E402
import vitraux  # noqa: E402

AXE = 20.0
ARCS = (0.0, 15.9, 31.8, 47.7, 63.9, 80.1)             # les grands arcs qui traversent
NORD, SUD, FOND_NORD, FOND_SUD = 11.8, 28.2, -3.6, 44.2
CENTRE, RAYON = 85.3, 8.2                              # l'abside
COURSIERE, NAISSANCE, HAUT_MUR, HAUT_ARC, CLE = 10.1, 13.7, 23.3, 22.6, 27.0
RETRAIT, EP = 0.95, 0.65                               # le mur des baies est en retrait ; la demi-épaisseur des grands arcs
TUFFEAU, JOINT, VOUTE, NERVURE, FERRONNERIE = 0xEADFC8, 0xE2D5BA, 0xF1E9D8, 0xE4D7BC, 0x33343E
SOL = 0xC9BDA6
ROSE_Y, ROSE_K = 17.0, 0.97


# --- Les courbes -----------------------------------------------------------------------------------------------------------

def brise(a, h, n=12):
    """Un arc brisé de demi-portée a et de hauteur h : des points (x, y), de gauche à droite."""
    r = (a * a + h * h) / (2 * a)
    gauche = [(-a + r - r * math.cos(q), r * math.sin(q)) for q in np.linspace(0, math.acos(max(-1.0, (r - a) / r)), n)]
    return gauche + [(-x, y) for x, y in gauche[-2::-1]]


def hauteur_arc(u, rho):
    """La hauteur (de 0 à 1) d'un arc brisé à la place u (de -1 à 1), quand sa flèche vaut rho fois sa demi-portée."""
    r = (rho * rho + 1) / 2
    return math.sqrt(max(0.0, r * r - (min(1.0, abs(u)) + r - 1) ** 2)) / rho


def crochet(s, p, d, long, large, coul=None):
    """Une feuille de chapiteau, vue de sa seule face : quatre pans, et le bout qui s'enroule."""
    p, d = np.asarray(p, float), _unit(d)
    cote = _unit(np.cross(d, HAUT) if abs(d[1]) < 0.98 else np.array([1.0, 0, 0]))
    n = _unit(np.cross(cote, d))
    if n[1] > 0:
        cote, n = -cote, -n
    m, b = p + d * long * 0.55 - n * long * 0.10, p + d * long * 0.92 + n * long * 0.26
    g, dr = m + cote * large / 2, m - cote * large / 2
    q, nn = [p, g, b, dr, m + n * long * 0.10], [n, n + cote * 0.7, n - d * 0.5, n - cote * 0.7, n]
    t = np.array([[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]])
    if np.dot(np.cross(q[4] - q[0], q[1] - q[0]), n) < 0:
        t = t[:, ::-1]
    s.lot(q, nn, t, clair(NERVURE, 0.25) if coul is None else coul)


def ligne_(pts, z=0.0):
    return [(p[0], p[1], z) for p in pts]


def ruban(s, p, q, coul, style=PIERRE, envers=False, carte=True):
    """La surface entre deux lignes de même nombre de points (en trois dimensions)."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    n = len(p)
    s.nappe(lambda t, k: p[int(round(t * (n - 1)))] * (1 - k) + q[int(round(t * (n - 1)))] * k, n - 1, 1, coul, style, carte=carte, envers=envers)


# --- Les voûtes ------------------------------------------------------------------------------------------------------------

def voutain(s, cle, e0, e1, sommet, rho, coul=VOUTE, nu=12, nv=9, pied=NAISSANCE, surhausse=0.0):
    """Un voûtain bombé : de la clé jusqu'au mur ou au grand arc, entre deux nervures. `sommet` : le haut de l'arc du bout,
    `surhausse` : ce dont cet arc est monté tout droit avant de tourner (les travées serrées de l'abside)."""
    kx, ky, kz = cle
    S, D = sommet - pied, ky - pied
    e0, e1 = np.asarray(e0, float), np.asarray(e1, float)
    droit = surhausse / S

    def p(t, k):
        u = 2 * t - 1
        e = e0 + (e1 - e0) * t
        d = D * math.sqrt(max(0.0, 1 - k * k))
        crete = S + (D - S) * (1 - k ** 1.9)
        bout = 0.0 if abs(u) > 0.9999 else droit + (1 - droit) * hauteur_arc(u, rho)
        f = (1 - u * u) + (bout - (1 - u * u)) * k ** 1.5
        return np.array([kx + (e[0] - kx) * k, pied + d + max(0.0, crete - d) * f, kz + (e[1] - kz) * k])
    a, b = p(0.5, 0.5), p(0.7, 0.5)
    c = p(0.5, 0.7)
    haut_ = np.cross(b - a, c - a)[1] > 0
    large, long = float(np.hypot(*(e1 - e0))), float(np.hypot(*((e0 + e1) / 2 - [kx, kz])) * 1.25)
    s.nappe(p, nu, nv, coul, PIERRE, carte=True, envers=haut_, taille=(large, long), uv=lambda t, k: ((t - 0.5) * k * large, k * long))


def nervure(s, cle, e, gros=0.19, pied=NAISSANCE, coul=NERVURE, crete=None):
    """L'ogive qui monte d'une pile à la clé. `crete` : une lierne, qui part du haut d'un arc (sa hauteur) au lieu d'une pile."""
    kx, ky, kz = cle
    pts = []
    for q in np.linspace(0, math.pi / 2, 12):
        k = math.cos(q)
        y = pied + (ky - pied) * math.sin(q) if crete is None else crete + (ky - crete) * (1 - k ** 1.9)
        pts.append(np.array([kx + (e[0] - kx) * k, y, kz + (e[1] - kz) * k]))
    bas = [p - HAUT * gros * 0.45 for p in pts]
    s.tube(bas, gros, coul, 6, UNI, bouts=False)
    s.tube([p - HAUT * gros * 1.25 for p in pts], gros * 0.42, clair(coul, 0.18), 3, UNI, bouts=False)


def cle_de_voute(s, x, z, r=0.62, y=CLE, coul=OR_ANCIEN):
    """La clé sculptée : une couronne de feuilles dorées."""
    s.tour((x, y - 0.62, z), [(0.0, 0.0), (r * 0.30, 0.0), (r * 0.62, 0.10), (r * 0.66, 0.18), (r, 0.24), (r, 0.42), (r * 0.8, 0.62)], coul, 18, OR)
    for k in range(10):
        a = math.tau * k / 10
        d = np.array([math.cos(a), 0.0, math.sin(a)])
        feuille(s, np.array([x, y - 0.44, z]) + d * r * 0.55, d + [0, -0.35, 0], r * 0.62, r * 0.36, clair(coul, 0.15), 0.5)


def travee(s, x0, x1, z0, z1, bouts, liernes=False, cle=CLE):
    """La voûte d'une travée. `bouts` : pour chaque côté (nord, est, sud, ouest), (le haut de l'arc, sa flèche sur sa demi-portée)."""
    c = ((x0 + x1) / 2, cle, (z0 + z1) / 2)
    coins = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    for k in range(4):
        a, b = coins[k], coins[(k + 1) % 4]
        voutain(s, c, a, b, *bouts[k])
        nervure(s, c, a)
        if liernes:
            nervure(s, c, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), 0.13, crete=bouts[k][0])
    cle_de_voute(s, c[0], c[2], y=cle)


def grand_arc(s, ou, sens, demi, demi_haut, orne=True, haut=HAUT_ARC, dos=23.0, large=EP):
    """Un grand arc entre deux piles : `ou` le milieu de sa portée au sol, `sens` : « z » s'il traverse la nef, « x » s'il ouvre un bras.
    `demi_haut` : la demi-portée des voûtains qu'il reçoit, `dos` : leur hauteur."""
    d3 = np.array([0.0, 0.0, 1.0]) if sens == "z" else np.array([1.0, 0.0, 0.0])
    with s.ici((ou[0], NAISSANCE, ou[1]), base=np.stack([d3, HAUT, np.cross(d3, HAUT)], 1)):
        dedans, dehors = brise(demi, haut - NAISSANCE, 12), brise(demi_haut, dos - NAISSANCE + 0.03, 12)
        ruban(s, ligne_(dedans, -large), ligne_(dedans, large), JOINT, UNI)
        ruban(s, ligne_(dedans, large), ligne_(dehors, large), TUFFEAU)
        ruban(s, ligne_(dedans, -large), ligne_(dehors, -large), TUFFEAU, envers=True)
        for z in (-large + 0.16, large - 0.16):
            s.tube(ligne_([(x * 0.988, y - 0.05) for x, y in dedans], z), 0.20, NERVURE, 7, UNI, bouts=False)
        for z in (-large - 0.02, large + 0.02):
            s.tube(ligne_([(x * 1.055, y * 1.035 + 0.02) for x, y in dedans], z), 0.09, clair(NERVURE, 0.2), 5, UNI, bouts=False)
        if orne:                                       # une fleur sculptée tous les deux claveaux, au creux de l'arc
            p = np.array(brise(demi, haut - NAISSANCE, 13))
            for k in range(1, len(p) - 1):
                t = _unit(np.array([*(p[k + 1] - p[k - 1]), 0.0]))
                n = np.array([t[1], -t[0], 0.0])
                m = np.array([p[k][0], p[k][1], 0.0]) + n * 0.03
                for q in range(4):
                    a = math.pi / 4 + math.pi * q / 2
                    d = t * math.cos(a) + np.array([0, 0, 1.0]) * math.sin(a)
                    feuille(s, m, d + n * 0.25, 0.26, 0.17, clair(NERVURE, 0.25), 0.4, haut=tuple(n))


# --- Les piles -------------------------------------------------------------------------------------------------------------

PILE = [(-1.75, 0.0), (-1.75, 0.5), (-1.2, 0.5), (-1.2, 1.1), (-0.72, 1.1), (-0.72, 1.5), (0.72, 1.5), (0.72, 1.1), (1.2, 1.1), (1.2, 0.5), (1.75, 0.5), (1.75, 0.0)]
FUTS = [(-0.34, 1.52, 0.30), (0.34, 1.52, 0.30), (-0.96, 1.16, 0.22), (0.96, 1.16, 0.22), (-1.48, 0.56, 0.17), (1.48, 0.56, 0.17)]
PILE_COIN = [(-1.75, 0.0), (-1.75, 0.5), (-1.2, 0.5), (-1.2, 1.1), (-0.72, 1.1), (-0.72, 1.5), (0.72, 1.5), (0.72, 1.12), (1.12, 1.12), (1.12, 0.72), (1.5, 0.72), (1.5, -0.72),
             (1.1, -0.72), (1.1, -1.2), (0.5, -1.2), (0.5, -1.75), (0.0, -1.75)]
FUTS_COIN = [(-0.34, 1.52, 0.30), (0.34, 1.52, 0.30), (1.52, 0.34, 0.30), (1.52, -0.34, 0.30), (-0.96, 1.16, 0.22), (1.10, 1.10, 0.25), (1.16, -0.96, 0.22), (-1.48, 0.56, 0.17), (0.56, -1.48, 0.17)]
TOURNE = {0: lambda x, z: (x, z), 1: lambda x, z: (-z, x), 2: lambda x, z: (-x, -z), 3: lambda x, z: (z, -x)}


def chapiteau_simple(s, x, y, z, r, h=1.15, feuilles=6, segs=9, rangs=2):
    s.tour((x, y, z), [(r * 1.20, 0.0), (r * 1.02, 0.12), (r * 1.60, h * 0.87), (r * 1.72, h)], NERVURE, segs, UNI)
    for rang in range(rangs):
        for k in range(feuilles):
            a = math.tau * (k + 0.5 * rang) / feuilles
            q = np.array([x + r * 1.04 * math.cos(a), y + 0.12 + 0.36 * h * rang, z + r * 1.04 * math.sin(a)])
            crochet(s, q, (math.cos(a) * (0.42 + 0.25 * rang), 1.0, math.sin(a) * (0.42 + 0.25 * rang)), h * 0.46, r * 0.90)


def pile(s, x, z, tour, contour=PILE, futs=FUTS, solide=True, haut=NAISSANCE):
    """Une pile composée : des angles en escalier, des colonnes engagées, une frise de feuillage qui en fait tout le tour."""
    f = TOURNE[tour]
    pts = [np.array([x + a, z + b]) for a, b in (f(*p) for p in contour)]
    h = haut - 1.15
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.array([b[0] - a[0], 0.0, b[1] - a[1]])
        s.rect((a[0], 0.0, a[1]), d, HAUT * h, TUFFEAU, PIERRE, carte=True)
    ligne = [(p[0], 0.0, p[1]) for p in pts]
    s.moulure(ligne, [(0.34, 0.0), (0.34, 0.34), (0.24, 0.42), (0.27, 0.54), (0.08, 0.80), (0.05, 0.92), (0.0, 0.95)], fonce(TUFFEAU, 0.05), UNI, -1.0, carte=False)
    s.moulure([(p[0], h, p[2]) for p in ligne], [(0.0, 0.0), (0.07, 0.04), (0.02, 0.11), (0.06, 0.50), (0.22, 0.90), (0.30, 0.94), (0.30, 1.15)], NERVURE, UNI, -1.0, carte=False)
    for a, b in zip(ligne[:-1], ligne[1:]):            # les feuilles de la frise
        a, b = np.array(a), np.array(b)
        d = b - a
        long = float(np.linalg.norm(d))
        n = np.cross(d / long, HAUT)
        for k in range(int(round(long / 0.34))):
            q = a + d * (k + 0.5) / max(1, int(round(long / 0.34))) + n * 0.05
            for rang in (0, 1):
                crochet(s, q + HAUT * (h + 0.10 + 0.40 * rang), n * (0.45 + 0.2 * rang) + HAUT, 0.52, 0.28)
    for a, b, r in futs:
        a, b = f(a, b)
        cx, cz = x + a, z + b
        s.tour((cx, 0.0, cz), [(r * 1.75, 0.0), (r * 1.75, 0.36), (r * 1.5, 0.46), (r * 1.2, 0.78), (r, 0.94)], fonce(TUFFEAU, 0.04), 10, UNI)
        s.tour((cx, 0.0, cz), [(r, 0.94), (r, h)], clair(TUFFEAU, 0.12), 10, PIERRE, carte=True)
        s.tour((cx, COURSIERE - 0.35, cz), [(r * 1.02, 0.0), (r * 1.28, 0.16), (r * 1.02, 0.32)], NERVURE, 10, UNI)
        chapiteau_simple(s, cx, h, cz, r)
    if solide:
        for (a, b), (l, p) in (((0.0, 0.55), (2.5, 1.2)), ((0.0, 0.9), (1.5, 1.9))) if contour is PILE else (((0.0, 0.0), (2.4, 2.4)), ((0.0, 0.9), (1.5, 1.9)), ((0.9, 0.0), (1.9, 1.5))):
            a, b = f(a, b)
            if tour % 2:
                l, p = p, l
            s.solide((x + a, 3.0, z + b), (l, 6.0, p))


# --- Les murs --------------------------------------------------------------------------------------------------------------

def mur_perce(s, long, y0, y1, arcs, coul=TUFFEAU, z=0.0, haut=None, trous=()):
    """Un mur (dans le repère du mur) percé d'arcs brisés qui partent du pied : (milieu, demi-portée, naissance, sommet)."""
    pts = [(0.0, y0)]
    for m, a, yn, h in sorted(arcs):
        pts += [(m - a, y0), (m - a, yn)] + [(m + x, yn + y) for x, y in brise(a, h - yn, 9)[1:-1]] + [(m + a, yn), (m + a, y0)]
    pts += [(long, y0)] + (haut or [(long, y1), (0.0, y1)])
    s.poly(pts, (0, 0, z), (1, 0, 0), HAUT, coul, PIERRE, trous)


def ebrasement(s, m, a, yn, h, z0, z1, coul=JOINT, n=9):
    """L'épaisseur d'un arc, de z0 (devant) à z1 (derrière). `n` : autant de points que le mur qu'il traverse."""
    tour = [(m - a, 0.0), (m - a, yn)] + [(m + x, yn + y) for x, y in brise(a, h - yn, n)[1:-1]] + [(m + a, yn), (m + a, 0.0)]
    ruban(s, ligne_(tour, z1), ligne_(tour, z0), coul, UNI)


def archivolte(s, m, a, yn, h, z, r, coul=NERVURE, bas=0.0):
    pts = [(m - a, bas)] * (bas < yn) + [(m + x, yn + y) for x, y in brise(a, h - yn, 9 if a > 3 else 6)] + [(m + a, bas)] * (bas < yn)
    s.tube(ligne_(pts, z), r, coul, 6 if a > 3 else 5, UNI, bouts=False)


def coursiere(s, x0, x1, y=COURSIERE):
    """Le passage devant les baies : sa corniche à modillons, et son garde-corps de fer à volutes (1782-1784)."""
    s.rect((x0, y, 0.12), (x1 - x0, 0, 0), (0, 0, -RETRAIT - 0.12), JOINT, DALLES)
    s.moulure([(x0, y, 0), (x1, y, 0)], [(0.0, -0.62), (0.10, -0.50), (0.12, -0.34), (0.34, -0.20), (0.40, -0.18), (0.40, 0.0), (0.12, 0.0)], NERVURE, UNI, -1.0)
    nb = max(2, int(round((x1 - x0) / 1.55)))
    pas = (x1 - x0) / nb
    for k in range(nb):
        s.boite((x0 + pas * (k + 0.5), y - 0.36, 0.17), (0.24, 0.26, 0.34), clair(NERVURE, 0.1), biseau=0.0, sans="zy")
    z = 0.26
    for h, r in ((0.10, 0.020), (0.92, 0.030)):
        s.tube([(x0, y + h, z), (x1, y + h, z)], r, FERRONNERIE, 4, METAL, bouts=False)
    for k in range(nb + 1):
        x = min(x1 - 0.02, max(x0 + 0.02, x0 + pas * k))
        s.tube([(x, y, z), (x, y + 0.92, z)], 0.024, FERRONNERIE, 4, METAL, bouts=False)
        if k < nb:                                     # deux volutes dos à dos, et une bague
            for c in (-1, 1):
                q = [(0.22, 0.38), (0.12, 0.28), (0.24, 0.14), (0.37, 0.28), (0.26, 0.50), (0.08, 0.62), (0.16, 0.84), (0.32, 0.76)]
                s.tube([(x0 + pas * (k + 0.5) + c * a * pas, y + b, z) for a, b in q], 0.020, FERRONNERIE, 3, METAL, bouts=False)
            if k % 2 == 0:
                s.boule((x0 + pas * (k + 0.5), y + 0.50, z), 0.055, OR_ANCIEN, 5, 3, OR)


def _tour_baie(m, bas, haut, large, n=9):
    """Une baie en plein cintre : du pied gauche au pied droit, par le haut."""
    r = large / 2
    return [(m - r, bas), (m - r, (bas + haut - r) / 2)] + [(m - r * math.cos(t), haut - r + r * math.sin(t)) for t in np.linspace(0, math.pi, n)] + [(m + r, (bas + haut - r) / 2), (m + r, bas)]


def baie(s, m, bas, haut, large, case, fond=-0.55, ouvre=0.26, force=1.0, cle=""):
    """Une haute baie : son embrasure qui s'évase, sa colonnette de chaque côté, son vitrail (voir outils/vitraux/vitraux.py)."""
    dehors, dedans = _tour_baie(m, bas - 0.35, haut + ouvre, large + 2 * ouvre), _tour_baie(m, bas, haut, large)
    ruban(s, ligne_(dedans, fond), ligne_(dehors, 0.0), JOINT, PIERRE)
    s.rect((m - large / 2 - ouvre, bas - 0.35, 0.0), (large + 2 * ouvre, 0, 0), (0, 0.35, fond), JOINT, PIERRE)      # l'appui, en pente
    r = large / 2 + ouvre + 0.13
    s.tube(ligne_([(m - r * math.cos(t), haut + ouvre - large / 2 - ouvre + r * math.sin(t)) for t in np.linspace(0, math.pi, 13)], 0.07), 0.13, NERVURE, 7, UNI, bouts=False)
    s.verriere(case, (m - large / 2 - 0.02, bas - 0.02, fond + 0.01), (large + 0.04, 0, 0), (0, haut - bas + 0.04, 0), cle)
    s.ciel((m, (bas + haut) / 2, fond + 0.12), (0, -0.25, 1), large * 0.9, (haut - bas) * 0.9, 8.5 * large * (haut - bas) * force, teinte_de(case))
    return dehors


def colonnette(s, x, y0, y1, z=0.10, r=0.115):
    s.tour((x, y0, z), [(r * 1.7, 0.0), (r * 1.5, 0.16), (r, 0.24), (r, y1 - y0 - 0.44)], clair(NERVURE, 0.15), 7, UNI, carte=False)
    chapiteau_simple(s, x, y1 - 0.44, z, r, 0.44, 5, 7, 1)


_TEINTES = {}


def teinte_de(case):
    """La couleur moyenne d'un vitrail, pour le jour diffus qu'il laisse passer."""
    if case not in _TEINTES:
        from PIL import Image
        image, (u0, v0, u1, v1) = vitraux.CASES[case]
        im = Image.open(os.path.join(vitraux.DOSSIER, image + ".webp")).convert("RGB")
        w, h = im.size
        m = np.asarray(im.crop((int(u0 * w), int(v0 * h), int(u1 * w), int(v1 * h))).resize((8, 32), Image.BOX), float).reshape(-1, 3) / 255.0
        m = m[m.max(1) > 0.12].mean(0)
        m = m / m.max() * 0.55 + 0.45
        _TEINTES[case] = int(m[0] * 255) << 16 | int(m[1] * 255) << 8 | int(m[2] * 255)
    return _TEINTES[case]


def haut_de_mur(long, a0, a1, sommet, n=12, pied=NAISSANCE):
    """Le contour d'un mur sous sa voûte, à partir de la coursière. Il passe un peu derrière la voûte : pas de jour entre les deux."""
    m, demi = (a0 + a1) / 2, (a1 - a0) / 2 + 0.22
    g, d = min(0.0, m - demi), max(long, m + demi)
    arc = [(m - x, pied + y) for x, y in brise(demi, sommet - pied + 0.22, n)]
    return [(g, COURSIERE), (d, COURSIERE)] + [(d, pied)] * (d > m + demi) + arc + [(g, pied)] * (g < m - demi)


def etage(s, long, a0, a1, baies, sommet=HAUT_MUR, pied=NAISSANCE, oculus=None):
    """Le haut du mur, en retrait derrière la coursière : ses baies, l'arc qui porte la voûte. `baies` : (milieu, large, vitrail, clé)."""
    with s.ici((0, 0, -RETRAIT)):
        trous = []
        for m, large, case, cle in baies:
            trous.append(baie(s, m, 10.95, 19.75, large, case, cle=cle))
        if oculus:
            m, y, r, case = oculus
            rond = lambda q, z, n=20: [(m + q * math.cos(t), y + q * math.sin(t), z) for t in np.linspace(0, math.tau, n + 1)]
            trous.append([p[:2] for p in rond(r + 0.16, 0)[:-1]])
            ruban(s, rond(r + 0.16, 0.0), rond(r, -0.45), JOINT, UNI)
            s.tube(rond(r + 0.24, 0.05)[:-1], 0.10, NERVURE, 6, UNI, True)
            s.verriere(case, (m - r, y - r, -0.44), (2 * r, 0, 0), (0, 2 * r, 0))
            s.ciel((m, y, -0.3), (0, -0.25, 1), r * 1.5, r * 1.5, 16.0, teinte_de(case))
        s.poly(haut_de_mur(long, a0, a1, sommet, pied=pied), (0, 0, 0), (1, 0, 0), HAUT, TUFFEAU, PIERRE, trous)
        demi = (a1 - a0) / 2
        for f, z, r in ((0.965, 0.10, 0.17), (0.915, 0.05, 0.10)):          # les deux boudins de l'arc
            s.tube(ligne_([((a0 + a1) / 2 + x * f, pied + y * f) for x, y in brise(demi, sommet - pied, 10)], z), r, NERVURE, 6, UNI, bouts=False)
        # Les colonnettes, de part et d'autre de chaque baie.
        for x in sorted({round(m + c * (large / 2 + 0.39), 2) for m, large, _, _ in baies for c in (-1, 1)}):
            colonnette(s, x, 10.60, 19.75 - baies[0][1] / 2 + 0.10)


def bas_de_nef(s, long, porte=None, tenture=None):
    """Le bas d'une travée de la nef : un grand arc de décharge, trois petites arcades dedans."""
    m, a, yn, h = long / 2, 5.8, 2.5, 9.0
    mur_perce(s, long, 0.0, COURSIERE, [(m, a, yn, h)])
    s.rect((m - a, 0.0, 0.0), (2 * a, 0, 0), (0, 0, -0.90), SOL, DALLES)
    ebrasement(s, m, a, yn, h, 0.0, -0.55)
    archivolte(s, m, a + 0.02, yn, h + 0.02, 0.02, 0.13)
    petits = [(m + c * 3.75, 1.30, 2.55, 4.75) for c in (-1, 0, 1)]
    with s.ici((0, 0, -0.55)):
        fond = [(m + a, yn)] + [(m - x, yn + y) for x, y in brise(a, h - yn, 12)[1:-1]] + [(m - a, yn), (m - a, 0.0)]
        pts = [(m - a, 0.0)]
        for c, q, n, t in petits:
            pts += [(c - q, 0.0), (c - q, n)] + [(c + x, n + y) for x, y in brise(q, t - n, 7)[1:-1]] + [(c + q, n), (c + q, 0.0)]
        s.poly(pts + [(m + a, 0.0)] + fond[:-1], (0, 0, 0), (1, 0, 0), HAUT, TUFFEAU, PIERRE)
        for k, (c, q, n, t) in enumerate(petits):
            ebrasement(s, c, q, n, t, 0.0, -0.32, n=7)
            archivolte(s, c, q + 0.02, n, t + 0.02, 0.03, 0.085)
            s.poly([(c - q, 0.0), (c + q, 0.0), (c + q, n)] + [(c - x, n + y) for x, y in brise(q, t - n, 7)[1:-1]] + [(c - q, n)], (0, 0, -0.32), (1, 0, 0), HAUT, fonce(TUFFEAU, 0.08), PIERRE)
            if porte is not None and k == 1:
                porte_de_chapelle(s, c, q, n, t, porte)
        if tenture is not None:
            tenture_murale(s, (m - 3.3, 0.0), (m + 3.3, 0.0), 5.15, 7.25, tenture, 3, 0.03)
    s.moulure([(0, 0.0, 0), (m - a, 0.0, 0)], [(0.22, 0.0), (0.22, 0.42), (0.10, 0.56), (0.0, 0.60)], fonce(TUFFEAU, 0.08), UNI, -1.0)
    s.moulure([(m + a, 0.0, 0), (long, 0.0, 0)], [(0.22, 0.0), (0.22, 0.42), (0.10, 0.56), (0.0, 0.60)], fonce(TUFFEAU, 0.08), UNI, -1.0)


def porte_de_chapelle(s, c, q, n, t, bois):
    """Une porte de bois à pentures, fermée, au fond d'une arcade."""
    with s.ici((0, 0, -0.30)):
        s.poly([(c - q + 0.05, 0.0), (c + q - 0.05, 0.0), (c + q - 0.05, n)] + [(c - x * 0.96, n + y * 0.98) for x, y in brise(q, t - n, 7)[1:-1]] + [(c - q + 0.05, n)], (0, 0, 0.05), (1, 0, 0), HAUT, bois, BOIS)
        for x in (-0.86, -0.43, 0.0, 0.43, 0.86):
            s.boite((c + x, 1.7, 0.055), (0.025, 3.3, 0.02), fonce(bois, 0.35), biseau=0.0)
        for y in (0.7, 2.3):
            for v in (-1, 1):
                s.tube([(c + v * 1.20, y, 0.09), (c + v * 0.60, y, 0.09), (c + v * 0.34, y + 0.16, 0.09), (c + v * 0.18, y + 0.06, 0.09)], 0.022, FERRONNERIE, 5, METAL)
                s.tube([(c + v * 0.60, y, 0.09), (c + v * 0.34, y - 0.16, 0.09), (c + v * 0.18, y - 0.06, 0.09)], 0.018, FERRONNERIE, 5, METAL)


def bas_a_arcature(s, long, nb, x0, x1, vide=()):
    """Le bas des bras et du chœur : une file d'arcs brisés sur colonnettes, creusés dans le mur."""
    pas = (x1 - x0) / nb
    arcs = [(x0 + pas * (k + 0.5), pas / 2 - 0.22, 5.55, 5.55 + max(pas / 2 - 0.2, 1.05 * (pas / 2 - 0.22)) * 1.25) for k in range(nb)]
    mur_perce(s, long, 0.0, COURSIERE, arcs)
    s.rect((x0, 0.0, 0.0), (x1 - x0, 0, 0), (0, 0, -0.36), SOL, DALLES)
    for k, (m, a, n, t) in enumerate(arcs):
        ebrasement(s, m, a, n, t, 0.0, -0.34)
        s.poly([(m - a, 0.0), (m + a, 0.0), (m + a, n)] + [(m - x, n + y) for x, y in brise(a, t - n, 9)[1:-1]] + [(m - a, n)], (0, 0, -0.34), (1, 0, 0), HAUT, fonce(TUFFEAU, 0.05), PIERRE)
        archivolte(s, m, a - 0.03, n, t - 0.03, 0.02, 0.10)
    for k in range(nb + 1):
        colonnette(s, x0 + pas * k, 0.0, 5.55, 0.02, 0.15)
    s.moulure([(0, 0.0, 0), (long, 0.0, 0)], [(0.20, 0.0), (0.20, 0.34), (0.10, 0.46), (0.0, 0.50)], fonce(TUFFEAU, 0.08), UNI, -1.0)
    return arcs


def mur_de_rose(s, long, a0, a1, case, cle):
    """Le fond d'un bras : la grande rose, sa dentelle de pierre taillée d'un seul bloc devant le verre."""
    m, n = long / 2, 64
    r0, r1 = 5.62, 5.42 * ROSE_K + 0.12
    rond = lambda r, z: [(m + r * math.cos(t), ROSE_Y + r * math.sin(t), z) for t in np.linspace(0, math.tau, n + 1)]
    with s.ici((0, 0, -RETRAIT)):
        s.poly(haut_de_mur(long, a0, a1, HAUT_MUR), (0, 0, 0), (1, 0, 0), HAUT, TUFFEAU, PIERRE, [[p[:2] for p in rond(r0, 0)[:-1]]])
        ruban(s, rond(r0, 0.0), rond(r1, -0.40), JOINT, UNI)
        s.tube(rond(r0 + 0.10, 0.06)[:-1], 0.17, NERVURE, 7, UNI, True)
        s.tube(rond(r0 - 0.06, -0.12)[:-1], 0.10, clair(NERVURE, 0.2), 6, UNI, True)
        # La dentelle : un disque de pierre, et tout ce que le verrier y a trouvé d'ouvert.
        ouvert = [np.array(g.simplify(0.012).exterior.coords)[:-1] * ROSE_K for g in roses.ajours()]
        s.extruder([p[:2] for p in rond(r1 + 0.02, 0)[:-1]], (0, 0, -0.62), (1, 0, 0), HAUT, 0.26, clair(NERVURE, 0.12), UNI, [g + [m, ROSE_Y] for g in ouvert], tranche=JOINT, lisse=0.6)
        for k in range(roses.PETALES):                  # un boudin le long de chaque pétale, une perle entre deux
            t = math.pi / 2 - (k + 0.5) * math.tau / roses.PETALES
            s.tube([(m + r * ROSE_K * math.cos(t), ROSE_Y + r * ROSE_K * math.sin(t), -0.33) for r in (1.45, 2.4, 3.4, 4.2)], [0.055, 0.050, 0.045, 0.040], clair(NERVURE, 0.25), 6, UNI)
        s.tube([(m + 1.30 * ROSE_K * math.cos(t), ROSE_Y + 1.30 * ROSE_K * math.sin(t), -0.33) for t in np.linspace(0, math.tau, 33)[:-1]], 0.075, clair(NERVURE, 0.25), 6, UNI, True)
        k = 5.4 * ROSE_K
        s.verriere(case, (m - k, ROSE_Y - k, -0.60), (2 * k, 0, 0), (0, 2 * k, 0), cle)
        s.ciel((m, ROSE_Y, -0.25), (0, -0.3, 1), 7.6, 7.6, 620.0, teinte_de(case))
        demi = (a1 - a0) / 2
        for f, z, r in ((0.965, 0.10, 0.17), (0.915, 0.05, 0.10)):
            s.tube(ligne_([((a0 + a1) / 2 + x * f, NAISSANCE + y * f) for x, y in brise(demi, HAUT_MUR - NAISSANCE, 13)], z), r, NERVURE, 7, UNI, bouts=False)


# --- Bâtir -----------------------------------------------------------------------------------------------------------------

def abside_pts(r, n=5):
    return [(CENTRE + r * math.cos(t), AXE + r * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, n + 1)]


CONTOUR = [(0.0, NORD), (47.7, NORD), (47.7, FOND_NORD), (63.9, FOND_NORD), (63.9, NORD)] + abside_pts(RAYON) + [(63.9, SUD), (63.9, FOND_SUD), (47.7, FOND_SUD), (47.7, SUD), (0.0, SUD)]
# Les baies de la nef, du portail vers la croisée. Au nord les vieux verres, au sud ceux d'après la guerre.
NEF_NORD = (("vierge", "enfance"), ("catherine", "jesse"), ("chevalier", "grisaille"))
NEF_SUD = (("moderne_vert", "moderne_bleu"), ("roi_rene", "moderne_vert"), ("moderne_bleu", "grisaille"))
DE_LA_QUETE = {"enfance": "enfance", "roi_rene": "roi_rene"}


def bati(s):
    coque(s, CONTOUR, CLE, 0, SOL, None, UNI, DALLES, murs_a_part=range(len(CONTOUR)))
    s.fiche.update(milieu=AXE, soleil=[0.12, -0.74, -0.66])
    s.soleil((0.12, -0.74, -0.66), 34.0, 0xFFF0D4, angle=0.006)
    long = ARCS[1]
    demi = long / 2 - EP
    # La nef : trois travées, deux murs.
    for k in range(3):
        for nord in (True, False):
            a, b = ((ARCS[k], NORD), (ARCS[k + 1], NORD)) if nord else ((ARCS[k + 1], SUD), (ARCS[k], SUD))
            with repere_mur(s, a, b):
                bas_de_nef(s, long, 0x5E3A26 if k == 0 else None, (31, 24, 37)[k] + (0 if nord else 9))
                coursiere(s, 0.0, long)
                cases = NEF_NORD[k] if nord else NEF_SUD[k][::-1]
                bout = 0.02 if k == 0 else EP           # la première travée touche le mur du portail
                etage(s, long, bout if nord else EP, long - (EP if nord else bout), [(long / 2 + c * 1.85, 2.5, q, DE_LA_QUETE.get(q, "")) for c, q in zip((-1, 1), cases)])
        travee(s, ARCS[k] + (EP if k else 0.02), ARCS[k + 1] - EP, NORD - RETRAIT, SUD + RETRAIT,
               [(HAUT_MUR, (HAUT_MUR - NAISSANCE) / demi), (23.0, 9.3 / 9.15), (HAUT_MUR, (HAUT_MUR - NAISSANCE) / demi), (23.0, 9.3 / 9.15)])
    # Les grands arcs, leurs piles.
    for x in ARCS[1:]:
        grand_arc(s, (x, AXE), "z", 6.7, 9.15 if x not in (ARCS[3], ARCS[4]) else 9.15)
    for x in (ARCS[1], ARCS[2], ARCS[5]):
        pile(s, x, NORD, 0)
        pile(s, x, SUD, 2)
    for x, z, t in ((ARCS[3], NORD, 0), (ARCS[4], NORD, 1), (ARCS[4], SUD, 2), (ARCS[3], SUD, 3)):
        pile(s, x, z, t, PILE_COIN, FUTS_COIN)
    milieu = (ARCS[3] + ARCS[4]) / 2
    for z in (NORD, SUD):
        grand_arc(s, (milieu, z), "x", 6.6, 8.1 + RETRAIT)
    # La croisée, le chœur, les deux bras.
    c = (23.0, 9.3 / 9.05)
    travee(s, ARCS[3] + EP, ARCS[4] - EP, NORD + EP, SUD - EP, [c, c, c, c], True)
    demi_c = (ARCS[5] - ARCS[4]) / 2 - EP
    travee(s, ARCS[4] + EP, ARCS[5] - EP, NORD - RETRAIT, SUD + RETRAIT, [(HAUT_MUR, 9.6 / demi_c), (23.0, 9.3 / 9.15), (HAUT_MUR, 9.6 / demi_c), (23.0, 9.3 / 9.15)], True)
    long = ARCS[5] - ARCS[4]
    for nord in (True, False):
        a, b = ((ARCS[4], NORD), (ARCS[5], NORD)) if nord else ((ARCS[5], SUD), (ARCS[4], SUD))
        with repere_mur(s, a, b):
            bas_a_arcature(s, long, 4, 1.9, long - 1.9)
            coursiere(s, 0.0, long)
            etage(s, long, EP, long - EP, [(long / 2 + c * 1.85, 2.5, q, "") for c, q in zip((-1, 1), ("jesse", "vierge") if nord else ("eveque", "catherine"))], oculus=(long / 2, 21.05, 0.62, "rosette_%d" % (0 if nord else 1)))
    for nord in (True, False):
        fond, mur = (FOND_NORD, NORD) if nord else (FOND_SUD, SUD)
        z0, z1 = (fond - RETRAIT, mur - EP) if nord else (mur + EP, fond + RETRAIT)
        demi_b, large = (z1 - z0) / 2, (ARCS[4] - ARCS[3])
        r_long, r_large = 9.6 / ((abs(mur - fond) - EP) / 2 + 0.1), 9.6 / (large / 2 + RETRAIT)
        bout, arc_ = (HAUT_MUR, max(1.0, r_large)), (23.0, 9.3 / 9.05)
        cote = (HAUT_MUR, max(1.0, 9.6 / demi_b))
        travee(s, ARCS[3] - RETRAIT, ARCS[4] + RETRAIT, z0, z1, [bout, cote, arc_, cote] if nord else [arc_, cote, bout, cote], True)
        # Le mur de la rose, puis les deux murs de côté.
        a, b = ((ARCS[3], fond), (ARCS[4], fond)) if nord else ((ARCS[4], fond), (ARCS[3], fond))
        with repere_mur(s, a, b):
            bas_a_arcature(s, large, 4, 0.6, large - 0.6)
            coursiere(s, 0.0, large)
            mur_de_rose(s, large, -RETRAIT + 0.0, large + RETRAIT, "rose_nord" if nord else "rose_sud", "rose_nord" if nord else "rose_sud")
        prof = abs(mur - fond)
        for ouest in (True, False):
            x = ARCS[3] if ouest else ARCS[4]
            haut_, bas_ = (x, mur), (x, fond)
            a, b = (haut_, bas_) if ouest == nord else (bas_, haut_)
            with repere_mur(s, a, b):
                bas_a_arcature(s, prof, 4, 1.9 if ouest == nord else 0.6, prof - (0.6 if ouest == nord else 1.9))
                coursiere(s, 0.0, prof)
                deb, fin = (EP, prof + RETRAIT) if ouest == nord else (-RETRAIT, prof - EP)
                m = (deb + fin) / 2
                q = {(True, True): ("grisaille", "chevalier"), (True, False): ("eveque", "grisaille"), (False, True): ("vierge", "grisaille"), (False, False): ("grisaille", "jesse")}[(nord, ouest)]
                etage(s, prof, deb, fin, [(m + c * 1.85, 2.5, k, "") for c, k in zip((-1, 1), q)], oculus=(m, 21.05, 0.62, "rosette_%d" % (2 + (ouest == nord))))
        for x, v in ((ARCS[3], 1), (ARCS[4], -1)):       # les colonnes d'angle, et le coin de la coursière
            w = 1 if nord else -1
            s.rect((x - (RETRAIT if v > 0 else 0.0), COURSIERE, fond - (RETRAIT if nord else 0.0)), (0, 0, RETRAIT), (RETRAIT, 0, 0), JOINT, DALLES)
            for dx, dz, r in ((0.42, 0.42, 0.26), (0.95, 0.20, 0.16), (0.20, 0.95, 0.16)):
                cx, cz = x + v * dx, fond + w * dz
                s.tour((cx, 0.0, cz), [(r * 1.75, 0.0), (r * 1.75, 0.36), (r * 1.2, 0.78), (r, 0.94), (r, NAISSANCE - 1.15)], clair(TUFFEAU, 0.12), 12, PIERRE, carte=True)
                chapiteau_simple(s, cx, NAISSANCE - 1.15, cz, r)
    abside(s)
    mur_ouest(s)


def abside(s):
    """Cinq pans et deux bouts droits : partout des baies serrées, une petite rose au-dessus."""
    cle, haut_, arc0 = (CENTRE, CLE, AXE), 22.4, 18.9
    bas, dehors = abside_pts(RAYON), abside_pts(RAYON + RETRAIT)
    pans = [((ARCS[5] + 0.0, NORD), bas[0], (ARCS[5] + EP, NORD - RETRAIT), dehors[0])] + [(bas[k], bas[k + 1], dehors[k], dehors[k + 1]) for k in range(5)] + [(bas[5], (ARCS[5], SUD), dehors[5], (ARCS[5] + EP, SUD + RETRAIT))]
    for k, (a, b, c, d) in enumerate(pans):
        droit = k in (0, 6)
        long, haut_long = float(np.hypot(b[0] - a[0], b[1] - a[1])), float(np.hypot(d[0] - c[0], d[1] - c[1]))
        demi = haut_long / 2
        voutain(s, cle, c, d, haut_, max(1.0, (haut_ - arc0) / demi), nu=8, surhausse=arc0 - NAISSANCE)
        with repere_mur(s, a, b):
            x0, x1 = (1.75 if k == 0 else 0.24), long - (1.75 if k == 6 else 0.24)
            bas_a_arcature(s, long, 1 if droit else 2, x0, x1)
            coursiere(s, 0.0, long)
        with repere_mur(s, c, d):
            with s.ici((0, 0, RETRAIT)):
                m = haut_long / 2
                q = [(m, 1.36, "etroite_%d" % (k % 4), "")] if droit else [(m - 0.92, 1.36, "etroite_%d" % (k % 4), ""), (m + 0.92, 1.36, "etroite_%d" % ((k + 1) % 4), "")]
                etage(s, haut_long, 0.0, haut_long, q, haut_, arc0, oculus=None if droit else (m, 20.75, 0.58, "rosette_%d" % (k % 4)))
    for k in range(6):                                 # les colonnes entre les pans, et leurs nervures
        t = -math.pi / 2 + math.pi * k / 5
        x, z = CENTRE + (RAYON - 0.10) * math.cos(t), AXE + (RAYON - 0.10) * math.sin(t)
        s.tour((x, 0.0, z), [(0.40, 0.0), (0.40, 0.36), (0.28, 0.78), (0.23, 0.94), (0.23, NAISSANCE - 1.15)], clair(TUFFEAU, 0.12), 12, PIERRE, carte=True)
        chapiteau_simple(s, x, NAISSANCE - 1.15, z, 0.23)
        nervure(s, cle, dehors[k], 0.16)
    for z in (NORD - RETRAIT, SUD + RETRAIT):
        nervure(s, cle, (ARCS[5] + EP, z), 0.16)
    voutain(s, cle, (ARCS[5] + EP, SUD + RETRAIT), (ARCS[5] + EP, NORD - RETRAIT), 23.0, 9.3 / 9.15)
    nervure(s, cle, (ARCS[5] + EP, AXE), 0.13, crete=23.0)
    cle_de_voute(s, CENTRE, AXE, 0.75)


def mur_ouest(s):
    """Le mur du portail : la porte de bois, et une grande baie que l'orgue cache."""
    with repere_mur(s, (0.0, SUD + RETRAIT), (0.0, NORD - RETRAIT)):
        long = SUD - NORD + 2 * RETRAIT
        mur_perce(s, long, 0.0, NAISSANCE, [(long / 2, 1.95, 3.6, 6.1)], haut=haut_de_mur(long, 0.0, long, 23.0)[2:])
        s.rect((long / 2 - 1.95, 0.0, 0.0), (3.9, 0, 0), (0, 0, -0.5), SOL, DALLES)
        ebrasement(s, long / 2, 1.95, 3.6, 6.1, 0.0, -0.5)
        for r, z in ((2.02, 0.02), (2.28, 0.10), (2.56, 0.16)):
            archivolte(s, long / 2, r, 3.6, 3.6 + 2.5 * r / 1.95, z, 0.12, clair(NERVURE, 0.06))
        with s.ici((long / 2, 0, -0.42)):
            for c in (-1, 1):
                for k in range(6):
                    s.boite((c * (0.17 + 0.325 * k), 2.1, 0.0), (0.315, 4.2, 0.10), fonce(0x5A3826, 0.10 * alea(k + 5 * c + 9)), style=BOIS)
                for y in (0.6, 1.9, 3.3):
                    s.tube([(c * 0.12, y, 0.07), (c * 0.9, y, 0.07), (c * 1.35, y + 0.18, 0.07), (c * 1.72, y + 0.05, 0.07)], 0.024, FERRONNERIE, 6, METAL)
                    s.tube([(c * 0.9, y, 0.07), (c * 1.35, y - 0.18, 0.07), (c * 1.72, y - 0.05, 0.07)], 0.022, FERRONNERIE, 6, METAL)
            s.boite((0, 4.28, 0.05), (4.0, 0.24, 0.22), JOINT)
            s.rect((-1.95, 0.0, -0.06), (3.9, 0, 0), (0, 4.4, 0), 0x2A1C14, UNI, carte=False)
            s.poly([(-1.95, 4.38), (1.95, 4.38)] + [(-x, 3.6 + y) for x, y in brise(1.95, 2.5, 9) if 3.6 + y > 4.42], (0, 0, 0.02), (1, 0, 0), HAUT, 0xEFE4CC, UNI)
            for k in range(5):
                x, hh = -1.0 + 0.5 * k, (0.55, 0.85, 1.15, 0.85, 0.55)[k]
                s.tour((x, 4.42, 0.06), [(0.0, 0.0), (0.14, 0.0), (0.10, hh * 0.6), (0.05, hh * 0.80), (0.0, hh * 0.82)], 0xF6ECD8, 9, UNI, base=np.diag([1, 1, 0.7]))
                s.boule((x, 4.42 + hh * 0.92, 0.08), 0.085, 0xF6ECD8, 8, 6)
                s.tour((x, 4.42 + hh * 0.92, 0.03), [(0.15, 0.0), (0.0, 0.01)], OR_ANCIEN, 12, OR, base=rot((1, 0, 0), math.pi / 2))


def cathedrale(s):
    bati(s)
    meubler(s)
