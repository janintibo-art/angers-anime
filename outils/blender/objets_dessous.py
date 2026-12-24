"""Les objets et les bêtes du dessous (scripts/objets_dessous.gd) :
python3 outils/blender/objets_dessous.py <dossier de sortie> [noms…]
Puis : godot --headless --path . -s outils/dessous/ranger_objets.gd -- <dossier de sortie> [noms…]

Des aplats et un trait d'encre, comme les objets de la ville : rien n'est cuit, la lumière vient du jeu. Ce qui se tient
debout regarde vers +z ; ce qui avance (rats au galop, baignoire, silure, canards) va vers -z. L'origine est au sol, ou là où
ça tourne : le moyeu d'une vanne, le cou d'une tête, l'épaule d'un bras, l'anse de la lanterne."""
import math
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atelier import *  # noqa: E402,F401,F403
from atelier import _unit  # noqa: E402

FONTE, FONTE_CLAIRE, FER = 0x4A4F5A, 0x6C7380, 0x8C93A0
OR_VIF, LAITON, CRAIE, BLANC = 0xF0C24A, 0xD8A23A, 0xF6F2E4, 0xF6F4EE
ROUGE, ROSE, NOIR = 0xC8382E, 0xE8A0A0, 0x211C2A
CREME, ORANGE = 0xF4E8CC, 0xF08A2C


# --- Des corps souples ------------------------------------------------------------------------------------------------------

def lisse(pts, n):
    """Une ligne brisée arrondie : n points de Catmull-Rom qui passent par tous les siens."""
    p = np.asarray(pts, float)
    p = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    res = []
    for t in np.linspace(0, len(p) - 3 - 1e-9, n):
        k = int(t)
        u = t - k
        a, b, c, d = p[k], p[k + 1], p[k + 2], p[k + 3]
        res.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(res)


def loft(s, pts, rx, ry, coul, segs=14, nb=16, cote=(1, 0, 0), style=UNI, relief=None, carre=2.0):
    """Un corps le long d'une ligne : en chaque point un ovale, `rx` selon `cote`, `ry` dans l'autre sens. `coul` : une couleur,
    ou f(tour, long) avec tour = 0 en haut (à l'opposé de la gravité), 0,5 dessous. `relief` : f(tour, long) → multiplicateur."""
    fait = lisse(np.concatenate([np.asarray(pts, float), np.asarray(rx, float)[:, None], np.asarray(ry, float)[:, None]], 1), nb)
    c, a, b = fait[:, :3], np.maximum(fait[:, 3], 0.0), np.maximum(fait[:, 4], 0.0)
    d = _unit(np.gradient(c, axis=0))
    u = np.tile(_unit(np.asarray(cote, float)), (nb, 1))
    u = _unit(u - (u * d).sum(1)[:, None] * d)
    v = np.cross(d, u)
    v *= np.where(v[:, 1:2] < -1e-6, -1.0, 1.0) if abs(d[nb // 2][1]) < 0.8 else np.where((v[:, 2:3]) < 0, -1.0, 1.0)
    an = np.linspace(0, math.tau, segs + 1)
    g = lambda x: np.sign(x) * np.abs(x) ** (2.0 / carre)
    p = np.zeros((nb, segs + 1, 3))
    for j in range(nb):
        for i in range(segs + 1):
            k = 1.0 if relief is None else relief(i / segs, j / (nb - 1))
            p[j, i] = c[j] + u[j] * a[j] * k * g(np.sin(an[i])) + v[j] * b[j] * k * g(np.cos(an[i]))
    ds, dt = np.gradient(p, axis=1), np.gradient(p, axis=0)
    ds[:, 0] = ds[:, -1] = (p[:, 1] - p[:, -2]) / 2
    n = np.cross(ds, dt)
    for j in range(nb):
        if np.linalg.norm(n[j], axis=1).max() < 1e-9 or a[j] < 1e-5 or b[j] < 1e-5:
            n[j] = d[j] * (-1.0 if j < nb / 2 else 1.0)
    n = _unit(n)
    milieu = nb // 2
    if (n[milieu] * (p[milieu] - c[milieu])).sum() < 0:
        for j in range(nb):
            if not (a[j] < 1e-5 or b[j] < 1e-5):
                n[j] = -n[j]
    tri = []
    w = segs + 1
    for j in range(nb - 1):
        for i in range(segs):
            q = [j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i]
            tri += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    tri = np.array(tri)
    P, N = p.reshape(-1, 3), n.reshape(-1, 3)
    aire = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    tri, aire = tri[np.linalg.norm(aire, axis=1) > 1e-12], aire[np.linalg.norm(aire, axis=1) > 1e-12]
    dos = (aire * N[tri].mean(1)).sum(1) < 0
    tri[dos] = tri[dos][:, ::-1]
    C = coul
    if callable(coul):
        C = np.array([rvb(coul(i / segs, j / (nb - 1))) for j in range(nb) for i in range(w)])
    s.lot(P, N, tri, C, None, style)


def plume(s, contour, o, u, v, epais, coul, style=UNI):
    """Une plaque mince vue des deux côtés (nageoire, oreille, étoffe), centrée sur son plan."""
    o, u, v = np.asarray(o, float), _unit(u), _unit(v)
    s.extruder(contour, o - np.cross(u, v) * epais / 2, u, v, epais, coul, style, dos=True)


def fourrure(k0, coul, ventre, bord=0.30, tache=0.0):
    """Une couleur de pelage : le ventre plus clair, le dos un peu tacheté."""
    def f(tour, long):
        bas = abs(tour - 0.5) * 2.0
        if bas < bord:
            return ventre
        q = alea(int(tour * 9) * 7.3 + int(long * 9) * 13.1 + k0)
        return fonce(coul, tache) if q < 0.35 else coul
    return f


# --- Les plaques, le chantier, la lanterne ------------------------------------------------------------------------------------

def couronne_a_la_craie(s, y, k=1.0, z0=0.0):
    """Le signe du roi, d'un seul geste et deux fois plutôt qu'une."""
    pts = np.array([(-0.17, 0.12), (-0.21, -0.09), (-0.10, 0.02), (0.0, -0.15), (0.10, 0.02), (0.21, -0.09), (0.17, 0.12), (-0.17, 0.12)]) * k
    for tour, (dx, dz, e) in enumerate(((0.0, 0.0, 0.020), (0.014, 0.010, 0.010))):
        for a, b in zip(pts[:-1], pts[1:]):
            m, d = (a + b) / 2, b - a
            l = np.linalg.norm(d)
            s.boite((m[0] + dx * k, y + 0.0008 * tour, m[1] + dz * k + z0), (l + 0.012 * k, 0.0016, e * k), CRAIE, angle=-math.atan2(d[1], d[0]), biseau=0.0, sans="y")
    for x, z in ((-0.21, -0.115), (0.0, -0.18), (0.21, -0.115)):
        s.tour((x * k, y, z * k + z0), [(0.021 * k, 0.0), (0.021 * k, 0.002), (0.0, 0.002)], CRAIE, 9)


def _tampon(s, r=0.40, craie=True):
    """Le couvercle de fonte, son dessin en pavés, la couronne."""
    s.tour((0, 0, 0), [(r, 0.0), (r, 0.030), (r - 0.012, 0.036), (r - 0.05, 0.036), (r - 0.05, 0.028), (0.0, 0.028)], lambda y: FONTE_CLAIRE if y > 0.033 else FONTE, 30, METAL)
    pas = 0.082
    for i in range(-5, 6):
        for j in range(-5, 6):
            x, z = (i + 0.5 * (j % 2)) * pas, j * pas * 0.9
            if math.hypot(x, z) < r - 0.09 and not (craie and abs(x) < 0.25 and -0.21 < z < 0.16):
                s.boite((x, 0.032, z), (0.052, 0.009, 0.048), FONTE_CLAIRE, biseau=0.0, sans="y")
    for m in (-1, 1):
        s.boite((m * (r - 0.075), 0.030, 0), (0.030, 0.006, 0.085), NOIR, biseau=0.0, sans="y")
    if craie:
        s.tour((0, 0, -0.02), [(0.262, 0.028), (0.262, 0.0325), (0.250, 0.034), (0.0, 0.034)], fonce(FONTE, 0.12), 26)
        couronne_a_la_craie(s, 0.0355, 1.0, 0.0)


def _cadre_de_plaque(s, r=0.40):
    s.tour((0, 0, 0), [(r + 0.085, 0.0), (r + 0.080, 0.016), (r + 0.012, 0.022), (r + 0.010, 0.004)], FER, 30, METAL)


def plaque(s):
    _cadre_de_plaque(s)
    _tampon(s)


def plaque_ouverte(s):
    """Le trou, ses barreaux, deux crosses jaunes, et le couvercle poussé sur le côté."""
    _cadre_de_plaque(s)
    r = 0.408
    s.tour((0, 0, 0), [(r, 0.006), (0.0, 0.006)], 0x0C0A12, 30)
    # La paroi du puits, que l'on devine du côté opposé : des croissants de plus en plus sombres.
    for k, (e, c) in enumerate(((0.055, 0x6E5A50), (0.120, 0x4A3C40), (0.190, 0x2C2430))):
        a = np.linspace(math.pi * 1.03, math.pi * 1.97, 20)
        dehors = [(r * math.cos(t), r * math.sin(t)) for t in a]
        dedans = [(r * math.cos(t) * 0.985, r * math.sin(t) + e * math.sin(-t) * 1.0) for t in a[::-1]]
        s.poly(dehors + dedans, (0, 0.0105 - 0.001 * k, 0), (1, 0, 0), (0, 0, 1) if False else (0, 0, -1), c, carte=False)
    for k in range(4):
        z = 0.30 - 0.085 * k
        s.boite((0, 0.012, z), (0.34 - 0.03 * k, 0.004, 0.020 - 0.003 * k), mele(FER, 0x14121C, 0.22 * k), biseau=0.0, sans="y")
    for m in (-1, 1):
        s.tube(lisse([(m * 0.21, 0.0, 0.385), (m * 0.21, 0.62, 0.385), (m * 0.21, 0.80, 0.43), (m * 0.21, 0.80, 0.55), (m * 0.21, 0.66, 0.60), (m * 0.21, 0.0, 0.60)], 18), 0.019, 0xF2BE2E, 8, METAL)
    b = rot((0, 0, 1), -0.055)
    with s.ici((-0.86, 0.022, -0.10), base=b @ rot_y(0.5)):
        _tampon(s, 0.40)


def chantier(s):
    """Le camp de Régine : un parasol rayé, deux barrières, un tabouret, une bouteille isotherme, une lampe orange."""
    for z, x0, a in ((-1.22, 0.0, 0.0), (0.0, -1.55, math.pi / 2)):
        with s.ici((x0, 0, z), a):
            for m in (-1, 1):
                s.tube([(m * 0.62, 0.0, 0.22), (m * 0.62, 0.98, 0.0), (m * 0.62, 0.0, -0.22)], 0.017, FER, 7, METAL)
            for y in (0.84, 0.50):
                n = 7
                for k in range(n):
                    s.boite((-0.66 + 1.32 * k / (n - 1), y, 0.0), (1.32 / (n - 1) + 0.001, 0.17, 0.030), ROUGE if k % 2 == 0 else BLANC, biseau=0.0)
    with s.ici((-1.55, 1.0, 0.45)):
        s.tour((0, 0, 0), [(0.055, 0.0), (0.060, 0.03), (0.0, 0.03)], 0xF2BE2E, 10)
        s.tour((0, 0.03, 0), [(0.050, 0.0), (0.056, 0.05), (0.045, 0.11), (0.0, 0.125)], 0xFF9A2E, 12, LUMIERE)
    with s.ici((-1.02, 0, -0.70)):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.20, 0.0), (0.20, 0.05), (0.05, 0.09), (0.05, 0.16), (0.0, 0.16)], FONTE, 16, METAL)
        s.tube([(0, 0.1, 0), (0, 2.42, 0)], 0.018, BLANC, 8)
        n, R = 8, 1.12
        for k in range(n):
            a0, a1 = math.tau * k / n, math.tau * (k + 1) / n
            c = ROUGE if k % 2 else BLANC
            am = (a0 + a1) / 2
            haut = np.array([0, 2.44, 0])

            def pan(u, t, a0=a0, a1=a1):
                a = a0 + (a1 - a0) * u
                r = R * t * (math.cos((a1 - a0) / 2) / math.cos(a - (a0 + a1) / 2))
                return haut + [r * math.cos(a), -0.42 * t ** 1.7, r * math.sin(a)]
            s.nappe(pan, 3, 6, c, carte=False, envers=False)
            s.nappe(lambda u, t, f=pan: f(u, t) - np.array([0, 0.012, 0]), 3, 6, fonce(c, 0.18), carte=False, envers=True)
            # Le volant.
            e0, e1 = pan(0.0, 1.0), pan(1.0, 1.0)
            w = _unit(np.cross(e1 - e0, (0, 1, 0)))
            d = np.linalg.norm(e1 - e0)
            plume(s, [(0, 0), (0, -0.12), (d * 0.25, -0.16), (d * 0.5, -0.12), (d * 0.75, -0.16), (d, -0.12), (d, 0)], e0, _unit(e1 - e0), (0, 1, 0), 0.008, BLANC if k % 2 else ROUGE)
        s.boule((0, 2.47, 0), 0.035, OR_VIF, 9, 6)
    with s.ici((-1.12, 0, 0.62), 0.6):
        for k in range(3):
            a = math.tau * k / 3
            s.tube([(0.17 * math.cos(a), 0.0, 0.17 * math.sin(a)), (0.09 * math.cos(a), 0.44, 0.09 * math.sin(a))], 0.014, 0xA87848, 6, BOIS)
        s.tour((0, 0.44, 0), [(0.0, 0.0), (0.16, 0.0), (0.165, 0.02), (0.15, 0.04), (0.0, 0.04)], 0x3E7A8A, 16)
        s.tour((0.03, 0.48, 0.02), [(0.0, 0.0), (0.040, 0.0), (0.040, 0.17), (0.030, 0.19), (0.030, 0.21), (0.034, 0.21), (0.034, 0.25), (0.0, 0.25)], lambda y: ROUGE if y > 0.20 else 0x4E8A5A, 12)


def lanterne(s):
    """Pendue à la main par l'anse (l'origine) ; la flamme, fausse, est trente centimètres plus bas."""
    or_, sombre = LAITON, 0x8A5A22
    s.tube([(0.074 * math.cos(t), -0.125 + 0.125 * math.sin(t), 0.0) for t in np.linspace(-0.25, math.pi + 0.25, 15)], 0.0065, FONTE, 6, METAL)
    # Le chapeau : une petite couronne, naturellement.
    s.tour((0, -0.215, 0), [(0.078, 0.0), (0.080, 0.012), (0.050, 0.030), (0.034, 0.060), (0.036, 0.066), (0.020, 0.080), (0.0, 0.082)], or_, 14, OR)
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        s.boite((0.062 * math.cos(a), -0.193, 0.062 * math.sin(a)), (0.012, 0.040, 0.030), clair(or_, 0.15), angle=-a, biseau=0.0)
        s.boule((0.062 * math.cos(a), -0.168, 0.062 * math.sin(a)), 0.0085, OR_VIF, 7, 5)
    # Le verre : la lumière y est plus vive au milieu.
    s.tour((0, -0.375, 0), [(0.050, 0.0), (0.062, 0.035), (0.066, 0.075), (0.062, 0.115), (0.050, 0.160)], lambda y: 0xFFF6D8 if 0.05 < y < 0.11 else 0xFFD27A, 14, LUMIERE)
    s.boule((0, -0.300, 0), (0.030, 0.052, 0.030), 0xFFFFF4, 8, 6, LUMIERE)
    for k in range(4):
        a = math.tau * k / 4 + 0.785
        s.tube(lisse([(0.058 * math.cos(a), -0.385, 0.058 * math.sin(a)), (0.076 * math.cos(a), -0.300, 0.076 * math.sin(a)), (0.060 * math.cos(a), -0.210, 0.060 * math.sin(a))], 7), 0.0045, sombre, 5, METAL)
    s.tube([(0.0755 * math.cos(t), -0.300, 0.0755 * math.sin(t)) for t in np.linspace(0, math.tau, 21)[:-1]], 0.0038, sombre, 5, METAL, True)
    s.tour((0, -0.455, 0), [(0.0, 0.0), (0.078, 0.0), (0.084, 0.010), (0.084, 0.048), (0.070, 0.070), (0.052, 0.080)], or_, 16, OR)
    s.tour((0, -0.440, 0), [(0.0855, 0.0), (0.0855, 0.010)], ROUGE, 16)
    s.tube([(0.080, -0.410, 0.0), (0.108, -0.410, 0.0)], 0.0045, sombre, 5, METAL)
    s.boule((0.112, -0.410, 0.0), 0.011, OR_VIF, 7, 5)


def vanne_roue(s):
    """Le volant : son moyeu est à l'origine, il tourne autour de z et regarde vers +z."""
    R = 0.31
    s.tube([(R * math.cos(a), R * math.sin(a), 0.0) for a in np.linspace(0, math.tau, 33)[:-1]], 0.024, ROUGE, 9, METAL, True)
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        s.tube(lisse([(0.05 * math.cos(a), 0.05 * math.sin(a), 0.03), (0.18 * math.cos(a + 0.10), 0.18 * math.sin(a + 0.10), 0.018), (R * math.cos(a), R * math.sin(a), 0.0)], 6), [0.019, 0.018, 0.016, 0.015, 0.014, 0.014], fonce(ROUGE, 0.10), 7, METAL)
        s.boule((R * math.cos(a + 0.62), R * math.sin(a + 0.62), 0.010), (0.033, 0.033, 0.030), clair(ROUGE, 0.12), 8, 5)
    b = np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float)
    s.tour((0, 0, -0.10), [(0.030, 0.0), (0.030, 0.09), (0.066, 0.09), (0.070, 0.105), (0.062, 0.145), (0.030, 0.152), (0.030, 0.17), (0.0, 0.172)], FONTE_CLAIRE, 14, METAL, base=b)
    s.boite((0, 0.085, 0.052), (0.018, 0.05, 0.012), OR_VIF, biseau=0.0)


# --- La baignoire et ses canards ------------------------------------------------------------------------------------------------------

def _canard(s, k=1.0, corps=0xF8D232, bec=ORANGE):
    """Il avance vers -z ; sa ligne de flottaison est à y = 0,05 k."""
    with s.ici((0, 0, 0), base=np.eye(3) * k):
        loft(s, [(0, 0.055, 0.150), (0, 0.070, 0.115), (0, 0.062, 0.04), (0, 0.060, -0.05), (0, 0.075, -0.115), (0, 0.085, -0.135)], [0.0, 0.045, 0.098, 0.100, 0.060, 0.0], [0.0, 0.035, 0.062, 0.066, 0.052, 0.0], corps, 16, 14)
        loft(s, [(0, 0.105, 0.165), (0, 0.090, 0.130), (0, 0.075, 0.09)], [0.012, 0.040, 0.050], [0.006, 0.020, 0.030], corps, 10, 7)
        s.boule((0, 0.175, -0.072), (0.066, 0.064, 0.066), corps, 14, 9)
        loft(s, [(0, 0.120, -0.060), (0, 0.090, -0.055)], [0.045, 0.070], [0.045, 0.060], corps, 12, 4)
        for m in (-1, 1):
            loft(s, [(m * 0.088, 0.085, -0.045), (m * 0.108, 0.082, 0.010), (m * 0.098, 0.090, 0.060), (m * 0.090, 0.100, 0.088)], [0.004, 0.012, 0.010, 0.0], [0.010, 0.038, 0.026, 0.0], fonce(corps, 0.07), 10, 9, cote=(1, 0, 0))
            s.boule((m * 0.036, 0.190, -0.122), (0.0145, 0.0175, 0.012), NOIR, 9, 6)
            s.boule((m * 0.036 + 0.004, 0.197, -0.131), 0.0052, 0xFFFFFF, 6, 4)
        loft(s, [(0, 0.166, -0.126), (0, 0.166, -0.150), (0, 0.170, -0.176)], [0.030, 0.034, 0.012], [0.013, 0.010, 0.004], bec, 12, 7)
        loft(s, [(0, 0.156, -0.122), (0, 0.154, -0.146), (0, 0.158, -0.162)], [0.024, 0.024, 0.008], [0.008, 0.006, 0.003], fonce(bec, 0.16), 10, 6)


def canard(s):
    _canard(s, 1.35)


def canard_roi(s):
    """Un sur dix est doré, avec une couronne : il compte pour cinq."""
    _canard(s, 1.45, 0xF4B428, 0xE05A2A)
    r, y = 0.062, 0.236 * 1.45 - 0.012
    c = np.array([0.0, y, -0.104])
    s.tour(c, [(r - 0.006, 0.0), (r + 0.004, 0.0), (r + 0.006, 0.010), (r + 0.002, 0.030), (r - 0.006, 0.030)], 0xFFDE6A, 18, OR)
    for k in range(5):
        a = math.tau * k / 5 + math.pi / 2
        d, t = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        plume(s, [(-0.030, 0), (0.030, 0), (0, 0.056)], c + d * r + [0, 0.026, 0], t, _unit(np.array([d[0] * 0.2, 1, d[2] * 0.2])), 0.007, 0xFFDE6A, OR)
        s.boule(c + d * (r + 0.011) + [0, 0.084, 0], 0.0115, ROUGE, 7, 5)
    s.boule(c + [0, 0.018, 0], (r * 0.88, 0.034, r * 0.88), 0xC8302E, 12, 6)


def nacelle(s):
    """« Modèle 1909 » : la descente officielle des grands collecteurs. Le roi s'assied en (0, 0.20, 0.30), et va vers -z."""
    def coque(k, y0):
        def f(a, b):
            t = a * math.tau
            e = 2.0 / 2.7
            g = lambda x: math.copysign(abs(x) ** e, x)
            h = b ** 0.62
            lx, lz = (0.20 + 0.19 * h) * k, (0.50 + 0.36 * h) * k
            if math.cos(t) < 0:
                lz *= 1.0 + 0.10 * h
            return np.array([lx * g(math.sin(t)), y0 + (0.52 - (y0 - 0.10)) * b ** 1.6, lz * g(-math.cos(t)) * -1.0])
        return f
    dehors = coque(1.0, 0.10)
    vert, creme = 0x2E7C80, 0xFBF7EC
    s.nappe(dehors, 40, 9, lambda a, b: creme if b < 0.10 else (0xF0C24A if 0.70 < b < 0.86 else vert), carte=False, envers=True)
    s.lots[-1]["n"], s.lots[-1]["t"] = _vers_dehors(s.lots[-1], (0, 0.4, 0))
    s.nappe(coque(0.93, 0.135), 40, 8, creme, carte=False)
    s.lots[-1]["n"], s.lots[-1]["t"] = _vers_dehors(s.lots[-1], (0, 0.4, 0), -1.0)
    s.poly([(0.20 * math.copysign(abs(math.sin(t)) ** 0.74, math.sin(t)), 0.50 * math.copysign(abs(math.cos(t)) ** 0.74, math.cos(t))) for t in np.linspace(0, math.tau, 30)[:-1]], (0, 0.136, 0), (1, 0, 0), (0, 0, -1), creme, carte=False)
    s.poly([(0.20 * math.copysign(abs(math.sin(t)) ** 0.74, math.sin(t)), 0.50 * math.copysign(abs(math.cos(t)) ** 0.74, math.cos(t))) for t in np.linspace(0, math.tau, 30)[:-1]], (0, 0.101, 0), (1, 0, 0), (0, 0, 1), creme, carte=False)
    bord = [dehors(a, 1.0) for a in np.linspace(0, 1, 41)[:-1]]
    s.tube(bord, 0.034, creme, 9, UNI, True)
    # Des pieds de lion, repliés : ils servent aussi de patins.
    for mx in (-1, 1):
        for mz in (-1, 1):
            loft(s, [(mx * 0.235, 0.24, mz * 0.50), (mx * 0.275, 0.14, mz * 0.53), (mx * 0.265, 0.07, mz * 0.56), (mx * 0.27, 0.03, mz * 0.60), (mx * 0.27, 0.02, mz * 0.64)], [0.020, 0.040, 0.030, 0.042, 0.010], [0.020, 0.036, 0.030, 0.030, 0.008], OR_VIF, 10, 11, style=OR)
            for j in (-1, 0, 1):
                s.boule((mx * 0.27 + 0.024 * j, 0.026, mz * 0.632), (0.013, 0.017, 0.017), LAITON, 7, 5, OR)
    # La figure de proue : un canard doré, bien sûr.
    with s.ici((0, 0.50, -1.00)):
        s.tube(lisse([(0, -0.16, 0.10), (0, -0.05, 0.02), (0, 0.03, 0.0)], 6), 0.026, OR_VIF, 9, OR)
        with s.ici((0, 0.0, 0.0)):
            _canard(s, 1.15, OR_VIF, 0xE0862A)
    # Le mât de douche : sa pomme, sa lanterne, et le fanion.
    s.tube(lisse([(0.30, 0.44, 0.76), (0.30, 1.10, 0.82), (0.29, 1.72, 0.74), (0.22, 1.86, 0.52), (0.15, 1.82, 0.40)], 18), 0.016, OR_VIF, 8, OR)
    s.tour((0.15, 1.74, 0.38), [(0.0, 0.0), (0.095, 0.0), (0.098, 0.016), (0.040, 0.055), (0.020, 0.075)], OR_VIF, 16, OR)
    for k in range(7):
        a = math.tau * k / 6
        r = 0.055 if k < 6 else 0.0
        s.tour((0.15 + r * math.cos(a), 1.7385, 0.38 + r * math.sin(a)), [(0.0, 0.0), (0.008, 0.0), (0.008, 0.002)], NOIR, 6)
    plume(s, [(0, 0), (0, 0.26), (0.46, 0.17), (0.30, 0.13), (0.46, 0.07)], (0.30, 1.30, 0.83), (0.18, 0, 1), (0, 1, 0), 0.010, 0x2E4E9A)
    for z, y in ((0.10, 1.46), (0.19, 1.42), (0.12, 1.385)):
        s.boule((0.30 + z * 0.18, y, 0.83 + z), (0.012, 0.022, 0.016), OR_VIF, 7, 5)
    # Les robinets, et le gouvernail : une ventouse.
    for m, c in ((-1, 0x3A6AB0), (1, ROUGE)):
        s.tube([(m * 0.09, 0.56, 0.90), (m * 0.09, 0.66, 0.90)], 0.015, FER, 8, METAL)
        for a in (0.4, 0.4 + math.pi / 2):
            s.tube([(m * 0.09 - 0.040 * math.cos(a), 0.67, 0.90 - 0.040 * math.sin(a)), (m * 0.09 + 0.040 * math.cos(a), 0.67, 0.90 + 0.040 * math.sin(a))], 0.009, FER, 6, METAL)
        s.boule((m * 0.09, 0.682, 0.90), (0.014, 0.008, 0.014), c, 8, 4)
    s.tube(lisse([(0, 0.55, 0.90), (0, 0.66, 0.89), (0, 0.68, 0.80), (0, 0.63, 0.76)], 9), 0.018, FER, 8, METAL)
    s.tube([(-0.26, 0.92, 0.60), (-0.34, 0.10, 1.10)], 0.016, 0xB07A44, 7, BOIS)
    s.tour((-0.348, 0.03, 1.145), [(0.090, 0.0), (0.092, 0.012), (0.070, 0.060), (0.030, 0.085), (0.022, 0.120), (0.0, 0.122)], 0xB8382E, 14, base=rot((1, 0, 0), -0.55) @ rot((0, 0, 1), -0.08))


def _vers_dehors(l, centre, sens=1.0):
    """Tourne un lot vers l'extérieur (ou l'intérieur, sens = -1) de `centre`, triangles compris."""
    n, t, p = l["n"].copy(), l["t"].copy(), l["p"]
    r = p - np.asarray(centre, float)
    r[:, 1] *= 0.3
    if (n * r).sum() * sens < 0:
        n = -n
    nn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    dos = (nn * n[t].mean(1)).sum(1) < 0
    t[dos] = t[dos][:, ::-1]
    return n, t


# --- La cour de Grignote Ier ----------------------------------------------------------------------------------------------------------

PELAGES = [(0x8A7C8C, 0xD8CCD0), (0x9A7458, 0xE8D2B4), (0x6E6A7E, 0xC8C4D0), (0xB49A7A, 0xF0E2C8), (0x5C4E58, 0xB8A8AC), (0xA88C74, 0xF0DEC8), (0xC07A4E, 0xF6E2C6)]


def _oreilles(s, poil, x=0.040, y=0.052, z=-0.020, r=0.040, dedans=0xE8A8A4):
    for m in (-1, 1):
        b = rot((0, 0, 1), -m * 0.50) @ rot((1, 0, 0), -0.10) @ rot((0, 1, 0), m * 0.25)
        s.boule((m * x, y, z), (r, r * 1.08, r * 0.26), poil, 14, 7, base=b)
        s.boule(np.array([m * x, y, z]) + b @ np.array([0, -0.002, r * 0.13]), (r * 0.74, r * 0.80, r * 0.20), dedans, 12, 6, base=b)


def _tete_de_rat(s, poil, ventre, k=1.0, joue=1.0, moustaches=True, oeil=0.0125):
    """Origine au cou ; le museau regarde vers +z."""
    with s.ici((0, 0, 0), base=np.eye(3) * k):
        loft(s, [(0, 0.030, -0.058), (0, 0.036, -0.042), (0, 0.040, 0.0), (0, 0.030, 0.045), (0, 0.020, 0.082), (0, 0.016, 0.108), (0, 0.016, 0.116)], [0.0, 0.040, 0.058 * joue, 0.050 * joue, 0.026, 0.014, 0.0], [0.0, 0.038, 0.052, 0.040, 0.021, 0.013, 0.0],
             lambda t, l: ventre if abs(t - 0.5) < 0.17 or (l > 0.62 and abs(t - 0.5) < 0.30) else poil, 16, 17)
        s.boule((0, 0.024, 0.116), (0.013, 0.010, 0.010), 0xD86A78, 9, 6)
        for m in (-1, 1):
            s.boule((m * 0.032, 0.054, 0.052), (oeil, oeil * 1.25, oeil * 0.8), NOIR, 10, 7, base=rot((0, 1, 0), m * 0.55))
            s.boule((m * 0.0335, 0.0605, 0.0615), oeil * 0.36, 0xFFFFFF, 6, 4)
            if moustaches:
                for j, (dy, dz) in enumerate(((0.014, 0.010), (0.0, 0.016), (-0.013, 0.008))):
                    s.tube([(m * 0.014, 0.012 + dy * 0.3, 0.096), (m * 0.052, 0.012 + dy, 0.096 + dz * 0.6), (m * 0.086, 0.004 + dy * 2.0, 0.088 + dz * 0.4)], [0.0016, 0.0014, 0.0008], 0xF4EEE4, 3, bouts=False)
            s.boite((m * 0.0052, -0.0035, 0.100), (0.0088, 0.017, 0.005), 0xFFFBEA, biseau=0.0)
        _oreilles(s, poil)


def _pied(s, m, x=0.040, z=0.030, k=1.0):
    s.boule((m * x, 0.011 * k, z), (0.021 * k, 0.012 * k, 0.040 * k), ROSE, 9, 5, base=rot_y(m * 0.22))
    for j in (-1, 0, 1):
        s.boule((m * x + 0.012 * k * j + m * 0.008, 0.009 * k, z + 0.036 * k), (0.0075 * k, 0.008 * k, 0.013 * k), ROSE, 6, 4)


def _torse_de_rat(s, poil, ventre):
    loft(s, [(0, 0.022, 0.0), (0, 0.040, 0.002), (0, 0.085, 0.006), (0, 0.140, 0.002), (0, 0.195, -0.004), (0, 0.228, -0.002), (0, 0.240, 0.0)], [0.0, 0.058, 0.076, 0.066, 0.046, 0.034, 0.0], [0.0, 0.056, 0.074, 0.062, 0.042, 0.034, 0.0],
         lambda t, l: ventre if (t < 0.17 or t > 0.83) else poil, 16, 16)
    for m in (-1, 1):
        s.boule((m * 0.050, 0.052, 0.012), (0.036, 0.046, 0.048), poil, 10, 7)
        _pied(s, m)


def _collerette(s, y, r0, r1, coul, plis=14, haut=0.018):
    """Une fraise en caissette à muffin : elle ondule."""
    for e in (1, -1):
        s.nappe(lambda a, b, e=e: np.array([(r0 + (r1 - r0) * b) * math.sin(a * math.tau), y + haut * b * math.cos(a * math.tau * plis) + 0.004 * e * 0.3, (r0 + (r1 - r0) * b) * math.cos(a * math.tau)]), plis * 4, 2, coul if e > 0 else fonce(coul, 0.12), carte=False, envers=e < 0)


def _jupe(s, profil, coul, plis=0, ampl=0.0, segs=28, bandes=None):
    pr = lisse(profil, 9)

    def f(a, b):
        j = b * (len(pr) - 1)
        k = min(int(j), len(pr) - 2)
        r, y = pr[k] + (pr[k + 1] - pr[k]) * (j - k)
        r *= 1.0 + ampl * (1 - b) * math.cos(a * math.tau * plis)
        return np.array([r * math.sin(a * math.tau), y, r * math.cos(a * math.tau)])
    s.nappe(f, segs, 8, coul if bandes is None else (lambda a, b: bandes[int(b * 7.99) % len(bandes)]), carte=False, envers=False)
    s.lots[-1]["n"], s.lots[-1]["t"] = _vers_dehors(s.lots[-1], (0, pr[:, 1].mean(), 0))


def rat_corps(k):
    poil, ventre = PELAGES[k - 1]

    def f(s):
        _torse_de_rat(s, poil, ventre)
        if k == 1:                              # le garde : un tablier de croisé, taillé dans une chaussette rouge
            _jupe(s, [(0.090, 0.060), (0.086, 0.100), (0.072, 0.160), (0.052, 0.206)], 0xB8323A, 0, 0.0, 22)
            s.boite((0, 0.125, 0.083), (0.012, 0.070, 0.004), OR_VIF, biseau=0.0, base=rot((1, 0, 0), -0.22))
            s.boite((0, 0.135, 0.083), (0.046, 0.012, 0.004), OR_VIF, biseau=0.0, base=rot((1, 0, 0), -0.22))
            s.tube([(0.084 * math.sin(a), 0.098, 0.084 * math.cos(a)) for a in np.linspace(0, math.tau, 21)[:-1]], 0.007, 0x5A3A24, 5, UNI, True)
        elif k == 2:                            # la dame : une robe en mouchoir, une fraise en caissette à gâteau
            _jupe(s, [(0.128, 0.006), (0.108, 0.060), (0.078, 0.125), (0.048, 0.205)], 0x4E7AB8, 9, 0.06, 45, [0xF4F0E6, 0x4E7AB8, 0x4E7AB8, 0x4E7AB8, 0xE8C860, 0x4E7AB8, 0x4E7AB8])
            _collerette(s, 0.222, 0.030, 0.076, 0xFBF6EA)
        elif k == 3:                            # le chambellan : une cape noire, une fraise, une médaille en capsule
            def cape(a, b):
                t = math.pi * (0.62 + 0.76 * a) + math.pi / 2 + math.pi * 0.0
                r = 0.044 + 0.070 * (1 - b) ** 0.8
                return np.array([r * math.sin(t + math.pi / 2), 0.012 + 0.200 * b, r * math.cos(t + math.pi / 2)])
            for e in (0.0, 0.003):
                s.nappe(lambda a, b, e=e: cape(a, b) * [1 + e * 10, 1, 1 + e * 10], 20, 6, 0x2E2438 if e else 0x8A2E4A, carte=False, envers=not e)
                s.lots[-1]["n"], s.lots[-1]["t"] = _vers_dehors(s.lots[-1], (0, 0.1, 0), 1.0 if e else -1.0)
            _collerette(s, 0.222, 0.030, 0.070, 0xFBF6EA)
            s.tour((0, 0.150, 0.066), [(0.0, 0.0), (0.017, 0.0), (0.017, 0.006), (0.0, 0.006)][::1], OR_VIF, 12, OR, base=np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float))
        elif k == 4:                            # le musicien : un gilet, un nœud papillon
            _jupe(s, [(0.080, 0.075), (0.080, 0.110), (0.068, 0.160), (0.048, 0.212)], 0x3E7A5A, 0, 0.0, 22)
            for m in (-1, 1):
                s.boule((m * 0.017, 0.212, 0.050), (0.018, 0.012, 0.007), 0xD8443A, 8, 5, base=rot((0, 0, 1), m * 0.3))
            s.boule((0, 0.212, 0.053), 0.007, 0xB0302E, 7, 5)
            for y in (0.110, 0.140, 0.170):
                s.boule((0, y, 0.081 - (y - 0.11) * 0.28), 0.006, OR_VIF, 6, 4)
        elif k == 6:                            # le pilote : une marinière, un foulard
            _jupe(s, [(0.084, 0.062), (0.084, 0.100), (0.070, 0.155), (0.050, 0.208)], 0xF4F0E6, 0, 0.0, 24, [0x2E4A7A, 0xF4F0E6] * 4)
            s.tour((0, 0.206, 0.0), [(0.050, 0.0), (0.054, 0.012), (0.040, 0.024)], 0xD8443A, 16)
            plume(s, [(-0.020, 0), (0.020, 0), (0.0, -0.036)], (0, 0.212, 0.056), (1, 0, 0), (0, 0.95, 0.3), 0.005, 0xD8443A)
        elif k == 7:                            # Bielle : une salopette, une clé dans la poche, une écharpe de pilote
            _jupe(s, [(0.084, 0.040), (0.088, 0.085), (0.074, 0.150)], 0x3E6AA0, 0, 0.0, 24)
            _jupe(s, [(0.0755, 0.146), (0.0745, 0.156)], 0x274A78, 0, 0.0, 24)
            for m in (-1, 1):                   # les bretelles, et leurs boutons
                s.tube([(m * 0.030, 0.146, 0.070), (m * 0.034, 0.185, 0.052), (m * 0.034, 0.214, 0.014), (m * 0.028, 0.190, -0.050), (m * 0.016, 0.148, -0.070)], 0.0052, 0x274A78, 5, bouts=False)
                s.boule((m * 0.030, 0.150, 0.0745), (0.0065, 0.0065, 0.003), OR_VIF, 7, 4)
            s.boite((0, 0.108, 0.0850), (0.050, 0.034, 0.004), 0x5E8CC4, biseau=0.0, base=rot((1, 0, 0), -0.10))
            s.tube([(0.010, 0.106, 0.0890), (0.014, 0.142, 0.0850)], 0.0036, 0xC8CED8, 5, METAL)
            s.tour((0.0145, 0.1475, 0.0845), [(0.0045, -0.003), (0.0085, -0.003), (0.0085, 0.003), (0.0045, 0.003)], 0xC8CED8, 9, METAL, base=rot((1, 0, 0), math.pi / 2))
            s.tour((0, 0.204, 0.0), [(0.046, 0.0), (0.054, 0.010), (0.050, 0.022), (0.040, 0.026)], 0xD23A34, 18)
            for bout, (dx, dy) in enumerate(((-0.020, 0.020), (0.022, 0.0))):      # l'écharpe reste dans le vent, même à l'arrêt
                long = 0.23 - 0.05 * bout

                def pan(a, b, dx=dx, dy=dy, long=long):
                    z = -0.044 - long * b
                    return np.array([dx * (1 + 1.3 * b) + (a - 0.5) * (0.034 + 0.012 * b), 0.216 + dy + 0.050 * b + 0.018 * math.sin(b * 7.5 + dx * 90), z])
                for e in (1, -1):
                    s.nappe(lambda a, b, e=e, pan=pan: pan(a, b) + [0, 0.0014 * e, 0], 3, 12, lambda a, b: 0xF6F0E0 if 0.80 < b < 0.90 else (0xD23A34 if b < 0.97 else 0xA82A2A), carte=False, envers=e < 0)
                    s.lots[-1]["n"], s.lots[-1]["t"] = _vers_dehors(s.lots[-1], (0, 0.24 - 0.10 * e, -0.15))
        else:                                   # le bourgeois : une écharpe de supporter
            for j in range(12):
                a0, a1 = math.tau * j / 12, math.tau * (j + 1) / 12
                s.tube([(0.046 * math.sin(a), 0.214 + 0.006 * math.sin(a * 2), 0.044 * math.cos(a)) for a in (a0, (a0 + a1) / 2, a1)], 0.0155, (0x2E3A6A, 0xF4F0E6)[j % 2], 7)
            for j in range(5):
                s.boite((0.026, 0.196 - 0.021 * j, 0.060 + 0.0035 * j), (0.030, 0.0215, 0.009), (0x2E3A6A, 0xF4F0E6)[j % 2], biseau=0.0, base=rot((1, 0, 0), 0.16))
    return f


def rat_tete(k):
    poil, ventre = PELAGES[k - 1]

    def f(s):
        _tete_de_rat(s, poil, ventre)
        if k == 1:                              # un dé à coudre
            s.tour((0, 0.078, -0.008), [(0.047, 0.0), (0.049, 0.006), (0.046, 0.010), (0.041, 0.046), (0.030, 0.060), (0.0, 0.064)], lambda y: 0xE4E8EE if int(y * 220) % 2 else 0xB4BCC8, 16, METAL, base=rot((1, 0, 0), -0.10))
        elif k == 2:                            # un hennin en cornet de glace, et son voile
            b = rot((1, 0, 0), -0.52)
            s.tour((0, 0.074, -0.020), [(0.038, 0.0), (0.038, 0.012), (0.024, 0.070), (0.004, 0.136), (0.0, 0.138)], lambda y: 0xE0A85A if int(y * 90) % 2 else 0xC88A40, 14, base=b)
            s.tour((0, 0.074, -0.020), [(0.041, -0.002), (0.043, 0.006), (0.041, 0.014)], 0xE05A7A, 14, base=b)
            q = np.array([0, 0.074, -0.020]) + b @ np.array([0, 0.134, 0])
            plume(s, [(0, 0), (0.020, -0.05), (0.034, -0.12), (0.0, -0.105), (-0.034, -0.12), (-0.020, -0.05)], q + [0, 0, -0.004], (1, 0, 0), (0, 1, 0.12), 0.003, 0xF8E4EE)
        elif k == 3:                            # un bouchon, et un monocle
            s.tour((0, 0.082, -0.008), [(0.030, 0.0), (0.034, 0.004), (0.031, 0.052), (0.027, 0.056), (0.0, 0.056)], 0xC89A66, 13)
            s.tour((0, 0.082, -0.008), [(0.0345, 0.006), (0.0345, 0.016)], 0x8E2A3E, 13)
            s.tube([(0.034 + 0.018 * math.cos(a), 0.056 + 0.018 * math.sin(a), 0.066 - 0.006 * math.cos(a)) for a in np.linspace(0, math.tau, 15)[:-1]], 0.0028, OR_VIF, 5, OR, True)
            s.tube(lisse([(0.050, 0.046, 0.062), (0.060, 0.016, 0.040), (0.048, -0.010, 0.030)], 7), 0.0014, OR_VIF, 3, OR)
        elif k == 4:                            # un béret en feutrine
            s.boule((0.010, 0.092, -0.010), (0.056, 0.018, 0.054), 0x2E3A5A, 14, 7, base=rot((0, 0, 1), -0.20))
            s.tube([(0.012, 0.106, -0.010), (0.014, 0.120, -0.010)], 0.003, 0x2E3A5A, 5)
        elif k == 6:                            # un bateau de papier, plié dans le journal d'hier
            for m in (-1, 1):
                s.poly([(-0.078, 0.0), (0.078, 0.0), (0.048, 0.034), (0.018, 0.034), (0.0, 0.074), (-0.018, 0.034), (-0.048, 0.034)], (0, 0.076, -0.008 + m * 0.030), (m, 0, 0), (0, 0.93, -m * 0.36), 0xF6F0E0, UNI, carte=False)
                for j in range(4):
                    s.boite((0.0, 0.082 + 0.0065 * j, -0.008 + m * (0.0320 - 0.0024 * j)), (0.094 - 0.012 * j, 0.0016, 0.0012), 0x8A8490, biseau=0.0, base=rot((1, 0, 0), -m * 0.37))
                s.poly([(-0.078, 0.0), (-0.048, 0.034), (0.048, 0.034), (0.078, 0.0)], (0, 0.076, -0.008 + m * 0.0285), (m, 0, 0), (0, 0.93, -m * 0.36), 0xD8D0BE, UNI, carte=False)
            for m in (-1, 1):
                s.poly([(0, 0), (0.0285, 0), (0, 0.034), (-0.0285, 0)], (m * 0.078, 0.076, -0.008), (0, 0, -m), (-m * 0.6, 0.8, 0), 0xE4DCCA, UNI, carte=False)
        elif k == 7:                            # un casque de cuir taillé dans un gant, et des lunettes en culs de bouteille
            s.boule((0, 0.052, -0.012), (0.0585, 0.0435, 0.0545), 0x7A4A2E, 16, 9)
            s.tube([(0, 0.0965 - 0.0016 * abs(j) ** 1.5, -0.012 + 0.0125 * j) for j in range(-3, 4)], 0.0026, 0x5A3420, 4)
            for m in (-1, 1):                   # les pattes, qui n'attachent rien
                s.poly([(-0.013, 0.0), (0.013, 0.0), (0.008, -0.036), (-0.005, -0.040)], (m * 0.0575, 0.040, -0.002), (0, 0, m), (m * 0.10, 1, 0), 0x7A4A2E, carte=False)
                s.poly([(-0.013, 0.0), (0.013, 0.0), (0.005, -0.040), (-0.008, -0.036)], (m * 0.0595, 0.040, -0.002), (0, 0, -m), (m * 0.10, 1, 0), 0x8A5A38, carte=False)
                b = rot((0, 1, 0), m * 0.34) @ rot((1, 0, 0), math.pi / 2 - 0.62)
                s.tour((m * 0.0205, 0.0830, 0.0330), [(0.0185, 0.0), (0.0195, 0.006), (0.0165, 0.012)], 0xC89A4A, 16, METAL, base=b)
                s.tour((m * 0.0205, 0.0830, 0.0330), [(0.0165, 0.0085), (0.0, 0.0115)], 0x8AD0C8, 14, METAL, base=b)
                s.boule(np.array([m * 0.0205, 0.0830, 0.0330]) + b @ np.array([-0.005, 0.0115, -0.004]), (0.0045, 0.0015, 0.003), 0xF4FFFB, 6, 4, base=b)
            s.tube([(0.056 * math.sin(a), 0.074 - 0.006 * math.cos(a), -0.012 + 0.052 * math.cos(a)) for a in np.linspace(0.62, math.tau - 0.62, 19)], 0.0046, 0x3A2A24, 5, bouts=False)
        else:                                   # une capsule de limonade
            n = 21
            s.nappe(lambda a, b: np.array([(0.040 - 0.010 * b + 0.0020 * (1 - b) * math.cos(a * math.tau * n)) * math.sin(a * math.tau), 0.080 + 0.022 * b, (0.040 - 0.010 * b + 0.0020 * (1 - b) * math.cos(a * math.tau * n)) * math.cos(a * math.tau) - 0.008]), n * 2, 3, 0xD8443A, carte=False)
            s.lots[-1]["n"], s.lots[-1]["t"] = _vers_dehors(s.lots[-1], (0, 0.09, -0.008))
            s.tour((0, 0.080, -0.008), [(0.030, 0.022), (0.0, 0.0235)], 0xE86A5A, 20)
            s.tour((0, 0.1032, -0.008), [(0.015, 0.0), (0.0, 0.0006)], CREME, 12)
    return f


def rat_bras(m, k):
    """Origine à l'épaule ; le bras pend un peu devant. `k` : le numéro du rat (son garde tient une fourchette)."""
    poil = PELAGES[k - 1][0]

    def f(s):
        manche = {1: poil, 2: 0x4E7AB8, 3: 0x2E2438, 4: 0xF4F0E6, 5: poil, 6: 0x2E4A7A, 7: 0xF6EEDC}[k]
        loft(s, [(0, 0.008, 0), (0, -0.004, 0.004), (m * 0.012, -0.040, 0.020), (m * 0.006, -0.070, 0.052), (m * 0.004, -0.074, 0.066)], [0.0, 0.017, 0.0145, 0.011, 0.0], [0.0, 0.017, 0.0145, 0.011, 0.0], manche, 9, 10)
        s.boule((m * 0.004, -0.074, 0.072), (0.0125, 0.0105, 0.0135), ROSE, 8, 5)
        for j in (-1, 0, 1):
            s.boule((m * 0.004 + 0.007 * j, -0.074, 0.086), (0.0038, 0.0038, 0.009), ROSE, 5, 4)
        if k == 1 and m < 0:                    # la hallebarde : une fourchette
            x, z, c = -0.004, 0.076, 0xD8DEE8
            s.tube([(x, -0.150, z), (x, 0.170, z)], [0.0075, 0.0050], c, 6, METAL)
            s.boite((x, 0.186, z), (0.046, 0.036, 0.006), c, style=METAL, biseau=0.0)
            for j in range(4):
                s.tube([(x - 0.0195 + 0.013 * j, 0.200, z), (x - 0.0195 + 0.013 * j, 0.262, z)], [0.0042, 0.0022], c, 5, METAL)
        if k == 4:                              # deux allumettes en guise de baguettes
            s.tube([(m * 0.004, -0.074, 0.070), (m * -0.020, -0.050, 0.170)], 0.0036, 0xE8C890, 5, BOIS)
            s.boule((m * -0.0205, -0.0495, 0.172), 0.0070, ROUGE, 7, 5)
        if k == 3 and m > 0:                    # un rouleau de papier, dont on ne voit pas la fin
            b = rot((0, 0, 1), math.pi / 2)
            s.tour((0.030, -0.070, 0.082), [(0.0, 0.0), (0.011, 0.0), (0.011, 0.052), (0.0, 0.052)], CREME, 9, base=b)
            plume(s, [(0, 0), (0.050, 0), (0.050, -0.110), (0.038, -0.122), (0.0, -0.112)], (-0.021, -0.070, 0.092), (1, 0, 0), (0, 1, 0), 0.0014, CREME)
            for j in range(6):
                s.boite((0.004, -0.086 - 0.014 * j, 0.0935), (0.034 - 0.006 * (j % 3), 0.0022, 0.0012), 0x6A5A6A, biseau=0.0)
    return f


def rat_queue(s):
    """Origine à la croupe ; elle part vers -z et remonte."""
    pts = lisse([(0, 0.0, 0.010), (0, -0.012, -0.050), (0.018, -0.022, -0.105), (0.055, -0.020, -0.150), (0.090, 0.004, -0.170), (0.100, 0.040, -0.160)], 20)
    s.tube(pts, list(np.linspace(0.0125, 0.0030, 20)), 0xDC9A9A, 7)


def rat_galop(k):
    """Le rat pressé, en deux poses : allongé, puis ramassé. Il file vers -z."""
    long = k == 1
    poil, ventre = 0x7C6E7E, 0xC8BCC4

    def f(s):
        y = 0.075 if long else 0.088
        e = 1.0 if long else 0.78
        loft(s, [(0, y - 0.012, 0.135 * e), (0, y, 0.115 * e), (0, y + 0.014, 0.050 * e), (0, y + (0.004 if long else 0.022), -0.020), (0, y + 0.004, -0.080 * e), (0, y + 0.008, -0.105 * e)], [0.0, 0.034, 0.054, 0.046, 0.034, 0.026], [0.0, 0.032, 0.050, 0.044, 0.034, 0.026],
             lambda t, l: ventre if abs(t - 0.5) < 0.17 else poil, 14, 15)
        with s.ici((0, y - 0.022, -0.118 * e), math.pi):
            _tete_de_rat(s, poil, ventre, 0.82, moustaches=False)
        pas = ((-0.150, 0.170), (-0.062, 0.078))[0 if long else 1]
        for m in (-1, 1):
            d = 0.012 * m
            loft(s, [(m * 0.028, y - 0.010, -0.070 * e), (m * 0.032, y * 0.5, (-0.070 * e + pas[0]) / 2), (m * 0.032, 0.014, pas[0] + d), (m * 0.032, 0.010, pas[0] - 0.022 + d)], [0.014, 0.012, 0.009, 0.004], [0.014, 0.012, 0.008, 0.004], lambda t, l: ROSE if l > 0.62 else poil, 8, 9)
            loft(s, [(m * 0.036, y, 0.066 * e), (m * 0.044, y * 0.6, (0.066 * e + pas[1]) / 2 + 0.012), (m * 0.042, 0.016, pas[1] + d), (m * 0.042, 0.010, pas[1] - 0.034 + d)], [0.026, 0.022, 0.011, 0.005], [0.030, 0.022, 0.009, 0.005], lambda t, l: ROSE if l > 0.66 else poil, 9, 10)
        a = 0.0 if long else 0.055
        s.tube(lisse([(0, y - 0.004, 0.125 * e), (0.006, y + 0.010 + a * 0.4, 0.190 * e), (-0.012, y + 0.006 + a, 0.260 * e), (0.010, y + 0.020 + a * 1.5, 0.330 * e)], 14), list(np.linspace(0.0100, 0.0024, 14)), 0xDC9A9A, 6)
    return f


def grignote(s):
    """Sa Majesté, assise : l'origine est au creux du coussin. Une cape d'hermine en coton-tige, la panse en majesté."""
    poil, ventre = 0x8C8494, 0xE8DCD8
    loft(s, [(0, -0.02, -0.02), (0, 0.02, 0.0), (0, 0.13, 0.035), (0, 0.27, 0.020), (0, 0.38, -0.010), (0, 0.45, -0.015), (0, 0.47, -0.015)], [0.0, 0.17, 0.225, 0.190, 0.120, 0.080, 0.0], [0.0, 0.165, 0.215, 0.175, 0.115, 0.080, 0.0],
         lambda t, l: ventre if (t < 0.19 or t > 0.81) else poil, 22, 20)
    s.boule((0, 0.135, 0.248), (0.014, 0.014, 0.008), 0xC8A8A8, 8, 5)
    for m in (-1, 1):                            # ses pattes, qui ne touchent pas le sol
        loft(s, [(m * 0.11, 0.05, 0.08), (m * 0.145, 0.045, 0.19), (m * 0.150, 0.005, 0.285), (m * 0.150, -0.04, 0.315)], [0.055, 0.080, 0.052, 0.030], [0.060, 0.074, 0.050, 0.030], poil, 12, 10)
        with s.ici((m * 0.152, -0.028, 0.330), base=rot_y(m * 0.25) @ rot((1, 0, 0), -1.05)):
            s.boule((0, 0, 0.030), (0.042, 0.022, 0.080), ROSE, 10, 6)
            for j in (-1, 0, 1):
                s.boule((0.024 * j, 0.002, 0.105), (0.015, 0.015, 0.024), ROSE, 7, 5)
    # La patte gauche sur la panse.
    loft(s, [(0.115, 0.37, 0.0), (0.205, 0.300, 0.060), (0.200, 0.235, 0.150), (0.110, 0.225, 0.222), (0.070, 0.228, 0.232)], [0.040, 0.044, 0.036, 0.026, 0.0], [0.040, 0.044, 0.036, 0.026, 0.0], poil, 11, 13)
    s.boule((0.072, 0.230, 0.232), (0.034, 0.024, 0.022), ROSE, 9, 6)
    for j in range(3):
        s.boule((0.036, 0.244 - 0.018 * j, 0.240), (0.020, 0.008, 0.009), ROSE, 6, 4)
    s.tour((0.052, 0.242, 0.246), [(0.0, 0.0), (0.012, 0.0), (0.012, 0.008), (0.0, 0.008)], OR_VIF, 8, OR, base=np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float))
    # La cape : velours rouge, et son col d'hermine.
    def cape(a, b, e=0.0):
        t = math.pi * (0.60 + 0.80 * a) + math.pi / 2
        r = 0.115 + 0.165 * (1 - b) ** 0.7 + e
        return np.array([r * math.sin(t + math.pi / 2) * 1.06, -0.015 + 0.43 * b, r * math.cos(t + math.pi / 2) * 0.92 - 0.012])
    for e in (0.0, 0.010):
        s.nappe(lambda a, b, e=e: cape(a, b, e), 26, 8, 0xA8243C if e else 0xE8C060, carte=False)
        s.lots[-1]["n"], s.lots[-1]["t"] = _vers_dehors(s.lots[-1], (0, 0.2, 0), 1.0 if e else -1.0)
    for a in (0.0, 1.0):
        pts = [cape(a, b, 0.008) for b in np.linspace(0, 1, 11)]
        s.tube(pts, 0.030, 0xFBF8F0, 9)
        for j in range(1, 11, 2):
            q = pts[j]
            s.boule(q + _unit(q * [1, 0, 1]) * 0.012 + np.array([0, 0, 0.022]), (0.007, 0.014, 0.010), NOIR, 6, 4)
    col = [(0.118 * math.sin(a) * 1.05, 0.418 + 0.030 * math.cos(a) * -1.0, 0.118 * math.cos(a) - 0.014) for a in np.linspace(0, math.tau, 25)[:-1]]
    s.tube(col, 0.043, 0xFBF8F0, 10, UNI, True)
    for k in range(12):
        a = math.tau * (k + 0.5) / 12
        s.boule((0.152 * math.sin(a) * 1.05, 0.424 - 0.030 * math.cos(a) + 0.014 * (k % 2), 0.152 * math.cos(a) - 0.014), (0.010, 0.017, 0.010), NOIR, 6, 4)


def grignote_tete(s):
    """Origine au cou."""
    poil, ventre = 0x8C8494, 0xE8DCD8
    k = 2.05
    with s.ici((0, 0, 0), base=np.eye(3) * k):
        loft(s, [(0, 0.028, -0.062), (0, 0.036, -0.045), (0, 0.042, 0.0), (0, 0.026, 0.045), (0, 0.021, 0.078), (0, 0.020, 0.102), (0, 0.020, 0.112)], [0.0, 0.044, 0.068, 0.066, 0.034, 0.017, 0.0], [0.0, 0.040, 0.056, 0.046, 0.024, 0.014, 0.0],
             lambda t, l: ventre if abs(t - 0.5) < 0.20 or (l > 0.60 and abs(t - 0.5) < 0.34) else poil, 20, 20)
        s.boule((0, 0.030, 0.112), (0.016, 0.012, 0.012), 0xD86A78, 10, 6)
        for m in (-1, 1):
            # Des bajoues, un œil mi-clos de monarque, un sourcil qui en a vu.
            s.boule((m * 0.040, 0.012, 0.038), (0.032, 0.026, 0.034), mele(poil, ventre, 0.55), 11, 7)
            s.boule((m * 0.033, 0.056, 0.053), (0.0165, 0.0170, 0.0110), 0xFBF6EA, 11, 7, base=rot((0, 1, 0), m * 0.50))
            s.boule((m * 0.0345, 0.053, 0.0615), (0.0095, 0.0110, 0.0070), NOIR, 9, 6, base=rot((0, 1, 0), m * 0.40))
            s.boule((m * 0.0335, 0.0575, 0.0680), 0.0030, 0xFFFFFF, 6, 4)
            loft(s, [(m * 0.014, 0.066, 0.063), (m * 0.033, 0.0705, 0.0650), (m * 0.052, 0.062, 0.050)], [0.004, 0.010, 0.004], [0.005, 0.0095, 0.004], poil, 9, 7)
            loft(s, [(m * 0.012, 0.079, 0.062), (m * 0.032, 0.089, 0.060), (m * 0.054, 0.080, 0.044)], [0.003, 0.0060, 0.002], [0.003, 0.0060, 0.002], 0xF4F0EA, 7, 8)
            for j, (dy, dz) in enumerate(((0.016, 0.010), (0.0, 0.016), (-0.014, 0.008))):
                s.tube(lisse([(m * 0.016, 0.014 + dy * 0.3, 0.092), (m * 0.060, 0.016 + dy, 0.094 + dz * 0.6), (m * 0.104, 0.000 + dy * 2.2, 0.082 + dz * 0.4)], 6), list(np.linspace(0.0020, 0.0008, 6)), 0xFBF6EA, 4, bouts=False)
            s.boite((m * 0.0062, 0.001, 0.098), (0.0105, 0.020, 0.006), 0xFFF6DC, biseau=0.0)
        _oreilles(s, poil, 0.052, 0.058, -0.022, 0.043)
    # La couronne : du laiton de robinet, cinq capsules pour pierres.
    r, y0 = 0.108, 0.176
    b = rot((1, 0, 0), -0.13)
    with s.ici((0, y0, -0.018), base=b):
        s.tour((0, 0, 0), [(r + 0.004, 0.0), (r + 0.010, 0.010), (r + 0.004, 0.030), (r, 0.032)], OR_VIF, 24, OR)
        s.tour((0, 0, 0), [(r - 0.012, 0.030), (r - 0.012, 0.0)], 0xA87820, 24, OR)
        for k in range(5):
            a = math.tau * k / 5 + math.pi / 2
            c, d = math.cos(a), math.sin(a)
            t = np.array([-d, 0, c])
            w = 0.052
            q = np.array([r * c, 0.024, r * d])
            plume(s, [(-w, 0), (w, 0), (w * 0.35, 0.050), (0, 0.098), (-w * 0.35, 0.050)], q, t, _unit(np.array([c * 0.18, 1, d * 0.18])), 0.010, OR_VIF, OR)
            s.boule(q + [c * 0.018, 0.106, d * 0.018], 0.016, (ROUGE, 0x3A7AB8, 0x4E9A5A, 0xE8D8B0, 0x8A4AA0)[k], 9, 6)
            s.tour(q + np.array([c * 0.010, 0.026, d * 0.010]), [(0.019, 0.0), (0.017, 0.006), (0.0, 0.008)], (0x3A7AB8, ROUGE, 0xE8D8B0, 0x8A4AA0, 0x4E9A5A)[k], 11, base=np.stack([t, [c, 0, d], [0, 1, 0]], 1).astype(float) if False else _vers_axe(np.array([c, 0.0, d])))
        s.boule((0, 0.030, 0), (r * 0.86, 0.060, r * 0.86), 0xA8243C, 14, 7)


def _vers_axe(d):
    """Un repère dont l'axe y pointe vers d."""
    y = _unit(d)
    x = _unit(np.cross([0, 1, 0], y) if abs(y[1]) < 0.9 else np.array([1.0, 0, 0]))
    return np.stack([x, y, np.cross(x, y)], 1)


def grignote_machoire(s):
    """La mâchoire du bas : l'origine est à la charnière."""
    k = 2.05
    with s.ici((0, 0, 0), base=np.eye(3) * k):
        loft(s, [(0, -0.004, -0.010), (0, -0.007, 0.012), (0, -0.004, 0.044), (0, 0.000, 0.060), (0, 0.001, 0.066)], [0.0, 0.030, 0.021, 0.010, 0.0], [0.0, 0.013, 0.010, 0.007, 0.0], 0xE8DCD8, 12, 10)
        s.boule((0, 0.004, 0.034), (0.016, 0.005, 0.024), 0xC84E5E, 9, 5)
        for m in (-1, 1):
            s.boite((m * 0.0045, 0.010, 0.056), (0.0076, 0.012, 0.005), 0xFFF6DC, biseau=0.0)


def grignote_bras(s):
    """Le bras au sceptre : l'origine est à l'épaule droite (à gauche pour qui le regarde)."""
    loft(s, [(0.01, 0.02, 0), (0, 0.0, 0.0), (-0.075, -0.080, 0.050), (-0.075, -0.075, 0.150), (-0.070, -0.060, 0.185)], [0.0, 0.044, 0.044, 0.032, 0.0], [0.0, 0.044, 0.044, 0.032, 0.0], 0x8C8494, 11, 12)
    s.boule((-0.070, -0.055, 0.195), (0.036, 0.028, 0.032), ROSE, 9, 6)
    # Une brosse à dents : elle a servi à trois ministres.
    s.tube(lisse([(-0.070, -0.260, 0.190), (-0.070, -0.050, 0.200), (-0.070, 0.180, 0.190), (-0.070, 0.300, 0.195)], 10), [0.014, 0.015, 0.014, 0.012, 0.012, 0.011, 0.010, 0.010, 0.013, 0.013], 0x3E9AB8, 8)
    s.boite((-0.070, 0.345, 0.196), (0.030, 0.120, 0.016), 0x3E9AB8, biseau=0.004)
    for i in range(3):
        for j in range(6):
            s.boite((-0.079 + 0.009 * i, 0.300 + 0.018 * j, 0.217), (0.0072, 0.015, 0.032), BLANC if j % 3 else 0x7AC8D8, biseau=0.0)
    for j in range(3):
        s.boule((-0.070 - 0.048 + 0.012 * j, -0.050 - 0.016 * (j - 1), 0.216), (0.018, 0.009, 0.010), ROSE, 6, 4)


# --- Le Gras, et Lui ------------------------------------------------------------------------------------------------------------------

def _bosse(d, k):
    """Un relief mou, sans pas : quelques vagues en travers les unes des autres."""
    x, y, z = d
    return 0.5 * math.sin(3.1 * x + 1.7 * y + k) * math.cos(2.3 * z - 1.1 * x) + 0.3 * math.sin(5.3 * y - 2.9 * z + 1.3 * k) + 0.2 * math.sin(7.1 * x + 4.7 * z - k)


def gras(s):
    """Le bouchon de graisse : 2,3 m de large, 2 m de haut. Il ronfle. Il regarde vers +z."""
    def f(a, b):
        t, u = a * math.tau, b * math.pi * 0.5
        d = np.array([math.cos(u) * math.sin(t), math.sin(u), math.cos(u) * math.cos(t)])
        r = 1.0 + 0.13 * _bosse(d * 1.3, 0.7)
        large = 1.12 * (1.0 + 0.22 * (1 - b) ** 3)
        return np.array([d[0] * r * large, 1.92 * (abs(d[1]) ** 0.82) * (0.94 + 0.06 * r) + 0.02, d[2] * r * (large * 0.86)])

    def coul(a, b):
        q = _bosse(np.array([math.sin(a * math.tau) * 3, b * 5, math.cos(a * math.tau) * 3]), 2.0)
        if b < 0.10:
            return 0xB89E62
        return 0xF4EBC4 if q > 0.42 else (0xD8C68A if q < -0.45 else 0xEADCA6)
    s.nappe(f, 44, 22, coul, carte=False)
    s.lots[-1]["n"], s.lots[-1]["t"] = _vers_dehors(s.lots[-1], (0, 0.8, 0))
    for k in range(13):                          # il a coulé
        a = math.tau * (k + 0.4 * alea(k)) / 13
        r = 1.12 + 0.24 * alea(k * 3.3)
        s.boule((r * math.sin(a) * 1.05, 0.03, r * math.cos(a) * 0.95), (0.26 + 0.14 * alea(k + 7), 0.13 + 0.07 * alea(k + 2), 0.22 + 0.10 * alea(k + 5)), (0xEADCA6, 0xE0CE94)[k % 2], 11, 6)

    def plante(a, b, dedans=0.06):
        p = f(a, b)
        d = _unit(p - [0, 0.7, 0])
        return p - d * dedans, d
    # Ce qu'on jette aux toilettes, et qu'on ne devrait pas.
    for k, (a, b) in enumerate(((0.10, 0.62), (0.21, 0.40), (0.30, 0.70), (0.42, 0.30), (0.60, 0.45), (0.71, 0.66), (0.80, 0.33), (0.90, 0.55), (0.955, 0.80), (0.05, 0.84))):
        p, d = plante(a, b)
        with s.ici(p, base=_vers_axe(_unit(d + 0.5 * np.array([alea(k) - 0.5, alea(k + 3) - 0.2, alea(k + 5) - 0.5])))):
            if k % 3 == 0:                       # un coton-tige
                s.tube([(0, 0, 0), (0, 0.24, 0)], 0.010, (0xF4F0E6, 0x8AC8E0, 0xF0A8B8)[k % 2 + (k > 5)], 6)
                s.boule((0, 0.26, 0), (0.022, 0.034, 0.022), 0xFFFFFF, 8, 6)
            elif k % 3 == 1:                     # une lingette, molle
                s.nappe(lambda u, v: np.array([(u - 0.5) * 0.30, 0.10 + 0.16 * v + 0.03 * math.sin(u * 9), 0.06 * math.sin(u * 7 + v * 3) + 0.10 * v]), 8, 5, 0xF6F6F2, carte=False)
                s.nappe(lambda u, v: np.array([(u - 0.5) * 0.30, 0.10 + 0.16 * v + 0.03 * math.sin(u * 9), 0.06 * math.sin(u * 7 + v * 3) + 0.10 * v - 0.006]), 8, 5, 0xDCDCD6, carte=False, envers=True)
            else:                                # une brosse à dents, une cuillère
                s.tube([(0, 0, 0), (0, 0.30, 0)], [0.016, 0.011], (0x3E9AB8, 0xE86A7A, 0xC8CED6)[k % 3], 7)
                s.boule((0, 0.34, 0), (0.034, 0.050, 0.014), 0xC8CED6 if k % 2 else 0xE86A7A, 9, 6)
    p, d = plante(0.86, 0.72, 0.03)              # un canard, qui a l'air d'aller bien
    with s.ici(p, base=rot_y(2.4)):
        _canard(s, 1.1)
    p, d = plante(0.16, 0.20, 0.10)              # une perruque
    for k in range(9):
        q = p + np.array([0.09 * math.sin(k * 0.7), 0.05 * math.cos(k * 1.1), 0.09 * math.cos(k * 0.7)]) + d * 0.05
        s.boule(q, 0.075, (0xB8622E, 0xA85224)[k % 2], 8, 6)


def _visage_du_gras(x, y):
    """Où tombe un trait de son visage, sur le devant."""
    z = 1.0 * math.sqrt(max(0.0, 1.0 - (x / 1.18) ** 2 - ((y - 0.2) / 1.95) ** 2)) * 0.97 + 0.06
    return np.array([x, y, z])


def gras_dort(s):
    """Son visage quand il dort : deux arcs, une bouche en rond, une bulle."""
    for m in (-1, 1):
        s.tube([_visage_du_gras(m * 0.34 + 0.15 * math.cos(a), 1.24 - 0.085 * math.sin(a)) for a in np.linspace(0, math.pi, 11)], 0.022, 0x5A4230, 7)
        s.boule(_visage_du_gras(m * 0.55, 1.05) - [0, 0, 0.02], (0.11, 0.065, 0.03), 0xF0B49A, 11, 6)
    c = _visage_du_gras(0, 0.98)
    s.tube([c + [0.085 * math.cos(a), 0.072 * math.sin(a), 0.0] for a in np.linspace(0, math.tau, 19)[:-1]], 0.024, 0xD8B878, 7, UNI, True)
    s.boule(c - [0, 0, 0.02], (0.080, 0.068, 0.03), 0x5A3030, 13, 6)


def gras_eveil(s):
    """Son visage quand il comprend : trop tard."""
    for m in (-1, 1):
        c = _visage_du_gras(m * 0.34, 1.30)
        s.boule(c - [0, 0, 0.05], (0.205, 0.235, 0.12), 0xFFFFFF, 16, 10)
        s.boule(c + [m * -0.03, 0.02, 0.062], (0.060, 0.075, 0.030), NOIR, 11, 7)
        s.boule(c + [m * -0.03 + 0.024, 0.052, 0.090], 0.018, 0xFFFFFF, 7, 5)
        s.tube(lisse([c + [-0.17, 0.29 + m * 0.03, 0.02], c + [0, 0.35, 0.03], c + [0.17, 0.29 - m * 0.03, 0.02]], 7), 0.024, 0x8A6A3A, 6)
    c = _visage_du_gras(0, 0.84)
    s.boule(c - [0, 0, 0.03], (0.20, 0.17, 0.07), 0x5A2A34, 16, 8)
    s.boule(c + [0, -0.075, 0.022], (0.12, 0.060, 0.04), 0xD86A70, 11, 6)


OS_DU_SILURE = 9
LONG_AVANT, LONG_ARRIERE = 2.30, 3.40


def silure(s):
    """Lui : 5,70 m du museau à la queue. Il nage vers -z. Neuf os le long du dos, un pour la mâchoire (voir `os_de`)."""
    dos, flanc, ventre = 0x3E4A40, 0x6E7A58, 0xE8DEC0

    def peau(t, l):
        bas = abs(t - 0.5) * 2.0
        q = _bosse(np.array([t * 9.0, l * 14.0, t * 5.0 + l * 7.0]), 1.0)
        if bas < 0.26:
            return ventre
        if bas < 0.46:
            return 0xC8C49A if q > 0.10 else flanc
        return (0x566450 if q > 0.32 else (0x2C3634 if q < -0.38 else dos))
    z = [-2.30, -2.24, -2.02, -1.62, -1.10, -0.40, 0.40, 1.30, 2.20, 2.90, 3.10]
    loft(s, [(0, 0.03, z[0]), (0, 0.03, z[1]), (0, 0.05, z[2]), (0, 0.08, z[3]), (0, 0.06, z[4]), (0, 0.0, z[5]), (0, 0.0, z[6]), (0, 0.03, z[7]), (0, 0.06, z[8]), (0, 0.08, z[9]), (0, 0.08, z[10])],
         [0.0, 0.26, 0.45, 0.54, 0.50, 0.44, 0.34, 0.24, 0.14, 0.07, 0.0], [0.0, 0.055, 0.14, 0.27, 0.38, 0.46, 0.40, 0.30, 0.22, 0.17, 0.0], peau, 26, 44)
    # La queue, la grande nageoire du ventre, la petite du dos.
    plume(s, [(0.0, -0.16), (0.28, -0.30), (0.50, -0.26), (0.60, -0.05), (0.58, 0.16), (0.44, 0.34), (0.22, 0.32), (0.0, 0.18)], (0, 0.08, 2.86), (0, 0, 1), (0, 1, 0), 0.030, 0x4A5648)
    n = 16
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        z0, z1 = 0.62 + 2.24 * t0, 0.62 + 2.24 * t1
        h = lambda t: 0.10 + 0.22 * math.sin(math.pi * min(1.0, 0.12 + t * 0.92)) ** 0.6
        y = lambda zz: np.interp(zz, [0.4, 1.3, 2.2, 2.9], [-0.36, -0.24, -0.14, -0.08])
        plume(s, [(z0, y(z0)), (z0, y(z0) - h(t0)), (z1, y(z1) - h(t1)), (z1, y(z1))], (0, 0, 0), (0, 0, 1), (0, 1, 0), 0.022, (0x5A6650, 0x4E5A48)[k % 2])
    plume(s, [(-0.10, 0.0), (-0.02, 0.26), (0.10, 0.30), (0.16, 0.0)], (0, 0.42, -0.62), (0, 0, 1), (0, 1, 0), 0.026, 0x4A5648)
    for m in (-1, 1):
        d = _unit(np.array([m * 0.85, -0.18, 0.52]))
        v = _unit(np.cross(d, [0, 1, 0])) * 1.0
        plume(s, [(0, -0.10), (0.30, -0.17), (0.52, -0.10), (0.56, 0.04), (0.40, 0.14), (0.0, 0.10)], (m * 0.44, -0.12, -1.22), d, v, 0.030, 0x4A5648)
        plume(s, [(0, -0.06), (0.18, -0.09), (0.28, 0.0), (0.16, 0.08), (0.0, 0.06)], (m * 0.24, -0.34, 0.20), _unit(np.array([m * 0.7, -0.45, 0.5])), v, 0.022, 0x4A5648)
        # Un petit œil jaune, très loin de l'autre.
        s.boule((m * 0.440, 0.215, -1.86), (0.050, 0.050, 0.050), 0xE8C24A, 11, 8)
        s.boule((m * 0.468, 0.226, -1.884), (0.028, 0.034, 0.030), NOIR, 9, 6)
        s.boule((m * 0.486, 0.246, -1.900), 0.011, 0xFFFFFF, 6, 4)
        # Deux moustaches de notable, et les petites du menton.
        s.tube(lisse([(m * 0.34, 0.07, -2.10), (m * 0.70, 0.16, -2.40), (m * 1.02, 0.00, -2.10), (m * 1.30, -0.20, -1.50), (m * 1.36, -0.16, -0.90)], 22), list(np.linspace(0.034, 0.007, 22)), dos, 7)
        s.boule((m * 0.12, 0.105, -2.225), (0.020, 0.012, 0.014), 0x1E2424, 7, 4)
    # Un pneu de vélo passé autour d'une moustache : il ne sait plus depuis quand.
    c = np.array([1.05, -0.03, -2.02])
    s.tube([c + [0.14 * math.sin(a), 0.14 * math.cos(a) - 0.12, 0.03 * math.sin(a)] for a in np.linspace(0, math.tau, 19)[:-1]], 0.020, 0x2A2630, 7, UNI, True)
    debut = len(s.lots)
    # La mâchoire du bas, large comme une valise : fermée, elle suit le dessous du museau.
    loft(s, [(0, -0.02, -2.32), (0, -0.03, -2.24), (0, -0.05, -2.02), (0, -0.09, -1.66), (0, -0.12, -1.36)], [0.0, 0.27, 0.45, 0.50, 0.30], [0.0, 0.05, 0.075, 0.09, 0.06], lambda t, l: ventre if abs(t - 0.5) * 2.0 < 0.55 else 0xB8586A, 22, 14)
    for m in (-1, 1):
        for x in (0.13, 0.26):
            s.tube(lisse([(m * x, -0.07, -2.10), (m * (x + 0.05), -0.24, -2.14), (m * (x + 0.02), -0.42, -2.04)], 8), list(np.linspace(0.017, 0.005, 8)), ventre, 6)
    for l in s.lots[debut:]:
        l["os"] = OS_DU_SILURE
    # L'intérieur de la bouche, que l'on ne voit que quand c'est trop tard.
    s.boule((0, -0.01, -1.86), (0.40, 0.050, 0.34), 0x7A2A3A, 16, 6)


def os_de(nom, l):
    """Le poids de chaque sommet du silure : son os le long du dos, et le suivant."""
    p = l["p"]
    if "os" in l:
        return np.tile([l["os"], 0], (len(p), 1)), np.tile([1.0, 0.0], (len(p), 1))
    t = np.clip((p[:, 2] + 1.10) / (3.10 + 1.10), 0, 1) * (OS_DU_SILURE - 1)
    k = np.minimum(np.floor(t).astype(int), OS_DU_SILURE - 2)
    q = t - k
    return np.stack([k, k + 1], 1), np.stack([1 - q, q], 1)


def ablette(s):
    """Le petit poisson des hublots ; il va vers -z."""
    loft(s, [(0, 0, -0.16), (0, 0.0, -0.13), (0, 0.004, -0.05), (0, 0.002, 0.04), (0, 0, 0.12), (0, 0, 0.14)], [0.0, 0.016, 0.026, 0.020, 0.008, 0.004], [0.0, 0.026, 0.048, 0.036, 0.014, 0.010], lambda t, l: 0xEAF2F2 if abs(t - 0.5) * 2 < 0.55 else 0x6A9A9A, 12, 12)
    plume(s, [(0, 0), (0.075, 0.055), (0.055, 0.0), (0.075, -0.055)], (0, 0, 0.130), (0, 0, 1), (0, 1, 0), 0.006, 0x7AAAA6)
    plume(s, [(-0.02, 0.0), (0.0, 0.034), (0.030, 0.0)], (0, 0.040, 0.0), (0, 0, 1), (0, 1, 0), 0.005, 0x7AAAA6)
    for m in (-1, 1):
        s.boule((m * 0.020, 0.008, -0.118), 0.009, 0xF6E8A0, 7, 5)
        s.boule((m * 0.026, 0.008, -0.120), 0.0050, NOIR, 6, 4)


# --- Les sept grades ---------------------------------------------------------------------------------------------------------------------

def jeton(k):
    """Un disque de bronze gros comme la paume, posé debout, l'image vers +z ; l'origine est au milieu."""
    fond, relief = 0xA8743A, 0xF0C868

    def f(s):
        b = np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float)
        s.tour((0, 0, -0.008), [(0.0, 0.0), (0.066, 0.0), (0.070, 0.003), (0.070, 0.015), (0.066, 0.019), (0.059, 0.019), (0.057, 0.014), (0.0, 0.014)], lambda y: 0xD89A4A if y > 0.016 else fond, 26, OR, base=b)
        z = 0.0062

        def pl(c, e=0.006, coul=relief):
            s.extruder(np.asarray(c, float) * 0.001, (0, 0, z), (1, 0, 0), (0, 1, 0), e, coul, OR)
        rond = lambda x, y, rx, ry=None, n=18: [(x + rx * math.cos(a), y + (ry or rx) * math.sin(a)) for a in np.linspace(0, math.tau, n + 1)[:-1]]
        if k == 1:                               # le Corbeau
            pl([(-42, 10), (-30, 20), (-18, 22), (-8, 14), (10, 6), (34, -14), (44, -26), (24, -20), (8, -24), (-8, -20), (-20, -8), (-26, 6)])
            pl([(-6, 8), (18, 2), (30, -14), (10, -10), (-6, -4)], 0.009, 0xC89038)
            s.boule((-0.025, 0.015, z + 0.006), 0.0035, NOIR, 6, 4)
            for x in (-4, 6):
                pl([(x, -22), (x + 3, -22), (x + 1, -40), (x - 2, -40)])
        elif k == 2:                             # l'Époux : la lampe et le voile
            pl([(-34, -4), (-20, 8), (12, 8), (22, 2), (42, 8), (40, -2), (24, -16), (12, -24), (-14, -24), (-26, -18)])
            pl([(36, 12), (44, 22), (39, 40), (32, 24)], 0.007, 0xFFE8A0)
            pl(rond(-38, -4, 9), 0.004)
            pl([(-12, -24), (10, -24), (16, -32), (-18, -32)])
        elif k == 3:                             # le Soldat
            pl([(-5, 38), (0, 46), (5, 38), (5, -10), (-5, -10)])
            pl([(-22, -8), (22, -8), (22, -16), (-22, -16)], 0.008)
            pl([(-4, -16), (4, -16), (4, -34), (-4, -34)])
            pl(rond(0, -38, 7), 0.009)
        elif k == 4:                             # le Lion
            c = []
            for j in range(28):
                a = math.tau * j / 28
                r = 46 if j % 2 == 0 else 34
                c.append((r * math.cos(a), r * math.sin(a)))
            pl(c, 0.004, 0xC88A38)
            pl(rond(0, -1, 27, 28), 0.009)
            for m in (-1, 1):
                s.boule((m * 0.010, 0.007, z + 0.010), (0.0042, 0.0050, 0.003), NOIR, 7, 4)
                pl(rond(m * 21, 22, 8), 0.007)
            pl([(-7, -4), (7, -4), (0, -13)], 0.012, 0x8A4A2A)
            s.tube([np.array([x, y, 9.5]) * 0.001 + [0, 0, z] for x, y in ((-10, -20), (-4, -17), (0, -13), (4, -17), (10, -20))], 0.0014, 0x8A4A2A, 4)
        elif k == 5:                             # le Perse
            a = np.linspace(-0.45, 2.75, 18)     # la faucille
            pl([(32 * math.cos(t) - 8, 30 * math.sin(t) + 6) for t in a] + [(24 * math.cos(t) - 12, 21 * math.sin(t) + 5) for t in a[::-1]])
            pl([(17, -6), (24, -3), (15, -36), (8, -38)], 0.009, 0x8A4A2A)
            pl([(-15, -36), (-12, -37), (-6, 2), (-9, 3)], 0.006, 0xFFE8A0)       # et l'épi
            for j in range(4):
                for m in (-1, 1):
                    x, y = -13.5 + 1.6 * j + m * 6.0, -24 + 8.5 * j
                    pl([(x - 3 * m, y - 5), (x + 2.6 * m, y - 1), (x + 3.4 * m, y + 6), (x - 2.2 * m, y + 2)], 0.008, 0xFFE8A0)
            pl([(-10, 3), (-5, 2), (-4, 13), (-8, 13)], 0.008, 0xFFE8A0)
        elif k == 6:                             # le Messager du Soleil
            pl(rond(0, -10, 20), 0.008)
            for j in range(7):
                t = math.pi * (0.02 + 0.96 * j / 6)
                d, w = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
                o = np.array([0, -10])
                pl([o + d * 25 + w * 4.5, o + d * 25 - w * 4.5, o + d * 50], 0.006, 0xFFE8A0)
            for m in (-1, 1):
                s.boule((m * 0.0075, -0.007, z + 0.009), 0.0028, NOIR, 6, 4)
            s.tube([np.array([x, y, 9.0]) * 0.001 + [0, 0, z] for x, y in ((-8, -16), (-3, -19), (3, -19), (8, -16))], 0.0014, 0x8A4A2A, 4)
        else:                                    # le Père : le bonnet, qui penche toujours du même côté
            pl([(-32, -26), (34, -26), (33, -8), (26, 14), (10, 32), (-12, 40), (-32, 34), (-40, 22), (-30, 16), (-20, 18), (-26, 2), (-32, -12)])
            pl([(-36, -28), (38, -28), (38, -18), (-36, -18)], 0.010, 0xFFE8A0)
            pl([((8 if j % 2 == 0 else 3.4) * math.sin(math.tau * j / 10) + 8, (8 if j % 2 == 0 else 3.4) * math.cos(math.tau * j / 10) + 6) for j in range(10)], 0.009, 0xFFE8A0)
    return f


def traite(s):
    """Le traité des Deux Rois : un parchemin de trente centimètres, trois lignes, trois cachets. Debout, vers +z."""
    pts = [(-0.19, -0.26), (-0.10, -0.268), (0.02, -0.258), (0.12, -0.270), (0.19, -0.260), (0.196, -0.05), (0.188, 0.12), (0.19, 0.26), (-0.19, 0.26), (-0.194, 0.06), (-0.186, -0.12)]
    s.extruder(pts, (0, 0, -0.002), (1, 0, 0), (0, 1, 0), 0.004, 0xF2E2B8, UNI, dos=True, tranche=0xC8A868)
    s.tour((-0.205, 0.262, 0.0), [(0.0, 0.0), (0.020, 0.0), (0.020, 0.41), (0.0, 0.41)], 0xE4CE9A, 11, base=rot((0, 0, 1), -math.pi / 2))
    for k in range(9):
        l = 0.30 - 0.07 * alea(k * 2.3)
        s.boite((-0.155 + l / 2, 0.175 - 0.034 * k, 0.0032), (l, 0.0075, 0.0012), 0x5A4454, biseau=0.0)
    s.boite((0, 0.214, 0.0032), (0.20, 0.014, 0.0012), 0x9A2440, biseau=0.0)
    for x, c in ((-0.11, 0x2E4E9A), (0.0, 0x9A2440), (0.11, 0x3E7A4A)):
        s.tour((x, -0.200, 0.002), [(0.034, 0.0), (0.032, 0.008), (0.022, 0.009), (0.020, 0.006), (0.0, 0.006)], c, 13, base=np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float))
        plume(s, [(-0.012, 0), (0.012, 0), (0.014, -0.085), (0.0, -0.068), (-0.014, -0.085)], (x, -0.226, 0.0), (1, 0, 0), (0, 1, 0), 0.003, fonce(c, 0.1))


def litiere(s):
    """La chaise de voyage de Sa Majesté : une boîte de sardines ouverte, un coussin, deux crayons. L'origine est au sol, sous le
    coussin (qui est à 0,30) ; elle avance vers +z, et ses porteurs se tiennent en z = 0,62 et z = -0,62."""
    c = 0xC4CCD6
    coin = lambda x, z, r=0.10, n=6: [(sx * (x - r) + r * math.cos(a), sz * (z - r) + r * math.sin(a)) for sx, sz, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for a in np.linspace(a0 * math.pi / 2, (a0 + 1) * math.pi / 2, n)]
    bord = coin(0.27, 0.36)
    n = len(bord)
    for k in range(n):
        (x0, z0), (x1, z1) = bord[k], bord[(k + 1) % n]
        for e, sens in ((1.0, 1), (0.965, -1)):
            p = [(x0 * e, 0.17, z0 * e), (x1 * e, 0.17, z1 * e), (x1 * e, 0.285, z1 * e), (x0 * e, 0.285, z0 * e)]
            v = np.array([z1 - z0, 0, x0 - x1]) * sens
            s.lot(np.array(p), np.tile(v / np.linalg.norm(v), (4, 1)), [[0, 2, 1], [0, 3, 2]] if sens > 0 else [[0, 1, 2], [0, 2, 3]], (0xD8583A if e == 1.0 else c), [(0, 0)] * 4, METAL)
    s.poly([(z, x) for x, z in bord], (0, 0.17, 0), (0, 0, 1), (1, 0, 0), c, METAL, carte=False)
    s.poly([(x, z) for x, z in bord], (0, 0.168, 0), (1, 0, 0), (0, 0, 1), c, METAL, carte=False)
    s.tube([(x * 1.0, 0.288, z * 1.0) for x, z in bord], 0.011, c, 6, METAL, True)
    for m in (-1, 1):
        s.boite((m * 0.273, 0.228, 0), (0.006, 0.066, 0.42), 0xF4E4B0, biseau=0.0)
        s.boite((m * 0.277, 0.228, 0), (0.004, 0.030, 0.34), 0x2E4A7A, biseau=0.0)
    # Le couvercle roulé derrière, en dossier, avec sa clef.
    s.nappe(lambda a, b: np.array([-0.24 + 0.48 * a, 0.29 + 0.30 * min(b * 1.4, 1.0) + (0.045 * math.sin(max(b * 1.4 - 1, 0) * 8)), -0.35 - 0.05 * b - 0.045 * (1 - math.cos(max(b * 1.4 - 1, 0) * 8))]), 4, 14, c, METAL, carte=False)
    s.nappe(lambda a, b: np.array([-0.24 + 0.48 * a, 0.29 + 0.30 * min(b * 1.4, 1.0) + (0.045 * math.sin(max(b * 1.4 - 1, 0) * 8)), -0.354 - 0.05 * b - 0.045 * (1 - math.cos(max(b * 1.4 - 1, 0) * 8))]), 4, 14, fonce(c, 0.1), METAL, carte=False, envers=True)
    s.coussin((0, 0.245, 0.0), (0.46, 0.12, 0.60), 0x9A2440, n=3.6)
    for m in (-1, 1):                            # deux crayons de papier
        s.tube([(m * 0.22, 0.176, -0.86), (m * 0.22, 0.176, 0.80)], 0.0135, 0xE8B83A, 6)
        s.tube([(m * 0.22, 0.176, 0.80), (m * 0.22, 0.176, 0.845), (m * 0.22, 0.176, 0.866)], [0.0135, 0.0050, 0.0010], 0xE8CFA6, 6)
        s.tube([(m * 0.22, 0.176, -0.92), (m * 0.22, 0.176, -0.86)], 0.0145, 0xE07A8A, 8)


# --- De quoi s'amuser ----------------------------------------------------------------------------------------------------------

def boule(s):
    """La boule de fort : un côté faible, un côté fort, un cerclage de fer. L'origine est au centre ; elle roule autour de x."""
    s.boule((0, 0, 0), (0.088, 0.112, 0.112), 0x7A4A2E, 22, 14, BOIS)
    travers = _vers_axe((1, 0, 0))
    s.tour((0, 0, 0), [(0.1110, -0.036), (0.1155, -0.030), (0.1155, 0.030), (0.1110, 0.036)], FER, 26, METAL, base=travers)
    # Le côté fort porte un clou de laiton, l'autre une étoile de craie : on voit qu'elle tourne.
    s.boule((0.086, 0, 0), (0.008, 0.026, 0.026), OR_VIF, 12, 6, OR)
    for k in range(5):
        a = math.tau * k / 5
        s.tube([(-0.088 + 0.004 * abs(math.cos(a)), 0.010 * math.sin(a), 0.010 * math.cos(a)), (-0.076, 0.052 * math.sin(a), 0.052 * math.cos(a))], 0.0055, CRAIE, 5)
    for k in range(6):
        a = math.tau * k / 6
        s.boule((0.052, 0.098 * math.sin(a), 0.098 * math.cos(a)), (0.010, 0.010, 0.010), 0x4E2C1C, 6, 4)


def maitre(s):
    """Le maître : la petite boule que l'on vise. L'origine est au sol."""
    s.boule((0, 0.050, 0), 0.050, 0xF2C84A, 16, 10)
    s.tour((0, 0.050, 0), [(0.0498, -0.010), (0.0512, -0.008), (0.0512, 0.008), (0.0498, 0.010)], ROUGE, 18)


def chapeau_melon(s, ou=(0, 0, 0), k=1.0, coul=0xBFE8F2, style=UNI):
    with s.ici(ou, base=np.eye(3) * k):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.105, 0.0), (0.150, 0.012), (0.168, 0.034), (0.160, 0.040), (0.112, 0.018), (0.110, 0.060), (0.098, 0.115), (0.060, 0.150), (0.0, 0.160)], coul, 18, style)
        s.tour((0, 0.020, 0), [(0.1115, 0.0), (0.1125, 0.004), (0.1120, 0.028), (0.1105, 0.030)], 0x3A86A8, 18)


def haut_de_forme(s, ou=(0, 0, 0), k=1.0, coul=0xBFE8F2, style=UNI):
    with s.ici(ou, base=np.eye(3) * k):
        s.tour((0, 0, 0), [(0.0, 0.0), (0.100, 0.0), (0.150, 0.010), (0.168, 0.030), (0.160, 0.036), (0.100, 0.018), (0.098, 0.180), (0.108, 0.240), (0.0, 0.244)], coul, 18, style)
        s.tour((0, 0.024, 0), [(0.1005, 0.0), (0.1020, 0.004), (0.1015, 0.036), (0.0995, 0.040)], 0x3A86A8, 18)


def chapeau_fantome(s):
    """Un chapeau qui s'envole, et personne dessous."""
    chapeau_melon(s)


def train_fantome(s):
    """La petite locomotive du Petit Anjou, 1893, telle qu'elle passe encore. Elle va vers -z ; les rails sont à y = 0,22."""
    clair_, bleu, brille = 0xCFF2F6, 0x5FB6CC, 0xFFF3C8
    s.boite((0, 0.86, 0.2), (1.80, 0.20, 5.9), bleu)
    s.tour((0, 1.62, 0.6), [(0.0, 0.0), (0.50, 0.0), (0.52, 0.05), (0.52, 1.35), (0.535, 1.36), (0.535, 1.44), (0.52, 1.45), (0.52, 2.90), (0.54, 2.92), (0.54, 3.02), (0.44, 3.10), (0.0, 3.14)], clair_, 24, base=_vers_axe((0, 0, -1)))
    s.tour((0, 2.08, -1.95), [(0.17, 0.0), (0.13, 0.08), (0.12, 0.66), (0.19, 0.74), (0.21, 0.84), (0.14, 0.86), (0.0, 0.84)], bleu, 16)
    s.tour((0, 2.06, -0.75), [(0.26, 0.0), (0.24, 0.05), (0.23, 0.22), (0.15, 0.36), (0.0, 0.41)], brille, 16)
    for m in (-1, 1):
        s.boite((m * 0.68, 1.40, -0.35), (0.42, 0.86, 2.55), bleu, biseau=0.03)
        s.boite((m * 0.895, 1.40, -0.35), (0.015, 0.62, 2.20), clair_, biseau=0.0)
        for z in (-1.55, -0.25, 1.05):
            s.tour((m * 0.60, 0.56, z), [(0.34, 0.0), (0.36, 0.02), (0.36, 0.08), (0.30, 0.09), (0.30, 0.05), (0.07, 0.05), (0.07, 0.10), (0.0, 0.10)], clair_, 20, base=_vers_axe((m, 0, 0)))
            for k in range(5):
                a = math.tau * k / 5 + z
                s.tube([(m * 0.66, 0.56, z), (m * 0.66, 0.56 + 0.31 * math.sin(a), z + 0.31 * math.cos(a))], 0.020, clair_, 5)
        s.tube([(m * 0.76, 0.44, -1.55), (m * 0.76, 0.44, 1.05)], 0.030, brille, 7)
        # La cabine : deux montants, une rambarde, et une casquette qui conduit.
        for z in (1.35, 2.85):
            s.boite((m * 0.84, 1.95, z), (0.07, 1.90, 0.07), clair_, biseau=0.0)
        s.boite((m * 0.84, 1.42, 2.10), (0.05, 0.86, 1.50), bleu, biseau=0.0)
        s.tour((m * 0.42, 2.35, 1.32), [(0.0, 0.0), (0.17, 0.0), (0.17, 0.02), (0.0, 0.02)], brille, 16, style=LUMIERE, base=_vers_axe((0, 0, -1)))
        s.boite((m * 0.62, 0.78, -2.88), (0.10, 0.10, 0.30), clair_)
    s.boite((0, 1.95, 1.36), (1.70, 1.86, 0.05), bleu, biseau=0.0)
    s.extruder([(-1.02 + 2.04 * k / 12, 0.20 * math.sin(math.pi * k / 12)) for k in range(13)], (0, 2.90, 3.05), (1, 0, 0), (0, 1, 0), -1.95, clair_)
    s.tour((-0.30, 2.30, 2.0), [(0.0, 0.0), (0.115, 0.0), (0.118, 0.05), (0.150, 0.085), (0.120, 0.14), (0.0, 0.16)], brille, 16)
    s.boite((-0.30, 2.315, 1.86), (0.19, 0.018, 0.12), bleu)
    # Le fanal, et son nom sur le côté de la fumée.
    s.tour((0, 1.02, -2.86), [(0.19, 0.0), (0.21, 0.02), (0.21, 0.14), (0.17, 0.16)], clair_, 18, base=_vers_axe((0, 0, -1)))
    s.boule((0, 1.02, -3.00), (0.165, 0.165, 0.05), brille, 16, 8, LUMIERE)
    s.boite((0, 0.70, -2.92), (1.60, 0.20, 0.10), clair_)
    for k, (y, z, r) in enumerate(((3.12, -1.80, 0.20), (3.36, -1.30, 0.29), (3.52, -0.55, 0.38), (3.62, 0.45, 0.44), (3.66, 1.60, 0.40), (3.60, 2.65, 0.30))):
        s.boule((0.10 * math.sin(k * 2.1), y, z), (r * 1.15, r * 0.80, r * 1.35), 0xE6FAFF, 14, 8)


def voiture_fantome(s):
    """Une voiture du même train : cinq fenêtres allumées, et des chapeaux qui bavardent. Elle va vers -z, longueur 8,4 m."""
    clair_, bleu, brille = 0xCFF2F6, 0x5FB6CC, 0xFFF3C8
    l, w, y0, y1, y2 = 7.2, 0.98, 0.92, 1.66, 2.62
    s.boite((0, 0.80, 0), (1.70, 0.18, 8.2), bleu)
    for z in (-2.9, -2.0, 2.0, 2.9):
        for m in (-1, 1):
            s.tour((m * 0.60, 0.52, z), [(0.28, 0.0), (0.30, 0.02), (0.30, 0.08), (0.08, 0.08), (0.0, 0.10)], clair_, 16, base=_vers_axe((m, 0, 0)))
    for m in (-1, 1):
        s.boite((m * w, (y0 + y1) / 2, 0), (0.05, y1 - y0, l), bleu, biseau=0.0)
        s.boite((m * w, y2 - 0.07, 0), (0.05, 0.14, l), clair_, biseau=0.0)
        s.boite((m * (w + 0.02), y1, 0), (0.05, 0.05, l), clair_, biseau=0.0)
        for k in range(6):
            s.boite((m * w, (y1 + y2) / 2, -l / 2 + 0.05 + (l - 0.10) * k / 5), (0.05, y2 - y1, 0.10), clair_, biseau=0.0)
        for k in range(5):
            z = -l / 2 + 0.05 + (l - 0.10) * (k + 0.5) / 5
            s.boite((m * (w - 0.03), (y1 + y2) / 2, z), (0.012, y2 - y1 - 0.14, (l - 0.10) / 5 - 0.10), 0x2E7088, biseau=0.0)
            (haut_de_forme if (k + (m > 0)) % 2 else chapeau_melon)(s, (m * (w + 0.02), y1 + 0.16 + 0.06 * (k % 3), z + 0.14 * (-1) ** k), 1.25, brille, LUMIERE)
    for z, m in ((-l / 2, -1), (l / 2, 1)):
        s.boite((0, (y0 + y2) / 2, z), (2 * w, y2 - y0, 0.05), bleu, biseau=0.0)
        s.boite((0, 1.75, z + m * 0.03), (0.66, 1.50, 0.03), clair_, biseau=0.0)
        for k in (-1, 1):
            s.tube([(k * 0.86, 0.88, z + m * 0.62), (k * 0.86, 2.70, z + m * 0.62)], 0.022, clair_, 6)
            s.tube([(k * 0.86, 1.62, z), (k * 0.86, 1.62, z + m * 0.62)], 0.016, brille, 6)
    s.extruder([(-1.08 + 2.16 * k / 14, 0.32 * math.sin(math.pi * k / 14) ** 0.8) for k in range(15)], (0, y2, 4.25), (1, 0, 0), (0, 1, 0), -8.5, clair_)


OBJETS = {
    "litiere": litiere,
    "plaque": plaque, "plaque_ouverte": plaque_ouverte, "chantier": chantier, "lanterne": lanterne, "vanne_roue": vanne_roue,
    "nacelle": nacelle, "canard": canard, "canard_roi": canard_roi,
    "rat_queue": rat_queue, "rat_galop_1": rat_galop(1), "rat_galop_2": rat_galop(2),
    "grignote": grignote, "grignote_tete": grignote_tete, "grignote_machoire": grignote_machoire, "grignote_bras": grignote_bras,
    "gras": gras, "gras_dort": gras_dort, "gras_eveil": gras_eveil, "silure": silure, "ablette": ablette, "traite": traite,
    "boule": boule, "maitre": maitre, "train_fantome": train_fantome, "voiture_fantome": voiture_fantome, "chapeau_fantome": chapeau_fantome,
}
for _k in range(1, 8):
    OBJETS["rat_corps_%d" % _k] = rat_corps(_k)
    OBJETS["rat_tete_%d" % _k] = rat_tete(_k)
    OBJETS["rat_bras_g_%d" % _k] = rat_bras(1, _k)
    OBJETS["rat_bras_d_%d" % _k] = rat_bras(-1, _k)
for _k in range(1, 8):
    OBJETS["jeton_%d" % _k] = jeton(_k)


def lineaire(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def exporter(nom, dossier):
    """Sommets, normales, normales du trait (communes à tous les sommets d'un même point), couleurs, triangles, et parfois os."""
    s = Atelier(nom)
    s.coins = True
    OBJETS[nom](s)
    P, N, C, T, B, W, k = [], [], [], [], [], [], 0
    for l in s.lots:
        P.append(l["p"])
        N.append(l["n"])
        a = np.full((len(l["p"]), 1), 0.60 if l["s"] == LUMIERE else 1.0)
        C.append(np.concatenate([lineaire(l["c"]), a], 1))
        T.append(l["t"] + k)
        if nom == "silure":
            os_, poids = os_de(nom, l)
            B.append(os_)
            W.append(poids)
        k += len(l["p"])
    P, N, C, T = np.concatenate(P), np.concatenate(N), np.concatenate(C), np.concatenate(T)
    _, inv = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    somme = np.zeros((inv.max() + 1, 3))
    np.add.at(somme, inv, N)
    L = _unit(somme)[inv]
    with open(os.path.join(dossier, nom + ".objet"), "wb") as f:
        f.write(struct.pack("<3i", len(P), len(T), 1 if B else 0))
        for a in (P, N, L):
            f.write(a.astype("<f4").tobytes())
        f.write((C * 255 + 0.5).astype("u1").tobytes())
        f.write(T.astype("<i4").tobytes())
        if B:
            f.write(np.concatenate(B).astype("<i4").tobytes())
            f.write(np.concatenate(W).astype("<f4").tobytes())
    bas, haut = P.min(0), P.max(0)
    print("%-20s %6d triangles  %s à %s" % (nom, len(T), np.round(bas, 2), np.round(haut, 2)), flush=True)


if __name__ == "__main__":
    from objets_fonds import OBJETS_DES_FONDS  # noqa: E402  (il se sert de ce fichier-ci)
    OBJETS.update(OBJETS_DES_FONDS)
    os.makedirs(sys.argv[1], exist_ok=True)
    for nom_ in sys.argv[2:] or OBJETS:
        exporter(nom_, sys.argv[1])
